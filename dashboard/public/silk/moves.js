/* moves.js: how the landing page moves. The ground (silk and lines) is in world.js and path.js, the things you play with are in
   land.js; this file makes the words and the small objects belong to them. Every section has its own way of moving:
     opening        the two written lines pull apart as the silk carries the title away; the pill's coins get loose
     the formula    MEASURED. is cut letter by letter by a burin that throws sparks
     the routine    the heading is geared to the dial and ticks into place
     house rules    letters are stamped, the certificate comes off the press
     the handover   the two lines arrive with the two hands
     last words     letters stretch from a thread; the loose coins fly together into the one you flip
   Style: moves.css. People who ask for less motion get none of it. */
(function () {
  "use strict";
  var G = window.rxtLand, K = window.RXTKit; if (!G || !K || G.F.still()) return;
  var F = G.F, $ = F.$, $$ = F.$$, clamp = F.clamp, lerp = F.lerp, smooth = F.smooth, ease = F.ease, doc = document, root = doc.documentElement, body = doc.body, top = $("#top"), jobs = G.jobs, sizes = G.sizes, seen = G.seen, part = G.part;
  function make(cls, html) { var e = doc.createElement("i"); e.className = cls; e.setAttribute("aria-hidden", "true"); if (html) e.innerHTML = html; return e; }
  function once(el, f, at) { new IntersectionObserver(function (es, o) { if (es[0].isIntersecting) { o.disconnect(); f(); } }, { threshold: at || .35 }).observe(el); }
  root.classList.add("moves");

  /* endless movement runs only in the section you are in */
  part(function () { [$("#open"), $(".say", top), $("#desk")].forEach(function (e) { if (e) new IntersectionObserver(function (es) { e.classList.toggle("is-here", es[0].isIntersecting); }).observe(e); }); });

  /* ---- the opening lets go: its two written lines slide off opposite ways along the silk (on a phone the browser does it: moves.css) */
  if (!G.lite) part(function () { var box = $("#open"), was = -1; jobs.push(function () { var p = Math.round(clamp(G.Y / G.H, 0, 1.1) * 400) / 400; if (p === was) return; was = p; box.style.setProperty("--off", p); }); });

  /* ---- MEASURED. is cut by hand: hollow letters fill with engraved line behind a burin */
  if (!G.lite) part(function () {
    var h = $(".say .ln-2", top); if (!h) return; var tip = make("burin"), ls = [], from = 0, at = -1, sp = []; for (var i = 0; i < 9; i++) { var s = make("burin-chip"); s.style.setProperty("--a", (i * 40 + 12) + "deg"); s.style.setProperty("--n", i); tip.appendChild(s); }
    K.ready.then(function () { ls = $$(".fx-l > i", h); ls.forEach(function (l) { l.classList.add("uncut"); }); h.appendChild(tip); });
    once(h, function () { from = performance.now() + 250; }, .5);
    jobs.push(function (t) { if (!from || !ls.length || at > ls.length) return; var k = (t - from) / 210, n = Math.floor(k); if (k < 0) return; if (n >= ls.length) { tip.classList.remove("on"); at = ls.length + 1; return; } var l = ls[n], r = l.getBoundingClientRect(), b = h.getBoundingClientRect(), u = k - n; if (n !== at) { at = n; l.classList.remove("uncut"); l.classList.add("cutting"); F.tick(.6); } tip.classList.add("on"); tip.style.transform = "translate(" + (r.left - b.left + r.width * u).toFixed(1) + "px," + (r.top - b.top + r.height * (.18 + .64 * (n % 2 ? 1 - u : u))).toFixed(1) + "px)"; });
  });

  /* ---- the routine: its heading is geared to the dial. Letters click round into place, then the swelling follows the needle */
  part(function () {
    var h = $("#routine-title"), dial = $("#dial"), last = 0, idle = 0; if (!h || !dial) return; K.ready.then(function () { $$(".fx-l", h).forEach(function (l, n) { $$("i", l).forEach(function (c, i) { c.style.setProperty("--n", i + n * 6); c.classList.add("gear"); }); }); });
    once(h, function () { h.classList.add("is-geared"); }, .4);
    if (!G.lite) jobs.push(function (t) { if (!h._fx || !seen(h)) return; var a = G.ground.dial || 0, d = Math.abs(a - last); last = a; if (d > .05) idle = t; var on = t - idle < 260; h._fx.lock = on; if (on) h._fx.forEach(function (l, i) { l.go((((-a / 180 + i * .5) % 1) + 1) % 1, 78); l.by = 1; }); });
  });

  /* ---- house rules: stamped letters, and a certificate fresh off the press */
  part(function () {
    var h = $("#label-title"), paper = $(".rx-paper", top); if (!h || !paper) return; K.ready.then(function () { $$(".fx-l", h).forEach(function (l, n) { $$("i, .cw", l).forEach(function (c, i) { c.style.setProperty("--n", i + n * 9); c.classList.add("stamp"); }); }); });
    once(h, function () { h.classList.add("is-stamped"); }, .4); var roller = make("roller"); $("#desk").appendChild(roller); body.classList.add("press-ready"); once($("#desk"), function () { $("#desk").classList.add("is-printed"); F.buzz([8, 60, 8]); }, .3);
  });

  /* ---- the last words pull out of a thread */
  part(function () {
    var h = $("#cta-title"), s = [0, 0], on = false, ls; if (!h) return; if (G.lite) { once(h, function () { h.classList.add("is-out"); }, .35); return; } K.ready.then(function () { if (!h._fx) return; ls = h._fx; ls.lock = true; });
    once(h, function () { on = true; }, .35);
    jobs.push(function (t, dt) { if (!ls || s[0] > .999 && Math.abs(s[1]) < .01) { if (ls && ls.lock && on) ls.lock = false; return; } if (!seen(h)) return; if (on) K.spring(s, 1, 60, dt, .78); h.style.setProperty("--pull", clamp(s[0], .02, 1.2).toFixed(4)); });
  });

  /* ---- paragraphs are woven: one word over, one word under */
  part(function () {
    $$("p.note[data-reveal]", top).forEach(function (p) { var ws = p.textContent.trim().split(/\s+/), few = G.coarse ? 4 : 1; if (few > 1) ws = ws.reduce(function (a, w, i) { if (i % few) a[a.length - 1] += " " + w; else a.push(w); return a; }, []); p.textContent = ""; p.classList.add("woven"); ws.forEach(function (w, i) { var s = doc.createElement("span"); s.textContent = w; s.style.setProperty("--n", i * few); s.className = i % 2 ? "un" : "ov"; p.appendChild(s); p.appendChild(doc.createTextNode(" ")); }); });
  });

  /* ---- five coins from inside the pill. They keep to the edges of the page, turn with your scrolling, get out of the way of your
     hand, and at the end fly together into the coin */
  if (G.lite) part(function () {
    /* on a phone three of them lie at the edge of the page, clear of the words, and spin when you tap them */
    var box = make("motes"), page = $(".page"), at = [["#reels", 0, 1, 46], ["#routine", -30, 0, 40], ["#label", -26, 1, 50]], cs = at.map(function (a) { var e = make("mote", "<b><i></i></b>"); e.style.setProperty("--z", a[3] + "px"); box.appendChild(e); e.addEventListener("click", function () { F.buzz(8); F.tick(1); e.classList.add("is-hit"); e.animate({ transform: ["none", "translate3d(0,-64px,0) rotate(" + (a[2] ? -26 : 26) + "deg)", "none"] }, { duration: 620, easing: "cubic-bezier(.3, 0, .4, 1)" }).onfinish = function () { e.classList.remove("is-hit"); }; }); return e; });
    page.insertBefore(box, $("#world").nextSibling); var see = new IntersectionObserver(function (es) { es.forEach(function (x) { x.target.classList.toggle("is-seen", x.isIntersecting); }); }); cs.forEach(function (e) { see.observe(e); });
    sizes.push(function () { cs.forEach(function (e, i) { var a = at[i], q = $(a[0], top); e.style.top = Math.round(q.getBoundingClientRect().top + window.scrollY + a[1]) + "px"; e.style.left = a[2] ? G.W - a[3] * .56 + "px" : -a[3] * .44 + "px"; }); });
  });
  else part(function () {
    var N = G.W < 861 ? 3 : 5, POOL = [[.030, .24], [.968, .34], [.052, .82], [.945, .80], [.500, .070], [.690, .955], [.300, .960], [.985, .58], [.014, .54]], SIZE = [58, 40, 70, 32, 48], coin = $("#coin"), box = make("motes"), all = [], home = 0, blast = 0, wasOpen = false;
    $(".page").insertBefore(box, $("#world").nextSibling);
    for (var i = 0; i < N; i++) { var e = make("mote", "<i></i>"); box.appendChild(e); all.push({ el: e, pic: e.firstChild, x: [0, 0], y: [0, 0], s: [0, 0], a: i * 7, va: 0, d: .55 + .13 * i, size: SIZE[i], out: false, f: -1 }); }
    /* what they may not lie on: every word, button and card. A place for each that is free of them is looked for as the page goes by, and on its way there a coin draws in while it crosses one */
    var no = [], look = 0; sizes.push(function () { no = $$("h2, h2 .fx-l, p, .btn, .lnk, .ln, .step-t, .wts dt, .wts dd, .dial, .rx-paper, .slide, .coin, .reels-rail, .reels-nav, .tally, .o-lede, .rx, .hands, .band, .stats, figure", top).map(function (e) { var r = e.getBoundingClientRect(); return [r.left, r.top + window.scrollY, r.right, r.bottom + window.scrollY]; }).filter(function (r) { return r[2] - r[0] > 4 && r[3] - r[1] > 4; }); });
    function hits(x, y, r) { y += G.Y; for (var i = 0; i < no.length; i++) { var b = no[i]; if (x + r > b[0] && x - r < b[2] && y + r > b[1] && y - r < b[3]) return true; } return false; }
    function free_(x, y, r) { if (!hits(x, y, r)) return [x, y]; var W = G.W, H = G.H, best = null, bd = 1e9; for (var i = 0; i < 9; i++) for (var j = 0; j < 7; j++) { var X = (i + .5) / 9 * W, Yy = (j + .6) / 7.2 * H, d = Math.hypot(X - x, Yy - y); if (d < bd && Yy > 90 && !hits(X, Yy, r)) { bd = d; best = [X, Yy]; } } return best; }
    jobs.push(function (t, dt) {
      var p = G.ground.pill, f = G.ground.f, W = G.W, H = G.H, T = t / 1000, st = f ? f.stop + f.along : G.Y / Math.max(1, H * 1.4), b = coin && coin.getBoundingClientRect(), near = b ? clamp((H * 1.05 - b.top) / (H * .62), 0, 1) : 0, open = p && p.open > .4 && G.Y < H * .5; if (!p) return; if (open !== wasOpen) { wasOpen = open; if (open) blast = t; }
      var free = G.Y > H * .16 || open;
      all.forEach(function (c, i) {
        if (free && !c.out) { c.out = true; c.x[0] = p.x; c.y[0] = p.y; c.x[1] = (i - (N - 1) / 2) * 420; c.y[1] = -260 - i * 60; c.va = 40; } if (!free && c.out && G.Y < H * .1) c.out = false;
        var s0 = Math.floor(st), u = smooth(clamp((st - s0 - i * .06) * 1.25, 0, 1)), A = POOL[(i * 2 + s0 * 3) % 9], B = POOL[(i * 2 + (s0 + 1) * 3) % 9], x = lerp(A[0], B[0], u) * W, y = lerp(A[1], B[1], u) * H, small = W < 861 ? .62 : 1, size = c.size * small; if (small < 1) x = A[0] < .5 ? lerp(-9, B[0] < .5 ? -9 : W + 9, u) : lerp(W + 9, B[0] < .5 ? -9 : W + 9, u);
        x += Math.sin(T * (.31 + i * .05) + i * 2) * (small < 1 ? 5 : 14); y += Math.cos(T * (.27 + i * .04) + i) * 18 - clamp(G.V * .045 * c.d, -90, 90);
        if (!c.out) { x = p.x; y = p.y; } if (open) { var q = T * .7 + i / N * 6.283; x = p.x + Math.cos(q) * p.r * 3.3; y = p.y + Math.sin(q) * p.r * 1.7; }
        if (near > 0) { var go = smooth(clamp(near * 1.5 - i * .1, 0, 1)), cx = b.left + b.width / 2, cy = b.top + b.height / 2, w = go * 5 + i; x = lerp(x, cx + Math.cos(w) * (1 - go) * 240, go); y = lerp(y, cy + Math.sin(w) * (1 - go) * 160, go); size = lerp(size, b.width * .30, go); c.gone = go > .97; } else c.gone = false;
        if (G.mouse.on && F.fine) { var dx = c.x[0] - G.mouse.x, dy = c.y[0] - G.mouse.y, d = Math.hypot(dx, dy) || 1; if (d < 150) { x += dx / d * (150 - d) * 1.3; y += dy / d * (150 - d) * 1.3; c.va += (150 - d) * .16 * dt * 60 * .1; } }
        var shy = c.out && !open && near <= 0, rad = size / 2 + 12; if (shy) { if (t - (c.t || 0) > 220 + i * 30) { c.t = t; c.at = free_(x, y, rad + 14); } if (c.at) { x = c.at[0]; y = c.at[1]; } }
        ease(c.x, x, 15 - i, dt); ease(c.y, y, 15 - i, dt); ease(c.s, c.out && !c.gone && !(shy && (!c.at || hits(c.x[0], c.y[0], rad - 6))) ? 1 : 0, shy ? 160 : 40, dt); c.va *= Math.exp(-1.4 * dt); c.a += (3.2 + c.va + Math.abs(G.V) * .02) * dt * (i % 2 ? -1 : 1);
        var n = ((Math.floor(c.a) % 30) + 30) % 30; if (n !== c.f) { c.f = n; c.pic.style.backgroundPosition = (n / 29 * 100).toFixed(3) + "% 0"; }
        c.el.style.transform = "translate3d(" + (c.x[0] - 48).toFixed(1) + "px," + (c.y[0] - 48).toFixed(1) + "px,0) rotate(" + (Math.sin(T * .4 + i) * 14).toFixed(1) + "deg) scale(" + (c.s[0] * size / 96).toFixed(3) + ")";
      });
      var h = near > .93 ? 1 : 0; if (h !== home) { home = h; if (h && G.ground.coinIn) G.ground.coinIn(); }
    });
  });

  /* ---- a loose thread that follows your hand and settles */
  part(function () {
    if (!F.fine) return; var cv = doc.createElement("canvas"), n = 26, P = [], g = cv.getContext("2d"), q = 1, busy = 0, clear = true; cv.className = "stray"; cv.setAttribute("aria-hidden", "true"); $(".page").insertBefore(cv, $("#world").nextSibling); for (var i = 0; i < n; i++) P.push({ x: -200, y: -200, px: -200, py: -200 });
    sizes.push(function () { q = Math.min(1.5, window.devicePixelRatio || 1); cv.width = G.W * q; cv.height = G.H * q; });
    var y0 = G.Y; jobs.push(function (t, dt) {
      var dy = G.Y - y0; y0 = G.Y; if (!G.mouse.on || t - G.mouse.t > 2600) { if (!clear) { busy -= dt * 1.6; if (busy <= 0) { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); clear = true; return; } } else return; } else busy = Math.min(1, busy + dt * 2); if (clear) { clear = false; P.forEach(function (p) { p.x = p.px = G.mouse.x; p.y = p.py = G.mouse.y; }); }
      P[0].x = lerp(P[0].x, G.mouse.x, 1 - Math.exp(-24 * dt)); P[0].y = lerp(P[0].y, G.mouse.y, 1 - Math.exp(-24 * dt));
      for (var i = 1; i < n; i++) { var p = P[i], vx = (p.x - p.px) * .965, vy = (p.y - p.py) * .965; p.px = p.x; p.py = p.y; p.x += vx + Math.sin(t * .0011 + i * .5) * .05; p.y += vy + .05 - dy * .10; } for (var k = 0; k < 4; k++) for (i = 1; i < n; i++) { var a = P[i - 1], b = P[i], x = b.x - a.x, y = b.y - a.y, d = Math.hypot(x, y) || 1, e = (d - 13) / d * (i === 1 ? 1 : .5); if (i > 1) { a.x += x * e; a.y += y * e; } b.x -= x * e; b.y -= y * e; }
      g.setTransform(q, 0, 0, q, 0, 0); g.clearRect(0, 0, G.W, G.H); g.lineCap = "round"; [["#1fb273", 2.6, .30, 0], ["#8dffc8", 1, .9, 0], ["#f3cd5a", .9, .8, 3.4]].forEach(function (s) { g.strokeStyle = s[0]; g.lineWidth = s[1]; for (var i = 1; i < n - 1; i++) { var w = function (j) { var u = Math.sin(j * .9 + t * .002) * s[3] * j / n; return [P[j].x + u, P[j].y + u * .6]; }, a = w(i - 1), b = w(i), c = w(i + 1); g.globalAlpha = s[2] * busy * (1 - i / n); g.beginPath(); g.moveTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); g.quadraticCurveTo(b[0], b[1], (b[0] + c[0]) / 2, (b[1] + c[1]) / 2); g.stroke(); } }); g.globalAlpha = 1;
    });
  });

  /* ---- a press on any button is felt by the cloth */
  doc.addEventListener("click", function (e) { var a = G.ground.api, b = e.target.closest && e.target.closest(".btn, .coin-b, .step-t"); if (b && a && a.live && body.classList.contains("landing")) { a.ripple(a.xy(e.clientX || G.W / 2, e.clientY || G.H / 2), 1); } });
})();
