# FIA01 電子產品標籤系統（Digital Product Label System）— V1／V2 Demo（PoC）

> **Demo／僅為示範資料。** 本專案不是正式系統。`v1/data/products.json` 和 `v2/data/products.json`
> 中的所有產品資料都是 Mock Data，不代表任何實際產品。
> **Demo 產生的 QR Code 嚴禁印製於正式產品。**

流程：Product S/N → 產品網址 → QR Code（PNG／SVG）→ 手機掃描 → 網頁依
`(ProductType, ProductSN)` 查詢 JSON → 顯示電子產品標籤。

固定網址、動態資料：修改 JSON 後，同一張 QR Code 就會顯示更新後的內容，
不需要重新產生 QR Code，也不需要重新啟動 Server。

## 版本狀態

| 版本 | 項目 | 狀態 |
|---|---|---|
| **V1 Demo** | Software Development | COMPLETE |
| | Overall Acceptance | CONDITIONAL ACCEPTANCE |
| | Physical Device Verification | PENDING |
| **V2 Demo** | Requirements & Design | COMPLETE |
| | Directory Restructure | COMPLETE |
| | Skeleton | COMPLETE |
| | UI Redesign | NOT STARTED |
| | Product Data Extension | NOT STARTED |
| | Physical Device Verification | NOT STARTED |

- V2 目前是從 V1 複製出來的**骨架**，畫面、文字和資料都與 V1 相同（包括「V1 Demo」提示），這是預期中的狀態。
- V2 **尚未**完成功能開發。

## 專案目錄

```text
FIA01/
├── .venv/                  共用 Python 虛擬環境（不納入版本管理）
├── requirements.txt        共用 Runtime 套件（固定版本）
├── requirements-dev.txt    共用 Runtime + 測試套件（固定版本）
├── requirements-lock.txt   共用完整 pip freeze 結果
├── pytest.ini              測試設定（testpaths = v1/tests v2/tests）
├── v1/                     V1 Demo 獨立程式（已驗收，維持不變）
│   ├── app/                main.py（路由、錯誤處理）· config.py · models.py · repository.py · i18n.py
│   │                       templates/ base.html label.html error.html · static/css/label.css
│   ├── data/products.json  V1 Mock Data
│   └── tests/              V1 測試（199 項）
├── v2/                     V2 Demo 獨立程式（目前為骨架，結構與 v1/ 相同）
│   ├── app/                同 v1/app 的結構，內部使用相對 import
│   ├── data/products.json  V2 Mock Data（目前與 V1 內容相同）
│   └── tests/              V2 測試（V1 複製的 199 項 + 版本隔離測試 12 項）
├── tools/
│   └── gen_qr.py           跨版本共用的 QR Code Generator（獨立單一檔案）
├── output/                 QR Code 輸出（不納入版本管理）
│   └── qr/                 V1 localhost QR；phase1d/ 為 V1 LAN QR；v2/ 供 V2 使用
└── reports/                驗收證據及報告
    ├── phase1c/  phase1d/  V1 驗收證據
    └── v2/                 V2 驗收證據（restructure/ 為目錄重構 R0～R3）
```

- V1 和 V2 各自擁有 App、Template、CSS、Model、Repository、i18n、資料和測試，彼此不共用程式。
- 跨版本共用的只有 `tools/`、`.venv/` 和 requirements 檔案。目前沒有 `common/` 目錄。

## 環境需求

- Windows，Python 3.14.7（使用既有安裝）
- 專案獨立虛擬環境 `.venv`，V1 和 V2 共用（不使用全域套件，不使用 `--system-site-packages`）

## 安裝方式

```powershell
cd D:\lewis_ProJ\FIA01
python -m venv .venv
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt
.venv\Scripts\python.exe -m pip check
```

| 檔案 | 內容 |
|---|---|
| `requirements.txt` | Runtime 套件：fastapi、uvicorn、jinja2、pydantic、segno（固定版本） |
| `requirements-dev.txt` | Runtime 套件 + pytest、httpx、zxing-cpp、pillow（固定版本） |
| `requirements-lock.txt` | 完整 `pip freeze` 結果，含所有間接依賴 |

## 啟動 Web App

所有指令都在專案根目錄 `D:\lewis_ProJ\FIA01` 執行。按 **Ctrl+C** 停止 Server。

### V1（Port 8000）

```powershell
.venv\Scripts\python.exe -m uvicorn v1.app.main:app --host 127.0.0.1 --port 8000
```

開啟 `http://127.0.0.1:8000/FIA01/9875513-04158`（加上 `?lang=zh-TW` 會顯示繁體中文）。

### V2（Port 8001）

```powershell
.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001
```

開啟 `http://127.0.0.1:8001/FIA01/9875513-04158`。

- 目錄重構後，舊指令 `uvicorn app.main:app` **已經不能使用**。
- V1 和 V2 設計上可以用不同 Port 同時執行。雙版本的隔離已經用 TestClient 在同一個 Process 中驗證過，
  但**兩個 Server 實際同時啟動的情況尚未測試**。
