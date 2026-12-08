import json

from app.schemas.chat import Source
from scripts.preprocess import art_history_warnings, read_comparisons, validate


def _note(**over) -> dict:
    return {
        "doc_key": "_art-history/impressionism", "doc_type": "art_history", "title": "인상주의",
        "content": "가" * 300, "artist_slugs": ["claude-monet"], "artwork_slug": None,
        "source_url": "http://vocab.getty.edu/aat/300021503", "source_name": "AAT", "license": "ODC-By",
        "lang": "ko", "topic": "사조", "related_artwork_slugs": [], "needs_review": True,
        "basis_doc_keys": ["claude-monet/bio"], "basis_external_sources": [],
    } | over


def _cat(*notes: dict) -> dict:
    bio = {
        "doc_key": "claude-monet/bio", "doc_type": "artist_bio", "title": "모네", "content": "가" * 300,
        "artist_slugs": ["claude-monet"], "artwork_slug": None, "source_url": "https://example.org",
        "lang": "ko", "topic": None, "related_artwork_slugs": [],
    }
    return {
        "movements": [{"slug": "impressionism"}, {"slug": "baroque"}],
        "artists": {s: {"slug": s, "name": s, "movement_slug": m}
                    for s, m in (("claude-monet", "impressionism"), ("rembrandt", "baroque"))},
        "artworks": {}, "aliases": {}, "documents": [bio, *notes],
    }


def test_note_folder_is_read_with_its_own_key_prefix_and_basis(tmp_path):
    folder = tmp_path / "_art-history"
    folder.mkdir()
    (folder / "x.md").write_text("본문", encoding="utf-8")
    basis = [{"source_name": "AAT", "source_url": "http://vocab.getty.edu/aat/1"}]
    (folder / "sources.art-history.json").write_text(json.dumps({"x.md": {
        "doc_type": "art_history", "topic": "사조", "title": "제목", "artist_slugs": ["claude-monet"],
        "source_url": "http://vocab.getty.edu/aat/1", "lang": "ko", "needs_review": True,
        "basis_doc_keys": ["claude-monet/bio"], "basis_external_sources": basis,
    }}), encoding="utf-8")
    cat = {"documents": []}
    read_comparisons(folder, cat)
    read_comparisons(tmp_path / "missing", cat)  # 폴더가 없어도 실패하지 않는다
    [d] = cat["documents"]
    assert d["doc_key"] == "_art-history/x"
    assert (d["doc_type"], d["topic"], d["needs_review"]) == ("art_history", "사조", True)
    assert d["basis_doc_keys"] == ["claude-monet/bio"]
    assert d["basis_external_sources"] == basis


def test_note_needs_an_artist_and_a_known_topic():
    errors = validate(_cat(_note(artist_slugs=[]), _note(doc_key="_art-history/y", topic="잡담")))
    assert any("_art-history/impressionism" in e and "작가" in e for e in errors)
    assert any("_art-history/y" in e and "topic" in e for e in errors)
    assert not [e for e in validate(_cat(_note())) if "_art-history" in e]
    assert not [e for e in validate(_cat(_note(topic="흐름·연표"), _note(doc_key="_art-history/y", topic="교류·제도"))) if "topic" in e]


def test_warnings_name_what_the_notes_do_not_cover_yet():
    out = "\n".join(art_history_warnings(_cat(_note())))
    assert "rembrandt: 연결된 미술사 노트 없음" in out
    assert "사조 baroque: 미술사 노트 없음" in out
    assert "rembrandt: 어느 미술사 노트의 근거에도 없음" in out
    assert "claude-monet" not in out and "impressionism" not in out


def test_answer_sources_accept_art_history_documents():
    s = Source(document_id=1, title="인상주의", doc_type="art_history", source_name=None, source_url=None, license=None)
    assert s.doc_type == "art_history"


def test_license_longer_than_the_database_column_is_an_error():
    errors = validate(_cat(_note(license="가" * 101)))
    assert any("license" in e and "100자" in e for e in errors)
