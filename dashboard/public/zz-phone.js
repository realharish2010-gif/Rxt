// TEMPORARY: a phone-sized frame of the landing page, a filmstrip of where the capsule is, and a printed log.
(async function () {
  var q = new URLSearchParams(location.search), w = +(q.get("w") || 390), h = +(q.get("h") || 740), mode = q.get("m") || "live", dir = q.get("d") || "";
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var c = document.createElement("canvas"), gl2 = c.getContext("webgl2"), dbg = gl2 && gl2.getExtension("WEBGL_debug_renderer_info");
  var pre = document.createElement("pre"); pre.style.cssText = "position:absolute;left:0;top:" + (mode === "live" ? h + 30 : 0) + "px;margin:4px;white-space:pre-wrap;width:1400px";
  var log = function (s) { pre.textContent += s + "\n"; };
  document.body.appendChild(pre);
  log("webgl2 " + !!gl2 + " " + (dbg ? gl2.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : "") + " mem " + navigator.deviceMemory);
  try { sessionStorage.removeItem("rxt-loaded"); if (q.get("noload")) sessionStorage.setItem("rxt-loaded", "1"); } catch (e) {}
  if (mode === "look") {   // the whole page, a screen at a time
    try { sessionStorage.setItem("rxt-loaded", "1"); } catch (e) {}
    var cols = Math.floor(1440 / (w + 4)), N = +(q.get("n") || cols * 3), from = +(q.get("from") || 0), fs = []; pre.remove();
    for (var i = 0; i < N; i++) { var e = document.createElement("iframe"); e.setAttribute("inert", ""); e.style.cssText = "position:absolute;border:0;left:" + (i % cols) * (w + 4) + "px;top:" + Math.floor(i / cols) * (h + 4) + "px;width:" + w + "px;height:" + h + "px"; e.src = "/"; document.body.appendChild(e); fs.push(e); await wait(250); }
    await wait(4000);
    fs.forEach(function (e, i) { var D = e.contentDocument, st = D.createElement("style"); st.textContent = "html{scrollbar-width:none!important;scroll-behavior:auto!important}"; D.head.appendChild(st); D.documentElement.inert = true; });
    for (var step = 1; step <= 6; step++) { fs.forEach(function (e, i) { e.contentWindow.scrollTo(0, (from + i) * (h - 70) * step / 6); }); await wait(350); }
    await wait(1500); document.title = "ready"; return;
  }
  var f = document.createElement("iframe"); f.style.cssText = "position:absolute;left:" + (mode === "live" ? 0 : -3000) + "px;top:0;border:0;width:" + w + "px;height:" + h + "px";
  if (mode !== "live") f.style.left = (1440 - w) + "px";
  f.setAttribute("aria-hidden","true"); document.body.appendChild(f); var t0 = performance.now(); f.src = "/" + (q.get("q") || "");
  if (mode === "live") return;
  // film: every `gap` ms draw poster + canvas as they are, on a small frame
  var K = +(q.get("k") || 0.3), n = +(q.get("n") || 24), gap = +(q.get("gap") || 150), per = Math.floor((1440 - w - 10) / (w * K + 6)), sheet = document.createElement("canvas");
  sheet.width = 1440 - w - 10; sheet.height = Math.ceil(n / per) * (h * K + 22); sheet.style.cssText = "position:absolute;left:0;top:18px"; document.body.appendChild(sheet);
  var g = sheet.getContext("2d"); g.font = "10px monospace"; pre.style.top = sheet.height + 20 + "px"; pre.style.width = sheet.width + "px";
  while (!(f.contentWindow && f.contentWindow.location.href !== "about:blank" && f.contentDocument.querySelector(".hero-3d canvas"))) await wait(5);
  var W = f.contentWindow, D = f.contentDocument, box = D.querySelector(".hero-3d"), cv = box.querySelector("canvas"), im = box.querySelector("img");
  var st = D.createElement("style"); st.textContent = "html{scrollbar-width:none!important}"; D.head.appendChild(st); D.documentElement.inert = true;
  ["warn", "error"].forEach(function (m) { W.console[m] = function () { log("!" + m + " " + Array.from(arguments).map(function (x) { return x && x.stack || x; }).join(" ")); }; }); W.addEventListener("error", function (e) { log("!err " + (e.message || (e.target && e.target.src))); }, true);
  function grab(i, label) { return new Promise(function (r) { setTimeout(function () { W.requestAnimationFrame(function () {
    var x = (i % per) * (w * K + 6), y = Math.floor(i / per) * (h * K + 22) + 12, br = cv.getBoundingClientRect(), ir = im.getBoundingClientRect(), io = +W.getComputedStyle(im).opacity, co = +W.getComputedStyle(cv).opacity;
    g.fillStyle = "#cfd6cb"; g.fillRect(x, y, w * K, h * K); g.save(); g.beginPath(); g.rect(x, y, w * K, h * K); g.clip();
    var H1 = D.querySelector(".hero h1").getBoundingClientRect(), text = D.querySelectorAll(".chapter h1,.chapter h2,.chapter p,.chapter li,.chapter .btn,.rx-label"); g.fillStyle = "rgba(0,0,0,.12)";
    text.forEach(function (e) { var b = e.getBoundingClientRect(); if (b.bottom > 0 && b.top < h) g.fillRect(x + b.left * K, y + b.top * K, b.width * K, b.height * K); });
    if (io > 0.01 && im.complete) { g.globalAlpha = io; g.drawImage(im, x + ir.left * K, y + ir.top * K, ir.width * K, ir.height * K); g.globalAlpha = 1; }
    g.globalAlpha = co; g.drawImage(cv, x + br.left * K, y + br.top * K, br.width * K, br.height * K); g.globalAlpha = 1; g.restore();
    g.fillStyle = "#000"; g.fillText((label || Math.round(performance.now() - t0)) + (box.classList.contains("is-live") ? " L" : "") + " p" + io.toFixed(1), x, y - 3);
    var S = W.__rxtStory || {}; log([i, label || Math.round(performance.now() - t0), "ch " + S.chapter + " pos " + (S.pos || 0).toFixed(2), "buf " + cv.width + "x" + cv.height, "box " + Math.round(br.width) + "x" + Math.round(br.height), "inner " + W.innerWidth + "x" + W.innerHeight, "h1top " + Math.round(H1.top), "docW " + D.documentElement.scrollWidth].join("  "));
    r(); }); }, 0); }); }
  if (mode === "start") { for (var i = 0; i < n; i++) { await grab(i); await wait(gap); } }
  if (mode === "story") {   // every chapter, start, middle, end, after it settles
    await wait(q.get("s") || 7000); var ch = D.querySelectorAll(".chapter[data-chapter]"), k = 0, sc = D.scrollingElement; D.documentElement.style.scrollBehavior = "auto";
    for (var a = 0; a < ch.length; a++) for (var part of [0.05, 0.35, 0.65, 0.95]) { var b = ch[a].getBoundingClientRect(); W.scrollTo(0, sc.scrollTop + b.top + b.height * part - h / 2); await wait(1500); await grab(k++, a + "/" + part); }
  }
  if (mode === "bar") {   // the address bar slides away: the page gets 56px taller while scrolling, then comes back
    await wait(q.get("s") || 7000); var j = 0; await grab(j++, "rest"); D.documentElement.style.scrollBehavior = "auto";
    for (var u = 1; u <= 8; u++) { f.style.height = h + u * 7 + "px"; W.scrollBy(0, 7); await wait(16); await grab(j++, "+" + u * 7); }
    for (var z = 0; z < 6; z++) { await wait(60); await grab(j++, "wait"); }
    for (u = 7; u >= 0; u--) { f.style.height = h + u * 7 + "px"; W.scrollBy(0, -7); await wait(16); await grab(j++, "+" + u * 7); }
    await wait(400); await grab(j++, "end");
  }
  log("done");
})();
