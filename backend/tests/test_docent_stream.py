"""Exercise incremental answer delivery and final citation validation."""

import asyncio
from types import SimpleNamespace

import pytest

from app.docent import stream as docent_stream
from app.docent.grounding import no_evidence
from app.docent.speech import speech_for
from app.rag.classifier import classify
from app.schemas.chat import ChatRequest, ChatTurn

DOC_METADATA = {
    "chunk_id": 9,
    "document_id": 4,
    "title": "작품 해설",
    "doc_type": "artwork_commentary",
    "source_name": "미술관",
    "source_url": None,
    "license": None,
}


def _rag_events(monkeypatch, partials, error=None):
    """Run the RAG stream over fake parser partials; return (events, error raised, saved, styles)."""
    doc = SimpleNamespace(metadata=DOC_METADATA, page_content="확인된 작품 자료")
    monkeypatch.setattr(
        docent_stream.catalog_service,
        "get_artwork",
        lambda *args: SimpleNamespace(title="작품", artist_name="작가"),
    )
    monkeypatch.setattr(docent_stream, "classify_artwork", lambda *args: SimpleNamespace(kind="rag"))
    monkeypatch.setattr(docent_stream.docent_scope, "is_artwork_request", lambda *args: True)
    monkeypatch.setattr(docent_stream, "retrieve", lambda *args: [doc])
    monkeypatch.setattr(
        docent_stream, "get_settings",
        lambda: SimpleNamespace(anthropic_api_key="test", assistant_model="mock"),
    )
    styles = []
    monkeypatch.setattr(
        docent_stream.docent_service,
        "instructions",
        lambda *args: styles.append(args) or "",
    )
    saved = []
    monkeypatch.setattr(
        docent_stream.chat_service,
        "save_exchange",
        lambda *args, **kwargs: saved.append(kwargs),
    )

    class FakeParser:
        def __init__(self, **kwargs):
            pass

        def get_format_instructions(self):
            return "Return JSON"

    class FakeModel:
        def __init__(self, **kwargs):
            pass

        def __or__(self, parser):
            return self

        async def astream(self, messages):
            for partial in partials:
                yield partial
            if error is not None:
                raise error

    monkeypatch.setattr(docent_stream, "JsonOutputParser", FakeParser)
    monkeypatch.setattr(docent_stream, "ChatAnthropic", FakeModel)

    events = []

    async def collect():
        async for event in docent_stream.answer_events(
            None,
            artwork_id=1,
            body=ChatRequest(question="무엇인가요?", explanation_style="deep"),
            user_id=3,
        ):
            events.append(event)

    try:
        asyncio.run(collect())
    except Exception as exc:  # noqa: BLE001 -- the test inspects what escaped
        return events, exc, saved, styles
    return events, None, saved, styles


def _sentences(events):
    return [payload.text for event, payload in events if event == "sentence"]


@pytest.mark.parametrize("used_ids, refused", [([4], False), ([999], True), ([], True)])
def test_rag_stream_emits_verified_sentences_and_final_answer(monkeypatch, used_ids, refused):
    events, error, saved, styles = _rag_events(monkeypatch, [
        {"sentences": [{"text": "근거"}]},
        {"refused": False, "sentences": [{"text": "근거 있는 답변.", "document_ids": used_ids}]},
    ])
    assert error is None
    assert {event for event, _ in events[:-1]} == {"sentence"}
    assert events[-1][0] == "done"
    final = events[-1][1]
    assert final.refused is refused
    if refused:
        assert _sentences(events) == [s.text for s in speech_for(no_evidence("ko"), "ko")]
        assert final.sources == []
    else:
        assert _sentences(events) == ["근거 있는 답변."]
        assert final.sources[0].document_id == 4
    assert [s.text for s in final.speech] == _sentences(events)
    assert saved[0]["response"] == final
    assert styles == [(None, 3, "deep", "ko")]  # 마지막은 응답 언어 (lang 기본값)


def test_sentence_is_emitted_once_after_next_item_starts(monkeypatch):
    s1 = {"text": "1890년 2월. 생레미에서.", "document_ids": [4]}
    events, error, _, _ = _rag_events(monkeypatch, [
        {"refused": False, "sentences": [{"text": "1890년 2월.", "document_ids": [4]}]},
        {"refused": False, "sentences": [s1]},
        {"refused": False, "sentences": [s1, {"text": "끝", "document_ids": []}]},
        {"refused": False, "sentences": [s1, {"text": "끝.", "document_ids": []}]},
    ])
    assert error is None
    assert _sentences(events) == ["1890년 2월. 생레미에서."]  # 근거 없는 "끝."은 건너뜀
    assert events[-1][1].answer == "1890년 2월. 생레미에서."


def test_partial_last_sentence_is_not_emitted_on_error(monkeypatch):
    first = {"text": "첫 문장.", "document_ids": [4]}
    events, error, saved, _ = _rag_events(monkeypatch, [
        {"refused": False, "sentences": [first]},
        {"refused": False, "sentences": [first, {"text": "두 번째", "document_ids": [4]}]},
    ], error=ConnectionError("cut"))
    assert isinstance(error, ConnectionError)
    assert events and {event for event, _ in events} == {"sentence"}
    assert _sentences(events) == ["첫 문장."]
    assert saved == []


