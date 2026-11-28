# V2-A Browser／RWD Verification 報告

日期：2026-11-28　Branch：`feature/v2-demo`　HEAD：`c93a3e2`（V2-A 修改尚未 Commit）
範圍：本機 Loopback（127.0.0.1）。沒有修改 LAN、WAN 或防火牆。

## 1. 測試前確認（`pre_check.txt`）

- HEAD、refs 和 Index（7b21ad50…）都和 A0 Post-Commit 時相同；`diff --cached` 為空；沒有 `index.lock`。
- V2-A 程式和開發完成時的證據逐 byte 相同：
  - `git diff` 等於 `development/git_diff.patch`
  - 3 個新檔等於 `development/new_files_content.txt`
- R3 清單中，只有 9 個 V2-A 授權修改的檔案不同。V1 的 18 個檔案、`gen_qr.py`、`products.json` 都一致。
- Port 8000、8001，以及瀏覽器除錯用的 9222、9223 在測試前都沒有被占用。

## 2. Server 啟動與停止（`server_v*_control.txt`、`server_v*.log`、`port_pid_check.txt`）

| 項目 | V1 | V2 |
|---|---|---|
| 指令（cwd=FIA01） | `.venv\Scripts\python.exe -m uvicorn v1.app.main:app --host 127.0.0.1 --port 8000` | `... v2.app.main:app --host 127.0.0.1 --port 8001` |
| 啟動器 PID / 實際 Server PID | 55848 / 48400 | 57832 / 62360 |
| LISTENING | 127.0.0.1:8000（PID 48400） | 127.0.0.1:8001（PID 62360） |
| 啟動 | 10:16:08，Application startup complete | 同左 |
| 停止 | 10:19:48 以 CTRL_BREAK 停止，Application shutdown complete | 同左 |
| 請求 log | 55 筆 | 117 筆 |

- 兩個 Server 都沒有使用 `--reload`，也沒有綁定 0.0.0.0。兩者同時運作，交替查詢都正常。
- 停止後，4 個 PID 都已結束，8000／8001 沒有 LISTENING，只剩用戶端的 TIME_WAIT。
- 測試用的 headless 瀏覽器程序已全部結束，殘留 0 個。
- 沒有停止其他任何程序。
- 實際 Server PID 和啟動器 PID 不同，是因為 `.venv\Scripts\python.exe` 是一個啟動器，會再產生實際的 python 程序。
- uvicorn 在 Windows 收到 CTRL_BREAK 時，回傳 rc=3 是正常的結束方式。

## 3. 測試方法

- 瀏覽器版本：
  - Chrome 156.0.8078.81：完整測試
  - Edge 158.0.4370.45：子集合測試
- 兩者都以 headless 模式執行，透過 Chrome DevTools Protocol 操作（`bv_cdp.mjs`，使用 Node 24 內建的 WebSocket，沒有安裝任何套件）。
- **viewport 設定方式**：
  - 以 `Emulation.setDeviceMetricsOverride` 設定精確寬度，deviceScaleFactor=1。
  - 寬度小於 600px 時，啟用 mobile 和 touch 模擬。
  - 每一頁都在頁面內實際量測 `innerWidth` 和 `matchMedia`，**全部等於指定寬度**。
  - 沒有使用瀏覽器外框尺寸，也沒有使用 iframe 方法。
  - 先前 Chrome 最小 504px 的限制不適用於這個方法：360px 實測 innerWidth=360。
- **截圖**：全頁截圖使用 `captureBeyondViewport`，8 張卡片都完整收錄。
  - 600px 以上時，桌面模式有 15px 的垂直捲軸，所以截圖寬度是 viewport 減 15px（例如 600→585、1280→1265）。截圖只擷取內容區域，不包含捲軸。
  - V1 頁面比 viewport 短，沒有捲軸，所以截圖等於 viewport 寬度。
- **自動判讀項目**（每一頁都檢查）：
  - 水平捲軸（scrollWidth 大於 clientWidth）
  - 卡片矩形是否重疊
  - 元素是否溢出或被截斷
  - SVG 圖示是否為正方形
  - 品牌區與語言選單的矩形是否相交
  - 卡片數量、順序和欄數
  - 22 個欄位及其狀態
  - 所有網路請求是否都來自同一個 origin
  - Console、Log 錯誤
  - Cookie
  - 是否有 `<img>`、`<script>`
- 完整原始量測資料在 `cdp_results_chrome.json` 和 `cdp_results_edge.json`。

