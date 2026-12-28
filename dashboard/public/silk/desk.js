/* desk.js: everything that moves on the signed-in pages. app.js draws every page and owns every number, button and form; this file
   dresses what is already there and hands presses on to the page's own controls, so each page works the same without it. All it adds
   is hidden from screen readers. People who ask for less motion get the pages still.
   Order: 1 one clock, 2 the ground (world.js, heads.js), 3 the header, 4 changing page, 5 the masthead, 6 headings and figures,
   7 switches, 8 the toys of each page, 9 the hand (pointer, coins), 10 the foot, 11 looking again after every redraw. */
(function () {
  "use strict";
  var F = window.rxtFeel, K = window.RXTKit, T = window.RXTThreads, HD = window.RXTHeads, doc = document, root = doc.documentElement, body = doc.body, page = doc.getElementById("page"); if (!F || !K || !T || !HD || !page) return;
  var $ = F.$, $$ = F.$$, still = F.still, fine = F.fine, clamp = F.clamp, lerp = F.lerp, smooth = F.smooth, ease = F.ease, drag = F.drag, tick = F.tick, pluck = F.pluck, buzz = F.buzz;
  var header = $(".header"), W = window.innerWidth, H = window.innerHeight, Y = window.scrollY, V = 0, mouse = { x: W * .7, y: 300, on: false }, route = "overview", hasIO = "IntersectionObserver" in window;
  var inApp = function () { return body.classList.contains("app"); }, light = function () { return root.getAttribute("data-desk") === "light"; }, fresh = function () { return page.classList.contains("enter"); };
  function make(tag, cls, html) { var e = doc.createElement(tag); e.className = cls; e.setAttribute("aria-hidden", "true"); if (html) e.innerHTML = html; return e; }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function own(a) { var t = ""; for (var c = a.firstChild; c; c = c.nextSibling) if (c.nodeType === 3) t += c.textContent; return clean(t); }
  function safe(f) { try { return f(); } catch (e) { if (window.console) console.warn("desk:", e); } }
  function once(el, f, at) { if (!hasIO) { f(); return; } new IntersectionObserver(function (es, o) { if (es[0].isIntersecting) { o.disconnect(); f(); } }, { threshold: at || .35 }).observe(el); }

  /* ================================================================ 1. one clock; it sleeps when nothing moves */
  var jobs = [], on = false, before = 0, until = 0;
  function wake(ms) { until = Math.max(until, performance.now() + (ms || 900)); if (!on) { on = true; before = performance.now(); requestAnimationFrame(frame); } }
  function frame() {
    var t = performance.now(), dt = clamp((t - before) / 1000, .001, .05), busy = false; before = t;
    if (inApp() && !doc.hidden) jobs = jobs.filter(function (j) { if (j.el && !j.el.isConnected) return false; try { busy = j(t, dt) || busy; } catch (e) { if (window.console) console.warn("desk:", e); return false; } return true; });
    if (busy || t < until) requestAnimationFrame(frame); else on = false;
  }
  function job(f, el) { f.el = el; jobs.push(f); wake(); }

  /* ================================================================ 2. the ground: the page's title in glass on its own length of silk */
  var band = make("div", "w-band app-only", '<picture class="w-pic"><img alt="" decoding="async"></picture><div class="ph-hands"><i class="ph-hand ph-hand--l"></i><i class="ph-hand ph-hand--r"></i></div>'), pic = $("img", band), shown = "", world = null, turned = -1e9, hop = false, parts = { up: false, foot: false }, calm = [], opts;
  $("#world").insertAdjacentElement("afterend", band);
  function tall() { return band.offsetHeight || 540; }
  function picture() { if (!inApp()) return; var src = HD.still(route, HD.narrow(W, tall()), light()); if (src === shown) return; shown = src; pic.classList.add("is-new"); var im = new Image(); im.onload = function () { if (shown !== src) return; pic.src = src; requestAnimationFrame(function () { pic.classList.remove("is-new"); }); }; im.src = src; }
  function hands() { var p = HD.pill(route, W, tall()); band.style.setProperty("--hx", p.x.toFixed(0) + "px"); band.style.setProperty("--hy", p.y.toFixed(0) + "px"); var h = $(".ph-hands", band), n = h.cloneNode(true); h.replaceWith(n); }
  function flow(w, h, t, dt) {
    var y = window.scrollY, now = performance.now(), since = (now - turned) / 1000, ft = foot.offsetTop || 1e5, fh = foot.offsetHeight || 300, thin = w < 700, f = HD.flow(route, { w: w, h: h, Y: y, t: still() ? 0 : now / 1000, band: tall(), foot: ft, lampFoot: [w * (thin ? .76 : .80), ft + fh - (thin ? 150 : 168), thin ? 46 : 74], alarm: alarm(), play: playing(), day: light() });
    /* the page is changing: a full length of silk is drawn up past you, and its hem comes to rest under the new title */
    if (since < 0) { f.rib[1] = -5.2; f.jump = true; f.pill[2] = 0; } else if (since < 1.5) { f.rate = 2.6 + since * 1.6; f.hold = 3.4; if (since < .55) f.pill[2] = 0; f.wind = .85 * Math.sin(clamp(since / 1.3, 0, 1) * Math.PI); }
    else { if (f.up !== parts.up || f.foot !== parts.foot) f.jump = f.idle; f.rate = 9; f.hold = 14; f.wind = clamp(V / 2600, -1, 1); }
    parts.up = f.up; parts.foot = f.foot; f.text = y < tall() * 1.1 && HD.has(route) ? route : null; f.ty = -y; f.day = light() ? 1 : 0; f.warm = alarm() ? .9 : mood() === "spent" ? .8 : 0; f.calm = [];
    calm.forEach(function (c) { if (c[1] - y < h && c[1] + c[3] > y) f.calm.push((c[0] + c[2] / 2 - w / 2) / h * 2, 1 - (c[1] + c[3] / 2 - y) / h * 2, c[2] / h, c[3] / h); }); return f;
  }
  function alarm() { return route === "alerts" && !!$(".alert-card", page); }
  function mood() { var b = route === "overview" && $("#budget", page); if (!b) return ""; var r = b.getBoundingClientRect(); return r.top < H * .7 && r.bottom > H * .3 ? b.dataset.state : ""; }
  opts = { flow: flow, texts: {} }; HD.names.forEach(function (n) { opts.texts[n] = function (w) { return HD.lines(n, w, tall()); }; });
  function ground() { if (!inApp() || !window.RXTWorld || document.documentElement.classList.contains("lite")) return; if (window.rxtGround) { world = window.rxtGround; if (world.use) world.use(opts); } else world = window.rxtGround = window.RXTWorld($("#world"), opts); }
  /* on a phone nothing is drawn live: the same silk, title and lines lie in the page as sharp recorded loops (reel.js). The masthead
     has its own; below it two lengths of engraving follow each other down the page, there and back, however long the page is */
  var lite = root.classList.contains("lite") && !!window.RXTReel, runs = null, cap = null, long_ = null;
  function lay() {
    if (!lite || !inApp()) return; var ok = W <= 700; root.classList.toggle("strip-on", ok); if (!runs) { long_ = make("div", "w-strip app-only"); band.insertAdjacentElement("beforebegin", long_); runs = window.RXTReel.run(long_, RV); cap = window.RXTReel.cap(band, { ver: RV, drag: drag, tap: function (o) { pluck(o ? 294 : 196, .5); buzz(o ? [10, 40, 16] : 12); } }); }
    if (!ok) { runs.set([]); return; } var k = W / 390, d = light() ? "d" : "", E = Math.round(620 * k), end = Math.max(H, foot ? foot.offsetTop + foot.offsetHeight : 0), o = [{ src: "/silk/reel/app/" + route + d + "-0", top: 0, h: E + 1 }], b = "/silk/reel/app/b" + (HD.side(route) > 0 ? "r" : "l") + d + "-", seq = [[0, 0], [1, 0], [1, 1], [0, 1]];
    for (var y = E, i = 0; y < end; y += E, i++) { var q = seq[i % 4]; o.push({ src: b + q[0], top: y, h: E + 1, flip: q[1] }); } long_.style.height = end + "px"; runs.set(o);
    var p = HD.pill(route, W, 560 * k), at = where(p, k); cap.set("/silk/reel/app/p-" + route + "-", 14, at[0] - 195 * k, at[1] - 192 * k, p.a, at[2]);
  }
  /* the pill never lies on a word: it rests between the title and the text under it, or beside the lowest button when they are close */
  function where(p, k) {
    var L = HD.lines(route, W, 560 * k), end = L[L.length - 1].y, top = 1e5, low = null;
    $$(".page-head p, .page-head .ph-hello, .page-head .btn, .page-head button", page).forEach(function (e) { var r = e.getBoundingClientRect(); if (!r.width) return; var t = r.top + window.scrollY; top = Math.min(top, t); if (e.matches(".btn, button")) { if (!low) low = [r.right, t, r.bottom + window.scrollY]; else { low[0] = Math.max(low[0], r.right); low[1] = Math.min(low[1], t); low[2] = Math.max(low[2], r.bottom + window.scrollY); } } });
    var gap = top - end; if (gap >= 78 || !low) return [clamp(p.x, 80 * k, W - 80 * k), end + gap / 2 + 4, clamp(gap / (116 * k), .7, 1)]; return [Math.max((low[0] + W) / 2, low[0] + 78 * k), (low[1] + low[2]) / 2, clamp((W - low[0]) / (150 * k), .7, 1)];
  }
  var RV = "?2"; if (lite && "ResizeObserver" in window) { var lt = 0, lo = new ResizeObserver(function () { clearTimeout(lt); lt = setTimeout(lay, 60); }); lo.observe(page); }
  function rest() { calm = $$(".page-head p, .ph-hello", page).map(function (e) { var r = e.getBoundingClientRect(); return [r.left - 20, r.top + window.scrollY - 14, r.width + 40, r.height + 28]; }).slice(0, 3); }
  var ys = Y, yt = 0; job(function (t, dt) { var y = window.scrollY; V = lerp(V, (y - ys) / Math.max(.008, dt), 1 - Math.exp(-14 * dt)); ys = y; Y = y; return Math.abs(V) > 8; });

  /* ================================================================ 3. the header: a clock, tabs, day and night */
  var logo = $(".logo", header), clock = make("div", "rail-clock", '<b class="rc-time"><span class="rc-d"></span><span class="rc-d"></span><span class="rc-c">:</span><span class="rc-d"></span><span class="rc-d"></span><span class="rc-s"></span></b><span class="rc-sub"><span></span><b>Desk open</b></span>'), digits = $$(".rc-d", clock), fmt = null, IST = { m: 0 }; logo.insertAdjacentElement("afterend", clock);
  try { fmt = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit", weekday: "short", day: "numeric", month: "short", hour12: false }); } catch (e) {}
  function time() {
    var p = {}; if (fmt) fmt.formatToParts(new Date()).forEach(function (q) { p[q.type] = q.value; }); else { var d = new Date(); p = { hour: ("0" + d.getHours()).slice(-2), minute: ("0" + d.getMinutes()).slice(-2), second: ("0" + d.getSeconds()).slice(-2), weekday: "", day: d.getDate(), month: "" }; } IST.m = (+p.hour % 24) * 60 + +p.minute;
    if (!inApp() || doc.hidden || W < 901) return; (p.hour + p.minute).replace(/\D/g, "").split("").slice(0, 4).forEach(function (c, i) { var e = digits[i]; if (e.textContent === c) return; e.textContent = c; if (still()) return; e.classList.remove("flip"); void e.offsetWidth; e.classList.add("flip"); }); $(".rc-s", clock).textContent = p.second; $(".rc-sub", clock).firstChild.textContent = "IST, " + [p.weekday, p.day, p.month].join(" ").trim();
  }
  time(); setInterval(time, 1000);
  /* letters roll over to the right ones when you point at a tab */
  var GLYPHS = "RXTSILKGOLDPAY%&=+01"; $$("#site-nav a").forEach(function (a) { a.addEventListener("mouseenter", function () { if (a.classList.contains("active") || a._r || still() || W < 901) return; var n = a.firstChild; while (n && !(n.nodeType === 3 && n.textContent.trim())) n = n.nextSibling; if (!n) return; var s = n.textContent, i = 0; a._r = true; (function step() { n.textContent = s.split("").map(function (c, j) { return c === " " || j < i / 12 * s.length ? c : GLYPHS[Math.random() * GLYPHS.length | 0]; }).join(""); if (++i <= 12) requestAnimationFrame(step); else { n.textContent = s; a._r = false; } })(); }); });
  /* one mark that rolls to the page you are on */
  function slider(nav, cls, sel, put) {
    if (!nav) return; var ink = make("span", cls), first = true; nav.insertBefore(ink, nav.firstChild); function move() { var a = $(sel, nav); if (!a || !a.offsetWidth || !inApp()) { ink.style.opacity = "0"; return; } if (first || still()) ink.style.transition = "none"; put(ink, a); ink.style.opacity = "1"; if (first || still()) { void ink.offsetWidth; ink.style.transition = ""; } first = false; }
    new MutationObserver(move).observe(nav, { attributes: true, subtree: true, attributeFilter: ["class"] }); window.addEventListener("resize", function () { first = true; move(); }); K.ready.then(function () { first = true; move(); }); return move;
  }
  var inkA = slider($("#site-nav"), "nav-ink", "a.active", function (i, a) { i.style.width = a.offsetWidth - 14 + "px"; i.style.transform = "translateX(" + (a.offsetLeft + 7) + "px)"; }), inkB = slider($(".tabbar"), "tab-ink", "a.active:not(.tab-new), button.active", function (i, a) { i.style.width = a.offsetWidth - 8 + "px"; i.style.transform = "translateX(" + (a.offsetLeft + 4) + "px)"; });
  $(".tabbar").addEventListener("click", function (e) { var t = e.target.closest("a, button"); if (!t || still()) return; t.classList.remove("tap"); void t.offsetWidth; t.classList.add("tap"); buzz(6); });
  function showTab() { var n = $("#site-nav"), a = $("a.active", n); if (!a || n.scrollWidth <= n.clientWidth + 1) return; n.scrollTo({ left: Math.max(0, a.offsetLeft - (n.clientWidth - a.offsetWidth) / 2), behavior: still() ? "auto" : "smooth" }); }
  window.addEventListener("load", showTab);
  /* night or daylight; the choice stays in this browser and loader.js applies it before the page paints */
  (function () {
    var end = $(".header-end", header); if (!end) return; var b = doc.createElement("button"); b.type = "button"; b.className = "desk-mode app-only"; b.innerHTML = '<i aria-hidden="true"></i><span class="sr-only"></span>'; end.insertBefore(b, $("#me", end));
    function name() { var s = light() ? "Switch to dark mode" : "Switch to light mode"; b.setAttribute("aria-label", s); b.title = s; b.setAttribute("aria-pressed", String(light())); b.lastChild.textContent = s; } name();
    b.addEventListener("click", function () { var to = !light(); root.classList.add("desk-switching"); if (to) root.setAttribute("data-desk", "light"); else root.removeAttribute("data-desk"); try { localStorage.setItem("rxt-desk-theme", to ? "light" : "dark"); } catch (e) {} name(); picture(); lay(); pluck(to ? 294 : 196, .6); if (world && world.live) { world.wake(); var r = b.getBoundingClientRect(); world.ripple(world.xy(r.left + r.width / 2, r.top + r.height / 2), 1.6); } $$("canvas", page).forEach(function (c) { if (c.wake) c.wake(); }); clearTimeout(b._t); b._t = setTimeout(function () { root.classList.remove("desk-switching"); }, 600); });
    window.rxtFlipMode = function () { b.click(); };   // the search box offers it too
  })();

  /* ================================================================ 4. changing page: silk is drawn up past you, with the next page's name */
  var shutter = make("div", "shutter", [0, 1, 2, 3, 4, 5, 6].map(function (n) { return '<i style="--n:' + n + '"></i>'; }).join("") + "<b></b>"); body.appendChild(shutter);
  function named(hash) { var n = hash.replace(/^#\/?/, "").split(/[/?]/)[0] || "overview"; return HD.has(n) ? n : "overview"; }
  function label(n) { var a = $('#site-nav a[data-page="' + n + '"]'); return a ? own(a) : n; }
  function setRoute(n) { route = n; if (inApp()) body.setAttribute("data-route", n); else body.removeAttribute("data-route"); picture(); hands(); lay(); }
  window.addEventListener("hashchange", function () {
    var n = named(location.hash); if (n === route) { setTimeout(showTab, 60); return; } letGo(); if (!inApp()) { setRoute(n); return; } if (still()) { setRoute(n); setTimeout(showTab, 60); return; }
    shutter.lastChild.textContent = label(n); shutter.classList.remove("go"); void shutter.offsetWidth; shutter.classList.add("go"); clearTimeout(shutter._t); shutter._t = setTimeout(function () { shutter.classList.remove("go"); }, 1150);
    if (world && world.live) { body.classList.add("is-turning"); setTimeout(function () { body.classList.remove("is-turning"); }, 430); world.wake(); } turned = performance.now() + 60; setRoute(n); pluck(110, .5); setTimeout(showTab, 60); wake(1600);
  });

  /* ================================================================ 5. the masthead: hello, a tape of the page's own numbers, its name in thread, the seal */
  var SAY = {
    overview: ["Three posts a day", "Morning, midday, evening", "Every post measured after 3 days", "You approve, the bot posts"], "new": ["Pick a slot", "Pick a format", "Claude makes it", "You give the final yes"], queue: ["Your own Reels", "Your own photos", "Your own carousels", "Posted on the day you pick"], slots: ["Morning", "Midday", "Evening", "At least 150 minutes apart"],
    genres: ["Every genre is a prompt", "A brand-new Reel every time", "Story, not look"], music: ["Your tracks", "The strongest part", "Softly under the voice"], styles: ["How a Reel looks", "Blender", "Web 3D", "One default, many looks"], posts: ["Every slide", "Every caption", "Every number"], analytics: ["Shares ×5", "Saves ×3", "Comments ×2", "Reach ×1", "Likes ×1"], learning: ["Leaning in", "Easing off", "Testing next"],
    trends: ["How hits work", "Any niche", "Watched, not guessed"], runs: ["Content calendar", "Health check", "Every step on GitHub"], alerts: ["Flagged by the bot", "Fixed by the team"], reports: ["The Monday recap", "What is working", "What to try next"], audit: ["Who did what", "And when", "Every action logged by name"]
  };
  function numbers() { var o = []; $$(".tiles > .tile", page).forEach(function (t) { if (o.length > 6) return; var l = $(".label", t), v = $(".value", t), a = l && clean(l.textContent), b = v && clean(v.dataset.said || v.textContent); if (a && b && b.length <= 24 && !/^[\u2014\u2013-]+$/.test(b)) o.push('<span class="tk-l">' + esc(a) + '</span><span class="tk-v">' + esc(b) + "</span>"); }); return o.length > 1 ? o : (SAY[route] || SAY.overview).map(function (x) { return '<span class="tk-v">' + esc(x) + "</span>"; }); }
  function hello() { var h = Math.floor(IST.m / 60), n = $(".me .name"), who = n ? clean(n.textContent).split(/[\s@.]/)[0] : ""; return (h < 5 ? "Burning the midnight oil" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening") + (who ? ", " + who : ""); }
  var away = hasIO ? new IntersectionObserver(function (es) { es.forEach(function (e) { e.target.classList.toggle("is-away", !e.isIntersecting); }); }, { rootMargin: "260px 0px" }) : null;
  function masthead() {
    var h = $(":scope > .page-head", page); if (!h) { rest(); return; } if (!h._io && away) { h._io = 1; away.observe(h); }
    if (!$(":scope > .ph-marquee", h)) { var row = ""; for (var i = 0; i < 6; i++) row += esc(label(route)) + " &nbsp; "; h.appendChild(make("div", "ph-marquee", "<span>" + row + row + "</span>")); }
    var items = numbers(), key = items.join("|"), tk = $(":scope > .ph-ticker", h); if (!tk || tk.getAttribute("data-key") !== key) { if (tk) tk.remove(); tk = make("div", "ph-ticker"); tk.setAttribute("data-key", key); var dot = '<i class="tk-dot"></i>', run = '<span class="tk-item">' + items.join("</span>" + dot + '<span class="tk-item">') + "</span>" + dot, line = run; while (line.length < 1800) line += run; tk.innerHTML = '<div class="tk-track"><div class="tk-half">' + line + '</div><div class="tk-half">' + line + "</div></div>"; tk.firstChild.style.animationDelay = "-" + ((Date.now() / 1000) % 55).toFixed(2) + "s"; h.appendChild(tk); throwable(tk, tk.firstChild); }
    if (route !== "overview" && !$(":scope > .ph-seal", h)) h.appendChild(make("span", "ph-seal", '<svg viewBox="0 0 120 120"><defs><path id="ph-seal-path" d="M60 60 m-46 0 a46 46 0 1 1 92 0 a46 46 0 1 1 -92 0"/></defs><text><textPath href="#ph-seal-path" textLength="288">RXT FINANCIAL HEALTH CLINIC · MARKETING DESK · </textPath></text></svg><b>Rx</b>'));
    var a = $(":scope > div:first-child", h); if (route === "overview" && a && !$(".ph-hello", a)) a.insertBefore(make("span", "ph-hello", esc(hello())), a.firstChild); rest();
  }
  /* rows of words that can be thrown: the tape and the foot */
  function throwable(box, track) {
    var me = { live: false, x: 0, v: 0, held: false }; if (box._t) return; box._t = me; function put() { track.style.transform = "translate3d(" + me.x.toFixed(1) + "px,0,0)"; }
    drag(box, { start: function () { if (!me.live) { me.x = new DOMMatrixReadOnly(getComputedStyle(track).transform).m41; me.half = track.scrollWidth / 2; me.live = true; track.style.animation = "none"; } me.held = true; me.v = 0; box.classList.add("is-held"); put(); wake(); }, move: function (s) { me.x += s.dx; me.v = s.vx; put(); }, end: function (s) { me.held = false; me.v = clamp(s.vx, -5200, 5200); box.classList.remove("is-held"); wake(); } });
    job(function (t, dt) { if (!me.live) return false; if (me.half) me.x = ((me.x % me.half) - me.half) % me.half; if (me.held) { put(); return true; } me.v *= Math.exp(-1.6 * dt); me.x += (me.v - (still() ? 0 : 26)) * dt; put(); var r = box.getBoundingClientRect(); return r.bottom > 0 && r.top < H && !still() || Math.abs(me.v) > 20; }, box);
  }

  /* ================================================================ 6. headings that stretch toward you on a thread you can pluck, and figures you can flick */
  function headings() {
    $$("h2", page).forEach(function (h) {
      if (h._h || h.closest(".md, .modal")) return; h._h = 1; var plain = h.childNodes.length === 1 && h.firstChild.nodeType === 3, cs = getComputedStyle(h), one = h.offsetHeight < parseFloat(cs.fontSize) * 1.35, row = h.parentNode;
      if (row.classList.contains("card-head") && !$(":scope > .str", row)) { var s = doc.createElement("span"); s.className = "str"; s.setAttribute("aria-hidden", "true"); h.insertAdjacentElement("afterend", s); }
      if (plain && one && !h.id && h.offsetWidth) { var rg = doc.createRange(); rg.selectNodeContents(h); var w = rg.getBoundingClientRect().width, room = row.clientWidth - (row.classList.contains("card-head") ? 60 : 0); h.style.width = Math.min(room, w * 1.10).toFixed(0) + "px"; h.classList.add("fx"); var f = K.fx(h); f.did = !fresh(); } else if (plain) K.cw(h);
    }); K.init(page);
  }
  /* a figure is set as wide as its column; the unit stays small beside it. Pull it up or down and let go: the figures spin and settle */
  function figures() {
    $$(".tile .value", page).forEach(function (v) {
      if ($(".fig-x", v)) return; v.classList.remove("has-fig"); var b = $(".badge", v), said = clean(v.textContent); v.dataset.said = said; if (!said || /^[\u2014\u2013-]+$/.test(said) || said.indexOf("\u20b9") >= 0) return; var m = b ? null : /^([+\u2212-]?[\d.,:]+[×%kKmM]?)\s*(.*)$/.exec(said), big = m ? m[1] : said, small = m ? m[2] : "", x = doc.createElement("span");
      x.className = "fig-x" + (m && big.length < 7 ? "" : " fig-word"); x.innerHTML = '<span class="fx" data-w="' + (big.length < 3 ? 118 : 108) + '" data-cw="no"></span>' + (small ? "<small></small>" : ""); x.firstChild.textContent = big; if (small) x.lastChild.textContent = small; if (b) x.title = said; v.textContent = ""; v.appendChild(x); v.classList.add("has-fig"); var f = K.fx(x.firstChild); f.did = true; if (!m) return;
      if (fresh() && !still()) { set("0123456789".charAt(Math.random() * 10 | 0)); once(v, function () { roll(26); }); }
      function set(c) { var l = f[0], t = ""; l.c.forEach(function (e, i) { var o = big[i], n = /\d/.test(o) ? c === null ? o : c === "?" ? String(Math.random() * 10 | 0) : c : o; e.textContent = n; t += n; }); l.t = t; l.paint(); }
      function roll(n) { clearTimeout(v._r); v.classList.add("is-held"); var i = 0; (function step() { if (!v.isConnected) return; if (i++ >= n) { set(null); v.classList.remove("is-held"); tick(1.2); buzz(8); if (f[0].c.length) { f[0].go(1, 60); setTimeout(function () { f[0].go(.6, 0); }, 240); } return; } set("?"); if (i % 3 === 0) tick(.35); v._r = setTimeout(step, 24 + Math.pow(i / n, 3) * 130); })(); }
      drag(v, { start: function () { v.classList.add("is-held"); }, move: function (s) { if (Math.abs(s.y - s.y0) > 6) set(String(((Math.floor((s.y0 - s.y) / 14) % 10) + 10) % 10)); }, end: function (s) { if (still()) { set(null); v.classList.remove("is-held"); return; } roll(s.far < 7 ? 14 : clamp(Math.abs(s.vy) / 60, 12, 34) | 0); } });
    });
    var t = $(".ov-stats .tile", page), of = t && $("small", t), n = of && /(\d+)/.exec(of.textContent); if (n && !$(".fig-cv", t)) { var c = make("canvas", "fig-cv"); $(".value", t).insertAdjacentElement("afterend", c); T.comb(c, parseInt($(".value", t).dataset.said, 10) || 0, +n[1]); }
  }

  /* ================================================================ 7. one of several: a swatch of silk that slides, or can be thrown */
  var beads = {};
  function segs() {
    $$(".seg:not(#xpost)", page).forEach(function (seg) {
      if (seg._p) return; var bs = $$("button", seg), at = function () { return bs.filter(function (b) { return b.classList.contains("on"); })[0]; }; if (!bs.length || !at()) return; seg._p = 1; var id = route + (seg.id || own(bs[0])), bead = make("i", "seg-bead"), x = [0, 0], w = [0, 0], first = true, held = null, want = null, wait = 0, box = false, was = null; seg.insertBefore(bead, seg.firstChild); seg.classList.add("has-bead");
      function choose(b) { if (b.disabled) return; want = b; wait = performance.now() + 7000; box = false; wake(7200); } seg.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b && b !== at()) choose(b); });
      drag(seg, { late: true, start: function (s) { if (bs[0].disabled || seg.scrollWidth > seg.clientWidth + 2) return false; s.off = x[0]; held = s; wake(); }, move: function (s) { if (s.far > 7) { s.go = true; x[0] = clamp(s.off + s.x - s.x0, 6, seg.clientWidth - w[0] - 6); x[1] = 0; } }, end: function (s) { held = null; if (s.go) { var mid = x[0] + w[0] / 2 + clamp(s.vx * .08, -90, 90), b = bs.slice().sort(function (a, c) { return Math.abs(a.offsetLeft + a.offsetWidth / 2 - mid) - Math.abs(c.offsetLeft + c.offsetWidth / 2 - mid); })[0]; tick(1.4); buzz(10); if (b !== at()) { choose(b); setTimeout(function () { b.click(); }, 80); } } wake(1500); } });
      job(function (t, dt) {
        var b = at() || bs[0], m = $("#modal"), up = m && !m.hidden; if (up) box = true; if (want && (want === b || t > wait || box && !up)) want = null; var g = want || b;
        if (first) { first = false; x[0] = beads[id] ? beads[id][0] : g.offsetLeft; w[0] = beads[id] ? beads[id][1] : g.offsetWidth; }
        if (!(held && held.go)) { ease(x, g.offsetLeft, 210, still() ? 1 : dt); ease(w, g.offsetWidth, 210, still() ? 1 : dt); if (was && was !== g) { tick(1.2); buzz(8); } was = g; }
        beads[id] = [x[0], w[0]]; bead.style.transform = "translate3d(" + x[0].toFixed(1) + "px,0,0)"; bead.style.width = w[0].toFixed(1) + "px"; bead.style.setProperty("--bx", (40 - x[0] * .12).toFixed(1) + "%"); bs.forEach(function (q) { q.style.color = Math.abs(q.offsetLeft + q.offsetWidth / 2 - x[0] - w[0] / 2) < q.offsetWidth / 2 ? "#04261a" : ""; }); return !!held || Math.abs(x[1]) > .5 || Math.abs(x[0] - g.offsetLeft) > .4 || !!want;
      }, seg);
    });
  }

  /* ================================================================ 8. the toys */
  function pct(s) { return (s.match(/-?[\d.]+(?=%)/g) || []).map(Number); }
  /* 8a. overview and slots: the day on its threads, read from the page's own bar of hours */
  function reader(find, o) {
    var last = 0, S = [], R = { from: 360, to: 1440 }; function read() {
      var tr = find(); if (!tr) return S; var n = $(".track-now", tr), h = $$(".track-hours span", tr), a; if (n) { R.from = +n.dataset.from; R.to = +n.dataset.to; } else if (h.length) { a = h[h.length - 1]; var p = pct(a.style.left)[0] / 100; R.from = Math.round((+a.textContent * 60 - p * 1440) / (1 - p)); R.to = 1440; }
      S = $$(".track-win", tr).map(function (e, i) { var l = pct(e.style.left)[0], w = pct(e.style.width), z = w.length > 1 ? w[0] : l + w[0], s = { name: $("b", e).textContent, from: Math.round(R.from + l / 100 * (R.to - R.from)), to: Math.round(R.from + z / 100 * (R.to - R.from)) }; if (o) o(s, e, i); return s; }); return S;
    } read(); return { range: R, slots: function () { if (performance.now() - last > 700) { last = performance.now(); read(); } return S; } };
  }
  function dayLine() {
    var d = $("#day", page), tr = d && $(".track", d); if (tr && !d._l) {
      d._l = 1; var cards = $$(".slots > .slot", d), names = cards.map(function (c) { return clean($(".slot-name", c).textContent).toLowerCase(); }), q = -1, r = reader(function () { return $(".track", d); }, function (s) { var c = cards[names.indexOf(s.name.toLowerCase())], m = c && c.classList.contains("done") && /(\d+):(\d+)/.exec($(".badge", c).textContent); if (m) s.done = +m[1] * 60 + +m[2]; }), box = make("div", "line-box", '<div class="line-h"><b class="line-t"></b><span class="line-say"></span></div><canvas class="line-cv"></canvas>'), b = $(".line-t", box), w = $(".line-say", box); tr.parentNode.insertBefore(box, tr); d.classList.add("has-line");
      T.day($("canvas", box), { from: r.range.from, to: r.range.to, now: function () { return IST.m; }, slots: r.slots, say: function (m, s, nx, run) { var x = T.hm(run ? m : Math.abs(m - IST.m) < 3 ? IST.m : m); if (b.textContent !== x) b.textContent = x; x = T.daySay(m, s, nx); if (w.textContent !== x) w.textContent = x; var k = Math.round(m / 15); if (k !== q) { q = k; if (run) { tick(k % 4 ? .4 : 1.1); buzz(k % 4 ? 2 : 6); } } cards.forEach(function (c, i) { c.classList.toggle("is-lit", !!run && !!s && s.name.toLowerCase() === names[i]); }); } });
    }
    var st = $("#slots-track", page); if (st && !st._l) { st._l = 1; var rs = reader(function () { return $(".track", st); }, function (s, e) { var n = $("small", e); s.note = n ? n.textContent : ""; s.off = s.note === "Off" || e.classList.contains("off"); }), bx = make("div", "line-box", '<canvas class="line-cv"></canvas>'); st.parentNode.insertBefore(bx, st); st.classList.add("has-line"); T.day(bx.firstChild, { from: rs.range.from, to: rs.range.to, now: function () { return IST.m; }, slots: rs.slots }); }
  }
  /* 8b. fourteen days, and the queue: each day a warp drawn together where a post hangs */
  function looms() {
    var g = $(".fn-grid", page); if (g && !g._l) {
      g._l = 1; var c = make("canvas", "fn-cv"), cells = [], cols = [], over = false, mx = 0, my = 0; g.insertBefore(c, g.firstChild); var days = $$(".fn-day", g); days.forEach(function (d, x) { $$(".fn", d).forEach(function (e, y) { cells.push({ el: e, x: x, y: y, k: 0 }); }); });
      function size() { var r = c.getBoundingClientRect(); cols = days.map(function (d) { var q = d.getBoundingClientRect(), f = $$(".fn", d), l = f[f.length - 1].getBoundingClientRect(); return { x: q.left - r.left + q.width / 2, w: q.width, y0: 0, y1: l.bottom - r.top, gap: l.height * .36, at: f.filter(function (e) { return !/\b(miss|off|none)\b/.test(e.className); }).map(function (e) { var b = e.getBoundingClientRect(); return b.top - r.top + b.height / 2; }) }; }); } size(); if ("ResizeObserver" in window) new ResizeObserver(size).observe(g); T.loom(c, function () { return cols; }, { host: g });
      function strike(cx, cy) { if (still()) return; if (c.strike) c.strike(cx); cells.forEach(function (q) { setTimeout(function () { q.el.classList.remove("is-struck"); void q.el.offsetWidth; q.el.classList.add("is-struck"); if (q.y === 0) tick(.35); }, Math.hypot(q.x - cx, (q.y - cy) * 1.2) * 46); }); }
      g.addEventListener("pointermove", function (e) { over = true; mx = e.clientX; my = e.clientY; wake(); }); g.addEventListener("pointerleave", function () { over = false; wake(); }); g.addEventListener("pointerdown", function (e) { var q = cells.filter(function (z) { return z.el === e.target.closest(".fn"); })[0]; if (q) { strike(q.x, q.y); buzz([6, 40, 4]); } }); if (fresh()) once(g, function () { strike(13, 1); }, .5);
      job(function (t, dt) { var busy = false; if (!over && !cells.some(function (q) { return q.k > 0; })) return false; cells.forEach(function (q) { var to = 0; if (over) { var r = q.el.getBoundingClientRect(); to = Math.pow(clamp(1 - Math.hypot(mx - r.left - r.width / 2, my - r.top - r.height / 2) / 150, 0, 1), 1.6); } var n = lerp(q.k, to, 1 - Math.exp(-11 * dt)); if (n < .004) n = 0; if (n !== q.k) { q.el.style.setProperty("--k", (1 + n * .34).toFixed(3)); busy = true; } q.k = n; }); return busy; }, g);
    }
    var w = $(".q-cal-wrap", page); if (w && !w._l) { w._l = 1; var qc = make("canvas", "fn-cv"), Q = []; w.insertBefore(qc, w.firstChild); var qs = function () { var r = qc.getBoundingClientRect(), hs = $$("thead th", w).slice(1), rows = $$("tbody tr", w); Q = hs.map(function (h, i) { var q = h.getBoundingClientRect(), at = []; rows.forEach(function (tr) { var c = tr.children[i + 1]; if (c && $(".q-chip", c)) { var b = c.getBoundingClientRect(); at.push(b.top - r.top + b.height / 2); } }); return { x: q.left - r.left + q.width / 2, w: q.width * .92, y0: q.bottom - r.top, y1: r.height, gap: 34, at: at }; }); }; qs(); if ("ResizeObserver" in window) new ResizeObserver(qs).observe(w); T.loom(qc, function () { return Q; }, { host: w }); w.addEventListener("click", function (e) { var b = e.target.closest(".q-free, .q-chip"); if (b) { var td = b.closest("td"); if (qc.strike) qc.strike(Array.prototype.indexOf.call(td.parentNode.children, td) - 1); $$(".is-picked", w).forEach(function (p) { p.classList.remove("is-picked"); }); if (b.matches("button.q-free")) b.classList.add("is-picked"); pluck(196, .7); } }); }
  }
  /* 8c. the latest posts: a strip of prints you can throw; they lean into the turn */
  function strip() {
    var g = $("#latest-posts", page); if (!g || g._l || !$(".post-card", g)) return; g._l = 1; var v = 0, held = false, lean = [0, 0], was = "";
    drag(g, { late: true, start: function (s) { if (s.touch) return false; held = true; v = 0; }, move: function (s) { g.scrollLeft -= s.dx; v = -s.vx; wake(); }, end: function () { held = false; wake(); } }); g.addEventListener("scroll", function () { wake(500); }, { passive: true }); var px = g.scrollLeft;
    job(function (t, dt) { if (!held && Math.abs(v) > 12) { v *= Math.exp(-2.4 * dt); g.scrollLeft += v * dt; } var sp = (g.scrollLeft - px) / Math.max(dt, .008); px = g.scrollLeft; ease(lean, clamp(sp / 2600, -1, 1), 40, dt); var s = lean[0].toFixed(3); if (s !== was) { was = s; g.style.setProperty("--s", s); } return held || Math.abs(v) > 12 || Math.abs(lean[0]) > .002; }, g);
  }
  /* 8d. how the desk runs: a wire from each name to its switch */
  function wires() {
    $$("#settings .set", page).forEach(function (s) { if ($(".set-cv", s) || s.children.length < 2) return; var c = make("canvas", "set-cv"), ctl = s.children[1], x = ctl.id; s.insertBefore(c, ctl); T.cable(c, function () { if (x === "xpost") return !!$("button.on", ctl); if (x === "mode") { var b = $("button.on", ctl); return !!b && b.dataset.v === "auto"; } if (x === "ai-label") { b = $("button.on", ctl); return !!b && b.dataset.v === "true"; } return true; }, s); ctl.addEventListener("click", function () { if (c.pulse) c.pulse(); }); });
  }
  /* 8e. new post, and adding to the queue: a thread runs through what you have picked, down to the button */
  function threadForm() {
    ["#new-form", "#q-form"].forEach(function (q) { var f = $(q, page); if (!f || f._l || !$(".choice", f)) return; f._l = 1; var c = make("canvas", "wire"); f.insertBefore(c, f.firstChild); T.wire(c, function () { var r = c.getBoundingClientRect(), o = $$(".choices", f).map(function (g) { var i = $("input:checked", g); return i && i.parentNode; }).concat($$("select", f).filter(function (s) { return s.value && s.value !== "auto"; }), [$('button[type="submit"]', f)]).filter(function (e) { return e && e.offsetWidth; }).map(function (e) { var b = e.getBoundingClientRect(); return [b.left - r.left + Math.min(34, b.width * .2), b.top - r.top + b.height / 2]; }); return o; }); f.addEventListener("change", function () { if (c.tug) c.tug(); pluck(165, .6); tick(1); }); });
  }
  /* 8f. music: every track is seven strings, tuned to a chord of its own */
  var CHORD = [[1, 1.25, 1.5, 1.875, 2, 2.5, 3], [1, 1.2, 1.5, 1.8, 2, 2.4, 3], [1, 1.333, 1.5, 1.667, 2, 2.667, 3], [1, 1.125, 1.5, 1.6875, 2, 2.25, 3]], KEYS = [110, 98, 130.8, 123.5, 87.3, 146.8];
  function playing() { return route === "music" && !!$(".music-item.is-playing", page); }
  function music() {
    $$(".music-item", page).forEach(function (m, n) { if ($(".music-str", m)) return; var c = make("canvas", "music-str"), a = null, look = function () { var x = $("audio", m); if (x !== a) { a = x; } var p = !!a && !a.paused; if (p !== m.classList.contains("is-playing")) m.classList.toggle("is-playing", p); return a; }; ($(".music-head", m) || m.firstChild).insertAdjacentElement("afterend", c); T.strings(c, { sound: function (i, v) { pluck(KEYS[n % 6] * CHORD[n % 4][6 - i], v); if (!K.fine.matches) buzz(3); }, playing: function () { look(); return !!a && !a.paused; }, done: function () { return a && a.duration ? a.currentTime / a.duration : 0; } }); m.addEventListener("click", function () { if (c.wake) { c.wake(); setTimeout(c.wake, 600); } }); });
  }
  /* 8g. genres: press a prompt to read all of it */
  page.addEventListener("click", function (e) { var p = e.target.closest && e.target.closest(".genre-prompt"); if (p) tick(1); });
  /* 8h. posts: the loupe from the front page over every print */
  var lens = null, LZ = 2.3;
  function look(e) {
    var im = route === "posts" && fine && e.target.closest && e.target.closest("#page .thumb"); im = im && $("img", im); if (!im || !im.complete || !im.naturalWidth) { if (lens) lens.classList.remove("on"); return false; }
    if (!lens) { lens = make("div", "lens"); body.appendChild(lens); } var r = im.getBoundingClientRect(), k = Math.max(r.width / im.naturalWidth, r.height / im.naturalHeight), w = im.naturalWidth * k * LZ, h = im.naturalHeight * k * LZ, x = e.clientX, y = e.clientY; lens.style.transform = "translate3d(" + x + "px," + y + "px,0)"; if (lens._s !== im.src) { lens._s = im.src; lens.style.backgroundImage = 'url("' + im.src + '")'; } lens.style.backgroundSize = w.toFixed(0) + "px " + h.toFixed(0) + "px"; lens.style.backgroundPosition = (106 - ((x - r.left) * LZ + (w - r.width * LZ) / 2)).toFixed(0) + "px " + (106 - ((y - r.top) * LZ + (h - r.height * LZ) / 2)).toFixed(0) + "px"; lens.classList.add("on"); return true;
  }
  /* 8i. alerts: a fuse for the days a key has left; reports: a thread that closes as you read */
  function papers() {
    $$(".token-row", page).forEach(function (r) { if ($(".fuse", r)) return; var b = $(".badge", r), m = b && /(\d+) day/.exec(b.textContent), c = make("canvas", "fuse"); r.appendChild(c); T.fuse(c, m ? clamp(+m[1] / 120, .02, 1) : b && /Expired/.test(b.textContent) ? .02 : 1, function (k, u) { if (k === "strike") { pluck(82, .9); buzz([7, 30, 4]); } else if (k === "run") { tick(.5 + u * .5); buzz(3); } else { pluck(110 + 90 * u, .5); buzz(5); } }); });
    var d = $("#doc", page); if (d && !$(".doc-cv", d) && d.children.length > 2) {
      var c = make("canvas", "doc-cv"), rail = make("div", "doc-rail"), was = -1; rail.appendChild(c); d.insertBefore(rail, d.firstChild);
      T.read(c, function () { var r = d.getBoundingClientRect(); return clamp((H * .62 - r.top) / Math.max(1, r.height), 0, 1); }, function (u) {
        var r = d.getBoundingClientRect(), n = 0; window.scrollTo({ top: window.scrollY + r.top + u * r.height - H * .62, behavior: "instant" });
        $$("h1, h2, h3", d).forEach(function (e) { if (e.offsetTop <= u * r.height) n++; }); if (n !== was) { if (was >= 0) { tick(.9); buzz(5); } was = n; }   /* a click at every heading you pass */
      });
    }
  }
  /* 8j. bars and columns grow in turn */
  function stagger() { $$(".bars", page).forEach(function (b) { $$(".bar-fill", b).forEach(function (e, i) { e.style.setProperty("--i", i); }); }); $$(".chart-svg", page).forEach(function (s) { $$(".col", s).forEach(function (e, i) { e.style.setProperty("--i", Math.min(i, 40)); }); }); }
  /* sections below the fold swing in as they arrive, when a page opens and not when it redraws */
  var rise = hasIO ? new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("sr-in"); rise.unobserve(e.target); } }); }, { rootMargin: "0px 0px -8% 0px", threshold: .04 }) : null, SR = ".card, .post-card, .slot, .run, .callout, .genre-item, .set, .opp";
  function arrive() { if (!rise || still() || !/\b(enter|below)\b/.test(page.className)) return; var low = $$(SR, page).filter(function (e) { return !e.classList.contains("sr") && !e.parentElement.closest(SR) && e.getBoundingClientRect().top >= H; }); low.forEach(function (e) { e.classList.add("sr"); rise.observe(e); }); }

  /* ================================================================ 9. the hand: a pill for a pointer, prints that tilt, coins that pop */
  var ring = null, rp = [0, 0, 0, 0], tilt = null, lit = null; if (fine) { ring = make("div", "cursor-ring", "<span>Open</span>"); body.appendChild(ring); job(function (t, dt) { if (!ring.classList.contains("on")) return false; var k = 1 - Math.exp(-17 * dt), vx = rp[2] - rp[0]; rp[0] += vx * k; rp[1] += (rp[3] - rp[1]) * k; ring.style.transform = "translate3d(" + rp[0].toFixed(1) + "px," + rp[1].toFixed(1) + "px,0) rotate(" + (ring.classList.contains("is-post") ? 0 : clamp(vx * .7, -40, 40)).toFixed(1) + "deg)"; return Math.abs(vx) + Math.abs(rp[3] - rp[1]) > .3; }); }
  function untilt() { if (tilt) { ["--rx", "--ry"].forEach(function (p) { tilt.style.removeProperty(p); }); tilt = null; } }
  function letGo() { untilt(); if (lit) { lit.classList.remove("lit"); lit = null; } if (lens) lens.classList.remove("on"); if (ring) ring.classList.remove("is-post", "is-press", "is-hidden"); }
  var moved = null; doc.addEventListener("pointermove", function (e) { if (!moved) requestAnimationFrame(function () { var m = moved; moved = null; move(m); }); moved = e; }, { passive: true });
  function move(e) {
    if (e.pointerType !== "mouse" || !inApp()) { if (ring) ring.classList.remove("on"); return; } var t = e.target instanceof Element ? e.target : body; mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = true; var glass = look(e); if (still()) return;
    if (ring) { rp[2] = e.clientX; rp[3] = e.clientY; if (!ring.classList.contains("on")) { rp[0] = rp[2]; rp[1] = rp[3]; ring.classList.add("on"); } var post = t.closest("#page .post-card, .dose-post"); ring.classList.toggle("is-hidden", !!t.closest("input[type=text], input[type=search], input[type=number], input[type=date], textarea, select, canvas") || root.classList.contains("pill-near") || glass); ring.classList.toggle("is-post", !!post && !glass); ring.classList.toggle("is-press", !post && !!t.closest("a, button, label, .choice, summary, [role=button]")); wake(500); }
    var c = t.closest("#page .card, #page .tile, #page .slot"); if (c !== lit) { if (lit) lit.classList.remove("lit"); lit = c; if (c) c.classList.add("lit"); }
    var p = t.closest("#page .post-card, #page .style-sample"); if (p !== tilt) { untilt(); tilt = p; } if (p) { var r = p.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; p.style.setProperty("--rx", (-y * 7).toFixed(2) + "deg"); p.style.setProperty("--ry", (x * 9).toFixed(2) + "deg"); p.style.setProperty("--gx", ((x + .5) * 100).toFixed(0) + "%"); p.style.setProperty("--gy", ((y + .5) * 100).toFixed(0) + "%"); }
  }
  root.addEventListener("mouseleave", function () { letGo(); mouse.on = false; if (ring) ring.classList.remove("on"); }); doc.addEventListener("pointerdown", function (e) { if (ring) ring.classList.add("down"); if (e.pointerType === "mouse" || !inApp()) return; var c = e.target.closest && e.target.closest("#page .tile, #page .slot, #page .post-card"); if (c) { c.classList.add("lit"); setTimeout(function () { c.classList.remove("lit"); }, 420); } }, { passive: true }); window.addEventListener("pointerup", function () { if (ring) ring.classList.remove("down"); }, { passive: true });
  function coin(x, y, dx, dy, big, ms) { if (!body.animate) return; var c = make("span", "coin-fx" + (big ? " big" : "")), s = Math.random() * 720 - 360; body.appendChild(c); c.animate([{ transform: "translate(" + x + "px," + y + "px) rotate(0) scale(.6)", opacity: 1 }, { transform: "translate(" + (x + dx * .55) + "px," + (y + dy) + "px) rotate(" + s / 2 + "deg) scale(1)", opacity: 1, offset: .4 }, { transform: "translate(" + (x + dx) + "px," + (y + dy + 260) + "px) rotate(" + s + "deg) scale(.9)", opacity: 0 }], { duration: ms, easing: "cubic-bezier(.3, .6, .5, 1)" }).onfinish = function () { c.remove(); }; }
  doc.addEventListener("click", function (e) {
    if (!inApp() || still() || !(e.target instanceof Element)) return; var b = e.target.closest(".btn, .coin-b, .seg button, .choice"); if (b && world && world.live) { var q = b.getBoundingClientRect(); world.ripple(world.xy(e.clientX || q.left + q.width / 2, e.clientY || q.top + q.height / 2), .9); }
    b = e.target.closest("#page .btn:not(.btn-ghost):not(.btn-danger):not(:disabled), .modal .btn:not(.btn-ghost):not(.btn-danger):not(:disabled)"); if (!b) return; var r = b.getBoundingClientRect(), x = e.clientX || r.left + r.width / 2, y = e.clientY || r.top + r.height / 2; for (var i = 0; i < 6; i++) coin(x, y, (Math.random() - .5) * 220, -60 - Math.random() * 120, false, 900 + Math.random() * 400);
  }, true);
  /* type rxt: it rains */
  var typed = ""; doc.addEventListener("keydown", function (e) { if (!inApp() || still() || e.ctrlKey || e.metaKey || e.altKey) return; var t = e.target; if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return; typed = (typed + (e.key || "").toLowerCase()).slice(-3); if (typed !== "rxt") return; typed = ""; for (var i = 0; i < 36; i++) setTimeout(function () { coin(Math.random() * W, -40, (Math.random() - .5) * 120, H * (.55 + Math.random() * .4), true, 1700 + Math.random() * 1100); }, i * 45); var s = make("span", "stamp-fx", "Rx"); body.appendChild(s); setTimeout(function () { s.remove(); }, 2500); [0, 2, 4, 7].forEach(function (n, k) { setTimeout(function () { pluck(196 * Math.pow(2, n / 12), .9); }, k * 110); }); });

  /* ================================================================ 10. scrolling, and the foot */
  var foot = make("footer", "app-foot app-only", '<div class="app-foot-band"><div class="app-foot-track">' + [1, 1, 1, 1].map(function () { return "<span>Plan it</span><b></b><span>Make it</span><b></b><span>Approve it</span><b></b><span>Learn from it</span><b></b>"; }).join("") + '</div></div><span class="app-foot-sign">RXT</span><div class="app-foot-line"><span><b>RXT</b> Financial Health Clinic</span><span>Three posts a day, every day</span><span>Every action logged by name</span></div>'); page.insertAdjacentElement("afterend", foot); if (away) away.observe(foot); throwable($(".app-foot-band", foot), $(".app-foot-track", foot)); once(foot, function () { foot.classList.add("in", "seen"); }, .2);
  var ticking = false, stop = 0; function scrolled() { ticking = false; if (!inApp()) return; var y = window.scrollY, on = y > 8; if (on !== body.classList.contains("scrolled")) body.classList.toggle("scrolled", on); if (lite) return; header.style.setProperty("--sp", clamp(y / Math.max(1, root.scrollHeight - H), 0, 1).toFixed(4)); if (!(world && world.live) && !still()) band.style.setProperty("--sy", Math.min(900, y).toFixed(0)); wake(400); }
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(scrolled); } if (lite) { clearTimeout(stop); stop = setTimeout(function () { wake(400); }, 180); } }, { passive: true });
  window.addEventListener("resize", function () { W = window.innerWidth; H = window.innerHeight; if (!inApp()) return; $$("h2.fx", page).forEach(function (h) { h.style.width = ""; }); picture(); hands(); lay(); rest(); scrolled(); });

  /* a short welcome, once per tab: the two hands meet over the silk. Any click, key or scroll ends it */
  function welcome() {
    var seen = true; try { seen = sessionStorage.getItem("rxt-welcome") === "1"; sessionStorage.setItem("rxt-welcome", "1"); } catch (e) {} if (seen || !inApp() || still()) return; var t0 = Date.now(), left = 2; ["/hand-left-s.webp", "/hand-right-s.webp"].forEach(function (s) { var i = new Image(); i.onload = i.onerror = function () { if (--left === 0 && Date.now() - t0 < 900) play(); }; i.src = s; });
    function play() { var v = make("div", "rx-welcome", '<span class="rx-welcome-band"><i class="ph-hand ph-hand--l"></i><i class="ph-hand ph-hand--r"></i><b class="ph-spark"></b></span>'), done = false, E = ["pointerdown", "keydown", "wheel", "touchstart"]; body.appendChild(v); function end(fast) { if (done) return; done = true; v.classList.add(fast ? "is-skipped" : "is-out"); E.forEach(function (n) { window.removeEventListener(n, skip, true); }); setTimeout(function () { v.remove(); }, fast ? 320 : 700); } function skip() { end(true); } E.forEach(function (n) { window.addEventListener(n, skip, { capture: true, passive: true }); }); setTimeout(function () { end(false); }, 1650); }
  }

  /* ================================================================ 11. looking again after every redraw */
  function dress() { if (!inApp()) return; [masthead, segs, dayLine, looms, strip, wires, threadForm, music, papers, stagger].forEach(safe); if (window.RXTToys) window.RXTToys.dress(route, page); K.ready.then(function () { safe(headings); safe(figures); safe(rest); }); }
  var late = 0; new MutationObserver(function (l) { if (late || !l.some(function (r) { return [].some.call(r.addedNodes, function (n) { return n.nodeType === 1 && n.getAttribute("aria-hidden") !== "true"; }); })) return; late = setTimeout(function () { late = 0; dress(); }, 50); }).observe(page, { childList: true, subtree: true });
  doc.addEventListener("rxt:page", function () { var n = named(location.hash); if (n !== route) setRoute(n); else if (body.getAttribute("data-route") !== n) setRoute(n); dress(); safe(arrive); scrolled(); });
  var was = false; function open() { var is = inApp(); if (is === was) return; was = is; if (is) { W = window.innerWidth; H = window.innerHeight; setRoute(named(location.hash)); ground(); time(); if (inkA) inkA(); if (inkB) inkB(); welcome(); dress(); } else body.removeAttribute("data-route"); }
  new MutationObserver(open).observe(body, { attributes: true, attributeFilter: ["class"] }); open();
})();
