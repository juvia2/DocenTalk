"""답변을 문장으로 나누고 서명하는 도우미 (DB 없이)."""

import pytest

from app.core.config import get_settings
from app.docent.speech import sign, speech_for, split_sentences, verify


@pytest.fixture(autouse=True)
def _fresh_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_split_keeps_decimals_and_splits_on_sentence_ends():
    assert split_sentences("1.5m 크기다. 왜일까? 답은\n여기!") == ["1.5m 크기다.", "왜일까?", "답은", "여기!"]


def test_sign_round_trip_and_lang_binding(monkeypatch):
    monkeypatch.setenv("TTS_SECRET", "k")
    s = sign("문장.", "ko")
    assert verify("문장.", "ko", s) and not verify("문장.", "en", s) and not verify("문장!", "ko", s)


def test_no_secret_means_unsigned(monkeypatch):
    monkeypatch.delenv("TTS_SECRET", raising=False)
    assert sign("문장.", "ko") == "" and not verify("문장.", "ko", "")


def test_speech_for_signs_each_sentence(monkeypatch):
    monkeypatch.setenv("TTS_SECRET", "k")
    out = speech_for("하나. 둘!", "ko")
    assert [s.text for s in out] == ["하나.", "둘!"]
    assert all(verify(s.text, s.lang, s.sig) for s in out)
