"""Error codes, fixed English messages and the uniform JSON error format of the V3 API.

Every error body is exactly {"ok": false, "error": {"code": ..., "message": ...}}.
Messages are fixed text: no exception text, file path, traceback or request echo is ever returned.
The frontend shows its own (Chinese / English) text by error code.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from v2.app.repository import DataUnavailableError

logger = logging.getLogger("fia01.v3")

# Sent on every response, success and error. They are not access control.
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex, nofollow",
    "Referrer-Policy": "no-referrer",
}

PRODUCT_NOT_FOUND = "PRODUCT_NOT_FOUND"
NOT_FOUND = "NOT_FOUND"
METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
DATA_UNAVAILABLE = "DATA_UNAVAILABLE"
INTERNAL_ERROR = "INTERNAL_ERROR"

# code -> (HTTP status, fixed message)
ERRORS = {
    PRODUCT_NOT_FOUND: (404, "Product not found"),
    NOT_FOUND: (404, "Not found"),
    METHOD_NOT_ALLOWED: (405, "Method not allowed"),
    DATA_UNAVAILABLE: (503, "Product data is temporarily unavailable"),
    INTERNAL_ERROR: (500, "Internal error"),
}


def error_response(code: str, extra_headers: dict[str, str] | None = None) -> JSONResponse:
    status, message = ERRORS[code]
    headers = dict(SECURITY_HEADERS)
    if extra_headers:
        headers.update(extra_headers)
    return JSONResponse({"ok": False, "error": {"code": code, "message": message}}, status_code=status, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        # Raised by the router: unknown path (404) or method not allowed (405, keeps the Allow header).
        if exc.status_code == 405:
            allow = (exc.headers or {}).get("Allow")
            return error_response(METHOD_NOT_ALLOWED, {"Allow": allow} if allow else None)
        if exc.status_code >= 500:
            return error_response(INTERNAL_ERROR)
        return error_response(NOT_FOUND)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Replaces FastAPI's default 422 {"detail": ...} body.
        return error_response(PRODUCT_NOT_FOUND)

    @app.exception_handler(DataUnavailableError)
    async def data_unavailable(request: Request, exc: DataUnavailableError):
        # Details (they contain the local file path) go to the console log only.
        logger.error("FIA01 V3 label data unavailable: %s", exc)
        return error_response(DATA_UNAVAILABLE)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.exception("FIA01 V3 unexpected error")
        return error_response(INTERNAL_ERROR)
