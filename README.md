# FIA01 電子產品標籤系統（Digital Product Label System）— V1／V2／V2-C Demo（PoC）

> **Demo／僅為示範資料。** 本專案不是正式系統。`v1/data/products.json` 和 `v2/data/products.json`
> 中的所有產品資料都是 Mock Data，不代表任何實際產品。
> **Demo 產生的 QR Code 和標籤嚴禁印製或貼在正式產品上。** 所有 V2-C 標籤固定印有「DEMO — NOT FOR PRODUCTION」。

流程：Product S/N → 產品網址 → QR Code → 手機掃描 → 網頁依 `(ProductType, ProductSN)` 查詢 JSON → 顯示電子產品標籤。

固定網址、動態資料：修改 JSON 後，同一張 QR Code 就會顯示更新後的內容，
不需要重新產生 QR Code，也不需要重新啟動 Server。

## 系統介紹

| 系統 | 用途 | 位址（只限本機） | 資料 |
|---|---|---|---|
| **V1 Demo** | 第一版電子產品資訊頁（PoC，已驗收，維持不變） | 127.0.0.1:8000 | `v1/data/products.json` |
| **V2 Demo** | 第二版電子產品資訊頁：V2-A 新 UI／RWD、V2-B 擴充產品欄位與 Mock Data 標示 | 127.0.0.1:8001 | `v2/data/products.json` |
| **V2-C Label Generator** | 用 V2 產品資料製作含 QR Code 的實體產品標籤：預覽、下載、批量、列印 | 127.0.0.1:8002 | 唯讀使用 `v2/data/products.json` |

- V1 和 V2 是「手機掃描 QR Code 後看到的產品資訊頁」；Label Generator 是「產生要貼在產品上的標籤」的操作工具。
- Label Generator 產生的 QR Code 指向 **V2 產品資訊頁**（預設 `http://localhost:8001/FIA01/<S/N>`），不是 8000 或 8002。
- 目前三者都是 **Demo 版本**：資料、網址、標籤尺寸和欄位配置都是 Demo 設定，不是正式量產規格（見「後續正式資訊導入」）。

## 版本狀態

| 版本 | 項目 | 狀態 |
|---|---|---|
| **V1 Demo** | Software Development | COMPLETE |
| | Overall Acceptance | CONDITIONAL ACCEPTANCE |
| | Physical Device Verification | PENDING |
| **V2 Demo** | Requirements & Design、Directory Restructure、Skeleton | COMPLETE |
| | UI Redesign（V2-A） | COMPLETE（CLOSED @ 5f88987） |
| | Product Data Extension（V2-B，Mock Data） | COMPLETE（CLOSED @ cb1bcbc） |
| | Physical Device Verification | NOT STARTED |
| **V2-C Label Generator** | C0 核心、C1 Renderer 與 A／B／C 版型、C2 單筆 Web、C3 批量與列印 | ACCEPTED |
| | C3 Runtime（Chrome／Edge）、C3 人工操作驗收 | ACCEPTED |
| | C4 Final Regression | ACCEPTED |
| | C5 Integration Verification（三系統整合） | ACCEPTED |
| | C6 文件同步、Git 提交範圍、Commit 與 Demo 結案 | C6-A 文件同步進行中；C6-B／C6-C 未開始 |
| | 實體印表機列印、手機掃描實體標籤 | PENDING |

## 專案目錄

