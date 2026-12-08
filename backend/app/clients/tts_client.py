"""Google Cloud Text-to-Speech over REST. Reuses the Firebase service account for credentials."""

import base64
import json
from threading import Lock

import httpx
from google.auth.transport.requests import Request
from google.oauth2 import service_account

from app.core.config import get_settings

URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
SCOPES = ["https://www.googleapis.com/auth/cloud-platform"]

_credentials: service_account.Credentials | None = None
_lock = Lock()


def configured() -> bool:
    settings = get_settings()
    return settings.firebase_service_account_json is not None or bool(settings.google_application_credentials)


def _token() -> str:
    global _credentials
    with _lock:
        if _credentials is None:
            settings = get_settings()
            if settings.firebase_service_account_json is not None:
                info = json.loads(settings.firebase_service_account_json.get_secret_value())
                _credentials = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
            else:
                _credentials = service_account.Credentials.from_service_account_file(
                    settings.google_application_credentials, scopes=SCOPES
                )
        if not _credentials.valid:
            _credentials.refresh(Request())
        return _credentials.token


def synthesize(text: str, voice: str) -> bytes:
    body = {
        "input": {"text": text},
        "voice": {"languageCode": "-".join(voice.split("-")[:2]), "name": voice},
        "audioConfig": {"audioEncoding": "MP3"},
    }
    response = httpx.post(URL, json=body, headers={"Authorization": f"Bearer {_token()}"}, timeout=15)
    response.raise_for_status()
    return base64.b64decode(response.json()["audioContent"])
