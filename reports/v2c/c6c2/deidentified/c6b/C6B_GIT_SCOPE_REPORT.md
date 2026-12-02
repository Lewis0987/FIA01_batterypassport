> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c6b/C6B_GIT_SCOPE_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：16036 bytes，SHA256 `afa4bb0c1c1d532692c2305e88e2256041a2ffefc5869f138b14802b4d7dbdc8`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c6b.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 7 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C6-B — Git 提交範圍與證據分類報告

- 日期：2026-11-30
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、refs、Index、Config 都不變）
- 範圍：
  - 唯讀 Git 盤點、檔案分類、容量統計、SHA256 完整性、重複檔案分析、隱私審查。
  - 外部備份方案、Commit 分組建議、提交清單草案。
  - 新增 C6-B 證據。
- 未執行：
  - 任何 Git 寫入（add、commit、push、merge、reset、clean、分支切換、Tag）。
  - 修改 .gitignore、.gitattributes、Git Config。
  - 修改程式、測試、文件、產品資料；安裝套件；啟動 Server 或瀏覽器；重跑 Regression。
  - 搬移、刪除、壓縮、覆蓋任何證據；實際執行外部備份；C6-C。

## 1. 最新 Git 狀態（inventory/git_state.txt）

| 項目 | 結果 |
|---|---|
| Repository | <專案根目錄> |
| Branch／HEAD | feature/v2-demo @ cb1bcbc（V2-B Demo 結案 Commit） |
| refs | develop 11bcc2f、feature/v2-demo cb1bcbc、main 11bcc2f、tag v1.0-demo 54d6878（和 C4～C6-A 相同） |
| Index | 沒有暫存 |
| Local Git Config | 只有 core.* 的 6 個 key（值沒有寫入證據）；SHA256 和 C6-A 相同 |
| 已追蹤的修改 | 4 個：`.gitattributes`、`README.md`、`pytest.ini`、`requirements.txt`（都已驗收） |
| 未追蹤 | 3,750 個（盤點時）：labelgen 56、reports/v2c 3,541、reports/v2/data/final_post_commit 153 |
| 已忽略 | 3,349 個：.venv 3,252、`__pycache__`／*.pyc 83、output/ 14 |
| 目前 Repository 大小 | `.git` pack 35.31 MiB（964 個物件） |
| V1／V2-B／共用 QR Generator | `v1/`、`v2/`、`tools/` 在 git status 中沒有任何項目；受保護的 2,204 個檔案和 C6-A 相同 → **沒有非預期變更** |

**數量重新統計（依實際檔案清單，沒有直接沿用 C4 的 2,999）：**

| 項目 | 數量 |
|---|---|
| C4 盤點時 | 2,999 |
| C4 盤點後才寫入的 C4 證據 | ＋9（C4 最終為 237 個） |
| C5 證據 | ＋715 |
| C6-A 證據 | ＋25 |
| C6-B 盤點當下已存在的證據 | ＋5 |
| README.md 由未變更改為已修改 | ＋1 |
| **合計** | **3,754 個項目**（與 `inventory.tsv` 的行數相同，沒有重複計算） |

C6-A 修改的 6 份 labelgen/docs 原本就在未追蹤清單中，只是內容改變，數量不變。

## 2. 分類與建議（inventory/category_summary.tsv、inventory.tsv）

每個檔案都記錄在 `inventory.tsv`，欄位包括：相對路徑、Git 狀態、分類、大小、SHA256、本機資訊、重複群組、建議、原因。

