# FIA01 V2-C C3-B — Web 批量 UI／API 驗收報告

- 日期：2026-11-29；基準：feature/v2-demo @ cb1bcbc（HEAD、分支、refs、Git config 都未變；未 add 或 commit）
- 範圍：C3-B Web 批量 UI／API，以及授權的 C3-B F1 核心修正（bundle.py）。
- 驗證方式：只用 TestClient。沒有啟動 Server 或瀏覽器，沒有安裝套件，沒有操作印表機。
- **結論：自動化驗收全部 OK**（Full Regression 1411 passed，0 FAIL／SKIP，exit 0，沒有新增 Warning 類型，pip check 正常）。
- 尚未驗證：實際瀏覽器畫面和操作（C3 Runtime），需要另外授權。

## 1. 修改與新增檔案

完整清單和 SHA256 見 `changed_files.tsv`；Web 和文件的差異見 `changes_modified.diff`，bundle.py 的差異見 `fix_f1_unclosed_zipfile/bundle_py.diff`。修改前的備份在 `before/`（9 個）和 `fix_f1_unclosed_zipfile/before/`。

| 檔案 | 類型 | 新增／刪除行數 |
|---|---|---|
| labelgen/web/models.py | 修改 | +38 / −0 |
| labelgen/web/service.py | 修改 | +113 / −4 |
| labelgen/web/app.py | 修改 | +100 / −14（`error_response()` 從 `run()` 抽出，單筆行為不變） |
| labelgen/web/i18n.py | 修改 | +38 / −0 |
| labelgen/web/templates/index.html | 修改 | +75 / −0 |
| labelgen/web/static/app.js | 修改 | +291 / −7 |
| labelgen/web/static/app.css | 修改 | +23 / −0 |
| labelgen/docs/WEB.md、BATCH.md | 修改 | +79 / −8、+20 / −2 |
| labelgen/app/bundle.py | 修改（C3-B F1，另外授權） | +40 / −1 |
| labelgen/tests/test_web_c3b.py | 新增 | 72 項 |
| labelgen/tests/test_bundle_f1_cleanup.py | 新增 | 16 項 |

**完整性檢查**（`integrity_after.txt`，38 OK／0 NG）：
- 受保護範圍沒有任何變更：V1、V2、tools、output、reports（v2c 以外）、根目錄檔案、Git，共 2,204 個檔案。
- C3-A 的其他檔案都沒有變更，包括 batch.py、config.py、errors.py、render_pdf.py 和 C3-A 的測試。
- labelgen/app 中 C2 時期的其他 15 個檔案沒有變更：版型、Layout、QR、PNG／SVG Renderer 等。
- 修改前的備份確實是已驗收的狀態：models.py、app.css 和 C2 FILES.txt 相同；6 個 F1–F3 檔案等於「c2_runtime_fix/before 套用已驗收的 changes_final.diff」的結果。
- C0～C3-A 的證據都和各自的 SHA256SUMS 相符。
- products.json 的 SHA256 沒有改變。
- `git status` 的新增項目只在 `labelgen/tests/` 和 `reports/v2c/c3b/` 底下。

## 2. C3-B F1 — Unclosed ZipFile

詳見 `fix_f1_unclosed_zipfile/FIX_REPORT.md`。

- **問題：** `build_zip()` 中途失敗時沒有關閉 ZipFile。在 Web 路徑上，GC 的回收順序可能讓 `ZipFile.__del__` 出現「I/O operation on closed file」，產生新的 Warning 類型 PytestUnraisableExceptionWarning。原始重現在 `issue_f1_unclosed_zipfile/`，保留未修改。
- **修正：**
  - 新增 `_ZipWriter.discard()`：先關閉 ZipFile 再關閉緩衝區，可重複呼叫，本身不丟例外。
  - `build_zip()` 遇到任何例外時，先呼叫 `discard()`，再把原本的例外丟出；清理失敗只用 `add_note` 附加說明。
