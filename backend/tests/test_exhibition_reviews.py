"""관람평 자격(30일·관람 기록·회원)과 손님 옮기기 코드. DB 없이 순수 함수와 경로 권한만 본다."""

from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.routes import exhibition_reviews
from app.core import auth
from app.db.session import get_db
from app.main import app
from app.schemas.exhibition_review import ReviewOut
from app.services import exhibition_review_service as svc
from app.services.exhibition_review_service import (
    issue_transfer_code,
    review_status,
    verify_transfer_code,
)

D = date(2026, 12, 4)
NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
MEMBER = SimpleNamespace(id=1, is_guest=False, nickname="회원", public_id="pub1")
GUEST = SimpleNamespace(id=2, is_guest=True, nickname="관람객 1234", public_id="pub2")
TOKEN = {"Authorization": "Bearer t"}


def test_review_window_counts_from_latest_visit():
    assert review_status(is_guest=False, visits=[D], today=D + timedelta(days=30)) == "ok"
    assert review_status(is_guest=False, visits=[D], today=D + timedelta(days=31)) == "expired"
    assert review_status(is_guest=False, visits=[D - timedelta(days=60), D], today=D + timedelta(days=10)) == "ok"


def test_review_needs_visit_and_member():
    assert review_status(is_guest=False, visits=[], today=D) == "not_visited"
    assert review_status(is_guest=True, visits=[D], today=D) == "guest"


def test_transfer_code_rejects_expired_forged_and_reused():
    code = issue_transfer_code(7, "secret", NOW)
    assert verify_transfer_code(code, "secret", NOW) == 7
    assert verify_transfer_code(code, "secret", NOW + timedelta(minutes=9)) == 7
    assert verify_transfer_code(code, "secret", NOW + timedelta(minutes=10)) is None  # 만료
    assert verify_transfer_code(code, "other", NOW) is None  # 다른 키
    assert verify_transfer_code("9" * 5000 + ".1.x", "secret", NOW) is None  # 긴 숫자도 500 없이 거절
    guest_id, expires, sig = code.split(".")
    assert verify_transfer_code(f"8.{expires}.{sig}", "secret", NOW) is None  # 대상 바꿔치기
    assert verify_transfer_code(f"{guest_id}.{int(expires) + 600}.{sig}", "secret", NOW) is None  # 만료 늘리기
    for bad in ("", "garbage", "7.abc.def", "-7.1.x", f"{code}.x", "７." + expires + "." + sig):
        assert verify_transfer_code(bad, "secret", NOW) is None


def test_transfer_code_is_not_an_exhibition_pass():
    # 같은 비밀값을 쓰지만 목적 문자열이 달라 통행증 서명과 겹치지 않는다.
    from app.exhibitions import gate

    code = issue_transfer_code(7, "secret", NOW)
    assert not gate.is_valid(code, "7", "secret", NOW)
    token, _ = gate.issue("7", "secret", NOW)
    assert verify_transfer_code(token, "secret", NOW) is None


@pytest.fixture
def as_user(monkeypatch):
    """실제 CurrentUser/Visitor 판정을 거치되, 토큰 검증만 고정된 사용자로 바꾼다."""

    def use(user):
        monkeypatch.setattr(auth, "_resolve_user", lambda db, token: user)
        app.dependency_overrides[get_db] = lambda: None
        return TestClient(app)

    yield use
    app.dependency_overrides.clear()


def review(content="좋았어요") -> ReviewOut:
    return ReviewOut(id=1, author_nickname="회원", author_public_id="pub1", content=content,
                     created_at=NOW, edited=False)


@pytest.fixture
def client_as_member(as_user, monkeypatch):
    monkeypatch.setattr(svc, "visit_dates", lambda db, user_id, slug: [svc.today()])
    saved = []
    monkeypatch.setattr(svc, "save_review", lambda db, user, slug, content: saved.append(content) or review(content))
    c = as_user(MEMBER)
    c.saved = saved
    return c


@pytest.fixture
def client_as_member_no_visit(client_as_member, monkeypatch):
    monkeypatch.setattr(svc, "visit_dates", lambda db, user_id, slug: [])
    return client_as_member


def test_put_review_rejected_without_visit(client_as_member_no_visit):
    r = client_as_member_no_visit.put("/api/exhibitions/s/reviews/me", json={"content": "좋았어요"}, headers=TOKEN)
    assert r.status_code == 403 and r.json()["detail"] == "전시장에서 위치를 확인한 분만 남길 수 있어요"
    assert client_as_member_no_visit.saved == []


def test_put_review_rejected_after_window(client_as_member, monkeypatch):
    monkeypatch.setattr(svc, "visit_dates", lambda db, user_id, slug: [svc.today() - timedelta(days=31)])
    r = client_as_member.put("/api/exhibitions/s/reviews/me", json={"content": "좋았어요"}, headers=TOKEN)
    assert r.status_code == 403 and r.json()["detail"] == "관람 후 30일이 지나 남길 수 없어요"
    assert client_as_member.saved == []


def test_put_review_saves_trimmed_content(client_as_member):
    r = client_as_member.put("/api/exhibitions/s/reviews/me", json={"content": "  좋았어요 "}, headers=TOKEN)
    assert r.status_code == 200 and r.json()["content"] == "좋았어요"
    assert client_as_member.saved == ["좋았어요"]


