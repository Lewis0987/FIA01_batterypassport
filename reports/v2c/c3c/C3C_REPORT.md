# FIA01 V2-C C3-C — 列印功能驗收報告

- 日期：2026-11-30；基準：feature/v2-demo @ cb1bcbc（HEAD、分支、refs、Git config 都未變；未 add 或 commit）
- 範圍：單筆 HTML 列印（含列印前驗證）、批量多頁 PDF 列印入口、靜態 Print CSS、中英文介面與提示、測試與文件。
- 驗證方式：
  - TestClient。
  - 靜態 CSS／HTML／JS 檢查。
  - 在 Node 中執行實際 app.js 的離線測試：假 DOM，每個 fetch 都由實際 App（TestClient）回應。
  - 沒有啟動 Server 或瀏覽器，沒有安裝套件，沒有操作印表機。
- **結論：自動化驗收全部 OK**（見第 5～7 節；Full Regression 見第 7 節）。
- 尚未驗證：實際 Chrome／Edge 的 print-to-PDF、頁面尺寸、頁數、空白頁、QR 解碼（C3 Runtime），需要另外授權。靜態 CSS 檢查不等於實際列印排版驗收。

## 1. 修改與新增檔案

修改前的規劃見 `PLAN_files_and_impact.md`。完整清單和 SHA256 見 `changed_files.tsv`，差異見 `changes_modified.diff`，修改前的備份在 `before/`（10 個檔案）。

| 檔案 | 類型 | 新增／刪除行數 |
|---|---|---|
| labelgen/web/models.py | 修改：`VerifyRequest` | +6 / −0 |
| labelgen/web/service.py | 修改：`LabelService.verify()` | +24 / −1 |
| labelgen/web/app.py | 修改：`POST /api/verify` | +14 / −1 |
| labelgen/web/i18n.py | 修改：列印文字（中英文各 13 項） | +26 / −0 |
| labelgen/web/templates/index.html | 修改：列印按鈕、批量列印按鈕、`#print-area`、`#print-blocked` | +17 / −0 |
| labelgen/web/static/app.js | 修改：單筆列印流程、批量列印入口 | +121 / −8 |
| labelgen/web/static/app.css | 修改：靜態 Print CSS | +26 / −0 |
| labelgen/docs/WEB.md、BATCH.md | 修改 | +32 / −5、+9 / −2 |
| labelgen/tests/test_web_c3b.py | 修改 2 行斷言（**經本人同意**，見第 8 節） | +7 / −2 |
| labelgen/tests/test_web_c3c.py | 新增 | 56 項測試 |
| labelgen/docs/PRINT.md | 新增：列印操作說明 | — |

**沒有修改：**
- 程式：batch.py、bundle.py、Layout、QR Generator、PNG／SVG Renderer、單頁／多頁 PDF Renderer、A／B／C 版型。
- 資料與設定：正式產品資料、CSP、既有 API 的請求上限。
- 依據：`integrity_after.txt`，35 OK／0 NG：
  - 受保護範圍 2,204 個檔案和 Git 狀態都沒有改變。
  - labelgen 只改了上表 10 個檔案，新增 2 個；labelgen/app 的 20 個檔案都沒有改變。
  - before/ 的備份等於 C3-B 驗收版。
  - C0～C3-B 的證據都和各自的 SHA256SUMS 相符。
  - products.json 沒有改變。

## 2. 列印架構與 API

### 單筆列印

- **新增 `POST /api/verify`：**
  - Request：設定＋`preview_token`＋`data_sha256`，strict，未知欄位一律拒絕。
  - 上限 8 KiB，使用單筆的 4 個並行名額（額滿回 429 BUSY）。
- **驗證方式：** 呼叫既有的 `build()`，識別碼比對和 `/api/download` 完全相同（涵蓋資料、設定、字型、排版雜湊）。
  - 不符：回 409 PREVIEW_STALE，原因為 data_changed、settings_changed 或 preview_expired。
  - 相符：用既有 PNG Renderer 重新產生 PNG，只回傳 `png_sha256` 和標籤尺寸，不回傳圖片。
