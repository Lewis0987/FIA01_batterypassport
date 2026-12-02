> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c3_runtime/C3_RUNTIME_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：26274 bytes，SHA256 `f7b30070ef60a24218732add1c403f101e41deb0626edd8e98671e6fc7d61e0d`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c3_runtime.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 2 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C3 — Runtime Verification 報告

- 日期：2026-11-30（09:01～10:08）
- 基準：`feature/v2-demo` @ `cb1bcbc`。驗收前後的 HEAD、分支、refs、local config 都沒有變。
- 瀏覽器：本機既有的 Chrome 156.0.8078.81、Edge 158.0.4370.45。
  - 自動化用 headless 模式透過 CDP 操作。
  - 真實列印對話框用一般視窗模式（headed）。
- 工具：既有 `.venv`（Pillow、zxing-cpp）和 Node v24 內建的 WebSocket。沒有安裝任何套件。
- 未執行：
  - 修改產品程式、既有測試、文件、正式 `products.json`。
  - 安裝套件、Git 寫入、Firewall／網路變更、LAN／WAN。
  - 實體印表機列印：對話框一律只按「取消」，從未按「列印」或「儲存」。
  - C4～C6。
- 結論：
  - 批量 Web、ZIP／多頁 PDF、單筆 HTML 列印（列印版面）、列印保護、異常與競態、RWD、單筆回歸、安全性都符合要求。
  - **發現 1 個需要決策的問題（N1）**：真實列印對話框的目的地是「系統印表機」時，瀏覽器預設會加頁首頁尾，並把標籤縮放到印表機紙張上。詳見第 9 節。
  - 另有 1 組量測 NG（N2）。分析後屬於截圖量測偏差，PDF 實際頁面尺寸在門檻內。
  - 依授權第 12 節：未修改任何程式，STOP。

## 1. 啟動前檢查與 Server

| 項目 | 結果 | 證據 |
|---|---|---|
| 第 1 次 Port 檢查 | 8001／8002 被非本次啟動的程序占用（PID 61604／58036，2026-11-29 由 PowerShell 啟動）。立即 STOP，沒有停止這些程序。 | precheck/port_check_01_conflict.txt |
| 第 2 次 Port 檢查 | 使用者停止後，8000～8002 都沒有程序在監聽 | precheck/port_check_02_free.txt |
| 驗收前完整性 | 15 項 OK（見下方） | state_before.json、integrity_before.txt |
| 啟動 | 8001：`.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001`<br>8002：`.venv\Scripts\python.exe -m labelgen.web`<br>兩者都只監聽 127.0.0.1 | server/run1_v2_pids.json、server/run1_pids.json |

驗收前完整性 15 項 OK：
- HEAD `cb1bcbc`，分支 `feature/v2-demo`。
- 受保護的 2,204 個檔案。
- `labelgen/` 共 55 個檔案，與 C3-C 驗收狀態逐 byte 相同；其中核心 20 個檔案。
- C0～C3-C 共 10 組歷史證據都和各自的 SHA256SUMS 一致。
- `products.json` 的 SHA256 是 c3dcf2a4…。

8002 的啟動與停止：
- 驗收過程中依序啟動多次，用途包括：
  - 重啟測試；
  - 資料更新 fixture；
  - 長文字 fixture；
  - 12 筆分頁 fixture。
- 每次的指令、PID、Log 都在 `server/`（`*_pids.json`、`*_8002.*.log`、`stop_log.txt`）。
- 停止的對象只有這些紀錄中的 PID。

暫存 fixture 一律放在 repo 外的 scratchpad，由 `tools/c3rt_fixture.py` 產生，從未修改正式 `products.json`：
- `long.json`：
  - 09001 是長文字但排得下，只有 B 版型可用。
  - 09002 在三種版型都排版溢出。
- `page12.json`：12 筆。
- `update.json` 的複本：用於資料更新測試。

## 2. 結果摘要

