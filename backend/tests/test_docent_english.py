"""도슨트 영어 답변: 프롬프트 언어 전환, 영어 고정 문구, 영어 후속 질문 검색어 (LLM·네트워크 호출 없음)."""

import asyncio
import re
from types import SimpleNamespace

import pytest

from app.docent import grounding, service, stream
from app.docent.grounding import (
    context,
    no_evidence,
    retrieval_question,
    validate_response,
)
from app.rag.classifier import Route
from app.rag.prompts import BASE_DOCENT_PROMPT, OUTPUT_RULES, build_system_prompt
from app.schemas.chat import ChatRequest, ChatTurn

HANGUL = re.compile("[가-힣]")
ART = SimpleNamespace(
    id=1, slug="the-night-watch", title="야경", title_en="The Night Watch", artist_id=1, artist_name="렘브란트",
    year_label="1642", medium="Oil on canvas", collection="Rijksmuseum",
)


def test_korean_prompt_is_unchanged():
    prompt = build_system_prompt("standard")
    assert prompt == build_system_prompt("standard", "ko")
    assert "한국어 존댓말" in prompt and "answer(한국어 문자열)" in prompt


def test_english_prompt_switches_answer_language():
    prompt = build_system_prompt("standard", "en")
    assert "answer(영어 문자열)" in prompt
    assert "answer(한국어 문자열)" not in prompt and "한국어 존댓말" not in prompt
    assert "title_en" in prompt and "artist_name_en" in prompt


def test_prompt_markers_exist_so_edits_fail_loudly():
    assert "한국어 존댓말로" in BASE_DOCENT_PROMPT
    assert "answer(한국어 문자열)" in OUTPUT_RULES


def test_instructions_follow_lang():
    assert "answer(영어 문자열)" in grounding.instructions(None, "standard", "en")
    assert grounding.instructions(None, "standard") == grounding.instructions(None, "standard", "ko")
    assert "answer(한국어 문자열)" in grounding.instructions(None, "standard")


def test_context_has_english_names_only_for_en():
    body = ChatRequest(question="When?")
    korean = context(ART, body, [], "ko")
    english = context(ART, body, [], "en", artist_name_en="Rembrandt van Rijn")
    assert "artist_name_en" not in korean["artwork"] and "title_en" not in korean["artwork"]
    assert english["artwork"]["artist_name_en"] == "Rembrandt van Rijn"
    assert english["artwork"]["title_en"] == "The Night Watch"


def test_no_evidence_follows_lang():
    assert no_evidence("ko") == grounding.NO_EVIDENCE_MESSAGE
    assert no_evidence("en") and not HANGUL.search(no_evidence("en"))


def test_english_follow_up_carries_previous_question():
    body = ChatRequest(
        question="Why did he use yellow?",
        history=[ChatTurn(role="user", content="When did Van Gogh paint this?")],
    )
    assert "When did Van Gogh paint this?" in retrieval_question(body)
    standalone = ChatRequest(question="Why is the sky orange?", history=body.history)
    assert retrieval_question(standalone) == "Why is the sky orange?"


def _doc():
    return SimpleNamespace(metadata={"document_id": 1}, page_content="자료")


def test_english_clarification_question_is_kept_but_other_refusals_use_english_fallback():
    docs = [_doc()]
    ask = {"answer": "Which painting do you mean?", "refused": True, "used_document_ids": []}
    assert validate_response(ask, docs, "en").answer == "Which painting do you mean?"
    nope = {"answer": "I cannot say.", "refused": True, "used_document_ids": []}
    assert validate_response(nope, docs, "en").answer == no_evidence("en")
    assert validate_response(nope, docs).answer == grounding.NO_EVIDENCE_MESSAGE


def test_recommendation_answers_follow_lang():
    works = [SimpleNamespace(title="제목", title_en="Title", reason=None)]
    assert service._similar_answer([], "ko") == "현재 이 작품과 유사한 작품 정보가 아직 준비되지 않았어요."
    assert service._personal_answer([], "ko") == "아직 충분한 취향 데이터가 쌓이지 않았어요."
    assert service._similar_answer(works, "ko") == "이 작품과 비슷한 결을 가진 작품을 더 둘러보세요. 『제목』"
    for text in (
        service._similar_answer([], "en"), service._personal_answer([], "en"),
        service._similar_answer(works, "en"), service._personal_answer(works, "en"),
    ):
        assert text and not HANGUL.search(text)
    assert "Title" in service._similar_answer(works, "en")


def _answer_patches(monkeypatch, route):
    monkeypatch.setattr(service.catalog_service, "get_artwork", lambda *a: ART)
    monkeypatch.setattr(service, "classify_artwork", lambda *a: route)
    monkeypatch.setattr(service.docent_scope, "is_artwork_request", lambda *a: True)


def test_answer_refusal_in_english(monkeypatch):
    _answer_patches(monkeypatch, Route("refuse", "off_topic"))
    response = service.answer(None, 1, ChatRequest(question="What's the weather?"), lang="en")
    assert response.refused and not HANGUL.search(response.answer)


def test_answer_without_documents_says_so_in_english(monkeypatch):
    _answer_patches(monkeypatch, Route("rag"))
    monkeypatch.setattr(service, "retrieve", lambda *a: [])
    response = service.answer(None, 1, ChatRequest(question="When did he paint this?"), lang="en")
    assert response.refused and response.answer == no_evidence("en")
    korean = service.answer(None, 1, ChatRequest(question="언제 그렸어?"))
    assert korean.answer == grounding.NO_EVIDENCE_MESSAGE


def test_stream_refusal_in_english(monkeypatch):
    _answer_patches(monkeypatch, Route("refuse", "off_topic"))
    monkeypatch.setattr(stream, "classify_artwork", lambda *a: Route("refuse", "off_topic"))

    async def collect():
        body = ChatRequest(question="What's the weather?")
        return [e async for e in stream.answer_events(None, artwork_id=1, body=body, user_id=None, lang="en")]

    events = asyncio.run(collect())
    assert events[0][0] == "token" and not HANGUL.search(events[0][1])
    assert events[-1][0] == "done" and events[-1][1].refused


@pytest.mark.parametrize("lang", ["ko", "en"])
def test_chat_route_passes_lang_to_the_service(monkeypatch, lang):
    from fastapi.testclient import TestClient

    from app.db.session import get_db
    from app.docent import service as docent_service
    from app.main import app
    from app.schemas.chat import ChatResponse

    seen = {}

    def fake_answer(db, artwork_id, body, user_id=None, lang="ko"):
        seen["lang"] = lang
        return ChatResponse(answer="ok", refused=False, sources=[])

    monkeypatch.setattr(docent_service, "answer", fake_answer)
    app.dependency_overrides[get_db] = lambda: None
    try:
        response = TestClient(app).post(f"/api/artworks/1/chat?lang={lang}", json={"question": "hi"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200 and seen["lang"] == lang
