# FIA01 — 目錄重構 R2（V2 Skeleton）驗收紀錄

日期：2026-11-28　分支：`feature/v2-demo`　HEAD：`11bcc2f`（`main`、`develop`、`v1.0-demo` 都指向 `11bcc2f`，未變更）

## 啟動前確認

- 專案內所有檔案（不含 `.venv`、`.git`、`__pycache__`、`reports/v2`）的 SHA256 與 `r1_sha256.txt` 完全一致。
- `.git/index` = d44874c5…，與 R0 相同。
- Git 狀態：17 D、1 M、2 ??，與 R1 結束時相同。

## 建立內容

- 將 `v1/` 完整複製為 `v2/`，共 18 個檔案（排除 `__pycache__`，保留檔案時間）。
- 新增 `v2/tests/test_version_isolation.py`。

### V2 與 V1 的差異（`r2_v1_vs_v2_diff.txt`）

| 檔案 | 差異 |
|---|---|
| `v2/app/config.py` | `DATA_FILE_ENV = "FIA01_V2_DATA_FILE"`，docstring 1 行 |
| `v2/app/main.py` | `logger = logging.getLogger("fia01.v2")` |
| `v2/tests/conftest.py` | `from v2.app.main` |
| `v2/tests/test_data.py` | `v2.app.repository`、`v2.tests.conftest` |
| `v2/tests/test_routes.py` | `v2.app.main`、`v2.app.repository`、`v2.tests.conftest` |
| `v2/tests/test_qr.py` | `v2.app.models`、`v2.tests.svg_qr` |
| （新增）`v2/tests/test_version_isolation.py` | 12 項版本隔離測試 |

- 除了上表的差異，`v2/` 其餘內容與 `v1/` 逐 byte 相同，包括 Template、CSS、i18n、Model、Repository、`products.json`，以及所有功能斷言。
- `v2` 底下的 `.py` 檔案中，除了 `test_version_isolation.py`，沒有任何地方引用 `v1`。
- `pytest.ini`：`testpaths = v1/tests v2/tests`（`r2_pytest_ini_diff.txt`）。

## Regression（每次使用獨立的 `--basetemp`；rc 為實際 exit code）

| 執行 | 結果 | rc |
|---|---|---|
| `pytest v1/tests` | 199 passed、0 failed、0 skipped、1 warning | 0 |
| `pytest v2/tests` | 211 passed（原有 199 + 隔離測試 12）、1 warning | 0 |
| `pytest`（完整） | 410 passed（199 + 199 + 12）、1 warning | 0 |
| `pip check` | No broken requirements found | 0 |

- Warning 只有既有的 StarletteDeprecationWarning（F-19）一種，沒有新增類型。
- 測試 ID：V1 的 199 個、V2 複製出的 199 個，去掉前綴後都與 R0 完全一致。完整執行的 ID 等於 V1 加 V2 的聯集。

## 版本隔離測試（`r2_ids_isolation.txt`）

| # | 驗證內容 | 測試 |
|---|---|---|
| 1 | 模組、`app` 實例、`Label`、`JsonLabelRepository` 各自不同 | `test_modules_and_apps_are_distinct` |
| 1 | 模組檔案分別位於 `v1/app` 和 `v2/app` | `test_v2_app_package_files_live_under_v2` |
| 2 | Template、Static 目錄，環境變數名稱，Logger 名稱各自獨立 | `test_config_paths_are_separate` |
| 2 | `/static` Mount 指向各自的目錄 | `test_static_mounts_point_to_own_directory` |
| 2 | 替換 V2 的 Template 只影響 V2，不影響 V1 | `test_v2_templates_come_from_v2_config` |
| 3、4 | 預設資料檔分別為 `v1/data`、`v2/data` | `test_default_data_files` |
| 5 | `FIA01_DATA_FILE` 不影響 V2 | `test_v1_env_does_not_affect_v2` |
| 6 | `FIA01_V2_DATA_FILE` 不影響 V1 | `test_v2_env_does_not_affect_v1` |
| 7、10 | 兩份不同的暫存 Fixture（1.1 V／2.2 V），在同一個 Process 內交替查詢 | `test_each_version_reads_own_fixture_in_same_process` |
| 8 | V1 資料更新與異常（503）不影響 V2 | `test_v1_update_and_failure_do_not_affect_v2` |
| 9 | V2 資料更新與異常（503）不影響 V1 | `test_v2_update_and_failure_do_not_affect_v1` |
| — | 正式 Demo JSON 未被改動（兩版本 SHA256 都等於 a18b5f53…） | `test_official_demo_files_untouched_by_isolation_tests` |

所有異常測試都使用 `tmp_path` 暫存 Fixture，沒有寫入正式 `products.json`。

## V1 一致性

| 項目 | 結果 |
|---|---|
| `v1/` 全部檔案 SHA256 | 與 R1 結束時一致 |
| HTML／CSS（42 個 Response） | `r2_snapshot_v1` 與 R0、R1 的 manifest 一致，Body 42/42 逐 byte 一致 |
| V2 骨架輸出 | `r2_snapshot_v2` 與 R0 的 manifest 完全一致（V2 目前與 V1 呈現相同） |
| `tools/gen_qr.py`、V1 驗收證據、QR、requirements | SHA256 一致 |
| 與 R1 相比變更的檔案 | 只有 `pytest.ini`，另外在 `v2/` 底下新增 19 個檔案（`r2_sha256_diff_vs_r1.txt`） |
| Git | `.git/index` = d44874c5…，沒有變動；`git diff --cached` 為空；分支與 tag 沒有變動 |

## 已知限制

1. 實際雙 Server 同時啟動（8000／8001）**尚未測試**，需要另行授權。
2. `fia01.v2` 是 `fia01` 的子 Logger，在 logging 階層中，V2 的 log 會往上傳遞到 `fia01`。目前沒有任何 handler 掛在 `fia01` 上，兩版本也是分開的 Process，所以沒有實際影響。
3. `test_version_isolation.py` 刻意以唯讀方式 import V1，這是 V2 測試中唯一的例外。
4. V2 的 `test_qr.py` 與 V1 測試的是同一個 `tools/gen_qr.py`，所以 QR 相關測試會執行兩次。這是預期中的重複。
5. V2 的 `app/__init__.py` docstring 與 Demo 提示文字仍是「V1 Demo」，依規劃在 V2-A 才調整。
6. 預設 pytest 暫存目錄（`pytest-current`）的 rc=1 問題仍然存在，屬於環境觀察事項，紀錄保存在 `r0_pytest_default_basetemp_ERROR.txt`。
7. README 仍是舊的啟動指令與目錄說明，留到 R3 更新。
