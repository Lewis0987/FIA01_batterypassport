# FIA01 V2-C C1-AC — A、C 版型開發報告

- 日期：2026-11-29
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、分支、refs、local config 不變）
- 範圍：A（60 × 40 mm）、C（50 × 100 mm）版型；必要的共用排版擴充；A／C 專項測試；離線輸出驗收
- 未執行：修改 V1、V2-B、產品 JSON、QR Generator、Renderer、PDF 壓縮、.gitattributes、Git config；安裝套件；Server、瀏覽器、印表機；任何 Git 寫入；C2～C6
- 人工畫面確認：A、C 版型 PENDING（使用者）

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| B 版型回歸 | 16/16 情境：LabelLayout repr、座標、換行、QR URL／版本／矩陣、PNG／SVG／PDF SHA256 完全相同 | b_regression/b_compare.txt |
| B 重產樣本 | 48/48 檔案與已驗收樣本逐 byte 相同（PNG／SVG 對 c1b，PDF 對 c1b_optimization） | b_regression/samples/B_SAMPLES_COMPARE.tsv |
| A／C 樣本 | 96 個檔案，96 OK／0 NG | samples/SAMPLES.tsv |
| 拒絕案例 | 27 OK／0 NG（9 種情況 × 3 格式，皆無輸出） | refusals.txt |
| labelgen | 541 passed = 399（ID 全部保留）+ A／C 新增 142；0 warning | regression/pytest_labelgen.* |
| V1／V2 | 199／372 passed，ID 與 refinement 基準相同 | regression/ |
| Full | 1112 passed = 970 + 142；0 failed／error／skipped；exit 0；Warning 類型不變 | regression/regression_summary.txt |
| pip check | No broken requirements found | regression/pip_check.raw.bin |
| 受保護檔案 | 2204 個不變 | state_compare.txt |
| 既有證據 | c0（24）、c1b（73）、c1b_optimization（52）與各自 SHA256SUMS 相符 | state_compare.txt |

## 2. 程式修改清單（changes.diff）

修改前的檔案保存為 `templates_before.py.bin`、`layout_before.py.bin`、`fields_before.py.bin`。

| 檔案 | 變更 | 對 B 的影響 |
|---|---|---|
| labelgen/app/templates.py | 新增 `TEMPLATE_A`、`TEMPLATE_C`；`TEMPLATES` 加入 A、C；新增 `get_template()`（未知版型 → InvalidRequestError）；docstring | `TEMPLATE_B` 定義未改 |
| labelgen/app/fields.py | 新增 `DEFAULT_FIELDS_A`、`DEFAULT_FIELDS_C`、`DEFAULT_FIELDS_BY_TEMPLATE`（B = 原 `DEFAULT_FIELDS` 同一物件） | 無 |
| labelgen/app/layout.py | `build_layout()` 的 `fields` 預設值由 `DEFAULT_FIELDS` 改為 `None`；`None` 時使用該版型的預設欄位 | B 的預設欄位仍是 `DEFAULT_FIELDS`，結果相同（測試與 16 組基準確認） |
| labelgen/tests/test_templates_ac.py | 新增 142 項 | — |

- 沒有修改排版演算法（縮字、換行、溢出判斷、驗證）、字型、文字位置計算、QR、三種 Renderer、PDF 壓縮。
- A、C 只是新的版型參數，共用同一個 LabelLayout 引擎與 Renderer，沒有另建 Renderer。

## 3. A 版型（60 × 40 mm）

