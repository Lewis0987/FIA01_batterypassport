# A0-FIX Index Rehash 驗收報告（第二階段）

日期：2026-11-28 09:37　HEAD：af6fcd7　Branch：feature/v2-demo

## 執行前確認

- Repository、Branch、HEAD、refs 與授權內容一致：main、develop、v1.0-demo 都指向 11bcc2f。
- 閒置狀態：SourceTree.exe 在執行，但沒有 git 子程序；沒有 `index.lock`。
- Staged 為 0。`ls-files -s` 有 305 筆，SHA 133bcc8c…，與 `index_refresh/pre_ls_files_s.txt` 逐 byte 相同。
- Index 備份在 `backup/git_index_before_rehash.bin`，SHA256 為 d74a50a0…，與原檔相同。

## 199 個檔案清單（`rehash_199_paths.txt`）

- 編碼為 UTF-8，無 BOM、LF 換行，共 11624 bytes，SHA256 05902f7b…。
- 驗證結果見 `list_validation.txt`，11/11 OK：
  - 共 199 筆，沒有重複。
  - 都是相對路徑，都是已追蹤且存在的一般檔案。
  - 與目前 Modified 清單完全相同。
  - 不含目錄或萬用字元。
  - 不含 `.gitattributes`、未追蹤檔案，也不含保留的 52 個 CRLF/mixed 檔案。
  - 原始 bytes 等於 A0-FIX 還原後的結果。
  - 套用 attributes 後的 blob ID 與 Index、HEAD 都相同。
  - 都是 100644 的 blob，stage 為 0。

## 執行（`rehash_exec.txt`）

- 指令：`git -C "D:\lewis_ProJ\FIA01" --literal-pathspecs add --pathspec-from-file="...\index_rehash\rehash_199_paths.txt"`
- 只執行一次。
- 結果：**exit code 0**，stdout 和 stderr 都是空的。

## 執行後驗收（`pre_post_compare.txt`）

| 項目 | 結果 |
|---|---|
| exit code | 0 |
| 199 個 Modified | 全部消失：status 沒有任何非 `??` 項目，diff-files 為 0 筆 |
| `ls-files -s` | 前後逐 byte 一致，305/305 筆的 mode、blob、stage、path 都相同 |
| `git diff --cached` | 空，exit 0，Staged 為 0 |
| `git diff` | 沒有差異，exit 0 |
| 199 個還原檔、52 個保留檔、`.gitattributes` | SHA256 不變 |
| 驗收證據（`reports/`、`output/qr`） | SHA256 清單不變，包含 `index_refresh/` 的失敗紀錄 |
| HEAD、Branch、Tag、refs | 不變 |
| Git Config | 不變 |
| `index.lock` | 不存在 |
| `.git/index` 檔案本身 | SHA d74a50a0… → 959b202a…；mtime 07:41:55 → 09:37:56；大小 37192 → 36678 |

- README.md 在 Index 中記錄的 stat 已更新：size 為 13009，mtime 是目前檔案的 mtime。
- Index 檔案變小，推論是 `git add` 讓這些路徑的 cache-tree（TREE extension）快取失效。這部分未驗證。
  - 這只影響快取，暫存內容不受影響：`ls-files -s` 完全一致。
- 未追蹤檔案的數量增加，是因為本目錄新增了證據檔。

## Commit 條件確認

- Staged 為 0，`diff --cached` 為空。Tracked 檔案沒有任何變更。
- `.gitattributes` 是未追蹤狀態，SHA256 為 0955eacc…，規則已生效。
- 已具備單獨提交 `.gitattributes` 的條件：在 SourceTree 中只勾選 `.gitattributes`，Staged 應該只有 1 個檔案。
