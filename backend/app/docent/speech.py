"""답변을 문장으로 나누고 문장마다 서명한다. 서명된 문장만 /api/tts 가 읽어준다."""

import hashlib
import hmac
import re
from typing import Literal, cast

from app.core.config import get_settings
from app.schemas.chat import SpokenSentence

# 마침표 뒤에 공백이 없으면(1.5) 나누지 않는다.
_BOUNDARY = re.compile(r"(?<=[.?!。])\s+|\n+")


def split_sentences(text: str) -> list[str]:
    return [p.strip() for p in _BOUNDARY.split(text) if p.strip()]


def sign(text: str, lang: str) -> str:
    secret = get_settings().tts_secret
    if not secret:  # None or empty string (SecretStr has len)
        return ""
    return hmac.new(secret.get_secret_value().encode(), f"{lang}\n{text}".encode(), hashlib.sha256).hexdigest()


def verify(text: str, lang: str, sig: str) -> bool:
    try:
        expected = sign(text, lang)
        return bool(expected) and bool(sig) and hmac.compare_digest(expected.encode(), sig.encode())
    except UnicodeEncodeError:  # client-supplied text/sig can hold lone surrogates
        return False


def spoken(text: str, lang: str) -> SpokenSentence:
    return SpokenSentence(text=text, lang=cast(Literal["ko", "en"], lang), sig=sign(text, lang))


def speech_for(answer: str, lang: str) -> list[SpokenSentence]:
    return [spoken(s, lang) for s in split_sentences(answer)]
