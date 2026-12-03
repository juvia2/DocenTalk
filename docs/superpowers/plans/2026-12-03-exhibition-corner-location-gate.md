# 전시 코너 · 전시장 위치 잠금 · 전시별 DB 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 본 서버 하나가 본 DB와 전시별 전용 DB를 함께 읽고, 메인의 "진행 중인 전시" 코너에는 홍보용 작품만, 전시장 위치 확인을 통과한 사람에게만 전시 전체·해설·도슨트 대화를 연다.

**Architecture:** 서버 설정 `EXHIBITION_DIRS`에 등록한 전시 폴더마다 DB 세션 공장과 Chroma 컬렉션을 준비한다(등록부). `/api/x/{slug}/...` 요청은 "현재 전시"를 ContextVar에 넣고, 기존 도슨트 코드가 쓰는 Chroma 컬렉션·작가 별칭 조회가 그 값을 보고 전시 쪽 자료로 바뀐다. 잠금은 서버가 판정한다: 위치를 받아 반경 안이면 HMAC으로 서명한 2시간짜리 통행증을 주고, 통행증이 없으면 홍보용 작품의 기본 정보만 내준다.

**Tech Stack:** FastAPI · SQLAlchemy · TiDB · Chroma(로컬 폴더) · Flutter Web(`package:web`의 위치 API·sessionStorage) · pytest

**Spec:** `docs/superpowers/specs/2026-12-03-exhibition-corner-location-gate-design.md`

## Global Constraints

- 기존 화면·기능·본 DB 데이터는 바꾸지 않는다. 전부 추가만 한다. `EXHIBITION_DIRS`가 비어 있으면(기본값) 기존 응답과 완전히 같아야 한다.
- 전시 데이터는 본 DB에 한 건도 넣지 않는다. 전시 작품은 좋아요·일기·컬렉션·대화 기록을 저장하지 않는다(도슨트 호출 시 `user_id=None`).
- 잠금 판정은 전부 서버에서 한다. QR·입장 코드로 잠금을 풀지 않는다.
- 값: 통행증 수명 2시간, 반경 기본값 300m, 오차(accuracy) 500m 초과는 거절, 통과 조건은 `거리 − accuracy ≤ 반경`.
- 새 패키지는 추가하지 않는다. 예외: 이미 잠금 파일에 있는 `web`을 `frontend/pubspec.yaml`의 dependencies에 적는 것.
- `data/`, `docs/eval/*.json`은 수정하지 않는다. `proposals/`는 깃에 올리지 않는다. 비밀값은 출력·커밋하지 않는다. 운영 배포는 하지 않는다.
- 커밋은 사용자가 요청할 때만 한다. 각 작업의 커밋 단계는 사용자 확인 후 실행한다.
- 명령은 `backend/`에서: 테스트 `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 pytest -q`, 린트 `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 ruff check .`. Flutter는 `frontend/.vercel/cache/flutter/bin/flutter`.
- 기존에 실패하는 `tests/test_classifier.py`(8건)는 이번 범위가 아니다. 새로 실패하는 테스트가 없어야 한다.

## Review Focus

1. 위치 값이 비정상(위도·경도 범위 밖, accuracy 음수·NaN·누락)일 때 → 422 또는 거절. 통과하면 안 된다. (Task 3, Task 4)
2. 등록한 전시 폴더가 없거나 전시 DB에 연결하지 못할 때 → 서버는 그대로 뜨고 본 서비스는 정상, `/api/exhibitions`는 그 전시만 빼고 응답한다. (Task 1, Task 4)
3. 다른 전시의 통행증·만료된 통행증·변조된 통행증 → 잠긴 상태로 응답한다. 화면은 오류 화면이 아니라 잠금 화면으로 돌아가 다시 확인을 안내한다. (Task 3, Task 6)
4. 통행증이 살아 있어도 전시 기간이 끝났으면 → 전시의 모든 경로가 404. (Task 4)
5. 위치 권한 거부·시간 초과·위치를 지원하지 않는 브라우저 → 이유별 안내 문구를 보이고 홍보용 화면을 유지한다. (Task 5, Task 6)
6. 이미지 경로에 `../` 등 폴더 밖 파일 이름 → 404. 홍보용이 아닌 작품 이미지는 통행증 없이 열리지 않는다. (Task 4)

