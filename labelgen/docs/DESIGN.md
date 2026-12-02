# FIA01 V2-C Product Label Generator — 設計文件（C0）

> **Demo／僅為示範。** 標籤尺寸、版型、字級和 QR 參數都是 Demo 暫定規格，不是正式產品標籤規格。
> 所有標籤固定印有「DEMO — NOT FOR PRODUCTION」，Demo 標籤嚴禁貼在正式產品上。

## 1. 目的與階段

V2-C 用 V2 的產品資料，製作含 QR Code 的完整實體產品標籤（預覽、產生、匯出、列印）。

| 階段 | 內容 | 狀態 |
|---|---|---|
| C0 | 核心：設定、資料快照、欄位、文字測量／換行／縮字、QR 矩陣與尺寸、B 版型、LabelLayout | ACCEPTED |
| C1-B | B 版型 PNG／SVG／PDF Renderer（只畫 LabelLayout）；PDF 改為 FlateDecode 無損壓縮 | ACCEPTED（見 RENDERING.md） |
| C1-AC | A（60 × 40）、C（50 × 100）版型 | ACCEPTED（見 TEMPLATES_AC.md） |
| C2 | Web 介面（127.0.0.1:8002）、即時預覽、單筆下載 | ACCEPTED（含 Runtime、F1～F3 修正；見 WEB.md） |
| C3-A | 批量核心、ZIP、Manifest、多頁 PDF（不含 Web） | ACCEPTED（見 BATCH.md） |
| C3-B | Web 批量介面（含 F1 Unclosed ZipFile 修正） | ACCEPTED（見 WEB.md、BATCH.md） |
| C3-C | 單筆 HTML 列印、批量列印（多頁 PDF） | ACCEPTED（見 PRINT.md） |
| C3 Runtime | Chrome／Edge 實際操作、列印與另存為 PDF 驗收（含 N1 列印提示修正） | ACCEPTED；C3 人工操作驗收 ACCEPTED |
| C4 | 最終完整 Regression（V1 199、V2 372、Labelgen 904、Full 1475 PASS）、輸出一致性、歷史證據 | ACCEPTED |
| C5 | V1／V2／Label Generator 三系統整合驗收（Chrome／Edge） | ACCEPTED |
| C6 | C6-A 文件同步；C6-B Git 提交範圍與證據分類；C6-C Commit 與 Demo 結案 | C6-A 進行中；C6-B／C6-C 未開始 |

本文件第 2～12 節描述 C0 核心（保留 C0 當時的內容；C6-A 只在已過時的地方加註「C6-A 註」）；
之後各階段的規格見上表所列文件。目前版本是 **Demo 開發基準**，不是正式量產規格（見 README.md「後續正式資訊導入」）。

## 2. 目錄與相依

```text
labelgen/
├── app/
│   ├── config.py     設定、上限值（含 C1～C3 會用到的上限）
│   ├── errors.py     錯誤類別（皆 fail-closed）
│   ├── units.py      mm／DPI／px／pt 換算
│   ├── geometry.py   Box（mm 矩形）
│   ├── fonts.py      字型載入、cmap 缺字檢查、文字測量
│   ├── textfit.py    換行、縮字（不截斷）
│   ├── data.py       唯讀資料快照（沿用 V2-B Repository）
│   ├── fields.py     固定／可選欄位、N/A／NONE／零值
│   ├── i18n.py       標籤文字（欄位名稱沿用 V2 i18n）
│   ├── qr.py         QR URL／矩陣／module 尺寸（沿用 tools/gen_qr.py）
│   ├── templates.py  版型定義（C0 只有 B）
│   └── layout.py     LabelLayout 與 build_layout()
├── tests/            C0 單元測試
└── docs/DESIGN.md    本文件
```

> C6-A 註：上圖是 C0 當時的結構。之後新增的模組：
>
> - Renderer：`render.py`、`render_common.py`、`render_png.py`、`render_svg.py`、`render_pdf.py`（見 RENDERING.md）。
> - 批量：`batch.py`、`bundle.py`（見 BATCH.md）。
> - Web 介面 `labelgen/web/`：`app.py`、`service.py`、`models.py`、`i18n.py`、`__main__.py`、`templates/index.html`、`static/app.js`、`static/app.css`（見 WEB.md、PRINT.md）。
> - 文件：RENDERING.md、TEMPLATES_AC.md、WEB.md、BATCH.md、PRINT.md。
> - 測試檔（test_*.py）目前共 17 個（第 12 節）。

