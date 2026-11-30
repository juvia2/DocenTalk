# HANDOFF — Docentalk 솔로 포크 (2026-11-11 갱신: A·B 완료)

## 바로 실행 (Claude Code)
```bash
cd /Users/ju/Documents/work_pieces/Docentalk
claude "CLAUDE.md와 docs/HANDOFF.md, docs/DECISIONS.md를 읽고 '다음 작업' A→B 순서대로 실행해줘. C 이후는 내 입력이 필요한 지점에서 멈추고 정확한 명령을 알려줘."
```

## 목표
팀 프로젝트(SKN35-3rd-1Team)를 클론해 혼자 새 깃 레포로 운영한다. 웹만 운영(앱 출시 보류), 비용 최소화.
스택: Flutter Web(`frontend/`), FastAPI(`backend/`, Railway), TiDB Cloud, Chroma, Firebase Auth, Vercel.

## 현재 상태
- 로컬 `main`, `origin` 없음. 커밋: `c19923d` initial → `486cbe0` 핸드오프 문서(A) → `feat: switch answer generation to Claude API`(B).
- 팀 값 교체(Firebase 기본 프로젝트 ID 제거, User-Agent, 평가 URL, 패키지명 `docentalk`, `.env.example`·설정 문서의 자리표시자)는 initial commit에 이미 포함돼 있다.
- 답변 생성(도슨트 JSON·SSE, 범위 판단, 컬렉션 도우미, 평가 Judge)은 `ChatAnthropic`(`langchain-anthropic` 1.7.10, `anthropic` 2.8.0), 임베딩은 OpenAI 그대로.
- 검증(B 이후): ruff 통과. `pytest` 161개 중 146개 통과·15개 실패. 실패 15개는 전부 `tests/test_classifier.py`이고 **B 이전 코드에서도 똑같이 실패**한다(git stash로 확인). 이전 문서의 "158개 통과"는 이 클론에서 재현되지 않는다 — 아래 미완료 참고.
- 이 컴퓨터에는 `flutter`가 없다(프론트 빌드·테스트 미실행). `gh` 설치 여부는 확인 필요.
- 자리표시자 `<your-firebase-project-id>`, `<your-web-domain>`, `<your-api-domain>`, `<your-vercel-project>`는 계정 생성 후 실제 값으로 바꾼다.

## 다음 작업

### A. 핸드오프 문서 커밋 — ✅ 완료 (`486cbe0`)

### B. 답변 생성 OpenAI → Claude — ✅ 완료 (8번 품질 평가만 미실행)
결과 요약:
- 바뀐 파일: `config.py`(`anthropic_api_key` 추가, `assistant_model` 기본값 `claude-haiku-5-5`), `docent/service.py`·`stream.py`·`scope.py`, `services/collection_assistant.py`, `scripts/eval_docent.py`(두 키 모두 요구, `generation_temperature` 기록 제거)·`eval_round3.py`(Judge), `.env.example`, `infra/README.md`, `pyproject.toml`·`uv.lock`.
- 테스트: `test_docent_scope.py`·`test_docent_stream.py`를 ChatAnthropic 기준으로 수정. 새 `tests/test_generation_keys.py` — OpenAI 키만 있고 Anthropic 키가 없으면 생성 세 곳이 503을 내고 모델을 호출하지 않는지 확인.
- 요청 본문 확인(네트워크 없이 `_get_request_payload`): `temperature` 미전송, `max_tokens=8192`, 구조화 출력은 `output_config.format`(json_schema), `tool_choice` 없음.
- 8번 품질 평가: **미실행** (API 키 없음). 키를 넣은 뒤 아래 E 다음에 실행한다.

원래 계획:
대상(챗 모델 사용처): `backend/app/docent/service.py`, `stream.py`, `scope.py`, `backend/app/services/collection_assistant.py`, `backend/app/core/config.py`, 평가 스크립트 `backend/scripts/eval_docent.py`, `eval_round3.py`.
1. `uv add langchain-anthropic` (pyproject/uv.lock 갱신).
2. `config.py`: `anthropic_api_key`(`ANTHROPIC_API_KEY`) 추가. `assistant_model` 기본값을 `claude-haiku-5-5`로 변경. `openai_api_key`는 **임베딩 전용**으로 남긴다.
3. 네 파일의 `ChatOpenAI` → `ChatAnthropic`, `from openai import APIError` → `from anthropic import APIError`. "키 없음" 분기는 생성용은 `anthropic_api_key`, 임베딩용은 `openai_api_key`를 보도록 분리한다.
4. `with_structured_output(...)`(구조화 출력)과 `stream.py` 스트리밍(SSE)이 Anthropic에서도 동일하게 동작하는지 확인하고, 필요하면 최소 수정한다.
5. `backend/scripts/translate.py`(OpenAI HTTP 직접 호출, 오프라인 데이터 스크립트)는 그대로 둔다.
6. `.env.example`에 `ANTHROPIC_API_KEY=`와 모델명 주석(`claude-haiku-5-5` / `claude-sonnet-5-5`)을 추가하고, `OPENAI_API_KEY`는 "임베딩 전용" 주석을 단다. `infra/README.md`의 Railway 환경변수 표도 같이 갱신한다.
7. 테스트: OpenAI를 가정한 기존 테스트를 고치고, 키가 없을 때의 503 안내 등 분기 테스트를 유지한다. `ruff`와 `pytest`를 통과시킨다.
8. 품질 확인: 실제 API 키가 있을 때만 `backend/tests/questions`의 평가 질문을 돌려 기존 `docs/eval/*.json` 결과와 비교한다. 출처 표기·거절 규칙이 떨어지면 `ASSISTANT_MODEL=claude-sonnet-5-5`로 올려 재비교하고 결과를 이 문서에 기록한다. 키가 없으면 이 단계는 건너뛰고 "미실행"으로 적는다.
9. 커밋: `feat: switch answer generation to Claude API`

