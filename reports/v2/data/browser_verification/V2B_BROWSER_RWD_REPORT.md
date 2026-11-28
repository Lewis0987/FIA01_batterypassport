# FIA01 V2-B Mock Data — Browser／RWD 實際驗收報告

- 日期：2026-11-28
- 驗收基準：未提交的 V2-B 程式（HEAD `5f88987`，8 個修改檔、2 個新增檔）。內容和開發驗收時逐 byte 相同：
  - `git diff` 等於 `development/git_diff.patch`
  - 2 個新檔的內容和 `new_files_content.txt` 一致
- 本次沒有修改任何程式、CSS、HTML、JSON 或測試。程式和測試都沒有變動，所以依指示沒有重跑 557 項 Regression。
- 結果判定原則：以下各表都同時列出「原始結果」和「判定後結果」。原始 FAIL 紀錄全部保留在各結果檔中，判定理由另外寫在 `*_fail_analysis.txt`。

## 1. 總結

| 項目 | 原始結果 | 判定後 | 證據 |
|---|---|---|---|
| Chrome 瀏覽器（69 頁、10 項互動） | 72 PASS／2 FAIL | 74／74 PASS | `rwd_results.txt`、`rwd_fail_analysis.txt`、`cdp_results_chrome.json` |
| Edge 瀏覽器（30 頁、4 項互動） | 31 PASS／1 FAIL | 32／32 PASS | 同上、`cdp_results_edge.json` |
| 實際 HTTP（V1／V2） | 52 PASS／3 FAIL／1 NOT TESTED | 55 PASS／1 NOT TESTED（HTTP 500） | `http_checks.txt`、`http_checks_fail_analysis.txt`、`http_raw/` |
| 路徑穿越（`curl.exe --path-as-is`，2 × 29 個路徑） | 46 PASS／12 FAIL | 58／58 PASS | `traversal_recheck/` |
| QR、資料更新、503、隔離 | 136 PASS／0 FAIL | 136／136 PASS | `qr_and_data_update_checks.txt`、`qr/`、`data_update/` |
| V2-A 版型（04160 舊格式頁） | 和 V2-A 截圖**逐像素相同** | — | `screenshots/compare/pixel_compare.txt` |
| 一致性（驗收前後） | 19／19 OK | — | `pre_check.txt`、`post_check.txt`、`v1_snapshot_compare.txt` |
| Server、Browser、CDP 結束，Port 釋放 | PASS | — | `port_pid_check.txt` |

功能面沒有發現問題，所有 FAIL 都來自檢查腳本本身的條件，或是 V2-A 已接受的既有限制（見第 8 節）。

**Mock 提示建議調整樣式**，詳見第 5 節。這屬於 UI 判斷，等你決定。

## 2. 環境與方法

- Server：
  - V1 `127.0.0.1:8000`，V2 `127.0.0.1:8001`
  - 使用原有的 uvicorn 指令，只監聽 Loopback，不使用 `--reload`
  - 先用預設資料啟動，再把 V2 改成以 `FIA01_V2_DATA_FILE` 指向 scratchpad 中的暫存 Fixture 重新啟動（同一個 Port）
  - 結束時一律用 CTRL_BREAK 正常關閉（rc=3，和 V2-A 相同）
- 瀏覽器：Chrome 156.0.8078.81、Edge 158.0.4370.45，都以 headless 模式和全新的 profile 執行。
- 測試方式：沿用 V2-A 的 CDP 方法（`Emulation.setDeviceMetricsOverride`，deviceScaleFactor 1，寬度小於 600 時視為行動裝置），每頁擷取完整頁面截圖。
- 驗證腳本放在 scratchpad，不屬於專案程式：`v2b_cdp.mjs`、`v2b_http.py`、`v2b_qr_update.py`、`v2b_rwd_analyze.py`、`v2b_bv_check.py` 等。
- **預期值的來源：** 所有頁面都和 JSON 資料檔比對。預期值由 `v2b_expect.py` 依照 DATA_FORMAT.md 的規則獨立計算，不呼叫 app 的程式，避免用程式自己的輸出驗證自己。

## 3. 五種情境的畫面驗收（Chrome 和 Edge 都有）

