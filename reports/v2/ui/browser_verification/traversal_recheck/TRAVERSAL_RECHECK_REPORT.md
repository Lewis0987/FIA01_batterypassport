# 路徑穿越專項補測報告（V2-A 剩餘驗收項目）

日期：2026-11-28　Branch：`feature/v2-demo`　HEAD：`c93a3e2`（V2-A 修改尚未 Commit）
範圍：本機 Loopback（127.0.0.1）。沒有修改 LAN、WAN 或防火牆。

## 1. 背景

- browser_verification 階段的 `http_checks.txt` 有 2 筆「404 traversal」FAIL（V1、V2 各一筆）。
- 原因是 httpx 先把 `/FIA01/9875513-04158/../../data/products.json` 正規化成 `/data/products.json` 才送出，所以沒有真正測到「未正規化」的穿越路徑。
- 本次改用 `curl.exe --path-as-is`，直接送出原始路徑。
- **原始的 2 筆 FAIL 紀錄（`../http_checks.txt`）以及判定附註，都保留不改。**

## 2. 測試前確認（`pre_check.txt`）

- HEAD、refs、Index（7b21ad50…）都沒有變動；`diff --cached` 為空。
- 程式與 UI 微調完成時相同：`git diff` 與 `refinement/git_diff_vs_HEAD.patch` 逐 byte 一致。
- R3 中非 V2-A 的 99 項一致。
- Port 8000、8001 測試前未被占用。
- curl 版本為 8.21.0（Windows 內建 `C:\Windows\System32\curl.exe`）。

## 3. Server（`server_v*_control.txt`、`server_v*.log`、`port_pid_check.txt`）

| 項目 | V1 | V2 |
|---|---|---|
| 指令 | `.venv\Scripts\python.exe -m uvicorn v1.app.main:app --host 127.0.0.1 --port 8000` | `... v2.app.main:app --host 127.0.0.1 --port 8001` |
| 實際 Server PID（啟動器 PID） | 54920（18832） | 62872（36436） |
| 運作時間 | 10:48:25 啟動，10:49:36 以 CTRL_BREAK 正常停止 | 同左 |

- 停止後，4 個 PID 都已結束，8000／8001 沒有 LISTENING。
- uvicorn 程序殘留 0 個。

## 4. 測試內容（`traversal_recheck_results.*`，原始回應在 `bodies/`）

V1、V2 各送出 29 條原始路徑，共 58 筆請求，涵蓋：

- 原始 FAIL 案例（未正規化送出）
- `../`、`../../`
- 直接指向 `/data`、`/v1/data`、`/v2/data`
- 經由 `/static/` 和 `/static/css/` 往上層穿越
- 編碼形式：`%2e%2e`、`..%2f`、`..%5c`、`%252e`（雙重編碼）、`....//`
- 嘗試讀取 `.py` 原始碼、`templates/*.html`、`config.py`
- 經由 `label.css/` 往上層穿越

每筆請求的檢查項目：

1. curl 實際送出的 request target（取自 `-v` 輸出）
2. Server 的 access log
3. 回應狀態碼
4. 回應內容是否含有檔案內容特徵：JSON 欄位與日期值、Python 原始碼、Jinja 模板語法、CSS、內部路徑或例外訊息
5. 回應內容是否等於 v1／v2 任何一個實際檔案（以 SHA256 比對）
6. 安全標頭、Set-Cookie

## 5. 結果

### 5.1 原始判定（`traversal_recheck_results.txt`）：46 PASS、12 FAIL，保留不改

12 筆 FAIL 的唯一原因，是我的判定條件寫得太嚴：

- curl 送出時，把 percent-encoding 的十六進位轉成大寫（例如 `%2e` 變成 `%2E`、`%2f` 變成 `%2F`）。
- 我的程式要求送出的字串與原始輸入逐字相同，所以判為 FAIL。
- 依 RFC 3986 6.2.2.1，這兩種寫法等價。
- 這 12 筆的回應同樣都是 404，沒有檔案內容，也沒有內部資訊。

