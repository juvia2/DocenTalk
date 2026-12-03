"""본 DB의 전시 기록·관람평·관람 기록·손님 옮기기. 전시 DB가 지워져도(전시 종료) 그대로 응답한다."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response

from app.api.routes.exhibition_sites import _secret
from app.core.auth import CurrentUser, Visitor
from app.core.exceptions import NotFoundError
from app.db.session import DbSession
from app.schemas.exhibition_review import (
    ExhibitionRecordOut,
    MyReview,
    ReviewFeed,
    ReviewOut,
    ReviewWrite,
    TransferClaim,
    TransferCode,
    VisitOut,
)
from app.services import exhibition_review_service as svc

router = APIRouter(tags=["exhibitions"])

Slug = Annotated[str, Path(max_length=120)]
NO_SECRET = "지금은 기록을 옮길 수 없어요. 잠시 후 다시 시도해 주세요."


def _transfer_secret() -> str:
    secret = _secret()
    if not secret:
        raise HTTPException(503, NO_SECRET)
    return secret


@router.get("/exhibitions/{slug}")
def get_record(slug: Slug, db: DbSession) -> ExhibitionRecordOut:
    """한 번이라도 열린 전시의 기본 정보와 관람평 수. 끝난 전시도 남는다."""
    record = svc.get_record(db, slug)
    if record is None:
        raise NotFoundError("전시 기록이 없습니다.")
    return record


@router.get("/exhibitions/{slug}/reviews")
def list_reviews(
    slug: Slug,
    db: DbSession,
    response: Response,
    limit: Annotated[int, Query(ge=1, le=30)] = 12,
    before_id: Annotated[int | None, Query(gt=0)] = None,
) -> ReviewFeed:
    response.headers["Cache-Control"] = "no-store"
    return svc.feed(db, slug, limit=limit, before_id=before_id)


@router.get("/exhibitions/{slug}/reviews/me")
def my_review(slug: Slug, user: Visitor, db: DbSession, response: Response) -> MyReview:
    """내 관람평과 쓸 수 있는지. 막혔으면 reason에 guest·not_visited·expired."""
    response.headers["Cache-Control"] = "private, no-store"
    status = svc.review_status(
        is_guest=user.is_guest, visits=svc.visit_dates(db, user.id, slug), today=svc.today()
    )
    review = None if user.is_guest else svc.get_review(db, user, slug)
    return MyReview(review=review, can_write=status == "ok", reason=None if status == "ok" else status)


@router.put("/exhibitions/{slug}/reviews/me")
def save_review(slug: Slug, body: ReviewWrite, user: CurrentUser, db: DbSession, response: Response) -> ReviewOut:
    response.headers["Cache-Control"] = "private, no-store"
    status = svc.review_status(is_guest=False, visits=svc.visit_dates(db, user.id, slug), today=svc.today())
    if status != "ok":
        raise HTTPException(403, svc.REFUSALS[status])
    return svc.save_review(db, user, slug, body.content)


@router.delete("/exhibitions/{slug}/reviews/me", status_code=204)
def delete_review(slug: Slug, user: CurrentUser, db: DbSession) -> None:
    """기한이 지나도 지울 수는 있다. 없으면 그대로 204."""
    svc.delete_review(db, user.id, slug)


@router.get("/me/exhibition-visits")
def my_visits(user: CurrentUser, db: DbSession, response: Response) -> list[VisitOut]:
    response.headers["Cache-Control"] = "private, no-store"
    return svc.my_visits(db, user.id)


@router.post("/me/guest-transfer")
def issue_transfer(user: Visitor, response: Response) -> TransferCode:
    """이미 있는 계정으로 로그인하기 전에 손님이 받아 두는 10분짜리 코드."""
    response.headers["Cache-Control"] = "private, no-store"
    secret = _transfer_secret()
    if not user.is_guest:
        raise HTTPException(400, "손님 상태에서만 기록 옮기기 코드를 받을 수 있어요.")
    return TransferCode(code=svc.issue_transfer_code(user.id, secret, datetime.now(UTC)))


@router.post("/me/guest-transfer/claim", status_code=204)
def claim_transfer(body: TransferClaim, user: CurrentUser, db: DbSession) -> None:
    """손님의 관람 기록을 지금 계정으로 옮기고 손님을 지운다.

    잘못되거나 만료된 코드·자기 자신의 코드는 400, 이미 옮겼거나 계정을 연결한 손님은 410.
    """
    guest_id = svc.verify_transfer_code(body.code, _transfer_secret(), datetime.now(UTC))
    if guest_id is None:
        raise HTTPException(400, "기록 옮기기 코드가 올바르지 않거나 만료됐어요.")
    if guest_id == user.id:
        raise HTTPException(400, "같은 계정으로는 기록을 옮길 수 없어요.")
    if not svc.claim_guest(db, member_id=user.id, guest_id=guest_id):
        raise HTTPException(410, "이미 옮겼거나 더는 옮길 수 없는 기록이에요.")
