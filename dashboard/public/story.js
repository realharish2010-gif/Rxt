// The landing page's scroll story. Decoration only: nothing here changes what any link or button does.
//  - reveals each [data-reveal] block as it arrives (adds .in)
//  - switches the page between paper and ink to match the chapter in the middle of the screen
//  - lights up the formula statement word by word as it is read
//  - shares how far the reader is through the story (window.__rxtStory.pos) so the 3D capsule can follow
// Without this script, or for people who ask for less motion, every block simply shows.
(function () {
  "use strict";
  var body = document.body;
  var chapters = Array.prototype.slice.call(document.querySelectorAll(".chapter[data-chapter]"));
  var between = Array.prototype.slice.call(document.querySelectorAll("main.hero > [data-tone]:not([data-chapter])"));
  var story = window.__rxtStory = { pos: 0, chapter: 0, ready: false };
  if (!chapters.length) return;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var onLanding = function () { return body.classList.contains("landing"); };

  // 1. reveals
  var reveals = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && !reduce.matches) {
    body.classList.add("story-on");
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -12% 0px", threshold: 0.08 });
    Array.prototype.forEach.call(reveals, function (el) { io.observe(el); });
  }

  // 2. split the statement into words; the word that ends each sentence carries the accent
  var words = [];
  Array.prototype.forEach.call(document.querySelectorAll("[data-words]"), function (el) {
    var text = el.textContent.replace(/\s+/g, " ").trim();
    el.setAttribute("aria-label", text);
    el.textContent = "";
    var parts = text.split(" ");
    parts.forEach(function (w, i) {
      var s = document.createElement("span");
      s.className = "w";
      s.setAttribute("aria-hidden", "true");
      s.textContent = w;
      if (/\.$/.test(w)) s.classList.add("hl");
      el.appendChild(s);
      if (i < parts.length - 1) el.appendChild(document.createTextNode(" "));
      words.push({ el: s, host: el, i: i, n: parts.length });
    });
  });

  // 3. where the reader is
  var ticking = false;
  function measure() {
    ticking = false;
    if (!onLanding()) return;
    var mid = window.innerHeight * 0.5;
    var pos = 0, current = 0;
    for (var i = 0; i < chapters.length; i++) {
      var r = chapters[i].getBoundingClientRect();
      if (r.top <= mid) {
        current = i;
        pos = i + Math.min(1, Math.max(0, (mid - r.top) / Math.max(1, r.height)));
      }
    }
    story.pos = pos;
    story.chapter = current;
    story.ready = true;
    var tone = chapters[current].getAttribute("data-tone");
    var covered = false;
    between.forEach(function (el) {                       // a section between two chapters can set the light too (the Reels)
      var b = el.getBoundingClientRect();
      if (b.top <= mid && b.bottom > mid) tone = el.getAttribute("data-tone");
      if (b.top <= -8 && b.bottom - 120 >= window.innerHeight) covered = true;   // it fades out over its last 120px
    });
    body.classList.toggle("is-covered", covered);         // nothing behind it can be seen: the lines, glow and capsule rest (reels.css)
    body.classList.toggle("tone-ink", tone === "ink");
    if (body.getAttribute("data-chapter") !== String(current)) body.setAttribute("data-chapter", String(current));

    if (words.length && !reduce.matches) {
      var host = words[0].host;
      var hr = host.getBoundingClientRect();
      // the words light up while the statement travels from 85% to 40% of the screen height
      var p = Math.min(1, Math.max(0, (window.innerHeight * 0.85 - hr.top) / (window.innerHeight * 0.45 + hr.height * 0.5)));
      words.forEach(function (w) {
        var on = Math.min(1, Math.max(0, p * (w.n + 2) - w.i));
        w.el.style.setProperty("--wo", (0.16 + 0.84 * on).toFixed(3));
      });
    }
  }
  function request() { if (!ticking) { ticking = true; requestAnimationFrame(measure); } }
  window.addEventListener("scroll", request, { passive: true });
  window.addEventListener("resize", request);
  // signing out brings the landing page back: measure again then
  new MutationObserver(request).observe(body, { attributes: true, attributeFilter: ["class"] });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(request);
  measure();
})();
