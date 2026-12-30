// Fresh print, signed in: movement and drawing. app.js owns every number, button and form; this file only draws over them and moves
// the page's own controls, so the desk works the same without it. People who ask for less motion get the finished print, still.
//  1 small tools  2 clock, light and dark, header, tab bar  3 pictures as proofs  4 letters and buttons that lean to the mouse
//  5 the day's rosette and its line  6 the last 14 days  7 the budget coin  8 the numbering machine (New post)  9 hands, coins  10 seals and tracks  11 coin stacks (Analytics)
//  "Your note" and the rest of the Overview's drawing is in look/note.js, and the showpieces of the other pages are in
//  look/pages.js. Both are fetched the first time someone is at the desk.
(function () {
  "use strict";
  var page = document.getElementById("page");
  if (!page) return;
  var body = document.body, root = document.documentElement, TAU = Math.PI * 2;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), fine = window.matchMedia("(hover: hover) and (pointer: fine)"), small = window.matchMedia("(max-width: 900px)");
  var still = function () { return reduce.matches; }, inApp = function () { return body.classList.contains("app"); };
  var $ = function (s, r) { return (r || document).querySelector(s); }, all = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); }, pad = function (n) { return String(n).padStart(2, "0"); };
  var ease = function (t) { return t < 0 ? 0 : t > 1 ? 1 : t * t * (3 - 2 * t); };
  function make(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; e.setAttribute("aria-hidden", "true"); return e; }
  function inks(el) { var c = getComputedStyle(el || root), g = function (n) { return c.getPropertyValue(n).trim(); }; return { text: g("--text"), soft: g("--soft"), ground: g("--ground"), raised: g("--raised"), rule: g("--rule"), hair: g("--hair"), green: g("--green"), leaf: g("--leaf"), ochre: g("--ochre"), gold: g("--gold"), red: g("--red"), line: g("--band-line"), act: g("--act") }; }
  var dpr = function () { return Math.min(2, window.devicePixelRatio || 1); };
  function fit(cv, w, h) { var d = dpr(); w = Math.round(w * d); h = Math.round(h * d); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } return d; }
  var onMode = [];                                             // things to draw again when the page turns light or dark

  // ================================================================ 2 clock, light and dark, header, tab bar
  var clock = $("#desk-clock");
  function tick() { if (!clock || !inApp() || document.hidden) return; var t = new Date(Date.now() + 330 * 6e4), s = pad(t.getUTCHours()) + ":" + pad(t.getUTCMinutes()) + " IST"; if (clock.textContent !== s) clock.textContent = s; }
  setInterval(tick, 5000);

  var modeBtn = $("#desk-mode"), modeRow = $("[data-mode]");
  var dark = function () { return root.getAttribute("data-desk") === "dark"; };
  function labelMode() { var t = dark() ? "Switch to light mode" : "Switch to dark mode"; if (modeBtn) { modeBtn.setAttribute("aria-label", t); modeBtn.title = t; } if (modeRow) modeRow.textContent = t; var m = $('meta[name="theme-color"]'); if (m && inApp()) m.content = dark() ? "#0c1f17" : "#e2d7bc"; }
  var flood = null;
  function flip() {
    if (still() || flood || !inApp()) { if (flood) flood.done(); return turnMode(); }
    var b = modeBtn && modeBtn.offsetWidth ? modeBtn.getBoundingClientRect() : { left: window.innerWidth, top: 0, width: 0, height: 0 }, x = b.left + b.width / 2, y = b.top + b.height / 2, w = window.innerWidth, h = window.innerHeight, far = Math.hypot(Math.max(x, w - x), Math.max(y, h - y));
    var i = make("i", "flood" + (dark() ? " to-light" : "")), turned = false, me = { done: function () { if (!turned) { turned = true; turnMode(); } if (flood === me) flood = null; i.remove(); } }; flood = me; i.style.cssText = "left:" + (x - far) + "px;top:" + (y - far) + "px;width:" + 2 * far + "px;height:" + 2 * far + "px"; document.body.appendChild(i);
    i.animate([{ transform: "scale(0.02)" }, { transform: "scale(1)" }], { duration: 260, easing: "cubic-bezier(0.45, 0, 0.55, 1)", fill: "both" });
    setTimeout(function () { if (turned) return; turned = true; turnMode(); i.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 240, easing: "ease-out", fill: "both" }); setTimeout(me.done, 240); }, 250);
  }
  function turnMode() {
    var to = dark() ? "light" : "dark";
    root.setAttribute("data-desk", to);
    try { window.localStorage.setItem("rxt-desk-theme", to); } catch (e) { /* private mode */ }
    labelMode();
    onMode.forEach(function (f) { f(); });
  }
  [modeBtn, modeRow].forEach(function (b) { if (b) b.addEventListener("click", flip); });
  window.rxtFlipMode = flip;                                   // the search box offers it too
  labelMode();

  // the header's second line steps aside while you read down, and comes back when you turn round
  var lastY = 0, waiting = false;
  window.addEventListener("scroll", function () {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(function () {
      waiting = false;
      var y = window.scrollY;
      if ((y > 8) !== body.classList.contains("scrolled")) body.classList.toggle("scrolled", y > 8);
      if (!inApp()) return;
      if (y < 90) body.classList.remove("tucked"); else if (y > lastY + 6) body.classList.add("tucked"); else if (y < lastY - 6) body.classList.remove("tucked");
      lastY = y;
      here();
    });
  }, { passive: true });
  // the words beside "Overview" are the parts of that page
  var jumps = all("[data-jump]");
  function here() {
    if (body.dataset.route !== "overview" || small.matches) return;
    var at = null;
    jumps.forEach(function (b) { var s = document.getElementById(b.dataset.jump); if (s && s.getBoundingClientRect().top < window.innerHeight * 0.42) at = b; });
    jumps.forEach(function (b) { b.classList.toggle("here", b === at && window.scrollY > 60); });
  }
  jumps.forEach(function (b) {
    b.addEventListener("click", function () {
      var s = document.getElementById(b.dataset.jump);
      if (!s) return;
      if (b.dataset.jump === "day") window.scrollTo({ top: 0, behavior: still() ? "auto" : "smooth" }); else s.scrollIntoView({ behavior: still() ? "auto" : "smooth", block: "start" });
    });
  });
  // a group remembers the page you used last in it
  var visited = {}, glide = null;
  function remember() {
    var g = body.dataset.group, r = body.dataset.route;
    if (!g || !r) return;
    visited[g] = r === "overview" ? "#/" : "#/" + r;
    all('[data-top="' + g + '"]').forEach(function (a) { if (g !== "today" && g !== "new") a.setAttribute("href", visited[g]); });
    var row = $(".dh-top.on ~ .dh-sub"), a = row && $("a.active", row);
    if (row && a && row.scrollWidth > row.clientWidth) row.scrollTo({ left: a.offsetLeft - (row.clientWidth - a.offsetWidth) / 2, behavior: "auto" });
    // the coin rolls along the tab bar to the word you chose: it turns as far as it travels
    var top = $(".dh-top.on"), nav = $(".dh-nav"), head = nav && nav.parentElement;
    if (top && head && top.offsetWidth) { if (!glide) { glide = make("i", "dh-glide"); head.appendChild(glide); nav.classList.add("threaded"); } glide.style.setProperty("--x", top.getBoundingClientRect().left - head.getBoundingClientRect().left + "px"); glide.style.setProperty("--w", top.offsetWidth / 100); }
    var bar = $(".tabbar"), on = bar && $("a.on", bar), coin = bar && $(".tab-coin", bar);
    if (on && coin && bar.offsetWidth) { var x = on.offsetLeft + on.offsetWidth / 2; coin.style.setProperty("--x", x + "px"); coin.style.setProperty("--r", (x / 15 * 57.3).toFixed(0) + "deg"); }
  }
  window.addEventListener("resize", remember);

  // ================================================================ 3 pictures as proofs: the green plate only, cut in lines
  function cut(img, cv, w, h, ink) {
    var d = fit(cv, w, h), W = cv.width, H = cv.height, g = cv.getContext("2d", { willReadFrequently: true }), k = Math.max(W / img.naturalWidth, H / img.naturalHeight);
    var at = /([\d.]+)% ([\d.]+)%/.exec(getComputedStyle(img).objectPosition) || [0, 50, 50];
    g.drawImage(img, (W - img.naturalWidth * k) * at[1] / 100, (H - img.naturalHeight * k) * at[2] / 100, img.naturalWidth * k, img.naturalHeight * k);
    var im = g.getImageData(0, 0, W, H), p = im.data, pitch = clamp(w / 46, d > 1.5 ? 1.7 : 2.3, 3.4) * d, m = /#(..)(..)(..)/.exec(ink) || [0, "0b", "4a", "33"], R = parseInt(m[1], 16), G = parseInt(m[2], 16), B = parseInt(m[3], 16), lum = new Float32Array(W * H), i, x, y, lo = 1, hi = 0;
    for (i = 0; i < W * H; i++) lum[i] = (p[4 * i] * 0.3 + p[4 * i + 1] * 0.59 + p[4 * i + 2] * 0.11) / 255;
    for (i = 0; i < W * H; i += 41) { if (lum[i] < lo) lo = lum[i]; if (lum[i] > hi) hi = lum[i]; }
    var span = Math.max(0.2, hi - lo);
    for (y = 0; y < H; y++) for (x = 0; x < W; x++) {
      i = y * W + x;
      var t = 1 - (lum[i] - lo) / span, ph = (y + Math.sin(x / (19 * d)) * 2.6 * d + (t - 0.5) * 2.2 * d) / pitch, f = Math.abs(ph - Math.floor(ph) - 0.5) * pitch;      // the lines bend a little with the light, as an engraver's do
      var a = clamp((0.09 + 0.46 * Math.pow(clamp(t, 0, 1), 1.25)) * pitch + 0.5 - f, 0, 1);
      p[4 * i] = R; p[4 * i + 1] = G; p[4 * i + 2] = B; p[4 * i + 3] = a * 255;
    }
    g.putImageData(im, 0, 0);
  }
  function proofs(scope) {
    all(".proof img", scope).forEach(function (img) {
      var box = img.parentElement;
      if ($(":scope > canvas", box)) return;
      var go = function () {
        if (!img.isConnected || !img.naturalWidth || $(":scope > canvas", box)) return;
        var cv = make("canvas"), w = img.clientWidth, h = img.clientHeight;
        if (!w || !h) return;
        try { cut(img, cv, w, h, "#0b4a33"); box.appendChild(cv); } catch (e) { /* the picture itself stays */ }
      };
      if (img.complete && img.naturalWidth) go(); else img.addEventListener("load", go, { once: true });
    });
  }
  new MutationObserver(function (list) { list.forEach(function (m) { if (m.target.classList && m.target.classList.contains("proof") && m.addedNodes.length) proofs(m.target.parentElement); }); }).observe(page, { childList: true, subtree: true });

  // ================================================================ 4 letters and buttons lean to the mouse
  var lean = null, mag = null, mx = 0, my = 0, magOn = false;
  function letters(h) {
    var spans = [];
    (function walk(n) {
      Array.prototype.slice.call(n.childNodes).forEach(function (c) {
        if (c.nodeType === 1) { if (c.classList.contains("eng")) spans.push({ el: c, big: true }); else if (c.nodeName !== "BR") walk(c); return; }
        if (c.nodeType !== 3 || !c.textContent.trim()) return;
        var f = document.createDocumentFragment();
        c.textContent.split(/(\s+)/).forEach(function (part) {
          if (!part.trim()) { f.appendChild(document.createTextNode(part)); return; }
          var w = document.createElement("span"); w.style.cssText = "display:inline-block;white-space:nowrap";
          Array.from(part).forEach(function (ch) { var s = document.createElement("span"); s.style.display = "inline-block"; s.textContent = ch; w.appendChild(s); spans.push({ el: s }); });
          f.appendChild(w);
        });
        n.replaceChild(f, c);
      });
    })(h);
    return spans.map(function (s) { s.x = s.y = s.vx = s.vy = 0; return s; });
  }
  function magnet() {
    var h = page.querySelector(".td-h1, .page-head h1, .pl-head h1");
    if (h && mag && mag.h === h && mag.of[0] && mag.of[0].el.isConnected) return;
    mag = null; if (!h) return;
    if (h.dataset.mag) h.removeAttribute("aria-label");
    if (!fine.matches || still()) return;
    h.dataset.mag = "1"; h.setAttribute("aria-label", h.innerText.replace(/\s+/g, " ").trim()); h.setAttribute("role", "heading"); h.setAttribute("aria-level", "1");
    mag = { h: h, of: letters(h), size: 0 };
  }
  window.rxtTitle = magnet;                                    // a page has written its title again
  function measureMag() { var b = mag.h.getBoundingClientRect(); mag.size = parseFloat(getComputedStyle(mag.h).fontSize) || 60; mag.of.forEach(function (s) { var r = s.el.getBoundingClientRect(); s.cx = r.left - b.left + r.width / 2 - s.x; s.cy = r.top - b.top + r.height / 2 - s.y; }); }
  function magStep() {
    if (!mag || !mag.h.isConnected) { magOn = false; return; }
    var b = mag.h.getBoundingClientRect(), lx = mx - b.left, ly = my - b.top, reach = mag.size * 2, busy = false;
    mag.of.forEach(function (s) {
      var dx = lx - s.cx, dy = ly - s.cy, f = ease(1 - Math.sqrt(dx * dx + dy * dy) / (s.big ? reach * 1.8 : reach)), tx = clamp(dx * 0.12 * f, -8, 8), ty = clamp(dy * 0.3 * f, -14, 14);
      s.vx = (s.vx + (tx - s.x) * 0.16) * 0.72; s.vy = (s.vy + (ty - s.y) * 0.16) * 0.72; s.x += s.vx; s.y += s.vy;
      if (Math.abs(s.vx) + Math.abs(s.vy) + Math.abs(tx - s.x) + Math.abs(ty - s.y) > 0.06) busy = true; else { s.x = tx; s.y = ty; }
      s.el.style.transform = s.x || s.y ? "translate(" + s.x.toFixed(2) + "px," + s.y.toFixed(2) + "px)" : "";
    });
    if (busy) requestAnimationFrame(magStep); else magOn = false;
  }
  document.addEventListener("pointermove", function (e) {
    if (e.pointerType !== "mouse" || !inApp() || still()) return;
    mx = e.clientX; my = e.clientY;
    if (mag && mag.h.isConnected && !magOn) { var b = mag.h.getBoundingClientRect(); if (mx > b.left - 120 && mx < b.right + 120 && my > b.top - 120 && my < b.bottom + 120) { if (!mag.size) measureMag(); magOn = true; requestAnimationFrame(magStep); } }
    var t = e.target instanceof Element ? e.target.closest("body.app .btn:not(:disabled), .marks button:not(:disabled), .oval") : null;
    if (lean && lean !== t) { lean.style.translate = ""; lean = null; }
    if (t) { lean = t; var r = t.getBoundingClientRect(), dx = mx - r.left - r.width / 2, dy = my - r.top - r.height / 2; if (t.classList.contains("oval")) t.style.translate = "calc(-50% + " + (dx * 0.05).toFixed(1) + "px) calc(-50% + " + (dy * 0.05).toFixed(1) + "px)"; else t.style.translate = clamp(dx * 0.09, -7, 7).toFixed(1) + "px " + clamp(dy * 0.16, -5, 5).toFixed(1) + "px"; }
  }, { passive: true });
  window.addEventListener("resize", function () { if (mag) mag.size = 0; });

  // ================================================================ 5 the day's rosette
  // Lathe work: every curve swings between two circles, r = middle + swing · sin(petals · angle + its own start). [petals, curves, inner, outer, scallop, lobes, twist, phase, ink]
  var LATHE = [[30, 16, 0.885, 1, 0, 6, 0, 0, "green"], [12, 26, 0.6, 0.91, 0.22, 12, 0.7, 0.4, "gold"], [9, 24, 0.39, 0.72, 0.16, 9, 1, 0, "leaf"], [6, 16, 0.3, 0.5, 0, 6, 0.6, 0, "red"]];
  // Only as many points as the eye can use: a small rosette or a slow curve needs far fewer than a large, busy one.
  function curves(R, set) {
    var path = new Path2D(), top = Math.max(set[0], set[5]), steps = Math.round(clamp(Math.min(top * 48, R * 5), top * 18, 1400)), mid = (set[2] + set[3]) / 2, amp = (set[3] - set[2]) / 2, i, j;
    for (j = 0; j < set[1]; j++) for (i = 0; i <= steps; i++) {
      var t = i / steps * TAU, r = R * (mid * (1 + set[4] * 0.35 * Math.sin(set[5] * t + set[7])) + amp * Math.sin(set[0] * t + set[6] * Math.sin(set[5] * t) + TAU * j / set[1])), x = r * Math.cos(t), y = r * Math.sin(t);
      if (i) path.lineTo(x, y); else path.moveTo(x, y);
    }
    return path;
  }
  function lathe(g, R, set, ink, width, alpha, path) { g.globalAlpha = alpha; g.strokeStyle = ink; g.lineWidth = width; g.stroke(path || curves(R, set)); g.globalAlpha = 1; }
  function Rose(box) {
    var cv = $("canvas", box), g = cv.getContext("2d"), slots = JSON.parse(box.dataset.slots || "[]"), n = slots.length || 1, S = 0, R = 0, d = 1, plates = null, raf = 0, last = 0, self = this;
    var parts = slots.map(function (s, i) { return { s: s, a: -Math.PI / 2 + i * TAU / n, w: TAU / n, full: 0, pale: 0, out: 0, tf: 0, tp: 0, to: 0, st: "", say: s.say }; });
    var turned = Rose.turned = Rose.turned || [0, 0, 0, 0], taken = false, idle = 0, near = true, PACE = [-0.045, 0.095, -0.15, 0.22];                    // how far each ring has turned, and how fast, in radians a second
    function plate(draw, part) { var c = document.createElement("canvas"), k = c.getContext("2d"); c.width = c.height = part ? Math.ceil((R * part + 4 * d) * 2) : cv.width; k.translate(c.width / 2, c.height / 2); k.lineJoin = "round"; draw(k); return c; }
    function cutPlates() {
      var ink = inks(box), wide = Math.max(0.9 * d, R / 430), cuts = LATHE.map(function (s) { return curves(R, s); });
      plates = { ink: ink,
        full: LATHE.map(function (s, i) { return plate(function (k) { lathe(k, R, s, ink[s[8]], wide, 0.95, cuts[i]); }, s[3]); }),
        pale: LATHE.map(function (s, i) { return plate(function (k) { lathe(k, R, s, ink.leaf, wide * 0.84, 0.4, cuts[i]); }, s[3]); }),
        rings: plate(function (k) { k.strokeStyle = ink.rule; k.lineWidth = d; [1, 0.885, 0.62, 0.45].forEach(function (r, i) { k.setLineDash(i ? [] : [2.4 * d, 4 * d]); k.beginPath(); k.arc(0, 0, R * r, 0, TAU); k.stroke(); }); }) };
    }
    function size() { S = box.clientWidth; if (!S) return false; d = fit(cv, S, S); R = (S / 2 - Math.max(S * 0.0425, 25)) * d; plates = null; return true; }
    function wedge(p, from, to, plateOf, pull) {
      if (to <= from) return;
      var gap = 0.0085, a = p.a + gap + (p.w - 2 * gap) * from, b = p.a + gap + (p.w - 2 * gap) * to, m = p.a + p.w / 2, c = cv.width / 2;
      g.save(); g.translate(c + Math.cos(m) * pull, c + Math.sin(m) * pull); g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R * 1.02, a, b); g.closePath(); g.clip(); if (plateOf.length) plateOf.forEach(function (one, i) { g.save(); g.rotate(turned[i]); g.drawImage(one, -one.width / 2, -one.width / 2); g.restore(); }); else g.drawImage(plateOf, -c, -c); g.restore();
    }
    // the words round the rim are set on the circle, letter by letter; the ones at the foot run the other way so they stay upright
    function rim(p, pull) {
      var ink = plates.ink, m = p.a + p.w / 2, c = cv.width / 2, low = Math.sin(m) > 0.35, size_ = Math.max(11.5, S * 0.0205) * d, r = R + (low ? size_ * 1.4 : size_ * 0.66), text = p.s.name.toUpperCase() + "   " + p.say;
      g.save(); g.translate(c + Math.cos(m) * pull, c + Math.sin(m) * pull); g.font = "500 " + size_ + "px 'DM Mono', monospace"; g.textAlign = "center"; g.fillStyle = p.st === "open" || p.st === "made" || p.st === "gone" ? ink.red : p.st === "done" ? ink.green : ink.soft;
      var step = g.measureText("0").width * 1.03 / r * (low ? -1 : 1), t = m - step * (text.length - 1) / 2;
      Array.from(text).forEach(function (ch) { g.save(); g.rotate(t); g.translate(r, 0); g.rotate(low ? -Math.PI / 2 : Math.PI / 2); g.fillText(ch, 0, 0); g.restore(); t += step; });
      g.restore();
    }
    function draw() {
      if (!plates) cutPlates();
      g.clearRect(0, 0, cv.width, cv.height);
      parts.forEach(function (p) {
        Rose.was[p.s.name] = [p.full, p.pale];
        var pull = p.out * R * 0.045;
        wedge(p, Math.max(p.full, p.pale), 1, plates.rings, pull); wedge(p, p.full, p.pale, plates.pale, pull); wedge(p, 0, p.full, plates.full, pull); rim(p, pull);
      });
    }
    function step(now) {
      var dt = clamp((now - last) / 1000, 0, 0.05), busy = false; last = now;
      parts.forEach(function (p) {                                 // a press runs at one speed: the edge of the print moves evenly
        [["full", "tf", 1.25], ["pale", "tp", 1.5], ["out", "to", 5]].forEach(function (k) { var v = p[k[0]], t = p[k[1]]; if (v !== t) { p[k[0]] = v < t ? Math.min(t, v + dt * k[2]) : Math.max(t, v - dt * k[2]); busy = true; } });
      });
      draw();
      raf = busy ? requestAnimationFrame(step) : 0;
      if (!raf) live();
    }
    // at rest the rings go on turning, at 30 steps a second on a phone, and stop while the page is scrolled or the rosette is out of sight
    function live() { if (!idle && !still() && box.isConnected && near && !document.hidden) { last = performance.now(); idle = requestAnimationFrame(turn); } }
    function turn(now) {
      idle = 0; if (!box.isConnected || raf || !near || document.hidden) return;
      var gap = now - last; if (gap > (small.matches ? 30 : 15)) { last = now; if (!taken && !box.closest(".hush") && gap < 400) { PACE.forEach(function (v, i) { turned[i] = (turned[i] + v * Math.min(gap, 50) / 1000) % TAU; }); draw(); } }
      idle = requestAnimationFrame(turn);
    }
    document.addEventListener("visibilitychange", live);
    if ("IntersectionObserver" in window) new IntersectionObserver(function (l, io) { if (!box.isConnected) { io.disconnect(); document.removeEventListener("visibilitychange", live); return; } near = l[l.length - 1].isIntersecting; live(); }).observe(box);
    function wake(jump) { if (jump || still()) { parts.forEach(function (p) { p.full = p.tf; p.pale = p.tp; p.out = p.to; }); cancelAnimationFrame(raf); raf = 0; draw(); live(); return; } if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); } }
    function stand(p, st, say) { p.st = st; p.say = say; p.tf = st === "done" ? 1 : 0; p.tp = st === "done" || st === "open" || st === "made" ? 1 : 0; }
    // the day as it stood at a minute of the day (null: now)
    this.at = function (min) {
      parts.forEach(function (p) {
        var s = p.s;
        if (min === null) return stand(p, s.st, s.say);
        if (s.at !== null && s.at <= min) return stand(p, "done", s.st === "done" ? s.say : "Posted");
        if (s.st === "off") return stand(p, "off", s.say);
        stand(p, min < s.a ? "later" : min < s.b ? "open" : s.st === "made" ? "made" : "gone", min < s.a ? "Later" : min < s.b ? "Open now" : s.st === "made" ? s.say : "Missed");
      });
      wake();
      return parts.map(function (p) { return { name: p.s.name, st: p.st, say: p.say }; });
    };
    this.turn = function (a) { [1, -1.45, 2.1, -2.9].forEach(function (k, i) { turned[i] = (turned[i] + a * k) % TAU; }); if (!raf) draw(); };
    this.hold = function (on) { taken = on; };
    this.pull = function (name) { parts.forEach(function (p) { p.to = p.s.name === name ? 1 : 0; }); wake(); };
    this.again = function () { if (size()) { wake(true); } };
    this.alive = function () { return box.isConnected; };
    Rose.was = Rose.was || {};
    if (size()) { var on = !page.classList.contains("enter"); if (on) parts.forEach(function (p) { var w = Rose.was[p.s.name]; if (w) { p.full = w[0]; p.pale = w[1]; } }); this.at(null); if (still()) wake(true); if (document.fonts && document.fonts.load) document.fonts.load("500 14px 'DM Mono'").then(function () { if (self.alive() && !raf) draw(); }); }
  }
  // the line of the day: a heartbeat that beats where a post went out. Pull its red point back and the day prints itself again
  function DayLine(host, rose) {
    var track = $(".track", host), past = $(".track-past", host), now = $(".track-now", host), slider = $("#day-pull", host);
    if (!track || !past || !now) return;
    var from = Number(now.dataset.from), to = Number(now.dataset.to), word = now.firstElementChild, coupons = all(".coupon", page), W = 0;
    var posts = coupons.map(function (c) { return c.dataset.at; }).filter(Boolean).map(Number);
    function beat() {
      W = track.clientWidth; if (!W) return;
      var y0 = 30.5, k = small.matches ? 0.7 : 1, dd = "M0 " + y0;
      posts.sort(function (a, b) { return a - b; }).forEach(function (m) { var x = (m - from) / (to - from) * W; dd += "H" + (x - 15 * k).toFixed(1) + "l" + [[4 * k, -4], [4 * k, 4], [3 * k, 5], [4 * k, -27], [4.5 * k, 31], [3.5 * k, -9]].map(function (q) { return q[0].toFixed(1) + " " + q[1]; }).join("l"); });
      past.innerHTML = '<svg width="' + W + '" height="54"><path d="' + dd + "H" + W + '"/></svg>';
      track.classList.add("beats");
    }
    beat();
    var ro = "ResizeObserver" in window ? new ResizeObserver(function () { if (track.clientWidth !== W) beat(); }) : null; if (ro) ro.observe(track);
    var real = function () { var t = new Date(Date.now() + 330 * 6e4); return t.getUTCHours() * 60 + t.getUTCMinutes(); };
    var keep = coupons.map(function (c) { var s = $("[data-say]", c); return { c: c, st: c.dataset.st, s: s, cls: s.className, txt: s.textContent }; }), held = false;
    var CLS = { done: "good", made: "warn", open: "info", gone: "bad" };
    var hours = all(".track-hours span", track).map(function (s) { return { s: s, m: parseInt(s.textContent, 10) * 60 }; });
    function near(min) { hours.forEach(function (h) { h.s.style.setProperty("--near", min === null ? 0 : Math.max(0, 1 - Math.abs(h.m - min) / 80).toFixed(2)); }); }
    function show(min) {
      near(min);
      var x = ((clamp(min, from, to) - from) / (to - from) * 100).toFixed(2) + "%";
      now.style.left = past.style.width = x; word.textContent = pad(Math.floor(min / 60)) + ":" + pad(Math.floor(min % 60));
      if (!rose) return;
      rose.at(min).forEach(function (p) { keep.forEach(function (k) { if (k.c.dataset.slot !== p.name) return; if (k.c.dataset.st !== p.st) k.c.dataset.st = p.st; k.s.className = "badge " + (CLS[p.st] || ""); k.s.textContent = p.say; }); });
    }
    function rest() {
      held = false; host.removeAttribute("data-hold"); near(null);
      keep.forEach(function (k) { k.c.dataset.st = k.st; k.s.className = k.cls; k.s.textContent = k.txt; });
      var m = real(), x = ((clamp(m, from, to) - from) / (to - from) * 100).toFixed(2) + "%"; now.style.left = past.style.width = x; word.textContent = pad(Math.floor(m / 60)) + ":" + pad(m % 60);
      if (rose) rose.at(null); if (slider) { slider.value = m; slider.setAttribute("aria-valuetext", word.textContent); }
    }
    function glide(a) { var t0 = 0, b = real(); requestAnimationFrame(function f(t) { t0 = t0 || t; if (held || !track.isConnected) return; var u = clamp((t - t0) / 420, 0, 1); if (u < 1 && !still()) { show(a + (b - a) * ease(u)); requestAnimationFrame(f); } else rest(); }); }
    var minute = 0, id = null, x0 = 0;
    var read = function (e) { var r = track.getBoundingClientRect(); return clamp(from + (e.clientX - r.left) / r.width * (to - from), from, Math.min(to, real())); };
    track.addEventListener("pointerdown", function (e) { if (e.button) return; id = e.pointerId; x0 = e.clientX; if (e.pointerType === "mouse") begin(e); });
    function begin(e) { held = true; host.setAttribute("data-hold", ""); try { track.setPointerCapture(e.pointerId); } catch (x) { /* gone already */ } show(minute = read(e)); }
    track.addEventListener("pointermove", function (e) { if (e.pointerId !== id) return; if (!held) { if (Math.abs(e.clientX - x0) > 5) begin(e); return; } show(minute = read(e)); });
    ["pointerup", "pointercancel"].forEach(function (t) { track.addEventListener(t, function (e) { if (e.pointerId !== id) return; id = null; if (held) { held = false; glide(minute); } }); });
    if (slider) { slider.addEventListener("input", function (e) { e.stopPropagation(); held = true; host.setAttribute("data-hold", ""); minute = Math.min(Number(slider.value), real()); show(minute); slider.setAttribute("aria-valuetext", word.textContent); }); slider.addEventListener("blur", function () { if (held) rest(); }); }
    if (rose) coupons.forEach(function (c) { c.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") rose.pull(c.dataset.slot); }); c.addEventListener("pointerleave", function () { rose.pull(null); }); });
  }
  var rose = null;
  window.addEventListener("resize", function () { if (rose && rose.alive()) rose.again(); });
  onMode.push(function () { if (rose && rose.alive()) rose.again(); });

  // ================================================================ 6 the last 14 days: point at a print to see the post
  page.addEventListener("pointerover", function (e) { var f = e.pointerType === "mouse" && e.target instanceof Element && e.target.closest(".fn-day .fn"); if (f) look(f); });
  page.addEventListener("focusin", function (e) { var f = e.target instanceof Element && e.target.closest(".fn-day .fn"); if (f && f.matches(":focus-visible")) look(f); });
  function look(f) {
    var box = $("#fort-look"), A = window.rxtApp;
    if (!box || !A || box._f === f) return;
    box._f = f; box.classList.add("on"); box.classList.toggle("bare", !f.dataset.pic);
    $(".thumb", box).innerHTML = f.dataset.pic ? A.thumbs.img(f.dataset.pic) : ""; A.thumbs.watch(box);
    $("p", box).innerHTML = f.getAttribute("data-tip") || "";
  }

  // ================================================================ 7 the budget coin
  // app.js owns the numbers, Save and the plain slider; this draws the strip and rolls the coin to the slider's value.
  window.rxtDose = function (box, o) {
    var rig = $(".bud-rig", box), cv = $("canvas", rig), range = $("input", rig), g = cv && cv.getContext("2d"), used = $(".bud-used", box);
    if (!g) return null;
    var min = Number(range.min), max = Number(range.max), step = Number(range.step) || 5, W = 0, H = 0, d = 1, edge = 0, r = 0, x = 0, v = 0, turn = 0, spin = 0, raf = 0, last = 0, strip = null, coin = new Image(), lit = false, hop = 0;
    var place = function (usd) { return edge + r + (usd - min) / (max - min) * (W - 2 * edge - 2 * r); };
    var goal = Number(range.value);
    function size() {
      W = rig.clientWidth; H = rig.clientHeight; if (!W) return false;
      d = fit(cv, W, H); edge = parseFloat(getComputedStyle($(".bud-scale", box)).marginLeft) || 40; r = Math.min(H * 0.4, 66);
      rig.style.setProperty("--from", edge + r + "px"); rig.style.setProperty("--span", W - 2 * edge - 2 * r + "px");
      if (used) { var at = Number(used.dataset.usd); used.hidden = at < min || at > max; used.style.left = place(at) - edge + "px"; var ends = all(".edge", box); if (ends[0]) ends[0].style.visibility = place(at) - edge < 110 ? "hidden" : ""; if (ends[1]) ends[1].style.visibility = W - edge - place(at) < 120 ? "hidden" : ""; }
      print(); return true;
    }
    function print() {                                           // the strip of money, whole, once; the coin only uncovers it
      var ink = inks(box); strip = document.createElement("canvas"); strip.width = cv.width; strip.height = cv.height;
      var k = strip.getContext("2d"), top = H * 0.2, tall = H * 0.6, L = edge, w = W - 2 * edge, i, j, q; k.scale(d, d);
      k.save(); k.beginPath(); k.rect(L, top, w, tall); k.clip(); k.lineWidth = 0.9;
      [[ink.line, 0.5, 74, 0], ["#9fdcbc", 0.55, 118, 1.7], ["#f0a98a", 0.5, 186, 3.1]].forEach(function (s, n) {     // three inks, each a bundle of waves
        k.strokeStyle = s[0]; k.globalAlpha = s[1];
        for (j = 0; j < 17; j++) { k.beginPath(); for (q = L; q <= L + w; q += 3) { var y = top + tall / 2 + Math.sin(q / s[2] * Math.PI + s[3] + j * 0.19) * tall * (0.47 - n * 0.06) * Math.cos(j * 0.12 + q / 900); if (q === L) k.moveTo(q, y); else k.lineTo(q, y); } k.stroke(); }
      });
      k.globalAlpha = 1; k.fillStyle = ink.line; k.font = "400 " + Math.round(tall * 0.3) + "px 'Plate Cut', serif"; k.textBaseline = "middle"; k.globalAlpha = 0.9;
      k.restore();
      strip.ink = ink; strip.top = top; strip.tall = tall;
    }
    function draw() {
      if (!strip) return;
      var ink = strip.ink, top = strip.top, tall = strip.tall, L = edge, w = W - 2 * edge, i, a;
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height);
      g.globalAlpha = 0.16; g.drawImage(strip, 0, 0); g.globalAlpha = 1;
      g.save(); g.beginPath(); g.rect(0, 0, x * d, cv.height); g.clip(); g.drawImage(strip, 0, 0); g.restore();
      g.scale(d, d); g.strokeStyle = ink.line; g.lineWidth = 1.2; g.strokeRect(L, top, w, tall); g.globalAlpha = 0.5; g.lineWidth = 0.7; g.strokeRect(L + 4, top + 4, w - 8, tall - 8); g.globalAlpha = 1;
      for (a = min; a <= max; a += step) { var px = place(a), big = a % 25 === 0; g.strokeStyle = a <= range.value ? ink.line : ink.soft; g.globalAlpha = big ? 1 : 0.6; g.lineWidth = big ? 1.4 : 1; g.beginPath(); g.moveTo(px, top + tall + 5); g.lineTo(px, top + tall + (big ? 14 : 10)); g.stroke(); }
      g.globalAlpha = 1;
      if (used && !used.hidden) { var ux = place(Number(used.dataset.usd)); g.strokeStyle = ink.line; g.lineWidth = 1.6; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(ux, top - 6); g.lineTo(ux, H); g.stroke(); g.setLineDash([]); }
      if (coin.complete && coin.naturalWidth) {
        var cy = top + tall / 2 - hop, sq = Math.abs(Math.cos(spin * Math.PI)) * 0.98 + 0.02;
        g.save(); g.translate(x, cy); g.fillStyle = ink.ground; g.beginPath(); g.arc(0, 0, r + 5, 0, TAU); g.fill(); g.strokeStyle = ink.line; g.lineWidth = 1; g.beginPath(); g.arc(0, 0, r + 4.4, 0, TAU); g.stroke();
        g.scale(sq, 1); g.rotate(turn); g.drawImage(coin, -r, -r, 2 * r, 2 * r); g.restore();
      }
    }
    function frame(now) {
      if (!box.isConnected) { raf = 0; return; }
      var dt = clamp((now - last) / 1000, 0, 0.04), to = place(goal), n = 4; last = now;
      for (var i = 0; i < n; i++) { v += (210 * (to - x) - 27 * v) * dt / n; var dx = v * dt / n; x += dx; turn += dx / r; }      // it turns exactly as far as it travels
      if (Math.abs(to - x) < 0.2 && Math.abs(v) < 2) { x = to; v = 0; }
      draw();
      raf = x !== to || v || spin ? requestAnimationFrame(frame) : 0;
    }
    function wake() { if (still()) { turn += (place(goal) - x) / (r || 1); x = place(goal); draw(); return; } if (!raf) { last = performance.now(); raf = requestAnimationFrame(frame); } }
    var tap = null, toss = 0;
    range.addEventListener("pointerdown", function (e) { tap = { x: e.clientX, v: range.value }; });
    range.addEventListener("click", function (e) {
      var t = tap; tap = null; if (!t || still() || toss || range.value !== t.v || Math.abs(e.clientX - t.x) > 5 || Math.abs(e.clientX - rig.getBoundingClientRect().left - x) > r) return;
      var t0 = 0; toss = 1; requestAnimationFrame(function f(t) { t0 = t0 || t; var u = clamp((t - t0) / 900, 0, 1); spin = u < 1 ? 5 * (1 - Math.pow(1 - u, 2.4)) : 0; toss = u < 1 ? 1 : 0; hop = Math.sin(Math.PI * Math.min(1, u * 1.5)) * r * 0.34; draw(); if (u < 1 && box.isConnected) requestAnimationFrame(f); });
    });
    function start() { if (!size()) return; if (o.intro && !still() && !lit) { x = place(min); draw(); } else { x = place(goal); draw(); lit = true; } }
    coin.onload = function () { draw(); }; coin.src = "/look/coin.svg";
    start();
    if ("ResizeObserver" in window) new ResizeObserver(function (e, ro) { if (!box.isConnected) { ro.disconnect(); return; } if (rig.clientWidth !== W || rig.clientHeight !== H) { size(); x = place(goal); v = 0; draw(); } }).observe(rig);
    if (!lit && "IntersectionObserver" in window) new IntersectionObserver(function (e, io) { if (e[e.length - 1].isIntersecting) { io.disconnect(); lit = true; wake(); } }, { threshold: 0.3 }).observe(rig);
    onMode.push(function () { if (box.isConnected) { print(); draw(); } });
    return {
      set: function (usd) { goal = usd; if (lit) wake(); },
      saving: function () { box.classList.add("saving"); },
      seal: function () { return new Promise(function (ok) { if (still()) return ok(); var t0 = performance.now(); (function f(t) { var u = clamp((t - t0) / 620, 0, 1); spin = u < 1 ? ease(u) * 2 : 0; draw(); if (u < 1 && box.isConnected) requestAnimationFrame(f); else ok(); })(t0); }); },
      fail: function () { box.classList.remove("saving"); }
    };
  };

  // ================================================================ 8 the numbering machine: every fieldset of radio buttons is a wheel
  // Drag it, press a face, use the arrow keys or the small arrows. The radio buttons underneath stay in charge. Scrolling over it scrolls the page.
  function Wheel(box) {
    var win = $(".drum-win", box), faces = all(".face", win), radios = faces.map(function (f) { return $("input", f); }), n = faces.length, at = 0, v = 0, raf = 0, last = 0, held = null, moved = false, self = this;
    if (!n) return;
    box.classList.add("live");
    var pawl = make("i", "drum-pawl"), stood = null; win.appendChild(pawl);
    var up = make("button", "drum-nudge up"), down = make("button", "drum-nudge down"); [up, down].forEach(function (b, i) { b.type = "button"; b.tabIndex = -1; b.addEventListener("click", function (e) { e.preventDefault(); go(picked() + (i ? 1 : -1)); }); win.appendChild(b); });
    function picked() { for (var i = 0; i < n; i++) if (radios[i].checked) return i; return 0; }
    function place() {
      var flat = small.matches, step = flat ? Math.min(window.innerWidth * 0.62, 290) + 6 : 88, R = flat ? win.clientWidth * 0.62 : win.clientHeight * 0.52;
      faces.forEach(function (f, i) {
        var a = (i - at) * step / R, on = Math.abs(a) < 1.5;
        f.style.opacity = on ? "" : "0"; f.style.pointerEvents = on ? "" : "none";
        if (on) { var p = Math.sin(a) * R, s = Math.max(0.05, Math.cos(a)); f.style.transform = flat ? "translateX(" + p.toFixed(1) + "px) scaleX(" + (0.5 + s / 2).toFixed(3) + ")" : "translateY(" + p.toFixed(1) + "px) scaleY(" + s.toFixed(3) + ")"; f.style.zIndex = Math.abs(i - at) < 0.5 ? 1 : 0; }
      });
      box.style.setProperty("--at", at.toFixed(3)); var notch = Math.round(at); if (notch !== stood) { if (stood !== null && !still() && pawl.animate) pawl.animate([{ rotate: "0deg" }, { rotate: (notch > stood ? 24 : -24) + "deg", offset: 0.3 }, { rotate: "0deg" }], { duration: 110, easing: "ease-out" }); stood = notch; }
      up.disabled = Math.round(at) <= 0; down.disabled = Math.round(at) >= n - 1;
    }
    function step(now) {
      if (!box.isConnected) return;
      var dt = clamp((now - last) / 1000, 0, 0.04), to = picked(); last = now;
      for (var i = 0; i < 4; i++) { v += (260 * (to - at) - 26 * v) * dt / 4; at += v * dt / 4; }        // it drops into its notch with one small give
      if (Math.abs(to - at) < 0.002 && Math.abs(v) < 0.02) { at = to; v = 0; }
      place(); raf = at !== to || v ? requestAnimationFrame(step) : 0;
    }
    function wake() { if (still()) { at = picked(); place(); return; } if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); } }
    function go(i) { i = clamp(i, 0, n - 1); if (!radios[i].checked) { radios[i].checked = true; radios[i].dispatchEvent(new Event("change", { bubbles: true })); } wake(); }
    this.sync = function (jump) { if (jump) { at = picked(); v = 0; place(); } else wake(); };
    box.addEventListener("change", function () { wake(); });
    win.addEventListener("scroll", function () { win.scrollTop = win.scrollLeft = 0; });
    win.addEventListener("pointerdown", function (e) { if (e.button || box.inert || e.target.closest(".drum-nudge")) return; held = { id: e.pointerId, x: e.clientX, y: e.clientY, at: at, t: e.timeStamp, p: 0, v: 0 }; moved = false; });
    window.addEventListener("pointermove", function (e) {
      if (!held || e.pointerId !== held.id) return;
      var flat = small.matches, d = flat ? e.clientX - held.x : e.clientY - held.y;
      if (!moved) { if (Math.abs(d) < 6) return; moved = true; win.classList.add("held"); cancelAnimationFrame(raf); raf = 0; try { win.setPointerCapture(e.pointerId); } catch (x) { /* already let go */ } }
      var q = -d / (flat ? Math.min(window.innerWidth * 0.62, 290) : 88), dt = Math.max(1, e.timeStamp - held.t); held.v = held.v * 0.6 + (q - held.p) / dt * 400; held.p = q; held.t = e.timeStamp;
      at = clamp(held.at + q, -0.35, n - 0.65); place();
    });
    function drop(e) { if (!held || e.pointerId !== held.id) return; var h = held; held = null; if (!moved) return; win.classList.remove("held"); v = clamp(h.v * 2, -14, 14); go(Math.round(at + clamp(h.v * 0.22, -1.4, 1.4))); setTimeout(function () { moved = false; }, 0); }
    window.addEventListener("pointerup", drop); window.addEventListener("pointercancel", drop);
    win.addEventListener("click", function (e) { if (moved) { e.preventDefault(); e.stopPropagation(); } }, true);
    window.addEventListener("resize", function () { if (box.isConnected) self.sync(true); });
    this.sync(true);
  }
  window.rxtNew = function () {
    var form = $("#new-form"); if (!form) return;
    all(".drum", form).forEach(function (b) { if (b._wheel) b._wheel.sync(false); else b._wheel = new Wheel(b); });
    if (window.rxtPress) window.rxtPress();
  };

  // ================================================================ 9 coins
  function rain() {
    var c = make("div"), n = 34; c.style.cssText = "position:fixed;inset:0;z-index:98;pointer-events:none;overflow:hidden"; body.appendChild(c);
    for (var i = 0; i < n; i++) {
      var k = new Image(), s = 40 + Math.random() * 56; k.src = "/look/coin.svg"; k.style.cssText = "position:absolute;left:0;top:0;width:" + s + "px"; c.appendChild(k);
      var x = Math.random() * window.innerWidth, spin = (Math.random() - 0.5) * 900, to = window.innerHeight + 120;
      k.animate([{ transform: "translate(" + x + "px,-120px) rotate(0) rotateY(0)" }, { transform: "translate(" + (x + (Math.random() - 0.5) * 160) + "px," + to + "px) rotate(" + spin + "deg) rotateY(" + (360 + Math.random() * 900) + "deg)" }], { duration: 1500 + Math.random() * 1200, delay: i * 42, easing: "cubic-bezier(0.45, 0, 0.9, 0.7)", fill: "both" });
    }
    setTimeout(function () { c.remove(); }, 4400);
  }
  var typed = "";
  document.addEventListener("keydown", function (e) {
    if (!inApp() || still() || e.ctrlKey || e.metaKey || e.altKey || !e.key || (e.target && (e.target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)))) return;
    typed = (typed + e.key.toLowerCase()).slice(-3);
    if (typed === "rxt") { typed = ""; rain(); }
  });

  // a post has been sent out: the two hands meet across the page, once, and nothing waits for them
  window.rxtMeet = function () {
    if (still()) return;
    all(".hands--out").forEach(function (x) { x.remove(); });
    var h = make("div", "hands hands--out", "<i></i><b></b><i></i>");
    body.appendChild(h); h.offsetWidth; requestAnimationFrame(function () { h.classList.add("met"); });
    setTimeout(function () { h.remove(); }, 1600);
  };

  // the foot of the sheet
  var foot = make("footer", "desk-foot app-only", '<i><b style="--c:#0b4a33"></b><b style="--c:#1c7a55"></b><b style="--c:#c08a36"></b><b style="--c:#9c3f27"></b><b style="--c:#12261c"></b></i><span>RXT Financial Health Clinic</span><span>Every action logged by name</span>');
  foot.removeAttribute("aria-hidden"); foot.firstChild.setAttribute("aria-hidden", "true"); page.appendChild ? page.insertAdjacentElement("afterend", foot) : 0;

  // ================================================================ 10 a seal for every genre, a line for every track
  // The same name always gives the same rosette, so a genre is known by its seal wherever it shows.
  function seed(t) { var h = 2166136261; for (var i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } return function () { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296; }; }
  function sealOf(name) {
    var n = seed("rxt" + name), a = Math.floor(n() * 4), b = (a + 1 + Math.floor(n() * 3)) % 4, lobes = 5 + Math.floor(n() * 8), hole = 0.16 + n() * 0.2;
    return { a: a, b: b, outer: [lobes * (1 + Math.floor(n() * 3)), 16, 0.58 + n() * 0.12, 0.99, n() * 0.3, lobes, n() * 1.4, n() * 6], inner: [lobes, 14, hole, 0.62 + n() * 0.1, n() * 0.24, lobes, 0.3 + n(), n() * 6] };
  }
  window.rxtSeals = function () {
    all("canvas.seal", inApp() ? document : page).forEach(function (cv) {
      var w = cv.clientWidth, name = cv.dataset.seal || "", key = name + w + dark(); if (!w || cv._key === key) return; cv._key = key;
      var d = fit(cv, w, w), g = cv.getContext("2d"), ink = inks(cv), R = (cv.width / 2 - d) * 0.915, set = [ink.leaf, ink.gold, ink.red, ink.green];
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.translate(cv.width / 2, cv.height / 2);
      if (!name) { g.setLineDash([3 * d, 4 * d]); g.strokeStyle = ink.rule; g.lineWidth = d; [0.99, 0.6, 0.24].forEach(function (r) { g.beginPath(); g.arc(0, 0, R * r, 0, TAU); g.stroke(); }); g.setLineDash([]); return; }
      var q = sealOf(name), thin = Math.max(0.55 * d, Math.min(d * 0.95, w / 170 * d)), k = w < 80 ? 0.55 : 1;
      q.outer[1] = Math.round(16 * k); q.inner[1] = Math.round(14 * k); lathe(g, R, q.outer, set[q.a], thin, 0.95); lathe(g, R, q.inner, set[q.b], thin, 0.95);
    });
  };
  // A track's line has one link for every bar it plays: a longer or faster track has more of them. What has been played is printed over in red and gold.
  window.rxtWave = function (one) {
    (one && one.nodeType ? [one] : all("canvas.wave")).forEach(function (cv) {
      var w = cv.clientWidth, h = cv.clientHeight, item = cv.closest(".music-item"), au = item && $("audio", item), jump = item && $("[data-jump]", item); if (!w) return;
      var bars = Math.round(Number(cv.dataset.bpm) * Number(cv.dataset.sec) / 240), at = au && au.duration ? au.currentTime / au.duration : 0, key = [w, h, bars, dark()].join();
      var d = fit(cv, w, h), g = cv.getContext("2d");
      if (cv._key !== key) { cv._key = key; cv._pale = strip(false); cv._full = strip(true); }
      function strip(full) {
        var c = document.createElement("canvas"), k = c.getContext("2d"), ink = inks(cv), W = c.width = cv.width, H = c.height = cv.height, m = H / 2, own = seed("line" + (cv.dataset.wave || ""))() * TAU, i, x, lines = !bars ? 5 : h > 130 ? 15 : 9, wide = h > 130; if (wide) bars = Math.min(bars, Math.round(w / 24)); k.lineWidth = Math.max(0.9, (wide ? 1.15 : 0.8) * d);
        for (i = 0; i < lines; i++) {
          var u = lines > 1 ? i / (lines - 1) * 2 - 1 : 0; k.beginPath();
          for (x = 0; x <= W; x += 1.5) { var t = x / W, y = m + (bars ? Math.sin(t * bars * Math.PI) * u * m * (wide ? 0.94 * (0.62 + 0.24 * Math.sin(t * 7.3 + own) + 0.14 * Math.sin(t * 23 + own * 3)) : 0.86 * (0.72 + 0.28 * Math.sin(t * 9 + own))) : u * m * 0.5); if (x) k.lineTo(x, y); else k.moveTo(x, y); }
          k.strokeStyle = wide ? (i % 4 === 1 ? ink.red : ink.gold) : full ? (i % 3 === 1 ? ink.gold : ink.red) : i % 3 === 1 ? ink.gold : ink.leaf; k.globalAlpha = full ? 1 : wide ? 0.36 : 0.85; k.stroke();
        }
        return c;
      }
      g.clearRect(0, 0, cv.width, cv.height); g.drawImage(h > 130 && !at ? cv._full : cv._pale, 0, 0);
      if (at > 0) { var X = Math.round(at * cv.width); g.clearRect(0, 0, X, cv.height); if (X) g.drawImage(cv._full, 0, 0, X, cv.height, 0, 0, X, cv.height); g.fillStyle = inks(cv).red; g.fillRect(X - (h > 130 ? 1.5 : 1) * d, 0, (h > 130 ? 3 : 2) * d, cv.height); }
      if (jump && au && au.duration) { var a = Number(jump.dataset.jump) / au.duration * cv.width, b = Math.min(1, (Number(jump.dataset.jump) + 25) / au.duration) * cv.width; g.fillStyle = inks(cv).text; g.fillRect(a, cv.height - 3 * d, b - a, 3 * d); }
    });
  };
  ["timeupdate", "loadedmetadata", "seeked", "ended"].forEach(function (t) { page.addEventListener(t, function (e) { if (e.target.nodeName === "AUDIO") window.rxtWave(); }, true); });
  ["play", "pause", "ended"].forEach(function (t) { page.addEventListener(t, function (e) { var b = e.target.nodeName === "AUDIO" && e.target.closest(".music-item"); if (b) $(".music-play", b).classList.toggle("playing", t === "play"); }, true); });
  page.addEventListener("pointerdown", function (e) { var cv = e.target.closest && e.target.closest(".music-item canvas.wave"), au = cv && $("audio", cv.closest(".music-item")); if (au && au.duration) { var r = cv.getBoundingClientRect(); au.currentTime = clamp((e.clientX - r.left) / r.width, 0, 1) * au.duration; } });
  onMode.push(function () { window.rxtSeals(); window.rxtWave(); });
  window.addEventListener("resize", function () { window.rxtSeals(); window.rxtWave(); });
  page.addEventListener("toggle", function () { window.rxtSeals(); }, true);

  // ================================================================ 11 Analytics: every post is a stack of coins
  // As tall as it did against our typical post. The coin at typical height is red, the ones above it are gold. Each stack is a real button, so it works from the keyboard too.
  var stacks = null;
  function Stacks(box, pts, pick) {
    var me = this, svg = $("svg", box), tips = {}, wrap = document.createElement("div"), cv = document.createElement("canvas"), seg = $("#ai-view"), g = cv.getContext("2d");
    all("circle.pt", svg).forEach(function (c) { tips[c.dataset.id] = c.dataset.tip; });
    wrap.className = "stacks"; wrap.appendChild(cv); box.insertBefore(wrap, svg);
    var W, H, slot, rx, U, L = 62, base, max = 0, tilt = 0, want = 0, sway = 0, wantX = 0, hot = -1, t0 = 0, running = false, btns = [];
    pts.forEach(function (p) { max = Math.max(max, p.score); });
    max = clamp(max * 1.06, 2.12, 8.4);
    this.size = function () {
      var w = box.clientWidth; if (!w || !box.classList.contains("is-3d")) return;
      var tiny = w < 640; L = tiny ? 58 : 62; H = tiny ? 330 : Math.round(clamp(w * 0.33, 380, 560)); slot = Math.max(tiny ? 23 : 20, Math.min(104, (w - L - (tiny ? 10 : 26)) / pts.length)); W = Math.max(w, Math.round(L + (tiny ? 10 : 26) + slot * pts.length)); rx = Math.min(slot * 0.62, 40);
      base = H - 58; U = (base - 44) / max; cv.style.width = W + "px"; cv.style.height = H + "px"; fit(cv, W, H);
      btns.forEach(function (b) { b.remove(); });
      btns = pts.map(function (p, i) { var b = document.createElement("button"), at = spot(i), h = Math.min(p.score, 8) * U; b.type = "button"; b.className = "stk"; b.setAttribute("data-tip", tips[p.id] || ""); b.setAttribute("aria-label", (tips[p.id] || "").replace(/<br>/g, ", ").replace(/<[^>]+>/g, "")); b.style.cssText = "left:" + (at.x - slot / 2) + "px;top:" + (at.y - h - rx * 0.4) + "px;width:" + slot + "px;height:" + (h + rx * 0.8) + "px"; b.onclick = function () { pick(p.id); }; b.onpointerenter = b.onfocus = function () { hot = i; go(); }; b.onpointerleave = b.onblur = function () { if (hot === i) { hot = -1; go(); } }; wrap.appendChild(b); return b; });
      wrap.scrollLeft = W; draw(1e9);
    };
    var spot = function (i) { var z = i % 3; return { x: L + slot * (i + 0.5) + (z - 1) * sway * 9, y: base + (z - 1) * (rx * 0.42 + tilt * 5), z: z }; };
    function coin(x, y, t, ry, fill, line, d) {
      g.beginPath(); g.moveTo(x - rx, y - t); g.lineTo(x - rx, y); g.ellipse(x, y, rx, ry, 0, Math.PI, 0, true); g.lineTo(x + rx, y - t); g.ellipse(x, y - t, rx, ry, 0, 0, Math.PI, false); g.closePath(); g.fillStyle = fill; g.fill();
      g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, Math.PI, false); g.moveTo(x - rx, y); g.lineTo(x - rx, y - t); g.moveTo(x + rx, y); g.lineTo(x + rx, y - t);
      for (var j = 5; j < 15; j++) { var a = Math.PI * (1 - j / 15), px = x + rx * Math.cos(a), py = ry * Math.sin(a); g.moveTo(px, y + py - t * 0.14); g.lineTo(px, y + py - t * (j > 11 ? 0.92 : j > 8 ? 0.78 : 0.5)); }
      g.strokeStyle = line; g.lineWidth = 0.85 * d; g.stroke();
    }
    function draw(ms) {
      var d = dpr(), ink = inks(wrap), night = dark(), i, k; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.scale(d, d); d = 1;
      var paper = night ? "#17392a" : "#f3ebd8", green = night ? "#8fd4b1" : "#0b4a33", gold = night ? "#e3bd6c" : "#d9ac50", brown = night ? "#4a2f06" : "#6b430a", red = night ? "#f08a66" : "#9c3f27", ry = rx * (0.3 + tilt * 0.07);
      // the wall behind: typical, twice, four times
      g.font = "500 13px " + getComputedStyle(root).getPropertyValue("--face-data"); g.textBaseline = "middle"; g.textAlign = "left";
      [1, 2, 4, 8].forEach(function (v) { if (v > max) return; var y = base - v * U; g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.setLineDash(v === 1 ? [] : [2, 5]); g.strokeStyle = v === 1 ? red : ink.rule; g.lineWidth = v === 1 ? 1.3 : 1; g.stroke(); g.setLineDash([]); g.fillStyle = v === 1 ? red : ink.soft; g.fillText(v === 1 ? "typical" : v + "\u00d7", 0, y - 10); });
      // the table they stand on
      g.beginPath(); for (k = 0; k < 9; k++) { var fy = base - rx * 0.62 + k * k * 0.62 + k * 2.4; g.moveTo(0, fy); g.lineTo(W, fy); } g.strokeStyle = ink.hair; g.lineWidth = 1; g.stroke();
      for (var row = 0; row < 3; row++) for (i = row; i < pts.length; i += 3) {
        var at = spot(i), score = Math.min(pts[i].score, 8), grow = ease((ms - i * 14) / 620), h = score * U * grow, n = Math.max(1, Math.round(h / clamp(rx * 0.3, 5, 11))), t = h / n, up = i === hot ? 7 : 0, one = U / t;
        g.beginPath(); for (k = -3; k <= 3; k++) { var sy = at.y + k * ry * 0.26, sw = Math.sqrt(1 - k * k / 12) * rx; g.moveTo(at.x, sy); g.lineTo(at.x + sw * 1.7, sy); } g.strokeStyle = ink.rule; g.lineWidth = 0.9; g.stroke();
        if (score < 1) { g.beginPath(); g.setLineDash([2, 4]); g.moveTo(at.x - rx, at.y - h); g.lineTo(at.x - rx, at.y - U); g.ellipse(at.x, at.y - U, rx, ry, 0, Math.PI, Math.PI * 3); g.moveTo(at.x + rx, at.y - U); g.lineTo(at.x + rx, at.y - h); g.strokeStyle = ink.rule; g.lineWidth = 1; g.stroke(); g.setLineDash([]); }
        for (k = 0; k < n; k++) { var typical = score >= 1 && k === Math.min(n - 1, Math.floor(one - 0.5)), rich = k > one - 0.5, y = at.y - k * t - (k === n - 1 ? up : 0); coin(at.x + Math.sin(i * 7 + k * 2.3) * 0.7, y, t, ry, typical ? red : rich ? gold : paper, typical ? (night ? "#3a1206" : "#5e1f0f") : rich ? brown : green, d); }
        var ty = at.y - n * t - up, rich2 = score > 1.04, face = rich2 ? gold : paper, edge = rich2 ? brown : green;
        g.beginPath(); g.ellipse(at.x, ty, rx, ry, 0, 0, TAU); g.fillStyle = face; g.fill(); g.strokeStyle = i === hot ? red : edge; g.lineWidth = i === hot ? 2 : 1.1; g.stroke();
        g.beginPath(); g.ellipse(at.x, ty, rx * 0.8, ry * 0.8, 0, 0, TAU); g.moveTo(at.x + rx * 0.66, ty); g.ellipse(at.x, ty, rx * 0.66, ry * 0.66, 0, 0, TAU); for (k = 0; k < 14; k++) { var a = k / 14 * TAU; g.moveTo(at.x + Math.cos(a) * rx * 0.3, ty + Math.sin(a) * ry * 0.3); g.lineTo(at.x + Math.cos(a) * rx * 0.56, ty + Math.sin(a) * ry * 0.56); } g.strokeStyle = edge; g.lineWidth = 0.8; g.stroke();
      }
      g.fillStyle = ink.soft; g.textBaseline = "alphabetic"; g.textAlign = "center"; var every = Math.max(1, Math.ceil(92 / slot)), last = -99; for (i = 0; i < pts.length; i += every) { if (pts[i].day === last) continue; last = pts[i].day; g.fillText(last, clamp(L + slot * (i + 0.5), 26, W - 30), H - 8); }
    }
    function loop(now) {
      if (!wrap.isConnected) { running = false; return; }
      if (!t0) t0 = now; tilt += (want - tilt) * 0.12; sway += (wantX - sway) * 0.12; var ms = now - t0; draw(ms);
      if (ms < 700 + pts.length * 14 || Math.abs(want - tilt) + Math.abs(wantX - sway) > 0.01) requestAnimationFrame(loop); else running = false;
    }
    function go() { if (still()) return draw(1e9); if (!running) { running = true; requestAnimationFrame(loop); } }
    wrap.addEventListener("pointermove", function (e) { if (e.pointerType !== "mouse" || still()) return; var r = wrap.getBoundingClientRect(); want = clamp((e.clientY - r.top) / r.height * 2 - 1, -1, 1) * -0.9; wantX = clamp((e.clientX - r.left) / r.width * 2 - 1, -1, 1); go(); }, { passive: true });
    wrap.addEventListener("pointerleave", function () { want = wantX = 0; go(); });
    this.box = box; this.paint = function () { if (box.classList.contains("is-3d")) draw(1e9); };
    var mode = function (v) { box.classList.toggle("is-3d", v !== "flat"); all("button", seg).forEach(function (b) { var on = (b.dataset.v === "flat") === (v === "flat"); b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); }); me.size(); };
    if (seg) { seg.hidden = false; all("button", seg).forEach(function (b) { b.onclick = function () { try { window.localStorage.setItem("rxt-chart", b.dataset.v); } catch (e) { /* private mode */ } mode(b.dataset.v); }; }); }
    var pref = "3d"; try { pref = window.localStorage.getItem("rxt-chart") || "3d"; } catch (e) { /* private mode */ }
    mode(pref);
    if (!still() && box.classList.contains("is-3d")) { draw(0); new IntersectionObserver(function (l, io) { if (l[0].isIntersecting) { io.disconnect(); go(); } }, { threshold: 0.25 }).observe(wrap); }
  }
  window.rxtStacks = function (box, pts, pick) { stacks = new Stacks(box, pts, pick); };
  onMode.push(function () { if (stacks && stacks.box.isConnected) stacks.paint(); });
  var stackW = 0; window.addEventListener("resize", function () { if (stacks && stacks.box.isConnected && stacks.box.clientWidth !== stackW) { stackW = stacks.box.clientWidth; stacks.size(); } });

  // ================================================================ a page has been drawn: dress it
  window.rxtDesk = { page: page, $: $, all: all, make: make, inks: inks, fit: fit, dpr: dpr, clamp: clamp, ease: ease, still: still, dark: dark, small: small, fine: fine, lathe: lathe, curves: curves, onMode: onMode, seed: seed, sealOf: sealOf, cut: cut };
  var asked = false, opened = false, been = {};
  // Your own seal, grown from your name, beside it in the header.
  function sign() {
    var who = $("#me .who"), name = who && $(".name", who);
    if (name && !$(".seal", who)) { var c = make("canvas", "seal"); c.dataset.seal = name.textContent; who.appendChild(c); }
  }
  // The reach landscape is fetched when it is about to be seen. Where it can't be drawn at all, the flat chart shows the same numbers.
  var land = null;
  function ground() {
    var el = $("#land"); if (!el || !el._land || el._near || !window.IntersectionObserver) { if (el && el._land && !window.IntersectionObserver && el._view) el._view("flat"); return; }
    el._near = new IntersectionObserver(function (l) {
      if (!l[l.length - 1].isIntersecting) return; el._near.disconnect();
      import("/look/land.js").then(function (m) { land = m; if (el.isConnected) m.start(el); }).catch(function () { if (el.isConnected && el._land.fair) el._view("flat"); });
    }, { rootMargin: "80% 0px" }); el._near.observe(el);
  }
  onMode.push(function () { if (land) land.again(); });
  function dress() {
    if (!inApp()) return;
    if (!asked) { asked = true; ["note", "pages"].forEach(function (n) { var s = document.createElement("script"); s.async = false; s.src = "/look/" + n + ".js"; document.head.appendChild(s); }); }
    if (page.classList.contains("enter") && page._shown !== page.firstElementChild) {
      page._shown = page.firstElementChild; var route = document.body.dataset.route, seen = []; try { seen = (window.sessionStorage.getItem("rxt-been") || "").split(","); if (seen.indexOf(route) < 0) window.sessionStorage.setItem("rxt-been", seen.concat(route).join()); } catch (e) { /* private mode */ }
      page.dataset.visit = seen.indexOf(route) < 0 && !been[route] ? "first" : "again"; been[route] = true;
    }
    var day = $(".today", page);
    if (day && page.classList.contains("enter")) {                // the full entrance once in a visit; after that only a short one
      var old = opened; try { old = old || !!window.sessionStorage.getItem("rxt-day"); window.sessionStorage.setItem("rxt-day", "1"); } catch (e) { /* private mode */ }
      day.classList.add(old && !day._first ? "again" : "first"); if (!old) day._first = true; opened = true;
    }
    sign();
    tick(); remember(); labelMode(); magnet(); proofs(page);
    var r = $("#rose"), line = $(".td-line");
    if (r && !r._rose) { r._rose = rose = new Rose(r); if (line) DayLine(line, rose); }
    if (window.rxtNew) window.rxtNew();
    window.rxtSeals(); window.rxtWave();
    var prints = all(".fn-day button.fn"); if (prints.length && $("#fort-look") && prints[prints.length - 1].dataset.pic !== undefined && !$("#fort-look")._f) look(prints[prints.length - 1]);
    here();
    ground();
    if (window.rxtDay) window.rxtDay();
    if (window.rxtPage) window.rxtPage();
  }
  window.rxtDress = dress;                                     // app.js calls it when the pictures have arrived
  document.addEventListener("rxt:page", dress);
  // On a first visit the page can be written before its style sheet has arrived, when nothing has a size yet: dress it again once the sheet is on.
  if (root.classList.contains("desk-wait")) new MutationObserver(function (l, o) { if (!root.classList.contains("desk-wait")) { o.disconnect(); dress(); } }).observe(root, { attributes: true, attributeFilter: ["class"] });
  dress();
})();
