from types import SimpleNamespace

from app.docent import service as docent
from app.docent.grounding import GroundedAnswer
from app.schemas.chat import ChatRequest


def _patch(monkeypatch, route_kind="rag"):
    monkeypatch.setattr(docent.catalog_service, "get_artwork", lambda *a: SimpleNamespace(title="작품"))
    monkeypatch.setattr(docent, "classify_artwork", lambda *a: SimpleNamespace(kind=route_kind, artists=(), names=()))
    monkeypatch.setattr(docent, "direct_chat_response", lambda *a, **k: None)
    monkeypatch.setattr(docent.docent_scope, "is_artwork_request", lambda *a: True)


def test_refusal_route_has_speech(monkeypatch):
    _patch(monkeypatch, "refuse")
    monkeypatch.setattr(docent, "refusal_message", lambda *a: "범위 밖이에요. 다른 질문을 해 주세요.")
    r = docent.answer(None, 1, ChatRequest(question="x"))
    assert [s.text for s in r.speech] == ["범위 밖이에요.", "다른 질문을 해 주세요."]


def test_validation_failure_fallback_has_speech(monkeypatch):
    _patch(monkeypatch)
    doc = SimpleNamespace(metadata={"document_id": 4})
    monkeypatch.setattr(docent, "retrieve", lambda *a: [doc])
    monkeypatch.setattr(docent, "instructions", lambda *a: "")
    monkeypatch.setattr(docent, "context", lambda *a: {})
    monkeypatch.setattr(docent, "artist_name_en", lambda *a: None)
    monkeypatch.setattr(docent, "generate", lambda *a: GroundedAnswer(refused=True, sentences=[
        {"text": "확인할 수 없어요.", "document_ids": [4]}]))
    r = docent.answer(None, 1, ChatRequest(question="x"))
    assert r.refused and r.speech
