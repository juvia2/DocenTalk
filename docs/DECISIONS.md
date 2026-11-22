# DECISIONS

## 2026-11-11 팀 프로젝트를 개인 레포로 분리
- 팀 레포(SKN35-3rd-1Team) 클론 후 `origin` 제거. 새 개인 GitHub 레포를 만들어 연결한다.
- 하드코딩된 팀 값(Firebase 기본 프로젝트 ID, User-Agent, 평가 URL, 패키지명)을 제거/자리표시자로 교체했다.
- 팀 시절 기록(README 소개문, docs/test-result.md, frontend/docs/firebase-vercel.md, docs/eval/*.json)은 이력으로 남긴다.

## 2026-11-11 모바일 앱 출시 보류
- 비용(Apple/Google 개발자 계정 등) 때문에 앱 출시는 하지 않는다. 모바일은 웹(반응형/홈 화면 추가)으로만 운영한다.
- `frontend/`에 android/ios 플랫폼을 추가하지 않는다. 나중에 필요하면 `flutter create --platforms=android,ios` 후 Firebase 앱 등록·서명 키를 준비한다.

## 2026-11-11 답변 생성은 Claude, 임베딩은 OpenAI 유지
- 도슨트 답변·컬렉션 도우미·범위 판단 등 챗 생성은 OpenAI(gpt-4.1-mini)에서 Claude API로 옮긴다. 초기 모델은 `claude-haiku-5-5`, 근거 검증 품질이 부족하면 `claude-sonnet-5-5`.
- Claude Max 요금제의 월 $100 API 크레딧을 쓴다 (claude.ai Settings > Billing > API credits에서 Console 조직 연결, 카드 불필요). 서버에는 Console에서 발급한 API 키를 쓴다. 크레딧 소진 시 다음 결제 주기까지 요청이 중단된다.
- 임베딩은 OpenAI `text-embedding-3-small`(1536차원) 유지. Anthropic은 임베딩 모델이 없고, DB의 `VECTOR(1536)` 컬럼과 기존 벡터를 바꾸면 마이그레이션과 전체 재색인이 필요하다.

## 2026-11-11 Claude 전환 세부 방식
- LangChain 구조를 유지하고 `ChatOpenAI` → `ChatAnthropic`(langchain-anthropic)만 바꿨다. 공식 SDK 직접 호출로 다시 쓰지 않은 이유: 기존 LCEL 스트리밍(`model | JsonOutputParser`)과 테스트 구조를 그대로 쓰기 위해서.
- 구조화 출력은 `with_structured_output(..., method="json_schema")`(Claude 네이티브 structured outputs). 기본값인 강제 tool 호출은 thinking이 켜진 모델과 Sonnet 5.5에서 거부되므로, 나중에 `claude-sonnet-5-5`로 올려도 코드 변경이 없게 했다.
- `temperature`를 보내지 않는다. Haiku/Sonnet 5.5는 기본값이 아닌 sampling 값을 400으로 거부한다. `max_tokens=8192` 명시(미지정 시 모델 최대치가 들어가 비스트리밍 요청이 거부될 수 있음, thinking 토큰도 여기에 포함).
- 검색 단계(`retrieve()`, OpenAI 임베딩)의 `except openai.APIError`는 유지하고, 생성 단계만 `anthropic.APIError`로 잡는다.

## 2026-11-22 평가셋을 재구축 데이터 작품으로 교체
- 사용자 결정: rag-eval.json 중 재구축 뒤 없는 작품·문서를 가리키던 18문항을 현재 데이터로 옮긴다.
- 대체 작품은 검수를 마친 문서(needs_review=false)가 있는 작품에서 고르고, 문항의 유형·시험 의도·금지 문구를 유지한다.
- 교체 뒤 점수는 팀 버전 "거절 정확도 0.63"과 같은 문항으로 잰 값이 아니므로, 전후 비교에는 이 사실을 함께 적는다.
