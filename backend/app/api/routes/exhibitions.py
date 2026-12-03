"""메인의 "진행 중인 전시" 코너. 전시 화면의 경로는 exhibition_sites 에 있다."""

from fastapi import APIRouter

from app.db.session import DbSession
from app.schemas.exhibition import ExhibitionCard
from app.services import exhibition_service

router = APIRouter(tags=["exhibitions"])


@router.get("/exhibitions")
def list_exhibitions(db: DbSession) -> list[ExhibitionCard]:
    """오늘(한국 시간) 진행 중인 전시와 홍보용 작품. 등록된 전시가 없으면 빈 목록."""
    return exhibition_service.list_open(db)
