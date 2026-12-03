/* FIA01 V3 CSR Frontend - page script (V3-P4).
   Reads /v3/{ProductType}/{ProductSN} and ?lang=, fetches the label from the same-origin API (relative path, see
   FIA01V3.apiUrl), and renders the V2 card layout. All product data and messages are written with textContent /
   createElement only. One request at a time; retry only when the user presses the button; no polling. */
(function () {
  "use strict";
  var core = window.FIA01V3;
  if (!core) { return; }

  var lang = core.resolveLang(new URLSearchParams(window.location.search).get("lang"));
  var t = core.strings(lang);
  var request = core.parseProductPath(window.location.pathname);
  var gate = core.createRequestGate();
  var main = document.getElementById("content");

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined && text !== null) { node.textContent = text; }
    return node;
  }

  function clear(node) {
    while (node.firstChild) { node.removeChild(node.firstChild); }
  }

  function setText(id, text) {
    var node = document.getElementById(id);
    if (node) { node.textContent = text; }
  }

  function setDemoNotice(mockNotice) {
    var p = document.getElementById("demo-notice");
    if (!p) { return; }
    p.textContent = t.demo_notice; // always shown, whatever is_mock_data is
    if (mockNotice) {
      var span = el("span", "mock-notice", mockNotice);
      span.setAttribute("data-mock", "true");
      p.appendChild(span);
    }
  }

  function setChrome() {
    document.documentElement.setAttribute("lang", lang);
    document.title = t.subtitle + " · " + t.brand;
    setText("subtitle", t.subtitle);
    setText("footer-text", t.footer);
    setText("lang-current", core.LANG_NAMES[lang]);
    var summary = document.getElementById("lang-summary");
    if (summary) { summary.setAttribute("aria-label", t.lang_switch); }
    var links = document.querySelectorAll(".lang-list a[data-lang]");
    for (var i = 0; i < links.length; i++) {
      if (links[i].getAttribute("data-lang") === lang) {
        links[i].setAttribute("aria-current", "true");
      } else {
        links[i].removeAttribute("aria-current");
      }
    }
    setDemoNotice(null);
  }

  function setView(name, busy) {
    main.setAttribute("data-view", name);
    main.setAttribute("aria-busy", busy ? "true" : "false");
  }

  function renderLoading() {
    clear(main);
    setView("loading", true);
    main.appendChild(el("p", "state-message", t.loading));
  }

  function renderSuccess(data) {
    var view = core.buildView(data, lang);
    clear(main);
    setView("success", false);
    document.title = view.title;
    setDemoNotice(view.mockNotice);
    var cards = el("div", "cards");
    view.cards.forEach(function (card) {
      var section = el("section", "info-card");
      section.setAttribute("data-card", card.key);
      section.setAttribute("aria-labelledby", "card-" + card.key);
      var h2 = el("h2", "info-card-title", card.title);
      h2.id = "card-" + card.key;
      section.appendChild(h2);
      var dl = el("dl", "fields");
      card.fields.forEach(function (f) {
        var row = el("div", f.primary ? "field field-primary" : "field");
        row.appendChild(el("dt", null, f.label));
        var dd = el("dd", f.state === "value" ? "value" : "value value-empty");
        dd.setAttribute("data-state", f.state);
        dd.setAttribute("data-field", f.key);
        if (f.state === "value" && f.items.length) {
          var ul = el("ul", "value-list");
          f.items.forEach(function (item) { ul.appendChild(el("li", null, item)); });
          dd.appendChild(ul);
        } else {
          dd.textContent = f.text;
        }
        row.appendChild(dd);
        dl.appendChild(row);
      });
      section.appendChild(dl);
      cards.appendChild(section);
    });
    main.appendChild(cards);
  }

  function renderError(result) {
    var view = core.buildErrorView(result, lang, request);
    clear(main);
    setView(view.state, false);
    document.title = view.title;
    setDemoNotice(null);
    var section = el("section", "info-card error-card");
    section.setAttribute("data-status", typeof result.status === "number" ? String(result.status) : view.state);
    section.appendChild(el("h2", "info-card-title", view.heading));
    section.appendChild(el("p", "error-title", view.errorTitle));
    section.appendChild(el("p", "error-body", view.errorBody));
    if (view.query.length) {
      var dl = el("dl", "fields");
      view.query.forEach(function (q) {
        var row = el("div", "field");
        row.appendChild(el("dt", null, q.label));
        row.appendChild(el("dd", "value", q.text));
        dl.appendChild(row);
      });
      section.appendChild(dl);
    }
    if (view.retry) {
      var button = el("button", "retry-button", view.retry);
      button.type = "button";
      button.addEventListener("click", function () {
        button.disabled = true;
        load();
      });
      section.appendChild(button);
    }
    main.appendChild(section);
  }

  function load() {
    var ticket = gate.next();
    renderLoading();
    if (!request) {
      renderError({ state: "invalid", status: null });
      return;
    }
    core.fetchLabel({
      fetch: window.fetch.bind(window), setTimeout: window.setTimeout.bind(window),
      clearTimeout: window.clearTimeout.bind(window), AbortController: window.AbortController
    }, request.productType, request.productSn).then(function (result) {
      if (!ticket.isCurrent()) { return; } // a newer request owns the page
      if (result.state === "success") {
        renderSuccess(result.data);
      } else {
        renderError(result);
      }
    });
  }

  setChrome();
  load();
}());
