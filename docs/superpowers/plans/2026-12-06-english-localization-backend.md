# 영어 지원 1단계(백엔드) 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 백엔드가 `?lang=ko|en`을 받아 카탈로그 응답·도슨트 답변·안내 문구를 영어로 내고, 승인된 영어 번역만 공개하는 번역 파이프라인을 갖춘다.

**Architecture:** 언어는 쿼리 `lang` 한 곳으로 받는다. 번역은 `data/mappings/translations.en.json`(한국어 해시 + 사용자 승인)에서 전처리가 `*_en` 열로 합치고, API는 영어가 있으면 영어·없으면 한국어와 `*_lang`을 돌려준다. 도슨트는 한국어 규칙 본문을 그대로 두고 응답 언어 지시만 바꾼다. 한국어(`lang` 없음·`ko`) 동작은 바뀌지 않는다.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic(TiDB), LangChain(`ChatAnthropic`), pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-12-05-english-localization-design.md` (0단계 결과 반영, 승인 2026-12-06)

## Global Constraints

- 언어 값은 `ko`·`en`뿐이다. 값이 없거나 그 밖이면 `ko`. (`en-US`·`EN`은 `en`으로 읽는다: Claude의 판단.)
- 영어 번역 공개 조건: `ko_sha256`이 현재 한국어 필드의 sha256과 같고, `review.en_sha256`이 현재 영어 텍스트의 sha256과 같을 때만. 아니면 `*_en`은 비고 한국어를 보여 준다.
- `review`는 사용자가 `--reviewer`를 직접 적어 승인할 때만 생긴다. 초안 스크립트는 `review`를 쓰지 않는다(DECISIONS 2026-11-12).
- 새 DB 열은 `TEXT NULL`. 마이그레이션 `20261205_0016`, `down_revision = "20261204_0015"`.
- 이미지 크레디트·라이선스 문구(`image_license` 등)와 `dimensions`는 번역하지 않는다.
- 소장처 원문의 소유자·대여 정보는 영어로 바꿔도 줄이지 않는다(DECISIONS 2026-12-03).
- `.env`가 **본 DB(`docentalk`)** 를 가리킨다. 이 단계의 테스트·검증은 DB에 쓰지 않는다. 마이그레이션은 `alembic ... --sql`(오프라인)로만 확인하고, `alembic upgrade`·`load_catalog`·`data/processed` 재생성·`frontend/assets/catalog.json` 재생성은 하지 않는다(사용자 승인 후 3단계).
- `data/`는 새 파일 `translations.en.json`만 허용됐다. 이 단계는 그 파일을 만들지 않는다(없으면 번역 없음으로 처리).
- 검증 명령: `cd backend && UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 pytest -q`, `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 ruff check backend`(저장소 루트에서). 기존 테스트는 계속 통과해야 한다(269개).
- 작업 단위(Task)마다 커밋하고 메시지 끝에 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`를 붙인다. 푸시·배포는 하지 않는다.

## Review Focus

1. 한국어 설명이 바뀐 뒤(해시 불일치)에도 옛 영어가 공개되지 않는다 → Task 4.
2. 승인 없는 초안, 승인 뒤 영어를 고친 번역이 공개되지 않는다 → Task 4.
3. `lang=en`인데 번역이 없으면 한국어와 `description_lang="ko"`가 나온다 → Task 7.
4. 새로 추가된 한국어 오류 문구가 영어 사용자에게 한국어로 새지 않는다(표에 없으면 테스트가 실패) → Task 1.
5. 영어로 "다른 작가와 비교" 질문을 해도 한국어와 같이 거절·자리 규칙이 걸린다 → Task 8.
6. 소장처 영어 변환에서 대여·소유자 정보가 사라지지 않는다 → Task 3.

## 변경하지 않는 것(이 단계)

프론트 전부, 본 DB 적용, 번역 초안 실제 생성, 영어 평가셋, `collection_assistant`·`theme_collections`·`auto_collections`의 LLM·자동 문구, f-string으로 만든 오류 문구(`mypage_service.py`의 `f"작품을 찾을 수 없습니다: …"` 등), 추천 문구의 `reason`, 한국어 직접 답변 경로(`direct_chat_response`: 영어 질문은 걸리지 않고 RAG로 간다). 이들은 HANDOFF에 알려진 공백으로 적는다.

---

### Task 1: 언어 값 · 메시지 표 · 서버 오류 문구 번역

**Files:**
- Create: `backend/app/i18n.py`
- Modify: `backend/app/core/exceptions.py` (`register_exception_handlers`)
- Test: `backend/tests/test_i18n.py`

