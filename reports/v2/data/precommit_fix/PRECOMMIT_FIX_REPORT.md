# FIA01 V2-B Commit 前證據保存修正報告

- 日期：2026-11-28
- 基準：`feature/v2-demo` @ `5f88987`
- 範圍：`.gitattributes` 新增指定規則、驗收工具補存、換行和 Git 的唯讀確認
- 未執行：git add／commit／`--renormalize`、修改 Git config、啟動 Server
- 程式、JSON、測試和文件的 SHA256 都沒有改變，所以沒有重跑 571 項 Regression。

## 1. .gitattributes

- 修改前：SHA256 `0955eacc…`，原始 bytes 存在 `before_files/gitattributes.before.bin`。
- 修改後：SHA256 `a60cee7f…`。
- 只在檔案結尾新增 4 行，位於所有通用規則（`reports/v2/** text=auto eol=lf`、`*.png`、`*.bin` 等）之後，既有規則全部保留，檔案仍是 LF。

```
# V2-B evidence — preserve original bytes
reports/v2/data/browser_verification/** -text !eol
reports/v2/data/refinement/** -text !eol
reports/v2/data/precommit/** -text !eol
```

## 2. 換行驗證（FINAL_CHECK.txt：45 OK／2 NG，2 個 NG 都是腳本誤判，見 FINAL_CHECK_ng_analysis.txt）

驗證方法：對所有提交候選檔案（`git ls-files -c -o --exclude-standard`，共 2032 個），在修改前和修改後各做一次快照。每個檔案都記錄：

- 原始 SHA256；
- `git hash-object --no-filters`（原始 bytes 的 blob）；
- `git hash-object`（經過 clean filter，也就是實際提交時的 blob）；
- `check-attr text eol`。

這些都是唯讀指令，沒有使用 `-w`。快照存在 `state_before.json` 和 `state_after.json`。

- **13 個 CRLF 證據檔：**
  - 修改前 13/13 會被轉換；
  - 修改後 13/13 為 `text=unset`，clean filter 後的 blob 等於原始 bytes；
  - SHA256 13/13 不變，和 precommit 階段記錄的值相同。
- **含 CRLF 的 .bin：** 200 個 SHA256 不變，原樣提交。
- **待提交檔案：** 1107 個全部 clean filter 前後相同，包括 PNG 382、SVG 5、JSON 36、TXT 79、MD 8、PY 23、MJS 2、TSV 4 等。
- **3 個指定目錄以外：** 1036 個檔案的屬性和提交 blob 都和修改前相同，包括：
  - V1、V2、tools 的程式 43 個，仍是 `text=auto eol=lf`；
  - 已提交的歷史證據 877 個，包括 V2-A 的 `reports/v2/ui`。
- **既有的歷史狀態：** 126 個已提交的歷史證據檔，工作目錄是 CRLF、儲存庫中是 LF。這是 V2-A 以前就存在的狀態，本次沒有處理，也沒有改變。

## 3. 驗收工具補存

- **補存的 11 個工具：** Browser 階段 10 個存在 `browser_verification/tools/`，`make_mock.py` 存在 `development/tools/`。
  - 用 `cp -n -p` 複製，11/11 和來源逐 byte 相同，沒有覆蓋任何檔案。
  - SHA256 見 `SHA256SUMS_tools.txt`。
- **確認是實際執行版本：**
  - 修改時間都早於它們產生的證據。
  - 用補存後的副本離線重跑 3 個工具，輸出和原始證據逐 byte 相同：
    - `make_mock.py` 產生的 JSON 為 c3dcf2a4…；
    - `rwd_results.txt`、`traversal_recheck_final.txt` 和原始檔相同（重跑輸出存在 `tool_rerun/`）。
  - 另外 7 個工具需要啟動 Server 或瀏覽器，本次未授權，所以沒有重跑。
- **用途、執行方式、依賴和寫死的路徑：** 見 `TOOLS_INVENTORY.md`。
  - 8 個工具寫死 `ROOT = D:\lewis_ProJ\FIA01`。
  - 沒有使用者家目錄、暫存區路徑、email 或密碼。
  - 掃描命中的 `set-cookie` 是工具在檢查「回應中不得有 Set-Cookie」。
- **共用模組：** `v2b_expect.py` 已存在 `refinement/tools/`。
- **換行：** 補存的工具都沒有 CR，提交時不會被轉換（`development/` 不在 -text 規則內，但這些檔案都是 LF）。

## 4. 最終 Commit 清單

| 類別 | 檔案 |
|---|---|
| 修改（9） | v2/app/i18n.py、models.py、presentation.py、static/css/label.css、templates/base.html、templates/label.html；v2/data/products.json；v2/tests/test_ui_v2.py、test_version_isolation.py |
| 新增（2） | v2/docs/DATA_FORMAT.md、v2/tests/test_mock_data.py |
| 修改（本次） | .gitattributes |
| 新增證據 | 見下表 |

| 證據目錄（untracked） | 檔案數 | bytes | 說明 |
|---|---|---|---|
| reports/v2/data/development/ | 55 | 316,753 | 原本 54 個，加上 tools/make_mock.py |
| reports/v2/data/browser_verification/ | 362 | 15,186,312 | 原本 352 個，加上 tools/ 10 個 |
| reports/v2/data/refinement/ | 612 | 37,598,628 | 不變 |
| reports/v2/data/precommit/ | 13 | 207,548 | 上一階段新增 |
| reports/v2/data/precommit_fix/ | 本次新增 | — | 本報告所在目錄，數量見 SHA256SUMS.txt |
| reports/v2/ui/final_post_commit/ | 53 | 240,885 | V2-A 之後未提交的目錄，沒有被 .gitignore 排除，SourceTree 中會出現。是否一起提交由你決定 |

**統計範圍說明：**

- **1336：** refinement 開始前 `reports/` 下的全部檔案，不含 refinement/ 本身，包括：
  - phase1c 43、phase1d 7、v2/data 406、v2/restructure 211、v2/ui 669；
  - 其中 v2/data 406 = development 54 + browser_verification 352。

  這 1336 個檔案的 SHA256 本次全部重新驗證，都沒有改變。
- **1107：** 本次快照時所有 untracked 的提交候選檔案，也就是上表各目錄加上 2 個新增的程式檔。
- **2032：** tracked 和 untracked 的合計，不含 .gitignore 排除的檔案。

## 5. Git 狀態

- HEAD 為 `5f88987`，Branch 為 `feature/v2-demo`。
- Index 沒有 staged 內容，SHA256 仍是 8696431a…；HEAD 上沒有 Tag；分支清單和 Git config 都沒變。
- Working tree：修改 10 個（9 個程式檔加 .gitattributes），其他都是 untracked；沒有刪除或改名。
- 沒有殘留程序，Port 都沒有被佔用。
