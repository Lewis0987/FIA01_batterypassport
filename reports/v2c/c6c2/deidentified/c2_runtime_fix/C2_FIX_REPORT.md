> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c2_runtime_fix/C2_FIX_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：11955 bytes，SHA256 `b6d6f935b23a01134699c69edf1c9eab850deefe7f6ff068318a92a5ab0e4a42`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c2_runtime_fix.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C2 — F1～F3 修正與 Runtime 復測報告

- 日期：2026-11-29（11:10～11:45）
- 基準：`feature/v2-demo` @ `cb1bcbc`；HEAD、分支、refs、local config 不變
- 範圍：F1～F3 的最小修正、新增測試、WEB.md 說明、Full Regression，以及實際 Server 和 Chrome／Edge 復測
- 未執行：
  - 修改 labelgen/app（Layout、QR、Renderer、版型、PDF）、產品資料、V1、V2、Git 設定。
  - 安裝套件、Git 寫入、Firewall、LAN／WAN、印表機、C3～C6。

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| F1 favicon | 已修正：Chrome／Edge 的 favicon 請求都是 0，沒有 CSP 違規，CSP 未改變 | browser/*_fix1/*/results.json、f3/*/checks.tsv |
| F2 複製按鈕 | 已修正：英文 Copy、中文「複製」；HTML 沒有 `built-in method` 或記憶體位址；剪貼簿功能正常 | f3/*/checks.tsv、browser/*_fix1/func/checks.tsv、screenshots |
| F3 409 提示 | 已修正：重啟 → preview_expired、資料更新 → data_changed、設定不同 → settings_changed；重新預覽後提示持續顯示（確認 5 秒和 15 秒後仍在），再按一次下載才取得檔案 | f3/、http/http_f3.tsv |
| 新增測試 | 12 項（test_web_c2.py） | regression_run2/ |
| Full Regression | labelgen 653 = 641 + 12；V1 199；V2 372；Full 1224 = 1212 + 12；0 FAIL／SKIP；exit 0；Warning 類型不變；pip check 正常 | regression_run2/regression_summary.txt |
| F3 瀏覽器復測 | Chrome try2 25/25、Edge try2 25/25（try1 的 2 項 NG 是工具問題，見第 6 節） | f3/ |
| F3 HTTP 復測 | 14/14 OK（含實際重啟） | http/http_f3.tsv |
| 相鄰功能回歸（HTTP） | 150 OK、3 NG（和 C2 Runtime 相同的 3 項已知工具 NG／O1）；一致性 42/42 | http_regress/ |
| 相鄰功能回歸（瀏覽器） | 功能各 57/58、RWD 各 50/51；唯一的 NG 是 Console 中刻意觸發的 4xx（favicon 404 已消失） | browser/ |
| 瀏覽器輸出一致性 | 84/84（40 個下載檔）＋ F3 下載 6/6，都和核心 Renderer 逐 byte 相同 | browser_consistency.tsv、f3/f3_downloads_consistency.tsv |
| 驗收後完整性 | 全部 OK | integrity_after.txt |

## 2. 修改內容（changes_final.diff；原檔在 before/*.bin）

修改前的檔案和影響範圍列在 PLAN_files_and_impact.md。

| 檔案 | 修改 |
|---|---|
| labelgen/web/templates/index.html | F1：`<link rel="icon" href="data:,">`。F2：`{{ t["copy"] }}`。F3：`<p id="notice" class="badge" role="status" aria-live="polite" hidden>`（沿用既有 badge 樣式，不改 CSS） |
| labelgen/web/static/app.js | F3：收到 409 → `hideNotice`、標記待顯示提示、`changed({keepNotice: true})`（立即失效、停用下載、重新預覽）。重新預覽成功 → 顯示提示；失敗 → 清除提示並顯示實際錯誤。操作人員變更設定（`changed(event)`）或成功下載 → 清除提示。不自動重新下載；seq 和設定比對的競態防護不變 |
| labelgen/web/i18n.py | UI 加 `preview_refreshed`（中英文，使用指定文字）；ERRORS 加 `PREVIEW_STALE_EXPIRED`（中英文） |
| labelgen/web/service.py | 記錄本程序簽發的識別碼及當時的資料雜湊（OrderedDict，上限 4096 筆，有 Lock）。識別碼不符時用 `_stale_reason()` 判定 data_changed／settings_changed／preview_expired。下載條件不變：識別碼必須和重新排版後計算的 HMAC 相同 |
| labelgen/web/app.py | 409 訊息依原因對應三種文字；HTTP 409 和 code `PREVIEW_STALE` 不變 |
| labelgen/tests/test_web_c2.py | 新增 12 項；修改 1 處既有斷言（見下方） |
| labelgen/docs/WEB.md | 409 原因和判定方式、O1 說明、提示行為、favicon、`t["copy"]` 規則 |

**既有測試修改（偏離計畫，需要說明）：** 計畫原本是「不修改既有測試」。

- `test_index_page` 逐一比對頁面上所有的 src/href，F1 新增的 `data:,` 讓第一次 Regression 出現 1 項 FAIL（regression/，保留）。
- 我把預期清單改為 `["data:,", "/static/app.css", "/?ui=en", "/?ui=zh-TW", "/static/app.js"]`。仍是完整清單的精確比對，「沒有外部資源」的檢查不變，標準沒有降低。
- 修改前後的差異在 changes_test_after_run1.diff；重跑結果在 regression_run2/。

**唯讀掃描（dict 方法同名）：**
- index.html 用 `t.<key>` 存取的 46 個 key 中，只有 `copy` 和 dict 方法同名；ERRORS 沒有同名的 key。
- 沒有其他同類問題。
- 新增的測試會檢查模板中所有 `t.<key>` 都不和 dict 方法同名。

## 3. F3 判定規則（失效原因只決定訊息，不影響是否允許下載）

| 情況 | details | 中文訊息 |
|---|---|---|
| 本程序簽發的識別碼，資料已變更 | data_changed | 產品資料在預覽後已更新，請重新產生預覽。 |
| 本程序簽發的識別碼，設定不同 | settings_changed | 設定與預覽的標籤不同，請重新產生預覽。 |
| 非本程序簽發（重啟、偽造、超過 4096 筆紀錄），而且前端送來的資料雜湊和目前資料不同 | data_changed | 同上 |
| 非本程序簽發，資料相同 | preview_expired | 預覽已失效（例如伺服器已重新啟動），請重新產生預覽。 |

- **O1：** 前端送來的 `data_sha256` 無法繞過檢查。
  - 識別碼有效但雜湊錯誤 → 200，檔案＝資料未變更時的核心輸出。
  - 資料變更後，用舊識別碼搭配任何雜湊值（舊值、新值、全 0）→ 409 data_changed。
  - 自動化測試（test_o1_*）和實際 HTTP（http_f3.tsv）都已確認。
- **前端操作上的「設定變更」：** 前端在設定不同時本來就不會送出下載，而是重新預覽（B 情境：變更 DPI → 提示立即清除、預覽失效、重新預覽）。
  - settings_changed 的 409 由 HTTP 和 TestClient 驗證。

## 4. 瀏覽器 F3 實測（Chrome 156.0.8078.81、Edge 158.0.4370.45；真實滑鼠點擊，每 30 ms 取樣一次）

| 情境 | 結果（Chrome、Edge 相同） |
|---|---|
| A 重啟（英文） | 409 → 錯誤顯示「The preview has expired…」，下載立即全部停用 → 自動重新預覽 → 提示「The preview has been updated. Please review the label and download again.」；5 秒、15 秒後仍顯示，期間沒有任何自動下載 → 再按下載 → 取得檔案，提示清除 |
| B 資料更新（中文） | 409 →「產品資料在預覽後已更新」→ 提示「預覽已更新，請確認標籤後再按一次下載。」，資料版本已更新 → 下載取得新資料的 PDF，提示清除 → 第二次資料更新又出現提示 → 操作人員變更 DPI，提示立即清除、預覽失效、下載停用 → 新預覽產生後提示維持隱藏 |
| C 重新預覽失敗 | 攔住 409 回應，同時把資料改成 A 版型放不下的內容（有效資料）→ 重新預覽回 422 LAYOUT_OVERFLOW → 顯示實際錯誤、沒有提示、預覽圖清除、下載全部停用、點擊不會下載 |
| D 快速切換 | 提示出現後 12 次快速變更 → 畫面＝最終設定的預覽（與直接請求的 png_sha256 相同），提示已清除 |
| E 偽造識別碼 | 從頁面同源送出全 0 識別碼 → 409 preview_expired，沒有產生檔案 |
| F1／Console／Network | favicon 請求 0；Console 只有預期的 409／422 資源錯誤（沒有 CSP 違規或例外）；只連線 127.0.0.1:8002、data:、blob: |

截圖：
- f3/chrome_f3_try2/screenshots/：A_en_notice_after_restart、A_en_notice_after_15s、A_en_after_download、B_zh_notice_after_data_change、B_zh_after_operator_change、C_en_repreview_failed。
- f3/edge_f3_try2/screenshots/：同上。

## 5. 相鄰功能回歸

- **HTTP（c2_runtime 原工具，未修改，輸出到 http_regress/）：** Host／Origin／Content-Type／大小／CORS／安全標頭／路徑穿越／錯誤處理全部 OK。
  - 42 個情境的預覽＝下載＝核心輸出；QR 指向 8001 產品頁且頁面 200。
  - 3 項 NG 和 C2 Runtime 相同：工具預期錯誤 2 項，以及 O1 已接受的行為。
- **瀏覽器（c2_runtime 原工具，輸出到 browser/）：**
  - 中英文介面、5 筆產品和搜尋、A／B／C、DPI、標籤語言、欄位和恢復預設、N/A、BASE_URL、錯誤情境都正常。
  - 4 組完整流程（下載 5 種格式、複製網址、開啟 8001 產品頁）、立即失效、快速切換、回應順序對調都正常。
  - RWD 7 種寬度 × 中英文 × A／B／C 都正常。
  - Console 只剩刻意觸發的 400／404／422。
- **輸出一致性：** browser_consistency.tsv 84/84；下載檔的 SHA256 在 downloads_SHA256.txt。

## 6. 測試工具問題與失敗紀錄（原紀錄都保留）

- **regression/（第一次）：** test_index_page FAIL（見第 2 節），修改斷言後重跑 regression_run2/ 全部通過。
- **f3/chrome_f3_try1：**
  - C 情境用了 414 字元的型號，超過 V2-B 驗證上限（64 字元），整份資料被判為無效，重新預覽回 503 DATA_UNAVAILABLE，而不是預期的 422。
    - 實際行為仍符合 F3 要求：顯示實際錯誤、下載停用、沒有提示、沒有產生檔案。
    - try2 起改用 64 個「W」（有效資料，事先在程序內確認會溢出）。
  - Console 檢查因為上述 503 判為 NG。
  - try1 的其他 23 項都 OK。
- **Bash 指令問題（都沒有寫入任何檔案）：**
  - 一次用 heredoc 產生 c2fix_server.ps1 時，反斜線被轉義而失敗，沒有產生檔案；改用檔案寫入工具建立。
  - 一次在 repo 根目錄執行 `sha256sum -c c2_runtime/SHA256SUMS.txt`，因路徑錯誤全部顯示 FAILED；在正確目錄重跑 315 個全部 OK。
  - Git Bash 的 `grep -c $'\r'` 誤報所有檔案都有 CR；用 Python 檢查 bytes 確認 CR＝0，備份＝C2 FILES.txt。
- **Server 控制：** 改用 stdio 導向 /dev/null（bash）或 `subprocess.run(stdin/stdout/stderr=DEVNULL)`，沒有再發生管道卡住。
  - 每次啟動或停止都記錄在 server/*_pids.json 和 stop_log.txt。

## 7. Server 與程序

- **啟動前：** 8000～8002 沒有程序在監聽，也沒有相關 Server（11:31:18）。
- **8001：** `.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001`（server/v2_8001_pids.json）。
- **8002：** `.venv\Scripts\python.exe -m labelgen.web`，依序 chrome1 → chrome1b → chrome1bb → chrome1bbb → http1（以上使用 fixture）→ main1（正式資料）。
  - fixture 在 repo 外：scratchpad/fixture_fix/fx.json，原始 SHA256 c3dcf2a4…＝products.json。
  - 每個版本都存在 f3/*/fixtures/。
