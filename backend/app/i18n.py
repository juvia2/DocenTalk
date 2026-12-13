"""언어 값(ko/en), 서버가 만드는 안내 문구 표, 오류 문구의 영어 변환.

- 언어는 요청 쿼리 `?lang=ko|en` 한 곳으로 받는다. 값이 없거나 그 밖이면 한국어다.
- 오류(`HTTPException`·`NotFoundError`)는 서비스 코드가 한국어 문구를 그대로 던지고,
  예외 핸들러가 `lang=en`일 때 `EN_MESSAGES`로 바꾼다 (호출 지점을 고치지 않는다).
  표에 없는 문구는 한국어 그대로 나간다. `tests/test_i18n.py`가 리터럴 문구 누락을 막는다.
- 오류가 아닌 안내 문구(도슨트 거절·근거 없음 등)는 `MESSAGES`에서 `msg()`로 고른다.
"""

from typing import Annotated, Literal

from fastapi import Depends, Query

from app.core.collection_limits import MAX_COLLECTION_ARTWORKS, MAX_SAVED_COLLECTIONS

Lang = Literal["ko", "en"]


def parse_lang(value: str | None) -> Lang:
    """`en`·`EN`·`en-US`는 영어, 그 밖(비어 있음 포함)은 한국어."""
    if not value:
        return "ko"
    return "en" if value.strip().lower().split("-")[0] == "en" else "ko"


def get_lang(lang: str | None = Query(None)) -> Lang:
    return parse_lang(lang)


LangParam = Annotated[Lang, Depends(get_lang)]

# 한국어 오류 문구 원문 → 영어. 키는 코드의 문구와 한 글자도 다르면 안 된다.
# "컬렉션"은 서버 문구 기준 이름이다. 화면 용어는 프론트 단계에서 정한다.
EN_MESSAGES: dict[str, str] = {
    "AI 연결 설정이 필요해요.": "The AI connection needs to be set up.",
    "AI 연결 설정이 필요해요. 컬렉션은 직접 만들고 편집할 수 있어요.": (
        "The AI connection needs to be set up. You can still create and edit collections yourself."
    ),
    "AI 응답을 완료하지 못했어요. 다시 시도해 주세요.": "We couldn't finish the AI response. Please try again.",
    "AI 응답이 늦어지고 있어요. 잠시 뒤 다시 시도해 주세요.": (
        "The AI response is taking too long. Please try again in a moment."
    ),
    "감상평을 찾을 수 없어요.": "We couldn't find that review.",
    "같은 계정으로는 기록을 옮길 수 없어요.": "Records can't be transferred to the same account.",
    "같은 이름의 컬렉션이 있어요.": "A collection with that name already exists.",
    "공개 감상을 남기거나 좋아하는 그림을 눌러 주세요.": "Leave a public review or like paintings you enjoy.",
    "관람 기록을 이어서 저장하려면 계정을 연결해 주세요.": "Please link an account to keep saving your visit records.",
    "기록 옮기기 코드가 올바르지 않거나 만료됐어요.": "The transfer code is invalid or has expired.",
    "로그인이 필요합니다.": "Sign-in is required.",
    "손님 상태에서만 기록 옮기기 코드를 받을 수 있어요.": "A transfer code is only available while you're a guest.",
    "올바른 연월을 입력해 주세요.": "Please enter a valid year and month.",
    "위치 값이 올바르지 않아요.": "The location value is not valid.",
    "이 전시의 작품이 아닙니다.": "This artwork isn't part of this exhibition.",
    "이 취향 모음을 찾을 수 없어요. 컬렉션에서 다시 확인해 주세요.": (
        "We couldn't find this taste set. Please check again in your collections."
    ),
    "이미 옮겼거나 더는 옮길 수 없는 기록이에요.": (
        "This record has already been transferred or can no longer be transferred."
    ),
    "이미지를 찾을 수 없습니다.": "Image not found.",
    "이용자를 찾을 수 없어요.": "We couldn't find that user.",
    "자기 자신은 팔로우할 수 없어요.": "You can't follow yourself.",
    "자동 컬렉션을 찾을 수 없어요.": "We couldn't find that automatic collection.",
    "작가를 찾을 수 없습니다.": "Artist not found.",
    "작품 자료를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.": (
        "We couldn't load the artwork materials. Please try again shortly."
    ),
    "작품을 찾을 수 없습니다.": "Artwork not found.",
    "잠시 뒤 새 취향 소개를 만들어 주세요.": "Please generate a new taste summary in a moment.",
    "전시 가이드를 지금은 열 수 없어요. 잠시 후 다시 시도해 주세요.": (
        "The exhibition guide can't be opened right now. Please try again shortly."
    ),
    "전시 기록이 없습니다.": "No exhibition record found.",
    "진행 중인 전시가 아닙니다.": "This exhibition is not currently on view.",
    "컬렉션을 찾을 수 없어요.": "We couldn't find that collection.",
    "팔로우 목록을 공개하지 않은 이용자예요.": "This user keeps their follow list private.",
    # 리터럴이 아니라 상수·사전으로 정의된 문구
    "이 작품에는 이미 감상평을 남겼어요. 남긴 감상평을 수정해 주세요.": (
        "You've already left a review for this artwork. Please edit your existing review."
    ),
    "전시장 안에서만 전체 가이드를 열 수 있어요.": "The full guide can only be opened inside the exhibition venue.",
    "검토용 코드가 올바르지 않아요.": "The review code is not valid.",
    "지금은 기록을 옮길 수 없어요. 잠시 후 다시 시도해 주세요.": (
        "Records can't be transferred right now. Please try again shortly."
    ),
    "전시장에서 위치를 확인한 분만 남길 수 있어요": (
        "Only visitors whose location was confirmed at the venue can leave a review"
    ),
    "관람 후 30일이 지나 남길 수 없어요": "It has been more than 30 days since your visit, so a review can't be left",
    # 숫자가 들어간 한도 안내. 화면이 영어 앞부분으로 알아보므로 문두를 바꾸지 않는다.
    f"컬렉션은 {MAX_SAVED_COLLECTIONS}개까지 만들 수 있어요.": f"Collections are limited to {MAX_SAVED_COLLECTIONS}.",
    f"컬렉션에는 작품을 {MAX_COLLECTION_ARTWORKS}점까지 담을 수 있어요.": (
        f"A collection can hold up to {MAX_COLLECTION_ARTWORKS} artworks."
    ),
}

