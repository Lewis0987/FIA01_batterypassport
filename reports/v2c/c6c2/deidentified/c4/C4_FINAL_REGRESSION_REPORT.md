> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c4/C4_FINAL_REGRESSION_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：18566 bytes，SHA256 `cf20e3ae491c1f9ca04be3d5def2d33d09e85c3a0db872e8cb2068b6f67d44bd`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c4.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 3 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C4 — 最終完整 Regression 報告

- 日期：2026-11-30（12:00～12:15）
- 基準：`feature/v2-demo` @ `cb1bcbc`。HEAD、分支、refs、local config 在執行前後都不變，Index 沒有暫存。
- 範圍：只做最終測試、版本完整性、輸出一致性、歷史證據、文件一致性盤點、Git 變更盤點，並新增證據。
- 沒有執行：
  - 修改產品程式、既有測試、既有文件、正式產品資料。
  - 安裝套件、啟動 Web Server 或瀏覽器、印表機操作、大量筆數壓力測試。
  - 修改或刪除歷史證據、修改 Git 設定、任何 Git 寫入、C5／C6。
- 所有新證據都用 `xb` 模式寫入 `reports/v2c/c4/`，沒有覆蓋任何檔案。

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| 執行前檢查 | 全部 OK（run 2）。try1 有 2 項工具錯誤，見第 9 節 | precheck/precheck.txt |
| V1 | 199 passed，exit 0 | regression/pytest_v1.* |
| V2 | 372 passed，exit 0 | regression/pytest_v2.* |
| Labelgen | 904 passed，exit 0 | regression/pytest_labelgen.* |
| Full Regression | 1475 passed，exit 0 | regression/pytest_all.* |
| Full（Unraisable 視為錯誤） | 1475 passed，exit 0，ID 和 Full 相同 | regression/pytest_all_strict_unraisable.* |
| 測試 ID | 四組都和已驗收的 C3 Runtime Fix 基準完全相同（無缺少、無新增）；collect-only 1475 個也相同 | regression/regression_summary.txt、precheck/test_ids_collected.txt |
| 0 FAIL／0 SKIP／0 ERROR | 全部 OK | 同上 |
| Warning | 只有既有的 StarletteDeprecationWarning（每次 1 個），類型和基準相同；沒有 PytestUnraisableExceptionWarning 或 "Exception ignored" | 同上 |
| Warning filter | pytest.ini 沒有 filterwarnings／-W；只有嚴格模式傳入 `-W error::pytest.PytestUnraisableExceptionWarning`，這個選項會讓問題變成錯誤，不會隱藏任何東西 | precheck/precheck.txt |
| pip check | No broken requirements found，exit 0 | regression/pip_check.raw.bin |
| 已修正缺陷 | 5 組共 37 項，一般模式和嚴格模式都 PASS，且和 Full 結果一致（run 2；run 1 有工具錯誤，見第 9 節） | regression_defects/defects_summary.txt |
| 版本隔離 | V1／V2-B 程式與資料、共用 QR Generator 都不變；labelgen 56 個檔案等於已驗收狀態 | precheck/precheck.txt、integrity_after.txt |
| 輸出一致性 | B 16 組、A／C 96 檔、C2 單筆、C3-A 批量，全部逐 byte 一致（1 項計數 NG 屬於工具預期值錯誤，見第 9 節） | outputs/outputs_compare.tsv、outputs_note_c2_count.txt |
| 歷史證據 | 12 個階段 2,547 個檔案都和 SHA256SUMS 相符；29 個 ZIP 完整；外部備份 2 份可讀取且一致（run 2：54 OK／0 NG） | history_integrity_run2.tsv |
| 文件一致性 | 22 項建議（README 8 項、labelgen/docs 13 項、requirements-dev 1 項）；依授權未修改 | docs_consistency.md |
| Git 盤點 | 2,999 個項目已全部分類；沒有非預期的 V1／V2-B 變更、暫存檔或密鑰 | git_files.tsv、git_summary.txt |
| 執行後完整性 | 全部 OK | integrity_after.txt |

