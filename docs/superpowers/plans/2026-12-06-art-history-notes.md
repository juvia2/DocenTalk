# 미술사 노트 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `data/raw/_art-history/`의 노트를 기존 문서 과정(전처리 → 검수 → 적재)에 문서 종류 `art_history`로 넣고, 노트가 빠진 작가·사조를 전처리가 경고한다.

**Architecture:** `_comparisons`를 읽는 함수를 폴더 이름만 바꿔 다시 쓴다. 검색 코드는 바꾸지 않는다(노트가 작가에 연결되면 `scope_document_ids`에 들어온다). DB 마이그레이션은 없다(`doc_type` 열은 제약 없는 문자열 30자).

**Tech Stack:** Python 3.12, pytest, Flutter Web.

**Spec:** `docs/superpowers/specs/2026-12-04-art-history-notes-design.md`

## Global Constraints

- 노트는 `needs_review: true`로 들어오고 승인은 사용자가 한다. 이 계획은 DB에 적재하지 않는다.
- 사조 노트의 파일 이름은 사조 slug와 같다(`impressionism.md` ↔ 사조 `impressionism`). "노트가 없는 사조" 경고가 이 규칙으로 판단한다.
- `topic` 값은 `사조`, `시대·지역`, `개념·기법` 셋 중 하나다.
- 공공누리 제3유형 글 4건, `docs/eval/*.json`, 팀 시절 문서는 건드리지 않는다.

## Review Focus

- `_art-history` 폴더가 없을 때: 전처리가 실패하지 않는다(glob이 빈 결과).
- 노트에 작가가 0명일 때: 오류로 막는다.
- 허용되지 않은 `topic`일 때: 오류로 막는다.
- 답변 출처에 `art_history` 문서가 섞일 때: 응답 스키마(`DocType`)가 거부하지 않는다.
- 노트 근거(`basis_doc_keys`)가 없는 문서 키일 때: 기존 검증이 오류로 막는다(md 문서의 근거를 전달해야 동작한다).

---

### Task 1: 전처리가 노트를 읽고 검증한다

**Files:**
- Modify: `backend/scripts/preprocess.py` (`DOC_TYPES`, `read_comparisons`, `validate`, `build`)
- Test: `backend/tests/test_art_history.py`

**Interfaces:**
- Produces: 문서 키 `_art-history/<파일 이름>`, `doc_type == "art_history"`, `topic`, `basis_doc_keys`, `basis_external_sources`.
- Produces: `art_history_warnings(cat: dict) -> list[str]`.

- [ ] 실패하는 테스트: 임시 폴더의 노트 1건을 `read_comparisons(folder, cat)`로 읽으면 키가 `_art-history/x`이고 근거 두 필드가 전달된다 / 작가 0명·잘못된 `topic`은 `validate`가 오류를 낸다 / `art_history_warnings`가 세 가지 경고를 낸다.
- [ ] `read_comparisons`의 키 접두사를 `folder.name`으로 바꾸고, md 문서의 `basis_doc_keys`·`basis_external_sources`를 전달한다. `build()`에서 `_art-history`도 읽는다.
- [ ] `validate`: `art_history`는 작가 1명 이상, `topic`이 허용 값. 끝에서 `warnings.extend(art_history_warnings(cat))`.
- [ ] `art_history_warnings`: ① 노트가 연결되지 않은 작가 ② `_art-history/<사조 slug>` 문서가 없는 사조 ③ 어느 노트의 `basis_doc_keys`에도 자기 문서(`<작가 slug>/…`)가 없는 작가.
- [ ] `pytest -q` 통과, `python -m scripts.preprocess` 실행 후 문서 수 +3·검토 필요 +3 확인. 커밋.

### Task 2: 문서 종류를 받는 곳

**Files:**
- Modify: `backend/app/models/document.py` (`DocumentType.ART_HISTORY = "art_history"`), `backend/app/schemas/chat.py` (`DocType`), `frontend/lib/models.dart` (`typeLabel`에 `'art_history' => '미술사'`), `backend/app/models/README.md`, `backend/app/rag/README.md`
- Test: `backend/tests/test_art_history.py`

- [ ] 실패하는 테스트: 출처 스키마가 `doc_type="art_history"`를 받는다.
- [ ] 위 파일 수정 → `pytest -q`, `ruff check backend`, `flutter analyze` 통과. 커밋.

### Task 3: 누적 절차와 맥락 문항

**Files:**
- Modify: `docs/collection-guide.md` (새 절 "미술사 노트 보강": 설계의 누적 규칙 4단계와 파일 이름 규칙)
- Create: `backend/tests/questions/art-history-context.json` (기존 `rag-eval.json`과 같은 형식. 시범 노트 3건마다 1문항)

- [ ] 작성 후 JSON 형식 확인. 커밋.

### 이 계획에 넣지 않은 것

- 나머지 1단계 노트 작성과 사조 소개문 채우기: 사용자가 시범 노트 3건의 품질을 확인한 뒤 한다(설계의 "알려진 한계").
- 승인 → `load_documents` → `build_chunks` → `sync_chroma`, 검색 평가: 사용자 승인 뒤.
