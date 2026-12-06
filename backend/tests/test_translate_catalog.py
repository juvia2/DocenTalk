"""번역 초안 스크립트: 대상 고르기, 프롬프트·결과 검증, 승인 초기화 (네트워크 없음)."""

import json
from datetime import UTC, datetime

import pytest

from scripts import translate_catalog as tc
from scripts.catalog_translations import public_text, sha256_text

NOW = datetime(2026, 12, 6, 9, 0, 0, tzinfo=UTC)
KO = {"artworks/a/description": "한", "artworks/b/description": "둘", "artists/x/summary": "요약"}


def approved_entry(ko, en="Hello"):
    return {
        "text": en, "ko_sha256": sha256_text(ko), "model": "m", "drafted_at": "2026-12-05T00:00:00",
        "review": {"by": "ju", "at": "2026-12-05T00:00:00", "en_sha256": sha256_text(en)},
    }


def test_pending_picks_missing_and_changed_only():
    t = {
        "artworks": {"a": {"description": approved_entry("한")}, "b": {"description": approved_entry("바뀌기 전")}},
        "artists": {}, "movements": {},
    }
    assert tc.pending(t, KO) == ["artists/x/summary", "artworks/b/description"]  # a 는 한국어가 그대로라 건드리지 않는다


def test_pending_respects_only_patterns():
    t = {"artworks": {}, "artists": {}, "movements": {}}
    assert tc.pending(t, KO, only=["artworks/a/*"]) == ["artworks/a/description"]


def test_draft_one_passes_names_and_returns_text():
    seen = {}

    def call(system, user):
        seen["system"], seen["user"] = system, user
        return "A painting of two people."

    out = tc.draft_one("두 사람을 그린 그림", {"title_en": "The Kiss", "artist_name_en": "Gustav Klimt"}, call)
    assert out == "A painting of two people."
    assert "The Kiss" in seen["user"] and "Gustav Klimt" in seen["user"] and "두 사람을 그린 그림" in seen["user"]
    assert "그대로" in seen["system"]  # 이름은 주어진 영어 표기를 그대로 쓰라는 지시


@pytest.mark.parametrize("bad", ["", "   ", "English with 한글 left over"])
def test_draft_one_rejects_empty_or_korean_results(bad):
    with pytest.raises(ValueError):
        tc.draft_one("한", {}, lambda system, user: bad)


def test_merge_draft_creates_unapproved_entry():
    t = {"artworks": {}, "artists": {}, "movements": {}}
    tc.merge_draft(t, "artworks/a/description", "Hello", "한", "model-x", NOW)
    entry = t["artworks"]["a"]["description"]
    assert entry == {
        "text": "Hello", "ko_sha256": sha256_text("한"), "model": "model-x",
        "drafted_at": NOW.isoformat(), "review": None,
    }
    assert public_text(entry, "한") is None  # 초안은 승인 전이라 공개되지 않는다


def test_merge_draft_resets_review_when_korean_changed():
    t = {"artworks": {"a": {"description": approved_entry("바뀌기 전")}}, "artists": {}, "movements": {}}
    tc.merge_draft(t, "artworks/a/description", "New", "한", "m", NOW)
    entry = t["artworks"]["a"]["description"]
    assert entry["review"] is None and entry["text"] == "New" and entry["ko_sha256"] == sha256_text("한")


def test_dry_run_reports_counts_and_does_not_write(tmp_path, monkeypatch, capsys):
    path = tmp_path / "translations.en.json"
    monkeypatch.setattr(tc, "TRANSLATIONS", path)
    monkeypatch.setattr(tc, "ko_texts", lambda: dict(KO))
    assert tc.main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "3건" in out and str(len("한") + len("둘") + len("요약")) in out
    assert not path.exists()


def test_main_without_api_key_stops_before_calling(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tc, "TRANSLATIONS", tmp_path / "t.json")
    monkeypatch.setattr(tc, "ko_texts", lambda: dict(KO))
    monkeypatch.setattr(tc, "_api_key", lambda: None)
    monkeypatch.setattr(tc, "_call", lambda *a, **k: pytest.fail("모델을 부르면 안 된다"))
    assert tc.main([]) == 1
    assert not (tmp_path / "t.json").exists()


def test_main_drafts_pending_items_and_saves(tmp_path, monkeypatch):
    path = tmp_path / "t.json"
    monkeypatch.setattr(tc, "TRANSLATIONS", path)
    monkeypatch.setattr(tc, "ko_texts", lambda: dict(KO))
    monkeypatch.setattr(tc, "_api_key", lambda: "key")
    monkeypatch.setattr(tc, "_names", dict)
    monkeypatch.setattr(tc, "_call", lambda model, key, system, user: "English text")
    assert tc.main(["--limit", "2"]) == 0
    saved = json.loads(path.read_text(encoding="utf-8"))
    drafted = [e for s in saved.values() for f in s.values() for e in f.values()]
    assert len(drafted) == 2 and all(e["review"] is None and e["text"] == "English text" for e in drafted)
