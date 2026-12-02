"""C3-B F1 (Unclosed ZipFile): build_zip must release the ZipFile and then its buffer explicitly on every
failure, re-raise the original exception unchanged, and never leave anything for ZipFile.__del__ / GC.

Each failure case checks: the ZipFile is closed (fp is None), the buffer is closed, the original exception
object / type / code is what the caller gets, no ZIP bytes are returned, and after the exception has been
kept in a reference cycle (as the Web stack does) and garbage-collected, no unraisable exception occurred.
"""

import gc
import io
import json
import sys
import threading
import zipfile
from types import SimpleNamespace

import anyio
import pytest
from fastapi.testclient import TestClient

from labelgen.app import bundle as bundlemod
from labelgen.app.batch import BatchSettings, Deadline, plan_batch
from labelgen.app.bundle import BundleOptions, build_zip
from labelgen.app.errors import BatchLimitError, BatchTimeoutError
from labelgen.app.render_common import RenderError
from labelgen.web import service as servicemod
from labelgen.web.app import create_app

from .conftest import BASE, KEYS
from .test_web_c3b import URL, bdownload, bpreview, bs, cfg, slot_free

ALL = BundleOptions(png=True, svg=True, pdf=True, multipage_pdf=True)


@pytest.fixture(scope="module")
def plan_b(snapshot, font):
    return plan_batch(snapshot, KEYS, font=font, settings=BatchSettings("B", 300, "en", BASE))


@pytest.fixture
def writers(monkeypatch):
    """Every _ZipWriter that build_zip creates during the test."""
    made = []

    class Recording(bundlemod._ZipWriter):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            made.append(self)
    monkeypatch.setattr(bundlemod, "_ZipWriter", Recording)
    return made


@pytest.fixture
def unraisable(monkeypatch):
    """Records what would be reported as 'Exception ignored ...' (PytestUnraisableExceptionWarning)."""
    seen = []
    monkeypatch.setattr(sys, "unraisablehook", lambda u: seen.append(f"{u.exc_type.__name__}: {u.exc_value}"))
    return seen


def released(w) -> bool:
    return w._discarded and w.zf.fp is None and w.buf.closed


def fails(fn, exc_type, unraisable):
    """Run fn, expect exc_type; keep the exception in a reference cycle (like the Web stack), collect, check."""
    with pytest.raises(exc_type) as ei:
        fn()
    exc = ei.value
    cycle = {"exc": exc, "tb": exc.__traceback__}
    cycle["self"] = cycle
    del ei, cycle
    gc.collect()
    assert unraisable == []
    return exc


def ticking(limit):
    t = iter(range(0, 10**6, 10))
    return Deadline(limit, clock=lambda: next(t))


# --- failure cases (core) ---------------------------------------------------------------------------

def test_timeout_while_writing(plan_b, font, writers, unraisable):
    exc = fails(lambda: build_zip(plan_b, font, ALL, deadline=ticking(25)), BatchTimeoutError, unraisable)
    assert exc.code == "BATCH_TIMEOUT" and "output of product" in str(exc)
    assert len(writers) == 1 and released(writers[0])
    assert not getattr(exc, "__notes__", None)                    # clean cleanup adds nothing


def test_size_limit_while_writing(plan_b, font, writers, unraisable):
    exc = fails(lambda: build_zip(plan_b, font, ALL, max_bytes=100_000), BatchLimitError, unraisable)
    assert exc.code == "BATCH_TOO_LARGE" and "100000 bytes" in str(exc)
    assert len(writers) == 1 and released(writers[0])


def test_final_size_check_at_close(unraisable):
    w = bundlemod._ZipWriter(1_000_000)
    w.add("png/a.png", b"x" * 1000)
    w.max_bytes = 500                                             # the finished ZIP is now too large
    exc = fails(w.close, BatchLimitError, unraisable)
    assert exc.code == "BATCH_TOO_LARGE" and released(w)


@pytest.mark.parametrize("kw", [{"max_members": 5}, {"max_pages": 4}])
def test_member_and_page_limits_refuse_before_any_zip(plan_b, font, writers, unraisable, kw):
    exc = fails(lambda: build_zip(plan_b, font, ALL, **kw), BatchLimitError, unraisable)
    assert exc.code == "BATCH_TOO_LARGE" and writers == []         # refused before a ZipFile exists


def test_renderer_failure(plan_b, font, writers, unraisable, monkeypatch):
    real, n = bundlemod.render, []

    def failing(L, f, fmt):
        n.append(1)
        if len(n) == 5:
            raise RenderError("simulated renderer failure")
        return real(L, f, fmt)
    monkeypatch.setattr(bundlemod, "render", failing)
    exc = fails(lambda: build_zip(plan_b, font, ALL), RenderError, unraisable)
    assert exc.code == "RENDER_FAILED" and str(exc) == "simulated renderer failure"
    assert len(writers) == 1 and released(writers[0])


