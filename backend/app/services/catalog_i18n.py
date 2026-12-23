"""영어 화면용 메타 변환 (연도·재료·국적·소장처)과 번역 텍스트 선택.

DB·`data/`의 원문은 바꾸지 않고, `lang=en` 응답을 만들 때만 쓴다.
표에 없는 값은 원문 그대로 둔다. 새 데이터가 들어와 한국어가 남는 것은
`tests/test_catalog_i18n.py::test_every_current_value_has_english`가 잡는다.
영어 표기는 미술관 관례를 따랐지만 사용자 검수 전이다.
"""

import re

from app.i18n import Lang
from app.services.museum_names import museum_of


def pick(ko: str | None, en: str | None, lang: Lang) -> tuple[str | None, Lang]:
    """`lang`이 영어이고 영어 값이 있으면 (영어, "en"), 아니면 (한국어, "ko")."""
    if lang == "en" and en:
        return en, "en"
    return ko, "ko"


def _ordinal(n: int) -> str:
    suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


_YEAR_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(\d{4})년대 말–(\d{4})년대 초"), r"late \1s–early \2s"),
    (re.compile(r"(\d{4})년대 후반"), r"late \1s"),
    (re.compile(r"(\d{4})년 이후"), r"after \1"),
    (re.compile(r"(\d{4})년 주문"), r"commissioned in \1"),
    (re.compile(r"(\d{4}(?:–\d{4})?)년경"), r"c. \1"),
    (re.compile(r"(\d{4})년 무렵"), r"c. \1"),
    (re.compile(r"약\s*(\d{4}(?:–\d{4})?)"), r"c. \1"),
    (re.compile(r"(\d{4})년"), r"\1"),
    (re.compile(r"(\d{4})\s*-\s*(\d{4})"), r"\1–\2"),
    (re.compile(r"\(화풍 추정\)"), "(estimated from style)"),
    (re.compile(r"\(더 늦을 수 있음\)"), "(possibly later)"),
    (re.compile(r" 또는 "), " or "),
)


def year_label_en(label: str | None) -> str | None:
    if not label:
        return label
    century = re.fullmatch(r"(\d{1,2})세기", label.strip())
    if century:
        return f"{_ordinal(int(century.group(1)))} century"
    for pattern, replacement in _YEAR_RULES:
        label = pattern.sub(replacement, label)
    return label


_MEDIUM_EN = {
    "종이에 수묵담채": "Ink and light color on paper",
    "캔버스에 유채": "Oil on canvas",
    "비단에 채색": "Color on silk",
    "종이": "Paper",
    "비단에 수묵담채": "Ink and light color on silk",
    "황마에 유채": "Oil on jute",
    "비단": "Silk",
    "종이에 수묵": "Ink on paper",
    "목판에 유채": "Oil on wood panel",
    "황마천에 유채": "Oil on jute cloth",
    "나무판에 유채": "Oil on wood panel",
    "삼베 캔버스에 유채": "Oil on hemp canvas",
    "비단에 담채": "Light color on silk",
    "마직": "Hemp or ramie cloth",
    "직물": "Textile",
}


def medium_en(medium: str | None) -> str | None:
    return _MEDIUM_EN.get(medium, medium) if medium else medium


# 서버 문구·화면에서 나라 이름으로 쓰는 값이라 형용사가 아니라 국가명으로 둔다.
_NATIONALITY_EN = {
    "체코": "Czechia",
    "러시아": "Russia",
    "그리스": "Greece",
    "프랑스": "France",
    "오스트리아": "Austria",
    "네덜란드": "Netherlands",
    "이탈리아": "Italy",
    "조선": "Joseon (Korea)",
    "독일": "Germany",
    "미국": "United States",
    "영국": "United Kingdom",
    "일본": "Japan",
    "스페인": "Spain",
    "스위스": "Switzerland",
    "스웨덴": "Sweden",
    "노르웨이": "Norway",
    "플랑드르": "Flanders",
    "보헤미아": "Bohemia",
}


def nationality_en(nationality: str | None) -> str | None:
    return _NATIONALITY_EN.get(nationality, nationality) if nationality else nationality


# 한국 기관과, 소유자·대여·위치가 붙은 원문. 소장처는 숨기거나 줄이지 않는다(DECISIONS 2026-12-03).
_COLLECTION_EN = {
    "국립중앙박물관": "National Museum of Korea",
    "간송미술관": "Kansong Art Museum",
    "리움미술관": "Leeum Museum of Art",
    "동아대학교 석당박물관": "Dong-A University Seokdang Museum",
    "이화여자대학교박물관": "Ewha Womans University Museum",
    "개인 소장 (대전광역시 서구)": "Private collection (Seo-gu, Daejeon)",
    "갈레리에 디탈리아 (나폴리, 인테사 산파올로 소장)": "Gallerie d'Italia, Naples (Intesa Sanpaolo collection)",
    "개인 소장 (내셔널 갤러리 런던 대여)": "Private collection (on loan to the National Gallery, London)",
    "바르베리니 코르시니 국립미술관 (로마, 바르베리니 궁)": (
        "Gallerie Nazionali di Arte Antica, Palazzo Barberini, Rome"
    ),
    "산 루이지 데이 프란체시 성당 콘타렐리 예배당 (로마)": "Contarelli Chapel, San Luigi dei Francesi, Rome",
    "산타 마리아 델 포폴로 성당 체라시 예배당 (로마, 종교건물기금 FEC 소유)": (
        "Cerasi Chapel, Santa Maria del Popolo, Rome (owned by the Fondo Edifici di Culto, FEC)"
    ),
    "상수시 회화관 (포츠담, 프로이센 궁전·정원 재단)": (
        "Bildergalerie Sanssouci, Potsdam (Foundation Prussian Palaces and Gardens)"
    ),
    "성 요한 대성당 기도실 (몰타 발레타)": "Oratory of St John's Co-Cathedral, Valletta, Malta",
    "아일랜드 국립미술관 (더블린, 예수회 대여)": "National Gallery of Ireland, Dublin (on loan from the Jesuits)",
    "케네스 C. 그리핀 컬렉션 (내셔널 갤러리 런던 대여)": (
        "Kenneth C. Griffin Collection (on loan to the National Gallery, London)"
    ),
    "테이트 (내셔널 갤러리 런던 대여)": "Tate (on loan to the National Gallery, London)",
    "피오 몬테 델라 미세리코르디아 (나폴리)": "Pio Monte della Misericordia, Naples",
}


def collection_en(raw: str | None) -> str | None:
    if not raw:
        return raw
    if raw in _COLLECTION_EN:
        return _COLLECTION_EN[raw]
    name, original = museum_of(raw)
    # 이름이 바뀌었다면 같은 기관의 다른 표기(위치만 붙은 것 포함)를 합친 경우라 원어 이름으로 충분하다.
    # 이름이 그대로여도 괄호가 없으면 정식 이름 자체다(레오폴트 미술관 등). 괄호가 붙은 원문은
    # 소유자·대여 정보를 줄이면 안 되므로 위 표에 직접 적는다.
    return original if original and (name != raw or "(" not in raw) else raw
