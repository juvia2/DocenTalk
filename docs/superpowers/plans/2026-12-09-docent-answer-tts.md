# 도슨트 답변 소리로 듣기 (TTS) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 도슨트 답변을 문장마다 근거 확인 후 보여 주고, 서비스가 정한 목소리(Google Cloud TTS 무료 사용량 안)로 읽어 준다.

**Architecture:** 모델이 문장 목록(문장마다 근거 자료 번호)을 쓰고, 서버가 문장이 완성될 때마다 검사해 통과한 문장만 SSE `sentence` 이벤트(서명 포함)로 보낸다. 프론트는 서명된 문장을 `POST /api/tts`로 보내 MP3를 받아 순서대로 재생한다. 서버는 날짜별 합성 글자 수를 DB에 세어 무료 사용량의 90% 안에서 멈추고, 그 뒤에는 프론트가 브라우저 기본 음성으로 읽는다.

**Tech Stack:** FastAPI, SQLAlchemy + Alembic(TiDB), langchain-anthropic, httpx, google-auth(firebase-admin 의존성으로 이미 설치됨), Flutter Web + `package:web`, `shared_preferences`.

**Spec:** `docs/superpowers/specs/2026-12-09-docent-answer-tts-design.md`

## Global Constraints
- 새 Python·Dart 패키지를 추가하지 않는다. Google TTS는 REST(`https://texttospeech.googleapis.com/v1/text:synthesize`)를 httpx로 부르고, 인증은 `google.oauth2.service_account.Credentials`(scope `https://www.googleapis.com/auth/cloud-platform`)로 한다.
- 문장 검사 기준(spec 그대로): 자료 번호 1개 이상, 모두 이번 검색 자료 안, URL 없음. 이모지는 `strip_emoji`로 지운다. 떨어진 문장은 화면에도 소리에도 내보내지 않고 `logger.warning`만 남긴다.
- 모든 문장이 떨어지면 `no_evidence(lang)` 한 문장, `refused=True`.
- `ChatResponse.answer`(통과 문장을 공백 하나로 이어 붙인 글)와 `sources`는 유지한다. 저장·평가·출처 표시가 그대로 동작해야 한다.
- 비용 0원: 하루 상한 = `floor(TTS_FREE_CHARS_PER_MONTH * 0.9 / 그달 날짜 수)`. 글자 수는 공백 포함 `len(text)`. 기본 `TTS_FREE_CHARS_PER_MONTH=1000000`(Chirp 3: HD). WaveNet을 고르면 `4000000`.
- 소리 파일은 저장하지 않는다. 재생 속도 조절은 만들지 않는다. 음성 질문(STT)은 만들지 않는다.
- 화면 문구는 한국어·영어 둘 다 `app_ko.arb`·`app_en.arb`에 넣고, 기존 UI 문구 말투(해요체)를 따른다.
- 테스트: `cd backend && UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 pytest -q`, 린트(루트에서): `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 ruff check backend`, 프론트(frontend 폴더에서): `.vercel/cache/flutter/bin/flutter analyze` · `flutter test`.
- 배포 순서: 백엔드 먼저. 예전 프론트는 모르는 `sentence` 이벤트를 무시하고 `done`의 답변을 표시하므로 깨지지 않는다. 운영 배포는 사용자 승인 후.

## Review Focus
1. 모델이 문장 하나 안에 마침표를 여러 번 써도(예: "1890년 2월. 생레미에서.") 그 문장 객체는 한 번만, 완성된 뒤에만 나가야 한다 → Task 3 `test_sentence_is_emitted_once_after_next_item_starts`.
2. 스트림 중간에 모델 연결이 끊기면(마지막 문장이 덜 쓰인 채) 이미 내보낸 문장은 그대로, 덜 쓰인 문장은 내보내지 않는다 → Task 3 `test_partial_last_sentence_is_not_emitted_on_error`.
3. 같은 서명 문장을 반복 요청해도 하루 상한을 넘지 않는다 → Task 4 `test_reserve_never_exceeds_daily_limit`.
4. 읽는 중에 새 질문을 보내거나 다른 작품으로 넘어가면 이전 MP3 재생·미리 받기·기기 음성이 모두 멈추고, 늦게 도착한 이전 MP3가 재생되지 않는다 → Task 6 `stale audio after stop is never played`.
5. 데모 모드·서명 없음·TTS 미설정(503)일 때도 ▶가 동작한다(기기 음성) → Task 6 `falls back to device voice when fetch fails`.