```text
FIA01/
├── .venv/                  共用 Python 虛擬環境（不納入版本管理）
├── requirements.txt        共用 Runtime 套件（固定版本）
├── requirements-dev.txt    共用 Runtime + 測試套件（固定版本）
├── requirements-lock.txt   共用完整 pip freeze 結果
├── pytest.ini              測試設定（testpaths = v1/tests v2/tests labelgen/tests v3/tests v3/web/tests；Full 1826 項）
├── v1/                     V1 Demo 獨立程式（已驗收，維持不變）
│   ├── app/                main.py（路由、錯誤處理）· config.py · models.py · repository.py · i18n.py
│   │                       templates/ base.html label.html error.html · static/css/label.css
│   ├── data/products.json  V1 Mock Data
│   └── tests/              V1 測試（199 項）
├── v2/                     V2 Demo 獨立程式（V2-A UI、V2-B 資料擴充）
│   ├── app/                v1/app 的結構，加上 presentation.py、templates/_icons.html；內部使用相對 import
│   ├── data/products.json  V2 Mock Data（V2-B 擴充欄位，與 V1 不同）
│   ├── docs/DATA_FORMAT.md V2 資料格式說明
│   └── tests/              V2 測試（372 項：含版本隔離、V2-A UI、V2-B Mock Data）
├── labelgen/               V2-C Label Generator（唯讀使用 v2.app 與 tools/gen_qr.py）
│   ├── app/                核心：設定、資料快照、欄位、排版、QR、版型 A／B／C、PNG／SVG／PDF Renderer、批量、ZIP
│   ├── web/                Web 介面（FastAPI）：app.py · service.py · models.py · i18n.py · templates/ · static/
│   ├── tests/              Label Generator 測試（904 項）
│   └── docs/               DESIGN · RENDERING · TEMPLATES_AC · WEB · BATCH · PRINT
├── v3/                     V3 JSON API 及 CSR Frontend（唯讀使用 v2.app 的資料模型與 Repository）
│   ├── app/ · tests/       Backend API；V3 Backend 測試（201 項）
│   ├── web/                Frontend：site.py · page.html · assets/；tests/ Python 測試（150 項）；jstests/ JavaScript 測試（26 項，Node 內建測試，不計入 pytest）
│   └── docs/               API.md · FRONTEND.md
├── tools/
│   └── gen_qr.py           跨版本共用的 QR Code Generator（獨立單一檔案）
├── output/                 QR Code 輸出（不納入版本管理）
│   └── qr/                 V1 localhost QR；phase1d/ 為 V1 LAN QR；v2/ 供 V2 使用
└── reports/                驗收證據及報告
    ├── phase1c/  phase1d/  V1 驗收證據
    ├── v2/                 V2 驗收證據（restructure/ 目錄重構、ui/ V2-A、data/ V2-B）
    └── v2c/                V2-C 各階段驗收證據（c0 ～ c5、c6a，各有 SHA256SUMS.txt）
```

- V1 和 V2 各自擁有 App、Template、CSS、Model、Repository、i18n、資料和測試，彼此不共用程式。
- 跨版本共用的有 `tools/gen_qr.py`、`.venv/` 和 requirements 檔案。目前沒有 `common/` 目錄。
- `labelgen/` 唯讀 import V2 的資料模型、Repository、presentation、i18n 和 `tools/gen_qr.py`；不修改 `v1/`、`v2/`、`tools/`，也不寫入產品資料。

## 系統架構

```text
                 tools/gen_qr.py（共用 QR Generator：URL 組成與驗證、QR 矩陣）
                        │                         │
   v1/data/products.json│      v2/data/products.json（唯讀）
           │            │            │                 │
   V1 Demo (8000)       │     V2 Demo (8001)    V2-C Label Generator (8002)
   產品資訊頁            │     產品資訊頁  ◀────── 標籤上的 QR：<BASE_URL>/FIA01/<S/N>
                        │                         （預設 BASE_URL = http://localhost:8001）
```

- 三套系統是**獨立的程序**，各自啟動、各自停止。C5 已驗證三者可以同時執行，停止其中一台不影響另外兩台。
- **資料隔離：**
  - V1 只讀 `FIA01_DATA_FILE`（預設 `v1/data/products.json`）。
  - V2 只讀 `FIA01_V2_DATA_FILE`（預設 `v2/data/products.json`）。
  - Label Generator 只讀 `FIA01_LABELGEN_DATA_FILE`（預設 `v2/data/products.json`），並沿用 V2 的資料驗證規則。
  - 三者都不寫入產品資料。
