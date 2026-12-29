// Fresh print, signed in: the showpiece of every page but the Overview (that one is in look/note.js, which also lends its hands).
// app.js and intel.js own every number, button and request. This file draws what they handed over and lets it press, turn and settle;
// each page works the same without it, and people who ask for less motion get the finished print, still.
//  1 a rosette that is alive  2 small things every page shares  3 New post: the press  4 Queue: the long sheet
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

  // ================================================================ a page has been drawn, or drawn again
  window.rxtPage = function () {
    if (!document.body.classList.contains("app")) return;
    window.rxtPress(); queue();
  };
  window.rxtPage();
})();