| 元素 | x | y | w | h | 字級（mm） |
|---|---|---|---|---|---|
| 安全區 | 2.0 | 2.0 | 56.0 | 36.0 | |
| ETICA | 2.5 | 2.3 | 18.0 | 4.2 | 3.2 Bold |
| 副標題（靠右） | 21.0 | 2.3 | 36.5 | 4.2 | 2.0 |
| 分隔線 | 2.5 | 6.8 | 55.0 | 0.2 | |
| QR 區 | 2.5 | 7.5 | 24.0 | 24.0 | |
| Product Type 標籤／值 | 28.0 | 7.5／10.1 | 29.5 | 2.6／4.0 | 2.0／3.0 Bold（最小 2.0） |
| Product S/N 標籤／值 | 28.0 | 14.1／16.7 | 29.5 | 2.6／3.4 | 2.0／2.6 Bold（最小 2.0） |
| 欄位區 R1（欄名 14.2 + 0.6 + 值 14.7） | 28.0 | 20.3 | 29.5 | 11.9 | 2.2 → 2.0；值最多 3 行 |
| DEMO 帶 | 2.0 | 32.4 | 56.0 | 5.6 | 文字 2.6 Bold → 2.0 |

- 預設欄位：Model、Voltage、Rated Capacity（產品識別 + 基本規格）。
- QR module（`http://localhost:8001`，37 modules）：203 DPI 5 px = 0.626 mm；300 DPI 7 px = 0.593 mm；600 DPI 15 px = 0.635 mm。
- 實際字級（300 DPI 樣本）：欄位 2.0～2.2 mm；DEMO 帶 2.4（英文 Mock）～2.6 mm。

## 4. C 版型（50 × 100 mm，直式）

| 元素 | x | y | w | h | 字級（mm） |
|---|---|---|---|---|---|
| 安全區 | 2.0 | 2.0 | 46.0 | 96.0 | |
| ETICA | 3.0 | 2.5 | 19.0 | 5.0 | 3.6 Bold |
| 副標題（靠右） | 23.0 | 2.5 | 24.0 | 5.0 | 2.2（最小 2.0） |
| 分隔線 | 3.0 | 8.0 | 44.0 | 0.3 | |
| QR 區（置中） | 8.0 | 9.0 | 34.0 | 34.0 | |
| Product Type 標籤／值 | 3.0 | 43.6／46.5 | 44.0 | 2.9／6.0 | 2.2／4.6 Bold（最小 2.0） |
| Product S/N 標籤／值 | 3.0 | 52.5／55.4 | 44.0 | 2.9／4.5 | 2.2／3.4 Bold（最小 2.0） |
| 欄位區 R1（欄名 13.7 + 0.6 + 值 30.7） | 2.5 | 60.4 | 45.0 | 30.6 | 2.6 → 2.0；值最多 4 行 |
| DEMO 帶 | 2.0 | 91.5 | 46.0 | 6.5 | 文字 3.0 Bold → 2.0 |

- 預設欄位：Model、Part Number、Voltage、Rated Capacity、Mass、Manufacturing Date、Label Date。Manufacturer、UL 不在預設（窄欄放不下長製造商名稱；仍可選擇，放不下時 Layout Overflow）。
- QR module：203 DPI 7 px = 0.876 mm；300 DPI 10 px = 0.847 mm；600 DPI 21 px = 0.889 mm。
- 實際字級（300 DPI 樣本）：DEMO 帶 2.0～2.1 mm（版寬 46 mm，最小字級內）。

### 設計決策與實測依據

- 試算時（暫存區），C 版型原本的值欄寬放不下 04162 料號中無換行點的 `ABCDEFGHIJKLMNOPQRSTUV/`（2.0 mm Bold 需 30.05 mm），英文欄名 `Manufacturing` 需 13.62 mm。因此欄名 13.7 mm、值欄 30.7 mm。
- 04162 料號在 C 需要 4 行，所以 C 的值最多 4 行（B 仍為 3 行）。
- 04162 英文預設欄位在 2.0 mm 時需要 30.6 mm 高度；C 的 Product Type 起始字級由 5.0 調為 4.6 mm（仍是最大字），欄位區因此有 30.6 mm。
- 所有尺寸仍為 Demo 規格。

## 5. 版面容量與拒絕（refusals.txt，皆無輸出）

