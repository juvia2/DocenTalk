# 2026-12-14 운영 배포(A3) 진행 기록

## 순서
1. Railway Hobby 요금제 (결제는 사용자)
2. `railway init --name docentalk`, 서비스 `docentalk-api`, 상태 확인 경로 `/api/health`
3. Firebase 프로젝트·웹앱·서비스 계정, Vercel(`juvia2/DocenTalk`, Root Directory `frontend`)
4. 환경변수(목록은 `infra/README.md`). 비밀값은 사용자가 직접 입력
5. 운영 TiDB에 alembic 0017(tts_usage) 적용 전 사용자 재확인

## 진행
- 확인: 이 컴퓨터에 `railway` CLI는 있고(`/opt/homebrew/bin/railway`) `vercel`·`firebase`·`gcloud` CLI는 없다. Vercel·Firebase는 크롬 화면으로 진행한다.
- 발견: 연결된 Chrome에서 Railway(`railway.com/workspace/plans`)가 로그인되어 있지 않다(로그인 화면, GitHub/Google 선택).
- 조치: 로그인은 사용자가 Chrome 창에서 직접 한다. 로그인 뒤 Hobby 요금제 화면까지 진행한다.
- 발견: 체험 기간 종료로 배포 일시 중지. Plans 화면에 Hobby($5)·Pro($20)와 맨 아래 Free가 있었다(처음에 Free를 놓쳤다).
- 조치: 사용자 선택(A)으로 Free로 다운그레이드. 확인 창 내용: 상시 실행 → 서버리스 배포, 서비스당 1 vCPU/0.5GB, 지역 무작위. 완료 메시지 "downgraded to the free plan".
- 발견: `railway init --name docentalk`가 "Free plan resource provision limit exceeded. Please upgrade to provision more resources!"로 실패. 같은 워크스페이스에 기존 프로젝트 `kontext`(0/1 서비스 온라인)가 있다.
- 원인 확인: Railway 화면 상단 배너 "Upgrade required: Free trial already used … Until then, this workspace can't create new resources or deploy. Adding a payment method alone does not lift this restriction." 이 이메일/GitHub 계정이 이전에 무료 체험을 썼기 때문에 유료 플랜(Hobby) 전에는 생성·배포가 안 된다. Free에서 `kontext` 정리는 해결책이 아니다.
- 참고: 플랜 변경 직후 CLI가 `Unauthorized`가 되어 `railway login --browserless`로 다시 로그인했다(사용자가 Chrome에서 Authorize). 이후 `railway whoami` 정상.
- 결과(2026-12-16): 사용자가 Hobby로 결제. Plans 화면 "You're on the Hobby Plan". 제한 해제 후 `railway init --name docentalk` 성공(프로젝트 ID 98118511-9d30-4f55-a99f-38ed4948a5a0, 환경 production), `railway add --service docentalk-api`로 서비스 생성(ID eeabf66e-d535-49ab-a2b7-b8e6426f30fc). Chrome 서비스 설정에서 Healthcheck Path `/api/health` 입력 — Railway에 "Apply 1 change"(대기)로 남아 있고, 운영 배포 승인 전이라 Deploy는 누르지 않았다.
- Firebase(2026-12-16): 프로젝트 `docentalk`(번호 663452770161, Blaze, Cloud 무료 체험 크레딧 2027-03-10 종료)와 웹앱 `docentalk`(앱 ID `1:663452770161:web:00faa9b5e6d14700e8a0d0`)가 이미 있었다. 로그인 제공업체는 이메일/비밀번호·익명만 켜져 있었는데 앱은 Google 로그인 팝업을 쓰므로(`frontend/lib/auth/firebase_session.dart`) 사용자 승인("진행해")으로 Google 제공업체를 켰다(공개용 이름 `Docentalk`, 지원 이메일은 계정 이메일). 새로고침으로 "사용 설정됨" 확인.
- Vercel: 로그인된 계정 범위 `d`(Hobby)에 팀·프로젝트가 없다("Deploy your first project"). `juvia2/DocenTalk` 연결은 아직 안 했다.
- 미완료: 서비스 계정 JSON 발급·Railway 변수 입력(사용자), 승인된 도메인에 Vercel 주소 추가, Cloud Text-to-Speech API 활성화 여부 확인, Vercel 연결, 환경변수, alembic 0017.
- (이전) Free로는 새 프로젝트를 만들지 못했다. 결정 대기(Hobby 업그레이드 또는 `kontext` 정리 — `kontext`는 사용자 소유라 건드리지 않았다).

