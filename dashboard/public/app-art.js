/* app-art.js: decoration for the signed-in pages, nothing else.
   Marks <body> with the page being shown (data-route) so the stylesheet can art-direct each page, and gives
   every page masthead its ledger line ("No. 03 · Fri, 12 Dec"). It reads the page; it never changes what any
   button, link or form does, and adds no elements. */
(function () {
  "use strict";
  var ORDER = ["overview", "new", "queue", "slots", "genres", "music", "styles", "posts", "analytics", "learning", "trends", "runs", "alerts", "reports", "audit"];
  var body = document.body;
  var page = document.getElementById("page");
  if (!page) return;

  function current() {
    var n = location.hash.replace(/^#\/?/, "").split(/[/?]/)[0] || "overview";
    return ORDER.indexOf(n) >= 0 ? n : "overview";
  }

  function stamp() {
    if (!body.classList.contains("app")) { body.removeAttribute("data-route"); return; }
    var n = current();
    if (body.getAttribute("data-route") !== n) body.setAttribute("data-route", n);
    var head = page.querySelector(":scope > .page-head");
    if (!head || head.hasAttribute("data-art")) return;
    var no = ORDER.indexOf(n) + 1;
    var day = new Date().toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
    head.setAttribute("data-art", "");
    head.style.setProperty("--eyebrow", JSON.stringify("No. " + (no < 10 ? "0" + no : no) + "   ·   " + day));
  }

  window.addEventListener("hashchange", stamp);
  document.addEventListener("rxt:page", stamp);
  var app = body.classList.contains("app");
  new MutationObserver(function () { if (body.classList.contains("app") !== app) { app = !app; stamp(); } }).observe(body, { attributes: true, attributeFilter: ["class"] });   // the desk opened or closed
  stamp();
})();
