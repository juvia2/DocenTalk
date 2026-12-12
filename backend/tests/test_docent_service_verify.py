"""스트리밍이 아닌 답변 경로: 검사 모델이 켜져 있을 때만 문장을 대조한다."""

from types import SimpleNamespace

import pytest
from langchain_core.documents import Document

from app.docent import service as docent
from app.docent.verify import Verdict
from app.schemas.chat import ChatRequest


@pytest.fixture
def rag(monkeypatch):
    art = SimpleNamespace(id=1, slug="work", title="작품", artist_name="작가", year_label="1889")
    doc = Document(
        page_content="근거 문서",
        metadata={"document_id": 2, "title": "작품 해설", "doc_type": "artwork_commentary",
                  "source_name": "미술관", "source_url": None, "license": None, "annotation": None},
    )
    monkeypatch.setattr(docent.catalog_service, "get_artwork", lambda *a: art)
    monkeypatch.setattr(docent, "classify_artwork", lambda *a: SimpleNamespace(kind="rag"))
    monkeypatch.setattr(docent.docent_scope, "is_artwork_request", lambda *a: True)
    monkeypatch.setattr(docent, "instructions", lambda *a: "")
    monkeypatch.setattr(docent, "artist_name_en", lambda *a: None)
    monkeypatch.setattr(docent, "retrieve", lambda *a: [doc])
    monkeypatch.setattr(
        docent, "generate",
        lambda *a: docent.GroundedAnswer(refused=False, sentences=[
            {"text": "가.", "document_ids": [2]}, {"text": "나.", "document_ids": [2]},
        ]),
    )
    return doc


def test_empty_verifier_model_skips_verification(rag, monkeypatch):
    monkeypatch.setattr(docent, "verification_enabled", lambda: False)
    monkeypatch.setattr(docent, "verify_sentences", lambda payloads: pytest.fail("검사를 껐는데 검사 모델을 부름"))
    assert docent.answer(None, 1, ChatRequest(question="설명해 줘")).answer == "가. 나."


def test_answer_passes_earlier_sentences_and_question(rag, monkeypatch):
    seen = []
    monkeypatch.setattr(docent, "verification_enabled", lambda: True)
    monkeypatch.setattr(
        docent, "verify_sentences",
        lambda payloads: seen.extend(payloads) or [
            Verdict(verdict="fail", rule=1, reason="x"), Verdict(verdict="pass", rule=0, reason=""),
        ],
    )
    response = docent.answer(None, 1, ChatRequest(question="설명해 줘"))
    assert response.answer == "나." and not response.refused
    assert [p["sentence"] for p in seen] == ["가.", "나."]
    assert seen[0]["earlier_sentences"] == [] and seen[1]["earlier_sentences"] == ["가."]  # 불합격된 앞 문장도 맥락으로 준다
    assert seen[1]["question"] == "설명해 줘" and seen[1]["artwork"]["title"] == "작품"
    assert [s["text"] for s in seen[1]["sources"]] == ["근거 문서"]