- **前端（app.js）只在以下條件全部成立時才呼叫 `window.print()`：**
  - 列印序號、模式、預覽物件和設定都沒有改變。這項檢查在三個時間點各做一次：驗證後、計算雜湊後、圖片解碼後。
  - 識別碼相符。
  - 預覽的 `png_sha256` 等於驗證回傳的 `png_sha256`。
  - 瀏覽器用 `crypto.subtle` 計算「要列印的預覽 PNG bytes」的 SHA-256，結果也相等。
  - 列印用圖片解碼後的像素尺寸等於標籤的像素尺寸。
- **列印內容：** 列印的就是畫面上那張預覽 PNG。
- **列印時的頁面切換：** 透過 `data-template`／`data-print` 屬性選擇命名頁面（不用 inline style）。`afterprint` 時移除這些屬性和列印圖片，恢復操作介面。

### 批量列印

- **沿用既有路由：** 沿用 `POST /api/batch/download`（kind = multipage-pdf），沒有另設 `/api/batch/verify`。
- **同一份快照：** 驗證批量識別碼與產生 PDF 在同一個請求、同一份快照、同一份 BatchPlan 內完成。
- **交付方式：** 下載 PDF，由使用者在 PDF 檢視器中列印。
  - 不另開 PDF 檢視器：下載回應的 CSP 是 `default-src 'none'; sandbox`，瀏覽器的 PDF 檢視器在 sandbox 下不保證能顯示，而開啟檢視器需要放寬安全設定。
  - 下載後的提示說明：PDF 是當下資料的快照，日後開啟時不保證是最新資料。
- **不自動執行：** 不自動列印，不自動重新下載。

### 失效與錯誤處理

- **單筆，409：** 沿用 F3 行為。預覽失效並自動重新預覽，然後持續顯示「已更新預覽。請確認標籤後再按一次列印。」。**不自動列印。**
- **單筆，SHA256 或像素尺寸不符：** 顯示 PRINT_MISMATCH 並重新預覽，不列印。
- **批量，409：** 預覽失效，所有批量按鈕停用，提示使用者手動重新預覽。
- **批量，忙碌、逾時或失敗：** 只回 JSON 錯誤，不產生檔案。

## 3. Print CSS（`labelgen/web/static/app.css`）

- **三個命名頁面，margin 0：**
  - `@page label-A { size: 60mm 40mm; margin: 0 }`
  - `@page label-B { size: 100mm 80mm; margin: 0 }`
  - `@page label-C { size: 50mm 100mm; margin: 0 }`
- **列印圖片：** 寬高等於標籤的 mm 尺寸，`max-width`／`max-height: none`，容器 `overflow: hidden`。
- **`@media print` 時隱藏介面：** `body > * { display: none !important }`，隱藏頁首、Demo 提示列、設定、按鈕、預覽區和頁尾。
- **顯示條件：**
  - 只有 `html[data-print="label"]`（驗證通過後才設定）時才顯示列印區塊。
  - 未驗證就按 Ctrl+P：只印出一行提示，不會印出操作介面或未驗證的標籤。
- **分頁：** `.print-page { break-after: page; break-inside: avoid }`；`.print-page:last-child { break-after: auto }`，避免多出空白頁。
- **Demo／Mock Data 標示：** 由標籤 PNG 本身保留（Renderer 輸出的 DEMO／Mock Data 標示）。畫面上的 Demo 提示列和 Mock Data 提示不變；列印 Mock Data 產品時，狀態列另外提示這是 Mock Data。

## 4. 自動化測試（`labelgen/tests/test_web_c3c.py`，56 項）

- **頁面：**
  - 中英文列印按鈕預設停用；列印區塊是 body 的直接子元素。
  - 沒有新增 src／href，沒有 inline style，Demo 提示保留。
- **CSP 和安全標頭：** 與 C3-B 相同。
- **Print CSS：**
  - 三個命名頁面的尺寸等於 `TEMPLATES`。
  - 頁面和圖片尺寸等於標籤的 mm 尺寸。
  - 隱藏介面的規則、Ctrl+P 的提示、每頁一張、最後一頁不分頁。
