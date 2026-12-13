"""Daily character budget for Google TTS, kept at 90% of the free monthly quota."""

import calendar
from datetime import date

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.tts_usage import TtsUsage


def daily_limit(day: date, free_per_month: int) -> int:
    return int(free_per_month * 0.9 // calendar.monthrange(day.year, day.month)[1])


def reserve(db: Session, day: date, n: int, limit: int) -> bool:
    """Add ``n`` to today's count unless that passes ``limit``. One conditional UPDATE, so concurrent requests cannot overshoot."""
    if db.get(TtsUsage, day) is None:
        try:
            db.add(TtsUsage(day=day, chars=0))
            db.commit()
        except IntegrityError:  # another request created the row first
            db.rollback()
    result = db.execute(
        update(TtsUsage)
        .where(TtsUsage.day == day, TtsUsage.chars + n <= limit)
        .values(chars=TtsUsage.chars + n)
    )
    db.commit()
    return result.rowcount == 1


def release(db: Session, day: date, n: int) -> None:
    """Give back a reservation when synthesis failed, so provider errors cannot use up the day's budget."""
    db.execute(update(TtsUsage).where(TtsUsage.day == day, TtsUsage.chars >= n).values(chars=TtsUsage.chars - n))
    db.commit()