---

### Task 1: 전시 등록부와 "현재 전시" 전환

**Files:**
- Create: `backend/app/exhibitions/__init__.py`, `backend/app/exhibitions/registry.py`
- Modify: `backend/app/core/config.py`(설정 2개), `backend/app/clients/chroma_client.py`(`chunks_collection`·`artworks_collection`), `backend/app/rag/classifier.py`(`_artists`·`_alias_index`·`_confusable_phrases`), `backend/scripts/preprocess.py`(`load_processed`), `.env.example`
- Test: `backend/tests/test_exhibition_registry.py`

**Interfaces:**
- Produces:
  - 설정 `exhibition_dirs: str = ""`(`EXHIBITION_DIRS`, 쉼표 구분, 상대 경로는 `PROJECT_ROOT` 기준), `exhibition_pass_secret: SecretStr | None`(`EXHIBITION_PASS_SECRET`)
  - `registry.Site`(frozen dataclass, 필드 `slug: str`, `dir: Path`, `database: str`; 속성 `data_dir`=`dir/"data"`, `images_dir`=`dir/"images"/"files"`, `chroma_path`=`dir/"chroma"`)
  - `registry.parse_dirs(value: str, root: Path) -> list[Site]` — 폴더 이름이 slug, `data/DATABASE` 파일 내용이 DB 이름. 폴더나 `data/DATABASE`가 없으면 그 항목을 건너뛰고 경고 로그를 남긴다.
  - `registry.sites() -> dict[str, Site]`(lru_cache), `registry.session_factory(site: Site) -> sessionmaker`(lru_cache, URL은 `settings.sqlalchemy_url.set(database=site.database)`, 엔진 옵션은 `app/db/session.py`와 같게)
  - `registry.current: ContextVar[Site | None]`(기본 None), `registry.use(site)` 컨텍스트 매니저(set/reset)
  - `chroma_client.chunks_collection()`·`artworks_collection()`: `registry.current`가 있으면 `chromadb.PersistentClient(path=site.chroma_path)`(사이트별 lru_cache)에서 같은 컬렉션 이름으로 연다. 없으면 지금과 같다.
  - `preprocess.load_processed(name, data: Path | None = None)` — `data`가 있으면 그 폴더의 `processed/`를 읽는다.
  - 분류기의 `_artists()` 등 세 캐시는 `registry.current`의 `data_dir`을 키로 삼는다(None이면 지금과 같은 본 데이터).

- [ ] **Step 1: 실패하는 테스트 작성** (`tests/test_exhibition_registry.py`, DB 없이 `tmp_path` 사용)

```python
def test_parse_dirs_reads_slug_and_database(tmp_path):
    d = tmp_path / "yi-in-sang-2026" / "data"; d.mkdir(parents=True)
    (d / "DATABASE").write_text("docentalk_x_yi_in_sang_2026\n")
    [site] = parse_dirs("yi-in-sang-2026", tmp_path)
    assert (site.slug, site.database) == ("yi-in-sang-2026", "docentalk_x_yi_in_sang_2026")
    assert site.chroma_path == tmp_path / "yi-in-sang-2026" / "chroma"

def test_parse_dirs_empty_means_feature_off(tmp_path):
    assert parse_dirs("", tmp_path) == []

def test_parse_dirs_skips_missing_folder(tmp_path):
    assert parse_dirs("nope", tmp_path) == []

def test_use_sets_and_resets_current(tmp_path):
    site = Site("s", tmp_path, "db")
    assert current.get() is None
    with use(site):
        assert current.get() is site
    assert current.get() is None

def test_classifier_reads_aliases_of_current_exhibition(tmp_path):
    # tmp_path/data/processed 에 artist_aliases.jsonl 과 _SUCCESS.json 을 만들고,
    # use(site) 안에서 classifier._artists() 가 그 작가만, 밖에서는 본 데이터 작가를 돌려주는지 확인
```

