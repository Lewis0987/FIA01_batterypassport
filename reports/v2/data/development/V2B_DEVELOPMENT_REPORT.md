# V2-B Mock Data 資料層開發報告

日期：2026-11-28　Branch：`feature/v2-demo`　基準：`5f88987`（尚未 Commit）

## 0. 開發前確認（`pre_check.txt`）

- HEAD 為 `5f88987`，main、develop、v1.0-demo 都是 `11bcc2f`。
- 工作目錄除了 `final_post_commit/` 之外沒有其他變更，`diff --cached` 為空。
- R3 清單中，與 V2-A 無關的 99 個檔案都一致。

## 1. 實際修改的檔案（都在授權範圍內）

| 檔案 | 類型 | 內容 |
|---|---|---|
| `v2/app/models.py` | 修改 | 新增 19 個選填資料 key 和 `is_mock_data`，共 28 個 key；新增驗證規則（見第 2 節）；舊格式 8 個 key 的規則不變 |
| `v2/app/presentation.py` | 修改 | `label_values()` 改成從資料讀取全部 22 個欄位；新增 `format_last_updated()`、數值與單位的組合；欄位對應不一致時拋出 RuntimeError |
| `v2/app/templates/label.html` | 修改 | 只在 `is_mock_data: true` 時顯示 Mock 提示（`<p class="mock-notice" data-mock="true">`）。全頁的 V2 Demo 提示（base.html）保留不變 |
| `v2/app/i18n.py` | 修改 | 新增中英文 `mock_notice` 字串 |
| `v2/app/static/css/label.css` | 修改（5 行） | 只調整長文字和清單：有值的欄位保留換行（`white-space: pre-line`）；`disposal_recycling` 字重改為 500、行高 1.6；清單項目間距 6px |
| `v2/data/products.json` | 修改 | 加入 5 種 Mock 情境，SHA256 為 `c3dcf2a4…`（見第 3 節） |
| `v2/tests/test_ui_v2.py` | 修改 | 修改 4 處斷言，新增 1 個參數化測試（見第 5 節） |
| `v2/tests/test_version_isolation.py` | 修改 | V2 的 SHA 斷言改為固定的 Mock 基準；新增 1 項 V1／V2 隔離測試 |
| `v2/tests/test_mock_data.py` | 新增 | 資料層專項測試 |
| `v2/docs/DATA_FORMAT.md` | 新增 | 資料格式說明 |

- 沒有修改：V1、`repository.py`、`config.py`、`gen_qr.py`、requirements、`pytest.ini`、README、`.gitattributes`、`.gitignore`、`base.html`、`error.html`、`main.py`。
- 已用 SHA256 確認，見 `sha256_and_snapshot_check.txt`。
- 差異檔：`git_diff.patch`、`new_files_content.txt`。

## 2. JSON Key 數量及欄位定義

**欄位數量更正：** 規劃階段我寫「新增 14 個選填欄位」，這是統計錯誤。實際是：

- 新增的 UI 資料欄位有 17 個。
- 容量和重量各需要一個單位 key，所以**新增資料 key 共 19 個**。

以 Model 的實際定義核對：

| 分類 | 數量 |
|---|---|
| 舊格式 key（必填） | 8 |
| V2-B 資料 key（選填） | 19 |
| `is_mock_data`（選填） | 1 |
| **合計** | **28** |

`test_model_has_28_json_keys` 檢查 Key 數量和順序。`test_every_ui_field_maps_to_json_keys` 檢查 22 個 UI 欄位剛好對應到 27 個資料 key。

完整定義在 `v2/docs/DATA_FORMAT.md`。重點規則：

