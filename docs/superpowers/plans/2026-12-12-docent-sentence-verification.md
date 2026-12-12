# 도슨트 답변 문장 대조 검사 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 답변의 문장마다 그 문장이 댄 자료와 내용을 대조해, 자료와 다른 문장은 화면에도 소리에도 내보내지 않는다.

**Architecture:** 문장 목록 답변 형식(`2026-12-09-docent-answer-tts.md` Task 1~3) 위에 검사 모델 호출을 얹는다. `check_sentence`(자료 번호·URL)를 통과한 문장마다 `verify_sentence`를 동시에 부르고, 답변의 문장 순서대로 통과한 문장만 내보낸다. 검사 판정과 순서 처리는 가짜 검사기로 단위 테스트한다.

**Tech Stack:** FastAPI, langchain-anthropic(`ChatAnthropic.with_structured_output(..., method="json_schema")`), asyncio, pytest.

**Spec:** `docs/superpowers/specs/2026-12-12-docent-sentence-verification-design.md`

## Global Constraints
- 먼저 `docs/superpowers/plans/2026-12-09-docent-answer-tts.md`의 Task 1~3을 그 계획대로 끝낸다(Task 0). 이 계획은 그 Task 2·3이 만든 `check_sentence`, `assemble`, `validate_response`, `sentence` 이벤트를 쓴다.
- 새 Python 패키지를 추가하지 않는다.
- 검사를 거치지 않은 문장을 내보내지 않는다. 검사 호출이 실패하면 한 번 다시 묻고, 그래도 실패하면 그 문장은 불합격이다.
- 불합격 문장은 다시 쓰지 않고 건너뛴다. `logger.warning`에 문장(앞 80자), 기준 번호, 이유를 남긴다.
- 모든 문장이 불합격이면 `no_evidence(lang)` 한 문장, `refused=True`.
- 서버가 정해 둔 문구(직접 답변, 범위 밖, 근거 없음)와 거절 답변은 검사하지 않는다.
- 설정 `verifier_model`(`VERIFIER_MODEL`), 기본값은 빈 문자열(꺼짐). 빈 값이면 검사 모델을 부르지 않고 Task 0의 동작 그대로다. 켤 때는 `claude-sonnet-5-5`를 준다. 사용자가 승인하기 전에 배포돼도 검사가 저절로 켜지지 않게 기본을 꺼 둔다.
- 한국어·영어 답변을 똑같이 검사한다. 검사 문장은 한국어 한 벌만 둔다.
- 운영은 사용자가 평가 표를 보고 승인하기 전까지 `VERIFIER_MODEL` 빈 값이다. 운영 배포는 사용자 승인 후.
- `data/`, `docs/eval/*.json`, 팀 시절 문서는 고치지 않는다. 비밀값은 출력·커밋하지 않는다.
- 테스트: `cd backend && UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 pytest -q`, 린트(루트에서): `UV_PROJECT_ENVIRONMENT=$HOME/venv-docentalk uv run --python 3.12 ruff check backend`.

## Review Focus
1. 뒤 문장의 판정이 앞 문장보다 먼저 끝나도 화면에는 답변의 문장 순서대로 나간다 → Task 3 `test_sentences_are_emitted_in_answer_order_when_later_verdict_returns_first`.
2. 검사 모델이 두 번 다 실패하면 그 문장은 나가지 않고, 다른 문장은 정상으로 나간다 → Task 1 `test_two_failures_reject_the_sentence`, Task 3 `test_verifier_error_drops_only_that_sentence`.
3. 관람객이 답변 도중 화면을 떠나거나 모델 스트림이 끊기면 아직 돌고 있는 검사 호출이 취소된다(요금이 계속 나가지 않는다) → Task 3 `test_pending_checks_are_cancelled_when_stream_fails`.
4. 한 자료 번호에 검색 조각이 여러 개면 전부 검사 입력에 들어가고, 문장이 대지 않은 자료는 들어가지 않는다 → Task 1 `test_payload_has_every_chunk_of_cited_documents_only`.
5. `VERIFIER_MODEL`이 빈 값이면 검사 모델을 한 번도 부르지 않고 Task 0과 같은 결과가 나온다 → Task 2 `test_empty_verifier_model_skips_verification`.

