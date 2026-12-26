"""공개 소장처(퍼블릭 도메인·CC0)에서 작가별 작품 후보를 모은다.

소장처 네 곳의 공식 API·공개 데이터만 쓴다. 위키 계열 자료는 쓰지 않는다.
- 워싱턴 내셔널 갤러리(NGA) 공개 데이터 CSV (CC0, IIIF 이미지 CORS 허용)
- 시카고 미술관(AIC) API (메타데이터 CC0, description 필드는 CC BY 4.0)
- 클리블랜드 미술관(CMA) Open Access API (CC0, 해설·작가 약전 포함)
- 메트로폴리탄 미술관(Met) Collection API v1.1 (퍼블릭 도메인 표시 작품 CC0)

저작권 기준(둘 다 맞아야 남긴다):
1. 소장처가 그 작품을 퍼블릭 도메인/CC0으로 표시했다.
2. 작가 사망 연도가 1955년 이하다(한국 저작권법 사후 70년, 2026년 기준 만료).

작가 귀속: 공방·추종자·모작('Workshop of', 'After' 등)은 뺀다. 작가 본인 작품으로 표시된 것만 남긴다.

backend/ 에서 실행::

    uv run python -m scripts.collect_open_access fetch --nga-dir <NGA CSV 폴더> --cache <캐시 폴더>
    uv run python -m scripts.collect_open_access select --cache <캐시 폴더>
"""

import argparse
import csv
import html
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
OA = ROOT / "data" / "raw" / "_open-access"
CANDIDATES = OA / "candidates.json"
UA = "Docentalk-data-collector/1.0 (open-access art data research)"
MAX_DEATH_YEAR = 1955
PER_ARTIST = 30
QUALIFIER = re.compile(
    r"^(workshop|studio|follower|circle|school|after|attributed|style|manner|imitator|copy|pupil|"
    r"possibly|probably|formerly|replica|in the style)|"
    r"(and workshop|and studio|and assistants|workshop of|follower of|circle of|school of|copy after)",
    re.IGNORECASE,
)
csv.field_size_limit(sys.maxsize)


def norm(s: str | None) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold()
    s = unicodedata.normalize("NFC", s)  # NFKD 로 풀린 한글 자모를 다시 합친다
    return re.sub(r"[\W_]+", " ", s).strip()  # 한글·한자는 남긴다 (한국어 제목끼리 구분해야 한다)


def kind_of(*texts: str | None) -> str:
    """작품 종류. 선택할 때 회화 > 소묘·수채 > 판화 > 기타 순으로 고른다."""
    t = " ".join(x or "" for x in texts).casefold()
    if re.search(r"print|woodblock|woodcut|etching|engraving|lithograph|drypoint|mezzotint|aquatint", t):
        return "print"
    if re.search(r"painting|oil on|tempera|hanging scroll|handscroll|screen", t):
        return "painting"
    if re.search(r"drawing|watercolor|watercolour|pastel|gouache|chalk", t):
        return "drawing"
    return "other"


def text(s: str | None) -> str | None:
    if not s:
        return None
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"\s+", " ", s).strip() or None


class Http:
    def __init__(self) -> None:
        self.c = httpx.Client(timeout=60, headers={"User-Agent": UA, "AIC-User-Agent": UA}, follow_redirects=True)
        self.failures = 0  # 재시도 끝에 포기한 요청 수. 0이 아니면 그 작가 결과를 저장하지 않는다

    def json(self, url: str, method: str = "GET", **kw) -> dict | None:
        for i in range(6):
            try:
                r = self.c.request(method, url, **kw)
            except httpx.HTTPError:
                time.sleep(2 ** i)
                continue
            if r.status_code == 404:
                return None
            if r.status_code in (403, 429, 500, 502, 503, 504):
                time.sleep(2 ** i * 2)
                continue
            r.raise_for_status()
            return r.json()
        self.failures += 1
        return None


# ---------------------------------------------------------------- NGA (로컬 CSV)
class Nga:
    def __init__(self, folder: Path) -> None:
        def rows(name: str):
            return csv.DictReader(open(folder / name, encoding="utf-8"))

        self.people = {r["constituentid"]: r for r in rows("constituents.csv")}
        self.links: dict[str, list[dict]] = {}
        for r in rows("objects_constituents.csv"):
            if r["roletype"] == "artist" and r["role"] == "artist":
                self.links.setdefault(r["constituentid"], []).append(r)
        self.images = {r["depictstmsobjectid"]: r for r in rows("published_images.csv")
                       if r["viewtype"] == "primary" and r["openaccess"] == "1"}
        self.objects = {r["objectid"]: r for r in rows("objects.csv")}

    def works(self, names: set[str]) -> tuple[list[dict], int | None]:
        out, death = [], None
        for cid, p in self.people.items():
            if norm(p["forwarddisplayname"]) not in names and norm(p["preferreddisplayname"]) not in names:
                continue
            death = int(p["endyear"]) if p["endyear"] else death
            for link in self.links.get(cid, []):
                o, img = self.objects.get(link["objectid"]), self.images.get(link["objectid"])
                if not o or not img or link["prefix"] or norm(o["attribution"]) != norm(p["forwarddisplayname"]):
                    continue
                out.append({
                    "source": "nga", "id": o["objectid"], "title": o["title"], "date": o["displaydate"],
                    "year": int(o["beginyear"]) if o["beginyear"] else None, "medium": o["medium"],
                    "dimensions": o["dimensions"], "kind": kind_of(o["classification"], o["medium"]),
                    "classification": o["classification"], "credit": o["creditline"],
                    "accession": o["accessionnum"], "highlight": False,
                    "page_url": f"https://www.nga.gov/collection/art-object-page.{o['objectid']}.html",
                    "api_url": "https://github.com/NationalGalleryOfArt/opendata",
                    "image_url": f"{img['iiifurl']}/full/!1280,1280/0/default.jpg",
                    "image_license": "CC0 1.0 · National Gallery of Art, Washington",
                    "description_en": None, "description_license": None,
                })
        return out, death