以下為各項最終有效的執行。工具修正前的嘗試都保留，見第 11 節。

| 項目 | Chrome | Edge | 證據 |
|---|---|---|---|
| 批量 Web 操作（第 3 節） | 85 OK | 85 OK | browser/chrome_try3/batch、edge_try1/batch |
| 單筆 HTML 列印（第 5 節，6 組） | 63 OK | 63 OK | browser/chrome_try3/print、edge_try2/print |
| 長文字產品列印（fixture，2 組） | 23 OK | 23 OK | browser/chrome_long、edge_long |
| Ctrl+P 與列印狀態保護（第 6 節） | 23 OK | 23 OK | browser/chrome_try4/guard、edge_try2/guard |
| 異常與競態（第 8 節） | 30 OK | 30 OK | browser/chrome_try6/errors、edge_try4/errors |
| RWD（第 9 節） | 43 OK | 43 OK | browser/chrome_try3/rwd、edge_try1/rwd |
| 單筆功能回歸（第 10 節） | 35 OK | 35 OK | browser/chrome_try3/single、edge_try1/single |
| 真實列印對話框：目的地「另存為 PDF」 | 21 OK | 21 OK | dialog/chrome_try3_pdf、dialog/edge_pdf |
| 真實列印對話框：目的地「系統印表機」（預設 虛擬 PDF 印表機） | 9 OK | 9 OK，但見 N1 | dialog/chrome_system、dialog/edge_system |

| 項目 | 結果 | 證據 |
|---|---|---|
| HTTP 實測（安全、限制、識別碼、併發） | 83／83 OK | http/try3/ |
| 下載檔與核心輸出一致性 | 253／253 OK（66 個下載檔） | consistency/files_consistency.tsv、downloads_SHA256.txt |
| PDF 實際渲染：Chrome 與 Edge 的 PDF 檢視器 | 250 列：244 OK、4 NG（N2）、2 INFO | render/render_check.tsv |
| Server Log | 92 個 log 檔中 91 個無異常；1 個有 uvicorn／h11 traceback（O1） | server_logs_check.tsv |
| 驗收後完整性 | 全部 OK；`git status` 只多出本次新增的未追蹤證據 | integrity_after.txt、integrity_after_note.txt |
| 殘留程序 | 無 | server/residual_check_after*.txt |

## 3. 批量 Web 實際操作（Chrome、Edge 結果相同）

- **模式切換：**
  - 切到批量時，單筆的預覽圖和 QR 圖片會被釋放，下載與列印停用。
  - 切回單筆時，自動預覽恢復。
- **產品清單：** 5 筆，順序和資料檔相同。初始為 0 / 50，預覽按鈕停用。
- **搜尋與全選：**
  - 搜尋「4160」只剩 1 筆，「0416」剩 3 筆，「zzz」顯示無符合項目。
  - 「全選目前結果」只勾選目前看得到的項目；換搜尋條件後再全選，先前已選的產品會保留（04158＋04160）。
  - 取消全選後歸零；已選數量文字正確。
- **只有手動預覽：** 勾選或取消勾選產品都不會送出批量預覽請求（請求數 0）；按下預覽按鈕只送出 1 次。
- **三種設定**（B en 300、C zh-TW 600 搭配中文介面、A en 203）：
  - 預覽結果 5 筆、成功 5、失敗 0。
  - 逐筆圖片 lazy 載入、async 解碼。QR 網址是 `http://localhost:8001/FIA01/<S/N>`。
  - 資料版本等於 `products.json` 的 SHA256。
  - Mock Data 標記只出現在 Mock 產品上（04160 不是 Mock）。
  - 5 張預覽圖都和核心 PNG 逐 byte 相同。
- **立即失效**（9 種變更）：DPI、版型、標籤語言、欄位、N/A、BASE_URL、移除產品、加入產品、恢復預設。
  - 每一種都會立即清除圖片，停用 ZIP／PDF／列印，而且不會自動預覽。
  - 只改 ZIP 格式或「多頁 PDF」選項不會使預覽失效。
