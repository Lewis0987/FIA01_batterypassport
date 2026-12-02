> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c5/C5_INTEGRATION_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：20857 bytes，SHA256 `c7e4513cda2a339340e5e119cf920e15019348cf2dc51925a1ee670ded2a5c68`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c5.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C5 — 整體系統整合驗收報告

- 日期：2026-11-30（12:42～13:30）
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、refs、Index、Config 在執行前後都不變）
- 範圍：
  - V1（8000）、V2（8001）、Label Generator（8002）同時在 127.0.0.1 上執行。
  - 用 Chrome、Edge 做整合操作；HTTP 整合與安全檢查；BASE_URL 參數化；資料與版本隔離。
  - 新增驗收證據。
- 未執行：
  - 修改產品程式、測試、文件、產品資料、BASE_URL 預設值、QR URL 結構或 Renderer。
  - 安裝套件；LAN／WAN 或正式部署；Firewall 或系統環境設定。
  - 實體印表機操作；大量筆數壓力測試；任何 Git 寫入；C6。
- 定位：本次確認的是 FIA01 V2-C **Demo** 的整合狀態，作為後續導入正式產品資料的開發基準。不代表正式產品規格或量產部署（見第 11 節）。

## 1. 啟動前檢查（precheck/）

| 次數 | 結果 | 證據 |
|---|---|---|
| 第 1 次（12:42） | 8001（PID 56712）、8002（PID 64436）被非本次啟動的程序占用 → 立即 **STOP**，沒有停止這些程序 | port_check_01_STOP.txt |
| 第 2 次（13:02） | Port 都已釋放，但原 8001 的程序樹（PID 7684 → 56712）仍在執行 → 視為相關 Server 程序，**STOP** | port_check_02_STOP.txt |
| 第 3 次（13:06） | 使用者處理後：8000～8002 都空閒；7684、56712、16820、64436 都已退出；沒有 FIA01 殘留程序，也沒有自動化瀏覽器 → 依使用者指示繼續 | port_check_03_OK.txt |

與 FIA01 無關的程序（非 FIA01 服務 python 46216、非 FIA01 程序 node 19060）沒有被停止或修改。

啟動前完整性（precheck/state_check_before.txt）共 30 項，全部 OK：

- **Git：** 路徑、分支、HEAD、refs、local config 都等於 C4；Index 沒有暫存；已追蹤的變更仍只有 3 個已接受的根目錄檔案。
- **檔案：** 受保護檔案 2204 個等於 C4；labelgen 56 個檔案等於已驗收狀態。
- **資料與工具：** `v2/data/products.json`（c3dcf2a4…）、`v1/data/products.json`、`tools/gen_qr.py` 都不變。
- **環境：** Python 3.14.7（.venv）；pip freeze 和 C4 相同。
- **證據：** C0～C4 共 13 個階段都和各自的 SHA256SUMS 相符；外部備份 ZIP 2 份的 SHA256 正常。

## 2. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| 三系統共同執行（HTTP） | 38 OK | http/http_three.tsv |
| BASE_URL 參數化（API） | 24 OK | http/http_baseurl.tsv |
| BASE_URL 透過程序環境變數調整（重啟 8002） | 預設、調整後、恢復後各 3 OK | http/http_meta_*.tsv |
| 停止單一 Server | 7 次狀態檢查 × 3 台，全部 OK | http/alive_*.tsv |
| Label Generator 安全性（HTTP） | 83 OK | http/security/http_checks.tsv |
| 整合流程 integ（Chrome／Edge） | 各 141 OK | browser/{chrome,edge}/integ/ |
| UI 全格式 ZIP（zipall） | 各 10 OK | browser/*/zipall/ |
| QR 解碼網址開啟產品頁（pages） | 各 15 OK | browser/*/pages/ |
| 批量 UI、失效、識別碼隔離（batch） | 各 85 OK | browser/*/batch/ |
| 列印狀態保護（guard） | 各 23 OK | browser/*/guard/ |
| 異常、重啟、資料更新、fixture（errors） | 各 30 OK | browser/*/errors/ |
| RWD（7 種寬度 × 中英文 × 單筆／批量） | 各 43 OK | browser/*/rwd/ |
| 單筆回歸（含 F2） | 各 35 OK | browser/*/single/ |
| N1 列印提示 | 各 27 OK | browser/*/n1/ |
| 下載檔與預覽離線檢查（QR 解碼、和核心 Renderer 及 C3-A 樣本逐 byte 比較） | 488 OK | integ_check_run2/qr_check.tsv |
| QR → 產品頁 → 產品資料一致性 | 36 OK | integ_check_run2/pages_consistency.tsv |
| Server Log（44 份） | 全部 OK：沒有 Traceback、Unclosed，也沒有 500 | server_logs_check.tsv |
| 驗收後完整性 | 30 項全部 OK | integrity_after.txt |
| 殘留程序 | 本次記錄的 Server PID 都已結束；Port 空閒；沒有自動化瀏覽器 | server/residual_check_after.txt |

