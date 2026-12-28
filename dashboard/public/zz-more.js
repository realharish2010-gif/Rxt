// TEMPORARY: extra steps for the test page
window.ZZ_MORE = function (S, T) {
  S.pt = function (fx, fy, ms) { return T.move(T.W.innerWidth * fx, T.W.innerHeight * fy, +ms || 300); };
  S.press = async function (fx, fy) { var x = T.W.innerWidth * fx, y = T.W.innerHeight * fy; await T.move(x, y, 200); T.ev("pointerdown", x, y, "mouse"); };
  // is every control really on top where it shows? scrolls through the page and asks the browser what is at each one's middle
  S.hour = async function (v) { var r = T.$$(".sun input")[0]; r.value = v; r.dispatchEvent(new T.W.Event("input", { bubbles: true })); await T.wait(3500); };
  S.hit = async function () {
    var dim = function (e) { var o = 1; while (e && e !== T.D.body) { o *= +T.W.getComputedStyle(e).opacity; e = e.parentElement; } return o < 0.15; };
    var W = T.W, D = T.D, bad = [], n = 0, H = W.innerHeight, seen = new Set();
    for (var y = 0; y < D.documentElement.scrollHeight; y += Math.round(H * 0.45)) {
      W.scrollTo(0, y); await T.wait(90);
      T.$$("#page a, #page button, #page input, #page select, #page textarea, #page summary, main a, main button, .hero-actions a").forEach(function (e) {
        if (seen.has(e) || e.closest("[hidden]") || e.disabled || (e.tagName !== "SUMMARY" && e.closest("details:not([open])"))) return;
        var b = e.getClientRects()[0] || e.getBoundingClientRect(), cs = W.getComputedStyle(e); if (b.width < 3 || b.height < 3 || cs.visibility === "hidden" || cs.pointerEvents === "none") return;
        var x = b.left + b.width / 2, m = b.top + b.height / 2; if (dim(e) || m < 130 || m > H - 76 || x < 0 || x > W.innerWidth) return;
        seen.add(e); n++; var h = D.elementFromPoint(x, m), l = e.closest("label");
        if (h && (e === h || e.contains(h) || h.contains(e) && h.matches("label, .choice, a, button") || (l && l.contains(h)) || (e.id && h.closest("label[for='" + e.id + "']")))) return;
        bad.push((e.id ? "#" + e.id : e.className || e.tagName) + " '" + (e.textContent || "").trim().slice(0, 16) + "' under " + (h ? h.tagName + "." + (h.className.baseVal === undefined ? h.className : "svg") : "nothing"));
      });
    }
    T.log(n + " controls checked, " + bad.length + " covered" + (bad.length ? ": " + bad.slice(0, 5).join(" | ") : ""));
  };
  S.dump = function () { var m = T.W.__rxtM; T.log("M" + JSON.stringify({ W: Math.round(m.W), H: Math.round(m.H), end: Math.round(m.end), tip: m.tip, box: m.box }, function (k, v) { return typeof v === "number" ? Math.round(v) : v; }) + " Y" + Math.round(T.W.scrollY)); };
  // a frame of the live ground, drawn elsewhere, put where the canvas would be (this browser has no WebGL)
  S.gl = async function (n) { var w = T.$("#world"), im = new T.W.Image(); im.src = "/zz-gl/" + n; im.style.cssText = "position:absolute;inset:0;width:100%;height:100%"; await im.decode(); w.appendChild(im); w.classList.add("w-live"); T.D.documentElement.classList.add("world-on"); await T.wait(700); };
  S.shift = function (n) { T.log((n || "layout shift") + " " + ((T.W.__cls || 0).toFixed ? (T.W.__cls || 0).toFixed(4) : 0) + " | " + (T.W.__src || []).join(" | ")); };
  try { T.W.__cls = 0; new T.W.PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { if (!e.hadRecentInput) { T.W.__cls += e.value; if (e.value > 0.01) (T.W.__src = T.W.__src || []).push(e.value.toFixed(3) + "@" + Math.round(e.startTime) + " " + (e.sources || []).slice(0, 3).map(function (q) { return q.node ? (q.node.className && q.node.className.split ? "." + q.node.className.split(" ")[0] : q.node.nodeName) + " " + Math.round(q.previousRect.top) + ">" + Math.round(q.currentRect.top) + "h" + Math.round(q.currentRect.height) : "?"; }).join("; ")); } }); }).observe({ type: "layout-shift", buffered: true }); } catch (e) {}
};
