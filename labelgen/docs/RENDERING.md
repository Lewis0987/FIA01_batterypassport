# FIA01 V2-C Label Generator — 輸出規格（C1-B，B 版型；A／C 版型共用同一套 Renderer）

> **Demo／僅為示範。** 所有輸出都印有「DEMO — NOT FOR PRODUCTION」，Demo 標籤嚴禁貼在正式產品上。
> 尺寸、字級和 QR 參數都是 Demo 暫定規格。

**驗收狀態（C6-A 更新）**

- C1-B（B 版型）、PDF 最佳化、C1-AC（A 60 × 40、C 50 × 100）：ACCEPTED。
- A／C 版型使用同一套 PNG／SVG／PDF Renderer 和相同規則，只有尺寸與座標不同（見 TEMPLATES_AC.md）。
- C4 確認以下輸出在同一環境、相同輸入下仍和已驗收樣本逐 byte 一致：B 版型 16 組、A／C 96 個檔案、C3-A 的批量 ZIP 與多頁 PDF。
- 本文件以 B 版型為例說明規格。實際瀏覽器渲染的驗收結果見第 7 節。

## 1. 原則

- 三種格式都只畫 C0 的 `LabelLayout`；Renderer 不讀產品資料、不重新排版、不換行、不縮字、不移動元素。
- 排版失敗（產品不存在、參數錯誤、缺字、QR 太密、Layout Overflow）時，在 Renderer 之前就報錯，沒有任何輸出（`render.render_label()`）。
- Renderer 只回傳 bytes，不寫檔。
- 使用的字型必須和產生 LabelLayout 的字型是同一個檔案（SHA256 相同），否則 `RenderError`。

### 換行結果的使用條件（例：04162 Part Number 三行）

- 換行、每行文字、字級、基線都由 C0 決定並記錄在 LabelLayout；三種 Renderer 都逐行照畫（測試確認 SVG 中 04162 Part Number 依序是 `MOCK-PN-0162.`／`ABCDEFGHIJKLMNOPQRSTUV/REV-`／`0001-LONG-PART-NUMBER`）。
- 04162 在預設欄位、B 版型下的結果：可選欄位字級 2.1 mm，Part Number 位於 R1（值欄寬 39 mm）共 3 行，Model 2 行。
- 條件：同一份資料（data_sha256）、同一字型檔（font_sha256）、同一版型、同一欄位選擇與語言。任何一項改變都會重新排版，行數可能不同；不會因為輸出格式或 DPI 而改變（測試確認 203／300／600 DPI 文字座標相同）。

## 2. 共用點陣（PNG 與 PDF）

| 項目 | 規格 |
|---|---|
| 像素尺寸 | `round(mm / 25.4 × DPI)`（四捨五入）：203 DPI 799×639、300 DPI 1181×945、600 DPI 2362×1890 |
| 色彩 | 8-bit 灰階（0 黑、255 白） |
| 矩形 | 邊界各自換算成 px，至少 1 px |
| QR | C0 矩陣（含 Quiet Zone 4 modules）以整數倍最近鄰複製放大，貼在 (x_px, y_px)；只有 0 和 255 兩種值；無插值、無非整數縮放 |
| 文字 | 同一字型檔、同一實例（Regular／Bold），字級 = size_mm / 25.4 × DPI px，以基線定位 |
| 字元位置 | 每個字元畫在 `x + C0 量測的前綴寬度` 的位置，整行寬度與 LabelLayout 相同 |
| 自我檢查 | 每行文字的實際像素墨跡框必須在元素框內（容許 1 px 取整），否則 `RenderError`，不輸出 |

逐字定位的原因：Pillow BASIC 引擎在輸出字級下會把每個字的前進寬度取整數 px，整行一次畫出時，寬度會和 C0 量測差幾個 px（實測英文副標題在 300 DPI 超出框 1.7 px，被自我檢查擋下）。逐字定位不改變換行、字級或基線，只讓字元位置和 C0 一致。

## 3. PNG

- 8-bit 灰階 PNG，無損。
- DPI 存在 pHYs（單位是 px/m 整數）：300 DPI 寫成 11811 px/m，讀回約 299.9994 DPI；像素數是精確的。
- 同一個 LabelLayout 輸出的 PNG bytes 每次相同。

## 4. PDF（點陣 PDF，FlateDecode 無損壓縮）

自 C1-B PDF 最佳化起，PDF 由 `render_pdf.py` 以標準函式庫 zlib 直接寫出（不使用 Pillow 的 PDF writer，不新增套件）。

