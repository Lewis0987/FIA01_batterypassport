# FIA01 V1 Demo — Phase 1C Testing & Verification 報告

日期：2026-11-27　環境：Windows 11、Python 3.14.7（`.venv`）、Chrome 156.0.8078.81、Edge 158.0.4370.33

## 證據檔案（本目錄）

| 檔案 | 內容 |
|---|---|
| `pytest_pretest.txt`／`pytest_final.txt` | C-02／C-12 完整 pytest 輸出 |
| `sha256_pre.txt`／`sha256_post.txt` | C-01／C-11 SHA256 |
| `server_run1.log` | 正式 Demo 資料 Server（PID 30508）完整 log |
| `server_run2_fixture.log` | 暫存 Fixture Server（PID 20604）完整 log |
| `server_run3_invalid_startup.log` | 無效資料啟動被拒（T-01 實機） |
| `http_checks_run1.txt` | C-04／C-05／C-07／C-10 實際 HTTP 檢查（56 項） |
| `c08_data_update.txt` | C-08 資料更新及恢復步驟 |
| `screenshots/rwd_*.png` | 有效 RWD／錯誤頁截圖（iframe 精確 viewport） |
| `screenshots/label_*_{768,1280,1920}.png` | 有效直接截圖 |
| `screenshots/qr_*.png` | SVG／PNG 瀏覽器渲染截圖 |
| `screenshots/INVALID_cropped504_*.png` | **無效**截圖（Chrome 最小 viewport 504px 造成裁切），僅保留作為紀錄，不作驗收依據 |

## 主要結果

- Pre-test／Final Regression：199 passed、0 failed、0 skipped、1 warning（StarletteDeprecationWarning，與 Baseline 相同）；測試 ID 完全一致。
- pip check：No broken requirements found（前後兩次）。
- 實際 HTTP 檢查：56 項中 55 PASS、1 項與預期不符（`GET /static` → 307 → `/static/` 404，無資料外洩）。
- C-08 資料更新及恢復：14 步驟全部 PASS，Server PID 20604 全程不變。
- SVG Browser Rendering：Chrome 及 Edge 實際渲染皆可解碼；Chrome 渲染之 PNG 及 SVG 模組矩陣與 Segno 完全一致，Quiet Zone 完整。
- SHA256：除 README.md（授權中文化）外，所有原有檔案未變更。另發現非本次操作建立的 `.git` 目錄（見下方）。

## 觀察事項

1. `/static` 回 307 轉址至 `/static/`（Starlette Mount 預設行為），轉址後 404，無內容外洩。pytest D-15 中 `/static` 案例因 TestClient 預設跟隨轉址而判定 404。
2. Headless Chrome 在 Windows 的最小 viewport 為 504px，`--window-size=360` 會產生裁切截圖；改以 iframe 指定寬度取得實際 360／390px viewport 渲染。
3. 專案目錄於 17:45 出現 `.git`（SourceTree），含 commit `b72eab1 "git init"`（17:47），無 remote。非本次 Phase 1C 操作，未做任何變更。
4. `requirements-lock.txt` 為 LF 換行，`pip freeze` 輸出為 CRLF；套件內容逐行一致。
5. controller 回報 `rc=3`：uvicorn 完成優雅關閉後重新觸發 SIGBREAK，Windows CRT 預設以 exit code 3 結束；log 顯示完整 shutdown 流程。
6. HTTP 500 僅能透過 TestClient 注入驗證；實際 Server 的 500 未測試（未新增對外測試路由）。
