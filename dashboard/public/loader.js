// Decides, before the page paints, whether the branded loader plays: once per tab, never for people who ask
// their device for less motion. Decoration only: the loader hides itself with CSS even if nothing else runs.
(function () {
  var d = document.documentElement;
  // light mode is optional (the switch in the signed-in header); set it before the page paints so there is no flash
  try { if (window.localStorage.getItem("rxt-desk-theme") === "light") d.setAttribute("data-desk", "light"); } catch (e) {}
  try {
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (still || window.sessionStorage.getItem("rxt-loaded")) { d.classList.add("no-loader"); return; }
    window.sessionStorage.setItem("rxt-loaded", "1");
    d.classList.add("loader-on");
  } catch (e) { d.classList.add("no-loader"); }
})();
