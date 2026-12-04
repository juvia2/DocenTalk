"""본 DB의 전시 기록·관람평·관람 기록. 작성자는 닉네임과 공개 id만 내보낸다."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints


class ExhibitionRecordOut(BaseModel):
    slug: str
    title: str
    organizer: str | None
    venue_name: str | None
    start_date: date
    end_date: date
    review_count: int = 0


class ReviewOut(BaseModel):
    id: int
    author_nickname: str
    author_public_id: str
    content: str
    created_at: datetime
    edited: bool


class ReviewFeed(BaseModel):
    items: list[ReviewOut]
    next_cursor: int | None = None


class MyReview(BaseModel):
    review: ReviewOut | None
    can_write: bool
    reason: Literal["guest", "not_visited", "expired"] | None


class ReviewWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class VisitOut(BaseModel):
    slug: str
    title: str
    venue_name: str | None
    visited_on: date
    has_review: bool


class TransferCode(BaseModel):
    code: str


class TransferClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(max_length=200)]
