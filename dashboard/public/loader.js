// Runs before the page paints. Decoration and speed only: the page works the same if this file fails.
// - light or dark: puts the desk in the mode you chose last time (kept in this browser only)
// - someone who is already signed in on this device goes straight to the desk: the landing page doesn't flash past
//   and its scripts aren't downloaded (the server still checks every request)
// - the branded loader plays on the landing page, once per tab, never for people who ask for less motion
// - window.rxtParts fetches the heavier pieces (landing page scripts) only when they are about to be seen
(function () {
  var d = document.documentElement, known = false, done = {};
  try { if (window.localStorage.getItem("rxt-desk-theme") === "light") d.setAttribute("data-desk", "light"); } catch (e) {}
  try { known = !!window.localStorage.getItem("rxt-me") && !/signin-error=/.test(location.hash); } catch (e) {}
  if (known) d.classList.add("was-in");
  // the light it is in India now, so the first picture painted is the right one (world.js knows the rest)
  try { var h = (Date.now() / 36e5 + 5.5) % 24; d.setAttribute("data-light", h < 5.8 || h >= 19.3 ? "night" : h < 10.8 ? "morning" : h < 16.5 ? "midday" : "evening"); } catch (e) {}
  try {
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (known || still || window.sessionStorage.getItem("rxt-loaded")) d.classList.add("no-loader");
    else { window.sessionStorage.setItem("rxt-loaded", "1"); d.classList.add("loader-on"); }
  } catch (e) { d.classList.add("no-loader"); }

  function add(src) {
    if (done[src]) return;
    done[src] = true;
    var s = document.createElement("script");
    s.async = false;
    s.src = src;
    document.head.appendChild(s);
  }
  var LANDING = ["/story.js", "/handover.js", "/voyage.js", "/reels.js"];
  window.rxtParts = {
    landing: function () {
      if (done.landing) return;
      done.landing = true;
      LANDING.forEach(function (src) { add(src); });
    },
  };
  if (!known) {
    LANDING.forEach(function (src) { var l = document.createElement("link"); l.rel = "preload"; l.as = "script"; l.href = src; document.head.appendChild(l); });
    document.addEventListener("DOMContentLoaded", window.rxtParts.landing, { once: true });
  }
})();
