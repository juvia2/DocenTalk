"""저장된 대화도 서명된 읽기 단위를 달고 나간다 (DB 없이)."""

from datetime import UTC, datetime
from types import SimpleNamespace

from pydantic import SecretStr

from app.docent import speech
from app.services import chat_service


def test_assistant_messages_carry_signed_speech(monkeypatch):
    monkeypatch.setattr(speech, "get_settings", lambda: SimpleNamespace(tts_secret=SecretStr("k")))
    rows = [
        SimpleNamespace(id=1, role="user", content="질문.", refused=False, sources=None, created_at=datetime(2026, 1, 1, tzinfo=UTC)),
        SimpleNamespace(id=2, role="assistant", content="첫 문장. 둘째 문장.", refused=False, sources=None, created_at=datetime(2026, 1, 1, tzinfo=UTC)),
    ]
    fake_repo = SimpleNamespace(get_session_id=lambda db, **kw: 1, list_messages=lambda db, **kw: rows)
    monkeypatch.setattr(chat_service, "chat_repository", fake_repo)

    user_msg, answer = chat_service.list_messages(None, user_id=1, artwork_id=1, lang="ko")

    assert user_msg.speech == []
    assert [s.text for s in answer.speech] == ["첫 문장.", "둘째 문장."]
    assert all(speech.verify(s.text, "ko", s.sig) for s in answer.speech)


def test_saved_answers_keep_the_language_they_were_written_in(monkeypatch):
    monkeypatch.setattr(speech, "get_settings", lambda: SimpleNamespace(tts_secret=SecretStr("k")))
    rows = [
        SimpleNamespace(id=1, role="assistant", content="한국어 답변입니다.", refused=False, sources=None, created_at=datetime(2026, 1, 1, tzinfo=UTC)),
        SimpleNamespace(id=2, role="assistant", content="An English answer.", refused=False, sources=None, created_at=datetime(2026, 1, 1, tzinfo=UTC)),
    ]
    monkeypatch.setattr(chat_service, "chat_repository", SimpleNamespace(get_session_id=lambda db, **kw: 1, list_messages=lambda db, **kw: rows))
    korean, english = chat_service.list_messages(None, user_id=1, artwork_id=1, lang="en")  # screen is English
    assert [s.lang for s in korean.speech] == ["ko"] and [s.lang for s in english.speech] == ["en"]


def test_voice_sample_text_follows_voice_language():
    from scripts.tts_samples import sample_for

    assert "아몬드나무" in sample_for("ko-KR-Chirp3-HD-Aoede")
    assert "Almond Blossom" in sample_for("en-US-Chirp3-HD-Aoede")
