# FIA01 V2-C C6-C2 前置專項分析 — 乾淨環境 output/qr 測試依賴

- 日期：2026-12-01
- 基準：`feature/v2-demo` @ `cb1bcbc`（HEAD、refs、Index、Config 都不變）
- 範圍：唯讀調查 `output/qr` 測試依賴、提出最小修正方案、核對提交清單數量、確認系統字型文件。
- 未執行：
  - 修改測試、程式或文件；建立外部備份或去識別化副本。
  - 啟動或停止 Server；安裝套件或字型。
  - 修改 Git 設定或任何 Git 寫入；C6-C3／V3。
- 本報告不寫入本機絕對路徑、使用者名稱或印表機名稱。

## 0. 更正：「乾淨候選環境 1474 PASS、1 FAIL」的依據

- C6-C1 報告中的「Full 會是 1474／1475」是**靜態分析的推論**，當時沒有實際執行。
- 本次在 Repository 外建立了**調查用**的暫時目錄（不是 C6-C2 的 Freeze 候選環境），實際執行後確認：
  - 內容：`git archive HEAD`（唯讀的 Git 指令）加上 Commit A／B 目前的 63 個檔案，SHA256 等於 C6-C1 清單；不含 `output/`，也不含其他未追蹤的證據。
  - 結果：`pytest` 全部 testpaths，**1474 passed、1 failed**，exit 1。
  - 唯一的失敗：`labelgen/tests/test_isolation.py::test_no_writes_to_data_qr_output_or_evidence`。
  - 失敗位置：第 29 行 `assert "v2/data/products.json" in before and any(k.startswith("output/qr/") for k in before)`，其中 `any(...)` 是 False。
  - 暫時目錄在執行後已刪除。原始輸出：`clean_probe/pytest_full_probe.raw.bin`、`clean_probe/probe_summary.txt`。
- 開發環境（有本機 `output/qr`）中的 Full 仍然是 1475 PASS（C4 結果）。

## 1. 原始測試行為

`labelgen/tests/test_isolation.py`（54 行，C0 撰寫）：

| 行 | 內容 |
|---|---|
| 14 | `PROTECTED = ("v1", "v2", "tools", "output", "reports")` |
| 17-24 | `_tree_hashes()`：計算 ROOT 下這 5 個目錄中每個檔案的 SHA256，排除 `__pycache__` 和 `reports/v2c/` |
| 27-34 | `test_no_writes_to_data_qr_output_or_evidence`：<br>① 計算快照 `before`<br>② 第 29 行：要求快照中有 `v2/data/products.json`，**而且 `output/qr/` 底下至少有一個檔案**<br>③ 5 筆產品 × 2 種語言 × 3 種 DPI 呼叫 `build_layout()`<br>④ 第 34 行：快照前後必須完全相同 |

- **測試目的：** 確認標籤產生器只讀取，不寫入產品資料、QR 輸出或證據（docstring：「never writes product data, QR output or evidence」）。
- **第 29 行後半段的用意：** 確保快照「真的有涵蓋到」`output/qr`。如果 `output/qr` 裡沒有檔案，就算有東西去修改既有的 QR 檔，也沒有東西可以被比對到。

**其他涉及 `output/` 的測試**（都只比對前後快照相同，沒有要求 `output/` 必須存在，所以在乾淨環境也能通過）：

- `test_bundle_zip.py:242` `test_nothing_written_to_disk`
- `test_web_c3b.py:487` `test_nothing_written`
- `test_web_c3c.py:361` `test_verify_writes_nothing`
- `test_render_b.py:248` `test_render_writes_nothing`
- `test_templates_ac.py:210` `test_ac_render_writes_nothing`
- `test_web_c2.py:414` `test_web_writes_nothing`

**V1／V2 測試：** gen_qr 的測試都在暫存目錄中執行，不依賴 `output/qr`。調查環境中 V1 199、V2 372 也全部通過。

**本機歷史輸出：** 除了第 29 行，沒有其他測試依賴 `output/qr` 或本機的歷史輸出。測試讀取的 `reports/` 檔案只有 Commit A 中的 3 個測試依賴，調查環境已確認可以正常讀取。

## 2. 根本原因