def test_zip_write_failure(plan_b, font, writers, unraisable, monkeypatch):
    boom = OSError("simulated ZIP write failure")
    real, n = zipfile.ZipFile.writestr, []

    def writestr(self, *a, **k):
        n.append(1)
        if len(n) == 3:
            raise boom
        return real(self, *a, **k)
    monkeypatch.setattr(zipfile.ZipFile, "writestr", writestr)
    exc = fails(lambda: build_zip(plan_b, font, ALL), OSError, unraisable)
    assert exc is boom and len(writers) == 1 and released(writers[0])


def test_zip_finish_failure(plan_b, font, writers, unraisable, monkeypatch):
    boom = OSError("simulated failure while writing the central directory")

    def end_record(self):
        raise boom
    monkeypatch.setattr(zipfile.ZipFile, "_write_end_record", end_record)
    exc = fails(lambda: build_zip(plan_b, font, ALL), OSError, unraisable)
    assert exc is boom and len(writers) == 1 and released(writers[0])


def test_interrupt_is_not_swallowed(plan_b, font, writers, unraisable, monkeypatch):
    def interrupt(*a):
        raise KeyboardInterrupt
    monkeypatch.setattr(bundlemod, "render", interrupt)
    fails(lambda: build_zip(plan_b, font, ALL), KeyboardInterrupt, unraisable)
    assert len(writers) == 1 and released(writers[0])


# --- discard() itself ---------------------------------------------------------------------------------

def test_discard_is_idempotent(unraisable):
    w = bundlemod._ZipWriter(1_000_000)
    w.add("png/a.png", b"x")
    assert w.discard() == [] and released(w)
    assert w.discard() == [] and w.discard() == [] and released(w)
    w2 = bundlemod._ZipWriter(1_000_000)
    w2.add("png/a.png", b"x")
    data = w2.close()                                              # success path releases too
    assert released(w2) and w2.discard() == []
    assert zipfile.ZipFile(io.BytesIO(data)).read("png/a.png") == b"x"  # returned bytes are unaffected
    gc.collect()
    assert unraisable == []


def test_cleanup_failure_keeps_original_error_and_frees_the_rest(plan_b, font, unraisable, monkeypatch):
    made = []

    class FailingClose(bundlemod._ZipWriter):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            real, calls = self.zf.close, []

            def close():
                real()                                             # really closes, then reports a failure once
                if not calls:
                    calls.append(1)
                    raise RuntimeError("simulated ZipFile.close failure")
            self.zf.close = close
            made.append(self)
    monkeypatch.setattr(bundlemod, "_ZipWriter", FailingClose)
    exc = fails(lambda: build_zip(plan_b, font, ALL, deadline=ticking(25)), BatchTimeoutError, unraisable)
    assert exc.code == "BATCH_TIMEOUT"                             # original type / code / message unchanged
    assert exc.__notes__ == ["ZIP cleanup: closing the ZipFile failed: RuntimeError: simulated ZipFile.close failure"]
    assert made[0].buf.closed and made[0].zf.fp is None            # the buffer was still released
    assert made[0].discard() == []                                 # no second cleanup attempt


def test_cleanup_failure_before_zip_closed_and_buffer_failure(plan_b, font, unraisable, monkeypatch):
    class FailingBuffer(io.BytesIO):
        def close(self):
            super().close()
            raise RuntimeError("simulated buffer close failure")
    made = []

    class Both(bundlemod._ZipWriter):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            real, calls = self.zf.close, []

            def close():                                           # first call fails WITHOUT closing (worst case)
                if not calls:
                    calls.append(1)
                    raise RuntimeError("simulated ZipFile.close failure")
                return real()                                      # later calls (e.g. __del__) behave normally
            self.zf.close = close
            made.append(self)
    monkeypatch.setattr(bundlemod, "io", SimpleNamespace(BytesIO=FailingBuffer))
    monkeypatch.setattr(bundlemod, "_ZipWriter", Both)
    boom = RenderError("simulated renderer failure")

    def failing(*a):
        raise boom
    monkeypatch.setattr(bundlemod, "render", failing)
    exc = fails(lambda: build_zip(plan_b, font, ALL), RenderError, unraisable)
    assert exc is boom and exc.__notes__ == [
        "ZIP cleanup: closing the ZipFile failed: RuntimeError: simulated ZipFile.close failure",
        "ZIP cleanup: closing the buffer failed: RuntimeError: simulated buffer close failure"]
    w = made[0]
    assert w.zf.fp is None and w.buf.closed                        # __del__ has nothing left to retry


