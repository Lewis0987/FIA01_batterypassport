# C3-B 開發中發現：C3-A bundle.build_zip() 失敗時未關閉 ZipFile（STOP，待確認）

- 日期：2026-11-29
- 狀態：發現問題，**尚未修改**任何 C3-A 核心程式（依授權第 10 節：必須修改 batch.py／bundle.py 時，先說明並 STOP）

## 現象

執行新的 C3-B 測試時，出現新的 Warning 類型 `PytestUnraisableExceptionWarning`：

```
Exception ignored while calling deallocator <function ZipFile.__del__ ...>
  File ".../zipfile/__init__.py", line 2095, in close
    self.fp.seek(self.start_dir)
ValueError: I/O operation on closed file.
```

- pytest_test_web_c3b.raw.bin：C3-B 測試 72 項全部通過、exit 0，但出現這個 Warning。
- pytest_isolated_timeout_then_next.raw.bin：只執行「下載途中逾時」（test_timeout_during_download_gives_nothing）和下一個測試，並加上 `-W error::pytest.PytestUnraisableExceptionWarning`，可以穩定重現（下一個測試被判為失敗）。

## 原因

1. `labelgen/app/bundle.py` 的 `build_zip()` 在產生途中失敗時（BatchTimeoutError、BatchLimitError、RenderError 等），直接丟出錯誤，`_ZipWriter` 裡的 `zipfile.ZipFile` **沒有被關閉**。
2. 在 Web 路徑中，例外的 traceback 被 Starlette 和 anyio 的例外鏈保留，形成參考循環。ZipFile 和它的 BytesIO 之後由 GC 一起回收，回收順序不固定。
3. 如果 BytesIO 先被關閉，`ZipFile.__del__` 就會呼叫 `close()` 寫入中央目錄，因為檔案已關閉而丟出 ValueError，Python 只能把它記為「Exception ignored」。
4. 單獨使用 C3-A 核心時，例外在 `except` 結束後就被釋放，ZipFile 會比 BytesIO 先關閉，所以沒有出現；C3-A 的測試在把這個 Warning 視為錯誤時仍然全部通過。

## 影響

- **功能：** 沒有影響。錯誤回應正確（503 BATCH_TIMEOUT 等），沒有交付部分 ZIP，並行名額也已釋放（測試確認）。
- **品質：** 會產生一個新的 Warning 類型，C3-B 的「無新增 Warning 類型」要求無法達成。實際執行 Server 時，stderr 會出現「Exception ignored」訊息。
- **資源：** 失敗時，緩衝區要等到 GC 才回收，而不是立刻釋放。

## 最小修正方案（需要授權修改 C3-A 的 bundle.py）

1. `_ZipWriter` 新增 `discard()`：關閉 `self.zf`（忽略關閉時的錯誤），再關閉 `self.buf`，丟棄所有內容。
2. `build_zip()`：建立 writer 之後的全部步驟包在 `try` 中；任何例外（`except BaseException`）都先呼叫 `writer.discard()`，再把原本的例外丟出。
3. 新增測試：分別讓逾時、超過容量、Renderer 失敗發生後，執行 `gc.collect()`，確認沒有 unraisable 例外，而且原本的錯誤代碼不變。

**修正的影響範圍：**
- 只影響失敗路徑。成功路徑的 ZIP bytes 不變（C3-A 樣本 SHA256、可重現測試、C3-B 的「下載＝build_zip」測試都可以驗證）。
- build_multipage_pdf、batch.py 和 Renderer 不需要修改。

**替代方案（不建議）：** 在 Web 層清除例外的 traceback 來避免參考循環。這只是遮蓋問題，核心本身仍會在失敗時遺留未關閉的 ZipFile。
