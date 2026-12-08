"""영어 번역 초안을 Claude 로 만든다 (작품 설명·작가 요약·사조 설명).

초안은 `data/mappings/translations.en.json` 에 `review: null` 로만 저장한다. 공개는 사람이
`scripts.catalog_translations approve` 로 승인한 뒤에만 된다. 이 스크립트는 승인 기록을 쓰지 않는다.
한국어 원문이 그대로인 번역은 건드리지 않고, 없거나 한국어가 바뀐 항목만 다시 만든다.

backend/ 에서 실행::

    uv run python -m scripts.translate_catalog --dry-run             # 대상 건수와 글자 수만 (호출·저장 없음)
    uv run python -m scripts.translate_catalog --only "artworks/the-kiss/*" --limit 1
    uv run python -m scripts.translate_catalog                       # 전체 (Claude API 크레딧을 쓴다)

`ANTHROPIC_API_KEY` 가 필요하다. 항목마다 저장하므로 중간에 멈춰도 이어서 할 수 있다.
"""

import argparse
import fnmatch
import re
import sys
from collections.abc import Callable
from datetime import datetime

from scripts.catalog_translations import (
    ko_texts,
    read_translations,
    save_translations,
    sha256_text,
)
from scripts.preprocess import TRANSLATIONS, load_processed

DEFAULT_MODEL = "claude-sonnet-5-5"
HANGUL = re.compile("[가-힣]")

SYSTEM_PROMPT = """당신은 미술관 카탈로그 글을 한국어에서 영어로 옮기는 번역가입니다.
- 한국어 원문에 있는 사실만 옮깁니다. 설명을 덧붙이거나 빼지 않고, 해석을 바꾸지 않습니다.
- 작품 제목과 작가 이름은 사용자가 준 영어 표기를 그대로 씁니다. 목록에 없는 고유명사는 미술관·학계에서 통용되는 영어 표기를 씁니다.
- 문단 구분(빈 줄)을 그대로 유지합니다. 연도와 숫자는 바꾸지 않습니다.
- 어조는 미술관 해설처럼 차분하고 정확하게 합니다. 번역문만 출력하고 설명이나 머리말을 붙이지 않습니다.
- 마크다운(별표·밑줄·제목 줄) 없이 일반 글로 씁니다. 본문 속 작품 제목은 “ ”로 감쌉니다.
- 출력에 한글이 남으면 안 됩니다."""

# 작품 설명에서 문장마다 반복되면 읽기 어려운 성명. 작가 소개에서는 그대로 둔다.
SHORT_NAMES = {"Michelangelo Merisi da Caravaggio": "Caravaggio", "Rembrandt van Rijn": "Rembrandt"}


def tidy(text: str, names: dict[str, str]) -> str:
    """화면은 글자를 그대로 그리므로 표시 문자와 덧붙은 제목 줄을 걷어낸다."""
    text = re.sub(r"\*+([^*\n]+)\*+", r"“\1”", text).strip()
    title = names.get("title_en")
    if title and text.startswith(f"{title}\n"):
        text = text[len(title):].strip()
    full = names.get("artist_name_en")
    if full in SHORT_NAMES:
        text = text.replace(full, SHORT_NAMES[full])
    return text


def pending(translations: dict, ko: dict[str, str], only: list[str] | None = None) -> list[str]:
    """번역이 없거나 한국어가 바뀐 항목의 키. 한국어가 그대로인 번역은 건드리지 않는다."""
    keys = []
    for key, text in sorted(ko.items()):
        if only and not any(fnmatch.fnmatchcase(key, pattern) for pattern in only):
            continue
        section, slug, field = key.split("/", 2)
        entry = translations[section].get(slug, {}).get(field)
        if entry and entry.get("ko_sha256") == sha256_text(text):
            continue
        keys.append(key)
    return keys


def draft_one(ko_text: str, names: dict[str, str], call: Callable[[str, str], str]) -> str:
    """한 항목을 번역한다. 결과가 비었거나 한글이 남았으면 ValueError."""
    listed = "\n".join(f"- {name}: {value}" for name, value in names.items() if value) or "- (없음)"
    user = f"영어 표기(그대로 사용):\n{listed}\n\n번역할 한국어 원문:\n{ko_text}"
    text = tidy(call(SYSTEM_PROMPT, user) or "", names)
    if not text:
        raise ValueError("번역 결과가 비어 있음")
    if HANGUL.search(text):
        raise ValueError("번역 결과에 한글이 남아 있음")
    return text


