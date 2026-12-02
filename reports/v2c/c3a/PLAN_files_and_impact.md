# C3-A：實際修改與新增檔案、影響範圍（修改前列出）

基準：feature/v2-demo @ cb1bcbc；labelgen 653、Full 1224。原檔備份在 before/*.bin。

## 新增

| 檔案 | 內容 |
|---|---|
| labelgen/app/batch.py | 批量核心（不碰 Web），細節見下方 |
| labelgen/app/bundle.py | ZIP 和多頁 PDF 輸出，細節見下方 |
| labelgen/tests/test_batch_core.py | 批量核心測試 |
| labelgen/tests/test_bundle_zip.py | ZIP 和 Manifest 測試 |
| labelgen/tests/test_render_pdf_multipage.py | 多頁 PDF 測試 |
| labelgen/docs/BATCH.md | 批量核心、ZIP、Manifest、多頁 PDF、上限的規格 |

**batch.py：**
- 檢查產品清單：空清單、超過 50 筆、重複、識別碼格式。
- 先檢查一次共用設定（版型、DPI、語言、欄位、BASE_URL）。
- 用同一份 DataSnapshot 逐筆執行 build_layout，收集每筆的成功、失敗和警告；任一筆失敗就丟出 BatchValidationError，並附上每筆結果。
- 用單調時鐘的 Deadline 做合作式逾時檢查。

**bundle.py：**
- 輸出選項：PNG、SVG、PDF、多頁 PDF，至少選一項。
- 檔名規則和名稱安全檢查。
- 逐筆產生輸出：PNG、SVG 呼叫既有 render()；PDF 只產生一次點陣圖，壓縮後同時用於單筆 PDF 和多頁 PDF 的那一頁。
- 一邊產生一邊寫入 ZIP，並在過程中檢查容量和成員數。
- manifest.json；多頁 PDF。
- 發生任何錯誤都不回傳部分結果。

## 最小修改（核心，只新增不改舊）

| 檔案 | 修改 | 影響範圍 |
|---|---|---|
| labelgen/app/config.py | 新增 MAX_BATCH_ZIP_MEMBERS=160、MAX_BATCH_ZIP_BYTES=67,108,864、MAX_BATCH_PDF_PAGES=50、BATCH_TIME_LIMIT_S=60.0；MAX_BATCH_LABELS=50 數值不變，只更新註解 | 只新增常數；既有數值不變 |
| labelgen/app/render_pdf.py | 新增 PdfPage、pdf_page()（壓縮一頁影像）、build_pdf_pages()（多頁）。build_pdf()、render_pdf() 一行都不改 | 單頁輸出不變；測試確認只有一頁時 build_pdf_pages == build_pdf |
| labelgen/app/errors.py | 新增 BatchValidationError（BATCH_FAILED）、BatchLimitError（BATCH_TOO_LARGE）、BatchTimeoutError（BATCH_TIMEOUT） | 只新增類別 |
| labelgen/tests/output_check.py | 新增 read_pdf_pages()（逐頁讀出 MediaBox、內容和影像）；read_pdf() 不改 | 只是測試輔助 |
| labelgen/docs/DESIGN.md | 第 1 節階段表：C2 改為 ACCEPTED；C3-A 改為「開發完成，待驗收」 | 只有文件 |

不修改：
- labelgen/web/、版型、Layout、QR、PNG／SVG Renderer、build_pdf。
- 產品資料、V1、V2、Git 設定。
