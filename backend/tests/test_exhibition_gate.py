"""전시장 위치 판정과 통행증 (DB 없이)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.exhibitions.gate import is_inside, is_valid, issue

VENUE = {"venue_lat": 37.5239, "venue_lng": 126.9803, "radius_m": 300}


def test_inside_at_venue():
    assert is_inside(**VENUE, lat=37.5240, lng=126.9805, accuracy=20)


def test_outside_far_away():  # 서울시청, 약 5km
    assert not is_inside(**VENUE, lat=37.5663, lng=126.9779, accuracy=20)


def test_indoor_error_is_given_as_margin():  # 약 400m 떨어졌지만 오차 150m
    assert is_inside(**VENUE, lat=37.5275, lng=126.9803, accuracy=150)
    assert not is_inside(**VENUE, lat=37.5275, lng=126.9803, accuracy=20)


@pytest.mark.parametrize("accuracy", [-1, 501, float("nan"), float("inf")])
def test_bad_accuracy_never_passes(accuracy):
    assert not is_inside(**VENUE, lat=37.5239, lng=126.9803, accuracy=accuracy)


@pytest.mark.parametrize(("lat", "lng"), [(float("nan"), 126.9803), (37.5239, float("inf")), (91, 126.9803)])
def test_bad_coordinates_never_pass(lat, lng):
    assert not is_inside(**VENUE, lat=lat, lng=lng, accuracy=20)


NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def test_pass_round_trip_and_expiry():
    token, expires = issue("a", "secret", NOW)
    assert expires == NOW + timedelta(hours=2)
    assert is_valid(token, "a", "secret", NOW + timedelta(minutes=119))
    assert not is_valid(token, "a", "secret", NOW + timedelta(minutes=121))


def test_pass_rejects_other_exhibition_tampering_and_garbage():
    token, _ = issue("a", "secret", NOW)
    assert not is_valid(token, "b", "secret", NOW)
    assert not is_valid(token, "a", "other-secret", NOW)
    slug, exp, sig = token.split(".")
    assert not is_valid(f"{slug}.{int(exp) + 9999}.{sig}", "a", "secret", NOW)
    for junk in (None, "", "a.b", "a.x.y", "a.1.2.3", "a.1.한글", "a." + "9" * 5000 + ".x"):
        assert not is_valid(junk, "a", "secret", NOW)
