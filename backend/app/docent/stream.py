"""SSE delivery of the same grounded docent answer contract as the JSON route."""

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
    assemble,
    check_carrying,
    context,
    direct_chat_response,
    no_evidence,
    retrieval_question,
    validate_response,
)
from app.docent.speech import speech_for, spoken
from app.i18n import Lang
from app.rag.classifier import Route, classify_artwork, refusal_message
from app.rag.prompts import parse_grounded_draft
from app.rag.retriever import retrieve
from app.schemas.chat import ChatRequest, ChatResponse, SpokenSentence
from app.services import catalog_service, chat_service

logger = logging.getLogger(__name__)

EventName = Literal["sentence", "done"]
ChatEvent = tuple[EventName, SpokenSentence | ChatResponse]


async def answer_events(
    db: Session, *, artwork_id: int, body: ChatRequest, user_id: int | None, lang: Lang = "ko"
) -> AsyncIterator[ChatEvent]:
    """Stream each sentence once it is complete and grounded, then the assembled final answer."""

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
        for sentence in direct.speech:
            yield "sentence", sentence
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
        answer = refusal_message(Route("refuse", "off_topic"), lang)
        response = ChatResponse(answer=answer, refused=True, sources=[], speech=speech_for(answer, lang))
        for sentence in response.speech:
            yield "sentence", sentence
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
        for sentence in response.speech:
            yield "sentence", sentence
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
            answer = no_evidence(lang)
            response = ChatResponse(answer=answer, refused=True, sources=[], speech=speech_for(answer, lang))
            for sentence in response.speech:
                yield "sentence", sentence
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
            latest: dict | None = None
            passed: list[tuple[str, tuple[int, ...], bool]] = []
            checked = 0  # sentence items already checked; never re-sent
            carry = False
            async for partial in (model | parser).astream(
                [
                    ("system", instruction),
                    ("human", json.dumps(context(art, body, docs, lang, artist_en), ensure_ascii=False)),
                ]
            ):
                if not isinstance(partial, dict):
                    continue
                latest = partial
                items = partial.get("sentences")
                # Only a well-formed, explicit non-refusal streams; the last item may still be growing.
                if (
                    partial.get("refused") is not False
                    or not isinstance(items, list)
                    or not set(partial) <= {"refused", "sentences"}
                ):
                    continue
                items = items[:40]
                for item in items[checked:-1]:
                    sentence, carry = check_carrying(item, allowed, carry)
                    if sentence is not None:
                        passed.append(sentence)
                        yield "sentence", spoken(sentence[0], lang)
                checked = max(checked, len(items) - 1)

            model_refused = False
            try:
                draft = parse_grounded_draft(json.dumps(latest, ensure_ascii=False))
                if draft.refused:
                    model_refused = True
                    response = validate_response(latest, docs, lang)
                else:
                    for item in draft.sentences[checked:]:
                        sentence, carry = check_carrying(item, allowed, carry)
                        if sentence is not None:
                            passed.append(sentence)
                            yield "sentence", spoken(sentence[0], lang)
                    response = assemble(passed, docs, lang)
            except (ValueError, AttributeError, TypeError) as exc:
                logger.warning(
                    "answer validation failed: %s: %s | docs=%d latest=%r",
                    type(exc).__name__, str(exc)[:200], len(docs), str(latest)[:200],
                )
                if passed:  # verified sentences already went out; never follow them with "no evidence"
                    response = assemble(passed, docs, lang)
                else:
                    answer = no_evidence(lang)
                    response = ChatResponse(answer=answer, refused=True, sources=[], speech=speech_for(answer, lang))
            if response.refused:  # nothing the model wrote went out; only the server copy is said
                for sentence in response.speech:
                    yield "sentence", sentence
                logger.warning(
                    "%s: docs=%d answer=%r",
                    "model refused" if model_refused else "no sentence passed",
                    len(docs), response.answer[:80],
                )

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