- **欄位與資料：**
  - 自訂欄位、N/A 顯示開／關（04161 含 NONE 和零值）、自訂 BASE_URL `http://127.0.0.1:8001`，這些情況的預覽圖都和核心 PNG 相同。
  - 恢復預設會回到 B 版型的 9 個預設欄位。
- **警告與失敗：**
  - C 版型搭配 200 字元網址：有警告的筆數為 5，每筆都列出警告。
  - A 版型搭配 200 字元網址：顯示 BATCH_FAILED，5 筆都是 QR_TOO_DENSE，摘要為 5／0／5，沒有圖片、沒有下載。
  - 無效 BASE_URL：拒絕。
- **ZIP 格式：**
  - 只選 PNG 的 ZIP 和核心輸出相同。
  - 不選任何格式時只顯示提示，不下載，預覽保留。
- **單筆與批量的非同步回應**（用 CDP Fetch 攔住回應）：
  - 批量回應晚到時已切回單筆：回應被忽略，單筆預覽不變且有效。
  - 單筆回應晚到時已切到批量：回應被忽略，單筆圖片維持釋放。

## 4. ZIP 與多頁 PDF（B en 300、C zh-TW 600、A en 203，各 5 筆）

逐 byte 比對（consistency/files_consistency.tsv）：
- ZIP 等於核心 `build_zip`，也等於 C3-A 已驗收樣本。
- ZIP 成員清單和順序正確；每個 PNG／SVG／PDF 成員都等於核心單筆渲染。
- Manifest：
  - 筆數、順序、position、S/N、QR 網址、data_sha256、設定、outputs 都正確。
  - 每個檔案條目的 bytes 和 sha256 都等於 ZIP 成員。
  - 多頁 PDF 的 path、頁數、bytes、sha256、頁序都正確；zip_members 數量正確。
- 多頁 PDF 等於核心 `build_multipage_pdf`，也等於 C3-A 樣本和 C3-B web 樣本。
  - 共 5 頁，第 i 頁影像等於第 i 筆 PNG（順序正確、無損）。
  - MediaBox 等於 px × 72 / DPI。
- 批量列印下載的 PDF 和一般 PDF 下載逐 byte 相同。

實際渲染（render/render_check.tsv）：
- Chrome 的 PDF 檢視器：zoom 100，裝置縮放 3 倍。Edge 的 PDF 檢視器：zoom 300，裝置縮放 1 倍。兩者解析度都是 11.34 px/mm。
- 每份 PDF 都渲染出 5 頁，沒有多出空白頁，每頁都有內容。
- 每頁渲染後的 QR 都可解碼，網址依資料檔順序正確。
- 逐頁尺寸和 MediaBox 相比、和標稱尺寸相比，偏差都在 ±0.3 mm 內：Chrome 0.20～0.26 mm、Edge ≤ 0.19 mm。
- 內容比對（5 mm 區塊平均灰階）：
  - 正確標籤最大差 0.016～0.047。
  - 同一位置換成其他產品的對照值是 0.12～0.35，顯示這個方法分辨得出錯誤內容。
  - 沒有缺字、裁切或錯位。疊圖確認只有反鋸齒邊緣差異。
- 檢視器內建的「列印」功能沒有執行，因為不得操作印表機。

## 5. 單筆 HTML 列印

**流程驗證**（真實按鈕）。共 6 組：
- A en 203、B zh-TW 300、C en 600、A zh-TW 600、B en 203、C zh-TW 300；
- 另有長文字產品：B en 300、B zh-TW 600。

