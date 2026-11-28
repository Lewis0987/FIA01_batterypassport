# V2-A Post-Commit Verification 報告

日期：2026-11-28
HEAD：`5f88987acb77380af792a8d5eef90944d6c19762`
Parent：`c93a3e2`
Branch：`feature/v2-demo`

## 1. Commit 內容

- 訊息：「V2-A Demo_電子產品標籤UI設計及RWD驗收完成」，時間 11:08:12。
- 共 476 個變更：
  - **程式 12 個**：9 個修改（M）、3 個新增（A），與 Commit 前確認的清單完全相同。
  - **驗收證據 464 個**：全部是新增（A），都在 `reports/v2/ui/` 底下（a0_post_commit、development、browser_verification、refinement）。
- 沒有刪除任何檔案，也沒有修改 `reports/v2/ui/` 以外的既有檔案。
- refs：main、develop 和 v1.0-demo（tag 指向的 commit）都仍是 `11bcc2f`。

## 2. 一致性（`verify_checks.txt`）

| # | 項目 | 結果 |
|---|---|---|
| 1 | Parent 為 `c93a3e2` | OK |
| 2 | 程式範圍為 9 個 M + 3 個 A；證據只有新增，且都在 `reports/v2/ui/` | OK |
| 3 | 9 個修改檔：`git diff c93a3e2 HEAD` 與 `refinement/git_diff_vs_HEAD.patch` 逐 byte 相同 | OK |
| 3 | `presentation.py`、`_icons.html`：HEAD blob、工作目錄、驗收時的 SHA 三者一致；`test_ui_v2.py` 的 SHA 與 Commit 前紀錄（fd7c9967…）一致 | OK |
| 3 | 12 個程式檔的工作目錄 bytes 都等於 HEAD blob | OK |
| 4 | 12 個程式檔的換行狀態為 `i/lf w/lf`，屬性為 `text=auto eol=lf` | OK |
| 4 | 11:08 Commit 之後，沒有任何已追蹤的檔案被改寫，表示沒有再發生 checkout 轉換 | OK |
| 4 | 326 個 `.png`／`.bin` 證據的屬性為 `text: unset`（以二進位保存） | OK |
| 4 | 工作目錄中 CRLF 檔案只有 A0 時接受的那 57 個 | **原始紀錄為 FAIL**，說明見第 3 節 |
| 4 | 464 個證據檔的工作目錄 bytes 都等於 HEAD blob | **原始紀錄為 FAIL**，說明見第 3 節 |
| 5 | R3 中非 V2-A 的 99 個檔案一致（V1 的 18 個檔案、JSON、Model、Repository、Config、`gen_qr.py`、requirements、`pytest.ini`、README、QR、歷史證據） | OK |
| 5 | `.gitattributes` 為 0955eacc… | OK |
| 8 | 先前的 404 個既有驗收證據都沒有變動 | OK |

## 3. 兩項原始 FAIL 的說明（`committed_evidence_eol_normalized.txt`）

這兩項 FAIL 是同一件事：**有 70 個證據文字檔建立時就是 CRLF，Commit 時依 `.gitattributes` 被正規化為 LF**。

**涉及的檔案**

| 類型 | 數量 | 為什麼是 CRLF |
|---|---|---|
| curl `-D` 存下的 HTTP 標頭檔（traversal_recheck） | 58 個 | HTTP 協定本身就用 CRLF |
| uvicorn 的 server log | 6 個 | Windows 上 Python 的 stdout 會輸出 CRLF |
| Server 控制紀錄 | 6 個 | 同上 |

這 70 個檔案分布在 browser_verification、refinement 和 traversal_recheck 三個階段。

**逐檔檢查的結果**

- 工作目錄與 HEAD blob 的差異**只有 CRLF 和 LF**，內容沒有其他差異。
- 這些檔案的修改時間都早於 Commit 時間。工作目錄保留的就是原始 bytes，沒有被改寫。
- blob 是 LF，原因是 `reports/v2/** text=auto eol=lf` 這條規則在 Commit 時將它們正規化。這是規則本來的作用，不是非預期的轉換。

**影響**

- 版控中這 70 個檔案是 LF 版本。之後如果重新 checkout 或 clone，取得的是 LF 版本，和原始的 CRLF bytes 不同。
- 原始 CRLF bytes 目前只保存在本機工作目錄中。
- 檢查過所有報告，沒有任何一份記錄這 70 個檔案的 SHA，所以不影響既有的驗收判定。
- 跨換行比對的結果（例如 `traversal_recheck_results.json` 中記錄的狀態碼、標頭判定）不受影響。

**疏漏說明**：在 Commit 前確認時，我寫了「文字檔會以 LF 儲存」，但沒有指出這 70 個檔案原本是 CRLF，Commit 後 blob 會和原檔不同。這是那次確認的疏漏。

**判定**：程式沒有受到影響，也沒有發生非預期的工作目錄轉換。這是已知的證據保存限制。原始 FAIL 紀錄保留不改。

## 4. V1 快照（`v1_snapshot_compare.txt`）

| 比對 | 回應數 | Status | Body 逐 byte | 標頭 |
|---|---|---|---|---|
| V1 vs R0 | 42 | 42/42 | 42/42 | 41/42（只有 CSS 的 ETag／Last-Modified 不同，原因與 A0 相同） |
| V1 vs A0 Post-Commit | 42 | 42/42 | 42/42 | 42/42 |

## 5. Regression（獨立 basetemp，`pytest_*.txt`、`pip_check.txt`）

| 執行 | 結果 | exit code |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | 254 passed，1 warning | 0 |
| Full | 453 passed，1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。
- Warning 只有既有的 StarletteDeprecationWarning 一種。

## 6. Git 與環境狀態（`git_state.txt`、`process_check.txt`）

- `.git/index` 的 SHA 為 8696431a…（Commit 後的新 Index），沒有 `index.lock`。
- `diff --cached` 為空，`git diff` 沒有差異。
- `git status` 只剩本目錄的未追蹤證據。
- 沒有殘留程序：uvicorn／srvctl、測試用瀏覽器、CDP 腳本都是 0 個。
- Port 8000、8001、9222～9224 都沒有在 LISTENING。
- 本次沒有啟動 Server，沒有修改程式、資料、測試或 Git 設定，也沒有執行任何 Git 寫入操作。

## 7. 已知限制（保留）

1. 實際 Server 上的 HTTP 500／503 沒有測試，以 TestClient 的結果為準。
2. 桌面雙欄時卡片會有留白。
3. 正式 Logo 與品牌色尚未確認。
4. favicon 尚未實作。
5. 實體手機與 LAN 驗收尚未完成。
6. V2-B 資料欄位擴充尚未開始，目前 18 個欄位顯示 N/A。
7. 70 個證據文字檔在版控中是 LF 正規化版本，原始 CRLF bytes 只在本機工作目錄中（見第 3 節）。
8. 有 57 個既有的 CRLF 工作目錄檔案，與 A0 時接受的狀態相同。
