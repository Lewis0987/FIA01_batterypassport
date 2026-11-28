# FIA01 V2-B Commit 前確認報告

- 日期：2026-11-28
- 基準：`feature/v2-demo` @ `5f88987`
- 範圍：DATA_FORMAT.md 文件同步、專項文件測試、Commit 前唯讀確認
- 未執行：git add／commit、啟動 Server、修改程式或 JSON

## 1. DATA_FORMAT.md 文件同步

- 只修改第 77 行（`is_mock_data` 說明），差異見 `data_format_diff.patch`。
- 修改前的副本：`before_files/DATA_FORMAT.md`（b3d399b3…）；修改後：ceb08286…。
- 新文案和 `v2/app/i18n.py` 的 `mock_notice` 逐字相同：
  - 英文：Mock Data — For demonstration purposes only.
  - 繁中：模擬資料 — 僅供功能展示使用。
- 專項測試：`v2/tests/test_mock_data.py` 112 passed（含文件一致性測試 `test_documented_limits_match_model`），見 `pytest_doc_mock_data.txt`。
- 第一次執行用錯 Python（系統 Python 沒有 pytest），結果保留在 `pytest_doc_attempt1_wrong_python.txt`；改用專案 `.venv` 後通過。

## 2. 唯讀確認結果（precommit_check.txt：35 OK／3 NG）

- **待提交檔案：** 11 個（修改 9、新增 2），和預期清單相同；沒有刪除、改名或 staged 的內容。SHA256 見 `SHA256SUMS_commit_files.txt`。
- **換行：** 11 個檔案都沒有 CR，Git 正規化後 bytes 不變。
- **571 PASS 基準：** 10 個程式、測試和 JSON 檔的 SHA256 與 refinement 收尾時相同；`v2/` 中只有 DATA_FORMAT.md 改變。
- **V1 與受保護檔案：**
  - V1 18 個檔案的 SHA256 不變。
  - 受保護清單只有本次授權的 DATA_FORMAT.md 改變。
  - Mock JSON 仍是 c3dcf2a4…，V1 JSON 仍是 a18b5f53…，QR 輸出 14 個不變。
- **Git：**
  - HEAD、Branch、Index（8696431a…）、分支清單和 config 都沒有改變。
  - 沒有 staged 內容、沒有 index.lock；HEAD 上沒有 Tag（既有 Tag 只有 v1.0-demo）。
- **程序與 Port：** 沒有殘留程序；Port 8000、8001、9341–9344 都沒有連線。
- **3 個 NG：** 都是第 4 節說明的證據換行問題，不是程式問題。

### 檢查過程中的腳本誤判（已修正，非實際問題）

- **Git config：** 第一版腳本把 `.git/config` 檔案的雜湊拿來和基準比，但基準是用 `sha256(git config --local --list)` 算的。改用相同算法後一致（e3f78ae5…），而且 `.git/config` 的修改時間是 2026-11-27。
- **受保護清單：** 清單原本就包含 DATA_FORMAT.md，這次是授權修改。

## 3. 證據目錄

| 目錄 | 檔案數 | 大小（bytes） | .bin（含 CRLF） | Git 正規化後會改變 bytes 的檔案 |
|---|---|---|---|---|
| development/ | 54 | 311,779 | 42（0） | 0 |
| browser_verification/ | 352 | 15,117,389 | 175（68） | 6 |
| refinement/ | 612 | 37,598,628 | 302（132） | 5 |
| ui/final_post_commit/（未提交） | 53 | 240,885 | 42（0） | 0 |
| precommit/（本次） | 本報告產生前 5 個 | — | 0 | 2 |

- **.bin 檔：** 全部受 `*.bin -text` 保護，Git 不會轉換換行（含 CRLF 的原始 HTTP Header／Log 共 200 個）。
- **PNG：** 由 `*.png -text` 保護。
- **敏感資訊掃描：** 沒有使用者真實 email。命中的內容都是以下幾類：
  - 測試資料：`http://user:pass@pp.etica.tw` 是「拒絕含帳密 URL」測試的輸入；`192.168.0.10` 是 URL 組合測試；`secret detail C:\internal\...` 是錯誤頁不得洩漏的假例外。
  - 本機路徑 `C:\Users\<帳號>\AppData\Local\Temp\...`：出現在 pytest 輸出和 QR SVG 渲染結果中。已提交的證據也有 38 個檔案含有同樣的路徑。

## 4. 換行風險（需在提交前決定）

`.gitattributes` 對 `reports/v2/**` 設定 `text=auto eol=lf`。下列 13 個文字證據檔是 CRLF，提交時 Git 會轉成 LF。結果是儲存庫中的 bytes 和現在的檔案不同，clone 之後用 SHA256SUMS 驗證會失敗，和 V2-A 發生的問題相同。

清單見 `crlf_normalization_list.txt`：

- browser_verification：`qr/*.svg`（5 個，QR Generator 原始輸出）、`snapshot_v1/manifest.tsv`
- refinement：`pip_check.txt`、`pytest_all.txt`、`pytest_v1.txt`、`pytest_v2.txt`、`snapshot_v1/manifest.tsv`
- precommit：`pytest_doc_mock_data.txt`、`pytest_doc_attempt1_wrong_python.txt`

這 13 個檔案的原始 SHA256 已記錄在既有的 SHA256SUMS 和 `SHA256SUMS_evidence_snapshot.txt` 中。

處理方式需要另外授權，本次沒有執行：

- **A（建議）：** 在 `.gitattributes` 中把這幾個證據目錄設為 `-text`，例如 `reports/v2/data/browser_verification/** -text`，refinement、precommit 也照樣設定。這樣證據會依原始 bytes 提交，SHA256SUMS 在 clone 後仍然有效。
- **B：** 不改 `.gitattributes`，另外把這 13 個檔案的原始 bytes 存成 `.bin` 副本。

## 5. 驗收腳本保存

- **refinement/tools/：** 9 個檔案和實際執行的版本 SHA256 相同，可以重現 R1–R5。
- **本次檢查腳本：** `precommit/tools/v2pc_check.py`。
- **尚未保存：** Browser 驗收階段的腳本只存在暫存區，重開機可能被清除，沒有存進 reports/。這些腳本是 `v2b_cdp.mjs`、`v2b_http.py`、`v2b_http_supp.py`、`v2b_qr_update.py`、`v2b_rwd_analyze.py`、`v2b_tr_recheck.py`、`v2b_tr_final.py`、`v2b_compare.py`、`v2b_bv_check.py`、`v2b_cleanup_check.py`，以及開發階段的 `make_mock.py`。建議授權後補存到新的目錄。

## 6. 保留限制（不阻擋 V2-B Demo 結案）

- 實際 Server 的 HTTP 500 未測試。
- 實體手機和 LAN 未驗收。
- Safari 和 Firefox 未驗收。
- 正式產品資料尚未提供。
- 正式 Logo、品牌色和 favicon 尚未確認。
- 桌面雙欄的留白維持原狀。
