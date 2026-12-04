"""전시 DB의 전시를 본 DB의 exhibition_records 로 옮긴다. 관람평·관람 기록이 slug 로 이어지는 자리."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.exhibitions import registry
from app.models.exhibition_community import ExhibitionRecord
from app.repositories import exhibition_repository
from app.schemas.exhibition import ExhibitionCard

log = logging.getLogger(__name__)


def ensure(db: Session, card: ExhibitionCard) -> None:
    """slug 로 upsert 한다. 제목·주최·장소·기간은 전시 DB가 기준이라 매번 갱신한다."""
    record = db.scalar(select(ExhibitionRecord).where(ExhibitionRecord.slug == card.slug))
    if record is None:
        record = ExhibitionRecord(slug=card.slug)
        db.add(record)
    record.title = card.title
    record.organizer = card.organizer
    record.venue_name = card.venue_name
    record.start_date = card.start_date
    record.end_date = card.end_date
    db.commit()


def sync_all() -> None:
    """서버 시작 때 등록된 전시마다 실행한다. 실패는 경고만 남기고 서버 시작을 막지 않는다."""
    for site in registry.sites().values():
        try:
            with registry.session_factory(site)() as site_db:
                exhibition = exhibition_repository.get_by_slug(site_db, site.slug)
                if exhibition is None:
                    continue
                card = ExhibitionCard.model_validate(exhibition)
            with SessionLocal() as db:
                ensure(db, card)
        except Exception as exc:  # noqa: BLE001 -- 전시 하나의 장애가 서버 시작을 막지 않게 한다.
            log.warning("전시 %s 기록 동기화 실패: %s", site.slug, type(exc).__name__)
