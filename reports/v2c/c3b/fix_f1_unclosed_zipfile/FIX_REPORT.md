# C3-B F1 — Unclosed ZipFile：修正與專項驗收

- 日期：2026-11-29；基準：feature/v2-demo @ cb1bcbc（未提交）
- 授權：「C3-B F1 資源釋放修正及剩餘開發授權」方案 A（核心層修正）。
- 原始問題分析及重現在 `../issue_f1_unclosed_zipfile/`，**未修改**（3 個檔案，`../integrity_after.txt` 有 SHA256）。
- 本缺陷與 C2 Runtime 的 F1（favicon）分開記錄。

## 1. 修改範圍

只修改 `labelgen/app/bundle.py`（新增 40 行、修改 1 行），見 `bundle_py.diff`。

| | bytes | SHA256 |
|---|---|---|
| 修改前（C3-A 驗收版，`before/labelgen_app_bundle.py.bin`） | 11,737 | 0f70daf98a6a66ac571cf4b2eb31ae4d5bd1cdbe236f10909118cc9f3bc00cb0 |
| 修改後（`after/labelgen_app_bundle.py.bin`） | 13,927 | 599744ac5a7cf7e62d3012406f7da676f05992dba8ddf20570601e0242018b93 |

修改前的 SHA256 與 `reports/v2c/c3a/changed_files.tsv` 記錄的 C3-A 版本相同。

**修改內容：**
1. `_ZipWriter.discard()`：
   - 先關閉 ZipFile，再關閉緩衝區。
   - 可重複呼叫，第二次之後不做任何事；本身不丟例外。
   - 關閉 ZipFile 失敗時，仍會關閉緩衝區，並清掉 ZipFile 的檔案參照，讓 `__del__` 不會再嘗試寫入。
   - 回傳清理失敗的說明清單。
2. `_ZipWriter.close()`（成功路徑）：先用 `getvalue()` 取出 bytes（獨立副本），再呼叫 `discard()` 釋放緩衝區，最後做容量檢查。輸出內容不變。
3. `build_zip()`：
   - 建立 writer 後的所有步驟移到 `_write_zip()`（內容未改，只是搬移）。
   - 外層 `try / except BaseException`：先 `writer.discard()`，再 `raise` 原本的例外。
   - 清理失敗只用 `exc.add_note()` 附加說明，保留診斷資訊，不取代原本的錯誤類型、代碼和訊息。

**沒有修改：**
- batch.py、Layout、QR、PNG／SVG Renderer、單頁及多頁 PDF（render_pdf.py、`build_multipage_pdf`）、A／B／C 版型、產品資料。
- ZIP／manifest 規格、成員順序、壓縮方式、容量、成員數、頁數和逾時的上限。

**沒有使用：** Warning filter、忽略例外、清除 traceback、依賴 `__del__` 或 GC。

## 2. 專項測試 `labelgen/tests/test_bundle_f1_cleanup.py`（16 項）

**每個失敗情境都確認：**
- ZipFile 已關閉（`fp is None`），緩衝區已關閉（`buf.closed`）。
- 呼叫端拿到的是同一個例外物件，類型、代碼、訊息都不變。
- 沒有回傳任何 ZIP bytes。
- 把例外放進參考循環（模擬 Web 堆疊）並執行 `gc.collect()` 後，`sys.unraisablehook` 沒有收到任何東西。

