# FIA01 V2-C Label Generator — A、C 版型設計（C1-AC）

> **Demo／僅為示範。** 尺寸、字級和欄位組合都是 Demo 暫定規格。所有標籤固定印有「DEMO — NOT FOR PRODUCTION」。

**驗收狀態（C6-A 更新）**

- C1-AC 及 A、C 人工畫面確認：ACCEPTED。
- C4 確認 A／C 的 96 個輸出檔和已驗收樣本逐 byte 一致。
- C5 在 Chrome／Edge 實際操作 A、C 的單筆與批量流程，QR 都指向對應的 V2 產品頁。
- 三種尺寸都是 **Demo 配置**，不代表正式標籤規格已確認。

A、C 版型只是新的版型參數（`labelgen/app/templates.py`），與 B 共用同一個 LabelLayout 引擎（縮字、換行、溢出判斷、版面自我檢查）、字型與缺字檢查、QR 規則和 PNG／SVG／PDF Renderer。B 版型（DESIGN.md 第 9 節）不變。

## 1. 三種版型

| 版型 | 尺寸 | QR 區 | 用途 | 預設欄位 |
|---|---|---|---|---|
| A | 60 × 40 mm | 24 × 24 mm | 小型產品：識別 + 基本規格 | Model、Voltage、Rated Capacity |
| B | 100 × 80 mm | 32 × 32 mm | 完整規格 | Model、Part Number、Voltage、Rated Capacity、Mass、Manufacturing Date、Label Date、Manufacturer、UL Information |
| C | 50 × 100 mm（直式） | 34 × 34 mm | 狹長產品 | Model、Part Number、Voltage、Rated Capacity、Mass、Manufacturing Date、Label Date |

預設欄位定義在 `fields.DEFAULT_FIELDS_BY_TEMPLATE`；`build_layout(fields=None)` 使用版型預設。所有 13 個可選欄位仍可自行選擇，放不下時 Layout Overflow（不截斷）。

## 2. A 版型（60 × 40 mm）座標

| 元素 | x | y | w | h | 字級（mm） |
|---|---|---|---|---|---|
| 安全區 | 2.0 | 2.0 | 56.0 | 36.0 | |
| ETICA | 2.5 | 2.3 | 18.0 | 4.2 | 3.2 Bold |
| 副標題（靠右） | 21.0 | 2.3 | 36.5 | 4.2 | 2.0 |
| 分隔線 | 2.5 | 6.8 | 55.0 | 0.2 | |
| QR 區 | 2.5 | 7.5 | 24.0 | 24.0 | |
| Product Type 標籤／值 | 28.0 | 7.5／10.1 | 29.5 | 2.6／4.0 | 2.0／3.0 Bold（最小 2.0） |
| Product S/N 標籤／值 | 28.0 | 14.1／16.7 | 29.5 | 2.6／3.4 | 2.0／2.6 Bold（最小 2.0） |
| 欄位區 R1（欄名 14.2 + 間距 0.6 + 值 14.7） | 28.0 | 20.3 | 29.5 | 11.9 | 2.2 → 2.0；欄名 2 行、值 3 行 |
| DEMO 帶 | 2.0 | 32.4 | 56.0 | 5.6 | 文字 2.6 Bold → 2.0 |

QR module（`http://localhost:8001`，37 modules）：203 DPI 5 px = 0.626 mm；300 DPI 7 px = 0.593 mm；600 DPI 15 px = 0.635 mm。像素：203／300／600 DPI = 480×320／709×472／1417×945。

## 3. C 版型（50 × 100 mm）座標

| 元素 | x | y | w | h | 字級（mm） |
|---|---|---|---|---|---|
| 安全區 | 2.0 | 2.0 | 46.0 | 96.0 | |
| ETICA | 3.0 | 2.5 | 19.0 | 5.0 | 3.6 Bold |
| 副標題（靠右） | 23.0 | 2.5 | 24.0 | 5.0 | 2.2（最小 2.0） |
| 分隔線 | 3.0 | 8.0 | 44.0 | 0.3 | |
| QR 區（置中） | 8.0 | 9.0 | 34.0 | 34.0 | |
| Product Type 標籤／值 | 3.0 | 43.6／46.5 | 44.0 | 2.9／6.0 | 2.2／4.6 Bold（最小 2.0） |
| Product S/N 標籤／值 | 3.0 | 52.5／55.4 | 44.0 | 2.9／4.5 | 2.2／3.4 Bold（最小 2.0） |
| 欄位區 R1（欄名 13.7 + 間距 0.6 + 值 30.7） | 2.5 | 60.4 | 45.0 | 30.6 | 2.6 → 2.0；欄名 2 行、值 4 行 |
| DEMO 帶 | 2.0 | 91.5 | 46.0 | 6.5 | 文字 3.0 Bold → 2.0 |

QR module：203 DPI 7 px = 0.876 mm；300 DPI 10 px = 0.847 mm；600 DPI 21 px = 0.889 mm。像素：400×799／591×1181／1181×2362。

## 4. 設計依據（實測）

- C 值欄 30.7 mm：04162 料號中無換行點的 `ABCDEFGHIJKLMNOPQRSTUV/` 在 2.0 mm Bold 需要 30.05 mm。
- C 欄名 13.7 mm：英文 `Manufacturing` 在 2.0 mm 需要 13.62 mm。
- C 值最多 4 行：04162 料號在 30.7 mm 欄寬需要 4 行。
- C 的 Product Type 起始字級 4.6 mm：04162 英文預設欄位在 2.0 mm 需要 30.6 mm 高的欄位區。
- A 欄名 14.2 mm：英文 `Rated Capacity` 在 2.0 mm 需要 14.08 mm（單行）。

## 5. 容量與拒絕

| 情況 | 結果 |
|---|---|
| 5 筆產品 × 中英 × 3 DPI，預設欄位、不顯示 N/A | A、C 全部可輸出 |
| 04162 顯示 N/A | A、C Layout Overflow |
| A：04162 Part Number | Layout Overflow（無換行點片段 30 mm > 值欄 14.7 mm） |
| A／C：13 個欄位全選 + N/A | Layout Overflow |
| A：200 字元 BASE_URL | 203／300／600 DPI 皆 QR_TOO_DENSE |
| C：200 字元 BASE_URL | 300／600 DPI 警告（0.423／0.466 mm）；203 DPI QR_TOO_DENSE |

## 6. 已知限制

- A 空間小：多數產品欄位字級 2.0～2.1 mm，英文 Model 會換行。
- C 欄位少時下半部留白較多；英文 Manufacturing Date、Rated Capacity 欄名為 2 行；DEMO 帶文字 2.0～2.1 mm。
- 驗收證據：reports/v2c/c1ac/（座標、樣本、比較圖、B 回歸）。
