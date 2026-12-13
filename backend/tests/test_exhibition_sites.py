"""전시 API의 잠금: 통행증 없이는 홍보용 작품의 기본 정보만 나간다 (DB 없이)."""

from contextlib import nullcontext
from datetime import timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.routes import exhibition_sites
from app.core.auth import get_visitor
from app.core.timeutil import local_date, utcnow
from app.db.session import get_db
from app.exhibitions import registry
from app.exhibitions.registry import Site
from app.main import app
from app.schemas.exhibition import ExhibitionCard, SiteArtwork
from app.services import (
    exhibition_record_service,
    exhibition_review_service,
    exhibition_service,
)
from app.services.exhibition_service import View, site_image_url, visible

TODAY = local_date(utcnow())
LONG = "첫 문장이다. 둘째 문장이다. 셋째 문장은 현장에서만 보인다."


def artwork(id_: int, name: str, *, is_promo: bool) -> SiteArtwork:
    return SiteArtwork(
        id=id_, slug=name, title=name, title_en=None, artist_id=1, artist_name="작가", movement_id=None,
        year_label=None, image_url=f"/images/exhibitions/s/{name}.jpg", is_featured=False, medium=None,
        dimensions=None, collection=None, description=LONG, image_source_url=None, image_license=None,
        on_view=True, show_from=None, show_until=None, is_promo=is_promo,
    )


def view(tmp_path, *, lat=37.5239, lng=126.9803, poster=None) -> View:
    return View(
        site=Site("s", tmp_path, "db"),
        card=ExhibitionCard(
            slug="s", title="예시", venue_name=None, start_date=TODAY - timedelta(days=1),
            end_date=TODAY + timedelta(days=1), summary=None, official_url=None, is_sample=True,
            poster_url=site_image_url("s", poster),
        ),
        venue_lat=lat, venue_lng=lng, venue_radius_m=300,
        artworks=[artwork(1, "a", is_promo=True), artwork(2, "b", is_promo=False)],
        poster=poster,
    )


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(registry, "sites", dict)  # EXHIBITION_DIRS 없음
    app.dependency_overrides[get_db] = lambda: None  # 본 DB 없이
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(params=[None])
def poster(request):
    return request.param


@pytest.fixture
def site_client(monkeypatch, tmp_path, poster):
    files = tmp_path / "images" / "files"
    files.mkdir(parents=True)
    (files / "a.jpg").write_bytes(b"promo")
    (files / "b.jpg").write_bytes(b"onsite")
    (files / "poster.jpg").write_bytes(b"poster")
    monkeypatch.setattr(exhibition_sites, "_secret", lambda: "secret")
    writes = []  # 본 DB에 남기는 전시 기록·관람 기록
    monkeypatch.setattr(exhibition_record_service, "ensure", lambda db, card: writes.append(("ensure", card.slug)))
    monkeypatch.setattr(
        exhibition_review_service, "record_visit", lambda db, *args: writes.append(("visit", *args))
    )
    app.dependency_overrides[exhibition_sites.get_view] = lambda: view(tmp_path, poster=poster)
    app.dependency_overrides[exhibition_sites.site_db] = lambda: None
    app.dependency_overrides[get_visitor] = lambda: SimpleNamespace(id=1, is_guest=False)
    app.dependency_overrides[get_db] = lambda: None
    client = TestClient(app)
    client.writes = writes
    yield client
    app.dependency_overrides.clear()


INSIDE = {"lat": 37.5239, "lng": 126.9803, "accuracy": 20}


def enter(c) -> dict:
    return {"X-Exhibition-Pass": c.post("/api/x/s/enter", json=INSIDE).json()["pass"]}


def test_exhibitions_list_is_empty_when_none_registered(client):
    r = client.get("/api/exhibitions")
    assert r.status_code == 200 and r.json() == []


def test_unknown_slug_is_404(client):
    assert client.get("/api/x/nope").status_code == 404
    assert client.post("/api/x/nope/enter", json=INSIDE).status_code == 404


def test_visible_hides_non_promo_when_locked():
    cards = [artwork(1, "a", is_promo=True), artwork(2, "b", is_promo=False)]
    assert [c.id for c in visible(cards, unlocked=False)] == [1]
    assert [c.id for c in visible(cards, unlocked=True)] == [1, 2]


def test_site_image_url_points_at_gated_route():
    assert site_image_url("s", "/images/exhibitions/s/a.jpg") == "/api/x/s/images/a.jpg"
    assert site_image_url("s", None) is None


def test_locked_exhibition_lists_promo_only_with_gated_image_urls(site_client):
    body = site_client.get("/api/x/s").json()
    assert body["unlocked"] is False
    assert [(a["id"], a["image_url"]) for a in body["artworks"]] == [(1, "/api/x/s/images/a.jpg")]


def test_locked_promo_artwork_gets_short_description_only(site_client):
    body = site_client.get("/api/x/s/artworks/1").json()
    assert body["unlocked"] is False and body["is_promo"] is True
    assert body["description"] == "첫 문장이다. 둘째 문장이다."


def test_artwork_outside_exhibition_is_404(site_client):
    assert site_client.get("/api/x/s/artworks/99").status_code == 404


def test_chat_requires_pass_even_for_promo(site_client):
    r = site_client.post("/api/x/s/artworks/1/chat/stream", json={"question": "언제 그렸나요?", "history": []})
    assert r.status_code == 403


def test_non_promo_artwork_and_image_need_pass(site_client):
    assert site_client.get("/api/x/s/artworks/2").status_code == 403
    assert site_client.get("/api/x/s/images/b.jpg").status_code == 403
    assert site_client.get("/api/x/s/images/b.jpg?pass=s.9999999999.forged").status_code == 403


