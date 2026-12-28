// TEMPORARY test page helper (never shipped): plays hands on the capsule and prints what happened.
//   ?play=hold&to=105   drag there and keep holding        ?play=freeze&to=95&t=300   drag there, stop every animation at t ms
//   ?play=fps           drag to and fro for 4 s, print frame times      ?play=check   press everything, list what misbehaves
//   ?play=seal&t=120    drag, save, freeze t ms after the slam          ?play=idle    just scroll to it
(function () {
  var q = new URLSearchParams(window.__Q || location.search), play = q.get("play");
  if (!play) return;
  var veil = document.createElement("style"); veil.textContent = ".page, .page * { visibility: hidden !important }"; document.head.appendChild(veil);   // keeps the test browser's text copy of the page short
  var $ = function (s) { return document.querySelector(s); }, wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var till = async function (fn, ms) { for (var t = 0; t < (ms || 5000); t += 40) { try { var x = fn(); if (x) return x; } catch (e) {} await wait(40); } return null; };
  if (q.has("fresh")) { try { localStorage.removeItem("rxt-dose-tried"); localStorage.removeItem("rxt-dose-sound"); } catch (e) {} }
  if (q.has("light")) document.documentElement.setAttribute("data-desk", "light"); else if (q.has("dark")) document.documentElement.removeAttribute("data-desk");
  function box() { return $("#budget"); }
  function rig() { return $(".dose-rig"); }
  function ev(type, x, y, kind, id) { var r = rig(); r.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: id || 7, pointerType: kind || "mouse", clientX: x, clientY: y, button: 0, buttons: type === "pointerup" ? 0 : 1, isPrimary: true })); }
  // where the cap is, worked out the way a person sees it: from the slider's value
  function capX(v) { var c = $(".dose-rig canvas").getBoundingClientRect(), r = $("#budget-range"), g = window.RxtCapsule.layout(c.width, parseFloat(getComputedStyle(box()).getPropertyValue("--pad"))), min = g.x0 + g.least; v = v === undefined ? +r.value : v; return { x: c.left + min + (v - r.min) / (r.max - r.min) * (g.x1 - min) - g.cap * 0.45, y: c.top + g.cy }; }
  async function drag(to, ms, keep, kind) {
    var a = capX(), b = capX(to), n = Math.max(2, Math.round((ms || 400) / 16)); ev("pointerdown", a.x, a.y, kind);
    for (var i = 1; i <= n; i++) { await new Promise(requestAnimationFrame); var k = i / n, e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2; ev("pointermove", a.x + (b.x - a.x) * e, a.y + (b.y - a.y) * e, kind); }
    if (!keep) ev("pointerup", b.x, b.y, kind);
  }
  function freeze(t) { document.getAnimations().forEach(function (a) { var r = a.effect && a.effect.target; if (r && box().contains(r)) { a.pause(); a.currentTime = t; } }); window.requestAnimationFrame = function () { return 0; }; }
  function print(text) { var p = document.createElement("pre"); p.id = "zz-out"; p.style.cssText = "position:fixed;left:0;right:0;top:0;z-index:999;margin:0;padding:10px 14px;background:#fff;color:#000;font:12px/1.45 monospace;white-space:pre-wrap;max-height:96vh;overflow:auto"; p.textContent = text; document.body.appendChild(p); }
  window.addEventListener("load", async function () {
    await till(function () { return box() && $(".dose-post img.in"); }, 9000);
    await wait(500);
    window.scrollTo({ top: box().getBoundingClientRect().top + scrollY - parseFloat(getComputedStyle(box()).scrollMarginTop), behavior: "instant" });
    veil.remove();
    await wait(play === "intro" ? 0 : 1700);
    var to = Number(q.get("to") || 105), t = Number(q.get("t") || 300);
    if (play === "hold") await drag(to, 450, true);
    if (play === "fling") { await drag(to, 200, true); freeze(0); }
    if (play === "set") await drag(to, 450);
    if (play === "freeze") { var was = box().dataset.state; drag(to, 260, true); await till(function () { return box().dataset.state !== was; }, 3000); await wait(t * 0.6); freeze(t); }
    if (play === "seal") { await drag(to, 400); await wait(700); var st = window.setTimeout; window.setTimeout = function (f, ms) { return ms === 1500 ? 0 : st.apply(window, arguments); }; $("#budget-save").click(); await till(function () { return $(".dose-ring"); }, 6000); await wait(t * 0.6); freeze(t); }
    if (play === "fps") {
      var gaps = [], work = [], last = 0, on = true, P = window.RxtCapsule.prototype, d0 = P.draw, s0 = P.step, cost = 0, draws = 0;
      P.draw = function (c) { var a = performance.now(); d0.call(this, c); cost += performance.now() - a; draws++; };
      P.step = function (x) { var a = performance.now(), r = s0.call(this, x); cost += performance.now() - a; return r; };
      (function f(n) { if (last) gaps.push(n - last); last = n; if (on) requestAnimationFrame(f); })(performance.now());
      var still = q.has("still"), t0 = performance.now(); if (still) await wait(3000); else for (var i = 0; i < 4; i++) { await drag(i % 2 ? Number(q.get('a') || 40) : Number(q.get('b') || 118), 520); await wait(260); }
      on = false; gaps.sort(function (a, b) { return a - b; });
      print((still ? "at rest" : "dragging") + " " + innerWidth + "x" + innerHeight + " dpr " + devicePixelRatio + "\nframes a second: " + (gaps.length / (performance.now() - t0) * 1000).toFixed(1) + "\nmiddle frame " + gaps[gaps.length >> 1].toFixed(1) + " ms, slowest in 20: " + gaps[Math.floor(gaps.length * 0.95)].toFixed(1) + " ms\ncapsule: " + draws + " drawings, " + (cost / Math.max(1, draws)).toFixed(2) + " ms of script each");
    }
    if (play === "failcheck") {
      await drag(105, 350); await wait(700); $("#budget-save").click(); await wait(2500);
      var e = document.querySelector(".toast, #toast, [role=status]");
      print("value " + $("#budget-range").value + "\nsave hidden " + $("#budget-ask").hidden + ", disabled " + $("#budget-save").disabled + ", says " + $("#budget-save").textContent + "\nheld " + box().hasAttribute("data-hold") + "\nmessages: " + [].map.call(document.querySelectorAll("[class*=toast]"), function (x) { return x.textContent; }).join(" | "));
    }
    if (play === "check") await check();
    async function check() {
      var log = [], bad = 0, posts = [], of = window.fetch, r = $("#budget-range"), ok = function (n, x, note) { log.push((x ? "ok   " : "FAIL ") + n + (note !== undefined ? "  (" + note + ")" : "")); if (!x) bad++; };
      window.fetch = function (u, o) { if (o && o.method === "POST") posts.push(String(u) + " " + o.body); return of.apply(window, arguments); };
      var v0 = +r.value;
      ok("starts on the saved amount", v0 === 65 && $("#budget output b").textContent === "$65", v0);
      ok("nothing to save yet", $("#budget-ask").hidden && !box().hasAttribute("data-hold"));
      await drag(105, 350); await wait(900);
      ok("mouse drag lands on $105", +r.value === 105, r.value); ok("scene follows", box().dataset.state === "room" && /Opus/.test($(".dose-line").lastElementChild.textContent), $(".dose-line").textContent);
      ok("the sentence follows", /There is room/.test($("#budget-note").textContent)); ok("Save says the amount", $("#budget-save").textContent === "Save $105" && !$("#budget-ask").hidden);
      ok("unsaved choice is held", box().hasAttribute("data-hold")); ok("nothing was sent", !posts.length);
      ok("spoken value", r.getAttribute("aria-valuetext") === "$105 a week: Opus makes the Reels", r.getAttribute("aria-valuetext"));
      $("#budget-undo").click(); await wait(900); ok("Undo goes back", +r.value === 65 && $("#budget-ask").hidden && box().dataset.state === "tight");
      ok("focus is on the slider after Undo", document.activeElement === r);
      // touch: a sideways drag anywhere on the capsule, an up and down one is the page's
      var a = capX(65), c = $(".dose-rig canvas").getBoundingClientRect(), bx = c.left + 110;
      ev("pointerdown", bx, a.y, "touch"); ev("pointermove", bx + 2, a.y + 14, "touch"); ev("pointercancel", bx + 2, a.y + 30, "touch"); await wait(200); ok("scrolling over it changes nothing", +r.value === 65);
      ev("pointerdown", a.x, a.y, "touch"); for (var i = 1; i < 12; i++) { ev("pointermove", a.x + i * 9, a.y + i * 2, "touch"); await wait(16); } var mid = +r.value; ev("pointercancel", a.x + 100, a.y + 40, "touch"); await wait(300); ok("a drag that turns into a scroll goes back", mid > 65 && +r.value === 65, mid + " then " + r.value);
      ev("pointerdown", bx, a.y, "touch"); for (i = 1; i < 14; i++) { ev("pointermove", bx + i * 8, a.y, "touch"); await wait(16); } ev("pointerup", bx + 104, a.y, "touch"); await wait(500); ok("a thumb can pull from the gold part", +r.value > 65, r.value);
      var tap = capX(40); ev("pointerdown", tap.x, tap.y, "touch"); ev("pointerup", tap.x, tap.y, "touch"); await wait(700); ok("a tap brings the cap there", +r.value === 40, r.value); ok("carousel scene", box().dataset.state === "spent", $(".dose-line").lastElementChild.textContent);
      // past the ends
      ev("pointerdown", capX().x, a.y); ev("pointermove", c.left - 200, a.y); await wait(250); ok("past the low end stays $20", +r.value === 20, r.value); ev("pointermove", c.right + 300, a.y); await wait(300); ok("past the high end stays $125", +r.value === 125, r.value); ev("pointerup", c.right + 300, a.y); await wait(700);
      // keys
      r.focus(); var key = function () { r.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true })); r.stepDown(); r.dispatchEvent(new Event("input", { bubbles: true })); }; key(); key(); await wait(300); ok("keys move it by $5", +r.value === 115 && $("#budget output b").textContent === "$115", r.value);
      // stops
      var st = document.querySelectorAll(".dose-stop"); st[0].click(); await wait(500); ok("Carousels stop: nearest amount", +r.value === 60, r.value); st[2].click(); await wait(500); ok("Opus stop: first amount", +r.value === 90, r.value); st[1].click(); await wait(500); ok("Sonnet stop: nearest amount", +r.value === 85, r.value); ok("current stop is marked", document.querySelectorAll(".dose-stop[aria-current]").length === 1 && st[1].hasAttribute("aria-current"));
      ok("one scene of posts at a time", document.querySelectorAll(".dose-set.on").length === 1 && $(".dose-set.on").dataset.for === "tight");
      await wait(1200); ok("floods are cleaned up", !document.querySelectorAll(".dose-world i").length && !box().classList.contains("is-flooding"), document.querySelectorAll(".dose-world i").length);
      // a post
      $(".dose-set.on .dose-post").click(); await wait(500); ok("a post opens", !$("#modal").hidden, ($("#modal-title") || {}).textContent); $(".modal-close").click(); await wait(200);
      // sound
      var s = $(".dose-sound"); ok("sound starts off", s && s.getAttribute("aria-pressed") === "false"); s.click(); ok("sound switch", s.getAttribute("aria-pressed") === "true"); s.click();
      // save
      posts.length = 0; $("#budget-save").focus(); $("#budget-save").click(); ok("Save can't be pressed twice", $("#budget-save").disabled); await till(function () { return posts.length; }, 2000); ok("saves once with the amount", posts.length === 1 && /claudebudget \{"usd":85\}/.test(posts[0]), posts.join(" | "));
      await wait(3200); r = $("#budget-range"); ok("redrawn with the saved amount", +r.value === 85 && $("#budget-ask").hidden && !box().hasAttribute("data-hold")); ok("settings row shows it", /\$85/.test($("#budget-go").parentNode.textContent)); ok("the capsule is on after the redraw", box().classList.contains("live")); ok("focus came back", document.activeElement === r, document.activeElement.tagName);
      ok("no sideways scroll", document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth + 1, document.documentElement.scrollWidth + " of " + innerWidth);
      print((bad ? bad + " FAILED" : "all " + log.length + " passed") + " at " + innerWidth + "\n" + log.join("\n"));
    }
    document.title = "done " + play;
  });
})();
