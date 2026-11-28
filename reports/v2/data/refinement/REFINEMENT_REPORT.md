# FIA01 V2-B — Mock Data 提示微調及驗收工具判定改善：驗收報告

- 分支 `feature/v2-demo`，HEAD `5f88987`。
- 沒有執行 add、commit 或 push；Index 沒有變動（`8696431a…`）。
- 證據目錄：`reports/v2/data/refinement/`。既有的驗收證據都沒有被覆蓋（1336 個檔案的 SHA256 前後相同）。

## 1. 結果總表

| 項目 | 結果 | 證據 |
|---|---|---|
| V1 Regression | 199 passed，0 failed，0 skipped，exit 0 | `pytest_v1.txt` |
| V2 Regression | 372 passed（358 + 新增 14） | `pytest_v2.txt` |
| Full Regression | 571 passed（557 + 新增 14） | `pytest_all.txt` |
| Warning | 只有既有的 StarletteDeprecationWarning 一種（每次執行 1 個） | 同上 |
| 既有測試 ID | V1 199／Full 557 全部保留，缺少 0 個 | §4 |
| pip check | No broken requirements found. | `pip_check.txt` |
| Chrome 實測（69 頁） | 74／74 PASS | `rwd_results.txt` |
| Edge 實測（51 頁） | 54／54 PASS | `rwd_results.txt` |
| 實際 HTTP | 第一次 54 PASS／1 FAIL（腳本錯誤，見 §7.3）→ 重跑 55 PASS／0 FAIL；HTTP 500 未測試 | `http_checks.txt`、`http_run2/` |
| 路徑穿越（curl --path-as-is，29 個路徑 × V1/V2） | 58／58 PASS（兩次都是） | `http_run2/traversal_results.txt` |
| 資料隔離（只用 V2 獨有的 Mock 值） | PASS | `http_run2/isolation_values.json` |
| 原始 Browser 紀錄用新規則離線重判 | Chrome 74／74、Edge 32／32，不需人工判定 | `rejudge/browser_verification_rejudged.txt` |
| 反向測試（規則仍抓得到真正的問題） | 規則 20／20；突變資料 5／5 被判 FAIL | `rejudge/` |
| V1 的 42 個 HTTP Response | 42／42 本文相同（R0、development、browser_verification） | `v1_snapshot_compare.txt` |
| 一致性（前後） | 17／17 OK | `post_check.txt` |
| Server、瀏覽器、CDP 收尾 | 正常結束（rc=3，CTRL_BREAK）；Port 已釋放；沒有殘留程序 | `port_process_check.txt` |

## 2. 程式修改（`code_diff.patch`）

| 檔案 | 修改內容 |
|---|---|
| `v2/app/templates/base.html` | 在 Demo 橫幅的 `<p class="demo-notice">` 結尾加入一個空的 `demo_notice_extra` block |
| `v2/app/templates/label.html` | 移除 `<main>` 中的 `<p class="mock-notice">`。改成：`is_mock_data` 為 true 時，在上述 block 中輸出 `<span class="mock-notice" data-mock="true">` |
| `v2/app/i18n.py` | 英文改為 `Mock Data — For demonstration purposes only.`；繁中改為 `模擬資料 — 僅供功能展示使用。` |
| `v2/app/static/css/label.css` | 新增一條規則：`.demo-notice .mock-notice { display: block; }`。文字以獨立一行顯示，顏色、字級和置中都沿用黃色橫幅 |
| `v2/tests/test_mock_data.py` | 把既有測試 `test_mock_notice_only_on_mock_records` 的比對文字改為新文案（測試 ID 不變）；新增 14 個測試（§4） |

- **04160 與錯誤頁：** 這兩種頁面不會覆寫 `demo_notice_extra` block，所以橫幅 HTML 和修改前完全相同（`<p class="demo-notice">V2 Demo — …</p>`）。
- **沒有修改：** V1、產品 JSON（`c3dcf2a4…`）、Model、Repository、Config、`presentation.py`、`main.py`、`error.html`、QR Generator（`590953e4…`）、`DATA_FORMAT.md`、requirements。
- **沒有調整：** NONE／N/A 的樣式、桌面版卡片留白、favicon。

## 3. 畫面結果（修改前後比較）

修改前的截圖是用相同工具、相同寬度、相同的 Chrome／Edge，在修改程式之前擷取的（`screenshots/before_chrome`、`before_edge`）。

**比較圖（`screenshots/compare/`）：**

