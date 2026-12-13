"""Check one answer sentence against the documents it cites before it is shown."""

import asyncio
import json
import logging
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.documents import Document
from pydantic import BaseModel

from app.core.config import get_settings
from app.rag.prompts import VERIFIER_RULES

logger = logging.getLogger(__name__)


class Verdict(BaseModel):
    # The structured output is written in field order, so the reason comes first and the verdict
    # follows from it (a verdict written first left reasons that said "pass" under a "fail").
    reason: str
    # 0 통과, 1~7 검사 기준 번호, -1 검사 호출 실패.
    rule: int
    verdict: Literal["pass", "fail"]


def verification_enabled() -> bool:
    settings = get_settings()
    return settings.anthropic_api_key is not None and bool(getattr(settings, "verifier_model", ""))


def verifier_payload(
    text: str,
    document_ids: Sequence[int],
    docs: Sequence[Document],
    earlier: Sequence[str],
    context: dict,
) -> dict:
    """The sentence, every retrieved chunk of the documents it cites, and what resolves its pronouns."""
    cited = set(document_ids)
    return {
        "artwork": context.get("artwork", {}),
        "question": context.get("question"),
        "history": context.get("history", []),
        "earlier_sentences": list(earlier),
        "sources": [
            {
                "document_id": doc.metadata["document_id"],
                "title": doc.metadata.get("title"),
                "source_name": doc.metadata.get("source_name"),
                "speaker": doc.metadata.get("speaker"),
                "annotation": doc.metadata.get("annotation"),
                "text": doc.page_content[:5000],
            }
            for doc in docs
            if doc.metadata["document_id"] in cited
        ],
        "sentence": text,
    }


def _model():
    settings = get_settings()
    return ChatAnthropic(
        model=settings.verifier_model,
        api_key=settings.anthropic_api_key,
        timeout=8,
        max_retries=0,
        max_tokens=1024,
    ).with_structured_output(Verdict, method="json_schema")


RETRY_WAIT_SECONDS = 0.5
ATTEMPTS = 3


def _messages(payload: dict) -> list[tuple[str, str]]:
    return [("system", VERIFIER_RULES), ("human", json.dumps(payload, ensure_ascii=False))]


def _unchecked(error: Exception) -> Verdict:
    logger.warning("sentence check failed %d times: %s", ATTEMPTS, type(error).__name__)
    return Verdict(verdict="fail", rule=-1, reason=f"error: {type(error).__name__}")


async def verify_sentence(payload: dict, model=None) -> Verdict:
    """Ask up to three times; a sentence that could not be checked is rejected, never shown.

    Pass one ``model`` for all sentences of an answer so they share a connection pool.
    """
    model = model or _model()
    error: Exception = TypeError("no verdict")
    for attempt in range(ATTEMPTS):
        if attempt:
            await asyncio.sleep(RETRY_WAIT_SECONDS * attempt)
        try:
            verdict = await model.ainvoke(_messages(payload))
        except Exception as exc:  # noqa: BLE001 -- any provider failure means "not verified".
            error = exc
            continue
        if isinstance(verdict, Verdict):
            return verdict
        error = TypeError("no verdict")
    return _unchecked(error)


def _verify_blocking(payload: dict, model) -> Verdict:
    error: Exception = TypeError("no verdict")
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(RETRY_WAIT_SECONDS * attempt)
        try:
            verdict = model.invoke(_messages(payload))
        except Exception as exc:  # noqa: BLE001 -- any provider failure means "not verified".
            error = exc
            continue
        if isinstance(verdict, Verdict):
            return verdict
        error = TypeError("no verdict")
    return _unchecked(error)


def verify_sentences(payloads: list[dict]) -> list[Verdict]:
    """Synchronous path: check all sentences at once on threads, results in input order.

    Threads, not asyncio.run: the provider's async connections are shared across calls, and a
    fresh event loop per answer left them tied to a closed loop (two valid answers were lost).
    """
    if not payloads:
        return []
    model = _model()
    with ThreadPoolExecutor(max_workers=min(8, len(payloads))) as pool:
        return list(pool.map(lambda payload: _verify_blocking(payload, model), payloads))
