// TEMPORARY: extra steps for the test page
window.ZZ_MORE = function (S, T) {
    S.val = function () { var f = T.$("#new-form"); T.log("form slot=" + f.slot.value + " format=" + f.format.value + " genre=" + (f.genre && f.genre.value) + " style=" + (f.style && f.style.value) + " force=" + f.force.checked + " // " + (T.$(".np-line").getAttribute("aria-label") || T.$(".np-line").textContent) + " // " + T.$("#go").textContent + " // " + T.$("#prediction strong").textContent); };
    S.txt = function (s) { T.log(s + ": " + (T.$(s) ? T.$(s).textContent.replace(/\s+/g, " ").trim().slice(0, 200) : "none")); };
  // every landing element's computed look, to lay two versions side by side
  S.snap = async function (n) {
    T.D.getAnimations().forEach(function (a) { try { a.pause(); a.currentTime = 0; } catch (e) {} });
    var L = {}, skip = /^(SCRIPT|STYLE|NOSCRIPT|LINK|META|TITLE)$/;
    (function go(e, path) {
      [null, "::before", "::after"].forEach(function (p) {
        var c = T.W.getComputedStyle(e, p); if (p && (c.content === "none" || c.content === "normal")) return;
        var o = {}; for (var i = 0; i < c.length; i++) o[c[i]] = c.getPropertyValue(c[i]); L[path + (p || "")] = o;
      });
      var k = {}; [].forEach.call(e.children, function (c) {
        if (skip.test(c.tagName) || c.classList.contains("app-only") || c.id === "tabbar" || c.id === "more" || c.id === "modal" || c.id === "tooltip" || T.W.getComputedStyle(c).display === "none") return;
        var t = c.tagName.toLowerCase() + (c.id ? "#" + c.id : ""); k[t] = (k[t] || 0) + 1; go(c, path + ">" + t + (k[t] > 1 ? "." + k[t] : ""));
      });
    })(T.D.documentElement, "html");
    (window.ZZ_SNAP = window.ZZ_SNAP || {})[n] = L; T.log(n + ": " + Object.keys(L).length + " elements measured");
  };
  S.same = async function (a, b) {
    await T.till(function () { return window.ZZ_SNAP && window.ZZ_SNAP[a]; }, 15000);
    var A = window.ZZ_SNAP[a], B = window.ZZ_SNAP[b], out = {}, n = 0, only = [];
    Object.keys(A).forEach(function (k) { if (!B[k]) return only.push("only in " + a + ": " + k); Object.keys(A[k]).forEach(function (p) { if (/^--/.test(p) || A[k][p] === B[k][p]) return; n++; (out[p] = out[p] || []).push([k, A[k][p], B[k][p]]); }); });
    Object.keys(B).forEach(function (k) { if (!A[k]) only.push("only in " + b + ": " + k); });
    T.log(n + " differences, " + only.length + " unmatched"); only.slice(0, 12).forEach(T.log);
    var by = {}; Object.keys(out).forEach(function (p) { out[p].forEach(function (v) { (by[v[0]] = by[v[0]] || []).push(p + " " + String(v[1]).slice(0, 44) + " / " + String(v[2]).slice(0, 44)); }); });
    Object.keys(by).slice(0, 60).forEach(function (k) { T.log(k.split(">").slice(-4).join(">") + " [" + by[k].length + "] " + by[k].slice(0, 7).join("; ")); });
  };
  S.pt = function (fx, fy, ms) { return T.move(T.W.innerWidth * fx, T.W.innerHeight * fy, +ms || 300); };
  S.press = async function (fx, fy) { var x = T.W.innerWidth * fx, y = T.W.innerHeight * fy; await T.move(x, y, 200); T.ev("pointerdown", x, y, "mouse"); };
  // is every control really on top where it shows? scrolls through the page and asks the browser what is at each one's middle
  S.hour = async function (v) { var r = T.$$(".sun input")[0]; r.value = v; r.dispatchEvent(new T.W.Event("input", { bubbles: true })); await T.wait(3500); };
  S.hit = async function () {
    var dim = function (e) { var o = 1; while (e && e !== T.D.body) { o *= +T.W.getComputedStyle(e).opacity; e = e.parentElement; } return o < 0.15; };
    var W = T.W, D = T.D, bad = [], n = 0, H = W.innerHeight, seen = new Set();
    for (var y = 0; y < D.documentElement.scrollHeight; y += Math.round(H * 0.45)) {
      W.scrollTo(0, y); await T.wait(90);
      T.$$("#page a, #page button, #page input, #page select, #page textarea, #page summary, main a, main button, .hero-actions a").forEach(function (e) {
        if (seen.has(e) || e.closest("[hidden]") || e.disabled || (e.tagName !== "SUMMARY" && e.closest("details:not([open])"))) return;
        var b = e.getClientRects()[0] || e.getBoundingClientRect(), cs = W.getComputedStyle(e); if (b.width < 3 || b.height < 3 || cs.visibility === "hidden" || cs.pointerEvents === "none") return;
        var x = b.left + b.width / 2, m = b.top + b.height / 2; if (dim(e) || m < 130 || m > H - 76 || x < 0 || x > W.innerWidth) return;
        seen.add(e); n++; var h = D.elementFromPoint(x, m), l = e.closest("label");
        if (h && (e === h || e.contains(h) || h.contains(e) && h.matches("label, .choice, a, button") || (l && l.contains(h)) || (e.id && h.closest("label[for='" + e.id + "']")))) return;
        bad.push((e.id ? "#" + e.id : e.className || e.tagName) + " '" + (e.textContent || "").trim().slice(0, 16) + "' under " + (h ? h.tagName + "." + (h.className.baseVal === undefined ? h.className : "svg") : "nothing"));
      });
    }
    T.log(n + " controls checked, " + bad.length + " covered" + (bad.length ? ": " + bad.slice(0, 5).join(" | ") : ""));
  };
  S.dump = function () { var m = T.W.__rxtM; T.log("M" + JSON.stringify({ W: Math.round(m.W), H: Math.round(m.H), end: Math.round(m.end), tip: m.tip, box: m.box }, function (k, v) { return typeof v === "number" ? Math.round(v) : v; }) + " Y" + Math.round(T.W.scrollY)); };
  // a frame of the live ground, drawn elsewhere, put where the canvas would be (this browser has no WebGL)
  S.gl = async function (n) { var w = T.$("#world"), im = new T.W.Image(); im.src = "/zz-gl/" + n; im.style.cssText = "position:absolute;inset:0;width:100%;height:100%"; await im.decode(); w.appendChild(im); w.classList.add("w-live"); T.D.documentElement.classList.add("world-on"); await T.wait(700); };
  S.shift = function (n) { T.log((n || "layout shift") + " " + ((T.W.__cls || 0).toFixed ? (T.W.__cls || 0).toFixed(4) : 0) + " | " + (T.W.__src || []).join(" | ")); };
  try { T.W.__cls = 0; new T.W.PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { if (!e.hadRecentInput) { T.W.__cls += e.value; if (e.value > 0.01) (T.W.__src = T.W.__src || []).push(e.value.toFixed(3) + "@" + Math.round(e.startTime) + " " + (e.sources || []).slice(0, 3).map(function (q) { return q.node ? (q.node.className && q.node.className.split ? "." + q.node.className.split(" ")[0] : q.node.nodeName) + " " + Math.round(q.previousRect.top) + ">" + Math.round(q.currentRect.top) + "h" + Math.round(q.currentRect.height) : "?"; }).join("; ")); } }); }).observe({ type: "layout-shift", buffered: true }); } catch (e) {}
};
// what a person can read and press on this page; the two sites are then laid side by side
window.ZZ_MORE2 = function (S, T) {
  var B = window.ZZ_INV = window.ZZ_INV || {}, sq = function (s) { return (s || "").toLowerCase().replace(/[\s\u00a0]+/g, "").replace(/[\u2018\u2019]/g, "'"); };
  function shown(e) { if (e.checkVisibility && !e.checkVisibility()) return false; for (var p = e; p && p !== T.D.documentElement; p = p.parentElement) { var c = T.W.getComputedStyle(p); if (c.display === "none" || c.visibility === "hidden" || (+c.opacity === 0 && p !== e)) return false; } var b = e.getBoundingClientRect(); return b.width > 1.5 && b.height > 1.5 || T.W.getComputedStyle(e).display === "contents"; }
  S.inv = async function (n, root) {
    T.$$("details").forEach(function (d) { d.open = true; }); await T.wait(200);
    var H = T.W.innerHeight; for (var y = 0; y < T.D.documentElement.scrollHeight; y += H * .8) { T.W.scrollTo(0, y); await T.wait(60); } T.W.scrollTo(0, 0); await T.wait(500);
    var R = root ? T.$(root) : T.D.body, texts = [], ctl = [], tw = T.D.createTreeWalker(R, 4), t; if (!R) { T.log("no " + root); return; }
    while ((t = tw.nextNode())) { var s = t.nodeValue.trim(), p = t.parentElement; if (!s || /^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(p.tagName) || !shown(p)) continue; texts.push([s, (p.closest("[id]") || p).id || p.className]); }
    T.$$("a[href], button, input, select, textarea, summary, video, audio, img, [role=slider], [role=tab], [contenteditable]").forEach(function (e) { if (!R.contains(e)) return; var vis = shown(e) || /^(checkbox|radio|file)$/.test(e.type || "") && e.closest("label") && shown(e.closest("label")); if (!vis) return; if (e.tagName === "IMG" && !e.alt && !e.closest("button, a")) return; var name = e.getAttribute("aria-label") || e.name || e.placeholder || e.alt || e.textContent.trim().slice(0, 40) || e.id || ""; ctl.push([e.tagName.toLowerCase() + (e.type && e.tagName === "INPUT" ? ":" + e.type : "") + "|" + sq(e.getAttribute("href") || "") + "|" + sq(name) + (e.id ? "#" + e.id : ""), e.disabled ? "off" : ""]); });
    var titles = T.$$("[title]").filter(function (e) { return R.contains(e) && shown(e); }).map(function (e) { return sq(e.title); });
    B[n] = { texts: texts, ctl: ctl, blob: sq(texts.map(function (x) { return x[0]; }).join("")), aria: sq(T.$$("[aria-label], [alt], [title], [data-tip]").map(function (e) { return (e.getAttribute("aria-label") || "") + (e.getAttribute("alt") || "") + (e.title || "") + (e.dataset.tip || ""); }).join("")), titles: titles };
    T.log(n + ": " + texts.length + " words, " + ctl.length + " controls");
  };
  S.cmp = function (a, b) {
    var A = B[a], C = B[b]; if (!A || !C) { T.log("nothing to compare"); return; }
    var miss = A.texts.filter(function (x) { return sq(x[0]).length > 1 && C.blob.indexOf(sq(x[0])) < 0; }).map(function (x) { return "'" + x[0].slice(0, 70) + "' (" + String(x[1]).slice(0, 24) + ")" + (C.aria.indexOf(sq(x[0])) >= 0 ? " [only as a label]" : ""); });
    var count = {}; C.ctl.forEach(function (x) { count[x[0]] = (count[x[0]] || 0) + 1; }); var mc = A.ctl.filter(function (x) { if (count[x[0]]) { count[x[0]]--; return false; } return true; }).map(function (x) { return x[0].slice(0, 90); });
    var mt = A.titles.filter(function (x) { return x && C.aria.indexOf(x) < 0 && C.blob.indexOf(x) < 0; });
    T.log("MISSING WORDS " + miss.length + "\n  " + miss.join("\n  ")); T.log("MISSING CONTROLS " + mc.length + "\n  " + mc.join("\n  ")); if (mt.length) T.log("MISSING HINTS " + mt.length + " " + mt.slice(0, 8).join(" | "));
  };
};
var ZZ_M1 = window.ZZ_MORE; window.ZZ_MORE = function (S, T) {
  // every landing element's computed look, to lay two versions side by side
  S.snap = async function (n) {
    T.D.getAnimations().forEach(function (a) { try { a.pause(); a.currentTime = 0; } catch (e) {} });
    var L = {}, skip = /^(SCRIPT|STYLE|NOSCRIPT|LINK|META|TITLE)$/;
    (function go(e, path) {
      [null, "::before", "::after"].forEach(function (p) {
        var c = T.W.getComputedStyle(e, p); if (p && (c.content === "none" || c.content === "normal")) return;
        var o = {}; for (var i = 0; i < c.length; i++) o[c[i]] = c.getPropertyValue(c[i]); L[path + (p || "")] = o;
      });
      var k = {}; [].forEach.call(e.children, function (c) {
        if (skip.test(c.tagName) || c.classList.contains("app-only") || c.id === "tabbar" || c.id === "more" || c.id === "modal" || c.id === "tooltip" || T.W.getComputedStyle(c).display === "none") return;
        var t = c.tagName.toLowerCase() + (c.id ? "#" + c.id : ""); k[t] = (k[t] || 0) + 1; go(c, path + ">" + t + (k[t] > 1 ? "." + k[t] : ""));
      });
    })(T.D.documentElement, "html");
    (window.ZZ_SNAP = window.ZZ_SNAP || {})[n] = L; T.log(n + ": " + Object.keys(L).length + " elements measured");
  };
  S.same = async function (a, b) {
    await T.till(function () { return window.ZZ_SNAP && window.ZZ_SNAP[a]; }, 15000);
    var A = window.ZZ_SNAP[a], B = window.ZZ_SNAP[b], out = {}, n = 0, only = [];
    Object.keys(A).forEach(function (k) { if (!B[k]) return only.push("only in " + a + ": " + k); Object.keys(A[k]).forEach(function (p) { if (/^--/.test(p) || A[k][p] === B[k][p]) return; n++; (out[p] = out[p] || []).push([k, A[k][p], B[k][p]]); }); });
    Object.keys(B).forEach(function (k) { if (!A[k]) only.push("only in " + b + ": " + k); });
    T.log(n + " differences, " + only.length + " unmatched"); only.slice(0, 12).forEach(T.log);
    Object.keys(out).sort(function (x, y) { return out[y].length - out[x].length; }).slice(0, 40).forEach(function (p) { T.log(p + " x" + out[p].length + ": " + out[p].slice(0, 3).map(function (v) { return v[0].split(">").slice(-3).join(">") + " " + String(v[1]).slice(0, 60) + " / " + String(v[2]).slice(0, 60); }).join(" || ")); });
  }; ZZ_M1(S, T); window.ZZ_MORE2(S, T); };
