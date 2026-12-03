"""전시 등록부: 폴더 → 사이트, 요청마다 "현재 전시" 전환. DB 없이 돈다."""

import hashlib
import json

from app.exhibitions.registry import Site, current, parse_dirs, use
from app.rag import classifier


def test_parse_dirs_reads_slug_and_database(tmp_path):
    d = tmp_path / "yi-in-sang-2026" / "data"
    d.mkdir(parents=True)
    (d / "DATABASE").write_text("docentalk_x_yi_in_sang_2026\n")
    [site] = parse_dirs("yi-in-sang-2026", tmp_path)
    assert (site.slug, site.database) == ("yi-in-sang-2026", "docentalk_x_yi_in_sang_2026")
    assert site.chroma_path == tmp_path / "yi-in-sang-2026" / "chroma"
    assert site.images_dir == tmp_path / "yi-in-sang-2026" / "images" / "files"


def test_parse_dirs_empty_means_feature_off(tmp_path):
    assert parse_dirs("", tmp_path) == []


def test_parse_dirs_skips_missing_folder(tmp_path):
    assert parse_dirs("nope", tmp_path) == []


def test_parse_dirs_skips_folder_without_database_file(tmp_path):
    (tmp_path / "half" / "data").mkdir(parents=True)
    assert parse_dirs("half", tmp_path) == []


def test_use_sets_and_resets_current(tmp_path):
    site = Site("s", tmp_path, "db")
    assert current.get() is None
    with use(site):
        assert current.get() is site
    assert current.get() is None


def test_classifier_reads_aliases_of_current_exhibition(tmp_path):
    out = tmp_path / "data" / "processed"
    out.mkdir(parents=True)
    line = json.dumps(
        {"slug": "only-here", "name": "전시 작가", "status": "collected", "aliases": ["전시 작가"]},
        ensure_ascii=False,
    ).encode() + b"\n"
    (out / "artist_aliases.jsonl").write_bytes(line)
    (out / "_SUCCESS.json").write_text(
        json.dumps({"files": {"artist_aliases.jsonl": {"sha256": hashlib.sha256(line).hexdigest()}}})
    )
    with use(Site("s", tmp_path, "db")):
        assert set(classifier._artists()) == {"only-here"}
        assert [alias for alias, _ in classifier._alias_index()] == ["전시 작가"]
    main = classifier._artists()
    assert "only-here" not in main and len(main) > 1
