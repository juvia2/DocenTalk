"""카탈로그 API의 영어 응답: 번역이 있으면 영어, 없으면 한국어와 `*_lang`, 한국어 요청은 그대로 (DB 없이)."""

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.catalog import Artist, ArtMovement, Artwork
from app.repositories import catalog_repository
from app.services import catalog_service


def artwork(**kw) -> Artwork:
    values = {
        "id": 1, "slug": "s", "artist_id": 1, "movement_id": None, "title": "제목", "title_en": "Title",
        "year_label": "1892–1893년경", "year_start": 1892, "medium": "캔버스에 유채", "dimensions": "72 × 90 cm",
        "collection": "반 고흐 미술관", "description": "한국어 설명", "description_en": None, "image_url": None,
        "image_source_url": None, "image_license": "비상업적 이용 · 출처: 반 고흐 미술관", "is_featured": False,
    }
    return Artwork(**{**values, **kw})


def artist(**kw) -> Artist:
    values = {
        "id": 1, "slug": "x", "name": "렘브란트", "name_en": "Rembrandt", "movement_id": None, "birth_year": 1606,
        "death_year": 1669, "nationality": "네덜란드", "summary": "한국어 요약", "summary_en": None,
        "portrait_url": None,
    }
    return Artist(**{**values, **kw})


def movement(**kw) -> ArtMovement:
    values = {
        "id": 1, "slug": "m", "name": "바로크", "name_en": "Baroque", "description": "한국어 설명",
        "description_en": None,
    }
    return ArtMovement(**{**values, **kw})


def test_english_without_translation_falls_back_to_korean():
    d = catalog_service.artwork_detail(artwork(), "고흐", "en")
    assert (d.description, d.description_lang) == ("한국어 설명", "ko")
    assert d.year_label == "c. 1892–1893" and d.medium == "Oil on canvas"
    assert d.collection == "Van Gogh Museum"


def test_english_with_translation_uses_it():
    d = catalog_service.artwork_detail(artwork(description_en="English text"), "고흐", "en")
    assert (d.description, d.description_lang) == ("English text", "en")


def test_korean_response_is_unchanged_even_if_translation_exists():
    d = catalog_service.artwork_detail(artwork(description_en="English text"), "고흐", "ko")
    assert (d.description, d.description_lang) == ("한국어 설명", "ko")
    assert (d.year_label, d.medium, d.collection) == ("1892–1893년경", "캔버스에 유채", "반 고흐 미술관")


def test_untranslated_fields_stay_as_they_are():
    d = catalog_service.artwork_detail(artwork(), "고흐", "en")
    assert d.dimensions == "72 × 90 cm" and d.image_license == "비상업적 이용 · 출처: 반 고흐 미술관"
    assert (d.title, d.title_en, d.artist_name) == ("제목", "Title", "고흐")


def test_artist_card_english_and_fallback():
    fallback = catalog_service.artist_card(artist(), "en")
    assert (fallback.summary, fallback.summary_lang, fallback.nationality) == ("한국어 요약", "ko", "Netherlands")
    translated = catalog_service.artist_card(artist(summary_en="English summary"), "en")
    assert (translated.summary, translated.summary_lang) == ("English summary", "en")
    korean = catalog_service.artist_card(artist(summary_en="English summary"), "ko")
    assert (korean.summary, korean.summary_lang, korean.nationality) == ("한국어 요약", "ko", "네덜란드")


def test_movement_english_and_fallback():
    assert catalog_service.movement(movement(description_en="Desc"), "en").description == "Desc"
    fallback = catalog_service.movement(movement(), "en")
    assert (fallback.description, fallback.description_lang) == ("한국어 설명", "ko")
    assert catalog_service.movement(movement(description_en="Desc"), "ko").description == "한국어 설명"


def test_artwork_list_cards_localize_the_year_only(monkeypatch):
    monkeypatch.setattr(catalog_repository, "list_artworks", lambda db, **kw: [(artwork(), "고흐")])
    (card,) = catalog_service.list_artworks(None, lang="en")
    assert (card.year_label, card.title, card.artist_name) == ("c. 1892–1893", "제목", "고흐")
    (korean,) = catalog_service.list_artworks(None)
    assert korean.year_label == "1892–1893년경"


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: None  # DB 없이
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_artwork_route_passes_lang(client, monkeypatch):
    monkeypatch.setattr(catalog_repository, "get_artwork", lambda db, i: (artwork(), "고흐"))
    english = client.get("/api/artworks/1?lang=en").json()
    assert (english["description_lang"], english["year_label"]) == ("ko", "c. 1892–1893")
    korean = client.get("/api/artworks/1").json()
    assert (korean["description_lang"], korean["year_label"]) == ("ko", "1892–1893년경")


def test_artist_and_movement_routes_pass_lang(client, monkeypatch):
    monkeypatch.setattr(catalog_repository, "get_artist", lambda db, i: artist(summary_en="English summary"))
    monkeypatch.setattr(catalog_repository, "list_artists", lambda db, **kw: [artist()])
    monkeypatch.setattr(catalog_repository, "list_movements", lambda db: [movement(description_en="Desc")])
    detail = client.get("/api/artists/1?lang=en").json()
    assert (detail["summary"], detail["summary_lang"], detail["nationality"]) == ("English summary", "en", "Netherlands")
    assert client.get("/api/artists?lang=en").json()[0]["summary_lang"] == "ko"
    assert client.get("/api/movements?lang=en").json()[0]["description"] == "Desc"
    assert client.get("/api/movements").json()[0]["description"] == "한국어 설명"


def test_not_found_message_follows_lang(client, monkeypatch):
    monkeypatch.setattr(catalog_repository, "get_artwork", lambda db, i: None)
    assert client.get("/api/artworks/9?lang=en").json()["detail"] == "Artwork not found."
    assert client.get("/api/artworks/9").json()["detail"] == "작품을 찾을 수 없습니다."
