/* app-lando.js: the landing page's round 5 look (after landonorris.com and skylrk.com), carried into the
   signed-in pages. Decoration only: nothing here changes what any button, link, form or page does, nothing it
   adds can be clicked, and if this file fails the dashboard works exactly as before.
   - page change: a gold rule draws itself under the header, like the loader's ring
   - "declassified" titles: the masthead title, then each card heading as it arrives, is revealed by solid
     bars per word that wipe away (gold on ink, green on paper), only when a page is opened, never on the
     30-second refresh
   - the aura: a soft green-and-gold glow in each masthead that breathes and leans toward the mouse
   - the closing card: every page ends on a rounded ink card with a tab on top, a slow marquee and the
     RXT signature writing itself (Lando's footer)
   People who ask for less motion get the still versions: no rule, no bars, a glow that stays put. */
(function () {
  "use strict";
  var body = document.body;
  var page = document.getElementById("page");
  if (!page) return;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  var still = function () { return reduce.matches; };
  var inApp = function () { return body.classList.contains("app"); };
  var hasIO = "IntersectionObserver" in window;

  // ------------------------------------------------------------ 1. the gold rule on page change
  var header = document.querySelector(".header");
  var rule = null;
  if (header) {
    rule = document.createElement("span");
    rule.className = "route-rule";
    rule.setAttribute("aria-hidden", "true");
    header.appendChild(rule);
  }
  function drawRule() {
    if (!rule || !inApp() || still()) return;
    rule.classList.remove("go");
    void rule.offsetWidth;
    rule.classList.add("go");
  }
  window.addEventListener("hashchange", drawRule);

  // ------------------------------------------------------------ 2. declassified titles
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
        var s = document.createElement("span");
        s.className = "bw";
        s.style.setProperty("--i", String(n++));
        s.textContent = part;
        frag.appendChild(s);
      });
      node.parentNode.replaceChild(frag, node);
    });
  }
  // run the wipe; a timer makes sure the words always come back even if a frame is missed
  function wipe(el) {
    requestAnimationFrame(function () { el.classList.add("wbars-in"); });
    setTimeout(function () { el.classList.add("wbars-in"); }, 400);
  }
  var cardIO = hasIO ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { wipe(e.target); cardIO.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -6% 0px", threshold: 0.4 }) : null;

  function declassify() {
    if (!inApp() || still() || !page.classList.contains("enter")) return;
    var h1 = page.querySelector(":scope > .page-head h1");
    if (h1 && !h1.classList.contains("wbars")) {
      splitWords(h1);
      h1.classList.add("wbars");
      wipe(h1);
    }
    if (!cardIO) return;
    Array.prototype.forEach.call(page.querySelectorAll(".card-head > h2"), function (h) {
      if (h.classList.contains("wbars")) return;
      // only plain headings: a heading with a badge, link or count inside keeps its own layout
      for (var c = h.firstChild; c; c = c.nextSibling) if (c.nodeType !== 3) return;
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

  // ------------------------------------------------------------ 3. the aura in each masthead
  function aura() {
    if (!inApp()) return;
    var head = page.querySelector(":scope > .page-head");
    if (head && !head.querySelector(":scope > .ph-aura")) {
      var a = document.createElement("span");
      a.className = "ph-aura";
      a.setAttribute("aria-hidden", "true");
      a.innerHTML = "<i></i>";
      head.insertBefore(a, head.firstChild ? head.firstChild.nextSibling : null);
    }
  }
  var mx = 0, my = 0, tx = 0, ty = 0, auraRun = false;
  function auraFrame() {
    mx += (tx - mx) * 0.07; my += (ty - my) * 0.07;
    var a = page.querySelector(":scope > .page-head > .ph-aura");
    if (a) { a.style.setProperty("--ax", mx.toFixed(1) + "px"); a.style.setProperty("--ay", my.toFixed(1) + "px"); }
    if (Math.abs(tx - mx) + Math.abs(ty - my) > 0.5 && a) requestAnimationFrame(auraFrame);
    else auraRun = false;
  }
  document.addEventListener("pointermove", function (e) {
    if (e.pointerType !== "mouse" || !fine.matches || still() || !inApp()) return;
    var head = page.querySelector(":scope > .page-head");
    if (!head) return;
    var b = head.getBoundingClientRect();
    if (e.clientY > b.bottom + 40) return;   // only while the mouse is near the masthead
    tx = (e.clientX / window.innerWidth - 0.5) * 160;
    ty = ((e.clientY - b.top) / Math.max(1, b.height) - 0.5) * 70;
    if (!auraRun) { auraRun = true; requestAnimationFrame(auraFrame); }
  }, { passive: true });

  // ------------------------------------------------------------ 4. the closing card
  var foot = document.createElement("footer");
  foot.className = "app-foot app-only";
  foot.setAttribute("aria-hidden", "true");
  var phrase = "<span>Plan it</span><b>·</b><span>Make it</span><b>·</b><span>Approve it</span><b>·</b><span>Learn from it</span><b>·</b>";
  foot.innerHTML =
    '<div class="app-foot-card">' +
      '<div class="app-foot-band"><div class="app-foot-track">' + phrase + phrase + phrase + phrase + "</div></div>" +
      '<span class="app-foot-sign">RXT</span>' +
      '<div class="app-foot-line"><span><b>RXT</b> Financial Health Clinic</span><span>Three posts a day, every day</span><span>Every action logged by name</span></div>' +
    "</div>";
  page.insertAdjacentElement("afterend", foot);
  if (hasIO) {
    new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { foot.classList.toggle("in", e.isIntersecting); if (e.isIntersecting) foot.classList.add("seen"); });
    }, { threshold: 0.2 }).observe(foot);
  } else foot.classList.add("in", "seen");

  // ------------------------------------------------------------ 5. the masthead extras: chapter number, ticker tape, seal
  var NAMES = {
    overview: ["Three posts a day", "Morning · Midday · Evening", "Every post measured after 3 days", "You approve, the bot posts"],
    new: ["Pick a slot", "Pick a format", "Claude makes it", "You give the final yes"],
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
  function navOrder() {
    return Array.prototype.map.call(document.querySelectorAll("#site-nav a[data-page]"), function (a) { return a.getAttribute("data-page"); });
  }
  function routeName() {
    var a = document.querySelector("#site-nav a.active[data-page]");
    return a ? a.getAttribute("data-page") : "overview";
  }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }
  function esc(t) { return t.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function tickerItems(name) {
    // the page's own numbers when it shows them (read from the page, never fetched), else its phrases
    var items = [];
    Array.prototype.forEach.call(page.querySelectorAll(".tiles > .tile"), function (t) {
      if (items.length >= 7) return;
      var l = t.querySelector(".label"), v = t.querySelector(".value");
      var lt = l && clean(l.textContent), vt = v && clean(v.textContent);
      if (lt && vt && vt.length <= 24 && !/^[\u2014\u2013-]+$/.test(vt)) items.push('<span class="tk-l">' + esc(lt) + '</span><span class="tk-v">' + esc(vt) + "</span>");
    });
    if (items.length < 2) items = (NAMES[name] || NAMES.overview).map(function (x) { return '<span class="tk-v">' + esc(x) + "</span>"; });
    return items;
  }
  var settled = typeof WeakSet === "function" ? new WeakSet() : { has: function () { return true; }, add: function () {} };
  var SEAL_TEXT = "RXT FINANCIAL HEALTH CLINIC · MARKETING DESK · ";
  function extras() {
    if (!inApp()) return;
    var head = page.querySelector(":scope > .page-head");
    if (!head) return;
    var name = routeName();
    if (!head.querySelector(":scope > .ph-num")) {
      var i = navOrder().indexOf(name);
      var n = document.createElement("span");
      n.className = "ph-num";
      n.setAttribute("aria-hidden", "true");
      n.textContent = i < 0 ? "01" : (i < 9 ? "0" : "") + (i + 1);
      head.appendChild(n);
    }
    var items = tickerItems(name);
    var key = items.join("|");
    var tk = head.querySelector(":scope > .ph-ticker");
    if (!tk || tk.getAttribute("data-key") !== key) {
      if (tk) tk.remove();
      tk = document.createElement("div");
      tk.className = "ph-ticker";
      tk.setAttribute("aria-hidden", "true");
      tk.setAttribute("data-key", key);
      var run = '<span class="tk-item">' + items.join('</span><i class="tk-dot">✦</i><span class="tk-item">') + '</span><i class="tk-dot">✦</i>';
      var row = run;
      while (row.length < 1800) row += run;   // long enough to cover wide screens
      tk.innerHTML = '<div class="tk-track"><div class="tk-half">' + row + '</div><div class="tk-half">' + row + "</div></div>";
      // the tape keeps its place when the page refreshes itself, so it never jumps
      tk.firstChild.style.animationDelay = "-" + ((Date.now() / 1000) % 60).toFixed(2) + "s";
      head.appendChild(tk);
      head.classList.add("has-ticker");
    }
    // numbers count up when a page opens: read them again once they have settled
    if (!settled.has(head)) { settled.add(head); setTimeout(extras, 1900); }
    if (name !== "overview" && !head.querySelector(":scope > .ph-seal")) {
      var seal = document.createElement("span");
      seal.className = "ph-seal";
      seal.setAttribute("aria-hidden", "true");
      seal.innerHTML = '<svg viewBox="0 0 120 120"><defs><path id="ph-seal-path" d="M60 60 m-46 0 a46 46 0 1 1 92 0 a46 46 0 1 1 -92 0"/></defs>' +
        '<text><textPath href="#ph-seal-path" textLength="288">' + SEAL_TEXT + "</textPath></text></svg><b>Rx</b>";
      head.appendChild(seal);
    }
  }

  // ------------------------------------------------------------ 6. play: cursor ring, magnetic buttons, card light, tilting prints
  var ring = null, rx = -100, ry = -100, rtx = -100, rty = -100, ringRun = false;
  var playOn = function () { return inApp() && fine.matches && !still(); };
  if (fine.matches) {
    ring = document.createElement("div");
    ring.className = "cursor-ring";
    ring.setAttribute("aria-hidden", "true");
    ring.innerHTML = "<span>Open</span>";
    body.appendChild(ring);
  }
  function ringFrame() {
    rx += (rtx - rx) * 0.22; ry += (rty - ry) * 0.22;
    ring.style.transform = "translate3d(" + rx.toFixed(1) + "px," + ry.toFixed(1) + "px,0)";
    if (Math.abs(rtx - rx) + Math.abs(rty - ry) > 0.3) requestAnimationFrame(ringFrame);
    else ringRun = false;
  }
  var magnet = null, lit = null, tilt = null;
  function letGo() {
    if (magnet) { magnet.style.translate = ""; magnet = null; }
    if (tilt) { tilt.style.removeProperty("--rx"); tilt.style.removeProperty("--ry"); tilt.classList.remove("tilting"); tilt = null; }
  }
  document.addEventListener("pointermove", function (e) {
    if (e.pointerType !== "mouse" || !playOn()) { if (ring) ring.classList.remove("on"); return; }
    var t = e.target instanceof Element ? e.target : null;
    // the ring trails the mouse and grows over anything you can press
    if (ring) {
      rtx = e.clientX; rty = e.clientY;
      if (!ring.classList.contains("on")) { rx = rtx; ry = rty; ring.classList.add("on"); }
      var typing = t && t.closest("input[type=text], input[type=number], input[type=date], textarea, select, [contenteditable]");
      var post = t && t.closest(".post-card");
      var press = t && t.closest("a, button, label, .choice, summary, [role=button]");
      ring.classList.toggle("is-hidden", !!typing);
      ring.classList.toggle("is-post", !!post);
      ring.classList.toggle("is-press", !!press && !post);
      if (!ringRun) { ringRun = true; requestAnimationFrame(ringFrame); }
    }
    // buttons lean a little toward the mouse
    var b = t && t.closest("#page .btn:not(:disabled), .app-foot .btn");
    if (b !== magnet) { if (magnet) magnet.style.translate = ""; magnet = b; }
    if (b) {
      var r = b.getBoundingClientRect();
      b.style.translate = ((e.clientX - r.left - r.width / 2) * 0.18).toFixed(1) + "px " + ((e.clientY - r.top - r.height / 2) * 0.3).toFixed(1) + "px";
    }
    // a soft light follows the mouse across the card under it
    var c = t && t.closest("#page .card");
    if (c !== lit) { if (lit) lit.classList.remove("lamp"); lit = c; if (c) c.classList.add("lamp"); }
    if (c) {
      var cr = c.getBoundingClientRect();
      c.style.setProperty("--cx", (e.clientX - cr.left).toFixed(0) + "px");
      c.style.setProperty("--cy", (e.clientY - cr.top).toFixed(0) + "px");
    }
    // post prints tilt toward the mouse
    var p = t && t.closest("#page .post-card");
    if (p !== tilt) { if (tilt) { tilt.style.removeProperty("--rx"); tilt.style.removeProperty("--ry"); tilt.classList.remove("tilting"); } tilt = p; }
    if (p) {
      var pr = p.getBoundingClientRect();
      var px = (e.clientX - pr.left) / pr.width - 0.5, py = (e.clientY - pr.top) / pr.height - 0.5;
      p.classList.add("tilting");
      p.style.setProperty("--rx", (-py * 9).toFixed(2) + "deg");
      p.style.setProperty("--ry", (px * 11).toFixed(2) + "deg");
      p.style.setProperty("--gx", ((px + 0.5) * 100).toFixed(0) + "%");
      p.style.setProperty("--gy", ((py + 0.5) * 100).toFixed(0) + "%");
    }
  }, { passive: true });
  document.addEventListener("pointerleave", function () { letGo(); if (ring) ring.classList.remove("on"); });
  document.documentElement.addEventListener("mouseleave", function () { letGo(); if (ring) ring.classList.remove("on"); });
  document.addEventListener("pointerdown", function () { if (ring) ring.classList.add("down"); }, { passive: true });
  window.addEventListener("pointerup", function () { if (ring) ring.classList.remove("down"); }, { passive: true });
  window.addEventListener("hashchange", function () { letGo(); if (ring) ring.classList.remove("is-post", "is-press", "is-hidden"); });

  // ------------------------------------------------------------ 7. reading progress down the ledger margin
  var root = document.documentElement, ticking = false;
  function progress() {
    ticking = false;
    var max = Math.max(1, root.scrollHeight - window.innerHeight);
    root.style.setProperty("--sp", inApp() ? Math.min(1, Math.max(0, window.scrollY / max)).toFixed(4) : "0");
  }
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(progress); } }, { passive: true });
  window.addEventListener("resize", progress);

  // ------------------------------------------------------------ wiring
  function dress() { aura(); extras(); declassify(); progress(); }
  document.addEventListener("rxt:page", dress);
  new MutationObserver(dress).observe(page, { childList: true });
  new MutationObserver(dress).observe(body, { attributes: true, attributeFilter: ["class"] });
  dress();
})();