# ---------------------------------------------------------------- AIC
AIC_FIELDS = ["id", "title", "date_display", "date_start", "medium_display", "dimensions", "classification_title",
              "artwork_type_title", "image_id", "is_boosted", "artist_display", "credit_line", "description",
              "main_reference_number", "is_public_domain"]


AIC_NOT_OWN = re.compile(r"\b(after|style of|workshop|follower|circle of|school of|unknown)\b", re.IGNORECASE)


def aic_attribution_ok(first_line: str, names: set[str]) -> bool:
    """artist_display 첫 줄이 그 작가 본인이어야 한다.

    작가 번호로 찾으면 'Henri Regnault … / after Michelangelo'처럼 그 작가를 본뜬 남의 작품도 나온다.
    'Giovanni Francesco Barbieri, called Guercino'·'Katsushika Hokusai 葛飾 北斎' 같은 표기는 받는다.
    """
    n = norm(first_line.split(" (")[0])
    if AIC_NOT_OWN.search(first_line) or QUALIFIER.search(first_line):
        return False
    return any(n.startswith(x) or f"called {x}" in n or f"called il {x}" in n for x in names)


def aic_works(http: Http, names: set[str]) -> tuple[list[dict], int | None, str | None]:
    agent = None
    for n in names:
        d = http.json("https://api.artic.edu/api/v1/agents/search",
                      params={"q": n, "limit": 5, "fields": "id,title,death_date,description"})
        agent = next((a for a in (d or {}).get("data", []) if norm(a["title"]) in names), None)
        if agent:
            break
    if not agent:
        return [], None, None
    out = []
    for page in range(1, 11):
        d = http.json("https://api.artic.edu/api/v1/artworks/search", method="POST", json={
            "query": {"bool": {"must": [{"term": {"artist_id": agent["id"]}}, {"term": {"is_public_domain": True}}]}},
            "limit": 100, "page": page, "fields": AIC_FIELDS})
        rows = (d or {}).get("data", [])
        for w in rows:
            first = (w.get("artist_display") or "").splitlines()[0] if w.get("artist_display") else ""
            if not w.get("image_id") or not w.get("is_public_domain") or not aic_attribution_ok(first, names):
                continue
            out.append({
                "source": "aic", "id": str(w["id"]), "title": w["title"], "date": w["date_display"],
                "year": w["date_start"], "medium": w["medium_display"], "dimensions": w["dimensions"],
                "kind": kind_of(w["artwork_type_title"], w["classification_title"], w["medium_display"]),
                "classification": w["artwork_type_title"], "credit": w["credit_line"],
                "accession": w["main_reference_number"], "highlight": bool(w["is_boosted"]),
                "page_url": f"https://www.artic.edu/artworks/{w['id']}",
                "api_url": f"https://api.artic.edu/api/v1/artworks/{w['id']}",
                "image_url": f"https://www.artic.edu/iiif/2/{w['image_id']}/full/843,/0/default.jpg",
                "image_license": "CC0 1.0 · Art Institute of Chicago",
                "description_en": text(w.get("description")),
                "description_license": "CC BY 4.0 · Art Institute of Chicago" if w.get("description") else None,
            })
        if len(rows) < 100:
            break
    return out, agent.get("death_date"), text(agent.get("description"))


# ---------------------------------------------------------------- CMA
def cma_works(http: Http, names: set[str], query: str) -> tuple[list[dict], int | None, str | None]:
    d = http.json("https://openaccess-api.clevelandart.org/api/artworks/",
                  params={"q": query, "cc0": 1, "has_image": 1, "limit": 1000})
    out, death, bio = [], None, None
    for w in (d or {}).get("data", []):
        mine = [c for c in w.get("creators") or [] if norm((c.get("description") or "").split(" (")[0]) in names]
        if not mine or w.get("share_license_status") != "CC0" or not (w.get("images") or {}).get("web"):
            continue
        c = mine[0]
        if (c.get("role") or "").casefold() != "artist" or c.get("qualifier"):
            continue
        if m := re.search(r"(\d{3,4})\s*[–-]\s*(\d{3,4})\)", c.get("description") or ""):
            death = int(m.group(2))
        bio = bio or text(c.get("biography"))
        desc = text(w.get("description")) or text(w.get("did_you_know"))
        out.append({
            "source": "cma", "id": str(w["id"]), "title": w["title"], "date": w.get("creation_date"),
            "year": w.get("creation_date_earliest"), "medium": w.get("technique"), "dimensions": w.get("measurements"),
            "kind": kind_of(w.get("type"), w.get("technique")), "classification": w.get("type"),
            "credit": w.get("creditline"), "accession": w.get("accession_number"),
            "highlight": bool(w.get("is_highlight")), "page_url": w.get("url"),
            "api_url": f"https://openaccess-api.clevelandart.org/api/artworks/{w['id']}",
            "image_url": w["images"]["web"]["url"], "image_license": "CC0 1.0 · The Cleveland Museum of Art",
            "description_en": desc, "description_license": "CC0 1.0 · The Cleveland Museum of Art" if desc else None,
        })
    return out, death, bio