- **標籤與產品資訊頁的關係：**
  - 標籤上印的欄位值和 V2 產品頁用相同的 presentation 規則產生。
  - QR Code 的網址是 `<BASE_URL>/<ProductType>/<ProductSN>`，C5 用 QR 解碼網址開啟 V2 產品頁，確認內容一致。
- Label Generator 產生標籤時不連線 BASE_URL，只做驗證後寫入 QR 和連結。

## 環境需求

- Windows，Python 3.14.7（使用既有安裝）。
- 專案獨立虛擬環境 `.venv`，V1、V2、Label Generator 共用（不使用全域套件，不使用 `--system-site-packages`）。
- Label Generator 使用 Windows 系統字型 Noto Sans TC（預設 `C:\Windows\Fonts\NotoSansTC-VF.ttf`），字型檔不放在 Repository 中。
  - 驗收環境使用的字型檔為 `NotoSansTC-VF.ttf`（11,942,912 bytes，SHA256 `c6481c5d93420aeac11087367dae56ae7492eb1989ce42f4ca5d5aa5e2db3116`）。這個 SHA256 只用來識別本次驗收環境，程式不會強制檢查；換成其他版本的字型，輸出和逐 byte 比對結果會不同。
  - 字型必須事先存在於執行環境。本專案不提供、不打包，也不會自動安裝系統字型。
  - 缺少字型時不使用替代字型：Label Generator 回應錯誤 `FONT_UNAVAILABLE`（HTTP 503），不產生標籤；可用 `FIA01_LABELGEN_FONT` 指定其他字型檔（見「環境變數」）。

## 安裝方式

專案已經有可用的 `.venv`，直接使用即可，以下指令都用 `.venv\Scripts\python.exe` 執行。只有在需要重建虛擬環境時，才執行：

```powershell
cd <專案根目錄>
python -m venv .venv
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt
.venv\Scripts\python.exe -m pip check
```

| 檔案 | 內容 |
|---|---|
| `requirements.txt` | Runtime 套件：fastapi、uvicorn、jinja2、pydantic、segno、pillow（固定版本） |
| `requirements-dev.txt` | `-r requirements.txt` + pytest、httpx、zxing-cpp；另外再列一次 pillow（版本相同） |
| `requirements-lock.txt` | 完整 `pip freeze` 結果，含所有間接依賴 |

## 啟動及操作方式

所有指令都在專案根目錄執行。按 **Ctrl+C** 停止 Server。三個 Server 都只綁定 127.0.0.1（loopback），不要對 LAN／WAN 開放。

### V1（Port 8000）

```powershell
.venv\Scripts\python.exe -m uvicorn v1.app.main:app --host 127.0.0.1 --port 8000
```

開啟 `http://127.0.0.1:8000/FIA01/9875513-04158`（加上 `?lang=zh-TW` 會顯示繁體中文）。

### V2（Port 8001）

```powershell
.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001
```

開啟 `http://127.0.0.1:8001/FIA01/9875513-04158`（加上 `?lang=zh-TW` 會顯示繁體中文）。

### V2-C Label Generator（Port 8002）

```powershell
.venv\Scripts\python.exe -m labelgen.web
```

- 固定綁定 `127.0.0.1:8002`（沒有可改變 host 或 port 的參數）。
- 英文介面：<http://127.0.0.1:8002/>
- 繁體中文介面：<http://127.0.0.1:8002/?ui=zh-TW>
- 標籤上的 QR 預設指向 V2 產品頁，所以要從標籤開啟產品頁時，V2（8001）也必須在執行中。

### 補充

- 目錄重構後，舊指令 `uvicorn app.main:app` **已經不能使用**。
- 三個 Server 同時執行已在 C5 實測驗證：Chrome／Edge、loopback。
- 區網手機測試需要綁定區網位址，可能會觸發 Windows Firewall 提示，必須另外取得授權。

### 環境變數

