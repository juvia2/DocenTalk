# 작가 데이터 수집 안내

이 문서는 수집자(또는 수집을 맡은 AI)가 그대로 따라 하면 되는 작업 지시서입니다. 결과물은 `data/raw/<작가 slug>/` 폴더 하나이고, 전처리(`backend/scripts/preprocess.py`)가 추가 코드 없이 바로 읽을 수 있어야 합니다.

참고할 완성 예시:

- `data/raw/gustav-klimt/`, `data/raw/egon-schiele/`: 작품 해설 md + `sources.json`, 주제 문서(`technique.md`, `landscape.md`, `context.md`) 예시

---

## 1. 대상 작가와 slug

slug는 아래 값을 **바꾸지 말고** 그대로 씁니다. 별칭 목록(`data/mappings/artist_aliases.json`)과 이미 연결되어 있습니다.

| 작가 | 작가 slug (= 폴더 이름) | 사조 slug (`movement_slug`) | 사조 이름 |
| --- | --- | --- | --- |
| 구스타프 클림트 | `gustav-klimt` | `vienna-secession` | 빈 분리파 |
| 에곤 실레 | `egon-schiele` | `expressionism` | 표현주의 |
| 김홍도 | `kim-hong-do` | `joseon-late-painting` | 조선 후기 회화 |
| 정선 | `jeong-seon` | `joseon-late-painting` | 조선 후기 회화 |

사조는 수집 담당이 아니라 전처리 담당(A)이 `data/mappings/catalog.json`에 추가합니다. 수집 쪽에서는 위 slug만 적어 주세요.

---

## 2. 결과물 폴더 구성

```text
data/raw/gustav-klimt/
├── bio.md                    필수. 작가 생애 (한국어 위키백과 본문)
├── bio.en.md                 선택. 영어 위키백과 본문 (한국어판이 짧을 때)
├── the-kiss.md               작품 해설. 작품 하나에 파일 하나
├── the-kiss.en.md            선택. 같은 작품의 영어 문서
├── ...
├── people.md                 선택. 주변 인물
├── places.md                 선택. 활동한 장소
├── technique.md              선택. 작품 세계와 기법
├── influence.md              선택. 영향 관계
├── timeline.json             선택. 생애 연표 (6절)
└── sources.json              필수. 위 md 파일마다 항목 하나 (4절)
```

### 분량

- 생애 문서(`bio.md`) 1개 이상
- 작품 해설 **15~30점**. 기존 작가는 모네 30점, 세잔 25점, 렘브란트·카라바조 27점입니다.
- 대표작은 반드시 넣습니다 (예: 클림트 『키스』, 실레 『자화상』, 김홍도 『씨름』·『서당』, 정선 『인왕제색도』·『금강전도』).

---

## 3. md 파일 규칙

1. **본문은 원문을 복사한 그대로 둡니다.** 위키 문법(`== 제목 ==`), 각주 표식(`[1]`, `[편집]`), "같이 보기·각주·외부 링크" 섹션도 지우지 마세요. 정리는 전처리가 합니다.
2. 요약하거나 다시 쓰지 않습니다. 답변의 근거로 원문을 그대로 보여 주기 때문입니다.
3. 파일 맨 위에 제목이나 메타데이터(front matter)를 붙이지 않습니다. 본문만 넣습니다. 메타데이터는 모두 `sources.json`에 적습니다.
4. 파일 이름 규칙
   - 작품 해설: `<작품 slug>.md`
   - 영어 원문: 이름 뒤에 `.en`을 붙입니다 (`bio.en.md`, `the-kiss.en.md`). 한국어 번역은 A가 `scripts.translate`로 만들므로 `.ko.md`는 만들지 않습니다.
5. 본문이 200자보다 짧으면 경고가 나옵니다. 한국어판이 너무 짧으면 영어판(`.en.md`)도 같이 넣어 주세요.
6. 인코딩은 UTF-8로 저장합니다.

### 작품 slug 규칙

- 영문 소문자, 숫자, 하이픈만 씁니다 (`^[a-z0-9]+(-[a-z0-9]+)*$`).
- 서양화는 영어 제목으로 씁니다: 『키스』 → `the-kiss`, 『아델레 블로흐바우어의 초상 I』 → `portrait-of-adele-bloch-bauer-i`
- 한국화는 국어의 로마자 표기법으로 씁니다: 『인왕제색도』 → `inwangjesaekdo`, 『씨름』 → `ssireum`, 『금강전도』 → `geumgang-jeondo`
- **작품 slug는 모든 작가를 통틀어 겹치면 안 됩니다.** 흔한 제목(`self-portrait`, `portrait-of-a-woman`, `landscape`)은 작가나 연도를 붙여 구분합니다: `self-portrait-with-physalis`, `schiele-self-portrait-1912`