- `output/` 從 V1 起就被 `.gitignore` 排除（`.gitignore:5`），所以 Git 中沒有 `output/qr`。本機的 14 個 V1 QR 檔是當時手動產生的輸出。
- 第 29 行把「本機剛好存在這些歷史檔案」當成測試的前提，而不是由測試自己準備資料。
- 結果就是：從 Git 取得的乾淨版本中沒有這些檔案，前提斷言失敗。
- 這是 C0 測試設計時就存在的問題，不是 C1～C6 的變更造成的；產品程式也沒有任何錯誤（調查環境中其餘 1474 項全部通過）。

## 3. 可用的資源

- **共用 QR Generator：**
  - `tools/gen_qr.py` 的 `generate(product_type, product_sn, base_url, out_dir)`（第 134-151 行）會在**指定的目錄**中寫出 `<Type>_<SN>.png` 和 `.svg`。可以用它在 `tmp_path` 中產生真實格式的 QR 檔作為測試資料，不需要修改它。
  - 它的預設輸出目錄是 `DEFAULT_OUT_DIR = <專案根目錄>/output/qr`（第 31 行），也就是本測試要保護的「真實 QR 輸出路徑」。這是程式中**唯一**會寫入這個路徑的函式。
  - 標籤產生器只呼叫 `build_product_url`、`make_qr`，從不呼叫 `generate`（見 `labelgen/app/qr.py:4` 的註解）。
- **pytest：** 已有的 `tmp_path`（basetemp 底下）和 `monkeypatch` fixture 都可以直接使用，不需要新增套件或 fixture。
- **Python 3.14：** 對不存在的目錄執行 `Path.rglob("*")` 會回傳空清單，不會報錯。

## 4. 最小修正方案（只修改 `labelgen/tests/test_isolation.py`；完整 diff 見 `proposed_test_isolation.diff`）

**修改範圍：** 1 個檔案，＋29／−5 行。

| 位置 | 修改 |
|---|---|
| import 區（第 10 行之後） | 新增 `from tools import gen_qr`（其他測試檔已經這樣 import，不是新的依賴） |
| 第 17、20、21 行 | `_tree_hashes()` 改為 `_tree_hashes(root=ROOT)`，掃描邏輯完全不變，只多了可以指定根目錄的參數，預設值仍是 ROOT |
| 第 27 行 | 測試名稱不變；參數加上 pytest 既有的 `tmp_path`、`monkeypatch` |
| 第 29 行 | 前半段 `"v2/data/products.json" in before` **保留**；後半段「本機必須已有 `output/qr` 檔案」改由下表的 ①～③ 取代 |
| 第 34 行之後 | 新增「真實 `output/qr` 目錄存在與否前後不變」的斷言 |

**修改前後的測試流程**

| | 修改前 | 修改後 |
|---|---|---|
| 確認快照會看到 output/qr | 依賴本機已有的歷史 QR 檔（第 29 行） | **①** 在 `tmp_path/root/output/qr` 用 `gen_qr.generate()` 產生真實的 QR PNG／SVG，再用同一個 `_tree_hashes()` 確認：產生的檔案會被看到；修改 PNG 會被看到（雜湊改變）；再產生另一筆時，新增的檔案也會被看到。所以不依賴任何歷史檔案，就能證明偵測能力 |
| 確認保護的是真實路徑 | 隱含在 ROOT 的掃描中 | **②** `assert gen_qr.DEFAULT_OUT_DIR == ROOT / "output" / "qr"`：被監看的位置就是共用 Generator 的真實預設輸出路徑，不是與產品無關的暫存目錄 |
| 禁止寫入真實 QR 輸出 | 只靠前後快照比對 | **③** 用 `monkeypatch` 把 `gen_qr.generate` 換成「被呼叫就立刻斷言失敗」的函式，然後執行原本的 30 次 `build_layout()`。只要標籤產生器嘗試用這個函式寫入真實 `output/qr`，測試就會失敗 |
| 前後快照 | `_tree_hashes()` 前後相同 | 不變：ROOT 下 5 個保護目錄的快照前後完全相同。開發環境中，本機 14 個 QR 檔仍然在快照中，修改或刪除都會被發現 |
| 目錄不被建立 | 無 | 新增：真實 `output/qr` 目錄是否存在，前後必須相同。乾淨環境中不能因為測試而產生這個目錄 |
| `v2/data/products.json` 必須在快照中 | 有 | 保留 |

**符合你的各項要求**

