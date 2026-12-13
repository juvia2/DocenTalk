"""2026-12-13 사용자 결정: 출처가 모두 한 기관 사이트인 작품 해설·작가 소개만 그 기관을 화자(speaker)로 넘긴다."""

from types import SimpleNamespace

from app.docent.grounding import context
from app.docent.verify import verifier_payload
from app.rag.retriever import speaker
from app.repositories.document_repository import DocumentSource
from app.schemas.chat import ChatRequest


def source(doc_type="artwork_commentary", url="https://www.vangoghmuseum.nl/en/collection/s0106V1962", basis=()):
    return DocumentSource(1, "d/1", doc_type, "제목", "반 고흐 미술관", url, None, list(basis))


def test_single_source_commentary_speaks_for_its_institution():
    assert speaker(source()) == "반 고흐 미술관"
    assert speaker(source("artist_bio")) == "반 고흐 미술관"


def test_extra_pages_of_the_same_site_keep_the_speaker():
    same = [{"source_name": "관련 작품 소장처 자료", "source_url": "https://vangoghmuseum.nl/en/collection/s0195V1962"}]
    assert speaker(source(basis=same)) == "반 고흐 미술관"


def test_another_site_or_unknown_url_clears_the_speaker():
    other = [{"source_name": "관련 작품 소장처 자료", "source_url": "https://sammlung.belvedere.at/objects/1"}]
    assert speaker(source(basis=other)) is None
    assert speaker(source(basis=[{"source_name": "x", "source_url": None}])) is None
    assert speaker(source(url=None)) is None


def test_notes_and_comparisons_never_get_a_speaker():
    assert speaker(source("art_history")) is None
    assert speaker(source("artist_comparison")) is None


def chunk(speaker_name):
    return SimpleNamespace(
        metadata={"document_id": 4, "title": "t", "source_name": "미술관", "annotation": None,
                  "chunk_id": 1, "speaker": speaker_name},
        page_content="본문",
    )


def test_speaker_reaches_the_answer_and_the_checker():
    art = SimpleNamespace(title="t", artist_name="a", year="", medium="", collection="")
    ctx = context(art, ChatRequest(question="q"), [chunk("반 고흐 미술관"), chunk(None)])
    assert [s["speaker"] for s in ctx["sources"]] == ["반 고흐 미술관", None]
    payload = verifier_payload("문장.", [4], [chunk("반 고흐 미술관")], [], {})
    assert payload["sources"][0]["speaker"] == "반 고흐 미술관"