每一頁都檢查以下項目：

- HTTP 200，實際 viewport 等於要求的寬度。
- 8 張卡片，順序和 V2-A 相同。
- 22 個欄位的狀態、文字和清單項目都和 JSON 一致（DOM innerText 依 `pre-line` 規則比對）。
- 無水平捲軸。
- 卡片之間、欄位之間、dt／dd 之間沒有重疊。
- 文字不超出卡片，沒有被裁切，也沒有使用 ellipsis。
- 頁首沒有重疊。
- `lang` 屬性正確，V2 Demo 提示正確。
- Mock 提示只出現在 Mock 資料頁，可見，位於卡片之前，並且不和其他元素重疊。
- 沒有外部請求、Cookie、Script 或圖片。

| S/N | 情境 | 寬度 × 語言 | 結果 |
|---|---|---|---|
| 04158 | 20 個欄位有資料 | 9 種寬度 × 中英文（Chrome）；360、390、1280、1920 × 中英文（Edge） | PASS |
| 04159 | 部分資料 | 390、1280 × 中英文 | PASS |
| 04160 | 舊格式，18 個 N/A，有 V2 Demo 提示、沒有 Mock 提示 | 390、1280 × 中英文 | PASS |
| 04161 | 4 個 NONE、其餘為 null，`label_version` 顯示「0」 | 390、1280 × 中英文 | PASS |
| 04162 | 413 字長文字（含換行）、中英混合、63 字長料號 | 9 種寬度 × 中英文（Chrome）；360、390、1280、1920 × 中英文（Edge） | PASS |

截圖在 `screenshots/chrome/p_<S/N>_<en|zhTW>_<寬度>.png`，Edge 則在 `screenshots/edge/`。

**RWD 版面：** 每種寬度的欄數、卡片寬度和斷點，都和 V2-A refinement 的結果一致：

- 959px 以下為 1 欄
- 960px 以上為 2 欄
- 599px 和 600px 的邊界正確

**頁面高度（Chrome，en）：**

| 頁面 | 390px | 1280px |
|---|---|---|
| 04160 | 2197px | 1339px |
| 04158 | 2400px | 1487px |
| 04162 | 2869px | 1724px（360px 時 2973px） |

**長文字的實際呈現：**

- `disposal_recycling` 原文的換行保留在中英文段落之間。
- 63 字的長料號在 360px 時會在字元之間斷行（V2-A 原有的 `overflow-wrap: anywhere`），不會撐出水平捲軸。
- 清單項目逐項顯示，項目之間有間距。

**語言選單：**

- 滑鼠開啟和關閉：04158 在 390px 和 1280px、04162 在 360px、04160 在 390px，都正常。
- 選擇繁體中文後會導向 `?lang=zh-TW`，S/N 不變，Mock 提示也跟著變成中文。
- 下拉選單展開時位於 Mock 提示之上（z-index 10），不會被遮住。
- 鍵盤操作：Tab、Enter、Space 都正常。
- 關閉 JavaScript 後選單仍可使用。

## 4. V2-A／V2-B 比較

- **`/FIA01/9875513-04160` @390：** V2-A 和 V2-B 的截圖**逐像素相同**，證明 V2-A 的主要版型沒有改變。
- 其他 4 筆因為資料變多或有 Mock 提示，頁面變長，這是預期的差異。
- 比較圖放在 `screenshots/compare/`：
  - `v2a_v2b_04160_390.png`
  - `v2a_v2b_04158_{en,zhTW}_{390,1280}.png`

## 5. Mock Data 提示：現況與建議（本次未修改）

**現況**（`mock_notice_{en,zhTW}_{390,1280}.png`）：

- 一般段落文字，16px、字重 400、深色字（對比度 13.98:1），直接放在灰綠色的頁面背景上。
- 沒有底色、邊框和內距，靠左對齊。
- 位置在 V2 Demo 黃色橫幅的下方、第一張卡片的上方。

**評估：**

- 文字清楚可讀，位置正確，這兩點符合要求。
- 但它的樣式和頁面內文相同，看起來不像「提示」：
  - 在 390px 時，容易被當成頁面說明文字。
  - 在 1280px 時，只有一行、靠左，比 V2 Demo 橫幅更不顯眼。
