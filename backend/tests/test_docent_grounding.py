"""The two chat transports share style, follow-up search, and citation checks."""

from types import SimpleNamespace

import pytest
from langchain_core.documents import Document

from app.docent.grounding import (
    NO_EVIDENCE_MESSAGE,
    context,
    instructions,
    retrieval_question,
    validate_response,
)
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
    # chunk_id 를 같이 보여 주면 모델이 used_document_ids 에 청크 id 를 적어 검증에서 답이 버려진다 (평가 compare-001).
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
    return {
        "refused": refused,
        "sentences": [{"text": t, "document_ids": ids} for t, ids in sentences],
    }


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


def test_model_refusal_uses_server_copy():
    result = validate_response(_raw(("모델이 쓴 임의의 거절 문구", []), refused=True), [_doc()])
    assert result.refused and result.answer == NO_EVIDENCE_MESSAGE
    assert result.sources == []
    assert " ".join(s.text for s in result.speech) == NO_EVIDENCE_MESSAGE


def test_ambiguous_referent_can_be_clarified_without_a_document_claim():
    result = validate_response(_raw(("어떤 사람을 말씀하시는 건가요?", []), refused=True), [_doc()])
    assert result.refused
    assert result.answer == "어떤 사람을 말씀하시는 건가요?"
    assert result.sources == []
    assert [s.text for s in result.speech] == ["어떤 사람을 말씀하시는 건가요?"]


def test_refusal_sentence_cannot_cite_documents():
    with pytest.raises(ValueError):
        validate_response(_raw(("확인할 수 없어요.", [4]), refused=True), [_doc()])


def test_unverified_middle_sentence_is_skipped():
    raw = _raw(
        ("첫 문장.", [4]),
        ("근거 없는 문장.", []),
        ("가짜 근거.", [999]),
        ("주소 www.x.com 문장.", [4]),
        ("끝 문장.", [4]),
    )
    r = validate_response(raw, [_doc()], "ko")
    assert r.answer == "첫 문장. 끝 문장." and not r.refused
    assert [s.text for s in r.speech] == ["첫 문장.", "끝 문장."]
    assert [s.document_id for s in r.sources] == [4]


def test_all_sentences_rejected_gives_no_evidence():
    r = validate_response(_raw(("x.", [])), [_doc()], "ko")
    assert r.refused and r.answer == NO_EVIDENCE_MESSAGE
    assert " ".join(s.text for s in r.speech) == NO_EVIDENCE_MESSAGE


def test_sources_follow_first_use_order():
    r = validate_response(_raw(("가.", [5]), ("나.", [4, 5])), [_doc(4), _doc(5)])
    assert [s.document_id for s in r.sources] == [5, 4]


@pytest.mark.parametrize("ids", [[], [999], [True]])
def test_invalid_document_ids_skip_the_sentence(ids):
    assert validate_response(_raw(("확인했습니다.", ids)), [_doc()]).refused


@pytest.mark.parametrize("raw", [
    {"refused": False},
    {"refused": "no", "sentences": []},
    {"refused": False, "sentences": [], "answer": "x"},
])
def test_malformed_shape_is_rejected(raw):
    with pytest.raises(ValueError):
        validate_response(raw, [_doc()])


def test_url_in_clarifying_question_falls_back_to_server_copy():
    r = validate_response(_raw(("어떤 작품인지 www.evil.com 에서 보셨나요?", []), refused=True), [_doc()])
    assert r.answer == NO_EVIDENCE_MESSAGE


def _flagged(*items):
    return {"refused": False, "sentences": [
        {"text": t, "document_ids": ids, "paragraph": p} for t, ids, p in items]}


def test_paragraph_flag_joins_with_blank_line():
    r = validate_response(_flagged(("가.", [4], True), ("나.", [4], False), ("다.", [4], True)), [_doc()])
    assert r.answer == "가. 나.\n\n다."
    assert [s.text for s in r.speech] == ["가.", "나.", "다."]


def test_paragraph_break_carries_over_a_skipped_sentence():
    r = validate_response(_flagged(("가.", [4], False), ("나.", [], True), ("다.", [4], False)), [_doc()])
    assert r.answer == "가.\n\n다."


def test_paragraph_must_be_a_bool():
    r = validate_response(_flagged(("가.", [4], False), ("나.", [4], "yes")), [_doc()])
    assert r.answer == "가."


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
