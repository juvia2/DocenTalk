"""AI 도슨트 답변에는 이모지를 쓰지 않는다 (사용자가 쓰는 감상 글은 대상이 아니다)."""

import asyncio
from types import SimpleNamespace

import pytest

from app.docent import stream
from app.docent.grounding import validate_response
from app.rag.prompts import build_system_prompt
from app.schemas.chat import ChatRequest

DOC = SimpleNamespace(
    metadata={"document_id": 4, "title": "해설", "doc_type": "artwork_commentary", "source_name": "미술관",
              "source_url": None, "license": None},
    page_content="자료",
)


@pytest.mark.parametrize("style", ["easy", "standard", "deep"])
@pytest.mark.parametrize("lang", ["ko", "en"])
def test_prompt_forbids_emoji_outright(style, lang):
    prompt = build_system_prompt(style, lang)
    assert "이모지와 이모티콘은 어떤 경우에도 쓰지 않습니다" in prompt
    assert "과한 이모지" not in prompt


@pytest.mark.parametrize(
    "raw, clean",
    [
        ("밤하늘이에요 😊.", "밤하늘이에요."),
        ("✨ 노란 별 ⭐️ 이 빛나요 👨‍👩‍👧 🇰🇷 👍🏽", "노란 별 이 빛나요"),
        ("1️⃣ 구도 ✅", "1 구도"),
        ("《키스》(1908–1909) · ‘황금’ © 70×50 cm → 25%", "《키스》(1908–1909) · ‘황금’ © 70×50 cm → 25%"),
    ],
)
def test_final_answer_has_no_emoji(raw, clean):
    draft = {"refused": False, "sentences": [{"text": raw, "document_ids": [4]}]}
    assert validate_response(draft, [DOC]).answer == clean


def test_emoji_only_sentence_is_dropped():
    raw = {"refused": False, "sentences": [{"text": "😊👍", "document_ids": [4]}, {"text": "밤 하늘.", "document_ids": [4]}]}
    assert validate_response(raw, [DOC]).answer == "밤 하늘."


def test_emoji_only_answer_is_refused():
    draft = {"refused": False, "sentences": [{"text": "😊👍", "document_ids": [4]}]}
    assert validate_response(draft, [DOC]).refused


def test_streamed_text_never_contains_emoji(monkeypatch):
    monkeypatch.setattr(stream.catalog_service, "get_artwork", lambda *a: SimpleNamespace(title="작품"))
    monkeypatch.setattr(stream, "classify_artwork", lambda *a: SimpleNamespace(kind="rag"))
    monkeypatch.setattr(stream.docent_scope, "is_artwork_request", lambda *a: True)
    monkeypatch.setattr(stream, "retrieve", lambda *a: [DOC])
    monkeypatch.setattr(stream, "get_settings", lambda: SimpleNamespace(anthropic_api_key="k", assistant_model="m", llm_provider="claude"))
    monkeypatch.setattr(stream.docent_service, "instructions", lambda *a: "")

    class FakeModel:
        def __init__(self, **kwargs):
            pass

        def __or__(self, parser):
            return self

        async def astream(self, messages):
            yield {"refused": False, "sentences": [{"text": "밤 😊"}]}
            yield {"refused": False, "sentences": [{"text": "밤 😊 하늘 ✨.", "document_ids": [4]}]}

    monkeypatch.setattr(stream, "ChatAnthropic", FakeModel)

    async def collect():
        body = ChatRequest(question="무엇인가요?")
        return [e async for e in stream.answer_events(None, artwork_id=1, body=body, user_id=None)]

    events = asyncio.run(collect())
    assert [p.text for name, p in events if name == "sentence"] == ["밤 하늘."]
    assert events[-1][1].answer == "밤 하늘."
