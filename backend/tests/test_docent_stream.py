"""Exercise incremental answer delivery and final citation validation."""

import asyncio
from types import SimpleNamespace

import pytest

from app.docent import stream as docent_stream
from app.rag.classifier import classify
from app.schemas.chat import ChatRequest, ChatTurn

DOC = SimpleNamespace(
    metadata={
        "chunk_id": 9,
        "document_id": 4,
        "title": "작품 해설",
        "doc_type": "artwork_commentary",
        "source_name": "미술관",
        "source_url": None,
        "license": None,
    },
    page_content="확인된 작품 자료",
)


def _rag(monkeypatch, partials, *, fail_after=False, saved=None, styles=None, probe=None, provider="claude"):
    """RAG 경로를 가짜 모델로 돌린다. partials 는 파서가 차례로 내놓는 부분 결과다."""
    monkeypatch.setattr(
        docent_stream.catalog_service, "get_artwork",
        lambda *args: SimpleNamespace(title="작품", artist_name="작가"),
    )
    monkeypatch.setattr(docent_stream, "classify_artwork", lambda *args: SimpleNamespace(kind="rag"))
    monkeypatch.setattr(docent_stream.docent_scope, "is_artwork_request", lambda *args: True)
    monkeypatch.setattr(docent_stream, "retrieve", lambda *args: [DOC])
    monkeypatch.setattr(
        docent_stream, "get_settings",
        lambda: SimpleNamespace(anthropic_api_key="test", assistant_model="mock", llm_provider=provider),
    )
    monkeypatch.setattr(
        docent_stream.docent_service, "instructions",
        lambda *args: (styles.append(args) if styles is not None else None) or "",
    )
    monkeypatch.setattr(
        docent_stream.chat_service, "save_exchange",
        lambda *args, **kwargs: saved.append(kwargs) if saved is not None else None,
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
                await asyncio.sleep(0)  # 실제 모델 스트림처럼 조각 사이에 루프를 양보한다
            if fail_after:
                raise RuntimeError("model stream broke")

    monkeypatch.setattr(docent_stream, "JsonOutputParser", FakeParser)
    monkeypatch.setattr(docent_stream, "ChatAnthropic", FakeModel)

    async def collect():
        events = []
        try:
            async for event in docent_stream.answer_events(
                None, artwork_id=1,
                body=ChatRequest(question="무엇인가요?", explanation_style="deep"), user_id=3,
            ):
                events.append(event)
        except RuntimeError:
            events.append(("raised", None))
        if probe is not None:
            await asyncio.sleep(0.01)  # 취소가 전달될 틈을 준 뒤, 루프가 닫히기 전에 상태를 본다
            probe()
        return events

    return asyncio.run(collect())


def _texts(events):
    return [payload.text for name, payload in events if name == "sentence"]


@pytest.mark.parametrize("used_ids, refused", [([4], False), ([999], True), ([], True)])
def test_rag_stream_emits_verified_sentences_and_final_answer(monkeypatch, used_ids, refused):
    saved, styles = [], []
    first = {"text": "근거 있는 답변.", "document_ids": used_ids}
    partials = [
        {"refused": False, "sentences": [{"text": "근거"}]},
        {"refused": False, "sentences": [first]},
    ]
    events = _rag(monkeypatch, partials, saved=saved, styles=styles)
    assert events[-1][0] == "done"
    assert events[-1][1].refused is refused
    if refused:
        assert _texts(events) == [s.text for s in events[-1][1].speech]
        assert events[-1][1].sources == []
    else:
        assert _texts(events) == ["근거 있는 답변."]
        assert events[-1][1].answer == "근거 있는 답변."
        assert events[-1][1].sources[0].document_id == 4
    assert all(name in ("sentence", "done") for name, _ in events)
    assert saved[0]["response"] == events[-1][1]
    assert styles == [(None, 3, "deep", "ko")]  # 마지막은 응답 언어 (lang 기본값)


def test_sentence_is_emitted_once_after_next_item_starts(monkeypatch):
    s1 = {"text": "1890년 2월. 생레미에서.", "document_ids": [4]}
    partials = [
        {"refused": False, "sentences": [{"text": "1890년 2월.", "document_ids": [4]}]},
        {"refused": False, "sentences": [s1]},
        {"refused": False, "sentences": [s1, {"text": "끝", "document_ids": []}]},
        {"refused": False, "sentences": [s1, {"text": "끝.", "document_ids": []}]},
    ]
    events = _rag(monkeypatch, partials)
    assert _texts(events) == ["1890년 2월. 생레미에서."]  # 근거 없는 "끝."은 건너뜀
    assert events[-1][1].answer == "1890년 2월. 생레미에서."


def test_partial_last_sentence_is_not_emitted_on_error(monkeypatch):
    partials = [
        {"refused": False, "sentences": [{"text": "첫 문장.", "document_ids": [4]}]},
        {"refused": False, "sentences": [{"text": "첫 문장.", "document_ids": [4]}, {"text": "둘째 문", "document_ids": [4]}]},
    ]
    events = _rag(monkeypatch, partials, fail_after=True)
    assert _texts(events) == ["첫 문장."]
    assert events[-1] == ("raised", None)


def test_refused_stream_sends_the_model_refusal_sentence(monkeypatch):
    partials = [
        {"refused": True},
        {"refused": True, "sentences": [{"text": "이 부분은 제공된 자료만으로는 확인하기 어렵습니다.", "document_ids": []}]},
    ]
    events = _rag(monkeypatch, partials)
    assert events[-1][1].refused
    assert " ".join(_texts(events)) == "이 부분은 제공된 자료만으로는 확인하기 어렵습니다."


def test_malformed_final_output_keeps_sentences_already_sent(monkeypatch):
    partials = [
        {"refused": False, "sentences": [{"text": "첫 문장.", "document_ids": [4]}, {"text": "둘", "document_ids": [4]}]},
        {"refused": False, "sentences": [{"text": "첫 문장.", "document_ids": [4]}, "깨진 항목"]},
    ]
    events = _rag(monkeypatch, partials)
    assert _texts(events) == ["첫 문장."]
    assert events[-1][1].answer == "첫 문장." and not events[-1][1].refused


def _verifier(monkeypatch, verdicts, delays=None, seen=None, cancelled=None):
    """문장별로 정해 둔 판정을 내는 가짜 검사기. delays 로 판정이 돌아오는 순서를 바꾼다."""
    from app.docent.verify import Verdict

    async def fake(payload, model=None):
        text = payload["sentence"]
        if seen is not None:
            seen.append(payload)
        try:
            await asyncio.sleep((delays or {}).get(text, 0))
        except asyncio.CancelledError:
            if cancelled is not None:
                cancelled.append(text)
            raise
        rule = verdicts[text]
        return Verdict(verdict="pass" if rule == 0 else "fail", rule=rule, reason="x")

    monkeypatch.setattr(docent_stream, "verification_enabled", lambda: True)
    monkeypatch.setattr(docent_stream, "verifier_model", lambda: None)
    monkeypatch.setattr(docent_stream, "verify_sentence", fake)


def _three(*texts):
    items = [{"text": text, "document_ids": [4]} for text in texts]
    return [{"refused": False, "sentences": items[: n + 1]} for n in range(len(items))]


def test_sentences_are_emitted_in_answer_order_when_later_verdict_returns_first(monkeypatch):
    _verifier(monkeypatch, {"가.": 0, "나.": 0}, delays={"가.": 0.05})
    events = _rag(monkeypatch, _three("가.", "나."))
    assert _texts(events) == ["가.", "나."]
    assert events[-1][1].answer == "가. 나."


def test_failed_middle_sentence_is_skipped_and_done_matches(monkeypatch):
    seen = []
    _verifier(monkeypatch, {"가.": 0, "나.": 2, "다.": 0}, seen=seen)
    events = _rag(monkeypatch, _three("가.", "나.", "다."))
    assert _texts(events) == ["가.", "다."]
    assert events[-1][1].answer == "가. 다." and not events[-1][1].refused
    assert [s.text for s in events[-1][1].speech] == ["가.", "다."]
    assert [p["earlier_sentences"] for p in seen] == [[], ["가."], ["가.", "나."]]
    assert seen[0]["question"] == "무엇인가요?" and seen[0]["sources"][0]["text"] == "확인된 작품 자료"


def test_verifier_error_drops_only_that_sentence(monkeypatch):
    _verifier(monkeypatch, {"가.": 0, "나.": -1, "다.": 0})
    assert _texts(_rag(monkeypatch, _three("가.", "나.", "다."))) == ["가.", "다."]


def test_all_failed_stream_sends_no_evidence(monkeypatch):
    _verifier(monkeypatch, {"가.": 1, "나.": 5})
    events = _rag(monkeypatch, _three("가.", "나."))
    assert events[-1][1].refused and events[-1][1].sources == []
    assert " ".join(_texts(events)) == docent_stream.no_evidence("ko")


def test_pending_checks_are_cancelled_when_stream_fails(monkeypatch):
    cancelled, snapshot = [], []
    _verifier(monkeypatch, {"가.": 0, "나.": 0}, delays={"가.": 30}, cancelled=cancelled)
    events = _rag(monkeypatch, _three("가.", "나.", "다"), fail_after=True, probe=lambda: snapshot.extend(cancelled))
    assert events == [("raised", None)]
    assert "가." in snapshot  # 30초짜리 검사가 루프가 닫히기 전에 취소됐다


def test_sentence_failing_citation_check_is_never_sent_to_the_verifier(monkeypatch):
    seen = []
    _verifier(monkeypatch, {"가.": 0}, seen=seen)
    partials = [{"refused": False, "sentences": [{"text": "가.", "document_ids": [4]}, {"text": "근거 없음.", "document_ids": []}]}]
    assert _texts(_rag(monkeypatch, partials)) == ["가."]
    assert [p["sentence"] for p in seen] == ["가."]


def test_stream_without_verifier_behaves_as_before(monkeypatch):
    monkeypatch.setattr(docent_stream, "verification_enabled", lambda: False)
    monkeypatch.setattr(docent_stream, "verify_sentence", lambda payload: pytest.fail("검사를 껐는데 검사 모델을 부름"))
    assert _texts(_rag(monkeypatch, _three("가.", "나."))) == ["가.", "나."]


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
    assert _texts(events) == ["해당 작품과 작가에 대해서만 대화 할 수 있어요."]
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
    assert _texts(events) == ["해당 작품과 작가에 대해서만 대화 할 수 있어요."]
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
    assert expected in " ".join(_texts(events))
    assert events[-1][0] == "done" and not events[-1][1].refused
    assert saved[0]["response"] == events[-1][1]


def _no_evidence_texts():
    return [s.text for s in docent_stream.speech_for(docent_stream.no_evidence("ko"), "ko")]


def test_paragraph_numbers_survive_a_skipped_sentence(monkeypatch):
    s1 = {"text": "첫 문장.", "document_ids": [4], "paragraph": 1}
    s2 = {"text": "근거 없음.", "document_ids": [], "paragraph": 2}
    s3 = {"text": "셋째 문장.", "document_ids": [4], "paragraph": 3}
    events = _rag(monkeypatch, [{"refused": False, "sentences": [s1, s2, s3]}])
    assert _texts(events) == ["첫 문장.", "셋째 문장."]
    assert events[-1][1].answer == "첫 문장.\n\n셋째 문장."


def test_paragraph_numbers_survive_a_sentence_the_verifier_dropped(monkeypatch):
    _verifier(monkeypatch, {"가.": 0, "나.": 2, "다.": 0})
    items = [
        {"text": "가.", "document_ids": [4], "paragraph": 1},
        {"text": "나.", "document_ids": [4], "paragraph": 2},
        {"text": "다.", "document_ids": [4], "paragraph": 3},
    ]
    events = _rag(monkeypatch, [{"refused": False, "sentences": items}])
    assert _texts(events) == ["가.", "다."]
    assert events[-1][1].answer == "가.\n\n다."


def test_stream_checks_and_emits_only_the_first_40_items(monkeypatch):
    items = [{"text": f"{i}번째 문장.", "document_ids": [4]} for i in range(45)]
    events = _rag(monkeypatch, [
        {"refused": False, "sentences": items[:20]},
        {"refused": False, "sentences": items},
    ])
    assert _texts(events) == [i["text"] for i in items[:40]]
    assert len(events[-1][1].speech) == 40


@pytest.mark.parametrize("final", [
    {"sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}]},
    {"refused": "false", "sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}]},
    {"refused": 0, "sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}]},
    {"refused": False, "sentences": [{"text": "근거 있는 답변.", "document_ids": [4]}], "extra": 1},
])
def test_stream_malformed_final_output_is_no_evidence_like_the_json_path(monkeypatch, final):
    events = _rag(monkeypatch, [final])
    assert _texts(events) == _no_evidence_texts()
    assert events[-1][1].refused and events[-1][1].sources == []


def test_malformed_final_after_streamed_sentences_keeps_them(monkeypatch):
    saved = []
    s1 = {"text": "첫 문장.", "document_ids": [4]}
    s2 = {"text": "둘째 문장.", "document_ids": [4]}
    events = _rag(monkeypatch, [
        {"refused": False, "sentences": [s1, {"text": "둘", "document_ids": [4]}]},
        {"refused": False, "sentences": [s1, s2], "extra": 1},
    ], saved=saved)
    assert _texts(events) == ["첫 문장."]  # 이미 나간 문장 뒤에 '근거 없음'을 붙이지 않는다
    final = events[-1][1]
    assert not final.refused and final.answer == "첫 문장."
    assert saved[0]["response"] == final


def test_stream_partial_with_extra_keys_emits_nothing_midstream(monkeypatch):
    s1 = {"text": "첫 문장.", "document_ids": [4]}
    events = _rag(monkeypatch, [
        {"refused": False, "sentences": [s1, {"text": "둘", "document_ids": [4]}], "extra": 1},
        {"refused": False, "sentences": [s1, {"text": "둘.", "document_ids": [4]}], "extra": 1},
    ])
    assert _texts(events) == _no_evidence_texts()


def test_all_sentences_failing_is_logged_apart_from_a_model_refusal(monkeypatch, caplog):
    caplog.set_level("INFO")  # 모델 거절은 정상 출력이라 info로 남긴다 (main abe91c0)
    _rag(monkeypatch, [{"refused": False, "sentences": [{"text": "근거 없음.", "document_ids": []}]}])
    assert "no sentence passed" in caplog.text and "model refused" not in caplog.text
    caplog.clear()
    _rag(monkeypatch, [{"refused": True, "sentences": [{"text": "자료가 없어요.", "document_ids": []}]}])
    assert "model refused" in caplog.text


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
    assert 'event: sentence\ndata: {"text": "첫 문장.", "lang": "ko", "sig": "abc", "paragraph": 1}\n\n' in response.text
    assert '"speech": [{"text": "첫 문장.", "lang": "ko", "sig": "abc", "paragraph": 1}]' in response.text


def test_sentence_events_carry_the_paragraph_they_belong_to(monkeypatch):
    items = [
        {"text": "가.", "document_ids": [4], "paragraph": 1},
        {"text": "나.", "document_ids": [4], "paragraph": 2},
    ]
    events = _rag(monkeypatch, [{"refused": False, "sentences": items}])
    assert [p.paragraph for name, p in events if name == "sentence"] == [1, 2]
    assert events[-1][1].answer == "가.\n\n나."


def test_nvidia_provider_sends_the_finished_answer_sentence_by_sentence(monkeypatch):
    """NVIDIA 경로는 스트리밍이 없다. 검색된 자료로 완성된 답을 받아 문장 단위로 보낸다."""
    from app.schemas.chat import ChatResponse

    calls = []
    monkeypatch.setattr(
        docent_stream.docent_service, "grounded_answer",
        lambda db, art, body, docs, user_id, lang: calls.append((docs, user_id, lang))
        or ChatResponse(answer="첫 문장입니다. 둘째 문장입니다.", refused=False, sources=[]),
    )
    saved = []
    events = _rag(monkeypatch, [{"refused": False, "sentences": []}], saved=saved, provider="nvidia")

    assert calls == [([DOC], 3, "ko")]  # 모델 스트림 대신 완성 답 한 번
    assert _texts(events) == ["첫 문장입니다.", "둘째 문장입니다."]
    assert events[-1][0] == "done" and events[-1][1].answer == "첫 문장입니다. 둘째 문장입니다."
    assert len(saved) == 1


def test_keepalive_fills_long_gaps_with_none_and_passes_events_through():
    async def slow():
        yield ("sentence", "하나")
        await asyncio.sleep(0.05)
        yield ("done", "둘")

    async def collect():
        return [item async for item in docent_stream.keepalive(slow(), every=0.01)]

    items = asyncio.run(collect())
    assert items[0] == ("sentence", "하나") and items[-1] == ("done", "둘")
    assert items.count(None) >= 1 and set(items[1:-1]) == {None}
