# 2026-12-13 전시 전용 DB가 통합 코드보다 뒤처져 500

## 발견
- 통합 브랜치(`feat/exhibition-review-access`)로 API를 띄우고 `/api/x/yi-in-sang-2026`를 부르니 500. 로그: `Unknown column 'artworks.description_en' in 'field list'`.

## 원인
- 전시 전용 DB `docentalk_x_yi_in_sang_2026`이 마이그레이션 `20261204_0015`에서 멈춰 있었다. 영어 열(`0016`)과 읽어주기 카운터(`0017`)는 본 DB에만 적용돼 있었다(본 DB는 `0017`). 전시 DB는 환경 변수로 DB 이름만 바꿔 따로 올려야 한다.

## 조치
- `source proposals/yi-in-sang-2026/env.sh` 후 `alembic upgrade head`. 둘 다 추가만 하는 마이그레이션(열 추가, 새 테이블)이라 기존 데이터는 그대로다.

## 결과
- 전시 DB `0017 (head)`. 같은 서버로 확인: 링크 없이 홍보용 3점, 틀린 코드 403, 검토용 코드로 12점, 통행증 없는 대화 403. 대화는 통행증이 있어도 크레딧·승인 문서가 없어 모델 단계에서 실패(예상).

## 배포 때 주의
- 새 스키마 마이그레이션이 생기면 본 DB와 전시 DB 둘 다에 적용해야 한다. 배포 작업표(`proposals/yi-in-sang-2026/월요일-작업표.md`)에 넣었다.
