"""추천 사유 문구는 요청 언어를 따르고, 영어 사유에는 한글이 없다. 한국어 문구는 그대로다."""

import re

from app.services import recommendation_service as rs

HANGUL = re.compile("[가-힣]")


def test_korean_reasons_are_unchanged():
    assert rs._seed_reason("키스", "like") == "『키스』를 좋아해서"
    assert rs._seed_reason("키스", "view") == "최근 본 『키스』와 비슷해서"
    assert rs._followed_reason("클림트", "ko") == "팔로우한 클림트의 작품"


def test_english_reasons_name_the_work_in_english_without_hangul():
    liked = rs._seed_reason("The Kiss", "like", "en")
    viewed = rs._seed_reason("The Kiss", "view", "en")
    followed = rs._followed_reason("Gustav Klimt", "en")
    assert liked == "Because you liked 『The Kiss』"
    assert viewed == "Similar to 『The Kiss』, which you viewed recently"
    assert followed == "A work by Gustav Klimt, whom you follow"
    assert not any(HANGUL.search(t) for t in (liked, viewed, followed))
