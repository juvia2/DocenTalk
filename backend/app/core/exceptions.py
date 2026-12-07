"""Service-level errors and their HTTP mapping.

Services raise these instead of ``HTTPException`` so they stay HTTP-agnostic;
``register_exception_handlers`` turns them into ``{"detail": ...}`` responses.
"""

from fastapi import FastAPI, Request, status
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.i18n import parse_lang, translate


class NotFoundError(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


def register_exception_handlers(app: FastAPI) -> None:
    # 오류 문구는 서비스가 한국어로 던지고, ?lang=en 일 때만 여기서 영어로 바꾼다 (app/i18n.py).
    @app.exception_handler(NotFoundError)
    def _not_found(request: Request, exc: NotFoundError) -> JSONResponse:
        lang = parse_lang(request.query_params.get("lang"))
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": translate(exc.detail, lang)},
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if isinstance(exc.detail, str):
            lang = parse_lang(request.query_params.get("lang"))
            exc = StarletteHTTPException(exc.status_code, translate(exc.detail, lang), exc.headers)
        return await http_exception_handler(request, exc)
