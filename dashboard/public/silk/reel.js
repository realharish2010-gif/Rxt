/* reel.js: the silk and the engraved lines on a phone. A phone doesn't draw them: they were drawn once, by the same shaders as the
   live ground (silk/world.js), at the full sharpness of a phone screen, and packed as short loops. The loops lie in the page itself, in
   pieces under each other, so scrolling moves them like any picture and no script runs for it. Every piece stands still along its
   upper and lower edge, so the pieces always meet, whichever moment each is in. At most two play at a time, the two you see most
   of; before a loop has arrived, or where loops may not play, its first picture is there, just as sharp.
   RXTReel(host, { src, at, map }): at = where the pieces start and end in the drawing, map = the same places on the page now. */
(function () {
  "use strict";
  var D = document, calm = matchMedia("(prefers-reduced-motion: reduce)"), net = navigator.connection || {}, all = [], most = navigator.deviceMemory && navigator.deviceMemory < 3 ? 1 : 2, held = false;
  function save() { return calm.matches || net.saveData || /(^|-)2g/.test(net.effectiveType || ""); }
  /* a loop is fetched when its piece is within a screen of you, and let go of when it is far away */
  var near = new IntersectionObserver(function (es) { es.forEach(function (e) { var p = e.target._p; p.near = e.isIntersecting; if (p.near) load(p); else drop(p); }); plan(); }, { rootMargin: "90% 0px" });
  var seen = new IntersectionObserver(function (es) { es.forEach(function (e) { e.target._p.much = e.isIntersecting ? e.intersectionRect.height : 0; }); plan(); }, { threshold: [0, .15, .3, .5, .7, .9] });
  function load(p) {
    if (p.v || save()) return; var v = p.v = D.createElement("video"); v.muted = v.defaultMuted = v.loop = v.playsInline = true; v.setAttribute("muted", ""); v.setAttribute("playsinline", ""); v.setAttribute("disablepictureinpicture", ""); v.preload = "auto"; v.tabIndex = -1; v.src = p.src + ".mp4" + p.ver;
    var show = function () { if (p.v === v) v.classList.add("on"); }; v.addEventListener("playing", function () { if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(show); else setTimeout(show, 60); }, { once: true }); v.addEventListener("error", function () { if (p.v === v) { v.remove(); p.v = null; p.bad = true; } }); p.el.appendChild(v);
  }
  function drop(p) { var v = p.v; if (!v) return; p.v = null; v.pause(); v.removeAttribute("src"); v.load(); v.remove(); }
  function plan() {
    var on = held ? [] : all.filter(function (p) { return p.v && p.much > 24 && p.el.isConnected; }).sort(function (a, b) { return b.much - a.much; }).slice(0, most);
    all.forEach(function (p) { if (!p.v) return; if (on.indexOf(p) >= 0) { if (p.v.paused) { var q = p.v.play(); if (q && q.catch) q.catch(function () {}); } } else if (!p.v.paused) p.v.pause(); });
  }
  D.addEventListener("visibilitychange", function () { if (!D.hidden) plan(); }); addEventListener("touchend", plan, { passive: true });
  /* a phone that can't keep up with two plays one */
  setInterval(function () { if (D.hidden) return; all.forEach(function (p) { var v = p.v; if (!v || v.paused || !v.getVideoPlaybackQuality) return; var q = v.getVideoPlaybackQuality(), n = q.totalVideoFrames - (p.n || 0), d = q.droppedVideoFrames - (p.d || 0); p.n = q.totalVideoFrames; p.d = q.droppedVideoFrames; if (n > 60 && d / n > .35 && most > 1) { most = 1; plan(); } }); }, 5000);
  window.RXTReel = function (host, o) {
    var ps = [], box = D.createElement("div"); box.className = "gr"; box.setAttribute("aria-hidden", "true");
    for (var i = o.from || 0; i < (o.to || o.at.length - 1); i++) (function (i) {
      var el = D.createElement("div"), im = D.createElement("img"), p = { el: el, i: i, src: o.src + i, ver: o.ver || "", much: 0 }; el.className = "gr-p"; el._p = p; im.alt = ""; im.onerror = function () { im.style.display = "none"; }; im.decoding = i ? "async" : "sync"; im.loading = i < 2 ? "eager" : "lazy"; if (!i) im.fetchPriority = "high"; im.src = p.src + ".avif" + p.ver; el.appendChild(im); box.appendChild(el); ps.push(p); all.push(p);
    })(i);
    host.insertBefore(box, host.firstChild); var api = { el: box, first: ps[0].el.firstChild };
    /* puts every piece where its part of the page is now; pieces overlap by a hair so no line shows between them */
    api.size = function () { var top = ps.map(function (p) { return Math.round(o.map(o.at[p.i])); }), end = Math.round(o.map(o.at[ps[ps.length - 1].i + 1])); ps.forEach(function (p, k) { p.el.style.top = top[k] + "px"; p.el.style.height = (k + 1 < ps.length ? top[k + 1] : end) - top[k] + "px"; }); };
    api.size(); ps.forEach(function (p) { near.observe(p.el); seen.observe(p.el); });
    api.off = function () { ps.forEach(function (p) { near.unobserve(p.el); seen.unobserve(p.el); drop(p); }); all = all.filter(function (p) { return ps.indexOf(p) < 0; }); box.remove(); }; return api;
  };
  if (/[?&]speed/.test(location.search)) addEventListener("load", function () { var z = D.createElement("script"); z.src = "/zz-speed.js"; D.head.appendChild(z); });   /* TEMPORARY, preview only */
  window.RXTReel.hold = function (v) { held = v; plan(); }; window.RXTReel.count = function () { return all.filter(function (p) { return p.v && !p.v.paused; }).length + " of " + all.length; };
})();
