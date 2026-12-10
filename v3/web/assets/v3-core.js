/* FIA01 V3 CSR Frontend - core logic (V3-P4). No DOM access: runs in the browser and under `node --test` (node:vm).

   Display rules are the V2 SSR rules (v2/app/presentation.py):
   - null -> "na" (N/A); [] -> "none" (NONE); blank text -> "na"; anything else is a value ("0" is a value).
   - value + unit -> "value unit" (original strings, so "3.60" stays "3.60").
   - last_updated "YYYY-MM-DDTHH:MM:SS+HH:MM" -> "YYYY-MM-DD HH:MM (UTC+HH:MM)" (text only, no time-zone conversion).
   - UL information: ul_status "not_provided" -> N/A.
   I18N and CARD_LAYOUT are generated from v2/app/i18n.py and v2/app/presentation.py (only demo_notice and the V3
   state texts differ); tests compare them with V2.
   Responses are accepted only when they match the V3 API contract exactly (26 fields, types, error codes);
   anything else is the "invalid" state and is never rendered as product data. */
(function (root) {
  "use strict";

  var I18N = /* I18N-JSON-BEGIN */{
  "en": {
    "brand": "ETICA",
    "subtitle": "Digital Product Label",
    "footer": "Digital Product Label System",
    "demo_notice": "V3 Demo — sample data only, not actual product information.",
    "mock_notice": "Mock Data — For demonstration purposes only.",
    "lang_switch": "Language",
    "na": "N/A",
    "none": "NONE",
    "card_identification": "Product Identification",
    "card_label": "Label Information",
    "card_manufacturing": "Manufacturing Information",
    "card_specifications": "Product Specifications",
    "card_certification": "Certification Information",
    "card_safety": "Safety Information",
    "card_environmental": "Environmental Information",
    "card_documents": "Related Documents",
    "product_type": "Product Type",
    "product_sn": "Product S/N",
    "model": "Model",
    "part_number": "Part Number",
    "label_date": "Label Date",
    "label_version": "Label Version",
    "last_updated": "Last Updated",
    "manufacturing_place": "Manufacturing Place",
    "manufacturing_date": "Manufacturing Date",
    "manufacturer": "Manufacturer",
    "voltage": "Voltage",
    "rated_capacity": "Rated Capacity",
    "mass": "Mass",
    "chemistry": "Chemistry",
    "ul_information": "UL Information",
    "other_certifications": "Other Certifications",
    "safety_precautions": "Safety Precautions",
    "extinguishing_agent": "Extinguishing Agent",
    "hazardous_substances": "Hazardous Substances",
    "disposal_recycling": "Disposal & Recycling",
    "collection_symbols": "Collection Symbols",
    "documents": "Documents",
    "error_404_title": "Product not found",
    "error_404_body": "No label data was found for this product.",
    "error_503_title": "Label data temporarily unavailable",
    "error_503_body": "Please try again later.",
    "error_500_title": "An unexpected error occurred",
    "error_500_body": "Please try again later.",
    "error_other_title": "Request not supported",
    "error_other_body": "This request cannot be processed.",
    "error_code": "Error",
    "loading": "Loading product information…",
    "retry": "Try again",
    "error_network_title": "Unable to connect",
    "error_network_body": "Please check the connection and try again.",
    "error_timeout_title": "The request timed out",
    "error_timeout_body": "Please try again.",
    "error_invalid_title": "Unexpected response",
    "error_invalid_body": "The label data could not be displayed. Please try again later."
  },
  "zh-TW": {
    "brand": "ETICA",
    "subtitle": "電子產品標籤",
    "footer": "電子產品標籤系統",
    "demo_notice": "V3 Demo — 僅為示範資料，非正式產品資訊。",
    "mock_notice": "模擬資料 — 僅供功能展示使用。",
    "lang_switch": "語言",
    "na": "N/A",
    "none": "NONE",
    "card_identification": "產品識別",
    "card_label": "標籤資訊",
    "card_manufacturing": "製造資訊",
    "card_specifications": "產品規格",
    "card_certification": "認證資訊",
    "card_safety": "安全資訊",
    "card_environmental": "環境資訊",
    "card_documents": "相關文件",
    "product_type": "產品類別",
    "product_sn": "產品序號",
    "model": "型號",
    "part_number": "料號",
    "label_date": "標籤日期",
    "label_version": "標籤版本",
    "last_updated": "最後更新",
    "manufacturing_place": "製造地",
    "manufacturing_date": "製造日期",
    "manufacturer": "製造商",
    "voltage": "電壓",
    "rated_capacity": "額定容量",
    "mass": "重量",
    "chemistry": "化學系統",
    "ul_information": "UL 資訊",
    "other_certifications": "其他認證",
    "safety_precautions": "安全注意事項",
    "extinguishing_agent": "滅火劑",
    "hazardous_substances": "有害物質",
    "disposal_recycling": "廢棄與回收",
    "collection_symbols": "回收標示",
    "documents": "文件",
    "error_404_title": "查無產品資料",
    "error_404_body": "找不到此產品的標籤資料。",
    "error_503_title": "標籤資料暫時無法使用",
    "error_503_body": "請稍後再試。",
    "error_500_title": "系統發生錯誤",
    "error_500_body": "請稍後再試。",
    "error_other_title": "不支援的請求",
    "error_other_body": "無法處理此請求。",
    "error_code": "錯誤代碼",
    "loading": "正在載入產品資訊…",
    "retry": "重試",
    "error_network_title": "無法連線",
    "error_network_body": "請確認網路連線後再試一次。",
    "error_timeout_title": "請求逾時",
    "error_timeout_body": "請再試一次。",
    "error_invalid_title": "無法辨識的回應",
    "error_invalid_body": "無法顯示標籤資料，請稍後再試。"
  }
}/* I18N-JSON-END */;
  var CARD_LAYOUT = /* LAYOUT-JSON-BEGIN */[["identification", ["product_type", "product_sn", "model", "part_number"]], ["label", ["label_date", "label_version", "last_updated"]], ["manufacturing", ["manufacturing_place", "manufacturing_date", "manufacturer"]], ["specifications", ["voltage", "rated_capacity", "mass", "chemistry"]], ["certification", ["ul_information", "other_certifications"]], ["safety", ["safety_precautions", "extinguishing_agent", "hazardous_substances"]], ["environmental", ["disposal_recycling", "collection_symbols"]], ["documents", ["documents"]]]/* LAYOUT-JSON-END */;
  var PUBLIC_FIELDS = /* FIELDS-JSON-BEGIN */["product_type", "product_sn", "label_date", "voltage", "voltage_unit", "ul_status", "model", "part_number", "label_version", "last_updated", "manufacturing_place", "manufacturing_date", "manufacturer", "rated_capacity", "rated_capacity_unit", "mass", "mass_unit", "chemistry", "other_certifications", "safety_precautions", "extinguishing_agent", "hazardous_substances", "disposal_recycling", "collection_symbols", "documents", "is_mock_data"]/* FIELDS-JSON-END */;

  var DEFAULT_LANG = "en";
  var SUPPORTED_LANGS = ["en", "zh-TW"];
  var LANG_NAMES = { "en": "English", "zh-TW": "繁體中文" };
  var PRIMARY_FIELD = "product_type";
  var TIMEOUT_MS = 10000;
  var MAX_ECHO = 64;

  var IDENT_RE = /^[A-Za-z0-9-]{1,64}$/;
  var DATE_RE = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/;
  var DATETIME_RE = /^([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2}:[0-9]{2}):[0-9]{2}([+-][0-9]{2}):([0-9]{2})$/;
  var DECIMAL_RE = /^[0-9]+(\.[0-9]+)?$/;
  var JSON_TYPE_RE = /^application\/json\s*(;|$)/i;
  var NULLABLE_TEXT = ["model", "part_number", "label_version", "manufacturing_place", "manufacturer", "chemistry",
    "extinguishing_agent", "disposal_recycling"];
  var NULLABLE_LISTS = ["other_certifications", "safety_precautions", "hazardous_substances", "collection_symbols",
    "documents"];
  // HTTP status -> [expected error code, UI state]
  var API_ERRORS = { 404: ["PRODUCT_NOT_FOUND", "not_found"], 503: ["DATA_UNAVAILABLE", "unavailable"],
    500: ["INTERNAL_ERROR", "internal"] };
  // UI state -> [i18n key prefix, retry button, show HTTP status]
  var STATE_TEXT = {
    not_found: ["error_404", false, true], unavailable: ["error_503", true, true], internal: ["error_500", true, true],
    network: ["error_network", true, false], timeout: ["error_timeout", true, false], invalid: ["error_invalid", true, false]
  };

  function hasOwn(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function isPlainObject(v) {
    return v !== null && typeof v === "object" && !Array.isArray(v);
  }

  function sameKeys(obj, keys) {
    var own = Object.keys(obj);
    if (own.length !== keys.length) { return false; }
    for (var i = 0; i < keys.length; i++) { if (!hasOwn(obj, keys[i])) { return false; } }
    return true;
  }

  function isStringList(v) {
    if (!Array.isArray(v)) { return false; }
    for (var i = 0; i < v.length; i++) { if (typeof v[i] !== "string") { return false; } }
    return true;
  }

  function resolveLang(value) {
    return SUPPORTED_LANGS.indexOf(value) >= 0 ? value : DEFAULT_LANG;
  }

  function strings(lang) { return I18N[resolveLang(lang)]; }

  /* Product page path -> decoded parts, or null. Two forms, same result for the same product:
     "/v3/{ProductType}/{ProductSN}" (legacy, unchanged) and "/FIA01/{ProductSN}" (L2-A3: no version prefix, FIA01 only,
     case-sensitive). Same decoding for both; identifiers are still checked by the API (IDENT_RE / product lookup). */
  var LEGACY_PRODUCT_PATH = /^\/v3\/([^/]+)\/([^/]+)$/;
  var PRODUCT_PATH = /^\/(FIA01)\/([^/]+)$/;

  function parseProductPath(pathname) {
    var p = typeof pathname === "string" ? pathname : "";
    var m = LEGACY_PRODUCT_PATH.exec(p) || PRODUCT_PATH.exec(p);
    if (!m) { return null; }
    try {
      return { productType: decodeURIComponent(m[1]), productSn: decodeURIComponent(m[2]) };
    } catch (e) {
      return null;
    }
  }

  /* Relative API path on the same origin (no host, IP or port). */
  function apiUrl(productType, productSn) {
    return "/api/v1/labels/" + encodeURIComponent(productType) + "/" + encodeURIComponent(productSn);
  }

  /* The 26-field data object of a 200 response, checked against the V3 API contract. */
  function validateData(data, productType, productSn) {
    var i, k;
    if (!isPlainObject(data) || !sameKeys(data, PUBLIC_FIELDS)) { return false; }
    if (typeof data.product_type !== "string" || !IDENT_RE.test(data.product_type) || data.product_type !== productType) { return false; }
    if (typeof data.product_sn !== "string" || !IDENT_RE.test(data.product_sn) || data.product_sn !== productSn) { return false; }
    if (typeof data.label_date !== "string" || !DATE_RE.test(data.label_date)) { return false; }
    if (typeof data.voltage !== "string" || !DECIMAL_RE.test(data.voltage) || data.voltage_unit !== "V") { return false; }
    if (data.ul_status !== "not_provided") { return false; }
    for (i = 0; i < NULLABLE_TEXT.length; i++) {
      k = NULLABLE_TEXT[i];
      if (data[k] !== null && typeof data[k] !== "string") { return false; }
    }
    for (i = 0; i < NULLABLE_LISTS.length; i++) {
      k = NULLABLE_LISTS[i];
      if (data[k] !== null && !isStringList(data[k])) { return false; }
    }
    if (data.last_updated !== null && (typeof data.last_updated !== "string" || !DATETIME_RE.test(data.last_updated))) { return false; }
    if (data.manufacturing_date !== null && (typeof data.manufacturing_date !== "string" || !DATE_RE.test(data.manufacturing_date))) { return false; }
    if (!validPair(data.rated_capacity, data.rated_capacity_unit, ["mAh", "Ah"])) { return false; }
    if (!validPair(data.mass, data.mass_unit, ["g", "kg"])) { return false; }
    if (data.is_mock_data !== true && data.is_mock_data !== false && data.is_mock_data !== null) { return false; }
    return true;
  }

  function validPair(value, unit, units) {
    if (value === null && unit === null) { return true; }
    return typeof value === "string" && DECIMAL_RE.test(value) && units.indexOf(unit) >= 0;
  }

  /* One HTTP response -> UI result. Never throws; never returns data unless the response matches the contract. */
  function interpretResponse(status, contentType, bodyText, productType, productSn) {
    var body, expected;
    try {
      if (typeof contentType !== "string" || !JSON_TYPE_RE.test(contentType.trim())) {
        return { state: "invalid", status: status };
      }
      body = JSON.parse(bodyText);
      if (status === 200) {
        if (isPlainObject(body) && sameKeys(body, ["ok", "api_version", "data"]) && body.ok === true &&
            body.api_version === "v1" && validateData(body.data, productType, productSn)) {
          return { state: "success", status: 200, data: body.data };
        }
        return { state: "invalid", status: status };
      }
      expected = hasOwn(API_ERRORS, status) ? API_ERRORS[status] : null;
      if (expected && isPlainObject(body) && sameKeys(body, ["ok", "error"]) && body.ok === false &&
          isPlainObject(body.error) && sameKeys(body.error, ["code", "message"]) && body.error.code === expected[0] &&
          typeof body.error.message === "string") {
        return { state: expected[1], status: status };
      }
      return { state: "invalid", status: status };
    } catch (e) {
      return { state: "invalid", status: status };
    }
  }

  /* GET the label with a timeout that covers the whole request, including reading the body.
     env: { fetch, setTimeout, clearTimeout, AbortController (optional), timeoutMs (optional) } */
  function fetchLabel(env, productType, productSn) {
    var controller = env.AbortController ? new env.AbortController() : null;
    var timer = null;
    var timeout = new Promise(function (resolve) {
      timer = env.setTimeout(function () {
        if (controller) { try { controller.abort(); } catch (e) { /* ignore */ } }
        resolve({ state: "timeout", status: null });
      }, env.timeoutMs || TIMEOUT_MS);
    });
    var work = Promise.resolve().then(function () {
      return env.fetch(apiUrl(productType, productSn), {
        method: "GET", headers: { "Accept": "application/json" }, cache: "no-store",
        credentials: "same-origin", redirect: "error", signal: controller ? controller.signal : undefined
      });
    }).then(function (res) {
      return res.text().then(function (text) {
        var ct = res.headers && typeof res.headers.get === "function" ? res.headers.get("content-type") : null;
        return interpretResponse(res.status, ct, text, productType, productSn);
      });
    }).then(null, function () {
      return { state: "network", status: null };
    });
    return Promise.race([work, timeout]).then(function (result) {
      env.clearTimeout(timer);
      return result;
    });
  }

  /* Only the latest request may update the page (an older, slower request is ignored). */
  function createRequestGate() {
    var current = 0;
    return {
      next: function () {
        current += 1;
        var id = current;
        return { isCurrent: function () { return id === current; } };
      }
    };
  }

  function classify(value) {
    if (value === null || value === undefined) { return { state: "na", text: "", items: [] }; }
    if (Array.isArray(value)) {
      if (value.length === 0) { return { state: "none", text: "", items: [] }; }
      return { state: "value", text: "", items: value.map(function (v) { return String(v); }) };
    }
    var text = String(value);
    if (text.trim() === "") { return { state: "na", text: "", items: [] }; }
    return { state: "value", text: text, items: [] };
  }

  function withUnit(value, unit) {
    return value === null ? null : value + " " + unit;
  }

  function formatLastUpdated(value) {
    if (value === null) { return null; }
    var m = DATETIME_RE.exec(value);
    return m ? m[1] + " " + m[2] + " (UTC" + m[3] + ":" + m[4] + ")" : null;
  }

  /* The 22 display values of the 8 cards, from the 26 API fields (V2 presentation.label_values). */
  function displayValues(data) {
    return {
      product_type: data.product_type,
      product_sn: data.product_sn,
      model: data.model,
      part_number: data.part_number,
      label_date: data.label_date,
      label_version: data.label_version,
      last_updated: formatLastUpdated(data.last_updated),
      manufacturing_place: data.manufacturing_place,
      manufacturing_date: data.manufacturing_date,
      manufacturer: data.manufacturer,
      voltage: withUnit(data.voltage, data.voltage_unit),
      rated_capacity: withUnit(data.rated_capacity, data.rated_capacity_unit),
      mass: withUnit(data.mass, data.mass_unit),
      chemistry: data.chemistry,
      ul_information: null, // ul_status "not_provided" (the only status in the contract) -> N/A
      other_certifications: data.other_certifications,
      safety_precautions: data.safety_precautions,
      extinguishing_agent: data.extinguishing_agent,
      hazardous_substances: data.hazardous_substances,
      disposal_recycling: data.disposal_recycling,
      collection_symbols: data.collection_symbols,
      documents: data.documents
    };
  }

  /* Everything the success page shows, as plain data (rendered with textContent only). */
  function buildView(data, lang) {
    var t = strings(lang);
    var values = displayValues(data);
    return {
      lang: resolveLang(lang),
      title: data.product_type + " " + data.product_sn + " · " + t.brand,
      demoNotice: t.demo_notice,
      mockNotice: data.is_mock_data === true ? t.mock_notice : null,
      cards: CARD_LAYOUT.map(function (card) {
        return {
          key: card[0],
          title: t["card_" + card[0]],
          fields: card[1].map(function (key) {
            var c = classify(values[key]);
            return {
              key: key, label: t[key], state: c.state, primary: key === PRIMARY_FIELD,
              text: c.state === "na" ? t.na : (c.state === "none" ? t.none : c.text), items: c.items
            };
          })
        };
      })
    };
  }

  function truncate(value) {
    return Array.from(String(value)).slice(0, MAX_ECHO).join("");
  }

  /* Error / timeout / invalid page content: fixed texts only (no response body, no exception text). */
  function buildErrorView(result, lang, request) {
    var t = strings(lang);
    var spec = hasOwn(STATE_TEXT, result.state) ? STATE_TEXT[result.state] : STATE_TEXT.invalid;
    var showStatus = spec[2] && typeof result.status === "number";
    return {
      lang: resolveLang(lang),
      state: hasOwn(STATE_TEXT, result.state) ? result.state : "invalid",
      title: t[spec[0] + "_title"] + " · " + t.brand,
      heading: showStatus ? t.error_code + " " + result.status : t.error_code,
      errorTitle: t[spec[0] + "_title"],
      errorBody: t[spec[0] + "_body"],
      retry: spec[1] ? t.retry : null,
      // Like V2: the 404 page shows what was asked for (as text, at most 64 characters each).
      query: result.state === "not_found" && request ?
        [{ label: t.product_type, text: truncate(request.productType) }, { label: t.product_sn, text: truncate(request.productSn) }] : [],
      demoNotice: t.demo_notice
    };
  }

  root.FIA01V3 = {
    I18N: I18N, CARD_LAYOUT: CARD_LAYOUT, PUBLIC_FIELDS: PUBLIC_FIELDS, SUPPORTED_LANGS: SUPPORTED_LANGS,
    LANG_NAMES: LANG_NAMES, PRIMARY_FIELD: PRIMARY_FIELD, TIMEOUT_MS: TIMEOUT_MS,
    resolveLang: resolveLang, strings: strings, parseProductPath: parseProductPath, apiUrl: apiUrl,
    validateData: validateData, interpretResponse: interpretResponse, fetchLabel: fetchLabel,
    createRequestGate: createRequestGate, classify: classify, withUnit: withUnit, formatLastUpdated: formatLastUpdated,
    displayValues: displayValues, buildView: buildView, buildErrorView: buildErrorView
  };
}(typeof globalThis !== "undefined" ? globalThis : this));