## 2. 執行前檢查（precheck/）

- Repository：`<專案根目錄>`
- Branch：`feature/v2-demo`；HEAD：`cb1bcbcc71f6…`；refs 和 local config 等於 C3 Runtime Fix 驗收後的狀態。
- Index：沒有暫存。
- 已追蹤的變更只有 `.gitattributes`、`pytest.ini`、`requirements.txt`，SHA256 和已驗收狀態相同。
- 受保護檔案 2204 個不變（v1、v2、tools、output、reports（v2c 除外）、根目錄檔案）。
- labelgen/：56 個檔案等於 C3-C 狀態加上 N1 修正（app 20、web 9、tests 20、docs 6、`__init__.py`）。
- 正式產品資料：`v2/data/products.json` 為 `c3dcf2a4…`；V1 資料不變；`tools/gen_qr.py` 為 `590953e4…`，不變。
- Python 3.14.7（.venv）；pip freeze 和 requirements.txt、requirements-dev.txt、requirements-lock.txt 的固定版本全部相符。
- Port 與程序：
  - 8001、8002 正在 Listen（PID 56712、64436），10:46 由另一個 powershell.exe 啟動，應是使用者人工驗收用的 Server。
  - 我在 C3 Runtime Fix 啟動的 Server 已於 10:41 停止並確認無殘留（`c3_runtime_fix/server/stop_log.txt`）。
  - C4 沒有啟動也沒有停止任何程序。所有測試都用 TestClient，沒有任何測試綁定實際 Port，所以判定不影響驗收，未 STOP。
  - 執行前後的程序清單相同：precheck/ports_processes_before.txt、ports_processes_after.txt。
- 執行前沒有正在執行的 pytest。basetemp 放在 repo 外的 session 暫存目錄，執行前已確認上層目錄存在。

## 3. Full Regression（regression/）

| 執行 | 結果 | 時間 |
|---|---|---|
| pytest_labelgen | 904 passed, 1 warning | 116.9 s |
| pytest_v1 | 199 passed, 1 warning | 1.8 s |
| pytest_v2 | 372 passed, 1 warning | 3.7 s |
| pytest_all | 1475 passed, 1 warning | 122.8 s |
| pytest_all_strict_unraisable | 1475 passed, 1 warning | 126.9 s |

- 唯一的 Warning 是 `fastapi/testclient.py:1: StarletteDeprecationWarning`，和基準相同，維持原判定。
- Full 的 ID 等於 labelgen、V1、V2 三組 ID 的聯集（904 + 199 + 372）。
- 原始輸出存為 `.raw.bin`，另附 LF 版 `.txt` 方便閱讀。

## 4. 已修正缺陷回歸（regression_defects/，run 2）

| 缺陷 | 測試 | 一般／嚴格 | Full 中也 PASS |
|---|---|---|---|
| C2 F1 Favicon 404 | test_f1_favicon_is_inline_data_url_allowed_by_csp、test_index_page（2） | PASS／PASS | 是 |
| C2 F2 複製按鈕文字 | test_f2_*（3） | PASS／PASS | 是 |
| C2 F3 409 預覽失效提示（含 O1） | test_f3_*、test_o1_*（8） | PASS／PASS | 是 |
| C3-B F1 Unclosed ZipFile | test_bundle_f1_cleanup.py（16） | PASS／PASS | 是 |
| C3 Runtime N1 列印提示及文件 | test_web_c3_n1.py（8） | PASS／PASS | 是 |

- 已修正的功能沒有重新設計。
- 四項 PDF 渲染 NG 維持 MEASUREMENT LIMITATION。原始 NG、±0.3 mm 門檻及補充驗證都保留在 `c3_runtime/`、`c3_runtime_fix/measure/`，未變動（SHA256SUMS 相符）。

