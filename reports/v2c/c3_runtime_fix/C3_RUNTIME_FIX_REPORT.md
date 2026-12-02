# FIA01 V2-C C3 Runtime — N1 最小修正、專項復測及四項渲染 NG 補充驗證報告

- 日期：2026-11-30（10:12～10:45）
- 基準：`feature/v2-demo` @ `cb1bcbc`；HEAD、分支、refs、local config 不變；沒有任何 Git 寫入。
- 瀏覽器：Chrome 156.0.8078.81、Edge 158.0.4370.45（本機既有）。只用 Loopback Server（127.0.0.1:8001／8002）。
- 未執行：
  - 核心程式、Renderer、Print CSS（app.css）、app.js、列印 API 的修改。
  - 安裝套件、大量筆數壓力測試、實體印表機、修改印表機預設設定、正式產品資料。
  - Firewall／LAN／WAN、Git 設定、C4～C6。
- `reports/v2c/c3_runtime/` 的 880 個證據都沒有修改（SHA256SUMS 驗證一致）。

## 1. 結論

| 項目 | 判定 | 依據 |
|---|---|---|
| N1 文件及介面提示修正 | 完成 | 第 2 節；中英文提示在 Chrome／Edge 實際顯示（各 27 OK） |
| 專項復測（單筆列印、列印保護、批量、RWD、單筆功能、HTTP 安全） | 全部 OK | 第 3 節 |
| 「另存為 PDF」實際完成，以及完成後的 Ctrl+P 保護 | OK（Chrome、Edge 各 27 OK；存出的 PDF 36 OK） | 第 4 節 |
| 四項 PDF 渲染 NG | **原始 NG 保留；判定為量測限制**（依據見第 5 節） | 第 5 節 |
| Regression | Full 1475 = 1467 ＋ 8；嚴格模式 1475；0 FAIL／SKIP；warning 類型不變；pip check OK | 第 6 節 |
| 完整性 | 全部 OK | 第 7 節 |

N1 修正本身沒有發現新的問題。

## 2. N1 修正內容（修改前檔案與 SHA256：PLAN_files_and_impact.md、before/*.bin）

| 檔案 | 修改 | 行數 |
|---|---|---|
| labelgen/web/i18n.py | 中、英文各新增 `print_paper_hint`（授權指定的字句，逐字相同）和 `print_pdf_hint`（PDF 列印建議）；既有字串完全不變 | +6 |
| labelgen/web/templates/index.html | 單筆列印區在既有提示後加 2 行 `<p class="hint">`（紙張提示、PDF 建議）；批量列印區加 1 行紙張提示。不加 id、不加 inline style、不加 script | +3 |
| labelgen/docs/PRINT.md | 改寫操作第 4 步（紙張、縮放、邊界、頁首頁尾）；新增第 6 步（無法設定時改用另存為 PDF 或下載 PDF）；新增「瀏覽器與印表機驅動的影響」（C3 Runtime 實測、明確寫出不保證實體印表機尺寸）；更新已知限制 | +15／−7 |
| labelgen/docs/WEB.md | 列印摘要新增 1 行紙張提示說明 | +1 |
| labelgen/tests/test_web_c3_n1.py（新增） | 8 項：提示字句逐字比對、位置（既有提示之後、按鈕之前）、沒有新 id／style／資源、app.js／app.css／app.py／service.py／models.py 與 C3-C 驗收狀態逐 byte 相同、CSP 不變、既有 i18n 字串不變 | 109 行 |

- 實際差異：`changes_modified.diff`、`changed_files.tsv`。
- PRINT.md 第 17 行原本寫「瀏覽器會依標籤版型使用…紙張」，已改為：
  - 網頁以 CSS 指定標籤頁面尺寸，但目的地是印表機時，紙張由列印視窗與驅動決定；
  - 請選擇相同尺寸的紙張；
  - 驅動不支援時改用 PDF。

## 3. 專項復測（browser/、http/）

