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
- 결과: Free로는 새 프로젝트를 만들지 못했다. 결정 대기(Hobby 업그레이드 또는 `kontext` 정리 — `kontext`는 사용자 소유라 건드리지 않았다).
