// ?v=390x780,390x780@300r,360x640c&s=1 : each window as width x height @ scroll, r = less motion, c = sign-in open. Temporary, for checking only.
(function () {
  var q = new URLSearchParams(location.search), s = Number(q.get("s") || 1), gl = null;
  try { gl = document.createElement("canvas").getContext("webgl"); } catch (e) {}
  document.title = "check, graphics " + !!gl; document.body.append("loading");
  setTimeout(function () {
    try { sessionStorage.setItem("rxt-loaded", "1"); } catch (e) {}
    document.body.textContent = "";
    fetch("/").then(function (r) { return r.text(); }).then(function (t) {
      (q.get("v") || "390x780").split(",").forEach(function (v) {
        var m = v.match(/(\d+)x(\d+)(?:@(\d+))?([rc]*)/), d = document.createElement("div"), f = document.createElement("iframe");
        d.style.width = m[1] * s + "px"; d.style.height = m[2] * s + "px"; f.width = m[1]; f.height = m[2]; f.style.width = m[1] + "px"; f.style.height = m[2] + "px"; f.style.transform = "scale(" + s + ")";
        f.srcdoc = m[4].indexOf("r") < 0 ? t : t.replace("<head>", '<head><script src="/zz-still.js"></script>'); d.appendChild(f); document.body.appendChild(d);
        f.onload = function () { var st = f.contentDocument.createElement("style"); st.textContent = "html{scrollbar-width:none;scroll-behavior:auto!important}"; f.contentDocument.head.appendChild(st);
          if (m[3]) setTimeout(function () { f.contentWindow.scrollTo(0, Number(m[3])); }, 900);
          if (m[4].indexOf("c") >= 0) setTimeout(function () { f.contentDocument.querySelector(".header-cta").click(); }, 1500); };
      });
    });
  }, 4000);
})();
