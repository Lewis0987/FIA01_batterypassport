# FIA01 V2-C — C3-A 批量核心、ZIP、多頁 PDF

> **Demo／僅為示範。** 所有標籤固定印有「DEMO — NOT FOR PRODUCTION」。C3-A 是核心與離線輸出；Web 批量介面見第 9 節（C3-B）與 WEB.md；批量列印見第 10 節（C3-C）與 PRINT.md。

## 1. 模組

| 模組 | 內容 |
|---|---|
| `labelgen/app/batch.py` | 產品清單檢查、共用設定檢查、一次快照逐筆排版（`plan_batch`）、合作式逾時（`Deadline`） |
| `labelgen/app/bundle.py` | ZIP（`build_zip`）、manifest.json、獨立多頁 PDF（`build_multipage_pdf`）、檔名規則 |
| `labelgen/app/render_pdf.py` | 新增 `PdfPage`、`pdf_page()`、`build_pdf_pages()`；`build_pdf()`、`render_pdf()` 不變 |
| `labelgen/app/config.py` | 批量上限（第 6 節） |
| `labelgen/app/errors.py` | `BatchValidationError`（BATCH_FAILED）、`BatchLimitError`（BATCH_TOO_LARGE）、`BatchTimeoutError`（BATCH_TIMEOUT） |

只使用標準函式庫（zipfile、zlib、json）和既有核心，沒有新增套件。所有輸出都在記憶體中產生並以 bytes 回傳，不寫入磁碟（不寫入 output/qr，也不寫入產品資料目錄）。

## 2. 批量流程（全有或全無）

1. **產品清單**（`check_items`）
   - 每筆是 Product Type ＋ Product S/N，識別碼為 1～64 個 `A-Z a-z 0-9 -`。
   - 1～50 筆，依請求順序保留；重複的產品直接拒絕（InvalidRequestError）。
   - 空清單 → InvalidRequestError；超過 50 筆 → BatchLimitError，這兩種情況都不會開始排版。
2. **共用設定**（`check_settings`）
   - 版型、DPI、語言、BASE_URL、欄位、show_na 只檢查一次。
   - 無效時整批拒絕（InvalidRequestError），不會變成每筆各自的錯誤。
   - `fields=None` 表示使用該版型的預設欄位。
3. **一次快照、逐筆排版**（`plan_batch`）
   - 所有產品都從同一個 DataSnapshot，用既有的 `build_layout()` 排版。
   - 資料檔只讀一次（`plan_batch_from_file`）；資料檔無效 → DataSnapshotError，整批拒絕。
   - 失敗的產品不會讓流程中斷，而是**全部試完**後收集每筆的狀態（`ItemResult`：ok、warnings、error_code、error_message、error_details）。
   - 任一筆失敗 → `BatchValidationError(results)`，不產生任何輸出。
   - 不截斷文字，也不自動略過任何產品。
4. **BatchPlan**
   - 只有全部產品都成功才會建立。
   - 建立時檢查每份排版的順序是否等於清單順序、所有排版的資料 SHA256 和字型 SHA256 是否一致。
5. **輸出**（bundle）：只接受 BatchPlan，所以一定是全部產品通過排版驗證之後才開始輸出和打包。
6. **逾時**（`Deadline`）
   - 用單調時鐘，在每筆排版前、每筆輸出前、多頁 PDF 組裝、manifest 和 ZIP 關閉時檢查。
   - 超時 → BatchTimeoutError，不回傳任何部分結果。

## 3. 輸出內容

- **PNG／SVG：** 呼叫既有的 `render(layout, font, fmt)`，與單筆下載逐 byte 相同。
- **PDF：**
  - 每筆只產生一次點陣圖，壓縮一次成為 `PdfPage`。
  - 單筆 PDF 用 `build_pdf_pages([page])` 產生，與 `build_pdf()`／`render_pdf()` 逐 byte 相同（有測試確認）。
  - 多頁 PDF 使用同一份壓縮後的頁面。
  - 點陣圖在處理下一筆前就釋放，不會同時保留所有未壓縮影像。
- **多頁 PDF：**
  - 每筆一頁，依清單順序。
  - 物件編號：第 k 頁的 Page 是 3k、內容是 3k+1、影像是 3k+2；Catalog 是 1，Pages 是 2。
  - 每頁的 MediaBox 和內容串流與該筆的單筆 PDF 相同（實際尺寸、無縮放、無邊界）。
  - 影像格式：8-bit DeviceGray、FlateDecode（zlib level 9）。
  - 最多 50 頁，不會多出空白頁。