---

### Task 1: 문장 나누기와 서명

**Files:**
- Create: `backend/app/docent/speech.py`
- Modify: `backend/app/core/config.py`, `backend/app/schemas/chat.py`
- Test: `backend/tests/test_docent_speech.py`

**Interfaces:**
- Produces:
  - `class SpokenSentence(BaseModel)` in `app/schemas/chat.py`: `text: str`, `lang: Literal["ko","en"]`, `sig: str`.
  - `ChatResponse.speech: list[SpokenSentence] = []`, `ChatMessageOut.speech: list[SpokenSentence] = []`.
  - `split_sentences(text: str) -> list[str]` — `.` `?` `!` `。` 뒤 공백, 또는 줄바꿈에서 나눈다. 빈 조각은 버린다. 뒤에 공백이 없는 마침표(`1.5`)에서는 나누지 않는다.
  - `sign(text: str, lang: str) -> str` — HMAC-SHA256(`TTS_SECRET`, `f"{lang}\n{text}"`) hex. 비밀키가 없으면 `""`.
  - `verify(text: str, lang: str, sig: str) -> bool` — `hmac.compare_digest`. 비밀키가 없거나 `sig==""`면 False.
  - `spoken(text: str, lang: str) -> SpokenSentence`, `speech_for(answer: str, lang: str) -> list[SpokenSentence]`(= `split_sentences` 후 각각 `spoken`).
  - Settings 추가: `tts_secret: SecretStr | None`(`TTS_SECRET`), `tts_voice_ko: str = ""`(`TTS_VOICE_KO`), `tts_voice_en: str = ""`(`TTS_VOICE_EN`), `tts_free_chars_per_month: int = 1_000_000`(`TTS_FREE_CHARS_PER_MONTH`).

- [ ] **Step 1: 실패하는 테스트 작성**
```python
def test_split_keeps_decimals_and_splits_on_sentence_ends():
    assert split_sentences("1.5m 크기다. 왜일까? 답은\n여기!") == ["1.5m 크기다.", "왜일까?", "답은", "여기!"]

def test_sign_round_trip_and_lang_binding(monkeypatch):  # TTS_SECRET="k"
    s = sign("문장.", "ko")
    assert verify("문장.", "ko", s) and not verify("문장.", "en", s) and not verify("문장!", "ko", s)

def test_no_secret_means_unsigned(monkeypatch):  # TTS_SECRET 없음
    assert sign("문장.", "ko") == "" and not verify("문장.", "ko", "")
```
- [ ] **Step 2: 실행해 실패 확인** — `pytest tests/test_docent_speech.py -q` → ImportError.
- [ ] **Step 3: 구현.** 설정은 `get_settings()`로 읽는다(테스트는 환경변수 설정 후 `get_settings.cache_clear()`).
- [ ] **Step 4: 테스트 통과 확인.**
- [ ] **Step 5: 커밋** `feat(docent): sentence splitting and signed speech units`

### Task 2: 문장 단위 답변 계약 (JSON 경로)

**Files:**
- Modify: `backend/app/rag/prompts.py:61-67`(출력 형식 규칙), `:124`(영어 치환), `:130-159`(`GroundedDraft`, `parse_grounded_draft`)
- Modify: `backend/app/docent/grounding.py`(`GroundedAnswer`, `validate_response`), `backend/app/docent/service.py:167-185`
- Test: `backend/tests/test_prompts.py`, `test_docent_grounding.py`, `test_docent_english.py`, `test_docent_no_emoji.py`, `test_docent_preferences.py`(기존 `answer`/`used_document_ids` 픽스처를 새 형식으로)