- [ ] **Step 2: 실패 확인** — `pytest tests/test_exhibition_registry.py -q` → import 오류로 FAIL
- [ ] **Step 3: 구현** — 위 Interfaces대로. `.env.example`에 두 설정을 주석과 함께 추가(값은 비움).
- [ ] **Step 4: 통과 확인** — 새 테스트 PASS, 전체 pytest에서 새 실패 없음, ruff 통과
- [ ] **Step 5: 커밋** — `feat(api): exhibition site registry and per-request data switch`

### Task 2: 전시장 좌표·홍보용 표시 (스키마와 적재)

**Files:**
- Create: `backend/alembic/versions/20261203_0014_exhibition_venue_promo.py`
- Modify: `backend/app/models/exhibition.py`, `backend/scripts/load_exhibitions.py`, `backend/alembic/README.md`(리비전 표), `proposals/yi-in-sang-2026/data/mappings/exhibitions.json`(깃 제외)
- Test: `backend/tests/test_exhibitions.py`

**Interfaces:**
- Produces:
  - `Exhibition.venue_lat: float | None`, `venue_lng: float | None`(Double), `venue_radius_m: int`(기본 300, NOT NULL)
  - `ExhibitionArtwork.is_promo: bool`(기본 False, NOT NULL)
  - `exhibitions.json`: 전시에 `"venue_lat"`, `"venue_lng"`, `"venue_radius_m"`(생략 시 300), 작품 항목에 `"promo": true`
  - `parse_exhibition`이 돌려주는 전시 값에 위 3개, 작품 항목에 `"is_promo"` 추가

- [ ] **Step 1: 실패하는 테스트 추가**

