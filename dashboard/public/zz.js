// TEMPORARY test page: the landing page in frames of any size, each with a list of things to do to the slider.
// ?a=w=1440&h=900&do=...  (url-encoded), b=, c=, d= ... placed in rows
async function run(q, X, Y) {
  var w = +(q.get("w") || 1440), h = +(q.get("h") || 900), todo = (q.get("do") || "top").split(","), z = +(q.get("z") || 1);
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var pre = document.createElement("pre"), log = function (s) { pre.textContent += s + "\n"; };
  pre.style.left = X + "px"; pre.style.top = Y + h * z + 2 + "px"; pre.style.width = w * z + "px";
  try { sessionStorage.setItem("rxt-loaded", "1"); } catch (e) {}
  var f = document.createElement("iframe"); f.width = w; f.height = h; f.style.cssText = "width:" + w + "px;height:" + h + "px;position:absolute;left:" + X + "px;top:" + Y + "px;transform-origin:0 0;transform:scale(" + z + ")"; f.allow = "autoplay"; f.setAttribute("aria-hidden", "true");
  document.body.append(f, pre); f.src = "/?zz";
  if (q.get("calm")) (async function () { while (!(f.contentWindow && f.contentWindow.location.href !== "about:blank")) await wait(0); var mm = f.contentWindow.matchMedia; f.contentWindow.matchMedia = function (s) { return /reduced-motion: reduce/.test(s) ? { matches: true, addEventListener: function () {}, addListener: function () {} } : mm.call(f.contentWindow, s); }; })();
  while (!(f.contentWindow && f.contentWindow.location.href !== "about:blank" && f.contentDocument.querySelector(".reels.is-built"))) await wait(30);
  var W = f.contentWindow, D = f.contentDocument, $ = function (s) { return D.querySelector(s); };
  ["warn", "error"].forEach(function (m) { var o = W.console[m]; W.console[m] = function () { log("!" + m + " " + [].map.call(arguments, function (x) { return x && x.message || x; }).join(" ")); o.apply(W.console, arguments); }; });
  W.addEventListener("error", function (e) { log("!err " + e.message + " " + (e.filename || "").split("/").pop() + ":" + e.lineno); });
  var st = D.createElement("style"); st.textContent = "html{scrollbar-width:none!important;scroll-behavior:auto!important}"; D.head.append(st);
  await wait(400);
  var root = $(".reels"), rail = $(".reels-rail");
  function ev(el, type, x, y, kind, more) { el.dispatchEvent(new W.PointerEvent(type, Object.assign({ bubbles: true, cancelable: true, composed: true, clientX: x, clientY: y, pointerId: 7, isPrimary: true, pointerType: kind || "touch", button: type === "pointermove" ? -1 : 0, buttons: type === "pointerup" ? 0 : 1 }, more || {}))); }
  function now() { return [].findIndex.call(D.querySelectorAll(".reel"), function (l) { return l.classList.contains("is-now"); }); }
  function card() { return D.querySelectorAll(".reel-card")[now()]; }
  function frames(ms) { return new Promise(function (r) { var t = [], s = W.performance.now(); (function go(n) { t.push(n); if (n - s < ms) W.requestAnimationFrame(go); else { var d = t.slice(1).map(function (v, i) { return v - t[i]; }).sort(function (a, b) { return a - b; }); r({ fps: Math.round(1000 * (t.length - 1) / (t[t.length - 1] - t[0])), p95: Math.round(d[Math.floor(d.length * .95)]), worst: Math.round(d[d.length - 1]) }); } })(s); }); }
  var held = null;
  for (var i = 0; i < todo.length; i++) {
    var a = todo[i].split(":"), k = a[0], b;
    if (k === "top") { b = rail.getBoundingClientRect(); W.scrollTo(0, W.scrollY + b.top - (a[1] ? +a[1] : 90)); }
    if (k === "y") W.scrollTo(0, W.scrollY + root.getBoundingClientRect().top + +a[1]);
    if (k === "abs") W.scrollTo(0, +a[1]);
    if (k === "wait") await wait(+a[1]);
    if (k === "go") D.querySelectorAll(".reels-dot")[+a[1]].click();
    if (k === "next" || k === "prev") $(".reels-" + k).click();
    if (k === "watch") D.querySelectorAll(".reel-watch")[now()].click();
    if (k === "tap") card().click();
    if (k === "key") (D.activeElement && root.contains(D.activeElement) ? D.activeElement : $(".reels-dot[aria-current]")).dispatchEvent(new W.KeyboardEvent("keydown", { key: a[1], bubbles: true, cancelable: true }));
    if (k === "hover") { b = card().getBoundingClientRect(); var hx = b.left + b.width * a[1], hy = b.top + b.height * a[2]; ev(D.elementFromPoint(hx, hy) || card(), "pointermove", hx, hy, "mouse", { buttons: 0 }); }
    if (k === "drag" || k === "hold") {                                  // drag:dx:ms  hold: the same, not let go
      b = rail.getBoundingClientRect(); var x0 = b.left + b.width / 2 - (w > 900 ? w * .14 : 0), y0 = b.top + b.height * .5, el = D.elementFromPoint(x0, y0) || rail, ms = +(a[2] || 220), kind = a[3] || "touch", s = W.performance.now(), n = 0, fp = [], lt = s;
      ev(el, "pointerdown", x0, y0, kind);
      await new Promise(function (r) { (function go(t) { var u = Math.min(1, (t - s) / ms); if (t > lt) fp.push(t - lt); lt = t; ev(el, "pointermove", x0 + a[1] * u, y0 + 3 * u, kind); if (u < 1) W.requestAnimationFrame(go); else r(); })(s); });
      if (k === "drag") { ev(el, "pointerup", x0 + +a[1], y0 + 3, kind); el.click && ev(el, "click", x0 + +a[1], y0 + 3, kind); } else held = [el, x0 + +a[1], y0 + 3, kind];
    }
    if (k === "free" && held) { ev(held[0], "pointerup", held[1], held[2], held[3]); held = null; }
    if (k === "fps") { var r = await frames(+(a[2] || 1500)); log("fps " + a[1] + " " + JSON.stringify(r)); }
    if (k === "net") {
      var es = W.performance.getEntriesByType("resource"), g = {}, bad = [];
      es.forEach(function (e) { var u = new URL(e.name), n = u.pathname; if (e.responseStatus >= 400 || (e.responseStatus === 0 && u.origin === W.location.origin)) bad.push(e.responseStatus + " " + n); if (/^\/reels/.test(n)) g[n] = (g[n] || 0) + (e.transferSize || e.encodedBodySize); });
      log((a[1] || "net") + " bad: " + (bad.join(", ") || "none") + " | reels KB: " + Object.keys(g).map(function (n) { return n.replace("/reels/", "") + " " + Math.round(g[n] / 1024); }).join(", ") + " | page KB " + Math.round(es.reduce(function (t, e) { return t + (e.transferSize || 0); }, 0) / 1024));
      new W.ReportingObserver(function (rs) { rs.forEach(function (r) { log("report " + r.type + " " + (r.body.blockedURL || r.body.message || r.body.id || "") + " " + (r.body.effectiveDirective || "")); }); }, { buffered: true }).observe();
      await wait(200);
    }
    if (k === "range") { var rr = await fetch("/reels/video/chai.mp4", { headers: { Range: "bytes=0-99" }, cache: "no-store" }); log("range " + rr.status + " " + rr.headers.get("content-range") + " len " + rr.headers.get("content-length") + " cc " + rr.headers.get("cache-control") + " cf " + rr.headers.get("cf-cache-status")); rr.body && rr.body.cancel(); }
    if (k === "box") { [".reel.is-now .reel-card", ".reel.is-now .reel-info", ".reel.is-now .reel-watch", ".reels-nav", ".chapter--formula"].forEach(function (s) { var q = $(s).getBoundingClientRect(); log(s.split(" ").pop() + " " + [q.left, q.top, q.right, q.bottom].map(Math.round).join(",")); }); }
    if (k === "seek") { var sk = $(".reel-seek"); sk.dispatchEvent(new W.PointerEvent("pointerdown", { bubbles: true })); sk.value = Math.round(a[1] * 1000); sk.dispatchEvent(new W.Event("input", { bubbles: true })); await wait(120); W.dispatchEvent(new W.PointerEvent("pointerup", { bubbles: true })); }
    if (k === "press") { var pb = $(a[1]); pb ? pb.click() : log("no " + a[1]); }
    if (k === "focus") { var fb = $(a[1]); fb.focus(); }
    if (k === "break") { $(".reel-film").src = "/reels/video/none.mp4"; }
    if (k === "off") { D.querySelectorAll(a[1].replace(/\+/g, " ")).forEach(function (q) { q.style.setProperty("display", "none", "important"); }); log("off " + a[1]); }
    if (k === "nomask") { var ns = D.createElement("style"); ns.textContent = ".reels-light,.reels::before{-webkit-mask:none!important;mask:none!important}"; D.head.append(ns); log("nomask"); }
    if (k === "noshadow") { var n2 = D.createElement("style"); n2.textContent = ".reel-card{box-shadow:none!important}"; D.head.append(n2); log("noshadow"); }
    if (k === "pill") { var hb = $(".hero-3d"), hc = $(".hero-3d canvas"), hr = hb.getBoundingClientRect(); log("pill " + hb.className + " top " + Math.round(hr.top) + " h " + Math.round(hr.height) + " canvas " + hc.style.opacity + " " + hc.width + "x" + hc.height + " covered " + D.body.classList.contains("is-covered") + " pad " + W.getComputedStyle($(".chapter--formula")).paddingTop + " formula " + Math.round($(".chapter--formula").getBoundingClientRect().top)); }
    if (k === "say") { var v = $(".reel-film"), l = $(".reel-loop"); log([a[1] || i, "now " + now(), "class " + root.className, "loop " + (l ? (l.paused ? "paused" : "playing") + " " + l.currentTime.toFixed(2) + (l.classList.contains("on") ? " shown" : "") : "-"), "film " + (v ? (v.paused ? "paused" : "playing") + " " + v.currentTime.toFixed(2) + (v.muted ? " muted" : "") + (v.classList.contains("on") ? " shown" : "") : "-"), "btn " + D.querySelectorAll(".reel-watch")[now()].textContent, "said " + $(".reels-said").textContent.slice(0, 40), "docW " + D.documentElement.scrollWidth + "/" + W.innerWidth].join(" | ")); }
  }
}

(async function () {
  await new Promise(function (r) { setTimeout(r, 4500); });
  var top = new URLSearchParams(location.search), x = 0, y = 0, row = 0, all = [], W = +(top.get("W") || 1900);
  "abcdefgh".split("").forEach(function (k) {
    if (!top.get(k)) return;
    var q = new URLSearchParams(top.get(k).replace(/;/g, "&")), z = +(q.get("z") || 1), w = (q.get("w") || 1440) * z, h = (q.get("h") || 900) * z;
    if (x + w > W) { x = 0; y += row; row = 0; }
    all.push(run(q, x, y)); x += w + 8; row = Math.max(row, h + 34);
  });
  await Promise.all(all); document.title = "ready";
})();
