# FIA01 V2-C C0 — Label Generator 核心開發報告

- 日期：2026-11-28
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD 未改變）
- 範圍：labelgen/ 核心（設定、資料快照、欄位、文字、QR、B 版型、LabelLayout）、C0 單元測試、設計文件
- 未執行：PNG／SVG／PDF Renderer、Web Server、批量、列印；安裝套件；啟動 Server 或瀏覽器；任何 Git 寫入；修改 .gitattributes

## 1. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| labelgen C0 測試 | 177 passed，0 failed／error／skipped | regression/pytest_labelgen.* |
| V1 | 199 passed，測試 ID 與 refinement 基準相同 | regression/pytest_v1.* |
| V2 | 372 passed，測試 ID 與 refinement 基準相同 | regression/pytest_v2.* |
| Full | 748 passed = 原有 571（ID 全部相同）+ labelgen 177 | regression/pytest_all.* |
| Warning | 只有原本的 StarletteDeprecationWarning（labelgen 0 個） | regression_summary.txt |
| 受保護檔案 | 2204 個中只有授權的 requirements.txt、pytest.ini 改變；無新增、刪除 | state_compare.txt |
| Git | HEAD、branch、refs、local config 不變 | state_compare.txt |
| 套件 | 未安裝；pip dry-run（--no-index）與 pip check 正常 | requirements/ |

## 2. 原始 NG 紀錄（保留，不覆蓋）

`regression_summary.txt` 中 pytest_v1、pytest_v2、pytest_all 的「exit 0, 0 failed/error/skipped」三行判定為 NG：

- 原因：我寫的檢查規則錯誤。規則 `^ERROR` 同時比對到測試輸出中被擷取的 log 行（例如 `ERROR    fia01:main.py:45 FIA01 startup aborted: ...`），這些是 V1／V2 原有的錯誤處理測試刻意產生的 log，不是測試結果。
- 實際：三者 exit 0，摘要列都是只有 passed，沒有 failed／error／skipped。
- 重新判定（不重跑測試，只讀既有輸出）：`regression/regression_recheck.txt`，以 pytest 結果行格式 `FAILED|ERROR|SKIPPED|XFAIL|XPASS <nodeid>` 判定，4 項都是 0 個；log 行數 V1 9、V2 26、Full 35，與 refinement 基準完全相同。

另外 `state_compare.txt` 的 git status 清單中有一行顯示為 `M pytest.ini`（少了開頭空白），原因是工具對整段輸出做了 strip，不影響判定。

## 3. 檔案

### 修改（已授權，維持 LF）

| 檔案 | 變更 |
|---|---|
| requirements.txt | 新增 `pillow==13.0.0`（第 6 行） |
| pytest.ini | `testpaths = v1/tests v2/tests labelgen/tests` |

### 新增 labelgen/（23 個檔案）

- app（13）：`__init__`、config、errors、units、geometry、fonts、textfit、data、fields、i18n、qr、templates、layout，共 1220 行（含 `__init__`）。
- tests（8）：`__init__`、conftest、test_config_units（19）、test_fonts_text（13）、test_qr_core（29）、test_data_fields（25）、test_layout_b（87）、test_isolation（4）。
- docs（1）：DESIGN.md。
- `labelgen/__init__.py`（1）。

### 新增證據 reports/v2c/c0/

C0_REPORT.md、FILES.txt、SHA256SUMS.txt、state_before.json、state_after.json、state_compare.txt、layout_b_coordinates.txt、regression/（pytest 原始輸出 .raw.bin、LF 檢視 .txt、regression_summary、regression_recheck）、requirements/（pip dry-run、pip check 的 .raw.bin）、tools/（c0_state、c0_pytest、c0_regression_recheck、c0_layout_dump、c0_files）。

完整清單、SHA256、換行、Git 屬性：`FILES.txt`。

## 4. 核心排版結構

```text
DataSnapshot（V2-B Repository，前後 SHA256 一致才接受）
   │  get(type, sn) → Label（不存在 → ProductNotFoundError）
   ▼
fields.resolve（presentation.label_values + classify：value／N/A／NONE，零值保留）
   │
   ├─ 缺字檢查（字型 cmap；缺字 → MissingGlyphError）
   ├─ 頁首：ETICA、副標題、分隔線
   ├─ QR：gen_qr.build_product_url + make_qr（ECC M、Quiet Zone 4）→ 整數 px module、置中
   ├─ 識別：Product Type／S/N 單行縮字（5.0／3.4 → 2.0 mm），放不下 → Layout Overflow
   ├─ 可選欄位：2.6 → 2.0 mm、換行（欄名 2 行、值 3 行）、R1 → R2
   ├─ DEMO 帶：DEMO — NOT FOR PRODUCTION（+ Mock Data）
   ▼
LabelLayout（mm 座標、元素繪製順序、QR 矩陣、警告、data_sha256）
   ▼
validate()：安全區、不重疊、文字墨跡在框內、最小字級、QR 在區內 → 不通過即 Layout Overflow
```

