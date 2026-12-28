/* The thread instruments: the day, the budget, the last 14 days and the little combs under each figure.
   Each takes plain numbers, so any page can use them. */
(function () {
  "use strict";
  var K = window.RXTKit, clamp = K.clamp, spring = K.spring, TAU = K.TAU, lg = K.lg, F0 = 360, F1 = 1440;
  var pad = function (n) { return (n < 10 ? "0" : "") + n; }, hm = function (m) { m = Math.round(m); return pad(Math.floor(m / 60) % 24) + ":" + pad(m % 60); };
  function sprite(g, n, x, y, w, h, glow, col) { var p = K.pic(n); g.save(); if (glow) { g.shadowColor = col; g.shadowBlur = glow; } if (p) g.drawImage(p, x - w / 2, y - h / 2, w, h); else { g.fillStyle = "#ff9c62"; g.beginPath(); g.arc(x, y, Math.min(w, h) / 2, 0, TAU); g.fill(); } g.restore(); }

  /* the day: threads that draw together in each posting window and part around the pill */
  function day(cv, o) {
    var u = [0, 0], aim = null, rest = 0, mouse = null, hot = [0, 0]; o.say = o.say || function () {};
    var at = function (x) { var r = cv.getBoundingClientRect(); aim = clamp((x - r.left) / r.width, 0, 1); rest = performance.now() + 1700; cv.wake(); };
    K.drag(cv, { start: function (x) { at(x); hot[1] = 6; }, move: function (a, b, x) { at(x); } }); cv.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") at(e.clientX); });
    K.live(cv, function (b, t, dt) {
      var g = b.g, w = b.w, sm = w < 640, foot = sm ? 58 : 74, H = b.h - foot, cy = H * .5, now = o.now(), to = aim !== null && performance.now() < rest ? aim : clamp((now - F0) / (F1 - F0), 0, 1); if (to !== aim) aim = null; spring(u, to, 60, dt, .9); spring(hot, 0, 30, dt, .5); var x0 = u[0], m = F0 + x0 * (F1 - F0), S = o.slots, X = function (v) { return (v - F0) / (F1 - F0); };
      function pinch(x) { for (var i = 0, a = 0; i < S.length; i++) a += Math.exp(-Math.pow((x - (X(S[i].from) + X(S[i].to)) / 2) / ((X(S[i].to) - X(S[i].from)) * .475), 4)); return Math.min(1, a); }
      function f(x, k) { var z = k - .5, p = pinch(x), near = Math.exp(-Math.pow((x - x0) * (sm ? 9 : 17), 2)); return cy + z * H * (.84 - .54 * p) + Math.sin(x * 9 + z * 5 + t * .6) * 9 * (1 - p) + Math.sin(x * 21 - t + k * 9) * 3 * (1 - p) + near * (z < 0 ? -1 : 1) * (sm ? 13 : 22) * (1 - Math.abs(z) * 1.1) - near * z * H * .16 + hot[0] * Math.sin(x * 30 - t * 14) * Math.exp(-Math.abs(x - x0) * 7); }
      K.weave(g, w, sm ? 26 : 46, f, lg(g, 0, w, [[0, "#23409c"], [x0 - .10, "#6d93ff"], [x0, "#fff1e6"], [x0 + .10, "#ff9c70"], [1, "#6b3420"]]));
      /* a posted slot runs green */
      S.forEach(function (s) { if (!s.done) return; var a = X(s.from), z = X(s.to), c = (a + z) / 2, r = z - a; K.weave(g, w, sm ? 7 : 11, function (x, k) { return f(x, .14 + k * .72); }, lg(g, 0, w, [[a - r * .30, "rgba(31,178,115,0)"], [a + r * .1, "#1fb273"], [c, "#8dffc8"], [z - r * .1, "#1fb273"], [z + r * .30, "rgba(31,178,115,0)"]]), sm ? 1.2 : 1.5); });
      g.textBaseline = "alphabetic"; g.textAlign = "center"; S.forEach(function (s) { var a = (X(s.from) + X(s.to)) / 2 * w, on = m >= s.from && m <= s.to; g.fillStyle = on ? "#ffbe7a" : s.done ? "#7deab8" : "#eef1fb"; g.font = "400 " + (sm ? 25 : 42) + 'px "RXT Flex"'; if ("fontStretch" in g) g.fontStretch = "condensed"; g.fillText(s.name.toUpperCase(), a, b.h - (sm ? 28 : 32)); g.fillStyle = "rgba(205,216,246,.86)"; g.font = "450 " + (sm ? 11.5 : 14) + 'px "Instrument Sans"'; g.fillText(s.done && !sm ? "Posted at " + hm(s.done) : hm(s.from) + " to " + hm(s.to), a, b.h - 6); });
      var bw = sm ? 50 : 76; sprite(g, "bead", clamp(x0 * w, bw / 2, w - bw / 2), cy + Math.sin(x0 * 9 + t * .6) * 4 + Math.sin(t * 1.3) * 1.5, bw * 1.0, bw * .5, sm ? 22 : 38, "rgba(255,150,80,.85)"); o.say(m, S.filter(function (s) { return m >= s.from && m <= s.to; })[0], S.filter(function (s) { return s.from > m; })[0]);
    });
  }
  function daySay(m, s, nx) { return s ? s.name + " slot, " + (s.done ? "posted at " + hm(s.done) : "open until " + hm(s.to)) : nx ? "Next: " + nx.name.toLowerCase() + " at " + hm(nx.from) : "All three slots are over for today"; }

  /* the budget: pull the pill along and the slack threads behind it go taut and green */
  function budget(cv, input, o) {
    var lo = +input.min, hi = +input.max, st = +input.step || 1, x = [(+input.value - lo) / (hi - lo), 0], free = null, shown = +input.value; cv.redraw = function () { cv.wake(); };
    function set(v) { v = clamp(Math.round(v / st) * st, lo, hi); if (v === shown) return; shown = v; input.value = v; K.buzz(4); input.dispatchEvent(new Event("input", { bubbles: true })); } input.addEventListener("input", function () { shown = +input.value; cv.wake(); });
    var bx = function (cx) { var r = cv.getBoundingClientRect(); free = clamp((cx - r.left - r.height * .24) / (r.width - r.height * .48), 0, 1); set(lo + free * (hi - lo)); }; K.drag(cv, { start: bx, move: function (a, b, c) { bx(c); }, end: function () { free = null; input.dispatchEvent(new Event("change", { bubbles: true })); cv.wake(); } });
    K.live(cv, function (b, t, dt) {
      var g = b.g, w = b.w, h = b.h, kh = h * .78, kw = kh * 150 / 320, m = h * .24; spring(x, free === null ? (shown - lo) / (hi - lo) : free, free === null ? 120 : 420, dt, free === null ? .55 : 1); var v = x[1], kx = m + clamp(x[0], -.02, 1.02) * (w - m * 2), f = kx / w;
      K.weave(g, w, w < 500 ? 22 : 36, function (q, k) { var z = k - .5, d = q * w - kx; if (d < 0) return h / 2 + z * h * (.70 - .28 * Math.sin(clamp(q * w / kx, 0, 1) * Math.PI)) + Math.sin(q * 60 - t * 9 + k * 3) * clamp(Math.abs(v) * 1.6, 0, 3); var e = 1 - Math.exp(-d / 70); return h / 2 + z * h * .66 + e * (Math.sin(d * .021 + k * 6 - t * 1.5) * h * .066 + Math.sin(d * .047 - k * 4 + t) * h * .030) * (1 + clamp(Math.abs(v) * .8, 0, 1.4)); }, lg(g, 0, w, [[0, "#0b6b43"], [f * .55, "#1fb273"], [f - .015, "#a6ffd6"], [f + .015, "#ffc79a"], [f + .10, "#6d93ff"], [1, "#1d3b94"]]));
      g.save(); g.translate(kx, h / 2); g.rotate(clamp(v * .10, -.22, .22)); sprite(g, "knob", 0, 0, kw, kh, h * .10, "rgba(40,200,130,.75)"); g.restore();
    });
  }

  /* 14 days, three slots a day: threads that pinch around a bead for every post */
  function grid(cv, days, o) {
    var mx = -1, my = -1, hit = null; cv.addEventListener("pointermove", function (e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; var d = clamp(Math.floor(mx / r.width * days.length), 0, days.length - 1), k = clamp(Math.floor(my / r.height * 3), 0, 2); if (hit !== d + "/" + k) { hit = d + "/" + k; if (o && o.pick) o.pick(d, k); } cv.wake(); }); cv.addEventListener("pointerleave", function () { mx = -1; hit = null; if (o && o.pick) o.pick(-1); });
    K.live(cv, function (b, t) {
      var g = b.g, n = days.length, gw = b.w / n, seg = b.h / 3, sm = b.w < 480;
      days.forEach(function (d, i) { var cx = (i + .5) * gw, k = mx < 0 ? 0 : Math.exp(-Math.pow((mx - cx) / (gw * 1.3), 2)); for (var q = 0; q < 9; q++) { var z = (q - 4) / 4; g.beginPath(); for (var j = 0; j <= 54; j++) { var y = j / 54 * b.h, ro = Math.floor(Math.min(2.99, y / seg)), pin = Math.exp(-Math.pow((y / seg % 1 - .5) * 3.4, 2)); if (!(d[ro] > 0 && d[ro] < 3)) pin *= .12; var x = cx + z * gw * .41 * (1 - pin) + Math.sin(y * .03 + t * .8 + i + z * 2) * 2.2 * (1 - pin) * (1 + k * 2.4); if (j) g.lineTo(x, y); else g.moveTo(x, y); } g.strokeStyle = z < -.2 ? "#6d93ff" : z > .6 ? "#ff9c70" : "#3560d8"; g.globalAlpha = .30 + .3 * Math.abs(z) + k * .35; g.lineWidth = 1; g.stroke(); } g.globalAlpha = 1;
        d.forEach(function (s, j) { var y = (j + .5) * seg, ky = my < 0 ? 0 : Math.exp(-Math.pow((my - y) / (seg * .7), 2)) * k, r = Math.min(gw * .24, seg * .20) * (1 + ky * .42); if (!s) return; g.beginPath(); g.arc(cx, y, r, 0, TAU); if (s === 3) { g.strokeStyle = "#ffbe7a"; g.lineWidth = 1.5; g.setLineDash([3, 4]); g.lineDashOffset = -t * 6; g.stroke(); g.setLineDash([]); return; } var G = s === 2, q2 = g.createRadialGradient(cx - r * .34, y - r * .42, 0, cx, y, r); q2.addColorStop(0, "#fff"); q2.addColorStop(.30, G ? "#a8ffd8" : "#ffd9a6"); q2.addColorStop(.62, G ? "#1fb273" : "#f08a34"); q2.addColorStop(1, G ? "#04472c" : "#6e2a08"); g.save(); g.shadowColor = G ? "rgba(31,178,115,.9)" : "rgba(255,140,60,.9)"; g.shadowBlur = 8 + ky * 22; g.fillStyle = q2; g.fill(); g.restore(); }); });
    });
  }

  /* a figure as a comb of threads: as many as there could be, lit as far as you got */
  function comb(cv, lit, all) {
    var p = [0, 0], mx = -1; cv.parentNode.addEventListener("pointermove", function (e) { mx = (e.clientX - cv.getBoundingClientRect().left); cv.wake(); }); cv.parentNode.addEventListener("pointerleave", function () { mx = -1; });
    K.live(cv, function (b, t, dt) { spring(p, lit, 14, dt, .8); var g = b.g, w = b.w, h = b.h, gap = w / all; for (var i = 0; i < all; i++) { var x = (i + .5) * gap, on = clamp(p[0] - i, 0, 1), k = mx < 0 ? 0 : Math.exp(-Math.pow((mx - x) / 46, 2)), s = Math.sin(t * 1.2 + i * .7) * (1.5 + k * 7); g.beginPath(); g.moveTo(x, h); g.quadraticCurveTo(x + s, h * .5, x + s * .4 + k * 6 * (mx > x ? -1 : 1), h * (1 - .30 - .62 * on)); g.lineWidth = clamp(gap * .22, 1.2, 7); g.lineCap = "round"; g.strokeStyle = on > .02 ? (function () { var l = g.createLinearGradient(0, h, 0, 0); l.addColorStop(0, "rgba(31,178,115,.1)"); l.addColorStop(.5, "#1fb273"); l.addColorStop(1, "#b4ffdc"); return l; })() : "rgba(109,147,255,.42)"; g.globalAlpha = .45 + .55 * Math.max(on, k); g.stroke(); } g.globalAlpha = 1; });
  }
  /* the wiring of a switch: slack and blue when off, taut and carrying green light when on */
  function cable(cv, btn) {
    var p = [btn.getAttribute("aria-checked") === "true" ? 1 : 0, 0], pulse = 0, mx = -1; new MutationObserver(function () { pulse = 1; cv.wake(); }).observe(btn, { attributes: true, attributeFilter: ["aria-checked"] }); btn.addEventListener("pointermove", function (e) { mx = e.clientX - cv.getBoundingClientRect().left; cv.wake(); }); btn.addEventListener("pointerleave", function () { mx = -1; });
    K.live(cv, function (b, t, dt) { var on = btn.getAttribute("aria-checked") === "true"; spring(p, on ? 1 : 0, 50, dt, .42); pulse = Math.max(0, pulse - dt * .8); var g = b.g, w = b.w, h = b.h, a = p[0], n = 13; function f(u, k) { var z = k - .5, fan = 1 - Math.pow(u, 1.6), y = h / 2 + z * h * .74 * (.16 + .84 * fan) + (1 - clamp(a, 0, 1.2)) * Math.sin(u * Math.PI) * h * (.20 + z * .10) + Math.sin(u * 8 + k * 5 + t * (.8 + a)) * (1 - a * .6) * 3.4 * Math.sin(u * Math.PI), d = mx < 0 ? 0 : Math.exp(-Math.pow((u * w - mx) / 60, 2)); return y + d * z * 26; }
      K.weave(g, w, n, f, lg(g, 0, w, [[0, "rgba(109,147,255,0)"], [.14, "#4a70e0"], [1, a > .5 ? "#6d93ff" : "#3a56b0"]])); if (a > .04) { g.save(); g.globalCompositeOperation = "lighter"; var s = (t * .32) % 1.4 - .2, q = pulse > 0 ? (1 - pulse) * 1.5 - .2 : s; [[s, .8], [(s + .7) % 1.4 - .2, .8], [q, pulse > 0 ? 1.6 : 0]].forEach(function (r) { if (!r[1]) return; K.weave(g, w, 6, function (u, k) { return f(u, .1 + k * .8); }, lg(g, 0, w, [[r[0] - .16, "rgba(31,178,115,0)"], [r[0], "rgba(150,255,206," + Math.min(1, r[1] * a) + ")"], [r[0] + .05, "rgba(31,178,115,0)"]]), 1.6); }); K.weave(g, w, 5, function (u, k) { return f(u, .16 + k * .68); }, lg(g, 0, w, [[0, "rgba(31,178,115,0)"], [.3, "rgba(31,178,115," + .5 * a + ")"], [1, "rgba(86,227,166," + .9 * a + ")"]]), 1.3); g.restore(); } });
  }
  window.RXTThreads = { cable: cable, day: day, daySay: daySay, budget: budget, grid: grid, comb: comb, hm: hm };
})();
