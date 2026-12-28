/* the masthead of every signed-in page, and the way its silk lies and moves. On each page one length of silk hangs from the top with the
   title cast in it; as you scroll it is drawn up, a narrow selvage keeps you company down one side, and at the foot the silk rises
   again with a light over it. The pill lies in the masthead and scrolls away with it: it never travels. Every page has its own fold, its own side and its own way of breathing (IDLE).
   Pictures of the same scenes, for browsers without WebGL, are in /silk/heads/ and /silk/day/heads/. */
(function () {
  "use strict";
  var H = {"overview":["TODAY, AT A GLANCE",["TODAY,","AT A GLANCE"],0,17,[0.62,-0.44,0.28,2.8],[0.52,-0.42,0.15,2.62],0],"new":["MAKE A NEW POST",["MAKE A","NEW POST"],0.35,31,[0.76,-0.42,0.27,0.42],[0.4,-0.36,0.15,0.5],1],"queue":["OUR OWN POSTS",["OUR OWN","POSTS"],-0.45,44,[-0.6,-0.5,0.24,0.22],[-0.42,-0.42,0.145,0.3],0],"slots":["DAILY SLOTS",["DAILY","SLOTS"],-0.62,12,[0.3,-0.52,0.23,0.05],[0.25,-0.38,0.15,0.05],0],"genres":["REEL GENRES",["REEL","GENRES"],0.8,63,[0.66,-0.6,0.21,2.62],[0.4,-0.5,0.13,2.6],1],"music":["REEL MUSIC",["REEL","MUSIC"],1.25,28,[-0.4,-0.54,0.25,-0.3],[-0.35,-0.44,0.15,-0.3],0],"styles":["REEL STYLES",["REEL","STYLES"],0.15,52,[0.64,-0.52,0.27,0.42],[0.42,-0.42,0.155,0.6],0],"posts":["EVERY POST",["EVERY","POST"],-0.2,71,[-0.66,-0.56,0.25,2.74],[0.38,-0.44,0.15,0.8],0],"analytics":["ANALYTICS INTELLIGENCE",["ANALYTICS","INTELLIGENCE"],0.5,83,[0.58,-0.46,0.25,0.34],[0.35,-0.4,0.14,0.3],1],"learning":["AI LEARNING ENGINE",["AI LEARNING","ENGINE"],-0.9,37,[0.02,-0.5,0.25,3.36],[-0.3,-0.4,0.15,3.4],0],"trends":["CREATIVE INTELLIGENCE",["CREATIVE","INTELLIGENCE"],1.0,95,[0.76,-0.46,0.25,2.4],[0.5,-0.36,0.15,2.1],0],"runs":["WHAT THE BOT IS DOING",["WHAT THE BOT","IS DOING"],-0.55,58,[0.44,-0.5,0.22,0.12],[0.2,-0.4,0.15,0.1],0],"alerts":["BOT ALERTS",["BOT","ALERTS"],0.1,23,[0.62,-0.52,0.26,2.72],[0.42,-0.46,0.145,2.7],0],"reports":["THE BOT'S REPORTS",["THE BOT'S","REPORTS"],-0.1,104,[-0.52,-0.48,0.26,2.92],[-0.35,-0.4,0.15,2.9],0],"audit":["WHO DID WHAT",["WHO DID","WHAT"],0.62,115,[0.34,-0.56,0.25,0.34],[0.35,-0.38,0.16,0.5],0]};   // [title, title on two lines, turn of the folds, seed, pill on a wide screen, pill on a phone, opens]
  var L = window.RXTLetters, clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; }, smooth = function (v) { v = clamp(v, 0, 1); return v * v * (3 - 2 * v); };
  var narrow = function (w, band) { return w / band < 1.2; };
  /* side of the selvage, how wide it is, its wave, waves per screen, how deep the engraving stands */
  var SIDE = { overview: [1, 1, .07, 1.5], "new": [-1, .8, .05, 1.1], queue: [1, .9, .04, 3.4], slots: [-1, 1.1, .10, 1.2], genres: [1, 1.2, .12, .9], music: [-1, .7, .03, 6.5], styles: [1, 1.5, .10, .8], posts: [-1, .8, .06, 1.6], analytics: [1, .9, .05, 2.4], learning: [-1, 1.1, .13, 1.0], trends: [1, 1, .08, 1.7], runs: [-1, .8, .04, 4.2], alerts: [1, .9, .06, 1.8], reports: [-1, 1, .05, 1.0], audit: [1, .6, .02, 2.0] };
  /* how each page's silk breathes when nobody touches it: o.hem moves the lower edge of the masthead, o.side the selvage */
  var S = Math.sin, IDLE = {
    overview: function (t, o) { o.hem += .035 * S(t * .7); o.half *= 1 + .12 * S(t * .7 + 1); },                                  // a slow breath
    "new": function (t, o) { o.tilt += .030 * S(t * .5); },                                                                       // a sheet being laid out
    queue: function (t, o) { o.side += .05 * Math.asin(S(t * .55)); },                                                            // the shuttle of a loom
    slots: function (t, o) { var p = t % 5.4, k = 0; [0, .7, 1.4].forEach(function (a) { k += Math.exp(-Math.pow((p - a - .4) * 5, 2)); }); o.half *= 1 + .45 * k; o.hem -= .03 * k; },   // three beats, then a rest
    genres: function (t, o) { o.turn += .22 * S(t * .19); },                                                                      // a bolt being unrolled
    music: function (t, o) { o.wave += (o.play ? .05 : .012) * Math.abs(S(t * (o.play ? 5.2 : 1.1))); o.many += .6 * S(t * .4); },    // a string
    styles: function (t, o) { o.half *= 1 + .10 * S(t * .45); o.turn += .08 * S(t * .3); },                                       // cloth on a dressmaker's stand
    posts: function (t, o) { o.hem += .022 * S(t * .4); },
    analytics: function (t, o) { var p = t % 4.2, st = Math.floor(t / 4.2) % 3, k = smooth(p / .9); o.half *= .82 + .16 * (st === 0 ? k : st === 1 ? 1 + k * .6 : 1.6 * (1 - k)); },   // it climbs in steps
    learning: function (t, o) { o.turn += t * .012 % 6.283; o.wave += .03 * S(t * .6); },                                         // it never quite settles
    trends: function (t, o) { o.flow = t * 9; o.tilt += .02 * S(t * .8); },                                                       // everything drifts upward
    runs: function (t, o) { o.flow = -t * 11; },                                                                                  // it runs
    alerts: function (t, o) { if (o.alarm) { o.half *= 1 + .10 * Math.max(0, S(t * 3.1)); o.hem += .012 * S(t * 6.2); } else o.hem += .015 * S(t * .3); },   // a pulse, when something is wrong
    reports: function (t, o) { o.hem += .012 * S(t * .25); },
    audit: function (t, o) { o.wave *= .6; }                                                                                      // a ruled page
  };
  function lines(n, w, hh) {
    var h = H[n] || H.overview, g = clamp(w * .031, 18, 60), W = w - g * 2, y = 74, o = [];
    if (narrow(w, hh)) { h[1].forEach(function (t) { var c = L.tall(t, W, w * .31, 38); y += c; o.push({ t: t, x: g, y: y, s: c / L.CAP, w: W }); y += 15; }); return o; }
    var c = L.tall(h[0], W, hh * .45); return [{ t: h[0], x: g, y: 118 + c, s: c / L.CAP, w: W }];
  }
  /* where the pill lies in the masthead, in pixels of the page */
  function pill(n, w, hh) { var h = H[n] || H.overview, p = narrow(w, hh) ? h[5] : h[4]; return { x: w / 2 + w / 2 * p[0], y: (1 - p[1]) * hh / 2, r: p[2] * hh / 2, a: p[3] }; }
  /* m: w, h (screen), Y (scrolled), t, band (height of the masthead), foot (where the foot begins), lampFoot [x, y, r], alarm, play, day */
  function flow(n, m) {
    var h = H[n] || H.overview, sd = SIDE[n] || SIDE.overview, U = 2 / m.h, a = m.w / m.h, thin = narrow(m.w, m.band), P = pill(n, m.w, m.band), k = smooth((m.Y - m.band * .30) / (m.band * .75)), s = sd[0];
    var o = { hem: 1 - (m.band * (m.day ? thin ? .84 : .94 : thin ? .70 : .72) - m.Y) * U, tilt: thin ? .10 : h[4][0] > 0 ? .16 : -.16, turn: h[2] + k * .5 * s, half: (thin ? .06 : .135) * sd[1], side: 0, wave: sd[2], many: sd[3], flow: 0, alarm: m.alarm, play: m.play }; if (IDLE[n]) IDLE[n](m.t, o);
    var top = o.hem > 1 + a * Math.abs(o.tilt) + .5, end = 1 - (m.foot + m.h * .10 - m.Y) * U, low = end < -1.6, foot = top && m.Y > m.band;
    var A = foot ? [1.571 - .07 * s, end - 3.4, 3.4, .10, 1.4] : [1.571 + o.tilt, o.hem + 3.4, 3.4, .06, 1.3], B = [.05 * s, s * (a + (thin ? .045 : -.02) + (1 - k) * .95) + o.side, o.half, o.wave, o.many];
    var up = m.Y > P.y + P.r * 2.4, q = up ? m.lampFoot : [P.x, P.y, P.r], at = [(q[0] - m.w / 2) * U, 1 - (q[1] - m.Y) * U, q[2] * U, up ? 2.86 : P.a, .24];
    return { rib: A.concat(B), soft: thin ? .20 : .28, turn: o.turn, floor: k * -.16 + .40, level: 1, lamp: at, pill: up ? [at[0], at[1], 0, 0, .24] : at, open: h[6] && !up ? .9 : 0, shift: m.Y * .55 + o.flow, lit: .22, foot: foot, up: up, idle: top && low };
  }
  window.RXTHeads = { side: function (n) { return (H[n] || H.overview)[2] >= 0 ? 1 : -1; }, names: Object.keys(H), has: function (n) { return !!H[n]; }, lines: lines, pill: pill, flow: flow, narrow: narrow, still: function (n, tall, day) { return "/silk/" + (day ? "day/" : "") + "heads/" + (H[n] ? n : "overview") + (tall ? "-tall" : "-wide") + ".webp?9"; } };
})();
