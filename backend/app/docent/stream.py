"""SSE delivery of the grounded docent answer: only sentences that passed the checks are sent."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Literal

from chromadb.errors import ChromaError
from fastapi import HTTPException
from httpx import HTTPError
from langchain_anthropic import ChatAnthropic
from langchain_core.output_parsers import JsonOutputParser
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.docent import scope as docent_scope
from app.docent import service as docent_service
from app.docent.grounding import (
    Sentence,
    assemble,
    check_logged,
    context,
    direct_chat_response,
    keep_verified,
    no_evidence,
    paragraph_positions,
    retrieval_question,
    validate_response,
)
from app.docent.speech import speech_for, spoken
from app.docent.verify import _model as verifier_model
from app.docent.verify import verification_enabled, verifier_payload, verify_sentence
from app.i18n import Lang
from app.rag.classifier import Route, classify_artwork, refusal_message
from app.rag.retriever import retrieve
from app.schemas.chat import ChatRequest, ChatResponse, SpokenSentence
from app.services import catalog_service, chat_service

logger = logging.getLogger(__name__)

EventName = Literal["sentence", "done"]
ChatEvent = tuple[EventName, SpokenSentence | ChatResponse]


def _server_copy(response: ChatResponse, lang: Lang) -> list[ChatEvent]:
    """Text the server wrote itself (or already validated) goes out sentence by sentence."""
    if not response.speech:
        response.speech = speech_for(response.answer, lang)
    return [("sentence", sentence) for sentence in response.speech]


async def keepalive(events: AsyncIterator[ChatEvent], every: float = 15.0) -> AsyncIterator[ChatEvent | None]:
    """이벤트가 `every`초 동안 없으면 None을 끼워 넣는다. 스트리밍이 없는 모델(NVIDIA)은 첫 문장까지 30~60초가
    걸리는데, 화면은 45초 동안 아무 줄도 못 받으면 끊는다. 호출하는 쪽이 None을 SSE 주석으로 내보낸다."""
    iterator = events.__aiter__()
    pending = asyncio.ensure_future(iterator.__anext__())
    try:
        while True:
            done, _ = await asyncio.wait({pending}, timeout=every)
            if not done:
                yield None
                continue
            try:
                yield pending.result()
            except StopAsyncIteration:
                return
            pending = asyncio.ensure_future(iterator.__anext__())
    finally:
        if not pending.done():
            pending.cancel()


async def answer_events(
    db: Session, *, artwork_id: int, body: ChatRequest, user_id: int | None, lang: Lang = "ko"
) -> AsyncIterator[ChatEvent]:
    """Send each sentence once it is complete and checked, then the final answer."""

    # Synchronous DB and retrieval calls share one session outside the event loop.
    art = await run_in_threadpool(catalog_service.get_artwork, db, artwork_id, lang)
    route = await run_in_threadpool(classify_artwork, db, artwork_id, body.question)
    if (
        route.kind == "rag"
        and len(getattr(route, "artists", ())) <= 1
        and not getattr(route, "names", ())
        and (direct := direct_chat_response(art, body, lang)) is not None
    ):
        if lang == "en" and (
            english := await run_in_threadpool(docent_service.artist_name_en, db, art, lang)
        ):
            # 직접 답변이 만들어질 때만 작가 영어 이름을 조회해 같은 답을 영어 이름으로 다시 만든다.
            direct = direct_chat_response(art, body, lang, lambda: english) or direct
        for event in _server_copy(direct, lang):
            yield event
        if user_id is not None:
            await run_in_threadpool(
                chat_service.save_exchange,
                db,
                user_id=user_id,
                artwork_id=artwork_id,
                question=body.question,
                response=direct,
            )
        yield "done", direct
        return
    if route.kind == "rag" and not await run_in_threadpool(
        docent_scope.is_artwork_request, art, body
    ):
        response = ChatResponse(
            answer=refusal_message(Route("refuse", "off_topic"), lang),
            refused=True,
            sources=[],
        )
        for event in _server_copy(response, lang):
            yield event
        if user_id is not None:
            await run_in_threadpool(
                chat_service.save_exchange,
                db,
                user_id=user_id,
                artwork_id=artwork_id,
                question=body.question,
                response=response,
            )
        yield "done", response
        return
    if route.kind != "rag":
        response = await run_in_threadpool(
            docent_service.answer, db, artwork_id, body, user_id=user_id, lang=lang
        )
        for event in _server_copy(response, lang):
            yield event
    else:
        try:
            docs = (
                await run_in_threadpool(
                    retrieve, db, artwork_id, retrieval_question(body)
                )
            )[:40]
        except (
            ChromaError,
            HTTPError,
            ConnectionError,
            TimeoutError,
            ValueError,
            RuntimeError,
        ) as exc:
            logger.warning("retrieval failed: %s: %s", type(exc).__name__, str(exc)[:200])
            raise HTTPException(
                503, "작품 자료를 불러오지 못했어요. 잠시 후 다시 시도해 주세요."
            ) from None
        if not docs:
            logger.warning("no documents retrieved: artwork_id=%s question=%r", artwork_id, body.question[:60])
            response = ChatResponse(
                answer=no_evidence(lang),
                refused=True,
                sources=[],
            )
            for event in _server_copy(response, lang):
                yield event
        elif get_settings().llm_provider == "nvidia":
            # NVIDIA 경로는 스트리밍이 없다(시험 단계용). 완성된 답을 문장 단위로 내보낸다.
            response = await run_in_threadpool(
                docent_service.grounded_answer, db, art, body, docs, user_id, lang
            )
            for event in _server_copy(response, lang):
                yield event
        else:
            settings = get_settings()
            if settings.anthropic_api_key is None:
                raise HTTPException(503, "AI 연결 설정이 필요해요.")

            parser = JsonOutputParser(pydantic_object=docent_service.GroundedAnswer)
            preferences = await run_in_threadpool(
                docent_service.instructions, db, user_id, body.explanation_style, lang
            )
            artist_en = await run_in_threadpool(docent_service.artist_name_en, db, art, lang)
            instruction = preferences + "\n\n" + parser.get_format_instructions()
            model = ChatAnthropic(
                model=settings.assistant_model,
                api_key=settings.anthropic_api_key,
                timeout=25,
                max_retries=0,
                max_tokens=8192,
            )
            allowed = {doc.metadata["document_id"] for doc in docs}
            data = context(art, body, docs, lang, artist_en)
            verifying = verification_enabled()
            checker = verifier_model() if verifying else None  # 한 답변의 검사 호출이 연결을 함께 쓴다
            latest: dict | None = None
            passed = []
            taken = 0  # 완성되어 자료 번호 검사까지 마친 문장 수
            earlier: list[str] = []  # 검사 모델이 대명사를 풀 때 보는 앞 문장들
            # 자료 번호 검사를 통과한 문장과 그 내용 대조 태스크(검사를 껐으면 None), 답변 순서대로.
            waiting: list[tuple[Sentence, asyncio.Task | None]] = []

            def submit(item: object) -> None:
                sentence = check_logged(item, allowed)
                if sentence is None:
                    return
                task = None
                if verifying:
                    payload = verifier_payload(sentence[0], sentence[1], docs, list(earlier), data)
                    task = asyncio.create_task(verify_sentence(payload, checker))
                earlier.append(sentence[0])
                waiting.append((sentence, task))

            def ready() -> list[SpokenSentence]:
                """맨 앞부터 판정이 끝난 문장만 꺼낸다. 앞 문장이 끝나야 뒤 문장이 나간다."""
                out = []
                while waiting and (waiting[0][1] is None or waiting[0][1].done()):
                    sentence, task = waiting.pop(0)
                    if task is None or keep_verified([sentence], [task.result()]):
                        passed.append(sentence)
                        out.append(spoken(sentence[0], lang, paragraph_positions(passed)[-1]))
                return out

            try:
                async for partial in (model | parser).astream(
                    [("system", instruction), ("human", json.dumps(data, ensure_ascii=False))]
                ):
                    if not isinstance(partial, dict):
                        continue
                    latest = partial
                    items = partial.get("sentences")
                    if (
                        partial.get("refused") is not False
                        or not isinstance(items, list)
                        or not set(partial) <= {"refused", "sentences"}
                    ):
                        continue
                    # 다음 문장이 시작돼야 앞 문장이 끝난 것이다. 마지막 항목은 아직 쓰는 중일 수 있다.
                    while taken < min(len(items) - 1, 40):
                        submit(items[taken])
                        taken += 1
                    for sentence in ready():
                        yield "sentence", sentence

                items = latest.get("sentences") if isinstance(latest, dict) else None
                if (
                    isinstance(latest, dict)
                    and latest.get("refused") is False
                    and isinstance(items, list)
                    and set(latest) <= {"refused", "sentences"}
                ):
                    for item in items[taken:40]:
                        submit(item)
                    while waiting:
                        if waiting[0][1] is not None:
                            await waiting[0][1]
                        for sentence in ready():
                            yield "sentence", sentence
                    response = assemble(passed, docs, lang)
                    if response.refused:
                        logger.warning("no sentence passed: docs=%d sentences=%d", len(docs), len(items))
                        for event in _server_copy(response, lang):
                            yield event
                else:
                    try:
                        response = validate_response(latest, docs, lang)
                    except (ValueError, AttributeError, TypeError) as exc:
                        logger.warning(
                            "answer validation failed: %s: %s | docs=%d latest=%r",
                            type(exc).__name__, str(exc)[:200], len(docs), str(latest)[:200],
                        )
                        # 이미 내보낸 문장이 있으면 그 문장들로 끝낸다. 그 뒤에 '근거 없음'을 붙이지 않는다.
                        response = assemble(passed, docs, lang)
                    else:
                        logger.info("model refused: docs=%d answer=%r", len(docs), response.answer[:80])
                    if response.refused:  # 아니면 passed 의 문장들이고, 이미 내보냈다
                        for event in _server_copy(response, lang):
                            yield event
            finally:
                # 모델 스트림이 끊기거나 관람객이 화면을 떠나면 남은 검사 호출을 멈춘다.
                for _, task in waiting:
                    if task is not None and not task.done():
                        task.cancel()

    if user_id is not None:
        await run_in_threadpool(
            chat_service.save_exchange,
            db,
            user_id=user_id,
            artwork_id=artwork_id,
            question=body.question,
            response=response,
        )
    yield "done", response
