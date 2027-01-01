"""Movement, artist and artwork lists and details."""

import time
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.i18n import Lang
from app.models import Artist, ArtMovement, Artwork
from app.repositories import catalog_repository
from app.schemas.catalog import (
    ArtistCard,
    ArtistDetail,
    ArtworkCard,
    ArtworkDetail,
    Movement,
    Museum,
)
from app.services import catalog_i18n
from app.services.museum_names import collections_of, museum_of


def to_artwork_card[CardT: ArtworkCard](
    artwork: Artwork, artist_name: str, model: type[CardT] = ArtworkCard, **extra: Any
) -> CardT:
    """Build an artwork card (or a subclass) from a row; ``extra`` fills subclass fields."""

    columns = {c.key: getattr(artwork, c.key) for c in Artwork.__table__.columns}
    return model.model_validate({**columns, "artist_name": artist_name, **extra})


def movement(m: ArtMovement, lang: Lang) -> Movement:
    """영어 요청이고 승인된 영어 설명이 있으면 그것을, 아니면 한국어를 담고 `description_lang`으로 알린다."""
    description, described_in = catalog_i18n.pick(m.description, m.description_en, lang)
    return Movement.model_validate(m).model_copy(
        update={"description": description, "description_lang": described_in}
    )


def artist_card[CardT: ArtistCard](artist: Artist, lang: Lang, model: type[CardT] = ArtistCard) -> CardT:
    summary, summarized_in = catalog_i18n.pick(artist.summary, artist.summary_en, lang)
    update: dict[str, Any] = {"summary": summary, "summary_lang": summarized_in}
    if lang == "en":
        update["nationality"] = catalog_i18n.nationality_en(artist.nationality)
    return model.model_validate(artist).model_copy(update=update)


def artwork_detail(artwork: Artwork, artist_name: str, lang: Lang) -> ArtworkDetail:
    """한국어 응답은 지금과 같다. 영어는 설명(승인된 번역만)과 연도·재료·소장처 표기만 바꾼다."""
    detail = to_artwork_card(artwork, artist_name, ArtworkDetail)
    description, described_in = catalog_i18n.pick(artwork.description, artwork.description_en, lang)
    update: dict[str, Any] = {"description": description, "description_lang": described_in}
    if lang == "en":
        update |= {
            "year_label": catalog_i18n.year_label_en(detail.year_label),
            "medium": catalog_i18n.medium_en(detail.medium),
            "collection": catalog_i18n.collection_en(detail.collection),
        }
    return detail.model_copy(update=update)


def list_movements(db: Session, lang: Lang = "ko") -> list[Movement]:
    return [movement(m, lang) for m in catalog_repository.list_movements(db)]


def list_artists(db: Session, *, movement_id: int | None = None, lang: Lang = "ko") -> list[ArtistCard]:
    artists = catalog_repository.list_artists(db, movement_id=movement_id)
    return [artist_card(a, lang) for a in artists]


def get_artist(db: Session, artist_id: int, lang: Lang = "ko") -> ArtistDetail:
    artist = catalog_repository.get_artist(db, artist_id)
    if artist is None:
        raise NotFoundError("작가를 찾을 수 없습니다.")
    return artist_card(artist, lang, ArtistDetail)


# 작품 목록(3,351점)은 데이터를 적재할 때만 바뀌는데, 만들 때마다 서버에서 1초 넘게 걸린다.
# 그래서 만든 결과를 언어·필터별로 기억해 두고 이 시간이 지나면 다시 만든다. 적재 직후 새 목록을
# 바로 보이려면 서버를 재시작한다(적재 뒤 Chroma 재구성 때문에 어차피 재시작한다).
ARTWORK_LIST_TTL_SECONDS = 600
ARTWORK_LIST_MAX_ENTRIES = 512  # 필터 값은 요청하는 쪽이 정하므로 항목 수를 묶어 메모리가 끝없이 늘지 않게 한다
_artwork_lists: dict[tuple, tuple[float, tuple[ArtworkCard, ...]]] = {}
_now = time.monotonic


def clear_artwork_list_cache() -> None:
    _artwork_lists.clear()


def list_artworks(
    db: Session,
    *,
    artist_id: int | None = None,
    movement_id: int | None = None,
    collection: str | None = None,
    lang: Lang = "ko",
) -> list[ArtworkCard]:
    key = (artist_id, movement_id, collection, lang)
    hit = _artwork_lists.get(key)
    if hit is not None and _now() - hit[0] < ARTWORK_LIST_TTL_SECONDS:
        return list(hit[1])
    cards = _build_artwork_list(db, artist_id, movement_id, collection, lang)
    if len(_artwork_lists) >= ARTWORK_LIST_MAX_ENTRIES:
        _artwork_lists.clear()
    _artwork_lists[key] = (_now(), tuple(cards))
    return cards


def _build_artwork_list(
    db: Session, artist_id: int | None, movement_id: int | None, collection: str | None, lang: Lang
) -> list[ArtworkCard]:
    rows = catalog_repository.list_artworks(
        db,
        artist_id=artist_id,
        movement_id=movement_id,
        collections=None if collection is None else collections_of(collection),
    )
    cards = [to_artwork_card(artwork, name) for artwork, name in rows]
    if lang == "en":  # 카드에는 연도 표기만 영어로 바꾼다 (제목·작가 이름은 화면이 영어 이름을 고른다)
        cards = [c.model_copy(update={"year_label": catalog_i18n.year_label_en(c.year_label)}) for c in cards]
    return cards


def list_museums(db: Session) -> list[Museum]:
    """같은 기관의 다른 표기를 한 이름으로 합친다. 작품 수가 많은 순."""
    museums: dict[str, Museum] = {}
    for raw, count in catalog_repository.list_museums(db):
        name, original = museum_of(raw)
        if name in museums:
            museums[name].artwork_count += count
        else:
            museums[name] = Museum(name=name, name_original=original, artwork_count=count)
    return sorted(museums.values(), key=lambda m: (-m.artwork_count, m.name))


def get_artwork(db: Session, artwork_id: int, lang: Lang = "ko") -> ArtworkDetail:
    row = catalog_repository.get_artwork(db, artwork_id)
    if row is None:
        raise NotFoundError("작품을 찾을 수 없습니다.")
    artwork, name = row
    return artwork_detail(artwork, name, lang)


def ensure_artwork(db: Session, artwork_id: int) -> None:
    if not catalog_repository.artwork_exists(db, artwork_id):
        raise NotFoundError("작품을 찾을 수 없습니다.")


def ensure_artist(db: Session, artist_id: int) -> None:
    if not catalog_repository.artist_exists(db, artist_id):
        raise NotFoundError("작가를 찾을 수 없습니다.")
