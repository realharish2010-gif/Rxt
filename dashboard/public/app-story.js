/* app-story.js: the landing page's hands and scroll feel, carried into the signed-in pages. Decoration only:
   nothing here changes what any button, link, form or page does, and nothing it adds can be clicked.
   - a short welcome as the dashboard opens (once per browser tab): the two engraved hands meet in a gold spark,
     then the veil lifts. It lets every click through, and any click, key or scroll ends it at once.
   - every page masthead carries the hands as a faint engraving; they meet when the page opens
   - as you scroll, the masthead's engraving drifts (--sy), and cards further down rise in as they arrive
   People who ask for less motion get the mastheads with the hands already together, and nothing else. */
(function () {
  "use strict";
  var body = document.body;
  var root = document.documentElement;
  var page = document.getElementById("page");
  if (!page) return;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var inApp = function () { return body.classList.contains("app"); };
  var HANDS = '<i class="ph-hand ph-hand--l"></i><i class="ph-hand ph-hand--r"></i><b class="ph-spark"></b>';

  // 1. the hands in each page masthead
  function dress() {
    if (!inApp()) return;
    var head = page.querySelector(":scope > .page-head");
    var air = head && (head.querySelector(".ph-air") || head);   // the sky behind the title (isles.js)
    if (head && !air.querySelector(":scope > .ph-hands")) {
      var band = document.createElement("span");
      band.className = "ph-hands";
      band.setAttribute("aria-hidden", "true");
      band.innerHTML = HANDS;
      air.appendChild(band);
      lastY = -1;
      measure();
    }
    reveal();
  }

  // 2. cards below the fold rise in as they arrive (only when a page is opened, not on its 30-second refresh)
  var io = "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("sr-in"); io.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.04 }) : null;
  var SR = ".card, .post-card, .slot, .run, .callout";
  function reveal() {
    if (!io || reduce.matches || !/\b(enter|below)\b/.test(page.className)) return;
    var fold = window.innerHeight, below = [];
    Array.prototype.forEach.call(page.querySelectorAll(SR), function (el) {
      if (el.classList.contains("sr") || el.parentElement.closest(SR)) return;
      if (el.getBoundingClientRect().top >= fold) below.push(el);
    });
    below.forEach(function (el) { el.classList.add("sr"); io.observe(el); });   // read everything first, then change it
  }

  // 3. scroll: the masthead's engraving drifts a little slower than the page
  var ticking = false, lastY = -1;
  function measure() {
    ticking = false;
    var y = inApp() && !reduce.matches ? Math.min(900, Math.max(0, window.scrollY || 0)) : 0;
    if (y === lastY) return;
    lastY = y;
    // set on the engraving itself: on the whole page it made the browser restyle everything on every scroll
    var band = page.querySelector(":scope > .page-head .ph-hands");
    if (band) band.style.setProperty("--sy", String(Math.round(y)));
  }
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(measure); } }, { passive: true });

  // 4. the welcome, once per tab, as the dashboard opens
  var KEY = "rxt-welcome";
  var played = false;
  function seen() { try { return sessionStorage.getItem(KEY) === "1"; } catch (e) { return played; } }
  function mark() { played = true; try { sessionStorage.setItem(KEY, "1"); } catch (e) { /* private mode: once per load */ } }
  function welcome() {
    if (!inApp() || seen() || reduce.matches) return;
    mark();
    var start = Date.now(), left = 2;
    ["/hand-left-s.webp", "/hand-right-s.webp"].forEach(function (src) {
      var img = new Image();
      img.onload = img.onerror = function () { if (--left === 0 && Date.now() - start < 900) play(); };
      img.src = src;
    });
  }
  function play() {
    var veil = document.createElement("div");
    veil.className = "rx-welcome";
    veil.setAttribute("aria-hidden", "true");
    veil.innerHTML = '<span class="rx-welcome-band">' + HANDS + "</span>";
    body.appendChild(veil);
    var done = false;
    function end(fast) {
      if (done) return;
      done = true;
      veil.classList.add(fast ? "is-skipped" : "is-out");
      ["pointerdown", "keydown", "wheel", "touchstart"].forEach(function (t) { window.removeEventListener(t, skip, true); });
      setTimeout(function () { veil.remove(); }, fast ? 320 : 700);
    }
    function skip() { end(true); }
    ["pointerdown", "keydown", "wheel", "touchstart"].forEach(function (t) { window.addEventListener(t, skip, { capture: true, passive: true }); });
    setTimeout(function () { end(false); }, 1650);
  }

  document.addEventListener("rxt:page", dress);
  var wasApp = inApp();
  new MutationObserver(function () { if (inApp() !== wasApp) { wasApp = inApp(); dress(); welcome(); measure(); } }).observe(body, { attributes: true, attributeFilter: ["class"] });
  dress();
  welcome();
  measure();
})();