- `overview_top_{en,zhTW}_{390,1280}.png`：5 筆產品頁面頂端的修改前後對照。
- `full_{sn}_{en,zhTW}_{390,1280}.png`：20 組完整頁面的左右對照。

**Mock 產品（04158、04159、04161、04162）：**

- Mock 提示變成黃色橫幅的第二行，和 Demo 提示之間沒有重疊。
- 原本 `<main>` 中的段落已經移除，提示不會重複出現（頁面文字中只出現 1 次，`[data-mock]` 也只有 1 個）。
- 第二行的顏色（rgb(107,78,0)）、字級（14px）和置中，都和橫幅相同。
- 在所有寬度下，Mock 行都只佔一行（96／96 頁）。
- 英文的 Demo 行在 ≤390px 時，本來就會換成 2 行（V2-A 已是如此）。

**04160（舊格式）：**

- 維持原本單行的 Demo 提示。
- 修改前後的 Chrome 和 Edge 截圖逐像素相同：390 和 1280、中英文，共 8 組。

**主要版型：**

- 105 個產品頁面在修改前後的欄數、卡片寬度、卡片順序、斷點，以及 22 個欄位的高度都相同。
- 唯一的差異是卡片整體上移：手機版（<600px）約 59px，桌面版約 35px。原因是原本 `<main>` 中的 Mock 段落已經移除。
- 04160 的卡片位置沒有移動（0px）。

**RWD：**

- 04158 和 04162 在 360／390／599／600／768／959／960／1280／1920 九種寬度、中英文下，都在 Chrome 和 Edge 測試過。
- 欄數和卡片寬度都和 V2-A 的基準一致。

**其他檢查項目：**

- 沒有水平捲軸，沒有文字截斷、重疊，文字也沒有超出卡片或橫幅。
- 橫幅不會蓋住頁首，也不會蓋住卡片。

**語言選單：**

- 滑鼠開啟和關閉、選擇繁中、鍵盤操作，以及停用 JavaScript 時仍能開啟，全部 PASS。
- 切換到繁中後的 Mock 提示文字，依資料檔判定：04158 = 新的繁中文案；04160 = 沒有提示。

## 4. 測試

新增 14 個測試（`v2/tests/test_mock_data.py`）：

| 測試 | 數量 | 驗證內容 |
|---|---|---|
| `test_mock_notice_is_second_line_of_demo_banner` | 8（4 筆 Mock × 中英文） | 橫幅 HTML 完全等於「Demo 文字 + Mock span」；Mock 文字、`mock-notice` 和 `data-mock` 各只出現 1 次；`<main>` 中沒有重複；8 張卡片、22 個欄位 |
| `test_legacy_04160_demo_banner_stays_single_line` | 2 | 04160 的橫幅只有 Demo 文字，HTML 和修改前相同 |
| `test_error_pages_demo_banner_single_line_without_mock` | 2 | 404 和 503 頁面維持單行橫幅，沒有 Mock 提示 |
| `test_old_mock_notice_text_removed` | 1 | 舊的長文案和 `<p class="mock-notice">` 都不再出現 |
| `test_mock_notice_css_keeps_banner_style` | 1 | CSS 中只有一條 `.mock-notice` 規則（display:block）；橫幅原本的底色、文字色、字級、置中和內距都保留 |

- **測試 ID 比對：** 和 `development/pytest_*.txt` 相比，V1 缺少 0 個、新增 0 個；Full 缺少 0 個、新增 14 個（就是上表的 14 個）。
- **pytest 輸出中的 `ERROR fia01:…` 行：** 這是 503／500 測試刻意觸發的 log 擷取，不是測試錯誤。

## 5. HTTP、路徑穿越、隔離（`http_run2/`）

**產品頁（V2）：** 5 筆產品 × 3 種語言參數都是 200。每頁都檢查：

- 22 個欄位和 JSON 一致，NONE／N/A 的數量正確。
- 橫幅 HTML 完全等於預期：Mock 產品是兩行，04160 是單行。
- 舊文案不存在。
- 安全標頭齊全，沒有 Set-Cookie。

**錯誤頁：**

- 404 頁的回顯完全等於跳脫後的訪客輸入，沒有洩漏。
- 404 頁面（含繁中）維持單行橫幅。
- 405 頁面沒有洩漏。

**CSS：** 回應內容和磁碟上的檔案逐 byte 相同。

**路徑穿越：**

