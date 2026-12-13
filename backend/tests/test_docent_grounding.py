"""The two chat transports share style, follow-up search, and citation checks."""

from types import SimpleNamespace

import pytest
from langchain_core.documents import Document

from app.docent.grounding import (
    NO_EVIDENCE_MESSAGE,
    check_sentence,
    context,
    instructions,
    retrieval_question,
    validate_response,
)
from app.docent.speech import split_sentences
from app.schemas.chat import ChatRequest, ChatTurn


def _doc(document_id: int = 4) -> Document:
    return Document(
        page_content="승인된 작품 해설",
        metadata={
            "chunk_id": 9,
            "document_id": document_id,
            "title": "작품 해설",
            "doc_type": "artwork_commentary",
            "source_name": "소장 기관",
            "source_url": "https://example.org/artwork",
            "license": "CC BY 4.0",
            "basis_sources": [],
            "annotation": "답변 시 주의",
            "pinned": True,
        },
    )


def test_saved_professional_style_changes_terms_not_default_depth():
    prompt = instructions(SimpleNamespace(conversation_style="professional"))
    assert "전문 용어를 적극 사용" in prompt
    assert "선택한 설명 스타일: 미술 용어를 곁들인 해설" in prompt
    assert "질문에서 요청한 주제와 설명 깊이" in prompt
    assert "선택한 설명 스타일: 근거를 연결하는 심화 해설" not in prompt


def test_follow_up_search_uses_previous_user_question_only():
    body = ChatRequest(
        question="그 사람은 언제 태어났어?",
        history=[
            ChatTurn(role="user", content="이 작품의 작가는 누구야?"),
            ChatTurn(role="assistant", content="근거 없이 말한 1900년"),
        ],
    )
    query = retrieval_question(body)
    assert "이 작품의 작가는 누구야?" in query
    assert "1900년" not in query
    assert retrieval_question(ChatRequest(question="이 작품의 연도는?", history=body.history)) == "이 작품의 연도는?"


def test_context_keeps_identity_and_editorial_metadata_without_profile():
    data = context(
        SimpleNamespace(
            id=3, title="같은 이름의 작품", artist_name="작가", year_label="1889", collection="미술관"
        ),
        ChatRequest(question="어느 판본인가요?"),
        [_doc()],
    )
    assert data["artwork"]["year_label"] == "1889"
    assert data["sources"][0]["document_id"] == 4
    assert data["sources"][0]["annotation"] == "답변 시 주의"
    assert data["sources"][0]["pinned"] is True
    assert "source_url" not in data["sources"][0]


def test_context_shows_the_model_only_document_ids_to_cite():
    # chunk_id 를 같이 보여 주면 모델이 document_ids 에 청크 id 를 적어 검증에서 답이 버려진다 (평가 compare-001).
    data = context(
        SimpleNamespace(id=3, title="작품", artist_name="작가", year_label="1889", collection="미술관"),
        ChatRequest(question="어느 판본인가요?"),
        [_doc(document_id=4)],
    )
    assert all("chunk_id" not in source for source in data["sources"])
    assert data["sources"][0]["document_id"] == 4


def test_context_keeps_recent_turns_without_full_repeated_essays():
    history = [
        ChatTurn(role="user", content=f"질문 {i}")
        if i % 2 == 0 else ChatTurn(role="assistant", content="긴 작품 설명 " * 100)
        for i in range(12)
    ]
    data = context(
        SimpleNamespace(title="작품", artist_name="작가"),
        ChatRequest(question="그 인물은 누구야?", history=history),
        [_doc()],
    )
    assert len(data["history"]) == 6
    assert data["history"][0]["content"] == "질문 6"
    assert all(len(turn["content"]) <= 600 for turn in data["history"])


def _raw(*sentences, refused=False):
    return {"refused": refused, "sentences": [{"text": text, "document_ids": ids} for text, ids in sentences]}


def test_public_source_uses_retrieved_metadata_only():
    result = validate_response(_raw(("자료에 따르면 1889년입니다.", [4])), [_doc()])
    assert not result.refused
    assert result.sources[0].source_url == "https://example.org/artwork"
    assert result.sources[0].license == "CC BY 4.0"


def test_editorial_basis_survives_multiple_chunks_from_one_document():
    plain = _doc()
    plain.metadata["basis_sources"] = []
    note = _doc()
    note.metadata["chunk_id"] = 10
    note.metadata["basis_sources"] = [
        {"source_name": "기관 원문", "source_url": "https://example.org/original"}
    ]
    result = validate_response(_raw(("서비스의 감상 포인트입니다.", [4])), [note, plain])
    assert result.sources[0].basis_sources[0].source_name == "기관 원문"


def test_model_refusal_sentence_is_shown_without_sources():
    # 모델의 유보 문장은 무엇을 확인할 수 없는지 구체적으로 알려 주므로 일반 문구로 바꾸지 않는다 (main abe91c0, 평가 반복 측정 60/60).
    text = "사과가 정확히 몇 개인지는 제공된 자료만으로는 확인하기 어렵습니다."
    result = validate_response(_raw((text, []), refused=True), [_doc()])
    assert result.refused and result.answer == text and result.sources == []
    assert [s.text for s in result.speech] == [text]


