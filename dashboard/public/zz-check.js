// ?v=390x780,390x780@300r,360x640c&s=1 : each window as width x height @ scroll, r = less motion, c = sign-in open. Temporary, for checking only.
(function () {
  var q = new URLSearchParams(location.search), s = Number(q.get("s") || 1), gl = null, sheets = {};
  try { gl = document.createElement("canvas").getContext("webgl"); } catch (e) {}
  document.title = "check, graphics " + !!gl; document.body.append("loading");
  setTimeout(function () {
    try { sessionStorage.setItem("rxt-loaded", "1"); } catch (e) {}
    document.body.textContent = "";
    fetch("/").then(function (r) { return r.text(); }).then(function (t) { return Promise.all((t.match(/rel="stylesheet" href="[^"]+"/g) || []).map(function (l) { var h = l.split('href="')[1].slice(0, -1); return fetch(h).then(function (r) { return r.text(); }).then(function (c) { sheets[h] = c.replace(/\(prefers-reduced-motion: reduce\)/g, "all"); }); })).then(function () { return t; }); }).then(function (t) {
      (q.get("v") || "390x780").split(",").forEach(function (v) {
        var m = v.match(/(\d+)x(\d+)(?:@(\d+)|~(\w+)\.(-?\d+))?([rc]*)/), d = document.createElement("div"), f = document.createElement("iframe");
        d.style.width = m[1] * s + "px"; d.style.height = m[2] * s + "px"; f.width = m[1]; f.height = m[2]; f.style.width = m[1] + "px"; f.style.height = m[2] + "px"; f.style.transform = "scale(" + s + ")";
        f.srcdoc = m[6].indexOf("r") < 0 ? t : t.replace("<head>", '<head><script src="/zz-still.js"></script>').replace(/<link rel="stylesheet" href="([^"]+)">/g, function (a, h) { return "<style>" + (sheets[h] || "") + "</style>"; }); d.appendChild(f); document.body.appendChild(d);
        f.onload = function () { var st = f.contentDocument.createElement("style"); st.textContent = "html{scrollbar-width:none;scroll-behavior:auto!important}" + (q.get("hide") ? q.get("hide").split(",").map(function (h) { return "." + h; }).join(",") + "{display:none!important}" : ""); f.contentDocument.head.appendChild(st);
          var go = function () { var y = Number(m[3] || 0), e = m[4] && f.contentDocument.getElementById(m[4]); if (e) y = e.getBoundingClientRect().top + f.contentWindow.scrollY + Number(m[5]); f.contentWindow.scrollTo(0, y); }; [900, 2200, 3600].forEach(function (w) { setTimeout(go, w); });
          if (m[6].indexOf("c") >= 0) setTimeout(function () { f.contentDocument.querySelector(".header-cta").click(); }, 1500); };
      });
    });
  }, 4000);
})();
