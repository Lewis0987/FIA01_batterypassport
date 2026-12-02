# FIA01 V2-C C1-B — B 版型實際輸出（PNG／SVG／PDF）報告

- 日期：2026-11-29
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、分支、refs、local config 不變）
- 範圍：.gitattributes 修正、B 版型 PNG／SVG／PDF Renderer、C1-B 測試、文件、離線樣本
- 未執行：A／C 版型、C2～C6、Web Server、瀏覽器、印表機、安裝套件、任何 Git 寫入、修改 C0 核心

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| labelgen | 375 passed = C0 177（ID 全部保留）+ C1-B 198；0 warning | regression/pytest_labelgen.* |
| V1 | 199 passed，ID 與 refinement 基準相同 | regression/pytest_v1.* |
| V2 | 372 passed，ID 與 refinement 基準相同 | regression/pytest_v2.* |
| Full | 946 passed = 748 + 198；0 failed／error／skipped；exit 0 | regression/pytest_all.* |
| Warning 類型 | 只有原本的 StarletteDeprecationWarning | regression_summary.txt |
| pip check | No broken requirements found | regression/pip_check.raw.bin |
| 樣本 | 48 個檔案（16 組 × 3 格式），48 OK／0 NG | samples/SAMPLES.tsv |
| .gitattributes | 只新增 3 條規則；所有檔案預計提交的 blob 不變 | gitattributes/attr_compare.txt |
| 受保護檔案 | 與 C0 結束時相比只有 .gitattributes 改變；products.json、gen_qr.py、output/ 不變 | state_compare.txt |
| C0 證據 | 24 個檔案與 reports/v2c/c0/SHA256SUMS.txt 相符 | state_compare.txt |

## 2. .gitattributes 修正

- 修改前：`a60cee7f…`，原檔保存為 `gitattributes/gitattributes_before.bin`。
- 修改後：`044e837c…`，在檔尾新增使用者指定的區塊（既有規則全部保留、順序不變）。
- 比對方式：修改前後對 2240 個檔案（追蹤＋未追蹤且未忽略）記錄 `git check-attr text eol`、`git hash-object --stdin-paths`（套用 filter，不寫入物件庫）、`--no-filters`、工作目錄 SHA256、HEAD blob。