## 4. ZIP 規格

- **檔名：** `labels_{版型}_{語言}_{DPI}dpi_{筆數}items_{資料 SHA256 前 8 碼}.zip`，例如 `labels_B_en_300dpi_5items_c3dcf2a4.zip`。
- **成員順序：**
  - 每筆依序寫入 `png/<名稱>.png`、`svg/<名稱>.svg`、`pdf/<名稱>.pdf`（只包含勾選的格式）。
  - 接著是多頁 PDF `labels_{版型}_{語言}_{DPI}dpi_{筆數}items.pdf`（可選）。
  - 最後是 `manifest.json`。
- **單筆檔名：** 與單筆下載相同，`{版型}_{類別}_{序號}_{語言}_{DPI}dpi.{副檔名}`。
- **名稱安全：** 只允許 `[A-Za-z0-9._-]`，第一個字元必須是英數字，最多一層資料夾，不可含 `..`，成員名稱不可重複（寫入前檢查）。
- **可重現：**
  - 每個成員的時間固定為 1980-01-01 00:00:00，create_system 為 0，屬性為 0o100644，沒有註解。
  - manifest 不含時間戳記。
  - 相同的排版結果、選項和執行環境（Python／zlib 版本）會產生相同的 ZIP bytes。
- **壓縮方式：** SVG 和 manifest.json 用 ZIP_DEFLATED（level 9）；PNG、PDF 本身已壓縮，用 ZIP_STORED。
- **輸出選項：** `BundleOptions(png, svg, pdf, multipage_pdf)`，至少選一項，值必須是 bool。

## 5. manifest.json（schema `fia01-labelgen-batch-manifest`，version 1）

```json
{
  "schema": "fia01-labelgen-batch-manifest", "schema_version": 1,
  "generator": "FIA01 V2-C label generator (Demo)", "demo_notice": "DEMO - NOT FOR PRODUCTION",
  "data_sha256": "…", "font": {"family": "…", "sha256": "…"},
  "settings": {"template": {"id": "B", "width_mm": 100.0, "height_mm": 80.0}, "dpi": 300, "lang": "en",
               "fields": ["model", "…"], "show_na": false, "base_url": "http://localhost:8001"},
  "outputs": {"png": true, "svg": true, "pdf": true, "multipage_pdf": true},
  "count": 5,
  "items": [{"position": 1, "product_type": "FIA01", "product_sn": "9875513-04158", "is_mock_data": true,
             "qr_url": "http://localhost:8001/FIA01/9875513-04158",
             "qr": {"version": 3, "error": "M", "modules": 37, "quiet_zone_modules": 4, "module_mm": 0.8467,
                    "module_px": 10, "size_mm": 31.3267, "size_px": 370},
             "label": {"width_px": 1181, "height_px": 945, "field_size_mm": 2.6},
             "printed_fields": ["…"], "omitted_fields": ["…"], "warnings": [{"code": "…", "message": "…"}],
             "multipage_pdf_page": 1,
             "files": [{"format": "png", "path": "png/…", "bytes": 39376, "sha256": "…"}]}],
  "multipage_pdf": {"path": "labels_B_en_300dpi_5items.pdf", "pages": 5, "bytes": 139936, "sha256": "…",
                    "page_order": [{"page": 1, "product_type": "FIA01", "product_sn": "9875513-04158"}]},
  "zip_members": 17
}
```

- manifest 列出 ZIP 內所有其他檔案的大小和 SHA256，但不列出自身（避免自我參照）。
- 預覽（C3-B）、manifest 和多頁 PDF 的順序都等於請求清單的順序。

## 6. 上限（config.py）

| 常數 | 值 | 檢查時機 |
|---|---|---|
| MAX_BATCH_LABELS | 50 | 產品清單檢查（排版前） |
| MAX_BATCH_ZIP_MEMBERS | 160 | 依筆數和格式計算，在開始輸出前檢查；最大用量 50 × 3 ＋ 多頁 PDF ＋ manifest ＝ 152 |
| MAX_BATCH_ZIP_BYTES | 67,108,864（64 MiB） | 寫入過程中檢查，見下方 |
| MAX_BATCH_PDF_PAGES | 50 | 開始輸出前檢查 |
| BATCH_TIME_LIMIT_S | 60 秒 | 逐筆和各個重要階段（單調時鐘） |

**ZIP 容量的檢查時機：**
- 寫入 STORED 成員（PNG／PDF）之前，用實際大小檢查。
- 每個成員寫入之後再檢查一次。
- 兩次檢查都包含之後還要寫入的中央目錄；ZIP 關閉後再做最後檢查。
- 超過上限就停止，丟棄緩衝區，不回傳任何部分結果。

