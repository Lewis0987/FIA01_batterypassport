# FIA01 Digital Product Label System — V1 Demo (PoC)

> **V1 Demo / sample data only.** Not a production system. All product data in
> `data/products.json` is mock data and does not represent real products.
> **Never print Demo QR codes on real products.**

Flow: Product S/N → product URL → QR Code (PNG/SVG) → phone scan → web page
looks up `(ProductType, ProductSN)` in JSON → digital label.

Fixed URL, dynamic data: editing the JSON changes what the same QR shows;
no QR regeneration and no server restart needed.

## Requirements

- Windows, Python 3.14.7 (existing install)
- Project-local virtual environment `.venv` (no global packages, no `--system-site-packages`)

## Setup

```powershell
cd D:\lewis_ProJ\FIA01
python -m venv .venv
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt
.venv\Scripts\python.exe -m pip check
```

| File | Content |
|---|---|
| `requirements.txt` | Runtime: fastapi, uvicorn, jinja2, pydantic, segno (pinned) |
| `requirements-dev.txt` | Runtime + pytest, httpx, zxing-cpp, pillow (pinned) |
| `requirements-lock.txt` | Full `pip freeze` incl. indirect dependencies |

## Run tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Tests use FastAPI TestClient and temporary data files. They do not start a
server, open a network port, or modify `data/products.json`.

## Generate a QR Code

```powershell
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158 --base-url http://192.168.x.x:8000
```

- BASE_URL priority: `--base-url` > env `FIA01_BASE_URL` > `http://localhost:8000`
- BASE_URL may include a path prefix (`https://pp.etica.tw/label`). This only
  builds the URL; sub-path deployment of the web app is **not** implemented.
- BASE_URL must be http/https with a valid host/IP and port; no credentials,
  query string, fragment, whitespace/control/non-ASCII characters.
- Output: `output/qr/{Type}_{SN}.png` and `.svg` (ECC M, quiet zone 4, scale 10).
- The generator is standalone: it does not read `products.json`, does not import
  the web app and needs no server. A QR for a non-existent S/N is allowed
  (useful for 404 tests).

## Run the web app (Phase 1C onward, only when authorized)

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://localhost:8000/FIA01/9875513-04158` (`?lang=zh-TW` for Traditional Chinese).

Phone tests on the LAN (Phase 1D) need a LAN bind address and may trigger a
Windows Firewall prompt — that requires separate authorization.

## URLs and responses

| Request | Response |
|---|---|
| `/{ProductType}/{ProductSN}` existing | 200 label page |
| unknown type / S/N, wrong combination, invalid characters, any other path | 404 page |
| data file missing or invalid while running | 503 page (no stale data) |
| unexpected error | 500 page (no internal details) |

- Paths are case-sensitive. No redirects.
- `/docs`, `/redoc`, `/openapi.json` are disabled; `data/` is not served.
- Responses carry `Cache-Control: no-store` and `X-Robots-Tag: noindex`. No cookies.
- Language: `?lang=en` (default) or `?lang=zh-TW`; anything else → English.

## Data file

`data/products.json` (or env `FIA01_DATA_FILE`) — a JSON array of records:

| Field | Rule (V1 Demo) |
|---|---|
| `product_type`, `product_sn` | required, `A-Z a-z 0-9 -`, 1–64 chars; together the unique key |
| `label_date` | required string `yyyy-mm-dd`, real calendar date, no time/timezone |
| `voltage` | required **string**, positive decimal (`"3.6"`, `"3.60"`, `"48"`); shown as written |
| `voltage_unit` | required, only `"V"` |
| `ul_status` | required, only `"not_provided"` |
| `ul_number`, `ul_info` | optional, must be `null` while `ul_status` is `not_provided` |

The file is read and validated on **every request**. Any problem rejects the
whole file (fail-closed): unknown fields, duplicate keys inside an object,
duplicate `(product_type, product_sn)`, bad date/voltage/unit/UL status,
invalid JSON. At startup this aborts the server with the reason on the console;
while running it returns 503 until the file is fixed (no restart needed).

## Project layout

```
app/        main.py (routes, errors) · config.py · models.py · repository.py · i18n.py
            templates/ base.html label.html error.html · static/css/label.css
data/       products.json (mock data)
tools/      gen_qr.py (standalone QR generator)
tests/      conftest.py · test_data.py · test_routes.py · test_qr.py · svg_qr.py (test-only SVG parser)
output/qr/  generated QR files (not versioned)
```

## Known limitations (V1 Demo)

- Every request re-reads the JSON file; fine for a few records only.
- Saving the JSON while a request reads it can briefly return 503.
- HTTP only; local / LAN demo only. Not for WAN exposure.
- Sequential S/Ns can be guessed (see deferred F-16).
- CSS uses the root path `/static/...`; sub-path deployment would need changes.
- Starlette prints a deprecation warning about `httpx` in its TestClient (tests still pass).
- The SVG check in tests uses a parser for Segno's SVG output only; real browser
  rendering of the SVG is a separate manual check.

## Deferred (not in V1 Demo)

F-01 Label Date definition · F-02 Voltage definition · F-03 S/N rules ·
F-04 FIA01 classification · F-05 UL data · F-06 regulations · F-07 domain ·
F-08 server OS · F-09 data source · F-10 database · F-11 MES · F-12 WAN/LAN ·
F-13 label size · F-14 QR print spec · F-15 logo/brand · F-16 public data scope & security ·
F-17 atomic write / data versioning · F-18 other UL statuses.
