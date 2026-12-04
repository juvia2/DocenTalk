"""관람 기록·관람평·손님 기록 옮기기. 모두 본 DB에 있어 전시 DB가 지워져도 남는다."""

import hashlib
import hmac
from datetime import date, datetime, timedelta
from typing import Literal

from sqlalchemy import and_, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.timeutil import local_date, utcnow
from app.models import User
from app.models.exhibition_community import (
    ExhibitionRecord,
    ExhibitionReview,
    ExhibitionVisit,
)
from app.schemas.exhibition_review import (
    ExhibitionRecordOut,
    ReviewFeed,
    ReviewOut,
    VisitOut,
)
from app.services.exhibition_service import review_counts

WRITE_WINDOW_DAYS = 30
TRANSFER_LIFETIME = timedelta(minutes=10)
TRANSFER_PURPOSE = "guest-transfer:"
Status = Literal["ok", "guest", "not_visited", "expired"]
REFUSALS = {
    "not_visited": "전시장에서 위치를 확인한 분만 남길 수 있어요",
    "expired": "관람 후 30일이 지나 남길 수 없어요",
}


def today() -> date:
    return local_date(utcnow())


def review_status(*, is_guest: bool, visits: list[date], today: date) -> Status:
    """가장 최근 관람일로부터 30일째(관람일 포함 다음 30일)까지 쓸 수 있다."""
    if is_guest:
        return "guest"
    if not visits:
        return "not_visited"
    if today > max(visits) + timedelta(days=WRITE_WINDOW_DAYS):
        return "expired"
    return "ok"


# --- 손님 옮기기 코드: "{guest_user_id}.{만료 epoch}.{HMAC}" -------------------------------------


def _transfer_sign(guest_user_id: int, expires: int, secret: str) -> str:
    # 통행증과 같은 비밀값을 쓰므로 목적 문자열을 붙여 서명이 서로 통하지 않게 한다.
    key = (TRANSFER_PURPOSE + secret).encode()
    return hmac.new(key, f"{guest_user_id}.{expires}".encode(), hashlib.sha256).hexdigest()


def issue_transfer_code(guest_user_id: int, secret: str, now: datetime) -> str:
    expires = int((now + TRANSFER_LIFETIME).timestamp())
    return f"{guest_user_id}.{expires}.{_transfer_sign(guest_user_id, expires, secret)}"


def verify_transfer_code(code: str, secret: str, now: datetime) -> int | None:
    """서명과 만료가 맞으면 손님 사용자 id, 아니면 None."""
    parts = code.split(".")
    # 길이 제한: 아주 긴 숫자는 int() 가 ValueError 를 내 500 이 된다.
    if len(parts) != 3 or not all(len(p) <= 20 and p.isascii() and p.isdigit() for p in parts[:2]):
        return None
    guest_user_id, expires = int(parts[0]), int(parts[1])
    if not hmac.compare_digest(parts[2].encode(), _transfer_sign(guest_user_id, expires, secret).encode()):
        return None
    return guest_user_id if now.timestamp() < expires else None


def claim_guest(db: Session, *, member_id: int, guest_id: int) -> bool:
    """손님의 관람 기록을 회원에게 복사(같은 날 중복 제외)하고 손님을 지운다. 한 번에 커밋한다.

    손님이 없거나(이미 옮김) 손님이 아니면(계정 연결됨) False. 행 잠금으로 같은 코드의 동시 사용을 막는다.
    """
    guest = db.scalar(select(User).where(User.id == guest_id).with_for_update())
    if guest is None or not guest.is_guest:
        return False
    visit = (ExhibitionVisit.exhibition_slug, ExhibitionVisit.visited_on)
    have = set(db.execute(select(*visit).where(ExhibitionVisit.user_id == member_id)).tuples())
    for slug, day in db.execute(select(*visit).where(ExhibitionVisit.user_id == guest_id)).tuples():
        if (slug, day) not in have:
            db.add(ExhibitionVisit(user_id=member_id, exhibition_slug=slug, visited_on=day))
    # FK CASCADE에 기대지 않고 직접 지운다(손님은 관람 기록 말고는 남길 수 없다).
    db.execute(delete(ExhibitionVisit).where(ExhibitionVisit.user_id == guest_id))
    db.delete(guest)
    db.commit()
    return True


# --- 관람 기록 ---------------------------------------------------------------------------------


