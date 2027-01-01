"""작품 목록은 서버가 만든 결과를 기억해 두고, 정해진 시간이 지나면 다시 만든다."""

from app.models import Artwork
from app.repositories import catalog_repository
from app.services import catalog_service


def artwork(i=1):
    return Artwork(id=i, slug=f"w{i}", title="제목", artist_id=1, movement_id=1, year_label="1892–1893년경",
                   image_url="", is_featured=False)


def counting(monkeypatch, rows):
    calls = []

    def fake(db, **kw):
        calls.append(kw)
        return rows()

    monkeypatch.setattr(catalog_repository, "list_artworks", fake)
    return calls


def test_second_request_reuses_the_first_result(monkeypatch):
    calls = counting(monkeypatch, lambda: [(artwork(), "고흐")])
    first = catalog_service.list_artworks(None)
    second = catalog_service.list_artworks(None)
    assert len(calls) == 1
    assert [c.id for c in second] == [c.id for c in first]


def test_language_and_filters_are_remembered_separately(monkeypatch):
    calls = counting(monkeypatch, lambda: [(artwork(), "고흐")])
    catalog_service.list_artworks(None)
    en = catalog_service.list_artworks(None, lang="en")
    catalog_service.list_artworks(None, artist_id=1)
    assert len(calls) == 3
    assert en[0].year_label == "c. 1892–1893"


def test_rebuilds_after_the_time_limit(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(catalog_service, "_now", lambda: clock[0])
    rows = [[(artwork(1), "고흐")]]
    calls = counting(monkeypatch, lambda: rows[0])
    catalog_service.list_artworks(None)
    rows[0] = [(artwork(1), "고흐"), (artwork(2), "고흐")]
    clock[0] = catalog_service.ARTWORK_LIST_TTL_SECONDS - 1
    assert len(catalog_service.list_artworks(None)) == 1
    clock[0] = catalog_service.ARTWORK_LIST_TTL_SECONDS + 1
    assert len(catalog_service.list_artworks(None)) == 2
    assert len(calls) == 2


def test_caller_cannot_change_the_remembered_list(monkeypatch):
    counting(monkeypatch, lambda: [(artwork(), "고흐")])
    catalog_service.list_artworks(None).clear()
    assert len(catalog_service.list_artworks(None)) == 1


def test_unbounded_filter_values_do_not_grow_the_cache_forever(monkeypatch):
    counting(monkeypatch, list)
    for i in range(catalog_service.ARTWORK_LIST_MAX_ENTRIES * 2):
        catalog_service.list_artworks(None, collection=f"아무 값 {i}")
    assert len(catalog_service._artwork_lists) <= catalog_service.ARTWORK_LIST_MAX_ENTRIES
