/* the masthead of every signed-in page: its words, how the folds run, where the pill lies. Stills of the same scenes are in /silk/heads/. */
(function () {
  "use strict";
  var H = {"overview":["TODAY, AT A GLANCE",["TODAY,","AT A GLANCE"],0,17,[0.62,-0.44,0.28,2.8],[0.52,-0.42,0.15,2.62],0],"new":["MAKE A NEW POST",["MAKE A","NEW POST"],0.35,31,[0.76,-0.42,0.27,0.42],[0.4,-0.36,0.15,0.5],1],"queue":["OUR OWN POSTS",["OUR OWN","POSTS"],-0.45,44,[-0.6,-0.5,0.24,0.22],[-0.42,-0.42,0.145,0.3],0],"slots":["DAILY SLOTS",["DAILY","SLOTS"],-0.62,12,[0.3,-0.52,0.23,0.05],[0.25,-0.38,0.15,0.05],0],"genres":["REEL GENRES",["REEL","GENRES"],0.8,63,[0.66,-0.6,0.21,2.62],[0.4,-0.5,0.13,2.6],1],"music":["REEL MUSIC",["REEL","MUSIC"],1.25,28,[-0.4,-0.54,0.25,-0.3],[-0.35,-0.44,0.15,-0.3],0],"styles":["REEL STYLES",["REEL","STYLES"],0.15,52,[0.64,-0.52,0.27,0.42],[0.42,-0.42,0.155,0.6],0],"posts":["EVERY POST",["EVERY","POST"],-0.2,71,[-0.66,-0.56,0.25,2.74],[0.38,-0.44,0.15,0.8],0],"analytics":["ANALYTICS INTELLIGENCE",["ANALYTICS","INTELLIGENCE"],0.5,83,[0.58,-0.46,0.25,0.34],[0.35,-0.4,0.14,0.3],1],"learning":["AI LEARNING ENGINE",["AI LEARNING","ENGINE"],-0.9,37,[0.02,-0.5,0.25,3.36],[-0.3,-0.4,0.15,3.4],0],"trends":["CREATIVE INTELLIGENCE",["CREATIVE","INTELLIGENCE"],1.0,95,[0.76,-0.46,0.25,2.4],[0.5,-0.36,0.15,2.1],0],"runs":["WHAT THE BOT IS DOING",["WHAT THE BOT","IS DOING"],-0.55,58,[0.44,-0.5,0.22,0.12],[0.2,-0.4,0.15,0.1],0],"alerts":["BOT ALERTS",["BOT","ALERTS"],0.1,23,[0.62,-0.52,0.26,2.72],[0.42,-0.46,0.145,2.7],0],"reports":["THE BOT'S REPORTS",["THE BOT'S","REPORTS"],-0.1,104,[-0.52,-0.48,0.26,2.92],[-0.35,-0.4,0.15,2.9],0],"audit":["WHO DID WHAT",["WHO DID","WHAT"],0.62,115,[0.34,-0.56,0.25,0.34],[0.35,-0.38,0.16,0.5],0]};
  var L = window.RXTLetters, clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  window.RXTHeads = {
    has: function (n) { return !!H[n]; },
    still: function (n, tall) { return "/silk/heads/" + (H[n] ? n : "overview") + (tall ? "-tall" : "-wide") + ".webp?6"; },
    get: function (n, x) {
      var h = H[n] || H.overview;
      return {
        seed: h[3], turn: h[2], open: h[6], alarm: !!(x && x.alarm), day: x && x.day,
        /* where the silk ends and the engraving begins: height, softness, lines per unit, tilt */
        edge: function (w, hh) { return w / hh < 1.2 ? [-.60, .20, hh / 11.2, .10] : [-.52, .28, hh / 12.8, h[4][0] > 0 ? .16 : -.16]; },
        lines: function (w, hh) {
          var g = clamp(w * .031, 18, 60), W = w - g * 2, y = 74, o = [];
          if (w / hh < 1.2) { h[1].forEach(function (t) { var c = L.tall(t, W, w * .31, 38); y += c; o.push({ t: t, x: g, y: y, s: c / L.CAP, w: W }); y += 15; }); return o; }
          var c = L.tall(h[0], W, hh * .45); return [{ t: h[0], x: g, y: 118 + c, s: c / L.CAP, w: W }];
        },
        pill: function (w, hh) { var p = w / hh < 1.2 ? h[5] : h[4]; return { x: w / hh * p[0], y: p[1], R: p[2], a: p[3] }; }
      };
    }
  };
})();