- **app.js 靜態檢查：**
  - 驗證、雜湊、圖片解碼、再檢查、列印的順序正確；`window.print()` 只有一處。
  - 409 時不重試；沒有 `window.open`；沒有 inline style。
- **/api/verify：**
  - 6 組設定（A／B／C × 203／300／600 × 中英文）的 png_sha256 都等於預覽、也等於 Renderer 的輸出，回應只有 JSON。
  - Mock Data 產品。
  - 7 種設定變更都回 409。
  - 資料更新：前端送任何 data_sha256 都不能繞過檢查，重新預覽後即可列印。
  - 重新啟動、偽造識別碼、沒有預覽。
  - 單筆和批量的識別碼不能互用（兩個方向都測），一筆的批量也不等於單筆。
  - QR 太密、BASE_URL 無效、Renderer 失敗、資料檔無法讀取：只回 JSON，不洩漏路徑。
  - strict Model（8 種）；缺少識別碼；8 KiB 上限（8192 bytes 可以、8193 bytes 回 413）。
  - 路由防護：Origin、Sec-Fetch-Site、Content-Type、Host、GET、CORS。
  - 沒有其他列印路由；額滿回 429 BUSY；不寫入任何檔案。
- **批量列印：**
  - 3 組設定的多頁 PDF 都等於核心輸出。
  - 每筆一頁，順序與預覽相同；像素等於 mm × DPI / 25.4；MediaBox 等於「像素 ÷ DPI」；圖片無損；QR 可解碼。
  - 反向順序也正確。
  - 6 種變更、資料更新、重新啟動、偽造：都回 409。
  - 忙碌、逾時、PDF 失敗：只回 JSON，並行名額已釋放，不自動重試。
  - 排版失敗時不發識別碼。
- **i18n：** 兩種語言的列印文字齊全，有 100% 和快照的說明。

## 5. 驗收證據（`evidence/`）

| 檔案 | 結果 | 內容 |
|---|---|---|
| single_baseline.tsv | 36 OK / 0 NG | C2 consistency.tsv 的 36 組單筆標籤：預覽 PNG、驗證的 png_sha256、PNG 下載都等於 C2 已驗收的 SHA256（單筆輸出基準不變） |
| batch_print.tsv | 27 OK / 0 NG | 3 組設定（B en 300、C zh-TW 600、A en 203）。<br>批量列印的 PDF 等於 C3-A 樣本，也等於 C3-B Web 樣本和核心輸出（逐 byte）。<br>5 頁、順序和無損、DPI、頁面規則都正確。<br>ZIP 下載等於 C3-A 樣本（批量輸出基準不變）。 |
| invalidation.tsv | 27 OK / 0 NG | 單筆列印：沒有預覽、偽造、重新啟動、7 種設定變更、資料更新、排版失敗、忙碌、Renderer 失敗、資料檔無法讀取（不洩漏路徑）。<br>批量列印：偽造、重新啟動、資料更新、減少產品、改變順序、改變設定、排版失敗、忙碌、PDF 失敗、逾時；之後並行名額已釋放。<br>全部只回 JSON，沒有圖片或檔案。 |
| security.tsv | 26 OK / 0 NG | 路由防護、CORS、標頭（CSP 與 C3-B 相同、no-store、nosniff；PDF 的 CSP 是 sandbox）。<br>8 KiB 和 16 KiB 上限、識別碼隔離、沒有其他列印路由、strict Model、不寫入任何檔案。 |
| print_css.tsv | 19 OK / 0 NG | 靜態 Print CSS、HTML、JS 檢查（不是實際列印排版驗收） |
| js_print_flow.tsv | 109 OK / 0 NG | 在 Node 中執行實際 app.js 的 16 個情境，見第 6 節 |
| js_print_flow_mutants.tsv | 7 / 7 detected | 確認上述離線測試能抓到 app.js 的缺陷，見第 6 節 |

## 6. app.js 列印流程離線測試（`tools/print_flow_harness.js`、`tools/c3c_jsflow.py`）

- **執行方式：**
  - `print_flow_harness.js` 在 Node 中執行實際的 `labelgen/web/static/app.js`，使用最小的假 DOM。
  - 每個 fetch 以一行 JSON 交給 `c3c_jsflow.py`，由實際 App 的 TestClient 回應。
  - `window.print()` 只記錄呼叫，不開啟列印視窗，也不連印表機。
  - 每個情境使用新的 App；資料使用 repo 外的暫存副本。
