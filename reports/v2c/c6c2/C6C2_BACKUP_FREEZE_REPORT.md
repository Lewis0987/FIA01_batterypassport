# V2-C C6-C2 最終提交準備報告（外部備份、測試依賴修正、去識別化、Freeze、乾淨候選環境驗收）

- 日期：2026-12-02（執行時間約 16:16～17:05）。
- 範圍：依使用者核准的四項決策及 C6-C2 授權執行 14 個步驟。
- 本次沒有執行：Git add、commit、push、merge、reset、clean、Tag、分支操作；啟動或停止 Server；修改 Nginx；安裝套件或字型；修改 .gitignore、.git/info/exclude、.gitattributes 內容或 Git Config；C6-C3；V3 開發。
- 本報告不寫入本機絕對路徑、使用者名稱、印表機名稱或其他本機程式名稱。路徑以 `<專案根目錄>`、`<外部備份目錄>` 表示。
- 本報告不包含任何提交後的驗證結果；Commit 的 hash 和提交後驗證由 C6-C3 另外記錄。

## 結論

**READY TO COMMIT**

- C6-C2 的 14 個步驟全部完成，所有檢查的最終結果都是 OK。
- 乾淨候選環境中，「HEAD＋Commit A」與「HEAD＋Commit A＋B＋C」兩種情境的結果都相同：
  - V1 199、V2 372、Labelgen 904、Full 1475，嚴格 Unraisable 模式 1475。
  - 0 FAIL、0 SKIP，測試 ID 與 C4 基準完全相同，Warning 類型沒有新增，pip check 正常。
  - 測試沒有讀取正式 Repository 的任何檔案（不含 `.venv`），也沒有使用本機歷史 QR 檔。
- 不影響提交，但維持原狀的項目：
  - 外部備份只在本機同一顆 SSD，獨立儲存媒體備份仍是 **PENDING**。
  - 已知限制維持原判（第 10 節）。
- 執行中有 6 次工具錯誤（E1～E6），都不是產品或測試問題。原始輸出全部保留，修正工具後重新執行，詳見 `TOOL_ERRORS.txt`。

## 0. 執行前檢查（precheck/）

| 項目 | 結果 |
|---|---|
| Port 8000／8001／8002 | 沒有 Listener。原本 FIA01 的 Server 程序（使用者關閉）已全部退出 |
| 其他程序 | 只剩與 FIA01 無關、先前已確認的 3 個程序（python 2 個、node 1 個），沒有停止或修改 |
| Repository／Branch／HEAD | `<專案根目錄>`／`feature/v2-demo`／`cb1bcbc` |
| refs、Index、Config | 與 C6-C1 相同；Staged 0 |
| 已追蹤修改 | 只有 `.gitattributes`、`README.md`、`pytest.ini`、`requirements.txt`，符合驗收基準 |
| 受保護檔案 | 2,204 個，沒有修改、增加或刪除 |
| 歷史證據 | 17 個階段目錄＋c6c2_pre 都和各自的 SHA256SUMS 一致 |
| 既有 2 份外部備份 | ZIP 的 SHA256 一致，備份根目錄仍是同樣 8 個檔案 |
| 正式 `output/qr` | 14 個檔案，SHA256 記錄在 `precheck/state_before.json` |
| 完整性檢查 | 41 項全部 OK（`precheck/integrity_before.txt`） |

- 前一次檢查時，有 2 個重新啟動的 Server，以及 1 個帶瀏覽器存取的非 FIA01 程序，所以 STOP 回報。
- 使用者關閉 Server、並確認沒有其他程序同時操作 FIA01 之後，才重新檢查並繼續執行。

## 1. 外部備份及還原驗證（backup/）