每組在 Chrome 和 Edge 都確認以下各點：
- 只有 1 次 `/api/verify`，回應 200。
- `beforeprint`（也就是 `window.print()` 被呼叫）發生在 verify 回應完成之後。
- 列印時：data-print 是 label，data-template 等於版型，列印圖片存在。
- 列印圖片的 SHA256 等於預覽 PNG、等於預覽回應的 png_sha256、等於 verify 回應的 png_sha256，也等於核心 PNG。
- 圖片已解碼，原始像素尺寸等於標籤像素。
- 狀態文字：已就緒；Mock 產品會加上 Mock 提示。
- 列印媒體下只顯示列印區，不印出設定、按鈕、頁首或頁尾。圖片框是 60 × 40／100 × 80／50 × 100 mm（±0.3 mm），命名頁面為 label-A／B／C。

**列印版面**（瀏覽器列印管線 `Page.printToPDF`，使用 CSS 頁面尺寸）：
- 每份都是 1 頁。
- PDF 頁面尺寸（MediaBox）和標稱尺寸的偏差：

| 版型 | 頁面尺寸 | 偏差 |
|---|---|---|
| A | 59.944 × 39.878 mm | 0.122 mm |
| B | 99.822 × 80.095 mm | 0.178 mm |
| C | 50.123 × 99.822 mm | 0.178 mm |

  三者都在 ±0.3 mm 內。這是 Chrome 列印管線本身對頁面尺寸的量化，不是 Renderer 造成的。
- 渲染結果：QR 都可解碼、內容等於列印的 PNG、只有標籤。
- Edge 檢視器量測 17／17 OK。Chrome 檢視器 12 OK、4 NG，見第 9 節 N2。
- Chrome 是在同一頁、`window.print()` 之後直接輸出 PDF。
- Edge 的 headless 模式在 `window.print()` 之後，該頁會一直處於「列印中」，無法再輸出 PDF（O2）。因此 Edge 改在第二個分頁，套用同一個列印狀態（相同屬性和已驗證的 PNG）後輸出。這一點在 checks.tsv 中以 INFO 標示。

**真實列印對話框**（一般視窗，dialog/）：
- 非同步驗證完成後呼叫 `window.print()`：Chrome 和 Edge 都會開啟真實對話框（chrome://print、edge://print），瀏覽器允許這種做法。
- 對話框開啟期間，頁面被同步阻塞。
- 目的地「另存為 PDF」：
  - Chrome 顯示 1 頁，Edge 顯示總計 1 頁。
  - 預覽中只有標籤，填滿頁面，沒有頁首頁尾（見截圖）。
- 按「取消」後會觸發 afterprint：列印圖片移除、data-print 清除、狀態變成「列印視窗已關閉」、列印按鈕恢復。
- 目的地「系統印表機」：見 N1。

## 6. Ctrl+P 與列印狀態保護（Chrome、Edge 各 23 OK）

「Ctrl+P」的模擬方式：
- headless 模式用 `Page.printToPDF`，也就是瀏覽器列印目前的文件。
- 一般視窗模式從頁面呼叫 `window.print()`。
- CDP 無法送出瀏覽器的 Ctrl+P 快捷鍵，所以用以上兩種等效方式。

| 情境 | 結果 |
|---|---|
| 未預覽、預覽未驗證、預覽已失效 | 列印按鈕停用或未進入列印狀態。Ctrl+P 只印出一行提示，沒有標籤，渲染結果也沒有 QR |
| 驗證進行中（用 CDP Fetch 攔住 `/api/verify`） | 狀態顯示「驗證中」、按鈕停用；Ctrl+P 只印出提示。放行後完成驗證，列印 1 次 |
| 驗證期間切換設定、切換產品、切換到批量 | 不列印、沒有列印圖片、data-print 未設定；之後 Ctrl+P 只印出提示 |
| 連按兩次列印 | 只送出 1 次 verify，只列印 1 次 |
| 竄改 verify 回應的 png_sha256 | 顯示 PRINT_MISMATCH、不列印，自動重新預覽並持續提示「請再按一次列印」，之後也不會自動列印 |
| verify 回 409（模擬回應） | 錯誤顯示、自動重新預覽、持續提示、不列印；確認後再按一次，列印 1 次 |
| 取消列印後再直接 Ctrl+P（一般視窗） | 真實對話框只預覽到提示文字（截圖 `*_ctrlP_after_cancel_dialog.png`），1 頁 |
| 列印完成後再直接 Ctrl+P | **NOT TESTED**：完成列印需要按「列印」或「儲存」，未授權。完成與取消會觸發同一個 afterprint 清理流程，取消的情況已驗證 |

