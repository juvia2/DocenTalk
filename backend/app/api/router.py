"""Collect every route module under the ``/api`` prefix."""

from fastapi import APIRouter

from app.api.routes import (
    artists,
    artworks,
    chat,
    diary,
    exhibition_reviews,
    exhibition_sites,
    exhibitions,
    follows,
    health,
    library,
    likes,
    movements,
    mypage,
    recommendations,
    social,
    tts,
)

api_router = APIRouter()
for module in (
    health,
    movements,
    artists,
    artworks,
    exhibitions,
    exhibition_reviews,
    exhibition_sites,
    chat,
    diary,
    likes,
    follows,
    library,
    recommendations,
    mypage,
    social,
    tts,
):
    api_router.include_router(module.router)
