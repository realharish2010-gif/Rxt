// Fresh print: the movement of the sections below the opening. Decoration only: every word, link and button works without this file.
//  - the header takes the ink of the sheet under it
//  - engraved titles come off two plates when they arrive (sections.css)
//  - the formula: a lamp goes over the paper. It follows the mouse or a finger; left alone, it follows the scroll from weight to weight
//  - the routine: one post goes through the press in four passes, one per step
//  - house rules: the crumpled note smooths flat with the scroll; press and hold to crumple it again; touch a rule to find it on the note
//  - the ending: the living line runs in and engraves the last rosette (only where look/sheets.js doesn't draw the whole note)
//  - the sheet of the formula darkens while its lamp is lit
// Each part rests while it is off the screen. People who ask for less motion get every sheet finished (the lamp still answers to their hand).
(function () {
  "use strict";
  var body = document.body, root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), small = window.matchMedia("(max-width: 900px)");
  var still = reduce.matches || !("IntersectionObserver" in window);
  var landing = function () { return body.classList.contains("landing"); };
  var $ = function (s, el) { return (el || document).querySelector(s); }, all = function (s, el) { return [].slice.call((el || document).querySelectorAll(s)); };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var smooth = function (a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  function tip(text, after, inside) { var p = document.createElement("p"); p.className = "tip"; p.setAttribute("aria-hidden", "true"); p.textContent = text; if (inside) after.appendChild(p); else after.parentNode.insertBefore(p, after.nextSibling); }
  var parts = [];                                             // everything that moves with the scroll: { el, on, step(now) -> still moving? }

  // ------------------------------------------------------------ one loop for all of it
  var running = false;
  function loop(now) {
    var busy = false;
    if (landing() && !document.hidden) parts.forEach(function (p) { if (p.on && p.step(now)) busy = true; });
    running = busy; if (busy) requestAnimationFrame(loop);
  }
  function wake() { if (!running) { running = true; requestAnimationFrame(loop); } }
  function part(el, step, margin) {
    var p = { el: el, on: false, step: step };
    parts.push(p);
    if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { p.on = e[e.length - 1].isIntersecting; if (p.on) wake(); }, { rootMargin: margin || "10% 0px" }).observe(el); else p.on = true;
    return p;
  }
  window.addEventListener("scroll", wake, { passive: true });
  document.addEventListener("visibilitychange", wake);
  var sizers = [], sized = 0;
  function size() { sizers.forEach(function (f) { f(); }); wake(); }
  window.addEventListener("resize", function () { clearTimeout(sized); sized = setTimeout(size, 60); });
  if (window.ResizeObserver) { var hh = 0; new ResizeObserver(function (e) { var h = Math.round(e[0].contentRect.height); if (h !== hh) { hh = h; clearTimeout(sized); sized = setTimeout(size, 60); } }).observe($("main.hero")); }
  function top(el) { return el.getBoundingClientRect().top; }
  function near(el, fn, margin) {                             // runs once, when the reader is about a screen away
    if (!("IntersectionObserver" in window)) { fn(); return; }
    var io = new IntersectionObserver(function (e) { if (e[e.length - 1].isIntersecting && landing()) { io.disconnect(); fn(); } }, { rootMargin: margin || "120% 0px" }); io.observe(el);
  }

  // ------------------------------------------------------------ the header, and the titles
  var sheets = all("[data-sheet]");
  function header() { var line = 31, now = "note"; sheets.forEach(function (s) { if (top(s) <= line) now = s.getAttribute("data-sheet"); }); if (body.getAttribute("data-sheet") !== now) body.setAttribute("data-sheet", now); return false; }
  parts.push({ on: true, step: header });
  if (!still) {
    root.classList.add("sheets-live");
    var printed = function (es, io) { es.forEach(function (e) { if (e.isIntersecting) { ($("[data-cut]", e.target) || e.target.closest("[data-cut]") || e.target).classList.add("inked"); io.unobserve(e.target); } }); };
    var ink = new IntersectionObserver(printed, { rootMargin: "0px 0px -16% 0px", threshold: 0.15 }), low = new IntersectionObserver(printed, { threshold: 0.5 });
    // the title beside the hands has no height of its own and its big word sits low on a held sheet: the word itself is watched, so it prints when it is seen, and after a jump down the page too
    all("[data-cut], .den").forEach(function (h) { if (h.closest(".handover-copy")) low.observe($(".cut", h) || h); else ink.observe(h.closest(".reels-head") || h); });
  }

  // ------------------------------------------------------------ the formula and its lamp
  var formula = $(".chapter--formula");
  if (formula) near(formula, function () {
    tip(fine && !small.matches ? "The lamp follows your mouse" : "The lamp follows your finger", $(".note", formula));
    var from = $(".formula-in", formula), dens = all(".den", from), lamp = document.createElement("div");
    lamp.className = "lamp"; lamp.setAttribute("aria-hidden", "true");
    lamp.innerHTML = '<div class="lamp-disc"><div class="lamp-in"></div></div><div class="lamp-rim"></div>';
    var disc = lamp.firstChild, inner = disc.firstChild, rim = lamp.lastChild, copy = from.cloneNode(true);
    all("[id]", copy).forEach(function (n) { n.removeAttribute("id"); });
    all("[loading]", copy).forEach(function (n) { n.loading = "eager"; if (/words\/x/.test(n.src)) n.src = n.getAttribute("src").replace("words/x", "words/lit-x"); });
    all(".den", copy).forEach(function (d) { var t = document.createElement("em"); t.className = "lit"; t.textContent = d.getAttribute("data-lit"); $("dd", d).appendChild(t); });   // what the lamp says about each weight
    inner.appendChild(copy); formula.appendChild(lamp);
    var dusk = document.createElement("div"), shade = 0; dusk.className = "dusk"; dusk.setAttribute("aria-hidden", "true"); dusk.innerHTML = "<i></i>"; formula.insertBefore(dusk, formula.firstChild);
    var R = 0, W = 0, H = 0, path = [], x = 0, y = 0, tx = 0, ty = 0, s = 0, held = 0, hand = false, touch = false, down = false, last = 0;
    function measure() {
      W = formula.offsetWidth; H = formula.offsetHeight; if (!W) return;
      R = small.matches ? Math.round(clamp(W * 0.29, 96, 170)) : Math.round(clamp(W * 0.145, 150, 330));
      lamp.style.setProperty("--lamp-r", R + "px"); inner.style.width = W + "px"; inner.style.height = H + "px";
      var box = formula.getBoundingClientRect();
      path = [$(".w:nth-of-type(4)", from) || $(".statement", from)].concat(dens.map(function (d) { return $("dd", d); })).map(function (n) { var b = n.getBoundingClientRect(); return [b.left - box.left + b.width / 2, b.top - box.top + b.height / 2]; });
    }
    sizers.push(measure); measure();
    x = tx = path[0][0]; y = ty = path[0][1];
    var shut = null;
    function place() {                                        // it opens by a small step and a fade: the copy inside is never enlarged, so it stays cheap to draw
      var z = 0.84 + 0.16 * s, off = s < 0.012;
      if (off !== shut) { shut = off; lamp.style.visibility = off ? "hidden" : "visible"; } if (off) return;
      disc.style.transform = rim.style.transform = "translate3d(" + (x - R).toFixed(1) + "px," + (y - R).toFixed(1) + "px,0) scale(" + z.toFixed(4) + ")"; disc.style.opacity = rim.style.opacity = clamp(s * 1.6, 0, 1).toFixed(3);
      inner.style.transform = "translate3d(" + R + "px," + R + "px,0) scale(" + (1 / z).toFixed(4) + ") translate3d(" + (-x).toFixed(1) + "px," + (-y).toFixed(1) + "px,0)";
    }
    function aim(cx, cy) { var b = formula.getBoundingClientRect(); tx = cx - b.left; ty = cy - b.top; }
    function step(now) {
      var dt = clamp((now - last) / 1000 || 0.016, 0, 0.05); last = now;
      var t = top(formula), vh = window.innerHeight, want = 1;
      if (!still) dens.forEach(function (d, i) { var k = smooth(vh * 1.02, vh * 0.55, t + path[i + 1][1]).toFixed(3); if (d.k !== k) { d.k = k; d.style.setProperty("--in", k); } });
      if (!hand && now > held) {                              // left alone: from the statement to ×5, ×3, ×2, ×1, ×1, as the reader goes down
        if (still) { tx = path[1][0]; ty = path[1][1]; }
        else {
          var line = vh * 0.56 - t, b = path[path.length - 1][1], q = 0, n = path.length - 1;
          if (small.matches) { for (q = 0; q < n && path[q + 1][1] < line; q++); if (q < n) q += clamp((line - path[q][1]) / Math.max(1, path[q + 1][1] - path[q][1]), 0, 1); }
          else { var row = t + b; q = row > vh * 0.84 ? clamp(1 - (row - vh * 0.84) / (vh * 0.45), 0, 1) : 1 + (n - 1) * clamp((vh * 0.84 - row) / (vh * 0.46), 0, 1); }
          var i = Math.min(n - 1, Math.floor(q)), f = smooth(0.12, 0.88, q - i); tx = path[i][0] + (path[i + 1][0] - path[i][0]) * f; ty = path[i][1] + (path[i + 1][1] - path[i][1]) * f;
        }
      }
      want = t < vh * 0.62 && t + H > vh * 0.3 ? (down ? 2.6 : 1) : 0;
      var k = 1 - Math.exp(-dt / (hand ? 0.055 : 0.16)), dx = tx - x, dy = ty - y, ds = want - s;
      if (still) { x = tx; y = ty; s = want; } else { x += dx * k; y += dy * k; s += ds * (1 - Math.exp(-dt / 0.16)); }
      place();
      var dim = (clamp(s, 0, 1) * smooth(vh * -0.07, vh * -0.32, t)).toFixed(3); if (dim !== shade) { shade = dim; dusk.firstChild.style.opacity = dim; }      // not before the small red print has gone under the header
      return Math.abs(dx) + Math.abs(dy) > 0.3 || Math.abs(ds) > 0.002 || now < held;
    }
    part(formula, step, "0px");
    formula.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") { hand = true; aim(e.clientX, e.clientY); wake(); } }, { passive: true });
    formula.addEventListener("pointerleave", function () { hand = down = false; wake(); });
    formula.addEventListener("pointerdown", function (e) { if (e.pointerType === "mouse") { down = true; wake(); } });
    window.addEventListener("pointerup", function () { if (down) { down = false; wake(); } });
    // a finger: the lamp hangs just above it, also while the page scrolls under it
    ["touchstart", "touchmove"].forEach(function (n) { formula.addEventListener(n, function (e) { var f = e.touches[0]; hand = touch = true; aim(f.clientX, f.clientY - R * 0.72); wake(); }, { passive: true }); });
    ["touchend", "touchcancel"].forEach(function (n) { formula.addEventListener(n, function () { hand = touch = false; held = performance.now() + 1400; wake(); }, { passive: true }); });
  });

  // ------------------------------------------------------------ the routine: four passes
  var printing = $(".printing");
  if (printing && !still) {
    var passes = all(".pass", printing), steps = all(".steps-list li", printing), roller = $(".roller", printing), proof = $(".proof", printing);
    var ROLL = ["#7f5210", "#0f6b49", "#9c3f27", "#12261c"], ph = 0; sizers.push(function () { ph = proof.offsetHeight; });
    ph = proof.offsetHeight;
    part(printing, function () {
      var vh = window.innerHeight, at = -1, k0 = 0;
      steps.forEach(function (li, i) {
        var t = top(li), k = small.matches ? smooth(vh * 1.0, vh * 0.62, t) : smooth(vh * 0.62, vh * 0.06, t);
        if (k > 0 && k < 1) { at = i; k0 = k; }
        k = k.toFixed(4); if (li.k !== k) { li.k = k; li.style.setProperty("--k", k); passes[i].style.setProperty("--k", k); }
      });
      if (at < 0) roller.style.setProperty("--ro", 0);
      else { roller.style.setProperty("--ro", 1); roller.style.setProperty("--roll", ROLL[at]); roller.style.transform = "translate3d(0," + (k0 * ph).toFixed(1) + "px,0) scaleX(1.05)"; }
      return false;
    });
  }

  // ------------------------------------------------------------ the line sculptures as still pictures, where they can't be drawn in 3D (look/sculptures.js)
  window.rxtStatues = function () { all(".statue > i").forEach(function (i) { near(i, function () { i.style.backgroundImage = "url(/look/statues/" + /statue--(\w+)/.exec(i.parentElement.className)[1] + ".webp)"; }, "80% 0px"); }); };
  if (!root.classList.contains("lively")) window.rxtStatues();

  // ------------------------------------------------------------ the foil strip shifts only while it is on the screen
  var band = $(".band");
  if (band && !still) new IntersectionObserver(function (e) { band.classList.toggle("is-moving", e[e.length - 1].isIntersecting); }).observe(band);

  // ------------------------------------------------------------ house rules: the note
  var flatten = $(".flatten");
  if (flatten && !still) (function () {
    var N = 24, crisp = $(".crisp", flatten), box = $(".crisp-in", crisp), cv = $("canvas", crisp), g = cv.getContext("2d"), label = $(".rx-label", flatten), stage = $(".flatten-stage", flatten);
    var kind = small.matches ? "ph" : "pc", dim = kind === "ph" ? [1000, 562] : [1600, 900], frames = [], ready = false, shown = -1, at = 0, p = 0, press = 0, pressing = false, last = 0, tf = "";
    cv.width = dim[0]; cv.height = dim[1];
    if (small.matches) tip("Press and hold the note to crumple it", $(".rx-label-sign", label), true); else tip("Press and hold the note to crumple it", $(".rx-label-head span:nth-child(2)", label));
    near(flatten, function () {
      var queue = [], had = {}, going = 0, got = 0, again = {}; [8, 4, 2, 1].forEach(function (s) { for (var i = 0; i < N; i += s) if (!had[i]) { had[i] = 1; queue.push(i); } }); queue.splice(1, 0, N - 1);
      if (kind === "ph") queue = queue.filter(function (i) { return i % 2 === 0 || i === N - 1; });      // phones: every other picture is enough
      (function next() {
        while (going < 4 && queue.length) (function (i) {
          var im = new Image(), done = function (b) { going--; if (b) { frames[i] = b; got++; shown = -1; if (!ready && got > 3) { ready = true; crisp.classList.add("is-live"); } wake(); } else if (!again[i]) { again[i] = 1; setTimeout(function () { queue.push(i); next(); }, 1200); } next(); };
          going++; im.decoding = "async"; im.src = "/look/flat/" + kind + "-" + (i < 10 ? "0" : "") + i + ".avif";
          im.decode().then(function () { return window.createImageBitmap ? createImageBitmap(im) : im; }).then(done, function () { done(null); });
        })(queue.shift());
      })();
    }, "160% 0px");
    function whole(x) { var n = Math.round(x); for (var d = 0; d < N; d++) { if (frames[n - d]) return n - d; if (frames[n + d]) return n + d; } return n; }   // the nearest picture that is here (phones have every other one)
    var rest = 0, drop = 0;
    sizers.push(function () { var a = crisp.getBoundingClientRect(), b = stage.getBoundingClientRect(); drop = small.matches ? Math.max(0, b.height * 0.52 - (a.top - b.top + a.height / 2)) : 0; });
    function draw(x) {
      if (!ready) return;
      var lo = Math.floor(x), hi = lo + 1; while (lo > 0 && !frames[lo]) lo--; while (hi < N - 1 && !frames[hi]) hi++; if (!frames[lo]) lo = hi; if (hi > N - 1 || !frames[hi]) hi = lo;
      var f = hi > lo ? smooth(0.14, 0.86, (x - lo) / (hi - lo)) : 0, key = lo + f; if (Math.abs(key - shown) < 0.004) return; shown = key;
      g.globalCompositeOperation = "copy"; g.globalAlpha = 1 - f; g.drawImage(frames[lo], 0, 0, dim[0], dim[1]);
      if (f > 0.002) { g.globalCompositeOperation = "lighter"; g.globalAlpha = f; g.drawImage(frames[hi], 0, 0, dim[0], dim[1]); }
    }
    part(flatten, function (now) {
      var dt = clamp((now - last) / 1000 || 0.016, 0, 0.05), vh = window.innerHeight, t = top(flatten), room = Math.max(1, flatten.offsetHeight - stage.offsetHeight); last = now;
      var want = clamp((vh * 0.5 - t) / (vh * 0.5 + room * 0.62), 0, 1);
      p += (want - p) * (1 - Math.exp(-dt / 0.08)); press += ((pressing ? 1 : 0) - press) * (1 - Math.exp(-dt / (pressing ? 0.16 : 0.42)));
      var q = clamp(p * (1 - press * 0.62), 0, 1); at = q * (N - 1);
      var calm = Math.abs(want - p) < 0.003 && Math.abs((pressing ? 1 : 0) - press) < 0.01;                                    // once it stops it settles on a whole picture, so it is sharp at rest
      rest += ((calm ? 1 : 0) - rest) * (1 - Math.exp(-dt / (calm ? 0.12 : 0.05))); if (calm && rest > 0.99) rest = 1; at += (whole(at) - at) * rest;
      draw(at);
      var big = small.matches ? 1.34 : 1.1, sc = big + (1 - big) * smooth(0, 0.92, p) , mv = "translate3d(0," + (drop * (1 - smooth(0.2, 0.86, p))).toFixed(1) + "px,0) scale(" + sc.toFixed(4) + ")"; if (mv !== tf) box.style.transform = tf = mv;
      flatten.classList.toggle("is-flat", q > 0.985); stage.classList.toggle("is-read", p > 0.62);
      return Math.abs(want - p) > 0.0008 || Math.abs((pressing ? 1 : 0) - press) > 0.002 || calm && rest < 1;
    });
    box.addEventListener("pointerdown", function (e) { if (e.button) return; pressing = true; wake(); });
    ["pointerup", "pointercancel", "blur"].forEach(function (n) { window.addEventListener(n, function () { if (pressing) { pressing = false; wake(); } }); });
    box.addEventListener("dragstart", function (e) { e.preventDefault(); });
    all("[data-rule]", label).forEach(function (r) {
      var m = $(".mark--" + r.getAttribute("data-rule"), box), set = function (on) { return function () { m.classList.toggle("on", on); }; };
      r.addEventListener("pointerenter", set(true)); r.addEventListener("pointerleave", set(false)); r.addEventListener("pointerup", function (e) { if (e.pointerType !== "mouse") { m.classList.add("on"); setTimeout(set(false), 900); } });
    });
  })();

  // ------------------------------------------------------------ the ending: the last rosette
  var cta = $(".chapter--cta"), fin = cta && $(".finale", cta);
  function finale() {
    if (finale.done) return; finale.done = true;
    var css = getComputedStyle(root), GREEN = "#1c7a55", OCHRE = "#c08a36", RED = css.getPropertyValue("--plate-red").trim() || "#9c3f27", DARK = css.getPropertyValue("--plate-green").trim(), NOTE = css.getPropertyValue("--note").trim(), TAU = Math.PI * 2;
    var turns = all(".finale-turn", fin), a = $("canvas", turns[0]), b = $("canvas", turns[1]), line = $(".finale-line", fin), D = 0, S = 0, dpr = 1, W = 0, H = 0, START = 2.72, STEPS = 1500, cut = 0, t0 = 0, runs = false, ends = false;
    // [canvas, ink, strength, petals, strokes, inner, outer, scallop, lobes, twist, start]; the radius is 1 at the edge of the ring
    var SETS = [[b, GREEN, 0.85, 40, 12, 0.925, 0.995, 0, 6, 0, 0], [a, OCHRE, 0.85, 18, 24, 0.66, 0.91, 0.12, 18, 0.7, 0.4], [a, GREEN, 0.85, 12, 24, 0.50, 0.70, 0.12, 12, 1.0, 0]];
    function fit() {
      dpr = Math.min(small.matches ? 2 : 1.6, window.devicePixelRatio || 1); D = turns[0].offsetWidth; W = cta.clientWidth; H = cta.clientHeight; S = Math.min(small.matches ? 1200 : 1800, Math.round(D * dpr));
      [a, b].forEach(function (c) { c.width = c.height = S; }); line.width = Math.round(W * dpr); line.height = Math.round(H * dpr); cut = 0; if (ends || still) engrave(1);
    }
    function engrave(to) {
      var from = cut, till = Math.round(to * STEPS), i, j; if (till <= from) return;
      SETS.forEach(function (q) {
        var g = q[0].getContext("2d"), c = S / 2, k = S / 2, mid = (q[5] + q[6]) / 2, amp = (q[6] - q[5]) / 2; g.lineJoin = g.lineCap = "round"; g.strokeStyle = q[1]; g.globalAlpha = q[2]; g.lineWidth = Math.max(0.9, S / D * (small.matches ? 0.8 : 1.05));
        g.beginPath();
        for (j = 0; j < q[4]; j++) for (i = from; i <= till; i++) {
          var t = START + (i / STEPS) * TAU, r = k * (mid * (1 + q[7] * Math.sin(q[8] * t + q[10]) * 0.35) + amp * Math.sin(q[3] * t + q[9] * Math.sin(q[8] * t) + TAU * j / q[4])), px = c + r * Math.cos(t), py = c + r * Math.sin(t);
          if (i > from) g.lineTo(px, py); else g.moveTo(px, py);
        }
        g.stroke();
      });
      cut = till;
    }
    function red(q) {                                          // the living line: in from the left, a last heartbeat, then once round the rim
      var g = line.getContext("2d"), r = D / 2 * 0.958, cx = W / 2, cy = H / 2, jx = cx + r * Math.cos(START), jy = cy + r * Math.sin(START), inn = clamp(q / 0.22, 0, 1), rnd = clamp((q - 0.2) / 0.8, 0, 1), d;
      g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); g.lineJoin = "round";
      function go(off, ink, w, al) {
        g.beginPath(); g.strokeStyle = ink; g.lineWidth = w; g.globalAlpha = al;
        if (jx > 0) for (var x = 0; x <= jx * inn; x += 2) { var u = (x - jx * 0.45) / (W * 0.03), up = Math.exp(-u * u * 9) - 0.42 * Math.exp(-(u - 0.5) * (u - 0.5) * 9) - 0.2 * Math.exp(-(u + 0.5) * (u + 0.5) * 9), yy = jy + off - up * 74 * (1 - off / 60); if (x) g.lineTo(x, yy); else g.moveTo(x, yy); }
        g.stroke(); if (rnd > 0) { g.beginPath(); g.arc(cx, cy, r + off * 0.55, START, START + rnd * TAU); g.stroke(); }
      }
      go(0, NOTE, 10, 1); for (d = 1; d < 6; d++) go(d * 5, DARK, 1, 0.72 - 0.1 * d); go(0, RED, small.matches ? 3 : 4, 1);
    }
    sizers.push(function () { if (Math.abs(cta.clientWidth - W) > 1 || Math.abs(turns[0].offsetWidth - D) > 2) { fit(); if (ends || still) red(1); } });
    fit(); if (still) { red(1); return; }
    part(cta, function (now) {
      turns[0].style.transform = "rotate(" + (top(cta) / window.innerHeight * 16).toFixed(2) + "deg)";            // the petals turn a little with the scroll
      if (ends) return false;
      if (!runs) { if (top(cta) > window.innerHeight * 0.62) return false; runs = true; t0 = now; }
      var q = clamp((now - t0) / 2600, 0, 1), e = q < 0.5 ? 2 * q * q : 1 - Math.pow(-2 * q + 2, 2) / 2; engrave(clamp((e - 0.2) / 0.8, 0, 1)); red(e); ends = q >= 1; return !ends;
    }, "0px");
  }
  // the living lines draw the whole note there (look/sheets.js); this flat rosette is for devices that can't, and takes over if they stop
  if (fin) near(cta, function () { if (root.classList.contains("lathe-on")) window.rxtFinale = finale; else finale(); }, "60% 0px");

  size();
})();
