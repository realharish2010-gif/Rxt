// TEMPORARY test wrapper. ?go=<query> opens the test page itself after a pause; ?w=360,412&r=posts,queue shows frames (s = scale, m = light|dark, q = extra query).
setTimeout(async function () {
  var q = new URLSearchParams(location.search), s = +(q.get("s") || 1), h = +(q.get("h") || 813) ;
  if (q.get("go")) { location.replace((q.get("live") ? "/zz-live?" : "/zz-test?") + q.get("go")); return; }
  if (q.get("m")) localStorage.setItem("rxt-desk-theme", q.get("m"));
  var html = await (await fetch(q.get("live") ? "/zz-live" : "/zz-test")).text(), rs = (q.get("r") || "").split(","), ys = (q.get("y") || "0").split(","); document.body.innerHTML = ""; document.body.style.cssText += ";display:block;position:relative";
  var x = 0;
  q.get("w").split(",").forEach(function (w, i) {
    var f = document.createElement("iframe"); f.style.cssText = "position:absolute;top:0;border:0;transform-origin:0 0;transform:scale(" + s + ");left:" + x + "px;width:" + w + "px;height:" + h + "px"; x += w * s + 8; document.body.appendChild(f);
    var d = f.contentDocument, r = rs[i] === undefined ? rs[0] : rs[i], y = ys[i] === undefined ? ys[0] : ys[i];
    d.open(); f.contentWindow.__R = r; f.contentWindow.__Y = +y; if (q.get("land")) f.contentWindow.__LAND = 1; if (q.get("calm")) f.contentWindow.__CALM = 1; d.write(html); d.close();
    setTimeout(function () { try { f.contentWindow.scrollTo({ top: +y, behavior: "instant" }); f.contentWindow.__errs.push("asked " + y + " got " + f.contentWindow.scrollY); var n = 0, iv = setInterval(function () { f.contentWindow.scrollTo({ top: +y, behavior: "instant" }); if (++n > 3) clearInterval(iv); }, 600); if (q.get("click")) f.contentDocument.querySelector(q.get("click")).click(); } catch (e) { f.contentWindow.__errs.push("scroll " + e.message); } }, +(q.get("yt") || 3500));
    setInterval(function () { document.title = [].map.call(document.querySelectorAll("iframe"), function (f) { return f.contentWindow.__errs ? f.contentWindow.__errs.join("|") : "?"; }).join(" ## "); var o = document.getElementById("zz-e") || document.body.appendChild(Object.assign(document.createElement("pre"), { id: "zz-e" })); o.style.cssText = "position:fixed;left:0;bottom:0;margin:0;background:#fff;color:#000;font:11px monospace;white-space:pre-wrap;z-index:9"; o.textContent = document.title.slice(0, 500) + "\n" + [].map.call(document.querySelectorAll("iframe"), function (f) { var w = f.contentWindow, d = f.contentDocument; return w.scrollY + "/" + d.documentElement.scrollHeight + " bw" + d.documentElement.scrollWidth + " " + d.body.className + " running:" + d.getAnimations().filter(function (a) { return a.playState === "running"; }).map(function (a) { return a.animationName || a.transitionProperty; }).slice(0, 5) + " unseen:" + [].filter.call(d.querySelectorAll("[data-reveal], .appear"), function (e) { return +w.getComputedStyle(e).opacity < 0.5; }).length; }).join(" || "); }, 700);
  });
}, 3000);
