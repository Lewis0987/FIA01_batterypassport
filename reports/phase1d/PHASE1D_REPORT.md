# FIA01 V1 Demo — Phase 1D Physical Demo & Acceptance 報告

日期：2026-11-28　環境：Windows 11 Pro 10.0.26200、Python 3.14.7（`.venv`）

> 判定原則：只有取得實際證據的項目才標示 PASS。沒有證據的項目標示 **NOT VERIFIED**。

## 證據檔案（本目錄）

| 檔案 | 內容 |
|---|---|
| `sha256_pre.txt`／`sha256_post.txt` | 測試前／後 SHA256（排除 `.venv`、`.git`、`reports/`、`__pycache__`；post 另排除 `output/`） |
| `sha256_qr.txt` | `output/qr/` 及 `output/qr/phase1d/` QR 檔案 SHA256 |
| `pytest_final.txt` | Final Regression 完整輸出 |
| `pip_check.txt` | pip check 輸出 |
| `qr_sheet.html` | LAN QR 總覽頁 |

## 1. 網路環境（D-01 Preflight，唯讀）

- Wi-Fi SSID `ETICA`，設定檔 `ETICA 6`。`Get-NetConnectionProfile` 顯示為 Private。IPv4 192.168.128.234/24（DHCP），閘道 192.168.128.1。
- `HNetCfg.FwPolicy2.CurrentProfileTypes` = 4（**Public**），與 Wi-Fi 的 Private 判定不一致。見第 11 節。

## 2. Server 啟動及監聽

- 本報告作者（Claude）在 Phase 1D **未啟動任何 LAN Server**。
- 原因：啟動前的唯讀確認發現防火牆規則不一致（非管理員 shell 看不到暫時規則；之後由使用者確認規則為 Inactive／ProfileInactive），因此依指示 STOP，維持 HOLD。
- 本目錄沒有 Phase 1D 的 Server log、PID 或監聽紀錄。

## 3. LAN QR 輸出

- `output/qr/phase1d/`：04158–04162 及 0000000-00000，各有 PNG 與 SVG，共 12 檔。
- Base URL `http://192.168.128.234:8000`。產生時已全部實際解碼，與預期網址一致（PASS）。
- 原 localhost QR（`output/qr/FIA01_9875513-04158.png`／`.svg`）SHA256 不變。

## 4–10. 實體手機測試

| 項目 | 狀態 | 依據 |
|---|---|---|
| 手機掃描（iOS Safari） | NOT VERIFIED | 沒有掃描結果、截圖或 Server access log |
| 手機掃描（Android Chrome） | NOT VERIFIED | 同上 |
| 手機標籤畫面 | NOT VERIFIED | 同上 |
| 語言切換（手機） | NOT VERIFIED | 同上。自動化測試 T-08 與 Phase 1C 實機 HTTP 為 PASS |
| 手機 RWD | NOT VERIFIED | Phase 1C 以 iframe 精確 360／390px 驗證為 PASS |
| 同一 QR 資料更新（Run 2） | NOT VERIFIED | 未建立 Run 2 Fixture、未啟動 Server。Phase 1C C-08 於 127.0.0.1 為 PASS |
| 實體 404／503 | NOT VERIFIED | Phase 1C 實機 HTTP 為 PASS |

使用者表示「Phase 1D 實體測試已操作完成」，但本次沒有收到各平台的實際結果或截圖，Phase 1D 也沒有任何 Server log，因此以上項目無法判定 PASS。

## 11. 網路與防火牆觀察（保留紀錄，不再擴大追查）

**已確認事實**

- 原有 Python314 `python.exe` Inbound Allow 規則共 2 條（TCP、UDP，`Query User{…}`），僅套用 Public，維持原狀。
- 暫時規則 `FIA01-V1-Demo-TCP8000-Temp` 由使用者以管理員權限建立。
  - 設定：Profile Private、TCP 8000、LocalAddress 192.168.128.234、RemoteAddress 192.168.128.0/24、Program Python314 `python.exe`。
  - 狀態：PrimaryStatus Inactive、EnforcementStatus ProfileInactive（使用者查詢結果）。
- 作用中的 Firewall Profile 為 Public（4）。連線設定檔顯示為 Private。
- 存在的介面：vEthernet (Default Switch)、vEthernet (WSL (Hyper-V firewall))。

**可能原因（未驗證）**

- Firewall 作用中 Profile 與 NLA 判定不同步，或受虛擬網路介面影響。
- 依使用者指示，不直接認定是 Hyper-V 或 WSL 造成。

**尚未驗證**

- 根本原因。
- 若綁定 192.168.128.234:8000，既有 Public Allow 規則實際涵蓋的範圍（非管理員無法讀取 Port、Address 篩選條件）。