- 測試 ID 不變：`labelgen/tests/test_isolation.py::test_no_writes_to_data_qr_output_or_evidence`。
- 測試數量不變：沒有新增或刪除任何測試（Labelgen 904、Full 1475）。
- 隔離驗證的目的保留，而且更嚴格：
  - 用 ① 證明偵測能力。
  - ② 證明監看的是真實路徑。
  - ③ 直接禁止唯一的寫入函式。
  - 快照比對和目錄存在性兩項檢查也都保留。
- 沒有直接把「沒有檔案」當作通過：乾淨環境中，測試必須先在暫存目錄中證明「有檔案時一定偵測得到」，再確認真實路徑沒有被寫入。
- 沒有使用 SKIP、XFAIL、Warning filter；也沒有複製歷史 QR 檔。
- 不修改：正式 `output/qr`、14 個 V1 QR 檔、產品程式、`tools/gen_qr.py`（`test_gen_qr_unchanged` 仍會檢查它的雜湊 590953e4…）、`.gitignore`。
- 原有第 29 行後半段被移除。它是造成依賴的前提斷言，不是驗證本身；原本想確保的「有涵蓋 output/qr」改由 ①②③ 提供，標準沒有降低。

## 5. 乾淨環境的驗收方式（C6-C2 經授權後執行）

1. 套用 `proposed_test_isolation.diff`。保存修改前的原檔、SHA256 和完整 diff。
2. **開發環境**（有本機 `output/qr`）：
   - 執行 `labelgen/tests/test_isolation.py`，以及 V1、V2、Labelgen、Full、嚴格 Unraisable 模式。
   - 要求：1475 項、測試 ID 和 C4 基準完全相同、0 FAIL、0 SKIP、沒有新的 Warning 類型。
   - 確認本機 14 個 QR 檔的 SHA256 前後相同。
3. **Repository 外的乾淨候選環境**：`git archive HEAD` 加上 Commit A／B 的最終 Freeze 檔案，**不放入** `output/`。
   - 要求：V1 199、V2 372、Labelgen 904、Full 1475、嚴格 Unraisable 1475、pip check 正常。
   - 確認候選環境中測試前後都沒有 `output/qr` 目錄。
4. **負向確認**（調查用，不寫入 repo）：在候選環境的複本中，暫時讓 `build_layout` 呼叫 `gen_qr.generate`，或寫入一個檔案到 `output/qr`，確認測試會失敗；確認後丟棄這個複本。這一步證明修正後的測試真的能抓到問題。是否執行由你決定。

## 6. 提交清單數量核對（3,777 與 3,800 的差異）

| 項目 | 數量 | 說明 |
|---|---|---|
| C6-C1 盤點當下實際存在的項目 | 3,777 | `git status -uall` |
| 其中預計提交（已存在） | 129 | A 56＋B 7＋C 66 |
| 其中不提交（已存在） | 3,648 | not_committed.tsv |
| 後續預計新增、列在 Commit C 的項目 | 23 | C6-C1 摘要 6（清單產生後才寫入）＋C6-C2／C3 的報告與索引 6＋去識別化副本 11 |
| 候選提交合計 | 152 | 129＋23 |
| 152＋3,648 | 3,800 | ＝3,777（當下存在）＋23（未來新增），**差異完全來自未來新增的項目** |
| 預計原地修改、數量不變的檔案 | 2～3 | README.md、labelgen/docs/PRINT.md（已原則接受）；`labelgen/tests/test_isolation.py`（若核准第 4 節） |

**目前（本報告撰寫時）git status 共 3,798 個項目：** 3,777，加上已寫入的 C6-C1 摘要 6 個、C6-C1 的非提交檔案 8 個，以及本分析的 7 個。

**C6-C2 最終 Freeze 時的處理：**

- 依當時實際存在的檔案重新產生 A／B／C／不提交清單。
- 每個檔案只能有一個分類，三組清單不重疊。
- 檔案數和容量要能互相核對。
- SHA256 以最終的實際檔案為準；修改過的 README、PRINT.md、test_isolation.py 會重新計算。

## 7. 系統字型（執行環境依賴）在文件中的記錄