- **結束：** 只停止上述 PID，8000～8002 沒有程序在監聽，也沒有殘留的測試瀏覽器、Node 或 Server。

## 8. 已知限制

- 驗收使用 Chrome／Edge 的 headless 模式並由 CDP 操作。有畫面視窗的人工操作、下載對話框、實際的剪貼簿貼上：PENDING（人工驗收）。
- 簽發紀錄只存在記憶體，上限 4096 筆。超過上限的舊識別碼，在設定不同時會顯示 preview_expired 而不是 settings_changed（仍然 409，不會下載）。
- O2（錯誤詳細資訊只有英文）依決策留到後續處理。
- 實體列印、手機掃碼：PENDING。

## 9. 人工驗收方式（需另行授權）

```powershell
cd <專案根目錄>
.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001   # 視窗 1
.venv\Scripts\python.exe -m labelgen.web                                           # 視窗 2
```

開啟 http://127.0.0.1:8002/?ui=zh-TW，依下列步驟確認：

1. 「複製」按鈕的文字正確。
2. 預覽後在視窗 2 按 Ctrl+C，再重新啟動 labelgen；回到頁面按下載。
3. 確認看到「預覽已失效（例如伺服器已重新啟動）」，接著出現持續顯示的「預覽已更新，請確認標籤後再按一次下載。」
4. 再按一次下載，取得檔案。