**Interfaces:**
- Produces:
  - `Lang = Literal["ko", "en"]`
  - `parse_lang(value: str | None) -> Lang`
  - `get_lang(lang: str | None = Query(None)) -> Lang`, `LangParam = Annotated[Lang, Depends(get_lang)]`
  - `EN_MESSAGES: dict[str, str]` — 한국어 오류 문구 원문 → 영어
  - `translate(text: str, lang: Lang) -> str` — `en`이고 표에 있으면 영어, 아니면 그대로
  - `MESSAGES: dict[str, dict[Lang, str]]`, `msg(key: str, lang: Lang, **fmt: str) -> str` — 영어가 없으면 한국어로 대체. 이후 Task가 키를 채운다.
  - 예외 핸들러: `StarletteHTTPException`·`NotFoundError`의 `detail`을 요청 쿼리의 `lang`이 `en`일 때 `translate`한다.

- [ ] **Step 1: 실패하는 테스트**

```python
@pytest.mark.parametrize(("raw", "lang"), [(None, "ko"), ("", "ko"), ("ko", "ko"), ("en", "en"), ("EN", "en"), ("en-US", "en"), ("fr", "ko")])
def test_parse_lang(raw, lang): assert parse_lang(raw) == lang

def test_handler_translates_known_detail_only_for_en():
    app = FastAPI(); register_exception_handlers(app)
    @app.get("/x")
    def x(): raise NotFoundError("작품을 찾을 수 없습니다.")
    c = TestClient(app)
    assert c.get("/x?lang=en").json()["detail"] == EN_MESSAGES["작품을 찾을 수 없습니다."]
    assert c.get("/x").json()["detail"] == "작품을 찾을 수 없습니다."
    assert c.get("/x?lang=ko").json()["detail"] == "작품을 찾을 수 없습니다."

def test_msg_falls_back_to_korean_when_english_missing(monkeypatch):
    monkeypatch.setitem(MESSAGES, "t", {"ko": "한"}); assert msg("t", "en") == "한"

def test_every_korean_error_literal_has_english():  # Review Focus 4
    # backend/app 아래 소스를 ast 로 훑어 HTTPException(_, "한글") 의 두 번째 인자(또는 detail=)와
    # NotFoundError("한글") 의 첫 인자인 문자열 리터럴이 모두 EN_MESSAGES 의 키인지 확인한다.
    assert missing == []
def test_english_messages_have_no_hangul():
    assert not [v for v in EN_MESSAGES.values() if re.search("[가-힣]", v)]
```

- [ ] **Step 2: 실패 확인** — `pytest tests/test_i18n.py -q` → `ModuleNotFoundError: app.i18n`.
- [ ] **Step 3: 구현** — `app/i18n.py`를 위 인터페이스대로 만든다. `EN_MESSAGES`는 테스트가 알려 주는 누락 목록으로 채운다. 리터럴이 아닌 것(`ON_SITE_ONLY`, `NO_SECRET`, `DUPLICATE_ARTWORK`, `svc.REFUSALS[...]` 값, `theme_collections.py:393` 등)은 `grep -n "HTTPException\|NotFoundError" backend/app -r`로 찾아 값을 표에 직접 넣는다(f-string은 제외, 위 "변경하지 않는 것"). `register_exception_handlers`에서 기존 `NotFoundError` 핸들러를 `translate`를 거치게 하고, `StarletteHTTPException` 핸들러를 추가해 FastAPI 기본 핸들러(`fastapi.exception_handlers.http_exception_handler`)에 번역한 detail로 위임한다.
- [ ] **Step 4: 통과 확인** — 같은 명령 PASS, 전체 `pytest -q` 통과.
- [ ] **Step 5: 커밋** — `git add backend/app/i18n.py backend/app/core/exceptions.py backend/tests/test_i18n.py && git commit -m "feat: language param and English server error messages"`

---

### Task 2: DB 열 · 모델 · 응답 필드

**Files:**
- Create: `backend/alembic/versions/20261205_0016_catalog_english_text.py`
- Modify: `backend/app/models/catalog.py` (`ArtMovement`, `Artist`, `Artwork`), `backend/app/schemas/catalog.py`
- Test: `backend/tests/test_catalog_english_columns.py`

**Interfaces:**
- Produces: `ArtMovement.description_en`, `Artist.summary_en`, `Artwork.description_en` (`Text`, nullable). 스키마 `Movement.description_lang`, `ArtistCard.summary_lang`(→`ArtistDetail`), `ArtworkDetail.description_lang`: `Lang`, 기본 `"ko"`.

- [ ] **Step 1: 실패하는 테스트**

```python
def test_english_columns_are_nullable_text():
    for col in (Artwork.__table__.c.description_en, Artist.__table__.c.summary_en, ArtMovement.__table__.c.description_en):
        assert col.nullable and isinstance(col.type, Text)
def test_lang_fields_default_to_korean():
    assert Movement(id=1, slug="a", name="n", name_en=None, description=None).description_lang == "ko"
def test_migration_chain():
    mod = load_module_from_path("alembic/versions/20261205_0016_catalog_english_text.py")  # importlib.util.spec_from_file_location
    assert (mod.revision, mod.down_revision) == ("20261205_0016", "20261204_0015")
```