| 變數 | 用途 | 適用範圍 |
|---|---|---|
| `FIA01_DATA_FILE` | 指定 V1 資料檔（預設 `v1/data/products.json`） | 只有 V1 |
| `FIA01_V2_DATA_FILE` | 指定 V2 資料檔（預設 `v2/data/products.json`） | 只有 V2 |
| `FIA01_BASE_URL` | QR Code 的 BASE_URL | 只有 `tools/gen_qr.py` 的 CLI |
| `FIA01_LABELGEN_DATA_FILE` | Label Generator 的產品資料（預設 `v2/data/products.json`，唯讀） | 只有 Label Generator |
| `FIA01_LABELGEN_FONT` | 字型檔（預設 `C:\Windows\Fonts\NotoSansTC-VF.ttf`） | 只有 Label Generator |
| `FIA01_LABELGEN_FONT_INDEX` | 字型索引（.ttc 用，預設 `0`） | 只有 Label Generator |
| `FIA01_LABELGEN_BASE_URL` | 標籤 BASE_URL 欄位的預設值（預設 `http://localhost:8001`） | 只有 Label Generator |

- 各版本的資料環境變數**不可以混用**：設定 `FIA01_DATA_FILE` 不會影響 V2，設定 `FIA01_V2_DATA_FILE` 也不會影響 V1 或 Label Generator。
- Label Generator 的環境變數只在啟動時讀取；未設定或空白時使用預設值。
- Log 名稱：V1 為 `fia01`，V2 為 `fia01.v2`，Label Generator Web 為 `fia01.labelgen.web`。

## Label Generator 功能

- **單筆標籤：**
  - 選擇 Product Type 與 S/N（可搜尋），變更設定後自動預覽。
  - 下載 PNG／SVG／PDF，以及單獨的 QR Code（PNG／SVG）。
  - 複製產品網址、開啟 V2 產品資訊頁。
- **批量標籤：**
  - 搜尋、多選、全選，最多 50 筆。
  - 套用共用設定後手動產生預覽。
  - 下載 ZIP：可選 PNG／SVG／PDF 和多頁 PDF，含 `manifest.json`（列出每個檔案的大小與 SHA256）。
  - 下載獨立的多頁 PDF（每筆一頁）。
  - 任一筆失敗時整批拒絕，不交付部分輸出。
- **版型：** A 60 × 40 mm、B 100 × 80 mm、C 50 × 100 mm（Demo 配置）。
- **解析度：** 203／300／600 DPI。
- **語言：** 介面與標籤都支援英文和繁體中文。
- **欄位：** 13 個可選欄位，各版型有預設欄位；可顯示 N/A；文字一律不截斷，放不下時拒絕（Layout Overflow）。
- **BASE_URL：** 由畫面欄位設定，必須是 http／https，長度最多 200 字元；預設值見環境變數。
- **列印：**
  - 單筆 HTML 列印：先經過列印前資料一致性驗證（`/api/verify`，比對識別碼與 PNG SHA256），通過後才開啟列印視窗；列印區有紙張、縮放、邊界、頁首頁尾的提示。
  - 批量列印：下載多頁 PDF，由使用者在 PDF 檢視器中以實際大小列印。
- **預覽與輸出一致：** 預覽識別碼（HMAC）綁定設定、資料和字型。資料更新、設定變更或 Server 重啟後，舊預覽失效（409），需要重新預覽；不會自動重新下載或列印。

詳細說明：

- `labelgen/docs/DESIGN.md`：設計與 C0 核心。
- `labelgen/docs/RENDERING.md`：輸出格式。
- `labelgen/docs/TEMPLATES_AC.md`：A／C 版型。
- `labelgen/docs/WEB.md`：Web 介面與 API。
- `labelgen/docs/BATCH.md`：批量、ZIP、多頁 PDF。
- `labelgen/docs/PRINT.md`：列印。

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
- Label Generator 的 API 與安全設定見 `labelgen/docs/WEB.md`。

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
- BASE_URL 優先順序（只適用 `gen_qr.py` CLI）：`--base-url` ＞ 環境變數 `FIA01_BASE_URL` ＞ `http://localhost:8000`。
- 產生 V2 的 QR 時，**一定要**同時指定 `--base-url`（8001）和 `--out output\qr\v2`。
- Label Generator 不使用這個 CLI 和 `FIA01_BASE_URL`，它直接呼叫 `gen_qr.py` 的函式，有自己的 BASE_URL 設定（見「後續正式資訊導入」）。
- **Localhost QR 與 LAN QR 的差別：**
  - `localhost` 或 `127.0.0.1` 只能在執行 Server 的這台電腦上開啟，手機掃描後無法連線。
  - 手機測試需要使用區網 IP 的 BASE_URL，而且 IP 改變後必須重新產生 QR Code。
