"""영어 텍스트 열(`*_en`), 응답의 `*_lang` 필드, 마이그레이션 0016의 연결."""

import importlib.util
from pathlib import Path

from sqlalchemy import Text

from app.models.catalog import Artist, ArtMovement, Artwork
from app.schemas.catalog import ArtistCard, ArtworkDetail, Movement

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def test_english_columns_are_nullable_text():
    for column in (
        Artwork.__table__.c.description_en,
        Artist.__table__.c.summary_en,
        ArtMovement.__table__.c.description_en,
    ):
        assert column.nullable
        assert isinstance(column.type, Text)


def test_lang_fields_default_to_korean():
    movement = Movement(id=1, slug="a", name="n", name_en=None, description=None)
    artist = ArtistCard(
        id=1, slug="a", name="n", name_en=None, movement_id=None, birth_year=None,
        death_year=None, summary=None, portrait_url=None,
    )
    artwork = ArtworkDetail(
        id=1, slug="a", title="t", title_en=None, artist_id=1, artist_name="n", movement_id=None,
        year_label=None, image_url=None, is_featured=False, medium=None, dimensions=None,
        collection=None, description=None, image_source_url=None, image_license=None,
    )
    assert (movement.description_lang, artist.summary_lang, artwork.description_lang) == ("ko", "ko", "ko")


def test_migration_0016_follows_0015():
    path = VERSIONS / "20261205_0016_catalog_english_text.py"
    spec = importlib.util.spec_from_file_location("migration_0016", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert (module.revision, module.down_revision) == ("20261205_0016", "20261204_0015")
