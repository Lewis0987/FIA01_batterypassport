// V2-B Mock-notice refinement: Browser / RWD verification (derived from v2b_cdp.mjs; banner metrics,
// structured console entries, data-driven Mock expectation).
// V2-B Browser / RWD verification via Chrome DevTools Protocol (Node built-in WebSocket + fetch, no packages).
// Derived from the V2-A bv_cdp.mjs (same launch flags, exact viewport via Emulation.setDeviceMetricsOverride).
// usage: node v2b_cdp.mjs <browser exe> <debug port> <label> <out dir> <profile dir> <mode chrome|edge|shots> [shots.json]
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { join } from "node:path";

const [exe, dport, blabel, outDir, profile, mode, shotsFile] = process.argv.slice(2);
const shotDir = join(outDir, "screenshots", blabel);
mkdirSync(shotDir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const V1 = "http://127.0.0.1:8000", V2 = "http://127.0.0.1:8001";
const SNS = ["9875513-04158", "9875513-04159", "9875513-04160", "9875513-04161", "9875513-04162"];
const WIDTHS = [360, 390, 599, 600, 768, 959, 960, 1280, 1920];

const proc = spawn(exe, [
  "--headless=new", `--remote-debugging-port=${dport}`, "--remote-debugging-address=127.0.0.1",
  `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check", "--disable-extensions",
  "--disable-background-networking", "--disable-sync", "--disable-component-update", "--disable-default-apps",
  "--disable-features=Translate,OptimizationHints,MediaRouter", "--allow-file-access-from-files", "about:blank",
], { stdio: "ignore" });

let wsUrl = null, version = null;
for (let i = 0; i < 60 && !wsUrl; i++) {
  await sleep(250);
  try {
    version = await (await fetch(`http://127.0.0.1:${dport}/json/version`)).json();
    const list = await (await fetch(`http://127.0.0.1:${dport}/json/list`)).json();
    const page = list.find((t) => t.type === "page");
    if (page) wsUrl = page.webSocketDebuggerUrl;
  } catch {}
}
if (!wsUrl) { console.error("no CDP page"); proc.kill(); process.exit(2); }

const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));
let nextId = 1;
const pending = new Map(), listeners = [];
ws.addEventListener("message", (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { res, rej } = pending.get(msg.id); pending.delete(msg.id);
    msg.error ? rej(new Error(JSON.stringify(msg.error))) : res(msg.result);
  } else if (msg.method) listeners.forEach((l) => l(msg));
});
const send = (method, params = {}) => new Promise((res, rej) => {
  const id = nextId++; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params }));
});
const waitEvent = (name, timeout = 10000) => new Promise((res, rej) => {
  const t = setTimeout(() => rej(new Error("timeout " + name)), timeout);
  const l = (m) => { if (m.method === name) { clearTimeout(t); listeners.splice(listeners.indexOf(l), 1); res(m); } };
  listeners.push(l);
});

let net = [], consoleMsgs = [], consoleRaw = [], statuses = {};
listeners.push((m) => {
  if (m.method === "Network.requestWillBeSent") net.push(m.params.request.url);
  if (m.method === "Network.responseReceived") statuses[m.params.response.url] = m.params.response.status;
  if (m.method === "Runtime.consoleAPICalled" && ["error", "warning", "assert"].includes(m.params.type))
    { consoleMsgs.push(`console.${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(" ")}`);
      consoleRaw.push({ source: "console-api", level: m.params.type, text: m.params.args.map((a) => a.value ?? a.description).join(" "), url: null }); }
  if (m.method === "Runtime.exceptionThrown") { consoleMsgs.push(`exception: ${m.params.exceptionDetails.text}`);
    consoleRaw.push({ source: "exception", level: "error", text: m.params.exceptionDetails.text, url: null }); }
  if (m.method === "Log.entryAdded" && ["error", "warning"].includes(m.params.entry.level))
    { consoleMsgs.push(`log.${m.params.entry.level}: ${m.params.entry.text} ${m.params.entry.url ?? ""}`);
      consoleRaw.push({ source: m.params.entry.source, level: m.params.entry.level, text: m.params.entry.text, url: m.params.entry.url ?? null }); }
});
for (const d of ["Page", "Runtime", "Log", "Network", "DOM"]) await send(`${d}.enable`);
await send("Network.setCacheDisabled", { cacheDisabled: true });

