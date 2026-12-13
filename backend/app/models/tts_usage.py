"""Characters sent to Google TTS per day, so the free monthly quota is never exceeded."""

from datetime import date

from sqlalchemy import Date, Integer, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import TABLE_OPTIONS, Base


class TtsUsage(Base):
    __tablename__ = "tts_usage"
    __table_args__ = (TABLE_OPTIONS,)

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    chars: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
