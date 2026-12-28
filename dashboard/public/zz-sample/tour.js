// TEMPORARY: opens every page of the sample in one frame and lists script errors and error messages.
(async function () {
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); }, out = [], errs = [];
  document.body.style.margin = "0";
  var e = document.createElement("iframe"); e.style.cssText = "border:0;width:1000px;height:860px"; document.body.appendChild(e);
  var html = await (await fetch("index.html")).text(), w = e.contentWindow, d = e.contentDocument;
  d.open(); w.__Q = "?x=1"; w.addEventListener("error", function (x) { errs.push(x.message + " " + String(x.filename || (x.target && (x.target.src || x.target.href)) || "").split("/").pop() + ":" + (x.lineno || "")); }, true); w.addEventListener("unhandledrejection", function (x) { errs.push("promise " + x.reason); }); d.write(html); d.close();
  await wait(4500);
  var pages = [].map.call(d.querySelectorAll('nav a[href^="#/"]'), function (a) { return a.getAttribute("href"); }).filter(function (x, i, all) { return all.indexOf(x) === i; });
  for (var p of pages.concat(["#/"])) {
    errs.length = 0; w.location.hash = p; await wait(p === "#/styles" ? 4000 : 1300);
    var text = (d.querySelector(".page") || d.body).innerText.replace(/\s+/g, " ");
    var bad = (text.match(/(undefined|\bNaN\b|\[object|Couldn.t|went wrong|Not in the sample|not found)[^.]{0,60}/g) || []).slice(0, 3);
    out.push((errs.length || bad.length ? "LOOK " : "ok   ") + p + "  " + text.length + " letters  " + errs.slice(0, 3).join(" | ") + " " + bad.join(" | "));
  }
  var pre = document.createElement("pre"); pre.style.cssText = "position:fixed;left:0;right:0;top:0;margin:0;padding:12px;background:#fff;color:#000;font:12px/1.5 monospace;white-space:pre-wrap;z-index:9"; pre.textContent = out.join("\n"); document.body.appendChild(pre); document.title = "done";
})();
