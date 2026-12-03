"""소장처 원문을 미술관 버튼용 이름(한글 + 원어)으로 묶는다.

작품 상세의 소장처 원문(`Artwork.collection`)은 바꾸지 않는다. 여기서는
같은 기관이 다른 표기로 나뉜 것만 한 이름으로 합치고 원어 이름을 붙인다.
소유자·대여 표기가 붙은 원문은 합치지 않고 그대로 버튼 이름이 된다.
"""

# (한글 이름, 원어 이름, 같은 기관의 원문 표기들). 표기를 비우면 한글 이름이 곧 원문이다.
_MUSEUMS: list[tuple[str, str | None, tuple[str, ...]]] = [
    ("런던 내셔널 갤러리", "The National Gallery, London", ("런던 내셔널 갤러리", "내셔널 갤러리 (런던)")),
    ("반 고흐 미술관", "Van Gogh Museum", ("반 고흐 미술관", "Van Gogh Museum, Amsterdam")),
    ("시카고 미술관", "Art Institute of Chicago", ("시카고 미술관", "Art Institute of Chicago")),
    ("코톨드 갤러리", "The Courtauld Gallery", ("코톨드 갤러리 (런던)", "The Courtauld Gallery, London")),
    ("클리블랜드 미술관", "Cleveland Museum of Art", ("클리블랜드 미술관", "클리블랜드 미술관 (클리블랜드)")),
    ("메트로폴리탄 미술관", "The Metropolitan Museum of Art", ("The Metropolitan Museum of Art, New York",)),
    ("워싱턴 내셔널 갤러리", "National Gallery of Art", ("National Gallery of Art, Washington, D.C.",)),
    ("오르세 미술관", "Musée d'Orsay", ("Musée d'Orsay, Paris",)),
    ("버펄로 AKG 미술관", "Buffalo AKG Art Museum", ("Buffalo AKG Art Museum, Buffalo",)),
    ("뉴욕 현대미술관", "The Museum of Modern Art", ("The Museum of Modern Art, New York",)),
    ("스코틀랜드 국립미술관", "National Galleries of Scotland", ("National Galleries of Scotland, Edinburgh",)),
    ("보스턴 미술관", "Museum of Fine Arts, Boston", ("Museum of Fine Arts, Boston",)),
    ("개인 소장", "Private collection", ("Private collection",)),
    ("반스 재단", "Barnes Foundation", ("반스 재단 (필라델피아)",)),
    ("보르게세 미술관", "Galleria Borghese", ("보르게세 미술관 (로마)",)),
    ("우피치 미술관", "Galleria degli Uffizi", ("우피치 미술관 (피렌체)",)),
    ("루브르 박물관", "Musée du Louvre", ("루브르 박물관 (파리)",)),
    ("암브로시아나 미술관", "Pinacoteca Ambrosiana", ("암브로시아나 미술관 (밀라노)",)),
    ("티센보르네미사 국립미술관", "Museo Nacional Thyssen-Bornemisza", ("티센보르네미사 국립미술관 (마드리드)",)),
    ("브레라 미술관", "Pinacoteca di Brera", ("브레라 미술관 (밀라노)",)),
    ("레오폴트 미술관", "Leopold Museum", ()),
    ("벨베데레 미술관", "Österreichische Galerie Belvedere", ()),
    ("암스테르담 국립미술관", "Rijksmuseum", ()),
    ("마르모탕 모네 미술관", "Musée Marmottan Monet", ()),
    ("베를린 국립박물관 회화관", "Gemäldegalerie, Staatliche Museen zu Berlin", ()),
    ("J. 폴 게티 미술관", "J. Paul Getty Museum", ()),
    ("슈테델 미술관", "Städel Museum", ()),
    ("바티칸 박물관 회화관", "Pinacoteca Vaticana", ()),
    ("로스앤젤레스 카운티 미술관", "Los Angeles County Museum of Art", ()),
    # 아래는 소유자·대여·위치가 붙은 원문이라 이름을 줄이지 않고 원어만 붙인다.
    ("개인 소장 (내셔널 갤러리 런던 대여)", "Private collection", ()),
    ("테이트 (내셔널 갤러리 런던 대여)", "Tate", ()),
    ("케네스 C. 그리핀 컬렉션 (내셔널 갤러리 런던 대여)", "Kenneth C. Griffin Collection", ()),
    ("아일랜드 국립미술관 (더블린, 예수회 대여)", "National Gallery of Ireland", ()),
    ("성 요한 대성당 기도실 (몰타 발레타)", "Oratory of St John's Co-Cathedral, Valletta", ()),
    ("산 루이지 데이 프란체시 성당 콘타렐리 예배당 (로마)", "Cappella Contarelli, San Luigi dei Francesi", ()),
    (
        "산타 마리아 델 포폴로 성당 체라시 예배당 (로마, 종교건물기금 FEC 소유)",
        "Cappella Cerasi, Santa Maria del Popolo",
        (),
    ),
    (
        "바르베리니 코르시니 국립미술관 (로마, 바르베리니 궁)",
        "Gallerie Nazionali di Arte Antica, Palazzo Barberini",
        (),
    ),
    ("상수시 회화관 (포츠담, 프로이센 궁전·정원 재단)", "Bildergalerie Sanssouci", ()),
    ("갈레리에 디탈리아 (나폴리, 인테사 산파올로 소장)", "Gallerie d'Italia, Napoli", ()),
    ("피오 몬테 델라 미세리코르디아 (나폴리)", "Pio Monte della Misericordia", ()),
]

_BY_RAW: dict[str, tuple[str, str | None]] = {
    raw: (name, original) for name, original, raws in _MUSEUMS for raw in raws or (name,)
}
_RAWS_BY_NAME: dict[str, tuple[str, ...]] = {
    name: raws or (name,) for name, _, raws in _MUSEUMS
}


def museum_of(collection: str) -> tuple[str, str | None]:
    """원문 소장처의 (버튼 이름, 원어 이름). 대응표에 없으면 원문 그대로, 원어 없음."""
    return _BY_RAW.get(collection, (collection, None))


def collections_of(name: str) -> tuple[str, ...]:
    """버튼 이름에 해당하는 원문 소장처들. 대응표에 없으면 이름 자체가 원문이다."""
    return _RAWS_BY_NAME.get(name, (name,))