| 項目 | 現有文件 | 判定 |
|---|---|---|
| 字型名稱 | README「環境需求」：Noto Sans TC，預設 `C:\Windows\Fonts\NotoSansTC-VF.ttf`；DESIGN §3、WEB §1 也有 | 已記錄 |
| 不納入 Git | README：「字型檔不放在 Repository 中」；DESIGN §3 | 已記錄 |
| 指定其他字型 | `FIA01_LABELGEN_FONT`、`FIA01_LABELGEN_FONT_INDEX`（README 環境變數表） | 已記錄 |
| 缺少字型時的產品行為 | DESIGN §6.1：`FontUnavailableError`；WEB 錯誤碼：`FONT_UNAVAILABLE` 503；沒有替代字型 | 已記錄 |
| 字型辨識與驗證 | DESIGN §6.1：用 cmap 檢查缺字、Variable font 明確使用 Regular／Bold；LabelLayout 和 manifest 記錄 `font_sha256` | 大致記錄。**缺：** 沒有寫出驗收時使用的字型 SHA256（`c6481c5d…`）。C4／C5 的逐 byte 輸出比對都以這個字型檔為前提，換成其他版本的字型，輸出會不同 |
| 測試對字型的需求 | 沒有記錄 | **缺：** `labelgen/tests/conftest.py:31-32` 只檢查**預設路徑**的字型，不使用 `FIA01_LABELGEN_FONT`；缺少時以「required system font missing … (no fallback by design)」直接 FAIL，不會 SKIP |
| 取得或安裝前提 | 只寫是 Windows 系統字型 | **缺：** 沒有說明必須事先存在於系統、本專案不提供也不安裝字型。字型實際來源（Windows 內建或另外安裝）無法從 Repository 確認，所以不會在文件中推測 |

**建議補充的文件內容（需要你核准，不在已核准的兩處修改中）：** README「環境需求」和「執行測試」各加一行：

- 「Label Generator 與其測試需要系統中已有 `C:\Windows\Fonts\NotoSansTC-VF.ttf`（驗收時的 SHA256 為 `c6481c5d93420aea…`）。本專案不提供、不安裝字型；不同版本的字型會使輸出和逐 byte 比對結果不同。」
- 「測試只使用預設路徑的字型（不讀取 `FIA01_LABELGEN_FONT`），缺少時相關測試會直接 FAIL（設計上沒有替代字型）。」

## 8. 執行中的 Server 程序

- 8001、8002 的監聽程序（2026-11-30 17:43 啟動，不是本 session 啟動）仍在執行，本次沒有停止、重啟或修改。
- 調查環境的測試全部使用 TestClient，在 Repository 外的暫時目錄執行，不連到這些 Server。
- 修改前後的完整性比對確認，Repository 中沒有任何檔案被改變。
- C6-C2 正式執行備份和離線測試前，會再確認一次這些程序不會改變待驗證的檔案；發現有影響時就 STOP。

## 9. 需要你確認的事項

1. 第 4 節的最小測試修正方案（`proposed_test_isolation.diff`，1 個檔案，＋29／−5 行，測試 ID 與數量都不變）是否核准。
2. 第 5 節第 4 點的負向確認是否要執行（只在 Repository 外的複本中進行）。
3. 第 7 節的兩行字型說明是否加入 README。若核准，和已原則接受的兩處文件修改一起在 C6-C2 執行。
4. 確認 C6-C2 的執行順序維持你在第 10 節列出的 14 個步驟。測試修正放在「建立外部備份並驗證」之後，讓備份保存修改前的狀態。

## 10. 已知限制及 V3 狀態

- 原有的已知限制都維持原判。
- 實體列印、手機掃碼、正式產品資料、正式 URL、正式部署都不列為 Demo 已通過的項目。
- D21 維持 DEFERRED／NON-BLOCKING。V3 維持 HOLD。

## 11. 證據清單

| 路徑 | 內容 | 建議 |
|---|---|---|
| C6C2_PRE_ANALYSIS_REPORT.md | 本報告 | Commit C 候選 |
| proposed_test_isolation.diff | 最小修正方案的完整 diff（未套用） | Commit C 候選 |
| clean_probe/pytest_full_probe.raw.bin、probe_summary.txt | 調查環境的實際測試輸出（1474 passed、1 failed） | 外部（摘要可列入索引） |
| state_before.json、integrity_before.txt、state_after.json、integrity_after.txt | 完整性 | 外部 |
| tools/c6c2pre_clean_probe.py、c6c2pre_state.py、c0_state.py | 工具 | 外部（決策 2） |
| SHA256SUMS.txt、FILES.txt | 索引 | Commit C 候選 |
