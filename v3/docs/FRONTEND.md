# FIA01 V3 CSR Frontend（V3-P4）

V3 的電子產品資訊頁改由瀏覽器端（CSR）產生：伺服器只回傳固定的 HTML 外殼，瀏覽器再以 Fetch API 呼叫
V3 JSON API（`GET /api/v1/labels/{ProductType}/{ProductSN}`），解析 JSON 後以 DOM 呈現。
畫面沿用 V2 電子產品資訊頁（8 張卡片、22 個欄位、EN／zh-TW、RWD、N/A／NONE 規則）。

- 不使用前端框架、npm 或建置工具；純 HTML／CSS／JavaScript。
- Node.js 只用來執行 JavaScript 單元測試，不是執行時的依賴。
- V1、V2（SSR，Port 8001）、Label Generator（Port 8002）、Nginx 都不變。

## 入口

| 入口 | 內容 |
|---|---|
| `v3.web.site:app` | Frontend 整合入口：V3 API ＋ CSR 頁面 ＋ 靜態資源（同源） |
| `v3.app.main:app` | 純 Backend：只有 V3 API 兩個 Endpoint |

`v3/web/site.py` 的 `create_site()` 以 `v3.app.main.create_app()` 建立**新的** FastAPI 實例，再加上頁面及資源路由；
不修改 Backend 程式，也不修改 `v3.app.main` 的模組層級 `app`。API、安全標頭、錯誤格式、啟動資料驗證都沿用 Backend。

啟動（僅在授權時；只綁定 127.0.0.1；專案根目錄；停止按 Ctrl+C）：

```powershell
.venv\Scripts\python.exe -m uvicorn v3.web.site:app --host 127.0.0.1 --port 8003 --no-server-header
```

頁面範例：http://127.0.0.1:8003/v3/FIA01/9875513-04158 、 http://127.0.0.1:8003/v3/FIA01/9875513-04158?lang=zh-TW

## 路由

| 路由 | 回應 |
|---|---|
| `GET /v3/{ProductType}/{ProductSN}` | 固定 HTML 外殼（`v3/web/page.html`），所有產品相同、不含產品資料、不讀取資料檔 |
| `GET /v3-assets/{name}` | 只開放 `v3-label.css`（text/css）、`v3-core.js`、`v3-page.js`（text/javascript），啟動時讀入記憶體，名稱需完全相符（大小寫敏感） |
| `GET /api/v1/...` | 既有 V3 API（見 API.md） |
| 其他路徑、資源名稱、路徑穿越、編碼斜線、結尾斜線 | 404 JSON `NOT_FOUND`（不轉址） |
| 非 GET（含 HEAD） | 405 JSON，`Allow: GET` |

MIME 固定：本機 `mimetypes` 對 `.mjs` 回報 `text/plain`（Windows 登錄檔），在 `nosniff` 下瀏覽器會拒絕執行，
因此不依賴環境的 MIME 判斷，也不使用 StaticFiles 目錄掛載。資源放在 `/v3-assets/`，與 `/v3/{Type}/{SN}` 頁面路由在結構上不衝突。

### Demo 階段的 HTTP 狀態（Soft 404）

只要路徑是 `/v3/{兩段}`，外殼一律回 **HTTP 200**；產品是否存在由 API 判定（不存在時 API 回 404，畫面顯示「查無產品資料」）。
這是 CSR 的取捨：伺服器在回傳外殼時不讀資料。頁面帶 `noindex, nofollow`，目前僅供 Demo；
**正式公開前需重新評估 Soft 404**（例如由伺服器先查詢存在與否、或改由 Nginx／前端回報正確狀態）。

## 檔案職責

| 檔案 | 職責 |
|---|---|
| `v3/web/page.html` | 外殼：Header（品牌、語言選單）、固定 V3 Demo 橫幅（預設英文文字，JS 依語系替換）、`<main>`、Footer、`<noscript>`。無 inline script／style |
| `v3/web/assets/v3-label.css` | V2 `label.css` 的完整複本（逐位元組相同）＋ V3 狀態樣式（載入、錯誤、重試按鈕） |
| `v3/web/assets/v3-core.js` | 純邏輯（不碰 DOM）：文字、卡片排列、顯示規則、Response 驗證、逾時、請求順序控制。I18N、CARD_LAYOUT、PUBLIC_FIELDS 由 V2 `i18n.py`／`presentation.py` 及 V3 schema 產生，測試比對一致 |
| `v3/web/assets/v3-page.js` | DOM 層：讀取路徑與 `?lang=`、呼叫 API、以 `createElement`／`textContent` 渲染、語言選單、重試按鈕 |

## 資料流

1. 瀏覽器開啟 `/v3/{Type}/{SN}`，取得外殼及 3 個資源。
2. `v3-page.js` 由 `location.pathname` 取出兩段（解碼後再以 `encodeURIComponent` 編碼），呼叫**相對路徑**
   `/api/v1/labels/{Type}/{SN}`（不寫死主機、IP 或 Port）；`GET`、`Accept: application/json`、`cache: no-store`、`credentials: same-origin`。
3. `v3-core.js` 驗證 Response：Content-Type 為 JSON；200 時必須是 `{ok:true, api_version:"v1", data}`，且 data 正好 26 欄、型別及格式符合 Contract、
   Type／SN 與請求相同；錯誤時必須是 `{ok:false, error:{code, message}}` 且錯誤碼與狀態碼對應。
