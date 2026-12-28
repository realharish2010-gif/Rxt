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
    var w = 0, h = 0, tall = false, squat = false, top0 = 0, span = 1, p = 0;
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
    function road(t) { return [mix(0.03, 0.97, t) * w, (tall ? 0.45 : 0.42) * h - Math.sin(clamp(t, 0, 1) * Math.PI) * (tall ? 0.25 : 0.3) * h]; }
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
      U.fit = function () {
        U.size = Math.min.apply(null, U.rows.map(function (r) { return Math.min(size, box.clientWidth / r.reduce(function (a, c) { return a + widths(c.ch)[0]; }, 0) * 0.985); }));
        el.style.fontSize = U.size.toFixed(1) + "px";
      };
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
      var W0 = box.clientWidth, size = U.size, lead = size * 0.8;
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
          var side = (c.x + c.w / 2) / W0 - 0.5, off = tall ? 0 : Math.pow(Math.abs(side) * 2, 2.2) * size * (side < 0 ? -0.07 : -0.16);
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
    var TALL = [[0, 0.52, 0.552, 0.8, -26], [0.13, 0.6, 0.3, 0.72, -10], [0.3, 0.36, 0.42, 0.7, -48], [0.5, 0.64, 0.4, 0.74, -18], [0.72, 0.36, 0.42, 0.7, -48], [0.9, 0.58, 0.42, 0.86, -20], [1, 0.7, 0.2, 0.8, -8]];
    var SHORT = [0, 0.5, 0.592, 0.6, -26];               // on a short phone it starts lower and smaller, clear of the words
    function fly(v) {
      var K = tall ? TALL : WIDE, i = 0;
      while (i < K.length - 2 && v > K[i + 1][0]) i++;
      var a = !i && squat ? SHORT : K[i], b = K[i + 1], t = smooth((v - a[0]) / (b[0] - a[0]));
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
      s.addEventListener("click", function () { var on = !s.classList.contains("open"); spots.forEach(function (o) { o.classList.remove("open"); }); s.classList.toggle("open", on); spotBox.classList.toggle("noted", on); });
    });
    document.addEventListener("pointerdown", function (e) { if (!e.target.closest || !e.target.closest(".hotspot")) { spots.forEach(function (o) { o.classList.remove("open"); }); spotBox.classList.remove("noted"); } });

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
    function put(k, v) { stage.style.setProperty(k, v); }
    function fit() {
      w = stage.clientWidth; h = stage.clientHeight;
      var was = tall; tall = w <= h; squat = tall && h < 740 && w < 600; stage.classList.toggle("short", squat);
      if (was !== tall) { have = {}; asked = {}; last.key = ""; warmed = false; lensLight = ""; }
      if (!words.length || was !== tall) buildWords();
      // the words are as tall as the line allows: the first one sets the size, the others stretch to match
      var W0 = box.clientWidth, sum = 0;
      if (tall) size = Math.min(W0 / 1.9, h * 0.2); else { "AUTOPILOT".split("").forEach(function (ch) { sum += wide(ch, 80); }); size = Math.min(W0 / sum, h * 0.46); }
      stage.style.setProperty("--ws", size.toFixed(1) + "px");
      words.forEach(function (U) { U.fit(); });
      if (tall) {
        wordTop = squat ? 111 : h * 0.165;
        put("--ha", squat ? "61px" : "9.8%"); put("--hx", "9vw"); put("--hy", Math.round(wordTop + words[0].size * (squat ? 1.36 : 1.43)) + "px");
      } else {
        // sideways: the first line sits on the letters, the letters stand on the hills, and the handwriting runs across their feet
        var z = words[0].size, line = Math.min(128, Math.max(34, Math.min(w * 0.054, h * 0.094))), caps = Math.max(94 + line, h * 0.485 - z * 0.69);
        wordTop = caps + z * 0.14;
        put("--hs", line.toFixed(1) + "px"); put("--ha", (caps - line * 1.04).toFixed(0) + "px"); put("--hx", "7vw"); put("--hy", (caps + z * 0.69 - Math.min(158, Math.max(58, w * 0.084)) * 0.52).toFixed(0) + "px");
      }
      put("--wt", wordTop.toFixed(0) + "px");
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
      var gr = g.createLinearGradient(x0, 0, x1, 0); gr.addColorStop(0, "rgba(255,224,138," + k + ")"); gr.addColorStop(0.45, "rgba(255,206,90," + k + ")"); gr.addColorStop(1, "rgba(255,240,190," + k + ")");
      [[2.6, 0.85, "rgba(6,64,44," + k + ")", 2], [5, 0.25, gr, 0], [2.4, 1, gr, 0]].forEach(function (q) {   // its shadow, its glow, itself
        g.lineWidth = q[0]; g.globalAlpha = q[1]; g.strokeStyle = q[2]; g.beginPath();
        for (var i = 0; i <= 40; i++) {
          var s = i / 40, e = Math.sin(s * Math.PI), wob = Math.sin(s * 9 - t * 2.2) * 9 * e, lx2 = x0 + dx * s + Math.sin(s * Math.PI * 2 + 2.6) * dx * 0.07 * e, ly2 = mix(y0, y1, smooth(s)) + e * h * 0.05 + wob + q[3];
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
      lands.front.style.transform = "translate3d(" + (-ax * w * 0.045).toFixed(1) + "px," + (low * h * 0.62 - ay * h * 0.022 + push * h * (tall ? 0.09 : 0.07) - (tall ? h * 0.075 : 0)).toFixed(1) + "px,0) scale(" + ((tall ? 1.09 : 1.02) + push * 0.1).toFixed(4) + ")";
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
      if (gone < 0.25) spots.forEach(function (s) { var q = P(s.getAttribute("data-spot")); if (q) { s.style.transform = "translate3d(" + q[0].toFixed(1) + "px," + q[1].toFixed(1) + "px,0)"; s.classList.toggle("flip", w > 560 && q[0] > w - 320); if (w <= 560) s.style.setProperty("--nudge", (clamp(q[0], 117, w - 117) - q[0]).toFixed(0) + "px"); } });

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
      if (calm && age > 8) return false;                      // a still picture: stop once everything in it has arrived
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

  // ------------------------------------------------------------ the paper edge between two sections
  (function edges() {
    var NS = "http://www.w3.org/2000/svg", all = [];
    $$(".edge").forEach(function (host, n) {
      host.getAttribute("data-edge").split(",").forEach(function (col, i, cols) {
        var svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path"), d = "M-20 210", s = n * 7.3 + i * 2.1;
        svg.setAttribute("viewBox", "0 0 1200 200"); svg.setAttribute("preserveAspectRatio", "none"); svg.setAttribute("aria-hidden", "true");
        for (var x = -20; x <= 1220; x += 20) {             // hills like the ones in the world, one pair of waves per sheet
          var y = 26 + i * 48 + 24 * Math.sin(x * 0.0061 + s) + 15 * Math.sin(x * 0.0137 + s * 1.7) + 6 * Math.sin(x * 0.031 + s * 2.3);
          d += "L" + x + " " + y.toFixed(1);
        }
        path.setAttribute("d", d + "L1220 210Z"); path.setAttribute("fill", col);
        svg.appendChild(path); host.appendChild(svg);
        all.push({ el: svg, host: host, k: cols.length - 1 - i });
      });
    });
    if (calm || !all.length) return;
    var on = {}, tick = false;
    function place() {
      tick = false;
      all.forEach(function (a) {
        if (!a.host.seen) return;
        var t = (a.host.top - window.scrollY) / window.innerHeight - 0.5;   // 0 when the edge is mid-screen
        a.el.style.transform = "translate3d(" + (t * a.k * 26).toFixed(1) + "px," + (t * a.k * 20).toFixed(1) + "px,0)";
      });
    }
    var ask = function () { if (!tick && landing()) { tick = true; requestAnimationFrame(place); } };
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { e.target.seen = e.isIntersecting; e.target.top = e.boundingClientRect.top + window.scrollY; }); ask(); }, { rootMargin: "20% 0px" });
    $$(".edge").forEach(function (e) { io.observe(e); });
    window.addEventListener("scroll", ask, { passive: true });
  })();

  // ------------------------------------------------------------ 3. the scale
  // Every share is worth five likes, so a share on the left pan needs five likes on the right one to balance.
  (function scale() {
    var sec = $(".chapter--formula"), box = $(".scale"); if (!sec || !box) return;
    var panL = $(".scale-pan--l", box), panR = $(".scale-pan--r", box), loadL = $(".scale-load", panL), loadR = $(".scale-load", panR), said = $(".reading", sec);
    var beam = W.spring(0, 34, 0.24), swing = W.spring(0, 46, 0.12), swing2 = W.spring(0, 40, 0.12), on = [], likes = [], want = 0, wait = 0, touched = false;
    var SIZE = { 5: 0.72, 3: 0.6, 2: 0.52, 1: 0.44 };       // width of each weight on the pan, in pan widths
    var SEAT = [[0.5, 0], [0.24, 0.02], [0.74, 0.03], [0.38, -0.05], [0.64, -0.05]];
    var buttons = $$(".wt", sec);
    buttons.forEach(function (b) {
      var w = +b.getAttribute("data-w"), name = b.getAttribute("data-name"), moved = false;
      b.addEventListener("click", function (e) { if (moved) { moved = false; e.preventDefault(); return; } touched = true; toggle(b, w, name); });
      if (calm) return;
      var ghost = null, img = $("img", b), r0 = null;
      W.drag(img, {
        start: function (e) { if (b.getAttribute("aria-pressed") === "true") return false; r0 = img.getBoundingClientRect(); moved = false; },
        move: function (e, dx, dy) {
          if (!ghost) {
            if (Math.hypot(dx, dy) < 8) return;
            ghost = img.cloneNode(); ghost.className = "wt-fly"; ghost.style.width = r0.width + "px"; ghost.style.height = r0.height + "px"; document.body.appendChild(ghost); img.style.opacity = 0.16; moved = touched = true;
          }
          ghost.style.transform = "translate3d(" + (r0.left + dx).toFixed(0) + "px," + (r0.top + dy).toFixed(0) + "px,0) rotate(" + clamp(dx * 0.03, -10, 10).toFixed(1) + "deg)";
        },
        end: function (e, dx, dy) {
          if (!ghost) return;
          var g = ghost, p = panL.getBoundingClientRect(), x = r0.left + dx + r0.width / 2, y = r0.top + dy + r0.height * 0.6; ghost = null; img.style.opacity = "";
          var hit = x > p.left - 50 && x < p.right + 50 && y > p.top - 60 && y < p.bottom + 90;
          if (hit) { g.remove(); put(b, w, name, true); }
          else { g.style.transition = "transform .4s cubic-bezier(.3,1.3,.5,1)"; g.style.transform = "translate3d(" + r0.left + "px," + r0.top + "px,0)"; setTimeout(function () { g.remove(); }, 420); }
          setTimeout(function () { moved = false; }, 60);
        },
      });
    });
    function toggle(b, w, name) { if (b.getAttribute("aria-pressed") === "true") take(b); else put(b, w, name); }
    function put(b, w, name, thrown) {
      b.setAttribute("aria-pressed", "true");
      var im = document.createElement("img"), seat = SEAT[on.length % 5]; im.src = "/world/w" + w + ".webp"; im.alt = "";
      im.style.cssText = "position:absolute;width:" + SIZE[w] * 44 + "%;left:" + (seat[0] * 100 - SIZE[w] * 22) + "%;bottom:0;z-index:" + (seat[1] < 0 ? 3 : 1);
      loadL.appendChild(im);
      var from = thrown ? null : $("img", b).getBoundingClientRect(), to = im.getBoundingClientRect();
      on.push({ b: b, w: w, name: name, el: im, sy: seat[1], dx: from ? from.left - to.left : 0, dy: from ? from.top - to.top : -60, sc: from && to.width ? from.width / to.width : 1, t: calm ? 1 : 0, hit: false });
      want = total(); say(); L.wake();
    }
    function take(b) {
      for (var i = on.length; i--;) if (on[i].b === b) { on[i].el.remove(); on.splice(i, 1); }
      b.setAttribute("aria-pressed", "false"); want = total(); say(); L.wake();
    }
    function total() { return on.reduce(function (a, o) { return a + o.w; }, 0); }
    function say() {
      if (!on.length) { said.innerHTML = "Put one on the scale"; return; }
      var words = on.map(function (o) { return { Shares: "1 share", Saves: "1 save", Comments: "1 comment", Reach: "1 person reached", Likes: "1 like" }[o.name]; });
      said.innerHTML = "<b>" + words.join(" + ") + "</b> weigh" + (on.length > 1 ? "" : "s") + " as much as <b>" + want + (want > 1 ? " likes" : " like") + "</b>";
    }
    function dropLike() {
      var n = likes.length, im = document.createElement("img"), col = n % 4, row = Math.floor(n / 4); im.src = "/world/like.webp"; im.alt = "";
      im.style.cssText = "position:absolute;width:23%;left:" + (13 + col * 18 + (row % 2) * 6) + "%;bottom:0;z-index:" + (10 + row);
      loadR.appendChild(im); likes.push({ el: im, t: calm ? 1 : 0, y: row * 6.4 + (col % 2) * 1.2, hit: false, r: (Math.random() - 0.5) * 60 });
    }
    function frame(dt, t) {
      if (!landing()) return;
      var u = panL.offsetWidth;
      // likes follow: one at a time, so the beam has to work for its balance
      wait -= dt;
      if (likes.length < want && on.every(function (o) { return o.hit; }) && wait <= 0) { dropLike(); wait = calm ? 0 : 0.17; }
      if (likes.length > want && wait <= 0) { likes.pop().el.remove(); wait = 0.06; }
      var left = 0, right = 0;
      on.forEach(function (o) {
        o.t = Math.min(1, o.t + dt * 1.9);
        var e = smooth(o.t), arc = Math.sin(e * Math.PI) * -u * 0.5, k = mix(o.sc, 1, e);
        o.el.style.transform = "translate3d(" + (o.dx * (1 - e)).toFixed(1) + "px," + (o.dy * (1 - e) + arc - o.sy * u).toFixed(1) + "px,0) scale(" + k.toFixed(3) + ") rotate(" + (Math.sin(e * Math.PI) * -14).toFixed(1) + "deg)";
        if (o.t >= 0.97 && !o.hit) { o.hit = true; if (!calm) { beam.v -= o.w * 9; swing.v += 20; } }
        if (o.hit) left += o.w;
      });
      likes.forEach(function (c) {
        c.t = Math.min(1, c.t + dt * 2.6); var e = c.t * c.t;
        c.el.style.transform = "translate3d(0," + (-(1 - e) * u * 1.5 - c.y / 100 * u).toFixed(1) + "px,0) rotate(" + (c.r * (1 - e)).toFixed(1) + "deg)";
        if (c.t >= 1 && !c.hit) { c.hit = true; if (!calm) { beam.v += 7; swing2.v += 6; } }
        if (c.hit) right++;
      });
      beam.to = clamp((right - left) * 3.4, -12.5, 12.5);
      if (calm) beam.x = beam.to; else beam.step(dt);
      var a = beam.x * Math.PI / 180, R = 3 * u / 2.9;
      swing.to = swing2.to = 0; swing.v += -beam.v * dt * 1.6; swing2.v += -beam.v * dt * 1.6; swing.step(dt); swing2.step(dt);
      box.style.setProperty("--tilt", beam.x.toFixed(2) + "deg");
      panL.style.transform = "translate3d(" + (-R * Math.cos(a)).toFixed(1) + "px," + (-R * Math.sin(a)).toFixed(1) + "px,0) rotate(" + clamp(swing.x, -8, 8).toFixed(2) + "deg)";
      panR.style.transform = "translate3d(" + (R * Math.cos(a)).toFixed(1) + "px," + (R * Math.sin(a)).toFixed(1) + "px,0) rotate(" + clamp(swing2.x, -8, 8).toFixed(2) + "deg)";
      var busy = likes.length !== want || on.some(function (o) { return o.t < 1; }) || likes.some(function (c) { return c.t < 1; }) || !beam.still(0.02) || !swing.still(0.02) || !swing2.still(0.02);
      if (!busy || calm && likes.length === want) return false;
    }
    var L = W.loop(sec, frame);
    // the first share goes on by itself when the scale comes into view
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (es) { if (!es[0].isIntersecting) return; io.disconnect(); setTimeout(function () { if (!touched && !on.length) put(buttons[0], 5, "Shares"); }, calm ? 0 : 500); }, { threshold: 0.6 });
      io.observe($(".shelf", sec));
    } else put(buttons[0], 5, "Shares");
  })();

  // ------------------------------------------------------------ 4. the journey
  (function trip() {
    var sec = $(".chapter--routine"), view = $(".trip"); if (!sec || !view) return;
    var track = $(".trip-track", view), list = $(".steps-list", view), items = $$(".steps-list li", view), skies = $$(".trip-sky i", view), heads = items.map(function (li) { return $("h3", li); }), isles = items.map(function (li) { return $(".isle", li); });
    var shipEl = $(".trip-ship", view), ship = W.ship(shipEl), fx = W.canvas($(".trip-fx", view), 1.25), coins = W.coins();
    var upright = window.matchMedia("(max-width: 900px), (max-aspect-ratio: 1/1)"), w = 0, h = 0, len = 0, top = 0, span = 1, at = [], x = W.spring(0, 60, 1), last = 0, mx = 0, sw = 1, key = "";
    // the stamp waits over the pad on the third island, the lamps flash on the second
    var stamp = document.createElement("img"); stamp.className = "isle-stamp"; stamp.src = "/world/isle-stamp.webp"; stamp.alt = ""; stamp.loading = "lazy"; isles[2].appendChild(stamp);
    var flash = document.createElement("i"); flash.className = "isle-flash"; isles[1].appendChild(flash);
    var press = W.spring(0, 300, 0.42), blink = 0, hop = isles.map(function () { return W.spring(0, 120, 0.3); }), called = [false, false, false, false];
    function fit() {
      w = view.clientWidth; h = view.clientHeight; sw = shipEl.clientWidth;
      if (upright.matches) { len = list.scrollWidth - w; at = items.map(function (li) { return li.offsetLeft + li.offsetWidth / 2; }); }
      else { len = track.scrollWidth - w; at = items.map(function (li) { return list.offsetLeft + li.offsetLeft + li.offsetWidth / 2; }); }
      top = sec.getBoundingClientRect().top + window.scrollY; span = Math.max(1, sec.offsetHeight - window.innerHeight); fx.fit(); key = "";
    }
    function act(i) {                                        // what each island does when you tap it, or when the ship calls
      var b = isles[i].getBoundingClientRect(), a = view.getBoundingClientRect(), cx = b.left - a.left + b.width / 2, cy = b.top - a.top;
      hop[i].v -= 60;
      if (i === 0) coins.burst(cx, cy + b.height * 0.4, 8, { v: 420, r: 13 });
      if (i === 1) blink = 1;
      if (i === 2) { press.v = 0; press.x = -1; }
      if (i === 3) for (var n = 0; n < 12; n++) coins.burst(cx + (Math.random() - 0.5) * b.width * 0.42, cy + b.height * (0.16 + Math.random() * 0.22), 1, { v: 60, r: 12, g: 700, life: 1.6 });
      L.wake();
    }
    isles.forEach(function (el, i) { el.addEventListener("click", function () { act(i); }); });
    function frame(dt, t) {
      if (!landing()) return;
      var up = upright.matches, far = up ? list.scrollLeft : clamp((window.scrollY - top) / span, 0, 1) * len;
      if (up) x.x = far; else { x.to = far; x.step(dt); if (Math.abs(x.x - far) > w) x.x = far; }
      var X = x.x, v = (X - last) / Math.max(dt, 0.008); last = X;
      if (!up) track.style.transform = "translate3d(" + (-X).toFixed(1) + "px,0,0)";
      // where we are: 0 at the first island, 3 at the last
      var c = X + w / 2, s = 0;
      for (var i = 0; i < 4; i++) { if (c >= at[i]) s = i + (i < 3 ? clamp((c - at[i]) / (at[i + 1] - at[i]), 0, 1) : 0); }
      if (c < at[0]) s = Math.max(-1, (c - at[0]) / w);
      skies.forEach(function (el, n) { var o = n === 0 ? 1 : clamp(1 - Math.abs(s - n) * 1.25 + (s > n && n === 3 ? 1 : 0), 0, 1); if (n && s > n) o = Math.max(o, clamp(1.6 - (s - n) * 1.6, 0, 1)); if (el.o !== o) { el.o = o; el.style.opacity = o.toFixed(3); } });
      items.forEach(function (li, n) {
        var d = (at[n] - c) / w; if (Math.abs(d) > 1.2) return;
        heads[n].style.setProperty("--hx", (d * w * -0.24).toFixed(1) + "px");
        hop[n].step(dt);
        isles[n].style.transform = "translate3d(" + (d * w * 0.05).toFixed(1) + "px," + (Math.sin(t * 0.8 + n * 1.7) * 9 + hop[n].x).toFixed(1) + "px,0) rotate(" + (Math.sin(t * 0.6 + n) * 0.8 + d * -3).toFixed(2) + "deg)";
        if (!called[n] && Math.abs(d) < 0.16) { called[n] = true; act(n); }
        if (Math.abs(d) > 0.9) called[n] = false;
      });
      press.to = 0; press.step(dt);
      stamp.style.transform = "translate3d(0," + (press.x * 26 - (press.x < -0.02 ? 0 : 0)).toFixed(1) + "%,0) rotate(" + (press.x * -7).toFixed(1) + "deg)";
      if (blink > 0) { blink = Math.max(0, blink - dt * 1.7); flash.style.opacity = (blink > 0.72 ? 1 : blink > 0.6 ? 0.2 : blink * 1.2).toFixed(2); }
      // the airship: ahead of the reader, up and down with the islands, nose toward where it is going
      if (ship.ready) {
        var bob = Math.sin(t * 1.1) * 8, wave = Math.cos(s * Math.PI * 2), sx, sy;
        if (up) { sx = w * (0.76 - 0.1 * wave); sy = h * 0.3 - wave * 22 + bob; var li = items[clamp(Math.round(s), 0, 3)]; sy = list.offsetTop + Math.min(w, h) * (h < 700 ? 0.4 : 0.15) + bob - wave * 14; }
        else { sx = w * (0.74 - 0.12 * wave) + mx * 26; sy = h * (0.2 - 0.05 * wave) + bob; }
        ship.yaw += (clamp(-26 + clamp(v * 0.012, -30, 22), -60, 12) - ship.yaw) * Math.min(1, dt * 5);
        ship.tilt += (clamp(Math.sin(s * Math.PI * 2) * 5 + v * 0.0016, -11, 11) - ship.tilt) * Math.min(1, dt * 5);
        ship.speed = 1 + Math.min(2, Math.abs(v) / 900);
        shipEl.style.transform = "translate3d(" + (sx - sw / 2).toFixed(1) + "px," + (sy - sw * 0.3).toFixed(1) + "px,0)";
        ship.draw(dt);
      }
      fx.clear();
      if (coins.all.length) { coins.step(dt, h * 0.96); coins.draw(fx.g); }
      if (calm) return false;
    }
    var L = W.loop(view, frame);
    if (fine.matches) view.addEventListener("pointermove", function (e) { mx = e.clientX / w - 0.5; }, { passive: true });
    window.addEventListener("resize", function () { fit(); L.wake(); });
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); fit(); ship.load(); } }, { rootMargin: "150% 0px" }); io.observe(sec);
    window.addEventListener("load", fit); fit();
  })();

  // ------------------------------------------------------------ 5. the banners
  // The words are written once on a strip, then drawn in thin slices that ride a wave: cloth in the wind.
  (function band() {
    var sec = $(".band"), cv = $(".band-cloth"); if (!sec || !cv) return;
    var c = W.canvas(cv, 1.5), shipEl = $(".band-ship"), ship = W.ship(shipEl), strips = [], run = 0, last = window.scrollY, gust = 0, dir = 1, sw = 1;
    new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { sec.classList.add("in"); ship.load(); } }); }, { threshold: 0.15 }).observe(sec);
    function strip(text, font, ink, cloth, edge, H) {
      var s = document.createElement("canvas"), g = s.getContext("2d"), k = c.k; g.font = font;
      var wide = Math.ceil(g.measureText(text).width); s.width = wide * k; s.height = H * k; g.setTransform(k, 0, 0, k, 0, 0); g.font = font;
      g.fillStyle = cloth; g.fillRect(0, 0, wide, H); g.fillStyle = edge; g.fillRect(0, 0, wide, 4); g.fillRect(0, H - 4, wide, 4); g.globalAlpha = 0.6; g.fillRect(0, 9, wide, 1.5); g.fillRect(0, H - 10.5, wide, 1.5); g.globalAlpha = 1;
      g.fillStyle = ink; g.textBaseline = "alphabetic"; g.fillText(text, 0, H * 0.72);
      return { cv: s, w: wide, h: H };
    }
    function make() {
      c.fit(); var H = Math.min(c.h * 0.29, c.w * 0.135, 200); if (c.w < 760) H = c.w * 0.25; sw = shipEl.clientWidth;
      strips = [
        strip(cv.getAttribute("data-a"), "italic 400 " + H * 0.74 + "px 'Instrument Serif'", "#ffe9b0", "#07573c", "#ffd667", H),
        strip(cv.getAttribute("data-b").toUpperCase(), "900 " + H * 0.6 + "px Archivo", "#0b3a2a", "#fff3d4", "#c8462f", H * 0.92)];
    }
    function cloth(g, S, x0, x1, yAt, off, t, amp, back) {
      var step = c.w < 760 ? 5 : 7;
      for (var x = x0; x < x1; x += step) {
        var y = yAt(x), slope = (yAt(x + step) - y) / step, u = (((x + off) % S.w) + S.w) % S.w, ww = Math.min(step + 0.6, S.w - u);
        g.drawImage(S.cv, u * c.k, 0, Math.max(1, ww * c.k), S.cv.height, x, y, step + 0.6, S.h);
        if (ww < step) g.drawImage(S.cv, 0, 0, (step - ww) * c.k + 1, S.cv.height, x + ww, y, step - ww + 0.6, S.h);
        var sh = clamp(slope * 1.15, -0.5, 0.5); g.fillStyle = sh > 0 ? "rgba(40,16,0," + sh.toFixed(3) + ")" : "rgba(255,250,225," + (-sh * 0.62).toFixed(3) + ")"; g.fillRect(x, y, step + 0.6, S.h);
      }
    }
    function frame(dt, t) {
      if (!landing()) return;
      var y = window.scrollY, dy = y - last; last = y; if (dy) dir = dy > 0 ? 1 : -1;
      gust += (Math.min(1, Math.abs(dy) / 60) - gust) * Math.min(1, dt * 4);
      run += dir * (46 + gust * 900) * dt;
      var g = c.g, w = c.w, h = c.h, small = w < 760, A = (small ? 13 : 24) * (1 + gust * 0.9), end = small ? w * 0.6 : w * 0.7;
      c.clear();
      if (!strips.length) return;
      var S1 = strips[0], S2 = strips[1];
      var y2 = function (x) { return h * (small ? 0.44 : 0.43) - x * 0.03 + Math.sin(x * 0.0062 + t * 1.5) * A * 0.9 + Math.sin(x * 0.013 + t * 2.4) * A * 0.3; };
      cloth(g, S2, -10, w + 10, y2, -run * 0.8, t);
      var y1 = function (x) { var f = clamp((end - x) / w, 0, 1); return h * 0.13 + Math.sin(x * 0.0068 - t * 1.9) * A * (0.35 + f) + (end - x) * 0.09 + Math.sin(x * 0.017 - t * 3.1) * A * 0.22; };
      if (ship.ready) {
        var X = end + sw * 0.36, Y = y1(end) + S1.h * 0.5 - sw * 0.33 + Math.sin(t * 1.2) * 5;
        ship.yaw += (-14 - gust * 16 - ship.yaw) * Math.min(1, dt * 4); ship.tilt = -4 + Math.sin(t * 0.9) * 1.6 - gust * 4 * dir; ship.speed = 1.2 + gust * 2;
        shipEl.style.transform = "translate3d(" + (X - sw * 0.28).toFixed(1) + "px," + Y.toFixed(1) + "px,0)";
        ship.draw(dt);
        var q = ship.at("tow");
        if (q) { g.strokeStyle = "#7a4a10"; g.lineWidth = 2; [0.08, 0.92].forEach(function (k) { g.beginPath(); g.moveTo(end, y1(end) + S1.h * k); g.lineTo(X - sw * 0.28 + q[0], Y + q[1]); g.stroke(); }); }
      }
      cloth(g, S1, -10, end, y1, -run, t);
      if (calm) return false;
    }
    var L = W.loop(sec, frame);
    if (document.fonts && document.fonts.load) Promise.all([document.fonts.load("italic 400 80px 'Instrument Serif'"), document.fonts.load("900 80px Archivo")]).then(function () { make(); L.wake(); }, make); else make();
    window.addEventListener("resize", function () { make(); L.wake(); });
  })();

  // ------------------------------------------------------------ 6. the desk
  (function desk() {
    var sec = $(".chapter--label"), box = $(".desk"), lamp = $(".desk-lamp"), lit = $(".desk-lit"), glow = $(".desk-glow"), rows = $$(".rx-label dl > div"); if (!sec || !lamp || calm) return;
    var x = W.spring(0, 42, 0.9), y = W.spring(0, 42, 0.9), R = 800, geo = null, over = false, held = -1, idle = 0, spot = -1;
    function fit() { var a = box.getBoundingClientRect(); R = Math.max(420, Math.min(1000, a.width * 0.62)); sec.style.setProperty("--lr", R + "px"); lamp.classList.remove("on"); var b = lit.getBoundingClientRect(); geo = { w: b.width, h: b.height, x: b.left - a.left, y: b.top - a.top, W: a.width, H: a.height }; lamp.classList.add("on"); lit.style.width = b.width + "px"; }
    function aim(i) { var q = rows[i].getAttribute("data-lamp").split(" "); x.to = geo.x + geo.w * q[0] / 100; y.to = geo.y + geo.h * q[1] / 100; rows.forEach(function (r, n) { r.classList.toggle("lit", n === i); }); spot = i; }
    rows.forEach(function (r, i) {
      r.addEventListener("pointerenter", function () { held = i; aim(i); L.wake(); });
      r.addEventListener("pointerleave", function () { held = -1; idle = 0; });
    });
    sec.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse" || e.target.closest(".rx-label")) return;
      var a = box.getBoundingClientRect(); over = true; idle = 0; x.to = e.clientX - a.left; y.to = e.clientY - a.top;
      var best = -1, d0 = geo.w * 0.11;
      rows.forEach(function (r, i) { var q = r.getAttribute("data-lamp").split(" "), d = Math.hypot(geo.x + geo.w * q[0] / 100 - x.to, geo.y + geo.h * q[1] / 100 - y.to); if (d < d0) { d0 = d; best = i; } });
      if (best !== spot) { spot = best; rows.forEach(function (r, n) { r.classList.toggle("lit", n === best); }); }
    }, { passive: true });
    sec.addEventListener("pointerleave", function () { over = false; idle = 0; });
    box.addEventListener("pointerdown", function (e) { if (e.pointerType === "mouse") return; var a = box.getBoundingClientRect(); x.to = e.clientX - a.left; y.to = e.clientY - a.top; idle = -3; }, { passive: true });
    function frame(dt) {
      if (!landing()) return;
      if (!geo) { fit(); aim(0); x.x = x.to; y.x = y.to; }
      idle += dt;
      if (held < 0 && !over && idle > 2.6) { idle = 0; aim((spot + 1) % rows.length); }      // left alone, it looks over the rules one by one
      x.step(dt); y.step(dt);
      var X = x.x - R / 2, Y = y.x - R / 2;
      lamp.style.transform = glow.style.transform = "translate3d(" + X.toFixed(1) + "px," + Y.toFixed(1) + "px,0)";
      lit.style.transform = "translate3d(" + (geo.x - X).toFixed(1) + "px," + (geo.y - Y).toFixed(1) + "px,0)";
    }
    var L = W.loop(sec, frame);
    window.addEventListener("resize", function () { geo = null; L.wake(); });
  })();

  // ------------------------------------------------------------ 7. where the hands meet: coins
  (function met() {
    var sec = $(".chapter--handover"), cv = $(".handover-fx"), spark = $(".handover-spark"); if (!sec || !cv || calm) return;
    var c = W.canvas(cv, 1.25), coins = W.coins(), was = false;
    var L = W.loop(sec, function (dt) {
      var now = sec.classList.contains("is-met");
      if (now && !was) { var b = spark.getBoundingClientRect(), a = cv.getBoundingClientRect(); coins.burst(b.left - a.left, b.top - a.top, 42, { v: 760, spread: 6.3, r: Math.min(20, c.w * 0.014 + 8), life: 2.8 }); }
      was = now;
      if (!coins.all.length) { if (c.dirty) { c.clear(); c.dirty = false; } return; }
      c.dirty = true; c.clear(); coins.step(dt, c.h + 60); coins.draw(c.g);
    });
  })();

  // ------------------------------------------------------------ 8. the landing
  (function landingScene() {
    var sec = $(".chapter--cta"), world = $(".cta-world"); if (!sec || !world) return;
    var shipEl = $(".cta-ship"), ship = W.ship(shipEl), cv = $(".cta-coins"), c = W.canvas(cv, 1.5), stars = W.canvas($(".cta-stars"), 1.5);
    var lands = { back: $(".land--back", world), mid: $(".land--mid", world), front: $(".land--front", world) }, mx = 0, sx = W.spring(0, 14, 0.9), pile = [], poured = false, hold = null, still = 0, w = 0, h = 0, seen = false;
    function load() {
      var kind = window.innerWidth <= window.innerHeight ? "t" : "w";
      ["back", "mid", "front"].forEach(function (n) { W.picture(kind + "-night-" + n).then(function (i) { lands[n].firstElementChild.style.backgroundImage = 'url("' + i.src + '")'; }, function () {}); });
      ship.load();
    }
    function sky() {
      stars.fit(); stars.clear(); var r = 77, g = stars.g, rnd = function () { r = (r * 16807) % 2147483647; return r / 2147483647; };
      for (var i = 0; i < stars.w * stars.h / 4600; i++) { var z = rnd(), x = rnd() * stars.w, y = rnd() * stars.h; g.globalAlpha = (0.25 + z * 0.75) * (1 - y / stars.h * 0.8); g.fillStyle = z > 0.86 ? "#ffe6a0" : "#eaf6ff"; g.beginPath(); g.arc(x, y, 0.5 + z * z * 1.6, 0, 7); g.fill(); }
      g.globalAlpha = 1;
    }
    // coins with weight: circles that fall, knock into each other and can be picked up and thrown
    function pour() {
      if (poured) return; poured = true;
      var n = w < 760 ? 26 : 46;
      function drop(i) {
        var r = (w < 760 ? 19 : 25) + Math.random() * (w < 760 ? 9 : 14);
        pile.push({ x: w * (0.5 + (Math.random() - 0.5) * (calm ? 0.9 : 0.5)), y: calm ? h - 40 - i * 9 : -40 - Math.random() * 60, vx: calm ? 0 : (Math.random() - 0.5) * 320, vy: 80, r: r, a: Math.random() * 24, w: 0, z: 0 });
      }
      for (var i = 0; i < n; i++) if (calm) drop(i); else (function (i) { setTimeout(function () { drop(i); L.wake(); }, i * 55); })(i);
      if (calm) for (var k = 0; k < 260; k++) physics(1 / 60);       // no falling for people who ask for less motion: the pile is just there
    }
    function physics(dt) {
      var n = pile.length, floor = h - 3, i, j, k, s;
      for (s = 0; s < 3; s++) {
        var d = dt / 3;
        for (i = 0; i < n; i++) {
          var p = pile[i];
          if (hold && hold.p === p) { p.vx = (hold.x - p.x) * 16; p.vy = (hold.y - p.y) * 16; } else p.vy += 1500 * d;
          p.x += p.vx * d; p.y += p.vy * d; p.vx *= 1 - 0.25 * d; p.w = p.vx / p.r;
          if (p.y > floor - p.r) { p.y = floor - p.r; if (p.vy > 0) p.vy *= -0.24; p.vx *= 1 - 3 * d; }
          if (p.x < p.r) { p.x = p.r; p.vx = Math.abs(p.vx) * 0.5; } if (p.x > w - p.r) { p.x = w - p.r; p.vx = -Math.abs(p.vx) * 0.5; }
          p.a += p.w * d * 3.8;
        }
        for (k = 0; k < 2; k++) for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) {
          var a = pile[i], b = pile[j], dx = b.x - a.x, dy = b.y - a.y, R = a.r + b.r, q = dx * dx + dy * dy;
          if (q >= R * R || q === 0) continue;
          q = Math.sqrt(q); var nx = dx / q, ny = dy / q, o = (R - q) / 2, rv = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
          a.x -= nx * o; a.y -= ny * o; b.x += nx * o; b.y += ny * o;
          if (rv < 0) { rv *= 0.62; a.vx += nx * rv; a.vy += ny * rv; b.vx -= nx * rv; b.vy -= ny * rv; }
        }
      }
    }
    function hit(e) { var b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; for (var i = pile.length; i--;) { var p = pile[i]; if (Math.hypot(p.x - x, p.y - y) < p.r * 1.15) return { p: p, x: x, y: y }; } return null; }
    cv.addEventListener("pointerdown", function (e) { hold = hit(e); if (!hold) return; e.preventDefault(); cv.classList.add("grabbing"); try { cv.setPointerCapture(e.pointerId); } catch (x) {} L.wake(); });
    cv.addEventListener("touchstart", function (e) { var t = e.touches[0]; if (t && hit(t)) e.preventDefault(); }, { passive: false });     // a finger on a coin moves the coin, anywhere else it scrolls
    cv.addEventListener("pointermove", function (e) { if (hold) { var b = cv.getBoundingClientRect(); hold.x = e.clientX - b.left; hold.y = e.clientY - b.top; } else if (e.pointerType === "mouse") cv.classList.toggle("grab", !!hit(e)); });
    ["pointerup", "pointercancel"].forEach(function (n) { window.addEventListener(n, function () { hold = null; cv.classList.remove("grabbing"); }); });
    function fit() { w = sec.clientWidth; h = cv.clientHeight; c.fit(); sky(); }
    function frame(dt, t) {
      if (!landing()) return;
      var b = sec.getBoundingClientRect(), H = window.innerHeight, p = calm ? 1 : clamp((H - b.top) / (b.height * 0.86), 0, 1), e = 1 - Math.pow(1 - ramp(p, 0.2, 0.98), 2), tall = w <= H, sw = shipEl.clientWidth;
      if (p > 0.82) pour();
      sx.to = mx; sx.step(dt);
      lands.back.style.transform = "translate3d(" + (-sx.x * w * 0.008).toFixed(1) + "px," + ((1 - p) * H * 0.1).toFixed(1) + "px,0)";
      lands.mid.style.transform = "translate3d(" + (-sx.x * w * 0.02).toFixed(1) + "px," + ((1 - p) * H * 0.2).toFixed(1) + "px,0)";
      lands.front.style.transform = "translate3d(" + (-sx.x * w * 0.045).toFixed(1) + "px," + ((1 - p) * H * 0.34 + (tall ? H * -0.06 : 0)).toFixed(1) + "px,0) scale(" + (tall ? 1.1 : 1.03) + ")";
      // it comes in from the left, high and small, and settles over the valley
      var X = mix(-0.2, 0.5, e) * w + sx.x * 24, Y = mix(0.16, tall ? 0.5 : 0.52, Math.pow(e, 1.4)) * b.height + (calm ? 0 : Math.sin(t * 1.1) * 7), k = mix(0.45, 1, e);
      ship.yaw = mix(4, -26, e) + sx.x * -22; ship.tilt = mix(9, 0, e) + (calm ? 0 : Math.sin(t * 0.8) * 1.2); ship.speed = mix(2.4, 0.9, e);
      shipEl.style.transform = "translate3d(" + (X - sw / 2).toFixed(1) + "px," + (Y - sw * 0.38).toFixed(1) + "px,0) scale(" + k.toFixed(3) + ")"; ship.draw(dt);
      if (pile.length) { physics(dt); c.clear(); for (var i = 0; i < pile.length; i++) W.coin(c.g, pile[i].x, pile[i].y, pile[i].r, pile[i].a); }
      if (calm && !hold && (still += dt) > 8) return false;
    }
    var L = W.loop(sec, frame);
    if (fine.matches) sec.addEventListener("pointermove", function (e) { mx = e.clientX / w - 0.5; }, { passive: true });
    window.addEventListener("resize", function () { fit(); L.wake(); });
    new IntersectionObserver(function (es, io) { if (es[0].isIntersecting) { io.disconnect(); fit(); load(); } }, { rootMargin: "120% 0px" }).observe(sec);
  })();
})();