```python
def test_parse_exhibition_reads_venue_and_promo():
    values, items = parse_exhibition({**ENTRY, "venue_lat": 37.5239, "venue_lng": 126.9803,
                                      "artworks": [{"slug": "a", "promo": True}, "b"]})
    assert (values["venue_lat"], values["venue_lng"], values["venue_radius_m"]) == (37.5239, 126.9803, 300)
    assert [i["is_promo"] for i in items] == [True, False]

def test_parse_exhibition_without_venue_stays_locked():
    values, _ = parse_exhibition(ENTRY)
    assert values["venue_lat"] is None and values["venue_lng"] is None

@pytest.mark.parametrize("bad", [{"venue_lat": 91, "venue_lng": 0}, {"venue_lat": 0, "venue_lng": 181},
                                 {"venue_lat": 37.5}, {"venue_lat": 37.5, "venue_lng": 127, "venue_radius_m": 0}])
def test_parse_exhibition_rejects_bad_venue(bad):
    with pytest.raises(ValueError):
        parse_exhibition({**ENTRY, **bad})
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — 마이그레이션은 `0013` 형식을 따른다. `is_promo`·`venue_radius_m`은 `server_default`를 준다(벡터 열이 아니므로 `ADD COLUMN NOT NULL`이 안전하다). `load()`의 `FIELDS`와 `ExhibitionArtwork(...)` 생성에 새 값을 넣는다.
- [ ] **Step 4: 통과 확인** — pytest·ruff
- [ ] **Step 5: 예시 전시 값 넣기** — `proposals/yi-in-sang-2026/data/mappings/exhibitions.json`에 국립중앙박물관 좌표(`37.5239, 126.9803`, 반경 300)와 관람 순서 앞 3점에 `"promo": true`.
- [ ] **Step 6: DB 적용 (사용자 확인 후 실행)** — 본 DB: `alembic upgrade head`. 전시 DB: 저장소 루트에서 `source proposals/yi-in-sang-2026/env.sh` 후 `backend/`에서 `alembic upgrade head` → `python -m scripts.load_exhibitions`. 확인: 두 DB 모두 리비전 `20261203_0014`, 전시 DB의 `exhibition_artworks`에 `is_promo=1` 3건, 본 DB의 `exhibitions` 0건.
- [ ] **Step 7: 커밋** — `feat(api): exhibition venue location and promo flag`

### Task 3: 위치 판정과 통행증

**Files:**
- Create: `backend/app/exhibitions/gate.py`
- Test: `backend/tests/test_exhibition_gate.py`

**Interfaces:**
- Produces:
  - `gate.distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float`(하버사인)
  - `gate.is_inside(*, venue_lat: float, venue_lng: float, radius_m: int, lat: float, lng: float, accuracy: float) -> bool` — `accuracy`가 유한한 0 이상 500 이하가 아니면 False. 통과 조건 `distance − accuracy ≤ radius`.
  - `gate.issue(slug: str, secret: str, now: datetime) -> tuple[str, datetime]` — 토큰 `"{slug}.{만료 epoch 초}.{HMAC-SHA256 hex}"`, 만료 = now + 2시간
  - `gate.is_valid(token: str | None, slug: str, secret: str, now: datetime) -> bool` — `hmac.compare_digest`로 비교. None·형식 오류·다른 slug·만료·변조는 False.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
VENUE = dict(venue_lat=37.5239, venue_lng=126.9803, radius_m=300)

def test_inside_at_venue():
    assert is_inside(**VENUE, lat=37.5240, lng=126.9805, accuracy=20)

def test_outside_far_away():                      # 서울시청, 약 5km
    assert not is_inside(**VENUE, lat=37.5663, lng=126.9779, accuracy=20)

def test_indoor_error_is_given_as_margin():       # 약 400m 떨어졌지만 오차 150m
    assert is_inside(**VENUE, lat=37.5275, lng=126.9803, accuracy=150)

@pytest.mark.parametrize("accuracy", [-1, 501, float("nan"), float("inf")])
def test_bad_accuracy_never_passes(accuracy):
    assert not is_inside(**VENUE, lat=37.5239, lng=126.9803, accuracy=accuracy)

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)

def test_pass_round_trip_and_expiry():
    token, expires = issue("a", "secret", NOW)
    assert expires == NOW + timedelta(hours=2)
    assert is_valid(token, "a", "secret", NOW + timedelta(minutes=119))
    assert not is_valid(token, "a", "secret", NOW + timedelta(minutes=121))

def test_pass_rejects_other_exhibition_tampering_and_garbage():
    token, _ = issue("a", "secret", NOW)
    assert not is_valid(token, "b", "secret", NOW)
    assert not is_valid(token, "a", "other-secret", NOW)
    slug, exp, sig = token.split(".")
    assert not is_valid(f"{slug}.{int(exp) + 9999}.{sig}", "a", "secret", NOW)
    for junk in (None, "", "a.b", "a.x.y", "a.1.2.3"):
        assert not is_valid(junk, "a", "secret", NOW)
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — 표준 라이브러리(`math`, `hmac`, `hashlib`)만 쓴다.
- [ ] **Step 4: 통과 확인** — pytest·ruff
- [ ] **Step 5: 커밋** — `feat(api): venue distance check and signed exhibition pass`

### Task 4: 전시 API (`/api/exhibitions`, `/api/x/{slug}/...`)

**Files:**
- Create: `backend/app/api/routes/exhibition_sites.py`
- Modify: `backend/app/api/routes/exhibitions.py`(목록을 등록부 기준으로, `/exhibitions/{slug}` 삭제), `backend/app/api/router.py`, `backend/app/services/exhibition_service.py`, `backend/app/repositories/exhibition_repository.py`, `backend/app/schemas/exhibition.py`, `backend/app/main.py`(CORS `allow_headers`에 `X-Exhibition-Pass`), `docs/api.md`
- Test: `backend/tests/test_exhibition_sites.py`

**Interfaces:**
- Consumes: Task 1 `registry.sites/session_factory/use/current`, Task 2 모델 열, Task 3 `gate.is_inside/issue/is_valid`, 기존 `docent_stream.answer_events(db, artwork_id=, body=, user_id=)`, `catalog_service.get_artwork`
- Produces (응답 형태는 프론트가 그대로 쓴다):
  - `GET /api/exhibitions` → `list[ExhibitionCard]`. 카드에 `promo_artworks: list[ExhibitionArtworkCard]` 추가, 작품 카드에 `is_promo: bool` 추가. 등록된 사이트마다 전시 DB에서 진행 중인 전시를 모은다. 사이트 하나가 실패(DB 오류 등)하면 경고 로그를 남기고 그 사이트만 뺀다.
  - `GET /api/x/{slug}` → `ExhibitionDetail` + `unlocked: bool`. 잠김이면 `artworks`는 홍보용만.
  - `POST /api/x/{slug}/enter` 본문 `{lat: float(-90~90), lng: float(-180~180), accuracy: float}` → `{"pass": str, "expires_at": datetime}`. 반경 밖이거나 좌표 없는 전시는 403 `"전시장 안에서만 전체 가이드를 열 수 있어요."`.
  - `GET /api/x/{slug}/artworks/{id}` → `ArtworkDetail` + `is_promo: bool`, `unlocked: bool`. 전시에 속하지 않은 작품은 404. 잠김 + 홍보용이면 `description`을 짧은 소개로 줄인다(기존 `scripts.preprocess.first_sentences(text, 2)` 사용). 잠김 + 홍보용 아님이면 403.
  - `GET /api/x/{slug}/images/{filename}?pass=` → 파일 응답. `filename`은 그 전시 작품의 `image_url` 끝 이름과 일치해야 한다(DB 조회로 확인, 아니면 404). 홍보용이 아니면 통행증 필수.
  - `POST /api/x/{slug}/artworks/{id}/chat/stream` → 기존 SSE와 같은 프레임. 통행증 필수(홍보용도). `user_id=None`, 컬렉션 제안 없음.
  - 모든 `/x/{slug}` 응답과 `promo_artworks`의 `image_url`은 `/api/x/{slug}/images/{파일 이름}`으로 바꾼다.
  - 통행증은 헤더 `X-Exhibition-Pass`(이미지만 쿼리 `pass`). 등록되지 않은 slug·기간 밖 전시는 모든 경로가 404. 전시가 등록됐는데 `EXHIBITION_PASS_SECRET`이 없으면 `enter`는 503.
  - 순수 함수(테스트 대상): `exhibition_service.visible(artworks: list[ExhibitionArtworkCard], unlocked: bool) -> list[ExhibitionArtworkCard]`, `exhibition_service.site_image_url(slug: str, image_url: str | None) -> str | None`
- 구현 메모: `/x/{slug}` 경로들은 **async 의존성**에서 사이트를 찾아 `registry.current`를 설정하고(동기 의존성은 스레드에서 돌아 값이 요청으로 전파되지 않는다), `session_factory(site)()`로 세션을 연다. 스트리밍 제너레이터 안에서도 `with registry.use(site):`로 한 번 더 감싼다.

- [ ] **Step 1: 실패하는 테스트 작성** — FastAPI `TestClient`와 `app.dependency_overrides`로 사이트·세션 의존성을 가짜로 바꿔 DB 없이 검증한다.

```python
def test_exhibitions_list_is_empty_when_none_registered(client):      # EXHIBITION_DIRS 없음
    assert client.get("/api/exhibitions").json() == []