## 7. 批量列印

- 只有在預覽有效時才能按（批量第 3 節）。
- 批量列印與一般 PDF 下載是同一個請求，在同一份資料快照中驗證並產生 PDF。下載的 PDF 和一般 PDF 下載逐 byte 相同，也等於 C3-A／C3-B 樣本。
- 不開新視窗或分頁（新 page target 數為 0），也不呼叫瀏覽器列印（beforeprint 數為 0）。
- 下載後顯示資料快照及「以 100% 列印」的提示。頁序和批量預覽一致。
- 5 頁 PDF 在 Chrome 和 Edge 的 PDF 檢視器都能正常顯示（第 4 節）。檢視器的列印功能沒有按，因為不得操作印表機。

## 8. 異常與競態（Chrome、Edge 各 30 OK；HTTP 83 OK）

| 情境 | 結果 |
|---|---|
| Server 重啟後，單筆下載 | 沒有檔案；顯示 409；自動重新預覽，並持續提示（F3） |
| Server 重啟後，單筆列印 | 409，不列印，自動重新預覽，持續提示「請再按一次列印」；再按一次後列印 1 次 |
| Server 重啟後，批量 ZIP | 沒有檔案；預覽失效；持續提示「請重新預覽」；不自動預覽。手動預覽後顯示「請確認後再下載」，批量列印可正常下載 |
| 產品資料更新（repo 外 fixture） | 單筆列印 409 data_changed，自動預覽出新資料（資料版本等於新 fixture 的 SHA256，圖片不同）；批量 PDF 不下載並持續提示 |
| 偽造識別碼、單筆與批量識別碼互用 | verify、單筆下載、批量下載一律 409，不回傳任何標籤資料（HTTP） |
| 修改 Client 的 data_sha256 | 仍以 Server 自己的資料回應：png 等於真實預覽，不會受 Client 的值影響（HTTP） |
| 產品清單增加、移除、調換順序、反轉 | 批量下載拒絕，不產生檔案（HTTP） |
| 排版溢出（09002） | 單筆顯示 LAYOUT_OVERFLOW，列印與下載停用，Ctrl+P 只印提示。批量第 3 筆失敗時顯示 BATCH_FAILED，列出 #3，摘要 2／1，沒有圖片和下載 |
| QR module 不足、無效 BASE_URL | QR_TOO_DENSE／INVALID_REQUEST，列印停用 |
| 批量忙碌 429 | 瀏覽器在另一個批量進行中按預覽，顯示 BATCH_BUSY；結束後即可預覽。HTTP：兩個批量同時進行時，第二個回 429，第一個回 200 |
| 逾時 503 | **以模擬回應驗證**（CDP Fetch 回 BATCH_TIMEOUT）：沒有檔案、顯示錯誤、預覽保留。真實的 60 秒時限需要大量資料才會觸發，**NOT TESTED**（不做壓力測試） |
| 批量中途失敗 | 預覽中途失敗已實測（上方排版溢出）。下載中途失敗用模擬 422 回應驗證：不下載部分檔案，並列出失敗項目 |
| Client 取消 | 瀏覽器在大量 ZIP 進行中重新載入頁面：沒有收到回應、沒有 ZIP。之後立即送出的批量請求先回 429，工作真正結束後才回 200。HTTP 中途關閉 socket 的結果相同（429×4 後 200） |
| 快速切換 | 12 次快速變更（設定與模式交錯）後，最終的單筆預覽等於最後的設定（B、203 DPI、799 × 639 px、04159），批量圖片為 0 |
| 單筆 render slot | 8 個 600 DPI verify 同時送出：4 個 200、4 個 429 BUSY，沒有其他狀態碼 |
| 資源清理 | 所有 Server log 都沒有 Unclosed、ResourceWarning、unraisable 或 500 |