| 分類 | 內容 | 檔案數 | 容量 | 建議 |
|---|---|---|---|---|
| A | 核心程式 `labelgen/__init__.py`、`labelgen/app/**` | 21 | 0.09 MiB | Git |
| B | Web 程式、HTML、CSS、JS `labelgen/web/**` | 9 | 0.10 MiB | Git |
| C | 測試 `labelgen/tests/**`（20），加上**測試依賴的 3 個證據檔**（見下方） | 23 | 0.21 MiB | Git |
| D | `requirements.txt`、`pytest.ini`、`.gitattributes` | 3 | <0.01 MiB | Git |
| E | `README.md`、`labelgen/docs/*.md` | 7 | 0.10 MiB | Git |
| F | 各階段報告、PLAN、ISSUE／FIX、追蹤表、已知限制（`.md`） | 25 | 0.25 MiB | Git（8 份含本機資訊，需要你決定） |
| G | 各階段 SHA256SUMS.txt、FILES.txt、其他 SHA256 清單 | 37 | 0.99 MiB | Git（外部證據的雜湊索引） |
| H | 代表樣本：C3-A 的 3 個 ZIP 與 3 個 5 頁 PDF、A／B／C 比較圖 4 張 | 10 | 2.06 MiB | Git（需要你決定） |
| K（工具） | 各階段驗收工具原始碼（py、mjs、ps1） | 107 | 0.83 MiB | Git 候選（需要你決定） |
| I | 大量 PNG／SVG／PDF／ZIP 輸出 | 396 | 53.79 MiB | 外部保存 |
| J | 瀏覽器截圖、下載檔、HTTP 紀錄、Server Log、渲染結果 | 2,299 | 200.51 MiB | 外部保存 |
| K（其餘） | Regression 原始輸出、檢查表、狀態快照 | 286 | 23.58 MiB | 外部保存 |
| L | 修正前備份、原始 NG／第一次執行、工具錯誤的嘗試、調查資料 | 378 | 20.05 MiB | 外部保存 |
| M | `reports/v2/data/final_post_commit/`（V2-B，結案時決定不提交） | 153 | 1.74 MiB | 外部保存 |

**合計**

| 項目 | 檔案數 | 容量 |
|---|---|---|
| 全部待處理項目 | 3,754 | 304.30 MiB |
| 建議納入 Git（A～H） | 135 | 3.80 MiB |
| Git 候選：工具 | 107 | 0.83 MiB |
| 建議外部保存 | 3,512 | 299.67 MiB |

各部分容量：

- 核心程式：0.09 MiB。
- Web：0.10 MiB。
- 測試：0.19 MiB，加上測試依賴共 0.21 MiB。
- 文件：0.10 MiB。
- 證據（reports/v2c）：302.1 MiB。

**重要發現：測試依賴證據檔。**

- `labelgen/tests/test_web_c3_n1.py` 會讀取 3 個證據檔（第 38、78、103 行）：
  - `reports/v2c/c3c/changed_files.tsv`
  - `reports/v2c/c3_runtime_fix/before/labelgen_web_templates_index.html.bin`
  - `reports/v2c/c3_runtime_fix/before/labelgen_web_i18n.py.bin`
- 如果不提交，從乾淨的 clone 跑測試時，N1 測試會失敗，Full 1475 也無法通過。所以把它們列為 C 類，**必須和測試一起提交**。
- 我用 grep 搜尋了 `labelgen/`、`v1/`、`v2/`、`tools/` 中的 `reports/`，其他程式和測試只會**排除** `reports/v2c/`，不會讀取。

**其他執行依賴：** 都已在 HEAD 中（`v2/app`、`v2/data/products.json`、`tools/gen_qr.py`），或是系統字型（Noto Sans TC，README 已說明）。沒有遺漏。

## 3. 完整提交清單與不提交清單