- 唯讀 import：`v2.app.models`、`v2.app.repository`、`v2.app.presentation`、`v2.app.i18n`、`v2.app.config`（只取預設資料路徑常數）、`tools.gen_qr`。
- 不 import `v1`、`fastapi`、`starlette`、`uvicorn`、`jinja2`（測試確認）。
- 不修改 `v1/`、`v2/`、`tools/gen_qr.py`、`output/qr/`；不寫入任何檔案。
- 套件：Pillow 13.0.0（已在 lock 檔，C0 起列入 `requirements.txt`）。未新增套件。

## 3. 設定

| 項目 | 環境變數 | 預設 |
|---|---|---|
| 資料檔 | `FIA01_LABELGEN_DATA_FILE` | `v2/data/products.json`（唯讀） |
| 字型檔 | `FIA01_LABELGEN_FONT` | `C:\Windows\Fonts\NotoSansTC-VF.ttf`（系統字型，不放入 Repository） |
| 字型索引（.ttc） | `FIA01_LABELGEN_FONT_INDEX` | `0` |
| BASE_URL | `FIA01_LABELGEN_BASE_URL` | `http://localhost:8001`（V2 產品頁） |

- `tools/gen_qr.py` 的 CLI 預設（`http://localhost:8000`）和 `FIA01_BASE_URL` 維持不變，標籤產生器不讀取也不修改。
- Loopback 的 BASE_URL（localhost、127.0.0.0/8、::1）會產生警告 `QR_BASE_URL_LOOPBACK`：其他裝置（手機）無法開啟。

### 上限值（`config.py`）

| 項目 | 值 | 使用階段 |
|---|---|---|
| DPI | 203、300、600（只接受 int） | C0 起 |
| 標籤寬高 | 20～200 mm | C0 起（版型檢查） |
| BASE_URL 長度 | 200 字元，並通過 gen_qr 驗證 | C0 起 |
| 單張輸出像素 | 20,000,000 px（B 版型 600 DPI 為 4,464,180 px） | C0 起檢查，C1 使用 |
| 批量張數 | 50 | C3 |
| 最小字高 | 2.0 mm（em 大小） | C0 起 |
| QR module | < 0.40 mm 拒絕；< 0.50 mm 警告 | C0 起 |

## 4. 資料（唯讀快照）

- 使用 V2-B `JsonLabelRepository.load_all()`，驗證規則和產品頁完全相同；任何一筆無效、重複 key、未知欄位或 JSON 錯誤，整個檔案都不接受。
- `DataSnapshot`：讀取前後各計算一次檔案 SHA256，不同就拒絕（檔案在讀取中被修改）。
- `LabelLayout.data_sha256` 記錄產生標籤所用的資料版本。
- 不存在的產品 → `ProductNotFoundError`；不合法的 Type／S/N → `InvalidRequestError`。不產生標籤。

## 5. 欄位

- **固定顯示**：ETICA（文字，非 Logo）、副標題、Product Type、Product S/N、QR Code、DEMO 帶。
- **可選欄位**（`SELECTABLE_FIELDS`，13 個）：model、part_number、voltage、rated_capacity、mass、chemistry、manufacturing_date、label_date、label_version、manufacturing_place、manufacturer、ul_information、other_certifications。
- **預設欄位**（`DEFAULT_FIELDS`，9 個）：Model、Part Number、Voltage、Rated Capacity、Mass、Manufacturing Date、Label Date、Manufacturer、UL Information。
- 值一律取自 `presentation.label_values()` + `classify()`，語意與產品頁相同：

| 狀態 | 來源 | 標籤 |
|---|---|---|
| value | 有資料；"0"、0 也是有效值 | 印出資料文字 |
| na | None／未提供 | 預設不印；`show_na=True` 時印「N/A」 |
| none | 空清單 `[]` | 印「NONE」 |

