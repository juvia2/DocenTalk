"""Exhibitions. The detail lists artworks in viewing order."""

from datetime import date

from pydantic import BaseModel, ConfigDict

from app.schemas.catalog import ArtworkCard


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


class ExhibitionArtworkCard(ArtworkCard):
    # 교체 전시에서 오늘 걸려 있는지. 기간이 비어 있으면 항상 True.
    on_view: bool
    show_from: date | None
    show_until: date | None


class ExhibitionDetail(ExhibitionCard):
    artworks: list[ExhibitionArtworkCard]