| 項目 | 規格 |
|---|---|
| 頁數 | 1 |
| MediaBox | `[0 0 width_px×72/DPI height_px×72/DPI]` pt，即點陣本身大小，無邊距；數值寫法與先前 Pillow 輸出相同（`str(float)`），值完全一致 |
| 內容 | `q W 0 0 H 0 0 cm /image Do Q`（6 位小數，與先前相同）：圖片剛好填滿整頁，無位移、無額外縮放 |
| 圖片 | 與 PNG 相同的 8-bit 灰階點陣：`/ColorSpace /DeviceGray`、`/BitsPerComponent 8`、由上到下逐列 |
| 壓縮 | `/FlateDecode`（zlib level 9，無 predictor、無 DecodeParms），**無損**：解壓縮後與點陣 bytes 完全相同 |
| 結構 | `%PDF-1.4` + 二進位註解行；物件 1～5（Catalog、Pages、Page、內容串流、圖片）；傳統 xref 表（精確 byte offset）、trailer（/Size 6、/Root）、startxref、`%%EOF`；每個串流的 `/Length` 精確 |
| 中繼資料 | 不寫 `/Info`（無產生時間），同一個 LabelLayout 每次產生的 PDF bytes 相同 |
| 不含 | JavaScript、OpenAction、Annots、URI、嵌入檔案、表單 |

最佳化前（C1-B 初版）的 PDF 是 Pillow 寫出的 `/Indexed /DeviceRGB` 恆等灰階調色盤 + `/ASCIIHexDecode`（無損但未壓縮）；兩者的 MediaBox、內容串流和解碼後的像素完全相同（測試確認）。

**多頁 PDF（C3-A，批量用）：**

- `render_pdf.build_pdf_pages()` 用相同的頁面規格寫出多頁 PDF。
- 每個產品一頁，依產品清單順序；每頁的 MediaBox、內容串流和 FlateDecode 灰階圖片都和單張 PDF 相同。
- 物件編號、ZIP 打包和頁數上限見 BATCH.md。

### 尺寸誤差（像素取整造成）

| DPI | 像素 | 頁面（mm） | 與 100 × 80 mm 的差 |
|---|---|---|---|
| 203 | 799 × 639 | 99.9734 × 79.9537 | −0.027 × −0.046 |
| 300 | 1181 × 945 | 99.9913 × 80.0100 | −0.009 × +0.010 |
| 600 | 2362 × 1890 | 99.9913 × 80.0100 | −0.009 × +0.010 |

誤差小於半個像素（203 DPI ≤ 0.063 mm）。選擇讓頁面等於點陣，而不是把點陣以非整數比例縮放到剛好 100 × 80 mm，避免檢視器或印表機再取樣而讓 QR 模糊。

### 檔案大小

C1-B 樣本實測（reports/v2c/c1b_optimization/COMPARISON.tsv）：

| DPI | 最佳化前（ASCIIHex） | FlateDecode | 縮減 |
|---|---|---|---|
| 203（1 組） | 1,036,670 bytes | 20,005 bytes | 98.07% |
| 300（14 組平均） | 2,263,139 bytes | 27,596 bytes | 98.78% |
| 600（1 組） | 9,045,260 bytes | 80,057 bytes | 99.11% |

壓縮率依標籤內容而定，沒有設定固定目標值。曾比較加上 PNG Up predictor（Predictor 12），結果反而較大（04162：300 DPI 37,977 → 44,356 bytes），所以不使用 predictor。

## 5. SVG

| 項目 | 規格 |
|---|---|
| 根元素 | `width="100mm" height="80mm" viewBox="0 0 100 80"`（1 使用者單位 = 1 mm） |
| 元素 | 只有 `svg`、`rect`、`path`、`text` |
| QR | 一個 `<path>`：每一列深色 module 的水平區段，座標在 module 格線上（module = module_px × 25.4 / DPI mm，原點 = QR 符號左上），`shape-rendering="crispEdges"`；Quiet Zone 是白色背景 |
| 文字 | `<text>` 位置 = 筆位置 x 與基線 y；`font-size` 單位 mm；`font-weight` 400／700；`textLength` = C0 量測寬度，`lengthAdjust="spacingAndGlyphs"`；內容經 XML escaping |
| 字型 | `font-family="'Noto Sans TC', sans-serif"`，**不嵌入字型檔** |
| 安全 | 沒有 script、style、連結、外部資源、事件屬性、`foreignObject`、`image` |

### SVG 限制

