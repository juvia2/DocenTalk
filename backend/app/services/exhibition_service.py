"""Exhibitions are visible only during their period (app time zone)."""

from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.timeutil import local_date, utcnow
from app.repositories import exhibition_repository
from app.schemas.exhibition import (
    ExhibitionArtworkCard,
    ExhibitionCard,
    ExhibitionDetail,
)
from app.services.catalog_service import to_artwork_card


def is_open(start: date, end: date, today: date) -> bool:
    return start <= today <= end


def is_on_view(show_from: date | None, show_until: date | None, today: date) -> bool:
    return (show_from is None or show_from <= today) and (
        show_until is None or today <= show_until
    )


def list_open(db: Session) -> list[ExhibitionCard]:
    today = local_date(utcnow())
    return [
        ExhibitionCard.model_validate(e)
        for e in exhibition_repository.list_open(db, today)
    ]


def get_open(db: Session, slug: str) -> ExhibitionDetail:
    today = local_date(utcnow())
    exhibition = exhibition_repository.get_by_slug(db, slug)
    # 기간 밖 전시는 없는 것과 같게 응답한다 (기간 한정 공개)
    if exhibition is None or not is_open(exhibition.start_date, exhibition.end_date, today):
        raise NotFoundError("진행 중인 전시가 아닙니다.")
    artworks = [
        to_artwork_card(
            artwork,
            artist_name,
            ExhibitionArtworkCard,
            on_view=is_on_view(link.show_from, link.show_until, today),
            show_from=link.show_from,
            show_until=link.show_until,
        )
        for artwork, artist_name, link in exhibition_repository.list_artworks(db, exhibition.id)
    ]
    card = ExhibitionCard.model_validate(exhibition)
    return ExhibitionDetail(**card.model_dump(), artworks=artworks)