- [ ] **Step 2: 실패 확인** — `pytest tests/test_catalog_english_columns.py -q` → FAIL.
- [ ] **Step 3: 구현** — 열 3개와 스키마 필드 3개 추가. 마이그레이션 `upgrade()`는 `op.add_column` 3번, `downgrade()`는 `op.drop_column` 3번(기존 `20261204_0015` 스타일).
- [ ] **Step 4: 통과 + 오프라인 SQL 확인** — 테스트 PASS. `cd backend && UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 alembic upgrade 20261204_0015:20261205_0016 --sql`의 출력에 `ALTER TABLE artworks ADD COLUMN description_en TEXT` 등 3줄이 보이고 DB에 접속하지 않는다. `alembic heads`는 한 줄(`20261205_0016`).
- [ ] **Step 5: 커밋** — `git commit -m "feat: add English text columns for catalog"` (위 3개 파일 + 테스트)

---

### Task 3: 영어 화면용 메타 변환

**Files:**
- Create: `backend/app/services/catalog_i18n.py`
- Test: `backend/tests/test_catalog_i18n.py`

**Interfaces:**
- Consumes: `museum_names.museum_of(raw) -> (name, original)`, `i18n.Lang`
- Produces: `pick(ko: str | None, en: str | None, lang: Lang) -> tuple[str | None, Lang]`; `year_label_en`, `medium_en`, `nationality_en`, `collection_en`: 모두 `(str | None) -> str | None`(`None`은 `None`, 대응표에 없는 값은 원문).

- [ ] **Step 1: 실패하는 테스트**

```python
@pytest.mark.parametrize(("ko", "en"), [("1892", "1892"), ("17세기", "17th century"), ("21세기", "21st century"),
    ("1892–1893년경", "c. 1892–1893"), ("1650년경", "c. 1650"), ("약 1650", "c. 1650"), ("약 1650–1655", "c. 1650–1655"),
    ("1889년", "1889"), ("1650/1655", "1650/1655"), ("1650-1655", "1650–1655"), ("c. 1900–1905", "c. 1900–1905")])
def test_year_label_en(ko, en): assert year_label_en(ko) == en

def test_pick_prefers_english_only_when_asked_and_present():
    assert pick("한", "En", "en") == ("En", "en") and pick("한", None, "en") == ("한", "ko")
    assert pick("한", "En", "ko") == ("한", "ko") and pick(None, None, "en") == (None, "ko")

def test_collection_keeps_loan_information():  # Review Focus 6
    raws = [a["collection"] for a in load_processed("artworks.jsonl") if a["collection"] and "대여" in a["collection"]]
    assert raws and all("loan" in collection_en(r).lower() for r in raws)

def test_every_current_value_has_english():  # 새 데이터가 조용히 한국어로 남는 것을 막는다
    for a in load_processed("artworks.jsonl"):
        for fn, v in ((year_label_en, a["year_label"]), (medium_en, a["medium"]), (collection_en, a["collection"])):
            assert not re.search("[가-힣]", fn(v) or ""), (fn.__name__, v)
    for a in load_processed("artists.jsonl"): assert not re.search("[가-힣]", nationality_en(a["nationality"]) or "")
```

- [ ] **Step 2: 실패 확인** → `ModuleNotFoundError`.
- [ ] **Step 3: 구현** — `year_label_en`은 정규식 변환(세기 서수 `1st/2nd/3rd/…th`, `11–13`은 `th`; `년경`·`약`→`c. `; `년` 제거; `-`→`–`). `medium_en`·`nationality_en`은 사전(표에 없는 한국어는 테스트가 알려 줌: 현재 한국어 재료 값과 국적 5종 — 영어 표기는 미술관 관례를 따르고 사용자가 검수한다). `collection_en`은 `_COMPOSITE_EN` 사전(소유자·대여가 붙은 원문 전용, 예: 「개인 소장 (내셔널 갤러리 런던 대여)」→ "Private collection (on loan to the National Gallery, London)")을 먼저 보고, 없으면 `museum_of(raw)[1] or raw`.
- [ ] **Step 4: 통과 확인** — PASS.
- [ ] **Step 5: 커밋** — `git commit -m "feat: English labels for year, medium, nationality and collection"`

---

### Task 4: 번역 저장소와 전처리 합치기

**Files:**
- Create: `backend/scripts/catalog_translations.py` (라이브러리 부분)
- Modify: `backend/scripts/preprocess.py` (`ARTIST_FIELDS`·`ARTWORK_FIELDS`에 영어 열, 새 `apply_translations`, 사조 행 출력, `apply_overrides` 호출 뒤에 호출), `data/processed/README.md`(필드 표), `backend/scripts/load_catalog.py`(`MOVEMENT_FIELDS`·`ARTIST_FIELDS`·`ARTWORK_FIELDS`에 `description_en`·`summary_en`·`description_en`), `backend/scripts/build_demo_catalog.py`(영어 값을 `.get`으로 내보냄)
- Test: `backend/tests/test_catalog_translations.py`

