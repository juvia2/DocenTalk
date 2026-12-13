<div align="center">
  <img src="frontend/assets/branding/docentalk-logo.png" alt="Docentalk 이젤 로고" width="330" />

# Docentalk

### 그림을 만나고, 이야기를 나누고, 나의 시선을 기록하다.

**자료에 근거한 AI 도슨트와 함께 작품을 이해하고, 감상과 취향을 쌓아가는 온라인 미술관**

</div>

## 서비스 소개

**Docentalk**은 작품을 고르는 순간부터 감상을 남기는 순간까지 이어지는 미술 감상 서비스입니다. 작가·사조별 목록에서 작품을 발견하고, 작품 상세에서 AI 도슨트에게 질문합니다. 답변에 연결된 자료의 제목·출처·이용 조건을 함께 확인할 수 있습니다.

감상이 끝나면 공개 또는 비공개로 생각을 남깁니다. 공개 감상 피드에서 다른 감상가의 시선을 만나고, 내 피드에서 좋아요한 그림·관심 작가·컬렉션·감상 캘린더를 모아 봅니다.

**서비스명**은 미술관 해설자 **Docent**와 대화 **Talk**를 연결했습니다.

## 현재 상태

- 데이터: 출처가 분명한 자료로 다시 구축하는 중입니다. 작가 10명(작품 278점, 해설·노트 등 문서 383건, 소장처·공공기관 자료 근거)을 적재했고, 문서 청크 940개를 검색합니다. 위키백과 기반 자료는 쓰지 않습니다. 수집 형식은 [`docs/collection-guide.md`](docs/collection-guide.md)를 따릅니다.
- 출발점: SK네트웍스 Family AI 캠프 35기의 팀 프로젝트(3차 1팀)에서 시작했습니다. 이후 개인 프로젝트로 분리해 데이터·구현·배포를 다시 만들고 있습니다.
- 인프라: TiDB·Chroma·Firebase·Railway·Vercel은 본인 계정으로 새로 만들어 연결합니다. 필요한 값은 [`.env.example`](.env.example)과 [`infra/README.md`](infra/README.md)에 있습니다.

## 주요 기능

| 영역 | 기능 |
| --- | --- |
| 작품·작가 탐색 | 오늘의 그림, 검색·사조 필터·더 보기, 작가 소개와 작품 모음 |
| AI 도슨트 | 작품별 질의응답, 스트리밍 답변, Easy / Standard / Deep 설명, 대화 복원·초기화 |
| 근거 확인 | 답변에 쓴 자료의 제목·기관·URL·라이선스 표시 |
| 감상 기록·피드 | 공개·비공개 감상, 감상 피드, 사용자 팔로우 |
| 내 피드 | 감상 캘린더, 좋아요, 관심 작가, AI 한 줄 취향 소개 |
| 컬렉션 | 직접 구성하는 컬렉션, AI 취향 테마 컬렉션, 자연어 컬렉션 도우미 |
| MCP | 인증된 도구로 외부 AI에서 컬렉션 조회·검색·생성·담기 |
| 로그인 | Firebase 이메일·Google 로그인 |

## 기술 아키텍처

```mermaid
flowchart TB
    U[사용자 브라우저]
    F[Flutter Web · Vercel]
    FB[Firebase Authentication]
    API[FastAPI · Railway · REST / SSE]
    DB[(TiDB Cloud · 사용자 / 작품 / 감상 / 대화 / 컬렉션 / 벡터 원본)]
    R[질문 분류 → 범위 제한 검색 → 근거 기반 생성 → 출처 검증]
    CH[(Chroma · 청크 / 작품 벡터 검색)]
    AI[Claude · claude-sonnet-5-5 / Voyage AI · voyage-4]
    MCP[인증된 FastMCP · /mcp/]
    INGEST[수집·검수 → 전처리 → 청킹·임베딩 → 동기화]
    U --> F
    F -->|이메일 / Google| FB
    F -->|Bearer · /api| API
    API -->|Firebase Admin 검증| FB
    API --> DB
    API --> R
    R --> DB
    R --> CH
    R --> AI
    MCP --> DB
    INGEST --> DB
    INGEST --> CH
```

브라우저는 TiDB·Chroma·Claude·Voyage에 직접 연결하지 않습니다. Firebase 공개 웹 설정만 프론트에 주입하고 DB 비밀번호·모델 키·Admin 서비스 계정은 서버에 둡니다.

| 계층 | 기술 |
| --- | --- |
| 프론트 | Flutter Web, GoRouter, Firebase Auth |
| API | FastAPI, Pydantic, SQLAlchemy, Alembic |
| DB·검색 | TiDB Cloud, Chroma |
| AI | Claude `claude-sonnet-5-5`(답변), Voyage AI `voyage-4`(임베딩 1024차원), LangChain |
| 외부 도구 | MCP Python SDK / FastMCP |
| 배포 | Vercel, Railway, Docker |
| 품질 | pytest, Ruff |

### RAG 답변의 흐름

1. 질문을 작품 관련·범위 밖·서비스 기능 요청으로 분류합니다.
2. TiDB에서 선택한 작품·작가에 연결된 **승인 문서**로 검색 범위를 좁힙니다.
3. 질문 임베딩으로 Chroma를 검색하고 작품 자체 해설의 자리를 보장합니다.
4. 근거와 최근 대화, 설명 난이도로 답변을 생성합니다.
5. 문서 ID·출처를 검증한 최종 답변을 반환하고 로그인 사용자의 대화를 저장합니다.

## 실행

```bash
# 백엔드
cp .env.example .env        # 값 채우기
uv sync
cd backend
uv run alembic upgrade head
uv run python -m scripts.preprocess
uv run uvicorn app.main:app --reload

# 프론트엔드 (미리보기 모드)
cd frontend
flutter pub get
flutter run -d chrome
```

데이터 적재·임베딩 순서는 [`backend/scripts/README.md`](backend/scripts/README.md), 프론트 설정과 배포는 [`frontend/README.md`](frontend/README.md)를 참고하세요. 비밀번호·API 키·서버 인증 키는 README나 클라이언트 소스에 넣지 않습니다.

| 문서 | 내용 |
| --- | --- |
| [API 명세](docs/api.md) | 화면과 서버 간 요청·응답 계약 |
| [아키텍처](docs/architecture.md) | 배포 구성, 청킹·검색 설계 |
| [DB 설계](docs/db/db-design.md) | ERD, 테이블, 추천 쿼리 |
| [프롬프트](docs/prompts.md) | 설명 스타일·근거·거절 규칙 |
| [테스트 계획](docs/test-plan.md) | RAG·사용자 활동 테스트 기준 |

## 폴더 구조

```text
Docentalk/
├── frontend/          Flutter Web 앱
├── backend/
│   ├── app/           FastAPI 라우팅·서비스·RAG·MCP·모델
│   ├── alembic/       DB 마이그레이션
│   ├── scripts/       전처리·적재·임베딩·평가
│   └── tests/         서버 테스트
├── data/              원자료(raw)·매핑·전처리 산출물(processed)
├── docs/              설계·API·프롬프트·테스트
├── infra/             Docker·배포
└── pyproject.toml     Python 의존성
```