- BASE_URL 可以包含路徑前綴（例如 `https://pp.etica.tw/label`）。這個功能只負責組合網址，
  Web App 的子路徑部署**尚未**實作。
- BASE_URL 必須是 http／https，且具備合法的主機名稱或 IP 及合法 Port；不可包含帳號密碼、
  Query String、Fragment、空白、控制字元或非 ASCII 字元。
- 輸出：`{out}/{Type}_{SN}.png` 及 `.svg`（ECC M、Quiet Zone 4 modules、Scale 10）。
- QR Code Generator 是獨立的單一檔案：不讀取 `products.json`、不 import 任何版本的 Web App、
  也不需要 Server。它可以產生不存在 S/N 的 QR Code（用於 HTTP 404 測試）。

## 後續正式資訊導入

目前 V2-C 是 **Demo 開發基準**。取得正式資訊後，再另行確認產品資料、BASE_URL、參數及必要的程式修改範圍；以下說明現有的調整能力和限制。

### 產品資料

- 目前使用 `v2/data/products.json`（5 筆 Demo／Mock 產品）。格式與驗證規則見 `v2/docs/DATA_FORMAT.md`。
- 取得實際產品資料後，可依現有資料結構更新這個檔案；也可以用 `FIA01_V2_DATA_FILE`（V2）和 `FIA01_LABELGEN_DATA_FILE`（Label Generator）指定其他檔案。兩者必須指向同一份資料，標籤上的 QR 才會對應到相同內容的產品頁。
- 若實際資料有現有結構不支援的欄位、字元（字型缺字會被拒絕），或文字太長而排不下（Layout Overflow，不截斷），屆時再另行評估必要的程式修改。

### BASE_URL

- 目前 Demo 預設：`http://localhost:8001`；QR URL 範例：`http://localhost:8001/FIA01/9875513-04158`。
- 既有的調整方式：
  1. **Label Generator 畫面的 BASE_URL 欄位：** 每次預覽、下載、列印、批量請求都使用這個欄位的值。
  2. **環境變數 `FIA01_LABELGEN_BASE_URL`：** 決定這個欄位的預設值，在 Server 啟動時讀取。

  PowerShell 範例，只對這個視窗有效，不是永久設定：

  ```powershell
  $env:FIA01_LABELGEN_BASE_URL = "https://labels.example.com/fia01"
  .venv\Scripts\python.exe -m labelgen.web
  ```

  未設定或空白時，預設值是 `http://localhost:8001`。
- 優先順序：畫面欄位的值 ＞ `FIA01_LABELGEN_BASE_URL`（作為欄位的預設值）＞ `http://localhost:8001`。
  - `FIA01_BASE_URL` 只用於 `tools/gen_qr.py` 的 CLI，不影響 Label Generator。
- C5 已驗證：
  - 用上述兩種方式調整 BASE_URL 後，預覽、顯示網址、複製網址、下載標籤和 QR 解碼結果都一致改變。
  - 單筆和批量都適用。
  - 變更 BASE_URL 後，舊預覽失效；無效的 BASE_URL 會被拒絕。
  - 調整 BASE_URL **不需要修改 QR Generator 或 Renderer**。
