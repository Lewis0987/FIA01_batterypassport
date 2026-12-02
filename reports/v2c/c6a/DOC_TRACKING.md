# C6-A 文件一致性追蹤表

- 依據：`reports/v2c/c4/docs_consistency.md`（D1～D22，唯讀，未修改）及 C5 驗收結果。
- 修改前原檔：`before/*.bin`；SHA256 在 `before_SHA256.txt`。
- 修改前後的差異：`docs_check/changes.diff`。
- 狀態代號：
  - FIXED：已依程式或驗收證據修正。
  - KEPT：依授權不修改，原因寫在表中。

## 1. C4 列出的 22 項

| # | 文件／章節 | 原始問題 | 修改前（摘錄） | 修改後（摘錄） | 依據 | 狀態 |
|---|---|---|---|---|---|---|
| D1 | README.md（全文） | 沒有 V2-C／labelgen／8002 | 無 | 新增「系統介紹」「系統架構」「V2-C Label Generator（Port 8002）」啟動段、「Label Generator 功能」 | `labelgen/web/app.py:52-53`（HOST 127.0.0.1、PORT 8002）、`labelgen/web/__main__.py`；C5 實際啟動 | FIXED |
| D2 | README.md「版本狀態」 | V2 UI Redesign／Product Data Extension「NOT STARTED」；「骨架」「尚未完成功能開發」 | `UI Redesign \| NOT STARTED`、「V2 目前是從 V1 複製出來的骨架」 | `UI Redesign（V2-A） \| COMPLETE（CLOSED @ 5f88987）`、`Product Data Extension（V2-B，Mock Data） \| COMPLETE（CLOSED @ cb1bcbc）`；新增 V2-C 各階段狀態；刪除「骨架」段落 | git log 5f88987、cb1bcbc；C0～C5 驗收紀錄 | FIXED |
| D3 | README.md 專案目錄 | testpaths 過期 | `testpaths = v1/tests v2/tests` | `testpaths = v1/tests v2/tests labelgen/tests` | `pytest.ini:2` | FIXED |
| D4 | README.md 專案目錄 | v2「目前為骨架」「與 V1 相同」、V2 測試 199＋12；沒有 labelgen/、reports/v2c/ | `v2/ … 目前為骨架`、`V2 Mock Data（目前與 V1 內容相同）` | v2 加上 presentation.py、_icons.html、docs/DATA_FORMAT.md，「V2-B 擴充欄位，與 V1 不同」，V2 測試 372；新增 labelgen/、reports/v2c/ | `v2/app/` 檔案清單、`v2/app/models.py`；C4 pytest_v2 372 | FIXED |
| D5 | README.md 執行測試 | 測試數過期 | `V2：211 passed`、`完整：410 passed` | V2 372、新增 Labelgen 904、完整 1475；註明來自 C4，C5 沒有重跑 | `reports/v2c/c4/regression/regression_summary.txt` | FIXED |
| D6 | README.md 安裝方式表 | requirements.txt 套件少列 pillow | `fastapi、uvicorn、jinja2、pydantic、segno` | 加上 `pillow` | `requirements.txt` | FIXED |
| D7 | README.md 環境變數表 | 缺 labelgen 的 4 個環境變數 | 只有 FIA01_DATA_FILE、FIA01_V2_DATA_FILE、FIA01_BASE_URL | 加入 `FIA01_LABELGEN_DATA_FILE`、`_FONT`、`_FONT_INDEX`、`_BASE_URL`（預設值、適用範圍），以及 labelgen 的 Log 名稱 | `labelgen/app/config.py:21-23,62`、`labelgen/web/app.py:50` | FIXED |
| D8 | README.md 資料檔 | 「規則（V1；V2 目前相同）」 | `規則（V1；V2 目前相同）` | `規則（V1）`；說明 V2 另有 V2-B 擴充欄位及 is_mock_data，指向 `v2/docs/DATA_FORMAT.md`；說明 labelgen 使用 V2 規則 | `v2/app/models.py:91-128`、`v2/docs/DATA_FORMAT.md` | FIXED |
| D9 | DESIGN.md §1 階段表 | C3-A「待驗收」、C3-B／C3-C「未開始」、C4～C6「未開始」 | `開發完成，待驗收`、`未開始` | C3-A／C3-B／C3-C／C3 Runtime／C4／C5 ACCEPTED；C6-A 進行中；註明 Demo 定位 | 各階段驗收紀錄 | FIXED |
| D10 | DESIGN.md §10.8 | 寫「Origin／Referer＋POST＋CSRF token」，與實作不同 | `檢查 Origin／Referer 並使用 POST + CSRF token` | 保留 C0 原文並加「C6-A 註」：實作沒有 CSRF token、不檢查 Referer；列出 Host、Origin、Sec-Fetch-Site、Content-Type、Content-Length、標頭、CSP；說明 HMAC 識別碼是預覽一致性用途，不是 CSRF 防護 | `labelgen/web/app.py:6-15、73-80、141-163` | FIXED |
| D11 | DESIGN.md §11 | .gitattributes「目前沒有屬性」「建議（需授權）」 | `目前沒有 text／eol 屬性` | 保留 C0 盤點原文並加註：C1-B 已加入 3 條規則（未 commit） | `git diff HEAD -- .gitattributes` | FIXED |
| D12 | DESIGN.md §10.6 | 「Pillow 點陣 PDF」 | `PDF：Pillow 點陣 PDF` | 加註：改由 `render_pdf.py` 直接寫 FlateDecode／DeviceGray 無損 PDF | `labelgen/app/render_pdf.py`、RENDERING.md §4 | FIXED |
| D13 | DESIGN.md §2、§12 | 目錄樹與測試清單只到 C0 | C0 目錄樹、C0 測試 6 類 | §2 加註 C1 之後的模組與文件；§12 列出全部 17 個測試檔、904 項 | `labelgen/app/`、`labelgen/web/`、`labelgen/tests/test_*.py`（17 個） | FIXED |
| D14 | RENDERING.md §5、§6 | 瀏覽器渲染「留待 C5」、PDF 檢視器「未測試（C5）」 | `實際瀏覽器渲染…留待 C5`、`PDF 檢視器的實際顯示未測試（C5）` | 保留原文並加註；新增 §7「實際瀏覽器渲染驗收」（C2 Runtime、C3 Runtime、C3 Runtime Fix、C5），以及四項 NG 的 MEASUREMENT LIMITATION | reports/v2c/c2_runtime、c3_runtime、c3_runtime_fix、c5 | FIXED |
| D15 | WEB.md §6 範圍外 | 把 C3 Runtime 列為範圍外 | `實際瀏覽器列印結果的驗證（C3 Runtime）；…` | 改為「實體印表機列印與手機掃描實體標籤（PENDING）」；註明 C3 Runtime 已完成 | C3 Runtime ACCEPTED | FIXED |
| D16 | WEB.md §3 | 錯誤訊息語言只寫 X-UI-Lang | `由 X-UI-Lang（en／zh-TW）決定` | X-UI-Lang → 沒有時用 `?ui=` → 其他值為 en；另註明 details 只有英文（O2） | `labelgen/web/app.py:138`、`labelgen/web/i18n.py:184-185` | FIXED |
| D17 | WEB.md §3 | 標頭清單缺 X-Robots-Tag 和完整 CSP | `CSP（只允許 'self'，圖片允許 data:）` | 加上 `X-Robots-Tag: noindex, nofollow` 與完整 CSP 字串 | `labelgen/web/app.py:73-80` | FIXED |
| D18 | WEB.md §3 /api/meta | 少列欄位與排序 | `產品清單（只有 Type、S/N、is_mock_data）、版型、…` | 加上排序、`templates`（qr_area_mm、default_fields）、`default_template`、`default_dpi` | `labelgen/web/service.py:119-133` | FIXED |
| D19 | WEB.md 錯誤碼表 | 缺 CONFIG_INVALID | 無 | 新增「CONFIG_INVALID \| 400 \| 設定無效」 | `labelgen/web/app.py:62` | FIXED |
| D20 | WEB.md §3、§5 | 「8 KB」用語不一致 | `超過 8 KB`、`限制大小 8 KB` | `8 KiB` | `labelgen/web/app.py:55`（`8 * 1024`） | FIXED |
| D21 | requirements-dev.txt:5 | pillow 重複列出（`-r requirements.txt` 已包含，版本相同） | `pillow==13.0.0` | **未修改** | C6-A 授權第 9 節要求 requirements 不變；版本相同、不影響安裝；已在 README 安裝方式表說明「另外再列一次 pillow（版本相同）」 | KEPT（說明已文件化；是否刪除留待後續授權） |
| D22 | PRINT.md §1 Print CSS | Ctrl+P 沒有寫明驗證方式 | `沒有經過驗證就直接按 Ctrl+P：只印出一行…` | 加註「以 Chrome 列印管線等效驗證，沒有實際按下 Ctrl+P」；§4 驗收狀態也列出 | C3 Runtime guard、C5 guard | FIXED |

