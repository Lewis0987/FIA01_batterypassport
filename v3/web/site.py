"""FIA01 V3 site entry point: the V3 JSON API plus the CSR product page (V3-P4).

    create_site() builds a NEW application with v3.app.main.create_app() (the backend module and its module-level
    `app` are not changed) and adds:
      GET /v3/{ProductType}/{ProductSN}  -> the fixed HTML shell (page.html). No product data is read or embedded:
                                            the browser fetches GET /api/v1/labels/{ProductType}/{ProductSN}.
      GET /FIA01/{ProductSN}             -> the same shell (L2-A3 product URL without "/v3"; FIA01 only, no redirect).
      GET /v3-assets/{name}              -> one of 5 whitelisted files, loaded once at startup, fixed MIME types.
    Everything else (API routes, security headers, JSON errors, 405 + Allow, no /docs, no trailing-slash redirect,
    no CORS, startup data check) comes unchanged from create_app().

Run (only when authorized), from the project root, bound to 127.0.0.1 only:
    .venv\\Scripts\\python.exe -m uvicorn v3.web.site:app --host 127.0.0.1 --port 8003 --no-server-header
The backend alone stays available as v3.app.main:app.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import Response

from v3.app.errors import NOT_FOUND, SECURITY_HEADERS, error_response
from v3.app.main import create_app
from v3.app.provider import LabelProvider

WEB_DIR = Path(__file__).resolve().parent
ASSETS_DIR = WEB_DIR / "assets"
PAGE_FILE = WEB_DIR / "page.html"

# The only files served under /v3-assets/ (exact, case-sensitive names) and their fixed media types.
# Fixed types: the local mimetypes table can differ between machines (e.g. ".mjs" -> text/plain on Windows),
# and with "X-Content-Type-Options: nosniff" a wrong type stops the browser from running the file.
ASSET_TYPES = {
    "v3-label.css": "text/css; charset=utf-8",
    "v3-core.js": "text/javascript; charset=utf-8",
    "v3-page.js": "text/javascript; charset=utf-8",
    # Official ETICA logos (L2-A3): vector paths taken from Etica_LOGO_202411 (PDF), no script / external reference.
    "etica-logo-combined.svg": "image/svg+xml",
    "etica-logo.svg": "image/svg+xml",
}

# Sent with the HTML shell only. The shell has no inline script / style; data is fetched from the same origin.
CONTENT_SECURITY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def create_site(provider: LabelProvider | None = None) -> FastAPI:
    app = create_app(provider)  # a new application instance every call
    page = PAGE_FILE.read_bytes()
    assets = {name: (ASSETS_DIR / name).read_bytes() for name in ASSET_TYPES}
    page_headers = {**SECURITY_HEADERS, "Content-Security-Policy": CONTENT_SECURITY_POLICY}

    def shell() -> Response:
        # Same shell for every product: whether the product exists is decided by the API (Demo: HTTP 200 shell).
        return Response(page, media_type="text/html; charset=utf-8", headers=page_headers)

    @app.get("/v3/{product_type}/{product_sn}")
    def product_page(product_type: str, product_sn: str):
        return shell()

    # L2-A3: product URL without the version prefix, FIA01 only (case-sensitive). Same shell, same headers, no redirect.
    @app.get("/FIA01/{product_sn}")
    def product_page_unversioned(product_sn: str):
        return shell()

    @app.get("/v3-assets/{name}")
    def asset(name: str):
        content = assets.get(name)
        if content is None:
            return error_response(NOT_FOUND)
        return Response(content, media_type=ASSET_TYPES[name], headers=SECURITY_HEADERS)

    return app


app = create_site()