def test_promo_image_is_public_and_onsite_image_opens_with_pass(site_client):
    assert site_client.get("/api/x/s/images/a.jpg").content == b"promo"
    token = enter(site_client)["X-Exhibition-Pass"]
    assert site_client.get(f"/api/x/s/images/b.jpg?pass={token}").content == b"onsite"


def test_image_name_outside_exhibition_is_404(site_client):
    assert site_client.get("/api/x/s/images/..%2F..%2F.env").status_code == 404
    assert site_client.get("/api/x/s/images/c.jpg").status_code == 404


def test_enter_outside_radius_is_403_and_bad_input_is_422(site_client):
    assert site_client.post("/api/x/s/enter", json={"lat": 37.5663, "lng": 126.9779, "accuracy": 20}).status_code == 403
    assert site_client.post("/api/x/s/enter", json={"lat": 999, "lng": 0, "accuracy": 20}).status_code == 422
    assert site_client.post("/api/x/s/enter", json={"lat": 37.5239, "lng": 126.9803, "accuracy": -1}).status_code == 422
    assert site_client.post("/api/x/s/enter", json={"lat": 37.5239, "lng": 126.9803}).status_code == 422
    r = site_client.post(
        "/api/x/s/enter", content='{"lat": 37.5239, "lng": 126.9803, "accuracy": NaN}',
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422


def test_enter_inside_returns_pass_that_unlocks(site_client):
    headers = enter(site_client)
    r = site_client.get("/api/x/s", headers=headers)
    assert r.json()["unlocked"] is True and len(r.json()["artworks"]) == 2
    full = site_client.get("/api/x/s/artworks/2", headers=headers).json()
    assert full["unlocked"] is True and full["description"] == LONG


def test_forged_or_other_exhibition_pass_stays_locked(site_client):
    for token in ("garbage", "other.9999999999.abc", enter(site_client)["X-Exhibition-Pass"] + "0"):
        assert site_client.get("/api/x/s", headers={"X-Exhibition-Pass": token}).json()["unlocked"] is False


def test_exhibition_without_venue_cannot_be_unlocked(monkeypatch, tmp_path, site_client):
    app.dependency_overrides[exhibition_sites.get_view] = lambda: view(tmp_path, lat=None, lng=None)
    assert site_client.post("/api/x/s/enter", json=INSIDE).status_code == 403


def test_enter_without_secret_is_503(monkeypatch, site_client):
    monkeypatch.setattr(exhibition_sites, "_secret", lambda: None)
    assert site_client.post("/api/x/s/enter", json=INSIDE).status_code == 503


def test_ended_exhibition_is_not_found_whatever_the_pass():
    from app.core.exceptions import NotFoundError
    from app.services.exhibition_service import require_open

    require_open(TODAY, TODAY, TODAY)
    with pytest.raises(NotFoundError):
        require_open(TODAY - timedelta(days=10), TODAY - timedelta(days=1), TODAY)


@pytest.mark.parametrize("poster", ["poster.jpg"])
def test_poster_is_public_and_listed(site_client):
    assert site_client.get("/api/x/s/images/poster.jpg").status_code == 200
    assert site_client.get("/api/x/s").json()["poster_url"] == "/api/x/s/images/poster.jpg"


def test_card_without_poster_has_no_poster_url(site_client):
    assert site_client.get("/api/x/s").json()["poster_url"] is None


def test_list_open_fills_review_counts(monkeypatch, tmp_path):
    site = Site("s", tmp_path, "db")
    monkeypatch.setattr(registry, "sites", lambda: {"s": site})
    monkeypatch.setattr(exhibition_service, "load_view", lambda db, s: view(tmp_path))
    monkeypatch.setattr(registry, "session_factory", lambda s: lambda: nullcontext())
    monkeypatch.setattr(exhibition_service, "review_counts", lambda db, slugs: {"s": 3})
    cards = exhibition_service.list_open(None)
    assert [(c.slug, c.review_count) for c in cards] == [("s", 3)]


def test_enter_without_token_is_401(site_client):
    del app.dependency_overrides[get_visitor]
    r = site_client.post("/api/x/s/enter", json=INSIDE)
    assert r.status_code == 401 and site_client.writes == []


def test_enter_records_visit_without_coordinates(site_client):
    assert site_client.post("/api/x/s/enter", json=INSIDE).status_code == 200
    assert site_client.writes == [("ensure", "s"), ("visit", 1, "s", TODAY)]


def test_enter_outside_records_nothing(site_client):
    site_client.post("/api/x/s/enter", json={"lat": 37.5663, "lng": 126.9779, "accuracy": 20})
    assert site_client.writes == []


def _review_code(monkeypatch, code):
    monkeypatch.setattr(
        exhibition_sites, "get_settings",
        lambda: SimpleNamespace(exhibition_review_code=None if code is None else SecretStr(code)),
    )


def test_review_code_unlocks_without_location_or_visit_record(monkeypatch, site_client):
    _review_code(monkeypatch, "r" * 24)
    r = site_client.post("/api/x/s/review-enter", json={"code": "r" * 24})
    assert r.status_code == 200
    headers = {"X-Exhibition-Pass": r.json()["pass"]}
    assert site_client.get("/api/x/s", headers=headers).json()["unlocked"] is True
    assert site_client.writes == []  # 관람 기록을 남기지 않는다


def test_review_code_wrong_is_403_and_unset_is_404(monkeypatch, site_client):
    _review_code(monkeypatch, "r" * 24)
    assert site_client.post("/api/x/s/review-enter", json={"code": "x"}).status_code == 403
    _review_code(monkeypatch, None)
    assert site_client.post("/api/x/s/review-enter", json={"code": "r" * 24}).status_code == 404
