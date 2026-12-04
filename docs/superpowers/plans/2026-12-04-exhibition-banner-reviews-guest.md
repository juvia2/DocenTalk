# 메인 전시 배너 · 전시 관람평 · 손님 계정 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 메인 첫 화면 가까이에 전시 배너를 크게 보이고, 위치 확인 순간 손님 계정을 자동으로 만들어 관람을 기록하며, 관람이 확인된 회원만 전시 관람평(전시당 한 편, 관람 후 30일, 별점 없음)을 남기게 한다. 관람평과 전시 기본 정보는 본 DB에 남아 전시 DB를 지운 뒤에도 유지된다.

**Architecture:** 본 DB에 `exhibition_records`·`exhibition_visits`·`exhibition_reviews`와 `users.is_guest`를 더한다. 서버 인증은 Firebase 익명 토큰을 손님 사용자로 만들고, 기존 `CurrentUser`는 손님을 거절하며 `OptionalUser`는 손님을 익명으로 본다. 전시 경로만 새 `Visitor`(손님 포함) 의존성을 쓴다. 프론트는 손님을 "로그인 안 함"으로 보이게 하고, 회원 기능에서 Google·이메일을 손님 계정에 연결한다.

**Tech Stack:** FastAPI · SQLAlchemy · Alembic · TiDB · Firebase Auth(Admin SDK / firebase_auth web) · Flutter Web · pytest

**Spec:** `docs/superpowers/specs/2026-12-04-exhibition-banner-reviews-guest-design.md` (앞선 설계 `2026-12-03-exhibition-corner-location-gate-design.md` 위에 쌓는다)

## Global Constraints

- 브랜치 `feat/exhibition-corner`에서 이어간다. 커밋은 사용자가 요청할 때만 한다. 각 작업의 커밋 단계는 사용자 확인 후 실행한다.
- 본 DB 마이그레이션 적용(`alembic upgrade head`)은 사용자 확인 후. 운영 배포는 하지 않는다.
- 별점 없음. 관람평은 전시당 한 사람 한 편, 1~1000자, 항상 공개, 가장 최근 관람일로부터 30일까지 작성·수정 가능(관람일 포함, 예: 12-04 관람 → 2027-01-03까지).
- 관람평은 회원(손님 아님)이면서 그 전시 관람 기록이 있어야 쓴다. 작품평(`diary_entries`)은 지금 그대로이고 전시 작품에는 받지 않는다.
- 위치 좌표는 어디에도 저장하지 않는다. 관람 기록은 (사용자, 전시 slug, 관람일)만.
- 손님 닉네임 "관람객 " + 숫자 4자리. 손님은 화면에서 로그인하지 않은 상태로 보인다.
- 문구(그대로): 손님 거절 "관람 기록을 이어서 저장하려면 계정을 연결해 주세요." / 관람 기록 없음 "전시장에서 위치를 확인한 분만 남길 수 있어요" / 기한 지남 "관람 후 30일이 지나 남길 수 없어요" / 앱 내부 브라우저 "이 화면에서는 Google 로그인이 막혀 있어요. 기본 브라우저로 열어 주세요."
- 새 패키지 추가 없음. 카카오 로그인 없음. `data/`, `docs/eval/*.json` 수정 없음. `proposals/`는 깃 제외. 비밀값 출력·커밋 없음.
- 명령은 `backend/`에서: 테스트 `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 pytest -q`, 린트 `... ruff check .`. Flutter는 `frontend/.vercel/cache/flutter/bin/flutter analyze`. 기존 `tests/test_classifier.py` 8건 실패는 범위 밖, 새 실패 없음.
- 인증 변경이므로 구현 후 `/codex:adversarial-review`(사용자 확인 후, 코드가 OpenAI로 전송됨).

## Review Focus

