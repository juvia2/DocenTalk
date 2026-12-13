"""Exhibitions. The detail lists artworks in viewing order."""

import math
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ArtworkCard, ArtworkDetail


class ExhibitionArtworkCard(ArtworkCard):
    # 교체 전시에서 오늘 걸려 있는지. 기간이 비어 있으면 항상 True.
    on_view: bool
    show_from: date | None
    show_until: date | None
    # 전시장 밖에서도 보이는 홍보용 작품
    is_promo: bool = False


class ExhibitionCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    venue_name: str | None
    start_date: date
    end_date: date
    summary: str | None
    official_url: str | None
    is_sample: bool
    organizer: str | None = None
    poster_url: str | None = None
    poster_credit: str | None = None
    # 본 DB의 관람평 개수 (목록에서만 채운다)
    review_count: int = 0
    # 메인의 전시 코너에 보이는 홍보용 작품
    promo_artworks: list[ExhibitionArtworkCard] = []


class ExhibitionDetail(ExhibitionCard):
    # 전시장 위치 확인을 통과했는지. 잠겨 있으면 artworks 는 홍보용만 담는다.
    unlocked: bool = False
    artworks: list[ExhibitionArtworkCard]


class SiteArtwork(ArtworkDetail):
    """전시 DB의 작품 한 점 (전시 안에서의 순서·교체 일정·홍보용 여부 포함)."""

    on_view: bool
    show_from: date | None
    show_until: date | None
    is_promo: bool = False


class ExhibitionArtworkDetail(SiteArtwork):
    # 잠겨 있으면 description 은 짧은 소개다.
    unlocked: bool


class EnterRequest(BaseModel):
    """브라우저가 보고한 현재 위치. accuracy 는 오차 반경(m).

    범위는 경로에서 확인한다. 여기서 막으면 NaN 이 섞인 요청의 422 응답을 JSON 으로 만들지 못해 500 이 된다.
    """

    lat: float
    lng: float
    accuracy: float

    @property
    def is_plausible(self) -> bool:
        return (
            all(math.isfinite(v) for v in (self.lat, self.lng, self.accuracy))
            and -90 <= self.lat <= 90
            and -180 <= self.lng <= 180
            and self.accuracy >= 0
        )


class ReviewEnterRequest(BaseModel):
    code: str = Field(min_length=1, max_length=200)


class EnterResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    token: str = Field(serialization_alias="pass")
    expires_at: datetime
