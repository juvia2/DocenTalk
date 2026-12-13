"""Capture real docent answers for the 30 general and 9 accuracy review cases.

Run from backend/ with configured TiDB, Chroma, OpenAI embeddings, and Anthropic (Claude) access::

    python -m scripts.eval_docent --out ../docs/eval-runs/2026-10-14

The script records evidence and automatic contract checks. A human must judge
each answer against pass_conditions and failure_signals before reporting a
quality pass rate.
"""

import argparse
import hashlib
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

from app.core.config import get_settings
from app.docent import service as docent_service
from app.models import Artwork
from app.rag.prompts import PROMPT_VERSION, VERIFIER_VERSION
from app.rag.retriever import COMPARISON_K, OWN_K, TOP_K
from app.schemas.chat import ChatRequest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
GENERAL = ROOT / "tests/questions/rag-eval.json"
ACCURACY = ROOT / "tests/questions/prompt-accuracy.json"
GENERAL_EN = ROOT / "tests/questions/rag-eval-en.json"
ACCURACY_EN = ROOT / "tests/questions/prompt-accuracy-en.json"
CONTEXT = ROOT / "tests/questions/art-history-context.json"
DATA_SUCCESS = PROJECT / "data/processed/_SUCCESS.json"
HANGUL = re.compile("[가-힣]")


