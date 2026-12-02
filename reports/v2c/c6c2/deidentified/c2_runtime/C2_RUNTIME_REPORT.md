> **去識別化副本（V2-C C6-C2）**：本檔是 `reports/v2c/c2_runtime/C2_RUNTIME_REPORT.md` 的去識別化副本，不是原始證據。
> 原檔：16177 bytes，SHA256 `61ac0e7ccc006ffb7a1781dfaf9247e412f1abb0e900bdacf6c93fc1029b4912`；原檔完整保留在原位置及外部備份 `FIA01_V2C_c2_runtime.zip`，不納入 Git。
> 只把本機路徑、使用者名稱、印表機名稱及其他本機程式名稱換成一般描述（共 1 行）；測試數據、技術事實、驗收判定及原始 NG 均未修改。
> 本副本自身的 SHA256 記錄在 `reports/v2c/c6c2/deidentified/SHA256SUMS.txt`。

# FIA01 V2-C C2 — Runtime Verification 報告

- 日期：2026-11-29（10:36～11:05）
- 基準：`feature/v2-demo` @ `cb1bcbc`；HEAD、分支、refs、local config 不變
- 範圍：
  - 實際啟動 V2 產品頁（127.0.0.1:8001）和 Label Generator（127.0.0.1:8002）。
  - 用本機既有的 Chrome 156.0.8078.81、Edge 158.0.4370.45（headless 模式，透過 CDP 自動操作），以及實際 HTTP 請求驗收。
- 未執行：
  - 修改程式、測試、文件、正式產品資料。
  - 安裝套件、Git 寫入、修改 Firewall／網路、LAN／WAN、印表機、C3～C6。
- 結論：
  - 功能、一致性、競態、安全、RWD、SVG／PDF 實際渲染都符合要求。
  - 發現 2 個介面缺陷（F2、F3）、1 個輕微問題（F1）、2 個觀察事項（O1、O2），都未修改，依授權第 9 節 STOP。

## 1. 啟動前檢查與 Server

| 項目 | 結果 | 證據 |
|---|---|---|
| 第 1 次檢查 | 8001／8002 已有非本次啟動的程序（PID 59484／37968），幾秒後自行結束 → STOP 回報 | precheck/port_check_01_conflict.txt |
| 第 2 次檢查 | 使用者重新啟動的 Server（PID 60852／1824）→ 再次 STOP，詢問使用者；使用者停止後才繼續 | precheck/port_check_02_user_servers.txt |
| 驗收前完整性 | 受保護 2204 檔、labelgen 45 檔＝C2 FILES.txt、C0／C1-B／C1-B 最佳化／C1-AC／C2 證據＝SHA256SUMS、products.json SHA256 c3dcf2a4… | state_before.json、integrity_before.txt |
| 啟動 | `.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001`、`.venv\Scripts\python.exe -m labelgen.web`；只監聽 127.0.0.1 | server/run1_processes.txt |

8002 在驗收中依序啟動 6 次（run1～run6）：
- run2～run5 用於重啟識別碼測試。
- run6 使用暫存 fixture。

每次的指令、PID、Log 都在 `server/`（`run*_pids.json`、`run*_labelgen_8002.*.log`、`stop_log.txt`）。
- 停止的對象只有這些紀錄中的 PID。
- 結束時 8000～8002 沒有程序在監聽，也沒有殘留的測試瀏覽器或 Node 程序。

## 2. 結果摘要

