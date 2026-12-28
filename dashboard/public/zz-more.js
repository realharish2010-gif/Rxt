// TEMPORARY: extra steps for the test page
window.ZZ_MORE = function (S, T) {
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
var ZZ_M1 = window.ZZ_MORE; window.ZZ_MORE = function (S, T) { ZZ_M1(S, T); window.ZZ_MORE2(S, T); };
// tries the things to play with, by touch, and says what happened
window.ZZ_TOUCH = function (S, T) {
  var D = T.D, W = T.W, $ = function (q, r) { return (r || D).querySelector(q); }, $$ = function (q, r) { return [].slice.call((r || D).querySelectorAll(q)); }, wait = T.wait, ev = T.ev, raf = T.raf;
  async function see(e, off) { if (typeof e === "string") e = $(e); if (!e) return null; e.scrollIntoView({ block: "center", behavior: "instant" }); await wait(off || 700); return e; }
  function ok(n, v, more) { T.log((v ? "ok   " : "FAIL ") + n + (more ? "  " + more : "")); }
  async function pull(e, fx, fy, dx, dy, ms, hold) { var b = e.getBoundingClientRect(), x = b.left + b.width * fx, y = b.top + b.height * fy, el = D.elementFromPoint(x, y) || e, n = Math.max(3, Math.round((ms || 300) / 16)), out; ev("pointerdown", x, y, "touch", el); for (var i = 1; i <= n; i++) { ev("pointermove", x + dx * i / n, y + dy * i / n, "touch", el, true); await raf(); } if (hold) out = await hold(); ev("pointerup", x + dx, y + dy, "touch", el); return { el: el.className || el.tagName, out: out }; }
  S.play = { };
  S.touch = async function (what) { for (var k of (what || "").split("+")) { if (!P[k]) { T.log("no " + k); continue; } try { await P[k](); } catch (e) { T.log("FAIL " + k + " " + e.message); } } };
  var P = {
    slot: async function () { var c = await see(".line-cv", 1200), t = $(".line-t"), a = t ? t.textContent : "", sw = ""; var r = await pull(c, .06, .5, c.clientWidth * .5, 0, 500, async function () { await wait(200); return (t ? t.textContent : "") + " / " + ($(".line-say") || {}).textContent; }); await wait(2600); ok("slot time slider", !t || r.out.split(" /")[0] !== a, a + " > " + r.out + " > " + (t ? t.textContent : "") + " on " + r.el); },
    budget: async function () { var c = await see(".dose-rig canvas", 1400), i = $("#budget-range"), a = +i.value, u = (a - i.min) / (i.max - i.min); var r = await pull(c, .04 + u * .92, .5, c.clientWidth * .28, 0, 600), b = +i.value, ask = !$("#budget-ask").hidden; await wait(700); var line = $(".dose-line").textContent.trim(); $("#budget-undo").click(); await wait(900); ok("budget slider", b !== a && ask && +i.value === a, a + " > " + b + ", " + line + ", save " + (ask ? "shown" : "hidden") + ", undo > " + i.value); },
    figure: async function () { var v = await see(".tile .value.has-fig", 1800), said = v.dataset.said; var r = await pull(v, .3, .5, 0, -90, 260, async function () { return v.classList.contains("is-held") + " " + $(".fx", v).textContent; }); await wait(200); var mid = $(".fx", v).textContent; await wait(3200); ok("figures spin back", !v.classList.contains("is-held") && /^true/.test(r.out), said + " > " + r.out + " > " + mid + " > " + $(".fx", v).textContent); },
    days: async function () { var g = await see(".fn-grid", 1600), f = $$(".fn.none, .fn.off, .fn.miss, .fn.next", g)[0]; $$(".is-struck", g).forEach(function (e) { e.classList.remove("is-struck"); }); var b = f.getBoundingClientRect(); ev("pointerdown", b.left + b.width / 2, b.top + b.height / 2, "touch", f); ev("pointerup", b.left + b.width / 2, b.top + b.height / 2, "touch", f); await wait(300); var n1 = $$(".is-struck", g).length; await wait(900); ok("wave over 14 days", $$(".is-struck", g).length > 20 && n1 < $$(".is-struck", g).length, n1 + " after .3 s, " + $$(".is-struck", g).length + " after 1.2 s"); var p = $("button.fn", g); p.click(); await wait(900); var m = $("#modal"); ok("a day opens its post", m && !m.hidden, m ? m.textContent.trim().slice(0, 40) : ""); var x = $(".modal-close, #modal [aria-label=Close]"); if (x) x.click(); await wait(500); },
    strip: async function () { var g = await see("#latest-posts", 1200), a = g.scrollLeft, s = 0; for (var i = 0; i < 24; i++) { g.scrollLeft += 14; await raf(); s = Math.max(s, Math.abs(parseFloat(getComputedStyle(g).getPropertyValue("--s")) || 0)); } ok("latest posts lean and fan", g.scrollLeft > a && s > .02, "moved " + Math.round(g.scrollLeft - a) + ", lean " + s.toFixed(3)); },
    seg: async function () { for (var id of ["mode", "reel-model", "reel-length", "ai-label"]) { var s = $("#" + id); if (!s) continue; await see(s, 500); var bs = $$("button", s), on = bs.findIndex(function (b) { return b.classList.contains("on"); }), bead = $(".seg-bead", s), t0 = bead.style.transform, to = on ? 0 : bs.length - 1, dx = bs[to].offsetLeft - bs[on].offsetLeft, b = bs[on].getBoundingClientRect(), q = s.getBoundingClientRect(); var r = await pull(s, (b.left + b.width / 2 - q.left) / q.width, .5, dx, 0, 350, async function () { return bead.style.transform; }); await wait(900); var m = $("#modal"), up = m && !m.hidden, now = $$("#" + id + " button").findIndex(function (b) { return b.classList.contains("on"); }); ok("switch " + id, r.out !== t0, t0 + " > " + r.out + (up ? ", asks first: " + m.textContent.trim().slice(0, 50) : ", now on " + now)); if (up) { var x = $(".modal-close, #modal [aria-label=Close]"); if (x) x.click(); await wait(500); } } },
    xpost: async function () { var s = await see("#xpost", 500), b = $$("button", s)[1], a = b.className; b.click(); await wait(900); ok("also post to", true, a + " > " + ($$("#xpost button")[1] || {}).className); },
    head: async function () { W.scrollTo(0, 0); await wait(900); var h = $(".w-band .cap-hit"); if (!h) { T.log("no phone pill here"); return; } var r = await pull(h, .5, .5, 40, 20, 200, async function () { return $(".w-band .cap").style.transform; }); await wait(900); var back = $(".w-band .cap").style.transform; h.dispatchEvent(new W.Event("x")); var b = h.getBoundingClientRect(); ev("pointerdown", b.left + b.width / 2, b.top + b.height / 2, "touch", h); ev("pointerup", b.left + b.width / 2, b.top + b.height / 2, "touch", h); await wait(1100); ok("the pill can be pulled and opened", /translate/.test(r.out) && !back && $(".w-band .cap").classList.contains("is-open"), r.out); },
    name: async function () { var f = await see(".app-foot .sign, .app-foot canvas", 700); ok("foot", !!f, f ? f.className : ""); },
  };
  S.play = P;
};
var ZZ_M3 = window.ZZ_MORE; window.ZZ_MORE = function (S, T) { ZZ_M3(S, T); window.ZZ_TOUCH(S, T); };