- **嚴格模式：** strict、`extra="forbid"`、frozen。新增的 key 可以省略或寫 null；不接受空白字串，沒有值請寫 null。
- **數值：** 一律寫成十進位字串，保留原本的精度，且必須大於 0（電壓、容量、重量都一樣）。容量和重量的數值與單位必須同時提供或同時為 null。允許的單位：容量為 `mAh`／`Ah`，重量為 `g`／`kg`。
- **時間：** `last_updated` 必須帶 `±HH:MM` 時區偏移，不接受 `Z`，也不接受不帶時區的時間。
- **日期：** 兩個日期各自檢查格式和是否為有效日期，**不檢查兩者的先後**（決策 4）。
- **文字長度：** model 64、label_version 16、manufacturing_place 100、manufacturer 200、chemistry 64、extinguishing_agent 100、disposal_recycling 500 字。只有 disposal_recycling 允許換行。
- **清單（數量上限／每項字數上限）：**

  | 清單 | 最多項數 | 每項上限 |
  |---|---|---|
  | other_certifications | 10 | 120 |
  | safety_precautions | 10 | 200 |
  | hazardous_substances | 20 | 64 |
  | **collection_symbols** | **10** | **64** |
  | **documents** | **10** | **120** |

  清單內的每一項都必須是字串，不可重複。documents 不可包含網址或檔名。
- **UL：** 原有規則不變。

## 3. 五種 Mock Data 情境

- 5 筆資料的產品類別、序號、標籤日期、電壓和 UL 欄位都和 V1 相同。
- 04160 與 V1 原始資料**逐字相同**，只有 8 個 key。
- 其餘 4 筆都標記 `is_mock_data: true`。

| S/N | 情境 | 畫面結果 |
|---|---|---|
| 04158 | 大多數欄位有資料 | 20 個欄位有值；2 個 N/A（UL、Other Certifications） |
| 04159 | 只有部分欄位有資料 | 8 個欄位有值（包含 Model、Label Version 1.1、Manufacturer、Rated Capacity 2.5 Ah），其餘 key 省略，顯示 N/A |
| 04160 | 舊格式 | 4 個欄位有值、18 個 N/A，仍然顯示 V2 Demo 提示，**沒有** Mock 提示 |
| 04161 | null、空清單、零值 | 4 個清單顯示 NONE；Label Version 顯示 `0`；其餘明確寫 null 的欄位顯示 N/A |
| 04162 | 長文字、中英文 | 413 字的中英混合段落（含換行）；中文製造商名稱；63 字的長料號；last_updated 為 UTC+00:00 |

- 所有新增的文字都帶有 `Demo`、`Mock`、`MOCK`、`示範` 或 `模擬` 字樣。
- 沒有使用真實的認證、標準、法規、公司名稱、化學系統名稱或操作指引，這點由測試掃描確認。
- **NONE 只代表這筆 Mock 資料中的清單是空的**，不代表已確認真實產品沒有這些項目。這點已寫在 DATA_FORMAT.md 第 5 節。
- Mock 檔的副本：`products_mock_v2b.json`（SHA 相同）。

## 4. 新舊格式相容性

- V1 的原始資料檔（a18b5f53…，唯讀）用 V2 Model 讀取：5 筆都通過，新欄位都是 None，每筆畫面為 4 個有值、18 個 N/A（`test_legacy_v1_file_loads_with_v2_model`）。
- Mock 檔中的 04160 維持舊格式，畫面同樣是 18 個 N/A（`test_04160_legacy_page_keeps_demo_notice_and_18_na`）。
- 只加入 Model 時，原有的 254 項 V2 測試全部通過，代表沒有破壞既有行為。
- 拼錯的 key（例如 `manufaturer`）仍然會被拒絕。

## 5. 既有測試的修改對照