---

## 4. `sources.json` 형식

최상위는 객체이고, **키는 md 파일 이름**, 값은 그 파일의 정보입니다. 폴더 안의 모든 md 파일에 항목이 있어야 합니다.

### 4-1. 공통 필드

| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `doc_type` | 필수 | `artist_bio` (생애·인물·장소·기법·영향) 또는 `artwork_commentary` (작품 해설) |
| `title` | 필수 | 한국어 제목. 생애는 `<작가>의 생애`, 작품은 `<작품명> 해설`, 영어 문서는 끝에 ` (영문)` |
| `artist_slugs` | 필수 | `artist_bio`면 `["<작가 slug>"]`, `artwork_commentary`면 `null` |
| `artwork_slug` | 필수 | `artwork_commentary`면 작품 slug, 아니면 `null` |
| `source_url` | **필수** | 원문 주소. **없으면 적재하지 않습니다** |
| `source_name` | 필수 | `위키백과`, `Wikipedia (영문)`, `국립중앙박물관` 등 |
| `license` | 필수 | 본문 이용 조건. 위키백과는 `CC BY-SA 4.0` |
| `collected_at` | 필수 | 수집일 `YYYY-MM-DD` |
| `lang` | 필수 | `ko` 또는 `en` |
| `image_url` | 권장 | 대표 이미지 주소 (5절) |
| `image_license` | 권장 | 이미지 이용 조건 (5절) |
| `needs_review` | 필수 | 원문을 그대로 복사했으면 `false`, 직접 쓰거나 고친 글이면 `true` |
| `topic` | 선택 | `artist_bio`의 성격: `생애 전체`, `주변 인물`, `작품 세계`, `장소`, `영향`, `기법` |
| `artist` | 권장 | `bio.md` 항목에만 넣는 작가 정보 묶음 (4-2) |
| `artwork` | 권장 | 작품 해설 항목에 넣는 작품 카드 정보 묶음 (4-3) |

### 4-2. `artist` 묶음 (`bio.md` 항목에 한 번)

```json
"artist": {
  "slug": "gustav-klimt",
  "name": "구스타프 클림트",
  "name_en": "Gustav Klimt",
  "movement_slug": "vienna-secession",
  "birth_year": 1862,
  "death_year": 1918,
  "nationality": "오스트리아",
  "wikidata": "https://www.wikidata.org/wiki/Q34661"
}
```

### 4-3. `artwork` 묶음 (작품 해설 항목마다)

| 필드 | 설명 | 예 |
| --- | --- | --- |
| `slug` | `artwork_slug`와 같은 값 | `the-kiss` |
| `artist_slug` | 작가 slug | `gustav-klimt` |
| `movement_slug` | 작가와 같으면 생략 가능 | `vienna-secession` |
| `title` | 한국어 작품명 (『』 없이) | `키스` |
| `title_en` | 영어 작품명 | `The Kiss` |
| `year_label` | 화면용 연도 표기 | `1907–1908` |
| `year_start` | 정렬용 숫자. 확실하지 않으면 `null` | `1907` |
| `medium` | 재료 | `캔버스에 유채, 금박` / `종이에 수묵담채` |
| `dimensions` | 크기 | `180 × 180 cm` |
| `collection` | 소장처 | `벨베데레 궁전 오스트리아 미술관` |
| `image_source_url` | 이미지 이용 조건을 확인할 수 있는 페이지 | `https://commons.wikimedia.org/wiki/File:...` |
| `wikidata` | 위키데이터 항목 주소 | `https://www.wikidata.org/wiki/Q...` |
| `is_featured` | 대표작이면 `true` | `true` |

연도 표기 규칙:

| 경우 | `year_label` | `year_start` |
| --- | --- | --- |
| 단일 연도 | `1907` | 1907 |
| 추정 | `c. 1790` 또는 `1790년경` | 1790 |
| 기간 | `1907–1908` | 1907 |
| 정할 수 없음 (화첩, 연작) | `18세기 후반` | null |

