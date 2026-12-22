// TEMPORARY measuring script; removed before this branch is finished.
(function () {
  "use strict";
  var q = new URLSearchParams(location.search), out = { }, errs = [];
  addEventListener("error", function (e) { errs.push("E " + (e.message || (e.target && (e.target.src || e.target.href))) + " " + (e.filename || "").split("/").pop() + ":" + (e.lineno || "")); }, true);
  addEventListener("unhandledrejection", function (e) { errs.push("R " + (e.reason && e.reason.message || e.reason)); });
  addEventListener("securitypolicyviolation", function (e) { errs.push("CSP " + e.violatedDirective + " " + e.blockedURI); });
  if (q.has("calm") || window.__CALM) {
    var mm = window.matchMedia.bind(window); window.matchMedia = function (x) { return /reduced-motion: reduce/.test(x) ? { matches: true, media: x, addEventListener: function () {}, removeEventListener: function () {}, addListener: function () {} } : mm(x); };
    var fix = function () { [].forEach.call(document.styleSheets, function (sh) { try { [].forEach.call(sh.cssRules, function (r) { if (r.media && /reduced-motion/.test(r.media.mediaText)) r.media.mediaText = /no-preference/.test(r.media.mediaText) ? "not all" : "all"; }); } catch (e) {} }); }; document.addEventListener("DOMContentLoaded", fix); addEventListener("load", fix); setTimeout(fix, 1500);
  }
  if (q.get("css")) addEventListener("DOMContentLoaded", function () { var zzcss = document.createElement("style"); zzcss.textContent = q.get("css"); document.head.appendChild(zzcss); });
  var ce = console.error; console.error = function () { errs.push("C " + [].join.call(arguments, " ").slice(0, 160)); ce.apply(console, arguments); };
  window.__errs = errs;
  // quiet: keep the accessibility tree empty so only the picture and the result come back
  if (q.has("quiet")) document.addEventListener("DOMContentLoaded", function () { [].forEach.call(document.body.children, function (c) { if (c.tagName !== "SCRIPT") c.setAttribute("aria-hidden", "true"); }); });
  if (q.get("y")) addEventListener("load", function () { setTimeout(function () { scrollTo({ top: +q.get("y"), behavior: "instant" }); }, +(q.get("yt") || 3000)); });
  if (q.get("mode")) try { localStorage.setItem("rxt-desk-theme", q.get("mode")); } catch (e) {}
  if (q.get("probe") == null) { if (q.has("errs")) setInterval(function () { document.title = "errs:" + errs.length + " " + errs.join(" | ").replace(/\s+/g, " ").slice(0, 170); }, 500); return; }
  var lt = [], cls = 0, lcp = 0, fcp = 0;
  var ob = function (t, f) { try { new PerformanceObserver(function (l) { l.getEntries().forEach(f); }).observe({ type: t, buffered: true }); } catch (e) {} };
  ob("longtask", function (e) { lt.push([Math.round(e.startTime), Math.round(e.duration)]); });
  var shifts = []; ob("layout-shift", function (e) { if (e.hadRecentInput) return; cls += e.value; if (e.value > 0.01) shifts.push([Math.round(e.startTime), Math.round(e.value * 1000) / 1000].concat([].map.call(e.sources || [], function (x) { var n = x.node; return n ? (n.id || n.className || n.nodeName) + " " + Math.round(x.previousRect.top) + ">" + Math.round(x.currentRect.top) : "?"; }).slice(0, 4))); });
  ob("largest-contentful-paint", function (e) { lcp = e.startTime; });
  ob("paint", function (e) { if (e.name === "first-contentful-paint") fcp = e.startTime; });
  var useful = 0, uncovered = 0, uiv = setInterval(function () {
    var pg = document.getElementById("page"), app = pg; if (!pg) return;
    if (!useful && document.body.classList.contains("app") && pg.textContent.length > 300 && !/^\s*Loading/.test(pg.textContent) && !pg.querySelector(".sk-page")) useful = performance.now();
    if (useful && !uncovered) { var h = document.elementFromPoint(innerWidth / 2, innerHeight * 0.75); if (h && pg.contains(h)) uncovered = performance.now(); }
    if (uncovered) clearInterval(uiv);
  }, 16);
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var frames = function (ms, each) { return new Promise(function (r) { var a = [], t0 = performance.now(), last = t0; (function f(t) { if (t > last) a.push(t - last); last = t; if (each) each(t - t0); if (t - t0 < ms) requestAnimationFrame(f); else { a.sort(function (x, y) { return x - y; }); r({ fps: Math.round(1000 * a.length / a.reduce(function (s, x) { return s + x; }, 0)), p95: Math.round(a[Math.floor(a.length * 0.95)]), max: Math.round(a[a.length - 1]) }); } })(t0); }); };
  var anims = function () { var a = document.getAnimations ? document.getAnimations() : []; var run = a.filter(function (x) { return x.playState === "running"; }), inf = run.filter(function (x) { try { return x.effect.getTiming().iterations === Infinity; } catch (e) { return false; } }); return { running: run.length, forever: inf.length, names: inf.map(function (x) { return x.animationName || "?"; }).reduce(function (o, n) { o[n] = (o[n] || 0) + 1; return o; }, {}) }; };
  var rafs = 0, raf = window.requestAnimationFrame.bind(window), inner = 0;
  window.requestAnimationFrame = function (f) { rafs++; return raf(f); };
  var show = function () { var el = document.getElementById("zz-out") || document.body.appendChild(Object.assign(document.createElement("pre"), { id: "zz-out" })); el.style.cssText = "position:fixed;left:0;right:0;top:0;max-height:100vh;overflow:auto;z-index:999999;background:#fff;color:#000;font:12px/1.4 monospace;padding:8px;white-space:pre-wrap;margin:0"; el.textContent = JSON.stringify(out); };
  addEventListener("load", async function () {
    await wait(Number(q.get("settle") || 6500));
    var res = performance.getEntriesByType("resource").filter(function (r) { return r.name.indexOf(location.origin) === 0 && r.name.indexOf("/zz-") < 0; }), nav = performance.getEntriesByType("navigation")[0];
    var by = {}; res.forEach(function (r) { var t = r.name.split("?")[0].split(".").pop(); by[t] = by[t] || [0, 0]; by[t][0]++; by[t][1] += Math.round((r.encodedBodySize || 0) / 1024); });
    out.load = { files: res.length, kb: Math.round((res.reduce(function (s, r) { return s + (r.encodedBodySize || 0); }, nav.encodedBodySize || 0)) / 1024), transferKb: Math.round(res.reduce(function (s, r) { return s + (r.transferSize || 0); }, 0) / 1024), by: by, extImgs: performance.getEntriesByType("resource").filter(function (r) { return r.name.indexOf(location.origin); }).length };
    out.t = { fcp: Math.round(fcp), lcp: Math.round(lcp), dcl: Math.round(nav.domContentLoadedEventEnd), load: Math.round(nav.loadEventEnd), useful: Math.round(useful), uncovered: Math.round(uncovered), cls: Math.round(cls * 1000) / 1000, long: lt.length, blocked: lt.reduce(function (s, x) { return s + Math.max(0, x[1] - 50); }, 0) };
    out.shifts = shifts.slice(0, 8);
    out.dom = document.getElementsByTagName("*").length;
    out.anims = anims();
    rafs = 0; await wait(3000); out.idleRafPerSec = Math.round(rafs / 3);
    lt.length = 0; rafs = 0;
    out.idle = await frames(2500);
    scrollTo({ top: 0, behavior: "instant" });
    var H = document.documentElement.scrollHeight - innerHeight, dist = Math.min(H, 3600);
    out.scroll = await frames(4000, function (t) { var x = (t % 2000) / 2000; scrollTo({ top: dist * (t % 4000 < 2000 ? x : 1 - x), behavior: "instant" }); });
    out.scrollLong = [lt.length, lt.reduce(function (s, x) { return s + x[1]; }, 0)];
    scrollTo({ top: 0, behavior: "instant" });
    if (window.rxtApp && q.get("routes") !== "0") {
      out.routes = {};
      var rs = ["new", "queue", "slots", "genres", "music", "styles", "posts", "analytics", "learning", "trends", "runs", "alerts", "reports", "audit", "overview", "posts", "queue"];
      for (var i = 0; i < rs.length; i++) {
        var calls = window.__calls.length, done = 0, t0 = performance.now(), n0 = document.getElementById("page").firstElementChild; lt.length = 0;
        location.hash = "#/" + (rs[i] === "overview" ? "" : rs[i]);
        await wait(0);
        for (var j = 0; j < 400 && !done; j++) { await wait(8); var pg = document.getElementById("page"); if (pg.firstElementChild !== n0 && !pg.querySelector(".sk-page") && !/^\s*Loading/.test(pg.textContent) && pg.children.length) done = performance.now() - t0; }
        await wait(900);
        out.routes[rs[i] + (out.routes[rs[i]] ? "(again)" : "")] = [Math.round(done), window.__calls.length - calls, lt.reduce(function (s, x) { return s + x[1]; }, 0)];
      }
    }
    if (q.has("pageweight")) out.x = 1;
    out.errs = errs.filter(function (e) { return !/WebGL/.test(e); }); out.webgl = !errs.some(function (e) { return /WebGL/.test(e); }); out.ua = [innerWidth, innerHeight, devicePixelRatio, navigator.hardwareConcurrency];
    document.body.innerHTML = ""; show(); document.title = "DONE";
  });
})();
// bench: switch pieces off one at a time on the same page and compare frame rates, several rounds
if (/[?&]bench/.test(location.search)) addEventListener("load", function () { setTimeout(async function () {
  var V = JSON.parse(new URLSearchParams(location.search).get("bench") || "0") || { base: "x{}", grain: ".grain{display:none!important}", orbs: ".orbs{display:none!important}", contours: ".contours{display:none!important}", ledger: "body.app .page-head::before{display:none!important}", marquee: ".ph-marquee{display:none!important}", ticker: ".ph-ticker{display:none!important}", hands: ".ph-hands{display:none!important}", header: ".header{backdrop-filter:none!important}", all: ".grain,.orbs,.contours,.ph-marquee,.ph-ticker,.ph-hands{display:none!important}body.app .page-head::before{display:none!important}" };
  var st = document.createElement("style"); document.head.appendChild(st);
  var fr = function (ms, sc) { return new Promise(function (r) { var n = 0, t0 = performance.now(); (function f(t) { n++; if (sc) scrollTo({ top: 1200 * Math.abs(((t - t0) % 1200) / 600 - 1), behavior: "instant" }); if (t - t0 < ms) requestAnimationFrame(f); else r(1000 * n / (t - t0)); })(t0); }); };
  var out = {}, keys = Object.keys(V), med = function (a) { a = a.slice().sort(function (x, y) { return x - y; }); return Math.round(a[a.length >> 1]); };
  for (var i = 0; i < 5; i++) for (var k = 0; k < keys.length; k++) { st.textContent = V[keys[k]]; await new Promise(function (r) { setTimeout(r, 120); }); scrollTo({ top: 0, behavior: "instant" }); var o = out[keys[k]] = out[keys[k]] || [[], []]; o[0].push(await fr(450)); o[1].push(await fr(450, 1)); }
  var txt = keys.map(function (k) { return k + ": rest " + med(out[k][0]) + ", scroll " + med(out[k][1]) + "  [" + out[k][0].map(Math.round) + " | " + out[k][1].map(Math.round) + "]"; }).join("\n");
  document.body.innerHTML = '<pre style="font:14px monospace;color:#000;background:#fff;margin:0;padding:10px">' + txt + "</pre>"; document.title = "DONE";
}, 4500); });