- 限制與注意事項：
  - 上述結論只適用現有支援的 URL 格式：http／https、合法主機與 Port、最多 200 字元，不含帳密、Query、Fragment。
  - BASE_URL 可以包含路徑前綴，但這只是網址組成；**不等於**已支援正式的子路徑部署（V1／V2 Web App 的子路徑部署尚未實作）。
  - 已產生或已列印的 QR Code **不會**自動更新。正式 URL 決定後，必須重新產生對應的標籤。
  - URL 越長，QR 越密、module 越小：200 字元時 A 版型會被拒絕（QR_TOO_DENSE），C 版型會出現 module 警告。正式 URL 需要重新確認各版型和 DPI 是否適用。
  - 正式 Server 的連線、可用性和手機掃碼必須另外驗收。C5 的 QR 解碼和瀏覽器開啟網址**不等於**實體手機掃碼驗收。

### 正式標籤規格

- A／B／C 的尺寸、各版型的預設欄位、字級與 QR 參數，以及目前的產品資料，都是 **Demo 配置**，不代表正式量產規格已確認。
- 正式產品資訊、正式產品圖片與資源、正式 Server URL、正式標籤規格、正式部署與 LAN／WAN 環境，都待取得或待規劃，將另立階段處理。

## 執行測試

```powershell
.venv\Scripts\python.exe -m pytest v1/tests -q                            # V1：199 passed
.venv\Scripts\python.exe -m pytest v2/tests -q                            # V2：372 passed
.venv\Scripts\python.exe -m pytest labelgen/tests -q                      # Labelgen：904 passed
.venv\Scripts\python.exe -m pytest v1/tests v2/tests labelgen/tests -q    # V2-C Baseline：1475 passed
.venv\Scripts\python.exe -m pytest v3/tests -q                            # V3 Backend：201 passed
.venv\Scripts\python.exe -m pytest v3/web/tests -q                        # V3 Frontend（Python）：150 passed
.venv\Scripts\python.exe -m pytest -q                                     # Full Regression：1826 passed（V3-A 1676＋150）
.venv\Scripts\python.exe -m pip check
```

`pytest.ini` 的 testpaths 包含 `v1/tests v2/tests labelgen/tests v3/tests v3/web/tests`，所以不指定路徑的 `pytest -q`
是 Full Regression（1475＋201＋150＝1826）；V2-C Baseline 1475、V3-A 1676（`v1/tests v2/tests labelgen/tests v3/tests`）請以明確路徑執行。
V3 Frontend 的 JavaScript 測試（26 項）以 Node 內建測試執行，獨立統計，不計入 pytest。

Label Generator 的測試只使用預設路徑的字型（不讀取 `FIA01_LABELGEN_FONT`）；字型不存在時相關測試直接 FAIL，不會 SKIP。

目前基準（C4 Final Regression，reports/v2c/c4/）：

- V1 199、V2 372、Labelgen 904、Full 1475 PASS。
- 0 failed、0 skipped。
- 加上 `-W error::pytest.PytestUnraisableExceptionWarning` 也是 1475 passed。
- 唯一的 Warning 是既有的 StarletteDeprecationWarning（見 F-19）。

C5 是三系統整合驗收，沒有重新執行完整 Regression，因為程式和測試都沒有變更。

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

`vN/data/products.json`（或該版本環境變數指定的檔案）是 JSON 陣列，每筆資料的欄位如下。

V1 的規則如下表。V2 包含相同的必填欄位，另有 V2-B 擴充的選填欄位和 `is_mock_data`，見 `v2/docs/DATA_FORMAT.md`。

| 欄位 | 規則（V1） |
|---|---|
| `product_type`、`product_sn` | 必填，只能使用 `A-Z a-z 0-9 -`，長度 1–64；兩者組合為唯一查詢鍵 |
| `label_date` | 必填，字串格式 `yyyy-mm-dd`，必須是實際存在的日期，不含時間及時區 |
| `voltage` | 必填，**字串**，正數小數（`"3.6"`、`"3.60"`、`"48"`）；依原始字串顯示 |
| `voltage_unit` | 必填，只允許 `"V"` |
| `ul_status` | 必填，只允許 `"not_provided"` |
| `ul_number`、`ul_info` | 選填；`ul_status` 為 `not_provided` 時必須是 `null` |

資料檔在**每次請求**時重新讀取並驗證。任何問題都會讓整份資料失效（Fail-closed），包括：