- **專項測試 16 項：** 逾時、容量、最後容量檢查、成員數、頁數、Renderer、ZIP 寫入、中央目錄、KeyboardInterrupt、重複 discard、兩種清理失敗、成功輸出，以及 Web 的逾時、容量、Renderer 和請求被取消。
  - 修正後全部通過。
  - 套用修正前的 bundle.py 時，14 項失敗；其中 6 項就是原本的 unraisable `ValueError`。
- **C3-A 輸出一致：** 三組樣本重新產生後比對 66 項，全部和 C3-A 原始樣本逐 byte 相同（ZIP、成員、manifest、多頁 PDF）。

## 3. Web 批量驗收證據（`evidence/`，工具 `tools/c3b_evidence.py`）

| 檔案 | 結果 | 內容 |
|---|---|---|
| web_vs_core.tsv | 42 OK / 0 NG | 3 種設定（B en 300、C zh-TW 600、A en 203）× 5 筆。<br>預覽 PNG 等於 `render(layout, "png")`，`png_sha256` 欄位正確，順序和請求相同。<br>ZIP 下載等於 `build_zip`，也等於 C3-A 樣本。<br>多頁 PDF 下載等於 `build_multipage_pdf`，也等於 C3-A 樣本。<br>同一個識別碼下改用 4 種不同的格式組合下載，每次都等於對應選項的 `build_zip` 輸出。 |
| token_binding.tsv | 16 OK / 0 NG | 減少產品、增加產品、改變順序、版型、DPI、語言、BASE_URL、欄位、show_na：都回 409 settings_changed。<br>識別碼有效時，修改前端送來的 data_sha256 不影響下載。<br>偽造的識別碼回 409；偽造識別碼加上修改 data_sha256 也被拒絕。<br>包裝選項（格式、是否加入多頁 PDF、獨立 PDF）不需要重新預覽。<br>重新啟動後回 409 preview_expired。 |
| limits_and_errors.tsv | 11 OK / 0 NG | 空清單、重複回 400；51 筆回 422 BATCH_TOO_LARGE。<br>50 筆的請求 3,152 bytes，在 16 KiB 以內；批量超過 16 KiB 回 413；單筆 9 KiB 回 413（維持 8 KiB）。<br>BATCH_FAILED 列出全部 3 筆的狀態，沒有識別碼和圖片。<br>第二個批量回 429 BATCH_BUSY；批量執行時單筆預覽不受影響；批量結束後名額釋放。<br>下載途中逾時回 503，只有 JSON。 |
| security.tsv | 8 OK / 0 NG | 下載標頭：CSP `default-src 'none'; sandbox`、no-store、nosniff、attachment。<br>單筆和批量的識別碼不能互用（兩個方向都回 409）。<br>兩個批量路由都會拒絕：沒有 Origin、錯誤的 Host、text/plain、GET。<br>未知欄位（路徑）和 S/N 路徑穿越都回 400。<br>頁面、app.js、app.css 都沒有列印功能。 |
| batch_failed_example.json | — | 實際的 422 BATCH_FAILED 回應（zh-TW） |
| web_samples/ | — | 透過 Web API 下載的 3 個 ZIP 和 3 個多頁 PDF |

## 4. 自動化測試（`labelgen/tests/test_web_c3b.py`，72 項）

- **meta 與介面：** meta 的批量資訊；index 的模式切換和批量區塊，沒有新增 src／href，沒有列印功能；app.js 的序號、模式和失效檢查。
- **預覽：** 等於核心輸出（A／B／C × 語言 × DPI，12 組）；N/A、NONE、零值。
- **下載與識別碼：**
  - ZIP 和多頁 PDF 等於核心輸出；包裝選項不綁定識別碼；無效的包裝選項會被拒絕。
  - 10 種會讓識別碼失效的變更；單筆和批量隔離。
  - 資料更新（用 repo 外的暫存 fixture，加上 O1）；重新啟動、偽造識別碼；256 筆紀錄上限。
