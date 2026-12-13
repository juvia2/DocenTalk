"""Answer generation needs ANTHROPIC_API_KEY; the Voyage key alone (embeddings) is not enough."""

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.docent import scope as docent_scope
from app.docent import service as docent_service
from app.schemas.chat import ChatRequest
from app.services import collection_assistant

EMBEDDING_ONLY = SimpleNamespace(
    voyage_api_key="embeddings",
    anthropic_api_key=None,
    assistant_model="claude-haiku-5-5",
    llm_provider="claude",
)


@pytest.mark.parametrize(
    ("module", "call"),
    [
        (docent_service, lambda: docent_service.generate(dict, "", {})),
        (collection_assistant, lambda: collection_assistant.generate(dict, "", {})),
        (
            docent_scope,
            lambda: docent_scope.is_artwork_request(object(), ChatRequest(question="언제 그렸어?")),
        ),
    ],
)
def test_generation_without_anthropic_key_returns_503(monkeypatch, module, call):
    monkeypatch.setattr(module, "get_settings", lambda: EMBEDDING_ONLY)
    monkeypatch.setattr(module, "ChatAnthropic", lambda **kw: pytest.fail("키 없이 모델 호출"))

    with pytest.raises(HTTPException) as exc:
        call()

    assert exc.value.status_code == 503
    assert exc.value.detail.startswith("AI 연결 설정이 필요해요.")
