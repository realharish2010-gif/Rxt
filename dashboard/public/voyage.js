/* voyage.js: the landing page's scenes. Decoration only: nothing here changes what a link, button or form does, and
   without it (or with less motion) every section still shows its picture and all its words.
     1. headings, loader, small helpers      4. the journey: four stations on a gold rail
     2. the flight: sky, words, airship      5. the banners behind the airship
     3. the scale: load it and see           6. the desk, the hands' sparks, the landing
   Uses world.js for loops, springs, the airship and the coins. */
(function () {
  "use strict";
  var W = window.rxtWorld;
  if (!W) return;
  var body = document.body, root = document.documentElement;
  var clamp = W.clamp, mix = W.mix, smooth = W.smooth;
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  var $ = function (q, el) { return (el || document).querySelector(q); };
  var $$ = function (q, el) { return Array.prototype.slice.call((el || document).querySelectorAll(q)); };
  var landing = function () { return body.classList.contains("landing"); };
  var ramp = function (v, a, b) { return clamp((v - a) / (b - a), 0, 1); };
  var calm = W.calm();

  // ------------------------------------------------------------ 1. the loader tidies itself away; headings uncover
  var loader = $(".loader");
  if (loader) {
    var drop = function () { if (loader.isConnected) loader.remove(); root.classList.add("loader-done"); };
    if (!root.classList.contains("loader-on")) drop();
    else { loader.addEventListener("animationend", function (e) { if (e.target === loader) drop(); }); setTimeout(drop, 4200); }
  }
  // solid bars per word wipe away and leave the type
  function splitWords(host) {
    var walker = document.createTreeWalker(host, NodeFilter.SHOW_TEXT, null), nodes = [], n = 0;
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(function (node) {
      if (!node.textContent.trim()) return;
      var frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
        var s = document.createElement("span");
        s.className = "bw"; s.style.setProperty("--i", String(n++)); s.textContent = part; frag.appendChild(s);
      });
      node.parentNode.replaceChild(frag, node);
    });
  }
  if (!calm && "IntersectionObserver" in window) {
    var headIO = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("wbars-in"); headIO.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -14% 0px", threshold: 0.2 });
    $$("main.hero h2:not([data-words])").forEach(function (h) { splitWords(h); h.classList.add("wbars"); headIO.observe(h); });
  }

  // ------------------------------------------------------------ 2. the flight
  (function flight() {
    var sec = $(".chapter--hero"), stage = $(".stage");
    if (!sec || !stage) return;
    var w = 0, h = 0, tall = false, top0 = 0, span = 1, p = 0;
    var mx = 0.5, my = 0.45, over = false;                  // the pointer over the scene, 0..1
    var hourNow = W.sky.hour(), hour = W.spring(hourNow, 26, 1), rolled = null;   // rolled: the hour you put the sun at
    var born = 0, wait = root.classList.contains("loader-on") ? 1.75 : 0.15;

    // --- light: which pictures show, and how strongly
    var layers = $$(".sky i, .land i", stage).map(function (el) { return { el: el, l: el.getAttribute("data-l"), land: !!el.closest(".land"), side: el.parentNode.className, o: -1 }; });
    var have = {}, asked = {}, suffix = "";
    function picture(light, then) {                         // fetch the three sheets of one light before they are shown
      if (have[light] || asked[light]) { if (have[light] && then) then(); return; }
      asked[light] = true;
      var kind = tall ? "t" : "w";
      Promise.all(["back", "mid", "front"].map(function (n) { return W.picture(kind + "-" + light + "-" + n); })).then(function (ims) {
        have[light] = ims;
        layers.forEach(function (y) {
          if (!y.land || y.l !== light) return;
          var n = y.side.indexOf("back") > 0 ? 0 : y.side.indexOf("mid") > 0 ? 1 : 2;
          y.el.style.backgroundImage = 'url("' + ims[n].src + '")';
        });
        last.key = ""; if (then) then();
      }, function () { setTimeout(function () { asked[light] = false; }, 20000); });      // offline: try again in a while
    }
    var last = { key: "" }, stars = $(".sky-stars"), sun = $(".sun"), range = $(".sun input"), rays = $(".sky-rays"), clockEl = $(".dash-clock b"), slotEls = $$(".dash-slots b"), arc = $(".arc path");
    function light(hr) {
      var m = W.sky.at(hr), a = m.a, b = m.b, t = m.t;
      if (!have[a]) picture(a);
      if (b && !have[b]) picture(b);
      // a landscape that has not arrived yet: the last one stays until it does (the sky needs no picture, so it never waits)
      var la = have[a] ? a : b && have[b] ? b : last.land, lb = have[a] && b && have[b] ? b : null;
      if (la) last.land = lb && t > 0.5 ? lb : la;
      var key = a + b + la + lb + t.toFixed(2);
      if (key !== last.key) {
        last.key = key;
        layers.forEach(function (y) {
          var A = y.land ? la : a, B = y.land ? lb : b, o = y.l === B ? t : y.l === A ? 1 : 0;   // the light underneath stays whole, the next one fades in over it
          if (y.l === A && B && t > 0.995) o = 0;
          if (y.o === o) return;
          y.o = o; y.el.style.opacity = o; y.el.classList.toggle("off", !o);
          y.el.style.zIndex = y.l === B ? 1 : 0;
        });
        var main = t > 0.5 && b ? b : a;
        if (stage.getAttribute("data-light") !== main) {
          stage.setAttribute("data-light", main);
          sec.setAttribute("data-tone", main === "night" || main === "evening" ? "ink" : "paper");
          window.dispatchEvent(new Event("scroll"));        // story.js re-reads the tone for the header
        }
        var n = (a === "night" ? 1 - t : 0) + (b === "night" ? t : 0);
        stars.style.opacity = n.toFixed(2); night = n;
      }
      var hh = ((hr % 24) + 24) % 24, H = Math.floor(hh), M = Math.floor((hh - H) * 60), txt = (H < 10 ? "0" : "") + H + ":" + (M < 10 ? "0" : "") + M;
      if (rolled === null && p < 0.002) txt = clockNow();
      if (clockEl.textContent !== txt) clockEl.textContent = txt;
      var slot = hh >= 5 && hh < 11.4 ? 0 : hh >= 11.4 && hh < 16.2 ? 1 : hh >= 16.2 && hh < 21 ? 2 : -1;
      slotEls.forEach(function (el, i) { el.classList.toggle("now", i === slot); });
    }
    var night = 0;
    function clockNow() { return new Date().toLocaleTimeString("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" }) + " IST"; }

    // --- the sun's road: 5 in the morning on the left, 9 at night on the right; the silver coin takes the night
    function road(t) { return [mix(0.03, 0.97, t) * w, (tall ? 0.33 : 0.42) * h - Math.sin(clamp(t, 0, 1) * Math.PI) * (tall ? 0.2 : 0.3) * h]; }
    var sunX = 0, sunY = 0, sunDrag = false;
    function putSun(hr) {
      var hh = ((hr % 24) + 24) % 24, day = hh >= 5 && hh < 20, t = day ? (hh - 5) / 15 : ((hh - 20 + 24) % 24) / 9, q = road(mix(0.04, 0.96, t));
      var sink = Math.pow(Math.abs(t - 0.5) * 2, 6) * 0.16 * h;       // it slips behind the hills at both ends
      sunX = q[0]; sunY = q[1] + sink;
      sun.style.transform = "translate3d(" + sunX.toFixed(1) + "px," + sunY.toFixed(1) + "px,0)"; sun.style.setProperty("--roll", ((hh - 12) * 24).toFixed(1) + "deg");
      stage.style.setProperty("--sunny", day ? 1 : 0);
      rays.style.setProperty("--sx", (sunX / w * 100).toFixed(1) + "%"); rays.style.setProperty("--sy", (sunY / h * 100).toFixed(1) + "%");
      rays.style.opacity = day ? 0.34 : 0.06;
      if (range !== document.activeElement) range.value = clamp(hh, 5, 21.5);
    }
    W.drag(sun, {
      start: function (e) { sunDrag = true; sun.classList.remove("hint"); e.preventDefault(); warm(); },
      move: function (e) {
        var b = stage.getBoundingClientRect(), t = clamp((e.clientX - b.left) / b.width, 0.02, 0.98);
        rolled = 5 + clamp((t - 0.03) / 0.94, 0, 1) * 16.4; hour.to = near(rolled);
      },
      end: function () { sunDrag = false; },
    });
    range.addEventListener("input", function () { warm(); rolled = +range.value; hour.to = near(rolled); L.wake(); });
    function near(v) { while (v - hour.x > 12) v -= 24; while (v - hour.x < -12) v += 24; return v; }
    var warmed = false;
    function warm() { if (warmed) return; warmed = true; ["evening", "night", "midday", "morning"].forEach(function (l) { picture(l); }); }

    // --- the giant words: every one fills the line, whatever its length, by changing the width of its letters
    var box = $(".words"), first = $(".word", box), base = [62, 100, 125], glyph = {}, size = 100, words = [], cap = 0.7;
    var probe = document.createElement("span");
    probe.style.cssText = "position:absolute;visibility:hidden;left:0;top:0;font:400 200px/1 var(--display);white-space:nowrap;text-transform:none";
    function widths(ch) {
      if (glyph[ch]) return glyph[ch];
      if (!probe.isConnected) box.appendChild(probe);
      return (glyph[ch] = base.map(function (b) { probe.style.fontVariationSettings = '"wdth" ' + b + ', "wght" 860'; probe.textContent = ch; return probe.getBoundingClientRect().width / 200; }));
    }
    function wide(ch, v) { var g = widths(ch); return v < 100 ? mix(g[0], g[1], (v - 62) / 38) : mix(g[1], g[2], (v - 100) / 25); }
    function make(el, text, rows) {
      el.textContent = "";
      var U = { el: el, text: text, up: W.spring(0, 90, 0.72), rows: rows.map(function (r, ri) {
        return r.split("").map(function (ch, i) {
          var s = document.createElement("span");
          s.textContent = ch; el.appendChild(s);
          return { el: s, ch: ch, x: 0, y: 0, w: 0, v: 84, b: W.spring(0, 120, 0.55), hop: W.spring(0, 190, 0.38), i: i, row: ri, key: "" };
        });
      }) };
      el.classList.add("set");
      return U;
    }
    function buildWords() {
      $$(".word", box).forEach(function (el, i) { if (i) el.remove(); });
      words = [make(first, "Autopilot", tall ? ["AUTO", "PILOT"] : ["AUTOPILOT"])];
      if (calm) return;
      ["Morning", "Midday", "Evening"].forEach(function (t) {
        var el = document.createElement("span"); el.className = "word"; el.setAttribute("aria-hidden", "true"); box.appendChild(el);
        words.push(make(el, t, [t.toUpperCase()]));
      });
    }
    function layWord(U, dt, t, px, show) {
      var W0 = box.clientWidth, lead = size * 0.8;
      U.up.to = show ? 1 : 0;
      var up = calm ? 1 : U.up.step(dt), hid = !show && up < 0.012;
      if (U.hid !== hid) { U.hid = hid; U.el.hidden = hid; }
      if (hid) return;
      var stretch = tall && U !== words[0] ? 1.5 : 1;
      U.rows.forEach(function (row, ri) {
        // the pointer's pull on every letter, then the one base width that makes the row fit exactly
        row.forEach(function (c) {
          var d = over && !calm ? (px - (c.x + c.w / 2)) / (W0 * 0.13) : 9;
          c.b.to = Math.exp(-d * d) * (Math.abs(my * h - (wordTop + (ri + 0.5) * lead)) < size * 1.1 ? 1 : 0.35);
          c.b.step(dt);
        });
        var need = W0 / size, lo = 20, hi = 170;
        for (var k = 0; k < 14; k++) {
          var mid = (lo + hi) / 2, sum = 0;
          for (var i = 0; i < row.length; i++) sum += wide(row[i].ch, clamp(mid + row[i].b.x * 44, 62, 125));
          if (sum > need) hi = mid; else lo = mid;
        }
        var x = 0;
        row.forEach(function (c, i) {
          var v = clamp(lo + c.b.x * 44, 62, 125); c.w = wide(c.ch, v) * size; c.x = x; x += c.w;
          c.hop.step(dt);
          var late = calm ? 1 : clamp(up * (1 + row.length * 0.09) - i * 0.09, -0.2, 1.25);   // they stand up one after another
          var off = tall ? 0 : Math.pow(Math.abs((c.x + c.w / 2) / W0 - 0.52) * 2, 2.2) * size * -0.24;
          var y = ri * lead + off + (1 - late) * size * 1.15 - c.hop.x * size * 0.3 - c.b.x * size * 0.045 + (calm ? 0 : Math.sin(t * 0.9 + i * 0.7) * size * 0.006);
          var vv = Math.round(v * 2) / 2, wg = Math.round(clamp(820 + c.b.x * 80, 700, 900) / 5) * 5, key = vv + "," + wg;
          if (key !== c.key) { c.key = key; c.el.style.fontVariationSettings = '"wdth" ' + vv + ', "wght" ' + wg; }
          c.el.style.transform = "translate3d(" + c.x.toFixed(1) + "px," + y.toFixed(1) + "px,0) rotate(" + ((1 - late) * (i % 2 ? 9 : -9) + c.hop.v * 0.6).toFixed(2) + "deg)" + (stretch !== 1 ? " scaleY(" + stretch + ")" : "");
        });
      });
    }
    var wordTop = 0;
    box.addEventListener("pointerdown", function (e) {       // tap a letter: it hops, and coins fly out from under it
      var s = e.target.closest("span:not(.word)"); if (!s) return;
      words.forEach(function (U) { U.rows.forEach(function (r) { r.forEach(function (c) {
        if (c.el !== s) return;
        c.hop.v += 9; var b = s.getBoundingClientRect(), a = stage.getBoundingClientRect();
        coins.burst(b.left - a.left + b.width / 2, b.top - a.top + b.height * 0.45, 9, { v: 460, r: w * 0.009 + 7 });
      }); }); });
    });

    // --- the airship
    var shipEl = $(".ship"), ship = W.ship(shipEl, { ready: function () { born = born || performance.now() / 1000; } }), coins = W.coins();
    var grab = $(".ship-grab"), spotBox = $(".hotspots", stage), spots = $$(".hotspot", stage), fxc = $(".fx"), fx = W.canvas(fxc, 1.25);
    var sx = W.spring(-0.4, 9, 0.9), sy = W.spring(0.3, 9, 0.85), yaw = W.spring(-20, 22, 0.8), tilt = W.spring(0, 26, 0.6), scl = W.spring(1, 14, 1), open = W.spring(0, 60, 0.62), gust = 0;
    // where it flies while the day goes round: [scroll, x, y, size, yaw]
    var WIDE = [[0, 0.765, 0.235, 0.9, -24], [0.13, 0.86, 0.22, 0.7, -8], [0.3, 0.25, 0.2, 0.74, -52], [0.5, 0.75, 0.19, 0.8, -18], [0.72, 0.28, 0.19, 0.72, -50], [0.92, 0.7, 0.26, 0.86, -20], [1, 0.84, 0.12, 0.8, -6]];
    var TALL = [[0, 0.5, 0.56, 1, -26], [0.13, 0.6, 0.3, 0.72, -10], [0.3, 0.36, 0.42, 0.7, -48], [0.5, 0.64, 0.4, 0.74, -18], [0.72, 0.36, 0.42, 0.7, -48], [0.9, 0.58, 0.42, 0.86, -20], [1, 0.7, 0.2, 0.8, -8]];
    function fly(v) {
      var K = tall ? TALL : WIDE, i = 0;
      while (i < K.length - 2 && v > K[i + 1][0]) i++;
      var a = K[i], b = K[i + 1], t = smooth((v - a[0]) / (b[0] - a[0]));
      return [1, 2, 3, 4].map(function (n) { return mix(a[n], b[n], t); });
    }
    var opened = false, coinsOut = 0, shipW = 1;
    grab.addEventListener("click", function () {
      if (!ship.canOpen()) return;
      opened = !opened; coinsOut = opened ? 1 : 0; open.to = opened ? 1 : 0;
      grab.setAttribute("aria-label", opened ? "Close the capsule" : "Open the capsule");
    });
    grab.addEventListener("pointerenter", function () { yaw.v += 60; tilt.v -= 26; });
    spots.forEach(function (s) {
      s.addEventListener("click", function () { var on = !s.classList.contains("open"); spots.forEach(function (o) { o.classList.remove("open"); }); s.classList.toggle("open", on); });
    });
    document.addEventListener("pointerdown", function (e) { if (!e.target.closest || !e.target.closest(".hotspot")) spots.forEach(function (o) { o.classList.remove("open"); }); });

    // --- clouds
    var clouds = $$(".cloud", stage).map(function (el, i) { return { el: el, i: i }; });
    var CW = [[0.3, 0.1, 0.2, 240, -96], [0.24, 0.27, 0.35, 170, -146], [0.4, 0.47, 0.9, 130, -14]], CT = [[0.7, 0.16, 0.2, 170, -70], [0.5, 0.36, 0.35, 130, -98], [0.95, 0.5, 0.9, 100, -14]];

    // --- a Reel for each slot, on its own parachute
    var DROPS = [{ id: "chai", from: 0.2 }, { id: "date", from: 0.42 }, { id: "pool", from: 0.64 }], AIM = [[0.335, 0.8, -4], [0.5, 0.86, 2], [0.665, 0.8, 5]], AIMT = [[0.19, 0.78, -5], [0.5, 0.83, 2], [0.81, 0.78, 5]], drops = [];
    function buildDrops() {
      if (drops.length || calm) return;
      var host = $(".drops", stage);
      drops = DROPS.map(function (d) {
        var b = document.createElement("button");
        b.type = "button"; b.tabIndex = -1; b.className = "drop";
        b.innerHTML = '<span class="drop-stand"></span><img class="drop-chute" src="/world/chute.webp" width="520" height="480" alt=""><span class="drop-card"><picture><source srcset="/reels/' + d.id + '.avif" type="image/avif"><img src="/reels/' + d.id + '.webp" width="270" height="480" alt=""></picture></span>';
        host.appendChild(b);
        b.addEventListener("click", function () {            // take me to that one in the Reels below
          var dots = $$(".reels-dots button"), order = ["chai", "gullak", "date", "pool", "submarine", "minimum", "rich"], n = order.indexOf(d.id);
          if (dots[n]) dots[n].click();
          var r = $("#reels"); if (r) r.scrollIntoView({ behavior: "smooth" });
        });
        return { el: b, card: $(".drop-card", b), chute: $(".drop-chute", b), from: d.from, x: 0, y: 0, start: null, k: W.spring(0, 40, 0.9) };
      });
    }

    // --- the spyglass: press and hold the scene, and it shows the other half of the day
    var lens = $(".lens"), lensIn = $(".lens-in"), ring = $(".lens-ring"), L0 = W.spring(0, 130, 0.72), lx = W.spring(0, 160, 0.9), ly = W.spring(0, 160, 0.9), lensLight = "", hold = 0;
    function fillLens() {
      var other = W.sky.name(hour.x) === "night" ? "midday" : "night";
      if (other === lensLight && have[other]) return;
      if (!have[other]) { picture(other, fillLens); return; }
      lensLight = other;
      var kind = ["back", "mid", "front"];
      lensIn.innerHTML = '<div class="sky"><i data-l="' + other + '" style="opacity:1"></i></div><span class="lens-rx" style="left:8%;top:6%">Rx</span>' +
        [["Shares", "5", 14, 16], ["Saves", "3", 58, 11], ["Comments", "2", 36, 30], ["Reach", "1", 76, 27], ["Likes", "1", 88, 12]].map(function (q) { return '<span class="lens-w" style="left:' + q[2] + "%;top:" + q[3] + '%">' + q[0] + " <b>×" + q[1] + "</b></span>"; }).join("") +
        have[other].map(function (im, i) { return '<div class="land land--' + kind[i] + '"><i style="opacity:1;background-image:url(' + im.src + ')"></i></div>'; }).join("");
      lensIn.style.width = w + "px"; lensIn.style.height = h + "px";
    }
    var pressT = 0;
    stage.addEventListener("pointerdown", function (e) {
      if (calm || e.target.closest("a, button, .sun, .word span, .hotspot, .dash")) return;
      if (e.pointerType === "mouse" && e.button) return;
      var b = stage.getBoundingClientRect(); lx.x = lx.to = e.clientX - b.left; ly.x = ly.to = e.clientY - b.top;
      clearTimeout(pressT); pressT = setTimeout(function () { fillLens(); hold = 1; L0.to = e.pointerType === "mouse" ? 1 : 0.62; }, e.pointerType === "mouse" ? 60 : 260);
    });
    function letGo() { clearTimeout(pressT); hold = 0; L0.to = 0; }
    window.addEventListener("pointerup", letGo); window.addEventListener("pointercancel", letGo); window.addEventListener("scroll", function () { if (hold) letGo(); }, { passive: true });
    stage.addEventListener("contextmenu", function (e) { if (hold) e.preventDefault(); });
    stage.addEventListener("selectstart", function (e) { e.preventDefault(); });

    // --- sizes
    function fit() {
      w = stage.clientWidth; h = stage.clientHeight;
      var was = tall; tall = w <= h;
      if (was !== tall) { have = {}; asked = {}; last.key = ""; warmed = false; lensLight = ""; }
      if (!words.length || was !== tall) buildWords();
      // the words are as tall as the line allows: the first one sets the size, the others stretch to match
      var W0 = box.clientWidth, sum = 0;
      if (tall) size = Math.min(W0 / 1.95, h * 0.21); else { "AUTOPILOT".split("").forEach(function (ch) { sum += wide(ch, 80); }); size = Math.min(W0 / sum, h * 0.46); }
      stage.style.setProperty("--ws", size.toFixed(1) + "px");
      wordTop = tall ? h * 0.135 : h * 0.29 + (h * 0.46 - size) * 0.35;
      stage.style.setProperty("--wt", wordTop.toFixed(0) + "px");
      stage.style.setProperty("--ha", tall ? "9.4%" : "13.5%");
      stage.style.setProperty("--hx", tall ? "9vw" : "5vw"); stage.style.setProperty("--hy", tall ? Math.round(h * 0.135 + size * 1.52) + "px" : Math.round(h * 0.135 + Math.min(104, Math.max(34, w * 0.054)) * 0.82) + "px");
      top0 = sec.getBoundingClientRect().top + window.scrollY; span = Math.max(1, sec.offsetHeight - h);
      var a = road(0), pts = [];
      for (var i = 0; i <= 24; i++) { a = road(i / 24); pts.push(a[0].toFixed(0) + " " + a[1].toFixed(0)); }
      arc.setAttribute("d", "M" + pts.join("L"));
      clouds.forEach(function (c) {
        var q = (tall ? CT : CW)[c.i], im = c.el.firstElementChild;
        c.el.style.width = (q[0] * w).toFixed(0) + "px"; c.y = q[1] * h; c.d = q[2]; im.style.setProperty("--t", q[3] + "s"); im.style.setProperty("--dl", q[4] + "s");
      });
      drawStars(); fx.fit(); shipW = shipEl.clientWidth;
    }
    function drawStars() {
      var s = W.canvas(stars, 1.5), g = s.g, r = 1234; s.clear();
      var rnd = function () { r = (r * 16807) % 2147483647; return r / 2147483647; };
      for (var i = 0; i < w * h / 5200; i++) {
        var x = rnd() * s.w, y = Math.pow(rnd(), 1.3) * s.h, z = rnd();
        g.globalAlpha = 0.25 + z * 0.75; g.fillStyle = z > 0.86 ? "#ffe6a0" : "#eaf6ff"; g.beginPath(); g.arc(x, y, 0.5 + z * z * 1.5, 0, 7); g.fill();
        if (z > 0.95) { g.globalAlpha = 0.5; g.fillRect(x - 6, y - 0.4, 12, 0.8); g.fillRect(x - 0.4, y - 6, 0.8, 12); }
      }
      g.globalAlpha = 1;
    }

    // --- the gold thread: from the end of the handwriting to the tail of the ship
    var script = $(".h-script"), pen = { x: 0, y: 0, w: 0 };
    function thread(g, tail, t, k) {
      if (!tail || k <= 0.01) return;
      var x0 = pen.x, y0 = pen.y, x1 = tail[0], y1 = tail[1], dx = x1 - x0;
      if (dx < 20) return;
      g.save(); g.lineCap = "round";
      var gr = g.createLinearGradient(x0, 0, x1, 0); gr.addColorStop(0, (night > 0.5 || stage.getAttribute("data-light") === "evening" ? "rgba(255,214,103," : "rgba(6,72,48,") + k + ")"); gr.addColorStop(0.45, "rgba(255,206,90," + k + ")"); gr.addColorStop(1, "rgba(255,240,190," + k + ")");
      [[5, 0.25], [2.4, 1]].forEach(function (q) {
        g.lineWidth = q[0]; g.globalAlpha = q[1]; g.strokeStyle = gr; g.beginPath();
        for (var i = 0; i <= 40; i++) {
          var s = i / 40, e = Math.sin(s * Math.PI), wob = Math.sin(s * 9 - t * 2.2) * 9 * e, lx2 = x0 + dx * s + Math.sin(s * Math.PI * 2 + 2.6) * dx * 0.07 * e, ly2 = mix(y0, y1, smooth(s)) + e * h * 0.05 + wob;
          if (i) g.lineTo(lx2, ly2); else g.moveTo(lx2, ly2);
        }
        g.stroke();
      });
      g.restore();
    }

    // --- every frame
    var foot = $(".hero-foot"), above = $(".h-above"), badge = $(".badge", stage), hint = false, lastOver = 0, lands = { back: $(".land--back", stage), mid: $(".stage > .land--mid"), front: $(".stage > .land--front") };
    var px = W.spring(0.5, 30, 1), py = W.spring(0.5, 30, 1);
    function frame(dt, t) {
      if (!landing()) return;
      if (!born) born = t;
      var age = t - born - wait, y = clamp((window.scrollY - top0) / span, 0, 1), tw = Math.min(tall ? 620 : 1e9, w);
      p = y;
      var intro = calm ? 1 : clamp(age / 1.6, 0, 1), rise = calm ? 1 : 1 - Math.pow(1 - clamp(age / 1.5, 0, 1), 4);
      // the hour: now, unless you roll the sun; scrolling goes back to dawn and runs the whole day into tonight
      if (!sunDrag) {
        if (p < 0.004) hour.to = near(rolled === null ? (hourNow = W.sky.hour()) : rolled);
        else {
          warm();
          var start = rolled === null ? hourNow : rolled, dawn = 6.3; while (dawn - start > 12) dawn -= 24; while (dawn - start < -12) dawn += 24;
          hour.to = p < 0.14 ? mix(start, dawn, smooth(p / 0.14)) : dawn + 15.4 * ramp(p, 0.16, 0.94);
          if (Math.abs(hour.to - hour.x) > 14) hour.x = hour.to;
        }
      }
      hour.step(dt); light(hour.x); putSun(hour.x);

      // the scene leans with the pointer, and the camera moves in as you scroll
      px.to = over ? mx : 0.5; py.to = over ? my : 0.5; px.step(dt); py.step(dt);
      var ax = (px.x - 0.5), ay = (py.x - 0.5), low = 1 - rise, push = smooth(ramp(p, 0, 0.16)), end = ramp(p, 0.9, 1);
      lands.back.style.transform = "translate3d(" + (-ax * w * 0.008).toFixed(1) + "px," + (low * h * 0.2 + push * h * 0.02 + (tall ? 0 : h * 0.028)).toFixed(1) + "px,0)";
      lands.mid.style.transform = "translate3d(" + (-ax * w * 0.02).toFixed(1) + "px," + (low * h * 0.42 - ay * h * 0.008 + push * h * 0.035 + (tall ? 0 : h * 0.05)).toFixed(1) + "px,0) scale(" + (1 + push * 0.04).toFixed(4) + ")";
      lands.front.style.transform = "translate3d(" + (-ax * w * 0.045).toFixed(1) + "px," + (low * h * 0.62 - ay * h * 0.022 + push * h * 0.07).toFixed(1) + "px,0) scale(" + (1.02 + push * 0.1).toFixed(4) + ")";
      clouds.forEach(function (c) { c.el.style.transform = "translate3d(" + (-ax * w * 0.05 * c.d).toFixed(1) + "px," + (c.y + p * h * (c.i === 2 ? 0.3 : -0.1) + low * -h * 0.1).toFixed(1) + "px,0)"; });

      // the words
      var phase = p < 0.09 ? 0 : p < 0.18 ? -1 : p < 0.4 ? 1 : p < 0.42 ? -1 : p < 0.62 ? 2 : p < 0.64 ? -1 : p < 0.86 ? 3 : -1;
      words.forEach(function (U, i) { layWord(U, dt, t, mx * w - box.offsetLeft, age > 0.25 && i === phase); });
      var gone = ramp(p, 0.02, 0.09);
      if (gone !== last.gone) {
        last.gone = gone;
        above.style.translate = "0 " + (-gone * h * 0.2).toFixed(0) + "px"; above.style.opacity = badge.style.opacity = 1 - gone; script.style.opacity = 1 - gone;
        if (gone > 0) { above.style.animation = badge.style.animation = "none"; }
        foot.style.opacity = 1 - ramp(p, 0.03, 0.1); foot.style.visibility = p > 0.1 ? "hidden" : ""; foot.style.transform = "translate(-50%," + (gone * 40).toFixed(0) + "px)";
        spotBox.classList.toggle("on", gone < 0.2 && age > 2.4);
      } else if (gone < 0.2 && age > 2.4 && age < 2.6) spotBox.classList.add("on");

      // the ship: its own path, pulled a little toward the pointer
      var F = fly(p), sw = shipW;
      var pull = p < 0.1 ? 1 : 0.5, tx = F[0] + (over ? (mx - F[0]) * 0.09 * pull : 0), ty = F[1] + (over ? (my - F[1]) * 0.1 * pull : 0);
      if (intro < 1 || age < 0) { if (age < 0.1) { sx.x = -0.35; sy.x = F[1] + 0.12; } }
      sx.to = age < 0.1 ? -0.35 : tx; sy.to = ty; scl.to = F[2];
      if (calm) { sx.x = F[0]; sy.x = F[1]; scl.x = F[2]; }
      sx.step(dt); sy.step(dt); scl.step(dt);
      var look = over ? (mx - sx.x) : 0;
      yaw.to = clamp(F[3] + (over ? clamp(look * 60, -26, 24) : Math.sin(t * 0.5) * 5) - clamp(-sx.v * 60, -10, 34), -60, 15);
      tilt.to = clamp(-sy.v * -26 + (over ? (my - sy.x) * 9 : 0) - sx.v * 7, -13, 13) + Math.sin(t * 0.8) * 1.3;
      yaw.step(dt); tilt.step(dt); open.step(dt);
      if (opened && p > 0.05) { opened = false; open.to = 0; }
      if (open.to || open.x > 0.01) yaw.x = mix(yaw.x, -20, clamp(open.x * 4, 0, 1));
      ship.yaw = yaw.x; ship.tilt = tilt.x; ship.open = clamp(open.x, 0, 1.15); ship.speed = 1 + Math.abs(sx.v) * 3 + open.x;
      var bob = calm ? 0 : Math.sin(t * 1.1) * h * 0.008, cx = sx.x * w, cy = sy.x * h + bob, k = scl.x, sh = sw * 0.76, X = cx - sw / 2, Y = cy - sh * 0.45;
      shipEl.style.transform = "translate3d(" + X.toFixed(1) + "px," + Y.toFixed(1) + "px,0) scale(" + k.toFixed(3) + ")";
      ship.draw(dt);
      var P = function (key) { var q = ship.at(key); return q && [X + sw / 2 + (q[0] - sw / 2) * k, Y + sh / 2 + (q[1] - sh / 2) * k]; };
      grab.style.transform = "translate3d(" + cx.toFixed(0) + "px," + (cy - sh * 0.03).toFixed(0) + "px,0)";
      if (gone < 0.25) spots.forEach(function (s) { var q = P(s.getAttribute("data-spot")); if (q) { s.style.transform = "translate3d(" + q[0].toFixed(1) + "px," + q[1].toFixed(1) + "px,0)"; s.classList.toggle("flip", q[0] > w - 320); } });

      // handwriting: the pen keeps up with the ship
      var tail = P("tow"), wr = calm ? 1 : smooth(clamp((age - 0.5) / 1.5, 0, 1));
      if (wr !== last.wr) { last.wr = wr; script.style.clipPath = "inset(-30% " + ((1 - wr) * 104 - 4).toFixed(1) + "% -40% -5%)"; }
      fx.clear();
      if (!tall || p < 0.1) {
        var b = last.pen || (last.pen = (function () { var r = script.getBoundingClientRect(), a = stage.getBoundingClientRect(); return { x: r.left - a.left, y: r.top - a.top, w: r.width, h: r.height }; })());
        pen.x = b.x + b.w * mix(0.02, 0.985, wr); pen.y = b.y + b.h * mix(0.78, 0.5, wr);
        if (!calm) thread(fx.g, tail, t, (1 - gone) * clamp(age * 2, 0, 1));
      }
      if (coinsOut && open.x > 0.35) { var q = P("seam"); coinsOut = 0; if (q) { coins.burst(q[0], q[1], 34, { v: 620, spread: 3.4, r: sw * 0.022 }); } }
      if (opened && Math.random() < dt * 5) { var q2 = P("seam"); if (q2) coins.burst(q2[0], q2[1], 1, { v: 240, spread: 2, r: sw * 0.02 }); }
      coins.step(dt, h - 70); coins.draw(fx.g);

      // the drops
      drops.forEach(function (d, i) {
        var q = ramp(p, d.from, d.from + 0.17), on = p > d.from && p < 1;
        if (d.on !== on) { d.on = on; d.el.classList.toggle("on", on); if (on) d.start = [cx, cy + sh * 0.3 * k]; }
        if (!on) return;
        var aim = (tall ? AIMT : AIM)[i], a = [aim[0] * w, aim[1] * h - d.el.offsetHeight], e = 1 - Math.pow(1 - q, 1.6), sway = calm ? 0 : Math.sin(t * 1.3 + i * 2) * (1 - e);
        d.k.to = q >= 1 ? 1 : 0; d.k.step(dt);
        var x = mix(d.start[0], a[0], smooth(e)) + sway * w * 0.018, yy = mix(d.start[1], a[1], e) + (q >= 1 ? -Math.abs(Math.sin(d.k.v * 0.4)) * 10 : 0) - push * 0;
        d.el.style.transform = "translate3d(" + x.toFixed(1) + "px," + yy.toFixed(1) + "px,0) rotate(" + (sway * 7 + d.k.x * aim[2]).toFixed(2) + "deg) scale(" + (mix(0.34, 1, smooth(e * 1.6))).toFixed(3) + ")";
        d.chute.style.transform = "scale(" + (1 - d.k.x * 0.9).toFixed(3) + "," + (1 - d.k.x).toFixed(3) + ")"; d.chute.style.opacity = 1 - clamp(d.k.x * 1.4 - 0.4, 0, 1);
        d.el.style.setProperty("--down", d.k.x.toFixed(2));
      });

      // the spyglass
      L0.step(dt);
      var lensOn = L0.x > 0.02;
      if (last.lensOn !== lensOn) { last.lensOn = lensOn; lens.classList.toggle("on", lensOn); ring.classList.toggle("on", lensOn); }
      if (lensOn) {
        lx.step(dt); ly.step(dt); var s2 = Math.max(0.02, L0.x), R = 230;
        lens.style.transform = "translate3d(" + lx.x.toFixed(1) + "px," + ly.x.toFixed(1) + "px,0) scale(" + s2.toFixed(3) + ")";
        ring.style.transform = "translate3d(" + lx.x.toFixed(1) + "px," + ly.x.toFixed(1) + "px,0) scale(" + s2.toFixed(3) + ") rotate(" + (lx.x * 0.1).toFixed(1) + "deg)";
        lensIn.style.transform = "scale(" + (1 / s2).toFixed(4) + ") translate(" + (R * s2 - lx.x).toFixed(1) + "px," + (R * s2 - ly.x).toFixed(1) + "px)";
      }
      if (calm) return false;
    }
    var L = W.loop(stage, frame);

    stage.addEventListener("pointermove", function (e) {
      if (calm) return;
      var b = stage.getBoundingClientRect();
      mx = (e.clientX - b.left) / b.width; my = (e.clientY - b.top) / b.height;
      if (e.pointerType === "mouse") { over = my < 1.01; }
      else over = e.pressure > 0;
      if (hold) { lx.to = e.clientX - b.left; ly.to = e.clientY - b.top; }
    }, { passive: true });
    stage.addEventListener("pointerleave", function () { over = false; });
    stage.addEventListener("pointerup", function (e) { if (e.pointerType !== "mouse") over = false; });
    stage.addEventListener("pointercancel", function () { over = false; });
    window.addEventListener("resize", function () { last.pen = null; last.gone = -1; fit(); L.wake(); });
    fit(); ship.load(); L.wake();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { glyph = {}; last.pen = null; fit(); L.wake(); });
    var idle = function (f) { if (window.requestIdleCallback) requestIdleCallback(f, { timeout: 1500 }); else setTimeout(f, 900); };
    window.addEventListener("load", function () { idle(buildDrops); setTimeout(function () { if (landing()) warm(); }, 2600); });
    if (document.readyState === "complete") { idle(buildDrops); setTimeout(warm, 1800); }
    if (!calm) setTimeout(function () { sun.classList.add("hint"); setTimeout(function () { sun.classList.remove("hint"); }, 4200); }, wait * 1000 + 3200);
  })();
})();
