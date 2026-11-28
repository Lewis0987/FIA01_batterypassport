# V2-A 開發前基準確認：結果不符，已 STOP

日期：2026-11-28　HEAD：`af6fcd786e46a406fef111303e0b9f333886b329`（parent `11bcc2f`）

## Git Commit 確認（唯讀）

- 目前分支：`feature/v2-demo`。
- Commit Message：「專案架構重構_V1與V2獨立目錄及共用工具」，時間 02:24:53。
- 這次 Commit 的變更：17 個 rename（`app/`、`data/`、`tests/` → `v1/`）、2 個 M（`README.md`、`pytest.ini`）、231 個 A（`v1`、`v2`、`reports/v2/restructure`）。
- `main`、`develop`、`v1.0-demo` 都維持在 `11bcc2f`。
- Working tree：`git status` 顯示乾淨，沒有未追蹤的檔案。
- `.git/index` SHA256：d74a50a0…（Commit 後的新 Index）。
- 版控中沒有 `__pycache__`、`.pyc` 或 `.pytest_cache`。

## 基準結果

| 執行 | 結果 | rc |
|---|---|---|
| `pytest v1/tests` | 199 passed | 0 |
| `pytest v2/tests` | **1 failed**、210 passed | **1** |
| `pytest`（完整） | **1 failed**、409 passed | **1** |
| `pip check` | 正常 | 0 |

失敗的測試是 `v2/tests/test_version_isolation.py::test_official_demo_files_untouched_by_isolation_tests`：`products.json` 的 SHA256 從 a18b5f53… 變成 cdeddf2a…。

## 原因（已確認事實）

1. Commit 完成約 16 秒後（02:25:09），Working tree 中**所有參與這次 Commit 的文字檔都被改寫成 CRLF 換行**。
   - `git ls-files --eol` 顯示 250 個檔案為 `i/lf w/crlf`。
2. Git 設定 `core.autocrlf=true`，同時出現在 `C:/Program Files/Git/etc/gitconfig` 和 `C:/Users/Water/.gitconfig`。Repository 沒有 `.gitattributes`。
3. 內容檢查：R3 清單中有 35 個檔案的變更，**只是 LF 變成 CRLF**，內容本身沒有差異。
4. **Commit 本身的內容是正確的**：
   - R3 清單中，`git show HEAD:<path>` 與 R3 SHA256 相符的有 84 個。
   - 4 組 snapshot 共 168 個 body 與 manifest 的 SHA256 完全一致。
5. 有 10 個檔案的 blob 與 R3 SHA256 不同：Phase 1C／1D 的 pytest 輸出及 log，以及 `requirements-lock.txt`。
   - 原因是這些檔案原本就是 CRLF，在 `11bcc2f` 提交時就已經被正規化為 LF，不是這次 Commit 造成的。
   - Working tree 中這些檔案仍是原始的 bytes。
6. 影響：
   - V1 Template 變成 CRLF 後，V1 的 HTML 輸出中，42 個 Response 有 40 個與 R0 不再逐 byte 一致（狀態碼仍相同）。
   - `reports/v2/restructure/` 在 Working tree 中的證據檔，也被改成 CRLF。

## 推論（未驗證）

改寫可能是 SourceTree 在 Commit 後重新 checkout 了 rename 或新增的檔案，搭配 `core.autocrlf=true` 寫出 CRLF。

## 處置

- 依指示 STOP，不進行 UI 修改，也沒有修改任何檔案或 Git 設定。
- 本目錄只新增基準證據檔（`a0_*`）及本說明。