| 測試 | 修改前 | 修改後 | 原因 |
|---|---|---|---|
| `test_version_isolation.py::test_official_demo_files_untouched_by_isolation_tests` | V1、V2 的 products.json 都要等於 a18b5f53… | **V1 仍要等於 a18b5f53…**；V2 要等於固定值 `c3dcf2a4…`（寫死在測試中，不是執行時動態計算） | 決策 7 |
| `test_ui_v2.py::test_unprovided_fields_show_na[en/zh-TW]` | 04158 有 18 個 N/A | 改用 **04160** 驗證 18 個 N/A | 04158 現在有 Mock 資料 |
| `test_ui_v2.py::test_empty_cards_still_shown` | 用 04158 | 改用 04160 | 同上 |
| `test_ui_v2.py::test_none_versus_na_fixture` | 在 04158 上用 fixture 驗證 | 改在 04160 上用 fixture 驗證（未覆寫的欄位仍是 N/A） | 同上 |
| `test_ui_v2.py::test_view_model_has_only_real_data` | 只有 4 個欄位有值 | **ID 保留**；改成驗證 04158「有值的欄位剛好就是 JSON 中提供的欄位，NONE 剛好就是空清單」 | 「不虛構資料」的精神不變 |
| `test_ui_v2.py::test_no_fake_marks_or_document_links[en/zh-TW]` | 04158 的 documents 必須是 N/A | 04158 的 documents 必須是 JSON 中的純文字標題，不可有 `<a`、href 或 http；04160 的 documents 仍是 N/A。**禁用字詞和「只允許語言連結」的檢查保留不變** | 04158 有 Mock 文件標題 |

- 原本 254 個 V2 測試 ID 全部保留。比對 `final_post_commit/pytest_v2.txt` 的完整 ID，缺少 0 個。
- 中途我曾把 `test_view_model_has_only_real_data` 改成參數化，導致原 ID 消失；比對時發現後已修正，改成另外新增一個參數化測試。
- 沒有放寬任何資料驗證條件：`test_data.py` 的無效資料清單（例如 voltage 為 0、不允許未定義欄位、`ul_status` 只能是 not_provided）原封不動，全部通過。

## 6. 新增的測試

| 檔案 | 測試 | 項數 |
|---|---|---|
| test_mock_data.py | A. Model 與檔案結構：28 個 key、22 個欄位對應、V1 原檔相容、5 筆的識別資料不變、04160 逐字為舊格式、mock 標記、文字皆標示為虛構、沒有真實聲明或連結 | 8 |
| | B. 5 種情境：每個欄位都和 JSON 一致（5 筆 × 2 語言）、04158、04159、04160（2 語言）、04161、04162、Mock 提示（5 筆）、last_updated 格式、精度、清單、HTML escape | 25 |
| | C. 驗證規則：44 種無效值逐一被拒絕；13 種邊界值和有效值被接受；文件中記錄的上限和程式一致 | 58 |
| | D. fail-closed 與更新：一筆錯誤就整份 503，修正後恢復；同一網址顯示更新後的資料；未定義 key 回應 503 且不洩漏內容；重複的識別資料；重複的 JSON key；無效檔案拒絕啟動 | 6 |
| | E. QR：5 個 URL 不變，而且都能開啟 | 1 |
| test_ui_v2.py | `test_view_model_matches_json_for_every_record`（5 筆） | 5 |
| test_version_isolation.py | `test_v2_mock_data_failure_does_not_affect_v1` | 1 |
| **合計** | | **104** |

- 無效值測試的 44 個案例，各自對應不同的規則，沒有重複。
- 更新和錯誤測試都在暫存目錄的副本上進行，不會修改正式的 Mock Data。

## 7. Regression（獨立 basetemp，`pytest_*.txt`、`pip_check.txt`）

| 執行 | 結果 | exit code |
|---|---|---|
| V1 | 199 passed，1 warning | 0 |
| V2 | **358** passed（254 + 104），1 warning | 0 |
| Full | **557** passed（453 + 104），1 warning | 0 |
| pip check | No broken requirements found. | 0 |

- 0 failed、0 skipped。
- Warning 只有既有的 StarletteDeprecationWarning 一種。

## 8. SHA256 一致性（`sha256_and_snapshot_check.txt`）

