// Fresh print, signed in: the showpiece of every page but the Overview (that one is in look/note.js, which also lends its hands).
// app.js and intel.js own every number, button and request. This file draws what they handed over and lets it press, turn and settle;
// each page works the same without it, and people who ask for less motion get the finished print, still.
//  1 a rosette that is alive  2 small things every page shares  3 New post: the press  4 Queue: the long sheet
//  5 Slots: the sundial  6 Genres: the giant seal  7 Music: the gold line  8 Styles: the curtains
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

  // ================================================================ a page has been drawn, or drawn again
  window.rxtPage = function () {
    if (!document.body.classList.contains("app")) return;
    window.rxtPress(); queue(); window.rxtSlots(); wall(entering()); ribbons();
  };
  window.rxtPage();
})();