| 項目 | Chrome | Edge |
|---|---|---|
| N1 提示：中英文 × 360／1280 px，單筆與批量列印區 | 27 OK | 27 OK |
| 單筆列印：6 組，驗證後才列印、PNG SHA256、像素、列印版面、print-to-PDF | 63 OK | 63 OK |
| Ctrl+P 與列印狀態保護：識別碼驗證、驗證中變更、連按、竄改、409 | 23 OK | 23 OK |
| 批量：操作、失效、ZIP／PDF 下載、批量列印 | 85 OK | 85 OK |
| RWD：7 種寬度 × 中英文 × 單筆／批量 | 43 OK | 43 OK |
| 單筆功能：下載、QR、複製、開啟產品頁、F1／F2 | 35 OK | 35 OK |
| HTTP：CSP 不變、標頭、Host／Origin／Content-Type、8／16 KiB、識別碼、429 | 83 OK | |

- N1 提示確認：
  - 在單筆區，順序是既有提示 → 紙張提示 → PDF 建議 → 列印按鈕；
  - 在批量區，順序是批量提示 → 紙張提示 → 批量列印按鈕；
  - 沒有水平捲軸；
  - 截圖在 `browser/*/n1/screenshots/`。
- 這次復測沒有修改流程，所以使用的是 C3 Runtime 的同一套工具（複製到 `tools/fixrt_browser.mjs`，只改 Server 腳本和 log 的路徑，並新增 n1 模式）。
- Server log 4 個檔案都沒有異常（`server_logs_check.tsv`）。

## 4. 「另存為 PDF」實際完成，以及完成後的 Ctrl+P（dialog_save/、dialog_save_check/）

做法（一般視窗，`tools/fixrt_dialog_save.mjs`、`tools/fixrt_save_dialog.ps1`）：
1. 新的測試設定檔把「另存為 PDF」設為預設目的地，沒有修改系統印表機設定。
2. 按「列印標籤」，等真實列印對話框開啟。
3. **按儲存前先確認：** 目的地是「另存為 PDF」、動作按鈕是「儲存」，而且沒有「列印」按鈕。三者都成立才按「儲存」。
4. Windows 原生存檔視窗：用 Windows PowerShell 填入檔名、按存檔。只操作屬於本次瀏覽器的存檔視窗。
5. 完成後檢查頁面狀態，再從頁面呼叫 `window.print()`（等同 Ctrl+P），確認對話框只預覽提示文字，最後按「取消」。

| 結果 | Chrome（chrome_save4） | Edge（edge_save） |
|---|---|---|
| 3 組（A en 203、B zh-TW 300、C en 600）都完成另存為 PDF | OK | OK |
| 完成的是驗證過的標籤：beforeprint 在 verify 回應之後，且 data-print=label、列印圖片存在 | OK | OK |
| **完成列印後**：觸發 afterprint；列印圖片移除；data-print 清除；狀態變成「列印視窗已關閉」；列印按鈕恢復 | OK | OK |
| **完成列印後再按 Ctrl+P**：不在列印狀態，對話框只預覽提示文字，1 頁（截圖 `*_ctrlP_after_completed_print_dialog.png`） | OK | OK |
| 合計 | 27 OK | 27 OK |

對話框實際存出的 6 份 PDF（`dialog_save_check/saved_check.tsv`，36 OK）：
- 每份都只有 1 頁。頁面尺寸：A 59.944 × 39.878、B 99.822 × 80.095、C 50.123 × 99.822 mm，偏差 ≤ 0.178 mm。
- 內嵌的標籤圖片和驗證過的預覽 PNG，尺寸與每個像素都相同（解壓縮後比對）。
- 頁面上沒有任何文字物件，也就是沒有頁首頁尾。
- 用 Chrome 和 Edge 的 PDF 檢視器渲染後，QR 都等於產品網址，內容和預覽一致（5 mm 區塊差 ≤ 0.063）。

工具嘗試紀錄（原始資料都保留）：

| 結果 | 情況 |
|---|---|
| chrome_save（try1） | UI Automation 取到 ID 1001 的 ComboBox，無法填入檔名 |
| chrome_save2（try2） | 找不到 Edit 控制項 |
| chrome_save3_diag | 輸出元素樹後發現：存檔視窗屬於另一個程序，Win32 控制項以 Pane 顯示，於是改用視窗 handle 操作 |

- 這三次嘗試中，原生存檔視窗在工具沒有按存檔的情況下，以預設檔名（頁面標題）在約 6～10 秒後自行存出了 5 個 PDF。觸發原因無法確定。
- 這些都是「另存為 PDF」，沒有經過任何印表機，存在 `dialog_save/chrome_save*/saved/`。因為無法歸屬到特定情境，**不作為驗收依據**。

