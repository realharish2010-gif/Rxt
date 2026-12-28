/* toys.js: something of its own to play with on the pages whose work is mostly reading. Each is drawn from what the page already
   shows: a style's own colours, the posts on the chart, the ranges, the stage of every pattern, how each run went, who did what.
   house.js calls dress() after every redraw. Everything here is hidden from screen readers, and stands still for less motion. */
(function () {
  "use strict";
  var F = window.rxtFeel, K = window.RXTKit, T = window.RXTThreads; if (!F || !K || !T) return;
  var $ = F.$, $$ = F.$$, still = F.still, clamp = F.clamp, drag = F.drag, tick = F.tick, pluck = F.pluck, buzz = F.buzz, spring = K.spring, TAU = Math.PI * 2, doc = document, light = function () { return doc.documentElement.getAttribute("data-desk") === "light"; };
  function make(tag, cls) { var e = doc.createElement(tag); e.className = cls; e.setAttribute("aria-hidden", "true"); return e; }
  function seen(el, f, at) { new IntersectionObserver(function (es, o) { if (es[0].isIntersecting) { o.disconnect(); f(); } }, { threshold: at || .3 }).observe(el); }
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }
  var PENTA = [1, 1.125, 1.25, 1.5, 1.6875, 2, 2.25, 2.5, 3, 3.375, 4];

  /* styles: the colours of a style's own picture, hung under it as five lengths of cloth. Run a finger across them */
  var BASE = [[[31, 178, 115], [243, 205, 90], [6, 73, 47], [150, 250, 204], [168, 118, 10]], [[243, 205, 90], [14, 110, 71], [255, 223, 138], [38, 190, 122], [74, 48, 0]]];
  function hues(im, done) {
    var n = new Image(); n.crossOrigin = "anonymous"; n.onload = function () {
      try {
        var c = doc.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true }), B = {}; c.width = c.height = 26; g.drawImage(n, 0, 0, 26, 26); var d = g.getImageData(0, 0, 26, 26).data;
        for (var i = 0; i < d.length; i += 4) { var r = d[i], v = d[i + 1], b = d[i + 2], mx = Math.max(r, v, b), mn = Math.min(r, v, b), s = mx - mn, h = !s ? 0 : mx === r ? ((v - b) / s + 6) % 6 : mx === v ? (b - r) / s + 2 : (r - v) / s + 4, k = s < 26 ? "g" + (mx >> 6) : Math.round(h * 1.5) + "." + (mx > 128 ? 1 : 0), q = B[k] || (B[k] = [0, 0, 0, 0, 0]); q[0] += r; q[1] += v; q[2] += b; q[3]++; q[4] += .35 + s / 90 + mx / 700; }
        var l = Object.keys(B).map(function (k) { return B[k]; }).sort(function (a, b) { return b[4] - a[4]; }).slice(0, 5).map(function (q) { return [q[0] / q[3], q[1] / q[3], q[2] / q[3]]; }); if (l.length > 2) { while (l.length < 5) l.push(l[l.length - 3].map(function (z) { return z * .62; })); done(l.map(function (q, i) { var m = Math.max(q[0], q[1], q[2], 1), a = (q[0] + q[1] + q[2]) / 3, want = 236 - i * 13; return q.map(function (z) { return clamp((a + (z - a) * 1.45) * want / m, 12, 255); }); }));   /* dyed: the hue is the picture's, the depth is cloth's */ }
      } catch (e) {}
    }; n.src = im.currentSrc || im.src;
  }
  function swatches(page) {
    $$(".style-card", page).forEach(function (card, n) {
      var box = $(".style-sample", card), im = $(".style-poster", card); if (!box || $(".hues", card)) return; var cv = make("canvas", "hues"), C = BASE[n % 2], S = [0, 1, 2, 3, 4].map(function (i) { return { a: [0, 0], ring: 0, i: i }; }), last = -1, lx = 0; box.insertAdjacentElement("afterend", cv); if (im) seen(cv, function () { hues(im, function (l) { C = l; cv.wake(); }); }, .01);
      function at(e) { return clamp(Math.floor((e.clientX - cv.getBoundingClientRect().left) / Math.max(1, cv.clientWidth) * 5), 0, 4); }
      function hit(i, v) { S[i].a[1] += clamp(v, -900, 900); S[i].ring = 1; pluck(146.8 * PENTA[i + (n % 3)], .55); buzz(4); cv.wake(); }
      cv.addEventListener("pointermove", function (e) { var i = at(e), dx = e.clientX - lx; lx = e.clientX; if (i !== last) { if (last >= 0) hit(i, dx * 40 || 240); last = i; } else if (Math.abs(dx) > 1) { S[i].a[1] += clamp(dx * 9, -160, 160); cv.wake(); } });
      cv.addEventListener("pointerdown", function (e) { lx = e.clientX; last = at(e); hit(last, 420); }); cv.addEventListener("pointerleave", function () { last = -1; });
      K.live(cv, function (b, t, dt) {
        var g = b.g, w = b.w, h = b.h, gap = w / 5, N = 13; S.forEach(function (s, i) {
          spring(s.a, still() ? 0 : Math.sin(t * .8 + i * 1.1 + n) * 3, 60, dt, .11); s.ring = Math.max(0, s.ring - dt * 1.4); var c = C[i], x0 = i * gap, len = h * (.80 + .16 * Math.sin(i * 2.3 + n)), sw = clamp(s.a[0], -44, 44);
          for (var j = 0; j < N; j++) { var u = (j + .5) / N, q = .5 + .5 * Math.sin(u * TAU * 1.55 + t * .5 + i * 1.7 + s.a[0] * .05), l = .34 + .92 * Math.pow(q, 1.5) + s.ring * .25, x = x0 + u * (gap + 1), e = len + 4 * Math.sin(j * 1.9 + i) + (j % 3) * 1.6; g.beginPath(); g.moveTo(x, -2); g.bezierCurveTo(x + sw * .10, e * .34, x + sw * .5 + (u - .5) * -4, e * .7, x + sw + (u - .5) * -gap * .16, e); g.strokeStyle = "rgb(" + c.map(function (z) { return Math.round(clamp(z * l + (l > 1 ? (l - 1) * 120 : 0), 0, 255)); }).join(",") + ")"; g.lineWidth = gap / N + 1.1; g.lineCap = "round"; g.stroke(); }
        });
      });
    });
  }

  /* analytics: a thread sewn through every post on the chart, in the order they went out. Your finger holds the needle */
  function needle(page) {
    var box = $("#ai-dots", page), svg = box && $(".chart-svg", box); if (!svg || $(".sew", box)) return; var pts = $$("circle.pt", svg); if (pts.length < 2) return;
    var cv = make("canvas", "sew"), say = make("p", "sew-say"), vb = svg.viewBox.baseVal, P = pts.map(function (c) { var h = c.getAttribute("data-tip") || "", d = doc.createElement("div"); d.innerHTML = h; var b = $("b", d), l = d.innerHTML.split("<br>"); return { el: c, x: +c.getAttribute("cx"), y: +c.getAttribute("cy"), t: b ? b.textContent : "", s: (l[l.length - 1] || "").replace(/<[^>]+>/g, "") }; }).sort(function (a, b) { return a.x - b.x; }), a = P[0].x, z = P[P.length - 1].x, p = [still() ? z : a, 0], to = still() ? z : a, held = false, n = -1; box.classList.add("has-sew"); box.append(cv, say);
    seen(box, function () { if (!held) { to = z; cv.wake(); } }, .5);
    function hold(e) { var r = svg.getBoundingClientRect(); held = true; to = clamp((e.clientX - r.left) / r.width * vb.width, a, z); cv.wake(); }
    svg.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse" || e.buttons) hold(e); }); svg.addEventListener("pointerdown", hold); ["pointerleave", "pointerup", "pointercancel"].forEach(function (k) { svg.addEventListener(k, function (e) { if (k === "pointerup" && e.pointerType === "mouse") return; held = false; setTimeout(function () { if (!held) { to = z; cv.wake(); } }, 1400); }); });
    K.live(cv, function (b, t, dt) {
      spring(p, to, held ? 160 : 7, dt, 1); var g = b.g, k = b.w / vb.width, C = T.pal(), m = 0; while (m < P.length - 1 && P[m + 1].x <= p[0] + 2) m++;
      if (m !== n) { n = m; P.forEach(function (q, i) { q.el.classList.toggle("is-sewn", i === m); }); say.innerHTML = "<b></b><span></span>"; say.firstChild.textContent = P[m].t; say.lastChild.textContent = P[m].s; if (held) { tick(.9); pluck(196 * PENTA[clamp(Math.round((1 - P[m].y / vb.height) * 10), 0, 10)], .4); buzz(5); } }
      function run(o, col, wd, al) { g.beginPath(); g.moveTo(P[0].x * k, P[0].y * k); for (var i = 1; i < P.length; i++) { var A = P[i - 1], B = P[i], u = clamp((p[0] - A.x) / Math.max(.01, B.x - A.x), 0, 1); if (u <= 0) break; var bow = Math.sin(t * 1.3 + i * 1.9 + o) * 2.4 + o * 2.2, cx = (A.x + B.x) / 2 * k, y0 = A.y * k + bow, y1 = B.y * k - bow; if (u >= 1) g.bezierCurveTo(cx, y0, cx, y1, B.x * k, B.y * k); else for (var j = 1; j <= 12; j++) { var v = u * j / 12, w = 1 - v; g.lineTo((w * w * w * A.x + 3 * w * w * v * (A.x + B.x) / 2 + 3 * w * v * v * (A.x + B.x) / 2 + v * v * v * B.x) * k, w * w * w * A.y * k + 3 * w * w * v * y0 + 3 * w * v * v * y1 + v * v * v * B.y * k); } } g.strokeStyle = col; g.lineWidth = wd; g.globalAlpha = al; g.stroke(); g.globalAlpha = 1; }
      g.lineJoin = "round"; run(-1, C.line2, 1, .7); run(1, C.on, 1.2, .8); run(0, C.gold, 1.7, .95);
      var i = 1; while (i < P.length - 1 && P[i].x < p[0]) i++; var A = P[i - 1], B = P[i], u = clamp((p[0] - A.x) / Math.max(.01, B.x - A.x), 0, 1), s = u * u * (3 - 2 * u), x = p[0] * k, y = (A.y + (B.y - A.y) * s) * k, day = light(), nd = g.createLinearGradient(0, -3, 0, 3); nd.addColorStop(0, day ? "#a87d1c" : "#fff3c4"); nd.addColorStop(1, day ? "#5d4204" : "#c98f14"); g.save(); g.translate(x, y); g.rotate(Math.atan2((B.y - A.y) * 6 * u * (1 - u), B.x - A.x)); g.fillStyle = nd; g.beginPath(); g.moveTo(3, 0); g.quadraticCurveTo(-16, -2.6, -34, -2.8); g.quadraticCurveTo(-41, 0, -34, 2.8); g.quadraticCurveTo(-16, 2.6, 3, 0); g.moveTo(-28, -.9); g.lineTo(-28, .9); g.lineTo(-35, 1); g.lineTo(-35, -1); g.closePath(); g.fill("evenodd"); g.restore();
    });
  }

  /* every range: its bead is strung on a thread. Pull it off its mark and let go */
  function beads(page) {
    $$(".rng-track", page).forEach(function (tr, n) {
      if (tr._b) return; tr._b = 1; var dot = $(".rng-dot", tr), cv = null, x = [0, 0], y = [0, 0], on = false, g = null, w = 0, base = 0; if (!dot) return; tr.classList.add("is-strung");
      function run(dt) {
        if (!on) { if (still()) x[0] = x[1] = y[0] = y[1] = 0; for (var i = 0; i < 3; i++) { spring(x, 0, 420, dt / 3, .07); spring(y, 0, 620, dt / 3, .055); } } dot.style.transform = "translate(" + x[0].toFixed(1) + "px," + y[0].toFixed(1) + "px)"; if (!g) return; g.clearRect(0, 0, w, 90); var done = !on && Math.abs(x[0]) + Math.abs(y[0]) < .3 && Math.abs(x[1]) + Math.abs(y[1]) < 9; if (done) { dot.style.transform = ""; cv.remove(); cv = g = null; tr.classList.remove("is-pulled"); return false; }
        var C = T.pal(); [[-3, C.line2, 1], [0, C.gold, 1.6], [3, C.on, 1.2]].forEach(function (s) { g.beginPath(); g.moveTo(0, 45 + s[0]); g.lineTo(base + x[0], 45 + y[0] + s[0] * .4); g.lineTo(w, 45 + s[0]); g.strokeStyle = s[1]; g.lineWidth = s[2]; g.stroke(); });
      }
      drag(tr, { late: true, start: function () { return !still(); }, move: function (s) { if (s.far < 7) return; if (!cv) { cv = make("canvas", "rng-cv"); tr.insertBefore(cv, tr.firstChild); var d = Math.min(2, window.devicePixelRatio || 1); w = tr.clientWidth; cv.width = w * d; cv.height = 90 * d; g = cv.getContext("2d"); g.scale(d, d); base = dot.offsetLeft + dot.offsetWidth / 2; tr.classList.add("is-pulled"); } if (!on) { on = true; tick(.8); buzz(6); K.job(run); } x[0] = clamp((s.x - s.x0) * .8, -base + 10, w - base - 10); y[0] = clamp((s.y - s.y0) * .7, -34, 34); x[1] = s.vx * .5; y[1] = s.vy * .5; }, end: function () { if (!on) return; on = false; pluck(130.8 * PENTA[n % 9], clamp(Math.hypot(x[0], y[0]) / 60, .3, 1)); buzz([6, 30, 4]); K.job(run); } });
    });
  }

  /* trends: the tide. A pattern comes in, crests and goes out; each one floats where its stage says. Push the water, press a float */
  var STAGES = ["emerging", "accelerating", "mainstream", "saturated", "declining"];
  function tide(page) {
    var grid = $(".pat-grid", page); if (!grid || $(".tide", grid.parentNode)) return; var cv = make("canvas", "tide"), R = [], near = null, was = null, mx = -1, my = 0, W = 1;
    var B = $$("button.fmt", grid).map(function (e) { var b = $(".badge", e), s = STAGES.indexOf(b ? b.textContent.trim().toLowerCase() : ""); return { el: e, s: s, t: ($("b", e) || e).textContent.trim(), y: [0, 0], x: 0 }; }), many = {}; B.forEach(function (q) { var k = Math.max(0, q.s); q.i = many[k] = (many[k] || 0) + 1; }); B.forEach(function (q) { var k = Math.max(0, q.s), m = many[k]; q.u = q.s < 0 ? .035 : (k + .5 + (m > 1 ? ((q.i - 1) / (m - 1) - .5) * .72 : 0)) / 5; }); grid.parentNode.insertBefore(cv, grid);
    function hill(u) { return Math.exp(-Math.pow((u - .5) / .235, 2)); }
    function wave(u, t) { var s = Math.sin(u * 9 - t * .9) * .018 + Math.sin(u * 17 + t * .6) * .009; for (var i = 0; i < R.length; i++) { var r = R[i], a = t - r.t, d = Math.abs(u - r.x) * W; s += r.a * Math.exp(-a * 1.25) * Math.exp(-d / 260) * Math.sin(clamp(a * 9 - d / 26, 0, 40)); } return s; }
    function splash(x, a) { R.push({ x: x / W, t: performance.now() / 1000, a: a }); if (R.length > 7) R.shift(); cv.wake(); }
    function find() { var best = null, d = 46; B.forEach(function (q) { var k = Math.hypot(q.x - mx, (q.py || 0) - my); if (k < d) { d = k; best = q; } }); return best; }
    var lx = 0; cv.addEventListener("pointermove", function (e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; if (Math.abs(mx - lx) > 34) { splash(mx, .05); lx = mx; } near = find(); cv.style.cursor = near ? "pointer" : ""; cv.wake(); });
    cv.addEventListener("pointerdown", function (e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; near = find(); splash(mx, .15); pluck(98 + 98 * mx / W, .6); buzz([5, 40, 3]); }); cv.addEventListener("click", function () { var q = near; if (!q || !q.el.isConnected) return; q.el.click(); setTimeout(function () { var n = $('button.fmt[data-id="' + q.el.dataset.id + '"]', page) || q.el; n.scrollIntoView({ block: "center", behavior: still() ? "auto" : "smooth" }); }, 60); });
    cv.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") { near = null; mx = -1; } });
    K.live(cv, function (b, t, dt) {
      var g = b.g, w = b.w, h = b.h, C = T.pal(), thin = w < 640, foot = h - (thin ? 42 : 34), amp = foot * .60; W = w; t = performance.now() / 1000; function top(u) { return foot - 16 - amp * hill(u) - wave(u, t) * foot; } function f(u, k) { return top(u) + (foot - top(u)) * k * (.82 + .18 * Math.sin(u * 7 + k * 3 + t * .4)); }
      T.open(g, w, 15, f, .46, 1, t, { alpha: .9 }); T.cloth(g, w, f, 0, .53, t, { folds: 2.6 });
      g.font = '400 ' + (thin ? 16 : 21) + 'px "RXT Flex"'; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.fillStyle = C.soft; if ("letterSpacing" in g) g.letterSpacing = ".02em"; if ("fontStretch" in g) g.fontStretch = "condensed"; STAGES.forEach(function (s, i) { g.fillStyle = near && near.s === i ? C.hot : C.soft; g.fillText(s.toUpperCase(), (i + .5) / 5 * w, h - 6 - (thin && i % 2 ? 0 : thin ? 17 : 2)); });
      if (near !== was) { if (was) was.el.classList.remove("is-lit"); if (near) { near.el.classList.add("is-lit"); tick(.6); } was = near; }
      var im = K.pic("bead"); B.forEach(function (q) { var x = clamp(q.u * w, 20, w - 20), y = top(x / w), s = (top(Math.min(1, x / w + .01)) - top(Math.max(0, x / w - .01))) / (.02 * w), l = q === near; spring(q.y, l ? -12 : 0, 120, dt, .4); q.x = x; q.py = y - 8 + q.y[0]; g.save(); g.translate(x, q.py); g.rotate(Math.atan(s) * .8 + Math.sin(t * 1.4 + q.u * 30) * .10); g.shadowColor = l ? "rgba(243,190,60,.8)" : "rgba(0,20,12,.5)"; g.shadowBlur = l ? 18 : 8; var z = (thin ? 34 : 46) * (l ? 1.18 : 1); if (im) g.drawImage(im, -z / 2, -z / 4, z, z / 2); g.restore(); });
      if (near) { g.font = '400 ' + (thin ? 19 : 27) + 'px "RXT Flex"'; var tw = g.measureText(near.t.toUpperCase()).width / 2 + 6; g.fillStyle = C.text; g.shadowColor = light() ? "#eee9dd" : "#050f0b"; g.shadowBlur = 12; for (var i = 0; i < 2; i++) g.fillText(near.t.toUpperCase(), clamp(near.x, tw, w - tw), Math.max(24, near.py - 24)); g.shadowBlur = 0; }
      if ("fontStretch" in g) g.fontStretch = "normal";
    });
  }

  /* runs: the pill rides the rail. Drag it down the line and every run answers with its own note, clean ones clear and failed ones
     flat; press it and it plays the whole list */
  function rail(page) {
    var first = $(".run", page), list = first && first.parentNode; if (!list || $(".rail-pill", list)) return; var b = make("i", "rail-pill"), y = [0, 0], held = false, play = 0, at = -1, S = []; list.classList.add("has-rail"); list.appendChild(b);
    function read() { S = $$(".run", list).map(function (e) { var g = $(".badge", e); return { el: e, y: e.offsetTop + (e.offsetHeight > 120 && window.innerWidth < 1100 ? 34 : Math.min(e.offsetHeight / 2, 42)), bad: !!g && g.classList.contains("bad"), go: !!g && g.classList.contains("info") }; }); } read(); y[0] = S[0].y;
    function put() { b.style.transform = "translate3d(0," + (y[0] - 17).toFixed(1) + "px,0) rotate(" + clamp(y[1] / 40, -24, 24).toFixed(1) + "deg)"; var n = -1; S.forEach(function (s, i) { if (Math.abs(s.y - y[0]) < 26) n = i; }); if (n !== at) { if (at >= 0 && S[at]) S[at].el.classList.remove("is-heard"); at = n; if (n >= 0) { S[n].el.classList.add("is-heard"); if (held || play || Math.abs(y[1]) > 60) { if (S[n].bad) { pluck(69, 1); buzz([14, 40, 14]); } else { pluck(220 * PENTA[(S.length - n) % 8], S[n].go ? .9 : .6); buzz(5); } } } } }
    function run(dt) { if (!b.isConnected) return false; var lo = S[0].y, hi = S[S.length - 1].y; if (play) { y[1] = 360; y[0] += y[1] * dt; if (y[0] >= hi) { play = 0; y[0] = hi; y[1] = 0; } put(); return; } if (held) { put(); return; } if (Math.abs(y[1]) > 130 && y[0] > lo && y[0] < hi) { y[1] *= Math.exp(-1.9 * dt); y[0] += y[1] * dt; } else { var to = S.reduce(function (a, s) { return Math.abs(s.y - y[0]) < Math.abs(a - y[0]) ? s.y : a; }, S[0].y); spring(y, to, 130, dt, .5); if (Math.abs(y[1]) < 1 && Math.abs(y[0] - to) < .3) { put(); b.style.transform = "translate3d(0," + (y[0] - 17).toFixed(1) + "px,0)"; return false; } } put(); }
    put(); drag(b, { start: function () { read(); held = true; play = 0; b._y = y[0]; b.classList.add("is-held"); K.job(run); }, move: function (s) { y[0] = clamp(b._y + s.y - s.y0, S[0].y - 8, S[S.length - 1].y + 8); y[1] = s.vy; }, end: function (s) { held = false; b.classList.remove("is-held"); y[1] = clamp(s.vy, -2600, 2600); if (s.far < 7) { if (y[0] > S[S.length - 1].y - 30) y[0] = S[0].y; at = -1; play = still() ? 0 : 1; } K.job(run); } });
    if ("ResizeObserver" in window) new ResizeObserver(function () { if (!b.isConnected || held || play) return; read(); var n = clamp(at, 0, S.length - 1); if (S[n]) { y[0] = S[n].y; b.style.transform = "translate3d(0," + (y[0] - 17).toFixed(1) + "px,0)"; } }).observe(list);
  }

  /* activity: everyone has a seal of their own, engraved from their name. Press one and all of theirs turn together */
  var made = {};
  function engrave(name) {
    var key = name + (light() ? "d" : "n"); if (made[key]) return made[key]; var h = hash(name), c = doc.createElement("canvas"), S = 132, g; c.width = c.height = S; g = c.getContext("2d"); g.translate(S / 2, S / 2); var C = T.pal(), a = 5 + h % 7, b = 2 + (h >> 4) % 5, e = 3 + (h >> 8) % 6, R = S * .47;
    [[R, .13, a * 2, C.line2, 1.1], [R * .84, .20, a, C.gold, 1.3], [R * .60, .30, e, C.on, 1.2], [R * .34, .42, b + 2, C.gold, 1.1]].forEach(function (r, i) { for (var q = 0; q < 6; q++) { g.beginPath(); for (var j = 0; j <= 260; j++) { var th = j / 260 * TAU, rr = r[0] * (1 - r[1] * (.5 + .5 * Math.sin(th * r[2] + q * TAU / 6))); if (j) g.lineTo(Math.cos(th) * rr, Math.sin(th) * rr); else g.moveTo(rr, 0); } g.closePath(); g.strokeStyle = r[3]; g.lineWidth = r[4]; g.globalAlpha = .75; g.stroke(); } }); g.globalAlpha = 1; made[key] = c; return c;
  }
  function seals(page) {
    var box = $("#audit", page); if (!box) return; $$("tbody tr", box).forEach(function (tr) { var td = tr.children[1]; if (!td || $(".seal", td)) return; var n = (td.firstChild && td.firstChild.textContent || "").trim(), c = make("canvas", "seal"); c.width = c.height = 132; c.getContext("2d").drawImage(engrave(n), 0, 0); c.dataset.n = n; td.insertBefore(c, td.firstChild); td.classList.add("has-seal"); });
    if (box._s) return; box._s = 1; box.addEventListener("pointerdown", function (e) { var s = e.target.closest && e.target.closest(".seal"); if (!s) return; var n = s.dataset.n, k = 0; $$(".seal", box).forEach(function (q) { if (q.dataset.n !== n) return; var r = q.getBoundingClientRect(); q._r = (q._r || 0) + 360; if (r.bottom < 0 || r.top > window.innerHeight) { q.style.rotate = q._r + "deg"; return; } setTimeout(function () { q.style.rotate = q._r + "deg"; tick(.6); }, 45 * k++); }); pluck(110 * PENTA[hash(n) % 8], .9); buzz([8, 40, 5]); });
  }

  /* posts, by touch: hold a print and the loupe comes up under your finger */
  function loupe(page) {
    if (F.fine || page._lp) return; page._lp = 1; var lens = null, tm = 0, on = false, im = null, x0 = 0, y0 = 0, Z = 2.3, clip = 0;
    function show(x, y) { var r = im.getBoundingClientRect(), k = Math.max(r.width / im.naturalWidth, r.height / im.naturalHeight), w = im.naturalWidth * k * Z, h = im.naturalHeight * k * Z; lens.style.transform = "translate3d(" + x + "px," + (y - 96) + "px,0)"; lens.style.backgroundSize = w.toFixed(0) + "px " + h.toFixed(0) + "px"; lens.style.backgroundPosition = (106 - ((x - r.left) * Z + (w - r.width * Z) / 2)).toFixed(0) + "px " + (106 - ((y - r.top) * Z + (h - r.height * Z) / 2)).toFixed(0) + "px"; }
    function off() { clearTimeout(tm); if (!on) return; on = false; lens.classList.remove("on"); clip = performance.now(); }
    page.addEventListener("touchstart", function (e) { var c = doc.body.getAttribute("data-route") === "posts" && e.touches.length === 1 && e.target.closest(".post-card"); im = c && $(".thumb img", c); if (!im || !im.naturalWidth) return; x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; clearTimeout(tm); tm = setTimeout(function () { if (!lens) { lens = make("div", "lens"); doc.body.appendChild(lens); } lens.style.backgroundImage = 'url("' + im.src + '")'; on = true; show(x0, y0); lens.classList.add("on"); buzz(12); tick(1); }, 340); }, { passive: true });
    page.addEventListener("touchmove", function (e) { var q = e.touches[0]; if (on) { e.preventDefault(); show(q.clientX, q.clientY); } else if (Math.hypot(q.clientX - x0, q.clientY - y0) > 9) clearTimeout(tm); }, { passive: false }); ["touchend", "touchcancel"].forEach(function (n) { page.addEventListener(n, off); });
    page.addEventListener("click", function (e) { if (performance.now() - clip < 500) { e.preventDefault(); e.stopPropagation(); } }, true); page.addEventListener("contextmenu", function (e) { if (on || e.target.closest && e.target.closest('body[data-route="posts"] .post-card')) e.preventDefault(); });
  }

  var OF = { styles: [swatches], analytics: [needle, beads], learning: [beads], trends: [tide, beads], runs: [rail], audit: [seals], posts: [loupe] };
  window.RXTToys = { dress: function (route, page) { (OF[route] || []).forEach(function (f) { try { f(page); } catch (e) { if (window.console) console.warn("toys:", e); } }); } };
})();
