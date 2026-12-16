"""NVIDIA 무료 호스팅 API(build.nvidia.com)로 구조화 답변을 받는다. 모델 비교 평가와 예비 경로용.

이용 범위는 프로토타이핑·연구·개발·시험으로 제한된다(docs.api.nvidia.com/nim/docs/product).
OpenAI 호환 REST를 httpx 로 직접 부른다(새 의존성을 늘리지 않는다).
호출마다 모델·소요 초·토큰·상태를 기록해 성능 이력으로 쓴다(서버 로그, NVIDIA_CALL_LOG 파일).
"""

import json
import logging
import re
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
from fastapi import HTTPException
from pydantic import BaseModel

from app.core.config import get_settings

logger = logging.getLogger(__name__)

BASE_URL = "https://integrate.api.nvidia.com/v1"
MAX_RETRIES = 3
# 추론 모델은 추론에 토큰을 쓰므로 넉넉히 둔다(400이면 본문이 비는 일이 있었다).
MAX_TOKENS = 8192
FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


def _record(record: dict, path: str) -> None:
    line = json.dumps(record, ensure_ascii=False)
    logger.info("nvidia call %s", line)
    if path:
        file = Path(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def structured(schema: type[BaseModel], instruction: str, data: dict) -> BaseModel:
    """`with_structured_output(schema)` 와 같이 schema 인스턴스를 돌려준다. 실패는 httpx.HTTPError·ValueError."""
    settings = get_settings()
    if settings.nvidia_api_key is None or not settings.nvidia_model:
        raise HTTPException(503, "AI 연결 설정이 필요해요.")
    system = (
        f"{instruction}\n\n다음 JSON 스키마에 맞는 JSON 객체 하나만 출력하세요. 설명·코드 블록 없이 JSON만 출력합니다.\n"
        f"{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
    )
    body = {
        "model": settings.nvidia_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
        ],
        "max_tokens": MAX_TOKENS,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {settings.nvidia_api_key.get_secret_value()}"}
    record = {
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        "model": settings.nvidia_model,
        "task": schema.__name__,
        "attempts": 0,
    }
    started = time.monotonic()
    try:
        for attempt in range(MAX_RETRIES):
            record["attempts"] = attempt + 1
            response = httpx.post(
                f"{BASE_URL}/chat/completions", json=body, headers=headers, timeout=settings.nvidia_timeout
            )
            record["status"] = response.status_code
            if response.status_code == 429 and attempt < MAX_RETRIES - 1:
                time.sleep(5 * 2**attempt)  # 무료 키는 분당 요청 수가 제한된다(커뮤니티 보고 약 40회).
                continue
            response.raise_for_status()
            break
        payload = response.json()
        choice = payload["choices"][0]
        record["finish_reason"] = choice.get("finish_reason")
        record["usage"] = payload.get("usage")
        content = choice["message"].get("content")
        if not content:
            raise ValueError(f"NVIDIA 응답 본문이 비었습니다(finish_reason={choice.get('finish_reason')}).")
        return schema.model_validate_json(FENCE.sub("", content.strip()))
    except Exception as exc:
        record["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        raise
    finally:
        record["seconds"] = round(time.monotonic() - started, 1)
        _record(record, settings.nvidia_call_log)