B 版型座標：`labelgen/docs/DESIGN.md` 第 9 節；五筆產品中英文 300 DPI 的實際座標：`layout_b_coordinates.txt`。

## 5. 驗收項目對照

| 要求 | 結果 |
|---|---|
| B 版型核心排版 | 5 筆 × 中英 × 203／300／600 DPI × show_na 兩種 = 60 組全部通過版面檢查 |
| 中英文欄位 | 欄名取自 V2 i18n；混合文字測試通過 |
| 04160 舊格式 | 只印 Voltage、Label Date；其餘 N/A 預設不印；DEMO 帶沒有 Mock |
| 04161 N/A／NONE／零值 | label_version「0」印出；other_certifications [] → NONE；null → 不印或 N/A |
| 04162 長文字 | 縮到 2.1 mm；Part Number 換成 3 行、Model 2 行，所有字元完整保留 |
| 溢出拒絕 | 13 欄位 + N/A（5 筆都溢出）、無換行點長字串、64 字元 S/N → LayoutOverflowError |
| mm／DPI／QR module 邊界 | 203／300／600 px 換算；module 0.508 mm 通過、0.423 mm 警告、0.339 mm 拒絕 |
| 不存在的產品 | ProductNotFoundError |
| 無效 JSON | DataSnapshotError（9 種錯誤檔案） |
| 無效 BASE_URL | 14 種拒絕（含超過 200 字元） |
| 字型缺失 | FontUnavailableError（檔案不存在、非字型、索引錯誤） |
| Demo／Mock 提示 | 所有標籤都有 DEMO；is_mock_data=true 才有 Mock Data／模擬資料 |
| 不寫入 | 測試前後比對 v1、v2、tools、output、reports 的 SHA256；state_compare 確認 |
| V1、V2 571 項 | 全部通過，ID 不變 |

## 6. 字型缺失、缺字、中英文混合

- 字型缺失：不使用替代字型，直接 FontUnavailableError；字型路徑可用 `FIA01_LABELGEN_FONT` 設定。
- 缺字：用字型的 cmap 表判斷（Noto Sans TC 可對應 20,745 個字元）；任何一個字元不在字型中就拒絕，錯誤列出欄位與 U+碼位。例：U+1F600。
- 中英文混合：同一個字型同一行測量；中文字之間可換行，英文只在空白與分隔符號後換行；簡單禁則（結尾標點不放行首、開頭括號不放行尾）。
- Variable font 的預設實例是 Thin，已明確設定為 Regular／Bold（測試確認 Bold 比 Regular 寬）。

## 7. requirements 一致性

- requirements.txt：新增 pillow==13.0.0。
- requirements-dev.txt：`-r requirements.txt` 之後原本就有 pillow==13.0.0，現在兩處是同一個版本；pip dry-run 正常解析（exit 0），只列出一次。可在後續維護時刪除 dev 中重複的那一行（本次未修改）。
- requirements-lock.txt：已有 pillow==13.0.0，不需修改。

## 8. Git 換行屬性（唯讀盤點）

- `labelgen/**`、`reports/v2c/**`、`requirements.txt` 目前都沒有 text／eol 屬性（requirements.txt 原本就是如此）。
- 新增的文字檔全部是 LF；原始輸出存成 .bin（`*.bin -text` 保護）。
- 在全域 `core.autocrlf=true` 下，提交時內容保持 LF，但之後 checkout／clone 時，工作目錄會被寫成 CRLF，SHA256SUMS 會和工作目錄不符（V2-B 曾發生的同類問題）。
- 建議在提交 V2-C 前（需另行授權）於 .gitattributes 加入：
  - `labelgen/** text=auto eol=lf`
  - `requirements*.txt text eol=lf`
  - `reports/v2c/** -text !eol`

## 9. 已知限制與後續

- C0 沒有任何輸出檔；PNG／SVG／PDF 的實際尺寸、壓縮與掃描驗證在 C1。
- QR 解碼目前只用測試內的簡易點陣化驗證矩陣內容（3 種 BASE_URL 都解碼成功）。
- B 版型在 2.0 mm 時最多可放 11 列單行欄位（R1 4 列、R2 7 列）；13 個欄位全部顯示 N/A 一定溢出。
- 測試輸出中的暫存路徑含本機使用者資料夾名稱；`user@pp.etica.tw`、`pass@pp.etica.tw`、`secret detail` 是 V1／V2 原有測試的固定測試字串，與 refinement 基準相同，不是實際帳號或密碼。