### C. 사용자가 직접 해야 하는 일 (Claude Code는 안내만)
진행 상황(2026-11-12):
- Console 조직 생성 완료. 크레딧 구매는 건너뜀 → 무료 평가 플랜, 카드 없음, 자동 충전 없음.
- claude.ai Settings > Billing에 "API credits → Link organization"이 아직 없다. Max 플랜은 활성화 7일 후부터 연결할 수 있다(Max 결제일 2026-11-10 → 11/17경부터). 그때 위 조직을 연결한다.
- 지출 상한: Console은 선불 크레딧제이고 Max 크레딧은 Claude 플랜에 절대 청구되지 않는다. 그래서 **크레딧을 사지 않고 자동 충전을 켜지 않으면** Max 월 $100이 곧 상한이다(소진 시 다음 지급까지 요청 중단). Default 워크스페이스·결제 페이지에는 지출 한도 입력란이 없었다. 연결 후 Billing에 생기면 추가로 설정한다.
- Claude API 키: claude.ai Settings > Billing > API credits에서 Console 조직 연결(Max 월 $100 크레딧, 카드 불필요, 연결 후 변경 불가) → platform.claude.com에서 API 키 발급 → workspace 지출 한도 설정.
- OpenAI: 임베딩용 소액 충전과 월 사용 한도 설정 → `OPENAI_API_KEY`.
- TiDB Cloud 새 클러스터, Firebase 프로젝트(웹앱 + 서비스 계정 JSON), Railway 서비스, Vercel 프로젝트(Root Directory `frontend`).
- 도메인이 정해지면 자리표시자 4종을 실제 값으로 교체하고 Railway `CORS_ORIGINS`, `MCP_ALLOWED_HOSTS`, Firebase 승인 도메인에 등록한다.

### D. 새 GitHub 레포 연결 (사용자 확인 후)
`gh`가 있고 로그인돼 있으면: `gh repo create <이름> --private --source . --remote origin --push`
없으면: `git remote add origin https://github.com/<본인ID>/<새레포>.git && git push -u origin main`
히스토리는 이미 새로 시작한 상태이므로 그대로 push한다.

### E. 환경 구성 (비밀값은 사용자가 입력) — 진행 중 (2026-11-14)
1. ✅ 루트 `.env` 작성(로컬 개발용, `AUTH_MODE=dev`, Chroma는 로컬 `CHROMA_PATH=data/chroma`). TiDB 값 입력 완료, `OPENAI_API_KEY`·`ANTHROPIC_API_KEY`는 비어 있음.
   - TiDB 클러스터: 새로 만든 `docentalk` (Starter, AWS Tokyo, 월 지출 한도 $0, 카드 없음). 같은 조직의 `emotiondiarydb`는 다른 프로젝트라 쓰지 않는다.
   - **로컬 TLS 주의**: uv의 Python이 macOS 시스템 인증서를 못 찾아 `CERTIFICATE_VERIFY_FAILED`가 난다. 검증을 끄지 말고 DB 명령 앞에 `export SSL_CERT_FILE=$(uv run python -m certifi)`를 붙인다.
2. ✅ `CREATE DATABASE docentalk` → `alembic upgrade head` 완료(`20261014_0011`).
3. ✅ `load_catalog`(사조 3·작가 3·작품 87), `load_documents`(문서 99, 검토 필요 0) 적재 완료.
4. ⏸ `build_chunks`(문서 99 → 청크 222개, OpenAI 임베딩 약 $0.002) → `build_artwork_embeddings` → `sync_chroma --reset`: `OPENAI_API_KEY` 입력 후 실행.
5. 로컬 실행으로 도슨트 답변 흐름 확인(`ANTHROPIC_API_KEY` 필요).

### F. 문서 정리
`README.md`는 팀 소개문이고 스크린샷 URL이 팀 레포 커밋에 고정돼 있어 새 레포용으로 다시 쓴다(이미지는 레포 안으로 옮기거나 제거).

## 미완료·위험
- `tests/test_classifier.py` 15개 실패(기존 문제): 분류기가 다른 작가 질문에 `('refuse', 'unselected_artist')`를 돌려주는데 테스트는 `('other_artist', None)`을 기대한다. 분류기 코드와 테스트 중 어느 쪽이 최신 의도인지 확인 후 한쪽을 맞춰야 한다. 원본 폴더(`/Users/ju/Documents/chat with Docent`)에서 같은 테스트가 통과하는지 비교하면 빠르다.
- Claude 전환 후 실제 응답 미검증: 타임아웃 25초 유지(Haiku 5.5는 기본으로 thinking이 켜져 있어 지연이 늘 수 있음). 첫 실호출에서 P95를 보고 필요하면 범위 판단만 `effort` low 적용을 검토.
- 루트 `README.md`·`docs/architecture.md`에는 아직 `gpt-4.1-mini` 표기가 남아 있다(F에서 정리).
- Flutter 테스트·웹 빌드 미실행(이 컴퓨터에 flutter 없음). `ARTLOG_DEMO` 기본값이 `true`라 프로덕션 빌드는 `ARTLOG_DEMO=false`와 `https://` `API_BASE_URL`이 필요하다.
- Claude 크레딧 소진 시 다음 결제 주기까지 도슨트 답변이 중단된다 → 호출 횟수 제한과 지출 한도 설정을 권장한다.
- 이 클론이 `/Users/ju/Documents/chat with Docent`(기존 로컬 원본)와 같은 버전이라고 가정하지 않는다. 필요하면 두 폴더의 `git log`를 비교한다.