**Interfaces:**
- Produces: `sha256_text(text: str) -> str`; `read_translations(path: Path) -> dict`(없으면 `{"artworks": {}, "artists": {}, "movements": {}}`); `public_text(entry: dict | None, ko_text: str | None) -> str | None`; `stale_reason(entry: dict | None, ko_text: str | None) -> str | None`(`"원문 변경"`·`"승인 없음"`·`"승인 뒤 영어 수정"`·`None`); `preprocess.apply_translations(cat: dict, translations: dict) -> None`(작품·작가·사조 행에 `description_en`/`summary_en`/`description_en`을 항상 채운다, 없으면 `None`, 공개가 아닌 항목은 `warnings`에 사유와 함께 남긴다).
- 파일 형식은 설계 문서 2절(`text`, `ko_sha256`, `model`, `drafted_at`, `review`).

- [ ] **Step 1: 실패하는 테스트**

```python
def entry(ko, en="Hello", approved=True, en_edit=False):
    e = {"text": en, "ko_sha256": sha256_text(ko), "model": "m", "drafted_at": "2026-12-06T00:00:00", "review": None}
    if approved: e["review"] = {"by": "ju", "at": "2026-12-06T00:00:00", "en_sha256": sha256_text("Hello")}
    if en_edit: e["text"] = "Hello!"
    return e

def test_public_text_requires_matching_hashes():            # Review Focus 1·2
    assert public_text(entry("한"), "한") == "Hello"
    assert public_text(entry("한"), "한 바뀜") is None                 # 한국어가 바뀜
    assert public_text(entry("한", approved=False), "한") is None      # 미승인
    assert public_text(entry("한", en_edit=True), "한") is None        # 승인 뒤 영어 수정
    assert public_text(None, "한") is None and public_text(entry("한"), None) is None

def test_stale_reason_names_the_cause(): ...                 # 위 네 경우의 사유 문자열

def test_apply_translations_fills_all_rows_and_warns(monkeypatch):
    cat = {"artworks": {"a": {"slug": "a", "description": "한"}, "b": {"slug": "b", "description": "둘"}},
           "artists": {"x": {"slug": "x", "summary": "요약"}}, "movements": {"m": {"slug": "m", "description": ""}}}
    apply_translations(cat, {"artworks": {"a": {"description": entry("한")}, "b": {"description": entry("바뀌기 전")}},
                             "artists": {}, "movements": {}})
    assert cat["artworks"]["a"]["description_en"] == "Hello" and cat["artworks"]["b"]["description_en"] is None
    assert cat["artists"]["x"]["summary_en"] is None and cat["movements"]["m"]["description_en"] is None
    assert any("b" in w and "원문 변경" in w for w in preprocess.warnings)

def test_missing_file_means_no_translations(tmp_path): assert read_translations(tmp_path / "none.json")["artworks"] == {}
```

- [ ] **Step 2: 실패 확인** → `ModuleNotFoundError: scripts.catalog_translations`.
- [ ] **Step 3: 구현** — 시그니처대로. `preprocess.py`에서 사조 행이 어디서 만들어지는지 먼저 읽고(`cat` 구조에 사조가 어떻게 담기는지에 맞춘다), 출력 행 필드 튜플에 새 열을 넣어 `*.jsonl`에 항상 키가 나오게 한다. `load_catalog.upsert`는 `row.get(k)`로 읽어 키가 없는 옛 `processed`도 읽힌다. `data/processed/README.md`의 필드 표 세 줄을 갱신한다.
- [ ] **Step 4: 통과 + 임시 사본 검증** — 테스트 PASS. 저장소의 `data/processed`는 건드리지 않고 `cp -R data "$TMP/data" && DOCENTALK_DATA_DIR="$TMP/data" uv run python -m scripts.preprocess`를 돌려 `$TMP/data/processed/artworks.jsonl`의 모든 행에 `"description_en": null`이 있고 `git status data/`가 이 작업으로 바뀌지 않았는지 확인한다(기존 `_SUCCESS.json` 검증 로직이 새 필드로 통과해야 함).
- [ ] **Step 5: 커밋** — `git commit -m "feat: merge approved English translations in preprocess"`

---

### Task 5: 검수표와 승인 명령

**Files:**
- Modify: `backend/scripts/catalog_translations.py` (CLI 추가)
- Test: `backend/tests/test_catalog_translations.py` (추가)

**Interfaces:**
- Consumes: Task 4의 `sha256_text`, `read_translations`, `public_text`.
- Produces:
  - `ko_texts(data: Path | None = None) -> dict[str, str]` — 키 `"artworks/<slug>/description"`·`"artists/<slug>/summary"`·`"movements/<slug>/description"`, 값은 `load_processed`의 한국어 최종 값(빈 값 제외).
  - `approve(translations: dict, patterns: list[str], reviewer: str, now: datetime, ko: dict[str, str]) -> tuple[list[str], list[str]]` — `fnmatch`로 고른 항목에 `review={"by","at","en_sha256"}`를 기록. 한국어가 바뀐 항목은 승인하지 않고 두 번째 목록(건너뜀)에 넣는다.
  - `sheet(translations: dict, ko: dict[str, str], artist: str | None) -> str` — 한국어·영어를 나란히 놓은 마크다운.
  - CLI: `python -m scripts.catalog_translations sheet --artist <slug>`, `... approve "<패턴>" --reviewer <이름>`(`--reviewer` 필수, 기본값 없음).