- 清單值以「; 」連接。
- UL Information：資料模型只允許 `ul_status = not_provided`，所以永遠是 N/A（純文字）。**不繪製任何 UL、認證或法規標誌。**
- DEMO 帶：固定「DEMO — NOT FOR PRODUCTION」（中英文介面都相同）；`is_mock_data=true` 時加「· Mock Data」（中文「· 模擬資料」）。04160 沒有 `is_mock_data`（等於 false），只印 DEMO。

## 6. 文字規則

### 6.1 字型

- 只用一個字型檔顯示所有文字（中文、英文、數字），**沒有替代字型**。
- 字型檔不存在或無法載入 → `FontUnavailableError`。
- Variable font（Noto Sans TC VF 預設實例是 Thin）明確設定為 `Regular`、`Bold` 實例。
- 缺字：以字型的 cmap 表（format 4／12，支援 .ttc）檢查每個字元；不在字型中 → `MissingGlyphError`（列出欄位與 U+碼位），不產生標籤，不印空框。
- 中英文混合：同一字型，同一行測量；換行規則見 6.2。
- 測量在 1000 px/em 參考尺寸進行再換算成 mm，排版與 DPI 無關。使用 Pillow BASIC layout engine（未安裝 raqm）。

### 6.2 換行、縮字、溢出（C0 不截斷任何文字）

- 可換行位置：空白之後（只有行尾空白會省略）、`- / _ . , ; : ) ] }` 與全形 `） 、 ， 。 ； ：` 之後、寬字元（中文）前後。
- 禁則：結尾標點不放在行首，開頭括號不放在行尾。
- 沒有換行點的片段（例如長代碼）不會從中間切開；放不下就是溢出。
- 判斷寬度用「前進寬度與實際墨跡寬度取大者」，避免 `/` 等字形超出框線。
- 可選欄位：字級從 2.6 mm 每次減 0.1 mm，最小 2.0 mm；欄名最多 2 行、值最多 3 行；欄位依選擇順序先放 R1，放不下改放 R2（較寬），順序不變。
- Product Type／S/N：只縮字、不換行（單行完整顯示），最小 2.0 mm。
- 任何欄位在 2.0 mm 仍放不下 → `LayoutOverflowError`（列出欄位與原因），**不產生不完整的標籤**。
- 禁止截斷的欄位：Product Type、Product S/N、Model、Part Number、Voltage、Rated Capacity、Mass、日期欄位、Manufacturer。C0 對**所有**欄位都不截斷。
- 後續若要允許截斷「一般描述文字」，必須有明確警告及操作人員確認機制（另案設計與授權）。

### 6.3 版面自我檢查（`validate()`）

每個標籤產生後都檢查，不通過就是 `LayoutOverflowError`：

- 所有元素都在安全區（四邊 2 mm）內。
- 元素之間不重疊（DEMO 帶文字只允許在 DEMO 帶內）。
- 每一行文字的實際墨跡框都在元素框內。
- 字級不小於 2.0 mm。
- QR 符號（含 Quiet Zone）在 QR 區內。

## 7. QR Code

- URL：`gen_qr.build_product_url(BASE_URL, Type, S/N)` → `{BASE_URL}/{Type}/{S/N}`，指向 V2 產品資訊頁，不是標籤產生器。
- 矩陣：`gen_qr.make_qr()`（ECC M、`boost_error=False`），含 Quiet Zone 4 modules（`gen_qr.QR_BORDER`）。
- 不呼叫 `gen_qr.generate()`，不寫入 `output/qr/`。
- 像素對齊：QR 區換算成 px，每個 module 取相同整數 px（無條件捨去），符號置中。
- B 版型（QR 區 32 mm，`http://localhost:8001`，version 3，含 Quiet Zone 37 modules）：

| DPI | 區域 px | module px | module mm | 符號 px |
|---|---|---|---|---|
| 203 | 256 | 6 | 0.7507 | 222 |
| 300 | 378 | 10 | 0.8467 | 370 |
| 600 | 756 | 20 | 0.8467 | 740 |

## 8. LabelLayout