- 瀏覽器最終結果：每個瀏覽器 409 項，共 818 OK、0 NG。
- HTTP：175 OK。
- 執行過程中的 NG 都是工具判定錯誤，原始結果都保留（第 10 節）。
- 版本：Chrome 156.0.8078.81、Edge 158.0.4370.45（記錄在各 results.json 的 `version`）。

## 3. Server（server/SERVERS.tsv、*_pids.json、*.log、stop_log.txt）

| 系統 | 指令 | 監聽 |
|---|---|---|
| V1 | `.venv\Scripts\python.exe -m uvicorn v1.app.main:app --host 127.0.0.1 --port 8000` | 127.0.0.1:8000（PID 62940，之後重啟為 10720） |
| V2 | `.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001` | 127.0.0.1:8001（PID 17860，之後為 55392） |
| Label Generator | `.venv\Scripts\python.exe -m labelgen.web` | 127.0.0.1:8002（PID 43732，之後依測試多次重啟） |

- 一共 22 次啟動。每次的指令、PID、環境變數和監聽位址都記錄在 SERVERS.tsv。
- 停止時只停止紀錄中的 PID。
- `netstat` 確認三個 Port 只監聽 127.0.0.1。
- 環境變數只用既有機制設定在單一 Server 程序上，不是永久設定：
  - 資料 fixture：`FIA01_LABELGEN_DATA_FILE` 指向 repo 外的 scratchpad 檔案（errors 模式）。
  - BASE_URL：`FIA01_LABELGEN_BASE_URL`（env_baseurl 那次啟動）。
  - 使用者層級和系統層級的環境變數都沒有設定（已查詢確認）。

## 4. 三系統共同運行（第 6 節要求）

- **V1 與 V2 產品頁：** 5 筆產品 × en／zh-TW，HTTP 和瀏覽器都確認：
  - 都回應 200 並顯示 S/N。
  - V1 只顯示 V1 Demo 提示，沒有 Mock 提示。
  - V2 顯示 V2 Demo 提示；Mock Data 提示依 `is_mock_data` 顯示。
  - V1 和 V2 頁面互不混用；不存在的 S/N 在兩邊都回 404。
- **資料來源：**
  - Label Generator 的 `data_sha256` 等於 `v2/data/products.json`，不等於 V1 資料；產品清單等於 V2 資料。
  - 預設 BASE_URL 是 `http://localhost:8001`。
  - 驗收後 V1／V2 資料的 SHA256 不變，Label Generator 沒有修改任何產品資料。
- **QR URL：** 5 筆的 QR URL 都是 `http://localhost:8001/FIA01/<S/N>`，指向 V2 的 8001，不是 8000 或 8002；在 V2 上開啟都是該產品頁。
- **停止單一 Server（http/alive_*）：**
  - 依序停止 8000、8001、8002，每次其他兩台都持續正常；重新啟動後三台都恢復正常。
  - V2 停止期間，Label Generator 仍可正常運作（meta 有 5 筆產品）。
- **共用 QR Generator：** 所有 QR-only 下載檔都等於 `tools/gen_qr` 的輸出（qr_check.tsv）；`tools/gen_qr.py` 的 SHA256 不變。
- **記錄事項（INFO）：** V2 頁面中，products.json 的 `ul_status`、`last_updated` 沒有以原始字串出現，應是頁面格式化顯示；其他字串值都有出現。

