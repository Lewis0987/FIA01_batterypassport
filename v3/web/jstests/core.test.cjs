/* FIA01 V3-P4 JavaScript unit tests for v3/web/assets/v3-core.js.
   Built-in Node.js modules only (node:test, node:assert, node:vm, node:fs, node:path): no npm, no packages.
   Run from the project root:  node --test v3/web/jstests/core.test.cjs
   Counted separately from pytest. */
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const SRC = path.join(__dirname, "..", "assets", "v3-core.js");

function loadCore() {
  const sandbox = {};
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });
  return sandbox.FIA01V3;
}

const core = loadCore();
const plain = (v) => JSON.parse(JSON.stringify(v)); // objects from the vm context -> this context

const FIELDS = ["product_type", "product_sn", "label_date", "voltage", "voltage_unit", "ul_status", "model",
  "part_number", "label_version", "last_updated", "manufacturing_place", "manufacturing_date", "manufacturer",
  "rated_capacity", "rated_capacity_unit", "mass", "mass_unit", "chemistry", "other_certifications",
  "safety_precautions", "extinguishing_agent", "hazardous_substances", "disposal_recycling", "collection_symbols",
  "documents", "is_mock_data"];

function minimal(over) {
  const d = {};
  FIELDS.forEach((k) => { d[k] = null; });
  Object.assign(d, { product_type: "FIA01", product_sn: "9875513-04158", label_date: "2026-11-30", voltage: "3.60",
    voltage_unit: "V", ul_status: "not_provided" }, over || {});
  return d;
}

function full(over) {
  return minimal(Object.assign({
    model: "M-1", part_number: "P/N_1.2-3", label_version: "0", last_updated: "2026-11-30T10:00:00+08:00",
    manufacturing_place: "Taiwan", manufacturing_date: "2026-01-02", manufacturer: "Test Maker",
    rated_capacity: "2600.0", rated_capacity_unit: "mAh", mass: "45.50", mass_unit: "g", chemistry: "Li-ion",
    other_certifications: ["CE", "UKCA"], safety_precautions: [], extinguishing_agent: "Water",
    hazardous_substances: ["Lithium"], disposal_recycling: "Line 1\nLine 2", collection_symbols: [],
    documents: ["User Manual"], is_mock_data: true
  }, over || {}));
}

const okBody = (data) => JSON.stringify({ ok: true, api_version: "v1", data: data });
const errBody = (code, message) => JSON.stringify({ ok: false, error: { code: code, message: message } });
const JSON_CT = "application/json";

function fieldMap(view) {
  const out = {};
  view.cards.forEach((c) => c.fields.forEach((f) => { out[f.key] = f; }));
  return out;
}

// ---------------- language / path / URL ----------------

test("resolveLang: en, zh-TW, everything else -> en", () => {
  assert.equal(core.resolveLang("en"), "en");
  assert.equal(core.resolveLang("zh-TW"), "zh-TW");
  for (const v of [null, undefined, "", "zh-tw", "ZH-TW", "fr", "zh", "en-US", "<x>"]) {
    assert.equal(core.resolveLang(v), "en", String(v));
  }
});

test("parseProductPath: two segments under /v3/, decoded", () => {
  assert.deepEqual(plain(core.parseProductPath("/v3/FIA01/9875513-04158")), { productType: "FIA01", productSn: "9875513-04158" });
  assert.deepEqual(plain(core.parseProductPath("/v3/FIA01/a%20b")), { productType: "FIA01", productSn: "a b" });
  assert.deepEqual(plain(core.parseProductPath("/v3/%3Cx%3E/y")), { productType: "<x>", productSn: "y" });
  for (const p of ["/v3/FIA01", "/v3/FIA01/x/", "/v3/a/b/c", "/v2/FIA01/x", "/v3//x", "", null, "/v3/%E0%A4%A/x"]) {
    assert.equal(core.parseProductPath(p), null, String(p));
  }
});

test("apiUrl: relative same-origin path, each part encoded, no host / port", () => {
  assert.equal(core.apiUrl("FIA01", "9875513-04158"), "/api/v1/labels/FIA01/9875513-04158");
  assert.equal(core.apiUrl("a/b", "c?d#e"), "/api/v1/labels/a%2Fb/c%3Fd%23e");
  assert.equal(core.apiUrl("<x>", "a b"), "/api/v1/labels/%3Cx%3E/a%20b");
  assert.ok(core.apiUrl("FIA01", "x").startsWith("/api/"));
});