- [ ] **Step 1: 실패하는 테스트** — `approve`가 일치 항목만 승인하고 `by/at/en_sha256`를 기록한다 / 한국어가 바뀐 항목은 건너뛴다 / 승인 직후 `public_text`가 영어를 돌려준다 / `main(["approve", "artworks/*"])`는 `--reviewer` 없이 `SystemExit`(argparse) / `sheet`가 한국어·영어 두 칸과 키를 포함한다.
- [ ] **Step 2: 실패 확인** → FAIL.
- [ ] **Step 3: 구현** — 위 시그니처. 파일 쓰기는 임시 파일에 쓴 뒤 `replace`(원자적), 키는 정렬해 diff가 안정되게 한다.
- [ ] **Step 4: 통과 확인** — PASS.
- [ ] **Step 5: 커밋** — `git commit -m "feat: translation review sheet and approve command"`

---

### Task 6: 번역 초안 스크립트

**Files:**
- Create: `backend/scripts/translate_catalog.py`
- Test: `backend/tests/test_translate_catalog.py`

**Interfaces:**
- Consumes: Task 4·5의 `read_translations`, `sha256_text`, `ko_texts`; `get_settings().anthropic_api_key`.
- Produces:
  - `pending(translations: dict, ko: dict[str, str], only: list[str] | None = None) -> list[str]` — 번역이 없거나 `ko_sha256`이 다른 키(한국어가 그대로인 항목은 건드리지 않음).
  - `draft_one(ko_text: str, names: dict[str, str], call: Callable[[str, str], str]) -> str` — `names`(작품 영어 제목·작가 영어 이름)를 "그대로 쓸 것"으로 지시하고 `call(system, user)`로 호출. 결과가 비었거나 한글이 있으면 `ValueError`.
  - `merge_draft(translations: dict, key: str, text: str, ko_text: str, model: str, now: datetime) -> None` — 초안 항목 `{"text","ko_sha256","model","drafted_at","review": None}`를 저장. 한국어가 바뀐 항목을 다시 만들면 `review`는 `None`으로 되돌아간다.
  - CLI `python -m scripts.translate_catalog [--only 패턴] [--limit N] [--dry-run] [--model 이름]`. `ANTHROPIC_API_KEY`가 없으면 호출 없이 오류 종료. `--dry-run`은 대상 건수와 한국어 글자 수 합계만 출력하고 파일을 쓰지 않는다.

- [ ] **Step 1: 실패하는 테스트** — `pending`이 새 항목·해시 불일치만 고른다 / `draft_one`에 가짜 `call`을 주고 이름 지시가 프롬프트에 들어가는지, 한글이 섞인 결과·빈 결과가 `ValueError`인지 / `merge_draft`가 한국어가 바뀐 항목의 `review`를 `None`으로 되돌리는지 / `--dry-run`이 파일을 바꾸지 않는지.
- [ ] **Step 2: 실패 확인** → FAIL.
- [ ] **Step 3: 구현** — 모델 호출은 `ChatAnthropic(model=args.model, api_key=…, max_tokens=…)`를 한 함수(`_call`)에 가둬 테스트가 가짜로 바꾼다. 기본 모델 `claude-sonnet-5-5`(Claude의 판단). `temperature`는 보내지 않는다(DECISIONS 2026-11-11). 프롬프트에는 "한국어 원문의 사실만 옮기고 덧붙이지 않는다", "작품·작가 이름은 주어진 영어 표기를 그대로", "문단 구분 유지"를 넣는다.
- [ ] **Step 4: 통과 + 건수 확인** — 테스트 PASS. `uv run python -m scripts.translate_catalog --dry-run`을 실제 `data/processed`로 돌려 대상이 작품 278·작가 10·사조 1건(한국어 글자 합계 약 17만 자)으로 나오는지 본다. 실제 번역 호출은 하지 않는다.
- [ ] **Step 5: 커밋** — `git commit -m "feat: draft English catalog translations with Claude"`

---

### Task 7: 카탈로그 API 영어 응답

**Files:**
- Modify: `backend/app/api/routes/artworks.py`, `artists.py`, `movements.py`(각 핸들러에 `lang: LangParam`), `backend/app/services/catalog_service.py`
- Test: `backend/tests/test_catalog_localization.py`

