// Fresh print, signed in: "Your note" and what moves on the Overview. Fetched by look/desk.js once someone is at the desk.
// app.js owns every number, button and request. This file draws what it was handed and lets things press, turn and settle;
// the page works the same without it, and people who ask for less motion get the finished print, still.
//  1 the note: a petal for every post made  2 the crop on the Overview  3 the whole note  4 numbers that turn into place
//  5 presses, stamps and switches  6 a picture opens into its page and folds back  7 panels settle as you reach them
(function () {
  "use strict";
  var K = window.rxtDesk; if (!K || window.rxtDay) return;
  var page = K.page, $ = K.$, all = K.all, make = K.make, inks = K.inks, clamp = K.clamp, ease = K.ease, still = K.still, TAU = Math.PI * 2, DAY = 864e5;
  var SPRING = "cubic-bezier(0.2, 1.36, 0.4, 1)", SETTLE = "cubic-bezier(0.16, 0.84, 0.3, 1)";   // the two ways things come to rest here
  var buzz = function (ms) { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* not on this phone */ } };

  // ================================================================ 1 the note
  // One turn is the days from the first post to the last (at least 28), and each slot has its own ring, the first of the day innermost.
  // Posts of one slot on one day share that day's room, so every post keeps a petal of its own. Extra posts sit on the red rim.
  function layout(posts, slots, inner) {
    if (!posts.length) return { petals: [], rings: rings(slots, inner), turn: 28, first: null };
    var first = Date.parse(posts[0].day), last = Date.parse(posts[posts.length - 1].day), turn = Math.max(28, Math.round((last - first) / DAY) + 1), R = rings(slots, inner), rooms = {};
    posts.forEach(function (p) { var r = slots.indexOf(p.slot), k = p.day + "|" + r; (rooms[k] = rooms[k] || []).push(p); });
    var petals = posts.map(function (p, i) {
      var r = slots.indexOf(p.slot), room = rooms[p.day + "|" + r], at = room.indexOf(p), n = room.length, ring = r < 0 ? R.rim : R.of[r], d = Math.round((Date.parse(p.day) - first) / DAY);
      return { i: i, p: p, mid: ring.mid, amp: ring.amp * (p.reel || r < 0 ? 1 : 0.92), a: -Math.PI / 2 + (d + (at + 0.5) / n) / turn * TAU, half: Math.PI / turn / n * 1.1, ink: r < 0 ? "red" : p.reel ? "green" : "gold", lines: n > 2 || r < 0 ? 9 : p.reel ? 13 : 12, waves: n > 2 ? 1 : r < 0 || p.reel || n > 1 ? 2 : 3 };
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
  function frame(g, L, R, d, ink, words) {
    var i, a, wide = Math.max(0.75 * d, R / 620);
    g.lineWidth = wide; g.strokeStyle = ink.leaf;
    L.rings.of.forEach(function (r) { g.globalAlpha = 0.95; [-2.6, 0, 2.6].forEach(function (o) { g.beginPath(); g.arc(0, 0, R * r.mid + o * d, 0, TAU); g.stroke(); }); });
    g.strokeStyle = ink.red; g.globalAlpha = 0.9; [-1.4, 1.4].forEach(function (o) { g.beginPath(); g.arc(0, 0, R * L.rings.rim.mid + o * d, 0, TAU); g.stroke(); });
    g.strokeStyle = ink.text; g.globalAlpha = 0.7; g.beginPath(); g.arc(0, 0, R * 1.006, 0, TAU); g.stroke();
    var mon = L.first === null ? 1 : (8 - new Date(L.first).getUTCDay()) % 7;   // the first Monday of the turn
    for (i = 0; i < L.turn; i++) { a = -Math.PI / 2 + i / L.turn * TAU; var big = i % 7 === mon % 7, r1 = R * 1.01, r2 = R * (big ? 1.034 : 1.02); g.lineWidth = (big ? 1.5 : 1) * d; g.beginPath(); g.moveTo(r1 * Math.cos(a), r1 * Math.sin(a)); g.lineTo(r2 * Math.cos(a), r2 * Math.sin(a)); g.stroke(); }
    if (words) {
      var size = Math.max(5.4 * d, R * 0.0165), r = R * 1.044; g.font = "500 " + size + "px 'DM Mono', monospace"; g.fillStyle = ink.text; g.globalAlpha = 0.66; g.textAlign = "center";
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
    cv.width = Math.round(W * d); cv.height = Math.round(H * d);
    var R = box.r * d, cx = box.x * d, cy = box.y * d, L = layout(posts, slots, o.inner), ink = inks(cv.parentElement), seen = L.petals.filter(function (q) { var x = cx + R * q.mid * Math.cos(q.a), y = cy + R * q.mid * Math.sin(q.a), m = R * (q.amp + q.half); return x > -m && x < cv.width + m && y > -m && y < cv.height + m; }), at = 0, raf = 0, t0 = 0, cuts = {};
    this.d = d; this.R = R; this.cx = cx; this.cy = cy; this.seen = seen; this.petals = L.petals; this.ink = ink; this.done = false;
    this.path = function (q) { return cuts[q.i] || (cuts[q.i] = petal(q, R)); };
    g.setTransform(1, 0, 0, 1, cx, cy); g.lineJoin = "round"; frame(g, L, R, d, ink, o.words ? microprint(posts) : "");
    function some(n) { g.globalAlpha = 0.94; for (; n > 0 && at < seen.length; n--, at++) strokePetal(g, seen[at], me.path(seen[at]), ink, d, R); g.globalAlpha = 1; if (at >= seen.length && !me.done) { me.done = true; if (o.then) o.then(me); } }
    this.finish = function () { cancelAnimationFrame(raf); some(1e4); };
    if (!o.ms || still()) some(1e4);
    else raf = requestAnimationFrame(function run(t) { if (!t0) t0 = t; if (!cv.isConnected) return; var want = Math.ceil(ease((t - t0) / o.ms) * seen.length), stop = performance.now() + 9; while (at < want && performance.now() < stop) some(1); if (at < seen.length) raf = requestAnimationFrame(run); else some(0); });
    // which petal is under a point (in css pixels)
    this.hit = function (x, y) {
      var px = x * d - cx, py = y * d - cy, r = Math.sqrt(px * px + py * py) / R, a = Math.atan2(py, px), best = null, near = 1.15;
      L.petals.forEach(function (q) { var da = Math.abs(((a - q.a) % TAU + TAU + Math.PI) % TAU - Math.PI) / Math.max(q.half, 0.018), dr = Math.abs(r - q.mid) / Math.max(q.amp, 0.03), k = Math.max(da, dr * 0.94); if (k < near) { near = k; best = q; } });
      return best;
    };
  }

  // ================================================================ 2 the crop on the Overview
  // Three sheets: the plate everyone gets turns very slowly underneath, the petals lie still on it, and a light walks through them
  // one post at a time. Point at a petal and it says which post it is; press it and the whole note opens there.
  var kept = null;                                             // the sheets of the last drawing: a redrawn page gets them back as they were
  function Crop(box) {
    var nt = $(".nt", box), rose = $(".rose", box), tag = $(".nt-tag", box), slots = (box.dataset.slots || "").split(",").filter(Boolean), posts = box._posts || null, me = this, W = 0, H = 0, face = null, glow = null, g = null, raf = 0, seenNow = true, head = 0, last = 0, hot = null, base = null, was = null;
    function geometry() { W = box.clientWidth; H = box.clientHeight; var s = rose.offsetWidth; return { w: W + 24, h: H + 24, x: rose.offsetLeft + 12, y: rose.offsetTop + 12, r: s / 2 / 0.545 }; }
    this.draw = function (fresh) {
      var q = geometry(); if (!W || !q.r) return;
      posts = box._posts || null;
      var key = [W, H, Math.round(q.r), K.dark(), posts ? posts.length + (posts.length ? posts[posts.length - 1].topic : "") : "none"].join("|");
      if (kept && kept.key === key) { if (kept.nt !== nt) { nt.append(kept.base, kept.face, kept.glow); kept.nt = nt; } face = kept.print; base = kept.base; glow = kept.glow; g = glow.getContext("2d"); turnOn(); return; }
      var bare = !kept || !kept.base || kept.size !== [Math.round(q.r), K.dark()].join();
      if (bare) base = plate(q); else base = kept.base;
      var cv = document.createElement("canvas"); cv.className = "nt-face"; glow = document.createElement("canvas"); glow.className = "nt-glow"; g = null;
      nt.textContent = ""; nt.append(base, cv, glow);
      var ms = fresh && posts && !still() ? (box.closest(".first") ? 1150 : 420) : 0;
      face = new Printer(cv, q, posts || [], slots, { inner: 0.34, words: !!(posts && posts.length), ms: ms, then: function (p) { if (ms && p.seen.length) head = p.seen.length - 1; } });
      var gd = Math.min(2, face.d); glow.width = Math.round(q.w * gd); glow.height = Math.round(q.h * gd); g = glow.getContext("2d");
      kept = { key: key, nt: nt, base: base, face: cv, glow: glow, print: face, size: [Math.round(q.r), K.dark()].join() };
      turnOn();
    };
    // the plate everyone gets, pale, on a sheet of its own that turns once in four minutes
    function plate(q) {
      var c = document.createElement("canvas"), s = q.r * 1.94, d = Math.min(K.small.matches ? 1.6 : 2, window.devicePixelRatio || 1); if (s * d > 1900) d = 1900 / s; c.className = "nt-base"; c.width = c.height = Math.round(s * d); c.style.cssText = "width:" + s + "px;height:" + s + "px;left:" + (q.x - s / 2) + "px;top:" + (q.y - s / 2) + "px";
      var k = c.getContext("2d"), ink = inks(nt), R = c.width / 2; k.translate(R, R); k.lineJoin = "round";
      K.lathe(k, R, [36, 16, 0.86, 0.995, 0, 6, 0, 0], ink.leaf, Math.max(0.8 * d, R / 640), 0.5); K.lathe(k, R, [12, 26, 0.55, 0.94, 0.2, 12, 0.8, 0.4], ink.leaf, Math.max(0.8 * d, R / 640), 0.42);
      return c;
    }
    function clear() { if (g && was) g.clearRect(was[0], was[1], was[2], was[3]); was = null; }
    function mark(q, alpha) {
      var s = glow.width / (face.d * (box.clientWidth + 24)), m = face.R * (q.amp + q.half * q.mid) + 6, x = face.cx + face.R * q.mid * Math.cos(q.a), y = face.cy + face.R * q.mid * Math.sin(q.a), b = [(x - m) * s, (y - m) * s, 2 * m * s, 2 * m * s];
      g.save(); g.setTransform(s, 0, 0, s, face.cx * s, face.cy * s); g.globalAlpha = alpha; strokePetal(g, q, face.path(q), face.ink, face.d, face.R, true); g.restore();
      if (!was) was = b; else { var x2 = Math.max(was[0] + was[2], b[0] + b[2]), y2 = Math.max(was[1] + was[3], b[1] + b[3]); was[0] = Math.min(was[0], b[0]); was[1] = Math.min(was[1], b[1]); was[2] = x2 - was[0]; was[3] = y2 - was[1]; }
    }
    function step(t) {
      raf = 0; if (!box.isConnected || !face || !g) return;
      var dt = Math.min(0.1, (t - last) / 1000 || 0);
      if (t - last > (K.small.matches ? 30 : 14)) {
        last = t; clear();
        if (hot) { mark(hot, 1); mark(hot, 1); }
        else if (face.done && face.seen.length > 6) { head = (head + dt * 4.2) % face.seen.length; for (var k = 0; k < 6; k++) { var i = Math.floor(head) - k, f = head - Math.floor(head), a = k === 0 ? f : 1 - (k - 1 + f) / 5; mark(face.seen[(i + face.seen.length) % face.seen.length], 0.72 * a * a); } }
      }
      if (seenNow && !document.hidden && !still()) raf = requestAnimationFrame(step);
    }
    function turnOn() { nt.classList.toggle("still", !seenNow); if (base) base.style.animationDelay = -(performance.now() / 1000 % 240).toFixed(2) + "s"; if (!raf && seenNow && !still()) raf = requestAnimationFrame(step); }
    this.wake = turnOn;
    if ("IntersectionObserver" in window) new IntersectionObserver(function (l, io) { if (!box.isConnected) { io.disconnect(); return; } seenNow = l[l.length - 1].isIntersecting; nt.classList.toggle("still", !seenNow); if (seenNow) turnOn(); }).observe(box);
    var at = function (e) { var r = box.getBoundingClientRect(); return face && face.hit(e.clientX - r.left + 12, e.clientY - r.top + 12); }, onNote = function (e) { return !(e.target instanceof Element) || !e.target.closest(".rose, .nt-tag"); };
    var label = null;
    function peek(q) {
      if (q === hot) return; hot = q; box.classList.toggle("on-petal", !!q);
      var b = $("b", tag), s = $("span", tag);
      if (q) { if (!label) label = [b.textContent, s.textContent]; b.textContent = new Date(q.p.day + "T06:30:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }) + ", " + (slots.indexOf(q.p.slot) < 0 ? "extra" : q.p.slot); s.textContent = q.p.topic; }
      else if (label) { b.textContent = label[0]; s.textContent = label[1]; label = null; }
      if (still() && g && face) { clear(); if (q) mark(q, 1); }
    }
    box.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse") return;
      peek(onNote(e) ? at(e) : null);
      if (still()) return;
      var r = box.getBoundingClientRect(); box.style.setProperty("--tx", ((e.clientX - r.left) / r.width * 2 - 1).toFixed(3)); box.style.setProperty("--ty", ((e.clientY - r.top) / r.height * 2 - 1).toFixed(3));
    }, { passive: true });
    box.addEventListener("pointerleave", function () { peek(null); box.style.setProperty("--tx", 0); box.style.setProperty("--ty", 0); });
    box.addEventListener("click", function (e) { if (!onNote(e) || !box._open || !posts || !posts.length) return; var q = at(e); if (q) box._open(q.i); });
    this.box = box;
  }
  var crop = null, cropW = 0;
  K.onMode.push(function () { kept = null; if (crop && crop.box.isConnected) crop.draw(false); });
  window.addEventListener("resize", function () { if (crop && crop.box.isConnected) { clearTimeout(cropW); cropW = setTimeout(function () { crop.draw(false); }, 120); } });
  document.addEventListener("visibilitychange", function () { if (!document.hidden && crop && crop.box.isConnected) crop.wake(); });

  // ================================================================ 3 the whole note, in its own box
  window.rxtWhole = function (box, posts, at, pick) {
    var cv = $(".wn-note", box), over = make("canvas", "wn-over"), slots = box.dataset.slots.split(",").filter(Boolean), g, art, now = at, held = false; cv.after(over);
    function draw(ms) { var s = box.clientWidth; if (!s) return; art = new Printer(cv, { w: s, h: s, x: s / 2, y: s / 2, r: s / 2 / 1.075 }, posts, slots, { inner: 0, words: true, ms: ms, then: function () { light(); } }); over.width = cv.width; over.height = cv.height; g = over.getContext("2d"); }
    function light() { if (!g || !art.petals[now]) return; g.clearRect(0, 0, over.width, over.height); var q = art.petals[now]; g.save(); g.translate(art.cx, art.cy); g.beginPath(); var r1 = art.R * 0.31, r2 = art.R * 1.0; g.moveTo(r1 * Math.cos(q.a), r1 * Math.sin(q.a)); g.lineTo(r2 * Math.cos(q.a), r2 * Math.sin(q.a)); g.strokeStyle = art.ink.red; g.lineWidth = 1.4 * art.d; g.stroke(); strokePetal(g, q, art.path(q), art.ink, art.d, art.R, true); strokePetal(g, q, art.path(q), art.ink, art.d, art.R, true); g.restore(); }
    var go = function (i) { if (i === now) return; now = i; light(); }, read = function (e) { var r = box.getBoundingClientRect(), q = art && art.hit(e.clientX - r.left, e.clientY - r.top); if (q && q.i !== now) { go(q.i); pick(q.i); } };
    box.addEventListener("pointerdown", function (e) { held = true; read(e); }); window.addEventListener("pointerup", function up() { if (!box.isConnected) window.removeEventListener("pointerup", up); held = false; });
    box.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse" || held) read(e); });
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
    var end = function () { over.remove(); el.classList.remove("rolling"); }; Promise.all(runs).then(end); setTimeout(end, 1600);
  }
  new MutationObserver(function (l) { l.forEach(function (m) { if (m.target.id === "followers" && m.oldValue && m.oldValue !== m.target.dataset.t) roll(m.target, true); }); }).observe(page, { subtree: true, attributes: true, attributeFilter: ["data-t"], attributeOldValue: true });

  // ================================================================ 5 presses, stamps and switches
  var here = function () { return document.body.dataset.route === "overview"; };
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
    var b = here() && e.target instanceof Element && e.target.closest("[data-key], #draft-view, #note-open, .plate, #draft-posted, #mode button, #xpost button"); from = null; if (!b || modal.contains(b)) return;
    var pic = b.id === "draft-view" ? $(".tk-pic") : b.matches(".plate") ? $(".rose", b) : b.matches("#note-open") ? $(".rose") : $(".thumb", b) || b; if (pic) from = { el: pic, t: performance.now() };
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

  // ================================================================ 7 panels settle as you reach them, once
  function settle(day) {
    if (still() || !day.classList.contains("first") || day._settling || !("IntersectionObserver" in window)) return; day._settling = true;
    var parts = all(":scope > :not(.td-lead)", day), io = new IntersectionObserver(function (l) { l.forEach(function (e) { if (!e.isIntersecting) return; io.unobserve(e.target); e.target.classList.remove("wait"); all(".eng[data-ink]", e.target).forEach(function (n) { roll(n); }); }); }, { rootMargin: "0px 0px -8% 0px" });
    parts.forEach(function (p) { p.classList.add("wait"); io.observe(p); });
    setTimeout(function () { parts.forEach(function (p) { if (p.getBoundingClientRect().top < window.innerHeight) p.classList.remove("wait"); }); }, 1200);   // never leave a panel waiting
  }

  // ================================================================ the Overview has been drawn, or drawn again
  window.rxtDay = function () {
    var day = $(".today", page), note = day && $("#note", day); if (!note) return;
    if (!crop || crop.box !== note) { crop = new Crop(note); var h = $(".td-h1 .eng", day); if (h && page.classList.contains("enter")) roll(h, day.classList.contains("again")); }
    var got = !!note._posts, fresh = page.classList.contains("enter") && got && !note._inked; if (got) note._inked = true;
    crop.draw(fresh); wentOut(day); goldSeal(day); switches(day); settle(day);
  };
  window.rxtDay();
})();