- **目錄：** `<外部備份目錄>\FIA01_V2C_Demo_Final_cb1bcbc_20261202-1619\`，是新的子目錄；既有的 8 個檔案沒有變動（SHA256 前後相同）。
- **ZIP：** 共 21 個：
  - 每個階段一個：c0～c6c1、c6c2_pre、c6c2 當下的檔案。
  - V2-B final_post_commit 一個。
  - `FIA01_V2C_c6c2_premodify.zip`：修改前的 `test_isolation.py`、`README.md`、`labelgen/docs/PRINT.md`。
- **容量：** 3,752 個檔案、311.77 MiB（原始大小），ZIP 合計 225,697,077 bytes。
- **路徑：** ZIP 內保留 Repository 相對路徑。
- **排除：** 2 個 `__pycache__` 位元碼快取。
- **附帶檔案：** `MANIFEST_SHA256.txt`、`ZIP_SHA256.txt`、`BACKUP_VERIFICATION.txt`、`RESTORE_VERIFICATION.txt`。

**備份驗證：**
- 每個 ZIP 都通過 testzip，成員和 Manifest 相同，成員的 SHA256 和大小都等於原檔。
- C6-C1 不提交清單中的 3,648 個檔案全部都在備份中，SHA256 和 C6-C1 記錄相同。
- 各階段的檔案數等於 C6-C1 的 backup_scope.tsv。

**完整還原驗證：**
- 把 21 個 ZIP 全部解壓縮到 Repository 外的暫存目錄。
- 3,752 個檔案的集合、SHA256、大小都和 Manifest 及 Repository 原檔相同。
- 還原後重新驗證 18 份 SHA256SUMS 和 final_post_commit 的 153 個檔案，全部正確。
- 暫存目錄已刪除。

**補充備份（backup_addendum/）：**
- 主備份之後新增的 C6-C2 證據，加上 EVIDENCE_INDEX.md 和修改後的 3 個檔案，存成 `FIA01_V2C_c6c2_addendum.zip`。
  - 186 個檔案，1,581,558 bytes。
  - SHA256 `924db88afce97304923242219c323958b2706be151613da6ebe222fa4eed32bb`。
- 另外寫入 `MANIFEST_SHA256_C6C2_addendum.txt` 和 `ADDENDUM_VERIFICATION_C6C2.txt`，都是新檔，沒有覆蓋任何既有檔案。
- 完整還原後逐檔比對一致；主備份的 25 個檔案沒有變動。
- 本報告和 `SHA256SUMS.txt` 是在補充備份之後才寫的。它們在 Commit C 中，會再納入 C6-C3 的補充備份。

**保存層級：** 本機同一顆 SSD，只算本機保存；獨立儲存媒體備份維持 PENDING。

## 2. test_isolation.py 修正（test_fix/）

| 項目 | 結果 |
|---|---|
| 修改前 | 1,937 bytes，SHA256 `d250872fe3f1431681925d9d13f21909fd14f19ce7599a5e0ebb9acd74a0a549`，等於 C6-C1 驗收版本（另存於 `test_fix/before/` 和 premodify ZIP） |
| 修改後 | 3,606 bytes，SHA256 `127a0a480b68902c1c92f7b37229729715b48f0e70eebaca3b41f1b1999b2985`，只用 LF |
| diff | 實際 diff（`test_fix/applied_test_isolation.diff`）和核准的 `reports/v2c/c6c2_pre/proposed_test_isolation.diff`（SHA256 `1db8d3e4…`）**逐 byte 相同**，增加 29 行、刪除 5 行 |
| 測試名稱 | 4 個測試函式不變；測試數量不變（Labelgen 904、Full 1475） |
| 禁止項目 | 新增的行中沒有 skip、xfail、filterwarnings、importorskip、pytest.mark |
| 其他檔案 | 產品程式、`tools/gen_qr.py`、`.gitignore`、其他測試都沒有修改（第 9 節） |

**修改內容：**
1. 偵測器自我檢查：在 pytest 暫存目錄中，用共用的 `gen_qr.generate()` 產生真實的 QR 檔，確認快照確實能看到新增、修改、再新增的 `output/qr` 檔案。
2. 確認監看的位置就是共用 QR Generator 實際的預設輸出路徑：`gen_qr.DEFAULT_OUT_DIR == ROOT/output/qr`。
3. 把唯一會寫入 QR 的 `gen_qr.generate` 換成「一被呼叫就讓測試失敗」的版本，再照原本的方式執行 30 次排版。
4. 保留原有的兩個斷言：「前後快照完全相同」和「快照中要有 `v2/data/products.json`」。新增：`output/qr` 目錄存不存在，前後必須一樣。

被移除的只有原本第 29 行後半段的前提條件（本機 `output/qr` 必須已經有檔案）。它原本要保證的「確實有監看 output/qr」，改由第 1～3 點提供。

## 3. 正向測試及反向驗證

### 3.1 開發環境（test_fix/dev_regression_run2/）

| 執行 | 結果 |
|---|---|
| test_isolation.py | 4 passed，沒有 Warning |
| V1 | 199 passed |
| V2 | 372 passed |
| Labelgen | 904 passed |
| Full | 1475 passed |
| 嚴格模式 `-W error::pytest.PytestUnraisableExceptionWarning` | 1475 passed |
| pip check | No broken requirements found. |

- 測試 ID 與 C4 基準完全相同，0 failed、0 skipped。
- Warning 類型只有既有的 StarletteDeprecationWarning。
- 每次執行後，正式 `output/qr` 的 14 個檔案和 SHA256 都不變。
- 第 1 次執行（`dev_regression/`）的測試結果相同，但工具的比對方式有錯（E2、E3），保留不刪。

### 3.2 Mutation Test（test_fix/mutation/，只在 Repository 外的獨立複本中執行）

- **複本內容：** `git archive HEAD` 加上 Commit A／B 的 63 個檔案，不複製 `output/`。
- **兩種版本：**
  - `noqr`：完全沒有 `output/`。
  - `genqr`：在複本中用 `gen_qr.generate()` 重新產生 2 個產品、4 個 QR 檔，不是複製歷史檔案。
- **判定標準：** 每個缺陷都只注入在複本中。失敗必須是 AssertionError，而且出錯位置要正好是預期的斷言那一行，不能是其他執行錯誤。

| 缺陷 | 版本 | 預期 | 結果 |
|---|---|---|---|
| M0 未修改的程式 | noqr、genqr | PASS | 兩者都 1 passed |
| M1 Label Generator 呼叫 `gen_qr.generate()`，也就是誤寫 V1 QR 輸出路徑 | noqr、genqr | 第 47 行「tools.gen_qr.generate() was called」 | 符合 |
| M2 在防護生效前就綁定 `generate`，寫入新的 QR | noqr、genqr | 第 57 行快照不同 | 符合 |
| M3 不經 gen_qr，直接在 `output/qr` 新增檔案 | noqr、genqr | 第 57 行 | 符合 |
| M4 修改既有的 QR 檔 | genqr | 第 57 行 | 符合 |
| M5 刪除既有的 QR 檔 | genqr | 第 57 行 | 符合 |
| M6 修改 `v2/data/products.json` | noqr | 第 57 行 | 符合 |
| M7 偵測器看不到 `output/`（PROTECTED 少了 output） | noqr、genqr | 第 35 行自我檢查 | 符合 |

- 14 個案例全部 OK。
- 正式 `output/qr` 的 14 個檔案前後不變，複本已刪除。

## 4. 文件及字型說明（docs/）

| 檔案 | 修改 | 結果 |
|---|---|---|
| README.md 第 114 行 | 安裝範例的 `cd` 改為 `cd <專案根目錄>`，移除本機絕對路徑 | 和 C6-C1 核准的內容相同 |
| README.md「環境需求」 | 在既有的字型行下加 3 個子項目（見下方） | 決策三 |
| README.md「執行測試」 | 加 1 行：測試只使用預設路徑的字型（不讀取 `FIA01_LABELGEN_FONT`），字型不存在時相關測試直接 FAIL，不會 SKIP | 決策三 |
| labelgen/docs/PRINT.md 第 35 行 | 印表機產品名稱改為「虛擬 PDF 印表機」這種一般描述 | 和 C6-C1 核准的內容相同 |

**README「環境需求」新增的 3 個子項目：**
- 驗收環境使用的字型檔是 `NotoSansTC-VF.ttf`，11,942,912 bytes，SHA256 `c6481c5d93420aeac11087367dae56ae7492eb1989ce42f4ca5d5aa5e2db3116`。
  - 這個 SHA256 只用來識別本次驗收環境，程式不會強制檢查。
  - 換成其他版本的字型，輸出和逐 byte 比對結果會不同。
- 字型必須事先存在於執行環境。本專案不提供、不打包，也不會自動安裝系統字型。
- 缺少字型時不使用替代字型：Label Generator 回應 `FONT_UNAVAILABLE`（HTTP 503），不產生標籤；可以用 `FIA01_LABELGEN_FONT` 指定其他字型檔。

**檢查結果：**
- 兩個檔案修改前都等於 C6-C1 的驗收版本。
- 行尾都維持 LF。
- 改變的行正好就是上表的內容：README 刪除 1 行、增加 6 行；PRINT.md 刪除 1 行、增加 1 行。
- 修改後的檔案中，本機路徑、使用者、AppData、印表機、其他程序、e-mail 的命中都是 0。
- 字型搜尋邏輯、系統字型、其他文件都沒有修改。

| 檔案 | 修改前 SHA256 | 修改後 SHA256 |
|---|---|---|
| README.md | `18e735c7859f0d3a…` | `60f2450c05d63f2b5f4ed8d1cc5645b9bc2fa3f70f87efdf32b22afd6417ee69` |
| labelgen/docs/PRINT.md | `22adce476eab2f06…` | `eac98069a6b1d660c27eb19725e3081d08d2b3fce91fa42bc0f146b8d949af7a` |

`docs/` 中的 diff 和修改前的檔案含有被移除的本機字串，所以**不提交**。

## 5. 11 份去識別化副本（deidentified/、deid_review/）

- **位置：** `reports/v2c/c6c2/deidentified/<原階段>/<原檔名>`。
- **規則：** 依 C6-C1 核准的替換規則和逐行計畫，共替換 21 行。
- **檔頭：** 每份副本開頭有 4 行說明，寫明以下內容：
  - 這是去識別化副本，不是原始證據。
  - 原檔路徑、大小、SHA256，以及原檔所在的外部備份 ZIP。
  - 只替換了哪幾類字樣，測試數據、技術事實、驗收判定及原始 NG 都沒有修改。
  - 副本自身的 SHA256 記錄在 `deidentified/SHA256SUMS.txt`（檔案無法包含自己的雜湊）。
- **原檔：** 11 份原檔都完整保留在原位，SHA256 和所屬階段的 SHA256SUMS 相同，不提交，也已存入外部備份。
- **檢查結果：**
  - 每份副本扣掉檔頭後，和原檔相比只有計畫中的那幾行不同。
  - C6-C1 的偵測規則找到的殘留是 0。
- **另外加的檢查：** 標出 4 項，經人工審查都是誤判（`deid_review/extra_check_review.txt`）：
  - e-mail 格式的字串，都是 HEAD 既有的 V1／V2 測試假網址 `pp.etica.tw`。
  - 「AppData」只是表格中的類別名稱，不是路徑。
  - 「數字 01」來自核准的替換文字「非 FIA01 程序」。
  - 使用者的 e-mail 沒有出現在任何副本中。
- **工具錯誤 E4：** C6-C1 計畫記錄的行去掉了行首縮排。改成「去掉前後空白後完全相同」才替換，並保留原本的縮排，替換內容不變。

| 去識別化副本 | 替換行數 | 副本 SHA256 |
|---|---|---|
| c1b_optimization/C1B_PDF_OPTIMIZATION_REPORT.md | 1 | `e731b005…` |
| c2/C2_REPORT.md | 1 | `4326ec5d…` |
| c2_runtime/C2_RUNTIME_REPORT.md | 1 | `b6bc0761…` |
| c2_runtime_fix/C2_FIX_REPORT.md | 1 | `534f8e50…` |
| c3_runtime/C3_RUNTIME_REPORT.md | 2 | `545925ab…` |
| c4/C4_FINAL_REGRESSION_REPORT.md | 3 | `1f26e60a…` |
| c5/C5_INTEGRATION_REPORT.md | 1 | `55ada918…` |
| c6a/C6A_DOCUMENTATION_REPORT.md | 1 | `57dc0759…` |
| c6b/C6B_GIT_SCOPE_REPORT.md | 7 | `72b1c75f…` |
| c6b/COMMIT_GROUPS.md | 1 | `acdcf9f7…` |
| c6b/EXTERNAL_BACKUP_PLAN.md | 2 | `770b1be6…` |

完整的對照表（含原檔 SHA256）在 `reports/v2c/EVIDENCE_INDEX.md` 第 2 節。

## 6. Commit A／B／C 最終 Freeze 清單（freeze/）

| Commit | Message | 檔案數 | 容量 | 清單 |
|---|---|---|---|---|
| A | V2-C Demo_QR標籤設計及單筆批量列印功能 | 56 | 427,281 bytes（0.41 MiB） | `freeze/commit_A.tsv`、`freeze/sourcetree_A.txt` |
| B | V2-C Demo_系統文件及操作說明同步 | 7 | 108,081 bytes（0.10 MiB） | `freeze/commit_B.tsv`、`freeze/sourcetree_B.txt` |
| C | V2-C Demo_整合驗收紀錄及版本結案 | 94 | 3,564,036 bytes（3.40 MiB），不含 3 個「自身／Freeze 後」的檔案 | `freeze/commit_C.tsv`、`freeze/sourcetree_C.txt` |

**Commit A（56 個）：**
- labelgen 的 `__init__.py` 1 個、app 20 個、web 9 個、tests 20 個；其中 `test_isolation.py` 是核准修改後的版本。
- `.gitattributes`、`pytest.ini`、`requirements.txt`（已追蹤的修改）。
- 3 個測試依賴：`reports/v2c/c3c/changed_files.tsv`、`reports/v2c/c3_runtime_fix/before/` 下的 2 個 `.bin`。

**Commit B（7 個）：**
- `README.md`（已追蹤的修改）。
- labelgen/docs 的 6 份文件，其中 PRINT.md 是核准修改後的版本。

**Commit C（94 個）：**
- C6-C1 計畫的 89 個：
  - 現有的 72 個，SHA256 都和 C6-C1 相同。
  - C6-C2 建立的 15 個：11 份去識別化副本、它們的 SHA256SUMS、EVIDENCE_INDEX.md、本報告、`c6c2/SHA256SUMS.txt`。
  - 計畫中 C6-C3 的 2 個（結案報告及其 SHA256SUMS）**移出 Commit C**：它們是提交後才會產生的證據，不能預先寫入。
- C6-C2 前置分析摘要 4 個：`C6C2_PRE_ANALYSIS_REPORT.md`、`proposed_test_isolation.diff`、`SHA256SUMS.txt`、`FILES.txt`。那份報告已把它們列為 Commit C 候選。
- Freeze 清單 3 個：`freeze/commit_A.tsv`、`commit_B.tsv`、`commit_C.tsv`。
- `commit_C.tsv` 本身、本報告、`c6c2/SHA256SUMS.txt` 的 SHA256 不在 commit_C.tsv 中（無法包含自己，或是在 Freeze 之後才寫）。它們的雜湊由 `c6c2/SHA256SUMS.txt` 記錄；`SHA256SUMS.txt` 本身請以實際檔案為準。

**檢查（`freeze/freeze_checks.txt`，RESULT OK）：**
- 沒有暫存的檔案；status 代碼只有 `??` 和 ` M`。
- A／B／C 沒有重疊，每個路徑只出現一次。
- Freeze 當時的 3,912 個 status 項目 = A 56＋B 7＋C 89（Freeze 前已存在的）＋不提交 3,760。
- A／B／C 中本機路徑、使用者、印表機、其他程序、AppData 路徑的命中都是 0。e-mail 格式的字串只有 HEAD 既有的測試假值網域 `pp.etica.tw`（8 處）。
- 不提交的檔案都在 `freeze/not_committed.tsv`，每個都註明原因和所在的備份 ZIP。另有 5 個 Freeze 工作檔。
  - 包含：107 個以上的驗收工具（決策 2）、截圖與原始輸出、11 份含本機資訊的原始報告、C6-C1／C6-C2 的工作檔、V2-B final_post_commit。
- Freeze 之後才產生的 C6-C2 檔案也都不提交：候選環境的輸出、完整性檢查、補充備份紀錄、工具。
- 第 1 次 Freeze 有工具錯誤（E5），輸出保留在 `freeze_try1/`；最終清單是 `freeze/`。

## 7. 乾淨候選環境完整 Regression（candidate_A_run2/、candidate_ABC_run2/）

**候選環境內容：**
- `git archive HEAD`（唯讀的 Git 指令）匯出的 2,037 個檔案，放在 Repository 外。
- 加上 Freeze 清單中的檔案，每個檔案的 SHA256 都和 Freeze 清單相同：
  - 情境 A：Commit A 的 56 個。
  - 情境 ABC：Commit A＋B＋C 的 154 個，略過 3 個「自身／Freeze 後」的文件檔。
- 沒有 `output/`、沒有 `.venv`、沒有未提交的證據或 C6-C2 驗收工具。HEAD 原本就有的 V2-B 工具除外，它們不在測試範圍內。

**執行方式：**
- 使用 Repository 的 `.venv`，也就是已記錄的套件環境：Python 3.14.7，pip freeze 和 C4 相同。
- 工作目錄是候選目錄。執行前移除 PYTHONPATH、PYTHONHOME、FIA01_* 環境變數（實際上本來就不存在）。
- 字型使用系統字型的預設路徑。
- 每次執行都加上 Python audit hook，記錄所有對**正式 Repository**（不含 `.venv`）的 open、listdir、scandir 等存取。
  - 同一個 hook 在開發環境執行時記錄到 3,000 多個路徑，證明 hook 確實有效。

| 執行 | 情境 A | 情境 ABC |
|---|---|---|
| V1 | 199 passed | 199 passed |
| V2 | 372 passed | 372 passed |
| Labelgen | 904 passed | 904 passed |
| Full | 1475 passed | 1475 passed |
| 嚴格 Unraisable | 1475 passed | 1475 passed |
| 測試 ID 與 C4 基準相同 | 是（每次都是） | 是（每次都是） |
| FAIL／ERROR／SKIP／XFAIL | 0 | 0 |
| Warning 類型 | 只有 StarletteDeprecationWarning（和 C4 相同） | 相同 |
| 讀取正式 Repository 的次數 | 每次 0 | 每次 0 |
| 正式 `output/qr` 14 個檔案 | 每次執行後都不變 | 相同 |
| pip check | No broken requirements found. | 相同 |

- **只套用 Commit A 就能完成完整測試**，不需要 Commit B 或 C。
- 測試不依賴本機的 14 個歷史 QR 檔，也不透過 PYTHONPATH、絕對路徑或其他方式讀取工作目錄中未提交的檔案。
- 候選目錄和 pytest 暫存目錄都是工具自己建立的，執行完已刪除。
- 第 1 次執行（`candidate_A/`、`candidate_ABC/`）的測試結果相同，但稽核紀錄的路徑錯誤（E6），保留不刪。

## 8. 嚴格 Warning 驗收及 pip check

- 開發環境、候選 A、候選 ABC 三處的嚴格 Unraisable 模式都是 1475 passed。
- Warning 只有既有的 StarletteDeprecationWarning（F-19），沒有新的 Warning 類型。
- pip check 三處都是「No broken requirements found.」；pip freeze 和 C4 相同，沒有安裝或變更任何套件。

## 9. 完整性及 Git 狀態（final/）

`final/integrity_after.txt` 和 C6-C2 開始時比對，44 項全部 OK：

- Git：Repository、HEAD `cb1bcbc`、Branch、refs、local Config 都不變；Index 沒有暫存的檔案。
- 已追蹤的修改仍是那 4 個檔案；其中只有 README.md 的內容改變，等於核准修改後的版本。
- 受保護檔案 2,204 個：只有 README.md 改變，沒有增加或刪除。
- 正式 `output/qr`：14 個檔案和 SHA256 不變。
- 以下全部不變：
  - requirements.txt、requirements-dev.txt、requirements-lock.txt、pytest.ini、.gitattributes、.gitignore。
  - V1／V2 產品資料、`tools/gen_qr.py`。
- labelgen 的 56 個檔案中，只有 `tests/test_isolation.py` 和 `docs/PRINT.md` 改變（都是核准修改後的版本）。app、web、其他測試、其他文件都不變；Renderer 等產品程式也不變。
- git status 增加 180 項，都在 `reports/v2c/c6c2/` 下或是 `reports/v2c/EVIDENCE_INDEX.md`；沒有任何項目消失。
- c0～c6c1、c6c2_pre 共 18 個證據目錄，都和各自的 SHA256SUMS 一致，沒有多出的檔案。
- Freeze 的 154 個檔案在 Freeze 之後沒有改變；11 份去識別化副本和 SHA256SUMS 一致。
- 外部備份：既有 8 個檔案不變；C6-C2 的 21 個 ZIP 和 ZIP_SHA256.txt 一致。
- 結束時的程序（`final/ports_processes_after.txt`）：8000～8002 沒有 Listener，只剩那 3 個與 FIA01 無關的程序。

## 10. SourceTree 提交操作順序（C6-C3，由使用者執行）

**提交前：**
1. 確認目前在 `feature/v2-demo`，HEAD 是 `cb1bcbc`，**Staged 是空的**。
2. 確認沒有其他程式或 Server 正在修改 FIA01。

**Commit A：**
3. 依 `reports/v2c/c6c2/freeze/sourcetree_A.txt` 逐一 Stage 56 個檔案。
   - 已追蹤的修改（`.gitattributes`、`pytest.ini`、`requirements.txt`）在「Unstaged files」區。
   - 其他 53 個是未追蹤的新檔。
4. 確認 Staged 正好 56 個，然後用以下訊息 Commit（不加 Co-Authored-By）：`V2-C Demo_QR標籤設計及單筆批量列印功能`

**Commit B：**
5. 依 `sourcetree_B.txt` Stage 7 個檔案（`README.md` 在已追蹤修改區），確認是 7 個，然後用以下訊息 Commit：`V2-C Demo_系統文件及操作說明同步`

**Commit C：**
6. 依 `sourcetree_C.txt` Stage 94 個檔案，確認是 94 個，然後用以下訊息 Commit：`V2-C Demo_整合驗收紀錄及版本結案`

**注意事項：**
- **不要使用「Stage All」，也不要勾選整個資料夾。** 目前還有 3,700 多個未追蹤的檔案不提交。
- 三組 Commit 完成後：
  - 不要 Push、不要建 Tag、不要切換分支。V2-B 結案時曾因提交後切換分支，造成工作目錄的換行改變。
  - 等 C6-C3 做提交後驗證，包括乾淨 clone 的完整 Regression，以及 Commit 內容和 Freeze 清單的比對。
- 替代做法（需要使用者決定）：在專案根目錄用 `git add --pathspec-from-file=reports/v2c/c6c2/freeze/sourcetree_A.txt` 逐組加入。

## 已知限制（維持原判）

| 項目 | 狀態 |
|---|---|
| 獨立儲存媒體／異地備份 | PENDING（目前只有本機同一顆 SSD） |
| 實體印表機列印、手機掃描實體標籤 | PENDING |
| 真實 60 秒逾時、記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗、Ctrl+P 實際按鍵 | 以模擬或等效方式驗證 |
| O2 中文詳細錯誤翻譯、D21 Pillow 重複項目 | DEFERRED／NON-BLOCKING |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION（原始 NG 保留） |
| 五份來源不明的 PDF | 不納入正式驗收 |
| V1／V2 favicon 404 | 既有行為 |
| README「驗收證據」表格仍寫「各階段 SHA256SUMS」都在 `reports/v2c/` | 原文未修改（本次只授權那兩處修改和字型說明）；實際哪些在 Git、哪些在外部，以 EVIDENCE_INDEX.md 為準 |

- 實體標籤和 QR Code／Data Matrix 的尺寸維持 HOLD；MES／Database 串接等正式規格確定後再處理；V3 維持 HOLD。
- V2-C Demo 結案不代表正式量產驗收完成。

## 工具錯誤（TOOL_ERRORS.txt，原始輸出全部保留）

| # | 內容 | 處理 |
|---|---|---|
| E1 | 備份工具用字串前綴判斷「是否在 Repository 外」，造成誤判；當時沒有建立任何東西 | 改用路徑比對，重跑後 OK |
| E2 | `precheck/output_qr_before.tsv` 的路徑少了第一個字元（SHA256 本身正確） | 保留原檔；改用 `precheck/state_before.json` 當基準 |
| E3 | 第 1 次開發環境 Regression：把測試輸出中被捕捉的 log 行當成測試結果；isolation 單檔執行時的 Warning 期待值錯誤 | 測試本身全部通過；修正工具後重跑 run2，結果 OK |
| E4 | 去識別化計畫記錄的行沒有縮排 | 去掉前後空白後比對，保留原本的縮排 |
| E5 | 第 1 次 Freeze：C6-C1 摘要列記錄的是「see SHA256SUMS」而不是雜湊；AppData 這個詞被當成路徑 | `freeze_try1/` 保留；重跑後 OK |
| E6 | 候選環境的稽核紀錄寫到候選目錄中（相對路徑） | 測試本身全部通過；修正工具後重跑 run2，結果 OK |

## 證據清單（reports/v2c/c6c2/）

| 路徑 | 內容 | 提交 |
|---|---|---|
| C6C2_BACKUP_FREEZE_REPORT.md | 本報告 | Commit C |
| SHA256SUMS.txt | 本目錄所有檔案（不含自己）的 SHA256 | Commit C |
| deidentified/（11 份＋SHA256SUMS.txt） | 去識別化副本 | Commit C |
| freeze/commit_A.tsv、commit_B.tsv、commit_C.tsv | 最終 Freeze 清單 | Commit C |
| freeze/sourcetree_*.txt、not_committed.tsv、freeze_checks.txt；freeze_try1/ | SourceTree 純路徑清單、不提交清單、檢查結果、第 1 次輸出 | 不提交（外部） |
| precheck/、final/ | 執行前／後的狀態及完整性 | 不提交（外部） |
| backup/、backup_addendum/ | 外部備份的 Manifest 及驗證紀錄副本 | 不提交（外部） |
| test_fix/ | 修改前後的檔案、diff、開發環境 Regression（run1、run2）、Mutation Test | 不提交（外部） |
| docs/ | 文件修改前後的檔案及 diff（含被移除的本機字串） | 不提交（外部，不可提交） |
| deid_review/ | 去識別化逐行檢查及人工審查 | 不提交（外部） |
| candidate_A*/、candidate_ABC*/ | 乾淨候選環境的 Regression（run1、run2） | 不提交（外部） |
| tools/ | C6-C2 工具 | 不提交（決策 2） |
| TOOL_ERRORS.txt | 工具錯誤紀錄 | 不提交（外部） |
| `reports/v2c/EVIDENCE_INDEX.md` | 證據索引（Git 與外部備份的對照、去識別化副本對照） | Commit C |
