"""POST /api/tts: signed sentences only, capped by a daily character budget. Google is never called."""

import json
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.routes import tts as tts_route
from app.core.config import get_settings
from app.db.session import get_db
from app.docent import speech
from app.main import app
from app.models.tts_usage import TtsUsage
from app.services.tts_service import daily_limit, release, reserve

D = date(2026, 12, 9)


@pytest.fixture
def db():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    TtsUsage.__table__.create(engine)
    with Session(engine) as session:
        yield session


def test_daily_limit_uses_90_percent_of_month():
    assert daily_limit(date(2026, 12, 9), 1_000_000) == 29032  # 900000 // 31
    assert daily_limit(date(2027, 2, 1), 1_000_000) == 32142  # 900000 // 28


def test_reserve_never_exceeds_daily_limit(db):
    assert reserve(db, D, 60, 100) and not reserve(db, D, 50, 100) and reserve(db, D, 40, 100)
    assert db.get(TtsUsage, D).chars == 100


def test_release_gives_back_a_reservation_but_never_goes_below_zero(db):
    assert reserve(db, D, 60, 100)
    release(db, D, 60)
    assert db.get(TtsUsage, D).chars == 0
    release(db, D, 10)
    assert db.get(TtsUsage, D).chars == 0


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("TTS_SECRET", "s3cret")
    get_settings.cache_clear()
    calls = []
    monkeypatch.setattr(tts_route, "synthesize", lambda text, voice: calls.append((text, voice)) or b"MP3")
    monkeypatch.setattr(tts_route, "configured", lambda: True)
    monkeypatch.setattr(tts_route, "reserve", lambda db, day, n, limit: True)
    app.dependency_overrides[get_db] = lambda: iter([None])
    c = TestClient(app)
    c.calls = calls
    yield c
    app.dependency_overrides.clear()
    get_settings.cache_clear()


def body(text="안녕하세요.", lang="ko", sig=None, voice="female"):
    return {"text": text, "lang": lang, "sig": speech.sign(text, lang) if sig is None else sig, "voice": voice}


def test_tts_returns_mp3(client):
    r = client.post("/api/tts", json=body())
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/mpeg"
    assert r.headers["cache-control"] == "no-store"
    assert r.content == b"MP3"
    assert client.calls == [("안녕하세요.", "ko-KR-Chirp3-HD-Despina")]


@pytest.mark.parametrize(
    ("lang", "voice", "name"),
    [
        ("ko", "male", "ko-KR-Chirp3-HD-Alnilam"),
        ("en", "female", "en-US-Chirp3-HD-Despina"),
        ("en", "male", "en-US-Chirp3-HD-Algenib"),
    ],
)
def test_tts_uses_chosen_voice(client, lang, voice, name):
    text = "Hello." if lang == "en" else "안녕하세요."
    assert client.post("/api/tts", json=body(text, lang, voice=voice)).status_code == 200
    assert client.calls == [(text, name)]


@pytest.mark.parametrize("voice", [None, "child", ""])
def test_tts_requires_a_known_voice(client, voice):
    payload = body()
    if voice is None:
        del payload["voice"]
    else:
        payload["voice"] = voice
    assert client.post("/api/tts", json=payload).status_code == 422
    assert client.calls == []


@pytest.mark.parametrize("sig", ["bad", "\ud800", "한글"])
def test_tts_rejects_bad_signature(client, sig):
    # json.dumps escapes a lone surrogate as \\ud800, which is what a hostile client can send on the wire.
    r = client.post("/api/tts", content=json.dumps(body(sig=sig)), headers={"Content-Type": "application/json"})
    assert r.status_code == 403
    assert client.calls == []


def test_tts_returns_429_when_quota_reached(client, monkeypatch):
    monkeypatch.setattr(tts_route, "reserve", lambda db, day, n, limit: False)
    r = client.post("/api/tts", json=body())
    assert r.status_code == 429
    assert r.json() == {"detail": "tts_quota"}
    assert client.calls == []


def test_tts_unconfigured_is_503(client, monkeypatch):
    monkeypatch.setenv("TTS_VOICE_KO_FEMALE", "")
    get_settings.cache_clear()
    assert client.post("/api/tts", json=body()).status_code == 503


def test_tts_google_failure_is_502(client, monkeypatch):
    def boom(text, voice):
        raise RuntimeError("google down")

    released = []
    monkeypatch.setattr(tts_route, "synthesize", boom)
    monkeypatch.setattr(tts_route, "release", lambda db, day, n: released.append(n))
    assert client.post("/api/tts", json=body()).status_code == 502
    assert released == [len(body()["text"])]


def test_tts_accepts_any_sentence_the_grounding_check_lets_through(client):
    text = "가" * 1000  # grounding.check_sentence's ceiling
    assert client.post("/api/tts", json=body(text)).status_code == 200
    assert client.post("/api/tts", json=body("가" * 1001)).status_code == 422
