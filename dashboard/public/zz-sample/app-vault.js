/* app-vault.js: the signed-in pages' round 7 look, "the night desk" (desk.css). Decoration only: nothing here
   changes what any button, link, form or page does; everything it adds is aria-hidden and can't be clicked, and if
   this file fails the dashboard works exactly as before. People who ask for less motion get the still versions.
   - the world: three soft colour orbs that lean toward the mouse (SKYLRK)
   - the header: a live IST clock beside the logo; tabs scramble their letters when you point at them
   - the shutter: Lando's bars sweep across with the next page's name when you change page
   - chapter titles: a giant outlined page name sliding behind, a caution-tape ticker of the page's own numbers,
     a turning seal, a hello on the Overview, and "declassified" bar reveals on section headings (the big
     title's magnetic letters are in magnet.js)
   - play: a cursor ring, magnetic buttons, a lamp that lights the card under the mouse, tilting prints,
     coins that pop out of a pressed button, and a coin shower when you type "rxt"
   - the closing card: a gold footer with a sliding marquee and the RXT signature writing itself */
(function () {
  "use strict";
  var body = document.body;
  var root = document.documentElement;
  var page = document.getElementById("page");
  if (!page) return;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  var wide = window.matchMedia("(min-width: 901px)");
  var still = function () { return reduce.matches; };
  var inApp = function () { return body.classList.contains("app"); };
  var hasIO = "IntersectionObserver" in window;
  var playOn = function () { return inApp() && fine.matches && !still(); };
  function el(tag, cls, html) {
    var e = document.createElement(tag);
    e.className = cls;
    e.setAttribute("aria-hidden", "true");
    if (html) e.innerHTML = html;
    return e;
  }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function navLabel(a) {
    var t = "";
    for (var c = a.firstChild; c; c = c.nextSibling) if (c.nodeType === 3) t += c.textContent;
    return clean(t);
  }
  function routeOf(hash) { return (hash.replace(/^#\/?/, "").split(/[/?]/)[0]) || "overview"; }
  function linkFor(name) { return document.querySelector('#site-nav a[data-page="' + name + '"]'); }

  // ------------------------------------------------------------ 1. the world
  // Three soft lights on a canvas about 100 pixels wide, stretched over the whole screen. They drift slowly, so 11
  // drawings a second look the same as 60; while they lean toward the mouse they are drawn every frame.
  var orbs = el("div", "orbs", "");
  var sky = document.createElement("canvas"), ink = sky.getContext("2d", { alpha: false });
  orbs.appendChild(sky);
  body.insertBefore(orbs, body.firstChild);
  var ox = 0, oy = 0, otx = 0, oty = 0, orbRun = false, skyLook = null, skyT = 0;
  // left/right and top/bottom in vmax (or % of the screen), size in vmax, how far it leans, seconds per drift
  var ORBS = [
    { x: function (w, m) { return -18 * m; }, y: function (h, m) { return -30 * m; }, size: 70, phone: 110, lean: 1, secs: 24, color: "61, 187, 132", a: 0.3 },
    { x: function (w, m, s) { return w + 26 * m - s; }, y: function (h, m, s) { return h + 34 * m - s; }, size: 70, phone: 110, lean: -0.7, secs: 31, back: true, color: "242, 201, 76", a: 0.18 },
    { x: function (w) { return 0.34 * w; }, y: function (h) { return 0.18 * h; }, size: 54, lean: 1.6, secs: 19, hue: true, a: 0.5 }
  ];
  function look() {
    var cs = getComputedStyle(body), hue = /rgba?\(([^)]+)\)/.exec(cs.getPropertyValue("--hue")), h = hue ? hue[1].split(",") : ["61", "187", "132", "0.5"];
    skyLook = { world: cs.getPropertyValue("--world").trim() || "#0e110f", orb: Number(getComputedStyle(orbs).getPropertyValue("--orb")) || 0.55, hue: h.slice(0, 3).join(","), hueA: Number(h[3] === undefined ? 1 : h[3]) };
  }
  function paintSky() {
    if (!ink || !inApp()) return;
    if (!skyLook) look();
    var w = window.innerWidth, h = window.innerHeight, m = Math.max(w, h) / 100, k = 1 / 12;
    var cw = Math.max(24, Math.round(w * k)), ch = Math.max(24, Math.round(h * k));
    if (sky.width !== cw || sky.height !== ch) { sky.width = cw; sky.height = ch; }
    ink.setTransform(1, 0, 0, 1, 0, 0);
    ink.globalAlpha = 1;
    ink.fillStyle = skyLook.world;
    ink.fillRect(0, 0, cw, ch);
    ink.setTransform(cw / w, 0, 0, ch / h, 0, 0);
    var now = Date.now() / 1000, calm = still();
    ORBS.forEach(function (o) {
      var s = (!wide.matches && o.phone ? o.phone : o.size) * m, p = (now / o.secs) % 2, f = p > 1 ? 2 - p : p;
      if (o.back) f = 1 - f;
      f = (1 - Math.cos(Math.PI * f)) / 2;   // eases in and out
      var scale = calm ? 1 : 0.94 + 0.14 * f, dx = calm ? 0 : (-0.04 + 0.09 * f) * s, dy = calm ? 0 : (0.03 - 0.07 * f) * s;
      var cx = o.x(w, m, s) + s / 2 + ox * o.lean + dx, cy = o.y(h, m, s) + s / 2 + oy * o.lean + dy, r = s / 2 * scale;
      var color = o.hue ? skyLook.hue : o.color, g = ink.createRadialGradient(cx, cy, 0, cx, cy, r);
      g.addColorStop(0, "rgba(" + color + "," + (o.hue ? skyLook.hueA * o.a : o.a) * skyLook.orb + ")");
      g.addColorStop(1, "rgba(" + color + ",0)");
      ink.fillStyle = g;
      ink.fillRect(0, 0, w, h);
    });
  }
  function drift() {
    clearTimeout(skyT);
    if (!inApp()) return;
    if (!document.hidden && !orbRun) paintSky();
    if (!still()) skyT = setTimeout(drift, 90);
  }
  function orbFrame() {
    ox += (otx - ox) * 0.04; oy += (oty - oy) * 0.04;
    paintSky();
    if (Math.abs(otx - ox) + Math.abs(oty - oy) > 0.4) requestAnimationFrame(orbFrame); else orbRun = false;
  }
  new MutationObserver(function () { skyLook = null; paintSky(); }).observe(body, { attributes: true, attributeFilter: ["data-route"] });
  new MutationObserver(function () { skyLook = null; paintSky(); }).observe(root, { attributes: true, attributeFilter: ["data-desk"] });
  window.addEventListener("resize", function () { paintSky(); });
  if (reduce.addEventListener) reduce.addEventListener("change", drift);
  drift();

  // ------------------------------------------------------------ 2. the rail: clock and scrambling links
  var header = document.querySelector(".header");
  var logo = header && header.querySelector(".logo");
  var clock = null;
  if (logo) {
    clock = el("div", "rail-clock",
      '<b class="rc-time"><span class="rc-d"></span><span class="rc-d"></span><span class="rc-c">:</span><span class="rc-d"></span><span class="rc-d"></span><span class="rc-s"></span></b>' +
      '<span class="rc-sub"><span class="rc-day"></span><b>Desk open</b></span>');
    logo.insertAdjacentElement("afterend", clock);
  }
  var digits = clock ? clock.querySelectorAll(".rc-d") : [];
  var secs = clock ? clock.querySelector(".rc-s") : null;
  var day = clock ? clock.querySelector(".rc-day") : null;
  var fmt = null;
  try { fmt = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit", weekday: "short", day: "numeric", month: "short", hour12: false }); } catch (e) { fmt = null; }
  function tick() {
    if (!clock || !inApp() || document.hidden || !wide.matches) return;
    var parts = {};
    if (fmt) fmt.formatToParts(new Date()).forEach(function (p) { parts[p.type] = p.value; });
    else { var d = new Date(); parts = { hour: ("0" + d.getHours()).slice(-2), minute: ("0" + d.getMinutes()).slice(-2), second: ("0" + d.getSeconds()).slice(-2), weekday: "", day: d.getDate(), month: "" }; }
    var hm = (parts.hour + parts.minute).replace(/\D/g, "");
    for (var i = 0; i < 4 && i < digits.length; i++) {
      var ch = hm.charAt(i);
      if (digits[i].textContent !== ch) {
        digits[i].textContent = ch;
        if (!still()) { digits[i].classList.remove("flip"); void digits[i].offsetWidth; digits[i].classList.add("flip"); }
      }
    }
    if (secs) secs.textContent = parts.second;
    if (day) day.textContent = "IST · " + [parts.weekday, parts.day, parts.month].join(" ").trim();
  }
  tick();
  setInterval(tick, 1000);

  var GLYPHS = "RXT₹$%#@*+=/<>01";
  function scramble(a) {
    if (a.classList.contains("active") || a._scr || still() || !wide.matches) return;
    var node = null;
    for (var c = a.firstChild; c; c = c.nextSibling) if (c.nodeType === 3 && c.textContent.trim()) { node = c; break; }
    if (!node) return;
    var text = node.textContent, frame = 0, total = 14;
    a._scr = true;
    (function step() {
      var out = "";
      for (var i = 0; i < text.length; i++) {
        var ch = text.charAt(i);
        out += (ch === " " || i < (frame / total) * text.length) ? ch : GLYPHS.charAt((Math.random() * GLYPHS.length) | 0);
      }
      node.textContent = out;
      if (++frame <= total) requestAnimationFrame(step);
      else { node.textContent = text; a._scr = false; }
    })();
  }
  Array.prototype.forEach.call(document.querySelectorAll("#site-nav a"), function (a) {
    a.addEventListener("mouseenter", function () { scramble(a); });
  });

  // ------------------------------------------------------------ 2b. optional light mode (cream paper)
  // A round switch in the header turns the desk light or dark. The choice is kept in this browser only
  // (localStorage "rxt-desk-theme"); loader.js applies it before the page paints. Nothing is sent anywhere.
  var THEME_KEY = "rxt-desk-theme";
  var headEnd = header && header.querySelector(".header-end");
  if (headEnd) {
    var modeBtn = document.createElement("button");
    modeBtn.type = "button";
    modeBtn.className = "desk-mode app-only";
    modeBtn.innerHTML = '<i aria-hidden="true"></i><span class="sr-only"></span>';
    var meBox = headEnd.querySelector("#me");
    headEnd.insertBefore(modeBtn, meBox || headEnd.firstChild);
    var isLight = function () { return root.getAttribute("data-desk") === "light"; };
    var labelMode = function () {
      var text = isLight() ? "Switch to dark mode" : "Switch to light mode";
      modeBtn.setAttribute("aria-label", text);
      modeBtn.title = text;
      modeBtn.setAttribute("aria-pressed", isLight() ? "true" : "false");
      modeBtn.lastChild.textContent = text;
    };
    labelMode();
    modeBtn.addEventListener("click", function () {
      var light = !isLight();
      root.classList.add("desk-switching");
      if (light) root.setAttribute("data-desk", "light"); else root.removeAttribute("data-desk");
      try { window.localStorage.setItem(THEME_KEY, light ? "light" : "dark"); } catch (e) {}
      labelMode();
      clearTimeout(modeBtn._t);
      modeBtn._t = setTimeout(function () { root.classList.remove("desk-switching"); }, 600);
    });
    window.rxtFlipMode = function () { modeBtn.click(); };   // the search box offers it too
  }

  // ------------------------------------------------------------ 3. the shutter
  var shutter = el("div", "shutter", "");
  var bars = "";
  for (var s = 0; s < 7; s++) bars += '<i style="--n:' + s + '"></i>';
  shutter.innerHTML = bars + "<b></b>";
  body.appendChild(shutter);
  var shutWord = shutter.querySelector("b");
  var lastRoute = routeOf(location.hash);
  window.addEventListener("hashchange", function () {
    var next = routeOf(location.hash);
    if (!inApp() || still() || next === lastRoute) { lastRoute = next; return; }
    lastRoute = next;
    var a = linkFor(next);
    shutWord.textContent = a ? navLabel(a) : "";
    shutter.classList.remove("go");
    void shutter.offsetWidth;
    shutter.classList.add("go");
    clearTimeout(shutter._t);
    shutter._t = setTimeout(function () { shutter.classList.remove("go"); }, 1100);
  });

  // on narrower laptops the row of tabs scrolls sideways: keep the current tab in view
  var tabRow = document.getElementById("site-nav");
  function showActiveTab() {
    if (!tabRow || tabRow.scrollWidth <= tabRow.clientWidth + 1) return;
    var a = tabRow.querySelector("a.active");
    if (!a) return;
    var left = a.offsetLeft - (tabRow.clientWidth - a.offsetWidth) / 2;
    tabRow.scrollTo({ left: Math.max(0, left), behavior: still() ? "auto" : "smooth" });
  }
  window.addEventListener("hashchange", function () { setTimeout(showActiveTab, 60); });
  window.addEventListener("load", showActiveTab);

  // ------------------------------------------------------------ 4. chapter titles
  function splitWords(host) {
    var walker = document.createTreeWalker(host, NodeFilter.SHOW_TEXT, null);
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    var n = 0;
    nodes.forEach(function (node) {
      if (!node.textContent.trim()) return;
      var frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
        var w = document.createElement("span");
        w.className = "bw";
        w.style.setProperty("--i", String(n++));
        w.textContent = part;
        frag.appendChild(w);
      });
      node.parentNode.replaceChild(frag, node);
    });
  }
  function wipe(e) {
    requestAnimationFrame(function () { e.classList.add("wbars-in"); });
    setTimeout(function () { e.classList.add("wbars-in"); }, 400);
  }
  var cardIO = hasIO ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) { wipe(e.target); cardIO.unobserve(e.target); } });
  }, { rootMargin: "0px 0px -6% 0px", threshold: 0.4 }) : null;
  function declassify() {
    if (!inApp() || still() || !/\b(enter|below)\b/.test(page.className)) return;
    var unseen = page.classList.contains("enter") ? -1e6 : window.innerHeight;
    // the big page title has magnetic type now (magnet.js); the bar wipe stays on the section headings
    if (!cardIO) return;
    Array.prototype.forEach.call(page.querySelectorAll(".card-head > h2"), function (h) {
      if (h.classList.contains("wbars") || (unseen > 0 && h.getBoundingClientRect().top < unseen)) return;
      for (var c = h.firstChild; c; c = c.nextSibling) if (c.nodeType !== 3) return;   // plain headings only
      var text = h.textContent;
      if (!text.trim()) return;
      var wrap = document.createElement("span");
      wrap.className = "bwrap";
      wrap.textContent = text;
      h.textContent = "";
      h.appendChild(wrap);
      splitWords(wrap);
      h.classList.add("wbars");
      cardIO.observe(h);
    });
  }

  var PHRASES = {
    overview: ["Three posts a day", "Morning · Midday · Evening", "Every post measured after 3 days", "You approve, the bot posts"],
    "new": ["Pick a slot", "Pick a format", "Claude makes it", "You give the final yes"],
    queue: ["Your own Reels", "Your own photos", "Your own carousels", "Posted on the day you pick"],
    slots: ["Morning", "Midday", "Evening", "At least 150 minutes apart"],
    genres: ["Every genre is a prompt", "A brand-new Reel every time", "Story, not look"],
    music: ["Your tracks", "The strongest part", "Softly under the voice"],
    styles: ["How a Reel looks", "Blender", "Web 3D", "One default, many looks"],
    posts: ["Every slide", "Every caption", "Every number"],
    analytics: ["Shares ×5", "Saves ×3", "Comments ×2", "Reach ×1", "Likes ×1"],
    learning: ["Leaning in", "Easing off", "Testing next"],
    trends: ["Formats working now", "Read from Instagram", "Tried in small doses"],
    runs: ["Content calendar", "Health check", "Every step on GitHub"],
    alerts: ["Flagged by the bot", "Fixed by the team"],
    reports: ["The Monday recap", "What is working", "What to try next"],
    audit: ["Who did what", "And when", "Every action logged by name"]
  };
  function currentName() {
    var a = document.querySelector("#site-nav a.active[data-page]");
    return a ? a.getAttribute("data-page") : routeOf(location.hash);
  }
  function tickerItems(name) {
    // the page's own numbers when it shows them (read from the page, never fetched), else its phrases
    var items = [];
    Array.prototype.forEach.call(page.querySelectorAll(".tiles > .tile"), function (t) {
      if (items.length >= 7) return;
      var l = t.querySelector(".label"), v = t.querySelector(".value");
      var lt = l && clean(l.textContent), vt = v && clean(v.textContent);
      if (lt && vt && vt.length <= 24 && !/^[\u2014\u2013-]+$/.test(vt)) items.push('<span class="tk-l">' + esc(lt) + '</span><span class="tk-v">' + esc(vt) + "</span>");
    });
    if (items.length < 2) items = (PHRASES[name] || PHRASES.overview).map(function (x) { return '<span class="tk-v">' + esc(x) + "</span>"; });
    return items;
  }
  var settled = typeof WeakSet === "function" ? new WeakSet() : { has: function () { return true; }, add: function () {} };
  var SEAL = "RXT FINANCIAL HEALTH CLINIC · MARKETING DESK · ";
  function hello() {
    var h = new Date().getHours();
    var part = h < 5 ? "Burning the midnight oil" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
    var n = document.querySelector(".me .name");
    var first = n ? clean(n.textContent).split(/[\s@.]/)[0] : "";
    return part + (first ? ", " + first : "");
  }
  function dressHead() {
    if (!inApp()) return;
    var head = page.querySelector(":scope > .page-head");
    if (!head) return;
    var name = currentName();
    if (!head.querySelector(":scope > .ph-marquee")) {
      var a = linkFor(name);
      var label = esc(a ? navLabel(a) : name);
      var row = "";
      for (var i = 0; i < 6; i++) row += label + " ✦ ";
      head.appendChild(el("div", "ph-marquee", "<span>" + row + row + "</span>"));
    }
    var items = tickerItems(name), key = items.join("|");
    var tk = head.querySelector(":scope > .ph-ticker");
    if (!tk || tk.getAttribute("data-key") !== key) {
      if (tk) tk.remove();
      tk = el("div", "ph-ticker", "");
      tk.setAttribute("data-key", key);
      var run = '<span class="tk-item">' + items.join('</span><i class="tk-dot">✦</i><span class="tk-item">') + '</span><i class="tk-dot">✦</i>';
      var line = run;
      while (line.length < 1800) line += run;
      tk.innerHTML = '<div class="tk-track"><div class="tk-half">' + line + '</div><div class="tk-half">' + line + "</div></div>";
      tk.firstChild.style.animationDelay = "-" + ((Date.now() / 1000) % 55).toFixed(2) + "s";   // never jumps on refresh
      head.appendChild(tk);
    }
    if (!settled.has(head)) { settled.add(head); setTimeout(dressHead, 1900); }   // numbers count up first
    if (name !== "overview" && !head.querySelector(":scope > .ph-seal")) {
      head.appendChild(el("span", "ph-seal",
        '<svg viewBox="0 0 120 120"><defs><path id="ph-seal-path" d="M60 60 m-46 0 a46 46 0 1 1 92 0 a46 46 0 1 1 -92 0"/></defs>' +
        '<text><textPath href="#ph-seal-path" textLength="288">' + SEAL + "</textPath></text></svg><b>Rx</b>"));
    }
    var first = head.querySelector(":scope > div:first-child");
    if (name === "overview" && first && !first.querySelector(".ph-hello")) {
      first.insertBefore(el("span", "ph-hello", '<i>✦</i> ' + esc(hello())), first.firstChild);
    }
  }

  // ------------------------------------------------------------ 5. play
  var ring = null, rx = -100, ry = -100, rtx = -100, rty = -100, ringRun = false;
  if (fine.matches) { ring = el("div", "cursor-ring", "<span>Open</span>"); body.appendChild(ring); }
  function ringFrame() {
    rx += (rtx - rx) * 0.24; ry += (rty - ry) * 0.24;
    ring.style.transform = "translate3d(" + rx.toFixed(1) + "px," + ry.toFixed(1) + "px,0)";
    if (Math.abs(rtx - rx) + Math.abs(rty - ry) > 0.3) requestAnimationFrame(ringFrame); else ringRun = false;
  }
  var magnet = null, lit = null, tilt = null;
  function untilt() { if (tilt) { tilt.style.removeProperty("--rx"); tilt.style.removeProperty("--ry"); tilt.classList.remove("tilting"); tilt = null; } }
  function letGo() { if (magnet) { magnet.style.translate = ""; magnet = null; } untilt(); if (lit) { lit.classList.remove("lamp"); lit = null; } }
  // mouse moves are handled once per frame at most, not for every event
  var moved = null;
  document.addEventListener("pointermove", function (e) {
    if (!moved) requestAnimationFrame(function () { var ev = moved; moved = null; onMove(ev); });
    moved = e;
  }, { passive: true });
  function onMove(e) {
    if (e.pointerType !== "mouse" || !playOn()) { if (ring) ring.classList.remove("on"); return; }
    var t = e.target instanceof Element ? e.target : null;
    // the world leans toward the mouse
    otx = (e.clientX / window.innerWidth - 0.5) * 60; oty = (e.clientY / window.innerHeight - 0.5) * 50;
    if (!orbRun) { orbRun = true; requestAnimationFrame(orbFrame); }
    // the ring trails the mouse and grows over anything you can press
    if (ring) {
      rtx = e.clientX; rty = e.clientY;
      if (!ring.classList.contains("on")) { rx = rtx; ry = rty; ring.classList.add("on"); }
      var typing = t && t.closest("input[type=text], input[type=number], input[type=date], textarea, select, [contenteditable]");
      var post = t && t.closest("#page .post-card");
      var press = t && t.closest("a, button, label, .choice, summary, [role=button]");
      ring.classList.toggle("is-hidden", !!typing);
      ring.classList.toggle("is-post", !!post);
      ring.classList.toggle("is-mag", !!(t && t.closest("#page .page-head h1.mag")));
      ring.classList.toggle("is-press", !!press && !post);
      if (!ringRun) { ringRun = true; requestAnimationFrame(ringFrame); }
    }
    // buttons lean toward the mouse
    var b = t && t.closest("#page .btn:not(:disabled)");
    if (b !== magnet) { if (magnet) magnet.style.translate = ""; magnet = b; }
    if (b) {
      var r = b.getBoundingClientRect();
      b.style.translate = ((e.clientX - r.left - r.width / 2) * 0.2).toFixed(1) + "px " + ((e.clientY - r.top - r.height / 2) * 0.32).toFixed(1) + "px";
    }
    // a lamp lights the card under the mouse, rim and all
    var c = t && t.closest("#page .card");
    if (c !== lit) { if (lit) lit.classList.remove("lamp"); lit = c; if (c) c.classList.add("lamp"); }
    // post prints tilt a little toward the mouse
    var p = t && t.closest("#page .post-card");
    if (p !== tilt) { untilt(); tilt = p; }
    if (p) {
      var pr = p.getBoundingClientRect();
      var px = (e.clientX - pr.left) / pr.width - 0.5, py = (e.clientY - pr.top) / pr.height - 0.5;
      var k = 0.6;
      p.classList.add("tilting");
      p.style.setProperty("--rx", (-py * 10 * k).toFixed(2) + "deg");
      p.style.setProperty("--ry", (px * 12 * k).toFixed(2) + "deg");
      p.style.setProperty("--gx", ((px + 0.5) * 100).toFixed(0) + "%");
      p.style.setProperty("--gy", ((py + 0.5) * 100).toFixed(0) + "%");
    }
  }
  root.addEventListener("mouseleave", function () { letGo(); if (ring) ring.classList.remove("on"); });
  document.addEventListener("pointerdown", function () { if (ring) ring.classList.add("down"); }, { passive: true });
  window.addEventListener("pointerup", function () { if (ring) ring.classList.remove("down"); }, { passive: true });
  window.addEventListener("hashchange", function () { letGo(); if (ring) ring.classList.remove("is-post", "is-press", "is-hidden", "is-mag"); });

  // coins: a small pop from a pressed gold button, a shower for the "rxt" easter egg
  function coin(x, y, dx, dy, big, ms) {
    if (typeof Element.prototype.animate !== "function") return;
    var c = el("span", "coin-fx" + (big ? " big" : ""), "₹");
    body.appendChild(c);
    var spin = (Math.random() * 720 - 360) | 0;
    var a = c.animate([
      { transform: "translate(" + x + "px," + y + "px) rotate(0deg) scale(0.6)", opacity: 1 },
      { transform: "translate(" + (x + dx * 0.55) + "px," + (y + dy) + "px) rotate(" + spin / 2 + "deg) scale(1)", opacity: 1, offset: 0.4 },
      { transform: "translate(" + (x + dx) + "px," + (y + dy + 260) + "px) rotate(" + spin + "deg) scale(0.9)", opacity: 0 }
    ], { duration: ms, easing: "cubic-bezier(0.3, 0.6, 0.5, 1)" });
    a.onfinish = function () { c.remove(); };
  }
  document.addEventListener("click", function (e) {
    if (!inApp() || still() || !(e.target instanceof Element)) return;
    var b = e.target.closest("#page .btn:not(.btn-ghost):not(.btn-danger):not(:disabled)");
    if (!b) return;
    var x = e.clientX || (b.getBoundingClientRect().left + b.offsetWidth / 2);
    var y = e.clientY || (b.getBoundingClientRect().top + b.offsetHeight / 2);
    for (var i = 0; i < 7; i++) coin(x, y, (Math.random() - 0.5) * 220, -60 - Math.random() * 120, false, 900 + Math.random() * 400);
  }, true);
  var typed = "";
  document.addEventListener("keydown", function (e) {
    if (!inApp() || still() || e.ctrlKey || e.metaKey || e.altKey) return;
    var t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    typed = (typed + (e.key || "").toLowerCase()).slice(-3);
    if (typed !== "rxt") return;
    typed = "";
    for (var i = 0; i < 36; i++) {
      (function (i) {
        setTimeout(function () { coin(Math.random() * window.innerWidth, -40, (Math.random() - 0.5) * 120, window.innerHeight * (0.55 + Math.random() * 0.4), true, 1700 + Math.random() * 1100); }, i * 45);
      })(i);
    }
    var st = el("span", "stamp-fx", "Rx");
    body.appendChild(st);
    setTimeout(function () { st.remove(); }, 2500);
  });

  // ------------------------------------------------------------ 6. scrolling: progress, and the seal spins faster
  var ticking = false, stopT = 0;
  function progress() {
    ticking = false;
    var max = Math.max(1, root.scrollHeight - window.innerHeight);
    // set on the header, which draws the line: on the whole page it made the browser restyle everything on every scroll
    if (header) header.style.setProperty("--sp", inApp() ? Math.min(1, Math.max(0, window.scrollY / max)).toFixed(4) : "0");
  }
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(progress); }
    if (!root.classList.contains("is-scrolling")) root.classList.add("is-scrolling");
    clearTimeout(stopT);
    stopT = setTimeout(function () { root.classList.remove("is-scrolling"); }, 180);
  }, { passive: true });
  window.addEventListener("resize", progress);

  // ------------------------------------------------------------ 7. the closing card
  var foot = el("footer", "app-foot app-only", "");
  var phrase = "<span>Plan it</span><b>✦</b><span>Make it</span><b>✦</b><span>Approve it</span><b>✦</b><span>Learn from it</span><b>✦</b>";
  foot.innerHTML = '<div class="app-foot-card"><div class="app-foot-band"><div class="app-foot-track">' + phrase + phrase + phrase + phrase + "</div></div>" +
    '<span class="app-foot-sign">RXT</span><div class="app-foot-line"><span><b>RXT</b> Financial Health Clinic</span><span>Three posts a day, every day</span><span>Every action logged by name</span></div></div>';
  page.insertAdjacentElement("afterend", foot);
  if (hasIO) {
    new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { foot.classList.toggle("in", e.isIntersecting); if (e.isIntersecting) foot.classList.add("seen"); });
    }, { threshold: 0.2 }).observe(foot);
  } else foot.classList.add("in", "seen");

  // ------------------------------------------------------------ wiring
  function dress() { dressHead(); declassify(); progress(); tick(); }
  document.addEventListener("rxt:page", dress);
  var wasApp = inApp();
  new MutationObserver(function () { if (inApp() !== wasApp) { wasApp = inApp(); drift(); dress(); } }).observe(body, { attributes: true, attributeFilter: ["class"] });
  dress();
})();
