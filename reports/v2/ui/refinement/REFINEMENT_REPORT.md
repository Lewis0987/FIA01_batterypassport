# V2-A UI 版型微調報告

日期：2026-11-28　Branch：`feature/v2-demo`　HEAD：`c93a3e2`（V2-A 及本次微調都尚未 Commit）

## 0. 設計依據與限制

- 需求中提到的「第 1 張參考圖」「第 2 張圖」，**沒有出現在我可讀取的對話內容中**，所以這次是依需求文字逐項實作：
  - 淡灰綠背景、白底圓角卡片、青綠色粗體標題
  - 欄位改為名稱在上、數值在下
  - FIA01 放大加粗
  - 弱化 N/A
  - 移除卡片圖示
- 如果與參考圖有出入，請補充說明。
- 開發前確認（`pre_check.txt`）：
  - V2-A 程式與 `development/git_diff.patch`、`new_files_content.txt` 逐 byte 相同。
  - R3 中非 V2-A 的 99 項一致。
  - Port 都沒有被占用。

## 1. 修改檔案（V2 展示層，差異見 `refinement_diff.patch`）

| 檔案 | 修改內容 |
|---|---|
| `v2/app/static/css/label.css` | 新配色：背景 `#eef4f2`、青綠 `#0b7a70`；欄位改為上下排列；移除每列分隔線；Product Type 主值放大；N/A 弱化；卡片改為白底、圓角 14px、淡陰影、不加邊框 |
| `v2/app/templates/label.html` | 移除卡片外的 `h1.product-title`；卡片標題移除圖示；欄位從 `field-row` 改為 `field`（`dt` 在上、`dd` 在下）；Product Type 加上 `field-primary` |
| `v2/app/templates/error.html` | 配合新的欄位結構（`field-row` 改為 `field`），標題移除 `<span>` |
| `v2/app/templates/_icons.html` | 移除 8 個已不使用的卡片圖示，只保留語言選單用的 globe 和 chevron |
| `v2/app/presentation.py` | `CARD_LAYOUT`／`CardView` 移除不再使用的 icon 欄位；新增 `PRIMARY_FIELD = "product_type"` |
| `v2/app/main.py` | 模板全域變數新增 `primary_field`（只有這一處修改） |
| `v2/tests/test_ui_v2.py` | 修改 1 個斷言，新增 6 項測試（見第 3 節） |

**沒有修改**：

- `base.html`、`i18n.py`、`__init__.py`、`test_routes.py`、`test_version_isolation.py`
- V1、JSON、Model、Repository、Config、`gen_qr.py`、requirements、`pytest.ini`、README、`.gitattributes`、Git Config

N/A、NONE、有效 0 值的規則都沒有變動。

## 2. 視覺調整內容

1. **Mobile-first 卡片**：卡片為白底、圓角 14px，內距 18px／20px，卡片間距 14px（桌面 16px）。頁面背景為淡灰綠 `#eef4f2`。
2. **卡片標題**：青綠色 `#0b7a70`、粗體、1.0625rem，不加圖示，標題下方不加分隔線。
3. **欄位**：
   - 名稱在上：0.8125rem，顏色 `#5d6d72`。
   - 數值在下：1.0625rem、粗體，顏色 `#17262b`。
   - 欄位之間用 14px 間距區隔，不畫線。
4. **Product Identification**：
   - 「Product Type」為欄位名稱，**FIA01 以 1.75rem 粗體**顯示，是全頁最大的數值。
   - Product S/N 在它下方。
   - 卡片外重複的「FIA01 9875513-04158」標題已移除。
5. **有效資料與 N/A 的層級**：
   - 有效資料：粗體 700，深色。
   - N/A／NONE：一般字重 400，顏色 `#687579`。
   - 對比度測試：N/A 對白底 ≥ 4.5:1，仍清楚可讀；有效資料的對比高於 N/A。
6. **圖示**：卡片標題的圖示全部移除，只保留語言選單的地球與箭頭（共 2 個 inline SVG）。
7. **保留項目**：
   - ETICA Header（白底，文字改為深色）
   - 語言選單：外框改為膠囊形，目前語言以青綠粗體標示
   - Demo 提示列
   - Footer
