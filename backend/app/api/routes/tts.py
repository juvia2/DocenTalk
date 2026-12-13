"""Read a server-signed answer sentence aloud. Open to visitors; the signature and the daily cap bound the cost."""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import Field
from starlette.concurrency import run_in_threadpool

from app.clients.tts_client import configured, synthesize
from app.core import timeutil
from app.core.config import get_settings
from app.db.session import DbSession
from app.docent.speech import verify
from app.schemas.chat import SpokenSentence
from app.services.tts_service import daily_limit, release, reserve

router = APIRouter(tags=["tts"])
logger = logging.getLogger(__name__)


class TtsRequest(SpokenSentence):
    text: str = Field(max_length=1000)
    voice: Literal["female", "male"]


@router.post("/tts")
async def speak(body: TtsRequest, db: DbSession) -> Response:
    settings = get_settings()
    voice = getattr(settings, f"tts_voice_{body.lang}_{body.voice}")
    if not (voice and settings.tts_secret and configured()):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "tts_unavailable")
    if not verify(body.text, body.lang, body.sig):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "invalid_signature")
    day = timeutil.local_date(timeutil.utcnow())
    if not await run_in_threadpool(reserve, db, day, len(body.text), daily_limit(day, settings.tts_free_chars_per_month)):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "tts_quota")
    try:
        audio = await run_in_threadpool(synthesize, body.text, voice)
    except Exception:
        logger.exception("Google TTS failed")
        await run_in_threadpool(release, db, day, len(body.text))
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "tts_failed") from None
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