**Interfaces:**
- Consumes: Task 1 `speech_for`, `spoken`.
- Produces:
  - 모델 출력 JSON: `{"refused": bool, "sentences": [{"text": str, "document_ids": [int]}]}` — 거절 여부를 먼저 쓰게 이 순서로 예시를 준다. Pydantic `GroundedAnswer`: `refused: bool`, `sentences: list[SentenceDraft]`(max 40). `SentenceDraft`: `text: str`(1..1000자), `document_ids: list[int]`(max 10).
  - `check_sentence(item: object, allowed: set[int]) -> tuple[str, tuple[int, ...]] | None` in `grounding.py` — spec 검사 기준. 실패 시 None(호출부가 로그).
  - `assemble(passed: list[tuple[str, tuple[int, ...]]], docs, lang) -> ChatResponse` — `answer=" ".join(texts)`, `sources`는 처음 쓰인 순서의 문서별 `Source`(기존 basis_sources 우선 규칙 유지), `speech=[spoken(t, lang) for t in texts]`. `passed`가 비면 `no_evidence`·`refused=True`·`speech=speech_for(no_evidence)`.
  - `validate_response(raw: dict, docs, lang) -> ChatResponse` — 거절이면 기존 되묻기 규칙(120자 이내, `?`로 끝, 의문사)을 문장들을 이어 붙인 글에 적용하고, 거절 문장에는 `document_ids`가 비어 있어야 한다. 거절이 아니면 문장마다 `check_sentence` → `assemble`.
  - 프롬프트 규칙: "모든 문장에 그 문장의 근거가 된 document_id를 붙인다. 근거 없는 연결 문장은 쓰지 않는다. 서비스 해석 문장은 해석의 바탕이 된 문서 ID를 붙인다." 기존 `used_document_ids` 언급을 모두 새 형식으로 바꾼다.

- [ ] **Step 1: 실패하는 테스트 작성** (`test_docent_grounding.py`)
```python
def test_unverified_middle_sentence_is_skipped():
    raw = {"refused": False, "sentences": [
        {"text": "첫 문장.", "document_ids": [4]},
        {"text": "근거 없는 문장.", "document_ids": []},
        {"text": "가짜 근거.", "document_ids": [999]},
        {"text": "주소 www.x.com 문장.", "document_ids": [4]},
        {"text": "끝 문장.", "document_ids": [4]}]}
    r = validate_response(raw, [doc4], "ko")
    assert r.answer == "첫 문장. 끝 문장." and not r.refused
    assert [s.text for s in r.speech] == ["첫 문장.", "끝 문장."]
    assert [s.document_id for s in r.sources] == [4]

def test_all_sentences_rejected_gives_no_evidence():
    r = validate_response({"refused": False, "sentences": [{"text": "x.", "document_ids": []}]}, [doc4], "ko")
    assert r.refused and r.answer == no_evidence("ko")
```
  기존 테스트도 새 의미로 고친다: `test_model_cannot_put_a_url_in_answer`·`test_invalid_document_ids_are_rejected`는 이제 그 문장만 건너뛴다. `test_model_refusal_uses_server_copy`·`test_ambiguous_referent_can_be_clarified_without_a_document_claim`·`test_prompts.py`의 `parse_grounded_draft` 테스트는 새 키로.
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현.** `parse_grounded_draft`는 형식 검사(키 집합 `{"refused","sentences"}`, 타입)만 하고 문장 검사는 `check_sentence`에 맡긴다. `service.py`의 검증 실패 로그는 `used_document_ids` 대신 문장 수를 남긴다.
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과 확인.**
- [ ] **Step 5: 커밋** `feat(docent): per-sentence grounding for JSON answers`

### Task 3: 스트리밍에서 문장마다 확인 후 전송

**Files:**
- Modify: `backend/app/docent/stream.py`(`EventName`, RAG 분기 `:136-180`, 직접 답변·범위 밖·근거 없음·비RAG 분기의 `yield "token"`)
- Modify: `backend/app/api/routes/chat.py:52-69`, `backend/app/api/routes/exhibition_sites.py:176-195`(SSE 프레임)
- Test: `backend/tests/test_docent_stream.py`

**Interfaces:**
- Consumes: Task 2 `check_sentence`, `assemble`, `validate_response`; Task 1 `speech_for`.
- Produces:
  - `EventName = Literal["sentence", "done"]`. `answer_events`는 `("sentence", SpokenSentence)`들과 마지막 `("done", ChatResponse)`를 낸다. `token`·`replace`는 없앤다.
  - SSE 프레임: `event: sentence` / `data: {"text": ..., "lang": ..., "sig": ...}`. `done` 프레임은 `ChatResponse` 그대로(`speech` 포함).
  - 서버가 정한 문구(직접 답변, 범위 밖, 근거 없음, 비RAG 답변)는 `speech_for(answer, lang)`의 각 문장을 `sentence`로 보내고, `done.speech`도 같은 목록.