// ---------------- classify / units / dates (V2 rules) ----------------

test("classify: null -> na, [] -> none, blank -> na, values kept (0 is a value)", () => {
  assert.equal(core.classify(null).state, "na");
  assert.equal(core.classify(undefined).state, "na");
  assert.equal(core.classify([]).state, "none");
  assert.equal(core.classify("").state, "na");
  assert.equal(core.classify("   ").state, "na");
  assert.deepEqual(plain(core.classify("0")), { state: "value", text: "0", items: [] });
  assert.deepEqual(plain(core.classify(["0"])), { state: "value", text: "", items: ["0"] });
  assert.deepEqual(plain(core.classify("3.60 V")), { state: "value", text: "3.60 V", items: [] });
  assert.deepEqual(plain(core.classify(["A", "B"])).items, ["A", "B"]);
});

test("withUnit keeps the original number text", () => {
  assert.equal(core.withUnit("3.60", "V"), "3.60 V");
  assert.equal(core.withUnit("45.50", "g"), "45.50 g");
  assert.equal(core.withUnit("2600", "mAh"), "2600 mAh");
  assert.equal(core.withUnit(null, null), null);
});

test("formatLastUpdated: V2 format, offset shown as given (no conversion)", () => {
  const cases = [
    ["2026-11-30T10:00:00+08:00", "2026-11-30 10:00 (UTC+08:00)"],
    ["2026-12-04T08:30:00+00:00", "2026-12-04 08:30 (UTC+00:00)"],
    ["2026-06-30T23:59:59-05:30", "2026-06-30 23:59 (UTC-05:30)"],
    ["2026-11-30T10:00:00+05:45", "2026-11-30 10:00 (UTC+05:45)"],
    ["2026-01-01T00:00:00+14:00", "2026-01-01 00:00 (UTC+14:00)"],
    ["2026-01-01T00:00:00-12:00", "2026-01-01 00:00 (UTC-12:00)"],
  ];
  for (const [inp, out] of cases) { assert.equal(core.formatLastUpdated(inp), out, inp); }
  assert.equal(core.formatLastUpdated(null), null);
});

// ---------------- view model ----------------

test("buildView: 8 cards, 22 fields, V2 order, primary field", () => {
  const view = plain(core.buildView(full(), "en"));
  assert.equal(view.cards.length, 8);
  assert.deepEqual(view.cards.map((c) => c.key), ["identification", "label", "manufacturing", "specifications",
    "certification", "safety", "environmental", "documents"]);
  const keys = view.cards.flatMap((c) => c.fields.map((f) => f.key));
  assert.equal(keys.length, 22);
  assert.deepEqual(keys, plain(core.CARD_LAYOUT).flatMap((c) => c[1]));
  assert.deepEqual(view.cards[0].fields.filter((f) => f.primary).map((f) => f.key), ["product_type"]);
  assert.equal(view.title, "FIA01 9875513-04158 \u00b7 ETICA");
});

test("buildView: full record values and states", () => {
  const f = fieldMap(plain(core.buildView(full(), "en")));
  assert.equal(f.voltage.text, "3.60 V");
  assert.equal(f.rated_capacity.text, "2600.0 mAh");
  assert.equal(f.mass.text, "45.50 g");
  assert.equal(f.last_updated.text, "2026-11-30 10:00 (UTC+08:00)");
  assert.equal(f.label_version.text, "0");
  assert.equal(f.label_version.state, "value");
  assert.deepEqual(f.other_certifications.items, ["CE", "UKCA"]);
  assert.equal(f.safety_precautions.state, "none");
  assert.equal(f.safety_precautions.text, "NONE");
  assert.equal(f.collection_symbols.state, "none");
  assert.equal(f.disposal_recycling.text, "Line 1\nLine 2");
  assert.equal(f.ul_information.state, "na");
  assert.equal(f.ul_information.text, "N/A");
});

test("buildView: minimal record -> N/A everywhere optional", () => {
  const f = fieldMap(plain(core.buildView(minimal(), "zh-TW")));
  for (const k of ["model", "part_number", "label_version", "last_updated", "manufacturing_place", "manufacturing_date",
    "manufacturer", "rated_capacity", "mass", "chemistry", "ul_information", "other_certifications",
    "safety_precautions", "extinguishing_agent", "hazardous_substances", "disposal_recycling", "collection_symbols",
    "documents"]) {
    assert.equal(f[k].state, "na", k);
    assert.equal(f[k].text, "N/A", k);
  }
  assert.equal(f.product_type.text, "FIA01");
  assert.equal(f.voltage.text, "3.60 V");
});

