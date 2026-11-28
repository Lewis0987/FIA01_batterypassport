# V2-A UI Development 報告

日期：2026-11-28　Branch：`feature/v2-demo`　基準 HEAD：`c93a3e2`（尚未 Commit）

## 0. 開發前基準確認

- HEAD 為 `c93a3e2`，main、develop、v1.0-demo 都指向 `11bcc2f`。
- 工作目錄只有 `a0_post_commit/` 的未追蹤證據，`diff` 和 `diff --cached` 都是空的。
- `r3_sha256.txt` 108/108 一致，`.gitattributes` 為 0955eacc…。
- 以上都符合基準，因此直接開始開發，沒有重做 A0 流程。

## 1. 修改檔案清單

| 檔案 | 類型 | 說明 |
|---|---|---|
| `v2/app/presentation.py` | 新增 | 8 張卡片的 View Model（展示層） |
| `v2/app/templates/_icons.html` | 新增 | 自行繪製的 Inline SVG 圖示 macro |
| `v2/app/templates/base.html` | 修改 | ETICA Header、語言下拉選單、V2 Demo 提示、Footer |
| `v2/app/templates/label.html` | 修改 | 8 張卡片版面 |
| `v2/app/templates/error.html` | 修改 | 錯誤頁改用 V2 卡片樣式 |
| `v2/app/static/css/label.css` | 修改 | 多卡片版面，三段 RWD |
| `v2/app/i18n.py` | 修改 | V2 文字、8 張卡片標題、23 個欄位名稱、語言名稱 |
| `v2/app/main.py` | 修改 | 加入 `cards` View Model、模板全域變數（語言清單）、V2 docstring 與 title |
| `v2/app/__init__.py` | 修改 | 版本說明改為 V2 Demo |
| `v2/tests/test_routes.py` | 修改 | 5 處 UI 斷言（見第 5 節） |
| `v2/tests/test_version_isolation.py` | 修改 | 新增 1 項 V1 不受影響的測試 |
| `v2/tests/test_ui_v2.py` | 新增 | V2 UI 專項測試 |

沒有修改的範圍：

- `v1/` 全部檔案
- `v2/app/models.py`、`repository.py`、`config.py`
- `v2/data/products.json`
- `tools/gen_qr.py`
- requirements、`pytest.ini`、README、`.gitattributes`、`.gitignore`
- Git Config、驗收證據、QR Code

以上都已用 SHA256 確認，見第 8 節。

## 2. UI 實作說明

**Header**

- ETICA 文字品牌，下方是副標「Digital Product Label」（中文為「電子產品標籤」）。
- 右側是語言下拉選單：
  - 用 `<details>`／`<summary>` 製作，不需要 JavaScript。
  - 選項是 `?lang=en`（English）和 `?lang=zh-TW`（繁體中文）。
  - 目前的語言會標示 `aria-current`。

**V2 Demo 提示**

- 位於 Header 下方。
- 英文：「V2 Demo — sample data only, not actual product information.」
- 中文：「V2 Demo — 僅為示範資料，非正式產品資訊。」

**主體**

- 最上方是產品標題（產品類別＋序號，不帶 `data-field`）。
- 下面是 8 張卡片 `section.info-card`：
  - 每張卡片標題有一個圖示，標題下有一條分隔線。
  - 欄位之間有分隔線。
  - 每個欄位左側是名稱，右側是值。

**Footer**：ETICA，加上「Digital Product Label System」。

**RWD**

| 視窗寬度 | 版面 |
|---|---|
| 小於 600px | 單欄，左右 16px 邊距 |
| 600～959px | 單欄置中，最大寬度 640px |
| 960px 以上 | 雙欄 grid，最大寬度 1040px |

**配色與字型**

- 中性灰色系；ETICA 的正式品牌色尚未確認。
- 使用系統字型，沒有外部字型、CDN、JavaScript 或 Cookie。