- V1 的 18 個檔案與 R3 一致；V1 的 products.json 仍是 a18b5f53…。
- 以下檔案與 R3 一致：`gen_qr.py`、`repository.py`、`config.py`、requirements（3 個）、`pytest.ini`、README、`.gitignore`。`.gitattributes` 為 0955eacc…。
- R3 中有 11 個檔案不同，全部都是 V2-A 已提交的修改，或本次授權修改的 V2 檔案。
- A0 時期的 404 個證據檔都沒有變動。
- **V1 的 42 個 HTTP Response：**

  | 比對對象 | Body 逐 byte | 標頭 |
  |---|---|---|
  | R0 | 42/42 | 41/42（只有 CSS 的 ETag／Last-Modified 不同，原因已知） |
  | V2-A final_post_commit | 42/42 | 42/42 |

## 9. Git 狀態（`git_state.txt`）

- HEAD 和 refs 都沒有變動，`diff --cached` 為空，沒有 `index.lock`。
- 工作目錄有 8 個修改檔、2 個新增檔（另外還有本目錄和 `final_post_commit/` 的未追蹤證據）。
- 所有程式和資料檔都是 LF，沒有 CR。

**證據保存：** 本階段沒有啟動 Server，也沒有擷取原始 HTTP 標頭。所有文字證據在寫入時就是 LF，`.bin` 快照以二進位保存，所以不會再發生 CRLF 證據被正規化的問題。

## 10. 已知限制

1. **Mock 提示沒有樣式：** 依授權，CSS 只調整長文字和清單，所以 Mock 提示是以一般段落顯示（在灰綠背景上的一般文字）。是否加上樣式，請在瀏覽器驗收時決定。
2. **有效零值：** 量測值不允許為 0，有效零值只用 `label_version: "0"` 呈現。數值型的 0 仍由展示層 fixture 驗證。
3. **日期先後：** 不檢查兩個日期的先後（決策 4），日後確定業務定義時再補。
4. **資料只有一種語言：** 每個欄位只有一個值，中英文介面切換時，資料內容不會跟著翻譯（決策 6）。
5. **fail-closed 的副作用：** 人工編輯時只要有一筆錯誤，所有 V2 產品頁都會回應 503。這是既有的安全設計，DATA_FORMAT.md 第 9 節有列出常見錯誤。
6. **頁面變長：** 04158 和 04162 的頁面比 V2-A 長；桌面雙欄的留白情況（已知限制）需要在瀏覽器上確認。
7. **尚未做實際瀏覽器、RWD 和實際 Server 驗收。**
8. 既有的已知限制都保留：500／503 沒有在實際 Server 上測試、沒有 favicon、正式 Logo 與品牌色尚未確定、實體手機和 LAN 沒有測試。

## 11. 後續 Browser／RWD 驗收計畫（需要另外授權）

1. 在本機以 127.0.0.1 同時啟動 V1（8000）和 V2（8001）兩個 Server，不使用 `--reload`，結束後確認停止並釋放 Port。
2. 使用 Chrome 和 Edge，透過 CDP 量測精確的 viewport：
   - 5 筆產品 × 中英文 × 360、390、768、1280 寬度，擷取全頁截圖。
   - 04162 的長文字在 360px 時，不可以出現水平捲軸、截斷或溢出。
   - 確認 Mock 提示只在 4 筆 Mock 資料上出現；04160 只有 V2 Demo 提示。
3. 實際 HTTP 測試：5 個產品頁回應 200、CSS、404、405、安全標頭。
4. QR 測試：用 `gen_qr` 在暫存目錄產生 QR Code，解碼後確認網址能開到對應頁面。
5. **證據保存：** curl `-D` 取得的原始標頭和 Server log，另外存成二進位檔（或 ZIP），並記錄 SHA256，避免 CRLF 被正規化。證據放在 `reports/v2/data/browser/`。