async function viewport(width, height = 800) {
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
  await send("Emulation.setTouchEmulationEnabled", { enabled: width < 600 });
}
async function go(url) {
  const loaded = waitEvent("Page.loadEventFired");
  await send("Page.navigate", { url });
  await loaded; await sleep(150);
}
async function evaluate(expr) {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
  return r.result.value;
}

const METRICS = `(() => {
  const de = document.documentElement, q = (s) => [...document.querySelectorAll(s)];
  const R = (e) => { const r = e.getBoundingClientRect(); return {x:r.left, y:r.top+scrollY, w:r.width, h:r.height, r:r.right, b:r.bottom+scrollY}; };
  const hit = (a, b) => a.x < b.r - 0.5 && b.x < a.r - 0.5 && a.y < b.b - 0.5 && b.y < a.b - 0.5;
  const cardEls = q("section.info-card[data-card]");
  const cards = cardEls.map((e) => ({key: e.dataset.card, ...R(e)}));
  const overlap = [];
  for (let i = 0; i < cards.length; i++) for (let j = i + 1; j < cards.length; j++) if (hit(cards[i], cards[j])) overlap.push(cards[i].key + "/" + cards[j].key);
  // inside every card: text boxes stay inside the card, nothing scrolls/clips, fields do not overlap each other
  const outside = [], clipped = [], fieldOverlap = [];
  for (const card of cardEls) {
    const c = R(card);
    for (const e of card.querySelectorAll("h2, dt, dd, li")) {
      const r = R(e), cs = getComputedStyle(e);
      if (r.x < c.x - 0.5 || r.r > c.r + 0.5 || r.b > c.b + 0.5) outside.push(card.dataset.card + ":" + e.tagName + ":" + e.textContent.trim().slice(0, 30));
      if (e.scrollWidth > e.clientWidth + 1 || (cs.overflowY !== "visible" && e.scrollHeight > e.clientHeight + 1)
          || cs.textOverflow === "ellipsis" || (cs.webkitLineClamp && cs.webkitLineClamp !== "none"))
        clipped.push(card.dataset.card + ":" + e.tagName + ":" + e.textContent.trim().slice(0, 30));
    }
    const fs = [...card.querySelectorAll(".field")].map(R);
    for (let i = 0; i < fs.length; i++) for (let j = i + 1; j < fs.length; j++) if (hit(fs[i], fs[j])) fieldOverlap.push(card.dataset.card + ":" + i + "/" + j);
    for (const f of card.querySelectorAll(".field")) {
      const dt = f.querySelector("dt"), dd = f.querySelector("dd");
      if (dt && dd && hit(R(dt), R(dd))) fieldOverlap.push(card.dataset.card + ":dt/dd:" + dt.textContent.trim());
    }
  }
  const trunc = q("dt,dd,li,h1,h2,.brand,.subtitle,summary,.demo-notice,.mock-notice,.lang-list a,footer div,p")
    .filter((e) => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== "visible" || (e.getBoundingClientRect().right > de.clientWidth + 0.5))
    .map((e) => e.tagName + "." + e.className + ":" + e.textContent.trim().slice(0, 30));
  const bb = document.querySelector(".brand-block, .brand-row > div"), lm = document.querySelector(".lang-menu summary, nav.lang");
  let headerOverlap = null;
  if (bb && lm) { const a = bb.getBoundingClientRect(), b = lm.getBoundingClientRect();
    headerOverlap = a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom; }
  // colours / contrast
  const rgb = (s) => { const m = s.match(/[\\d.]+/g); return m ? m.map(Number) : [0,0,0,0]; };
  const bgOf = (e) => { for (let n = e; n; n = n.parentElement) { const c = rgb(getComputedStyle(n).backgroundColor); if (c.length < 4 || c[3] > 0) return c.slice(0,3); } return [255,255,255]; };
  const lum = (c) => { const v = c.slice(0,3).map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126*v[0] + 0.7152*v[1] + 0.0722*v[2]; };
  const contrast = (a, b) => { const [l1, l2] = [lum(a), lum(b)].sort((x, y) => y - x); return Math.round((l1 + 0.05) / (l2 + 0.05) * 100) / 100; };
  const notice = (sel) => { const e = document.querySelector(sel); if (!e) return null; const cs = getComputedStyle(e), r = R(e), fg = rgb(cs.color), bg = bgOf(e);
    return { text: e.textContent.trim(), ...r, fontSize: cs.fontSize, fontWeight: cs.fontWeight, color: cs.color, background: "rgb(" + bg.join(",") + ")",
      ownBackground: cs.backgroundColor, textAlign: cs.textAlign, padding: cs.padding, border: cs.borderTopWidth + " " + cs.borderTopStyle,
      contrast: contrast(fg, bg), visible: r.w > 0 && r.h > 0 && r.r <= de.clientWidth + 0.5 && r.x >= -0.5,
      parent: e.parentElement.tagName + "." + e.parentElement.className }; };
  const mockN = notice(".mock-notice"), demoN = notice(".demo-notice");
  const bannerEl = document.querySelector(".demo-notice"), mockEls = q(".mock-notice");
  let banner = null;
  if (bannerEl) {
    const rng = document.createRange(), textRects = [];
    for (const n of bannerEl.childNodes) if (n.nodeType === 3 && n.textContent.trim()) { rng.selectNodeContents(n); textRects.push(...[...rng.getClientRects()].map((r) => ({t: r.top + scrollY, b: r.bottom + scrollY, l: r.left, r: r.right}))); }
    const demoLine = [...bannerEl.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
    const br = R(bannerEl), header = document.querySelector(".site-header"), hb = header ? R(header) : null;
    const lh = parseFloat(getComputedStyle(bannerEl).lineHeight) || 24;
    banner = { tag: bannerEl.tagName, html: bannerEl.outerHTML, demoLine, ...br, scrollW: bannerEl.scrollWidth, clientW: bannerEl.clientWidth,
      demoLines: new Set(textRects.map((r) => Math.round(r.t))).size, demoTextBottom: textRects.length ? Math.max(...textRects.map((r) => r.b)) : null,
      demoTextInside: textRects.every((r) => r.l >= br.x - 0.5 && r.r <= br.r + 0.5), lineHeight: lh,
      totalLines: Math.round((br.h - parseFloat(getComputedStyle(bannerEl).paddingTop) - parseFloat(getComputedStyle(bannerEl).paddingBottom)) / lh),
      headerBottom: hb ? hb.b : null, firstCardTop: cards[0] ? cards[0].y : null,
      style: (() => { const cs = getComputedStyle(bannerEl); return { bg: cs.backgroundColor, color: cs.color, fontSize: cs.fontSize, textAlign: cs.textAlign, padding: cs.padding, fontWeight: cs.fontWeight }; })() };
  }
  const mocks = mockEls.map((e) => { const r = R(e), cs = getComputedStyle(e), rs = [...e.getClientRects()];
    return { text: e.textContent.trim(), tag: e.tagName, inBanner: !!e.closest(".demo-notice"), inMain: !!e.closest("main"), display: cs.display,
      dataMock: e.dataset.mock ?? null, ...r, lines: new Set(rs.map((x) => Math.round(x.top))).size, color: cs.color, fontSize: cs.fontSize,
      fontWeight: cs.fontWeight, textAlign: cs.textAlign, scrollW: e.scrollWidth, clientW: e.clientWidth }; });
  const bodyText = document.body.innerText;
  const firstCard = cards[0];
  const mockOverlap = mockN ? [demoN, firstCard].filter(Boolean).some((o) => hit(mockN, o)) : null;
  const cardFields = q(".info-card [data-field]").map((e) => ({ key: e.dataset.field, state: e.dataset.state, text: e.innerText,
    items: [...e.querySelectorAll("li")].map((li) => li.textContent), h: Math.round(e.getBoundingClientRect().height),
    lines: Math.round(e.getBoundingClientRect().height / (parseFloat(getComputedStyle(e).lineHeight) || 1)) }));
  return {
    innerWidth, clientWidth: de.clientWidth, scrollWidth: de.scrollWidth, docHeight: de.scrollHeight,
    hScroll: de.scrollWidth > de.clientWidth, mq600: matchMedia("(min-width: 600px)").matches, mq960: matchMedia("(min-width: 960px)").matches,
    lang: de.lang, title: document.title, cards: cards.length, cardOrder: cards.map((c) => c.key),
    columns: [...new Set(cards.map((c) => Math.round(c.x)))].length, cardWidth: cards.length ? Math.round(cards[0].w) : null,
    overlap, outside, clipped, fieldOverlap, trunc, headerOverlap,
    cardFields, fieldCount: cardFields.length,
    mockNotice: mockN, demoNotice: demoN, mockOverlap, banner, mocks, dataMockCount: q("[data-mock]").length, bodyText, mockBeforeCards: mockN && firstCard ? mockN.b <= firstCard.y + 0.5 : null,
    links: q("a[href]").map((a) => a.getAttribute("href")), imgs: q("img").length, scripts: q("script").length,
    svgs: q("svg").length, cookie: document.cookie,
  };
})()`;
async function shot(name, full = true) {
  let params = { format: "png" };
  if (full) {
    const m = await send("Page.getLayoutMetrics");
    const s = m.cssContentSize || m.contentSize;
    params = { format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width: s.width, height: s.height, scale: 1 } };
  }
  const r = await send("Page.captureScreenshot", params);
  writeFileSync(join(shotDir, name + ".png"), Buffer.from(r.data, "base64"));
  return name + ".png";
}

