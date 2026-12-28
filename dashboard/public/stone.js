/* stone.js: everything on the landing page that answers your hand. Style: stone.css. Pictures: /stone (our own renders).
   Decoration and play only: no link, form or button depends on it, and without it the page reads the same.

   One loop drives it all. Each piece adds a function to `jobs`; it is called every frame while its own section is on
   the screen and the landing page is showing, and changes transforms or its own small canvas, never the layout around it.
   Mouse, touch and pen use the same code. People who ask for less motion get every piece in its resting place; the
   things they press or drag themselves still answer. Sound is off until asked for; phones give a light tick you can feel. */
(function () {
  "use strict";
  var doc = document, body = doc.body, root = doc.documentElement, top = doc.getElementById("top");
  if (!top || window.__rxtStone) return;
  window.__rxtStone = true;
  var $ = function (s, el) { return (el || doc).querySelector(s); }, $$ = function (s, el) { return Array.prototype.slice.call((el || doc).querySelectorAll(s)); };
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), still = function () { return reduce.matches; };
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; }, lerp = function (a, b, k) { return a + (b - a) * k; };
  var smooth = function (v) { v = clamp(v, 0, 1); return v * v * (3 - 2 * v); };
  var W = 0, H = 0, Y = 0, V = 0, jobs = [], sizes = [], mouse = { x: 0, y: 0, on: false, t: 0 };
  function part(fn) { try { fn(); } catch (e) { if (window.console) console.warn("stone:", e); } }
  /* a spring that never overshoots: s = [value, speed] */
  function ease(s, to, stiff, dt) { var c = 2 * Math.sqrt(stiff), n = Math.max(1, Math.ceil(dt / .009)), h = dt / n; for (var i = 0; i < n; i++) { s[1] += ((to - s[0]) * stiff - s[1] * c) * h; s[0] += s[1] * h; } return s[0]; }
  function seen(el) { var r = el.getBoundingClientRect(); return r.bottom > -80 && r.top < H + 80 && r.width ? r : null; }

  /* ------------------------------------------------------------ feel: ticks, and sound when asked for */
  var ac = null, loud = false;
  try { loud = localStorage.getItem("rxt-sound") === "1"; } catch (e) {}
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
  part(function () {
    var b = $("#hush"); if (!b) return;
    var show = function () { b.setAttribute("aria-pressed", String(loud)); b.title = loud ? "Sound on" : "Sound off"; };
    show(); b.addEventListener("click", function () { loud = !loud; try { localStorage.setItem("rxt-sound", loud ? "1" : "0"); } catch (e) {} show(); if (loud) { pluck(196, .8); setTimeout(function () { pluck(294, .7); }, 130); } });
  });

  /* ------------------------------------------------------------ dragging, the same way everywhere */
  function drag(el, on) {
    el.addEventListener("pointerdown", function (e) {
      if (e.button) return;
      var s = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, dx: 0, dy: 0, vx: 0, vy: 0, t: e.timeStamp, far: 0, touch: e.pointerType !== "mouse" };
      if (on.start && on.start(s, e) === false) return;
      try { el.setPointerCapture(e.pointerId); } catch (er) {}
      function move(ev) {
        if (ev.pointerId !== s.id) return;
        var dt = Math.max(1, ev.timeStamp - s.t) / 1000; s.dx = ev.clientX - s.x; s.dy = ev.clientY - s.y; s.vx = lerp(s.vx, s.dx / dt, .4); s.vy = lerp(s.vy, s.dy / dt, .4); s.x = ev.clientX; s.y = ev.clientY; s.t = ev.timeStamp; s.far = Math.max(s.far, Math.hypot(s.x - s.x0, s.y - s.y0)); on.move(s, ev);
      }
      function end(ev) {
        if (ev.pointerId !== s.id) return;
        el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", end); el.removeEventListener("pointercancel", end); el.removeEventListener("lostpointercapture", end);
        if (ev.timeStamp - s.t > 90) s.vx = s.vy = 0; if (on.end) on.end(s, ev);
      }
      el.addEventListener("pointermove", move); el.addEventListener("pointerup", end); el.addEventListener("pointercancel", end); el.addEventListener("lostpointercapture", end);
    });
    el.addEventListener("dragstart", function (e) { e.preventDefault(); });
  }
  function board(c, max) { var r = c.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, max || 2), w = c.offsetWidth, h = c.offsetHeight; c.width = Math.round(w * d); c.height = Math.round(h * d); var g = c.getContext("2d"); g.setTransform(d, 0, 0, d, 0, 0); return { g: g, w: w, h: h, d: d, r: r }; }

  /* ------------------------------------------------------------ the light: one lamp, every slab */
  part(function () {
    var slabs = $$(".slab", top).filter(function (s) { return $(".lamp", s); }).map(function (s) { return { el: s, lamp: $(".lamp", s), inn: $(".lamp-in", s), w: 0, h: 0, d: 0, lit: false }; });
    var L = { x: [0, 0], y: [0, 0], s: [1, 0], hold: false };
    sizes.push(function () { slabs.forEach(function (s) { s.w = s.el.offsetWidth; s.h = s.el.offsetHeight; s.d = s.lamp.offsetWidth; s.inn.style.setProperty("--sw", s.w + "px"); s.inn.style.setProperty("--sh", s.h + "px"); }); if (!L.x[0]) { L.x[0] = W * .74; L.y[0] = H * .5; } });
    jobs.push(function (t, dt) {
      var free = !mouse.on || t - mouse.t > (fine ? 9000 : 1400), tx = mouse.x, ty = mouse.y;
      if (free) { tx = W * (.56 + .34 * Math.sin(t * .00023)); ty = H * (.5 + .3 * Math.sin(t * .00031 + 1)); if (still()) { tx = W * .7; ty = H * .45; } }
      ease(L.x, tx, free ? 1.4 : 70, dt); ease(L.y, ty, free ? 1.4 : 70, dt); ease(L.s, L.hold ? 1.7 : 1, 26, dt);
      slabs.forEach(function (s) {
        var r = s.el.getBoundingClientRect(), on = r.bottom > 0 && r.top < H;
        if (on !== s.lit) { s.lit = on; s.lamp.classList.toggle("is-lit", on); }
        if (!on) return;
        var x = L.x[0] - r.left, y = L.y[0] - r.top, k = L.s[0], q = 1 / k, c = s.d / 2;
        s.lamp.style.transform = "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px,0) scale(" + k.toFixed(4) + ")";
        s.inn.style.transform = "translate3d(" + (c - x * q).toFixed(2) + "px," + (c - y * q).toFixed(2) + "px,0) scale(" + q.toFixed(5) + ")";
      });
    });
    top.addEventListener("pointerdown", function (e) {
      if (e.button || e.target.closest("a,button,input,.reels-shelf")) return;
      var st = e.target.closest(".st, .band"), sl = st && $(".slab", st); if (!sl || !$(".lamp", sl)) return;
      L.hold = true; if (still()) return;
      var r = sl.getBoundingClientRect(), i = doc.createElement("i"); i.className = "ring-out"; i.style.left = e.clientX - r.left + "px"; i.style.top = e.clientY - r.top + "px"; sl.appendChild(i); setTimeout(function () { i.remove(); }, 1950);
    });
    ["pointerup", "pointercancel"].forEach(function (n) { window.addEventListener(n, function () { L.hold = false; }); });
  });

  /* ------------------------------------------------------------ letters that swell near the light (Playfair's own axes) */
  part(function () {
    $$("[data-letters]", top).forEach(function (el) {
      var word = el.textContent, box = [], size = 200; el.setAttribute("aria-label", word); el.setAttribute("role", "text"); el.textContent = "";
      word.split("").forEach(function (c, i) { var s = doc.createElement("span"); s.className = "ltr"; s.setAttribute("aria-hidden", "true"); s.textContent = c === " " ? "\u00a0" : c; el.appendChild(s); box.push({ el: s, cx: 0, cy: 0, k: [0, 0], was: -1, i: i }); });
      el.removeAttribute("role");
      sizes.push(function () { size = parseFloat(getComputedStyle(el).fontSize); box.forEach(function (b) { b.el.style.fontVariationSettings = ""; b.el.style.transform = ""; b.was = -1; }); var r = el.getBoundingClientRect(); box.forEach(function (b) { var q = b.el.getBoundingClientRect(); b.cx = q.left - r.left + q.width / 2; b.cy = q.height * .56; }); });
      var born = 0, up = still() ? 1 : 0;
      jobs.push(function (t, dt) {
        var r = seen(el); if (!r) return;
        if (!born) born = t + (el.closest(".st-hero") && root.classList.contains("loader-on") ? 1900 : 160);
        var reach = size * .92;
        box.forEach(function (b) {
          var e = up ? 1 : clamp((t - born - b.i * 60) / 1500, 0, 1); e = 1 - Math.pow(1 - e, 4);
          var d = mouse.on && !still() ? Math.hypot(mouse.x - r.left - b.cx, mouse.y - r.top - b.cy) : 1e9, to = Math.pow(clamp(1 - d / reach, 0, 1), 1.3);
          ease(b.k, to, 46, dt); var k = Math.abs(b.k[0]) < .002 ? 0 : b.k[0], key = Math.round(k * 160) + e * 1000;
          if (key === b.was) return; b.was = key;
          var wg = 350 + 330 * k - 50 * (1 - e), op = lerp(clamp(size, 60, 1200), 40, Math.pow(k, .8));
          b.el.style.fontVariationSettings = '"opsz" ' + op.toFixed(0) + ',"wght" ' + wg.toFixed(0);
          b.el.style.transform = e < 1 ? "translate3d(0," + ((1 - e) * 42).toFixed(2) + "%,0)" : "";
          b.el.style.opacity = e < 1 ? smooth(e * 1.3) : "";
        });
        if (!up && t - born > 1600 + box.length * 60) up = 1;
      });
    });
  });

  /* ------------------------------------------------------------ the capsule: 30 pictures of it opening, 40 of its ring turning */
  part(function () {
    var cap = $("#capsule"), cv = $(".cap-canvas", cap), btn = $(".cap-open", cap), sh = $(".cap-shadow", cap), base = $(".cap-still", cap); if (!cap) return;
    var N = 30, R = 40, small = window.matchMedia("(max-width: 860px)").matches, dir = "/stone/cap" + (small ? "/s" : "/m");
    var part_ = [], ring = [], open = null, ok = false, asked = false, B = null, o = [0, 0], a = [0, 0], turn = 0, user = 0, held = null, last = "", lx = [0, 0], ly = [0, 0], homing = false, wasDisc = 0, wasLetter = 0;
    var AX = { x: .857, y: -.515 }, PX = { x: .515, y: .857 };
    var spots = { gold: [[.29, .62], [.13, .74]], seam: [[.632, .43], [.56, .47]], green: [[.80, .235], [.875, .2]] }, dots = $$(".note-dot", cap).map(function (d) { return { el: d, p: spots[d.dataset.spot] }; });
    function pic(src) { return new Promise(function (go, no) { var i = new Image(); i.decoding = "async"; i.onload = function () { (i.decode ? i.decode().catch(function () {}) : Promise.resolve()).then(function () { go(i); }); }; i.onerror = no; i.src = src; }); }
    function two(n) { return (n < 10 ? "0" : "") + n; }
    function load() {
      if (asked) return; asked = true; var list = [];
      for (var i = 0; i < N; i++) (function (i) { list.push(pic(dir + "/p" + two(i) + ".avif?1").then(function (m) { part_[i] = m; })); })(i);
      for (var j = 0; j < R; j++) (function (j) { list.push(pic(dir + "/r" + two(j) + ".avif?1").then(function (m) { ring[j] = m; })); })(j);
      Promise.all(list).then(function () { ok = true; last = ""; }).catch(function () {});
      pic(small ? "/stone/cap/s/p29.avif?1" : "/stone/cap-open.avif?1").then(function (m) { open = m; last = ""; }).catch(function () {});
    }
    sizes.push(function () { B = board(cv, Math.min(2, 1677 / Math.max(1, cv.offsetWidth))); last = ""; });
    if (base.complete) setTimeout(load, 500); else base.addEventListener("load", function () { setTimeout(load, 300); });
    btn.addEventListener("click", function (e) { if (e.detail && btn.dataset.moved) return; load(); user = user ? 0 : 1; btn.setAttribute("aria-pressed", String(!!user)); cap.classList.add("was-used"); buzz(12); });
    drag(btn, {
      start: function (s) { load(); var r = cap.getBoundingClientRect(); s.side = ((s.x - r.left - r.width * .52) * AX.x + (s.y - r.top - r.height * .5) * AX.y) > 0 ? 1 : -1; s.w = r.width; held = s; btn.dataset.moved = ""; cap.classList.add("is-held"); a[1] = 0; },
      move: function (s) {
        if (s.far > 6) { btn.dataset.moved = "1"; cap.classList.add("was-used"); }
        var along = (s.dx * AX.x + s.dy * AX.y) * s.side, across = s.dx * PX.x + s.dy * PX.y;
        if (o[0] > .01 || Math.abs(s.x - s.x0) * 1 > 0 && ((s.x - s.x0) * AX.x + (s.y - s.y0) * AX.y) * s.side > 14) { o[0] = clamp(o[0] + along / (s.w * .30), 0, 1); o[1] = 0; }
        if (o[0] < .02) turn += across / (s.w * .0079);
        s.across = lerp(s.across || 0, (s.vx * PX.x + s.vy * PX.y) / (s.w * .0079), .5); s.along = lerp(s.along || 0, (s.vx * AX.x + s.vy * AX.y) * s.side / (s.w * .30), .5);
      },
      end: function (s) { held = null; cap.classList.remove("is-held"); if (s.far > 6) { var to = o[0] + (s.vx || s.vy ? (s.along || 0) * .18 : 0); user = to > .42 ? 1 : 0; btn.setAttribute("aria-pressed", String(!!user)); a[1] = o[0] < .02 && (s.vx || s.vy) ? clamp(s.across || 0, -160, 160) : 0; } setTimeout(function () { btn.dataset.moved = ""; }, 0); }
    });
    dots.forEach(function (d) { d.el.addEventListener("click", function (e) { e.stopPropagation(); var was = d.el.classList.contains("open"); dots.forEach(function (q) { q.el.classList.remove("open"); }); d.el.classList.toggle("open", !was); }); });
    doc.addEventListener("click", function () { dots.forEach(function (q) { q.el.classList.remove("open"); }); });
    jobs.push(function (t, dt) {
      var r = seen(cap); if (!r || !B) return;
      var scroll = still() ? 0 : clamp((H * .5 - (r.top + r.height / 2)) / (H * .34), 0, 1), goal = Math.max(user, smooth(scroll));
      if (!held) { ease(o, goal, 34, dt); if (Math.abs(o[0] - goal) < .0015 && Math.abs(o[1]) < .01) { o[0] = goal; o[1] = 0; } turn += a[1] * dt; a[1] *= Math.exp(-2.6 * dt); if (Math.abs(a[1]) < .6) a[1] = 0; }
      if (o[0] > 0) { var home = Math.round(turn / R) * R; a[1] = 0; turn = Math.abs(home - turn) < .5 ? home : lerp(turn, home, 1 - Math.exp(-14 * dt)); }
      var letter = Math.round(turn / (R / 9)); if (letter !== wasLetter) { wasLetter = letter; if (held || a[1]) { tick(.6); buzz(3); } }
      var disc = Math.floor(o[0] * 7.99); if (disc !== wasDisc) { wasDisc = disc; if (held || user) { tick(.9); buzz(5); } }
      var f = o[0] * (N - 1), away = Math.abs(turn - Math.round(turn / R) * R) > .5, k = ((Math.round(turn) % R) + R) % R;
      var mx = mouse.on && !still() ? clamp((mouse.x - r.left - r.width / 2) / W, -1, 1) : 0, my = mouse.on && !still() ? clamp((mouse.y - r.top - r.height / 2) / H, -1, 1) : 0;
      ease(lx, mx, 18, dt); ease(ly, my, 18, dt);
      cap.style.transform = "translate3d(" + (lx[0] * 22).toFixed(2) + "px," + (ly[0] * 14 + (small || still() ? 0 : Y * .12)).toFixed(2) + "px,0) rotate(" + (lx[0] * 1.6).toFixed(3) + "deg)";
      sh.style.opacity = 1; sh.style.transform = "rotate(-31deg) translate(-3%," + (34 + o[0] * 8) + "%) scale(" + (1 + o[0] * .28) + "," + (1 - o[0] * .22) + ")";
      dots.forEach(function (d) { var x = lerp(d.p[0][0], d.p[1][0], o[0]), y = lerp(d.p[0][1], d.p[1][1], o[0]); d.el.style.transform = "translate(" + (x * r.width / 1).toFixed(1) + "px," + (y * cap.offsetHeight).toFixed(1) + "px)"; });
      if (!base.complete || !base.naturalWidth) return;
      var gx = Math.round((mouse.x - r.left) / 6), gy = Math.round((mouse.y - r.top) / 6), lit = mouse.on && gx * 6 > -300 && gx * 6 < r.width + 300 && gy * 6 > -300 && gy * 6 < r.height + 300;
      var key = [Math.round(f), k, away ? 1 : 0, lit ? gx + "," + gy : "", ok].join("|"); if (key === last) return; last = key;
      var g = B.g; g.globalCompositeOperation = "source-over"; g.clearRect(0, 0, B.w, B.h);
      if (!ok || o[0] === 0 || (away && f < 2)) { g.drawImage(base, 0, 0, B.w, B.h); if (ok && k) g.drawImage(ring[k], B.w * .3364, B.h * .1864, B.w * .2682, B.h * .678); }
      else if (o[0] === 1 && open) g.drawImage(open, 0, 0, B.w, B.h);
      else g.drawImage(part_[clamp(Math.round(f), 0, N - 1)], 0, 0, B.w, B.h);
      if (lit) { g.globalCompositeOperation = "source-atop"; var x = gx * 6, y = gy * 6, m = g.createRadialGradient(x, y, 0, x, y, B.w * .62); m.addColorStop(0, "rgba(255,240,205,.2)"); m.addColorStop(.35, "rgba(255,240,205,.04)"); m.addColorStop(.6, "rgba(0,12,8,.12)"); m.addColorStop(1, "rgba(0,12,8,.4)"); g.fillStyle = m; g.fillRect(0, 0, B.w, B.h); }
      if (!cap.classList.contains("is-live")) cap.classList.add("is-live");
    });
  });

  /* ------------------------------------------------------------ reading: words light up, headings arrive under gold leaf */
  part(function () {
    var el = $("[data-words]", top), words = [];
    if (el) { var txt = el.textContent; el.textContent = ""; txt.split(" ").forEach(function (w, i) { if (i) el.appendChild(doc.createTextNode(" ")); var s = doc.createElement("span"); s.className = "w"; s.textContent = w; el.appendChild(s); words.push(s); }); if (still()) words.forEach(function (w) { w.classList.add("on"); }); }
    jobs.push(function () { if (!el || still()) return; var r = seen(el); if (!r) return; var p = clamp((H * .86 - r.top) / (H * .52 + r.height * .4), 0, 1) * words.length; words.forEach(function (w, i) { w.classList.toggle("on", i < p); }); });
    if (still() || !("IntersectionObserver" in window)) return;
    body.classList.add("is-prep");
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (!e.isIntersecting) return; var x = e.target; io.unobserve(x); if (x.hasAttribute("data-leaf")) leaf(x); x.classList.add("in"); }); }, { rootMargin: "0px 0px -14% 0px", threshold: .15 });
    $$("[data-reveal]", top).forEach(function (x) { io.observe(x); });
    $$("[data-leaf]", top).forEach(function (x) { x.style.opacity = 0; io.observe(x); });
    var sign = $(".band-sign"); if (sign) io.observe(sign);
    function leaf(x) {
      var html = x.innerHTML, rows = [], lastTop = null;
      x.innerHTML = html.replace(/<br\s*\/?>/g, " <br> ").split(/\s+/).filter(Boolean).map(function (w) { return w === "<br>" ? "<br>" : "<i class=q style='font-style:normal'>" + w + "</i>"; }).join(" ");
      $$(".q", x).forEach(function (q) { if (lastTop === null || Math.abs(q.offsetTop - lastTop) > 8) { rows.push([]); lastTop = q.offsetTop; } rows[rows.length - 1].push(q.innerHTML); });
      x.innerHTML = rows.map(function (r, i) { return "<span class=lf style='--i:" + i + "'><span>" + r.join(" ") + "</span></span>"; }).join(" "); x.style.opacity = "";
      setTimeout(function () { x.innerHTML = html; x.removeAttribute("data-leaf"); }, 1700 + rows.length * 130);
    }
  });

  /* ------------------------------------------------------------ the formula: five strings, each as thick as its weight */
  part(function () {
    var box = $("#strings"), cv = $("canvas", box), rows = $$(".weights > div", box), out = $("#score .score-n"), say = $("#score .score-t"); if (!box) return;
    var WT = [5, 3, 2, 1, 1], HZ = [98, 147, 196, 294, 392], NAME = ["share", "save", "comment", "reach", "like"], S = WT.map(function (w, i) { return { w: w, y: 0, held: false, x: 0, d: 0, amp: 0, t0: 0, p: .5, glow: 0 }; }), B = null, prev = null, sum = 0, count = [0, 0, 0, 0, 0], shown = [0, 0], dirty = 3, first = false;
    sizes.push(function () { B = board(cv, 2); S.forEach(function (s, i) { s.y = B.h / 5 * (i + 1) - 14; }); dirty = 3; });
    function ring(i, x, d, t) {
      var s = S[i]; s.held = false; s.p = clamp(x / B.w, .04, .96); s.amp = clamp(d, -46, 46); s.t0 = t; s.glow = 1; sum += s.w; count[i]++; pluck(HZ[i], Math.abs(d) / 34); buzz(6 + s.w * 2);
      rows[i].classList.add("is-rung"); setTimeout(function () { rows[i].classList.remove("is-rung"); }, 90);
      say.textContent = sum > 4 ? "One share weighs as much as five likes. So far: " + count.map(function (n, k) { return n ? n + " " + (n > 1 ? NAME[k] + (k === 3 ? "" : "s") : NAME[k]) : ""; }).filter(Boolean).join(", ") + "." : "That " + NAME[i] + " is worth " + s.w + ".";
    }
    function pull(e) {
      if (!B) return; var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, now = performance.now();
      if (prev) S.forEach(function (s, i) {
        if (!s.held && (prev.y - s.y) * (y - s.y) <= 0 && Math.abs(y - prev.y) > .01) { s.held = true; s.x = x; s.amp = 0; }
        if (s.held) { s.x = x; s.d = y - s.y; var lim = 20 + s.w * 3; if (Math.abs(s.d) > lim) ring(i, x, Math.sign(s.d) * lim, now); }
      });
      prev = { x: x, y: y }; dirty = 3;
    }
    box.addEventListener("pointermove", pull);
    box.addEventListener("pointerdown", function (e) { prev = null; pull(e); if (e.pointerType !== "mouse") { var r = cv.getBoundingClientRect(), y = e.clientY - r.top, b = 0; S.forEach(function (s, i) { if (Math.abs(s.y - 18 - y) < Math.abs(S[b].y - 18 - y)) b = i; }); ring(b, e.clientX - r.left, 26, performance.now()); } });
    ["pointerleave", "pointerup", "pointercancel"].forEach(function (n) { box.addEventListener(n, function (e) { if (n === "pointerup" && e.pointerType === "mouse") return; S.forEach(function (s, i) { if (s.held) { if (Math.abs(s.d) > 5) ring(i, s.x, s.d, performance.now()); s.held = false; } }); prev = null; }); });
    jobs.push(function (t, dt) {
      var r = seen(box); if (!r || !B) return;
      if (!first && r.top < H * .5) { first = true; if (!still()) { var keep = sum; S.forEach(function (s, i) { setTimeout(function () { s.p = .72; s.amp = 15; s.t0 = performance.now(); s.glow = .7; dirty = 3; }, i * 110); }); sum = keep; } }
      ease(shown, sum, 60, dt); var n = String(Math.round(shown[0])); if (out.textContent !== n) out.textContent = n;
      var busy = S.some(function (s) { return s.held || (s.amp && t - s.t0 < 3600); }); if (!busy && dirty <= 0) return; dirty--;
      var g = B.g, w = B.w, lx = mouse.x - r.left; g.clearRect(0, 0, w, B.h);
      S.forEach(function (s, i) {
        var pts = [], T = (t - s.t0) / 1000, live = s.amp && T < 3.6 && !still(), hz = [5.2, 6.4, 7.6, 9.4, 10.8][i];
        for (var x = 0; x <= w; x += 14) {
          var u = x / w, y = 0;
          if (s.held) { var p = clamp(s.x / w, .03, .97); y = s.d * (u < p ? u / p : (1 - u) / (1 - p)); }
          else if (live) for (var h = 1; h <= 7; h++) y += s.amp * 2 / (h * h * Math.PI * Math.PI * s.p * (1 - s.p)) * Math.sin(h * Math.PI * s.p) * Math.sin(h * Math.PI * u) * Math.cos(2 * Math.PI * hz * h * T) * Math.exp(-(1.25 + .55 * h) * T);
          pts.push([x, s.y + y]);
        }
        var th = [6.4, 4.2, 3, 1.7, 1.2][i], gl = g.createLinearGradient(0, 0, w, 0), c = clamp(lx / w, .02, .98);
        gl.addColorStop(0, "#6d5325"); gl.addColorStop(Math.max(0, c - .3), "#a88443"); gl.addColorStop(c, "#fff1cc"); gl.addColorStop(Math.min(1, c + .3), "#a88443"); gl.addColorStop(1, "#6d5325");
        function trace(dy) { g.beginPath(); g.moveTo(pts[0][0], pts[0][1] + dy); for (var k = 1; k < pts.length - 1; k++) g.quadraticCurveTo(pts[k][0], pts[k][1] + dy, (pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2 + dy); g.lineTo(w, pts[pts.length - 1][1] + dy); }
        g.lineCap = "butt"; g.strokeStyle = "rgba(0,9,6,.6)"; g.lineWidth = th * 1.5; trace(th * 1.4 + 3); g.stroke();
        s.glow *= Math.exp(-2.2 * dt); if (s.glow > .02) { g.strokeStyle = "rgba(255,226,160," + (.2 * s.glow).toFixed(3) + ")"; g.lineWidth = th + 16 * s.glow; trace(0); g.stroke(); }
        g.strokeStyle = gl; g.lineWidth = th; trace(0); g.stroke();
        if (th > 2) { g.strokeStyle = "rgba(60,40,8,.55)"; g.lineWidth = th * .3; trace(th * .34); g.stroke(); g.strokeStyle = "rgba(255,250,230,.7)"; g.lineWidth = Math.max(.6, th * .14); trace(-th * .22); g.stroke(); }
      });
    });
  });

  /* ------------------------------------------------------------ the routine: a dial with a click every fifteen degrees */
  part(function () {
    var dial = $("#dial"), plate = $(".dial-plate", dial), sheen = $(".dial-sheen", dial), items = $$(".steps li", top); if (!dial) return;
    var A = [0, 0], goal = 0, mine = false, held = false, step = 0, notch = 0, last = null;
    function name(i) { return $(".step-t", items[i]).textContent; }
    function show(i) { if (i === step) return; step = i; items.forEach(function (li, k) { li.classList.toggle("is-on", k === i); $(".step-t", li).setAttribute("aria-expanded", String(k === i)); }); dial.setAttribute("aria-valuenow", i + 1); dial.setAttribute("aria-valuetext", name(i)); }
    function to(i) { var d = ((i - step) % 4 + 6) % 4 - 2; goal = Math.round(goal / 90) * 90 - d * 90; }
    items.forEach(function (li, i) { $(".step-t", li).addEventListener("click", function () { mine = true; to(i); show(i); buzz(8); }); });
    dial.addEventListener("keydown", function (e) { var d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); mine = true; var n = (step + d + 4) % 4; to(n); show(n); });
    function ang(s) { var r = dial.getBoundingClientRect(); return Math.atan2(s.y - r.top - r.height / 2, s.x - r.left - r.width / 2) * 180 / Math.PI; }
    drag(dial, {
      start: function (s) { held = true; mine = true; s.a = ang(s); s.va = 0; dial.classList.add("is-held"); A[1] = 0; s.ts = performance.now(); },
      move: function (s) { var n = ang(s), d = ((n - s.a + 540) % 360) - 180, now = performance.now(); A[0] += d; s.va = lerp(s.va, d / Math.max(.004, (now - s.ts) / 1000), .35); s.ts = now; s.a = n; goal = A[0]; },
      end: function (s) { held = false; dial.classList.remove("is-held"); if (s.far < 6) { var n = (step + 1) % 4; to(n); return; } var v = s.vx || s.vy ? clamp(s.va, -1400, 1400) : 0; A[1] = v; goal = Math.round((A[0] + v * .26) / 90) * 90; }
    });
    jobs.push(function (t, dt) {
      var r = seen(dial); if (!r) return;
      if (!mine && !still()) { var q = dial.closest(".st").getBoundingClientRect(), p = clamp((H * .62 - q.top) / (q.height + H * .1), 0, .999); goal = -90 * Math.floor(p * 4); }
      if (!held) ease(A, goal, 38, still() ? 1 : dt);
      if (Math.abs(A[0] - goal) < .02 && Math.abs(A[1]) < .1 && !held) { A[0] = goal; A[1] = 0; }
      var n = Math.round(A[0] / 15); if (n !== notch) { notch = n; if (held || Math.abs(A[1]) > 20) { tick(n % 6 ? .7 : 1.5); if (mine) buzz(n % 6 ? 3 : 9); } }
      show(((Math.round(-A[0] / 90) % 4) + 4) % 4);
      if (last !== A[0]) { last = A[0]; plate.style.transform = "rotate(" + A[0].toFixed(3) + "deg)"; }
      if (fine && mouse.on && mouse.x > r.left && mouse.x < r.right && mouse.y > r.top && mouse.y < r.bottom) { var k = Math.round(20 + (mouse.x / W - .3) * 46 + (mouse.y / H - .5) * 24); if (sheen._k !== k) { sheen._k = k; sheen.style.setProperty("--sheen", k + "deg"); } }
    });
  });

  /* ------------------------------------------------------------ the band: throw the words */
  part(function () {
    var band = $("#band"), rows = $$(".band-track", band).map(function (tr, i) { return { el: tr, one: $("span", tr), w: 0, x: 0, way: i ? 1 : -1, skew: [0, 0] }; }), v = 0, held = false; if (!band) return;
    sizes.push(function () { rows.forEach(function (r) { while (r.el.children.length > 1) r.el.lastChild.remove(); r.w = r.one.offsetWidth; for (var i = 0, n = Math.ceil(W * 1.2 / Math.max(1, r.w)) + 1; i < n; i++) r.el.appendChild(r.one.cloneNode(true)); }); });
    drag(band, { start: function () { held = true; v = 0; band.classList.add("is-held"); }, move: function (s) { rows.forEach(function (r) { r.x += s.dx * -r.way * (r.way < 0 ? 1 : .7); }); v = s.vx; }, end: function (s) { held = false; band.classList.remove("is-held"); v = clamp(s.vx, -5200, 5200); if (Math.abs(v) > 700) buzz(10); } });
    jobs.push(function (t, dt) {
      if (!seen(band)) return;
      if (!held) v *= Math.exp(-1.5 * dt);
      rows.forEach(function (r) {
        if (!r.w) return; if (!held) r.x += (v * -r.way * (r.way < 0 ? 1 : .7)) * dt; if (!still()) r.x += r.way * (30 + Math.abs(V) * .16) * dt;
        r.x = ((r.x % r.w) - r.w) % r.w; ease(r.skew, clamp((held ? v : v) * -r.way * .0042, -13, 13), 60, dt);
        r.el.style.transform = "translate3d(" + r.x.toFixed(1) + "px,0,0) skewX(" + (-r.skew[0]).toFixed(2) + "deg)";
      });
    });
  });

  /* ------------------------------------------------------------ house rules: the glass over the fine print, the seal that turns the light */
  part(function () {
    var desk = $("#desk"), paper = $(".rx-paper", desk), loupe = $("#loupe"), glass = $(".loupe-glass", loupe), view = $(".loupe-view", loupe); if (!desk) return;
    $$(".micro span", paper).forEach(function (m) { m.textContent = new Array(4).join(m.textContent); });
    var Z = 2.5, copy = paper.cloneNode(true), P = { x: [0, 0], y: [0, 0], tx: 0, ty: 0 }, D = null, held = false, mine = false, toured = 0, tx = [0, 0], ty = [0, 0], q = 0;
    copy.removeAttribute("role"); copy.removeAttribute("aria-label"); view.appendChild(copy);
    sizes.push(function () { D = { w: desk.offsetWidth, h: desk.offsetHeight, l: paper.offsetLeft, t: paper.offsetTop, pw: paper.offsetWidth, ph: paper.offsetHeight, r: glass.offsetWidth / 2 }; view.style.width = D.w + "px"; view.style.height = D.h + "px"; copy.style.left = D.l + "px"; copy.style.top = D.t + "px"; copy.style.width = D.pw + "px"; if (!mine) { P.tx = D.l + D.pw * .93; P.ty = D.t + D.ph * .62; P.x[0] = P.tx + 60; P.y[0] = P.ty; } });
    drag(glass, { start: function (s) { held = mine = true; desk.classList.add("is-held"); buzz(6); }, move: function (s) { P.tx += s.dx; P.ty += s.dy; }, end: function () { held = false; desk.classList.remove("is-held"); P.tx = clamp(P.tx, 0, D.w); P.ty = clamp(P.ty, 0, D.h); } });
    paper.addEventListener("click", function (e) { var r = desk.getBoundingClientRect(); mine = true; P.tx = e.clientX - r.left; P.ty = e.clientY - r.top; buzz(5); });
    jobs.push(function (t, dt) {
      var r = seen(desk); if (!r || !D) return;
      if (!mine && !still() && r.top < H * .45) { if (!toured) toured = t; var k = (t - toured - 500) / 3400; if (k > 0 && k < 1) { var e = smooth(k); P.tx = D.l + D.pw * lerp(.12, .9, e); P.ty = D.t + D.ph * (.215 + .02 * (1 - e)); } else if (k >= 1) { P.tx = D.l + D.pw * .9; P.ty = D.t + D.ph * .56; } }
      ease(P.x, P.tx, held ? 420 : mine ? 60 : 24, dt); ease(P.y, P.ty, held ? 420 : mine ? 60 : 24, dt);
      loupe.style.transform = "translate3d(" + P.x[0].toFixed(1) + "px," + P.y[0].toFixed(1) + "px,0)";
      view.style.transform = "translate3d(" + (D.r - Z * P.x[0]).toFixed(1) + "px," + (D.r - Z * P.y[0]).toFixed(1) + "px,0) scale(" + Z + ")";
      var ax = 0, ay = 0; if (mouse.on && !still()) { ax = clamp((mouse.x - r.left) / r.width - .5, -.7, .7) * 13; ay = clamp((mouse.y - r.top) / r.height - .5, -.7, .7) * -10; } else if (!still()) { ax = Math.sin(t * .0006) * 4; ay = clamp((r.top + r.height / 2 - H / 2) / H, -1, 1) * 9; }
      ease(tx, ax, 22, dt); ease(ty, ay, 22, dt); var key = Math.round(tx[0] * 20) * 1000 + Math.round(ty[0] * 20); if (key !== q) { q = key; paper.style.setProperty("--tx", tx[0].toFixed(2)); paper.style.setProperty("--ty", ty[0].toFixed(2)); copy.style.setProperty("--tx", tx[0].toFixed(2)); copy.style.setProperty("--ty", ty[0].toFixed(2)); }
    });
  });

  /* ------------------------------------------------------------ the handover: hands, a thread of light to pull, a rosette to wind */
  part(function () {
    var sec = $("#handover"), stage = $(".hand-stage", sec), hands = $(".hands", sec), pair = $$(".hand", sec), cv = $("#thread"), rc = $("#rosette"); if (!sec) return;
    var B = null, C = null, t_ = -1, met = false, pull = { x: [0, 0], y: [0, 0], on: false, let: 0, ax: 0, ay: 0 }, wind = [0, 0], turn = 0, was = "", hot = 0, drawn = false;
    new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { sec.classList.add("is-near"); o.disconnect(); } }, { rootMargin: "120% 0px" }).observe(sec);
    sizes.push(function () { B = board(cv, 1.5); C = board(rc, W < 861 ? 1.5 : 1.25); was = ""; });
    function tips() { var r = pair[0].getBoundingClientRect(), q = pair[1].getBoundingClientRect(), s = cv.getBoundingClientRect(); return { ax: r.right - r.width * .021 - s.left, ay: r.top + r.height * .735 - s.top, bx: q.left + q.width * .021 - s.left, by: q.top + q.height * .335 - s.top }; }
    drag(stage, { start: function (s, e) { if (e.target.closest("a,button")) return false; s.mode = null; }, move: function (s) { if (!s.mode) { var p = tips(), r = cv.getBoundingClientRect(); s.mode = Math.hypot(s.x0 - r.left - (p.ax + p.bx) / 2, s.y0 - r.top - (p.ay + p.by) / 2) < 210 ? "thread" : "wind"; } if (s.mode === "wind") { wind[1] += 0; turn += s.dx * .0042; s.w = s.vx * .0042; if (Math.floor(turn * 9) !== s.n) { s.n = Math.floor(turn * 9); tick(.5); buzz(2); } } }, end: function (s) { if (s.mode === "wind") wind[1] = clamp(s.w || 0, -7, 7); } });
    jobs.push(function (t, dt) {
      var r = seen(sec); if (!r || !B) return;
      var span = Math.max(1, sec.offsetHeight - H), p = still() ? 1 : clamp(-r.top / span + .12, 0, 1.12), k = smooth(clamp(p / .66, 0, 1));
      if (Math.abs(k - t_) > .0004) { t_ = k; hands.style.setProperty("--t", k.toFixed(4)); }
      if (met !== (k > .975)) { met = !met; sec.classList.toggle("is-met", met); if (met) { hot = 1; pluck(147, .6); setTimeout(function () { pluck(220, .5); }, 90); buzz(18); } }
      hot *= Math.exp(-1.1 * dt);
      if (mouse.on) pair.forEach(function (h) { var q = h.getBoundingClientRect(), x = Math.round((mouse.x - q.left) / 8) * 8, y = Math.round((mouse.y - q.top) / 8) * 8, key = x + "," + y; if (h._k !== key) { h._k = key; h.style.setProperty("--hx", x + "px"); h.style.setProperty("--hy", y + "px"); } });
      /* the thread */
      var T = tips(), cx = (T.ax + T.bx) / 2, cy = (T.ay + T.by) / 2, sr = cv.getBoundingClientRect(), mx = mouse.x - sr.left - cx, my = mouse.y - sr.top - cy, d = Math.hypot(mx, my), can = met && mouse.on && !still();
      if (pull.on) { if (!can || d > Math.min(W * .3, 330)) { pull.on = false; pull.let = t; pull.ax = pull.x[0]; pull.ay = pull.y[0]; hot = 1; pluck(262 - Math.min(110, d * .3), .9); buzz(12); } }
      else if (can && d < 70 && t - pull.let > 350) { pull.on = true; tick(1); }
      if (pull.on) { ease(pull.x, mx, 260, dt); ease(pull.y, my, 260, dt); }
      else { var e = (t - pull.let) / 1000, m = Math.exp(-3.1 * e) * Math.cos(e * 34); pull.x[0] = pull.ax * m; pull.y[0] = pull.ay * m; pull.x[1] = pull.y[1] = 0; }
      var g = B.g, a = smooth((k - .62) / .36), moving = pull.on || t - pull.let < 1900 || hot > .02 || a > 0 && a < 1 || !drawn; 
      if (a > .001 && moving) {
        drawn = true; g.clearRect(0, 0, B.w, B.h); g.lineCap = "round"; g.globalCompositeOperation = "lighter";
        var len = Math.hypot(pull.x[0], pull.y[0]), R = 90 + 170 * hot + len * .3, m2 = g.createRadialGradient(cx, cy, 0, cx, cy, R); m2.addColorStop(0, "rgba(255,232,178," + (.5 * a + .3 * hot).toFixed(3) + ")"); m2.addColorStop(.18, "rgba(255,214,140," + (.2 * a).toFixed(3) + ")"); m2.addColorStop(1, "rgba(255,214,140,0)"); g.fillStyle = m2; g.fillRect(cx - R, cy - R, R * 2, R * 2);
        for (var i = 0; i < 9; i++) { var o = (i - 4) / 4, w = 1 + o * .16, qx = cx + pull.x[0] * w * 1.0 + o * 5, qy = cy + pull.y[0] * w + o * (6 + 20 * a) * (1 - Math.min(1, len / 160)); g.beginPath(); g.moveTo(T.ax, T.ay); if (len > 14) { g.quadraticCurveTo(lerp(T.ax, qx, .82), lerp(T.ay, qy, .96), qx, qy); g.quadraticCurveTo(lerp(T.bx, qx, .82), lerp(T.by, qy, .96), T.bx, T.by); } else g.quadraticCurveTo(qx, qy, T.bx, T.by); g.strokeStyle = "rgba(255," + (236 - Math.abs(o) * 26 | 0) + "," + (190 - Math.abs(o) * 70 | 0) + "," + ((.62 - Math.abs(o) * .42) * a).toFixed(3) + ")"; g.lineWidth = i === 4 ? 1.8 : .8; g.stroke(); }
        g.globalCompositeOperation = "source-over";
      } else if (a <= .001 && drawn) { drawn = false; g.clearRect(0, 0, B.w, B.h); }
      /* the rosette */
      turn += wind[1] * dt; wind[1] *= Math.exp(-1.5 * dt); var key2 = (p * 260 | 0) + "|" + turn.toFixed(3); if (key2 === was) return; was = key2;
      var c = C.g, cw = C.w, hw = cw / 2, grow = smooth(p / .8), lines = W < 861 ? 26 : 40; c.clearRect(0, 0, cw, cw); c.lineWidth = .8;
      for (var n = 0; n < lines; n++) {
        var f = n / (lines - 1), fold = 12, amp = (.05 + .11 * Math.sin(f * Math.PI)) * grow, rad = (.2 + .72 * f) * (.72 + .28 * grow), ph = turn * (1 + f * 5) * .5 + p * 1.3 + f * Math.PI * (2 + 1.5 * Math.sin(turn * .6)); c.beginPath();
        for (var s = 0; s <= 240; s++) { var th = s / 240 * Math.PI * 2, rr = hw * clamp(rad + amp * Math.cos(fold * th + ph) * (n % 2 ? 1 : -1), 0, .995), x = hw + rr * Math.cos(th + turn * .12), y = hw + rr * Math.sin(th + turn * .12); s ? c.lineTo(x, y) : c.moveTo(x, y); }
        c.strokeStyle = "rgba(230,203,147," + (.09 + .24 * grow * (1 - Math.abs(f - .55))).toFixed(3) + ")"; c.stroke();
      }
    });
  });

  /* ------------------------------------------------------------ the coin */
  part(function () {
    var box = $("#coin"), cv = $("canvas", box), btn = $(".coin-flip", box), say = $(".coin-said", box), sh = $(".coin-shadow", box); if (!box) return;
    var N = 30, F = [], ok = false, asked = false, B = null, fly = null, at = 0, lift = [0, 0], held = false, last = "", run = 0, best = 0, wob = 0, tw = 0;
    function load() { if (asked) return; asked = true; var left = N; for (var i = 0; i < N; i++) (function (i) { var m = new Image(); m.onload = function () { F[i] = m; if (!--left || i === 0) last = ""; ok = !left; }; m.src = "/stone/coin/" + (i < 10 ? "0" : "") + i + ".avif?1"; })(i); }
    new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { load(); o.disconnect(); } }, { rootMargin: "140% 0px" }).observe(box);
    sizes.push(function () { B = board(cv, 2); last = ""; });
    try { best = +sessionStorage.getItem("rxt-coin") || 0; } catch (e) {}
    function flip(power) {
      if (fly || !ok) return; var face = Math.random() < .5 ? 0 : 15, turns = Math.round(3 + power * 4), from = ((Math.round(at) % N) + N) % N, dur = still() ? .01 : .95 + power * .55;
      fly = { t0: performance.now(), dur: dur, from: from, go: turns * N + ((face - from + N) % N), h: Math.min(H * .5, 190 + power * 260), h0: lift[0], face: face }; say.style.opacity = 0; pluck(880, .35); buzz(10);
    }
    btn.addEventListener("click", function (e) { if (!e.detail) flip(.5); });
    drag(btn, { start: function () { if (fly) return false; held = true; load(); }, move: function (s) { lift[0] = clamp((s.y0 - s.y) * .7, -26, H * .3); lift[1] = 0; }, end: function (s) { held = false; flip(s.far < 8 ? .45 : clamp(-s.vy / 2200, .12, 1)); } });
    jobs.push(function (t, dt) {
      var r = seen(box); if (!r || !B || !F[0]) return;
      if (fly) {
        var k = (t - fly.t0) / 1000 / fly.dur;
        if (k >= 1) { at = fly.face; lift[0] = 0; lift[1] = 0; wob = 1; tw = t; var good = fly.face === 0; run = good ? run + 1 : 0; if (run > best) { best = run; try { sessionStorage.setItem("rxt-coin", best); } catch (e) {} } fly = null; tick(2); pluck(660, .5); buzz([16, 40, 6]);
          say.firstElementChild.textContent = good ? (run > 1 ? "Post. That's " + run + " in a row" + (best > run ? ", and your best is " + best : ", your best run") + "." : "Post. Flick it again for a run.") : (best > 1 ? "Wait. Your best run is " + best + "." : "Wait. Flick it again."); say.style.opacity = 1; }
        else { at = fly.from + fly.go * k; lift[0] = fly.h0 * (1 - k) + 4 * fly.h * k * (1 - k); }
      } else if (!held) ease(lift, 0, 90, dt);
      var w = wob ? Math.exp(-3.2 * (t - tw) / 1000) * Math.sin((t - tw) / 46) * 1.7 : 0; if (wob && t - tw > 1500) wob = 0;
      var f = ((Math.round(at + w) % N) + N) % N, tilt = mouse.on && !fly && !still() ? clamp((mouse.x - r.left - r.width / 2) / W, -.5, .5) * 7 : 0;
      cv.style.transform = "translate3d(0," + (-lift[0]).toFixed(1) + "px,0) rotate(" + tilt.toFixed(2) + "deg) scale(" + (1 + lift[0] * .00022).toFixed(4) + ")"; sh.style.transform = "scale(" + (1 - clamp(lift[0] / 900, 0, .5)).toFixed(3) + ")"; sh.style.opacity = 1 - clamp(lift[0] / 520, 0, .7);
      if (last === f || !F[f]) return; last = f; B.g.clearRect(0, 0, B.w, B.h); B.g.drawImage(F[f], 0, 0, B.w, B.h);
    });
  });

  /* ------------------------------------------------------------ slide to sign in (the button beside it does the same) */
  part(function () {
    var box = $("#slide"), cap = $(".slide-cap", box), fill = $(".slide-fill", box), word = $(".slide-word", box), link = $("[data-signin]"); if (!box) return;
    var x = [0, 0], max = 1, held = false, n = 0, was = -1; sizes.push(function () { max = Math.max(1, box.clientWidth - cap.offsetWidth - 4); });
    drag(box, { start: function (s) { held = true; s.off = x[0]; box.classList.add("is-held"); buzz(6); }, move: function (s) { x[0] = clamp(s.off + s.x - s.x0, 0, max); x[1] = 0; var k = Math.floor(x[0] / max * 14); if (k !== n) { n = k; tick(.6); buzz(3); } }, end: function () { held = false; box.classList.remove("is-held"); if (x[0] > max * .9) { pluck(392, .8); setTimeout(function () { pluck(587, .7); }, 110); buzz([12, 30, 24]); link.click(); } } });
    jobs.push(function (t, dt) { if (!seen(box)) return; if (!held) ease(x, 0, 60, dt); if (Math.abs(x[0] - was) < .05) return; was = x[0]; cap.style.transform = "translate3d(" + x[0].toFixed(1) + "px,0,0) rotate(" + (x[0] / max * 0).toFixed(1) + "deg)"; fill.style.width = 90 + x[0] + "px"; word.style.opacity = 1 - clamp(x[0] / max * 1.7, 0, 1); });
  });

  /* ------------------------------------------------------------ the gold rule: where you are, and a way to run the page under your thumb */
  part(function () {
    var rule = $("#rule"), secs = $$("[data-name]", top), cv = doc.createElement("canvas"), B = null, marks = [], held = false, hover = -1, was = "", wave = [0, 0], n = 0; if (!rule) return;
    rule.appendChild(cv); secs.forEach(function (s) { if (!s.id) s.id = "s-" + marks.length; var a = doc.createElement("a"); a.href = "#" + s.id; a.innerHTML = "<span></span>"; a.firstChild.textContent = s.dataset.name; rule.appendChild(a); marks.push({ s: s, a: a, p: 0 }); });
    var end = function () { return Math.max(1, root.scrollHeight - H); };
    sizes.push(function () { B = rule.offsetWidth ? board(cv, 2) : null; marks.forEach(function (m) { m.p = clamp((m.s.getBoundingClientRect().top + window.scrollY) / end(), 0, 1); m.a.style.top = m.p * 100 + "%"; }); was = ""; });
    rule.addEventListener("pointermove", function (e) { hover = e.clientY - rule.getBoundingClientRect().top; }); rule.addEventListener("pointerleave", function () { hover = -1; });
    var moved = false;
    drag(rule, { start: function () { held = true; moved = false; }, move: function (s) { if (s.far < 5) return; moved = true; rule.classList.add("is-held"); var r = rule.getBoundingClientRect(), p = clamp((s.y - r.top) / r.height, 0, 1); hover = p * r.height; window.scrollTo(0, p * end()); var k = Math.floor(p * 60); if (k !== n) { n = k; tick(.5); } }, end: function () { held = false; setTimeout(function () { rule.classList.remove("is-held"); moved = false; }, 60); } });
    rule.addEventListener("click", function (e) { var a = e.target.closest("a"); if (moved) { e.preventDefault(); return; } if (!a) return; e.preventDefault(); doc.getElementById(a.hash.slice(1)).scrollIntoView({ behavior: still() ? "auto" : "smooth" }); });
    jobs.push(function (t, dt) {
      if (!B) return; var p = clamp(Y / end(), 0, 1); ease(wave, hover >= 0 ? 1 : 0, 60, dt); var key = Math.round(p * 1500) + "|" + Math.round(hover) + "|" + Math.round(wave[0] * 50) + body.classList.contains("on-paper-mid"); if (key === was) return; was = key;
      var g = B.g, h = B.h, w = B.w, c = 72; g.clearRect(0, 0, w, h); g.strokeStyle = g.fillStyle = getComputedStyle(rule).color;
      for (var i = 0; i <= c; i++) { var y = 1 + i / c * (h - 2), big = marks.some(function (m) { return Math.abs(m.p * h - y) < h / c / 2; }), near = hover >= 0 ? Math.exp(-Math.pow((y - hover) / 26, 2)) * wave[0] : 0, here = Math.exp(-Math.pow((y - p * h) / 9, 2)), len = (big ? 15 : 7) + near * 22 + here * 14; g.globalAlpha = clamp((big ? .85 : .4) + near * .5 + here * .6, 0, 1); g.lineWidth = big ? 1.4 : 1; g.beginPath(); g.moveTo(w, y); g.lineTo(w - len, y); g.stroke(); }
      g.globalAlpha = 1;
      if (held) marks.forEach(function (m) { m.a.classList.toggle("is-near", Math.abs(m.p * h - hover) < 14); });
    });
  });

  /* ------------------------------------------------------------ buttons lean to the hand, and catch the light */
  part(function () {
    var list = $$(".btn", top).concat($$(".header .btn")).map(function (b) { return { el: b, x: [0, 0], y: [0, 0], was: "" }; });
    list.forEach(function (b) { b.el.addEventListener("pointermove", function (e) { var r = b.el.getBoundingClientRect(); b.el.style.setProperty("--mx", (e.clientX - r.left).toFixed(0) + "px"); }); });
    if (!fine) return;
    jobs.push(function (t, dt) {
      if (still()) return;
      list.forEach(function (b) {
        var r = b.el.getBoundingClientRect(); if (!r.width || r.bottom < 0 || r.top > H) return;
        var cx = r.left + r.width / 2 - b.x[0], cy = r.top + r.height / 2 - b.y[0], dx = mouse.x - cx, dy = mouse.y - cy, near = mouse.on && Math.abs(dx) < r.width / 2 + 34 && Math.abs(dy) < r.height / 2 + 30;
        ease(b.x, near ? dx * .22 : 0, 120, dt); ease(b.y, near ? dy * .3 : 0, 120, dt); var k = b.x[0].toFixed(1) + "px," + b.y[0].toFixed(1) + "px"; if (k !== b.was) { b.was = k; b.el.style.translate = b.x[0].toFixed(1) + "px " + b.y[0].toFixed(1) + "px"; }
      });
    });
  });

  /* ------------------------------------------------------------ the bar on top, the tone under it, the clock */
  part(function () {
    var secs = $$("[data-tone]", top), ist = $("[data-ist]"), lastY = 0, sec = -1;
    jobs.push(function (t) {
      body.classList.toggle("scrolled", Y > 30);
      if (Math.abs(Y - lastY) > 8) { body.classList.toggle("bar-up", Y > lastY && Y > 260); lastY = Y; }
      var hd = false, mid = false; secs.forEach(function (s) { var r = s.getBoundingClientRect(), p = s.dataset.tone === "paper"; if (r.top <= 38 && r.bottom > 38) hd = p; if (r.top <= H / 2 && r.bottom > H / 2) mid = p; });
      body.classList.toggle("on-paper", hd); body.classList.toggle("on-paper-mid", mid);
      var n = Math.floor(Date.now() / 1000); if (ist && n !== sec) { sec = n; ist.textContent = new Date().toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit" }) + " IST"; }
    });
    $$('a[href^="#"]', top).forEach(function (a) { if (a.hasAttribute("data-signin") || a.hash.indexOf("#/") === 0 || !a.hash) return; a.addEventListener("click", function (e) { var el = doc.getElementById(a.hash.slice(1)); if (!el) return; e.preventDefault(); el.scrollIntoView({ behavior: still() ? "auto" : "smooth" }); }); });
  });

  /* ------------------------------------------------------------ the loop */
  function measure() { if (!body.classList.contains("landing")) return; W = window.innerWidth; H = window.innerHeight; Y = window.scrollY; sizes.forEach(function (f) { try { f(); } catch (e) {} }); }
  var tm; window.addEventListener("resize", function () { if (window.innerWidth === W && !fine) { H = window.innerHeight; return; } clearTimeout(tm); tm = setTimeout(measure, 120); });
  window.addEventListener("pointermove", function (e) { mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = true; mouse.t = performance.now(); }, { passive: true });
  window.addEventListener("pointerdown", function (e) { mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = true; mouse.t = performance.now(); }, { passive: true });
  ["pointerup", "pointercancel"].forEach(function (n) { window.addEventListener(n, function (e) { if (e.pointerType !== "mouse") mouse.on = false; }); });
  root.addEventListener("pointerleave", function () { mouse.on = false; });
  var before = 0, wasOn = false;
  function frame(t) {
    requestAnimationFrame(frame);
    var on = body.classList.contains("landing") && !doc.hidden; if (!on) { wasOn = false; return; } if (!wasOn) { wasOn = true; before = t; measure(); }
    var dt = clamp((t - before) / 1000, .001, .05); before = t; var y = window.scrollY; V = lerp(V, (y - Y) / dt, .25); Y = y;
    for (var i = 0; i < jobs.length; i++) { try { jobs[i](performance.now(), dt); } catch (e) { if (!jobs[i].bad) { jobs[i].bad = 1; if (window.console) console.warn("stone:", e); } } }
  }
  requestAnimationFrame(frame);
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(measure);
  window.addEventListener("load", function () { setTimeout(measure, 60); });
  if ("ResizeObserver" in window) { var h0 = 0; new ResizeObserver(function () { var h = root.scrollHeight; if (Math.abs(h - h0) > 4) { h0 = h; clearTimeout(tm); tm = setTimeout(measure, 160); } }).observe(top); }
})();
