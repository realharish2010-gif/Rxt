// Runs before the page paints. Decoration and speed only: the page works the same if this file fails.
// - light or dark: puts the desk in the mode you chose last time (kept in this browser only); paper unless you chose the plate
// - someone who is already signed in on this device goes straight to the desk: the landing page doesn't flash past
//   and its scripts and pictures aren't downloaded (the server still checks every request)
// - the branded loader plays on the landing page, once per tab, never for people who ask for less motion
// - window.rxtParts fetches the landing page scripts only when they are about to be seen
(function () {
  var d = document.documentElement, known = false, done = {};
  try { d.setAttribute("data-desk", window.localStorage.getItem("rxt-desk-theme") === "dark" ? "dark" : "light"); } catch (e) { d.setAttribute("data-desk", "light"); }
  try { known = !!window.localStorage.getItem("rxt-me") && !/signin-error=/.test(location.hash); } catch (e) {}
  if (known) d.classList.add("was-in", "desk-wait");

  // The landing page and the signed-in pages wear different sheets (<link data-for>): only one set is on at a time.
  // Nothing is shown until the signed-in one has arrived, so no page is ever seen half dressed.
  var face = known ? "desk" : "landing";
  function dress(l) { var on = l.getAttribute("data-for") === face ? "all" : "not all"; if (l.media !== on) l.media = on; }
  function wear(which) {
    if (which === "desk" && face === "landing" && window.rxtCrossing) try { window.rxtCrossing(); } catch (e) {}       // just signed in: the rosette rolls out into the desk's lines (look/crossing.js)
    face = which;
    var links = document.querySelectorAll("link[data-for]"), desk = document.querySelector('link[data-for="desk"]');
    Array.prototype.forEach.call(links, dress);
    if (which !== "desk" || !desk) { d.classList.remove("desk-wait"); return; }
    var ready = function () { d.classList.remove("desk-wait"); };
    if (desk.sheet) return ready();
    d.classList.add("desk-wait");
    desk.addEventListener("load", ready, { once: true }); desk.addEventListener("error", ready, { once: true });
    setTimeout(ready, 5000);
  }
  if (known && window.MutationObserver) {
    var watch = new MutationObserver(function (list) { list.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) { if (n.nodeName === "LINK" && n.hasAttribute("data-for")) dress(n); }); }); });
    watch.observe(d, { childList: true, subtree: true });
    document.addEventListener("DOMContentLoaded", function () { watch.disconnect(); wear(face); }, { once: true });
  }
  try {
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (known || still || window.sessionStorage.getItem("rxt-loaded")) d.classList.add("no-loader");
    else { window.sessionStorage.setItem("rxt-loaded", "1"); d.classList.add("loader-on"); }
    if (!known && !still) d.classList.add("will-print");   // the opening is printed in passes (look/opening.js); without it everything shows
    // can this device draw the living lines below the opening in 3D? (look/living.js)
    var net = navigator.connection || {};
    if (!still && window.WebGL2RenderingContext && !net.saveData && (navigator.deviceMemory || 4) > 2) d.classList.add("lively");
  } catch (e) { d.classList.add("no-loader"); }

  // The opening's plates start on their way at once for a visitor; someone already signed in never downloads them (their pictures are lazy and the opening is not shown).
  if (!known) ["gold", "green"].forEach(function (x) {
    [["", "(min-width: 901px)"], ["-s", "(max-width: 900px)"]].forEach(function (s) {
      var l = document.createElement("link"); l.rel = "preload"; l.as = "image"; l.type = "image/webp"; l.media = s[1]; l.href = "/look/half-" + x + s[0] + ".webp"; document.head.appendChild(l);
    });
  });

  function add(src) {
    if (done[src]) return;
    done[src] = true;
    var s = document.createElement("script");
    s.async = false;
    s.src = src;
    document.head.appendChild(s);
  }
  var LANDING = ["/look/opening.js", "/story.js", "/handover.js", "/lando.js", "/reels.js", "/look/sections.js", "/look/thread.js"];
  // The living lines come last, on a low priority: the page is up and working before them. A device that can't draw them keeps the page's own drawings.
  function lines() {
    if (!d.classList.contains("lively")) return;
    ["/look/living.js", "/look/engraving.js", "/look/scenes.js", "/vendor/three-0.169.js"].forEach(function (src) { var l = document.createElement("link"); l.rel = "modulepreload"; l.href = src; l.setAttribute("fetchpriority", "low"); document.head.appendChild(l); });
    var s = document.createElement("script"); s.type = "module"; s.async = false; s.src = "/look/living.js"; document.head.appendChild(s);
  }
  window.rxtParts = {
    wear: wear,
    landing: function () {
      if (done.landing) return;
      done.landing = true;
      LANDING.forEach(function (src) { add(src); });
      lines();
      if (!known) setTimeout(function () { add("/look/crossing.js"); }, 3200);       // for the moment after signing in; long after everything a visitor needs
    },
  };
  if (!known) {
    LANDING.forEach(function (src) { var l = document.createElement("link"); l.rel = "preload"; l.as = "script"; l.href = src; document.head.appendChild(l); });
    document.addEventListener("DOMContentLoaded", window.rxtParts.landing, { once: true });
  }
})();
