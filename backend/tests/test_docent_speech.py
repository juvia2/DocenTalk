import pytest

from app.core.config import get_settings
from app.docent.speech import sign, speech_for, split_sentences, verify


@pytest.fixture
def secret(monkeypatch):
    monkeypatch.setenv("TTS_SECRET", "k")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def no_secret(monkeypatch):
    monkeypatch.setenv("TTS_SECRET", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_split_keeps_decimals_and_splits_on_sentence_ends():
    assert split_sentences("1.5m 크기다. 왜일까? 답은\n여기!") == ["1.5m 크기다.", "왜일까?", "답은", "여기!"]


def test_sign_round_trip_and_lang_binding(secret):
    s = sign("문장.", "ko")
    assert verify("문장.", "ko", s) and not verify("문장.", "en", s) and not verify("문장!", "ko", s)


def test_no_secret_means_unsigned(no_secret):
    assert sign("문장.", "ko") == "" and not verify("문장.", "ko", "")


def test_speech_for_signs_each_sentence(secret):
    speech = speech_for("가. 나.", "ko")
    assert [s.text for s in speech] == ["가.", "나."] and all(verify(s.text, s.lang, s.sig) for s in speech)
