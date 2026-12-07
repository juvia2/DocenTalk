"""영어 화면용 메타 변환: 연도·재료·국적·소장처와 번역 선택."""

import re

import pytest

from app.services.catalog_i18n import (
    collection_en,
    medium_en,
    nationality_en,
    pick,
    year_label_en,
)
from scripts.preprocess import load_processed

HANGUL = re.compile("[가-힣]")


@pytest.mark.parametrize(
    ("ko", "en"),
    [
        ("1892", "1892"),
        ("17세기", "17th century"),
        ("21세기", "21st century"),
        ("12세기", "12th century"),
        ("22세기", "22nd century"),
        ("1892–1893년경", "c. 1892–1893"),
        ("1650년경", "c. 1650"),
        ("약 1650", "c. 1650"),
        ("약 1650–1655", "c. 1650–1655"),
        ("1889년", "1889"),
        ("1650/1655", "1650/1655"),
        ("1650-1655", "1650–1655"),
        ("1650 - 1655", "1650–1655"),
        ("c. 1900–1905", "c. 1900–1905"),
        ("1880년대 말–1890년대 초", "late 1880s–early 1890s"),
        ("1880년대 후반", "late 1880s"),
        ("1700년 이후", "after 1700"),
        ("1599년 주문", "commissioned in 1599"),
        ("1750년 무렵 (화풍 추정)", "c. 1750 (estimated from style)"),
        ("1885–1890년경 (더 늦을 수 있음)", "c. 1885–1890 (possibly later)"),
        ("1650–1655 또는 1660–1665", "1650–1655 or 1660–1665"),
    ],
)
def test_year_label_en(ko, en):
    assert year_label_en(ko) == en


def test_none_and_empty_stay_as_they_are():
    assert year_label_en(None) is None and medium_en(None) is None
    assert nationality_en(None) is None and collection_en(None) is None
    assert year_label_en("") == ""


def test_known_values_and_unknown_fallback():
    assert medium_en("캔버스에 유채") == "Oil on canvas"
    assert medium_en("Oil on canvas") == "Oil on canvas"
    assert medium_en("처음 보는 재료") == "처음 보는 재료"  # 표에 없으면 원문
    assert nationality_en("프랑스") == "France"
    assert collection_en("우피치 미술관 (피렌체)") == "Galleria degli Uffizi"
    assert collection_en("국립중앙박물관") == "National Museum of Korea"


def test_pick_prefers_english_only_when_asked_and_present():
    assert pick("한", "En", "en") == ("En", "en")
    assert pick("한", None, "en") == ("한", "ko")
    assert pick("한", "", "en") == ("한", "ko")
    assert pick("한", "En", "ko") == ("한", "ko")
    assert pick(None, None, "en") == (None, "ko")


def test_collection_keeps_loan_information():
    raws = [a["collection"] for a in load_processed("artworks.jsonl") if a["collection"] and "대여" in a["collection"]]
    assert raws
    assert all("loan" in collection_en(raw).lower() for raw in raws)


def test_collection_keeps_owner_information():
    owner = "산타 마리아 델 포폴로 성당 체라시 예배당 (로마, 종교건물기금 FEC 소유)"
    assert "FEC" in collection_en(owner)


def test_every_current_value_has_english():
    """새 데이터가 들어와 영어 화면에 한국어가 조용히 남는 것을 막는다."""
    for work in load_processed("artworks.jsonl"):
        for fn, value in (
            (year_label_en, work["year_label"]),
            (medium_en, work["medium"]),
            (collection_en, work["collection"]),
        ):
            assert not HANGUL.search(fn(value) or ""), (fn.__name__, value)
    for artist in load_processed("artists.jsonl"):
        assert not HANGUL.search(nationality_en(artist["nationality"]) or ""), artist["nationality"]
