/* FIA01 V2-C Label Generator - Web UI logic (no external libraries).
 *
 * Preview / download consistency:
 * - Every setting change invalidates the current preview at once (image greyed, downloads disabled)
 *   and schedules a new preview.
 * - Each preview request carries a sequence number; a response is used only if it belongs to the
 *   latest request AND its settings equal the current settings, so an older, slower response can
 *   never replace a newer preview.
 * - Downloads send the settings plus the preview token and data version of the shown preview.
 *   The server rebuilds the label and refuses (409) if data or settings no longer match; the UI then
 *   marks the preview invalid and generates a new one. When that new preview succeeds, a notice
 *   ("preview updated, review and download again") stays visible until the next successful download
 *   or the next change made by the operator; nothing is downloaded automatically.
 * - Product text is always inserted with textContent (never innerHTML).
 *
 * C3-B batch mode (see the "Batch mode" section below):
 * - Single and batch modes have their own request sequence numbers and every response also checks the
 *   current mode, so a late response of one mode can never change the other mode's view.
 * - A batch preview is only requested when the operator presses the button (never on a checkbox change).
 * - Any change that affects the labels (products, their order, template, DPI, language, fields, N/A,
 *   BASE_URL) invalidates the batch preview at once and disables the ZIP / PDF downloads. ZIP formats and
 *   "multi-page PDF in the ZIP" are packaging options and do not invalidate it (the server re-checks the
 *   batch token on every download anyway).
 * - 409 on a batch download: the preview is invalidated and a lasting notice asks the operator to preview
 *   again; nothing is previewed or downloaded automatically. After the new preview a lasting notice asks
 *   to review and download again.
 * - Preview images (real PNG renderer output, data: URLs) are shown 10 at a time (lazy decoding); an
 *   invalid preview, a new preview or a mode switch removes the old images and drops the old response.
 *
 * C3-C print (see the "Print" section below):
 * - Single label: "Print" is enabled only with a valid preview. It asks the server to check the preview again
 *   (POST /api/verify: data, settings, font and layout through the preview token) and prints only when the
 *   SHA256 of the preview PNG it is about to print (computed here) equals the preview's png_sha256 and the
 *   checked png_sha256. A print sequence number plus the mode / preview / settings checks (before and after
 *   the image is decoded) make sure that a change during the check can never print another label.
 *   409: same F3 behaviour as a download (preview invalid, new preview, lasting notice); never re-printed.
 * - The page is chosen by static CSS (named pages A / B / C, margin 0) through the data-template attribute;
 *   html[data-print="label"] shows only the label. "afterprint" removes the print image and restores the UI.
 * - Batch print = the multi-page PDF download (same request, same server check and snapshot); the operator
 *   prints it from a PDF viewer. Nothing is printed or downloaded again automatically.
 */
