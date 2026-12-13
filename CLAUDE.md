# Docentalk (솔로 포크) — Claude Code 안내

작업을 시작하기 전에 반드시 `docs/HANDOFF.md`와 `docs/DECISIONS.md`를 읽는다.
HANDOFF의 "다음 작업"을 위에서부터 순서대로 실행하고, 사용자가 직접 해야 하는 항목(계정·키·결제)에서는 멈추고 정확한 명령/값을 안내한다.

## 규칙
- 비밀값(`.env`, API 키, 서비스 계정 JSON)은 커밋·출력하지 않는다. 사용자가 직접 입력한다.
- 운영 배포는 사용자 승인 없이 하지 않는다.
- 팀 레포(SKNETWORKS-FAMILY-AICAMP/SKN35-3rd-1Team)를 원격으로 다시 추가하지 않는다.
- 모바일(android/ios) 플랫폼은 추가하지 않는다 (앱 출시 보류, DECISIONS 참고).
- `data/`, `docs/eval/*.json`, 팀 시절 기록 문서는 수정하지 않는다.
- 테스트·진행 중 문제가 생기면 건마다 `docs/troubleshooting-YYYY-MM-DD-<주제>.md`를 만들어 발견→원인→조치→결과를 적고, 이후 진행도 같은 파일에 갱신한다. HANDOFF에는 한 줄 요약과 경로만 둔다.
- 작업 종료 시 `docs/HANDOFF.md`에 변경·검증·미완료·다음 작업을 갱신하고, 결정은 `docs/DECISIONS.md`에 추가한다.

## 명령
- 백엔드 테스트: `cd backend && UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 pytest -q`
- 린트: `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 ruff check backend`