## 4. 欄位數量確認（`field_count_check.txt`）

- 實作和 DOM 都是 **22 個欄位**：4 個實際資料、18 個 N/A，和原規劃一致，沒有額外欄位。
- V2-A 開發報告中寫的「23 個欄位／19 個 N/A」是**報告統計錯誤**，已在本目錄更正。

## 5. RWD 結果（Chrome，V2 en 和 zh-TW 各 9 種寬度，共 18 頁）

| 寬度 | innerWidth | 媒體查詢 600 / 960 | 欄數 | 卡片寬 | 水平捲軸 | 重疊 | 截斷 | 圖示 | Header 遮擋 | 結果 |
|---|---|---|---|---|---|---|---|---|---|---|
| 360 | 360 | F / F | 1 | 328 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 390 | 390 | F / F | 1 | 358 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 599 | 599 | F / F | 1 | 567 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 600 | 600 | T / F | 1（置中） | 553 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 768 | 768 | T / F | 1（置中，最寬 640） | 608 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 959 | 959 | T / F | 1（置中） | 608 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 960 | 960 | T / T | 2 | 449 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 1280 | 1280 | T / T | 2（最寬 1040） | 496 | 無 | 無 | 無 | 正方形 | 無 | PASS |
| 1920 | 1920 | T / T | 2 | 496 | 無 | 無 | 無 | 正方形 | 無 | PASS |

- 每種寬度的 en 和 zh-TW 結果相同。8 張卡片的順序正確，22 個欄位中有 18 個 N/A。
- 截圖檔名：`screenshots/chrome/rwd_v2_{en,zhTW}_{寬度}.png`。
- V1 測試了 360、390、768、1280、1920，以及 390 的 zh-TW：沒有水平捲軸，也沒有截斷，維持原本的單欄卡片版型。
- 人工檢視截圖（390 en、1280 zh-TW、語言選單、404 zh-TW、V1 390）的結果：
  - Header、ETICA 文字、Demo 提示列、Footer 都正常。
  - 圖示、分隔線、間距、字型都正常。
  - 長序號 9875513-04158 完整顯示，沒有被截斷。
  - 沒有任何認證標誌，也沒有文件連結。

## 6. 產品查詢（實際瀏覽器）

- 5 筆產品（04158～04162）在 V2 都顯示正確的 Type、S/N、Label Date、Voltage，8 張卡片、18 個 N/A 也都正確。
  - 截圖檔名：`v2_product_*_390.png`。
- 這 5 筆在 V1 也都正確顯示。
- Edge 子集合（V2 en 390、zh-TW 390、en 1280、V1 390、404 頁、語言選單）的結果和 Chrome 相同。

## 7. 語言選單（`cdp_results_*.json` 的 interactions）

| 測試 | Chrome | Edge |
|---|---|---|
| 預設英文（不帶 query），`<html lang="en">` | PASS | PASS |
| 選項為 English（`?lang=en`）、繁體中文（`?lang=zh-TW`），目前語言有 `aria-current` | PASS | PASS |
| 滑鼠點擊 summary 可展開、再點一次可收合；選單完整位於 viewport 內（390、1280） | PASS | PASS（390） |
| 滑鼠選擇「繁體中文」後，網址變成 `/FIA01/9875513-04158?lang=zh-TW`，lang=zh-TW，S/N 保留 | PASS | PASS |
| 鍵盤操作：用 Tab 移到 summary，Enter 展開，再 Tab 到 English，Enter 後切換回 `?lang=en`；Space 可展開與收合 | PASS | PASS |
| 無效語言 `?lang=fr` 會回到英文 | PASS | — |
| 停用 JavaScript（`Emulation.setScriptExecutionDisabled`）後，選單仍可展開 | PASS | PASS |
| 頁面沒有 `<script>`，也沒有 Cookie（document.cookie 與 Network.getCookies 都是 0） | PASS | PASS |

點擊選單外部不會自動收合，這是你已接受的既有限制。

## 8. HTTP 實測（`http_checks.txt`，使用 httpx 對實際 Server 發送請求）

