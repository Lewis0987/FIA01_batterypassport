# C3-C：實際修改與新增檔案、影響範圍（修改前列出）

基準：feature/v2-demo @ cb1bcbc；labelgen 840、Full 1411；C3-A、C3-B（含 F1）已驗收。原檔備份在 `before/*.bin`，修改前狀態在 `state_before.json`（受保護範圍）和 `labelgen_before.json`（labelgen 全部檔案的 SHA256）。

**結論：** 不需要修改已驗收的核心（batch.py、bundle.py、Layout、QR、PNG／SVG／PDF Renderer、A／B／C 版型、產品資料）。列印直接沿用：
- 單筆：既有的 `LabelService.build()`（識別碼、資料版本、設定、字型、排版雜湊驗證）和 `render(layout, "png")`。
- 批量：既有的 `POST /api/batch/download`（kind = multipage-pdf）。同一個請求內完成「重讀快照 → 重新排版 → 驗證批量識別碼 → 以同一份 plan 產生多頁 PDF」，所以**不新增 `/api/batch/verify`**，避免驗證和產生 PDF 分屬兩份快照。

## 修改（只在 labelgen/web/ 內）

| 檔案 | 修改 | 影響範圍 |
|---|---|---|
| web/models.py | 新增 `VerifyRequest`（單筆設定＋preview_token＋data_sha256，extra=forbid、strict，沒有 format） | 既有 Model 不變 |
| web/service.py | 新增 `LabelService.verify()`：呼叫既有 `build()`，識別碼不符時回 409（原因判定沿用 `_stale_reason`），相符時用既有 Renderer 重新產生 PNG，回傳 preview_token、data_sha256、png_sha256、標籤尺寸和版型 | preview／download／批量完全不變 |
| web/app.py | 新增 `POST /api/verify`：8 KiB 上限（沿用 MAX_BODY_BYTES）、沿用單筆的並行名額（BUSY 429）和錯誤對應；回應只有 JSON，沒有圖片 | 既有路由、middleware、CSP、安全標頭不變 |
| web/i18n.py | 新增列印相關的介面文字和提示（中英文） | 只新增 |
| web/templates/index.html | 單筆下載區新增「列印」按鈕；批量下載區新增「批量列印」按鈕和說明；新增只在列印時顯示的 `#print-area`（列印用的 `<img>`）和 `#print-blocked`（未經驗證就列印時的提示）；不新增任何 src／href／style | 既有元素和 ID 不變 |
| web/static/app.js | 單筆列印流程、批量列印入口，見下方 | 既有預覽、下載、F3 提示、批量行為不變 |
| web/static/app.css | 靜態 Print CSS：三種命名頁面、`@media print` 隱藏介面、分頁規則 | 螢幕樣式不變（`#print-area` 在螢幕上隱藏） |

## 新增

- `labelgen/tests/test_web_c3c.py`：列印專項測試。
- 文件：更新 `labelgen/docs/WEB.md`、`labelgen/docs/BATCH.md`；新增 `labelgen/docs/PRINT.md`（列印操作說明）。

## 單筆列印流程（app.js）

1. 只有在有效預覽存在時才能按「列印」（和下載按鈕同時啟用、同時停用）。
2. 按下後送出 `POST /api/verify`，帶目前設定、preview_token、data_sha256。使用獨立的列印序號；驗證期間按鈕停用。
3. Server 重讀資料、重新排版並重算識別碼。不符時回 409，前端沿用 F3 行為：讓預覽失效、自動重新預覽、顯示「已更新預覽，請確認後再操作」；**不會自動再列印**。
4. 驗證成功後，前端再檢查：
   - 列印序號仍是最新、仍在單筆模式、預覽物件沒換、目前設定等於預覽時的設定。
   - 回應的 preview_token 等於預覽的識別碼，回應的 png_sha256 等於預覽的 png_sha256。
   - 用瀏覽器的 SHA-256（`crypto.subtle`）計算要列印的預覽圖 bytes，必須等於上述 png_sha256。
5. 全部相符後，把預覽 PNG 放進 `#print-area` 的 `<img>`，以 `data-template` 屬性選擇命名頁面（不用 inline style），等圖片解碼完成，再檢查一次第 4 點的序號、模式和設定，才呼叫 `window.print()`。
6. `afterprint` 時清掉列印用圖片和屬性，恢復操作介面；設定變更或預覽失效時也會清掉。

## Print CSS（app.css）

- `@page label-A { size: 60mm 40mm; margin: 0 }`、`label-B 100mm 80mm`、`label-C 50mm 100mm`。
- 列印用圖片的寬高等於標籤的 mm 尺寸（PNG 像素 = mm × DPI / 25.4，所以不額外縮放），容器 `overflow: hidden`。
- `@media print`：只有列印區塊會顯示，其他元素（標題、Demo 提示列、設定、按鈕、預覽區）全部隱藏；每張標籤一頁（`break-after: page`），最後一頁 `break-after: auto`，不產生多餘的空白頁。
- 未經驗證就直接按 Ctrl+P：只印出一行「請使用列印按鈕」提示，不會印出過期或未驗證的標籤，也不會印出操作介面。
- Demo／Mock Data 標示：標籤 PNG 本身已有 Demo／Mock Data 標示（Renderer 輸出，不另外加），畫面上的 Demo 提示和 Mock Data 提示維持不變。

## 批量列印（app.js）

- 批量下載區新增「批量列印（多頁 PDF）」按鈕，和 ZIP／PDF 下載按鈕同時啟用、同時停用。
- 按下後送出和「下載多頁 PDF」相同的請求（`/api/batch/download`，kind = multipage-pdf）。Server 端在同一個請求內驗證批量識別碼並用同一份快照產生 PDF，結果和多頁 PDF 下載逐 byte 相同。
- 交付方式：下載多頁 PDF，再提示使用者在 PDF 檢視器中開啟並列印。原因：下載回應的 CSP 是 `default-src 'none'; sandbox`，瀏覽器的 PDF 檢視器在 sandbox 下不保證能顯示；若要另開檢視器就得放寬安全設定，因此不採用。
- 不自動列印、不自動重新下載；409 時沿用 C3-B 行為（預覽失效，提示手動重新預覽）。
- 提示說明 PDF 是當時的資料快照，日後開啟時不保證仍是最新資料。

## 不修改

batch.py、bundle.py、Layout、QR Generator、PNG／SVG Renderer、單頁／多頁 PDF Renderer、A／B／C 版型、正式產品資料、CSP、既有 API 的請求上限（單筆 8 KiB、批量 16 KiB）。
