from scripts.preprocess import card_text


def test_card_text_keeps_paragraphs_and_joins_wrapped_lines():
    raw = "첫 문단  첫 줄\n이어지는 줄.\n\n\n둘째 문단.  \n\n"
    assert card_text(raw) == "첫 문단 첫 줄 이어지는 줄.\n\n둘째 문단."


def test_name_source_replaces_generic_subject_with_museum_name():
    from scripts.preprocess import name_source

    text = "미술관은 구도를 짚는다. 이 소장처 해설은 주인을 밝히지 않는다. 같은 미술관의 다른 그림도 있다."
    out = name_source(text, "반 고흐 미술관")
    assert out == "반 고흐 미술관은 구도를 짚는다. 반 고흐 미술관의 해설은 주인을 밝히지 않는다. 같은 미술관의 다른 그림도 있다."
    assert name_source("재단이 짚는다.", "반스 재단 (필라델피아)") == "반스 재단이 짚는다."
    assert name_source("미술관은 짚는다.", "내셔널 갤러리 (런던)") == "런던 내셔널 갤러리는 짚는다."
    assert name_source("미술관은 짚는다.", "개인 소장 (내셔널 갤러리 런던 대여)") == "미술관은 짚는다."
