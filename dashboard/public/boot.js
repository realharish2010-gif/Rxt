// Runs before anything is drawn.
// - puts the desk in the light or dark you chose last time (kept in this browser only)
// - someone who signed in here before goes straight to the desk: no landing page flashes past, and none of the
//   landing page's pictures or 3D is downloaded (the server still checks every request)
// - window.rxtLanding() fetches the landing page's own scripts, the first time that page is really shown
(function () {
  "use strict";
  var root = document.documentElement, body = document.body, known = false;
  function read(key) { try { return window.localStorage.getItem(key); } catch (e) { return null; } }
  if (read("rxt-desk-theme") === "light") root.setAttribute("data-desk", "light");
  known = !!read("rxt-me") && !/signin-error=/.test(location.hash);
  if (known) { body.className = "app"; root.classList.add("was-in"); }

  var loaded = false;
  function add(src, module) {
    var s = document.createElement("script");
    if (module) s.type = "module";
    s.src = src;
    document.head.appendChild(s);
  }
  window.rxtLanding = function () {
    if (loaded) return;
    loaded = true;
    add("/landing.js");
    // the 3D capsule comes last, once the page is up; its still picture stands in until then
    var net = navigator.connection;
    if ((net && net.saveData) || (navigator.deviceMemory && navigator.deviceMemory <= 2)) return;
    // no 3D drawing on this device: keep the still picture and skip the download
    try {
      var gl = document.createElement("canvas").getContext("webgl2");
      if (!gl) return;
      var lose = gl.getExtension("WEBGL_lose_context"); if (lose) lose.loseContext();
    } catch (e) { return; }
    var go = function () { setTimeout(function () { if (body.classList.contains("landing")) add("/hero3d.js", true); }, 350); };
    if (document.readyState === "complete") go(); else window.addEventListener("load", go, { once: true });
  };
  if (!known) {
    // the branded loader: once per tab, and never for people who ask for less motion
    var seen = true;
    try { seen = sessionStorage.getItem("rxt-loader") === "1"; sessionStorage.setItem("rxt-loader", "1"); } catch (e) { /* private mode */ }
    if (!seen && !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches)) root.classList.add("loader-on");
    document.addEventListener("DOMContentLoaded", window.rxtLanding, { once: true });
  }
})();