- RAG 문장 완성 판단: 파서 부분 결과의 `partial["sentences"]` 길이가 `n`이면 `0..n-2`번 문장은 완성됐다. 아직 내보내지 않은 완성 문장마다 `check_sentence` → 통과면 `sentence` 전송·`passed`에 추가, 실패면 로그. 스트림이 정상 종료되면 마지막 문장도 같은 검사. `partial["refused"]`가 True면 문장을 내보내지 않고, 종료 후 `validate_response(latest)` 결과를 `speech_for`로 보낸다. 정상 경로의 `done`은 `assemble(passed, docs, lang)`.

- [ ] **Step 1: 실패하는 테스트 작성** (기존 `FakeParser`·가짜 모델 패턴으로 부분 결과를 차례로 흘림)
```python
def test_sentence_is_emitted_once_after_next_item_starts(...):
    s1 = {"text": "1890년 2월. 생레미에서.", "document_ids": [4]}
    partials = [{"refused": False, "sentences": [{"text": "1890년 2월.", "document_ids": [4]}]},
                {"refused": False, "sentences": [s1]},
                {"refused": False, "sentences": [s1, {"text": "끝", "document_ids": []}]},
                {"refused": False, "sentences": [s1, {"text": "끝.", "document_ids": []}]}]
    events = run(partials)
    assert [p.text for e, p in events if e == "sentence"] == ["1890년 2월. 생레미에서."]  # 근거 없는 "끝."은 건너뜀
    assert events[-1][1].answer == "1890년 2월. 생레미에서."

def test_partial_last_sentence_is_not_emitted_on_error(...):
    # 두 번째 문장을 쓰는 중 모델 스트림이 예외 → 첫 문장만 나간 뒤 예외가 전파된다
    assert [p.text for e, p in sent] == ["첫 문장."]

def test_refused_stream_sends_server_copy_only(...):
    # refused=True → sentence 이벤트는 no_evidence 문장뿐
```
  기존 `test_rag_stream_emits_deltas_and_verified_final_answer` 파라미터를 새 형식으로 고치고, 나머지 테스트의 `"token"` 기대를 `"sentence"`로 바꾼다.
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현.** 두 라우트의 프레임 분기: `sentence`면 `payload.model_dump()`를 data로.
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과 확인.**
- [ ] **Step 5: 커밋** `feat(docent): stream only verified sentences with speech signatures`

### Task 4: 음성 합성 엔드포인트와 무료 사용량 상한

**Files:**
- Create: `backend/app/models/tts_usage.py`, `backend/alembic/versions/20261209_0017_tts_usage.py`, `backend/app/clients/tts_client.py`, `backend/app/services/tts_service.py`, `backend/app/api/routes/tts.py`
- Modify: `backend/app/models/__init__.py`, 다른 라우터가 등록되는 파일, `.env.example`, `infra/README.md`, `backend/app/api/routes/README.md`, `docs/api.md`
- Test: `backend/tests/test_tts.py`

**Interfaces:**
- Consumes: Task 1 `verify`, `SpokenSentence`, Settings.
- Produces:
  - 모델 `TtsUsage`: 테이블 `tts_usage`, `day: Date`(PK), `chars: Integer`(not null, default 0). 마이그레이션 down_revision = `20261205_0016`.
  - `daily_limit(day: date, free_per_month: int) -> int` = `floor(free_per_month * 0.9 / calendar.monthrange(y, m)[1])`. 날짜는 `timeutil.local_date(timeutil.utcnow())`.
  - `reserve(db, day: date, n: int, limit: int) -> bool` — 그날 행이 없으면 INSERT(IntegrityError면 롤백 후 진행), 그다음 `UPDATE tts_usage SET chars = chars + :n WHERE day = :day AND chars + :n <= :limit`. 영향받은 행이 1이면 커밋하고 True. 조건부 UPDATE 한 문장이라 동시 요청에도 상한을 넘지 않는다.
  - `synthesize(text: str, voice: str) -> bytes` in `tts_client.py` — `languageCode`는 voice 이름의 앞 두 조각(`ko-KR-Chirp3-HD-...` → `ko-KR`). 요청 `{"input":{"text"},"voice":{"languageCode","name"},"audioConfig":{"audioEncoding":"MP3"}}`, 응답 `audioContent`(base64)를 디코드. 자격 증명은 기존 `firebase_service_account_json`(없으면 `google_application_credentials` 파일)로 만들어 모듈 안에서 재사용하고, 만료되면 refresh. timeout 15초.
  - `POST /api/tts` body `SpokenSentence`(text 최대 600자) → `audio/mpeg`, `Cache-Control: no-store`. 로그인 불필요(전시 관람객도 쓴다).
    - 서명 불일치 403 / 해당 언어 목소리·비밀키·자격 증명 미설정 503 / 상한 도달 429 `{"detail": "tts_quota"}` / Google 오류 502.
    - `reserve`는 Google 호출 **전에** 한다. Google 호출이 실패해도 예약한 글자 수는 되돌리지 않는다(되돌리기 경합을 피하고, 비용 0원 쪽으로 보수적으로).
  - `.env.example`: `TTS_SECRET=`, `TTS_VOICE_KO=`, `TTS_VOICE_EN=`, `TTS_FREE_CHARS_PER_MONTH=1000000` + 주석("Google Cloud TTS 월 무료 사용량. WaveNet 음성이면 4000000. 서버가 이 값의 90%에서 멈춘다").

