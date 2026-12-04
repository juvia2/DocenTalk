"""손님(익명) 계정: 회원 전용 경로는 거절하고, 같은 UID의 회원 토큰이 오면 회원이 된다 (DB 없이)."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

from app.core import auth
from app.core.auth import (
    get_optional_user,
    get_visitor,
    identity_from_claims,
    require_member,
)
from app.db.session import get_db
from app.main import app
from app.repositories import user_repository

GUEST = SimpleNamespace(id=1, is_guest=True, nickname="관람객 0001", email=None)
MEMBER = SimpleNamespace(id=2, is_guest=False, nickname="회원", email="m@example.com")
TOKEN = HTTPAuthorizationCredentials(scheme="Bearer", credentials="x")


def test_anonymous_claims_make_a_guest():
    assert identity_from_claims({"uid": "u", "firebase": {"sign_in_provider": "anonymous"}}) == (True, None, "")


def test_member_claims_still_require_email():
    with pytest.raises(ValueError):
        identity_from_claims({"uid": "u", "firebase": {"sign_in_provider": "google.com"}})


def test_member_claims_give_email_and_nickname():
    claims = {"uid": "u", "email": "a@b.com", "firebase": {"sign_in_provider": "google.com"}}
    assert identity_from_claims(claims) == (False, "a@b.com", "a")


def test_anonymous_claims_still_require_uid():
    with pytest.raises(ValueError):
        identity_from_claims({"uid": " ", "firebase": {"sign_in_provider": "anonymous"}})


def test_require_member_rejects_guest():
    with pytest.raises(HTTPException) as e:
        require_member(SimpleNamespace(is_guest=True))
    assert e.value.status_code == 403
    assert e.value.detail == "관람 기록을 이어서 저장하려면 계정을 연결해 주세요."


def test_require_member_passes_member():
    assert require_member(MEMBER) is MEMBER


def test_optional_user_treats_guest_as_anonymous(monkeypatch):
    monkeypatch.setattr(auth, "_resolve_user", lambda db, token: GUEST)
    assert get_optional_user(None, TOKEN) is None


def test_visitor_accepts_guest_and_member_but_needs_token(monkeypatch):
    monkeypatch.setattr(auth, "_resolve_user", lambda db, token: GUEST)
    assert get_visitor(None, TOKEN) is GUEST
    monkeypatch.setattr(auth, "_resolve_user", lambda db, token: MEMBER)
    assert get_visitor(None, TOKEN) is MEMBER
    with pytest.raises(HTTPException) as e:
        get_visitor(None, None)
    assert e.value.status_code == 401


@pytest.fixture
def client_as_guest(monkeypatch):
    monkeypatch.setattr(auth, "_resolve_user", lambda db, token: GUEST)
    app.dependency_overrides[get_db] = lambda: iter([None])
    yield TestClient(app, headers={"Authorization": "Bearer x"})
    app.dependency_overrides.clear()


def test_guest_token_is_rejected_by_member_routes(client_as_guest):
    assert client_as_guest.put("/api/artworks/1/like").status_code == 403
    assert client_as_guest.get("/api/me/collections").status_code == 403


class FakeDb:
    """Records what the repository writes; ``scalar`` returns a preset row."""

    def __init__(self, row=None):
        self.row, self.added, self.commits = row, [], 0

    def scalar(self, _query):
        return self.row

    def add(self, obj):
        self.added.append(obj)

    def commit(self):
        self.commits += 1

    def refresh(self, _obj):
        pass


def test_get_or_create_guest_makes_anonymous_row():
    db = FakeDb()
    user = user_repository.get_or_create_guest(db, firebase_uid="anon-1")
    assert db.added == [user] and db.commits == 1
    assert user.is_guest is True and user.email is None and user.firebase_uid == "anon-1"
    assert user.nickname.startswith("관람객 ") and len(user.nickname) == 8
    assert user.nickname[4:].isdigit()


def test_get_or_create_guest_returns_existing_row():
    existing = SimpleNamespace(firebase_uid="anon-1", is_guest=True)
    db = FakeDb(existing)
    assert user_repository.get_or_create_guest(db, firebase_uid="anon-1") is existing
    assert db.added == [] and db.commits == 0


def test_upgrade_guest_keeps_row_and_fills_member_fields():
    guest = SimpleNamespace(id=7, is_guest=True, email=None, nickname="관람객 0042")
    db = FakeDb()
    user = user_repository.upgrade_guest(db, guest, email="g@example.com", nickname="구글")
    assert user is guest and user.id == 7
    assert (user.is_guest, user.email, user.nickname) == (False, "g@example.com", "구글")
    assert db.commits == 1


def test_upgrade_guest_leaves_member_alone():
    member = SimpleNamespace(id=2, is_guest=False, email="m@example.com", nickname="회원")
    db = FakeDb()
    assert user_repository.upgrade_guest(db, member, email="x@example.com", nickname="x") is member
    assert member.email == "m@example.com" and db.commits == 0


def _firebase(monkeypatch, claims):
    monkeypatch.setattr(auth, "get_settings", lambda: SimpleNamespace(auth_mode="firebase"))
    monkeypatch.setattr(auth, "_get_firebase_app", lambda: None)
    monkeypatch.setattr(auth.firebase_auth, "verify_id_token", lambda token, app: claims)


def test_resolve_user_creates_guest_for_anonymous_token(monkeypatch):
    _firebase(monkeypatch, {"uid": "anon-1", "firebase": {"sign_in_provider": "anonymous"}})
    monkeypatch.setattr(user_repository, "get_or_create_guest", lambda db, *, firebase_uid: (GUEST, firebase_uid))
    assert auth._resolve_user(None, TOKEN) == (GUEST, "anon-1")


def test_resolve_user_upgrades_guest_on_member_token(monkeypatch):
    _firebase(monkeypatch, {"uid": "anon-1", "email": "g@example.com", "name": "구글", "firebase": {"sign_in_provider": "google.com"}})
    guest = SimpleNamespace(id=1, is_guest=True)
    monkeypatch.setattr(user_repository, "get_or_create_by_firebase_uid", lambda db, **kw: guest)
    calls = []
    monkeypatch.setattr(user_repository, "upgrade_guest", lambda db, user, **kw: calls.append(kw) or MEMBER)
    assert auth._resolve_user(None, TOKEN) is MEMBER
    assert calls == [{"email": "g@example.com", "nickname": "구글"}]


def test_resolve_user_rejects_bad_member_claims(monkeypatch):
    _firebase(monkeypatch, {"uid": "u", "firebase": {"sign_in_provider": "password"}})
    with pytest.raises(HTTPException) as e:
        auth._resolve_user(None, TOKEN)
    assert e.value.status_code == 401


def test_linked_token_with_anonymous_provider_and_email_is_member():
    claims = {"uid": "u", "email": "g@example.com", "firebase": {"sign_in_provider": "anonymous"}}
    assert identity_from_claims(claims) == (False, "g@example.com", "g")


def test_anonymous_provider_with_blank_email_is_guest():
    claims = {"uid": "u", "email": " ", "firebase": {"sign_in_provider": "anonymous"}}
    assert identity_from_claims(claims) == (True, None, "")


def _mcp_request():
    from starlette.requests import Request

    return Request({"type": "http", "headers": [(b"authorization", b"Bearer x")]})


def test_mcp_rejects_guest(monkeypatch):
    from contextlib import nullcontext

    from app.mcp import collection_server

    monkeypatch.setattr(collection_server, "SessionLocal", lambda: nullcontext(None))
    monkeypatch.setattr(collection_server, "_resolve_user", lambda db, token: GUEST)
    with pytest.raises(HTTPException) as e:
        collection_server.authenticate(_mcp_request())
    assert e.value.status_code == 403
    monkeypatch.setattr(collection_server, "_resolve_user", lambda db, token: MEMBER)
    assert collection_server.authenticate(_mcp_request()) == MEMBER.id
