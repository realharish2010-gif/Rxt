// Runs before the page paints. Decoration and speed only: the page works the same if this file fails.
// - light or dark: puts the desk in the mode you chose last time (kept in this browser only); paper unless you chose the plate
// - someone who is already signed in on this device goes straight to the desk: the landing page doesn't flash past
//   and its scripts and 3D aren't downloaded (the server still checks every request)
// - the branded loader plays on the landing page, once per tab, never for people who ask for less motion
// - window.rxtParts fetches the heavier pieces (landing page scripts, the 3D) only when they are about to be seen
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
  } catch (e) { d.classList.add("no-loader"); }

  // The opening's plates start on their way at once for a visitor; someone already signed in never downloads them (their pictures are lazy and the opening is not shown).
  if (!known) ["gold", "green"].forEach(function (x) {
    [["", "(min-width: 901px)"], ["-s", "(max-width: 900px)"]].forEach(function (s) {
      var l = document.createElement("link"); l.rel = "preload"; l.as = "image"; l.type = "image/webp"; l.media = s[1]; l.href = "/look/half-" + x + s[0] + ".webp"; document.head.appendChild(l);
    });
  });

  function add(src, module) {
    if (done[src]) return;
    done[src] = true;
    var s = document.createElement("script");
    if (module) s.type = "module"; else s.async = false;
    s.src = src;
    document.head.appendChild(s);
  }
  // three.js needs WebGL 2: without it the pages show their still pictures, so nothing is downloaded
  var gl = null;
  function has3d() {
    if (gl === null) {
      try {
        var c = document.createElement("canvas").getContext("webgl2");
        gl = !!c;
        var lose = c && c.getExtension("WEBGL_lose_context");
        if (lose) lose.loseContext();
      } catch (e) { gl = false; }
    }
    return gl;
  }
  function later(fn, ms) {
    var go = function () { setTimeout(function () { if (window.requestIdleCallback) requestIdleCallback(fn, { timeout: 1500 }); else fn(); }, ms); };
    if (document.readyState === "complete") go(); else window.addEventListener("load", go, { once: true });
  }
  var LANDING = ["/look/opening.js", "/story.js", "/handover.js", "/lando.js", "/reels.js", "/look/sections.js"];
  window.rxtParts = {
    wear: wear,
    landing: function () {
      if (done.landing) return;
      done.landing = true;
      LANDING.forEach(function (src) { add(src); });
    },
    desk3d: function () { later(function () { if (document.body.classList.contains("app") && has3d()) add("/app3d.js", true); }, 500); },
  };
  if (!known) {
    LANDING.forEach(function (src) { var l = document.createElement("link"); l.rel = "preload"; l.as = "script"; l.href = src; document.head.appendChild(l); });
    document.addEventListener("DOMContentLoaded", window.rxtParts.landing, { once: true });
  }
})();
