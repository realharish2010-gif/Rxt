/* path.js: where the silk goes and where the pill lies as you go down the landing page. Sections are stops on the way; between
   two stops one length of silk turns, narrows, splits and opens again, and the pill flies across it.
   RXTPath(M) takes the measured page and gives flow(Y, w, h, V) for silk/world.js. Units there: half a screen height, up is plus. */
(function () {
  "use strict";
  var P2 = Math.PI / 2, clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; }, smooth = function (v) { v = clamp(v, 0, 1); return v * v * (3 - 2 * v); };
  function mix(a, b, k) { if (typeof a === "number") return a + (b - a) * k; return a.map(function (v, i) { return v + (b[i] - v) * k; }); }
  window.RXTPath = function (M, hero) {
    var W = M.W, H = M.H, a = W / H, tall = W < 861 || a < .86, OFF = [0, 6, .1, .05, 1.3], B = M.box, stops = [];
    /* a point of the page as a place on the cloth: element, across, down, and how large the pill is there (in halves of the screen) */
    function pin(b, fx, fy, R, ang, tz) { return function (Y) { return [(b[0] + b[2] * fx - W / 2) / (H / 2), 1 - (b[1] + b[3] * fy - Y) / (H / 2), R, ang, tz === undefined ? .24 : tz]; }; }
    function px(R) { return R / (H / 2); }
    function stop(s, hold, o) { stops.push({ s: s, hold: hold, o: o }); }
    function mid(b, f) { return b[1] + b[3] * f - H / 2; }
    var k = .12 / a, n = Math.sqrt(1 + k * k), h0 = hero(W, H);
    /* the opening: a curtain of silk from the top, its hem across the lower third */
    stop(0, H * .10, { rib: [Math.atan2(1, k), -.62 / n + 3.4, 3.4, .05, 1.3].concat(OFF), soft: .30, turn: 0, pill: function (Y) { return [h0.x, h0.y + Y / H * 1.9, h0.R, h0.a, .24]; }, open: 0, floor: .5, lit: 0 });
    /* Reels: the hem lets go of the top and becomes a river that runs under the shelf */
    if (B.reels) stop(mid(B.reels, .5), H * .10, { rib: [tall ? 1.30 : 1.42, -.05, tall ? .62 : .60, .10, 1.2].concat(OFF), soft: .26, turn: .30, pill: tall ? pin(B.reels, .90, .985, .058, 3.5) : pin(B.reels, .93, .30, .115, 3.45, .5), open: 0, floor: .45 });
    /* the formula: the river comes apart into cords; the pill opens over the word */
    if (B.formula) stop(mid(B.formula, tall ? .16 : .24), H * .08, { rib: [1.66, tall ? .1 : .30, .02, .20, 1.7].concat(OFF), soft: .22, turn: .12, pill: tall ? pin(B.formula, .930, .066, .040, 7.7) : pin(B.formula, .735, .046, .092, 6.30, .16), open: tall ? 0 : 1, floor: .62 });
    if (B.strings) stop(mid(B.strings, .55), H * .10, { rib: [1.571, 0, .10, .05, 1.1].concat(OFF), soft: .42, turn: .50, pill: tall ? pin(B.strings, .945, 1.13, .044, 7.7) : pin(B.strings, 1.0, 1.02, .100, 7.6, .3), open: .0, floor: .62 });
    /* the routine: a swag over the corner; the pill goes home into the dial */
    if (B.dial) { var dc = pin(B.dial, .5, .5, px(B.dial[2] * .070), P2 * 8, .08); stop(mid(B.routine, tall ? .34 : .5), H * .16, { rib: [tall ? .95 : .64, (tall ? .62 : .98) + 1.6, 1.6, .10, 1.9].concat(OFF), soft: .24, turn: 1.05, pill: dc, open: 0, floor: .5, dock: 'dial' }); }
    /* the band: silk edge to edge, and the pill rolls along it behind the words */
    if (B.band) { var roll = function (s0) { return function (Y) { var u = clamp((Y - s0 + H * .5) / H, 0, 1), y = 1 - (B.band[1] + B.band[3] * .5 - Y) / (H / 2); return [mix(-a * .8, a * .8, u), y + (tall ? -.42 : .50), tall ? .056 : .15, 14.6 - u * 5.4, .24 + .9 * Math.sin(u * Math.PI)]; }; }, bs = mid(B.band, .5); stop(bs, H * .14, { rib: [1.50, 0, tall ? .44 : .60, .12, 1.7].concat(OFF), soft: .20, turn: .36, pill: roll(bs), open: 0, floor: .5 }); }
    /* the rules: a cuff of silk behind the certificate */
    if (B.paper) { var pc = (B.paper[0] + B.paper[2] * .52 - W / 2) / (H / 2); stop(mid(B.label, tall ? .60 : .5), H * .12, { rib: [.22, pc * .97, tall ? .24 : .36, .12, 1.6].concat(OFF), soft: .24, turn: 1.45, pill: tall ? pin(B.label, .90, .008, .058, 6.0) : pin(B.label, .30, .17, .125, 5.95, .3), open: 0, floor: .5 }); }
    /* the handover: two sleeves draw apart, and the pill hangs between the fingers */
    if (B.handover) {
      var span = Math.max(1, B.handover[3] - H), held = function (Y) { var t = M.tip || [W / 2, H * .62]; return [(t[0] - W / 2) / (H / 2), 1 - t[1] / (H / 2), tall ? px(24) : px(clamp(W * .021, 24, 40)), P2 * 8 + .06, .24]; }, two = function (e) { return [Math.PI, e + 1.2, 1.2, .10, 2.2, 0, e + 1.2, 1.2, .10, 2.2]; };
      stop(B.handover[1] + span * .18, span * .06, { rib: two(a * (tall ? .74 : .66)), soft: .22, turn: 1.45, pill: function (Y) { var p = held(Y); p[1] -= .10; p[3] -= 1.2; return p; }, open: 0, floor: .42 });
      stop(B.handover[1] + span * .74, span * .16, { rib: two(a * (tall ? .98 : .93)), soft: .20, turn: 1.45, pill: held, open: .9, floor: .42 });
    }
    /* the last word: silk rises from the foot of the page, and the pill goes into the slide */
    if (B.start) {
      var cap = pin(B.cap, .5, .5, px(B.cap[2] / 4.9), P2 * 12, .05);
      stop(mid(B.start, tall ? .3 : .34), H * .06, { rib: [1.70, -.66 - 2.6, 2.6, .10, 1.5].concat(OFF), soft: .30, turn: -.35, pill: pin([-W * .16, B.cap[1], 1, B.cap[3]], 0, .5, tall ? .058 : .11, 17.6, .3), open: 0, floor: .5 });
      stop(Math.min(M.end, mid(B.start, tall ? .72 : .62)), H * .02, { rib: [1.64, -.18 - 2.6, 2.6, .10, 1.5].concat(OFF), soft: .32, turn: -.35, pill: cap, open: 0, floor: .5, dock: 'slide' });
    }
    stops.sort(function (p, q) { return p.s - q.s; });
    function val(o, Y) { return { lit: o.lit === undefined ? .62 : o.lit, rib: o.rib, soft: o.soft, turn: o.turn, floor: o.floor, open: o.open, pill: o.pill(Y) }; }
    var flow = function (Y, w, h, V) {
      var i = 0, n = stops.length, A, C, k, out; while (i < n - 1 && Y > stops[i + 1].s - stops[i + 1].hold) i++; A = stops[i]; C = stops[Math.min(n - 1, i + 1)]; k = A === C ? 0 : clamp((Y - A.s - A.hold) / Math.max(60, C.s - C.hold - A.s - A.hold), 0, 1); var e = smooth(k), p = val(A.o, Y), q = val(C.o, Y);
      out = { lit: mix(p.lit, q.lit, e), rib: mix(p.rib, q.rib, e), soft: mix(p.soft, q.soft, e), turn: mix(p.turn, q.turn, e), floor: mix(p.floor, q.floor, e), open: e < .5 ? p.open * (1 - e * 2) : q.open * (e * 2 - 1), pill: mix(p.pill, q.pill, e) };
      /* in flight it turns toward you and swings out, so it is never a slide from one place to the next */
      var air = Math.sin(e * Math.PI); out.pill[4] += air * 1.1; if (tall) { if (i !== 0 && i < n - 2) out.pill[0] = mix(out.pill[0], a + .16, smooth(air * 1.9)); } else if (i < n - 2) out.pill[0] += air * (i % 2 ? -.10 : .10) * a; out.pill[2] *= 1 + air * (tall ? 0 : .22);
      var dk = A === C || k <= 0 ? A.o.dock : null, near = 1; if (!dk && C.o.dock && A !== C) { dk = C.o.dock; near = smooth((e - .90) / .09); } if (A.o.dock && A !== C && k > 0 && e < .12) { dk = A.o.dock; near = 1 - smooth(e / .10); }
      out.dock = dk ? [dk, near] : null; if (dk) out.pill[2] *= 1 - near; out.stop = i; out.along = e; out.shift = Y * .55; out.wind = clamp((V || 0) / 2600, -1, 1); out.rate = 7; out.hold = Math.abs(V || 0) > 40 ? 15 : 9; return out;
    };
    flow.stops = stops; return flow;
  };
})();