def test_refused_stream_sends_server_copy_only(monkeypatch):
    events, error, _, _ = _rag_events(monkeypatch, [
        {"refused": True, "sentences": [{"text": "자료가 없어요.", "document_ids": []}]},
        {"refused": True, "sentences": [
            {"text": "자료가 없어요.", "document_ids": []}, {"text": "죄송해요.", "document_ids": []}]},
    ])
    assert error is None
    expected = [s.text for s in speech_for(no_evidence("ko"), "ko")]
    assert _sentences(events) == expected
    assert events[-1][1].refused and [s.text for s in events[-1][1].speech] == expected


def test_paragraph_break_on_skipped_sentence_moves_to_next(monkeypatch):
    s1 = {"text": "첫 문장.", "document_ids": [4]}
    s2 = {"text": "근거 없음.", "document_ids": [], "paragraph": True}
    s3 = {"text": "셋째 문장.", "document_ids": [4]}
    events, error, _, _ = _rag_events(monkeypatch, [
        {"refused": False, "sentences": [s1, s2, s3]},
    ])
    assert error is None
    assert _sentences(events) == ["첫 문장.", "셋째 문장."]
    assert events[-1][1].answer == "첫 문장.\n\n셋째 문장."


def test_stream_checks_and_emits_only_the_first_40_items(monkeypatch):
    items = [{"text": f"{i}번째 문장.", "document_ids": [4]} for i in range(45)]
    events, error, _, _ = _rag_events(monkeypatch, [
        {"refused": False, "sentences": items[:20]},
        {"refused": False, "sentences": items},
    ])
    assert error is None
    assert _sentences(events) == [i["text"] for i in items[:40]]
    assert len(events[-1][1].speech) == 40


