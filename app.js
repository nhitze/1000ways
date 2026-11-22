/* ==========================================================================
   F* hat jemand einen Flaschenöffner?
   Vanilla client-side behaviour: search, filters, lazy index, surprise,
   favorites and recently viewed (localStorage). No backend, no tracking.
   ========================================================================== */
(function () {
  "use strict";

  var root = (document.documentElement.getAttribute("data-root") || "/").replace(/\/?$/, "/");
  var page = document.body.getAttribute("data-page") || "home";
  var currentId = parseInt(document.body.getAttribute("data-id") || "0", 10);

  var FAV_KEY = "fo_favorites_v1";
  var RECENT_KEY = "fo_recent_v1";
  var LANG_KEY = "fo_lang_v1"; // "de" | "en" | "both"
  var BATCH_FIRST = 50;
  var BATCH_SIZE = 100;

  var RISK = {
    low: { de: "Machbar", en: "Doable" },
    caution: { de: "Fummelig", en: "Fiddly" },
    danger: { de: "Nur fürs Archiv", en: "Archive-only" }
  };
  var DIFF = {
    easy: { de: "Leicht", en: "Easy" },
    medium: { de: "Mittel", en: "Medium" },
    expert: { de: "Experte", en: "Expert" }
  };
  var SETTING = {
    home: { de: "Zuhause", en: "Home" },
    workshop: { de: "Werkstatt", en: "Workshop" },
    outdoors: { de: "Draußen", en: "Outdoors" },
    bar: { de: "Bar", en: "Bar" }
  };

  var METHODS = [];
  var BY_ID = {};

  /* --------------------------------------------------------------- helpers */
  function fold(s) {
    return String(s || "")
      .toLowerCase()
      .replace(/ä/g, "a").replace(/ö/g, "o").replace(/ü/g, "u").replace(/ß/g, "ss")
      .normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function bi(de, en, deCls, enCls) {
    var left = '<span class="lang-de' + (deCls ? " " + deCls : "") + '">' + esc(de) + "</span>";
    var right = '<span class="lang-en' + (enCls ? " " + enCls : "") + '">' + esc(en) + "</span>";
    if (deCls || enCls) return left + right;
    return left + '<span class="lang-sep"> / </span>' + right;
  }

  function tipFor(de, en) {
    var lang = document.documentElement.getAttribute("data-lang");
    return lang === "de" ? de : lang === "en" ? en : de + " / " + en;
  }

  /* ---------------------------------------------------------------- language */
  function readLang() {
    try {
      var v = localStorage.getItem(LANG_KEY);
      return v === "de" || v === "en" ? v : "both";
    } catch (e) { return "both"; }
  }

  function applyLang(lang) {
    document.documentElement.setAttribute("data-lang", lang);
    document.documentElement.lang = lang === "en" ? "en" : "de";
    Array.prototype.forEach.call(document.querySelectorAll("[data-lang-btn]"), function (b) {
      var on = b.getAttribute("data-lang-btn") === lang;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      if (b.classList) b.classList.toggle("is-active", on);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-tip-de]"), function (b) {
      b.setAttribute("data-tip", tipFor(b.getAttribute("data-tip-de"), b.getAttribute("data-tip-en")));
    });
    var input = document.getElementById("searchInput");
    if (input) {
      var key = lang === "en" ? "data-placeholder-en" : "data-placeholder-de";
      if (input.getAttribute(key)) input.placeholder = input.getAttribute(key);
    }
  }

  function setLang(lang) {
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) {}
    applyLang(lang);
  }

  function bindLang() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-lang-btn]"), function (b) {
      b.addEventListener("click", function () {
        var picked = b.getAttribute("data-lang-btn");
        setLang(readLang() === picked ? "both" : picked);
      });
    });
  }

  function methodPath(m) {
    return root + "methode/" + m.number + "-" + m.slug + "/";
  }

  function formatDe(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function formatEn(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }

  function badgeHtml(m, single) {
    var r = RISK[m.risk] || RISK.caution;
    var cls = "badge badge--" + m.risk + (single ? " badge--single" : "");
    var why = "";
    if (m.riskReasonDe) {
      why = '<button type="button" class="badge__why" aria-label="Warum? / Why?" ' +
        'data-tip-de="' + esc(m.riskReasonDe) + '" data-tip-en="' + esc(m.riskReasonEn) + '" ' +
        'data-tip="' + esc(tipFor(m.riskReasonDe, m.riskReasonEn)) + '">?</button>';
    }
    var labels = single ? bi(r.de, r.en) : bi(r.de, r.en, "badge__de", "badge__en");
    return '<span class="' + cls + '">' + labels + why + "</span>";
  }

  function settingLine(m) {
    var de = m.setting.map(function (s) { return (SETTING[s] || {}).de; }).filter(Boolean).join(" · ");
    var en = m.setting.map(function (s) { return (SETTING[s] || {}).en; }).filter(Boolean).join(" · ");
    return bi(de, en);
  }

  function difficultyLine(m) {
    var d = DIFF[m.difficulty] || DIFF.medium;
    return bi(d.de, d.en);
  }

  /* ------------------------------------------------------------ localStore */
  function readIds(key) {
    try {
      var v = JSON.parse(localStorage.getItem(key) || "[]");
      return Array.isArray(v) ? v.filter(function (x) { return typeof x === "number"; }) : [];
    } catch (e) { return []; }
  }
  function writeIds(key, ids) {
    try { localStorage.setItem(key, JSON.stringify(ids.slice(0, 40))); } catch (e) {}
  }
  function isFav(id) { return readIds(FAV_KEY).indexOf(id) !== -1; }
  function toggleFav(id) {
    var ids = readIds(FAV_KEY);
    var i = ids.indexOf(id);
    if (i === -1) ids.unshift(id); else ids.splice(i, 1);
    writeIds(FAV_KEY, ids);
    return i === -1;
  }
  function pushRecent(id) {
    var ids = readIds(RECENT_KEY).filter(function (x) { return x !== id; });
    ids.unshift(id);
    writeIds(RECENT_KEY, ids);
  }

  /* ------------------------------------------------------------- url state */
  function readParams() {
    return new URLSearchParams(window.location.search);
  }
  function writeParams(p) {
    var qs = p.toString();
    var url = window.location.pathname + (qs ? "?" + qs : "");
    window.history.replaceState(null, "", url);
  }

  /* ------------------------------------------------------------- fetch data */
  function loadData() {
    return fetch(root + "data/methods.json", { cache: "force-cache" })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (d) {
        METHODS = d.methods || [];
        METHODS.forEach(function (m) { BY_ID[m.id] = m; });
        return METHODS;
      });
  }

  /* ==================================================================== HOME */
  function Home() {
    var state = {
      q: "",
      settings: [],
      difficulties: [],
      safeOnly: false,
      shown: BATCH_FIRST,
      view: "index",
      surpriseId: 0
    };

    var els = {
      search: document.getElementById("searchInput"),
      pills: document.getElementById("pills"),
      indexList: document.getElementById("indexList"),
      loadMore: document.getElementById("loadMore"),
      countLine: document.getElementById("countLine"),
      homeView: document.getElementById("homeView"),
      surpriseView: document.getElementById("surpriseView"),
      favoritesView: document.getElementById("favoritesView"),
      sidebar: document.getElementById("sidebar"),
      heroCount: document.getElementById("heroCount")
    };

    function filtered() {
      var terms = fold(state.q).split(/\s+/).filter(Boolean);
      return METHODS.filter(function (m) {
        if (state.safeOnly && m.risk === "danger") return false;
        if (state.settings.length && !m.setting.some(function (s) { return state.settings.indexOf(s) !== -1; })) return false;
        if (state.difficulties.length && state.difficulties.indexOf(m.difficulty) === -1) return false;
        if (terms.length) {
          var hay = fold([m.titleDe, m.titleEn, (m.aliases || []).join(" "), m.summaryDe, m.summaryEn].join(" "));
          for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) === -1) return false;
        }
        return true;
      });
    }

    function rowHtml(m) {
      return '<li><a class="row" href="' + esc(methodPath(m)) + '">' +
        '<span class="row__num">' + esc(m.number) + "</span>" +
        '<span class="row__titles">' + bi(m.titleDe, m.titleEn, "row__de", "row__en") + "</span>" +
        '<span class="row__meta">' + settingLine(m) + "<br>" + difficultyLine(m) + "</span>" +
        badgeHtml(m, false) +
        '<span class="row__arrow" aria-hidden="true">→</span>' +
        "</a></li>";
    }

    function renderIndex() {
      var list = filtered();
      var slice = list.slice(0, state.shown);
      if (!slice.length) {
        els.indexList.innerHTML = '<li class="index-empty">' +
          bi("Keine Methode gefunden.", "No method found.") + "</li>";
      } else {
        els.indexList.innerHTML = slice.map(rowHtml).join("");
      }
      if (els.loadMore) {
        var more = list.length > state.shown;
        els.loadMore.hidden = !more;
        els.loadMore.innerHTML = bi("Mehr laden", "Load more");
      }
      if (els.countLine) {
        els.countLine.innerHTML =
          '<span class="lang-de">' + formatDe(list.length) + " Methoden geladen · </span>" +
          '<span class="lang-en">' + formatEn(list.length) + " methods loaded</span>";
      }
      if (els.heroCount) {
        els.heroCount.innerHTML =
          '<span class="lang-de">' + formatDe(METHODS.length) + " Methoden · </span>" +
          '<span class="lang-en">' + formatEn(METHODS.length) + " methods</span>";
      }
    }

    function syncPills() {
      if (!els.pills) return;
      Array.prototype.forEach.call(els.pills.querySelectorAll("[data-filter]"), function (b) {
        var kind = b.getAttribute("data-filter");
        var val = b.getAttribute("data-value");
        var on = false;
        if (kind === "all") on = !state.settings.length && !state.difficulties.length && !state.safeOnly;
        else if (kind === "setting") on = state.settings.indexOf(val) !== -1;
        else if (kind === "difficulty") on = state.difficulties.indexOf(val) !== -1;
        else if (kind === "safe") on = state.safeOnly;
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    function syncSidebar() {
      if (!els.sidebar) return;
      Array.prototype.forEach.call(els.sidebar.querySelectorAll("input[data-kind]"), function (inp) {
        var kind = inp.getAttribute("data-kind");
        var val = inp.getAttribute("data-value");
        if (kind === "setting") inp.checked = state.settings.indexOf(val) !== -1;
        else if (kind === "difficulty") inp.checked = state.difficulties.indexOf(val) !== -1;
        else if (kind === "safe") inp.checked = state.safeOnly;
        else if (kind === "all") inp.checked = !state.settings.length && !state.difficulties.length && !state.safeOnly;
      });
    }

    function syncUrl() {
      var p = new URLSearchParams();
      if (state.q) p.set("q", state.q);
      if (state.settings.length) p.set("setting", state.settings.join(","));
      if (state.difficulties.length) p.set("difficulty", state.difficulties.join(","));
      if (state.safeOnly) p.set("safe", "1");
      if (state.view === "surprise" && state.surpriseId) {
        p.set("view", "surprise");
        p.set("id", String(state.surpriseId));
      } else if (state.view === "favorites") {
        p.set("view", "favorites");
      }
      writeParams(p);
    }

    function refresh() {
      syncPills();
      syncSidebar();
      renderIndex();
      syncUrl();
    }

    function toggleIn(arr, val) {
      var i = arr.indexOf(val);
      if (i === -1) arr.push(val); else arr.splice(i, 1);
    }

    function showView(name) {
      state.view = name;
      if (els.homeView) els.homeView.hidden = name !== "index";
      if (els.surpriseView) els.surpriseView.hidden = name !== "surprise";
      if (els.favoritesView) els.favoritesView.hidden = name !== "favorites";
      if (name !== "index") window.scrollTo(0, 0);
    }

    /* ---- surprise ---- */
    function pickSurprise() {
      var pool = filtered();
      if (!pool.length) pool = METHODS;
      var m = pool[Math.floor(Math.random() * pool.length)];
      state.surpriseId = m.id;
      renderSurprise(m);
      showView("surprise");
      syncUrl();
    }

    function renderSurprise(m) {
      var el = els.surpriseView;
      if (!el) return;
      el.innerHTML =
        '<a class="backlink" href="' + root + '">' + bi("← Alle Methoden", "← All methods") + "</a>" +
        '<div class="surprise">' +
        '<div class="surprise__cap">' + capSvg("cap cap--lg") + "</div>" +
        '<h1 class="lang-de">Dein Werkzeug: ' + esc(m.titleDe) + "</h1>" +
        '<p class="surprise__en lang-en">Your tool: ' + esc(m.titleEn) + "</p>" +
        '<div class="result-card">' +
        '<p class="kicker result-card__kicker">' + bi("Methode " + m.number, "Method " + m.number) + "</p>" +
        '<h2 class="result-card__title lang-de">' + esc(m.titleDe) + "</h2>" +
        '<p class="result-card__en lang-en">' + esc(m.titleEn) + "</p>" +
        '<p class="kicker result-card__kicker result-card__note">' + bi("Unsere Kurzfassung", "Our summary") +
          ' · <a href="' + esc(m.sourceUrl) + '" target="_blank" rel="noopener nofollow">Original ↗</a></p>' +
        '<p class="result-card__de lang-de">' + esc(m.summaryDe) + "</p>" +
        '<p class="result-card__ensum lang-en">' + esc(m.summaryEn) + "</p>" +
        "<hr>" +
        '<div class="result-meta">' + badgeHtml(m, true) +
        "<span>" + bi("Schwierigkeit", "Difficulty") + ": " + difficultyLine(m) + "</span></div>" +
        "</div>" +
        '<div class="btn-row">' +
        '<button type="button" class="btn btn--primary" id="rollAgain">' +
        capSvg("cap cap--sm cap--cream") + bi("Nochmal würfeln", "Roll again") + "</button>" +
        "</div>" +
        '<div class="btn-row btn-row--two" style="margin-top:10px">' +
        '<a class="btn btn--secondary" href="' + esc(methodPath(m)) + '">Details</a>' +
        '<a class="btn btn--secondary" href="' + esc(m.sourceUrl) + '" target="_blank" rel="noopener nofollow">Original ↗</a>' +
        "</div>" +
        sourceLine() +
        safetyNotice() +
        "</div>";
      var roll = el.querySelector("#rollAgain");
      if (roll) roll.addEventListener("click", pickSurprise);
    }

    /* ---- favorites ---- */
    function renderFavorites() {
      var el = els.favoritesView;
      if (!el) return;
      var ids = readIds(FAV_KEY);
      var items = ids.map(function (id) { return BY_ID[id]; }).filter(Boolean);
      var body = items.length
        ? '<ul class="rows">' + items.map(rowHtml).join("") + "</ul>"
        : '<p class="index-empty">' + bi("Noch keine Favoriten.", "No favorites yet.") + "</p>";
      el.innerHTML =
        '<a class="backlink" href="' + root + '">' + bi("← Alle Methoden", "← All methods") + "</a>" +
        '<div class="index-head"><h2>' + bi("Favoriten", "Favorites") + "</h2></div><hr class=\"rule\">" +
        body + safetyNotice();
    }

    /* ---- wire up ---- */
    function bind() {
      if (els.search) {
        els.search.addEventListener("input", function () {
          state.q = els.search.value.trim();
          state.shown = BATCH_FIRST;
          showView("index");
          refresh();
        });
      }
      if (els.pills) {
        els.pills.addEventListener("click", function (ev) {
          var b = ev.target.closest("[data-filter]");
          if (!b) return;
          var kind = b.getAttribute("data-filter");
          var val = b.getAttribute("data-value");
          if (kind === "all") { state.settings = []; state.difficulties = []; state.safeOnly = false; }
          else if (kind === "setting") toggleIn(state.settings, val);
          else if (kind === "difficulty") toggleIn(state.difficulties, val);
          else if (kind === "safe") state.safeOnly = !state.safeOnly;
          state.shown = BATCH_FIRST;
          showView("index");
          refresh();
        });
      }
      if (els.sidebar) {
        els.sidebar.addEventListener("change", function (ev) {
          var inp = ev.target;
          if (!inp || !inp.getAttribute) return;
          var kind = inp.getAttribute("data-kind");
          if (!kind) return;
          var val = inp.getAttribute("data-value");
          if (kind === "setting") toggleIn(state.settings, val);
          else if (kind === "difficulty") toggleIn(state.difficulties, val);
          else if (kind === "safe") state.safeOnly = inp.checked;
          else if (kind === "all") { state.settings = []; state.difficulties = []; state.safeOnly = false; }
          state.shown = BATCH_FIRST;
          showView("index");
          refresh();
        });
      }
      Array.prototype.forEach.call(document.querySelectorAll(".js-surprise"), function (b) {
        b.addEventListener("click", pickSurprise);
      });
      if (els.loadMore) {
        els.loadMore.addEventListener("click", function () {
          state.shown += BATCH_SIZE;
          renderIndex();
        });
      }
      var favLink = document.getElementById("favLink");
      if (favLink) {
        favLink.addEventListener("click", function (ev) {
          ev.preventDefault();
          renderFavorites();
          showView("favorites");
          syncUrl();
        });
      }
    }

    function initFromUrl() {
      var p = readParams();
      state.q = p.get("q") || "";
      if (els.search) els.search.value = state.q;
      var s = (p.get("setting") || "").split(",").filter(Boolean);
      state.settings = s.filter(function (k) { return SETTING[k]; });
      var d = (p.get("difficulty") || "").split(",").filter(Boolean);
      state.difficulties = d.filter(function (k) { return DIFF[k]; });
      state.safeOnly = p.get("safe") === "1";
      var view = p.get("view");
      if (view === "surprise") {
        var id = parseInt(p.get("id") || "0", 10);
        var m = BY_ID[id] || METHODS[Math.floor(Math.random() * METHODS.length)];
        state.surpriseId = m.id;
        renderSurprise(m);
        showView("surprise");
      } else if (view === "favorites") {
        renderFavorites();
        showView("favorites");
      } else {
        showView("index");
      }
    }

    bind();
    refresh();
    initFromUrl();
  }

  /* ============================================================ METHOD PAGE */
  function MethodPage() {
    var m = BY_ID[currentId];
    if (!m) return;

    pushRecent(m.id);

    var favBtn = document.getElementById("favBtn");
    function paintFav() {
      if (!favBtn) return;
      var on = isFav(m.id);
      favBtn.setAttribute("aria-pressed", on ? "true" : "false");
      favBtn.innerHTML = (on ? "★" : "☆") + " " + bi("Merken", "Favorite");
    }
    if (favBtn) {
      paintFav();
      favBtn.addEventListener("click", function () { toggleFav(m.id); paintFav(); });
    }

    var roll = document.getElementById("rollAgain");
    if (roll) {
      roll.addEventListener("click", function () {
        var others = METHODS.filter(function (x) { return x.id !== m.id; });
        var pick = others[Math.floor(Math.random() * others.length)];
        window.location.href = methodPath(pick);
      });
    }

    var recentEl = document.getElementById("recentList");
    if (recentEl) {
      var ids = readIds(RECENT_KEY).filter(function (id) { return id !== m.id; }).slice(0, 6);
      var items = ids.map(function (id) { return BY_ID[id]; }).filter(Boolean);
      if (items.length) {
        recentEl.innerHTML = items.map(function (x) {
          return '<li><a href="' + esc(methodPath(x)) + '"><span class="num">' + esc(x.number) +
            '</span><span><span class="lang-de">' + esc(x.titleDe) + '</span><br><span class="lang-en">' +
            esc(x.titleEn) + "</span></span></a></li>";
        }).join("");
      } else {
        var section = document.getElementById("recentSection");
        if (section) section.hidden = true;
      }
    }
  }

  /* ------------------------------------------------------------- shared bits */
  function capSvg(cls) {
    return '<svg class="' + cls + '" viewBox="0 0 28 28" aria-hidden="true" focusable="false">' +
      '<circle class="cap-disc" cx="14" cy="14" r="13" fill="#c8891c"/>' +
      '<circle class="cap-ring" cx="14" cy="14" r="11.4" fill="none" stroke="#191510" stroke-opacity="0.35" stroke-width="1.6" stroke-dasharray="2.3 1.7"/>' +
      '<circle class="cap-ring" cx="14" cy="14" r="7.6" fill="none" stroke="#191510" stroke-opacity="0.35" stroke-width="0.9"/>' +
      "</svg>";
  }
  function sourceLine() {
    return '<p class="source-line">' + bi("Quelle", "Source") +
      ': 1000 Arten ein Bier zu öffnen</p>';
  }
  function safetyNotice() {
    return '<div class="safety safety--inline">' +
      bi("Kuriosität, kein Ratgeber.", "Curiosity, not a manual.") + "</div>";
  }

  /* ------------------------------------------------------------------- boot */
  var booted = false;
  function boot() {
    if (booted) return;
    booted = true;
    bindLang();
    applyLang(readLang());
    loadData().then(function () {
      if (page === "method") MethodPage();
      else Home();
    }).catch(function () {
      /* Static HTML already works without JS; nothing to do on failure. */
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