8. **8 張卡片、22 個欄位全部保留**，順序不變。
9. **RWD**：小於 600px 單欄；600～959px 單欄置中，最寬 640px；960px 以上雙欄，最寬 1040px，斷點不變。

## 3. 測試

### 3.1 修改的斷言（1 處）

| 測試 | 修改前 | 修改後 | 理由 |
|---|---|---|---|
| `test_no_external_resources` | `<svg>` 數量 ≥ 9（8 個卡片圖示＋語言選單） | 全頁 `<svg>` = 2，且都位於語言選單內；沒有 `<use>` | 需求 7 要求移除卡片圖示；外部資源的檢查（http、https、script、img、iframe、@import、url()、只有本地 stylesheet）全部保留 |

### 3.2 新增的測試（6 項）

1. `test_fields_are_stacked_name_then_value`：22 個欄位都是 `<dt>` 名稱緊接在 `<dd>` 數值之上，而且不再有 `field-row`。
2. `test_product_type_is_primary_value`：FIA01 為 `field-primary`，全頁只有一個；S/N 排在它之後。
3. `test_no_duplicate_identification_title_outside_cards`：卡片外沒有 Type 或 S/N，沒有 `h1`；S/N 只出現一次。
4. `test_card_titles_have_no_icons`：卡片標題只有純文字（以 zh-TW 驗證 8 個標題）。
5. `test_refined_visual_tokens`：CSS 有淡灰綠背景、青綠粗體標題、主值 1.75rem、N/A 為 muted 色 400 字重，且沒有每列分隔線。
6. `test_quiet_colors_stay_readable`：依 WCAG 計算，N/A、欄位名稱、青綠標題、內文對白底的對比都 ≥ 4.5:1，且內文對比高於 N/A。

### 3.3 Regression（`pytest_*.txt`、`pip_check.txt`）

| 執行 | 結果 | exit code |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | **254** passed（248 + 6），1 warning | 0 |
| Full | **453** passed（447 + 6），1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。
- Warning 只有既有的 StarletteDeprecationWarning 一種。

### 3.4 一致性（`sha256_and_snapshot_check.txt`）

- V1 的 18 個檔案與 R3 一致。
- R3 有變動的 9 項，都是 V2-A 已授權修改的檔案，與微調前相同。
- 以下檔案的 SHA256 都沒有變動：
  - 兩份 `products.json`（a18b5f53…）
  - `gen_qr.py`（590953e4…）
  - `models.py`、`repository.py`、`config.py`
  - `.gitattributes`
- 既有的 404 個驗收證據檔都沒有變動。
- **V1 的 42 個 HTTP Response**：

| 比對對象 | Body 逐 byte | Status | 標頭 |
|---|---|---|---|
| R0 | 42/42 | 42/42 | 41/42 |
| A0 Post-Commit | 42/42 | 42/42 | 42/42 |

  與 R0 的標頭差異只有 CSS 的 ETag 和 Last-Modified，原因與 A0 時相同。

## 4. 實際瀏覽器及 RWD 驗收

方法與 browser_verification 階段相同：

- 使用 Chrome 156（完整測試）與 Edge 158（子集合），以 headless 模式加 CDP 設定精確 viewport。
- 每一頁實測 `innerWidth`，全部等於指定寬度。

**雙 Server**

- 指令與上一階段相同，只綁定 127.0.0.1，沒有使用 `--reload`。
- V1：PID 12172（啟動器 57156）。V2：PID 60088（啟動器 55748）。
- 10:35:16 啟動，結束時以 CTRL_BREAK 正常停止，log 顯示 Application shutdown complete。
- 停止後確認（`port_pid_check.txt`）：
  - 4 個 PID 都已結束
  - 8000／8001／9222／9223 都沒有 LISTENING
  - 測試用瀏覽器程序殘留 0 個

**RWD 結果（`rwd_results.txt`）**

- V2 的 9 種寬度（360、390、599、600、768、959、960、1280、1920）× en、zh-TW，共 18 頁全部 PASS：
  - 960px 以下為單欄，960px 以上為雙欄。
  - 沒有水平捲軸、卡片重疊、文字截斷、圖示變形。
  - Header 與語言選單不互相遮擋。
  - 8 張卡片順序正確，22 個欄位中 18 個 N/A。
  - 全頁只有 2 個 SVG。
  - 沒有外部請求，也沒有 Cookie。
