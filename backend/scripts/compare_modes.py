"""모델·설명 스타일별 평가 결과(cases.jsonl)를 한 표로 비교한다.

    python -m scripts.compare_modes docs/eval-runs/2026-12-14-modes-* > report.md

폴더 이름 끝이 -easy/-standard/-deep이고 그 앞이 모델 별칭이다. 자동으로 셀 수 있는 것만 센다
(형식·인용·거절 일치·길이·시간). 의미·출처의 맞고 틀림은 사람이 원문과 대조해야 한다.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

FOREIGN = re.compile(r"[぀-ヿЀ-ӿ]")  # 가나·키릴 문자가 섞였는지
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿]")


def summarize(rows: list[dict]) -> dict:
    out = defaultdict(float)
    out["n"] = len(rows)
    chars, sentences, paragraphs, seconds = [], [], [], []
    for row in rows:
        if "execution_error" in row or "setup_error" in row or not row.get("response"):
            out["errors"] += 1
            continue
        response, auto = row["response"], row["automatic"]
        out["refused"] += bool(response["refused"])
        out["refuse_mismatch"] += auto.get("refused_matches") is False
        out["source_missing"] += auto.get("source_required_satisfied") is False
        answer = response["answer"]
        out["foreign_or_emoji"] += bool(FOREIGN.search(answer) or EMOJI.search(answer))
        if not response["refused"]:
            speech = response.get("speech") or []
            chars.append(len(answer))
            sentences.append(len(speech))
            paragraphs.append(max((s.get("paragraph", 1) for s in speech), default=1))
        retrieved = {d["metadata"].get("document_id") for d in row.get("retrieved", [])}
        for item in (row.get("model_output") or {}).get("sentences") or []:
            ids = item.get("document_ids") or []
            out["model_sentences"] += 1
            out["citation_bad"] += (not ids) or not set(ids) <= retrieved
        if "elapsed_s" in row:
            seconds.append(row["elapsed_s"])
    out["chars"] = mean(chars) if chars else 0
    out["sentences"] = mean(sentences) if sentences else 0
    out["paragraphs"] = mean(paragraphs) if paragraphs else 0
    out["seconds"] = mean(seconds) if seconds else float("nan")
    out["p90_seconds"] = sorted(seconds)[int(len(seconds) * 0.9)] if seconds else float("nan")
    return out


def main(paths: list[str]) -> None:
    table: dict[tuple[str, str], dict] = {}
    for path in map(Path, paths):
        file = path / "cases.jsonl"
        match = re.match(r".*-([a-z0-9.]+)-(easy|standard|deep)$", path.name)
        if not file.exists() or not match:
            continue
        rows = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
        table[(match.group(1), match.group(2))] = summarize(rows)
    print("| 모델 | 스타일 | 문항 | 실행오류 | 거절 | 거절 불일치 | 출처 누락 | 인용 오류/모델문장 | 평균 글자 | 평균 문장 | 평균 문단 | 평균 초 | 90% 초 | 외국문자·이모지 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for (model, style), s in sorted(table.items()):
        print(
            f"| {model} | {style} | {s['n']:.0f} | {s['errors']:.0f} | {s['refused']:.0f} | {s['refuse_mismatch']:.0f} | "
            f"{s['source_missing']:.0f} | {s['citation_bad']:.0f}/{s['model_sentences']:.0f} | {s['chars']:.0f} | "
            f"{s['sentences']:.1f} | {s['paragraphs']:.1f} | {s['seconds']:.1f} | {s['p90_seconds']:.1f} | {s['foreign_or_emoji']:.0f} |"
        )


if __name__ == "__main__":
    main(sys.argv[1:])
