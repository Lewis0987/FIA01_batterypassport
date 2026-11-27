# FIA01 電子產品標籤系統（Digital Product Label System）— V1 Demo（PoC）

> **V1 Demo／僅為示範資料。** 本專案不是正式系統。`data/products.json` 內所有產品資料
> 皆為 Mock Data，不代表任何實際產品。
> **Demo 產生的 QR Code 嚴禁印製於正式產品。**

流程：Product S/N → 產品網址 → QR Code（PNG／SVG）→ 手機掃描 → 網頁依
`(ProductType, ProductSN)` 查詢 JSON → 顯示電子產品標籤。

固定網址、動態資料：修改 JSON 後，同一張 QR Code 即會顯示更新後的內容；
不需要重新產生 QR Code，也不需要重新啟動 Server。

## 環境需求

- Windows，Python 3.14.7（使用既有安裝）
- 專案獨立虛擬環境 `.venv`（不使用全域套件，不使用 `--system-site-packages`）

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

## 執行測試

```powershell
.venv\Scripts\python.exe -m pytest -q
```

測試使用 FastAPI TestClient 及暫存資料檔，不會啟動 Server、不會開啟任何網路 Port，
也不會修改 `data/products.json`。

## 產生 QR Code

```powershell
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158
.venv\Scripts\python.exe tools\gen_qr.py --type FIA01 --sn 9875513-04158 --base-url http://192.168.x.x:8000
```

- BASE_URL 優先順序：`--base-url` ＞ 環境變數 `FIA01_BASE_URL` ＞ `http://localhost:8000`
- BASE_URL 可包含路徑前綴（例如 `https://pp.etica.tw/label`）。此功能僅負責組合網址，
  Web App 的子路徑部署**尚未**實作。
- BASE_URL 必須為 http／https，且具備合法主機名稱或 IP 及合法 Port；不可包含帳號密碼、
  Query String、Fragment、空白、控制字元或非 ASCII 字元。
- 輸出：`output/qr/{Type}_{SN}.png` 及 `.svg`（ECC M、Quiet Zone 4 modules、Scale 10）。
- QR Code Generator 為獨立模組：不讀取 `products.json`、不 import Web App、不需要 Server。
  可產生不存在 S/N 的 QR Code（用於 HTTP 404 測試）。

## 啟動 Web App（Phase 1C 起，需經授權）

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

開啟 `http://localhost:8000/FIA01/9875513-04158`（加上 `?lang=zh-TW` 顯示繁體中文）。

區網手機測試（Phase 1D）需要綁定區網位址，且可能觸發 Windows Firewall 提示，
須另外取得授權。

## 網址與回應

| 請求 | 回應 |
|---|---|
| 存在的 `/{ProductType}/{ProductSN}` | 200 電子標籤頁 |
| 不存在的 Type／S/N、組合不存在、非法字元、其他任何路徑 | 404 錯誤頁 |
| 執行中資料檔不存在或無效 | 503 錯誤頁（不使用舊資料） |
| 非預期錯誤 | 500 錯誤頁（不顯示內部細節） |

- 路徑大小寫敏感，不做自動轉址。
- `/docs`、`/redoc`、`/openapi.json` 已關閉；`data/` 不對外提供。
- 回應包含 `Cache-Control: no-store` 及 `X-Robots-Tag: noindex`，不發送 Cookie。
- 語言：`?lang=en`（預設）或 `?lang=zh-TW`；其他值一律使用英文。

## 資料檔

`data/products.json`（或環境變數 `FIA01_DATA_FILE` 指定的檔案）為 JSON 陣列，每筆資料欄位：

| 欄位 | 規則（V1 Demo） |
|---|---|
| `product_type`、`product_sn` | 必填，僅限 `A-Z a-z 0-9 -`，長度 1–64；兩者組合為唯一查詢鍵 |
| `label_date` | 必填，字串格式 `yyyy-mm-dd`，須為實際存在的日期，不含時間及時區 |
| `voltage` | 必填，**字串**，正數小數（`"3.6"`、`"3.60"`、`"48"`）；依原始字串顯示 |
| `voltage_unit` | 必填，僅允許 `"V"` |
| `ul_status` | 必填，僅允許 `"not_provided"` |
| `ul_number`、`ul_info` | 選填；`ul_status` 為 `not_provided` 時必須為 `null` |

資料檔在**每次請求**時重新讀取並驗證。任何問題都會使整份資料失效（Fail-closed）：
未知欄位、同一物件內重複 Key、重複的 `(product_type, product_sn)`、
無效的日期／電壓／單位／UL 狀態、JSON 格式錯誤。
啟動時發現問題，Server 會拒絕啟動並於 Console 顯示原因；
執行中發現問題，回應 503，直到資料修正為止（不需要重新啟動）。

## 專案結構

```
app/        main.py（路由、錯誤處理）· config.py · models.py · repository.py · i18n.py
            templates/ base.html label.html error.html · static/css/label.css
data/       products.json（Mock Data）
tools/      gen_qr.py（獨立 QR Code Generator）
tests/      conftest.py · test_data.py · test_routes.py · test_qr.py · svg_qr.py（測試專用 SVG 解析器）
output/qr/  產生的 QR Code 檔案（不納入版本管理）
```

## 已知限制（V1 Demo）

- 每次請求都會重新讀取 JSON 檔，僅適用少量資料。
- 儲存 JSON 的瞬間若剛好有請求讀取，可能短暫回應 503。
- 僅支援 HTTP；僅供本機／區網展示，不可對 WAN 開放。
- 流水號形式的 S/N 可被推測（見 DEFERRED F-16）。
- CSS 使用根路徑 `/static/...`，若改為子路徑部署需調整。
- Starlette 的 TestClient 會顯示 `httpx` 棄用 Warning（測試結果不受影響，見 F-19）。
- 測試中的 SVG 驗證使用僅支援 Segno SVG 輸出格式的專用解析器；
  SVG 的實際瀏覽器渲染另行人工驗證。

## DEFERRED 項目（不在 V1 Demo 範圍）

F-01 Label Date 定義 · F-02 Voltage 定義 · F-03 S/N 規則 ·
F-04 FIA01 分類 · F-05 UL 資料 · F-06 適用法規 · F-07 正式網域 ·
F-08 Server 作業系統 · F-09 資料來源 · F-10 Database · F-11 MES · F-12 WAN／LAN ·
F-13 標籤尺寸 · F-14 QR Code 印製規格 · F-15 Logo／品牌規範 · F-16 公開資料範圍及安全性 ·
F-17 Atomic Write／資料版本管理 · F-18 其他 UL 狀態 ·
F-19 Starlette TestClient／httpx 棄用及未來套件相容性評估 ·
F-20 StaticFiles 路由轉址行為及 D-15 HTTP Response Status 驗證一致性
（V1 Demo 接受 `GET /static` 回 HTTP 307 轉址至 `/static/` 後回 HTTP 404 的既有行為）。