**圖示**

- 共 10 個：8 張卡片各 1 個，另有語言用的地球和下拉箭頭。
- 都是自行繪製的簡單線條，`aria-hidden="true"`。
- 刻意不使用以下圖形：打勾的盾牌、回收符號、警告三角形、任何認證或法規標誌。
- 沒有使用 TWS 的 Logo、圖示、程式碼或資料。TWS 只作為版面與資訊分類的參考。

**錯誤頁**

- 404、405、500、503 都使用相同的 V2 Header、提示列和 Footer。
- 內容是一張 `error-card`，不顯示任何產品卡片或產品資料。

## 3. 八張卡片及欄位

| # | 卡片（en／zh-TW） | 欄位 | 資料來源 |
|---|---|---|---|
| 1 | Product Identification／產品識別 | Product Type、Product S/N、Model、Part Number | Type 和 S/N 來自既有資料，其餘為 N/A |
| 2 | Label Information／標籤資訊 | Label Date、Label Version、Last Updated | Label Date 來自既有資料，其餘為 N/A |
| 3 | Manufacturing Information／製造資訊 | Manufacturing Place、Manufacturing Date、Manufacturer | 全部 N/A |
| 4 | Product Specifications／產品規格 | Voltage、Rated Capacity、Mass、Chemistry | Voltage 來自既有資料，其餘為 N/A |
| 5 | Certification Information／認證資訊 | UL Information、Other Certifications | 全部 N/A（UL 的 `not_provided` 顯示為 N/A） |
| 6 | Safety Information／安全資訊 | Safety Precautions、Extinguishing Agent、Hazardous Substances | 全部 N/A |
| 7 | Environmental Information／環境資訊 | Disposal & Recycling、Collection Symbols | 全部 N/A |
| 8 | Related Documents／相關文件 | Documents | N/A |

- 共 23 個欄位。所有卡片都一定會顯示。
- 「產品類別」沿用既有名稱。

## 4. View Model 設計（`v2/app/presentation.py`）

**卡片配置**

- `CARD_LAYOUT` 固定 8 張卡片的順序、對應圖示和欄位順序。

**`label_values(label)`**

- 只從 Label 取出 4 個欄位：
  - product_type
  - product_sn
  - label_date（以 isoformat 呈現）
  - voltage（格式為「值 + 單位」）
- 其他欄位一律為 None。
- `ul_information` 固定為 None。Model 中的 `ul_status` 仍然是 `not_provided`，沒有修改。

**`classify(key, value)`**

| 輸入 | 狀態 | 顯示 |
|---|---|---|
| None | `na` | N/A |
| 空 list 或 tuple | `none` | NONE |
| 非空 list | `value`（逐項列出） | 純文字清單 |
| 空白字串 | `na` | N/A |
| 0、0.0、"0"、Decimal 0 | `value` | 原值（不會被當成空值） |
| bool | 拋出 TypeError | 不接受 |

**`build_cards(label, overrides=None)`**

- 回傳不可變的 `CardView`／`FieldView`。
- `overrides` 只給測試用的展示層 fixture 使用（NONE、0、清單等情境），網頁路由不會傳入。
- 傳入未知的欄位名稱會拋出 KeyError。

**Template 輸出格式**

- 每個值輸出為 `<dd data-state="value|na|none" data-field="欄位">…</dd>`。
- 保留原本 `data-field="x">值<` 的格式，所以原有測試的 `field()` 輔助函式不需要修改。
- 所有值都經過 Jinja 自動跳脫（autoescape）。清單只用 `<li>` 純文字呈現，不產生任何連結。

**不修改的部分**

- 正式 JSON 和 Product Model 都沒有改動。
- 沒有任何虛構的產品資料、認證、法規內容或文件連結。

## 5. 測試斷言修改對照（`v2/tests/test_routes.py`）