def test_empty_model_refusal_uses_server_copy():
    result = validate_response(_raw(("", []), refused=True), [_doc()])
    assert result.refused and result.answer == NO_EVIDENCE_MESSAGE
    assert result.sources == []
    assert [s.text for s in result.speech] == split_sentences(NO_EVIDENCE_MESSAGE)


def test_model_refusal_with_a_url_is_still_rejected():
    with pytest.raises(ValueError):
        validate_response(
            {"answer": "https://example.org 에서 확인하세요.", "refused": True, "used_document_ids": []},
            [_doc()],
        )


def test_ambiguous_referent_can_be_clarified_without_a_document_claim():
    result = validate_response(_raw(("어떤 사람을 말씀하시는 건가요?", []), refused=True), [_doc()])
    assert result.refused
    assert result.answer == "어떤 사람을 말씀하시는 건가요?"
    assert result.sources == []
    assert [s.text for s in result.speech] == ["어떤 사람을 말씀하시는 건가요?"]


def test_refusal_that_cites_documents_is_malformed():
    with pytest.raises(ValueError):
        validate_response(_raw(("확인할 수 없습니다.", [4]), refused=True), [_doc()])


def test_unverified_middle_sentence_is_skipped():
    raw = _raw(("첫 문장.", [4]), ("근거 없는 문장.", []), ("가짜 근거.", [999]), ("주소 www.x.com 문장.", [4]), ("끝 문장.", [4]))
    r = validate_response(raw, [_doc()], "ko")
    assert r.answer == "첫 문장. 끝 문장." and not r.refused
    assert [s.text for s in r.speech] == ["첫 문장.", "끝 문장."]
    assert [s.document_id for s in r.sources] == [4]


def test_all_sentences_rejected_gives_no_evidence():
    r = validate_response(_raw(("x.", [])), [_doc()], "ko")
    assert r.refused and r.answer == NO_EVIDENCE_MESSAGE and r.sources == []


@pytest.mark.parametrize("ids", [[], [999], [True], "4", None])
def test_sentence_with_invalid_document_ids_is_skipped(ids):
    assert check_sentence({"text": "확인했습니다.", "document_ids": ids}, {4}) is None


def test_check_sentence_strips_emoji_and_rejects_urls_and_blank_text():
    assert check_sentence({"text": "밤 😊 하늘.", "document_ids": [4, 4]}, {4}) == ("밤 하늘.", (4,))
    assert check_sentence({"text": "근거는 https://invented.example 입니다.", "document_ids": [4]}, {4}) is None
    assert check_sentence({"text": "😊👍", "document_ids": [4]}, {4}) is None
    assert check_sentence("문장", {4}) is None


def test_sources_follow_first_use_order():
    r = validate_response(_raw(("가.", [9]), ("나.", [4, 9])), [_doc(4), _doc(9)])
    assert [s.document_id for s in r.sources] == [9, 4]


@pytest.mark.parametrize("raw", [None, [], {"answer": "x", "refused": False, "used_document_ids": [4]}, {"refused": "no", "sentences": []}, {"refused": False, "sentences": "x"}])
def test_malformed_model_output_is_rejected(raw):
    with pytest.raises((ValueError, TypeError, AttributeError)):
        validate_response(raw, [_doc()])


def _verdicts(*names):
    from app.docent.verify import Verdict

    return [Verdict(verdict=name, rule=0 if name == "pass" else 2, reason="x") for name in names]


def test_failed_sentence_is_dropped_from_answer_sources_and_speech():
    raw = _raw(("가.", [4]), ("나.", [9]), ("다.", [4]))
    seen = []
    r = validate_response(raw, [_doc(4), _doc(9)], "ko", verify=lambda items: seen.append(items) or _verdicts("pass", "fail", "pass"))
    assert r.answer == "가. 다." and [s.document_id for s in r.sources] == [4]
    assert [s.text for s in r.speech] == ["가.", "다."]
    assert seen == [[("가.", (4,)), ("나.", (9,)), ("다.", (4,))]]


def test_all_failed_gives_no_evidence():
    r = validate_response(_raw(("가.", [4])), [_doc()], "ko", verify=lambda items: _verdicts("fail"))
    assert r.refused and r.answer == NO_EVIDENCE_MESSAGE and r.sources == []


def test_refused_answer_is_not_verified():
    raw = _raw(("어떤 사람을 말씀하시는 건가요?", []), refused=True)
    r = validate_response(raw, [_doc()], "ko", verify=lambda items: pytest.fail("거절 답변을 검사함"))
    assert r.refused


def test_sentences_failing_check_sentence_are_not_sent_to_verify():
    seen = []
    raw = _raw(("가.", [4]), ("근거 없는 문장.", []))
    r = validate_response(raw, [_doc()], "ko", verify=lambda items: seen.append(items) or _verdicts("pass"))
    assert seen == [[("가.", (4,))]] and r.answer == "가."


