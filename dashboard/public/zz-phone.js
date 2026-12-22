// TEMPORARY test wrapper. ?go=<query> opens the test page itself after a pause; ?w=360,412&r=posts,queue shows frames.
setTimeout(async function () {
  var q = new URLSearchParams(location.search);
  if (q.get("go")) { location.replace("/zz-test?" + q.get("go")); return; }
  var html = await (await fetch("/zz-test")).text(), rs = (q.get("r") || "").split(","), ys = (q.get("y") || "0").split(","); document.body.innerHTML = "";
  q.get("w").split(",").forEach(function (w, i) {
    var f = document.createElement("iframe"); f.style.width = w + "px"; f.style.height = (q.get("h") || "813") + "px"; document.body.appendChild(f);
    var d = f.contentDocument, r = rs[i] === undefined ? rs[0] : rs[i], y = ys[i] === undefined ? ys[0] : ys[i];
    d.open(); f.contentWindow.__R = r; f.contentWindow.__Y = +y; d.write(html); d.close();
    setTimeout(function () { try { f.contentWindow.scrollTo({ top: +y, behavior: "instant" }); } catch (e) {} }, +(q.get("yt") || 3500));
  });
}, 5000);