## 9. NG 與觀察事項

### N1（需決策）：目的地是系統印表機時，瀏覽器預設會加頁首頁尾並縮放到紙張大小

- **現象：** 一般視窗中按「列印標籤」，真實對話框的目的地是 Windows 預設印表機（本機為 虛擬 PDF 印表機）。
  - Chrome 和 Edge 的預覽都把標籤放在印表機紙張上（Letter／A4），並且縮小。依預覽截圖估算約為原尺寸的 91%，這不是精確量測。
  - 預設印出頁首頁尾：日期、頁面標題、網址、頁碼。
  - 仍然是 1 張紙，內容只有標籤。
- **證據：** `dialog/chrome_system/D2_B_zh_300_dialog.png`、`dialog/edge_system/D2_B_zh_300_dialog.png`。
  - 另有 `print/P2_B_zh_300_printToPDF_defaultPaper.pdf`：不使用 CSS 頁面尺寸時，頁面變成 Letter 215.9 × 279.4 mm。
- **對照：** 目的地是「另存為 PDF」時，頁面尺寸等於標籤、沒有頁首頁尾、1 頁、不縮放（第 5 節）。
- **原因分析：**
  - CSS 的 `@page size` 和 `margin: 0`，只有在目的地允許自訂紙張時才會生效。
  - 對實體或虛擬印表機，紙張、預設邊界、「調整成可列印區域大小」和頁首頁尾，都由瀏覽器和驅動程式決定，網頁無法強制。
- **影響範圍：**
  - 只影響單筆 HTML 列印送到系統印表機的情況。
  - 批量列印走 PDF，不受影響。
  - 驗證流程、圖片一致性和列印保護不受影響。
  - `PRINT.md` 第 17 行寫「瀏覽器會依標籤版型使用 A 60 × 40 mm…紙張」，這只在「另存為 PDF」，或驅動程式提供相同紙張時成立，對一般印表機並不準確。
- **最小修正方案**（未執行，等待確認）：
  1. **文件：** 修改 `labelgen/docs/PRINT.md` 第 17 行，並在操作步驟中明確寫出：
     - 列印對話框中要把紙張選為標籤尺寸（驅動程式需支援），或先「另存為 PDF」再列印；
     - 「更多設定」中邊界選「無」、取消勾選「頁首及頁尾」、縮放選「實際大小／100%」；
     - 必要時可在 UI 的列印提示（i18n 的 `print_hint`）補一句「請確認紙張為標籤尺寸」。
  2. **程式：** 網頁無法強制印表機的紙張或頁首頁尾，所以不建議為此修改 Renderer 或 Print CSS。
  3. **驗證：** 在實體標籤印表機（驅動紙張等於標籤尺寸）上確認，列入實體列印驗收（目前 PENDING）。

### N2（量測偏差，非產品問題）：Chrome PDF 檢視器量測 A 版型 HTML 列印 PDF 的頁面尺寸為 0.313 mm

- 範圍：4 筆，即 A en 203 和 A zh-TW 600，各來自 Chrome 和 Edge 輸出的 PDF。
- PDF 實際頁面（MediaBox）是 59.944 × 39.878 mm，與標稱差 0.122 mm，在門檻內。
- 同一個 Chrome 檢視器量 MediaBox 已知為 60.06 × 40.04 mm 的批量 PDF，得到 59.80 × 39.95 mm，顯示截圖量測有約 −0.1～−0.26 mm 的系統偏差。
- Edge 檢視器量同一批 PDF，偏差為 0.136 mm，判 OK。
- 依授權不放寬門檻，此 4 筆維持 NG，並說明是量測偏差。

### 觀察事項（不影響功能）

