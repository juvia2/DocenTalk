from app.services.museum_names import _MUSEUMS, collections_of, museum_of


def test_variants_of_one_museum_share_a_korean_name_and_original():
    assert museum_of("내셔널 갤러리 (런던)") == ("런던 내셔널 갤러리", "The National Gallery, London")
    assert museum_of("Van Gogh Museum, Amsterdam") == ("반 고흐 미술관", "Van Gogh Museum")
    assert set(collections_of("반 고흐 미술관")) == {"반 고흐 미술관", "Van Gogh Museum, Amsterdam"}


def test_unknown_collection_is_shown_as_written():
    assert museum_of("국립중앙박물관") == ("국립중앙박물관", None)
    assert collections_of("국립중앙박물관") == ("국립중앙박물관",)


def test_every_raw_name_round_trips_to_its_museum():
    for name, _, _ in _MUSEUMS:
        for raw in collections_of(name):
            assert museum_of(raw)[0] == name
