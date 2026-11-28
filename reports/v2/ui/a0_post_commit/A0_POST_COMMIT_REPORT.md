# A0 Post-Commit Verification 報告

日期：2026-11-28　HEAD：`c93a3e21a73eb4ea405df23dd34b37ec03d16745`　Parent：`af6fcd7`

## 1. Commit 內容

- 訊息：「Git換行規則修正_統一LF及維護原始驗收基準」，時間 09:58:25。
- 變更：153 個 A，0 個 M／D。
  - `.gitattributes`：blob 41bd73f…，SHA256 0955eacc…，與工作目錄相同。
  - A0、A0-FIX、index_refresh、index_rehash 的證據。
- 程式、測試、JSON 都沒有在這次 Commit 中變更。
- refs：main、develop、v1.0-demo 仍指向 11bcc2f；`feature/v2-demo` 指向 c93a3e2。

## 2～6. 一致性（`verify_checks.txt`、`verify_checks_CORRECTION.txt`）

| 項目 | 結果 |
|---|---|
| `.gitattributes` 規則（check-attr，10 條路徑） | OK |
| 199 個還原檔案的 SHA256 等於基準，工作目錄等於 HEAD blob | OK |
| R3 原有 108 個基準檔（V1/V2、gen_qr、QR、歷史證據） | 108/108 OK |
| 52 個保留檔 | 52/52 OK |
| 既有驗收證據（`reports/`、`output/qr`，對照 index_rehash post 紀錄） | 404/404 OK |
| index_rehash 證據：工作目錄等於 HEAD blob | 23/23 OK |
| 09:58 之後是否有已追蹤檔案被改寫 | 0 個，沒有再次發生 checkout 改寫 |
| 已追蹤檔案的工作目錄與 HEAD blob 比對 | 401 個完全相同；57 個只差 CRLF，即 52 個保留檔與 5 個 A0 CRLF 證據檔（含 `requirements-lock` mixed）；沒有其他差異 |

- 第 6 項第 1 條原本記為 FAIL，原因是我把預期值錯設為 60。
- 實際上 8 個 A0 證據檔中有 3 個本來就是 LF，所以正確預期值是 57，已在 CORRECTION 檔中更正。
- 那 3 個檔案的 bytes 自 A0 以來都沒有變動。

## 7～9、11. Regression 與 pip check（獨立 `--basetemp`）

| 執行 | 結果 | exit code |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | 211 passed，1 warning | 0 |
| Full | 410 passed，1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。
- warning 是既有的 StarletteDeprecationWarning。
- 輸出中以 `ERROR` 開頭的行，是 fail-closed 測試預期產生的 log 紀錄，不是測試結果。

## 10. HTTP 快照（`http_snapshot_compare.txt`，使用 TestClient，沒有啟動 Server）

| 比對 | Status | Body（逐 byte） | 標頭 |
|---|---|---|---|
| V1 vs R0、R1、R2-v1 | 42/42 | 42/42 | 41/42 |
| V1 vs A0-FIX 快照 | 42/42 | 42/42 | 42/42 |
| V2 vs R2-v2 | 42/42 | 42/42 | 41/42 |
| V2 vs A0-FIX 快照 | 42/42 | 42/42 | 42/42 |

- 與 R0、R1、R2 比對時，標頭只有 `/static/css/label.css` 的 `etag`、`last-modified` 不同。
- 原因與 A0-FIX 時相同：還原時重新寫入了 label.css，檔案 mtime 改變。
- Body 與所有安全標頭都一致。

## 12. Git 狀態（`git_state.txt`）

- `git status`：exit 0，只有本目錄的未追蹤證據檔。
- `git diff`：exit 0。`git diff --cached`：exit 0。
- `index.lock` 不存在。`ls-files -s` 共 458 筆，即 305 + 153。
- Git Config 的 3 個設定檔 SHA256 都沒有變。

## 已知限制

1. 42 個 restructure 證據檔與 5 個 A0 證據檔，工作目錄仍是 CRLF，blob 是 LF。
   - 如果之後重新 checkout 或 clone，依 `.gitattributes` 會寫出 LF。
   - 原始 bytes 保存在 A0-FIX 的備份 zip 中。
2. Phase 1C／1D 的 9 個檔案與 `requirements-lock.txt`，依指示保留既有的換行差異，不處理。
3. CSS 的 ETag／Last-Modified 與 R0 不同，原因見第 10 節。
4. SourceTree 在 Commit 後重新 checkout 的推論仍未驗證。這次 Commit 後確認沒有任何檔案被改寫。
