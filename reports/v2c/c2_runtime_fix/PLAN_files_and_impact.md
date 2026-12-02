# F1～F3 修正：實際修改檔案與影響範圍（修改前列出）

基準：feature/v2-demo @ cb1bcbc；原檔備份在 before/*.bin。

## 唯讀掃描：Jinja 翻譯欄位與 dict 方法同名

- 對照對象：dict 方法 clear、copy、fromkeys、get、items、keys、pop、popitem、setdefault、update、values。
- `i18n.UI` 的 en、zh-TW 兩組 key 中，只有 `copy` 同名。
- `i18n.ERRORS` 沒有同名的 key。
- index.html 用 `t.<key>` 存取的 key 共 46 個，只有 `t.copy` 受影響。
- `t["lang_en"]`、`t["lang_zh-TW"]` 已用 `[]` 存取。
- 結論：沒有其他同類問題。

## 修改檔案

| 檔案 | 修改 | 影響範圍 |
|---|---|---|
| labelgen/web/templates/index.html | F1：`<head>` 加 `<link rel="icon" href="data:,">`。F2：`{{ t.copy }}` 改為 `{{ t["copy"] }}`。F3：預覽區加持續顯示的提示 `<p id="notice" class="badge" role="status" hidden>`（沿用既有 badge 樣式，不改 CSS） | 只影響頁面 HTML |
| labelgen/web/static/app.js | F3 的前端修改，見下方 | 只影響前端流程；不改預覽序號、設定比對、下載條件 |
| labelgen/web/i18n.py | F3：UI 加 `preview_refreshed`（中英文）；ERRORS 加 `PREVIEW_STALE_EXPIRED`（中英文） | 只新增文字 |
| labelgen/web/service.py | F3：記錄本程序簽發過的識別碼，用來判定失效原因，見下方 | 只影響 409 的原因判定；下載條件仍是「識別碼必須和重新排版後的 HMAC 相同」，沒有放寬 |
| labelgen/web/app.py | F3：409 訊息依原因對應 PREVIEW_STALE_DATA／SETTINGS／EXPIRED | 只影響訊息選擇；HTTP 409 和 code `PREVIEW_STALE` 不變 |
| labelgen/tests/test_web_c2.py | 新增 F1～F3 和 O1 的測試，不修改或刪除既有測試 | 只有測試 |
| labelgen/docs/WEB.md | 更新 409 原因、提示行為、favicon 的說明 | 只有文件 |

不修改的部分：
- labelgen/app（Layout、QR、Renderer、版型、PDF）。
- app.css。
- 產品資料、V1、V2。
- Git 設定。

## F3 後端：失效原因判定（download 時識別碼不符才判定）

- 本程序在預覽時簽發的識別碼，記錄為「識別碼 → 簽發時的資料雜湊」。
  - 用 OrderedDict 保存，上限 4096 筆，超過時移除最舊的；以 Lock 保護。
- 判定方式：
  - 識別碼是本程序簽發的：
    - 簽發時的資料雜湊 ≠ 目前資料 → `data_changed`。
    - 資料雜湊相同 → `settings_changed`。
  - 識別碼不是本程序簽發的（伺服器重啟、偽造、或已被移出紀錄）：
    - 前端送來的 data_sha256 ≠ 目前資料 → `data_changed`。
    - 否則 → `preview_expired`（新增）。
- HTTP 409 和 code `PREVIEW_STALE` 不變；details 的值是上述原因。
- O1：前端送來的 data_sha256 只影響原因文字，不影響是否允許下載。
- 既有測試相容：
  - test_changed_settings_need_new_preview 期待 settings_changed，使用的是本程序簽發的識別碼。
  - test_forged_or_foreign_token_refused 只要求 409。
  - test_data_update_invalidates_preview 期待 data_changed，使用的是本程序簽發的識別碼。

## F3 前端

- 收到 409：顯示錯誤；`changed({keepNotice: true})` 立即讓預覽失效、停用下載，然後自動重新預覽；同時標記「待顯示提示」。
- 重新預覽成功，而且仍是最新請求、設定相符：
  - 如果有標記 → 持續顯示「預覽已更新，請確認標籤後再按一次下載。」
  - 不設自動消失時間，也不自動重新下載。
- 重新預覽失敗：清除標記，顯示實際錯誤，下載維持停用。
- 提示的清除時機：
  - 下一次成功下載。
  - 使用者變更任何設定（事件呼叫 `changed(event)`，沒有 keepNotice）。
  - 重新載入頁面。
- 既有的 seq 和 key(settings) 競態防護不變。
