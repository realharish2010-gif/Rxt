/* threads.js: drawings made of the same two things as the page, silk and the threads it comes apart into. What has happened, or is
   on, is closed silk; what is still to come, or is off, is open engraved thread. The day, the budget, the last 14 days, the comb
   under a figure, the wire of a switch, a track of music, the queue on its loom, the fuse of an alert.
   Each takes plain numbers, so any page can use them. Colours follow night and daylight. */
(function () {
  "use strict";
  var K = window.RXTKit, clamp = K.clamp, spring = K.spring, TAU = K.TAU, lg = K.lg, F0 = 360, F1 = 1440, root = document.documentElement;
  var pad = function (n) { return (n < 10 ? "0" : "") + n; }, hm = function (m) { m = Math.round(m); return pad(Math.floor(m / 60) % 24) + ":" + pad(m % 60); };
  var NIGHT = { text: "#f1f6ec", soft: "rgba(207,223,211,.9)", gold: "#f3cd5a", hot: "#ffdf8a", leaf: "#5fe0a4", on: "#1fb273", line: "#2f8f64", line2: "#58b98a", rare: "#c9a640", rose: "#ff7d88", ramp: [[2, 26, 17], [4, 66, 40], [16, 130, 80], [38, 190, 122], [150, 250, 204], [240, 255, 238]] };
  var DAY = { text: "#0a2519", soft: "rgba(29,64,48,.92)", gold: "#7a5706", hot: "#8a6410", leaf: "#06693f", on: "#0f8a57", line: "#4f8a6e", line2: "#176745", rare: "#a87d1c", rose: "#b3172c", ramp: [[3, 58, 36], [6, 92, 57], [15, 132, 82], [36, 178, 114], [142, 236, 190], [236, 255, 240]] };
  [NIGHT, DAY].forEach(function (p) { p.r = []; for (var i = 0; i < 48; i++) { var v = i / 47 * 5, a = Math.min(4, Math.floor(v)), k = v - a; p.r.push("rgb(" + [0, 1, 2].map(function (c) { return Math.round(p.ramp[a][c] + (p.ramp[a + 1][c] - p.ramp[a][c]) * k); }).join(",") + ")"); } });
  var pal = function () { return root.getAttribute("data-desk") === "light" ? DAY : NIGHT; };
  function sprite(g, n, x, y, w, h, glow, col) { var p = K.pic(n); g.save(); if (glow) { g.shadowColor = col; g.shadowBlur = glow; } if (p) g.drawImage(p, x - w / 2, y - h / 2, w, h); else { g.fillStyle = "#f3cd5a"; g.beginPath(); g.arc(x, y, Math.min(w, h) / 2, 0, TAU); g.fill(); } g.restore(); }

  /* a length of silk from u0 to u1, between the outermost of the threads f(u, k): strands laid side by side, lit across the folds */
  function cloth(g, w, f, u0, u1, t, o) {
    if (u1 - u0 < .002) return; o = o || {}; var P = pal().r, tall = Math.abs(f((u0 + u1) / 2, 1) - f((u0 + u1) / 2, 0)), top = 0; for (var q = 0; q < 5; q++) { var e = u0 + (u1 - u0) * q / 4; top = Math.max(top, Math.abs(f(e, 1) - f(e, 0))); } var n = clamp(Math.round(top / 1.7), 8, 120), m = clamp(Math.round((u1 - u0) * w / 15), 6, 96), fo = o.folds || 3.1, dim = o.dim || 0; g.lineCap = "butt";
    for (var i = 0; i < n; i++) {
      var k = (i + .5) / n, st = [], a = k * fo * TAU; for (var s = 0; s <= 6; s++) { var z = s / 6, b = .5 + .5 * Math.sin(a + Math.sin(z * 5.2 + t * .34 + (o.seed || 0)) * 1.25 + z * 2.1); b = Math.pow(b, 1.7) * (.80 + .20 * Math.sin(z * 9 + k * 4 - t * .8)); b = clamp(b * (.92 - dim) + .06, 0, 1); st.push([z, P[Math.round(b * 47)]]); }
      g.strokeStyle = lg(g, u0 * w, u1 * w, st); g.lineWidth = Math.max(1.4, tall / n + 1.1, top / n + .7); g.beginPath(); for (var j = 0; j <= m; j++) { var u = u0 + (u1 - u0) * j / m, y = f(u, k); if (j) g.lineTo(u * w, y); else g.moveTo(u * w, y); } g.stroke();
    }
  }
  /* open threads from u0 to u1; every sixth is gold */
  function open(g, w, n, f, u0, u1, t, o) {
    if (u1 - u0 < .002) return; o = o || {}; var p = pal(), m = clamp(Math.round((u1 - u0) * w / 9), 8, 150); g.lineCap = "round";
    for (var i = 0; i < n; i++) { var k = n > 1 ? i / (n - 1) : .5, rare = i % 6 === 3; g.strokeStyle = rare ? p.rare : i % 2 ? p.line2 : p.line; g.lineWidth = (o.wide || 1) * (rare ? 1.25 : 1); g.globalAlpha = (o.alpha || 1) * (rare ? .95 : .42 + .5 * Math.abs(Math.sin(k * 11 + 1))); g.beginPath(); for (var j = 0; j <= m; j++) { var u = u0 + (u1 - u0) * j / m, y = f(u, k); if (j) g.lineTo(u * w, y); else g.moveTo(u * w, y); } g.stroke(); } g.globalAlpha = 1;
  }
  function edge(g, w, f, u0, u1, col) { [0, 1].forEach(function (k) { g.beginPath(); for (var j = 0; j <= 60; j++) { var u = u0 + (u1 - u0) * j / 60, y = f(u, k); if (j) g.lineTo(u * w, y); else g.moveTo(u * w, y); } g.strokeStyle = col; g.lineWidth = 1.3; g.stroke(); }); }
  function words(g, s, x, y, size, wide, col, align) { g.textBaseline = "alphabetic"; g.textAlign = align || "center"; g.fillStyle = col; g.font = "400 " + size + 'px "RXT Flex"'; if ("fontStretch" in g) g.fontStretch = wide; g.fillText(s, x, y); if ("fontStretch" in g) g.fontStretch = "normal"; }

  /* the day: threads that draw together in each posting window. The hours behind you are silk, the hours ahead are thread, and the pill
     lies where they change. Run along it to see any hour. */
  function day(cv, o) {
    var u = [0, 0], aim = null, rest = 0, hot = [0, 0]; o.say = o.say || function () {}; var A = o.from === undefined ? F0 : o.from, B = o.to || F1, X = function (v) { return (v - A) / (B - A); };
    var at = function (x) { var r = cv.getBoundingClientRect(); aim = clamp((x - r.left) / r.width, 0, 1); rest = performance.now() + 1700; cv.wake(); };
    cv.at = function () { return u[0]; }; K.drag(cv, { start: function (x) { at(x); hot[1] = 6; }, move: function (a, b, x) { at(x); } }); cv.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") at(e.clientX); });
    K.live(cv, function (b, t, dt) {
      var g = b.g, w = b.w, sm = w < 640, q = o.quiet, foot = q ? (sm ? 48 : 56) : sm ? 58 : 78, H = b.h - foot, cy = H * .5, p = pal(), now = o.now(), idle = now === null ? .5 : clamp(X(now), 0, 1), to = aim !== null && performance.now() < rest ? aim : idle; if (to !== aim) aim = null; spring(u, to, 60, dt, .9); spring(hot, 0, 30, dt, .5); var x0 = u[0], m = A + x0 * (B - A), S = o.slots();
      function pinch(x) { for (var i = 0, a = 0; i < S.length; i++) if (!S[i].off) a += Math.exp(-Math.pow((x - (X(S[i].from) + X(S[i].to)) / 2) / ((X(S[i].to) - X(S[i].from)) * .475), 4)); return Math.min(1, a); }
      function f(x, k) { var z = k - .5, q = pinch(x), near = Math.exp(-Math.pow((x - x0) * (sm ? 9 : 17), 2)); return cy + z * H * (.86 - .52 * q) + Math.sin(x * 9 + z * 5 + t * .6) * 9 * (1 - q) + Math.sin(x * 21 - t + k * 9) * 3 * (1 - q) + near * (z < 0 ? -1 : 1) * (sm ? 13 : 22) * (1 - Math.abs(z) * 1.1) - near * z * H * .16 + hot[0] * Math.sin(x * 30 - t * 14) * Math.exp(-Math.abs(x - x0) * 7); }
      if (now === null) open(g, w, sm ? 26 : 44, f, 0, 1, t); else { open(g, w, sm ? 26 : 44, f, x0, 1, t); cloth(g, w, f, 0, x0, t, { folds: 2.6 }); edge(g, w, f, 0, x0, p.rare); }
      /* a slot that will run is a gold band on the threads; one that has posted is closed silk wherever you stand */
      S.forEach(function (s) { var a = X(s.from), z = X(s.to); if (s.off) return; if (s.done && x0 < z) cloth(g, w, f, Math.max(a, x0), z, t, { folds: 2.6 }); [a, z].forEach(function (v) { g.beginPath(); g.moveTo(v * w, f(v, 0) - 7); g.lineTo(v * w, f(v, 1) + 7); g.strokeStyle = p.gold; g.globalAlpha = .75; g.lineWidth = 1; g.stroke(); g.globalAlpha = 1; }); });
      S.forEach(function (s) { var a = (X(s.from) + X(s.to)) / 2 * w, on = m >= s.from && m <= s.to; g.globalAlpha = s.off ? .55 : 1; words(g, s.name.toUpperCase(), a, b.h - (q ? 25 : sm ? 28 : 34), q ? (sm ? 16 : 19) : sm ? 25 : on ? 50 : 42, q ? "normal" : sm ? "condensed" : on ? "normal" : "condensed", on ? p.gold : s.done ? p.leaf : p.text); g.fillStyle = p.soft; g.font = "450 " + (sm ? 11.5 : q ? 13.5 : 14) + 'px "Instrument Sans"'; g.fillText(s.note || (s.done && !sm ? "Posted at " + hm(s.done) : hm(s.from) + " to " + hm(s.to)), a, b.h - 6); g.globalAlpha = 1; });
      var bw = sm ? 58 : 88; sprite(g, "bead", clamp(x0 * w, bw / 2, w - bw / 2), cy + Math.sin(x0 * 9 + t * .6) * 4 + Math.sin(t * 1.3) * 1.5, bw, bw * .5, sm ? 18 : 30, "rgba(243,190,60,.65)"); o.say(m, S.filter(function (s) { return !s.off && m >= s.from && m <= s.to; })[0], S.filter(function (s) { return !s.off && s.from > m; })[0], aim !== null);
    });
  }
  function daySay(m, s, nx) { return s ? s.name + " slot, " + (s.done ? "posted at " + hm(s.done) : "open until " + hm(s.to)) : nx ? "Next: " + nx.name.toLowerCase() + " at " + hm(nx.from) : "The day's slots are over"; }

  /* the budget: pull the pill along. Behind it the slack threads go taut and close into silk */
  function budget(cv, input, o) {
    o = o || {}; var lo = +input.min, hi = +input.max, st = +input.step || 1, x = [o.intro ? 0 : (+input.value - lo) / (hi - lo), 0], free = null, shown = +input.value, hit = [0, 0], me = { x: 0, sealed: [0, 0], pulse: function (v) { hit[1] = v || 6; cv.wake(); } };
    function set(v) { v = clamp(Math.round((v - lo) / st) * st + lo, lo, hi); if (v === shown) return; shown = v; input.value = v; K.buzz(4); if (o.step) o.step((v - lo) / st); input.dispatchEvent(new Event("input", { bubbles: true })); } input.addEventListener("input", function () { shown = +input.value; cv.wake(); });
    var bx = function (cx) { if (input.disabled) return; var r = cv.getBoundingClientRect(); free = clamp((cx - r.left - r.height * .24) / (r.width - r.height * .48), 0, 1); set(lo + free * (hi - lo)); }, touch = false, wait = null;
    /* a finger may only be scrolling past: it has to move sideways, or tap, before anything changes */
    cv.addEventListener("pointerdown", function (e) { touch = e.pointerType !== "mouse"; }); cv.addEventListener("pointercancel", function () { wait = null; });
    K.drag(cv, { start: function (cx) { if (touch) wait = cx; else bx(cx); }, move: function (a, b, c) { if (wait !== null && Math.abs(c - wait) < 7) return; wait = null; bx(c); }, end: function () { if (wait !== null) { bx(wait); wait = null; } if (free === null) return; free = null; input.dispatchEvent(new Event("change", { bubbles: true })); cv.wake(); } });
    K.live(cv, function (b, t, dt) {
      var g = b.g, w = b.w, h = b.h, kh = h * .80, kw = kh * 150 / 320, m = h * .24, p = pal(); shown = +input.value; spring(x, free === null ? (shown - lo) / (hi - lo) : free, free === null ? 90 : 420, dt, free === null ? .55 : 1); spring(hit, 0, 40, dt, .4); var v = x[1], kx = m + clamp(x[0], -.02, 1.02) * (w - m * 2), F = kx / w; me.x = x[0]; if (o.follow) o.follow(x[0], v);
      function f(q, k) { var z = k - .5, d = q * w - kx; if (d < 0) return h / 2 + z * h * (.74 - .24 * Math.sin(clamp(q * w / kx, 0, 1) * Math.PI)) + Math.sin(q * 60 - t * 9 + k * 3) * clamp(Math.abs(v) * 1.6, 0, 3) + hit[0] * z * Math.sin(q * 20 - t * 16) * 5; var e = 1 - Math.exp(-d / 70); return h / 2 + z * h * .66 + e * (Math.sin(d * .021 + k * 6 - t * 1.5) * h * .066 + Math.sin(d * .047 - k * 4 + t) * h * .030) * (1 + clamp(Math.abs(v) * .8, 0, 1.4)); }
      open(g, w, w < 500 ? 22 : 38, f, F, 1, t, { wide: 1.15 }); cloth(g, w, f, 0, F, t, { folds: 2.8, seed: x[0] * 3 }); edge(g, w, f, 0, F, p.rare);
      g.save(); g.translate(kx, h / 2); g.rotate(clamp(v * .10, -.22, .22)); g.scale(1 + hit[0] * .02, 1 - hit[0] * .02); sprite(g, "knob", 0, 0, kw, kh, h * .10, "rgba(243,190,60,.5)"); g.restore();
    }); return me;
  }

  /* a loom: one warp for every column, drawn together at each knot. cols[i][j] true = something is there. Threads bow away from your hand */
  function loom(cv, cols, o) {
    o = o || {}; var mx = -1, my = -1, host = o.host || cv.parentNode, wave = [0, 0], from = 0; host.addEventListener("pointermove", function (e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; cv.wake(); }); host.addEventListener("pointerleave", function () { mx = -1; }); cv.strike = function (i) { from = i; wave[0] = 1; wave[1] = 0; cv.wake(); };
    K.live(cv, function (b, t, dt) {
      var g = b.g, C = typeof cols === "function" ? cols() : cols, n = C.length, p = pal(); spring(wave, 0, 9, dt, .5);
      C.forEach(function (d, i) { var x0 = d.x === undefined ? (i + .5) / n * b.w : d.x, half = (d.w === undefined ? b.w / n : d.w) * .43, y0 = d.y0 || 0, y1 = d.y1 === undefined ? b.h : d.y1, near = mx < 0 ? 0 : Math.exp(-Math.pow((mx - x0) / (half * 2.6), 2)), w = wave[0] * Math.exp(-Math.pow((i - from) * .35 - (1 - wave[0]) * 5, 2)); for (var q = 0; q < 9; q++) { var z = (q - 4) / 4; g.beginPath(); for (var j = 0; j <= 46; j++) { var y = y0 + (y1 - y0) * j / 46, pin = 0; d.at.forEach(function (a) { pin = Math.max(pin, Math.exp(-Math.pow((y - a) / (d.gap || 24), 2))); }); var push = mx < 0 ? 0 : near * Math.exp(-Math.pow((y - my) / 46, 2)) * z * 7, x = x0 + z * half * (1 - pin * .82) + Math.sin(y * .03 + t * .8 + i + z * 2) * 1.9 * (1 - pin) + push + w * Math.sin(y * .05 + t * 9) * 5; if (j) g.lineTo(x, y); else g.moveTo(x, y); } g.strokeStyle = q === 4 ? p.rare : q % 2 ? p.line2 : p.line; g.globalAlpha = .28 + .30 * Math.abs(z) + near * .34; g.lineWidth = 1; g.stroke(); } }); g.globalAlpha = 1;
    });
  }

  /* a figure as a comb: as many teeth as there could be, the ones you have drawn full of silk */
  function comb(cv, lit, all) {
    var p = [0, 0], mx = -1; cv.parentNode.addEventListener("pointermove", function (e) { mx = (e.clientX - cv.getBoundingClientRect().left); cv.wake(); }); cv.parentNode.addEventListener("pointerleave", function () { mx = -1; });
    K.live(cv, function (b, t, dt) { spring(p, lit, 14, dt, .8); var g = b.g, w = b.w, h = b.h, gap = w / all, C = pal(); for (var i = 0; i < all; i++) { var x = (i + .5) * gap, on = clamp(p[0] - i, 0, 1), k = mx < 0 ? 0 : Math.exp(-Math.pow((mx - x) / 46, 2)), s = Math.sin(t * 1.2 + i * .7) * (1.5 + k * 7); g.beginPath(); g.moveTo(x, h); g.quadraticCurveTo(x + s, h * .5, x + s * .4 + k * 6 * (mx > x ? -1 : 1), h * (1 - .30 - .62 * on)); g.lineWidth = clamp(gap * .26, 1.2, 9) * (.5 + .5 * on); g.lineCap = "round"; if (on > .02) { var l = g.createLinearGradient(x - 4, 0, x + 4, 0); l.addColorStop(0, C.r[14]); l.addColorStop(.45, C.r[36]); l.addColorStop(1, C.r[18]); g.strokeStyle = l; } else g.strokeStyle = i % 6 === 3 ? C.rare : C.line; g.globalAlpha = .5 + .5 * Math.max(on, k); g.stroke(); } g.globalAlpha = 1; });
  }

  /* the wiring of a switch: slack thread when it is off; on, it is pulled taut and a pulse of silk runs down it */
  function cable(cv, isOn, host) {
    var p = [isOn() ? 1 : 0, 0], was = isOn(), pulse = 0, mx = -1; host.addEventListener("pointermove", function (e) { mx = e.clientX - cv.getBoundingClientRect().left; cv.wake(); }); host.addEventListener("pointerleave", function () { mx = -1; }); cv.pulse = function () { pulse = 1; cv.wake(); };
    K.live(cv, function (b, t, dt) { var on = isOn(); if (on !== was) { was = on; pulse = 1; } spring(p, on ? 1 : 0, 50, dt, .42); pulse = Math.max(0, pulse - dt * .8); var g = b.g, w = b.w, h = b.h, a = clamp(p[0], 0, 1.2), n = 13; function f(u, k) { var z = k - .5, fan = 1 - Math.pow(u, 1.6), y = h / 2 + z * h * .78 * (.14 + .86 * fan) + (1 - a) * Math.sin(u * Math.PI) * h * (.20 + z * .10) + Math.sin(u * 8 + k * 5 + t * (.8 + a)) * (1 - a * .6) * 3.4 * Math.sin(u * Math.PI), d = mx < 0 ? 0 : Math.exp(-Math.pow((u * w - mx) / 60, 2)); return y + d * z * 26; }
      open(g, w, n, f, 0, 1, t, { alpha: .55 + .45 * a }); if (a > .5) cloth(g, w, f, .70 - .10 * a, 1, t, { folds: 1.2 }); if (a > .04) { var s = (t * .26) % 1.5 - .25; [[s, .10], [pulse > 0 ? (1 - pulse) * 1.6 - .3 : -9, .20]].forEach(function (r) { var c0 = clamp(r[0], 0, 1), c1 = clamp(r[0] + r[1], 0, 1); if (c1 - c0 > .01 && r[0] > -1) cloth(g, w, function (u, k) { return f(u, .12 + k * .76); }, c0, c1, t, { folds: 1.4 }); }); } });
  }

  /* a track of music: seven strings between two pins. Cross them to pluck; while it plays they swing by themselves, and the part that has
     played is wound with silk */
  function strings(cv, o) {
    var S = [], last = null, N = 7; for (var i = 0; i < N; i++) S.push({ a: 0, x: .5, t: 0 }); cv.pluck = function (i, x, v) { S[i].a = v; S[i].x = clamp(x, .06, .94); S[i].t = performance.now() / 1000; if (o.sound) o.sound(i, Math.min(1, Math.abs(v) / 14)); cv.wake(); };
    function cross(e) { var r = cv.getBoundingClientRect(), y = (e.clientY - r.top) / r.height, x = (e.clientX - r.left) / r.width; if (last !== null) for (var i = 0; i < N; i++) { var yi = .16 + .68 * i / (N - 1); if ((last < yi) !== (y < yi)) cv.pluck(i, x, clamp((y - last) * r.height * 1.7, -16, 16) || 6); } last = y; }
    cv.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse" || e.buttons) cross(e); }); cv.addEventListener("pointerdown", function (e) { last = null; cross(e); var r = cv.getBoundingClientRect(), i = clamp(Math.round(((e.clientY - r.top) / r.height - .16) / .68 * (N - 1)), 0, N - 1); cv.pluck(i, (e.clientX - r.left) / r.width, 13); }); cv.addEventListener("pointerleave", function () { last = null; });
    K.live(cv, function (b, t) { var g = b.g, w = b.w, h = b.h, p = pal(), done = o.done ? o.done() : 0, play = o.playing && o.playing(), T = performance.now() / 1000; function y(u, i) { var s = S[i], d = T - s.t, a = s.a * Math.exp(-d * 1.9), sh = u < s.x ? u / s.x : (1 - u) / (1 - s.x), v = a * Math.sin(d * (46 - i * 3)) * Math.sin(sh * 1.571), hum = play ? Math.sin(t * (17 + i * 2.3)) * Math.sin(u * Math.PI * (2 + i % 3)) * (2.2 + 2.6 * Math.abs(Math.sin(t * 2.1 + i))) : Math.sin(u * Math.PI) * Math.sin(u * 9.4 + i * .42 - t * .55 + w) * Math.min(5, h * .06); return h * (.16 + .68 * i / (N - 1)) + v + hum; }
      if (done > .002) cloth(g, w, function (u, k) { var q = k * (N - 1), i = Math.min(N - 2, Math.floor(q)), e = q - i; return y(u, i) * (1 - e) + y(u, i + 1) * e; }, 0, done, t, { folds: 2.2 });
      for (var i = 0; i < N; i++) { g.beginPath(); for (var j = 0; j <= 90; j++) { var u = done + (1 - done) * j / 90; if (j) g.lineTo(u * w, y(u, i)); else g.moveTo(u * w, y(u, i)); } g.strokeStyle = i === 2 || i === 5 ? p.rare : p.line2; g.lineWidth = 1 + i * .22; g.stroke(); } if (done < 1) sprite(g, "bead", clamp(done * w, 24, w - 24), h / 2, 50, 25, 14, "rgba(243,190,60,.6)"); });
  }

  /* a thread through chosen places, in the order you chose them; its slack hangs and swings when a choice moves */
  function wire(cv, pts) {
    var P = [], tug = [0, 0], key = ""; cv.tug = function () { tug[1] = 9; cv.wake(); };
    K.live(cv, function (b, t, dt) { var g = b.g, C = pal(), Q = pts(); spring(tug, 0, 38, dt, .32); Q.forEach(function (q, i) { if (!P[i]) P[i] = [[q[0], 0], [q[1], 0]]; spring(P[i][0], q[0], 90, dt, .55); spring(P[i][1], q[1], 90, dt, .55); }); P.length = Q.length; if (P.length < 2) return; [[-3.4, C.line2, 1.1], [0, C.rare, 1.2], [3.4, C.on, 1.4]].forEach(function (s, n) { g.beginPath(); P.forEach(function (p, i) { var x = p[0][0] + s[0], y = p[1][0]; if (!i) { g.moveTo(x, y); return; } var a = P[i - 1], ax = a[0][0] + s[0], ay = a[1][0], d = Math.abs(y - ay), sag = 14 + d * .10 + tug[0] * (3 + n) + Math.sin(t * .9 + i + n) * 3; g.bezierCurveTo(ax + sag, ay + d * .42, x - sag, y - d * .42, x, y); }); g.strokeStyle = s[1]; g.lineWidth = s[2]; g.stroke(); }); });
  }

  /* a fuse: the days a key has left. Silk for what is left, burnt thread for what has gone, a spark where they meet */
  function fuse(cv, left, on) {
    var p = [1, 0], aim = null, S = [], last = 0; on = on || function () {}; cv.at = function () { return p[0]; };
    function at(x) { var r = cv.getBoundingClientRect(); return clamp((x - r.left) / r.width, .02, 1); }
    function spit(n, v) { for (var i = 0; i < n; i++) S.push({ u: p[0], a: Math.random() * TAU, v: v * (.35 + Math.random()), t: 0, l: .45 + Math.random() * .7 }); if (S.length > 110) S.splice(0, S.length - 110); cv.wake(); }
    /* take hold of the spark and pull it along; let go and it burns home to the days that are really left */
    K.drag(cv, { start: function (x) { aim = last = at(x); spit(26, 150); on("strike", aim); }, move: function (a, b, x) { aim = at(x); if (Math.abs(aim - last) > .035) { last = aim; spit(4, 90); on("run", aim); } }, end: function () { aim = null; spit(18, 120); on("home", left); } });
    K.live(cv, function (b, t, dt) {
      spring(p, aim === null ? left : aim, aim === null ? 7 : 150, dt, 1); var g = b.g, w = b.w, h = b.h, C = pal(), a = clamp(p[0], .02, 1), lit = left < .999 || aim !== null || p[0] < .995, go = Math.min(1, Math.abs(p[1]) * 2);
      function f(u, k) { return h / 2 + (k - .5) * h * .46 + Math.sin(u * 7 + t * .5) * 5 + Math.sin(u * 19 - t + k * 5) * 1.6 + (aim === null ? 0 : (k - .5) * h * .22 * Math.exp(-Math.pow((u - a) * 11, 2))); }
      open(g, w, 12, f, a, 1, t, { alpha: .5 }); cloth(g, w, f, 0, a, t, { folds: 1.9 }); if (!lit && !S.length) return;
      var x = a * w, y = f(a, .5), r = h * (.34 + .06 * Math.sin(t * 9) + .2 * go), q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, "rgba(255,246,210,1)"); q.addColorStop(.25, "rgba(255,196,64,.85)"); q.addColorStop(1, "rgba(255,160,30,0)"); if (lit) { g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); } g.strokeStyle = "#ffdf8a"; g.lineWidth = 1.2;
      if (lit) for (var i = 0; i < 7; i++) { var z = (t * 1.7 + i * .37) % 1, an = i * 2.4 + Math.floor(t * 1.7 + i * .37) * 1.3; g.globalAlpha = 1 - z; g.beginPath(); g.moveTo(x + Math.cos(an) * z * h * .5, y + Math.sin(an) * z * h * .4 + z * z * 12); g.lineTo(x + Math.cos(an) * (z + .12) * h * .5, y + Math.sin(an) * (z + .12) * h * .4 + z * z * 12); g.stroke(); }
      if (aim === null && go > .12 && Math.random() < go * .8) spit(1, 80);
      S = S.filter(function (s) { s.t += dt; if (s.t > s.l) return false; var e = s.t, X = s.u * w + Math.cos(s.a) * s.v * e, Y = f(s.u, .5) + Math.sin(s.a) * s.v * .6 * e + 130 * e * e; g.globalAlpha = 1 - e / s.l; g.beginPath(); g.moveTo(X, Y); g.lineTo(X + Math.cos(s.a) * s.v * .045, Y + (Math.sin(s.a) * s.v * .6 + 260 * e) * .045); g.stroke(); return true; }); g.globalAlpha = 1;
    });
  }

  /* a page of a report: the thread at its side closes into silk as far as you have read */
  function read(cv, how, go) {
    var p = [0, 0], aim = null; cv.at = function () { return p[0]; };
    /* it stands on the left of the page, and lies along the top on a phone; pull its bead and you read on */
    function to(x, y) { var r = cv.getBoundingClientRect(); aim = clamp(r.width > r.height ? (x - r.left) / r.width : (y - r.top) / r.height, 0, 1); if (go) go(aim); }
    K.drag(cv, { start: to, move: function (a, b, x, y) { to(x, y); }, end: function () { aim = null; } });
    K.live(cv, function (b, t, dt) {
      spring(p, aim === null ? how() : aim, aim === null ? 40 : 190, dt, .8); var g = b.g, flat = b.w > b.h, w = flat ? b.h : b.w, h = flat ? b.w : b.h, z = clamp(p[0], 0, 1), pull = aim === null ? 1 : 1.35; g.save(); if (!flat) { g.translate(w / 2, 0); g.rotate(Math.PI / 2); } else g.translate(0, w / 2);
      function f(u, k) { var y = u * h; return -(k - .5) * w * (.46 + .22 * Math.sin(y * .006 + t * .3)) * (1 + (pull - 1) * Math.exp(-Math.pow((u - z) * 9, 2))) - Math.sin(y * .008 + t * .4) * w * .10; }
      open(g, h, 14, f, z, 1, t, { alpha: .7 }); cloth(g, h, f, 0, z, t, { folds: 1.7 }); sprite(g, "bead", clamp(z * h, 30, h - 30), 0, 56 * pull, 28 * pull, 14, "rgba(243,190,60,.6)"); g.restore();
    });
  }

  window.RXTThreads = { cable: cable, day: day, daySay: daySay, budget: budget, loom: loom, comb: comb, strings: strings, wire: wire, fuse: fuse, read: read, cloth: cloth, open: open, pal: pal, hm: hm };
})();
