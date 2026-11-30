"""Voyage embedding client: batching keeps order, 429 is retried, dimension is checked."""

from types import SimpleNamespace

import httpx
import pytest
from pydantic import SecretStr

from app.clients import embedding_client as ec

SETTINGS = SimpleNamespace(voyage_api_key=SecretStr("k"), embedding_model="voyage-4", embedding_batch_size=2)


def _fake_post(calls, statuses=(), dim=ec.EMBEDDING_DIMENSION):
    statuses = list(statuses)

    def post(url, json, headers, timeout):
        calls.append(json)
        status = statuses.pop(0) if statuses else 200
        # return in reverse index order to prove the client sorts by index
        data = [{"index": i, "embedding": [float(len(t))] * dim} for i, t in enumerate(json["input"])][::-1]
        return httpx.Response(status, json={"data": data}, request=httpx.Request("POST", url))

    return post


@pytest.fixture(autouse=True)
def _settings(monkeypatch):
    monkeypatch.setattr(ec, "get_settings", lambda: SETTINGS)
    monkeypatch.setattr(ec.time, "sleep", lambda s: None)


def test_embed_texts_batches_in_order(monkeypatch):
    calls = []
    monkeypatch.setattr(ec.httpx, "post", _fake_post(calls))
    vectors = ec.embed_texts(["a", "bb", "ccc"])
    assert [v[0] for v in vectors] == [1.0, 2.0, 3.0]
    assert [c["input"] for c in calls] == [["a", "bb"], ["ccc"]]
    assert calls[0]["input_type"] == "document" and calls[0]["output_dimension"] == ec.EMBEDDING_DIMENSION


def test_embed_query_retries_rate_limit(monkeypatch):
    calls = []
    monkeypatch.setattr(ec.httpx, "post", _fake_post(calls, statuses=[429, 200]))
    assert len(ec.embed_query("q")) == ec.EMBEDDING_DIMENSION
    assert len(calls) == 2 and calls[0]["input_type"] == "query"


def test_wrong_dimension_is_rejected(monkeypatch):
    monkeypatch.setattr(ec.httpx, "post", _fake_post([], dim=3))
    with pytest.raises(ValueError):
        ec.embed_query("q")


def test_missing_key(monkeypatch):
    monkeypatch.setattr(ec, "get_settings", lambda: SimpleNamespace(voyage_api_key=None))
    with pytest.raises(RuntimeError):
        ec.embed_query("q")