**Interfaces:**
- Consumes: `LangParam`, `Lang`, `catalog_i18n.*`, Task 2의 스키마 필드·열.
- Produces(`catalog_service`, 모두 `lang: Lang = "ko"`가 마지막 키워드):
  - 순수 함수 `artwork_detail(artwork: Artwork, artist_name: str, lang: Lang) -> ArtworkDetail`, `artist_card(artist: Artist, lang: Lang, model: type = ArtistCard)`, `movement(m: ArtMovement, lang: Lang) -> Movement`
  - `get_artwork(db, artwork_id, lang="ko")`, `list_artworks(..., lang="ko")`(카드의 `year_label`만 영어화), `list_artists(db, *, movement_id=None, lang="ko")`, `get_artist(db, artist_id, lang="ko")`, `list_movements(db, lang="ko")`
  - `lang=en` 동작: `description`/`summary`는 `description_en`/`summary_en`이 있으면 그것(`*_lang="en"`), 없으면 한국어(`*_lang="ko"`); `year_label`·`medium`·`collection`·`nationality`는 Task 3 변환; `dimensions`·`image_license`·`title`·`title_en`은 그대로. `lang=ko`의 응답은 현재와 같다(`*_lang="ko"`만 추가).

- [ ] **Step 1: 실패하는 테스트**

```python
def row(**kw): return Artwork(id=1, slug="s", artist_id=1, title="제목", title_en="Title", year_label="1892–1893년경",
        medium="캔버스에 유채", collection="반 고흐 미술관", description="한국어 설명", description_en=None, **kw)

def test_english_without_translation_falls_back_to_korean():       # Review Focus 3
    d = artwork_detail(row(), "고흐", "en")
    assert (d.description, d.description_lang) == ("한국어 설명", "ko")
    assert d.year_label == "c. 1892–1893" and d.medium == "Oil on canvas"

def test_english_with_translation_uses_it():
    a = row(); a.description_en = "English text"
    d = artwork_detail(a, "고흐", "en")
    assert (d.description, d.description_lang) == ("English text", "en")

def test_korean_response_is_unchanged_even_if_translation_exists():
    a = row(); a.description_en = "English text"
    d = artwork_detail(a, "고흐", "ko")
    assert (d.description, d.year_label, d.medium) == ("한국어 설명", "1892–1893년경", "캔버스에 유채")

def test_route_passes_lang(monkeypatch):  # 라우트 테스트는 tests/test_guest_auth.py 의 TestClient·의존성 교체 방식을 따른다
    monkeypatch.setattr(catalog_repository, "get_artwork", lambda db, i: (row(), "고흐"))
    body = client.get("/api/artworks/1?lang=en").json()
    assert body["description_lang"] == "ko" and body["year_label"] == "c. 1892–1893"
```

(작가·사조도 같은 형태로 `summary_lang`·`description_lang`·`nationality`를 한 건씩 검증한다.)

- [ ] **Step 2: 실패 확인** → FAIL(`artwork_detail` 없음).
- [ ] **Step 3: 구현** — `get_artwork` 등이 순수 함수를 부르게 바꾼다. 기존 호출자(도슨트·마이페이지·전시 등)는 `lang` 기본값 때문에 그대로 동작해야 하며, `to_artwork_card` 시그니처는 바꾸지 않는다.
- [ ] **Step 4: 통과 확인** — 새 테스트와 전체 `pytest -q` PASS.
- [ ] **Step 5: 커밋** — `git commit -m "feat: localize catalog API responses"`

---

### Task 8: 질문 분류기 영어 패턴 · 거절 문구 · 비교 자리

**Files:**
- Modify: `backend/app/rag/classifier.py`, `backend/app/rag/retriever.py`(`COMPARISON_HINTS`·`is_comparison`), `backend/app/i18n.py`(거절 문구 키)
- Test: `backend/tests/test_classifier_english.py`

**Interfaces:**
- Produces: `refusal_message(route: Route, lang: Lang = "ko") -> str`(`ko` 결과는 현재와 글자 단위로 같다); 영어 규칙 `OFF_TOPIC_EN`, `UNRELATED_CHAT_EN`, `MEAL_CHOICE_EN`, `APP_ACTION_EN`, `RECOMMEND_EN`, `RECOMMEND_PERSONAL_EN`, `NON_ART_RECOMMEND_TARGET_EN`, `COMPARISON_EN`(모두 `re.compile(..., re.I)`), 튜플 `DEICTIC_EN`, `RELATION_EN`(소문자 비교). `classify(question, artist_slug, named_in_scope=None)`의 시그니처는 그대로이고 한국어·영어 규칙을 둘 다 적용한다(영어 규칙은 영어 글에만 걸림).

- [ ] **Step 1: 실패하는 테스트** (`test_classifier.py`와 같은 `(artist, question, kind, reason)` 표)