- 「這是虛構資料」比「這是 Demo」更重要，目前的視覺層級剛好相反。

**建議（擇一，需要另外授權修改 `label.html`／`base.html`／`label.css`）：**

1. **（建議）整合到既有的 Demo 提示橫幅：** 在 Mock 頁面的黃色橫幅中加上第二行「Mock Data — …」，沿用相同的底色、字色和置中樣式，一個區塊說清楚。
   - 要做到這點，需要讓 `base.html` 的橫幅區塊可以接收 `is_mock_data`，這不在 V2-B 的授權範圍內。
2. 保留現在的位置，但加上獨立樣式，例如淡色底、左側色條、內距、置中，讓它和內文明顯區分。只需要修改 CSS 和 `label.html`。

## 6. QR Code 實測

使用原有的 `tools/gen_qr.py`（SHA `590953e4…`，沒有變動），輸出到 scratchpad 的獨立目錄，複本放在 `qr/`。

- 5 筆 S/N 的 URL 都是 `http://127.0.0.1:8001/FIA01/<S/N>`，規則和以前相同。
- 用預設 BASE_URL 產生的 04158 PNG 和 SVG，和既有的 `output/qr/` 檔案**逐 byte 相同**。
- 解碼方式（5 筆都成功）：
  - PNG：zxing-cpp
  - SVG：既有測試使用的 segno path 解析器
  - SVG：用 Chrome 實際渲染後截圖再解碼
- 用解碼出的 URL 送 HTTP 請求：回應 200，22 個欄位都和資料一致。用 Chrome 開啟，畫面也正確（`screenshots/qr_open/`）。
- **資料更新（同一個 URL，不重新產生 QR）：** 修改 Fixture 中 04158 的 model、04159 的 label_version、04160 的 voltage 後，同一個 URL 馬上顯示新值，不需要重啟 Server。QR 檔案的 SHA 沒有改變，解碼結果也相同（`screenshots/update/`）。
- 這次只用瀏覽器開啟 URL，**不算實體手機掃碼驗收**。

## 7. 實際 HTTP 與 503 驗收

**正常資料：**

- V1／V2 的 5 筆 × 3 種語言參數都回應 200，安全標頭都正確，沒有 Set-Cookie。
- V2 的 22 個欄位、N/A 和 NONE 的數量都和 JSON 一致。
- 無效的語言參數會改用英文。
- CSS 回應的 bytes 和磁碟檔案相同。
- 無效產品、錯誤類別、docs、openapi、redoc 都回應 404。
- POST、PUT、DELETE 都回應 405。
- V1 頁面上沒有出現任何 V2 Mock 資料的字串。

**錯誤資料**：使用 Fixture，並以 `FIA01_V2_DATA_FILE` 指定給實際 Server。共測試 5 種錯誤：

1. JSON 語法錯誤
2. 空白文字
3. 未定義的 key
4. 重複的產品識別
5. 重複的 JSON key

每一種都驗證了以下結果：

- 5 筆 × 中英文都回應 503。不存在的 S/N 也回應 503，代表整個檔案在查詢之前就被拒絕。
- 頁面上沒有任何欄位，也沒有舊資料或部分資料（逐一比對 Fixture 中的所有字串）。
- 沒有洩漏錯誤細節。詳細原因只出現在 Server 主控台（`server_logs/server_v2_fixture.log.bin`）。
- 同時間 V1 的 5 筆都回應 200，資料正確。
- 把資料修正後，同一個 URL 恢復 200，不需要重啟。

最後把 Fixture 還原成正常的 Mock 資料，畫面也恢復原值（`screenshots/error503/`、`screenshots/recovered/`）。

**HTTP 500：NOT TESTED。** 不修改程式就無法觸發，已由 TestClient 測試涵蓋。

**路徑穿越：** 用 `curl.exe --path-as-is` 送出 2 × 29 個原始路徑，並加入 V2 Mock 資料的特徵字串。

- 全部回應 404。
- 沒有回傳任何資料、程式或範本的內容，回應內容也不等於任何實際檔案。
- 58 筆都和 Server log 吻合。

