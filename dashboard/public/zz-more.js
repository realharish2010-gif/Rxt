// TEMPORARY: extra steps for the test page
window.ZZ_MORE = function (S, T) {
  S.pt = function (fx, fy, ms) { return T.move(T.W.innerWidth * fx, T.W.innerHeight * fy, +ms || 300); };
  S.press = async function (fx, fy) { var x = T.W.innerWidth * fx, y = T.W.innerHeight * fy; await T.move(x, y, 200); T.ev("pointerdown", x, y, "mouse"); };
  S.shift = function (n) { T.log((n || "layout shift") + " " + ((T.W.__cls || 0).toFixed ? (T.W.__cls || 0).toFixed(4) : 0) + " | " + (T.W.__src || []).join(" | ")); };
  try { T.W.__cls = 0; new T.W.PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { if (!e.hadRecentInput) { T.W.__cls += e.value; if (e.value > 0.01) (T.W.__src = T.W.__src || []).push(e.value.toFixed(3) + "@" + Math.round(e.startTime) + " " + (e.sources || []).slice(0, 3).map(function (q) { return q.node ? (q.node.className && q.node.className.split ? "." + q.node.className.split(" ")[0] : q.node.nodeName) + " " + Math.round(q.previousRect.top) + ">" + Math.round(q.currentRect.top) + "h" + Math.round(q.currentRect.height) : "?"; }).join("; ")); } }); }).observe({ type: "layout-shift", buffered: true }); } catch (e) {}
};
