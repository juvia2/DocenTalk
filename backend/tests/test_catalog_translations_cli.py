"""번역 검수표와 승인 명령."""

import json
from datetime import UTC, datetime

import pytest

from scripts import catalog_translations as ct
from scripts.catalog_translations import public_text, sha256_text

NOW = datetime(2026, 12, 6, 9, 0, 0, tzinfo=UTC)
KO = {"artworks/a/description": "한", "artworks/b/description": "둘", "artists/x/summary": "요약"}


def draft(ko, en="Hello"):
    return {"text": en, "ko_sha256": sha256_text(ko), "model": "m", "drafted_at": "2026-12-06T00:00:00", "review": None}


def translations():
    return {
        "artworks": {"a": {"description": draft("한")}, "b": {"description": draft("바뀌기 전")}},
        "artists": {"x": {"summary": draft("요약")}},
        "movements": {},
    }


def test_approve_marks_matching_current_entries_and_skips_stale():
    t = translations()
    approved, skipped = ct.approve(t, ["artworks/*"], "ju", NOW, KO)
    assert approved == ["artworks/a/description"]
    assert skipped == ["artworks/b/description"]  # 한국어가 바뀐 번역은 승인하지 않는다
    assert t["artworks"]["a"]["description"]["review"] == {
        "by": "ju", "at": NOW.isoformat(), "en_sha256": sha256_text("Hello"),
    }
    assert t["artworks"]["b"]["description"]["review"] is None
    assert t["artists"]["x"]["summary"]["review"] is None  # 패턴 밖


def test_approved_entry_becomes_public():
    t = translations()
    ct.approve(t, ["*"], "ju", NOW, KO)
    assert public_text(t["artworks"]["a"]["description"], "한") == "Hello"


def test_reviewer_is_required(capsys):
    with pytest.raises(SystemExit):
        ct.main(["approve", "artworks/*"])


def test_sheet_shows_both_languages_and_status():
    t = translations()
    ct.approve(t, ["artworks/a/*"], "ju", NOW, KO)
    text = ct.sheet(t, KO)
    assert "artworks/a/description" in text and "한" in text and "Hello" in text
    assert "승인됨" in text and "원문 변경" in text


def test_sheet_can_be_limited_to_keys():
    text = ct.sheet(translations(), KO, keys=["artists/x/summary"])
    assert "artists/x/summary" in text and "artworks/a/description" not in text


def test_save_and_reload_roundtrip(tmp_path):
    path = tmp_path / "t.json"
    t = translations()
    ct.save_translations(path, t)
    assert ct.read_translations(path) == t
    assert json.loads(path.read_text(encoding="utf-8"))["artworks"]["a"]["description"]["text"] == "Hello"
    assert not list(tmp_path.glob("*.tmp"))  # 임시 파일이 남지 않는다


def test_ko_texts_reads_final_korean_values_from_processed_data():
    ko = ct.ko_texts()
    assert any(k.startswith("artworks/") and k.endswith("/description") for k in ko)
    assert any(k.startswith("artists/") and k.endswith("/summary") for k in ko)
    assert all(v for v in ko.values())  # 빈 값은 제외


def test_approve_by_artist_approves_only_that_artists_texts(tmp_path, monkeypatch):
    data = {"artworks": {"a": {"description": draft("가")}, "b": {"description": draft("나")}},
            "artists": {"x": {"summary": draft("다")}}, "movements": {}}
    path = tmp_path / "t.json"
    ct.save_translations(path, data)
    works = [{"slug": "a", "artist_slug": "x"}, {"slug": "b", "artist_slug": "y"}]
    monkeypatch.setattr("scripts.preprocess.TRANSLATIONS", path)
    monkeypatch.setattr("scripts.preprocess.load_processed", lambda name: works)
    monkeypatch.setattr(ct, "ko_texts", lambda: {
        "artworks/a/description": "가", "artworks/b/description": "나", "artists/x/summary": "다"})
    assert ct.main(["approve", "--artist", "x", "--reviewer", "ju"]) == 0
    saved = json.loads(path.read_text())
    assert saved["artworks"]["a"]["description"]["review"]["by"] == "ju"
    assert saved["artists"]["x"]["summary"]["review"]["by"] == "ju"
    assert saved["artworks"]["b"]["description"]["review"] is None
    with pytest.raises(SystemExit):
        ct.main(["approve", "--reviewer", "ju"])  # 대상을 정하지 않으면 아무것도 승인하지 않는다