| 情況 | 結果 |
|---|---|
| 5 筆產品 × 中英 × 3 DPI，預設欄位（不顯示 N/A） | A、C 全部可輸出 |
| 04162 × 中英 × 顯示 N/A | A、C 皆 Layout Overflow（長型號／料號加上 N/A 列放不下） |
| A：04162 Part Number | Layout Overflow（無換行點片段 30 mm > 值欄 14.7 mm） |
| A／C：13 個欄位全選 + N/A | Layout Overflow |
| A：200 字元 BASE_URL（QR v11，69 modules） | 203／300／600 DPI 皆 QR_TOO_DENSE（0.25～0.34 mm） |
| C：200 字元 BASE_URL | 300／600 DPI 可輸出但警告（0.423／0.466 mm）；203 DPI QR_TOO_DENSE（0.375 mm） |

## 6. A／C 輸出驗證

- 每個組合（2 版型 × 5 產品 × 中英 × 3 DPI × N/A 顯示／隱藏 = 120 組，其中 12 組依設計拒絕）：
  - 版面：安全區內、元素不重疊、文字墨跡在框內、字級 ≥ 2.0 mm、Type／S/N 完整、DEMO 帶與 Mock 提示正確。
  - PNG：尺寸、DPI、QR 像素與矩陣相同、只有黑白、Quiet Zone 全白、框外無墨跡、zxing 解碼 = URL。
  - PDF：結構檢查、FlateDecode／DeviceGray／8 bit、MediaBox、解壓縮影像 = PNG 像素。
  - SVG：根尺寸與 viewBox（60mm × 40mm／50mm × 100mm）、允許元素、QR path 矩陣 = 版面矩陣、文字行與版面相同。
- 頁面像素：A 203／300／600 DPI = 480×320／709×472／1417×945；C = 400×799／591×1181／1181×2362。

## 7. 樣本與比較圖

- A／C 樣本：`samples/`（96 個檔案 + SAMPLES.tsv）。檔名 `{A|C}_FIA01_{S/N}_{en|zh-TW}_{DPI}dpi[_情境].{png|svg|pdf}`。
  - 每個版型：5 筆產品 × 中英（300 DPI）、04161 NONE／N/A／0（中英）、04160 顯示 N/A（中英）、04158 en 203／600 DPI。
- 三版型比較圖：`comparison/ABC_FIA01_{S/N}_{語言}_300dpi.png`（04158 en、04158 zh-TW、04162 zh-TW、04160 en），三個標籤以相同比例並排（300 DPI 實際像素）。
- A／C 座標：`layout_AC_coordinates.txt`（5 筆 × 中英，300 DPI）。
- B 重產樣本：`b_regression/samples/`（48 個檔案，與已驗收樣本逐 byte 相同）。

## 8. 已知限制

- A 版型空間小：多數產品的欄位字級縮到 2.0～2.1 mm；英文 Model 會換行（例：`MOCK-MODEL-`／`A1`）。
- C 版型在欄位少（04160、04161）時下半部留白較多；英文 Manufacturing Date、Rated Capacity 欄名換成 2 行。
- 長文字產品（04162）在 A、C 顯示 N/A 時會被拒絕；A 無法放 04162 料號。這是設計上的正確拒絕，不是錯誤。
- SVG 瀏覽器渲染、PDF 檢視器顯示、實體列印、手機掃描：NOT TESTED（C5 或之後）。
- 設計文件放在本證據資料夾；labelgen/docs 未修改（本次授權未包含文件修改）。

## 9. 開發過程紀錄

- A、C 座標經三次試算（暫存區腳本，未保存為證據）：
  1. 初稿：大部分英文組合與 04162 溢出。
  2. 加大欄位區、縮小列距、C 預設不含 Manufacturer：英文 `Manufacturing` 欄名與 04162 料號仍放不下。
  3. 依實測寬度調整欄寬與 C 值行數，並找出 0.6 mm 的高度差。
- 第一次建立樣本工具時，shell 的 heredoc 解析失敗（bash 語法錯誤），沒有執行任何程式；改用檔案寫入工具建立後執行。
- 修改程式前先以已驗收的程式碼記錄 B 的 16 組基準（b_baseline_before.json），並確認它與已驗收樣本 SHA256 相同；修改後重新記錄（b_baseline_after.json）比對。