```python
CASES = [
  ("claude-monet", "What's the weather in Seoul today?", "refuse", "off_topic"),
  ("claude-monet", "Please add this to my collection", "refuse", "off_topic"),
  ("claude-monet", "What should I eat for dinner tonight?", "refuse", "off_topic"),
  ("claude-monet", "Recommend a movie for me", "refuse", "off_topic"),
  ("claude-monet", "Recommend similar paintings", "recommend_similar", None),
  ("claude-monet", "Recommend artworks that suit my taste", "recommend_personal", None),
  ("rembrandt", "Tell me about Klimt's The Kiss", "other_artist", None),
  ("rembrandt", "What are Picasso's most famous works?", "refuse", "unknown_artist"),   # 기존 동작 회귀
  ("claude-monet", "How did Monet and Cezanne differ?", "rag", None),
  ("claude-monet", "Why is this painting so blue?", "rag", None),
]
def test_english_routes(artist, question, kind, reason): r = classify(question, artist); assert (r.kind, r.reason) == (kind, reason)

def test_english_comparison_without_source_is_refused(monkeypatch):      # Review Focus 5
    monkeypatch.setattr(repo, "artwork_artist_slug", lambda s, i: "claude-monet")
    monkeypatch.setattr(repo, "scope_document_ids", lambda s, i: [1])
    monkeypatch.setattr(repo, "comparison_covers", lambda s, scope, artists: False)
    r = classify_artwork(None, 1, "How does this differ from Cezanne's approach?")
    assert (r.kind, r.reason) == ("refuse", "no_comparison_source")

def test_english_comparison_gets_comparison_seats(): assert is_comparison("How do Rembrandt and Caravaggio differ in light?")

@pytest.mark.parametrize("reason", [...])  # unreviewed_artist, uncollected_artist, unknown_artist, no_comparison_source, off_topic, None(기본 refuse), 그리고 other_artist
def test_refusal_message_en_has_no_hangul(reason): assert not re.search("[가-힣]", refusal_message(route_for(reason), "en"))
def test_refusal_message_ko_unchanged(): assert refusal_message(Route("refuse", "off_topic")) == "해당 작품과 작가에 대해서만 대화 할 수 있어요."
```

(`repo`는 `app.repositories.document_repository` 모듈. 영어 이름 인식은 `artist_aliases.jsonl`에 이미 라틴 표기가 있어 데이터 변경이 필요 없다.)

- [ ] **Step 2: 실패 확인** → 새 영어 규칙 케이스 FAIL(기존 `test_classifier.py`는 통과 상태 유지).
- [ ] **Step 3: 구현** — 한국어 규칙 구조에 영어 짝을 병렬로 추가하고 `classify`·`classify_artwork`(`COMPARISON` 검사)에서 둘 다 적용한다. `retriever.is_comparison`은 `question.lower()`로 영어 힌트(`compare`, `comparison`, `difference`, `differ`, `versus`, `relationship`)도 본다. `refusal_message`의 한국어 문구는 `MESSAGES`로 옮기되 `ko` 출력은 한 글자도 바꾸지 않는다(`names` 조립은 `, ` 연결 유지).
- [ ] **Step 4: 통과 확인** — `pytest tests/test_classifier.py tests/test_classifier_english.py -q` PASS, 전체 PASS.
- [ ] **Step 5: 커밋** — `git commit -m "feat: English question rules and refusal messages"`

---

### Task 9: 도슨트 영어 답변

**Files:**
- Modify: `backend/app/rag/prompts.py`, `backend/app/docent/grounding.py`, `service.py`, `stream.py`, `scope.py`, `backend/app/api/routes/chat.py`, `backend/app/i18n.py`(키 추가)
- Test: `backend/tests/test_docent_english.py` (기존 `test_prompts.py`·`test_docent_*.py`는 기본값 덕에 그대로 통과해야 한다)

**Interfaces:**
- Consumes: `Lang`, `LangParam`, `msg`, `translate`, `refusal_message(route, lang)`, `catalog_service.get_artwork(db, id, lang)`, `catalog_repository.get_artists(db, [artist_id])`(작가 `name_en`).
- Produces(모두 `lang: Lang = "ko"` 키워드, 기본값이면 동작 불변):
  - `build_system_prompt(explanation_style: str | None = None, lang: Lang = "ko") -> str` — `en`이면 `BASE_DOCENT_PROMPT`의 "한국어 존댓말로"와 `OUTPUT_RULES`의 `answer(한국어 문자열)`을 각각 "영어로 정중하고 차분하게"·`answer(영어 문자열)`로 바꾸고, 끝에 "작품명은 `title_en`, 작가 이름은 `artist_name_en`을 쓴다. 이 대화의 모든 `answer`는 영어" 지시 블록을 붙인다. `ko`는 현재와 같은 문자열.
  - `grounding.instructions(preference, explanation_style=None, lang="ko")`, `context(artwork, body, docs, lang="ko", artist_name_en: str | None = None)`(`en`이면 `artwork`에 `title_en`·`artist_name_en` 포함), `validate_response(draft, docs, lang="ko")`(근거 없음 문구), `no_evidence(lang) -> str`(`NO_EVIDENCE_MESSAGE`는 한국어 상수로 유지)
  - `docent.service.answer(db, artwork_id, body, user_id=None, lang="ko")`, `docent.stream.answer_events(db, *, artwork_id, body, user_id, lang="ko")`, `scope.is_artwork_request(artwork, body, lang="ko")`, `service.generate(schema, instruction, data, lang="ko")`: 503 문구·거절·추천 안내·근거 없음을 `lang`으로 고른다. 추천 안내 문구(`_similar_answer`·`_personal_answer`·로그인 안내)는 영어판을 두고 제목은 `getattr(work, "title_en", None) or work.title`.
  - 라우트 `ask`·`ask_stream`은 `lang: LangParam`을 받아 전달하고, SSE 오류 프레임은 `translate(str(exc.detail), lang)`·`msg("ai_failed", lang)`.
  - `grounding.retrieval_question`: 영어 후속 질문 단서(`_FOLLOW_UP_EN`: he/she/him/her/his/they/them/that one/the other/earlier/what about, 대소문자 무시)도 이전 사용자 질문을 붙인다.

