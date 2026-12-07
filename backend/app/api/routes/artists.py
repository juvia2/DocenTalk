"""작가 목록·상세."""

from fastapi import APIRouter

from app.db.session import DbSession
from app.i18n import LangParam
from app.schemas.catalog import ArtistCard, ArtistDetail
from app.services import catalog_service

router = APIRouter(tags=["catalog"])


@router.get("/artists")
def list_artists(db: DbSession, lang: LangParam, movement_id: int | None = None) -> list[ArtistCard]:
    """작가 목록. `movement_id`로 사조별 필터. `lang=en`이면 승인된 영어 요약과 국적 표기."""
    return catalog_service.list_artists(db, movement_id=movement_id, lang=lang)


@router.get("/artists/{artist_id}")
def get_artist(artist_id: int, db: DbSession, lang: LangParam) -> ArtistDetail:
    """작가 상세. 없으면 404."""
    return catalog_service.get_artist(db, artist_id, lang)
