"""Movements, artists and artworks. Lists return card models; details extend them."""

from pydantic import BaseModel, ConfigDict

from app.i18n import Lang


class Movement(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    name_en: str | None
    description: str | None
    # description 이 어느 언어인지. 영어 요청인데 번역이 없으면 "ko".
    description_lang: Lang = "ko"


class ArtistCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    name_en: str | None
    movement_id: int | None
    birth_year: int | None
    death_year: int | None
    summary: str | None
    portrait_url: str | None
    nationality: str | None = None
    summary_lang: Lang = "ko"


class ArtistDetail(ArtistCard):
    pass


class ArtworkCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    title_en: str | None
    artist_id: int
    artist_name: str
    movement_id: int | None
    year_label: str | None
    image_url: str | None
    is_featured: bool


class ArtworkDetail(ArtworkCard):
    medium: str | None
    dimensions: str | None
    collection: str | None
    description: str | None
    image_source_url: str | None
    image_license: str | None
    description_lang: Lang = "ko"


class Museum(BaseModel):
    """소장처 한 곳. 소장품 전체가 아니라 해설이 준비된 작품 수다."""

    name: str
    name_original: str | None = None
    artwork_count: int