- [ ] **Step 1: 실패하는 테스트 작성** (사용량 테스트는 sqlite 메모리 엔진에 `TtsUsage.__table__`만 생성)
```python
def test_daily_limit_uses_90_percent_of_month():
    assert daily_limit(date(2026, 12, 9), 1_000_000) == 29032   # 900000 // 31
    assert daily_limit(date(2027, 2, 1), 1_000_000) == 32142    # 900000 // 28

def test_reserve_never_exceeds_daily_limit(db):
    assert reserve(db, D, 60, 100) and not reserve(db, D, 50, 100) and reserve(db, D, 40, 100)
    assert db.get(TtsUsage, D).chars == 100

def test_tts_rejects_bad_signature(client):          # 403, synthesize 호출 안 됨
def test_tts_returns_429_when_quota_reached(client): # reserve False → 429, detail "tts_quota", synthesize 호출 안 됨
def test_tts_returns_mp3(client, monkeypatch):       # synthesize 가짜 → 200, audio/mpeg, 본문 그대로
def test_tts_unconfigured_is_503(client):            # TTS_VOICE_KO 빈 값
```
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현** (모델·마이그레이션·클라이언트·서비스·라우트·문서).
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과. 로컬 TiDB에 `alembic upgrade head` 적용(`export SSL_CERT_FILE=$(uv run python -m certifi)` 선행) 후 `tts_usage` 테이블 확인.**
- [ ] **Step 5: 커밋** `feat(tts): signed sentence synthesis within the free quota`

### Task 5: 저장된 대화의 음성 정보 + 목소리 샘플 스크립트

**Files:**
- Modify: `backend/app/services/chat_service.py`(`list_messages`), `backend/app/api/routes/chat.py`(`list_messages`에 `LangParam`)
- Create: `backend/scripts/tts_samples.py`
- Test: `backend/tests/test_chat_history_speech.py`

**Interfaces:**
- Consumes: Task 1 `speech_for`; Task 4 `synthesize`.
- Produces:
  - `list_messages(db, *, user_id, artwork_id, lang)` — assistant 메시지마다 `speech = speech_for(content, lang)`, user 메시지는 `speech=[]`. 답변 언어는 저장돼 있지 않으므로, 저장된 대화는 지금 화면 언어의 목소리로 읽는다.
  - `python -m scripts.tts_samples --out <폴더> <voice> [<voice> ...]` — 고정 예문(한국어: 반 고흐 《꽃 피는 아몬드나무》 소개 2문장, 영어: 같은 내용, voice 이름의 언어로 고름)을 각 목소리로 합성해 `<voice>.mp3`로 저장. 사용량 상한을 거치지 않으므로 합성한 총 글자 수를 출력한다.
- [ ] **Step 1: 실패하는 테스트**: assistant 메시지(`"첫 문장. 둘째 문장."`) 하나를 가진 가짜 저장소로 `list_messages` → `speech` 텍스트 `["첫 문장.", "둘째 문장."]`, 서명 검증 통과, user 메시지는 `speech == []`.
- [ ] **Step 2: 실패 확인.**
- [ ] **Step 3: 구현.**
- [ ] **Step 4: 테스트·ruff 통과.**
- [ ] **Step 5: 커밋** `feat(tts): speech units for saved chats and voice sample script`

### Task 6: 프론트 — 모델, API, 읽기 재생기

