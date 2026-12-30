// The crossing: when you have just signed in, the rosette of the landing page comes apart. Its rings open at the top, roll out into straight lines and run
// down the desk, past your note, to the reach landscape below; there look/land.js lets them come down from the same edge the first time you see it.
// It lies over a page that is already there and working, takes no tap, lasts about a second and is gone the moment you touch, scroll or type. Nobody waits
// for it: if it isn't here yet when the desk opens, or a device is slow, or less motion is asked for, the desk simply opens.
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)"), LAST = 1120, TAU = Math.PI * 2, STOP = ["pointerdown", "touchstart", "wheel", "keydown"];
  // the same lathe work as the rosette (look/opening.js): petals, curves, inner, outer, scallop, lobes, twist, phase, and how large its plate is
  var SETS = [["#2f8f68", 1, [24, 14, 0.86, 1, 0, 6, 0, 0]], ["#c9963f", 0.837, [12, 20, 0.56, 0.88, 0.25, 12, 0.7, 0.4]], ["#2f8f68", 0.574, [8, 22, 0.24, 0.6, 0.2, 8, 1.1, 0]], ["#2f8f68", 0.574, [5, 20, 0.05, 0.3, 0, 5, 0.5, 0]]];
  var clamp = function (v) { return Math.min(1, Math.max(0, v)); }, soft = function (t) { t = clamp(t); return t * t * (3 - 2 * t); }, mix = function (a, b, k) { return a + (b - a) * k; };
  var now = null;
  window.rxtCrossing = function () {
    if (now || reduce.matches || document.hidden) return;
    var rim = document.querySelector(".rim"), b = rim && rim.getBoundingClientRect(), W = window.innerWidth, H = window.innerHeight, small = W <= 900, x = W / 2, y = H * 0.42, R = Math.min(W, H) * 0.4;
    if (b && b.width > 40 && b.left + b.width / 2 > 0 && b.left + b.width / 2 < W && b.top + b.height / 2 > 0 && b.top + b.height / 2 < H) { x = b.left + b.width / 2; y = b.top + b.height / 2; R = b.width / 2; }      // it starts where you last saw it
    var c = document.createElement("canvas"), g = c.getContext("2d"), dpr = Math.min(small ? 1.5 : 2, window.devicePixelRatio || 1); if (!g) return;
    c.setAttribute("aria-hidden", "true"); c.className = "crossing"; c.style.cssText = "position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:40;pointer-events:none;max-width:none"; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); document.documentElement.appendChild(c); g.scale(dpr, dpr); g.lineJoin = "round";
    var lines = [], every = small ? 2 : 1, P = small ? 110 : 170;
    SETS.forEach(function (s) { var q = s[2], K = R * s[1] * 0.916; for (var j = 0; j < q[1]; j += every) lines.push({ ink: s[0], q: q, K: K, j: j, mid: (q[2] + q[3]) / 2 * K, amp: (q[3] - q[2]) / 2 * K }); });
    lines.sort(function (a, z) { return z.mid - a.mid || a.j - z.j; }); lines.forEach(function (l, i) { l.o = i / (lines.length - 1); });          // the outermost ring opens first and lands lowest
    var t0 = 0, slow = 0, was = 0, off = 0, raf = 0;
    var end = function () { cancelAnimationFrame(raf); STOP.forEach(function (n) { window.removeEventListener(n, stop, true); }); c.remove(); now = null; };
    var stop = function () { if (off) return; off = performance.now(); setTimeout(function () { if (now === c) end(); }, 180); };      // the timer sees to it on a device that draws too slowly to fade
    STOP.forEach(function (n) { window.addEventListener(n, stop, { capture: true, passive: true }); });
    var draw = function (T) {
      var land = document.getElementById("land"), foot = land ? Math.min(H + 30, land.getBoundingClientRect().top + 60) : H + 30, top = Math.max(0, foot - H * 0.34); g.clearRect(0, 0, W, H);
      lines.forEach(function (l) {
        var k = soft((T - 70 - l.o * 190) / 430), fall = clamp((T - 400 - l.o * 210) / 500), go = fall * fall * (3 - 2 * fall), q = l.q, turn = TAU * (1 - k), L = mix(TAU * l.mid, W * 1.12, k), wave = Math.pow(1 - k, 1.4);
        var ax = mix(x, W / 2, k), ay = mix(y + l.mid, y + (0.5 - l.o) * R * 1.1, k); ay = mix(ay, mix(foot, top, l.o), go) + (go > 0 ? go * go * 40 : 0); var a = mix(0.82, 0.5, go) * (1 - soft((T - 690 - l.o * 180) / 240)); if (a < 0.01) return;
        g.globalAlpha = a * (off ? clamp(1 - (performance.now() - off) / 130) : 1); g.strokeStyle = l.ink; g.lineWidth = small ? 1.1 : 1; g.beginPath();
        for (var i = 0; i <= P; i++) {
          var u = i / P - 0.5, f = turn * u, sx = Math.abs(f) < 1e-3 ? 1 : Math.sin(f) / f, sy = Math.abs(f) < 1e-3 ? 0 : (1 - Math.cos(f)) / f, a_ = Math.PI / 2 - TAU * u;               // a ring cut at the top, bent less and less until it lies straight
          var r = (l.mid * Math.sin(q[5] * a_ + q[7]) * q[4] * 0.35 + l.amp * Math.sin(q[0] * a_ + q[6] * Math.sin(q[5] * a_) + TAU * l.j / q[1])) * wave, px = ax + L * u * sx + Math.sin(f) * r, py = ay - L * u * sy + Math.cos(f) * r;
          if (i) g.lineTo(px, py); else g.moveTo(px, py);
        }
        g.stroke();
      });
    };
    var frame = function (t) {
      if (!t0) t0 = was = t; if (t - was > 55 && t - t0 > 60) slow++; was = t; if (t - t0 > LAST || slow > 3 || (off && t - off > 140) || document.hidden) return end();
      draw(t - t0); raf = requestAnimationFrame(frame);
    };
    now = c; draw(0); raf = requestAnimationFrame(frame); setTimeout(function () { if (now === c) end(); }, LAST + 500);
  };
})();