# --- success ------------------------------------------------------------------------------------------

def test_success_unchanged_and_released(plan_b, font, writers, unraisable):
    z1 = build_zip(plan_b, font, ALL)
    z2 = build_zip(plan_b, font, ALL)
    assert z1.data == z2.data and len(writers) == 2 and all(released(w) for w in writers)
    zf = zipfile.ZipFile(io.BytesIO(z1.data))
    assert zf.testzip() is None and len(zf.namelist()) == 17
    assert json.loads(zf.read("manifest.json")) == z1.manifest
    gc.collect()
    assert unraisable == []


# --- Web path (TestClient) ------------------------------------------------------------------------------

def collect_clean(unraisable):
    gc.collect()
    assert unraisable == []


def test_web_timeout_during_download_then_gc(writers, unraisable, monkeypatch):
    """The original reproduction: download times out while the ZIP is written, then GC runs."""
    c = TestClient(create_app(cfg()), base_url=URL)
    s = bs()
    p = bpreview(c, s).json()
    ticks = iter(range(0, 10**6, 10))
    monkeypatch.setattr(servicemod, "Deadline", lambda: Deadline(95, clock=lambda: next(ticks)))
    r = bdownload(c, s, p)
    assert r.status_code == 503 and r.json()["error"]["code"] == "BATCH_TIMEOUT"
    assert r.headers["content-type"].startswith("application/json") and "content-disposition" not in r.headers
    assert slot_free(c) and len(writers) == 1 and released(writers[0])
    del r
    collect_clean(unraisable)


def test_web_size_limit_and_render_failure(writers, unraisable, monkeypatch):
    c = TestClient(create_app(cfg()), base_url=URL, raise_server_exceptions=False)
    s = bs()
    p = bpreview(c, s).json()
    monkeypatch.setattr(servicemod, "build_zip", lambda *a, **k: build_zip(*a, **k, max_bytes=100_000))
    r = bdownload(c, s, p)
    assert r.status_code == 422 and r.json()["error"]["code"] == "BATCH_TOO_LARGE" and slot_free(c)
    monkeypatch.setattr(servicemod, "build_zip", build_zip)

    def failing(*a):
        raise RenderError("simulated renderer failure")
    monkeypatch.setattr(bundlemod, "render", failing)
    r = bdownload(c, s, p)
    assert r.status_code == 500 and r.json()["error"]["code"] == "RENDER_FAILED" and slot_free(c)
    assert "content-disposition" not in r.headers
    assert len(writers) == 2 and all(released(w) for w in writers)
    del r
    collect_clean(unraisable)


def test_web_cancelled_request(writers, unraisable, monkeypatch):
    """The client goes away (the request task is cancelled) while the ZIP is being written: the worker
    thread finishes on its own, then the ZIP resources and the batch slot are released; nothing is sent."""
    app = create_app(cfg())
    c = TestClient(app, base_url=URL)
    s = bs()
    p = bpreview(c, s).json()
    entered, go = threading.Event(), threading.Event()

    def blocking(*a):
        entered.set()
        assert go.wait(30)
        raise RenderError("simulated failure after the client went away")
    monkeypatch.setattr(bundlemod, "render", blocking)
    body = json.dumps({**s, "kind": "zip", "formats": ["png", "svg", "pdf"], "include_multipage": True,
                       "batch_token": p["batch_token"], "data_sha256": p["data_sha256"]}).encode()
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
             "path": "/api/batch/download", "raw_path": b"/api/batch/download", "query_string": b"",
             "root_path": "", "client": ("127.0.0.1", 50000), "server": ("127.0.0.1", 8002),
             "headers": [(b"host", b"127.0.0.1:8002"), (b"origin", URL.encode()),
                         (b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]}
    sent, during = [], {}

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(m):
        sent.append(m)

    async def main():
        async with anyio.create_task_group() as tg:
            tg.start_soon(app, scope, receive, send)
            await anyio.to_thread.run_sync(entered.wait, 30)
            tg.cancel_scope.cancel()                               # the request is cancelled mid-work
            during["slot_free"] = slot_free(c)                      # the worker still runs: slot still held
            during["released"] = released(writers[0])
            go.set()                                               # let the worker finish (and fail)
    anyio.run(main)
    assert during == {"slot_free": False, "released": False}
    assert slot_free(c) and len(writers) == 1 and released(writers[0])
    assert not any(m["type"] == "http.response.start" and m["status"] == 200 for m in sent)
    assert not any(m["type"] == "http.response.body" and m.get("body", b"")[:2] == b"PK" for m in sent)
    collect_clean(unraisable)
