"""FastAPI entry point (V2 Demo).

Run (only when authorized), from the project root:
    .venv\\Scripts\\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config, i18n, presentation
from .models import is_valid_identifier
from .repository import DataUnavailableError, JsonLabelRepository

logger = logging.getLogger("fia01.v2")

SECURITY_HEADERS = {
    # Phones must always fetch current data (same QR, updated data).
    "Cache-Control": "no-store",
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


def create_app(
    data_file: Path | None = None,
    repository: JsonLabelRepository | None = None,
) -> FastAPI:
    repo = repository or JsonLabelRepository(data_file or config.data_file())
    templates = Jinja2Templates(directory=str(config.TEMPLATES_DIR))
    templates.env.globals.update(
        lang_names=i18n.LANG_NAMES,
        supported_langs=i18n.SUPPORTED_LANGS,
        primary_field=presentation.PRIMARY_FIELD,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Fail-closed at startup: refuse to start on unusable data.
        try:
            count = len(repo.load_all())
        except DataUnavailableError as exc:
            logger.error("FIA01 startup aborted: %s", exc)
            raise RuntimeError(f"FIA01 startup aborted: label data is unusable: {exc}") from None
        logger.info("FIA01 label data loaded: %d record(s) from %s", count, repo.path)
        yield

    app = FastAPI(
        title="FIA01 Digital Product Label (V2 Demo)",
        debug=False,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")

    def render_error(
        request: Request,
        status_code: int,
        product_type: str | None = None,
        product_sn: str | None = None,
    ) -> HTMLResponse:
        lang = i18n.resolve_lang(request.query_params.get("lang"))
        kind = str(status_code) if status_code in (404, 500, 503) else "other"
        return templates.TemplateResponse(
            request,
            "error.html",
            {
                "lang": lang,
                "t": i18n.strings(lang),
                "status_code": status_code,
                "kind": kind,
                # Echo only what the visitor asked for (auto-escaped, max 64 chars).
                "query_type": (product_type or "")[:64],
                "query_sn": (product_sn or "")[:64],
            },
            status_code=status_code,
            headers=SECURITY_HEADERS,
        )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return render_error(request, exc.status_code)

    @app.exception_handler(DataUnavailableError)
    async def data_unavailable(request: Request, exc: DataUnavailableError):
        # Details go to the console only, never to the page.
        logger.error("FIA01 label data unavailable: %s", exc)
        return render_error(request, 503)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.exception("FIA01 unexpected error")
        return render_error(request, 500)

    @app.get("/{product_type}/{product_sn}", response_class=HTMLResponse)
    def label_page(request: Request, product_type: str, product_sn: str):
        if not (is_valid_identifier(product_type) and is_valid_identifier(product_sn)):
            return render_error(request, 404, product_type, product_sn)

        label = repo.get(product_type, product_sn)  # DataUnavailableError -> 503
        if label is None:
            return render_error(request, 404, product_type, product_sn)

        lang = i18n.resolve_lang(request.query_params.get("lang"))
        return templates.TemplateResponse(
            request,
            "label.html",
            {
                "lang": lang,
                "t": i18n.strings(lang),
                "label": label,
                "cards": presentation.build_cards(label),
            },
            headers=SECURITY_HEADERS,
        )

    return app


app = create_app()