| 檢查 | 結果 |
|---|---|
| 工作目錄 bytes | 只有 .gitattributes 改變 |
| 屬性改變的檔案 | 45 個，全部在 labelgen/**、reports/v2c/**、requirements*.txt |
| 預計提交的 blob | 除 .gitattributes 外全部不變 |
| 追蹤檔案 | 沒有任何檔案因新規則而和 HEAD 不同 |
| reports/v2c/** | 預計提交的 blob = 原始 bytes（-text） |
| labelgen/** | text=auto eol=lf；LF 檔案原樣提交 |

### requirements*.txt 的影響

| 檔案 | 工作目錄 | 屬性 | 預計提交 blob | HEAD |
|---|---|---|---|---|
| requirements.txt | LF | 未指定 → text eol=lf | 8dfa3e90（不變，含 C0 新增的 pillow） | d76d1c9d |
| requirements-dev.txt | LF | 未指定 → text eol=lf | f8773252（不變） | f8773252 |
| requirements-lock.txt | CRLF（28 行） | 未指定 → text eol=lf | 37c88fec（不變，LF） | 37c88fec |

- 提交內容不受影響。
- 之後 checkout／clone 時：三個檔案在工作目錄都會是 LF。requirements-lock.txt 在目前工作目錄的 CRLF 只存在本機（HEAD 本來就是 LF，屬已知的歷史換行差異），下次 Git 改寫它時會變成 LF。
- `requirements*.txt` 沒有斜線，會比對任何目錄下的同名檔案；目前 repo 中只有根目錄的這 3 個。

### 實際優先順序（check_attr_precedence.txt）

Git 對同一屬性採用最後一條符合的規則。新規則在檔尾，所以：

- `labelgen/x.png`、`labelgen/x.bin` 會是 `text=auto eol=lf`（覆蓋前面的 `*.png -text`、`*.bin -text`）。text=auto 對真正的二進位檔（含 NUL）不轉換，但若 labelgen/ 下放入「內容是文字、含 CRLF 的 .bin」，提交時會被轉成 LF。目前 labelgen/ 沒有 .png／.bin，所有樣本與原始輸出都在 reports/v2c/（-text）。建議後續維護（未修改）：在 labelgen 規則後加 `labelgen/**/*.bin -text !eol` 等，或把 labelgen 規則移到二進位規則之前。
- `reports/v2c/**`、`reports/v2/data/precommit/**` 等為 `-text`；`reports/v2/ui/**` 仍為 `text=auto eol=lf`；`v1/**`、`v2/**`、`tools/**` 不變；`.gitignore`、`reports/phase1c/**` 仍未指定（已知的後續維護事項）。

## 3. Renderer 設計

新增：`labelgen/app/render_common.py`、`render_png.py`、`render_svg.py`、`render_pdf.py`、`render.py`；測試 `labelgen/tests/test_render_b.py`、`output_check.py`（測試用解析工具）；文件 `labelgen/docs/RENDERING.md`。C0 的 13 個模組沒有修改。

- 三種格式都只畫 C0 LabelLayout，不讀產品資料、不換行、不縮字、不移動元素。
- `render_label()` 先建立 LabelLayout，排版失敗就報錯，不會進入 Renderer，沒有任何輸出。
- 字型檔 SHA256 必須和 LabelLayout 記錄的相同，否則拒絕。
- PNG／PDF 共用一個 8-bit 灰階點陣；SVG 為向量。

### 開發中發現並處理的問題（未修改 C0）

點陣 Renderer 的自我檢查（文字墨跡必須在元素框內）在第一次試跑時擋下 40 組輸出：英文副標題「Digital Product Label」（靠右對齊、貼近右邊界）超出框（300 DPI 1.7 px、600 DPI 3.6 px、203 DPI 4.9 px）。

- 原因：Pillow BASIC 引擎在輸出字級下會把每個字的前進寬度取整數 px，整行一次畫出時比 C0 在 1000 px/em 量測的寬度寬。
- 處理：每個字元畫在「C0 量測的前綴寬度」位置，整行寬度與 LabelLayout 一致；換行、字級、基線不變，不需要修改 C0。修正後 60 組全部通過。
- 這次試跑是在暫存區進行，輸出沒有保存為證據；正式證據為修正後的完整 Regression 與樣本。

## 4. 輸出規格

完整規格：`labelgen/docs/RENDERING.md`。

| 格式 | 規格 |
|---|---|
| PNG | 8-bit 灰階、無損；203／300／600 DPI = 799×639／1181×945／2362×1890 px；pHYs DPI（300 → 讀回 299.9994） |
| PDF | 1 頁；MediaBox = px × 72 / DPI pt（300 DPI：283.44 × 226.8 pt = 99.9913 × 80.0100 mm）；圖片填滿整頁、無位移；`/Indexed /DeviceRGB` 恆等灰階調色盤 + `/ASCIIHexDecode`（無損、未壓縮），不使用 JPEG |
| SVG | 100mm × 80mm、viewBox 0 0 100 80；QR 為單一向量 path；文字 `<text>` + textLength；只含 svg／rect／path／text；不嵌入字型 |

### PDF 尺寸誤差

| DPI | 頁面 mm | 誤差 mm |
|---|---|---|
| 203 | 99.9734 × 79.9537 | −0.027 × −0.046 |
| 300／600 | 99.9913 × 80.0100 | −0.009 × +0.010 |

誤差來自像素取整（小於半個像素）。頁面刻意等於點陣大小，避免非整數縮放造成 QR 再取樣。

### QR

| BASE_URL | QR | module（32 mm 區） | 結果 |
|---|---|---|---|
| http://localhost:8001（21 字元） | v3，37 modules | 203：6 px = 0.751 mm；300：10 px = 0.847 mm；600：20 px | 正常（Loopback 警告） |
| http://192.168.100.200:8001 | v4，41 | 300：9 px = 0.762 mm | 正常 |
| 54 字元網址 | v5，45 | 203：5 px = 0.626 mm；300：8 px = 0.677 mm | 正常 |
| 200 字元網址（上限） | v11，69 | 300／600：0.423 mm | 產生，警告 QR_MODULE_BELOW_RECOMMENDED |
| 200 字元網址 | v11，69 | 203：3 px = 0.375 mm | 拒絕（QR_TOO_DENSE），無輸出 |

## 5. 驗證方法與限制

- **PNG**：像素尺寸、DPI、QR 區像素與矩陣逐一相同、只有黑白兩值、Quiet Zone 全白、元素框外無墨跡、每個文字元素都有墨跡、zxing-cpp 解碼完整標籤 = 產品 URL、同一輸入 bytes 相同。
- **PDF**：環境盤點結果是沒有 PDF 渲染工具（沒有 poppler、mupdf、pdfium、Ghostscript、qpdf，也沒有 fitz、pypdf、pikepdf 等套件）。可用的是 Pillow 內建的 `PIL.PdfParser`（能解析 Pillow 寫出的結構）。
  - 驗證：頁數、MediaBox、內容串流、圖片字典、無 DCT／JPX；自行解碼 ASCIIHex 與調色盤，得到的圖片與 PNG 像素逐一相同；zxing-cpp 解碼該圖片 = 產品 URL。
  - **PDF 檢視器的實際顯示：NOT TESTED（C5）。**
- **SVG**：XML 解析、根尺寸與 viewBox、允許元素、禁止內容（script、href、image、style、@font-face、url(、foreignObject、事件屬性）、XML escaping、文字內容／座標／字級／粗細／textLength 與 LabelLayout 相同、由 path 重建的 QR 矩陣與 LabelLayout 矩陣相同。
  - **瀏覽器渲染、字型一致性及渲染後 QR 解碼：NOT TESTED（C5）**；矩陣比對不代表實際畫面驗收。
- **實體列印與手機掃描：NOT TESTED。**

## 6. 測試矩陣（test_render_b.py，198 項）

| 測試 | 組合 |
|---|---|
| PNG／PDF／SVG 各 60 組 | 5 筆產品 × en、zh-TW × 203／300／600 DPI × N/A 顯示／隱藏 |
| BASE_URL | LAN、54 字元、200 字元 × 300／600 DPI（三種格式）；203 DPI 下 LAN、54 字元正常，200 字元拒絕 |
| 內容 | 04160 舊格式（無 Mock）、04161 NONE／N/A／0、04162 長文字（Part Number 三行不被 Renderer 改變） |
| 拒絕時無輸出 | Layout Overflow、產品不存在、缺字 × 三種格式 |
| 其他 | XML escaping、未知格式、字型檔不同、墨跡超框自我檢查、頁面與像素尺寸、不寫入（v1、v2、tools、output、reports、labelgen 前後 SHA256 相同） |

## 7. 樣本（reports/v2c/c1b/samples/）

主要驗收樣本為 300 DPI；每組有 .png、.svg、.pdf 三個檔案：

| 組 | 檔名（不含副檔名） |
|---|---|
| 04158 完整 Mock Data | B_FIA01_9875513-04158_en_300dpi、B_FIA01_9875513-04158_zh-TW_300dpi |
| 04159 | B_FIA01_9875513-04159_en_300dpi、…_zh-TW_300dpi |
| 04160 舊格式 | B_FIA01_9875513-04160_en_300dpi、…_zh-TW_300dpi |
| 04160 顯示 N/A | B_FIA01_9875513-04160_en_300dpi_show-na、…_zh-TW_300dpi_show-na |
| 04161 預設欄位 | B_FIA01_9875513-04161_en_300dpi、…_zh-TW_300dpi |
| 04161 NONE／N/A／0 | B_FIA01_9875513-04161_en_300dpi_none-na-zero、…_zh-TW_300dpi_none-na-zero |
| 04162 長文字 | B_FIA01_9875513-04162_en_300dpi、…_zh-TW_300dpi |
| 04158 DPI 比較 | B_FIA01_9875513-04158_en_203dpi、B_FIA01_9875513-04158_en_600dpi |

- 檔案以 `xb` 模式寫入，不會覆蓋任何既有檔案。
- 每個檔案的大小、SHA256、QR URL、檢查結果、欄位、警告：`samples/SAMPLES.tsv`。
- 樣本總大小約 41 MB，其中 PDF 佔大部分（ASCIIHex：300 DPI 約 2.2 MB、600 DPI 約 9.0 MB）。

## 8. 待決事項與限制

1. **PDF 檔案大小**：ASCIIHex 無損但體積大。可選（皆不需新增套件，需另行決定）：1-bit + CCITT G4（無損，但文字無灰階抗鋸齒），或以 zlib 自寫 FlateDecode 影像（無損，需要自寫最小 PDF 結構）。是否要把 41 MB 樣本全部提交進 Git，也請決定。
2. **.gitattributes 優先順序**：labelgen 規則覆蓋 `*.png`、`*.bin` 的 -text（見第 2 節）。
3. **SVG 字型相依**：未嵌入字型，檢視端沒有 Noto Sans TC 時字形不同；PNG／PDF 為準。
4. **NOT TESTED**：PDF 檢視器顯示、SVG 瀏覽器渲染與解碼、實體列印、手機掃描（C5 或之後）。
5. **C0 證據索引的第一個錯誤版本**：C0 時 SHA256SUMS.txt 第一次產生的版本（FILES.txt 雜湊錯誤的那份）在修正工具後被重新產生而覆蓋，沒有保存；只能依 C0 報告中的文字記錄，不重建。
6. **開發中的試跑**（第 3 節的超框、測試程式的兩個寫法錯誤：PdfName 型別比對、Pillow `getdata` 棄用警告）在暫存區執行，輸出未保存；正式證據為修正後的完整執行。
7. `state_compare.txt` 中 git status 的 new／gone 清單有 `M pytest.ini` 與 ` M pytest.ini` 這類假差異，原因是 C0 工具對整段 status 輸出做了 strip（第一行開頭空白被移除），不是實際變化。
8. `FILES.txt` 的「text files with CRLF: 16」是 16 個 PNG：PNG 檔頭本身含 `
` bytes，清單工具只把 .bin 視為二進位；這些檔案受 `*.png -text` 與 `reports/v2c/** -text` 保護，不會被轉換。其餘文字檔（.py、.md、.txt、.svg、.tsv、.json）都沒有 CR。
9. 樣本與測試輸出中含本機暫存路徑（使用者資料夾名稱）；V1／V2 測試固定字串 `user@pp.etica.tw`、`pass@pp.etica.tw`、`secret detail` 與 refinement 基準相同，不是實際帳密。