def test_unknown_slug_is_404(client):
    assert client.get("/api/x/nope").status_code == 404

def test_visible_hides_non_promo_when_locked():
    cards = [card(1, is_promo=True), card(2, is_promo=False)]
    assert [c.id for c in visible(cards, unlocked=False)] == [1]
    assert [c.id for c in visible(cards, unlocked=True)] == [1, 2]

def test_site_image_url_points_at_gated_route():
    assert site_image_url("s", "/images/exhibitions/s/a.jpg") == "/api/x/s/images/a.jpg"
    assert site_image_url("s", None) is None

def test_chat_requires_pass_even_for_promo(site_client):
    r = site_client.post("/api/x/s/artworks/1/chat/stream", json={"question": "언제 그렸나요?", "history": []})
    assert r.status_code == 403

def test_non_promo_artwork_and_image_need_pass(site_client):
    assert site_client.get("/api/x/s/artworks/2").status_code == 403
    assert site_client.get("/api/x/s/images/b.jpg").status_code == 403

def test_image_name_outside_exhibition_is_404(site_client):
    assert site_client.get("/api/x/s/images/..%2F..%2F.env").status_code == 404

def test_enter_outside_radius_is_403_and_bad_input_is_422(site_client):
    assert site_client.post("/api/x/s/enter", json={"lat": 37.5663, "lng": 126.9779, "accuracy": 20}).status_code == 403
    assert site_client.post("/api/x/s/enter", json={"lat": 999, "lng": 0, "accuracy": 20}).status_code == 422