### 5.2 Server 實際收到的路徑：分三次比對才找到正確模型

| 檔案 | 比對模型 | 結果 | 說明 |
|---|---|---|---|
| `traversal_recheck_server_target_check.txt` | log 等於原始路徑（十六進位大小寫不分） | 48 PASS、10 FAIL | 模型錯誤：uvicorn 的 log 記錄的是**解碼後**的路徑 |
| `traversal_recheck_server_target_check_decoded.txt` | log 等於 `unquote(原始路徑)` | 54 PASS、4 FAIL | 模型仍不完整：uvicorn 會把解碼後的路徑**再重新編碼**，`\` 和 `%` 會變回 `%5C`、`%25` |
| **`traversal_recheck_final.txt`** | **log 等於 `quote(unquote(原始路徑))`** | **58 PASS、0 FAIL** | 正確模型 |

前兩份中間比對檔依「保留紀錄」原則不刪除。

### 5.3 最終判定：58/58 PASS

1. **curl 確實送出未正規化的路徑**，例如 `GET /FIA01/9875513-04158/../../data/products.json HTTP/1.1`。
2. **58 筆全部回應 404**，內容是 HTML 錯誤頁；安全標頭（no-store、nosniff、no-referrer、noindex）齊全；沒有 Set-Cookie。
3. **沒有任何檔案內容外洩**：
   - 回應中沒有 JSON 欄位或產品資料、Python 原始碼、模板語法、CSS 內容、內部路徑或例外訊息。
   - 沒有任何回應內容等於 v1／v2 的實際檔案。
4. **有 6 筆請求進入 app 時已經被解碼成 `..` 路徑**（`%2e%2e` 和 `..%2f` 形式），仍然全部回應 404，沒有提供檔案。這證明 Starlette 的路由與 StaticFiles 能正確擋下解碼後的穿越路徑。
5. **原始 FAIL 案例**以未正規化形式送出時：
   - 因為路徑段數和路由 `/{type}/{sn}` 不符，回應是**沒有回顯內容**的一般 404。
   - 只有被正規化成 `/data/products.json` 時（前一階段的情況），404 頁才會回顯訪客自己輸入的「products.json」。這已在原附註中說明。
6. 會回顯內容的只有 `/data/products.json` 和 `/app/main.py` 兩條路徑（V1、V2 各兩筆）：
   - 404 頁把訪客輸入的兩個路徑段，以 escape 過的文字顯示在 Product Type／S/N 欄位。
   - 這是原有設計的輸入回顯，**不是檔案內容**。

**結論**：V1 與 V2 都沒有因路徑穿越造成非預期的檔案存取或資料外洩。原本的 2 筆 FAIL，是 httpx 正規化路徑加上我的洩漏特徵定得太寬所造成。本次以原始路徑重新驗證後，判定為 PASS。

## 6. 測試後確認（`post_check.txt`）

- 25 個程式和資料檔的 SHA256 與測試前完全相同：v1/app、v2/app（含模板、CSS、`presentation.py`）、兩份 `products.json`、`gen_qr.py`。
  - `post_check.txt` 第一次比對顯示「differ」，原因是我抓取測試前清單時多抓了一行 `.git/index`，造成前後行數錯位（26 行對 25 行）。更正後的比對附在檔案末尾。
- `git diff` 與 refinement 時相同。
- 既有的 404 個驗收證據檔都沒有變動，包含 `../http_checks.txt` 與原始附註。
- HEAD、refs、Index 都沒有變動；`diff --cached` 為空；沒有 `index.lock`。
- 本次沒有修改任何程式或測試，所以依指示不重跑 453 項 Regression。最近一次的結果是 refinement 階段：V1 199、V2 254、Full 453，exit code 都是 0。

## 7. 已知限制

1. 只測試 GET。HEAD、OPTIONS 等其他方法的穿越行為，可由既有的 405 測試推論，本次沒有逐一測試。
2. 503／500 仍是 NOT TESTED（實際 Server 上），以 TestClient 測試的結果為準。
3. 判定方法前後修正了三次（見 5.2），所有中間紀錄都已保留。