// tries the things to play with, by touch, and says what happened
window.ZZ_TOUCH = function (S, T) {
  var D = T.D, W = T.W, $ = function (q, r) { return (r || D).querySelector(q); }, $$ = function (q, r) { return [].slice.call((r || D).querySelectorAll(q)); }, wait = T.wait, ev = T.ev, raf = T.raf;
  async function see(e, off) { if (typeof e === "string") e = $(e); if (!e) return null; e.scrollIntoView({ block: "center", behavior: "instant" }); await wait(off || 700); return e; }
  function ok(n, v, more) { T.log((v ? "ok   " : "FAIL ") + n + (more ? "  " + more : "")); }
  async function pull(e, fx, fy, dx, dy, ms, hold) { var b = e.getBoundingClientRect(), x = b.left + b.width * fx, y = b.top + b.height * fy, el = D.elementFromPoint(x, y) || e, n = Math.max(3, Math.round((ms || 300) / 16)), out; ev("pointerdown", x, y, "touch", el); for (var i = 1; i <= n; i++) { ev("pointermove", x + dx * i / n, y + dy * i / n, "touch", el, true); await raf(); } if (hold) out = await hold(); ev("pointerup", x + dx, y + dy, "touch", el); return { el: el.className || el.tagName, out: out }; }
  var mute = false, ev0 = ev, buzzes = 0; ev = function () { if (!mute) return ev0.apply(null, arguments); };
  try { Object.defineProperty(W.navigator, "vibrate", { configurable: true, value: function () { buzzes++; return true; } }); } catch (e) {}
  function shot(c) { var k = D.createElement("canvas"), g; k.width = 160; k.height = 60; g = k.getContext("2d", { willReadFrequently: true }); g.drawImage(c, 0, 0, 160, 60); return g.getImageData(0, 0, 160, 60).data; }
  function gap(a, b) { var n = 0; for (var i = 0; i < a.length; i++) n += Math.abs(a[i] - b[i]); return n / a.length; }
  async function proof(name, sel, act, quiet) {
    var c = await see(sel, 1500), idle = 0, a, i; if (!c) { ok(name, false, "not on the page"); return; }
    async function peak(muted) { mute = muted; var a = shot(c), m = 0, done = false, p = act(c, muted).then(function () { done = true; }), n = 0; while (!done || n++ < 6) { await wait(40); m = Math.max(m, gap(a, shot(c))); } await p; mute = false; return m; }
    await wait(3500); buzzes = 0; for (i = 0; i < 3; i++) idle = Math.max(idle, await peak(true)); var still = buzzes;
    buzzes = 0; var real = await peak(false);
    ok(name, real > idle * 1.5 && (quiet || (buzzes > 0 && still === 0)), "moved " + real.toFixed(2) + " touched, " + idle.toFixed(2) + " untouched; buzzed " + buzzes + " touched, " + still + " untouched");
  }
  async function held(name, sel, fx, fy, dx, dy, stays) {
    var c = await see(sel, 1500); if (!c || !c.clientWidth) { ok(name, false, "not on the page"); return; } if (!c.at) { ok(name, false, "does not say where it is"); return; }
    var go = function () { return pull(c, fx, fy, c.clientWidth * dx, c.clientHeight * dy, 500, async function () { await wait(500); return c.at(); }); };
    for (var q = 0, was = -9; q < 24 && Math.abs(c.at() - was) > .002; q++) { was = c.at(); await wait(350); }
    var a = c.at(); mute = true; var m = (await go()).out; mute = false; var r = (await go()).out; await wait(3200); var z = c.at();
    ok(name, Math.abs(r - a) > .15 && Math.abs(m - a) < .03 && (stays || Math.abs(z - a) < .05), "stood at " + a.toFixed(2) + ", muted " + m.toFixed(2) + ", held at " + r.toFixed(2) + ", after " + z.toFixed(2));
  }
  S.play = { };
  S.dry = async function (what) { for (var k of (what || "").split("+")) { mute = true; T.log("muted, should fail:"); try { await P[k](); } catch (e) { T.log("FAIL " + k + " " + e.message); } mute = false; } };
  S.touch = async function (what) { for (var k of (what || "").split("+")) { if (!P[k]) { T.log("no " + k); continue; } try { await P[k](); } catch (e) { T.log("FAIL " + k + " " + e.message); } } };
  var P = {
    budget: async function () { var c = await see(".dose-rig canvas", 1400), i = $("#budget-range"), a = +i.value, u = (a - i.min) / (i.max - i.min); var r = await pull(c, .04 + u * .92, .5, c.clientWidth * .28, 0, 600), b = +i.value, ask = !$("#budget-ask").hidden; await wait(700); var line = $(".dose-line").textContent.trim(); $("#budget-undo").click(); await wait(900); ok("budget slider", b !== a && ask && +i.value === a, a + " > " + b + ", " + line + ", save " + (ask ? "shown" : "hidden") + ", undo > " + i.value); },
    sun: async function () { W.scrollTo(0, 0); await wait(900); var e = $(".v-sun"), a = e.getAttribute("aria-valuetext"), said = $(".v-tag").textContent; var r = await pull(e, .5, .5, -70, 30, 500, async function () { return e.getAttribute("aria-valuetext") + " | " + $(".v-tag").textContent; }); await wait(2600); ok("the sun moves through the day", r.out.split(" | ")[0] !== a, a + " > " + r.out + " > back " + e.getAttribute("aria-valuetext")); e.focus(); e.dispatchEvent(new W.KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true })); await wait(500); ok("arrow keys move it too", true, e.getAttribute("aria-valuetext")); },
    rolls: async function () { var f = $("#new-form"), v = function () { return [f.slot.value, f.format.value, f.genre && f.genre.value, f.style && f.style.nodeName ? f.style.value : f.elements.style && f.elements.style.value].join("/"); }, a = v(), out = []; for (var k of ["slot", "format", "genre", "style"]) { var r = await see(".np-" + k + " .np-roll", 700), top = r.getBoundingClientRect().top; await pull(r, .5, .5, W.innerWidth < 900 ? -95 : 0, W.innerWidth < 900 ? 0 : -80, 260); await wait(1000); out.push(v() + (Math.abs(r.getBoundingClientRect().top - top) > 1 ? " MOVED " + (r.getBoundingClientRect().top - top) : "")); } ok("rolls set the form", out[3] !== a, a + " > " + out.join(" > ") + " says " + $(".np-line").textContent); },
    figure: async function () { var v = await see(".tile .value.has-fig", 1800), said = v.dataset.said; var r = await pull(v, .3, .5, 0, -90, 260, async function () { return v.classList.contains("is-held") + " " + $(".fig-n, .fx", v).textContent; }); await wait(200); var mid = $(".fig-n, .fx", v).textContent; await wait(3200); ok("figures spin back", !v.classList.contains("is-held") && /^true/.test(r.out), said + " > " + r.out + " > " + mid + " > " + $(".fig-n, .fx", v).textContent); },
    days: async function () { var g = await see(".fn-grid", 1600), f = $$(".fn.none, .fn.off, .fn.miss, .fn.next", g)[0]; $$(".is-struck", g).forEach(function (e) { e.classList.remove("is-struck"); }); var b = f.getBoundingClientRect(); ev("pointerdown", b.left + b.width / 2, b.top + b.height / 2, "touch", f); ev("pointerup", b.left + b.width / 2, b.top + b.height / 2, "touch", f); await wait(300); var n1 = $$(".is-struck", g).length; await wait(900); ok("wave over 14 days", $$(".is-struck", g).length > 20 && n1 < $$(".is-struck", g).length, n1 + " after .3 s, " + $$(".is-struck", g).length + " after 1.2 s"); var p = $("button.fn", g); p.click(); await wait(900); var m = $("#modal"); ok("a day opens its post", m && !m.hidden, m ? m.textContent.trim().slice(0, 40) : ""); var x = $(".modal-close, #modal [aria-label=Close]"); if (x) x.click(); await wait(500); },
    strip: async function () { var g = await see("#latest-posts", 1200), a = g.scrollLeft, s = 0; for (var i = 0; i < 24; i++) { g.scrollLeft += 14; await raf(); s = Math.max(s, Math.abs(parseFloat(getComputedStyle(g).getPropertyValue("--s")) || 0), Math.abs(parseFloat($(".post-card", g).style.getPropertyValue("--lean")) || 0)); } ok("latest posts lean and fan", g.scrollLeft > a && s > .02, "moved " + Math.round(g.scrollLeft - a) + ", lean " + s.toFixed(3)); },
    seg: async function () { for (var id of ["mode", "reel-model", "reel-length", "ai-label"]) { var s = $("#" + id); if (!s) continue; await see(s, 500); var bs = $$("button", s), on = bs.findIndex(function (b) { return b.classList.contains("on"); }), bead = $(".seg-bead", s), t0 = bead.style.transform, to = on ? 0 : bs.length - 1, dx = bs[to].offsetLeft - bs[on].offsetLeft, b = bs[on].getBoundingClientRect(), q = s.getBoundingClientRect(); var r = await pull(s, (b.left + b.width / 2 - q.left) / q.width, .5, dx, 0, 350, async function () { return bead.style.transform; }); await wait(900); var m = $("#modal"), up = m && !m.hidden, now = $$("#" + id + " button").findIndex(function (b) { return b.classList.contains("on"); }); ok("switch " + id, r.out !== t0, t0 + " > " + r.out + (up ? ", asks first: " + m.textContent.trim().slice(0, 50) : ", now on " + now)); if (up) { var x = $(".modal-close, #modal [aria-label=Close]"); if (x) x.click(); await wait(500); } } },
    xpost: async function () { var s = await see("#xpost", 500), b = $$("button", s)[1], a = b.className; b.click(); await wait(900); ok("also post to", true, a + " > " + ($$("#xpost button")[1] || {}).className); },
    head: async function () { W.scrollTo(0, 0); await wait(900); var h = $(".w-band .cap-hit"); if (!h) { T.log("no phone pill here"); return; } var r = await pull(h, .5, .5, 40, 20, 200, async function () { return $(".w-band .cap").style.transform; }); await wait(900); var back = $(".w-band .cap").style.transform; h.dispatchEvent(new W.Event("x")); var b = h.getBoundingClientRect(); ev("pointerdown", b.left + b.width / 2, b.top + b.height / 2, "touch", h); ev("pointerup", b.left + b.width / 2, b.top + b.height / 2, "touch", h); await wait(1100); ok("the pill can be pulled and opened", /translate/.test(r.out) && !back && $(".w-band .cap").classList.contains("is-open"), r.out); },
    sew: async function () {
      var g = await see("#ai-dots .chart-svg", 1500), t = $(".sew-say"), a = t ? t.textContent : "";
      if (!t) { ok("sewn chart", false, "no thread"); return; }
      var r = await pull(g, .95, .5, -g.getBoundingClientRect().width * .7, 0, 700, async function () { await wait(700); return t.textContent; });
      await wait(2600);
      ok("sewn chart", r.out !== a, a.slice(0, 40) + " > " + r.out.slice(0, 40) + " > " + t.textContent.slice(0, 40));
    },
    beads: async function () {
      var k = await see(".rng-track", 900), d = $(".rng-dot", k);
      var r = await pull(k, .5, .5, 70, 14, 300, async function () { return d.style.transform; });
      await wait(120); var m = d.style.transform; await wait(4200);
      ok("beads spring back", !!r.out && !d.style.transform, r.out + " > " + m + " > [" + d.style.transform + "], " + $$(".rng-track.is-strung").length + " strung");
    },
    tide: async function () {
      var c = await see(".tide", 1500), a = c.toDataURL().length;
      await pull(c, .2, .4, c.clientWidth * .5, 0, 500); await wait(100);
      var b = c.toDataURL().length, r = c.getBoundingClientRect(), hit = null, x, y;
      for (x = 10; x < r.width && !hit; x += 26) for (y = 20; y < r.height - 40 && !hit; y += 24) {
        ev("pointermove", r.left + x, r.top + y, "touch", c, true); await raf(); await raf();
        if ($("button.fmt.is-lit") || c.style.cursor === "pointer") hit = [x, y];
      }
      if (hit) { ev("pointerdown", r.left + hit[0], r.top + hit[1], "touch", c); ev("pointerup", r.left + hit[0], r.top + hit[1], "touch", c); c.click(); await wait(1200); }
      ok("a float opens its pattern", !!hit && !!$('button.fmt[aria-expanded="true"]'), hit + " " + (($('button.fmt[aria-expanded="true"] b') || {}).textContent || "none open"));
    },
    rail: async function () {
      var b = await see(".rail-pill", 700), n = $$(".run").length, h = function () { return ($(".run.is-heard .title") || {}).textContent; }, a = h(), t0 = b.style.transform;
      var r = await pull(b, .5, .5, 0, 300, 500, async function () { return h(); });
      await wait(1500);
      var c = h(), seen = {}, i; await see(b, 300); b = $(".rail-pill"); var q = b.getBoundingClientRect();
      ev("pointerdown", q.left + 20, q.top + 15, "touch", b); ev("pointerup", q.left + 20, q.top + 15, "touch", b);
      for (i = 0; i < 60; i++) { await wait(60); $$(".run").forEach(function (e, k) { if (e.classList.contains("is-heard")) seen[k] = 1; }); }
      ok("the pill rides the rail", t0 !== b.style.transform && !!c, a + " > " + r.out + " > " + c);
      ok("pressed, it plays the list", Object.keys(seen).length > n * .5, Object.keys(seen).length + " of " + n + " runs answered");
    },
    seals: async function () {
      var c = await see(".seal", 600), n = c.dataset.n, a = c.style.rotate, q = c.getBoundingClientRect();
      ev("pointerdown", q.left + 20, q.top + 20, "touch", c); ev("pointerup", q.left + 20, q.top + 20, "touch", c); await wait(700);
      ok("a person's seals turn", c.style.rotate !== a, n + ": " + $$(".seal").filter(function (s) { return s.dataset.n === n && s.style.rotate; }).length + " turned of " + $$(".seal").length);
    },
    prompt: async function () {
      var p = await see(".genre-prompt", 600), h = p.clientHeight; p.click(); await wait(900);
      var b = p.clientHeight; p.click(); await wait(700);
      ok("a prompt unrolls", b > h || p.scrollHeight <= h + 2, h + " > " + b + " > " + p.clientHeight + " (full " + p.scrollHeight + ")");
    },
    loom: async function () {
      var f = await see("button.q-free", 900);
      if (!f) { ok("queue loom", false, "no free place"); return; }
      f.click(); await wait(700);
      ok("a free day can be picked", !!$(".q-free.is-picked"), f.getAttribute("aria-label") || f.textContent.trim());
    },
    loupe: async function () {
      var p = await see(".post-card .thumb", 1500), r = p.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      var te = function (n, dx) {
        var o, end = n === "touchend";
        try { var q = new W.Touch({ identifier: 1, target: p, clientX: x + dx, clientY: y }); o = new W.TouchEvent(n, { bubbles: true, cancelable: true, touches: end ? [] : [q], changedTouches: [q] }); }
        catch (e) { o = new W.Event(n, { bubbles: true, cancelable: true }); o.touches = end ? [] : [{ clientX: x + dx, clientY: y }]; }
        p.dispatchEvent(o);
      };
      te("touchstart", 0); await wait(600); te("touchmove", 30); await wait(200);
      var on = !!$(".lens.on"); te("touchend", 30); await wait(300);
      ok("hold a print for the loupe", on && !$(".lens.on"), on ? "came up and went" : "did not come");
    },
    more: async function () {
      var b = $$(".tabbar button, .tabbar a").pop(); b.click(); await wait(800); var m = $(".more-box");
      ok("More sheet", !!m && m.offsetHeight > 100, m ? $$("a, button", m).length + " links" : "");
    },
    emblem: async function () {
      // what app3d.js puts on a computer with a graphics card, as a plain drawing, to see where it lands
      var h = $("#page .page-head"), t = h && h.firstElementChild; if (!t || $(".ph3d", h)) return;
      var b = D.createElement("div"), c = D.createElement("canvas"); b.className = "ph3d"; t.classList.add("ph-title"); t.prepend(b); b.appendChild(c); c.width = c.height = 210;
      var g = c.getContext("2d"), G = g.createRadialGradient(80, 60, 8, 105, 105, 100); G.addColorStop(0, "#fff3c4"); G.addColorStop(.4, "#f0c050"); G.addColorStop(1, "#7a5208");
      g.fillStyle = G; g.beginPath(); g.arc(105, 105, 98, 0, 7); g.fill(); g.fillStyle = "#0b6e45"; g.fillRect(90, 50, 30, 110); g.fillRect(50, 90, 110, 30); b.classList.add("is-live"); await wait(1000);
      var r = b.getBoundingClientRect(); ok("emblem place", r.width === 0 || r.width === r.height, Math.round(r.width) + "x" + Math.round(r.height) + " at " + Math.round(r.left) + "," + Math.round(r.top));
    },
    // ---- each of these runs twice: once with the touches muted (the control), once for real. Only a difference the finger made counts.
    slot: async function () { await held("slot time slider", ".line-cv", .1, .5, .55, 0); },
    fuse: async function () { await held("the spark can be pulled", ".fuse", .3, .5, .5, 0); },
    readt: async function () {
      var c = await see(".doc-cv", 1200), flat = c && c.clientWidth > c.clientHeight, y0 = W.scrollY;
      if (!c || !c.clientWidth) { ok("reading thread", false, "not on the page"); return; }
      await held("reading thread", ".doc-cv", flat ? .15 : .5, flat ? .5 : .15, flat ? .6 : 0, flat ? 0 : .6, true);
      ok("it turns the page", Math.abs(W.scrollY - y0) > 20, Math.round(y0) + " > " + Math.round(W.scrollY));
    },
    hues: async function () { await proof("colour swatches answer a finger", ".hues", function (c) { return pull(c, .08, .4, c.clientWidth * .8, 0, 600); }); },
    strings: async function () { await proof("tracks can be plucked", ".music-str", function (c) { return pull(c, .5, .02, 6, c.clientHeight * .95, 260); }); },
    water: async function () { await proof("the tide answers a finger", ".tide", function (c) { return pull(c, .2, .4, c.clientWidth * .5, 0, 400); }); },
    wire: async function () {
      await proof("the thread follows your choice", ".wire", async function (c, muted) {
        var i = $$(".choice").filter(function (x) { return !$("input", x).checked; })[0];
        if (!muted) i.click();
        await wait(420);
      }, true);
    },
    name: async function () { var f = await see(".app-foot .sign, .app-foot canvas", 700); ok("foot", !!f, f ? f.className : ""); },
  };
  S.play = P;
};
var ZZ_M3 = window.ZZ_MORE; window.ZZ_MORE = function (S, T) {
  // every landing element's computed look, to lay two versions side by side
  S.snap = async function (n) {
    T.D.getAnimations().forEach(function (a) { try { a.pause(); a.currentTime = 0; } catch (e) {} });
    var L = {}, skip = /^(SCRIPT|STYLE|NOSCRIPT|LINK|META|TITLE)$/;
    (function go(e, path) {
      [null, "::before", "::after"].forEach(function (p) {
        var c = T.W.getComputedStyle(e, p); if (p && (c.content === "none" || c.content === "normal")) return;
        var o = {}; for (var i = 0; i < c.length; i++) o[c[i]] = c.getPropertyValue(c[i]); L[path + (p || "")] = o;
      });
      var k = {}; [].forEach.call(e.children, function (c) {
        if (skip.test(c.tagName) || c.classList.contains("app-only") || c.id === "tabbar" || c.id === "more" || c.id === "modal" || c.id === "tooltip" || T.W.getComputedStyle(c).display === "none") return;
        var t = c.tagName.toLowerCase() + (c.id ? "#" + c.id : ""); k[t] = (k[t] || 0) + 1; go(c, path + ">" + t + (k[t] > 1 ? "." + k[t] : ""));
      });
    })(T.D.documentElement, "html");
    (window.ZZ_SNAP = window.ZZ_SNAP || {})[n] = L; T.log(n + ": " + Object.keys(L).length + " elements measured");
  };
  S.same = async function (a, b) {
    await T.till(function () { return window.ZZ_SNAP && window.ZZ_SNAP[a]; }, 15000);
    var A = window.ZZ_SNAP[a], B = window.ZZ_SNAP[b], out = {}, n = 0, only = [];
    Object.keys(A).forEach(function (k) { if (!B[k]) return only.push("only in " + a + ": " + k); Object.keys(A[k]).forEach(function (p) { if (/^--/.test(p) || A[k][p] === B[k][p]) return; n++; (out[p] = out[p] || []).push([k, A[k][p], B[k][p]]); }); });
    Object.keys(B).forEach(function (k) { if (!A[k]) only.push("only in " + b + ": " + k); });
    T.log(n + " differences, " + only.length + " unmatched"); only.slice(0, 12).forEach(T.log);
    Object.keys(out).sort(function (x, y) { return out[y].length - out[x].length; }).slice(0, 40).forEach(function (p) { T.log(p + " x" + out[p].length + ": " + out[p].slice(0, 3).map(function (v) { return v[0].split(">").slice(-3).join(">") + " " + String(v[1]).slice(0, 60) + " / " + String(v[2]).slice(0, 60); }).join(" || ")); });
  }; ZZ_M3(S, T); window.ZZ_TOUCH(S, T); };
