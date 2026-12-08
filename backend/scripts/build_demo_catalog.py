"""미리보기 모드용 frontend/assets/catalog.json 을 data/processed 에서 다시 만든다.

실행 (backend/ 에서, preprocess 뒤):  uv run python -m scripts.build_demo_catalog
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "frontend" / "assets" / "catalog.json"


def rows(name: str) -> list[dict]:
    with (PROCESSED / f"{name}.jsonl").open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build() -> dict:
    movements = {m["slug"]: m for m in rows("movements")}
    artists = {a["slug"]: a for a in rows("artists")}

    def movement_name(slug: str | None) -> str:
        return movements.get(slug or "", {}).get("name", "")

    return {
        "movements": [
            {"id": m["slug"], "name": m["name"], "name_en": m.get("name_en") or ""} for m in movements.values()
        ],
        "artists": [
            {
                "id": a["slug"],
                "slug": a["slug"],
                "name": a["name"],
                "name_en": a.get("name_en") or "",
                "nationality": a.get("nationality") or "",
                "years": f"{a.get('birth_year') or '?'}–{a.get('death_year') or '?'}",
                "movement_id": a.get("movement_slug") or "",
                "movement_name": movement_name(a.get("movement_slug")),
                "summary": a.get("summary") or "",
                "summary_en": a.get("summary_en") or "",
                "portrait_url": a.get("portrait_url") or "",
            }
            for a in artists.values()
        ],
        "artworks": [
            {
                "id": w["slug"],
                "slug": w["slug"],
                "title": w["title"],
                "title_en": w.get("title_en") or "",
                "artist_id": w["artist_slug"],
                "artist_name": artists[w["artist_slug"]]["name"],
                "artist_name_en": artists[w["artist_slug"]].get("name_en") or "",
                "year_label": w.get("year_label") or "",
                "movement_id": w.get("movement_slug") or "",
                "movement_name": movement_name(w.get("movement_slug")),
                "image_url": w["image_url"],
                "description": w.get("description") or "",
                "description_en": w.get("description_en") or "",
                "medium": w.get("medium") or "",
                "dimensions": w.get("dimensions") or "",
                "collection": w.get("collection") or "",
                "image_source_url": w.get("image_source_url") or "",
                "image_license": w.get("image_license") or "",
                "is_featured": bool(w.get("is_featured")),
            }
            for w in rows("artworks")
            if w.get("image_url")  # 이미지 없는 작품은 미리보기 화면에서 뺀다
        ],
    }


if __name__ == "__main__":
    catalog = build()
    assert catalog["artists"] and catalog["artworks"], "data/processed 가 비어 있음"
    OUT.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{OUT}: 작가 {len(catalog['artists'])}명, 작품 {len(catalog['artworks'])}점")