---

### Task 0: 문장 목록 답변 형식 (선행)

- [ ] `docs/superpowers/plans/2026-12-09-docent-answer-tts.md`의 Task 1, 2, 3을 그 계획의 단계대로 실행하고 커밋한다. Task 4 이후(음성 합성, 프론트)는 이 계획의 범위가 아니다.
- [ ] 전체 백엔드 테스트·ruff 통과 확인.

### Task 1: 검사 문장과 검사 호출

**Files:**
- Create: `backend/app/docent/verify.py`
- Modify: `backend/app/core/config.py`(`verifier_model`), `backend/app/rag/prompts.py`(`VERIFIER_RULES`, `VERIFIER_VERSION`, 답변 규칙 한 줄), `.env.example`, `infra/README.md`
- Test: `backend/tests/test_docent_verify.py`, `backend/tests/test_prompts.py`

**Interfaces:**
- Produces:
  - Settings: `verifier_model: str = Field(default="", validation_alias="VERIFIER_MODEL")`.
  - `VERIFIER_VERSION: Final = "docent-verifier-1.0.0"`, `VERIFIER_RULES: Final`(아래 글 그대로).
  - `class Verdict(BaseModel)`: `verdict: Literal["pass", "fail"]`, `rule: int`, `reason: str`. `rule`은 0(통과), 1~5(기준 번호), -1(검사 호출 실패).
  - `verification_enabled() -> bool` — `anthropic_api_key`가 있고 `getattr(settings, "verifier_model", "")`가 빈 문자열이 아니면 True(기존 테스트의 가짜 설정에는 이 필드가 없다).
  - `verifier_payload(text: str, document_ids: Sequence[int], docs: Sequence[Document], earlier: Sequence[str], context: dict) -> dict` — `context`는 `grounding.context(...)`의 반환값. 결과 키: `artwork`(context 그대로), `question`, `history`, `earlier_sentences`, `sources`(`document_ids`에 든 문서의 검색 조각 전부, 각 `document_id`·`title`·`source_name`·`annotation`·`text`), `sentence`.
  - `async def verify_sentence(payload: dict) -> Verdict` — `ChatAnthropic(model=settings.verifier_model, timeout=8, max_retries=0, max_tokens=1024)`. 예외·형식 오류면 한 번 다시 부르고, 또 실패하면 `Verdict(verdict="fail", rule=-1, reason=f"error: {type(exc).__name__}")`.
  - `def verify_sentences(payloads: list[dict]) -> list[Verdict]` — 동기 경로용. `asyncio.run`으로 `verify_sentence`를 동시에 돌리고 입력 순서대로 돌려준다.
  - 모델을 만드는 곳은 `_model()` 한 함수에 둔다(테스트가 가짜로 바꾼다).
- 답변 규칙 추가(`SOURCE_AND_COPY_RULES`, 1.6.6의 괄호 규칙 다음 줄), `PROMPT_VERSION = "docent-grounded-1.6.7"`:
  `- 자료가 '서비스의 정리', '서비스의 해석', '서비스의 요약'이라고 밝힌 내용과 '감상 포인트'의 내용은, 그 내용을 말하는 문장 안에서 서비스의 것임을 밝힙니다. 표시를 다음 문장으로 미루지 않습니다.`

