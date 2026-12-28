/* land.js: everything on the landing page that answers your hand. Style: site.css. Pictures: /silk (our own renders).
   Decoration and play only: no link, form or button depends on it, and without it the page reads the same.

   One loop drives it all. Each piece adds a function to `jobs`; it is called every frame while its own section is on
   the screen and the landing page is showing, and changes transforms or its own small canvas, never the layout around it.
   Mouse, touch and pen use the same code. People who ask for less motion get every piece in its resting place; the
   things they press or drag themselves still answer. Sound is off until asked for; phones give a light tick you can feel. */
(function () {
  "use strict";
  var doc = document, body = doc.body, root = doc.documentElement, top = doc.getElementById("top");
  if (!top || window.__rxtLand) return;
  window.__rxtLand = true;
  var F = window.rxtFeel, $ = F.$, $$ = F.$$, still = F.still, fine = F.fine, clamp = F.clamp, lerp = F.lerp, smooth = F.smooth, ease = F.ease, drag = F.drag, board = F.board, tick = F.tick, pluck = F.pluck, buzz = F.buzz;
  var W = 0, H = 0, Y = 0, V = 0, jobs = [], sizes = [], mouse = { x: 0, y: 0, on: false, t: 0 };
  function part(fn) { try { fn(); } catch (e) { if (window.console) console.warn("land:", e); } }
  /* where a piece is, or nothing if it is not on the screen. The browser keeps the list of what is on the screen, so pieces that
     are far away cost nothing */
  var coarse = window.matchMedia("(pointer: coarse)").matches, far = "IntersectionObserver" in window ? new IntersectionObserver(function (es) { es.forEach(function (e) { e.target._here = e.isIntersecting; }); }, { rootMargin: "120px 0px" }) : null;
  function seen(el) { if (far) { if (el._here === undefined) { el._here = true; far.observe(el); } if (!el._here) return null; } var r = el.getBoundingClientRect(); return r.bottom > -80 && r.top < H + 80 && r.width ? r : null; }

  /* ------------------------------------------------------------ the ground under it all: AUTOPILOT and the pill in glass, then one length of
     silk that goes down the page with you (silk/world.js draws it, silk/path.js says where) */
  var ground = { api: null, tip: null, pill: null };
  part(function () {
    var box = $("#open"), host = $("#world"), L = window.RXTLetters, notes = $("#capsule"), btn = $(".cap-open", notes), secret = $(".o-weights", box), world = null, path = null, said = 0; if (!box) return;
    function tallish(w, h) { return w < 861 || w / h < .86; }
    function set(w, h) {   // the same sums as the stills, so the picture and the live scene agree
      if (tallish(w, h)) { var g = 18, c = Math.min(w * .44, h * .215), y = 110; return { t: true, g: g, c: c, y0: y, y1: y + c * 2.075, lines: [{ t: "AUTO", x: g, y: y + c, s: c / L.CAP, w: w - 2 * g }, { t: "PILOT", x: g, y: y + c * 2.075, s: c / L.CAP, w: w - 2 * g }] }; }
      var G = clamp(w * .031, 18, 60), C = Math.min(w * .247, h * .40), Y0 = 112 + Math.max(18, h * .026); return { t: false, g: G, c: C, y0: Y0, y1: Y0 + C, lines: [{ t: "AUTOPILOT", x: G, y: Y0 + C, s: C / L.CAP, w: w - 2 * G }] };
    }
    function hero(w, h) { var p = set(w, h), a = w / h, e = 1 - p.y1 / h * 2; return p.t ? { x: .03, y: e + .06, R: Math.min(.15, a * .32), a: .40 } : { x: a * .47, y: e - .28, R: .265, a: .36 }; }
    function live() { return world && world.live; }
    var M = { W: 1, H: 1, end: 1, tip: null, box: {} }, opts = {
      texts: { hero: function (w, h) { return set(w, h).lines; } },
      flow: function (w, h) { if (!path) return null; var y = window.scrollY, f; M.tip = ground.tip; f = path(y, w, h, V); f.text = y < H * 1.25 ? "hero" : null; f.ty = -y; f.calm = []; M.calm.forEach(function (c) { if (f.calm.length > 8 || c[1] - y > h || c[1] + c[3] < y) return; f.calm.push((c[0] + c[2] * .46 - w / 2) / h * 2, 1 - (c[1] + c[3] / 2 - y) / h * 2, c[2] / h * .8, c[3] / h * .8); }); ground.f = f; return f; },
      onopen: function (o) { btn.setAttribute("aria-pressed", String(o)); tick(1.6); pluck(o ? 294 : 196, .5); }
    };
    sizes.push(function () {
      var w = box.offsetWidth, r = host.getBoundingClientRect(), h = live() ? r.height : box.offsetHeight, p = set(w, h), y0 = p.y0, y1 = p.y1;
      if (!live()) { var im = $(".w-pic img", box), t = /tall/.test(im.currentSrc), k = t ? im.offsetWidth / 390 : im.offsetWidth / 1440; if (t) { y0 = 110 * k; y1 = 466 * k; } else { y0 = 135.4 * k; y1 = 491 * k; } }
      box.style.setProperty("--y0", y0.toFixed(1) + "px"); box.style.setProperty("--y1", y1.toFixed(1) + "px"); said = live() ? 1 : 0;
      M.W = r.width; M.H = r.height; M.end = root.scrollHeight - H; M.box = {};
      [["reels", "#reels"], ["formula", "#formula"], ["strings", "#strings"], ["routine", "#routine"], ["dial", "#dial"], ["band", "#band"], ["label", "#label"], ["paper", ".rx-paper"], ["handover", "#handover"], ["start", "#start"], ["cap", "#slide"]].forEach(function (d) { var e = $(d[1], top), q; if (!e) return; q = e.getBoundingClientRect(); if (d[0] === "cap") { var c = $(".slide-cap", e); q = { left: q.left + c.offsetLeft, top: q.top + c.offsetTop, width: c.offsetWidth, height: c.offsetHeight }; } M.box[d[0]] = [q.left, q.top + Y, q.width, q.height]; });
      M.calm = $$(".o-lede, .tally-foot .note, .label-copy .note, .cta-foot .note, .turns", top).map(function (e) { var q = e.getBoundingClientRect(); return [q.left, q.top + Y, q.width, q.height]; });
      if (window.RXTPath) path = window.RXTPath(M, hero); window.__rxtM = M;
    });
    if (L && window.RXTWorld && host) { world = window.rxtGround; if (world) world.use(opts); else world = window.rxtGround = window.RXTWorld(host, opts); ground.api = world; }
    if (world && world.use) { var here = true; new MutationObserver(function () { var on = body.classList.contains("landing"); if (on && !here) world.use(opts); here = on; }).observe(body, { attributes: true, attributeFilter: ["class"] }); }
    btn.addEventListener("click", function () { if (live()) world.toggle(); });
    var dots = $$(".note-dot", notes).map(function (d) { return { el: d, k: { gold: -1, seam: 0, green: 1 }[d.dataset.spot] }; });
    dots.forEach(function (d) { d.el.addEventListener("click", function (e) { e.stopPropagation(); var was = d.el.classList.contains("open"); dots.forEach(function (q) { q.el.classList.remove("open"); }); d.el.classList.toggle("open", !was); buzz(6); }); });
    doc.addEventListener("click", function () { dots.forEach(function (q) { q.el.classList.remove("open"); }); });
    jobs.push(function (t) {
      var S = live() && world.S.now; if (S) { var c0 = world.px(S[0], S[1]); ground.pill = { x: c0[0], y: c0[1], r: S[2] * M.H / 2, a: S[3], open: Math.max(0, world.S.open[0]) }; }
      var r = seen(box); if (!r) return; if (live() && !said) sizes[0]();
      var h = M.H, w = M.W, p = hero(w, h), k = S || [p.x, p.y, p.R, p.a], o = live() ? Math.max(0, world.S.open[0]) : 0, X, Q;
      if (!live()) { var im = $(".w-pic img", box), iw = im.offsetWidth, tl = /tall/.test(im.currentSrc), ih = tl ? iw * 844 / 390 : iw * .625, q = hero(tl ? 390 : 1440, tl ? 844 : 900); k = [q.x, q.y, q.R, q.a]; h = ih; X = w / 2 + k[0] * h / 2; Q = (1 - k[1]) * h / 2; ground.pill = { x: X, y: Q + r.top, r: k[2] * h / 2, a: k[3], open: 0 }; } else { X = ground.pill.x; Q = ground.pill.y - r.top; }
      var c = Math.cos(k[3]) * k[2] * h / 2, s = Math.sin(k[3]) * k[2] * h / 2; notes.style.transform = "translate3d(" + X.toFixed(1) + "px," + Q.toFixed(1) + "px,0)"; notes.style.opacity = clamp(1.4 - Y / H * 3.4, 0, 1); notes.style.visibility = Y > H * .42 ? "hidden" : "";
      dots.forEach(function (d) { var f = d.k * (1.45 + o * 1.25); d.el.style.transform = "translate(" + (c * f).toFixed(1) + "px," + (-s * f).toFixed(1) + "px)"; });
      if (fine && mouse.on) { secret.classList.add("on"); secret.style.setProperty("--mx", (mouse.x - r.left).toFixed(0) + "px"); secret.style.setProperty("--my", (mouse.y - r.top).toFixed(0) + "px"); } else secret.classList.remove("on");
    });
  });

  /* ------------------------------------------------------------ the ground: engraving that turns gold where your light passes */
  part(function () {
    if (!fine || still() || ground.api && ground.api.use) return; var g = doc.createElement("div"), i = doc.createElement("i"), page = $(".page"), x = [0, 0], y = [0, 0], was = ""; g.className = "glint landing-only"; g.setAttribute("aria-hidden", "true"); g.appendChild(i); page.insertBefore(g, page.firstChild); var R = 310;
    jobs.push(function (t, dt) { var on = mouse.on && t - mouse.t < 5000; g.classList.toggle("on", on); if (!on) return; ease(x, mouse.x, 60, dt); ease(y, mouse.y, 60, dt); var key = x[0].toFixed(1) + "|" + y[0].toFixed(1) + "|" + Y; if (key === was) return; was = key; g.style.transform = "translate3d(" + x[0].toFixed(1) + "px," + y[0].toFixed(1) + "px,0)";
      var ox = (W - 1600) / 2 - (x[0] - R), oy = -Y - (y[0] - R), m = function (v, n) { return ((v % n) - n) % n; }; i.style.transform = "translate3d(" + m(ox, 1600).toFixed(1) + "px," + m(oy, 1430).toFixed(1) + "px,0)"; });
  });

  /* ------------------------------------------------------------ lengths of silk drift a little slower than the page */
  part(function () {
    var ds = $$("[data-drift]", top).map(function (d) { return { el: d, k: +d.dataset.drift, base: d.classList.contains("d-cuff") ? " scaleX(-1)" : "" }; }); if (still()) return;
    jobs.push(function () { if (ground.api && ground.api.live) return; ds.forEach(function (d) { var r = d.el.parentNode.getBoundingClientRect(); if (r.bottom < -300 || r.top > H + 300) return; var v = ((r.top + r.height / 2 - H / 2) * d.k).toFixed(1); if (d.v !== v) { d.v = v; d.el.style.transform = "translate3d(0," + v + "px,0)" + d.base; } }); });
  });

  /* ------------------------------------------------------------ reading: words light up as you reach them */
  part(function () {
    var el = $("[data-words]", top), words = [];
    function cut(n) { [].slice.call(n.childNodes).forEach(function (c) { if (c.nodeType === 1) { if (!c.classList.contains("fx")) cut(c); return; } if (c.nodeType !== 3 || !c.nodeValue.trim()) return; var f = doc.createDocumentFragment(); c.nodeValue.split(/(\s+)/).forEach(function (w) { if (!w.trim()) { if (w) f.appendChild(doc.createTextNode(" ")); return; } var s = doc.createElement("span"); s.className = "w"; s.textContent = w; f.appendChild(s); words.push(s); }); n.replaceChild(f, c); }); }
    if (el) { cut(el); words[words.length - 1].classList.add("silk"); if (still()) words.forEach(function (w) { w.classList.add("on"); }); }
    jobs.push(function () { if (!el || still()) return; var r = seen(el); if (!r) return; var p = clamp((H * .86 - r.top) / (H * .52 + r.height * .4), 0, 1) * words.length; words.forEach(function (w, i) { w.classList.toggle("on", i < p); }); });
    if (still() || !("IntersectionObserver" in window)) return;
    body.classList.add("is-prep");
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (!e.isIntersecting) return; var x = e.target; io.unobserve(x); x.classList.add("in"); }); }, { rootMargin: "0px 0px -14% 0px", threshold: .15 });
    $$("[data-reveal]", top).forEach(function (x) { io.observe(x); });
    var sign = $(".band-sign"); if (sign) io.observe(sign);
  });

  /* ------------------------------------------------------------ the formula: five silk cords, each as thick as its weight */
  part(function () {
    var box = $("#strings"), cv = $("canvas", box), rows = $$(".wts > div", box), out = $("#score .score-n"), say = $("#score .score-t"); if (!box) return;
    var WT = [5, 3, 2, 1, 1], HZ = [98, 147, 196, 294, 392], NAME = ["share", "save", "comment", "reach", "like"], S = WT.map(function (w, i) { return { w: w, y: 0, held: false, x: 0, d: 0, amp: 0, t0: 0, p: .5, glow: 0 }; }), B = null, prev = null, sum = 0, count = [0, 0, 0, 0, 0], shown = [0, 0], dirty = 3, first = false, odd = false;
    sizes.push(function () { B = board(cv, coarse ? 1.5 : 2); S.forEach(function (s, i) { s.y = B.h / 5 * (i + 1) - 14; }); dirty = 3; });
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
      var breath = still() ? 0 : clamp(1.3 + Math.abs(V) * .006, 0, 11), busy = breath || S.some(function (s) { return s.held || (s.amp && t - s.t0 < 3600); }); if (!busy && dirty <= 0) return; dirty--; odd = !odd; if (odd && Math.abs(V) < 60 && !S.some(function (s) { return s.held || s.glow > .05; })) return;
      var g = B.g, w = B.w, lx = mouse.x - r.left; g.clearRect(0, 0, w, B.h);
      S.forEach(function (s, i) {
        var pts = [], T = (t - s.t0) / 1000, live = s.amp && T < 3.6 && !still(), hz = [5.2, 6.4, 7.6, 9.4, 10.8][i];
        for (var x = 0; x <= w; x += 14) {
          var u = x / w, y = 0;
          if (s.held) { var p = clamp(s.x / w, .03, .97); y = s.d * (u < p ? u / p : (1 - u) / (1 - p)); }
          else if (live) for (var h = 1; h <= 7; h++) y += s.amp * 2 / (h * h * Math.PI * Math.PI * s.p * (1 - s.p)) * Math.sin(h * Math.PI * s.p) * Math.sin(h * Math.PI * u) * Math.cos(2 * Math.PI * hz * h * T) * Math.exp(-(1.25 + .55 * h) * T);
          if (!s.held) y += Math.sin(u * Math.PI) * breath * (Math.sin(t * .0011 + i * 1.7 + u * 5) + .5 * Math.sin(t * .0023 - i + u * 11)) * (1.5 - i * .16);
          pts.push([x, s.y + y]);
        }
        var th = [13, 8.4, 5.6, 2.6, 1.7][i], gl = g.createLinearGradient(0, 0, w, 0), c = clamp(lx / w, .02, .98);
        gl.addColorStop(0, "#0d6b43"); gl.addColorStop(Math.max(0, c - .28), "#1fb273"); gl.addColorStop(c, "#ffe7a0"); gl.addColorStop(Math.min(1, c + .28), "#1fb273"); gl.addColorStop(1, "#0d6b43");
        function trace(dy) { g.beginPath(); g.moveTo(pts[0][0], pts[0][1] + dy); for (var k = 1; k < pts.length - 1; k++) g.quadraticCurveTo(pts[k][0], pts[k][1] + dy, (pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2 + dy); g.lineTo(w, pts[pts.length - 1][1] + dy); }
        g.lineCap = "butt"; g.strokeStyle = "rgba(0,9,6,.6)"; g.lineWidth = th * 1.5; trace(th * 1.4 + 3); g.stroke();
        s.glow *= Math.exp(-2.2 * dt); if (s.glow > .02) { g.strokeStyle = "rgba(255,214,110," + (.2 * s.glow).toFixed(3) + ")"; g.lineWidth = th + 16 * s.glow; trace(0); g.stroke(); }
        g.strokeStyle = gl; g.lineWidth = th; trace(0); g.stroke();
        if (th > 2) { g.strokeStyle = "rgba(1,24,14,.62)"; g.lineWidth = th * .34; trace(th * .33); g.stroke(); g.strokeStyle = "rgba(240,255,246,.62)"; g.lineWidth = Math.max(.7, th * .11); trace(-th * .25); g.stroke(); }
        if (th > 5) { g.strokeStyle = "rgba(1,24,14,.42)"; g.lineWidth = th; g.setLineDash([1.6, th * .62]); g.lineDashOffset = -s.y; trace(0); g.stroke(); g.setLineDash([]); }   /* the twist */
      });
    });
  });

  /* ------------------------------------------------------------ the routine: a dial with a click every fifteen degrees */
  part(function () {
    var dial = $("#dial"), plate = $(".dial-plate", dial), items = $$(".turns li", top); if (!dial) return;
    var A = [0, 0], goal = 0, mine = false, held = false, step = 0, notch = 0, last = null;
    /* the plate: rings of engraved line, a tick for every notch, and the four words set around it */
    function face() {
      var B = board(plate, 1.6), g = B.g, R = B.w / 2, WORDS = items.map(function (li) { return $(".step-t", li).textContent.toUpperCase(); }), k, i, a; if (!R) return; g.clearRect(0, 0, B.w, B.h); g.translate(R, R); g.lineWidth = .8;
      for (k = 0; k < 46; k++) { var q = k / 45, rad = R * (.23 + .37 * q), am = R * .021 * Math.sin(q * Math.PI); g.strokeStyle = k % 6 === 3 ? "rgba(243,205,90,.62)" : "rgba(95,224,164," + (.20 + .26 * Math.abs(Math.sin(q * 9))).toFixed(2) + ")"; g.beginPath(); for (i = 0; i <= 360; i++) { a = i / 180 * Math.PI; var rr = rad + am * Math.cos(a * 24 + (k % 2) * Math.PI + q * 5) + R * .012 * Math.cos(a * 8 - q * 9); i ? g.lineTo(rr * Math.cos(a), rr * Math.sin(a)) : g.moveTo(rr * Math.cos(a), rr * Math.sin(a)); } g.stroke(); }
      [[.985, 1.4], [.965, .7], [.872, .7], [.628, 1.4], [.612, .7]].forEach(function (c) { g.strokeStyle = "rgba(243,205,90,.85)"; g.lineWidth = c[1]; g.beginPath(); g.arc(0, 0, R * c[0], 0, Math.PI * 2); g.stroke(); });
      for (i = 0; i < 360; i += 1.25) { a = i * Math.PI / 180; var big = i % 15 === 0, five = i % 5 === 0; g.strokeStyle = big ? "#f3cd5a" : "rgba(95,224,164," + (five ? .8 : .42) + ")"; g.lineWidth = big ? 2.2 : 1; g.beginPath(); g.moveTo(R * .955 * Math.cos(a), R * .955 * Math.sin(a)); g.lineTo(R * (big ? .885 : five ? .915 : .932) * Math.cos(a), R * (big ? .885 : five ? .915 : .932) * Math.sin(a)); g.stroke(); }
      WORDS.forEach(function (w, n) {   /* letters stand on the ring; the one at the needle reads upright */
        var px = R * .245; g.save(); g.rotate(n * Math.PI / 2); g.font = "400 " + px + 'px "RXT Flex"'; g.textBaseline = "middle"; g.textAlign = "center"; var fit = 1; if (w.length > 5) fit = Math.min(1, 1.05 * R * .75 / w.split("").reduce(function (x, c) { return x + g.measureText(c).width + px * .035; }, 0)); px *= fit; g.font = "400 " + px + 'px "RXT Flex"'; var ws = w.split("").map(function (c) { return g.measureText(c).width + px * .035; }), sum = ws.reduce(function (x, y) { return x + y; }, 0), at = -sum / 2;
        w.split("").forEach(function (c, j) { var th = (at + ws[j] / 2) / (R * .75); g.save(); g.rotate(th); g.translate(R * .752, 0); g.rotate(Math.PI / 2); g.shadowColor = "rgba(0,10,5,.9)"; g.shadowBlur = 12; g.fillStyle = "#f4fbef"; g.fillText(c, 0, px * .05); g.restore(); at += ws[j]; });
        g.font = "italic 460 " + R * .105 + 'px "RXT Hand"'; g.rotate(Math.PI / 4); g.translate(R * .752, 0); g.rotate(Math.PI / 2); g.fillStyle = "#f3cd5a"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(["then", "then", "then", "again"][n], 0, 0); g.restore();
      });
    }
    sizes.push(face);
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
      ground.dial = A[0]; if (last !== A[0]) { last = A[0]; plate.style.transform = "rotate(" + A[0].toFixed(3) + "deg)"; }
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

  /* ------------------------------------------------------------ house rules: the glass over the fine print, the seal that catches the light */
  part(function () {
    var desk = $("#desk"), paper = $(".rx-paper", desk), loupe = $("#loupe"), glass = $(".loupe-glass", loupe), view = $(".loupe-view", loupe); if (!desk) return;
    $$(".micro span", paper).forEach(function (m) { m.textContent = new Array(4).join(m.textContent); });
    var Z = 2.5, copy = paper.cloneNode(true), P = { x: [0, 0], y: [0, 0], tx: 0, ty: 0 }, D = null, held = false, mine = false, toured = 0, tx = [0, 0], ty = [0, 0], q = 0;
    copy.removeAttribute("role"); copy.removeAttribute("aria-label"); view.appendChild(copy); var fq = 0, foils = $$(".foil", desk);
    sizes.push(function () { D = { w: desk.offsetWidth, h: desk.offsetHeight, l: paper.offsetLeft, t: paper.offsetTop, pw: paper.offsetWidth, ph: paper.offsetHeight, r: glass.offsetWidth / 2 }; view.style.width = D.w + "px"; view.style.height = D.h + "px"; copy.style.left = D.l + "px"; copy.style.top = D.t + "px"; copy.style.width = D.pw + "px"; if (!mine) { P.tx = D.l + D.pw * .95; P.ty = D.t + D.ph * .13; P.x[0] = P.tx + 90; P.y[0] = P.ty; } });
    drag(glass, { start: function (s) { held = mine = true; desk.classList.add("is-held"); buzz(6); }, move: function (s) { P.tx += s.dx; P.ty += s.dy; }, end: function () { held = false; desk.classList.remove("is-held"); P.tx = clamp(P.tx, 0, D.w); P.ty = clamp(P.ty, 0, D.h); } });
    paper.addEventListener("click", function (e) { var r = desk.getBoundingClientRect(); mine = true; P.tx = e.clientX - r.left; P.ty = e.clientY - r.top; buzz(5); });
    jobs.push(function (t, dt) {
      var r = seen(desk); if (!r || !D) return;
      if (!mine && !still() && r.top < H * .45) { if (!toured) toured = t; var k = (t - toured - 500) / 3400; if (k > 0 && k < 1) { var e = smooth(k); P.tx = D.l + D.pw * lerp(.12, .9, e); P.ty = D.t + D.ph * (.215 + .02 * (1 - e)); } else if (k >= 1) { P.tx = D.l + D.pw * .95; P.ty = D.t + D.ph * .13; } }
      ease(P.x, P.tx, held ? 420 : mine ? 60 : 24, dt); ease(P.y, P.ty, held ? 420 : mine ? 60 : 24, dt);
      loupe.style.transform = "translate3d(" + P.x[0].toFixed(1) + "px," + P.y[0].toFixed(1) + "px,0)";
      view.style.transform = "translate3d(" + (D.r - Z * P.x[0]).toFixed(1) + "px," + (D.r - Z * P.y[0]).toFixed(1) + "px,0) scale(" + Z + ")";
      var ax = 0, ay = 0; if (mouse.on && !still()) { ax = clamp((mouse.x - r.left) / r.width - .5, -.7, .7) * 13; ay = clamp((mouse.y - r.top) / r.height - .5, -.7, .7) * -10; } else if (!still()) { ax = Math.sin(t * .0006) * 4; ay = clamp((r.top + r.height / 2 - H / 2) / H, -1, 1) * 9; }
      ease(tx, ax, 22, dt); ease(ty, ay, 22, dt); var key = Math.round(tx[0] * 20) * 1000 + Math.round(ty[0] * 20), few = coarse ? 3 : 12; if (key !== q) { q = key; paper.style.transform = copy.style.transform = "rotate(-3deg) rotateX(" + ty[0].toFixed(2) + "deg) rotateY(" + tx[0].toFixed(2) + "deg)"; } key = Math.round(tx[0] * few) * 1000 + Math.round(ty[0] * few); if (key !== fq) { fq = key; foils.forEach(function (f) { f.style.setProperty("--tx", tx[0].toFixed(2)); f.style.setProperty("--ty", ty[0].toFixed(2)); }); }
    });
  });

  /* ------------------------------------------------------------ the handover: hands, a thread of light to pull, a rosette to wind */
  part(function () {
    var sec = $("#handover"), stage = $(".hand-stage", sec), hands = $(".hands", sec), pair = $$(".hand-side", sec), cv = $("#thread"), rc = $("#rosette"); if (!sec) return;
    var B = null, C = null, t_ = -1, met = false, pull = { x: [0, 0], y: [0, 0], on: false, let: 0, ax: 0, ay: 0 }, wind = [0, 0], turn = 0, was = "", hot = 0, drawn = false;
    new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { sec.classList.add("is-near"); o.disconnect(); } }, { rootMargin: "120% 0px" }).observe(sec);
    sizes.push(function () { B = board(cv, coarse ? 1.25 : 1.5); C = board(rc, 1.25); was = ""; });
    function tips() { var r = pair[0].getBoundingClientRect(), q = pair[1].getBoundingClientRect(), s = cv.getBoundingClientRect(); return { ax: r.right - r.width * .021 - s.left, ay: r.top + r.height * .735 - s.top, bx: q.left + q.width * .021 - s.left, by: q.top + q.height * .335 - s.top }; }
    drag(stage, { start: function (s, e) { if (e.target.closest("a,button")) return false; s.mode = null; }, move: function (s) { if (!s.mode) { var p = tips(), r = cv.getBoundingClientRect(); s.mode = Math.hypot(s.x0 - r.left - (p.ax + p.bx) / 2, s.y0 - r.top - (p.ay + p.by) / 2) < 210 ? "thread" : "wind"; } if (s.mode === "wind") { wind[1] += 0; turn += s.dx * .0042; s.w = s.vx * .0042; if (Math.floor(turn * 9) !== s.n) { s.n = Math.floor(turn * 9); tick(.5); buzz(2); } } }, end: function (s) { if (s.mode === "wind") wind[1] = clamp(s.w || 0, -7, 7); } });
    jobs.push(function (t, dt) {
      var r = seen(sec); if (!r || !B) return;
      var span = Math.max(1, sec.offsetHeight - H), p = still() ? 1 : clamp(-r.top / span + .12, 0, 1.12), k = smooth(clamp(p / .66, 0, 1));
      if (Math.abs(k - t_) > .0004) { t_ = k; stage.style.setProperty("--t", k.toFixed(4)); }
      if (met !== (k > .975)) { met = !met; sec.classList.toggle("is-met", met); if (met) { hot = 1; pluck(147, .6); setTimeout(function () { pluck(220, .5); }, 90); buzz(18); } }
      hot *= Math.exp(-1.1 * dt);
      if (mouse.on) pair.forEach(function (h) { var q = h.getBoundingClientRect(), x = Math.round((mouse.x - q.left) / 8) * 8, y = Math.round((mouse.y - q.top) / 8) * 8, key = x + "," + y; if (h._k !== key) { h._k = key; h.lastElementChild.style.setProperty("--hx", x + "px"); h.lastElementChild.style.setProperty("--hy", y + "px"); } });
      /* the thread */
      var T = tips(), cx = (T.ax + T.bx) / 2, cy = (T.ay + T.by) / 2, sr = cv.getBoundingClientRect(), mx = mouse.x - sr.left - cx, my = mouse.y - sr.top - cy; ground.tip = [sr.left + cx + pull.x[0], sr.top + cy + pull.y[0]]; var d = Math.hypot(mx, my), can = met && mouse.on && !still();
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
      turn += wind[1] * dt; wind[1] *= Math.exp(-1.5 * dt); var key2 = (p * (coarse ? 90 : 260) | 0) + "|" + turn.toFixed(coarse ? 2 : 3); if (key2 === was) return; was = key2;
      var c = C.g, cw = C.w, hw = cw / 2, grow = smooth(p / .8), lines = W < 861 ? 26 : 40; c.clearRect(0, 0, cw, cw); c.lineWidth = .8;
      for (var n = 0; n < lines; n++) {
        var f = n / (lines - 1), fold = 12, amp = (.05 + .11 * Math.sin(f * Math.PI)) * grow, rad = (.2 + .72 * f) * (.72 + .28 * grow), ph = turn * (1 + f * 5) * .5 + p * 1.3 + f * Math.PI * (2 + 1.5 * Math.sin(turn * .6)); c.beginPath();
        for (var s = 0, all = coarse ? 144 : 240; s <= all; s++) { var th = s / all * Math.PI * 2, rr = hw * clamp(rad + amp * Math.cos(fold * th + ph) * (n % 2 ? 1 : -1), 0, .995), x = hw + rr * Math.cos(th + turn * .12), y = hw + rr * Math.sin(th + turn * .12); s ? c.lineTo(x, y) : c.moveTo(x, y); }
        c.strokeStyle = (n % 5 === 2 ? "rgba(243,205,90," : "rgba(95,224,164,") + (.09 + .24 * grow * (1 - Math.abs(f - .55))).toFixed(3) + ")"; c.stroke();
      }
    });
  });

  /* ------------------------------------------------------------ the coin */
  part(function () {
    var box = $("#coin"), cv = $("canvas", box), btn = $(".coin-flip", box), say = $(".coin-said", box), sh = $(".coin-shadow", box); if (!box) return;
    var N = 30, F = [], ok = false, asked = false, B = null, fly = null, at = 0, lift = [0, 0], held = false, last = "", run = 0, best = 0, wob = 0, tw = 0;
    function load() { if (asked) return; asked = true; var left = N; for (var i = 0; i < N; i++) (function (i) { var m = new Image(); m.onload = function () { F[i] = m; if (!--left || i === 0) last = ""; ok = !left; }; m.src = "/silk/coin/" + (i < 10 ? "0" : "") + i + ".avif?2"; })(i); }
    new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { load(); o.disconnect(); } }, { rootMargin: "140% 0px" }).observe(box);
    sizes.push(function () { B = board(cv, 2); last = ""; });
    try { best = +sessionStorage.getItem("rxt-coin") || 0; } catch (e) {}
    function flip(power) {
      if (fly || !ok) return; var face = Math.random() < .5 ? 0 : 15, turns = Math.round(3 + power * 4), from = ((Math.round(at) % N) + N) % N, dur = still() ? .01 : .95 + power * .55;
      fly = { t0: performance.now(), dur: dur, from: from, go: turns * N + ((face - from + N) % N), h: Math.min(H * .5, 190 + power * 260), h0: lift[0], face: face }; say.style.opacity = 0; pluck(880, .35); buzz(10);
    }
    ground.coinIn = function () { if (fly || !ok || held) return; fly = { t0: performance.now(), dur: 1.25, from: ((Math.round(at) % N) + N) % N, go: 3 * N + ((0 - ((Math.round(at) % N) + N) % N + N) % N), h: Math.min(H * .22, 150), h0: 0, face: 0, quiet: true }; box.classList.add("is-whole"); };
    btn.addEventListener("click", function (e) { if (!e.detail) flip(.5); });
    drag(btn, { start: function () { if (fly) return false; held = true; load(); }, move: function (s) { lift[0] = clamp((s.y0 - s.y) * .7, -26, H * .3); lift[1] = 0; }, end: function (s) { held = false; flip(s.far < 8 ? .45 : clamp(-s.vy / 2200, .12, 1)); } });
    jobs.push(function (t, dt) {
      var r = seen(box); if (!r || !B || !F[0]) return;
      if (fly) {
        var k = (t - fly.t0) / 1000 / fly.dur;
        if (k >= 1) { at = fly.face; lift[0] = 0; lift[1] = 0; wob = 1; tw = t; if (fly.quiet) { fly = null; tick(2); buzz(12); return; } var good = fly.face === 0; run = good ? run + 1 : 0; if (run > best) { best = run; try { sessionStorage.setItem("rxt-coin", best); } catch (e) {} } fly = null; tick(2); pluck(660, .5); buzz([16, 40, 6]);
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
    var x = [0, 0], max = 1, held = false, n = 0, was = -1; sizes.push(function () { max = Math.max(1, box.clientWidth - cap.offsetWidth - cap.offsetLeft * 2); });
    drag(box, { start: function (s) { held = true; s.off = x[0]; box.classList.add("is-held"); buzz(6); }, move: function (s) { x[0] = clamp(s.off + s.x - s.x0, 0, max); x[1] = 0; var k = Math.floor(x[0] / max * 14); if (k !== n) { n = k; tick(.6); buzz(3); } }, end: function () { held = false; box.classList.remove("is-held"); if (x[0] > max * .9) { pluck(392, .8); setTimeout(function () { pluck(587, .7); }, 110); buzz([12, 30, 24]); link.click(); } } });
    jobs.push(function (t, dt) { if (!seen(box)) return; if (!held) ease(x, 0, 60, dt); if (Math.abs(x[0] - was) < .05) return; was = x[0]; cap.style.transform = "translate3d(" + x[0].toFixed(1) + "px,0,0)"; fill.style.width = cap.offsetLeft + cap.offsetWidth * .55 + x[0] + "px"; fill.style.opacity = clamp(x[0] / 30, 0, 1); word.style.opacity = 1 - clamp(x[0] / max * 1.7, 0, 1); });
  });

  /* ------------------------------------------------------------ the engraved rule: where you are, and a way to run the page under your thumb */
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
      if (!B) return; var p = clamp(Y / end(), 0, 1); ease(wave, hover >= 0 ? 1 : 0, 60, dt); var key = Math.round(p * 1500) + "|" + Math.round(hover) + "|" + Math.round(wave[0] * 50); if (key === was) return; was = key;
      var g = B.g, h = B.h, w = B.w, c = 72; g.clearRect(0, 0, w, h); g.strokeStyle = g.fillStyle = getComputedStyle(rule).color;
      for (var i = 0; i <= c; i++) { var y = 1 + i / c * (h - 2), big = marks.some(function (m) { return Math.abs(m.p * h - y) < h / c / 2; }), near = hover >= 0 ? Math.exp(-Math.pow((y - hover) / 26, 2)) * wave[0] : 0, here = Math.exp(-Math.pow((y - p * h) / 9, 2)), len = (big ? 15 : 7) + near * 22 + here * 14; g.globalAlpha = clamp((big ? .85 : .4) + near * .5 + here * .6, 0, 1); g.lineWidth = big ? 1.4 : 1; g.beginPath(); g.moveTo(w, y); g.lineTo(w - len, y); g.stroke(); }
      g.globalAlpha = 1;
      if (held) marks.forEach(function (m) { m.a.classList.toggle("is-near", Math.abs(m.p * h - hover) < 14); });
    });
  });

  /* ------------------------------------------------------------ the bar on top, and the clock */
  part(function () {
    var ist = $("[data-ist]"), lastY = 0, sec = -1;
    jobs.push(function (t) {
      body.classList.toggle("scrolled", Y > 30);
      if (Math.abs(Y - lastY) > 8) { body.classList.toggle("bar-up", Y > lastY && Y > 260); lastY = Y; }
      var n = Math.floor(Date.now() / 1000); if (ist && n !== sec) { sec = n; ist.textContent = new Date().toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit" }) + " IST"; }
    });
    $$('a[href^="#"]', top).forEach(function (a) { if (a.hasAttribute("data-signin") || a.hash.indexOf("#/") === 0 || !a.hash) return; a.addEventListener("click", function (e) { var el = doc.getElementById(a.hash.slice(1)); if (!el) return; e.preventDefault(); el.scrollIntoView({ behavior: still() ? "auto" : "smooth" }); }); });
  });

  /* what moves.js needs from here */
  window.rxtLand = { F: F, coarse: coarse, jobs: jobs, sizes: sizes, mouse: mouse, ground: ground, seen: seen, part: part, get W() { return W; }, get H() { return H; }, get Y() { return Y; }, get V() { return V; } };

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
    if (t - before < 10) return;   // a screen that shows 120 pictures a second gets 60 good ones
    var on = body.classList.contains("landing") && !doc.hidden; if (!on) { wasOn = false; return; } if (!wasOn) { wasOn = true; before = t; measure(); }
    var dt = clamp((t - before) / 1000, .001, .05); before = t; var y = window.scrollY; V = lerp(V, (y - Y) / dt, .25); Y = y;
    for (var i = 0; i < jobs.length; i++) { try { jobs[i](performance.now(), dt); } catch (e) { if (!jobs[i].bad) { jobs[i].bad = 1; if (window.console) console.warn("land:", e); } } }
  }
  requestAnimationFrame(frame);
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(measure);
  window.addEventListener("load", function () { setTimeout(measure, 60); });
  if ("ResizeObserver" in window) { var h0 = 0; new ResizeObserver(function () { var h = root.scrollHeight; if (Math.abs(h - h0) > 4) { h0 = h; clearTimeout(tm); tm = setTimeout(measure, 160); } }).observe(top); }
})();
