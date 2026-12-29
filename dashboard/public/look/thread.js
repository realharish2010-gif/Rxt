// The gold thread: one foil security thread, woven through every sheet of the landing page from the strip in the opening to the ring round the last rosette.
// Like the thread in a real note it lies in the paper and comes to the surface in windows. A window lights up when the reader gets there and goes dark on
// the way back, so the thread shows how far down the page you are; the header's rule fills with the same foil. It keeps to the margins and the gaps between
// things, passes behind pictures, and leaves out any window that would touch a word or a button. Decoration only.
(function () {
  "use strict";
  var body = document.body, root = document.documentElement, reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var $ = function (s, el) { return (el || document).querySelector(s); }, all = function (s, el) { return [].slice.call((el || document).querySelectorAll(s)); };
  var landing = function () { return body.classList.contains("landing"); }, small = window.matchMedia("(max-width: 900px)");
  var more = $(".hero-more"), reels = $(".reels"), formula = $(".chapter--formula"), routine = $(".chapter--routine"), label = $(".chapter--label"), handover = $(".chapter--handover"), stage = $(".handover-stage"), cta = $(".chapter--cta"), header = $(".header");
  if (!reels || !formula || !routine || !label || !stage || !cta || !header) return;
  var windows = [], rule = document.createElement("i"), lit = 0, raf = 0, W = 0, H = 0, long = 1, hand = null;
  rule.className = "thread-rule"; rule.setAttribute("aria-hidden", "true"); header.appendChild(rule);

  function out() { return small.matches ? 0.13 : 0.345; }      // where it leaves the hands' sheet for the last one
  function box(el, from) { var b = el.getBoundingClientRect(), t = from.getBoundingClientRect(); return { x: b.left - t.left, y: b.top - t.top, r: b.right - t.left, b: b.bottom - t.top }; }
  // the way through each sheet: corners, measured from the sheet's own top left corner. It always runs on the side where there is nothing to read
  function ways() {
    var edge = parseFloat(getComputedStyle(reels.querySelector(".reels-head")).paddingLeft) || 20, L = Math.round(edge / 2), R = W - L, phone = small.matches, list = [];
    var tall = function (el) { return el.offsetHeight; }, card = $(".reel-card.is-now", reels) || $(".reels-rail", reels), shelf = box($(".reels-shelf", reels), reels), head = box($(".reels-head", reels), reels), c = box(card, reels);
    var gap = (head.b + c.y - (phone ? 14 : 20)) / 2, under = Math.min(tall(reels) - 34, Math.max(shelf.b, c.b + 20) + (tall(reels) - Math.max(shelf.b, c.b + 20)) / 2);
    if (phone) { list.push([more, [[R, 12], [R, tall(more)]]]); list.push([reels, [[R, 0], [R, gap], [L, gap], [L, tall(reels)]]]); }
    else { var x0 = W * 0.504 + 7, xc = (c.x + c.r) / 2; list.push([reels, [[x0, 10], [x0, 44], [R, 44], [R, gap], [xc, gap], [xc, under], [L, under], [L, tall(reels)]]]); }
    var w = box($(".weights", formula), formula), above = box($(".formula-in > .note", formula), formula), tip = $(".formula-in > .tip", formula); if (tip) above.b = Math.max(above.b, box(tip, formula).b);
    if (phone) { var g = (above.b + w.y) / 2; list.push([formula, [[L, 0], [L, g], [R, g], [R, tall(formula)]]]); }
    else { var low = (w.b + tall(formula)) / 2 + 6; list.push([formula, [[L, 0], [L, low], [R, low], [R, tall(formula)]]]); }
    var tops = all(".steps-list li", routine).map(function (li) { return box(li, routine).y + (phone ? -34 : 14); }), way = [[R, 0]];
    if (tops[1] - tops[0] > H * 0.3) tops.slice(1).forEach(function (y, i) { way.push([i % 2 ? L : R, y], [i % 2 ? R : L, y]); }); else way.push([R, 24], [L, 24]);
    way.push([L, tall(routine)]); list.push([routine, way]);
    list.push([label, [[L, 0], [L, tall(label)]]]);
    var foot = tall(stage) - (phone ? 17 : 27), off = W * out(); list.push([stage, [[L, 0], [L, foot], [off, foot], [off, tall(stage)]]]);
    return list;
  }
  function busy(host) {                                       // everything on this sheet that is there to be read or pressed
    var t = host.getBoundingClientRect(), out = [], side = host === stage ? 7 + W * 0.032 : 7, add = function (b) { if (b.width > 1 && b.height > 1) out.push([b.left - t.left - side, b.top - t.top - 5, b.right - t.left + side, b.bottom - t.top + 5]); };      // the words beside the hands drift a little: they get more room
    var walk = document.createTreeWalker(host, NodeFilter.SHOW_TEXT), n, r = document.createRange();
    while ((n = walk.nextNode())) if (n.nodeValue.trim() && !n.parentElement.closest(".lamp, .sr-only, .thread")) { r.selectNodeContents(n); [].forEach.call(r.getClientRects(), add); }
    all("a, button, .cut", host).forEach(function (e) { if (!e.closest(".lamp")) add(e.getBoundingClientRect()); }); return out;
  }
  function lay() {
    if (!landing()) return;
    W = root.clientWidth; H = window.innerHeight; long = Math.max(1, root.scrollHeight - H); windows = [];
    var phone = small.matches, open = phone ? 30 : 44, step = phone ? 42 : 60, turn = phone ? 14 : 26, y0 = window.scrollY, plan = ways().map(function (q) { var t = q[0].getBoundingClientRect(); return { host: q[0], way: q[1], words: busy(q[0]), top: t.top + y0, tall: t.height }; });
    plan.forEach(function (q) {
      var old = $(":scope > .thread", q.host); if (old) old.remove();
      var pts = [], p = q.way, i, k;                          // the corners are rounded, then the way is measured out in even steps
      for (i = 0; i < p.length; i++) {
        var a = p[i - 1], b = p[i], c = p[i + 1]; if (!a || !c) { pts.push(b); continue; }
        var la = Math.hypot(b[0] - a[0], b[1] - a[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]), r = Math.min(turn, la / 2, lc / 2), s = [b[0] + (a[0] - b[0]) * r / (la || 1), b[1] + (a[1] - b[1]) * r / (la || 1)], e = [b[0] + (c[0] - b[0]) * r / (lc || 1), b[1] + (c[1] - b[1]) * r / (lc || 1)];
        for (k = 0; k <= 6; k++) { var t = k / 6; pts.push([(1 - t) * (1 - t) * s[0] + 2 * t * (1 - t) * b[0] + t * t * e[0], (1 - t) * (1 - t) * s[1] + 2 * t * (1 - t) * b[1] + t * t * e[1]]); }
      }
      var sum = [0]; for (i = 1; i < pts.length; i++) sum.push(sum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
      var total = sum[sum.length - 1], n = Math.max(1, Math.round(total / step)), each = total / n, seg = 1, at = function (d) { while (seg > 1 && sum[seg - 1] > d) seg--; while (seg < sum.length - 1 && sum[seg] < d) seg++; var f = (d - sum[seg - 1]) / ((sum[seg] - sum[seg - 1]) || 1); return [pts[seg - 1][0] + (pts[seg][0] - pts[seg - 1][0]) * f, pts[seg - 1][1] + (pts[seg][1] - pts[seg - 1][1]) * f]; };
      var free = function (u, v) { var x0 = Math.min(u[0], v[0]), x1 = Math.max(u[0], v[0]), y1 = Math.min(u[1], v[1]), y2 = Math.max(u[1], v[1]); return !q.words.some(function (o) { return x1 > o[0] && x0 < o[2] && y2 > o[1] && y1 < o[3]; }); };
      var d = "", html = "", hold = q.host === stage;
      for (i = 0; i < n; i++) {
        var from = at(i * each), to = at((i + 1) * each); if (!free(from, to)) continue;
        d += "M" + from.map(Math.round); for (k = 1; k <= 4; k++) d += "L" + at((i + k / 4) * each).map(function (v) { return Math.round(v * 10) / 10; });
        var u = at((i + 0.5) * each - open / 2), v = at((i + 0.5) * each + open / 2), len = Math.hypot(v[0] - u[0], v[1] - u[1]), ang = Math.atan2(v[1] - u[1], v[0] - u[0]); if (len < open * 0.9) len = Math.min(len, open * 0.72);
        html += '<i style="width:' + len.toFixed(1) + "px;transform:translate(" + ((u[0] + v[0]) / 2 - len / 2).toFixed(1) + "px," + ((u[1] + v[1]) / 2).toFixed(1) + "px) rotate(" + ang.toFixed(3) + 'rad)"></i>';
        // when it lights up: as it passes a line a little below the middle of the screen; on the held sheet of the hands, with the way through that sheet
        windows.push({ y: hold ? handover.getBoundingClientRect().top + y0 - H * 0.3 + (i / n) * (handover.offsetHeight - H * 0.62) : q.top + (u[1] + v[1]) / 2 - H * 0.64, el: null, on: false, host: q.host });
      }
      var t = document.createElement("div"); t.className = "thread"; t.setAttribute("aria-hidden", "true"); t.innerHTML = '<svg width="' + W + '" height="' + Math.ceil(q.tall) + '"><path d="' + d + '"/></svg>' + html;
      q.host.insertBefore(t, q.host.firstChild); var made = all("i", t), first = windows.length - made.length; made.forEach(function (el, m) { windows[first + m].el = el; });
    });
    // sideways stretches keep their order: a window never lights before the one ahead of it on the way
    for (var m = 1; m < windows.length; m++) if (windows[m].y < windows[m - 1].y + 3) windows[m].y = windows[m - 1].y + 3;
    lit = 0; step_();
  }
  function step_() {
    raf = 0; if (!landing()) return; var y = window.scrollY, n = windows.length;
    if (reduce.matches) { windows.forEach(function (w) { w.el.classList.add("on"); }); }
    else { while (lit < n && windows[lit].y <= y) windows[lit++].el.classList.add("on"); while (lit > 0 && windows[lit - 1].y > y) windows[--lit].el.classList.remove("on"); }
    rule.style.transform = "scaleX(" + Math.min(1, y / long).toFixed(4) + ")";
  }
  function wake() { if (!raf) raf = requestAnimationFrame(step_); }
  window.addEventListener("scroll", wake, { passive: true });
  var later = 0, again = function () { clearTimeout(later); later = setTimeout(lay, 220); };
  window.addEventListener("resize", again); if (window.ResizeObserver) new ResizeObserver(again).observe($("main.hero"));
  var rail = $(".reels-rail", reels); if (rail) { var built = new MutationObserver(function () { if ($(".reel-card.is-now", reels)) { built.disconnect(); again(); } }); built.observe(rail, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] }); }      // once the Reels are on their shelf
  new MutationObserver(function () { if (landing() && !windows.length) again(); }).observe(body, { attributes: true, attributeFilter: ["class"] });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(again); else again();

  // the last stretch, on the closing sheet: from under the sheet above down to the ring, which look/sheets.js draws in 3D. It gives the place where the ring begins
  window.rxtThread = {
    join: function (to, show) {
      if (!hand) { hand = document.createElementNS("http://www.w3.org/2000/svg", "svg"); hand.setAttribute("class", "thread-end"); hand.setAttribute("aria-hidden", "true"); hand.innerHTML = '<path class="a"/><path class="b"/><path class="c"/>'; cta.appendChild(hand); }
      if (!to) { hand.style.display = "none"; return; } hand.style.display = "";
      var x = to.x, y = to.y, x0 = W * out(), bend = to.way === null ? [x0, y * 0.72, x - (x - x0) * 0.62, y] : [to.way, y * 0.42, to.way - 3, y];
      var d = "M" + x0.toFixed(1) + " -8C" + bend[0].toFixed(1) + " " + bend[1].toFixed(1) + " " + bend[2].toFixed(1) + " " + bend[3].toFixed(1) + " " + (x + 1).toFixed(1) + " " + y.toFixed(1);
      all("path", hand).forEach(function (p, i) { p.setAttribute("d", d); p.style.strokeWidth = [to.wide, to.wide * 0.62, to.wide * 0.16][i]; p.style.strokeDasharray = "100"; p.setAttribute("pathLength", "100"); p.style.strokeDashoffset = (100 - 100 * Math.min(1, show)).toFixed(1); });
    }
  };
})();
