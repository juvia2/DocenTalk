"""<데이터 폴더>/mappings/exhibitions.json 의 전시를 TiDB 에 적재한다. load_catalog 다음에 실행한다.

``backend/`` 에서 실행::

    uv run python -m scripts.load_exhibitions            # 적재
    uv run python -m scripts.load_exhibitions --dry-run  # 되돌림

slug 기준으로 전시를 추가·갱신하고, 전시의 작품 목록은 파일 내용으로 통째로 바꾼다.
파일이 없으면 아무것도 하지 않는다 (본 데이터 폴더에는 전시 파일이 없다).
"""

from __future__ import annotations

import argparse
import json
from datetime import date

from sqlalchemy import delete, select

from scripts import preprocess
from scripts.preprocess import DATA, SLUG

EXHIBITIONS = DATA / "mappings" / "exhibitions.json"
FIELDS = (
    "title", "venue_name", "start_date", "end_date", "summary", "official_url", "is_sample",
    "venue_lat", "venue_lng", "venue_radius_m", "organizer", "poster", "poster_credit",
)


def _date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _venue(slug: str, entry: dict) -> dict:
    """전시장 좌표와 반경(m). 좌표는 둘 다 있거나 둘 다 없어야 한다."""
    lat, lng, radius = entry.get("venue_lat"), entry.get("venue_lng"), entry.get("venue_radius_m", 300)
    if (lat is None) != (lng is None):
        raise ValueError(f"{slug}: venue_lat 과 venue_lng 은 함께 적어야 합니다")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError(f"{slug}: 전시장 좌표가 범위를 벗어났습니다")
    if not isinstance(radius, int) or radius <= 0:
        raise ValueError(f"{slug}: venue_radius_m 은 0보다 큰 정수여야 합니다")
    return {"venue_lat": lat, "venue_lng": lng, "venue_radius_m": radius}


def _poster(slug: str, entry: dict) -> str | None:
    """포스터는 이미지 폴더 안의 파일 이름만 받는다(경로 이탈 방지)."""
    poster = entry.get("poster")
    if poster is not None and (not poster or "/" in poster or "\\" in poster or ".." in poster):
        raise ValueError(f"{slug}: poster 는 경로 없는 파일 이름이어야 합니다")
    return poster


def parse_exhibition(entry: dict) -> tuple[dict, list[dict]]:
    """파일의 전시 한 건을 (전시 값, 동선 순서의 작품 목록)으로 바꾼다. 잘못된 값은 ValueError."""
    slug = entry["slug"]
    if not SLUG.match(slug):
        raise ValueError(f"전시 slug 형식 오류: {slug}")
    values = {
        "title": entry["title"],
        "venue_name": entry.get("venue_name"),
        "start_date": date.fromisoformat(entry["start_date"]),
        "end_date": date.fromisoformat(entry["end_date"]),
        "summary": entry.get("summary"),
        "official_url": entry.get("official_url"),
        "is_sample": bool(entry.get("is_sample", False)),
        **_venue(slug, entry),
        "organizer": entry.get("organizer"),
        "poster": _poster(slug, entry),
        "poster_credit": entry.get("poster_credit"),
    }
    if values["start_date"] > values["end_date"]:
        raise ValueError(f"{slug}: 시작일이 종료일보다 늦습니다")
    items = []
    for order, raw in enumerate(entry.get("artworks") or []):
        item = {"slug": raw} if isinstance(raw, str) else raw
        items.append({
            "slug": item["slug"],
            "sort_order": order,
            "show_from": _date(item.get("show_from")),
            "show_until": _date(item.get("show_until")),
            "is_promo": bool(item.get("promo", False)),
        })
    if not items:
        raise ValueError(f"{slug}: 작품이 없습니다")
    slugs = [i["slug"] for i in items]
    if len(set(slugs)) != len(slugs):
        raise ValueError(f"{slug}: 같은 작품이 두 번 들어 있습니다")
    return values, items


def load(session, entries: list[dict]) -> int:
    from app.models import Artwork, Exhibition, ExhibitionArtwork

    artwork_ids = dict(session.execute(select(Artwork.slug, Artwork.id)).all())
    for entry in entries:
        values, items = parse_exhibition(entry)
        missing = [i["slug"] for i in items if i["slug"] not in artwork_ids]
        if missing:
            raise ValueError(f"{entry['slug']}: 카탈로그에 없는 작품 {missing}")
        exhibition = session.scalar(select(Exhibition).where(Exhibition.slug == entry["slug"]))
        if exhibition is None:
            exhibition = Exhibition(slug=entry["slug"], **values)
            session.add(exhibition)
        else:
            for key in FIELDS:
                setattr(exhibition, key, values[key])
        session.flush()
        session.execute(
            delete(ExhibitionArtwork).where(ExhibitionArtwork.exhibition_id == exhibition.id)
        )
        session.add_all(
            ExhibitionArtwork(
                exhibition_id=exhibition.id,
                artwork_id=artwork_ids[i["slug"]],
                sort_order=i["sort_order"],
                show_from=i["show_from"],
                show_until=i["show_until"],
                is_promo=i["is_promo"],
            )
            for i in items
        )
    return len(entries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="exhibitions.json → TiDB")
    parser.add_argument("--dry-run", action="store_true", help="커밋하지 않음")
    args = parser.parse_args(argv)
    preprocess.check_database()
    if not EXHIBITIONS.exists():
        print(f"전시 파일 없음: {EXHIBITIONS} (할 일 없음)")
        return 0
    entries = json.loads(EXHIBITIONS.read_text(encoding="utf-8"))["exhibitions"]

    from app.db.session import SessionLocal

    with SessionLocal() as session:
        count = load(session, entries)
        if args.dry_run:
            session.rollback()
        else:
            session.commit()
    print(f"전시 {count}건 " + ("[dry-run] 커밋하지 않았습니다." if args.dry_run else "커밋했습니다."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
