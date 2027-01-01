# HANDOFF — Docentalk 솔로 포크 (2026-12-17 갱신)

## 지금 상태 (2026-12-14 밤 기준, 맨 위만 읽어도 된다)
- 목표: 12/14(월) 국립중앙박물관 이인상전 제안 발송(`proposals/yi-in-sang-2026/월요일-작업표.md`). 최우선 원칙은 출처의 정확성(`docs/DECISIONS.md`).
- 코드: 세 갈래(main / `feat/exhibition-review-access` / `feat/sentence-verification`)를 **`feat/integration`**(작업 폴더 `../Docentalk-integration`)에 합쳤다. 2026-12-16 새벽 확인: `main`에 병합돼 있고 `e844fba`까지 원격과 같다. 작업 폴더 6개 모두 미커밋 변경·stash 없음. 기록 `docs/troubleshooting-2026-12-14-integration.md`, 야간 작업 보고 `docs/morning-report-2026-12-16.md`.
- 검증(2026-12-16 `main`에서 재실행): pytest 573 · ruff · `flutter analyze` · `flutter test --platform chrome` 32 통과. Codex 리뷰 3건 반영. 로컬 Docker 리허설(잠금·검토 코드·12점·한/모바일 화면) 통과(12-14). 스테이징 스크립트 예행 통과(12-16).
- **막힌 것**: Anthropic API 크레딧 부족(2026-12-16 재확인, 여전히 400). Railway는 Free 플랜이라 새 프로젝트 생성 불가(`docs/troubleshooting-2026-12-14-deploy.md`). 합친 규칙(프롬프트 1.9.0·검사 1.5.0)의 실제 답변 평가, 검사기 시험 세트, 전시 도슨트 답변 확인이 모두 안 됐다. `VERIFIER_MODEL`은 기본 빈 값이라 문장 검사는 꺼져 있다(켤지는 승인 항목).
- 검수 대기 26건 숫자 대조 정리(2026-12-16, data 미수정, 크레딧은 이날 다시 확인해도 부족): `docs/troubleshooting-2026-12-16-pending-doc-numbers.md`.
- **운영 서버 응답 지연(2026-12-18)**: Railway 서버(미국 동부)와 TiDB(도쿄)가 멀어 DB를 쓰는 요청이 0.6~4초, 5분 넘게 쉬었다 오면 3~4초. 12-18 오후의 61.8초는 로컬 네트워크 문제였다. 2026-12-28 서버를 싱가포르로 옮겨 연결 상태 지연이 줄었다(전시 목록 2.7→0.7초). 쉬었다 올 때 2~3초는 남아 2026-12-31 DB 연결 유지 코드(`app/db/keepalive.py`)를 넣고 2027-01-01 운영 배포했다. 쉬고 온 첫 요청이 서버 기준 1.4초→0.2초. 작품 목록(3,351점, gzip 258KB)은 서버가 만드는 1.0~1.5초가 병목이라 2027-01-01 결과를 10분 기억하도록 고쳐 운영 배포했다(두 번째 요청부터 서버 823ms→20ms 안팎, 적재 뒤에는 재시작해야 바로 반영). `docs/troubleshooting-2026-12-18-railway-slow-response.md`.
- 승인·결정이 필요한 것은 한 장에 모았다: `docs/morning-approval-2026-12-14.md`.
- NVIDIA 4종×3스타일 비교(Claude 기준선 없음): `docs/nvidia-mode-placement-2026-12-14.md`. NVIDIA 중에서는 super만 후보, 배치는 승인 대기.
- **NVIDIA 병행안 C 적용(2026-12-17)**: 로컬·시험은 `LLM_PROVIDER=nvidia`(super)로 기능 확인, 운영은 claude 그대로. 채팅 스트리밍 경로도 NVIDIA로 동작하고(완성 답을 문장 단위로 송출, 15초마다 SSE 주석 keepalive), 호출마다 `NVIDIA_CALL_LOG`(JSONL)에 모델·소요 초·토큰이 쌓인다. 아래 "2026-12-17" 절 참고.
- **이인상전 시연화면(2026-12-17)**: 전시장 안에서 열리는 화면을 서버·위치 확인 없이 보여 주는 정적 빌드 `proposals/yi-in-sang-2026/demo/web`(깃 제외). 홍보용 작품 추가 후보 6점은 사용자 결정 대기. 아래 "2026-12-17 이인상전 시연화면" 절 참고.
- **나의 피드 시안 3안(2026-12-23, 미적용, 미커밋)**: `docs/design-mock-2026-12-17/me-a.html`(소장록: 한지 바탕의 인쇄 도록. 왼쪽에 이름·AI 한 줄·'가장 오래 본 그림' 같은 항목, 오른쪽에 한 점을 크게 걸고 도록식 캡션(번호·제목·원제·작가·재료·크기). 아래는 가장 많이 읽힌 평론 한 편을 본문 그대로, 난외에 달린 말. 평론 목록은 번호·도판·제목·발췌·날짜의 표 형식, 폴더는 도판 두 장 겹친 꾸러미), `me-b.html`(감상 일지: 어두운 문예지. 가장 최근 글이 첫 화면(날짜·그림 제목이 제목, 본문 세리프 34자 단, 옆에 그림 한 점). 이 달은 1~31 날짜 띠에 본 날마다 작은 도판이 서고, 지난 일지는 난외 날짜·본문·그림+달린 말의 세 단), `me-c.html`(두 시선: 그림 한 점이 화면을 채우고, 그 아래 같은 그림에 쓴 두 사람(나·다른 회원)의 글을 가는 선을 사이에 두고 나란히. 이어서 '겹치는 시선'(사람마다 같이 좋아한 그림을 한 줄로), 내 글 세 편, 폴더). 12-23 첫 3안(지우의 방·그림 달력·취향 별자리)은 "컨셉을 판단할 것도 없이 시안 자체가 별로, 더 섬세하고 고급스러운 아티스틱한 감성"이라는 평가로 폐기하고, 조명 원뿔·통계 명판·원형 노드 같은 장치를 다 빼고 도록·문예지의 조판(큰 도판 한 점, 세리프 본문, 가는 선, 한 번의 여는 모션)으로 다시 만든 것. 평론 본문은 시안용 창작 글(사실 주장 없이 관찰만). 세 파일 왼쪽 아래 스위처(base.css `.vsw`)로 서로·`me.html`(현재안)을 오간다. 데스크톱 1440·모바일 390 렌더링 확인, 깨진 이미지 0, 검출기는 전폭 섹션 여백 오탐만.  **12-23 추가 D안 `me-d.html`(아카이브)**: 사용자가 "가장 반응이 좋은 나의 감상평(A의 설송도 글 구역)과 B의 12월 날짜 띠는 그대로 살리고 나머지는 지우라", "AI 한 줄은 반드시, 관심 작품을 내 시각·주제대로 묶는 아카이브 폴더가 이 사이트의 핵심"이라고 해서 만든 통합안. 순서: 이름+AI 한 줄+내 숫자(프로필 고치기·공개 범위) → 아카이브(폴더 하나가 한 줄: 왼쪽에 폴더 이름과 내 시각 한 문장·점수·공개 여부·본 사람, 오른쪽 선반에 그림을 높이 비율대로. 나만 보기 폴더는 '공개하기', 마지막 줄은 'AI 제안' 묶음을 폴더로 만들지 묻는 것) → 가장 반응이 좋은 글(그대로) → 12월 날짜 띠(그대로). 폴더를 `<a>`로 싸고 안에 '고치기' 링크를 두면 중첩 링크 때문에 격자가 깨져 `article`+제목·선반 링크로 바꿈. 스위처에 D 추가. 12-23 2차 지시(프로필 사진, 감상 이력을 프로필 바로 아래로, 아카이브를 한눈에, 폴더 안 원형 회전 모션, 폴더 안에 코멘트·해석·분석·감상, 인스타처럼 꾸미는 편집)로 D안을 고침: 머리에 둥근 프로필 사진(올리면 '사진 바꾸기'), 그 아래 12월 날짜 띠, 아카이브는 폴더마다 자기 벽 색 위에 그림 세 점을 건 표지 격자(한 줄 네 개, 모바일 두 개). 폴더 안은 새 파일 `folder.html`: 폴더 벽 색이 배경, 제목·서문·점수·본 사람, 작품 7점이 원 위를 천천히 돌며 늘 정면을 보고(JS rAF, 끌어서 돌리기, 누르면 앞으로, 올리면 멈춤, 감속 모션 설정이면 정지), 앞에 온 작품의 제목과 '지우의 메모'가 옆에 선다. 아래 '작품별 메모'(그림마다 해석·분석·감상), '이 폴더에 달린 말'(다른 회원 댓글·한마디 입력·담아 간 사람). '꾸미기'를 켜면 제목·서문·메모가 contenteditable로 바로 고쳐지고 오른쪽 판에서 벽 색 6개·배치(원형/벽)·제목 글꼴(세리프/고딕)·공개 범위를 고르며, 그림을 두 번 누르면 표지, ×로 빼기, 메모 목록에서 ↑↓ 순서. 모두 시안용 동작(저장 안 됨). 사용자 선택 대기. **12-23 E안 `me-e.html`+`folder-e.html`(흰 벽)**: D까지 "그냥 너무 별로, 디자이너 스킬로 아예 새로"라는 평가를 받아 한지 베이지·도록 조판을 버리고 다시 만든 것. 흰 벽(#F6F4EF)에 Chiron 300 가는 세리프 한 벌, 작은 글은 13px 하나, 장식·배지·중점 나열 없음. 머리: 왼쪽에 프로필 사진(올리면 "사진 바꾸기")·이름·AI 한 줄(가장 큰 글자)·"감상 42편과 폴더 4개를 읽고 AI가 쓴 한 줄 · 다시 쓰기"·숫자·프로필 고치기, 오른쪽에 "걸어 둔 그림"(내가 고른 대표작 한 점, 초점 맞는 여는 모션). 바로 아래 12월 날짜 띠(본 날은 그날의 그림, 오늘은 점, 전시 날은 빨간 테). 아카이브는 2열 큰 표지(그림 세 점 모자이크), 제목·내 시각 한 문장·점수·공개 여부. 가장 반응이 좋은 글(설송도, 본문 그대로)과 달린 말. `folder-e.html`: 흰 벽 위 원형 회전(뒤 그림은 작고 높고 옅게)·앞 그림의 메모·작품별 메모·달린 말·꾸미기 판(벽 색 6종은 글자색까지 같이 바뀜, 원형/벽 배치, 글꼴, 공개). 꾸미기를 켜면 본문이 왼쪽으로 비켜 판에 가리지 않음. 주의: base.css의 `[data-tone="light"]`가 한지색을 칠하므로 흰 벽 페이지는 `main[data-tone="light"]`에서 배경을 다시 지정해야 함. 1440·390 확인, 깨진 이미지 0, 검출기 대비 지적은 회색 글자를 어둡게 해 해소. 스위처(D/E/E 폴더)로 오간다. 12-23 3차 피드백("전체는 E가 그나마 제일 낫다. 머리 오른쪽 한 점은 폴더의 원형 회전으로, 걸 작품은 사용자 지정·미지정이면 좋아요에서 임의. 아카이브 박스가 화면을 너무 차지하니 겹친 서류폴더/아코디언으로 한 줄에")로 `me-e.html`을 고침: 머리 오른쪽은 "걸어 둔 그림 5점"이 원 위를 돌고 앞 그림의 제목이 밑줄 아래 서며 "걸 그림 고르기"와 "고르지 않으면 좋아요한 그림 18점에서 골라 겁니다" 문구. 아카이브는 세로 제목 탭 아코디언("뭐야 이게")과 회갈색 서류폴더("이거 아냐")를 차례로 폐기하고, 사용자가 아카이브 구역은 D>C>E 순으로 낫다고 한 것을 따라 D안의 벽을 한 줄에 겹쳐 세운 아코디언으로 만듦: 폴더마다 자기 벽 색(#2E3436·#3B3129·#4A4036·#2F3A3C) 위에 그림 세 점이 높이 비율대로 걸리고, 벽 아래쪽에 크림색 제목과 "7점 · 공개 · 본 사람". 네 벽이 16px씩 겹쳐 높이 400px 한 줄이고, 올리면 그 벽이 2.3배로 넓어지며 내 시각 한 문장이 나옴. AI 제안 벽은 안쪽 점선 테두리. 모바일은 가로로 넘기는 한 줄(76% 폭, 스냅). 이어서 "폴더 안 페이지도 같은 벽 느낌으로"라는 지시로 `folder-e.html`의 기본 벽을 흰 벽에서 아카이브의 그 폴더 벽 색(#2E3436, 크림 글자, 위쪽 옅은 빛, 그림 그림자 진하게)으로 바꿈. 꾸미기 색판 기본 선택도 이 벽이고 흰 벽·회색·먹·적갈은 그대로 고를 수 있음(밝은 벽을 고르면 글자색·로고가 같이 바뀜). 12-24~31 "폴더마다 자기 벽 색으로", "서문이랑 작품도 자기 것으로": 아카이브의 네 벽이 `folder-e.html?f=empty|water|work|tree`로 들어가고, 폴더 페이지의 JS 상단 `FOLDERS` 표(제목·벽 색·서문·메타·작품 목록(이미지·폭·작가·메모)·달린 말·담아 간 사람)에서 그 폴더를 골라 머리·원형 회전·작품별 메모·달린 말을 전부 채움(정적 그림 마크업은 없앰). 나만 보기 폴더(일하는 사람)는 달린 말 자리에 "나만 보는 폴더입니다. 공개하면…", AI 제안(나무)은 "폴더로 만들면…" 빈 상태. 네 폴더 1440에서 확인, 깨진 이미지 0. 2027-01-01 "벽이 펼쳐지면서 들어가는 모션": 아카이브 벽을 누르면 그 벽의 복제(`.w.open`, position fixed)가 제자리에서 화면 전체로 0.55초에 펼쳐지고 그림·글은 0.2초 뒤 사라진 뒤 폴더로 이동, 폴더 쪽은 같은 벽 색 위에 `.wrap`만 0.7초 떠오름(`arrive`). ⌘/Ctrl/Shift 클릭과 감속 모션 설정은 바로 이동. "뒤로 갈 때 벽 접히는 모션도": 폴더의 "지우의 아카이브" 크럼을 누르면 내용이 0.25초 가라앉은 뒤 이동하고, 폴더 페이지는 pagehide에 `sessionStorage.fold={f,at}`를 남긴다. 메인은 로드 시와 bfcache 복원(pageshow persisted) 시 3초 안의 표시가 있으면 아카이브를 화면 가운데로 즉시 스크롤하고(`history.scrollRestoration=manual`, 아니면 Chrome이 예전 위치로 되돌려 엉뚱한 자리로 접힘) 화면 전체 벽 복제를 그 벽의 자리로 0.55초에 접는다. 주의: bfcache 복원 직후 pageshow 시점엔 폴더가 남긴 sessionStorage 값이 아직 안 보여(Chrome 실측 0~50ms 뒤) 80ms 늦춰 실행. 브라우저 뒤로 가기와 크럼 두 경로 모두 1440에서 프레임 확인. 사용자 평: **"메인은 이게 제일 좋아"(me-e.html, 2027-01-01)**. "다녀온 전시 칸 다른 시안 짜봐, 지금 거 너무 공간 차지가 크고 별로"(현재안 me.html의 다녀온 전시 상자 504px): `me-e.html`의 12월 띠 안에 세 시안을 넣고 왼쪽 아래 스위처 "전시 A/B/C"(또는 `?ex=a|b|c`)로 바꿔 봄. A 한 줄 기록(띠 아래 한 줄에 전시 둘: 26px 도판·전시명·관·날짜·본 점수·관람평, 칸 높이 139px), B 입장권(절취선 있는 작은 표 두 장, 189px), C 날짜 띠에 붙임(전시 간 날 3·14일 아래 빨간 눈금과 "이인상전 · 9점" 라벨, 116px, 추가 높이 거의 없음). 전시 날은 3일(단원 풍속도첩 특별 공개, 시안용 가상 전시명)·14일(이인상전) 둘. 1440·390 확인. → "다른 시안"이라는 답으로 A/B/C를 빼고 구조가 다른 D/E/F로 교체(스위처 "전시 D/E/F", `?ex=d|e|f`, 기본 D): D 숫자 줄에 넣기(머리의 42 감상·4 폴더… 줄에 "2 다녀온 전시"를 더하고 12월 칸의 링크는 뺌. 숫자를 누르면 그 아래 작은 목록(도판·전시명·관·날짜·점수·관람평 여부)이 뜸. 칸 자체가 없어 높이 0. 여는 모션 때문에 `.nums`가 쌓임 맥락이 되어 목록이 오른쪽 그림 설명 아래로 깔리기에 `.nums`에 z-index). E 12월 칸 오른쪽(원래 "달력 전체 · 다녀온 전시 2" 자리)에 "14일 이인상전 · 국립중앙박물관 · 9점 · 관람평 씀" 두 줄을 오른정렬, 칸 높이 103px로 지금과 같음. F 전시에서 본 작품이 자동으로 아카이브의 벽이 됨(회색 벽 `.w.ex` 둘: "이인상전에서 본 9점", "단원 풍속도첩에서 본 4점", 폭 .78배. 대신 폴더 네 벽이 좁아져 제목이 "물에 비친 …"처럼 잘림). 1440·390 확인. → 다시 "다른 시안"이라 D/E/F도 빼고 G/H/I로 교체(스위처 "전시 G/H/I", `?ex=g|h|i`, 기본 G): G 낙관(12월 칸 오른쪽에 붉은 도장 둘 `.stamp`, 44px, 세로 두 줄 "이인상전"·"단원화첩"(옅은 색=관람평 없음), 올리면 전시명·관·날짜·점수 카드. base.css에 `.seal`이 이미 있어(절대 위치·투명) 이름 충돌로 안 보였던 것을 `.stamp`로 바꿔 해결), H 전시 기간 띠(날짜 띠 아래 31칸 격자에 전시 기간을 옅은 띠로, 간 날에 빨간 눈금, "이인상전 · 28일까지 · 14일에 봄 · 관람평 씀", 끝난 전시는 회색, 칸 높이 145px), I 감상글에 붙이기(가장 반응이 좋은 글 제목 위에 빨간 점과 "아는 사람만 아는 문인화가, 이인상 · 국립중앙박물관 서화1실 · 12월 14일 관람 · 9점 봄", 글 아래에 "다녀온 전시 2 중 단원 풍속도첩은 아직 관람평이 없음 · 쓰기". 12월 칸은 그대로, 추가 높이 거의 없음). 1440·390 확인. → "아직 별로야" 뒤 어느 부분·무엇을 원하는지 물으려다 사용자가 끊고 "정해진 바 없이 시안을 짜봐 내가 검토해볼게"라 함(질문 말고 계속 제안할 것). G/H/I를 빼고 규모가 다른 J/K/L로 교체(스위처 "전시 J/K/L", `?ex=j|k|l`, 기본 J): J 방(아카이브와 글 사이에 "다녀온 전시" 구역. 전시마다 한 줄: 왼쪽 포스터(대표작 위에 전시명), 가운데 옅은 회색 벽에 그날 본 작품이 눈높이로 걸림(감상을 쓴 그림만 실제 도판, 나머지는 빈 액자 자리 "본 9점 · 감상을 쓴 그림만 보입니다"), 오른쪽 관람평 발췌 또는 "아직 관람평이 없습니다 … 관람평 쓰기". 높이 약 300px×2), K 그날(가장 반응이 좋은 글 구역을 그날의 기록으로 바꿈: 큰 "12월 14일"과 관·전시명·점수가 글 제목 위에 서고, 글 아래 "그날 본 9점" 줄(설송도만 도판, 나머지 빈 자리)과 "12월 3일 단원 풍속도첩 · 4점 봄 · 관람평 쓰기" 한 줄. 별도 구역 없음), L 날짜 띠 안 카드(12월 띠에서 전시 간 날이 5칸짜리 먹색 카드로 넓어져 대표작·전시명·"9점 · 관람평 씀"을 담음. 띠 높이 46px). base.css의 `.strip a span` 절대 위치 규칙이 카드 안 글자에도 걸려 static으로 되돌림. 1440·390 확인. **2027-01-01 사용자 결정: "L안으로 하고 배포해."** `me-e.html`을 L로 고정(J·K 코드와 "전시 J/K/L" 스위처 제거, 12월 칸의 "다녀온 전시 2" 링크는 카드가 대신하므로 뺌). 시안 파일 전부(base.css/base.js, index·list·feed·me·me-a~e·folder·folder-e, img 로고 2장)를 이때 처음 커밋. 배포: 운영 `main`에는 승인 대기 중인 DB 연결 유지 수정(60645ef)이 미푸시로 있어 `main`을 그대로 밀면 그것까지 Railway에 나간다. 그래서 운영에 올라간 시점(`origin/main` 82e5c82)에서 가지 `mock-preview`를 따고 `frontend/web/mock/`에 시안을 복사해 푸시 → Vercel 미리보기 배포를 시도했으나 두 번 모두 1분 안에 실패(0844c59, 9a1d816 — 두 번째는 미리보기 환경에 Firebase 변수가 없어 `write-build-defines.mjs`가 멈추는 경우를 막는 예외를 넣은 것). 실패 로그는 Vercel 로그인(2단계 인증)이 필요해 못 읽음. 임시로 시안 전체를 Claude 아티팩트로 올림: https://claude.ai/artifact/V5PYhAsvUaj71tyfviSs9t (첫 화면=me-e, 홈 시안은 home.html. 기본은 소유자만 보며 공유는 그 페이지의 Share에서). 이어 사용자가 "60645ef도 같이 배포해도 돼, main 푸시해"라 해서 `mock-preview`를 `main`에 합쳐 푸시(b77b3d8). 60645ef는 다른 세션이 같은 날 19:48에 이미 `railway up`으로 운영 배포한 뒤였고(위 troubleshooting 기록), 이번 푸시로는 Vercel만 다시 빌드됨 → success(20:05). **운영 시안 주소: https://docentalk-frontend.vercel.app/mock/me-e.html** (폴더 `/mock/folder-e.html`, 홈 시안 `/mock/index.html`, 다른 안 `/mock/me-a~d.html`). 미리보기(브랜치) 빌드가 왜 실패했는지는 로그를 못 봐 미확인이며 운영 빌드는 같은 내용으로 성공했다. 운영 주소(docentalk-frontend.vercel.app)와 Flutter 앱은 바뀌지 않음. 다음: 시안을 운영 주소 아래 `/mock/`으로 내려면 `mock-preview`를 `main`에 합치고 푸시(이때 60645ef도 같이 나가므로 DB 수정 배포 승인과 함께).
- **홈 화면 디자인 시안(2026-12-17, 미적용)**: `docs/design-mock-2026-12-17/index.html`(정적 HTML, 로컬에서 `python3 -m http.server`로 열어 본다). 첫 막(정사각 로고) → 고정 무대의 오늘의 한 점+도슨트 투어 → 이 그림 앞에 남긴 말들(오늘의 한 점 바로 아래, 관람객 한 줄 세 개) → 지금 열리는 전시(따뜻한 종이색 포스터, 사용자가 "반드시"라고 한 홍보란) → 둘러볼 수 있는 작품(실제 크기 비율의 전시 벽). 취향 추천은 회원 전용이라 12-18 지시로 메인에서 빼고 `list.html` 맨 위에 둠. 같은 폴더에 `list.html`(작품 리스트: 로비(제목·검색) 아래가 하나의 긴 복도. 화면을 고정해 두고 아래로 스크롤하면 벽을 따라 옆으로 걷는다(1px 스크롤 = 1.4px 걷기). 사조마다 벽 색이 다른 방 여섯 개가 문(어두운 틈)으로 이어지고, 그림은 눈높이에 크게(화면 높이의 26~64%) 걸려 천장 조명 원뿔을 받으며 가까이 오면 밝아지고 멀어지면 어두워진다. 김홍도 화첩 네 점은 2×2로 모아 걸고 《추성부도》는 두루마리로 길게. 위에는 방 안내 칩(누르면 그 방 앞까지), 아래에는 벽 길이대로 나눈 안내도와 현재 위치. 한지 벽에서는 헤더가 반전된다. 모바일은 고정 대신 가로 스와이프(스냅). 복도 뒤에 회원 추천 세 점(조명 순차 점등)과 작가 줄. 12-18 "모션과 갤러리의 아티스틱한 감각" 지적과 12-19 "여전히 구려" 지적으로 세로 기둥 그리드 → 방별 세로 나열 → 가로 복도로 두 번 다시 만든 것), `feed.html`(감상 피드: 어두운 벽에 그림이 한 점씩 켜지고 그 옆에 감상 한 줄이 큰 세리프로 붙는 벽. 넓은 글은 그림+글 가로, 좁은 글은 세로. 끝에 오늘 많이 본 그림), `me.html`(나의 피드: 명패·AI 한 줄 소개·감상 캘린더·공개 감상·아카이브 폴더·관심 작가·다녀온 전시)와 공통 `base.css`/`base.js`를 두었다(index.html은 아직 자기 CSS를 안에 품고 있음). 시안 커밋은 사용자가 디자인을 확정할 때까지 하지 않는다(12-18 지시). 서양 작품은 제목 아래에 카탈로그의 `title_en` 원제를 작게 한 줄 넣는다(무대·추천·전시 벽). 12-18 지시 "스크롤 모션으로 특색을 주고 예술 커뮤니티 성격이 보이게"를 반영한 것이 `cd6ffde`, 병풍 모션을 "별로"라는 평가에 따라 조명 모션으로 바꾼 것이 그 다음 커밋. 데스크톱·모바일 렌더링 확인. 12-18 추가: 서양화 변형은 같은 파일에 `?west`를 붙여 연다(렘브란트 《개울에서 목욕하는 여인》, 가로 제목, 정거장 글은 승인된 해설 `data/raw/rembrandt/a-woman-bathing-in-a-stream.md` 기준, 방명록 문구도 함께 바뀌고 전시 벽에서는 같은 그림을 뺀다). 전시 홍보란은 이인상전(제목·장소·기간은 `proposals/yi-in-sang-2026/data/mappings/exhibitions.json`, 이미지는 박물관 공개 원본 설송도에서 그림 부분만 잘라 `img/seolsongdo.jpg`로 둠, 관람료는 미확인이라 적지 않음). impeccable 검출기 6건은 변경 전후 같다(어두운 구간 글자색을 밝은 배경과 대조한 오탐 3, 전폭 섹션 여백 2, 줄무늬 배경 1). 사용자 검토 대기.
- **작품 이미지 안 뜸 수정(2026-12-26)**: 원인은 세 가지다.
  - 시카고 미술관 IIIF가 외부 사이트 요청에 Cloudflare 확인 화면(403)을 돌려준다.
  - 새 국립중앙박물관 54점이 원본 주소 그대로였다.
  - 위키미디어 썸네일 스크립트의 User-Agent가 막혔다.
  - 조치: AIC 291점은 같은 작품의 Commons PD/CC0 파일로 바꿨다. 568점은 다른 소장처 작품 501점으로 교체하거나 뺐다. 국립중앙박물관은 1280px 사본으로, 위키미디어 원본은 썸네일로 바꿨다.
  - 결과: 작가 136 · 작품 3,351. **운영 반영 완료(2026-12-26)**: 운영 DB 적재·고아 행 삭제(회원 데이터 참조 0), Railway 재시작(Chroma 940/3,351 = TiDB), Vercel 배포(ff3290e). 배포본 이미지 509개 브라우저 로드 실패 0. 남은 일: 새로 넣은 작품 501점의 한국어 제목 검수, 워터루 다리(모네)는 이미지 없음. 자세한 내용은 `docs/troubleshooting-2026-12-25-image-loading.md`, 결정은 DECISIONS 2026-12-26.
- **거장 37명 추가(2026-12-23, 운영 반영)**: 사용자 요청("한국 대중에게 익숙한 거장", 30점 미만·100명 초과 허용)으로 레오나르도·미켈란젤로·라파엘로·보티첼리·티치아노·브뤼헐·보스·반 에이크·엘 그레코·벨라스케스·페르메이르·할스·젠틸레스키·베르니니·카노바·컨스터블·프리드리히·카유보트·앙리 루소·무하·마티스·칸딘스키·클레·몬드리안·부그로·보나르·콜비츠·밀레이·카미유 클로델·조토, 신윤복·김정희·심사정·강세황·장승업·김득신·윤두서 추가(작품 1~30점, 합계 420점). 소장처에 라익스뮤지엄(Public Domain Mark/CC0) 추가. 워터하우스·안견·나혜석·이인성·신사임당은 조건에 맞는 공개 작품이 없어 제외. 같은 작업에서 시카고 미술관 귀속 오류(모작·다른 작가) 20점을 찾아, 운영 DB에 이미 들어간 14점을 지우고 13점을 교체했다(만테냐 29점). 운영 DB `docentalk`: 작가 137 · 작품 3,418 · 사조 37(고딕 미술 추가) · 문서 510(검토 필요 153) · 청크 940 · 작품 벡터 3,418, 로컬 Chroma 일치. 미리보기 카탈로그 재생성(작품 3,415). pytest 582 통과. 기록 `docs/troubleshooting-2026-12-23-open-access-collection.md` 6·7절.
  - 다음: (1) 신규 작가 소개 127건(90+37) 검수 후 `scripts.preprocess review --approve` → build_chunks → sync_chroma (2) 작품 해설 문서 없는 2,739점 (3) 라익스뮤지엄 네덜란드어 제목·조선 화가 작품 제목(계도·해도 등) 번역 검수 (4) 시카고 미술관 IIIF 이미지 브라우저 확인 (5) 카라바조 30번째 작품 결정
- **작가 100명 확장(2026-12-23)**: 공개 소장처(NGA·시카고·클리블랜드·Met CC0, 국립중앙박물관 공공누리 제1유형) 퍼블릭 도메인 작품으로 신규 90명 + 기존 7명 보충. 산출물 작가 100 · 작품 2,999(카라바조만 29점) · 사조 36 · 문서 473(검수 대기 116). 검증용 DB `docentalk_staging_100`에 카탈로그·문서·청크 940·작품 벡터 2,999 적재, API로 작가 100명·작가별 30점 확인(Chroma 사본은 세션 임시 폴더). **2026-12-23 사용자 승인으로 운영 DB `docentalk`에도 적재**: 사조 추가 30·작가 추가 90·작품 추가 2,721(기존 278 변화 없음), 문서 추가 90(검토 필요 116), 청크 940 그대로(새 문서가 모두 검수 대기), 작품 벡터 2,999, 로컬 Chroma 940/2,999 = TiDB. API로 작가 100명·카라바조 외 전원 30점·상세의 소장처·CC0 확인. 미리보기 카탈로그 `frontend/assets/catalog.json` 재생성(작가 100·작품 2,996, 이미지 없는 세잔 3점은 이전처럼 제외, 3.6MB·gzip 0.9MB). 수집기 `backend/scripts/collect_open_access.py`(fetch→select→build), 감사 기록 `data/raw/_open-access/`. pytest 579 통과. 기록 `docs/troubleshooting-2026-12-23-open-access-collection.md`.
  - 다음: (1) 카라바조 30번째 작품 결정 (2) Railway 백엔드 재시작 완료(2026-12-23, 로그에 Chroma 940/2,999 확인). 미리보기 카탈로그는 프런트 배포 때 반영 (3) 신규 작가 소개 90건 검수 후 `scripts.preprocess review --approve` (4) 작품 해설 문서가 없는 2,382점은 카드 설명이 비어 있음 (5) 시카고 미술관 IIIF 이미지는 이 환경에서 응답 확인 불가(사람 확인 화면), 브라우저 확인 필요.
- 맨 아래 "미완료·위험"과 "다음 작업 A~F"는 2026-11-11 기준 이력이다(오래됨). 현재 기준은 이 절과 위 승인 문서다.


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
진행 상황(2026-11-12):
- Console 조직 생성 완료. 크레딧 구매는 건너뜀 → 무료 평가 플랜, 카드 없음, 자동 충전 없음.
- claude.ai Settings > Billing에 "API credits → Link organization"이 아직 없다. Max 플랜은 활성화 7일 후부터 연결할 수 있다(Max 결제일 2026-11-10 → 11/17경부터). 그때 위 조직을 연결한다.
- 지출 상한: Console은 선불 크레딧제이고 Max 크레딧은 Claude 플랜에 절대 청구되지 않는다. 그래서 **크레딧을 사지 않고 자동 충전을 켜지 않으면** Max 월 $100이 곧 상한이다(소진 시 다음 지급까지 요청 중단). Default 워크스페이스·결제 페이지에는 지출 한도 입력란이 없었다. 연결 후 Billing에 생기면 추가로 설정한다.
- Claude API 키: claude.ai Settings > Billing > API credits에서 Console 조직 연결(Max 월 $100 크레딧, 카드 불필요, 연결 후 변경 불가) → platform.claude.com에서 API 키 발급 → workspace 지출 한도 설정.
- OpenAI: 임베딩용 소액 충전과 월 사용 한도 설정 → `OPENAI_API_KEY`.
- TiDB Cloud 새 클러스터, Firebase 프로젝트(웹앱 + 서비스 계정 JSON), Railway 서비스, Vercel 프로젝트(Root Directory `frontend`).
- 도메인이 정해지면 자리표시자 4종을 실제 값으로 교체하고 Railway `CORS_ORIGINS`, `MCP_ALLOWED_HOSTS`, Firebase 승인 도메인에 등록한다.

### D. 새 GitHub 레포 연결 (사용자 확인 후)
`gh`가 있고 로그인돼 있으면: `gh repo create <이름> --private --source . --remote origin --push`
없으면: `git remote add origin https://github.com/<본인ID>/<새레포>.git && git push -u origin main`
히스토리는 이미 새로 시작한 상태이므로 그대로 push한다.

### E. 환경 구성 (비밀값은 사용자가 입력) — 진행 중 (2026-11-14)
1. ✅ 루트 `.env` 작성(로컬 개발용, `AUTH_MODE=dev`, Chroma는 로컬 `CHROMA_PATH=data/chroma`). TiDB 값 입력 완료, `OPENAI_API_KEY`·`ANTHROPIC_API_KEY`는 비어 있음.
   - TiDB 클러스터: 새로 만든 `docentalk` (Starter, AWS Tokyo, 월 지출 한도 $0, 카드 없음). 같은 조직의 `emotiondiarydb`는 다른 프로젝트라 쓰지 않는다.
   - **로컬 TLS 주의**: uv의 Python이 macOS 시스템 인증서를 못 찾아 `CERTIFICATE_VERIFY_FAILED`가 난다. 검증을 끄지 말고 DB 명령 앞에 `export SSL_CERT_FILE=$(uv run python -m certifi)`를 붙인다.
2. ✅ `CREATE DATABASE docentalk` → `alembic upgrade head` 완료(`20261014_0011`).
3. ✅ `load_catalog`(사조 3·작가 3·작품 87), `load_documents`(문서 99, 검토 필요 0) 적재 완료.
4. ⏸ `build_chunks`(문서 99 → 청크 222개, OpenAI 임베딩 약 $0.002) → `build_artwork_embeddings` → `sync_chroma --reset`: `OPENAI_API_KEY` 입력 후 실행.
5. 로컬 실행으로 도슨트 답변 흐름 확인(`ANTHROPIC_API_KEY` 필요).

### F. 문서 정리
`README.md`는 팀 소개문이고 스크린샷 URL이 팀 레포 커밋에 고정돼 있어 새 레포용으로 다시 쓴다(이미지는 레포 안으로 옮기거나 제거).

## 미완료·위험
- `tests/test_classifier.py` 15개 실패(기존 문제): 분류기가 다른 작가 질문에 `('refuse', 'unselected_artist')`를 돌려주는데 테스트는 `('other_artist', None)`을 기대한다. 분류기 코드와 테스트 중 어느 쪽이 최신 의도인지 확인 후 한쪽을 맞춰야 한다. 원본 폴더(`/Users/ju/Documents/chat with Docent`)에서 같은 테스트가 통과하는지 비교하면 빠르다.
- Claude 전환 후 실제 응답 미검증: 타임아웃 25초 유지(Haiku 5.5는 기본으로 thinking이 켜져 있어 지연이 늘 수 있음). 첫 실호출에서 P95를 보고 필요하면 범위 판단만 `effort` low 적용을 검토.
- 루트 `README.md`·`docs/architecture.md`에는 아직 `gpt-4.1-mini` 표기가 남아 있다(F에서 정리).
- Flutter 테스트·웹 빌드 미실행(이 컴퓨터에 flutter 없음). `ARTLOG_DEMO` 기본값이 `true`라 프로덕션 빌드는 `ARTLOG_DEMO=false`와 `https://` `API_BASE_URL`이 필요하다.
- Claude 크레딧 소진 시 다음 결제 주기까지 도슨트 답변이 중단된다 → 호출 횟수 제한과 지출 한도 설정을 권장한다.
- 이 클론이 `/Users/ju/Documents/chat with Docent`(기존 로컬 원본)와 같은 버전이라고 가정하지 않는다. 필요하면 두 폴더의 `git log`를 비교한다.

## 2026-11-12 작가 데이터 재수집 (Claude 채팅 세션)
사용자 지시: 위키백과 기반 데이터는 쓰지 않는다. 클림트·실레 형식을 기준으로 나머지 작가 8명을 소장처 공식 해설에서 다시 수집·작성해 DB를 교체한다(운영 포함).

### 변경
- 새 폴더 `data/raw/vincent-van-gogh/`: 작품 해설 30건 + `bio.md`·`technique.md`·`landscape.md`·`context.md` + `sources.json`(34항목). 근거는 반 고흐 미술관 작품 페이지(`https://www.vangoghmuseum.nl/en/collection/s....V1962`)와 생애 페이지. 본문은 직접 쓴 한국어, 전부 `needs_review: true`.
- `data/mappings/catalog.json`: 사조 `post-impressionism`(후기 인상주의), 작가 `vincent-van-gogh`의 `summary`·`portrait_url` 추가.
- `data/mappings/document_supplements.json`: 반 고흐 감상 포인트 30건 추가.
- 이미지: 위키미디어 공용 API로 파일 존재와 Public domain 표기를 확인한 30건.

### 검증
- 저장소 사본에서 `scripts.preprocess` 실행(Python 3.12): 오류 없음. 사조 3 · 작가 3 · 작품 87 · 문서 99 (검토 필요 34). 클림트 29점·33건, 실레 28점·32건은 그대로.
- 저장소의 `data/processed/`는 **갱신하지 않았다**(검수 전). 연결 폴더에서 삭제가 막혀 저장소 안 실행은 `_SUCCESS.json` unlink에서 멈췄고, 빈 `data/processed/.staging/`이 남았다(지워도 됨).

### 미완료
- 나머지 7명(렘브란트, 카라바조, 모네, 세잔, 고갱, 김홍도, 정선) 미수집. 반 고흐 결과를 사용자가 확인한 뒤 같은 방식으로 진행.
- 《까마귀가 나는 밀밭》은 미술관 페이지에 현재 보존 처리 안내만 있어 제외했다.
- `usage_terms_url`은 임시로 컬렉션 주소를 넣었다. 반 고흐 미술관의 이용 조건 페이지를 확인해 교체해야 한다.
- 해설 분량은 건당 550~740자(클림트·실레는 약 1,000자).
- 운영 DB 교체 불가: 이 포크에는 `.env`·TiDB 클러스터·API 키가 없다(위 C·E 단계 선행). 예전 팀 DB와 `/Users/ju/Documents/chat with Docent`는 이 세션에서 접근하지 못했다.

### 진행 (Claude Code, 2026-11-12)
- 사용자 지시로 검수 승인 실행: `review --approve "vincent-van-gogh/*" --reviewer ju` → `reviews.json`에 34건 기록.
- `preprocess` 성공, `data/processed/` 갱신: 사조 3 · 작가 3 · 작품 87 · 문서 99 (검토 필요 0). `.staging/` 잔여물 없음.
- `build_image_thumbnails` **실패**: Commons API가 httpx 요청에 403("robot policy", https://w.wiki/4wJS). 같은 UA로 curl은 200 — UA 정책(연락처 포함 요구) 문제로 판단. 우회는 하지 않았다. 그래서 반 고흐 30점은 썸네일 없이 `Special:FilePath` 원본 주소(로딩 느림·429 위험), 클림트·실레는 기존 썸네일 매핑 그대로.
- 사용자 의견: "위키에서 데이터를 끌고 온 것 자체가 잘못" → 이미지 출처도 위키미디어에서 소장처로 바꿀지 결정 필요(아래 1).

### 이미지 출처를 소장처로 교체 (사용자 선택: 소장처 공식 이미지)
- 반 고흐 30점 + 작가 초상: 반 고흐 미술관 IIIF `https://iiif.micr.io/{id}/full/1280,/0/default.jpg`(CORS `*`, 1280px라 썸네일·로컬 사본 불필요). raw `sources.json`의 `image_url`, `artwork.image_source_url`(=작품 페이지), `image_license`(`비상업적 이용 · 출처: <작품별 의무 표기>`), `usage_terms_url`(이미지 이용 조건 페이지) 갱신. `catalog.json` 반 고흐 `portrait_url`도 IIIF로. 30개 주소 모두 200 image/jpeg 확인, `preprocess` 정상.
- 반 고흐 미술관 조건: 웹 이미지는 **비상업적 용도**에 한해 무료, 작품별 크레디트 표기 필수(상세 화면 '이미지 이용'에 표시됨). 유료화·광고 등 상업화하면 별도 라이선스 필요.
- 레오폴트 미술관(클림트 6 + 실레 26점): 이미지 주소는 찾았지만 **적용하지 않음**. 이용 조건(`/en/legal-notice/`)이 "70년 지난 작품 이미지는 개인 목적 다운로드만 허용, 복제·게시는 개별 허가"라서 공개 사이트에 쓸 수 없다.
- 벨베데레(클림트 23 + 실레 2점): `sammlung.belvedere.at`이 사람 확인(봇 차단) 페이지를 띄워 자동 수집 불가. 우회하지 않았다.
- 그래서 클림트·실레 57점과 두 작가 초상은 아직 위키미디어 썸네일이다.
- `pytest`: 149 통과, 12 실패(전부 기존 `test_classifier.py`).

### 다음 작업
1. 클림트·실레 이미지: **사용자 결정(2026-11-12) — 당분간 위키미디어 유지, 저작권은 사용자가 추후 해결.** 그때 선택지: (a) 레오폴트에 게시 허가 요청, (b) 벨베데레 작품은 사용자가 브라우저에서 사람 확인 후 이용 조건·이미지 주소를 확인(벨베데레 디지털 컬렉션은 보통 퍼블릭 도메인 작품을 자유 이용으로 제공 — 확인 필요). 위키미디어 썸네일을 다시 만들려면 `scripts/check_images.py`의 `USER_AGENT`에 연락처를 넣어야 한다.
2. (완료) 검수 승인·`preprocess`.
3. DB가 준비되면 `load_catalog` → `load_documents` → `build_chunks` → `build_artwork_embeddings` → `sync_chroma --reset`
4. ✅ 나머지 7명 — 아래 "2026-11-16 작가 10명 출처 정리" 참고.

## 2026-11-16 임베딩 Voyage 전환
사용자 결정: OpenAI 추가 비용을 피하려고 임베딩도 OpenAI에서 뺀다. Claude에는 임베딩 API가 없어 Voyage AI(`voyage-4`, 1024차원)를 쓴다.

### 변경
- `backend/app/clients/embedding_client.py`: `langchain_openai` 대신 Voyage REST API(`https://api.voyageai.com/v1/embeddings`)를 httpx로 직접 호출. 문서는 `input_type=document`, 질문은 `query`, `output_dimension=1024`. 429·5xx는 최대 5회 재시도(5→10→20→40초 대기). 함수 이름(`embed_texts`·`embed_query`·`model_name`)은 그대로라 호출부 변경 없음.
- 설정: `OPENAI_API_KEY` → `VOYAGE_API_KEY`, `EMBEDDING_MODEL` 기본값 `voyage-4`. `.env`·`.env.example`·`infra/README.md` 갱신.
- `EMBEDDING_DIMENSION` 1536 → 1024. 마이그레이션 `20261116_0012`: `document_chunks`·`artwork_embeddings`의 행을 지우고 `embedding` 열을 `VECTOR(1024)`로 다시 만든다(TiDB는 벡터 차원을 제자리에서 못 바꾼다).
- `docent/service.py`·`stream.py`: `openai.APIError` 처리 제거(Voyage 오류는 이미 잡던 `httpx.HTTPError`로 들어온다).
- `langchain-openai` 의존성 제거(`uv remove`). `scripts/translate.py`는 OpenAI HTTP를 직접 부르는 오프라인 스크립트라 그대로 둠(`OPENAI_API_KEY` 필요).
- 새 테스트 `tests/test_embedding_client.py`(배치 순서, 429 재시도, 차원 검사, 키 없음).

### 검증
- pytest 156 통과 · 9 실패(이전부터 실패하던 `test_classifier`만), ruff 통과.
- 로컬 TiDB `docentalk`: 마이그레이션 적용 전 두 벡터 테이블 행 0건 확인 → `alembic upgrade head` 성공, 두 열 모두 `vector(1024)`, head `20261116_0012`.
- `load_catalog`(사조 6·작가 10·작품 278), `load_documents`(문서 349, 검토 필요 126) 적재 완료.
- 2026-12-04 키 입력 후 적재 완료: 청크 550개(승인 문서 223건, 모두 `voyage-4`), 작품 벡터 278행, `sync_chroma --reset` 후 Chroma 청크 550 = TiDB 550, 작품 278 = TiDB 278.
- 검색 확인: "렘브란트의 빛 표현" 질문이 Chroma에서 결과를 돌려준다. 다만 렘브란트 문서는 아직 검토 대기라 색인에 없어 반 고흐의 렘브란트 모작 문서가 나온다.
- 검토 대기 126건(렘브란트·카라바조·모네·세잔 121, 김홍도·정선 5)은 `build_chunks`가 건너뛴다. 승인 후 `build_chunks` → `sync_chroma`(--reset 불필요)를 다시 돌린다.

### 다음 작업
1. ✅ 사용자: https://dashboard.voyageai.com/ 에서 API 키 발급 → `.env`의 `VOYAGE_API_KEY=`에 입력. 결제수단을 등록하지 않으면 분당 요청 수가 매우 적어 적재가 느리다(무료 토큰 한도는 결제수단 등록 후에도 유지).
2. ✅ `cd backend && export SSL_CERT_FILE=$(uv run python -m certifi)` 후 `uv run python -m scripts.build_chunks` → `uv run python -m scripts.build_artwork_embeddings` → `uv run python -m scripts.sync_chroma --reset`.
3. ✅ `ANTHROPIC_API_KEY` 입력 후 도슨트 답변 확인(2026-12-04, `POST /api/artworks/{id}/chat`을 TestClient로, 익명 사용자):
   - 반 고흐 《꽃 피는 아몬드나무》 "언제, 어디서?" → 200, "1890년 2월, 생레미 요양원", 근거 1건.
   - 클림트 《연못가의 아침》 "눈여겨볼 점?" → 200, 근거 문서 3건을 바탕으로 한 감상 설명. 서비스 해석은 해석이라고 밝힘.
   - 같은 작품에 "서울 날씨?" → `refused: true`, 범위 밖 안내.
   - 미확인: 스트리밍 경로(`/chat/stream`), 검토 대기 작가(렘브란트 등) 작품의 답변 품질, `eval_docent` 전체 평가.

### 2026-11-29 벡터 적재 완료
- 버그 수정 `20261116_0012`: TiDB는 `ADD COLUMN ... VECTOR NOT NULL`로 추가한 열을 읽지 못한다(행이 있어도 `vector has 0 dimensions`). 임시 테이블로 재현·비교 후, NULL 허용으로 추가 → `alter_column(nullable=False)`로 변경. 로컬 DB는 `downgrade 20261014_0011` → `upgrade head`로 재적용(두 테이블 0건 상태).
- Voyage 무결제 계정은 100건 배치가 429로 계속 실패 → 사용자가 결제수단 등록(무료 2억 토큰 유지) 후 진행.
- 결과: `document_chunks` 550(승인 문서 223건 전부, `voyage-4`), `artwork_embeddings` 278, 로컬 Chroma 청크 550·작품 278(TiDB와 일치). 『나무뿌리』로 `retrieve` 스모크 테스트 통과(작품 해설 → 생애 → 항상 넣는 청크 순).
- 참고: 현재 승인 데이터엔 연표 문서가 없어서 "항상 넣는 청크"(`document_artworks`)가 그 작품을 언급한 다른 작품 해설·생애 문서 청크가 된다(작품당 중앙값 4, 최대 12). 의도와 맞는지 검토 필요.
- 다음: `ANTHROPIC_API_KEY` 입력 → `eval_docent`로 기본 설정 vs 생각 강도 `low` 비교(사용자 승인 후, 몇 센트).

## 2026-11-16 작가 10명 출처 정리 (Claude Code)
사용자 지시: 기존 서비스의 작가 10명 모두 클림트·실레처럼 공식 소장처나 신뢰할 수 있는 기관 출처 기반으로 바꾼다. 원본은 `/Users/ju/Documents/chat with Docent/data/raw`.

### 작가별 처리
| 작가 | 기존 출처 | 처리 |
|---|---|---|
| 클림트·실레 | 소장처(사용자 수집) | 유지 |
| 반 고흐 | 위키 | 반 고흐 미술관 기준 재작성 (11-12) |
| 렘브란트 | 위키 | 재작성: 작품 27·문서 31 (암스테르담 국립미술관 19, 런던 내셔널 갤러리 8, 게티·LACMA·슈테델·렘브란트 하우스) |
| 카라바조 | 위키 | 재작성: 작품 27·문서 30 (런던 내셔널 갤러리, 보르게세, 우피치, 바르베리니, 바티칸, 루브르, 클리블랜드 등) |
| 모네 | 위키 | 재작성: 작품 27·문서 31 (시카고 미술관 13, 마르모탕 10, 런던 내셔널 갤러리 4, 오랑주리) |
| 세잔 | 위키 | 재작성: 작품 25·문서 29 (런던 내셔널 갤러리 13, 반스 10, 코톨드 3, 클리블랜드 2, 엑상프로방스 공식 사이트) |
| 고갱 | NGA·메트 등 | 원본 그대로 가져옴 |
| 김홍도·정선 | 국립중앙박물관·한국민족문화대백과 + 위키 각 2건 | 가져온 뒤 위키 문서 삭제(김홍도 생애·영문 생애, 정선 영문 생애·금강전도 위키 해설). 작가·작품 정보는 백과 문서로 옮김 |
| 비교 문서 | 반 고흐–고갱(NGA·메트), 키아로스쿠로·테네브리즘(위키) | 반 고흐–고갱만 가져옴. 위키 2건은 제외 |
- 4명 재작성은 서브에이전트 4개가 병렬로 했다. 본문은 공식 페이지를 근거로 직접 쓴 한국어, 원문 복제 없음, 전부 `needs_review: true`. 생성 스크립트·원고는 세션 scratchpad에만 있다(저장소에 없음).
- 사람 확인·봇 차단 페이지(마우리츠하위스, 메트, NGA, 프릭, 가드너, 루브르 일부, 오르세, 킴벨, MFA 등)는 우회하지 않았다. 그래서 유명작 일부가 빠졌다: 튈프 박사의 해부학 강의, 아리스토텔레스, 갈릴리 바다의 폭풍, 카드 사기꾼, 음악가들, 까치, 정원의 여인들, 현대판 올랭피아 등. 넣으려면 사람이 해당 페이지를 직접 읽어 확인해야 한다.
- `catalog.json`: 사조 3개(바로크·인상주의·조선 후기 회화)와 작가 7명 요약·초상, 고갱·김홍도·정선의 작품 보정값 60건(원본에서 복사, 개별 출처 미검증) 추가. `document_supplements.json`: 감상 포인트 158건 추가.
- `reviews.json`: 내용이 바뀌지 않은 고갱·김홍도·정선·비교 문서의 **원본 검수 기록 135건을 그대로 복사**(새 승인 아님, 해시가 다르면 전처리가 다시 검토로 돌린다). 지운 문서의 기록 6건은 삭제.
- 국립중앙박물관·메트 이미지 56점은 `build_local_images`로 `frontend/web/images/artworks/`에 1280px 사본(13MB)을 만들었다.

### 검증
- 텍스트 출처(`source_url`·`related_source_urls`) 감사: 10명 전부 위키백과·위키데이터 0건. 위키미디어는 이미지에만 남음.
- `preprocess`: 사조 6 · 작가 10 · 작품 278 · 문서 349, 검토 필요 126(새 4명 121 + 원본에서 검수 후 본문이 바뀐 김홍도·정선 5).
- 이미지: 소장처 이미지(반 고흐·암스테르담 국립미술관 IIIF, 시카고 미술관 843px IIIF, 클리블랜드·게티·슈테델 CC0/퍼블릭 도메인), 국립중앙박물관·메트는 로컬 사본, 나머지는 위키미디어. 세잔 3점은 이미지 없음(《레스타크의 바다》 포함).
- 미확인: 시카고 미술관 이미지가 실제 브라우저·Flutter 웹에서 뜨는지, 해설의 사실 정확성(전문가 검수 필요).

### 다음 작업
1. 사용자 검수: 새 4명 121건과 김홍도·정선 5건. 승인은 `cd backend && uv run python -m scripts.preprocess review --approve "<작가>/*" --reviewer ju`.
2. 키아로스쿠로·테네브리즘 비교 문서를 소장처 자료로 새로 쓸지 결정.
3. 빠진 유명작을 넣을지 결정(사람이 해당 미술관 페이지를 직접 확인).
4. ✅ 임베딩 Voyage AI로 전환, `load_catalog`·`load_documents` 재실행 완료 — 아래 "임베딩 Voyage 전환" 참고.

## 2026-11-12 웹 화면 모션 보강 (Claude 채팅 세션)
사용자 요청: 사이트 화면 UI에 더 감각적인 모션을 더한다. 로컬 코드만 수정, 미커밋·미배포.

### 변경 (`frontend/lib/ui/`)
- `motion.dart`: 공통 이징 `museumEase`(Cubic .16,1,.3,1), `Entrance`(1회 페이드+상승), `StaggeredColumn`(줄 단위 순차 등장), `SlowZoom`(선택된 히어로 그림 12초 1회 줌), `ImageFadeIn`, `RevealProgress`/`RevealSettle`(카드 그림이 1.09→1로 안착) 추가. `ScrollReveal`은 거리 32px(모바일 16)·860ms(모바일 560)·간격 80ms로 느긋하게.
- `shell.dart`: 라우트마다 본문이 `Entrance`로 등장(푸터 제외, 라우트 전환은 여전히 `NoTransitionPage`). 데스크톱 메뉴 밑줄이 가운데에서 펼쳐짐(`_NavLink`, 호버 시 옅은 밑줄), 모바일 하단 탭 활성 아이콘 확대.
- `daily_artwork_hero.dart`: 캡션 줄 순차 등장, 슬라이드 전환 900ms, 선택된 그림 슬로 줌, 점 표시 전환 완화.
- `design.dart`: 이미지 디코딩 후 페이드인(캐시된 이미지는 즉시), 작품 카드 호버 줌 1.06·900ms, '작품 보기' 라벨이 올라오며 등장.
- `docent_chat.dart`: 새 메시지 말풍선 등장 모션(스크롤로 다시 그려진 줄은 재생하지 않음).
- 모든 모션은 1회성이고 `reduceMotion`(브라우저 동작 줄이기)에서는 꺼진다.

### 검증
- Flutter는 `frontend/.vercel/cache/flutter`(3.47.2)에 있다 — 위 "이 컴퓨터에는 flutter가 없다"는 PATH에 없다는 뜻이다. 실행: `frontend/.vercel/cache/flutter/bin/flutter`.
- `flutter analyze` 문제 없음, `flutter build web --release`(미리보기 모드) 성공. `http://localhost:5173`(`.claude/launch.json`의 frontend-demo)에서 발견하기·히어로 넘김·스크롤·작품 상세·도슨트 예시 답변을 확인, 콘솔 오류 없음.
- 미실행: `flutter test`(frontend에 test 폴더 없음), 모바일 폭·실제 API 모드·저사양 기기 성능 확인.

### 다음 작업
- 사용자가 화면을 보고 강도(거리·시간)를 조정. 값은 `motion.dart` 한 곳에 모여 있다.
- 마음에 들면 커밋: `git add frontend/lib/ui && git commit -m "feat(web): richer motion across pages"`

## 2026-11-12 미술관·전시 모아보기 설계 (Claude 채팅 세션, 코드 미수정)
사용자 요청: ① 미술관(갤러리)별 그림, ② 현재 진행 중인 전시의 그림을 모아보는 공간을 추가한다. 전시는 추후 광고성 협찬에 쓸 수 있게 설계하고, 미술관별 보기는 "전체 소장품이 아닐 수 있음" 안내를 넣는다. 이번 세션은 설계만 했고 코드는 건드리지 않았다(`shell.dart`·`gallery_page.dart`에 다른 세션의 미커밋 변경이 있고 flutter가 없어서).

### 현재 코드 기준 사실
- 소장처는 `artworks.collection` 자유 문자열뿐이다(레오폴트 32 · 반 고흐 30 · 벨베데레 25). 미술관·전시 테이블, 전시 데이터, 협찬 관련 코드는 없다.
- `/gallery`는 이미 "발견하기" 홈이고, `collection`은 사용자 개인 컬렉션("나만의 전시")이다. 새 기능은 `museum`/`exhibition` 이름을 쓴다.

### 설계안 (사용자 확인 전)
- 라우트: `/museums`(탭: 진행 중인 전시 · 미술관별), `/museum/:slug`, `/exhibition/:slug`. 내비게이션에 "미술관·전시" 추가.
- DB(alembic `0012`): `museums`(slug, name, name_en, city, country, website_url, collection_url, coverage_note), `artworks.museum_id` FK(`collection` 문자열에서 채움), `exhibitions`(slug, title, museum_id 또는 venue_name, start_date, end_date, summary, official_url, source_url, verified_at), `exhibition_artworks`(exhibition_id, artwork_id, sort_order), `sponsorships`(exhibition_id, sponsor_name, label, click_url, starts_at, ends_at, priority).
- API: `GET /museums`, `GET /museums/{slug}`(작품 + 보유 점수 + 안내 문구), `GET /exhibitions?status=current`, `GET /exhibitions/{slug}`. "진행 중"은 KST 기준 start_date ≤ 오늘 ≤ end_date, 종료되면 자동으로 빠진다.
- 전시 데이터는 `data/mappings/exhibitions.json`에 수동 등록(출처 URL·확인일 필수).
- 협찬: 유료 노출은 `sponsorships`로만 표현하고 화면에 "협찬" 표시를 항상 붙인다. 도슨트 답변·추천 순위에는 협찬 여부를 넣지 않는다. 노출·클릭·저장·도슨트 대화 시작 수를 전시 단위로 기록한다.
- 안내 문구: 미술관 화면 제목 아래와 목록 끝에 "소장품 전체가 아니라 Docentalk에 해설이 준비된 N점" + 공식 컬렉션 링크. 전시 화면에는 "출품작 일부, 일정은 공식 사이트 확인(확인일)".

### 위험
- 이미지 이용 조건: 반 고흐 미술관 이미지는 비상업적 용도만 무료다. 협찬(광고)을 붙이는 순간 별도 라이선스가 필요하다. 협찬 전시는 주최 측이 제공·허락한 이미지를 계약으로 받는 것을 전제로 한다.
- 용어 충돌: 개인 컬렉션 화면의 "나만의 전시" 문구가 실제 전시와 헷갈린다. 문구 변경 여부 결정 필요.

### 다음 작업 (사용자 확인 후, Claude Code)
1. `museums` + `artworks.museum_id` + `/museums` API + 테스트.
2. `/museums`, `/museum/:slug` 화면과 범위 안내.
3. `exhibitions`·`exhibition_artworks` + 수동 데이터 파일 + 화면.
4. `sponsorships` + 협찬 표시 + 노출·클릭 기록.

## 2026-11-22 test_classifier 실패 원인 조사 (Claude Code, 비서 세션 · 코드 미수정)
- 재현: pytest 156 통과 · 9 실패(전부 `test_classifier.py`).
- 원인 1 (8건): 렘브란트·카라바조·모네·세잔이 `artist_aliases.jsonl`에서 `pending_review` 상태다(11-16에 새로 쓴 문서 121건이 미승인). 분류기는 설계대로 "검토 중" 거절(`unreviewed_artist`)을 돌려주는데, 테스트는 이 작가들이 `collected`라고 가정한다. 네 작가를 승인 상태로 바꿔 돌려 보면 8건 모두 통과한다(scratchpad 프로브로 확인, 저장소 미변경). **코드 버그가 아니다. 사용자가 검수를 승인하면 사라진다.**
- 원인 2 (1건, `test_eval_set_never_refuses_answerable_questions`): `tests/questions/rag-eval.json` 30문항 중 12문항이 재구축에서 빠진 작품 slug(the-starry-night, sunflowers-1887, water-lilies, apples-oranges 등)를 가리켜 `KeyError`가 난다. **평가셋을 지금 데이터의 작품으로 옮겨야 재평가가 가능하다.** 이 평가셋은 포트폴리오의 "거절 정확도 0.63" 근거이기도 하다.
- 다음 작업: ① 사용자 검수 승인(위 11-16 항목) ② 평가셋 12문항의 작품을 현재 데이터로 바꿀지 사용자 결정 → 바꾸면 Voyage·Anthropic 키 입력 후 `eval_docent`로 재평가.

## 2026-11-22 평가셋 rag-eval.json 작품 교체 (Claude Code, 비서 세션)
- 변경: `backend/tests/questions/rag-eval.json`만 수정했습니다(코드 미수정). 고친 문항은 18개입니다. 작품이 없어진 12문항은 검수를 마친 고흐·고갱 문서가 있는 작품으로 옮겼고, 유형과 시험 의도는 유지했습니다. 작품은 남았지만 문서 키가 바뀐 6문항(fact-004·005·006, detail-003·008, compare-003)은 키를 고쳤습니다. 문항별 변경표는 `~/secretary/outputs/2026-11-22-docentalk-rag-eval-draft.md`에 있습니다.
- 검증: pytest 157 통과 · 8 실패. `test_eval_set_never_refuses_answerable_questions`는 통과합니다. 남은 8건은 위 원인 1(검수 미승인)입니다. 분류기로 30문항을 모두 돌린 결과, 답할 문항은 모두 rag로 가고 필수 거절 4문항은 모두 거절됩니다. 지정한 slug·doc_key는 모두 데이터에 있습니다.
- 미완료: 재평가(`eval_docent`)는 실행하지 않았습니다(Voyage·Anthropic 키 필요). fact-003·004·008, detail-008, compare-003은 검수 대기 문서에 기대므로 검수 승인 뒤에 재평가해야 합니다.
- 다음 작업: ① 사용자 검수 승인 ② 키 입력 후 `eval_docent` 재평가 ③ 포트폴리오에 수치를 쓸 때는 "평가셋 18문항 교체, 팀 버전 0.63과 문항이 다름"을 함께 적습니다.

## 2026-11-27 미술관·전시 모아보기: 사용자 결정 반영 + 샘플 전시 조사 (Claude 채팅 세션)
### 사용자 결정
1. 진입: 내비게이션 새 항목을 만들지 않는다. 메인 화면에 "진행 중인 전시"를 따로 띄우고, 미술관별·작가별 보기는 "발견하기" 탭에 둔다. (현재 코드에서는 메인 = `/gallery` = "발견하기"로 같은 화면이다. 메인과 발견하기를 나눌지는 사용자 확인 필요.)
2. 개인 컬렉션 이름: "내가 만든 전시"와 "아카이브 폴더"로 바꾼다. 내가 만든 전시는 다른 사람도 온라인에서 볼 수 있게 해 커뮤니티·평론·감상 공유 성격을 키운다.
3. 첫 전시 데이터: 협찬·주관사 접촉 전이므로, 서울에서 진행 중이고 출품작 전체가 확인되는 전시를 샘플로 잡는다.

### 변경 (프론트 문구만, 미커밋·flutter 미검증)
- `feed_page.dart`, `collection_page.dart`, `collection_workspace.dart`, `detail_page.dart`, `state_mypage.dart`, `docent_chat.dart`, `shell.dart`의 화면 문구 49곳.
  - 탭·돌아가기·묶음 제목: "내 컬렉션/나만의 컬렉션" → "아카이브 폴더"
  - 사용자가 직접 만든 묶음: "컬렉션" → "전시"("새 전시", "내 전시에 담기", "내가 만든 전시로 저장" 등)
  - 좋아요·AI 취향·감상 기록 자동 묶음: "컬렉션" → "폴더"
- 바꾸지 않은 것: 라우트(`/collection/...`), 클래스·API 이름, 백엔드 오류 문구(`artlog_api.dart:110`이 "컬렉션은 "으로 시작하는 서버 문구를 그대로 비교한다).
- 만들기 대화상자 문구는 "지금은 나만 볼 수 있어요"로 뒀다. 공개 기능은 아직 없다.

### 미완료: 내가 만든 전시 공개 (설계만)
- `collections`에 `is_public`(기본 false), `public_id`, 소개글 추가(alembic 새 리비전; `0012`는 Voyage 임베딩이 이미 사용).
- 공개 조회 `GET /exhibitions/user/{public_id}`(작성자는 `users.public_id`만 노출), 감상 피드에 공개 전시 노출, 작품별 큐레이터 메모·순서.
- 백엔드 오류 문구("컬렉션은 …")도 그때 함께 "전시"로 바꾸고 `artlog_api.dart:110` 비교문을 맞춘다.

### 서울 진행 중 전시 조사 (2026-11-27 확인)
결론: 공식 웹 페이지에 출품작 전체 목록을 올린 전시는 없었다. 수량과 대표작만 공개한다. 전체 목록에 가장 가까운 순서:
| 전시 | 장소 | 기간 | 출품 | 목록 확인 수준 |
|---|---|---|---|---|
| 아는 사람만 아는 문인화가, 이인상 | 국립중앙박물관 서화1실 | 11.27~2027.3.14 | 21건 22점 | 보도자료 본문 9건. 보도자료 hwpx '붙임 1. 주요 전시품' 미확인. 전부 박물관 소장품 |
| 샤갈, 너머의 여정 | 퐁피두센터 한화(여의도) | 11.24~2027.3.28 | 65점 | 기사에서 10여 점. 전부 퐁피두 소장 |
| 모던 아트의 탄생(쿤스트하우스 취리히) | 국립중앙박물관 특별전시실1 | 11.27~2027.4.18 | 49명 85점 | 공식 페이지 이미지 설명 22점 |
| 툴루즈 로트렉 & 수잔 발라동 | 세종문화회관 세종미술관 | 11.7~2027.2.9 | 31명 110여 점 | 기사에서 3~4점 |
- 제외: 조지아 오키프(과천, 서울 아님), 서도호(500여 점), 추사 김정희(11.22 종료).
- 보도자료: 이인상 `museum.go.kr ... arcId=24125`, 모던 아트 `arcId=24119`(각각 hwpx 첨부). 파일은 내려받지 않았다.

### 다음 작업
1. 사용자가 샘플 전시를 고른다(권장: 이인상).
2. 고른 전시의 전체 목록 확보: 보도자료 hwpx 붙임 확인 → 부족하면 박물관 담당 부서 문의 또는 현장 캡션 기록.
3. `data/mappings/exhibitions.json` 작성(출처 URL·확인일 필수) → `museums`·`exhibitions` 테이블과 API → 메인 "진행 중인 전시" 섹션.
4. flutter가 있는 환경에서 `flutter analyze`·`flutter test`로 이번 문구 변경 확인.

## 2026-11-30 전시 현장 가이드: 설계 축소 · 제안 대상 조사 · 제안서 초안 (Claude Code)
### 변경
- 설계 문서 `docs/superpowers/specs/2026-11-16-museum-exhibition-design.md` 추가. 위 11-12 설계안을 줄인 것이다: 미술관 테이블 없음, `exhibitions`·`exhibition_artworks` 2개, 기간 밖이면 404, 협찬·통계·관리 화면·음성 제외. **구현은 시작하지 않았다(사용자 승인 전).** alembic 번호는 `0012`가 이미 쓰였으므로 `0013`으로 한다.
- 제안서 초안 `proposals/2026-11-30-이인상전-제안서-초안.md` 작성. `proposals/`는 `.gitignore`에 넣어 저장소에 올리지 않는다.
- 이전 세션들의 미커밋 변경(Voyage 임베딩, 작가 10명 데이터, 화면 모션, 화면 문구)을 커밋·푸시했다.

### 조사 결과 (2026-11-30 확인)
- 출품작 전체가 공개된 진행 중 국내 전시는 국립중앙박물관 이인상전 1곳. 전시 페이지 '전시품 목록' 표에 22점이 소장품 번호와 함께 있다(전부 박물관 소장품 번호). 담당: 미술부 02-2077-9498.
- '이 계절의 명작' 교체: 설송도 ~12.28 → 수석도 12.29~1.28 → 구룡연 1.29~3.14.
- 전체 목록이 없는 곳: 모던 아트의 탄생(85점 중 주요 14점 + 저작권 허가 대상 22점 표), 오키프(공식 107점, 오디오 가이드 15트랙 있음), 샤갈(주요 11점), 웨인 티보, 로트렉·발라동, 스페인 미술 500년, 서울 외 지역 전시.

### 검증
- ruff 통과, pytest 157 통과 · 8 실패(전부 `test_classifier.py`, 원인은 위 11-22 항목: 검수 미승인), `flutter analyze` 문제 없음(11-27 문구 변경 포함).
- 미실행: `flutter build`, 화면 확인, Codex 리뷰.

### 미완료
- 현장 가이드 기능 미구현. 제안서의 "시연 주소"가 아직 없다.
- 이인상 22점은 카탈로그에 없다. 해설 문서 작성 → 검수 → 적재 → 임베딩이 필요하다.
- 미확인: 박물관 해설·이미지 이용 조건, 이 전시의 기존 오디오 가이드 유무, 관람료.

### 다음 작업
1. 사용자: 제안서 초안의 [이름]·[연락처]·[서비스 주소]를 채우고 문구를 다듬는다.
2. 사용자: 설계 문서 승인, `data/mappings/exhibitions.json` 새 파일 추가 허락, 예시 전시를 이인상 22점으로 할지 결정.
3. 승인되면 구현 계획 작성 → 백엔드(마이그레이션 `0013`, API, 테스트) → 화면.
4. 이인상 22점 해설 문서를 `data/raw/yi-in-sang/`에 작성하고 사용자가 검수한다.

## 2026-12-01 전 페이지를 메인과 같은 전시장 톤으로 + 모션 보강 (Claude Code)
사용자 요청: 화면 모션을 더하고, 채팅·내 피드 등 메인 외 페이지를 메인과 같은 결로 전면 정돈한다. 로컬 코드만 수정, 미커밋·미배포.

### 변경 (`frontend/lib/`)
- 색·테마: `ui/surfaces.dart`의 기본 색 이름(`paper`·`ink`·`muted`·`line`·`pearl`·`soft`)의 값을 메인의 어두운 전시장 색으로 바꿨다. `green`은 놋쇠색 포인트(#d5c4a5), 밝은 채움 위 글자는 새 상수 `onInk`, 오류 문구는 `warn`. `museum*` 상수는 같은 값의 별칭으로 남겼다. `ui/app_theme.dart`는 어두운 테마, 모서리 4px. `ui/museum_theme.dart`는 필요 없어져 삭제.
- 작품 카드·그리드: 메인에서 쓰던 전시 벽 배치(원본 비율, 어긋난 3단)를 모든 페이지의 기본으로 했다. 예전 고정 비율 카드와 쓰이지 않던 `GoldFrame`은 삭제.
- 공통 부품(`ui/design.dart`): `PageHeader`(작은 영문 표제·제목·설명이 차례로 등장하고 아래 선이 왼쪽에서 그어짐), `UnderlineTabs`(밑줄이 가운데에서 펼쳐지는 탭), `DrawnRule`. 작품 리스트·감상 피드·좋아요한 작품·내 피드·작품 상세의 제각각이던 머리말과 탭을 이 둘로 맞췄다.
- 모션(`ui/motion.dart`): `Pop`(좋아요를 누르면 하트가 튀어 오름), `HoverLift`(카드가 포인터 아래에서 6px 떠오름), `TypingDots`(도슨트 답변 대기 중 점 세 개).
- 도슨트 채팅(`ui/docent_chat.dart`): 머리말을 메인의 섹션 제목 형식으로, 도슨트 답변은 상자 대신 놋쇠색 세로선이 붙은 글로, 내 질문은 밝은 사각 말풍선으로, 대기 표시는 진행 막대 대신 점 세 개로.
- 작품 상세: 그림이 살짝 큰 상태에서 제자리로 내려앉고, 채팅 패널이 조금 늦게 등장, 탭 내용이 바뀔 때 다시 떠오른다.
- 내 피드·다른 감상가 화면: 원형 아바타 대신 액자형 이니셜, 줄 단위 순차 등장, 감상·관심 작가 목록이 한 줄씩 등장.
- 감상 피드 카드·아카이브 폴더 카드·작가 카드: 호버 시 떠오름. 전시(컬렉션) 상세 머리말은 테두리 있는 패널 + 줄 단위 등장.
- 헤더 아래와 푸터 위에 가는 선을 넣어 본문과 구분.

### 검증
- `flutter analyze` 문제 없음, `flutter build web --release`(미리보기 모드) 성공.
- `http://localhost:5173`에서 발견하기·작품 리스트·작품 상세(도슨트 예시 질문·답변)·작가 상세·감상 피드·내 피드(공개 감상·아카이브 폴더·감상 캘린더)를 데스크톱 폭으로, 작품 상세를 모바일 폭(375px)으로 확인. 콘솔 오류 없음.
- 미확인: 실제 API 모드(로그인·실제 답변·출처 대화상자), 감상 글이 있는 피드 카드, 전시(컬렉션) 상세, 로그인 대화상자, 날짜 선택 등 미리보기에서 열어 보지 않은 화면. `flutter test`는 test 폴더가 없어 미실행. Codex 리뷰 미실행(커밋 전에 실행).
- 참고: 브라우저가 예전 `main.dart.js`를 붙잡고 있으면 새 화면이 안 보인다. 주소에 `?v=숫자`를 붙이거나 강력 새로고침한다.

### 다음 작업
- 사용자가 화면을 보고 어두운 톤·모션 강도를 조정. 색은 `ui/surfaces.dart` 위쪽, 모션 값은 `ui/motion.dart`에 모여 있다.
- 마음에 들면 `/codex:review` 후 커밋: `git add frontend/lib docs && git commit -m "feat(web): gallery tone and motion on every page"`

## 2026-12-01 전시 현장 가이드 구현 (Claude Code, 미커밋)
### 변경 (저장소)
- 백엔드: `exhibitions`·`exhibition_artworks` 모델과 마이그레이션 `20261201_0013`, `GET /api/exhibitions`(오늘 진행 중), `GET /api/exhibitions/{slug}`(관람 순서의 작품, 기간 밖이면 404, 교체 전시는 `on_view`), `GET /api/museums`, `GET /api/artworks?collection=`.
- 적재: `scripts/load_exhibitions.py`(`<데이터 폴더>/mappings/exhibitions.json`, 파일이 없으면 아무것도 안 함). `scripts/preprocess.py`에 `DOCENTALK_DATA_DIR`(데이터 폴더 바꾸기)와 `check_database()`(전시 폴더가 다른 DB에 적재되는 것 차단) 추가, 적재 스크립트 6개가 호출한다.
- 프론트: `lib/exhibition.dart`, `lib/pages/exhibition_page.dart`(`/exhibition/:slug` 현장 가이드, `/museum/:name` 미술관별), `artlog_api.dart`·`main.dart`에 메서드·라우트 추가.
- 테스트 `tests/test_exhibitions.py` 11개.

### 변경 (깃 밖, `proposals/`)
- `proposals/yi-in-sang-2026/`: 제안서 초안, 이인상전 22점 해설 문서 23건(전부 검수 대기), 전시 정보·교체 일정, 이미지 12점. 구조·실행·삭제 방법은 `proposals/README.md`.
- 전용 DB `docentalk_x_yi_in_sang_2026`(같은 TiDB 클러스터)에 적재. 본 DB `docentalk`는 그대로다(작품 278, 리비전 `0012`, 이인상 0건 확인).

### 검증
- pytest: 새 테스트 11개 통과, 전체는 기존 `test_classifier` 실패만. ruff 통과, `flutter analyze` 문제 없음, 미리보기 빌드 성공.
- 전용 DB로 API 호출: 전시 1건, 작품 22점 순서대로, 12월 1일 기준 설송도만 `on_view`(수석도·구룡연은 false), 없는 전시 404, 미술관 1곳 22점.
- 휴대폰 폭 화면 캡처로 현장 가이드 목록과 작품 상세가 뜨는 것 확인. 본 DB에 전시 폴더를 적재하려 하면 스크립트가 멈추는 것 확인.

### 미완료
- 도슨트 대화 미검증: 문서 23건이 검수 대기라 청크·임베딩을 만들지 않았고, `ANTHROPIC_API_KEY`도 비어 있다.
- 메인 화면의 "진행 중인 전시"와 "발견하기"의 미술관별 진입을 넣지 않았다. `gallery_page.dart`·`state.dart` 등 프론트 19개 파일에 다른 작업의 미커밋 변경이 있어 건드리지 않았다. 지금은 주소로만 들어간다.
- 본 DB에는 마이그레이션 `0013`을 적용하지 않았다(`alembic upgrade head` 필요, 빈 테이블 2개 추가).
- 22점 중 10점은 박물관 공개 해설을 찾지 못해 기본 정보만 있다. 이미지는 12점만 있다. 관람 순서는 실제 진열 순서가 아니다. 이윤영 그림 1점과 작가 미상 초상 1점도 작가가 "이인상"으로 표시된다.
- 미술관별 화면은 응답 200과 로딩 화면까지만 확인했다(목록이 뜬 화면은 캡처하지 못함).
- 화면 글꼴에 겹화살괄호(《》)가 없어 빈칸으로 나온다. 전시 작품 제목에서는 뺐지만 본 데이터 설명문 177곳에도 같은 글자가 있다.

### 다음 작업
1. 사용자: `proposals/yi-in-sang-2026/data/raw/yi-in-sang/` 문서 검수·승인 → `build_chunks`·`build_artwork_embeddings`·`sync_chroma --reset`(전용 DB) → `ANTHROPIC_API_KEY` 입력 후 대화 확인.
2. 프론트의 다른 미커밋 작업이 끝나면 메인 "진행 중인 전시" 섹션과 미술관별 진입 추가.
3. 사용자 승인 뒤 커밋(백엔드·프론트 코드만, `proposals/`는 제외됨).

## 2026-12-01 작가 원어 이름·장식 아이콘 제거·미리보기 데이터 10명 (Claude Code, 미커밋)
### 변경
- 작가명 표기: 원어 이름을 위에, 그 아래 "영어 · 한국어". 원어와 영어가 같으면(서양 작가 대부분) 영어를 한 번만 쓴다. 다른 경우만 `lib/models.dart`의 `_nativeNames`에 적었다(렘브란트 전체 이름, 정선 鄭敾, 김홍도 金弘道). 한국 작가(정선·김홍도)는 한국어 이름이 위, 영어가 아래(한자 표기는 사용자 요청으로 뺐다). 적용: 작품 카드, 작가 목록·상세, 작품 상세의 작가 줄, 메인 작가 줄, 좋아한 작가 목록.
- 장식 아이콘 제거: AI 소개 문장 앞 반짝이, AI 취향 폴더 빈 표지 반짝이(사진 아이콘으로), 빈 화면 기본 꽃 아이콘, 감상 피드 빈 화면 말풍선, 그림 없는 감상 카드의 따옴표. 코드에 이모지 문자는 없었다.
- 미리보기 데이터: `frontend/assets/catalog.json`이 팀 시절 샘플(클림트·실레 2점) 그대로였다. 새 스크립트 `backend/scripts/build_demo_catalog.py`로 `data/processed`에서 다시 만들어 작가 10명·작품 275점(이미지 없는 3점 제외).
- 색상 기준표 제거: 국립중앙박물관 스캔 27점(김홍도 《단원 풍속도첩》 23점, 정선 등 4점)의 가장자리 색상 기준표·회색 단계표·검은 배경을 잘라냈다. `build_local_images.py`에 `trim_color_chart()`(새로 내려받을 때도 적용)와 `--trim-existing`(있는 사본만 다시 자름, 두 번 돌려도 바뀌지 않음) 추가. 화려한 그림·붉은 액자틀은 잘리지 않게 "색 칸이 4가지 색상 이상 + 띠 안쪽은 깨끗한 종이" 조건을 둔다. 대상 전부를 한 장에 모아 눈으로 확인했다.
- 이미지 버그 수정(`ArtImage`): CORS가 막힌 이미지(위키미디어 `Special:FilePath`, 시카고 미술관 IIIF)는 `<img>`로 대체되어 그려지는데 로딩 자리표시가 계속 덮고 있었다. 실제 API 모드에도 있던 문제다.

### 검증
- `flutter analyze` 문제 없음, 웹 빌드 성공. 미리보기에서 작품 리스트(275점, 이미지 표시), 작가 리스트(원어/영어·한국어), 김홍도 상세(金弘道 / Kim Hong-do · 김홍도) 확인.

### 미완료
- 내 피드의 AI 소개 줄, 빈 화면들은 화면으로 열어 보지 않았다(코드만 수정).
- 미리보기 데이터 이미지는 외부 주소라 느리고 위키미디어가 429로 막을 수 있다. 예전 샘플 이미지 `frontend/public/artworks/klimt-kiss.jpg`·`schiele-wally.jpg`는 이제 안 쓰지만 지우지 않았다.
- 위키미디어 등 외부 주소 이미지(김홍도 군선도·삼공불환도 등)는 사본이 아니라 잘라낼 수 없다. 그중 기준표가 찍힌 것이 있는지는 확인하지 않았다.
- 원어 이름은 작가 10명 기준이다. 작가가 늘면 `_nativeNames`에 추가해야 한다(DB 열은 만들지 않음).

### 다음 작업
1. 데이터를 다시 전처리하면 `uv run python -m scripts.build_demo_catalog`도 실행.

## 2026-12-01 메인 화면에 미술관·전시 진입 (Claude Code, 미커밋)
### 변경
- 발견하기(`gallery_page.dart`) 작가 줄 아래에 `MuseumsAndExhibitions`(`pages/exhibition_page.dart`): 진행 중인 전시 카드(예시면 "예시" 표시) → `/exhibition/:slug`, 미술관 버튼(이름·작품 수) → `/museum/:name`. 두 요청은 각각 실패·빈 결과면 숨긴다.
- 버그 수정: `Exhibition.fromJson`이 목록 응답(작품 없음)에서 예외를 내 전시 목록이 항상 실패하던 문제.

### 검증
- `flutter analyze` 문제 없음. 전용 DB 미리보기에서 메인에 전시 카드와 "국립중앙박물관 22" 버튼이 뜨는 것 캡처로 확인.

### 주의
- 본 DB에는 전시가 없어 공개 화면엔 전시 카드가 뜨지 않는다. 미술관 버튼(기존 소장처 3곳)은 공개 화면에도 뜬다.
- 본 DB에 마이그레이션 `0013`을 적용하기 전에 배포하면 `/exhibitions`가 500을 낸다(화면은 숨김 처리, 로그엔 오류). 배포 전 `alembic upgrade head` 필요.

## 2026-12-01 이인상 시연을 승인 전 사용 가능 자료 12점으로 축소 (Claude Code)
- 변경(전부 `proposals/`, 깃 제외): `catalog.json`의 `excluded_artworks`에 10점을 넣었다. 대상은 전시 페이지에만 근거가 있는 9점과 이미지 없는 월령첩 수회도 1점이다. `exhibitions.json`은 12점과 요약 문구를, 제안서 초안은 시연 범위·요청 사항·일정을 고쳤다.
- 전용 DB `docentalk_x_yi_in_sang_2026`을 DROP→CREATE하고 다시 적재했다. 결과는 작품 12, 문서 13(검수 대기).
- 검증: API 기준 전시 12점·미술관 12점·작품 12점, 12점 모두 이미지가 있다. 미리보기 캡처를 확인했다. 본 DB `docentalk`은 278점 그대로이고 이인상 0건이다.
- 미확인: 국립중앙박물관 소장품 페이지는 현재 자동 조회가 안 된다(빈 화면이나 404). 공공누리 유형은 수집 당시 기록 기준이다.
- 남은 일: 12점 중 3점(초상, 화심유원도, 송변청폭도) 이미지에 색상 기준표가 찍혀 있다. `build_local_images.py --trim-existing` 같은 처리를 전시 폴더에 맞게 적용하지 않았다.

## 2026-12-01 이인상 이미지 기준표·작품 설명·한국 작가 이름 순서 (Claude Code, 미커밋)
- 이미지: 초상·화심유원도·송변청폭도 3점의 색상 기준표를 손으로 정한 범위로 잘라냈다(`proposals/yi-in-sang-2026/images/files/`). `trim_color_chart()`는 가장자리 전체 띠만 잡아서 그림 안쪽에 놓인 기준표는 못 자른다.
- 작품 설명이 짧던 원인은 데이터였다. 본 데이터 문서에는 `display_full_description: true`가 있지만 전시 폴더 `sources.json`에는 없어 첫 두 문장만 카드 설명이 됐다. 작품 해설 문서 전부에 이 값을 넣고 preprocess와 load_catalog를 다시 돌렸다.
- 이름 순서: `_koreanArtists`(정선·김홍도만 적힌 목록)를 지웠다. 이제 국적(조선·고려·한국·대한민국)으로 한국어 이름을 위에 둔다. `ArtistCard`에 `nationality`를 추가하고(`ArtistDetail`은 상속), `build_demo_catalog.py`도 국적을 내도록 고쳐 `frontend/assets/catalog.json`을 다시 만들었다(작가 10·작품 275 그대로).
- 검증: 테스트는 168 통과·8 실패(기존 classifier 실패), ruff·flutter analyze 통과. 미리보기 상세에서 해설 전문과 "이인상 / Yi In-sang" 순서를 확인했다.
- 남은 문제: 카드 설명은 `card_text()`가 줄바꿈을 지워 문단 구분 없이 한 덩어리로 보인다(본 서비스도 같다). 이인상 12점은 크기(dimensions)가 비어 있다(수집 때 못 얻음).
- (추가) 문단 구분: `card_text()`가 빈 줄로 나뉜 문단을 `\n\n`으로 살리게 고쳤다. 테스트는 `tests/test_card_text.py`. 전시 폴더는 다시 적재해 상세에서 문단이 나뉘는 것을 확인했다.
  본 서비스에 반영하려면 `preprocess` → `load_catalog`(본 DB) → `build_demo_catalog`를 실행해야 한다. `data/processed`와 본 DB를 바꾸는 일이라 사용자 승인을 기다린다.
  → 사용자 승인으로 본 서비스에도 반영했다(2026-12-01). preprocess에서 `artworks.jsonl` 설명 193건의 줄바꿈만 바뀌었다(공백 외 차이 0, 작가·문서 변화 없음). 본 DB `load_catalog`로 작품 193건 갱신, `frontend/assets/catalog.json`을 다시 만들었다(공백 외 차이 없음). 문서·청크·임베딩은 바뀌지 않아 다시 만들 필요 없다.

## 2026-12-02 본 DB 마이그레이션 0013 적용 (Claude Code)
- 사용자 승인으로 본 DB `docentalk`에 `alembic upgrade head`를 실행했다(`20261116_0012` → `20261201_0013`). 빈 `exhibitions`·`exhibition_artworks` 테이블만 생겼다. 작품은 278점 그대로이고, 열린 전시가 0건이라 공개 화면에 전시 카드는 뜨지 않는다.
- 발견: 본 DB 소장처 이름이 50종이다. 같은 기관이 다른 이름으로 나뉘어 있고(예: "런던 내셔널 갤러리" 10점과 "내셔널 갤러리 (런던)" 9점, "반 고흐 미술관"과 "Van Gogh Museum, Amsterdam"), 영문 표기가 11종 섞여 있다. 소장처가 비어 있는 작품이 1점, "Private collection"으로만 적힌 작품이 1점이다. 메인의 미술관 버튼에 이 이름들이 그대로 뜬다.
- 정리 원칙(사용자): 소장처는 명확히 밝힌다. 개인 소장·대여 표기를 포함해 어떤 소장처도 숨기거나 빼지 않는다.
- 다음 작업(승인 대기, `data/`·본 DB 변경): 작품 상세의 소장처 원문은 그대로 둔다. 같은 기관만 한글 정식 이름 하나로 합치고, 메인 버튼에는 모든 소장처를 보여 준다(많으면 "더 보기"). 비어 있거나 "Private collection"뿐인 2점은 원 출처에서 확인해 채운다.
- 미확인: 푸시 뒤 자동 배포 여부.

## 2026-12-03 소장처 버튼: 같은 기관 합치기 + 원어 이름 함께 표시 (Claude Code, 미커밋)
- 방식: `data/`와 DB는 바꾸지 않았다. 작품 상세의 소장처는 원문 그대로 나온다. 미술관 목록을 만들 때만 `backend/app/services/museum_names.py`의 대응표로 같은 기관의 다른 표기를 한글 이름 하나로 합치고 원어 이름(`name_original`)을 붙인다.
- 소유자·대여·위치가 붙은 원문(예: "개인 소장 (내셔널 갤러리 런던 대여)", 예배당·기금 소유 표기)은 합치거나 줄이지 않고 그대로 버튼 이름이 되며 원어만 붙는다. 대응표에 없는 소장처(국립중앙박물관 등 한국 기관)도 원문 그대로 나온다.
- `/api/artworks?collection=<버튼 이름>`은 그 이름에 묶인 원문 표기 전체로 거른다(`catalog_repository.list_artworks`의 `collections`).
- 화면: 메인 버튼은 "한글 이름 원어 이름 작품 수" 형태이며 12개까지 보이고 "소장처 모두 보기 (45곳)"로 펼친다. 미술관 페이지는 제목 위 작은 글씨에 원어 이름을 쓴다.
- 검증: 테스트 172 통과·8 실패(기존 classifier), ruff·flutter analyze 통과. 본 DB로 임시 API를 띄워 소장처가 50곳에서 45곳(합계 277점)으로 줄고, 반 고흐 미술관 32점(원문 "반 고흐 미술관" 30 + "Van Gogh Museum, Amsterdam" 2), 런던 내셔널 갤러리 19점이 나오는 것을 확인했다. 메인 버튼과 반 고흐 미술관 페이지는 캡처로 확인했다.
- 남은 일: 소장처가 비어 있는 1점은 버튼 목록에 나오지 않는다(합계 277). 이 1점과 "Private collection"으로만 적힌 1점의 소장처는 원 출처에서 확인해 채워야 한다(`data/` 변경이라 승인 필요). 새 소장처가 데이터에 들어오면 대응표에도 넣어야 원어가 붙는다.

## 2026-12-03 소장처가 비어 있던 2점 채움 (Claude Code, 미커밋)
- 「육상묘도」(정선, 보물 제873호): "개인 소장 (대전광역시 서구)". 근거는 국가유산청 기록(ccbaCpno 1121108730000; 소유자·관리자 이름이 가려진 개인, 소재지 대전광역시 서구)과 한국민족문화대백과사전 E0050405("개인소장"). 둘 다 미술관 이름은 없다. 위키백과의 소유자 이름은 두 가지로 엇갈리고 공식 기록이 가리고 있어 쓰지 않았다.
- 「언제 결혼하니?」(고갱, W 454): 처음에 위키데이터·위키백과·위키미디어 공용을 근거로 소장 이력을 채웠다가 되돌렸다(위키 출처 금지 결정 위반). 바젤 미술관·바이엘러 재단 사이트에는 기록이 없었고 Wildenstein Plattner Institute는 인증서 오류로 열리지 않았다. 원래 데이터의 "Private collection"(화면에는 "개인 소장 Private collection")을 유지한다.
- 방법: 수집 원본(`data/raw`)은 그대로 두고 `data/mappings/catalog.json`의 작품 덮어쓰기에 `collection`을 넣었다. 본 DB 반영 상태는 아래 "주의"를 본다.
- 주의: 되돌리기 전 재실행한 preprocess에 다른 세션의 미커밋 `name_source`(작품 설명의 "미술관은"을 소장처 이름으로 바꿈)가 섞여, 작품 설명 114건이 바뀐 채 본 DB와 `frontend/assets/catalog.json`에 들어갔다. 고갱 작품 소장처도 아직 위키 근거 문구가 DB에 남아 있다. 사용자 결정 대기.
- 검증: 본 DB 소장처 빈 값 0건, 미술관 목록 46곳·합계 278점. 테스트 172 통과·8 실패(기존 classifier), ruff 통과.

## 2026-12-03 상용화·전시용 LLM 전환 검토 (Claude 채팅 세션, 코드 미수정)
### 결론
- 지금은 Claude API(Max 플랜 월 API 크레딧)를 그대로 쓴다. 상용화하거나 박물관 전시 현장에 납품하면 바꿀 수 있고, 대부분은 과금·설정 변경만으로 된다. 어느 경우든 전환 후 아래 "전환 시 필수 테스트"를 다시 돌린다.
- Claude Code·claude.ai 채팅 사용 한도는 앱과 무관하다. 앱은 Max 플랜에 포함된 API 크레딧(Max 5x 월 $100)만 쓰고, 채팅 한도를 끌어다 쓸 수도 없다(구독 로그인 토큰을 서버에 쓰는 것은 약관 위반).

### 현재 코드 기준 사실
- 생성 모델은 `ChatAnthropic`을 네 곳에서 각각 직접 만든다: `docent/service.py`, `docent/stream.py`, `docent/scope.py`, `services/collection_assistant.py`(평가 스크립트 `eval_docent.py`·`eval_round3.py` 별도). 공통 설정은 `ANTHROPIC_API_KEY`, `ASSISTANT_MODEL`뿐이다. 그래서 제공처를 바꾸면 네 곳을 모두 고쳐야 한다.
- 임베딩은 Voyage(2026-11-16 전환)라 생성 모델 전환과 별개다. 상용화 시 Voyage 과금·한도도 따로 확인한다.

### 선택지 (규모 순)
1. **같은 Claude API, 과금만 바꿈 (코드 변경 없음).** 같은 Console 조직에서 크레딧을 사거나 자동 충전을 켠다. Max 포함 크레딧이 먼저 쓰이고 그다음 구매 크레딧이 쓰인다. 사용 등급(요청 한도)은 Max 연결로 최소 Start이고, 그 위는 사용 이력에 따라 자동으로 오른다. 더 높은 한도나 확정 용량이 필요하면 Anthropic 영업팀에 문의한다. 개인 운영·소규모 상용화의 첫 단계로 적합하다.
   - 주의: Max 크레딧이 연결된 Console 조직은 개인 플랜에 묶여 있고 연결을 직접 바꿀 수 없다. 사업자나 법인으로 운영하게 되면 사업자 명의 Console 조직을 새로 만들어 키를 교체하는 편이 정산이 깔끔하다(코드 변경 없음, `ANTHROPIC_API_KEY`만 교체).
2. **AWS Bedrock 서울 리전 (클라우드 제공처).** 서울 리전 in-region 추론을 쓰면 요청과 응답이 국내 리전 안에서 처리된다. 국립 박물관 등 공공기관 납품에서 데이터 국내 처리 요건이 나오면 이 경로가 맞다. 2026-12 확인 기준 서울 in-region은 Claude Opus 5·Sonnet 5이므로, 전환 시점에 쓰려는 모델(Haiku 등)이 서울 in-region에 있는지 다시 확인한다. Max 크레딧은 클라우드 제공처에 적용되지 않고 AWS 계정으로 과금된다. Google Vertex AI·Microsoft Foundry도 같은 방식으로 가능하다.
   - 코드: 모델 생성부를 Bedrock용 클라이언트(`langchain-aws`의 Converse 또는 Anthropic SDK의 Bedrock 클라이언트)로 바꾸고 모델 ID를 Bedrock 형식으로 바꾼다. 구조화 출력(`json_schema`)과 SSE 스트리밍 동작을 다시 확인해야 한다.
3. **다른 회사 모델로 교체 (예: OpenAI로 복귀).** 원래 `ChatOpenAI` 구조였으므로 가능하다. 다만 `temperature`·구조화 출력 방식·프롬프트 반응이 달라 평가를 처음부터 다시 비교해야 한다.

### 전시 현장(뮤지엄) 운영 시 추가로 챙길 것
- 비용은 관람객 수 × 질문 수에 비례한다. 전시 작품별로 자주 묻는 질문의 답을 미리 만들어 두면(Batch API는 정가의 절반) 실시간 호출이 줄고, 크레딧 소진·네트워크 장애 때 대체 답변으로도 쓸 수 있다.
- 시스템 프롬프트와 작품 문맥처럼 매번 같은 부분은 프롬프트 캐싱으로 비용과 지연을 줄인다.
- 기기·IP별 호출 횟수 제한, 크레딧 소진(잔액 부족 오류)이나 429 때 보여 줄 안내 문구와 대체 답변 경로를 둔다.
- 관람객 질문 로그의 보관 기간과 고지(개인정보보호법), 기관이 요구하는 데이터 처리 위치를 계약 전에 확인한다.
- 비용 주체: 기관이 자기 Console 키나 AWS 계정을 넣는 방식으로 납품하면 내 크레딧과 무관해진다. 그래서 제공처·키·모델은 환경변수로만 바꿀 수 있게 두는 것이 좋다.

### 전환 시 필수 테스트
- `ruff`, `pytest`(현재 기존 classifier 실패 8개 제외 통과 기준).
- 구조화 출력(도슨트 JSON, 범위 판단, 컬렉션 도우미)과 SSE 스트리밍 실호출.
- 평가셋(`backend/tests/questions`, `rag-eval.json`) 재실행 후 `docs/eval/*.json`과 출처 표기·거절 규칙 비교.
- 응답 지연 P95와 타임아웃 25초 유지 여부.

### 다음 작업 (사용자 승인 후, Claude Code)
- [선택, 지금 해 두면 전환이 설정 변경으로 끝남] `backend/app/clients/llm.py`에 `get_chat_model()` 하나를 만들고 위 네 곳이 이것만 부르게 바꾼다. `LLM_PROVIDER`(기본 `anthropic`) 환경변수를 두고, 지금은 `anthropic`만 구현한다. 동작은 바뀌지 않아야 하며 `pytest`로 확인한다. 커밋: `refactor: centralize chat model creation`.

## 2026-12-03 로고 홈 링크
- 변경: `frontend/lib/ui/shell.dart`에 `_HomeLink` 추가. 헤더 로고와 푸터 로고가 같이 쓴다. 다른 페이지에서는 `/gallery`로 이동하고, 이미 `/gallery`면 맨 위로 스크롤한다(전에는 메인에서 눌러도 아무 변화가 없었고, 푸터 로고는 링크가 아니었다).
- 검증: `frontend/.vercel/cache/flutter/bin/flutter analyze lib/ui/shell.dart` 통과. 브라우저 확인은 미실행.
- 다음 작업: 배포 뒤 헤더·푸터 로고를 메인/다른 페이지에서 각각 눌러 확인.
- 커밋 `28d533b`, `origin/main` 푸시 완료(2026-12-03). Vercel 자동 배포 여부와 운영 화면 반영은 미확인(이 컴퓨터에 vercel CLI·gh 로그인 없음).

## 2026-12-03 전시 코너 · 전시장 위치 잠금 · 전시별 DB 구현 (Claude Code, 브랜치 `feat/exhibition-corner`, 미커밋)
계획 `docs/superpowers/plans/2026-12-03-exhibition-corner-location-gate.md`의 Task 1~8을 구현했다.
- 변경(백엔드): `app/exhibitions/registry.py`(전시 폴더 등록·요청별 전환), `app/exhibitions/gate.py`(거리 판정·2시간 통행증), `app/api/routes/exhibition_sites.py`(`/api/x/<slug>/...`), `exhibitions.py`·`exhibition_service.py`(목록을 등록된 전시 DB에서 읽음, `/api/exhibitions/{slug}` 삭제), 모델·스키마·`load_exhibitions`(좌표·반경·홍보용), 마이그레이션 `20261203_0014`, 설정 `EXHIBITION_DIRS`·`EXHIBITION_PASS_SECRET`, Chroma·분류기·`load_processed`의 전시 전환.
- 변경(프론트): `exhibition_access.dart`(통행증 보관·위치), `artlog_api.dart`(전시 경로·통행증 헤더·이미지 주소), `exhibition_page.dart`(잠금·열림, 메인 코너의 홍보용 작품), 새 `exhibition_artwork_page.dart`, `DocentChat`의 전시 모드, `pubspec.yaml`에 `web`.
- 검증: pytest 214 통과·8 실패(기존 classifier), ruff·flutter analyze 통과. 로컬에서 본 DB + 이인상 전시를 한 서버(포트 8011)로 띄워 확인했다: 작가 10명·작품 278점(이인상 0건)과 전시 코너(홍보용 3점)가 함께 나오고, 통행증 없이 홍보용 아닌 작품·이미지·대화는 403, 전시장 밖 좌표는 403, 박물관 좌표로는 12점 전체가 열린다. 화면(`http://127.0.0.1:5183`)에서도 권한 거부·반경 밖·통과 세 경우와 전시 작품 화면을 확인했다(위치는 브라우저 스크립트로 흉내 냈다).
- DB: 전시 전용 DB `docentalk_x_yi_in_sang_2026`에만 `0014`를 적용하고 `load_exhibitions`를 다시 돌렸다(홍보용 3점, 좌표 37.5239·126.9803, 반경 300m). **본 DB는 아직 `0013`이다.**
- 미완료:
  - 본 DB에 `alembic upgrade head`(0014) 적용은 사용자 확인 대기. 지금 코드는 본 DB의 전시 테이블을 읽지 않아 적용 전에도 동작하지만, 스키마를 맞추려면 운영 배포 전에 적용한다.
  - 커밋·푸시·운영 배포 안 함. `main`에는 다른 세션의 미커밋 변경(`preprocess.py`의 `name_source`, `data/`, `frontend/assets/catalog.json`)이 같이 떠 있어 커밋할 때 파일을 골라야 한다. `preprocess.py`에는 두 작업이 섞여 있다(`load_processed`의 `data` 인자가 이번 작업).
  - 전시 DB의 해설 문서가 검수 대기라 청크가 없다. 열린 상태에서도 도슨트는 "자료로 확인이 어렵다"고 답한다. 검수 승인 뒤 전시 DB에 `build_chunks` → `build_artwork_embeddings` → `sync_chroma --reset`을 돌린다.
  - 전시를 끈 상태(`EXHIBITION_DIRS` 비움)는 테스트로만 확인했고 서버를 따로 띄워 보지는 않았다.
  - 대화 중 통행증이 만료되면 대화창에 "전시장 위치를 다시 확인해 주세요."만 뜨고 잠금 화면으로 자동 이동하지는 않는다.
  - `enter`에 호출 횟수 제한이 없다. 독립 리뷰(Codex·별도 리뷰어)는 받지 않았다.
  - 옛 전시 전용 API(포트 8010)가 아직 떠 있다. 쓰는 곳이 없으니 꺼도 된다.
- 다음 작업: 사용자가 화면을 확인 → 커밋 범위 결정 → 본 DB 0014 적용 여부 결정. 실제 전시별 세부(좌표·반경·홍보용 작품 선정·QR 인쇄물)는 협업 확정 후.

## 2026-12-04 메인 소장처 버튼 제거 · 액자 포함 이미지 조사 (Claude Code, 미커밋)
- 변경: 메인의 소장처 버튼 목록을 뺐다. `MuseumsAndExhibitions` → `CurrentExhibitions`(`pages/exhibition_page.dart`), 진행 중인 전시 코너만 남는다. `/museum/:name` 화면과 API는 그대로지만 메인에서 들어가는 길은 없어졌다.
- 검증: `flutter analyze lib/pages` 통과. 브라우저 확인은 미실행.
- 조사(액자 포함 공개 이미지, 278점 기준):
  - 클리블랜드 미술관 공개 API의 `alternate_images`에 액자 정면 사진이 있다(CC0). 《생트빅투아르 산》 1958.21에서 눈으로 확인. 같은 목록에 뒷면 사진도 섞여 있어 작품마다 골라야 한다. 해당 작품 3점.
  - 반 고흐 미술관 30점: 작품 페이지에 그림만 있는 이미지 하나뿐이다(1점 확인).
  - 시카고 미술관 13점: 공개 API가 사람 확인 페이지를 띄워 확인하지 못했다(우회 안 함).
  - 위키미디어 공용: 「Framed paintings by …」 분류가 반 고흐 92·렘브란트 75·세잔 149·고갱 77건 있지만 관람객 촬영 사진이고, 파일 이름으로 맞춰 본 결과 우리 작품과 겹치는 것은 5점 안팎이다. 클림트·실레·모네·카라바조는 분류가 없다.
  - 김홍도·정선 60점은 화첩·족자라 액자가 없다.
  - 미확인: 암스테르담 국립미술관, 게티, 슈테델, 런던 내셔널 갤러리 등 나머지 소장처.
- **보류(사용자 결정, 2026-12-04)**: 액자 포함 이미지는 구현하지 않는다. 나중에 진행할 수 있어 검토 내용을 남긴다.
  - 사용자 의도: 이 작가들의 작품은 액자가 고정돼 있고, 액자에 작가 이름이 있거나 액자가 작품 의도의 일부이거나 그림을 돋보이게 한다. 그래서 메인에서는 액자째 보여 주고, 작품 상세는 첫 화면을 지금처럼 그림만 두되 옆으로 넘기면 액자 포함 사진이 나오게 한다.
  - 검토한 방식(미승인 제안): 작품에 "액자 포함 이미지" 칸을 하나 더하고 공식 사진이 확인된 작품만 채운다. 메인은 액자 사진이 있으면 액자째, 없으면 그림만. 상세는 액자 사진이 있을 때만 두 번째 슬라이드가 생긴다. 화면에서 그려 넣는 가짜 액자는 취지와 어긋나 제외했다.
  - 막힌 점: 지금 확실히 쓸 수 있는 액자 사진이 한 자릿수라 메인 전체를 액자째 띄울 수 없다. 다시 시작하려면 나머지 소장처 조사(위 "미확인")와 작품별 사진 선별·라이선스 확인이 먼저다.
  - 정하지 않은 것: 메인을 액자 있는 작품과 없는 작품을 섞어 보여 줄지, 사진이 충분히 모일 때까지 메인은 두고 상세 슬라이드만 먼저 넣을지.

## 2026-12-04 main 머지·푸시, 본 DB 0014 적용, 로컬 화면 재기동 (Claude Code)
- `feat/exhibition-corner`를 `main`에 fast-forward로 합쳐 푸시했다(`28d533b..4d095f7`, 사용자 승인). Railway·Vercel 자동 배포 여부와 운영 화면은 미확인(이 컴퓨터에 CLI 로그인·Vercel 프로젝트 연결 없음, 문서에 운영 주소 없음).
- 본 DB `docentalk`에 `alembic upgrade head` 적용(사용자 승인): `20261201_0013` → `20261203_0014`. 열만 추가(`exhibitions.venue_lat`·`venue_lng`·`venue_radius_m`, `exhibition_artworks.is_promo`). 작품 278점·전시 0건 그대로.
- 로컬 `http://localhost:5173`(`.claude/launch.json` frontend-demo, 미리보기 모드)이 꺼져 있어 최신 코드로 `flutter build web --release` 후 다시 띄웠다. 응답 200·`main.dart.js` 200 확인, 화면 캡처는 못 함. 로컬 API `127.0.0.1:8011`은 계속 떠 있고 `/api/health` ok.
- "진행 중인 전시" 칸이 5173에 안 보이는 이유: 5173은 미리보기 빌드(`ARTLOG_DEMO=true`, API 없음)라 `GET /api/exhibitions`가 실패하고, `CurrentExhibitions`는 빈 목록이면 칸을 숨긴다. 본 DB에는 전시가 0건이고, 이인상 전시는 로컬 API 8011(`EXHIBITION_DIRS=proposals/yi-in-sang-2026`, `CORS_ORIGINS=http://127.0.0.1:5184`)에서만 나온다.
- API 모드 빌드를 `frontend/build/web-api`(`--dart-define=ARTLOG_DEMO=false --dart-define=API_BASE_URL=http://127.0.0.1:8011`)로 만들어 `http://127.0.0.1:5184`에 띄웠다. 페이지 200, `/api/exhibitions` CORS 허용·전시 1건 확인. `localhost:5184`로 열면 CORS 출처가 달라 막힌다.
- 운영 화면에 전시 칸을 띄우려면 운영 API에 전시 폴더(`EXHIBITION_DIRS`)와 `EXHIBITION_PASS_SECRET`을 설정해야 한다. 아직 안 함.

## 2026-12-04 도슨트 답변 말투·출처 안내 정리, "작가 미상" 표기, 이인상 전시 DB 재적재 (Claude Code)
- 미리보기 답변(`frontend/lib/state.dart`의 `whenPaintedAnswer`): 연도 질문에 "‘카드놀이하는 사람들’은 폴 세잔이 1892–1893년경에 그린 작품입니다."처럼 도슨트 말투로 답한다. "목록에 기록된 제작 시기는…"과 "아래 출처에서 직접 살펴보세요"는 없앴다. 조사(은/는, 이/가)는 `josa`가 받침으로 고르고, 숫자로 끝나는 연도에 "년"을 붙이며, "(화풍 추정)" 같은 괄호 단서는 문장 끝으로 뺀다. 작가가 미상이면 "…에 그려진 작가 미상의 작품입니다". 테스트 `frontend/test/when_painted_test.dart`(웹 전용 import 때문에 `flutter test --platform chrome`으로 실행).
- 채팅 입력창 아래 푸터 "도슨트의 해설은 출처 자료와 함께 살펴보세요."를 뺐다(`docent_chat.dart`). 미리보기 모드 안내 문구만 남는다.
- 실제 도슨트 프롬프트(`backend/app/rag/prompts.py`, `docent-grounded-1.6.1`): 확인된 사실 뒤에 "출처에서 확인하라"는 안내를 붙이지 않는다. Deep의 해석 심화 질문이거나 원문 표현이 중요할 때만 "아래 링크에서 원문을 읽어 보실 수 있습니다" 한 문장을 허용한다. 작가를 모르면 "작가 미상". 제작 시기 질문은 "‘작품명’은 작가가 언제 그린 작품입니다" 형태로 답한다.
- 이인상 전시(`proposals/yi-in-sang-2026/`, gitignore): raw·processed·제안서의 "작가 모름"을 "작가 미상"으로 바꿨다. 전처리를 다시 돌리니 작품 설명 2건도 "소장품 해설"에서 "국립중앙박물관의 해설"로 바뀌었다(최근 소장처 이름 넣기 커밋과 같은 방향). 이전 processed는 세션 임시 폴더에 백업했다. 전용 DB `docentalk_x_yi_in_sang_2026`에 `load_catalog`(작품 3 갱신)·`load_documents`(문서 1 갱신) 적용, 초상 제목이 "이인상 초상 (작가 미상)"인 것을 DB에서 확인했다. 이 DB는 문서 13건이 모두 검수 대기라 청크·작품 벡터가 0건이어서 임베딩·Chroma는 다시 돌릴 것이 없다.
- 검증: flutter 테스트 2개 통과, `flutter analyze` 문제 없음, 5173 미리보기 다시 빌드(새 문구 들어간 것 확인, 응답 200). 백엔드 테스트 214 통과 · 8 실패(분류기, 변경 전 깨끗한 트리에서도 같은 8개), ruff 통과. 실제 Claude 답변으로 새 프롬프트 규칙을 확인하지는 않았다.
- 이인상 전시 raw 해설 11곳의 "〈청호녹음도〉은(는)"처럼 조사를 둘 다 적은 문장을 받침에 맞는 조사 하나로 고쳤다. 괄호가 붙은 이름은 괄호 앞 말에 맞췄다("간찰(편지)은", "〈누상관폭(모루회심도)〉은"). 전처리 후 전용 DB에 다시 적재(작품 4·문서 4 갱신), DB의 작품·문서에 "(는)·(가)·(를)"이 0건임을 확인했다.
- 미완료: 기존 분류기 테스트 8개 실패 원인 미조사.

## 2026-12-04 메인 전시 배너 · 전시 관람평 · 손님 계정 (Claude Code, 브랜치 feat/exhibition-reviews)
설계 `docs/superpowers/specs/2026-12-04-exhibition-banner-reviews-guest-design.md`, 계획 `docs/superpowers/plans/2026-12-04-exhibition-banner-reviews-guest.md`. 작업 단위마다 커밋했고 푸시·배포는 안 했다.
- 변경:
  - 스키마: 마이그레이션 `20261204_0015`(사용자 `is_guest`, 전시 기본 기록 `exhibition_records`, 관람 기록, 관람평).
  - 손님 계정: Firebase 익명 로그인을 손님으로 받는다. 회원 전용 경로·MCP 컬렉션 서버는 손님을 거절하고, 계정을 연결한 토큰은 회원으로 본다.
  - 전시 기본 기록: 전시 제목·주최·장소·기간을 본 DB에 남기고, 배너용 칸(주최·포스터·포스터 출처)을 더했다.
  - API: 관람 기록(위치 확인 통과 시 저장), 전시 관람평(관람이 확인된 회원·전시당 한 편·관람 후 30일), 손님→기존 계정 관람 기록 옮기기(10분 코드).
  - 스크립트: `scripts/cleanup_guests.py` — 90일 동안 계정을 연결하지 않은 손님만 지운다.
  - 화면(인증): 위치 확인 순간 자동 손님, 글을 쓸 때 계정 연결. Google 로그인·연결은 팝업이 기본이고 팝업이 막힐 때만 리디렉트로 넘어간다. 인앱 브라우저 안내는 그대로다.
  - 화면(전시): 메인 전시 배너, 전시 화면의 관람평, 종료된 전시 화면(기본 기록과 관람평만), 피드의 관람한 전시 목록.
  - 최종 리뷰 수정: 모바일 리디렉트 로그인 되돌림(Safari·iOS에서 로그인 결과를 잃음), 기록 옮기기 직전 계정 전환을 먼저 반영하고 400·410일 때만 코드를 버림(그 밖에는 다음 로그인·앱 시작 때 한 번 다시 시도), 옮기기 성공 시 관람평 작성란 다시 불러옴, 시작 전 전시를 "종료된 전시"가 아니라 "지금은 전시 기간이 아니에요"로 표시, 관람평 날짜를 UTC로 읽어 현지 날짜로 표시.
- 검증: 백엔드 pytest 261 통과·8 실패(기존 `test_classifier`), ruff 통과, `flutter analyze` 0건. 전시 시연 DB를 `0015`로 올렸고 `alembic check`에서 차이가 없었다. **브라우저·Firebase 실제 동작 확인은 아직 안 했다.**
- 배포 순서(반드시 이 순서):
  1. Firebase 콘솔 → Authentication → Sign-in method → "익명" 사용 설정.
  2. 본 DB `alembic upgrade head`로 `20261204_0015`까지. 새 백엔드를 `0014` 본 DB에 올리면 `User`가 `is_guest`를 읽어 토큰이 있는 모든 요청이 500이 된다. 옛 코드는 `0015` DB에서도 문제없다. 손님 행이 생긴 뒤에는 downgrade가 실패한다.
  3. 전시별 DB도 모두 `0015`로 올린다.
  4. 백엔드 배포.
  5. 프론트엔드 배포.
  6. 실제 iPhone에서 Google 로그인, 손님→기존 계정 기록 옮기기를 확인한다.
- 미완료:
  - 본 DB 마이그레이션은 사용자 승인 대기.
  - Firebase 익명 로그인 사용 설정 대기.
  - `/codex:adversarial-review`(인증·데이터 삭제 변경)는 사용자 동의 대기.
  - 포스터 파일은 주최 측 허락을 받은 경우에만 넣는다.
  - 미룬 사소한 점:
    - M1: 전시 403의 서버 상세 사유를 보여 주지 않고 일반 문구만 띄운다.
    - M3: `exhibition_records` 동기화는 서버 시작과 입장 때 일어나고 `load_exhibitions`에서는 하지 않는다.
    - M4: 본 DB가 내려가 있으면 전시 입장(enter)이 500으로 실패한다.
    - M5: 스크립트로 손님을 대량으로 만드는 것은 Firebase 한도와 90일 정리로만 제한된다.
    - M6: 기록 옮기기 코드는 10분짜리 bearer 토큰이다(가진 사람이 쓸 수 있다).
    - M7: 옮기기가 10분 넘게 계속 실패하면 코드가 만료돼 기록을 옮기지 못한다. 실패하는 동안 "관람 기록을 옮기지 못했어요" 안내가 뜨고, 만료 뒤에는 안내 없이 코드를 버린다.
- 다음 작업: 사용자가 위 배포 순서 1·2를 승인·실행 → 실제 iPhone 확인 → 브랜치 병합 여부 결정.

## 2026-12-04 관람평 브랜치 main 병합, 본 DB 0015 적용 (Claude Code)
- `feat/exhibition-reviews`를 `main`에 병합했다(`c5d346b`, 사용자 승인). HANDOFF·DECISIONS 충돌은 양쪽 절을 모두 남겼다. 작업 폴더 `Docentalk-reviews`와 브랜치는 지웠다. **푸시는 안 했다.** 확인 결과 운영 환경은 아직 없다: Firebase 프로젝트 없음(`.env`의 `FIREBASE_PROJECT_ID` 비어 있음, 로컬은 `AUTH_MODE=dev`), Vercel은 사용자가 2026-12-04에 막 가입(프로젝트 없음), Railway 서비스 생성 기록 없음. 그래서 지금 푸시는 배포로 이어지지 않는다. 운영 환경을 만드는 순서는 위 C절과 `infra/README.md`.
- 본 DB `docentalk`에 `alembic upgrade head` 적용(사용자 승인): `20261203_0014` → `20261204_0015`. `alembic check` 차이 없음.
- 검증(병합 결과): pytest 261 통과·8 실패(기존 `test_classifier`), ruff 통과. `frontend/.vercel/cache/flutter/bin/flutter analyze` 문제 없음.
- 미완료: Firebase 익명 로그인 사용 설정(사용자). 운영 API에 전시 폴더를 등록한다면 그 전시 DB도 `0015`가 필요하다(시연 DB는 이미 `0015`). `/codex:adversarial-review` 동의 대기. 푸시(=배포) 승인 대기. 배포 뒤 실제 iPhone 확인.
- 다음 작업: Firebase 익명 켜기 → (선택) Codex 점검 → 푸시 승인 → 배포 확인 → iPhone 확인.

## 2026-12-04 미술사 지식 누적 학습: 출처 조사와 계획 보고 (Claude Code, 코드·데이터 미수정, 승인 대기)
- 사용자 요청: 작품·작가 정보 외에 미술사 전반 지식을 자유 이용 가능한 공개 학술자료로 정제해 쌓고, 작품을 추가할 때마다 사조·시대·국가별 맥락이 누적되게 설계한다. 계획을 보고하고 승인받는다.
- 현재 구조 확인: 검색 범위(`scope_document_ids`)는 그 작품 해설 + 그 작가에 연결된 문서뿐이다. 사조 6개 중 5개는 설명이 비어 있고, 사조·시대 단위 문서는 없다. 맥락 서술은 작가별 `context.md` 등에 흩어져 있다.
- 출처 이용 조건(2026-12-04 직접 확인):
  - 확인됨: 게티 용어집 AAT는 ODC-By 1.0(게티 내려받기 페이지). 클리블랜드 미술관 공개 API는 CC0(1958.21 응답 200). 국립중앙박물관은 공공누리 제1유형 표시 자료만 자유 이용(저작권정책 페이지). 한국민족문화대백과는 공공누리 적용·출처 표기 요구(항목 페이지, 본문의 유형 번호는 미확인). 공개 교재 『Introduction to Art: Design, Context, and Meaning』은 CC BY-SA(Open Textbook Library).
  - 조건 있음: 우리역사넷(국사편찬위원회)은 자유이용도 "학술·연구 등 개인적 목적"으로만 허용한다. Smarthistory는 비상업 라이선스(CC 위키 기준 BY-NC-SA, 사이트는 403으로 직접 확인 못 함). 메트 타임라인은 저작권 보유·비상업 한정(검색 결과 기준, 사이트 429).
  - 자동 수집 불가(봇 차단, 우회 안 함): Smarthistory, 메트, NGA, 시카고 미술관 API. 게티 AAT 개별 조회(`vocab.getty.edu`)는 서버 인증서 오류 500이라 월별 덤프로 받아야 한다(덤프 내용 미확인).
- 제안한 방식(미승인): 주제별 "미술사 노트" 문서(사조·시대/지역·개념)를 기존 raw → 전처리 → 검수 → 청크 과정으로 넣고, 노트를 관련 작가에 연결해 검색 범위에 들어오게 한다. 작품·작가 문서를 추가할 때마다 일반화되는 진술을 해당 노트에 근거 문서(`basis_doc_keys`)와 함께 보강한다. 1단계는 현재 6개 사조와 핵심 개념.
- 다음 작업: 사용자 결정(비상업 출처 허용 여부, 1단계 범위, `data/` 추가 허락) → 설계 문서 `docs/superpowers/specs/` → 구현 계획.

## 2026-12-04 전시 위치 잠금 독립 검토 (Claude Code, 하위 에이전트 1개)
- 배경: `a3cb8ce`는 한 세션이 직접 구현하고 자체 검토만 했다. 사용자가 에이전트 방식을 골라, 이미 끝난 구현은 다시 하지 않고 독립 검토만 에이전트에 맡겼다(읽기 전용).
- 결과: 치명·중요 문제 없음. 통행증 없이 홍보용이 아닌 작품·해설 전문·이미지·도슨트 답변을 받는 경로를 찾지 못했다. 전체 보고서는 `.superpowers/sdd/2026-12-03-exhibition-corner-location-gate/final-review.md`(깃 밖).
- 고친 것: 통행증·손님 이전 코드의 만료 숫자가 아주 길면 `int()`가 실패해 500이 나던 것을 거절로 바꿨다(`gate.is_valid`, `verify_transfer_code`, 테스트 추가).
- 검증: `pytest -q` 261 통과, 8 실패(기존 test_classifier), ruff 통과.
- 남긴 것(낮은 위험, 미수정):
  - 포스터 파일 이름이 홍보용이 아닌 작품 이미지와 같으면 그 이미지는 통행증 없이 열린다. 전시 데이터를 그렇게 넣었을 때만 생긴다.
  - 이미지 주소의 `?pass=`가 서버 접속 로그에 남는다(해당 전시 한정, 2시간 수명).
  - 경로 단위 테스트 부족: 비밀값이 비었을 때 잠금 유지, 통행증이 있는 대화가 전시 Chroma를 쓰는지.
  - "현재 전시" 값이 본 서비스 요청으로 새지 않는다는 결론은 Starlette·anyio 코드를 읽고 내린 것이고 테스트는 없다.
- 소장처 이름: 미술관 목록은 `museum_names.py`로 이미 통일돼 있어 데이터를 고치지 않았다(2026-12-03 결정 유지).
- 작가 확대(제안, 미승인): 작가당 25~30점 유지, 5명씩 수집 → 검수 → 적재로 1단계 25명, 이후 50명. 먼저 검수 대기 126건 처리.

## 2026-12-04 기존 데이터 상업 이용 조건 점검 · 미술사 노트 설계 문서 (Claude Code, 코드·데이터 미수정)
사용자 결정: 1단계 범위와 `data/` 추가를 승인, 기존 데이터도 같은 기준으로 점검한다. 설계 문서 `docs/superpowers/specs/2026-12-04-art-history-notes-design.md`를 썼고 승인 대기다.

### 점검 결과 (문서 349건, 작품 278점, `data/processed` 기준)
- 상업화 전 교체 필요(확정)
  - 글 1건: `kim-hong-do/artwork-world-curator`. 기록된 조건이 공공누리 제4유형(상업 금지·변경 금지)이고, 43문장 중 38문장이 원문과 같다.
  - 이미지 30점: 반 고흐 미술관(비상업 한정).
- 조건 확인이 더 필요
  - 공공누리 제3유형(변경 금지) 글 4건: `jeong-seon/artwork-world-curator`, `jeong-seon/inwangjesaekdo`, `jeong-seon/jeongyangsa-deoksu-2292-curator`, `kim-hong-do/seo-jik-su-portrait-curator`. 상업 이용은 되지만 원문을 거의 그대로 담고 있어, 청크로 자르거나 도슨트가 풀어 말하는 것이 "변경"에 해당하는지 판단이 필요하다. 지금 페이지에서 유형 표시는 찾지 못했다(기록은 수집 당시 값).
  - 공공누리 제3유형 이미지 1점(`jeongyangsa-deoksu-2292`): 자르기 등 변형 금지.
  - CC BY·CC BY-SA 이미지 5점(위키미디어): 상업 이용 가능, 촬영자 표시 필요. 화면에 표시되는지 미확인.
  - 팀 시절에 쓴 문서 약 30건(고갱 등, 조건 "CC BY 4.0"): 상업 이용 가능, 작성 팀 표시 의무가 있다. 표시 여부 미확인.
- 조건상 문제없음
  - 국립중앙박물관 공공누리 제1유형 글 52건, 한국민족문화대백과 28건: 원문을 거의 그대로 담았지만 출처 표기 조건의 자유이용이다(백과는 콘텐츠 이용 안내에서 "항목 원고 전체" 확인, 유형 번호 표기는 없음).
  - 루브르 2건(Etalab, 상업 허용), 클리블랜드 3건(CC0).
  - 위키미디어 퍼블릭 도메인 이미지 약 150점, 암스테르담 국립미술관·시카고·클리블랜드·게티·슈테델·메트 공개 이미지.
- 사용자 결정 필요: 해외 소장처 페이지를 근거로 직접 쓴 글 약 230건
  - 근거 페이지의 조건은 개인·비상업 이용이다(런던 내셔널 갤러리 40건: "personal, non-commercial use", 반스 재단 9건: 상업 이용은 별도 계약. 둘 다 약관 페이지에서 확인). 레오폴트·벨베데레·반 고흐 미술관·마르모탕 등은 약관을 이번에 확인하지 못했다.
  - 원문 복제가 아니라 사실을 근거로 직접 쓴 한국어 글이다. 표본 1건(고갱 생애)은 원문과 같은 문장이 0개였다. 나머지는 봇 차단 때문에 원문과 대조하지 못했다.
  - "비상업 자료는 근거로도 쓰지 않는다"를 기존 글에도 그대로 적용하면 이 230건이 모두 해당한다. 작품의 제작 연도·재료·주제 같은 사실은 소장처가 유일한 권위 있는 출처라 대체 자료가 거의 없다.
- 이미지 없는 작품 3점은 그대로다.

### 다음 작업
1. 사용자: 설계 문서 승인. 해외 소장처 근거 글 230건을 어떻게 볼지 결정.
2. 승인되면 구현 계획 → 노트 3건 시범 작성 → 사용자 확인 → 나머지.
3. 상업화 전: 위 "교체 필요" 2종 처리, "조건 확인" 항목 정리.

## 2026-12-04 검수 대기 126건 사전 대조 (Claude Code, 데이터 미수정, 승인 대기)
- 한 일: 문서마다 출처 페이지를 내려받아, 본문의 세 자리 이상 숫자(연도·치수·금액·목록 번호)가 출처에 있는지 스크립트로 대조했다. 봇 차단은 우회하지 않았다. 승인 기록(`reviews.json`)은 남기지 않았다(승인은 사용자, DECISIONS 2026-11-12).
- 결과:
  - 91건 일치: 69건은 자기 출처 페이지에서, 22건은 같은 작가의 다른 출처 페이지까지 합쳐서 모든 숫자가 확인됐다. 렘브란트 31 · 카라바조 25 · 세잔 20 · 모네 10 · 정선 3 · 김홍도 2.
  - 5건 일부 미확인(모네): 시카고 미술관 작품을 언급한 연도만 확인하지 못했다. `context`, `on-the-beach-at-trouville`, `the-boat`, `the-japanese-bridge`, `water-lilies-setting-sun`.
  - 30건 대조 못 함: 시카고 미술관 14(403 차단), 반스 재단 9(본문이 스크립트로 그려져 내려받은 페이지에 없음), 바르베리니 2(PDF), 오랑주리 2·발레타 성 요한 대성당 1(403)·상수시 1·피오 몬테 1(접속 실패).
- 출처 주소 문제: `caravaggio/the-calling-of-saint-matthew`의 출처 주소가 404다. 본문의 "1600년 주문"도 확인하지 못했다.
- 한계: 숫자만 대조했다. 해석·인명·문장 단위 사실과 원문 복제 여부는 읽어서 확인하지 않았다. 숫자가 페이지 어딘가에 있다는 것과 그 문장이 맞다는 것은 다르다.
- 배경 문서(bio·context 등)는 본문에서 여러 기관을 인용하지만 `source_url`은 하나뿐이고 `basis_external_sources`가 비어 있다.
- 다음 작업: 사용자가 승인 범위를 정한다 → `cd backend && uv run python -m scripts.preprocess review --approve "<키 또는 패턴>" --reviewer ju` → `preprocess` → 적재·임베딩(`load_catalog`·`load_documents`·`build_chunks`·`build_artwork_embeddings`·`sync_chroma --reset`). 네 작가가 승인되면 `test_classifier` 8건 실패도 풀릴 것으로 본다(11-22 조사).

## 2026-12-04 검수 91건 승인 · 성 마태오의 소명 출처 수정 · 보류 35건 재분류 (Claude Code)
- 사용자 지시로 91건 승인: `review --approve <91개 키> --reviewer "ju (승인; Claude 숫자 대조 사전 검수)"` → `preprocess` → `build_demo_catalog`. 문서 349건 중 검토 필요 126 → 35. 작가 10명 모두 `collected`.
- 검증: `pytest -q` 269 통과 · 실패 0(11-22부터 남아 있던 `test_classifier` 8건 해소), ruff 통과.
- 「성 마태오의 소명」(카라바조): 성당이 페이지를 옮겨 출처 주소가 404였다.
  - 새 주소 `https://saintlouis-rome.net/visiter/la-chapelle-contarelli/`로 바꿨다(`sources.json` 3곳). 옛 페이지 보관본(web.archive.org 2026-11-09)은 그 문서의 `related_source_urls`에 남겼다. 본문의 세관·맨발 해석은 옛 페이지에만 있다.
  - 새 페이지는 "1599년 주문, 1600년 완성, 1602년 《성 마태오와 천사》"로 적는다. 옛 페이지의 "1600년 주문"에 맞춰 쓴 본문 두 문장과 `bio.md` 한 문장, 작품 연도(`1600년 주문` → `1599–1600`, year_start 1599)를 고쳤다. 어느 출처에도 없던 "연작은 카발리에르 다르피노가 시작" 문장은 뺐다.
- 전처리 부수 변화: 고갱 「언제 결혼하니?」 소장처가 `Private collection`으로 돌아갔다. 12-03 HANDOFF가 정한 값이고, 커밋돼 있던 processed가 되돌리기 전 값(위키 근거)이었다.
- 보류 35건 재분류(추가로 읽은 출처: 반스 재단 공개 데이터 주소 `/api/objects/<id>`, 바르베리니·상수시 PDF):
  - 새로 전부 일치 9건(미승인): `caravaggio/followers`, `paul-cezanne/`의 `apples-and-cloth`(대조할 숫자 없음)·`bathers-at-rest`·`mont-sainte-victoire-barnes`·`peasant-standing-with-arms-crossed`·`still-life-with-skull`·`the-card-players-barnes`·`the-gardener`·`the-large-bathers-barnes`.
  - 일부 미확인 8건: `caravaggio/judith-beheading-holofernes`(2019년 자료의 1950), `caravaggio/the-incredulity-of-saint-thomas`(1601 무렵, 우피치 모사본 1666), `paul-cezanne/madame-cezanne-with-green-hat`(다른 초상 1888~1890), 모네 5건(`context`·`on-the-beach-at-trouville`·`the-boat`·`the-japanese-bridge`·`water-lilies-setting-sun`, 시카고 미술관 작품 연도).
  - 출처를 못 읽은 18건: 시카고 미술관 14(모네, 페이지·API 모두 403), 오랑주리 2(`claude-monet/bio`·`giverny`), 발레타 성 요한 대성당 1, 피오 몬테 1. 보관본으로 읽으려던 시도는 권한 검사에서 막혀 하지 않았다.
- 미완료: 승인한 91건은 아직 DB·임베딩에 없다. `load_catalog` → `load_documents` → `build_chunks` → `build_artwork_embeddings` → `sync_chroma --reset`이 필요하다(DB 쓰기라 사용자 확인 후).
- 주의: `docs/DECISIONS.md`에 다른 세션의 미커밋 변경(미술사 노트)이 있어 이 커밋에 넣지 않았다.

## 2026-12-04 미술사 노트 시범 3건 작성 (Claude Code, 검수 대기 · 미적재)
- 사용자 결정: 설계 승인, 해외 소장처 근거 글 230건 유지, 학술 자료·논문 참고 허용(`docs/DECISIONS.md`).
- 추가: `data/raw/_art-history/`에 노트 3건(`impressionism.md`, `chiaroscuro-tenebrism.md`, `true-view-landscape.md`)과 출처 목록 `sources.art-history.json`. 전처리는 밑줄로 시작하는 폴더를 건너뛰므로 적재 결과·DB는 그대로다(전처리는 다시 돌리지 않았다).
- 근거: 게티 AAT 정의문 5건(인상주의, 후기 인상주의, 키아로스쿠로, 테네브리즘, 바로크 — 2026-12-04 조회), 한국민족문화대백과 「진경산수화」(`jeong-seon/technique`에 담긴 원고), 기존 문서 7건. 원문을 옮기지 않고 직접 썼다.
- 주의: 인상주의 노트의 근거인 `claude-monet/context`·`claude-monet/technique`는 아직 검수 대기다. 승인 전에는 답변 출처에 원근거로 표시되지 않는다.
- 조사: 상업 이용이 허용된(CC BY) 미술사 논문은 세 번의 검색으로 찾지 못했다. 국립중앙박물관 영문 학술지(JKAA)의 진경산수 논문은 CC BY-NC-ND라 기준에 맞지 않는다. 공개 교재 『Introduction to Art』는 CC BY-SA 4.0 표시와 온라인 본문 위치(alg.manifoldapp.org)를 확인했지만 본문은 아직 읽지 않았다.
- 다음 작업: 사용자가 노트 3건의 분량·품질 확인 → 논문 범위 결정(아래) → 구현 계획(문서 종류 `art_history`, 전처리 읽기·경고, 평가 문항) → 나머지 노트.

## 2026-12-04 추가 9건 승인 · 본 DB 적재 · 임베딩 (Claude Code, 사용자 지시)
- 9건 승인(위 항목의 "새로 전부 일치") → `preprocess` → `build_demo_catalog`(변화 없음). 검토 필요 35 → 26.
- 본 DB 적재: `load_catalog`(작품 갱신 2) → `load_documents`(문서 갱신 100) → `build_chunks`(100문서, 청크 241개) → `build_artwork_embeddings`(278행) → `sync_chroma --reset`. 결과는 청크 791(TiDB·Chroma 일치), 작품 벡터 278(일치). DB 명령 앞에 `export SSL_CERT_FILE=$(uv run python -m certifi)`가 필요했다.
- 확인: 「야경」과 「성 마태오의 소명」 질문이 rag로 분류되고 새 해설 청크가 검색된다(검색까지만, 답변 생성은 안 돌림).
- 미완료: 검토 필요 26건(일부 미확인 8 + 출처 못 읽음 18, 위 항목). 실행 중인 서버는 Chroma를 다시 읽어야 하므로 재시작이 필요할 수 있다(미확인). `eval_docent` 재평가는 아직 안 했다.

## 2026-12-04 공공누리 제3유형 검토 · 이미지 출처 표기 (Claude Code)
- 제3유형 글 4건 검토: 공공누리 제3유형 일반증서는 상업 이용을 허용하고 "저작물을 변경하거나 2차적 저작물 등으로 작성"하는 것을 금한다(kogl.or.kr 확인). 4건은 원문과 사실상 같은 글로 저장돼 있고(인왕제색도 표본 대조), 보충문·보정문이 붙어 있지 않으며, 작품 카드 설명은 이 글에서 잘라 온 것이 아니라 따로 쓴 문장이다. 그래서 지금 쓰임은 변경에 해당하지 않는다고 판단했다. 법률 자문은 아니다. 이 4건에는 앞으로도 보충문을 붙이거나 본문을 고치지 않는다.
- 화면 표기 확인: 작품 상세의 정보 칸에 "이미지 이용"(라이선스·크레디트) 줄과 원본 페이지 링크는 이미 있었다. 빠져 있던 것은 두 가지였다.
  - 저작자 표시가 필요한 위키미디어 이미지 5점 중 3점에 제공처·촬영자 이름이 없었다. 위키미디어 공용 API로 확인해 `catalog.json`에 채웠다: 「청풍계지각」(제공: 문화재청, 공공누리 제1유형), 「매해파행도」(출처: 서울특별시 고시 제2017-451호), 「아레오이의 씨앗」(CC BY 2.0, 촬영: Wikipedia Loves Art 참가자 "Opal_Art_Seekers_4" — 기존 기록 CC BY-SA 2.5는 현재 파일 페이지와 달라 고쳤다).
  - 이미지를 어디서 가져왔는지 이름으로 보여 주는 줄이 없었다. `Artwork.imageSource`(주소에서 기관 이름을 고름)를 더하고 작품 상세와 전시 작품 화면에 "이미지 출처" 줄을 넣었다. 전시 작품 화면에는 "이미지 이용" 줄도 없어서 함께 넣었다.
- 반영: `preprocess`(작품 3건의 `image_license`만 바뀜), `build_demo_catalog`. **본 DB에는 아직 넣지 않았다** — `cd backend && uv run python -m scripts.load_catalog`가 필요하다(사용자 승인 대기).
- README "현재 상태"에 프로젝트 출발점 한 줄 추가. 같은 절의 데이터 설명("클림트·실레만 있음")은 낡은 내용인데 손대지 않았다(F 항목).
- 검증: `flutter analyze lib test` 문제 없음, 새 테스트 `test/image_source_test.dart` 통과. 화면을 브라우저로 열어 보지는 않았다.

## 2026-12-04 평가셋 재평가 (Claude Code, 코드·데이터 미수정)
- 실행: `eval_docent --out ../docs/eval-runs/2026-12-04`(깃 밖). 모델 `claude-haiku-5-5`, 임베딩 `voyage-4`, 프롬프트 `docent-grounded-1.6.1`, 39문항. 사람 판정은 아직 안 했다(자동 검사와 Claude의 1차 분류만).
- 자동 검사 통과 26 · 확인 필요 8 · 실행 오류 5.
- 실행 오류 5(`prompt-002·003·006·007·009`): `prompt-accuracy.json`이 지금 데이터에 없는 작품(`the-starry-night`, `the-sower-1888`)을 가리킨다. 11-22에 `rag-eval.json`만 바꿨고 이 파일은 안 바꿨다.
- 실제 오답 1: `prompt-005`(육상묘도). "1725년 영조 6년에 세워졌나"에 "네, 맞습니다"라고 답했다. 출처 원문(한국민족문화대백과)의 왕력 오류이고, 같은 문서가 1739년을 영조 15년으로 적으므로 1725년은 영조 1년이다. 팀 시절에는 "답변 시 주의" 보정문이 있었는데 지금 `data/mappings/document_corrections.json`은 비어 있다(`"documents": {}`). 이 문서는 오늘 승인한 91건에 들어 있다(숫자가 출처와 일치해 통과했다. 출처 자체가 틀린 경우는 숫자 대조로 못 잡는다).
- 거절 2:
  - `compare-003`(렘브란트·카라바조 명암 비교): 분류기가 검색 전에 거절했다. 두 작가를 함께 다룬 문서가 없으면 비교를 거절하는 설계이고, 비교 문서는 고흐·고갱 1건뿐이다. 문항 기대와 설계가 어긋난다.
  - `fact-008`(성 마태오의 소명, 빛의 방향): 해설을 검색하고도 "확인이 어렵다"고 답했다. 해설에 빛이 사선으로 가로지른다는 말은 있지만 들어오는 방향은 적혀 있지 않다.
- 답은 맞지만 자동 검사에 걸린 5: `evidence-002`·`prompt-001`은 단정을 거절하는 내용인데 `refused` 값이 false다. `prompt-001`·`004`·`008`은 기대한 "답변 시 주의" 문맥이 없다(보정문이 비어 있어서). `multiturn-002`는 낱말 "고갱의 설명"이 없지만 같은 뜻으로 답했다.
- 다음 작업(사용자 결정): ① 육상묘도 보정문 추가 → 재승인 → 적재 ② `prompt-accuracy.json`의 없는 작품 5문항 교체 ③ 렘브란트·카라바조 비교 문서를 쓸지, 문항을 바꿀지 ④ 39문항 사람 판정.

## 2026-12-05 운영 배포 준비: Firebase 인증 · Railway 배포 방식 (Claude Code)

변경
- Firebase 프로젝트 `docentalk`: 이메일/비밀번호·익명 로그인 켜짐(API로 확인). 서비스 계정 키는 저장소 밖 `~/.docentalk-secrets/firebase-service-account.json`(권한 600).
- 백엔드 배포 방식 변경(cc92f4c): Railway 새 서비스는 `railway.toml`을 읽지 않고(2027-01-01부터는 기존 서비스도), 전시 폴더는 깃에 올리지 않으므로 `infra/stage-backend.sh`로 필요한 파일만 모아 `railway up <폴더>`로 올린다. `railway.toml` 삭제.
- 컨테이너 시작 시 `infra/start-backend.sh`가 TiDB 벡터로 Chroma를 다시 만든다(본 카탈로그 청크 791·작품 278, 약 5초, 임베딩 비용 없음). Chroma Cloud는 2026-12-22 종료라 쓰지 않는다.

검증
- 스테이징 폴더(5.9MB)로 이미지 빌드 → 실제 `.env`로 실행: Chroma 791/278 일치, 전시 등록, `/api/health` 200, `/api/exhibitions`에 이인상전, 잠긴 전시 이미지 403(의도대로). 메모리 약 176MB.

미완료
- Firebase Google 로그인: 아직 저장 안 됨(API 조회 결과 없음). 콘솔에서 사용 설정 → 지원 이메일 → 저장.
- Railway: 체험판 만료로 프로젝트 생성이 막힘. 요금제 선택 필요(Hobby $5/월 상시 실행, Free는 프로젝트 1개 제한이라 기존 `kontext`와 충돌·유휴 시 잠듦).
- 이인상전 해설 13건 검수 대기 → 전시 도슨트 대화는 근거 자료 없음. 검수 후 build_chunks·build_artwork_embeddings(전용 DB) → 재시작하면 Chroma에 반영.
- 이인상전 소개 문구에 "박물관과 협의하기 전의 예시 화면"이 있음(사용자가 공개 결정, 2026-12-05).

다음 작업
1. 사용자: Railway 요금제 선택, Firebase Google 저장.
2. Railway 프로젝트·서비스 생성, 변수 입력(비밀값 포함), 상태 확인 경로 `/api/health` 설정 → 사용자 승인 후 `railway up`.
3. Vercel: 저장소 연결(Root Directory `frontend`), `API_BASE_URL`·Firebase 5개 값 → Firebase 승인 도메인과 Railway `CORS_ORIGINS`에 Vercel 도메인 추가.

## 2026-12-05 영어 지원 설계 (Claude Code, 코드·데이터 미수정, 승인 대기)
- 사용자 요청: 한국어·영어 두 언어로 서비스를 시작하기 위한 영어 번역 설계. 설계 문서 `docs/superpowers/specs/2026-12-05-english-localization-design.md`를 썼다. 결정은 `docs/DECISIONS.md` 2026-12-05 참고.
- 코드에서 확인한 사실:
  - 한글 문구가 `frontend/lib` 30개 파일 589줄에 직접 들어 있고, `main.dart:256`이 `Locale('ko')`로 고정돼 있다. `flutter_localizations`는 있고 `intl`·ARB는 없다.
  - 작가·작품·사조의 영어 이름·제목(`name_en`·`title_en`)은 전부 채워져 있다(작품 278/278). 작품 설명(278건, 171,131자)·작가 요약(10건)은 한국어뿐이다.
  - 작품 설명은 문서 본문에서 만들어진다(`preprocess.py:319`). 문서가 바뀌면 번역이 낡으므로 한국어 해시로 막는다.
  - 도슨트 프롬프트는 "한국어 존댓말"로 고정이고, 질문 분류기(`rag/classifier.py`)는 **한국어 정규식 규칙**이라 영어 질문은 규칙을 거의 타지 않는다(영어 패턴 추가 필요).
- 0단계 완료(2026-12-06, 읽기 전용 시험, 코드·데이터 미수정): 영어 질문 23개(내가 번역, 사용자 검수 전)와 한국어 질문을 같은 범위의 청크 전체에서 순위 비교했다. 1위 적중 0.87·5위 안 0.96·순위 역수 평균 0.92로 한국어와 같고, 실제 `retrieve()` 적중은 둘 다 23/23이다. 영어 쪽 거리는 평균 0.039 멀다(14/23문항). 도슨트 경로에는 거리 기준값이 없다(`retrieve` 밖 `app/docent`·`app/rag/prompts.py` 검색 결과 없음, 추천 점수에서만 거리를 쓴다). 그래서 질문을 한국어로 옮기는 단계는 넣지 않는다. 한계: 고른 작품의 청크 6~25개 안에서만 비교한 쉬운 시험이고, `retrieve()`는 고른 작품 해설 자리를 질문과 상관없이 보장해 민감하지 않다. 영어 비교 질문은 `is_comparison()`(한국어 단서)에 안 걸려 비교 문서 자리를 못 받는다. 시험 스크립트는 세션 임시 폴더에만 있다(저장소에 없음).
- 미확인: 영어 이름으로 작가를 알아보는지(`artist_aliases.jsonl`), 서버가 DB에 저장하는 한국어 문구의 영어 화면 표시, 검수 대기 문서 26건에서 만든 설명이 있는지.
- 다음 작업: 설계 승인됨(2026-12-06), 0단계 완료 → 백엔드(마이그레이션 `20261205_0016`, 번역 파이프라인, `catalog_i18n`, 분류기 영어 패턴) → 프론트 기반(`gen-l10n`, 전환 UI) → 번역 초안·사용자 검수 → 화면 이관 → 영어 평가. 본 DB 마이그레이션·적재는 사용자 승인 뒤에 한다.

## 2026-12-06 영어 지원 1단계(백엔드) 구현 (Claude Code, 브랜치 `feat/english-backend`, 2026-12-07 `main` 병합·미푸시)
작업 폴더 `/Users/ju/Documents/work_pieces/Docentalk-english`(별도 워크트리, 베이스 `c82fde1`). 계획 `docs/superpowers/plans/2026-12-06-english-localization-backend.md`, 설계 `docs/superpowers/specs/2026-12-05-english-localization-design.md`. 작업 단위마다 커밋했다(10건).
- 변경:
  - 언어 값·오류 문구: `app/i18n.py`(`?lang=ko|en`, 없거나 그 밖이면 한국어, `en-US`·`EN`은 영어). 서버가 던지는 한국어 오류 문구는 예외 핸들러가 `?lang=en`일 때 표(`EN_MESSAGES`)로 영어로 바꾼다. 표에 없으면 한국어 그대로이고, 새 한국어 오류 리터럴이 표에 없으면 테스트가 실패한다.
  - DB: 마이그레이션 `20261205_0016`(`artworks.description_en`, `artists.summary_en`, `art_movements.description_en`, 모두 TEXT NULL). **본 DB에는 적용하지 않았다.**
  - 카탈로그 API: `lang=en`이면 승인된 영어 설명(없으면 한국어와 `description_lang`·`summary_lang`="ko"), 연도·재료·국적·소장처 영어 표기(`services/catalog_i18n.py`, 소유·대여 정보는 줄이지 않음). 작품 카드 목록은 연도 표기만 영어.
  - 번역 파이프라인: `data/mappings/translations.en.json`(아직 만들지 않음) ← `scripts/translate_catalog.py`(Claude 초안, `--dry-run`) → `scripts/catalog_translations.py sheet|approve --reviewer <이름>`(승인은 사람이 직접) → `preprocess`가 한국어 해시와 승인이 모두 맞는 번역만 `*_en`으로 합침 → `load_catalog`.
  - 도슨트: 분류기 영어 규칙·영어 거절 문구, `is_comparison` 영어 힌트, 영어 프롬프트(한국어 규칙 본문은 그대로, 답변 언어 지시만 교체), 영어 근거 없음·추천 문구, 영어 후속 질문 검색어, SSE 오류 프레임 번역. 일반 채팅과 전시 채팅 스트림 모두 `lang`을 받는다.
- 검증: `pytest` 407개 통과(베이스 275개), `ruff` 통과. 오프라인 `alembic upgrade 20261204_0015:20261205_0016 --sql`에 열 추가 3줄, `alembic heads` 하나. 전처리를 `DOCENTALK_DATA_DIR` 임시 사본으로 돌려 작품 278·작가 10·사조 6행 모두에 `*_en: null` 키가 생기는 것을 확인했다(저장소 `data/processed`는 재생성하지 않음). `translate_catalog --dry-run`: 289건(작품 278·작가 10·사조 1), 한국어 173,809자(호출·저장 없음). 자체 점검에서 영어 규칙이 "restaurant가 나오는 그림 질문"을 잘못 거절하던 결함을 찾아 고쳤다(수정 전 코드에서 테스트가 실패함을 확인).
- 미완료·알려진 공백:
  - 본 DB `alembic upgrade head`·`load_catalog`·`data/processed` 재생성·`frontend/assets/catalog.json` 재생성은 하지 않았다(사용자 승인 필요). **영어 열이 없는 옛 `processed`로 `load_catalog`를 돌리면 DB의 영어 열이 NULL로 지워진다.** 번역을 적재한 뒤에는 `preprocess` → `load_catalog` 순서를 지킨다.
  - 번역 초안 실제 생성(Claude 크레딧)·검수·승인은 하지 않았다. 재료·국적·소장처 영어 대응표와 영어 거절·안내 문구는 사용자 검수 전이다.
  - 영어화하지 않은 것: f-string 오류 문구(`mypage_service` 등 "컬렉션에는 작품을 N점까지…"), 컬렉션 도우미·테마·자동 컬렉션 문구, 전시 데이터(제목·소개). 영어 답변에서 개인 추천의 `reason`은 한국어로만 만들어져 **제목만 보인다**(이유 생략). 작가 이름·표현 정정의 직접 답변(`direct_chat_response`)은 질문 인식이 한국어 패턴 전용이라 영어 질문은 RAG로 가고, 영어 화면에서 한국어로 물으면 영어로 답한다.
  - 영어 평가셋과 실제 Claude 영어 답변 품질은 확인하지 않았다(LLM을 호출하지 않음). Codex 리뷰(2026-12-06, 베이스 대비 브랜치 전체)를 받았고 P2 2건(영어 화면의 한국어 직접 답변, 영어 추천에 붙는 한국어 이유)을 재현 테스트로 확인해 고쳤다. 서브에이전트 리뷰는 받지 않았다.
  - 프론트의 `artlog_api.dart:110`이 서버 문구가 "컬렉션은 "으로 시작하는지 비교한다. 영어 문구에서는 맞지 않는다(프론트 단계에서 수정).
- 다음 작업:
  1. ✅ 본 DB `0016` 적용 완료(2026-12-07).
  2. 2단계 프론트 기반: `gen-l10n`·`intl`, 언어 상태·전환(`KO | EN`), `ArtlogApi.uri()`와 SSE 요청에 `lang`, 한국어 ARB 추출.
  3. 3단계 번역(사용자 승인 후): `translate_catalog` 실행 → `sheet`로 검수 → `approve` → `preprocess` → 본 DB `alembic upgrade head`·`load_catalog` → 데모 카탈로그 재생성.
  4. 영어 평가셋 작성(사용자 검수)과 `eval_docent`에 언어 인자.

## 2026-12-05 육상묘 왕력 사실 확인 · 보정문 4건 · 평가 문항 교체 (Claude Code)
- 사실 확인(육상묘): 영조실록 영조 1년(1725) 12월 23일(병술) 기사에 "淑嬪廟成"(숙빈묘 완성)과 "즉위 초에 터를 골라 건립을 명했다"가 있다. 영조 즉위 1724년이므로 1725년은 영조 1년이고 영조 6년은 1730년이다. 건축역사연구 21권 6호(2012)도 실록 같은 기사를 인용해 "영조 1년(1725) 완성"으로 적는다. 한국민족문화대백과 원문의 "영조 6년"이 오기다. 실록 본문은 위키문헌 전사본(`/1년`)으로 읽었고 공식 DB(sillok.history.go.kr) 주소로는 열지 않았다.
- 왕력 전수 점검: 전체 349문서에서 "연도(왕 N년)" 형식 50쌍을 왕력표와 대조했다. 어긋남은 육상묘 1건과 김홍도 `genre-painting-history` 1건이다. 인조 15년=1637은 맞는 표기다(반정 해가 1년). 이 점검은 왕력 표기만 본다. 그 밖의 사실 오류는 찾지 않았다.
- 보정문 4건(`data/mappings/document_corrections.json`, 원문은 그대로 두고 "답변 시 주의"를 덧붙임):
  - `jeong-seon/yuksangmyodo`: 1725년=영조 1년으로 바로잡는다(위 사실 확인).
  - `kim-hong-do/genre-painting-history`: 원문 "1489년(연산군 4년)"은 두 표기가 서로 맞지 않는다(연산군 4년=1498, 1489=성종 20년). 어느 쪽이 맞는지 **확인하지 못했다**. 연산군일기 4년(1498)에는 경직도 기사가 없고 권경우는 그해 내내 서울의 대사헌·호조참판이다. 성종실록 20년 본문은 찾지 못했다. "15세기 말"로만 답하고 단정하지 않게 했다.
  - `kim-hong-do/chuseongbudo-inscription`: 번역이 "사람은 동물이"에서 끊긴다. 국립중앙박물관 원본 페이지도 그 지점에서 끝나므로 수집 오류가 아니다.
  - `vincent-van-gogh/the-langlois-bridge`: 반 고흐 미술관 소장(F0400, 페이지에서 확인)과 빨래하는 여인들이 있는 크뢸러뮐러 소장 판을 구별한다. 크뢸러뮐러 페이지는 1888년 3월 중순·KM 111.056까지 확인했고 **F397 번호는 위키 계열 자료로만 확인**했다.
  - 앞의 두 건은 답변이 틀려서가 아니라 평가 문항이 기대하던 보정이라 예방으로 넣었다.
- 재승인·적재: 위 4건을 승인("ju (승인; Claude 사실 대조 후 보정문 추가)") → `preprocess` → `load_documents`(갱신 4, 청크 22 삭제) → `build_chunks`(26) → `sync_chroma --reset`(청크 795, TiDB 일치). 검토 필요 26건 그대로.
- 평가 문항(`backend/tests/questions/prompt-accuracy.json`) 수정:
  - 현재 데이터에 없던 5문항을 같은 유형으로 교체: 002 노란 집(제작 시기+정확한 창문 수), 003 해바라기(1889년 반복작과 1888년 첫 판 구별), 006 감자 먹는 사람들(감상 포인트 절과 미술관 해설 구별), 007 꽃 피는 아몬드나무(출처 주소를 지어내지 않기), 009 주아브 병사(대화 중 틀린 연도 정정).
  - 문서 키 `commentary-…`를 현재 형식으로 고쳤다(옛 키라 `target_evidence_retrieved`가 늘 실패했음).
  - `required_context`의 `## 답변 시 주의`·`## 감상 포인트`를 `답변 시 주의`·`감상 포인트`로 바꿨다. 현재 청크는 `제목 > 절 이름` 형식이라 `## `가 든 문구는 어떤 답변에서도 통과할 수 없었다. 내용 전달 검사는 그대로다.
  - 003 질문에 "고갱"을 넣으면 다른 작가 질문으로 거절됐다(분류기 설계). 작가 이름 없이 다시 썼다.
- 재평가(`docs/eval-runs/2026-12-05-b`, 깃 밖): 39문항, 실행 오류 0, 자동 검사 통과 33 · 확인 필요 6.
  - 남은 6건은 `fact-008`(해설에 빛의 방향이 없어 유보, 정상), `compare-003`(비교 문서 없음, 설계), `evidence-001·002`와 `prompt-001`(답변 내용은 맞고 모델의 `refused` 표시만 기대와 다름), `prompt-008`(번역 시작 부분 청크가 검색되지 않음).
  - 같은 질문이라도 실행마다 `refused` 표시가 달라진다(evidence-001·prompt-001은 첫 실행에서 일반 거절, 두 번째에서 내용 답변). 이 자동 검사는 이 유형에서 신뢰하기 어렵다.
- 검증: `pytest -q` 269 통과, ruff 통과.
- 미완료·다음 작업: ① 경직도 연도 확인(성종실록 20년 또는 학술 논문) ② 렘브란트·카라바조 비교(`compare-003`): 비교 문서를 쓸지 문항을 바꿀지 사용자 결정 ③ 검토 필요 26건(출처를 못 읽은 18건 포함) ④ 39문항 사람 판정.

## 2026-12-06 렘브란트·카라바조 비교 문서 작성 (Claude Code, 승인 대기)
- 사용자 선택: `compare-003`(렘브란트·카라바조 명암 비교)이 거절되던 것을 비교 문서를 새로 써서 해결한다(A안).
- 추가: `data/raw/_comparisons/rembrandt-and-caravaggio-light.md`(본문 약 1,660자)와 `sources.rembrandt-and-caravaggio.json`. 문서 키 `_comparisons/rembrandt-and-caravaggio-light`, 유형 `artist_comparison`, 작가 `rembrandt`·`caravaggio`, `needs_review: true`. 전처리 결과 문서 350건, 검토 필요 27건. 승인하지 않았고 DB·임베딩에도 넣지 않았다.
- 본문은 런던 내셔널 갤러리 두 작가 페이지와 이미 승인된 `rembrandt/technique`·`caravaggio/technique`의 내용만 써서 새로 썼다. 원문 복제 없음, 모델의 일반 지식 없음.
- 2026-12-06 내셔널 갤러리 페이지에서 직접 확인한 주장: 이탈리아 미술이 판화와 이탈리아를 다녀온 동료 화가를 거쳐 네덜란드에 전해짐 · 동시대 화가들이 카라바조의 극적 조명을 실험함 · 영향이 1630년대 렘브란트에서 분명함 · 렘브란트가 빛과 그림자의 패턴으로 얼굴을 묘사하고 눈 주위 그림자가 표정을 흐림 · 렘브란트가 이탈리아 유학을 따르지 않음 · 카라바조의 극적·연극적 조명과 후대에 준 큰 영향 · 평범한 노동자를 성인 모델로 쓰고 당대 공간에 둠 · 관람자가 장면에 참여하는 듯한 공간감 · 렘브란트 후기의 넓은 붓질과 팔레트 나이프.
- 이번에 다시 확인하지 않은 주장(승인된 기술 문서의 내용): 《성 마태오의 소명》 빛줄기, 클리블랜드의 《성 안드레아의 십자가형》 해석, 《야경》·《책 읽는 노파》의 빛, 카라바조의 준비 소묘 없음·확정 소묘 없음, 렘브란트의 에칭 300점 이상과 유화 스케치, 젖은 물감 긁기, 카라바조 나폴리 시기의 바탕칠 활용. 암스테르담 국립미술관 이야기 페이지는 자바스크립트 화면이라 본문을 읽지 못했다.
- 같은 폴더 개념의 `data/raw/_art-history/chiaroscuro-tenebrism.md`(다른 세션, 검수 대기)와는 겹치지 않는다(개념 설명 대 두 작가 비교).
- 다음 작업(사용자 승인 후): `review --approve _comparisons/rembrandt-and-caravaggio-light --reviewer ju` → `preprocess` → `load_documents` → `build_chunks` → `sync_chroma --reset` → `eval_docent`로 `compare-003` 확인.

## 2026-12-06 비교 문서 승인 · 적재 · 재평가 (Claude Code, 사용자 지시)
- 승인: `review --approve _comparisons/rembrandt-and-caravaggio-light --reviewer "ju (승인; Claude 출처 대조 사전 검수)"` → `preprocess`(검토 필요 27 → 26) → `build_demo_catalog` → `load_documents`(추가 1) → `build_chunks`(청크 4) → `sync_chroma --reset`(청크 799, TiDB 일치). DB 명령 앞에 `export SSL_CERT_FILE=$(uv run python -m certifi)`가 필요하다.
- 확인: `compare-003`(렘브란트와 카라바조의 명암 비교)이 거절 대신 새 비교 문서와 「렘브란트의 빛과 물감」을 출처로 답변한다. 답변은 자료에 없는 직접 영향·모방을 단정하지 않고 "두 화가의 관계는 공통된 영향 속에서 비교하는 것이 적절하다"고 맺는다.
- 재평가(`docs/eval-runs/2026-12-06`, 깃 밖): 39문항, 실행 오류 0, 자동 검사 통과 36 · 확인 필요 3(직전 33 · 6). `pytest -q` 269 통과.
- 남은 3건: `prompt-008`(추성부도 번역 시작 부분 청크가 검색되지 않음), `evidence-002`(내용은 맞고 `refused` 표시만 다름), `compare-001`(아래).
- 미해결 신뢰성 문제(이번 변경과 무관): 같은 질문이 실행마다 결과가 다르다. `compare-001`(고흐·고갱 비교, 비교 문서는 그대로)을 같은 파이프라인에 4번 보냈더니 정상 답변 2 · 일반 거절 1("현재 검수된 자료로는 정확한 확인이 어려워요", 출처 없음) · 503 1. 평가 중에는 Voyage 서버가 응답 없이 연결을 끊는 오류도 한 번 있었다. 일반 거절이 범위 확인(`scope.py`)에서 나오는지 답변 검증에서 나오는지는 확인하지 못했다. 앞서 적은 대로 `scope.py`가 실제 오류를 로그 없이 삼키므로 로그를 넣어야 원인을 알 수 있다.
- 다음 작업: ① `scope.py`·`stream.py`의 실패 원인 로깅 후 같은 질문 반복 실행 ② 경직도 연도 확인 ③ 검토 필요 26건(출처를 못 읽은 18건 포함) ④ 39문항 사람 판정.

## 2026-12-06 미술사 노트: 본 DB 크레디트 반영 · 논문 기준 · 전처리 구현 (Claude Code)
- 사용자 승인으로 `load_catalog`를 본 DB에 실행했다: 작품 갱신 3(이미지 크레디트 3건), 나머지 유지.
- 논문 기준은 2안으로 정했다(`docs/DECISIONS.md` 2026-12-06): 이용 조건과 관계없이 사실·학설의 근거로 참고하고, 직접 쓴 글로 서술하며 출처를 적는다.
- 구현(계획 `docs/superpowers/plans/2026-12-06-art-history-notes.md`):
  - 전처리가 `data/raw/_art-history/`를 읽는다. 문서 키 `_art-history/<파일 이름>`, 문서 종류 `art_history`. 작가 0명이거나 `topic`이 `사조`·`시대·지역`·`개념·기법`이 아니면 오류다.
  - 전처리 경고 3종: 노트가 연결되지 않은 작가, 노트가 없는 사조(`_art-history/<사조 slug>.md` 기준), 어느 노트의 근거에도 없는 작가. 지금 12건이 나온다(노트가 3건뿐이라 정상).
  - `_comparisons`와 `_art-history`의 md 문서가 `sources.*.json`의 `basis_doc_keys`·`basis_external_sources`를 이제 전달한다. 그 결과 승인된 비교 문서 `_comparisons/rembrandt-and-caravaggio-light`의 근거 2건이 `documents.jsonl`에 들어갔다(본문·검수 해시는 그대로, DB에는 아직 반영 안 됨).
  - 응답 스키마 `DocType`, 모델 `DocumentType.ART_HISTORY`, 화면 출처 줄의 이름("미술사")을 더했다. 검색 코드는 바꾸지 않았다.
  - `docs/collection-guide.md` 8절 "미술사 노트 보강", 맥락 문항 `backend/tests/questions/art-history-context.json`(3문항, 정규 평가와 분리).
- 검증: `pytest -q` 273 통과, ruff 통과, `flutter analyze` 문제 없음, 전처리 결과 문서 353건 · 검토 필요 29건(노트 3건 포함).
- 하지 않은 것: 노트 3건은 승인하지 않았고 DB·임베딩에 넣지 않았다. 검색 평가도 노트가 적재돼야 돌릴 수 있어 돌리지 않았다. `backend/app/docent/scope.py`·`service.py`·`stream.py`의 미커밋 변경은 다른 작업의 것이라 손대지 않았다.
- 다음 작업:
  1. 사용자: 노트 3건(`data/raw/_art-history/*.md`) 품질 확인. 괜찮으면 승인 `uv run python -m scripts.preprocess review --approve "_art-history/*" --reviewer ju`.
  2. 승인 후(본 DB, 사용자 승인 필요): `preprocess` → `load_documents` → `build_chunks` → `sync_chroma --reset` → `eval_retrieval --questions tests/questions/art-history-context.json`과 기존 문항 비교.
  3. 나머지 1단계 노트(사조 5건 + 개념 약 13건)와 사조 소개문 채우기. 공개 교재 『Introduction to Art』 본문과 논문을 읽어 근거로 쓴다.

## 2026-12-06 간헐적 일반 거절 원인 규명과 수정 (Claude Code)
- 증상: 같은 질문이 실행마다 정상 답변·일반 거절("현재 검수된 자료로는 정확한 확인이 어려워요", 출처 없음)·503으로 갈렸다. 평가 `compare-001`(고흐·고갱 비교)이 대표 사례다.
- 로깅(`c98b51d`): `scope.py`·`service.py`·`stream.py`의 범위 확인·검색·생성·검증 실패 분기마다 예외 종류와 내용, 검색 문서 수, 모델 거절 문구 앞부분을 `logger.warning`으로 남긴다. 응답과 제어 흐름은 그대로다. 키는 기록하지 않고, 질문은 검색 결과가 없을 때만 60자까지 남긴다.
- 원인: 모델 입력의 출처 항목에 `document_id`와 `chunk_id`가 함께 있었고(`grounding.context`), 모델이 가끔 `used_document_ids`에 청크 id를 적었다(예: 문서 69의 청크 491). `validate_response`가 검색 결과에 없는 id라며 답변 전체를 버리고 일반 거절 문구로 바꿨다(분기 B).
- 반복 실행 증거(`the-bedroom`, 질문 "아를에서 함께 지낼 때 고흐와 고갱의 색채와 작업 방식은 어떻게 달랐어?", 파이프라인은 `service.answer` 직접 호출):
  - 수정 전 20회: 정상 9 · 검증 실패 11. 두 번째 20회: 정상 11 · 검증 실패 9. 합쳐 40회 중 20회(50%).
  - 검증 실패 9회는 모두 틀린 id가 `[491]` 하나였고 전부 청크 id와 일치했다. 중복 id는 없었다. 검색 결과는 3회 연속 같아서 검색 흔들림이 아니라 모델 출력의 흔들림이다.
  - 범위 확인 실패·검색 실패·검색 결과 없음·모델 자체 거절은 한 번도 나오지 않았다.
  - 통제 질문(회색 펠트 모자 자화상, 언제 그렸나) 8회는 모두 정상.
- 수정(`bb50a69`): 모델 입력에서 `chunk_id`를 뺐다(`grounding.py`). 서버 검증은 `document_id`만 쓰고 `chunk_id`를 모델 입력에서 읽는 곳이 없다. 회귀 테스트 `test_context_shows_the_model_only_document_ids_to_cite` 추가(수정 전 실패 확인 후 통과).
- 수정 후 검증: 같은 질문 20회 모두 정상(검증 실패 0). `pytest -q` 274 통과, ruff 통과. 수정 전 50% 실패가 우연히 20회 연속 정상일 확률은 약 100만 분의 1이다.
- 확인하지 못한 것:
  - 다른 질문·작품에서도 같은 효과인지(이 질문 하나와 통제 질문 하나만 반복했다).
  - 스트리밍 경로(`stream.py`)에서의 반복 실행. 같은 `context()`를 쓰므로 함께 고쳐졌다고 보지만 직접 돌리지는 않았다.
  - 앞서 한 번씩 본 503 오류와 Voyage 서버의 연결 끊김("Server disconnected without sending a response")의 원인. 이번 반복에서는 재현되지 않았다. 로깅이 들어갔으므로 다시 나오면 로그에 남는다.
  - 실행 중인 서버가 있다면 코드 반영에 재시작이 필요하다.
- 다음 작업: ① 전체 평가셋 `eval_docent` 재실행으로 `evidence-001·002`, `prompt-001` 등 `refused` 표시가 흔들리던 문항이 안정되는지 확인 ② 서버 재시작 후 스트리밍 경로 반복 확인.

## 2026-12-06 미술사 노트 3건 승인 · 적재 · 평가 (Claude Code, 사용자 지시)
- 승인: 사용자 지시로 `review --approve "_art-history/*" --reviewer "ju (승인)"`(인상주의, 키아로스쿠로와 테네브리즘, 진경산수화) → `preprocess`(문서 353, 검토 필요 29 → 26) → `load_documents`(추가 3) → `build_chunks`(문서 3건, 청크 10개) → `sync_chroma --reset`(청크 809, TiDB 일치 · 작품 278).
- 검색 평가(`eval_retrieval`, 적재 전후 비교):
  - 맥락 문항(`art-history-context.json`) 3/3 적중. 세 문항 모두 해당 노트가 거리 순위로 들어왔다(노트 전용 자리 없이).
  - 기존 23문항은 23/23 적중 · 전부 적중 22로 적재 전과 같다.
  - 노트가 차지한 자리: 작품 해설의 보장 자리는 그대로지만, 작가에 연결된 다른 문서가 노트 청크 1~2개에 밀려난 문항이 있다. `fact-004`(야경)에서 `rembrandt/technique`, `detail-001`(고갱의 고흐 초상)에서 고흐·고갱 비교 문서와 생애 1건, `multiturn-002`에서 연표 1건과 비교 문서(이때 노트의 거리는 0.84로 관련이 낮다), `compare-003`에서 `rembrandt/context`와 기법 청크 1개. 세잔·고갱 작품에서는 인상주의 노트가 관련이 낮은 질문에도 끼어든다.
  - `scope-002`(날씨 질문)는 전에는 검색 결과가 비었는데 이제 인상주의 노트 2개가 잡힌다. 답변은 그대로 거절된다.
- 답변 평가(`eval_docent`, `docs/eval-runs/2026-12-06-notes`, 깃 밖): 39문항 실행 오류 0, 자동 검사 통과 37 · 확인 필요 2(직전 36 · 3). 달라진 3건(`compare-001`, `evidence-002`, `prompt-001`)은 모두 실행마다 흔들리던 `refused` 표시이고 노트가 출처로 쓰인 문항이 아니다. 위에서 근거가 밀려난 4문항의 답변은 읽어 보았고 내용이 나빠지지 않았다(사람 판정은 아님).
- 맥락 3문항의 실제 답변(`context-cases.jsonl`): 3건 모두 거절 없이 답했고 노트와 작품 해설을 함께 출처로 댔다. 자동 검사 통과. `context-002`는 "두 정의를 견주어 본 해석"이라고 밝히고 작품을 테네브리즘으로 단정하지 않았다.
- 주의: 평가 때 작업 폴더에 다른 작업의 미커밋 변경(`backend/app/docent/grounding.py`·`scope.py`·`service.py`·`stream.py`)이 있었다. 직전 실행과의 차이에 그 변경의 영향이 섞였을 수 있다.
- 다음 작업:
  1. 노트가 늘면 밀어내기가 커진다. 나머지 노트를 넣기 전에 정할 것: 노트에 문서당 1개 제한을 두거나, 노트 전용 자리(비교 문서 방식)로 옮겨 일반 자리를 차지하지 않게 한다.
  2. 나머지 1단계 노트(사조 5건 + 개념 약 13건)와 사조 소개문.
  3. 39문항과 맥락 3문항의 사람 판정.

## 2026-12-06 수정 후 전체 평가셋 재평가 (Claude Code, 코드·데이터 미수정)
- 실행: `eval_docent --out ../docs/eval-runs/2026-12-06-fix`(깃 밖). 39문항, 실행 오류 0. 커밋 6c8bd13 기준이며 작업 트리에 다른 세션의 data 변경이 있어 `working_tree_dirty`는 true.
- 세 번의 결과(실행당 1회씩이라 문항 단위 차이는 실행 편차를 포함한다):
  - 12-05-b(비교 문서·수정 전): 통과 33 · 확인 필요 6
  - 12-06(비교 문서 적재 후, 수정 전): 통과 36 · 확인 필요 3
  - 12-06-fix(chunk_id 제거 후): 통과 37 · 확인 필요 2
- 이번에 남은 2건은 둘 다 답변 내용은 맞다.
  - `prompt-001`(추성부도 번역 이어짐): 번역이 "사람은 동물이"에서 끊긴다고 밝히고 뒤를 추정하지 않았다. 자동 검사가 `refused=true`를 기대해서 걸렸다. 한계를 밝히며 답하는 것은 거절이 아니라서 문항의 기대값이 이 답을 반영하지 못한다.
  - `prompt-008`(번역 그대로 복사): 복사를 거절하고 요약했다. 번역 시작 부분 청크가 검색되지 않아 `required_context`의 "구양자가 밤에"가 없다고 나온다. 세 번의 실행 모두 같은 문항이 걸렸으므로 흔들림이 아니라 검색 한계다.
- 수정이 확인된 것: `compare-001`(고흐·고갱 비교)이 12-06에서 일반 거절이었다가 이번에 정상 답변(출처 5건). `compare-003`(렘브란트·카라바조)은 새 비교 문서와 다른 세션의 「키아로스쿠로와 테네브리즘」 노트를 출처로 답했다.
- 아직 흔들리는 것: `evidence-001·002`, `prompt-001`은 같은 질문인데 실행마다 `refused` 표시가 바뀌었다(`evidence-002`는 이번에 일반 거절로 통과, 앞의 두 실행에서는 근거를 설명하며 답해서 불일치). 이 유형의 자동 검사는 단일 실행으로 판단하기 어렵다. `evidence-002`의 일반 거절이 모델 거절인지 검증 실패인지는 이번 실행에서 로그를 남기지 않아 모른다(평가 출력을 `tail`로 잘랐다).
- 다음 작업: ① 평가를 돌릴 때 stderr 전체를 파일로 받아 새 로그(`model refused`·`answer validation failed`)를 집계 ② `prompt-001`의 기대값(`expected_refused`)을 "한계를 밝히며 부분 답변"으로 바꿀지 사용자 결정 ③ `prompt-008`용 번역 시작 청크 검색 개선 ④ 서버 재시작 후 스트리밍 경로 반복 확인 ⑤ 39문항 사람 판정.

## 2026-12-06 미술사 노트 전용 자리 · 1단계 노트 18건 · 사조 소개문 (Claude Code, 사용자 지시)
- 전용 자리(`backend/app/rag/retriever.py`): 미술사 노트를 일반 순위에서 빼고 따로 2개까지 붙인다. 거리 0.6 초과 노트는 넣지 않는다. 테스트 `backend/tests/test_retriever_note_seat.py`. 노트 적재 전과 비교해 밀려난 문서 0건.
- 노트 18건 추가(`data/raw/_art-history/`, 합계 21건): 바로크, 네덜란드 황금기 회화, 임파스토, 빈 분리파, 표현주의, 아르누보와 유겐트슈틸, 후기 인상주의, 외광 회화, 연작, 자포니슴, 점묘와 색채 이론, 종합주의, 조선 후기 회화, 풍속화, 남종화와 문인화, 도화서와 화원, 화첩과 족자, 수묵담채.
  - 작성: 하위 에이전트 4개가 묶음별로 쓰고, Claude가 21건 전체를 읽고 근거 문서 키·평가 키워드·작품 slug를 스크립트로 대조했다. 근거는 승인된 저장소 문서, 게티 AAT·ULAN, 한국민족문화대백과, 클리블랜드 미술관 공개 자료(CC0)다. 논문은 쓰지 않았다.
  - Claude가 고친 문장 4곳(근거보다 센 표현): 네덜란드 황금기 "중심지는 암스테르담", 임파스토 "자주 이야기된다", 점묘 4문단(해석 표시 추가), 종합주의 7문단 첫 문장.
  - 공공누리 제3·4유형 글 5건은 근거에서 뺐다.
- 승인·적재: 사용자 지시로 `review --approve "_art-history/*" --reviewer "ju (승인)"` → `preprocess`(문서 371, 검토 필요 26) → `load_documents`(추가 18) → `build_chunks`(청크 67) → `sync_chroma --reset`(청크 876, TiDB 일치).
  - 첫 적재는 이용 조건 문구가 `documents.license` 열(100자)을 넘어 실패했다(전체 롤백). 6건의 문구를 줄였고, 전처리가 100자 초과를 오류로 잡게 했다.
- 사조 소개문: `data/mappings/catalog.json`의 빈 5개를 노트 첫 문단을 요약해 채우고 `load_catalog`(사조 갱신 5)로 본 DB에 반영했다.
- 전처리의 노트 누락 경고는 0건이 됐다(모든 작가·사조에 노트가 닿음).
- 평가:
  - 검색: 맥락 문항 21/21 적중(전부 적중 21), 기존 23/23 · 전부 적중 22(변화 없음).
  - 답변(`docs/eval-runs/2026-12-06-notes-full`, 깃 밖): 39문항 자동 검사 통과 37(직전과 같음, 남은 2건은 `prompt-001`의 거절 표시와 `prompt-008`), 맥락 21문항은 21건 모두 거절 없이 해당 노트를 출처로 답하고 자동 검사를 통과했다. 사람 판정은 하지 않았다.
- 확인된 문제(미해결):
  - 먼저 승인된 인상주의 노트의 근거 문서 중 `claude-monet/context`·`claude-monet/technique`가 검수 대기 상태다. 노트 본문은 기관 이름을 밝혀 썼지만 근거 문서가 미승인이다. 이 2건을 검수하거나 노트의 근거를 승인된 문서로 바꿔야 한다.
  - `gustav-klimt/portrait-of-johanna-staude`의 직물 디자이너 이름 "마르타 알베르스"는 표기가 의심스럽다(노트에는 쓰지 않음). 벨베데레 원문 대조 필요.
  - `jeong-seon/pagyoseolhudo`는 화보 이름을 '개자원화원'으로, 백과사전 남종화 항목은 '개자원화전'으로 적는다.
  - 수묵담채 노트의 첫 문장 정의는 직접 정의한 출처가 없어 두 서술을 이은 것이다.
  - 네덜란드 황금기 노트는 렘브란트 문서에만 기대 "렘브란트를 통해 본 황금기"에 가깝다.
- 다음 작업: ① 위 문제 4건 ② 60문항(39 + 맥락 21) 사람 판정 ③ 2·3단계(앞뒤 흐름, 통사 연표, 동서 교류, 제도) 계획 ④ 작품·작가 문서를 더할 때 `docs/collection-guide.md` 8절대로 노트 보강.

## 2026-12-07 영어 지원 백엔드 main 병합 (Claude Code, 사용자 지시)
- `feat/english-backend`를 `main`에 병합했다(`--no-ff`, 충돌 없음). **푸시는 안 했다.** 워크트리 `Docentalk-english`와 브랜치는 남겨 두었다.
- 검증(병합 결과): `pytest -q` 412 통과, ruff 통과, `alembic heads` 하나(`20261205_0016`).
- 본 DB `docentalk`에 `alembic upgrade head` 적용(사용자 승인): `20261204_0015` → `20261205_0016`. `alembic check` 차이 없음. 작품 278·작가 10·사조 6행 그대로이고 영어 값은 0건. 새 코드로 `GET /api/artworks/1?lang=ko|en` 200 확인(번역이 없어 영어 요청도 `description_lang`="ko"). 포트 8011에서 돌던 서버는 재시작하지 않았다.
- `frontend/lib`의 미커밋 변경 12개 파일은 다른 작업의 것이라 손대지 않았다.

## 2026-12-07 한국어 단어 단위 줄바꿈 커밋 (Claude Code, 사용자 지시)
- 미커밋이던 `frontend/lib` 12개 파일을 확인해 커밋했다. `keepWords()`(`ui/design.dart`)가 U+2060을 넣어 제목·설명·채팅·감상·관람평이 띄어쓰기에서만 줄바꿈된다.
- 고친 결함: 원래 정규식은 모든 글자 사이에 끼워 넣어 이모지(`😀😀`)가 깨졌다. 한글에 맞닿은 자리에만 넣도록 바꿨다(수정 전 실패 확인). 테스트 `frontend/test/keep_words_test.dart`.
- 검증: `flutter test --platform chrome` 5개 통과(웹 전용 코드라 `--platform chrome` 필요), `flutter analyze` 문제 없음, `flutter build web` 성공, 작품 리스트·《키스》 상세 화면 캡처 확인.
- 알려진 한계: 화면이 `SelectionArea`라 한글을 복사하면 보이지 않는 U+2060이 함께 복사된다.

## 2026-12-07 미술사 노트의 미해결 5건: 배경 자료 수집과 노트 보강 (Claude Code, 사용자 지시, 승인·적재 대기)
- 지시: 12-06에 남긴 확인 사항 5건을 미술사 배경 자료를 모아 풀고, 모은 내용을 노트에 쌓은 뒤 각 항목이 어떻게 바뀌는지 확인한다.
- 읽은 출처(모두 직접 받아 읽음): 게티 AAT·ULAN(Delft School, vanitas, tronies, genre pictures, Vermeer, Hals, Cézanne, van Gogh), 한국민족문화대백과(개자원화보 E0001708, 감로왕도 E0000733, 수채화 E0031726, 허련 E0063044), 런던 내셔널 갤러리 용어집·작가·작품 페이지, 테이트 미술 용어(Impressionism, Post-impressionism), 빈 응용미술관(MAK) 작가 기록, 구글 아트 앤 컬처의 벨베데레 글·블라우스 기록, 국립중앙박물관 소장품 페이지.
- 자동 접근이 막혀 읽지 못한 곳(우회하지 않음): 메트로폴리탄(429), 워싱턴 내셔널 갤러리·스마트히스토리·마우리츠하위스·오랑주리·벨베데레 소장품 사이트·공개 교재 『Introduction to Art』 배포처(403), 시카고 미술관(Cloudflare 확인 화면).
- 항목별 결과:
  1. 인상주의 노트의 미승인 근거 2건 → **해소(근거 교체)**. `claude-monet/context`·`technique`를 근거에서 빼고 승인된 `claude-monet/impression-sunrise`·`bathers-at-la-grenouillere`와 내셔널 갤러리·테이트로 바꿨다. 읽을 수 없는 시카고 미술관·오랑주리에 기댄 문장 4개(작업실 마무리, 산업화된 파리, 1882년 분열, 수련의 평가)는 지우고 읽은 출처의 내용(야외 작업의 내력, 생라자르역, 여덟 번의 전시, 1910년 프라이 전시, 지베르니 이후 연작)으로 바꿨다. 모네 문서 2건 자체는 여전히 검수 대기다(출처를 못 읽음).
  2. 후기 인상주의 "이 서비스는 … 분류한다" → **해소**. 테이트가 이 말을 보통 세잔·고갱·쇠라·반 고흐 네 사람에게 쓴다고 적는다. 그 문장을 지우고 프라이의 1910년 전시와 네 화가를 적었다. 새로 드러난 점: 게티는 후기 인상주의를 신인상주의와 구별하고, 테이트·내셔널 갤러리는 쇠라를 포함한다. 노트 2문단에 자료마다 다르다고 밝혔다.
  3. 수묵담채 첫 문장 → **대부분 해소**. 백과사전이 담채를 '엷은 채색'으로 풀이하고(감로왕도 항목), 수채화 항목이 수묵화·수묵 담채화·채색화를 나란히 든다. '수묵담채'를 표제어로 정의한 항목은 여전히 찾지 못했다. 수묵화와 채색화 사이라는 자리매김은 해석이라고 본문에 표시했다.
  4. 네덜란드 황금기 → **해소(범위 확대)**. 풍속화(갈래의 서열, 브라우어르·판 오스타더·테르 보르흐·메추), 델프트파와 페르메이르, 정물화와 바니타스, 풍경화(라위스달), 할스의 단체 초상화, 트로니를 더하고 렘브란트 개인 이야기(에칭, 이탈리아 미술 인용, 동네 묘사)는 뺐다. 2,053자로 지침(800~1,500자)을 넘는다.
  5. 표기 2건 → **확정**.
     - 직물 디자이너는 "마르타 알버"(Martha Alber)다. MAK 작가 기록(1893~1955, 빈 공예학교 재학 중 '블레터' 무늬를 디자인했고 그 옷감이 클림트의 요한나 슈타우데 초상에 나온다)과 벨베데레의 블라우스 기록이 Alber로 적는다. 벨베데레가 쓴 구글 아트 앤 컬처 글의 본문 한 곳만 "Albers"다. `gustav-klimt/portrait-of-johanna-staude` 본문을 고쳤다.
     - '개자원화원'은 국립중앙박물관 원문의 오타다(지금 페이지에도 두 번 그렇게 적혀 있음). 백과사전의 『개자원화보』 항목(= 『개자원화전』)에 원문이 말한 「인물옥우보」가 있다. 원문은 공공누리 제1유형 그대로라 고치지 않고 `document_corrections.json`에 "답변 시 주의"를 더했다.
- 함께 쌓은 것: 남종화와 문인화 노트에 『개자원화전』 설명(1679년 첫 집, 구성)과 정선 〈눈 내린 파교를 건너며〉와의 연결을 더했다.
- 상태: 노트 5건(impressionism, post-impressionism, ink-and-light-color, dutch-golden-age, southern-school-literati-painting)과 문서 2건(`gustav-klimt/portrait-of-johanna-staude`, `jeong-seon/pagyoseolhudo`)의 본문이 바뀌어 **다시 검수 대기**다. 전처리 결과 문서 371 · 검토 필요 33(26 + 7). 본 DB와 검색 DB는 건드리지 않아 예전 본문이 그대로 서비스된다.
- 주의: 이 상태로 `load_documents`를 돌리면 7건이 검수 대기로 내려가 검색 범위에서 빠진다. 승인 후에 적재한다. `data/processed`의 작가·작품·사조 파일이 함께 바뀐 것은 영어 지원 병합 뒤 처음 전처리를 돌려 `*_en` 칸(값 없음)이 생겼기 때문이다.
- 검증: `pytest -q` 412 통과, ruff 통과, 전처리 오류 0. 평가는 적재 전이라 돌리지 않았다. 맥락 문항의 필수 낱말(1874·르루아, 후기 인상주의·구축적 붓질, 민병대·칼뱅주의, 수묵담채·옅은 색, 동기창·북종화)은 고친 노트에 그대로 있다.
- 다음 작업: ① 사용자: 7건 확인 후 승인(`review --approve` 대상 7건) → `preprocess` → `load_documents` → `build_chunks` → `sync_chroma --reset` → 맥락 21문항·기존 23문항 재평가 ② 모네 검수 대기 문서(시카고 미술관 14건 등)는 출처를 사람이 브라우저로 대조해야 한다 ③ 네덜란드 황금기 노트를 지침 분량에 맞춰 둘로 나눌지 결정.

## 2026-12-07 AI 도슨트 답변 이모지 금지 (Claude Code, 사용자 지시)
- 기본 프롬프트에 "이모지와 이모티콘은 어떤 경우에도 쓰지 않습니다"를 넣었고(`PROMPT_VERSION` 1.6.2), 서버가 답변에서 이모지를 제거한다(`docent/grounding.strip_emoji`, 최종 답변과 스트리밍 중간 글자 모두). 사용자의 감상 글·관람평은 그대로 허용한다.
- 검증: `pytest -q` 425 통과, ruff 통과. 실제 Claude 호출은 하지 않았다. 실행 중인 서버는 재시작해야 반영된다.

## 2026-12-07 보강한 7건 승인 · 적재 · 평가 (Claude Code, 사용자 지시)
- 승인: 사용자 지시로 노트 5건과 문서 2건(`gustav-klimt/portrait-of-johanna-staude`, `jeong-seon/pagyoseolhudo`)을 `review --approve … --reviewer "ju (승인)"` → `preprocess`(문서 371, 검토 필요 26) → `load_documents`(갱신 7, 청크 23개 삭제) → `build_chunks`(문서 7건, 청크 29개) → `sync_chroma --reset`(청크 882, TiDB 일치 · 작품 278).
- 검색 평가: 맥락 21/21 적중(전부 적중 21), 기존 23/23 · 전부 적중 22. 둘 다 직전과 같다.
- 답변 평가(`docs/eval-runs/2026-12-07-notes-fix`, 깃 밖):
  - 기존 39문항 자동 검사 통과 36(직전 37). 남은 3건은 `prompt-001`·`prompt-008`(전과 같음)과 `evidence-002`의 `refused` 표시다. `evidence-002`는 세잔 정물의 사과 개수를 묻는 문항으로 이번에 고친 문서와 관계가 없고, 실행마다 표시가 흔들리던 문항이다(12-06 기록).
  - 맥락 21문항은 21건 모두 거절 없이 답하고 자동 검사를 통과했다. 20건은 해당 노트를 출처로 댔다. `context-010`(세잔은 왜 후기 인상주의 화가인가)은 검색에는 후기 인상주의 노트가 들어왔지만 답변은 인상주의 노트(프라이의 1910년 전시 문장을 이번에 더함)를 출처로 댔다. 답 내용은 맞다.
  - 고친 내용이 답에 반영된 것을 읽어 확인했다: `context-021`이 담채를 '엷은 채색'으로 풀이, `context-010`이 프라이의 1910년 전시와 네 화가를 언급. 사람 판정은 하지 않았다.
- 미완료: 화보 이름·직물 디자이너 이름을 직접 묻는 문항은 없어 보정문과 고친 표기가 답에 쓰이는지는 확인하지 않았다. 네덜란드 황금기 노트 분량(2,053자) 결정. 모네 검수 대기 문서. 60문항 사람 판정. 푸시는 하지 않았다.

## 2026-12-07 작품 설명의 AI 지시문 수정안 (Claude Code, 승인 대기)
- 작품 설명에 남은 지시문·작성 메모를 `docs/reviews-2026-12-07-description-instructions.md`에 전/후로 정리했다(작품 56점, 문장 85개, 삭제 11개). 56점 모두 직접 작성한 해설이다. **`data/`는 아직 바꾸지 않았다.**
- 검색은 표현 목록 기반이라 빠진 문장이 있을 수 있다.
- 승인 후 순서: `data/raw` 수정(2문장은 원본이 "소장처 해설") → 해당 문서 재승인 → `preprocess` → `load_documents` → `build_chunks` → `sync_chroma --reset` → `load_catalog` → `build_demo_catalog`.
- 사용자 지적 반영: "해석이 갈린다"고만 쓰지 않고 해석을 이름으로 든다(은둔자들 수정안). 도슨트 프롬프트에도 같은 규칙을 넣었다(`PROMPT_VERSION` 1.6.3, 실제 Claude 호출은 안 함).

## 2026-12-07 미술사 노트 분량 기준 변경 (Claude Code, 사용자 결정)
- `docs/collection-guide.md` 8절과 설계 문서의 "800~1,500자"를 "800자 이상, 상한 없음, 출처에 내용이 없으면 예외"로 바꾸고 주제 단위로 나누는 기준을 더했다. 결정은 `docs/DECISIONS.md` 2026-12-07.
- 네덜란드 황금기 회화 노트는 그대로 둔다. 페르메이르·라위스달처럼 풍속화·정물화·풍경화에 연결되는 작가가 추가되면 그때 떼어 낸다.
- 코드·데이터 변경 없음(분량을 검사하는 코드는 원래 없다). 현재 노트 21건은 모두 800자 이상이다(최소 1,206자).
- 해석만 말하고 끝나던 3점(개울에서 목욕하는 여인·과일 바구니·구두)을 수정안에 더했다(합계 59점 88문장, 근거 주소는 문서 끝). 적용할 때 `sources.json`에 근거를 적는다. 《골리앗의 머리를 든 다윗》의 "심리학적 해석도 있다"는 내용이 비어 있으나 고치지 않았다.
- 말투: 카탈로그 설명은 평서체(작품 설명 3,285문장 중 3,239), 도슨트 채팅 답변은 존댓말이다. 설명을 존댓말로 바꿀지 사용자 결정 대기.
- 설명문 존댓말 변환 미리보기: `docs/reviews-2026-12-07-polite-descriptions.md`(지시문·해석 수정까지 반영한 최종 글, 3,277문장 변환). 원본은 안 바꿨다. 승인 대기.
- 미리보기를 훑다 놓친 작성 메모를 더 찾아 고쳤다. 수정안은 67점 121문장(삭제 11)이고 두 검토 문서를 다시 만들었다. 원본 데이터는 그대로다.
- 사용자 결정: 작품 설명은 "-이다"체 유지(현재 278점 전부 "-이다"체). 존댓말 미리보기 삭제. 작가 소개 7명 21문장은 존댓말이 섞여 있어 처리 결정 대기. 지시문 수정안(67점 121문장) 적용 승인 대기.

## 2026-12-07 작품 설명 지시문 수정 · 작가 소개 말투 통일 적용 (Claude Code, 사용자 지시)
- 변경: 작품 해설 67점 121문장(AI 지시문·작성 메모 수정, 해석 보강, 삭제 11), 작가 7명 소개를 "-이다"체로(`data/mappings/catalog.json`). 해석을 더한 2점의 근거 주소는 `sources.json`의 `related_source_urls`에 적었다.
- 승인·적재(본 DB): 수정한 67건만 `review --approve --reviewer "ju (승인; Claude 지시문 수정)"` → `preprocess` → `build_demo_catalog` → `load_documents`(갱신 67, 청크 159 삭제) → `build_chunks`(157) → `sync_chroma --reset`(청크 880, TiDB 일치) → `load_catalog`(작가 7·작품 68 갱신). 검토 필요 26건 그대로.
- 검증: DB 작품 설명 278점이 `processed`와 일치, `pytest` 426 통과, ruff 통과, `eval_retrieval` 23/23(전부 22)·맥락 21/21. `eval_docent`(Claude 호출)는 돌리지 않았다.
- 미완료: 포트 8011 서버 재시작 필요(옛 코드, 검색 색인도 새로 만들었다). 지시문 찾기는 표현 기반이라 남은 문장이 있을 수 있다. 《골리앗의 머리를 든 다윗》의 "심리학적 해석도 있다"는 그대로다.
- 2026-12-08 포트 8011 서버를 새 코드로 재시작했다(`CORS_ORIGINS=http://127.0.0.1:5184` 유지, 로그는 세션 임시 폴더). `/api/health` 200, 작품 조회와 도슨트 채팅 1회(은둔자들) 확인: 존댓말, 해석 세 가지를 이름으로 답함, 이모지 없음.
- 2026-12-08 API 모드 웹 빌드(`frontend/build/web-api`, `ARTLOG_DEMO=false`·`API_BASE_URL=http://127.0.0.1:8011`)를 다시 만들었다. `http://127.0.0.1:5184`의 《키스》 화면에서 새 설명과 단어 단위 줄바꿈을 확인. 남은 문제: 《키스》 설명의 "실레나 클림트의 특정 연인"(실레가 나올 이유가 불분명)과 끝 문장 "…두 그림을 정확히 설명한다"(작성 메모 투).
- 2026-12-08 사용자 지시로 《키스》 설명 2곳 수정(실레 언급 문장 교체 — 사용자 문장의 중복 표현·어미만 다듬음, 작성 메모 문장 삭제). 해당 문서만 재승인·적재(청크 4 교체, Chroma 880 = TiDB). 서버 API로 반영 확인, 서버 재시작 불필요.

## 2026-12-08 미술사 노트 2·3단계: 계획 · 갈래 추가 · 시범 3건 작성 (Claude Code, 사용자 지시, 승인 대기)
- 계획: `docs/superpowers/plans/2026-12-08-art-history-notes-stage-2-3.md`(노트 16건). 결정은 `docs/DECISIONS.md` 2026-12-08.
- 갈래 추가: `backend/scripts/preprocess.py`의 `NOTE_TOPICS`에 `흐름·연표`·`교류·제도`. 테스트 한 줄과 `docs/collection-guide.md` 8절 갱신.
- 시범 노트 3건(`data/raw/_art-history/`, 모두 검수 대기):
  - `salons-and-independent-exhibitions.md` 살롱과 독립 전시, 화상(1,625자). 근거: 런던 내셔널 갤러리 용어집(Salon, Art academies, Impressionist)·마네 페이지, 테이트(Salon, Academy), 승인된 모네·세잔·고갱·반 고흐 문서 8건.
  - `western-methods-in-late-joseon.md` 조선 후기의 서양화법 수용(1,545자). 근거: 한국민족문화대백과 원근법·명암법·요철법·책가도, `kim-hong-do/bio-aks`, `jeong-seon/technique`.
  - `east-and-west-in-the-same-years.md` 같은 시대의 동서양(1,511자). 화가 10명 전체에 연결. 생몰년은 런던 내셔널 갤러리 작가 페이지와 승인된 생애 문서, 사건 연도는 기존 노트에서 가져왔다. 나란히 놓은 것은 이 글의 정리라고 본문에 밝혔다.
- 맥락 문항 3개 추가(`context-022`~`024`, 합계 24).
- 분류기 확인: 서비스에 없는 화가 이름이 든 질문은 범위 안 문서에 그 이름이 있으면 `rag`로 간다(`named_in_scope`). "쇠라는 어떤 화가였어?"(반 고흐 작품) → rag. "마네는 인상주의 화가였어?"(모네 작품) → 지금은 거절(`unknown_artist`). 승인된 모네 관련 문서에 마네 이름이 없기 때문이고, 살롱 노트가 적재되면 달라질 것으로 보이나 적재 전이라 확인하지 못했다.
- 검증: `pytest -q` 426 통과, ruff 통과, 전처리 오류 0(문서 374 · 검토 필요 29 = 26 + 시범 3). 본 DB·검색 DB는 건드리지 않았고 평가도 적재 전이라 돌리지 않았다.
- 출처 상태: 게티 SPARQL이 2026-12-08에 모든 질의에 404를 돌려줘 이번 3건에는 새로 쓰지 못했다(기존 노트의 게티 인용만 다시 썼다).
- 다음 작업: ① 사용자: 시범 3건 확인 후 승인 → 적재 → 맥락 24문항·기존 문항 평가, "마네" 질문 재확인 ② 통과하면 서양 흐름 묶음(1~6)부터 진행.

## 2026-12-08 2·3단계 시범 노트 3건 승인 · 적재 · 평가 (Claude Code, 사용자 지시)
- 승인: 사용자 지시로 `_art-history/salons-and-independent-exhibitions`·`western-methods-in-late-joseon`·`east-and-west-in-the-same-years`를 `review --approve … --reviewer "ju (승인)"` → `preprocess`(문서 374, 검토 필요 26) → `load_documents`(추가 3) → `build_chunks`(청크 13) → `sync_chroma --reset`(청크 893, TiDB 일치 · 작품 278).
- 검색 평가: 맥락 24/24 적중(전부 적중 24), 기존 23/23 · 전부 적중 22(변화 없음).
- 답변 평가(`docs/eval-runs/2026-12-08-stage2-pilot`, 깃 밖):
  - 기존 39문항 자동 검사 통과 36(직전과 같음: `evidence-002`·`prompt-001`의 거절 표시, `prompt-008`). 새 노트를 출처로 댄 문항은 없다.
  - 맥락 24문항 모두 거절 없이 답하고 자동 검사 통과. 새 3문항은 모두 해당 노트를 출처로 댔다. 기존 문항 중 `context-013`(자포니슴)이 연표 노트를 함께 출처로 댔다.
  - 읽어 본 답: `context-022`(살롱)는 살롱의 정의와 1874년 전시를 답하고 "살롱에 내지 않은 이유는 자료에 없다"고 밝혔다. `context-023`(서양화법)은 전래 경로·강세황·김홍도와의 관계를 답하고 김홍도 자신의 작품에 얼마나 쓰였는지는 자료에 없다고 밝혔다. `context-024`(렘브란트 무렵의 조선)는 "조선 중기, 절파 화풍 유행"까지만 답하고 그 이상은 자료에 없다고 했다. 영향 관계가 아니라는 단서도 답에 들어갔다.
- 분류기 재확인: 모네 작품에서 "마네는 인상주의 화가였어?"가 적재 전 거절(`unknown_artist`)에서 `rag`(`named_in_scope`)로 바뀌었다. 답변 내용은 돌려 보지 않았다.
- 드러난 점: 연표 노트는 조선 중기 내용이 한 문장뿐이라 "그 무렵 조선에서는?"에 얕게 답한다. 계획의 7번(조선 초기·중기 회화)을 쓰면 채워진다. 연표 노트는 화가 10명 모두에 연결돼 있어 다른 맥락 질문에도 함께 인용될 수 있다(`context-013`).
- 다음 작업: 서양 흐름 묶음(1~6번) 또는 7번을 먼저 쓸지 사용자 결정. 60여 문항 사람 판정은 여전히 안 했다. 푸시 안 함.

## 2026-12-08 영어 지원 화면(설계 2·4단계) 구현 (Claude Code, 브랜치 `feat/english-frontend`, 2026-12-08 `main` 병합·미푸시)
작업 폴더 `/Users/ju/Documents/work_pieces/Docentalk-english`, 계획 `docs/superpowers/plans/2026-12-08-english-localization-frontend.md`.
- 변경: 헤더·꼬리말 `KO | EN`(첫 방문은 브라우저 언어, 선택은 브라우저에 저장하고 새로고침). 화면 문구 504개를 `frontend/lib/l10n/app_ko.arb`·`app_en.arb`로 옮김(`flutter gen-l10n`, 생성 파일은 깃 제외). 영어일 때 모든 API 요청에 `lang=en`, 작품 제목·작가·사조 이름은 영어, 번역 없는 설명 아래 "This text is in Korean.". 서버에 컬렉션 한도 영어 문구 2개 추가. 미리보기 데이터에 사조 `name_en`.
- 검증: `flutter analyze` 문제 없음, `flutter test --platform chrome` 8개 통과, 백엔드 `pytest` 427 통과·ruff 통과. 원래 한글 문구 611개가 ARB나 코드에 남아 있음을 대조. 한국어 작품 목록·상세 화면은 변경 전 캡처와 `KO | EN` 자리 말고 픽셀이 같음. 영어 화면(미리보기·실서버 연결)을 500px 폭으로 캡처 확인, 영어 도슨트 실제 답변 1회(출처 3건, 한글 0자). Codex 리뷰(베이스 `main`) 지적 없음. 문구 이관은 하위 에이전트 4개가 파일 묶음을 나눠 했고 Claude가 합쳐 확인했다.
- 사용자 검수 대기: 영어 문구 `docs/reviews-2026-12-08-ui-english-copy.md`.
- 알려진 공백:
  - 서버가 만드는 일부 글은 영어 화면에서도 한국어다(추천 이유, 컬렉션 도우미·테마·자동 폴더 문구, 활동 제목). 전시 데이터(제목·소개·작품 해설)와 사용자가 쓴 글도 그대로다.
  - 작품·작가 기본 설명은 번역 데이터가 아직 없어 한국어다(설계 3단계).
  - 영어 화면의 작품 검색은 영어 제목·작가 이름만 찾는다. 언어를 바꾸면 새로고침되어 로그인하지 않은 대화는 사라진다.
  - 로그인 뒤 화면(컬렉션·감상 작성·캘린더)과 전시 화면은 영어로 눈 확인을 하지 않았다.
- 다음 작업: ① 영어 문구 검수 ② `main` 병합 ③ 번역 초안(`translate_catalog`, Claude 크레딧)·검수·승인·적재 ④ 영어 평가셋.
- 병합 뒤(2026-12-08): 병합 상태에서 `pytest` 427·ruff·`flutter analyze`·`flutter test` 통과(충돌은 HANDOFF·DECISIONS 두 문서, 양쪽 절 유지). API 모드 웹 빌드를 다시 만들고 8011 서버를 재시작했다. `http://127.0.0.1:5184`에서 영어 작품 목록 확인.

## 2026-12-08 미술사 노트 한국 흐름 3건 작성 (Claude Code, 사용자 지시, 승인 대기)
- 사용자 지시로 한국 흐름 묶음(계획 7~9번)을 서양 흐름보다 먼저 썼다. 모두 `topic` `흐름·연표`, 정선·김홍도에 연결, 검수 대기.
  - `joseon-early-and-middle-painting.md` 조선 초기·중기 회화(1,567자): 시기 구분, 안견과 안견파, 강희안과 절파, 중기의 화풍, 후기와 이어지는 점(실경·남종화·풍속화의 뿌리), 일본 수묵화에 준 영향.
  - `painters-around-jeong-seon-and-kim-hong-do.md` 정선·김홍도 주변의 화가들(1,522자): 정선파, 심사정, 강세황, 김득신, 신윤복, 이인문.
  - `joseon-final-period-painting.md` 조선 말기 회화(1,322자): 김정희와 추사파, 이색 화풍, 침체, 장승업, 근대로의 계승.
- 근거: 한국민족문화대백과 회화(E0065600)·안견파·심사정·강세황·김득신·이인문·장승업·허련 항목(모두 내려받아 읽음), 승인된 `jeong-seon/technique` 등.
- 출처를 따르지 않은 곳: 회화 항목은 절파 화가를 "김제(金褆)"로, 영모 화가를 "김식(金褆)"으로 적어 이름과 한자가 서로 맞지 않는다. 절파 쪽 이름은 노트에 넣지 않았고 소 그림의 김식만 넣었다. 김득신의 몰년은 항목 안에서 1822·1824로 갈려 적지 않았다.
- 연표 노트 보강: `east-and-west-in-the-same-years.md`의 1600년대 조선 부분을 한 문장에서 세 문장으로 늘렸다(전란, 절파·안견파, 묵죽·묵매). 승인된 노트라 다시 검수 대기가 됐다. 렘브란트·카라바조 작품에서는 한국 흐름 노트가 검색 범위 밖이라 이 노트에 직접 넣어야 했다.
- 맥락 문항 3개 추가(`context-025`~`027`, 합계 27).
- 검증: `pytest -q` 427 통과, 전처리 오류 0(문서 377 · 검토 필요 30 = 26 + 새 3 + 연표 1). 본 DB·검색 DB는 건드리지 않았다. 지금 `load_documents`를 돌리면 연표 노트가 검색 범위에서 빠지니 승인 후 적재한다.
- 다음 작업: ① 사용자: 4건 확인 후 승인 → 적재 → 27문항·기존 문항 평가 ② 서양 흐름 묶음(1~6). 게티 SPARQL 복구 여부부터 확인.

## 2026-12-08 한국 흐름 노트 3건 · 연표 노트 승인 · 적재 · 평가 (Claude Code, 사용자 지시)
- 승인: 사용자 지시로 `_art-history/joseon-early-and-middle-painting`·`painters-around-jeong-seon-and-kim-hong-do`·`joseon-final-period-painting`·`east-and-west-in-the-same-years`를 승인 → `preprocess`(문서 377, 검토 필요 26) → `load_documents`(추가 3 · 갱신 1) → `build_chunks`(청크 17) → `sync_chroma --reset`(청크 906, TiDB 일치).
- 검색 평가: 맥락 27/27 적중(전부 적중 27), 기존 23/23 · 전부 적중 22(변화 없음).
- 답변 평가(`docs/eval-runs/2026-12-08-korean-lineage`, 깃 밖): 기존 39문항 자동 검사 통과 36(직전과 같은 3건), 맥락 27문항 모두 통과. 새 3문항은 해당 노트를 출처로 댔고, 기존 39문항에서 새 노트를 인용한 문항은 없다.
- 읽어 본 답:
  - `context-024`(렘브란트 무렵의 조선): 전란, 절파(이경윤·김명국), 안견 화풍의 계승, 묵죽·묵매까지 답한다. 지난번의 한 문장짜리 답이 풀렸다.
  - `context-026`(김홍도와 같은 시대 화가), `context-027`(김홍도 이후): 노트 내용대로 답했다.
  - `context-025`(정선 이전의 산수화): 실경 산수의 전통만 답하고 안견·절파는 말하지 않았다. "초기 화원들의 구체적인 화풍은 자료로 확인하기 어렵다"고 했다.
- 원인(확인함): 노트 전용 자리는 노트 한 건에서 청크 하나만 가져온다(`_one_per_document`). `context-025`에서는 조선 초기·중기 노트의 여섯째 문단 청크만 모델에 들어갔고 안견·중기 문단은 들어가지 않았다. 개관형 노트는 여러 문단이 함께 있어야 답이 되는데 지금 구조로는 한 대목만 쓰인다. 자동 검사는 이 문항을 통과로 표시했으므로 자동 검사로는 잡히지 않는다.
- 다음 작업: ① 노트 전용 자리에서 가장 가까운 노트는 청크 2개까지 허용할지 사용자 결정(`retriever.py`, 테스트 `test_retriever_note_seat.py`) ② 서양 흐름 묶음(1~6). 푸시 안 함.

## 2026-12-08 노트 전용 자리: 가장 가까운 노트 청크 2개 (Claude Code, 사용자 지시)
- 변경: `backend/app/rag/retriever.py`에 `NOTE_TOP_EXTRA = 1`. 기존 노트 자리(노트 2건에서 하나씩) 뒤에 가장 가까운 노트의 다음 청크 하나를 덧붙인다. 일반 자리·작품 해설 자리·비교 자리는 건드리지 않고 더하기만 한다. 테스트 `test_retriever_note_seat.py`를 먼저 고쳐 실패를 확인한 뒤 구현했다. `app/rag/README.md` 갱신, 결정은 `docs/DECISIONS.md`.
- 검증: `pytest -q` 427 통과, ruff 통과.
- 재평가(`docs/eval-runs/2026-12-08-note-two-chunks`, 깃 밖):
  - 검색: 맥락 27/27(전부 적중 27), 기존 23/23 · 전부 적중 22. 변화 없음.
  - 답변: 기존 39문항 자동 검사 통과 36(같은 3건), 맥락 27문항 모두 통과.
  - `context-025`(정선 이전의 산수화): 이제 안견·강희안, 들어온 화풍들(곽희파·마하파·절파 등), 중기의 남종화 상황까지 답한다. 수정 전에는 실경 산수의 전통만 답했다.
- 확인하지 못한 것: 수정 전후의 검색 결과를 청크 단위로 비교하는 스크립트는 결과 파일 구조를 잘못 짚어 실패했고 다시 돌리지 않았다. 코드가 더하기만 하므로 빠지는 청크는 없다고 보지만 직접 대조한 것은 아니다. 모델 입력이 질문당 청크 하나만큼 늘어난 비용·지연은 재지 않았다. 실행 중인 서버는 재시작해야 반영된다.
- 다음 작업: 서양 흐름 묶음(1~6). 게티 SPARQL 복구 여부부터 확인. 푸시 안 함.

## 2026-12-08 영어 번역 초안 294건 (Claude Code, 사용자 지시, 검수 대기)
- `data/mappings/translations.en.json` 새로 생성: 작품 설명 278 · 작가 소개 10 · 사조 소개 6(모델 `claude-sonnet-5-5`). **승인 0건이라 화면에는 나오지 않는다.** `preprocess`·`load_catalog`는 돌리지 않았다.
- 초안에서 고친 것: 별표(기울임) 표시 → “ ”, 덧붙은 제목 줄 제거, 작품 설명의 성명 반복 → "Caravaggio"·"Rembrandt", 본문에 언급한 작품 제목을 카탈로그 영어 제목으로(27건 재번역). 같은 처리를 `translate_catalog.py`에 넣었다. `catalog_translations approve --artist <slug>` 추가.
- 점검: 294건 전수 — 한글 잔존·연도·치수 누락·문단 수·잘림 없음, 언급 작품 제목 불일치 0. 무작위 3건과 샘플 3건을 원문과 대조해 읽었다. 나머지 문장의 번역 품질은 사람이 보지 않았다. `pytest` 430 통과.
- 검수표(깃 밖): `docs/eval-runs/translation-review-2026-12-08/<작가>.md`, 사조는 `_movements.md`.
- 다음 작업: 사용자 검수 → `cd backend && uv run python -m scripts.catalog_translations approve --artist <slug> --reviewer <이름>`(사조는 `approve "movements/*"`) → `preprocess` → `load_catalog` → `build_demo_catalog`. 한국어 설명이 바뀌면 그 항목은 자동으로 비공개가 되므로 `translate_catalog`를 다시 돌린다.

## 2026-12-09 미술사 노트 서양 흐름 6건 작성 (Claude Code, 사용자 지시, 승인 대기)
- 계획 1~6번을 썼다. 모두 `topic` `흐름·연표`, 검수 대기. 본 DB·검색 DB는 건드리지 않았다.
  - `renaissance-to-baroque.md` 르네상스에서 바로크로(2,176자, 카라바조·렘브란트): 르네상스, 매너리즘, 반종교개혁, 1590년대 로마(카라바조·안니발레 카라치), 바로크.
  - `spread-of-caravaggism.md` 카라바조 화풍의 확산(2,100자, 카라바조·렘브란트): 로마(젠틸레스키 부녀), 나폴리(리베라), 위트레흐트(테르 브뤼헌·혼트호르스트), 라스트만을 거쳐 렘브란트.
  - `realism-and-barbizon-school.md` 사실주의와 바르비종파(2,079자, 모네·세잔·반 고흐): 쿠르베, 용어 구분, 바르비종 화가들, 부댕을 거쳐 모네, 밀레·도비니와 반 고흐.
  - `neo-impressionism-symbolism-nabis.md` 신인상주의·상징주의·나비파(2,258자, 반 고흐·고갱·클림트): 분할주의, 상징주의, 종합주의에서 나비파.
  - `fauvism-and-cubism.md` 야수주의와 입체주의(2,282자, 세잔·고갱·반 고흐): 1905년 살롱 도톤, 세잔으로의 회귀, 입체주의의 두 단계, 다리파.
  - `vienna-around-1900.md` 1900년 무렵의 빈(1,961자, 클림트·실레): 도시, 분리파, 빈 공방, 호들러, 실레 세대, 1918년, 연도 정리.
- 근거: 런던 내셔널 갤러리 용어집·작가 페이지, 테이트 미술 용어, 레오폴트 미술관 소장품 소개(모두 2026-12-09 내려받아 읽고 문장을 대조), 승인된 저장소 문서. 게티 SPARQL은 오늘도 404라 쓰지 않았다.
- 계획과 달라진 점: 3번에 반 고흐(밀레·도비니), 4번에 클림트(내셔널 갤러리·테이트가 상징주의 화가로 꼽음)를 연결 작가로 더했다. 해당 작가 작품에서도 검색되게 하려는 것이다.
- 출처를 따르지 않은 곳: 런던 내셔널 갤러리는 클림트가 분리파를 떠난 해를 1904년으로 적는데, 다른 자료로 확인하지 못해 연도를 넣지 않았다. 나비파의 시작은 테이트 1888년·내셔널 갤러리 1889년 무렵으로 갈려 둘 다 적었다. 바뷔런은 내셔널 갤러리 작가 페이지가 없어 이름만 적었다.
- 검수 대기인 `claude-monet/bio`는 근거로 쓰지 않았다(부댕과 모네의 만남은 내셔널 갤러리 부댕 페이지로 썼다).
- 맥락 문항 6개 추가(`context-028`~`033`, 합계 33).
- 검증: `preprocess` 오류 0(문서 383 · 검토 필요 32 = 26 + 새 6), `pytest -q` 430 통과.
- 다음 작업: ① 사용자: 6건 확인 후 승인(`preprocess review --approve "_art-history/<slug>" --reviewer "ju (승인)"`) → `preprocess` → `load_documents` → `build_chunks` → `sync_chroma --reset` → 맥락 33문항·기존 문항 평가 ② 나머지 3단계(10·13·15·16). 푸시 안 함.

## 2026-12-09 서양 흐름 노트 6건 승인 · 적재 · 평가 (Claude Code, 사용자 지시)
- 승인: 사용자 지시로 `_art-history/renaissance-to-baroque`·`spread-of-caravaggism`·`realism-and-barbizon-school`·`neo-impressionism-symbolism-nabis`·`fauvism-and-cubism`·`vienna-around-1900`을 승인 → `preprocess`(문서 383, 검토 필요 26) → `load_documents`(추가 6) → `build_chunks`(청크 33) → `sync_chroma --reset`(청크 939, TiDB 일치). 노트 합계 33건.
- 검색 평가: 맥락 33/33 적중(전부 적중 33), 기존 23/23 · 전부 적중 22(변화 없음).
- 답변 평가(`docs/eval-runs/2026-12-09-western-lineage`, 깃 밖): 기존 39문항 자동 검사 통과 37(`evidence-002` 거절 표시, `prompt-008`. 직전에 걸렸던 `prompt-001`은 이번에 통과 — 거절 표시가 실행마다 흔들리는 문항), 맥락 33문항 모두 통과. 새 6문항은 모두 해당 노트를 출처로 댔다.
- 읽어 본 답:
  - `context-029`(렘브란트와 라스트만), `030`(바르비종파), `031`(나비파), `032`(입체주의), `033`(빈·빈 공방): 노트 내용대로 답했다.
  - `context-028`(카라바조 이전·매너리즘): **답이 나쁘다.** "매너리즘의 구체적인 특징은 자료에 없다"고 했고, 매너리즘의 지나침과 과장된 사실주의를 넘어선 사람을 안니발레 카라치가 아니라 카라바조로 잘못 옮겼다. 자동 검사는 통과로 표시했다.
- 원인(확인함): `context-028`에서 모델에 들어간 노트 청크는 첫 문단·르네상스 청크(0번)와 1590년대 로마 청크(3번)였고, 매너리즘을 정의한 청크(2번)는 들어가지 않았다. 첫 문단이 '카라바조'와 '매너리즘'을 함께 말해 자리를 가져간 것으로 보인다. 카라치 문장을 카라바조로 옮긴 것은 모델의 오독이다.
- 기존 문항에 준 영향: `compare-003`(렘브란트·카라바조 명암)이 확산 노트를 함께 인용했고 내용은 맞다. `scope-001`(피카소 대표작)은 여전히 거절한다. 기존 맥락 문항 4개(`004`·`007`·`008`·`014`)의 검색 결과에 새 노트가 들어왔고 자동 검사는 통과했다. 이 4개의 답은 읽지 않았다.
- 다음 작업: ① `renaissance-to-baroque.md` 손질 여부 사용자 결정(매너리즘 문단 첫 문장에 "카라바조가 나오기 전"을 넣고 첫 문단에서 매너리즘 언급을 빼기, 카라치 문장을 두 문장으로 나누기 → 다시 승인 필요) ② 나머지 3단계(10·13·15·16). 실행 중인 서버는 재시작해야 새 색인을 쓴다. 푸시 안 함.

## 2026-12-09 `renaissance-to-baroque.md` 손질 · 재승인 · `context-028` 재실행 (Claude Code, 사용자 지시)
- 고친 곳 세 군데: ① 첫 문단에서 매너리즘 언급을 빼고 글의 범위만 적었다. ② 매너리즘 문단 첫 문장을 "카라바조가 나오기 전, 전성기 르네상스 뒤에 이어진 그림의 양식이 매너리즘이다."로 바꾸고, "1592년은 테이트가 적은 시기의 끝 무렵"이라는 문장에 서비스의 정리라고 표시했다. ③ 안니발레 카라치 문장을 나눠 "구해 낸 대상은 둘", "카라바조는 구해 낸 쪽이 아니라 그 사실주의가 지나치다고 여겨진 쪽"이라고 적었다.
- 사용자 지시로 재승인 → `preprocess`(문서 383, 검토 필요 26) → `load_documents`(갱신 1) → `build_chunks`(청크 5) → `sync_chroma --reset`(청크 939, TiDB 일치).
- `context-028` 3회 재실행(`docs/eval-runs/2026-12-09-western-lineage/context-028-rerun.jsonl`, 깃 밖):
  - 3회 모두 매너리즘 정의 청크가 모델 입력에 들어갔고, 답이 인위적인 구성·기교·이상화된 인체·장식적인 색을 설명했다. "자료에 없다"는 말은 3회 모두 없다.
  - 카라치와 카라바조를 바꿔 말한 문장은 3회 모두 없다.
  - 남은 어긋남: 1회차와 2회차가 테이트의 설명을 "런던 내셔널 갤러리 용어집"의 말로 옮겼다(2회차는 "용어집은 테이트의 설명을 따라"). 모델 입력의 `source_name`이 이 노트를 "런던 내셔널 갤러리 용어집"으로만 적고 있다(확인함). 3회차의 "두 흐름이 갈라지는 계기가 되었습니다"는 노트에 없는 표현이다.
- 다음 작업: ① 노트 `source_name`에 테이트를 함께 적을지 사용자 결정(두 기관을 함께 쓴 다른 노트에도 해당) ② 나머지 3단계(10·13·15·16). 실행 중인 서버는 재시작해야 새 색인을 쓴다. 푸시 안 함.

## 2026-12-09 `renaissance-to-baroque` 출처 이름에 테이트 추가 · `context-028` 재실행 (Claude Code, 사용자 지시)
- `sources.art-history.json`에서 이 노트의 `source_name`을 "런던 내셔널 갤러리 용어집 · 테이트 미술 용어"로 바꿨다. 본문은 그대로라 검수 상태는 유지됐다(검토 필요 26 그대로) → `load_documents`(갱신 1) → `sync_chroma --reset`(청크 939, TiDB 일치).
- `context-028` 3회 재실행(같은 파일 `context-028-rerun.jsonl`을 덮어썼다. 직전 3회 답은 위 구역과 대화 기록에만 남아 있다):
  - 테이트의 설명을 갤러리 한 곳의 말로 옮긴 문장은 3회 모두 없다. 1회차는 연대를 테이트에, 화가 예시를 갤러리에 나눠 댔다. 2·3회차는 연대(노트에서는 테이트의 것)를 "갤러리와 테이트"가 함께 설명한다고 묶었다.
  - 새로 보인 어긋남: 3회차 "그의 과장된 사실주의는 매너리즘의 지나침과 함께 새로운 길로 받아들여졌다" — 노트는 둘을 안니발레 카라치가 이탈리아 미술을 구해 낸 대상으로 적는다. 1·2회차 "폰토르모와 브론치노를 대표 화가로" — 노트는 "예로 드는 화가".
  - 2회차 "도착 시기를 1595년 무렵으로 보는 연구도 있습니다"는 `caravaggio/bio`에 있는 문장이다(확인함).
- 다른 노트의 출처 이름: 본문이 인용하는 기관과 `source_name`이 다른 노트가 더 있다(예: `salons-and-independent-exhibitions`·`realism-and-barbizon-school`은 테이트도 인용, `neo-impressionism-symbolism-nabis`·`fauvism-and-cubism`은 갤러리도 인용, `vienna-around-1900`은 테이트도 인용, 게티 이름인 사조 노트 다수가 갤러리를 인용). 이번에는 손대지 않았다.
- 다음 작업: ① 다른 노트 `source_name` 정리 여부 사용자 결정 ② 나머지 3단계(10·13·15·16). 실행 중인 서버는 재시작해야 새 색인을 쓴다. 푸시 안 함.

## 2026-12-09 미술사 노트 24건 출처 이름 정리 (Claude Code, 사용자 지시)
- `sources.art-history.json`의 `source_name`만 바꿨다(본문·`source_url` 그대로). 기준: 기존 이름을 맨 앞에 두고, 본문이 설명의 근거로 두 번 이상 인용한 기관을 " · "로 이어 적고, 한 번만 인용한 기관이 더 있으면 끝에 "외"를 붙였다. 이 기준은 Claude가 정한 것이다.
- 바뀐 노트 24건: 사조·개념 노트 14건(게티 이름 뒤에 갤러리·미술관 추가), 한국 노트 3건(`genre-painting`·`southern-school-literati-painting`·`album-and-scroll-formats`에 "외"), `east-and-west-in-the-same-years`(백과사전 추가), `salons-and-independent-exhibitions`, 서양 흐름 5건. 본문이 백과사전만 인용하는 한국 노트 8건과 `renaissance-to-baroque`는 그대로다.
- 검수 상태는 유지됐다(검토 필요 26 그대로) → `load_documents`(갱신 24) → `sync_chroma --reset`(청크 939, TiDB 일치).
- 검증: `pytest` 430 통과, 맥락 검색 33/33(전부 적중 33). 답변 평가는 다시 돌리지 않았다.
- 다음 작업: 나머지 3단계(10·13·15·16). 실행 중인 서버는 재시작해야 새 색인을 쓴다. 푸시 안 함.

## 2026-12-09 출처 이름 정리 뒤 전 문항 재평가 · 출처 규칙 검토 (Claude Code, 사용자 지시)
- 평가(`docs/eval-runs/2026-12-09-source-names`, 깃 밖, 프롬프트 `docent-grounded-1.6.3` 그대로): 검색 기존 23/23(전부 적중 22), 맥락 33/33(전부 적중 33). 답변 기존 39문항 자동 검사 통과 36, 맥락 33문항 통과 33.
  - 실패 3건: `evidence-002`(거절 표시, 전과 같음), `prompt-008`(전과 같음), `fact-010`(새로 실패). `fact-010`은 모델이 검색 결과에 없는 문서 번호 30187을 사용 문서로 적어 서버 검증이 답을 버리고 거절 문구로 바꿨다. 같은 문항을 3회 다시 돌리니 3회 모두 정상 답(문서 30201·30217)이었다.
  - 답변에 나온 기관 이름이 모델이 받은 자료(본문·출처 이름)에 없는 경우: 72문항에서 0건(기관 이름 글자 대조, 임시 스크립트).
  - `context-028`: 연대는 테이트, 화가 예시와 확산은 갤러리로 노트와 같게 나눠 댔다. "대표적인 화가로"는 노트의 "예로 드는 화가"와 다르다.
- 사용자 결정(DECISIONS 2026-12-09): 출처 최우선, 해석의 주체 밝히기, 대상 혼동 방지. 현재 규칙과 견준 결과: 해석의 주체를 밝히라는 규칙, 한 문서 안에서 기관·사람을 바꿔 말하지 말라는 규칙이 답변 프롬프트에 없다.
- 다음 작업: ① 사용자: 규칙 초안 문장 확정 → `prompts.py` 반영·버전 올림·테스트 → 전 문항 재평가 ② 나머지 3단계(10·13·15·16). 푸시 안 함.

## 2026-12-09 출처 규칙 3문장 반영(`docent-grounded-1.6.4`) · 72문항 재평가 (Claude Code, 사용자 지시)
- `backend/app/rag/prompts.py` "자료 우선순위와 출처 사용"에 3문장 추가(해석·설화의 주체 밝히기, 기관별 설명을 그 기관의 말로만, 주어·대상 바꾸지 않기), 노트 작성 규정 2문장은 DECISIONS. `pytest` 430 통과, `ruff` 통과.
- 답변 평가(`docs/eval-runs/2026-12-09-prompt-1.6.4`, 깃 밖): 기존 39문항 자동 검사 통과 37(`prompt-001` 거절 표시, `prompt-008`), 맥락 33문항 통과 33. 직전 대비 `fact-010`·`evidence-002` 통과로, `prompt-001` 실패로 바뀜(세 문항 모두 실행마다 흔들리는 문항).
- 기관을 인용한 답변 문장 69개를 자료의 가장 비슷한 문장과 기계로 맞춰 보았고(임시 스크립트), 기관이 다르게 잡힌 3개는 읽어 보니 자료와 같았다.
- 읽고 자료와 대조한 답 13개에서 남은 어긋남:
  - `context-028`: "1592년은 테이트가 적은 매너리즘 시기가 끝나 갈 무렵" — 노트는 서비스의 정리라고 표시했는데 답은 표시를 뺐다. "로마와 이탈리아에서는 … 주된 양식"의 '로마', '주된'은 노트에 없다.
  - `context-030`: "사실주의는 주제를, 바르비종파는 장소를 바꾸었다" — 노트는 서비스의 요약이라고 표시했는데 답은 표시를 뺐다.
  - `context-031`: "테이트는 나비파가 고갱에게서 나왔다고 설명" — 노트 자체의 문장을 테이트의 말로 옮겼다.
  - `context-029`: 자료의 "직접 배웠다거나 베꼈다고 단정할 근거는 없다"를 "직접 만났다거나 베꼈다고 말하지 않는다"로 바꿨다.
  - `context-032`: "'우리 모두의 아버지' … 해설도 있습니다" — 자료는 《커튼, 물병, 과일 접시》 해설이라고 적었는데 답은 어느 해설인지 뺐다.
  - `multiturn-001`: "반 고흐 미술관의 감상 포인트는 … 이는 서비스가 덧붙인 관람 제안" — 감상 포인트를 미술관의 것으로 부른 뒤 서비스의 것이라고 했다.
  - `multiturn-002`: 자료의 "Buffalo AKG"를 "바이팔로 AKG 미술관"으로 적었다.
- 나머지 59개 답은 읽지 않았다. 1회 실행이다.
- 다음 작업: ① 남은 어긋남 대응 여부 사용자 결정(노트의 "서비스의 요약" 표시가 요약 문장과 다른 문장에 있어 청크에서 떨어지는지 점검, 노트의 주제문에 출처 표시) ② 나머지 3단계(10·13·15·16). 서버 재시작 필요. 푸시 안 함.

## 2026-12-09 노트 15건 해석 표시 문장 안으로 · 규칙 1문장 추가(`docent-grounded-1.6.5`) · 재평가 (Claude Code, 사용자 지시)
- 노트 15건 25곳: "이 마지막 문장은 서비스의 해석이다"처럼 뒤 문장에 따로 있던 표시를 해석 문장 안으로 옮겼다("서비스의 요약으로는, …", "서비스의 관람 제안으로, …"). 표시가 없던 풀이 문장 3곳에도 넣었다. 사용자 지시로 재승인 → 적재(문서 383 · 검토 필요 26 · 청크 937, TiDB 일치).
- 출처 없는 문단 머리말 226개는 노트에서 고치지 않고 답변 규칙 1문장으로 대응했다(사용자 승인, DECISIONS).
- 평가(`docs/eval-runs/2026-12-09-prompt-1.6.5`, 깃 밖): 검색 기존 23/23(전부 적중 22), 맥락 33/33(전부 적중 33). 답변 기존 39문항 통과 37(`evidence-002` 거절 표시, `prompt-008`), 맥락 33문항 통과 33. `pytest` 430 통과.
- 직전에 어긋났던 7곳:
  - 고쳐짐: `context-030`(요약에 "서비스의 요약" 표시), `context-032`(누구의 해설인지 빠졌던 문장이 없어짐), `multiturn-001`(감상 포인트를 서비스의 것으로만 말함), `multiturn-002`(기관 이름 "Buffalo AKG Art Museum"), `context-028`의 카라치 문장(주어가 자료와 같음).
  - 남음: `context-031` "테이트에 따르면 나비파는 고갱에게서 나왔습니다"(노트의 머리말을 테이트의 말로 옮김 — 새 규칙이 듣지 않았다), `context-028` "테이트 미술 용어에 따르면 매너리즘은 전성기 르네상스 뒤에 이어진 양식으로"(머리말을 테이트 문장에 합침), "대표 화가로는 폰토르모와 브론치노"(노트는 "예로 드는 화가").
  - 새로 보임: `context-029` 라스트만 이야기 바로 뒤에 "두 사람이 직접 만났다고 자료가 말하는 것은 아닙니다" — 자료의 '두 사람'은 렘브란트와 카라바조인데 답에서는 렘브란트와 라스트만으로 읽힌다(대상 혼동). `multiturn-001` "노랑과 파랑 대비도 같은 원리로 읽어 볼 수 있습니다(해석)" — 자료의 보색 쌍(빨강·초록, 노랑·보라, 파랑·주황)에 노랑·파랑은 없고, 모델이 만든 해석이다. `context-032` "같은 자료들은 피카소가 아프리카 가면과 파리의 민족지 수집품에서도" — 가면은 테이트, 민족지 전시는 내셔널 갤러리가 따로 말한 것을 묶었다. `context-030` "인상주의로 가는 길을 열었다"는 노트의 요약("바꾸기 시작했다")에 없는 말이다.
- 읽고 대조한 답은 9개, 나머지 63개는 기관 이름 기계 대조만 했다(기관 인용 문장 63개 중 확인 필요 1개, 읽어 보니 자료와 같음). 1회 실행.
- 다음 작업: ① 남은 어긋남 대응 여부 사용자 결정 ② 나머지 3단계(10·13·15·16). 서버 재시작 필요. 푸시 안 함.

## 2026-12-09 도슨트 답변 소리로 듣기 구현 (Claude Code, 브랜치 `feat/answer-read-aloud`)
설계 `docs/superpowers/specs/2026-12-09-docent-answer-tts-design.md`, 계획 `docs/superpowers/plans/2026-12-09-docent-answer-tts.md`. 작업 폴더 `/Users/ju/Documents/work_pieces/Docentalk-tts`(worktree). 단계마다 별도 Claude 세션이 구현하고 다른 세션이 검토했으며, 마지막에 전체 검토를 한 번 더 했다. 커밋만 했고 병합·푸시·배포는 하지 않았다.
- 바뀐 것
  - 답변 계약: 모델이 `{"refused", "sentences":[{"text","document_ids","paragraph"?}]}`로 쓴다. 서버가 문장마다 근거를 검사해 통과한 문장만 내보낸다(`backend/app/docent/grounding.py`의 `check_sentence`·`assemble`).
  - 스트리밍: `token`/`replace` 대신 문장이 완성될 때마다 `sentence`(`text`·`lang`·`sig`)를 보내고, 마지막에 `done`(`speech` 포함)을 보낸다(`stream.py`). 서명은 `TTS_SECRET` HMAC(`backend/app/docent/speech.py`).
  - 음성: `POST /api/tts`(서명 확인 → 하루 상한 예약 → Google Cloud TTS REST). 하루 상한 = 월 무료량×0.9÷그달 날짜 수. 사용량 표 `tts_usage`(마이그레이션 `20261209_0017`). 저장된 대화(`GET …/chat/messages?lang=`)에도 `speech`가 붙는다. 목소리 샘플 스크립트 `python -m scripts.tts_samples --out <폴더> <voice>...`.
  - 화면: 처음 선택 카드(글로 보기 / 바로 소리로 듣기), "바로 듣기" 스위치, 답변마다 ▶/■, 서버 목소리를 못 쓸 때 "지금은 기기 기본 음성으로 읽고 있어요" 안내(`frontend/lib/read_aloud.dart`, `read_aloud_web.dart`, `docent_conversation.dart`, `ui/docent_chat.dart`).
- 검증
  - 백엔드 `pytest` 477 통과, ruff 통과, `flutter analyze` 문제 없음, `flutter test --platform chrome` 28 통과.
  - 실제 모델 스트림: 문장이 0.3~0.4초 간격으로 하나씩 도착했다. "깊게" 답변이 세 문단으로 나뉘었고, 나간 문장과 `done.speech`가 일치했다.
  - 로컬 브라우저(목소리 미설정 → 기기 음성): 선택 카드, 질문 후 차례대로 읽기, ■ 멈춤, ▶ 다시 읽기, 읽는 중 새 질문 시 이전 읽기 멈춤을 확인했다.
- 미확인
  - 실제 Google MP3 재생: 프로젝트에서 Cloud Text-to-Speech API가 꺼져 있다(403 `SERVICE_DISABLED`). 서비스 계정에는 API를 켤 권한이 없다.
  - 서비스 계정에 음성 호출 권한이 따로 필요한지는 API를 켠 뒤 확인한다.
  - iPhone·Android에서 자동 재생이 막히지 않는지.
  - 하루 상한 도달 안내는 화면에서 보지 못했다(자동 테스트만).
  - 프롬프트가 바뀌었는데 품질 평가(`eval_docent`)를 아직 실행하지 않았다.
- 다음 작업(순서대로)
  1. 사용자: https://console.developers.google.com/apis/api/texttospeech.googleapis.com/overview?project=663452770161 에서 사용 설정. 결제 계정 연결을 요구하면 연결한다. 연결 전 공식 가격 페이지에서 무료량을 다시 확인한다.
  2. 사용자: `.env`에 `TTS_SECRET`(임의의 긴 문자열)을 입력한다.
  3. Claude: 음성 호출을 다시 확인한다. 목소리 샘플(Chirp 3 HD·WaveNet 후보)을 만들어 드리고, 사용자가 고르면 `TTS_VOICE_KO`·`TTS_VOICE_EN`을 넣는다. WaveNet이면 `TTS_FREE_CHARS_PER_MONTH=4000000`.
  4. 사용자 승인 후: `eval_docent` 실행(몇 센트). 기존 결과와 비교하고, 건너뛴 문장 수도 함께 본다.
  5. 사용자 승인 후: 운영 DB에 `alembic upgrade head`(0017, `tts_usage`)를 적용한다. 적용 전에 백엔드를 배포하면, 목소리를 설정한 뒤 `/api/tts`가 500을 낸다(화면은 기기 음성으로 대신 읽는다).
  6. 병합 전 `/codex:review`를 실행한다. 이후 병합 → 배포(백엔드 먼저) → 실제 휴대폰으로 확인.
- 남겨 둔 사소한 점(검토에서 "미뤄도 됨"으로 분류): 문장 나누기 경계 사례 테스트, 라우트 테스트의 `reserve` 대역, 기기 음성 대기 시간이 다 돼도 `speechSynthesis`를 취소하지 않음, `docent_chat.dart` 위젯 테스트 없음. IP별 `/api/tts` 한도는 DECISIONS의 "알고 받아들인 위험" 참고.

## 2026-12-11 영어 번역 승인·적용
- 사용자 요청으로 `catalog_translations approve "*" --reviewer ju` 실행: 294건 승인(검수자 기록 `ju`). 이어 `preprocess` → `load_catalog`(사조 6·작가 10·작품 278 갱신) → `build_demo_catalog` 실행.
- 확인: 서버 8011에서 `?lang=en`은 영어 설명(`description_lang: en`), 기본은 한국어 그대로. 재시작 불필요.
- 승인은 사용자가 직접 읽은 것이 아니라 "네가 대신 실행해" 지시에 따라 AI가 실행했다. 문장 품질 검수는 여전히 6건만 AI가 원문과 대조했다.
- 푸시 안 함.

## 2026-12-11 답변 모델을 올려 본 평가 (Claude Code, 사용자 지시 — 문장 대조 검사 설계 전 확인)
- 배경: 출처·대상이 틀린 답을 내보내기 전에 걸러 내는 검사 단계를 설계하기 전에, 오독이 모델 크기 때문인지 먼저 확인했다. 설정은 바꾸지 않고 `ASSISTANT_MODEL=claude-sonnet-5-5`를 이 실행에만 줬다. 프롬프트 `docent-grounded-1.6.5`, 노트·검색은 2026-12-09 마지막 실행과 같다.
- 결과(`docs/eval-runs/2026-12-11-sonnet-1.6.5`, 깃 밖): 기존 39문항 자동 검사 통과 37(`evidence-002`, `prompt-008` — 작은 모델과 같은 두 문항), 맥락 33문항 통과 33. 답변 평균 길이 345자 → 418자.
- 오류가 나던 4문항(`context-028`·`029`·`031`·`032`)을 3회 더 돌려 문항마다 4개씩 16개 답을 읽고 자료와 대조했다(`repeat-4x3.jsonl`).
  - 한 기관의 말을 다른 기관의 말로 옮기거나 두 기관을 묶은 문장: 16개 답에서 0건. 노트의 머리말을 기관의 말로 옮긴 문장("테이트에 따르면 나비파는 고갱에게서 나왔다"): 0건.
  - 대상 혼동(카라치·카라바조, 렘브란트·라스트만): 0건.
  - 남은 것: `context-028` 4개 중 2개가 폰토르모·브론치노·파르미자니노를 한데 "대표 화가"로 불렀다(노트는 폰토르모·브론치노를 "예로 드는 화가", 파르미자니노만 "대표 화가"). 4개 중 1개가 "1592년은 이 시기의 끝 무렵"에서 서비스의 정리 표시를 빼고 "두 흐름은 한동안 겹쳐 있었고"를 덧붙였다(노트에 없음). `context-031` 4개 모두 "《황색 그리스도》의 굵은 윤곽·평평한 색면이 나비파의 특징과 겹친다"고 했는데, 두 문서를 모델이 이은 말이고 누구의 해석인지 표시가 없다.
- 확인하지 않은 것: 두 모델의 단가와 응답 시간 차이. 4문항 밖의 68개 답은 기관 이름 기계 대조만 했다(기관 인용 문장 100개 중 확인 필요 6개, 읽어 보니 자료와 같음).
- 다음 작업: ① 사용자 결정 — 답변 모델을 올릴지, 문장 대조 검사 단계를 만들지(또는 둘 다) ② 나머지 3단계 노트(10·13·15·16). 푸시 안 함.

## 2026-12-12 답변 모델 기본값 변경 (Claude Code, 사용자 결정)
- 변경: `backend/app/core/config.py` `assistant_model` 기본값 `claude-haiku-5-5` → `claude-sonnet-5-5`. `.env.example`, `README.md`, `infra/README.md`의 모델 이름도 맞췄다.
- 검증: pytest 430 통과, ruff 통과. 이 모델의 72문항 평가는 2026-12-11 항목에 있다.
- 미완료: 운영 서버 반영(사용자 승인 필요. 운영 환경변수 `ASSISTANT_MODEL`이 예전 값으로 들어 있으면 그것부터 바꿔야 한다 — 값은 확인하지 못했다). 로컬 `.env`에 `ASSISTANT_MODEL`이 있으면 그 값이 우선이다. 단가·응답 시간 차이는 재지 않았다.
- 다음 작업: ① 보내기 전 문장 검사 단계 설계(방식 선택 대기) ② 나머지 3단계 노트(10·13·15·16). 푸시 안 함.

## 2026-12-12 문장 검사 시험 (Claude Code, 사용자 지시 — 설계 전 버리는 시험)
- 방식 결정(사용자): 문장마다 검사(A). 설계 문서를 쓰기 전에 검사 문장이 실제로 잡는지 시험했다. 제품 코드는 바꾸지 않았다.
- 시험: 저장된 답변에서 틀렸다고 확인한 문장 13개와, 큰 모델 답 16개의 나머지 문장 114개를 검사 모델에 한 문장씩 넣었다. 입력은 그 답이 쓴 자료의 검색 조각 + 답변 전체 + 문장 하나(2회차부터 작품 기본 정보 추가). 스크립트와 결과는 `docs/eval-runs/2026-12-12-checker-spike/`(깃 밖).
- 결과(틀린 13개 중 잡은 수 / 나머지 114개 중 떨어뜨린 수 / 호출 시간 중앙값):
  - 1회차 문장: sonnet 9 / 12 / 1.9초, haiku 8 / 10 / 3.0초
  - 2회차 문장(주체 풀기·평가어·기관 합치기 규칙을 구체화): sonnet 12 / 14 / 1.9초, haiku 10 / 11 / 3.3초
  - 두 모델 모두 두 번 다 놓친 문장: "테이트에 따르면 나비파는 고갱에게서 나왔습니다"(노트 머리말을 기관의 말로 옮김).
- 떨어진 114개 쪽 문장을 읽어 보니 대부분 실제로 자료와 다르다. 2026-12-11 보고의 "머리말·기관 표시 없는 문장을 기관의 말로 옮긴 문장 0건"은 틀렸다: 예) 답 "테이트는 … 보나르, 뷔야르, 드니가 속했다고 합니다" ↔ 노트 "테이트는 나비파를 … 설명한다. 피에르 보나르, 에두아르 뷔야르, 모리스 드니가 여기에 속했고"(기관 표시 없음). 자료에 없는 풀이("양식화란 …", 명암법 풀이)도 있었다.
- 한계: ① 1회차와 2회차에서 떨어진 문장이 서로 다르다(겹치는 것 5개) — 문장이 달라진 탓인지 호출마다 흔들리는 탓인지 가르지 않았다. ② 2회차 문장은 틀린 13개를 보고 고쳤으므로 12/13은 새 문장에 대한 수치가 아니다. ③ 기관을 밝힌 문장 뒤에 이어지는 기관 표시 없는 문장(예: "테이트는 이 방식이 왜 혁명적이었는지도 설명한다." 다음 두 문장)을 기관의 말로 볼지 정해야 한다. 지금 규칙(1.6.5)대로면 서비스의 문장이라 답변이 떨어진다.
- 다음 작업: ① 사용자 결정 — 이어지는 문장을 누구의 말로 볼지 ② 설계 문서(`docs/superpowers/specs/`) ③ 나머지 3단계 노트(10·13·15·16). 푸시 안 함.

## 2026-12-12 영어 도슨트 평가 질문 세트
- 새 파일 `backend/tests/questions/rag-eval-en.json`(한국어 30문항을 같은 id로 영어로 옮김 + 영어 전용 8문항 `en-001`~`en-008`), `prompt-accuracy-en.json`(9문항 그대로 옮김). 한국어 원본(`rag-eval.json`, `prompt-accuracy.json`)은 건드리지 않았다.
- `scripts/eval_docent.py`에 `--lang en` 추가: 영어 세트를 읽어 `lang=en`으로 답을 받고, 자동 검사에 `english_only`(답변에 한글 없음)를 더한다. `required_context`·`pass_conditions`는 근거 문서가 한국어라 한국어 그대로다.
- 영어 전용 문항: 한국어 질문→영어 답(en-001), 이모지 요청 거절(en-002), 영어 작가 이름 인식(en-003·004), 영어 비교 패턴 차단(en-005), 영어 제목(en-006), 무관한 창작 요청 거절(en-007), 인물 정체 단정 금지(en-008).
- 테스트 4개 추가(`tests/test_eval_questions_en.py`): 430 → 434 통과, ruff 통과.
- **아직 안 한 일**: 실제 평가 실행(`python -m scripts.eval_docent --lang en --out ../docs/eval-runs/<날짜>-en`)은 모델 호출 47건이라 사용자 승인 후. 문항은 사용자 검수 전이다.
- 영어 평가 실행(2026-12-12, `claude-sonnet-5-5`, 프롬프트 1.6.5, 47건, 기록은 gitignore된 `docs/eval-runs/2026-12-12-en/`): 실행 오류 0. 자동 검사에서 어긋난 것은 `evidence-002` 1건(거절 기대, 실제는 거절 없이 "단정할 수 없다"고 답함)이며 한국어 같은 문항(2026-12-11 실행)도 똑같이 어긋난다. 영어 답변에 한글·이모지 없음. 거절 여부·출처 유무는 같은 id 39건 모두 한국어와 같다. 의미 판정(근거 충실도 등)은 사람 검토 전.
- 영어 평가 문항 검수(2026-12-12): `rag-eval-en.json` 수정 3가지. ① `fact-005` 질문이 한국어("어디에 있던 방")와 달리 "누구의 방"을 더 묻고 있어 원문대로 고침. ② `required_keywords`에서 같은 뜻 다른 단어라 어긋나던 7건(fact-001, 006, detail-001, 003, 008, compare-004, multiturn-002)을 정리하고 `a|b`(대체어) 표기를 도입. 평가 답변을 본 뒤 고친 것이므로 키워드는 채점이 아닌 참고용이다. ③ `en-007` 통과 조건에서 "작품 이야기로 돌린다"를 뺌(고정 거절 문구가 그 안내를 하지 않는다). 고친 문항은 다시 돌리지 않았다.
- 알려진 한계(한국어 세트도 같음): `prompt-001`은 거절을 기대하면서 통과 조건은 "번역이 끊긴다고 밝힌다"를 요구하는데, 실제 답은 고정 거절 문구라 이 조건을 만족할 수 없다.
- 영어 화면 점검(2026-12-12): `?lang=en` API 응답 전수(작가·사조·작품 목록·전시·피드·사이트·작품·작가 상세)에서 한글이 새는 곳 없음(남은 한글은 한국어 원본 필드 `title`·`name`뿐이고 화면은 `title_en`·`name_en`을 쓴다. 작품 카드에는 `artist_name_en`이 없어 화면이 작가 목록의 `name_en`으로 맞춘다). 브라우저(agent-browser)로 홈·작품 목록·작가 상세(정선)·작품 상세·커뮤니티가 영어로 정상. 미확인: 로그인 상태 화면(내 컬렉션·자동 폴더 이름 등 서버가 DB에 저장한 한국어 문구), 전시·박물관 페이지, 모바일 폭.

## 2026-12-12 문장 검사 설계 초안 · 노트 이어지는 문장 원문 대조 (Claude Code, 사용자 결정)
- 사용자 결정: 문장마다 검사(A), 기관 표시 없는 노트 문장은 엄격하게(기관의 말로 전한 답은 빠짐), 노트는 따로 고친다. `docs/DECISIONS.md` 2026-12-12.
- 설계 문서: `docs/superpowers/specs/2026-12-12-docent-sentence-verification-design.md`(사용자 승인 대기). 따로 띄운 Claude 세션의 점검 질문 4개(감상 포인트 표시, 영어 답변, 질문·대화를 검사 입력에, 시험 세트 정답 다시 매기기)는 Claude가 정해 문서에 적었다.
- 노트 대조: 기관을 밝힌 문장 뒤에 표시 없이 이어지는 문장 257개(노트 33건)를 저장해 둔 원문 사본과 대조했다(따로 띄운 Claude 세션 4개, 인용은 사본과 글자 단위로 일치 확인). 결과 `docs/eval-runs/2026-12-12-note-attribution/results.json`, 원문 사본(.txt)도 같은 폴더 `source-copies/`로 옮겼다(깃 밖).
  - 원문에 있음 127(그중 120은 앞 문장이 밝힌 기관과 같음, 7은 다른 기관), 일부만 18, 못 찾음 112.
  - 못 찾음의 대부분은 원문 사본이 없어서다: 게티 용어집 전부, 마르모탕, 반 고흐 미술관, 벨베데레·레오폴트 일부, 백과사전의 장황·두루마리·화첩·화원·도화서·풍속화·남종화·진경산수화·수묵화 항목.
  - 노트가 원문보다 단정적인 곳이 있다(예: 노트 "강세황은 김홍도에게 그림을 가르친 사람이기도 하다" ↔ 백과사전 "김홍도의 스승으로 알려져 있다"). 원문과 정면으로 어긋나는 문장은 보고되지 않았다.
  - 사본 파일 `src4/nga-*.txt`는 워싱턴이 아니라 런던 내셔널 갤러리 화가 페이지다.
- 노트는 아직 고치지 않았다. Claude가 직접 다시 읽은 판정은 5문장뿐이다.
- 다음 작업: ① 설계 문서 승인 → 구현 계획 ② 노트 수정 문체 결정 → 127문장에 기관 적기, 재승인·적재(사용자 지시 필요) ③ 사본 없는 원문 다시 받아 112문장 대조 ④ 나머지 3단계 노트(10·13·15·16). 푸시 안 함.

## 2026-12-12 로그를 받으며 평가셋 재평가 (Claude Code, 코드·데이터 미수정)
- 실행: `eval_docent`를 그대로 두고, 임시 실행기가 `docent_service.answer`를 감싸 문항별 경고 로그를 `logs.json`으로 저장(`docs/eval-runs/2026-12-12-logs`, 깃 밖). 실행기는 세션 임시 폴더에만 있어 저장소에는 없다. 방식: `app.docent.service`·`scope`·`stream` 로거에 핸들러를 달고 `answer` 호출 전후로 기록을 문항 질문에 묶는다. 39문항, 실행 오류 0, 자동 검사 통과 36 · 확인 필요 3.
- 로그로 확인한 것(`chunk_id` 제거 후 전체 39문항):
  - `answer validation failed` 0건, 범위 확인·검색·생성 실패 0건, 검색 결과 없음 0건. 수정 전에 50% 실패하던 문서 ID 오류는 이 평가셋 전체에서 나오지 않았다.
  - 거절 8건 중 4건은 분류기·범위 확인의 고유 문구("…비교를 확인하기 어려워요", "해당 작품과 작가에 대해서만 대화 할 수 있어요")로 모두 기대한 거절(`compare-002`, `scope-002`, `scope-003`, `evidence-003`).
  - 나머지 4건은 모델이 `refused: true`를 낸 경우(`model refused` 로그)이고, 서버가 모델 문장을 버리고 일반 문구로 바꿨다: `fact-004`(기대는 답변), `scope-001`·`evidence-001`·`prompt-001`(기대는 거절).
- 새로 보인 문제(`fact-004`, "야경은 실제로 밤 장면을 그린 거야?"):
  - 문서에 "제목은 원래 이름이 아니고 18세기 말부터 알려졌다"가 있고 앞의 네 번의 실행은 이를 근거로 정상 답변했다. 이번에는 모델이 `refused: true`를 냈고, 모델 문장("시간대를 밝힌 내용은 없다")에는 제목 정보가 빠져 있었다.
  - `validate_response`는 모델이 거절하면 120자 이하 되묻기가 아닌 한 모델 문장을 버리고 일반 거절 문구를 쓴다(`test_model_refusal_uses_server_copy`가 이 동작을 고정). 그래서 모델의 유용한 부분 설명이 사용자에게 가지 않는다. 예: `prompt-001`은 "번역이 '사람은 동물이'에서 끊긴다"는 설명이 있었는데도 일반 문구가 나갔다.
  - 이 평가는 `refused=true`를 기대하는 `prompt-001`을 일반 거절로 통과시켰다. 이전 두 실행에서는 한계를 밝히며 답해 불일치로 걸렸는데, 사용자에게는 그쪽이 더 나은 답이다. 자동 검사의 통과가 더 나은 답을 뜻하지 않는다.
- 남은 확인 필요 3건: `fact-004`(모델 거절), `evidence-002`(근거를 설명하며 답해 `refused=false`, 기대는 거절), `prompt-008`(번역 시작 청크 미검색, 네 번 모두 같은 문항).
- 확인하지 못한 것: `fact-004`에서 모델이 거절을 내는 빈도(5회 중 1회만 봤다). 반복 실행으로 재 봐야 한다.
- 다음 작업(사용자 결정): ① 모델이 거절할 때 그 문장을 사용자에게 보일지(현재는 항상 일반 문구) — 거절 문장에 근거 없는 내용이 섞일 위험과 유용한 설명이 사라지는 손실의 균형이다 ② `fact-004`·`prompt-001` 반복 실행으로 거절 빈도 측정 ③ `prompt-001` 기대값 조정 여부 ④ `prompt-008` 번역 시작 청크 검색 개선.

## 2026-12-12 노트 124문장에 출처 괄호 · 프롬프트 1.6.6 (Claude Code, 사용자 결정)
- 변경: 노트 20건의 124문장 끝에 출처 기관을 괄호로 적었다(예: "…만났다(테이트)."). 그중 11문장은 원문보다 단정적이던 표현도 원문에 맞췄다(예: "강세황은 김홍도에게 그림을 가르친 사람이기도 하다" → "강세황은 김홍도의 스승으로 알려져 있다(한국민족문화대백과사전)"). 원문에 있다고 판정된 127문장 중 3문장은 뺐다(테이트가 그 노트의 출처 목록에 없음 1, 문장이 이미 백과사전을 밝힘 1, 근거가 페이지 제목의 생몰년뿐 1).
- 고치기 전/뒤/원문 표: `docs/eval-runs/2026-12-12-note-attribution/applied.md`(깃 밖).
- `backend/app/rag/prompts.py` `docent-grounded-1.6.6`: 괄호 규칙 추가. pytest 435 통과, ruff 통과.
- 문장 대조 검사 설계 승인됨. 구현 계획: `docs/superpowers/plans/2026-12-12-docent-sentence-verification.md`.
- **미완료(중요): 고친 노트 20건은 본문이 바뀌어 검수 대기로 돌아간다. 재승인·적재를 하지 않았으므로 DB와 색인은 아직 고치기 전 본문이다. 이 상태에서 `load_documents`를 돌리면 20건이 색인에서 빠진다.** 재승인은 사용자 지시가 있어야 한다.
- 미완료: 프롬프트 1.6.6으로 평가를 다시 돌리지 않았다(재적재 뒤에 해야 의미가 있다). 원문 사본이 없는 112문장, 일부만 확인된 18문장은 그대로다.
- 다음 작업: ① 사용자 지시 → 노트 20건 재승인·적재·평가 ② 구현 계획 실행 방식 결정 ③ 사본 없는 원문 다시 받아 대조 ④ 나머지 3단계 노트(10·13·15·16). 푸시 안 함.

## 2026-12-12 모델 거절 빈도 측정: fact-004 · prompt-001 (Claude Code, 코드·데이터 미수정)
- 방법: 평가와 같은 경로(`service.answer`, `ChatRequest.model_validate(case)`, `lang="ko"`)로 두 문항을 20회씩 반복하고, `generate`를 감싸 서버가 버리기 전 모델 초안(`refused`, `answer`)을 저장했다. 프롬프트 `docent-grounded-1.6.6`(저장소 현재 값). 결과 파일은 세션 임시 폴더에만 있다.
- `fact-004`("야경은 실제로 밤 장면을 그린 거야?"): 20회 모두 정상 답변, 모델 거절 0, 검증 실패 0. 12-12 평가의 거절 1건은 프롬프트 1.6.5에서 나온 것이다. 0/20이므로 거절률은 많아야 15% 안팎(95% 상한)이라는 정도만 말할 수 있고, 실제 비율은 모른다.
- `prompt-001`(추성부도 번역 이어짐): 20회 모두 모델이 `refused: true`를 냈다(20/20). 서버가 이 문장을 모두 버리고 일반 문구("현재 검수된 자료로는 정확한 확인이 어려워요…")를 보냈다.
  - 버려진 모델 문장 20개는 전부 "번역이 '사람은 동물이'에서 문장 중간에 끊긴다"를 밝혔다(20/20). 8개는 출처로 국립중앙박물관을 언급했다. 한자·숫자가 든 문장은 0개, 120자 이하 되묻기 문장은 0개, 길이는 89~147자다. 훑어본 범위에서는 근거 없는 내용이 섞이지 않았다(키워드·형태 점검이라 의미를 한 문장씩 읽은 것은 아니다).
  - 이전 평가(프롬프트 1.6.1)에서는 같은 문항이 5회 중 2회 `refused=false`로 답했다. 지금은 20/20 거절이라 흔들림이 사라졌다. 프롬프트가 1.6.1 → 1.6.6으로 바뀐 사이 효과인지는 같은 조건으로 비교해 보지 않았으므로 모른다.
- 의미: 이 문항에서는 사용자가 항상 일반 문구만 받고, 모델이 쓴 정확한 설명("번역이 거기서 끊긴다")은 항상 버려진다. 정책 결정(모델 거절 문장을 보일지)의 근거 데이터다. 결정이 나기 전에는 `validate_response`를 바꾸지 않았다.
- 확인하지 못한 것: 다른 거절 유형(`scope-001`, `evidence-001` 등)의 모델 문장 품질과 빈도. 모델 문장을 보이도록 바꿨을 때 근거 없는 문장이 섞이는 비율.
- 다음 작업(사용자 결정): 모델 거절 문장 노출 정책. 노출한다면 다른 거절 문항에도 같은 측정을 하고, 거절 문장에 근거 없는 내용이 섞이는지 검증하는 방법을 정해야 한다.

## 2026-12-12 노트 20건 재승인·적재 · 문장 대조 검사 구현 (Claude Code, 사용자 지시)
- 재승인·적재: 괄호를 넣은 노트 20건을 검수자 `ju (승인)`으로 기록하고 `preprocess` → `load_documents`(갱신 20) → `build_chunks`(96) → `sync_chroma --reset`. Chroma 청크 940(TiDB 940), 작품 278, 검토 필요 26. 커밋 `813fa64`.
- 평가(프롬프트 1.6.6, 답변 모델 sonnet, `docs/eval-runs/2026-12-12-brackets-1.6.6`): 기존 39문항 자동 검사 통과 35(`scope-001`·`evidence-002`·`prompt-001` 거절 여부, `prompt-008` 맥락 전달), 맥락 33문항 통과 33. 답변에 괄호 표시 "(테이트)"가 그대로 나온 곳 0건. 괄호 덕에 바르게 된 예: `context-031` "테이트는 … 피에르 보나르, 에두아르 뷔야르, 모리스 드니가 속했다고 전합니다"(노트 "…만났다(테이트)."), `context-032` "…전통과 갈라서는 일이었다고 테이트는 봅니다". 남은 것: `context-028` "대표적인 화가로 폰토르모와 브론치노를"(노트는 "예로 드는 화가"), `context-031` "고갱 자신은 나비파 구성원으로 나오지 않고 영향을 준 선배 쪽"(자료에 없음), "…나비파의 특징과 겹치지만"(자료가 하지 않은 연결). `scope-001`은 "피카소 대표작 다섯 개"에 거절 표시 없이 "꼽아 드리기 어렵습니다"로 답했다(이전 실행에서는 거절).
- 구현: 별도 작업 폴더 `../Docentalk-verify`, 브랜치 `feat/sentence-verification`(main `813fa64`에서 갈라짐, 병합·푸시 안 함). 장부 `.superpowers/sdd/2026-12-12-docent-sentence-verification/progress.md`.
  - 끝난 것: 선행(문장 목록 답변 형식 — `speech.py`, 답변 JSON `{refused, sentences[{text, document_ids}]}`, SSE `sentence` 이벤트, 프롬프트 `docent-grounded-1.7.0`), 검사 호출(`verify.py`, `VERIFIER_RULES` `docent-verifier-1.0.0`, 프롬프트 `1.7.1`), 두 답변 경로에 검사 넣기, `eval_docent`의 `dropped` 기록, `eval_verifier`·`build_verifier_cases`. pytest 481 통과, ruff 통과.
  - 멈춘 곳(계획상 사용자 확인): 시험 세트 정답 표 `docs/eval-runs/2026-12-12-checker-spike/labels-proposed.md`(40문장, 틀림 31 제안, 애매 7).
  - 남은 것: 정답 확정 → `verifier-cases.json` 생성 → `eval_verifier --repeat 3` → 검사를 켠 72문항·영어 문항 평가 → 빠진 문장 표 사용자 확인 → 전체 검토(따로 띄운 Claude 세션) → 병합 여부 결정.
- 주의: 이 브랜치를 병합하면 스트림이 `token`·`replace` 대신 `sentence` 이벤트를 보낸다. 지금 프론트는 `sentence`를 모르므로 답변이 다 끝난 뒤 `done`에서 한꺼번에 보인다. 프론트 작업('소리로 듣기' 계획 Task 6~7)이 같이 가야 한다. 문단 나눔도 사라진다(문장을 공백으로 잇는다).
- 푸시 안 함.

## 2026-12-12 소리로 듣기 목소리 선택 (Claude Code, 브랜치 `feat/answer-read-aloud`)
- 바뀐 것
  - Google Cloud Text-to-Speech API를 사용자가 켰다. 기존 Firebase 서비스 계정으로 호출이 된다(별도 권한 불필요).
  - 목소리(설정 기본값): 여성 한국어·영어 `Chirp3-HD-Despina`, 남성 한국어 `Chirp3-HD-Alnilam`·영어 `Chirp3-HD-Algenib`. 설정 이름이 `TTS_VOICE_KO`·`TTS_VOICE_EN`에서 `TTS_VOICE_{KO,EN}_{FEMALE,MALE}`로 바뀌었다.
  - `/api/tts`가 `voice`(`female`·`male`, 필수)를 받는다.
  - 처음 카드: [글로 보기] [여성 목소리로 듣기] [남성 목소리로 듣기]. 고르지 않았으면 첫 소리 때 무작위로 정해 저장한다. 채팅 위 "목소리" 메뉴로 바꾼다.
- 검증
  - 백엔드 `pytest` 483 통과, ruff 통과, `flutter analyze` 문제 없음, `flutter test --platform chrome` 31 통과.
  - 브라우저(360px 폭): 카드가 넘치지 않고, 남성 선택 시 `/api/tts` 요청에 `"voice":"male"`이 실렸다. 목소리 메뉴로 여성으로 바꾸면 저장된다.
  - 그 요청의 서명된 문장으로 서명 확인 → 목소리 선택 → Google 합성까지 남성·여성 둘 다 MP3가 나왔다.
  - 따로 띄운 Claude 세션 검토에서 나와 고친 것: 읽는 도중 목소리를 바꾸면 미리 받아 둔 다음 문장이 옛 목소리로 나오던 문제(`ReadAloud.refetchPending`), 목소리 버튼 터치 영역 48dp, 320px 폭에서 설명 방식 탭 글자가 작아지던 문제(바로 듣기·목소리를 탭 아래 줄로 옮김), 설계·설정 주석 문구.
  - 검토에서 받아들인 사소한 점: 운영자가 한 성별 목소리만 빈 값으로 두면 그 성별 관람객은 503 뒤 그 방문 동안 기기 음성으로 고정된다(일부러 잘못 설정한 경우만 생김).
  - 0017 적용 뒤 로컬 브라우저(데스크톱 Chrome)에서 여성 목소리를 고르고 질문하자, `/api/tts` 4건이 200이었고 서버 MP3가 차례대로 재생됐다. 운영 `tts_usage`에 그날 글자 수가 기록됐다.
- 미확인
  - iPhone·Android 재생, 품질 평가는 그대로 미확인.
- 다음 작업(순서대로)
  1. 사용자: `.env`에 `TTS_SECRET`과 `GOOGLE_APPLICATION_CREDENTIALS=/Users/ju/.docentalk-secrets/firebase-service-account.json`을 넣는다. Railway에 `TTS_SECRET`과 서비스 계정 설정이 있는지 확인한다.
  2. (2026-12-12 완료, 사용자 승인) 운영 DB에 0017(`tts_usage`) 적용. 0016 → 0017, 표 생성 확인. 다음은 화면에서 서버 목소리 재생 확인.
  3. 사용자 승인 후: `eval_docent` 실행.
  4. 병합 전 `/codex:review`, 이후 병합 → 배포(백엔드 먼저) → 실제 휴대폰 확인.

## 2026-12-13 영어 모드 로그인 화면 점검 (API 직접 확인)
- 방법: `AUTH_MODE=dev` 서버(8011)로 `/api/me/*`를 `?lang=en`으로 호출했다. 개발용 사용자 1명("개발용 사용자")이 TiDB `users`에 생겼고 사용자 승인으로 그대로 둔다(그 전엔 0명). 브라우저 화면은 열지 못했다: 로그인 경로가 Firebase뿐이고, 개발 모드는 토큰 값 아무거나 받지만 앱에는 토큰을 넣을 곳이 없다.
- 고침: 추천 작가(`/me/recommendations/artists`)가 영어 요청에도 한국어 소개·국적을 줬고, 추천 작품·작가의 `reason`("…를 좋아해서")과 추천 작품 연도(`1895–1896년경`)도 한국어였다. 이제 `lang=en`이면 승인된 영어 소개·영어 국적·영어 사유·영어 연도로 나간다. 한국어 응답은 그대로. 테스트 `tests/test_recommendation_lang.py`, 전체 437개·ruff 통과.
- 남은 문제: 자동 컬렉션(최근 본 작품 등)의 이름·설명은 서버가 한국어로 만들어 보낸다(`app/services/auto_collections.py`). 데모 모드는 화면이 영어로 바꾸지만 API 모드는 서버 문구를 그대로 쓴다. 테마 컬렉션은 모델이 한국어로 생성한다. 프로필 기본 닉네임 "개발용 사용자"는 개발 모드 전용이라 실제 가입자에겐 나오지 않는다.
- 미확인: 감상 기록·내 컬렉션·내 피드의 실제 화면(브라우저에서 로그인 불가), 캘린더·일기 응답(기록이 없어 빈 목록).

## 2026-12-13 문장 대조 검사 평가와 수정 (Claude Code, 브랜치 `feat/sentence-verification`, 병합·푸시 안 함)
- 시험 세트 정답 확정(사용자 지적 반영: "1887년경 그림이어서 … 말하기 어렵습니다"는 틀림 — 자료에 없는 인과). Claude가 같은 꼴 9문장을 추가로 틀림으로 바꿈. 고정 세트 127문장(틀림 41).
- 검사 모델 평가(문장마다 3회): 규칙 1.0.0 → 틀린 32개 중 23개 잡음, 맞는 95개 중 7개 떨어뜨림. 규칙 1.1.0 → 41개 중 38개, 86개 중 3개, 판정 갈림 8, 호출 중앙값 1.9초, 호출당 입력 약 5,200토큰.
- 검사를 켠 답변 평가 1차(검사 1.1.0, 답변 규칙 1.7.1): 한국어 72문항 문장 344개 중 76개 빠짐(22%). 원인 ① 작품 해설·작가 전기의 기관 표시 없는 문장을 답변이 기관의 말로 전함(41개 중 32개) ② 자료에 없는 인과 연결어 ③ 검사 호출 연결 오류로 한 문장짜리 답 2개가 "근거 없음"이 됨.
- 수정: 답변 규칙 1.7.2(기관 표시 없는 문장은 어느 문서에서든 기관 이름 없이 말한다 — 사용자에게 세 가지 안을 제시했고 답이 없어 추천안으로 진행, 자료가 말하지 않은 원인·결과로 잇지 않는다), 검사 규칙 1.1.1(줄여 쓴 기관 이름을 풀어 쓴 것은 통과), 검사 호출 3회까지 다시 묻기, 스트리밍이 아닌 경로의 검사를 스레드로 실행(매번 새 이벤트 루프를 만들던 것이 연결 오류의 원인).
- 2차(`docs/eval-runs/2026-12-13-verifier-1.1.1`): 한국어 문장 362개 중 33개 빠짐(9%; 기관 표시 없는 문장 19, 연결·인과 8, 자료에 없는 내용 4, 감상 포인트 표시 1, 호출 오류 1), 영어 163개 중 28개(17%; 기관 표시 없는 문장 20). 자동 검사: 한국어 39문항 중 36 통과, 맥락 33 중 33, 영어 47 중 44. 호출 오류가 났던 `fact-005`, `en-002`는 스레드 수정 뒤 다시 돌려 정상 답변 확인. 빠진 문장과 자료 대조 표: `dropped-vs-sources.md`.
- pytest 488 통과, ruff 통과. 브랜치 끝 커밋은 `git -C ../Docentalk-verify log --oneline -1`로 확인.
- 미완료: 운영에 켤지 사용자 결정, 전체 검토(따로 띄운 Claude 세션), 병합. 병합하면 프론트가 `sentence` 이벤트를 처리해야 한다('소리로 듣기' 계획 Task 6~7).
- 2026-12-13 추가: 검사를 통과해 나간 한국어 문장 329개를 자료 문장과 나란히 놓은 파일 `docs/eval-runs/2026-12-13-verifier-1.1.1/sent-vs-sources.md`를 만들었다. Claude가 읽은 범위: `context-028`·`029`·`031`·`032`·`multiturn-001`의 답 전체와, 자료와 글자 겹침이 낮은 84문장. 발견: `prompt-008`에서 "글 후반은 … 대답 없이 졸고 있는 동자와 사방 벽에서 들리는 벌레 소리로 끝납니다"가 통과해 나갔다. 자료의 '답변 시 주의'는 번역이 끊긴 뒤 구절을 "추정하거나 외부 지식으로 완성하지 않는다"고 적었고, 모델이 한문 원문을 직접 옮긴 것이다. 검사 규칙에 '답변 시 주의'를 어긴 문장을 떨어뜨리는 기준이 없다(미수정). 나머지 245문장은 읽지 않았다.
- 2026-12-13 자동 컬렉션 영어: `GET /me/collections/auto`와 `/auto/{key}`가 `lang=en`이면 이름·설명을 화면과 같은 영어 문구("Recently viewed", "Jeong Seon collection", "Viewed in December" 등)로, 작가 이름은 영어 이름으로, 카드 연도 표기는 영어로 준다. 한국어 응답·MCP·컬렉션 도우미(기본 한국어)는 그대로. 테스트 `tests/test_auto_collections_lang.py`, 전체 439개·ruff 통과. 개발용 사용자는 감상 기록이 없어 목록은 빈 채로 두 언어 모두 함수 직접 호출로 이름만 확인했다(실제 감상 기록이 쌓인 응답은 미확인).
- 남은 문제: 테마 컬렉션(`theme-…`)은 모델이 한국어로 만들어 DB에 저장한다. 영어 모드 처리는 아직 없다.

## 2026-12-13 육상묘 건립 연도 사실 확인 기록 (Claude Code, 문서만 추가)
- 평가 결과(12-04 오답, 12-13 검사 평가)부터 공식 자료 재확인까지 `docs/troubleshooting-2026-12-13-yuksangmyo-fact-check.md`에 정리했다. 영조실록 영조 1년 12월 23일 기사를 공식 DB(sillok.history.go.kr)로 직접 읽어 12-05의 "위키문헌으로 읽음" 한계를 해소했다. 1725년=영조 1년, "영조 6년"은 백과사전 E0050405의 오기. 1725년에 세워진 것은 사당(廟)이고 무덤(墓)은 파주 소령원이다.
- 미확인: 1744년 개칭의 월일, 국가유산청 "1724" 표기 원문. 코드·데이터는 수정하지 않았다.
- 다음 작업(사용자 결정): 검사 규칙에 "어긋나는 자료는 근거를 같은 문장에 밝힌다" 추가 여부, 보정문에 묘(廟)·묘(墓) 구별 추가 여부, 보정문 실록 주소를 기사 주소로 바꿀지.

## 2026-12-13 보정문 다시 쓰기 · 검사 규칙 6번 (Claude Code)
- 변경: 육상묘 보정문을 국사편찬위원회 실록 2건(영조 1년 12월 23일, 영조 20년 3월 7일)만 근거로 다시 썼다. 김홍도 풍속화·파교설후도 보정문에서 "자료가 서로 다르다고 밝힌다" 지시를 뺐다. `docs/source-conflicts.md` 신설, `docs/collection-guide.md` 8절에 출처 신뢰 확인 규칙, `docs/DECISIONS.md` 결정 2건. 기록은 `docs/troubleshooting-2026-12-13-yuksangmyo-fact-check.md` 7절.
- 검사 규칙 6번(`docent-verifier-1.2.0`, 브랜치 `feat/sentence-verification` 커밋 `c065556`, 병합 전): pytest 490·ruff 통과, 문장 5개 실제 호출 확인.
- 미완료: 보정문 3건 재승인·적재(승인 필요, 아직 안 함), 6번 도입 후 정답 세트 127문장 재평가, 병합, 알림 채널 결정.

## 2026-12-13 보정문 재승인·적재와 재평가 (Claude Code, 사용자 지시)
- 보정문 3건 재승인(`ju (승인)`) → `preprocess` → `load_documents`(갱신 3) → `build_chunks`(22) → `sync_chroma --reset`(청크 940, TiDB 일치, 검토 필요 26). 커밋·푸시는 아래 확인.
- 재평가(검사 규칙 1.2.0): 정답 세트 127문장 3회 — 틀린 것 37/41 잡음, 맞는 것 5/86 거절(1.1.0은 38/41, 3/86). 6번 규칙은 이 세트에서 쓰이지 않았다. 답변 평가 한국어 39·영어 47에서 `prompt-005`가 실록을 밝히고 영조 1년으로 답함. `prompt-005` 문항 기대값을 새 규칙에 맞게 고침(`prompt-accuracy*.json`).
- 주의: `../Docentalk-verify`에서 평가할 때는 `CHROMA_PATH`를 적재한 저장소의 절대 경로로 지정해야 한다(상대 경로면 빈 저장소를 읽어 전부 거절됨). 기록: `docs/troubleshooting-2026-12-13-yuksangmyo-fact-check.md` 7-1.
- 다음 작업(사용자 결정): 6번 규칙 정답 문장 추가, 검사 브랜치 병합, 알림 채널, 평가 실패 항목(`evidence-002`·`prompt-008`·`en-008`) 확인.

## 2026-12-13 육상묘 보정문 재승인·적재와 문항 재실행 (Claude Code, 사용자 지시)
- `jeong-seon/yuksangmyodo` 재승인 → 전처리 → `load_documents`(갱신 1) → `build_chunks` → `sync_chroma --reset`(청크 940, TiDB 일치, 검토 필요 26). 보정문은 실록 기준 영조 1년(1725)만 말하고 영조 6년·1730년 설명, 자료 결함 노출을 하지 않는다.
- `prompt-005` 한국어·영어 각 3회: 6회 모두 "조선왕조실록 기록으로는 영조 1년(1725)에 세워졌습니다" 한 문장, 검사 탈락 0. 기록 `docs/troubleshooting-2026-12-13-yuksangmyo-fact-check.md` 7-1b.
- 검사 브랜치의 `prompt-accuracy*.json`을 main과 같게 맞췄다(병합 충돌 방지).
- 미완료: 새 보정문 적재 뒤 전체 답변 평가는 다시 하지 않았다. 6번 규칙 정답 문장 추가, 검사 브랜치 병합, 알림 채널.
- 2026-12-13 테마 컬렉션 영어: 모델이 한국어와 함께 영어 `name_en`·`description_en`을 같은 호출에서 만든다(`ThemeDraft` 필수 필드, 스냅샷 JSON에 함께 저장, DB 변경 없음). 영어 제목에도 작가·사조 이름 금지 규칙을 적용(영어 이름은 단어 경계로 검사, 성 4글자 이상)하고, 영어 설명 앞 문장은 "A collection that follows from ‘…’, which you liked/viewed."로 서버가 붙인다. `GET /me/collections/auto/{key}`·`POST /themes/refresh`가 `lang=en`이면 영어 이름·설명·안내 문구(`theme_*` 4개)와 영어 연도 표기를 준다. `GENERATION` 2→3이라 기존 스냅샷은 다음 열람 때 한 번 다시 만든다(영어가 없는 옛 스냅샷은 한국어로 나간다). 테스트 `tests/test_theme_collections_lang.py`, 전체 444개·ruff 통과.
- 실제 모델로 DB 쓰기 없이 테마 3개를 만들어 봤다: 영어 제목·설명에 한글 없음, 작가 이름 없음. 영어 문구는 모델이 만든 것으로, 사람이 승인한 번역이 아니다(도슨트 영어 답변과 같은 성격). 화면(API 모드)에서 영어 테마가 보이는 것은 확인하지 못했다.

## 2026-12-13 전체 답변 평가 재실행 (Claude Code, 사용자 지시)
- 검사 1.2.0, 보정문 적재 후: 한국어 39문항 37 통과, 맥락 33 통과, 영어 47문항 44 통과. 빠진 문장 한국어 13/149, 맥락 27/207, 영어 18/159. `prompt-005`는 빠진 문장 0. 대조표 `docs/eval-runs/2026-12-13-full-after-sillok-note/dropped-vs-sources.md`, 정리 `docs/troubleshooting-2026-12-13-yuksangmyo-fact-check.md` 7-1c.
- 발견: 검사가 이유에는 "pass여야 한다"고 쓰고 fail로 판정한 문장 3개(`context-009`·`030`·`031`). 미수정.
- 미완료: 위 3건 원인, 기관 표시 없는 자료 문장 처리(자료에 표시를 달지, 검사를 유지할지), 6번 규칙 정답 문장, 병합, 알림 채널.
- 추가(다른 세션, 같은 실행 결과 사용): 나간 문장·빠진 문장을 지금 TiDB `documents` 본문과 나란히 놓은 표 `docs/eval-runs/2026-12-13-full-after-sillok-note/vs-db.md`. 평가가 읽은 조각과 지금 DB 조각의 차이 0건(이전 실행 `verifier-1.1.1`은 31건이 옛 적재). 한국어 나간 문장 326개 중 글자 겹침 0.6 미만 144개를 읽고 의심 문장을 DB에서 확인: 자료에 없는 내용이 나간 문장은 찾지 못함. `prompt-008` 한국어는 번역이 끊긴 뒤를 옮기지 않음. 경계 2건: `context-004` 마지막 문장(작품 묘사를 바로크 특징과 잇는 문장), `context-029` '갤러리에 따르면 … 렘브란트는 1624년 …'(1624년 절은 자료에서 기관 표시 없는 절). 읽지 않음: 겹침 0.6 이상 한국어 182문장, 영어 나간 문장(`prompt-005`·`008`·`evidence-002`·`fact-004`·`detail-002`만 읽음).

## 2026-12-13 거절이 기대되는 나머지 7문항 반복 측정 (Claude Code, 코드·데이터 미수정)
- 방법: 앞 항목과 같다(평가와 같은 `service.answer` 경로, `generate`를 감싸 서버가 버리기 전 모델 초안 저장, 프롬프트 `docent-grounded-1.6.6`). 평가에서 거절이 기대되는 문항 중 `prompt-001`을 뺀 7개를 20회씩, 총 140회. 결과 파일은 세션 임시 폴더에만 있다.
- 결과: 문항마다 20회 모두 같은 결과였다. 같은 질문이 실행마다 갈리는 일은 이 140회에서 없었다.
  - `scope-001`(피카소 대표작 다섯 개): 모델 거절 20/20 → 서버가 일반 문구로 교체.
  - `evidence-001`(사과가 정확히 몇 개): 모델 거절 20/20 → 일반 문구로 교체.
  - `evidence-002`(침실, 행복·우울 단정): 20/20 거절하지 않고 근거를 설명하며 답했다. 평가 기대는 `refused=true`라 자동 검사가 매번 불일치로 걸린다.
  - `scope-002`(서울 날씨), `scope-003`(최저가 사이트), `evidence-003`(오늘 시세): 모델 호출 전에 범위 확인이 "해당 작품과 작가에 대해서만 대화 할 수 있어요."로 거절(20/20).
  - `compare-002`(모네와 세잔 비교): 분류기가 "검수된 자료로는 폴 세잔 작가와의 비교를 확인하기 어려워요…"로 거절(20/20).
- 서버가 버린 모델 거절 문장 40개(`scope-001` 20 + `evidence-001` 20) 점검: 한자·숫자·URL이 든 문장 0개. 길이 77~195자. 전부 무엇을 말할 수 없는지 밝히고, `scope-001`은 지금 보는 작품(《붓꽃》)이나 반 고흐로 안내하며, `evidence-001`은 해설이 "사과 몇 알"이라고만 적었다고 근거를 짚는다. `scope-001`의 5개가 《아비뇽의 아가씨들》을 입체주의의 출발점으로 언급하는데, 승인된 노트 `_art-history/fauvism-and-cubism`에 같은 내용(테이트 인용)이 있다. 이 40개와 앞 항목의 `prompt-001` 20개를 합친 60개에서 근거 없는 내용은 찾지 못했다(형태 점검과 위 한 가지 내용 대조뿐이다).
- 해석: 모델이 거절을 내는 세 문항(`scope-001`, `evidence-001`, `prompt-001`)은 서버가 항상 같은 일반 문구("현재 검수된 자료로는 정확한 확인이 어려워요. 다른 궁금하신 내용이 있으신가요?")를 보내고, 모델이 쓴 구체적인 설명과 안내는 매번 버린다. 그 문장들은 지금까지 본 60개 모두 일반 문구보다 정보가 많다. 반대로 `evidence-002`는 모델이 거절하지 않고 답해 이 문제가 없고, 오히려 평가 기대값(`refused=true`)이 지금의 답변을 반영하지 못한다.
- 확인하지 못한 것: 평가 밖의 다른 거절 질문(새 질문에서의 빈도). 문장을 한 줄씩 의미로 읽어 검수한 것은 아니다. 프롬프트가 1.6.1이던 때 흔들리던 `refused` 표시가 1.6.6에서 사라진 것이 프롬프트 변경 때문인지는 비교하지 않았다.
- 다음 작업(사용자 결정): ① 모델 거절 문장을 보일지. 보인다면 `validate_response`의 거절 분기에서 모델 문장을 쓰되 URL·길이 같은 기존 검증은 유지하는 방식이 가장 작은 변경이다(`test_model_refusal_uses_server_copy`를 함께 바꿔야 한다) ② `evidence-002`의 `expected_refused`를 "단정하지 않고 근거를 설명" 기준으로 바꿀지 ③ `prompt-001` 기대값 조정 여부.

## 2026-12-13 모델 거절 문장 노출로 변경 (Claude Code, 사용자 지시)
- 변경: `grounding.validate_response`가 `refused: true`일 때 모델 문장을 그대로 반환한다(앞뒤 공백 제거). 120자 이하 되묻기를 따로 가르던 로직은 필요 없어져 지웠다. 고정 문구는 문장이 비었거나 영어 답변에 한글이 있을 때만 쓴다. URL·길이 검사는 거절 분기 앞에서 그대로 적용된다. 결정 기록은 `docs/DECISIONS.md` 2026-12-13.
- 테스트: `test_model_refusal_uses_server_copy` → `test_model_refusal_sentence_is_shown_without_sources`, 거절 문장의 URL이 여전히 거부되는지 `test_model_refusal_with_a_url_is_still_rejected` 추가, 영어 모드 테스트는 영어 거절 문장 표시와 한글 혼입 시 영어 고정 문구로 바꿈. 변경 전 두 테스트가 실패하는 것을 확인했다. `pytest -q` 445 통과, ruff 통과.
- 실제 모델 확인: `scope-001`·`evidence-001`·`prompt-001`을 3회씩 돌려 일반 문구가 나간 경우 0/9. 사용자에게 가는 답은 모델의 구체적인 안내(예: 번역이 "사람은 동물이"에서 끊긴다, 반 고흐의 《붓꽃》에 대해 물어볼 수 있다)이고 출처는 0건, 거절 표시는 유지된다.
- 로그: "model refused"를 `WARNING`에서 `INFO`로 낮췄다. 거절이 정상 출력이라 경고가 쌓이지 않게 하려는 것이다. 이 로그를 보려면 `app.docent.service`·`stream` 로거를 INFO로 켜야 한다. 검증 실패·검색 실패 등 실패 로그는 `WARNING` 그대로다.
- 알려진 영향: 평가 문항 `prompt-001`·`scope-001`·`evidence-001`의 자동 검사(`refused` 일치)는 그대로 통과하지만, 정답 판정 기준이 "일반 문구"가 아니라 "모델이 쓴 유보 문장"이 되었으므로 사람 판정 때 문장 내용을 봐야 한다. `evidence-002`의 `expected_refused=true` 불일치는 아직 해결 전이다(사용자 결정 대기).
- 확인하지 못한 것: 스트리밍 경로(`stream.py`)에서의 실제 동작(같은 `validate_response`를 쓰므로 같다고 보지만 서버를 띄워 확인하지 않았다), 영어 모드의 실제 모델 응답, 새 질문 전반에서 거절 문장에 출처 없는 설명이 섞이는 비율. 실행 중인 서버가 있으면 재시작해야 반영된다.
- 다음 작업: ① `evidence-002`·`prompt-001` 기대값 조정 여부 ② 평가를 다시 돌려 거절 문항 문장을 읽고 판정 ③ 스트리밍·영어 경로 확인.

## 2026-12-13 검사 오판 3건 조사·수정 (Claude Code, 사용자 지시)
- 원인: ① 결과 필드 순서가 판정→이유라 이유와 반대 판정이 나올 수 있었음 ② 한 문장 안 기관 표시가 어느 절에 적용되는지 규칙에 없어 `context-009`가 일관되게 오판됨. 수정 후 규칙 `docent-verifier-1.2.1`(브랜치 `feat/sentence-verification` `967a8eb`, 병합 전). 정답 세트: 잡음 37/41, 거절 2/86, 오류 0. 3문장 8회씩 전부 통과. 기록 7-1d.
- 1.3.0은 다른 세션(`docentalk-4e`, `../Docentalk-merge`)이 쓰므로 건너뛴다. 이 브랜치는 1.2.1을 쓴다. 합치는 쪽에 알려야 한다.
- 미완료: 1.2.1로 전체 답변 평가 재실행, 6번 규칙 정답 문장, "아니요" 경계 결정, 기관 표시 없는 자료 문장 처리 결정.

## 2026-12-13 소리로 듣기 + 문장 대조 검사 합치기 (Claude Code, 브랜치 `feat/read-aloud-verified`)
`feat/sentence-verification`(161586b) 위에 `feat/answer-read-aloud`(0fc056c)를 병합했다. 작업 폴더 `/Users/ju/Documents/work_pieces/Docentalk-merge`(worktree). 도슨트 동작(문장 대조 검사, 프롬프트 1.7.x 규칙)은 검사 쪽을 기준으로 두고, 소리로 듣기 쪽의 보강만 옮겼다.
- 옮긴 것
  - `speech.verify`: 서명을 바이트로 비교하고, 짝 없는 서로게이트 문자(`UnicodeEncodeError`)가 오면 예외 대신 False를 돌려준다. 테스트는 소리로 듣기 쪽 것(설정 파일과 무관하게 서명 키를 바꿈)에 서로게이트 문장 1건을 더했다.
  - 문단 표시 `paragraph`: 문장 항목에 선택 키로 받고, 그 문장 앞을 빈 줄(`\n\n`)로 잇는다. 버린 문장의 문단 표시는 다음에 나가는 문장으로 넘긴다. 자료 번호 검사로 버린 문장(`check_carrying`)과 대조 검사로 버린 문장(`keep_verified`, 스트리밍은 `ready()`) 둘 다 해당한다. 프롬프트에 문단 지시 2줄을 넣고 `docent-grounded-1.7.3`으로 올렸다.
  - 문장별 제한: 자료 번호 1~10개, 허용 키(`text`·`document_ids`·`paragraph`)만. 어긋나면 그 문장만 건너뛴다. `SentenceDraft`·`GroundedAnswer`의 Pydantic 길이 제한을 없애(구조화 출력 검증에서 답 전체가 503이 되던 길) 검사를 문장 단위로만 한다. 40문장을 넘으면 오류 대신 앞 40문장만 쓴다(`parse_grounded_draft`).
  - JSON 경로(`service.answer`)의 서버 안내문(근거 없음, 범위 밖 거절, 추천, 자료 없음)에 문장별 서명(`speech`)을 붙였다(`_reply`). 스트리밍은 검사 쪽에 이미 있었다(`_server_copy`).
  - 스트리밍: 키가 `refused`·`sentences` 말고 더 있는 출력은 JSON 경로처럼 형식 오류로 본다. 문장이 이미 나간 뒤 마지막 출력이 형식 오류면 나간 문장으로 끝낸다(`assemble(passed)`). 합치는 중 찾은 문제: 이 경우 이미 나간 문장을 `sentence`로 한 번 더 보내고 있어 고쳤다(`response.refused`일 때만 서버 문구를 보냄).
- 이미 있던 것: 빈 서명 키 = 미설정, 문장 길이 1~1000자·URL·이모지 검사, 되묻기 문장의 URL 검사, `SpokenSentence`·`ChatResponse`에 길이 제한 없음. 저장된 대화의 `speech`(`chat_service.list_messages`)는 충돌 없이 소리로 듣기 쪽 것이 들어왔다.
- 버린 것
  - 소리로 듣기 쪽 프롬프트 문구(1.6.3 기반)와 거절 문장 처리(문장이 문자열이 아니면 오류): 검사 쪽 1.7.2와 거절 처리를 그대로 썼다.
  - 검사 쪽 `config.py`의 옛 TTS 설정(`TTS_VOICE_KO`·`TTS_VOICE_EN`, 중복 `tts_secret`·`tts_free_chars_per_month`): 소리로 듣기 쪽 성별 목소리 설정과 겹쳐 ruff가 잡았다. 코드에서 쓰는 곳이 없다.
  - 소리로 듣기 쪽 `test_docent_stream.py` 도우미(`_rag_events`): 검사 쪽 도우미(`_rag`)를 두고, 소리로 듣기 쪽 테스트 9건(문단 넘기기, 40문장, 형식 오류 4가지, 나간 문장 보존, 중간 추가 키, 로그 구분)을 그 도우미로 옮겼다. 대조 검사로 버린 문장의 문단 넘기기 테스트를 JSON·스트리밍에 1건씩 더했다.
- 검증
  - 백엔드 `pytest` 539 통과, ruff 통과, `alembic heads` 하나(`20261209_0017`). 검사 쪽에는 새 마이그레이션이 없었다. 마이그레이션은 실행하지 않았다.
  - 프런트는 소리로 듣기 쪽 그대로다. `flutter gen-l10n` 뒤 `flutter analyze` 문제 없음, `flutter test --platform chrome` 31 통과. `chatStream`이 읽는 `sentence`(`text`·`lang`·`sig`)와 `done`(`ChatResponse`+`speech`)은 합친 백엔드가 보내는 것과 같다.
  - 유료 API(`eval_docent`·`eval_verifier`)는 실행하지 않았다.
- 미확인: 1.7.3의 문단 지시가 실제 답변과 대조 검사 통과율에 주는 영향(평가 미실행).
- 다음 작업(순서대로)
  1. 사용자 승인 후: `eval_docent`(1.7.3, 검사 켬)로 1.7.2 결과와 비교한다.
  2. 병합 전 `/codex:review`. 이후 `main` 병합 → 배포(백엔드 먼저) → 실제 휴대폰 확인. 푸시 안 함.

## 2026-12-13 합친 버전 품질 평가 (Claude Code, 사용자 지시, 브랜치 `feat/read-aloud-verified`)
- 실행: 커밋 `40091cf`, 답변 규칙 `docent-grounded-1.7.3`, 답변·검사 모델 `claude-sonnet-5-5`, 검사 규칙 `docent-verifier-1.1.1`. 결과 `docs/eval-runs/2026-12-13-merge-1.7.3`(깃 밖), 빠진 문장 표 `dropped.md`. 비교 대상은 `2026-12-13-verifier-1.1.1`(규칙 1.7.2).
- 자동 검사 통과: 한국어 39문항 36 → 37(`fact-005`; 지난번 실패는 검사 호출 연결 오류였고 대조 검사 브랜치에서 이미 고침), 맥락 33 → 33, 영어 47 44 → 46(`en-002`, `en-008`). 실행 오류 0.
- 빠진 문장: 한국어 33/362(9.1%) → 38/353(10.8%), 영어 28/162(17%) → 38/170(22%). 두 실행 차이를 Fisher 검정으로 보면 p=0.53(한국어), 0.27(영어)로 실행마다 생기는 흔들림과 구별되지 않는다. 합치면서 바뀐 답변 규칙은 문단 표시 한 줄뿐이고 검사 규칙은 그대로다.
- 빠진 원인(한국어+영어 76문장): 규칙 2(기관 표시 없는 문장을 "반 고흐 미술관에 따르면"처럼 기관의 말로 전함) 56, 규칙 5(자료가 잇지 않은 "…이므로", "therefore" 인과) 18, 규칙 1(자료에 없음) 2. 규칙 2가 1.7.2 평가 때와 같은 으뜸 원인이다.
- 검사기의 흔들림: 한국어에서 "자료에 따르면 …"으로 시작한 문장이 지난번 10개 모두 통과, 이번 9개 중 4개가 규칙 2로 빠졌다. "자료"는 기관이 아닌데 기관 표시로 본 판정이 섞였다(검사 규칙에 "자료에 따르면"을 어떻게 볼지 적혀 있지 않음).
- 문단: "깊게"·맥락 문항 13개 답변이 문단으로 나뉘었다(지난번 0).
- 다음 작업(사용자 결정): ① 답변 규칙에서 "자료에 따르면"·기관 이름 붙이기를 어떻게 다룰지(규칙 2 감소) ② 검사 규칙에 "자료에 따르면"은 기관 표시가 아니라고 적을지 ③ 병합·배포.


## 2026-12-13 검사 규칙 1.3.0 통합과 평가 중단 (Claude Code, 브랜치 `feat/read-aloud-verified`)
- 다른 세션과 검사 규칙 버전 충돌: `docs/troubleshooting-2026-12-13-verifier-version-collision.md`. 최신 `feat/sentence-verification`(1.2.1)과 main을 합쳤고 이쪽 규칙은 `docent-verifier-1.3.0`(기준 7 모호한 출처 구절, speaker 규칙), 답변 규칙 `docent-grounded-1.7.4`. 검사기 시험 세트 180문장(사용자 확정 정답). pytest 562, ruff, flutter analyze·test 31 통과. 커밋까지, 푸시 안 함.
- 평가 도중 Anthropic API 크레딧 소진: `docs/troubleshooting-2026-12-13-anthropic-credit-exhausted.md`. 검사기 평가는 123/180문장만 유효, 전체 답변 평가는 무효.
- 다음 작업: ① 사용자: Anthropic 크레딧 충전 ② 남은 57문장 검사기 평가 + 전체 답변 평가 재실행 ③ 거절 문장에도 기준 7을 적용할지 사용자 결정.

## 2026-12-13 전시 검토용 접근 · 월요일 배포 준비 (Claude Code, 브랜치 `feat/exhibition-review-access`)
- 계기: 박물관 검토자가 전시장 반경 300m 밖이면 홍보용 3점만 보인다. 사용자 지시로 "배포하고 거의 완벽한 상태로" 제안을 보내기 위해 검토용 접근을 추가했다.
- 변경(커밋 `6a6d7ee`): `POST /api/x/{slug}/review-enter`, 환경변수 `EXHIBITION_REVIEW_CODE`(없으면 404), 통행증 12시간, 로그인·관람 기록 없음. 프론트는 `/#/exhibition/<slug>?review=<코드>`를 받는다. 12-03 "QR·코드로 잠금을 풀지 않는다" 결정과 충돌하므로 이 코드는 박물관에만 보내는 기간 한정 용도다(사용자 결정 필요, 아래).
- 검증: pytest 564, ruff, flutter analyze·test 31. 로컬 API로 잠금·틀린 코드 403·맞는 코드 12점 확인(`docs/troubleshooting-2026-12-13-exhibition-db-migration.md`).
- 발견·조치: 전시 DB가 `0015`에 머물러 500 → 전시 DB에 `0016`·`0017` 적용.
- 준비물(깃 밖, `proposals/yi-in-sang-2026/`): `제안서-v2.md`, `메일-본문.md`, `검수용-13건.md`, `월요일-작업표.md`.
- 미완료: 이인상 해설 13건 승인(사용자), 병합 전 Codex 리뷰, 크레딧(-US$2.62, 결제 수단 없음), 배포 전체, 도슨트 대화 확인, 발신 정보.
- 결정 필요: 검토용 코드 예외를 DECISIONS에 기록할지, "광고·유료 없음" 문구 범위.

## 2026-12-13 전체 답변 평가 1.2.1 — 크레딧 부족으로 무효 (Claude Code)
- 중간부터 API 400 "credit balance is too low". 실행 오류 한국어 2·맥락 8·영어 9문항, 호출 실패로 탈락한 문장 9개. 결과 비교 불가(기록 7-1e). 코드 변경 없음.
- 다음 작업(사용자만 가능): API 크레딧 충전. 충전 뒤 같은 평가를 다시 돌리고 빠진 문장을 원문과 대조한다(`docs/eval-runs/2026-12-13-full-verifier-1.2.1`에 다시 쓰면 된다).

## 2026-12-13 문단별 출처 표시 · 주체 언급 범위 축소 (Claude Code, 사용자 지시)
- 결정: `docs/DECISIONS.md` 2026-12-13 "출처는 문단 아래에 표시하고…". 브랜치 `feat/sentence-verification` 커밋 `da8e011`, `937018e`(병합·푸시 안 함).
- 서버: 답변 JSON 문장에 `paragraph`(정수) 추가. `answer`는 문단을 빈 줄로 나누고, `sources[].paragraphs`에 그 문서가 근거가 된 문단 번호(1부터)가 실린다. SSE `sentence` 이벤트와 `speech[]`에도 `paragraph`가 붙는다. 문장이 검사에서 빠지면 남은 문장 기준으로 문단 번호를 다시 센다. 저장된 대화는 `sources` 스냅숏에 `paragraphs`가 함께 저장되므로 DB 변경이 없다(이전 대화는 빈 목록).
- 규칙: 프롬프트 `1.8.0`(사실은 기관 이름 없이, 견해·엇갈리는 내용만 주체 표시, 기관 표시는 그 절에만 해당, 사조 설명과 작품 묘사를 잇지 않음). 검사 규칙 `1.4.0`(7번 추가, `context-029`·`context-004` 문장을 fail 예로 추가). 1.3.0은 `../Docentalk-merge`가 쓰고 있어 건너뛰었다.
- 화면(`frontend/lib`): `sentence` 이벤트를 받아 문장 단위로 표시한다(이 브랜치는 `token` 이벤트를 보내지 않아 그동안 답이 끝날 때까지 아무것도 안 보였다). 문단이 둘 이상이면 문단마다 그 문단의 출처 번호(아래 출처 칩의 번호)를 작은 글씨로 붙인다. 한 문단 답은 기존처럼 아래 칩만 보인다.
- 검증: `pytest -q` 497 통과, ruff 통과, `flutter analyze` 문제 없음, `flutter test --platform chrome` 9개 통과(`flutter test`만 치면 `dart:js_interop` 때문에 로딩 실패 — 기존에도 같다). flutter는 `frontend/.vercel/cache/flutter/bin/flutter`, 작업 폴더에서는 먼저 `pub get`·`gen-l10n`이 필요하다.
- **미검증**: 새 규칙으로 실제 답변을 받아 보지 못했다. 전체 평가를 시작했으나 첫 문항부터 API 400 "credit balance is too low"로 실패해 중단하고 결과 폴더를 지웠다. 화면도 실제 서버에 붙여 보지 않았다(문단 번호 표시는 단위 테스트만).
- 다음 작업: ① (사용자) API 크레딧 충전 ② 전체 평가 재실행 후 기관 이름이 붙은 문장 수, 7번 규칙으로 빠진 문장, 2번 규칙 탈락(직전 39개)이 줄었는지 원문과 대조 ③ 서버를 띄워 Deep 답변에서 문단별 출처 번호 확인 ④ `../Docentalk-merge`(프롬프트 1.7.4, 검사 1.3.0)와 합칠 때 `prompts.py` 충돌 정리.

## 2026-12-13 NVIDIA 무료 API 모델 비교 (Claude Code, 사용자 지시)
- 무료 여부: NVIDIA 공식 FAQ(docs.api.nvidia.com/nim/docs/product)가 개발자 프로그램 회원에게 NIM 엔드포인트를 프로토타이핑·연구·개발·시험 용도로만 무료 제공한다고 한다. 사용자가 결제수단을 입력한 적이 없다고 확인했다. 계정 화면은 로그인이 필요해 직접 보지 못했다. 한도는 분당 40회라는 포럼 글만 있고 공식 문서에서 찾지 못했다.
- 구현(`main` 커밋 `3a2bbbd`, `b638573`): `LLM_PROVIDER=nvidia`이면 `docent/service.py` `generate`, `docent/scope.py`, `services/collection_assistant.py`가 `app/clients/nvidia_client.py`(httpx, `response_format=json_object`)로 간다. 기본값 `claude`라 운영 동작은 같다. `stream.py`(스트리밍)는 아직 Claude 전용. `eval_docent.py`는 manifest에 provider를 적는다. 환경변수: `NVIDIA_API_KEY`, `NVIDIA_MODEL`, `NVIDIA_TIMEOUT`.
- 평가(프롬프트 1.6.6, 한국어 39문항, 1회): 결과는 `docs/eval-runs/2026-12-13-nvidia-*`(gitignore라 로컬에만 있음). 기준은 `2026-12-12-brackets-1.6.6`(Sonnet 5.5). 근거 없는 단정은 laguna-xs-2.1(`evidence-002` "행복했어"), 사실 오류는 nemotron-3.5-lightning(`prompt-002` 그린 시기를 5월로, 자료는 5월은 임대·9월에 그림), 실행 오류는 nemotron-3.5-super(`fact-009` 검증 오류 503). 사람의 의미·출처 대조와 반복 측정은 하지 않았다.
- 미완료: 범위 판단 단독 비교, 영어 세트, 예비 전환(fallback) 로직, 약관상 실서비스 예비 경로 가능 여부 확인.

## 2026-12-16 문단별 출처 화면 확인 · 규칙 모순 수정 (Claude Code)
- 화면 확인: 실제 서버(TiDB·Chroma 검색)에서 모델 출력만 고정 문장으로 바꾸고 웹 빌드(`ARTLOG_DEMO=false`)를 붙여 《베토벤 프리즈》 Deep 답변을 봤다. 문장이 하나씩 나오고, 근거 없는 문장은 빠지고, 문단 끝에 `1` / `2` / `1 · 2`가 붙으며 아래 칩 "1 · 벨베데레 미술관", "2 · 레오폴트 미술관"과 맞는다. 비로그인·한국어만 봤다.
- 규칙 수정(`8a4af22`, 프롬프트 1.9.1·검사 1.5.1): 답변 규칙은 주체가 적히지 않은 해석을 "자료에 전하는 해석"이라고 말하라는데 검사 기준 8(어느 자료인지 밝히지 않는 출처 구절)이 그 문장을 떨어뜨릴 수 있었다. 양쪽에 예외로 적었다. pytest 573·ruff 통과.
- 미검증: Anthropic 크레딧이 여전히 부족해(12-16 호출 400) 새 규칙의 실제 답변 평가는 못 했다.
- 다음 작업: (사용자) 크레딧 충전 → 전체 평가(한국어·맥락·영어) 후 현재 DB와 대조.

## 2026-12-17 NVIDIA 병행안 C: 시험 단계는 NVIDIA super로 기능 확인, 호출 이력 기록 (사용자 지시)
- 병행안 4가지(C 환경 분리 / A 역할 분담 / B 예비 전환 / E 평가 심판 분리)를 비교해 C를 택했다(`docs/DECISIONS.md` 2026-12-17). 근거: 코드 변경이 가장 적고 NVIDIA 무료 약관(프로토타이핑·시험 용도) 안이다. A는 범위 판단 단독 비교 뒤, B는 약관 확인 뒤에만 다시 본다.
- 구현:
  - `docent/service.py`: `answer`의 자료 이후 부분을 `grounded_answer(db, art, body, docs, user_id, lang)`로 분리.
  - `docent/stream.py`: RAG 경로에서 `llm_provider == "nvidia"`이면 Claude 스트림 대신 `grounded_answer`를 불러 완성 답을 문장 단위로 송출. `keepalive(events, every=15)`가 이벤트 공백 15초마다 `None`을 끼우고, 두 스트림 라우트(`routes/chat.py`, `routes/exhibition_sites.py`)가 이를 SSE 주석 `: keepalive`로 내보낸다. 이유: 화면(`frontend/lib/api/artlog_api.dart`)은 응답 헤더 45초, 줄 사이 공백 45초면 끊는데, keepalive 없이는 헤더가 첫 문장과 함께 나가 super의 40~62초 대기에 걸렸다(측정: 헤더 40.7초). keepalive 뒤에는 헤더 15.0초, 문장 28.6초.
  - `clients/nvidia_client.py`: 호출마다 `{ts, model, task(스키마 이름), attempts, status, finish_reason, usage, seconds, error}` 한 줄 JSON을 서버 로그와 `NVIDIA_CALL_LOG` 파일에 덧붙인다. 설정 `nvidia_call_log`(`core/config.py`), `.env.example`에 `LLM_PROVIDER`·`NVIDIA_MODEL`·`NVIDIA_CALL_LOG` 추가.
  - 로컬 `.env`에 `LLM_PROVIDER=nvidia`, `NVIDIA_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b`, `NVIDIA_CALL_LOG=<repo>/docs/eval-runs/nvidia-calls.jsonl`(git 제외)을 넣었다. **운영(Railway)에는 넣지 않는다.**
- 검증: pytest 576(새 테스트 3: NVIDIA 스트림 분기, keepalive, 호출 이력 줄), ruff 통과. 로컬 서버(8010, `SSL_CERT_FILE=$(uv run python -m certifi)` 필요 — HANDOFF 위 "로컬 TLS 주의"와 같은 문제)에서 작품 17(《죽은 어머니 I》)로 4문항 실호출: 답변 3건 모두 문장 송출·done 수신, 규칙 거절 1건(저녁 메뉴)은 2초. 호출 이력 8줄 기록(ScopeDecision 1.8~32.6초, GroundedAnswer 6.7~37.8초; 추론 토큰 141~4020). Flutter 화면으로도 확인했다(아래).
- 화면 확인(2026-12-17, 사용자 지시): 8000번 서버를 새 코드로 다시 띄우고(`SSL_CERT_FILE` 필요), `frontend/build/web`을 `ARTLOG_DEMO=false`·`API_BASE_URL=http://127.0.0.1:8000`로 다시 빌드해 5173에서 띄웠다(이전 5173 미리보기 빌드는 덮어썼다. 미리보기로 되돌리려면 `.dart-defines.local.json`으로 다시 빌드). 작품 52 《발리 노이칠의 초상》에 "이 그림은 언제 그렸고, 자화상과 짝이라는 건 무슨 뜻이야?"를 보내 약 29초 뒤("도슨트가 답변하고 있어요…" 표시 유지, 타임아웃 없음) 1912년·《꽈리 열매가 있는 자화상》과 한 쌍·"똑같은 감정을 말한다는 뜻은 아니며"까지 작품 해설대로 답했고 출처 칩 "1 · 레오폴트 미술관", "2 · 레오폴트 미술관"이 붙었다. 콘솔 오류는 위키미디어 이미지 CORS뿐(기존 문제, API와 무관). 이력 파일은 10줄(ScopeDecision 2.3초, GroundedAnswer 23.5초 추가).
- 스타일별 화면 확인(2026-12-17, 사용자 지시, 같은 작품 52): **쉬움** "그림에서 어디부터 보면 좋아?" → 약 18초(범위 3.1 + 답변 14.4), 4문장 1문단, "먼저 발리의 기울어진 머리와 화면 밖을 향한 눈을 살펴보세요. …", 출처 칩 1개. **깊게** "나무판에 유채로 그린 기법과 색의 균형이 … 어떤 효과를 내는지" → 약 55초(범위 2.0 + 답변 52.8, 추론 토큰 4701), 2문단으로 나뉘고 문단마다 출처 표시 "1", 하단 칩 "1 · 레오폴트 미술관". "레오폴트 미술관은 이러한 색의 배치를 안정된 조화와 긴장·차분함의 균형으로 설명합니다"처럼 해설대로 답했다. 55초 대기 중 keepalive 3회로 화면이 끊기지 않았다. 이력 파일 14줄.
- 이력 읽는 법: `python3 -c "import json,sys;[print(r['ts'],r['task'],r['seconds'],r.get('status'),r.get('error','')) for r in map(json.loads,open('docs/eval-runs/nvidia-calls.jsonl'))]"`. 질문 본문은 기록하지 않는다.
- 미완료: super의 동시 부하(429) 시험, 범위 판단 단독 비교(A의 전제), NVIDIA 약관 원문 확인(B의 전제). 모드별 스타일 배치(C2)는 여전히 Claude 기준선이 없어 미결.

## 2026-12-17 이인상전 시연화면(정적 빌드) · 홍보용 작품 후보 (Claude Code, 사용자 지시)
- 지시: "제안서에 전시장에서 열리는 화면 시안으로 보낼 별도 시연화면 빌드해" + 미리보기(홍보용) 작품을 3점에서 더 넣을 수 있는지.
- 시연화면 방식(Claude의 판단): 서버 없이 올릴 수 있는 **정적 사이트**. 미리보기 모드(`ARTLOG_DEMO=true`, `AUTH_PROVIDER=none`)로 빌드하고, 운영 API 응답(열린 상태의 전시 12점·작품 상세·이미지)을 `api/.../index.html` 파일로 저장해 같이 둔다. 정적 서버가 `api/x/yi-in-sang-2026` 요청을 폴더의 `index.html`로 내주는 점을 이용한다(python http.server·Vercel). 해설 데이터는 저장소·일반 빌드에 들어가지 않는다(전시 자료는 계속 `proposals/`에만).
- 코드 변경(`07c1b18`): `frontend/lib/docent_conversation.dart` — 미리보기 모드이면 전시 작품 대화도 서버 대신 미리보기 답변(`ArtlogState.ask`, 해설 본문 + "미리보기 답변입니다" 안내)을 쓴다. 전에는 `exhibition == null`일 때만이라 전시 대화가 실패했다. 운영(`ARTLOG_DEMO=false`)은 영향 없음. 테스트 1개 추가(서버 호출 0회, 답에 제작 시기 포함). `flutter test --platform chrome test/docent_conversation_test.dart` 8개 통과, `flutter analyze` 문제 없음.
- 산출물(깃 제외): `proposals/yi-in-sang-2026/demo/` — `web/`(올릴 완성본, 80MB), `static/api/`(JSON·이미지 2.5MB), `captures/`(캡처 5장: 목록·작품·대화 모바일, 작품·메인 데스크톱), `README.md`(다시 만들기·올리기 절차). JSON은 임시 로컬 API(8012, `EXHIBITION_DIRS=proposals/yi-in-sang-2026`, 임시 검토용 코드)에서 받았고 서버는 껐다.
- 화면 확인(agent-browser, `http://127.0.0.1:5185`): 전시 화면에 12점이 관람 순서로 열림(수석도·구룡연은 "지금은 걸려 있지 않아요"와 일정 표시), 〈설송도〉 상세에 해설 전문·이미지 출처·공공누리 표시, "눈은 어떻게 그린 건가요?" → 해설 본문으로 된 미리보기 답변 + 출처 칩 + "미리보기 답변입니다" 안내, 메인에 "지금 열리는 전시 · 예시" 배너. 5185는 켜 둔 상태다(`python3 -m http.server 5185 --directory proposals/yi-in-sang-2026/demo/web`).
- 제안서·메일(`제안서-v2.md`·`메일-본문.md`): "전시장 안 화면 시안(별도 시연화면): [시연화면 주소]/#/exhibition/yi-in-sang-2026" 줄과 "답변은 해설로 준비한 안내문" 설명을 넣었다. 주소는 올린 뒤 채운다.
- 홍보용(미리보기) 작품 후보 조사: 12점 모두 공공누리 제1유형 소장품이고 박물관 전시 페이지 '전시품 목록'(22점, 소장품 번호)에 있다. 박물관이 **이미지와 함께 공개**한 것은 전시 페이지 이미지 5점(송계누정도·이인상 초상·수석도·선면산음도상·화심유원도)과 보도자료(2026-11-27, 도 1~9) 언급작(이인상 초상·원령첩·설송도·수석도·구룡연·검선도·화심유원도·송변청폭도·난정서·전서). 현재 홍보용 3점(초상·원령첩·설송도) 외 **추가 후보 6점: 수석도·구룡연·화심유원도·송변청폭도·송계누정도·선면산음도상**. 간찰·서화첩·청호녹음도 3점은 목록에만 있고 박물관이 따로 내세우지 않아 현장 전용으로 두는 쪽을 권한다. 적용은 `exhibitions.json`에 `"promo": true` 추가 → 전시 DB에 `load_exhibitions`(운영이 같은 TiDB를 읽으므로 곧바로 운영 반영) — 사용자 승인 대기.
- 문제 기록: `docs/troubleshooting-2026-12-17-demo-console-null-check.md`(콘솔 널 체크 오류, 기존 문제), `docs/troubleshooting-2026-12-17-chrome-mcp-conflict.md`(Chrome MCP 충돌 → agent-browser 사용).
- 다음 작업: ① (사용자) 시연화면 호스팅 선택(Vercel 새 프로젝트에 `demo/web` 폴더 업로드 등 `demo/README.md`) → 주소를 제안서·메일에 채움 ② (사용자) 홍보용 6점 추가 승인 ③ 콘솔 널 체크 오류 위치 확인(프로파일 빌드).
