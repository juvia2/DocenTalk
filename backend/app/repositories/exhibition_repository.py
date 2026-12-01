"""Reads for exhibitions and their ordered artworks."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Artist, Artwork, Exhibition, ExhibitionArtwork


def list_open(db: Session, today: date) -> list[Exhibition]:
    stmt = (
        select(Exhibition)
        .where(Exhibition.start_date <= today, Exhibition.end_date >= today)
        .order_by(Exhibition.end_date, Exhibition.id)
    )
    return list(db.scalars(stmt))


def get_by_slug(db: Session, slug: str) -> Exhibition | None:
    return db.scalar(select(Exhibition).where(Exhibition.slug == slug))


def list_artworks(
    db: Session, exhibition_id: int
) -> list[tuple[Artwork, str, ExhibitionArtwork]]:
    stmt = (
        select(Artwork, Artist.name, ExhibitionArtwork)
        .join(ExhibitionArtwork, ExhibitionArtwork.artwork_id == Artwork.id)
        .join(Artist, Artist.id == Artwork.artist_id)
        .where(ExhibitionArtwork.exhibition_id == exhibition_id)
        .order_by(ExhibitionArtwork.sort_order, Artwork.id)
    )
    return [tuple(row) for row in db.execute(stmt)]