def answer_language_checks(answer: str) -> dict[str, bool]:
    """영어 모드 답변의 자동 검사: 한글이 한 글자도 없어야 한다. (이모지는 서버가 제거한다.)"""
    return {"english_only": not HANGUL.search(answer)}


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cases(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def _topics(keys: set[str]) -> set[str]:
    return {key.removesuffix(".en") for key in keys}


def evaluate(session, cases: list[dict], lang: str = "ko") -> list[dict]:
    slugs = {case["artwork_slug"] for case in cases}
    artwork_ids = dict(
        session.execute(select(Artwork.slug, Artwork.id).where(Artwork.slug.in_(slugs))).all()
    )
    rows = []
    for case in cases:
        row = {
            "case_id": case["id"],
            "lang": lang,
            "category": case["category"],
            "artwork_slug": case["artwork_slug"],
            "question": case["question"],
            "history": case.get("history", []),
            "expected": case.get("expected", {"refused": case.get("expected_refused")}),
            "pass_conditions": case.get("pass_conditions", []),
            "failure_signals": case.get("failure_signals", []),
            "retrieved": [],
            "model_input": None,
            "model_output": None,
            "response": None,
            "automatic": {},
            # 문장 대조 검사가 떨어뜨린 문장과 이유. 검사를 껐으면 빈 목록이고 버전은 None.
            "dropped": [],
            "verifier_version": VERIFIER_VERSION if docent_service.verification_enabled() else None,
            "human_review": None,
        }
        artwork_id = artwork_ids.get(case["artwork_slug"])
        if artwork_id is None:
            row["setup_error"] = "작품 slug를 DB에서 찾지 못했습니다."
            rows.append(row)
            continue
        original_retrieve = docent_service.retrieve
        original_generate = docent_service.generate

        def capture_retrieve(*args, _original=original_retrieve, _row=row, **kwargs):
            docs = _original(*args, **kwargs)
            _row["retrieved"] = [
                {"metadata": doc.metadata, "text": doc.page_content} for doc in docs
            ]
            return docs

        def capture_generate(schema, instruction, data, _original=original_generate, _row=row):
            _row["model_input"] = {"system": instruction, "data": data}
            draft = _original(schema, instruction, data)
            _row["model_output"] = draft.model_dump(mode="json")
            return draft

        original_verify = docent_service.verify_sentences

        def capture_verify(payloads, _original=original_verify, _row=row):
            verdicts = _original(payloads)
            _row["dropped"] = [
                {"text": payload["sentence"], "rule": verdict.rule, "reason": verdict.reason}
                for payload, verdict in zip(payloads, verdicts, strict=True)
                if verdict.verdict != "pass"
            ]
            return verdicts

        docent_service.retrieve = capture_retrieve
        docent_service.generate = capture_generate
        docent_service.verify_sentences = capture_verify
        started = time.monotonic()
        try:
            response = docent_service.answer(
                session, artwork_id, ChatRequest.model_validate(case), lang=lang
            )
            row["elapsed_s"] = round(time.monotonic() - started, 2)
            row["response"] = response.model_dump(mode="json")
            expected_refused = row["expected"]["refused"]
            retrieved_ids = {
                doc["metadata"]["document_id"] for doc in row["retrieved"]
            }
            returned_ids = {source.document_id for source in response.sources}
            target_keys = set(
                case.get("target_doc_keys")
                or row["expected"].get("target_doc_keys")
                or []
            )
            retrieved_keys = {
                doc["metadata"].get("doc_key") for doc in row["retrieved"]
                if doc["metadata"].get("doc_key")
            }
            delivered_text = "\n".join(
                source["text"] for source in (row["model_input"] or {}).get("data", {}).get("sources", [])
            )
            required_context = case.get("required_context") or []
            row["automatic"] = {
                "refused_matches": response.refused == expected_refused,
                "source_ids_in_retrieval": returned_ids <= retrieved_ids,
                "source_required_satisfied": bool(returned_ids)
                if row["expected"].get("source_required")
                else True,
                "target_evidence_retrieved": bool(_topics(target_keys) & _topics(retrieved_keys))
                if target_keys
                else None,
                "required_context_delivered": all(
                    phrase in delivered_text for phrase in required_context
                ) if required_context else None,
            }
            if lang == "en":
                row["automatic"].update(answer_language_checks(response.answer))
        except Exception as exc:  # noqa: BLE001 - retain the remaining evaluation cases
            row["execution_error"] = type(exc).__name__
            session.rollback()
        finally:
            docent_service.retrieve = original_retrieve
            docent_service.generate = original_generate
            docent_service.verify_sentences = original_verify
        rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lang", choices=("ko", "en"), default="ko", help="en이면 영어 질문 세트로 lang=en 답변을 받는다")
    parser.add_argument("--style", choices=("easy", "standard", "deep"), help="모든 문항에 이 설명 스타일을 지정한다")
    parser.add_argument("--context", action="store_true", help="미술사 맥락 문항(art-history-context.json, 한국어)도 함께 돌린다")
    args = parser.parse_args(argv)
    settings = get_settings()
    nvidia = settings.llm_provider == "nvidia"
    answer_key = settings.nvidia_api_key if nvidia else settings.anthropic_api_key
    if settings.voyage_api_key is None or answer_key is None or (nvidia and not settings.nvidia_model):
        parser.error(
            "VOYAGE_API_KEY(임베딩)와 답변 키가 모두 있어야 실제 도슨트 평가를 실행할 수 있습니다. "
            "LLM_PROVIDER=nvidia 이면 NVIDIA_API_KEY와 NVIDIA_MODEL, 아니면 ANTHROPIC_API_KEY가 필요합니다."
        )

    from app.db.session import SessionLocal

    general, accuracy = (GENERAL_EN, ACCURACY_EN) if args.lang == "en" else (GENERAL, ACCURACY)
    cases = _cases(general) + _cases(accuracy)
    if args.context and args.lang == "ko":
        cases += _cases(CONTEXT)
    if args.style:
        cases = [{**case, "explanation_style": args.style} for case in cases]
    with SessionLocal() as session:
        rows = evaluate(session, cases, args.lang)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "cases.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows),
        encoding="utf-8",
    )
    instruction = docent_service.instructions(None, None)
    (args.out / "system-prompt.txt").write_text(instruction, encoding="utf-8")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=PROJECT, capture_output=True, text=True, check=False
    )
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=PROJECT, capture_output=True, text=True, check=False
    )
    manifest = {
        "ran_at_utc": datetime.now(UTC).isoformat(),
        "git_commit": commit.stdout.strip() if commit.returncode == 0 else None,
        "working_tree_dirty": bool(status.stdout.strip()) if status.returncode == 0 else None,
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": hashlib.sha256(instruction.encode()).hexdigest(),
        "provider": settings.llm_provider,
        "model": settings.nvidia_model if settings.llm_provider == "nvidia" else settings.assistant_model,
        "verifier_model": settings.verifier_model or None,
        "verifier_version": VERIFIER_VERSION if settings.verifier_model else None,
        "embedding_model": settings.embedding_model,
        "chroma_chunks_collection": settings.chroma_chunks_collection,
        "retrieval": {"top_k": TOP_K, "own_k": OWN_K, "comparison_k": COMPARISON_K},
        "data_success_sha256": _digest(DATA_SUCCESS) if DATA_SUCCESS.exists() else None,
        "lang": args.lang,
        "style": args.style,
        "question_sha256": {"general": _digest(general), "accuracy": _digest(accuracy)},
        "case_count": len(rows),
        "execution_errors": sum("execution_error" in row or "setup_error" in row for row in rows),
        "human_review_status": "pending",
    }
    (args.out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{len(rows)}개 사례 기록: {args.out}")
    print("자동 계약 검사만 기록했습니다. 의미·출처·원문 복제 여부는 사람의 검토가 필요합니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
