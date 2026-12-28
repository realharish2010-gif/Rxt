/* world.js: the kit behind RXT's little money world. Decoration only: nothing here changes what a link, button,
   form or page does, and every page reads the same without it.
     rxtWorld.sky     which light it is in India now (morning, midday, evening, night), and the mix for any hour
     rxtWorld.loop    a frame loop that only runs while its element is on screen and the tab is open
     rxtWorld.spring  a number on a spring
     rxtWorld.ship    the pill airship: 16 pictures of one turn, a drawn propeller, halves that open
     rxtWorld.coins   coins that burst, fall and spin (one small sprite sheet)
     rxtWorld.drag    one drag gesture for mouse, pen and touch
   The pictures are rendered ahead of time (dashboard/world-kit), so there is no 3D engine to download here. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var W = window.rxtWorld = {
    calm: function () { return reduce.matches; },
    clamp: function (v, a, b) { return v < a ? a : v > b ? b : v; },
    mix: function (a, b, t) { return a + (b - a) * t; },
    smooth: function (t) { t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); },
  };
  var clamp = W.clamp, mix = W.mix, smooth = W.smooth;

  // ------------------------------------------------------------ pictures
  var V = "?8";                                            // these are cached for a week: raise it when a picture changes
  var avif = null;                                         // null until known; webp is the safe answer
  W.avif = new Promise(function (ok) {
    var i = new Image();
    i.onload = function () { avif = i.width > 0; ok(avif); };
    i.onerror = function () { avif = false; ok(false); };
    i.src = "data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADrbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAAB5pbG9jAAAAAEQAAAEAAQAAAAEAAAETAAAAJgAAAChpaW5mAAAAAAABAAAAGmluZmUCAAAAAAEAAGF2MDFDb2xvcgAAAABqaXBycAAAAEtpcGNvAAAAFGlzcGUAAAAAAAAAAgAAAAIAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAABdpcG1hAAAAAAAAAAEAAQQBAoMEAAAALm1kYXQSAAoIGAA2iAhoNCAyGBlHh4Yhh5555oAAAJBAyRxgkXgQTzjxyg==";
  });
  W.picture = function (name) {                            // resolves to an <img> that is ready to draw
    return W.avif.then(function (ok) {
      return new Promise(function (done, no) {
        var i = new Image();
        i.decoding = "async";
        i.onload = function () { (i.decode ? i.decode() : Promise.resolve()).then(function () { done(i); }, function () { done(i); }); };
        i.onerror = no;
        i.src = "/world/" + name + (ok ? ".avif" : ".webp") + V;
      });
    });
  };

  // ------------------------------------------------------------ the light in India
  // Each light holds for its part of the day and hands over during the hours between.
  var LIGHTS = ["morning", "midday", "evening", "night"];
  var TURNS = [[5, 6.6, "night", "morning"], [10, 11.6, "morning", "midday"], [15.6, 17.4, "midday", "evening"], [18.6, 20, "evening", "night"]];
  W.sky = {
    lights: LIGHTS,
    hour: function (d) {                                   // the hour in India, whatever clock the reader is on
      d = d || new Date();
      return (d.getUTCHours() + d.getUTCMinutes() / 60 + d.getUTCSeconds() / 3600 + 5.5) % 24;
    },
    at: function (h) {                                     // { a: light, b: next light, t: how far between them }
      h = ((h % 24) + 24) % 24;
      for (var i = 0; i < 4; i++) {
        var q = TURNS[i];
        if (h >= q[0] && h < q[1]) return { a: q[2], b: q[3], t: smooth((h - q[0]) / (q[1] - q[0])) };
      }
      return { a: h < 5 || h >= 20 ? "night" : h < 10 ? "morning" : h < 15.6 ? "midday" : "evening", b: null, t: 0 };
    },
    name: function (h) { var m = W.sky.at(h); return m.t > 0.5 ? m.b : m.a; },
  };

  // ------------------------------------------------------------ frames, springs
  W.loop = function (el, fn) {
    var seen = !("IntersectionObserver" in window), id = 0, last = 0, held = false;
    function frame(now) {
      id = 0;
      if (!seen || held || document.hidden) return;
      var dt = clamp((now - last) / 1000 || 0.016, 0.001, 0.05);   // a frame can be stamped a little before the wake-up
      last = now;
      if (fn(dt, now / 1000) === false) return;
      id = requestAnimationFrame(frame);
    }
    function wake() { if (!id && seen && !held && !document.hidden) { last = performance.now(); id = requestAnimationFrame(frame); } }
    if (!seen) new IntersectionObserver(function (es) { seen = es[es.length - 1].isIntersecting; if (seen) wake(); }, { rootMargin: "80px" }).observe(el);
    document.addEventListener("visibilitychange", wake);
    return { wake: wake, hold: function (v) { held = v; wake(); }, seen: function () { return seen; } };
  };
  W.spring = function (x, k, z) {
    var c = 2 * (z === undefined ? 1 : z) * Math.sqrt(k), s = { x: x, v: 0, to: x };
    s.step = function (dt) {
      for (var n = Math.max(1, Math.ceil(dt / 0.012)), h = dt / n; n-- > 0;) { s.v += (k * (s.to - s.x) - c * s.v) * h; s.x += s.v * h; }
      return s.x;
    };
    s.still = function (e) { return Math.abs(s.to - s.x) < e && Math.abs(s.v) < e * 4; };
    return s;
  };

  // ------------------------------------------------------------ one drag for every pointer
  W.drag = function (el, on) {
    var id = null, x0 = 0, y0 = 0;
    el.addEventListener("pointerdown", function (e) {
      if (id !== null || (e.pointerType === "mouse" && e.button)) return;
      if (on.start && on.start(e) === false) return;
      id = e.pointerId; x0 = e.clientX; y0 = e.clientY;
      try { el.setPointerCapture(id); } catch (x) {}
    });
    el.addEventListener("pointermove", function (e) { if (e.pointerId === id) on.move(e, e.clientX - x0, e.clientY - y0); });
    function end(e) { if (e.pointerId !== id) return; id = null; if (on.end) on.end(e, e.clientX - x0, e.clientY - y0); }
    el.addEventListener("pointerup", end); el.addEventListener("pointercancel", end); el.addEventListener("lostpointercapture", end);
  };

  // a canvas that keeps its pixels in step with its size
  W.canvas = function (cv, cap) {
    var g = cv.getContext("2d"), o = { g: g, w: 0, h: 0, k: 1 };
    o.fit = function () {
      var k = Math.min(cap || 1.5, window.devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight;
      if (w === o.w && h === o.h && k === o.k) return false;
      o.w = w; o.h = h; o.k = k; cv.width = Math.max(1, Math.round(w * k)); cv.height = Math.max(1, Math.round(h * k));
      return true;
    };
    o.clear = function () { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.setTransform(o.k, 0, 0, o.k, 0, 0); };
    o.fit();
    window.addEventListener("resize", o.fit, { passive: true });
    return o;
  };

  // ------------------------------------------------------------ coins
  var sheet = null, FR = 24;
  function coinSheet() { return sheet || (sheet = W.picture("coins").then(function (i) { sheet.img = i; return i; }, function () {})); }
  W.coins = function () {
    coinSheet();
    var all = [];
    var C = {
      all: all,
      burst: function (x, y, n, o) {
        o = o || {};
        for (var i = 0; i < n; i++) {
          var a = (o.a === undefined ? -Math.PI / 2 : o.a) + (Math.random() - 0.5) * (o.spread || 2.4), v = (o.v || 420) * (0.45 + Math.random() * 0.75);
          all.push({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: (o.r || 15) * (0.7 + Math.random() * 0.6), f: Math.random() * FR, s: 14 + Math.random() * 22, t: 0, life: o.life || 2.4, g: o.g || 900 });
        }
        if (all.length > 160) all.splice(0, all.length - 160);
      },
      step: function (dt, floor) {
        for (var i = all.length; i--;) {
          var c = all[i];
          c.t += dt; c.vy += c.g * dt; c.vx *= 1 - 0.35 * dt; c.x += c.vx * dt; c.y += c.vy * dt; c.f += c.s * dt;
          if (floor && c.y > floor - c.r && c.vy > 0) { c.y = floor - c.r; c.vy *= -0.42; c.vx *= 0.7; c.s *= 0.7; }
          if (c.t > c.life) all.splice(i, 1);
        }
        return all.length;
      },
      draw: function (g) {
        for (var i = 0; i < all.length; i++) { var c = all[i]; g.globalAlpha = clamp((c.life - c.t) * 3, 0, 1); W.coin(g, c.x, c.y, c.r, c.f); }
        g.globalAlpha = 1;
      },
    };
    return C;
  };
  W.coin = function (g, x, y, r, f) {
    if (!sheet || !sheet.img) { coinSheet(); return; }
    var i = sheet.img, s = i.height, n = ((Math.floor(f) % FR) + FR) % FR;
    g.drawImage(i, n * s, 0, s, s, x - r * 1.12, y - r * 1.12, r * 2.24, r * 2.24);
  };

  // ------------------------------------------------------------ the airship
  // One canvas. yaw -60 (nose toward you) to +15 (nose turned away); tilt is its bank in degrees; open 0..1 parts the halves.
  var YAWS = 16, Y0 = -60, YS = 5, RATIO = 0.76, OPEN_YAW = -20;
  W.ship = function (cv, o) {
    o = o || {};
    var c = W.canvas(cv, 2), S = { yaw: -20, tilt: 0, open: 0, spin: 0, speed: 1, ready: false, spots: {} };
    var pics = [], front = null, back = null, map = null, asked = false;
    function load() {
      if (asked) return; asked = true;
      var first = Math.round((S.yaw - Y0) / YS);
      fetch("/world/ship.json" + V).then(function (r) { return r.json(); }).then(function (j) { map = j; }, function () {});
      W.picture("ship-" + pad(first)).then(function (i) {
        pics[first] = i; S.ready = true; cv.classList.add("on"); if (o.ready) o.ready();
        if (o.one) return;
        var order = []; for (var n = 0; n < YAWS; n++) if (n !== first) order.push(n);
        order.sort(function (a, b) { return Math.abs(a - first) - Math.abs(b - first); });
        (function next() { var n = order.shift(); if (n === undefined) { halves(); return; } W.picture("ship-" + pad(n)).then(function (i) { pics[n] = i; next(); }, next); })();
      });
    }
    function halves() { W.picture("ship-front").then(function (i) { front = i; }); W.picture("ship-back").then(function (i) { back = i; }); }
    function pad(n) { return (n < 10 ? "0" : "") + n; }
    function nearest(n) { for (var d = 0; d < YAWS; d++) { if (pics[n - d]) return n - d; if (pics[n + d]) return n + d; } return -1; }
    S.load = load; S.fit = c.fit;
    S.canOpen = function () { return !!(front && back); };
    // where a point of the ship sits on the canvas, in css pixels, from the numbers written when it was rendered
    S.at = function (key) {
      if (!map) return null;
      var f = clamp((S.yaw - Y0) / YS, 0, YAWS - 1), i = Math.floor(f), t = f - i, a = map[i][key], b = map[Math.min(YAWS - 1, i + 1)][key];
      var m = map[i].mid, x = mix(a[0], b[0], t) * c.w, y = mix(a[1], b[1], t) * c.h, r = S.tilt * Math.PI / 180, cx = m[0] * c.w, cy = m[1] * c.h;
      if (S.open > 0.01) { var s = shift(); if (key === "green" || key === "nose") { x += s[0]; y += s[1]; } else { x -= s[0]; y -= s[1]; } }
      return [cx + (x - cx) * Math.cos(r) - (y - cy) * Math.sin(r), cy + (x - cx) * Math.sin(r) + (y - cy) * Math.cos(r)];
    };
    function shift() { var m = map[8], d = S.open * 0.9; return [(m.axis[0] - m.mid[0]) * c.w * d, (m.axis[1] - m.mid[1]) * c.h * d]; }
    function propeller(g, dx, dy) {
      if (!map) return;
      var f = clamp((S.yaw - Y0) / YS, 0, YAWS - 1), i = Math.floor(f), t = f - i, A = map[i], B = map[Math.min(YAWS - 1, i + 1)];
      var P = function (k) { return [mix(A[k][0], B[k][0], t) * c.w + dx, mix(A[k][1], B[k][1], t) * c.h + dy]; };
      var p = P("prop"), u = P("pt"), v = P("ps"), ux = u[0] - p[0], uy = u[1] - p[1], vx = v[0] - p[0], vy = v[1] - p[1];
      var fast = clamp(S.speed, 0.3, 3);
      g.save();
      g.beginPath();
      for (var k = 0; k <= 40; k++) { var a = k / 40 * Math.PI * 2; g.lineTo(p[0] + Math.cos(a) * ux + Math.sin(a) * vx, p[1] + Math.cos(a) * uy + Math.sin(a) * vy); }
      g.fillStyle = "rgba(255,226,150," + (0.10 + fast * 0.03) + ")"; g.fill(); g.lineWidth = 1; g.strokeStyle = "rgba(255,226,150,.35)"; g.stroke();
      for (var b = 0; b < 3; b++) {
        for (var q = 0; q < 4; q++) {                       // each blade with its own short blur
          var th = S.spin + b * Math.PI * 2 / 3 - q * 0.13 * fast, w = 0.17;
          g.beginPath(); g.moveTo(p[0], p[1]);
          [[0.45, -w], [0.95, -w * 0.72], [1.0, 0.02], [0.9, w * 0.35], [0.4, w * 0.3]].forEach(function (n) {
            var ca = Math.cos(th + n[1]) * n[0], sa = Math.sin(th + n[1]) * n[0]; g.lineTo(p[0] + ca * ux + sa * vx, p[1] + ca * uy + sa * vy);
          });
          g.closePath(); g.fillStyle = "rgba(" + (q ? "255,214,120," + (0.32 - q * 0.08) : "232,176,64,.95") + ")"; g.fill();
        }
      }
      g.restore();
    }
    S.draw = function (dt) {
      if (reduce.matches) dt = 0;                          // the propeller rests too
      if (!S.ready) return;
      S.spin += dt * 15 * S.speed;
      c.clear();
      var g = c.g, f = clamp((S.yaw - Y0) / YS, 0, YAWS - 1), i = Math.floor(f), t = smooth((f - i - 0.25) / 0.5), m = map ? map[i].mid : [0.5, 0.45];
      g.save();
      g.translate(m[0] * c.w, m[1] * c.h); g.rotate(S.tilt * Math.PI / 180); g.translate(-m[0] * c.w, -m[1] * c.h);
      if (S.open > 0.004 && front && back && map) {
        var s = shift(); S.yaw = OPEN_YAW;
        propeller(g, -s[0], -s[1]);
        g.drawImage(back, -s[0], -s[1], c.w, c.h); if (o.inside) o.inside(g, c, s); g.drawImage(front, s[0], s[1], c.w, c.h);
      } else {
        if (S.yaw < 3) propeller(g, 0, 0);
        var a = nearest(i), b = t > 0.01 && pics[i + 1] ? i + 1 : -1;
        if (a >= 0) g.drawImage(pics[a], 0, 0, c.w, c.h);
        if (b >= 0 && b !== a) { g.globalAlpha = t; g.drawImage(pics[b], 0, 0, c.w, c.h); g.globalAlpha = 1; }
        if (S.yaw >= 3) propeller(g, 0, 0);
      }
      g.restore();
    };
    return S;
  };
  W.shipRatio = RATIO;
})();