`VERIFIER_RULES`:
```
당신은 미술관 도슨트 답변을 자료와 대조하는 검수자입니다. 'sentence' 한 문장이 'sources'에 근거하는지 판정합니다. 답변은 한국어일 수도 영어일 수도 있고, sources는 한국어입니다.

'artwork'는 지금 보는 작품의 기본 정보이고 근거로 쓸 수 있습니다. 'question', 'history', 'earlier_sentences'는 근거가 아닙니다. sentence의 '그', '두 사람', '이는', '네, 맞습니다' 같은 말이 누구·무엇을 가리키는지 풀 때만 씁니다. 바로 앞 문장에 나온 사람이 우선입니다. 그렇게 푼 대상으로 sources와 대조합니다.

sources에서 누가 한 말인지는 이렇게 읽습니다.
- '○○는 …라고 설명한다', '○○에 따르면'이 붙은 문장은 그 기관·사람의 말입니다.
- 문장 끝 괄호 안에 기관 이름이 있으면, 예를 들어 '…여기에 속했다(테이트).', 그 문장은 그 기관의 말입니다.
- 둘 다 없는 문장은 서비스가 간추린 문장입니다. 바로 앞뒤 문장에 기관이 나와도 그 기관의 말이 아닙니다.
- source_name은 그 문서가 참고한 기관의 목록일 뿐입니다.
- annotation이 '감상 포인트'인 조각은 서비스가 덧붙인 해석·관람 제안입니다.

아래 가운데 하나라도 해당하면 fail입니다.
1. 문장이 말하는 사실·평가·해석이 sources와 artwork에 없다. (표현만 바꿔 말한 것은 괜찮다.)
2. 문장이 기관이나 사람의 말로 전했는데, sources에서 그 내용을 말한 주체가 다르다. 서비스가 간추린 문장을 기관의 말로 옮긴 것, 기관마다 따로 적힌 설명을 '두 기관은', '같은 자료들은'으로 합쳐 한 주체의 말처럼 전한 것도 여기에 든다.
3. 누가 무엇을 했는지, 누구에 대한 평가인지가 sources와 다르다. sources가 한 사람에게만 붙인 평가를 다른 사람이나 여러 사람에게 붙인 것, sources가 '예로 든다'고만 한 대상에 '대표', '처음', '가장' 같은 평가어를 붙인 것도 여기에 든다.
4. sources가 '서비스의 정리', '서비스의 해석', '서비스의 요약'이라고 밝힌 내용이나 감상 포인트의 내용을 전하면서, 이 문장 안에 서비스의 것이라는 표시가 없다. 감상 포인트를 미술관의 말로 전한 것도 여기에 든다.
5. sources에 없는 연결·비교·인과·추론을 덧붙였다. 두 자료에 각각 있는 내용을 '겹친다', '맞닿는다', '같은 원리다', '그래서', '그 맥락에서'로 이었는데 sources가 그렇게 잇지 않았다면 fail이다.

사실 주장이 없는 문장(되묻기, '자료에서 확인되지 않는다'는 안내)은 pass입니다.
rule에는 pass면 0, fail이면 해당 기준 번호를 적습니다. reason에는 판정의 근거를 한국어 한 문장으로 적고, fail이면 sources의 해당 문장을 그대로 인용합니다.
```

