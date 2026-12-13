"""문장 대조 검사 호출: 입력 구성, 다시 묻기, 실패는 불합격."""

import asyncio
import time
from types import SimpleNamespace

import pytest

from app.docent import verify
from app.docent.verify import (
    Verdict,
    verification_enabled,
    verifier_payload,
    verify_sentence,
    verify_sentences,
)

PASS = Verdict(verdict="pass", rule=0, reason="")
FAIL = Verdict(verdict="fail", rule=2, reason="주체가 다르다")


def doc(document_id, text, annotation=None):
    return SimpleNamespace(
        metadata={"document_id": document_id, "title": f"문서 {document_id}", "source_name": "미술관",
                  "annotation": annotation, "chunk_id": 1},
        page_content=text,
    )


@pytest.fixture
def fake_model(monkeypatch):
    """outcomes 를 호출 순서대로 낸다. 항목은 Verdict, 예외, 또는 (지연 초, Verdict)."""
    state = SimpleNamespace(outcomes=[], calls=[])

    class Fake:
        def invoke(self, messages):  # 동기 경로(verify_sentences)가 쓰는 호출
            state.calls.append(messages)
            outcome = state.outcomes.pop(0)
            if isinstance(outcome, tuple):
                time.sleep(outcome[0])
                outcome = outcome[1]
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        async def ainvoke(self, messages):
            state.calls.append(messages)
            outcome = state.outcomes.pop(0)
            if isinstance(outcome, tuple):
                await asyncio.sleep(outcome[0])
                outcome = outcome[1]
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

    monkeypatch.setattr(verify, "_model", lambda: Fake())
    monkeypatch.setattr(verify, "RETRY_WAIT_SECONDS", 0)
    return state


def test_payload_has_every_chunk_of_cited_documents_only():
    docs = [doc(4, "조각 가"), doc(4, "조각 나", annotation="감상 포인트"), doc(9, "다른 문서")]
    p = verifier_payload("문장.", [4], docs, ["앞 문장."], {"artwork": {"title": "t"}, "question": "q", "history": []})
    assert [s["text"] for s in p["sources"]] == ["조각 가", "조각 나"]
    assert p["sources"][1]["annotation"] == "감상 포인트"
    assert p["sources"][0]["document_id"] == 4 and "chunk_id" not in p["sources"][0]
    assert p["sentence"] == "문장." and p["earlier_sentences"] == ["앞 문장."] and p["question"] == "q"
    assert p["artwork"] == {"title": "t"} and p["history"] == []


def test_pass_and_fail_are_returned_as_is(fake_model):
    fake_model.outcomes = [PASS, FAIL]
    assert asyncio.run(verify_sentence({"sentence": "가."})) == PASS
    assert asyncio.run(verify_sentence({"sentence": "나."})) == FAIL
    system, human = fake_model.calls[0]
    assert system == ("system", verify.VERIFIER_RULES) and '"sentence": "가."' in human[1]


def test_failures_then_pass_is_pass(fake_model):
    fake_model.outcomes = [TimeoutError("slow"), ConnectionError("reset"), PASS]
    assert asyncio.run(verify_sentence({"sentence": "가."})) == PASS
    assert len(fake_model.calls) == 3


def test_three_failures_reject_the_sentence(fake_model):
    fake_model.outcomes = [TimeoutError("slow"), ConnectionError("reset"), ValueError("bad json")]
    verdict = asyncio.run(verify_sentence({"sentence": "가."}))
    assert verdict.verdict == "fail" and verdict.rule == -1 and "ValueError" in verdict.reason
    assert len(fake_model.calls) == 3


def test_one_model_is_built_for_a_whole_batch(fake_model, monkeypatch):
    built = []
    fake = verify._model()
    monkeypatch.setattr(verify, "_model", lambda: built.append(1) or fake)
    fake_model.outcomes = [PASS, PASS, PASS]
    assert verify_sentences([{"sentence": "가."}, {"sentence": "나."}, {"sentence": "다."}]) == [PASS, PASS, PASS]
    assert built == [1]


def test_answer_that_is_not_a_verdict_counts_as_failure(fake_model):
    fake_model.outcomes = [None, None, None]
    assert asyncio.run(verify_sentence({"sentence": "가."})).rule == -1


def test_verify_sentences_keeps_input_order(fake_model):
    fake_model.outcomes = [(0.05, PASS), FAIL]  # 첫 문장의 판정이 더 늦게 온다
    assert verify_sentences([{"sentence": "가."}, {"sentence": "나."}]) == [PASS, FAIL]
    assert verify_sentences([]) == []


@pytest.mark.parametrize("settings, enabled", [
    (SimpleNamespace(anthropic_api_key="k", verifier_model="claude-sonnet-5-5"), True),
    (SimpleNamespace(anthropic_api_key="k", verifier_model=""), False),
    (SimpleNamespace(anthropic_api_key=None, verifier_model="claude-sonnet-5-5"), False),
    (SimpleNamespace(anthropic_api_key="k"), False),  # 기존 테스트의 가짜 설정에는 이 필드가 없다
])
def test_verification_disabled_without_model_or_key(monkeypatch, settings, enabled):
    monkeypatch.setattr(verify, "get_settings", lambda: settings)
    assert verification_enabled() is enabled


def test_sync_batch_runs_without_an_event_loop_of_its_own(fake_model):
    """asyncio.run 마다 새 루프를 쓰면 공유 연결이 닫힌 루프에 묶여 검사가 실패했다 (평가 fact-003, fact-005)."""
    fake_model.outcomes = [PASS]

    async def inside_a_running_loop():
        return verify_sentences([{"sentence": "가."}])

    assert asyncio.run(inside_a_running_loop()) == [PASS]


def test_sync_batch_retries_and_rejects_like_the_async_path(fake_model):
    fake_model.outcomes = [TimeoutError("slow"), ConnectionError("reset"), ValueError("bad json")]
    assert verify_sentences([{"sentence": "가."}])[0].rule == -1


def test_verdict_writes_the_reason_before_the_verdict():
    # The structured output is generated in field order: the verdict must follow the reasoning.
    assert list(verify.Verdict.model_fields) == ["reason", "rule", "verdict"]
