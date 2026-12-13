"""답변을 문장으로 나누고 서명하는 도우미 (DB 없이)."""

from types import SimpleNamespace

import pytest
from pydantic import SecretStr, ValidationError

from app.docent import speech
from app.docent.speech import sign, speech_for, split_sentences, spoken, verify


def _secret(monkeypatch, value):
    # .env 의 TTS_SECRET 과 무관하게 한다.
    monkeypatch.setattr(speech, "get_settings", lambda: SimpleNamespace(tts_secret=value))


def test_split_keeps_decimals_and_splits_on_sentence_ends():
    assert split_sentences("1.5m 크기다. 왜일까? 답은\n여기!") == ["1.5m 크기다.", "왜일까?", "답은", "여기!"]


def test_sign_round_trip_and_lang_binding(monkeypatch):
    _secret(monkeypatch, SecretStr("k"))
    s = sign("문장.", "ko")
    assert verify("문장.", "ko", s) and not verify("문장.", "en", s) and not verify("문장!", "ko", s)


@pytest.mark.parametrize("value", [None, SecretStr("")])
def test_no_secret_means_unsigned(monkeypatch, value):
    _secret(monkeypatch, value)
    assert sign("문장.", "ko") == "" and not verify("문장.", "ko", "")


def test_speech_for_signs_each_sentence(monkeypatch):
    _secret(monkeypatch, SecretStr("k"))
    out = speech_for("하나. 둘!", "ko")
    assert [s.text for s in out] == ["하나.", "둘!"]
    assert all(verify(s.text, s.lang, s.sig) for s in out)


def test_spoken_rejects_unknown_lang(monkeypatch):
    _secret(monkeypatch, SecretStr("k"))
    with pytest.raises(ValidationError):
        spoken("x.", "fr")


def test_non_ascii_sig_is_rejected_not_raised(monkeypatch):
    _secret(monkeypatch, SecretStr("k"))
    assert verify("문장.", "ko", "é") is False


def test_lone_surrogate_is_rejected_not_raised(monkeypatch):
    _secret(monkeypatch, SecretStr("k"))
    assert verify("문장\ud800.", "ko", "abc") is False