- 區網手機測試需要綁定區網位址，可能會觸發 Windows Firewall 提示，必須另外取得授權。

### 版本環境變數

| 變數 | 用途 | 適用範圍 |
|---|---|---|
| `FIA01_DATA_FILE` | 指定 V1 資料檔（預設 `v1/data/products.json`） | 只有 V1 |
| `FIA01_V2_DATA_FILE` | 指定 V2 資料檔（預設 `v2/data/products.json`） | 只有 V2 |
| `FIA01_BASE_URL` | QR Code 的 BASE_URL | 只有 `tools/gen_qr.py` |

兩個版本的資料環境變數**不可以混用**：設定 `FIA01_DATA_FILE` 不會影響 V2，設定 `FIA01_V2_DATA_FILE` 也不會影響 V1。
Log 名稱：V1 為 `fia01`，V2 為 `fia01.v2`。

## 網址與回應（V1、V2 相同）

| 請求 | 回應 |
|---|---|
| 存在的 `/{ProductType}/{ProductSN}` | 200 電子標籤頁 |
| 不存在的 Type／S/N、組合不存在、非法字元、其他任何路徑 | 404 錯誤頁 |
| 執行中資料檔不存在或無效 | 503 錯誤頁（不使用舊資料） |
| 非預期錯誤 | 500 錯誤頁（不顯示內部細節） |

- 路徑大小寫敏感，不做自動轉址。
- `/docs`、`/redoc`、`/openapi.json` 已關閉；資料檔不對外提供。
- 回應包含 `Cache-Control: no-store` 及 `X-Robots-Tag: noindex`，不發送 Cookie。
- 語言：`?lang=en`（預設）或 `?lang=zh-TW`；其他值一律使用英文。

## 產生 QR Code（共用 `tools/gen_qr.py`）

```powershell
# V1（預設 BASE_URL http://localhost:8000，輸出到 output/qr/）
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158

# V2（Port 8001，輸出到 output/qr/v2/，不會覆蓋 V1 的 QR）
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158 --base-url http://localhost:8001 --out output\qr\v2

# 區網測試範例（需另行授權）
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158 --base-url http://192.168.x.x:8000 --out output\qr\<目錄>
```

- 兩個版本的產品網址格式相同（`/{ProductType}/{ProductSN}`），差別只在 BASE_URL 的 Port 和輸出目錄。
- BASE_URL 優先順序：`--base-url` ＞ 環境變數 `FIA01_BASE_URL` ＞ `http://localhost:8000`。
- 產生 V2 的 QR 時，**一定要**同時指定 `--base-url`（8001）和 `--out output\qr\v2`。
- **Localhost QR 與 LAN QR 的差別**：
  - `localhost` 或 `127.0.0.1` 只能在執行 Server 的這台電腦上開啟，手機掃描後無法連線。
  - 手機測試需要使用區網 IP 的 BASE_URL，而且 IP 改變後必須重新產生 QR Code。
- BASE_URL 可以包含路徑前綴（例如 `https://pp.etica.tw/label`）。這個功能只負責組合網址，
  Web App 的子路徑部署**尚未**實作。
- BASE_URL 必須是 http／https，且具備合法的主機名稱或 IP 及合法 Port；不可包含帳號密碼、
  Query String、Fragment、空白、控制字元或非 ASCII 字元。
- 輸出：`{out}/{Type}_{SN}.png` 及 `.svg`（ECC M、Quiet Zone 4 modules、Scale 10）。
- QR Code Generator 是獨立的單一檔案：不讀取 `products.json`、不 import 任何版本的 Web App、
  也不需要 Server。它可以產生不存在 S/N 的 QR Code（用於 HTTP 404 測試）。

## 執行測試

```powershell
.venv\Scripts\python.exe -m pytest v1/tests -q     # V1：199 passed
.venv\Scripts\python.exe -m pytest v2/tests -q     # V2：211 passed（199 + 版本隔離 12）
.venv\Scripts\python.exe -m pytest -q              # 完整：410 passed
.venv\Scripts\python.exe -m pip check
```

目前基準：0 failed、0 skipped、1 個既有 Warning（StarletteDeprecationWarning，見 F-19）。

測試使用 FastAPI TestClient 和暫存資料檔，不會啟動 Server、不會開啟任何網路 Port，
也不會修改任何版本的 `products.json`。

### 已知問題：pytest 預設暫存目錄

在本機環境中，pytest 結束時清理預設暫存目錄 `%TEMP%\pytest-of-<使用者>\pytest-current`
可能會發生「存取被拒」。這時測試本身全部通過，但 exit code 會是 1。

替代方式是用 `--basetemp` 指定**專用的暫存目錄**：

