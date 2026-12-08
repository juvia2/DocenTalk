# English Localization — Frontend Implementation Plan

**Goal:** `KO | EN` 전환, 화면 문구 영어화, 모든 API 요청에 `lang` 전달. 한국어 화면은 그대로다.

**Spec:** `docs/superpowers/specs/2026-12-05-english-localization-design.md` §1, §5, §6 (설계의 2·4단계를 함께 한다)

**Architecture:** Flutter `gen-l10n`(`lib/l10n/app_ko.arb` 템플릿, `app_en.arb`). 위젯 밖(상태·API·모델)에도 문구가 있으므로 `lib/l10n/strings.dart`의 전역 `tr`을 쓴다. 언어는 시작할 때 한 번 정하고, 전환하면 저장한 뒤 **페이지를 새로고침**한다(상태·캐시·API 데이터가 전부 새 언어로 다시 온다).

## Global Constraints
- 한국어 문구는 한 글자도 바꾸지 않는다. `app_ko.arb`의 값은 지금 코드의 문구 그대로다.
- 첫 방문: 브라우저 언어가 `ko`로 시작하면 한국어, 아니면 영어. 전환하면 브라우저에 저장.
- `lang=en`일 때만 요청에 `lang`을 붙인다(한국어 요청 URL은 그대로).
- 번역하지 않는 것: 출처 문서 제목, 이미지 크레디트·라이선스 원문, 사용자가 쓴 글, 전시 데이터, `ARTLOG_DEMO` 예시 답변.
- 설명이 한국어로 대체되면(`description_lang`·`summary_lang` = `ko`, 화면 언어 `en`) "This text is in Korean."를 작게 보인다.
- 영어 문구는 사용자 검수 대상이다.

## Tasks
1. 기반: `intl`·`l10n.yaml`·`strings.dart`, 언어 결정, `uri()`의 `lang`, 헤더·푸터 `KO | EN`, 409 문구 비교(서버 영어 문구 2개 포함). 테스트 먼저.
2. 문구 이관(파일 묶음 4개를 병렬로, 각 묶음은 `lib/l10n/fragments/<묶음>.{ko,en}.json`에 키를 적는다):
   - A 상태·API·모델: `api/ auth/ state*.dart models.dart diary.dart social.dart docent_conversation.dart member_profile.dart exhibition*.dart mypage.dart` (영어에서 작품 제목·작가·사조 이름은 영어 필드, `description_lang`/`summary_lang` 필드 추가 포함)
   - B 셸·탐색: `main.dart ui/shell.dart ui/design.dart pages/gallery_page.dart pages/artworks_page.dart pages/artists_page.dart pages/detail_page.dart ui/daily_artwork_hero.dart ui/exhibition_banner.dart ui/personal_recommendations.dart`
   - C 피드: `pages/feed_page.dart pages/community_page.dart ui/feed_calendar.dart ui/diary_feed.dart ui/collection_workspace.dart`
   - D 컬렉션·채팅·전시: `pages/collection_page.dart ui/docent_chat.dart pages/exhibition_page.dart pages/exhibition_artwork_page.dart ui/exhibition_reviews.dart`
3. 조각을 ARB로 합치고(키 중복 검사), 생성·분석·테스트·빌드. 원래 한국어 문구가 ARB에 모두 있는지 스크립트로 대조.
4. 화면 확인: 한국어 5개 화면을 변경 전 캡처와 비교, 영어 화면에서 남은 한글 확인.

## Review Focus
- 영어 화면에서 한국어 문자열 비교에 기대는 로직(국적·사조 이름·소장처)이 깨지는지.
- 조사 처리 문장이 영어에서 어색해지는지.
- 좁은 화면(500px)에서 긴 영어 문구가 넘치는지.
- 저장소 접근이 막힌 창(사생활 보호 모드)에서 전환이 실패해도 앱이 뜨는지.
- 한국어 화면이 변경 전과 같은지.