const results = { browser: blabel, version: version?.Browser, userAgent: version?.["User-Agent"], pages: [], interactions: [] };
async function page(name, url, width, { screenshot = true, full = true, metrics = true } = {}) {
  net = []; consoleMsgs = []; consoleRaw = []; statuses = {};
  await viewport(width);
  await go(url);
  const m = metrics ? await evaluate(METRICS) : {};
  const origin = url.startsWith("file:") ? "file://" : new URL(url).origin;
  const external = url.startsWith("file:") ? [] : net.filter((u) => !u.startsWith(origin + "/") && !u.startsWith("data:") && u !== "about:blank");
  const cookies = url.startsWith("file:") ? 0 : (await send("Network.getCookies", { urls: [origin] })).cookies.length;
  const file = screenshot ? await shot(name, full) : null;
  const rec = { name, url, requestedWidth: width, httpStatus: statuses[url] ?? null, ...m, requests: [...net], external,
    console: [...consoleMsgs], consoleRaw: [...consoleRaw], statuses: { ...statuses }, cookies, screenshot: file };
  results.pages.push(rec);
  return rec;
}
async function clickCenter(selector) {
  const r = await evaluate(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); e.scrollIntoView({block:"center"}); const b = e.getBoundingClientRect(); return [b.left + b.width/2, b.top + b.height/2]; })()`);
  for (const type of ["mousePressed", "mouseReleased"])
    await send("Input.dispatchMouseEvent", { type, x: r[0], y: r[1], button: "left", clickCount: 1 });
  await sleep(150);
}
async function key(k) {
  const codes = { Tab: [9, "Tab"], Enter: [13, "Enter"], " ": [32, "Space"] };
  const [kc, code] = codes[k];
  await send("Input.dispatchKeyEvent", { type: "rawKeyDown", key: k, code, windowsVirtualKeyCode: kc, nativeVirtualKeyCode: kc });
  if (k === "Enter") await send("Input.dispatchKeyEvent", { type: "char", key: k, text: "\r", unmodifiedText: "\r" });
  if (k === " ") await send("Input.dispatchKeyEvent", { type: "char", key: k, text: " ", unmodifiedText: " " });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code, windowsVirtualKeyCode: kc, nativeVirtualKeyCode: kc });
  await sleep(120);
}
const active = () => evaluate(`(() => { const a = document.activeElement; return a ? a.tagName + "|" + (a.getAttribute("href") || a.textContent.trim().slice(0, 20)) : null; })()`);
const isOpen = () => evaluate(`document.querySelector("details.lang-menu").open`);
const LG = [["en", "?lang=en"], ["zhTW", "?lang=zh-TW"]];
const EXPECT = JSON.parse(readFileSync(process.env.V2R_EXPECT, "utf-8"));  // {sn: {is_mock: bool}, mock_text: {en, zh-TW}}

async function langMenu(sn, w, tag) {
  const P = `/FIA01/${sn}`;
  await page(`lang_closed_${tag}`, V2 + P, w, { screenshot: false });
  const before = await isOpen();
  await clickCenter("details.lang-menu summary");
  const afterOpen = await isOpen();
  await shot(`lang_menu_open_${tag}`, false);
  const items = await evaluate(`[...document.querySelectorAll(".lang-list a")].map(a => [a.textContent.trim(), a.getAttribute("href"), a.getAttribute("aria-current")])`);
  const menuVisible = await evaluate(`(() => { const r = document.querySelector(".lang-list").getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.right <= document.documentElement.clientWidth + 0.5; })()`);
  const menuOverMock = await evaluate(`(() => { const l = document.querySelector(".lang-list").getBoundingClientRect(); const m = document.querySelector(".mock-notice"); if (!m) return null; const s = getComputedStyle(document.querySelector(".lang-list")); return { menuZ: s.zIndex, menuBottom: l.bottom, mockTop: m.getBoundingClientRect().top, topElementAtMenuCenter: document.elementFromPoint(l.left + l.width/2, l.top + l.height/2)?.closest(".lang-list") !== null }; })()`);
  await clickCenter("details.lang-menu summary");
  const afterClose = await isOpen();
  results.interactions.push({ test: `mouse open/close ${sn} @${w}`, before, afterOpen, afterClose, items, menuVisible, menuOverMock,
    pass: before === false && afterOpen === true && afterClose === false && menuVisible && (!menuOverMock || menuOverMock.topElementAtMenuCenter) });
  await clickCenter("details.lang-menu summary");
  const nav = waitEvent("Page.loadEventFired");
  await clickCenter('.lang-list a[href="?lang=zh-TW"]');
  await nav; await sleep(150);
  const loc = await evaluate("location.href"), lang = await evaluate("document.documentElement.lang");
  const snNow = await evaluate(`document.querySelector('[data-field="product_sn"]').textContent`);
  const mockText = await evaluate(`(document.querySelector(".mock-notice")||{}).textContent || null`);
  const mockCount = await evaluate(`document.querySelectorAll(".mock-notice").length`);
  const wantMock = EXPECT.sn[sn].is_mock ? EXPECT.mock_text["zh-TW"] : null;
  results.interactions.push({ test: `mouse select zh-TW ${sn} @${w}`, location: loc, lang, sn: snNow, mockText, mockCount, wantMock,
    pass: loc === V2 + P + "?lang=zh-TW" && lang === "zh-TW" && snNow === sn && mockText === wantMock && mockCount === (wantMock ? 1 : 0) });
}

if (mode === "chrome" || mode === "edge") {
  const full = mode === "chrome";
  // five products x en/zh-TW at 390 and 1280 (Chrome and Edge)
  for (const sn of SNS) for (const w of [390, 1280]) for (const [lg, q] of LG)
    await page(`p_${sn.slice(-5)}_${lg}_${w}`, `${V2}/FIA01/${sn}${q}`, w);
  // 04158 and 04162 at all nine widths x en/zh-TW (Chrome); Edge: 360 and 1920 extra
  const rwdW = WIDTHS.filter((w) => w !== 390 && w !== 1280);
  for (const sn of ["9875513-04158", "9875513-04162"]) for (const w of rwdW) for (const [lg, q] of LG)
    await page(`p_${sn.slice(-5)}_${lg}_${w}`, `${V2}/FIA01/${sn}${q}`, w);
  if (full) {
    // V2-A comparison set: same URLs and widths as the V2-A refinement screenshots
    for (const sn of SNS) await page(`v2_product_${sn}_390`, `${V2}/FIA01/${sn}`, 390);
    for (const w of [390, 1280]) for (const [lg, q] of LG) await page(`rwd_v2_${lg}_${w}`, `${V2}/FIA01/9875513-04158${q}`, w);
    // V1 untouched
    for (const sn of SNS) await page(`v1_${sn.slice(-5)}_390`, `${V1}/FIA01/${sn}`, 390, { screenshot: sn === "9875513-04158" });
    await page("v2_error404_en_390", V2 + "/FIA01/0000000-00000", 390);
    await page("v2_error404_zhTW_390", V2 + "/FIA01/0000000-00000?lang=zh-TW", 390);
  }
  await langMenu("9875513-04158", 390, "04158_390");
  await langMenu("9875513-04160", 390, "04160_390");
  if (full) { await langMenu("9875513-04158", 1280, "04158_1280"); await langMenu("9875513-04162", 360, "04162_360"); }

  // Keyboard on a Mock page
  const P = "/FIA01/9875513-04158";
  await page("kbd_start", V2 + P + "?lang=zh-TW", 390, { screenshot: false });
  const path = []; let found = false;
  for (let i = 0; i < 8 && !found; i++) { await key("Tab"); const a = await active(); path.push(a); found = (a || "").startsWith("SUMMARY"); }
  await key("Enter"); const kOpen = await isOpen();
  await shot("lang_menu_keyboard_open_04158_390", false);
  await key("Tab"); const first = await active();
  const nav2 = waitEvent("Page.loadEventFired");
  await evaluate(`document.querySelector('.lang-list a[href="?lang=en"]').focus()`);
  await key("Enter"); await nav2; await sleep(150);
  const kLoc = await evaluate("location.href"), kLang = await evaluate("document.documentElement.lang");
  await evaluate(`document.querySelector("details.lang-menu summary").focus()`);
  await key(" "); const sOpen = await isOpen(); await key(" "); const sClosed = await isOpen();
  results.interactions.push({ test: "keyboard 04158", tabPath: path, summaryReached: found, enterOpens: kOpen, firstItemAfterTab: first,
    enterOnEnglish: kLoc, langAfter: kLang, spaceOpens: sOpen, spaceCloses: sClosed === false,
    pass: found && kOpen === true && (first || "").includes("?lang=en") && kLoc === V2 + P + "?lang=en" && kLang === "en" && sOpen === true && sClosed === false });
  await send("Emulation.setScriptExecutionDisabled", { value: true });
  net = []; await go(V2 + P);
  await clickCenter("details.lang-menu summary");
  const jsOffOpen = await isOpen();
  await send("Emulation.setScriptExecutionDisabled", { value: false });
  results.interactions.push({ test: "JavaScript disabled: summary click opens menu (04158)", open: jsOffOpen, pass: jsOffOpen === true });
} else if (mode === "shots") {
  for (const s of JSON.parse(readFileSync(shotsFile, "utf-8")))
    await page(s.name, s.url, s.width ?? 390, { full: s.full ?? true, metrics: s.metrics ?? true });
}

writeFileSync(join(outDir, `cdp_results_${blabel}.json`), JSON.stringify(results, null, 1) + "\n");
await send("Browser.close").catch(() => {});
await sleep(500);
try { proc.kill(); } catch {}
console.log(`${blabel}: pages=${results.pages.length} interactions=${results.interactions.map((i) => i.pass).join(",")}`);
