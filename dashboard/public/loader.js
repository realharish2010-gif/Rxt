// Decides, before the page paints, whether the branded loader plays: once per tab, never for people who ask
// their device for less motion. Decoration only: the loader hides itself with CSS even if nothing else runs.
(function () {
  var d = document.documentElement;
  try {
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (still || window.sessionStorage.getItem("rxt-loaded")) { d.classList.add("no-loader"); return; }
    window.sessionStorage.setItem("rxt-loaded", "1");
    d.classList.add("loader-on");
  } catch (e) { d.classList.add("no-loader"); }
})();
