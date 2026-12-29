// Temporary, for checking only: travels the page bottom to top and writes down how long each step took. ?log shows the last run.
(function () {
  var q = new URLSearchParams(location.search), o = document.getElementById("o"), key = "zz-up";
  if (q.has("log")) { o.textContent = localStorage.getItem(key) || "nothing"; return; }
  var w = Number(q.get("w") || 1425), h = Number(q.get("h") || 900), step = Number(q.get("step") || 300), log = ["run " + location.search];
  function say(t) { log.push(t); localStorage.setItem(key, log.join("\n")); }
  try { sessionStorage.setItem("rxt-loaded", "1"); } catch (e) {}
  var f = document.createElement("iframe"); f.width = w; f.height = h; f.style.border = 0; fetch("/").then(function (r) { return r.text(); }).then(function (t) { f.srcdoc = t; document.body.insertBefore(f, o); });
  f.onload = function () {
    var W = f.contentWindow, d = f.contentDocument, st = d.createElement("style"); st.textContent = "html{scroll-behavior:auto!important}" + (q.get("hide") ? q.get("hide").split(",").map(function (s) { return "." + s; }).join(",") + "{display:none!important}" : "") + (q.get("css") || ""); d.head.appendChild(st);
    var max = 0, y = 0, dir = 1;
    function frame(then) { var t = performance.now(); W.requestAnimationFrame(function () { var a = performance.now(); setTimeout(function () { var b = performance.now(); W.requestAnimationFrame(function () { then(Math.round(b - a), Math.round(performance.now() - t)); }); }, 0); }); }
    function name() { var e = d.elementFromPoint(w / 2, h / 2); e = e && e.closest("section,.band,footer"); return e ? (e.className || e.id).toString().slice(0, 34) : "?"; }
    function go() {
      y += dir * step; if (y > max) y = max; if (y < 0) y = 0; W.scrollTo(0, y); say((dir > 0 ? "down " : "up ") + Math.round(y) + " ...");
      frame(function (js, all) { log.pop(); say((dir > 0 ? "down " : "up ") + Math.round(y) + " " + name() + " script " + js + " frame " + all); if (dir > 0 && y >= max) { dir = -1; setTimeout(go, 4000); return; } if (dir < 0 && y <= 0) { say("done"); o.textContent = log.join("\n"); return; } go(); });
    }
    setTimeout(function () { max = d.documentElement.scrollHeight - h; say("height " + max); go(); }, 3000);
  };
})();
