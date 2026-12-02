> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c1b_optimization/C1B_PDF_OPTIMIZATION_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：10474 bytes，SHA256 `9828f887ea6a8232571ff8b48e9461cdac7015a583dbcc75f120b366cab28c6f`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c1b_optimization.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C1-B — PDF 最佳化（FlateDecode）報告

- 日期：2026-11-29
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、分支、refs、local config 不變）
- 範圍：PDF 改為 zlib FlateDecode 無損壓縮；PDF 專項測試；RENDERING.md
- 未執行：修改 C0、PNG／SVG Renderer、共用模組、.gitattributes、Git config；安裝套件；Server、瀏覽器、印表機；任何 Git 寫入；A／C 版型、C2～C6
- 人工畫面確認：PENDING（使用者）

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| 16 組情境 | 16 OK／0 NG | COMPARISON.tsv |
| PDF 總量（16 個） | 41,765,876 → 486,400 bytes（−98.84%） | COMPARISON.tsv |
| 像素 | 每組：新 PDF 解壓縮影像 = 新 PNG = 原 C1-B PNG 樣本 = 原 C1-B PDF 影像，逐像素相同 | COMPARISON.tsv |
| PNG／SVG | 重新輸出的 bytes 與原 C1-B 樣本完全相同（Renderer 未改變） | COMPARISON.tsv |
| labelgen | 399 passed = C1-B 375（ID 全部保留）+ 新增 24 | regression_run2/ |
| V1／V2 | 199／372 passed，ID 與 refinement 基準相同 | regression_run2/ |
| Full | 970 passed；0 failed／error／skipped；exit 0；Warning 類型不變 | regression_run2/regression_summary.txt |
| pip check | No broken requirements found | regression_run2/pip_check.raw.bin |
| 受保護檔案 | 2204 個全部不變 | state_compare.txt |
| 既有證據 | reports/v2c/c0（24）、reports/v2c/c1b（73，含 48 個原始樣本）與各自 SHA256SUMS 相符 | state_compare.txt |

## 2. 原始 NG 紀錄（保留）

1. `regression/regression_summary.txt` 中「new labelgen tests: 222, all in test_render_b.py」判定為 NG：
   - 原因：我在建立本階段的 Regression 工具時，用字串取代更新 C1-B 時期的判定條件，取代因跳脫字元不符而失敗，工具在未更新的狀態下執行，仍使用「新增測試都在 test_render_b.py」的舊條件。
   - 實際：測試全部通過（labelgen 399、Full 970，exit 0）。新增的 24 項在 test_render_pdf_flate.py，所以舊條件判定 NG。
   - 處理：修正工具（tools/c1bopt_pytest.py）後重新執行，輸出到 `regression_run2/`，全部 OK。`regression/` 原樣保留。
2. 第一次執行 run2 時指定的 basetemp 上層目錄不存在，工具在開頭檢查即停止，沒有執行測試也沒有寫出任何檔案；建立目錄後再執行。

## 3. 修改內容（changes.diff）

| 檔案 | 變更 |
|---|---|
| labelgen/app/render_pdf.py | 不再使用 Pillow PDF writer；以 zlib 自寫最小 PDF 結構（見第 4 節） |
| labelgen/tests/output_check.py | 測試用工具：新增 `check_pdf_structure()`（獨立 byte 檢查）；`read_pdf()` 支援 FlateDecode／DeviceGray，並保留 ASCIIHex 讀取以比對原樣本 |
| labelgen/tests/test_render_b.py | 只改 `test_pdf`（ID 不變）的 3 行，見下表 |
| labelgen/tests/test_render_pdf_flate.py | 新增 24 項 PDF 專項測試 |
| labelgen/docs/RENDERING.md | 第 4 節 PDF 規格、檔案大小、驗證方式 |

修改前的檔案保存為 `*_before.*.bin`（render_pdf、output_check、test_render_b、RENDERING）。

### test_render_b.py 的調整（與 ASCIIHex 直接相關）

| 原斷言 | 新斷言 | 原因 |
|---|---|---|
| filter == ASCIIHexDecode；colorspace == Indexed DeviceRGB 255 | filter == FlateDecode；colorspace == DeviceGray；無 DecodeParms；不含 ASCIIHexDecode | 編碼方式依決策改變 |
| palette_is_gray_identity；bits == 8 | bits == 8 | DeviceGray 沒有調色盤 |
| （無） | `check_pdf_structure()`：5 個物件、2 個串流、xref 位置正確 | 新增結構驗證 |