## 5. 版本隔離及輸出回歸（outputs/）

| 範圍 | 比對方式 | 結果 |
|---|---|---|
| V1／V2-B 程式及產品資料 | 受保護檔案 SHA256；`git status` 中 v1/、v2/、tools/ 沒有任何項目 | 不變 |
| 共用 QR Generator | `tools/gen_qr.py` SHA256；C2 的 39 個 QR PNG 等於 gen_qr 的輸出；4 組瀏覽器流程的 QR PNG／SVG 和當時下載的檔案相同 | 不變 |
| V2-C labelgen 架構 | 56 個檔案的 SHA256 等於已驗收狀態 | 不變 |
| B 版型 16 組 | PNG、SVG 等於 `c1b/samples`；最佳化 PDF 等於 `c1b_optimization/samples`；LabelLayout repr、describe、文字行、QR URL／版本／矩陣等於 `c1ac/b_regression/b_baseline_after.json` | 64/64 OK |
| A／C 96 檔 | 逐檔和 `c1ac/samples` 比較 bytes，也和 SAMPLES.tsv 的 SHA256 及大小比較 | 96/96 OK（另 1 項計數 OK） |
| C2 單筆預覽及下載（TestClient） | 39 個 C2 情境：預覽 png_sha256 等於 `c2/consistency.tsv`；PNG／SVG／PDF 下載等於核心 Renderer；下載的 PNG 等於預覽；QR PNG 等於 gen_qr | 39/39 OK（計數檢查 1 項 NG 屬工具錯誤，見第 9 節） |
| C2 Runtime Fix 瀏覽器紀錄 | 44 個預覽的 sha256 等於紀錄；4 組流程 × 5 種格式（png、svg、pdf、qr-png、qr-svg）的 20 個檔案，分別等於 Chrome 和 Edge 當時下載的 40 個檔案 | 85/85 OK |
| C3-A 三組批量 ZIP | ZIP SHA256、17 個成員的名稱與順序、每個成員的 bytes 及 ZipInfo、manifest.json | 全部相同 |
| 三組五頁 PDF | 單獨的 PDF 等於 C3-A 樣本，也等於 ZIP 內的成員；每份 5 頁 | 全部相同 |
| Web 批量 API | `/api/batch/download` 的 zip 和 multipage-pdf 等於 C3-A 樣本 | 6/6 OK |

- 重新產生的 176 個檔案存放在 `outputs/{b16,ac,c2_single,c3a}/`，清單在 `outputs/REGENERATED_SHA256.txt`。
- 原始樣本只讀取，沒有覆蓋。
- 重新產生的 C3-A ZIP SHA256：
  - B `0c75c404…`
  - C `44c6ac5c…`
  - A `e9f50e4e…`
  - 和 C3-A 的紀錄相同。

## 6. 歷史證據及外部備份（history_integrity_run2.tsv）

| 階段 | 檔案數 | 結果 |
|---|---|---|
| C0 | 24 | OK |
| C1-B | 73 | OK |
| PDF Optimization | 52 | OK |
| C1-AC | 180 | OK |
| C2 | 24 | OK |
| C2 Runtime | 315 | OK |
| C2 Runtime Fix | 317 | OK |
| C3-A | 37 | OK |
| C3-B（含 F1 修正、issue 紀錄） | 64 | OK |
| C3-C | 45 | OK |
| C3 Runtime | 880 | OK |
| C3 Runtime Fix | 536 | OK |

- 每個階段的檔案都和 SHA256SUMS 相符，沒有多出或缺少的檔案。
- 各階段 SHA256SUMS.txt 本身的 SHA256 也記錄在表中，供 C6 使用。
- ZIP：
  - reports/v2c 中 29 個歷史 ZIP 的 testzip 都沒有錯誤，SHA256 等於各階段清單。
  - C3-A 三個樣本 ZIP 等於已驗收的 SHA256。
  - V2-A 的 `a0fix_worktree_before.zip` 有 259 個成員，等於 HEAD 中的 blob。
