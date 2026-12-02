# FIA01 V2-C Demo — 已知限制清單（C6-A 時點，2026-11-30）

以下判定沿用 C3～C5 的驗收結果，C6-A 沒有改判任何一項。各項在文件中的位置附在括號內。

| 項目 | 狀態 | 文件位置 |
|---|---|---|
| 實體印表機列印 | PENDING | README 已知限制、WEB.md §6 與 §7、PRINT.md §1 與 §4、RENDERING.md §7 |
| 手機掃描實體標籤 | PENDING（電腦上的 QR 解碼和瀏覽器開啟網址不等於實體手機掃碼） | README、WEB.md §7、PRINT.md §4、RENDERING.md §7 |
| 真實 60 秒逾時 | NOT TESTED | README、WEB.md §7、BATCH.md §6 |
| 記憶體峰值 | NOT TESTED | README、WEB.md §7、BATCH.md §6 |
| Runtime 下載中途失敗 | 以模擬回應驗證 | README、WEB.md §7 |
| Ctrl+P 實際按鍵 | 以等效方式驗證（Chrome 列印管線） | README、WEB.md §7、PRINT.md §1 與 §4 |
| O2 中文詳細技術錯誤翻譯 | DEFERRED（錯誤 `details` 只有英文） | README、WEB.md §3 與 §7 |
| 四項 PDF 渲染 NG | MEASUREMENT LIMITATION（Chrome PDF 檢視器把頁面尺寸 floor 到整數 CSS px；原始 NG 保留） | README、RENDERING.md §7、PRINT.md §4、WEB.md §7 |
| 五份來源不明 PDF | 不納入正式驗收 | README、PRINT.md §4、WEB.md §7 |
| V1／V2 favicon 404 | 既有行為，未修正 | README、WEB.md §7 |
| 正式產品資訊及圖片 | 待取得 | README（後續正式資訊導入、已知限制） |
| 正式 Server URL | 待取得 | README |
| 正式標籤規格 | 待確認 | README、TEMPLATES_AC.md |
| 正式部署、LAN／WAN 環境 | 待規劃 | README |
| StarletteDeprecationWarning | 既有 Warning（httpx 與 starlette.testclient），不影響測試結果；見 F-19 | README（執行測試、已知限制）、WEB.md §7 |
| 大量筆數壓力測試 | 未執行（驗收只用 5 筆 Demo 資料） | BATCH.md §6 與 §11 |
| V1／V2 Web App 子路徑部署 | 尚未實作；BASE_URL 的路徑前綴只是網址組成 | README（產生 QR Code、後續正式資訊導入） |
