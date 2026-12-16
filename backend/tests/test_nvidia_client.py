"""NVIDIA 무료 API 클라이언트: 네트워크 없이 httpx.post 를 대체해 동작만 확인한다."""

from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException
from pydantic import BaseModel, SecretStr

from app.clients import nvidia_client


class Answer(BaseModel):
    answer: str


SETTINGS = SimpleNamespace(
    nvidia_api_key=SecretStr("nvapi-test"), nvidia_model="m", nvidia_timeout=5, nvidia_call_log=""
)


def reply(status: int, content: str | None = None) -> httpx.Response:
    body = {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}
    return httpx.Response(status, json=body, request=httpx.Request("POST", nvidia_client.BASE_URL))


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    monkeypatch.setattr(nvidia_client, "get_settings", lambda: SETTINGS)
    monkeypatch.setattr(nvidia_client.time, "sleep", lambda _: None)


def test_parses_json_wrapped_in_code_fence(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply(200, '```json\n{"answer": "안녕"}\n```'))

    assert nvidia_client.structured(Answer, "지시", {"q": 1}) == Answer(answer="안녕")


def test_empty_content_raises_value_error(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply(200, None))

    with pytest.raises(ValueError, match="비었"):
        nvidia_client.structured(Answer, "지시", {})


def test_missing_key_returns_503(monkeypatch):
    monkeypatch.setattr(
        nvidia_client, "get_settings", lambda: SimpleNamespace(nvidia_api_key=None, nvidia_model="m")
    )
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("키 없이 호출"))

    with pytest.raises(HTTPException) as exc:
        nvidia_client.structured(Answer, "지시", {})

    assert exc.value.status_code == 503


def test_retries_after_429(monkeypatch):
    replies = iter([reply(429), reply(200, '{"answer": "ok"}')])
    monkeypatch.setattr(httpx, "post", lambda *a, **k: next(replies))

    assert nvidia_client.structured(Answer, "지시", {}).answer == "ok"


def test_each_call_appends_one_history_line(monkeypatch, tmp_path):
    """성공·실패 모두 모델·작업·소요 초·상태가 JSONL 한 줄로 남는다."""
    import json

    log = tmp_path / "nvidia" / "calls.jsonl"
    monkeypatch.setattr(nvidia_client, "get_settings", lambda: SimpleNamespace(**{**vars(SETTINGS), "nvidia_call_log": str(log)}))
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply(200, '{"answer": "ok"}'))
    nvidia_client.structured(Answer, "지시", {})
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply(200, None))
    with pytest.raises(ValueError):
        nvidia_client.structured(Answer, "지시", {})

    first, second = [json.loads(line) for line in log.read_text().splitlines()]
    assert first["model"] == "m" and first["task"] == "Answer" and first["status"] == 200
    assert first["attempts"] == 1 and first["finish_reason"] == "stop" and "seconds" in first and "error" not in first
    assert second["error"].startswith("ValueError")
