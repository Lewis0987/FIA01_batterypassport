> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c6a/C6A_DOCUMENTATION_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：12432 bytes，SHA256 `b6395e902e02311d38bb036784263e31342c604706f94260f17b405cfe803a1f`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c6a.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C6-A — 文件同步報告

- 日期：2026-11-30
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、refs、Index、Config 都不變）
- 範圍：
  - 以 C4 `docs_consistency.md` 的 22 項為基礎，加上 C5 驗收結果，同步 README.md 和 labelgen/docs 的 6 份文件。
  - 新增「後續正式資訊導入」說明。
  - 唯讀完整性驗證。
- 未執行：
  - 修改程式、測試、產品資料、requirements、pytest.ini、.gitattributes、.gitignore。
  - 啟動 Server 或瀏覽器；安裝套件。
  - 任何 Git 寫入；刪除或搬移證據；C6-B／C6-C。

## 1. 修改前準備

| 項目 | 結果 | 證據 |
|---|---|---|
| 修改前完整性（相對 C5） | 38 項全部 OK：Git、受保護檔案、labelgen、資料、套件，以及 C0～C5 證據與外部備份 | integrity_before.txt、state_before.json |
| Port 8000～8002 | 沒有程序在監聽（本階段不啟動 Server） | — |
| 原始文件備份 | 8 個檔案（7 份文件＋requirements-dev.txt），以 `xb` 模式存成 `.bin` | before/*.bin、before_SHA256.txt |
| 編碼與換行 | 8 個檔案都是 UTF-8、沒有 BOM、只有 LF；修改後維持不變 | docs_check/docs_check.tsv（format） |
| 預計修改的文件與章節、修改原因 | 逐項列在追蹤表 | DOC_TRACKING.md |

## 2. 修改文件清單

| 文件 | 修改前 bytes | 修改後 bytes | +行 | −行 | 主要內容 |
|---|---|---|---|---|---|
| README.md（已追蹤） | 13,009 | 25,592 | 227 | 51 | 系統介紹、版本狀態、目錄、系統架構、三系統啟動、環境變數、Label Generator 功能、後續正式資訊導入、測試數、資料檔、驗收證據、已知限制 |
| labelgen/docs/DESIGN.md | 13,541 | 17,196 | 42 | 5 | 階段狀態 C0～C6；§2／§10.6／§10.8／§11／§12 加「C6-A 註」（CSRF 實際實作、PDF、.gitattributes、測試清單） |
| labelgen/docs/RENDERING.md | 7,641 | 10,757 | 36 | 1 | 標題與驗收狀態、多頁 PDF、新增 §7 實際瀏覽器渲染驗收、四項 NG 的量測限制 |
| labelgen/docs/TEMPLATES_AC.md | 4,354 | 4,701 | 7 | 0 | 驗收狀態、Demo 配置聲明 |
| labelgen/docs/WEB.md | 19,859 | 23,932 | 53 | 8 | 啟動與 BASE_URL 實際用法、完整標頭／CSP、語言規則、/api/meta、CONFIG_INVALID、8 KiB、CSRF 說明、ZIP 預設格式、範圍外、新增 §7 驗收狀態與已知限制 |
| labelgen/docs/BATCH.md | 12,734 | 14,946 | 35 | 0 | NOT TESTED 項目、並行名額與釋放、失敗不交付部分輸出、新增 §11 驗收狀態 |
| labelgen/docs/PRINT.md | 7,724 | 10,175 | 27 | 0 | §0 HTML 列印與多頁 PDF 對照、Ctrl+P 驗證方式、新增 §4 驗收狀態（含另存為 PDF 6 份） |
| requirements-dev.txt | 86 | 86 | 0 | 0 | 未修改（D21，見下方） |

- 完整差異在 docs_check/changes.diff；每個檔案的 SHA256 在 docs_check/changed_files.tsv。
- README.md 中原本仍然正確的 V1／V2 內容都保留：網址與回應、gen_qr、資料規則、pytest basetemp、DEFERRED。
- labelgen/docs 中各階段當時的描述保留原文，過時的地方以「C6-A 註」補充，不改寫歷史。

## 3. 22 項文件問題的處理（詳見 DOC_TRACKING.md）

| 結果 | 項目 |
|---|---|
| FIXED（21 項） | D1～D20、D22 |
| KEPT（1 項） | D21：`requirements-dev.txt` 重複列出 `pillow==13.0.0`（版本相同，不影響安裝）。C6-A 授權第 9 節要求 requirements 不變，所以不刪除；已在 README 安裝方式表寫明「另外再列一次 pillow（版本相同）」。是否刪除留待後續授權。 |

新增發現 12 項（A1～A12），全部在授權的文件範圍內修正：

- A1：README 的「兩個 Server 同時啟動尚未測試」已過時，改為 C5 已驗證。
- A2、A3：README 的共用說明，以及 V2 中文頁的網址範例。
- A4：README 補上 V2-C 已知限制和 favicon 既有行為。
- A5：README 新增「後續正式資訊導入」。
- A6～A8：WEB.md 的啟動與 BASE_URL 用法、ZIP 預設格式、驗收狀態與 O2。
- A9：RENDERING.md 的標題與多頁 PDF。
- A10：TEMPLATES_AC.md 的驗收狀態。
- A11：BATCH.md 的 NOT TESTED、並行名額與驗收狀態。
- A12：PRINT.md 的列印方式對照與驗收狀態。

沒有發現需要修改程式的問題，沒有 STOP 事項。

## 4. README 更新內容

- **系統介紹：**
  - V1（8000）、V2（8001）、V2-C Label Generator（8002）的用途、位址、資料來源和差異。
  - Label Generator 的 QR 指向 V2 產品頁。
  - 三者都是 Demo 版本。
- **版本狀態：**
  - V2-A／V2-B COMPLETE（CLOSED），原本寫的「NOT STARTED」「骨架」已更正。
  - V2-C 的 C0～C5 ACCEPTED，C6-A 進行中，C6-B／C6-C 未開始。
  - 實體驗證：V1 PENDING、V2 NOT STARTED、V2-C PENDING，都維持原判定。
- **專案目錄：** v1、v2（含 docs）、labelgen（app、web、tests、docs）、tools、output、reports（含 v2c），以及共用的 requirements、pytest.ini。
- **系統架構：**
  - 三個獨立程序；Label Generator 唯讀使用 V2 資料。
  - 共用 tools/gen_qr.py；資料環境變數互相隔離。
  - 標籤 QR 指向產品頁的關係。
- **啟動及操作：**
  - 三個 Server 的啟動指令，和 C5 實際執行的指令逐字相同（readme_commands_check.txt）。
  - 英文介面 http://127.0.0.1:8002/、中文介面 http://127.0.0.1:8002/?ui=zh-TW；V1／V2 的 Demo 產品網址。
  - 使用既有的 .venv，沒有新增安裝或部署程序。
- **Label Generator 功能：** 單筆、批量、A／B／C、三種 DPI、中英文、欄位、BASE_URL、PNG／SVG／PDF、單獨 QR、ZIP 與 manifest、多頁 PDF、單筆與批量列印、列印前一致性驗證。
- **測試及驗收狀態：**
  - V1 199、V2 372、Labelgen 904、Full 1475；0 FAIL、0 SKIP；Unraisable 視為錯誤也是 1475。
  - 明確寫出「來自 C4」，C5 沒有重新執行完整 Regression。

## 5. 後續正式資訊導入（README 新章節）

- **產品資料：**
  - 目前是 `v2/data/products.json`，可依現有結構更新；也可以用 `FIA01_V2_DATA_FILE` 和 `FIA01_LABELGEN_DATA_FILE` 指定其他檔案，兩者必須指向同一份資料。
  - 遇到不支援的欄位、缺字或排不下時，屆時再評估是否修改程式。
- **BASE_URL：**
  - 調整方式一：畫面上的 BASE_URL 欄位，每個請求都使用這個值。
  - 調整方式二：`FIA01_LABELGEN_BASE_URL`，決定欄位的預設值，在啟動時讀取。附有只對目前 PowerShell 視窗有效的範例。
  - 優先順序：畫面欄位 ＞ `FIA01_LABELGEN_BASE_URL` ＞ `http://localhost:8001`。`FIA01_BASE_URL` 只用於 gen_qr CLI。
  - 名稱和順序依 `labelgen/app/config.py:21-23,55-70` 及 `labelgen/web/static/app.js:166`，沒有猜測或新增設定。
- **限制：**
  - 只適用現有支援的 URL 格式（最多 200 字元）。
  - 路徑前綴只是網址組成，不等於已支援子路徑部署。
  - 已產生的 QR 不會自動更新，正式 URL 決定後須重新產生標籤。
  - URL 長度會影響 QR 密度和版型適用性：200 字元時 A 版型拒絕、C 版型出現警告。
  - 正式 Server 和手機掃碼必須另外驗收。
- **正式標籤規格：** A／B／C 尺寸、欄位和資料都是 Demo 配置，不代表正式量產規格。

## 6. 文件驗收（docs_check/docs_check.tsv：121 OK／0 NG）

| 檢查 | 結果 |
|---|---|
| Markdown 格式 | ``` 區塊成對；每個表格列的欄數都等於表頭 |
| 中文顯示 | UTF-8、沒有 BOM、沒有 U+FFFD 亂碼；換行仍為 LF |
| 路徑與連結 | 7 份文件中引用的 Repository 路徑（3～29 個／份）全部存在 |
| 設定名稱 | 文件中所有 `FIA01_*` 名稱都在程式中定義 |
| 啟動指令 | 指向實際模組；HOST／PORT 和程式相同；和 C5 實際執行的指令相同 |
| 測試數量 | README 的 199／372／904／1475 等於 C4；沒有殘留 211／410；所有文件中的「N passed／PASS」都是 C4 的數字 |
| 敏感資訊 | 使用者名稱、使用者目錄、email、本機路徑、AppData 的出現次數都沒有增加（README 原本的 `cd <專案根目錄>` 和範例網域維持原樣，沒有新增） |
| 已知限制 | README 完整列出授權第 7 節的 15 項；WEB.md、PRINT.md 也列出實體列印、手機掃描、Ctrl+P |
| 未驗證項目沒有被改判 | 沒有任何一行把實體列印、手機掃描、60 秒逾時、記憶體峰值寫成 PASS 或已完成 |
| Demo 與正式需求 | README「系統介紹」「後續正式資訊導入」、TEMPLATES_AC.md、DESIGN.md 都明確區分 |

## 7. 已知限制（各文件的判定都維持）

| 項目 | 狀態 |
|---|---|
| 實體印表機列印 | PENDING |
| 手機掃描實體標籤 | PENDING（QR 解碼和瀏覽器開啟網址不等於實體手機掃碼） |
| 真實 60 秒逾時 | NOT TESTED |
| 記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| Ctrl+P 實際按鍵 | 以等效方式驗證 |
| O2 中文詳細技術錯誤翻譯 | DEFERRED（本次首次寫入文件：WEB.md §3、§7，README 已知限制） |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION |
| 五份來源不明 PDF | 不納入正式驗收 |
| V1／V2 favicon 404 | 既有行為 |
| 正式產品資訊及圖片、正式 URL | 待取得 |
| 正式標籤規格 | 待確認 |
| 正式部署、LAN／WAN 環境 | 待規劃 |
| StarletteDeprecationWarning | 既有 Warning，說明保留 |

## 8. 完整性（integrity_after.txt：38 項全部 OK）

- **Git：** HEAD `cb1bcbc`、分支、refs、local config 都不變；Index 沒有暫存。
  - 已追蹤檔案的變更：原本已接受的 `.gitattributes`、`pytest.ini`、`requirements.txt`，加上本次的 `README.md`。
- **受保護檔案：** 2204 個，只有 README.md 改變。
- **不變的設定與資料：**
  - requirements（3 個）、pytest.ini、.gitattributes、.gitignore。
  - V1／V2 的 41 個程式、測試、資料檔。
  - 產品資料、tools/gen_qr.py。
- **labelgen：**
  - 只有 docs 的 6 份文件改變。
  - app、web、tests 共 50 個檔案（含 Renderer、QR、版型、Web、所有測試）和 C4／C5 基準逐 byte 相同。
  - 因為只修改文件，依授權沒有重新執行 1475 項 Regression。
- **環境：** Python 3.14.7；pip freeze 等於 C4／C5。
- **歷史證據：** C0～C5 共 14 組都和 SHA256SUMS 相符；外部備份 2 個 ZIP 的 SHA256 相符；C4 的 docs_consistency.md 沒有修改。
- **新的 Git status 項目：** 只有 README.md 和 reports/v2c/c6a/，以及 C5 自己的證據（都列在 c5 的 SHA256SUMS 中）。

## 9. C6-B 待辦（不在本階段處理）

- Git 變更項目分類：C4 盤點時是 2999 項，C6-B 要依最新狀態重新統計。
- 待審查的證據：
  - C5 新增的 715 個證據。
  - 222 個含本機資訊的證據。
  - 15 個大型原始 PDF（約 38.8 MiB）。
  - 約 91.3 MiB 的重複內容副本。
- 待決定的事項：
  - 歷史證據的最終保存方式和外部備份策略。
  - Commit 分組和最終提交清單。
  - D21（requirements-dev.txt 的重複行）是否處理。

## 10. 證據清單

| 路徑 | 內容 |
|---|---|
| C6A_DOCUMENTATION_REPORT.md | 本報告 |
| DOC_TRACKING.md | 22 項追蹤表與 12 項新增發現 |
| before/*.bin、before_SHA256.txt | 修改前的 8 個原始檔及 SHA256 |
| docs_check/changes.diff、changed_files.tsv | 修改前後的差異與 SHA256 |
| docs_check/docs_check.tsv | 文件與程式一致性檢查（121 項） |
| readme_commands_check.txt | README 啟動指令與網址、C5 實際執行紀錄的比對 |
| KNOWN_LIMITATIONS.md | 已知限制清單 |
| state_before.json、integrity_before.txt、state_after.json、integrity_after.txt | 修改前後的完整性比對 |
| tools/ | c6a_state.py、c6a_docs_check.py、c0_state.py |
| SHA256SUMS.txt、FILES.txt | 本目錄所有檔案 |

## 11. 結論

- C6-A 文件同步完成：22 項中 21 項修正、1 項依授權保留並說明；另修正 12 項新發現。
- 文件已和實際程式及 C0～C5 驗收證據一致，並明確區分 Demo 與正式需求；未驗證項目沒有被改判。
- 程式、測試、設定、資料、歷史證據和外部備份都不變；沒有任何 Git 寫入。
- 在此 STOP，等待使用者確認後再授權 C6-B（Git 提交範圍與證據分類）。
