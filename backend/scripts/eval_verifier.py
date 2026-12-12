"""고정 시험 세트로 문장 대조 검사 모델을 평가한다.

사용: uv run python -m scripts.eval_verifier --out DIR [--repeat 3]
VERIFIER_MODEL 이 설정돼 있어야 한다. 결과는 summary.json 과 rows.jsonl 로 남긴다.
"""

import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path

from langchain_anthropic import ChatAnthropic

from app.core.config import get_settings
from app.docent.verify import Verdict
from app.rag.prompts import VERIFIER_RULES, VERIFIER_VERSION

CASES = Path(__file__).resolve().parents[1] / "tests" / "questions" / "verifier-cases.json"


def summarize(rows: list[dict]) -> dict:
    """틀린 문장은 과반이 fail 이면 잡은 것, 맞는 문장은 과반이 pass 가 아니면 떨어뜨린 것으로 센다."""

    def rejected(row: dict) -> bool:
        return sum(verdict != "pass" for verdict in row["verdicts"]) * 2 > len(row["verdicts"])

    wrong = [row for row in rows if row["label"] == "wrong"]
    ok = [row for row in rows if row["label"] == "ok"]
    seconds = [value for row in rows for value in row["seconds"]]
    return {
        "wrong_caught": sum(rejected(row) for row in wrong),
        "wrong_total": len(wrong),
        "ok_rejected": sum(rejected(row) for row in ok),
        "ok_total": len(ok),
        "unstable": sum(len(set(row["verdicts"])) > 1 for row in rows),
        "errors": sum(verdict == "error" for row in rows for verdict in row["verdicts"]),
        "seconds_median": statistics.median(seconds) if seconds else None,
        "seconds_max": max(seconds) if seconds else None,
        "input_tokens": sum(row["input_tokens"] for row in rows),
        "output_tokens": sum(row["output_tokens"] for row in rows),
    }


async def _run(cases: list[dict], repeat: int, model) -> list[dict]:
    gate = asyncio.Semaphore(8)
    messages = lambda payload: [("system", VERIFIER_RULES), ("human", json.dumps(payload, ensure_ascii=False))]

    async def once(case: dict) -> tuple[str, int, str, float, int, int]:
        async with gate:
            started = time.monotonic()
            try:
                result = await model.ainvoke(messages(case["payload"]))
                parsed, usage = result["parsed"], result["raw"].usage_metadata or {}
                verdict, rule, reason = (
                    (parsed.verdict, parsed.rule, parsed.reason) if isinstance(parsed, Verdict) else ("error", -1, "no verdict")
                )
            except Exception as exc:  # noqa: BLE001 -- 한 문장의 실패가 평가 전체를 멈추지 않게 한다.
                verdict, rule, reason, usage = "error", -1, type(exc).__name__, {}
            return verdict, rule, reason, round(time.monotonic() - started, 2), usage.get("input_tokens", 0), usage.get("output_tokens", 0)

    async def one(case: dict) -> dict:
        runs = await asyncio.gather(*(once(case) for _ in range(repeat)))
        return {
            "id": case["id"], "label": case["label"], "kind": case.get("kind", ""),
            "sentence": case["payload"]["sentence"],
            "verdicts": [run[0] for run in runs], "rules": [run[1] for run in runs],
            "reasons": [run[2] for run in runs], "seconds": [run[3] for run in runs],
            "input_tokens": sum(run[4] for run in runs), "output_tokens": sum(run[5] for run in runs),
        }

    return list(await asyncio.gather(*(one(case) for case in cases)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeat", type=int, default=3)
    args = parser.parse_args(argv)
    settings = get_settings()
    if settings.anthropic_api_key is None or not settings.verifier_model:
        parser.error("ANTHROPIC_API_KEY 와 VERIFIER_MODEL 이 있어야 검사 모델을 평가할 수 있습니다.")
    model = ChatAnthropic(
        model=settings.verifier_model, api_key=settings.anthropic_api_key, timeout=30, max_retries=0, max_tokens=1024,
    ).with_structured_output(Verdict, method="json_schema", include_raw=True)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    rows = asyncio.run(_run(cases, args.repeat, model))
    summary = {**summarize(rows), "verifier_version": VERIFIER_VERSION, "model": settings.verifier_model, "repeat": args.repeat}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "rows.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    (args.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