| 項目 | 結果 | 證據 |
|---|---|---|
| HTTP 實測（主要） | 153 項：150 OK、3 NG（都是工具預期錯誤或觀察事項，見第 6 節） | http/http_main.tsv、http_main.jsonl |
| HTTP 補充 | 5／5 OK | http/http_supp.tsv |
| HTTP 一致性 | 42 個情境：預覽 PNG＝下載 PNG＝核心輸出；SVG、PDF＝核心輸出；單獨 QR＝gen_qr；QR 解碼＝8001 產品頁且頁面 200 | http/http_consistency.tsv |
| HTTP 重啟 | 3／3 OK：舊程序的識別碼 → 409；重新預覽 → 200 | http/http_restart.tsv |
| HTTP 資料更新（fixture） | 預覽後修改 fixture → 409 data_changed；重新預覽 → 新資料版本，輸出＝核心輸出。另有 1 項是工具預期錯誤 | http/http_fixture.tsv |
| Chrome／Edge 功能 | 各 58 項：57 OK、1 NG（Console 中的 favicon 404，F1） | browser/*_try1/func/checks.tsv |
| Chrome／Edge RWD | 各 51 項：50 OK、1 NG（同 F1）；各 30 張截圖 | browser/*_try1/rwd/ |
| 重啟（瀏覽器） | 正確拒絕、不下載、自動重新預覽，但 409 訊息只顯示約 0.3 秒（F3） | browser/*_try3/restart/ |
| 資料更新（瀏覽器） | 同上；重新預覽後是新資料，下載正確（F3） | browser/*_try3/fixture/ |
| 瀏覽器輸出一致性 | 96／96 OK：頁面上的預覽圖和 45 個下載檔都與核心 Renderer、gen_qr 逐 byte 相同 | browser_consistency.tsv、downloads_SHA256.txt |
| SVG／PDF 實際渲染 | 16 份：尺寸 16／16、QR 解碼 16／16；像素門檻 9 OK、7 NG，疊圖確認只有反鋸齒邊緣差異（見第 5 節） | render/ |
| 驗收後完整性 | 全部 OK | state_after.json、integrity_after.txt |

## 3. 功能驗收（Chrome、Edge 結果相同）

- **頁面與語言：** 英文、繁體中文介面都能正常開啟；語言連結可以切換。
- **產品：** 5 筆產品，Mock 提示正常。
  - 搜尋「4160」只剩 04160；搜尋「zzz」顯示無符合項目，且沒有預覽、停用下載；清除搜尋後恢復 5 筆。
- **版型：**
  - A／B／C 切換時套用各自的預設欄位，尺寸文字正確。
  - 預覽比例：A 1.502、B 1.250、C 0.500。
- **DPI 與語言：** 203／300／600 DPI；中英文標籤。
- **欄位：** 自訂欄位、恢復版型預設。
- **N/A、NONE、零值（04161）：**
  - 隱藏 N/A 時省略 N/A 欄位；NONE 欄位和有效零值（label_version「0」）照常印出。
  - 顯示 N/A 時全部印出。
- **BASE_URL：**
  - 自訂 `http://127.0.0.1:8001` 後，網址跟著改變。
  - 無效網址顯示 INVALID_REQUEST。
  - 200 字的網址在 C 版型顯示 QR module 警告，在 A 版型則是 QR_TOO_DENSE。
- **完整流程**（4 組，涵蓋 A／B／C、中英文、203／300／600 DPI）：選擇產品 → 設定版型 → 預覽 → 下載 5 種格式 → 複製網址 → 開啟產品頁。
  - 下載全部完成，內容與核心輸出一致。
  - 剪貼簿內容＝產品網址。
  - 產品頁在新分頁開啟，網址是 `http://localhost:8001/FIA01/<S/N>`，頁面含有該 S/N，且 opener 為 null。
- **QR 內容：** 一律指向 8001 的產品資訊頁（42 個 HTTP 情境、全部下載和渲染結果），沒有任何一個指向 8002。

## 4. 預覽一致性與前端競態

- **立即失效：** 設定一改，預覽立刻標示失效；下載、複製、開啟都停用，開啟連結也沒有 href。
- **debounce 期間：** 這時按下載不會產生檔案。
- **快速切換：** 14 次快速變更（產品、版型、DPI、語言、欄位），實際送出 6 個預覽請求，最後顯示的預覽＝最終設定的預覽。
- **回應順序對調：** 用 CDP Fetch 攔截，先放行較新的回應（B 版型），再放行較舊的回應（C 版型），較舊的回應被忽略，畫面仍是 B。
- **回應尚未到達時：** 預覽維持失效、下載停用；回應到達後才套用。
- **預覽失敗時：** 例如排版溢出，預覽圖會清除、下載停用；點按下載按鈕不會產生任何下載。
- **Server 重新啟動或資料更新後：** 舊識別碼一律 409，不會下載到舊標籤；會自動重新預覽，再按下載才取得正確檔案（提示時間問題見 F3）。
- **資料更新測試：** 只修改暫存 fixture（repo 外，scratchpad/fixture/fx.json）。
  - fixture 原始 SHA256 c3dcf2a4…（＝products.json），修改後 1361df73…，修改內容是 04158 的 model 改為 `MOCK-MODEL-A1-UPD`。
  - 正式 products.json 全程不變。

## 5. SVG／PDF 實際瀏覽器渲染

- 對象：flow1～4 從 UI 下載的 SVG、PDF（A zh-TW 203、B en 300、C en 600、C zh-TW 300），分別在 Chrome 和 Edge 實際開啟。
- **SVG：** 用 file:// 開啟，以約 300 DPI（deviceScaleFactor 300/96）截圖。
  - 中文、英文文字都由瀏覽器用系統的 Noto Sans TC 繪製，沒有缺字。
  - 尺寸是 60.00×40.00、100.00×80.00、50.00×100.00 mm（CSS 96 px/in）。
- **PDF：** 最佳化後的 PDF 在 Chrome、Edge 的內建 PDF 檢視器都能正常開啟（zoom 100 和 300）。
  - 量測頁面尺寸，誤差都在 ±0.3 mm 內：A 59.80～60.06×39.95、B 99.75～100.28×79.90～80.17、C 49.74～50.27×99.75～100.28 mm。
  - 沒有裁切、缺字或錯位。
- **QR：** 渲染結果的 QR 解碼 16／16 正確。
- **與 PNG 下載檔比對：** 7 份低於自訂門檻（差異像素 < 2%、dark IoU > 0.9、四象限 IoU > 0.85）。原判定保留在 render_check.tsv。
  - 用疊圖（render/overlay/，紅＝只有渲染有、藍＝只有 PNG 有）檢視，差異都是 1～2 px 的文字和 module 邊緣。
  - 原因是瀏覽器字型引擎的反鋸齒，以及 Edge PDF 頁框裁切差約 1 px；沒有文字位移、缺字或裁切。
  - 判定：實際渲染正確。這是我的人工檢視結論，不是自動門檻的判定。
- 截圖：render/chrome_try1/、render/edge_try1/（共 24 張）。

## 6. 發現的問題與觀察（都未修改，等待確認）

### F1（輕微）：favicon.ico 404，Console 出現資源錯誤
- **重現：** 用 Chrome 或 Edge 開啟 http://127.0.0.1:8002/，瀏覽器自動請求 /favicon.ico，得到 404，Console 出現 `Failed to load resource … 404 … /favicon.ico`。
- **影響：** 只有 Console 訊息，功能和安全都不受影響。
  - 其他 Console 錯誤都是刻意觸發的錯誤情境（400／404／409／422）造成的資源載入紀錄。
  - 沒有 CSP 違規，也沒有 JavaScript 例外。
- **最小修正：** index.html 的 `<head>` 加 `<link rel="icon" href="data:,">`（CSP 的 img-src 已允許 data:）。

### F2（介面缺陷）：「複製」按鈕的文字錯誤，並露出記憶體位址
- **重現：** 開啟 http://127.0.0.1:8002/ 或 ?ui=zh-TW，「複製」按鈕顯示 `<built-in method copy of dict object at 0x00000240356824C0>`。
  - 中英文介面都一樣；HTTP 回應的 HTML 中也是這段文字（http_main.jsonl）。
  - 截圖：browser/*_try1/rwd/screenshots/rwd_en_B_1280.png、rwd_zh-TW_B_360.png 等。
- **原因：** templates/index.html 的 `{{ t.copy }}` 被 Jinja 解析成 Python dict 的 `copy` 方法，而不是 `"copy"` 這個 key。其他 key 都沒有和 dict 方法同名。
- **影響：** 按鈕文字錯誤；複製功能本身正常（剪貼簿測試 OK）。露出的程序記憶體位址屬於低風險的資訊揭露。C2 的 TestClient 測試沒有檢查這段文字。
- **最小修正：**
  - index.html 改為 `{{ t["copy"] }}`（1 行）。
  - test_web_c2.py 加一項測試：頁面包含「Copy／複製」，且沒有 `built-in method`。

### F3（介面缺陷）：409 訊息只顯示約 0.3 秒；重啟時的原因文字不正確
- **重現：**
  - 預覽後重新啟動 8002，或修改資料（fixture），再按下載。
  - 伺服器回 409，畫面在 56～111 ms 時顯示 PREVIEW_STALE 訊息，約 330～370 ms 後自動重新預覽成功，訊息被清除。
  - 使用者沒有拿到檔案，畫面上也看不到原因，必須再按一次。
  - 時間軸：browser/*_try3/{restart,fixture}/results.json 的 restart409／fixture409；訊息畫面：screenshots/*_409_message.png。
- **另外：** Server 重啟造成的 409，原因被判定為 `settings_changed`，訊息是「設定與預覽不同」，但使用者其實沒有改設定。
- **原因：**
  - app.js 的 `showPreview()` 會隱藏錯誤框並清除狀態文字。
  - service.py 只要資料雜湊相同，就把原因判定為 settings_changed（識別碼的金鑰在重啟後改變，屬於這種情況）。
- **影響：** 沒有安全或一致性問題（不會下載到舊標籤），但使用者會困惑。
- **最小修正（擇一，需要確認）：**
  - a) 前端：收到 409 後自動重新預覽時，保留一行持續顯示的狀態，例如「預覽已更新，請再按一次下載」（新增 i18n 字串）。
  - b) 伺服器：識別碼不符但資料和設定相同時，原因改為 `preview_expired`（預覽已失效，可能是伺服器重新啟動），並加中英文訊息。
  - 建議 a＋b 都做，並各補一項測試。

### O1（觀察）：前端送來的 data_sha256 沒有單獨比對
- 識別碼有效、但 data_sha256 錯誤時，伺服器仍回 200，檔案＝未變更資料的核心輸出（http_supp.tsv）。
- 是否允許下載由 HMAC 識別碼決定（內含伺服器重新計算的資料雜湊）；data_sha256 只用來選擇 409 的原因。不影響一致性。
- 可以選擇在 WEB.md 說明，或在下載時加一個明確比對。

### O2（觀察）：中文介面的錯誤詳細資訊是英文技術說明
- 例如 `field:rated_capacity: no space left in the field regions`（screenshots/11_zh_layout_overflow.png）。主要錯誤訊息已有中文。
- 可以留到後續改善。

### 工具問題（不是產品問題，原紀錄都保留）
- **http_main NG：**
  - 04161 的 N/A 欄位是 model，工具誤以為是 other_certifications。
  - 改版型時沿用 B 版型的欄位，在 C 版型溢出，所以是 422 而不是 409（正確的拒絕）。
  - 以上兩項由 http_supp.tsv 用正確的預期重新確認。
- **http_fixture NG：** 「fixture 雜湊 ≠ products.json」。fixture 剛複製時內容相同，是預期寫錯；Server 使用 fixture 已由 409 data_changed 和 products.json 不變證明。
- **chrome_try1/restart：** 第一次重啟測試卡住。原因是 Node 的 `execFileSync` 管道被新 Server 繼承；已停止該 Node 和瀏覽器，改用 `spawnSync(stdio: "ignore")`。只留下 restart_before.png。
  - 同樣原因讓一次 PowerShell 啟動 fixture Server 的指令進入背景，Server 停止後自行結束。
- **chrome_try2/restart NG：** 3 秒後才檢查錯誤訊息，錯過顯示時間；try3 改成連續觀察，因此發現 F3。
- **render_check 門檻：** 見第 5 節。

## 7. 安全（實際 HTTP 和瀏覽器）

- **Host：** 127.0.0.1:8002、localhost:8002 → 200；evil.example、127.0.0.1:8001、192.168.1.10:8002、127.0.0.1.evil.example:8002、0.0.0.0:8002 → 400。
- **POST 的 Origin 與格式：**
  - 沒有 Origin、Origin 為 null、其他網域、8001、https、Sec-Fetch-Site 為 cross-site → 403。
  - text/plain、表單 → 415；超過 8 KB → 413；同源 → 200。
- **CORS：** 所有回應（含 OPTIONS preflight）都沒有 Access-Control-* 標頭。
- **安全標頭：** 頁面、靜態檔、API、錯誤回應都有 no-store、nosniff、no-referrer、X-Frame-Options DENY、CSP；瀏覽器實際收到的標頭也確認了 no-store 和 CSP。
  - 下載回應是 attachment，CSP 為 `default-src 'none'; sandbox`。
- **其他端點：** /docs、/openapi.json、/redoc、路徑穿越（`..`、`%2e%2e`、`%2f`、`%5c`）、資料檔或原始碼路徑 → 404。
- **錯誤回應：** 不含路徑、Traceback 或字型路徑（F2 的記憶體位址除外，見上）。
- **Network：** 瀏覽器只連線 127.0.0.1:8002（產品頁分頁連 localhost:8001）、data:、blob:；remote IP 全部是 127.0.0.1；沒有 CDN 或外部連線。
- **Console：** 沒有 CSP 違規和 JavaScript 例外（F1 和刻意觸發的 4xx 除外）。
- **設定：** 沒有為了驗收放寬任何安全設定。

## 8. RWD（Chrome、Edge 結果相同）

- 寬度 360／390／600／768／960／1280／1920 px × 中英文介面 × A／B／C：
  - 沒有水平捲軸；元件沒有重疊或超出畫面。
  - 標籤預覽完整顯示在框內，比例正確（A 1.5、B 1.25、C 0.5）。
  - 按鈕和輸入欄都至少 44 px。
  - 960 px 以上左右排列，以下上下排列。
- 長網址（200 字）和錯誤訊息在 360／1920 px 都沒有破壞版面。
- 截圖：browser/chrome_try1/rwd/screenshots/、browser/edge_try1/rwd/screenshots/（各 30 張，檔名為 `rwd_<ui>_<template>_<width>.png`）。
- 功能截圖：browser/*_try1/func/screenshots/（中英文初始畫面、搜尋、版型、N/A、錯誤、完整流程、產品頁）。

## 9. 未驗證項目

- **headless 模式：** 驗收使用既有 Chrome、Edge 的 headless 模式，以 CDP 送出真實的滑鼠和鍵盤事件。`<select>` 是設定值後觸發 change 事件；剪貼簿使用授權的 clipboard 權限。
  - 有畫面視窗中的人工點選、作業系統下載對話框、實際的剪貼簿貼上：PENDING（人工驗收）。
- **實體列印、手機掃碼：** PENDING。
- **其他：** 沒有測試 Firefox 和行動裝置的實體瀏覽器。

## 10. 人工驗收方式（需要另行授權）

```powershell
cd <專案根目錄>
.venv\Scripts\python.exe -m uvicorn v2.app.main:app --host 127.0.0.1 --port 8001   # 視窗 1
.venv\Scripts\python.exe -m labelgen.web                                           # 視窗 2
```

開啟 http://127.0.0.1:8002/?ui=zh-TW，依下列步驟操作：

1. 選擇產品並搜尋。
2. 切換 A／B／C 版型和 DPI。
3. 預覽後下載 PNG、SVG、PDF 和單獨 QR。
4. 按「開啟產品資訊頁」，確認開啟 8001 的產品頁。
5. 確認 F2 的按鈕文字和 F3 的提示行為。

結束時在兩個視窗按 Ctrl+C。