test("buildView: labels and card titles from the language", () => {
  const en = plain(core.buildView(full(), "en"));
  const zh = plain(core.buildView(full(), "zh-TW"));
  assert.equal(en.cards[0].title, "Product Identification");
  assert.equal(zh.cards[0].title, "\u7522\u54c1\u8b58\u5225");
  assert.equal(fieldMap(en).voltage.label, "Voltage");
  assert.equal(fieldMap(zh).voltage.label, "\u96fb\u58d3");
  assert.equal(plain(core.buildView(full(), "fr")).lang, "en");
});

test("is_mock_data tri-state: only true adds the mock line; the V3 Demo notice is always there", () => {
  for (const [v, mock] of [[true, true], [false, false], [null, false]]) {
    for (const lang of ["en", "zh-TW"]) {
      const view = plain(core.buildView(full({ is_mock_data: v }), lang));
      assert.equal(view.mockNotice !== null, mock, `${v} ${lang}`);
      assert.ok(view.demoNotice.startsWith("V3 Demo \u2014 "), lang);
    }
  }
  assert.equal(core.strings("en").demo_notice, "V3 Demo \u2014 sample data only, not actual product information.");
  assert.equal(core.strings("zh-TW").demo_notice, "V3 Demo \u2014 \u50c5\u70ba\u793a\u7bc4\u8cc7\u6599\uff0c\u975e\u6b63\u5f0f\u7522\u54c1\u8cc7\u8a0a\u3002");
});

test("malicious text stays plain text in the view model (rendered with textContent)", () => {
  const evil = ["<img src=x onerror=alert(1)>", "<script>alert(1)</script>", "\"><svg onload=alert(1)>", "&lt;b&gt;"];
  const view = plain(core.buildView(full({ manufacturer: evil[0], model: evil[1], other_certifications: evil,
    disposal_recycling: evil[2] }), "en"));
  const f = fieldMap(view);
  assert.equal(f.manufacturer.text, evil[0]);
  assert.equal(f.model.text, evil[1]);
  assert.deepEqual(f.other_certifications.items, evil);
  assert.equal(f.disposal_recycling.text, evil[2]);
});

// ---------------- response contract ----------------

test("interpretResponse: 200 with the contract -> success", () => {
  for (const d of [minimal(), full(), full({ is_mock_data: false }), full({ is_mock_data: null })]) {
    const r = plain(core.interpretResponse(200, JSON_CT, okBody(d), d.product_type, d.product_sn));
    assert.equal(r.state, "success");
    assert.deepEqual(r.data, d);
  }
  assert.equal(core.interpretResponse(200, "application/json; charset=utf-8", okBody(minimal()), "FIA01", "9875513-04158").state, "success");
});

test("interpretResponse: API errors -> fixed states", () => {
  assert.equal(core.interpretResponse(404, JSON_CT, errBody("PRODUCT_NOT_FOUND", "Product not found"), "A", "B").state, "not_found");
  assert.equal(core.interpretResponse(503, JSON_CT, errBody("DATA_UNAVAILABLE", "x"), "A", "B").state, "unavailable");
  assert.equal(core.interpretResponse(500, JSON_CT, errBody("INTERNAL_ERROR", "x"), "A", "B").state, "internal");
});

