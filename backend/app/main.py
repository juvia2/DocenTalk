"""FastAPI application entry point.

Run from ``backend/``::

    uv run uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.mcp import collection_server
from app.services import exhibition_record_service

settings = get_settings()


@asynccontextmanager
async def lifespan(app):
    await run_in_threadpool(exhibition_record_service.sync_all)
    server = collection_server.new_transport()
    async with server.session_manager.run():
        yield


app = FastAPI(title="Docentalk API", lifespan=lifespan)
register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "MCP-Protocol-Version",
        "Mcp-Session-Id",
        "X-Exhibition-Pass",
    ],
    expose_headers=["Mcp-Session-Id"],
)

app.include_router(api_router, prefix="/api")

app.mount("/mcp", collection_server.mcp_app)