1. 손님 토큰으로 회원 전용 경로(좋아요·감상평·컬렉션·팔로우·프로필·내 서재·관람평 쓰기)를 부르면 → 403, 데이터 변경 없음. (Task 2 테스트로 대표 경로 확인)
2. 손님 계정을 Google에 연결한 직후 첫 요청(같은 UID, 이메일 생김) → 같은 사용자 행이 회원으로 바뀌고 관람 기록 유지. (Task 2)
3. 옮기기 코드: 만료·위조·다른 사람 것·두 번째 사용·손님이 아닌 사용자의 코드 → 거절, 관람 기록 이동 없음. (Task 4)
4. 관람 기록이 여러 날이면 가장 최근 관람일 기준 30일, 경계일 당일은 허용·다음 날은 거절. (Task 4)
5. 전시 DB가 지워져 `/api/x/{slug}`가 404여도 `/api/exhibitions/{slug}`와 관람평 목록은 응답하고, 화면은 "종료된 전시"를 보인다. (Task 4, Task 7)

---

### Task 1: 본 DB 스키마 (손님·전시 기록·관람·관람평)와 전시 정보 열

**Files:**
- Create: `backend/app/models/exhibition_community.py`, `backend/alembic/versions/20261204_0015_exhibition_reviews_guests.py`
- Modify: `backend/app/models/user.py`, `backend/app/models/exhibition.py`, `backend/app/models/__init__.py`, `backend/scripts/load_exhibitions.py`, `backend/alembic/README.md`
- Test: `backend/tests/test_exhibitions.py`

**Interfaces:**
- Produces:
  - `User.email: str | None`(NULL 허용, UNIQUE 유지), `User.is_guest: bool`(기본 False, `server_default 0`)
  - `ExhibitionRecord`(`exhibition_records`): `id`, `slug`(String 120, UNIQUE), `title`, `organizer: str|None`, `venue_name: str|None`, `start_date`, `end_date`, `created_at`, `updated_at`
  - `ExhibitionVisit`(`exhibition_visits`): `id`, `user_id`(FK users CASCADE), `exhibition_slug`, `visited_on: date`, `created_at`; UNIQUE(`user_id`,`exhibition_slug`,`visited_on`) 이름 `uq_exhibition_visit`
  - `ExhibitionReview`(`exhibition_reviews`): `id`, `user_id`(FK users CASCADE), `exhibition_slug`, `content: Text`, `created_at`, `updated_at`; UNIQUE(`user_id`,`exhibition_slug`) 이름 `uq_exhibition_review`; 인덱스 (`exhibition_slug`,`id`)
  - 전시 DB 쪽 `Exhibition`에 `organizer: str|None`, `poster: str|None`(파일 이름), `poster_credit: str|None`
  - `parse_exhibition`이 `organizer`·`poster`·`poster_credit`을 읽는다. `poster`는 `/`·`\`·`..`가 없는 파일 이름이어야 하며 아니면 ValueError.

- [ ] **Step 1: 실패하는 테스트 추가** (`tests/test_exhibitions.py`)
```python
def test_parse_exhibition_reads_organizer_and_poster():
    values, _ = parse_exhibition({**ENTRY, "organizer": "국립중앙박물관", "poster": "poster.jpg", "poster_credit": "ⓒ 국립중앙박물관"})
    assert (values["organizer"], values["poster"], values["poster_credit"]) == ("국립중앙박물관", "poster.jpg", "ⓒ 국립중앙박물관")

@pytest.mark.parametrize("bad", ["../x.jpg", "a/b.jpg", "a\\b.jpg"])
def test_parse_exhibition_rejects_poster_path(bad):
    with pytest.raises(ValueError):
        parse_exhibition({**ENTRY, "poster": bad})