def test_nothing_to_verify_does_not_call_the_verifier():
    r = validate_response(_raw(("근거 없는 문장.", [])), [_doc()], "ko", verify=lambda items: pytest.fail("빈 목록을 검사함"))
    assert r.refused


def test_url_in_clarifying_question_falls_back_to_server_copy():
    r = validate_response(_raw(("어떤 작품인지 www.evil.com 에서 보셨나요?", []), refused=True), [_doc()])
    assert r.answer == NO_EVIDENCE_MESSAGE


def _flagged(*items):
    return {"refused": False, "sentences": [
        {"text": t, "document_ids": ids, "paragraph": p} for t, ids, p in items]}


def test_a_paragraph_that_is_not_a_positive_int_counts_as_paragraph_one():
    r = validate_response(_flagged(("가.", [4], 1), ("나.", [4], "yes"), ("다.", [4], True)), [_doc()])
    assert r.answer == "가. 나. 다."


def test_sentence_length_and_id_count_are_enforced_by_skipping():
    r = validate_response(_raw(("가.", [4]), ("x" * 1001, [4]), ("나.", list(range(11)))), [_doc()])
    assert r.answer == "가."


def test_more_than_40_sentences_keeps_the_first_40():
    r = validate_response(_raw(*[(f"문장{i}.", [4]) for i in range(45)]), [_doc()])
    assert len(r.speech) == 40


def test_grounded_answer_model_does_not_reject_a_bad_sentence():
    from app.docent.grounding import GroundedAnswer
    GroundedAnswer(refused=False, sentences=[{"text": "x" * 2000, "document_ids": list(range(20))}] * 50)


def test_non_dict_item_is_skipped_and_duplicate_ids_deduped():
    r = validate_response(_raw(("가.", [4, 4])) | {"sentences": ["bad", {"text": "가.", "document_ids": [4, 4]}]}, [_doc()])
    assert r.answer == "가." and [s.document_id for s in r.sources] == [4]


def test_bad_metadata_on_uncited_doc_does_not_sink_answer():
    bad = _doc(9)
    bad.metadata["source_url"] = 123
    r = validate_response(_raw(("가.", [4])), [_doc(), bad])
    assert r.answer == "가."


def test_paragraph_numbers_survive_a_sentence_the_verifier_dropped():
    raw = _flagged(("가.", [4], 1), ("나.", [4], 2), ("다.", [4], 3))
    r = validate_response(raw, [_doc()], "ko", verify=lambda items: _verdicts("pass", "fail", "pass"))
    assert r.answer == "가.\n\n다." and [s.text for s in r.speech] == ["가.", "다."]


def test_dropped_source_conflict_sentence_is_flagged_for_the_admin(caplog):
    from app.docent.grounding import keep_verified
    from app.docent.verify import Verdict

    sentences = [("가.", [1]), ("나.", [1])]
    verdicts = [Verdict(verdict="fail", rule=6, reason="근거 없는 단정"), Verdict(verdict="fail", rule=1, reason="없음")]
    with caplog.at_level("WARNING"):
        assert keep_verified(sentences, verdicts) == []
    conflict = [r.getMessage() for r in caplog.records if r.getMessage().startswith("SOURCE_CONFLICT")]
    assert len(conflict) == 1 and "가." in conflict[0]


def test_paragraphs_are_kept_and_each_source_lists_its_paragraphs():
    raw = {"refused": False, "sentences": [
        {"text": "가.", "document_ids": [4], "paragraph": 1},
        {"text": "나.", "document_ids": [4], "paragraph": 1},
        {"text": "다.", "document_ids": [5], "paragraph": 2},
        {"text": "라.", "document_ids": [4, 5], "paragraph": 3},
    ]}
    r = validate_response(raw, [_doc(4), _doc(5)], "ko")
    assert r.answer == "가. 나.\n\n다.\n\n라."
    assert [(s.document_id, s.paragraphs) for s in r.sources] == [(4, [1, 3]), (5, [2, 3])]
    assert [s.paragraph for s in r.speech] == [1, 1, 2, 3]


def test_paragraph_numbers_follow_the_sentences_that_were_kept():
    # 2문단의 문장이 전부 빠지면 3문단이 화면의 둘째 문단이 된다. 번호가 없으면 한 문단이다.
    raw = {"refused": False, "sentences": [
        {"text": "가.", "document_ids": [4], "paragraph": 1},
        {"text": "근거 없음.", "document_ids": [], "paragraph": 2},
        {"text": "다.", "document_ids": [4], "paragraph": 3},
    ]}
    r = validate_response(raw, [_doc()], "ko")
    assert r.answer == "가.\n\n다." and r.sources[0].paragraphs == [1, 2]
    plain = validate_response(_raw(("가.", [4]), ("나.", [4])), [_doc()], "ko")
    assert plain.answer == "가. 나." and plain.sources[0].paragraphs == [1]
