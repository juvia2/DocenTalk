import json

from scripts.preprocess import read_open_access_artworks


def test_open_access_artworks_are_added_to_the_folder_artist(tmp_path):
    folder = tmp_path / "claude-monet"
    folder.mkdir()
    (folder / "open_access_artworks.json").write_text(json.dumps({"artworks": [{
        "slug": "water-lilies-nga", "title": "수련", "title_en": "Water Lilies", "artist_slug": "someone-else",
        "image_url": "https://api.nga.gov/iiif/x/full/!1280,1280/0/default.jpg", "unknown_field": 1,
    }]}), encoding="utf-8")
    cat = {"artworks": {"impression-sunrise": {"slug": "impression-sunrise"}}}

    read_open_access_artworks(folder, cat)

    w = cat["artworks"]["water-lilies-nga"]
    assert w["artist_slug"] == "claude-monet"  # 폴더 작가로 고정한다
    assert w["title"] == "수련" and "unknown_field" not in w
    assert w["is_featured"] is False
    assert "impression-sunrise" in cat["artworks"]


def test_open_access_artworks_never_replace_an_existing_card(tmp_path):
    folder = tmp_path / "claude-monet"
    folder.mkdir()
    (folder / "open_access_artworks.json").write_text(json.dumps({"artworks": [
        {"slug": "impression-sunrise", "title": "덮어쓰기"}]}), encoding="utf-8")
    cat = {"artworks": {"impression-sunrise": {"slug": "impression-sunrise", "title": "인상, 해돋이"}}}

    read_open_access_artworks(folder, cat)

    assert cat["artworks"]["impression-sunrise"]["title"] == "인상, 해돋이"


def test_missing_file_is_fine(tmp_path):
    cat = {"artworks": {}}
    read_open_access_artworks(tmp_path, cat)
    assert cat["artworks"] == {}