**값은 원문 본문, 위키데이터, 소장 기관 페이지에서 확인한 것만 넣습니다. 확인할 수 없으면 `null`로 둡니다. 추정해서 채우지 마세요.**

### 4-4. 전체 예시

```json
{
  "bio.md": {
    "doc_type": "artist_bio",
    "title": "구스타프 클림트의 생애",
    "artist_slugs": ["gustav-klimt"],
    "artwork_slug": null,
    "source_url": "https://ko.wikipedia.org/wiki/%EA%B5%AC%EC%8A%A4%ED%83%80%ED%94%84_%ED%81%B4%EB%A6%BC%ED%8A%B8",
    "source_name": "위키백과",
    "license": "CC BY-SA 4.0",
    "collected_at": "2026-10-11",
    "lang": "ko",
    "image_url": "https://commons.wikimedia.org/wiki/Special:FilePath/Klimt.jpg",
    "image_license": "Public domain",
    "needs_review": false,
    "artist": {
      "slug": "gustav-klimt",
      "name": "구스타프 클림트",
      "name_en": "Gustav Klimt",
      "movement_slug": "vienna-secession",
      "birth_year": 1862,
      "death_year": 1918,
      "nationality": "오스트리아",
      "wikidata": "https://www.wikidata.org/wiki/Q34661"
    }
  },
  "the-kiss.md": {
    "doc_type": "artwork_commentary",
    "title": "키스 해설",
    "artist_slugs": null,
    "artwork_slug": "the-kiss",
    "source_url": "https://ko.wikipedia.org/wiki/...",
    "source_name": "위키백과",
    "license": "CC BY-SA 4.0",
    "collected_at": "2026-10-11",
    "lang": "ko",
    "image_url": "https://commons.wikimedia.org/wiki/Special:FilePath/...",
    "image_license": "Public domain",
    "needs_review": false,
    "artwork": {
      "slug": "the-kiss",
      "artist_slug": "gustav-klimt",
      "title": "키스",
      "title_en": "The Kiss",
      "year_label": "1907–1908",
      "year_start": 1907,
      "medium": "캔버스에 유채, 금박",
      "dimensions": "180 × 180 cm",
      "collection": "벨베데레 궁전 오스트리아 미술관",
      "image_source_url": "https://commons.wikimedia.org/wiki/File:...",
      "wikidata": "https://www.wikidata.org/wiki/Q...",
      "is_featured": true
    }
  },
  "the-kiss.en.md": {
    "doc_type": "artwork_commentary",
    "title": "키스 해설 (영문)",
    "artist_slugs": null,
    "artwork_slug": "the-kiss",
    "source_url": "https://en.wikipedia.org/wiki/The_Kiss_(Klimt)",
    "source_name": "Wikipedia (영문)",
    "license": "CC BY-SA 4.0",
    "collected_at": "2026-10-11",
    "lang": "en",
    "needs_review": false
  },
  "people.md": {
    "doc_type": "artist_bio",
    "title": "구스타프 클림트의 주변 인물과 관계",
    "artist_slugs": ["gustav-klimt"],
    "artwork_slug": null,
    "source_url": "https://ko.wikipedia.org/wiki/...",
    "source_name": "위키백과",
    "license": "CC BY-SA 4.0",
    "collected_at": "2026-10-11",
    "lang": "ko",
    "topic": "주변 인물",
    "needs_review": true
  }
}
```

같은 작품에 한국어·영어 문서가 둘 다 있으면 `artwork` 묶음은 한국어 문서 항목에만 넣어도 됩니다.

---

## 5. 이미지

- 이미지 파일은 내려받지 않고 **주소만** 적습니다.
- 우선순위: 위키미디어 공용 → 소장 기관 공개 이미지
- 위키미디어 공용 이미지는 `https://commons.wikimedia.org/wiki/Special:FilePath/<파일명>` 형식으로 적으면 됩니다. `image_license`는 파일 설명 페이지의 라이선스를 그대로 적습니다 (대부분 `Public domain`).
- 클림트(1918년 사망)·실레(1918년 사망)·김홍도·정선의 작품 자체는 저작권이 만료되었지만, **사진의 이용 조건은 사진마다 다릅니다.** 파일 설명 페이지에서 확인한 값만 적습니다.

### 김홍도·정선 추가 규칙

