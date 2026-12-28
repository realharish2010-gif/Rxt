/* stone-desk.js: what moves on the signed-in pages. Style: stone-desk.css. app.js draws every page and owns every number,
   button and form; this file only dresses what is already there and passes presses on to the page's own controls, so a
   page works the same without it. It looks again whenever app.js redraws, and sleeps when nothing is moving. */
(function () {
  "use strict";
  var F = window.rxtFeel, doc = document, body = doc.body, page = doc.getElementById("page"); if (!F || !page) return;
  var $ = F.$, $$ = F.$$, still = F.still, fine = F.fine, clamp = F.clamp, lerp = F.lerp, smooth = F.smooth, ease = F.ease, drag = F.drag, board = F.board, tick = F.tick, pluck = F.pluck, buzz = F.buzz;
  var W = window.innerWidth, H = window.innerHeight, until = 0, on = false, before = 0, jobs = [], mouse = { x: W * .7, y: 260, on: false };
  var inApp = function () { return body.classList.contains("app"); };
  function make(tag, cls, html) { var e = doc.createElement(tag); e.className = cls; e.setAttribute("aria-hidden", "true"); if (html) e.innerHTML = html; return e; }
  function wake(ms) { until = Math.max(until, performance.now() + (ms || 900)); if (!on) { on = true; before = performance.now(); requestAnimationFrame(frame); } }
  function frame() {
    var t = performance.now(), dt = clamp((t - before) / 1000, .001, .05), busy = false; before = t;
    if (inApp() && !doc.hidden) for (var i = 0; i < jobs.length; i++) { try { busy = jobs[i](t, dt) || busy; } catch (e) { if (!jobs[i].bad) { jobs[i].bad = 1; if (window.console) console.warn("desk:", e); } } }
    if (busy || t < until) requestAnimationFrame(frame); else on = false;
  }

  /* ------------------------------------------------------------ the slab behind a page's title, and the light on it */
  var slab = null, L = { x: [W * .86, 0], y: [120, 0], swept: 0 };
  function dressHead() {
    var head = $(":scope > .page-head", page); if (!head) { slab = null; return; }
    if ($(":scope > .ph-slab", head)) return;
    var s = make("div", "ph-slab", '<div class="torch"><div class="torch-in"><i class="torch-stone"></i></div></div>'); head.appendChild(s);
    var em = $("h1 em", head), n = em && em.nextSibling, more = false; while (n) { if (n.className !== "sr-only" && n.textContent.trim()) more = true; n = n.nextSibling; } if (em && !more) head.classList.add("is-two");   // "Reel / genres", but "What the bot is doing" stays together
    slab = { el: s, torch: $(".torch", s), inn: $(".torch-in", s), d: 0 }; L.swept = performance.now(); wake(2600);
    head.addEventListener("pointerdown", function (e) {
      if (e.target.closest("a,button,input,.ph-ticker") || still()) return; var r = s.getBoundingClientRect(), i = make("i", "ring-out"); i.style.left = e.clientX - r.left + "px"; i.style.top = e.clientY - r.top + "px"; s.appendChild(i); setTimeout(function () { i.remove(); }, 1950);
    });
  }
  jobs.push(function (t, dt) {
    if (!slab || !slab.el.isConnected) return false; var r = slab.el.getBoundingClientRect(); if (r.bottom < 0) return false;
    slab.d = slab.torch.offsetWidth; slab.torch.classList.add("is-lit"); slab.inn.style.setProperty("--sw", r.width + "px"); slab.inn.style.setProperty("--sh", r.height + "px");
    var tx = mouse.x, ty = mouse.y, k = (t - L.swept) / 2200; if (!fine || !mouse.on) { tx = W * (.62 + .3 * Math.sin(window.scrollY * .004)); ty = r.height * .42 + r.top; } if (k < 1 && !still()) { tx = lerp(W * .05, tx, smooth(k)); }
    ease(L.x, tx, 60, dt); ease(L.y, ty, 60, dt); var x = L.x[0] - r.left, y = L.y[0] - r.top;
    slab.torch.style.transform = "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px,0)"; slab.inn.style.transform = "translate3d(" + (slab.d / 2 - x).toFixed(1) + "px," + (slab.d / 2 - y).toFixed(1) + "px,0)";
    return Math.abs(L.x[1]) + Math.abs(L.y[1]) > 2;
  });
  /* the title's letters thicken near the light (magnet.js already makes them lean) */
  var letters = null;
  function swell() {
    var h = $(":scope > .page-head h1", page); if (!h || !fine || still()) return;
    if (!letters || letters.h !== h || !letters.l.length || !letters.l[0].el.isConnected) { var r0 = h.getBoundingClientRect(); letters = { h: h, size: parseFloat(getComputedStyle(h).fontSize), l: $$(".mc", h).map(function (e) { var r = e.getBoundingClientRect(); return { el: e, x: r.left - r0.left + r.width / 2, y: r.top - r0.top + r.height / 2, k: 0 }; }) }; }
  }
  jobs.push(function (t, dt) {
    if (!letters || !letters.h.isConnected) return false; var r = letters.h.getBoundingClientRect(); if (r.bottom < 0) return false; var moving = false, reach = letters.size * 1.1;
    letters.l.forEach(function (l) { var to = mouse.on ? Math.pow(clamp(1 - Math.hypot(mouse.x - r.left - l.x, mouse.y - r.top - l.y) / reach, 0, 1), 1.3) : 0, n = lerp(l.k, to, 1 - Math.exp(-9 * dt)); if (Math.abs(n - l.k) < .002 && to === 0) n = 0; if (n !== l.k) { l.k = n; moving = moving || Math.abs(to - n) > .004; l.el.style.fontVariationSettings = n ? '"opsz" ' + lerp(letters.size, 46, n).toFixed(0) + ',"wght" ' + (350 + 300 * n).toFixed(0) : ""; } });
    return moving;
  });

  /* ------------------------------------------------------------ rows of words that can be thrown: the ribbon and the foot */
  function throwable(box, track) {
    if (box._thrown) { box._thrown.track = track; return; } var me = box._thrown = { track: track, live: false, x: 0, v: 0, held: false };
    function take() { if (me.live) return; var m = new DOMMatrixReadOnly(getComputedStyle(me.track).transform); me.x = m.m41; me.half = me.track.scrollWidth / 2; me.live = true; me.track.style.animation = "none"; }
    function put() { me.track.style.transform = "translate3d(" + me.x.toFixed(1) + "px,0,0)"; }
    drag(box, { start: function () { take(); me.held = true; me.v = 0; box.classList.add("is-held"); put(); wake(); }, move: function (s) { me.x += s.dx; me.v = s.vx; put(); }, end: function (s) { me.held = false; me.v = clamp(s.vx, -5200, 5200); box.classList.remove("is-held"); wake(); } });
    jobs.push(function (t, dt) {
      if (!me.live || !me.track.isConnected) return false; if (me.half) me.x = ((me.x % me.half) - me.half) % me.half;
      if (me.held) { put(); return true; } me.v *= Math.exp(-1.6 * dt); me.x += (me.v - (still() ? 0 : 26)) * dt; put();
      var r = box.getBoundingClientRect(); return r.bottom > 0 && r.top < H && !still() || Math.abs(me.v) > 20;
    });
  }

  /* ------------------------------------------------------------ figures you can flick: every digit is a drum */
  function drums(v) {
    if (v._d || !/\d/.test(v.firstChild ? v.firstChild.nodeValue || "" : "")) return; v._d = 1; var S = null;
    function build() {
      if (S) return S; var txt = v.firstChild.nodeValue.trimEnd(), box = make("span", "drums"), list = [];
      txt.split("").forEach(function (c) { if (/\d/.test(c)) { var d = doc.createElement("span"), n = doc.createElement("i"), col = ""; d.className = "drum"; d.innerHTML = '<span style="visibility:hidden">' + c + "</span>"; for (var i = 0; i < 12; i++) col += (i ? "<br>" : "") + i % 10; n.innerHTML = col; d.appendChild(n); box.appendChild(d); list.push({ el: n, p: +c, v: 0, to: +c, end: false }); } else { var o = doc.createElement("span"); o.style.whiteSpace = "pre"; o.textContent = c; box.appendChild(o); } });
      v.appendChild(box); v.classList.add("is-rolling"); S = { box: box, l: list, h: 0, held: false, n: 0 }; S.h = parseFloat(getComputedStyle(v).fontSize); return S;
    }
    drag(v, {
      start: function () { build().held = true; wake(); },
      move: function (s) { S.l.forEach(function (d, i) { d.p -= s.dy / S.h * (1 + (S.l.length - 1 - i) * -.18 + .3); d.v = -s.vy / S.h; d.end = false; }); },
      end: function (s) { S.held = false; var f = s.far < 7 ? 20 : clamp(-s.vy / S.h, -46, 46); S.l.forEach(function (d, i) { d.v = f * (.7 + i * .22) || 0; }); buzz(8); wake(); }
    });
    jobs.push(function (t, dt) {
      if (!S) return false; if (!v.isConnected) { S = null; return false; } var done = !S.held;
      S.l.forEach(function (d, i) {
        if (!S.held) { if (!d.end) { d.v *= Math.exp(-1.35 * dt); d.p += d.v * dt; if (Math.abs(d.v) < 5) { d.end = true; var up = d.v >= 0, base = Math.floor(d.p / 10) * 10 + d.to; d.goal = up ? (base < d.p ? base + 10 : base) : (base > d.p ? base - 10 : base); d.s = [d.p, d.v]; } done = false; } else { ease(d.s, d.goal, 30, dt); d.p = d.s[0]; if (Math.abs(d.p - d.goal) > .004 || Math.abs(d.s[1]) > .03) done = false; } }
        var m = ((d.p % 10) + 10) % 10; d.el.style.transform = "translate3d(0," + (-m).toFixed(3) + "em,0)"; if (i === S.l.length - 1 && Math.floor(d.p) !== S.n) { S.n = Math.floor(d.p); tick(.5); if (S.held) buzz(2); }
      });
      if (done) { S.box.remove(); v.classList.remove("is-rolling"); S = null; tick(1.4); return false; } return true;
    });
  }

  /* ------------------------------------------------------------ the day as an arc: run along it to see each hour */
  var arc = null;
  function dressArc() {
    var day = $("#day", page); if (!day) { arc = null; return; } if ($(".arc", day)) return;
    var track = $(".track", day), nowEl = $(".track-now", day); if (!track || !nowEl) return;
    var box = make("div", "arc", '<canvas></canvas><div class="arc-say"><b></b><span></span></div>'); track.parentNode.insertBefore(box, track); day.classList.add("has-arc");
    arc = { day: day, box: box, cv: $("canvas", box), b: $("b", box), s: $("span", box), B: null, u: [0, 0], aim: null, rest: 0, last: "", q: -1, born: performance.now(), cards: $$(".slots > .slot", day) };
    drag(box, { start: function (s) { arc.held = true; aim(s); }, move: aim, end: function () { arc.held = false; arc.rest = performance.now() + 1500; wake(3200); } });
    if (fine) { box.addEventListener("pointermove", function (e) { if (!arc.held && e.pointerType === "mouse") { aim(e); arc.rest = performance.now() + 700; wake(1800); } }); box.addEventListener("pointerleave", function () { arc.rest = 0; wake(1500); }); }
    wake(2400);
  }
  function aim(p) { var r = arc.box.getBoundingClientRect(), x = (p.clientX === undefined ? p.x : p.clientX) - r.left - arc.cx, y = (p.clientY === undefined ? p.y : p.clientY) - r.top - arc.cy, a = Math.atan2(Math.min(-1, y), x); arc.aim = clamp((a + Math.PI) / Math.PI, 0, 1); wake(); }
  function pct(s) { return (s.match(/-?[\d.]+(?=%)/g) || []).map(Number); }
  function readDay() {
    var n = $(".track-now", arc.day), from = +n.dataset.from, to = +n.dataset.to;
    return { from: from, to: to, now: pct(n.style.left)[0] / 100, wins: $$(".track-win", arc.day).map(function (w, i) { var l = pct(w.style.left)[0], p = pct(w.style.width), c = arc.cards[i]; return { a: l / 100, b: (l + (p.length > 1 ? p[0] - p[1] : p[0])) / 100, cls: w.className.replace("track-win", "").trim(), name: $("b", w).textContent, say: c ? ($(".badge:not(.brand)", c) || {}).textContent || "" : "" }; }), posts: $$(".track-post", arc.day).map(function (p) { return pct(p.style.left)[0] / 100; }) };
  }
  jobs.push(function (t, dt) {
    if (!arc || !arc.day.isConnected) return false; var r = arc.box.getBoundingClientRect(); if (r.bottom < 0 || r.top > H || !r.width) return false;
    if (!arc.B || Math.abs(arc.B.w - r.width) > 1 || Math.abs(arc.B.h - arc.box.offsetHeight) > 1) { arc.B = board(arc.cv, 2); arc.last = ""; }
    var D = readDay(), w = arc.B.w, h = arc.B.h, R = Math.min(w / 2 - (w < 600 ? 22 : 54), h - (w < 600 ? 34 : 52)); arc.cx = w / 2; arc.cy = h - 4;
    var going = !arc.held && t > arc.rest, goal = arc.aim === null || going ? D.now : arc.aim; if (going) arc.aim = null; if (!arc.seen) { arc.seen = t; arc.u[0] = 0; }
    ease(arc.u, goal, arc.aim === null ? 22 : 190, still() ? 1 : dt); var u = arc.u[0], min = D.from + u * (D.to - D.from), scrub = arc.aim !== null, q = Math.round(min / 15); if (q !== arc.q) { arc.q = q; if (scrub) { tick(q % 4 ? .5 : 1.2); if (arc.held) buzz(q % 4 ? 2 : 7); } }
    if (!scrub && Math.abs(u - D.now) < .0006) min = D.from + D.now * (D.to - D.from);
    var css = getComputedStyle(body), light = doc.documentElement.dataset.desk === "light", key = [u.toFixed(4), D.now, light, w, D.wins.map(function (x) { return x.cls; })].join("|"), sm = Math.round(scrub ? Math.round(min / 5) * 5 : min), hh = Math.floor(sm / 60) % 24, mm = sm % 60, inside = null;
    D.wins.forEach(function (x, i) { if (u >= x.a && u <= x.b) inside = i; });
    var next = D.wins.filter(function (x) { return x.a > u; })[0], txt = (hh < 10 ? "0" : "") + hh + ":" + (mm < 10 ? "0" : "") + mm; if (arc.b.textContent !== txt) arc.b.textContent = txt;
    var line = inside !== null ? D.wins[inside].name + (D.wins[inside].say ? ", " + D.wins[inside].say.charAt(0).toLowerCase() + D.wins[inside].say.slice(1) : "") : next ? "Next up, " + next.name.toLowerCase() : "The day's slots are over"; if (arc.s.textContent !== line) arc.s.textContent = line;
    arc.day.classList.toggle("is-scrub", scrub && inside !== null); arc.cards.forEach(function (c, i) { c.classList.toggle("is-lit", scrub && i === inside); });
    var grow = still() ? 1 : smooth((t - arc.seen) / 1500); key += grow.toFixed(3); if (key === arc.last) return false; arc.last = key;
    var g = arc.B.g, cx = arc.cx, cy = arc.cy, th = w < 600 ? 17 : 30, A = function (v) { return Math.PI + v * Math.PI; }, gold = light ? "#7d5c17" : "#e6cb93", ink = light ? "#0a2f23" : "#eee9da", span = D.to - D.from; g.clearRect(0, 0, w, h); g.lineCap = "butt";
    function ringArc(rad, wd, a, b, st) { g.beginPath(); g.arc(cx, cy, rad, A(a), A(Math.max(a, b))); g.lineWidth = wd; g.strokeStyle = st; g.stroke(); }
    ringArc(R, th + 10, 0, grow, light ? "rgba(10,47,35,.1)" : "rgba(0,9,6,.62)"); ringArc(R + th / 2 + 5, 1, 0, grow, light ? "rgba(125,92,23,.6)" : "rgba(230,203,147,.6)"); ringArc(R - th / 2 - 5, 1, 0, grow, light ? "rgba(125,92,23,.4)" : "rgba(230,203,147,.34)");
    /* the hours */
    for (var m = Math.ceil(D.from / 15) * 15; m <= D.to; m += 15) { var v = (m - D.from) / span; if (v > grow) break; var hr = m % 60 === 0, big = m % 180 === 0, r0 = R - th / 2 - 12, near = Math.exp(-Math.pow((v - u) * 26, 2)), r1 = r0 - (big ? 20 : hr ? 13 : 6) - near * 16, c = Math.cos(A(v)), s = Math.sin(A(v)); g.beginPath(); g.moveTo(cx + c * r0, cy + s * r0); g.lineTo(cx + c * r1, cy + s * r1); g.lineWidth = big ? 1.5 : 1; g.strokeStyle = gold; g.globalAlpha = clamp((big ? .95 : hr ? .6 : .28) + near * .6, 0, 1); g.stroke(); if (big && m < D.to) { g.globalAlpha = .9; g.fillStyle = ink; g.font = "400 " + (w < 600 ? 13 : 19) + 'px "Playfair RXT", serif'; g.textAlign = "center"; g.textBaseline = "middle"; var rt = r1 - (w < 600 ? 13 : 20); g.fillText(m / 60, cx + c * rt, cy + s * rt); } } g.globalAlpha = 1;
    /* the slots, in enamel */
    D.wins.forEach(function (x, i) {
      var b = Math.min(x.b, grow); if (b <= x.a) return; var lit = i === inside, gr = g.createRadialGradient(cx, cy, R - th / 2, cx, cy, R + th / 2), T = { done: ["#0e5a41", "#2f9a72", "#0c4a35"], open: ["#b48f4c", "#f3dfae", "#b8924d"], still: ["#b48f4c", "#f3dfae", "#b8924d"], gone: ["#4c1a16", "#8d3a31", "#431512"], off: light ? ["#c9c4b2", "#dcd7c6", "#c9c4b2"] : ["#0b241b", "#14382b", "#0b241b"], "": light ? ["#b9c6b8", "#d6dfd2", "#b4c2b4"] : ["#0a3527", "#175a44", "#082c20"] }, c = T[x.cls.split(" ")[0]] || T[""]; gr.addColorStop(0, c[0]); gr.addColorStop(.58, c[1]); gr.addColorStop(1, c[2]);
      if (lit) ringArc(R, th + 22, x.a, b, light ? "rgba(125,92,23,.16)" : "rgba(230,203,147,.2)"); ringArc(R, th, x.a, b, gr); g.save(); g.beginPath(); g.arc(cx, cy, R + th / 2, A(x.a), A(b)); g.arc(cx, cy, R - th / 2, A(b), A(x.a), true); g.closePath(); g.lineWidth = 1.2; g.strokeStyle = gold; g.stroke(); g.restore();
      var mid = A((x.a + x.b) / 2), rl = R + th / 2 + (w < 600 ? 14 : 24); if (grow > (x.a + x.b) / 2) { g.save(); g.translate(cx + Math.cos(mid) * rl, cy + Math.sin(mid) * rl); g.rotate(mid + Math.PI / 2); g.fillStyle = lit ? gold : ink; g.font = "400 " + (w < 600 ? 14 : 22) + 'px "Playfair RXT", serif'; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(x.name, 0, 0); g.restore(); }
    });
    D.posts.forEach(function (p) { if (p > grow) return; var x = cx + Math.cos(A(p)) * R, y = cy + Math.sin(A(p)) * R, rr = w < 600 ? 5 : 8, k = g.createRadialGradient(x - rr * .4, y - rr * .4, 0, x, y, rr); k.addColorStop(0, "#fffbe9"); k.addColorStop(.5, "#ecd19a"); k.addColorStop(1, "#8f6a2c"); g.beginPath(); g.arc(x, y, rr + 2.5, 0, 7); g.fillStyle = "rgba(0,9,6,.55)"; g.fill(); g.beginPath(); g.arc(x, y, rr, 0, 7); g.fillStyle = k; g.fill(); });
    /* the hand */
    var ca = Math.cos(A(u)), sa = Math.sin(A(u)), a0 = R * (w < 600 ? .74 : .7), a1 = R + th / 2 + 9; g.beginPath(); g.moveTo(cx + ca * a0, cy + sa * a0); g.lineTo(cx + ca * a1, cy + sa * a1); g.lineWidth = 2.4; g.strokeStyle = light ? "#0a2f23" : "#fff6dc"; g.shadowColor = light ? "transparent" : "rgba(255,232,178,.9)"; g.shadowBlur = 16; g.stroke(); g.shadowBlur = 0;
    g.beginPath(); g.arc(cx + ca * a0, cy + sa * a0, w < 600 ? 4 : 5.5, 0, 7); g.fillStyle = gold; g.fill();
    return true;
  });

  /* ------------------------------------------------------------ fourteen days of tiles */
  function dressTiles() {
    var grid = $(".fn-grid", page); if (!grid || grid._t) return; grid._t = 1; var cells = $$(".fn-day", grid).map(function (d, x) { return $$(".fn", d).map(function (c, y) { return { el: c, x: x, y: y, k: 0 }; }); }).reduce(function (a, b) { return a.concat(b); }, []), over = false, px = 0, py = 0;
    function strike(cx, cy) { if (still()) return; cells.forEach(function (c) { var d = Math.hypot(c.x - cx, (c.y - cy) * 1.2); setTimeout(function () { c.el.classList.remove("is-struck"); void c.el.offsetWidth; c.el.classList.add("is-struck"); if (c.y === 0) tick(.35); }, d * 46); }); }
    grid.addEventListener("pointermove", function (e) { over = true; px = e.clientX; py = e.clientY; wake(); }); grid.addEventListener("pointerleave", function () { over = false; wake(); });
    grid.addEventListener("pointerdown", function (e) { var c = cells.filter(function (q) { return q.el === e.target.closest(".fn"); })[0]; if (c) { strike(c.x, c.y); buzz([6, 40, 4]); } });
    if ("IntersectionObserver" in window && !still()) new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { o.disconnect(); strike(13, 1); } }, { threshold: .5 }).observe(grid);
    jobs.push(function (t, dt) {
      if (!grid.isConnected) return false; var busy = false; if (!over && !cells.some(function (c) { return c.k > 0; })) return false;
      cells.forEach(function (c) { var to = 0, r; if (over) { r = c.el.getBoundingClientRect(); var dx = px - r.left - r.width / 2, dy = py - r.top - r.height / 2; to = Math.pow(clamp(1 - Math.hypot(dx, dy) / 190, 0, 1), 1.6) * .8; } var n = lerp(c.k, to, 1 - Math.exp(-11 * dt)); if (n < .004) n = 0; if (Math.abs(n - c.k) > .002 || n === 0 && c.k) { c.el.style.setProperty("--k", n.toFixed(3)); if (r) { c.el.style.setProperty("--fx", (px - r.left).toFixed(0) + "px"); c.el.style.setProperty("--fy", (py - r.top).toFixed(0) + "px"); } busy = true; } c.k = n; });
      return busy;
    });
  }

  /* ------------------------------------------------------------ switches with one plate of gold that slides, or can be thrown */
  var plates = {};
  function dressSegs() {
    $$(".seg[role='radiogroup']", page).forEach(function (seg) {
      if (seg._p) return; seg._p = 1; var bs = $$("button", seg), id = seg.id || bs.map(function (b) { return b.textContent; }).join(), plate = make("i", "seg-plate"), x = [0, 0], w = [0, 0], first = true, held = null, want = null, wait = 0, sawBox = false, at = -1; if (!bs.some(function (b) { return b.classList.contains("on"); })) return;
      seg.insertBefore(plate, seg.firstChild); seg.classList.add("has-plate");
      var onB = function () { return bs.filter(function (b) { return b.classList.contains("on"); })[0] || bs[0]; };
      function choose(b) { if (b.disabled) return; want = b; wait = performance.now() + 7000; sawBox = false; wake(7200); }
      seg.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b && b !== onB()) choose(b); });
      drag(seg, { late: true, start: function (s) { if (bs[0].disabled) return false; s.off = x[0]; held = s; wake(); }, move: function (s) { if (s.far > 7) { s.go = true; x[0] = clamp(s.off + s.x - s.x0, 5, seg.clientWidth - w[0] - 5); x[1] = 0; } }, end: function (s) { held = null; if (s.go) { var mid = x[0] + w[0] / 2 + clamp(s.vx * .08, -90, 90), b = bs.slice().sort(function (a, c) { return Math.abs(a.offsetLeft + a.offsetWidth / 2 - mid) - Math.abs(c.offsetLeft + c.offsetWidth / 2 - mid); })[0]; tick(1.4); buzz(10); if (b !== onB()) { choose(b); setTimeout(function () { b.click(); }, 80); } } wake(1500); } });
      jobs.push(function (t, dt) {
        if (!seg.isConnected) return false; var b = onB(), box = doc.getElementById("modal"), up = box && !box.hidden; if (up) sawBox = true; if (want && (want === b || t > wait || sawBox && !up && (wait = Math.min(wait, t + 900), t > wait - 10))) want = null; var g = want || b;
        if (first) { first = false; x[0] = plates[id] ? plates[id].x : g.offsetLeft; w[0] = plates[id] ? plates[id].w : g.offsetWidth; if (still()) { x[0] = g.offsetLeft; w[0] = g.offsetWidth; } }
        if (!(held && held.go)) { ease(x, g.offsetLeft, 210, still() ? 1 : dt); ease(w, g.offsetWidth, 210, still() ? 1 : dt); if (at >= 0 && at !== bs.indexOf(g)) { tick(1.2); buzz(8); } at = bs.indexOf(g); }
        plates[id] = { x: x[0], w: w[0] }; plate.style.transform = "translate3d(" + x[0].toFixed(1) + "px,0,0)"; plate.style.width = w[0].toFixed(1) + "px"; bs.forEach(function (q) { q.style.color = Math.abs(q.offsetLeft + q.offsetWidth / 2 - x[0] - w[0] / 2) < q.offsetWidth / 2 ? "#021711" : ""; });
        return !!held || Math.abs(x[1]) > .5 || Math.abs(x[0] - g.offsetLeft) > .4 || !!want;
      }); wake(1200);
    });
  }

  /* ------------------------------------------------------------ the latest posts, spread like prints on a table */
  var fan = null;
  function dressFan() {
    var g = $("#latest-posts", page), cards = g ? $$(":scope > .post-card", g) : []; if (cards.length < 3) { if (fan && fan.g === g) fan = null; return; } if (fan && fan.cards[0] === cards[0] && cards[0].isConnected) return;
    g.classList.add("is-fan"); fan = { g: g, cards: cards, f: [0, 0], to: 0, top: -1, w: 0 }; if (g._f) { wake(1600); return; } g._f = 1;
    function at(p) { var r = g.getBoundingClientRect(); fan.to = clamp((p.x - r.left - fan.fw / 2) / fan.step, 0, fan.cards.length - 1); wake(); }
    g.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse") at({ x: e.clientX }); });
    drag(g, { late: true, start: function (s) { if (!s.touch) return false; }, move: function (s) { if (s.far > 7) at(s); }, end: function () {} });
    g.addEventListener("focusin", function (e) { var i = fan.cards.indexOf(e.target.closest(".post-card")); if (i >= 0) { fan.to = i; wake(); } }); wake(1600);
  }
  jobs.push(function (t, dt) {
    if (!fan || !fan.g.isConnected) return false; var r = fan.g.getBoundingClientRect(), n = fan.cards.length; if (!r.width) return false;
    if (fan.w !== r.width) { fan.w = r.width; fan.fw = Math.round(clamp(r.width * .27, 168, 330)); fan.step = (r.width - fan.fw) / (n - 1); fan.g.style.setProperty("--fw", fan.fw + "px"); fan.f[1] = .001; }
    ease(fan.f, fan.to, 95, still() ? 1 : dt); var f = fan.f[0], raw = fan.cards.map(function (c, i) { var d = i - f; return i * fan.step + Math.sign(d) * fan.fw * .34 * (1 - Math.exp(-Math.abs(d) * 1.6)); }), lo = raw[0], hi = raw[n - 1], room = r.width - fan.fw, top = Math.round(f);
    fan.cards.forEach(function (c, i) { var d = i - f, x = (raw[i] - lo) / (hi - lo) * room; c.style.transform = "translate3d(" + x.toFixed(1) + "px," + (Math.min(3, Math.abs(d)) * 7 - Math.max(0, 1 - Math.abs(d)) * 14).toFixed(1) + "px,0) rotate(" + (clamp(d, -3, 3) * 1.7).toFixed(2) + "deg) scale(" + (1 - Math.min(3, Math.abs(d)) * .022).toFixed(4) + ")"; c.style.zIndex = String(50 - Math.round(Math.abs(d) * 4)); });
    if (top !== fan.top) { fan.top = top; fan.cards.forEach(function (c, i) { c.classList.toggle("is-top", i === top); }); tick(.8); buzz(4); }
    return Math.abs(fan.f[1]) > .004 || Math.abs(f - fan.to) > .003;
  });

  /* ------------------------------------------------------------ looking again after every redraw */
  function dress() {
    if (!inApp()) return; W = window.innerWidth; H = window.innerHeight; [dressHead, dressArc, dressTiles, dressSegs, dressFan].forEach(function (f) { try { f(); } catch (e) { if (window.console) console.warn("desk:", e); } });
    var tk = $(".ph-ticker", page); if (tk && tk.firstChild) throwable(tk, tk.firstChild); var ft = $(".app-foot-band"); if (ft) throwable(ft, $(".app-foot-track", ft));
    if (body.dataset.route === "overview") $$(".ov-stats .value:not(.value-badge)", page).forEach(drums);
    if (jobs.length > 80) jobs = jobs.slice(0, 4).concat(jobs.slice(-60));
  }
  var tm = 0; new MutationObserver(function () { if (tm) return; tm = setTimeout(function () { tm = 0; dress(); }, 50); }).observe(page, { childList: true, subtree: true }); setTimeout(dress, 60);
  new MutationObserver(function () { letters = null; setTimeout(dress, 80); wake(600); }).observe(body, { attributes: true, attributeFilter: ["class", "data-route"] }); new MutationObserver(function () { if (arc) arc.last = ""; wake(800); }).observe(doc.documentElement, { attributes: true, attributeFilter: ["data-desk"] });
  window.addEventListener("pointermove", function (e) { if (!inApp()) return; mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = e.pointerType === "mouse"; if (e.clientY + window.scrollY < 1100) { swell(); wake(700); } var b = e.target.closest && e.target.closest(".btn"); if (b) b.style.setProperty("--mx", (e.clientX - b.getBoundingClientRect().left).toFixed(0) + "px"); }, { passive: true });
  window.addEventListener("scroll", function () { if (inApp()) wake(400); }, { passive: true }); window.addEventListener("resize", function () { letters = null; if (inApp()) { H = window.innerHeight; W = window.innerWidth; wake(600); } });
})();
