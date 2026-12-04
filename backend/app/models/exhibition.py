"""Exhibitions: a dated, ordered set of artworks shown only during the exhibition period."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import TABLE_OPTIONS, Base


class Exhibition(Base):
    __tablename__ = "exhibitions"
    __table_args__ = (
        Index("idx_exhibitions_period", "start_date", "end_date"),
        TABLE_OPTIONS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    venue_name: Mapped[str | None] = mapped_column(String(255))
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    organizer: Mapped[str | None] = mapped_column(String(255))
    summary: Mapped[str | None] = mapped_column(Text)
    official_url: Mapped[str | None] = mapped_column(String(1024))
    # 포스터 이미지 파일 이름(전시 이미지 폴더 안)과 출처 표기
    poster: Mapped[str | None] = mapped_column(String(255))
    poster_credit: Mapped[str | None] = mapped_column(String(255))
    # 주최 측과 협의하지 않은 시연용 전시. 화면에 "예시"로 표시한다.
    is_sample: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
    # 전시장 위치. 좌표가 없으면 위치 확인을 통과할 수 없어 홍보용 작품만 보인다.
    venue_lat: Mapped[float | None] = mapped_column(Double)
    venue_lng: Mapped[float | None] = mapped_column(Double)
    venue_radius_m: Mapped[int] = mapped_column(
        Integer, nullable=False, default=300, server_default=text("300")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class ExhibitionArtwork(Base):
    __tablename__ = "exhibition_artworks"
    __table_args__ = TABLE_OPTIONS

    exhibition_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("exhibitions.id", name="fk_exhibition_artworks_exhibition", ondelete="CASCADE"),
        primary_key=True,
    )
    artwork_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("artworks.id", name="fk_exhibition_artworks_artwork", ondelete="CASCADE"),
        primary_key=True,
    )
    # 관람 동선 순서
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    # 교체 전시: 비어 있으면 전시 기간 내내 걸려 있다.
    show_from: Mapped[date | None] = mapped_column(Date)
    show_until: Mapped[date | None] = mapped_column(Date)
    # 전시장 밖에서도 보이는 홍보용 작품
    is_promo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )
