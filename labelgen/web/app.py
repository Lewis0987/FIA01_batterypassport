"""FastAPI Web UI of the label generator (C2). Loopback only: 127.0.0.1:8002.

Run (only when authorized), from the project root:
    .venv\\Scripts\\python.exe -m labelgen.web

Security (Demo, no login, never deploy to LAN / WAN):
- Host header must be 127.0.0.1:8002 or localhost:8002 (DNS-rebinding protection).
- POST requests must carry an Origin header equal to http://127.0.0.1:8002 or http://localhost:8002
  (cross-site request protection); Sec-Fetch-Site, when sent, must be same-origin.
- POST bodies must be application/json, at most MAX_BODY_BYTES, with a Content-Length.
- No CORS headers are ever sent. No external resources (CSP: 'self' only; preview images are data: URLs).
- Cache-Control: no-store on every response; X-Content-Type-Options, Referrer-Policy, X-Frame-Options.
- Error responses carry an error code and a fixed message only: no paths, stack traces or raw exceptions.
- The server never fetches BASE_URL; it is only validated and written into the QR Code / link.
- Product data is only read from the configured file; nothing is written to disk.

C3-B batch routes (POST /api/batch/preview, /api/batch/download):
- Body limit MAX_BATCH_BODY_BYTES (16 KiB) for these two paths only; every other route keeps MAX_BODY_BYTES.
- At most MAX_CONCURRENT_BATCHES (1) batch at a time, separate from the 4 single-label render slots
  (so at most 4 single + 1 batch requests render at once). Busy -> 429 BATCH_BUSY. The batch slot is
  released by the worker thread itself when the work has really ended (also on error, time limit or a
  client that went away), never earlier.
- BATCH_FAILED (422) lists every product with its status; no token and no image is returned.

C3-C print route (POST /api/verify): check before printing one label. Same guard, 8 KiB body limit, the 4 single-label
render slots (busy -> 429 BUSY) and the same error mapping as /api/download (409 PREVIEW_STALE with its reason).
JSON only (png_sha256, no image). Batch print uses /api/batch/download (multipage-pdf) unchanged.
"""

import json
import logging
import threading
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from labelgen.app.config import LabelGenConfig
from labelgen.app.errors import BatchValidationError, LabelGenError

from . import i18n
from .models import BatchDownloadRequest, BatchSettingsModel, DownloadRequest, LabelSettings, VerifyRequest
from .service import LabelService, StalePreviewError

logger = logging.getLogger("fia01.labelgen.web")

HOST = "127.0.0.1"
PORT = 8002
WEB_DIR = Path(__file__).resolve().parent
MAX_BODY_BYTES = 8 * 1024
MAX_CONCURRENT_RENDERS = 4
MAX_BATCH_BODY_BYTES = 16 * 1024
MAX_CONCURRENT_BATCHES = 1
BATCH_ROUTES = frozenset({"/api/batch/preview", "/api/batch/download"})

STATUS = {
    "PRODUCT_NOT_FOUND": 404, "INVALID_REQUEST": 400, "CONFIG_INVALID": 400, "QR_TOO_DENSE": 422,
    "LAYOUT_OVERFLOW": 422, "GLYPH_MISSING": 422, "FONT_UNAVAILABLE": 503, "DATA_UNAVAILABLE": 503,
    "PREVIEW_STALE": 409, "RENDER_FAILED": 500,
    "BATCH_FAILED": 422, "BATCH_TOO_LARGE": 422, "BATCH_TIMEOUT": 503,
}
_STALE_MESSAGES = {"data_changed": "PREVIEW_STALE_DATA", "settings_changed": "PREVIEW_STALE_SETTINGS",
                   "preview_expired": "PREVIEW_STALE_EXPIRED"}


def body_limit(path: str) -> int:
    return MAX_BATCH_BODY_BYTES if path in BATCH_ROUTES else MAX_BODY_BYTES
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "X-Robots-Tag": "noindex, nofollow",
    "Content-Security-Policy": ("default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; "
                                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"),
}


def _error(code: str, status: int, lang: str, details=None) -> JSONResponse:
    body = {"ok": False, "error": {"code": code, "message": i18n.error_message(code, lang)}}
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(body, status_code=status)


def _safe_details(exc: LabelGenError):
    """Only details that are known to be safe (no paths, no exception text from libraries)."""
    code = exc.code
    if code == "LAYOUT_OVERFLOW":
        return [{"element": d.get("element"), "reason": d.get("reason")} for d in exc.details]
    if code == "GLYPH_MISSING":
        return {k: [f"U+{ord(c):04X}" for c in v] for k, v in exc.missing.items()}
    if code in ("QR_TOO_DENSE", "INVALID_REQUEST", "PRODUCT_NOT_FOUND"):
        return str(exc)  # messages built by labelgen from validated values, never paths
    if code == "PREVIEW_STALE":
        return exc.reason
    return None


def _batch_items(exc: BatchValidationError, lang: str) -> list[dict]:
    """Status of every product of a failed batch (request order); only safe details, no paths."""
    out = []
    for r in exc.results:
        row = {"position": r.index + 1, "product_type": r.product_type, "product_sn": r.product_sn, "ok": r.ok}
        if r.ok:
            row["warnings"] = [{"code": w.code, "message": w.message} for w in r.warnings]
        else:
            row["code"] = r.error_code
            row["message"] = i18n.error_message(r.error_code, lang)
            row["details"] = r.error_details if r.error_details is not None else (
                r.error_message if r.error_code in ("QR_TOO_DENSE", "INVALID_REQUEST", "PRODUCT_NOT_FOUND") else None)
        out.append(row)
    return out


def create_app(config: LabelGenConfig | None = None, *, port: int = PORT) -> FastAPI:
    config = config or LabelGenConfig.from_env()
    service = LabelService(config)
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    allowed_origins = {f"http://{h}" for h in allowed_hosts}
    renders = threading.BoundedSemaphore(MAX_CONCURRENT_RENDERS)
    batch_slots = threading.BoundedSemaphore(MAX_CONCURRENT_BATCHES)
    templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))

    app = FastAPI(title="FIA01 Label Generator (V2-C Demo)", debug=False, docs_url=None, redoc_url=None,
                  openapi_url=None)
    app.state.service = service
    app.state.renders = renders  # exposed for tests (BUSY handling)
    app.state.batch_slots = batch_slots
    app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")

    def ui_lang(request: Request) -> str:
        return i18n.ui_lang(request.headers.get("x-ui-lang") or request.query_params.get("ui"))

    @app.middleware("http")
    async def guard(request: Request, call_next):
        lang = ui_lang(request)
        host = (request.headers.get("host") or "").lower()
        if host not in allowed_hosts:
            response = _error("BAD_HOST", 400, lang)
        elif request.method not in ("GET", "HEAD"):
            origin = request.headers.get("origin")
            site = request.headers.get("sec-fetch-site")
            ctype = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
            length = request.headers.get("content-length")
            if origin not in allowed_origins or (site is not None and site != "same-origin"):
                response = _error("FORBIDDEN_ORIGIN", 403, lang)
            elif ctype != "application/json":
                response = _error("UNSUPPORTED_MEDIA_TYPE", 415, lang)
            elif length is None or not length.isdigit() or int(length) > body_limit(request.url.path):
                response = _error("REQUEST_TOO_LARGE", 413, lang)
            else:
                response = await call_next(request)
        else:
            response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, "INVALID_REQUEST")
        return _error(code, exc.status_code if exc.status_code in (404, 405) else 400, ui_lang(request))

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logger.exception("labelgen web: unexpected error")
        return _error("INTERNAL_ERROR", 500, ui_lang(request))

    async def read_json(request: Request, model):
        raw = await request.body()
        if len(raw) > body_limit(request.url.path):
            return None, _error("REQUEST_TOO_LARGE", 413, ui_lang(request))
        try:
            return model.model_validate_json(raw), None
        except ValidationError as exc:
            details = [{"field": ".".join(str(p) for p in e["loc"]), "type": e["type"]} for e in exc.errors()]
            return None, _error("INVALID_REQUEST", 400, ui_lang(request), details)

    def error_response(request: Request, exc: LabelGenError) -> JSONResponse:
        lang = ui_lang(request)
        if isinstance(exc, StalePreviewError):
            resp = _error("PREVIEW_STALE", 409, lang, exc.reason)
            body = json.loads(resp.body)
            body["error"]["message"] = i18n.error_message(_STALE_MESSAGES[exc.reason], lang)
            return JSONResponse(body, status_code=409)
        if isinstance(exc, BatchValidationError):
            return _error("BATCH_FAILED", 422, lang, {"items": _batch_items(exc, lang)})
        if exc.code in ("DATA_UNAVAILABLE", "FONT_UNAVAILABLE", "RENDER_FAILED"):
            logger.error("labelgen web: %s: %s", exc.code, exc)  # details (paths) to the console only
        if exc.code in ("BATCH_TOO_LARGE", "BATCH_TIMEOUT"):
            return _error(exc.code, STATUS[exc.code], lang, str(exc))  # limits / counts only, no paths
        return _error(exc.code, STATUS.get(exc.code, 400), lang, _safe_details(exc))

    async def run(request: Request, fn, *args):
        if not renders.acquire(blocking=False):
            return None, _error("BUSY", 429, ui_lang(request))
        try:
            return await run_in_threadpool(fn, *args), None
        except LabelGenError as exc:
            return None, error_response(request, exc)
        finally:
            renders.release()

    async def run_batch(request: Request, fn, *args):
        """One batch at a time; the slot is released by the worker thread when the work has really ended."""
        if not batch_slots.acquire(blocking=False):
            return None, _error("BATCH_BUSY", 429, ui_lang(request))
        started = threading.Event()

        def work():
            started.set()
            try:
                return fn(*args)
            finally:
                batch_slots.release()
        try:
            return await run_in_threadpool(work), None
        except LabelGenError as exc:
            return None, error_response(request, exc)
        except BaseException:
            if not started.is_set():  # the thread never ran: give the slot back here
                batch_slots.release()
            raise

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        lang = ui_lang(request)
        return templates.TemplateResponse(request, "index.html", {
            "lang": lang, "t": i18n.UI[lang], "ui_json": i18n.UI[lang], "langs": i18n.UI_LANGS,
            "lang_names": i18n.UI_LANG_NAMES})

    @app.get("/api/meta")
    async def meta(request: Request):
        result, err = await run(request, service.meta)
        return err or JSONResponse({"ok": True, **result})

    @app.post("/api/preview")
    async def preview(request: Request):
        settings, err = await read_json(request, LabelSettings)
        if err:
            return err
        result, err = await run(request, service.preview, settings)
        return err or JSONResponse(result)

    @app.post("/api/download")
    async def download(request: Request):
        req, err = await read_json(request, DownloadRequest)
        if err:
            return err
        result, err = await run(request, service.download, req)
        if err:
            return err
        data, media_type, filename = result
        return Response(data, media_type=media_type, headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "X-Preview-Token": req.preview_token,
        })

    # --- C3-C print ---------------------------------------------------------------------------
    @app.post("/api/verify")
    async def verify(request: Request):
        req, err = await read_json(request, VerifyRequest)
        if err:
            return err
        result, err = await run(request, service.verify, req)
        return err or JSONResponse(result)

    # --- C3-B batch -------------------------------------------------------------------------
    @app.post("/api/batch/preview")
    async def batch_preview(request: Request):
        req, err = await read_json(request, BatchSettingsModel)
        if err:
            return err
        result, err = await run_batch(request, service.batch_preview, req)
        return err or JSONResponse(result)

    @app.post("/api/batch/download")
    async def batch_download(request: Request):
        req, err = await read_json(request, BatchDownloadRequest)
        if err:
            return err
        result, err = await run_batch(request, service.batch_download, req)
        if err:
            return err
        data, media_type, filename = result
        return Response(data, media_type=media_type, headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
        })

    return app