def record_visit(db: Session, user_id: int, slug: str, day: date) -> None:
    """(사용자, 전시, 날짜)만 남긴다. 같은 날 두 번째는 UNIQUE에 걸려 무시한다."""
    db.add(ExhibitionVisit(user_id=user_id, exhibition_slug=slug, visited_on=day))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()


def visit_dates(db: Session, user_id: int, slug: str) -> list[date]:
    return list(db.scalars(
        select(ExhibitionVisit.visited_on).where(
            ExhibitionVisit.user_id == user_id, ExhibitionVisit.exhibition_slug == slug
        )
    ))


def my_visits(db: Session, user_id: int) -> list[VisitOut]:
    """전시별 한 줄(가장 최근 관람일), 최근 관람순."""
    latest = (
        select(ExhibitionVisit.exhibition_slug.label("slug"), func.max(ExhibitionVisit.visited_on).label("visited_on"))
        .where(ExhibitionVisit.user_id == user_id)
        .group_by(ExhibitionVisit.exhibition_slug)
        .subquery()
    )
    rows = db.execute(
        select(latest.c.slug, ExhibitionRecord.title, ExhibitionRecord.venue_name, latest.c.visited_on,
               ExhibitionReview.id.is_not(None))
        .join(ExhibitionRecord, ExhibitionRecord.slug == latest.c.slug)
        .outerjoin(ExhibitionReview, and_(
            ExhibitionReview.exhibition_slug == latest.c.slug, ExhibitionReview.user_id == user_id
        ))
        .order_by(latest.c.visited_on.desc(), latest.c.slug)
    )
    return [
        VisitOut(slug=slug, title=title, venue_name=venue, visited_on=day, has_review=bool(has))
        for slug, title, venue, day, has in rows
    ]


# --- 전시 기록·관람평 ---------------------------------------------------------------------------


def get_record(db: Session, slug: str) -> ExhibitionRecordOut | None:
    record = db.scalar(select(ExhibitionRecord).where(ExhibitionRecord.slug == slug))
    if record is None:
        return None
    return ExhibitionRecordOut(
        slug=record.slug, title=record.title, organizer=record.organizer, venue_name=record.venue_name,
        start_date=record.start_date, end_date=record.end_date,
        review_count=review_counts(db, [slug]).get(slug, 0),
    )


def _out(review: ExhibitionReview, author: User) -> ReviewOut:
    return ReviewOut(
        id=review.id, author_nickname=author.nickname, author_public_id=author.public_id,
        content=review.content, created_at=review.created_at, edited=review.updated_at > review.created_at,
    )


def feed(db: Session, slug: str, *, limit: int, before_id: int | None) -> ReviewFeed:
    """최신순. diary/feed와 같은 커서: limit+1개를 읽어 다음 쪽이 있는지 본다."""
    query = (
        select(ExhibitionReview, User)
        .join(User, User.id == ExhibitionReview.user_id)
        .where(ExhibitionReview.exhibition_slug == slug)
    )
    if before_id is not None:
        query = query.where(ExhibitionReview.id < before_id)
    rows = db.execute(query.order_by(ExhibitionReview.id.desc()).limit(limit + 1)).tuples().all()
    return ReviewFeed(
        items=[_out(r, u) for r, u in rows[:limit]],
        next_cursor=rows[limit - 1][0].id if len(rows) > limit else None,
    )


def _find(db: Session, user_id: int, slug: str) -> ExhibitionReview | None:
    return db.scalar(select(ExhibitionReview).where(
        ExhibitionReview.user_id == user_id, ExhibitionReview.exhibition_slug == slug
    ))


def get_review(db: Session, user: User, slug: str) -> ReviewOut | None:
    review = _find(db, user.id, slug)
    return _out(review, user) if review else None


def save_review(db: Session, user: User, slug: str, content: str) -> ReviewOut:
    """한 사람 한 편: 있으면 고치고 없으면 만든다. 자격 확인은 호출하는 쪽에서 한다."""
    now = utcnow()
    review = _find(db, user.id, slug)
    if review is None:
        review = ExhibitionReview(user_id=user.id, exhibition_slug=slug, created_at=now)
        db.add(review)
    review.content = content
    review.updated_at = now
    db.commit()
    return _out(review, user)


def delete_review(db: Session, user_id: int, slug: str) -> None:
    db.execute(delete(ExhibitionReview).where(
        ExhibitionReview.user_id == user_id, ExhibitionReview.exhibition_slug == slug
    ))
    db.commit()
