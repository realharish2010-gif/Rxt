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
  function piece(src, ver, first) {
    var el = D.createElement("div"), im = D.createElement("img"), p = { el: el, src: src, ver: ver || "", much: 0 }; el.className = "gr-p"; el._p = p; im.alt = ""; im.onerror = function () { im.style.display = "none"; }; im.decoding = first ? "sync" : "async"; im.loading = first ? "eager" : "lazy"; if (first) im.fetchPriority = "high"; im.src = src + ".avif" + p.ver; el.appendChild(im); all.push(p); return p;
  }
  function watch(p) { near.observe(p.el); seen.observe(p.el); }
  function leave(p) { near.unobserve(p.el); seen.unobserve(p.el); drop(p); all.splice(all.indexOf(p), 1); p.el.remove(); }
  function box_() { var b = D.createElement("div"); b.className = "gr"; b.setAttribute("aria-hidden", "true"); return b; }
  window.RXTReel = function (host, o) {
    var ps = [], box = box_();
    for (var i = o.from || 0; i < (o.to || o.at.length - 1); i++) { var q = piece(o.src + i, o.ver, i < 2); q.i = i; box.appendChild(q.el); ps.push(q); }
    host.insertBefore(box, host.firstChild); var api = { el: box, first: ps[0].el.firstChild };
    /* puts every piece where its part of the page is now; pieces overlap by a hair so no line shows between them */
    api.size = function () { var top = ps.map(function (p) { return Math.round(o.map(o.at[p.i])); }), end = Math.round(o.map(o.at[ps[ps.length - 1].i + 1])); ps.forEach(function (p, k) { p.el.style.top = top[k] + "px"; p.el.style.height = (k + 1 < ps.length ? top[k + 1] : end) - top[k] + "px"; }); };
    api.size(); ps.forEach(watch);
    api.off = function () { ps.forEach(leave); box.remove(); }; return api;
  };
  /* a run of pieces that can change: RXTReel.run(host).set([{ src, top, h, flip }]); what stays the same is left alone */
  window.RXTReel.run = function (host, ver) {
    var box = box_(), ps = []; host.insertBefore(box, host.firstChild);
    return { el: box, set: function (list) {
      list.forEach(function (w, k) {
        var p = ps[k]; if (!p || p.src !== w.src) { var q = piece(w.src, ver, !k); if (p) { box.insertBefore(q.el, p.el); leave(p); } else box.appendChild(q.el); ps[k] = p = q; watch(q); }
        var css = "top:" + w.top + "px;height:" + w.h + "px" + (w.flip ? ";transform:scaleY(-1)" : ""); if (p.css !== css) p.el.style.cssText = p.css = css;
      });
      while (ps.length > list.length) leave(ps.pop());
    } };
  };
  /* a pill in glass that floats by itself, springs back when you drag it and comes open when you tap it: one picture, and more once it is opened */
  window.RXTReel.cap = function (host, F) {
    var cap = D.createElement("div"), im = new Image(), cv = D.createElement("canvas"), hit = D.createElement("i"), g = cv.getContext("2d"), now = "", pics = [], n = 0, open = false, last = 0, id = 0; cap.className = "cap"; hit.className = "cap-hit"; im.alt = ""; im.width = 780; im.height = 768; cv.width = 780; cv.height = 768; cap.append(im, cv, hit); cap.setAttribute("aria-hidden", "true"); host.appendChild(cap);
    function get() { if (pics.length) return; for (var i = 0; i < n; i++) { pics[i] = new Image(); pics[i].src = now + (i < 10 ? "0" : "") + i + ".webp" + F.ver; } }
    function draw(k) { var p = pics[k]; if (!p || !p.complete || !p.naturalWidth) return false; g.clearRect(0, 0, 780, 768); g.drawImage(p, 0, 0, 780, 768); return true; }
    function toggle() { get(); open = !open; if (F.tap) F.tap(open); var t0 = performance.now(), me = ++id; (function go() { if (me !== id) return; var u = (performance.now() - t0) / (open ? 900 : 380), k = open ? Math.min(n - 1, Math.round(u * (n - 1))) : Math.max(0, Math.round((1 - u) * 5)); if (draw(k)) cap.classList.add("is-open"); if (u < 1.6 && !(u >= 1 && last === k)) { last = k; requestAnimationFrame(go); } else if (!open) cap.classList.remove("is-open"); })(); }
    F.drag(hit, { move: function (s) { cap.style.transition = "none"; cap.style.transform = "translate3d(" + ((s.x - s.x0) * .8).toFixed(1) + "px," + ((s.y - s.y0) * .8).toFixed(1) + "px,0) rotate(" + ((s.x - s.x0) * .04).toFixed(2) + "deg)"; }, end: function (s) { cap.style.transition = ""; cap.style.transform = ""; if (s.far < 8) toggle(); } });
    return { el: cap, set: function (src, count, x, y, a, z) { cap.style.left = x + "px"; cap.style.top = y + "px"; cap.style.scale = z || 1; hit.style.rotate = (-a * 180 / Math.PI).toFixed(1) + "deg"; if (src === now) return; now = src; n = count; pics = []; open = false; id++; cap.classList.remove("is-open"); im.src = src + "00.webp" + F.ver; } };
  };
  if (/[?&]speed/.test(location.search)) addEventListener("load", function () { var z = D.createElement("script"); z.src = "/zz-speed.js"; D.head.appendChild(z); });   /* TEMPORARY, preview only */
  window.RXTReel.hold = function (v) { held = v; plan(); }; window.RXTReel.count = function () { return all.filter(function (p) { return p.v && !p.v.paused; }).length + " of " + all.length; };
})();