| 測試 | 修改前 | 修改後 | 理由 |
|---|---|---|---|
| `test_D03_D04_D05_D06_each_demo_record`（5 項） | UL 欄位 == "UL Information not yet available" | == "N/A" | 規格：V2 將 `not_provided` 顯示為 N/A |
| `test_D06_placeholder_zh_tw_and_no_misleading_words` | zh-TW 的 UL == "UL 資訊尚未提供" | == "N/A" | 同上。禁用字詞的檢查（Pending、Certified、已認證等）保留 |
| `test_demo_notice_shown` | 包含 "V1 Demo"；zh 頁包含「示範資料」 | en 和 zh 都包含 "V2 Demo"，且都不含 "V1 Demo"；zh 頁仍包含「示範資料」 | 規格：Demo 提示改為 V2 Demo（檢查變得更嚴格） |
| `test_D07_viewport_and_css` | CSS 包含 `max-width: 480px` | CSS 包含 `@media (min-width: 600px)`、`@media (min-width: 960px)`、`grid-template-columns: 1fr 1fr` | 版面改為三段 RWD。viewport、stylesheet、無 script、無外部連結的檢查都保留 |
| `test_T08_unsupported_language_falls_back_to_en`（6 項） | UL == 英文文字 | UL == "N/A"，另外要求有 "Label Date"、"Product Identification"，且沒有「標籤日期」 | N/A 不分語言，改用英文欄位名稱證明確實回到英文，維持原本的驗證強度 |

- 其他核心功能的斷言都沒有修改：路由、404、503、500、405、資料更新、資料隔離、安全標頭、資料外洩、escape、組合鍵。
- 原本 211 個測試 ID 全部保留，與 `r2_ids_v2.txt` 比對，缺少 0 個。

`test_version_isolation.py` 只新增測試，沒有修改既有斷言。

## 6. 新增測試（37 項，22 個函式）

| 檔案 | 測試 | 項數 |
|---|---|---|
| test_ui_v2.py | test_eight_cards_in_order（en、zh-TW） | 2 |
| | test_card_fields_in_order | 1 |
| | test_unprovided_fields_show_na（en、zh-TW） | 2 |
| | test_empty_cards_still_shown | 1 |
| | test_existing_data_shown（5 筆 demo 資料） | 5 |
| | test_none_versus_na_fixture（展示層 fixture） | 1 |
| | test_classify_rules | 1 |
| | test_zero_is_not_empty（0、0.0、"0"、"0.00"、Decimal） | 5 |
| | test_zero_rendered_as_value（fixture） | 1 |
| | test_list_values_are_plain_text（fixture，含 escape 檢查） | 1 |
| | test_view_model_has_only_real_data | 1 |
| | test_ul_not_provided_shows_na_but_model_keeps_status | 1 |
| | test_unknown_override_rejected | 1 |
| | test_english_texts | 1 |
| | test_zh_tw_texts | 1 |
| | test_language_dropdown（en、zh-TW） | 2 |
| | test_no_external_resources | 1 |
| | test_no_fake_marks_or_document_links（en、zh-TW） | 2 |
| | test_error_pages_use_v2_layout（404、405、503） | 1 |
| | test_error_pages_do_not_leak（404、405、503、500 × en、zh-TW） | 2 |
| | test_url_and_security_headers（3 種 lang） | 3 |
| test_version_isolation.py | test_v2a_ui_does_not_change_v1_page | 1 |

以上涵蓋要求的 14 類檢查：

- 8 張卡片的順序
- N/A 顯示
- 空卡片仍顯示
- NONE 與 N/A 的區別
- 0 不是空值
- 既有資料正確顯示
- 中英文
- 沒有外部資源
- 沒有假認證標誌或文件連結
- 錯誤頁使用 V2 版面
- 不洩漏內部資訊
- URL 與安全標頭不變
- V1 不受影響

NONE、0 和清單值都是用展示層 fixture 驗證的，**不代表 V2-B 已完成**。

