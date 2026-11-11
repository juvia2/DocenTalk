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
- Claude API 키: claude.ai Settings > Billing > API credits에서 Console 조직 연결(Max 월 $100 크레딧, 카드 불필요, 연결 후 변경 불가) → platform.claude.com에서 API 키 발급 → workspace 지출 한도 설정.
- OpenAI: 임베딩용 소액 충전과 월 사용 한도 설정 → `OPENAI_API_KEY`.
- TiDB Cloud 새 클러스터, Firebase 프로젝트(웹앱 + 서비스 계정 JSON), Railway 서비스, Vercel 프로젝트(Root Directory `frontend`).
- 도메인이 정해지면 자리표시자 4종을 실제 값으로 교체하고 Railway `CORS_ORIGINS`, `MCP_ALLOWED_HOSTS`, Firebase 승인 도메인에 등록한다.

### D. 새 GitHub 레포 연결 (사용자 확인 후)
`gh`가 있고 로그인돼 있으면: `gh repo create <이름> --private --source . --remote origin --push`
없으면: `git remote add origin https://github.com/<본인ID>/<새레포>.git && git push -u origin main`
히스토리는 이미 새로 시작한 상태이므로 그대로 push한다.

### E. 환경 구성 (비밀값은 사용자가 입력)
1. `.env.example` → `.env` 복사 후 사용자가 값 입력.
2. `cd backend && uv run alembic upgrade head` (`0005`는 기존 데이터가 있으면 실패 — 새 DB에서는 정상).
3. 데이터 적재: `scripts.build_chunks`, `scripts.sync_chroma`(임베딩은 OpenAI 키 필요).
4. 로컬 실행으로 도슨트 답변 흐름 확인.

### F. 문서 정리
`README.md`는 팀 소개문이고 스크린샷 URL이 팀 레포 커밋에 고정돼 있어 새 레포용으로 다시 쓴다(이미지는 레포 안으로 옮기거나 제거).

## 미완료·위험
- `tests/test_classifier.py` 15개 실패(기존 문제): 분류기가 다른 작가 질문에 `('refuse', 'unselected_artist')`를 돌려주는데 테스트는 `('other_artist', None)`을 기대한다. 분류기 코드와 테스트 중 어느 쪽이 최신 의도인지 확인 후 한쪽을 맞춰야 한다. 원본 폴더(`/Users/ju/Documents/chat with Docent`)에서 같은 테스트가 통과하는지 비교하면 빠르다.
- Claude 전환 후 실제 응답 미검증: 타임아웃 25초 유지(Haiku 5.5는 기본으로 thinking이 켜져 있어 지연이 늘 수 있음). 첫 실호출에서 P95를 보고 필요하면 범위 판단만 `effort` low 적용을 검토.
- 루트 `README.md`·`docs/architecture.md`에는 아직 `gpt-4.1-mini` 표기가 남아 있다(F에서 정리).
- Flutter 테스트·웹 빌드 미실행(이 컴퓨터에 flutter 없음). `ARTLOG_DEMO` 기본값이 `true`라 프로덕션 빌드는 `ARTLOG_DEMO=false`와 `https://` `API_BASE_URL`이 필요하다.
- Claude 크레딧 소진 시 다음 결제 주기까지 도슨트 답변이 중단된다 → 호출 횟수 제한과 지출 한도 설정을 권장한다.
- 이 클론이 `/Users/ju/Documents/chat with Docent`(기존 로컬 원본)와 같은 버전이라고 가정하지 않는다. 필요하면 두 폴더의 `git log`를 비교한다.
