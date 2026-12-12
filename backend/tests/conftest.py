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
