// Fresh print, signed in: the showpiece of every page but the Overview (that one is in look/note.js, which also lends its hands).
// app.js and intel.js own every number, button and request. This file draws what they handed over and lets it press, turn and settle;
// each page works the same without it, and people who ask for less motion get the finished print, still.
//  1 a rosette that is alive  2 small things every page shares  3 New post: the press  4 Queue: the long sheet
//  5 Slots: the sundial  6 Genres: the giant seal  7 Music: the gold line  8 Styles: the curtains
//  9 Posts: the skyline  10 Analytics: the horizon  11 Learning: the scales
// 12 Trends: the hills  13 Runs: the roll and its drum  14 Alerts: the seal with a part missing  15 Activity: the line of the pen
// 16 Reports: the front page  17 sheets that are moved, not swapped
(function () {
  "use strict";
  var K = window.rxtDesk, H = window.rxtHand; if (!K || !H || window.rxtPage) return;
  var page = K.page, $ = K.$, all = K.all, make = K.make, inks = K.inks, clamp = K.clamp, ease = K.ease, still = K.still, TAU = Math.PI * 2;
  var SETTLE = H.SETTLE, SPRING = H.SPRING, small = K.small;
  var first = function () { return page.classList.contains("enter") && page.dataset.visit === "first"; }, entering = function () { return page.classList.contains("enter"); };
  var move = function (el, frames, o) { return el && el.animate && !still() ? el.animate(frames, o) : null; };

  // ================================================================ 1 a rosette that is alive
  // Every ring is printed on a sheet of its own. The sheets turn against each other all the time, a push of the hand turns them faster,
  // and a ring whose meaning has changed is printed again, alone, while the others stay as they are.
  // part: { id, key, sets: [lathe set...], ink: [colour name...], sec: seconds a turn (minus: the other way), gear, alpha, draw(g, R, ink, d) }
  var medals = [];
  function Medal(box, o) {
    o = o || {}; var me = this, parts = {}, S = 0, order = [], glint = make("i", "md-glint");
    this.box = box; box._medal = this; box.classList.add("medal"); medals = medals.filter(function (m) { return m.box.isConnected; }); medals.push(this);
    function print(p, cutIn, wait) {
      var out = p.out || Math.max.apply(null, (p.sets || [[0, 0, 0, 1]]).map(function (q) { return q[3] * (1 + 0.35 * q[4] || 1); })), s = S * Math.min(1.06, out + 0.012), d = Math.min(K.dpr(), (small.matches ? 1000 : 1500) / s), c = make("canvas", "md-ring"), g = c.getContext("2d"), ink = inks(box), R = S / 2 * d, i;
      c.width = c.height = Math.ceil(s * d); g.translate(c.width / 2, c.height / 2); g.lineJoin = "round";
      (p.sets || []).forEach(function (q, n) { K.lathe(g, R, q, ink[p.ink[n % p.ink.length]] || p.ink[n % p.ink.length], Math.max(0.85 * d, R / (o.fine || 420)), p.alpha || 0.95); });
      if (p.draw) p.draw(g, R, ink, d);
      if (!p.el) { p.el = make("i", "md-part"); p.el.dataset.part = p.id; p.el.style.setProperty("--gear", p.gear || 1); }
      p.el.style.width = p.el.style.height = Math.min(1.06, out + 0.012) * 100 + "%";
      if (p.sec) { c.style.setProperty("--sec", Math.abs(p.sec) + "s"); c.style.animationDirection = p.sec < 0 ? "reverse" : "normal"; c.style.animationDelay = -(performance.now() / 1000 % Math.abs(p.sec)).toFixed(2) + "s"; } else c.classList.add("stands");
      all(".md-sheet", p.el).forEach(function (old) { if (!cutIn || still()) return old.remove(); old.classList.add("lifts"); setTimeout(function () { old.remove(); }, 200); });
      var sheet = make("i", "md-sheet"); sheet.appendChild(c); p.el.appendChild(sheet);
      if (p.from !== undefined) { sheet.style.setProperty("--from", p.from + "deg"); sheet.style.setProperty("--span", p.span + "deg"); }
      if (cutIn && !still()) { sheet.classList.add("cutting"); sheet.style.animationDelay = (wait || 0) + "ms"; setTimeout(function () { sheet.classList.remove("cutting"); }, 640 + (wait || 0)); }
    }
    // list: the parts from the outside in. Only the ones whose key has changed are printed again.
    this.set = function (list, cutIn) {
      if (!S) S = box.clientWidth; var n = 0; if (!S) { me.later = [list, cutIn]; return; }
      order = list.map(function (p) { return p.id; });
      Object.keys(parts).forEach(function (id) { if (order.indexOf(id) < 0) { parts[id].el.remove(); delete parts[id]; } });
      list.forEach(function (p) { var was = parts[p.id]; if (was && was.key === p.key) return; if (was) p.el = was.el; parts[p.id] = p; print(p, cutIn, cutIn ? n++ * 70 : 0); });
      order.forEach(function (id) { if (parts[id].el.parentNode !== box) box.appendChild(parts[id].el); }); if (!glint.parentNode) box.appendChild(glint);
    };
    this.part = function (id) { return parts[id] && parts[id].el; };
    this.again = function () { S = box.clientWidth; if (me.later && S) { var l = me.later; me.later = null; return me.set(l[0], l[1]); } if (S) order.forEach(function (id) { print(parts[id], false); }); };
    this.size = function () { if (box.clientWidth !== S) me.again(); };
    if (o.turn !== false) H.coaster(box, function (by, v, a) { box.style.setProperty("--by", a.toFixed(3) + "rad"); box.style.setProperty("--glint", still() ? 0 : Math.min(1, 0.25 + Math.abs(v) / 8).toFixed(2)); }, function (on) { box.classList.toggle("taken", on); if (!on) box.style.setProperty("--glint", 0); });
    if ("IntersectionObserver" in window) new IntersectionObserver(function (l, io) { if (!box.isConnected) { io.disconnect(); return; } box.classList.toggle("away", !l[l.length - 1].isIntersecting); }).observe(box);
  }
  K.onMode.push(function () { medals.forEach(function (m) { if (m.box.isConnected) m.again(); }); });
  window.addEventListener("resize", function () { medals.forEach(function (m) { if (m.box.isConnected) m.size(); }); });
  // everything rests while the page is scrolled, so the scrolling stays light
  var rest = 0; window.addEventListener("scroll", function () { if (!medals.length) return; if (!rest) page.classList.add("hush"); clearTimeout(rest); rest = setTimeout(function () { rest = 0; page.classList.remove("hush"); }, 150); }, { passive: true });
  // the two rings of a name's own seal, large, as parts of a medal
  function sealParts(name, id, gear) { var q = K.sealOf(name), tone = ["leaf", "gold", "red", "green"]; return [{ id: id + "-out", key: name, sets: [q.outer], ink: [tone[q.a]], sec: 90, gear: gear || 1 }, { id: id + "-in", key: name, sets: [q.inner], ink: [tone[q.b]], sec: -64, gear: -1.5 * (gear || 1) }]; }
  function ring(g, R, r, ink, w, dash) { g.setLineDash(dash || []); g.strokeStyle = ink; g.lineWidth = w; g.beginPath(); g.arc(0, 0, R * r, 0, TAU); g.stroke(); g.setLineDash([]); }

  // ================================================================ 2 small things every page shares
  // A sheet's layers shift a little against each other under the mouse.
  function drift(box, k) {
    if (!box || box._drift || !K.fine.matches) return; box._drift = true; k = k || 1;
    box.addEventListener("pointermove", function (e) { if (e.pointerType !== "mouse" || still()) return; var r = box.getBoundingClientRect(); box.style.setProperty("--tx", (((e.clientX - r.left) / r.width * 2 - 1) * k).toFixed(3)); box.style.setProperty("--ty", (((e.clientY - r.top) / r.height * 2 - 1) * k).toFixed(3)); }, { passive: true });
    box.addEventListener("pointerleave", function () { box.style.setProperty("--tx", 0); box.style.setProperty("--ty", 0); });
  }
  // an ink tick, drawn afresh
  function ink(el) { if (!el || still()) return; el.classList.remove("just"); void el.offsetWidth; el.classList.add("just"); }

  // ================================================================ 3 New post: the press
  // Four counters on the rollers; the sheet under them carries one part for each. Turn a counter and only its part is printed again:
  // the slot is the outer ring (its red notch stands at that hour of the day), the format the petals, the genre the inner ring, the style the portrait.
  var pressed = null;
  var WORK = { REEL: [[12, 26, 0.6, 0.9, 0.22, 12, 0.7, 0.4], "gold"], CAROUSEL: [[14, 22, 0.58, 0.9, 0.3, 7, 0.5, 0.2], "red"], OURS: [[10, 24, 0.6, 0.9, 0.24, 5, 0.9, 1], "leaf"] };
  window.rxtPress = function () {
    var form = $("#new-form"), sn = form && $(".sn", form), box = form && $(".ms-art", form); if (!sn || !box) return;
    var now = { form: form, run: sn.dataset.run, slot: sn.dataset.slot, mid: Number(sn.dataset.mid) || 0, genre: sn.dataset.genre || "", style: sn.dataset.style || "", face: ($(".ms-face", form) || {}).dataset ? $(".ms-face", form).dataset.face || "" : "" };
    var was = pressed && pressed.form === form ? pressed : null, fresh = !was; pressed = now;
    if (!box._medal) { new Medal(box, { fine: 460 }); drift($(".mint-sheet", form)); }
    var on = now.run !== "NOTHING", w = WORK[now.run], dead = "rule";
    box._medal.set([
      { id: "slot", key: on ? now.slot + now.mid : "none", out: 1, sec: 0, gear: 1, draw: function (g, R, ink, d) {
        if (!on) { ring(g, R, 0.985, ink.rule, d, [3 * d, 5 * d]); return; }
        K.lathe(g, R, [48, 14, 0.9, 0.985, 0, 6, 0, 0], ink.green, Math.max(0.85 * d, R / 460), 0.95);
        ring(g, R, 0.9, ink.green, 1.2 * d);
        for (var h = 0; h < 24; h++) { var a = h / 24 * TAU - Math.PI / 2, r1 = R * 0.9, r2 = R * (h % 6 ? 0.877 : 0.86); g.strokeStyle = ink.text; g.globalAlpha = 0.8; g.lineWidth = (h % 6 ? 1 : 2) * d; g.beginPath(); g.moveTo(r1 * Math.cos(a), r1 * Math.sin(a)); g.lineTo(r2 * Math.cos(a), r2 * Math.sin(a)); g.stroke(); } g.globalAlpha = 1;
        if (now.mid) { var m = now.mid / 1440 * TAU - Math.PI / 2; g.save(); g.rotate(m); g.fillStyle = ink.red; g.beginPath(); g.moveTo(R * 0.86, 0); g.lineTo(R * 1.0, -R * 0.034); g.lineTo(R * 1.0, R * 0.034); g.closePath(); g.fill(); g.restore(); }
      } },
      { id: "format", key: now.run, sets: w ? [w[0]] : [[12, 10, 0.6, 0.88, 0.22, 12, 0.7, 0.4]], ink: [w ? w[1] : dead], alpha: w ? 0.95 : 0.35, sec: w ? 74 : 0, gear: -1.4 },
      { id: "genre", key: now.run + now.genre, sets: [on && now.genre ? big(K.sealOf(now.genre).outer) : [9, on ? 24 : 8, 0.4, 0.71, 0.16, 9, 1, 0]], ink: [on ? (now.run === "CAROUSEL" ? "gold" : "leaf") : dead], alpha: on ? 0.95 : 0.35, sec: on ? -52 : 0, gear: 2.1 }
    ], true);
    var turned = function (k) { return !was || was[k] !== now[k] || was.run !== now.run; };
    // the sheet takes the pressure, and the rollers run on by one step
    if (was && ["run", "slot", "genre", "style", "face"].some(function (k) { return was[k] !== now[k]; })) {
      move($(".ms-paper", form), [{ transform: "none" }, { transform: "translateY(5px) scale(0.997)", offset: 0.3 }, { transform: "none" }], { duration: 230, easing: SETTLE }); roll(form, 1);
      if (was.run !== now.run) $(".sn-word", sn).classList.add("just");
      all(".sn-fields div", sn).forEach(function (f) { if (turned(f.dataset.k)) f.classList.add("just"); });
      if (was.face !== now.face) move($(".ms-face .thumb, .ms-face .ms-seal", form), [{ clipPath: "inset(0 0 100% 0)" }, { clipPath: "inset(0)" }], { duration: 420, easing: SETTLE });
    } else if (fresh) roll(form, first() ? 5 : 2);
    if (was) all(".drum", form).forEach(function (b) { var v = ($("input:checked", b) || {}).value; if (b._v !== undefined && b._v !== v) ink($(".drum-ok", b)); b._v = v; }); else all(".drum", form).forEach(function (b) { b._v = ($("input:checked", b) || {}).value; });
    if (still() || !form._wheels) { form._wheels = true; if (window.rxtSeals) window.rxtSeals(); }
  };
  // a seal's outer ring, brought to the size of the sheet's inner ring
  function big(q) { q = q.slice(); var k = 0.71 / (q[3] * (1 + 0.35 * q[4])); q[2] = Math.max(0.36, q[2] * k); q[3] *= k; q[1] = 20; return q; }
  function roll(form, n) { all(".rollers i > b", form).forEach(function (r, i) { move(r, [{ transform: "none" }, { transform: "translateY(" + (i ? -1 : 1) * 14 * n + "px)" }], { duration: 260 + n * 70, easing: SETTLE }); }); }

  // ================================================================ 4 Queue: the long sheet
  // Fourteen days on one perforated sheet. Point at a ticket and a red thread runs to its place on the sheet.
  var lying = null;
  function queue() {
    var q = $(".queue", page); if (!q) { lying = null; return; }
    var ids = all("#q-waiting .q-row", q).map(function (r) { return r.dataset.id; }), was = lying; lying = ids;
    if (was && !entering()) ids.filter(function (id) { return was.indexOf(id) < 0; }).forEach(function (id) { var r = $('.q-row[data-id="' + id + '"]', q), c = $('[data-open="' + id + '"]', q); if (r) r.classList.add("just"); if (c) c.classList.add("just"); });      // it has really been queued: its ticket is printed, and its place on the sheet struck
    var drop = $(".q-rose", q); if (drop && !drop._medal) { new Medal(drop, { fine: 380 }).set([
      { id: "a", key: 1, sets: [[30, 16, 0.86, 0.99, 0, 6, 0, 0]], ink: ["leaf"], sec: 80 }, { id: "b", key: 1, sets: [[12, 22, 0.5, 0.86, 0.24, 12, 0.7, 0.4]], ink: ["gold"], sec: -58, gear: -1.6 }], entering()); }
    thread(q);
  }
  function thread(q) {
    if (q._thread || !K.fine.matches) return; q._thread = true; var svg = null;
    function off() { if (svg) { var s = svg; svg = null; s.classList.add("gone"); setTimeout(function () { s.remove(); }, 200); } all(".lit", q).forEach(function (c) { c.classList.remove("lit"); }); }
    function on(row) {
      off(); var c = $('.q-chip[data-open="' + row.dataset.id + '"]', q); if (!c) return; c.classList.add("lit");
      var b = q.getBoundingClientRect(), f = $(".q-stub", row).getBoundingClientRect(), t = c.getBoundingClientRect(), x0 = f.left + f.width / 2 - b.left, y0 = f.bottom - b.top - 6, x1 = t.left + t.width / 2 - b.left, y1 = t.top - b.top + 6, k = Math.max(40, Math.abs(y1 - y0) * 0.5);
      if (y1 < y0) return; svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.setAttribute("class", "q-thread"); svg.setAttribute("aria-hidden", "true"); svg.innerHTML = '<path pathLength="1" d="M' + x0 + " " + y0 + "C" + x0 + " " + (y0 + k) + " " + x1 + " " + (y1 - k) + " " + x1 + " " + y1 + '"/><circle cx="' + x1 + '" cy="' + y1 + '" r="5"/>'; q.appendChild(svg);
    }
    q.addEventListener("pointerover", function (e) { if (e.pointerType !== "mouse" || still()) return; var r = e.target.closest("#q-waiting .q-row"); if (r && r !== q._on) { q._on = r; on(r); } else if (!r && q._on) { q._on = null; off(); } });
    q.addEventListener("pointerleave", function () { q._on = null; off(); });
  }

  // ================================================================ 5 Slots: the sundial
  // Noon stands at the top. Every slot is a wedge in the ink of what it posts; a slot that is off is only outlined. The red dots are real posts.
  window.rxtSlots = function () {
    var box = $("#slots-dial", page), form = $("#slots-form", page); if (!box || !form) return; var fresh = !box._medal, m = box._medal || new Medal(box, { fine: 620, turn: false });
    var slots = all(".slot-edit", form).map(function (b) { var f = $(".sl-plate .fn", b); return { name: b.dataset.slot, a: +b.dataset.a, b: +b.dataset.b, box: b, kind: ["reel", "still", "auto"].filter(function (k) { return f && f.classList.contains(k); })[0] || "off" }; });
    var rad = function (t) { return t / 1440 * TAU + Math.PI / 2; };
    m.set([{ id: "face", key: "face", out: 1, draw: function (g, R, ink, d) {
      g.fillStyle = ink.raised; g.beginPath(); g.arc(0, 0, R, 0, TAU); g.fill(); ring(g, R, 0.997, ink.text, 2 * d); ring(g, R, 0.965, ink.text, d);
      for (var i = 0; i < 96; i++) { var a = i / 96 * TAU, big = i % 4 === 0, long = i % 12 === 0, r1 = R * 0.965, r2 = R * (long ? 0.885 : big ? 0.905 : 0.938); g.strokeStyle = ink.text; g.lineWidth = (long ? 2.4 : big ? 1.8 : 1) * d; g.beginPath(); g.moveTo(r1 * Math.cos(a), r1 * Math.sin(a)); g.lineTo(r2 * Math.cos(a), r2 * Math.sin(a)); g.stroke(); }
      g.fillStyle = ink.text; g.font = "500 " + Math.round(Math.max(13 * d, R * 0.045)) + "px 'DM Mono', monospace"; g.textAlign = "center"; g.textBaseline = "middle"; for (var h = 0; h < 24; h += 3) { var q = rad(h * 60); g.fillText((h < 10 ? "0" : "") + h, R * 0.828 * Math.cos(q), R * 0.828 * Math.sin(q)); }
    } }, { id: "band", key: "band", sets: [[18, 20, 0.44, 0.75, 0.1, 6, 1.1, 0.3]], ink: ["leaf"], alpha: 0.5, sec: 240 }].concat(slots.map(function (s) {
      return { id: "w-" + s.name, key: s.kind, out: 0.79, from: s.a / 4 + 180, span: (s.b - s.a) / 4 + 2, draw: function (g, R, ink, d) {
        var a = rad(s.a), b = rad(s.b), r1 = R * 0.392, r2 = R * 0.775, path = function (x, y) { g.beginPath(); g.arc(0, 0, r2, x, y); g.arc(0, 0, r1, y, x, true); g.closePath(); };
        if (s.kind === "off") { g.setLineDash([4 * d, 5 * d]); g.strokeStyle = ink.text; g.lineWidth = 1.3 * d; path(a, b); g.stroke(); g.setLineDash([]); return; }
        (s.kind === "auto" ? [["leaf", a, (a + b) / 2], ["gold", (a + b) / 2, b]] : [[s.kind === "reel" ? "leaf" : "gold", a, b]]).forEach(function (w) {
          g.save(); path(w[1], w[2]); g.fillStyle = ink.raised; g.fill(); g.globalAlpha = 0.34; g.fillStyle = ink[w[0]]; g.fill(); g.globalAlpha = 1; g.clip(); g.strokeStyle = ink[w[0]]; g.lineWidth = Math.max(1.5 * d, R / 175); g.beginPath();
          for (var k = 0; k < 34; k++) for (var t = w[1] - 0.02, st = (w[2] - w[1] + 0.04) / 150, n = 0; n <= 150; n++) { var q = t + n * st, r = R * (0.386 + k * 0.0121 + 0.0052 * Math.sin(q * 64 + k * 0.55)); if (n) g.lineTo(r * Math.cos(q), r * Math.sin(q)); else g.moveTo(r * Math.cos(q), r * Math.sin(q)); }
          g.stroke(); g.restore();
        });
        g.strokeStyle = ink.text; g.lineWidth = 1.4 * d; path(a, b); g.stroke();
      } };
    }), [{ id: "hub", key: "hub", out: 0.4, draw: function (g, R, ink, d) { g.fillStyle = ink.raised; g.beginPath(); g.arc(0, 0, R * 0.39, 0, TAU); g.fill(); K.lathe(g, R, [44, 16, 0.318, 0.388, 0, 6, 0, 0], ink.green, Math.max(0.9 * d, R / 620), 0.95); ring(g, R, 0.392, ink.text, 1.3 * d); ring(g, R, 0.314, ink.text, 1.3 * d); } }]), !fresh || entering());
    var n = $("#slots-count .eng", page); if (n && n._was !== n.dataset.t) { if (box._n && box._n !== n.dataset.t) H.roll(n, true); box._n = n._was = n.dataset.t; }
    if (!fresh) return;
    // point at a slot's paper and its wedge steps out of the dial; press a wedge and its paper comes to you
    var lift = function (s, on) { var el = m.part("w-" + s.name); if (el) { var q = rad((s.a + s.b) / 2); el.style.translate = on ? "calc(-50% + " + (Math.cos(q) * 13).toFixed(1) + "px) calc(-50% + " + (Math.sin(q) * 13).toFixed(1) + "px)" : ""; } s.box.classList.toggle("lit", on); };
    var hit = function (e) { var r = box.getBoundingClientRect(), x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height / 2, far = Math.hypot(x, y) / (r.width / 2), t = ((Math.atan2(y, x) - Math.PI / 2) / TAU * 1440 + 2880) % 1440; return far < 0.38 || far > 0.8 ? null : slots.filter(function (s) { return t >= s.a && t <= s.b; })[0] || null; }, hot = null;
    slots.forEach(function (s) { s.box.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") lift(s, true); }); s.box.addEventListener("pointerleave", function () { lift(s, false); }); s.box.addEventListener("focusin", function () { lift(s, true); }); s.box.addEventListener("focusout", function () { lift(s, false); }); });
    box.addEventListener("pointermove", function (e) { if (e.pointerType !== "mouse") return; var s = hit(e); if (s === hot) return; if (hot) lift(hot, false); hot = s; if (s) lift(s, true); box.style.cursor = s ? "pointer" : ""; }, { passive: true });
    box.addEventListener("pointerleave", function () { if (hot) lift(hot, false); hot = null; });
    box.addEventListener("click", function (e) { var s = hit(e); if (!s) return; s.box.scrollIntoView({ behavior: still() ? "auto" : "smooth", block: small.matches ? "center" : "nearest" }); lift(s, true); setTimeout(function () { if (hot !== s) lift(s, false); }, 900); move(s.box, [{ scale: 1 }, { scale: 1.02, offset: 0.4 }, { scale: 1 }], { duration: 280, easing: SETTLE }); });
  };

  // ================================================================ 6 Genres: the giant seal
  // The seal on the wall belongs to the genre that is open. Press a coin of the chain: it rolls up onto the wall and the wall is cut again.
  function wall(cutIn) {
    var box = $(".ge-giant", page); if (!box) return; if (!box._medal) new Medal(box, { fine: 330 });
    var name = box.dataset.seal, parts = name ? sealParts(name, "g") : [];
    if (parts[0]) { parts[0].sec = 130; parts[1].sec = -88; } box._medal.set(parts.concat([{ id: "rim", key: "rim", out: 1.05, draw: function (g, R, ink, d) { ring(g, R, 1.045, ink.text, 1.5 * d); ring(g, R, 1.025, ink.text, 0.8 * d, [2 * d, 5 * d]); } }]), cutIn);
  }
  window.rxtGenre = function (coin) {
    var box = $(".ge-giant", page), cv = $("canvas", coin); if (!box) return; wall(true);
    var say = $(".genre-item.open .ge-say", page); move(say, [{ transform: "rotateX(-70deg)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 300, easing: SETTLE });
    if (still() || !cv) return; var a = cv.getBoundingClientRect(), b = box.getBoundingClientRect(), g = make("canvas", "ge-fly"); g.width = cv.width; g.height = cv.height; g.getContext("2d").drawImage(cv, 0, 0);
    g.style.cssText = "left:" + a.left + "px;top:" + a.top + "px;width:" + a.width + "px;height:" + a.height + "px"; document.body.appendChild(g); var gone = function () { g.remove(); };
    g.animate([{ transform: "none", opacity: 1 }, { transform: "translate(" + (b.left + b.width / 2 - a.left - a.width / 2) + "px," + (b.top + b.height / 2 - a.top - a.height / 2) + "px) scale(" + b.width / a.width * 0.94 + ") rotate(-200deg)", opacity: 0.12 }], { duration: 420, easing: "cubic-bezier(0.3, 0.1, 0.3, 1)" }).onfinish = gone; setTimeout(gone, 700);
  };

  // ================================================================ 7 Music: the gold line
  // The track you play lies across the whole page. While it plays its line moves on every frame, and swells a little on every beat.
  var beatRaf = 0;
  window.rxtLead = function (id) {
    var list = $(".mu-list", page), item = list && $('.music-item[data-id="' + id + '"]', list), old = list && $(".music-item.lead", list); if (!item || item === old) return;
    var at = all(".music-item", list).map(function (x) { return [x, x.getBoundingClientRect()]; }); if (old) old.classList.remove("lead"); item.classList.add("lead"); if (window.rxtWave) window.rxtWave();
    at.forEach(function (x) { var b = x[0].getBoundingClientRect(), a = x[1]; if (x[0] === item) move(item, [{ clipPath: "inset(40% 0 40% 0)", opacity: 0 }, { clipPath: "inset(-20% 0 -20% 0)", opacity: 1 }], { duration: 380, easing: SETTLE }); else move(x[0], [{ transform: "translate(" + (a.left - b.left) + "px," + (a.top - b.top) + "px)" }, { transform: "none" }], { duration: 320, easing: SETTLE }); });
    var y = list.getBoundingClientRect().top; if (y < 60) window.scrollBy({ top: y - 80, behavior: still() ? "auto" : "smooth" });
  };
  function beat() {
    beatRaf = 0; var au = $(".music-item audio", page); if (!au || au.paused || document.hidden) { all(".music-item .wave", page).forEach(function (w) { w.style.transform = ""; }); return; }
    var item = au.closest(".music-item"), cv = $(".wave", item), bpm = Number(cv.dataset.bpm) || 0; if (window.rxtWave) window.rxtWave(cv);
    if (bpm && !still()) { var u = au.currentTime * bpm / 60 % 1; cv.style.transform = "scaleY(" + (1 + 0.075 * Math.pow(1 - u, 3)).toFixed(4) + ")"; }
    beatRaf = requestAnimationFrame(beat);
  }
  page.addEventListener("play", function () { if (!beatRaf) beatRaf = requestAnimationFrame(beat); }, true);
  // which track plays where: a ribbon from every genre to its tracks
  function ribbons() {
    var map = $(".mu-map", page); if (!map) return; var old = $("svg", map); if (old) old.remove(); var ends = $(".mu-ends", map); if (!ends || !ends.offsetWidth) return;
    var b = map.getBoundingClientRect(), k = b.width / map.offsetWidth || 1, tone = ["var(--leaf)", "var(--gold)", "var(--red)"], order = all("[data-end]", ends).map(function (e) { return e.dataset.end; }), used = {}, svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), html = "", i = 0;
    all(".music-genre-row", map).forEach(function (row, at) { all(".music-chip[data-to]", row).forEach(function (c) {
      var e = $('[data-end="' + c.dataset.to + '"]', ends); if (!e) return; var r = row.getBoundingClientRect(), t = e.getBoundingClientRect(), n = used[c.dataset.to] = (used[c.dataset.to] || 0) + 1, x0 = (r.right - b.left) / k + 4, y0 = (r.top + r.height / 2 - b.top) / k + (all(".music-chip[data-to]", row).indexOf(c) - 0.5) * 13, x1 = (t.left - b.left) / k - 7, y1 = (t.top - b.top) / k + 8 + n * 9, m = (x0 + x1) / 2, ink = tone[order.indexOf(c.dataset.to) % 3];
      for (var j = -1; j < 2; j++) html += '<path pathLength="1" style="--i:' + i + ";stroke:" + ink + '" data-r="' + at + '" data-g="' + c.dataset.to + '" d="M' + x0 + " " + (y0 + j * 3) + "C" + m + " " + (y0 + j * 3) + " " + m + " " + (y1 + j * 3) + " " + x1 + " " + (y1 + j * 3) + '"/>'; i++;
    }); });
    svg.setAttribute("aria-hidden", "true"); svg.innerHTML = html; map.appendChild(svg);
  }
  window.addEventListener("resize", ribbons);
  // point at a genre or a track and only its own ribbons stay inked; point at a mark on the rule and its track steps forward
  page.addEventListener("pointerover", function (e) {
    var map = $(".mu-map", page); if (!map || e.pointerType !== "mouse") return; var t = e.target, row = t.closest(".music-genre-row"), end = t.closest(".mu-ends li"), rows = all(".music-genre-row", map), on = row ? rows.indexOf(row) : end ? end.dataset.end : "";
    if (map._on !== on) { map._on = on; if (on === "") map.removeAttribute("data-on"); else map.dataset.on = ""; all("path", map).forEach(function (p) { p.classList.toggle("on", on !== "" && (row ? +p.dataset.r === on : p.dataset.g === on)); }); }
    var mark = t.closest(".mt-mark"); all(".music-item", page).forEach(function (x) { x.classList.toggle("near", !!mark && x.dataset.id === mark.dataset.near); });
  }, { passive: true });

  // ================================================================ 8 Styles: the curtain is drawn
  window.rxtVeil = function (card) {
    var box = $(".style-sample", card), say = $(".st-say", card); if (!box || !card.classList.contains("open")) return; if (window.rxtSeals) window.rxtSeals(); if (still()) return;
    var old = $(".st-shut", box); if (old) old.remove(); var shut = make("i", "st-shut"); shut.innerHTML = "<i></i><i></i>"; box.appendChild(shut); setTimeout(function () { shut.remove(); }, 620); say.classList.remove("just"); void say.offsetWidth; say.classList.add("just"); setTimeout(function () { say.classList.remove("just"); }, 620);
  };

  // ================================================================ 9 Posts: the skyline
  // One hill for every post, exactly as high as what it reached, oldest to newest. Filter the album and the hills move over to the posts that are left.
  // Point at a hill and its stamp lifts; point at a stamp and the mark goes to its hill. A press opens the post.
  function plate(box) { var cv = $("canvas", box), w = box.clientWidth, h = box.clientHeight, d = Math.min(2, K.dpr()); if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); } var g = cv.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h); g.lineJoin = "round"; return { g: g, w: w, h: h, d: d, cv: cv }; }
  function pin(box, x, y, drop, html, rest) { var b = $(".po-mark", box), w = box.clientWidth; b.style.translate = x.toFixed(1) + "px " + y.toFixed(1) + "px"; b.style.setProperty("--drop", Math.max(0, drop - 8).toFixed(0)); b.style.setProperty("--side", clamp((x + 40) / (w + 40), x < 130 ? 0.06 : 0.3, x > w - 140 ? 0.96 : 0.7).toFixed(2)); if (b._h !== html) { b._h = html; $("span", b).innerHTML = html; } b.classList.toggle("rest", !!rest); b.classList.add("on"); }
  var say = function (n) { return Number(n || 0).toLocaleString("en-IN"); }, plain = function (t) { return String(t || "").replace(/[<&]/g, function (c) { return c === "<" ? "&lt;" : "&amp;"; }); };
  window.rxtSky = function () {
    var box = $(".po-sky", page); if (!box || !box.rxt || !box.clientWidth) return; var me = box._sky, N = 300, i, fresh = !me; if (!me) { me = box._sky = { cur: new Array(N + 1).fill(0), hot: -1 }; wire(); }
    me.pts = box.rxt[0].slice().sort(function (a, b) { return a.at < b.at ? -1 : a.at > b.at ? 1 : 0; }); me.open = box.rxt[1]; me.hot = -1;
    var p = me.pts, n = p.length, max = Math.max.apply(null, p.map(function (x) { return x.r; }).concat(1)), to = [];
    for (i = 0; i <= N; i++) { if (!n) { to.push(0); continue; } var t = (i / N * (n + 1)) - 1, a = Math.floor(t), f = t - a, q = f * f * (3 - 2 * f), v = function (k) { return k < 0 || k >= n ? 0.05 : p[k].r / max; }; to.push(v(a) + (v(a + 1) - v(a)) * q); }
    me.max = max; me.top = p.reduce(function (m, x, k) { return x.r > (p[m] || { r: -1 }).r ? k : m; }, 0); var from = me.cur.slice(), t0 = performance.now(), D = fresh && first() ? 900 : fresh ? 380 : 420, token = me.run = {};
    $(".po-mark", box).classList.remove("on");
    (function step(now) { if (me.run !== token || !box.isConnected) return; var k = still() ? 1 : clamp((now - t0) / D, 0, 1); me.cur = to.map(function (y, j) { var o = fresh ? clamp(k * 1.7 - j / N * 0.7, 0, 1) : k; return from[j] + (y - from[j]) * ease(o); }); paint(k === 1); if (k < 1) requestAnimationFrame(step); else mark(-1); })(t0 + (still() ? D : 0));
    function paint(done) {
      var P = plate(box), g = P.g, w = P.w, h = P.h, ink = inks(box), base = h - 9, H = h - (small.matches ? 54 : 70), L = small.matches ? 13 : 19, k, j; me.w = w; me.h = h; me.base = base; me.H = H;
      for (k = L; k >= 0; k--) { var q = 1 - k / L; g.beginPath(); for (j = 0; j <= N; j++) { var y = base - me.cur[j] * H * Math.pow(q, 1.12) - 1; if (j) g.lineTo(j / N * w, y); else g.moveTo(0, y); } g.strokeStyle = k ? ink.leaf : ink.green; g.lineWidth = k ? 1.15 : 2.6; g.stroke(); }
      if (done && !still()) { var glow = $(".po-glow", box); if (glow) glow.remove(); glow = make("i", "po-glow"); var c = make("canvas", ""); c.width = P.cv.width; c.height = P.cv.height; var z = c.getContext("2d"); z.drawImage(P.cv, 0, 0); z.globalCompositeOperation = "source-in"; z.fillStyle = ink.gold; z.fillRect(0, 0, c.width, c.height); glow.appendChild(c); box.insertBefore(glow, $(".po-mark", box)); }
    }
    function mark(i) { var n = me.pts.length; if (!n) return; var rest = i < 0, k = rest ? me.top : i, p = me.pts[k], y = me.base - p.r / me.max * me.H; pin(box, (k + 1) / (n + 1) * me.w, y, me.base - y, "<b>" + say(p.r) + "</b><em>" + plain(p.t) + "</em>", rest); if (me.lit) me.lit.classList.remove("lit"); me.lit = rest ? null : $('.po-sheet .post-card[data-key="' + p.key + '"]', page); if (me.lit) me.lit.classList.add("lit"); }
    function wire() {
      var near = function (e) { var r = box.getBoundingClientRect(); return clamp(Math.round((e.clientX - r.left) / r.width * (me.pts.length + 1)) - 1, 0, me.pts.length - 1); }, go = function (e) { if (!me.pts.length) return; var k = near(e); if (k !== me.hot) { me.hot = k; mark(k); } };
      box.addEventListener("pointermove", go, { passive: true }); box.addEventListener("pointerdown", go, { passive: true }); box.addEventListener("pointerleave", function (e) { if (e.pointerType !== "mouse") return; me.hot = -1; mark(-1); });
      var touch = false; box.addEventListener("pointerup", function (e) { touch = e.pointerType !== "mouse"; }); box.addEventListener("click", function (e) { if (!me.pts.length) return; var k = near(e); if (touch && me.held !== k) { me.held = k; return; } me.open(me.pts[k].key); });
      var grid = $(".po-sheet", page); if (grid) { grid.addEventListener("pointerover", function (e) { if (e.pointerType !== "mouse") return; var c = e.target.closest(".post-card"), k = c ? me.pts.map(function (x) { return x.key; }).indexOf(c.dataset.key) : -1; if (k !== me.hot) { me.hot = k; mark(k); } }); grid.addEventListener("pointerleave", function () { me.hot = -1; mark(-1); }); }
      me.again = function () { me.run = {}; paint(true); mark(-1); };
    }
  };

  // ================================================================ 10 Analytics: the horizon
  // The account's own days, as the page has them already: a bar for the reach of each day, a red line for the followers.
  window.rxtHorizon = function () {
    var box = $(".an-horizon", page); if (!box || !box.rxt || !box.clientWidth) return; var pts = box.rxt, n = pts.length, me = box._sky; if (n < 2) { box.hidden = true; return; } box.hidden = false; if (me) { me.again(); return; } me = box._sky = {};
    var R = Math.max.apply(null, pts.map(function (p) { return p.reach || 0; }).concat(1)), fs = pts.map(function (p) { return p.followers; }).filter(function (x) { return x !== undefined && x !== null; }), lo = Math.min.apply(null, fs), hi = Math.max.apply(null, fs), t0 = performance.now(), D = first() ? 900 : 400;
    var X = function (i) { return (i + 0.5) / n * me.w; }, YF = function (p) { return me.h * 0.62 - (hi > lo ? (p.followers - lo) / (hi - lo) : 0.5) * me.h * 0.4; };
    $("small", box).innerHTML = (fs.length ? "<span><u></u>Followers " + say(fs[fs.length - 1]) + "</span>" : "") + "<span><i></i>Reach, day by day</span>";
    function paint(k) {
      var P = plate(box), g = P.g, w = P.w, h = P.h, bw = w / n * 0.72, amber = K.dark() ? "#e3bd6c" : "#7a4a08", red = K.dark() ? "#ef9576" : "#9c3f27"; me.w = w; me.h = h;
      pts.forEach(function (p, i) { var u = still() ? 1 : ease(clamp(k * 1.8 - i / n * 0.8, 0, 1)), H = (p.reach || 0) / R * h * 0.66 * u, x0 = X(i) - bw / 2; g.beginPath(); for (var x = 0; x <= bw; x += 4) { g.moveTo(x0 + x, h); g.lineTo(x0 + x, h - H); } g.strokeStyle = amber; g.globalAlpha = i === me.hot ? 0.95 : 0.5; g.lineWidth = 1.25; g.stroke(); g.globalAlpha = 1; });
      if (fs.length > 1) { g.beginPath(); var on = false, end = (still() ? 1 : ease(clamp(k * 1.25 - 0.25, 0, 1))) * (n - 1); pts.forEach(function (p, i) { if (p.followers === undefined || p.followers === null || i > end + 1) return; var x = X(i), y = YF(p); if (i > end) { var q = pts[i - 1], f = end - (i - 1); x = X(i - 1) + (x - X(i - 1)) * f; y = YF(q) + (y - YF(q)) * f; } if (on) g.lineTo(x, y); else g.moveTo(x, y); on = true; }); g.strokeStyle = red; g.lineWidth = 3.2; g.stroke(); }
    }
    function mark(i) { me.hot = i; paint(1); if (i < 0) { $(".po-mark", box).classList.remove("on"); return; } var p = pts[i], has = p.followers !== undefined && p.followers !== null, y = has ? YF(p) : me.h - p.reach / R * me.h * 0.66; pin(box, X(i), y, me.h - y, "<b>" + plain(p.day) + "</b>" + say(p.reach) + " reached" + (has ? ", " + say(p.followers) + " followers" : "")); }
    var over = function (e) { var r = box.getBoundingClientRect(), k = clamp(Math.floor((e.clientX - r.left) / r.width * n), 0, n - 1); if (k !== me.hot) mark(k); }, head = box.closest(".pl-head");
    me.hot = -1; me.again = function () { paint(1); };
    head.addEventListener("pointermove", function (e) { var r = box.getBoundingClientRect(); if (e.clientX < r.left) { if (me.hot >= 0) mark(-1); } else over(e); }, { passive: true }); head.addEventListener("pointerdown", function (e) { var r = box.getBoundingClientRect(); if (e.clientX >= r.left && e.clientY >= r.top) over(e); }, { passive: true }); head.addEventListener("pointerleave", function () { if (me.hot >= 0) mark(-1); });
    (function step(now) { if (!box.isConnected || me.hot >= 0) return; var k = still() ? 1 : clamp((now - t0) / D, 0, 1); paint(k); if (k < 1) requestAnimationFrame(step); })(t0 + (still() ? D : 0));
  };

  // ================================================================ 11 Learning: the scales
  // One coin for every Reel behind a pattern: what the bot leans into on the left pan, what it eases off on the right. They are real scales:
  // the side with more Reels behind it hangs lower, and a pan you push down swings back.
  window.rxtScales = function () {
    var box = $(".ln-scales", page); if (!box || !box.rxt || !box.clientWidth) return; if (box._sky) { box._sky.again(); return; }
    var L = box.rxt[0], R = box.rxt[1], me = box._sky = {}, sum = function (a) { return a.reduce(function (x, y) { return x + y; }, 0); }, all0 = sum(L) + sum(R), quick = !first(), shown = still() ? 1e9 : 0, th = 0, om = 0, pull = 0, raf = 0, last = 0, t0 = 0, hot = "", MAX = 0.215;
    var order = []; [L, R].forEach(function (side, s) { side.forEach(function (n, i) { for (var k = 0; k < n; k++) order.push([s, i, k]); }); }); order.sort(function (a, b) { return a[2] - b[2] || a[0] - b[0] || a[1] - b[1]; });
    var gap = quick ? 7 : Math.max(9, Math.min(46, 900 / Math.max(1, order.length))), FALL = 210;
    function count(ms) { var c = [L.map(function () { return 0; }), R.map(function () { return 0; })], air = []; order.forEach(function (o, i) { var t = (ms - i * gap) / FALL; if (t >= 1) c[o[0]][o[1]]++; else if (t > 0) air.push([o, t]); }); return { c: c, air: air }; }
    function paint(now) {
      var P = plate(box), g = P.g, w = P.cv.clientWidth, h = P.cv.clientHeight; P.cv.width = Math.round(w * P.d); P.cv.height = Math.round(h * P.d); g.setTransform(P.d, 0, 0, P.d, 0, 0); g.lineJoin = "round"; g.lineCap = "round";
      var gold = "#e3bd6c", deep = "#a8741f", light = "#f3ebd8", night = "#0a3324", cx = w / 2, py = h * 0.105, A = w * 0.345, S = h * 0.36, pw = Math.min(w * 0.155, h * 0.29), foot = h - (small.matches ? 34 : 66), i, k; me.g = { cx: cx, py: py, A: A, S: S, pw: pw, w: w };
      // the pillar and its foot
      g.strokeStyle = gold; g.lineWidth = 1.5; g.beginPath(); for (i = -4; i <= 4; i++) { g.moveTo(cx + i * 3.4, py + 8); g.lineTo(cx + i * 3.4, foot - 30); } g.stroke();
      [[0.055, 30, 9], [0.1, 20, 11], [0.155, 8, 20]].forEach(function (r) { var bw = Math.max(44, w * r[0]), y = foot - r[1]; g.fillStyle = night; g.fillRect(cx - bw, y, bw * 2, r[2]); g.beginPath(); for (k = 0; k <= r[2]; k += 3.2) { g.moveTo(cx - bw, y + k); g.lineTo(cx + bw, y + k); } g.strokeStyle = gold; g.lineWidth = 1.4; g.stroke(); });
      var state = count(shown), ends = [[cx - A * Math.cos(th), py + A * Math.sin(th)], [cx + A * Math.cos(th), py - A * Math.sin(th)]];
      // the beam: nine lines that meet at its tips
      for (i = -4; i <= 4; i++) { g.beginPath(); g.moveTo(ends[0][0], ends[0][1]); g.quadraticCurveTo(cx + Math.sin(th) * i * 3.2, py + i * 3.4, ends[1][0], ends[1][1]); g.strokeStyle = Math.abs(i) === 4 ? gold : i % 2 ? deep : gold; g.lineWidth = 1.5; g.stroke(); }
      g.beginPath(); g.arc(cx, py, 17, 0, TAU); g.fillStyle = night; g.fill(); g.strokeStyle = gold; g.lineWidth = 2; g.stroke(); g.beginPath(); g.arc(cx, py, 7, 0, TAU); g.fillStyle = gold; g.fill(); g.beginPath(); g.moveTo(cx, py - 17); g.lineTo(cx + Math.sin(-th) * 26, py - 17 - 24 * Math.cos(th)); g.strokeStyle = light; g.lineWidth = 2.4; g.stroke();
      ends.forEach(function (e, s) {
        var lag = clamp(-om * 0.05, -0.1, 0.1) * (s ? -1 : 1), bx = e[0] + Math.sin(lag) * S, by = e[1] + S * Math.cos(lag), ry = pw * 0.13, side = s ? R : L, lit = hot[0] === "lr"[s];
        g.strokeStyle = gold; g.lineWidth = 1.2; g.beginPath(); [-1, 1].forEach(function (q) { g.moveTo(e[0], e[1]); g.lineTo(bx + q * pw * 0.96, by); }); g.stroke(); g.beginPath(); g.arc(e[0], e[1], 5, 0, TAU); g.fillStyle = gold; g.fill();
        // the pan: behind, then the coins, then the bowl in front
        g.beginPath(); g.ellipse(bx, by, pw, ry, 0, 0, TAU); g.fillStyle = "rgba(4, 24, 16, 0.72)"; g.fill(); g.lineWidth = 2.2; g.strokeStyle = gold; g.stroke();
        var rows = side.length, r = Math.min(pw * 0.34, pw * 0.86 / Math.max(1, rows)), top = Math.max.apply(null, side.concat(1)), t = Math.min(r * 0.22, (S * 0.8) / top), er = r * 0.27, pal = s ? [light, "#0b4a33", "#d9cfb2"] : ["#d9ac50", "#5a3806", "#e9c56f"];
        side.forEach(function (n, j) {
          var x = bx + (j - (rows - 1) / 2) * r * 2.12, y0 = by + ry * 0.3 - (j % 2 ? r * 0.12 : 0), up = hot === "lr"[s] + j ? 5 : 0, have = state.c[s][j], q; for (q = 0; q < have; q++) coin(x + Math.sin(q * 2.3 + j) * 0.8, y0 - q * t - (q === have - 1 ? up : 0), r, er, t, pal, q === have - 1);
          state.air.forEach(function (a) { if (a[0][0] === s && a[0][1] === j) { var f = a[1] * a[1]; coin(x, y0 - a[0][2] * t - (1 - f) * h * 0.34, r, er, t, pal, true); } });
        });
        for (k = 0; k < 9; k++) { var u = k / 8, d = pw * (1 - u * 0.62), dy = by + pw * 0.3 * Math.sin(u * 1.45); g.beginPath(); g.ellipse(bx, dy, d, ry * (1 - u * 0.3), 0, 0, Math.PI); if (!k) { g.save(); g.beginPath(); g.ellipse(bx, by, pw, ry, 0, 0, Math.PI); g.bezierCurveTo(bx - pw * 0.8, by + pw * 0.34, bx + pw * 0.8, by + pw * 0.34, bx + pw, by); g.fillStyle = night; g.fill(); g.restore(); g.beginPath(); g.ellipse(bx, dy, d, ry, 0, 0, Math.PI); } g.strokeStyle = k % 2 ? deep : lit ? light : gold; g.lineWidth = k ? 1.3 : 2.4; g.stroke(); }
        g.beginPath(); g.moveTo(bx - pw * 0.38, by + pw * 0.3); g.lineTo(bx + pw * 0.38, by + pw * 0.3); g.strokeStyle = gold; g.lineWidth = 3; g.stroke();
      });
      function coin(x, y, r, er, t, c, face) { g.beginPath(); g.ellipse(x, y, r, er, 0, 0, Math.PI); g.lineTo(x - r, y - t); g.ellipse(x, y - t, r, er, 0, Math.PI, 0, true); g.closePath(); g.fillStyle = c[0]; g.fill(); g.strokeStyle = c[1]; g.lineWidth = 0.9; g.stroke(); if (t > 3) { g.beginPath(); for (var a = 1; a < 12; a++) { var q = Math.PI * a / 12, x1 = x + r * Math.cos(q), y1 = y + er * Math.sin(q); g.moveTo(x1, y1); g.lineTo(x1, y1 - t * 0.55); } g.stroke(); } if (!face) return; g.beginPath(); g.ellipse(x, y - t, r, er, 0, 0, TAU); g.fillStyle = c[2]; g.fill(); g.lineWidth = 1.2; g.stroke(); [0.78, 0.5].forEach(function (z) { g.beginPath(); g.ellipse(x, y - t, r * z, er * z, 0, 0, TAU); g.lineWidth = 0.9; g.stroke(); }); }
    }
    function loop(now) {
      raf = 0; if (!box.isConnected) return; if (!t0) t0 = now; var dt = Math.min(0.032, (now - (last || now)) / 1000 || 0.016); last = now; if (shown < 1e9) { shown = now - t0; if (shown > order.length * gap + FALL + 50) shown = 1e9; }
      var c = shown >= 1e9 ? [sum(L), sum(R)] : count(shown).c.map(sum), rest = all0 ? clamp((c[0] - c[1]) / Math.max(4, c[0] + c[1]), -1, 1) * MAX : 0;
      om += ((rest - th) * 46 - om * 3.1 + pull) * dt; th = clamp(th + om * dt, -0.33, 0.33); paint(now);
      if (shown < 1e9 || pull || Math.abs(om) > 0.002 || Math.abs(rest - th) > 0.002) raf = requestAnimationFrame(loop); else last = 0;
    }
    function go() { if (!raf && !document.hidden) { last = 0; raf = requestAnimationFrame(loop); } }
    if (still()) { th = all0 ? clamp((sum(L) - sum(R)) / Math.max(4, all0), -1, 1) * MAX : 0; paint(0); } else if (small.matches && "IntersectionObserver" in window) { paint(0); new IntersectionObserver(function (l, io) { if (l[0].isIntersecting) { io.disconnect(); go(); } }, { threshold: 0.4 }).observe(box); } else go();
    me.again = function () { paint(0); };
    // push a pan down, let it go
    var side = function (e) { var r = $("canvas", box).getBoundingClientRect(); return e.clientX - r.left < r.width / 2 ? 1 : -1; }, off = function () { if (pull) { pull = 0; box.classList.remove("held"); go(); } };
    box.addEventListener("pointerdown", function (e) { if (still()) return; pull = side(e) * 20; box.classList.add("held"); go(); }); ["pointerup", "pointercancel", "pointerleave"].forEach(function (t) { box.addEventListener(t, off); });
    [["l", ".ln-lean .calls li"], ["r", ".ln-ease .calls li"]].forEach(function (s) { all(s[1], page).forEach(function (li, i) { li.addEventListener("pointerenter", function () { hot = s[0] + i; if (still()) paint(0); else { om += s[0] === "l" ? 0.12 : -0.12; go(); } }); li.addEventListener("pointerleave", function () { hot = ""; if (still()) paint(0); else go(); }); }); });
  };
  // ================================================================ 12 Trends: the hills
  // A landscape in contour lines at sunrise. Every pattern that can be compared is one hill, and its height is its lift. Choose a kind or a stage
  // and the other hills sink into the plain. On a PC the land turns a little under the mouse. A press opens the pattern.
  window.rxtRange = function () {
    var box = $(".tr-hills", page); if (!box || !box.rxt || !box.clientWidth) return; var me = box._sky, fresh = !me; if (!me) { me = box._sky = { cur: {}, hot: "", yaw: 0, to: 0, sun: 0 }; wire(); }
    var known = me.list || []; me.list = box.rxt[0].slice().sort(function (a, b) { return b.v - a.v; }); me.open = box.rxt[1]; if (known.length) me.list.forEach(function (p) { known.forEach(function (o) { if (o.key === p.key) ["x", "d", "a", "gx", "gr"].forEach(function (f) { p[f] = o[f]; }); }); }); else me.w = 0;
    var from = {}, t0 = performance.now(), D = fresh && first() ? 1000 : fresh ? 420 : 400, token = me.run = {}; me.list.forEach(function (p) { from[p.key] = me.cur[p.key] || 0; }); unglow(); peaks();
    (function step(now) { if (me.run !== token || !box.isConnected) return; var k = still() ? 1 : clamp((now - t0) / D, 0, 1); me.list.forEach(function (p, i) { var o = fresh ? clamp(k * 1.5 - 0.5 * i / me.list.length, 0, 1) : k; me.cur[p.key] = from[p.key] + ((p.on ? 1 : 0.05) - from[p.key]) * ease(o); }); me.sun = fresh ? ease(k) : 1; paint(); if (k < 1) requestAnimationFrame(step); else { me.run = null; glow(); } })(t0 + (still() ? D : 0));

    function plan(w, h) {
      var n = me.list.length, S = small.matches, max = n ? me.list[0].v : 1, j, r; me.w = w; me.h = h; me.R = S ? 25 : 44; me.N = S ? 120 : 240; me.yH = h * (S ? 0.5 : 0.56); me.A = h * (S ? 0.3 : 0.37);
      var sx = clamp(0.66 / Math.max(5, n), 0.028, 0.1), at = S ? [0.5, 0.17, 0.83] : [0.655, 0.472, 0.885], deep = S ? [0.2, 0.42, 0.56] : [0.2, 0.42, 0.4], rest = [0.21, 0.06, 0.77, 0.34, 0.96, 0.56, 0.13];
      me.list.forEach(function (p, k) {
        p.x = k < 3 ? at[k] : k < 10 ? rest[k - 3] : 0.03 + 0.94 * ((k * 0.618) % 1); p.d = k < 3 ? deep[k] : 0.52 + 0.3 * ((k * 0.618) % 1); p.a = me.A * p.v / max; p.gx = new Float32Array(me.N + 1); p.gr = new Float32Array(me.R);
        for (j = 0; j <= me.N; j++) p.gx[j] = Math.exp(-Math.pow(Math.abs((-60 + j / me.N * (w + 120)) / w - p.x) / (sx * (k < 3 ? 1.12 : 1)), 1.75)); for (r = 0; r < me.R; r++) p.gr[r] = Math.exp(-Math.pow(Math.abs(r / (me.R - 1) - p.d) / 0.17, 1.9));
      });
    }
    function rowY(q) { return me.yH + (me.h + 6 - me.yH) * Math.pow(q, 1.28); } function slide(q) { return me.yaw * (q * 74 - 16); }
    // from the back to the front: the ground under a line covers whatever lies behind it
    function land(g, fill, line, hot) {
      var N = me.N, w = me.w, X = new Float32Array(N + 1), Y = new Float32Array(N + 1), own = new Int16Array(N + 1), up = new Float32Array(N + 1), r, j;
      for (r = 0; r < me.R; r++) {
        var q = r / (me.R - 1), y0 = rowY(q), dx = slide(q); up.fill(0); own.fill(-1);
        me.list.forEach(function (p, i) { var m = me.cur[p.key] * p.a * p.gr[r]; if (m < 0.6) return; for (var j = 0; j <= N; j++) { var y = m * p.gx[j]; if (y > up[j]) { up[j] = y; own[j] = i; } } });
        for (j = 0; j <= N; j++) { X[j] = -60 + j / N * (w + 120) + dx; Y[j] = y0 - up[j] - (3.2 * Math.sin(j * 0.055 + r * 0.42) + 2.2 * Math.sin(j * 0.13 - r * 0.3)) * (0.4 + 0.6 * q); }
        g.beginPath(); g.moveTo(X[0], me.h + 12); for (j = 0; j <= N; j++) g.lineTo(X[j], Y[j]); g.lineTo(X[N], me.h + 12); g.closePath(); fill(g, q);
        g.beginPath(); for (j = 0; j <= N; j++) if (j) g.lineTo(X[j], Y[j]); else g.moveTo(X[0], Y[0]); line(g, r, q); g.stroke();
        if (!hot) continue; var on = false; g.beginPath(); for (j = 0; j <= N; j++) if (own[j] >= 0 && me.list[own[j]].key === me.hot && up[j] > 6) { if (on) g.lineTo(X[j], Y[j]); else g.moveTo(X[j], Y[j]); on = true; } else on = false; g.strokeStyle = hot; g.lineWidth = 2.2; g.stroke();
      }
    }
    function paint() {
      if (!box.clientWidth) return; if (me.w !== box.clientWidth || me.h !== box.clientHeight) plan(box.clientWidth, box.clientHeight);
      var P = plate(box), g = P.g, w = P.w, h = P.h, ink = inks(box), dark = K.dark(), S = small.matches, i, cx = w * (S ? 0.7 : 0.775), cy = me.yH + h * 0.02 + (1 - me.sun) * h * 0.3, R = h * (S ? 0.15 : 0.2), gold = dark ? "240, 196, 110" : "160, 102, 22";
      // the sun: light around it, rays, and a disc cut in rings
      var halo = g.createRadialGradient(cx, cy, R * 0.6, cx, cy, R * 3.4); halo.addColorStop(0, dark ? "rgba(227, 168, 74, 0.5)" : "rgba(255, 247, 220, 0.95)"); halo.addColorStop(1, dark ? "rgba(227, 168, 74, 0)" : "rgba(255, 247, 220, 0)"); g.fillStyle = halo; g.fillRect(0, 0, w, h);
      var ray = g.createRadialGradient(cx, cy, R, cx, cy, R * 2.7); ray.addColorStop(0, "rgba(" + gold + ", 0.85)"); ray.addColorStop(1, "rgba(" + gold + ", 0)"); g.strokeStyle = ray; g.lineWidth = 1.3; g.beginPath(); for (i = 0; i < 97; i++) { var a = Math.PI * (1 + i / 96), z = i % 4 ? i % 2 ? 1.5 : 1.95 : 2.7; g.moveTo(cx + Math.cos(a) * R * 1.1, cy + Math.sin(a) * R * 1.1); g.lineTo(cx + Math.cos(a) * R * z, cy + Math.sin(a) * R * z); } g.stroke();
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fillStyle = dark ? "#d9993c" : "#fbf2d8"; g.fill(); g.strokeStyle = dark ? "#5a3806" : "#b0741e"; for (i = 1; i <= 15; i++) { g.beginPath(); g.arc(cx, cy, R * Math.sqrt(i / 15), 0, TAU); g.lineWidth = i === 15 ? 2 : 1; g.stroke(); }
      var far = dark ? [40, 58, 34] : [240, 227, 190], near = dark ? [15, 38, 28] : [238, 229, 207];
      land(g, function (g, q) { g.fillStyle = "rgb(" + far.map(function (v, k) { return Math.round(v + (near[k] - v) * q); }).join(",") + ")"; g.fill(); }, function (g, r) { g.strokeStyle = r % 5 ? ink.leaf : ink.green; g.lineWidth = r % 5 ? 1.15 : 2.1; }, me.hot ? ink.red : ""); place();
    }
    function unglow() { var o = $(".tr-glow", box); if (o) o.remove(); }
    function glow() {
      if (still()) return; unglow(); var e = make("i", "tr-glow"), c = make("canvas", ""), d = Math.min(1.5, K.dpr()), g = c.getContext("2d"), gold = inks(box).gold; c.width = Math.round(me.w * d); c.height = Math.round(me.h * d); g.setTransform(d, 0, 0, d, 0, 0); g.lineJoin = "round";
      land(g, function (g) { g.globalCompositeOperation = "destination-out"; g.fillStyle = "#000"; g.fill(); g.globalCompositeOperation = "source-over"; }, function (g, r) { g.strokeStyle = gold; g.lineWidth = r % 5 ? 1.5 : 2.4; }, ""); e.appendChild(c); box.insertBefore(e, $(".tr-peaks", box));
    }
    // the three highest hills that are up carry their name
    function peaks() { var tops = me.list.filter(function (p) { return p.on; }).slice(0, 3), id = tops.map(function (p) { return p.key; }).join("|"); if (me.tops && me.tops.id === id) return; me.tops = { id: id, l: tops }; $(".tr-peaks", box).innerHTML = tops.map(function (p) { return '<b class="tr-peak"><span>' + window.rxtApp.engraved(p.t) + plain(p.n) + "</span></b>"; }).join(""); }
    function spot(p) { return [p.x * me.w + slide(p.d), rowY(p.d) - p.a]; }
    function place() { all(".tr-peak", box).forEach(function (el, i) { var p = me.list.filter(function (q) { return q.key === me.tops.l[i].key; })[0], s = spot(p); el.style.translate = s[0].toFixed(1) + "px " + s[1].toFixed(1) + "px"; el.classList.toggle("hot", p.key === me.hot); }); }
    function mark(key) {
      if (key === me.hot) return; me.hot = key; if (!me.run) paint(); var b = $(".po-mark", box), p = me.list.filter(function (q) { return q.key === key; })[0], c = me.lit; if (c) c.classList.remove("lit"); me.lit = null;
      if (!p) { b.classList.remove("on"); return; } me.lit = all("#tr-list .fmt", page).filter(function (x) { return x.dataset.id === key; })[0]; if (me.lit) me.lit.classList.add("lit");
      if (me.tops.l.some(function (q) { return q.key === key; })) b.classList.remove("on"); else { var s = spot(p); pin(box, s[0], s[1], 0, "<b>" + plain(p.t) + "</b>" + plain(p.n)); }
    }
    function wire() {
      var raf = 0, near = function (e) { var r = box.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, best = null, d = 1e9; me.list.forEach(function (p) { if (!p.on) return; var s = spot(p), q = Math.abs(x - s[0]) / me.w * 3 + Math.max(0, s[1] - 90 - y) / me.h * 2 + Math.max(0, y - s[1] - p.a) / me.h * 1.6; if (q < d) { d = q; best = p.key; } }); return y < 30 || d > 0.42 ? "" : best; };
      function turn() { raf = 0; if (!box.isConnected) return; me.yaw += (me.to - me.yaw) * 0.14; if (Math.abs(me.to - me.yaw) < 0.004) me.yaw = me.to; if (!me.run) paint(); if (me.yaw !== me.to) raf = requestAnimationFrame(turn); else if (!me.to) box.classList.remove("near"); }
      function lean(v) { if (still()) return; me.to = v; if (v) box.classList.add("near"); if (!raf) raf = requestAnimationFrame(turn); }
      box.addEventListener("pointermove", function (e) { mark(near(e)); if (e.pointerType === "mouse") { var r = box.getBoundingClientRect(); lean(-((e.clientX - r.left) / r.width - 0.5) * 2); } }, { passive: true }); box.addEventListener("pointerdown", function (e) { me.was = me.hot; mark(near(e)); }, { passive: true });
      box.addEventListener("pointerleave", function (e) { if (e.pointerType !== "mouse") return; mark(""); lean(0); }); var touch = false; box.addEventListener("pointerup", function (e) { touch = e.pointerType !== "mouse"; });
      box.addEventListener("click", function (e) { var k = near(e); if (!k) return; if (touch && me.was !== k) return; me.open(k); });
      var list = $("#tr-list", page); if (list) { list.addEventListener("pointerover", function (e) { if (e.pointerType !== "mouse") return; var c = e.target.closest(".fmt"); mark(c && me.list.some(function (p) { return p.key === c.dataset.id; }) ? c.dataset.id : ""); }); list.addEventListener("pointerleave", function () { mark(""); }); }
      me.again = function () { me.run = null; paint(); if (!me.to) glow(); };
    }
  };

  // ================================================================ 13 Runs: the roll and its drum
  // The drum is only lines of light on glass. It turns by itself, faster while a run is on the press; pull it round and the paper is fed on a little.
  window.rxtRoll = function () {
    var plot = $("#press", page), cv = plot && $(".rn-drum", plot); if (!cv || cv._on) return; cv._on = true;
    var busy = !!$(".press-bar.is-now", plot), a = window.rxtRoll.a || 0, push = 0, feed = 0, raf = 0, last = 0, away = false, W = 0;
    function paint() {
      var w = cv.clientWidth, h = cv.clientHeight, d = Math.min(2, K.dpr()); if (!w) return; if (W !== w + h) { W = w + h; cv.width = Math.round(w * d); cv.height = Math.round(h * d); } var g = cv.getContext("2d"), n = small.matches ? 34 : 52, R = w / 2 - 4, ry = w * 0.085, i; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h);
      var shade = g.createLinearGradient(0, 0, w, 0); [[0, 0.62], [0.22, 0.16], [0.5, 0.06], [0.78, 0.16], [1, 0.62]].forEach(function (s) { shade.addColorStop(s[0], "rgba(6, 24, 16, " + s[1] + ")"); }); g.fillStyle = shade; g.beginPath(); g.ellipse(w / 2, ry + 3, R, ry, 0, Math.PI, 0); g.lineTo(w / 2 + R, h - ry - 3); g.ellipse(w / 2, h - ry - 3, R, ry, 0, 0, Math.PI); g.closePath(); g.fill();
      for (i = 0; i < n; i++) { var t = a + i / n * TAU, x = w / 2 + Math.cos(t) * R, z = Math.sin(t); g.beginPath(); g.moveTo(x, ry + 3 + z * ry); g.lineTo(x, h - ry - 3 + z * ry); var lit = Math.pow(Math.max(0, Math.cos(t + 1.05)), 6); g.strokeStyle = z > 0 ? "rgba(" + (lit > 0.4 ? "255, 236, 190, " : "227, 189, 108, ") + (0.72 + 0.28 * lit) + ")" : "rgba(192, 138, 54, 0.3)"; g.lineWidth = z > 0 ? 1.5 + lit * 1.1 : 1; g.stroke(); }
      [ry + 3, h - ry - 3].forEach(function (y, k) { [1, 0.9].forEach(function (q) { g.beginPath(); g.ellipse(w / 2, y, R * q, ry * q, 0, 0, k ? Math.PI : TAU); g.strokeStyle = "#e3bd6c"; g.lineWidth = q === 1 ? 2.4 : 1.1; g.stroke(); }); });
    }
    function step(t) { raf = 0; if (!cv.isConnected) return; var dt = Math.min(0.05, (t - (last || t)) / 1000 || 0.016); last = t; if (!page.classList.contains("hush")) { push *= Math.exp(-1.5 * dt); a += ((busy ? 0.75 : 0.2) + push) * dt; window.rxtRoll.a = a; var to = clamp(push * 13, -70, 70); if (Math.abs(to - feed) > 0.2 || feed) { feed += (to - feed) * Math.min(1, dt * 7); if (Math.abs(feed) < 0.3 && !to) feed = 0; plot.style.setProperty("--feed", feed.toFixed(1) + "px"); } paint(); } if (!away && !document.hidden) raf = requestAnimationFrame(step); }
    function go() { if (!raf && !still()) { last = 0; raf = requestAnimationFrame(step); } }
    paint(); if (still()) { K.onMode.push(paint); return; } go(); document.addEventListener("visibilitychange", go);
    if ("IntersectionObserver" in window) new IntersectionObserver(function (l, io) { if (!cv.isConnected) return io.disconnect(); away = !l[l.length - 1].isIntersecting; if (!away) go(); }).observe(cv);
    var x = 0, t0 = 0; H.pull(cv, { start: function (e) { x = e.clientX; t0 = e.timeStamp; cv.classList.add("turning"); }, move: function (e) { var by = e.clientX - x, dt = Math.max(4, e.timeStamp - t0) / 1000; x = e.clientX; t0 = e.timeStamp; a -= by / (cv.clientWidth / 2); push = clamp(push * 0.6 - by / (cv.clientWidth / 2) / dt * 0.4, -16, 16); go(); }, end: function () { cv.classList.remove("turning"); } });
  };

  // ================================================================ 14 Alerts: the seal with a part missing
  // One part is missing for every open alert. It is only printed once GitHub has closed the alert and the page has read that back.
  var spoiled = null;
  window.rxtSpoil = function () {
    var box = $(".al-seal", page); if (!box || !box.clientWidth) return; var m = box._medal || new Medal(box, { fine: 640 }), open = box.dataset.open ? box.dataset.open.split(",") : [], was = spoiled || open, gone = was.filter(function (n) { return open.indexOf(n) < 0; }), zones = was.concat(open.filter(function (n) { return was.indexOf(n) < 0; })), n = zones.length, span = n ? Math.min(56, 300 / n - 7) : 0; spoiled = open;
    var SETS = [[[24, 26, 0.63, 0.925, 0.1, 12, 0.9, 0.4], "gold"], [[21, 26, 0.45, 0.735, 0.13, 7, 1.1, 1.2], "leaf"], [[17, 22, 0.3, 0.505, 0.1, 9, 0.8, 2.1], "red"]];
    var mid = function (i) { return 218 + (i % 2 ? -1 : 1) * Math.ceil(i / 2) * Math.min(72, 340 / Math.max(1, n)); }, rad = function (deg) { return (deg - 90) / 180 * Math.PI; }, wedge = function (g, R, c, pad) { g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R * 0.995, rad(c - span / 2 - (pad || 0)), rad(c + span / 2 + (pad || 0))); g.closePath(); };
    var bands = function (g, R, ink, d) { SETS.forEach(function (s) { K.lathe(g, R, s[0], ink[s[1]], Math.max(0.95 * d, R / 560), 0.95); }); };
    var list = [{ id: "rim", key: 1, out: 1, sets: [[60, 16, 0.915, 0.985, 0, 6, 0, 0]], ink: ["green"], sec: 260, gear: 0.4 }, { id: "body", key: zones.join() + "|", out: 0.94, draw: function (g, R, ink, d) { g.beginPath(); g.arc(0, 0, R * 0.93, 0, TAU); g.fillStyle = ink.raised; g.globalAlpha = 0.72; g.fill(); g.globalAlpha = 1; bands(g, R, ink, d); g.globalCompositeOperation = "destination-out"; zones.forEach(function (z, i) { wedge(g, R, mid(i)); g.fill(); }); g.globalCompositeOperation = "source-over"; } }];
    zones.forEach(function (z, i) { list.push({ id: "gap" + z, key: open.indexOf(z) >= 0 || gone.indexOf(z) >= 0 ? "open" : "", out: 0.94, draw: function (g, R, ink, d) { g.strokeStyle = ink.red; g.lineWidth = 1.9 * d; g.setLineDash([7 * d, 7 * d]); [0.925, 0.735, 0.63, 0.505, 0.3].forEach(function (r) { g.beginPath(); g.arc(0, 0, R * r, rad(mid(i) - span / 2), rad(mid(i) + span / 2)); g.stroke(); }); g.setLineDash([]); g.lineWidth = 2.6 * d; [-1, 1].forEach(function (q) { var a = rad(mid(i) + q * span / 2); g.beginPath(); g.moveTo(Math.cos(a) * R * 0.27, Math.sin(a) * R * 0.27); g.lineTo(Math.cos(a) * R * 0.93, Math.sin(a) * R * 0.93); g.stroke(); }); } }); });
    var hub = { id: "hub", key: 1, out: 0.3, gear: 0.001, draw: function (g, R, ink, d) { g.fillStyle = ink.raised; g.beginPath(); g.arc(0, 0, R * 0.285, 0, TAU); g.fill(); ring(g, R, 0.285, ink.text, 1.8 * d); ring(g, R, 0.268, ink.text, d); } };
    m.set(list.concat(hub), !gone.length && entering());
    if (!gone.length) return; box.classList.add("just-fixed");
    setTimeout(function () {   // it is closed on GitHub: the part is printed where it was missing, and the day struck on it
      if (!box.isConnected) return; m.set(list.filter(function (p) { return gone.indexOf(p.id.slice(3)) < 0 || p.id.slice(0, 3) !== "gap"; }).concat(gone.map(function (z) { var i = zones.indexOf(z), c = mid(i); return { id: "fix" + z, key: 1, out: 0.94, from: (c - span / 2 - 1 + 720) % 360, span: span + 2, draw: function (g, R, ink, d) { g.save(); wedge(g, R, c, 0.4); g.clip(); g.fillStyle = ink.raised; g.globalAlpha = 0.72; g.beginPath(); g.arc(0, 0, R * 0.93, 0, TAU); g.fill(); g.globalAlpha = 1; bands(g, R, ink, d); g.restore(); } }; }), hub), true);
      var h = box.querySelector('[data-part="hub"]'); if (h) box.appendChild(h); move(box, [{ scale: 1 }, { scale: 0.985, offset: 0.25 }, { scale: 1 }], { duration: 300, easing: SETTLE }); if (H.buzz) H.buzz(18);
    }, still() ? 0 : 340);
  };

  // ================================================================ 15 Activity: the line of the pen
  // One line runs from seal to seal and down into the log. Each person's own small seal stands in the rows; a dot and its row point at each other.
  window.rxtBook = function () {
    var root = $(".activity-page", page), people = root && $("#au-people", root); if (!people) return; var seals = all(".seal", people), key = seals.map(function (c) { return c.dataset.seal; }).join("|") + K.dark();
    if (root._mini !== key && seals.length) { root._mini = key; if (window.rxtSeals) window.rxtSeals(); seals.forEach(function (c, i) { if (!c.width) { root._mini = ""; return; } var m = make("canvas", ""), g; m.width = m.height = 84; g = m.getContext("2d"); g.imageSmoothingQuality = "high"; g.drawImage(c, 0, 0, 84, 84); root.style.setProperty("--seal-" + i, "url(" + m.toDataURL() + ")"); }); pen(root, seals); }
    if (root._book) return; root._book = true; var hot = null;
    var pick = function (at) { if (hot) hot.forEach(function (x) { x.classList.remove("lit", "hot"); }); hot = at ? all('[data-at="' + at + '"], [data-spot="' + at + '"]', root) : null; if (hot) hot.forEach(function (x) { x.classList.add(x.dataset.spot ? "hot" : "lit"); }); };
    root.addEventListener("pointerover", function (e) { var x = e.target.closest("[data-at], [data-spot]"); pick(x ? x.dataset.at || x.dataset.spot : ""); });
    root.addEventListener("click", function (e) { var u = e.target.closest("[data-spot]"), li = u && $('.au-list [data-at="' + u.dataset.spot + '"]', root); if (li) { li.scrollIntoView({ block: "center", behavior: still() ? "auto" : "smooth" }); pick(u.dataset.spot); } });
  };
  function pen(root, seals) {
    var cv = $(".au-pen", root) || root.insertBefore(make("canvas", "au-pen"), root.firstChild), b = root.getBoundingClientRect(), d = Math.min(1.5, K.dpr()), w = b.width, S = small.matches, foot = $(".au-page", root).getBoundingClientRect(), h = Math.min(foot.top - b.top + 60, 2200), ink = inks(root); if (!w || h < 50) return; cv.style.height = h + "px"; cv.width = Math.round(w * d); cv.height = Math.round(h * d);
    var at = seals.map(function (c) { var r = c.getBoundingClientRect(); return { x: r.left - b.left + c.clientWidth / 2, y: r.top - b.top + c.clientHeight / 2, r: c.clientWidth / 2 }; }), P = [], g = cv.getContext("2d"), i, j;
    // it keeps clear of the names: under the first seal, up and over the second, and down the margin into the log
    at.slice(0, 6).forEach(function (s, k) { if (!k) P.push([-70, s.y + s.r * 0.2], [s.x - s.r * 0.55, s.y + s.r * 0.98], [s.x + s.r * 0.7, s.y + s.r * 1.02], [s.x + s.r * (S ? 1.7 : 2.5), s.y + s.r * (S ? 1.3 : 0.96)]); else if (k === 1) P.push([s.x - s.r * 1.24, s.y + s.r * 0.66], [s.x - s.r * 0.86, s.y - s.r * 0.8], [s.x + s.r * 0.45, s.y - s.r * 1.1], [Math.min(w - 20, s.x + s.r * 1.9), s.y - s.r * 1.02]); else P.push([s.x - s.r * 0.6, s.y + s.r * 1.04], [s.x + s.r, s.y + s.r * 1.08]); });
    P.push([w * 0.955, h * 0.36], [w * 0.985, h * 0.64], [w * 0.9, h + 30]); var N = (P.length - 1) * 26, pts = [];
    for (i = 0; i <= N; i++) { var t = i / 26, k = Math.min(P.length - 2, Math.floor(t)), f = t - k, p0 = P[Math.max(0, k - 1)], p1 = P[k], p2 = P[k + 1], p3 = P[Math.min(P.length - 1, k + 2)], cr = function (z) { return 0.5 * (2 * p1[z] + (p2[z] - p0[z]) * f + (2 * p0[z] - 5 * p1[z] + 4 * p2[z] - p3[z]) * f * f + (3 * p1[z] - p0[z] - 3 * p2[z] + p3[z]) * f * f * f); }; pts.push([cr(0), cr(1)]); }
    g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h); g.lineJoin = "round"; g.lineWidth = 1; g.strokeStyle = ink.green; g.globalAlpha = 0.6; var wide = S ? 15 : 31, L = S ? 13 : 23;
    for (j = 0; j < L; j++) { var u = j / (L - 1) * 2 - 1; g.beginPath(); for (i = 0; i <= N; i++) { var q = pts[Math.max(0, i - 1)], z = pts[Math.min(N, i + 1)], dx = z[0] - q[0], dy = z[1] - q[1], l = Math.hypot(dx, dy) || 1, o = u * wide * Math.sin(i / 26 * 1.32 + 0.6 + u * 0.35), X = pts[i][0] - dy / l * o, Y = pts[i][1] + dx / l * o; if (i) g.lineTo(X, Y); else g.moveTo(X, Y); } g.stroke(); } g.globalAlpha = 1;
  }
  var pens = 0; window.addEventListener("resize", function () { clearTimeout(pens); pens = setTimeout(function () { var r = $(".activity-page", page); if (r) { r._mini = ""; window.rxtBook(); } }, 180); }); K.onMode.push(function () { var r = $(".activity-page", page); if (r) setTimeout(function () { r._mini = ""; window.rxtBook(); }, 30); });

  // ================================================================ 16 Reports: the front page
  // The report stays as the bot wrote it. Its first figures are set large, its slots are counted out as notes, and one figure of every small table is drawn under itself.
  var opened = "";
  window.rxtFront = function (name, text) {
    var root = $(".reports-page", page), doc = root && $("#doc", root), plateBox = root && $(".rp-plate", root); if (!doc) return; var eng = window.rxtApp.engraved, i;
    var turned = opened && opened !== name, back = turned && opened > name, day = (/(\d{4})-(\d\d)-(\d\d)/.exec(name) || /Updated (\d{4})-(\d\d)-(\d\d)/.exec(text || "") || []).slice(1).map(Number), MON = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]; opened = name;
    // how many went out, and of how many planned
    var top = all(":scope > p", doc)[0], big = top && $("strong", top), m = big && /^(\d+) (posts?)$/.exec(big.textContent.trim()), posts = m ? Number(m[1]) : 0;
    if (m) { var of = /of (\d+) planned/.exec(top.textContent), plan = of ? Math.min(60, Number(of[1])) : 0; top.className = "rp-sum"; big.innerHTML = eng(m[1]); var rest = make("span", ""); rest.append(" " + m[2]); while (big.nextSibling) rest.appendChild(big.nextSibling); rest.removeAttribute("aria-hidden"); top.appendChild(rest); if (plan >= posts && plan) { var row = make("i", "rp-slots"); for (i = 0; i < plan; i++) row.appendChild(make("u", i < posts ? "" : "is-out")); top.appendChild(row); } }
    // a line that opens with a figure: the figure stands first
    var nums = m && all(":scope > ul", doc)[0], done = 0; if (nums) { all(":scope > li", nums).forEach(function (li) { var b = li.firstChild, t = b && b.nextSibling, q = t && t.nodeType === 3 && b.nodeName === "STRONG" && /^:?\s*([\d.,]+[%×]?)\s*(.*)$/.exec(t.textContent); if (!q) return; done++; var small = make("small", ""); small.removeAttribute("aria-hidden"); small.textContent = q[2] ? " " + q[2] : ""; var e = make("span", "", " " + eng(q[1])); e = e.lastChild; li.insertBefore(document.createTextNode(" "), t); li.insertBefore(e, t); t.textContent = ""; if (q[2]) li.insertBefore(small, t); }); if (done > 1) nums.className = "rp-nums"; }
    all(":scope > section", doc).forEach(function (c) { if (all("td", c).some(function (t) { return t.textContent.length > 44; })) c.classList.add("wide"); });   // long words get the whole sheet
    // one column of every small table, drawn as well
    all("table", doc).forEach(function (t) { if (!t.rows[0] || t.rows[0].cells.length > 6) return; var heads = [].map.call(t.rows[0].cells, function (c) { return c.textContent.toLowerCase(); }), of = function (r, c) { var x = r.cells[c]; return x ? parseFloat(x.textContent.replace(/,/g, "")) : NaN; }, rows = [].slice.call(t.rows, 1), c = heads.findIndex(function (h) { return /reach|views/.test(h); }); if (c < 1) c = heads.findIndex(function (h, k) { return k && rows.length && rows.every(function (r) { return !isNaN(of(r, k)); }); }); if (c < 1 || rows.length < 2) return; var top = Math.max.apply(null, rows.map(function (r) { return of(r, c) || 0; })); if (!(top > 0)) return; rows.forEach(function (r) { var v = of(r, c); if (isNaN(v) || v < 0) return; r.cells[c].classList.add("rp-cell"); var b = make("i", ""); b.style.setProperty("--v", (v / top).toFixed(3)); r.cells[c].appendChild(b); }); });
    // the seal: a petal for every post of the week and seven inside; for the other reports, the day it was written
    var seal = $(".rp-seal", plateBox), med = seal._medal || new Medal(seal, { fine: 470 }), lobes = posts ? clamp(posts, 4, 40) : day.length ? Math.max(5, day[2]) : 12, inner = /^weekly/.test(name) ? 7 : day.length ? 12 : 9;
    med.set([{ id: "rim", key: 1, out: 1, sets: [[24, 9, 0.93, 0.985, 0, 6, 0, 0]], ink: ["text"], sec: 210, alpha: 0.85 }, { id: "petals", key: "p" + lobes, sets: [[lobes, 22, 0.6, 0.91, 0.2, lobes, 0.7, 0.4]], ink: ["gold"], sec: -96, gear: -1.3 }, { id: "days", key: "d" + inner, sets: [[inner, 26, 0.36, 0.68, 0.26, inner, 0.9, 1]], ink: ["leaf"], sec: 70, gear: 1.8 }, { id: "hub", key: 1, out: 0.36, gear: 0.001, draw: function (g, R, ink, d) { g.fillStyle = "#0f4c36"; g.beginPath(); g.arc(0, 0, R * 0.345, 0, TAU); g.fill(); ring(g, R, 0.345, ink.text, 1.4 * d); } }], turned || entering());
    $(".rp-core", plateBox).innerHTML = posts ? eng(posts) + (posts === 1 ? "post" : "posts") : day.length ? eng(day[2]) + MON[day[1] - 1] : "";
    var old = $(".pmark", plateBox); if (old) old.remove(); if (day.length) { var st = make("span", "pmark rp-date", "<b>" + day[2] + "</b>" + MON[day[1] - 1]); plateBox.appendChild(st); move(st, [{ opacity: 0, scale: 1.5 }, { opacity: 1, scale: 0.94, offset: 0.7 }, { opacity: 1, scale: 1 }], { duration: 240, delay: 380, easing: "cubic-bezier(0.5, 0, 0.7, 0.4)", fill: "backwards" }); }
    root.classList.toggle("turned", !!turned); if (turned) move(doc, [{ opacity: 0, translate: (back ? -34 : 34) + "px 0" }, { opacity: 1, translate: "0 0" }], { duration: 280, easing: SETTLE });
  };

  // ================================================================ 17 sheets that are moved, not swapped
  // A filter used to change a whole list in one blink. Now what stays is slid to its new place, and only what is new is laid down.
  var LISTS = [["#grid", ".post-card", "key"], ["#tr-list", ".fmt", "id"], ["#audit", ".au-list li", "at"], ["#run-list", ".run", "run"], ["#ln-beliefs", ".rng-row", ""], ["#ai-groups", ".rng-row", ""]];
  function sheets() {
    LISTS.forEach(function (q) {
      var box = $(q[0], page); if (!box || box._sheets || !("MutationObserver" in window)) return; var was = null;
      var name = function (el) { return q[2] ? el.dataset[q[2]] : ($(".lbl", el) || el).textContent; };
      function where() { var b = box.getBoundingClientRect(), m = {}; all(q[1], box).slice(0, 160).forEach(function (el) { var r = el.getBoundingClientRect(), bar = $(".rng-bar", el), z = bar && bar.getBoundingClientRect(); m[name(el)] = { el: el, x: r.left - b.left, y: r.top - b.top, top: r.top, w: r.width, bar: bar, bx: z ? z.left - b.left : 0, bw: z ? z.width : 0 }; }); return m; }
      box._sheets = new MutationObserver(function () {
        if (!box.isConnected) return; if (still() || entering()) { was = where(); return; } var now = where(), high = window.innerHeight, n = 0;
        if (was) Object.keys(now).forEach(function (k) {
          var a = was[k], b = now[k]; if (a && a.el === b.el || b.top > high + 120 || b.top < -500) return;
          if (!a) { move(b.el, [{ opacity: 0, translate: "0 -10px" }, { opacity: 1, translate: "0 0" }], { duration: 190, delay: Math.min(8, n++) * 14, easing: SETTLE, fill: "backwards" }); return; }
          var dx = clamp(a.x - b.x, -900, 900), dy = clamp(a.y - b.y, -700, 700); if (Math.abs(dx) + Math.abs(dy) > 2) move(b.el, [{ translate: dx + "px " + dy + "px" }, { translate: "0 0" }], { duration: 270, easing: SETTLE });
          if (a.bar && b.bar && b.bw > 1) { b.bar.style.animation = "none"; move(b.bar, [{ transform: "translateX(" + (a.bx - b.bx) + "px) scaleX(" + Math.max(0.02, a.bw / b.bw).toFixed(3) + ")", transformOrigin: "0 50%" }, { transform: "none", transformOrigin: "0 50%" }], { duration: 300, easing: SETTLE }); }
        });
        was = now;
      });
      was = where(); box._sheets.observe(box, { childList: true, subtree: q[0] !== "#grid" && q[0] !== "#run-list" });
    });
  }

  // the big drawings are printed again when the light changes or the window does
  var redo = 0, again = function () { clearTimeout(redo); redo = setTimeout(function () { [".po-sky", ".an-horizon", ".ln-scales", ".tr-hills"].forEach(function (q) { var b = $(q, page); if (b && b._sky && b._sky.again) b._sky.again(); }); }, 60); };
  K.onMode.push(again); window.addEventListener("resize", again);

  // ================================================================ a page has been drawn, or drawn again
  window.rxtPage = function () {
    if (!document.body.classList.contains("app")) return;
    window.rxtPress(); queue(); window.rxtSlots(); wall(entering()); ribbons(); [window.rxtSky, window.rxtHorizon, window.rxtScales, window.rxtRange].forEach(function (f, i) { var b = $([".po-sky", ".an-horizon", ".ln-scales", ".tr-hills"][i], page); if (b && !b._sky) f(); }); sheets(); window.rxtRoll(); if ($(".al-seal", page) && !$(".al-seal", page)._medal) window.rxtSpoil(); window.rxtBook(); var paper = $(".reports-page #doc", page); if (paper && paper.rxt && !$(".rp-seal", page)._medal) window.rxtFront(paper.rxt[0], paper.rxt[1]);
  };
  window.rxtPage();
})();
