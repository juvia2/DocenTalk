"""테마 컬렉션: 모델이 한국어·영어를 함께 만들고, 영어 요청에는 영어 이름·설명이 나간다."""

import re

from app.services import theme_collections as tc

HANGUL = re.compile("[가-힣]")


def _pool():
    def work(i, artist, artist_en, title_en):
        return {
            "id": i, "title": f"작품{i}", "title_en": title_en, "artist": artist, "artist_en": artist_en,
            "movement": "인상주의", "movement_en": "Impressionism", "description": "", "medium": None,
        }

    return [
        work(1, "클로드 모네", "Claude Monet", "Water Lilies"),
        work(2, "에드가 드가", "Edgar Degas", "The Dance Class"),
        work(3, "빈센트 반 고흐", "Vincent van Gogh", "Wheatfield"),
    ]


def _draft(name_en="A quiet evening walk", description_en="Quiet light settles over these scenes. A second line."):
    return tc.ThemeDraft(
        name="잔잔한 저녁 산책", description="고요한 빛이 머무는 그림들이에요.", artwork_ids=[1, 2, 3],
        name_en=name_en, description_en=description_en,
    )


def test_picked_theme_carries_english_name_and_description_with_english_reason():
    evidence = {1: {"liked": True, "views": 0}}
    (theme,) = tc.pick_themes([_draft()], _pool(), evidence, "v1")
    assert theme["name_en"] == "A quiet evening walk"
    assert theme["description_en"] == "A collection that follows from ‘Water Lilies’, which you liked. Quiet light settles over these scenes."
    assert theme["description"].startswith("좋아요한 ‘작품1’")  # 한국어는 그대로


def test_english_name_that_names_an_artist_or_movement_is_rejected():
    evidence = {1: {"liked": True, "views": 0}}
    rejected = []
    for bad in ("Monet at dusk", "An Impressionism evening", "Walks with van Gogh"):
        assert tc.pick_themes([_draft(name_en=bad)], _pool(), evidence, "v1", rejected) == []
    assert len(rejected) == 3


def test_english_mood_line_skips_sentences_that_name_an_artist():
    evidence = {1: {"liked": True, "views": 0}}
    draft = _draft(description_en="Monet paints calm water. Calm water invites a slow look.")
    (theme,) = tc.pick_themes([draft], _pool(), evidence, "v1")
    assert theme["description_en"].endswith("Calm water invites a slow look.")


def test_localized_uses_english_only_when_asked_and_present():
    theme = {"name": "이름", "description": "설명", "name_en": "Name", "description_en": "Description"}
    assert tc.localized(theme, "ko") == ("이름", "설명")
    assert tc.localized(theme, "en") == ("Name", "Description")
    assert tc.localized({"name": "이름", "description": "설명"}, "en") == ("이름", "설명")  # 옛 스냅샷은 한국어


def test_messages_follow_the_language(monkeypatch):
    monkeypatch.setattr(tc, "signals", lambda db, user_id: ({}, "f"))
    ko = tc.refresh(None, 1)
    en = tc.refresh(None, 1, "en")
    assert ko.message.startswith("작품을 3점")
    assert en.message and not HANGUL.search(en.message)