```powershell
New-Item -ItemType Directory -Force "$env:TEMP\fia01-pytest" | Out-Null
.venv\Scripts\python.exe -m pytest -q --basetemp="$env:TEMP\fia01-pytest\run-all"
```

- `--basetemp` 的**父目錄**（上例為 `fia01-pytest`）必須先存在，否則測試會出現 FileNotFoundError。
  第一行指令會在父目錄不存在時建立它；如果已經存在，則不做任何變更。
- pytest 每次執行前，會**清空** `--basetemp` 指定的目錄。所以一定要使用**專用、不存放任何其他資料**的路徑，
  不可以指向專案目錄、`reports/`、`output/` 或其他既有資料夾。
- 建議每次執行使用不同的子目錄名稱（例如 `run-v1`、`run-v2`、`run-all`）。
- 不需要刪除系統的 symlink，也不需要系統管理員權限。

## 資料檔

`vN/data/products.json`（或該版本環境變數指定的檔案）是 JSON 陣列，每筆資料的欄位如下：

| 欄位 | 規則（V1；V2 目前相同） |
|---|---|
| `product_type`、`product_sn` | 必填，只能使用 `A-Z a-z 0-9 -`，長度 1–64；兩者組合為唯一查詢鍵 |
| `label_date` | 必填，字串格式 `yyyy-mm-dd`，必須是實際存在的日期，不含時間及時區 |
| `voltage` | 必填，**字串**，正數小數（`"3.6"`、`"3.60"`、`"48"`）；依原始字串顯示 |
| `voltage_unit` | 必填，只允許 `"V"` |
| `ul_status` | 必填，只允許 `"not_provided"` |
| `ul_number`、`ul_info` | 選填；`ul_status` 為 `not_provided` 時必須是 `null` |

資料檔在**每次請求**時重新讀取並驗證。任何問題都會讓整份資料失效（Fail-closed）：
未知欄位、同一物件內重複 Key、重複的 `(product_type, product_sn)`、
無效的日期／電壓／單位／UL 狀態、JSON 格式錯誤。
啟動時發現問題，Server 會拒絕啟動，並在 Console 顯示原因；
執行中發現問題，回應 503，直到資料修正為止（不需要重新啟動）。

## 驗收證據

| 位置 | 內容 |
|---|---|
| `reports/phase1c/`、`reports/phase1d/` | V1 驗收證據（原位保留，不搬移、不覆蓋） |
| `reports/v2/restructure/` | 目錄重構 R0～R3 驗收證據 |
| `output/qr/`、`output/qr/phase1d/` | V1 的 localhost QR 和 LAN QR（原位保留） |
| `reports/v2/`、`output/qr/v2/` | 之後 V2 新增報告和 QR 的存放位置 |

`reports/phase1d/qr_sheet.html` 以相對路徑引用 `output/qr/phase1d/`，所以兩者都必須維持原位。

## 已知限制

- 每次請求都會重新讀取 JSON 檔，只適用少量資料。
- 儲存 JSON 的瞬間如果剛好有請求讀取，可能會短暫回應 503。
- 只支援 HTTP；只供本機或區網展示，不可對 WAN 開放。
- 流水號形式的 S/N 可以被推測（見 DEFERRED F-16）。
- CSS 使用根路徑 `/static/...`，如果改為子路徑部署，需要調整。
- Starlette 的 TestClient 會顯示 `httpx` 棄用 Warning（不影響測試結果，見 F-19）。
- 測試中的 SVG 驗證使用一個只支援 Segno SVG 輸出格式的專用解析器；
  SVG 在瀏覽器中的實際渲染另行人工驗證。
- V1 和 V2 兩個 Server 實際同時啟動的情況尚未測試。
- `fia01.v2` 是 `fia01` 的子 Logger，V2 的 log 在 logging 階層中會往上傳遞到 `fia01`。
- `tools/gen_qr.py` 的測試會在 V1 和 V2 中各執行一次（這是預期中的重複）。
- V1 的實體手機及區網驗證尚未完成（Physical Device Verification：PENDING）。

## DEFERRED 項目（不在 Demo 範圍）

F-01 Label Date 定義 · F-02 Voltage 定義 · F-03 S/N 規則 ·
F-04 FIA01 分類 · F-05 UL 資料 · F-06 適用法規 · F-07 正式網域 ·
F-08 Server 作業系統 · F-09 資料來源 · F-10 Database · F-11 MES · F-12 WAN／LAN ·
F-13 標籤尺寸 · F-14 QR Code 印製規格 · F-15 Logo／品牌規範 · F-16 公開資料範圍及安全性 ·
F-17 Atomic Write／資料版本管理 · F-18 其他 UL 狀態 ·
F-19 Starlette TestClient／httpx 棄用及未來套件相容性評估 ·
F-20 StaticFiles 路由轉址行為及 D-15 HTTP Response Status 驗證一致性
（V1 Demo 接受 `GET /static` 回 HTTP 307 轉址至 `/static/` 後回 HTTP 404 的既有行為）。
