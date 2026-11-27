# FIA01 — 目錄重構 R0／R1 驗收紀錄

日期：2026-11-28　分支：`feature/v2-demo`　HEAD：`11bcc2f`（OR V1 Demo，tag `v1.0-demo`）

## R0 Baseline Freeze

| 項目 | 結果 | 證據 |
|---|---|---|
| Git | Branch、HEAD、Tag 與預期一致；`main`、`develop`、`feature/v2-demo` 都指向 `11bcc2f`；Working tree clean | `r0_git.txt` |
| 檔案清單／SHA256 | 共 88 個檔案（不含 `.venv`、`.git`、`__pycache__`） | `r0_files.txt`、`r0_sha256.txt` |
| Regression | 199 passed、0 failed、0 skipped、1 warning（F-19），rc=0 | `r0_pytest.txt` |
| 測試 ID | 199 個，與 Phase 1D Final 完全一致 | `r0_test_ids.txt`、`r0_passed_ids.txt` |
| pip check | No broken requirements found | `r0_pip_check.txt` |
| HTML／CSS Snapshot | TestClient 擷取 42 個 Response：5 筆產品 × 4 種語言參數、404 × 12、307／404 static、405 × 3、CSS、503 × 2、500 × 2（以注入 Repository 觸發） | `r0_snapshot/` |

**觀察**：

- 第一次執行 pytest 時，199 項全部通過，但結束清理階段在 `%TEMP%\pytest-of-Water\pytest-current`（Phase 1D 遺留的 symlink）發生 PermissionError，導致 rc=1。紀錄保存在 `r0_pytest_default_basetemp_ERROR.txt`。
- 之後 R0 和 R1 一律改用 `--basetemp=<scratchpad 專用目錄>` 執行，不刪除或修改專案以外的檔案。

## R1 V1 目錄搬移

- 使用一般檔案搬移（PowerShell `Move-Item`），**沒有使用 `git mv`**。
- 搬移內容：`app/` → `v1/app/`、`data/` → `v1/data/`、`tests/` → `v1/tests/`。
- 新增空白的 `v1/__init__.py`。
- `tools/`、`reports/`、`output/`、`README.md` 都在原位，沒有更動。

### 實際修改內容（14 行，詳見 `r1_code_diff.txt`）

| 檔案 | 修改 |
|---|---|
| `v1/app/main.py` | 3 行：`from app...` → 相對 import `from . / .models / .repository` |
| `v1/app/repository.py` | 1 行：`from .models import Label` |
| `v1/tests/conftest.py` | 1 行：`from v1.app.main` |
| `v1/tests/test_data.py` | 2 行：`v1.app.repository`、`v1.tests.conftest` |
| `v1/tests/test_routes.py` | 3 行：`v1.app.main`、`v1.app.repository`、`v1.tests.conftest` |
| `v1/tests/test_qr.py` | 3 行：`v1.app.models`、`v1.tests.svg_qr`、`GEN_QR = PROJECT_ROOT.parent / "tools" / "gen_qr.py"` |
| `pytest.ini` | 1 行：`testpaths = v1/tests` |

程式和測試合計 13 行，再加上 `pytest.ini` 1 行，共 14 行。沒有修改任何邏輯或斷言。

### R1 驗收結果

| # | 條件 | 結果 |
|---|---|---|
| 1 | `pytest v1/tests`：199 passed、0 failed、0 skipped、1 warning | PASS（`r1_pytest_v1.txt`） |
| 1 | `pytest`（完整）：199 passed、1 warning | PASS（`r1_pytest_all.txt`） |
| 1 | 去掉 `v1/` 前綴後，測試 ID 與 R0 相同（199 個） | PASS |
| 2 | 測試斷言沒有變動，Diff 只有 import 和路徑 | PASS |
| 3 | `v1/data/products.json` SHA256 與原始檔相同（a18b5f53…） | PASS |
| 4 | HTML Snapshot：42 個 Body 逐 byte 一致 | PASS |
| 5 | CSS Response 的 Body 和 Header（含 ETag／Last-Modified）一致 | PASS |
| 6 | 狀態碼及安全標頭（manifest 逐列比對）一致 | PASS |
| 7 | `tools/gen_qr.py` SHA256 相同 | PASS |
| 8 | T-11 兩項測試（隔離執行、不 import app）通過 | PASS |
| 9 | `reports/phase1c`、`phase1d`、`output/qr`、`output/qr/phase1d` SHA256 相同；`qr_sheet.html` 的 6 個相對路徑都有效 | PASS |
| 10 | `.git/index` SHA256 在 R0 前與 R1 後相同（d44874c5…）；`git diff --cached` 為空 | PASS |
| 11 | 沒有修改其他專案 | PASS |
| — | pip check | PASS |

### 啟動指令變更（R1 後）

- 舊指令 `uvicorn app.main:app` **已不適用**。
- 新指令（尚未實際啟動 Server）：`.venv\Scripts\python.exe -m uvicorn v1.app.main:app --host 127.0.0.1 --port 8000`
- README 仍是舊的指令和目錄說明，依規劃在 R3 更新。
