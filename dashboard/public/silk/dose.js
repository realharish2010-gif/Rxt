/* dose.js: "Weekly Claude budget" on the Overview. You pull the pill along slack threads; behind it they go taut and close into silk.
   app.js owns the numbers: what the budget means, Save, Undo and the plain slider in the page. This file draws over that slider
   (RXTThreads.budget) and moves its value, so the page works the same without it.

     const dose = window.rxtDose(box, { saved, locked, intro });
     dose.set(value, { changed, state, line })   the page's answer to every new value
     dose.saving() · await dose.seal(value) · dose.fail()

   Keys and screen readers use the slider itself. Sound is the switch in the header. */
(function () {
  "use strict";
  var K = window.RXTKit, T = window.RXTThreads, F = window.rxtFeel; if (!K || !T || !F) return;
  var SCALE = [0, 2, 4, 7, 9], seen = null;   // how it stood when the page was last redrawn
  function make(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; return e; }
  function note(i) { F.pluck(147 * Math.pow(2, (Math.floor(i / 5) * 12 + SCALE[((i % 5) + 5) % 5]) / 12), .6); F.tick(.5); }

  window.rxtDose = function (box, o) {
    var $ = function (s) { return box.querySelector(s); }, cv = $(".dose-rig canvas"), range = $('input[type="range"]'), out = $("output b"), line = $(".dose-line"), posts = $(".dose-posts"); if (!cv || !range || !cv.getContext) return null;
    var min = +range.min, step = +range.step || 1, span = +range.max - min, stops = F.$$(".dose-stop:not(:disabled)", box).map(function (b) { return { el: b, bar: b.querySelector("i"), a: (+b.dataset.from - min) / span, b: (+b.dataset.to - min) / span, from: +b.dataset.from, to: +b.dataset.to, d: -1 }; });
    box.classList.add("live"); box.classList.toggle("locked", !!o.locked);

    /* the amount: a wheel for each figure */
    var num = make("span", "dose-num", "<i>$</i>"), wheels = [0, 1, 2].map(function () { var s = make("span", "off"), u = make("u"); for (var i = 0; i < 10; i++) { var b = make("b"); b.textContent = i; u.appendChild(b); } s.appendChild(u); num.appendChild(s); return s; }); num.setAttribute("aria-hidden", "true"); out.classList.add("sr-only"); out.insertAdjacentElement("afterend", num);
    function show(n) { var s = String(Math.round(n)).slice(-3), lead = 3 - s.length; wheels.forEach(function (w, i) { w.classList.toggle("off", i < lead); if (i >= lead) w.firstChild.style.transform = "translate3d(0," + (-.8 * +s.charAt(i - lead)).toFixed(2) + "em,0)"; }); }

    var rig = T.budget(cv, range, { intro: o.intro && !F.still(), step: note, follow: function (x, v) {
      stops.forEach(function (s) { var d = K.clamp((x - s.a + step / span) / Math.max(.001, s.b - s.a + step / span), 0, 1); if (Math.abs(d - s.d) > .002) { s.d = d; s.bar.style.setProperty("--done", d.toFixed(3)); } });
      if (posts && !F.still()) posts.style.transform = "rotate(" + K.clamp(-v * 1.6, -4, 4).toFixed(2) + "deg) translate3d(" + K.clamp(-v * 7, -18, 18).toFixed(1) + "px,0,0)";
    } });
    var used = $(".dose-used"); if (used) { var at = (+used.dataset.usd - min) / span; if (at < 0 || at > 1) used.hidden = true; else used.style.setProperty("--x", (4 + at * 92).toFixed(2) + "%"); }

    function say(text) {
      var old = line.lastElementChild; if (old && old.textContent === text) return; var fresh = make("span"); fresh.textContent = text; if (!old || F.still() || !line.animate) { line.textContent = ""; line.appendChild(fresh); return; }
      line.textContent = ""; line.appendChild(fresh); fresh.animate([{ clipPath: "inset(-10% 100% -10% 0)", transform: "translateX(-14px)" }, { clipPath: "inset(-10% -2% -10% 0)", transform: "none" }], { duration: 620, easing: "cubic-bezier(.16, 1, .3, 1)" });
    }
    function deal(state) { F.$$(".dose-set", box).forEach(function (d) { d.classList.toggle("on", d.dataset.for === state); }); }
    stops.forEach(function (s) { if (o.locked) { s.el.disabled = true; return; } s.el.addEventListener("click", function () { var v = +range.value, to = v < s.from ? s.from : v > s.to ? s.to : v; if (to === v) { rig.pulse(4); return; } range.value = to; note((to - min) / step); range.dispatchEvent(new Event("input", { bubbles: true })); cv.wake(); }); });

    if (seen !== null && !o.intro) show(seen);
    return {
      set: function (value, a) { show(value); seen = value; if (box.dataset.state !== a.state) { box.dataset.state = a.state; deal(a.state); } stops.forEach(function (s) { if (value >= s.from && value <= s.to) s.el.setAttribute("aria-current", "true"); else s.el.removeAttribute("aria-current"); }); say(a.line); },
      saving: function () { box.classList.add("is-saving"); },
      seal: function () { box.classList.remove("is-saving"); box.classList.add("is-sealing"); rig.pulse(12); F.buzz([14, 40, 22]); F.pluck(98, 1); setTimeout(function () { F.pluck(147, .8); }, 90); return new Promise(function (ok) { setTimeout(function () { box.classList.remove("is-sealing"); ok(); }, F.still() ? 60 : 950); }); },
      fail: function () { box.classList.remove("is-saving"); rig.pulse(-7); F.buzz([30, 30, 30]); }
    };
  };
})();
