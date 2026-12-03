"""FastAPI entry point of the V3 JSON API (V3-P2 backend).

Endpoints (GET only): /api/v1/labels/{ProductType}/{ProductSN}, /api/v1/health.
No /docs, /redoc or /openapi.json. No trailing-slash redirect. No CORS (same origin).

Run (only when authorized - V3-P3), from the project root, bound to 127.0.0.1 only:
    .venv\\Scripts\\python.exe -m uvicorn v3.app.main:app --host 127.0.0.1 --port 8003
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from v2.app.models import is_valid_identifier
from v2.app.repository import DataUnavailableError

from .errors import PRODUCT_NOT_FOUND, SECURITY_HEADERS, error_response, register_error_handlers
from .provider import LabelProvider, default_provider
from .schema import HealthResponse, LabelResponse, to_public

logger = logging.getLogger("fia01.v3")


def create_app(provider: LabelProvider | None = None) -> FastAPI:
    provider = provider if provider is not None else default_provider()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Fail-closed at startup: refuse to start on unusable data (same rule as V2).
        try:
            count = provider.check()
        except DataUnavailableError as exc:
            logger.error("FIA01 V3 startup aborted: %s", exc)
            raise RuntimeError("FIA01 V3 startup aborted: label data is unusable") from None
        logger.info("FIA01 V3 API started: %d label record(s) valid", count)
        yield
        logger.info("FIA01 V3 API stopped")

    app = FastAPI(
        title="FIA01 Digital Product Label API (V3)",
        debug=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
        lifespan=lifespan,
    )
    register_error_handlers(app)

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    @app.get("/api/v1/health")
    def health():
        # Liveness only: does not read product data.
        return JSONResponse(HealthResponse().model_dump(mode="json"), headers=SECURITY_HEADERS)

    @app.get("/api/v1/labels/{product_type}/{product_sn}")
    def get_label(product_type: str, product_sn: str):
        if not (is_valid_identifier(product_type) and is_valid_identifier(product_sn)):
            return error_response(PRODUCT_NOT_FOUND)  # no data read for an invalid identifier
        label = provider.get(product_type, product_sn)  # DataUnavailableError -> 503
        if label is None:
            return error_response(PRODUCT_NOT_FOUND)
        body = LabelResponse(data=to_public(label))
        return JSONResponse(body.model_dump(mode="json"), headers=SECURITY_HEADERS)

    return app


app = create_app()