- 未知欄位、同一物件內重複 Key、重複的 `(product_type, product_sn)`。
- 無效的日期／電壓／單位／UL 狀態、JSON 格式錯誤。

啟動時發現問題，Server 會拒絕啟動，並在 Console 顯示原因；
執行中發現問題，回應 503，直到資料修正為止（不需要重新啟動）。

Label Generator 用 V2 的相同規則讀取資料，任何一筆無效時不產生任何標籤。

## 驗收證據

| 位置 | 內容 |
|---|---|
| `reports/phase1c/`、`reports/phase1d/` | V1 驗收證據（原位保留，不搬移、不覆蓋） |
| `reports/v2/restructure/` | 目錄重構 R0～R3 驗收證據 |
| `reports/v2/ui/`、`reports/v2/data/` | V2-A（UI）與 V2-B（Mock Data）驗收證據 |
| `reports/v2c/` | V2-C 各階段驗收證據：c0、c1b、c1b_optimization、c1ac、c2、c2_runtime、c2_runtime_fix、c3a、c3b、c3c、c3_runtime、c3_runtime_fix、c4、c5、c6a，各有 SHA256SUMS.txt |
| `output/qr/`、`output/qr/phase1d/` | V1 的 localhost QR 和 LAN QR（原位保留） |
| `output/qr/v2/` | V2 的 QR 存放位置 |

`reports/phase1d/qr_sheet.html` 以相對路徑引用 `output/qr/phase1d/`，所以兩者都必須維持原位。

## 已知限制

### V1／V2

- 每次請求都會重新讀取 JSON 檔，只適用少量資料。
- 儲存 JSON 的瞬間如果剛好有請求讀取，可能會短暫回應 503。
- 只支援 HTTP；只供本機或區網展示，不可對 WAN 開放。
- 流水號形式的 S/N 可以被推測（見 DEFERRED F-16）。
- CSS 使用根路徑 `/static/...`，如果改為子路徑部署，需要調整。
- Starlette 的 TestClient 會顯示 `httpx` 棄用 Warning（StarletteDeprecationWarning，不影響測試結果，見 F-19）。
- 測試中的 SVG 驗證使用一個只支援 Segno SVG 輸出格式的專用解析器；
  SVG 在瀏覽器中的實際渲染另行人工驗證。
- V1／V2 產品頁沒有 favicon，瀏覽器會請求 `/favicon.ico` 並得到 404（既有行為，未修正）。
- `fia01.v2` 是 `fia01` 的子 Logger，V2 的 log 在 logging 階層中會往上傳遞到 `fia01`。
- `tools/gen_qr.py` 的測試會在 V1 和 V2 中各執行一次（這是預期中的重複）。
- V1 的實體手機及區網驗證尚未完成（Physical Device Verification：PENDING）；V2 尚未開始（NOT STARTED）。

### V2-C Label Generator（維持原判，不改判 PASS）

| 項目 | 狀態 |
|---|---|
| 實體印表機列印 | PENDING |
| 手機掃描實體標籤 | PENDING（電腦上的 QR 解碼和瀏覽器開啟網址不等於實體手機掃碼） |
| 真實 60 秒批量逾時 | NOT TESTED |
| 記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| Ctrl+P 實際按鍵 | 以等效方式驗證 |
| O2 中文詳細技術錯誤翻譯 | DEFERRED（錯誤 `details` 只有英文） |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION（Chrome PDF 檢視器量化；見 labelgen/docs/RENDERING.md） |
| 五份來源不明的 PDF（C3 Runtime Fix） | 不納入正式驗收 |
| 正式產品資訊及圖片 | 待取得 |
| 正式 Server URL | 待取得 |
| 正式標籤規格 | 待確認 |
| 正式部署、LAN／WAN 環境 | 待規劃 |

## DEFERRED 項目（不在 Demo 範圍）