- 29 個原始路徑 × V1／V2，全部是 404。
- 沒有檔案內容標記，回應本文也不等於任何真實檔案。
- Server log 都能找到對應的請求紀錄。

**隔離：**

- 只使用 33 個 V2 獨有的 Mock 值；另外檢查 8 個提示標記（`mock-notice`、`data-mock`、新舊文案、`模擬資料`、`V2 Demo`）。
- 在 15 個 V1 頁面上都沒有出現。

**原始資料：** HTTP 標頭和本文以 `.bin` 保存並記錄 SHA256，保留 CRLF（`http_raw/`、`traversal_bodies/`）。

**HTTP 500：** 未測試。不修改程式就無法觸發，這次沒有授權修改程式來測試它。

## 6. 頁數、互動數與 PASS 項數的對應

| 瀏覽器 | 頁數 | 判定的頁面 | 未判定的輔助頁 | 互動 | PASS 項數 |
|---|---|---|---|---|---|
| Chrome（本次） | 69 | 64 = V2 產品 57 + V1 5 + V2 404 2 | 5（4 個 `lang_closed_*`、`kbd_start`） | 10 | 64 + 10 = **74** |
| Edge（本次） | 51 | 48 = V2 產品 48 | 3（2 個 `lang_closed_*`、`kbd_start`） | 6 | 48 + 6 = **54** |
| Chrome（browser_verification） | 69 | 64（同上） | 5 | 10 | **74** |
| Edge（browser_verification） | 30 | 28 | 2 | 4 | **32** |

**各類頁面的組成：**

- **Chrome 的 V2 產品頁（57 頁）：**
  - 5 筆產品 × 中英文 × 390／1280 = 20 頁。
  - 04158 和 04162 × 其餘 7 種寬度 × 中英文 = 28 頁。
  - 和 V2-A 對照的 `v2_product_*`：5 頁。
  - `rwd_v2_*`：4 頁。
- **Edge 的 V2 產品頁（48 頁）：** 20 + 28 頁。這次 Edge 也測試了全部九種寬度，所以從 30 頁增加到 51 頁。
- **輔助頁：** 這些是互動測試的起始頁，結果算在對應的互動項目中，不另外計算 PASS。

**互動項目：**

- **Chrome（10 項）：** 4 組語言選單測試（每組包含「開啟／關閉」和「選擇繁中」2 項），加上鍵盤操作 1 項、停用 JavaScript 1 項。
- **Edge（6 項）：** 2 組語言選單測試（04158@390、04160@390），加上鍵盤操作 1 項、停用 JavaScript 1 項。

## 7. 驗收工具判定改善

### 7.1 規則

這次沒有移除或放寬任何既有的檢查。

| # | 問題 | 改善後的判定 | 實作位置 |
|---|---|---|---|
| R1 | URL 百分比編碼大小寫 | 只有 `%XX` 中的十六進位字元不分大小寫（RFC 3986 6.2.2.1），其他字元仍然必須完全相同。另外必須在 Server log 中找到對應請求；這原本只供參考，現在改成必要條件 | `tools/v2r_http.py` |
| R2 | 404 回顯與實際洩漏 | 先確認回顯完全等於 `html.escape(輸入[:64])`（V1 用 `<dd>`，V2 用 `<dd class="value">`），排除回顯後再檢查 LEAK 清單。整個本文（含回顯）仍然要檢查檔案內容標記，也不能和真實檔案相同 | 同上 |
| R3 | 隔離誤判 | 排除在 V1 資料或 V1 程式中也會出現的值（例如 `2026-12-01`、`3.6`、序號），只用 33 個 V2 獨有的值來比對，另外檢查 8 個提示標記。清單見 `isolation_values.json` | 同上 |
| R4 | favicon 404 | 只接受「瀏覽器自己對同一來源的 `/favicon.ico` 請求，結果為 404」這一種網路錯誤；其他任何 Console 訊息都判定 FAIL。另外，刻意測試 404 的頁面，主文件本身的 404 屬於預期 | `tools/v2r_analyze.py`、`tools/v2r_cdp.mjs` |
| R5 | 04160 的 Mock 條件 | 每筆產品是否應該有 Mock 提示，以及語言切換互動的預期提示文字，都依資料檔的 `is_mock_data` 判定（`tools/v2r_expect.json`），不寫死在腳本中 | 同上 |

### 7.2 複驗受影響的項目

