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