- 外部備份 `<外部備份目錄>\`（只讀取）：
  - `FIA01_V2A_original_CRLF_evidence_70files_HEAD-5f88987.zip`：SHA256 `0c143385…` 等於 .sha256；testzip 正常；MANIFEST 的 70 筆都存在且一致；內部和外部的 MANIFEST 相同。
  - `FIA01_V2C_C1B_original_samples_HEAD-cb1bcbc.zip`：SHA256 `7fdd4445…` 等於 .sha256；51 個成員；MANIFEST 的 50 筆一致；成員和 repo 中的 C1-B 原始樣本仍然逐 byte 相同。
  - 兩份 BACKUP_VERIFICATION 紀錄都可讀取。

## 7. 文件一致性盤點（docs_consistency.md）

- 依授權只做盤點，沒有修改任何文件。
- 主要發現：
  - README.md 從 af6fcd7 之後沒有更新：沒有 V2-C／labelgen；V2 仍寫「骨架」「NOT STARTED」；測試數仍為 211／410；testpaths 和 requirements 描述過期（D1～D8）。
  - DESIGN.md：
    - 階段表仍寫 C3-A「待驗收」、C3-B／C3-C「未開始」（D9）。
    - §10.8 寫「CSRF token／Referer」，但實作是 Origin＋Sec-Fetch-Site（D10）。
    - §11 的 .gitattributes 描述過期（D11）。
    - PDF 寫成 Pillow（D12）。
  - RENDERING.md:93、103 的「留待 C5」已被 C2／C3 Runtime 的實際渲染取代（D14）。
  - WEB.md:255 把 C3 Runtime 列為範圍外（D15）；另有幾項標頭、錯誤碼和用語的小缺漏（D16～D20）。
  - requirements-dev.txt 重複列出 pillow（D21）；PRINT.md 沒有寫明 Ctrl+P 的驗證方式（D22）。
- 沒有發現會導致錯誤操作的安全設定或資源上限描述錯誤。
- 沒有任何文件把未驗證項目寫成已驗證。
- O2 沒有寫進任何文件，建議 C6 時補充。
- 方法：由唯讀子代理先比對，我再親自讀取文件和程式碼抽查標 ✔ 的 16 項，並更正了子代理引用的錯誤行號。

## 8. Git 變更盤點（git_files.tsv、git_summary.txt；只用唯讀查詢）

盤點時 `git status -uall` 有 2,999 個項目：3 個已追蹤的修改、2,996 個未追蹤檔案，沒有暫存。

| 分類 | 檔案數 | 容量 | 說明 |
|---|---|---|---|
| 新增核心程式（labelgen/app、labelgen/__init__.py） | 21 | 0.09 MiB | 對 Git 而言全部是新檔。V2-C 過程中經授權修改過的核心：templates／fields／layout（C1-AC）、render_pdf（PDF 最佳化）、bundle（C3-B F1） |
| 修改核心程式（已追蹤的 V1／V2 程式） | 0 | — | 無 |
| Web 程式及資源（labelgen/web） | 9 | 0.10 MiB | app、service、models、i18n、`__main__`、index.html、app.js、app.css |
| 新增測試（labelgen/tests） | 18 | 0.14 MiB | 含 conftest.py、output_check.py |
| 含已授權修改的既有測試 | 2 | 0.05 MiB | test_web_c2.py（C2 F1 的 test_index_page 清單）、test_web_c3b.py（C3-C 的 2 行「沒有列印」斷言）；對 Git 而言也是新檔 |
| 套件及 pytest 設定 | 2 | <0.01 MiB | requirements.txt（+pillow）、pytest.ini（+labelgen/tests） |
| .gitattributes | 1 | <0.01 MiB | V2-C 的 3 條規則 |
| 文件（labelgen/docs） | 6 | 0.06 MiB | DESIGN、RENDERING、TEMPLATES_AC、WEB、BATCH、PRINT |
| 各階段驗收證據（c0～c3_runtime_fix） | 2,559 | 237.46 MiB | 最大的是 c3_runtime 81.3 MiB、c3_runtime_fix 43.3 MiB、c1b 43.1 MiB |
| C4 證據（盤點當下） | 228 | 8.70 MiB | 本階段 |
| 其他未追蹤：reports/v2/data/final_post_commit/ | 153 | 1.74 MiB | V2-B 結案時決定暫不提交、保留原位 |

- 每個檔案的狀態、分類、大小、SHA256、CR 數量及各種命中次數都在 `git_files.tsv`。
- 特別確認：
  - **非預期的 V1／V2-B 變更：** 無。v1/、v2/、tools/ 沒有任何項目；受保護檔案 2204 個不變。
  - **不應提交的暫存資料：**
    - 未追蹤檔案中沒有 *.tmp、*.bak、~、Thumbs.db 等暫存檔。
    - `.gitignore` 已排除 .venv（3,252 個檔案）、`__pycache__`／*.pyc（83 個）和 output/（14 個）。
    - 證據中有一些工具重試的 try* 資料夾，約 822 個檔案、75.4 MiB（依路徑規則估算）。它們已列入各階段 SHA256SUMS，作為證據保留；是否提交由 C6 決定。
  - **本機路徑與敏感資訊：**
    - 222 個證據檔含本機路徑（例如 pytest 輸出中的 `<專案上層目錄>\…`、`<使用者目錄>\…`），154 個含使用者名稱 <使用者>。全部在證據或 final_post_commit 中，程式、測試、文件沒有。
    - 使用者的私人 email：0 個檔案（只計數，沒有寫出內容）。
    - 密鑰格式（private key、sk-、ghp_、AKIA、password=、api_key=）：0 個。
    - email 格式的命中主要是 `user@pp.etica.tw`、`pass@pp.etica.tw`。它們來自已提交的 V1／V2 測試參數 `v1/tests/test_qr.py:153`、`v2/tests/test_qr.py:153` 的 `"http://user:pass@pp.etica.tw"`（拒絕含帳密 URL 的測試用假值），出現在 pytest 輸出的測試 ID 中，不是真實帳密。其他命中是 `@pytest.mark` 及二進位雜訊。
    - 公司網域出現在已提交的測試中，是否在意由 C6 決定。
  - **大型檔案：** 15 個 ≥1 MiB，共 38.8 MiB，全部是 C1-B 原始的 ASCIIHex PDF 樣本（600 DPI 那份 8.6 MiB，其餘各 2.16 MiB）。這些樣本已備份到 repo 外，最佳化後的 PDF 在 c1b_optimization。
  - **重複證據：** 432 組、1,644 個檔案內容相同，額外副本共 91.3 MiB。主要是 C3 Runtime／Fix 中 Chrome、Edge 多次重試下載的同一批 ZIP／PDF 和渲染截圖。
- 依授權只盤點，沒有決定刪除、移動或提交範圍；Commit 分組留待 C6。

## 9. 工具錯誤與重跑（原始輸出全部保留）

| 項目 | 原因 | 處理 |
|---|---|---|
| precheck try1：2 NG | ① `git status` 第一行的前導空白被 strip，`" M"` 變成 `"M"`，被誤判為異常；② 測試 ID 含空白時被 `\S+` 截斷 | 原始輸出和當時的工具在 `try1_precheck/`；修正後 run 2 全部 OK |
| 缺陷專項 run 1：C3-B F1、N1 各 0 項 | pytest 的 `-k` 會套用到命令列上所有路徑，所以給 test_web_c2.py 用的條件把另外兩個檔案全部排除（13 passed、123 deselected） | run 1 保留在 `regression/pytest_fixed_defects*`；改成每組各自執行的 `regression_defects/`，全部 OK。Full／嚴格模式不受影響 |
| 輸出比對：C2 計數 1 NG | 預期值寫成 53（consistency.tsv 的行數，包含 stale probe 等非情境列），實際情境數就是 39 | 39 個情境全部 OK；說明在 `outputs_note_c2_count.txt`，未重跑 |
| 歷史證據 run 1：6 NG | ZIP 掃描把 C4 剛重新產生的 6 個 ZIP（不在任何歷史清單）也算進去 | run 1 保留為 `history_integrity.tsv`，當時的工具在 `try1_history/`；run 2 排除 c4 後 54 OK／0 NG |
| Git 盤點第 1 次 | 解析帶引號的路徑時發生 UnicodeDecodeError，失敗時還沒寫出任何檔案 | 改用 `git status -z`。修改時 heredoc 把 `\0` 寫成 null byte，再以 Python 換回字面的 `\0` 後重跑 |
| 說明檔第 1 次 | Git Bash 的 `/tmp` 路徑 Python 讀不到，產生了 0 byte 的 outputs_note_c2_count.txt | 這是 C4 數秒前自己產生的空檔，刪除後用 Write 重新寫入 |

## 10. 已知限制（維持，不改判 PASS）

| 項目 | 狀態 |
|---|---|
| 實體印表機列印 | PENDING |
| 手機掃描實體標籤 | PENDING |
| 真實 60 秒逾時 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| 記憶體峰值 | NOT TESTED |
| Ctrl+P 實際按鍵 | 以等效方式驗證 |
| O2 中文詳細技術錯誤翻譯 | DEFERRED |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION（原始 NG、門檻、補充驗證都保留） |
| 五份來源不明的 PDF | 不納入正式驗收 |
| 大量筆數壓力測試 | 未執行（不在授權範圍） |

## 11. 證據清單

| 路徑 | 內容 |
|---|---|
| C4_FINAL_REGRESSION_REPORT.md | 本報告 |
| state_before.json、state_after.json、integrity_after.txt | 執行前後的受保護狀態及比對結果 |
| precheck/ | precheck.txt、pip_freeze.raw.bin、collect_only.raw.bin、test_ids_collected.txt、ports_processes_before.txt、ports_processes_after.txt |
| try1_precheck/、try1_history/ | 工具錯誤當次的原始輸出與當時的工具 |
| regression/ | 7 次 pytest 的原始輸出（.raw.bin）和 LF 版（.txt）、pip_check.raw.bin、regression_summary.txt |
| regression_defects/ | 5 組 × 2 種模式的原始輸出、defects_summary.txt |
| outputs/ | 176 個重新產生的檔案、outputs_compare.tsv、REGENERATED_SHA256.txt |
| outputs_note_c2_count.txt | C2 計數 NG 的說明 |
| history_integrity.tsv（run 1）、history_integrity_run2.tsv | 歷史證據及外部備份 |
| docs_consistency.md | 文件一致性盤點 |
| git_files.tsv、git_summary.txt | Git 變更分類、容量、SHA256 |
| tools/ | c0_state.py（複製自 c0）、c4_precheck、c4_pytest、c4_defects、c4_outputs、c4_history、c4_git_inventory、c4_final |
| SHA256SUMS.txt、FILES.txt | 本目錄所有檔案的 SHA256 和清單 |

## 12. 結論

- C4 最終 Regression 的實質結果全部通過：
  - 1475／1475 PASS，嚴格模式同樣通過，測試 ID 和基準完全相同，沒有新增 Warning 類型。
  - 已修正的缺陷 37 項 PASS。
  - 所有既有輸出逐 byte 一致；版本隔離正常；歷史證據和外部備份完整。
- 執行過程中的 NG 都是 C4 工具本身的錯誤（第 9 節），沒有任何 FAIL、輸出差異或版本隔離問題。
- 文件有 22 項過期或不一致的建議，已列出位置、問題和建議文字，沒有修改，等待 C6 處理。
- 依授權在此 STOP，等待使用者確認後再授權 C5。
