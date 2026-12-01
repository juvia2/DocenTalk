# Docentalk · Flutter Web

AI 도슨트와 작품을 이야기하고 감상을 기록하는 Flutter 웹입니다. 작품을 발견하는 화면은 검은 전시 공간, 감상 읽기와 개인 기록은 따뜻한 흰색 화면으로 구성했습니다. 데스크톱·태블릿·모바일을 지원합니다.

서비스 표시 이름은 **Docentalk**입니다. 내부 패키지 이름 `artlog_web`과 `ARTLOG_DEMO` 환경변수는 이전 이름을 그대로 씁니다.

## 실행

Flutter stable와 Dart 3.10 이상이 필요합니다.

```bash
cd frontend
flutter pub get
flutter run -d chrome
```

기본 실행은 **미리보기 모드**입니다. `assets/catalog.json`(작가 10명·작품 275점, `backend/`에서 `uv run python -m scripts.build_demo_catalog`로 `data/processed`에서 다시 만든다)을 쓰고, 좋아요·팔로우·열람 기록은 현재 브라우저에 저장합니다. 도슨트는 준비된 예시 안내를 제공합니다.

실제 API를 사용하려면:

```bash
flutter run -d chrome --dart-define=ARTLOG_DEMO=false --dart-define=API_BASE_URL=http://localhost:8000
```

`API_BASE_URL`은 서버 루트 또는 `/api`까지의 주소입니다. 비어 있으면 현재 웹사이트와 같은 출처를 사용합니다. Flutter는 `.env`를 자동으로 읽지 않으며 위 값은 빌드 시 결정됩니다. API 키나 서버 비밀값을 프론트엔드에 넣지 마세요.

서버 명세는 `docs/api.md`입니다. 운영 배포는 `ARTLOG_DEMO=false`와 `API_BASE_URL=https://<your-api-domain>/`를 사용합니다. 인증 전환과 검증 범위는 [엔드포인트 점검표](docs/endpoints.md)를 참고하세요.

## Firebase 로그인 및 Vercel 배포

Firebase는 본인 프로젝트 `<your-firebase-project-id>`, Vercel은 본인 프로젝트 `<your-vercel-project>`를 사용합니다. Firebase Authentication에서 이메일/비밀번호(필요하면 Google) 공급자를 활성화하고, 운영 주소 `https://<your-web-domain>`를 승인 도메인에 등록하세요. Firebase 웹앱 설정은 Vercel 환경변수에 등록하며 Git에 저장하지 않습니다. 웹 설정은 브라우저용 공개 값이며 서비스 계정·Admin 키와 구분합니다.

```bash
flutter run -d chrome --dart-define-from-file=.dart-defines.local.json
```

로컬 파일은 `firebase.config.example.json`을 복사해 작성합니다. `.dart-defines*.json`은 Git에서 제외되어 있습니다. 기본 `auto` 모드는 Firebase 웹 설정이 모두 있으면 Firebase를 사용하고, 없으면 로컬 미리보기 로그인을 유지합니다.

Vercel에서는 **Root Directory를 `frontend`, Framework Preset을 Other**로 설정합니다. `vercel.json`이 Flutter SDK 준비·빌드·결과 폴더를 지정합니다. 빌드 환경변수는 `scripts/write-build-defines.mjs`가 읽는 `AUTH_PROVIDER`, `ARTLOG_DEMO`, `API_BASE_URL`, `FIREBASE_*`입니다.

## 화면과 동작

- 발견하기: 사조·작가 필터, 검색, 정렬, 더 보기, 작품 좋아요. 로그인하면 맞춤 작품·작가 추천을 표시합니다.
- 작품 상세: 이미지 확대, 감상 노트·작품 정보·이미지 출처, 비슷한 작품, 작가 팔로우.
- 도슨트: 저장 대화 복원·초기화, 실시간(SSE) 답변·근거 원문·라이선스 표시, 범위 밖 질문 안내, 오류 재시도.
- 작가 이야기: 작가 목록·검색·개별 작품 모음.
- 내 서재: 월별 감상 캘린더, 다이어리 공개/비공개, 저장 대화.
- 감상 피드·마이페이지: 공개 감상, 내 컬렉션(`/#/collection/{id}`), 좋아요한 그림, 관심 작가, 설정(`/settings`).
- Firebase 모드 로그인: 이메일 로그인·회원가입·비밀번호 재설정, Google 로그인, 첫 로그인 온보딩. API 요청마다 ID 토큰을 붙이고 401이면 토큰을 갱신해 한 번 재시도합니다.

ERD와 프론트의 테이블·API 대응은 [ERD 연결 점검](docs/erd-mapping.md)에 있습니다.

## 빌드와 확인

```bash
flutter analyze
flutter test
flutter build web --release --dart-define=ARTLOG_DEMO=false --dart-define=API_BASE_URL=https://<your-api-domain>
```

빌드 결과는 `build/web/`입니다. 해시 라우팅(`/#/gallery`, `/#/artwork/{id}` 등)으로 새로고침과 직접 진입을 지원합니다. API가 다른 출처라면 백엔드 `CORS_ORIGINS`에 웹 주소를 넣어야 합니다.

## 구성

| 경로 | 역할 |
| --- | --- |
| `lib/main.dart` | 앱, 테마, 라우팅 |
| `lib/pages/` | 발견하기·작품·작가·서재 화면 |
| `lib/ui/` | 공통 구성 요소·도슨트 대화 |
| `lib/api/artlog_api.dart` | HTTP 요청·인증·오류 처리 |
| `lib/models.dart`, `lib/state.dart` | 응답 매핑·상태·로컬 저장 |
| `assets/catalog.json` | 미리보기 전용 데이터 |
| `public/artworks/`, `assets/fonts/` | 미리보기 작품 이미지·폰트·라이선스 |
| `web/` | Flutter 웹 시작 페이지와 로더 |
| `test/` | 요청 계약·실패 처리·화면 크기별 검증 |
| `docs/endpoints.md` | 실제 서버 계약과 인증 전환 상태 |

폰트 라이선스 원문은 `assets/fonts/licenses.json`과 앱의 라이선스 화면에 있습니다.