- 국립중앙박물관·e뮤지엄·국가유산포털 이미지를 쓸 때는 `image_license`에 **공공누리 유형**을 적습니다 (예: `공공누리 제1유형`). `image_source_url`에는 그 유형이 표시된 페이지 주소를 넣습니다.
- 공공누리 유형이 표시되지 않았거나 "이용 불가"인 이미지는 넣지 않습니다. `image_url`은 `null`로 둡니다.
- 소장처는 정식 이름으로 씁니다 (예: `국립중앙박물관`, `리움미술관`, `간송미술관`).
- 화첩 속 그림(예: 『단원 풍속도첩』의 『씨름』)은 그림 하나를 작품 하나로 봅니다. 화첩 전체를 다룬 문서는 `artist_bio`, `topic: "작품 세계"`로 둡니다.

---

## 6. `timeline.json` (선택)

생애의 큰 사건을 이야기로 정리한 연표입니다. 챗봇이 생애를 이야기처럼 들려줄 때 씁니다. 형식은 아래 예시를 따릅니다.

```json
{
  "artist_slug": "gustav-klimt",
  "purpose": "스토리텔링용 연표. 생애 사건과 작품을 연결한다. 각 사건은 같은 폴더의 원문(source_file)에 근거한다.",
  "content_author": "<작성자>",
  "license": "CC BY-SA 4.0",
  "collected_at": "2026-10-11",
  "needs_review": true,
  "events": [
    {
      "year": "1897",
      "title": "빈 분리파 결성",
      "story": "2~4문장의 이야기.",
      "people": ["요제프 호프만 (동료)"],
      "related_artworks": ["the-kiss"],
      "source_file": "bio.md"
    }
  ]
}
```

- 사건 하나 = 이야기 하나. 10~20개 사건이면 충분합니다.
- `story`는 `source_file`로 적은 원문에 있는 사실로만 씁니다. 원문에 없는 해석은 "…로 보기도 한다"처럼 사실과 구분해 씁니다.
- `related_artworks`에는 **이 폴더에 해설 문서가 있는 작품 slug만** 넣습니다.
- `source_file`은 이 폴더의 md 파일 이름입니다. 다른 곳을 근거로 했으면 `source_file` 대신 `source_url`을 적습니다.

---

## 7. 하지 말 것

- `data/processed/`의 파일을 고치지 않습니다. 전처리를 실행하면 다시 만들어집니다.
- `data/mappings/` 파일은 고치지 않습니다 (A가 관리합니다).
- `.ko.md` 번역 파일을 직접 만들지 않습니다.
- 출처를 모르는 글, 블로그·나무위키처럼 이용 조건이 맞지 않는 글은 넣지 않습니다.
- 다른 작가 폴더의 파일을 건드리지 않습니다.

---

## 8. 미술사 노트 보강

작품·작가 문서와 별도로, 사조·시대·개념 단위의 지식을 `data/raw/_art-history/`에 노트로 쌓습니다. 작품을 더할수록 이 지식도 함께 자라야 하므로, 작품·작가 문서를 추가하거나 고칠 때마다 아래를 합니다.

1. 그 문서에서 작품 너머로 일반화되는 내용(사조의 특징, 영향 관계, 시대 배경, 기법)을 고릅니다.
2. 해당 주제의 노트에 보탭니다. 노트가 없으면 새로 만듭니다. 보탠 문서의 키를 `sources.art-history.json`의 `basis_doc_keys`에 적습니다.
3. 기존 내용과 어긋나면 한쪽을 지우지 않고 `data/mappings/document_corrections.json`의 "답변 시 주의"로 남깁니다.
4. 노트는 내용이 바뀌면 다시 검수 대기가 됩니다.

노트 형식:

