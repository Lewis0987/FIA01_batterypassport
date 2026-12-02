# FIA01 V2-C Label Generator — Web 操作介面（C2 單筆、C3-B 批量、C3-C 列印）

> **Demo／僅限本機。** 沒有登入機制，只綁定 127.0.0.1:8002，**不得部署到 LAN 或 WAN**。
> 所有標籤固定印有「DEMO — NOT FOR PRODUCTION」。

## 1. 啟動方式（C3 Runtime、C5 已實際啟動驗收）

從專案根目錄：

```powershell
.venv\Scripts\python.exe -m labelgen.web
```

- 固定綁定 `127.0.0.1:8002`（`labelgen/web/__main__.py` 沒有可改變 host 的參數）。
- 入口：<http://127.0.0.1:8002/>（中文介面：<http://127.0.0.1:8002/?ui=zh-TW>）。
- 設定（環境變數，見 `labelgen/app/config.py`）：
  - `FIA01_LABELGEN_DATA_FILE`：產品資料（預設 `v2/data/products.json`，只讀）。
  - `FIA01_LABELGEN_FONT`：字型（預設系統的 Noto Sans TC）。
  - `FIA01_LABELGEN_FONT_INDEX`：字型索引（.ttc 用，預設 0）。
  - `FIA01_LABELGEN_BASE_URL`：預設 BASE_URL（預設 `http://localhost:8001`，V2 產品資訊頁）。
  - 未設定或空白時使用預設值。環境變數只在啟動時讀取，變更後要重新啟動 Server。
- BASE_URL 的實際使用方式：
  - 每個預覽、下載、列印、批量請求都帶有 `base_url` 欄位，也就是畫面上的 BASE_URL 欄位。標籤一律使用請求中的值。
  - `FIA01_LABELGEN_BASE_URL` 只決定這個欄位開啟頁面時的預設值（`/api/meta` 的 `default_base_url`，`app.js` 載入時填入）。
  - C5 已驗證：只對單一 Server 程序設定這個環境變數後，預設值、單筆與批量的 QR URL 都改為新值；取消設定並重啟後，恢復 `http://localhost:8001`。
- 停止：在啟動的終端機按 Ctrl+C。

## 2. 架構

```text
labelgen/web/
├── __main__.py   啟動（uvicorn，127.0.0.1:8002）
├── app.py        FastAPI App：安全檢查、路由、錯誤處理
├── service.py    預覽／下載邏輯、預覽識別 token、單獨 QR 檔案；批量預覽／下載、批量識別碼（C3-B）；列印前驗證（C3-C）
├── models.py     Request Model（Pydantic，未知欄位拒絕、長度限制）
├── i18n.py       介面文字及錯誤訊息（英文／繁體中文）
├── templates/index.html
└── static/app.css, app.js
```

- Web 層沒有自己的排版、QR 或 Renderer：
  - 資料：`labelgen.app.data.load_snapshot`（V2-B 驗證）。
  - 排版：`build_layout`。
  - 輸出：`labelgen.app.render.render`（PNG／SVG／PDF）。
  - 單獨 QR：`tools.gen_qr.make_qr`。
  - 批量（C3-B）：`labelgen.app.batch.plan_batch`、`labelgen.app.bundle.build_zip`／`build_multipage_pdf`（C3-A 核心，見 BATCH.md）。
- 每個請求都重新讀取產品資料（fail-closed）。不寫入任何檔案；預覽圖以 data URL 回傳，不保存。

## 3. API

所有回應：`Cache-Control: no-store`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`X-Frame-Options: DENY`、`X-Robots-Tag: noindex, nofollow`、CSP（`default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`）。錯誤回應格式：

```json
{"ok": false, "error": {"code": "LAYOUT_OVERFLOW", "message": "…", "details": …}}
```

