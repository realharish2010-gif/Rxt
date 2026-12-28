/* the combined look, on two screens. The numbers on the second one are samples. */
(function () {
  "use strict";
  var D = document, K = window.RXTKit, T = window.RXTThreads, W = window.RXTWorld, CAP = window.RXTLetters.CAP, $ = function (s, r) { return (r || D).querySelector(s); }, $$ = function (s, r) { return [].slice.call((r || D).querySelectorAll(s)); };
  function ist() { var d = new Date(Date.now() + 330 * 6e4); return d.getUTCHours() * 60 + d.getUTCMinutes() + d.getUTCSeconds() / 60; }
  /* opening */
  var hero = $(".hero"); function plan(w, h) { var tall = w / h < .86, g = Math.max(18, Math.min(60, w * .031)), y = $(".h-pre").offsetTop + $(".h-pre").offsetHeight; if (tall) { var c = Math.min(w * .44, h * .215), gap = c * .075, y0 = y + 14; return { tall: true, end: y0 + c * 2 + gap, lines: [{ t: "AUTO", x: g, y: y0 + c, s: c / CAP, w: w - g * 2 }, { t: "PILOT", x: g, y: y0 + c * 2 + gap, s: c / CAP, w: w - g * 2 }] }; } var cap = Math.min(w * .247, h * .40), yb = y + Math.max(18, h * .026) + cap; return { end: yb, lines: [{ t: "AUTOPILOT", x: g, y: yb, s: cap / CAP, w: w - g * 2 }] }; }
  function put() { var r = hero.getBoundingClientRect(); var p = plan(r.width, r.height), im = $(".w-pic img", hero); hero.style.setProperty("--end", p.end.toFixed(0) + "px"); im.style.top = (p.end - (p.tall ? 487.1 / 390 : 536.1 / 1440) * r.width).toFixed(0) + "px"; }
  function start() {
    put(); addEventListener("resize", put);
    W(hero, { lines: function (w, h) { return plan(w, h).lines; }, pill: function (w, h) { var p = plan(w, h), e = 1 - p.end / h * 2; return p.tall ? { x: .03, y: e + .06, R: Math.min(.15, w / h * .32), a: .40 } : { x: w / h * .47, y: e - .28, R: .265, a: .36 }; } });
    var band = $(".band"); W(band, { lines: function (w, h) { var g = Math.max(18, Math.min(60, w * .031)); if (w / h < 1.2) { var W2 = w - g * 2, c1 = Math.min(w * .33, h * .27), c2 = window.RXTLetters.tall("AT A GLANCE", W2, h * .27, 38); return [{ t: "TODAY,", x: g, y: 82 + c1, s: c1 / CAP, w: W2 }, { t: "AT A GLANCE", x: g, y: 82 + c1 + c2 + 22, s: c2 / CAP, w: W2 }]; } var cap = window.RXTLetters.tall("TODAY, AT A GLANCE", w - g * 2, h * .46); return [{ t: "TODAY, AT A GLANCE", x: g, y: 96 + cap, s: cap / CAP, w: w - g * 2 }]; }, pill: function (w, h) { return w / h < 1.2 ? { x: w / h * .52, y: -.60, R: .13, a: 2.62 } : { x: w / h * .62, y: -.36, R: .30, a: 2.80 }; } });
  }
  if (W) D.fonts.load('60px "RXT Flex"').then(function () { requestAnimationFrame(start); });
  setInterval(clock, 1000); function clock() { var m = ist(), s = Math.floor(m * 60) % 60; $$("[data-ist]").forEach(function (e) { e.textContent = T.hm(Math.floor(m)) + ":" + (s < 10 ? "0" : "") + s; }); } clock();
  /* the day */
  var SL = [{ name: "Morning", from: 420, to: 630, done: 548 }, { name: "Midday", from: 720, to: 900, done: 761 }, { name: "Evening", from: 1110, to: 1350 }], tEl = $(".day-t"), say = $(".day-say"), was = "";
  T.day($(".day-cv"), { slots: SL, now: ist, say: function (m, s, n) { var a = T.hm(m), b = T.daySay(m, s, n); if (a !== was) { was = a; tEl.textContent = a; } if (say.textContent !== b) { say.textContent = b; if (tEl._s) K.buzz(6); tEl._s = 1; } } });
  var rng = $(".bud input"); T.budget($(".bud-cv"), rng, {}); rng.addEventListener("input", function () { $("[data-usd]").textContent = rng.value; $("[data-week]").textContent = "About " + Math.round(rng.value / 3.1) + " Reels a week"; });
  var HIST = [[2, 1, 2], [2, 2, 1], [1, 2, 2], [2, 0, 2], [2, 1, 2], [2, 2, 2], [1, 2, 0], [2, 1, 2], [2, 2, 2], [2, 2, 1], [1, 2, 2], [2, 0, 2], [2, 2, 2], [2, 2, 3]], tip = $(".two-tip"), tip0 = tip.textContent;
  T.grid($(".two-cv"), HIST, { pick: function (d, k) { if (d < 0) { tip.textContent = tip0; return; } var x = new Date(Date.now() + 330 * 6e4 - (13 - d) * 864e5); tip.textContent = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][x.getUTCDay()] + " " + x.getUTCDate() + ", " + SL[k].name.toLowerCase() + ": " + ["no post", "posted late", "posted on time", "still to come"][HIST[d][k]]; } });
  $$(".fig canvas").forEach(function (c) { T.comb(c, +c.dataset.lit, +c.dataset.all); });
  $$(".gsw").forEach(function (s) { T.cable($("canvas", s), s); s.addEventListener("click", function () { var on = s.getAttribute("aria-checked") !== "true"; s.setAttribute("aria-checked", on); $(".gsw-on", s).textContent = on ? "On" : "Off"; K.buzz(on ? [8, 30, 14] : 8); }); });
  /* posts: glass over each cover follows your finger */
  var strip = $(".reels-in"), sx = false; if (K.fine.matches) K.drag(strip, { start: function () { sx = false; }, move: function (dx) { strip.scrollLeft -= dx; if (Math.abs(dx) > 3) sx = true; } }); strip.addEventListener("click", function (e) { if (sx) { e.preventDefault(); sx = false; } }, true);
  $$(".reel").forEach(function (p) { p.addEventListener("pointermove", function (e) { var r = p.firstChild.getBoundingClientRect(); p.style.setProperty("--x", ((e.clientX - r.left) / r.width).toFixed(3)); p.style.setProperty("--y", ((e.clientY - r.top) / r.height).toFixed(3)); }); });
  addEventListener("scroll", function () { var v = innerHeight; $$(".reel").forEach(function (p) { var r = p.getBoundingClientRect(); if (r.top < v && r.bottom > 0) p.style.setProperty("--s", ((r.left + r.width / 2) / innerWidth - .5).toFixed(3)); }); }, { passive: true }); strip.addEventListener("scroll", function () { dispatchEvent(new Event("scroll")); }, { passive: true });
})();