| 項目 | V1 | V2 |
|---|---|---|
| 5 筆產品 × 3 種語言參數都回應 200，資料正確，安全標頭（no-store、nosniff、no-referrer、noindex）齊全，沒有 Set-Cookie | PASS | PASS（另外確認 8 張卡片、UL 為 N/A、18 個 N/A） |
| `?lang=fr` 回到英文 | PASS | PASS |
| CSS 回應 200，安全標頭齊全 | PASS | PASS |
| 404：無效 S/N、錯誤的 Type、/docs、/openapi.json，沒有洩漏 | PASS | PASS（V2 為新版 error-card） |
| 404：路徑穿越（traversal） | 原始紀錄為 FAIL，判定為 PASS（見 `http_checks_traversal_note.txt`） | 同左 |
| 405：POST、PUT、DELETE | PASS | PASS（V2 為 `data-status="405"` 卡片） |
| 404 的 zh-TW 文字 | PASS | PASS |
| 503、500 | **NOT TESTED**（實際 Server 上無法在不修改 JSON 或程式的情況下觸發；已由 TestClient 測試驗證） | **NOT TESTED** |

**traversal 判定說明**：httpx 會先把路徑正規化成 `/data/products.json`。404 頁依原有設計回顯訪客輸入的 S/N「products.json」（已 escape），頁面中沒有任何產品 JSON 資料，V1 和 V2 的行為相同。是我自訂的洩漏特徵太寬，才判為 FAIL。原始 FAIL 紀錄保留不改。

## 9. Console 與網路請求

**外部請求**：所有頁面都是 0 個。每一頁只有 2 個請求（HTML 和 `/static/css/label.css`）；第一次載入時還多 1 個瀏覽器自動發出的 `/favicon.ico`。

**Console 中出現的訊息，都在預期範圍內：**

- 每個 Server 第一次載入時，瀏覽器自動請求 `/favicon.ico` 而得到 404。專案本來就沒有 favicon，這不是頁面程式的錯誤。
- 刻意開啟的 404 測試頁，會記錄文件本身的「404 Not Found」。

**沒有出現的錯誤**：沒有 JavaScript 例外、`console.error`、CSS 或資源載入錯誤。

## 10. 截圖交付對照（`screenshots/`）

| 要求 | 檔案 |
|---|---|
| V1 手機版 | `chrome/rwd_v1_en_360.png`、`rwd_v1_en_390.png`、`v1_mobile_390_zhTW.png`、`edge/v1_en_390.png` |
| V1 桌面版 | `chrome/rwd_v1_en_1280.png`、`rwd_v1_en_1920.png` |
| V2 手機版英文（全頁） | `chrome/rwd_v2_en_360.png`、`rwd_v2_en_390.png`、`edge/v2_en_390.png` |
| V2 手機版繁體中文（全頁） | `chrome/rwd_v2_zhTW_360.png`、`rwd_v2_zhTW_390.png`、`edge/v2_zhTW_390.png` |
| V2 平板版 | `chrome/rwd_v2_{en,zhTW}_{600,768,959}.png` |
| V2 桌面版英文（全頁） | `chrome/rwd_v2_en_{960,1280,1920}.png`、`edge/v2_en_1280.png` |
| V2 桌面版繁體中文（全頁） | `chrome/rwd_v2_zhTW_{960,1280,1920}.png` |
| V2 語言選單展開 | `chrome/v2_lang_menu_open_390.png`、`v2_lang_menu_open_1280.png`、`v2_lang_menu_keyboard_open_390.png`、`edge/v2_lang_menu_*` |
| V2 錯誤頁 | `chrome/v2_error404_en_390.png`、`v2_error404_zhTW_390.png`、`v2_error404_wrongtype_en_1280.png`、`edge/v2_error404_en_390.png` |
| V1／V2 同一產品比較 | `compare/compare_v1_v2_mobile_390_en.png`、`compare/compare_v1_v2_desktop_1280_en.png` |
| 各 RWD 寬度 | `chrome/rwd_v2_*`（18 張） |
| 5 筆產品 | `chrome/v2_product_9875513-0415{8..9}_390.png`、`0416{0..2}` |

405 錯誤頁無法用瀏覽器直接送出 POST，只以 HTTP 實測驗證，沒有截圖。

## 11. TWS 參考版型比較

TWS 頁面是用 headless Chrome 實際開啟，以 390px 截圖比較。**TWS 截圖只放在 scratchpad 供比較用，沒有放進 repo 證據**，避免複製其品牌與資料。