## 5. 完整單筆操作流程（integ B：Chrome、Edge 都做）

| 流程 | 產品 | 版型 | DPI | 標籤語言 | 其他設定 | UI 語言 |
|---|---|---|---|---|---|---|
| F1 | 04158 | B | 300 | en | 預設欄位 | en |
| F2 | 04159 | A | 203 | zh-TW | 預設欄位 | zh-TW |
| F3 | 04160 | C | 600 | en | 自選 4 個欄位 | en |
| F4 | 04161 | B | 600 | zh-TW | 顯示 N/A | zh-TW |
| F5 | 04162 | C | 300 | zh-TW | 預設欄位 | en |
| F6 | 04162 | A | 300 | en | 預設欄位 | zh-TW |

每個流程都依序驗證：

1. 選擇產品並設定後，預覽有效。
2. 顯示的網址是 `http://localhost:8001/FIA01/<S/N>`。
3. PNG、SVG、PDF、QR PNG、QR SVG 都以真實點擊下載。
4. 複製網址：剪貼簿內容等於網址，狀態列顯示「已複製」。
5. 開啟產品頁：開出 1 個新分頁，是該產品的 V2 頁面，沒有 opener。
6. N1 的紙張提示和 PDF 建議都可見。
7. 單筆列印：先通過檢查，只列印一次；列印圖等於預覽；套用 `@page label-<版型>`。

離線檢查（integ_check_run2/qr_check.tsv）：

- 每個下載檔都等於核心 Renderer 依相同 UI 設定的輸出。
- QR 解碼方式：
  - PNG：用 zxing 直接解碼。
  - PDF：取出內嵌影像後用 zxing 解碼。
  - SVG：比較 QR 路徑矩陣和 layout 的矩陣。
  - 解碼結果都等於產品網址。
- 預覽 PNG 等於核心輸出，解碼結果等於畫面上顯示的網址。