- **提交清單草案：** `inventory/commit_list_draft.tsv`，共 242 行（git 135＋git-candidate 107），每行有路徑、分類、大小、SHA256、本機資訊。這只是草案，沒有暫存任何檔案。
- **不提交清單：** `inventory/not_committed.tsv`，共 3,512 行，每行有原因和建議保存方式。
  - 一律**保留原位**，不刪除、不搬移。
  - 外部保存的複本放在 `<外部備份目錄>\V2C_final_…\`，每個階段一個 ZIP，保留原始相對路徑。
- **不提交的原因：**
  - I 類可以重新產生，雜湊已保存在 SHA256SUMS。
  - J 類數量和容量很大，又含本機細節。
  - K 類（其餘）是原始輸出，有雜湊索引即可。
  - L 類必須完整保留，但不適合進入 Git。
  - M 類是 V2-B 結案時的決定。

## 4. 外部備份方案（EXTERNAL_BACKUP_PLAN.md，只規劃）

- **範圍：** 完整的 `reports/v2c/**`（C0～C6-B，包括也會提交到 Git 的檔案）加上 `reports/v2/data/final_post_commit/**`，約 3,720 個檔案、約 307 MiB；壓縮後預估約 290 MiB。
- **結構：**
  - 每個階段一個 ZIP，保留原始相對路徑。
  - 另有 MANIFEST_SHA256.txt、ZIP_SHA256.txt、BACKUP_VERIFICATION.txt、RESTORE_VERIFICATION.txt。
  - 既有的 2 份備份 ZIP 不動。
- **驗證：**
  - 備份後：testzip；每個成員都等於該階段的 SHA256SUMS 和原位檔案；成員數相符；重新讀取 ZIP 的 sha256；確認來源和 Git 都沒有改變。
  - 還原：解壓縮到 repo 外，逐一和 SHA256SUMS 比對，並抽查關鍵證據。
- **Git 對應：** Git 中保留各階段的 SHA256SUMS.txt 和 FILES.txt；C6-C 建議新增 `reports/v2c/EVIDENCE_INDEX.md`，列出每個階段的外部 ZIP 名稱和 sha256。
- **三種保存層級要分開：**
  - 同一顆 SSD 上的外部目錄**不算**獨立媒體或異地備份。
  - 必須另外複製到獨立儲存媒體，並在該媒體上驗證。
  - Git 遠端只保存提交的部分（約 3.8～4.7 MiB），不能取代證據備份。

## 5. 隱私及敏感資訊審查（inventory/privacy_review.tsv、privacy_summary.txt）

掃描了全部 3,754 個檔案（ZIP 也解開掃描內部成員）。真實的值都沒有寫進報告。

| 類型 | 全部檔案 | 預計提交的檔案 | 判定 |
|---|---|---|---|
| **真實憑證**（private key、sk-、ghp_、github_pat、AKIA、xox、Bearer、Cookie、password=、api_key=） | 8 | 8 | **都不是真實憑證**：6 個是掃描工具中的偵測規則本身；1 個是路徑穿越測試的假值 `../../etc/passwd`；1 個是 C4 報告中描述掃描項目的文字。**沒有 STOP 事項** |
| 使用者的私人 email | 0 | 0 | OK |
| 電腦名稱 | 0 | 0 | OK |
| 其他 email 格式 | 32 | 0 | 都是二進位雜訊或範例網域 |
| Windows 使用者目錄（`<使用者目錄>`） | 164 | 1 | 一般本機路徑（含使用者名稱）。預計提交的是 C4 報告中描述隱私檢查的一句 |
| Windows 使用者名稱 | 168 | 3 | 一般本機資訊。預計提交的是 C4 報告和 2 個掃描工具 |
| Repository 絕對路徑 `<專案上層目錄>` | 199 | 14 | 一般本機路徑。路徑中含有可能是人名的資料夾名稱，需要你確認是否接受 |
| AppData／暫存路徑 | 161 | 0 | 一般本機路徑，只在外部保存的證據中 |
| 公司網域 `etica.tw` | 109 | 5 | 主要是 V1／V2 測試中已提交的假網址 `pp.etica.tw`（例如 `http://user:pass@pp.etica.tw` 是測試「拒絕含帳密 URL」的假值），以及 README 原有的範例。**需要你確認是否接受公司網域出現在 Repository 中**（HEAD 中已經有） |
| 私有 IP | 168 | 15 | 都是測試用的假 BASE_URL（192.168.0.10、192.168.1.10、192.168.100.200、10.0.0.1），沒有實際連線 |
| 預覽／批量識別碼（64 位 hex） | 19 | 0 | 每次 Server 啟動隨機產生的 HMAC 識別碼，重啟後就失效，不是憑證 |
| 印表機名稱（實體印表機、虛擬 PDF 印表機） | 10 | 3 | 本機印表機名稱。預計提交的是 PRINT.md（虛擬 PDF 印表機）、C3 Runtime 報告、工具。需要你確認 |
| 其他本機工具名稱（非 FIA01 程序、非 FIA01 程序、非 FIA01 服務） | 7 | 2 | 出現在 Port 檢查的程序清單中。預計提交的是 C5 報告和工具 |
| 截圖（PNG，無法以文字掃描） | 953 | 0 | 全部建議外部保存。內容是 localhost 頁面；C3 Runtime 的列印對話框截圖可能顯示印表機清單 |

- **與 C4 比較：** 含本機路徑或使用者名稱的檔案，從 222 個增加到 245 個。增加的部分來自 C5、C6-A、C6-B 的工具和報告。
- 含任何本機資訊的檔案共 257 個，其中 18 個在提交草案中，清單在 privacy_summary.txt。
- 原始證據都沒有被修改。如果要提交去識別化的版本，建議另外建立副本，例如 `*_public.md`，原檔不動。這需要另行授權。

## 6. 重複及大型檔案（inventory/duplicates.tsv、large_files.tsv）

- **重複內容：** 493 組、2,218 個檔案內容完全相同，額外副本共 **135.29 MiB**（C4 時約 91.3 MiB）。
  - 增加的原因：C5 在 Chrome／Edge 多次下載同一批 ZIP 和 PDF。這些都是 C3-A 樣本的相同內容，例如 C 版型 ZIP 有 14 份、B 版型 ZIP 有 14 份。
  - 相同內容分別屬於不同的驗收情境，例如不同瀏覽器、不同模式、不同階段，所以都保留，不刪除。
  - Git 中只提交 H 類的那一份 C3-A 樣本；外部 ZIP 保留全部副本。
- **大型檔案（≥1 MiB）：** 15 個，38.84 MiB，和 C4 相同。
  - 都是 C1-B 初版的 ASCIIHex PDF 樣本（600 DPI 的 8.63 MiB 一個，其餘 14 個各 2.16 MiB）。
  - 建議外部保存；它們已經在既有的 C1-B 外部備份 ZIP 中，C6-B 確認這個 ZIP 的 SHA256 相符。

## 7. Commit 分組建議（COMMIT_GROUPS.md，草案）

| 方案 | 內容 |
|---|---|
| **建議：3 個 Commit** | A：程式、測試、測試依賴的 3 個證據檔、設定（56 個檔案，約 0.41 MiB）<br>B：README 與 labelgen/docs（7 個，約 0.10 MiB）<br>C：報告、SHA256 清單、代表樣本，以及依決策加入的工具（72 個，約 3.3 MiB；含工具則為 179 個，約 4.1 MiB） |
| 替代：單一 Commit | 135 個（含工具則為 242 個）。版本點單純，和 V2-B 的做法一致，但 diff 很大、不容易審查 |

- 依賴關係：
  - `.gitattributes` 的規則必須和 `.bin` 測試依賴在同一個 Commit 或之前提交。
  - Commit A 本身應該能通過 1475 項測試；建議 C6-C 提交後用乾淨的 clone 實測。
- 兩種方案都**不**包含：V1／V2-B 的變更（本來就沒有）、外部保存的證據、`final_post_commit`、已忽略的檔案、未驗收的功能。
- 一律用明確的路徑清單加入，不用 `git add .`／`-A`。

## 8. 未提交檔案的管理（GITIGNORE_PROPOSAL.md，只提出）

- 建議 C6-C 先用「方案 0」：不修改任何規則，只用明確的路徑清單，提交前核對 `git diff --cached --stat`。
- 也列出了 `.git/info/exclude`（只在本機）和 `.gitignore`（版本管理）兩種方案的建議規則、影響範圍，以及可能誤忽略的必要檔案：
  - 新增的測試依賴。
  - 新階段的樣本。
  - 階段子目錄中的 .md 檔。
- 已提交的檔案不受 ignore 規則影響。

## 9. C6-B 本身的證據

| 檔案 | 建議 |
|---|---|
| C6B_GIT_SCOPE_REPORT.md、COMMIT_GROUPS.md、EXTERNAL_BACKUP_PLAN.md、GITIGNORE_PROPOSAL.md、SHA256SUMS.txt、FILES.txt | Git（F／G 類） |
| tools/c6b_inventory.py、c6b_state.py、c0_state.py | Git 候選（和其他工具一起決定；c6b_inventory.py 含偵測規則文字） |
| inventory/inventory.tsv、privacy_review.tsv、commit_list_draft.tsv、not_committed.tsv、duplicates.tsv、large_files.tsv、category_summary.tsv、privacy_summary.txt、git_state.txt | 外部保存（大型 TSV）；category_summary.tsv、privacy_summary.txt、git_state.txt 較小，可以依需要列入 Git |
| state_before.json、integrity_before.txt、state_after.json、integrity_after.txt | 外部保存（K 類） |

C6-B 證據也會納入最終提交範圍確認，不直接假定全部提交。

## 10. 完整性驗證

- **修改前**（integrity_before.txt）：相對 C6-A 39 項全部 OK。
- **修改後**（integrity_after.txt）：39 項全部 OK：HEAD cb1bcbc、分支、refs、Index、Config 不變；已追蹤的修改仍是那 4 個檔案；受保護檔案 2,204 個（含 README.md）不變；requirements、pytest.ini、.gitattributes、.gitignore、產品資料、gen_qr 不變；labelgen 56 個檔案不變；pip freeze 不變；新的 status 項目只有 C6-A 自己的證據和 reports/v2c/c6b/。
- **雜湊：** `inventory.tsv` 中每個檔案的 SHA256，都是盤點時直接讀取原檔計算的。
- **證據：** 各階段 SHA256SUMS 完整性：C0～C6-A 共 15 組全部相符。
- **外部備份：** 2 個 ZIP 的 SHA256 相符，備份資料夾仍是原本的 8 個檔案。

## 11. 已知限制及 Demo 定位（維持原判）

| 項目 | 狀態 |
|---|---|
| 實體印表機列印 | PENDING |
| 手機掃描實體標籤 | PENDING |
| 真實 60 秒逾時 | NOT TESTED |
| 記憶體峰值 | NOT TESTED |
| Runtime 下載中途失敗 | 以模擬回應驗證 |
| Ctrl+P 實際按鍵 | 以等效方式驗證 |
| O2 中文詳細技術錯誤翻譯 | DEFERRED |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION |
| 五份來源不明 PDF | 不納入正式驗收 |
| V1／V2 favicon 404 | 既有行為 |
| D21 requirements-dev.txt 重複列出 Pillow | DEFERRED／NON-BLOCKING |

正式產品資訊、圖片、URL、標籤規格及部署都待後續確認。本版本結案不代表正式量產驗收完成。

## 12. 需要你確認的決策

1. Commit 分組：3 個 Commit（建議），或單一 Commit。
2. K 類驗收工具（107 個，0.83 MiB）是否提交。
3. H 類代表樣本（10 個，2.06 MiB）是否提交。
4. 含本機資訊的報告和文件（F 類 8 份、E 類 2 份）：原樣提交、提交另建的去識別化副本，或只外部保存。
5. 公司網域 `etica.tw`（V1／V2 測試假值，HEAD 中已經有）和印表機名稱（實體印表機／虛擬 PDF 印表機）出現在 Repository 中是否可以接受。
6. 外部備份：目錄名稱；每個階段一個 ZIP（建議）；獨立儲存媒體的種類和位置；執行時機（建議在 C6-C 提交前）。
7. 未提交檔案的管理：方案 0（建議）、`.git/info/exclude`，或 `.gitignore`。
8. C6-B 本身證據的提交範圍（第 9 節）。
9. Commit Message（C6-C 開始前確認）。
