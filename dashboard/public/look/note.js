// Fresh print, signed in: "Your note" and what moves on the Overview. Fetched by look/desk.js once someone is at the desk.
// app.js owns every number, button and request. This file draws what it was handed and lets things press, turn and settle;
// the page works the same without it, and people who ask for less motion get the finished print, still.
//  1 the note: a petal for every post made  2 the crop on the Overview  3 the whole note  4 numbers that turn into place
//  5 presses, stamps and switches  6 a picture opens into its page and folds back  7 panels settle as you reach them
//  8 things to play with: the dial, the petals, the paper against the light, the charts under a finger, the foil
(function () {
  "use strict";
  var K = window.rxtDesk; if (!K || window.rxtDay) return;
  var page = K.page, $ = K.$, all = K.all, make = K.make, inks = K.inks, clamp = K.clamp, ease = K.ease, still = K.still, TAU = Math.PI * 2, DAY = 864e5;
  var SPRING = "cubic-bezier(0.2, 1.36, 0.4, 1)", SETTLE = "cubic-bezier(0.16, 0.84, 0.3, 1)";   // the two ways things come to rest here
  var buzz = function (ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* not on this phone */ } };

  // A sideways pull on something that also scrolls and also has things to press: up and down stays the page's, and a pull is never a press.
  function pull(el, o) {
    var id = null, on = false, x = 0, y = 0, done = -1e9;
    el.addEventListener("pointerdown", function (e) { if (e.button || (o.skip && o.skip(e))) return; id = e.pointerId; x = e.clientX; y = e.clientY; on = false; if (o.down) o.down(e); });
    el.addEventListener("pointermove", function (e) { if (e.pointerId !== id) return; if (!on) { if (Math.abs(e.clientX - x) + Math.abs(e.clientY - y) < 7) return; on = true; try { el.setPointerCapture(id); } catch (x2) { /* gone already */ } if (o.start) o.start(e); } o.move(e); });
    ["pointerup", "pointercancel"].forEach(function (t) { el.addEventListener(t, function (e) { if (e.pointerId !== id) return; id = null; if (on) { on = false; done = performance.now(); if (o.end) o.end(e); } }); });
    el.addEventListener("click", function (e) { if (performance.now() - done < 300) { done = -1e9; e.preventDefault(); e.stopPropagation(); } }, true);
    el.addEventListener("dragstart", function (e) { e.preventDefault(); });
  }

  // ================================================================ 1 the note
  // One turn is the days from the first post to the last (at least 28), and each slot has its own ring, the first of the day innermost.
  // Posts of one slot on one day share that day's room, so every post keeps a petal of its own. Extra posts sit on the red rim.
  function layout(posts, slots, inner) {
    if (!posts.length) return { petals: [], rings: rings(slots, inner), turn: 28, first: null };
    var first = Date.parse(posts[0].day), last = Date.parse(posts[posts.length - 1].day), turn = Math.max(28, Math.round((last - first) / DAY) + 1), R = rings(slots, inner), rooms = {};
    posts.forEach(function (p) { var r = slots.indexOf(p.slot), k = p.day + "|" + r; (rooms[k] = rooms[k] || []).push(p); });
    var petals = posts.map(function (p, i) {
      var r = slots.indexOf(p.slot), room = rooms[p.day + "|" + r], at = room.indexOf(p), n = room.length, ring = r < 0 ? R.rim : R.of[r], d = Math.round((Date.parse(p.day) - first) / DAY);
      return { i: i, p: p, ring: r, mid: ring.mid, amp: ring.amp * (p.reel || r < 0 ? 1 : 0.92), a: -Math.PI / 2 + (d + (at + 0.5) / n) / turn * TAU, half: Math.PI / turn / n * 1.1, ink: r < 0 ? "red" : p.reel ? "green" : "gold", lines: n > 2 || r < 0 ? 9 : p.reel ? 13 : 12, waves: n > 2 ? 1 : r < 0 || p.reel || n > 1 ? 2 : 3 };
    });
    return { petals: petals, rings: R, turn: turn, first: first };
  }
  function rings(slots, inner) {
    var n = slots.length || 1, plan = n === 3 ? [[0.395, 0.085], [0.575, 0.15], [0.815, 0.15]] : slots.map(function (_, i) { var w = 0.6 / n; return [0.33 + w * (i + 0.5), w * 0.56]; }), f = function (m, a) { return { mid: inner + (1 - inner) * m, amp: (1 - inner) * a }; };
    return { of: plan.map(function (x) { return f(x[0], x[1]); }), rim: f(0.962, 0.036) };
  }
  // A petal is a bundle of waves that swell and close again within its own day.
  function petal(q, R) {
    var path = new Path2D(), pts = clamp(Math.round(R * q.half * q.mid * 0.62), 14, 44) * (q.waves > 2 ? 1.3 : 1) | 0, j, i;
    for (j = 0; j < q.lines; j++) for (i = 0; i <= pts; i++) {
      var u = i / pts * 2 - 1, r = R * (q.mid + q.amp * Math.pow(Math.cos(u * Math.PI / 2), q.waves > 2 ? 1 : 0.75) * Math.sin(q.waves * Math.PI * u + TAU * j / q.lines)), t = q.a + u * q.half, x = r * Math.cos(t), y = r * Math.sin(t);
      if (i) path.lineTo(x, y); else path.moveTo(x, y);
    }
    return path;
  }
  var hue = function (ink) { return { green: ink.green, gold: ink.gold, red: ink.red, lit: { green: "#d6f6e4", gold: "#fff0c4", red: "#ffd9c8" } }; };
  // The parts every note has: the rings, a mark for each day, and the opening words of the posts, too small to read on purpose.
  function frame(g, L, R, d, ink, words, full) {
    var i, a, wide = full ? 0.7 * d : Math.max(0.75 * d, R / 620);
    g.lineWidth = wide; g.strokeStyle = ink.leaf;
    L.rings.of.forEach(function (r) { g.globalAlpha = 0.95; [-2.6, 0, 2.6].forEach(function (o) { g.beginPath(); g.arc(0, 0, R * r.mid + o * d, 0, TAU); g.stroke(); }); });
    g.strokeStyle = ink.red; g.globalAlpha = 0.9; [-1.4, 1.4].forEach(function (o) { g.beginPath(); g.arc(0, 0, R * L.rings.rim.mid + o * d, 0, TAU); g.stroke(); });
    g.strokeStyle = ink.text; g.globalAlpha = 0.7; g.beginPath(); g.arc(0, 0, R * 1.006, 0, TAU); g.stroke();
    var mon = L.first === null ? 1 : (8 - new Date(L.first).getUTCDay()) % 7;   // the first Monday of the turn
    for (i = 0; i < L.turn; i++) { a = -Math.PI / 2 + i / L.turn * TAU; var big = i % 7 === mon % 7, r1 = R * 1.01, r2 = R * (big ? 1.034 : 1.02); g.lineWidth = (big ? 1.5 : 1) * d; g.beginPath(); g.moveTo(r1 * Math.cos(a), r1 * Math.sin(a)); g.lineTo(r2 * Math.cos(a), r2 * Math.sin(a)); g.stroke(); }
    if (words) {
      var size = Math.max(5.4 * (full || d), R * 0.0165), r = R * 1.044; g.font = "500 " + size + "px 'DM Mono', monospace"; g.fillStyle = ink.text; g.globalAlpha = 0.66; g.textAlign = "center";
      var step = g.measureText("0").width * 1.06 / r, room = Math.floor(TAU / step), t = words.slice(-room); while (t.length && t.length < room) t += " \u00b7";
      for (i = 0; i < t.length; i++) { if (t[i] === " ") continue; a = -Math.PI / 2 + i * step; g.save(); g.rotate(a + Math.PI / 2); g.fillText(t[i], 0, -r); g.restore(); }
    }
    g.globalAlpha = 1;
  }
  var microprint = function (posts) { return posts.map(function (p) { return p.hook.replace(/\u20b9/g, "Rs ").replace(/[^\x20-\x7e]/g, "").trim().toUpperCase(); }).filter(Boolean).join(" \u00b7 ") + " \u00b7 "; };
  function strokePetal(g, q, path, ink, d, R, lit) { g.strokeStyle = lit ? hue(ink).lit[q.ink] : ink[q.ink]; g.lineWidth = Math.max(0.8 * d, R / 560) * (lit ? 1.25 : 1); g.stroke(path); }

  // Draws a note into a canvas a few petals at a time, in the order the posts were made, so a phone never has to wait for it.
  function Printer(cv, box, posts, slots, o) {
    var me = this, g = cv.getContext("2d"), d = Math.min(3, window.devicePixelRatio || 1), W = box.w, H = box.h; if (W * H * d * d > 6e6) d = Math.sqrt(6e6 / (W * H));
    if (o.top) d = Math.min(d, o.top); cv.width = Math.round(W * d); cv.height = Math.round(H * d);
    var pens = o.sheets && o.sheets.map(function (c) { if (c === cv) return g; c.width = cv.width; c.height = cv.height; return c.getContext("2d"); }), R = box.r * d, cx = box.x * d, cy = box.y * d, L = layout(posts, slots, o.inner), ink = inks(o.from || cv.parentElement), seen = L.petals.filter(function (q) { var x = cx + R * q.mid * Math.cos(q.a), y = cy + R * q.mid * Math.sin(q.a), m = R * (q.amp + q.half); return x > -m && x < cv.width + m && y > -m && y < cv.height + m; }), at = 0, raf = 0, t0 = 0, cuts = {};
    this.d = d; this.R = R; this.cx = cx; this.cy = cy; this.seen = seen; this.petals = L.petals; this.ink = ink; this.done = false; this.lay = L; this.words = o.words ? microprint(posts) : "";
    this.path = function (q) { return cuts[q.i] || (cuts[q.i] = petal(q, R)); };
    (pens || [g]).forEach(function (k) { k.setTransform(1, 0, 0, 1, cx, cy); k.lineJoin = "round"; k.globalAlpha = 0.94; }); frame(g, L, R, d, ink, this.words);
    function some(n) { g.globalAlpha = 0.94; for (; n > 0 && at < seen.length; n--, at++) strokePetal(pens ? pens[o.sheetOf(seen[at])] : g, seen[at], me.path(seen[at]), ink, d, R); g.globalAlpha = 1; if (at >= seen.length && !me.done) { me.done = true; if (o.then) o.then(me); } }
    this.finish = function () { cancelAnimationFrame(raf); some(1e4); };
    if (!o.ms || still()) some(1e4);
    else raf = requestAnimationFrame(function run(t) { if (!t0) t0 = t; if (!cv.isConnected) return; var want = Math.ceil(ease((t - t0) / o.ms) * seen.length), stop = performance.now() + 9; while (at < want && performance.now() < stop) some(1); if (at < seen.length) raf = requestAnimationFrame(run); else some(0); });
    // which petal is under a point (in css pixels); lean(petal) says how far its ring has swung
    this.hit = function (x, y, lean) {
      var px = x * d - cx, py = y * d - cy, r = Math.sqrt(px * px + py * py) / R, a = Math.atan2(py, px), best = null, near = 1.15;
      L.petals.forEach(function (q) { var w = lean ? lean(q) : [0, 1], da = Math.abs(((a - w[0] - q.a) % TAU + TAU + Math.PI) % TAU - Math.PI) / Math.max(q.half, 0.018), dr = Math.abs(r / w[1] - q.mid) / Math.max(q.amp, 0.03), k = Math.max(da, dr * 0.94); if (k < near) { near = k; best = q; } });
      return best;
    };
  }

  // ================================================================ 2 the crop on the Overview
  // The living part of the page. The rings of petals lie on sheets of their own and swing gently against each other, like the
  // discs of a lathe, over the plate everyone gets, which turns; and every few seconds a ring of light runs out from today
  // across all the posts before it. The sheets are drawn once and only moved after that, so the phone's graphics chip does the
  // work. Everything rests while the page is scrolled, out of sight, or under the mouse, so a petal can be pointed at.
  // Point at a petal and it says which post it is; press it and the whole note opens there.
  var kept = null, EDGE = 44, lit0 = 0;                        // kept: the sheets of the last drawing: a redrawn page gets them back as they were
  function Crop(box) {
    var nt = $(".nt", box), rose = $(".rose", box), tag = $(".nt-tag", box), slots = (box.dataset.slots || "").split(",").filter(Boolean), posts = box._posts || null, W = 0, H = 0, face = null, glow = null, g = null, hot = null, base = null, rings = [];
    function geometry() { W = box.clientWidth; H = box.clientHeight; var s = rose.offsetWidth; return { w: W + 2 * EDGE, h: H + 2 * EDGE, x: rose.offsetLeft + EDGE, y: rose.offsetTop + EDGE, r: s / 2 / 0.545 }; }
    function lay() { nt.append.apply(nt, [kept.base].concat(kept.rings, [kept.wave, kept.glow])); kept.nt = nt; }
    this.draw = function (fresh) {
      var q = geometry(); if (!W || !q.r) return;
      posts = box._posts || null;
      var key = [W, H, Math.round(q.r), K.dark(), posts ? posts.length + (posts.length ? posts[posts.length - 1].topic : "") : "none"].join("|");
      if (kept && kept.key === key) { if (kept.nt !== nt) lay(); face = kept.print; base = kept.base; glow = kept.glow; rings = kept.rings; g = glow.getContext("2d"); time(); return; }
      var size = [Math.round(q.r), K.dark()].join(), few = K.small.matches, wave = make("i", "nt-wave"), i;
      base = kept && kept.size === size ? kept.base : plate(q);
      // a phone moves two sheets, a computer one for every ring; the last also carries the frame and the rim
      rings = []; for (i = 0; i < (few ? 2 : slots.length + 1); i++) { var c = make("canvas", "nt-ring"); c.style.transformOrigin = q.x + "px " + q.y + "px"; c.style.setProperty("--by", [3.4, -3.1, 2.8, -1.8][i % 4] + "deg"); c._sec = [4.6, 5.3, 6.1, 7.4][i % 4]; rings.push(c); }
      wave.style.cssText = "width:" + q.r * 2.3 + "px;height:" + q.r * 2.3 + "px;left:" + (q.x - q.r * 1.15) + "px;top:" + (q.y - q.r * 1.15) + "px";
      glow = make("canvas", "nt-glow");
      var ms = fresh && posts && !still() ? (visit && !visit.first ? 900 : 1600) : 0, top = rings[rings.length - 1];
      face = new Printer(top, q, posts || [], slots, { inner: 0.34, words: !!(posts && posts.length), ms: ms, from: nt, top: few ? 2.4 : 0, sheets: rings, sheetOf: function (p) { return p.ring < 0 ? rings.length - 1 : p.ring % rings.length; } });
      var gd = Math.min(2, face.d); glow.width = Math.round(q.w * gd); glow.height = Math.round(q.h * gd); g = glow.getContext("2d");
      kept = { key: key, base: base, rings: rings, wave: wave, glow: glow, print: face, size: size }; hot = null;
      nt.textContent = ""; lay();
      if (posts && !lit0) lit0 = performance.now() + (fresh ? 900 : 200);
      time();
    };
    // the plate everyone gets, pale, on a sheet of its own that turns all the time
    function plate(q) {
      var c = document.createElement("canvas"), s = q.r * 1.94, d = Math.min(K.small.matches ? 1.6 : 2, window.devicePixelRatio || 1); if (s * d > 1900) d = 1900 / s; c.className = "nt-base"; c.width = c.height = Math.round(s * d); c.style.cssText = "width:" + s + "px;height:" + s + "px;left:" + (q.x - s / 2) + "px;top:" + (q.y - s / 2) + "px";
      var k = c.getContext("2d"), ink = inks(nt), R = c.width / 2; k.translate(R, R); k.lineJoin = "round";
      K.lathe(k, R, [36, 16, 0.86, 0.995, 0, 6, 0, 0], ink.leaf, Math.max(0.8 * d, R / 640), 0.5); K.lathe(k, R, [12, 26, 0.55, 0.94, 0.2, 12, 0.8, 0.4], ink.leaf, Math.max(0.8 * d, R / 640), 0.42);
      return c;
    }
    // everything keeps one clock, so a page that is drawn again goes on from where it was
    function time() {
      var now = performance.now(); base.style.animationDelay = -(now / 1000 % 80).toFixed(2) + "s";
      rings.forEach(function (c) { c.style.animationDuration = c._sec + "s"; c.style.animationDelay = -(now / 1000 % (2 * c._sec)).toFixed(2) + "s"; });
      if (lit0 && !still()) { kept.wave.style.animationDelay = ((lit0 - now) / 1000).toFixed(2) + "s"; kept.wave.classList.add("on"); }
    }
    if ("IntersectionObserver" in window) new IntersectionObserver(function (l, io) { if (!box.isConnected) { io.disconnect(); return; } box.classList.toggle("away", !l[l.length - 1].isIntersecting); }).observe(box);
    // how far the sheet a petal lies on has swung just now: [angle, size]
    function lean() { var now = rings.map(function (c) { var m = /matrix\(([^)]+)\)/.exec(getComputedStyle(c).transform); if (!m) return [0, 1]; var v = m[1].split(","); return [Math.atan2(+v[1], +v[0]), Math.sqrt(v[0] * v[0] + v[1] * v[1])]; }); return function (q) { return now[q.ring < 0 ? rings.length - 1 : q.ring % rings.length]; }; }
    var at = function (e) { var r = box.getBoundingClientRect(); return face && face.hit(e.clientX - r.left + EDGE, e.clientY - r.top + EDGE, lean()); }, onNote = function (e) { return !(e.target instanceof Element) || !e.target.closest(".rose, .nt-tag, .gold-seal"); };
    var label = null;
    function peek(q) {
      if (q === hot) return; hot = q; box.classList.toggle("on-petal", !!q);
      var b = $("b", tag), s = $("span", tag);
      if (q) { if (!label) label = [b.textContent, s.textContent]; b.textContent = new Date(q.p.day + "T06:30:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }) + ", " + (slots.indexOf(q.p.slot) < 0 ? "extra" : q.p.slot); s.textContent = q.p.topic; }
      else if (label) { b.textContent = label[0]; s.textContent = label[1]; label = null; }
      if (!g || !face) return; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, glow.width, glow.height); if (!q) return;
      var k = glow.width / (face.d * (W + 2 * EDGE)), w = lean()(q); g.setTransform(k, 0, 0, k, face.cx * k, face.cy * k); g.rotate(w[0]); g.scale(w[1], w[1]); for (var n = 0; n < 2; n++) strokePetal(g, q, face.path(q), face.ink, face.d, face.R, true);
    }
    box.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse") return;
      var on = onNote(e); box.classList.toggle("held", on); peek(on ? at(e) : null);
      if (still()) return;
      var r = box.getBoundingClientRect(); box.style.setProperty("--tx", ((e.clientX - r.left) / r.width * 2 - 1).toFixed(3)); box.style.setProperty("--ty", ((e.clientY - r.top) / r.height * 2 - 1).toFixed(3));
    }, { passive: true });
    // a finger drawn along the petals reads them one after the other; the last one stays named for a moment
    var stay = 0; pull(box, { skip: function (e) { return e.pointerType === "mouse" || !onNote(e); }, start: function () { clearTimeout(stay); box.classList.add("held"); }, move: function (e) { var q = at(e); if (q) peek(q); }, end: function () { stay = setTimeout(function () { box.classList.remove("held"); peek(null); }, 1800); } });
    box.addEventListener("pointerleave", function (e) { if (e.pointerType !== "mouse") return; box.classList.remove("held"); peek(null); box.style.setProperty("--tx", 0); box.style.setProperty("--ty", 0); });
    box.addEventListener("click", function (e) { if (!onNote(e) || !box._open || !posts || !posts.length) return; var q = at(e); if (q) box._open(q.i); });
    this.box = box;
  }
  var crop = null, cropW = 0;
  K.onMode.push(function () { kept = null; if (crop && crop.box.isConnected) crop.draw(false); });
  // while the page is being scrolled the whole phone is for scrolling: the note waits
  var hush = 0; window.addEventListener("scroll", function () { if (!crop || !crop.box.isConnected) return; if (!hush) crop.box.classList.add("hush"); clearTimeout(hush); var b = crop.box; hush = setTimeout(function () { hush = 0; b.classList.remove("hush"); }, 160); }, { passive: true });
  window.addEventListener("resize", function () { if (crop && crop.box.isConnected) { clearTimeout(cropW); cropW = setTimeout(function () { crop.draw(false); }, 120); } });

  // ================================================================ 3 the whole note, in its own box
  window.rxtWhole = function (box, posts, at, pick) {
    var cv = $(".wn-note", box), over = make("canvas", "wn-over"), slots = box.dataset.slots.split(",").filter(Boolean), g, art, now = at, held = false; cv.after(over);
    function draw(ms) { var s = box.clientWidth; if (!s) return; art = new Printer(cv, { w: s, h: s, x: s / 2, y: s / 2, r: s / 2 / 1.075 }, posts, slots, { inner: 0, words: true, ms: ms, then: function () { light(); } }); over.width = cv.width; over.height = cv.height; g = over.getContext("2d"); }
    function light() { if (!g || !art.petals[now]) return; g.clearRect(0, 0, over.width, over.height); var q = art.petals[now]; g.save(); g.translate(art.cx, art.cy); g.beginPath(); var r1 = art.R * 0.31, r2 = art.R * 1.0; g.moveTo(r1 * Math.cos(q.a), r1 * Math.sin(q.a)); g.lineTo(r2 * Math.cos(q.a), r2 * Math.sin(q.a)); g.strokeStyle = art.ink.red; g.lineWidth = 1.4 * art.d; g.stroke(); strokePetal(g, q, art.path(q), art.ink, art.d, art.R, true); strokePetal(g, q, art.path(q), art.ink, art.d, art.R, true); g.restore(); }
    var go = function (i) { if (i === now) return; now = i; light(); }, read = function (e) { var r = box.getBoundingClientRect(), q = art && art.hit(e.clientX - r.left, e.clientY - r.top); if (q && q.i !== now) { go(q.i); pick(q.i); } };
    // The loupe: press and hold the note (or press and slide) and look close. The small print on the rim can be read in it.
    var glass = make("canvas", "wn-loupe"), lg = glass.getContext("2d"), G = 0, up = false, wait = 0, lx = 0, ly = 0; box.appendChild(glass);
    function look() {
      if (!art) return; var Z = 3.3, dd = Math.min(2.5, window.devicePixelRatio || 1), S = glass.clientWidth || 150, r = box.getBoundingClientRect(), x = clamp(lx - r.left, 0, r.width), y = clamp(ly - r.top, 0, r.height), far = S / 2 / Z * art.d + 4;
      if (G !== S * dd) { G = S * dd; glass.width = glass.height = Math.round(G); }
      var above = y > S + 14; glass.style.translate = clamp(x - S / 2, 4, r.width - S - 4) + "px " + (above ? y - S - 26 : y + 40) + "px";
      lg.setTransform(1, 0, 0, 1, 0, 0); lg.fillStyle = K.dark() ? "#0a3325" : "#0d5039"; lg.fillRect(0, 0, G, G);
      var k = Z * dd / art.d; lg.setTransform(k, 0, 0, k, G / 2 - (x * art.d - art.cx) * k, G / 2 - (y * art.d - art.cy) * k); lg.lineJoin = "round";
      var px = x * art.d - art.cx, py = y * art.d - art.cy; frame(lg, art.lay, art.R, art.d * 0.55, art.ink, Math.hypot(px, py) > art.R * 0.8 ? art.words : "", art.d); lg.globalAlpha = 0.95;
      art.petals.forEach(function (q) { if (Math.hypot(px - art.R * q.mid * Math.cos(q.a), py - art.R * q.mid * Math.sin(q.a)) < art.R * (q.amp + q.half) + far) strokePetal(lg, q, art.path(q), art.ink, art.d * 0.5, art.R * 0.5, q.i === now); });
    }
    function lift() { clearTimeout(wait); held = false; if (up) { up = false; glass.classList.remove("on"); } }
    function raise() { if (!held || up || !posts.length) return; up = true; glass.classList.add("on"); look(); }
    box.addEventListener("pointerdown", function (e) { if (e.button) return; held = true; lx = e.clientX; ly = e.clientY; read(e); clearTimeout(wait); wait = setTimeout(raise, 190); });
    box.addEventListener("pointermove", function (e) { var far = Math.abs(e.clientX - lx) + Math.abs(e.clientY - ly); if (e.pointerType === "mouse" || held) read(e); if (held && !up && far > 8) raise(); if (up) { lx = e.clientX; ly = e.clientY; look(); } });
    ["pointerup", "pointercancel", "pointerleave"].forEach(function (t) { box.addEventListener(t, lift); });
    box.addEventListener("touchmove", function (e) { if (up && e.cancelable) e.preventDefault(); }, { passive: false }); box.addEventListener("contextmenu", function (e) { if (held || up) e.preventDefault(); });
    draw(posts.length ? 700 : 0);
    var size = function () { if (!box.isConnected) { window.removeEventListener("resize", size); return; } draw(0); }; window.addEventListener("resize", size);
    return { pick: go };
  };

  // ================================================================ 4 numbers turn into place, like the wheels of a numbering stamp
  // The number itself is on the page from the start (and is what a screen reader hears); the wheels only cover it while they turn.
  function roll(el, quick) {
    var text = el.dataset.t || el.textContent; if (still() || !/\d/.test(text) || el.classList.contains("rolling") || !el.offsetWidth) return;
    var over = make("span", "roll"), wheels = [];
    Array.from(text).forEach(function (c) {
      var w = document.createElement("span"); w.className = "rl"; w.innerHTML = '<span class="eng rl-room" data-t="' + c + '">' + c + "</span>";
      if (/\d/.test(c)) { var turns = quick ? 3 : 5, col = document.createElement("span"); col.className = "rl-in"; for (var i = turns; i >= 0; i--) { var v = (Number(c) + 10 - i) % 10; col.insertAdjacentHTML("beforeend", '<span class="eng" data-t="' + v + '">' + v + "</span>"); } w.appendChild(col); wheels.push([col, turns]); } else w.classList.add("rl-fix");
      over.appendChild(w);
    });
    el.classList.add("rolling"); el.appendChild(over);
    var runs = wheels.map(function (w, i) { return w[0].animate([{ transform: "translateY(0)" }, { transform: "translateY(" + -w[1] * 1.2 + "em)" }], { duration: (quick ? 260 : 420) + i * 90, delay: i * 30, easing: "cubic-bezier(0.18, 0.82, 0.26, 1.04)", fill: "both" }).finished.catch(function () {}); });
    var late = 0, end = function () { clearTimeout(late); if (!over.parentNode) return; over.remove(); el.classList.remove("rolling"); }; Promise.all(runs).then(end); late = setTimeout(end, 1600);
  }
  window.rxtRoll = roll;                                       // the number on the reach landscape's card turns too
  new MutationObserver(function (l) { l.forEach(function (m) { if (m.target.id === "followers" && m.oldValue && m.oldValue !== m.target.dataset.t) roll(m.target, true); }); }).observe(page, { subtree: true, attributes: true, attributeFilter: ["data-t"], attributeOldValue: true });

  // ================================================================ 5 presses, stamps and switches
  var here = function () { return document.body.classList.contains("app"); };
  // a pressed plate leaves its ink for a moment
  document.addEventListener("click", function (e) {
    var b = here() && e.target instanceof Element && e.target.closest(".btn:not(:disabled)"); if (!b || still()) return;
    var r = b.getBoundingClientRect(), i = make("i", "ink-print"); i.style.cssText = "left:" + r.left + "px;top:" + r.top + "px;width:" + r.width + "px;height:" + r.height + "px"; document.body.appendChild(i); setTimeout(function () { i.remove(); }, 460);
  }, true);
  // the steps of a run are inked one after the other when you ask for them
  document.addEventListener("click", function (e) { var b = here() && e.target instanceof Element && e.target.closest("[data-steps]"), r = b && b.closest(".run"); if (!r) return; r.classList.add("inking"); clearTimeout(r._ink); r._ink = setTimeout(function () { r.classList.remove("inking"); }, 1800); }, true);
  // Rewards in three sizes. A tick: a switch has been set. A stamp: something was saved. The gold seal: a whole day of posts is really out.
  function tick(near) { if (!near) return; var t = make("i", "ink-tick", '<svg viewBox="0 0 24 24"><path pathLength="1" d="M3.5 13 9.5 19 21 4.5"/></svg>'); near.appendChild(t); setTimeout(function () { t.remove(); }, 2600); }
  function stamp(box, words) { var s = make("div", "ink-stamp", "<b></b><span></span>"); s.firstChild.textContent = words[0]; s.lastChild.textContent = words[1]; box.appendChild(s); setTimeout(function () { s.remove(); }, 2600); }
  // The page is drawn again after a save, so what each switch said before is remembered here: a changed one turns over in front of you.
  var said = null;
  function switches(day) {
    var now = {}; all(".seg[id]", day).forEach(function (s) { now[s.id] = all("button.on", s).map(function (b) { return b.dataset.v; }).join(); }); var bud = $("#budget-range", day); if (bud) now.budget = bud.defaultValue;
    if (said && said.day !== day) Object.keys(now).forEach(function (id) {
      if (said[id] === undefined || said[id] === now[id]) return;
      if (id === "budget") { stamp($("#budget", day), ["Saved", "$" + now[id] + " a week"]); return; }
      var s = document.getElementById(id), on = all("button", s).filter(function (b) { return (now[id].split(",").indexOf(b.dataset.v) >= 0) !== (said[id].split(",").indexOf(b.dataset.v) >= 0); }); s.classList.add("turned"); on.forEach(function (b) { b.classList.add("just"); }); tick($(".set-say h3", s.closest(".set")));
    });
    now.day = day; said = now;
  }
  // A post has gone out while you were looking: its postmark is struck, and the big number turns on by one.
  var before = null;
  function wentOut(day) {
    var num = $(".td-h1 .eng", day), now = { day: day, n: num ? num.dataset.t : "", st: {} }; all(".coupon", day).forEach(function (c) { now.st[c.dataset.slot] = c.dataset.st; });
    var was = before; before = now; if (!was || was.day === day || page.classList.contains("enter")) return;
    var out = all(".coupon", day).filter(function (c) { return c.dataset.st === "done" && was.st[c.dataset.slot] && was.st[c.dataset.slot] !== "done"; }); if (!out.length) return;
    if (num && was.n !== now.n) roll(num, true);
    if (!still()) out.forEach(function (c) { c.classList.add("just-out"); });
    if (!$(".gold-seal", day)) buzz(18);
  }
  // The day's gold seal is struck once, the first time you see that every slot is out, and is simply there after that.
  function goldSeal(day) {
    var s = $(".gold-seal", day); if (!s || s._seen) return; s._seen = true;
    var old = ""; try { old = window.localStorage.getItem("rxt-sealed") || ""; window.localStorage.setItem("rxt-sealed", s.dataset.day); } catch (e) { /* private mode */ }
    if (old === s.dataset.day || still()) return;
    s.classList.add("strike"); setTimeout(function () { buzz(28); }, 760);
  }

  // ================================================================ 6 a picture opens into its page, and folds back to where it was
  var from = null, modal = $("#modal"), box = modal && $(".modal-box", modal);
  document.addEventListener("click", function (e) {
    var b = here() && e.target instanceof Element && e.target.closest("[data-key], #draft-view, #note-open, .plate, #draft-posted, #mode button, #xpost button, .post-card, .q-thumb, .q-chip, [data-edit], [data-opens]"); from = null; if (!b || modal.contains(b)) return;
    var pic = b.id === "draft-view" ? $(".tk-pic") : b.matches(".plate") ? $(".rose", b) : b.matches("#note-open") ? $(".rose") : $(".thumb", b) || b; if (pic) from = { el: pic, t: performance.now() }; var peel = $(".thumb", b); if (peel && b.matches(".post-card")) { peel.classList.add("peeled"); setTimeout(function () { peel.classList.remove("peeled"); }, 700); }
  }, true);
  if (box && "MutationObserver" in window) {
    var opened = null;
    new MutationObserver(function () {
      if (!modal.hidden && from && performance.now() - from.t < 900 && !still()) {
        var a = from.el.getBoundingClientRect(), b = box.getBoundingClientRect(); opened = from; from = null; if (!a.width || !b.width) return;
        var s = clamp(a.width / b.width, 0.08, 0.6); box.animate([{ transform: "translate(" + (a.left + a.width / 2 - b.left - b.width / 2) + "px," + (a.top + a.height / 2 - b.top - b.height / 2) + "px) scale(" + s + ")", clipPath: "inset(0)" }, { transform: "none", clipPath: "inset(0)" }], { duration: 280, easing: SETTLE });
        setTimeout(function () { var f = $(".frame img, .wn-plate", box); if (opened && f) { opened.at = f.getBoundingClientRect(); opened.src = f.nodeName === "IMG" ? f.src : ""; if (!opened.src) opened.disc = $(".wn-note", f); } }, 320);
      } else if (modal.hidden && opened) {
        var o = opened; opened = null; if (!(o.src || o.disc) || !o.at || still() || !o.el.isConnected) return;
        var to = o.el.getBoundingClientRect(), g = o.src ? make("img", "fold") : make("canvas", "fold disc"); if (!to.width || to.bottom < 0 || to.top > window.innerHeight) return; if (o.src) g.src = o.src; else { g.width = g.height = 420; g.getContext("2d").drawImage(o.disc, 0, 0, 420, 420); }      // the whole note folds back into the plate it came from
        g.style.cssText = "left:" + to.left + "px;top:" + to.top + "px;width:" + to.width + "px;height:" + to.height + "px"; document.body.appendChild(g);
        g.animate([{ transform: "translate(" + (o.at.left - to.left) + "px," + (o.at.top - to.top) + "px) scale(" + o.at.width / to.width + "," + o.at.height / to.height + ")", opacity: 1 }, { transform: "none", opacity: 1, offset: 0.86 }, { transform: "none", opacity: 0 }], { duration: 240, easing: SETTLE }).onfinish = function () { g.remove(); };
        setTimeout(function () { g.remove(); }, 500);
      }
    }).observe(modal, { attributes: true, attributeFilter: ["hidden"] });
  }

  // ================================================================ 7 panels settle as you reach them; the charts and numbers in them print then
  // The panels only move into place on the first visit. The bars, the prints of the 14 days and the numbers come in on every visit,
  // shorter after the first, and each one waits until it is really in front of you: on a phone that is long after its panel.
  // The page is often drawn a second time a moment after it opens, when newer answers arrive. What you have not reached by then still waits for you.
  var visit = null, watch = null;
  function settle(day) {
    if (page.classList.contains("enter") && (!visit || visit.day !== day)) { visit = { first: day.classList.contains("first"), day: day, seen: {} }; }
    if (still() || !visit || !("IntersectionObserver" in window)) return;
    var again = visit.day !== day; if (!day._watch) {
      var seen = function (l, io) { l.forEach(function (e) {
        var t = e.target; if (!e.isIntersecting) return; io.unobserve(t); visit.seen[t._bit] = true; if (!t.matches(".wait, .hold, .eng")) return; t.classList.remove("wait", "hold");
        if (t.matches(".eng")) roll(t, !visit.first); else if (t.matches(".fn-grid")) setTimeout(function () { t.classList.add("done"); }, 1300);
      }); };
      if (watch) watch.forEach(function (w) { w.disconnect(); });
      watch = day._watch = [new IntersectionObserver(seen, { rootMargin: "0px 0px -7% 0px" }), new IntersectionObserver(seen, { rootMargin: "0px 0px -17% 0px" })]; day.classList.toggle("later", again);
    }
    var hold = function (list, cls, io) { list.forEach(function (p, i) { if (p._bit) return; p._bit = cls + (p.id || p.className.split(" ")[0]) + i; if (visit.seen[p._bit]) { if (cls === "hold") p.classList.add("done"); return; } if (!p.matches(".eng")) p.classList.add(cls); io.observe(p); }); };
    if (visit.first) hold(all(":scope > :not(.td-lead)", day), "wait", day._watch[0]);
    hold(all(":scope > :not(.td-lead) .eng[data-ink]", day), "num", day._watch[1]); hold(all(".fn-grid", day), "hold", day._watch[1]); hold(all(".rc", day), "hold", day._watch[1]);
  }

  // ================================================================ 8 things to play with
  // They only answer the hand: nothing here saves, sends or changes anything, and the page is complete for whoever never finds them.
  var tipBox = document.getElementById("tooltip");
  function tip(html, x, y) { if (!tipBox) return; if (!html) { tipBox.hidden = true; return; } tipBox.innerHTML = html; tipBox.hidden = false; var r = tipBox.getBoundingClientRect(); tipBox.style.left = clamp(x - r.width / 2, 8, window.innerWidth - r.width - 8) + "px"; tipBox.style.top = Math.max(8, y - r.height - 34) + "px"; }

  // The dial in the middle is a lathe: turn it by hand, or give it a push. It has weight, and its foil takes the light as it turns.
  function dial(day) {
    var box = $("#rose", day), r = box && box._rose; if (!r || !r.turn || box._dial) return; box._dial = true;
    coaster(box, function (by, v, a) { r.turn(by); box.style.setProperty("--spin", a.toFixed(3) + "rad"); box.style.setProperty("--glint", still() ? 0 : Math.min(1, 0.3 + Math.abs(v) / 8).toFixed(2)); }, function (on) { r.hold(on); if (!on) box.style.setProperty("--glint", 0); });
  }
  // Anything round can be turned by hand, or given a push. It has weight: it runs on and comes to rest by itself.
  function coaster(box, turn, hold) {
    var v = 0, a = 0, raf = 0, last = 0, b = null, x = 0, y = 0, t0 = 0;
    function show(by) { a += by; turn(by, v, a); }
    function stop() { v = 0; hold(false); box.classList.remove("turning"); }
    function coast(t) { raf = 0; if (!box.isConnected) return; var dt = Math.min(0.04, (t - last) / 1000 || 0.016); last = t; v *= Math.exp(-0.95 * dt); v -= (v > 0 ? 1 : -1) * Math.min(Math.abs(v), 0.3 * dt); if (Math.abs(v) < 0.09) return stop(); show(v * dt); raf = requestAnimationFrame(coast); }
    pull(box, {
      down: function () { if (raf) { cancelAnimationFrame(raf); raf = 0; v = 0; } },                       // a hand on it stops it
      start: function (e) { b = box.getBoundingClientRect(); x = e.clientX; y = e.clientY; t0 = e.timeStamp; v = 0; hold(true); box.classList.add("turning"); },
      move: function (e) {
        var dx = e.clientX - x, dy = e.clientY - y, px = x - b.left - b.width / 2, py = y - b.top - b.height / 2, R = b.width / 2, far = Math.hypot(px, py), by = far < R * 0.3 ? dx / (R * 0.7) : (px * dy - py * dx) / Math.pow(Math.max(far, R * 0.5), 2), dt = Math.max(4, e.timeStamp - t0) / 1000;
        x = e.clientX; y = e.clientY; t0 = e.timeStamp; v = clamp(v * 0.7 + by / dt * 0.3, -14, 14); show(by);
      },
      end: function (e) { if (still() || e.timeStamp - t0 > 90 || Math.abs(v) < 0.3) return stop(); last = performance.now(); raf = requestAnimationFrame(coast); }
    });
    box.addEventListener("pointerup", function () { if (!raf && box.classList.contains("turning")) stop(); });
  }

  // Hold the headline and the paper is against the light: the print goes pale and the watermark shows.
  function light(day) {
    var h = $(".td-h1", day), lead = $(".td-lead", day); if (!h || h._lit) return; h._lit = true;
    var i = make("i", "td-light"), m = make("i", "td-mark"), cut = $(".nt-cut", day), t = 0, on = false, x = 0, y = 0; lead.append(i, m);
    function put(e) { var b = lead.getBoundingClientRect(), k = h.getBoundingClientRect(); x = e.clientX; y = e.clientY; i.style.setProperty("--lx", x - b.left + "px"); i.style.setProperty("--ly", y - b.top + "px"); if (cut) { var c = cut.getBoundingClientRect(); cut.style.setProperty("--lx", x - c.left + "px"); cut.style.setProperty("--ly", y - c.top + "px"); } m.style.cssText = "left:" + (k.left - b.left) + "px;top:" + (k.top - b.top) + "px;width:" + Math.min(k.width, 560) + "px;height:" + k.height + "px"; }
    function off() { clearTimeout(t); if (!on) return; on = false; h._at = performance.now(); lead.classList.remove("lit"); }
    h.addEventListener("pointerdown", function (e) { if (e.button) return; put(e); clearTimeout(t); t = setTimeout(function () { on = true; lead.classList.add("lit"); }, 260); });
    h.addEventListener("pointermove", function (e) { if (on) put(e); else if (Math.abs(e.clientX - x) + Math.abs(e.clientY - y) > 9) clearTimeout(t); });
    ["pointerup", "pointercancel", "pointerleave"].forEach(function (n) { h.addEventListener(n, off); });
    h.addEventListener("touchmove", function (e) { if (on && e.cancelable) e.preventDefault(); }, { passive: false });
    h.addEventListener("contextmenu", function (e) { e.preventDefault(); });
    h.addEventListener("click", function (e) { if (h._at && performance.now() - h._at < 300) e.stopPropagation(); }, true);
  }

  // Run a finger along the bars or the 14 days: each one answers and says what it is. With a mouse the days swell under it.
  function along(box, sel, wave) {
    if (!box || box._along) return; box._along = true; var hot = null, gone = 0, cols = wave ? all(".fn-day", box) : null, at = null, seen = 0;
    function swell(x) { if (!cols || still()) return; var t = performance.now(); if (!at || t - seen > 400) at = cols.map(function (c) { var r = c.getBoundingClientRect(); return [r.left + r.width / 2, r.width]; }); seen = t; cols.forEach(function (c, i) { var d = x === null ? 9 : (x - at[i][0]) / at[i][1]; c.style.setProperty("--w", Math.exp(-d * d / 1.6).toFixed(3)); }); box.classList.toggle("swell", x !== null); }
    function mark(el) { if (hot === el) return; if (hot) hot.classList.remove("hot"); hot = el; if (el) el.classList.add("hot"); }
    pull(box, {
      skip: function (e) { return e.pointerType === "mouse"; }, start: function () { clearTimeout(gone); box.classList.add("read"); },
      move: function (e) { var b = box.getBoundingClientRect(), el = document.elementFromPoint(clamp(e.clientX, b.left + 2, b.right - 2), clamp(e.clientY, b.top + 4, b.bottom - 4)); el = el && el.closest(sel); swell(e.clientX); if (!el || !box.contains(el)) return; mark(el); var r = el.getBoundingClientRect(); tip(el.getAttribute("data-tip"), e.clientX, wave ? b.top + 26 : Math.min(e.clientY, r.top + 40)); },
      end: function () { gone = setTimeout(function () { mark(null); tip(null); swell(null); box.classList.remove("read"); }, 1300); }
    });
    if (wave) { box.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") swell(e.clientX); }, { passive: true }); box.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") swell(null); }); }
  }

  // Press a big number and its wheels go round once more. Press the day's gold seal and it is struck again.
  document.addEventListener("click", function (e) {
    var t = here() && e.target instanceof Element && e.target; if (!t || t.closest(".modal")) return;
    var n = t.closest("#page .eng[data-ink]"), s = t.closest(".gold-seal"); if (n && !t.closest("button, a, label")) roll(n, false);
    if (s && !still()) { s.classList.remove("strike", "again"); void s.offsetWidth; s.classList.add("strike", "again"); }
  });

  // The ticket is torn off once its post is really out.
  function tear(old, day) {
    var o = old && $(".ticket.ask", old), n = $(".ticket", day); if (!o || !n || n.matches(".ask") || still() || page.classList.contains("enter")) return;
    var r = n.getBoundingClientRect(); if (r.bottom < 0 || r.top > window.innerHeight) return;
    o.removeAttribute("id"); all("[id]", o).forEach(function (x) { x.removeAttribute("id"); }); o.setAttribute("aria-hidden", "true"); o.setAttribute("inert", ""); o.classList.add("torn"); o.style.cssText = "left:" + r.left + "px;top:" + r.top + "px;width:" + r.width + "px"; document.body.appendChild(o);
    var bye = function () { o.remove(); }; o.animate([{ transform: "none" }, { transform: "translate(3px, 8px) rotate(2.6deg)", offset: 0.28, easing: "cubic-bezier(0.5, 0, 0.9, 0.5)" }, { transform: "translate(34px, 300px) rotate(11deg)", opacity: 1, offset: 0.85 }, { transform: "translate(40px, 380px) rotate(13deg)", opacity: 0 }], { duration: 620, fill: "forwards" }).onfinish = bye; setTimeout(bye, 900);
  }

  // Tilt an Android phone and the note's sheets shift a little against each other, as they do under a mouse on a computer.
  var level = null, tilted = 0;
  if (!K.fine.matches && "DeviceOrientationEvent" in window && typeof window.DeviceOrientationEvent.requestPermission !== "function") window.addEventListener("deviceorientation", function (e) {
    if (e.gamma === null || !crop || !crop.box.isConnected || crop.box.matches(".away, .hush") || still() || performance.now() - tilted < 90) return; tilted = performance.now();
    if (!level) level = [e.gamma, e.beta]; level[0] += (e.gamma - level[0]) * 0.03; level[1] += (e.beta - level[1]) * 0.03;      // however you hold it soon counts as level
    crop.box.style.setProperty("--tx", clamp((e.gamma - level[0]) / 16, -1, 1).toFixed(2)); crop.box.style.setProperty("--ty", clamp((e.beta - level[1]) / 16, -1, 1).toFixed(2));
  }, { passive: true });

  function play(day) { dial(day); light(day); along($(".rc", day), ".rc-bar", false); along($(".fn-grid", day), ".fn-day .fn", true); }

  // ================================================================ the Overview has been drawn, or drawn again
  var opening = null, inked = false;
  window.rxtDay = function () {
    var day = $(".today", page), note = day && $("#note", day); if (!note) return;
    if (!crop || crop.box !== note) { crop = new Crop(note); var h = $(".td-h1 .eng", day); if (h && page.classList.contains("enter")) roll(h, day.classList.contains("again")); }
    if (page.classList.contains("enter") && opening !== day) { opening = day; inked = false; }      // a new visit: the posts are printed once, whenever they arrive
    var got = !!note._posts, fresh = got && !inked; if (got) inked = true;
    settle(day); crop.draw(fresh); if (before && before.day !== day) tear(before.day, day); play(day); wentOut(day); goldSeal(day); switches(day);
  };
  window.rxtDay();
  window.rxtHand = { pull: pull, coaster: coaster, roll: roll, tick: tick, stamp: stamp, buzz: buzz, tip: tip, along: along, SPRING: SPRING, SETTLE: SETTLE };   // for the other pages (look/pages.js)
  if (window.rxtPage) window.rxtPage();
})();