- 文字字形依檢視端安裝的字型；沒有 Noto Sans TC 時會改用其他字型，字形不同（`textLength` 讓每行寬度維持不變）。
- PNG／PDF 為準。
- C1-B 只驗證 SVG 結構、文字內容與座標、QR 向量矩陣與 LabelLayout 一致；**實際瀏覽器渲染、字型一致性及渲染後 QR 解碼留待 C5**，尚未驗收。
- C6-A 註：上一點是 C1-B 當時的狀態。實際瀏覽器渲染已在 C2 Runtime 驗收（Chrome／Edge 渲染 SVG 與 PDF，QR 解碼 16／16 正確；見第 7 節）。

## 6. 驗證方式（C1-B）

| 格式 | 驗證 |
|---|---|
| PNG | 像素尺寸、DPI、QR 區像素與矩陣完全相同、只有黑白、Quiet Zone 全白、元素框外沒有墨跡、每個文字元素有墨跡、zxing-cpp 解碼完整標籤 = 產品 URL |
| PDF | 測試用的獨立 byte 檢查（header、xref 每個 offset、startxref、trailer、每個串流 `/Length`）；Pillow 內建 `PdfParser` 解析物件（頁數、MediaBox、內容串流、圖片字典）；以 zlib 解壓縮圖片，與 PNG 像素逐一相同；zxing-cpp 解碼 = 產品 URL；與最佳化前 Pillow 輸出的 MediaBox、內容串流、像素逐一比對 |
| SVG | ElementTree 解析、允許元素、禁止內容、文字與座標、由 path 重建 QR 矩陣 = LabelLayout 矩陣 |

- 環境中沒有 PDF 渲染工具（無 poppler、mupdf、pdfium、Ghostscript，也沒有相關 Python 套件）；PDF 驗證的是內嵌圖片本身，PDF 檢視器的實際顯示未測試（C5）。
- 沒有實體列印測試。
- C6-A 註：以上兩點是 C1-B 當時的狀態。PDF 檢視器的實際顯示已在 C2 Runtime 和 C3 Runtime 用 Chrome／Edge 驗收（見第 7 節）；實體列印仍然 **PENDING**。

## 7. 實際瀏覽器渲染驗收（C6-A 新增，依已驗收證據整理）

| 階段 | 內容 | 結果 | 證據 |
|---|---|---|---|
| C2 Runtime | Chrome／Edge 實際渲染下載的 SVG 與 PDF（16 份） | 尺寸 16／16、QR 解碼 16／16 正確。另有 7 份未達自訂像素門檻，疊圖確認只是 1～2 px 的反鋸齒邊緣差異（原判定保留） | reports/v2c/c2_runtime/render/ |
| C3 Runtime | Chrome／Edge PDF 檢視器渲染批量多頁 PDF 與列印 PDF | 250 列：244 OK、4 NG、2 INFO；QR 解碼與內容比對正確 | reports/v2c/c3_runtime/render/ |
| C3 Runtime Fix | 真實列印視窗「另存為 PDF」6 份 | 頁數、尺寸（±0.3 mm）、內嵌影像逐像素等於預覽 PNG、沒有頁首頁尾、QR 正確 | reports/v2c/c3_runtime_fix/dialog_save_check/ |
| C5 | 三系統整合：下載檔全部和核心 Renderer 逐 byte 相同、QR 解碼，並開啟對應的 V2 產品頁 | 全部 OK | reports/v2c/c5/integ_check_run2/ |

**四項 PDF 渲染 NG（MEASUREMENT LIMITATION，原始 NG 保留）**

- 內容：Chrome PDF 檢視器量測 A 版型 HTML 列印 PDF 的頁面尺寸，有 4 筆超過 ±0.3 mm 門檻。
- 原因：Chrome 檢視器把頁面尺寸無條件捨去到整數 CSS px（floor(mm × 96 / 25.4)），在 zoom 100 時，每邊的誤差範圍是 0～−0.265 mm。用已知尺寸的參考 PDF 驗證，模型和 22 筆量測的差距都在 0.001 mm 以內。
- 判定：屬於量測限制，不是產品問題。門檻沒有放寬，原始 NG、門檻和補充量測都保留在 reports/v2c/c3_runtime/ 與 reports/v2c/c3_runtime_fix/measure/。

**其他保留事項**

- 第 4 節的「尺寸誤差」是像素取整造成的，維持不變。
- 本節的瀏覽器渲染和 QR 解碼都在電腦上完成，**不等於**實體印表機列印或手機掃描實體標籤的驗收。這兩項仍然 PENDING。