- **O1：** 在 HTTP 工具 try1／try2 中，我的測試請求重複送了 Host 標頭（工具錯誤），uvicorn 以「Invalid HTTP request」回 400。其中一次 uvicorn／h11 在已關閉的連線上再送 400 時，在 log 中記錄了 traceback（`server/ed3_err_main_8002.err.log`）。
  - Server 持續正常服務；修正後的 try3 沒有再出現。
  - 這屬於第三方套件處理格式錯誤請求的行為，與產品程式無關，不需要修改。
- **O2：** Edge headless 模式在 `window.print()` 之後，該頁會一直處於「列印中」，之後的 printToPDF 會回「Page is already being printed」（probe/edge_headless_print/）。真實的 Edge 對話框已在一般視窗模式驗證。
- **O3：** headless 模式不會觸發 afterprint，所以介面恢復只能在一般視窗的真實對話框中驗證（已驗證）。

## 10. RWD 與前端資源

- 寬度 360／390／600／768／960／1280／1920 px，中英文，單筆與批量，A／B／C 交替：
  - 沒有水平捲軸，沒有元素超出視窗，按鈕都在視窗內；
  - 批量預覽圖不超出，長網址不撐破版面；
  - 360 和 1920 px 另外測了長網址警告、單筆錯誤、批量錯誤清單，版面都正常；
  - 每個瀏覽器 40 張截圖（rwd_*.png）：28 張是各寬度的單筆／批量畫面，12 張是長網址和錯誤畫面。
- 圖片延遲載入（loading=lazy、decoding=async）。
- 舊圖片清理：模式切換、預覽失效、新預覽後，舊的預覽圖數量都歸 0。
- 每頁 10 張：12 筆 fixture 先顯示 10 張和「顯示更多」，按下後 12 張；切換模式後歸 0。
- 記憶體峰值：沒有可靠的量測方式，**NOT TESTED**。

## 11. 單筆功能與安全回歸

**單筆功能**（Chrome、Edge 各 35 OK）：
- 自動預覽。
- PNG／SVG／PDF 下載等於核心輸出；QR PNG／SVG 下載等於 gen_qr 的輸出。
- 複製網址：剪貼簿內容等於產品網址。
- 開啟 V2 產品頁：開啟 1 個新分頁 `http://localhost:8001/FIA01/<S/N>`，opener 為 null；產品頁回 200 並顯示 S/N。
- F1：沒有 favicon 請求。F2：複製按鈕的文字正確。F3：見第 8 節。

**安全**（HTTP 83 OK）：
- CSP 完全一致；`Cache-Control: no-store`、nosniff、Referrer-Policy、X-Frame-Options 都正確，沒有 CORS 標頭。
- 下載回應使用 `default-src 'none'; sandbox`。
- Host 檢查：錯誤的 Host 回 400。
- Origin／Sec-Fetch-Site 檢查：回 403，三個 API 都測過。
- Content-Type 檢查：回 415。
- 路徑穿越：7 種寫法都回 404，沒有洩漏內容。
- 請求大小上限：
  - 單筆和 verify 是 8 KiB，剛好等於上限可讀，多 1 byte 回 413。
  - 批量是 16 KiB，邊界行為相同。
  - verify 的 16 KiB 請求回 413。
  - 沒有 Content-Length 的分段傳輸請求回 413。
- 頁面的 src／href 都是同源或 data:；`app.js`（去掉註解後）沒有外部 URL、eval、innerHTML。
- 瀏覽器 Network：所有請求都只到 127.0.0.1:8002、data:、blob:，以及開啟的 V2 產品頁 localhost:8001，沒有外部連線。
- Console：
  - 沒有 JS 錯誤、警告或例外。
  - 刻意觸發錯誤時，瀏覽器會自動記錄「Failed to load resource … 4xx」，這類記錄另外以 INFO 列出。

## 12. 工具修正與重跑紀錄（原始結果都保留）

