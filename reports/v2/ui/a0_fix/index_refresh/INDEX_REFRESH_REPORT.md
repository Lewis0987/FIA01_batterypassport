# Git Index Refresh 執行紀錄：未生效

日期：2026-11-28 09:32　HEAD：af6fcd7　Branch：feature/v2-demo

## 執行

- 指令：`git -C "D:\lewis_ProJ\FIA01" update-index --refresh`，只執行一次。
- 執行前確認：
  - 沒有 git 程序在執行，`index.lock` 不存在。
  - SourceTree.exe 在執行中，但沒有 git 子程序。
- 結果：**exit code 1**。stdout 有 199 行 `needs update`，正好是 A0-FIX 還原的 199 個檔案。stderr 為空。
- 完整輸出：`refresh_exec.txt`。

## 執行前後比對（`pre_post_compare.txt`）

| 項目 | 結果 |
|---|---|
| `.git/index` SHA256、mtime、大小 | 不變（d74a50a0…、07:41:55、37192）：Index 沒有被寫入 |
| `ls-files -s` | 305 筆，前後一致 |
| HEAD、branch、refs、tag | 不變 |
| `git diff`、`git diff --cached` | 都是空的 |
| 199 個還原檔案、52 個保留的 CRLF/mixed 檔案 | SHA256 不變 |
| `.gitattributes` | SHA256 不變 |
| Git Config（3 個設定檔，以及 config list） | SHA256 不變 |
| 驗收證據（`reports/`、`output/qr`，共 385 個檔案） | SHA256 不變 |
| `git status` | 仍有 199 個 ` M` |
| `index.lock` | 不存在 |

`git status` 的未追蹤檔案從 111 個增加到 120 個，多出的 9 個是本目錄新增的證據檔。

## 原因（依 git 的運作規則判斷）

- `update-index --refresh` 只在檔案大小沒變時，才會重新雜湊比對內容。
- 如果 Index 記錄的大小和目前的檔案大小不同（記錄值不為 0），git 會直接判定為已修改，回報 `needs update`，不會比對內容。
- 這 199 個檔案在 Index 裡記錄的是 CRLF 時的大小（例如 README.md 為 13253），目前檔案是 LF（13009），大小不同，所以全部回報 `needs update`。
- 因為沒有任何一筆被更新，git 會放棄寫入（rollback lock），Index 保持原狀。
- 這也可以解釋前一次由使用者執行的 Refresh、以及 SourceTree 的狀態顯示為什麼都沒有生效。

## 內容一致性（已確認）

- 用 `git hash-object --path`（套用 `.gitattributes` 的轉換規則）計算，199 個檔案都等於 Index 中的 blob。
- 用 `hash-object --no-filters`（不套用轉換）計算，結果同樣 199/199 一致。
- 所以內容沒有差異，只是 `--refresh` 機制在檔案大小改變時不會去比對內容。