def test_review_content_blank_or_too_long_is_422(client_as_member):
    for content in ("", "   ", "가" * 1001):
        r = client_as_member.put("/api/exhibitions/s/reviews/me", json={"content": content}, headers=TOKEN)
        assert r.status_code == 422
    assert client_as_member.saved == []


def test_guest_cannot_write_or_delete_review(as_user, monkeypatch):
    monkeypatch.setattr(svc, "visit_dates", lambda db, user_id, slug: [svc.today()])
    c = as_user(GUEST)
    r = c.put("/api/exhibitions/s/reviews/me", json={"content": "좋았어요"}, headers=TOKEN)
    assert r.status_code == 403 and r.json()["detail"] == "관람 기록을 이어서 저장하려면 계정을 연결해 주세요."
    assert c.delete("/api/exhibitions/s/reviews/me", headers=TOKEN).status_code == 403


def test_my_review_tells_guest_why(as_user, monkeypatch):
    monkeypatch.setattr(svc, "visit_dates", lambda db, user_id, slug: [svc.today()])
    monkeypatch.setattr(svc, "get_review", lambda db, user, slug: None)
    body = as_user(GUEST).get("/api/exhibitions/s/reviews/me", headers=TOKEN).json()
    assert body == {"review": None, "can_write": False, "reason": "guest"}


def test_my_review_needs_token(as_user):
    assert as_user(MEMBER).get("/api/exhibitions/s/reviews/me").status_code == 401


def test_visits_and_claim_are_members_only(as_user):
    c = as_user(GUEST)
    assert c.get("/api/me/exhibition-visits", headers=TOKEN).status_code == 403
    assert c.post("/api/me/guest-transfer/claim", json={"code": "x"}, headers=TOKEN).status_code == 403


@pytest.fixture
def transfer(monkeypatch):
    monkeypatch.setattr(exhibition_reviews, "_secret", lambda: "secret")
    claims = []

    def claim(db, *, member_id, guest_id):
        claims.append((member_id, guest_id))
        return guest_id == GUEST.id and len(claims) == 1  # 두 번째 사용 때는 손님이 이미 지워졌다

    monkeypatch.setattr(svc, "claim_guest", claim)
    return claims


def test_guest_transfer_issues_code_for_guest_only(as_user, transfer):
    r = as_user(GUEST).post("/api/me/guest-transfer", headers=TOKEN)
    assert r.status_code == 200 and verify_transfer_code(r.json()["code"], "secret", datetime.now(UTC)) == GUEST.id
    assert as_user(MEMBER).post("/api/me/guest-transfer", headers=TOKEN).status_code == 400


def test_claim_moves_once_then_410(as_user, transfer):
    code = issue_transfer_code(GUEST.id, "secret", datetime.now(UTC))
    c = as_user(MEMBER)
    assert c.post("/api/me/guest-transfer/claim", json={"code": code}, headers=TOKEN).status_code == 204
    assert c.post("/api/me/guest-transfer/claim", json={"code": code}, headers=TOKEN).status_code == 410
    assert transfer == [(MEMBER.id, GUEST.id), (MEMBER.id, GUEST.id)]


def test_claim_rejects_bad_code_and_own_code(as_user, transfer):
    c = as_user(MEMBER)
    expired = issue_transfer_code(GUEST.id, "secret", datetime.now(UTC) - timedelta(minutes=11))
    for code in ("garbage", expired, issue_transfer_code(GUEST.id, "other", datetime.now(UTC))):
        assert c.post("/api/me/guest-transfer/claim", json={"code": code}, headers=TOKEN).status_code == 400
    own = issue_transfer_code(MEMBER.id, "secret", datetime.now(UTC))
    assert c.post("/api/me/guest-transfer/claim", json={"code": own}, headers=TOKEN).status_code == 400
    assert transfer == []


def test_transfer_without_secret_is_503(as_user, transfer, monkeypatch):
    monkeypatch.setattr(exhibition_reviews, "_secret", lambda: None)
    assert as_user(GUEST).post("/api/me/guest-transfer", headers=TOKEN).status_code == 503
    assert as_user(MEMBER).post("/api/me/guest-transfer/claim", json={"code": "x"}, headers=TOKEN).status_code == 503
    assert transfer == []


def test_record_404_and_reviews_feed_without_exhibition_db(as_user, monkeypatch):
    # 전시 DB가 없어도(등록 안 됨) 본 DB만으로 응답한다.
    monkeypatch.setattr(svc, "get_record", lambda db, slug: None)
    seen = {}

    def feed(db, slug, *, limit, before_id):
        seen.update(slug=slug, limit=limit, before_id=before_id)
        return svc.ReviewFeed(items=[review()], next_cursor=None)

    monkeypatch.setattr(svc, "feed", feed)
    c = as_user(MEMBER)
    assert c.get("/api/exhibitions/gone").status_code == 404
    r = c.get("/api/exhibitions/gone/reviews?limit=5&before_id=9")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert r.json()["items"][0]["content"] == "좋았어요"
    assert seen == {"slug": "gone", "limit": 5, "before_id": 9}
    assert c.get("/api/exhibitions/gone/reviews?limit=31").status_code == 422


def test_guest_cutoff_is_90_days_back():
    from scripts.cleanup_guests import guest_cutoff

    assert guest_cutoff(date(2026, 12, 4)) == date(2026, 9, 5)
    assert guest_cutoff(date(2026, 12, 4), days=30) == date(2026, 11, 4)