## 2026-12-17 진행
- Vercel: GitHub(`juvia2`) 연결 뒤 `juvia2/DocenTalk`(main)을 Root Directory `frontend`, 프리셋 Other로 가져와 프로젝트 `docentalk-frontend` 생성. 이메일 본인 확인 코드는 사용자가 채팅으로 알려 주어 입력했다(제가 조작하는 Chrome 창은 사용자 화면에 보이는 창과 별개라 직접 입력할 수 없었다).
- 발견: 첫 Production 빌드 실패. 로그 "Production API mode requires an explicit HTTPS API_BASE_URL." (`frontend/scripts/write-build-defines.mjs`). 원인: 백엔드 주소를 넣지 않았다. 조치: Railway 공개 주소 `https://docentalk-api-production.up.railway.app`를 `API_BASE_URL`(Production)로 추가하고 재배포. 결과: Ready, `https://docentalk-frontend.vercel.app` 응답 200. 빌드된 코드는 원격 main 86dfcd6.
- Vercel 환경변수: FIREBASE_API_KEY·APP_ID·MESSAGING_SENDER_ID·PROJECT_ID·AUTH_DOMAIN(Firebase 웹앱 설정에서 가져옴), ARTLOG_DEMO=false, API_BASE_URL.
- Firebase: 승인된 도메인에 `docentalk-frontend.vercel.app` 추가. 서비스 계정 키는 제가 발급해 Railway 변수로 옮기고 내려받은 파일은 삭제했다.
- Railway 변수(이름만): TIDB_HOST/PORT/USERNAME/PASSWORD/DATABASE·ANTHROPIC_API_KEY·VOYAGE_API_KEY는 사용자 승인("A")으로 로컬 `.env`에서 옮김(값 미출력). TTS_SECRET·EXHIBITION_PASS_SECRET·EXHIBITION_REVIEW_CODE는 무작위 생성(검토용 코드는 `~/.docentalk-review-code`에 저장). AUTH_MODE=firebase, FIREBASE_PROJECT_ID, ASSISTANT_MODEL, EXHIBITION_DIRS, MCP_ALLOWED_HOSTS, CORS_ORIGINS, FIREBASE_SERVICE_ACCOUNT_JSON.
- 주의: 운영 TiDB 데이터베이스가 개발과 같은 `docentalk`이다(사용자 선택 A).
- 백엔드 배포(사용자 승인): `railway up`을 `railway up /tmp/docentalk-api`로 하면 "prefix not found"로 실패했다. 스테이징 폴더 안에서 `--project`·`--environment`·`--service`를 주고 실행하니 빌드·배포 완료. `/api/health`는 시작 직후 502였다가(Chroma 재구성 중) 200 `{"status":"ok"}`. Vercel 주소를 Origin으로 한 요청에 `access-control-allow-origin`이 돌아온다.
- 확인하지 못한 것: 실제 로그인(Firebase)·도슨트 답변·소리로 듣기의 화면 동작, Cloud Text-to-Speech API 활성화, Railway 서비스 설정의 Healthcheck Path 적용 여부, alembic 0017(사용자 재확인 전까지 미적용), 로컬 HEAD e55c348과 원격 main 86dfcd6 차이.

