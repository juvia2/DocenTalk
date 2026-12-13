"""평가 기록에 검사 모델이 떨어뜨린 문장과 이유가 남는다."""

from types import SimpleNamespace

from langchain_core.documents import Document

from app.docent import service as docent
from app.docent.verify import Verdict
from scripts import eval_docent


class FakeSession:
    def execute(self, *args):
        return SimpleNamespace(all=lambda: [("work", 1)])

    def rollback(self):
        pass


def test_row_records_sentences_dropped_by_the_verifier(monkeypatch):
    doc = Document(
        page_content="근거 문서",
        metadata={"document_id": 2, "title": "작품 해설", "doc_type": "artwork_commentary",
                  "source_name": "미술관", "source_url": None, "license": None, "annotation": None},
    )
    art = SimpleNamespace(id=1, slug="work", title="작품", artist_name="작가")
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
    monkeypatch.setattr(docent, "verification_enabled", lambda: True)
    monkeypatch.setattr(
        docent, "verify_sentences",
        lambda payloads: [Verdict(verdict="pass", rule=0, reason=""), Verdict(verdict="fail", rule=2, reason="x")],
    )
    case = {"id": "c1", "category": "t", "artwork_slug": "work", "question": "설명해 줘", "expected_refused": False}
    row = eval_docent.evaluate(FakeSession(), [case])[0]
    assert "execution_error" not in row
    assert row["response"]["answer"] == "가."
    assert row["dropped"] == [{"text": "나.", "rule": 2, "reason": "x"}]
    assert row["verifier_version"] == "docent-verifier-1.3.0"
    assert docent.verify_sentences.__name__ == "<lambda>"  # 평가가 끝나면 감싼 함수를 되돌린다


def test_row_has_no_dropped_sentences_when_verification_is_off(monkeypatch):
    monkeypatch.setattr(eval_docent.docent_service, "answer", lambda *a, **k: SimpleNamespace(
        refused=False, sources=[], answer="가.", model_dump=lambda mode: {"answer": "가."}))
    case = {"id": "c1", "category": "t", "artwork_slug": "work", "question": "설명해 줘", "expected_refused": False}
    row = eval_docent.evaluate(FakeSession(), [case])[0]
    assert row["dropped"] == [] and row["verifier_version"] is None