## 2. C6-A 新增發現及處理

| # | 文件／章節 | 新發現的問題 | 處理 | 依據 | 狀態 |
|---|---|---|---|---|---|
| A1 | README.md 啟動段、已知限制 | 「兩個 Server 實際同時啟動的情況尚未測試」已過時 | 改為「三個 Server 同時執行已在 C5 實測驗證」；已知限制中刪除這一條 | reports/v2c/c5（http_three、alive_*） | FIXED |
| A2 | README.md「跨版本共用」 | 只寫 tools、.venv、requirements，沒有說明 labelgen 唯讀使用 v2.app | 補充 labelgen 唯讀 import v2.app 與 gen_qr，不修改 v1／v2／tools | DESIGN.md §2；`labelgen/app/data.py`、`qr.py` | FIXED |
| A3 | README.md V2 啟動段 | V2 範例沒有寫 `?lang=zh-TW` | 補上（C5 實測 V2 中文頁 200） | reports/v2c/c5/http/http_three.tsv | FIXED |
| A4 | README.md 已知限制 | 沒有 V2-C 的已知限制，也沒有 V1／V2 favicon 404 | 新增 V2-C 已知限制表（14 項）和 favicon 既有行為 | C4／C5 報告、使用者 C5 確認 | FIXED |
| A5 | README.md | 沒有「後續正式資訊導入」 | 新增：產品資料、BASE_URL（UI 欄位、`FIA01_LABELGEN_BASE_URL`、優先順序、PowerShell 範例、限制）、正式標籤規格 | `labelgen/app/config.py:55-70`、`labelgen/web/static/app.js:166`；C5 BASE_URL 驗收 | FIXED |
| A6 | WEB.md §1 | 標題「需另行授權後才執行」已過時；缺 `FIA01_LABELGEN_FONT_INDEX`；沒有說明 BASE_URL 的實際使用方式（請求欄位 vs 環境變數預設） | 標題改為已實際啟動驗收；補上環境變數和 BASE_URL 使用方式 | `labelgen/app/config.py:62`、`labelgen/web/app.py`、`app.js:166`；C5 | FIXED |
| A7 | WEB.md 批量模式 | 沒有寫 ZIP 預設格式（只有 PNG、不含多頁 PDF） | 補上預設值 | `labelgen/web/templates/index.html:200-206`；C5 integ／zipall | FIXED |
| A8 | WEB.md | 沒有驗收狀態、C5、已知限制（O2 沒有文件化） | 新增 §7 驗收狀態與已知限制（含 O2 DEFERRED、StarletteDeprecationWarning、favicon） | C2～C5 報告 | FIXED |
| A9 | RENDERING.md 標題與開頭 | 標題只寫 B 版型、沒有驗收狀態；沒有多頁 PDF | 標題註明 A／C 共用 Renderer；新增驗收狀態；§4 補多頁 PDF | `labelgen/app/render_pdf.py:97-118`；C1-AC、C3-A、C4 | FIXED |
| A10 | TEMPLATES_AC.md | 沒有驗收狀態與 Demo 配置聲明 | 新增驗收狀態（C1-AC、人工畫面、C4、C5）與「Demo 配置」 | C1-AC、C4、C5 報告 | FIXED |
| A11 | BATCH.md §6、§9 | 記憶體峰值、真實 60 秒逾時沒有寫成 NOT TESTED；並行名額的釋放和失敗不交付部分輸出沒有集中說明；沒有驗收狀態 | §6 加註 NOT TESTED；§9 補並行名額、釋放規則、失敗處理；新增 §11 驗收狀態 | `labelgen/web/app.py:17-23`；C3-B F1、C3 Runtime、C4、C5 | FIXED |
| A12 | PRINT.md | 沒有 HTML 列印與多頁 PDF 列印的對照；沒有「另存為 PDF」實際存檔的驗收結果與整體驗收狀態 | 新增 §0 兩種列印方式對照、§4 驗收狀態（N1、另存為 PDF 6 份、四項 NG、五份 PDF、C5、PENDING 項目） | reports/v2c/c3_runtime_fix/dialog_save_check、C5 | FIXED |

## 3. 結果

- C4 列出的 22 項：21 項 FIXED，1 項 KEPT（D21：requirements 依授權必須不變，已在 README 說明）。
- C6-A 新增發現 12 項（A1～A12），全部 FIXED。
- 沒有發現需要修改程式的問題，沒有 STOP 事項。
- 過時的歷史描述一律保留原文並加「C6-A 註」，不刪除當時的紀錄；歷史報告和 C4 的 docs_consistency.md 都沒有修改。