# ---------------------------------------------------------------- Met
class MetCsv:
    """Met 공개 데이터 MetObjects.csv (CC0). 퍼블릭 도메인 작품만 작가 이름으로 묶어 둔다.

    CSV에는 이미지 주소가 없다. 선정된 작품만 API로 이미지 주소를 받는다(met_image).
    작품마다 API를 부르면 403(속도 제한)이 쌓여 작가 160명 수집에 몇 시간이 걸렸다.
    """

    def __init__(self, path: Path) -> None:
        self.by_name: dict[str, list[dict]] = {}
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                # 빈 접두어가 공백 한 칸(" ")으로 적혀 있다. 첫 작가의 접두어('Workshop of' 등)만 본다
                prefix = r["Artist Prefix"].split("|")[0].strip()
                if r["Is Public Domain"] != "True" or prefix or r["Artist Role"].split("|")[0] != "Artist":
                    continue
                if name := norm(r["Artist Display Name"].split("|")[0]):
                    self.by_name.setdefault(name, []).append(r)

    def works(self, names: set[str]) -> tuple[list[dict], int | None]:
        out, death = [], None
        for n in names:
            for r in self.by_name.get(n, []):
                end = r["Artist End Date"].split("|")[0][:4]
                death = int(end) if end.isdigit() else death
                out.append({
                    "source": "met", "id": r["Object ID"], "title": r["Title"], "date": r["Object Date"],
                    "year": int(r["Object Begin Date"]) if r["Object Begin Date"].lstrip("-").isdigit() else None,
                    "medium": r["Medium"], "dimensions": r["Dimensions"],
                    "kind": kind_of(r["Classification"], r["Object Name"], r["Medium"]),
                    "classification": r["Classification"] or r["Object Name"], "credit": r["Credit Line"],
                    "accession": r["Object Number"], "highlight": r["Is Highlight"] == "True",
                    "page_url": r["Link Resource"],
                    "api_url": f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{r['Object ID']}",
                    "image_url": None, "image_license": "CC0 1.0 · The Metropolitan Museum of Art",
                    "description_en": None, "description_license": None,
                })
        return out, death


def met_image(http: Http, w: dict) -> str | None:
    """선정 단계에서 Met 작품 하나의 이미지 주소를 받는다. 퍼블릭 도메인 표시를 한 번 더 확인한다."""
    o = http.json(w["api_url"])
    return o["primaryImageSmall"] if o and o.get("isPublicDomain") and o.get("primaryImageSmall") else None


# ---------------------------------------------------------------- 라익스뮤지엄 (Linked Art API, 키 없음)
RIJKS_EN = "http://vocab.getty.edu/aat/300388277"
RIJKS_PD = {"https://creativecommons.org/publicdomain/mark/1.0/", "https://creativecommons.org/publicdomain/zero/1.0/"}
# "painter: Frans Hals" · "draftsman (artist): Rafaël (signed by artist)". 괄호 표시는 서명 외엔 전부 뺀다
RIJKS_ROLE = re.compile(r"^(painter|draftsman \(artist\)|sculptor|artist|printmaker|maker): (.+?)( \(signed by artist\))?$")


def rijks_en(node: dict) -> list[str]:
    """영어 표기. notation 은 언어별 객체 목록이거나 문자열 하나로 온다."""
    notes = node.get("notation") or []
    return [x if isinstance(x, str) else x.get("@value") for x in (notes if isinstance(notes, list) else [notes])
            if isinstance(x, str) or x.get("@language") == "en"]


