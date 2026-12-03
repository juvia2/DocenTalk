"""전시 기간·교체 전시 판정과 exhibitions.json 검증 (DB 없이)."""

from datetime import date

import pytest

from app.services.exhibition_service import is_on_view, is_open
from scripts.load_exhibitions import parse_exhibition

START, END = date(2026, 11, 27), date(2027, 3, 14)


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 11, 26), False),
        (START, True),
        (date(2027, 1, 1), True),
        (END, True),
        (date(2027, 3, 15), False),
    ],
)
def test_exhibition_is_open_only_within_its_period(today, expected):
    assert is_open(START, END, today) is expected


def test_rotating_work_is_on_view_only_in_its_window():
    assert is_on_view(None, None, date(2027, 1, 1))
    assert is_on_view(None, date(2026, 12, 28), date(2026, 12, 28))
    assert not is_on_view(None, date(2026, 12, 28), date(2026, 12, 29))
    assert not is_on_view(date(2027, 1, 29), None, date(2027, 1, 28))
    assert is_on_view(date(2026, 12, 29), date(2027, 1, 28), date(2027, 1, 1))


ENTRY = {
    "slug": "sample",
    "title": "예시 전시",
    "start_date": "2026-11-27",
    "end_date": "2027-03-14",
    "artworks": ["a", {"slug": "b", "show_until": "2026-12-28"}],
}


def test_parse_exhibition_keeps_route_order_and_rotation_dates():
    values, items = parse_exhibition(ENTRY)
    assert values["start_date"] == START and values["is_sample"] is False
    assert [(i["slug"], i["sort_order"], i["show_until"]) for i in items] == [
        ("a", 0, None),
        ("b", 1, date(2026, 12, 28)),
    ]


@pytest.mark.parametrize(
    "broken",
    [
        {**ENTRY, "end_date": "2026-11-01"},
        {**ENTRY, "artworks": ["a", "a"]},
        {**ENTRY, "artworks": []},
        {**ENTRY, "slug": "Bad Slug"},
    ],
)
def test_parse_exhibition_rejects_bad_entries(broken):
    with pytest.raises(ValueError):
        parse_exhibition(broken)


def test_parse_exhibition_reads_venue_and_promo():
    values, items = parse_exhibition({**ENTRY, "venue_lat": 37.5239, "venue_lng": 126.9803,
                                      "artworks": [{"slug": "a", "promo": True}, "b"]})
    assert (values["venue_lat"], values["venue_lng"], values["venue_radius_m"]) == (37.5239, 126.9803, 300)
    assert [i["is_promo"] for i in items] == [True, False]


def test_parse_exhibition_without_venue_stays_locked():
    values, _ = parse_exhibition(ENTRY)
    assert values["venue_lat"] is None and values["venue_lng"] is None


@pytest.mark.parametrize("bad", [{"venue_lat": 91, "venue_lng": 0}, {"venue_lat": 0, "venue_lng": 181},
                                 {"venue_lat": 37.5}, {"venue_lat": 37.5, "venue_lng": 127, "venue_radius_m": 0}])
def test_parse_exhibition_rejects_bad_venue(bad):
    with pytest.raises(ValueError):
        parse_exhibition({**ENTRY, **bad})


def test_parse_exhibition_reads_organizer_and_poster():
    values, _ = parse_exhibition({**ENTRY, "organizer": "국립중앙박물관", "poster": "poster.jpg", "poster_credit": "ⓒ 국립중앙박물관"})
    assert (values["organizer"], values["poster"], values["poster_credit"]) == ("국립중앙박물관", "poster.jpg", "ⓒ 국립중앙박물관")


@pytest.mark.parametrize("bad", ["../x.jpg", "a/b.jpg", "a\\b.jpg"])
def test_parse_exhibition_rejects_poster_path(bad):
    with pytest.raises(ValueError):
        parse_exhibition({**ENTRY, "poster": bad})