4. 成功 → 8 卡 22 欄；其他 → 對應的錯誤畫面。

## 欄位對照（26 → 8 卡 22 欄）

| API 欄位 | 畫面 |
|---|---|
| product_type、product_sn | 產品識別卡（product_type 為主要大字）、頁面標題 `{Type} {SN} · ETICA` |
| label_date、label_version、last_updated | 標籤資訊卡；last_updated 顯示 `YYYY-MM-DD HH:MM (UTC±HH:MM)`（原時區，不換算） |
| manufacturing_place、manufacturing_date、manufacturer | 製造資訊卡 |
| voltage＋voltage_unit、rated_capacity＋rated_capacity_unit、mass＋mass_unit | 規格卡「數值 單位」（原始字串，"3.60 V"），chemistry |
| ul_status | 認證卡「UL 資訊」：`not_provided` → N/A（其他值不在 Contract 內 → 視為無效回應） |
| other_certifications | 認證卡 |
| safety_precautions、extinguishing_agent、hazardous_substances | 安全資訊卡 |
| disposal_recycling（保留換行）、collection_symbols | 環境資訊卡 |
| documents | 相關文件卡（純文字，不產生連結） |
| is_mock_data | 不是欄位：`true` 時 Demo 橫幅加第二行「模擬資料」說明；`false`／`null` 不加 |
| model、part_number、chemistry | 產品識別卡／規格卡 |

顯示規則與 V2 相同：`null` → N/A；`[]` → NONE；空白字串 → N/A；`"0"` 是有效值。

## Demo 標示

V3 Demo 橫幅**永遠顯示**，與 `is_mock_data` 無關；`false` 或 `null` 不代表正式量產資料。

| 語系 | Demo 橫幅 | 模擬資料行（is_mock_data = true） |
|---|---|---|
| en | V3 Demo — sample data only, not actual product information. | Mock Data — For demonstration purposes only. |
| zh-TW | V3 Demo — 僅為示範資料，非正式產品資訊。 | 模擬資料 — 僅供功能展示使用。 |

（與 V2 文案相同，只有版本字樣 V2 → V3。）

## 畫面狀態及錯誤處理

| 狀態 | 條件 | 畫面 | 重試按鈕 |
|---|---|---|---|
| Loading | 請求進行中 | 「Loading product information…／正在載入產品資訊…」，`aria-busy="true"` | — |
| Success | 200＋符合 Contract | 8 張卡片 | — |
| 404 | 404＋PRODUCT_NOT_FOUND | 錯誤代碼 404、查無產品資料，回顯 Type／SN（純文字，各最多 64 字） | 無 |
| 503 | 503＋DATA_UNAVAILABLE | 錯誤代碼 503、標籤資料暫時無法使用 | 有 |
| 500 | 500＋INTERNAL_ERROR | 錯誤代碼 500、系統發生錯誤 | 有 |
| Network | 連線失敗、讀取 Body 失敗 | 無法連線 | 有 |
| Timeout | 10 秒內未完成（含讀取 Body 及 JSON 解析） | 請求逾時 | 有 |
| Invalid | 非 JSON、Content-Type 不符、結構或型別不符、其他狀態碼 | 無法辨識的回應 | 有 |

- 錯誤畫面只用固定文案（V2 的 404／503／500 文案＋V3 新增的 Network／Timeout／Invalid 文案），不顯示 Response 內容、例外、Traceback、路徑。
- 只有使用者按「重試」才會再次請求；沒有自動重試、沒有背景輪詢。
- 每次請求有序號，只有最新一次請求的結果可以更新畫面（較晚完成的舊請求會被忽略）。

## 安全性

- 產品資料只用 `textContent`／`createElement` 寫入；不使用 `innerHTML`、`insertAdjacentHTML`、`document.write`、`eval`、`new Function`（測試掃描原始碼）。
- 外殼回應帶 CSP：`default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`。
- 所有回應沿用 4 個安全標頭（no-store、nosniff、noindex/nofollow、no-referrer）；不送 CORS 標頭；`/docs`、`/redoc`、`/openapi.json` 仍關閉。
- 無外部 CDN、字型或連結；CSS 無 `@import`／`url()`。

## 測試

```powershell
.venv\Scripts\python.exe -m pytest v3/web/tests -q                     # V3 Frontend（Python）
& "C:\Program Files\nodejs\node.exe" --test v3/web/jstests/core.test.cjs   # V3 Frontend（JavaScript，獨立統計）
```

- Python 測試：路由、外殼、資源白名單與 MIME、路徑穿越、CSP／安全標頭、無 CORS、JS 原始碼掃描、惡意資料、與 V2 文字／排列／CSS 一致、API 與純 Backend 完全相同。
- JavaScript 測試：只用 Node 內建 `node:test`／`node:vm`（不使用 npm、不安裝套件），涵蓋顯示規則、Response 驗證、逾時（含 Body）、網路錯誤、請求順序、錯誤畫面。
- 與實際 V2 SSR 輸出的逐欄比對（5 筆 × 2 語系）及瀏覽器驗收（RWD、Network、XSS）另由驗收程序執行（V3-P4-A／P4-B）。