def rijks_works(http: Http, names: set[str], query: str) -> list[dict]:
    """작가 본인으로 귀속되고(가능성·추정·'mentioned on object' 제외) 퍼블릭 도메인 이미지가 있는 작품만."""
    ids, url, params = [], "https://data.rijksmuseum.nl/search/collection", {"creator": query, "imageAvailable": "true"}
    while url and len(ids) < 1000:
        d = http.json(url, params=params, headers={"Accept": "application/ld+json"})
        params = None
        ids += [x["id"] for x in (d or {}).get("orderedItems", [])]
        url = ((d or {}).get("next") or {}).get("id")
    out = []
    for oid in ids:
        o = http.json(oid, headers={"Accept": "application/ld+json"})
        if not o:
            continue
        prod = o.get("produced_by") or {}
        statements = [r["content"] for p in (prod.get("part") or [prod]) for r in p.get("referred_to_by", [])
                      if ":" in r.get("content", "") and any(x["id"] == RIJKS_EN for x in r.get("language", []))]
        mine = [m for s in statements if (m := RIJKS_ROLE.match(s)) and norm(m.group(2)) in names]
        if not mine or QUALIFIER.search(mine[0].group(2)):
            continue
        image = lic = page = None
        for s in o.get("subject_of", []):
            for dobj in s.get("digitally_carried_by", []):
                point = (dobj.get("access_point") or [{}])[0].get("id", "")
                rights = {r.get("content") for r in dobj.get("referred_to_by", [])}
                if "iiif" in point and rights & RIJKS_PD:
                    image, lic = point, next(iter(rights & RIJKS_PD))
                elif "/collectie/object/" in point:
                    page = point
        if not image:
            continue
        titles = [n for n in o.get("identified_by", []) if n.get("type") == "Name" and n.get("content")]
        # 영어 제목이 없으면 네덜란드어 원제를 쓴다(한국어 제목은 build 전에 따로 짓는다)
        names_en = [n["content"] for n in titles if any(x["id"] == RIJKS_EN for x in n.get("language", []))] or \
            [n["content"] for n in titles]
        number = next((n["content"] for n in o.get("identified_by", []) if n.get("type") == "Identifier"), None)
        kind_words = [w for c in o.get("classified_as", []) for w in rijks_en(c)]
        materials = [w for m in o.get("made_of", []) for w in rijks_en(m)]
        dims = {w: float(dm["value"]) / (10 if dm.get("unit", {}).get("id", "").endswith("300379097") else 1)
                for dm in o.get("dimension", []) for c in dm.get("classified_as", [])
                for w in rijks_en(c)}  # 300379097 = mm, 300379098 = cm
        span = (prod.get("timespan") or {})
        year = (span.get("begin_of_the_begin") or "")[:4]
        date = next((n["content"] for n in span.get("identified_by", []) if n.get("content")), None)
        out.append({
            "source": "rijks", "id": oid.rsplit("/", 1)[-1], "title": names_en[0] if names_en else None,
            "date": date or (year if year.isdigit() else None), "year": int(year) if year.isdigit() else None,
            "medium": ", ".join(materials) or None,
            "dimensions": " × ".join(f"{dims[k]:g} cm" for k in ("height", "width") if k in dims) or None,
            "kind": kind_of(*kind_words, *materials), "classification": ", ".join(kind_words) or None,
            "credit": None, "accession": number, "highlight": False,
            "page_url": page or f"https://www.rijksmuseum.nl/en/collection/{number}", "api_url": oid,
            "image_url": image.replace("/full/max/", "/full/!1280,1280/"),
            "image_license": ("Public Domain Mark 1.0" if "mark" in lic else "CC0 1.0") + " · Rijksmuseum",
            "description_en": None, "description_license": None,  # 해설 원문은 이용 조건을 확인하지 않아 쓰지 않는다
        })
    return out


# ---------------------------------------------------------------- 국립중앙박물관 (소장품 검색 화면)
NMK = "https://www.museum.go.kr/MUSEUM/contents/M0502000000.do"
NMK_FIELD = re.compile(r"<li><strong>([^<]+)</strong>\s*<p>(.*?)</p></li>", re.DOTALL)


def nmk_works(http: Http, name_ko: str) -> list[dict]:
    """작가 칸에 이 이름이 있고, 서화 분류이며, 공공누리 표시와 이미지가 있는 소장품만 남긴다.

    건판(유리 원판 사진)처럼 다른 기관 소장 작품을 찍은 기록물은 분류가 '미디어'라 빠진다.
    """
    ids: list[str] = []
    for start in range(0, 600, 12):
        page = http.c.get(NMK, params={"schM": "list", "searchId": "search", "sq": name_ko, "query": name_ko,
                                       "startCount": start}).text
        found = list(dict.fromkeys(re.findall(r"relicId=(\d+)", page)))
        if not found:
            break
        ids += [i for i in found if i not in ids]
    out = []
    for rid in ids:
        url = f"{NMK}?schM=view&searchId=search&relicId={rid}"
        try:
            h = http.c.get(url).text
        except httpx.HTTPError:
            continue
        meta = {k.strip(): text(v) for k, v in NMK_FIELD.findall(h)}
        lic = re.findall(r"alt='(공공누리[^']*)'", h)
        img = re.findall(r"relic_image/(PS[^'\")]+?\.jpg)", h)
        title = text((re.search(r'<strong class="outveiw-tit">(.*?)</strong>', h, re.DOTALL) or [None, None])[1])
        # 傳(전): 그 작가 작품으로 전해질 뿐 확정되지 않은 것. 'Attributed to' 와 같이 뺀다
        if title.startswith("傳") or "傳" in (meta.get("작가") or "") or "추정" in (meta.get("작가") or ""):
            continue
        if (name_ko not in (meta.get("작가") or "") or not (meta.get("분류") or "").startswith("문화예술 - 서화")
                or not lic or not img or not title):
            continue
        body = re.search(r'view-info-cont2">\s*(.*?)<div class="btn-list', h, re.DOTALL)
        kogl = re.search(r"(\d)유형", lic[0])
        out.append({
            "source": "nmk", "id": rid, "title": title, "date": None, "year": None, "medium": meta.get("재질"),
            "dimensions": meta.get("크기"), "kind": "painting" if "회화" in meta["분류"] else "drawing",
            "classification": meta["분류"], "credit": None, "accession": meta.get("소장품번호"),
            "highlight": bool(meta.get("지정문화유산")), "page_url": url, "api_url": None,
            "image_url": f"https://www.museum.go.kr/relic_image/{img[0]}",
            "image_license": f"공공누리 제{kogl.group(1)}유형 · 국립중앙박물관" if kogl else lic[0],
            "description_ko": text(body.group(1)) if body else None,
            "description_en": None, "description_license": lic[0] if body else None,
            "metadata_ko": meta,
        })
    return out