- **限制：** 這不是瀏覽器，不驗證排版、CSS 或實際的列印視窗。

| 情境 | 結果 |
|---|---|
| print_ok（en，B 300）、print_ok_mock_c600（zh-TW，Mock Data，C 600）、print_ok_a203 | 驗證 1 次、列印 1 次。<br>列印時 `data-print=label`，命名頁面正確。<br>列印的圖片與預覽的 data URL 相同，SHA256 等於 png_sha256，像素等於標籤。<br>Mock Data 有提示。<br>afterprint 後屬性和圖片都已移除，介面恢復，預覽仍然有效，沒有再列印。 |
| verify_409_restart、verify_409_data_update | 409，不列印；自動重新預覽 1 次，顯示「請再按一次列印」；不自動驗證或列印；列印按鈕重新啟用 |
| change_dpi／change_sn／mode_switch_during_verify | 驗證本身回 200，但期間有變更，因此不列印，也沒有留下列印屬性或圖片 |
| tampered_verify_sha、tampered_preview_image、decoded_size_mismatch | 不列印，顯示 PRINT_MISMATCH，重新預覽，不自動列印 |
| double_click | 送出 2 次驗證，只有最新的一次列印 |
| no_preview_no_print | 沒有有效預覽時按鈕停用；強制點擊也不送出驗證、不列印 |
| batch_print_ok | 送出 1 次 multipage-pdf 請求（沒有 ZIP 選項）；以下載交付 PDF，內容等於核心輸出；顯示「用 PDF 檢視器列印、資料快照」的提示；不呼叫 print，不重新下載 |
| batch_print_409_restart | 409；所有批量按鈕停用；提示手動重新預覽；不自動預覽、下載或列印；沒有交付檔案 |
| batch_print_busy | 429 BATCH_BUSY；按鈕重新啟用；不重試，沒有檔案 |

**Mutation check（`tools/c3c_jsflow_mutants.py`）：**

- **做法：** 把 app.js 複製到 repo 外，每次只移除一項防護，再跑同一套離線測試。repo 中的 app.js 沒有改動。
- **結果：** 7 個缺陷版本全部被抓到：
  - 停用序號／模式／設定檢查。
  - 不檢查驗證回傳的 png_sha256。
  - 不計算列印 bytes 的 SHA256。
  - 不檢查圖片像素尺寸。
  - 409 後仍列印。
  - 重新預覽後自動列印。
  - 列印後沒有清除列印狀態。
- **開發過程的觀察：**
  - 只移除三次 `current()` 檢查中的第一次時，後面兩次仍會攔下列印，行為沒有改變，因此改用「停用整個檢查」作為缺陷版本。
  - 「重新預覽後自動列印」的缺陷版本一開始讓離線測試無限循環，原因是每次驗證都會重新啟動 App。因此 harness 改為回報結果後立即結束，driver 另加 180 秒的看門狗。中斷的那次執行只停止了我自己啟動的 Python／Node 程序。

## 7. Full Regression（`regression/`，工具 `tools/c3c_pytest.py`）

| 範圍 | 結果 | 基準（C3-B） |
|---|---|---|
| labelgen | 896 passed | 840 ＋ 56 新增 |
| V1 | 199 passed | 199 |
| V2 | 372 passed | 372 |
| Full | **1467 passed**，exit 0，0 failed／error／skipped／xfail／xpass | 1411 ＋ 56 |
| Full（`-W error::pytest.PytestUnraisableExceptionWarning`） | 1467 passed，測試 ID 和一般 Full 相同 | — |

