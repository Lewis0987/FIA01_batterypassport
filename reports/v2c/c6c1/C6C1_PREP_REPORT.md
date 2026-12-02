# FIA01 V2-C C6-C1 — 最終提交準備報告

- 日期：2026-12-01
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、refs、Index、Config 都不變）
- 範圍：依使用者確認的 C6-B 九項決策，做唯讀的提交準備，並產生 Commit A／B／C 的完整清單、不提交清單、去識別化預覽和外部備份範圍。
- 未執行：
  - 任何 Git 寫入；外部備份；建立去識別化副本；修改文件、程式、測試或資料。
  - 啟動 Server 或瀏覽器；安裝套件；V3 開發。
- 本報告不寫入任何本機絕對路徑、使用者名稱或印表機名稱。路徑一律以 `<專案根目錄>`、`<外部備份目錄>` 表示。

## 1. 前置檢查（precheck/、integrity_before.txt）

- 相對 C6-B 共 40 項，全部 OK：Git、受保護檔案、labelgen、設定與資料、套件，以及 C0～C6-B 共 16 組證據和外部備份都相符。
- **記錄事項：** 8001、8002 有 Python 程序在監聽。它們在 2026-11-30 17:43 啟動，不是本 session 啟動的；C5 的 Server 已在 2026-11-30 全部停止。
  - 本次授權沒有 Port 相關的 STOP 條件，本階段也只做唯讀盤點、不使用 Server，所以沒有停止或操作這些程序。
  - 修改前和修改後的完整性比對都確認，沒有任何檔案被改變。詳見 precheck/ports_processes.txt。

## 2. 最新檔案清單（plan/*.tsv）

| 項目 | 數量 |
|---|---|
| `git status -uall` 項目（產生清單時） | 3,777 |
| 組成：C6-B 盤點時的 3,754 | ＋C6-B 最終新增的 17 個證據 |
| 組成：C6-C1 當時已存在的檔案 | ＋6 個（工具 3 個、state_before、integrity_before、ports 紀錄） |
| Commit A | 56（0.41 MiB） |
| Commit B | 7（0.10 MiB；其中 2 份需要先核准修改，見第 5 節） |
| Commit C 現有檔案 | 66（3.17 MiB） |
| Commit C 待建立的檔案 | 23 筆：C6-C1 摘要 6 筆＋C6-C2／C3 的索引與報告 6 筆＋去識別化副本 11 筆 |
| 不提交（保留原位，外部備份） | 3,648（304.86 MiB），加上 C6-C1 自己的非提交檔案 |

- 檢查結果（plan/plan_checks.txt）：
  - 三組清單沒有重疊。
  - 每個項目都剛好落在 A／B／C／不提交其中一處：56＋7＋66＋3,648＝3,777。
  - `v1/`、`v2/`、`tools/` 沒有任何項目，所以沒有非預期的 V1／V2-B 變更。
  - labelgen 的 56 個檔案全部都在 A 或 B 中。
- 換行與屬性：
  - A／B 的文字檔都是 LF，適用規則是 `labelgen/** text=auto eol=lf`、`requirements*.txt text eol=lf`。
  - C 和 3 個測試依賴都在 `reports/v2c/** -text` 底下。
  - 所以提交時 bytes 不會被轉換。

## 3. Commit A：產品程式、測試、必要測試依賴及專案設定（plan/commit_A.tsv，56 個檔案，含每個檔案的 SHA256）

| 群組 | 檔案 |
|---|---|
| 核心 | `labelgen/__init__.py`、`labelgen/app/` 20 個檔案 |
| Web | `labelgen/web/` 9 個檔案（app.py、service.py、models.py、i18n.py、`__init__.py`、`__main__.py`、templates/index.html、static/app.js、static/app.css） |
| 測試 | `labelgen/tests/` 20 個檔案（17 個 test_*.py，加上 `__init__.py`、conftest.py、output_check.py） |
| 測試依賴 | 3 個證據檔（見下表） |
| 設定 | `requirements.txt`、`pytest.ini`、`.gitattributes` |

