"""Exhibitions live in per-exhibition databases and are visible only during their period.

전시장 밖에서는 홍보용 작품의 기본 정보만 보인다. 전체는 위치 확인을 통과한 사람에게만 연다
(판정은 app.exhibitions.gate, 경로는 app.api.routes.exhibition_sites).
"""

import logging
from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.timeutil import local_date, utcnow
from app.exhibitions import registry
from app.exhibitions.registry import Site
from app.models.exhibition_community import ExhibitionReview
from app.repositories import exhibition_repository
from app.schemas.exhibition import ExhibitionArtworkCard, ExhibitionCard, SiteArtwork
from app.services.catalog_service import to_artwork_card

log = logging.getLogger(__name__)


def is_open(start: date, end: date, today: date) -> bool:
    return start <= today <= end


def is_on_view(show_from: date | None, show_until: date | None, today: date) -> bool:
    return (show_from is None or show_from <= today) and (
        show_until is None or today <= show_until
    )


def require_open(start: date, end: date, today: date) -> None:
    # 기간 밖 전시는 없는 것과 같게 응답한다 (기간 한정 공개). 통행증이 살아 있어도 마찬가지다.
    if not is_open(start, end, today):
        raise NotFoundError("진행 중인 전시가 아닙니다.")


@dataclass(frozen=True)
class View:
    """전시 한 건과 관람 순서의 작품 전체. 무엇을 내보낼지는 경로에서 잠금 상태로 정한다."""

    site: Site
    card: ExhibitionCard
    venue_lat: float | None
    venue_lng: float | None
    venue_radius_m: int
    artworks: list[SiteArtwork]
    poster: str | None = None


def visible[A: ExhibitionArtworkCard | SiteArtwork](artworks: list[A], unlocked: bool) -> list[A]:
    return artworks if unlocked else [a for a in artworks if a.is_promo]


def site_image_url(slug: str, image_url: str | None) -> str | None:
    """전시 이미지는 잠금을 확인하는 경로로만 내보낸다."""
    return f"/api/x/{slug}/images/{image_url.rsplit('/', 1)[-1]}" if image_url else None


def to_card(slug: str, artwork: SiteArtwork) -> ExhibitionArtworkCard:
    values = artwork.model_dump(include=set(ExhibitionArtworkCard.model_fields))
    return ExhibitionArtworkCard(**{**values, "image_url": site_image_url(slug, artwork.image_url)})


def load_view(db: Session, site: Site) -> View:
    """전시 DB에서 그 전시를 읽는다. 전시 slug 는 폴더 이름과 같다. 없거나 기간 밖이면 404."""
    today = local_date(utcnow())
    exhibition = exhibition_repository.get_by_slug(db, site.slug)
    if exhibition is None:
        raise NotFoundError("진행 중인 전시가 아닙니다.")
    require_open(exhibition.start_date, exhibition.end_date, today)
    artworks = [
        to_artwork_card(
            artwork,
            artist_name,
            SiteArtwork,
            on_view=is_on_view(link.show_from, link.show_until, today),
            show_from=link.show_from,
            show_until=link.show_until,
            is_promo=link.is_promo,
        )
        for artwork, artist_name, link in exhibition_repository.list_artworks(db, exhibition.id)
    ]
    return View(
        site=site,
        card=ExhibitionCard.model_validate(exhibition).model_copy(
            update={"poster_url": site_image_url(site.slug, exhibition.poster)}
        ),
        venue_lat=exhibition.venue_lat,
        venue_lng=exhibition.venue_lng,
        venue_radius_m=exhibition.venue_radius_m,
        artworks=artworks,
        poster=exhibition.poster,
    )


def review_counts(db: Session, slugs: list[str]) -> dict[str, int]:
    rows = db.execute(
        select(ExhibitionReview.exhibition_slug, func.count())
        .where(ExhibitionReview.exhibition_slug.in_(slugs))
        .group_by(ExhibitionReview.exhibition_slug)
    )
    return {slug: n for slug, n in rows}


def list_open(db: Session) -> list[ExhibitionCard]:
    """등록된 전시 가운데 오늘 진행 중인 것. 홍보용 작품만 담는다.

    전시 하나가 실패해도(폴더·DB 문제) 본 서비스와 다른 전시는 그대로 응답한다.
    """
    cards = []
    for site in registry.sites().values():
        try:
            with registry.session_factory(site)() as site_db:
                view = load_view(site_db, site)
        except NotFoundError:
            continue
        except Exception as exc:  # noqa: BLE001 -- 전시 하나의 장애가 메인 화면을 막지 않게 한다.
            log.warning("전시 %s 를 읽지 못해 목록에서 뺍니다: %s", site.slug, type(exc).__name__)
            continue
        promo = [to_card(site.slug, a) for a in visible(view.artworks, unlocked=False)]
        cards.append(view.card.model_copy(update={"promo_artworks": promo}))
    counts = review_counts(db, [c.slug for c in cards]) if cards else {}
    cards = [c.model_copy(update={"review_count": counts.get(c.slug, 0)}) for c in cards]
    return sorted(cards, key=lambda c: c.end_date)
