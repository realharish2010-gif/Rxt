/* dose-capsule.js: the capsule in "Weekly Claude budget" (dose.js): how it moves and how it is drawn.
   It knows nothing about the page: give it a canvas context, a size and where the finger is, call step() and draw().
   All of it is simulated, nothing is a recorded animation, so it can be caught, thrown and interrupted at any moment:
   - the green cap follows the finger on a spring, is held a little by every $5, and gives like rubber past the ends
   - the gold inside is a row of water columns: pulling the cap sends real waves down the capsule and back
   - a longer capsule needs more gold: pull fast and the level drops, then it pours in until it is full again
   - the teeth under it are a music box comb: the capsule plucks each one it passes
   - the cap stands open while there is something to save, and slams shut when it is saved */
(function () {
  "use strict";

  var DT = 1 / 240, COLS = 44, FULL = 0.85;

  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function mix(a, b, t) { return a + (b - a) * t; }
  function hex(s) { return [parseInt(s.slice(1, 3), 16), parseInt(s.slice(3, 5), 16), parseInt(s.slice(5, 7), 16)]; }
  function rgba(c, a) { return "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + a + ")"; }
  function blend(a, b, t) { return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]; }

  // ---------------------------------------------------------------- colours
  // The gold from the top of the tube to the bottom, for its three tempers: cold (all used), warm (tight), molten (room).
  var AT = [0, 0.16, 0.36, 0.6, 0.8, 0.93, 1];
  var GOLD = [
    ["#b7a06a", "#a58d58", "#87713f", "#5b4924", "#382b13", "#5d4c29", "#8a7547"],
    ["#fff0b8", "#fadc7d", "#f2c94c", "#c78f20", "#83540f", "#b57d1f", "#ecc25a"],
    ["#fffbe2", "#ffe88f", "#ffd34d", "#ea9f1f", "#a75e0e", "#dc901f", "#ffdc74"],
  ].map(function (row) { return row.map(hex); });
  var SKIN = ["#cdb780", "#fff4cc", "#fffdf2"].map(hex);          // the open surface of the gold
  var CAP = ["#46c596", "#1a9b70", "#0b7d56", "#055639", "#0a6746", "#2ba67b"].map(hex);
  var CAP_AT = [0, 0.17, 0.46, 0.78, 0.92, 1];
  var RING = ["#fff3c2", "#f2c94c", "#a97316", "#5f3c08", "#d9a63a"].map(hex);
  var RING_AT = [0, 0.3, 0.62, 0.86, 1];

  function warm(list, tone) {                                      // tone 0..2 picks between the three
    var i = Math.min(1, Math.floor(tone)), t = tone - i;
    return blend(list[i], list[i + 1], t);
  }

  // ---------------------------------------------------------------- the capsule
  function Capsule(count) {
    this.count = count;                                            // how many places the cap can stop
    this.still = false;                                            // true: no motion, everything jumps to where it belongs
    this.eta = new Float32Array(COLS);                             // the gold's surface, in tube radiuses above its level
    this.etaV = new Float32Array(COLS);
    this.teeth = new Float32Array(count);
    this.teethV = new Float32Array(count);
    this.at = 0;                                                   // the place it is meant to stand
    this.finger = null;                                            // where a hand holds the tip, in pixels
    this.tip = 0; this.tipV = 0;
    this.gap = 0; this.gapV = 0; this.gapTo = 0; this.slam = 0;
    this.squash = 0; this.squashV = 0;
    this.gold = 0;                                                 // how much is inside
    this.tone = 1; this.toneTo = 1;
    this.ink = [233, 237, 230]; this.inkTo = this.ink;
    this.print = 1; this.printTo = 1; this.word = "";
    this.flash = 0; this.sweep = 1; this.press = 0; this.pressTo = 0;
    this.light = 0; this.lightTo = 0;
    this.focus = false; this.locked = false;
    this.left = 0;
    this.onImpact = null;                                          // the moment the cap hits home
  }
  var P = Capsule.prototype;

  // How tall it needs to be for a width, and where things are.
  Capsule.layout = function (w, pad) {
    var R = clamp(w * 0.052, 33, 60), over = Math.round(R * 0.42);
    var top = over + R, comb = top + R + Math.round(R * 0.36) + 6;
    return { w: w, R: R, x0: pad, x1: w - pad, cy: top, comb: comb, tooth: Math.round(mix(11, 15, (R - 33) / 27)), h: comb + Math.round(mix(11, 15, (R - 33) / 27) * 1.7) + 9, cap: R * 2.12, least: R * 3.55 };
  };
  P.size = function (w, pad) {
    var g = this.g = Capsule.layout(w, pad);
    g.min = g.x0 + g.least; g.max = g.x1;
    g.pitch = (g.max - g.min) / (this.count - 1);
    this.settle();
    return g;
  };
  P.placeX = function (i) { return this.g.min + i * this.g.pitch; };
  P.placeAt = function (x) { return clamp(Math.round((x - this.g.min) / this.g.pitch), 0, this.count - 1); };

  // Put everything where it belongs at once.
  P.settle = function () {
    if (!this.g) return;
    this.tip = this.placeX(this.at); this.tipV = 0;
    this.gap = this.gapTo; this.gapV = 0; this.slam = 0;
    this.squash = this.squashV = 0;
    this.gold = FULL * this.span();
    this.eta.fill(0); this.etaV.fill(0); this.teeth.fill(0); this.teethV.fill(0);
    this.tone = this.toneTo; this.ink = this.inkTo; this.print = this.printTo;
    this.flash = 0; this.sweep = 1; this.press = this.pressTo; this.light = this.lightTo;
  };
  P.span = function () { return (this.tip - this.g.x0) / this.g.R; };

  // The finger pulls; each stop holds on a little and lets go half-way to the next; past the ends it is rubber.
  P.want = function () {
    var g = this.g;
    if (this.finger === null) return this.placeX(this.at);
    var x = this.finger, R = g.R;
    if (this.locked) { var d = x - this.placeX(this.at); return this.placeX(this.at) + d / (1 + Math.abs(d) / (R * 0.22)) * 0.5; }
    var give = g.x0 * 0.72, a = 0.4 * (x - g.max), b = 0.4 * (g.min - x);   // it never gives more than the room beside it
    if (a > 0) return g.max + a / (1 + a / give);
    if (b > 0) return g.min - b / (1 + b / give);
    var u = (x - g.min) / g.pitch, n = Math.round(u), f = (u - n) * 2, hold = Math.pow(Math.abs(f), 1.9) * (f < 0 ? -1 : 1);
    return g.min + (n + mix(f, hold, 0.85) / 2) * g.pitch;
  };

  // Something pokes the gold at x (pixels) with a push (tube radiuses a second).
  P.stir = function (x, push) {
    var g = this.g, i = (x - g.x0) / Math.max(1, this.tip - g.x0) * (COLS - 1);
    for (var j = 0; j < COLS; j++) { var d = (j - i) / 2.6; this.etaV[j] += push * Math.exp(-d * d); }
  };
  P.pop = function (to) { this.gapTo = to * this.g.R; this.slam = 0; };
  P.shut = function (hard) { this.gapTo = 0; this.slam = hard ? 2 : 1; if (hard) this.gapV = -26 * this.g.R; };

  P.tick = function () {
    var g = this.g, R = g.R, held = this.finger !== null, i;
    // the cap
    var k = held ? 900 : 300, c = held ? 46 : 19.5, was = this.tip;
    this.tipV += (k * (this.want() - this.tip) - c * this.tipV) * DT;
    this.tip += this.tipV * DT;
    // opening and slamming shut
    var gk = this.slam ? (this.slam === 2 ? 2600 : 900) : 420, gc = this.slam ? 24 : 21;
    this.gapV += (gk * (this.gapTo - this.gap) - gc * this.gapV) * DT;
    this.gap += this.gapV * DT;
    if (this.gap < 0) {
      var hit = -this.gapV / R;
      this.gap = 0; this.gapV = this.gapV * -0.16;
      if (this.slam && hit > 1) {
        var big = this.slam === 2;
        this.slam = 0; this.gapV = Math.min(this.gapV, big ? R * 1.2 : R * 0.4);
        this.squashV += big ? 5.4 : 1.5;
        this.flash = big ? 1 : 0.45;
        this.stir(this.tip - R, big ? 9 : 3);
        if (big) { this.sweep = 0; this.tipV += R * 2.4; }
        if (this.onImpact) this.onImpact(big);
      } else if (hit < 0.4) this.slam = 0;
    }
    // it gets thinner when it is pulled long and fatter when it is pushed in
    var pull = this.tip > g.max ? (this.tip - g.max) / R * 0.4 : this.tip < g.min ? (this.tip - g.min) / R * 0.55 : 0;
    var lean = clamp(pull + this.tipV / R * 0.0042, -0.16, 0.13);
    this.squashV += (620 * (lean - this.squash) - 21 * this.squashV) * DT;
    this.squash += this.squashV * DT;
    // the gold: pours in until the capsule is full again
    var span = this.span(), need = FULL * span, thick = this.tone < 1 ? 1 - this.tone : 0, thin = this.tone > 1 ? this.tone - 1 : 0;
    this.gold += (need - this.gold) * (3.1 - thick * 1.5 + thin * 0.6) * DT;
    this.gold = clamp(this.gold, 0.34 * span, 0.985 * span);
    // the waves: the moving end wall pushes them, the ends throw them back
    var speed = 1.8 * (COLS - 1), s2 = speed * speed, drag = 2.1 + thick * 4.6 - thin * 0.7, sum = 0, e = this.eta, v = this.etaV;
    var push = clamp((this.tip - was) / R, -0.2, 0.2) * (0.42 - thick * 0.2);
    for (i = 0; i < COLS; i++) {
      var l = e[i ? i - 1 : 0], r = e[i < COLS - 1 ? i + 1 : i];
      v[i] += (s2 * (l + r - 2 * e[i]) - drag * v[i] - 5 * e[i]) * DT;
    }
    for (i = 0; i < COLS; i++) {
      e[i] += v[i] * DT - push * Math.exp((i / (COLS - 1) - 1) * 7);
      if (e[i] > 0.42) { e[i] = 0.42; v[i] *= 0.6; } else if (e[i] < -0.5) { e[i] = -0.5; v[i] *= 0.6; }
      sum += e[i];
    }
    for (sum /= COLS, i = 0; i < COLS; i++) e[i] -= sum;
    // the comb
    var from = Math.min(was, this.tip), to = Math.max(was, this.tip), way = this.tip > was ? 1 : -1;
    for (i = 0; i < this.count; i++) {
      var x = g.min + i * g.pitch;
      if (x > from && x <= to) this.teethV[i] += way * (170 + Math.min(420, Math.abs(this.tipV) * 0.35));
      this.teethV[i] += (-3400 * this.teeth[i] - 11 * this.teethV[i]) * DT;
      this.teeth[i] = clamp(this.teeth[i] + this.teethV[i] * DT, -7, 7);
    }
    // slow changes
    var q = 1 - Math.exp(-DT * 5.5), fast = 1 - Math.exp(-DT * 16);
    this.tone = mix(this.tone, this.toneTo, q); this.ink = blend(this.ink, this.inkTo, q);
    this.print = mix(this.print, this.printTo, this.printTo > this.print ? 1 - Math.exp(-DT * 9) : fast);
    this.press = mix(this.press, this.pressTo, fast); this.light = mix(this.light, this.lightTo, 1 - Math.exp(-DT * 7));
    this.flash *= Math.exp(-DT * 4.2);
    this.sweep = Math.min(1, this.sweep + DT / 0.95);
  };

  // Move on by `dt` seconds. False once everything has come to rest, so nobody has to keep drawing.
  P.step = function (dt) {
    if (this.still) { if (this.finger !== null && !this.locked) this.at = this.placeAt(this.finger); this.settle(); return false; }
    this.left = Math.min(this.left + dt, 0.05);
    while (this.left >= DT) { this.tick(); this.left -= DT; }
    return !this.resting();
  };
  P.resting = function () {
    if (this.finger !== null || this.sweep < 1 || this.flash > 0.01) return false;
    if (Math.abs(this.want() - this.tip) > 0.05 || Math.abs(this.tipV) > 1 || Math.abs(this.gap - this.gapTo) > 0.05 || Math.abs(this.gapV) > 1) return false;
    if (Math.abs(this.squash) > 0.001 || Math.abs(this.squashV) > 0.01 || Math.abs(this.tone - this.toneTo) > 0.01 || Math.abs(this.print - this.printTo) > 0.01 || Math.abs(this.light - this.lightTo) > 0.01 || Math.abs(this.press - this.pressTo) > 0.01) return false;
    if (Math.abs(this.gold / this.span() - FULL) > 0.002) return false;
    for (var i = 0; i < COLS; i++) if (Math.abs(this.eta[i]) > 0.004 || Math.abs(this.etaV[i]) > 0.03) return false;
    for (i = 0; i < this.count; i++) if (Math.abs(this.teeth[i]) > 0.08) return false;
    return true;
  };

  // ---------------------------------------------------------------- drawing
  function pill(c, x, y, x2, r) {                                  // a lying capsule from x to x2 around the line y
    c.beginPath();
    c.arc(x + r, y, r, Math.PI / 2, Math.PI * 1.5);
    c.arc(x2 - r, y, r, -Math.PI / 2, Math.PI / 2);
    c.closePath();
  }
  function down(c, y, r, at, cols, a) {                            // a top to bottom gradient over a tube
    var g = c.createLinearGradient(0, y - r, 0, y + r);
    for (var i = 0; i < at.length; i++) g.addColorStop(at[i], rgba(cols[i], a));
    return g;
  }
  function fade(c, x, x2, col, a, a2) {
    var g = c.createLinearGradient(x, 0, x2, 0);
    g.addColorStop(0, rgba(col, a)); g.addColorStop(1, rgba(col, a2));
    return g;
  }

  P.draw = function (c) {
    var g = this.g, tone = clamp(this.tone, 0, 2), thin = 1 - this.squash * 0.62, R = g.R * thin * (1 - this.press * 0.012), y = g.cy;
    var x0 = g.x0, tip = this.tip, rim = tip - g.cap, ring = rim - this.gap, r = R * 0.93, ri = r - Math.max(2, R * 0.05);
    var slide = this.light * R * 0.16, white = [255, 255, 255], black = [4, 10, 7], ink = this.ink, i, x;
    c.clearRect(0, 0, g.w, g.h);

    this.drawTray(c);
    this.drawComb(c);

    // its shadow on the tray
    for (i = 6; i; i--) { pill(c, x0 + 1 + i * R * 0.012, y + R * 0.05 + i * R * 0.034, tip + i * R * 0.022, R * (1 + i * 0.006)); c.fillStyle = rgba(black, 0.075); c.fill(); }

    // the glass body, seen through where there is no gold
    c.save();
    pill(c, x0, y, tip - R * 0.06, r);
    c.fillStyle = down(c, y, r, [0, 0.2, 0.75, 1], [[34, 46, 38], [14, 22, 17], [20, 26, 18], [60, 58, 34]], 0.92); c.fill();
    c.clip();

    // the gold
    pill(c, x0 + (r - ri), y, tip - R * 0.12, ri); c.clip();
    var xa = x0, xb = tip - R * 0.1, level = clamp(this.gold / this.span(), 0.05, 0.985), base = y + ri - level * 2 * ri, half = Math.sqrt(Math.max(0, 1 - Math.pow((base - y) / ri, 2)));
    var deep = R * 0.17 * half, e = this.eta;
    var top = function (lift, amp) {
      c.beginPath(); c.moveTo(xa, y + R + 2);
      var px = xa, py = base - lift - e[0] * R * amp;
      c.lineTo(px, py);
      for (var j = 1; j < COLS; j++) {
        var nx = mix(xa, xb, j / (COLS - 1)), ny = base - lift - e[j] * R * amp;
        c.quadraticCurveTo(px, py, (px + nx) / 2, (py + ny) / 2); px = nx; py = ny;
      }
      c.lineTo(xb, py); c.lineTo(xb, y + R + 2); c.closePath();
    };
    var skin = warm(SKIN, tone), body = GOLD[0].map(function (_, j) { return warm([GOLD[0][j], GOLD[1][j], GOLD[2][j]], tone); });
    top(deep, 0.82); c.fillStyle = rgba(blend(skin, body[2], 0.42), 1); c.fill();   // the far edge of the surface
    top(0, 1); c.fillStyle = down(c, y, ri, AT, body, 1); c.fill();
    c.lineWidth = Math.max(1.4, R * 0.035); c.strokeStyle = rgba(skin, 0.92); c.stroke();
    c.save(); top(0, 1); c.clip(); this.drawStreaks(c, tone, xa, xb, y, ri, body, skin); c.restore();

    // the round end is darker, and the tube is dark where the cap covers it
    c.fillStyle = fade(c, x0, x0 + R * 1.05, [58, 30, 2], 0.62, 0); c.fillRect(x0, y - R, R * 1.05, R * 2);
    c.fillStyle = fade(c, ring - R * 0.5, ring, [58, 30, 2], 0, 0.42); c.fillRect(ring - R * 0.5, y - R, R * 0.5, R * 2);
    if (this.gap > 0.5) {                                          // open: the gold glows where the cap stood
      var hot = clamp(this.gap / (R * 0.2), 0, 1);
      c.fillStyle = rgba(warm([[214, 180, 104], [255, 226, 130], [255, 240, 176]], tone), 0.5 * hot); c.fillRect(ring, y - R, rim - ring + 2, R * 2);
    }
    c.restore();

    // light on the glass: two soft boxes, the way the studio lights fall on the pill on the front page
    c.save(); pill(c, x0, y, tip, r); c.clip(); c.lineCap = "butt";
    var hx = Math.max(x0 + R * 0.95, x0 + R + slide), hx2 = ring - R * 0.24 + slide * 0.5;
    if (hx2 > hx + 6) {
      c.fillStyle = fade(c, hx, hx2, [255, 255, 246], 0.95, 0.55); this.strip(c, hx, hx2, y - R * 0.83, R * 0.085);
      c.fillStyle = fade(c, hx, hx2, [255, 252, 226], 0.5, 0.16); this.strip(c, hx - R * 0.04, hx2, y - R * 0.55, R * 0.2);
    }
    c.lineWidth = R * 0.17; c.strokeStyle = rgba([255, 252, 232], 0.5);
    c.beginPath(); c.arc(x0 + r, y, r * 0.71, Math.PI * (1.07 + this.light * 0.02), Math.PI * (1.36 + this.light * 0.02)); c.stroke();
    c.lineWidth = R * 0.06; c.strokeStyle = rgba([96, 226, 164], 0.42 - tone * 0.06);      // green light from below, as on the front page
    c.beginPath(); c.moveTo(ring - R * 0.2, y + r * 0.9); c.lineTo(x0 + r, y + r * 0.9); c.arc(x0 + r, y, r * 0.9, Math.PI / 2, Math.PI * 0.86); c.stroke();
    c.restore();
    pill(c, x0, y, tip - R * 0.06, r); c.lineWidth = 1; c.strokeStyle = rgba(blend(skin, white, 0.3), 0.34); c.stroke();

    this.drawPrint(c, x0, ring, y, R);
    this.drawRing(c, ring - R * 0.1, y, R * 0.965, R * 0.11, tone);
    this.drawCap(c, rim, tip, y, R, slide);

    // saved: a light runs along the whole capsule
    if (this.sweep < 1) {
      var t = this.sweep, sx = mix(tip + R * 2, x0 - R * 3, 1 - Math.pow(1 - t, 2.2)), sg = c.createLinearGradient(sx - R * 1.1, 0, sx + R * 1.1, 0);
      sg.addColorStop(0, "rgba(255,255,255,0)"); sg.addColorStop(0.5, rgba([255, 253, 238], 0.85 * (1 - t * 0.6))); sg.addColorStop(1, "rgba(255,255,255,0)");
      c.save(); pill(c, x0, y, tip, R); c.clip(); c.transform(1, 0, -0.35, 1, y * 0.35, 0); c.fillStyle = sg; c.fillRect(sx - R * 1.4, y - R * 1.2, R * 2.8, R * 2.4); c.restore();
    }
    if (this.focus) { pill(c, rim - 7, y, tip + 6, R + 6); c.lineWidth = 2.5; c.strokeStyle = rgba(ink, 1); c.stroke(); }
  };

  P.strip = function (c, x, x2, y, h) {                             // a long light with soft corners
    var q = Math.min(h / 2, 4);
    c.beginPath(); c.moveTo(x + q, y); c.lineTo(x2 - q, y); c.quadraticCurveTo(x2, y, x2, y + q); c.lineTo(x2, y + h - q); c.quadraticCurveTo(x2, y + h, x2 - q, y + h);
    c.lineTo(x + q, y + h); c.quadraticCurveTo(x, y + h, x, y + h - q); c.lineTo(x, y + q); c.quadraticCurveTo(x, y, x + q, y); c.closePath(); c.fill();
  };

  // The tray it lies in: how long it could get.
  P.drawTray = function (c) {
    var g = this.g, r = g.R + Math.max(6, g.R * 0.13), y = g.cy, ink = this.ink, lum = (ink[0] + ink[1] + ink[2]) / 765;
    var stretch = Math.max(0, this.tip - g.max) * 0.35;
    pill(c, g.x0 - (r - g.R), y, g.x1 + (r - g.R) + stretch, r);
    var shade = c.createLinearGradient(0, y - r, 0, y + r), dark = blend([24, 44, 30], [3, 9, 6], lum);
    shade.addColorStop(0, rgba(dark, mix(0.2, 0.46, lum))); shade.addColorStop(0.35, rgba(dark, mix(0.1, 0.27, lum))); shade.addColorStop(1, rgba(dark, mix(0.06, 0.18, lum)));
    c.fillStyle = shade; c.fill();
    c.lineWidth = 1; c.strokeStyle = rgba(ink, 0.13); c.stroke();
  };

  // The comb: a tooth for each $5, longer near the cap, gold as far as the capsule reaches.
  P.drawComb = function (c) {
    var g = this.g, ink = this.ink, gold = (ink[0] + ink[1] + ink[2]) > 380 ? [242, 201, 76] : [122, 87, 11], wide = Math.max(1.5, Math.min(2.5, g.pitch * 0.09));
    c.lineCap = "round"; c.lineWidth = wide;
    for (var i = 0; i < this.count; i++) {
      var x = this.placeX(i), d = (x - this.tip) / (g.pitch * 2.1), near = Math.exp(-d * d), len = g.tooth * (0.62 + near * 1.05), on = x <= this.tip + g.pitch * 0.3, bend = this.teeth[i];
      c.strokeStyle = on ? rgba(gold, 0.55 + near * 0.45) : rgba(ink, 0.3 + near * 0.3);
      c.beginPath(); c.moveTo(x, g.comb); c.quadraticCurveTo(x, g.comb + len * 0.5, x + bend, g.comb + len); c.stroke();
    }
  };

  // Slow lights inside the gold. They move against the cap, so the gold seems to lie deeper than the glass.
  P.drawStreaks = function (c, tone, xa, xb, y, r, body, skin) {
    var long = xb - xa, list = [[0.12, 0.05, 0.34, 0.1, 0.34], [0.48, 0.3, 0.26, 0.07, 0.26], [0.72, 0.02, 0.3, 0.06, 0.3], [0.3, 0.52, 0.42, 0.05, 0.22]], drift = (this.tip - this.g.min) * 0.0011;
    for (var i = 0; i < list.length; i++) {
      var s = list[i], at = (s[0] + drift * (i % 2 ? 1 : -0.7) + 4) % 1, x = xa + at * long, w = s[2] * Math.max(long, r * 5) * 0.5, col = Math.min(COLS - 1, Math.floor(at * COLS)), yy = y + s[1] * r - this.eta[col] * r * 0.6;
      c.save(); c.translate(x, yy); c.scale(w, r * s[3] * 1.6);
      var g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
      g.addColorStop(0, rgba(skin, s[4] * (0.5 + tone * 0.4))); g.addColorStop(1, rgba(skin, 0));
      c.fillStyle = g; c.fillRect(-1, -1, 2, 2); c.restore();
    }
  };

  // What is pressed into a saved capsule, like the code on a pill.
  P.drawPrint = function (c, x0, ring, y, R) {
    if (this.print < 0.02 || !this.word) return;
    var a = this.print, from = x0 + R * 0.62, room = ring - R * 0.42 - from, size = R * 0.74;
    c.save();
    c.font = "850 " + size.toFixed(1) + "px Archivo, Inter, sans-serif"; c.textAlign = "center"; c.textBaseline = "middle";
    var w = c.measureText(this.word).width * 0.74, k = Math.min(1, room / w);
    if (k > 0.45) {
      c.translate(from + room / 2, y + R * 0.13); c.scale(0.74 * k * (1 + (1 - a) * 0.12), k * (1 + (1 - a) * 0.12));
      c.fillStyle = "rgba(255,247,214," + 0.62 * a + ")"; c.fillText(this.word, 0, R * 0.035);
      c.fillStyle = "rgba(74,42,2," + 0.78 * a + ")"; c.fillText(this.word, 0, 0);
    }
    c.restore();
  };

  // The gold lock ring on the body: the cap closes onto it.
  P.drawRing = function (c, x, y, r, w, tone) {
    var bow = r * 0.055, hot = this.flash, cols = RING.map(function (q) { return blend(blend(q, [120, 104, 66], tone < 1 ? (1 - tone) * 0.45 : 0), [255, 252, 232], hot * 0.85); });
    c.beginPath(); c.moveTo(x, y - r); c.lineTo(x + w, y - r);
    c.quadraticCurveTo(x + w + bow * 2, y, x + w, y + r); c.lineTo(x, y + r); c.quadraticCurveTo(x + bow * 2, y, x, y - r); c.closePath();
    c.fillStyle = down(c, y, r, RING_AT, cols, 1); c.fill();
    if (hot > 0.02) {
      var g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
      g.addColorStop(0, rgba([255, 240, 180], 0.75 * hot)); g.addColorStop(1, rgba([255, 226, 130], 0));
      c.save(); c.globalCompositeOperation = "lighter"; c.translate(x, y); c.scale(r * (1.3 + (1 - hot) * 1.9), r * 1.32); c.fillStyle = g; c.fillRect(-1, -1, 2, 2); c.restore();
    }
  };

  P.drawCap = function (c, x, tip, y, R, slide) {
    var bow = R * 0.055, i;
    var path = function (inset) {
      var q = R - inset;
      c.beginPath(); c.moveTo(x + inset, y - q); c.lineTo(tip - R, y - q); c.arc(tip - R, y, q, -Math.PI / 2, Math.PI / 2); c.lineTo(x + inset, y + q); c.quadraticCurveTo(x + inset + bow * 2, y, x + inset, y - q); c.closePath();
    };
    c.save();
    path(0);
    c.fillStyle = down(c, y, R, CAP_AT, CAP, 0.93); c.fill();
    c.clip();
    c.fillStyle = fade(c, tip - R * 0.95, tip, [1, 38, 24], 0, 0.5); c.fillRect(tip - R, y - R, R, R * 2);     // the far end turns away
    // the gold behind the green glass
    var lvl = clamp(this.gold / this.span(), 0.05, 0.985), yy = y + R * 0.9 - lvl * R * 1.8 - this.eta[COLS - 5] * R;
    var gl = c.createLinearGradient(0, yy, 0, y + R);
    gl.addColorStop(0, rgba([214, 224, 96], 0.3)); gl.addColorStop(0.5, rgba([160, 190, 60], 0.13)); gl.addColorStop(1, rgba([160, 190, 60], 0));
    c.fillStyle = gl; c.fillRect(x, yy, tip - x, y + R - yy);
    c.fillStyle = rgba([224, 236, 150], 0.35); c.fillRect(x, yy - 1, tip - x - R * 0.3, Math.max(1, R * 0.025));
    // soft boxes
    var hx = x + R * 0.2 + slide, hx2 = tip - R * 0.98 + slide * 0.6;
    c.fillStyle = fade(c, hx, hx2, [255, 255, 255], 0.78, 0.5);
    c.beginPath(); c.moveTo(hx, y - R * 0.79); c.lineTo(hx2, y - R * 0.79); c.lineTo(hx2 + R * 0.05, y - R * 0.52); c.lineTo(hx, y - R * 0.52); c.closePath(); c.fill();
    c.lineCap = "butt"; c.lineWidth = R * 0.19; c.strokeStyle = "rgba(255,255,255,0.44)";
    c.beginPath(); c.arc(tip - R, y, R * 0.68, -Math.PI * (0.36 - this.light * 0.02), -Math.PI * (0.1 - this.light * 0.02)); c.stroke();
    c.lineWidth = R * 0.05; c.strokeStyle = "rgba(255,214,120,0.6)";
    c.beginPath(); c.arc(tip - R, y, R * 0.8, Math.PI * 0.1, Math.PI * 0.3); c.stroke();
    // three ridges to hold it by
    for (i = 0; i < 3; i++) {
      var gx = x + R * (0.52 + i * 0.2), gh = R * (0.34 - Math.abs(i - 1) * 0.05);
      c.lineCap = "round"; c.lineWidth = R * 0.066;
      c.strokeStyle = "rgba(0,34,21,0.55)"; c.beginPath(); c.moveTo(gx, y - gh + R * 0.12); c.quadraticCurveTo(gx + bow, y + R * 0.12, gx, y + gh + R * 0.12); c.stroke();
      c.lineWidth = R * 0.03;
      c.strokeStyle = "rgba(190,255,224,0.6)"; c.beginPath(); c.moveTo(gx + R * 0.036, y - gh + R * 0.12); c.quadraticCurveTo(gx + bow + R * 0.036, y + R * 0.12, gx + R * 0.036, y + gh + R * 0.12); c.stroke();
    }
    if (this.press > 0.01) { c.fillStyle = "rgba(180,255,220," + 0.13 * this.press + ")"; c.fillRect(x, y - R, tip - x, R * 2); }
    c.restore();
    path(0.5); c.lineWidth = 1; c.strokeStyle = "rgba(170,245,210,0.42)"; c.stroke();
    // its lip
    c.beginPath(); c.moveTo(x, y - R); c.quadraticCurveTo(x + bow * 2, y, x, y + R); c.lineWidth = Math.max(1.5, R * 0.05); c.strokeStyle = down(c, y, R, [0, 0.4, 1], [[190, 255, 224], [58, 190, 140], [4, 60, 40]], 0.9); c.stroke();
  };

  window.RxtCapsule = Capsule;
})();