@pytest.mark.parametrize("final", [
    {"sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}]},
    {"refused": "false", "sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}]},
    {"refused": 0, "sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}]},
    {"refused": False, "sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}], "extra": 1},
])
def test_stream_malformed_final_output_is_no_evidence_like_the_json_path(monkeypatch, final):
    events, error, _, _ = _rag_events(monkeypatch, [final])
    assert error is None
    expected = [s.text for s in speech_for(no_evidence("ko"), "ko")]
    assert _sentences(events) == expected
    assert events[-1][1].refused and events[-1][1].sources == []


def test_malformed_final_after_streamed_sentences_keeps_them(monkeypatch):
    s1 = {"text": "첫 문장.", "document_ids": [4]}
    s2 = {"text": "둘째 문장.", "document_ids": [4]}
    events, error, saved, _ = _rag_events(monkeypatch, [
        {"refused": False, "sentences": [s1, {"text": "둘", "document_ids": [4]}]},
        {"refused": False, "sentences": [s1, s2], "extra": 1},
    ])
    assert error is None
    assert _sentences(events) == ["첫 문장."]  # nothing appended after the verified sentence
    final = events[-1][1]
    assert not final.refused and final.answer == "첫 문장."
    assert saved[0]["response"] == final


def test_stream_partial_with_extra_keys_emits_nothing_midstream(monkeypatch):
    s1 = {"text": "첫 문장.", "document_ids": [4]}
    events, _, _, _ = _rag_events(monkeypatch, [
        {"refused": False, "sentences": [s1, {"text": "둘", "document_ids": [4]}], "extra": 1},
        {"refused": False, "sentences": [s1, {"text": "둘.", "document_ids": [4]}], "extra": 1},
    ])
    assert _sentences(events) == [s.text for s in speech_for(no_evidence("ko"), "ko")]


def test_all_sentences_failing_is_logged_apart_from_a_model_refusal(monkeypatch, caplog):
    _rag_events(monkeypatch, [{"refused": False, "sentences": [{"text": "근거 없음.", "document_ids": []}]}])
    assert "no sentence passed" in caplog.text and "model refused" not in caplog.text
    caplog.clear()
    _rag_events(monkeypatch, [{"refused": True, "sentences": [{"text": "자료가 없어요.", "document_ids": []}]}])
    assert "model refused" in caplog.text


@pytest.mark.parametrize("question", [
    "이거 내 컬렉션에 추가해줘",
    "나 오늘 저녁 뭐 먹을까?",
    "욕해봐",
    "나 기분나빠",
    "뭐해? 나 심심해",
    "너 정해진 답 있지",
    "랜덤 돌려서 답 가져와?",
])
def test_clear_unrelated_stream_refuses_without_artwork_answer(monkeypatch, question):
    monkeypatch.setattr(
        docent_stream.catalog_service,
        "get_artwork",
        lambda *args: SimpleNamespace(title="루엘에서 본 풍경", artist_name="모네"),
    )
    classify_action = lambda _db, _artwork_id, question: classify(question, "claude-monet")
    monkeypatch.setattr(docent_stream, "classify_artwork", classify_action)
    monkeypatch.setattr(docent_stream.docent_service, "classify_artwork", classify_action)
    monkeypatch.setattr(
        docent_stream.docent_service,
        "retrieve",
        lambda *args: pytest.fail("앱 기능 요청에 자료 검색"),
    )
    monkeypatch.setattr(
        docent_stream.docent_service,
        "generate",
        lambda *args: pytest.fail("앱 기능 요청에 LLM 호출"),
    )

    async def collect():
        return [
            event
            async for event in docent_stream.answer_events(
                None,
                artwork_id=1,
                body=ChatRequest(question=question),
                user_id=None,
            )
        ]

    events = asyncio.run(collect())
    assert events[0][0] == "sentence" and events[0][1].text == "해당 작품과 작가에 대해서만 대화 할 수 있어요."
    assert events[1][0] == "done"
    assert events[1][1].refused
    assert events[1][1].sources == []


def test_semantic_scope_gate_refuses_stream_before_retrieval(monkeypatch):
    monkeypatch.setattr(
        docent_stream.catalog_service,
        "get_artwork",
        lambda *args: SimpleNamespace(title="대수욕도", artist_name="세잔"),
    )
    monkeypatch.setattr(
        docent_stream,
        "classify_artwork",
        lambda *args: classify("이번 주 운동 루틴 알려줘", "paul-cezanne"),
    )
    monkeypatch.setattr(docent_stream.docent_scope, "is_artwork_request", lambda *args: False)
    monkeypatch.setattr(docent_stream, "retrieve", lambda *args: pytest.fail("범위 밖 질문에 자료 검색"))

    async def collect():
        return [
            event
            async for event in docent_stream.answer_events(
                None,
                artwork_id=1,
                body=ChatRequest(question="이번 주 운동 루틴 알려줘"),
                user_id=None,
            )
        ]

    events = asyncio.run(collect())
    assert events[0][0] == "sentence" and events[0][1].text == "해당 작품과 작가에 대해서만 대화 할 수 있어요."
    assert events[-1][0] == "done"
    assert events[-1][1].refused and events[-1][1].sources == []


@pytest.mark.parametrize(("question", "history", "expected"), [
    ("이 작가의 이름이 뭐야?", [], "이 작품의 작가는 클로드 모네입니다."),
    (
        "왜 이름을 말 안해?",
        [ChatTurn(role="user", content="이 작가의 이름이 뭐야?")],
        "이 작품의 작가는 클로드 모네입니다.",
    ),
])
def test_stream_answers_artist_identity_without_repeating_commentary(monkeypatch, question, history, expected):
    monkeypatch.setattr(
        docent_stream.catalog_service,
        "get_artwork",
        lambda *a: SimpleNamespace(title="푸르빌의 절벽 산책로", artist_name="클로드 모네"),
    )
    monkeypatch.setattr(docent_stream, "classify_artwork", lambda *a: SimpleNamespace(kind="rag"))
    monkeypatch.setattr(docent_stream.docent_scope, "is_artwork_request", lambda *a: pytest.fail("명확한 단답에 범위 모델 호출"))
    monkeypatch.setattr(docent_stream, "retrieve", lambda *a: pytest.fail("명확한 단답에 검색 호출"))
    saved = []
    monkeypatch.setattr(docent_stream.chat_service, "save_exchange", lambda *a, **kw: saved.append(kw))

    async def collect():
        return [
            event async for event in docent_stream.answer_events(
                None,
                artwork_id=1,
                body=ChatRequest(question=question, history=history),
                user_id=3,
            )
        ]

    events = asyncio.run(collect())
    assert events[0][0] == "sentence"
    assert expected in " ".join(p.text for e, p in events if e == "sentence")
    assert [p for e, p in events if e == "sentence"] == events[-1][1].speech
    assert events[-1][0] == "done" and not events[-1][1].refused
    assert saved[0]["response"] == events[-1][1]


def test_chat_route_frames_sentence_events(monkeypatch):
    from fastapi.testclient import TestClient

    from app.db.session import get_db
    from app.main import app
    from app.schemas.chat import ChatResponse, SpokenSentence

    sentence = SpokenSentence(text="첫 문장.", lang="ko", sig="abc")

    async def fake_events(db, *, artwork_id, body, user_id, lang="ko"):
        yield "sentence", sentence
        yield "done", ChatResponse(answer="첫 문장.", refused=False, sources=[], speech=[sentence])

    monkeypatch.setattr(docent_stream, "answer_events", fake_events)
    app.dependency_overrides[get_db] = lambda: None
    try:
        response = TestClient(app).post("/api/artworks/1/chat/stream", json={"question": "hi"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert 'event: sentence\ndata: {"text": "첫 문장.", "lang": "ko", "sig": "abc"}\n\n' in response.text
    assert '"speech": [{"text": "첫 문장.", "lang": "ko", "sig": "abc"}]' in response.text
