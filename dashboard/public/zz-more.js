// TEMPORARY: extra steps for the test page
window.ZZ_MORE = function (S, T) {
  S.pt = function (fx, fy, ms) { return T.move(T.W.innerWidth * fx, T.W.innerHeight * fy, +ms || 300); };
  S.press = async function (fx, fy) { var x = T.W.innerWidth * fx, y = T.W.innerHeight * fy; await T.move(x, y, 200); T.ev("pointerdown", x, y, "mouse"); };
  S.shift = function (n) { T.log((n || "layout shift") + " " + ((T.W.__cls || 0).toFixed ? (T.W.__cls || 0).toFixed(4) : 0)); };
  try { T.W.__cls = 0; new T.W.PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { if (!e.hadRecentInput) T.W.__cls += e.value; }); }).observe({ type: "layout-shift", buffered: true }); } catch (e) {}
};