**Files:**
- Modify: `frontend/lib/models.dart`(`ChatTurn`, `ChatReply`), `frontend/lib/api/`의 `chatStream`이 있는 파일
- Create: `frontend/lib/read_aloud.dart`(재생 순서·멈춤 로직), `frontend/lib/read_aloud_web.dart`(브라우저 재생)
- Test: `frontend/test/read_aloud_test.dart`

**Interfaces:**
- Consumes: Task 3 SSE `sentence`·`done.speech`, Task 4 `POST /api/tts`, Task 5 `messages[].speech`.
- Produces:
  - `class SpokenSentence { final String text, lang, sig; fromJson; toJson }`. `ChatTurn.speech: List<SpokenSentence>`(기본 `const []`), `ChatReply.speech`. `fromJson`은 `speech`가 없으면 빈 목록.
  - `chatStream(..., required Future<void> Function(SpokenSentence) onSentence, ...)` — `onToken`·`onReplace`와 `token`·`replace` 이벤트 분기는 삭제.
  - `Future<Uint8List> synthesize(SpokenSentence s)` — 200이면 바이트, 아니면 `ApiException(status: code)`.
  - `abstract class Speaker { Future<void> playMp3(Uint8List bytes); Future<void> speakDevice(String text, String lang); void stop(); void unlock(); }`
    - 실제 구현 `WebSpeaker`(read_aloud_web.dart): MP3는 `web.HTMLAudioElement` 하나를 재사용해 Blob URL로 재생(끝나면 URL 해제). 기기 음성은 `window.speechSynthesis`(`ko`→`ko-KR`, `en`→`en-US`). `unlock()`은 사용자가 누른 순간 무음 소리 1회와 빈 발화 1회를 재생해 iOS 자동 재생 제한을 연다.
  - `class ReadAloud extends ChangeNotifier { ReadAloud(this.speaker, this.fetch); void enqueue(SpokenSentence s); Future<void> playTurn(ChatTurn t); void stop(); ChatTurn? playing; bool deviceVoice; }`
    - 순서대로 재생하고, 현재 문장을 재생하는 동안 다음 문장 MP3를 미리 받는다.
    - `fetch` 실패: 429면 `deviceVoice = true`(그날은 계속 기기 음성, 화면 안내용). 그 외 실패나 `sig == ""`면 그 문장만 기기 음성.
    - `playTurn`: `t.speech`가 비면 `t.content`를 문장 단위로 기기 음성으로 읽는다(데모 모드).
    - `stop()`은 세대 번호를 올려, 멈춘 뒤 도착한 MP3와 대기열을 버린다.
- [ ] **Step 1: 실패하는 테스트** (가짜 `Speaker`, 가짜 `fetch`)
```dart
test('plays sentences in order and prefetches the next', ...);  // 기록: fetch s1, fetch s2, play s1, play s2
test('stale audio after stop is never played', ...);            // fetch를 Completer로 늦추고 stop → 늦게 완료돼도 playMp3 호출 없음
test('falls back to device voice when fetch fails', ...);       // 503 → speakDevice(text, 'ko')
test('quota 429 switches to device voice for the rest', ...);   // deviceVoice == true, 이후 fetch 호출 없음
test('turn without speech reads content with device voice', ...);
```
- [ ] **Step 2: `flutter test test/read_aloud_test.dart`로 실패 확인.**
- [ ] **Step 3: 구현.**
- [ ] **Step 4: `flutter analyze` 문제 없음, `flutter test` 통과.**
- [ ] **Step 5: 커밋** `feat(web): read-aloud player with server voice and device fallback`

### Task 7: 프론트 — 대화 연결과 화면

**Files:**
- Modify: `frontend/lib/docent_conversation.dart`, `frontend/lib/ui/docent_chat.dart`, `frontend/lib/state.dart`, `frontend/lib/l10n/app_ko.arb`, `app_en.arb`(+ `flutter gen-l10n`으로 생성 파일 갱신)
- Test: `frontend/test/docent_conversation_test.dart`

