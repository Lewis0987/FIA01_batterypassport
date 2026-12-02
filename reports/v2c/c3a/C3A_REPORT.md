# FIA01 V2-C C3-A — 批量核心、ZIP、多頁 PDF 開發報告

- 日期：2026-11-29
- 基準：`feature/v2-demo` @ `cb1bcbc`；HEAD、分支、refs、local config 不變
- 範圍：批量核心（batch.py）、ZIP／Manifest／多頁 PDF（bundle.py）、render_pdf 新增多頁函式、批量上限和錯誤類型、測試、BATCH.md、DESIGN.md 的階段表
- 未執行：
  - 修改 labelgen/web、版型、Layout、QR、PNG／SVG Renderer、build_pdf、產品資料、V1、V2、Git 設定。
  - 安裝套件、啟動 Server 或瀏覽器、印表機、Git 寫入、C3-B／C3-C／C4～C6。

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| C3-A 新增測試 | 99 項（test_batch_core 50、test_bundle_zip 36、test_render_pdf_multipage 13） | regression/ |
| Full Regression | labelgen 752 = 653 + 99；V1 199；V2 372；Full 1323 = 1224 + 99；0 FAIL／SKIP；exit 0；Warning 類型不變；pip check 正常 | regression/regression_summary.txt |
| 實際樣本 | 3 組 5 筆產品的完整 ZIP（PNG＋SVG＋PDF＋多頁 PDF＋manifest），以及 3 個獨立的 5 頁 PDF | samples/ |
| 樣本檢查 | 72/72 OK：每個成員＝單筆 Renderer 逐 byte 相同、PNG 的 QR、每頁的 MediaBox／像素／QR、manifest 的 SHA256 和順序、ZIP 屬性、從新快照重建結果相同 | samples_check.tsv |
| 既有版型基準 | B 16/16、A／C 96/96 與已驗收基準相同 | baselines.txt |
| 上限與失敗處理 | 22/22 OK | limits_and_failures.tsv |
| F1～F3 的 7 個檔案 | 與已驗收的 changes_final.diff 相同 | fix_files_unchanged.txt |
| 完整性 | 受保護檔案 2204 個不變；labelgen/app 只有 config、render_pdf、errors 有變動；既有證據（含 c2_runtime 315 個、c2_runtime_fix 317 個）都與 SHA256SUMS 相符；products.json 不變 | integrity_after.txt |

## 2. 修改與新增檔案

