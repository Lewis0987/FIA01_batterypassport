# V2-B 驗收工具補存清單

- 來源：session 暫存區（scratchpad）中實際執行的檔案。
- 補存方式：`cp -n -p` 原樣複製，不覆蓋既有檔案；`cmp` 確認 11/11 和來源逐 byte 相同。
- 未修改或重構任何工具。
- 保存位置：
  - Browser 驗收工具：`reports/v2/data/browser_verification/tools/`（10 個）
  - 開發階段工具：`reports/v2/data/development/tools/make_mock.py`（1 個）
- 逐檔 SHA256：`SHA256SUMS_tools.txt`。

## 確認是實際執行版本

- **修改時間：** 每個工具最後修改的時間，都早於它產出的證據。例如：
  - `make_mock.py` 11:47:14，產出的 `v2/data/products.json` 11:47:18；
  - `v2b_http.py` 13:32:43，`http_checks.txt` 13:33:03。
- **離線重跑：** 用補存後的副本在暫存區重跑三個工具，不啟動 Server、不寫入 repo，輸出都和原始證據逐 byte 相同：
  - `make_mock.py` 輸出的 JSON SHA256 為 c3dcf2a4…，等於 V2 Mock JSON 的固定基準。
  - `v2b_rwd_analyze.py` 以原始的 `cdp_results_{chrome,edge}.json` 重新產生 `rwd_results.txt`，和 `browser_verification/rwd_results.txt` 相同。
  - `v2b_tr_final.py` 以原始的 `traversal_recheck_results.json` 和 server log 重新產生 `traversal_recheck_final.txt`，和原始檔相同。
- **其餘 7 個工具：** 需要實際的 loopback Server 或瀏覽器，本次沒有授權啟動，所以沒有重跑。只確認了修改時間和逐 byte 一致。

## 工具用途與執行方式

所有工具都在 repo 根目錄執行，Python 使用 `.venv\Scripts\python.exe`（3.14）。

| 工具 | 用途 | 執行方式 |
|---|---|---|
| v2b_bv_check.py | Browser 驗收前後的一致性檢查，比對程式、V1、受保護檔案、QR 輸出、既有證據的 SHA256 和 Git 狀態 | `v2b_bv_check.py pre\|post <證據目錄>` |
| v2b_cdp.mjs | 以 CDP 操作 headless Chrome／Edge，涵蓋 9 種寬度、截圖、語言切換互動、Console 和 HTTP 狀態 | `node v2b_cdp.mjs <瀏覽器 exe> <debug port> <label> <輸出目錄> <profile 目錄> <chrome\|edge\|shots> [shots.json]` |
| v2b_http.py | 對 V1（8000）和 V2（8001）loopback Server 做 HTTP 檢查；原始 Header 存成 .bin | `v2b_http.py <證據目錄>` |
| v2b_http_supp.py | 針對 http_checks.txt 中 3 筆原始 FAIL 的補充檢查（原始列不變） | `v2b_http_supp.py <輸出目錄>` |
| v2b_qr_update.py | QR 解碼、資料更新、503 和恢復的驗證，只改寫 fixture 副本 | `v2b_qr_update.py <證據目錄> <fixture 路徑> <工作目錄>`（V2 需以 `FIA01_V2_DATA_FILE=<fixture>` 啟動） |
| v2b_rwd_analyze.py | 分析 cdp_results，產生 rwd_results.txt | `v2b_rwd_analyze.py <證據目錄>` |
| v2b_tr_recheck.py | 用 curl.exe `--path-as-is` 重新檢查路徑穿越 | `v2b_tr_recheck.py <輸出目錄>` |
| v2b_tr_final.py | 路徑穿越的最終判定（%XX 不分大小寫，並比對 server log） | `v2b_tr_final.py <目錄> <V1 log> <V2 log>` |
| v2b_compare.py | V2-A 和 V2-B 截圖的並排比較與像素比對 | `v2b_compare.py <證據目錄>` |
| v2b_cleanup_check.py | 收尾檢查：保存 server log 為 .bin、確認殘留程序和 Port | `v2b_cleanup_check.py <暫存目錄> <證據目錄>` |
| make_mock.py | 由 V1 基準資料產生 V2-B Mock JSON | `make_mock.py <輸出 JSON 路徑>` |

## 環境依賴

- **Python 套件**（已在 requirements-lock，不需另外安裝）：httpx（v2b_http、v2b_http_supp、v2b_qr_update）、zxing-cpp（v2b_qr_update）、Pillow（v2b_compare）。
- **共用模組：** `v2b_http.py`、`v2b_qr_update.py`、`v2b_rwd_analyze.py` 會 `import v2b_expect`。這個檔案已保存在 `reports/v2/data/refinement/tools/v2b_expect.py`，和暫存區版本相同。重現時要把它放在同一個目錄。
- **測試輔助：** `v2b_qr_update.py` 會 import `v2.tests.svg_qr`（repo 內既有、唯讀）。
- **Node 24：** v2b_cdp.mjs 使用內建的 WebSocket 和 fetch，不需要套件。
- **外部程式：**
  - Chrome（`C:\Program Files\Google\Chrome\Application\chrome.exe`，寫死在 v2b_qr_update.py）
  - Edge（由參數傳入）
  - Windows 內建的 `curl.exe`（v2b_http、v2b_tr_recheck）
  - PowerShell（v2b_cleanup_check）

## 寫死的路徑與敏感資訊掃描

- **repo 路徑：** 8 個工具寫死 `ROOT = D:\lewis_ProJ\FIA01`，分別是 Browser 階段的 v2b_bv_check、v2b_compare、v2b_http、v2b_http_supp、v2b_qr_update、v2b_rwd_analyze、v2b_tr_recheck 和開發階段的 make_mock。在其他位置重現時，要改這一行或在相同路徑執行。
- **洩漏檢查清單中的路徑：** 字串 `D:\`、`lewis_ProJ` 出現在 LEAK 清單中，用途是檢查頁面有沒有洩漏這些字，不是設定。
- **網址：** 只有 loopback 網址 `http://127.0.0.1:8000`、`8001` 和 CDP 的 debug port。
- **沒有找到：** 使用者家目錄路徑（`C:\Users\...`）、暫存區路徑、email、密碼、token、私有 IP。
- **換行：** 11 個工具都是 LF，沒有 CR。
