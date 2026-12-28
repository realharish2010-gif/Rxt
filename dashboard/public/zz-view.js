// TEMPORARY test page: shows the Overview in frames of given sizes, one group at a time. Changing the window's height moves to the next group.
(function () {
  var G = window.ZZ_GROUPS || [], at = -1, html = "", from = new URLSearchParams(location.search).get("g");
  if (from) at = Number(from) - 1;
  document.documentElement.style.cssText = "margin:0;background:#777";
  document.body.style.margin = "0";
  function show() {
    at++; document.body.innerHTML = "";
    var g = G[at]; if (!g) { document.body.textContent = "end"; return; }
    var x = 0;
    g.forEach(function (f) {
      var e = document.createElement("iframe"); e.style.cssText = "position:absolute;top:0;border:0;left:" + x + "px;width:" + f.w + "px;height:" + f.h + "px"; x += f.w + 8;
      document.body.appendChild(e);
      var w = e.contentWindow, d = e.contentDocument; d.open(); w.__Q = f.q; w.__R = f.r || ""; if (f.calm) { var mm = w.matchMedia.bind(w); w.matchMedia = function (s) { return /reduced-motion: reduce/.test(s) ? { matches: true, addEventListener: function () {}, addListener: function () {} } : mm(s); }; } d.write(html); d.close();
    });
  }
  fetch("/zz-dose").then(function (r) { return r.text(); }).then(function (t) { html = t; var h = innerHeight; window.addEventListener("resize", function () { if (innerHeight !== h) { h = innerHeight; show(); } }); document.title = "ready"; });
})();