## 5. 四項 PDF 渲染 NG 的補充量測（measure/）

原始 NG（`c3_runtime/render/render_check.tsv`，**保留不改**）：
- Chrome 檢視器量測 A en 203 與 A zh-TW 600 的 HTML 列印 PDF，各來自 Chrome 和 Edge 輸出，共 4 筆。
- 量到 59.80 × 39.69 mm，與標稱尺寸差 0.313 mm，超出 ±0.3 mm。

分開記錄的三個量：

| 量 | 4 項 NG 的值 | 方法 |
|---|---|---|
| PDF 頁面尺寸（MediaBox） | 59.944 × 39.878 mm，與標稱差 0.122 mm（≤ 0.3） | 直接讀取 PDF（精確值） |
| 實際繪製的內容尺寸 | 標籤圖片繪製為 60.060 × 39.952 mm（與標稱差 0.06／0.05 mm），內嵌影像 480 × 320（203 DPI）或 1417 × 945（600 DPI） | 解析頁面內容串流的轉換矩陣（`content_stream.tsv`） |
| 截圖量測 | Chrome 檢視器 59.796 × 39.687 mm（與標稱差 0.313）；Edge 檢視器 59.972 × 39.864 mm（差 0.136） | 與 C3 Runtime 相同的次像素邊緣法 |

用已知尺寸的參考樣本確認量測工具偏差（`reference_bias.tsv`、`chrome_viewer_quantization_model.tsv`）：
- 自行產生 5 份向量參考 PDF，尺寸分別是：
  - 59.944 × 39.878 mm（與 NG 頁面相同）；
  - 60 × 40 mm；
  - 59.934 × 39.914 mm；
  - 100 × 80 mm；
  - 50 × 100 mm。
- 每份都內含距邊 5 mm 的框線和 10 mm 方塊，用相同的檢視器設定渲染。
- **Chrome 檢視器**量已知 59.944 × 39.878 mm 的參考，得到 59.796 × 39.687 mm，和 4 項 NG 的量測值完全相同。
- 誤差模型：Chrome 檢視器把頁面尺寸無條件捨去到整數 CSS px，即 floor(mm × 96 / 25.4) px；在 zoom 100 時，每邊的誤差範圍是 0～−0.265 mm。
  - 22 筆量測（參考樣本 10 筆、NG 與對照 12 筆，zoom 100 和 zoom 200）與模型的差都 ≤ 0.001 mm。
  - 例：226.56 px → 226 px = 59.796 mm；150.72 px → 150 px = 39.6875 mm。
- **Edge 檢視器**量參考樣本的誤差在 +0.006～+0.126 mm 之間，4 項 NG 用 Edge 量是 0.136 mm（OK）。
- 用同尺寸參考樣本的偏差校正後，4 項 NG 的頁面為 59.944 × 39.878 mm，等於 MediaBox，與標稱差 0.122 mm（≤ 0.3）。

標籤內容（`measure.tsv`，3 種檢視器設定 × 6 份 PDF，18／18 OK）：
- 標籤內容的寬、高、左、上位置，和「列印的 PNG 依繪製尺寸換算」的預期值相比，最大差 0.042～0.132 mm（4 項 NG）。
  - 沒有位移，也沒有非預期縮放。
- QR 都能解碼，網址正確。
- 5 mm 區塊差 0.020～0.067（≤ 0.08）。
- 疊圖在 `measure/overlays/`，只有反鋸齒邊緣差異，沒有缺字或裁切。
- 補充說明：標籤圖片繪製為 60.06 × 39.95 mm，比頁面 59.944 × 39.878 mm 大 0.12／0.07 mm，所以頁面右緣和下緣會被裁掉這麼多。這部分只落在標籤的白色邊界內：內容右緣在 57.9 mm，下緣在 37.9 mm。這是 Chrome 列印管線把頁面和圖片分別取整造成的，沒有修改 Renderer。