產品頁一致性（pages_consistency.tsv、browser/*/pages/）：

- QR 解碼得到的 12 個 loopback 網址，都在 Chrome 和 Edge 實際開啟：回應 200、路徑是 `/FIA01/<S/N>`、顯示 Product Type 和 S/N。頁面文字和直接開啟該產品 V2 頁面的文字完全相同。
- 6 個流程的標籤上印出的每個欄位值，都出現在 QR 指向的 V2 產品頁（同一語言）；N/A 佔位字除外。
- 已修正缺陷的回歸（single、n1、errors 模式）：
  - F1：8002 的 favicon 請求為 0。
  - F2：複製按鈕文字正確（英文 Copy、中文「複製」）。
  - F3：409 後持續顯示提示。
  - N1：提示文字和位置正確。
- Demo／Mock 標示都保留：Label Generator 上的 DEMO 帶、V2 頁面的 Mock 提示。

## 6. BASE_URL 參數化（第 8 節要求）

**UI（integ C，Chrome／Edge）：**

- 測試的 4 個 BASE_URL：
  - `http://192.168.1.10:8001`
  - `https://labels.example.com/fia01`（含路徑前綴）
  - `http://127.0.0.1:8001/`（結尾斜線會被正規化）
  - 150 個字元的 URL
- 每個 BASE_URL 都確認：預覽重新產生；顯示的網址、開啟連結的 href、剪貼簿內容一致；下載標籤 PNG 和 QR PNG。
- 離線解碼結果都等於 `<BASE_URL>/FIA01/<S/N>`。這些測試網址**只做組成和解碼，從未開啟**。
- 200 字元的 BASE_URL：
  - C 版型：預覽有效，但顯示 QR module 警告，可以下載。
  - A 版型：拒絕（QR_TOO_DENSE），沒有預覽，下載停用。
- 無效的 BASE_URL 都被拒絕（顯示錯誤、沒有預覽、下載和列印停用）：ftp、含帳密、含 query、沒有 scheme、含空白。
- 輸入框有 `maxlength=200`，第 201 個字元無法輸入。
- 改回 `http://localhost:8001` 後恢復正常。
- 批量：用測試 BASE_URL 預覽，5 筆網址依資料順序正確；ZIP 中每個成員解碼後都是該 BASE_URL。變更 BASE_URL 後，批量預覽立即失效。

**API（http_baseurl.tsv）：**

- 單筆和批量的 QR URL 都會隨 BASE_URL 改變，包括大寫 scheme 和結尾斜線的正規化。
- 8 種無效的 BASE_URL，在單筆和批量都被拒絕；201 字元也被拒絕。
- 200 字元：A 回 422 QR_TOO_DENSE；C 回 200 並附 QR_MODULE_BELOW_RECOMMENDED 警告。
- 預覽或批量預覽之後變更 BASE_URL，下載回 409 settings_changed，不交付檔案；/api/verify 同樣回 409。
- 單筆識別碼和批量識別碼互相不能使用（409）。

**既有設定機制（http_meta_*.tsv）：**

- 只對該次 8002 程序設定 `FIA01_LABELGEN_BASE_URL=https://labels.example.com/fia01` 後啟動：`/api/meta` 的預設值、單筆預覽和批量預覽的 URL 都改為新值。UI 的 BASE_URL 欄位也從 `/api/meta` 帶入（`app.js:166`）。
- 不設定時重啟：恢復為 `http://localhost:8001`。
- 程式預設值、QR Generator、Renderer 都沒有修改。
- 結論：在現有格式和長度限制內，只要用既有機制調整 BASE_URL，就不需要修改 QR Generator 或 Renderer。

## 7. 完整批量操作流程（integ D、zipall、batch）

- **選取：**
  - 搜尋「4160」後只顯示 04160；把它加上 04158 多選，計數為 2 / 50。
  - 全選後為 5 / 50。
  - 變更設定時不會自動產生預覽，下載也停用。
- **三組設定（B en 300、C zh-TW 600、A en 203）：**
  - 手動預覽：5 筆依資料順序，網址正確，摘要為 5 / 5。
  - 下載 ZIP 和 5 頁 PDF：
    - 5 頁的順序、尺寸和 QR 解碼都正確。
    - PDF 等於 `build_multipage_pdf`，也等於 C3-A 樣本。
    - UI 預設格式（只有 PNG）的 ZIP：等於相同選項的 `build_zip`；manifest 的順序、網址，以及每個成員的大小和 SHA256 都正確。
  - zipall：在 UI 勾選 PNG、SVG、PDF 和多頁 PDF 後下載的 ZIP，三組都**和 C3-A 樣本逐 byte 相同**（Chrome、Edge 都是）。
- **批量列印：** 下載多頁 PDF（等於 C3-A 的 A 樣本），顯示快照提示，沒有自動列印。
- **batch 模式（各 85 項）：** 模式切換、搜尋、計數、上限、設定和產品清單變更後失效、單筆與批量回應隔離、10 筆分頁、格式選擇。
- **失敗不交付部分輸出：** errors 模式用長文字 fixture 讓批量失敗，結果是 422 BATCH_FAILED，沒有下載檔。C3 Runtime 已驗證這一點，本次在兩個瀏覽器重跑也 OK。
- **不會自動重新下載或列印：** guard、errors、integ 都確認 409 之後只會重新預覽並顯示提示，需要再按一次才下載或列印。

## 8. 版本隔離及資料一致性（第 10 節要求，errors、batch、http）

- **重啟後：**
  - 單筆下載、單筆列印、批量 ZIP 都回 409，不交付檔案。
  - 單筆會自動重新預覽並持續顯示提示；批量需要手動重新預覽。
- **資料更新：** 用 repo 外的 fixture（`FIA01_LABELGEN_DATA_FILE` 只設定在單一程序上），資料版本等於 fixture 的 SHA256。fixture 更新後，原本的預覽失效，下載和列印都回 409 data_changed。
- **單筆與批量識別碼隔離：** 偽造識別碼、交換識別碼都回 409。
- **設定、產品清單、排序變更：** 原本的預覽都失效。
- 正式 products.json 全程沒有被修改（驗收前後的 SHA256 相同）。

## 9. 安全性及操作（第 11 節要求）

- **HTTP（http/security，83 項）：**
  - 安全標頭：CSP、`Cache-Control: no-store`、nosniff、Referrer-Policy、X-Frame-Options。
  - Host、Origin、Sec-Fetch-Site 的防護。
  - Content-Type 415。
  - 大小限制：單筆 8 KiB（含 /api/verify）、批量 16 KiB，包含精確邊界。
  - path traversal；並行忙碌時回 429；用戶端取消後並行名額會釋放。
- **Loopback：** 三個 Port 只監聽 127.0.0.1。
- **網路：** 每個瀏覽器執行都確認只連到 127.0.0.1 的 8000、8001、8002（以及 localhost 的 8000、8001）、`data:`、`blob:`，沒有外部主機或 CDN。
- **中英文介面與視窗尺寸：** rwd 模式涵蓋 360、390、600、768、960、1280、1920 寬度 × en／zh-TW × 單筆／批量 × A／B／C，加上長網址和錯誤畫面，都沒有水平捲動。integ 和 n1 也涵蓋中英文。
- **單筆與批量切換、列印提示與列印狀態保護：** guard 模式 23 項，包括沒有有效檢查時的 Ctrl+P 等效驗證、檢查進行中變更設定、雙擊、竄改的檢查回應。
- **Console：** 沒有 JS 錯誤或例外。批量測試中刻意觸發的 4xx 網路紀錄列為 INFO。
- **觀察事項：** V1 和 V2 產品頁本身沒有 favicon，瀏覽器會請求 `/favicon.ico` 而得到 404。這是 V1／V2 的既有行為，不屬於 labelgen，也不在本次修改範圍；已記錄為 INFO，未修改程式。

## 10. 工具錯誤與重跑（原始結果全部保留）

| 項目 | 原因 | 處理 |
|---|---|---|
| Chrome integ 第 1 次：9 NG（browser/chrome_try1/） | ① 「已複製」的檢查讀了按鈕文字，但程式把它顯示在狀態列（`app.js:335`），6 項；② 輸入框 `maxlength=200` 讓第 201 個字元無法輸入，工具卻預期要看到錯誤，1 項；③ V1／V2 頁面的 favicon 404 被算成 labelgen 的 Console 錯誤和 F1 錯誤，2 項 | 工具修正後重跑，Chrome、Edge 都是 141 OK。當時的工具存為 `chrome_try1/c5_browser_try1.mjs.bin` |
| 離線檢查 run 1：8 NG（integ_check/） | 用檔名去比對 C3-A 樣本，但 UI 預設格式只有 PNG，C7 又是測試 BASE_URL，設定本來就和 C3-A 不同 | 新增 zipall 模式，在 UI 勾選全部格式；檢查工具改成只在設定相同時才比對 C3-A。run2 488 OK，ZIP 逐 byte 等於 C3-A |
| 離線檢查第 1 次執行 | 程式錯誤（TypeError），當次沒有寫出任何結果 | 修正後執行 |
| pages 第 1 次：各 1 NG（pages_try1/） | V2 favicon 的過濾條件少了 `localhost` | 修正後重跑，各 15 OK |
| fixture 工具第 1 次執行 | 少了 PYTHONPATH，import 失敗，沒有寫出任何檔案 | 加上 PYTHONPATH 後執行 |
| `_unexpected` 資料夾中的 2 個 PDF | errors 模式「重啟後批量列印」的預期下載。工具只確認下載有開始，檔案落在預設資料夾 | 內容和 C3-A 的 B 版型 5 頁 PDF 逐 byte 相同（5462ee7a…） |

## 11. Demo 與未來正式需求的區分

| 項目 | 目前 Demo（本次已驗收） | 未來正式需求（待取得，另立階段） |
|---|---|---|
| 產品資料 | `v2/data/products.json`，5 筆 Demo／Mock 資料 | 正式產品資訊與規格欄位；若需要新欄位，屆時再評估修改 |
| BASE_URL | 預設 `http://localhost:8001`；可用 UI 欄位或 `FIA01_LABELGEN_BASE_URL` 調整（已驗證） | 正式 Server URL；如果路徑結構或長度超出目前支援範圍，屆時再確認 |
| QR URL | `<BASE_URL>/FIA01/<S/N>` | 實際的 QR 網址需求 |
| 標籤配置 | A 60 × 40、B 100 × 80、C 50 × 100 mm；203／300／600 DPI；en／zh-TW；欄位選擇 | 正式標籤規格待確認 |
| 部署 | 只在本機 loopback 執行 | 正式 Server 部署、LAN／WAN 驗收待規劃 |
| 圖片與資源 | 無 | 正式產品圖片及資源待確認 |

注意事項：

- 已產生或已列印的 QR Code 不會因為 BASE_URL 更新而改變。正式 URL 決定後，必須重新產生標籤。
- 正式 URL 的長度會影響 QR 密度和 module 尺寸：200 字元時 A 版型就會拒絕，C 版型會出現警告。
- 正式產品資料可能影響欄位排版和文字容量，可能造成 LAYOUT_OVERFLOW。
- 本次的 QR 解碼和瀏覽器開啟網址**不等於**實體手機掃碼驗收；正式 Server 的可用性和手機掃碼需要另外驗收。

## 12. 已知限制（維持原判）

| 項目 | 狀態 |
|---|---|
| 實體印表機列印 | PENDING |
| 手機掃描實體標籤 | PENDING |
| 真實 60 秒逾時 | NOT TESTED |
| 記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| Ctrl+P 實際按鍵 | 以等效方式驗證（guard 模式） |
| O2 中文詳細技術錯誤翻譯 | DEFERRED |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION |
| 五份來源不明 PDF | 不納入驗收 |
| 正式產品資訊、正式 Server URL、正式標籤規格、正式圖片及資源 | 待取得或待確認 |
| 正式 Server 部署、LAN／WAN 環境驗收 | 待規劃 |
| V1／V2 產品頁沒有 favicon（瀏覽器出現 404） | 觀察事項：既有行為，未修改 |

C4 留下的待辦（22 項文件建議、Git 盤點、隱私和容量審查）維持到 C6，本次沒有處理。

## 13. 證據清單

| 路徑 | 內容 |
|---|---|
| C5_INTEGRATION_REPORT.md | 本報告 |
| precheck/ | 3 次 Port 與程序檢查（2 次 STOP）、state_check_before.txt |
| state_before.json、state_after.json、integrity_after.txt | 驗收前後的狀態與完整性 |
| server/ | SERVERS.tsv（22 次啟動）、*_pids.json、44 份 Log、stop_log.txt、residual_check_after.txt |
| server_logs_check.tsv | Log 檢查 |
| http/ | 三系統、BASE_URL、meta、alive、security（83 項） |
| browser/{chrome,edge}/{integ,zipall,pages,batch,guard,rwd,errors,single,n1}/ | checks.tsv、results.json（含 Console、Network、版本）、截圖、預覽、下載檔 |
| browser/chrome_try1/、browser/*/pages_try1/ | 工具錯誤當次的原始結果 |
| integ_check/（run 1）、integ_check_run2/ | QR 解碼與逐 byte 比較、解碼網址清單、頁面一致性 |
| downloads_SHA256.txt | 199 個實際下載檔的 SHA256 |
| fixture/fixture_check.tsv | 暫存 fixture 的檢查結果（fixture 本身在 repo 外的 scratchpad） |
| tools/ | c5_browser.mjs、c5_modes 說明在檔頭、c5_server.ps1、c5_http.py、c5_qr_check.py、c5_pages_check.py、c5_state.py、c0_state.py，以及沿用的 c3rt_*（cdp_lib、http、fixture、logs_check） |
| SHA256SUMS.txt、FILES.txt | 本目錄全部檔案 |

## 14. 結論

- FIA01 V2-C Demo 的整體系統整合驗收結果全部通過：
  - 三系統可以同時執行並互相隔離。
  - Label Generator 讀取 V2 資料且不修改資料。
  - QR URL 指向 8001 的 V2 產品頁，解碼後開啟的頁面內容與產品資料一致。
  - 單筆和批量流程完整；輸出和已驗收基準逐 byte 一致。
  - BASE_URL 可以用既有機制調整。
  - 失效機制、安全設定、RWD、列印保護都正常。
- 沒有發現產品缺陷；執行中的 NG 都是工具判定錯誤，已保留原始結果並說明。
- 本次確認的是 Demo 開發基準，不是正式規格或量產部署。
- 依授權在此 STOP，等待使用者確認後再授權 C6-A。
