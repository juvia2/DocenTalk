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

import argparse
import fnmatch
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# (구역, 대상 필드). 키는 "<구역>/<slug>/<필드>" 한 문자열로 다룬다.
FIELDS = (("artworks", "description"), ("artists", "summary"), ("movements", "description"))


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


def save_translations(path: Path, translations: dict) -> None:
    """임시 파일에 쓴 뒤 바꿔치기한다. 키를 정렬해 diff 가 안정되게 한다."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(translations, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def ko_texts(data: Path | None = None) -> dict[str, str]:
    """`data/processed` 의 한국어 최종 값. 빈 값은 뺀다. (preprocess 가 이 모듈을 가져오므로 늦게 가져온다.)"""
    from scripts.preprocess import load_processed

    rows = {
        "artworks": ("artworks.jsonl", "description"),
        "artists": ("artists.jsonl", "summary"),
        "movements": ("movements.jsonl", "description"),
    }
    texts = {}
    for section, (filename, field) in rows.items():
        for row in load_processed(filename, data):
            if row.get(field):
                texts[f"{section}/{row['slug']}/{field}"] = row[field]
    return texts


def _entries(translations: dict):
    for section, field in FIELDS:
        for slug, fields in translations[section].items():
            if field in fields:
                yield f"{section}/{slug}/{field}", fields[field]


def approve(
    translations: dict, patterns: list[str], reviewer: str, now: datetime, ko: dict[str, str]
) -> tuple[list[str], list[str]]:
    """패턴에 맞는 번역에 승인 기록을 남긴다. 한국어가 바뀐 번역은 승인하지 않고 건너뜀 목록에 넣는다.

    돌려주는 값: (승인한 키, 건너뛴 키).
    """
    approved, skipped = [], []
    for key, entry in _entries(translations):
        if not any(fnmatch.fnmatchcase(key, p) for p in patterns):
            continue
        if stale_reason(entry, ko.get(key)) in ("원문 변경", "원문 없음"):
            skipped.append(key)
            continue
        entry["review"] = {"by": reviewer, "at": now.isoformat(), "en_sha256": sha256_text(entry["text"])}
        approved.append(key)
    return approved, skipped


def sheet(translations: dict, ko: dict[str, str], keys: list[str] | None = None) -> str:
    """검수용 마크다운. 한국어와 영어를 나란히 놓고 상태를 적는다."""
    parts = []
    for key, entry in _entries(translations):
        if keys is not None and key not in keys:
            continue
        status = stale_reason(entry, ko.get(key)) or "승인됨"
        parts.append(f"## {key} — {status}\n\n**한국어**\n\n{ko.get(key, '(원문 없음)')}\n\n**English**\n\n{entry['text']}\n")
    return "\n".join(parts)


def _artist_keys(artist: str, translations: dict) -> list[str]:
    """작가 한 명의 번역 키: 그 작가 요약과 그 작가 작품의 설명."""
    from scripts.preprocess import load_processed

    slugs = {a["slug"] for a in load_processed("artworks.jsonl") if a["artist_slug"] == artist}
    keys = [f"artworks/{s}/description" for s in sorted(slugs)] + [f"artists/{artist}/summary"]
    return [k for k, _ in _entries(translations) if k in keys]


def main(argv: list[str] | None = None) -> int:
    from scripts.preprocess import TRANSLATIONS

    parser = argparse.ArgumentParser(description="영어 번역 검수표와 승인")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("sheet", help="한국어·영어 검수표(마크다운)를 출력")
    s.add_argument("--artist", help="작가 slug (생략하면 전체)")
    a = sub.add_parser("approve", help="번역을 승인 (사람이 직접 실행)")
    a.add_argument("patterns", nargs="*", help='예: "artworks/*" 또는 "artworks/the-kiss/description"')
    a.add_argument("--artist", help="작가 slug: 그 작가의 소개와 작품 설명을 한 번에 승인")
    a.add_argument("--reviewer", required=True, help="검수한 사람 (기본값 없음)")
    args = parser.parse_args(argv)
    if args.command == "approve" and bool(args.patterns) == bool(args.artist):
        parser.error("패턴이나 --artist 중 하나만 지정하세요")

    translations = read_translations(TRANSLATIONS)
    ko = ko_texts()
    if args.command == "sheet":
        keys = _artist_keys(args.artist, translations) if args.artist else None
        print(sheet(translations, ko, keys))
        return 0
    patterns = _artist_keys(args.artist, translations) if args.artist else args.patterns
    approved, skipped = approve(translations, patterns, args.reviewer, datetime.now().astimezone(), ko)
    save_translations(TRANSLATIONS, translations)
    print(f"승인 {len(approved)}건, 한국어가 바뀌어 건너뜀 {len(skipped)}건")
    for key in skipped:
        print("  건너뜀:", key)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