**失敗時的資源釋放（C3-B F1 修正）：**
- `build_zip()` 建立 `_ZipWriter` 之後，任何例外（逾時、容量、Renderer、ZIP 寫入或關閉失敗，以及 KeyboardInterrupt 等 BaseException）都會先呼叫 `_ZipWriter.discard()`，再把**原本的例外原封不動**往上丟。
- `discard()`：先關閉 ZipFile，再關閉緩衝區；可重複呼叫（之後的呼叫不做事）；本身不丟例外。關閉 ZipFile 失敗時仍會關閉緩衝區，並確保 ZipFile 不會在 `__del__` 再嘗試寫入。
- 清理本身的失敗只用 `add_note()` 附加在原本的例外上（例如 `ZIP cleanup: closing the ZipFile failed: …`），不取代原本的錯誤類型、代碼或訊息。
- 成功時 `close()` 先取出 bytes（獨立副本）再釋放緩衝區，輸出內容不變（C3-A 三組樣本重新產生後 SHA256 完全相同）。
- 不依賴 `__del__` 或 GC 關閉資源。修正前，在 Web 路徑上例外被保留在參考循環中，GC 可能先關閉緩衝區，導致 `ZipFile.__del__` 出現「I/O operation on closed file」（PytestUnraisableExceptionWarning）。
- 成員數、頁數上限在建立 ZipFile **之前**檢查，所以這兩種情況不會建立任何 ZIP 資源。

**資源估算（尚未實測）：**
- B 版型 600 DPI 的原始點陣約 4.26 MB／張；逐筆暫存約為它的 3 倍。
- 50 筆全格式的累積壓縮輸出約 10 MB。
- 50 筆 600 DPI 全格式約需 7 秒（依 C3 規劃時的單張量測推估）。
- 驗收以 5 筆 Demo 資料為準；50／51 筆、容量、成員數和逾時用輕量 fixture 或測試替身驗證，沒有做壓力測試。
- C6-A 註：以下兩項到 C5 為止仍未驗證，維持原判定：
  - 記憶體峰值：**NOT TESTED**（沒有可靠的量測方式）。
  - 真實的 60 秒逾時：**NOT TESTED**。逾時處理是用測試替身縮短時限驗證的，沒有實際跑滿 60 秒。

## 7. 錯誤代碼

| 代碼 | 情況 |
|---|---|
| BATCH_FAILED | 至少一筆產品排版失敗；`results` 含每筆狀態（PRODUCT_NOT_FOUND、LAYOUT_OVERFLOW 附元素和原因、GLYPH_MISSING 附 U+ 碼位、QR_TOO_DENSE、INVALID_REQUEST） |
| BATCH_TOO_LARGE | 筆數、ZIP 成員數、ZIP 容量或多頁 PDF 頁數超過上限 |
| BATCH_TIMEOUT | 超過時限 |
| INVALID_REQUEST | 空清單、重複、識別碼無效、共用設定無效、沒有選擇任何輸出、檔名不安全 |
| DATA_UNAVAILABLE | 資料檔無效或讀取中被修改 |

## 8. 測試

| 檔案 | 內容 |
|---|---|
| `test_batch_core.py` | 清單檢查、50／51 筆、5 筆 × A／B／C × 中英文 × 203／300／600 的排版＝單筆、N/A／NONE／零值、多筆同時失敗、溢出、缺字、QR 太密或警告、共用設定無效、資料檔只讀一次、資料無效、快照一致、逾時、BatchPlan 檢查 |
| `test_bundle_zip.py` | 成員順序、名稱、時間、壓縮方式；成員＝單筆 Renderer；manifest；多頁 PDF；可重現；矩陣；格式選擇；成員數、頁數、容量（含剛好等於上限）；寫入途中停止；逾時；Renderer 失敗；不安全的名稱；50 筆 152 個成員；不寫入磁碟 |
| `test_render_pdf_multipage.py` | 一頁＝build_pdf＝render_pdf（A／B／C × 3 種 DPI × 5 筆）；5 頁的結構、MediaBox、像素、QR；混合尺寸；50 頁；拒絕無效輸入 |
| `test_bundle_f1_cleanup.py`（C3-B F1） | 逾時、容量（寫入中與最後檢查）、成員數／頁數（不建立 ZIP）、Renderer 失敗、ZIP 寫入失敗、中央目錄寫入失敗、KeyboardInterrupt：ZipFile 與緩衝區都已關閉、原本的例外物件／代碼不變、GC 後沒有 unraisable 例外；`discard()` 重複呼叫；清理本身失敗；成功輸出不變；Web 下載逾時、容量、Renderer 失敗、請求被取消 |

