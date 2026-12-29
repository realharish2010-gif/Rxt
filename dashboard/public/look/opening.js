// Fresh print: the opening's movement. Decoration only: every link and button works without this file.
//  - the living line: a heartbeat that comes in from the left edge, meets the portrait and runs once round it.
//    As it goes round, the lathe work behind the portrait is engraved with it, one stroke of every curve at a time,
//    then the green, ochre and foil plates come down (opening.css)
//  - scrolling calms the heartbeat to a straight line, opens the capsule and brings the portrait to the middle
//  - the rosette turns under a finger or the mouse, and a tap opens or closes the capsule
//  - three notes stay on the capsule while it moves (computers)
// Where the browser can draw in 3D, look/living.js takes the living line over and stands it in a landscape; everything else here stays as it is.
// People who ask for less motion get the finished print and a one-screen opening.
(function () {
  "use strict";
  var hero = document.querySelector(".chapter--hero"), stage = hero && hero.querySelector(".press");
  if (!stage) return;
  var body = document.body, root = document.documentElement;
  var portrait = stage.querySelector(".portrait"), capsule = stage.querySelector(".capsule"), foil = stage.querySelector(".foil");
  var ochre = stage.querySelector(".turn--ochre"), green = stage.querySelector(".turn--green");
  var rim = stage.querySelector(".rim"), beat = stage.querySelector(".beat"), coins = [].slice.call(stage.querySelectorAll(".coin"));
  var gb = beat.getContext("2d");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), small = window.matchMedia("(max-width: 900px)");
  var still = function () { return reduce.matches; };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var smooth = function (a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  var css = getComputedStyle(root), GREEN = css.getPropertyValue("--plate-green").trim(), RED = css.getPropertyValue("--plate-red").trim(), NOTE = css.getPropertyValue("--note").trim();
  var TAU = Math.PI * 2;

  // ------------------------------------------------------------ is the opening on the screen?
  var onScreen = true, landing = function () { return body.classList.contains("landing"); };
  function seen(on) { onScreen = on; body.classList.toggle("opening-on", on && landing()); if (on) wake(); }
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { seen(e[e.length - 1].isIntersecting); }).observe(hero);
  body.classList.toggle("opening-on", landing());

  // ------------------------------------------------------------ sizes, read from the stylesheet
  var W = 0, H = 0, U = 1, CX = 0, CY = 0, BH = 0, dpr = 1, phone = false, side = 1;
  function measure() {
    phone = small.matches; side = phone ? -1 : 1;            // the line joins from below on computers, from above on phones
    W = root.clientWidth; H = stage.offsetHeight; dpr = Math.min(2, window.devicePixelRatio || 1);
    CX = portrait.offsetLeft; CY = portrait.offsetTop; U = rim.offsetWidth / 808; BH = beat.offsetHeight;
    beat.width = Math.round(W * dpr); beat.height = Math.round(BH * dpr);
  }

  // ------------------------------------------------------------ lathe work
  // Every curve swings between two circles: r = middle + swing · sin(petals · angle + its own start). [petals, curves, inner, outer, scallop, lobes, twist, phase]
  var SETS = [
    { cv: rim, r: 404, ink: "#1c7a55", a: 0.78, of: [[24, 14, 0.86, 1, 0, 6, 0, 0]] },
    { cv: ochre.firstElementChild, r: 338, ink: "#c08a36", a: 0.8, of: [[12, 20, 0.56, 0.88, 0.25, 12, 0.7, 0.4]] },
    { cv: green.firstElementChild, r: 232, ink: "#1c7a55", a: 0.78, of: [[8, 22, 0.24, 0.6, 0.2, 8, 1.1, 0], [5, 20, 0.05, 0.3, 0, 5, 0.5, 0]] },
  ];
  var START = 2.03;                                          // where the line meets the rim
  var cut = 0, done = 0;                                              // how much of the way round is engraved, 0 to 1
  function plates() {
    SETS.forEach(function (s) {
      var size = Math.round(s.cv.offsetWidth * dpr);
      s.cv.width = s.cv.height = Math.min(1400, Math.max(2, size)); s.g = s.cv.getContext("2d"); s.k = s.cv.width / (2 * s.r);
      s.g.lineJoin = s.g.lineCap = "round";
    });
    done = cut = 0;
  }
  function engrave(to) {
    if (to <= done) return;
    var STEPS = phone ? 760 : 1100, a = cut, b = Math.ceil(to * STEPS), i, j;
    if (b <= a) return;
    SETS.forEach(function (s, n) {
      var g = s.g, c = s.cv.width / 2, k = s.k * 370;
      g.strokeStyle = s.ink; g.globalAlpha = s.a; g.lineWidth = Math.max(0.8, 0.95 * U * dpr * (phone ? 1.5 : 1)) * (s.cv.width / (s.cv.offsetWidth * dpr || 1));
      s.of.forEach(function (q) {
        var mid = (q[2] + q[3]) / 2, amp = (q[3] - q[2]) / 2, angle = [], wave = [], base = [];
        for (i = a; i <= b; i++) {
          var t = side * (START - (i / STEPS) * TAU), sm = Math.sin(q[5] * t);
          angle.push(Math.cos(t), Math.sin(t)); base.push(mid * (1 + q[4] * Math.sin(q[5] * t + q[7]) * 0.35)); wave.push(q[0] * t + q[6] * sm);
        }
        g.beginPath();
        for (j = 0; j < q[1]; j++) for (i = 0; i < base.length; i++) {
          var r = k * (base[i] + amp * Math.sin(wave[i] + TAU * j / q[1]));
          if (i) g.lineTo(c + r * angle[2 * i], c + r * angle[2 * i + 1]); else g.moveTo(c + r * angle[0], c + r * angle[1]);
        }
        g.stroke();
      });
      if (!n) {                                              // the living line, round the rim, with its echoes in green
        var ring = function (off, ink, wide, al, back) {     // back: how many steps to reach over the piece before, so the ring has no gaps
          g.globalAlpha = al; g.strokeStyle = ink; g.lineWidth = wide * s.k; g.beginPath();
          var from = side * (START - (Math.max(0, a - (back || 0)) / STEPS) * TAU), till = side * (START - Math.min(1, b / STEPS) * TAU);
          g.arc(c, c, (382 + off * 0.7) * s.k, from, till, side > 0); g.stroke();
        };
        var w = Math.max(1, 0.8 / U);
        g.lineCap = "butt"; ring(0, NOTE, 7 * w, 1);
        for (j = 1; j < 6; j++) ring(j * 4.4, GREEN, 0.95 * w, 0.75 - 0.08 * j);
        g.lineCap = "round"; ring(0, RED, 2.6 * w, 1, 6);
      }
    });
    done = to; cut = b;
  }

  // ------------------------------------------------------------ the heartbeat
  var ONE = new Float32Array(200), B0 = -0.32, B1 = 0.42;    // one beat, ready to be read off
  (function () { for (var i = 0; i < 200; i++) { var x = B0 + (B1 - B0) * i / 199, y = 0;
    [[-0.17, 0.12, 0.035], [-0.045, -0.2, 0.016], [0, 1, 0.017], [0.045, -0.42, 0.02], [0.2, 0.22, 0.05]].forEach(function (p) { y += p[1] * Math.exp(-Math.pow((x - p[0]) / p[2], 2)); });
    ONE[i] = y; } })();
  function luck(n) { var s = Math.sin((((n % 32) + 32) % 32) * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }   // the pattern comes round every 32 beats (look/engraving.js uses the same one)
  function pulse(x) {                                        // uneven on purpose: no two gaps and no two beats are the same
    var c = Math.floor(x / 0.92), y = 0;
    for (var n = c - 1; n <= c + 1; n++) { var d = x - (n * 0.92 + luck(n) * 0.5); if (d > B0 && d < B1) y += ONE[((d - B0) / (B1 - B0) * 199) | 0] * (0.62 + 0.75 * luck(n + 40)); }
    return y;
  }
  function drawBeat(cx, cy, u, calm, time, shown) {
    var ex = cx - 169.6 * u, ey = side * 342 * u, yb = side * 306 * u, top = cy + yb - BH / 2, x0 = -6, bend = clamp(ex - 128 * u, x0 + 8, W + 60);
    beat.style.transform = "translate3d(0," + top.toFixed(1) + "px,0)";
    gb.setTransform(dpr, 0, 0, dpr, 0, 0); gb.clearRect(0, 0, W, BH);
    if (shown <= 0 || ex < 0) return;
    var mid = BH / 2, unit = Math.max(62, 112 * u), high = Math.max(38, 74 * u) * calm, step = phone ? 1 : 1.6;
    gb.save();
    if (shown < 1) { gb.beginPath(); gb.rect(0, 0, ex * shown + 1, BH); gb.clip(); }
    var C = Math.cos(START), S = Math.sin(START) * side;     // the way out from the middle, where it meets the rim
    function line(off, k, open) {
      gb.beginPath();
      for (var x = x0; x < bend; x += step) { var y = mid + off - pulse(x / unit - time * 0.5) * high * k * Math.pow(clamp(1 - x / bend, 0, 1), 0.9); if (x === x0) gb.moveTo(x, y); else gb.lineTo(x, y); }
      gb.lineTo(bend, mid + off);
      if (!open) { var o = off * 0.7, tx = ex + o * C, ty = mid + (ey - yb) + o * S; gb.bezierCurveTo(bend + 45 * u, mid + off, tx - 34 * u, ty - side * 17 * u, tx, ty); }
      gb.stroke();
    }
    gb.lineJoin = gb.lineCap = "round";
    var edge = gb.createLinearGradient(bend - 150 * u, 0, bend - 20 * u, 0); edge.addColorStop(0, NOTE); edge.addColorStop(1, NOTE + "00");   // the pale edge thins out before the capsule
    gb.lineCap = "butt"; gb.strokeStyle = edge; gb.lineWidth = 6.5; line(0, 1, true); gb.lineCap = "round";
    gb.strokeStyle = GREEN; gb.lineWidth = 0.95;
    for (var d = 1; d < 6; d++) { gb.globalAlpha = 0.75 - 0.08 * d; line(d * 4.4 * u * side, 1 - 0.17 * d); }
    gb.globalAlpha = 1; gb.strokeStyle = RED; gb.lineWidth = phone ? 2.2 : 2.6; line(0, 1);
    gb.restore();
  }

  // what look/living.js needs to know to stand its lines round the portrait. taken: it draws the living line now · draw: called when the portrait has its place, so both always move together
  var print = window.rxtPrint = { at: [0, 0, 1], calm: 1, time: 0.4, shown: 1, gone: 0, p: 0, taken: false, draw: null, seek: null, born: 0, running: false, sizes: function () { return { W: W, H: H, U: U, CX: CX, CY: CY, phone: phone, base: CY + side * 306 * U }; }, wake: function () { beat.style.visibility = print.taken ? "hidden" : ""; wake(); } };
  function line(at, calm, time, shown) {
    print.at = at; print.calm = calm; print.time = time; print.shown = shown;
    if (!print.taken) drawBeat(at[0], at[1], at[2], calm, time, shown);
  }

  // ------------------------------------------------------------ the loop
  var running = false, last = 0, clock = 0, odd = false, born = 0, scrollP = 0, open = 0, wantOpen = 0, spin = 0, speed = 0, mx = 0, my = 0, px = 0, py = 0;
  var REST = [[-100, 106, -24], [28, 190, 16], [-134, -176, 30], [158, 118, 8]];   // where each coin lies, from the middle of the portrait
  function pose(e, time) {
    var S = 1 + (phone ? 0.12 : 0.2) * e, cx = CX + (W * 0.5 - CX) * e, cy = CY + (H * (phone ? 0.52 : 0.54) - CY) * e;
    var dx = px * 10 * (1 - e), dy = py * 7 * (1 - e);
    portrait.style.transform = "translate3d(" + (cx - CX + dx).toFixed(2) + "px," + (cy - CY + dy).toFixed(2) + "px,0) scale(" + S.toFixed(4) + ")";
    var part = clamp(open + e * 0.85, 0, 1.15);
    capsule.style.setProperty("--part", (66 + 92 * part + 3 * Math.sin(time * 0.8)).toFixed(1));
    ochre.style.transform = "rotate(" + (spin + 46 * e).toFixed(2) + "deg)"; green.style.transform = "rotate(" + (-0.7 * spin - 64 * e).toFixed(2) + "deg)";
    coins.forEach(function (c, i) {
      var q = REST[i], out = 0.62 * part + 0.02 * Math.sin(time * 0.9 + i * 1.7);
      c.style.transform = "translate3d(" + (q[0] * out * U * 1.25).toFixed(1) + "px," + (q[1] * out * U - 34 * part * U).toFixed(1) + "px,0) rotate(" + (q[2] + part * (i % 2 ? 70 : -55) + spin * 0.15).toFixed(1) + "deg)";
    });
    foil.style.opacity = root.classList.contains("will-print") ? "" : clamp(1 - e * 2.4, 0, 1).toFixed(2);   // the strip leaves before the portrait takes the middle
    foil.style.setProperty("--shift", (clamp(px + 0.5, 0, 1) * 30 + e * 70).toFixed(1) + "%");
    return [cx + dx, cy + dy, U * S];
  }
  function frame(now) {
    if (!running) return;
    if (!onScreen || document.hidden || !landing()) { running = print.running = false; if (print.draw) print.draw(now); return; }
    var dt = clamp((now - last) / 1000 || 0.016, 0, 0.05); last = now; clock = print.seek === null ? clock + dt : print.seek; print.seek = null;   // never backwards: after a long wait the browser hands out a frame time from before the wake
    var k = function (s) { return 1 - Math.exp(-dt / s); };
    var want = clamp(-hero.getBoundingClientRect().top / (H * 0.8), 0, 1);
    scrollP += (want - scrollP) * k(0.09); open += (wantOpen - open) * k(0.24); px += (mx - px) * k(0.25); py += (my - py) * k(0.25);
    if (!turning) { spin += speed * dt; speed *= Math.exp(-dt / 0.9); }
    var age = (now - born) / 1000, e = scrollP * scrollP * (3 - 2 * scrollP); print.p = scrollP;
    // the passes, in the order a press lays them down
    if (done < 1) engrave(smooth(0.5, 1.75, age));
    if (age > 0.85) root.classList.add("pass-1");
    if (age > 1.15) root.classList.add("pass-2");
    if (age > 1.75) root.classList.add("pass-3");
    if (age > 2.6 && root.classList.contains("will-print")) root.classList.remove("will-print");
    var gone = smooth(0.04, 0.3, want).toFixed(3);
    if (gone !== frame.gone) { frame.gone = gone; print.gone = +gone; hero.style.setProperty("--gone", gone); hero.classList.toggle("words-gone", gone > 0.98); }
    // everything settles at 60; when only the heartbeat runs, half of that is plenty
    var busy = age < 2.6 || Math.abs(want - scrollP) > 0.0006 || Math.abs(wantOpen - open) > 0.002 || Math.abs(speed) > 0.4 || turning || Math.abs(mx - px) + Math.abs(my - py) > 0.004;
    odd = !odd;
    if (busy || odd) { var at = pose(e, clock); line(at, Math.pow(1 - scrollP, 1.6), clock, smooth(0, 0.62, age)); spots(at); }
    if (print.draw) print.draw(now);
    requestAnimationFrame(frame);
  }
  function wake() {
    if (running || still() || !U || !onScreen || document.hidden || !landing()) return;
    running = print.running = true; last = performance.now(); requestAnimationFrame(frame);
  }

  // ------------------------------------------------------------ hands on the print
  var turning = false, a0 = 0, downAt = 0, moved = 0;
  function middle() { var r = portrait.getBoundingClientRect(); return [r.left, r.top]; }
  function inside(e) { var m = middle(); return Math.hypot(e.clientX - m[0], e.clientY - m[1]) < 384 * U * (1 + 0.2 * scrollP); }
  function angle(e) { var m = middle(); return Math.atan2(e.clientY - m[1], e.clientX - m[0]) * 360 / TAU; }
  hero.addEventListener("pointerdown", function (e) {
    if (e.button || still() || e.target.closest("a, button") || !inside(e)) return;
    turning = true; a0 = angle(e); downAt = performance.now(); moved = 0; speed = 0; hero.classList.add("turning"); wake();
  });
  window.addEventListener("pointermove", function (e) {
    if (turning) {
      var a = angle(e), d = ((a - a0 + 540) % 360) - 180, now = performance.now();
      spin += d; moved += Math.abs(d); speed = 0.6 * speed + 0.4 * d * 1000 / Math.max(8, now - (frame.t || now - 16)); speed = clamp(speed, -420, 420); frame.t = now; a0 = a;
    }
    if (e.pointerType === "mouse" && landing() && onScreen) {
      mx = e.clientX / W - 0.5; my = e.clientY / H - 0.5;
      if (!turning) hero.classList.toggle("on-wheel", !still() && e.target.closest && !!e.target.closest(".chapter--hero") && !e.target.closest("a, button") && inside(e));
    }
  }, { passive: true });
  function let_go(e) {
    if (!turning) return;
    turning = false; hero.classList.remove("turning");
    if (e.type === "pointerup" && moved < 5 && performance.now() - downAt < 350) wantOpen = wantOpen ? 0 : 1;   // a tap: open or close the capsule
  }
  ["pointerup", "pointercancel", "blur"].forEach(function (n) { window.addEventListener(n, let_go); });

  // ------------------------------------------------------------ the three notes (computers)
  var box = document.querySelector(".hotspots[data-own]"), dots = box ? [].slice.call(box.querySelectorAll(".hotspot")) : [], on = null;
  var ALONG = { green: 1, gold: -1, seam: 0 }, AX = Math.cos(-0.6), AY = Math.sin(-0.6);
  dots.forEach(function (d) {
    d.addEventListener("click", function () { var o = !d.classList.contains("open"); shut(); d.classList.toggle("open", o); });
  });
  function shut() { dots.forEach(function (o) { o.classList.remove("open"); }); }
  document.addEventListener("click", function (e) { if (!e.target.closest(".hotspot")) shut(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") shut(); });
  function spots(at) {
    if (!box) return;
    var show = !phone && onScreen && window.scrollY < H * 0.1 && landing() && (still() || root.classList.contains("pass-3"));
    if (show !== on) {
      on = show; box.hidden = false; box.classList.toggle("on", show);
      dots.forEach(function (d) { d.tabIndex = show ? 0 : -1; if (!show) { d.classList.remove("open"); if (d === document.activeElement) d.blur(); } });
    }
    if (show) dots.forEach(function (d) {
      var s = ALONG[d.dataset.spot], far = s * (66 + 92 * open + 178) * at[2], x = at[0] - 6 * at[2] + far * AX + (s ? 0 : 6 * at[2]), y = at[1] - 30 * at[2] + far * AY - (s ? 0 : 60 * at[2]) + (s < 0 ? 40 : -20) * at[2] * Math.abs(s);
      d.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px)";
      d.classList.toggle("flip", x > W - 310);
    });
  }

  // ------------------------------------------------------------ start
  function start(again) {
    root.classList.toggle("print-live", !still());
    portrait.style.transform = ""; measure(); plates();
    if (still()) {                                           // the finished print, once
      running = print.running = false; root.classList.remove("will-print"); hero.style.removeProperty("--gone"); hero.classList.remove("words-gone");
      engrave(1); var at = pose(0, 0); print.p = print.gone = 0; line(at, 1, 0.4, 1); spots(at); return;
    }
    if (again) { engrave(1); } else born = print.born = performance.now() + (root.classList.contains("loader-on") && !root.classList.contains("loader-done") ? 480 : 60);
    wake();
  }
  start(false);
  var rt = 0, w0 = W;
  window.addEventListener("resize", function () {
    if (phone && root.clientWidth === w0) { H = stage.offsetHeight; CY = portrait.offsetTop; return; }   // a phone's address bar coming or going
    clearTimeout(rt); rt = setTimeout(function () { w0 = root.clientWidth; start(true); }, 120);
  });
  window.addEventListener("scroll", function () { if (still()) spots([CX, CY, U]); else wake(); }, { passive: true });
  document.addEventListener("visibilitychange", function () { wake(); });
  // the scroll bar can come or go without the window changing: measure again when the opening's own width does
  if (window.ResizeObserver) new ResizeObserver(function () { if (W && Math.abs(root.clientWidth - W) > 0.5) window.dispatchEvent(new Event("resize")); }).observe(hero);
  if (reduce.addEventListener) reduce.addEventListener("change", function () { start(true); });
  new MutationObserver(function () { var l = landing(); if (body.classList.contains("opening-on") && !l) body.classList.remove("opening-on"); else if (l && onScreen && !body.classList.contains("opening-on")) seen(true); }).observe(body, { attributes: true, attributeFilter: ["class"] });
})();