- [ ] **Step 1: 실패하는 테스트 작성** (`test_docent_verify.py`; `_model`을 가짜로 바꿔 차례로 결과·예외를 내게 한다)
```python
def test_payload_has_every_chunk_of_cited_documents_only():
    docs = [doc(4, "조각 가", annotation=None), doc(4, "조각 나", annotation="감상 포인트"), doc(9, "다른 문서")]
    p = verifier_payload("문장.", [4], docs, ["앞 문장."], {"artwork": {"title": "t"}, "question": "q", "history": []})
    assert [s["text"] for s in p["sources"]] == ["조각 가", "조각 나"]
    assert p["sources"][1]["annotation"] == "감상 포인트"
    assert p["sentence"] == "문장." and p["earlier_sentences"] == ["앞 문장."] and p["question"] == "q"

def test_pass_and_fail_are_returned_as_is(fake_model):      # 가짜가 Verdict(pass,0) / Verdict(fail,2)를 냄
def test_one_failure_then_pass_is_pass(fake_model):          # 예외 1회 → pass, 호출 2번
def test_two_failures_reject_the_sentence(fake_model):       # 예외 2회 → verdict == "fail" and rule == -1, 호출 2번
def test_verify_sentences_keeps_input_order(fake_model):     # 두 번째가 먼저 끝나도 결과 순서는 입력 순서
def test_verification_disabled_without_model_or_key(monkeypatch):
```
  `test_prompts.py`: `PROMPT_VERSION == "docent-grounded-1.6.7"`, 새 답변 규칙 문장이 `build_system_prompt()`에 있음, `"문장 끝 괄호" in VERIFIER_RULES`.
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현.** `.env.example`에 `VERIFIER_MODEL=`(빈 값, 주석: "claude-sonnet-5-5로 두면 문장 대조 검사를 켠다. 켜기 전 평가와 승인이 필요"), `infra/README.md` 환경변수 표에 한 줄.
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과 확인.**
- [ ] **Step 5: 커밋** `feat(docent): sentence verifier call and rules`

### Task 2: 스트리밍이 아닌 경로에 검사 넣기

**Files:**
- Modify: `backend/app/docent/grounding.py`(`validate_response`), `backend/app/docent/service.py`(`answer`의 RAG 분기)
- Test: `backend/tests/test_docent_grounding.py`, `backend/tests/test_docent_service_verify.py`(새 파일)

**Interfaces:**
- Consumes: Task 0 `check_sentence`, `assemble`; Task 1 `verifier_payload`, `verify_sentences`, `verification_enabled`, `Verdict`.
- Produces:
  - `validate_response(raw, docs, lang, verify: Callable[[list[tuple[str, tuple[int, ...]]]], list[Verdict]] | None = None) -> ChatResponse` — 거절이 아니면 `check_sentence`를 통과한 문장 목록을 `verify`에 넘기고, `verdict == "pass"`인 문장만 `assemble`한다. `verify`가 None이면 Task 0 동작. 불합격은 여기서 로그한다.
  - `service.answer`는 `verification_enabled()`일 때 `verify`를 만들어 넘긴다: 문장 i의 payload는 `verifier_payload(text, ids, docs, earlier=[앞 문장들의 text], context=context(...))`, 그 목록을 `verify_sentences`에 넘긴다. `earlier`에는 `check_sentence`를 통과한 앞 문장을 판정과 상관없이 모두 넣는다.

- [ ] **Step 1: 실패하는 테스트 작성**
```python
def test_failed_sentence_is_dropped_from_answer_sources_and_speech():
    raw = {"refused": False, "sentences": [{"text": "가.", "document_ids": [4]}, {"text": "나.", "document_ids": [9]}, {"text": "다.", "document_ids": [4]}]}
    verdicts = [Verdict(verdict="pass", rule=0, reason=""), Verdict(verdict="fail", rule=2, reason="x"), Verdict(verdict="pass", rule=0, reason="")]
    r = validate_response(raw, [doc4, doc9], "ko", verify=lambda items: verdicts)
    assert r.answer == "가. 다." and [s.document_id for s in r.sources] == [4]

def test_all_failed_gives_no_evidence():
def test_refused_answer_is_not_verified():                 # verify가 불리면 실패
def test_sentences_failing_check_sentence_are_not_sent_to_verify():
def test_empty_verifier_model_skips_verification(monkeypatch):   # service.answer: 가짜 verify_sentences 호출 0번, 답은 Task 0과 같음
def test_answer_passes_earlier_sentences_and_question(monkeypatch):  # 두 번째 payload의 earlier_sentences == ["가."], question == body.question
```
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현.**
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과 확인.**
- [ ] **Step 5: 커밋** `feat(docent): verify sentences on the JSON answer path`