- **原始 Browser 紀錄（`browser_verification/cdp_results_{chrome,edge}.json`）：**
  - 原始資料不修改，用新規則離線重判。
  - 原本 3 筆 FAIL（favicon × 2、04160 互動 × 1），現在自動判為 PASS。
  - 結果：Chrome 74／74、Edge 32／32。
  - 新規則同時把 Console 檢查擴大到 404 頁，這 2 頁也是 PASS。
- **HTTP、路徑穿越、隔離：** 在修改後的實際 Server 上用新規則重新測試（§5）。
- **反向測試：**
  - `rejudge/negative_controls.txt`：20 條規則都能抓到對應的真正問題，例如：回顯以外的 `products.json`、沒有跳脫的回顯、被正規化的路徑、500 的 favicon、CSS 的 404、JS 例外、一般頁面的 404。
  - `rejudge/negative_controls_browser_mutated.txt`：對修改後結果的副本做 5 種破壞，5 種都被判定 FAIL。
    - 04160 出現 Mock 提示
    - Mock 產品缺少 Mock 提示
    - 提示重複出現
    - 其他 Console 錯誤
    - 04160 互動出現 Mock 提示

### 7.3 本次的原始 FAIL

全部保留。

1. **`http_checks.txt`：V1「404 traversal」1 筆 FAIL。**
   - 我的 R2 第一版只認得 V2 的 `<dd class="value">`，V1 的 `<dd>` 回顯 `products.json` 因此被當成洩漏。
   - 修正腳本後輸出到 `http_run2/` 重跑：55 PASS／0 FAIL。
   - 說明見 `http_checks_fail_analysis.txt`。
2. **修改前的對照執行（`cdp_results_before_chrome.json`、`before_edge.json`）。**
   - 腳本是依新文案判定互動結果，而修改前的頁面還是舊文案，所以「選擇繁中」在 Mock 產品上記錄為 false：Chrome 3 項、Edge 1 項。
   - 這是預期的結果，可以證明修改前的頁面確實沒有新文案。
   - 這兩次執行只用來對照，不算在驗收 PASS 項數中。

## 8. 一致性（`pre_check.txt`、`post_check.txt`）

- V1 的 18 個檔案、必須維持不變的 18 個檔案、QR 輸出 14 個檔案、既有證據 1336 個檔案：前後 SHA256 都相同。
- V2 只有 5 個獲授權的檔案有變動。
- Git：branch、HEAD、Index、cached（空）、tags、branches、本地 Git 設定都沒有變動。
- V1 的 42 個回應：
  - 和 development、browser_verification 相比，狀態、本文和標頭都相同（42／42）。
  - 和 R0 相比，本文 42／42 相同；只有 CSS 的標頭不同，這是既有的已知差異。

## 9. 建議與限制

- **`DATA_FORMAT.md` 措辭（建議）：** 第 77 行寫的是「頁面會加上『Mock Data』提示」，但繁中頁面現在顯示「模擬資料」。這份文件不在本次授權範圍內，所以沒有修改；建議下次一併調整措辭。
- **favicon：** 仍然沒有 favicon（不在本次範圍）。
- **測試環境：** 只測試了 Chrome 和 Edge 的 headless 模式；沒有測試實體手機掃碼、Safari 或 Firefox。

## 10. 檔案索引

- **狀態與差異：**
  - `pre_check.txt`、`pre_state.json`、`post_check.txt`、`post_state.json`
  - `before_files/`（修改前的檔案副本）、`code_diff.patch`
- **測試：** `pytest_{v1,v2,all}.txt`、`pip_check.txt`
- **Browser：**
  - `cdp_results_{chrome,edge}.json`（本次）、`cdp_results_before_{chrome,edge}.json`（修改前對照）
  - `rwd_results.txt`
  - `screenshots/{chrome,edge,before_chrome,before_edge,compare}/`
  - `before_after_compare.txt`
- **HTTP：**
  - `http_checks.txt`、`http_raw/`、`traversal_bodies/`、`traversal_results.txt`、`isolation_values.json`（第一次執行）
  - `http_checks_fail_analysis.txt`
  - `http_run2/`（重新執行）
- **重判與反向測試：** `rejudge/`
- **V1 快照：** `snapshot_v1/`、`v1_snapshot_compare.txt`
- **Server log：** `server_logs/*.log.bin`（保留 CRLF）、`*.ctl.txt`、`SHA256SUMS.txt`
- **收尾：** `port_process_check.txt`
- **工具：** `tools/`（本次使用的驗收腳本和預期值檔）
- **校驗：** `SHA256SUMS.txt`（本目錄所有檔案）
