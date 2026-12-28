/* stone-feel.js: the small set of tools that make things feel right under a hand, shared by the landing page (stone.js)
   and the signed-in pages (stone-desk.js): springs that never overshoot, one way to drag, a light tick on phones, and
   sound, which stays off until somebody turns it on with the button in the header. */
(function () {
  "use strict";
  var doc = document, reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), ac = null, loud = false;
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var still = function () { return reduce.matches; }, clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; }, lerp = function (a, b, k) { return a + (b - a) * k; };
  /* s = [value, speed]; moves toward `to` and arrives without a bounce */
  function ease(s, to, stiff, dt) { var c = 2 * Math.sqrt(stiff), n = Math.max(1, Math.ceil(dt / .009)), h = dt / n; for (var i = 0; i < n; i++) { s[1] += ((to - s[0]) * stiff - s[1] * c) * h; s[0] += s[1] * h; } return s[0]; }
  function buzz(ms) { if (!fine && navigator.vibrate && !still()) { try { navigator.vibrate(ms); } catch (e) {} } }
  function audio() { if (!loud) return null; if (!ac) { var A = window.AudioContext || window.webkitAudioContext; if (!A) return null; ac = new A(); } if (ac.state === "suspended") ac.resume(); return ac; }
  function tick(level) {
    var a = audio(); if (!a) return;
    var o = a.createOscillator(), g = a.createGain(), t = a.currentTime; o.type = "triangle"; o.frequency.setValueAtTime(2100, t); o.frequency.exponentialRampToValueAtTime(700, t + .02);
    g.gain.setValueAtTime((level || 1) * .05, t); g.gain.exponentialRampToValueAtTime(.0001, t + .05); o.connect(g); g.connect(a.destination); o.start(t); o.stop(t + .06);
  }
  function pluck(f, force) {
    var a = audio(); if (!a) return;
    var t = a.currentTime, out = a.createGain(), lp = a.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.setValueAtTime(Math.min(9000, f * 9), t); lp.frequency.exponentialRampToValueAtTime(f * 1.6, t + 1.6); out.gain.value = .16 * clamp(force, .3, 1); lp.connect(out); out.connect(a.destination);
    [1, 2, 3, 4.01].forEach(function (m, i) { var o = a.createOscillator(), g = a.createGain(); o.type = i ? "sine" : "triangle"; o.frequency.value = f * m; g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime([.7, .32, .16, .07][i], t + .006); g.gain.exponentialRampToValueAtTime(.0001, t + 2.4 / (i * .8 + 1)); o.connect(g); g.connect(lp); o.start(t); o.stop(t + 2.6); });
  }
  /* mouse, touch and pen: start may return false to leave the press alone; move and end get where, how far and how fast.
     A press that turned into a drag never counts as a click on what lies under it. */
  function drag(el, on) {
    el.addEventListener("pointerdown", function (e) {
      if (e.button) return;
      var s = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, dx: 0, dy: 0, vx: 0, vy: 0, t: e.timeStamp, far: 0, touch: e.pointerType !== "mouse", target: e.target };
      if (on.start && on.start(s, e) === false) return;
      if (!on.late) { try { el.setPointerCapture(e.pointerId); } catch (er) {} }
      function move(ev) {
        if (ev.pointerId !== s.id) return;
        var dt = Math.max(1, ev.timeStamp - s.t) / 1000; s.dx = ev.clientX - s.x; s.dy = ev.clientY - s.y; s.vx = lerp(s.vx, s.dx / dt, .4); s.vy = lerp(s.vy, s.dy / dt, .4); s.x = ev.clientX; s.y = ev.clientY; s.t = ev.timeStamp;
        var was = s.far; s.far = Math.max(s.far, Math.hypot(s.x - s.x0, s.y - s.y0)); if (on.late && was < 7 && s.far >= 7) { try { el.setPointerCapture(ev.pointerId); } catch (er) {} } on.move(s, ev);
      }
      function end(ev) {
        if (ev.pointerId !== s.id) return;
        ["pointermove", "pointerup", "pointercancel", "lostpointercapture"].forEach(function (n, i) { (on.late ? window : el).removeEventListener(n, i ? end : move); });
        if (ev.timeStamp - s.t > 90) s.vx = s.vy = 0;
        if (s.far >= 7) { var no = function (c) { c.stopPropagation(); c.preventDefault(); }; el.addEventListener("click", no, { capture: true, once: true }); setTimeout(function () { el.removeEventListener("click", no, true); }, 60); }
        if (on.end) on.end(s, ev);
      }
      ["pointermove", "pointerup", "pointercancel", "lostpointercapture"].forEach(function (n, i) { (on.late ? window : el).addEventListener(n, i ? end : move); });
    });
    el.addEventListener("dragstart", function (e) { e.preventDefault(); });
  }
  function board(c, max) { var d = Math.min(window.devicePixelRatio || 1, max || 2), w = c.offsetWidth, h = c.offsetHeight; c.width = Math.round(w * d); c.height = Math.round(h * d); var g = c.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); return { g: g, w: w, h: h, d: d }; }
  try { loud = localStorage.getItem("rxt-sound") === "1"; } catch (e) {}
  /* one switch for all sound: the header's and the budget capsule's own always agree */
  var b = doc.getElementById("hush"), show = function () { b.setAttribute("aria-pressed", String(loud)); b.title = loud ? "Sound on" : "Sound off"; };
  function set(v) { loud = v; try { localStorage.setItem("rxt-sound", v ? "1" : "0"); localStorage.setItem("rxt-dose-sound", v ? "on" : "off"); } catch (e) {} if (b) show(); }
  if (b) { show(); b.addEventListener("click", function () { var d = doc.querySelector(".dose-sound"); if (d && (d.getAttribute("aria-pressed") === "true") === loud) { d.click(); return; } set(!loud); if (loud) { pluck(196, .8); setTimeout(function () { pluck(294, .7); }, 130); } }); }
  doc.addEventListener("click", function (e) { var d = e.target.closest && e.target.closest(".dose-sound"); if (d) set(d.getAttribute("aria-pressed") === "true"); });
  window.rxtFeel = {
    $: function (s, el) { return (el || doc).querySelector(s); }, $$: function (s, el) { return Array.prototype.slice.call((el || doc).querySelectorAll(s)); },
    still: still, fine: fine, clamp: clamp, lerp: lerp, smooth: function (v) { v = clamp(v, 0, 1); return v * v * (3 - 2 * v); }, ease: ease, drag: drag, board: board, tick: tick, pluck: pluck, buzz: buzz
  };
})();
