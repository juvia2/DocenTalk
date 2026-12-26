"""시카고 미술관(AIC) 작품 이미지와 같은 작품의 위키미디어 Commons 파일을 AIC 작품 번호로 찾는다.

``backend/`` 에서 실행::

    uv run python -m scripts.find_aic_commons --cache /tmp/aic-commons.json

www.artic.edu/iiif 는 다른 사이트에서 부른 이미지 요청에 Cloudflare 확인 화면(403)을 돌려준다(2026-12-25 확인).
그래서 화면에 AIC 이미지가 뜨지 않는다. 확인 화면을 우회하지 않고, AIC 가 CC0 로 공개해
Commons 에 올라간 같은 작품 파일을 쓴다. 같은 작품인지는 제목이 아니라 작품 번호로만 맞춘다.

1. 위키데이터: AIC 작품 번호(P4610)가 같은 항목의 대표 이미지(P18)
2. Commons: 파일 설명의 출처 링크가 AIC 작품 페이지(artic.edu/artworks/<번호>, 예전 주소 /aic/collections/artwork/<번호>)
   또는 그 작품의 AIC 이미지 주소(artic.edu/iiif/2/<이미지 번호>)인 파일. 1을 쓸 수 없을 때 쓴다
3. 공개 저작물(Public domain·CC0)만 쓴다. 위키데이터 이미지가 판화이고 AIC 파일이 아니면 다른 인쇄본일 수 있어 뺀다

결과는 ``data/mappings/aic_commons.json`` (작품 번호 → Commons 파일 이름) 이고,
``build_image_thumbnails`` 가 이것으로 1280px 썸네일 매핑을 만든다. 찾지 못한 작품은 ``missing`` 에 남긴다.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from urllib.parse import unquote

import httpx

from app.core import timeutil
from scripts.check_images import USER_AGENT
from scripts.preprocess import OUT, ROOT

THUMBNAILS = ROOT / "data" / "mappings" / "image_thumbnails.json"

MAPPING = ROOT / "data" / "mappings" / "aic_commons.json"
API = "https://commons.wikimedia.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"
AIC_PAGE = re.compile(r"^https?://(?:www\.)?artic\.edu/(?:artworks|aic/collections/artwork)/(\d+)(?:[/?#]|$)")
AIC_IIIF = re.compile(r"^https?://(?:www\.)?artic\.edu/iiif/2/([0-9a-f-]{36})(?:[/?#]|$)")
# 파일 설명은 작품 페이지나 AIC 이미지 주소를 출처로 단다. www 없이 쓴 링크도 있다
LINK_PREFIXES = [(p, h + q) for p in ("https", "http") for h in ("www.artic.edu/", "artic.edu/")
                 for q in ("artworks/", "aic/collections/artwork/", "iiif/2/")]
# 공개 저작물 표시만 받는다. CC BY 처럼 촬영자 권리가 붙은 사진(조각 사진 등)은 쓰지 않는다
FREE_LICENSE = re.compile(r"^(public domain|pd\b|cc0|no restrictions)", re.IGNORECASE)
AIC_NAME = re.compile(r"art institute|chicago|artic", re.IGNORECASE)
PRINT = re.compile(r"woodblock|woodcut|engraving|etching|lithograph|print|drypoint|aquatint|mezzotint", re.IGNORECASE)
# 옛 경매 도록 같은 책 쪽 스캔은 작품 사진이 아니다(예: "A descriptive ... catalogue ... (1911) (14577674747).jpg")
BOOK_SCAN = re.compile(r"catalog|\(\d{4}\) \(\d{11}\)", re.IGNORECASE)
DETAIL = re.compile(r"\bdetail\b", re.IGNORECASE)  # 부분 확대 사진은 작품 전체가 아니다
PAUSE = 3


def aic_rows() -> dict[str, tuple[str, str, str | None]]:
    """AIC 작품: AIC 작품 번호 → (작품 slug, 재료, AIC 이미지 번호)."""
    thumbs = json.loads(THUMBNAILS.read_text(encoding="utf-8")).get("artworks", {}) if THUMBNAILS.exists() else {}
    rows = {}
    for line in (OUT / "artworks.jsonl").read_text(encoding="utf-8").splitlines():
        w = json.loads(line)
        # 썸네일 매핑이 적용된 뒤에도 출처 페이지는 AIC 그대로라 이것으로 찾는다
        if m := AIC_PAGE.match(w.get("image_source_url") or ""):
            url = w.get("image_url") or ""
            if (e := thumbs.get(w["slug"])) and e["thumb"] == url:
                url = e["source"]
            image = AIC_IIIF.match(url)
            rows[m.group(1)] = (w["slug"], w.get("medium") or "", image.group(1) if image else None)
    return rows


def get(client: httpx.Client, url: str, params: dict) -> dict:
    while True:
        resp = client.get(url, params=params)
        if resp.status_code != 429:
            resp.raise_for_status()
            return resp.json()
        time.sleep(max(30, int(resp.headers.get("retry-after", "60") or 60)))


def wikidata(client: httpx.Client, ids: list[str]) -> dict[str, str]:
    values = " ".join(f'"{i}"' for i in ids)
    query = f"SELECT ?id ?img WHERE {{ VALUES ?id {{ {values} }} ?item wdt:P4610 ?id . ?item wdt:P18 ?img }}"
    resp = client.post(SPARQL, data={"query": query, "format": "json"},
                       headers={"Accept": "application/sparql-results+json"}, timeout=120)
    resp.raise_for_status()
    found = {}
    for b in resp.json()["results"]["bindings"]:
        found.setdefault(b["id"]["value"], unquote(b["img"]["value"].rsplit("/Special:FilePath/", 1)[1]))
    return found


def commons_links(client: httpx.Client, cache: Path) -> list[list[str]]:
    """Commons 파일 설명의 AIC 작품 링크 전부 [링크, 파일 제목]. 오래 걸려 캐시에 이어 받는다."""
    st = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {"links": [], "done": [], "cont": {}}
    for proto, prefix in LINK_PREFIXES:
        key = f"{proto}://{prefix}"
        while key not in st["done"]:
            j = get(client, API, {"action": "query", "format": "json", "list": "exturlusage", "euprotocol": proto,
                                  "euquery": prefix, "eunamespace": 6, "eulimit": 500, "euprop": "title|url",
                                  **st["cont"].get(key, {})})
            st["links"] += [[x["url"], x["title"]] for x in j["query"]["exturlusage"]]
            if "continue" in j:
                st["cont"][key] = {k: v for k, v in j["continue"].items() if k != "continue"}
            else:
                st["done"].append(key)
            cache.write_text(json.dumps(st), encoding="utf-8")
            print(f"  {key} 링크 {len(st['links'])}개", flush=True)
            time.sleep(PAUSE)
    return st["links"]


def whole_files(titles: list[str]) -> list[str]:
    return sorted(t.removeprefix("File:") for t in set(titles) if not DETAIL.search(t))


def licenses(client: httpx.Client, files: list[str]) -> dict[str, str | None]:
    """Commons 파일 이름 → 라이선스 약칭."""
    found: dict[str, str | None] = {}
    for i in range(0, len(files), 20):
        params = {"action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
                  "iiprop": "extmetadata", "iiextmetadatafilter": "LicenseShortName",
                  "titles": "|".join(f"File:{f}" for f in files[i:i + 20])}
        for attempt in range(5):
            try:
                q = get(client, API, params)["query"]
                break
            except httpx.TimeoutException:
                time.sleep(30 * (attempt + 1))
        else:
            raise SystemExit("Commons 라이선스 조회가 계속 시간 초과")
        back = {x["to"]: x["from"] for x in q.get("normalized", [])}
        for page in q["pages"]:
            info = (page.get("imageinfo") or [{}])[0]
            name = back.get(page["title"], page["title"]).removeprefix("File:")
            found[name] = info.get("extmetadata", {}).get("LicenseShortName", {}).get("value")
        time.sleep(PAUSE)
    return found


def rejected(entry: dict, medium: str) -> str | None:
    """쓰면 안 되는 파일이면 그 이유."""
    if BOOK_SCAN.search(entry["file"]):
        return "책 쪽 스캔"
    if not FREE_LICENSE.match(entry.get("license") or ""):
        return f"라이선스 {entry.get('license')}"
    # 판화는 같은 도안의 인쇄본이 여러 장이다. 위키데이터 대표 이미지가 다른 기관 인쇄본일 수 있다
    if entry["via"].startswith("wikidata") and PRINT.search(medium) and not AIC_NAME.search(entry["file"]):
        return "판화의 다른 소장처 인쇄본일 수 있음"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", required=True, help="Commons 링크 목록을 이어 받을 캐시 JSON 경로")
    args = parser.parse_args(argv)

    rows = aic_rows()
    by_image = {r[2]: i for i, r in rows.items() if r[2]}
    # 작품마다 후보: 위키데이터 대표 이미지(사람이 고른 작품 사진)가 먼저, AIC 를 출처로 단 Commons 파일은 그다음
    candidates: dict[str, list[dict]] = {i: [] for i in rows}
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60) as client:
        linked: dict[str, list[str]] = {}
        for url, title in commons_links(client, Path(args.cache)):
            page, image = AIC_PAGE.match(url), AIC_IIIF.match(url)
            i = page.group(1) if page else by_image.get(image.group(1)) if image else None
            if i in rows:
                linked.setdefault(i, []).append(title)
        for i, f in wikidata(client, sorted(rows)).items():
            candidates[i].append({"file": f, "via": "wikidata P4610"})
        for i, titles in linked.items():
            candidates[i] += [{"file": f, "via": "commons source link"} for f in whole_files(titles)
                              if all(c["file"] != f for c in candidates[i])]
        lic = licenses(client, sorted({c["file"] for cs in candidates.values() for c in cs}))

    chosen = {}
    for i, cs in candidates.items():
        for c in cs:
            c["license"] = lic.get(c["file"])
            if why := rejected(c, rows[i][1]):
                print(f"  제외 {rows[i][0]}: {why} ({c['file']})")
            else:
                chosen[i] = c
                break
    missing = sorted(rows[i][0] for i in rows if i not in chosen)
    print(f"AIC 작품 {len(rows)}점 · Commons 파일 씀 {len(chosen)}점 · 못 씀 {len(missing)}점")
    MAPPING.write_text(json.dumps({
        "_note": "scripts/find_aic_commons.py 가 만든다. AIC 작품 번호 → 같은 작품의 Commons 파일 (번호로만 맞춤).",
        "generated": timeutil.local_date(timeutil.utcnow()).isoformat(),
        "artworks": dict(sorted(chosen.items(), key=lambda kv: int(kv[0]))),
        "missing": missing,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"썼음: {MAPPING.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
