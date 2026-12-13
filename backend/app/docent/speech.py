"""Sentences of a docent answer, signed so only server-approved text can be read aloud."""

import hashlib
import hmac
import re

from app.core.config import get_settings
from app.schemas.chat import SpokenSentence

_SENTENCE_END = re.compile(r"(?<=[.?!。])\s+|\n+")


def split_sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_END.split(text) if part.strip()]


def _secret() -> bytes | None:
    secret = get_settings().tts_secret
    value = secret.get_secret_value() if secret is not None else ""
    return value.encode() if value else None


def sign(text: str, lang: str) -> str:
    key = _secret()
    if key is None:
        return ""
    return hmac.new(key, f"{lang}\n{text}".encode(), hashlib.sha256).hexdigest()


def verify(text: str, lang: str, sig: str) -> bool:
    try:
        expected = sign(text, lang)
        return bool(expected) and bool(sig) and hmac.compare_digest(expected.encode(), sig.encode())
    except UnicodeEncodeError:  # client-supplied text/sig can hold lone surrogates
        return False


def spoken(text: str, lang: str, paragraph: int = 1) -> SpokenSentence:
    return SpokenSentence(text=text, lang=lang, sig=sign(text, lang), paragraph=paragraph)


def speech_for(answer: str, lang: str) -> list[SpokenSentence]:
    return [spoken(text, lang) for text in split_sentences(answer)]
