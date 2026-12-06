"""카탈로그(작품 설명·작가 요약·사조 설명)의 영어 번역 저장소.

번역은 `data/mappings/translations.en.json`에 둔다. 항목 하나의 모양::

    {"artworks": {"<slug>": {"description": {
        "text": "...", "ko_sha256": "...", "model": "...", "drafted_at": "ISO 8601",
        "review": null | {"by": "...", "at": "ISO 8601", "en_sha256": "..."}}}},
     "artists": {"<slug>": {"summary": {...}}},
     "movements": {"<slug>": {"description": {...}}}}

공개 조건(둘 다 맞아야 영어로 나간다):
- `ko_sha256`이 지금 한국어 필드의 sha256과 같다 (한국어가 바뀌면 낡은 번역은 자동으로 빠진다).
- `review.en_sha256`이 지금 영어 텍스트의 sha256과 같다 (승인한 영어와 같은 글만 나간다).
`review`는 사람이 `approve`로만 남긴다. 초안을 만드는 스크립트는 쓰지 않는다.
"""

import hashlib
import json
from pathlib import Path


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_translations(path: Path) -> dict:
    """파일이 없으면 번역이 없는 것으로 본다. 빠진 구역은 빈 사전으로 채운다."""
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for section in ("artworks", "artists", "movements"):
        data.setdefault(section, {})
    return data


def stale_reason(entry: dict | None, ko_text: str | None) -> str | None:
    """공개하지 못하는 이유. 번역이 아직 없거나 공개할 수 있으면 None."""
    if not entry:
        return None
    if not ko_text:
        return "원문 없음"
    if entry.get("ko_sha256") != sha256_text(ko_text):
        return "원문 변경"
    review = entry.get("review")
    if not isinstance(review, dict):
        return "승인 없음"
    if review.get("en_sha256") != sha256_text(entry.get("text") or ""):
        return "승인 뒤 영어 수정"
    return None


def public_text(entry: dict | None, ko_text: str | None) -> str | None:
    """공개 조건을 모두 만족할 때만 영어 텍스트, 아니면 None."""
    if entry and stale_reason(entry, ko_text) is None:
        return entry["text"]
    return None