(function () {
  "use strict";

  const T = JSON.parse(document.getElementById("ui-strings").textContent);
  const UI_LANG = document.documentElement.lang === "zh-TW" ? "zh-TW" : "en";
  const $ = (id) => document.getElementById(id);
  const el = {
    type: $("product-type"), sn: $("product-sn"), search: $("sn-search"), snEmpty: $("sn-empty"),
    mock: $("mock-hint"), templates: $("template-options"), dpi: $("dpi"), labelLang: $("label-lang"),
    fields: $("field-options"), restore: $("restore-defaults"), showNa: $("show-na"), baseUrl: $("base-url"),
    status: $("status"), error: $("error"), errorMessage: $("error-message"), errorDetails: $("error-details"),
    box: $("preview-box"), img: $("preview-img"), empty: $("preview-empty"), qrImg: $("qr-img"),
    url: $("product-url"), copy: $("copy-url"), open: $("open-url"), warnings: $("warnings"),
    notice: $("notice"),
    singleProduct: $("single-product"), singleOutput: $("single-output"),
    batchProduct: $("batch-product"), batchOutput: $("batch-output"), modes: $("mode-options"),
    bSearch: $("batch-search"), bSelectVisible: $("batch-select-visible"), bClear: $("batch-clear"),
    bCount: $("batch-count"), bLimit: $("batch-limit"), bList: $("batch-list"), bEmpty: $("batch-empty"),
    bPreview: $("batch-preview"), bStatus: $("batch-status"), bNotice: $("batch-notice"),
    bError: $("batch-error"), bErrorTitle: $("batch-error-title"), bErrorMessage: $("batch-error-message"),
    bErrorItems: $("batch-error-items"), bFormats: $("batch-formats"), bMultipage: $("batch-include-multipage"),
    bFormatHint: $("batch-format-hint"), bZip: $("batch-zip"), bPdf: $("batch-pdf"), bShown: $("batch-shown"),
    bItems: $("batch-items"), bMore: $("batch-more"),
    print: $("print-label"), printStatus: $("print-status"), printArea: $("print-area"), printImg: $("print-img"),
    bPrint: $("batch-print"),
  };
  const state = { meta: null, seq: 0, timer: null, preview: null, noticePending: false, mode: "single" };
  const batch = { seq: 0, preview: null, items: null, shown: 0, noticePending: false };
  const printing = { seq: 0 };
  const BATCH_PAGE = 10;

  function hideNotice() {
    state.noticePending = false;
    el.notice.hidden = true;
    el.notice.textContent = "";
  }

  function api(path, body) {
    const opts = { headers: { "X-UI-Lang": UI_LANG }, credentials: "same-origin", cache: "no-store" };
    if (body !== undefined) {
      opts.method = "POST";
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    return fetch(path, opts);
  }

  function option(value, text) {
    const o = document.createElement("option");
    o.value = value;
    o.textContent = text;
    return o;
  }

  function currentTemplate() {
    const c = el.templates.querySelector("input:checked");
    return c ? c.value : state.meta.default_template;
  }

  function settings() {
    return {
      product_type: el.type.value,
      product_sn: el.sn.value,
      template: currentTemplate(),
      dpi: Number(el.dpi.value),
      lang: el.labelLang.value,
      fields: Array.from(el.fields.querySelectorAll("input:checked")).map((c) => c.value),
      show_na: el.showNa.checked,
      base_url: el.baseUrl.value.trim(),
    };
  }

  const key = (s) => JSON.stringify(s);

  function fillSn() {
    const q = el.search.value.trim().toLowerCase();
    const prev = el.sn.value;
    el.sn.textContent = "";
    const list = state.meta.products.filter((p) => p.product_type === el.type.value && p.product_sn.toLowerCase().includes(q));
    list.forEach((p) => el.sn.appendChild(option(p.product_sn, p.product_sn + (p.is_mock_data ? "  · " + T.mock_badge : ""))));
    if (list.some((p) => p.product_sn === prev)) el.sn.value = prev;
    el.snEmpty.hidden = list.length > 0;
    updateMock();
  }

  function updateMock() {
    const p = state.meta.products.find((x) => x.product_type === el.type.value && x.product_sn === el.sn.value);
    el.mock.hidden = !(p && p.is_mock_data);
  }

  function setFields(keys) {
    el.fields.querySelectorAll("input").forEach((c) => { c.checked = keys.includes(c.value); });
  }

  function templateDefaults() {
    return state.meta.templates.find((t) => t.id === currentTemplate()).default_fields;
  }

  function buildForm() {
    const m = state.meta;
    const types = Array.from(new Set(m.products.map((p) => p.product_type)));
    types.forEach((t) => el.type.appendChild(option(t, t)));
    m.templates.forEach((t) => {
      const lab = document.createElement("label");
      const r = document.createElement("input");
      r.type = "radio"; r.name = "template"; r.value = t.id; r.checked = t.id === m.default_template;
      const s = document.createElement("span");
      s.textContent = `${t.id}  ${t.width_mm} × ${t.height_mm} mm`;
      lab.append(r, s);
      el.templates.appendChild(lab);
    });
    m.dpi.forEach((d) => el.dpi.appendChild(option(String(d), `${d} DPI`)));
    el.dpi.value = String(m.default_dpi);
    el.labelLang.value = UI_LANG;
    m.selectable_fields.forEach((f) => {
      const lab = document.createElement("label");
      const c = document.createElement("input");
      c.type = "checkbox"; c.value = f;
      const s = document.createElement("span");
      s.textContent = m.field_names[UI_LANG][f];
      lab.append(c, s);
      el.fields.appendChild(lab);
    });
    setFields(templateDefaults());
    el.baseUrl.value = m.default_base_url;
    fillSn();
  }

  function invalidate(message) {
    state.preview = null;
    el.box.classList.add("stale");
    document.querySelectorAll("button.dl").forEach((b) => { b.disabled = true; });
    printing.seq++;                    // a pending print check is now stale
    printReset();
    el.print.disabled = true;
    el.printStatus.textContent = "";
    el.copy.disabled = true;
    el.open.setAttribute("aria-disabled", "true");
    el.open.removeAttribute("href");
    el.status.textContent = message || "";
  }

  function clearPreview() {
    el.img.hidden = true; el.img.removeAttribute("src");
    el.qrImg.hidden = true; el.qrImg.removeAttribute("src");
    el.empty.hidden = false;
    el.empty.textContent = T.preview_none;
    ["d-size", "d-dpi", "d-px", "d-qr-size", "d-qr-module", "d-qr-version", "d-field-size", "d-printed", "d-omitted", "d-data"]
      .forEach((id) => { $(id).textContent = "—"; });
    el.url.textContent = "—";
    el.warnings.textContent = "";
    el.warnings.appendChild(Object.assign(document.createElement("li"), { textContent: T.none }));
  }

  function showError(err) {
    el.error.hidden = false;
    el.errorMessage.textContent = `${err.message} (${err.code})`;
    el.errorDetails.textContent = "";
    const d = err.details;
    const items = Array.isArray(d) ? d.map((x) => (typeof x === "object" ? Object.values(x).join(": ") : String(x)))
      : d && typeof d === "object" ? Object.entries(d).map(([k, v]) => `${k}: ${[].concat(v).join(" ")}`)
      : d ? [String(d)] : [];
    items.forEach((t) => el.errorDetails.appendChild(Object.assign(document.createElement("li"), { textContent: t })));
  }

  function fieldName(k) { return state.meta.field_names[UI_LANG][k] || k; }

  function showPreview(r, requested) {
    el.error.hidden = true;
    state.preview = { token: r.preview_token, data: r.data_sha256, request: requested, png: r.png_sha256, image: r.image };
    el.img.src = r.image; el.img.hidden = false;
    el.qrImg.src = r.qr_image; el.qrImg.hidden = false;
    el.empty.hidden = true;
    el.box.classList.remove("stale");
    const L = r.label, q = r.qr;
    $("d-size").textContent = `${L.template}: ${L.width_mm} × ${L.height_mm} mm`;
    $("d-dpi").textContent = `${L.dpi} DPI`;
    $("d-px").textContent = `${L.width_px} × ${L.height_px} px`;
    $("d-qr-size").textContent = `${q.size_mm} mm (${q.size_px} px, ${q.modules} × ${q.modules} modules, quiet zone ${q.quiet_zone_modules})`;
    $("d-qr-module").textContent = `${q.module_mm} mm (${q.module_px} px)`;
    $("d-qr-version").textContent = `${q.version} / ${q.error}`;
    $("d-field-size").textContent = `${L.field_size_mm} mm`;
    $("d-printed").textContent = L.printed_fields.map(fieldName).join(", ") || T.none;
    $("d-omitted").textContent = L.omitted_fields.map(fieldName).join(", ") || T.none;
    $("d-data").textContent = r.data_sha256;
    el.url.textContent = q.url;
    if (/^https?:\/\//.test(q.url)) {
      el.open.href = q.url;
      el.open.setAttribute("aria-disabled", "false");
    }
    el.copy.disabled = false;
    el.warnings.textContent = "";
    const list = r.warnings.length ? r.warnings : [];
    if (!list.length) el.warnings.appendChild(Object.assign(document.createElement("li"), { textContent: T.none }));
    list.forEach((w) => el.warnings.appendChild(Object.assign(document.createElement("li"),
      { className: "warn", textContent: T["warn_" + w.code] || w.message })));
    document.querySelectorAll("button.dl").forEach((b) => { b.disabled = false; });
    el.print.disabled = false;
    el.status.textContent = "";
  }

  async function runPreview() {
    const s = settings();
    const seq = ++state.seq;
    el.status.textContent = T.preview_loading;
    let r, body;
    try {
      r = await api("/api/preview", s);
      body = await r.json();
    } catch (e) {
      body = { ok: false, error: { code: "INTERNAL_ERROR", message: T.preview_invalid } };
    }
    // an older response, or one that arrives after a switch to batch mode: ignore it
    if (seq !== state.seq || state.mode !== "single" || key(s) !== key(settings())) return;
    if (body && body.ok) {
      showPreview(body, s);
      if (state.noticePending) {  // re-preview after a refused (409) download: keep telling the operator
        el.notice.textContent = state.noticePending === "print" ? T.print_refreshed : T.preview_refreshed;
        state.noticePending = false;
        el.notice.hidden = false;
      }
    } else {
      hideNotice();
      clearPreview();
      invalidate(T.preview_invalid);
      showError(body.error);
    }
  }

  function changed(opts) {
    if (!(opts && opts.keepNotice)) hideNotice();  // a change made by the operator clears the notice
    invalidate(T.preview_loading);
    clearTimeout(state.timer);
    state.timer = setTimeout(runPreview, 250);
  }

  // shared label settings (template, DPI, language, fields, N/A, BASE_URL) are used by both modes
  function settingChanged() {
    if (state.mode === "single") changed();
    else batchInvalidate({ clearNotice: true });
  }

  async function download(format) {
    const p = state.preview;
    const s = settings();
    if (!p || key(p.request) !== key(s)) { changed(); return; }  // no valid preview for these settings
    const req = Object.assign({}, s, { format, preview_token: p.token, data_sha256: p.data });
    const r = await api("/api/download", req);
    if (!r.ok) {
      let body;
      try { body = await r.json(); } catch (e) { body = { error: { code: "INTERNAL_ERROR", message: T.preview_invalid } }; }
      showError(body.error);
      if (r.status === 409) {  // stale preview: disable downloads at once, preview again, then show the notice
        hideNotice();
        state.noticePending = true;
        changed({ keepNotice: true });
      }
      return;
    }
    hideNotice();
    const blob = await r.blob();
    const cd = r.headers.get("Content-Disposition") || "";
    const m = /filename="([A-Za-z0-9._-]+)"/.exec(cd);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = m ? m[1] : "label";
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  async function init() {
    clearPreview();
    invalidate("");
    let body;
    try {
      body = await (await api("/api/meta")).json();
    } catch (e) {
      body = { ok: false, error: { code: "INTERNAL_ERROR", message: T.preview_invalid } };
    }
    if (!body.ok) { showError(body.error); return; }
    state.meta = body;
    buildForm();
    el.type.addEventListener("change", () => { fillSn(); changed(); });
    el.search.addEventListener("input", () => { fillSn(); changed(); });
    el.sn.addEventListener("change", () => { updateMock(); changed(); });
    el.templates.addEventListener("change", () => { setFields(templateDefaults()); settingChanged(); });
    [el.dpi, el.labelLang, el.showNa].forEach((x) => x.addEventListener("change", settingChanged));
    el.fields.addEventListener("change", settingChanged);
    el.baseUrl.addEventListener("input", settingChanged);
    el.restore.addEventListener("click", () => { setFields(templateDefaults()); settingChanged(); });
    el.copy.addEventListener("click", async () => {
      const text = el.url.textContent;
      try { await navigator.clipboard.writeText(text); el.status.textContent = T.copied; }
      catch (e) { const r = document.createRange(); r.selectNodeContents(el.url); getSelection().removeAllRanges(); getSelection().addRange(r); }
    });
    document.querySelectorAll("button.dl").forEach((b) => b.addEventListener("click", () => download(b.dataset.format)));
    el.print.addEventListener("click", printLabel);
    window.addEventListener("afterprint", printFinished);
    buildBatch();
    el.modes.addEventListener("change", () => setMode(el.modes.querySelector("input:checked").value));
    changed();
  }

  // ===================================== Batch mode (C3-B) =====================================

  const bKey = (s) => JSON.stringify(s);

  function batchRows() { return Array.from(el.bList.querySelectorAll("input[type=checkbox]")); }

  function batchSelected() {  // always in data file order (the order of the list)
    return batchRows().filter((c) => c.checked).map((c) => ({ product_type: c.dataset.type, product_sn: c.dataset.sn }));
  }

  function batchSettings() {
    const s = settings();
    return { items: batchSelected(), template: s.template, dpi: s.dpi, lang: s.lang, fields: s.fields,
      show_na: s.show_na, base_url: s.base_url };
  }

  function buildBatch() {
    const m = state.meta;
    const mock = new Map(m.products.map((p) => [p.product_type + "\u0000" + p.product_sn, p.is_mock_data]));
    m.batch.product_order.forEach(([t, sn]) => {
      const lab = document.createElement("label");
      lab.className = "batch-row";
      const c = document.createElement("input");
      c.type = "checkbox"; c.dataset.type = t; c.dataset.sn = sn;
      const s = document.createElement("span");
      s.textContent = `${t} · ${sn}`;
      lab.append(c, s);
      if (mock.get(t + "\u0000" + sn)) {
        lab.appendChild(Object.assign(document.createElement("span"), { className: "tag", textContent: T.mock_badge }));
      }
      el.bList.appendChild(lab);
    });
    el.bList.addEventListener("change", () => { batchCount(); batchInvalidate({ clearNotice: true }); });
    el.bSearch.addEventListener("input", batchFilter);   // filtering never changes the selection
    el.bSelectVisible.addEventListener("click", () => {
      batchRows().forEach((c) => { if (!c.closest("label").hidden) c.checked = true; });
      batchCount(); batchInvalidate({ clearNotice: true });
    });
    el.bClear.addEventListener("click", () => {
      batchRows().forEach((c) => { c.checked = false; });
      batchCount(); batchInvalidate({ clearNotice: true });
    });
    el.bPreview.addEventListener("click", batchRunPreview);
    el.bZip.addEventListener("click", () => batchDownload("zip"));
    el.bPdf.addEventListener("click", () => batchDownload("multipage-pdf"));
    el.bPrint.addEventListener("click", () => batchDownload("multipage-pdf", { print: true }));
    el.bMore.addEventListener("click", batchShowMore);
    batchCount();
  }

  function batchFilter() {
    const q = el.bSearch.value.trim().toLowerCase();
    let shown = 0;
    batchRows().forEach((c) => {
      const hit = `${c.dataset.type} ${c.dataset.sn}`.toLowerCase().includes(q);
      c.closest("label").hidden = !hit;
      shown += hit;
    });
    el.bEmpty.hidden = shown > 0;
  }

  function batchCount() {
    const n = batchSelected().length, max = state.meta.batch.max_labels;
    el.bCount.textContent = `${T.batch_selected}: ${n} / ${max}`;
    const over = n > max;  // never truncated: the operator must remove products
    el.bLimit.hidden = !over && n > 0;
    el.bLimit.textContent = over ? T.batch_over_limit.replace("{max}", String(max)) : T.batch_none_selected;
    el.bPreview.disabled = over || n === 0;
  }

  function batchClearView() {  // drop the old response and remove its images (frees decoded image memory)
    batch.items = null;
    batch.shown = 0;
    el.bItems.textContent = "";
    el.bMore.hidden = true;
    el.bShown.textContent = "";
    ["b-total", "b-ok", "b-failed", "b-warn", "b-size", "b-data"].forEach((id) => { $(id).textContent = "—"; });
  }

  function batchHideNotice() { batch.noticePending = false; el.bNotice.hidden = true; el.bNotice.textContent = ""; }

  function batchNotice(text) { el.bNotice.textContent = text; el.bNotice.hidden = false; }

  function batchInvalidate(opts) {
    batch.seq++;  // a pending batch response is now stale
    batch.preview = null;
    if (opts && opts.clearNotice) batchHideNotice();
    el.bZip.disabled = true; el.bPdf.disabled = true; el.bPrint.disabled = true;
    el.bError.hidden = true;
    batchClearView();
    el.bStatus.textContent = state.meta && batchSelected().length ? T.batch_invalid : "";
  }

  function batchShowError(err) {
    el.bError.hidden = false;
    el.bErrorTitle.textContent = err.code === "BATCH_FAILED" ? T.batch_failed_title : T.error_title;
    el.bErrorMessage.textContent = `${err.message} (${err.code})`;
    el.bErrorItems.textContent = "";
    const d = err.details;
    if (err.code === "BATCH_FAILED" && d && Array.isArray(d.items)) {
      const failed = d.items.filter((x) => !x.ok);
      $("b-total").textContent = String(d.items.length);
      $("b-ok").textContent = String(d.items.length - failed.length);
      $("b-failed").textContent = String(failed.length);
      failed.forEach((x) => {
        const det = x.details == null ? "" : typeof x.details === "string" ? x.details
          : Array.isArray(x.details) ? x.details.map((v) => Object.values(v).join(": ")).join("; ")
          : Object.entries(x.details).map(([k, v]) => `${k}: ${[].concat(v).join(" ")}`).join("; ");
        el.bErrorItems.appendChild(Object.assign(document.createElement("li"), {
          textContent: `#${x.position} ${x.product_type} / ${x.product_sn}: ${x.message} (${x.code})${det ? " — " + det : ""}` }));
      });
    } else if (d) {
      el.bErrorItems.appendChild(Object.assign(document.createElement("li"), { textContent: typeof d === "string" ? d : JSON.stringify(d) }));
    }
  }

  async function batchRunPreview() {
    const s = batchSettings();
    if (!s.items.length || s.items.length > state.meta.batch.max_labels) { batchCount(); return; }
    batchInvalidate();                 // keeps a 409 notice until this preview succeeds
    const seq = batch.seq;
    el.bStatus.textContent = T.batch_loading;
    let r, body;
    try {
      r = await api("/api/batch/preview", s);
      body = await r.json();
    } catch (e) {
      body = { ok: false, error: { code: "INTERNAL_ERROR", message: T.batch_invalid } };
    }
    if (seq !== batch.seq || state.mode !== "batch" || bKey(s) !== bKey(batchSettings())) return;  // stale: drop it
    if (body && body.ok) {
      batchShow(body, s);
      if (batch.noticePending) { batch.noticePending = false; batchNotice(T.preview_refreshed); }
    } else {
      el.bStatus.textContent = T.batch_invalid;
      batchHideNotice();
      batchShowError(body.error);
    }
  }

  function batchShow(r, requested) {
    batchClearView();
    el.bError.hidden = true;
    batch.preview = { token: r.batch_token, data: r.data_sha256, request: requested };
    batch.items = r.items;
    const L = r.items[0].label;
    $("b-total").textContent = String(r.count);
    $("b-ok").textContent = String(r.summary.ok);
    $("b-failed").textContent = String(r.summary.failed);
    $("b-warn").textContent = String(r.summary.with_warnings);
    $("b-size").textContent = `${L.template}: ${L.width_mm} × ${L.height_mm} mm, ${L.dpi} DPI, ${L.width_px} × ${L.height_px} px`;
    $("b-data").textContent = r.data_sha256;
    el.bZip.disabled = false; el.bPdf.disabled = false; el.bPrint.disabled = false;
    el.bStatus.textContent = "";
    batchShowMore();
  }

  function batchShowMore() {
    if (!batch.items) return;
    const end = Math.min(batch.items.length, batch.shown + BATCH_PAGE);
    for (let i = batch.shown; i < end; i++) {
      const it = batch.items[i];
      const li = document.createElement("li");
      li.className = "batch-item";
      const head = document.createElement("p");
      head.className = "batch-item-head";
      head.textContent = `#${it.position} ${it.product_type} · ${it.product_sn} — ${T.batch_item_ok}` +
        (it.is_mock_data ? ` · ${T.mock_badge}` : "");
      const fig = document.createElement("figure");
      fig.className = "batch-figure";
      const img = document.createElement("img");
      img.loading = "lazy"; img.decoding = "async";
      img.alt = `${it.product_type} ${it.product_sn}`;
      img.src = it.image;
      fig.appendChild(img);
      const url = Object.assign(document.createElement("code"), { className: "url", textContent: it.qr.url });
      li.append(head, fig, url);
      if (it.warnings.length) {
        const ul = document.createElement("ul");
        ul.className = "warnings";
        it.warnings.forEach((w) => ul.appendChild(Object.assign(document.createElement("li"),
          { className: "warn", textContent: T["warn_" + w.code] || w.message })));
        li.appendChild(ul);
      }
      el.bItems.appendChild(li);
      it.image = null;  // the <img> holds the image now; drop the extra copy of the data URL
    }
    batch.shown = end;
    el.bMore.hidden = batch.shown >= batch.items.length;
    el.bShown.textContent = `${T.batch_shown}: ${batch.shown} / ${batch.items.length}`;
  }

  async function batchDownload(kind, opts) {
    const forPrint = !!(opts && opts.print);   // C3-C batch print: the same multi-page PDF request
    const p = batch.preview;
    const s = batchSettings();
    if (!p || bKey(p.request) !== bKey(s)) { batchInvalidate(); return; }  // no valid preview for these settings
    const formats = Array.from(el.bFormats.querySelectorAll("input:checked")).map((c) => c.value);
    const multi = el.bMultipage.checked;
    el.bFormatHint.hidden = true;
    if (kind === "zip" && !formats.length && !multi) { el.bFormatHint.hidden = false; return; }
    const req = Object.assign({}, s, { kind, formats: kind === "zip" ? formats : [], include_multipage: kind === "zip" && multi,
      batch_token: p.token, data_sha256: p.data });
    el.bZip.disabled = true; el.bPdf.disabled = true; el.bPrint.disabled = true;
    let r;
    try { r = await api("/api/batch/download", req); } catch (e) { r = null; }
    if (!r || !r.ok) {
      let body;
      try { body = await r.json(); } catch (e) { body = { error: { code: "INTERNAL_ERROR", message: T.batch_invalid } }; }
      if (r && r.status === 409) {     // stale batch preview: invalidate, ask the operator to preview again
        batchInvalidate();
        batch.noticePending = true;
        batchNotice(T.batch_refresh_needed);
      } else if (batch.preview === p) {
        el.bZip.disabled = false; el.bPdf.disabled = false; el.bPrint.disabled = false;
      }
      batchShowError(body.error);
      return;
    }
    if (batch.preview === p) { el.bZip.disabled = false; el.bPdf.disabled = false; el.bPrint.disabled = false; }
    batchHideNotice();
    if (forPrint) batchNotice(T.batch_print_done);   // print it from a PDF viewer; a snapshot of the data
    const blob = await r.blob();
    const cd = r.headers.get("Content-Disposition") || "";
    const m = /filename="([A-Za-z0-9._-]+)"/.exec(cd);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = m ? m[1] : "labels";
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  // ===================================== Print (C3-C) =====================================

  function printReset() {  // remove the print image and the print mode: the page prints / shows the UI again
    document.documentElement.removeAttribute("data-print");
    el.printArea.removeAttribute("data-template");
    el.printImg.removeAttribute("src");
  }

  async function sha256Hex(dataUrl) {  // SHA256 of the bytes of a data: URL (the PNG that will be printed)
    const bin = atob(dataUrl.slice(dataUrl.indexOf(",") + 1));
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const d = await crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(d), (x) => x.toString(16).padStart(2, "0")).join("");
  }

  function printRefused(code, message) {  // the preview cannot be printed: preview again (F3), never re-print
    showError({ code, message });
    hideNotice();
    state.noticePending = "print";
    changed({ keepNotice: true });
  }

  async function printLabel() {
    const p = state.preview;
    const s = settings();
    if (!p || key(p.request) !== key(s)) { changed(); return; }  // no valid preview for these settings
    const seq = ++printing.seq;
    const current = () => seq === printing.seq && state.mode === "single" && state.preview === p &&
      key(p.request) === key(settings());
    printReset();
    el.print.disabled = true;
    el.error.hidden = true;
    el.printStatus.textContent = T.print_verifying;
    let r = null, body;
    try {
      r = await api("/api/verify", Object.assign({}, s, { preview_token: p.token, data_sha256: p.data }));
      body = await r.json();
    } catch (e) {
      body = { ok: false, error: { code: "INTERNAL_ERROR", message: T.preview_invalid } };
    }
    if (!current()) return;            // the operator changed something meanwhile: drop this check
    if (!body || !body.ok) {
      el.printStatus.textContent = "";
      if (r && r.status === 409) { printRefused(body.error.code, body.error.message); return; }
      showError(body.error);
      el.print.disabled = false;
      return;
    }
    let digest = null;
    try { digest = await sha256Hex(p.image); } catch (e) { digest = null; }
    if (!current()) return;
    if (digest === null) {
      el.printStatus.textContent = "";
      showError({ code: "PRINT_UNAVAILABLE", message: T.print_unavailable });
      el.print.disabled = false;
      return;
    }
    const L = body.label;
    if (body.preview_token !== p.token || body.png_sha256 !== p.png || digest !== p.png ||
        L.template !== p.request.template || L.product_type !== p.request.product_type ||
        L.product_sn !== p.request.product_sn) {
      el.printStatus.textContent = "";
      printRefused("PRINT_MISMATCH", T.print_mismatch);
      return;
    }
    el.printArea.setAttribute("data-template", L.template);
    el.printImg.src = p.image;          // the checked preview PNG itself
    try { await el.printImg.decode(); } catch (e) { /* checked below */ }
    if (!current()) { printReset(); return; }
    if (el.printImg.naturalWidth !== L.width_px || el.printImg.naturalHeight !== L.height_px) {
      printReset();
      el.printStatus.textContent = "";
      printRefused("PRINT_MISMATCH", T.print_mismatch);
      return;
    }
    document.documentElement.setAttribute("data-print", "label");
    el.printStatus.textContent = T.print_ready + (L.is_mock_data ? " " + T.mock_on_label : "");
    window.print();                    // the operator prints or cancels in the browser dialog
  }

  function printFinished() {           // after printing or cancelling: back to the normal page
    if (document.documentElement.getAttribute("data-print") !== "label") return;
    printReset();
    el.printStatus.textContent = T.print_done;
    el.print.disabled = !(state.preview && state.mode === "single");
  }

  function setMode(mode) {
    if (mode === state.mode) return;
    state.mode = mode;
    const isBatch = mode === "batch";
    el.singleProduct.hidden = isBatch; el.singleOutput.hidden = isBatch;
    el.batchProduct.hidden = !isBatch; el.batchOutput.hidden = !isBatch;
    if (isBatch) {
      clearTimeout(state.timer);
      state.seq++;                     // a pending single preview response is now stale
      hideNotice();
      clearPreview();                  // release the single preview images
      invalidate("");
      batchCount();
      batchInvalidate({ clearNotice: true });
    } else {
      batchInvalidate({ clearNotice: true });  // drops the batch response and its images
      changed();                       // single mode keeps its automatic preview
    }
  }

  init();
})();
