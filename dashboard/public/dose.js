/* dose.js: "Weekly Claude budget" on the Overview, played as a capsule you fill with gold.
   app.js owns the numbers: what the budget means, Save, Undo and the plain slider in the page. This file puts the
   capsule (dose-capsule.js) over that slider and moves the slider's value, so the page works the same if it fails.

     const dose = window.rxtDose(box, { saved, locked, intro });
     dose.set(value, { changed, state, line })   the page's answer to every new value
     dose.saving() · await dose.seal(value) · dose.fail()

   Hands: mouse, touch and pen drag the cap (or anywhere on the capsule, so a thumb needn't cover it); up and down
   still scrolls the page. Keys and screen readers use the slider itself. Sound and vibration are off until asked for. */
(function () {
  "use strict";
  var Capsule = window.RxtCapsule;
  if (!Capsule || !window.requestAnimationFrame) return;

  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  var OPEN = 0.24, PEEK = 0.09;
  var before = null;                                               // how it stood when the page was last redrawn
  var store = { get: function (k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v) { try { window.localStorage.setItem(k, v); } catch (e) {} } };
  function make(tag, cls, html) { var e = document.createElement(tag); e.className = cls; if (html) e.innerHTML = html; return e; }

  // ---------------------------------------------------------------- sound: a small thumb piano, one note for each $5
  var sound = {
    on: store.get("rxt-dose-sound") === "on", ctx: null,
    wake: function () {
      if (!this.on) return null;
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!this.ctx && AC) { try { this.ctx = new AC(); } catch (e) { return null; } }
      if (this.ctx && this.ctx.state === "suspended") this.ctx.resume().catch(function () {});
      return this.ctx;
    },
    note: function (freq, loud, len, type, slide) {
      var c = this.wake();
      if (!c) return;
      var t = c.currentTime + 0.002, o = c.createOscillator(), g = c.createGain();
      o.type = type || "sine"; o.frequency.setValueAtTime(freq, t);
      if (slide) o.frequency.exponentialRampToValueAtTime(slide, t + len * 0.6);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(loud, t + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + len + 0.02);
    },
    pitch: function (i) { return 196 * Math.pow(2, (Math.floor(i / 5) * 12 + [0, 2, 4, 7, 9][i % 5]) / 12); },
    pluck: function (i) {
      if (!this.on) return;
      var f = this.pitch(i), l = 0.075 * Math.pow(196 / f, 0.28);
      this.note(f, l, 0.42); this.note(f * 2.76, l * 0.3, 0.09, "triangle"); this.buzz(6);
    },
    click: function () { if (this.on) { this.note(900, 0.03, 0.04, "triangle", 420); this.buzz(8); } },
    seal: function (i) {
      if (!this.on) return;
      this.note(150, 0.22, 0.2, "sine", 48); this.note(1300, 0.05, 0.05, "square", 300);
      var self = this; [0, 2, 5].forEach(function (n, k) { setTimeout(function () { self.note(self.pitch(Math.min(i + n, 24)), 0.05, 0.9); }, 60 + k * 70); });
      this.buzz([16, 40, 26]);
    },
    buzz: function (ms) { if (navigator.vibrate) { try { navigator.vibrate(ms); } catch (e) {} } },
  };

  // ---------------------------------------------------------------- the big number: each digit is a wheel
  function Wheels(host) {
    var box = make("span", "dose-num", "<i>$</i>"), wheels = [0, 1, 2].map(function () { var w = make("span", "off", "<span>0\n1\n2\n3\n4\n5\n6\n7\n8\n9</span>"); box.appendChild(w); return w; });
    box.setAttribute("aria-hidden", "true");
    host.classList.add("sr-only");
    host.insertAdjacentElement("afterend", box);
    this.set = function (n) {
      var s = String(Math.round(n)).slice(-3), lead = 3 - s.length;
      wheels.forEach(function (w, i) {
        w.classList.toggle("off", i < lead);
        if (i >= lead) w.firstChild.style.transform = "translate3d(0," + -Number(s.charAt(i - lead)) + "em,0)";
      });
    };
  }

  // ---------------------------------------------------------------- one budget on the page
  window.rxtDose = function (box, o) {
    var $ = function (s) { return box.querySelector(s); };
    var rig = $(".dose-rig"), range = $('input[type="range"]'), canvas = rig.querySelector("canvas"), pen = canvas && canvas.getContext && canvas.getContext("2d");
    if (!pen || !box.animate) return null;
    var min = Number(range.min), step = Number(range.step) || 1, count = Math.round((Number(range.max) - min) / step) + 1;
    var place = function (v) { return Math.round((v - min) / step); }, worth = function (i) { return min + i * step; };
    var cap = new Capsule(count), wheels = null, line = $(".dose-line"), dial = $(".dose-dial"), world = $(".dose-world"), posts = $(".dose-posts"), scale = $(".dose-scale");
    var stops = Array.prototype.map.call(box.querySelectorAll(".dose-stop:not(:disabled)"), function (b) { return { el: b, bar: b.querySelector("i"), from: place(Number(b.dataset.from)), to: place(Number(b.dataset.to)) }; });
    var again = !o.intro && before, now = { value: Number(range.value), state: box.dataset.state || "", changed: false };
    var pad = 24, dpr = 1, geo = null, raf = 0, last = 0, hold = null, held = false, waiting = null, tilt = [0, 0], tiltTo = [0, 0], moods = { spent: 0, tight: 1, room: 2 };
    var still = function () { return calm.matches; };

    cap.locked = !!o.locked;
    cap.word = o.saved === null ? "" : "RXT " + o.saved;
    cap.at = place(now.value);
    box.classList.add("live");
    box.classList.toggle("locked", !!o.locked);

    // ---- drawing
    function measure() {
      var w = box.clientWidth, gutter = parseFloat(getComputedStyle(box).paddingLeft) || 0;
      pad = Math.round(Math.min(40, gutter));
      box.style.setProperty("--pad", pad + "px");
      w = rig.clientWidth;
      if (!w) return;
      dpr = Math.min(window.devicePixelRatio || 1, w < 700 ? 2.5 : 2);
      var h = Capsule.layout(w, pad).h;
      geo = cap.size(w, pad);
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); canvas.style.height = h + "px";
      ruler();
      frame(0);
    }
    function ruler() {
      if (!scale) return;
      var used = scale.querySelector(".dose-used"), ends = scale.querySelectorAll("span:not(.dose-used)"), a = geo.min - pad, b = geo.max - pad;
      ends[0].style.setProperty("--x", a); ends[1].style.setProperty("--x", b + 1);
      if (!used) return;
      var at = (Number(used.dataset.usd) - min) / step, x = a + at * geo.pitch;
      used.hidden = at < 0 || at > count - 1;                       // off the scale: the sentence above says it
      used.style.setProperty("--x", x);
      ends[0].style.visibility = !used.hidden && x - a < 64 ? "hidden" : ""; ends[1].style.visibility = !used.hidden && b - x < 74 ? "hidden" : "";
      if (!used.hidden) { var half = used.offsetWidth / 2, over = x + half - (b + 1); used.style.marginLeft = over > 0 ? -over + "px" : ""; }
    }
    function colour() {
      var m = /#([0-9a-f]{6})/i.exec(getComputedStyle(box).getPropertyValue("--on"));
      if (m) cap.inkTo = [parseInt(m[1].slice(0, 2), 16), parseInt(m[1].slice(2, 4), 16), parseInt(m[1].slice(4), 16)];
      cap.toneTo = now.state in moods ? moods[now.state] : 1;
    }
    // everything that follows the capsule: the story bars, the dial and the lean of the posts
    function follow() {
      var at = (cap.tip - geo.min) / geo.pitch;
      stops.forEach(function (s) { var d = Math.max(0, Math.min(1, (at - s.from + 1) / (s.to - s.from + 1))); if (s.d !== d) { s.d = d; s.bar.style.setProperty("--done", d.toFixed(4)); } });
      if (dial) dial.style.transform = "rotate(" + (at * 5.4).toFixed(2) + "deg)";
      if (posts && !still()) {
        tilt[0] += (tiltTo[0] - tilt[0]) * 0.12; tilt[1] += (tiltTo[1] - tilt[1]) * 0.12;
        var sway = Math.max(-9, Math.min(9, cap.tipV / geo.R * -0.32));
        posts.style.transform = "perspective(900px) rotateX(" + (-tilt[1] * 9).toFixed(2) + "deg) rotateY(" + (tilt[0] * 13).toFixed(2) + "deg) translate3d(" + (sway * 1.6).toFixed(2) + "px,0,0) rotate(" + (sway * 0.7).toFixed(2) + "deg)";
      }
    }
    function frame(t) {
      raf = 0;
      if (!geo) return;
      var dt = t && last ? Math.min(0.05, (t - last) / 1000) : 1 / 60;
      last = t;
      cap.still = still();
      var busy = t ? cap.step(dt) : true;
      pen.setTransform(dpr, 0, 0, dpr, 0, 0);
      cap.draw(pen);
      follow();
      if (busy || Math.abs(tiltTo[0] - tilt[0]) + Math.abs(tiltTo[1] - tilt[1]) > 0.004) { if (t) wake(); } else last = 0;
    }
    function wake() { if (!raf && box.isConnected) raf = requestAnimationFrame(frame); }

    // ---- the scenes
    function seam() { var a = canvas.getBoundingClientRect(), b = box.getBoundingClientRect(); return { x: a.left - b.left + cap.tip - geo.cap, y: a.top - b.top + geo.cy, w: b.width, h: b.height }; }
    // The new colour bursts out of the cap and floods the band, a gold line running ahead of it.
    function flood(was) {
      if (still() || !world) return;
      var s = seam(), far = Math.ceil(Math.hypot(Math.max(s.x, s.w - s.x), Math.max(s.y, s.h - s.y))) + 20, ground = getComputedStyle(box).getPropertyValue("--ground").trim();
      box.style.setProperty("--was", was); box.classList.add("is-flooding");
      [["var(--gold)", 0], [ground, 28]].forEach(function (x, i) {
        var w = make("i", "");
        w.style.cssText = "background:" + x[0] + ";width:" + far + "px;height:" + far + "px;left:" + (s.x - far / 2) + "px;top:" + (s.y - far / 2) + "px";
        world.insertBefore(w, dial);
        var run = w.animate({ transform: ["scale(0)", "scale(2)"] }, { duration: 850, delay: x[1], easing: "cubic-bezier(0.3, 0.05, 0.25, 1)", fill: "both" });
        run.onfinish = function () {                               // the floods before this one lie under it now
          if (i) { while (world.firstChild !== w) world.firstChild.remove(); box.style.setProperty("--was", ground); }
          if (world.querySelectorAll("i").length === 1) { w.remove(); box.classList.remove("is-flooding"); }
        };
      });
    }
    function ringOut() {
      if (still() || !world) return;
      var s = seam(), size = Math.max(s.w, 700) * 1.3, r = make("span", "dose-ring");
      r.style.cssText = "width:" + size + "px;height:" + size + "px;left:" + (s.x - size / 2) + "px;top:" + (s.y - size / 2) + "px";
      world.appendChild(r);
      r.animate([{ transform: "scale(0.06)", opacity: 1 }, { transform: "scale(1)", opacity: 0 }], { duration: 950, easing: "cubic-bezier(0.12, 0.7, 0.3, 1)" }).onfinish = function () { r.remove(); };
      if (posts) posts.animate([{ translate: "0 0" }, { translate: "0 -16px", easing: "cubic-bezier(0.4, 0, 0.8, 0.5)" }, { translate: "0 0" }, { translate: "0 -4px" }, { translate: "0 0" }], { duration: 620, easing: "cubic-bezier(0.1, 0.7, 0.4, 1)" });
    }
    function say(text) {
      var old = line.lastElementChild;
      if (old && old.textContent === text) return;
      var fresh = make("span", "");
      fresh.textContent = text;
      if (!old || still()) { line.textContent = ""; line.appendChild(fresh); return; }
      Array.prototype.forEach.call(line.children, function (c) { c.setAttribute("aria-hidden", "true"); });
      line.appendChild(fresh);
      old.animate([{ transform: "none", opacity: 1 }, { transform: "translateY(-105%)", opacity: 0 }], { duration: 320, easing: "cubic-bezier(0.6, 0, 0.8, 0.3)", fill: "both" }).onfinish = function () { old.remove(); };
      fresh.animate([{ transform: "translateY(105%) rotate(2deg)", transformOrigin: "0 100%" }, { transform: "none", transformOrigin: "0 100%" }], { duration: 620, delay: 120, easing: "cubic-bezier(0.2, 1.2, 0.36, 1)", fill: "both" });
    }
    function deal(state) {
      var s = posts && posts.getBoundingClientRect(), c = canvas.getBoundingClientRect();
      if (s && geo) { posts.style.setProperty("--fx", (c.left + cap.tip - geo.cap * 0.6 - s.left - s.width / 2).toFixed(0) + "px"); posts.style.setProperty("--fy", (c.top + geo.cy - s.top - s.height / 2).toFixed(0) + "px"); }
      box.querySelectorAll(".dose-set").forEach(function (d) {
        var on = d.dataset.for === state;
        if (on !== d.classList.contains("on")) { d.classList.toggle("on", on); d.classList.remove("in"); if (on) setTimeout(function () { d.classList.add("in"); }, 1000); }
      });
    }

    // ---- the page's answer to a value
    function set(value, a) {
      var i = place(value), moved = value !== now.value, turned = a.state !== now.state, was = turned && getComputedStyle(box).getPropertyValue("--ground").trim();
      if (moved) sound.pluck(i);
      now = { value: value, state: a.state, changed: a.changed };
      cap.at = i;
      wheels.set(value);
      if (a.changed) { cap.printTo = 0; if (cap.gapTo !== OPEN * cap.g.R) { cap.pop(OPEN); if (moved) sound.click(); } }
      else if (cap.gapTo > 0 && hold === null) shut();
      box.dataset.state = a.state;
      stops.forEach(function (s) { if (i >= s.from && i <= s.to) s.el.setAttribute("aria-current", "true"); else s.el.removeAttribute("aria-current"); });
      colour();
      if (turned) { flood(was); deal(a.state); }
      say(a.line);
      before = { value: value };
      wake();
    }
    function shut() { cap.printTo = 1; if (still()) { cap.gapTo = 0; cap.settle(); } else cap.shut(false); }

    // ---- hands
    function tell(i) {
      var v = worth(i);
      if (v === Number(range.value)) return;
      range.value = v;
      range.dispatchEvent(new Event("input", { bubbles: true }));
    }
    function where(e) { return e.clientX - canvas.getBoundingClientRect().left; }
    function onCap(x) { return x > cap.tip - geo.cap - 14 && x < cap.tip + 20; }
    function take(e, x, reach) {
      hold = { id: e.pointerId, off: reach, from: Number(range.value) };
      waiting = null;
      try { rig.setPointerCapture(e.pointerId); } catch (err) {}
      rig.classList.add("held");
      cap.finger = x + reach; cap.pressTo = 1;
      store.set("rxt-dose-tried", "1");
      if (!range.disabled) range.focus({ preventScroll: true });
      cap.focus = false;
      wake();
    }
    function pull(x) {
      cap.finger = x + hold.off;
      if (cap.locked || range.disabled) return wake();
      var i = cap.placeAt(cap.finger), cur = place(Number(range.value));
      if (i !== cur && Math.abs((cap.finger - cap.placeX(cur)) / geo.pitch) > 0.56) tell(i);   // a hair past half-way, so it never flickers between two
      wake();
    }
    function drop() {
      if (hold === null) return;
      hold = null;
      rig.classList.remove("held");
      cap.finger = null; cap.pressTo = 0;
      if (!now.changed && cap.gapTo > 0) shut();
      wake();
    }
    rig.addEventListener("pointerdown", function (e) {
      if (e.button || hold || !geo) return;
      sound.wake();
      var x = where(e);
      if (onCap(x)) take(e, x, cap.tip - x);
      else if (e.pointerType === "mouse") { if (cap.locked || range.disabled) return; if (x > cap.tip) { take(e, x, geo.cap * 0.45); pull(x); } else waiting = { id: e.pointerId, x: x, y: e.clientY }; }
      else waiting = { id: e.pointerId, x: x, y: e.clientY };      // a finger: wait to see if it means to scroll
      if (e.pointerType === "mouse") e.preventDefault();
    });
    rig.addEventListener("pointermove", function (e) {
      if (!geo) return;
      var x = where(e);
      if (hold && e.pointerId === hold.id) return pull(x);
      if (waiting && e.pointerId === waiting.id) { if (Math.abs(x - waiting.x) > 7 && Math.abs(x - waiting.x) > Math.abs(e.clientY - waiting.y)) take(e, x, cap.tip - x); return; }
      if (e.pointerType !== "mouse" || still()) return;
      cap.lightTo = (x / geo.w - 0.5) * 2;
      rig.classList.toggle("on-cap", onCap(x));
      cap.pressTo = onCap(x) ? 0.45 : 0;
      if (x > geo.x0 && x < cap.tip - geo.cap && Math.abs(e.movementX) + Math.abs(e.movementY) > 1) cap.stir(x, Math.max(-1.6, Math.min(1.6, e.movementY * 0.1 - Math.abs(e.movementX) * 0.03)));   // the mouse stirs the gold
      wake();
    });
    rig.addEventListener("pointerup", function (e) {
      if (hold && e.pointerId === hold.id) return drop();
      if (!waiting || e.pointerId !== waiting.id) return;
      var x = where(e); waiting = null;                            // a tap: the cap comes to you
      if (!cap.locked && !range.disabled) tell(cap.placeAt(x + geo.cap * 0.45));
    });
    rig.addEventListener("pointercancel", function (e) {            // it was a scroll after all: nothing changed
      waiting = null;
      if (!hold || e.pointerId !== hold.id) return;
      var from = hold.from; drop(); tell(place(from));
    });
    rig.addEventListener("lostpointercapture", function (e) { if (hold && e.pointerId === hold.id) drop(); });
    rig.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse" && !cap.locked && !now.changed && !hold && !still() && !range.disabled) { cap.pop(PEEK); wake(); } });
    rig.addEventListener("pointerleave", function (e) {
      if (e.pointerType !== "mouse") return;
      cap.lightTo = 0; rig.classList.remove("on-cap");
      if (!hold) { cap.pressTo = 0; if (!now.changed && cap.gapTo > 0) shut(); }
      wake();
    });
    box.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse" || still()) return;
      var b = box.getBoundingClientRect();
      tiltTo = [(e.clientX - b.left) / b.width * 2 - 1, (e.clientY - b.top) / b.height * 2 - 1];
      wake();
    }, { passive: true });
    box.addEventListener("pointerleave", function () { tiltTo = [0, 0]; wake(); });
    range.addEventListener("focus", function () { cap.focus = range.matches(":focus-visible") && !hold; wake(); });
    range.addEventListener("keydown", function () { cap.focus = true; store.set("rxt-dose-tried", "1"); wake(); });
    range.addEventListener("blur", function () { cap.focus = false; wake(); });
    // a stop on the way: the nearest amount that gets you there
    stops.forEach(function (s) {
      s.el.addEventListener("click", function () {
        if (cap.locked || range.disabled) return;
        var i = place(Number(range.value));
        tell(i < s.from ? s.from : i > s.to ? s.to : i);
      });
      if (cap.locked) s.el.disabled = true;
    });

    // ---- sound switch
    if (window.AudioContext || window.webkitAudioContext) {
      var mute = make("button", "dose-sound", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9.6v4.8h3.4L12 18.4V5.6L7.4 9.6z"/><path class="w" d="M15.4 9.2a4 4 0 0 1 0 5.6"/><path class="w" d="M18 6.6a7.6 7.6 0 0 1 0 10.8"/><path class="x" d="m16 9.8 4.4 4.4M20.4 9.8 16 14.2"/></svg><span></span>');
      mute.type = "button";
      var label = function () { mute.setAttribute("aria-pressed", String(sound.on)); mute.lastChild.textContent = sound.on ? "Sound on" : "Sound off"; mute.title = sound.on ? "Turn sound and vibration off" : "Turn sound and vibration on"; mute.setAttribute("aria-label", "Sound and vibration"); };
      label();
      mute.onclick = function () { sound.on = !sound.on; store.set("rxt-dose-sound", sound.on ? "on" : "off"); label(); if (sound.on) sound.pluck(place(now.value)); };
      $(".dose-head").appendChild(mute);
    }

    // ---- start
    measure();
    if (!geo) { box.classList.remove("live"); return null; }
    wheels = new Wheels($("output > b"));
    wheels.set(now.value);
    colour(); cap.settle(); deal(now.state);
    box.querySelectorAll(".dose-set.on").forEach(function (d) { d.classList.add("in"); });
    frame(0);
    if (window.ResizeObserver) { var seen = 0; new ResizeObserver(function () { if (!box.isConnected) return this.disconnect && this.disconnect(); if (box.clientWidth !== seen) { seen = box.clientWidth; measure(); } }).observe(box); } else window.addEventListener("resize", measure);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(wake);
    new MutationObserver(function (m, me) { if (!box.isConnected) return me.disconnect(); colour(); wake(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-desk"] });
    if (again && before.focus) range.focus({ preventScroll: true });

    // The first time you see it, the gold pours in; until you have tried it, the cap also lifts once to say "pull me".
    if (o.intro && !still() && "IntersectionObserver" in window) {
      var to = cap.at;
      cap.at = 0; cap.settle(); cap.gold = 0.34 * cap.span(); cap.printTo = cap.print = 0; frame(0);
      var io = new IntersectionObserver(function (list) {
        if (!list.some(function (x) { return x.isIntersecting; })) return;
        io.disconnect();
        if (cap.at === 0 && !hold) cap.at = to;
        if (!now.changed) cap.printTo = 1;
        wake();
        if (store.get("rxt-dose-tried") || cap.locked) return;
        setTimeout(function () { if (!hold && !now.changed && box.isConnected) { cap.pop(0.34); wake(); setTimeout(function () { if (!hold && !now.changed) { shut(); wake(); } }, 420); } }, 1700);
      }, { threshold: 0.35 });
      io.observe(rig);
    }

    return {
      set: set,
      // waiting for the answer: the cap draws back, ready to strike
      saving: function () { held = box.contains(document.activeElement); if (!still()) { cap.pop(0.62); wake(); } },
      // saved: it slams shut and the amount is pressed into it. Resolves once it has been seen.
      seal: function (value) {
        return new Promise(function (done) {
          var i = place(value);
          cap.word = "RXT " + value;
          before = { value: value, focus: held };
          if (still()) { cap.gapTo = 0; cap.printTo = 1; now.changed = false; cap.settle(); frame(0); return setTimeout(done, 350); }
          cap.onImpact = function (hard) { if (!hard) return; cap.onImpact = null; cap.printTo = 1; now.changed = false; sound.seal(i); ringOut(); };
          setTimeout(function () { cap.shut(true); wake(); }, 170);
          setTimeout(done, 1500);
        });
      },
      fail: function () { cap.pop(OPEN); cap.tipV -= geo.R * 14; wake(); },
    };
  };
})();