### Task 3: 스트리밍 경로에 검사 넣기

**Files:**
- Modify: `backend/app/docent/stream.py`(RAG 분기)
- Test: `backend/tests/test_docent_stream.py`

**Interfaces:**
- Consumes: Task 0의 문장 완성 판단과 `sentence` 이벤트; Task 1 `verify_sentence`, `verifier_payload`, `verification_enabled`.
- 동작: 문장이 완성되어 `check_sentence`를 통과하면 곧바로 `asyncio.create_task(verify_sentence(payload))`를 만들고 순서 목록에 넣는다. 부분 결과를 받을 때마다, 그리고 스트림이 끝난 뒤, 목록의 맨 앞부터 판정이 끝난 문장을 꺼내 통과면 `sentence`를 내보내고 `passed`에 넣는다. 스트림이 끝난 뒤에는 남은 것을 순서대로 기다린다. 스트림 예외·취소 때는 `finally`에서 끝나지 않은 태스크를 모두 `cancel()`한다. `verification_enabled()`가 False면 Task 0 동작 그대로다.

- [ ] **Step 1: 실패하는 테스트 작성** (가짜 `verify_sentence`가 문장별 `asyncio.Event`를 기다렸다가 정해 둔 판정을 낸다)
```python
def test_sentences_are_emitted_in_answer_order_when_later_verdict_returns_first(...):
    # 문장 2의 판정을 먼저 풀고 문장 1을 나중에 푼다 → sentence 이벤트 순서는 ["가.", "나."]
def test_failed_middle_sentence_is_skipped_and_done_matches(...):
    # 판정 pass, fail, pass → sentence ["가.", "다."], done.answer == "가. 다."
def test_verifier_error_drops_only_that_sentence(...):       # 문장 2가 rule -1 → ["가.", "다."]
def test_all_failed_stream_sends_no_evidence(...):           # sentence는 no_evidence 문장뿐, done.refused
def test_pending_checks_are_cancelled_when_stream_fails(...):# 모델 스트림 예외 → 가짜 검사 태스크가 cancelled
def test_stream_without_verifier_behaves_as_before(...):     # verification_enabled False → 가짜 호출 0번
```
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현.**
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과 확인.**
- [ ] **Step 5: 커밋** `feat(docent): verify sentences before streaming them`

### Task 4: 고정 시험 세트와 `eval_verifier`

**Files:**
- Create: `backend/scripts/build_verifier_cases.py`, `backend/scripts/eval_verifier.py`, `backend/tests/questions/verifier-cases.json`
- Test: `backend/tests/test_eval_verifier.py`

**Interfaces:**
- `verifier-cases.json`: 목록. 각 항목 `{"id": str, "label": "ok" | "wrong", "kind": str, "lang": "ko", "payload": {...verifier_payload 형식...}}`.
- `build_verifier_cases.py`: `docs/eval-runs/2026-12-12-checker-spike/sonnet-v2.jsonl`의 127문장(`file`, `row`, `sentence`)을 원래 평가 기록에서 다시 읽어 payload를 만든다(`question`, `history`, 조각의 `annotation` 포함; `document_ids`는 그 답의 `response.sources` 전체). 정답은 `--labels labels.json`(`{id: {"label", "kind"}}`)에서 읽는다.
- `eval_verifier.py --out DIR [--repeat 3]`: 문장마다 `repeat`번 검사. `summary.json`에 `wrong_caught`(틀린 문장 중 과반이 fail인 수)/`wrong_total`, `ok_rejected`/`ok_total`, `unstable`(판정이 갈린 문장 수), `seconds_median`, `seconds_max`, `input_tokens`, `output_tokens`, `verifier_version`, `model`; `rows.jsonl`에 문장별 판정.
- `summarize(rows: list[dict]) -> dict`는 모델 없이 테스트한다.