```
- [ ] **Step 2: 실패 확인** — `pytest tests/test_exhibitions.py -q` → 새 테스트 FAIL
- [ ] **Step 3: 구현** — 모델·`parse_exhibition`·`FIELDS`. 마이그레이션 `20261204_0015`(down `20261203_0014`)는 `0014` 형식: `users.email` NULL 허용·`users.is_guest` 추가, `exhibitions`에 3열, 새 테이블 3개(utf8mb4 옵션). README 리비전 표에 한 줄.
- [ ] **Step 4: 통과 확인** — pytest·ruff, `alembic heads` → `20261204_0015 (head)`
- [ ] **Step 5: 커밋(사용자 확인 후)** — `feat(api): schema for guest users, exhibition records, visits and reviews`

### Task 2: 손님 인증 (`Visitor`, 회원 전용 거절, 손님 → 회원 전환)

**Files:**
- Modify: `backend/app/core/auth.py`, `backend/app/repositories/user_repository.py`
- Test: `backend/tests/test_guest_auth.py`

**Interfaces:**
- Produces:
  - `auth.identity_from_claims(claims: dict) -> tuple[bool, str | None, str]` — (is_guest, email, nickname). `claims["firebase"]["sign_in_provider"] == "anonymous"`이면 `(True, None, "")`. 아니면 지금의 uid·email 검증을 그대로 하고 실패 시 ValueError.
  - `user_repository.get_or_create_guest(db, *, firebase_uid: str) -> User` — 닉네임 `f"관람객 {secrets.randbelow(10000):04d}"`, `is_guest=True`, `email=None`
  - `user_repository.upgrade_guest(db, user: User, *, email: str, nickname: str) -> User` — 같은 UID로 회원 토큰이 오면 `is_guest=False`와 이메일·닉네임을 채운다(이미 회원이면 그대로).
  - `auth.require_member(user: User) -> User` — 손님이면 `HTTPException(403, "관람 기록을 이어서 저장하려면 계정을 연결해 주세요.")`
  - `get_current_user` = 토큰 필수 + `require_member`. `get_optional_user` = 손님이면 None. 새 `get_visitor`(토큰 필수, 손님·회원 모두) → `Visitor = Annotated[User, Depends(get_visitor)]`
  - `AUTH_MODE=dev`는 지금처럼 항상 회원(개발 사용자).

- [ ] **Step 1: 실패하는 테스트 작성** (DB 없이, 가짜 User 객체와 `TestClient` + `dependency_overrides`)
```python
def test_anonymous_claims_make_a_guest():
    assert identity_from_claims({"uid": "u", "firebase": {"sign_in_provider": "anonymous"}}) == (True, None, "")

def test_member_claims_still_require_email():
    with pytest.raises(ValueError):
        identity_from_claims({"uid": "u", "firebase": {"sign_in_provider": "google.com"}})

def test_require_member_rejects_guest():
    with pytest.raises(HTTPException) as e:
        require_member(SimpleNamespace(is_guest=True))
    assert e.value.status_code == 403

def test_optional_user_treats_guest_as_anonymous(monkeypatch): ...   # _resolve_user 를 손님으로 바꿔 get_optional_user 가 None
def test_guest_token_is_rejected_by_member_routes(client_as_guest):    # bearer 아무 값 + _resolve_user 손님
    assert client_as_guest.put("/api/artworks/1/like").status_code == 403
    assert client_as_guest.get("/api/me/collections").status_code == 403
```
- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — `_resolve_user`는 `identity_from_claims` 결과로 손님이면 `get_or_create_guest`, 회원이면 기존 `get_or_create_by_firebase_uid` 뒤 `user.is_guest`면 `upgrade_guest`. 회원 생성 경로에서 이메일이 이미 다른 행에 있으면 지금과 같이 실패한다(바꾸지 않음).
- [ ] **Step 4: 통과 확인** — 새 테스트 PASS, 전체 pytest 새 실패 없음, ruff
- [ ] **Step 5: 커밋(사용자 확인 후)** — `feat(api): anonymous guest users that member-only routes reject`

### Task 3: 전시 기록 동기화와 배너 정보 (`organizer`·포스터·관람평 수)

**Files:**
- Create: `backend/app/services/exhibition_record_service.py`
- Modify: `backend/app/services/exhibition_service.py`, `backend/app/schemas/exhibition.py`, `backend/app/api/routes/exhibitions.py`, `backend/app/api/routes/exhibition_sites.py`, `backend/app/main.py`(lifespan)
- Test: `backend/tests/test_exhibition_sites.py`

**Interfaces:**
- Consumes: Task 1 모델, 기존 `View`·`load_view`·`list_open`
- Produces:
  - `ExhibitionCard`에 `organizer: str|None`, `poster_url: str|None`, `poster_credit: str|None`, `review_count: int = 0`. `poster_url`은 `site_image_url(slug, poster)`(포스터 없으면 None).
  - `View`에 `poster: str | None`
  - `exhibition_record_service.ensure(db: Session, card: ExhibitionCard) -> None` — slug로 upsert(제목·주최·장소·기간 갱신)
  - `exhibition_record_service.sync_all() -> None` — 서버 시작 때 등록된 전시마다 전시 DB를 읽어 본 DB에 `ensure`. 실패는 경고 로그만.
  - `exhibition_service.list_open(db: Session)` — 본 DB 세션을 받아 `review_count`를 채운다(`exhibition_reviews` slug별 개수 한 번에).
  - 이미지 경로: 요청 파일 이름이 `view.poster`와 같으면 통행증 없이 내준다.

- [ ] **Step 1: 실패하는 테스트 추가**
```python
def test_poster_is_public_and_listed(site_client):   # view(...) 에 poster="poster.jpg", 파일 생성
    assert site_client.get("/api/x/s/images/poster.jpg").status_code == 200
    assert site_client.get("/api/x/s").json()["poster_url"] == "/api/x/s/images/poster.jpg"

