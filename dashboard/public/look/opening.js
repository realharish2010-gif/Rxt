// Crumpled to crisp: the opening's movement. Decoration only: every link and button works without this file.
//  - the note is a set of pictures, from crumpled to flat; scrolling (or pressing the paper) moves through them, and two
//    neighbours are mixed so the paper never jumps. The first picture is in the page itself, so it is there at once.
//  - the paper has a pulse: every few seconds it flexes a little, as if it breathes
//  - three notes stay on the paper while it moves (computers)
//  - the words step back as the paper takes the room; the big word slides under it
// People who ask for less motion, and anyone saving data, keep the first picture and a one-screen opening.
(function () {
  "use strict";
  var hero = document.querySelector(".chapter--hero"), stage = hero && hero.querySelector(".paper");
  if (!stage) return;
  var body = document.body, root = document.documentElement;
  var inner = stage.querySelector(".paper-in"), canvas = stage.querySelector("canvas"), g = canvas.getContext("2d");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var small = window.matchMedia("(max-width: 900px)");
  var saving = !!(navigator.connection && navigator.connection.saveData);
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var smooth = function (a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  // For every picture: the note's four corners, then the serial, the rosette and the foil strip, in thousandths of the picture.
  var SETS = {
    pc: { n: 28, w: 1440, h: 900, at: [337,-66,1100,122,1069,765,133,550,502,180,844,403,609,505,330,-72,1103,122,1071,771,130,551,499,178,844,404,608,508,322,-75,1104,124,1071,778,127,554,496,178,843,406,606,512,312,-76,1104,127,1070,785,124,559,492,179,841,409,603,516,301,-74,1102,131,1067,792,121,565,487,181,838,413,600,522,290,-71,1100,135,1063,799,118,573,481,186,836,418,596,528,278,-66,1097,140,1058,806,114,581,473,191,833,424,592,534,266,-60,1092,146,1052,812,109,590,464,197,829,430,587,541,254,-52,1086,152,1045,818,105,600,454,204,825,436,582,549,242,-42,1080,158,1038,823,102,610,443,210,820,443,577,557,229,-31,1073,165,1030,828,99,621,431,217,814,449,571,565,217,-19,1065,172,1021,832,96,633,417,223,807,456,566,573,203,-6,1056,179,1013,836,93,645,403,229,800,463,560,581,187,7,1046,186,1004,839,91,657,390,234,793,469,554,589,174,21,1036,192,995,842,89,668,378,242,785,476,548,597,162,36,1026,199,986,844,87,680,365,249,778,483,542,605,152,51,1016,206,977,846,86,691,353,258,770,489,537,613,143,66,1006,212,969,848,85,702,343,267,763,495,531,620,136,80,996,218,960,850,84,712,334,276,755,501,526,628,129,94,986,224,952,851,83,722,326,285,748,506,521,634,124,107,977,230,945,852,82,730,319,293,742,512,517,640,119,119,969,235,938,853,82,738,313,301,736,516,512,646,115,130,961,239,932,854,81,745,308,309,731,520,509,650,112,139,955,243,926,854,81,751,304,315,726,524,506,654,110,147,950,247,922,855,81,755,301,320,722,526,503,658,109,153,945,249,919,855,81,759,299,324,719,529,501,660,108,156,943,251,916,855,82,761,298,327,718,530,500,661,108,158,942,251,915,854,82,761,297,328,717,530,500,662] },
    ph: { n: 20, w: 720, h: 1200, at: [710,203,987,758,512,863,170,185,628,362,650,639,454,500,713,194,989,764,506,868,167,181,630,359,649,641,451,500,717,185,989,771,495,874,164,176,632,356,647,644,446,500,720,174,987,780,480,880,162,171,633,354,642,647,440,500,724,164,982,791,462,886,159,164,633,350,636,652,433,500,730,153,976,803,441,892,156,154,632,345,628,659,425,500,737,143,967,815,418,898,155,145,632,339,620,665,417,500,744,133,957,829,394,903,154,137,632,331,609,671,408,500,751,123,945,842,369,908,154,128,634,321,598,677,399,499,758,109,932,855,343,912,154,119,638,311,586,682,390,499,766,98,918,867,318,916,156,111,642,302,574,687,381,498,775,89,903,878,293,919,158,103,646,293,561,692,372,497,783,83,888,889,270,922,160,96,649,286,549,696,364,497,792,78,873,898,248,924,163,90,652,281,537,699,356,496,800,75,860,907,228,925,166,84,655,277,526,703,349,496,807,72,847,914,210,926,169,79,658,275,517,705,343,495,813,71,837,920,196,927,172,76,660,273,509,707,338,495,818,71,828,924,185,927,174,73,662,272,503,709,335,494,820,71,823,926,179,927,176,72,663,272,499,710,332,494,821,72,821,927,176,927,176,72,663,272,497,710,332,494] },
  };
  var set = null, frames = [], ready = false;

  // ------------------------------------------------------------ is the opening on the screen?
  var onScreen = true;
  function seen(on) { onScreen = on; body.classList.toggle("opening-on", on && body.classList.contains("landing")); if (on) wake(); }
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { seen(e[e.length - 1].isIntersecting); }).observe(hero);
  body.classList.toggle("opening-on", body.classList.contains("landing"));

  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { body.classList.toggle("opening-ground", e[e.length - 1].isIntersecting); }, { rootMargin: "0px 0px -92% 0px" }).observe(hero.querySelector(".hero-more"));   // phones: the bar gets a ground once the text panel slides under it

  // ------------------------------------------------------------ the pictures
  function order(n, step) {                                   // coarse steps first, then everything between them
    var out = [], had = {};
    for (var s = 4; s >= step; s = s >> 1) for (var i = 0; i < n; i += s) if (!had[i]) { had[i] = 1; out.push(i); }
    if (!had[n - 1]) out.splice(1, 0, n - 1);
    return out;
  }
  function load(kind) {
    var mine = set = SETS[kind], coarse = 0;
    frames = []; ready = false; stage.classList.remove("is-live");
    canvas.width = mine.w; canvas.height = mine.h;
    var again = {}, queue = order(mine.n, (navigator.deviceMemory && navigator.deviceMemory <= 3) ? 2 : 1), first = Math.ceil(mine.n / 4) + 1, going = 0;
    function next() {
      while (going < 4 && queue.length && set === mine) {
        (function (i) {
          var im = new Image(), done = function (bmp) {
            going--;
            if (set !== mine) return;
            if (bmp) { frames[i] = bmp; coarse++; shown = -1; if (!ready && coarse >= first) { ready = true; draw(at); stage.classList.add("is-live"); } wake(); }
            else if (!again[i]) { again[i] = 1; setTimeout(function () { queue.push(i); next(); }, 1200); }   // a picture that got lost on the way is asked for once more
            next();
          };
          going++;
          im.decoding = "async"; im.src = "/look/paper/" + kind + "-" + (i < 10 ? "0" : "") + i + ".avif";
          im.decode().then(function () { return window.createImageBitmap ? createImageBitmap(im) : im; }).then(done, function () { done(null); });
        })(queue.shift());
      }
    }
    next();
  }
  var first = stage.querySelector("img");
  function retry() { if (!first.dataset.again) { first.dataset.again = "1"; setTimeout(function () { var s = first.currentSrc || first.src; first.removeAttribute("srcset"); [].forEach.call(first.parentNode.querySelectorAll("source"), function (o) { o.remove(); }); first.src = s + "?again"; }, 900); } }
  first.addEventListener("error", retry); if (first.complete && !first.naturalWidth) retry();
  var shown = -1;
  function draw(x) {
    if (!ready) return;
    var lo = Math.floor(x), hi = lo + 1;
    while (lo > 0 && !frames[lo]) lo--;
    while (hi < set.n - 1 && !frames[hi]) hi++;
    if (!frames[lo]) lo = hi;
    if (hi > set.n - 1 || !frames[hi]) hi = lo;
    var f = hi > lo ? smooth(0.16, 0.84, (x - lo) / (hi - lo)) : 0, key = lo + f;
    if (Math.abs(key - shown) < 0.004) return;
    shown = key;
    g.globalCompositeOperation = "copy"; g.globalAlpha = 1 - f; g.drawImage(frames[lo], 0, 0, set.w, set.h);
    if (f > 0.002) { g.globalCompositeOperation = "lighter"; g.globalAlpha = f; g.drawImage(frames[hi], 0, 0, set.w, set.h); }
  }

  // ------------------------------------------------------------ where the paper is
  var W = 0, H = 0, P = 0, x0 = 0, y0 = 0, y1 = 0, s1 = 1, phone = false;
  function measure() {
    phone = small.matches; W = root.clientWidth; H = stage.offsetHeight; P = inner.offsetHeight;
    inner.style.transform = tf = "";                         // where the paper starts is the stylesheet's to say
    var m = (getComputedStyle(inner).transform.match(/-?[\d.]+/g) || []).map(Number); x0 = m[m.length > 6 ? 13 : 4] || 0; y0 = m[m.length > 6 ? 14 : 5] || 0;
    if (phone) { y1 = (H - P) / 2 + 22; s1 = Math.min((H * 0.8) / (P * 0.852), (W * 0.86) / (P * 0.386)); }
    else { y1 = (H - P) / 2 + 14; s1 = Math.min(1, (H * 0.84) / (P * 0.7)); }
    shown = -1;
  }
  var at = 0, scrollP = 0, press = 0, pressing = false, mx = 0, my = 0, px = 0, py = 0, rest = 1, tf = "";
  function point(k) {                                        // a named point on the paper, on the screen
    var i = Math.min(set.n - 1, Math.floor(at)), j = Math.min(set.n - 1, i + 1), f = at - i, a = set.at, o = k * 2;
    var x = (a[i * 14 + o] * (1 - f) + a[j * 14 + o] * f) / 1000, y = (a[i * 14 + o + 1] * (1 - f) + a[j * 14 + o + 1] * f) / 1000;
    var r = inner.getBoundingClientRect();
    return [r.left + x * r.width, r.top + y * r.height];
  }
  function over(x, y) {                                      // is this spot on the paper? (inside its four corners)
    var c = [point(0), point(1), point(2), point(3)], sign = 0;
    for (var i = 0; i < 4; i++) {
      var a = c[i], b = c[(i + 1) % 4], z = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
      if (z && sign && (z > 0) !== (sign > 0)) return false;
      sign = z || sign;
    }
    return true;
  }

  // ------------------------------------------------------------ the loop: runs while something moves, then sleeps until the next beat
  var running = false, last = 0, timer = 0, beat0 = 0, still = function () { return reduce.matches || saving; };
  function pulse(t) { return 0.05 * Math.exp(-Math.pow((t - 0.32) / 0.1, 2)) + 0.03 * Math.exp(-Math.pow((t - 0.66) / 0.13, 2)); }
  function frame(now) {
    if (!running) return;
    var dt = Math.max(0, Math.min(0.05, (now - last) / 1000 || 0.016)); last = now;   // never backwards: after a long wait the browser hands out a frame time from before the wake
    var k = function (s) { return 1 - Math.exp(-dt / s); };
    var want = clamp(-hero.getBoundingClientRect().top / (H * 0.84), 0, 1);
    scrollP += (want - scrollP) * k(0.09);
    press += ((pressing ? 1 : 0) - press) * k(pressing ? 0.22 : 0.5);
    px += (mx - px) * k(0.25); py += (my - py) * k(0.25);
    var t = (now - beat0) / 1000, b = t < 1.3 ? pulse(t) * (1 - scrollP) * (1 - press) : 0;
    var p = clamp(scrollP + (1 - scrollP) * press * 0.985 + b, 0, 1);
    at = p * (set.n - 1);
    // while the paper moves, two pictures are mixed; when it stops, it settles on the nearer one, so it is always sharp at rest
    var stopped = Math.abs(want - scrollP) < 0.004 && Math.abs((pressing ? 1 : 0) - press) < 0.01 && t >= 1.3;
    rest += ((stopped ? 1 : 0) - rest) * k(stopped ? 0.16 : 0.05);
    at += (Math.round(at) - at) * rest;
    draw(at);
    var e = scrollP * scrollP * (3 - 2 * scrollP);
    var move = "translate3d(" + ((x0 + px * 9) * (1 - e)).toFixed(2) + "px," + (y0 + (y1 - y0) * e + py * 6 * (1 - e)).toFixed(2) + "px,0) scale(" + (1 + (s1 - 1) * e).toFixed(4) + ")";
    if (move !== tf) inner.style.transform = tf = move;
    var gone = smooth(0.03, phone ? 0.3 : 0.24, want).toFixed(3);
    if (gone !== frame.gone) { frame.gone = gone; hero.style.setProperty("--gone", gone); hero.classList.toggle("words-gone", gone > 0.98); }
    var under = smooth(phone ? 0.36 : 0.5, phone ? 0.6 : 0.8, -hero.getBoundingClientRect().top / H).toFixed(3);          // the big word is under the paper by now
    if (under !== frame.under) { frame.under = under; hero.style.setProperty("--under", under); }
    spots();
    var busy = Math.abs(want - scrollP) > 0.0006 || Math.abs((pressing ? 1 : 0) - press) > 0.002 || Math.abs(mx - px) + Math.abs(my - py) > 0.004 || t < 1.3 || rest < 0.995;
    if (busy) requestAnimationFrame(frame);
    else { running = false; clearTimeout(timer); timer = setTimeout(function () { beat0 = performance.now(); wake(); }, Math.max(300, 4600 - t * 1000)); }
  }
  function wake() {
    if (running || !set || still() || !onScreen || document.hidden || !body.classList.contains("landing")) return;
    running = true; last = performance.now(); requestAnimationFrame(frame);
  }

  // ------------------------------------------------------------ hands on the paper
  hero.addEventListener("pointermove", function (e) {
    if (e.pointerType !== "mouse" || !set) return;
    mx = e.clientX / W - 0.5; my = e.clientY / H - 0.5;
    if (!still()) hero.classList.toggle("on-paper", !e.target.closest("a, button") && over(e.clientX, e.clientY));
    wake();
  }, { passive: true });
  hero.addEventListener("pointerdown", function (e) {
    if (e.button || !set || still() || e.target.closest("a, button") || !over(e.clientX, e.clientY)) return;
    pressing = true; hero.classList.add("pressing"); wake();
  });
  ["pointerup", "pointercancel", "blur"].forEach(function (n) { window.addEventListener(n, function () { if (pressing) { pressing = false; hero.classList.remove("pressing"); wake(); } }); });

  // ------------------------------------------------------------ the three notes (computers)
  var box = document.querySelector(".hotspots[data-own]"), dots = box ? [].slice.call(box.querySelectorAll(".hotspot")) : [], on = null;
  var WHERE = { green: 4, gold: 5, seam: 6 };
  dots.forEach(function (d) {
    d.addEventListener("click", function () { var open = !d.classList.contains("open"); dots.forEach(function (o) { o.classList.remove("open"); }); d.classList.toggle("open", open); });
  });
  document.addEventListener("click", function (e) { if (!e.target.closest(".hotspot")) dots.forEach(function (o) { o.classList.remove("open"); }); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") dots.forEach(function (o) { o.classList.remove("open"); }); });
  function spots() {
    if (!box || !set) return;
    var show = !phone && onScreen && window.scrollY < H * 0.1 && body.classList.contains("landing");
    if (show !== on) {
      on = show; box.hidden = false; box.classList.toggle("on", show);
      dots.forEach(function (d) { d.tabIndex = show ? 0 : -1; if (!show) { d.classList.remove("open"); if (d === document.activeElement) d.blur(); } });
    }
    if (show) dots.forEach(function (d) {
      var q = point(WHERE[d.dataset.spot]);
      d.style.transform = "translate(" + q[0].toFixed(1) + "px," + q[1].toFixed(1) + "px)";
      d.classList.toggle("flip", q[0] > W - 310);
    });
  }

  // ------------------------------------------------------------ start
  function kind() { return small.matches ? "ph" : "pc"; }
  function start() {
    root.classList.toggle("paper-live", !still());
    set = SETS[kind()];
    if (still()) { stage.classList.remove("is-live"); inner.style.transform = tf = ""; hero.style.removeProperty("--gone"); hero.style.removeProperty("--under"); hero.classList.remove("words-gone"); at = 0; measure(); spots(); return; }
    measure(); beat0 = performance.now() + 1200; wake();
    var go = function () { load(kind()); };
    if (document.readyState === "complete") setTimeout(go, 60); else window.addEventListener("load", function () { setTimeout(go, 60); }, { once: true });
  }
  start();
  window.addEventListener("scroll", function () { if (still()) spots(); else wake(); }, { passive: true });
  window.addEventListener("resize", function () { measure(); if (still()) spots(); else wake(); });
  document.addEventListener("visibilitychange", wake);
  // the scroll bar can come or go without the window changing: measure again when the opening's own width does
  if (window.ResizeObserver) new ResizeObserver(function () { if (W && Math.abs(root.clientWidth - W) > 0.5) window.dispatchEvent(new Event("resize")); }).observe(hero);
  var again = function () { start(); };
  if (small.addEventListener) { small.addEventListener("change", again); reduce.addEventListener("change", again); }
  new MutationObserver(function () { var l = body.classList.contains("landing"); if (body.classList.contains("opening-on") && !l) body.classList.remove("opening-on"); else if (l && onScreen && !body.classList.contains("opening-on")) seen(true); }).observe(body, { attributes: true, attributeFilter: ["class"] });
})();
