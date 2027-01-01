"""Shared test setup."""

import pytest


@pytest.fixture(autouse=True)
def _no_live_sentence_verification(monkeypatch):
    """A developer's VERIFIER_MODEL must never make tests call the real model.

    Tests that exercise verification turn it back on with their own monkeypatch.
    """
    from app.docent import service, stream

    monkeypatch.setattr(service, "verification_enabled", lambda: False)
    monkeypatch.setattr(stream, "verification_enabled", lambda: False, raising=False)


@pytest.fixture(autouse=True)
def _fresh_artwork_list_cache():
    """작품 목록 캐시가 테스트 사이에 남아 다른 테스트의 가짜 데이터를 돌려주지 않게 한다."""
    from app.services import catalog_service

    catalog_service.clear_artwork_list_cache()
    yield
    catalog_service.clear_artwork_list_cache()
