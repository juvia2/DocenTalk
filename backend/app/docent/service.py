"""Grounded artwork answers with explicit style preferences and verified citations."""

import json
import logging

import httpx
from anthropic import APIError as GenerationAPIError
from chromadb.errors import ChromaError
from fastapi import HTTPException
from httpx import HTTPError
from langchain_anthropic import ChatAnthropic
from langchain_core.exceptions import OutputParserException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.clients import nvidia_client
from app.core.config import get_settings
from app.docent import scope as docent_scope
from app.docent.grounding import (
    GroundedAnswer,
    context,
    direct_chat_response,
    no_evidence,
    retrieval_question,
    validate_response,
)
from app.docent.grounding import instructions as grounding_instructions
from app.docent.speech import speech_for
from app.docent.verify import verification_enabled, verifier_payload, verify_sentences
from app.i18n import Lang, msg
from app.rag.classifier import Route, classify_artwork, refusal_message
from app.rag.retriever import retrieve
from app.repositories import catalog_repository
from app.schemas.chat import ChatResponse
from app.services import (
    catalog_service,
    mypage_service,
    recommendation_service,
)

logger = logging.getLogger(__name__)


def instructions(db, user_id, explanation_style=None, lang: Lang = "ko"):
    preference = mypage_service.preference(db, user_id) if user_id else None
    return grounding_instructions(preference, explanation_style, lang)


def artist_name_en(db, art, lang: Lang) -> str | None:
    """영어 답변이 쓸 작가 영어 이름. 한국어 답변은 조회하지 않는다."""
    if lang != "en":
        return None
    artist = catalog_repository.get_artists(db, [art.artist_id]).get(art.artist_id)
    return artist.name_en if artist else None


def generate(schema, instruction, data):
    settings = get_settings()
    if settings.llm_provider == "nvidia":
        try:
            return nvidia_client.structured(schema, instruction, data)
        except (httpx.HTTPError, ValueError, TimeoutError) as exc:
            logger.warning("generation failed: %s: %s", type(exc).__name__, str(exc)[:200])
            raise HTTPException(503, "AI 응답을 완료하지 못했어요. 다시 시도해 주세요.") from None
    if settings.anthropic_api_key is None:
        raise HTTPException(503, "AI 연결 설정이 필요해요.")
    try:
        llm = ChatAnthropic(
            model=settings.assistant_model,
            api_key=settings.anthropic_api_key,
            timeout=25,
            max_retries=0,
            max_tokens=8192,
        )
        return llm.with_structured_output(schema, method="json_schema").invoke(
            [("system", instruction), ("human", json.dumps(data, ensure_ascii=False))]
        )
    except (GenerationAPIError, OutputParserException, ValidationError, TimeoutError) as exc:
        logger.warning("generation failed: %s: %s", type(exc).__name__, str(exc)[:200])
        raise HTTPException(503, "AI 응답을 완료하지 못했어요. 다시 시도해 주세요.") from None


def _similar_answer(works, lang: Lang = "ko") -> str:
    if not works:
        return msg("similar_none", lang)
    return f"{msg('similar_more', lang)} {_titles(works, lang)}"


def _title(work, lang: Lang) -> str:
    """한국어는 『제목』, 영어는 영어 제목(없으면 한국어 제목)을 “ ”로 감싼다."""
    if lang == "en":
        return f"“{getattr(work, 'title_en', None) or work.title}”"
    return f"『{work.title}』"


def _titles(works, lang: Lang = "ko") -> str:
    return " · ".join(_title(work, lang) for work in works[:3])


def _personal_answer(works, lang: Lang = "ko") -> str:
    if not works:
        return msg("personal_none", lang)
    # 추천 이유(reason)는 한국어로만 만들어지므로 영어 답변에서는 제목만 보인다.
    items = [
        f"{_title(work, lang)} — {work.reason}" if lang == "ko" and work.reason else _title(work, lang)
        for work in works[:3]
    ]
    return f"{msg('personal_lead', lang)} " + " · ".join(items)


def _reply(text: str, lang: Lang, refused: bool = False) -> ChatResponse:
    return ChatResponse(answer=text, refused=refused, sources=[], speech=speech_for(text, lang))


def answer(db: Session, artwork_id, body, user_id=None, lang: Lang = "ko"):
    art = catalog_service.get_artwork(db, artwork_id, lang)
    route = classify_artwork(db, artwork_id, body.question)
    if route.kind in ("refuse", "other_artist"):
        return _reply(refusal_message(route, lang), lang, refused=True)
    if (
        route.kind == "rag"
        and len(getattr(route, "artists", ())) <= 1
        and not getattr(route, "names", ())
        and (direct := direct_chat_response(art, body, lang, lambda: artist_name_en(db, art, lang))) is not None
    ):
        return direct
    if not docent_scope.is_artwork_request(art, body):
        return _reply(refusal_message(Route("refuse", "off_topic"), lang), lang, refused=True)
    if route.kind in ("recommend_similar", "recommend_personal"):
        if route.kind == "recommend_personal" and user_id is None:
            works = recommendation_service.similar(db, artwork_id=artwork_id)
            login_hint = msg("login_hint", lang)
            return _reply(
                (
                    f"{login_hint} {msg('login_similar_lead', lang)} {_titles(works, lang)}"
                    if works
                    else f"{login_hint} {_similar_answer(works, lang)}"
                ),
                lang,
            )
        works = (
            recommendation_service.recommend_artworks(db, user_id=user_id)
            if route.kind == "recommend_personal"
            else recommendation_service.similar(db, artwork_id=artwork_id)
        )
        return _reply(
            (
                _personal_answer(works, lang)
                if route.kind == "recommend_personal"
                else _similar_answer(works, lang)
            ),
            lang,
        )
    try:
        docs = retrieve(db, artwork_id, retrieval_question(body))[:40]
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
        return _reply(no_evidence(lang), lang, refused=True)
    return grounded_answer(db, art, body, docs, user_id, lang)


def grounded_answer(db: Session, art, body, docs, user_id, lang: Lang):
    """검색된 자료로 완성된 답 하나를 만든다. 스트리밍이 없는 NVIDIA 경로도 여기를 쓴다."""
    data = context(art, body, docs, lang, artist_name_en(db, art, lang))
    draft = generate(GroundedAnswer, instructions(db, user_id, body.explanation_style, lang), data)

    def verify(sentences):
        # 앞 문장은 판정과 상관없이 모두 준다. 대명사가 가리키는 대상을 푸는 데만 쓰인다.
        return verify_sentences([
            verifier_payload(text, ids, docs, [earlier for earlier, *_ in sentences[:index]], data)
            for index, (text, ids) in enumerate(sentences)
        ])

    try:
        response = validate_response(
            draft.model_dump(), docs, lang, verify if verification_enabled() else None
        )
    except (ValueError, AttributeError) as exc:
        logger.warning(
            "answer validation failed: %s: %s | docs=%d draft.refused=%s sentences=%d",
            type(exc).__name__, str(exc)[:200], len(docs), draft.refused, len(draft.sentences),
        )
        return _reply(no_evidence(lang), lang, refused=True)
    if response.refused:
        logger.info(
            "model refused: docs=%d draft.refused=%s sentences=%d answer=%r",
            len(docs), draft.refused, len(draft.sentences), response.answer[:80],
        )
    return response
