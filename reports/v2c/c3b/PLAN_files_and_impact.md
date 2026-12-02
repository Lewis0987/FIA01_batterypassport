# C3-B：實際修改與新增檔案、影響範圍（修改前列出）

基準：feature/v2-demo @ cb1bcbc；labelgen 752、Full 1323；C3-A 已驗收。原檔備份在 before/*.bin。

**結論：** C3-A 核心（batch.py、bundle.py、render*.py、config.py、errors.py）不需要修改。Web 層直接呼叫：
- `plan_batch()`、`BatchSettings`、`Deadline`
- `build_zip()`、`BundleOptions`、`build_multipage_pdf()`
- 既有的 `render(layout, font, "png")`，用來產生預覽圖

## 修改（只在 labelgen/web/ 內）

| 檔案 | 修改 | 影響範圍 |
|---|---|---|
| web/models.py | 新增 BatchItemModel、BatchSettingsModel（items、template、dpi、lang、fields、show_na、base_url）、BatchDownloadRequest（加上 batch_token、data_sha256、kind zip／multipage-pdf、formats、include_multipage）；都是 extra=forbid、strict | 單筆的 Model 不變 |
| web/service.py | 新增批量識別碼與預覽、下載，見下方 | 單筆的 preview／download／_token／4096 筆紀錄不變；meta 只新增 `batch` 物件 |
| web/app.py | 新增路由、body 上限、並行控制、錯誤對應，見下方 | 單筆路由、8 KiB 上限、單筆 BUSY 行為不變 |
| web/i18n.py | 新增批量相關的介面文字（中英文）和錯誤訊息（BATCH_FAILED、BATCH_TOO_LARGE、BATCH_TIMEOUT、BATCH_BUSY） | 只新增 |
| web/templates/index.html | 新增模式切換、批量產品選擇區、批量輸出區（預設隱藏）；單筆的元素和 ID 不變；不新增任何 src／href | 單筆的 DOM 不變 |
| web/static/app.js | 新增批量模式，見下方 | 單筆的自動預覽、序號、F3 提示行為不變 |
| web/static/app.css | 批量清單、縮圖、分頁、格式選擇的樣式；RWD | 只新增 |

**service.py 的新增內容：**
- 批量識別碼使用另一把金鑰：`HMAC(secret, "fia01-batch-token-v1")`。
- 識別碼內容：`{"kind": "batch", 設定, 依順序的完整產品清單, data_sha256, font_sha256, 每筆排版雜湊的清單}`。
- 獨立的簽發紀錄：OrderedDict 256 筆，加 Lock。
- batch_preview：一次快照 → plan_batch → 逐筆產生預覽 PNG，每筆前檢查 Deadline。
- batch_download：重新讀快照、重新排版並重算識別碼，不符就回 409（失效原因的判定方式和單筆相同）→ 呼叫 build_zip 或 build_multipage_pdf，與預覽使用同一個 Deadline。

**app.py 的新增內容：**
- 路由：POST /api/batch/preview、POST /api/batch/download。
- body 上限：只有這兩個路由放寬到 16 KiB，其他路由維持 8 KiB（middleware 和 read_json 都依路徑判斷）。
- 並行控制：批量另外使用一個並行名額（同時 1 個），額滿時回 429 BATCH_BUSY。名額在**工作執行緒結束時**才釋放（release 寫在執行緒函式的 finally），用戶端中斷連線或逾時都不會提早釋放。
- 錯誤對應：BATCH_FAILED 回 422，並附上每筆結果（只含安全的細節）；BATCH_TOO_LARGE 回 422；BATCH_TIMEOUT 回 503。

**app.js 的新增內容：**
- 模式切換：切換時讓另一個模式進行中的請求失效（各自的序號＋模式檢查）。
- 批量產品清單：依資料檔順序、搜尋、全選目前搜尋結果、取消全選、總數；超過 50 筆時明確提示並停用預覽，不會截斷。
- 手動預覽、逐筆結果、分段顯示（每次 10 筆）。
- 預覽圖轉成 Blob URL 並延遲載入；失效、模式切換或重新預覽時 revoke 舊的 URL，並丟棄回應內容。
- 會影響標籤內容的設定改變時，讓批量預覽失效並停用下載。格式勾選和「是否加入多頁 PDF」屬於包裝選項，不會讓預覽失效（排版不受影響；下載時伺服器一樣會重新驗證識別碼）。
- 收到 409 時：顯示原因，預覽失效，持續提示「請重新產生預覽」。批量不會自動重新預覽，也不會自動重新下載。

## 新增

| 檔案 | 內容 |
|---|---|
| labelgen/tests/test_web_c3b.py | C3-B 的 TestClient 測試 |
| labelgen/docs/WEB.md（修改） | 新增批量 API、UI、識別碼、上限的說明 |
| labelgen/docs/BATCH.md（修改） | 第 8 節後補上 Web 層的說明（C3-B） |

不修改：labelgen/app（含 C3-A）、版型、Renderer、產品資料、V1、V2、Git 設定。