```text
LabelLayout
├── template_id, width_mm, height_mm, dpi, width_px, height_px
├── lang, product_type, product_sn, is_mock_data
├── data_sha256, base_url, font_family, font_sha256
├── show_na, selected_fields, omitted_fields, field_size
├── elements（繪製順序）
│   ├── RectElement  role, box, fill                     背景、頁首分隔線、DEMO 帶
│   ├── TextElement  role, box, size, weight, align, color, fixed
│   │                └── lines: TextLine(text, x, baseline, width)
│   └── QrElement    area, box, x_px, y_px, size_px, module_px, module_mm,
│                    url, version, error, border, matrix
├── fields: FieldPlacement(key, state, text, region, label, value)
└── warnings: LabelWarning(code, message)
```

- 座標單位 mm，原點左上，y 向下；文字給「筆位置 x」和「基線 y」。
- 行高 = 1.3 × 字級；基線在行頂下方 1.02 × 字級。
- 只有 QR 與 DPI 有關（像素對齊）；文字座標在 203／300／600 DPI 完全相同（測試確認）。
- 同樣輸入產生的 LabelLayout 完全相同（測試確認）。

## 9. B 版型座標（100 × 80 mm）

| 元素 | x | y | w | h | 字級（mm） |
|---|---|---|---|---|---|
| 安全區 | 2.0 | 2.0 | 96.0 | 76.0 | |
| brand（ETICA） | 3.0 | 2.5 | 40.0 | 6.0 | 4.2 Bold |
| subtitle（靠右） | 45.0 | 2.5 | 52.0 | 6.0 | 2.6 |
| header_rule | 3.0 | 9.2 | 94.0 | 0.3 | |
| QR 區 | 3.0 | 11.0 | 32.0 | 32.0 | |
| product_type_label | 38.0 | 11.0 | 59.0 | 3.0 | 2.2 |
| product_type | 38.0 | 14.0 | 59.0 | 6.6 | 5.0 Bold（最小 2.0） |
| product_sn_label | 38.0 | 20.8 | 59.0 | 3.0 | 2.2 |
| product_sn | 38.0 | 23.8 | 59.0 | 4.5 | 3.4 Bold（最小 2.0） |
| 欄位區 R1（欄名 19 + 間距 1 + 值 39） | 38.0 | 28.5 | 59.0 | 14.5 | 2.6→2.0 |
| 欄位區 R2（欄名 25 + 間距 1 + 值 68） | 3.0 | 45.0 | 94.0 | 24.5 | 2.6→2.0 |
| DEMO 帶（黑底） | 2.0 | 71.0 | 96.0 | 7.0 | |
| DEMO 文字（白字置中） | 3.0 | 71.5 | 94.0 | 6.0 | 3.0 Bold（最小 2.0） |

B 版型容量：13 個可選欄位全部選取並顯示 N/A 時，即使 2.0 mm 也放不下（Layout Overflow，測試確認）。

## 10. 後續階段的設計約束（C1～C3，C0 不實作）

1. **預覽與下載一致**：預覽和下載都由同一個 LabelLayout 產生；回應記錄 `data_sha256`。下載時若資料檔 SHA256 已改變，拒絕下載並要求重新預覽。
2. **資料更新後須重新預覽**：介面顯示預覽所用的資料版本；資料變更後舊預覽失效。
3. **批量使用同一份快照**：一次批量只建立一個 DataSnapshot，所有標籤共用；manifest 記錄 `data_sha256`。任一筆失敗（不存在、溢出、缺字）整批拒絕。
4. **PNG／SVG／PDF 共用 LabelLayout**：Renderer 不測量、不換行、不移動元素。
5. **SVG 字型相依**：SVG 文字依檢視端字型顯示；計畫用 `textLength` 固定寬度並指定 `font-family`。檢視端沒有 Noto Sans TC 時字形會不同（已知限制）；PNG／PDF 為準。
6. **PDF**：Pillow 點陣 PDF。須驗證實際頁面尺寸（MediaBox = mm × 72 / 25.4 pt）、圖片壓縮方式（不可用有損壓縮破壞 QR）與 QR 解碼；不符合要求時 STOP 回報替代方案（例如 ReportLab）。
   （C6-A 註：PDF 最佳化（C1-B）後，改由 `render_pdf.py` 用 zlib 直接寫出 FlateDecode／DeviceGray 的無損 PDF，不再使用 Pillow 的 PDF 輸出；見 RENDERING.md。）
