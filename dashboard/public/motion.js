// Motion for the signed-in pages: a highlight that slides between menu items, numbers that count up,
// chart bars that grow in one after another, and a header that settles in when you scroll.
// Everything here is decoration: if this file fails, the dashboard works the same, just without it.
// People who ask their device for less motion get none of it.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const still = () => reduce.matches;
  const page = document.getElementById("page");
  if (!page) return;

  // ------------------------------------------------------------ sliding highlight (top menu + tab bar)
  function slider(nav, cls, sel, place) {
    if (!nav) return;
    const ink = document.createElement("span");
    ink.className = cls;
    ink.setAttribute("aria-hidden", "true");
    nav.prepend(ink);
    let first = true;
    const move = () => {
      const on = nav.querySelector(sel);
      if (!on || !on.offsetWidth || !document.body.classList.contains("app")) { ink.style.opacity = "0"; return; }
      if (first || still()) ink.style.transition = "none";
      place(ink, on);
      ink.style.opacity = "1";
      if (first || still()) { void ink.offsetWidth; ink.style.transition = ""; }
      first = false;
    };
    new MutationObserver(move).observe(nav, { attributes: true, subtree: true, attributeFilter: ["class"] });
    window.addEventListener("resize", () => { first = true; move(); });
    document.fonts?.ready?.then(() => { first = true; move(); });
    move();
  }
  slider(document.getElementById("site-nav"), "nav-ink", "a.active", (ink, a) => {
    ink.style.width = a.offsetWidth + "px";
    ink.style.height = a.offsetHeight + "px";
    // the menu is a row at the top of the page, or a column in the desktop sidebar
    ink.style.transform = `translate(${a.offsetLeft}px, ${a.offsetTop}px)`;
  });
  slider(document.querySelector(".tabbar"), "tab-ink", "a.active:not(.tab-new), button.active", (ink, a) => {
    ink.style.transform = `translateX(${a.offsetLeft + a.offsetWidth / 2 - 11}px)`;
  });

  // a small bounce on the icon of the tab you just picked
  document.querySelector(".tabbar")?.addEventListener("click", (e) => {
    const t = e.target.closest("a, button");
    if (!t || still()) return;
    t.classList.remove("tap");
    void t.offsetWidth;
    t.classList.add("tap");
  });

  // ------------------------------------------------------------ numbers count up
  const easeOut = (t) => 1 - Math.pow(1 - t, 3);
  function countUp(el) {
    if (el.dataset.counted) return;
    el.dataset.counted = "1";
    const node = [...el.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
    if (!node) return;
    const m = node.textContent.match(/^(\s*)([\d,]+(?:\.\d+)?)(.*)$/s);
    if (!m) return;
    const target = Number(m[2].replace(/,/g, ""));
    if (!Number.isFinite(target) || target === 0) return;
    const decimals = (m[2].split(".")[1] || "").length;
    const fmt = new Intl.NumberFormat("en-IN", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    const keepCommas = m[2].includes(",");
    const show = (v) => { node.textContent = m[1] + (keepCommas || v >= 1000 ? fmt.format(v) : v.toFixed(decimals)) + m[3]; };
    const ms = Math.min(1200, 500 + target * 25);
    const start = performance.now();
    show(0);
    const step = (now) => {
      const t = Math.min(1, (now - start) / ms);
      show(t >= 1 ? target : target * easeOut(t));
      if (t < 1) requestAnimationFrame(step);
      else node.textContent = m[1] + m[2] + m[3]; // end on exactly what the page wrote
    };
    requestAnimationFrame(step);
  }

  // ------------------------------------------------------------ bars and columns grow in turn
  function stagger(root) {
    root.querySelectorAll(".bars").forEach((bars) => {
      bars.querySelectorAll(".bar-fill").forEach((b, i) => b.style.setProperty("--i", i));
    });
    root.querySelectorAll(".chart-svg").forEach((svg) => {
      svg.querySelectorAll(".col").forEach((c, i) => c.style.setProperty("--i", Math.min(i, 40)));
    });
  }

  function scan(root) {
    if (!(root instanceof Element)) return;
    stagger(root);
    if (still() || !page.classList.contains("enter")) return;
    root.querySelectorAll(".tile .value").forEach(countUp);
    if (root.matches?.(".tile .value")) countUp(root);
  }
  new MutationObserver((list) => {
    for (const r of list) r.addedNodes.forEach(scan);
  }).observe(page, { childList: true, subtree: true });


  // ------------------------------------------------------------ the card under the pointer lights up
  // Computers: the card under the mouse lights up where the pointer is, with a faint green edge.
  // Phones: the card you touch lights up at that spot for a moment.
  const SPOT = ".card, .tile, .post-card, .slot, .choice span, .q-prev";
  const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  let lit = null, pending = null;
  function light(el, x, y) {
    if (lit && lit !== el) lit.classList.remove("lit");
    lit = el;
    if (!el) return;
    const r = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${x - r.left}px`);
    el.style.setProperty("--my", `${y - r.top}px`);
    el.classList.add("lit");
  }
  document.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse" || !fine.matches || !document.body.classList.contains("app")) return;
    const queued = !!pending;
    pending = e;
    if (!queued) {
      requestAnimationFrame(() => {
        const ev = pending;
        pending = null;
        light(ev.target.closest?.(SPOT) || null, ev.clientX, ev.clientY);
      });
    }
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => light(null));
  document.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" || !document.body.classList.contains("app")) return;
    const card = e.target.closest?.(SPOT);
    if (card) light(card, e.clientX, e.clientY);
  }, { passive: true });
  const unlightTouch = (e) => { if (e.pointerType !== "mouse") setTimeout(() => light(null), 350); };
  document.addEventListener("pointerup", unlightTouch, { passive: true });
  document.addEventListener("pointercancel", unlightTouch, { passive: true });
  window.addEventListener("hashchange", () => light(null));

  // ------------------------------------------------------------ header settles in on scroll
  let ticking = false;
  window.addEventListener("scroll", () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      document.body.classList.toggle("scrolled", window.scrollY > 8);
      ticking = false;
    });
  }, { passive: true });
})();