## 9. Web 批量（C3-B）

Web 層（`labelgen/web`）直接使用本模組，沒有自己的批量、打包或 Renderer 邏輯：

- `POST /api/batch/preview`：`plan_batch()` 後，每筆用 `render(layout, font, "png")` 產生預覽圖；任一筆失敗時回 422 BATCH_FAILED，列出每筆的 Type、S/N、狀態與原因，不回傳識別碼和任何圖片。
- `POST /api/batch/download`：重新讀快照、重新排版並驗證批量識別碼，再呼叫 `build_zip()` 或 `build_multipage_pdf()`；下載內容等於核心輸出。
- 同一個 `Deadline`（60 秒）涵蓋整個請求（排版＋預覽圖或輸出）。
- 上限沿用第 6 節；Web 只另外限制請求大小（批量 16 KiB）與同時執行數（批量 1 個）。
- **並行名額與釋放（C6-A 補充，依 `labelgen/web/app.py`）：**
  - 批量名額只有 1 個，和單筆的 4 個繪製名額分開計算。
  - 名額已被占用時，回 429 BATCH_BUSY。
  - 名額由執行工作的執行緒在工作**真正結束時**才釋放。發生錯誤、逾時、用戶端中途離開時也一樣，不會提早釋放。
  - 用戶端取消請求時，工作結束前名額仍維持占用；結束後才釋放，也不會送出任何 ZIP 內容。這點已由 C3-B F1 測試和 C3 Runtime 的實際 HTTP 驗證確認。
- **失敗時不交付部分輸出：**
  - 預覽失敗回 422 BATCH_FAILED，列出每一筆的狀態，不回傳識別碼和圖片。
  - 下載失敗（容量、逾時、Renderer 錯誤）只回 JSON 錯誤，沒有附件。
  - C3 Runtime 與 C5 在 Chrome／Edge 實際確認：批量失敗時不會產生任何檔案。

詳細的 API、批量識別碼、前端行為與安全規則見 `WEB.md`。

## 10. 批量列印（C3-C）

- 批量列印沿用多頁 PDF，不另做批量 HTML 列印，也不修改本模組：「批量列印」按鈕送出的請求與「下載多頁 PDF」相同（`POST /api/batch/download`，kind = multipage-pdf）。
- 驗證與輸出在同一個請求、同一份快照和同一份 `BatchPlan` 內完成：重新讀取資料 → `plan_batch()` → 比對批量識別碼 → `build_multipage_pdf()`。不會出現「驗證一份資料、輸出另一份資料」的情況。
- 輸出規格不變：每筆一頁、順序與預覽相同、頁面為「像素 ÷ DPI」、203／300／600 DPI、無損壓縮（FlateDecode／DeviceGray）。
- PDF 是當下資料的快照，日後開啟時不保證是最新資料。操作方式與限制見 `PRINT.md`。

## 11. 驗收狀態（C6-A 新增）

| 階段 | 結果 |
|---|---|
| C3-A 核心 | ACCEPTED |
| C3-B Web 批量（含 F1 Unclosed ZipFile 修正） | ACCEPTED |
| C3-C 批量列印 | ACCEPTED |
| C3 Runtime | Chrome／Edge 實際下載：B en 300、C zh-TW 600、A en 203 的 ZIP 與多頁 PDF，和 C3-A 樣本一致 |
| C4 | 重新產生三組 ZIP 和多頁 PDF，和 C3-A 樣本逐 byte 一致（manifest、成員順序、SHA256） |
| C5 | 三系統整合 |

C5 三系統整合的確認內容：

- **基本流程：**
  - 搜尋、多選、全選後手動預覽。
  - 用 ZIP 中每個成員和多頁 PDF 每一頁的 QR 解碼結果，開啟對應的 V2 產品頁。
  - 批量列印下載多頁 PDF，並顯示快照提示。
- **ZIP：**
  - UI 預設格式只有 PNG，這時 ZIP 只有 PNG 成員和 manifest.json，等於相同選項的 `build_zip()` 輸出。
  - 在 UI 勾選 PNG、SVG、PDF 和多頁 PDF 後下載的 ZIP，和 C3-A 樣本逐 byte 相同。

驗收時只用 5 筆 Demo 資料，沒有做大量筆數壓力測試。