- **測試 ID：** 原有的測試 ID 全部保留（缺少 0 個）；新增的 56 項全部在 `test_web_c3c.py`。
- **C2 F1～F3 和 C3-B F1 的行為：** 由既有測試確認不受影響（test_web_c2、test_web_c3b、test_bundle_f1_cleanup 全部通過）。
- **Warning：** 只有 StarletteDeprecationWarning，和基準相同。所有輸出中都沒有 Unraisable 或 Exception ignored。
- **pip check：** No broken requirements found。
- **pytest basetemp：** 放在 repo 外的暫存目錄，執行前已確認上層目錄存在。
- **既有輸出基準：** 單筆輸出見 `single_baseline.tsv`（等於 C2 的 36 組 SHA256），批量輸出見 `batch_print.tsv`（ZIP 和 PDF 都等於 C3-A 樣本）。

## 8. 和修改前規劃或授權範圍不同的地方

1. **修改既有測試 `test_web_c3b.py::test_index_batch_ui` 的 2 行斷言（經本人同意）。**
   - 原因：原本的斷言是「頁面沒有列印功能」，C3-C 加入列印後必然失敗。
   - 修改內容：改成「列印相關元素只有 C3-C 規定的 6 個 ID」和「app.js 只有一個 `window.print(`」。
   - 測試 ID 和其他斷言都不變；修改前的備份是 `before/labelgen_tests_test_web_c3b.py.bin`（等於 C3-B 驗收版）。
2. **新增 `labelgen/docs/PRINT.md`：** 列印操作說明，屬於授權的「必要文件」，PLAN 中已列出。
3. **離線 JS 測試使用本機既有的 Node（v24.14.1）：** 沒有安裝套件，也不是瀏覽器或 Server。這些工具只放在 `reports/v2c/c3c/tools/`，不屬於 pytest，所以不會影響測試數量或造成 SKIP。

## 9. 已知限制

1. 實際瀏覽器的列印結果尚未驗證：頁面尺寸、頁數、空白頁、印出的 QR 能否解碼，留待 C3 Runtime。
2. **單筆 HTML 列印和多頁 PDF 的頁面尺寸有像素捨入差。**
   - HTML 列印使用版型的名目尺寸。PNG 的像素是 round(mm × DPI / 25.4)，列印時會縮放到名目尺寸，比例在 0.1% 以內（最多 0.5 像素；203 DPI 時最多 0.0626 mm）。
   - 多頁 PDF 的頁面是「像素 ÷ DPI」（既有規則，未修改）。例如 A 203 DPI 的 PDF 頁面是 60.06 × 40.04 mm，HTML 列印是 60 × 40 mm。
3. 使用者若在列印視窗中改成「符合頁面大小」、加上邊界或頁首頁尾，網頁無法阻止。PRINT.md 和頁面提示要求使用 100%、無邊界、不加頁首頁尾。
4. `window.print()` 在伺服器驗證完成後才呼叫，不是在按下按鈕的同一個事件中；各瀏覽器是否允許，需在 C3 Runtime 確認。
5. 列印前的雜湊檢查使用 `crypto.subtle`，只在安全環境可用（127.0.0.1／localhost 屬於安全環境）。無法使用時不列印，並顯示 PRINT_UNAVAILABLE。
6. 批量列印是下載 PDF，由使用者自己開啟並列印，不會自動開啟檢視器。PDF 是下載當下的資料快照。

## 10. 證據索引

- `PLAN_files_and_impact.md`：修改前的影響範圍。
- `state_before.json`／`state_after.json`／`labelgen_before.json`／`integrity_after.txt`：完整性。
- `before/`：修改前的備份。
- `changed_files.tsv`、`changes_modified.diff`：修改清單和差異。
- `evidence/`：驗收結果（第 5、6 節）。
- `regression/`：Regression 原始輸出（.raw.bin）和 LF 版本（.txt）、pip check。
- `tools/`：c3c_evidence.py、c3c_jsflow.py、print_flow_harness.js、c3c_jsflow_mutants.py、c3c_pytest.py、c3c_changes.py、c3c_state.py。
- `FILES.txt`、`SHA256SUMS.txt`：本目錄所有檔案的清單和 SHA256。

## 11. 未執行（未授權）

C3 Runtime（實際 Server／瀏覽器）、C4～C6、其他核心程式修改、安裝套件、實體印表機、印表機 Driver／ZPL／TSPL、大量筆數壓力測試、正式產品資料、Firewall／LAN／WAN、Git Config／.gitattributes／.gitignore、Git add／commit／push／merge／reset／分支切換。