- [ ] **Step 1: 정답 표 다시 매기기(사용자 확인에서 멈춘다).** 시험의 네 실행(`sonnet`, `haiku`, `sonnet-v2`, `haiku-v2`) 가운데 한 번이라도 fail된 문장 전부와 처음의 틀린 13개를 대상으로 "답변 문장 / 자료 문장 / 맞음·틀림 / 이유" 표를 만든다. 기준은 spec의 검사 기준(4번은 "같은 문장 안", 괄호 규칙 포함)이다. 시험 당시의 자료 조각에는 괄호가 없으므로 그 조각 기준으로 매긴다. 표를 사용자에게 보이고 확인을 받은 뒤 `labels.json`을 만든다. 한 번도 fail되지 않은 문장은 `ok`.
- [ ] **Step 2: 실패하는 테스트 작성**
```python
def test_summarize_counts_majority_and_unstable():
    rows = [{"id": "a", "label": "wrong", "verdicts": ["fail", "fail", "pass"], "seconds": [1, 2, 3]},
            {"id": "b", "label": "ok", "verdicts": ["pass", "pass", "pass"], "seconds": [1, 1, 1]},
            {"id": "c", "label": "ok", "verdicts": ["fail", "fail", "fail"], "seconds": [2, 2, 2]}]
    s = summarize(rows)
    assert (s["wrong_caught"], s["wrong_total"], s["ok_rejected"], s["ok_total"], s["unstable"]) == (1, 1, 1, 2, 1)

def test_fixture_payloads_have_the_verifier_shape():   # verifier-cases.json의 모든 payload에 artwork, question, history, earlier_sentences, sources, sentence
```
- [ ] **Step 3: 구현하고 `verifier-cases.json`을 만든다.**
- [ ] **Step 4: 전체 백엔드 테스트·ruff 통과 확인.**
- [ ] **Step 5: 커밋** `test(docent): fixed verifier cases and eval_verifier`

### Task 5: 평가, 기록, 켜기 전 사용자 확인

**Files:**
- Modify: `backend/scripts/eval_docent.py`, `docs/HANDOFF.md`, `docs/DECISIONS.md`
- Test: `backend/tests/test_eval_docent.py`(있으면 그 파일, 없으면 새로)

**Interfaces:**
- `eval_docent`의 줄에 `dropped: [{"text", "rule", "reason"}]`와 `verifier_version`을 남긴다. `verify_sentences`를 감싸 판정을 받아 적는다(이미 `retrieve`·`generate`를 감싸는 방식과 같다). `manifest.json`에 `verifier_model`.

- [ ] **Step 1: 실패하는 테스트 작성** — 가짜 `verify_sentences`가 두 번째 문장을 fail시키면 줄의 `dropped == [{"text": "나.", "rule": 2, "reason": "x"}]`.
- [ ] **Step 2: 구현, 전체 테스트·ruff 통과.**
- [ ] **Step 3: `eval_verifier --repeat 3` 실행**(`VERIFIER_MODEL=claude-sonnet-5-5`를 이 실행에만 준다). `summary.json`의 다섯 수치를 기록한다.
- [ ] **Step 4: `eval_docent`를 한국어 72문항(기존 39 + 맥락 33)과 영어 문항(`--lang en`)으로 실행.** 빠진 문장 전부를 "답변 문장 / 자료 문장 / 기준 / 이유" 표로 만들고, 가운데 문장이 빠져 뒤 문장의 "그래서"·"이는"이 가리킬 곳을 잃은 답의 수를 센다.
- [ ] **Step 5: 사용자에게 Step 3·4 결과를 보이고 멈춘다.** 운영에 켤지는 사용자가 정한다. 켜기 전까지 `.env.example`과 운영 설정은 `VERIFIER_MODEL` 빈 값이다.
- [ ] **Step 6: `docs/HANDOFF.md`·`docs/DECISIONS.md` 갱신, 커밋** `docs: record sentence verification evaluation`
