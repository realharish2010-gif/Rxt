/* newpost.js: New post as a capsule you set. Four rolls turn inside it, one for each choice of the form; the line above says back what you
   have set, and the green cap is the button: it lies a little open and is pushed home. The rolls only turn the form's own inputs, so keys,
   screen readers and app.js work with the form itself. Style: section 6 of scene.css. */
(function () {
  "use strict";
  var F = window.rxtFeel, K = window.RXTKit, S = window.RXTScene, D = document; if (!F || !K || !S) return;
  var $ = F.$, $$ = F.$$, clamp = F.clamp, still = F.still, small = window.matchMedia("(max-width: 900px)");
  function make(tag, cls, html) { var e = D.createElement(tag); e.className = cls; e.setAttribute("aria-hidden", "true"); if (html) e.innerHTML = html; return e; }
  function clean(t) { return (t || "").replace(/\s+/g, " ").trim(); }

  /* what a choice is called, and the smaller words under it */
  function options(rs, sel) {
    if (rs.length) return rs.map(function (r) { var s = $("span", r.parentNode), sm = s && $("small", s); return { b: s ? clean(s.firstChild.textContent) : r.value, s: sm ? clean(sm.textContent) : "" }; });
    return $$("option", sel).map(function (o) { var t = clean(o.textContent), m = /^(.*?)\s*\((.*)\)$/.exec(t); return { b: m ? m[1] : t, s: m ? m[2] : "" }; });
  }

  /* one roll. Seven faces are drawn and dealt out again as it turns, so it has no end; the one in front is what the form holds */
  function wheel(set) {
    var rs = $$('input[type="radio"]', set), sel = $("select", set), opts = options(rs, sel), n = opts.length, box = make("div", "np-roll", '<div class="np-turn"></div><i class="np-lip"></i>'), turn = box.firstChild, faces = [];
    var at = function () { return rs.length ? Math.max(0, rs.findIndex(function (r) { return r.checked; })) : sel.selectedIndex; }, mod = function (k) { return ((k % n) + n) % n; }, shut = function () { return set.classList.contains("is-shut"); };
    var p = [at(), 0], goal = p[0], held = false, last = null, run = false;
    for (var i = 0; i < 7; i++) { var f = make("div", "np-face", "<b></b><small></small>"); turn.appendChild(f); faces.push({ el: f, k: null }); }
    set.appendChild(box);
    function draw() {
      var c = Math.round(p[0]), flat = small.matches, deg = flat ? 58 : 31;
      faces.forEach(function (f, i) {
        var k = c - 3 + i, o = opts[mod(k)], a = (k - p[0]) * deg;
        if (f.k !== k) { f.k = k; f.el.firstChild.textContent = o.b; f.el.lastChild.textContent = o.s; f.el.classList.toggle("is-long", o.b.length > 17); }
        f.el.style.transform = (flat ? "rotateY(" + a.toFixed(2) + "deg)" : "rotateX(" + (-a).toFixed(2) + "deg)") + " translateZ(var(--r))";
        f.el.style.visibility = Math.abs(a) > 88 ? "hidden" : "visible"; f.el.classList.toggle("is-on", k === c && Math.abs(k - p[0]) < .5);
      });
      if (last !== null && c !== last) { F.tick(.7); F.buzz(5); }
      last = c; box.style.setProperty("--spin", (p[0] * -26).toFixed(1) + "px");
    }
    /* once it rests, the form hears about it */
    function give() {
      var k = mod(Math.round(p[0])); if (k === at()) return;
      if (rs.length) rs[k].checked = true; else sel.selectedIndex = k;
      (rs.length ? rs[k] : sel).dispatchEvent(new Event("change", { bubbles: true })); F.pluck(165, .5);
    }
    function step(dt) {
      if (!box.isConnected) { run = false; return false; }
      if (!held) { K.spring(p, goal, 130, dt, .74); if (Math.abs(p[1]) < .02 && Math.abs(goal - p[0]) < .003) { p[0] = goal; p[1] = 0; draw(); give(); run = false; return false; } }
      draw();
    }
    function start() { if (!run) { run = true; K.job(step); } }
    function go(k) { goal = k; if (still()) { p[0] = goal; draw(); give(); } else start(); }
    function len() { return small.matches ? box.clientWidth * .52 : box.clientHeight * .25; }
    F.drag(box, {
      late: true, start: function (s) { if (shut()) return false; s.p = p[0]; },
      move: function (s) { held = true; start(); p[0] = s.p - (small.matches ? s.x - s.x0 : s.y - s.y0) / len(); p[1] = 0; },
      end: function (s) { if (!held) return; held = false; go(Math.round(p[0] + clamp(-(small.matches ? s.vx : s.vy) / len() * .16, -4, 4))); }
    });
    /* press a neighbour and it comes to the front; the wheel of a mouse turns it one at a time */
    box.addEventListener("click", function (e) { if (shut()) return; var r = box.getBoundingClientRect(), k = small.matches ? (e.clientX - r.left) / r.width : (e.clientY - r.top) / r.height; if (k < .36) go(Math.round(goal) - 1); else if (k > .64) go(Math.round(goal) + 1); });
    var wt = 0, sum = 0; box.addEventListener("wheel", function (e) { if (shut() || small.matches) return; e.preventDefault(); var now = performance.now(); if (now - wt > 260) sum = 0; wt = now; sum += e.deltaY; if (Math.abs(sum) > 34) { go(Math.round(goal) + (sum > 0 ? 1 : -1)); sum = 0; } }, { passive: false });
    draw();
    return { set: set, at: at, value: function () { return opts[at()]; }, draw: draw, sync: function () { var d = mod(at() - Math.round(goal)); if (!d || held || run) return; go(Math.round(goal) + (d > n / 2 ? d - n : d)); } };
  }

  function build(P) {
    var form = $("#new-form", P); if (!form || form._np) return; form._np = 1;
    var head = $(":scope > .page-head", P), grid = form.parentNode, will = $("#prediction", P), mini = $("#today-mini", P), day = mini && mini.closest(".card"), go = $("#go", form), w = {}, was = "";
    var box = D.createElement("section"), line = D.createElement("p"), foot = D.createElement("div"); box.className = "np"; box.setAttribute("aria-label", "Make a new post"); line.className = "np-line"; line.setAttribute("aria-live", "polite"); foot.className = "np-foot";
    P.insertBefore(box, P.firstChild); box.appendChild(make("div", "np-bed", '<picture><source media="(max-width: 900px)" srcset="/silk/land/cap-tall-b.webp?2"><img src="/silk/land/cap-wide-b.webp?2" srcset="/silk/land/cap-wide-b-m.webp?2 1500w, /silk/land/cap-wide-b.webp?2 2240w" sizes="100vw" alt="" decoding="async"></picture>'));
    if (head) box.appendChild(head); box.appendChild(line); box.appendChild(form); box.appendChild(foot); form.className = "np-form"; go.className = "np-cap";
    ["slot", "format", "genre", "style"].forEach(function (k, i) {
      var f = form[k], e = f && (f.options ? f : f[0] || f), set = e && e.closest("fieldset");
      if (set) { set.classList.add("np-set", "np-" + k); w[k] = wheel(set); } else { set = make("div", "np-set np-none", '<div class="np-roll"><i class="np-lip"></i></div>'); form.appendChild(set); }
      set.style.setProperty("--n", i);
    });
    var limit = form.force && form.force.closest("fieldset"); if (will) { will.className = "np-will"; foot.appendChild(will); }
    if (limit) { limit.className = "np-limit"; form.force.setAttribute("form", "new-form"); foot.appendChild(limit); }
    if (day) { day.className = "np-today"; foot.appendChild(day); }
    if (grid !== P) grid.hidden = true;
    function fit() {   /* on a phone the line keeps one height, so the rolls never move under a finger: long lines are set smaller */
      var W = innerWidth, top = Math.max(42, Math.min(84, W * .126)), z = top, room = top * 2.9; line.style.height = "auto"; line.style.minHeight = "0"; line.style.paddingTop = ""; line.style.fontSize = z + "px";
      while (z > 22 && line.scrollHeight - 16 > room) { z *= .94; line.style.fontSize = z.toFixed(1) + "px"; } line.style.paddingTop = Math.max(16, Math.round(room + 16 - line.scrollHeight + 16)) + "px"; line.style.height = line.style.minHeight = Math.round(room + 16) + "px";
    }
    function say() {
      var f = form.format.value, s = form.slot.value, g = w.genre && w.genre.at() ? w.genre.value().b : "", st = w.style && w.style.at() ? w.style.value().b : "", stills = f === "carousel";
      var when = " for the " + (s === "next" ? "next open" : s) + " slot", t = f === "reel" ? "A " + (g ? g + " " : "") + "Reel" + when + (st ? ", in " + st : "") : stills ? "A carousel" + when : "Whatever the plan says" + when + (g || st ? ", and if it is a Reel, " + (g || "one") + (st ? " in " + st : "") : "");
      ["genre", "style"].forEach(function (k) { if (w[k]) { w[k].set.classList.toggle("is-shut", stills); w[k].set.inert = stills; } }); Object.keys(w).forEach(function (k) { w[k].sync(); });
      if (t === was) return; was = t; line._said = null; line.textContent = t; S.letters(line); if (small.matches) fit(); else S.two(line); line.classList.remove("is-set"); void line.offsetWidth; line.classList.add("is-set");
    }
    var place = function () { box.style.setProperty("--np-top", form.offsetTop + "px"); };   /* on a phone the line can run to four rows: the picture follows the rolls */
    if ("ResizeObserver" in window) { var ro = new ResizeObserver(place); ro.observe(line); if (head) ro.observe(head); } place();
    form.addEventListener("change", say); if (limit) limit.addEventListener("change", function () { form.dispatchEvent(new Event("change")); }); say();
    go.addEventListener("pointerdown", function () { if (!go.disabled) { F.tick(1.4); F.buzz(12); F.pluck(98, .8); } });
    small.addEventListener("change", function () { line.style.height = line.style.minHeight = line.style.paddingTop = line.style.fontSize = ""; if (small.matches) fit(); else S.two(line); if (form.isConnected) Object.keys(w).forEach(function (k) { w[k].draw(); }); });
  }
  S.pages.new = build;
})();
