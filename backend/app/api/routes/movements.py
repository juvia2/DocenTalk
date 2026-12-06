"""사조 목록."""

from fastapi import APIRouter

from app.db.session import DbSession
from app.i18n import LangParam
from app.schemas.catalog import Movement
from app.services import catalog_service

router = APIRouter(tags=["catalog"])


@router.get("/movements")
def list_movements(db: DbSession, lang: LangParam) -> list[Movement]:
    """사조 목록. `lang=en`이면 승인된 영어 설명(없으면 한국어)."""
    return catalog_service.list_movements(db, lang)