## 8. FAIL 紀錄與判定（原始紀錄保留）

| 來源 | FAIL | 原因 | 判定 |
|---|---|---|---|
| `http_checks.txt` | V1／V2「404 traversal (client-normalized)」 | httpx 送出前會先把 `..` 正規化，Server 實際收到的是 `/data/products.json`。404 頁只是回顯訪客輸入的 `products.json` 這個字（已 escape），沒有任何資料內容。和 V2-A 的情況相同 | PASS |
| `http_checks.txt` | V1「no V2 Mock value」 | 比中的字串 `2026-12-01` 是 V1 04159 自己的 Label Date，剛好和 V2 的 Mock 製造日期相同。排除 V1 自己的資料後，重新比對 30 個字串，結果是 0 筆 | PASS |
| `traversal_recheck_results.txt` | 12 筆 | curl 把 `%2e`、`%2f`、`%5c` 改寫成大寫（大小寫不同但意義相同，見 RFC 3986 6.2.2.1）。其他條件都通過，和 V2-A 的情況相同 | PASS |
| `rwd_results.txt` | Chrome／Edge 的 `p_04158_en_390` | 瀏覽器第一次載入頁面時，自動請求 `/favicon.ico` 而得到 404。這是 V2-A 已接受的限制 | PASS |
| `rwd_results.txt` | `mouse select zh-TW 04160` | 我寫的條件要求頁面有 Mock 提示，但 04160 是舊格式，本來就不應該有。實際行為正確 | PASS |

## 9. 一致性

- 驗收前後的 SHA256 完全相同：
  - V2-B 程式 10 個
  - V1 全部 18 個檔案
  - V2 全部 24 個檔案
  - 受保護檔案 15 個
  - `output/qr` 14 個
  - 既有證據 984 個
- 資料檔：V1 為 `a18b5f53…`，V2 為固定基準 `c3dcf2a4…`。資料更新測試全程都只修改 scratchpad 中的 Fixture。
- Git：HEAD `5f88987`、分支 `feature/v2-demo`、Index `8696431a…` 都沒有變動。暫存區是空的，沒有新增 tag 或分支，也沒有 `index.lock`。
- V1 的 42 個回應：
  - 和 R0 比對：Body 42 個相同，標頭只有 CSS 的 ETag 和 Last-Modified 不同（既有差異）
  - 和 V2-A 提交後的快照、V2-B 開發時的快照比對：Body 和標頭都 42／42 相同
  - 快照工具輸出的 `RuntimeError: injected` 是工具刻意注入、用來擷取 500 回應的，屬於正常輸出。
- 原始 bytes 的證據都存成 `.bin`（Git 屬性為 `-text`，不會被轉換），並記錄 SHA256：
  - `server_logs/*.log.bin`（CRLF 原樣保存）
  - `http_raw/*.bin`
  - `data_update/raw/*.bin`
  - `traversal_recheck/bodies/*.bin`
  - 文字檔一律以 LF 寫入。

## 10. 已知限制與觀察

1. **Mock 提示樣式不夠醒目：** 建議修改，見第 5 節。
2. **NONE 和 N/A 外觀相同：** 都使用灰色的 `value-empty` 樣式（V2-A 已驗收的設計），只能靠文字區分。如果要讓兩者在視覺上有區別，需要另外決定。
3. **桌面版有空白：** 960px 以上的 2 欄 grid 中，同一列的卡片高度不同，較短的卡片下方會留白（例如 04162 的「認證資訊」）。這是 V2-A 的版型，不是錯誤。
4. **長料號斷行位置：** 在 360px 時會在字元之間斷開，例如 `…QRSTU` / `V/REV…`。內容完整，但斷行位置不一定落在符號上。
5. **沒有 favicon：** 瀏覽器第一次載入時會出現一筆 404 Console 紀錄（V2-A 已接受）。
6. **HTTP 500 未測試**，實體手機掃碼也沒有驗收。
7. 只做 Chrome 和 Edge 的 headless 驗收，沒有測試 Safari、Firefox 或實體裝置。

**STOP**：等待人工確認畫面。