# 오류가 아닌 안내 문구. 키마다 {"ko": ..., "en": ...}. 영어가 없으면 한국어로 대체한다.
MESSAGES: dict[str, dict[Lang, str]] = {
    # 질문 분류기의 거절 안내 (app/rag/classifier.py). 한국어 문구는 사용자가 확정한 값이라 바꾸지 않는다.
    "refuse_unreviewed_artist": {
        "ko": "현재 {name} 작가의 자료는 검토 중에 있어요.",
        "en": "The materials on {name} are still under review, so I can't answer questions about this artist yet.",
    },
    "refuse_uncollected_artist": {
        "ko": "{names}에 관한 자료는 준비 중 입니다.",
        "en": "The materials on {names} are still being prepared, so I can't answer questions about them yet.",
    },
    "refuse_unknown_artist": {
        "ko": "현재 {name}의 자료는 검토 중에 있어요.",
        "en": "The materials on {name} are still under review, so I can't answer questions about this artist yet.",
    },
    "refuse_no_comparison": {
        "ko": "검수된 자료로는 {names} 작가와의 비교를 확인하기 어려워요. 지금 작품과 작가에 대해 물어봐 주세요.",
        "en": (
            "With the reviewed materials, we can't confirm a comparison with {names}. "
            "Please ask about this artwork and its artist."
        ),
    },
    "refuse_off_topic": {
        "ko": "해당 작품과 작가에 대해서만 대화 할 수 있어요.",
        "en": "I can only talk about this artwork and its artist.",
    },
    "refuse_generic": {
        "ko": "이 도슨트는 작품과 작가에 관한 자료로만 답할 수 있어요. 작품에 대해 궁금한 점을 물어봐 주세요.",
        "en": "This docent can only answer from materials about artworks and artists. Please ask about the artwork.",
    },
    "other_artist": {
        "ko": "{name}의 작품을 선택하면 해당 작가에 관해 대화할 수 있어요.",
        "en": "Select a work by {name} to talk about that artist.",
    },
    # 도슨트 답변의 고정 문구 (app/docent/). 한국어는 지금 문구 그대로다.
    "no_evidence": {
        "ko": "현재 검수된 자료로는 정확한 확인이 어려워요. 다른 궁금하신 내용이 있으신가요?",
        "en": "We can't confirm that with the materials reviewed so far. Is there anything else you'd like to know?",
    },
    "similar_none": {
        "ko": "현재 이 작품과 유사한 작품 정보가 아직 준비되지 않았어요.",
        "en": "Information about similar works isn't ready yet.",
    },
    "similar_more": {
        "ko": "이 작품과 비슷한 결을 가진 작품을 더 둘러보세요.",
        "en": "Take a look at more works with a similar feel.",
    },
    "personal_none": {
        "ko": "아직 충분한 취향 데이터가 쌓이지 않았어요.",
        "en": "There isn't enough taste data yet.",
    },
    "personal_lead": {
        "ko": "이런 작품은 어떠신가요?",
        "en": "How about these works?",
    },
    "login_hint": {
        "ko": "로그인 후 감상 기록이 쌓이면 더 정교한 추천을 받아볼 수 있어요.",
        "en": "Once you sign in and build up a viewing history, you'll get more tailored recommendations.",
    },
    # 작가 이름·표현 정정에 서버가 바로 답하는 문구 (grounding.direct_chat_response)
    "direct_omit_artist": {
        "ko": "알겠습니다. 이후 작품 설명에서는 작가 이름을 생략할게요. 다시 물으시면 알려드리겠습니다.",
        "en": "Understood. I'll leave out the artist's name in later explanations. Just ask again and I'll tell you.",
    },
    "direct_artist_repair": {
        "ko": "앞선 답변에서 작가 이름을 바로 말씀드리지 못했어요. 이 작품의 작가는 {name}입니다.",
        "en": "I didn't give you the artist's name earlier. The artist of this work is {name}.",
    },
    "direct_artist": {
        "ko": "이 작품의 작가는 {name}입니다.",
        "en": "The artist of this work is {name}.",
    },
    # 테마(AI 취향) 컬렉션 안내 (app/services/theme_collections.py)
    "theme_need_signals": {
        "ko": "작품을 3점 정도 감상하거나 좋아요해 보세요. 취향을 따라 AI 모음이 생겨요.",
        "en": "View or like about three artworks, and AI collections will follow your taste.",
    },
    "theme_not_ready": {
        "ko": "아직 AI 취향 모음을 준비하지 못했어요. 조금 뒤 다시 확인해 주세요.",
        "en": "We haven't prepared your AI taste collections yet. Please check again in a moment.",
    },
    "theme_few_works": {
        "ko": "테마로 묶을 작품을 더 준비하고 있어요.",
        "en": "We're still preparing more artworks to group into themes.",
    },
    "theme_failed": {
        "ko": "AI 취향 모음을 지금 만들지 못했어요. 기존 컬렉션은 계속 볼 수 있어요.",
        "en": "We couldn't create your AI taste collections right now. You can still view your existing collections.",
    },
    "login_similar_lead": {
        "ko": "현재 작품과 비슷한 작품을 먼저 만나보세요.",
        "en": "For now, start with works similar to this one.",
    },
}


def translate(text: str, lang: Lang) -> str:
    """`lang`이 영어이고 표에 있으면 영어, 아니면 그대로."""
    return EN_MESSAGES.get(text, text) if lang == "en" else text


def msg(key: str, lang: Lang, **fmt: str) -> str:
    texts = MESSAGES[key]
    text = texts.get(lang) or texts["ko"]
    return text.format(**fmt) if fmt else text