def test_card_without_poster_has_no_poster_url(site_client):
    assert site_client.get("/api/x/s").json()["poster_url"] is None
```
- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — 위 Interfaces. lifespan에서 `await run_in_threadpool(exhibition_record_service.sync_all)`(등록된 전시가 없으면 아무것도 안 함).
- [ ] **Step 4: 통과 확인** — pytest·ruff
- [ ] **Step 5: 예시 값** — `proposals/yi-in-sang-2026/data/mappings/exhibitions.json`에 `"organizer": "국립중앙박물관"`(포스터는 넣지 않음)
- [ ] **Step 6: 커밋(사용자 확인 후)** — `feat(api): exhibition records in the main DB and banner fields`

### Task 4: 관람 기록·관람평 API·손님 기록 옮기기

**Files:**
- Create: `backend/app/services/exhibition_review_service.py`, `backend/app/api/routes/exhibition_reviews.py`, `backend/app/schemas/exhibition_review.py`
- Modify: `backend/app/api/routes/exhibition_sites.py`(`enter`), `backend/app/api/router.py`, `docs/api.md`
- Test: `backend/tests/test_exhibition_reviews.py`

**Interfaces:**
- Consumes: Task 1 모델, Task 2 `Visitor`·`CurrentUser`, Task 3 `exhibition_record_service.ensure`
- Produces:
  - `enter`는 `Visitor`를 받는다(토큰 없으면 401). 통과 시 `ensure(main_db, view.card)` 후 `record_visit(main_db, user_id, slug, today)`(같은 날 중복은 무시).
  - 순수 함수: `review_status(*, is_guest: bool, visits: list[date], today: date) -> Literal["ok","guest","not_visited","expired"]` — `WRITE_WINDOW_DAYS = 30`, 허용 조건 `today <= max(visits) + timedelta(days=30)`
  - 스키마: `ExhibitionRecordOut(slug, title, organizer, venue_name, start_date, end_date, review_count)`, `ReviewOut(id, author_nickname, author_public_id, content, created_at, edited: bool)`, `ReviewFeed(items: list[ReviewOut], next_cursor: int|None)`, `MyReview(review: ReviewOut|None, can_write: bool, reason: str|None)`, `ReviewWrite(content: str, 1~1000자, 앞뒤 공백 제거 후 빈 값 거절)`, `VisitOut(slug, title, venue_name, visited_on, has_review)`
  - 경로:
    - `GET /api/exhibitions/{slug}` → `ExhibitionRecordOut`(본 DB, 없으면 404)
    - `GET /api/exhibitions/{slug}/reviews?limit=12&before_id=` → `ReviewFeed`(최신순, `Cache-Control: no-store`, 기존 `diary/feed`와 같은 커서 방식)
    - `GET /api/exhibitions/{slug}/reviews/me`(Visitor) → `MyReview`
    - `PUT /api/exhibitions/{slug}/reviews/me`(CurrentUser) → `ReviewOut`; `review_status`가 ok가 아니면 403과 해당 문구
    - `DELETE /api/exhibitions/{slug}/reviews/me`(CurrentUser) → 204
    - `GET /api/me/exhibition-visits`(CurrentUser) → `list[VisitOut]`(최근 관람순, 전시별 한 줄)
    - `POST /api/me/guest-transfer`(Visitor, 손님만, 회원이면 400) → `{"code": str}` — `"{guest_user_id}.{만료 epoch}.{HMAC}"`, 10분, 키는 `EXHIBITION_PASS_SECRET`에 목적 문자열 `"guest-transfer:"`를 붙여 HMAC
    - `POST /api/me/guest-transfer/claim`(CurrentUser) `{code}` → 204. 코드 검증 후 손님의 관람 기록을 회원에게 복사(중복 무시)하고 손님 사용자를 지운다. 손님이 없거나 이미 지워졌으면 410.

- [ ] **Step 1: 실패하는 테스트 작성**
```python
D = date(2026, 12, 4)
def test_review_window_counts_from_latest_visit():
    assert review_status(is_guest=False, visits=[D], today=D + timedelta(days=30)) == "ok"
    assert review_status(is_guest=False, visits=[D], today=D + timedelta(days=31)) == "expired"
    assert review_status(is_guest=False, visits=[D - timedelta(days=60), D], today=D + timedelta(days=10)) == "ok"
