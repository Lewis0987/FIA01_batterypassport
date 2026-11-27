# FIA01 — 目錄重構 R3（README 更新）驗收紀錄及 Commit 前檢查

日期：2026-11-28　分支：`feature/v2-demo`　HEAD：`11bcc2f`

## README 更新

- 改寫根目錄 `README.md`，內容為繁體中文，編碼 UTF-8（無 BOM），沒有亂碼，換行為 LF。
- 新增：版本狀態表、V1／V2／tools 目錄樹、V1（8000）與 V2（8001）啟動指令、版本環境變數表、V2 QR 產生方式、Localhost 與 LAN QR 的差異、三種 Regression 執行方式、pytest 暫存目錄問題與 `--basetemp` 替代做法、驗收證據位置、新增的已知限制。
- 移除：已失效的 `uvicorn app.main:app`，改為說明此指令已不適用。
- 保留：安裝方式、requirements 說明、網址與回應、BASE_URL 規則、資料檔規則、原有已知限制、F-01～F-20。
- 檢查 README 中提到的路徑，17 個全部存在。`v1.app.main:app`、`v2.app.main:app` 都可以 import。
- **修正紀錄**：
  - 初稿的 `--basetemp="$env:TEMP\fia01-pytest\run-all"` 範例沒有考慮父目錄不存在的情況。
  - 在 scratchpad 實測後發現，父目錄不存在時測試會出現 FileNotFoundError（45 errors，rc=1）。
  - 已補上先建立父目錄的 `New-Item -ItemType Directory -Force` 指令及說明。
  - 依 README 流程以 PowerShell 實測：410 passed，rc=0。

## R3 驗收

| # | 項目 | 結果 |
|---|---|---|
| 1 | README 為繁體中文、UTF-8 | PASS |
| 2 | 目錄與指令與實際架構一致 | PASS |
| 3 | 除 README 外，所有檔案 SHA256 與 R2 結束時一致（`r3_sha256_diff_vs_r2.txt` 只有 README 一行差異） | PASS |
| 4 | V1、V2 `products.json` 未變更 | PASS |
| 5 | `tools/gen_qr.py` 未變更 | PASS |
| 6 | `pytest.ini` 未變更（與 R2 相同） | PASS |
| 7 | requirements 未變更 | PASS |
| 8 | 原有驗收證據未變更 | PASS |
| 9 | `.git/index` 仍為 d44874c5…，`git diff --cached` 為空 | PASS |
| 10 | `main`、`develop`、`v1.0-demo` 都指向 `11bcc2f` | PASS |
| — | Regression（獨立 `--basetemp`）：410 passed、0 failed、0 skipped、1 warning（F-19），rc=0；測試 ID 與 R2 相同 | PASS（`r3_pytest_all.txt`） |
| — | pip check：No broken requirements found | PASS |

## Commit 前唯讀檢查（`r3_git_status_porcelain.txt`）

- Branch：`feature/v2-demo`，HEAD：`11bcc2f`，Tag：`v1.0-demo`（HEAD 上）。
- Staged：**無**。
- Unstaged：
  - 17 個刪除（舊的 `app/`、`data/`、`tests/`）。
  - 2 個修改（`README.md`、`pytest.ini`）。
- Untracked：247 個檔案。
  - `v1/`：18 個。
  - `v2/`：19 個。
  - `reports/v2/restructure/`：210 個，其中 4 組 snapshot 各 42 個 `.bin` 加 1 個 `manifest.tsv`，合計約 1.3 MB。
- `.gitignore` 生效中：`.venv/`、`output/`、所有 `__pycache__/` 都被排除。
- 預計提交的檔案中，**不包含** `__pycache__`、`.pyc`、`.pytest_cache`、pytest 暫存目錄或 snapshot 暫存檔。
- 敏感資訊掃描：
  - 沒有帳號、密碼或金鑰。
  - 比對到的「secret」「token」都是測試程式中刻意用來檢查洩漏的字串，以及 SVG 解析器的變數名稱。
  - pytest 輸出及 `r1_snapshot_console.txt` 中含有本機路徑，例如 `C:\Users\<使用者>\AppData\Local\Temp\...`，以及測試中刻意觸發的 Traceback。這和已納入版控的 `reports/phase1c` 屬於同一類資料。是否納入版控，由使用者決定。