| 測試 | 情境 | 結果 |
|---|---|---|
| test_timeout_while_writing | ZIP 產生途中逾時 | BATCH_TIMEOUT；已關閉；沒有附加說明 |
| test_size_limit_while_writing | 寫入途中超過容量 | BATCH_TOO_LARGE；已關閉 |
| test_final_size_check_at_close | 完成打包後的最後容量檢查失敗 | BATCH_TOO_LARGE；已關閉 |
| test_member_and_page_limits_refuse_before_any_zip ×2 | 成員數超限、頁數超限 | BATCH_TOO_LARGE；在建立 ZipFile 之前就拒絕，沒有建立任何 ZIP 資源 |
| test_renderer_failure | Renderer 中途失敗 | RENDER_FAILED；已關閉 |
| test_zip_write_failure | ZIP 寫入（writestr）時發生 OSError | 同一個例外物件；已關閉 |
| test_zip_finish_failure | 完成打包（寫中央目錄）時發生 OSError | 同一個例外物件；已關閉 |
| test_interrupt_is_not_swallowed | KeyboardInterrupt（BaseException） | 照樣往上丟；已關閉 |
| test_discard_is_idempotent | discard() 重複呼叫；成功的 close() 之後再 discard | 都回傳 []；成功輸出不受影響 |
| test_cleanup_failure_keeps_original_error_and_frees_the_rest | ZipFile.close 失敗（已關閉後才丟錯） | 原本的 BATCH_TIMEOUT 不變，附 1 條說明；緩衝區仍關閉 |
| test_cleanup_failure_before_zip_closed_and_buffer_failure | ZipFile.close 失敗且**未關閉**，緩衝區 close 也失敗 | 原本的 RenderError 物件不變，附 2 條說明；`fp is None`、緩衝區已關閉；GC 後沒有 unraisable 例外 |
| test_success_unchanged_and_released | 成功產生 ZIP | 兩次輸出 bytes 相同；17 個成員；manifest 正確；資源已釋放 |
| test_web_timeout_during_download_then_gc | 原始重現：Web 下載途中逾時後執行 GC | 503 BATCH_TIMEOUT，只有 JSON、沒有附件；並行名額已釋放；已關閉；沒有 unraisable 例外 |
| test_web_size_limit_and_render_failure | Web 下載時容量超限、Renderer 失敗 | 422 BATCH_TOO_LARGE、500 RENDER_FAILED（HTTP 行為不變）；沒有附件；並行名額已釋放；已關閉 |
| test_web_cancelled_request | 寫 ZIP 時請求被取消（模擬用戶端中斷） | 取消當下並行名額仍被佔用、資源尚未釋放（工作仍在進行）；工作結束後並行名額釋放、ZIP 已關閉；沒有送出 200 或任何 ZIP 內容 |

## 3. 驗收結果

| 項目 | 結果 | 證據 |
|---|---|---|
| 原始重現（下載途中逾時，接著執行下一項測試，並加上 `-W error::pytest.PytestUnraisableExceptionWarning`） | 修正前 1 項失敗；修正後 2 passed，exit 0 | `../issue_f1_unclosed_zipfile/pytest_isolated_timeout_then_next.raw.bin`（修正前）、`rerun_isolated_timeout_then_next.raw.bin`（修正後） |
| F1 測試套用**修正前**的 bundle.py（只在測試程序內載入 before/ 的副本，不改 repo） | 14 failed / 2 passed。其中 6 項是 GC 後出現 `ValueError: I/O operation on closed file` 的 unraisable 例外，其他項目是沒有 discard；通過的 2 項是成員數、頁數上限，這兩項本來就不會建立 ZIP 資源 | `f1_tests_against_prefix_bundle.raw.bin`、`tools/f1_prefix_bundle_plugin.py` |
| F1 ＋ C3-A ZIP ＋ C3-B Web 測試，加上 `-W error::pytest.PytestUnraisableExceptionWarning` | 124 passed，exit 0；輸出中沒有 Unraisable 或 Exception ignored | `f1_tests_after_fix.raw.bin` |
| C3-A 三組樣本重新產生（B en 300、C zh-TW 600、A en 203） | 66 OK / 0 NG：ZIP SHA256、成員順序、每個成員的內容和 ZipInfo、manifest.json、ZIP 內的多頁 PDF、獨立多頁 PDF 全部與 C3-A 樣本相同 | `c3a_samples_compare.tsv`、`samples_regenerated/`（C3-A 原始樣本未覆蓋）、`tools/f1_c3a_samples_compare.py` |
| C3-A 原有測試（可重現、容量、逾時邊界等） | test_bundle_zip.py 36 項全部保留並通過；Full Regression 見 `../regression/` | `../regression/regression_summary.txt` |

ZIP SHA256（修正前後相同）：
- B en 300：0c75c404d059ab15b16b04ea7d350f03dd8847de0b12d23051071f907f05fbb7
- C zh-TW 600：44c6ac5c6633c3ca34f66dfc65bdb3dc0d35a3c081fabd151145d2f7797ad2f9
- A en 203：e9f50e4e97c9323e70319cfbcf2388d07cbfcd561eac4b89ec41d82879d008a9

## 4. 結論

F1 修正完成。成功路徑的輸出逐 byte 不變；所有失敗路徑都會立即關閉 ZipFile 和緩衝區，原本的錯誤和 HTTP 行為不變，GC 後也不再出現 PytestUnraisableExceptionWarning。