def test_enter_inside_returns_pass_that_unlocks(site_client):
    token = site_client.post("/api/x/s/enter", json={"lat": 37.5239, "lng": 126.9803, "accuracy": 20}).json()["pass"]
    r = site_client.get("/api/x/s", headers={"X-Exhibition-Pass": token})
    assert r.json()["unlocked"] is True and len(r.json()["artworks"]) == 2

def test_ended_exhibition_is_404_even_with_pass(ended_site_client, valid_pass):
    assert ended_site_client.get("/api/x/s", headers={"X-Exhibition-Pass": valid_pass}).status_code == 404
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — 위 Interfaces대로. 저장소 조회는 `exhibition_repository`에 더한다(전시의 작품 한 건 + `is_promo`, 이미지 파일 이름으로 작품 찾기).
- [ ] **Step 4: 통과 확인** — 새 테스트 PASS, 전체 pytest에서 새 실패 없음, ruff 통과
- [ ] **Step 5: `docs/api.md`에 새 경로와 삭제된 경로를 적는다**
- [ ] **Step 6: 커밋** — `feat(api): location-gated exhibition routes on the main server`

### Task 5: 프론트 — API·모델·위치·통행증 보관

**Files:**
- Create: `frontend/lib/exhibition_access.dart`
- Modify: `frontend/lib/api/artlog_api.dart`, `frontend/lib/exhibition.dart`, `frontend/pubspec.yaml`(`web` 추가)

**Interfaces:**
- Consumes: Task 4의 경로·응답 형태
- Produces:
  - `Exhibition`에 `promoArtworks: List<ExhibitionArtwork>`, `unlocked: bool` 추가. `ExhibitionArtwork`에 `isPromo: bool` 추가.
  - `ExhibitionAccess`(`exhibition_access.dart`): `static String? passFor(String slug)`, `static void save(String slug, String pass)`, `static void clear(String slug)` — `window.sessionStorage`의 키 `exhibition-pass:<slug>`.
  - `Future<({double lat, double lng, double accuracy})> currentPosition()` — `navigator.geolocation.getCurrentPosition`(고정밀, 제한 시간 10초). 실패는 `LocationFailure`(enum `denied`·`unavailable`·`timeout`·`unsupported`)를 던진다.
  - `ArtlogApi`: `exhibition(String slug)`(경로 `x/<slug>`, 보관된 통행증을 `X-Exhibition-Pass`로 보냄), `enterExhibition(String slug, {required double lat, required double lng, required double accuracy}) → Future<String>`, `exhibitionArtwork(String slug, String id) → Future<Artwork>`, `chatStream(..., String? exhibition)` — `exhibition`이 있으면 경로 `x/<slug>/artworks/<id>/chat/stream`과 통행증 헤더를 쓴다.
  - `/api/`로 시작하는 `image_url`은 API 주소를 앞에 붙이고, 통행증이 있으면 `?pass=`를 붙인다(전시 모델 파싱에서 처리).
  - 전시 경로에서 서버가 403을 주면 `ExhibitionAccess.clear(slug)`를 호출한다(만료 통행증 정리).