錯誤訊息語言由 `X-UI-Lang` 標頭決定；沒有這個標頭時用 `?ui=` 參數；en、zh-TW 以外的值一律為 en。`message` 是固定的中英文文字；`details` 中的技術細節（例如排版溢出的元素、QR 太密的說明）目前只有英文（O2，DEFERRED）。

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/` | 操作頁面（`?ui=en`／`?ui=zh-TW`） |
| GET | `/static/app.css`、`/static/app.js` | 靜態檔 |
| GET | `/api/meta` | 產品清單（只有 Type、S/N、is_mock_data，依 Type／S/N 排序）、`templates`（id、尺寸 mm、`qr_area_mm`、`default_fields`）、可選欄位與名稱、DPI、`default_base_url`、`default_template`（B）、`default_dpi`（300）、data_sha256；`batch`：`max_labels`（50）、`formats`、`product_order`（資料檔順序） |
| POST | `/api/preview` | 產生預覽 |
| POST | `/api/download` | 下載已預覽的標籤或 QR |
| POST | `/api/batch/preview` | 批量預覽（C3-B，見下方） |
| POST | `/api/batch/download` | 下載已預覽的批量 ZIP 或多頁 PDF（C3-B）；批量列印也使用這個路由（C3-C） |
| POST | `/api/verify` | 單筆列印前驗證（C3-C，見下方） |

### POST /api/preview

Request（JSON，未知欄位拒絕）：

| 欄位 | 型別 | 限制 |
|---|---|---|
| product_type、product_sn | string | 1～64，`[A-Za-z0-9-]`（核心驗證） |
| template | "A"／"B"／"C" | |
| dpi | 203／300／600（整數） | |
| lang | "en"／"zh-TW" | 標籤語言 |
| fields | string[] | 最多 13 個，只允許可選欄位，不可重複 |
| show_na | boolean | |
| base_url | string | 1～200 字元，gen_qr 規則驗證 |

Response：`preview_token`、`data_sha256`、`settings`（正規化後）、`png_sha256`、`image`（PNG data URL，就是 PNG Renderer 的輸出）、`qr_image`（單獨 QR PNG data URL）、`label`（版型、尺寸 mm、DPI、像素、字級、印出／省略欄位、is_mock_data）、`qr`（URL、版本、ECC、modules、Quiet Zone、實際尺寸 mm／px、module mm／px、loopback）、`warnings`。

### POST /api/download

Request：preview 的所有欄位，加上：

- `format`："png"／"svg"／"pdf"／"qr-png"／"qr-svg"
- `preview_token`、`data_sha256`：取自 preview 回應

Response：檔案（`Content-Disposition: attachment; filename="{版型}_{Type}_{S/N}_{語言}_{DPI}dpi.{副檔名}"`，QR 為 `QR_{Type}_{S/N}.{副檔名}`；`Content-Security-Policy: default-src 'none'; sandbox`）。

### 預覽與下載一致性

- `preview_token = HMAC-SHA256(伺服器啟動時產生的隨機金鑰, {正規化設定, data_sha256, 字型 SHA256, SHA256(repr(LabelLayout))})`。
- 下載時伺服器用目前的資料檔與送來的設定重新建立 LabelLayout、重新計算 token，並以常數時間比對：
  - token 不符一律 409 `PREVIEW_STALE`，不會下載。details 只說明原因（不影響是否允許下載）：
    - `data_changed`：資料檔在預覽後有變更。
    - `settings_changed`：token 是本伺服器程序簽發的，但送來的設定與預覽不同。
    - `preview_expired`：token 不是本伺服器程序簽發的（伺服器重新啟動、偽造，或已超過記錄上限 4096 筆）。
  - 判定方式：伺服器記錄本程序簽發的 token 及當時的資料 SHA256（記憶體內，最多 4096 筆）。
    - 已知 token：依資料是否改變判定 `data_changed`／`settings_changed`。
    - 未知 token：前端送來的 `data_sha256` 與目前資料不同時判定 `data_changed`，否則 `preview_expired`。
  - 前端送來的 `data_sha256` 只用來選擇原因文字；是否允許下載只由 token 決定（token 已包含伺服器端的資料 SHA256）。
- 因此下載的檔案一定等於「目前資料 + 這組設定」最後一次成功預覽的標籤（PNG 下載的 SHA256 = 預覽的 `png_sha256`）。
- 伺服器重新啟動後，舊預覽全部失效。

### POST /api/batch/preview（C3-B）

Request（JSON，未知欄位拒絕、型別嚴格）：

| 欄位 | 型別 | 限制 |
|---|---|---|
| items | `{product_type, product_sn}[]` | 每個識別碼 1～64；筆數、重複、格式由核心檢查：空清單或重複 → 400 INVALID_REQUEST，超過 50 筆 → 422 BATCH_TOO_LARGE（不截斷、不略過） |
| template、dpi、lang、fields、show_na、base_url | | 與 `/api/preview` 相同，整批共用 |

- 一次讀取資料快照，`plan_batch()` 逐筆排版；全部成功才產生預覽圖（每筆＝PNG Renderer 輸出，data URL）。
- Response：`batch_token`、`data_sha256`、`settings`（正規化後）、`items_requested`（依請求順序）、`count`、`summary`（ok、failed、with_warnings）、`items[]`（position、Type、S/N、is_mock_data、label、qr、warnings、`png_sha256`、`image`）。
- 任一筆失敗：422 `BATCH_FAILED`，`details.items` 依請求順序列出**每一筆**（position、Type、S/N、ok；失敗者附 code、訊息、安全細節；成功者附 warnings）；不回傳識別碼和任何圖片，也不會自動取消勾選或略過任何產品。

### POST /api/batch/download（C3-B）

Request：批量預覽的所有欄位，加上：

- `kind`："zip"／"multipage-pdf"
- `formats`：`"png"`／`"svg"`／`"pdf"` 的清單（最多 3，不可重複；只用於 zip）
- `include_multipage`：boolean（只用於 zip，是否在 ZIP 中加入多頁 PDF）
- `batch_token`、`data_sha256`：取自批量預覽回應

規則：zip 至少要有一種輸出（格式或多頁 PDF）；multipage-pdf 不可帶 formats 或 include_multipage（否則 400）。Response：ZIP（`application/zip`）或 PDF（`application/pdf`），內容就是 `build_zip()`／`build_multipage_pdf()` 的輸出，`Content-Disposition: attachment`，`Content-Security-Policy: default-src 'none'; sandbox`。失敗（逾時、容量、Renderer）時只回 JSON 錯誤，不回傳部分檔案。

### 批量識別碼（C3-B）

- `batch_token = HMAC-SHA256(批量金鑰, {"kind": "batch", 正規化設定, 依順序的完整產品清單, data_sha256, 字型 SHA256, 每筆 SHA256(repr(LabelLayout)) 的清單})`。
- 批量金鑰 = `HMAC(伺服器啟動時的隨機金鑰, "fia01-labelgen-batch-token-v1")`，與單筆的金鑰不同，所以單筆和批量的識別碼不能互用。
- **綁定**（改變任一項都會 409）：產品清單、順序、版型、DPI、標籤語言、BASE_URL、欄位、show_na、資料檔內容、字型、每筆的排版結果。
- **不綁定**（包裝選項，不影響標籤內容）：ZIP 要包含的格式、是否加入多頁 PDF、下載種類（zip／multipage-pdf）。改這些選項不必重新預覽；下載時伺服器仍會重新排版並驗證整批識別碼。
- 獨立紀錄：本程序簽發的批量識別碼最多 256 筆（單筆維持 4096 筆）；409 原因判定方式與單筆相同（data_changed／settings_changed／preview_expired）。前端送來的 `data_sha256` 只用來選擇原因文字，不能繞過驗證。
- 伺服器重新啟動後，舊批量預覽全部失效。

### 批量資源上限（C3-B）

| 項目 | 上限 | 超過時 |
|---|---|---|
| 產品數 | 50 | 422 BATCH_TOO_LARGE |
| ZIP 成員數 | 160 | 422 BATCH_TOO_LARGE（開始輸出前） |
| ZIP 大小 | 64 MiB | 422 BATCH_TOO_LARGE（寫入中停止） |
| 多頁 PDF 頁數 | 50 | 422 BATCH_TOO_LARGE |
| 時間 | 60 秒（整個請求：排版＋預覽圖或輸出） | 503 BATCH_TIMEOUT |
| 請求大小 | 批量的兩個路由 16 KiB（其他路由維持 8 KiB） | 413 REQUEST_TOO_LARGE |
| 同時執行 | 批量 1 個（與單筆的 4 個分開計算） | 429 BATCH_BUSY |

- 批量並行名額在**工作執行緒真正結束時**才釋放（寫在執行緒函式的 finally）。用戶端中斷連線或請求被取消時，執行緒會跑完（或失敗）後才釋放名額，不會提前讓下一個批量開始。
- `build_zip()` 失敗時會立即關閉 ZipFile 與緩衝區，再回傳原本的錯誤（C3-B F1，見 BATCH.md 第 6 節）。

### POST /api/verify（C3-C 單筆列印前驗證）

Request：preview 的所有欄位，加上 `preview_token`、`data_sha256`（取自 preview 回應；沒有 `format`，未知欄位一律拒絕）。上限 8 KiB，使用單筆的 4 個並行名額（額滿 429 BUSY）。

- 伺服器用目前資料與送來的設定重新排版、重算識別碼，比對方式與 `/api/download` 完全相同；不符時回 409 `PREVIEW_STALE`（details 同上）。
- 相符時用既有 PNG Renderer 重新產生 PNG，回傳：

```json
{"ok": true, "preview_token": "…", "data_sha256": "…", "settings": {…}, "png_sha256": "…",
 "label": {"template": "B", "width_mm": 100, "height_mm": 80, "dpi": 300, "width_px": 1181, "height_px": 945,
           "product_type": "…", "product_sn": "…", "is_mock_data": false}}
