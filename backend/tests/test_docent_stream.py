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


def _rag(monkeypatch, partials, *, fail_after=False, saved=None, styles=None):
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
        lambda: SimpleNamespace(anthropic_api_key="test", assistant_model="mock"),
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


def test_refused_stream_sends_server_copy_only(monkeypatch):
    partials = [
        {"refused": True},
        {"refused": True, "sentences": [{"text": "모델이 쓴 임의의 거절 문구", "document_ids": []}]},
    ]
    events = _rag(monkeypatch, partials)
    assert events[-1][1].refused
    assert " ".join(_texts(events)) == docent_stream.no_evidence("ko")


def test_malformed_final_output_keeps_sentences_already_sent(monkeypatch):
    partials = [
        {"refused": False, "sentences": [{"text": "첫 문장.", "document_ids": [4]}, {"text": "둘", "document_ids": [4]}]},
        {"refused": False, "sentences": [{"text": "첫 문장.", "document_ids": [4]}, "깨진 항목"]},
    ]
    events = _rag(monkeypatch, partials)
    assert _texts(events) == ["첫 문장."]
    assert events[-1][1].answer == "첫 문장." and not events[-1][1].refused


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