- [ ] **Step 1: 구현** — 위 Interfaces대로. `_request`에 추가 헤더를 넘길 수 있게 선택 인자를 더한다.
- [ ] **Step 2: 확인** — `cd frontend && .vercel/cache/flutter/bin/flutter analyze` → 문제 0건
- [ ] **Step 3: 커밋** — `feat(web): exhibition access client (location, pass, gated API)`

### Task 6: 프론트 — 전시 화면 잠금·열림, 전시 작품 화면

**Files:**
- Create: `frontend/lib/pages/exhibition_artwork_page.dart`
- Modify: `frontend/lib/pages/exhibition_page.dart`(`ExhibitionPage`), `frontend/lib/ui/docent_chat.dart`, `frontend/lib/main.dart`(라우트 `/exhibition/:slug/artwork/:id`)

**Interfaces:**
- Consumes: Task 5 전부
- Produces:
  - `DocentChat(art, {String? exhibition})` — `exhibition`이 있으면 `api.chatStream(..., exhibition: slug)`를 쓰고, 서버 대화 기록 불러오기·초기화 호출·컬렉션 제안을 하지 않는다.
  - `ExhibitionArtworkPage(slug, id)` — 이미지·기본 정보·설명과, 열림 상태일 때만 `DocentChat(art, exhibition: slug)`. 좋아요·일기·컬렉션 버튼은 없다.
- 화면 동작(문구는 그대로 쓴다):
  - 잠김: 전시 소개 + 홍보용 작품 + 버튼 **"전시장에 계신가요? 위치를 확인하고 전체 가이드 열기"**. 위치 권한은 버튼을 누를 때만 요청한다.
  - 통과: 통행증을 저장하고 전시를 다시 불러와 관람 순서의 전체 작품을 보인다.
  - 실패 안내: 반경 밖 "전시장 안에서만 전체 가이드를 열 수 있어요." / 권한 거부 "위치 권한이 꺼져 있어요. 브라우저 설정에서 위치를 허용한 뒤 다시 눌러 주세요." / 시간 초과·불가 "위치를 확인하지 못했어요. 잠시 후 다시 시도해 주세요." / 미지원 "이 브라우저에서는 위치를 확인할 수 없어요."
  - 열림 상태에서 서버가 403을 주면(통행증 만료) 잠김 화면으로 돌아가 "전시장 위치를 다시 확인해 주세요."를 보인다.
  - 화면 아래 **"도슨톡 둘러보기"** 링크 → `/gallery`.
  - 작품을 누르면 `/exhibition/<slug>/artwork/<id>`로 간다. 잠김 상태의 홍보용 작품은 짧은 소개와 "해설 전문과 도슨트 대화는 전시장에서 열려요." 안내만 보인다.
- 디자인: 기존 어두운 전시장 톤과 `exhibition_page.dart`의 구성 요소를 따른다. 장식용 아이콘·반복 애니메이션은 쓰지 않는다(DECISIONS).

- [ ] **Step 1: 구현**
- [ ] **Step 2: 확인** — `flutter analyze` 0건
- [ ] **Step 3: 커밋** — `feat(web): location-gated exhibition guide and exhibition artwork page`

