/* magnet.js: magnetic type for the big title on every signed-in page (the night desk, desk.css section 16).
   Decoration only: nothing here changes what any button, link, form or page does. If this file fails, or the
   person asks for less motion, the title is the plain heading it always was.
   - each letter of the title sits on its own spring; near the mouse the letters lean toward it, grow a little
     and warm to gold, then settle back with one soft overshoot when the mouse moves away
   - when a page opens, the letters are drawn into place one after another
   - phones and tablets: touch the title and the letters gather toward your finger, then spring back
   - screen readers still read the whole title once: the split letters are hidden from them and a plain copy is kept
   Only transforms change from frame to frame (no layout work), and the loop sleeps as soon as every letter is still. */
(function () {
  "use strict";
  var page = document.getElementById("page");
  if (!page) return;
  var body = document.body;
  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  var inApp = function () { return body.classList.contains("app"); };
  var raf = window.requestAnimationFrame || function (f) { return setTimeout(function () { f(Date.now()); }, 16); };

  // the feel: a stiff spring with a little give, so letters arrive quickly and settle with one soft overshoot
  var K = 230;            // spring stiffness
  var ZETA = 0.62;        // damping ratio (1 = no overshoot)
  var C = 2 * ZETA * Math.sqrt(K);
  var REACH = 1.9;        // how far the pull reaches, in title font sizes
  var PULL_X = 0.12;      // how strongly a letter leans toward the mouse, sideways (low, so letters never pile up)
  var PULL_Y = 0.34;      // and up or down
  var MAX = 0.2;          // the furthest a letter may travel, in font sizes
  var GROW = 0.05;        // how much a letter grows at full pull
  var TIP = 7;            // how far a letter tips toward the mouse, in degrees

  var cur = null;         // the title being played: { h1, text, size, chars: [...] }
  var mx = -1e5, my = -1e5, near = false, touchT = 0;
  var running = false, last = 0;

  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function smooth(t) { return t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t); }
  function letters(word) { return typeof Array.from === "function" ? Array.from(word) : word.split(""); }

  // ------------------------------------------------------------ split the title into letters
  function split(h1) {
    var text = clean(h1.textContent);
    var walker = document.createTreeWalker(h1, NodeFilter.SHOW_TEXT, null);
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    var spans = [], n = 0;
    nodes.forEach(function (node) {
      if (!node.textContent.trim()) return;
      var frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(" ")); return; }
        var w = document.createElement("span");
        w.className = "mw";
        w.setAttribute("aria-hidden", "true");
        letters(part).forEach(function (ch) {
          var c = document.createElement("span");
          c.className = "mc";
          c.textContent = ch;
          c.style.setProperty("--i", String(n++));
          w.appendChild(c);
          spans.push(c);
        });
        frag.appendChild(w);
      });
      node.parentNode.replaceChild(frag, node);
    });
    var sr = document.createElement("span");
    sr.className = "sr-only";
    sr.textContent = text;
    h1.appendChild(sr);
    h1.classList.add("mag");
    return { h1: h1, text: text, size: 100, chars: spans.map(function (el) {
      return { el: el, w: 0, cx: 0, cy: 0, x: 0, y: 0, vx: 0, vy: 0, s: 1, vs: 0, r: 0, vr: 0, m: 0, hold: 0, shown: "" };
    }) };
  }

  // where each letter rests, measured once (and again on resize): offsets ignore transforms, so no layout per frame
  function measure() {
    if (!cur) return;
    cur.size = parseFloat(getComputedStyle(cur.h1).fontSize) || 100;
    cur.chars.forEach(function (c) {
      c.cx = c.el.offsetLeft + c.el.offsetWidth / 2;
      c.cy = c.el.offsetTop + c.el.offsetHeight / 2;
      c.w = c.el.offsetWidth;
    });
  }

  // a fresh title: keep the letters' motion when the same title is drawn again (the 30-second refresh)
  function adopt() {
    if (!inApp() || reduce.matches) return;
    var h1 = page.querySelector(":scope > .page-head h1");
    if (!h1 || (cur && cur.h1 === h1)) return;
    if (h1.classList.contains("mag")) return;
    var prev = cur;
    if (ro && prev) ro.unobserve(prev.h1);
    var next = split(h1);
    cur = next;
    measure();
    if (ro) ro.observe(h1);
    var same = prev && prev.text === next.text && prev.chars.length === next.chars.length;
    if (same) {
      next.chars.forEach(function (c, i) {
        var p = prev.chars[i];
        c.x = p.x; c.y = p.y; c.vx = p.vx; c.vy = p.vy; c.s = p.s; c.vs = p.vs; c.r = p.r; c.vr = p.vr; c.m = p.m;
      });
    } else if (page.classList.contains("enter")) {
      // the letters are drawn into place: each starts a little low and to the side, then springs home
      var sz = next.size;
      next.chars.forEach(function (c, i) {
        c.hold = i * 0.026;
        c.x = (Math.random() - 0.5) * sz * 0.22;
        c.y = sz * (0.32 + Math.random() * 0.18);
        c.r = (Math.random() - 0.5) * 18;
        c.s = 0.82;
      });
      h1.classList.add("mag-pre");
      paint(true);
      raf(function () { raf(function () { h1.classList.remove("mag-pre"); }); });
    }
    wake();
  }

  // ------------------------------------------------------------ the springs
  function step(dt) {
    var rect = cur.h1.getBoundingClientRect();
    var lx = mx - rect.left, ly = my - rect.top;
    var size = cur.size, reach = size * REACH, max = size * MAX;
    var live = (near || touchT > 0) && rect.bottom > 0 && rect.top < window.innerHeight;
    var moving = false;
    cur.chars.forEach(function (c) {
      if (c.hold > 0) { c.hold -= dt; moving = true; return; }
      var tx = 0, ty = 0, ts = 1, tr = 0, f = 0;
      if (live) {
        var dx = lx - c.cx, dy = ly - c.cy, d = Math.sqrt(dx * dx + dy * dy);
        f = smooth(1 - d / reach);
        if (f > 0) {
          tx = dx * PULL_X * f; ty = dy * PULL_Y * f;
          var len = Math.sqrt(tx * tx + ty * ty);
          if (len > max) { tx *= max / len; ty *= max / len; }
          // a narrow letter (an i, or the italic words) moves less sideways, so neighbours never run together
          var side = c.w * 0.16;
          if (tx > side) tx = side; else if (tx < -side) tx = -side;
          ts = 1 + GROW * f;
          tr = Math.max(-1, Math.min(1, dx / reach)) * TIP * f;
        }
      }
      // semi-implicit Euler: steady at any frame rate once the step is small
      c.vx += (K * (tx - c.x) - C * c.vx) * dt; c.x += c.vx * dt;
      c.vy += (K * (ty - c.y) - C * c.vy) * dt; c.y += c.vy * dt;
      c.vs += (K * (ts - c.s) - C * c.vs) * dt; c.s += c.vs * dt;
      c.vr += (K * (tr - c.r) - C * c.vr) * dt; c.r += c.vr * dt;
      c.m += (f - c.m) * Math.min(1, dt * 14);
      var rest = Math.abs(c.x - tx) + Math.abs(c.y - ty) + Math.abs(c.vx) * 0.02 + Math.abs(c.vy) * 0.02 +
        (Math.abs(c.s - ts) + Math.abs(c.vs) * 0.02) * size + (Math.abs(c.r - tr) + Math.abs(c.vr) * 0.02) * 0.2 + Math.abs(c.m - f) * 4;
      if (rest > 0.04) moving = true;
      else { c.x = tx; c.y = ty; c.vx = c.vy = c.vs = c.vr = 0; c.s = ts; c.r = tr; c.m = f; }
    });
    return moving;
  }
  function paint(force) {
    cur.chars.forEach(function (c) {
      var still = Math.abs(c.x) < 0.05 && Math.abs(c.y) < 0.05 && Math.abs(c.s - 1) < 0.0005 && Math.abs(c.r) < 0.02;
      var t = still ? "" : "translate3d(" + c.x.toFixed(2) + "px," + c.y.toFixed(2) + "px,0) rotate(" + c.r.toFixed(2) + "deg) scale(" + c.s.toFixed(4) + ")";
      if (force || t !== c.shown) { c.el.style.transform = t; c.shown = t; }
      var m = c.m < 0.01 ? 0 : Math.round(c.m * 100) / 100;
      if (force || m !== c.lastM) { c.lastM = m; if (m) c.el.style.setProperty("--mg", String(m)); else c.el.style.removeProperty("--mg"); }
    });
  }
  function frame(now) {
    if (!cur || !cur.h1.isConnected || !inApp()) { running = false; return; }
    var dt = Math.min(0.05, Math.max(0.001, ((now || 0) - last) / 1000 || 0.016));
    last = now || 0;
    if (touchT > 0) touchT -= dt;
    var moving = false, left = dt;
    while (left > 1e-6) { var h = Math.min(left, 1 / 240); if (step(h)) moving = true; left -= h; }
    paint(false);
    cur.h1.classList.toggle("mag-live", moving);
    if (moving) raf(frame); else running = false;
  }
  function wake() {
    if (running || !cur || reduce.matches) return;
    running = true;
    measure();   // the title may have rewrapped since the last time it moved
    raf(function (now) { last = now || 0; raf(frame); });
  }

  // ------------------------------------------------------------ the mouse, and touch
  document.addEventListener("pointermove", function (e) {
    if (!cur) return;
    if (e.pointerType === "mouse") {
      mx = e.clientX; my = e.clientY;
      var r = cur.h1.getBoundingClientRect(), pad = cur.size * REACH;
      var was = near;
      near = fine.matches && mx > r.left - pad && mx < r.right + pad && my > r.top - pad && my < r.bottom + pad;
      if (near || was) wake();
    } else if (touchT > 0) { mx = e.clientX; my = e.clientY; touchT = 0.6; wake(); }
  }, { passive: true });
  document.addEventListener("pointerdown", function (e) {
    if (!cur || e.pointerType === "mouse" || !(e.target instanceof Element) || !cur.h1.contains(e.target)) return;
    mx = e.clientX; my = e.clientY; touchT = 0.6; wake();
  }, { passive: true });
  root.addEventListener("mouseleave", function () { if (near) { near = false; wake(); } });
  window.addEventListener("blur", function () { if (near) { near = false; wake(); } });
  window.addEventListener("scroll", function () { if (near || touchT > 0) wake(); }, { passive: true });

  var ro = typeof ResizeObserver === "function" ? new ResizeObserver(function () { measure(); }) : null;
  if (!ro) window.addEventListener("resize", measure);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(measure);
  reduce.addEventListener && reduce.addEventListener("change", function () { if (reduce.matches && cur) { near = false; touchT = 0; } });

  // ------------------------------------------------------------ wiring
  document.addEventListener("rxt:page", adopt);
  var wasApp = inApp();
  new MutationObserver(function () { if (inApp() !== wasApp) { wasApp = inApp(); adopt(); } }).observe(body, { attributes: true, attributeFilter: ["class"] });
  adopt();
})();
