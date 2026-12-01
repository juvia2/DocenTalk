"""전시 목록·상세. 전시 기간에만 응답한다."""

from fastapi import APIRouter

from app.db.session import DbSession
from app.schemas.exhibition import ExhibitionCard, ExhibitionDetail
from app.services import exhibition_service

router = APIRouter(tags=["exhibitions"])


@router.get("/exhibitions")
def list_exhibitions(db: DbSession) -> list[ExhibitionCard]:
    """오늘(한국 시간) 진행 중인 전시."""
    return exhibition_service.list_open(db)


@router.get("/exhibitions/{slug}")
def get_exhibition(slug: str, db: DbSession) -> ExhibitionDetail:
    """전시 정보와 관람 순서의 작품. 기간 밖이거나 없으면 404."""
    return exhibition_service.get_open(db, slug)
