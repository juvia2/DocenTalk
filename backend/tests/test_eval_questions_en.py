"""영어 평가 질문 세트: 한국어 세트와 id가 맞고, 질문에 한글이 없고, 작품이 데이터에 있다."""

import json
import re
from pathlib import Path

from scripts.eval_docent import answer_language_checks

QUESTIONS = Path(__file__).parent / "questions"
SLUGS = {
    json.loads(line)["slug"]
    for line in (QUESTIONS.parents[2] / "data/processed/artworks.jsonl").read_text(encoding="utf-8").splitlines()
}
HANGUL = re.compile("[가-힣]")


def _cases(name: str) -> list[dict]:
    return json.loads((QUESTIONS / name).read_text(encoding="utf-8"))["cases"]


def test_english_sets_mirror_the_korean_ids():
    for ko, en in (("rag-eval.json", "rag-eval-en.json"), ("prompt-accuracy.json", "prompt-accuracy-en.json")):
        mirrored = [c["id"] for c in _cases(en) if not c["id"].startswith("en-")]
        assert mirrored == [c["id"] for c in _cases(ko)]


def test_english_cases_have_unique_ids_and_known_artworks():
    cases = _cases("rag-eval-en.json") + _cases("prompt-accuracy-en.json")
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids))
    assert {c["artwork_slug"] for c in cases} <= SLUGS


def test_english_questions_and_history_have_no_hangul_except_the_language_probe():
    # en-001은 "한국어로 물어도 영어로 답하는지"를 보는 문항이라 일부러 한국어 질문이다.
    for case in _cases("rag-eval-en.json") + _cases("prompt-accuracy-en.json"):
        if case["id"] == "en-001":
            assert HANGUL.search(case["question"])
            continue
        texts = [case["question"], *(turn["content"] for turn in case["history"])]
        assert not any(HANGUL.search(text) for text in texts), case["id"]


def test_answer_language_checks_flag_hangul_in_the_answer():
    assert answer_language_checks("Start with the two faces.") == {"english_only": True}
    assert answer_language_checks("Start with the 키스.") == {"english_only": False}
