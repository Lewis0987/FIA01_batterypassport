# A0-FIX — Git Line Ending Normalization 驗收報告

日期：2026-11-28　Branch：`feature/v2-demo`　HEAD：`af6fcd786e46a406fef111303e0b9f333886b329`

## 1. 執行前 Git 基準（唯讀）

| 項目 | 結果 |
|---|---|
| HEAD | af6fcd7…（未變） |
| main／develop | 11bcc2f |
| v1.0-demo | annotated tag 物件 54d6878…，指向 commit 11bcc2f |
| `.git/index` SHA256 | d74a50a0…（與 A0 相同） |
| `git diff --cached` | 空 |
| 未追蹤檔案 | 只有 A0 的 8 個證據檔 |
| `.gitattributes` | 不存在 |
| `core.autocrlf` | true（system 與 global）；未修改 |

## 2. LF／CRLF 影響盤點（`a0fix_eol_inventory.tsv`、`inventory.json`）

Tracked 檔案共 305 個。其中 251 個的工作目錄為 CRLF 或 mixed。

| 分類 | 數量 | 判定 | 處置 |
|---|---|---|---|
| 02:25:09 被改寫，有 R3 SHA256 基準 | 35 | Blob = R3 SHA，差異只有 CRLF | 已還原 |
| 02:25:09 被改寫，快照 `.bin`（基準為 HEAD manifest.tsv 第 6 欄） | 164 | Blob = manifest SHA，差異只有 CRLF | 已還原 |
| 02:25:09 被改寫，restructure 證據文字檔（txt／md／manifest.tsv） | 42 | 沒有獨立的原始 SHA256 紀錄 | **未還原**（見第 7 節） |
| 歷史檔（Phase 1C／1D 9 個、`requirements-lock.txt`） | 10 | 改寫時間早於本次 Commit，Working tree = R3 SHA | 不處理（依第 6 節） |

- 250 個 Commit 變更項目 ≠ 受影響的檔案數。
  - 本次 Commit 造成的改寫是 241 個（35 + 164 + 42）。
  - 另有 10 個是既有的歷史差異。
  - 4 個空的 `static_redirect.bin`、4 個空的 `__init__.py` 不受影響。
- 受影響的檔案全部檢查過：沒有 BOM、Blob 中沒有 CR 或 NUL、沒有其他內容差異。沒有任何項目觸發 STOP 條件。
- 二進位檔：33 個 PNG 為 `-text`，不受影響；`.bin` 為 HTML／CSS bytes，已用 manifest 驗證。

## 3. 備份（`backup/`）

- `a0fix_worktree_before.zip` 包含 259 個檔案：251 個 CRLF／mixed 檔案，加上 8 個 A0 證據檔。內容為原始 bytes，已讀回逐檔驗證。
- 逐檔 SHA256：`a0fix_worktree_before_sha256.txt`。
- Zip 本身的 SHA256：`a0fix_backup_zip_sha256.txt`。

## 4. 還原（`a0fix_restore_log.tsv`）

- 共 199 個檔案。
- 寫入前再次確認三件事：
  - 目前的 bytes 等於盤點值，也等於備份值。
  - HEAD Blob 等於基準。
  - CRLF 轉回 LF 後等於 Blob。
- 使用 `git cat-file blob`（subprocess 取得 bytes）以二進位方式寫入，沒有經過 PowerShell 文字輸出。
- 寫入後逐檔重新計算 SHA256，199/199 等於基準。
- 沒有使用 git restore、checkout、reset、clean 或 renormalize。
- 程式邏輯、Template、CSS、JSON、測試斷言的內容都沒有改變，只改變換行字元。

## 5. `.gitattributes`

- 新增於根目錄，以 LF bytes 寫入。
- 規則為使用者提案的內容，另加 `*.zip -text !eol`（保護本次的備份 zip）。
- `git check-attr` 驗證結果：
  - `v1/**`、`v2/**`、`tools/**`、`reports/v2/**` 的文字檔：text=auto、eol=lf。
  - `README.md`、`pytest.ini`、`.gitattributes`：text、eol=lf。
  - `.bin`、`.png`、`.zip`：text unset，eol unspecified。
  - `reports/phase1c`、`reports/phase1d`、`requirements*.txt`、`.gitignore`：unspecified，維持原狀。
- 實際檔案類型：py、html、css、json、md、txt、ini、tsv、log、bin、png、gitignore。規則已涵蓋所有類型。

## 6. Regression（獨立 `--basetemp`，輸出已移除 CR，以符合 LF 規則）