## 7. Regression（獨立 `--basetemp`）

| 執行 | 結果 | exit code |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | 248 passed（211 + 37），1 warning | 0 |
| Full | 447 passed（410 + 37），1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。
- Warning 只有既有的 StarletteDeprecationWarning 一種，沒有新增類型。

## 8. SHA256 比對（`sha256_and_snapshot_check.txt`）

- R3 的 108 個檔案中，99 個沒有變動。有變動的 9 個都是本次允許修改的 V2 展示層與測試檔案。
- V1 的 18 個檔案和 R3 完全一致。
- 以下檔案的 SHA256 都和 R3 相同（完整值見 `sha256_and_snapshot_check.txt`）：
  - `v1/data/products.json`、`v2/data/products.json`：a18b5f53…
  - `tools/gen_qr.py`：590953e4…
  - `v2/app/models.py`、`repository.py`、`config.py`
  - `pytest.ini`、`README.md`、requirements 三個檔案、`.gitignore`

- `.gitattributes` 是 0955eacc…，沒有改變。
- 既有驗收證據（`reports/`、`output/qr`，共 404 個檔案，對照 index_rehash 的紀錄）全部一致。

## 9. V1 快照（`snapshot_v1/`）

| 比對 | Status | Body（逐 byte） | 標頭 |
|---|---|---|---|
| V1 vs R0 | 42/42 | 42/42 | 41/42（只有 CSS 的 ETag 和 Last-Modified 不同，原因與 A0 相同） |
| V1 vs A0 Post-Commit | 42/42 | 42/42 | 42/42 |

## 10. Git Diff（`git_diff.patch`、`new_files_content.txt`、`git_state.txt`）

- 9 個檔案有修改：308 行新增，134 行刪除。
- 3 個新檔案為未追蹤狀態：`presentation.py`、`_icons.html`、`test_ui_v2.py`。
- `git diff --cached` 是空的。HEAD 和 refs 都沒有變更。沒有 `index.lock`。
- 所有新檔和修改的檔案都是 LF。

## 11. 已知限制

1. 除了 4 個既有欄位外，其他欄位全部是 N/A。正式資料要等 V2-B。
2. NONE、0 和清單的顯示只有透過 fixture 驗證，目前沒有正式資料來源。
3. ETICA 的正式 Logo 和品牌色尚未確認，目前使用文字和中性配色。
4. 語言選單的 `<details>` 在點擊選單外部時不會自動收合，這是沒有 JavaScript 的限制。選擇語言後會換頁，選單也會收合。
5. 「Mass」的中文目前譯為「重量」，「Chemistry」譯為「化學系統」。正式用語需要確認。
6. 實際瀏覽器的顯示、RWD 斷點和手機觸控都還沒有驗證。目前只有 TestClient 的 HTML 與 CSS 結構檢查。
7. `rendered/` 是 TestClient 輸出的 HTML 範例，只供檢視參考，不是瀏覽器截圖。

## 12. 後續瀏覽器及 RWD 驗收計畫（需要另外授權）

1. 啟動 V2 本機 Server（127.0.0.1:8001）。如需同時檢查 V1，則同時啟動 V1（8000）作雙 Server 對照。
2. 用 Chrome 和 Edge 檢查以下寬度，en 與 zh-TW 都要截圖：
   - 360、390（手機單欄）
   - 600、768（單欄置中）
   - 960、1280、1920（雙欄）
3. 檢查項目：
   - 8 張卡片的順序
   - 雙欄排列與換行
   - 長文字是否換行
   - 語言下拉選單的開合與鍵盤操作
   - `aria-current` 是否正確
   - 錯誤頁（404、503）
   - 沒有對外的網路請求（DevTools Network）
   - 沒有 Console 錯誤
4. 截圖存放於 `reports/v2/ui/browser/`。
5. 實體手機驗證另案處理（需要網路／防火牆授權）。
