"""언어 값, 메시지 표, 서버 오류 문구의 영어 변환."""

import ast
import re
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.exceptions import NotFoundError, register_exception_handlers
from app.i18n import EN_MESSAGES, MESSAGES, msg, parse_lang, translate

HANGUL = re.compile("[가-힣]")
APP = Path(__file__).resolve().parents[1] / "app"


@pytest.mark.parametrize(
    ("raw", "lang"),
    [(None, "ko"), ("", "ko"), ("ko", "ko"), ("en", "en"), ("EN", "en"), ("en-US", "en"), ("fr", "ko")],
)
def test_parse_lang(raw, lang):
    assert parse_lang(raw) == lang


def _client() -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/not-found")
    def not_found():
        raise NotFoundError("작품을 찾을 수 없습니다.")

    @app.get("/http")
    def http():
        raise HTTPException(503, "AI 연결 설정이 필요해요.")

    @app.get("/unknown")
    def unknown():
        raise HTTPException(400, "표에 없는 한국어 문구")

    return TestClient(app)


def test_handler_translates_known_detail_only_for_en():
    c = _client()
    korean = "작품을 찾을 수 없습니다."
    assert c.get("/not-found?lang=en").json()["detail"] == EN_MESSAGES[korean]
    assert c.get("/not-found").json()["detail"] == korean
    assert c.get("/not-found?lang=ko").json()["detail"] == korean
    assert c.get("/http?lang=en").json()["detail"] == EN_MESSAGES["AI 연결 설정이 필요해요."]


def test_unknown_detail_stays_as_is_and_keeps_status():
    r = _client().get("/unknown?lang=en")
    assert (r.status_code, r.json()["detail"]) == (400, "표에 없는 한국어 문구")


def test_translate_is_identity_for_ko():
    assert translate("작품을 찾을 수 없습니다.", "ko") == "작품을 찾을 수 없습니다."


def test_msg_falls_back_to_korean_when_english_missing(monkeypatch):
    monkeypatch.setitem(MESSAGES, "only-ko", {"ko": "한국어만"})
    assert msg("only-ko", "en") == "한국어만"


def test_msg_formats_values(monkeypatch):
    monkeypatch.setitem(MESSAGES, "hello", {"ko": "{name}님", "en": "Hi {name}"})
    assert msg("hello", "en", name="A") == "Hi A"
    assert msg("hello", "ko", name="A") == "A님"


def _korean_literal(node: ast.expr | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str) and HANGUL.search(node.value):
        return node.value
    return None


def _error_literals() -> set[str]:
    """HTTPException(_, "한글") 의 두 번째 인자(또는 detail=)와 NotFoundError("한글") 의 첫 인자."""
    found: set[str] = set()
    for path in APP.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            if name == "HTTPException":
                candidates = node.args[1:2] + [k.value for k in node.keywords if k.arg == "detail"]
            elif name == "NotFoundError":
                candidates = node.args[:1]
            else:
                continue
            found.update(text for c in candidates if (text := _korean_literal(c)))
    return found


def test_every_korean_error_literal_has_english():
    missing = sorted(_error_literals() - set(EN_MESSAGES))
    assert missing == []


def test_named_error_constants_have_english():
    """리터럴이 아니라 상수·사전으로 정의된 오류 문구는 ast 검사가 못 잡으므로 직접 확인한다."""
    from app.api.routes.exhibition_reviews import NO_SECRET
    from app.api.routes.exhibition_sites import ON_SITE_ONLY
    from app.services.diary_service import DUPLICATE_ARTWORK
    from app.services.exhibition_review_service import REFUSALS

    named = [NO_SECRET, ON_SITE_ONLY, DUPLICATE_ARTWORK, *REFUSALS.values()]
    assert [t for t in named if t not in EN_MESSAGES] == []


def test_english_messages_have_no_hangul():
    assert [v for v in EN_MESSAGES.values() if HANGUL.search(v)] == []


def test_collection_limit_messages_have_english():
    from app.core.collection_limits import (
        MAX_COLLECTION_ARTWORKS,
        MAX_SAVED_COLLECTIONS,
    )

    saved = f"컬렉션은 {MAX_SAVED_COLLECTIONS}개까지 만들 수 있어요."
    works = f"컬렉션에는 작품을 {MAX_COLLECTION_ARTWORKS}점까지 담을 수 있어요."
    # 화면(artlog_api.dart)이 이 앞부분으로 한도 안내를 알아본다.
    assert translate(saved, "en").startswith("Collections are limited ")
    assert translate(works, "en").startswith("A collection can hold ")
    assert translate(saved, "ko") == saved
