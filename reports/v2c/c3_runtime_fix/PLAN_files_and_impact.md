# C3 Runtime N1 最小修正 — 修改檔案及影響範圍（修改前記錄）

基準：`feature/v2-demo` @ `cb1bcbc`。修改前的 4 個檔案都和 C3-C 驗收狀態逐 byte 相同（見 `labelgen_before.json`），原始內容備份在 `before/*.bin`。

| 檔案 | 修改前 SHA256 | 修改內容 | 影響 |
|---|---|---|---|
| labelgen/web/i18n.py | 75e1f3f6be87be68e8b3a9c396686973528d2f39f922aba76f03c6b5142528e4 | 中、英文各新增 2 個字串：`print_paper_hint`（授權指定的字句）、`print_pdf_hint`（PDF 列印建議）。既有字串不變 | 只新增 UI 文字；兩種語言的 key 集合仍相同 |
| labelgen/web/templates/index.html | fdb507383edd9b17bbc1e695c79d926d1085548f8a1389d472ad6d9768f824d9 | 單筆列印區在既有 `print_hint` 後新增 2 個 `<p class="hint">`（紙張提示、PDF 建議）；批量列印區新增 1 個 `<p class="hint">`（紙張提示）。不加 id、不加 inline style、不加 script | 只多出靜態文字；既有元素、id、按鈕、流程不變 |
| labelgen/docs/PRINT.md | e2dfc75ab36d8c54a45fbd957bd9afec42ab835825f9c5b230ec07c88a360d4e | 修正第 17 行；新增「瀏覽器與印表機驅動的影響」說明及無法正確設定時改用 PDF 的方式；更新已知限制（C3 Runtime 結果） | 文件 |
| labelgen/docs/WEB.md | 9f4a5068af94c400941fab2e617aab6ba82829ffd482092171650d4b28355fc0 | 「列印（C3-C）」摘要新增 1 行：列印區的紙張／縮放／邊界／頁首頁尾提示 | 文件 |
| labelgen/tests/test_web_c3_n1.py（新增） | — | N1 專項測試：中英文提示文字、位置、無 id／inline style、CSP 不變、app.js／app.css 與 C3-C 相同、既有 i18n 字串不變 | 新增測試 |

不修改：app.js、app.css（Print CSS）、app.py／service.py／models.py（列印 API）、labelgen/app/（Renderer、核心）、既有測試、正式產品資料。
