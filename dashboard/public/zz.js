var ZZ_ROOTS = []; (function () { var a = Element.prototype.attachShadow; Element.prototype.attachShadow = function (o) { var r = a.call(this, o); ZZ_ROOTS.push(r); return r; }; })();
// TEMPORARY test page (never shipped): the site in frames of any size, each with a list of things to do.
//   /zz?a=<frame>&b=<frame>   a frame is settings with ; between them (url-encoded)
//   p=land|app  h=#/posts  w=1440  hh=900  z=.5  t=light  calm=1  touch=1  wait=1400  do=step:arg:arg,step
// The pages are written into the frames in place, so the site's own security header stays exactly as it is.
(async function () {
  var Q = new URLSearchParams(location.search), jobs = [], x = 0, y = 0, row = 0, wide = +(Q.get("W") || innerWidth);
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  async function till(fn, ms) { for (var t = 0; t < (ms || 6000); t += 50) { try { var v = fn(); if (v) return v; } catch (e) {} await wait(50); } return null; }
  async function run(q, X, Y) {
    var w = +(q.w || 1440), h = +(q.hh || 900), z = +(q.z || 1), pre = document.createElement("pre");
    var log = function (s) { pre.textContent += (typeof s === "string" ? s : JSON.stringify(s)) + "\n"; };
    pre.style.cssText = "left:" + X + "px;top:" + (Y + h * z + 1) + "px;width:" + w * z + "px";
    try {
      if (!q.loader) sessionStorage.setItem("rxt-loaded", "1");
      if (!q.welcome) sessionStorage.setItem("rxt-welcome", "1");
      localStorage.setItem("rxt-desk-theme", q.t === "light" ? "light" : "dark"); if (q.p === "land") localStorage.removeItem("rxt-me");
    } catch (e) {}
    var f = document.createElement("iframe"); f.setAttribute("aria-hidden", "true"); f.tabIndex = -1;
    f.style.cssText = "left:" + X + "px;top:" + Y + "px;width:" + w + "px;height:" + h + "px;transform:scale(" + z + ")";
    var hid = document.createElement("div"); document.body.append(hid, pre); hid.attachShadow({ mode: "closed" }).innerHTML = "<style>iframe{position:absolute;border:0;display:block;transform-origin:0 0}</style>"; hid = null; ZZ_ROOTS[ZZ_ROOTS.length - 1].append(f);
    var html = (await (await fetch("/zz-" + (q.p || "land"))).text()).replace("<html lang=\"en\">", "<html lang=\"en\" aria-hidden=\"true\">"), W = f.contentWindow, D = f.contentDocument;
    if (q.calm) {                                            // the less-motion styles, as if the device had asked for them
      var links = html.match(/<link rel="stylesheet" href="[^"]+">/g) || [];
      for (var li = 0; li < links.length; li++) { var css = await (await fetch(links[li].match(/href="([^"]+)"/)[1])).text(); html = html.split(links[li]).join("<style>" + css.replace(/\(prefers-reduced-motion: reduce\)/g, "all").replace(/@media all \{/g, "@media all {") + "</style>"); }
    }
    D.open();
    W.__Q = q.q ? "?" + q.q.replace(/,/g, "&") : "?x=1";
    if (q.h) W.location.hash = q.h;
    var raf0 = W.requestAnimationFrame.bind(W); W.__busy = 0; W.__n = 0; W.__f = 0;          // how long the page's own frame work takes
    W.__who = {}; W.__main = 0; W.__long = []; var mc = new MessageChannel(), a0 = 0; mc.port1.onmessage = function () { var d = performance.now() - a0; W.__main += d; W.__long.push(d); };   // a message is read after the page has drawn: from the first callback to there is all the main thread did for this frame
    W.requestAnimationFrame = function (cb) { return raf0(function (t) { var a = performance.now(); if (t !== W.__f) { W.__f = t; W.__n++; a0 = a; mc.port2.postMessage(0); } cb(t); var d = performance.now() - a, k = cb.name + " " + cb.toString().slice(0, 46).replace(/\s+/g, " "); W.__busy += d; W.__who[k] = (W.__who[k] || 0) + d; }); };
    var mm = W.matchMedia.bind(W), fake = function (v) { return { matches: v, addEventListener: function () {}, addListener: function () {} }; };
    W.matchMedia = function (s) { return q.calm && /reduced-motion: reduce/.test(s) ? fake(true) : q.touch && /hover: hover|pointer: fine/.test(s) ? fake(false) : q.touch && /pointer: coarse/.test(s) ? fake(true) : mm(s); };
    ["warn", "error"].forEach(function (m) { var o = W.console[m]; W.console[m] = function () { log("!" + m + " " + [].map.call(arguments, function (a) { return (a && a.message) || a; }).join(" ")); o.apply(W.console, arguments); }; });
    W.__ro = {}; W.__rl = 0; var RO0 = W.ResizeObserver; W.ResizeObserver = function (cb) { return new RO0(function (es, me) { es.forEach(function (e) { var k = e.target.tagName + "." + e.target.className + "#" + e.target.id; W.__ro[k] = (W.__ro[k] || 0) + 1; }); return cb(es, me); }); };
    W.addEventListener("error", function (e) { if (/ResizeObserver loop/.test(e.message || "")) { W.__rl++; return; } log("!err " + (e.message || "") + " " + String(e.filename || (e.target && (e.target.src || e.target.href)) || "").split("/").pop() + ":" + (e.lineno || "")); }, true);
    W.addEventListener("unhandledrejection", function (e) { log("!promise " + ((e.reason && e.reason.message) || e.reason)); });
    D.write(html); D.close();
    await till(function () { return D.readyState === "complete"; }, 12000);
    var st = D.createElement("style"); st.textContent = "html{scrollbar-width:none!important;scroll-behavior:auto!important}"; D.head.append(st);
    if (q.p === "app" || q.p === "main") await till(function () { return D.body.classList.contains("app") && !D.querySelector("#page .wait") && D.querySelector("#page").textContent.length > 100; }, 9000);
    await wait(+(q.wait || 1400));

    var $ = function (s) { return D.querySelector(s); }, $$ = function (s) { return [].slice.call(D.querySelectorAll(s)); };
    var last = D.body, at = [w / 2, h / 2], raf = function () { return new Promise(function (r) { W.requestAnimationFrame(r); }); };
    function enter(el, px, py) {
      var o = { clientX: px, clientY: py, pointerType: "mouse" };
      last.dispatchEvent(new W.PointerEvent("pointerout", Object.assign({ bubbles: true, relatedTarget: el }, o)));
      for (var n = last; n && n !== D; n = n.parentElement) if (!n.contains(el)) { n.dispatchEvent(new W.PointerEvent("pointerleave", o)); n.dispatchEvent(new W.MouseEvent("mouseleave", o)); }
      el.dispatchEvent(new W.PointerEvent("pointerover", Object.assign({ bubbles: true, relatedTarget: last }, o)));
      for (n = el; n && n !== D; n = n.parentElement) if (!n.contains(last)) { n.dispatchEvent(new W.PointerEvent("pointerenter", o)); n.dispatchEvent(new W.MouseEvent("mouseenter", o)); }
      last = el;
    }
    function ev(type, px, py, kind, el, down) {
      el = el || D.elementFromPoint(px, py) || D.body;
      if (type === "pointermove" && !down && el !== last) enter(el, px, py);
      el.dispatchEvent(new W.PointerEvent(type, { bubbles: true, cancelable: true, composed: true, clientX: px, clientY: py, pointerId: 7, isPrimary: true, pointerType: kind || "mouse", button: type === "pointermove" ? -1 : 0, buttons: type === "pointerdown" || down ? 1 : 0 }));
    }
    async function move(px, py, ms) {
      var n = Math.max(1, Math.round((ms || 260) / 16)), sx = at[0], sy = at[1];
      for (var i = 1; i <= n; i++) { ev("pointermove", sx + ((px - sx) * i) / n, sy + ((py - sy) * i) / n); await raf(); }
      at = [px, py];
    }
    function mid(s, fx, fy) { var b = (typeof s === "string" ? $(s) : s).getBoundingClientRect(); return [b.left + b.width * (fx === undefined ? 0.5 : fx), b.top + b.height * (fy === undefined ? 0.5 : fy)]; }
    async function hover(s, fx, fy, ms) { var m = mid(s, fx, fy); await move(m[0], m[1], ms); }
    async function drag(s, dx, dy, ms, kind, keep) {
      var m = mid(s), el = D.elementFromPoint(m[0], m[1]) || $(s), n = Math.max(2, Math.round((ms || 300) / 16));
      ev("pointerdown", m[0], m[1], kind || "touch", el);
      for (var i = 1; i <= n; i++) { ev("pointermove", m[0] + (dx * i) / n, m[1] + (dy * i) / n, kind || "touch", el, true); await raf(); }
      if (!keep) ev("pointerup", m[0] + dx, m[1] + dy, kind || "touch", el);
    }
    function frames(ms, each) {
      return new Promise(function (r) {
        var t = [], s = W.performance.now();
        (function go(n) {
          t.push(n); if (each) each(Math.min(1, (n - s) / ms));
          if (n - s < ms) return W.requestAnimationFrame(go);
          var d = t.slice(1).map(function (v, i) { return v - t[i]; }).sort(function (a, b) { return a - b; });
          r({ fps: Math.round((1000 * (t.length - 1)) / (t[t.length - 1] - t[0])), p95: Math.round(d[Math.floor(d.length * 0.95)]), worst: Math.round(d[d.length - 1]) });
        })(s);
      });
    }
    // scrolls the way a hand does: so far, in so many ms, at a steady speed; reports the frames it got
    function roll(far, ms) { var y0 = W.scrollY; return frames(ms, function (u) { W.scrollTo(0, y0 + far * u); }); }
    var name = function (e) { return e.tagName.toLowerCase() + (e.className && e.className.split ? "." + e.className.split(" ").join(".") : ""); };
    var S = {
      wait: function (ms) { return wait(+ms); },
      y: function (v) { W.scrollTo(0, +v); },
      by: function (v) { W.scrollBy(0, +v); },
      to: function (sel, off) { var b = $(sel).getBoundingClientRect(); W.scrollTo(0, W.scrollY + b.top - (+off || 0)); },
      glide: function (sel, off, ms) { var b = $(sel).getBoundingClientRect(); return roll(b.top - (+off || 0), +ms || 900); },
      roll: async function (far, ms, n) { log((n || "scroll") + " " + JSON.stringify(await roll(+far, +ms || 1500))); },
      ride: async function (ms, n) { var end = D.documentElement.scrollHeight - W.innerHeight; W.scrollTo(0, 0); await wait(900); W.__busy = 0; W.__n = 0; var y0 = 0, r = await frames(+ms || 9000, function (u) { W.scrollTo(0, end * u); }); log((n || "whole page") + " " + JSON.stringify(r) + " script " + (W.__busy / Math.max(1, W.__n)).toFixed(2) + " ms a frame"); },
      prof: async function (ms, n) {
        var J = W.rxtLand && W.rxtLand.jobs, T = {}; if (J && !W.__wrapped) { W.__wrapped = true; J.forEach(function (j, i) { var k = i + " " + j.toString().replace(/\s+/g, " ").slice(0, 84); J[i] = function (t, dt) { var a = performance.now(); j(t, dt); T[k] = (T[k] || 0) + performance.now() - a; }; }); W.__T = T; } T = W.__T || {}; for (var q in T) T[q] = 0;
        var end = D.documentElement.scrollHeight - W.innerHeight; W.scrollTo(0, 0); await wait(900); W.__busy = W.__n = W.__main = 0; W.__who = {}; W.__long = []; var r = await frames(+ms || 9000, function (u) { W.scrollTo(0, end * u); }), N = Math.max(1, W.__n), L = W.__long.sort(function (a, b) { return a - b; });
        log((n || "profile") + " " + JSON.stringify(r) + " main thread " + (W.__main / N).toFixed(2) + " ms a frame (p95 " + L[Math.floor(L.length * .95)].toFixed(1) + "), scripts " + (W.__busy / N).toFixed(2));
        var show = function (o) { return Object.keys(o).map(function (k) { return [o[k] / N, k]; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, 12).map(function (v) { return v[0].toFixed(3) + "  " + v[1]; }).join("\n"); }; log("callbacks\n" + show(W.__who)); log("pieces\n" + show(T));
      },
      gone: function () { f.remove(); },
      rip: async function (sel, ms, fx) { var m = mid(sel, fx ? +fx : .5), el = $(sel); ev("pointerdown", m[0], m[1], "touch", el); await raf(); $$(".rip, .rip *").forEach(function (e) { e.getAnimations({ subtree: true }).forEach(function (a) { a.pause(); a.currentTime = +ms; }); }); },
      tap: function (sel) { var m = mid(sel), el = D.elementFromPoint(m[0], m[1]); ev("pointerdown", m[0], m[1], "mouse", el); ev("pointerup", m[0], m[1], "mouse", el); (D.elementFromPoint(m[0], m[1]) || el).dispatchEvent(new W.MouseEvent("click", { bubbles: true, cancelable: true, clientX: m[0], clientY: m[1] })); },
      css: function (sel, prop) { $$(sel).slice(0, 4).forEach(function (e) { log(name(e) + ' ' + prop + ' ' + W.getComputedStyle(e).getPropertyValue(prop)); }); },
      off: function () { [].slice.call(arguments).forEach(function (n) { var c = { fx: ".fx i{font-variation-settings:normal!important}", mask: "*{mask:none!important;-webkit-mask:none!important}", blend: "*{mix-blend-mode:normal!important}", filter: "*{filter:none!important;backdrop-filter:none!important}", anim: "*{animation:none!important}", world: "#world{display:none!important}", loops: ".gr video{display:none!important}", gr: ".gr{display:none!important}", text: ".st>*,.open>*:not(.cap),.band>*,.reels>*{visibility:hidden!important}", will: "*{will-change:auto!important}", canvas: "canvas{display:none!important}", shadow: "*{box-shadow:none!important;text-shadow:none!important}", say: ".say{display:none!important}", motes: ".motes{display:none!important}" }[n], st = D.createElement("style"); st.textContent = c || n; D.head.append(st); }); },
      fps: async function (n, ms) { W.__busy = 0; W.__n = 0; var r = await frames(+ms || 1500); log(n + " " + JSON.stringify(r) + " script " + (W.__busy / Math.max(1, W.__n)).toFixed(1) + " ms a frame"); },
      click: function (sel) { if ($(sel)) $(sel).click(); else log("no " + sel); },
      hover: function (sel, fx, fy) { return hover(sel, fx === undefined ? 0.5 : +fx, fy === undefined ? 0.5 : +fy); },
      drag: function (sel, dx, dy, ms, kind, keep) { return drag(sel, +dx, +dy, +ms, kind, keep); },
      go: async function (h) { W.location.hash = "#/" + h; await wait(300); return till(function () { return !$("#page .wait") && $("#page").textContent.length > 100; }, 6000); },
      all: function () { $$("[data-reveal], .sr").forEach(function (e) { e.classList.add("in", "sr-in"); }); },
      tall: async function () { f.style.height = D.documentElement.scrollHeight + "px"; await wait(500); },
      size: function () { log("doc " + D.documentElement.scrollWidth + "x" + D.documentElement.scrollHeight + " of " + W.innerWidth); },
      wide: function () {
        var o = $$("body *").filter(function (e) { var b = e.getBoundingClientRect(); return b.width && b.right > W.innerWidth + 1 && !e.closest("body [aria-hidden=true]") && W.getComputedStyle(e).position !== "fixed"; }).slice(0, 6);
        log(o.length ? "past the edge: " + o.map(function (e) { return name(e) + " " + Math.round(e.getBoundingClientRect().right); }).join(" | ") : "nothing past the edge, doc " + D.documentElement.scrollWidth + " of " + W.innerWidth);
      },
      box: function (sel) { $$(sel).slice(0, 8).forEach(function (e) { var b = e.getBoundingClientRect(); log(name(e) + " " + [b.left, b.top, b.width, b.height].map(Math.round).join(",")); }); },
      ro: function () { log("observer loops " + W.__rl + "; calls " + Object.keys(W.__ro).map(function (k) { return [W.__ro[k], k]; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, 6).map(function (v) { return v[0] + " " + v[1].slice(0, 60); }).join(" | ")); },
      net: function () { var e = W.performance.getEntriesByType("resource"); log("loaded " + e.length + " files, " + Math.round(e.reduce(function (t, r) { return t + (r.transferSize || 0); }, 0) / 1024) + " KB"); },
    };
    if (window.ZZ_MORE) window.ZZ_MORE(S, { W: W, D: D, $: $, $$: $$, wait: wait, till: till, log: log, ev: ev, move: move, mid: mid, hover: hover, drag: drag, frames: frames, roll: roll, raf: raf, q: q, f: f });
    try {
      for (var step of (q.do || "").split(",").filter(Boolean)) {
        var a = step.split(":");
        if (!S[a[0]]) { log("no step " + a[0]); continue; }
        await S[a[0]].apply(null, a.slice(1).map(function (v) { return v.replace(/_/g, " ").replace(/~/g, ":").replace(/\|/g, ","); }));
      }
    } catch (e) { log("!step " + e.message); }
  }
  "abcdefghijklmnop".split("").forEach(function (k) {
    if (!Q.get(k)) return;
    var q = {};
    Q.get(k).split(";").forEach(function (s) { var i = s.indexOf("="); q[s.slice(0, i)] = s.slice(i + 1); });
    var z = +(q.z || 1), w = (q.w || 1440) * z, h = (q.hh || 900) * z;
    if (x + w > wide + 1) { x = 0; y += row; row = 0; }
    jobs.push([q, x, y]); x += w + 6; row = Math.max(row, h + +(Q.get("G") || 14));
  });
  var hello = document.createElement("p"); hello.textContent = "loading"; hello.style.cssText = "position:fixed;right:0;top:0;font:8px a"; document.body.append(hello);
  await wait(4200); hello.remove();   // the browser tool describes the page as it opens: let it see an empty one
  if (Q.get("one")) { for (var j of jobs) await run.apply(null, j); } else await Promise.all(jobs.map(function (j) { return run.apply(null, j); }));
  document.title = "ready";
  var r = document.createElement("i"); r.textContent = "zz-ready"; r.style.cssText = "position:fixed;right:0;bottom:0;font:8px/1 a;background:#fff;z-index:9"; if (/[?&]clean=1/.test(location.search)) { r.style.fontSize = "1px"; r.style.opacity = ".01"; var k = document.createElement("style"); k.textContent = "html,body{margin:0!important;padding:0!important;overflow:hidden!important;background:#04110b!important;gap:0!important}pre{display:none!important}"; document.head.append(k); } document.body.append(r);
})();
