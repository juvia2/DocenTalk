# 2026-12-17 웹 화면 콘솔 "Null check operator used on a null value" (기존 문제, 미해결)

## 발견
이인상전 시연화면(정적 빌드, `proposals/yi-in-sang-2026/demo/web`, `ARTLOG_DEMO=true`)을 agent-browser로 열었을 때 콘솔에 `[error] Null check operator used on a null value` 1건이 찍힌다(`main.dart.js` 난독화 스택, 화면 표시는 정상).

## 원인 확인
- 같은 시각 5173(API 모드 빌드, `ARTLOG_DEMO=false`)의 메인 화면에서도 같은 오류가 1건 찍힌다 → 이번 변경(미리보기 모드 전시 대화)과 무관한 기존 문제.
- 릴리스 빌드라 위치를 못 짚었다. `lib/ui/personal_recommendations.dart:74`의 `snapshot.data!`가 후보지만 확인하지 못했다.

## 조치
없음(범위 밖). 시연화면 동작에는 영향이 없다.

## 다음
`flutter build web --profile`로 빌드해 같은 화면을 열고 스택의 파일·줄을 확인한 뒤 고친다.
