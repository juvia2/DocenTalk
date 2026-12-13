"""협업 전시 도슨트 스트림의 영어: 언어가 도슨트에 전달되고, 위치 잠금 사유도 영어로 나온다 (DB 없이)."""

from app.docent import stream as docent_stream
from app.schemas.chat import ChatResponse, SpokenSentence

# 전시 위치 잠금 테스트의 픽스처(site_client)와 도우미를 그대로 쓴다.
from tests.test_exhibition_sites import enter, poster, site_client  # noqa: F401

BODY = {"question": "When did he paint this?", "history": []}


def test_locked_chat_reason_is_english_for_lang_en(site_client):  # noqa: F811
    english = site_client.post("/api/x/s/artworks/1/chat/stream?lang=en", json=BODY)
    assert english.status_code == 403
    assert english.json()["detail"] == "The full guide can only be opened inside the exhibition venue."
    korean = site_client.post("/api/x/s/artworks/1/chat/stream", json=BODY)
    assert korean.json()["detail"] == "전시장 안에서만 전체 가이드를 열 수 있어요."


def test_unlocked_chat_passes_lang_to_the_docent(site_client, monkeypatch):  # noqa: F811
    seen = []

    async def fake_events(db, *, artwork_id, body, user_id, lang="ko"):
        seen.append(lang)
        yield "sentence", SpokenSentence(text="ok", lang=lang, sig="")
        yield "done", ChatResponse(answer="ok", refused=False, sources=[])

    monkeypatch.setattr(docent_stream, "answer_events", fake_events)
    headers = enter(site_client)
    for query, expected in (("?lang=en", "en"), ("", "ko")):
        response = site_client.post(f"/api/x/s/artworks/1/chat/stream{query}", json=BODY, headers=headers)
        assert response.status_code == 200 and "event: done" in response.text
        assert f'event: sentence\ndata: {{"text": "ok", "lang": "{expected}", "sig": "", "paragraph": 1}}' in response.text
        assert seen[-1] == expected
