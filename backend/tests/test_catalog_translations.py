"""영어 번역 저장소: 공개 조건(한국어 해시 + 사용자 승인)과 전처리 합치기."""

import json

from scripts import preprocess
from scripts.catalog_translations import (
    public_text,
    read_translations,
    sha256_text,
    stale_reason,
)


def entry(ko, en="Hello", approved=True, en_edit=False):
    e = {"text": en, "ko_sha256": sha256_text(ko), "model": "m", "drafted_at": "2026-12-06T00:00:00", "review": None}
    if approved:
        e["review"] = {"by": "ju", "at": "2026-12-06T00:00:00", "en_sha256": sha256_text("Hello")}
    if en_edit:
        e["text"] = "Hello!"
    return e


def test_public_text_requires_matching_hashes():
    assert public_text(entry("한"), "한") == "Hello"
    assert public_text(entry("한"), "한 바뀜") is None  # 한국어가 바뀜
    assert public_text(entry("한", approved=False), "한") is None  # 미승인
    assert public_text(entry("한", en_edit=True), "한") is None  # 승인 뒤 영어 수정
    assert public_text(None, "한") is None
    assert public_text(entry("한"), None) is None
    assert public_text(entry("한"), "") is None


def test_stale_reason_names_the_cause():
    assert stale_reason(entry("한"), "한") is None
    assert stale_reason(entry("한"), "한 바뀜") == "원문 변경"
    assert stale_reason(entry("한", approved=False), "한") == "승인 없음"
    assert stale_reason(entry("한", en_edit=True), "한") == "승인 뒤 영어 수정"
    assert stale_reason(None, "한") is None  # 번역이 아직 없는 것은 낡은 것이 아니다
    assert stale_reason(entry("한"), None) == "원문 없음"


def _cat():
    return {
        "artworks": {"a": {"slug": "a", "description": "한"}, "b": {"slug": "b", "description": "둘"}},
        "artists": {"x": {"slug": "x", "summary": "요약"}},
        "movements": [{"slug": "m", "description": ""}, {"slug": "n", "description": "사조 설명"}],
    }


def test_apply_translations_fills_every_row_and_warns_about_stale_ones():
    preprocess.warnings.clear()
    cat = _cat()
    preprocess.apply_translations(
        cat,
        {
            "artworks": {"a": {"description": entry("한")}, "b": {"description": entry("바뀌기 전")}},
            "artists": {},
            "movements": {"n": {"description": entry("사조 설명")}},
        },
    )
    assert cat["artworks"]["a"]["description_en"] == "Hello"
    assert cat["artworks"]["b"]["description_en"] is None
    assert cat["artists"]["x"]["summary_en"] is None
    assert [m["description_en"] for m in cat["movements"]] == [None, "Hello"]
    assert any("artworks/b/description" in w and "원문 변경" in w for w in preprocess.warnings)
    assert not any("artworks/a/description" in w for w in preprocess.warnings)


def test_unapproved_drafts_are_counted_in_one_warning():
    preprocess.warnings.clear()
    cat = _cat()
    drafts = {"a": {"description": entry("한", approved=False)}, "b": {"description": entry("둘", approved=False)}}
    preprocess.apply_translations(cat, {"artworks": drafts, "artists": {}, "movements": {}})
    assert cat["artworks"]["a"]["description_en"] is None
    pending = [w for w in preprocess.warnings if "승인 대기" in w]
    assert len(pending) == 1 and "2건" in pending[0]


def test_translation_for_missing_target_warns():
    preprocess.warnings.clear()
    cat = _cat()
    preprocess.apply_translations(cat, {"artworks": {"zzz": {"description": entry("한")}}, "artists": {}, "movements": {}})
    assert any("artworks/zzz" in w and "대상이 없음" in w for w in preprocess.warnings)


def test_missing_file_means_no_translations(tmp_path):
    assert read_translations(tmp_path / "none.json") == {"artworks": {}, "artists": {}, "movements": {}}


def test_read_translations_fills_missing_sections(tmp_path):
    path = tmp_path / "t.json"
    path.write_text(json.dumps({"artworks": {"a": {}}}), encoding="utf-8")
    assert read_translations(path) == {"artworks": {"a": {}}, "artists": {}, "movements": {}}
