> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c2/C2_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：8910 bytes，SHA256 `ec8999596bcb4afd1087e03a62db00e89e3f66a6df549b182b562dfee34e7811`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c2.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C2 — Web 操作介面開發報告

- 日期：2026-11-29
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、分支、refs、local config 不變）
- 範圍：labelgen/web（FastAPI，127.0.0.1:8002）、C2 測試、Web 文件、A／C 版型文件同步
- 驗證方式：TestClient 與離線工具（**未啟動實際 Server 或瀏覽器**）
- 未執行：修改 V1、V2-B、產品 JSON、QR Generator、labelgen/app（排版、版型、Renderer）、.gitattributes、Git config；安裝套件；印表機；任何 Git 寫入；C3～C6

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| C2 測試 | 100 passed | regression/pytest_labelgen.* |
| labelgen | 641 passed = 541（ID 全部保留）+ 100 | regression/regression_summary.txt |
| V1／V2 | 199／372 passed，ID 與 refinement 基準相同 | regression/ |
| Full | 1212 passed = 1112 + 100；0 failed／error／skipped；exit 0 | regression/ |
| Warning | 只有既有的 StarletteDeprecationWarning（見第 7 節） | regression/regression_summary.txt |
| pip check | No broken requirements found | regression/pip_check.raw.bin |
| 預覽／下載一致性 | 49／49 OK（39 個情境 + 10 個失效探測） | consistency.tsv |
| 版型輸出基準 | B 16/16、A／C 96/96 與已驗收基準相同 | baselines.txt |
| 安全探測 | 23 項皆符合預期；抽樣回應無路徑或堆疊洩漏 | security_probe.tsv |
| 受保護檔案 | 2204 個不變 | state_compare.txt |
| labelgen/app | 18 個檔案（引擎、版型、QR、Renderer）不變 | state_compare.txt |
| 既有證據 | c0 24、c1b 73、c1b_optimization 52、c1ac 180 與 SHA256SUMS 相符 | state_compare.txt |

## 2. 新增及修改檔案

| 檔案 | 說明 |
|---|---|
| labelgen/web/__init__.py | 套件說明 |
| labelgen/web/__main__.py | 啟動：uvicorn，固定 127.0.0.1:8002 |
| labelgen/web/app.py | FastAPI App：Host／Origin／Content-Type／大小檢查、安全標頭、路由、錯誤處理 |
| labelgen/web/service.py | 預覽、下載、預覽 token、單獨 QR（呼叫既有核心與 gen_qr） |
| labelgen/web/models.py | Request Model |
| labelgen/web/i18n.py | 介面文字、錯誤訊息（英文／繁體中文） |
| labelgen/web/templates/index.html | 頁面 |
| labelgen/web/static/app.css、app.js | 樣式、前端邏輯（無外部資源） |
| labelgen/tests/test_web_c2.py | C2 測試 100 項 |
| labelgen/docs/WEB.md | Web 架構、API 規格、介面、安全、啟動方式 |
| labelgen/docs/TEMPLATES_AC.md | A、C 版型設計說明（C1-AC 待辦同步） |
| labelgen/docs/DESIGN.md（修改） | 只更新第 1 節階段表與文件指引（changes_DESIGN.diff；原檔 DESIGN_before.md.bin） |

沒有修改任何共用核心程式（labelgen/app）。Web 層沒有自己的排版、QR 或 Renderer。

## 3. Web 架構與 API

完整規格：labelgen/docs/WEB.md。

- `GET /`：操作頁面（`?ui=en`／`?ui=zh-TW`）。
- `GET /api/meta`：產品清單（只有 Type、S/N、is_mock_data）、版型、可選欄位與名稱、DPI、預設 BASE_URL、data_sha256。
- `POST /api/preview`：回傳 PNG 預覽（PNG Renderer 的實際輸出，data URL）、單獨 QR 預覽、標籤與 QR 資訊、警告、preview_token、data_sha256。
- `POST /api/download`：png／svg／pdf／qr-png／qr-svg，需附 preview_token 與 data_sha256。

### 預覽與下載一致性

- preview_token = HMAC-SHA256（伺服器程序的隨機金鑰；內容包含正規化設定、data_sha256、字型 SHA256、LabelLayout repr 的 SHA256）。
- 下載時伺服器重新讀取資料、重新排版、重新計算 token 並比對：
  - 資料或設定有任何不同 → 409 PREVIEW_STALE。
  - 偽造的 token、或來自另一個伺服器程序的 token → 也是 409。
- consistency.tsv：39 個情境（5 產品 × 3 版型 × 中英、203／600 DPI、04161 NONE／N/A／0）。
  - 下載 PNG = 預覽 PNG = 核心 Renderer 輸出。
  - SVG、PDF = 核心輸出；PDF 解壓縮影像 = 預覽 PNG 像素。
  - QR 解碼正確；單獨 QR PNG = gen_qr 參數輸出。
- 失效探測：7 種設定變更、暫存資料檔被修改、他程序 token → 全部 409；重新預覽後 → 200。

## 4. 介面設計