def test_review_needs_visit_and_member():
    assert review_status(is_guest=False, visits=[], today=D) == "not_visited"
    assert review_status(is_guest=True, visits=[D], today=D) == "guest"
def test_transfer_code_rejects_expired_forged_and_reused(): ...   # 서명·만료·대상 확인 순수 함수 verify_transfer_code
def test_enter_without_token_is_401(site_client): ...
def test_put_review_rejected_without_visit(client_as_member_no_visit): ...  # 403 + "전시장에서 위치를 확인한 분만 남길 수 있어요"
def test_review_content_blank_or_too_long_is_422(client_as_member): ...
```
- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — DB 조회는 `exhibition_review_service`에. 저장소 함수는 같은 파일 안에 둔다(기존 `repositories/` 패턴을 따르려면 `exhibition_review_repository.py`로 나눠도 된다).
- [ ] **Step 4: 통과 확인** — pytest·ruff
- [ ] **Step 5: `docs/api.md`** — "협업 전시 API" 아래에 관람평·관람 기록·손님 옮기기 경로, `/api/exhibitions/{slug}`가 본 DB 전시 기록이 됐음을 적는다.
- [ ] **Step 6: 커밋(사용자 확인 후)** — `feat(api): visit records, exhibition reviews and guest transfer`

### Task 5: 손님 정리 스크립트

**Files:**
- Create: `backend/scripts/cleanup_guests.py`
- Test: `backend/tests/test_exhibition_reviews.py`(기준일 함수만)

**Interfaces:**
- Produces: `guest_cutoff(today: date, days: int = 90) -> date`; 실행 `python -m scripts.cleanup_guests [--days 90] [--dry-run]` — `is_guest=1`이고 `created_at`과 마지막 관람일이 모두 기준일 이전인 사용자를 지운다(관람 기록은 CASCADE). 지울 수를 먼저 출력한다.

- [ ] **Step 1: 실패하는 테스트** — `assert guest_cutoff(date(2026, 12, 4)) == date(2026, 9, 5)`
- [ ] **Step 2: 실패 확인 → Step 3: 구현 → Step 4: 통과 확인(pytest·ruff)**
- [ ] **Step 5: 커밋(사용자 확인 후)** — `feat(scripts): clean up guests that never linked an account`

### Task 6: 프론트 인증 — 손님 로그인·계정 연결·리디렉트·앱 내부 브라우저

**Files:**
- Modify: `frontend/lib/auth/auth_session.dart`, `frontend/lib/auth/firebase_session.dart`, `frontend/lib/state.dart`, `frontend/lib/ui/design.dart`(`LoginDialog`), `frontend/lib/api/artlog_api.dart`
- Create: `frontend/lib/auth/browser_env.dart`

**Interfaces:**
- Produces:
  - `AuthUser`에 `isGuest: bool`(Firebase `isAnonymous`)
  - `AuthSession`: `Future<void> signInAsGuest()`, `Future<void> signInWithGoogle({required bool redirect})`, `Future<void> linkGoogle({required bool redirect})`, `Future<void> linkEmail(String email, String password)`. `FirebaseSession.initialize`는 `getRedirectResult()`를 한 번 처리한다. 연결 충돌은 `AuthFailure` 하위 `AccountExists`(Google이면 받은 credential을 담음)로 던진다.
  - `browser_env.dart`: `bool get isInAppBrowser`(UA `KAKAOTALK|Instagram|NAVER|FBAN|FBAV|Line/`), `bool get prefersRedirect`(UA `Android|iPhone|iPad|iPod`)
  - `ArtlogState`: `authenticated`는 손님이면 false. `bool get hasVisitor`(손님 포함 로그인). `Future<void> ensureVisitor()` — 로그인 상태가 아니면 `signInAsGuest`. `loginWithGoogle`·`login`·`register`는 손님이면 연결을 시도하고, `AccountExists`면 (1) `api.guestTransferCode()`로 코드를 받아 sessionStorage `guest-transfer`에 두고 (2) 그 계정으로 로그인 (3) 로그인 후 `api.claimGuestTransfer(code)` 뒤 지운다. 리디렉트로 돌아온 뒤에도 같은 키로 (3)을 처리한다.
  - `ArtlogApi`: `guestTransferCode() -> Future<String>`, `claimGuestTransfer(String code)`, `exhibitionRecord(slug)`, `exhibitionReviews(slug, {int? beforeId})`, `myExhibitionReview(slug)`, `saveExhibitionReview(slug, content)`, `deleteExhibitionReview(slug)`, `exhibitionVisits()`. `enterExhibition`은 토큰을 보낸다.
  - `LoginDialog`: 손님일 때 제목 아래 "관람 기록을 이어서 저장하려면 계정을 연결해 주세요." "Google로 계속하기"를 가장 크게. 앱 내부 브라우저에서 Google을 누르면 "이 화면에서는 Google 로그인이 막혀 있어요. 기본 브라우저로 열어 주세요."와 주소 복사 버튼.

- [ ] **Step 1: 구현** — 위 Interfaces. 리디렉트 여부는 `prefersRedirect`.
- [ ] **Step 2: 확인** — `flutter analyze` 0건
- [ ] **Step 3: 커밋(사용자 확인 후)** — `feat(web): guest sign-in, account linking and mobile-friendly Google login`

### Task 7: 프론트 화면 — 메인 배너·관람평·종료된 전시·다녀온 전시

**Files:**
- Create: `frontend/lib/ui/exhibition_banner.dart`, `frontend/lib/ui/exhibition_reviews.dart`
- Modify: `frontend/lib/exhibition.dart`(모델 필드), `frontend/lib/pages/gallery_page.dart`, `frontend/lib/pages/exhibition_page.dart`, `frontend/lib/pages/feed_page.dart`

**Interfaces:**
- Consumes: Task 3·4 응답, Task 6 `ensureVisitor`·`authenticated`·API 메서드
- Produces:
  - `Exhibition`에 `organizer`, `posterUrl`, `posterCredit`, `reviewCount`. 모델 `ExhibitionRecord`, `ExhibitionReview`, `MyExhibitionReview(review, canWrite, reason)`, `ExhibitionVisit`.
  - `ExhibitionBanner()` — `api.exhibitions()`가 비면 `SizedBox.shrink()`. 설계서의 배치(데스크톱 왼쪽 포스터·오른쪽 정보, 모바일 위아래, "지금 열리는 전시"(예시면 "· 예시"), 제목·주최·장소·기간·소개 두 줄·썸네일 최대 4점·"전시 보기"·"관람평 N"). 포스터가 없으면 첫 홍보용 작품 이미지를 같은 자리에 쓴다. 포스터 출처가 있으면 이미지 아래 작게. 여러 전시면 좌우 넘김. `gallery_page`에서 `DailyArtworkHero` 바로 아래에 둔다.
  - `MuseumsAndExhibitions`에서 전시 카드를 빼고 미술관만 남긴다(전시 0개일 때 지금과 동일하게 숨김).
  - `ExhibitionReviews(slug, {bool ended = false})` — 목록(더 보기), 내 관람평 쓰기·고치기·지우기, 막힌 이유 문구(Global Constraints). 손님·비로그인이면 쓰기 버튼이 로그인 창을 연다.
  - 전시 화면: 위치 확인 버튼은 `ensureVisitor()` 후 `enter`. 화면 아래에 `ExhibitionReviews`. `/api/x/{slug}`가 404면 `exhibitionRecord(slug)`를 불러 "종료된 전시" 화면(기본 정보·"전시가 끝나 작품과 해설은 볼 수 없어요."·관람평), 그것도 404면 지금의 안내.
  - 내 피드: 탭 `('exhibitions', '다녀온 전시')` — 관람 기록 목록, 관람평 작성 여부, 전시 화면으로 이동.

- [ ] **Step 1: 구현**
- [ ] **Step 2: 확인** — `flutter analyze` 0건
- [ ] **Step 3: 커밋(사용자 확인 후)** — `feat(web): exhibition banner, reviews, ended exhibitions and visited list`

### Task 8: 로컬 확인과 문서

- [ ] **Step 1: 사용자 작업 안내** — Firebase 콘솔 Authentication > Sign-in method에서 "익명" 사용 설정. 로컬 확인용 빌드는 Firebase 웹 설정 값으로 `AUTH_PROVIDER=firebase`, API는 `AUTH_MODE=firebase`(사용자가 `.env`에 서비스 계정 등 입력).
- [ ] **Step 2: DB (사용자 확인 후)** — 전시 DB와 본 DB에 `alembic upgrade head` → 둘 다 `20261204_0015`. 전시 DB는 `load_exhibitions` 재실행.
- [ ] **Step 3: API 확인** — `/api/exhibitions`에 `organizer`·`poster_url: null`·`review_count`, 토큰 없는 `enter` 401, 손님 토큰으로 `enter` 통과 후 본 DB `exhibition_visits` 1건(좌표 열 없음), 손님으로 관람평 PUT 403, 회원 전환 후 PUT 200, 두 번째 PUT은 수정, `/api/exhibitions/yi-in-sang-2026/reviews`에 1건.
- [ ] **Step 4: 화면 확인** — 메인 히어로 아래 배너(포스터 없음 → 대표 작품), 위치 확인 → 손님 생성(헤더는 로그아웃 상태 유지), 관람평 쓰기 → 계정 연결 → 같은 관람 기록, 이미 있는 계정으로 로그인 → 기록 옮겨짐, `EXHIBITION_DIRS`를 비우고 재시작 → 배너 없음·`/#/exhibition/yi-in-sang-2026`에 "종료된 전시"와 관람평, 모바일 폭에서 Google 리디렉트.
- [ ] **Step 5: 문서** — `docs/HANDOFF.md`(변경·검증·미완료·다음 작업), `docs/DECISIONS.md`(손님 계정 B안, 관람평 자격·30일·한 편·별점 없음, 본 DB에 전시 기본 정보 저장으로 기존 결정 일부 변경), `proposals/README.md`(포스터·주최 필드, 종료 시 관람평은 남는다는 점).
- [ ] **Step 6: 커밋(사용자 확인 후)** — `docs: exhibition banner, reviews and guest accounts`

## 알려 둘 것 (계획 범위 밖)

- 전시 DB의 해설 문서는 아직 검수 대기라, 열린 상태에서도 도슨트는 "자료로 확인이 어렵다"고 답한다(앞선 계획과 같음).
- 포스터 파일은 주최 측 허락을 받은 뒤 넣는다. 지금 이인상 예시는 대표 작품으로 보인다.