| 項目 | TWS 參考 | 目前 V2 | 差異 |
|---|---|---|---|
| 品牌 Header | 深色品牌列，有圖像 Logo，右側是 EN 下拉選單 | 白底，ETICA 文字加副標，右側是有邊框的語言下拉選單 | 品牌識別較弱（正式 Logo 和品牌色尚未確認） |
| 產品識別區 | 第一張卡片突出型號和序號：大字、粗體，加一條強調色底線 | 卡片上方有 `FIA01 9875513-04158` 標題，識別卡片為一般欄位列 | V2 的識別區視覺權重較低 |
| 資訊卡片 | 多數卡片沒有標題，靠欄位分組 | 每張卡片都有圖示和標題，標題下有分隔線 | V2 分類更明確；TWS 較精簡 |
| 欄位排列 | 標籤（小字、灰色）在上，值（粗體）在下，上下堆疊 | 標籤在左、值在右，同一行 | 堆疊排法在手機上適合長文字；左右排法較緊湊 |
| 圖示配置 | 逐欄位的小圖示（地點、時間等），以及彩色圓點項目符號 | 只有卡片層級的圖示 | V2 沒有逐欄位圖示 |
| 標題與資料的層級 | 值很醒目（粗體、深色） | 值為半粗體；N/A 為灰色 | V2 的實際資料和 N/A 有區分，但整體對比較平 |
| 卡片間距 | 卡片間距較寬，圓角大，有雙格的數值小卡（重量、容量） | 卡片間距 12px，圓角 10px，沒有數值小卡 | V2 較緊湊 |
| 手機閱讀 | 單欄，內容長，有圖片和 PDF 圖示 | 單欄，22 個欄位，沒有圖片或文件連結 | V2 依規範刻意不放符號圖片和文件連結 |
| 整體風格 | 帶品牌綠色的產品護照風格 | 中性灰色系的資訊頁 | 風格差異主要來自品牌色和 Logo |

## 12. Regression、SHA256 與 Git（`pytest_*.txt`、`pip_check.txt`、`git_and_sha_check.txt`）

| 執行 | 結果 | exit code |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | 248 passed，1 warning | 0 |
| Full | 447 passed，1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。Warning 只有既有的 StarletteDeprecationWarning 一種。
- 測試後，V2-A 程式仍和開發完成時的證據逐 byte 相同。
- R3 清單中，99 個非 V2-A 的項目一致，包含 V1 的 18 個檔案、`gen_qr.py`、QR、歷史證據。
- 兩份 `products.json` 都是 a18b5f53…；`.gitattributes` 是 0955eacc…。
- 既有驗收證據 404 個檔案一致。
- HEAD、refs、Index 都沒有變更；`diff --cached` 為空；沒有 `index.lock`。
- 工作目錄只有 V2-A 修改（9 個 M、3 個新檔）和證據目錄。

## 13. 已知限制

1. 503 和 500 沒有在實際 Server 上測試（NOT TESTED），以 TestClient 的結果為準。
2. 瀏覽器是 headless 模式加上 CDP 模擬的 viewport，不是實體手機。實體手機和 LAN 測試沒有進行，也不在本次授權範圍。
3. 由於桌面模式有捲軸，600px 以上的全頁截圖寬度是 viewport 減 15px；實際的 innerWidth 已逐頁確認等於指定值。
4. Edge 只測試子集合。
5. 沒有 favicon，瀏覽器會自動請求 `/favicon.ico` 而得到 404，Console 會出現一筆紀錄（V1 也一樣）。
6. 點擊語言選單外部不會自動收合（已接受的限制）。
7. TWS 截圖沒有存進 repo。

## 14. 建議的 UI 改善項目（本階段沒有修改，等待你決定）

1. **桌面雙欄留白**：同一列卡片高度不同時，較短的卡片下方會留白（例如「標籤資訊」與「產品識別」同列）。可以考慮改為兩欄瀑布流（CSS columns）、讓同列卡片等高，或調整卡片的配對方式。
2. **產品識別區更突出**：可以參考 TWS，把 Type 和 S/N 放大成主視覺，或在產品標題下加強調色。
3. **品牌識別**：正式 Logo 和品牌色確認後，套用到 Header 底色和強調色。
4. **值與 N/A 的對比**：加強實際資料的字重和顏色；N/A 可以考慮再淡化，或加上「尚未提供」的提示，但不要誤導成其他狀態。
5. **手機長文字**：之後 V2-B 若有長文字（例如製造商地址），建議那些欄位改成標籤在上、值在下的堆疊排列。
6. **favicon**：可以加入自製的 ETICA 文字 favicon，消除 404 紀錄。
7. **Demo 提示列**：在 390px 時會換成兩行，可以考慮縮短文字。
8. **語言選單**：可以考慮加大觸控區域，並在展開時讓箭頭旋轉，作為狀態提示。