- 5 筆產品在 V1、V2 都正確。404 錯誤頁 PASS。
- V1 的 6 頁都 PASS，版型沒有改變。

**語言選單**

- Chrome 6 項互動、Edge 4 項互動都 PASS：滑鼠展開與收合、選擇繁中後保留 Type 和 S/N、鍵盤 Tab／Enter／Space、停用 JavaScript 仍可操作。

**HTTP 實測（`http_checks.txt`）**

- 50 PASS、2 FAIL、2 NOT TESTED，與上一階段相同。
- 2 筆 FAIL 是路徑穿越項目，判定說明見 `browser_verification/http_checks_traversal_note.txt`。
- **路徑穿越補測仍列為待辦，沒有因為這次微調而取消。**
- 503／500 為 NOT TESTED，以 TestClient 測試的結果為準。

**Console**：只有預期內的訊息，分別是 `/favicon.ico` 404，以及 404 測試頁本身的文件 404。

## 5. 截圖（`screenshots/`）

| 內容 | 路徑 |
|---|---|
| **微調前後對照（手機英文）** | `compare/before_after_v2_en_390.png` |
| **微調前後對照（手機繁中）** | `compare/before_after_v2_zhTW_390.png` |
| **微調前後對照（桌面英文）** | `compare/before_after_v2_en_1280.png` |
| **微調前後對照（桌面繁中）** | `compare/before_after_v2_zhTW_1280.png` |
| 微調前原圖（複製自 browser_verification，SHA 相同） | `before/before_rwd_v2_{en,zhTW}_{390,1280}.png`、`before_rwd_v2_en_768.png` |
| 微調後手機完整頁（en／zh-TW） | `chrome/rwd_v2_en_390.png`、`chrome/rwd_v2_zhTW_390.png`（以及 360、599） |
| 微調後平板 | `chrome/rwd_v2_{en,zhTW}_{600,768,959}.png` |
| 微調後桌面完整頁（en／zh-TW） | `chrome/rwd_v2_{en,zhTW}_{960,1280,1920}.png` |
| V1／V2（微調後）對照 | `compare/compare_v1_v2_after_390_en.png` |
| 語言選單展開 | `chrome/v2_lang_menu_open_{390,1280}.png`、`chrome/v2_lang_menu_keyboard_open_390.png` |
| 錯誤頁 | `chrome/v2_error404_{en,zhTW}_390.png`、`chrome/v2_error404_wrongtype_en_1280.png` |
| 5 筆產品 | `chrome/v2_product_*_390.png` |
| Edge | `edge/*.png` |

600px 以上的全頁截圖寬度為 viewport 減 15px，因為截圖不含垂直捲軸；`innerWidth` 已逐頁確認等於指定寬度。

## 6. 已知限制

1. 本次沒有看到參考圖，設計是依文字需求實作，需要你以實際畫面確認。
2. **桌面雙欄留白**：同一列兩張卡片高度不同時，較短的卡片下方仍會留白，例如「標籤資訊」與「產品識別」、「認證資訊」與「安全資訊」。依需求保留原本的 grid 雙欄，沒有改成瀑布流；如果需要改，請再授權。
3. 改為上下排列後，頁面變長：手機 390px 的頁高從 1902px 增加到 2197px。
4. 18 個 N/A 欄位都已弱化，但仍逐一列出（依規定保留所有欄位）。
5. 503／500 沒有在實際 Server 上測試；路徑穿越補測仍是待辦。
6. 沒有 favicon（Console 會出現一筆 404 紀錄，V1 也一樣）；點擊語言選單外部不會收合（已接受的限制）。
7. ETICA 的正式 Logo 與品牌色尚未確認。
8. `refinement_diff.patch` 中，`main.py` 的「微調前」版本是重建的：由 HEAD 的 `main.py` 套用 `development/git_diff.patch` 產生，已用 `patch` 逐 byte 驗證。原因是事前沒有另外備份這個檔案。