def partial(path: Path) -> bool:
    """실패 감지 전에 받은 캐시 중 결과가 빈 소장처가 있는 것(속도 제한으로 비었을 수 있다)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    sources = {w["source"] for w in d["works"]}
    return "nmk" not in sources and not d.get("complete") and not all(d["death_years"].values())


def fetch(args: argparse.Namespace) -> int:
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    cands = json.loads(CANDIDATES.read_text(encoding="utf-8"))["candidates"]
    if args.only:
        cands = [c for c in cands if c["slug"] in args.only.split(",")]
    http, nga, met = Http(), Nga(Path(args.nga_dir)), MetCsv(Path(args.met_csv))
    for c in cands:
        path = cache / f"{c['slug']}.json"
        if path.exists() and not args.force and not (args.refetch_partial and partial(path)):
            continue
        http.failures = 0
        if c.get("nmk"):  # 조선 화가: 사망 연도는 소장처에 없어 build 단계에서 백과사전 근거로 넣는다
            works = nmk_works(http, c["nmk"])
            path.write_text(json.dumps({"slug": c["slug"], "names": [c["nmk"]], "death_years": {}, "bios": {},
                                        "works": works}, ensure_ascii=False, indent=1), encoding="utf-8")
            print(c["slug"], len(works), flush=True)
            continue
        names = {norm(n) for n in c["names"]}
        query = c["names"][0].split(" (")[0]
        works, deaths, bios = [], {}, {}
        w, deaths["nga"] = nga.works(names)
        works += w
        w, deaths["aic"], bios["aic"] = aic_works(http, names)
        works += w
        w, deaths["cma"], bios["cma"] = cma_works(http, names, query)
        works += w
        w, deaths["met"] = met.works(names)
        works += w
        if c.get("rijks"):  # 라익스뮤지엄 표기 이름이 있는 작가만(거장 보충용)
            works += rijks_works(http, names | {norm(c["rijks"])}, c["rijks"])
        if http.failures:
            print(c["slug"], f"요청 {http.failures}건 실패 — 저장하지 않음, 다시 실행", flush=True)
            continue
        path.write_text(json.dumps({"slug": c["slug"], "names": c["names"], "death_years": deaths,
                                    "bios": bios, "works": works, "complete": True},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        print(c["slug"], len(works), deaths, flush=True)
    return 0


# ---------------------------------------------------------------- 선택
KIND_RANK = {"painting": 0, "drawing": 1, "print": 2, "other": 3}
SOURCE_RANK = {"nga": 0, "aic": 1, "cma": 2, "rijks": 3, "met": 4, "nmk": 5}  # CORS 허용 IIIF 먼저


def rank(w: dict) -> tuple:
    """소장처 대표작 표시 > 회화·소묘·판화 순 > 해설 있는 것 > CORS 허용 소장처."""
    return (not w["highlight"], KIND_RANK[w["kind"]], not (w.get("description_en") or w.get("description_ko")),
            SOURCE_RANK[w["source"]])


def dedupe(works: list[dict]) -> list[dict]:
    """같은 판화의 다른 인쇄본처럼 제목·연도가 같은 것은 하나만 남긴다."""
    best: dict[tuple, dict] = {}
    for w in works:
        if not w.get("title"):
            continue
        key = (norm(re.sub(r"\(.*?\)", "", w["title"])), w.get("year"))
        if key not in best or rank(w) < rank(best[key]):
            best[key] = w
    # 한 장의 앞뒷면(recto·verso)이 '1940.465'·'1940.465.a'·'1940.465.b'처럼 따로 등록된 경우 한 점만 남긴다
    sheets: dict[tuple, dict] = {}
    for w in best.values():
        key = (w["source"], re.sub(r"\.[ab]$", "", w.get("accession") or "") or w["id"])
        if key not in sheets or (rank(w), w.get("accession") or "") < (rank(sheets[key]), sheets[key].get("accession") or ""):
            sheets[key] = w
    return list(sheets.values())


def pick(works: list[dict], n: int, existing_titles: set[str], http: Http | None = None) -> list[dict]:
    """순위대로 n점. 이미지 주소가 없는 Met 작품은 그때 API로 받고, 이미지가 없으면 건너뛴다."""
    out = []
    for w in sorted((w for w in dedupe(works) if norm(w["title"]) not in existing_titles), key=rank):
        if len(out) == n:
            break
        if not w.get("image_url"):
            w["image_url"] = met_image(http, w) if http else None
            if not w["image_url"]:
                continue
        out.append(w)
    return out


def death_year(d: dict) -> int | None:
    known = [y for y in d["death_years"].values() if y]
    return max(known) if known else None


# 다른 사람이 그 작가의 작품을 보고 그린 것('Study after Bernini's Angel')
COPY_TITLE = re.compile(r"\b(study|copy|studies) after\b", re.IGNORECASE)


def usable(w: dict) -> bool:
    """국립중앙박물관 이미지는 상업 이용·변경이 모두 허용되는 공공누리 제1유형만, 傳(전칭)·추정 작품은 빼고 쓴다."""
    if w["source"] != "nmk":
        return True
    author = (w.get("metadata_ko") or {}).get("작가", "")
    # 작가 칸의 '전 신사임당'은 한글로 쓴 傳이다
    return "제1유형" in (w.get("image_license") or "") and not (w["title"] or "").startswith("傳") and \
        "傳" not in author and "추정" not in author and not re.match(r"\s*전\s", author)


def ulan_id_of(nga: "Nga | None", names: set[str]) -> str | None:
    for p in (nga.people.values() if nga else []):
        if p["ulanid"] and (norm(p["forwarddisplayname"]) in names or norm(p["preferreddisplayname"]) in names):
            return p["ulanid"]
    return None


def ulan_facts(http: Http, ulan: str) -> dict:
    """게티 ULAN(ODC-By) 레코드에서 생몰년·국적·역할·활동지·약전 문장을 뽑는다."""
    d = http.json(f"https://vocab.getty.edu/ulan/{ulan}.json") or {}

    def year(ev: dict | None) -> int | None:
        t = ((ev or {}).get("timespan") or {}).get("begin_of_the_begin") or ""
        return int(t[:5].rstrip("-")) if re.match(r"-?\d{4}", t) else None

    labels = [c.get("_label") for c in d.get("classified_as", [])]
    nationality = [c["_label"] for c in d.get("classified_as", [])
                   if any(x.get("_label") == "nationality" for x in c.get("classified_as", []))]
    roles = [c["_label"] for c in d.get("classified_as", [])
             if any(x.get("_label") == "roles" for x in c.get("classified_as", []))]
    places = [p.get("_label") for a in d.get("carried_out", []) for p in a.get("took_place_at", [])]
    bio = [r.get("content") for r in d.get("referred_to_by", [])
           if any("biograph" in (x.get("_label") or "") or "description" in (x.get("_label") or "")
                  for x in r.get("classified_as", []))]
    born_at = [p.get("_label") for p in (d.get("born") or {}).get("took_place_at", [])]
    died_at = [p.get("_label") for p in (d.get("died") or {}).get("took_place_at", [])]
    return {"ulan_url": f"http://vocab.getty.edu/page/ulan/{ulan}", "label": d.get("_label"),
            "birth_year": year(d.get("born")), "death_year": year(d.get("died")), "born_at": born_at,
            "died_at": died_at, "nationality": nationality, "roles": roles, "active_places": places,
            "biography": bio, "gender": [x for x in labels if x in ("male", "female")]}


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", norm(s))[:80].strip("-")


def assign_slugs(works: list[dict], artist: str, taken: set[str]) -> None:
    for w in works:
        if w["source"] == "nmk":
            base = f"{artist}-{w['id']}"
        else:
            base = slugify(w["title"]) or f"{artist}-{w['source']}-{w['id']}"
        slug = base
        for extra in (artist.split("-")[-1], f"{artist.split('-')[-1]}-{w['source']}-{w['id']}"):
            if slug not in taken:
                break
            slug = f"{base}-{extra}"
        taken.add(slug)
        w["slug"] = slug


def select(args: argparse.Namespace) -> int:
    """작가 100명(기존 포함)을 고르고 작가마다 30점을 골라 data/raw/_open-access/ 에 쓴다."""
    cache = Path(args.cache)
    processed = [json.loads(x) for x in (ROOT / "data" / "processed" / "artworks.jsonl").read_text(
        encoding="utf-8").splitlines()]
    have: dict[str, set[str]] = {}
    for r in processed:
        have.setdefault(r["artist_slug"], set()).add(norm(r.get("title_en")))
    taken = {r["slug"] for r in processed}
    http, nga = Http(), (Nga(Path(args.nga_dir)) if args.nga_dir else None)
    rows, chosen_new = [], 0
    target_new = args.total - len(have)
    out_dir = OA / "works"
    out_dir.mkdir(parents=True, exist_ok=True)
    only = set(args.only.split(",")) if args.only else None
    for c in json.loads(CANDIDATES.read_text(encoding="utf-8"))["candidates"]:
        path = cache / f"{c['slug']}.json"
        if not path.exists() or (only and c["slug"] not in only):
            continue
        d = json.loads(path.read_text(encoding="utf-8"))
        # AIC 이미지는 외부 사이트에서 막혀 고르지 않는다. 이미 고른 AIC 작품은 find_aic_commons 로 Commons 파일을 쓴다
        uniq = dedupe([w for w in d["works"] if usable(w) and w["source"] != "aic"
                       and not (c.get("no_prints") and w["kind"] == "print")
                       and not COPY_TITLE.search(w.get("title") or "")])
        # 조선 화가(nmk)는 모두 1920년 이전에 죽었다. 정확한 생몰년은 한국민족문화대백과 근거로 따로 넣는다
        death = c.get("death_year") or death_year(d) or (1920 if c.get("nmk") else None)
        existing = c.get("existing") and c["slug"] in have
        need = max(0, PER_ARTIST - sum(1 for r in processed if r["artist_slug"] == c["slug"])) if existing else PER_ARTIST
        if master := c.get("master") and not existing:
            need = min(PER_ARTIST, len(uniq))  # 거장은 30점이 안 돼도 공개 작품 전부를 넣는다(사용자 결정 2026-12-23)
        ok = bool(death is not None and death <= MAX_DEATH_YEAR and len(uniq) >= need and (need > 0 or existing))
        row = {"slug": c["slug"], "death_year": death, "unique_public_domain_works": len(uniq),
               **{k: sum(w["kind"] == k for w in uniq) for k in KIND_RANK},
               "highlights": sum(w["highlight"] for w in uniq), "eligible": ok,
               "status": "existing" if existing else None}
        if ok and (existing or master or chosen_new < target_new) and need:
            works = pick(uniq, need, have.get(c["slug"], set()), http)
            assign_slugs(works, c["slug"], taken)
            ulan = None if c.get("nmk") else ulan_id_of(nga, {norm(n) for n in c["names"]})
            facts = ulan_facts(http, ulan) if ulan else None
            (out_dir / f"{c['slug']}.json").write_text(json.dumps({
                "slug": c["slug"], "names": d["names"], "existing": bool(existing), "death_year": death,
                "ulan": facts, "institution_bios": {k: v for k, v in d["bios"].items() if v},
                "works": works}, ensure_ascii=False, indent=1), encoding="utf-8")
            row["status"] = "existing-topup" if existing else "master" if master else "selected"
            row["picked"] = len(works)
            chosen_new += not (existing or master)
        elif not row["status"]:
            row["status"] = "not-eligible" if not ok else "over-limit"
        rows.append(row)
    if only:  # 지정한 작가만 다시 골랐다: 나머지 작가의 선정 기록은 그대로 둔다
        new = {r["slug"]: r for r in rows}
        old = json.loads((OA / "selection.json").read_text(encoding="utf-8"))["artists"]
        rows = [new.pop(r["slug"], r) for r in old] + list(new.values())
    (OA / "selection.json").write_text(json.dumps({
        "_comment": "작가별 퍼블릭 도메인 작품 수(중복 인쇄본 제거 후)와 선정 결과. scripts.collect_open_access select 가 만든다.",
        "total_target": args.total, "artists": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"신규 선정 {chosen_new}명 (목표 {target_new}), 후보 {len(rows)}명")
    return 0


COLLECTION = {"nga": "National Gallery of Art, Washington, D.C.", "aic": "시카고 미술관", "cma": "클리블랜드 미술관",
              "met": "The Metropolitan Museum of Art, New York", "nmk": "국립중앙박물관", "rijks": "Rijksmuseum, Amsterdam"}
SOURCE_NAME = {"nga": "워싱턴 내셔널 갤러리", "aic": "시카고 미술관", "cma": "클리블랜드 미술관",
               "met": "메트로폴리탄 미술관", "nmk": "국립중앙박물관", "rijks": "라익스뮤지엄"}
USAGE_TERMS = {
    "nga": "https://www.nga.gov/open-access-images.html",
    "aic": "https://www.artic.edu/open-access/open-access-images",
    "cma": "https://www.clevelandart.org/open-access",
    "met": "https://www.metmuseum.org/hubs/open-access",
    "nmk": "https://www.kogl.or.kr/info/licenseType1.do",
    "rijks": "https://www.rijksmuseum.nl/en/research/conduct-research/data/policy",
}


def short_dimensions(d: str | None) -> str | None:
    """DB 열은 100자다. 액자 포함 치수 대신 작품 치수(cm)를 남긴다."""
    if not d:
        return None
    if m := re.search(r"(?:unframed|overall|image|sheet)[^:]*:\s*([^;]+)", d, re.IGNORECASE):
        d = m.group(1)
    if m := re.search(r"\(([^()]*cm)\)", d):
        d = m.group(1)
    d = re.sub(r"\s+", " ", d).strip(" ;,")
    return d if len(d) <= 100 else d[:99].rstrip() + "…"


# 국립중앙박물관 재질 분류 표기('사직 - 견')를 읽기 쉬운 말로 바꾼다
NMK_MEDIUM = {"지": "종이", "지 - 기타": "종이", "사직 - 견": "비단", "사직 - 마": "마직", "사직 - 기타": "직물"}


def card(w: dict, artist: str, movement: str, ko: dict, featured: bool) -> dict:
    if w["source"] == "nmk" and w.get("medium") in NMK_MEDIUM:
        w = {**w, "medium": NMK_MEDIUM[w["medium"]]}
    return {
        "slug": w["slug"], "artist_slug": artist, "movement_slug": movement,
        "title": ko["title"][:255], "title_en": None if w["source"] == "nmk" else (w["title"] or "")[:255],
        "year_label": (w.get("date") or "")[:50] or None, "year_start": w.get("year"),
        "medium": (w.get("medium") or "")[:255] or None, "dimensions": short_dimensions(w.get("dimensions")),
        "collection": COLLECTION[w["source"]], "description": ko.get("description"),
        "image_url": w["image_url"], "image_source_url": w["page_url"], "image_license": w["image_license"][:100],
        "is_featured": featured,
        # 감사용 (DB에는 들어가지 않는다)
        "object_number": w.get("accession"), "image_api_url": w.get("api_url"),
        "usage_terms_url": USAGE_TERMS[w["source"]], "credit_line": w.get("credit"),
        "description_basis": ({"source_url": w["page_url"], "license": w.get("description_license")}
                              if ko.get("description") else None),
    }


def build(args: argparse.Namespace) -> int:
    """works/·ko/ 와 movements.json 을 합쳐 작가 폴더와 매핑 파일을 쓴다."""
    moves = json.loads((OA / "movements.json").read_text(encoding="utf-8"))
    catalog_path = ROOT / "data" / "mappings" / "catalog.json"
    aliases_path = ROOT / "data" / "mappings" / "artist_aliases.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    aliases = json.loads(aliases_path.read_text(encoding="utf-8"))
    have = {m["slug"] for m in catalog["movements"]}
    catalog["movements"] += [m for m in moves["movements"] if m["slug"] not in have]
    missing = []
    for path in sorted((OA / "works").glob("*.json")):
        sel = json.loads(path.read_text(encoding="utf-8"))
        slug = sel["slug"]
        ko_path = OA / "ko" / f"{slug}.json"
        if not ko_path.exists():
            missing.append(slug)
            continue
        ko = json.loads(ko_path.read_text(encoding="utf-8"))
        absent = [w["slug"] for w in sel["works"] if w["slug"] not in ko["artworks"]]
        if absent:
            raise SystemExit(f"{slug}: 한국어 제목 없는 작품 {absent[:3]}")
        folder = ROOT / "data" / "raw" / slug
        folder.mkdir(exist_ok=True)
        movement = moves["artist_movement"].get(slug)
        highlights = [w["slug"] for w in sel["works"] if w["highlight"]][:3] or [sel["works"][0]["slug"]]
        if sel["existing"]:
            # 기존 작가는 사조를 바꾸지 않는다. 비워 두면 전처리가 작가의 사조로 채운다
            artworks = [card(w, slug, None, ko["artworks"][w["slug"]], False) for w in sel["works"]]
            (folder / "open_access_artworks.json").write_text(json.dumps({
                "_comment": "공개 소장처 보충 작품(카드만). scripts.collect_open_access build 가 만든다.",
                "collected_at": args.date, "artworks": artworks}, ensure_ascii=False, indent=1), encoding="utf-8")
            continue
        if not movement:
            raise SystemExit(f"{slug}: movements.json artist_movement 에 사조가 없음")
        u = sel.get("ulan") or {}
        # 이름으로 찾은 ULAN이 동명이인일 수 있다(과르디·토머스 콜·히로시게에서 확인). 사망 연도가 소장처와 다르면 버린다
        if u and (u.get("death_year") is None or abs(u["death_year"] - sel["death_year"]) > 2):
            u = {}
        dataset = {
            "schema_version": "0.2-draft",
            "record_status": "draft_requires_human_review",
            "collected_at": args.date,
            "scope_note": "공개 소장처(CC0·공공누리 제1유형) 작품 카드와 작가 소개. 작품 정보·이미지는 소장처 원문, "
                          "한국어 제목·소개는 출처 자료를 근거로 Claude가 쓴 초안이다. 작품 해설 문서는 아직 없다.",
            "default_content_rights": {
                "applies_to": ["artist.summary", "artworks[].title", "artworks[].description", "documents[].content"],
                "license": "직접 작성한 한국어 글. 소장처 원문·이미지 이용 조건은 작품별 image_license·usage_terms_url",
            },
            "sources": {"ulan": u.get("ulan_url"), "institution_bios": sorted(sel.get("institution_bios") or {})},
            "artist": {
                "slug": slug, "name": ko["name"], "name_en": ko["name_en"],
                # 한국어 파일 값이 기준이다(에이전트가 ULAN 오류를 고친 값, 생몰 미상이면 null)
                "birth_year": ko.get("birth_year"),
                "death_year": ko.get("death_year"),
                "nationality": ko.get("nationality"), "movement_slug": movement, "summary": ko["summary"],
                "portrait_url": None,
            },
            "artworks": [card(w, slug, movement, ko["artworks"][w["slug"]], w["slug"] in highlights)
                         for w in sel["works"]],
            "documents": [{
                "document_key": "bio", "doc_type": "artist_bio", "title": ko["bio"]["title"],
                "content": ko["bio"]["content"], "artist_slugs": [slug], "artwork_slug": None,
                "source_url": ko["bio"]["source_url"], "source_name": ko["bio"]["source_name"],
                "license": "직접 작성한 한국어 소개. 기관 원문 복제 아님; 게시 전 사실 검수 필요",
                "review_status": None,
            }],
        }
        (folder / "dataset.json").write_text(json.dumps(dataset, ensure_ascii=False, indent=1), encoding="utf-8")
        aliases["artists"][slug] = {"name": ko["name"], "aliases": ko["aliases"], "confusable": ko.get("confusable", [])}
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    aliases_path.write_text(json.dumps(aliases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"작가 폴더를 썼다. 한국어 글이 없는 작가 {len(missing)}명: {missing}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--nga-dir", required=True)
    f.add_argument("--met-csv", required=True, help="MetObjects.csv (github.com/metmuseum/openaccess)")
    f.add_argument("--cache", required=True)
    f.add_argument("--only")
    f.add_argument("--force", action="store_true")
    f.add_argument("--refetch-partial", action="store_true", help="빈 소장처가 있는 예전 캐시를 다시 받는다")
    s = sub.add_parser("select")
    s.add_argument("--cache", required=True)
    s.add_argument("--nga-dir", help="게티 ULAN 번호를 찾는 데 쓴다")
    s.add_argument("--total", type=int, default=100, help="기존 작가를 포함한 전체 작가 수")
    s.add_argument("--only", help="이 작가들만 다시 고른다(쉼표 구분). 다른 작가의 works/ 와 선정 기록은 두고 합친다")
    b = sub.add_parser("build")
    b.add_argument("--date", required=True, help="수집일 (YYYY-MM-DD)")
    args = p.parse_args(argv)
    return {"fetch": fetch, "select": select, "build": build}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
