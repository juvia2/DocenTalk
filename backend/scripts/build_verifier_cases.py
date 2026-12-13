"""문장 검사 시험(2026-12-12)에 쓴 문장을 고정 시험 세트로 옮긴다.

사용: uv run python -m scripts.build_verifier_cases --labels labels.json [--list]
원본 평가 기록(docs/eval-runs, 깃 밖)이 있는 자리에서만 다시 만들 수 있다.
--list 는 정답을 매길 문장 목록(id, 문장)만 출력한다.
"""

import argparse
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
RUNS = PROJECT / "docs" / "eval-runs"
OUT = PROJECT / "backend" / "tests" / "questions" / "verifier-cases.json"


def _sentences(text: str) -> list[str]:
    # 시험 때와 같은 문장 나누기여야 같은 문장이 나온다.
    return [part.strip() for part in re.split(r"(?<=[다요]\.)\s+|\n+", text) if len(part.strip()) > 8]


def cases(runs: Path = RUNS) -> list[dict]:
    built = []
    spike = runs / "2026-12-12-checker-spike" / "sonnet-v2.jsonl"
    for line in spike.read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        row = json.loads((runs / item["file"]).read_text(encoding="utf-8").splitlines()[item["row"]])
        answer = _sentences(row["response"]["answer"])
        index = answer.index(item["sentence"])
        used = {source["document_id"] for source in row["response"]["sources"]}
        data = row["model_input"]["data"]
        data = json.loads(data) if isinstance(data, str) else data
        run = item["file"].split("/")[0].removeprefix("2026-12-")
        built.append({
            "id": f"{item['case']}:{run}:{Path(item['file']).stem}:{item['row']}:{index}",
            "label": None,
            "kind": "",
            "lang": "ko",
            "payload": {
                "artwork": data.get("artwork", {}),
                "question": row["question"],
                "history": row.get("history", []),
                "earlier_sentences": answer[:index],
                "sources": [
                    {
                        "document_id": chunk["metadata"]["document_id"],
                        "title": chunk["metadata"].get("title"),
                        "source_name": chunk["metadata"].get("source_name"),
                        "speaker": chunk["metadata"].get("speaker"),
                        "annotation": chunk["metadata"].get("annotation"),
                        "text": chunk["text"],
                    }
                    for chunk in row["retrieved"]
                    if chunk["metadata"]["document_id"] in used
                ],
                "sentence": item["sentence"],
            },
        })
    return built


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--runs", type=Path, default=RUNS, help="평가 기록 폴더 (기본: docs/eval-runs)")
    args = parser.parse_args(argv)
    built = cases(args.runs)
    if args.list:
        for case in built:
            print(case["id"], "|", case["payload"]["sentence"])
        return 0
    if args.labels is None:
        parser.error("--labels 가 필요합니다.")
    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    for case in built:
        label = labels.get(case["id"], {"label": "ok", "kind": ""})  # 한 번도 불합격되지 않은 문장은 맞음
        if label["label"] not in ("ok", "wrong"):
            raise SystemExit(f"정답 표시가 잘못됐습니다: {case['id']}")
        case.update(label=label["label"], kind=label.get("kind", ""))
    unknown = set(labels) - {case["id"] for case in built}
    if unknown:
        raise SystemExit(f"시험 세트에 없는 id: {sorted(unknown)[:5]}")
    OUT.write_text(json.dumps(built, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(built)}문장 기록: {OUT} (틀림 {sum(case['label'] == 'wrong' for case in built)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
