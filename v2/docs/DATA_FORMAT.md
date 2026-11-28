# FIA01 V2 資料格式說明（V2-B Mock Data）

- 適用範圍：V2 Demo（`v2/data/products.json`，或環境變數 `FIA01_V2_DATA_FILE` 指定的檔案）
- V1 使用自己的資料檔與規則，不受本文件影響。
- 本文件的所有規則都是 **Demo 規則**，不是正式產品規格。資料檔中的內容都是 **Mock Data（虛構的測試資料）**。

## 1. 檔案結構

- UTF-8 編碼，可以有 BOM。頂層必須是 **JSON 陣列**，陣列中的每個物件是一筆產品。
- 每次查詢都會重新讀取並驗證**整個檔案**：
  - 只要有任何一筆資料無效，整個 V2 資料檔都會被拒絕。這時所有產品頁都回應 HTTP 503，不會顯示舊資料或部分資料。
  - 修正資料檔後，不需要重新啟動 Server 就會恢復正常。
- 啟動 Server 時如果資料檔無效，Server 會拒絕啟動。
- 不允許的情況：
  - 同一筆資料中出現重複的 JSON key
  - 重複的 `(product_type, product_sn)` 組合
  - 未定義的 key（例如拼錯的 `manufaturer`）
  - JSON 常數 `NaN`、`Infinity`
- 型別一律嚴格比對：
  - 數值要寫成字串，例如 `"2600"`，不能寫成 `2600`。
  - 布林值只接受 `true`／`false`。

## 2. Key 總覽（共 28 個）

| 分類 | 數量 | Key |
|---|---|---|
| 舊格式（V1 相容，**必填**） | 8 | `product_sn`、`product_type`、`label_date`、`voltage`、`voltage_unit`、`ul_status`、`ul_number`、`ul_info` |
| V2-B 資料（**選填**，可以省略或寫 `null`） | 19 | `model`、`part_number`、`label_version`、`last_updated`、`manufacturing_place`、`manufacturing_date`、`manufacturer`、`rated_capacity`、`rated_capacity_unit`、`mass`、`mass_unit`、`chemistry`、`other_certifications`、`safety_precautions`、`extinguishing_agent`、`hazardous_substances`、`disposal_recycling`、`collection_symbols`、`documents` |
| Mock 標記（選填） | 1 | `is_mock_data`（預設 `false`） |

只有 8 個舊格式 key 的資料仍然有效，新增的欄位在畫面上會顯示 N/A。

## 3. 欄位定義（畫面 8 張卡片、22 個欄位）

### 3.1 文字與數值欄位

| 畫面欄位 | JSON key | 型別 | 必填 | 規則 |
|---|---|---|---|---|
| Product Type | `product_type` | 字串 | 必填 | `A-Z a-z 0-9 -`，1～64 字 |
| Product S/N | `product_sn` | 字串 | 必填 | 同上 |
| Model | `model` | 字串或 null | 選填 | 1～64 字 |
| Part Number | `part_number` | 字串或 null | 選填 | `A-Z a-z 0-9 . _ / -`，1～64 字 |
| Label Date | `label_date` | 字串 | 必填 | `yyyy-mm-dd`，必須是有效日期 |
| Label Version | `label_version` | 字串或 null | 選填 | 1～16 字；`"0"` 是有效值，畫面顯示 `0`，不顯示 N/A |
| Last Updated | `last_updated` | 字串或 null | 選填 | `yyyy-mm-ddTHH:MM:SS±HH:MM`，**必須帶 UTC 時差**（不接受 `Z` 或不帶時區的時間）。畫面顯示原時差，例如 `2026-11-30 10:00 (UTC+08:00)`，不做時區換算 |
| Manufacturing Place | `manufacturing_place` | 字串或 null | 選填 | 1～100 字 |
| Manufacturing Date | `manufacturing_date` | 字串或 null | 選填 | `yyyy-mm-dd`，必須是有效日期。目前**不檢查**與 Label Date 的先後順序 |
| Manufacturer | `manufacturer` | 字串或 null | 選填 | 1～200 字 |
| Voltage | `voltage` + `voltage_unit` | 字串 + `"V"` | 必填 | 正的十進位數字字串（大於 0），保留原始精度（`"3.60"` 顯示 `3.60 V`） |
| Rated Capacity | `rated_capacity` + `rated_capacity_unit` | 字串或 null + `"mAh"`／`"Ah"`／null | 選填 | 數值規則同 Voltage；**數值和單位必須同時提供，或同時為 null** |
| Mass | `mass` + `mass_unit` | 字串或 null + `"g"`／`"kg"`／null | 選填 | 同上 |
| Chemistry | `chemistry` | 字串或 null | 選填 | 1～64 字 |
| UL Information | `ul_status`／`ul_number`／`ul_info` | 舊格式 | 必填 | `ul_status` 只能是 `"not_provided"`，`ul_number` 和 `ul_info` 必須是 null。畫面**一律顯示 N/A** |
| Extinguishing Agent | `extinguishing_agent` | 字串或 null | 選填 | 1～100 字 |
| Disposal & Recycling | `disposal_recycling` | 字串或 null | 選填 | 1～500 字；**唯一允許換行（`\n`）的欄位** |