## 2026-11-12 작가 데이터 재수집 (Claude 채팅 세션)
사용자 지시: 위키백과 기반 데이터는 쓰지 않는다. 클림트·실레 형식을 기준으로 나머지 작가 8명을 소장처 공식 해설에서 다시 수집·작성해 DB를 교체한다(운영 포함).

### 변경
- 새 폴더 `data/raw/vincent-van-gogh/`: 작품 해설 30건 + `bio.md`·`technique.md`·`landscape.md`·`context.md` + `sources.json`(34항목). 근거는 반 고흐 미술관 작품 페이지(`https://www.vangoghmuseum.nl/en/collection/s....V1962`)와 생애 페이지. 본문은 직접 쓴 한국어, 전부 `needs_review: true`.
- `data/mappings/catalog.json`: 사조 `post-impressionism`(후기 인상주의), 작가 `vincent-van-gogh`의 `summary`·`portrait_url` 추가.
- `data/mappings/document_supplements.json`: 반 고흐 감상 포인트 30건 추가.
- 이미지: 위키미디어 공용 API로 파일 존재와 Public domain 표기를 확인한 30건.

### 검증
- 저장소 사본에서 `scripts.preprocess` 실행(Python 3.12): 오류 없음. 사조 3 · 작가 3 · 작품 87 · 문서 99 (검토 필요 34). 클림트 29점·33건, 실레 28점·32건은 그대로.
- 저장소의 `data/processed/`는 **갱신하지 않았다**(검수 전). 연결 폴더에서 삭제가 막혀 저장소 안 실행은 `_SUCCESS.json` unlink에서 멈췄고, 빈 `data/processed/.staging/`이 남았다(지워도 됨).

### 미완료
- 나머지 7명(렘브란트, 카라바조, 모네, 세잔, 고갱, 김홍도, 정선) 미수집. 반 고흐 결과를 사용자가 확인한 뒤 같은 방식으로 진행.
- 《까마귀가 나는 밀밭》은 미술관 페이지에 현재 보존 처리 안내만 있어 제외했다.
- `usage_terms_url`은 임시로 컬렉션 주소를 넣었다. 반 고흐 미술관의 이용 조건 페이지를 확인해 교체해야 한다.
- 해설 분량은 건당 550~740자(클림트·실레는 약 1,000자).
- 운영 DB 교체 불가: 이 포크에는 `.env`·TiDB 클러스터·API 키가 없다(위 C·E 단계 선행). 예전 팀 DB와 `/Users/ju/Documents/chat with Docent`는 이 세션에서 접근하지 못했다.

