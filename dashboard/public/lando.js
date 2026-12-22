// Round 5 motion, after landonorris.com and skylrk.com. Decoration only: nothing here changes what any link,
// button, form or page does, and if this file fails the site works exactly as before.
//  - tidies the branded loader away once it has played (the loader itself is CSS only)
//  - "declassified" headings: solid bars per word wipe away to leave the type (Lando)
//  - the hero lens: a soft circle follows the mouse and uncovers the engraved watermark under the paper (Lando)
//  - the marquee band: two giant rows that slide with scroll, and a signature that writes itself (Lando)
//  - the aura: a soft glow behind the capsule that leans toward the mouse and warms as you scroll (SKYLRK)
//  - the orbit: coins, capsules and post cards floating round the closing title, with depth blur (SKYLRK)
// People who ask their device for less motion get still versions of all of it.
(function () {
  "use strict";
  var body = document.body;
  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  var small = window.matchMedia("(max-width: 759px)");
  var still = function () { return reduce.matches; };
  var onLanding = function () { return body.classList.contains("landing"); };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var hasIO = "IntersectionObserver" in window;

  // ------------------------------------------------------------ 0. loader
  var loader = document.querySelector(".loader");
  if (loader) {
    var drop = function () { if (loader.isConnected) loader.remove(); root.classList.add("loader-done"); };
    if (!root.classList.contains("loader-on")) drop();
    else {
      loader.addEventListener("animationend", function (e) { if (e.target === loader) drop(); });
      setTimeout(drop, 4200);
    }
  }

  // ------------------------------------------------------------ 1. declassified headings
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
  if (hasIO && !still()) {
    var heads = document.querySelectorAll("main.hero h2:not([data-words])");
    var headIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("wbars-in"); headIO.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -14% 0px", threshold: 0.2 });
    Array.prototype.forEach.call(heads, function (h) {
      splitWords(h);
      h.classList.add("wbars");
      headIO.observe(h);
    });
  }

  // ------------------------------------------------------------ 2. the hero lens
  var hero = document.querySelector(".chapter--hero");
  var lens = document.querySelector(".hero-lens");
  if (hero && lens && !still()) {
    var lx = 0, ly = 0, tx = 0, ty = 0, lr = 0, tr = 0, inside = false, pressed = false, lensRun = false;
    var lensFrame = function () {
      lx = lerp(lx, tx, 0.18); ly = lerp(ly, ty, 0.18); lr = lerp(lr, tr, 0.14);
      lens.style.setProperty("--lx", lx.toFixed(1) + "px");
      lens.style.setProperty("--ly", ly.toFixed(1) + "px");
      lens.style.setProperty("--lr", lr.toFixed(1) + "px");
      if (Math.abs(lx - tx) + Math.abs(ly - ty) + Math.abs(lr - tr) > 0.6) requestAnimationFrame(lensFrame);
      else { lensRun = false; if (tr === 0) lens.classList.remove("on"); }
    };
    var kick = function () { if (!lensRun) { lensRun = true; requestAnimationFrame(lensFrame); } };
    hero.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse" || !fine.matches || !onLanding()) return;
      var b = lens.getBoundingClientRect();
      tx = e.clientX - b.left; ty = e.clientY - b.top;
      if (!inside) { inside = true; if (lr < 2) { lx = tx; ly = ty; } }
      tr = pressed ? 260 : 170;
      lens.classList.add("on");
      kick();
    }, { passive: true });
    hero.addEventListener("pointerleave", function () { inside = false; tr = 0; kick(); });
    hero.addEventListener("pointerdown", function (e) { if (e.pointerType === "mouse" && inside) { pressed = true; tr = 260; kick(); } });
    window.addEventListener("pointerup", function () { pressed = false; if (inside) { tr = 170; kick(); } });
  }

  // ------------------------------------------------------------ 3. the marquee band
  var band = document.querySelector(".band");
  if (band) {
    var rows = band.querySelectorAll(".band-track");
    var offset = 0, lastY = window.scrollY, bandRun = false, bandOn = false, wide = [];
    window.addEventListener("resize", function () { wide = []; }, { passive: true });
    var bandFrame = function () {
      if (!bandOn || !onLanding()) { bandRun = false; return; }
      var y = window.scrollY, dy = y - lastY;
      lastY = y;
      offset += 0.55 + Math.min(40, Math.abs(dy)) * 0.6;
      Array.prototype.forEach.call(rows, function (t, i) {
        var w = wide[i] || (wide[i] = t.scrollWidth / 2 || 1);
        var x = offset % w;
        t.style.transform = "translate3d(" + (i % 2 ? x - w : -x).toFixed(1) + "px,0,0)";
      });
      requestAnimationFrame(bandFrame);
    };
    if (hasIO) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          bandOn = e.isIntersecting;
          if (bandOn) {
            wide = [];
            band.classList.add("in");
            if (!still() && !bandRun) { bandRun = true; lastY = window.scrollY; requestAnimationFrame(bandFrame); }
          }
        });
      }, { threshold: 0.15 }).observe(band);
    } else band.classList.add("in");
  }

  // ------------------------------------------------------------ 4. the aura
  // The glow is drawn small on a canvas, blurred once there, and stretched: the same soft light as the CSS version
  // (which stays for reduced motion), without asking the browser to blur a page-sized circle on every frame.
  function auraPainter(host) {
    var cv = document.createElement("canvas"), N = 96, PAD = 120, seen = "";
    var g = cv.getContext && cv.getContext("2d");
    if (!g || !g.createImageData) return null;
    cv.width = cv.height = N;
    var turn = document.createElement("b");   // this one breathes and turns; the picture inside is stretched only once
    turn.appendChild(cv);
    host.appendChild(turn);
    host.classList.add("drawn");
    // it turns less than 3 degrees a second, so 15 small steps a second look the same as 60 and leave the rest of the page more room
    var an = null;
    setInterval(function () {
      if (document.hidden || !onLanding()) return;
      if (!an || an.playState === "idle") an = turn.getAnimations ? turn.getAnimations().filter(function (x) { return x.animationName === "aura"; })[0] : null;
      if (!an) return;
      if (an.playState === "running") an.pause();
      an.currentTime = performance.now();
    }, 66);
    var a = new Float32Array(N * N * 4), b = new Float32Array(N * N * 4), img = g.createImageData(N, N);
    // one blurred pass along rows, written turned, so two passes blur both ways
    function pass(from, to, k, r) {
      for (var y = 0; y < N; y++) for (var x = 0; x < N; x++) {
        var c0 = 0, c1 = 0, c2 = 0, c3 = 0;
        for (var i = -r; i <= r; i++) {
          var q = x + i; if (q < 0 || q >= N) continue;
          var o = (y * N + q) * 4, w = k[i + r];
          c0 += from[o] * w; c1 += from[o + 1] * w; c2 += from[o + 2] * w; c3 += from[o + 3] * w;
        }
        var t = (x * N + y) * 4;
        to[t] = c0; to[t + 1] = c1; to[t + 2] = c2; to[t + 3] = c3;
      }
    }
    return function (warm) {
      var S = host.offsetWidth; if (!S) return;
      var step = Math.round(warm * 60) / 60, key = S + "/" + step;
      if (key === seen) return;
      seen = key;
      var px = (S + PAD * 2) / N;
      // [centre x, centre y, r, g, b, strength, where it ends], top layer first, as in style.css
      var lights = [[0.42 + step * 0.1, 0.46, 61, 187, 132, 0.55 - step * 0.25, 0.46], [0.62, 0.6, 242, 201, 76, 0.28 + step * 0.3, 0.5], [0.5, 0.5, 255, 255, 255, 0.35, 0.62]]
        .map(function (l) { return l.concat(Math.hypot(Math.max(l[0], 1 - l[0]), Math.max(l[1], 1 - l[1])) * l[6]); });
      for (var y = 0; y < N; y++) for (var x = 0; x < N; x++) {
        var u = ((x + 0.5) * px - PAD) / S, v = ((y + 0.5) * px - PAD) / S;
        var edge = clamp((0.5 - Math.hypot(u - 0.5, v - 0.5)) * S / px + 0.5, 0, 1), left = edge, r = 0, gr = 0, bl = 0;
        for (var n = 0; n < 3 && edge; n++) {
          var l = lights[n], al = l[5] * Math.max(0, 1 - Math.hypot(u - l[0], v - l[1]) / l[7]) * left;
          r += l[2] * al; gr += l[3] * al; bl += l[4] * al; left -= al;
        }
        var o = (y * N + x) * 4;
        a[o] = r; a[o + 1] = gr; a[o + 2] = bl; a[o + 3] = edge - left;
      }
      var sd = 40 / px, rad = Math.ceil(sd * 3), k = [], sum = 0;
      for (var i = -rad; i <= rad; i++) { var w = Math.exp(-i * i / (2 * sd * sd)); k.push(w); sum += w; }
      k = k.map(function (z) { return z / sum; });
      pass(a, b, k, rad); pass(b, a, k, rad);
      for (var p = 0; p < a.length; p += 4) {
        var f = a[p + 3];
        img.data[p] = f ? a[p] / f : 0; img.data[p + 1] = f ? a[p + 1] / f : 0; img.data[p + 2] = f ? a[p + 2] / f : 0; img.data[p + 3] = f * 255;
      }
      g.putImageData(img, 0, 0);
    };
  }
  var aura = document.querySelector(".aura");
  if (aura && !still()) {
    var ax = 0, ay = 0, atx = 0, aty = 0, warm = 0, auraRun = false, paint = auraPainter(aura);
    var auraFrame = function () {
      ax = lerp(ax, atx, 0.06); ay = lerp(ay, aty, 0.06);
      var story = window.__rxtStory;
      var w = story && story.ready ? clamp(story.pos / 5, 0, 1) : 0;
      warm = lerp(warm, w, 0.08);
      aura.style.setProperty("--ax", ax.toFixed(1) + "px");
      aura.style.setProperty("--ay", ay.toFixed(1) + "px");
      if (paint) paint(warm); else aura.style.setProperty("--warm", warm.toFixed(3));
      if (Math.abs(ax - atx) + Math.abs(ay - aty) + Math.abs(warm - w) * 100 > 0.5) requestAnimationFrame(auraFrame);
      else auraRun = false;
    };
    var auraKick = function () { if (!auraRun && onLanding()) { auraRun = true; requestAnimationFrame(auraFrame); } };
    document.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse") return;
      atx = (e.clientX / window.innerWidth - 0.5) * 90;
      aty = (e.clientY / window.innerHeight - 0.5) * 70;
      auraKick();
    }, { passive: true });
    window.addEventListener("scroll", auraKick, { passive: true });
    window.addEventListener("resize", auraKick, { passive: true });
    auraKick();
  }

  // ------------------------------------------------------------ 5. the orbit
  var orbit = document.querySelector(".orbit");
  var cta = document.querySelector(".chapter--cta");
  if (orbit && cta) {
    var kinds = ["coin", "capsule", "card", "coin", "card", "capsule"];
    var count = small.matches ? 7 : 12;
    var items = [];
    for (var i = 0; i < count; i++) {
      var el = document.createElement("span");
      var kind = kinds[i % kinds.length];
      el.className = "orb orb--" + kind;
      el.innerHTML = kind === "coin" ? "<i>₹</i>" : kind === "card" ? "<i></i>" : "";
      orbit.appendChild(el);
      items.push({ el: el, a: (i / count) * Math.PI * 2, lift: (i % 3 - 1) * 0.34 + (i % 2 ? 0.12 : -0.12), spin: (i * 47) % 360 });
    }
    var angle = 0, vel = 0.0026, dragging = false, dragX = 0, orbitOn = false, orbitRun = false, t0 = performance.now();
    var place = function (now) {
      var rect = orbit.getBoundingClientRect();
      var rx = rect.width * 0.46, ry = rect.height * 0.32;
      var blur = !small.matches;
      items.forEach(function (it, k) {
        var a = it.a + angle;
        var z = Math.sin(a);                 // -1 back, 1 front
        var depth = (z + 1) / 2;
        var bob = Math.sin(now / 1400 + k) * 8;
        var x = Math.cos(a) * rx;
        var y = it.lift * ry + z * ry * 0.18 + bob;
        var s = 0.55 + depth * 0.6;
        it.el.style.transform = "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px,0) scale(" + s.toFixed(3) + ") rotate(" + (it.spin + a * 18).toFixed(1) + "deg)";
        it.el.style.opacity = (0.28 + depth * 0.72).toFixed(3);
        it.el.style.zIndex = String(Math.round(depth * 100));
        if (blur) it.el.style.filter = "blur(" + ((1 - depth) * 5).toFixed(2) + "px)";
      });
    };
    var orbitFrame = function (now) {
      if (!orbitOn || !onLanding()) { orbitRun = false; return; }
      if (!dragging) vel = lerp(vel, 0.0026, 0.02);
      angle += vel * Math.min(3, (now - t0) / 16.7);
      t0 = now;
      place(now);
      requestAnimationFrame(orbitFrame);
    };
    place(performance.now());
    if (!still()) {
      if (hasIO) {
        new IntersectionObserver(function (entries) {
          entries.forEach(function (e) {
            orbitOn = e.isIntersecting;
            if (orbitOn && !orbitRun) { orbitRun = true; t0 = performance.now(); requestAnimationFrame(orbitFrame); }
          });
        }, { threshold: 0.05 }).observe(cta);
      }
      // drag the orbit round with the mouse (links and buttons keep their normal clicks)
      cta.addEventListener("pointerdown", function (e) {
        if (e.pointerType !== "mouse" || e.button !== 0 || e.target.closest("a, button")) return;
        dragging = true; dragX = e.clientX; cta.classList.add("orbit-drag");
      });
      window.addEventListener("pointermove", function (e) {
        if (!dragging) return;
        var dx = e.clientX - dragX; dragX = e.clientX;
        vel = clamp(dx * 0.0016, -0.06, 0.06);
      }, { passive: true });
      window.addEventListener("pointerup", function () { if (dragging) { dragging = false; cta.classList.remove("orbit-drag"); } });
    }
    window.addEventListener("resize", function () { place(performance.now()); });
  }
})();
