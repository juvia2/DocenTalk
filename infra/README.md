# infra

로컬 실행과 배포에 필요한 설정 파일을 둡니다.

## 들어갈 파일

- `docker-compose.yml`: 백엔드와 프론트엔드를 함께 띄우는 구성
- `backend.Dockerfile`, `frontend.Dockerfile`
- 배포 환경별 설정 예시 (비밀값 제외)

## 배포 구성

| 대상 | 위치 | 설정 |
| --- | --- | --- |
| 백엔드 API | Railway | `infra/stage-backend.sh`로 모은 폴더를 `railway up`으로 올림 (아래) |
| 프론트엔드 | Vercel | `frontend/vercel.json` (Root Directory `frontend`) |

Railway는 새 서비스에서 `railway.toml`(Config as Code)을 읽지 않고, 기존 서비스도 2027-01-01부터 읽지 않습니다(Railway 문서, 2026-12 확인). 전시 폴더(`proposals/`)는 깃에 올리지 않으므로(DECISIONS) GitHub 빌드로는 넣을 수 없습니다. 그래서 필요한 파일만 새 폴더에 모아 올립니다. 비밀값(`.env`)은 들어가지 않습니다.

```bash
EXHIBITION_DIRS=proposals/yi-in-sang-2026 infra/stage-backend.sh /tmp/docentalk-api   # 저장소 밖 새 폴더
railway up /tmp/docentalk-api --service <서비스>
```

컨테이너가 시작할 때 `infra/start-backend.sh`가 TiDB에 저장된 벡터로 Chroma를 다시 만들고(임베딩 비용 없음, 본 카탈로그 약 5초) 등록된 전시마다 전용 DB로 같은 일을 한 뒤 서버를 띄웁니다. 그래서 Chroma 볼륨이나 Chroma Cloud가 필요 없습니다(Chroma Cloud는 2026-12-22 서비스 종료). 상태 확인 경로 `/api/health`는 서비스 설정에 넣습니다.

Railway 환경변수:

| 이름 | 값 |
| --- | --- |
| `TIDB_HOST`, `TIDB_PORT`, `TIDB_USERNAME`, `TIDB_PASSWORD`, `TIDB_DATABASE` | TiDB Cloud 접속 정보 |
| `CORS_ORIGINS` | `https://<your-web-domain>` (여러 개면 쉼표로 구분) |
| `AUTH_MODE` | 개발은 `dev`, Firebase 검증 코드 배포와 서버 인증 정보 설정 후 `firebase` |
| `FIREBASE_PROJECT_ID` | `<your-firebase-project-id>` |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | 서비스 계정 JSON 전체를 Railway 비밀 환경변수로 주입. 대안은 `GOOGLE_APPLICATION_CREDENTIALS`로 서버에 마운트한 JSON 파일 지정 |
| `ANTHROPIC_API_KEY` | Claude API 키 (도슨트 답변·범위 판단·컬렉션 도우미). 없으면 생성 요청은 503 안내 |
| `ASSISTANT_MODEL` | `claude-sonnet-5-5`(기본). `claude-haiku-5-5`는 더 싸지만 출처 기관·대상을 바꿔 말한 기록이 있다 |
| `VERIFIER_MODEL` | 빈 값(꺼짐, 기본) 또는 `claude-sonnet-5-5`. 답변 문장을 자료와 대조하는 검사 모델. 평가 승인 전에는 비워 둔다 |
| `VOYAGE_API_KEY` | 임베딩 전용 (Voyage AI `voyage-4`, 1024차원, 질문 임베딩·청크 적재) |
| `TTS_SECRET` | 답변 문장 서명 키 (`openssl rand -hex 32`). 없으면 읽어주기 비활성(503). 서비스 계정에 Cloud Text-to-Speech API 사용 권한 필요 |
| `TTS_VOICE_KO_FEMALE`, `TTS_VOICE_KO_MALE`, `TTS_VOICE_EN_FEMALE`, `TTS_VOICE_EN_MALE` | 언어·성별별 읽어주기 목소리. 넣지 않으면 고른 목소리(여성 `ko-KR`·`en-US-Chirp3-HD-Despina`, 남성 `ko-KR-Chirp3-HD-Alnilam`·`en-US-Chirp3-HD-Algenib`)를 쓴다. 빈 값으로 넣으면 그 언어·성별은 503 |
| `TTS_FREE_CHARS_PER_MONTH` | 월 무료 글자 수(기본 1000000, WaveNet은 4000000). 서버가 90%에서 멈춘다 |
| `EXHIBITION_DIRS` | 공개할 전시 폴더 (예: `proposals/yi-in-sang-2026`). 스테이징 때 쓴 값과 같아야 함. 이때 TiDB는 `TIDB_DATABASE_URL`이 아닌 위 5개 값으로 넣는다 |
| `EXHIBITION_PASS_SECRET` | 전시장 통행증 서명 키 (`openssl rand -hex 32`) |
| `MCP_ALLOWED_HOSTS` | 백엔드 호스트 이름 (스킴·경로 없이) |