其餘斷言（頁數、MediaBox、內容串流、像素尺寸、樣本數、check_raster、PDF 影像 = PNG 像素、無 DCT／JPX）全部保留，沒有降低標準。

### 新增測試（test_render_pdf_flate.py，24 項）

- 與最佳化前（以 Pillow writer 在測試中重建的參考 PDF）比較：MediaBox 相同、內容串流相同、像素相同（3 筆產品 × 3 DPI）。
- Flate 串流：/Length、Width／Height、DeviceGray、8 bit；`zlib.decompress` = 點陣 bytes；串流 = `zlib.compress(level 9)`；比原始小於 1/5；PNG 像素相同；QR 解碼（3 × 3）。
- 同一輸入 bytes 相同；不含 /Info、JavaScript、OpenAction、AA、URI、Annots、EmbeddedFile、Launch、AcroForm、DecodeParms；header 與 trailer 格式。
- 結構檢查器能偵測損壞（/Length 錯、offset 位移、startxref 錯、截斷）。
- 點陣大小與頁面不符時拒絕。
- 203／300／600 DPI 的 MediaBox 與像素尺寸。

## 4. PDF 結構

```text
%PDF-1.4
%âãÏÓ                                   二進位註解行
1 0 obj << /Type /Catalog /Pages 2 0 R >>
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >>
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 W H]
           /Resources << /ProcSet [/PDF /ImageB] /XObject << /image 5 0 R >> >> /Contents 4 0 R >>
4 0 obj << /Length n >> stream  q W 0 0 H 0 0 cm /image Do Q  endstream
5 0 obj << /Type /XObject /Subtype /Image /Width w /Height h /ColorSpace /DeviceGray
           /BitsPerComponent 8 /Filter /FlateDecode /Length n >> stream …zlib… endstream
xref 0 6（每筆 offset 精確）  trailer << /Size 6 /Root 1 0 R >>  startxref  %%EOF
```

- MediaBox 數值寫法與原輸出相同（Python `str(float)`），內容串流 6 位小數與原輸出相同；兩者的值完全一致（開發中曾先用 6 位小數寫 MediaBox，203 DPI 與原輸出差 4.4×10⁻⁷ pt，已改為相同寫法）。
- 不寫 /Info（原 Pillow 輸出有產生時間），所以同一輸入 bytes 每次相同。
- zlib level 9，無 predictor：曾比較 PNG Up predictor，結果較大（04162 300 DPI 影像串流 37,977 → 44,356 bytes），不採用。

## 5. 16 組情境比較（COMPARISON.tsv）

所有情境：結構檢查通過、像素一致 True、QR 解碼 = 產品 URL、PNG／SVG 未改變、判定 OK。

| 情境 | 原 PDF | 新 PDF | 縮減 | 頁面 mm | 新 SHA256（前 16 碼） |
|---|---|---|---|---|---|
| 04158 en 300 | 2,263,139 | 35,240 | 98.44% | 99.9913 × 80.0100 | f762c3d187f4e37b |
| 04158 zh-TW 300 | 2,263,139 | 34,209 | 98.49% | 99.9913 × 80.0100 | 20d5ee6db3be9fa9 |
| 04159 en 300 | 2,263,139 | 28,367 | 98.75% | 99.9913 × 80.0100 | 68fbc84925396f79 |
| 04159 zh-TW 300 | 2,263,139 | 28,365 | 98.75% | 99.9913 × 80.0100 | b71c2f722571bff0 |
| 04160 en 300 | 2,263,139 | 18,677 | 99.17% | 99.9913 × 80.0100 | b24e69b70fc6dddf |
| 04160 zh-TW 300 | 2,263,139 | 18,305 | 99.19% | 99.9913 × 80.0100 | 80a7ae94ab34b098 |
| 04160 en 300 show-na | 2,263,139 | 30,687 | 98.64% | 99.9913 × 80.0100 | 2f9ccf1e9b48b403 |
| 04160 zh-TW 300 show-na | 2,263,139 | 28,637 | 98.73% | 99.9913 × 80.0100 | f344e057899488fc |
| 04161 en 300 | 2,263,139 | 19,879 | 99.12% | 99.9913 × 80.0100 | 79b893108c7dbc6f |
| 04161 zh-TW 300 | 2,263,139 | 20,297 | 99.10% | 99.9913 × 80.0100 | 53d4ec5bb2bf3b7b |
| 04161 en 300 none-na-zero | 2,263,139 | 23,354 | 98.97% | 99.9913 × 80.0100 | 2e15c25bc2522dcd |
| 04161 zh-TW 300 none-na-zero | 2,263,139 | 23,009 | 98.98% | 99.9913 × 80.0100 | 9489cd2599cae643 |
| 04162 en 300 | 2,263,139 | 38,714 | 98.29% | 99.9913 × 80.0100 | 1f8d64c4cae7c022 |
| 04162 zh-TW 300 | 2,263,139 | 38,598 | 98.29% | 99.9913 × 80.0100 | e3d842d2ae88e6e2 |
| 04158 en 203 | 1,036,670 | 20,005 | 98.07% | 99.9734 × 79.9537 | bb542ef5659c258a |
| 04158 en 600 | 9,045,260 | 80,057 | 99.11% | 99.9913 × 80.0100 | 9c89645533f11ace |