| 執行 | 結果 | rc |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | 211 passed，1 warning | 0 |
| Full | 410 passed，1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。
- Warning 為既有的 StarletteDeprecationWarning（httpx）。
- `test_official_demo_files_untouched_by_isolation_tests` 通過，其 SHA256 條件沒有修改。

## 7. 原始基準一致性

- `v1/data/products.json`、`v2/data/products.json` 的 SHA256 都是 a18b5f53…。
- `r3_sha256.txt` 108/108 OK，涵蓋：
  - V1／V2 全部程式、Template、CSS、JSON、測試
  - `tools/gen_qr.py`（590953e4…）
  - 原始 V1 QR 及 Phase 1D QR（PNG／SVG）
  - Phase 1C／1D 歷史證據及 `requirements-lock.txt`
- A0 證據 8 個、歷史檔 10 個、未還原的 42 個檔案，與修正前備份比對 60/60 一致。
- 4 組快照的 168 個 body 全部等於 manifest SHA256。
- HTTP 快照（`a0fix_http_snapshot_compare.txt`，以 TestClient 擷取，沒有啟動 Server）：

| 比對 | 回應數 | Status | Body | 標頭 |
|---|---|---|---|---|
| V1 vs R0 | 42 | 42/42 | 42/42 逐 byte | 41/42 |
| V1 vs R1 | 42 | 42/42 | 42/42 | 41/42 |
| V1 vs R2-v1 | 42 | 42/42 | 42/42 | 41/42 |
| V2 vs R2-v2 | 42 | 42/42 | 42/42 | 41/42 |

**標頭差異（不宣稱標頭完全一致）**

- 唯一的差異是 `/static/css/label.css` 的 `etag` 和 `last-modified`。
  - Last-Modified 從 `Fri, 27 Nov 2026 09:35:10 GMT` 變成 `Fri, 27 Nov 2026 23:45:53 GMT`。
- 原因：還原時重新寫入 label.css，檔案 mtime 改變；Starlette 的 ETag 由 mtime 和檔案大小計算。
- CSS Body（2501 bytes）、content-length、content-type 和所有安全標頭（cache-control、x-content-type-options、referrer-policy、x-robots-tag）都一致。

## 8. Git 狀態（`a0fix_git_after_restore.txt`、`a0fix_git_final.txt`）

- HEAD、main、develop、v1.0-demo 都沒有變更。
- `.git/index` SHA256 仍為 d74a50a0…，因為全程使用 `--no-optional-locks`。
- `git diff --cached`：空。`git diff --exit-code`：0（沒有內容差異）。
- `git status` 會把 199 個已還原的檔案列為 ` M`。
  - 原因：Index 的 stat 快取記錄的是 CRLF 時的檔案大小，git 因大小不同而直接標示為已修改，沒有比對內容。
  - 驗證：`git hash-object --no-filters` 逐檔計算結果與 Index blob 199/199 相同（`a0fix_status_M_blob_check.tsv`）。
  - SourceTree 或其他 git 指令重新整理 Index 後，這些標示就會消失。重新整理只會更新 stat 快取，不會改變內容。
- 新增的未追蹤檔案：`.gitattributes`、`reports/v2/ui/a0_fix/**`，以及原有的 A0 證據 8 個。

## 9. 已知限制

1. **42 個 restructure 證據文字檔仍是 CRLF**
   - 它們的原始 bytes 沒有獨立的 SHA 紀錄。
   - `snapshot.py` 的 manifest.tsv 是用 `write_text` 寫出，在 Windows 上會輸出 CRLF；pytest 重導向的輸出也可能是 CRLF。所以目前的 CRLF 可能就是原始狀態，不符合「確認原始基準後才還原」的條件，因此不動。
   - Blob 本來就是 LF。之後如果 checkout 或 clone，依 `.gitattributes` 會寫出 LF。
   - 原始 bytes 保存在備份 zip 中。
2. **8 個 A0 證據檔是 CRLF**
   - 這些是編輯工具寫出的檔案，屬於 `reports/v2/**` 規則的範圍。
   - Commit 時 Blob 會是 LF；如果之後重新 checkout，工作目錄會變成 LF。
   - 原始 bytes 和 SHA 已保存在備份中。A0-FIX 的新證據一律以 LF 寫入。
3. **Phase 1C／1D 的 9 個檔案及 `requirements-lock.txt`**：Blob 與工作目錄的換行不同，依指示保留這項既有觀察，不處理。
4. **SourceTree 在 Commit 後重新 checkout** 仍是推論，沒有驗證。
5. **CSS 的 ETag／Last-Modified 改變**，見第 7 節。
6. **`.gitattributes` 尚未 Commit**，目前只在工作目錄生效。Commit 後需要再次確認（見第 14 節的 Commit 後確認項目）。
