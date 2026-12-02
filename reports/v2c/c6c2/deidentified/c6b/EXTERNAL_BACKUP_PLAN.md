> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c6b/EXTERNAL_BACKUP_PLAN.md` 的去識別化副本，不是原始證據。
> 原檔：6280 bytes，SHA256 `d0fe695f02137d05b2afed8c0bed349373beaee5fc3f3965fa21f331a5bd5378`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c6b.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 2 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# C6-B 外部備份方案（只規劃，未建立、未搬移、未壓縮、未刪除）

## 1. 原則

- 原始證據**留在原位**，不刪除、不搬移、不改寫。外部備份是**複本**。
- 備份範圍是**完整**的 `reports/v2c/**`（C0～C6-B，包括也會提交到 Git 的報告和 SHA256 清單），加上 V2-B 的 `reports/v2/data/final_post_commit/**`。這樣外部備份本身就是完整、自足的歷史紀錄，不必依賴 Git。
- 每個檔案保留原始的 Repository 相對路徑。
- 既有備份（V2-A 70 個 CRLF 原檔 ZIP、C1-B 原始樣本 ZIP）維持不變，新備份不覆蓋同名檔案。
- 只使用 Python 標準函式庫（zipfile、hashlib），不安裝套件。

## 2. 建議目錄結構

```text
<外部備份目錄>\                 （既有；現有 8 個檔案不動）
└── V2C_final_HEAD-cb1bcbc_<yyyymmdd>\                新子目錄，不覆蓋既有檔案
    ├── FIA01_V2C_c0.zip                              每個階段一個 ZIP，共 16 個（c0 … c6b）
    ├── FIA01_V2C_c1b.zip
    ├── …
    ├── FIA01_V2C_c6b.zip
    ├── FIA01_V2B_final_post_commit.zip               V2-B Post-Commit 驗證（153 個檔案）
    ├── MANIFEST_SHA256.txt                           每個成員：sha256、bytes、Repository 相對路徑
    ├── ZIP_SHA256.txt                                每個 ZIP 的 sha256 與 bytes
    ├── BACKUP_VERIFICATION.txt                       備份後驗證結果（OK／NG）
    └── RESTORE_VERIFICATION.txt                      還原驗證結果
```

- **為什麼每個階段一個 ZIP：** 單一 ZIP 大約 300 MiB，壞掉時影響全部。分成階段後，可以單獨驗證或還原，也能直接對應 Git 中各階段的 SHA256SUMS.txt。
- **成員名稱：** 使用完整的 Repository 相對路徑，例如 `reports/v2c/c3_runtime/browser/chrome_try3/...`，解壓縮到任何目錄都能還原原本的結構。

## 3. 壓縮方式

- 使用 Python `zipfile`：PNG／PDF／ZIP 本身已經壓縮過，用 `ZIP_STORED`；文字檔（txt、tsv、json、md、log、py、bin）用 `ZIP_DEFLATED`。
- 不使用密碼（避免日後無法開啟）。如果要加密，屬於獨立決策。
- 保留各檔案原本的修改時間（zipfile 預設行為），不改寫內容。

## 4. 範圍與預估容量（依 C6-B inventory.tsv 實際統計）

| 範圍 | 檔案數 | 原始大小 |
|---|---|---|
| reports/v2c/c0 … c6a（建議外部保存的部分） | 3,359 | 約 298 MiB |
| reports/v2c/** 全部（含建議提交 Git 的報告、清單、樣本、工具；C6-B 盤點當下） | 3,541 | 約 302.1 MiB |
| reports/v2/data/final_post_commit/** | 153 | 1.74 MiB |
| C6-B 本身（完成後才加入） | 約 25 | 約 3 MiB |
| **合計（完整備份）** | **約 3,720** | **約 307 MiB** |

- 約 270 MiB 是 PNG／PDF／ZIP，壓縮後幾乎不會變小。預估所有 ZIP 合計約 290 MiB。
- D 槽目前剩餘約 565 GB，空間足夠。

## 5. 備份後完整性驗證（BACKUP_VERIFICATION.txt）

1. 每個 ZIP 用 `zipfile.testzip()` 檢查，沒有錯誤。
2. 每個成員的 sha256 等於：
   - 該階段的 `SHA256SUMS.txt`；
   - 原位檔案目前的 sha256；
   - `MANIFEST_SHA256.txt`。
3. 成員數等於該階段 SHA256SUMS 的行數 ＋ 1（SHA256SUMS.txt 本身），沒有多、沒有少。
4. 寫入後重新讀取每個 ZIP，計算 sha256，結果等於 `ZIP_SHA256.txt`。
5. 原始來源不變：sha256、大小、修改時間；Git HEAD 和 status 不變。

## 6. 還原驗證（RESTORE_VERIFICATION.txt）

1. 解壓縮到 Repository 外的空白暫存目錄，例如 scratchpad。
2. 每個檔案的 sha256 等於該階段的 SHA256SUMS.txt（逐一比對，數量相同）。
3. 抽查：
   - C3-A 樣本 ZIP 的 sha256 等於已驗收值（例如 B 為 0c75c404…）。
   - C3 Runtime 四項 NG 的原始資料表存在。
   - 五份來源不明的 PDF 存在。
4. 驗證後刪除的只有暫存的還原目錄，不刪除任何原始證據或備份。

## 7. Git 內的證據索引如何對應外部備份

- Git 中保留各階段的 `SHA256SUMS.txt` 和 `FILES.txt`（G 類），作為外部證據的雜湊索引。
- C6-C 時建議新增一個 `reports/v2c/EVIDENCE_INDEX.md`（新檔案，不修改既有證據），每個階段一列，內容包括：
  - 階段、主要報告路徑（Git 中）。
  - SHA256SUMS 路徑與它本身的 sha256。
  - 外部 ZIP 名稱、ZIP 的 sha256、成員數。
  - 備份位置：本機與獨立媒體。
- 驗證方式：從外部 ZIP 解壓縮出的檔案，可以用 Git 中的 SHA256SUMS.txt 逐一驗證；Git 中的檔案也可以用同一份清單驗證。

## 8. 三種保存層級要分開看待

| 層級 | 內容 | 能防範 | 不能防範 |
|---|---|---|---|
| 本機同一顆 SSD（<外部備份目錄>） | 完整備份（約 290 MiB） | 誤刪或誤改 Repository 內的檔案 | **硬碟損壞、遺失、勒索軟體**。和 Repository 在同一顆 SSD 上，**不算**獨立媒體或異地備份 |
| 獨立儲存媒體（外接硬碟／USB，或公司 NAS／檔案伺服器） | 同一組 ZIP 和清單的複本，複製後在該媒體上重做第 5 節的驗證 | 本機硬碟故障 | 同時存放在同一地點的實體風險（視媒體放置位置而定） |
| Git 遠端（push 之後） | 只有 Git 提交的部分（約 3.8～4.7 MiB：程式、測試、文件、報告、清單、代表樣本） | 程式與文件的版本保存 | **不包含**外部保存的約 300 MiB 證據；不能取代證據備份 |

- **建議：** 至少再做一份獨立儲存媒體的備份，並在該媒體上完成驗證。
- 是否放到公司 NAS 或雲端，需要你決定：證據中含本機路徑、Windows 使用者名稱、印表機名稱等資訊（見隱私審查）。

## 9. 需要你決定的事項

1. 備份目錄名稱與日期。
2. 是否每個階段一個 ZIP（建議），或改成單一 ZIP。
3. 獨立儲存媒體的種類和存放位置。
4. 是否另外保存一份去識別化的副本（原始證據不改寫）。
5. 執行時機：建議在 C6-C 提交前完成本機與獨立媒體的備份，並在提交後的驗證中再核對一次。