**判定：**
- 4 項原始 NG 保留。
- 依據以上三點，判定為**量測限制（Chrome PDF 檢視器的頁面尺寸量化）**，不是產品問題：
  1. 同尺寸的已知參考樣本，以相同量測方法得到完全相同的值；
  2. 誤差模型對 22 筆量測都成立；
  3. PDF 頁面、內容尺寸與內容位置都在 ±0.3 mm 內。
- 量測工具與門檻都沒有修改（±0.3 mm 維持）。

## 6. Regression（regression/）

| 範圍 | 結果 |
|---|---|
| labelgen | 904 passed = 896 ＋ 8（新增的都在 test_web_c3_n1.py） |
| V1 | 199 passed |
| V2 | 372 passed |
| Full | **1475 passed** = 1467（基準 ID 全部保留，缺少 0）＋ 8；0 FAIL／SKIP；exit 0 |
| Full，Unraisable Warning 視為錯誤 | 1475 passed，ID 和 Full 相同 |
| Warning 類型 | 只有 StarletteDeprecationWarning，與基準相同 |
| pip check | No broken requirements found |

- 既有測試的斷言沒有修改。
- 既有單筆與批量輸出不變：
  - 批量 ZIP／PDF 與 C3-A／C3-B 樣本逐 byte 相同（批量復測 85 OK）；
  - 單筆列印的 PNG 等於核心輸出（列印復測 63 OK）。

## 7. 完整性（integrity_after.txt）

- Git HEAD、分支、refs、local config 不變。
- `git status` 只多出新增的測試檔和 `c3_runtime_fix/` 證據。
- 受保護的 2,204 個檔案不變。
- `labelgen/` 和 C3-C 驗收狀態相比：
  - 只改了授權的 4 個檔案，只新增 1 個測試檔，沒有刪除；
  - app.js、app.css、app.py、service.py、models.py 不變；
  - labelgen/app 的 20 個檔案（Renderer、Layout、QR、batch、bundle）不變。
- C0～C3-C 和 c3_runtime（880 個檔案）的歷史證據都和各自的 SHA256SUMS 一致。
- `products.json` 不變。
- 結束時 8000～8002 都沒有程序在監聽，也沒有本次的 Server、瀏覽器、Node 或 PowerShell 程序殘留（`server/residual_check_after.txt`）。
- 第一次產生的完整性檔案（try1）把 git 加引號的路徑誤判為 NG，已保留在 `try1_state_quoted_paths/`。

## 8. 已知限制與最終狀態

| 項目 | 狀態 |
|---|---|
| N1 | 文件及介面提示已修正。網頁不強制瀏覽器或驅動設定；**不保證任何實體印表機的列印尺寸** |
| 4 項 PDF 渲染 NG | 原始 NG 保留；判定為量測限制（第 5 節） |
| 列印完成後再按 Ctrl+P | 已用「另存為 PDF」實際完成驗證（Chrome、Edge）。用實體印表機完成列印的情況仍為 PENDING |
| 實際 60 秒逾時 | 尚未 Runtime 實測 |
| 實際下載中途失敗 | Runtime 使用模擬回應驗證 |
| 記憶體峰值 | NOT TESTED |
| 實體列印、手機掃描實體標籤 | PENDING |
| Edge 單筆列印的 print-to-PDF | 用第二分頁替代驗證（C3 Runtime O2）。本次 Edge 真實對話框已完成另存為 PDF，存出的 PDF 與預覽逐像素相同 |
| Ctrl+P 實際按鍵 | 以 `Page.printToPDF`／`window.print()` 等效方式驗證（工具限制） |
| O2 中文詳細技術錯誤翻譯 | DEFERRED |
| C3 人工操作驗收 | PENDING |

## 9. 人工驗收方式

1. 啟動 Server：
   - `.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001`
   - `.venv\Scripts\python.exe -m labelgen.web`
2. 開啟 `http://127.0.0.1:8002/` 和 `http://127.0.0.1:8002/?ui=zh-TW`。確認單筆「列印」區有紙張提示和 PDF 建議，批量「列印」區有紙張提示。
3. 單筆按「列印標籤」，目的地選「另存為 PDF」。確認是 1 頁、只有標籤、沒有頁首頁尾，存檔後再按一次 Ctrl+P，應只出現提示文字。
4. 可對照的截圖：
   - `browser/*/n1/screenshots/`；
   - `dialog_save/*/*.png`；
   - `measure/overlays/`。