```

- 只回傳 JSON，不回傳圖片，也不寫入任何檔案。前端只列印自己畫面上的預覽 PNG，而且只在該 PNG 的 SHA256 等於預覽和這次驗證的 `png_sha256` 時才列印（見 PRINT.md）。
- 批量列印不另設驗證路由：`/api/batch/download`（kind = multipage-pdf）本來就在同一個請求內驗證批量識別碼，並用同一份快照產生 PDF。

### 錯誤碼

| 代碼 | HTTP | 情況 |
|---|---|---|
| INVALID_REQUEST | 400 | 參數無效、JSON 錯誤、未知欄位、BASE_URL 無效 |
| CONFIG_INVALID | 400 | 設定無效 |
| PRODUCT_NOT_FOUND | 404 | 產品不存在 |
| LAYOUT_OVERFLOW | 422 | 放不下（details：元素與原因） |
| QR_TOO_DENSE | 422 | QR module < 0.4 mm |
| GLYPH_MISSING | 422 | 缺字（details：欄位與 U+碼位） |
| PREVIEW_STALE | 409 | 預覽已失效（details：data_changed／settings_changed／preview_expired） |
| DATA_UNAVAILABLE | 503 | 資料檔無法讀取或無效（路徑只寫在伺服器 console） |
| FONT_UNAVAILABLE | 503 | 字型不存在（同上） |
| RENDER_FAILED | 500 | Renderer 自我檢查失敗 |
| BUSY | 429 | 同時產生超過 4 個 |
| BATCH_FAILED | 422 | 批量中至少一筆失敗（details.items：每筆的狀態） |
| BATCH_TOO_LARGE | 422 | 批量筆數、ZIP 成員數、ZIP 大小或多頁 PDF 頁數超過上限 |
| BATCH_TIMEOUT | 503 | 批量超過 60 秒 |
| BATCH_BUSY | 429 | 另一個批量正在產生中 |
| BAD_HOST | 400 | Host 不是 127.0.0.1:8002／localhost:8002 |
| FORBIDDEN_ORIGIN | 403 | POST 沒有同源 Origin，或 Sec-Fetch-Site 不是 same-origin |
| UNSUPPORTED_MEDIA_TYPE | 415 | POST 不是 application/json |
| REQUEST_TOO_LARGE | 413 | 超過 8 KiB（批量路由 16 KiB）或沒有 Content-Length |
| NOT_FOUND／METHOD_NOT_ALLOWED／INTERNAL_ERROR | 404／405／500 | 其他（不回傳堆疊或路徑） |

QR module 0.4～0.5 mm 是警告（`QR_MODULE_BELOW_RECOMMENDED`），仍可產生。

## 4. 介面

- 桌面（寬度 ≥ 960 px）：左側產品與標籤設定，右側預覽、標籤資訊、網址、警告、單獨 QR、下載。
- 手機：上下排列，無水平捲軸，按鈕與輸入欄至少 44 px 高。
- 設定：Product Type、S/N（含搜尋）、版型 A／B／C（顯示尺寸）、DPI、標籤語言、可選欄位（切換版型時自動套用該版型預設欄位；另有「恢復版型預設欄位」按鈕）、顯示 N/A、BASE_URL。
- 顯示：標籤尺寸、DPI、輸出像素、QR 實際尺寸（含 Quiet Zone）、QR module、QR 版本／ECC、欄位字級、印出／省略欄位、資料版本、產品網址（複製、開啟產品資訊頁）、警告、Mock Data 提示、錯誤與詳細資訊。
- 介面語言：頁首切換（`?ui=`）。
- 網站圖示：`<link rel="icon" href="data:,">`（空白圖示），瀏覽器不會再請求 /favicon.ico；CSP 的 img-src 本來就允許 data:，CSP 未改變。
- 模板中的翻譯文字用 `t.<key>`；和 Python dict 方法同名的 key（目前只有 `copy`）必須寫成 `t["copy"]`，否則 Jinja 會取到 dict 的方法（測試會檢查）。
- 不使用正式 Logo（ETICA 只用文字）；不載入外部字型、CDN 或遠端 JavaScript。

### 前端一致性規則（app.js）

- 任何設定變更：立即把預覽標示為失效（變灰）並停用所有下載，250 ms 後重新預覽。
- 每個預覽請求有遞增序號；只有「最新序號」且「設定與目前畫面相同」的回應會被採用，較舊的回應一律忽略。
- 預覽失敗：清除預覽圖、清空資訊、停用下載、顯示錯誤。
- 下載：送出預覽時的設定、`preview_token`、`data_sha256`。
- 收到 409：顯示錯誤，立即停用下載並自動重新預覽，不會自動重新下載。
  - 重新預覽成功後，持續顯示「預覽已更新，請確認標籤後再按一次下載。」（英文：The preview has been updated. Please review the label and download again.）。
  - 提示在下一次成功下載、操作人員變更任何設定、或重新載入頁面時才清除，沒有自動消失時間。
  - 重新預覽失敗：顯示實際錯誤，下載維持停用。
- 產品文字只用 textContent 寫入，不使用 innerHTML。

### 批量模式（C3-B）

- 頁面上方的「單筆／批量」切換；預設單筆。切換時另一個模式進行中的回應一律作廢（各自的序號＋模式檢查），並釋放另一個模式的預覽圖。
- 產品清單依資料檔順序顯示（含 Mock Data 標示）；搜尋只篩選顯示，不改變勾選；「全選目前搜尋結果」只勾選目前顯示的產品；「取消全選」；顯示「已選 n / 50」。
- 超過 50 筆：顯示明確錯誤並停用預覽，不自動截斷；未選擇任何產品時也停用預覽。
- 共用設定（版型、DPI、標籤語言、欄位、顯示 N/A、BASE_URL）與單筆共用同一組控制項。
- **手動預覽：** 只有按「產生批量預覽」才送出請求。任何會影響標籤的變更（勾選、版型、DPI、語言、欄位、N/A、BASE_URL）會立即讓批量預覽失效、清除預覽圖並停用下載。
- 每個批量請求有遞增序號；只有最新序號、目前仍是批量模式且設定與畫面相同的回應會被採用。
- 預覽結果：總數、成功、失敗、有警告的筆數、標籤尺寸、資料版本；每筆顯示 Type、S/N、預覽圖、產品網址、警告。
- 分段顯示：每次 10 筆，「顯示更多」再載入 10 筆；圖片 `loading="lazy"`；圖片放進 `<img>` 後就丟棄回應中的 data URL 副本；失效、重新預覽或切換模式時移除舊圖片。
  - 預覽圖使用 data URL（不是 Blob URL），因為 CSP 的 img-src 只允許 'self' 和 data:，C3-B 不修改 CSP。
- 批量失敗：顯示錯誤標題與每筆失敗產品的 Type、S/N、原因；不自動取消勾選或略過產品。
- 下載：ZIP（可勾選 PNG／SVG／PDF，可選擇是否加入多頁 PDF；預設只勾選 PNG、不加入多頁 PDF；完全沒有選擇時提示並不送出）或獨立多頁 PDF。格式勾選不會讓預覽失效。
- 收到 409：預覽失效、停用下載，持續顯示「請重新產生預覽」的提示，**不會自動重新預覽或重新下載**；操作人員重新預覽成功後，改為顯示「預覽已更新，請確認標籤後再按一次下載。」。
- 批量列印（C3-C）：「批量列印（多頁 PDF）」按鈕與 ZIP／PDF 下載按鈕同時啟用、同時停用，見下方「列印（C3-C）」。

### 列印（C3-C）

操作方式、驗證條件、Print CSS 與已知限制見 `PRINT.md`。摘要：

- 單筆：下載區下方的「列印標籤」按鈕，只在預覽有效時啟用。按下後先呼叫 `/api/verify`，驗證通過、預覽 PNG 的 SHA256 和像素尺寸都相符、圖片載入完成後，才呼叫 `window.print()`。驗證期間如果切換產品、設定或模式，或再按一次列印，這次驗證的結果一律作廢。
- 409：沿用 F3 行為（預覽失效、自動重新預覽，持續提示「已更新預覽。請確認標籤後再按一次列印。」），不會自動列印。
- 列印區另有紙張提示（C3 Runtime N1）：列印前選擇與標籤相同的紙張、縮放 100%、邊界無（若支援）、關閉頁首頁尾；無法如此設定時改用「另存為 PDF」或下載 PDF 再列印。紙張與頁首頁尾由瀏覽器和印表機驅動決定，網頁無法強制。
- 靜態 Print CSS：三個命名頁面 A 60 × 40 mm、B 100 × 80 mm、C 50 × 100 mm，margin 0；列印時只顯示標籤；每張一頁，最後一頁之後沒有分頁。`html[data-print="label"]` 只在驗證通過後設定，`afterprint` 時移除並清除列印圖片。
- 批量：下載多頁 PDF，由使用者在 PDF 檢視器中列印；下載後顯示提示，說明 PDF 是當下資料的快照。不自動列印，不自動重新下載。

## 5. 安全

- 只綁定 127.0.0.1；檢查 Host（DNS rebinding）；POST 必須帶同源 Origin（跨站請求防護）；不送出任何 CORS 標頭。
- 只接受 JSON、限制大小 8 KiB（批量路由 16 KiB）、參數長度與數量；同時產生上限 4，批量另外限制同時 1 個。
- 沒有 CSRF token，也不檢查 Referer；跨站請求防護靠 Origin、Sec-Fetch-Site 和 JSON Content-Type 的檢查。預覽／批量識別碼（HMAC）的用途是確保預覽和輸出一致，不是 CSRF 防護（見 DESIGN.md 第 10 節的 C6-A 註）。
- Client 只能送設定值；產品資料一律由伺服器從設定的資料檔讀取，沒有任何檔案路徑參數。
- 伺服器不連線 BASE_URL，只驗證後寫入 QR 和連結。
- 錯誤訊息只用固定文字與安全細節；資料檔／字型路徑、例外內容、堆疊只寫在伺服器 console。
- 未提供 /docs、/openapi.json。
- 列印（C3-C）沒有放寬 CSP，沒有 inline style，也沒有新增外部資源；列印前驗證沿用 Host／Origin／Content-Type 檢查、8 KiB 上限和單筆並行名額。

## 6. 範圍外

實體印表機列印與手機掃描實體標籤（**PENDING**）；印表機 Driver、ZPL／TSPL；自動送出列印；批量 HTML 列印；自訂標籤尺寸；拖曳編輯；產品資料新增／修改；Excel／MES／Database；正式 Server／LAN／WAN 部署；登入與權限。

（C6-A 註：原本列在這裡的「實際瀏覽器列印結果的驗證（C3 Runtime）」已在 C3 Runtime 完成並 ACCEPTED，見第 7 節。）

## 7. 驗收狀態與已知限制（C6-A 新增）

| 階段 | 結果 | 證據 |
|---|---|---|
| C2（單筆 Web）與 C2 Runtime | ACCEPTED；F1 favicon 404、F2 複製按鈕文字、F3 409 提示已修正 | reports/v2c/c2、c2_runtime、c2_runtime_fix |
| C3-B（批量 Web，含 F1 Unclosed ZipFile） | ACCEPTED | reports/v2c/c3b |
| C3-C（列印） | ACCEPTED | reports/v2c/c3c |
| C3 Runtime（Chrome／Edge 實際操作、列印、另存為 PDF） | ACCEPTED；N1 列印提示已修正；C3 人工操作驗收 ACCEPTED | reports/v2c/c3_runtime、c3_runtime_fix |
| C4 Final Regression | V1 199、V2 372、Labelgen 904、Full 1475 PASS；0 FAIL、0 SKIP；Unraisable 視為錯誤也 1475 PASS | reports/v2c/c4 |
| C5 三系統整合 | ACCEPTED | reports/v2c/c5 |

C5 三系統整合的驗收內容（V1 8000、V2 8001、Label Generator 8002 同時執行，Chrome／Edge 818 OK、HTTP 175 OK）：

- 三系統可以同時執行，停止其中一台不影響其他兩台。
- Label Generator 讀取 V2 資料，而且不修改資料。
- 單筆與批量的完整流程，包括 QR 解碼網址開啟 V2 產品頁，內容一致。
- BASE_URL 參數化。
- 失效與識別碼隔離、安全標頭與防護、RWD、列印保護都正常。
- 已修正的缺陷沒有再出現。

已知限制（維持原判，不改判 PASS）：

| 項目 | 狀態 |
|---|---|
| 實體印表機列印、手機掃描實體標籤 | PENDING（C5 的 QR 解碼與瀏覽器開啟產品網址**不等於**實體手機掃碼驗收） |
| 真實 60 秒批量逾時 | NOT TESTED（用測試替身驗證逾時處理） |
| 記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| Ctrl+P 實際按鍵 | 以等效方式驗證（Chrome 列印管線） |
| O2 中文詳細技術錯誤翻譯 | DEFERRED（`details` 只有英文） |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION（見 RENDERING.md 第 7 節） |
| 五份來源不明的 PDF（C3 Runtime Fix 工具嘗試時產生） | 不納入正式驗收 |
| V1／V2 產品頁沒有 favicon（瀏覽器出現 404） | V1／V2 的既有行為，不屬於 Label Generator；Label Generator 本身沒有 favicon 請求 |
| 測試時的 StarletteDeprecationWarning | 既有 Warning（httpx 與 starlette.testclient），不影響結果 |
