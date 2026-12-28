/* house.js: what moves on the signed-in pages. app.js draws every page and owns every number, button and form; this file dresses what
   is already there and hands presses on to the page's own controls, so each page works the same without it. All it adds is hidden
   from screen readers. People who ask for less motion get the pages still. Nothing here runs on the landing page. Style: house.css.
   Order: 1 one clock, 2 the bar (drawers, today's hem, night and day, you), 3 changing page, 4 titles and figures, 5 one of several,
   6 what each page has to play with, 7 the hand, 8 the foot, 9 looking again after every redraw. */
(function () {
  "use strict";
  var F = window.rxtFeel, K = window.RXTKit, T = window.RXTThreads, doc = document, root = doc.documentElement, body = doc.body, page = doc.getElementById("page"); if (!F || !K || !T || !page) return;
  var $ = F.$, $$ = F.$$, still = F.still, fine = F.fine, clamp = F.clamp, lerp = F.lerp, ease = F.ease, drag = F.drag, tick = F.tick, pluck = F.pluck, buzz = F.buzz, lite = root.classList.contains("lite");
  var header = $(".header"), rail = $("#rail"), W = window.innerWidth, H = window.innerHeight, route = "overview", hasIO = "IntersectionObserver" in window;
  var PAGES = $$("a[data-page]", rail).map(function (a) { return a.dataset.page; });
  var inApp = function () { return body.classList.contains("app"); }, light = function () { return root.getAttribute("data-desk") === "light"; }, fresh = function () { return page.classList.contains("enter"); };
  function make(tag, cls, html) { var e = doc.createElement(tag); e.className = cls; e.setAttribute("aria-hidden", "true"); if (html) e.innerHTML = html; return e; }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function own(a) { var t = ""; for (var c = a.firstChild; c; c = c.nextSibling) if (c.nodeType === 3) t += c.textContent; return clean(t); }
  function safe(f) { try { return f(); } catch (e) { if (window.console) console.warn("house:", e); } }
  function once(el, f, at) { if (!hasIO) { f(); return; } new IntersectionObserver(function (es, o) { if (es[0].isIntersecting) { o.disconnect(); f(); } }, { threshold: at || .35 }).observe(el); }
  var styleOf = Object.getOwnPropertyDescriptor(HTMLElement.prototype, "style").get, css = function (e) { return styleOf.call(e); };   /* a form with a field called "style" answers with the field */
  function keep(k, v) { try { if (v === undefined) return JSON.parse(sessionStorage.getItem(k) || "null"); sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {} return null; }

  /* ================================================================ 1. one clock; it sleeps when nothing moves */
  var jobs = [], on = false, before = 0, until = 0;
  function wake(ms) { until = Math.max(until, performance.now() + (ms || 900)); if (!on) { on = true; before = performance.now(); requestAnimationFrame(frame); } }
  function frame() {
    var t = performance.now(), dt = clamp((t - before) / 1000, .001, .05), busy = false; before = t;
    if (inApp() && !doc.hidden) jobs = jobs.filter(function (j) { if (j.el && !j.el.isConnected) return false; try { busy = j(t, dt) || busy; } catch (e) { if (window.console) console.warn("house:", e); return false; } return true; });
    if (busy || t < until) requestAnimationFrame(frame); else on = false;
  }
  function job(f, el) { f.el = el; jobs.push(f); wake(); }

  /* ================================================================ 2. the bar */
  function named(hash) { var n = hash.replace(/^#\/?/, "").split(/[/?]/)[0] || "overview"; return PAGES.indexOf(n) >= 0 ? n : "overview"; }
  /* the drawer you are in stands open, with a swatch of silk under your page; on a phone its pages are tabs under the bar */
  var ink = make("i", "dep-ink"), sibs = doc.createElement("nav"); sibs.className = "sibs app-only"; sibs.setAttribute("aria-label", "Pages in this group"); sibs.hidden = true;
  function swatch(fast) { var a = $(".dep.is-in > .dep-p a.active", rail); if (!a || !a.offsetWidth) { ink.remove(); return; } var p = a.parentNode; if (ink.parentNode !== p) { p.insertBefore(ink, p.firstChild); fast = true; } if (fast || still()) ink.style.transition = "none"; ink.style.width = a.offsetWidth + "px"; ink.style.transform = "translateX(" + a.offsetLeft + "px)"; if (fast || still()) { void ink.offsetWidth; ink.style.transition = ""; } }
  function drawer() {
    var a = $('a[data-page="' + route + '"]', rail), d = a && a.closest(".dep"); if (!d) return; $$(".dep", rail).forEach(function (x) { x.classList.toggle("is-in", x === d); }); rail.classList.add("is-shut"); clearTimeout(rail._t); rail._t = setTimeout(function () { rail.classList.remove("is-shut"); }, 420);
    var l = $$(".dep-p a", d), key = l.map(function (x) { return x.dataset.page; }).join(); sibs.hidden = l.length < 2; if (sibs.dataset.k !== key) { sibs.dataset.k = key; sibs.innerHTML = ""; l.forEach(function (x) { var c = doc.createElement("a"); c.href = x.getAttribute("href"); c.dataset.page = x.dataset.page; c.textContent = own(x); sibs.appendChild(c); }); }
    $$("a", sibs).forEach(function (x) { var is = x.dataset.page === route; x.classList.toggle("active", is); if (is) { x.setAttribute("aria-current", "page"); sibs.scrollTo({ left: x.offsetLeft - (sibs.clientWidth - x.offsetWidth) / 2, behavior: "instant" }); } else x.removeAttribute("aria-current"); });
  }
  if (rail) { new MutationObserver(function () { swatch(); }).observe(rail, { subtree: true, attributes: true, attributeFilter: ["class"] }); window.addEventListener("resize", function () { swatch(true); }); K.ready.then(function () { swatch(true); }); }
  /* letters roll over to the right ones when you point at a drawer */
  var GLYPHS = "RXTSILKGOLDPAY%&=+01";
  function roll(a, when, hold) {
    a.addEventListener("mouseenter", function () {
      if (a._r || still() || !when(a)) return; var n = a.firstChild; while (n && !(n.nodeType === 3 && n.textContent.trim())) n = n.nextSibling; if (!n) return; var s = n.textContent, i = 0; a._r = true; if (hold) a.style.width = a.offsetWidth + "px";
      (function step() { n.textContent = s.split("").map(function (c, k) { return c === " " || k < i / 12 * s.length ? c : GLYPHS[Math.random() * GLYPHS.length | 0]; }).join(""); if (++i <= 12) requestAnimationFrame(step); else { n.textContent = s; if (hold) a.style.width = ""; a._r = false; } })();
    });
  }
  $$(".dep-n", rail).forEach(function (a) { roll(a, function () { return !a.parentNode.classList.contains("is-in"); }, true); });
  $$("#site-nav a").forEach(function (a) { roll(a, function () { return W >= 901 && !a.classList.contains("active"); }); });   /* the landing page's own four links, as approved */
  var tabs = $(".tabbar"), tabInk = make("span", "tab-ink"), tabFirst = true; if (tabs) { tabs.insertBefore(tabInk, tabs.firstChild); new MutationObserver(tabMove).observe(tabs, { attributes: true, subtree: true, attributeFilter: ["class"] }); window.addEventListener("resize", function () { tabFirst = true; tabMove(); }); tabs.addEventListener("click", function () { buzz(6); }); }
  function tabMove() { var a = $("a.active:not(.tab-new), button.active", tabs); if (!a || !a.offsetWidth) { tabInk.style.opacity = "0"; return; } if (tabFirst || still()) tabInk.style.transition = "none"; tabInk.style.width = a.offsetWidth - 6 + "px"; tabInk.style.transform = "translateX(" + (a.offsetLeft + 3) + "px)"; tabInk.style.opacity = "1"; if (tabFirst) { void tabInk.offsetWidth; tabInk.style.transition = ""; } tabFirst = false; }

  /* the time in India, where the desk posts from */
  var clock = make("div", "clock app-only", "<b></b><small></small>"), fmt = null, IST = { m: 0, key: "" }; $(".header-end", header).insertBefore(clock, $(".header-end", header).firstChild);
  try { fmt = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", weekday: "short", day: "numeric", month: "short", hour12: false }); } catch (e) {}
  function time() {
    var p = {}; if (fmt) fmt.formatToParts(new Date()).forEach(function (q) { p[q.type] = q.value; }); else { var d = new Date(); p = { hour: ("0" + d.getHours()).slice(-2), minute: ("0" + d.getMinutes()).slice(-2), weekday: "", day: d.getDate(), month: "" }; }
    IST.m = (+p.hour % 24) * 60 + +p.minute; var k = p.hour + p.minute; if (k === IST.key) return; IST.key = k; clock.firstChild.textContent = p.hour + ":" + p.minute; clock.lastChild.textContent = [p.weekday, p.day, p.month].join(" ").trim(); if (hemCv && hemCv.wake) hemCv.wake();
  }
  /* today, along the bottom of the bar on every page: the hours gone are silk, the hours to come thread, gold where a slot opens */
  var A0 = 360, B0 = 1440, hem = make("div", "hem app-only", '<canvas></canvas><span class="hem-say"></span>'), hemCv = $("canvas", hem), hemSay = hem.lastChild, hx = null, marks = keep("rxt-hem") || []; header.insertAdjacentElement("afterend", hem); hem.insertAdjacentElement("afterend", sibs);
  hem.addEventListener("pointermove", function (e) { hx = e.clientX; hemCv.wake(); }); hem.addEventListener("pointerleave", function () { hx = null; });
  hem.addEventListener("click", function () { if (route !== "overview") location.hash = "#/"; });
  K.live(hemCv, function (b, t) {
    var g = b.g, w = b.w, h = b.h, C = T.pal(), n = clamp((IST.m - A0) / (B0 - A0), 0, 1);
    function f(u, k) { var d = hx === null ? 0 : Math.exp(-Math.pow((u * w - hx) / 90, 2)); return h * (.16 + .68 * k) + Math.sin(u * 34 + k * 3 + t * .5) * .8 * (u > n ? 1.5 : .5) + d * (k - .5) * h * .3; }
    T.open(g, w, h > 8 ? 7 : 4, f, n, 1, t, { alpha: .8 }); T.cloth(g, w, f, 0, n, t, { folds: 1.2 });
    marks.forEach(function (s) { if (s.off) return; var a = (s.from - A0) / (B0 - A0) * w, z = (s.to - A0) / (B0 - A0) * w; g.fillStyle = C.gold; g.globalAlpha = .95; g.fillRect(a, 0, z - a, 1.6); [a, z].forEach(function (x) { g.fillRect(x - .7, 0, 1.4, h); }); g.globalAlpha = 1; });
    g.fillStyle = C.gold; g.fillRect(clamp(n * w, 1, w - 3) - 1, 0, 3, h);
    if (hx !== null) { var m = clamp(A0 + hx / w * (B0 - A0), A0, B0), s = marks.filter(function (q) { return !q.off && m >= q.from && m <= q.to; })[0], x = T.hm(m) + (s ? ", " + s.name.toLowerCase() + " slot " + T.hm(s.from) + " to " + T.hm(s.to) : m < IST.m ? ", gone" : ", still to come"); if (hemSay.textContent !== x) hemSay.textContent = x; hemSay.style.transform = "translateX(" + clamp(hx - hemSay.offsetWidth / 2, 8, w - hemSay.offsetWidth - 8).toFixed(0) + "px)"; }
  });
  time(); setInterval(time, 1000);

  /* night or daylight; the choice stays in this browser and loader.js applies it before the page paints */
  (function () {
    var b = doc.createElement("button"); b.type = "button"; b.className = "desk-mode app-only"; b.innerHTML = '<i aria-hidden="true"></i><span class="sr-only"></span>'; $(".header-end", header).insertBefore(b, $("#me"));
    function name() { var s = light() ? "Switch to dark mode" : "Switch to light mode"; b.setAttribute("aria-label", s); b.title = s; b.setAttribute("aria-pressed", String(light())); b.lastChild.textContent = s; } name();
    b.addEventListener("click", function () { var to = !light(); if (to) root.setAttribute("data-desk", "light"); else root.removeAttribute("data-desk"); try { localStorage.setItem("rxt-desk-theme", to ? "light" : "dark"); } catch (e) {} name(); pluck(to ? 294 : 196, .6); $$("canvas", doc).forEach(function (c) { if (c.wake) c.wake(); }); });
    window.rxtFlipMode = function () { b.click(); };   // the search box offers it too
  })();
  /* you: your picture in the bar, your name, role and the way out behind it */
  var me = $("#me"); function account() { var w = $(".who", me), n = $(".name", me), r = $(":scope > .badge", me), o = $("#logout", me); if (!w || !n || $(".me-box", me)) return; w.dataset.i = clean(n.textContent).charAt(0).toUpperCase(); w.tabIndex = 0; w.setAttribute("role", "button"); w.setAttribute("aria-label", "Your account"); var x = doc.createElement("div"); x.className = "me-box"; var b = doc.createElement("b"); b.textContent = clean(n.textContent); b.title = n.title; x.append(b); var bn = $("#bar-new"); if (bn) bn.hidden = !!r && /viewer/i.test(r.textContent); if (n.title && n.title !== b.textContent) { var s = doc.createElement("span"); s.className = "small muted"; s.textContent = n.title; x.append(s); } if (r) x.append(r); if (o) x.append(o); me.append(x); }
  if (me) { new MutationObserver(function () { safe(account); }).observe(me, { childList: true }); safe(account); me.addEventListener("click", function (e) { if (e.target.closest(".who")) me.classList.toggle("open"); }); me.addEventListener("keydown", function (e) { if ((e.key === "Enter" || e.key === " ") && e.target.closest(".who")) { e.preventDefault(); me.classList.toggle("open"); } if (e.key === "Escape") { me.classList.remove("open"); doc.activeElement.blur(); } }); doc.addEventListener("pointerdown", function (e) { if (!me.contains(e.target)) me.classList.remove("open"); }); }

  /* ================================================================ 3. changing page */
  var SC = window.RXTScene, neo = function () { return !!(SC && SC.pages[route]); };
  function setRoute(n) { route = n; body.classList.toggle("neo", inApp() && neo()); if (inApp()) body.setAttribute("data-route", n); else body.removeAttribute("data-route"); if (rail) drawer(); }
  window.addEventListener("hashchange", function () { var n = named(location.hash); if (n === route) return; letGo(); setRoute(n); if (inApp()) pluck(110, .4); });

  /* ================================================================ 4. titles that stretch toward you, and figures you can flick */
  function hello() { var h = Math.floor(IST.m / 60), n = $(".me-box b") || $(".me .name"), who = n ? clean(n.textContent).split(/[\s@.]/)[0] : ""; return (h < 5 ? "Burning the midnight oil" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening") + (who ? ", " + who : ""); }
  function title() {
    var h = $(":scope > .page-head", page), a = h && $(":scope > div:first-child", h), t = h && $("h1", h); if (!t) return; if (route === "overview" && a && !$(".ph-hello", a)) { var s = make("span", "ph-hello"); s.textContent = hello(); a.insertBefore(s, a.firstChild); }
    if (t._h) return; t._h = 1; var said = clean(t.textContent); K.ready.then(function () { if (!t.isConnected) return; var r = doc.createRange(), room = t.parentNode.clientWidth, nat; t.style.width = "max-content"; r.selectNodeContents(t); nat = r.getBoundingClientRect().width; t.style.width = "";
      if (nat > room) { var ws = said.split(" "), best = 1, d = 1e9; ws.forEach(function (w, i) { if (!i) return; var x = Math.abs(ws.slice(0, i).join(" ").length - ws.slice(i).join(" ").length); if (x < d) { d = x; best = i; } }); said = ws.slice(0, best).join(" ") + "|" + ws.slice(best).join(" "); nat *= .62; }
      t.dataset.t = said; t.dataset.nat = nat; t.style.width = Math.min(room, nat * 1.04).toFixed(0) + "px"; t.classList.add("fx"); var f = K.fx(t); f.did = !fresh(); K.init(h); });
  }
  /* pull a figure up or down and let go: the digits spin and settle on the real one */
  function figures() {
    $$(".tile .value", page).forEach(function (v) {
      if ($(".fig-x", v)) return; v.classList.remove("has-fig"); var b = $(".badge", v), said = clean(v.textContent); v.dataset.said = said; if (b || !said || /^[\u2014\u2013-]+$/.test(said) || said.indexOf("\u20b9") >= 0) return; var m = /^([+\u2212-]?[\d.,:]+[×%kKmM]?)\s*(.*)$/.exec(said), big = m ? m[1] : said, small = m ? m[2] : "", x = doc.createElement("span");
      x.className = "fig-x"; v.classList.toggle("fig-word", !m || said.length > 11); if (!m) return; x.innerHTML = '<span class="fig-n"></span>' + (small ? "<small></small>" : ""); x.firstChild.textContent = big; if (small) x.lastChild.textContent = small; v.textContent = ""; v.appendChild(x); v.classList.add("has-fig"); var el = x.firstChild;
      function set(c) { el.textContent = big.replace(/\d/g, function (d) { return c === null ? d : c === "?" ? String(Math.random() * 10 | 0) : c; }); }
      function roll(n) { clearTimeout(v._r); v.classList.add("is-held"); var i = 0; (function step() { if (!v.isConnected) return; if (i++ >= n) { set(null); v.classList.remove("is-held"); tick(1.2); buzz(8); return; } set("?"); if (i % 3 === 0) tick(.35); v._r = setTimeout(step, 24 + Math.pow(i / n, 3) * 130); })(); }
      drag(v, { start: function () { v.classList.add("is-held"); }, move: function (s) { if (Math.abs(s.y - s.y0) > 6) set(String(((Math.floor((s.y0 - s.y) / 14) % 10) + 10) % 10)); }, end: function (s) { if (still()) { set(null); v.classList.remove("is-held"); return; } roll(s.far < 7 ? 14 : clamp(Math.abs(s.vy) / 60, 12, 34) | 0); } });
    });
    /* the day's slots as small marks: silk went out, a gold edge is next */
    var t = $(".ov-stats .tile", page), of = t && $("small", t), n = of && /(\d+)/.exec(of.textContent), lit = t ? parseInt($(".value", t).dataset.said, 10) || 0 : 0; if (n && +n[1] < 9 && !$(".pips", t)) { var c = make("span", "pips"); for (var i = 0; i < +n[1]; i++) { var m = doc.createElement("i"); if (i < lit) m.className = "on"; else if (i === lit) m.className = "next"; c.appendChild(m); } t.appendChild(c); }
  }

  /* ================================================================ 5. one of several: a swatch of silk that slides, or can be thrown */
  var beads = {};
  function segs() {
    $$(".seg:not(#xpost)", page).forEach(function (seg) {
      if (seg._p) return; var bs = $$("button", seg), at = function () { return bs.filter(function (b) { return b.classList.contains("on"); })[0]; }; if (!bs.length || !at()) return; seg._p = 1; var id = route + (seg.id || own(bs[0])), bead = make("i", "seg-bead"), x = [0, 0], w = [0, 0], first = true, held = null, want = null, wait = 0, box = false, was = null; seg.insertBefore(bead, seg.firstChild); seg.classList.add("has-bead");
      function choose(b) { if (b.disabled) return; want = b; wait = performance.now() + 7000; box = false; wake(7200); } seg.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b && b !== at()) choose(b); });
      drag(seg, { late: true, start: function (s) { if (bs[0].disabled || seg.scrollWidth > seg.clientWidth + 2) return false; s.off = x[0]; held = s; wake(); }, move: function (s) { if (s.far > 7) { s.go = true; x[0] = clamp(s.off + s.x - s.x0, 4, seg.clientWidth - w[0] - 4); x[1] = 0; } }, end: function (s) { held = null; if (s.go) { var mid = x[0] + w[0] / 2 + clamp(s.vx * .08, -90, 90), b = bs.slice().sort(function (a, c) { return Math.abs(a.offsetLeft + a.offsetWidth / 2 - mid) - Math.abs(c.offsetLeft + c.offsetWidth / 2 - mid); })[0]; tick(1.4); buzz(10); if (b !== at()) { choose(b); setTimeout(function () { b.click(); }, 80); } } wake(1500); } });
      job(function (t, dt) {
        var b = at() || bs[0], m = $("#modal"), up = m && !m.hidden; if (up) box = true; if (want && (want === b || t > wait || box && !up)) want = null; var g = want || b;
        if (first) { first = false; x[0] = beads[id] ? beads[id][0] : g.offsetLeft; w[0] = beads[id] ? beads[id][1] : g.offsetWidth; }
        if (!(held && held.go)) { ease(x, g.offsetLeft, 210, still() ? 1 : dt); ease(w, g.offsetWidth, 210, still() ? 1 : dt); if (was && was !== g) { tick(1.2); buzz(8); } was = g; }
        beads[id] = [x[0], w[0]]; bead.style.transform = "translate3d(" + x[0].toFixed(1) + "px,0,0)"; bead.style.width = w[0].toFixed(1) + "px"; bead.style.setProperty("--by", (g.offsetTop + g.offsetHeight) + "px"); bead.style.setProperty("--bx", (40 - x[0] * .12).toFixed(1) + "%"); return !!held || Math.abs(x[1]) > .5 || Math.abs(x[0] - g.offsetLeft) > .4 || !!want;
      }, seg);
    });
  }

  /* ================================================================ 6. what each page has to play with */
  function pct(s) { return (s.match(/-?[\d.]+(?=%)/g) || []).map(Number); }
  /* 6a. overview and slots: the day on its threads, read from the page's own bar of hours */
  function reader(find, o) {
    var last = 0, S = [], R = { from: 360, to: 1440 }; function read() {
      var tr = find(); if (!tr) return S; var n = $(".track-now", tr), h = $$(".track-hours span", tr), a; if (n) { R.from = +n.dataset.from; R.to = +n.dataset.to; } else if (h.length) { a = h[h.length - 1]; var p = pct(a.style.left)[0] / 100; R.from = Math.round((+a.textContent * 60 - p * 1440) / (1 - p)); R.to = 1440; }
      S = $$(".track-win", tr).map(function (e, i) { var l = pct(e.style.left)[0], w = pct(e.style.width), z = w.length > 1 ? w[0] : l + w[0], s = { name: $("b", e).textContent, from: Math.round(R.from + l / 100 * (R.to - R.from)), to: Math.round(R.from + z / 100 * (R.to - R.from)) }; if (o) o(s, e, i); return s; }); return S;
    } read(); return { range: R, slots: function () { if (performance.now() - last > 700) { last = performance.now(); read(); } return S; } };
  }
  function dayLine() {
    var d = $("#day", page), tr = d && $(".track", d); if (tr && !d._l) {
      d._l = 1; var cards = $$(".slots > .slot", d), names = cards.map(function (c) { return clean($(".slot-name", c).textContent).toLowerCase(); }), q = -1, r = reader(function () { return $(".track", d); }, function (s) { var c = cards[names.indexOf(s.name.toLowerCase())], m = c && c.classList.contains("done") && /(\d+):(\d+)/.exec($(".badge", c).textContent); if (m) s.done = +m[1] * 60 + +m[2]; }), box = make("div", "line-box", '<div class="line-h"><b class="line-t"></b><span class="line-say"></span></div><canvas class="line-cv"></canvas>'), b = $(".line-t", box), w = $(".line-say", box); tr.parentNode.insertBefore(box, tr); d.classList.add("has-line");
      marks = r.slots().map(function (s) { return { name: s.name, from: s.from, to: s.to, off: !!s.off }; }); keep("rxt-hem", marks); hemCv.wake();
      T.day($("canvas", box), { quiet: true, from: r.range.from, to: r.range.to, now: function () { return IST.m; }, slots: r.slots, say: function (m, s, nx, run) { var x = T.hm(run ? m : Math.abs(m - IST.m) < 3 ? IST.m : m); if (b.textContent !== x) b.textContent = x; x = T.daySay(m, s, nx); if (w.textContent !== x) w.textContent = x; var k = Math.round(m / 15); if (k !== q) { q = k; if (run) { tick(k % 4 ? .4 : 1.1); buzz(k % 4 ? 2 : 6); } } cards.forEach(function (c, i) { c.classList.toggle("is-lit", !!run && !!s && s.name.toLowerCase() === names[i]); }); } });
    }
    var st = $("#slots-track", page); if (st && !st._l) { st._l = 1; var rs = reader(function () { return $(".track", st); }, function (s, e) { var n = $("small", e); s.note = n ? n.textContent : ""; s.off = s.note === "Off" || e.classList.contains("off"); }), bx = make("div", "line-box", '<canvas class="line-cv"></canvas>'); st.parentNode.insertBefore(bx, st); st.classList.add("has-line"); T.day(bx.firstChild, { from: rs.range.from, to: rs.range.to, now: function () { return IST.m; }, slots: rs.slots }); }
  }
  /* 6b. fourteen days, and the queue: each day a warp drawn together where a post hangs. Press a day and a wave runs out from it */
  function looms() {
    var g = $(".fn-grid", page); if (g && !g._l) {
      g._l = 1; var c = make("canvas", "fn-cv"), cells = [], cols = [], over = false, mx = 0, my = 0; g.insertBefore(c, g.firstChild); var days = $$(".fn-day", g); days.forEach(function (d, x) { $$(".fn", d).forEach(function (e, y) { cells.push({ el: e, x: x, y: y, k: 0 }); }); });
      var size = function () { var r = c.getBoundingClientRect(); cols = days.map(function (d) { var q = d.getBoundingClientRect(), f = $$(".fn", d), l = f[f.length - 1].getBoundingClientRect(); return { x: q.left - r.left + q.width / 2, w: q.width, y0: 0, y1: l.bottom - r.top, gap: l.height * .36, at: f.filter(function (e) { return !/\b(miss|off|none)\b/.test(e.className); }).map(function (e) { var b = e.getBoundingClientRect(); return b.top - r.top + b.height / 2; }) }; }); }; size(); if ("ResizeObserver" in window) new ResizeObserver(size).observe(g); T.loom(c, function () { return cols; }, { host: g });
      var strike = function (cx, cy) { if (still()) return; if (c.strike) c.strike(cx); cells.forEach(function (q) { setTimeout(function () { q.el.classList.remove("is-struck"); void q.el.offsetWidth; q.el.classList.add("is-struck"); if (q.y === 0) tick(.35); }, Math.hypot(q.x - cx, (q.y - cy) * 1.2) * 46); }); };
      g.addEventListener("pointermove", function (e) { over = true; mx = e.clientX; my = e.clientY; wake(); }); g.addEventListener("pointerleave", function () { over = false; wake(); }); g.addEventListener("pointerdown", function (e) { var q = cells.filter(function (z) { return z.el === e.target.closest(".fn"); })[0]; if (q) { strike(q.x, q.y); buzz([6, 40, 4]); } });
      job(function (t, dt) { var busy = false; if (!over && !cells.some(function (q) { return q.k > 0; })) return false; cells.forEach(function (q) { var to = 0; if (over) { var r = q.el.getBoundingClientRect(); to = Math.pow(clamp(1 - Math.hypot(mx - r.left - r.width / 2, my - r.top - r.height / 2) / 130, 0, 1), 1.6); } var n = lerp(q.k, to, 1 - Math.exp(-11 * dt)); if (n < .004) n = 0; if (n !== q.k) { q.el.style.setProperty("--k", (1 + n * .26).toFixed(3)); busy = true; } q.k = n; }); return busy; }, g);
    }
    var w = $(".q-cal-wrap", page); if (w && !w._l) { w._l = 1; var qc = make("canvas", "fn-cv"), Q = []; w.insertBefore(qc, w.firstChild); var qs = function () { var r = qc.getBoundingClientRect(), hs = $$("thead th", w).slice(1), rows = $$("tbody tr", w); Q = hs.map(function (h, i) { var q = h.getBoundingClientRect(), at = []; rows.forEach(function (tr) { var c = tr.children[i + 1]; if (c && $(".q-chip", c)) { var b = c.getBoundingClientRect(); at.push(b.top - r.top + b.height / 2); } }); return { x: q.left - r.left + q.width / 2, w: q.width * .92, y0: q.bottom - r.top, y1: r.height, gap: 34, at: at }; }); }; qs(); if ("ResizeObserver" in window) new ResizeObserver(qs).observe(w); T.loom(qc, function () { return Q; }, { host: w }); w.addEventListener("click", function (e) { var b = e.target.closest(".q-free, .q-chip"); if (b) { var td = b.closest("td"); if (qc.strike) qc.strike(Array.prototype.indexOf.call(td.parentNode.children, td) - 1); $$(".is-picked", w).forEach(function (p) { p.classList.remove("is-picked"); }); if (b.matches("button.q-free")) b.classList.add("is-picked"); pluck(196, .7); } }); }
  }
  /* 6c. the latest posts: a run of prints you can throw; they fan out as they go */
  function strip() {
    var g = $("#latest-posts", page); if (!g || g._l || !$(".post-card", g)) return; g._l = 1; var v = 0, held = false, lean = [0, 0], was = "";
    drag(g, { late: true, start: function (s) { if (s.touch) return false; held = true; v = 0; }, move: function (s) { g.scrollLeft -= s.dx; v = -s.vx; wake(); }, end: function () { held = false; wake(); } }); g.addEventListener("scroll", function () { wake(500); }, { passive: true }); var px = g.scrollLeft;
    job(function (t, dt) { if (!held && Math.abs(v) > 12) { v *= Math.exp(-2.4 * dt); g.scrollLeft += v * dt; } var sp = (g.scrollLeft - px) / Math.max(dt, .008); px = g.scrollLeft; ease(lean, clamp(sp / 2600, -1, 1), 40, dt); var s = lean[0].toFixed(3); if (s !== was) { was = s; g.style.setProperty("--s", s); } return held || Math.abs(v) > 12 || Math.abs(lean[0]) > .002; }, g);
  }
  /* 6d. how the desk runs: a wire from each name to its switch */
  function wires() {
    $$("#settings .set", page).forEach(function (s) { if ($(".set-cv", s) || s.children.length < 2) return; var c = make("canvas", "set-cv"), ctl = s.children[1], x = ctl.id; s.insertBefore(c, ctl); T.cable(c, function () { if (x === "xpost") return !!$("button.on", ctl); if (x === "mode") { var b = $("button.on", ctl); return !!b && b.dataset.v === "auto"; } if (x === "ai-label") { b = $("button.on", ctl); return !!b && b.dataset.v === "true"; } return true; }, s); ctl.addEventListener("click", function () { if (c.pulse) c.pulse(); }); });
  }
  /* 6e. new post, and adding to the queue: one thread strings together the tags you have picked. It leaves each tag at its hole, runs down
     the margin, clear of every word, and ends at the seal; change a tag and it is tugged */
  function threadForm() {
    ["#new-form", "#q-form"].forEach(function (q) {
      var f = $(q, page); if (!f || f._l || !$(".choice", f)) return; f._l = 1; var c = make("canvas", "wire"), P = [], tug = [0, 0]; f.insertBefore(c, f.firstChild);
      function pts() { var r = c.getBoundingClientRect(); return $$(".choices", f).map(function (g) { var i = $("input:checked", g); return i && i.parentNode; }).concat([$('button[type="submit"]', f)]).filter(function (e) { return e && e.offsetWidth; }).map(function (e) { var b = e.getBoundingClientRect(); return [b.left - r.left + 6, b.top - r.top + b.height / 2]; }); }
      K.live(c, function (b, t, dt) {
        var g = b.g, C = T.pal(), Q = pts(); K.spring(tug, 0, 38, dt, .32); Q.forEach(function (p, i) { if (!P[i]) P[i] = [[p[0], 0], [p[1], 0]]; K.spring(P[i][0], p[0], 90, dt, .7); K.spring(P[i][1], p[1], 90, dt, .7); }); P.length = Q.length; if (P.length < 2) return; g.lineCap = "round";
        [[-2.6, C.line2, 1], [0, C.rare, 1.3], [2.6, C.on, 1.3]].forEach(function (s, n) {
          g.beginPath(); P.forEach(function (p, i) { if (!i) return; var a = P[i - 1], ax = a[0][0], ay = a[1][0], bx = p[0][0], by = p[1][0], m = 11 + s[0], k = Math.min(26, Math.max(2, (by - ay) / 2 - 1)), w = tug[0] * (1 + n * .4) + Math.sin(t * .8 + i + n) * 1.2; g.moveTo(ax, ay + s[0]); g.bezierCurveTo(m + 2, ay + s[0], m, ay + k * .4, m, ay + k); g.bezierCurveTo(m + w, ay + (by - ay) * .35, m - w, ay + (by - ay) * .65, m, by - k); g.bezierCurveTo(m, by - k * .4, m + 2, by + s[0], bx, by + s[0]); });
          g.strokeStyle = s[1]; g.lineWidth = s[2]; g.stroke();
        });
      }); f.addEventListener("change", function () { tug[1] = 60; c.wake(); pluck(165, .6); tick(1); });
    });
  }
  /* 6f. music: every track is seven strings, tuned to a chord of its own */
  var CHORD = [[1, 1.25, 1.5, 1.875, 2, 2.5, 3], [1, 1.2, 1.5, 1.8, 2, 2.4, 3], [1, 1.333, 1.5, 1.667, 2, 2.667, 3], [1, 1.125, 1.5, 1.6875, 2, 2.25, 3]], KEYS = [110, 98, 130.8, 123.5, 87.3, 146.8];
  function music() {
    $$(".music-item", page).forEach(function (m, n) { if ($(".music-str", m)) return; var c = make("canvas", "music-str"), a = null, look = function () { var x = $("audio", m); if (x !== a) { a = x; } var p = !!a && !a.paused; if (p !== m.classList.contains("is-playing")) m.classList.toggle("is-playing", p); return a; }; ($(".music-head", m) || m.firstChild).insertAdjacentElement("afterend", c); T.strings(c, { sound: function (i, v) { pluck(KEYS[n % 6] * CHORD[n % 4][6 - i], v); if (!K.fine.matches) buzz(3); }, playing: function () { look(); return !!a && !a.paused; }, done: function () { return a && a.duration ? a.currentTime / a.duration : 0; } }); m.addEventListener("click", function () { if (c.wake) { c.wake(); setTimeout(c.wake, 600); } }); });
  }
  /* 6g. posts: a loupe over every print */
  var lens = null, LZ = 2.3;
  function look(e) {
    var im = route === "posts" && fine && e.target.closest && e.target.closest("#page .thumb"); im = im && $("img", im); if (!im || !im.complete || !im.naturalWidth) { if (lens) lens.classList.remove("on"); return false; }
    if (!lens) { lens = make("div", "lens"); body.appendChild(lens); } var r = im.getBoundingClientRect(), k = Math.max(r.width / im.naturalWidth, r.height / im.naturalHeight), w = im.naturalWidth * k * LZ, h = im.naturalHeight * k * LZ, x = e.clientX, y = e.clientY; lens.style.transform = "translate3d(" + x + "px," + y + "px,0)"; if (lens._s !== im.src) { lens._s = im.src; lens.style.backgroundImage = 'url("' + im.src + '")'; } lens.style.backgroundSize = w.toFixed(0) + "px " + h.toFixed(0) + "px"; lens.style.backgroundPosition = (106 - ((x - r.left) * LZ + (w - r.width * LZ) / 2)).toFixed(0) + "px " + (106 - ((y - r.top) * LZ + (h - r.height * LZ) / 2)).toFixed(0) + "px"; lens.classList.add("on"); return true;
  }
  /* 6h. alerts: a fuse for the days a key has left; reports: a thread that closes as you read */
  function papers() {
    $$(".token-row", page).forEach(function (r) { if ($(".fuse", r)) return; var b = $(".badge", r), m = b && /(\d+) day/.exec(b.textContent), c = make("canvas", "fuse"); r.appendChild(c); T.fuse(c, m ? clamp(+m[1] / 120, .02, 1) : b && /Expired/.test(b.textContent) ? .02 : 1, function (k, u) { if (k === "strike") { pluck(82, .9); buzz([7, 30, 4]); } else if (k === "run") { tick(.5 + u * .5); buzz(3); } else { pluck(110 + 90 * u, .5); buzz(5); } }); });
    var d = $("#doc", page); if (d && !$(".doc-cv", d) && d.children.length > 2) {
      var c = make("canvas", "doc-cv"), side = make("div", "doc-rail"), was = -1; side.appendChild(c); d.insertBefore(side, d.firstChild);
      T.read(c, function () { var r = d.getBoundingClientRect(); return clamp((H * .62 - r.top) / Math.max(1, r.height), 0, 1); }, function (u) {
        var r = d.getBoundingClientRect(), n = 0; window.scrollTo({ top: window.scrollY + r.top + u * r.height - H * .62, behavior: "instant" });
        $$("h1, h2, h3", d).forEach(function (e) { if (e.offsetTop <= u * r.height) n++; }); if (n !== was) { if (was >= 0) { tick(.9); buzz(5); } was = n; }   /* a click at every heading you pass */
      });
    }
  }
  /* the last press before something goes out has a seal of its own */
  function sealed() { $$('#modal [data-act="yes"], #approve, [data-rej="publish"]').forEach(function (b) { if (/^(publish|approve)/i.test(clean(b.textContent))) b.dataset.job = "publish"; }); }
  var mb = $("#modal-body"); if (mb) new MutationObserver(sealed).observe(mb, { childList: true, subtree: true });
  /* cells open one after another, bars and columns grow in turn */
  function stagger() { var n = 0; $$(":scope > .card, :scope > .tiles, :scope > .dose, :scope > .filters, :scope > .grid > .card, :scope > .ov-pair > .card, #ai-body > .card", page).forEach(function (e) { css(e).setProperty("--i", Math.min(n++, 7)); }); $$(".bars", page).forEach(function (b) { $$(".bar-fill", b).forEach(function (e, i) { e.style.setProperty("--i", i); }); }); $$(".chart-svg", page).forEach(function (s) { $$(".col", s).forEach(function (e, i) { e.style.setProperty("--i", Math.min(i, 40)); }); }); }

  /* ================================================================ 7. the hand: prints that tilt, a loupe, coins when something goes out */
  var tilt = null; function untilt() { if (tilt) { ["--rx", "--ry"].forEach(function (p) { tilt.style.removeProperty(p); }); tilt = null; } }
  function letGo() { untilt(); if (lens) lens.classList.remove("on"); }
  var moved = null; if (fine) doc.addEventListener("pointermove", function (e) { if (!moved) requestAnimationFrame(function () { var m = moved; moved = null; move(m); }); moved = e; }, { passive: true });
  function move(e) { if (e.pointerType !== "mouse" || !inApp()) return; var t = e.target instanceof Element ? e.target : body; look(e); if (still()) return; var p = t.closest("#page .post-card, #page .style-sample"); if (p !== tilt) { untilt(); tilt = p; } if (p) { var r = p.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; p.style.setProperty("--rx", (-y * 7).toFixed(2) + "deg"); p.style.setProperty("--ry", (x * 9).toFixed(2) + "deg"); } }
  root.addEventListener("mouseleave", letGo);
  function coin(x, y, dx, dy, big, ms) { if (!body.animate) return; var c = make("span", "coin-fx" + (big ? " big" : "")), s = Math.random() * 720 - 360; body.appendChild(c); c.animate([{ transform: "translate(" + x + "px," + y + "px) rotate(0) scale(.6)", opacity: 1 }, { transform: "translate(" + (x + dx * .55) + "px," + (y + dy) + "px) rotate(" + s / 2 + "deg) scale(1)", opacity: 1, offset: .4 }, { transform: "translate(" + (x + dx) + "px," + (y + dy + 260) + "px) rotate(" + s + "deg) scale(.9)", opacity: 0 }], { duration: ms, easing: "cubic-bezier(.3, .6, .5, 1)" }).onfinish = function () { c.remove(); }; }
  /* coins only for the one thing the desk is for: something went out to Instagram, or into the queue */
  var toast = $("#toast"); if (toast) new MutationObserver(function () { if (toast.hidden || !inApp() || still() || toast.getAttribute("role") === "alert" || !/publish|approved|added to the queue|posting/i.test(toast.textContent) || toast._s === toast.textContent) return; toast._s = toast.textContent; setTimeout(function () { toast._s = ""; }, 4000); if (SC && /publish|approved|posting/i.test(toast.textContent)) SC.meet(); var r = toast.getBoundingClientRect(); for (var i = 0; i < 9; i++) coin(r.left + r.width * (i + .5) / 9, r.top, (Math.random() - .5) * 160, -90 - Math.random() * 150, i % 4 === 0, 1100 + Math.random() * 500); }).observe(toast, { attributes: true, childList: true, characterData: true, subtree: true });
  /* type rxt: it rains */
  var typed = ""; doc.addEventListener("keydown", function (e) { if (!inApp() || still() || e.ctrlKey || e.metaKey || e.altKey) return; var t = e.target; if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return; typed = (typed + (e.key || "").toLowerCase()).slice(-3); if (typed !== "rxt") return; typed = ""; for (var i = 0; i < 36; i++) setTimeout(function () { coin(Math.random() * W, -40, (Math.random() - .5) * 120, H * (.55 + Math.random() * .4), true, 1700 + Math.random() * 1100); }, i * 45); var s = make("span", "stamp-fx", "Rx"); body.appendChild(s); setTimeout(function () { s.remove(); }, 2500); [0, 2, 4, 7].forEach(function (n, k) { setTimeout(function () { pluck(196 * Math.pow(2, n / 12), .9); }, k * 110); }); });

  /* ================================================================ 8. the foot: a band of words that can be thrown */
  function throwable(box, track) {
    var m = { live: false, x: 0, v: 0, held: false }; function put() { track.style.transform = "translate3d(" + m.x.toFixed(1) + "px,0,0)"; }
    drag(box, { start: function () { if (!m.live) { m.x = new DOMMatrixReadOnly(getComputedStyle(track).transform).m41; m.half = track.scrollWidth / 2; m.live = true; track.style.animation = "none"; } m.held = true; m.v = 0; box.classList.add("is-held"); put(); wake(); }, move: function (s) { m.x += s.dx; m.v = s.vx; put(); }, end: function (s) { m.held = false; m.v = clamp(s.vx, -5200, 5200); box.classList.remove("is-held"); wake(); } });
    job(function (t, dt) { if (!m.live) return false; if (m.half) m.x = ((m.x % m.half) - m.half) % m.half; if (m.held) { put(); return true; } m.v *= Math.exp(-1.6 * dt); m.x += m.v * dt; put(); return Math.abs(m.v) > 20; }, box);
  }
  var foot = make("footer", "app-foot app-only", '<div class="app-foot-band"><div class="app-foot-track">' + [1, 1, 1, 1].map(function () { return "<span>Plan it</span><i></i><span>Make it</span><i></i><span>Approve it</span><i></i><span>Learn from it</span><i></i>"; }).join("") + '</div></div><span><b>RXT</b> Financial Health Clinic</span><span>Three posts a day, every day</span><span>Every action logged by name</span>'); page.insertAdjacentElement("afterend", foot); throwable($(".app-foot-band", foot), $(".app-foot-track", foot)); if (hasIO) new IntersectionObserver(function (es) { foot.classList.toggle("is-away", !es[0].isIntersecting); }).observe(foot);
  window.addEventListener("resize", function () { W = window.innerWidth; H = window.innerHeight; var t = inApp() && $(".page-head h1.fx", page); if (t && t.dataset.nat) t.style.width = Math.min(t.parentNode.clientWidth, +t.dataset.nat * 1.04).toFixed(0) + "px"; });

  /* a short welcome, once per tab: the two hands meet over the silk. Any click, key or scroll ends it */
  function welcome() {
    if (keep("rxt-welcome") || !inApp() || still() || neo()) return; keep("rxt-welcome", 1); var t0 = Date.now(), left = 2; ["/hand-left-s.webp", "/hand-right-s.webp"].forEach(function (s) { var i = new Image(); i.onload = i.onerror = function () { if (--left === 0 && Date.now() - t0 < 900) play(); }; i.src = s; });
    function play() { var v = make("div", "rx-welcome", '<span class="rx-welcome-band"><i class="ph-hand ph-hand--l"></i><i class="ph-hand ph-hand--r"></i><b class="ph-spark"></b></span>'), done = false, E = ["pointerdown", "keydown", "wheel", "touchstart"]; body.appendChild(v); function end(fast) { if (done) return; done = true; v.classList.add(fast ? "is-skipped" : "is-out"); E.forEach(function (n) { window.removeEventListener(n, skip, true); }); setTimeout(function () { v.remove(); }, fast ? 320 : 700); } function skip() { end(true); } E.forEach(function (n) { window.addEventListener(n, skip, { capture: true, passive: true }); }); setTimeout(function () { end(false); }, 1500); }
  }

  /* ================================================================ 9. looking again after every redraw */
  /* what a check rests on is stored as code; it reads better as words. The numbers are the page's own */
  function plain() {
    $$("#page dd.small").forEach(function (d) {
      if (d._p) return; d._p = 1; var t = d.textContent.trim(), o; if (t.charAt(0) !== "{") return; try { o = JSON.parse(t); } catch (e) { return; }
      var l = Object.keys(o).filter(function (n) { return o[n] === null || typeof o[n] !== "object"; }); if (!l.length || l.length !== Object.keys(o).length) return;
      d.textContent = l.map(function (n) { return n.replace(/_/g, " ") + " " + o[n]; }).join(", ");
    });
  }
  function dress() { if (!inApp()) return; if (neo()) { safe(function () { SC.pages[route](page); }); [segs, papers, plain, figures].forEach(safe); return; } [stagger, title, segs, dayLine, looms, strip, wires, threadForm, music, papers, plain, figures].forEach(safe); if (window.RXTToys) window.RXTToys.dress(route, page); }
  var late = 0; new MutationObserver(function (l) { if (inApp() && neo()) safe(function () { SC.pages[route](page); }); if (late || !l.some(function (r) { return [].some.call(r.addedNodes, function (n) { return n.nodeType === 1 && n.getAttribute("aria-hidden") !== "true"; }); })) return; late = setTimeout(function () { late = 0; dress(); }, 50); }).observe(page, { childList: true, subtree: true });
  doc.addEventListener("rxt:page", function () { var n = named(location.hash); if (n !== route || body.getAttribute("data-route") !== n) setRoute(n); dress(); });
  /* the landing page draws a living ground of its own; behind the desk it rests */
  function ground(run) { var g = window.rxtGround; if (g && g.run) safe(function () { g.run(run); }); }
  var was = false; function open() { var is = inApp(); if (is === was) return; was = is; if (is) { W = window.innerWidth; H = window.innerHeight; setRoute(named(location.hash)); ground(false); time(); tabFirst = true; if (tabs) tabMove(); swatch(true); welcome(); dress(); } else { body.removeAttribute("data-route"); ground(true); } }
  new MutationObserver(open).observe(body, { attributes: true, attributeFilter: ["class"] }); open();
})();