**必要的測試依賴（內容不修改，也不含本機資訊）：**

| 檔案 | bytes | SHA256 | 測試中的引用位置 |
|---|---|---|---|
| `reports/v2c/c3c/changed_files.tsv` | 1,428 | `866ed9f9e5058e4137584f2142f940fd08e20aeb4fd24c93df26142692cf47ba` | `labelgen/tests/test_web_c3_n1.py:38`（`accepted_sha()`，被第 90 行 `test_print_code_css_api_unchanged` 使用） |
| `reports/v2c/c3_runtime_fix/before/labelgen_web_templates_index.html.bin` | 10,111 | `fdb507383edd9b17bbc1e695c79d926d1085548f8a1389d472ad6d9768f824d9` | `labelgen/tests/test_web_c3_n1.py:78`（`test_no_new_ids_styles_scripts_or_resources`） |
| `reports/v2c/c3_runtime_fix/before/labelgen_web_i18n.py.bin` | 15,524 | `75e1f3f6be87be68e8b3a9c396686973528d2f39f922aba76f03c6b5142528e4` | `labelgen/tests/test_web_c3_n1.py:103`（`test_existing_print_strings_unchanged`） |

## 4. 全部測試的檔案依賴（重新檢查）

用靜態掃描檢查 `labelgen/tests`、`v1/tests`、`v2/tests` 中所有 Repository 路徑字串，以及 `ROOT /…`、`Path(__file__)` 的用法：

