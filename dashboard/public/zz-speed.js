// TEMPORARY, preview only: how smoothly this device moves the page. Open the page with ?speed at the end of its address.
(function () {
  var el = document.createElement("div"), gl, name = "", t0 = 0, n = 0, slow = 0, worst = 0, last = 0, roll = 0, tot = 0, sum = 0;
  try { gl = document.createElement("canvas").getContext("webgl"); var x = gl.getExtension("WEBGL_debug_renderer_info"); name = gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER); gl.getExtension("WEBGL_lose_context").loseContext(); } catch (e) {}
  el.style.cssText = "position:fixed;z-index:9999;left:8px;right:8px;bottom:8px;padding:9px 12px;border-radius:10px;background:#000d;color:#fff;font:600 13px/1.5 system-ui;pointer-events:none"; document.body.appendChild(el);
  addEventListener("scroll", function () { roll = performance.now(); }, { passive: true });
  (function f(t) { requestAnimationFrame(f); var d = t - last; last = t; if (performance.now() - roll > 120 || d > 1000 || !d) return; tot++; sum += d; if (d > 25) slow++; worst = Math.max(worst, d); })(0);
  setInterval(function () { var v = [].slice.call(document.querySelectorAll(".gr video")), dr = 0; v.forEach(function (q) { dr += q.getVideoPlaybackQuality ? q.getVideoPlaybackQuality().droppedVideoFrames : 0; }); el.textContent = "Scrolling: " + (tot ? Math.round(1000 * tot / sum) : "-") + " pictures a second · slow ones " + (tot ? Math.round(slow / tot * 100) : 0) + "% · slowest " + Math.round(worst) + " ms · loops " + (window.RXTReel ? window.RXTReel.count() : "none") + ", " + dr + " dropped · " + name + " · " + innerWidth + "x" + innerHeight + " @" + devicePixelRatio; }, 500);
})();