test("interpretResponse: anything outside the contract -> invalid (never success)", () => {
  const d = minimal();
  const t = d.product_type, s = d.product_sn;
  const bad = [
    [200, "text/html", okBody(d)],                                   // wrong content type
    [200, null, okBody(d)],
    [200, "application/jsonx", okBody(d)],
    [200, JSON_CT, "<html>oops</html>"],                              // not JSON
    [200, JSON_CT, ""],
    [200, JSON_CT, "null"],
    [200, JSON_CT, "[]"],
    [200, JSON_CT, JSON.stringify({ ok: false, api_version: "v1", data: d })],
    [200, JSON_CT, JSON.stringify({ ok: true, api_version: "v2", data: d })],
    [200, JSON_CT, JSON.stringify({ ok: true, api_version: "v1", data: d, extra: 1 })],
    [200, JSON_CT, JSON.stringify({ ok: true, data: d })],
    [200, JSON_CT, okBody(Object.assign({}, d, { ul_number: null }))],    // extra field
    [200, JSON_CT, okBody((() => { const x = Object.assign({}, d); delete x.documents; return x; })())],
    [200, JSON_CT, okBody(minimal({ product_sn: "OTHER-SN" }))],      // not the requested product
    [200, JSON_CT, okBody(minimal({ product_type: "fia01" }))],
    [200, JSON_CT, okBody(minimal({ voltage: 3.6 }))],                // number instead of string
    [200, JSON_CT, okBody(minimal({ voltage: "abc" }))],
    [200, JSON_CT, okBody(minimal({ voltage_unit: "mV" }))],
    [200, JSON_CT, okBody(minimal({ ul_status: "listed" }))],
    [200, JSON_CT, okBody(minimal({ label_date: "30/11/2026" }))],
    [200, JSON_CT, okBody(minimal({ last_updated: "2026-11-30 10:00" }))],
    [200, JSON_CT, okBody(minimal({ manufacturing_date: 20260101 }))],
    [200, JSON_CT, okBody(minimal({ rated_capacity: "1" }))],        // value without unit
    [200, JSON_CT, okBody(minimal({ mass_unit: "g" }))],             // unit without value
    [200, JSON_CT, okBody(minimal({ mass: "1", mass_unit: "lb" }))],
    [200, JSON_CT, okBody(minimal({ documents: "User Manual" }))],   // string instead of list
    [200, JSON_CT, okBody(minimal({ documents: [1, 2] }))],
    [200, JSON_CT, okBody(minimal({ model: 5 }))],
    [200, JSON_CT, okBody(minimal({ is_mock_data: "true" }))],
    [200, JSON_CT, okBody(minimal({ is_mock_data: 0 }))],
    [404, JSON_CT, errBody("NOT_FOUND", "Not found")],                // path error is not "product not found"
    [404, "text/html", "<h1>404</h1>"],
    [503, JSON_CT, errBody("INTERNAL_ERROR", "x")],
    [500, JSON_CT, "Internal Server Error"],
    [500, "text/plain", "Traceback (most recent call last): D:\\x"],
    [405, JSON_CT, errBody("METHOD_NOT_ALLOWED", "Method not allowed")],
    [502, "text/html", "<html>Bad Gateway</html>"],
    [404, JSON_CT, JSON.stringify({ ok: false, error: { code: "PRODUCT_NOT_FOUND" } })],
    [404, JSON_CT, JSON.stringify({ ok: true, error: { code: "PRODUCT_NOT_FOUND", message: "x" } })],
  ];
  bad.forEach(([st, ct, body], i) => {
    const r = plain(core.interpretResponse(st, ct, body, t, s));
    assert.equal(r.state, "invalid", `case ${i}`);
    assert.equal(r.data, undefined, `case ${i}`);
  });
});

// ---------------- fetchLabel: network, timeout (incl. body), stale requests ----------------

function response(status, ct, body, bodyDelayMs, timers) {
  return {
    status: status,
    headers: { get: (n) => (n.toLowerCase() === "content-type" ? ct : null) },
    text: () => (bodyDelayMs ? new Promise((res) => timers.setTimeout(() => res(body), bodyDelayMs)) : Promise.resolve(body)),
  };
}

function fakeTimers() {
  // Deterministic timers: advance() runs due callbacks in time order.
  let now = 0;
  let seq = 0;
  const q = [];
  return {
    setTimeout: (fn, ms) => { const id = ++seq; q.push({ id, at: now + ms, fn }); return id; },
    clearTimeout: (id) => { const i = q.findIndex((x) => x.id === id); if (i >= 0) { q.splice(i, 1); } },
    pending: () => q.length,
    async advance(ms) {
      const end = now + ms;
      for (;;) {
        await new Promise((r) => setImmediate(r));
        q.sort((a, b) => a.at - b.at || a.id - b.id);
        if (!q.length || q[0].at > end) { break; }
        const job = q.shift();
        now = job.at;
        job.fn();
      }
      now = end;
      await new Promise((r) => setImmediate(r));
    },
  };
}

