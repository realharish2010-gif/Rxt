// Runs before the page paints. Decoration and speed only: the page works the same if this file fails.
// - light or dark: puts the desk in the mode you chose last time (kept in this browser only)
// - someone who is already signed in on this device goes straight to the desk: the landing page doesn't flash past
//   and its scripts and 3D aren't downloaded (the server still checks every request)
// - the branded loader plays on the landing page, once per tab, never for people who ask for less motion
// - window.rxtParts fetches the heavier pieces (landing page scripts, the 3D) only when they are about to be seen
(function () {
  var d = document.documentElement, known = false, done = {};
  try { if (window.localStorage.getItem("rxt-desk-theme") === "light") d.setAttribute("data-desk", "light"); } catch (e) {}
  try { known = !!window.localStorage.getItem("rxt-me") && !/signin-error=/.test(location.hash); } catch (e) {}
  if (known) d.classList.add("was-in");
  try {
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (known || still || window.sessionStorage.getItem("rxt-loaded")) d.classList.add("no-loader");
    else { window.sessionStorage.setItem("rxt-loaded", "1"); d.classList.add("loader-on"); }
    if (!known && !still) d.classList.add("will-print");   // the opening is printed in passes (look/opening.js); without it everything shows
  } catch (e) { d.classList.add("no-loader"); }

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
  var LANDING = ["/look/opening.js", "/story.js", "/handover.js", "/lando.js", "/reels.js"];
  window.rxtParts = {
    landing: function () {
      if (done.landing) return;
      done.landing = true;
      LANDING.forEach(function (src) { add(src); });
      later(function () { if (document.body.classList.contains("landing") && has3d()) add("/hero3d.js", true); }, 60);
    },
    desk3d: function () { later(function () { if (document.body.classList.contains("app") && has3d()) add("/app3d.js", true); }, 500); },
  };
  if (!known) {
    LANDING.forEach(function (src) { var l = document.createElement("link"); l.rel = "preload"; l.as = "script"; l.href = src; document.head.appendChild(l); });
    document.addEventListener("DOMContentLoaded", window.rxtParts.landing, { once: true });
  }
})();