### Task 7: 프론트 — 메인의 "진행 중인 전시" 코너에 홍보용 작품

**Files:**
- Modify: `frontend/lib/pages/exhibition_page.dart`(`MuseumsAndExhibitions`, `_ExhibitionEntry`)

**Interfaces:**
- Consumes: `Exhibition.promoArtworks`(Task 5)

- [ ] **Step 1: 구현** — 메인(`gallery_page.dart`가 이미 `MuseumsAndExhibitions`를 띄운다)의 전시 항목에 홍보용 작품 썸네일(최대 4점)과 "전시 보기" 버튼을 더한다. 썸네일은 전시 작품 화면으로, 버튼은 전시 화면으로 간다. 전시가 없으면 지금처럼 코너가 보이지 않아야 한다.
- [ ] **Step 2: 확인** — `flutter analyze` 0건
- [ ] **Step 3: 커밋** — `feat(web): promo artworks in the ongoing exhibition corner`

### Task 8: 로컬 확인과 문서

**Files:**
- Modify: `proposals/README.md`(깃 제외), `docs/HANDOFF.md`, `docs/DECISIONS.md`, `docs/architecture.md`(전시 절 추가), `infra/README.md`(환경변수 표)

- [ ] **Step 1: 서버 실행 (사용자 확인 후)** — 루트 `.env`에 `EXHIBITION_DIRS=proposals/yi-in-sang-2026`, `EXHIBITION_PASS_SECRET=<사용자가 넣는 임의 문자열>`을 넣고, 전시 전용으로 떠 있는 8010 서버를 끈 뒤 `env.sh` 없이 `backend/`에서 `uvicorn app.main:app --host 127.0.0.1 --port 8010`을 띄운다.
- [ ] **Step 2: API 확인** — `curl`로: `/api/artists`가 10명, `/api/exhibitions`가 이인상전 1건과 홍보용 3점, `/api/x/yi-in-sang-2026`이 `unlocked:false`·작품 3점, 홍보용이 아닌 작품·대화가 403, 박물관 좌표로 `enter` 후 받은 통행증으로 전체 작품(12점)이 보이는지.
- [ ] **Step 3: 화면 확인** — `proposals/README.md`의 미리보기 빌드 명령으로 다시 빌드한다. 브라우저 개발자 도구의 위치 설정으로 (가) 박물관 좌표 → 전체 가이드 열림 (나) 다른 좌표 → 안내 문구와 홍보용 유지 (다) 권한 거부 → 안내 문구를 확인한다. 메인에 작가 10명 작품과 전시 코너가 함께 보여야 한다.
- [ ] **Step 4: 전시 끄기 확인** — `EXHIBITION_DIRS`를 비우고 재시작 → `/api/exhibitions`가 `[]`, 메인에 코너 없음, 기존 화면 정상.
- [ ] **Step 5: 문서 갱신** — `proposals/README.md`의 "미리보기"·"협업이 승인되면"·삭제 절차를 한 서버 방식으로 고친다. HANDOFF에 변경·검증·미완료·다음 작업을, DECISIONS에 결정(위치 잠금, QR 제외, 한 서버 다중 DB, 전시 작품 기록 미저장)을 적는다.
- [ ] **Step 6: 커밋** — `docs: exhibition corner, location gate and per-exhibition DB`

## 알려 둘 것 (계획 범위 밖)

- 이인상 전시 DB의 해설 문서는 아직 검수 대기라 청크가 없다. 사용자가 검수를 승인하고 전시 DB에 `build_chunks` → `build_artwork_embeddings` → `sync_chroma --reset`을 돌리기 전에는, 열린 상태에서도 도슨트가 "자료로 확인이 어렵다"고 답한다.
- 운영 배포에서 전시 폴더(이미지·Chroma)를 서버에 어떻게 올릴지는 협업 확정 후 정한다.