test("fetchLabel: request options (GET, relative URL, no-store, same-origin, Accept JSON)", async () => {
  const timers = fakeTimers();
  let seen = null;
  const env = { fetch: (url, opts) => { seen = { url, opts }; return Promise.resolve(response(200, JSON_CT, okBody(minimal()))); },
    setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  const r = plain(await core.fetchLabel(env, "FIA01", "9875513-04158"));
  assert.equal(r.state, "success");
  assert.equal(seen.url, "/api/v1/labels/FIA01/9875513-04158");
  assert.equal(seen.opts.method, "GET");
  assert.equal(seen.opts.cache, "no-store");
  assert.equal(seen.opts.credentials, "same-origin");
  assert.equal(seen.opts.headers.Accept, "application/json");
  assert.equal(timers.pending(), 0, "timeout timer cleared");
});

test("fetchLabel: network error (fetch rejects) -> network", async () => {
  const timers = fakeTimers();
  const env = { fetch: () => Promise.reject(new TypeError("Failed to fetch D:\\secret")),
    setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  const r = plain(await core.fetchLabel(env, "FIA01", "x"));
  assert.deepEqual(r, { state: "network", status: null });
});

test("fetchLabel: fetch throwing synchronously -> network", async () => {
  const timers = fakeTimers();
  const env = { fetch: () => { throw new Error("boom"); }, setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  assert.equal((await core.fetchLabel(env, "FIA01", "x")).state, "network");
});

test("fetchLabel: body read failing -> network", async () => {
  const timers = fakeTimers();
  const env = { fetch: () => Promise.resolve({ status: 200, headers: { get: () => JSON_CT }, text: () => Promise.reject(new Error("reset")) }),
    setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  assert.equal((await core.fetchLabel(env, "FIA01", "x")).state, "network");
});

test("fetchLabel: timeout while waiting for the response headers (10 s default)", async () => {
  const timers = fakeTimers();
  let aborted = false;
  class AC { constructor() { this.signal = {}; } abort() { aborted = true; } }
  const env = { fetch: () => new Promise(() => {}), setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout, AbortController: AC };
  let result = null;
  core.fetchLabel(env, "FIA01", "x").then((r) => { result = plain(r); });
  await timers.advance(9999);
  assert.equal(result, null, "not yet at 9.999 s");
  await timers.advance(1);
  assert.deepEqual(result, { state: "timeout", status: null });
  assert.equal(aborted, true, "request aborted");
  assert.equal(core.TIMEOUT_MS, 10000);
});

test("fetchLabel: timeout also covers reading the body", async () => {
  const timers = fakeTimers();
  const env = { fetch: () => Promise.resolve(response(200, JSON_CT, okBody(minimal()), 15000, timers)),
    setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  let result = null;
  core.fetchLabel(env, "FIA01", "9875513-04158").then((r) => { result = plain(r); });
  await timers.advance(10000);
  assert.deepEqual(result, { state: "timeout", status: null });
  await timers.advance(10000); // the late body must not change the result
  assert.deepEqual(result, { state: "timeout", status: null });
});

test("fetchLabel: slow but in time -> success", async () => {
  const timers = fakeTimers();
  const env = { fetch: () => Promise.resolve(response(200, JSON_CT, okBody(minimal()), 9000, timers)),
    setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  let result = null;
  core.fetchLabel(env, "FIA01", "9875513-04158").then((r) => { result = plain(r); });
  await timers.advance(9000);
  assert.equal(result.state, "success");
});

test("request gate: an older request finishing later cannot overwrite the newer result", async () => {
  const timers = fakeTimers();
  const gate = core.createRequestGate();
  const shown = [];
  const delays = [5000, 100]; // first request slow, retry fast
  let n = 0;
  const env = {
    fetch: () => { const d = delays[n++]; return Promise.resolve(response(n === 1 ? 503 : 200, JSON_CT,
      n === 1 ? errBody("DATA_UNAVAILABLE", "x") : okBody(minimal()), d, timers)); },
    setTimeout: timers.setTimeout, clearTimeout: timers.clearTimeout };
  function load() {
    const ticket = gate.next();
    return core.fetchLabel(env, "FIA01", "9875513-04158").then((r) => { if (ticket.isCurrent()) { shown.push(r.state); } });
  }
  const first = load();   // slow 503
  const second = load();  // user pressed retry: fast success
  await timers.advance(6000);
  await Promise.all([first, second]);
  assert.deepEqual(shown, ["success"]);
});

// ---------------- error view ----------------

test("buildErrorView: fixed texts per state, retry only where useful, query echo only for 404", () => {
  const req = { productType: "FIA01", productSn: "9875513-09999" };
  const cases = [
    [{ state: "not_found", status: 404 }, "Error 404", "Product not found", false],
    [{ state: "unavailable", status: 503 }, "Error 503", "Label data temporarily unavailable", true],
    [{ state: "internal", status: 500 }, "Error 500", "An unexpected error occurred", true],
    [{ state: "network", status: null }, "Error", "Unable to connect", true],
    [{ state: "timeout", status: null }, "Error", "The request timed out", true],
    [{ state: "invalid", status: 200 }, "Error", "Unexpected response", true],
    [{ state: "something-else", status: 418 }, "Error", "Unexpected response", true],
  ];
  for (const [result, heading, title, retry] of cases) {
    const v = plain(core.buildErrorView(result, "en", req));
    assert.equal(v.heading, heading, result.state);
    assert.equal(v.errorTitle, title, result.state);
    assert.equal(v.retry !== null, retry, result.state);
    assert.equal(v.query.length, result.state === "not_found" ? 2 : 0, result.state);
    assert.ok(v.demoNotice.startsWith("V3 Demo"));
  }
  const zh = plain(core.buildErrorView({ state: "timeout", status: null }, "zh-TW", req));
  assert.equal(zh.errorTitle, "\u8acb\u6c42\u903e\u6642");
  assert.equal(zh.retry, "\u91cd\u8a66");
});

test("buildErrorView: echoed query is plain text, at most 64 characters", () => {
  const long = "\u4e2d".repeat(80);
  const v = plain(core.buildErrorView({ state: "not_found", status: 404 }, "en", { productType: "<script>x</script>", productSn: long }));
  assert.equal(v.query[0].text, "<script>x</script>");
  assert.equal(Array.from(v.query[1].text).length, 64);
});

// ---------------- generated tables ----------------

test("26 public fields and V2 tables are present", () => {
  assert.deepEqual(plain(core.PUBLIC_FIELDS), FIELDS);
  assert.equal(core.CARD_LAYOUT.flatMap((c) => c[1]).length, 22);
  assert.deepEqual(plain(core.SUPPORTED_LANGS), ["en", "zh-TW"]);
  for (const lang of ["en", "zh-TW"]) {
    for (const k of ["loading", "retry", "error_network_title", "error_timeout_title", "error_invalid_title"]) {
      assert.equal(typeof core.strings(lang)[k], "string", `${lang} ${k}`);
    }
  }
});

// ---------------- L2-A3 URL routing: "/FIA01/{ProductSN}" next to the legacy "/v3/{ProductType}/{ProductSN}" ----------------

test("parseProductPath: /FIA01/{SN} gives the same result as /v3/FIA01/{SN} (T46-T48)", () => {
  for (const sn of ["9875513-04158", "9875513-04159", "9875513-04160", "9875513-04161", "9875513-04162", "9875513-09999"]) {
    const a = plain(core.parseProductPath("/FIA01/" + sn));
    const b = plain(core.parseProductPath("/v3/FIA01/" + sn));
    assert.deepEqual(a, { productType: "FIA01", productSn: sn });
    assert.deepEqual(a, b);
  }
  // same decoding as the legacy path
  assert.deepEqual(plain(core.parseProductPath("/FIA01/a%20b")), plain(core.parseProductPath("/v3/FIA01/a%20b")));
  assert.equal(core.parseProductPath("/FIA01/%E0%A4%A"), null);
});

test("parseProductPath: invalid / non-product paths are rejected (T49)", () => {
  for (const p of ["/FIA01", "/FIA01/", "/FIA01/x/", "/FIA01/x/y", "/FIA01//x", "//FIA01/x", "/fia01/9875513-04158",
                   "/Fia01/x", "/FIA02/x", "/NOPE/x", "/v3/v3/FIA01/9875513-04158", "/v4/FIA01/x", "/FIA01/v3/x",
                   "/api/v1/labels/FIA01/9875513-04158", "/api/v1/health", "/v3-assets/v3-core.js",
                   "/v3-assets/etica-logo.svg", "/nginx-health", "/__fia01_err/404.html", "FIA01/x", " /FIA01/x"]) {
    assert.equal(core.parseProductPath(p), null, p);
  }
});

test("parseProductPath: legacy /v3/ behaviour unchanged (T47, T50)", () => {
  // any segment text is still accepted under /v3/ (the API decides), exactly as before
  assert.deepEqual(plain(core.parseProductPath("/v3/NOPE/x")), { productType: "NOPE", productSn: "x" });
  assert.deepEqual(plain(core.parseProductPath("/v3/fia01/9875513-04158")), { productType: "fia01", productSn: "9875513-04158" });
  assert.equal(core.apiUrl("FIA01", "9875513-04158"), "/api/v1/labels/FIA01/9875513-04158");
});
