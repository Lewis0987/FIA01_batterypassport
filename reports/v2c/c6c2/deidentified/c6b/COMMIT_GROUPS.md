> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c6b/COMMIT_GROUPS.md` 的去識別化副本，不是原始證據。
> 原檔：4954 bytes，SHA256 `a6370064f5ee386ef36015bd0faf36ffaed4b0c848bf2038237574ea46f0f4ae`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c6b.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# C6-B Commit 分組建議（草案，未執行 git add／commit）

依據：`inventory/commit_list_draft.tsv`。全部使用**明確的路徑清單**加入，不使用 `git add .`／`git add -A`。
下表的檔案數與容量依 C6-B inventory 實際統計；C6-B 本身的報告是否加入見第 4 節。

## 1. 建議方案：3 個 Commit

| Commit | 內容 | 檔案數 | 容量 |
|---|---|---|---|
| **A：V2-C Label Generator 程式、測試與必要設定** | A 核心 `labelgen/__init__.py`、`labelgen/app/**`（21）；B Web `labelgen/web/**`（9）；C 測試 `labelgen/tests/**`（20）；C 測試依賴（3，見下方）；D 設定 `requirements.txt`、`pytest.ini`、`.gitattributes`（3） | 56 | 約 0.41 MiB |
| **B：文件同步與操作說明** | E `README.md`、`labelgen/docs/*.md`（6） | 7 | 約 0.10 MiB |
| **C：驗收報告、證據索引與代表樣本** | F 各階段報告（25）、G SHA256SUMS／FILES／SHA256 清單（37）、H 代表樣本（10）；另依決策加入：K 驗收工具原始碼（107）、C6-B 報告、EVIDENCE_INDEX.md | 72（不含工具）／179（含工具） | 約 3.3 MiB／約 4.1 MiB |

**Commit A 的依賴說明（不可拆開）：**

- `labelgen/tests/test_web_c3_n1.py` 會讀取 3 個證據檔，必須和測試一起提交，否則從乾淨的 clone 跑測試時，N1 測試會失敗：
  - `reports/v2c/c3c/changed_files.tsv`
  - `reports/v2c/c3_runtime_fix/before/labelgen_web_templates_index.html.bin`
  - `reports/v2c/c3_runtime_fix/before/labelgen_web_i18n.py.bin`
- `.gitattributes` 的 `reports/v2c/** -text !eol` 必須在同一個 Commit 或之前提交，上述 `.bin` 檔的原始 bytes 才會被保留。`labelgen/** text=auto eol=lf` 也在同一個 Commit。
- `requirements.txt` 新增的 pillow 是 labelgen 執行所需；`pytest.ini` 的 `labelgen/tests` 讓完整測試包含 904 項。
- 程式執行還依賴以下項目，它們都已在 HEAD 中，不在本次提交範圍：
  - `v2/app/*`（唯讀 import）、`v2/data/products.json`、`tools/gen_qr.py`。
  - Windows 系統字型 Noto Sans TC（不在 Repository 中，README 已說明）。
- Commit A 單獨 checkout 時，應該可以通過 V1 199、V2 372、Labelgen 904、Full 1475。建議在 C6-C 提交後的驗證中，用乾淨的 clone 實測。

**Commit B：** 只有文件，不影響執行。README 中描述的驗收證據路徑，在 Commit C 之後才會有對應的報告與清單。

**Commit C：** 只有文字和少量樣本。

- 外部保存的檔案不在 Git 中，由 SHA256SUMS.txt 和 EVIDENCE_INDEX.md 對應到外部備份。
- 不包含 `reports/v2/data/final_post_commit/`（V2-B 結案時已決定不提交）。

**優點：**

- 程式、文件、證據分開，容易審查。
- Commit A 本身就是可執行、可測試的版本。

**缺點：**

- 需要維護 3 份路徑清單。
- Commit A 到 C 之間，README 引用的部分報告還不存在（只是短暫的中間狀態）。

## 2. 替代方案：單一 Commit

- 內容：上面 A＋B＋C 全部，共 135 個檔案（含工具則為 242 個）。
- **優點：** 只有一個版本點，不會有中間狀態；回溯和 Post-Commit 驗證比較單純；和 V2-B（cb1bcbc，一個 Commit）的做法一致。
- **缺點：** 一次 diff 很大，程式和證據混在一起，審查不易；日後要回退文件或證據時，無法單獨處理。

## 3. 不混入的內容（兩種方案都一樣）

- V1／V2-B 程式與資料：C6-B 確認沒有任何非預期變更（`v1/`、`v2/`、`tools/` 在 git status 中沒有項目）。
- 外部保存的證據（I、J、K 非工具、L、M）：共 3,512 個檔案，約 299.7 MiB。
- 含本機資訊、尚未確認的檔案：見隱私審查。F 類有 8 份、E 類有 2 份含本機路徑或名稱，需要你決定（第 4 節）。
- 已忽略的檔案：`.venv/`、`__pycache__/`、`output/`。
- 未驗收的功能：無。全部程式都是已驗收的 C0～C5 版本，C6-A 只改了文件。

## 4. 需要你決定的事項

1. 3 個 Commit（建議）或單一 Commit。
2. K 類驗收工具原始碼（107 個，約 0.83 MiB）是否提交。提交可以保留重現驗收的能力，但其中 8 個含本機路徑（`<專案上層目錄>` 或使用者名稱的偵測字樣），另有 7 個含掃描規則文字或測試假值（不是真實憑證）。
3. H 類代表樣本（10 個，約 2.06 MiB）是否提交：C3-A 的 3 個 ZIP 和 3 個 5 頁 PDF、4 張 A／B／C 比較圖。
4. 含本機資訊的報告（F 類 8 份、E 類 2 份）的處理方式：
   - 原樣提交；
   - 提交另外建立的去識別化副本（原始檔不改，副本另外命名）；
   - 改為只外部保存。
5. C6-B 本身的證據：建議只提交 `C6B_GIT_SCOPE_REPORT.md`、本檔、外部備份方案、.gitignore 建議和 SHA256SUMS；大型 TSV（例如 inventory.tsv）外部保存。
6. Commit Message（C6-C 開始前由你確認）。
