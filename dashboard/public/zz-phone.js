// TEMPORARY: shows the test page at phone and tablet widths, side by side.
setTimeout(async function () {
  var q = new URLSearchParams(location.search), html = await (await fetch("/zz-test")).text();
  (q.get("w") || "360,412,768").split(",").forEach(function (w, i) {
    var f = document.createElement("iframe"); f.style.width = w + "px"; f.style.height = (q.get("h") || "790") + "px"; document.body.appendChild(f);
    var d = f.contentDocument; d.open(); d.write(html); d.close();
  });
}, 1800);