| 依賴 | 結果 |
|---|---|
| `reports/` 下的檔案 | 只有上表 3 個，都列在 Commit A。其他測試只會**排除** `reports/v2c/`，不會讀取 |
| `v1/data`、`v2/data`、`v2/docs/DATA_FORMAT.md`、`tools/gen_qr.py`、`labelgen/**` | 已追蹤，或在 Commit A 中 |
| 驗收工具（reports/v2c/*/tools） | 產品程式和測試都沒有引用，所以依決策 2 不提交 |
| 文件（README、labelgen/docs） | 測試不讀取（只有說明文字提到 PRINT.md），修改文件不影響測試 |
| **`output/qr/`（新發現，需要決定）** | `labelgen/tests/test_isolation.py:29` 的 `test_no_writes_to_data_qr_output_or_evidence` 會先斷言 `output/qr/` 底下有檔案存在，用來確認產生標籤時沒有寫入這些位置。但 `output/` 被 `.gitignore` 排除（V1 時期的決定），Git 中沒有這些檔案（本機 `output/qr` 有 14 個 V1 QR 檔）。**因此在只含提交內容的乾淨環境中，這個測試會失敗**（Full 會是 1474／1475）。這是 C0 時就存在的設計，不是 C6 造成的 |
| 系統字型 Noto Sans TC | 測試需要（conftest.py 沒有找到字型時會直接失敗）。乾淨環境必須在同一台電腦或安裝了相同字型的環境中執行 |

## 5. 含本機資訊的檔案及處理方案（plan/local_info_files.tsv）

C6-B 提交草案中有 18 個檔案含本機資訊；C6-B 最終新增的 3 份文件也有，總共 21 個。

| # | 檔案 | 類型 | 內容分類 | 處理 |
|---|---|---|---|---|
| 1 | README.md | 技術文件 | repo 絕對路徑 1 處（安裝方式的 `cd` 指令，HEAD 中原本就有） | **建議修改文件**（需核准）：第 114 行 `cd <repo 絕對路徑>` → `cd <專案根目錄>` |
| 2 | labelgen/docs/PRINT.md | 技術文件 | 印表機產品名稱 1 處 | **建議修改文件**（需核准）：第 35 行「實測對象為虛擬印表機 <產品名稱>」→「實測對象為虛擬 PDF 印表機」 |
| 3 | reports/v2c/c1b_optimization/C1B_PDF_OPTIMIZATION_REPORT.md | 階段報告 | 外部備份路徑 1 處 | 去識別化副本 |
| 4 | reports/v2c/c2/C2_REPORT.md | 階段報告 | repo 絕對路徑 1 處 | 去識別化副本 |
| 5 | reports/v2c/c2_runtime/C2_RUNTIME_REPORT.md | 階段報告 | repo 絕對路徑 1 處 | 去識別化副本 |
| 6 | reports/v2c/c2_runtime_fix/C2_FIX_REPORT.md | 階段報告 | repo 絕對路徑 1 處 | 去識別化副本 |
| 7 | reports/v2c/c3_runtime/C3_RUNTIME_REPORT.md | 階段報告 | 印表機名稱 2 處 | 去識別化副本 |
| 8 | reports/v2c/c4/C4_FINAL_REGRESSION_REPORT.md | 階段報告 | repo 路徑、外部備份路徑、使用者目錄、使用者名稱，共 3 行 | 去識別化副本 |
| 9 | reports/v2c/c5/C5_INTEGRATION_REPORT.md | 階段報告 | 其他本機工具或服務名稱 1 行 | 去識別化副本 |
| 10 | reports/v2c/c6a/C6A_DOCUMENTATION_REPORT.md | 階段報告 | repo 絕對路徑 1 處（描述性文字） | 去識別化副本 |
| 11 | reports/v2c/c4/tools/c4_git_inventory.py | 驗收工具 | 使用者名稱（偵測規則字樣） | 不提交（決策 2）；原檔不動，外部備份 |
| 12 | reports/v2c/c4/tools/c4_history.py | 驗收工具 | 外部備份路徑、repo 路徑 | 同上 |
| 13 | reports/v2c/c4/tools/c4_precheck.py | 驗收工具 | repo 路徑 | 同上 |
| 14 | reports/v2c/c5/tools/c5_state.py | 驗收工具 | repo 路徑、外部備份路徑 | 同上 |
| 15 | reports/v2c/c6a/tools/c6a_docs_check.py | 驗收工具 | 使用者名稱、repo 路徑（偵測規則字樣） | 同上 |
| 16 | reports/v2c/c6a/tools/c6a_state.py | 驗收工具 | repo 路徑、外部備份路徑 | 同上 |
| 17 | reports/v2c/c6b/tools/c6b_inventory.py | 驗收工具 | 印表機、其他工具名稱（偵測規則字樣）、路徑 | 同上 |
| 18 | reports/v2c/c6b/tools/c6b_state.py | 驗收工具 | repo 路徑、外部備份路徑 | 同上 |
| 19 | reports/v2c/c6b/C6B_GIT_SCOPE_REPORT.md（C6-B 新增） | 階段報告 | repo 路徑、外部備份路徑、使用者目錄的描述、印表機名稱、其他工具名稱，共 7 行 | 去識別化副本 |
| 20 | reports/v2c/c6b/COMMIT_GROUPS.md（C6-B 新增） | 階段報告 | repo 上層路徑 1 處（描述性文字） | 去識別化副本 |
| 21 | reports/v2c/c6b/EXTERNAL_BACKUP_PLAN.md（C6-B 新增） | 階段報告 | 外部備份路徑 2 處 | 去識別化副本 |

- **測試依賴：** 3 個檔案都不含本機資訊，不需要也不會去識別化。
- **SHA256 清單和代表樣本：** 都不含本機資訊。
- **公司網域 `etica.tw`：** 依決策 5 維持原樣。它在 HEAD 既有的 V1／V2 測試假網址中；新報告中出現的地方，都只是在引用這個測試假值，沒有新的公司內部資訊。

### 去識別化的規則與預計修改內容

- 逐行的「原始內容 → 修改後內容」列在 `plan/deid_plan_detail.tsv`。這份檔案含原始的本機字串，所以**只外部保存，不提交**。
- 替換規則只替換以下字樣，不改變任何測試數字、驗收結果、原始 NG 或歷史判定：

| 原始內容（類型） | 替換為 |
|---|---|
| 外部備份目錄的絕對路徑 | `<外部備份目錄>` |
| Repository 的絕對路徑 | `<專案根目錄>` |
| Repository 上層目錄的絕對路徑 | `<專案上層目錄>` |
| Windows 使用者目錄 | `<使用者目錄>` |
| Windows 使用者名稱 | `<使用者>` |
| 虛擬 PDF 印表機的產品名稱（含「虛擬印表機 + 名稱」片語） | `虛擬 PDF 印表機` |
| 實體印表機的品牌與型號 | `實體印表機` |
| 其他本機工具名稱（聊天工具、程式執行環境） | `非 FIA01 程序` |
| 本機服務管理程式（含「… 服務」片語） | `非 FIA01 服務` |

- 預覽中的修改例子（實際替換結果）：
  - C4 報告第 37 行：`Repository：<專案根目錄>`。
  - C3 Runtime 報告第 66 行：「目的地『系統印表機』（預設 虛擬 PDF 印表機）」。
  - C5 報告第 23 行：「與 FIA01 無關的程序（非 FIA01 服務 python 46216、非 FIA01 程序 node 19060）沒有被停止或修改」。
- 副本位置：`reports/v2c/c6c2/deidentified/<原階段>/<原檔名>`。
  - 原檔留在原位，不提交；副本的 SHA256 另外記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`，不沿用原始證據的 SHA256。
  - 每份副本開頭會加一行說明，例如「本檔為 …原檔的去識別化副本；原檔完整保存在外部備份」。
- 各階段在 Git 中的 SHA256SUMS.txt 仍然列出**原始**報告的雜湊。EVIDENCE_INDEX.md 會說明副本和原檔的對應關係，原檔要從外部備份取得。

## 6. Commit B：README 及技術文件（plan/commit_B.tsv）

| 檔案 | SHA256（目前） | 說明 |
|---|---|---|
| README.md | 見 commit_B.tsv | 需要核准第 5 節 #1 的修改；修改後 SHA256 會改變，在 C6-C2 Freeze 時重新記錄 |
| labelgen/docs/DESIGN.md、RENDERING.md、TEMPLATES_AC.md、WEB.md、BATCH.md | 見 commit_B.tsv | 原樣提交（C6-A 已驗收） |
| labelgen/docs/PRINT.md | 見 commit_B.tsv | 需要核准第 5 節 #2 的修改 |

## 7. Commit C：驗收報告、SHA256 索引、代表樣本及結案紀錄（plan/commit_C.tsv，89 筆）

| 內容 | 數量 | 說明 |
|---|---|---|
| 不含本機資訊的階段報告，原樣提交 | 17 | C0、C1-AC、C1-B、C3-A（含 PLAN）、C3-B（含 PLAN、FIX_REPORT、ISSUE）、C3-C（含 PLAN）、C2 Runtime Fix PLAN、C3 Runtime Fix（含 PLAN）、C4 docs_consistency、C6-A DOC_TRACKING、KNOWN_LIMITATIONS |
| SHA256 索引 | 39 | 各階段的 SHA256SUMS.txt、FILES.txt，以及其他 SHA256 清單（C0～C6-B） |
| 代表樣本 | 10 | C3-A 的 3 個 ZIP 和 3 個 5 頁 PDF、A／B／C 比較圖 4 張 |
| C6-C1 摘要 | 6 | 本報告、plan/commit_A／B／C.tsv、SHA256SUMS.txt、FILES.txt |
| 去識別化副本（C6-C2 建立） | 11 | 第 5 節 #3～#10、#19～#21 |
| C6-C2／C3 的索引與報告（待建立） | 6 | EVIDENCE_INDEX.md、deidentified/SHA256SUMS.txt、C6-C2 報告及其 SHA256SUMS、C6-C3 結案報告及其 SHA256SUMS |

- **不提交：**
  - C6-B 的 GITIGNORE_PROPOSAL.md、inventory 下的 TSV、工具。
  - C6-C1 的 local_info_files.tsv、deid_plan_detail.tsv、not_committed.tsv、samples_review.tsv、backup_scope.tsv、plan_checks.txt、狀態檔、工具。
  - 這些都放在外部備份。
- **代表樣本審查（plan/samples_review.tsv，13 項全部 OK）：**
  - 3 個 ZIP 的 manifest 都有 `DEMO - NOT FOR PRODUCTION`，產品都是 Demo／Mock 資料，BASE_URL 只有 `http://localhost:8001`。
  - 10 個檔案（含 ZIP 內所有成員）都沒有本機路徑、使用者名稱、印表機名稱或 email。
  - 內容就是 C3-A 已驗收的 Demo 標籤，沒有正式產品資訊。
- **讓使用者清楚知道不是所有證據都在 Git 中：** EVIDENCE_INDEX.md 會在開頭寫明：
  - 「本 Repository 只包含程式、測試、文件、主要報告、SHA256 索引和代表樣本。」
  - 「其餘約 3,650 個證據檔（約 305 MiB）只保存在外部備份 `<外部備份目錄>\FIA01_V2C_Demo_Final_cb1bcbc_<時間>\`，目前只有本機同一顆 SSD；獨立媒體 PENDING。」
  - 並列出每個階段的 ZIP 名稱、sha256、成員數，以及取得與驗證的方法。

## 8. 外部備份的確切範圍（plan/backup_scope.tsv；C6-C2 才執行）

- **目錄：** `<外部備份目錄>\FIA01_V2C_Demo_Final_cb1bcbc_<實際備份時間 yyyymmdd-HHMM>\`。新的子目錄，既有的 8 個檔案不動。
- **ZIP 檔：** 每個階段一個，共 18 個：
  - `FIA01_V2C_c0.zip` … `FIA01_V2C_c6c1.zip`
  - `FIA01_V2C_c6c2.zip`（備份當下已存在的 C6-C2 檔案）
  - `FIA01_V2B_final_post_commit.zip`
- **附帶檔案：** `MANIFEST_SHA256.txt`、`ZIP_SHA256.txt`、`BACKUP_VERIFICATION.txt`、`RESTORE_VERIFICATION.txt`。
- **目前容量：** reports/v2c 全部，加上 final_post_commit，共 3,717 個檔案、約 309 MiB，大部分是已經壓縮過的 PNG／PDF／ZIP。C6-C1 和 C6-C2 的檔案會在備份時加入。
- **C6-C3 的結案證據：** 提交後另外建立 `FIA01_V2C_c6c3.zip` 和 `MANIFEST_SHA256_C6C3_addendum.txt`，放在同一個目錄，不覆蓋既有的 Manifest。
- **驗證項目：** 檔案數量、原始大小、SHA256（同時比對原位檔案與各階段的 SHA256SUMS）、`testzip`、解壓縮後的相對路徑、完整還原後逐檔比對 SHA256。
- **保存層級：** 這份備份只算本機保存。獨立儲存媒體維持 **PENDING**，不會自行選擇其他磁碟或上傳雲端。

## 9. 最終提交檔案數量及容量（預估）

| Commit | 檔案數 | 容量 |
|---|---|---|
| A | 56 | 0.41 MiB |
| B | 7 | 約 0.10 MiB |
| C | 89 | 約 3.4 MiB（現有 3.17 MiB，加上副本、C6-C1 摘要和 C6-C2／C3 報告，實際值在 Freeze 時確定） |
| **合計** | **152** | **約 3.9 MiB** |

## 10. 需要你確認的事項

1. **`output/qr` 測試依賴（第 4 節）：** Commit A 在乾淨環境中，`test_isolation.py` 需要 `output/qr/` 存在。可選方案：
   - **a（建議）：** 不修改測試，也不提交 output/。在 C6-C2 的候選環境和 C6-C3 的乾淨 clone 中，把本機既有的 `output/qr`（14 個 V1 QR 檔）複製進去，作為環境前提，並在結案報告中寫明。
   - **b：** 用 `git add -f` 提交 `output/qr`。這會改變 V1 時期「output 不納入版本管理」的決定，不建議。
   - **c：** 修改測試，改成 `output/qr` 不存在時跳過該斷言。這會修改已驗收的測試，需要另外授權，不建議在本次結案時處理。
2. **Commit B 的兩處文件修改**（README 第 114 行、PRINT.md 第 35 行）是否核准，以及在 C6-C2 執行。不核准的話，就原樣提交這兩個檔案。
3. **11 份去識別化副本**的位置、檔頭說明和替換規則（第 5 節）是否核准。
4. Commit C 的組成（第 7 節）是否核准，包括 C6-C1 摘要的 6 筆。
5. 外部備份的目錄名稱格式、每個階段一個 ZIP，以及 C6-C3 補充 ZIP 的做法（第 8 節）。

## 11. 建議執行順序

**C6-C2（需要授權）**

1. 前置完整性檢查。
2. 建立外部備份（C0～C6-C1、C6-C2 當下的檔案、V2-B final_post_commit）→ 備份驗證 → 解壓縮到 repo 外，逐檔比對 SHA256。
3. 依核准的規則建立 11 份去識別化副本及其 SHA256SUMS；若核准，修改 README 和 PRINT.md 的那兩行。
4. 建立 `reports/v2c/EVIDENCE_INDEX.md`，列出外部 ZIP 的名稱和 sha256。
5. Freeze：重新產生 A／B／C 的最終清單和 SHA256，並和本報告比對差異。
6. 建立乾淨的候選環境：用唯讀的 `git archive HEAD` 匯出到 repo 外的暫存目錄，再加入 Commit A／B 的檔案，以及第 10 節第 1 點決定的 `output/qr`。在那裡執行 V1 199、V2 372、Labelgen 904、Full 1475、Unraisable 嚴格模式 1475、pip check。缺少依賴時就 STOP，不修改測試。

**C6-C3（需要授權）**

1. 依清單逐組 `git add -- <檔案…>`。
2. 每組都核對 `git diff --cached` 的檔案數和 SHA256。
3. 依序 Commit A → B → C（使用核准的 Commit Message，不加 Co-Authored-By）。
4. 提交後確認 parent、HEAD 和各 Commit 的內容。
5. 用乾淨的 clone（加上已決定的 `output/qr` 前提）執行完整 Regression。
6. 完成結案報告，並建立 C6-C3 的補充備份。

## 12. 已知限制（維持原判）

| 項目 | 狀態 |
|---|---|
| 實體印表機列印 | PENDING |
| 手機掃描實體標籤 | PENDING |
| 真實 60 秒逾時 | NOT TESTED |
| 記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| Ctrl+P 實際按鍵 | 以等效方式驗證 |
| O2 中文詳細錯誤翻譯 | DEFERRED |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION |
| 五份來源不明 PDF | 不納入正式驗收 |
| V1／V2 favicon 404 | 既有行為 |
| D21 Pillow 重複項目 | DEFERRED／NON-BLOCKING |
| 乾淨環境的 Full Regression 需要 `output/qr` 和系統字型 | 本次新發現，待決定（第 10 節第 1 點） |

- 正式產品資料、URL、標籤規格、正式部署及 V3 開發，都留待後續需求確認；V3 維持 HOLD。
- V2-C Demo 結案不代表正式量產驗收完成。

## 13. 證據清單

| 路徑 | 內容 | 建議 |
|---|---|---|
| C6C1_PREP_REPORT.md | 本報告 | Commit C |
| plan/commit_A.tsv、commit_B.tsv、commit_C.tsv | 三組提交清單（路徑、大小、SHA256、處理方式） | Commit C |
| SHA256SUMS.txt、FILES.txt | 本目錄的索引 | Commit C |
| plan/not_committed.tsv | 不提交清單及保存方式 | 外部 |
| plan/local_info_files.tsv | 含本機資訊的 21 個檔案及處理方式 | 外部 |
| plan/deid_plan_detail.tsv | 逐行的去識別化前後內容（含原始本機字串） | 外部（不可提交） |
| plan/samples_review.tsv、backup_scope.tsv、plan_checks.txt | 樣本審查、備份範圍、檢查結果 | 外部 |
| precheck/ports_processes.txt、state_before.json、integrity_before.txt、state_after.json、integrity_after.txt | 狀態與完整性 | 外部 |
| tools/c6c1_plan.py、c6c1_state.py、c0_state.py | 工具 | 外部（決策 2） |
