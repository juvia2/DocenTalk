"""영어 질문 분류(수퍼바이저), 영어 거절 문구, 영어 비교 질문의 방어 규칙. DB·API 없이 data/processed 별칭만 쓴다."""

import re

import pytest

from app.rag import classifier
from app.rag.classifier import Route, classify, classify_artwork, refusal_message
from app.rag.retriever import is_comparison
from app.repositories import document_repository as repo

HANGUL = re.compile("[가-힣]")


@pytest.mark.parametrize(
    ("artist", "question", "kind", "reason"),
    [
        ("claude-monet", "What's the weather in Seoul today?", "refuse", "off_topic"),
        ("claude-monet", "Where can I buy this painting?", "refuse", "off_topic"),
        ("claude-monet", "Please add this to my collection", "refuse", "off_topic"),
        ("claude-monet", "Save this painting for me", "refuse", "off_topic"),
        ("claude-monet", "What should I eat for dinner tonight?", "refuse", "off_topic"),
        ("claude-monet", "Recommend a movie for me", "refuse", "off_topic"),
        ("claude-monet", "Recommend a song for my commute", "refuse", "off_topic"),
        ("claude-monet", "Recommend similar paintings", "recommend_similar", None),
        ("claude-monet", "Can you recommend a painting to look at after dinner?", "recommend_similar", None),
        ("claude-monet", "Recommend artworks that suit my taste", "recommend_personal", None),
        ("rembrandt", "Tell me about Klimt's The Kiss", "other_artist", None),
        ("rembrandt", "What are Picasso's most famous works?", "refuse", "unknown_artist"),
        ("claude-monet", "How did Monet and Cezanne differ?", "rag", None),
        ("claude-monet", "Why is this painting so blue?", "rag", None),
        ("claude-monet", "When did he paint the water lilies?", "rag", None),
        ("rembrandt", "Why did Rembrandt save this letter?", "rag", None),  # 질문이지 앱 기능 요청이 아니다
        ("claude-monet", "Which painting shows dinner on a table?", "rag", None),  # 음식이 그림 속 소재일 뿐
        # 잘못 거절하는 것이 더 나쁘다: 미술 질문에 나온 일반 낱말(식당·가게)로 거절하지 않는다
        ("claude-monet", "Is there a restaurant in this painting?", "rag", None),
        ("vincent-van-gogh", "Where did Van Gogh buy his paints, at a shop?", "rag", None),
        ("claude-monet", "Did he buy his canvas at a local store?", "rag", None),
    ],
)
def test_english_routes(artist, question, kind, reason):
    route = classify(question, artist)
    assert (route.kind, route.reason) == (kind, reason), route.matched


def test_english_comparison_without_source_is_refused(monkeypatch):
    monkeypatch.setattr(repo, "artwork_artist_slug", lambda session, artwork_id: "claude-monet")
    monkeypatch.setattr(repo, "scope_document_ids", lambda session, artwork_id: [1])
    monkeypatch.setattr(repo, "comparison_covers", lambda session, scope, artists: False)
    route = classify_artwork(None, 1, "How does this differ from Cezanne's approach?")
    assert (route.kind, route.reason) == ("refuse", "no_comparison_source")


def test_english_comparison_with_source_stays_rag(monkeypatch):
    monkeypatch.setattr(repo, "artwork_artist_slug", lambda session, artwork_id: "claude-monet")
    monkeypatch.setattr(repo, "scope_document_ids", lambda session, artwork_id: [1])
    monkeypatch.setattr(repo, "comparison_covers", lambda session, scope, artists: True)
    assert classify_artwork(None, 1, "How does this differ from Cezanne's approach?").kind == "rag"


@pytest.mark.parametrize(
    "question",
    [
        "How do Rembrandt and Caravaggio differ in light?",
        "Compare Monet with Cezanne",
        "What is the difference between the two?",
        "What was their relationship?",
    ],
)
def test_english_comparison_gets_comparison_seats(question):
    assert is_comparison(question)


def test_plain_english_question_gets_no_comparison_seats():
    assert not is_comparison("When did he paint the water lilies?")


def _route(reason):
    if reason == "no_comparison_source":
        return Route("refuse", reason, artists=("paul-cezanne",))
    if reason == "other_artist":
        return Route("other_artist", artists=("gustav-klimt",))
    if reason is None:
        return Route("refuse")
    return Route("refuse", reason, names=("Picasso",))


@pytest.mark.parametrize(
    "reason",
    ["unreviewed_artist", "uncollected_artist", "unknown_artist", "no_comparison_source", "off_topic", "other_artist", None],
)
def test_refusal_message_english_has_no_hangul(reason):
    message = refusal_message(_route(reason), "en")
    assert message and not HANGUL.search(message)


def test_refusal_message_english_uses_english_artist_names():
    assert "Cezanne" in refusal_message(_route("no_comparison_source"), "en").replace("é", "e")
    assert "Gustav Klimt" in refusal_message(_route("other_artist"), "en")
    korean_name = classifier._artists()["rembrandt"].name
    assert "Rembrandt" in refusal_message(Route("refuse", "uncollected_artist", names=(korean_name,)), "en")


def test_refusal_message_korean_is_unchanged():
    assert refusal_message(Route("refuse", "off_topic")) == "해당 작품과 작가에 대해서만 대화 할 수 있어요."
    assert refusal_message(Route("refuse")) == (
        "이 도슨트는 작품과 작가에 관한 자료로만 답할 수 있어요. 작품에 대해 궁금한 점을 물어봐 주세요."
    )
    assert refusal_message(Route("refuse", "unreviewed_artist", names=("모네", "세잔"))) == (
        "현재 모네 작가의 자료는 검토 중에 있어요. 현재 세잔 작가의 자료는 검토 중에 있어요."
    )
    assert refusal_message(Route("refuse", "uncollected_artist", names=("모네", "세잔"))) == (
        "모네, 세잔에 관한 자료는 준비 중 입니다."
    )
    assert refusal_message(Route("refuse", "unknown_artist", names=("피카소",))) == "현재 피카소의 자료는 검토 중에 있어요."
    assert refusal_message(Route("refuse", "off_topic"), "ko") == refusal_message(Route("refuse", "off_topic"))