F-01 Label Date 定義 · F-02 Voltage 定義 · F-03 S/N 規則 ·
F-04 FIA01 分類 · F-05 UL 資料 · F-06 適用法規 · F-07 正式網域 ·
F-08 Server 作業系統 · F-09 資料來源 · F-10 Database · F-11 MES · F-12 WAN／LAN ·
F-13 標籤尺寸 · F-14 QR Code 印製規格 · F-15 Logo／品牌規範 · F-16 公開資料範圍及安全性 ·
F-17 Atomic Write／資料版本管理 · F-18 其他 UL 狀態 ·
F-19 Starlette TestClient／httpx 棄用及未來套件相容性評估 ·
F-20 StaticFiles 路由轉址行為及 D-15 HTTP Response Status 驗證一致性
（V1 Demo 接受 `GET /static` 回 HTTP 307 轉址至 `/static/` 後回 HTTP 404 的既有行為）。

## V3 Backend API（V3-P2，開發中）

V3 是獨立的 `v3/` 套件，提供唯讀 JSON API，作為後續 V3 CSR 驗證頁的資料來源。
V1、V2、Label Generator 都沒有修改。

- Endpoint：`GET /api/v1/labels/{ProductType}/{ProductSN}`、`GET /api/v1/health`（只表示服務存活）。
- 公開 26 個白名單欄位（不含 `ul_number`、`ul_info`），回應格式 `{ok, api_version: "v1", data}`；
  錯誤格式 `{ok: false, error: {code, message}}`。完整 Contract 見 `v3/docs/API.md`。
- 資料：沿用 V2 資料模型、讀取驗證程式和 `v2/data/products.json`（或 `FIA01_V2_DATA_FILE`），不複製資料。
- Port 8003，只綁定 127.0.0.1。啟動（專案根目錄，停止按 Ctrl+C）：
  `.venv\Scripts\python.exe -m uvicorn v3.app.main:app --host 127.0.0.1 --port 8003 --no-server-header`
  （`--no-server-header` 不送出 `server: uvicorn` 標頭。）
- 尚未包含：CSR 前端、Nginx 分流、MES／Database、正式部署。

測試：

```powershell
.venv\Scripts\python.exe -m pytest v3/tests -q                            # V3 Backend：201 passed
.venv\Scripts\python.exe -m pytest v1/tests v2/tests labelgen/tests -q    # V2-C Baseline：1475 passed
.venv\Scripts\python.exe -m pytest -q                                     # Full Regression：1826 passed（V3-A 1676＋V3 Frontend 150）
```

`pytest.ini` 的 testpaths 已加入 `v3/tests`，所以不指定路徑的 `pytest -q` 會包含 V3 測試；
V2-C Baseline 1475 請以上面第二行的明確路徑執行。

### V3 CSR Frontend（V3-P4，開發中）

瀏覽器端產生的電子產品資訊頁：伺服器只回傳固定 HTML 外殼，瀏覽器以 Fetch API 呼叫 V3 API 取得 JSON 後呈現，
畫面沿用 V2（8 張卡片、EN／zh-TW、RWD）。說明見 `v3/docs/FRONTEND.md`。

- Frontend 整合入口 `v3.web.site:app`（API＋頁面＋靜態資源，同源）；純 Backend 入口 `v3.app.main:app` 不變。
- 啟動（專案根目錄，只綁定 127.0.0.1，停止按 Ctrl+C）：
  `.venv\Scripts\python.exe -m uvicorn v3.web.site:app --host 127.0.0.1 --port 8003 --no-server-header`
- 頁面：`http://127.0.0.1:8003/v3/{ProductType}/{ProductSN}`（例：`/v3/FIA01/9875513-04158?lang=zh-TW`）。
- 不使用前端框架、npm；Node.js 只用來執行 JavaScript 單元測試。

```powershell
.venv\Scripts\python.exe -m pytest v3/web/tests -q                                    # V3 Frontend（Python）
& "C:\Program Files\nodejs\node.exe" --test v3/web/jstests/core.test.cjs                  # V3 Frontend（JavaScript，獨立統計）
.venv\Scripts\python.exe -m pytest -q                                                 # Full：1826（1676＋V3 Frontend 150）
```
