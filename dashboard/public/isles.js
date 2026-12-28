/* isles.js: the world behind the signed-in pages (isles.css draws it). Decoration only: it reads the page and never
   changes what a button, form or link does; without it every page works the same.
     - every page is an island: its own colour, sky and hills, and the little place the airship is visiting
     - Overview is the flight itself: the light it is in India now, the airship at this hour of the day, and today's
       posts hanging at their slots
     - on Analytics every post is a stack of coins, as tall as it did against the typical post
     - "2 of 3" gets lamps, tabs show their island when you point at them, the closing card gets its hills
   It runs before app-story.js and app-vault.js, which put the hands, the tape and the seal into the same scene. */
(function () {
  "use strict";
  var W = window.rxtWorld, body = document.body, root = document.documentElement, page = document.getElementById("page");
  if (!W || !page) return;
  var NS = "http://www.w3.org/2000/svg", V = "?7", calm = W.calm, clamp = W.clamp, mix = W.mix;
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  var ISLE = { "new": "new", queue: "queue", slots: "plan", genres: "genres", music: "music", styles: "make", posts: "posts", analytics: "learn", learning: "learning", trends: "trends", runs: "runs", alerts: "alerts", reports: "reports", audit: "audit" };
  var ORDER = ["new", "queue", "slots", "genres", "music", "styles", "posts", "analytics", "learning", "trends", "runs", "alerts", "reports", "audit"];
  var inApp = function () { return body.classList.contains("app"); };
  var routeNow = function () { var n = location.hash.replace(/^#\/?/, "").split(/[/?]/)[0]; return ISLE[n] ? n : "overview"; };
  var src = function (name) { return "/world/isle-" + ISLE[name] + ".webp" + V; };
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; e.setAttribute("aria-hidden", "true"); if (html) e.innerHTML = html; return e; }

  // ------------------------------------------------------------ paper hills
  // A ridge is a few sheets of paper, each cut a little lower than the one behind it, with a gilded edge.
  function ridge(seed, sheets, step, rough) {
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 1200 300"); svg.setAttribute("preserveAspectRatio", "none"); svg.setAttribute("class", "ridge");
    for (var i = 0; i < sheets; i++) {
      var d = "M-20 320", path = document.createElementNS(NS, "path"), s = seed + i * 0.16;
      for (var x = -20; x <= 1220; x += 20) {
        var y = 70 + i * step + rough * (30 * Math.sin(x * 0.0052 + s) + 17 * Math.sin(x * 0.0121 + s * 1.8) + 5 * Math.sin(x * 0.029 + s * 2.4));
        d += "L" + x + " " + y.toFixed(1);
      }
      path.setAttribute("d", d + "L1220 320Z"); path.style.setProperty("--n", i);
      svg.appendChild(path);
    }
    return svg;
  }

  // ------------------------------------------------------------ the masthead of each page
  var worlds = {}, isles = {};
  function word(name) {
    var a = document.querySelector('#site-nav a[data-page="' + name + '"]'), t = "";
    if (a) for (var c = a.firstChild; c; c = c.nextSibling) if (c.nodeType === 3) t += c.textContent;
    t = t.trim() || name;
    return '<div class="ph-word"><span>' + (t + " · ").repeat(8) + "</span></div>";
  }
  function build(name) {
    var n = ORDER.indexOf(name), w = el("div", "ph-world");
    w.innerHTML = '<i class="ph-rays"></i><i class="ph-stars"></i><div class="ph-air"></div>' + word(name) +
      '<img class="ph-puff ph-puff--a" src="/world/puff-1.webp" width="700" height="420" alt="" decoding="async"><img class="ph-puff ph-puff--b" src="/world/puff-3.webp" width="700" height="420" alt="" decoding="async">';
    w.appendChild(ridge(n * 1.7, 4, 26, 1.5)); w.appendChild(ridge(n * 2.3 + 2, 4, 24, 1.1)); w.appendChild(ridge(n * 3.1 + 4, 3, 26, 0.7));
    var isle = el("div", "ph-isle", '<i class="ph-shade"></i><span class="ph-lean"><img src="' + src(name) + '" width="900" height="900" alt="" decoding="async" fetchpriority="high"></span>');
    isle.addEventListener("click", function () { hop(isle); });
    worlds[name] = w; isles[name] = isle;
  }
  function hop(isle) {
    if (calm()) return;
    var img = isle.querySelector("img"), b = isle.getBoundingClientRect();
    if (img.animate) img.animate([{ transform: "none" }, { transform: "translateY(-9%) rotate(-5deg) scale(1.04)", offset: 0.35, easing: "ease-in" }, { transform: "translateY(2%) rotate(1.5deg) scale(1.02, 0.97)", offset: 0.68 }, { transform: "none" }], { duration: 760, easing: "cubic-bezier(0.2, 0.8, 0.3, 1)" });
    if (window.rxtCoins) window.rxtCoins(b.left + b.width / 2, b.top + b.height * 0.4, 9);
  }
  function dress() {
    if (!inApp()) return;
    var name = routeNow(), head = page.querySelector(":scope > .page-head");
    if (body.getAttribute("data-route") !== name) body.setAttribute("data-route", name);   // the colours change with the page
    if (head && !head.querySelector(":scope > .ph-world")) {
      if (name === "overview") head.insertBefore(flight(), head.firstChild);
      else {
        if (!worlds[name]) build(name);
        // the same picture goes back in when a page redraws itself, at the same point of its slow drift
        worlds[name].style.setProperty("--t0", "-" + ((performance.now() / 1000) % 240).toFixed(2) + "s");
        isles[name].style.setProperty("--t0", "-" + ((performance.now() / 1000) % 240).toFixed(2) + "s");
        head.insertBefore(worlds[name], head.firstChild); head.appendChild(isles[name]);
      }
      lean();
    }
    if (name === "overview") { hang(); }
    lamps();
  }

  // the island and its hills lean toward the mouse, once a frame at most
  var mx = 0, my = 0, asked = false;
  function lean() {
    asked = false;
    var h = page.querySelector(":scope > .page-head"); if (!h) return;
    h.style.setProperty("--mx", mx.toFixed(3)); h.style.setProperty("--my", my.toFixed(3));
  }
  document.addEventListener("pointermove", function (e) {
    if (e.pointerType !== "mouse" || !inApp() || calm() || window.scrollY > 700) return;
    mx = e.clientX / window.innerWidth * 2 - 1; my = clamp((e.clientY + window.scrollY) / 640, 0, 1) * 2 - 1;
    if (!asked) { asked = true; requestAnimationFrame(lean); }
  }, { passive: true });

  // ------------------------------------------------------------ Overview: today's flight
  var F = null;
  function flight() {
    if (F) { F.light(); F.loop.wake(); return F.el; }
    var w = el("div", "ph-world ph-flight");
    w.innerHTML = '<div class="fl-sky"></div><i class="ph-rays"></i><i class="ph-stars"></i><div class="ph-air"></div><img class="fl-sun" alt="" width="200" height="200">' +
      '<img class="ph-puff ph-puff--a" src="/world/puff-1.webp" width="700" height="420" alt="" decoding="async"><div class="land land--back"><i></i></div><img class="ph-puff ph-puff--b" src="/world/puff-3.webp" width="700" height="420" alt="" decoding="async">' +
      '<div class="land land--mid"><i></i></div><div class="land land--front"><i></i></div><canvas class="fl-arc"></canvas><div class="fl-drops"></div><canvas class="fl-ship"></canvas>';
    var q = function (s) { return w.querySelector(s); };
    var sun = q(".fl-sun"), arc = q(".fl-arc"), drops = q(".fl-drops"), shipEl = q(".fl-ship"), ship = W.ship(shipEl), now = "", size = "", x = W.spring(0, 7, 0.95), y = W.spring(0, 7, 0.95), mxs = W.spring(0, 10, 1), ac = W.canvas(arc, 1.5);
    F = { el: w, sig: "", geo: null };
    // the dark desk flies through the evening and the night; the light one has the light it is in India now
    F.light = function () {
      var h = W.sky.hour(), l = W.sky.name(h), dark = root.getAttribute("data-desk") !== "light";
      if (dark) l = l === "evening" ? "evening" : "night"; else if (l === "night") l = "evening";
      F.h = h;
      if (l === now) return;
      now = l; w.setAttribute("data-light", l);
      sun.src = "/world/" + (l === "night" ? "moon" : "sun") + ".webp" + V;
      ["back", "mid", "front"].forEach(function (k) { W.picture("w-" + l + "-" + k).then(function (i) { if (now === l) { var n = q(".land--" + k + " i"); n.style.backgroundImage = "url(" + i.src + ")"; n.classList.add("on"); } }, function () {}); });
    };
    F.point = function (h) {                                             // where an hour of the day sits on the arc
      var g = F.geo, t = clamp((h - 6) / 17, 0, 1);
      return [mix(g.x0, g.x1, t), g.y - Math.sin(Math.PI * mix(0.12, 0.88, t)) * g.up];
    };
    F.fit = function () {
      var W0 = w.clientWidth, H = w.clientHeight, key = W0 + "x" + H;
      if (!W0 || key === size && F.geo) return;
      size = key;
      var small = W0 <= 900;
      F.geo = small ? { w: W0, h: H, x0: W0 * 0.13, x1: W0 * 0.87, y: H - 232, up: 30, s: clamp(W0 * 0.4, 140, 230) } : { w: W0, h: H, x0: W0 * 0.5, x1: W0 * 0.95, y: H * 0.5, up: H * 0.24, s: clamp(W0 * 0.2, 220, 330) };
      shipEl.style.width = F.geo.s + "px"; ship.fit();
      w.style.setProperty("--dw", (small ? 50 : clamp(W0 * 0.062, 66, 104)) + "px");
      var g = ac.g; ac.fit(); ac.clear();
      g.strokeStyle = now === "midday" || now === "morning" ? "rgba(8,60,44,0.55)" : "rgba(255,240,200,0.55)"; g.lineWidth = 2; g.setLineDash([2, 9]); g.lineCap = "round"; g.beginPath();
      for (var h = 6; h <= 23; h += 0.25) { var p = F.point(h); if (h === 6) g.moveTo(p[0], p[1]); else g.lineTo(p[0], p[1]); }
      g.stroke();
      F.seat();
    };
    F.seat = function () {
      if (!F.geo) return;
      Array.prototype.forEach.call(drops.children, function (d) { var p = F.point(Number(d.getAttribute("data-h"))); d.style.transform = "translate(" + p[0].toFixed(1) + "px," + p[1].toFixed(1) + "px)"; });
    };
    F.drops = drops;
    var first = true;
    F.loop = W.loop(w, function (dt, t) {
      if (!inApp() || !w.isConnected) return false;
      F.fit(); if (!F.geo) return;
      var g = F.geo, at = F.point(F.h), quiet = calm(), to = [at[0], at[1] - g.s * (g.w <= 900 ? 0.3 : 0.24)];
      if (first) { first = false; x.x = quiet ? to[0] : -g.s; y.x = quiet ? to[1] : to[1] + 90; ship.load(); }
      mxs.to = mx; mxs.step(dt);
      x.to = clamp(to[0], g.s * 0.5, g.w - g.s * 0.42) + mxs.x * 14; y.to = Math.max(g.s * 0.42, to[1]) + my * 8;
      if (quiet) { x.x = x.to; y.x = y.to; } else { x.step(dt); y.step(dt); }
      ship.yaw = clamp(-22 + mxs.x * 16 + x.v * 0.04, -58, 13); ship.tilt = clamp(-x.v * 0.012, -9, 9) + (quiet ? 0 : Math.sin(t * 0.8) * 1.4); ship.speed = 1 + Math.abs(x.v) * 0.004;
      shipEl.style.transform = "translate3d(" + (x.x - g.s / 2).toFixed(1) + "px," + (y.x - g.s * 0.38 + (quiet ? 0 : Math.sin(t * 1.1) * 5)).toFixed(1) + "px,0)";
      if (ship.ready) { ship.draw(dt); shipEl.classList.add("on"); }
      ["back", "mid", "front"].forEach(function (k, i) { q(".land--" + k).style.transform = "translate3d(" + (-mxs.x * g.w * [0.004, 0.01, 0.022][i]).toFixed(1) + "px,0,0)"; });
      var s = clamp((F.h - 5) / 15, 0, 1), night = now === "night"; if (night) s = clamp(((F.h + 24 - 18) % 24) / 13, 0, 1);
      sun.style.transform = "translate3d(" + (mix(0.08, 0.9, s) * g.w).toFixed(1) + "px," + (g.h * (0.36 - 0.27 * Math.sin(Math.PI * s))).toFixed(1) + "px,0) rotate(" + (s * 80).toFixed(1) + "deg)";
      if (quiet && ship.ready) return false;
    });
    F.light(); setInterval(function () { if (inApp() && w.isConnected && !document.hidden) { F.light(); F.loop.wake(); } }, 60e3);
    new MutationObserver(function () { size = ""; F.light(); F.loop.wake(); }).observe(root, { attributes: true, attributeFilter: ["data-desk"] });
    window.addEventListener("resize", function () { F.loop.wake(); });
    drops.addEventListener("click", function (e) {
      var d = e.target.closest(".fl-drop"), n = d && page.querySelector('.day .slot[data-slot="' + d.getAttribute("data-slot") + '"] button.thumb');
      if (n) n.click(); else if (d) { var day = document.getElementById("day"); if (day) day.scrollIntoView({ behavior: calm() ? "auto" : "smooth" }); }
    });
    return w;
  }
  // today's slots, read from the page's own calendar below, hung on the arc at their hours
  var seen = null;
  function hang() {
    if (!F) return;
    var slots = Array.prototype.slice.call(page.querySelectorAll(".day .slot[data-slot]")), box = page.querySelector(".day .slots");
    if (box && seen !== box) { seen = box; new MutationObserver(hang).observe(box, { childList: true, subtree: true, attributes: true, attributeFilter: ["src"] }); }   // the covers arrive a little later
    var html = slots.map(function (s) {
      var img = s.querySelector(".thumb img"), when = s.querySelector(".slot-when"), b = s.querySelector(":scope > .badge"), hm = (when ? when.textContent : "").match(/(\d+):(\d+)\D+(\d+):(\d+)/), ampm = when && when.textContent.match(/[ap]m/gi);
      if (!hm) return "";
      var a = +hm[1] + hm[2] / 60, z = +hm[3] + hm[4] / 60;
      if (ampm && ampm.length === 2) { a = a % 12 + (/p/i.test(ampm[0]) ? 12 : 0); z = z % 12 + (/p/i.test(ampm[1]) ? 12 : 0); }
      var state = s.classList.contains("done") ? "done" : s.classList.contains("now") ? "now" : s.classList.contains("off") ? "off" : "later";
      var esc = function (t) { return t.replace(/[&<>"]/g, ""); };
      return '<button type="button" tabindex="-1" class="fl-drop ' + state + '" data-slot="' + esc(s.getAttribute("data-slot")) + '" data-h="' + ((a + z) / 2).toFixed(2) + '"><i></i><span class="fl-card">' + (img ? '<img alt="" ' + (img.dataset.thumb ? 'data-thumb="' + img.dataset.thumb : 'src="' + img.src).replace(/[<>]/g, "") + '">' : "") + "</span><b>" + esc(s.getAttribute("data-slot")) + "</b><small>" + esc(b ? b.textContent.trim() : "") + "</small></button>";
    }).join("");
    var sig = html.replace(/<img[^>]*>/g, "<img>");                       // the same pictures again are no reason to hang them again
    if (sig === F.sig) return;
    F.sig = sig; F.drops.innerHTML = html; F.seat();
    if (window.rxtThumbs) window.rxtThumbs(F.drops);                      // small copies of the covers, made by app.js
  }

  // ------------------------------------------------------------ Analytics: every post is a stack of coins
  // intel.js draws one dot per post; the dots stay (they carry the words and the click), and a stack grows up to each.
  function stacks() {
    var svg = page.querySelector("#ai-dots .chart-svg"); if (!svg || svg.querySelector(".stk")) return;
    var pts = Array.prototype.slice.call(svg.querySelectorAll("circle.pt")), lines = svg.querySelectorAll(".grid-line"); if (!pts.length || !lines.length) return;
    var num = function (n, a) { return +n.getAttribute(a); }, xs = pts.map(function (p) { return num(p, "cx"); }), base = num(lines[0], "y1") + 4, gap = 60;
    xs.slice().sort(function (a, b) { return a - b; }).forEach(function (x, i, l) { if (i && x - l[i - 1] > 3) gap = Math.min(gap, x - l[i - 1]); });
    var r = clamp(gap * 0.46, 6, 17), ry = r * 0.36, th = Math.max(3.4, r * 0.34), g = document.createElementNS(NS, "g"), out = "";
    g.setAttribute("class", "stks");
    pts.map(function (p, i) { return i; }).sort(function (a, b) { return num(pts[b], "cy") - num(pts[a], "cy"); }).reverse().forEach(function (i) {   // tall ones stand behind
      var x = clamp(xs[i], 46 + r, num(lines[0], "x2") - r), y = num(pts[i], "cy"), n = Math.max(1, Math.round((base - y) / th)), c = "";
      for (var k = 0; k <= n; k++) {
        var cy = base - k * th, dx = Math.sin(i * 7.3 + k * 2.1) * r * 0.05;
        c += '<path d="M' + (x - r + dx).toFixed(1) + " " + (cy - th).toFixed(1) + "v" + th.toFixed(1) + "a" + r.toFixed(1) + " " + ry.toFixed(1) + " 0 0 0 " + (2 * r).toFixed(1) + " 0v-" + th.toFixed(1) + 'z"/>';
        if (k === n) c += '<ellipse cx="' + (x + dx).toFixed(1) + '" cy="' + (cy - th).toFixed(1) + '" rx="' + r.toFixed(1) + '" ry="' + ry.toFixed(1) + '"/><ellipse class="in" cx="' + (x + dx).toFixed(1) + '" cy="' + (cy - th).toFixed(1) + '" rx="' + (r * 0.7).toFixed(1) + '" ry="' + (ry * 0.7).toFixed(1) + '"/>';
      }
      out += '<g class="stk ' + (pts[i].classList.contains("up") ? "up" : "down") + '" style="--i:' + i + '" data-i="' + i + '">' + c + "</g>";
    });
    g.innerHTML = '<defs><linearGradient id="ck-g"><stop offset="0" stop-color="#8a5a10"/><stop offset=".3" stop-color="#ffdf82"/><stop offset=".62" stop-color="#dc9d2a"/><stop offset="1" stop-color="#7d4d0c"/></linearGradient><linearGradient id="ck-s"><stop offset="0" stop-color="#55655c"/><stop offset=".3" stop-color="#dfe8e1"/><stop offset=".62" stop-color="#98a89e"/><stop offset="1" stop-color="#4b5a52"/></linearGradient></defs>' + out;
    svg.insertBefore(g, pts[0]); svg.classList.add("has-stacks");
    pts.forEach(function (p, i) {
      var s = g.querySelector('[data-i="' + i + '"]');
      p.setAttribute("cx", clamp(xs[i], 46 + r, num(lines[0], "x2") - r)); p.setAttribute("cy", num(p, "cy") - th / 2); p.setAttribute("r", Math.max(r, 11));
      p.addEventListener("pointerenter", function () { s.classList.add("on"); }); p.addEventListener("pointerleave", function () { s.classList.remove("on"); });
    });
  }
  new MutationObserver(function (l) { if (routeNow() === "analytics" && l.some(function (m) { return m.addedNodes.length && !(m.target.closest && m.target.closest("svg")); })) stacks(); }).observe(page, { childList: true, subtree: true });

  // ------------------------------------------------------------ small things
  // "2 of 3" as lamps: little capsules, the done ones lit
  function lamps() {
    Array.prototype.forEach.call(page.querySelectorAll(".tile .value .of"), function (of) {
      var m = /of\s+(\d+)/i.exec(of.textContent), v = of.parentElement, n = parseInt(v.getAttribute("data-count") || v.textContent, 10);
      if (!m || m[1] > 6 || isNaN(n) || v.parentElement.querySelector(".lamps")) return;
      var r = el("div", "lamps"); for (var i = 0; i < +m[1]; i++) r.appendChild(el("i", i < n ? "on" : "")); v.insertAdjacentElement("afterend", r);
    });
  }
  // pointing at a tab shows its island
  var nav = document.getElementById("site-nav"), peek = null, peekT = 0;
  if (nav && fine.matches) {
    nav.addEventListener("pointerover", function (e) {
      var a = e.target.closest && e.target.closest("a[data-page]"); if (!a || !inApp()) return;
      var name = a.getAttribute("data-page");
      clearTimeout(peekT);
      if (!ISLE[name] || a.classList.contains("active")) { if (peek) peek.classList.remove("on"); return; }
      peekT = setTimeout(function () {
        if (!peek) { peek = el("div", "tab-peek", "<img alt='' width='150' height='150'>"); body.appendChild(peek); }
        var b = a.getBoundingClientRect(), i = peek.firstChild;
        if (i.getAttribute("src") !== src(name)) i.src = src(name);
        peek.style.left = clamp(b.left + b.width / 2, 90, window.innerWidth - 90) + "px"; peek.style.top = b.bottom + "px"; peek.classList.add("on");
      }, 110);
    });
    nav.addEventListener("pointerleave", function () { clearTimeout(peekT); if (peek) peek.classList.remove("on"); });
    window.addEventListener("hashchange", function () { clearTimeout(peekT); if (peek) peek.classList.remove("on"); });
  }
  // the bars between pages carry the island of the page you are going to
  window.rxtIsle = function (name) { return ISLE[name] ? src(name) : ""; };
  // the More sheet on phones: every page with its island
  Array.prototype.forEach.call(document.querySelectorAll(".more-links a[data-page]"), function (a) {
    var n = a.getAttribute("data-page"); if (ISLE[n]) a.insertBefore(el("img", "more-isle"), a.firstChild);
  });
  var more = document.getElementById("tab-more");
  if (more) more.addEventListener("click", function () { Array.prototype.forEach.call(document.querySelectorAll(".more-isle"), function (i) { if (!i.src) { i.alt = ""; i.src = src(i.parentElement.getAttribute("data-page")); } }); });

  document.addEventListener("rxt:page", dress);
  window.addEventListener("hashchange", function () { if (inApp()) body.setAttribute("data-route", routeNow()); });
  var was = inApp();
  new MutationObserver(function () { if (inApp() !== was) { was = inApp(); dress(); } }).observe(body, { attributes: true, attributeFilter: ["class"] });
  dress();
})();