| 結果 | 原因（工具錯誤，非產品問題） |
|---|---|
| browser/chrome_try1/batch | `#batch-items li` 誤選到警告清單的 li → 改成 `> li` |
| browser/chrome_try2/batch | 誤以為 5 筆都是 Mock（04160 不是）；把預期的 API 4xx 網路記錄當成 Console 錯誤 |
| browser/*_try3 guard、edge_try1 guard | printToPDF 本身也會觸發 beforeprint／afterprint；F3 在重新預覽後會隱藏錯誤框 → 只計 data-print=label 的列印，錯誤改用時間軸取樣 |
| browser/edge_try1/print | Edge headless 列印中無法 printToPDF → 改用第二分頁（O2） |
| browser/*_try4 errors | 下載事件沒有一開始就啟用；503 判定寫錯；取消測試用的 ZIP 太輕 |
| browser/*_try5、edge_try3 errors | 換頁後 CDP 不送 loadingFailed → 改判「沒有回應、沒有 ZIP」 |
| http/try1、try2_tool_not_patched | 重複 Host 標頭；`app.js` 註解中的 innerHTML 字樣造成誤判（try2 是補丁沒有套用成功的重跑） |
| dialog/chrome_pdf、chrome_try2_pdf | 「另存為 PDF」時顯示的是「1 頁」，解析規則沒有涵蓋，且混入 style 文字（截圖確認是 1 頁） |
| render/render_check_try1～try6、superseded/ | 黑帶反鋸齒把頁面切開；白色門檻漏算邊緣像素；逐像素 IoU 對細字過於敏感，改用 5 mm 區塊比較並附錯誤產品對照；Edge 檢視器不接受 zoom 100＋裝置縮放 3 倍 → 改用 zoom 300；背景色判定錯誤 |
| fixture/fixture_check_try1、try2 | 缺 fields 欄位；長度超過資料格式上限 |

`downloads/_unexpected/` 中的 PDF，是「重啟後批量列印」這項預期的下載（下載事件提前啟用後，存放在預設目錄）。

## 13. 驗收後狀態

- HEAD、分支、refs、local config 不變。
- 受保護的 2,204 個檔案不變。
- `labelgen/` 共 55 個檔案，與 C3-C 驗收狀態相同；其中核心 20 個檔案不變。
- C0～C3-C 的歷史證據都和各自的 SHA256SUMS 一致。
- `products.json` 不變。
- 8000～8002 都沒有程序在監聽，也沒有本次的瀏覽器、Node 或 Server 程序殘留。
- 沒有重跑完整 Regression：沒有修改產品程式或既有測試，依授權保留到 C4。

## 14. 人工驗收方式

1. 啟動 Server：
   - `.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001`
   - `.venv\Scripts\python.exe -m labelgen.web`
2. 用 Chrome 或 Edge 開啟 `http://127.0.0.1:8002/`。
   - 單筆：確認預覽後按「列印標籤」。在對話框中把目的地選為「另存為 PDF」，確認是 1 頁、只有標籤、沒有頁首頁尾，再按「取消」或「儲存」。
   - 若改選印表機，請注意 N1：要選標籤紙張、邊界「無」、取消頁首頁尾、縮放 100%。
3. 批量：切到批量模式 → 選擇產品 → 按預覽 → 下載 ZIP／PDF 或批量列印 → 在 PDF 檢視器中確認 5 頁。
4. 可對照本報告的截圖：`browser/*/screenshots/`、`dialog/*/*.png`、`render/*/`。

## 15. 仍為 PENDING／NOT TESTED

- 實體印表機列印、手機掃描列印出的 QR：PENDING。
- 「列印完成後再 Ctrl+P」：NOT TESTED（需要實際列印）。
- 真實 60 秒批量逾時：NOT TESTED（需要壓力測試）。
- 記憶體峰值：NOT TESTED。
- 實體鍵盤 Ctrl+P：以等效方式驗證（見第 6 節）。