- [ ] **Step 1: 실패하는 테스트**

```python
def test_korean_prompt_is_unchanged(): assert build_system_prompt("standard") == build_system_prompt("standard", "ko")

def test_english_prompt_switches_answer_language():
    p = build_system_prompt("standard", "en")
    assert "answer(영어 문자열)" in p and "answer(한국어 문자열)" not in p and "한국어 존댓말" not in p
    assert "title_en" in p and "artist_name_en" in p

def test_prompt_markers_exist_so_edits_fail_loudly():
    assert "한국어 존댓말로" in BASE_DOCENT_PROMPT and "answer(한국어 문자열)" in OUTPUT_RULES

def test_context_has_english_names_only_for_en():
    ko = context(art, body, [], "ko"); en = context(art, body, [], "en", artist_name_en="Rembrandt van Rijn")
    assert "artist_name_en" not in ko["artwork"] and en["artwork"]["artist_name_en"] == "Rembrandt van Rijn"

def test_answer_refusal_and_no_evidence_in_english(monkeypatch):   # LLM 호출 없음
    monkeypatch.setattr(service, "classify_artwork", lambda db, i, q: Route("refuse", "off_topic"))
    monkeypatch.setattr(catalog_service, "get_artwork", lambda db, i, lang="ko": art)
    r = service.answer(None, 1, ChatRequest(question="What's the weather?"), lang="en")
    assert r.refused and not re.search("[가-힣]", r.answer)
    # retrieve 가 [] 를 돌려주면 no_evidence("en") 이고 한글이 없다 (route 는 rag, 직접 답변·범위 판단은 monkeypatch 로 통과)

def test_english_follow_up_carries_previous_question():
    body = ChatRequest(question="Why did he use yellow?", history=[ChatTurn(role="user", content="When did Van Gogh paint this?")])
    assert "When did Van Gogh paint this?" in retrieval_question(body)
    assert retrieval_question(ChatRequest(question="Why is the sky orange?")) == "Why is the sky orange?"
```

- [ ] **Step 2: 실패 확인** → FAIL(`lang` 인자 없음).
- [ ] **Step 3: 구현** — 위 인터페이스대로. `service.answer`는 `lang == "en"`일 때만 작가 영어 이름을 조회하고(`catalog_repository.get_artists`), `catalog_service.get_artwork(db, artwork_id, lang)`을 쓴다. 한국어 경로의 호출 순서·인자는 바꾸지 않는다. 영어 문구는 `MESSAGES`에 키(`no_evidence`, `ai_unavailable`, `ai_failed`, `retrieval_failed`, `similar_none`, `similar_more`, `personal_none`, `personal_lead`, `login_hint`)로 넣고 `ko` 값은 현재 문자열 그대로.
- [ ] **Step 4: 통과 확인** — 새 테스트와 전체 `pytest -q`, `ruff check backend` PASS.
- [ ] **Step 5: 커밋** — `git commit -m "feat: docent answers in English"`

---

### Task 10: 최종 확인과 기록

**Files:**
- Modify: `docs/HANDOFF.md`, `docs/DECISIONS.md`, `docs/superpowers/specs/2026-12-05-english-localization-design.md`(1단계 완료 표시, "영어 이름으로 작가 인식은 별칭에 이미 있음" 반영, 6절의 오류 문구 처리 방식이 핸들러 변환으로 바뀐 점, 이 계획 경로 링크)

- [ ] **Step 1:** 전체 `pytest -q`와 `ruff check backend`를 돌려 통과 개수를 기록한다(269개 + 새 테스트).
- [ ] **Step 2:** `git status`로 `data/`·`frontend/assets/` 변경이 이 작업에서 생기지 않았는지 확인한다(다른 세션의 미커밋 변경은 건드리지 않고 목록만 보고).
- [ ] **Step 3:** HANDOFF에 변경·검증·미완료(위 "변경하지 않는 것"의 알려진 공백)·다음 작업(2단계 프론트 기반, 번역 초안 생성·검수·승인·적재는 사용자 승인 필요)을 쓰고, DECISIONS에 "서버 오류 문구는 `?lang=en`일 때 핸들러가 표로 번역한다(Claude의 판단)"와 "`lang` 값은 `en-US`·`EN`도 `en`(Claude의 판단)"을 더한다.
- [ ] **Step 4: 커밋** — `git add docs && git commit -m "docs: record English localization backend stage"`