def merge_draft(translations: dict, key: str, text: str, ko_text: str, model: str, now: datetime) -> None:
    """초안을 저장한다. 같은 항목의 옛 승인 기록은 새 초안에 따라가지 않는다(`review: None`)."""
    section, slug, field = key.split("/", 2)
    translations[section].setdefault(slug, {})[field] = {
        "text": text,
        "ko_sha256": sha256_text(ko_text),
        "model": model,
        "drafted_at": now.isoformat(),
        "review": None,
    }


def _api_key() -> str | None:
    from app.core.config import get_settings

    secret = get_settings().anthropic_api_key
    return secret.get_secret_value() if secret else None


def _names() -> dict[str, dict[str, str]]:
    """키마다 번역에 그대로 쓸 영어 표기: 작품은 영어 제목과 작가 영어 이름, 작가는 영어 이름."""
    artist_en = {a["slug"]: a.get("name_en") for a in load_processed("artists.jsonl")}
    names: dict[str, dict[str, str]] = {f"artists/{slug}/summary": {"name_en": en} for slug, en in artist_en.items()}
    works = load_processed("artworks.jsonl")
    # 본문의 《작품》은 앱에서 찾을 수 있게 카탈로그의 영어 제목(괄호 속 원제는 뺀다)을 쓰게 한다.
    titles: dict[str, dict[str, str]] = {}
    for work in works:
        english = re.sub(r"\s*\([^)]*\)$", "", work.get("title_en") or "")
        if english:
            titles.setdefault(work["title"], {})[work["artist_slug"]] = english
    for work in works:
        referenced = []
        for ref in dict.fromkeys(re.findall(r"《([^》]+)》", work.get("description") or "")):
            if by_artist := titles.get(ref):
                referenced.append(f"《{ref}》 → {by_artist.get(work['artist_slug']) or next(iter(by_artist.values()))}")
        names[f"artworks/{work['slug']}/description"] = {
            "title_en": work.get("title_en"),
            "artist_name_en": artist_en.get(work["artist_slug"]),
            "referenced_titles": "; ".join(referenced),
        }
    return names


def _call(model: str, api_key: str, system: str, user: str) -> str:
    """모델 호출은 여기 한 곳에 가둔다 (테스트가 바꾼다). temperature 는 보내지 않는다."""
    from langchain_anthropic import ChatAnthropic

    reply = ChatAnthropic(model=model, api_key=api_key, max_tokens=4096, timeout=120).invoke(
        [("system", system), ("human", user)]
    )
    content = reply.content
    if isinstance(content, str):
        return content
    return "".join(block.get("text", "") for block in content if isinstance(block, dict))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="영어 번역 초안 만들기 (승인은 따로)")
    parser.add_argument("--only", nargs="+", metavar="패턴", help='예: "artworks/the-kiss/*"')
    parser.add_argument("--limit", type=int, help="이번에 만들 최대 건수")
    parser.add_argument("--dry-run", action="store_true", help="대상 건수와 글자 수만 출력")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args(argv)

    translations = read_translations(TRANSLATIONS)
    ko = ko_texts()
    todo = pending(translations, ko, args.only)
    if args.limit:
        todo = todo[: args.limit]
    if args.dry_run:
        print(f"번역 대상 {len(todo)}건, 한국어 {sum(len(ko[k]) for k in todo):,}자 (호출·저장 없음)")
        return 0
    if not todo:
        print("새로 만들 번역이 없습니다.")
        return 0
    api_key = _api_key()
    if not api_key:
        print("[오류] ANTHROPIC_API_KEY 가 없습니다. 호출하지 않았습니다.")
        return 1

    names = _names()
    failed = 0
    for key in todo:
        try:
            text = draft_one(ko[key], names.get(key, {}), lambda system, user: _call(args.model, api_key, system, user))
        except ValueError as exc:
            failed += 1
            print(f"[건너뜀] {key}: {exc}")
            continue
        merge_draft(translations, key, text, ko[key], args.model, datetime.now().astimezone())
        save_translations(TRANSLATIONS, translations)  # 항목마다 저장해 중간에 멈춰도 이어서 할 수 있다
        print(f"초안 {key}")
    print(f"초안 {len(todo) - failed}건, 건너뜀 {failed}건 — 승인은 scripts.catalog_translations approve")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
