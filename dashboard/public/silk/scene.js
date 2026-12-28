/* scene.js: the Overview as a place. The same silk, lit for the hour it is in India: dawn, day, dusk or night. The day is a dome of
   threads over it, your posting windows are lengths of silk on that dome, and the pill is the sun. Pull it and the light moves with it.
   What waits for your yes stands in the valley. Everything read or pressed here is app.js's own, moved to its place; the drawings are
   hidden from screen readers. Order: 1 small tools, 2 the light, 3 the dome, 4 lettering, 5 since you were last here, 6 putting the
   page together, 7 fourteen days and the latest prints, 8 the moment something goes out. Style: scene.css. */
(function () {
  "use strict";
  var F = window.rxtFeel, K = window.RXTKit, T = window.RXTThreads, D = document, root = D.documentElement; if (!F || !K || !T) return;
  var $ = F.$, $$ = F.$$, clamp = F.clamp, lerp = F.lerp, ease = F.ease, smooth = F.smooth, still = F.still, fine = F.fine, TAU = Math.PI * 2;
  var small = window.matchMedia("(max-width: 900px)"), light = function () { return root.getAttribute("data-desk") === "light"; };

  /* ================================================================ 1. small tools */
  function make(tag, cls, html) { var e = D.createElement(tag); e.className = cls; if (html) e.innerHTML = html; return e; }
  function art(tag, cls, html) { var e = make(tag, cls, html); e.setAttribute("aria-hidden", "true"); return e; }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function stored(k, v) { try { if (v === undefined) return JSON.parse(localStorage.getItem(k) || "null"); localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} return null; }
  var clock = null; try { clock = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false }); } catch (e) {}
  function india() { if (!clock) { var d = new Date(); return d.getHours() * 60 + d.getMinutes(); } var p = {}; clock.formatToParts(new Date()).forEach(function (q) { p[q.type] = q.value; }); return (+p.hour % 24) * 60 + +p.minute; }

  /* ================================================================ 2. the light: two plates of the same cloth cross over as the hour does, and a third, lit from the other side, follows your hand */
  var KEYS = [[0, "night"], [285, "night"], [350, "dawn"], [470, "dawn"], [560, "day"], [960, "day"], [1065, "dusk"], [1150, "dusk"], [1230, "night"], [1440, "night"]];
  function hour(m) { for (var i = 1; i < KEYS.length; i++) if (m <= KEYS[i][0]) { var a = KEYS[i - 1], b = KEYS[i], k = a[1] === b[1] ? 0 : smooth((m - a[0]) / (b[0] - a[0])); return { a: a[1], b: b[1], k: k }; } return { a: "night", b: "night", k: 0 }; }
  function plates(box) {
    var set = {}, near = $(".v-near", box), far = $(".v-far", box), size = small.matches ? "tall" : "wide";
    function img(name, host) { var i = new Image(); i.alt = ""; i.decoding = "async"; i.draggable = false; if (size === "wide") { i.srcset = "/silk/land/" + name + "-m.webp?1 1600w, /silk/land/" + name + ".webp?1 2400w"; i.sizes = "100vw"; } i.src = "/silk/land/" + name + ".webp?1"; i.style.opacity = "0"; host.appendChild(i); i.addEventListener("load", function () { i._ok = true; box.classList.add("has-land"); if (box.relight) box.relight(); }); return i; }
    function get(h) { if (!set[h]) set[h] = { a: img(size + "-" + h + "-a", far), n: img(size + "-" + h + "-n", near), b: null }; return set[h]; }
    function show(i, v) { if (!i) return; var s = i._ok ? v : 0; if (i._v === s) return; i._v = s; i.style.opacity = s.toFixed(3); i.style.visibility = s > .003 ? "visible" : "hidden"; }
    return { get: get, paint: function (L, turn) {
      var A = get(L.a), B = L.k > .001 ? get(L.b) : null; if (fine && turn > .02 && size === "wide") [A, B].forEach(function (s, i) { if (s && !s.b && s.a._ok) s.b = img(size + "-" + [L.a, L.b][i] + "-b", far); });
      Object.keys(set).forEach(function (h) { var s = set[h], base = h === L.a ? 1 : h === L.b ? L.k : 0; if (h === L.b && h !== L.a && L.k > .001) { [s.a, s.b, s.n].forEach(function (i) { if (i) i.style.zIndex = 1; }); } else [s.a, s.b, s.n].forEach(function (i) { if (i) i.style.zIndex = 0; }); show(s.a, base); show(s.n, base); show(s.b, base * turn); });
    }, warm: function () { ["dawn", "day", "dusk", "night"].forEach(get); } };
  }

  /* ================================================================ 3. the dome: 06:00 at its left foot, midnight at its right. Threads that swell into silk where a slot is */
  function dome(V) {
    var cv = V.cv, pad = V.pad, box = V.box, sun = V.sun, tag = V.tag, u = [0, 0], aim = null, rest = 0, held = false, hx = -1, hy = -1, pull = [0, 0], from = 360, to = 1440, S = [], G = null, first = true, spin = [0, 0], lastSay = "", lastIn = "";
    function geo() { var w = cv.clientWidth, h = cv.clientHeight, sm = small.matches; G = { w: w, h: h, sm: sm, cx: w * .5, cy: h * (sm ? .80 : .88), rx: w * (sm ? .40 : .43), ry: h * (sm ? .66 : .75), a: .02 }; } geo();
    var ang = function (q) { return Math.PI + G.a - q * (Math.PI + G.a * 2); }, P = function (q, r) { var a = ang(q); return [G.cx + (G.rx + r) * Math.cos(a), G.cy - (G.ry + r) * Math.sin(a), a]; }, X = function (m) { return (m - from) / (to - from); };
    function near(x, y) { var a = Math.atan2((G.cy - y) / G.ry, (x - G.cx) / G.rx); if (a < -Math.PI / 2) a += TAU; return clamp((Math.PI + G.a - a) / (Math.PI + G.a * 2), 0, 1); }
    function off(x, y) { return Math.abs(Math.hypot((x - G.cx) / G.rx, (y - G.cy) / G.ry) - 1) * Math.min(G.rx, G.ry); }
    function set(e) { var r = cv.getBoundingClientRect(); aim = near(e.clientX - r.left, e.clientY - r.top); rest = performance.now() + 2600; cv.wake(); }
    F.drag(sun, { start: function (s, e) { held = true; box.classList.add("is-pulled"); V.warm(); set(e); }, move: function (s, e) { set(e); }, end: function () { held = false; rest = performance.now() + 2600; box.classList.remove("is-pulled"); cv.wake(); } });
    /* anywhere on the threads themselves takes hold of the sun too */
    F.drag(pad, { late: true, start: function (s, e) { var r = cv.getBoundingClientRect(); if (off(e.clientX - r.left, e.clientY - r.top) > 34) return false; V.warm(); if (!s.touch) { held = true; set(e); } }, move: function (s, e) { if (s.touch && s.far < 7) return; held = true; set(e); }, end: function (s, e) { if (s.touch && s.far < 7) set(e); held = false; rest = performance.now() + 2600; } });
    sun.addEventListener("keydown", function (e) { var d = { ArrowRight: 15, ArrowUp: 15, ArrowLeft: -15, ArrowDown: -15 }[e.key]; if (!d) return; e.preventDefault(); aim = clamp((aim === null ? u[0] : aim) + d / (to - from), 0, 1); rest = performance.now() + 6000; V.warm(); cv.wake(); F.tick(.5); });
    if (fine) box.addEventListener("pointermove", function (e) { var r = cv.getBoundingClientRect(); hx = e.clientX - r.left; hy = e.clientY - r.top; });
    new ResizeObserver(function () { geo(); place(); cv.wake(); }).observe(cv); new ResizeObserver(function () { box.style.setProperty("--day-y", pad.offsetTop + "px"); }).observe($(".v-copy", box)); var ww = 0; window.addEventListener("resize", function () { var l = $("#day-line", box); if (l && innerWidth !== ww) { ww = innerWidth; two(l); } }); if (D.fonts && D.fonts.ready) D.fonts.ready.then(function () { var l = $("#day-line", box); if (l) two(l); });
    function place() { V.names.forEach(function (n, i) { var s = S[i]; if (!s) return; var q = P((X(s.from) + X(s.to)) / 2, G.sm ? -30 : -46), a = q[2]; n.style.left = q[0].toFixed(1) + "px"; n.style.top = q[1].toFixed(1) + "px"; n.style.translate = (-50 - 50 * Math.cos(a)).toFixed(1) + "% " + (-50 + 50 * Math.sin(a)).toFixed(1) + "%"; }); }
    K.live(cv, function (b, t, dt) {
      if (!G.w || G.w !== b.w) { geo(); place(); } var g = b.g, C = T.pal(), now = india(), idle = clamp(X(now), 0, 1), go = aim !== null && (held || performance.now() < rest) ? aim : idle; if (go !== aim) aim = null;
      if (first) { first = false; u[0] = still() || !V.enter ? idle : 0; } var was = u[0]; ease(u, go, held ? 420 : 26, still() ? 1 : dt); ease(spin, clamp((u[0] - was) / Math.max(dt, .008) * 26, -38, 38), 60, dt); var x = u[0], m = from + x * (to - from), n = G.sm ? 5 : 7, st = G.sm ? 150 : 260;
      function swell(q) { for (var i = 0, a = 0; i < S.length; i++) if (!S[i].off) { var c = (X(S[i].from) + X(S[i].to)) / 2, w = (X(S[i].to) - X(S[i].from)) / 2; a += Math.exp(-Math.pow((q - c) / (w * 1.04), 8)); } return Math.min(1, a); }
      function r(q, k) { var z = k - .5, s = swell(q), p = 0; if (hx >= 0 && !still()) { var o = P(q, 0), d = Math.hypot(o[0] - hx, o[1] - hy); p = Math.exp(-d * d / 2600) * 9; } var y = Math.exp(-Math.pow((q - x) * 26, 2)); return z * (5 + (G.sm ? 15 : 25) * s) + Math.sin(q * 26 + z * 5 + t * .7) * (1 - s) * 1.6 + p * (z * 2.2 + .4) + y * z * (G.sm ? 16 : 26); }
      function line(a, z, k) { g.beginPath(); var c = Math.max(6, Math.ceil((z - a) * st)); for (var j = 0; j <= c; j++) { var q = a + (z - a) * j / c, e = P(q, r(q, k)); if (j) g.lineTo(e[0], e[1]); else g.moveTo(e[0], e[1]); } }
      g.lineCap = "round"; for (var i = 0; i < n; i++) { var k = i / (n - 1), rare = i === n >> 1; line(0, 1, k); g.strokeStyle = rare ? C.rare : i % 2 ? C.line2 : C.line; g.lineWidth = rare ? 1.3 : .9; g.globalAlpha = rare ? .95 : .5; g.stroke(); } g.globalAlpha = 1;
      /* the hours, cut into the inside of the dome */
      g.strokeStyle = C.soft; g.fillStyle = C.soft; g.textAlign = "center"; g.textBaseline = "middle"; g.font = "500 " + (G.sm ? 10 : 11.5) + 'px "Instrument Sans"';
      for (var h = from; h <= to; h += 30) { var q = X(h), big = h % 180 === 0, a = P(q, -(G.sm ? 15 : 22)), z = P(q, -(G.sm ? 15 : 22) - (big ? 9 : 4)); g.globalAlpha = big ? .8 : .32; g.lineWidth = 1; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(z[0], z[1]); g.stroke(); if (big && !G.sm && !S.some(function (s) { return h > s.from && h < s.to; })) { var e = P(q, -46); g.globalAlpha = .72; g.fillText(T.hm(h), e[0], e[1]); } } g.globalAlpha = 1;
      /* a slot that has posted is closed silk; one that is open now fills as the sun crosses it; one to come is gold thread */
      S.forEach(function (s) {
        var a = X(s.from), z = X(s.to), c = s.off ? a : s.done ? z : clamp(x, a, z), R = C.r, N = G.sm ? 11 : 19, L = Math.max(4, Math.round((z - a) * 60));
        if (c > a + .001) for (var i = 0; i < N; i++) for (var j = 0; j < L; j++) { var q0 = a + (c - a) * j / L, q1 = a + (c - a) * (j + 1.12) / L, k = (i + .5) / N, v = .5 + .5 * Math.sin(k * 9 + Math.sin(q0 * 22 + t * .5) * .9 + q0 * 15 - t * .2), p = P(q0, r(q0, k)), o = P(Math.min(q1, c), r(Math.min(q1, c), k)); g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(o[0], o[1]); g.strokeStyle = R[Math.round(clamp(.16 + .60 * v * v, 0, 1) * 47)]; g.lineWidth = (G.sm ? 1.9 : 2.1); g.stroke(); }
        [0, 1].forEach(function (k) { line(a, z, k); g.strokeStyle = s.off ? C.line : C.gold; g.globalAlpha = s.off ? .35 : .95; g.lineWidth = s.off ? 1 : 1.5; g.setLineDash(s.off ? [2, 6] : []); g.stroke(); g.setLineDash([]); }); [a, z].forEach(function (q) { var p = P(q, r(q, 0) - 4), o = P(q, r(q, 1) + 4); g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(o[0], o[1]); g.strokeStyle = C.gold; g.lineWidth = 1; g.globalAlpha = s.off ? .3 : .9; g.stroke(); }); g.globalAlpha = 1;
      });
      var o = P(x, 0), tilt = (Math.PI / 2 - o[2]) * 180 / Math.PI; sun.style.transform = "translate3d(" + o[0].toFixed(1) + "px," + o[1].toFixed(1) + "px,0) translate(-50%,-50%)"; V.orb.style.transform = "translate3d(" + o[0].toFixed(1) + "px," + o[1].toFixed(1) + "px,0) translate(-50%,-50%) rotate(" + (tilt + spin[0]).toFixed(1) + "deg)"; V.sunAt(o[0], o[1], x);
      var here = S.filter(function (s) { return !s.off && m >= s.from && m <= s.to; })[0], next = S.filter(function (s) { return !s.off && s.from > m; })[0], early = aim === null && now < from && x < .004, live = early || aim === null && Math.abs(m - now) < 4, hm = T.hm(live ? now : m), say = here ? here.name + (here.done ? ", posted at " + T.hm(here.done) : live ? " is open until " + T.hm(here.to) : ", " + T.hm(here.from) + " to " + T.hm(here.to)) : next ? next.name + " opens at " + T.hm(next.from) : "The slots are over";
      if (hm + say !== lastSay) { lastSay = hm + say; tag.firstChild.textContent = hm; tag.lastChild.textContent = say; sun.setAttribute("aria-valuenow", String(Math.round(m))); sun.setAttribute("aria-valuetext", hm + ". " + say); } var inn = here ? here.name : ""; if (inn !== lastIn) { if (aim !== null && !live) { F.tick(1.1); F.buzz(9); F.pluck(here ? 196 : 131, .5); } lastIn = inn; V.hot(here ? S.indexOf(here) : -1); } if (!tag._w || tag._t !== lastSay) { tag._t = lastSay; tag._w = tag.offsetWidth; tag._h = tag.offsetHeight; } var tp = P(x, -62), tl = tp[0] - tag._w * (.5 + .5 * Math.cos(o[2])), tt = Math.min(tp[1], G.cy - (x > .8 ? G.w < 700 ? 150 : 112 : 96)); V.names.forEach(function (n, i) { var on = !!here && S[i] === here, e = S[i]; if (!on && e && !G.sm) { if (!n._w) { n._w = n.offsetWidth; n._h = n.offsetHeight; } var q = P((X(e.from) + X(e.to)) / 2, -46), nl = q[0] - n._w * (.5 + .5 * Math.cos(q[2])), nt = q[1] - n._h * (.5 - .5 * Math.sin(q[2])); on = tl < nl + n._w + 6 && nl < tl + tag._w + 6 && tt < nt + n._h + 4 && nt < tt + tag._h + 4; } if (n._on !== on) { n._on = on; n.classList.toggle("is-here", on); } });
      var ip = P(x, -62); tag.style.transform = G.sm ? "translate3d(" + G.cx.toFixed(1) + "px," + (G.cy - G.ry * .89).toFixed(1) + "px,0)" : "translate3d(" + ip[0].toFixed(1) + "px," + Math.min(ip[1], G.cy - (x > .8 ? G.w < 700 ? 150 : 112 : 96)).toFixed(1) + "px,0) translate(" + (-50 - 50 * Math.cos(o[2])).toFixed(1) + "%,0)"; V.light(early ? now : m); if (still() || !held && Math.abs(u[1]) < .0004 && Math.abs(go - x) < .0004 && !G.sm) return;
    });
    return { slots: function (l, a, z) { S = l; from = a; to = z; geo(); place(); cv.wake(); }, wake: function () { cv.wake(); }, go: function (m) { aim = clamp(X(m), 0, 1); rest = performance.now() + 3200; V.warm(); cv.wake(); } };
  }

  /* the sky is engraved: fine lines that bend round the sun, as on a banknote */
  function sky(cv) {
    var at = [0, 0], done = "", want = false; function draw() {
      want = false; var b = K.board(cv), g = b.g, w = b.w, h = b.h, C = light(), sm = small.matches, gap = sm ? 6.5 : 7, sx = at[0], sy = at[1], R = sm ? 120 : 230; g.lineWidth = .8; g.strokeStyle = C ? "#1a6b49" : "#8fe0b8";
      for (var y = -40; y < h; y += gap) { var fade = 1 - Math.pow(clamp(y / h, 0, 1), 1.6); g.globalAlpha = (C ? .26 : .17) * fade; g.beginPath(); for (var x = 0; x <= w; x += 12) { var dx = x - sx, dy = y - sy, d = Math.hypot(dx, dy * 1.15), k = Math.exp(-d * d / (R * R)), v = y + (dy < 0 ? -1 : 1) * k * (sm ? 30 : 54) + Math.sin(x * .006 + y * .02) * 5; if (x) g.lineTo(x, v); else g.moveTo(x, v); } g.stroke(); }
      g.strokeStyle = C ? "#8a6410" : "#f3cd5a"; for (var i = 0; i < (sm ? 9 : 15); i++) { var r = (sm ? 28 : 46) + i * (sm ? 5 : 7.5); g.globalAlpha = .5 * Math.pow(1 - i / (sm ? 9 : 15), 1.7); g.beginPath(); for (var a = 0; a <= 120; a++) { var th = a / 120 * TAU, q = r + Math.sin(th * 12 + i * .9) * 2.6; if (a) g.lineTo(sx + Math.cos(th) * q, sy + Math.sin(th) * q); else g.moveTo(sx + q, sy + Math.sin(i * .9) * 0); } g.stroke(); } g.globalAlpha = 1;
    }
    return function (x, y) { var k = Math.round(x) + "," + Math.round(y) + root.getAttribute("data-desk") + cv.clientWidth; if (k === done) return; done = k; at = [x, y]; if (!want) { want = true; requestAnimationFrame(draw); } };
  }

  /* ================================================================ 4. lettering: large words of the serif; letters near your hand grow heavy and rise */
  var CATCH = /^(a|an|and|at|by|for|from|in|is|it|its|of|on|or|per|the|to|with|your|you|have|has|are)$/i, sets = [];
  function letters(el) {
    var said = clean(el.textContent); if (!said || el._said === said && $(".lt", el)) return; el._said = said; el.setAttribute("aria-label", said); el.textContent = ""; var L = []; var w = said.split(" ");
    w.forEach(function (x, i) { var s = art("span", "wd" + (w.length > 2 && CATCH.test(x) ? " wd-i" : "")); x.split("").forEach(function (c) { var l = make("i", "lt"); l.textContent = c; l.style.setProperty("--n", L.length); s.appendChild(l); L.push({ el: l, k: 0, v: 0 }); }); el.appendChild(s); if (i < w.length - 1) el.appendChild(D.createTextNode(" ")); }); el._l = L; sets = sets.filter(function (e) { return e.isConnected && e !== el; }); sets.push(el);
  }
  /* the line keeps to two rows, so it stays on the silk: longer words are set a little smaller */
  function two(el) { el.style.fontSize = ""; var f = parseFloat(getComputedStyle(el).fontSize), n = 0; while (el.offsetHeight > f * .88 * 2.4 && n++ < 12) { f *= .93; el.style.fontSize = f.toFixed(1) + "px"; } }
  var mx = -1e4, my = -1e4, run = false; function press(dt) {
    var busy = false; sets.forEach(function (el) { if (!el.isConnected) return; var b = el.getBoundingClientRect(); if (b.bottom < -80 || b.top > innerHeight + 80) return; var em = parseFloat(getComputedStyle(el).fontSize) || 80; el._l.forEach(function (l) { var x = l.x === undefined || l.w0 !== b.width ? (l.w0 = b.width, l.x = l.el.offsetLeft + l.el.offsetWidth / 2, l.y = l.el.offsetTop + l.el.offsetHeight / 2, l.x) : l.x, d = Math.hypot(b.left + x - mx, (b.top + l.y - my) * .8) / (em * 1.15), to = Math.exp(-d * d); l.v += ((to - l.k) * 120 - l.v * 17) * dt; l.k += l.v * dt; if (Math.abs(l.v) > .002 || Math.abs(to - l.k) > .002) busy = true; else l.k = to; var q = l.k.toFixed(3); if (q !== l.q) { l.q = q; l.el.style.setProperty("--k", q); } }); }); return (run = busy);
  }
  if (fine) D.addEventListener("pointermove", function (e) { mx = e.clientX; my = e.clientY; if (!run && sets.length && !still()) { run = true; K.job(press); } }, { passive: true });

  /* ================================================================ 5. since you were last here: counted in this browser, from what the page itself says */
  var seen = null;
  function count(P) { var f = $("#followers", P), n = f && parseInt(clean(f.textContent).replace(/[^\d]/g, ""), 10), a = $(".callout.bad strong", P), m = a && /(\d+) open alert/.exec(a.textContent); return { t: Date.now(), f: n && !/[KMk]/.test(f.textContent) ? n : null, p: $$(".fn[data-key]", P).map(function (b) { return b.dataset.key; }), a: m ? +m[1] : 0 }; }
  function ago(ms) { var m = Math.round(ms / 6e4), h = Math.round(m / 60), d = Math.round(h / 24); return m < 60 ? m + " minutes ago" : h < 24 ? (h === 1 ? "an hour ago" : h + " hours ago") : d === 1 ? "yesterday" : d + " days ago"; }
  function since(P, box) {
    var me = count(P); if (!seen) { seen = stored("rxt-seen") || {}; if (seen.last && Date.now() - seen.last.t > 25 * 6e4) seen.base = seen.last; } if (me.p.length) { if (me.f === null && seen.last) me.f = seen.last.f; seen.last = me; stored("rxt-seen", seen); }
    var b = seen.base, l = []; if (!b || Date.now() - b.t < 6e4) { box.hidden = true; return; } box.hidden = false; var had = {}; b.p.forEach(function (k) { had[k] = 1; }); var out = me.p.filter(function (k) { return !had[k]; }), df = me.f !== null && b.f ? me.f - b.f : 0;
    if (df) l.push("<b>" + (df > 0 ? "+" : "\u2212") + Math.abs(df).toLocaleString("en-IN") + "</b> follower" + (Math.abs(df) === 1 ? "" : "s")); if (out.length) l.push("<b>" + out.length + "</b> post" + (out.length > 1 ? "s" : "") + " went out"); if (me.a > b.a) l.push("<b>" + (me.a - b.a) + "</b> new alert" + (me.a - b.a > 1 ? "s" : ""));
    var html = "<span>" + (l.length ? "Since you looked in " + ago(Date.now() - b.t) : "All quiet since you looked in " + ago(Date.now() - b.t)) + "</span>" + l.map(function (x) { return "<span>" + x + "</span>"; }).join(""); if (box._h !== html) { box._h = html; box.innerHTML = html; } P.dataset.fresh = out.join(" "); $$(".fn[data-key]", P).forEach(function (e) { e.classList.toggle("is-new", out.indexOf(e.dataset.key) >= 0); });
  }

  /* ================================================================ 6. putting the Overview together */
  var V = null;
  function vista() {
    var box = make("section", "vista"); box.setAttribute("aria-label", "Today");
    box.innerHTML = '<div class="v-sky" aria-hidden="true"><i></i><i></i><canvas></canvas></div><div class="v-dome" aria-hidden="true"><canvas></canvas><i class="v-orb"></i></div><div class="v-far" aria-hidden="true"></div><div class="v-stand"></div><div class="v-near" aria-hidden="true"></div><div class="v-day"><div class="v-names" aria-hidden="true"></div><button type="button" class="v-sun" role="slider" aria-label="The hour. Pull it to see the light and the slots at another time" aria-valuemin="360" aria-valuemax="1440"></button><p class="v-tag" aria-hidden="true"><b></b><span></span></p></div><div class="v-copy"></div><div class="v-ask"></div><div class="v-slots"></div>';
    var v = { box: box, cv: $(".v-dome canvas", box), pad: $(".v-day", box), orb: $(".v-orb", box), sun: $(".v-sun", box), tag: $(".v-tag", box), names: [], enter: true, on: -1 }, pl = plates(box), eng = sky($(".v-sky canvas", box)), turn = [0, 0], aim = 0, m = india(), key = "", par = [0, 0], tx = 0, ty = 0, sk = $$(".v-sky i", box);
    v.warm = function () { pl.warm(); }; box.relight = function () { key = ""; v.light(m); };
    v.light = function (now) { m = now; var L = hour(m), k = L.a + L.b + L.k.toFixed(3) + turn[0].toFixed(3); if (k === key) return; key = k; pl.paint(L, turn[0]); sk[0].dataset.h = L.a; sk[1].dataset.h = L.b; sk[1].style.opacity = L.k.toFixed(3); box.dataset.h = L.k > .5 ? L.b : L.a; };
    v.sunAt = function (x, y, q) { var d = v.pad, X = d.offsetLeft + x, Y = d.offsetTop + y; box.style.setProperty("--sx", X.toFixed(0) + "px"); box.style.setProperty("--sy", Y.toFixed(0) + "px"); eng(X, Y); };
    v.hot = function (i) { $$(".slot", box).forEach(function (s, j) { s.classList.toggle("is-lit", i === j); }); };
    if (fine) { var go = false, step = function (dt) { ease(turn, aim, 14, dt); ease(par, tx, 20, dt); box.style.setProperty("--px", par[0].toFixed(4)); v.light(m); if (Math.abs(turn[1]) + Math.abs(par[1]) < .0006 && Math.abs(turn[0] - aim) < .002) { go = false; return false; } }; box.addEventListener("pointermove", function (e) { if (still()) return; aim = smooth(e.clientX / innerWidth) * .92; tx = e.clientX / innerWidth - .5; if (!go) { go = true; K.job(step); } }, { passive: true }); }
    v.dome = dome(v); return v;
  }
  function overview(P) {
    if ($(":scope > .vista", P)) { since(P, $(".v-since", V.box)); late(P); return; }
    if (!V) V = vista(); else V.enter = false; var B = V.box, Q = function (s) { return $(s, P); }, head = Q(":scope > .page-head"), day = Q("#day"), draft = Q("#draft"), stats = Q(".ov-stats"), track = day && $(".track", day); if (!day || !stats) return;
    P.insertBefore(B, P.firstChild); var copy = $(".v-copy", B), ask = $(".v-ask", B), figs = make("div", "v-figs"), stand = $(".v-stand", B), slots = $(".v-slots", B); [copy, ask, stand, slots].forEach(function (e) { e.textContent = ""; });
    /* the words on the left: what changed, where the day stands, and anything that needs you */
    var line = $("#day-line", day), sub = $("#day-sub", day), mark = make("p", "v-since"); copy.appendChild(head); copy.appendChild(mark); copy.appendChild(figs); copy.appendChild(line); copy.appendChild(sub); $$(":scope > .callout", P).forEach(function (c) { copy.appendChild(c); }); letters(line); two(line); new MutationObserver(function () { if (!$(".lt", line)) { letters(line); two(line); } }).observe(line, { childList: true });
    /* what stands in the valley: the post that waits for you, or else the last one that went out */
    if (draft) { draft.className = "v-draft"; stand.appendChild($("#draft-thumb", draft)); $("#draft-thumb", stand).tabIndex = -1; ask.appendChild(draft); }
    figs.appendChild(stats); var bot = $(".value-badge", stats), busy = $(".v-bot", B); if (busy) busy.remove(); if (bot) { bot = bot.closest(".tile"); bot.classList.add("v-bot"); B.appendChild(bot); } var list = $(".slots", day), extra = $(":scope > p", day), plan = $(".day-head a", day); slots.appendChild(list); if (extra) slots.appendChild(extra); if (plan) { plan.className = "go"; slots.appendChild(plan); }
    day.className = "v-ledger"; day.hidden = true; B.appendChild(day);   /* the bar of hours stays in the page: the clock is read from it */
    /* the dome reads its windows from the page's own bar */
    var n = track && $(".track-now", track), a = n ? +n.dataset.from : 360, z = n ? +n.dataset.to : 1440, num = function (s) { return (s.match(/-?[\d.]+(?=%)/g) || []).map(Number); }, cards = $$(".slot", list), names = cards.map(function (c) { return clean($(".slot-name", c).textContent).toLowerCase(); });
    var S = $$(".track-win", track).map(function (e) { var l = num(e.style.left)[0], w = num(e.style.width), end = w.length > 1 ? w[0] : l + w[0], nm = clean($("b", e).textContent), c = cards[names.indexOf(nm.toLowerCase())], p = c && /Posted (\d+):(\d+)/.exec(clean(c.textContent)); return { name: nm, from: Math.round(a + l / 100 * (z - a)), to: Math.round(a + end / 100 * (z - a)), off: e.classList.contains("off"), done: p ? +p[1] * 60 + +p[2] : 0, card: c }; });
    var nb = $(".v-names", B); nb.textContent = ""; V.names = S.map(function (s) { var e = make("p", "v-name" + (s.off ? " is-off" : s.done ? " is-done" : ""), "<b></b><span></span>"); e.firstChild.textContent = s.name; e.lastChild.textContent = s.off ? "off today" : s.done ? "posted " + T.hm(s.done) : T.hm(s.from) + " to " + T.hm(s.to); nb.appendChild(e); return e; }); V.dome.slots(S, a, z); S.forEach(function (s) { if (s.card && fine) s.card.addEventListener("mouseenter", function () { V.dome.go((s.from + s.to) / 2); }); });
    greet(P); since(P, mark); fort(P); bands(P); late(P); V.dome.wake(); if (V.enter && !still()) { B.classList.add("is-first"); setTimeout(function () { B.classList.remove("is-first"); V.enter = false; }, 2600); } if (V.box.relight) V.box.relight();
    if (!small.matches && !V.idle) { V.idle = 1; setTimeout(function () { if (V.box.isConnected) V.warm(); }, 5000); }
  }
  /* things that arrive a moment later: pictures, the followers, the latest posts */
  function late(P) {
    var stand = V && $(".v-stand", V.box); if (stand && !$("#draft-thumb", stand)) { var c = $("#latest-posts .post-card", P), im = c && $("img", c); if (im && !$(".v-last", stand)) { var b = make("button", "thumb v-last"); b.type = "button"; b.setAttribute("aria-label", "Open the last post"); b.appendChild(im.cloneNode()); b.onclick = function () { var x = $("#latest-posts .post-card", P); if (x) x.click(); }; stand.textContent = ""; stand.appendChild(b); $(".v-ask", V.box).innerHTML = ""; var t = make("p", "v-lastly", "<span>Went out last</span><b></b>"); t.lastChild.textContent = clean(($(".topic", c) || {}).textContent); $(".v-ask", V.box).appendChild(t); } }
    hang(P);
  }

  /* ================================================================ 7. fourteen days, with the latest prints hung from their own days */
  function fort(P) {
    var pair = $(".ov-pair", P), g = pair && $(".fn-grid", pair), late = $("#latest-posts", P); if (!g || !late) return; var card = g.closest("section"), last = late.closest("section"), box = make("div", "days"); pair.parentNode.insertBefore(box, pair); box.appendChild(art("canvas", "days-cv")); card.className = "days-line"; last.className = "days-prints"; box.appendChild(card); box.appendChild(last);
    /* press any day and a wave runs out from it over the fortnight, and up the threads the prints hang by */
    g.addEventListener("pointerdown", function (e) {
      var f = e.target.closest(".fn"); if (!f || still()) return; var o = f.getBoundingClientRect(), ox = o.left + o.width / 2, oy = o.top + o.height / 2;
      $$(".fn", g).forEach(function (c, i) { var b = c.getBoundingClientRect(), far = Math.hypot(b.left + b.width / 2 - ox, (b.top + b.height / 2 - oy) * 1.2) / Math.max(14, o.width) * 46; clearTimeout(c._w); c._w = setTimeout(function () { c.classList.toggle("is-struck", false); void c.offsetWidth; c.classList.add("is-struck"); if (i % 3 === 0) F.tick(.35); }, far); });
      (hung || []).forEach(function (q) { if (!q.k) return; var b = q.k.getBoundingClientRect(); setTimeout(function () { q.s[1] += 130; q.r[1] += (b.left - ox > 0 ? 1 : -1) * 16; cv.wake(); }, Math.abs(b.left - ox) / Math.max(14, o.width) * 46); });
    });
    var cv = $(".days-cv", box);
    var s = $(".card-head .muted", card), m = s && /(\d+) of (\d+)/.exec(s.textContent); if (m) { s.className = "days-sum"; s.innerHTML = "<b></b><span></span>"; s.firstChild.textContent = m[1]; s.lastChild.textContent = "of " + m[2] + " slots went out"; }
  }
  var hung = null;
  function hang(P) {
    var box = $(".days", P), cv = box && $(".days-cv", box), cards = box ? $$("#latest-posts .post-card", box) : []; if (!cv || !cards.length || box._n === cards.length + cards[0].dataset.key) return; box._n = cards.length + cards[0].dataset.key;
    cards.forEach(function (c, i) { c.style.setProperty("--i", i); }); hung = cards.map(function (c) { var k = $('.fn[data-key="' + (window.CSS && CSS.escape ? CSS.escape(c.dataset.key) : c.dataset.key) + '"]', box); return { c: c, k: k, s: [0, 0], h: [0, 0], r: [0, 0], w: 0, on: false }; });
    hung.forEach(function (q) { [q.c, q.k].forEach(function (e) { if (!e) return; e.addEventListener("pointerenter", function () { q.on = true; q.s[1] += 90; q.c.classList.add("is-on"); if (q.k) q.k.classList.add("is-on"); cv.wake(); }); e.addEventListener("pointerleave", function () { q.on = false; q.c.classList.remove("is-on"); if (q.k) q.k.classList.remove("is-on"); cv.wake(); }); }); });
    if (cv._l) return; cv._l = 1; var late = $("#latest-posts", box), left = late.scrollLeft, pull = null, held = false;
    /* the prints hang by their threads: throw the row on a phone, or pull one with the mouse, and they swing and come to rest */
    late.addEventListener("scroll", function () { var d = late.scrollLeft - left; left = late.scrollLeft; if (still()) return; (hung || []).forEach(function (q, i) { q.r[1] = clamp(q.r[1] + d * (1.5 + i * .16), -90, 90); }); cv.wake(); }, { passive: true });
    late.addEventListener("pointerdown", function (e) { held = false; var c = e.target.closest(".post-card"); if (e.pointerType !== "mouse" || e.button || !c || still()) return; pull = { q: hung.filter(function (q) { return q.c === c; })[0], x: e.clientX, far: 0 }; });
    late.addEventListener("pointermove", function (e) { if (!pull || !pull.q) return; var d = e.clientX - pull.x; pull.far = Math.max(pull.far, Math.abs(d)); if (pull.far > 5) { pull.q.to = clamp(-d * .09, -16, 16); cv.wake(); } }, { passive: true });
    D.addEventListener("pointerup", function () { if (!pull) return; var p = pull; pull = null; if (p.q) p.q.to = null; if (p.far > 5) { held = true; F.tick(1); cv.wake(); } });
    late.addEventListener("click", function (e) { if (held) { held = false; e.stopPropagation(); e.preventDefault(); } }, true);
    late.addEventListener("dragstart", function (e) { e.preventDefault(); });
    K.live(cv, function (b, t, dt) {
      (hung || []).forEach(function (q) { if (typeof q.to === "number") ease(q.r, q.to, 160, dt); else K.spring(q.r, 0, 46, dt, .13); q.r[0] = clamp(q.r[0], -13, 13); if (Math.abs(q.r[0] - q.w) > .02) { q.w = q.r[0]; q.c.style.setProperty("--lean", q.w.toFixed(2) + "deg"); } });
      var g = b.g, r = cv.getBoundingClientRect(), C = T.pal(); (hung || []).forEach(function (q, i) {
        if (!q.k || !q.c.isConnected) return; var a = q.k.getBoundingClientRect(), z = q.c.getBoundingClientRect(), x0 = a.left - r.left + a.width / 2, y0 = a.top - r.top + a.height / 2, x1 = z.left - r.left + z.width / 2, y1 = z.top - r.top + 4; if (x1 < -80 || x1 > b.w + 80) return; K.spring(q.s, 0, 60, dt, .16); ease(q.h, q.on ? 1 : 0, 60, dt);
        for (var j = 0; j < 3; j++) { var o = (j - 1) * 2.4, w = Math.sin(t * .8 + i + j) * 2 + q.s[0] * (1 + j * .3); g.beginPath(); g.moveTo(x0, y0); g.bezierCurveTo(x0 + o, y0 + (y1 - y0) * .55 + w, x1 + o * 2, y0 + (y1 - y0) * .35 + w * 2, x1 + o * 3, y1); g.strokeStyle = q.h[0] > .5 || j === 1 ? C.rare : C.line2; g.globalAlpha = j === 1 ? .95 : .35 + .5 * q.h[0]; g.lineWidth = j === 1 ? 1.2 + q.h[0] : .9; g.stroke(); } g.globalAlpha = 1;
      });
    });
  }
  /* the rest of the page, in its own order: the budget, the rules of the house, the runs */
  function greet(P) {
    var h = $(".v-copy .page-head", P), t = h && $("h1", h); if (!t || $(".ph-hello", h)) return; var n = $(".me-box b") || $(".me .name"), who = n ? n.textContent.trim().split(/[\s@.]/)[0] : "", m = Math.floor(india() / 60), e = make("p", "ph-hello");
    e.textContent = (m < 5 ? "Still up" : m < 12 ? "Good morning" : m < 17 ? "Good afternoon" : "Good evening") + (who ? ", " + who : ""); t.parentNode.insertBefore(e, t);
  }
  /* the rules said back in one sentence, read from the switches themselves */
  function told(set) {
    var head = $(".card-head", set), on = function (id) { var b = $("#" + id + " .on", set); return b ? b.textContent.trim() : ""; }; if (!head || !$("#mode", set)) return;
    var p = make("p", "rules-say"), was = ""; head.appendChild(p);
    function say() {
      var len = /(\d+)/.exec(on("reel-length")), to = $$("#xpost button", set).filter(function (b) { return b.getAttribute("aria-pressed") === "true"; }).map(function (b) { return b.textContent.trim(); }), all = ["Instagram"].concat(to), money = $("#budget-range"), v = money && money.defaultValue;
      var t = (/manual/i.test(on("mode")) ? "Every post *waits for your yes*." : "Posts *go out by themselves*.") + (len ? " Reels run *" + len[1] + " seconds*" : " Reels") + (len ? ", go" : " go") + " to *" + (all.length > 1 ? all.slice(0, -1).join(", ") + " and " + all[all.length - 1] : all[0]) + "*" + (on("ai-label") ? ", *" + (/on/i.test(on("ai-label")) ? "with" : "without") + "* the AI label" : "") + (on("reel-model") ? ", and " + (/opus/i.test(on("reel-model")) ? "ask for *Opus* first" : "use *Sonnet*") : "") + "." + (v ? " All of it within *$" + v + " a week*." : "");
      if (t === was) return; was = t; p.textContent = ""; t.split("*").forEach(function (c, i) { if (!c) return; if (i % 2) { var b = D.createElement("b"); b.textContent = c; p.appendChild(b); } else p.appendChild(D.createTextNode(c)); });
    }
    say(); new MutationObserver(say).observe(set, { subtree: true, attributes: true, attributeFilter: ["class", "aria-pressed"] });
  }
  function bands(P) {
    var bud = $("#budget", P), set = $("#settings", P), pair = $(".ov-pair", P), runs = $("#recent-runs", P); if (bud) { P.appendChild(bud); $$(".dose-stop", bud).forEach(function (s) { var r = $("#budget-range", bud); if (!s.dataset.from || !r) return; var lo = +r.min, w = +r.max - lo; s.style.setProperty("--a", ((+s.dataset.from - lo) / w).toFixed(4)); s.style.setProperty("--b", ((+s.dataset.to - lo) / w).toFixed(4)); }); }
    if (set) { set.className = "rules"; P.appendChild(set); told(set); } if (runs) { var c = runs.closest("section"); c.className = "lately"; P.appendChild(c); } if (pair) pair.remove();
  }

  /* ================================================================ 8. when something goes out, two hands meet over the page */
  function meet() {
    if (still() || $(".meet")) return; var m = art("div", "meet app-only", '<i class="m-l"></i><i class="m-r"></i><b></b>'), left = 2, t0 = Date.now(); ["/hand-left-s.webp", "/hand-right-s.webp"].forEach(function (s) { var i = new Image(); i.onload = i.onerror = function () { if (--left === 0 && Date.now() - t0 < 1600) { D.body.appendChild(m); setTimeout(function () { m.remove(); }, 3200); F.buzz([10, 60, 24]); setTimeout(function () { F.pluck(196, .9); F.pluck(294, .6); }, 760); } }; i.src = s; });
  }

  window.RXTScene = { pages: { overview: overview }, meet: meet, letters: letters, two: two, india: india, hour: hour };
})();