完整 SHA256（新舊兩者）與 MediaBox（pt）見 COMPARISON.tsv。

### 依 DPI

| DPI | 情境數 | 原 PDF 平均 | 新 PDF 平均 | 縮減 |
|---|---|---|---|---|
| 203 | 1 | 1,036,670 | 20,005 | 98.07% |
| 300 | 14 | 2,263,139 | 27,596 | 98.78% |
| 600 | 1 | 9,045,260 | 80,057 | 99.11% |

壓縮率依標籤內容（文字多寡）而異，沒有設定固定目標值。

### 總容量

| 項目 | bytes |
|---|---|
| 原 C1-B 樣本資料夾（48 個樣本 + SAMPLES.tsv） | 42,543,825（40.57 MiB） |
| 其中 16 個原 PDF | 41,765,876 |
| 16 個最佳化 PDF | 486,400（0.46 MiB） |
| 若樣本集改用最佳化 PDF（32 個 PNG／SVG + 16 個新 PDF + SAMPLES.tsv） | 1,264,349（1.21 MiB） |

## 6. 原始樣本保存與 Repository 外備份規劃（未執行）

- 原 48 個樣本與 C1-B 證據全部保留原位，沒有移動、刪除或覆蓋（reports/v2c/c1b 73 個檔案與 SHA256SUMS 相符）。
- `ORIGINAL_SAMPLES_SHA256.txt`：原樣本資料夾 49 個檔案（48 個樣本 + SAMPLES.tsv）的 SHA256；與 SAMPLES.tsv 記錄的 48 個 SHA256 交叉比對，0 個不符。
- 規劃（需另行授權才執行）：
  1. 在 `<外部備份目錄>\` 建立 `FIA01_V2C_C1B_original_samples_<日期>.zip`（ZIP 內含 49 個檔案與 ORIGINAL_SAMPLES_SHA256.txt），沿用 V2-A 備份的做法。
  2. 另存 `<zip>.sha256` 與 `MANIFEST_SHA256.txt`；建立後以 testzip 和逐檔 SHA256（解壓縮到暫存區比對）驗證，記錄 BACKUP_VERIFICATION.txt。
  3. 驗證通過後，再由使用者決定 reports/v2c/c1b/samples 的 Git 提交範圍（例如只提交 PNG、SVG、SAMPLES.tsv 與最佳化 PDF，原 PDF 只留在外部備份）。

## 7. 未測試與限制

- 環境中沒有獨立 PDF 檢視器或渲染工具，**PDF 實際渲染：NOT TESTED**（C5）。目前驗證的是 PDF 結構（獨立 byte 檢查 + Pillow PdfParser）與解壓縮後的內嵌影像。
- SVG 瀏覽器渲染、實體列印、手機掃描：NOT TESTED（不變）。
- 開發中的試跑（MediaBox 小數位數不一致、測試中 `rindex(b"xref\n")` 誤抓到 `startxref`、以 Python 產生檔案時跳脫字元被轉換）在暫存區執行，輸出未保存；正式證據為修正後的執行。
- output_check.py 是測試專用的解析工具，視為 PDF 專項測試的一部分修改。
- 既有證據的文字瑕疵（未修改）：`reports/v2c/c1b/C1B_REPORT.md` 第 8 點原意是寫出字面的「\r\n」，但 C1-B 時以 Python 插入該段文字，跳脫字元被轉換成實際的 CR LF，所以檔案中有 1 個 CRLF，該處顯示為斷行。內容意思不受影響；檔案受 `reports/v2c/** -text` 保護，提交時會照原樣保存。C1-B 證據不在本次修改範圍，維持原樣。
- `FILES.txt` 的「text files with CRLF: 21」：16 個 PNG（檔頭含 CR LF bytes）、4 個新 PDF（壓縮資料中剛好出現 CR LF bytes）都是二進位檔，以及上述 1 個 C1B_REPORT.md。