### 3.2 清單欄位

| 畫面欄位 | JSON key | 型別 | 必填 | 規則 |
|---|---|---|---|---|
| Other Certifications | `other_certifications` | 字串陣列或 null | 選填 | 最多 10 項，每項 1～120 字 |
| Safety Precautions | `safety_precautions` | 字串陣列或 null | 選填 | 最多 10 項，每項 1～200 字 |
| Hazardous Substances | `hazardous_substances` | 字串陣列或 null | 選填 | 最多 20 項，每項 1～64 字 |
| Collection Symbols | `collection_symbols` | 字串陣列或 null | 選填 | 最多 10 項，每項 1～64 字；只填文字代碼，不放圖片 |
| Documents | `documents` | 字串陣列或 null | 選填 | 最多 10 項，每項 1～120 字；只填**文件標題**，不可以包含網址或檔名（`://`、`http:`、`www.`、`.pdf` 等），畫面不會產生連結 |

清單共通規則：

- 每一項都必須是字串，不能是數字、布林值或巢狀陣列。
- 同一個清單中不可以有重複的項目。
- 允許空陣列 `[]`。

### 3.3 Mock 標記

| JSON key | 型別 | 說明 |
|---|---|---|
| `is_mock_data` | `true`／`false`，可以省略 | 設為 `true` 時，V2 Demo 黃色橫幅會多出第二行 Mock 提示：英文「Mock Data — For demonstration purposes only.」，繁體中文「模擬資料 — 僅供功能展示使用。」。設為 `false` 或省略時不顯示這一行，橫幅只有一行。**所有 V2 頁面都固定會顯示「V2 Demo」提示**，不論這個值是什麼，或是否有提供 |

## 4. 共通文字規則

- **不接受空白字串。** 沒有資料時請寫 `null` 或省略該 key，不要寫 `""`。
- 不可以有控制字元。除了 `disposal_recycling` 之外，也不可以換行。
- 字數上限以字元數計算，中文一個字算 1 字。
- 畫面上所有的值都會經過 HTML escape，資料中的 `<script>` 只會顯示為純文字。

## 5. 畫面顯示規則

| JSON 值 | 畫面顯示 | 意義（Demo 階段） |
|---|---|---|
| 省略或 `null` | **N/A** | 未提供、未確認 |
| `[]`（空陣列） | **NONE** | 這筆 Mock 資料列出的項目為空。**不代表**已確認真實產品沒有這類項目（例如有害物質或認證） |
| 有值 | 顯示原值 | 數值加單位顯示為 `值 單位`；清單逐項顯示為純文字 |
| `"0"` | `0` | 有效的零值，不會被當成 N/A |

## 6. Mock Data 內容規範

- 所有新增的文字值都必須清楚標示為虛構資料，也就是含有 `Demo`、`Mock`、`MOCK`、`示範` 或 `模擬` 字樣。
- **禁止**使用以下內容：
  - 真實的認證編號、標準編號、法規標誌
  - 真實的安全操作指引或廢棄回收指引
  - 真實的公司名稱或地址
  - 真實的化學系統名稱
- UL 一律為 `not_provided`。

## 7. 目前的 5 筆 Mock 情境

| S/N | 情境 |
|---|---|
| 9875513-04158 | 大多數欄位有假資料（20 個欄位有值，UL 和 Other Certifications 為 N/A） |
| 9875513-04159 | 只有部分欄位有資料（其餘 key 省略） |
| 9875513-04160 | 原始舊格式（只有 8 個 key，內容與 V1 完全相同） |
| 9875513-04161 | 明確寫出 `null`、空清單（顯示 NONE），以及有效零值 `label_version: "0"` |
| 9875513-04162 | 長文字（含換行）、中英文混合、長料號 |

產品類別、序號、標籤日期、電壓和 UL 欄位都和 V1 相同，所以 QR Code 產生的 URL 也不變（`/<product_type>/<product_sn>`）。

## 8. 範例

```json
{
    "product_sn": "9875513-04158",
    "product_type": "FIA01",
    "label_date": "2026-11-30",
    "voltage": "3.6",
    "voltage_unit": "V",
    "ul_status": "not_provided",
    "ul_number": null,
    "ul_info": null,
    "is_mock_data": true,
    "model": "MOCK-MODEL-A1",
    "rated_capacity": "2600",
    "rated_capacity_unit": "mAh",
    "hazardous_substances": [],
    "documents": ["Demo document title A (Mock, no file)"]
}
```

## 9. 常見錯誤

| 錯誤寫法 | 原因 |
|---|---|
| `"rated_capacity": "2600"`，但沒有單位 | 數值和單位必須成對 |
| `"mass": 45.5` | 數值必須寫成字串 `"45.5"` |
| `"model": ""` | 不接受空白字串，請改成 `null` |
| `"last_updated": "2026-11-30T10:00:00"` | 缺少 UTC 時差 |
| `"documents": ["manual.pdf"]` | 只能填文件標題，不可以是檔名或網址 |
| `"manufaturer": "..."` | 未定義的 key（拼字錯誤），整個檔案會被拒絕 |

資料檔被拒絕時，頁面只會顯示「Label data temporarily unavailable」（503），詳細的錯誤原因只會出現在 Server 主控台。
