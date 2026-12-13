"""자동 컬렉션 이름·설명은 요청 언어를 따른다. 영어에는 한글이 없고 한국어 문구는 그대로다."""

import re

from app.core.timeutil import local_date, utcnow
from app.services import auto_collections as ac

HANGUL = re.compile("[가-힣]")
Basis = ac.Basis


def test_korean_names_and_descriptions_are_unchanged():
    assert ac.name_for(Basis("recent")) == "최근 본 작품"
    assert ac.name_for(Basis("frequent")) == "자주 본 작품"
    assert ac.name_for(Basis("artist", artist_id=1), "클림트") == "클림트 모음"
    assert ac.name_for(Basis("month", month="2020-03")) == "2020년 3월의 감상"
    assert ac.description_for("recent") == "최근에 감상한 순서대로 모았어요."


def test_english_names_match_the_screen_wording_without_hangul():
    this_year = local_date(utcnow()).year
    names = [
        ac.name_for(Basis("recent"), lang="en"),
        ac.name_for(Basis("frequent"), lang="en"),
        ac.name_for(Basis("artist", artist_id=1), "Gustav Klimt", "en"),
        ac.name_for(Basis("month", month="2020-03"), lang="en"),
        ac.name_for(Basis("month", month=f"{this_year}-03"), lang="en"),
    ]
    assert names == [
        "Recently viewed",
        "Often viewed",
        "Gustav Klimt collection",
        "Viewed in March 2020",
        "Viewed in March",
    ]
    descriptions = [ac.description_for(k, "en") for k in ("recent", "frequent", "artist", "month")]
    assert descriptions[0] == "Collected in the order you viewed them most recently."
    assert not any(HANGUL.search(t) for t in names + descriptions)