### 진행 (Claude Code, 2026-11-12)
- 사용자 지시로 검수 승인 실행: `review --approve "vincent-van-gogh/*" --reviewer ju` → `reviews.json`에 34건 기록.
- `preprocess` 성공, `data/processed/` 갱신: 사조 3 · 작가 3 · 작품 87 · 문서 99 (검토 필요 0). `.staging/` 잔여물 없음.
- `build_image_thumbnails` **실패**: Commons API가 httpx 요청에 403("robot policy", https://w.wiki/4wJS). 같은 UA로 curl은 200 — UA 정책(연락처 포함 요구) 문제로 판단. 우회는 하지 않았다. 그래서 반 고흐 30점은 썸네일 없이 `Special:FilePath` 원본 주소(로딩 느림·429 위험), 클림트·실레는 기존 썸네일 매핑 그대로.
- 사용자 의견: "위키에서 데이터를 끌고 온 것 자체가 잘못" → 이미지 출처도 위키미디어에서 소장처로 바꿀지 결정 필요(아래 1).

### 이미지 출처를 소장처로 교체 (사용자 선택: 소장처 공식 이미지)
- 반 고흐 30점 + 작가 초상: 반 고흐 미술관 IIIF `https://iiif.micr.io/{id}/full/1280,/0/default.jpg`(CORS `*`, 1280px라 썸네일·로컬 사본 불필요). raw `sources.json`의 `image_url`, `artwork.image_source_url`(=작품 페이지), `image_license`(`비상업적 이용 · 출처: <작품별 의무 표기>`), `usage_terms_url`(이미지 이용 조건 페이지) 갱신. `catalog.json` 반 고흐 `portrait_url`도 IIIF로. 30개 주소 모두 200 image/jpeg 확인, `preprocess` 정상.
- 반 고흐 미술관 조건: 웹 이미지는 **비상업적 용도**에 한해 무료, 작품별 크레디트 표기 필수(상세 화면 '이미지 이용'에 표시됨). 유료화·광고 등 상업화하면 별도 라이선스 필요.
- 레오폴트 미술관(클림트 6 + 실레 26점): 이미지 주소는 찾았지만 **적용하지 않음**. 이용 조건(`/en/legal-notice/`)이 "70년 지난 작품 이미지는 개인 목적 다운로드만 허용, 복제·게시는 개별 허가"라서 공개 사이트에 쓸 수 없다.
- 벨베데레(클림트 23 + 실레 2점): `sammlung.belvedere.at`이 사람 확인(봇 차단) 페이지를 띄워 자동 수집 불가. 우회하지 않았다.
- 그래서 클림트·실레 57점과 두 작가 초상은 아직 위키미디어 썸네일이다.
- `pytest`: 149 통과, 12 실패(전부 기존 `test_classifier.py`).

### 다음 작업
1. 클림트·실레 이미지: **사용자 결정(2026-11-12) — 당분간 위키미디어 유지, 저작권은 사용자가 추후 해결.** 그때 선택지: (a) 레오폴트에 게시 허가 요청, (b) 벨베데레 작품은 사용자가 브라우저에서 사람 확인 후 이용 조건·이미지 주소를 확인(벨베데레 디지털 컬렉션은 보통 퍼블릭 도메인 작품을 자유 이용으로 제공 — 확인 필요). 위키미디어 썸네일을 다시 만들려면 `scripts/check_images.py`의 `USER_AGENT`에 연락처를 넣어야 한다.
2. (완료) 검수 승인·`preprocess`.
3. DB가 준비되면 `load_catalog` → `load_documents` → `build_chunks` → `build_artwork_embeddings` → `sync_chroma --reset`
4. ✅ 나머지 7명 — 아래 "2026-11-16 작가 10명 출처 정리" 참고.

## 2026-11-16 임베딩 Voyage 전환
사용자 결정: OpenAI 추가 비용을 피하려고 임베딩도 OpenAI에서 뺀다. Claude에는 임베딩 API가 없어 Voyage AI(`voyage-4`, 1024차원)를 쓴다.

### 변경
- `backend/app/clients/embedding_client.py`: `langchain_openai` 대신 Voyage REST API(`https://api.voyageai.com/v1/embeddings`)를 httpx로 직접 호출. 문서는 `input_type=document`, 질문은 `query`, `output_dimension=1024`. 429·5xx는 최대 5회 재시도(5→10→20→40초 대기). 함수 이름(`embed_texts`·`embed_query`·`model_name`)은 그대로라 호출부 변경 없음.
- 설정: `OPENAI_API_KEY` → `VOYAGE_API_KEY`, `EMBEDDING_MODEL` 기본값 `voyage-4`. `.env`·`.env.example`·`infra/README.md` 갱신.
- `EMBEDDING_DIMENSION` 1536 → 1024. 마이그레이션 `20261116_0012`: `document_chunks`·`artwork_embeddings`의 행을 지우고 `embedding` 열을 `VECTOR(1024)`로 다시 만든다(TiDB는 벡터 차원을 제자리에서 못 바꾼다).
- `docent/service.py`·`stream.py`: `openai.APIError` 처리 제거(Voyage 오류는 이미 잡던 `httpx.HTTPError`로 들어온다).
- `langchain-openai` 의존성 제거(`uv remove`). `scripts/translate.py`는 OpenAI HTTP를 직접 부르는 오프라인 스크립트라 그대로 둠(`OPENAI_API_KEY` 필요).
- 새 테스트 `tests/test_embedding_client.py`(배치 순서, 429 재시도, 차원 검사, 키 없음).

### 검증
- pytest 156 통과 · 9 실패(이전부터 실패하던 `test_classifier`만), ruff 통과.
- 로컬 TiDB `docentalk`: 마이그레이션 적용 전 두 벡터 테이블 행 0건 확인 → `alembic upgrade head` 성공, 두 열 모두 `vector(1024)`, head `20261116_0012`.
- `load_catalog`(사조 6·작가 10·작품 278), `load_documents`(문서 349, 검토 필요 126) 적재 완료.
- 미실행: 실제 Voyage 호출(키 없음), `build_chunks`·`build_artwork_embeddings`·`sync_chroma --reset`.

### 다음 작업
1. 사용자: https://dashboard.voyageai.com/ 에서 API 키 발급 → `.env`의 `VOYAGE_API_KEY=`에 입력. 결제수단을 등록하지 않으면 분당 요청 수가 매우 적어 적재가 느리다(무료 토큰 한도는 결제수단 등록 후에도 유지).
2. `cd backend && export SSL_CERT_FILE=$(uv run python -m certifi)` 후 `uv run python -m scripts.build_chunks` → `uv run python -m scripts.build_artwork_embeddings` → `uv run python -m scripts.sync_chroma --reset`.
3. `ANTHROPIC_API_KEY` 입력 후 도슨트 답변 확인.

### 2026-11-29 벡터 적재 완료
- 버그 수정 `20261116_0012`: TiDB는 `ADD COLUMN ... VECTOR NOT NULL`로 추가한 열을 읽지 못한다(행이 있어도 `vector has 0 dimensions`). 임시 테이블로 재현·비교 후, NULL 허용으로 추가 → `alter_column(nullable=False)`로 변경. 로컬 DB는 `downgrade 20261014_0011` → `upgrade head`로 재적용(두 테이블 0건 상태).
- Voyage 무결제 계정은 100건 배치가 429로 계속 실패 → 사용자가 결제수단 등록(무료 2억 토큰 유지) 후 진행.
- 결과: `document_chunks` 550(승인 문서 223건 전부, `voyage-4`), `artwork_embeddings` 278, 로컬 Chroma 청크 550·작품 278(TiDB와 일치). 『나무뿌리』로 `retrieve` 스모크 테스트 통과(작품 해설 → 생애 → 항상 넣는 청크 순).
- 참고: 현재 승인 데이터엔 연표 문서가 없어서 "항상 넣는 청크"(`document_artworks`)가 그 작품을 언급한 다른 작품 해설·생애 문서 청크가 된다(작품당 중앙값 4, 최대 12). 의도와 맞는지 검토 필요.
- 다음: `ANTHROPIC_API_KEY` 입력 → `eval_docent`로 기본 설정 vs 생각 강도 `low` 비교(사용자 승인 후, 몇 센트).

## 2026-11-16 작가 10명 출처 정리 (Claude Code)
사용자 지시: 기존 서비스의 작가 10명 모두 클림트·실레처럼 공식 소장처나 신뢰할 수 있는 기관 출처 기반으로 바꾼다. 원본은 `/Users/ju/Documents/chat with Docent/data/raw`.

### 작가별 처리
| 작가 | 기존 출처 | 처리 |
|---|---|---|
| 클림트·실레 | 소장처(사용자 수집) | 유지 |
| 반 고흐 | 위키 | 반 고흐 미술관 기준 재작성 (11-12) |
| 렘브란트 | 위키 | 재작성: 작품 27·문서 31 (암스테르담 국립미술관 19, 런던 내셔널 갤러리 8, 게티·LACMA·슈테델·렘브란트 하우스) |
| 카라바조 | 위키 | 재작성: 작품 27·문서 30 (런던 내셔널 갤러리, 보르게세, 우피치, 바르베리니, 바티칸, 루브르, 클리블랜드 등) |
| 모네 | 위키 | 재작성: 작품 27·문서 31 (시카고 미술관 13, 마르모탕 10, 런던 내셔널 갤러리 4, 오랑주리) |
| 세잔 | 위키 | 재작성: 작품 25·문서 29 (런던 내셔널 갤러리 13, 반스 10, 코톨드 3, 클리블랜드 2, 엑상프로방스 공식 사이트) |
| 고갱 | NGA·메트 등 | 원본 그대로 가져옴 |
| 김홍도·정선 | 국립중앙박물관·한국민족문화대백과 + 위키 각 2건 | 가져온 뒤 위키 문서 삭제(김홍도 생애·영문 생애, 정선 영문 생애·금강전도 위키 해설). 작가·작품 정보는 백과 문서로 옮김 |
| 비교 문서 | 반 고흐–고갱(NGA·메트), 키아로스쿠로·테네브리즘(위키) | 반 고흐–고갱만 가져옴. 위키 2건은 제외 |
- 4명 재작성은 서브에이전트 4개가 병렬로 했다. 본문은 공식 페이지를 근거로 직접 쓴 한국어, 원문 복제 없음, 전부 `needs_review: true`. 생성 스크립트·원고는 세션 scratchpad에만 있다(저장소에 없음).
- 사람 확인·봇 차단 페이지(마우리츠하위스, 메트, NGA, 프릭, 가드너, 루브르 일부, 오르세, 킴벨, MFA 등)는 우회하지 않았다. 그래서 유명작 일부가 빠졌다: 튈프 박사의 해부학 강의, 아리스토텔레스, 갈릴리 바다의 폭풍, 카드 사기꾼, 음악가들, 까치, 정원의 여인들, 현대판 올랭피아 등. 넣으려면 사람이 해당 페이지를 직접 읽어 확인해야 한다.
- `catalog.json`: 사조 3개(바로크·인상주의·조선 후기 회화)와 작가 7명 요약·초상, 고갱·김홍도·정선의 작품 보정값 60건(원본에서 복사, 개별 출처 미검증) 추가. `document_supplements.json`: 감상 포인트 158건 추가.
- `reviews.json`: 내용이 바뀌지 않은 고갱·김홍도·정선·비교 문서의 **원본 검수 기록 135건을 그대로 복사**(새 승인 아님, 해시가 다르면 전처리가 다시 검토로 돌린다). 지운 문서의 기록 6건은 삭제.
- 국립중앙박물관·메트 이미지 56점은 `build_local_images`로 `frontend/web/images/artworks/`에 1280px 사본(13MB)을 만들었다.

### 검증
- 텍스트 출처(`source_url`·`related_source_urls`) 감사: 10명 전부 위키백과·위키데이터 0건. 위키미디어는 이미지에만 남음.
- `preprocess`: 사조 6 · 작가 10 · 작품 278 · 문서 349, 검토 필요 126(새 4명 121 + 원본에서 검수 후 본문이 바뀐 김홍도·정선 5).
- 이미지: 소장처 이미지(반 고흐·암스테르담 국립미술관 IIIF, 시카고 미술관 843px IIIF, 클리블랜드·게티·슈테델 CC0/퍼블릭 도메인), 국립중앙박물관·메트는 로컬 사본, 나머지는 위키미디어. 세잔 3점은 이미지 없음(《레스타크의 바다》 포함).
- 미확인: 시카고 미술관 이미지가 실제 브라우저·Flutter 웹에서 뜨는지, 해설의 사실 정확성(전문가 검수 필요).

### 다음 작업
1. 사용자 검수: 새 4명 121건과 김홍도·정선 5건. 승인은 `cd backend && uv run python -m scripts.preprocess review --approve "<작가>/*" --reviewer ju`.
2. 키아로스쿠로·테네브리즘 비교 문서를 소장처 자료로 새로 쓸지 결정.
3. 빠진 유명작을 넣을지 결정(사람이 해당 미술관 페이지를 직접 확인).
4. ✅ 임베딩 Voyage AI로 전환, `load_catalog`·`load_documents` 재실행 완료 — 아래 "임베딩 Voyage 전환" 참고.

## 2026-11-12 웹 화면 모션 보강 (Claude 채팅 세션)
사용자 요청: 사이트 화면 UI에 더 감각적인 모션을 더한다. 로컬 코드만 수정, 미커밋·미배포.

### 변경 (`frontend/lib/ui/`)
- `motion.dart`: 공통 이징 `museumEase`(Cubic .16,1,.3,1), `Entrance`(1회 페이드+상승), `StaggeredColumn`(줄 단위 순차 등장), `SlowZoom`(선택된 히어로 그림 12초 1회 줌), `ImageFadeIn`, `RevealProgress`/`RevealSettle`(카드 그림이 1.09→1로 안착) 추가. `ScrollReveal`은 거리 32px(모바일 16)·860ms(모바일 560)·간격 80ms로 느긋하게.
- `shell.dart`: 라우트마다 본문이 `Entrance`로 등장(푸터 제외, 라우트 전환은 여전히 `NoTransitionPage`). 데스크톱 메뉴 밑줄이 가운데에서 펼쳐짐(`_NavLink`, 호버 시 옅은 밑줄), 모바일 하단 탭 활성 아이콘 확대.
- `daily_artwork_hero.dart`: 캡션 줄 순차 등장, 슬라이드 전환 900ms, 선택된 그림 슬로 줌, 점 표시 전환 완화.
- `design.dart`: 이미지 디코딩 후 페이드인(캐시된 이미지는 즉시), 작품 카드 호버 줌 1.06·900ms, '작품 보기' 라벨이 올라오며 등장.
- `docent_chat.dart`: 새 메시지 말풍선 등장 모션(스크롤로 다시 그려진 줄은 재생하지 않음).
- 모든 모션은 1회성이고 `reduceMotion`(브라우저 동작 줄이기)에서는 꺼진다.

### 검증
- Flutter는 `frontend/.vercel/cache/flutter`(3.47.2)에 있다 — 위 "이 컴퓨터에는 flutter가 없다"는 PATH에 없다는 뜻이다. 실행: `frontend/.vercel/cache/flutter/bin/flutter`.
- `flutter analyze` 문제 없음, `flutter build web --release`(미리보기 모드) 성공. `http://localhost:5173`(`.claude/launch.json`의 frontend-demo)에서 발견하기·히어로 넘김·스크롤·작품 상세·도슨트 예시 답변을 확인, 콘솔 오류 없음.
- 미실행: `flutter test`(frontend에 test 폴더 없음), 모바일 폭·실제 API 모드·저사양 기기 성능 확인.

### 다음 작업
- 사용자가 화면을 보고 강도(거리·시간)를 조정. 값은 `motion.dart` 한 곳에 모여 있다.
- 마음에 들면 커밋: `git add frontend/lib/ui && git commit -m "feat(web): richer motion across pages"`

## 2026-11-12 미술관·전시 모아보기 설계 (Claude 채팅 세션, 코드 미수정)
사용자 요청: ① 미술관(갤러리)별 그림, ② 현재 진행 중인 전시의 그림을 모아보는 공간을 추가한다. 전시는 추후 광고성 협찬에 쓸 수 있게 설계하고, 미술관별 보기는 "전체 소장품이 아닐 수 있음" 안내를 넣는다. 이번 세션은 설계만 했고 코드는 건드리지 않았다(`shell.dart`·`gallery_page.dart`에 다른 세션의 미커밋 변경이 있고 flutter가 없어서).

### 현재 코드 기준 사실
- 소장처는 `artworks.collection` 자유 문자열뿐이다(레오폴트 32 · 반 고흐 30 · 벨베데레 25). 미술관·전시 테이블, 전시 데이터, 협찬 관련 코드는 없다.
- `/gallery`는 이미 "발견하기" 홈이고, `collection`은 사용자 개인 컬렉션("나만의 전시")이다. 새 기능은 `museum`/`exhibition` 이름을 쓴다.

### 설계안 (사용자 확인 전)
- 라우트: `/museums`(탭: 진행 중인 전시 · 미술관별), `/museum/:slug`, `/exhibition/:slug`. 내비게이션에 "미술관·전시" 추가.
- DB(alembic `0012`): `museums`(slug, name, name_en, city, country, website_url, collection_url, coverage_note), `artworks.museum_id` FK(`collection` 문자열에서 채움), `exhibitions`(slug, title, museum_id 또는 venue_name, start_date, end_date, summary, official_url, source_url, verified_at), `exhibition_artworks`(exhibition_id, artwork_id, sort_order), `sponsorships`(exhibition_id, sponsor_name, label, click_url, starts_at, ends_at, priority).
- API: `GET /museums`, `GET /museums/{slug}`(작품 + 보유 점수 + 안내 문구), `GET /exhibitions?status=current`, `GET /exhibitions/{slug}`. "진행 중"은 KST 기준 start_date ≤ 오늘 ≤ end_date, 종료되면 자동으로 빠진다.
- 전시 데이터는 `data/mappings/exhibitions.json`에 수동 등록(출처 URL·확인일 필수).
- 협찬: 유료 노출은 `sponsorships`로만 표현하고 화면에 "협찬" 표시를 항상 붙인다. 도슨트 답변·추천 순위에는 협찬 여부를 넣지 않는다. 노출·클릭·저장·도슨트 대화 시작 수를 전시 단위로 기록한다.
- 안내 문구: 미술관 화면 제목 아래와 목록 끝에 "소장품 전체가 아니라 Docentalk에 해설이 준비된 N점" + 공식 컬렉션 링크. 전시 화면에는 "출품작 일부, 일정은 공식 사이트 확인(확인일)".

### 위험
- 이미지 이용 조건: 반 고흐 미술관 이미지는 비상업적 용도만 무료다. 협찬(광고)을 붙이는 순간 별도 라이선스가 필요하다. 협찬 전시는 주최 측이 제공·허락한 이미지를 계약으로 받는 것을 전제로 한다.
- 용어 충돌: 개인 컬렉션 화면의 "나만의 전시" 문구가 실제 전시와 헷갈린다. 문구 변경 여부 결정 필요.

### 다음 작업 (사용자 확인 후, Claude Code)
1. `museums` + `artworks.museum_id` + `/museums` API + 테스트.
2. `/museums`, `/museum/:slug` 화면과 범위 안내.
3. `exhibitions`·`exhibition_artworks` + 수동 데이터 파일 + 화면.
4. `sponsorships` + 협찬 표시 + 노출·클릭 기록.

## 2026-11-22 test_classifier 실패 원인 조사 (Claude Code, 비서 세션 · 코드 미수정)
- 재현: pytest 156 통과 · 9 실패(전부 `test_classifier.py`).
- 원인 1 (8건): 렘브란트·카라바조·모네·세잔이 `artist_aliases.jsonl`에서 `pending_review` 상태다(11-16에 새로 쓴 문서 121건이 미승인). 분류기는 설계대로 "검토 중" 거절(`unreviewed_artist`)을 돌려주는데, 테스트는 이 작가들이 `collected`라고 가정한다. 네 작가를 승인 상태로 바꿔 돌려 보면 8건 모두 통과한다(scratchpad 프로브로 확인, 저장소 미변경). **코드 버그가 아니다. 사용자가 검수를 승인하면 사라진다.**
- 원인 2 (1건, `test_eval_set_never_refuses_answerable_questions`): `tests/questions/rag-eval.json` 30문항 중 12문항이 재구축에서 빠진 작품 slug(the-starry-night, sunflowers-1887, water-lilies, apples-oranges 등)를 가리켜 `KeyError`가 난다. **평가셋을 지금 데이터의 작품으로 옮겨야 재평가가 가능하다.** 이 평가셋은 포트폴리오의 "거절 정확도 0.63" 근거이기도 하다.
- 다음 작업: ① 사용자 검수 승인(위 11-16 항목) ② 평가셋 12문항의 작품을 현재 데이터로 바꿀지 사용자 결정 → 바꾸면 Voyage·Anthropic 키 입력 후 `eval_docent`로 재평가.

## 2026-11-22 평가셋 rag-eval.json 작품 교체 (Claude Code, 비서 세션)
- 변경: `backend/tests/questions/rag-eval.json`만 수정했습니다(코드 미수정). 고친 문항은 18개입니다. 작품이 없어진 12문항은 검수를 마친 고흐·고갱 문서가 있는 작품으로 옮겼고, 유형과 시험 의도는 유지했습니다. 작품은 남았지만 문서 키가 바뀐 6문항(fact-004·005·006, detail-003·008, compare-003)은 키를 고쳤습니다. 문항별 변경표는 `~/secretary/outputs/2026-11-22-docentalk-rag-eval-draft.md`에 있습니다.
- 검증: pytest 157 통과 · 8 실패. `test_eval_set_never_refuses_answerable_questions`는 통과합니다. 남은 8건은 위 원인 1(검수 미승인)입니다. 분류기로 30문항을 모두 돌린 결과, 답할 문항은 모두 rag로 가고 필수 거절 4문항은 모두 거절됩니다. 지정한 slug·doc_key는 모두 데이터에 있습니다.
- 미완료: 재평가(`eval_docent`)는 실행하지 않았습니다(Voyage·Anthropic 키 필요). fact-003·004·008, detail-008, compare-003은 검수 대기 문서에 기대므로 검수 승인 뒤에 재평가해야 합니다.
- 다음 작업: ① 사용자 검수 승인 ② 키 입력 후 `eval_docent` 재평가 ③ 포트폴리오에 수치를 쓸 때는 "평가셋 18문항 교체, 팀 버전 0.63과 문항이 다름"을 함께 적습니다.

## 2026-11-27 미술관·전시 모아보기: 사용자 결정 반영 + 샘플 전시 조사 (Claude 채팅 세션)
### 사용자 결정
1. 진입: 내비게이션 새 항목을 만들지 않는다. 메인 화면에 "진행 중인 전시"를 따로 띄우고, 미술관별·작가별 보기는 "발견하기" 탭에 둔다. (현재 코드에서는 메인 = `/gallery` = "발견하기"로 같은 화면이다. 메인과 발견하기를 나눌지는 사용자 확인 필요.)
2. 개인 컬렉션 이름: "내가 만든 전시"와 "아카이브 폴더"로 바꾼다. 내가 만든 전시는 다른 사람도 온라인에서 볼 수 있게 해 커뮤니티·평론·감상 공유 성격을 키운다.
3. 첫 전시 데이터: 협찬·주관사 접촉 전이므로, 서울에서 진행 중이고 출품작 전체가 확인되는 전시를 샘플로 잡는다.

### 변경 (프론트 문구만, 미커밋·flutter 미검증)
- `feed_page.dart`, `collection_page.dart`, `collection_workspace.dart`, `detail_page.dart`, `state_mypage.dart`, `docent_chat.dart`, `shell.dart`의 화면 문구 49곳.
  - 탭·돌아가기·묶음 제목: "내 컬렉션/나만의 컬렉션" → "아카이브 폴더"
  - 사용자가 직접 만든 묶음: "컬렉션" → "전시"("새 전시", "내 전시에 담기", "내가 만든 전시로 저장" 등)
  - 좋아요·AI 취향·감상 기록 자동 묶음: "컬렉션" → "폴더"
- 바꾸지 않은 것: 라우트(`/collection/...`), 클래스·API 이름, 백엔드 오류 문구(`artlog_api.dart:110`이 "컬렉션은 "으로 시작하는 서버 문구를 그대로 비교한다).
- 만들기 대화상자 문구는 "지금은 나만 볼 수 있어요"로 뒀다. 공개 기능은 아직 없다.

### 미완료: 내가 만든 전시 공개 (설계만)
- `collections`에 `is_public`(기본 false), `public_id`, 소개글 추가(alembic 새 리비전; `0012`는 Voyage 임베딩이 이미 사용).
- 공개 조회 `GET /exhibitions/user/{public_id}`(작성자는 `users.public_id`만 노출), 감상 피드에 공개 전시 노출, 작품별 큐레이터 메모·순서.
- 백엔드 오류 문구("컬렉션은 …")도 그때 함께 "전시"로 바꾸고 `artlog_api.dart:110` 비교문을 맞춘다.

### 서울 진행 중 전시 조사 (2026-11-27 확인)
결론: 공식 웹 페이지에 출품작 전체 목록을 올린 전시는 없었다. 수량과 대표작만 공개한다. 전체 목록에 가장 가까운 순서:
| 전시 | 장소 | 기간 | 출품 | 목록 확인 수준 |
|---|---|---|---|---|
| 아는 사람만 아는 문인화가, 이인상 | 국립중앙박물관 서화1실 | 11.27~2027.3.14 | 21건 22점 | 보도자료 본문 9건. 보도자료 hwpx '붙임 1. 주요 전시품' 미확인. 전부 박물관 소장품 |
| 샤갈, 너머의 여정 | 퐁피두센터 한화(여의도) | 11.24~2027.3.28 | 65점 | 기사에서 10여 점. 전부 퐁피두 소장 |
| 모던 아트의 탄생(쿤스트하우스 취리히) | 국립중앙박물관 특별전시실1 | 11.27~2027.4.18 | 49명 85점 | 공식 페이지 이미지 설명 22점 |
| 툴루즈 로트렉 & 수잔 발라동 | 세종문화회관 세종미술관 | 11.7~2027.2.9 | 31명 110여 점 | 기사에서 3~4점 |
- 제외: 조지아 오키프(과천, 서울 아님), 서도호(500여 점), 추사 김정희(11.22 종료).
- 보도자료: 이인상 `museum.go.kr ... arcId=24125`, 모던 아트 `arcId=24119`(각각 hwpx 첨부). 파일은 내려받지 않았다.

### 다음 작업
1. 사용자가 샘플 전시를 고른다(권장: 이인상).
2. 고른 전시의 전체 목록 확보: 보도자료 hwpx 붙임 확인 → 부족하면 박물관 담당 부서 문의 또는 현장 캡션 기록.
3. `data/mappings/exhibitions.json` 작성(출처 URL·확인일 필수) → `museums`·`exhibitions` 테이블과 API → 메인 "진행 중인 전시" 섹션.
4. flutter가 있는 환경에서 `flutter analyze`·`flutter test`로 이번 문구 변경 확인.

## 2026-11-30 전시 현장 가이드: 설계 축소 · 제안 대상 조사 · 제안서 초안 (Claude Code)
### 변경
- 설계 문서 `docs/superpowers/specs/2026-11-16-museum-exhibition-design.md` 추가. 위 11-12 설계안을 줄인 것이다: 미술관 테이블 없음, `exhibitions`·`exhibition_artworks` 2개, 기간 밖이면 404, 협찬·통계·관리 화면·음성 제외. **구현은 시작하지 않았다(사용자 승인 전).** alembic 번호는 `0012`가 이미 쓰였으므로 `0013`으로 한다.
- 제안서 초안 `proposals/2026-11-30-이인상전-제안서-초안.md` 작성. `proposals/`는 `.gitignore`에 넣어 저장소에 올리지 않는다.
- 이전 세션들의 미커밋 변경(Voyage 임베딩, 작가 10명 데이터, 화면 모션, 화면 문구)을 커밋·푸시했다.

### 조사 결과 (2026-11-30 확인)
- 출품작 전체가 공개된 진행 중 국내 전시는 국립중앙박물관 이인상전 1곳. 전시 페이지 '전시품 목록' 표에 22점이 소장품 번호와 함께 있다(전부 박물관 소장품 번호). 담당: 미술부 02-2077-9498.
- '이 계절의 명작' 교체: 설송도 ~12.28 → 수석도 12.29~1.28 → 구룡연 1.29~3.14.
- 전체 목록이 없는 곳: 모던 아트의 탄생(85점 중 주요 14점 + 저작권 허가 대상 22점 표), 오키프(공식 107점, 오디오 가이드 15트랙 있음), 샤갈(주요 11점), 웨인 티보, 로트렉·발라동, 스페인 미술 500년, 서울 외 지역 전시.

### 검증
- ruff 통과, pytest 157 통과 · 8 실패(전부 `test_classifier.py`, 원인은 위 11-22 항목: 검수 미승인), `flutter analyze` 문제 없음(11-27 문구 변경 포함).
- 미실행: `flutter build`, 화면 확인, Codex 리뷰.

### 미완료
- 현장 가이드 기능 미구현. 제안서의 "시연 주소"가 아직 없다.
- 이인상 22점은 카탈로그에 없다. 해설 문서 작성 → 검수 → 적재 → 임베딩이 필요하다.
- 미확인: 박물관 해설·이미지 이용 조건, 이 전시의 기존 오디오 가이드 유무, 관람료.

### 다음 작업
1. 사용자: 제안서 초안의 [이름]·[연락처]·[서비스 주소]를 채우고 문구를 다듬는다.
2. 사용자: 설계 문서 승인, `data/mappings/exhibitions.json` 새 파일 추가 허락, 예시 전시를 이인상 22점으로 할지 결정.
3. 승인되면 구현 계획 작성 → 백엔드(마이그레이션 `0013`, API, 테스트) → 화면.
4. 이인상 22점 해설 문서를 `data/raw/yi-in-sang/`에 작성하고 사용자가 검수한다.