Firebase 모드에서는 Admin SDK가 서명·만료·프로젝트를 검증한 ID 토큰의 UID만 TiDB 사용자로 매핑합니다. 검증 실패는 401이며 개발 사용자로 대체하지 않습니다. 관리자 JSON은 서버에서만 사용하고 Vercel 또는 Git에 넣지 않습니다. `AUTH_MODE` 전환은 이 코드가 dev에 병합되어 Railway에 배포된 뒤 진행합니다.

마이그레이션은 컨테이너 시작 시 자동 실행하지 않습니다. 기존 데이터가 있으면 실패하는 마이그레이션(`0005`)이 있어서, 로컬에서 확인한 뒤 `uv run alembic upgrade head`로 직접 적용합니다.

로컬 빌드 확인:

```bash
infra/stage-backend.sh /tmp/docentalk-api && docker build -t docentalk-api /tmp/docentalk-api
docker run --rm -p 8000:8000 --env-file <(grep -v '^CHROMA_PATH=' .env) docentalk-api   # 로컬 CHROMA_PATH는 빼야 컨테이너 경로를 씀
```

## TiDB 는 어디서 실행하는가

TiDB는 TiDB Cloud의 클러스터를 사용하므로 `docker-compose.yml`에 넣지 않습니다. 백엔드 컨테이너가 환경변수의 접속 정보로 클라우드에 연결합니다.

같은 클러스터를 여러 환경이 쓰면 데이터가 섞입니다. 개발용과 운영용 데이터베이스 이름을 나누고, 테스트는 별도 데이터베이스에서 돌립니다.

## 확인할 설정

| 항목 | 내용 |
| --- | --- |
| CORS | 백엔드가 프론트 주소(`CORS_ORIGINS`)를 허용해야 브라우저 요청이 통과합니다. |
| API 주소 | Flutter의 `API_BASE_URL`은 빌드할 때 고정됩니다. 실제 서버 모드는 `ARTLOG_DEMO=false`를 함께 설정합니다. 배포 주소가 바뀌면 다시 빌드합니다. |
| 연결 수명 | TiDB Cloud Starter는 오래 열린 연결을 끊을 수 있습니다. 엔진의 `pool_recycle` 설정을 유지합니다. |
| 시간대 | 컨테이너 시간대와 무관하게 열람 날짜는 `APP_TIMEZONE` 기준으로 계산합니다. |

## 규칙

- 비밀번호, TiDB 접속 문자열, API 키, 인증서 원본을 이 폴더나 Git에 커밋하지 않습니다.
- 이미지에 `.env`를 복사해 넣지 않습니다. 실행할 때 환경변수로 주입합니다.
- 시연 전에 시연용 데이터베이스에서 추천과 챗봇을 한 번씩 실행해 정상 동작을 확인합니다.