- 파일은 `data/raw/_art-history/<slug>.md`, 출처는 같은 폴더의 `sources.art-history.json`에 파일 이름을 키로 적습니다. 예시는 `impressionism.md`입니다.
- `doc_type`은 `art_history`, `topic`은 `사조`·`시대·지역`·`개념·기법`·`흐름·연표`·`교류·제도` 중 하나, `artist_slugs`는 관련 작가 1명 이상입니다.
- 사조 노트의 파일 이름은 사조 slug와 같게 합니다(`impressionism.md`). 전처리가 이 이름으로 "노트가 없는 사조"를 찾습니다.
- 분량은 800자 이상이고 상한은 없습니다. 한 문단이 한 가지 내용을 다루게 씁니다.
- 800자는 자료 조사가 빈약한 노트를 막기 위한 기준입니다. 못 미치면 먼저 출처를 더 찾습니다. 찾아도 출처에 내용이 없으면 800자에 못 미쳐도 됩니다. 이때는 분량을 맞추려고 근거 없는 내용을 채우지 않고, 검수를 요청할 때 찾아본 출처와 없었던 내용을 함께 적습니다.
- 노트는 주제 단위로 나눕니다. 한 노트 안의 갈래가 따로 질문받을 만큼 커지거나 그 갈래에 연결된 작가·작품이 생기면 별도 노트로 떼어 냅니다. 글자 수 때문에 나누지는 않습니다.
- 본문은 출처를 근거로 직접 쓴 한국어이고 원문을 옮겨 적지 않습니다. 외부 출처는 `basis_external_sources`에 이름과 주소를 적습니다.
- 글을 가져오거나 번역해 싣는 자료는 상업적 이용이 허용된 것만 씁니다(`docs/DECISIONS.md` 2026-12-04). 학술 논문·학술 자료는 이용 조건과 관계없이 사실과 학설의 근거로 참고할 수 있습니다. 이때 문장·구성을 옮기지 않고, 누구의 견해인지 본문에 밝히며, 논문을 `basis_external_sources`에 적습니다(`docs/DECISIONS.md` 2026-12-06).
- 노트를 더하면 `backend/tests/questions/art-history-context.json`에 맥락 문항도 더합니다.

출처 신뢰 확인(노트·보정문을 쓸 때마다, `docs/DECISIONS.md` 2026-12-13):

이 서비스의 신뢰는 사전검수한 자료, 곧 신뢰할 수 있는 기관의 검증된 자료에서 나옵니다. 위키백과를 쓰지 않는 것도 같은 이유입니다. 자료를 근거로 쓰기 전에 다음을 확인하고 `basis_external_sources`와 검수 요청에 적습니다.

1. **어느 기관의 언제 자료인가.** 기관 이름, 자료 이름(권·항목·기사), 열람한 날짜, 주소를 적는다. 사실관계(연대·왕력·소장처·이름)는 1차 자료(조선왕조실록 같은 공식 DB, 소장 기관 페이지)를 기준으로 삼고 백과·논문은 보조로 둔다.
2. **기존 자료와 어긋나지 않는가.** 어긋나면 1차 자료로 가리고, 가려지지 않으면 확정하지 않는다. 어긋남은 사용자 화면에 내지 않고 `docs/source-conflicts.md`에 적어 관리자가 보게 한다.
3. **특정 학설·해석으로 치우치지 않았는가.** 사실관계와 자료의 신뢰는 있으나 해석이 한쪽으로 기운 자료이면 버리지 않고 노트에 경향으로 반영한다. "○○ 기관(또는 학자)은 …로 보는 경향이다", "해석에 따라 …라는 주장도 있고 …라는 견해도 있다"처럼 누구의 견해인지 문장에 밝힌다. 사실처럼 단정하지 않는다.
4. **확인하지 못한 것은 적지 않는다.** 확정된 사실만 답변에 쓰이게 하고, 확인하지 못한 부분은 보정문에 "말하지 않는다"로 남긴다.

전처리는 노트가 닿지 않은 곳을 경고로 알려 줍니다: 노트가 연결되지 않은 작가, 노트가 없는 사조, 어느 노트의 근거에도 없는 작가.

---

## 9. 제출 전 확인

- [ ] 추가·수정한 문서에서 일반화되는 내용을 미술사 노트에 보탰다 (8절)

- [ ] 폴더 이름이 1절의 작가 slug와 같다
- [ ] 폴더의 모든 `.md` 파일이 `sources.json`에 키로 있다 (반대로 `sources.json`의 키도 모두 실제 파일이다)
- [ ] 모든 항목에 `source_url`이 있다
- [ ] `artwork_commentary` 항목은 `artwork_slug`가 있고 `artist_slugs`가 `null`이다
- [ ] `artist_bio` 항목은 `artist_slugs`가 `["<작가 slug>"]`이고 `artwork_slug`가 `null`이다
- [ ] 작품 slug가 규칙에 맞고, 다른 작가의 작품 slug와 겹치지 않는다
- [ ] `sources.json`, `timeline.json`이 올바른 JSON이다 (`python -m json.tool sources.json`으로 확인)
- [ ] 연도·재료·크기·소장처 중 확인하지 못한 값은 `null`이다

제출 후 A가 `backend/`에서 전처리를 실행해 오류를 확인합니다.

```bash
uv run python -m scripts.preprocess
```