**建議**：由公司 IT 確認 Profile 判定差異，或改用獨立且受控的測試網路。

## 12. 停止及清理（2026-11-28 唯讀確認）

| 項目 | 結果 |
|---|---|
| 暫時規則 PersistentStore／ActiveStore | 不存在（`Get-NetFirewallRule`、ActiveStore 篩選、`netsh` 皆無） — PASS |
| 其他既有規則 | Python314 2 條 Public Allow、FIA01_ShopFloor_LocalController 2 條 Block 維持原狀；Inbound 390 條（與移除前相同），全部 652 條 — PASS |
| 測試 Server | 沒有 uvicorn 或 FIA01 程序 — PASS |
| Port 8000 | 已釋放（無任何連線） — PASS |
| 殘留程序 | 無本專案程序 — PASS（見下方說明） |
| 暫存 Fixture | Phase 1D 未建立；專案內只有 `data/products.json`；`FIA01_DATA_FILE` 未設定 — PASS |
| `data/products.json` | SHA256 a18b5f53…678f，與 Baseline 相同 — PASS |

說明：現存的 python 程序有兩個，都與本專案無關。

- PID 46216：NSSM 服務，2026-11-27 10:37 啟動，早於本專案任何 Server 操作。
- PID 59328：`d:/Crawler Sample/test/device_control_menu.py`。

## 13. Final Regression

- pytest：**199 passed, 0 failed, 0 skipped, 1 warning**（StarletteDeprecationWarning，F-19），rc=0。測試 ID 與 Phase 1C Final 完全一致。
- `pip check`：No broken requirements found。

## 14. SHA256 一致性

- 24 個專案檔案中，只有 `README.md` 不同：57f084dc… → 89b6f03f…。這是已授權的 F-20 補充。
- 原 localhost QR 2 檔不變。

## 15. D-01～D-15 最終狀態

| ID | 項目 | 狀態 |
|---|---|---|
| D-01 | QR Code Generator（PNG／SVG 解碼） | PASS（自動化 + Phase 1C 瀏覽器渲染 + Phase 1D LAN QR 解碼） |
| D-02 | 手機掃描 | **NOT VERIFIED**（實體部分缺證據） |
| D-03 | URL Routing（全部 5 筆） | PASS |
| D-04 | Label Date yyyy-mm-dd | PASS |
| D-05 | Voltage N V／保留精度 | PASS |
| D-06 | UL Information Placeholder | PASS |
| D-07 | RWD | PASS（桌面／iframe 模擬）；實體手機 **NOT VERIFIED** |
| D-08 | Invalid S/N → 404 | PASS |
| D-09 | Data Update（同 URL） | PASS（Phase 1C C-08）；實體手機同一 QR **NOT VERIFIED** |
| D-10 | Data Separation | PASS |
| D-11 | Invalid ProductType → 404 | PASS |
| D-12 | Duplicate Key | PASS |
| D-13 | Configurable BASE_URL | PASS |
| D-14 | Invalid Data | PASS |
| D-15 | Data Exposure | PASS with observation（F-20） |

## 16. T-01～T-12 最終狀態

T-01～T-12：全部 PASS（自動化；T-01、T-02、T-03 另有 Phase 1C 實機驗證）。實際 Server 的 HTTP 500 未測試（只以 TestClient 注入驗證）。

## 17. DEFERRED

F-01 Label Date 定義 · F-02 Voltage 定義 · F-03 S/N 規則 · F-04 FIA01 分類 · F-05 UL 資料 · F-06 適用法規 · F-07 正式網域 · F-08 Server 作業系統 · F-09 資料來源 · F-10 Database · F-11 MES · F-12 WAN／LAN · F-13 標籤尺寸 · F-14 QR Code 印製規格 · F-15 Logo／品牌規範 · F-16 公開資料範圍及安全性 · F-17 Atomic Write／資料版本管理 · F-18 其他 UL 狀態 · F-19 Starlette TestClient／httpx 棄用 · F-20 StaticFiles 307 轉址行為。

## 18. V1 Demo 最終判定

**CONDITIONAL ACCEPTANCE — 實體手機驗收 NOT VERIFIED**

- 軟體功能、資料驗證、錯誤處理、安全標頭、QR 產生、回歸測試及清理：證據完整，全部 PASS。
- D-02、D-07（實體）、D-09（實體）及 iOS／Android 個別結果：Phase 1D 沒有任何 LAN Server 執行紀錄或手機證據，不判定 PASS。
- 若要轉為完整 ACCEPTED，需要以下其中一種：
  - 補提供各平台的實際結果及截圖；或
  - 在 Firewall Profile 問題處理後（IT 確認或受控測試網路），重新執行 D-02、D-04、D-05。
