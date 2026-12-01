from scripts.preprocess import card_text


def test_card_text_keeps_paragraphs_and_joins_wrapped_lines():
    raw = "첫 문단  첫 줄\n이어지는 줄.\n\n\n둘째 문단.  \n\n"
    assert card_text(raw) == "첫 문단 첫 줄 이어지는 줄.\n\n둘째 문단."
