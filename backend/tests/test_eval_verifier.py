"""검사 모델 평가의 집계는 모델 없이 계산된다."""

from scripts.eval_verifier import summarize


def test_summarize_counts_majority_and_unstable():
    rows = [
        {"id": "a", "label": "wrong", "verdicts": ["fail", "fail", "pass"], "seconds": [1, 2, 3], "input_tokens": 10, "output_tokens": 1},
        {"id": "b", "label": "ok", "verdicts": ["pass", "pass", "pass"], "seconds": [1, 1, 1], "input_tokens": 20, "output_tokens": 2},
        {"id": "c", "label": "ok", "verdicts": ["fail", "fail", "fail"], "seconds": [2, 2, 2], "input_tokens": 30, "output_tokens": 3},
    ]
    s = summarize(rows)
    assert (s["wrong_caught"], s["wrong_total"], s["ok_rejected"], s["ok_total"], s["unstable"]) == (1, 1, 1, 2, 1)
    assert s["seconds_median"] == 2 and s["seconds_max"] == 3
    assert s["input_tokens"] == 60 and s["output_tokens"] == 6


def test_summarize_counts_a_failed_call_as_rejection_and_reports_errors():
    rows = [{"id": "a", "label": "ok", "verdicts": ["error", "error", "pass"], "seconds": [8, 8, 1], "input_tokens": 0, "output_tokens": 0}]
    s = summarize(rows)
    assert s["ok_rejected"] == 1 and s["errors"] == 2 and s["unstable"] == 1


def test_fixture_payloads_have_the_verifier_shape():
    import json

    from scripts.eval_verifier import CASES

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    assert len(cases) == 180 and len({case["id"] for case in cases}) == 180
    assert {case["label"] for case in cases} == {"ok", "wrong"}
    for case in cases:
        assert set(case["payload"]) == {"artwork", "question", "history", "earlier_sentences", "sources", "sentence"}
        assert case["payload"]["sources"] and case["payload"]["question"]
        assert all(set(source) == {"document_id", "title", "source_name", "speaker", "annotation", "text"} for source in case["payload"]["sources"])