修改前的清單和影響範圍：PLAN_files_and_impact.md；每個檔案的 SHA256：changed_files.tsv；差異：changes_modified.diff；原檔備份：before/*.bin。

| 檔案 | 類型 | 內容 |
|---|---|---|
| labelgen/app/batch.py | 新增 | check_items、check_settings、plan_batch、plan_batch_from_file、Deadline、BatchPlan、ItemResult |
| labelgen/app/bundle.py | 新增 | BundleOptions、build_zip、build_multipage_pdf、檔名規則、寫入中的容量檢查（_ZipWriter）、manifest |
| labelgen/app/render_pdf.py | 修改（只新增） | PdfPage、pdf_page()、build_pdf_pages()；build_pdf()、render_pdf() 沒有改動 |
| labelgen/app/config.py | 修改（只新增） | MAX_BATCH_ZIP_MEMBERS 160、MAX_BATCH_ZIP_BYTES 67,108,864、MAX_BATCH_PDF_PAGES 50、BATCH_TIME_LIMIT_S 60；MAX_BATCH_LABELS 50 只更新註解 |
| labelgen/app/errors.py | 修改（只新增） | BatchValidationError（BATCH_FAILED）、BatchLimitError（BATCH_TOO_LARGE）、BatchTimeoutError（BATCH_TIMEOUT） |
| labelgen/tests/output_check.py | 修改（只新增） | read_pdf_pages()；read_pdf() 沒有改動 |
| labelgen/tests/test_batch_core.py、test_bundle_zip.py、test_render_pdf_multipage.py | 新增 | 99 項測試 |
| labelgen/docs/BATCH.md | 新增 | 完整規格 |
| labelgen/docs/DESIGN.md | 修改 | 第 1 節階段表：C2 ACCEPTED；C3-A 開發完成，待驗收；C3-B／C3-C 未開始 |

## 3. 批量核心架構（詳見 labelgen/docs/BATCH.md）

1. **產品清單檢查：** 1～50 筆、識別碼合法、不可重複、保留請求順序。空清單或重複 → INVALID_REQUEST；51 筆以上 → BATCH_TOO_LARGE。這些都在開始排版前就擋下。
2. **共用設定只檢查一次：** 版型、DPI、語言、BASE_URL、欄位、show_na 無效時整批 INVALID_REQUEST，不會變成每筆各自的錯誤。
3. **一次快照、逐筆排版：** 資料檔只讀一次（測試確認 `load_all` 只呼叫 1 次），用既有的 `build_layout`。
   - 所有產品都試完並收集結果；任一失敗 → BATCH_FAILED，附上每筆的狀態、代碼、訊息和細節（溢出的元素和原因、缺字的 U+ 碼位）。
4. **BatchPlan：** 只有全部產品通過才會建立，並檢查順序、資料 SHA256、字型 SHA256 一致。輸出只接受 BatchPlan，所以一定是全部排版驗證完成後才開始輸出。
5. **輸出：**
   - PNG／SVG 呼叫既有的 `render()`。
   - PDF 的點陣圖每筆只產生一次、壓縮一次，同時用於單筆 PDF 和多頁 PDF。
   - 點陣圖在處理下一筆前就釋放，只累積壓縮後的資料。
6. **逾時：** 單調時鐘，逐筆和各個重要階段檢查；超時、超過上限或 Renderer 失敗時都只丟出錯誤，丟棄緩衝區，不回傳任何部分的 ZIP 或 PDF。

## 4. 樣本（samples/）

| 檔案 | 內容 | bytes |
|---|---|---|
| labels_B_en_300dpi_5items_c3dcf2a4.zip | 5 筆 × PNG／SVG／PDF ＋ 5 頁 PDF ＋ manifest（17 個成員） | 454,296 |
| labels_C_zh-TW_600dpi_5items_c3dcf2a4.zip | 同上（C 版型、繁中、600 DPI） | 782,868 |
| labels_A_en_203dpi_5items_c3dcf2a4.zip | 同上（A 版型、英文、203 DPI） | 142,250 |
| labels_B_en_300dpi_5items.pdf、labels_C_zh-TW_600dpi_5items.pdf、labels_A_en_203dpi_5items.pdf | 獨立的 5 頁 PDF（＝ZIP 內的多頁 PDF） | 139,936／241,309／41,379 |

5 筆 Demo 產品依資料檔順序：04158、04159、04160、04161、04162。

**實際測量的執行時間（timing.txt）：**
- 5 筆的 ZIP：B 300 DPI 0.43 秒、C 600 DPI 0.49 秒、A 203 DPI 0.20 秒。
- 50 筆 fixture（A 203 DPI）：1.61 秒，152 個成員，1,178,203 bytes。
- 50 筆 B 600 DPI 約 7 秒、約 40 MB 是**估算值，不是實測**。

## 5. 測試涵蓋（對照授權第 8 節）

| 要求 | 測試或證據 |
|---|---|
| 5 筆、A／B／C、中英文、203／300／600 | test_plan_equals_single_layouts（18 組）、test_matrix_members_equal_single（12 組）、test_one_page_equals_build_pdf（9 組） |
| PNG／SVG／PDF、格式選擇、多頁 PDF | test_format_selection（6 組）、test_zip_members_equal_single_renderer、test_multipage_in_zip_and_standalone |
| N/A、NONE、零值 | test_na_none_zero（04161：model 為 N/A、other_certifications 為 NONE、label_version 為「0」） |
| 長文字、溢出 | test_long_text_overflow_refused、test_several_failures |
| 無效 BASE_URL 和其他共用設定 | test_invalid_shared_settings_refuse_whole_batch（8 組，不會逐筆排版） |
| QR 尺寸不足 | test_qr_too_dense_every_product；警告保留：test_qr_warning_kept |
| 不存在、多筆同時失敗 | test_several_failures_all_listed_nothing_planned（4 筆中 3 筆失敗，全部列出） |
| 缺字 | test_missing_glyph_listed |
| 重複、空清單、50／51 筆 | test_check_items_refused、test_fifty_ok_fifty_one_refused_before_any_layout、test_fifty_products_within_limits |
| ZIP 容量和成員數邊界 | test_member_limit_*（16 拒絕、17 通過）、test_size_limit_exact_boundary（n 通過、n−1 拒絕）、test_size_limit_stops_while_writing |
| 逾時 | test_timeout_during_layout、test_timeout_during_output_gives_nothing |
| 輸出失敗時不交付部分結果 | test_render_failure_gives_nothing、limits_and_failures.tsv |
| 一次快照、資料版本一致 | test_data_file_read_once、test_one_snapshot_even_if_file_changes、test_plan_invariants |
| 檔名、順序、manifest、SHA256 | test_zip_members_order_names_and_settings、test_manifest |
| 可重現 | test_reproducible；samples_check.tsv 的 rebuild 檢查 |
| 多頁 PDF 的頁數、像素、結構 | test_five_pages_structure_pixels_qr、test_fifty_pages_no_extra_pages、test_mixed_page_sizes_and_order |
| 不寫入磁碟 | test_nothing_written_to_disk（output/、v2/data/ 的雜湊不變） |

## 6. 失敗分析

**開發過程中的問題（都已修正，沒有影響已驗收的輸出）：**
1. 第一次用 shell heredoc 加入 build_pdf_pages 時，`\n` 被轉成真的換行，造成語法錯誤，那次沒有執行任何測試。
   - 已從備份還原 render_pdf.py（cmp 確認和原檔相同），改用檔案編輯工具重新加入。
2. 第一次執行新測試時有 2 項失敗，修正後全部通過：
   - **容量的預先檢查太保守：** DEFLATE 成員（manifest）用未壓縮的大小預估，導致實際能放進上限的 ZIP 被拒。
     - 改為 STORED 成員寫入前用實際大小檢查；DEFLATE 成員（SVG、manifest，都很小）寫入後再用壓縮後的實際大小檢查。
     - 「剛好等於上限通過、少 1 byte 就拒絕」已由測試確認。
   - **ZIP 成員屬性：** 設為 0 時，Python 的 zipfile 會自動改成 `0o600 << 16`。改為明確設定一般檔案權限 `0o100644 << 16`，規格、程式和測試一致。
3. 這兩次失敗發生在 Regression 證據產生之前，不在證據中；regression/ 是修正後唯一的一次正式執行，全部通過。

**限制：**
- 多頁 PDF 只驗證了結構、內嵌影像和 QR（解碼的是解壓後的內嵌影像，不是 PDF 檢視器畫出來的畫面）。實際的瀏覽器 PDF 檢視器渲染留待 C3 Runtime。
- 「可重現」的前提是同一個執行環境（Python 3.14、zlib 版本、字型檔 SHA256）；環境不同時，DEFLATE 成員的 bytes 可能不同。
- 記憶體峰值和 50 筆 600 DPI 的執行時間尚未實測；目前以 5 筆 Demo 資料為功能驗收基準，沒有做壓力測試。

## 7. 證據清單

PLAN_files_and_impact.md、changed_files.tsv、changes_modified.diff、before/、samples/、samples_check.tsv、baselines.txt、limits_and_failures.tsv、timing.txt、fix_files_unchanged.txt、regression/、state_before.json、state_after.json、integrity_after.txt、tools/（c3a_evidence.py、c3a_pytest.py、c3a_state.py）、FILES.txt、SHA256SUMS.txt。