**Interfaces:**
- Consumes: Task 6 `ReadAloud`, `SpokenSentence`, `chatStream(onSentence:)`.
- Produces:
  - `ArtlogState.autoplayAnswers: bool?` — `SharedPreferences` 키 `docent.autoplay`. null이면 아직 고르지 않음.
  - `DocentConversation`이 `ReadAloud`를 하나 갖는다. `ask()`를 시작할 때 `stop()`. `onSentence`: 화면용 진행 중 답변에 `text`를 공백 하나로 이어 붙이고, `autoplayAnswers == true`면 `enqueue`. 완료 시 `ChatTurn(..., speech: reply.speech)`. `reset()`·`dispose()`·신원 변경 시 `stop()`.
  - 화면(`docent_chat.dart`):
    - 선택 카드: `autoplayAnswers == null`이고 대화가 비어 있으면 입력창 위에 보인다. 누르면 값을 저장하고, "바로 소리로 듣기"는 그 탭에서 `unlock()`.
    - 스위치: `_StyleTabs` 줄 오른쪽에 "바로 듣기" 스위치. 켤 때 `unlock()`, 끌 때 `stop()`.
    - 답변마다 ▶/■ 아이콘 버튼(재생 중인 답변이면 ■). 누르면 `unlock()` 후 `playTurn`, ■는 `stop()`.
    - `deviceVoice == true`면 채팅 아래에 작은 안내.
  - 문구 (ko / en):
    - 카드 질문: "답변을 어떻게 받으시겠어요?" / "How would you like your answers?"
    - 카드 버튼: "글로 보기" · "바로 소리로 듣기" / "Read as text" · "Listen right away"
    - 카드 안내: "소리로 들을 때는 이어폰을 써 주세요." / "Please use earphones when listening."
    - 스위치: "바로 듣기" / "Listen right away"
    - 버튼 툴팁: "답변 듣기" · "멈추기" / "Play answer" · "Stop"
    - 기기 음성 안내: "지금은 기기 기본 음성으로 읽고 있어요" / "Reading with your device's built-in voice for now"
- [ ] **Step 1: 실패하는 테스트**: 가짜 API로 `onSentence` 두 번 → 진행 중 메시지 내용 `"첫 문장. 둘째 문장."`. `autoplayAnswers == true`이면 가짜 Speaker에 두 문장이 들어가고, `ask()`를 다시 부르면 `stop`이 호출된다.
- [ ] **Step 2: 실패 확인.**
- [ ] **Step 3: 구현.**
- [ ] **Step 4: `flutter analyze`·`flutter test` 통과, `flutter build web --release` 성공. 로컬 백엔드와 `http://localhost:5173`(`.claude/launch.json`의 frontend)에서 확인: 선택 카드 → "바로 소리로 듣기" → 질문 → 문장이 하나씩 나타나며 읽힘(TTS 미설정이면 기기 음성), 새 질문 시 이전 읽기 멈춤, ▶/■ 동작, 전시 작품 화면에서도 동일. 콘솔 오류 없음.**
- [ ] **Step 5: 커밋** `feat(web): listen-to-answers choice, switch and per-answer playback`

### Task 8: 평가·문서·사용자 단계

**Files:**
- Modify: `docs/HANDOFF.md`, `docs/DECISIONS.md`(구현 중 정한 것), `backend/app/rag/README.md`(답변 계약)

- [ ] **Step 1: 사용자 승인 후 `eval_docent` 실행**(프롬프트 변경, 몇 센트). 기존 결과와 비교하고, 건너뛴 문장 수(로그)를 함께 기록한다. `docs/eval/*.json`은 수정하지 않고 새 결과 파일로 남긴다.
- [ ] **Step 2: 사용자 단계를 안내하고 멈춤** — (1) Firebase 프로젝트의 Google Cloud 콘솔에서 Text-to-Speech API 사용 설정 + 결제 계정 연결(연결 전 공식 가격 페이지에서 무료 사용량 재확인), (2) 서비스 계정에 TTS 호출 권한이 필요한지 확인하고 필요하면 부여, (3) `.env`에 `TTS_SECRET`(임의의 긴 문자열) 입력.
- [ ] **Step 3: 목소리 샘플** — `python -m scripts.tts_samples --out <scratchpad>`에 Chirp 3: HD 후보 3종과 WaveNet 후보 3종(한국어·영어 각각)을 넣어 실행 → 사용자가 고른 이름을 `TTS_VOICE_KO`·`TTS_VOICE_EN`에 넣고, WaveNet이면 `TTS_FREE_CHARS_PER_MONTH=4000000`.
- [ ] **Step 4: 실제 기기 확인**(사용자와 함께) — iPhone Safari·Android Chrome에서 선택 카드를 누른 뒤 자동 재생이 막히지 않는지, 질문 전송부터 첫 소리까지 걸린 시간.
- [ ] **Step 5: HANDOFF·DECISIONS 갱신 후 커밋** `docs: record read-aloud implementation`
