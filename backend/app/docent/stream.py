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
    context,
    direct_chat_response,
    no_evidence,
    retrieval_question,
    strip_emoji,
    validate_response,
)
from app.i18n import Lang
from app.rag.classifier import Route, classify_artwork, refusal_message
from app.rag.retriever import retrieve
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import catalog_service, chat_service

logger = logging.getLogger(__name__)

EventName = Literal["token", "replace", "done"]
ChatEvent = tuple[EventName, str | ChatResponse]


async def answer_events(
    db: Session, *, artwork_id: int, body: ChatRequest, user_id: int | None, lang: Lang = "ko"
) -> AsyncIterator[ChatEvent]:
    """Stream provisional text, then replace it with a validated final answer."""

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
        yield "token", direct.answer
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
        yield "token", response.answer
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
        yield "token", response.answer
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
            yield "token", response.answer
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
            latest: dict | None = None
            shown = ""
            async for partial in (model | parser).astream(
                [
                    ("system", instruction),
                    ("human", json.dumps(context(art, body, docs, lang, artist_en), ensure_ascii=False)),
                ]
            ):
                if not isinstance(partial, dict):
                    continue
                latest = partial
                parts = [
                    t for s in partial.get("sentences") or []
                    if isinstance(s, dict) and isinstance(t := s.get("text"), str)
                ]
                if not parts or (text := strip_emoji(" ".join(parts))) == shown:
                    continue
                if text.startswith(shown):
                    yield "token", text[len(shown):]
                else:
                    yield "replace", text
                shown = text

            try:
                response = validate_response(latest, docs, lang)
            except (ValueError, AttributeError, TypeError) as exc:
                logger.warning(
                    "answer validation failed: %s: %s | docs=%d latest=%r",
                    type(exc).__name__, str(exc)[:200], len(docs), str(latest)[:200],
                )
                response = ChatResponse(
                    answer=no_evidence(lang),
                    refused=True,
                    sources=[],
                )
            else:
                if response.refused:
                    logger.warning(
                        "model refused: docs=%d answer=%r",
                        len(docs), response.answer[:80],
                    )
            if response.answer != shown:
                yield "replace", response.answer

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
