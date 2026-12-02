# V2-C Demo 證據索引（EVIDENCE_INDEX）

- 本 Repository 只包含程式、測試、文件、主要報告、SHA256 索引和代表樣本。
- 其餘證據（C6-C1 盤點時不提交的 3,648 個檔案、304.86 MiB，加上 C6-C1、C6-C2 自身的工作檔）只保存在外部備份 `<外部備份目錄>\FIA01_V2C_Demo_Final_cb1bcbc_20261202-1619\`，原位也保留，但不納入 Git。
- 外部備份目前只在本機同一顆 SSD，**只算本機保存**；獨立儲存媒體備份 **PENDING**。
- 各階段目錄中的 `SHA256SUMS.txt` 列的是**原始**證據的雜湊；其中未提交的檔案（含 11 份含本機資訊的原始報告）要從外部備份取得。
- 最終提交清單見 `reports/v2c/c6c2/freeze/commit_A.tsv`、`commit_B.tsv`、`commit_C.tsv`；C6-C2 報告見 `reports/v2c/c6c2/C6C2_BACKUP_FREEZE_REPORT.md`。

## 1. 外部備份（C6-C2 建立，每個階段一個 ZIP，保留 Repository 相對路徑）

- 目錄：`<外部備份目錄>\FIA01_V2C_Demo_Final_cb1bcbc_20261202-1619\`
- 共 21 個 ZIP、3,752 個檔案、311.77 MiB（原始大小；包含已提交到 Git 的報告與索引）。
- 附帶檔案：`MANIFEST_SHA256.txt`（每個檔案的 SHA256、大小、所在 ZIP、相對路徑）、`ZIP_SHA256.txt`、`BACKUP_VERIFICATION.txt`、`RESTORE_VERIFICATION.txt`。
- 建立時已完整解壓縮還原，逐檔比對 SHA256、大小和數量，並在還原後重新驗證各階段的 `SHA256SUMS.txt`，全部一致。
- C6-C2 之後新增的證據另以補充 ZIP（`FIA01_V2C_c6c2_addendum.zip`，C6-C3 為 `FIA01_V2C_c6c3.zip`）及各自的 Manifest 保存在同一目錄，不覆蓋既有檔案。

| ZIP | 檔案數 | ZIP 大小（bytes） | SHA256 |
|---|---|---|---|
| `FIA01_V2C_c0.zip` | 25 | 177,339 | `747d4a4a53a6b32fb20d1e3b4f0c8364cf91813215f7b20abf8c5b0a3c0eacfd` |
| `FIA01_V2C_c1ac.zip` | 181 | 2,856,268 | `b4a55c69f838be36093bf82865e42c54905a4ed1d845e88facd2143ca2bff56a` |
| `FIA01_V2C_c1b.zip` | 74 | 1,872,544 | `66d51665630758625b6d6ff466ff7cf023bac5c6447fda93deac46bbae77d40b` |
| `FIA01_V2C_c1b_optimization.zip` | 53 | 712,239 | `0c96ab2b69ef3eef574d4d443c3e3fe3d27f5dddec78b9cd99d413580af6c5de` |
| `FIA01_V2C_c2.zip` | 25 | 218,821 | `97914343ba196fc501986568301eb3664597427fde27b1eb0c580a90b94ac092` |
| `FIA01_V2C_c2_runtime.zip` | 316 | 22,576,834 | `08ecf00f2ab5b242fbef9c2734555e0edfe6ec32d738d74701c61e57ab3abd3b` |
| `FIA01_V2C_c2_runtime_fix.zip` | 318 | 22,218,130 | `26bdd4e3ac35db079039703b2f798a1daaeb0408fcc989f603fa2dc899a576cf` |
| `FIA01_V2C_c3_runtime.zip` | 881 | 73,772,330 | `55131ba3330053d25ffa36163fb490744159569e617b12bbd45be3b19df7aa4e` |
| `FIA01_V2C_c3_runtime_fix.zip` | 537 | 39,270,576 | `a8dbb10d9e15616b47c46118965886c61a8dc0aff9c00a7223454701be8aed03` |
| `FIA01_V2C_c3a.zip` | 38 | 1,853,240 | `f466b84de929bcc024da2a2ec300d0c2715d9a81b68207ae43246c43210e64b1` |
| `FIA01_V2C_c3b.zip` | 65 | 3,590,687 | `4d64cad36f92b4a86323b8bd8d2bdf1f37e0e237a28f29d3869a27c5c968d14d` |
| `FIA01_V2C_c3c.zip` | 46 | 340,063 | `d8853314bae38ee12384402ea7e9e949ca50062baf7e5ba775dbbe3fb97f062a` |
| `FIA01_V2C_c4.zip` | 237 | 6,303,196 | `a8415cee814ee86badc7e41e9b197b0e15eb77f56216ab0a68b67ee232d11ea1` |
| `FIA01_V2C_c5.zip` | 715 | 48,271,181 | `42fa610af309cf1e03927f9f15ccb2f6757478cf39fb8f5a5c998faee625f9a3` |
| `FIA01_V2C_c6a.zip` | 25 | 240,914 | `f6796d1ffe446c9f70bd71efec9976d7ede4f999bc6c3d28e0c6dd3deb37d681` |
| `FIA01_V2C_c6b.zip` | 22 | 570,383 | `89e3d0c4ac0b9d0d0612c746b6796015d3a810397406e3a2a30758ababa54db1` |
| `FIA01_V2C_c6c1.zip` | 20 | 334,254 | `5c817ee42334b7c6d748e3388bfd61648bf845369fefe7a159fea225110a60e2` |
| `FIA01_V2C_c6c2.zip` | 5 | 81,351 | `dbff23bc8b61e4ec110dcfb3ebe661477108ae8fcb9d2e6ce6fd660d662774e9` |
| `FIA01_V2C_c6c2_pre.zip` | 13 | 185,690 | `8b9f963d8a5ccffdfba5c3d59e9da8675d60dc09142f5b4567595bf07535a1a1` |
| `FIA01_V2B_final_post_commit.zip` | 153 | 234,098 | `1a885d2b76b4c03db9cf4996ab2e302d784692137994642250c9c0e1fe690d55` |
| `FIA01_V2C_c6c2_premodify.zip` | 3 | 16,939 | `d1bf7e55215e6dcd945d97350aeaa741e83cc14ee3c3c4b1c6bbf735387657d7` |

`FIA01_V2C_c6c2_premodify.zip` 保存 C6-C2 修改前的 `labelgen/tests/test_isolation.py`、`README.md`、`labelgen/docs/PRINT.md`。

## 2. 去識別化副本（Commit C）

下列 11 份報告的原檔含本機路徑、使用者名稱、印表機名稱或其他本機程式名稱，原檔不提交（保留原位及外部備份）；Git 中提交的是 `reports/v2c/c6c2/deidentified/` 下的去識別化副本。副本只替換上述字樣，測試數據、技術事實、驗收判定及原始 NG 均未修改。

| 去識別化副本 | 原檔 | 原檔 SHA256 | 副本 SHA256 |
|---|---|---|---|
| `reports/v2c/c6c2/deidentified/c1b_optimization/C1B_PDF_OPTIMIZATION_REPORT.md` | `reports/v2c/c1b_optimization/C1B_PDF_OPTIMIZATION_REPORT.md`（`FIA01_V2C_c1b_optimization.zip`） | `9828f887ea6a8232571ff8b48e9461cdac7015a583dbcc75f120b366cab28c6f` | `e731b005d575f95243eb557b7182abb576f2fbaea1510116f059c97cab1e4936` |
| `reports/v2c/c6c2/deidentified/c2/C2_REPORT.md` | `reports/v2c/c2/C2_REPORT.md`（`FIA01_V2C_c2.zip`） | `ec8999596bcb4afd1087e03a62db00e89e3f66a6df549b182b562dfee34e7811` | `4326ec5d80d3876c48d1f2bc617478507765b55245024dbee5d88f194e770535` |
| `reports/v2c/c6c2/deidentified/c2_runtime/C2_RUNTIME_REPORT.md` | `reports/v2c/c2_runtime/C2_RUNTIME_REPORT.md`（`FIA01_V2C_c2_runtime.zip`） | `61ac0e7ccc006ffb7a1781dfaf9247e412f1abb0e900bdacf6c93fc1029b4912` | `b6bc07618d9bfbebcfa4218bef991306f4542f1066567102bcbce759ae2f5104` |
| `reports/v2c/c6c2/deidentified/c2_runtime_fix/C2_FIX_REPORT.md` | `reports/v2c/c2_runtime_fix/C2_FIX_REPORT.md`（`FIA01_V2C_c2_runtime_fix.zip`） | `b6d6f935b23a01134699c69edf1c9eab850deefe7f6ff068318a92a5ab0e4a42` | `534f8e50f814ca9b6ab50bf805850e7952b92f08090bb1a8d7cfc9f68ccb3a17` |
| `reports/v2c/c6c2/deidentified/c3_runtime/C3_RUNTIME_REPORT.md` | `reports/v2c/c3_runtime/C3_RUNTIME_REPORT.md`（`FIA01_V2C_c3_runtime.zip`） | `f7b30070ef60a24218732add1c403f101e41deb0626edd8e98671e6fc7d61e0d` | `545925aba89828e02e66c1c96e2991d25fcd72a9e182d7cc557b8ba7275777b9` |
| `reports/v2c/c6c2/deidentified/c4/C4_FINAL_REGRESSION_REPORT.md` | `reports/v2c/c4/C4_FINAL_REGRESSION_REPORT.md`（`FIA01_V2C_c4.zip`） | `cf20e3ae491c1f9ca04be3d5def2d33d09e85c3a0db872e8cb2068b6f67d44bd` | `1f26e60a0fb4f4d83c5af3dd6babb6d298b8b45f07720f2ba5553505e8d4f2bf` |
| `reports/v2c/c6c2/deidentified/c5/C5_INTEGRATION_REPORT.md` | `reports/v2c/c5/C5_INTEGRATION_REPORT.md`（`FIA01_V2C_c5.zip`） | `c7e4513cda2a339340e5e119cf920e15019348cf2dc51925a1ee670ded2a5c68` | `55ada91839a83628af924ca83e2947b815e53d55e8453f1cf6220fa9adf31840` |
| `reports/v2c/c6c2/deidentified/c6a/C6A_DOCUMENTATION_REPORT.md` | `reports/v2c/c6a/C6A_DOCUMENTATION_REPORT.md`（`FIA01_V2C_c6a.zip`） | `b6395e902e02311d38bb036784263e31342c604706f94260f17b405cfe803a1f` | `57dc07596e3633a3dcb72abb4e1c263e438bd9bd1455c76ff489448f54880663` |
| `reports/v2c/c6c2/deidentified/c6b/C6B_GIT_SCOPE_REPORT.md` | `reports/v2c/c6b/C6B_GIT_SCOPE_REPORT.md`（`FIA01_V2C_c6b.zip`） | `afa4bb0c1c1d532692c2305e88e2256041a2ffefc5869f138b14802b4d7dbdc8` | `72b1c75f02558880d7b63071c30676c430f95d92d75a72b69a6e7dea002239a7` |
| `reports/v2c/c6c2/deidentified/c6b/COMMIT_GROUPS.md` | `reports/v2c/c6b/COMMIT_GROUPS.md`（`FIA01_V2C_c6b.zip`） | `a6370064f5ee386ef36015bd0faf36ffaed4b0c848bf2038237574ea46f0f4ae` | `acdcf9f770d9ec5fe340d0e11a406748729343fbee97b6554a058f2e4fdad3f6` |
| `reports/v2c/c6c2/deidentified/c6b/EXTERNAL_BACKUP_PLAN.md` | `reports/v2c/c6b/EXTERNAL_BACKUP_PLAN.md`（`FIA01_V2C_c6b.zip`） | `d0fe695f02137d05b2afed8c0bed349373beaee5fc3f3965fa21f331a5bd5378` | `770b1be67d0cd93c46e96ba6b29444b798c980fe8254858da01612fcff0e1164` |

## 3. 取得與驗證方法

1. 從外部備份目錄取得需要的 ZIP，先用 `ZIP_SHA256.txt` 確認 ZIP 的 SHA256。
2. 解壓縮到 Repository 以外的目錄（ZIP 內保留 Repository 相對路徑，例如 `reports/v2c/c4/...`）。
3. 用 `MANIFEST_SHA256.txt` 逐檔比對 SHA256 與大小，再用各階段的 `SHA256SUMS.txt` 驗證。
4. 不要把解壓縮的檔案覆蓋回 Repository 的原位檔案。