- **失敗回應：** BATCH_FAILED 每筆列出；缺字和資料錯誤不洩漏路徑；QR 太密、BASE_URL 無效。
- **上限：** 50／51 筆；空清單、重複、無效項目；嚴格的 Model。
- **請求大小：** 依路由的 body 上限；50 筆長識別碼仍在 16 KiB 以內。
- **並行：** BUSY；工作進行中名額保持佔用；逾時、失敗、程式錯誤後都會釋放名額；下載途中逾時。
- **路由與檔案安全：** 路由防護、路徑穿越、不寫入磁碟。

**異常和取消時的資源釋放：**
- 背景工作在執行緒結束時才釋放並行名額，ZIP 資源在失敗時立即關閉。
- 已用測試確認：test_slot_* 和 test_web_cancelled_request。後者在請求被取消時，名額和 ZIP 資源會等到工作實際結束才釋放，而且不會送出任何檔案。

## 5. Full Regression（`regression/`，工具 `tools/c3b_pytest.py`）

| 範圍 | 結果 | 基準（C3-A） |
|---|---|---|
| labelgen | 840 passed | 752 ＋ 88 新增 |
| V1 | 199 passed | 199 |
| V2 | 372 passed | 372 |
| Full | **1411 passed**，exit 0，0 failed／error／skipped／xfail／xpass | 1323 ＋ 72 ＋ 16 |
| Full（`-W error::pytest.PytestUnraisableExceptionWarning`） | 1411 passed，測試 ID 和一般 Full 相同 | — |

- 原有的測試 ID 全部保留（缺少 0 個）；新增的 88 項全部在兩個 C3-B 測試檔中。
- Warning 類型只有 StarletteDeprecationWarning，和基準相同。所有輸出中都沒有 Unraisable 或 Exception ignored。
- pip check：No broken requirements found。
- pytest 的 basetemp 放在 repo 外的暫存目錄（執行前已確認上層目錄存在）。

## 6. 和修改前規劃（PLAN_files_and_impact.md）不同的地方

PLAN 是修改前寫的，保留原文不改。實作和它不同的地方如下：

1. **預覽圖格式：** PLAN 寫預覽圖使用 Blob URL，實作使用 data URL。
   - 原因：既有 CSP 的 img-src 只允許 'self' 和 data:，C3-B 不修改 CSP。
   - 記憶體控制改用：每次顯示 10 張、`loading="lazy"`、放進 `<img>` 後丟棄回應中的 data URL 副本、失效或切換時移除舊的 `<img>`。
2. **批量金鑰標籤：** PLAN 寫 `"fia01-batch-token-v1"`，實作為 `"fia01-labelgen-batch-token-v1"`（WEB.md 記錄的是實際值）。
3. **新增 C3-A 核心修改：** PLAN 原本寫「不修改 labelgen/app」；之後發現 C3-B F1，經授權修改了 bundle.py（第 2 節）。

## 7. 證據索引

- `PLAN_files_and_impact.md`：修改前規劃。
- `state_before.json`／`state_after.json`／`integrity_after.txt`：受保護範圍與 labelgen 的完整性。
- `before/`：9 個 Web 和文件檔案修改前的備份。
- `changed_files.tsv`、`changes_modified.diff`：修改清單和差異。
- `issue_f1_unclosed_zipfile/`：F1 原始問題與重現，未修改。
- `fix_f1_unclosed_zipfile/`：F1 修正前後的 bundle.py、SHA256、差異、重現、專項測試、修正前的對照、C3-A 樣本比對（含重新產生的樣本）。
- `evidence/`：Web 批量驗收結果。
- `regression/`：Full Regression 和 pip check 的原始輸出（.raw.bin），LF 版本為 .txt。
- `tools/`：c3b_pytest.py、c3b_evidence.py、c3b_state.py、c3b_changes.py。
- `FILES.txt`、`SHA256SUMS.txt`：本目錄所有檔案的清單和 SHA256。

## 8. 未執行（未授權）

C3-C 列印功能、C3 Runtime（實際 Server 或瀏覽器）、C4～C6、大量筆數壓力測試、安裝套件、印表機、正式產品資料、Git Config／.gitattributes／.gitignore、Git add／commit／push／merge／reset／分支切換。
