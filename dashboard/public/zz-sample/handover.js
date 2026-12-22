// The handover chapter on the landing page. Decoration only: nothing here changes what any link or button does.
//  - loads the two engraved hands only when the chapter is close (adds .is-near)
//  - while the reader scrolls through the chapter, sets --t (the hands drift together), --s (the gold spark)
//    and --p (the rosette turns), and adds .is-met the moment the fingers touch
//  - on a mouse or trackpad, tilts the hands slightly toward the pointer (--mx, --my)
// Without this script, or for people who ask for less motion, the hands simply rest together.
(function () {
  "use strict";
  var sec = document.querySelector(".chapter--handover");
  if (!sec) return;
  var body = document.body;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var fine = window.matchMedia("(pointer: fine)");
  var onLanding = function () { return body.classList.contains("landing"); };

  // 1. the pictures load only when the chapter is near
  if ("IntersectionObserver" in window) {
    var near = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting && onLanding()) { sec.classList.add("is-near"); near.disconnect(); }
      });
    }, { rootMargin: "120% 0px 120% 0px" });
    near.observe(sec);
  } else {
    sec.classList.add("is-near");
  }

  // 2. how far through the chapter the reader is
  var clamp = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var ease = function (x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var last = "";
  function set(p, t, s) {
    var key = p.toFixed(4) + t.toFixed(4) + s.toFixed(4);
    if (key === last) return;
    last = key;
    sec.style.setProperty("--p", p.toFixed(4));
    sec.style.setProperty("--t", t.toFixed(4));
    sec.style.setProperty("--s", s.toFixed(4));
    sec.classList.toggle("is-met", s >= 0.999);
  }
  var ticking = false;
  function measure() {
    ticking = false;
    if (!onLanding()) return;
    if (reduce.matches) { set(1, 1, 1); return; }
    var r = sec.getBoundingClientRect();
    var span = Math.max(1, r.height - window.innerHeight);
    var p = clamp(-r.top / span);
    // the hands travel over the first 72% of the chapter; the spark lights as they arrive
    set(p, ease(clamp(p / 0.72)), clamp((p - 0.66) / 0.12));
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(measure); } }
  window.addEventListener("scroll", request, { passive: true });
  window.addEventListener("resize", request);
  if (reduce.addEventListener) reduce.addEventListener("change", request);
  // signing out brings the landing page back: measure again then
  new MutationObserver(request).observe(body, { attributes: true, attributeFilter: ["class"] });
  measure();

  // 3. a slight tilt toward the pointer
  var mx = 0, my = 0, tx = 0, ty = 0, raf = 0;
  function tilt() {
    mx += (tx - mx) * 0.08;
    my += (ty - my) * 0.08;
    sec.style.setProperty("--mx", mx.toFixed(3));
    sec.style.setProperty("--my", my.toFixed(3));
    raf = Math.abs(tx - mx) > 0.002 || Math.abs(ty - my) > 0.002 ? requestAnimationFrame(tilt) : 0;
  }
  window.addEventListener("pointermove", function (e) {
    if (!fine.matches || reduce.matches || !onLanding()) return;
    var r = sec.getBoundingClientRect();
    if (r.bottom < 0 || r.top > window.innerHeight) return;
    tx = (e.clientX / window.innerWidth) * 2 - 1;
    ty = (e.clientY / window.innerHeight) * 2 - 1;
    if (!raf) raf = requestAnimationFrame(tilt);
  }, { passive: true });
})();
