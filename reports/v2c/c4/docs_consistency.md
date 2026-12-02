# C4 文件一致性盤點（唯讀，未修改任何文件）

- 範圍：README.md、labelgen/docs/{DESIGN,RENDERING,TEMPLATES_AC,WEB,BATCH,PRINT}.md、requirements*.txt、pytest.ini
- 方法：
  - 先由唯讀子代理逐一比對文件與程式碼。
  - 再由我抽查下表標 ✔ 的項目，親自讀取文件行與程式碼確認。
  - 抽查時更正了子代理引用的錯誤 app.py 行號，例如 CONFIG_INVALID 實際在 app.py:62。
- 判定：只列出有文件與程式碼雙方證據的項目；無法確認的標 UNVERIFIED。
- 處理方式：依授權不修改任何既有文件，只提出建議文字，由 C6（文件與 Commit 前檢查）決定是否修改。

## 1. 不一致／過期（建議修改）

| # | 位置 | 文件內容 | 實際情況（證據） | 類型 | 建議修改 |
|---|---|---|---|---|---|
| D1 ✔ | README.md（全文） | 完全沒有提到 labelgen／V2-C／8002 | `labelgen/web/app.py:52-53` HOST 127.0.0.1、PORT 8002；啟動方式 `python -m labelgen.web` | 缺漏 | 新增「V2-C Label Generator（Port 8002）」一節：啟動 `.venv\Scripts\python.exe -m labelgen.web`（固定 127.0.0.1:8002，只限本機）；開啟 http://127.0.0.1:8002/（`?ui=zh-TW` 為中文）；詳細說明見 labelgen/docs/*.md |
| D2 ✔ | README.md:15-28 | V2「UI Redesign／Product Data Extension：NOT STARTED」；「V2 目前是從 V1 複製出來的骨架」、「尚未完成功能開發」 | V2-A CLOSED @ 5f88987、V2-B CLOSED @ cb1bcbc（git log） | 過期 | 改為 UI Redesign（V2-A）COMPLETE、Product Data Extension（V2-B）COMPLETE；新增 V2-C 列（C0～C3 ACCEPTED、C4 進行中、C5～C6 未開始）；刪除「骨架」兩點 |
| D3 ✔ | README.md:38 | `pytest.ini … testpaths = v1/tests v2/tests` | `pytest.ini:2` 為 `v1/tests v2/tests labelgen/tests` | 過期 | 改為 `testpaths = v1/tests v2/tests labelgen/tests` |
| D4 ✔ | README.md:44-47 | 「v2/ … 目前為骨架」、「V2 Mock Data（目前與 V1 內容相同）」、「V2 測試（199 + 12）」；目錄樹沒有 labelgen/、reports/v2c/ | V2-B 已擴充資料欄位與 is_mock_data（`v2/app/models.py`）；V2 測試目前為 372 項（C4 regression/pytest_v2.txt） | 過期 | 移除「骨架」、「與 V1 相同」；V2 測試改為 372 項；目錄樹加入 `labelgen/`（V2-C 標籤產生器，唯讀使用 v2.app 與 tools/gen_qr.py）和 `reports/v2c/`（V2-C 驗收證據） |
| D5 ✔ | README.md:160-166 | V2 211 passed、完整 410 passed | C4 實測：V1 199、V2 372、labelgen 904、Full 1475（regression/regression_summary.txt）；唯一既有 Warning 仍為 StarletteDeprecationWarning | 過期 | 改為 V2 372、新增 `pytest labelgen/tests -q  # labelgen：904 passed`、完整 1475 passed |
| D6 ✔ | README.md:76 | requirements.txt「fastapi、uvicorn、jinja2、pydantic、segno」 | `requirements.txt` 另有 `pillow==13.0.0`（C0 授權新增） | 不一致 | 加上「pillow」 |
| D7 | README.md:105-114（環境變數表） | 只有 FIA01_DATA_FILE、FIA01_V2_DATA_FILE、FIA01_BASE_URL | `labelgen/app/config.py:21-23,62`：FIA01_LABELGEN_DATA_FILE、FIA01_LABELGEN_FONT、FIA01_LABELGEN_FONT_INDEX、FIA01_LABELGEN_BASE_URL | 缺漏 | 加入 4 列，適用範圍「只有 labelgen（V2-C）」（詳細說明已在 DESIGN.md／WEB.md） |
| D8 | README.md:190-201 | 「規則（V1；V2 目前相同）」 | V2-B 新增選填欄位及 is_mock_data（`v2/app/models.py`） | 過期 | 改為「規則（V1）；V2 另有 V2-B 擴充的選填欄位及 is_mock_data」 |
| D9 ✔ | labelgen/docs/DESIGN.md:16-18 | C3-A「開發完成，待驗收」；C3-B／C3-C「未開始」；C4～C6「未開始」 | C3-A、C3-B（含 F1）、C3-C、C3 Runtime（含 N1）、C3 人工驗收全部 ACCEPTED；C4 進行中 | 過期 | C3-A ACCEPTED（BATCH.md）；C3-B ACCEPTED（含 F1；WEB.md）；C3-C ACCEPTED（C3 Runtime、N1；PRINT.md）；C4 進行中、C5～C6 未開始 |
| D10 ✔ | labelgen/docs/DESIGN.md:195（§10.8） | 「檢查 Origin／Referer 並使用 POST + CSRF token」 | 實作不使用 CSRF token、不檢查 Referer；POST 檢查 Origin（`app.py:8,148` 一帶）、Sec-Fetch-Site、Content-Type、Content-Length（WEB.md §5 已正確描述） | 不一致（C0 設計與 C2 實作不同） | 在 §10.8 後加註「C2 實作：POST 檢查 Origin（127.0.0.1:8002／localhost:8002）、Sec-Fetch-Site（若有必須為 same-origin）、Content-Type 及大小；不使用 CSRF token、不檢查 Referer（見 WEB.md §5）」 |
| D11 ✔ | labelgen/docs/DESIGN.md:197-201（§11） | labelgen/**、reports/v2c/**、requirements*.txt「目前沒有 text／eol 屬性」、「建議（需另行授權）」 | 工作目錄的 .gitattributes 已加入這 3 條規則（C1-B 授權，尚未 commit） | 過期 | 改為「C1-B 已於 .gitattributes 加入上述規則（尚未 commit）」 |
| D12 ✔ | labelgen/docs/DESIGN.md:193（§10.6） | 「PDF：Pillow 點陣 PDF」 | PDF 最佳化後由 `render_pdf.py` 用 zlib 直接寫 FlateDecode／DeviceGray（RENDERING.md 已正確） | 過期（第 20 行已聲明 §2～12 保留 C0 內容） | 加註「C1-B 已改為 render_pdf.py 直接寫出 FlateDecode 無損 PDF，見 RENDERING.md」 |
| D13 | labelgen/docs/DESIGN.md:22-41、203-206 | 目錄樹與 §12 測試清單只到 C0 | 之後新增 render*、batch、bundle、web/ 及 11 個測試檔 | 輕微（第 20 行已聲明保留 C0 內容） | 在 §2 加一行「C1 以後新增的模組與測試見 RENDERING／TEMPLATES_AC／WEB／BATCH／PRINT.md」 |
| D14 ✔ | labelgen/docs/RENDERING.md:93、103 | SVG「實際瀏覽器渲染…留待 C5」；「PDF 檢視器的實際顯示未測試（C5）」 | C2 Runtime 已在 Chrome／Edge 實際渲染 SVG／PDF 並解碼 QR（reports/v2c/c2_runtime/render/），C3 Runtime 也渲染了列印 PDF（reports/v2c/c3_runtime/render/） | 過期 | 改為「C2 Runtime 已以 Chrome／Edge 實際渲染 SVG／PDF 並解碼 QR（見 reports/v2c/c2_runtime）；實體列印仍 PENDING」 |
| D15 ✔ | labelgen/docs/WEB.md:255（§6 範圍外） | 「實際瀏覽器列印結果的驗證（C3 Runtime）」列為範圍外 | C3 Runtime 已驗證 Chrome／Edge 列印流程與另存為 PDF（PRINT.md 已記載），並已 ACCEPTED | 過期 | 改為「實體印表機列印與手機掃描印出的 QR（PENDING）」 |
| D16 ✔ | labelgen/docs/WEB.md:51 | 「錯誤訊息語言由 X-UI-Lang（en／zh-TW）決定」 | `app.py:138`：X-UI-Lang，沒有時用 `?ui=`，其他值為 en | 輕微缺漏 | 「由 X-UI-Lang 標頭（沒有時用 ?ui=）決定，其他值為 en」 |
| D17 ✔ | labelgen/docs/WEB.md:45 | 回應標頭清單 | `app.py:78-80` 另有 `X-Robots-Tag: noindex, nofollow`，CSP 另含 object-src／base-uri／frame-ancestors／form-action 'none' | 輕微缺漏 | 補上這些標頭與 CSP 指令 |
| D18 | labelgen/docs/WEB.md:57 | /api/meta 欄位 | `service.py:130` 另有 default_template "B"、default_dpi 300；templates 含 qr_area_mm、default_fields | 輕微缺漏 | 補上欄位說明 |
| D19 ✔ | labelgen/docs/WEB.md:170-190（錯誤碼表） | 沒有 CONFIG_INVALID | `app.py:62` CONFIG_INVALID → 400 | 輕微缺漏 | 新增「CONFIG_INVALID｜400｜設定無效」 |
| D20 ✔ | labelgen/docs/WEB.md:189、246 | 「8 KB」 | `app.py:55` `8 * 1024`；同文件其他處寫 8 KiB | 用語 | 改為「8 KiB」 |
| D21 | requirements-dev.txt:5 | 重複列出 `pillow==13.0.0` | `-r requirements.txt` 已包含；版本相同 | 輕微 | 刪除重複行，或保留並註明是刻意的 |
| D22 | labelgen/docs/PRINT.md:55 | 說明 Ctrl+P 的行為，但沒有寫明驗證方式 | C3 Runtime 以等效方式驗證（未實際按鍵） | 輕微 | 加註「（以等效方式驗證，未實際按 Ctrl+P）」 |

## 2. 一致（已比對）

- **啟動與環境變數：**
  - 啟動指令與 127.0.0.1:8002：WEB.md:11,14 ↔ `__main__.py`、`app.py:52-53`
  - 環境變數與預設值：DESIGN.md:52-57、WEB.md:17-19 ↔ `config.py:21-27,62`；`tools/gen_qr.py` 只讀 FIA01_BASE_URL
- **資源上限：**
  - 單筆上限：DESIGN.md:64-70 ↔ `config.py:30-44`
  - 批量上限：WEB.md:139-147、BATCH.md:102-108 ↔ `config.py:36-40`、`app.py:55` 一帶（50 筆、16 KiB、同時 1 個）
- **安全設定：** Host 檢查、Origin／Sec-Fetch-Site、415／413、無 CORS、下載 CSP `default-src 'none'; sandbox`
- **API：**
  - 端點、請求欄位、預覽／verify 回應
  - 409 PREVIEW_STALE 的原因（data_changed／settings_changed／preview_expired）
  - 識別碼紀錄上限（4096／256）
- **批量（BATCH.md）：** ZIP 名稱、成員屬性與順序、manifest、多頁 PDF 物件編號
- **渲染與版型：**
  - PDF 格式：%PDF-1.4、FlateDecode level 9、DeviceGray 8 bit
  - 像素尺寸
  - A／B／C 尺寸、座標與預設欄位；13 個可選欄位
  - QR 規格：ECC M、quiet zone 4
- **列印（PRINT.md）：**
  - Print CSS：@page label-A/B/C、margin 0
  - 列印前檢查：SHA-256、PRINT_MISMATCH／PRINT_UNAVAILABLE、afterprint
  - N1 提示文字（C3 Runtime Fix 已逐字驗證）
- **依賴版本：**
  - requirements.txt／requirements-dev.txt 與 requirements-lock.txt 一致
  - 實際安裝版本也一致（precheck/precheck.txt 全部 OK）
- **pytest.ini：**
  - testpaths 含 labelgen/tests
  - 沒有 filterwarnings／-W
- **已知限制：**
  - 沒有文件把未驗證項目寫成已驗證：實體列印、手機掃描、真實 60 秒逾時、記憶體峰值、下載中途失敗（PRINT.md、BATCH.md 都寫明未測試）。
  - O2（中文詳細技術錯誤翻譯）沒有任何文件提及，屬於未記載的 DEFERRED 項目。建議 C6 時在 WEB.md 已知限制補上一行。

## 3. 結論

- 22 項建議中：
  - README.md 8 項（D1～D8）屬於 V1／V2 時期的過期內容，從 af6fcd7 之後未更新。
  - labelgen/docs 13 項，以階段狀態和細節缺漏為主。
  - requirements-dev.txt 1 項。
- 沒有發現會造成錯誤操作的安全設定或資源上限描述錯誤。D10 是 C0 設計文件中的舊描述，實際實作已在 WEB.md 正確記載。
- 依授權未修改任何文件，建議於 C6 一併處理。