- 沿用 V2 產品頁的配色與簡潔風格；ETICA 只用文字，不使用 Logo；不載入外部字型、CDN 或遠端 JavaScript。
- 桌面（≥ 960 px）左設定、右預覽；手機上下排列，`overflow-x: hidden`、`minmax(0, 1fr)` 欄寬、長網址 `word-break`，按鈕與輸入欄至少 44 px。
- 顯示：標籤尺寸、DPI、輸出像素、QR 實際尺寸（含 Quiet Zone）、QR module、QR 版本／ECC、欄位字級、印出／省略欄位、資料版本、產品網址（複製／開啟）、警告、Mock Data 提示、錯誤與詳細資訊。
- 版型切換時自動套用該版型預設欄位；另有「恢復版型預設欄位」按鈕。
- 前端一致性：
  - 設定一變更，預覽立即標示失效並停用下載。
  - 預覽請求帶序號；只有最新且設定相符的回應會被採用。
  - 預覽失敗時清除預覽、停用下載。
  - 下載收到 409 時顯示訊息並自動重新預覽。
  - 產品文字只用 textContent。

## 5. 異常處理（皆無輸出、無截斷）

| 情況 | HTTP／代碼 |
|---|---|
| 產品不存在 | 404 PRODUCT_NOT_FOUND |
| JSON 無效、讀取失敗 | 503 DATA_UNAVAILABLE（路徑只寫在 console） |
| BASE_URL 無效、參數無效 | 400 INVALID_REQUEST |
| QR module 0.4～0.5 mm | 200 + 警告 QR_MODULE_BELOW_RECOMMENDED |
| QR module < 0.4 mm | 422 QR_TOO_DENSE |
| Layout Overflow | 422 LAYOUT_OVERFLOW（元素與原因） |
| 字型不存在 | 503 FONT_UNAVAILABLE |
| 缺字 | 422 GLYPH_MISSING（欄位與 U+碼位） |
| 預覽失效 | 409 PREVIEW_STALE（data_changed／settings_changed） |
| 輸出失敗 | 500 RENDER_FAILED |

## 6. 安全（security_probe.tsv、test_web_c2.py）

- Host：只接受 127.0.0.1:8002、localhost:8002；其他（含 127.0.0.1:8001、192.168.x、空值、相似網域）→ 400。
- POST：必須有同源 Origin；缺少、null、其他網域、https、不同 port、Sec-Fetch-Site 不是 same-origin → 403。
- 只接受 application/json（text/plain、表單 → 415）；超過 8 KB 或沒有 Content-Length → 413；未知欄位 → 400。
- 不送出任何 CORS 標頭（含 OPTIONS preflight）。
- 所有回應：no-store、nosniff、no-referrer、X-Frame-Options DENY、CSP；下載另加 `default-src 'none'; sandbox`。
- 路徑穿越（`..`、`%2e%2e`、`%2f`、`%5c`）、直接存取資料檔或原始碼、/docs、/openapi.json → 404。
- 錯誤回應不含資料檔或字型路徑、專案路徑、Traceback；meta 只有 Type／S/N／is_mock_data。
- SVG 下載中的產品文字經 XML escaping（`<script>` → `&lt;script&gt;`）；預覽 JSON 不含產品文字。
- 伺服器不連線 BASE_URL；同時產生上限 4（BUSY 429）。
- 啟動程式固定綁定 127.0.0.1:8002。

## 7. 已知限制與失敗分析

1. **沒有實際 Server 與瀏覽器驗證**（本次未授權）。以下只能在人工驗收時確認：
   - 前端 JavaScript 行為：設定切換、序號防止舊回應覆蓋、預覽失效顯示、下載 blob、複製網址、開啟產品頁。
   - 手機與桌面版面、無水平捲軸。
   - CSP 下的實際運作。
   - TestClient 只驗證了伺服器端與 JS 檔內容（無 innerHTML、無外部資源、包含序號檢查）。
2. **StarletteDeprecationWarning**：C2 測試 import `fastapi.testclient` 時產生，與 V1／V2／Full 基準中的警告完全相同（同一來源、同一類型），所以 labelgen 單獨執行時也出現這個警告；Full 的 Warning 類型不變。沒有用過濾方式隱藏。
3. 伺服器重新啟動後舊預覽全部失效（token 金鑰每次啟動重新產生），需重新預覽。
4. 預覽圖以 data URL 回傳：600 DPI 的 B／C 預覽約 0.1 MB 的 base64，不保存到磁碟。
5. **開發過程（未保存為證據）：**
   - 第一次執行 C2 測試時有 1 項失敗：JS 註解中的「never innerHTML」被測試誤抓。改為檢查 `.innerHTML` 屬性用法後全部通過。
   - 兩次用 shell heredoc 產生工具時發生錯誤：一次 bash 解析失敗，一次字串取代因跳脫字元失敗。兩次都沒有產生檔案，也沒有執行測試；改用檔案寫入工具建立。
6. 實體列印、手機掃描、PDF 檢視器與 SVG 瀏覽器渲染：NOT TESTED（C5）。

## 8. 本機啟動方式（需另行授權後執行）

```powershell
cd <專案根目錄>
.venv\Scripts\python.exe -m labelgen.web
```

開啟 <http://127.0.0.1:8002/>（中文：<http://127.0.0.1:8002/?ui=zh-TW>），以 Ctrl+C 停止。

若要從標籤點開產品資訊頁，V2 產品頁需另外啟動在 8001（`.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001`），同樣需要授權。
