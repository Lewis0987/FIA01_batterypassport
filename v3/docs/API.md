# FIA01 V3 API Contract（v1）

V3-P2 Backend。唯讀 JSON API，提供 V3 CSR 驗證頁使用。資料來源與 V2 相同（V2 資料模型、V2 讀取驗證程式、
`v2/data/products.json` 或 `FIA01_V2_DATA_FILE`），不複製資料、不快取、不連接 MES／Database。

- Port：8003，只綁定 127.0.0.1（V3-P3 已以實際 HTTP 驗證）。
- 啟動指令（專案根目錄）：`.venv\Scripts\python.exe -m uvicorn v3.app.main:app --host 127.0.0.1 --port 8003 --no-server-header`
  - `--no-server-header`：不送出 Uvicorn 預設的 `server: uvicorn` 標頭。
  - 停止：在啟動的視窗按 Ctrl+C。
- 不開放 `/docs`、`/redoc`、`/openapi.json`。
- 同源使用，不送 CORS 標頭。CORS、noindex、no-referrer 都**不是**存取控制。

## Endpoint

只支援 `GET`。其他 Method（含 `HEAD`、`OPTIONS`）回 405，並帶 `Allow: GET`。
URL 結尾多一個 `/` 回 404，不轉址（不回 307）。Query String 一律忽略。

### `GET /api/v1/labels/{ProductType}/{ProductSN}`

- 識別碼規則與 V2 相同：`A-Z a-z 0-9 -`，長度 1–64，大小寫需完全相符。
- 不符合規則時直接回 404 `PRODUCT_NOT_FOUND`，不讀取資料。
- 每次請求重新讀取並驗證整份資料（Fail-closed）；資料無效回 503，修正後下一次請求自動恢復。

成功（200）：

```json
{
  "ok": true,
  "api_version": "v1",
  "data": {
    "product_type": "FIA01",
    "product_sn": "9875513-04158",
    "label_date": "2026-11-30",
    "voltage": "3.6",
    "voltage_unit": "V",
    "ul_status": "not_provided",
    "model": "...",
    "...": "（共 26 個欄位，見下表）",
    "is_mock_data": true
  }
}
```

### `GET /api/v1/health`

只表示服務存活，不讀取產品資料，不含版本細節、路徑、環境設定或產品資訊。
資料失效期間仍回 200；資料是否可用由 labels API 的 503 表示。

```json
{"ok": true, "api_version": "v1", "status": "alive"}
```

## 公開欄位白名單（26）

欄位集合與型別固定；**欄位排列順序不屬於 Contract**，前端不得依賴順序。

| 欄位 | JSON 型別 | null |
|---|---|---|
| product_type | string | 否 |
| product_sn | string | 否 |
| label_date | string `YYYY-MM-DD` | 否 |
| voltage | string（原始小數字串） | 否 |
| voltage_unit | string（`V`） | 否 |
| ul_status | string（`not_provided`） | 否 |
| model | string | 是 |
| part_number | string | 是 |
| label_version | string | 是 |
| last_updated | string `YYYY-MM-DDTHH:MM:SS±HH:MM` | 是 |
| manufacturing_place | string | 是 |
| manufacturing_date | string `YYYY-MM-DD` | 是 |
| manufacturer | string | 是 |
| rated_capacity | string（原始小數字串） | 是 |
| rated_capacity_unit | string（`mAh`／`Ah`） | 是 |
| mass | string（原始小數字串） | 是 |
| mass_unit | string（`g`／`kg`） | 是 |
| chemistry | string | 是 |
| other_certifications | array of string | 是 |
| safety_precautions | array of string | 是 |
| extinguishing_agent | string | 是 |
| hazardous_substances | array of string | 是 |
| disposal_recycling | string（可含換行） | 是 |
| collection_symbols | array of string | 是 |
| documents | array of string | 是 |
| is_mock_data | boolean 或 null | 是 |

不公開：`ul_number`、`ul_info`（`ul_status` 為 `not_provided` 時必為 null；待正式 UL 規格另行核准）。

Response Schema 逐欄定義（`v3/app/schema.py`），不直接序列化 V2 模型或 products.json；
V2 模型日後新增欄位不會自動出現在 API。

## 資料語意

- `null`：未提供（前端顯示 N/A）。`[]`：沒有項目（前端顯示 NONE）。非 null 值原樣回傳，`"0"` 不會變成 null。
- 數值欄位維持原始字串與精度（`"3.60"` 仍是 `"3.60"`）。V2 規則要求數值大於 0，且數值與單位必須同時有值或同時為 null；V3 不放寬。
- 日期維持 `YYYY-MM-DD`。`last_updated` 為解析後的 ISO 8601 字串；V2 輸入規則不允許小數秒且必須帶時區，
  因此輸出與原始字串相同，唯一的正規化是時區 `-00:00` 寫成 `+00:00`（同一時區，時間不變）。
- `is_mock_data`：`true`／`false` 表示原始資料明確標示；`null` 表示原始資料沒有這個欄位。
  原始資料寫成 `null` 或非布林值時，依 V2 規則整份資料無效（503）。
  前端無論 `is_mock_data` 為何，都必須保留固定的 Demo 標示。
- N/A、NONE、單位組合、語系文字由前端處理；API 不提供 view 欄位。

## 錯誤

格式固定為 `{"ok": false, "error": {"code": "...", "message": "..."}}`。訊息為固定英文，不含例外內容、路徑或 Traceback；
前端依 `code` 顯示中英文。

| HTTP | code | message | 情境 |
|---|---|---|---|
| 404 | PRODUCT_NOT_FOUND | Product not found | 產品不存在，或識別碼不符合規則 |
| 404 | NOT_FOUND | Not found | API 路徑不存在（含結尾斜線、/docs 等） |
| 405 | METHOD_NOT_ALLOWED | Method not allowed | 非 GET（帶 `Allow: GET`；HEAD 無 Body） |
| 503 | DATA_UNAVAILABLE | Product data is temporarily unavailable | 資料無法讀取或驗證失敗 |
| 500 | INTERNAL_ERROR | Internal error | 非預期錯誤 |

## 回應標頭（成功及錯誤皆有）

| Header | 值 |
|---|---|
| Cache-Control | no-store |
| X-Content-Type-Options | nosniff |
| X-Robots-Tag | noindex, nofollow |
| Referrer-Policy | no-referrer |

不送任何 `Access-Control-*` 標頭。

## 啟動行為

| 情況 | 行為 |
|---|---|
| 啟動前資料無效 | 拒絕啟動（Console 記錄原因） |
| 啟動後資料失效 | labels 回 503；health 仍回 200 |
| 資料修復後 | 下一次 labels 請求自動恢復 |

## 測試

```powershell
.venv\Scripts\python.exe -m pytest v3/tests -q
```

測試只使用 TestClient 與暫存資料檔，不啟動 Server、不開啟 Port、不修改 `products.json`。