7. **上限**：標籤尺寸、DPI、BASE_URL 長度、批量張數、單張像素見第 3 節；C1 另訂記憶體預估（600 DPI 灰階約 4.5 MB／張）。
8. **Web 防護（C2）**：只綁定 127.0.0.1:8002；檢查 Host（只接受 `127.0.0.1:8002`、`localhost:8002`）；會改變狀態或產生下載的請求檢查 Origin／Referer 並使用 POST + CSRF token；`Cache-Control: no-store`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`；錯誤訊息不回傳內部路徑。

   **C6-A 註（實際實作，以 `labelgen/web/app.py` 為準；C0 上面的設計描述與實作不同）：**

   - **沒有 CSRF token，也不檢查 Referer。** 跨站請求防護靠以下條件，所有 POST（`/api/preview`、`/api/download`、`/api/verify`、`/api/batch/*`）都必須符合：
     - `Origin` 必須是 `http://127.0.0.1:8002` 或 `http://localhost:8002`，否則回 403 FORBIDDEN_ORIGIN。
     - 有送 `Sec-Fetch-Site` 時必須是 `same-origin`。
     - `Content-Type` 必須是 `application/json`，否則回 415。
     - 必須有 `Content-Length`，且不超過上限：單筆 8 KiB、批量 16 KiB，否則回 413。
   - **Host 檢查（防 DNS rebinding）：** 只接受 `127.0.0.1:8002`、`localhost:8002`，其他回 400 BAD_HOST。
   - 不送任何 CORS 標頭。
   - 所有回應都有：`Cache-Control: no-store`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`X-Frame-Options: DENY`、`X-Robots-Tag: noindex, nofollow`。
   - CSP 只允許 `'self'`，圖片另外允許 `data:`；並設定 `object-src`、`base-uri`、`frame-ancestors`、`form-action` 為 `'none'`。
   - **預覽／批量識別碼（`preview_token`、`batch_token`，HMAC-SHA256）不是 CSRF 防護。** 它的用途是確保下載、列印的標籤和使用者看到的預覽相同：識別碼綁定設定、資料 SHA256 和字型；設定或資料改變、Server 重啟時回 409 PREVIEW_STALE（見 WEB.md）。
   - 本 Demo 沒有登入或權限機制，只供本機（loopback）使用，不可部署到 LAN／WAN。

## 11. Git 換行屬性（唯讀盤點，C0 未修改 .gitattributes）

- `labelgen/**`、`reports/v2c/**`、`requirements.txt`、`requirements-dev.txt` 目前沒有 text／eol 屬性；全域 `core.autocrlf=true` 下，提交內容為 LF，但 checkout／clone 後工作目錄會變成 CRLF（與 phase1c／phase1d 相同的情況）。
- `*.bin` 已有 `-text`，原始輸出存成 `.bin` 不受影響。
- 建議（需另行授權）：在 `.gitattributes` 加入 `labelgen/** text=auto eol=lf`、`requirements*.txt text eol=lf`，以及 `reports/v2c/** -text !eol`（保存證據原始 bytes）。
- C6-A 註：C1-B 經授權後，已在工作目錄的 `.gitattributes` 檔尾加入上述 3 條規則（尚未 commit）。上面三點是 C0 當時的盤點結果。

## 12. C0 測試

`labelgen/tests/`：config／units、fonts／textfit、qr_core、data／fields、layout_b、isolation。
執行：`.venv\Scripts\python.exe -m pytest labelgen/tests`（也包含在 `pytest.ini` 的 testpaths）。

C6-A 註：目前 `labelgen/tests/` 共 17 個測試檔（test_*.py），904 項測試（C4 Final Regression）。除了上列 C0 測試，還有：

- 渲染：test_render_b、test_render_pdf_flate、test_render_pdf_multipage、test_templates_ac。
- 批量：test_batch_core、test_bundle_zip、test_bundle_f1_cleanup。
- Web：test_web_c2、test_web_c3b、test_web_c3c、test_web_c3_n1。

輔助模組：conftest.py、output_check.py。
