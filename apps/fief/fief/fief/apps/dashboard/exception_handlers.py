from collections.abc import Callable

from fastapi import Request
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from fief.templates import templates

__all__ = ["exception_handlers"]


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> Response:
    return templates.TemplateResponse(
        request,
        "admin/error.html",
        {"status_code": exc.status_code, "detail": exc.detail},
        status_code=exc.status_code,
        headers=getattr(exc, "headers", None),
    )


exception_handlers: dict[type[Exception], Callable] = {
    StarletteHTTPException: http_exception_handler,
}