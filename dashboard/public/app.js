// RXT Marketing dashboard: a small single-page app with no build step.
// All data comes from /api/*, which signs requests to GitHub on the server.
//
// How a page shows: a page you have opened before is drawn at once from the last answer (kept in memory and on
// this device), then checked against the server and redrawn in place only if something changed. Saves redraw the
// page where you are instead of reloading it. Signing out wipes everything kept on the device.
(function () {
  "use strict";

  const $ = (sel, el = document) => el.querySelector(sel);
  const page = $("#page");
  const state = { me: null, config: null, cache: {}, timers: [] };

  // ---------------------------------------------------------------- utilities

  function esc(v) {
    return String(v ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  async function api(path, opts = {}) {
    let r;
    try {
      r = await fetch(path, {
        method: opts.method || "GET",
        headers: opts.body ? { "Content-Type": "application/json" } : {},
        body: opts.body ? JSON.stringify(opts.body) : undefined,
        credentials: "same-origin",
      });
    } catch {
      const err = new Error(navigator.onLine === false ? "You are offline. Check your connection and try again." : "Could not reach the dashboard's server. Try again in a moment.");
      err.offline = true;
      throw err;
    }
    let data = null, text = "";
    try { text = await r.text(); data = JSON.parse(text); } catch { /* empty */ }
    if (r.status === 401 && !opts.allow401) {
      // The 12-hour session ran out: go back to the sign-in sheet and return to this page afterwards.
      signedOut();
      showSignIn("Your session ended. Please sign in again.");
      throw new Error("please sign in");
    }
    if (!r.ok) {
      const err = new Error((data && data.error) || `request failed (${r.status})`);
      err.status = r.status;
      err.data = data;
      throw err;
    }
    if (opts.keepText) return { data, text };
    return data;
  }

  // ---- answers kept between visits
  // The activity log is left out: it names people, and it is only useful fresh.
  const KEEP = /^\/api\/(overview|posts|queue|slots|genres|music|styles|alerts|runs|docs|doc|intel|live|facebook)\b/;
  const disk = {
    on: (() => { try { return window.isSecureContext && !!window.caches; } catch { return false; } })(),   // a locked-down browser may refuse even to be asked
    box: null,
    open() { return (this.box = this.box || caches.open("rxt-data-v1")); },
    async get(path) {
      if (!this.on) return null;
      try {
        const r = await (await this.open()).match(`/_kept${path}`);
        if (!r) return null;
        const text = await r.text();
        return { data: JSON.parse(text), text, saved: Number(r.headers.get("x-saved")) || 0 };
      } catch { return null; }
    },
    put(path, text) {
      if (!this.on || !KEEP.test(path)) return;
      this.open().then((c) => c.put(`/_kept${path}`, new Response(text, { headers: { "Content-Type": "application/json", "x-saved": String(Date.now()) } }))).catch(() => {});
    },
    wipe() {
      this.box = null;
      if (this.on) { caches.delete("rxt-data-v1").catch(() => {}); caches.delete("rxt-thumbs-v1").catch(() => {}); }
    },
  };

  let drawing = false;           // true while a page opens: older answers are fine, they are checked right after
  let toCheck = new Set();       // what the page drew from older answers
  const flying = new Map();      // one request per path at a time

  function fresh(path) {
    if (flying.has(path)) return flying.get(path);
    const p = api(path, { keepText: true }).then(({ data, text }) => {
      if (flying.get(path) === p) { state.cache[path] = { at: Date.now(), data, text }; disk.put(path, text); }
      return data;
    }).finally(() => { if (flying.get(path) === p) flying.delete(path); });
    flying.set(path, p);
    return p;
  }

  async function cached(path, seconds = 30) {
    let hit = state.cache[path];
    if (!hit && drawing) {
      const kept = await disk.get(path);
      if (kept && !state.cache[path] && state.me) state.cache[path] = { at: 0, saved: kept.saved, data: kept.data, text: kept.text };
      hit = state.cache[path];
    }
    if (hit && !hit.old) {
      if (Date.now() - hit.at < seconds * 1000) return hit.data;
      if (drawing) { toCheck.add(path); return hit.data; }
    }
    return fresh(path);
  }

  // After a save: every answer is out of date, and any request already on its way was asked too early.
  function bust(paths) {
    flying.clear();
    (paths || Object.keys(state.cache)).forEach((k) => { if (state.cache[k]) state.cache[k].old = true; });
  }

  function toast(msg, ms = 3500, kind = "") {
    const t = $("#toast");
    t.textContent = msg;
    t.className = `toast${kind ? " is-" + kind : ""}`;
    t.hidden = false;
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => { t.hidden = true; }, ms);
  }
  const oops = (e, ms = 7000) => toast(e.message || String(e), ms, "bad");

  const nf = new Intl.NumberFormat("en-IN");
  const num = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : nf.format(Math.round(v)));
  const num1 = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : (Math.round(v * 10) / 10).toLocaleString("en-IN"));
  const cap = (s) => (s ? String(s).charAt(0).toUpperCase() + String(s).slice(1) : "");
  const plural = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;

  // India time (or whatever config.schedule.utc_offset says).
  let offsetMin = 330;
  function setOffset(off) {
    const m = /^([+-])(\d{2}):(\d{2})$/.exec(off || "+05:30");
    if (m) offsetMin = (m[1] === "-" ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3]));
  }
  const tzLabel = () => (offsetMin === 330 ? "IST" : `UTC${offsetMin >= 0 ? "+" : "-"}${String(Math.floor(Math.abs(offsetMin) / 60)).padStart(2, "0")}:${String(Math.abs(offsetMin) % 60).padStart(2, "0")}`);
  function local(d) {
    const t = new Date(typeof d === "string" ? Date.parse(d) : d);
    return new Date(t.getTime() + offsetMin * 60e3); // read with getUTC*
  }
  const pad = (n) => String(n).padStart(2, "0");
  const localDay = (d = new Date()) => local(d).toISOString().slice(0, 10);
  const localHM = (d) => { const l = local(d); return `${pad(l.getUTCHours())}:${pad(l.getUTCMinutes())}`; };
  const localMinutes = (d = new Date()) => { const l = local(d); return l.getUTCHours() * 60 + l.getUTCMinutes(); };
  const hmToMin = (s) => { const [h, m] = String(s).split(":").map(Number); return h * 60 + m; };
  function fmtDate(d, withTime = true) {
    if (!d) return "–";
    const l = local(d);
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const s = `${l.getUTCDate()} ${months[l.getUTCMonth()]}`;
    return withTime ? `${s}, ${pad(l.getUTCHours())}:${pad(l.getUTCMinutes())}` : s;
  }
  function ago(d) {
    const s = (Date.now() - Date.parse(d)) / 1000;
    if (s < 60) return "just now";
    if (s < 3600) return `${Math.round(s / 60)} min ago`;
    if (s < 86400) return `${Math.round(s / 3600)} h ago`;
    return `${Math.round(s / 86400)} d ago`;
  }
  const spell = (min) => { const m = Math.max(1, Math.round(min)), h = Math.floor(m / 60); return h ? `${h} h${m % 60 ? ` ${m % 60} min` : ""}` : `${m} min`; };
  function dayLabel(day) {
    if (!day) return "";
    const today = localDay();
    const y = localDay(Date.now() - 86400e3);
    if (day === today) return "Today";
    if (day === y) return "Yesterday";
    return fmtDate(`${day}T06:30:00Z`, false);
  }

  function clearTimers() {
    state.timers.forEach(clearInterval);
    state.timers = [];
  }
  // A repeating check that rests while the tab is in the background.
  function every(ms, fn) { state.timers.push(setInterval(() => { if (!document.hidden) fn(); }, ms)); }

  // ---------------------------------------------------------------- pictures
  // Post pictures are full-size (1080 px, a few hundred KB each). Grids show a small copy made on this device the
  // first time a picture is seen and kept for the next visits, so scrolling stays light on a phone.
  const thumbs = (() => {
    const WIDTH = 440, mem = new Map(), wait = [];
    let active = 0, box = null;
    const able = disk.on && "createImageBitmap" in window && "IntersectionObserver" in window;
    const io = able ? new IntersectionObserver((list) => {
      list.forEach((e) => { if (e.isIntersecting) { io.unobserve(e.target); wait.push(e.target); next(); } });
    }, { rootMargin: "500px 0px" }) : null;
    const shown = (el) => { if (el.complete) el.classList.add("in"); else el.addEventListener("load", () => el.classList.add("in"), { once: true }); };
    function next() {
      while (active < 4 && wait.length) {
        const el = wait.shift();
        if (!el.isConnected || !el.dataset.thumb) continue;
        active++;
        make(el).finally(() => { active--; next(); });
      }
    }
    async function make(el) {
      const url = el.dataset.thumb;
      const put = (src) => { el.removeAttribute("data-thumb"); el.onerror = () => el.remove(); el.src = src; shown(el); };   // no broken-picture icons
      if (mem.has(url)) return put(mem.get(url));
      try {
        box = box || await caches.open("rxt-thumbs-v1");
        let blob = null;
        const hit = await box.match(url);
        if (hit) blob = await hit.blob();
        else {
          let r = await fetch(url);
          if (r.status === 429) { await new Promise((go) => setTimeout(go, 2500)); r = await fetch(url); }   // GitHub asks for a breather now and then
          if (!r.ok) throw new Error(String(r.status));
          const full = await r.blob();
          const bmp = await createImageBitmap(full, { resizeWidth: WIDTH, resizeQuality: "medium" });
          const c = document.createElement("canvas");
          c.width = bmp.width; c.height = bmp.height;
          c.getContext("2d").drawImage(bmp, 0, 0);
          bmp.close();
          blob = await new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error("no copy"))), "image/webp", 0.82));
          box.put(url, new Response(blob, { headers: { "Content-Type": blob.type } })).catch(() => {});
        }
        const src = URL.createObjectURL(blob);
        mem.set(url, src);
        put(src);
      } catch { put(url); }   // anything unusual: just show the picture itself
    }
    return {
      img(url, alt = "") {
        if (!url) return "";
        if (mem.has(url)) return `<img class="in" src="${esc(mem.get(url))}" alt="${esc(alt)}" decoding="async">`;
        return able ? `<img data-thumb="${esc(url)}" alt="${esc(alt)}" decoding="async">` : `<img class="in" src="${esc(url)}" alt="${esc(alt)}" loading="lazy" decoding="async">`;
      },
      watch(root = page) { if (io) root.querySelectorAll("img[data-thumb]").forEach((el) => io.observe(el)); },
      clear() { mem.forEach((u) => URL.revokeObjectURL(u)); mem.clear(); box = null; },
    };
  })();

  // ---------------------------------------------------------------- tooltip
  // Mouse: follows the pointer. Touch and keyboard: opens beside the thing you tapped or reached with Tab.

  const tip = $("#tooltip");
  function placeTip(x, y) {
    const gap = 14, r = tip.getBoundingClientRect();
    if (x + gap + r.width > window.innerWidth - 8) x = x - r.width - gap; else x += gap;
    if (y + gap + r.height > window.innerHeight - 8) y = y - r.height - gap; else y += gap;
    tip.style.transform = `translate(${Math.max(8, x)}px, ${Math.max(8, y)}px)`;
  }
  function showTip(html, x, y) { tip.innerHTML = html; tip.hidden = false; placeTip(x, y); }
  function hideTip() { tip.hidden = true; }
  const tipFor = (t) => (t instanceof Element ? t.closest("[data-tip]") : null);
  document.addEventListener("pointerover", (ev) => {
    const el = ev.pointerType === "mouse" && tipFor(ev.target);
    if (el) showTip(el.getAttribute("data-tip"), ev.clientX, ev.clientY);
  });
  document.addEventListener("pointermove", (ev) => { if (!tip.hidden && ev.pointerType === "mouse") placeTip(ev.clientX, ev.clientY); }, { passive: true });
  document.addEventListener("pointerout", (ev) => { if (ev.pointerType === "mouse" && tipFor(ev.target)) hideTip(); });
  const besideTip = (el) => { const r = el.getBoundingClientRect(); showTip(el.getAttribute("data-tip"), r.left + r.width / 2, r.bottom - 6); };
  document.addEventListener("click", (ev) => {
    if (ev.pointerType === "mouse") return;
    const el = tipFor(ev.target);
    if (el) besideTip(el); else hideTip();
  });
  document.addEventListener("focusin", (ev) => { const el = tipFor(ev.target); if (el && el.matches(":focus-visible")) besideTip(el); else if (el === null) hideTip(); });
  window.addEventListener("scroll", () => { if (!tip.hidden) hideTip(); }, { passive: true });

  // ---------------------------------------------------------------- modal

  let onModalClose = null, modalFrom = null, watcher = null;
  function openModal(html, onOpen, onClose) {
    if (!$("#modal").hidden) closeModal();
    onModalClose = onClose || null;
    modalFrom = document.activeElement;
    $("#modal-body").innerHTML = html;
    $("#modal").hidden = false;
    $(".modal-box").scrollTop = 0;
    document.body.classList.add("modal-open");
    $(".page").inert = true;   // Tab stays inside the box
    if ("CloseWatcher" in window) {   // Android's Back closes the box instead of leaving the page
      try { watcher = new CloseWatcher(); watcher.onclose = () => { watcher = null; closeModal(); }; } catch { watcher = null; }
    }
    if (onOpen) onOpen($("#modal-body"));
    thumbs.watch($("#modal-body"));
    $(".modal-close").focus({ preventScroll: true });
  }
  function closeModal() {
    if ($("#modal").hidden) return;
    const v = $("#modal-body video");
    if (v) { v.pause(); if (v.src.startsWith("blob:") && !v.dataset.keep) URL.revokeObjectURL(v.src); }
    $("#modal").hidden = true;
    $("#modal-body").innerHTML = "";
    document.body.classList.remove("modal-open");
    $(".page").inert = false;
    if (watcher) { const w = watcher; watcher = null; w.onclose = null; w.destroy(); }
    if (modalFrom && modalFrom.isConnected) modalFrom.focus({ preventScroll: true });
    modalFrom = null;
    const done = onModalClose;
    onModalClose = null;
    if (done) done();
    if (redrawLater) setTimeout(redraw, 0);
  }
  $(".modal-close").addEventListener("click", closeModal);
  $("#modal").addEventListener("pointerdown", (e) => { if (e.target.id === "modal") closeModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#modal").hidden) closeModal(); });
  pullDown($(".modal-box"), closeModal, () => $(".modal-box").scrollTop <= 0 && window.matchMedia("(max-width: 700px)").matches);

  // Drag a bottom sheet down to close it.
  function pullDown(box, close, ok) {
    let y0 = null, dy = 0;
    box.addEventListener("touchstart", (e) => { y0 = ok() && !e.target.closest("video, .strip, textarea, input, .caption") ? e.touches[0].clientY : null; dy = 0; }, { passive: true });
    box.addEventListener("touchmove", (e) => {
      if (y0 == null) return;
      dy = e.touches[0].clientY - y0;
      if (dy < 0) { y0 = null; dy = 0; box.style.transform = ""; return; }
      box.style.transition = "none";
      box.style.transform = `translateY(${dy}px)`;
    }, { passive: true });
    box.addEventListener("touchend", () => {
      if (y0 == null) return;
      box.style.transition = "";
      box.style.transform = "";
      if (dy > 110) close();
      y0 = null;
    });
  }

  function confirmBox({ title, body, ok = "Confirm", no = "Cancel", danger = false }) {
    return new Promise((resolve) => {
      let yes = false;
      openModal(`<h2 id="modal-title">${esc(title)}</h2><div class="stack ask">${body}</div>
        <div class="row modal-acts">
          <button class="btn btn-ghost" data-act="no">${esc(no)}</button>
          <button class="btn ${danger ? "btn-danger" : ""}" data-act="yes">${esc(ok)}</button></div>`, (el) => {
        el.querySelector('[data-act="no"]').onclick = () => closeModal();
        el.querySelector('[data-act="yes"]').onclick = () => { yes = true; closeModal(); };
      }, () => resolve(yes)); // Cancel, ×, Esc, Back and a tap outside all mean "no"
    });
  }

  // ---------------------------------------------------------------- sign in

  // Who was signed in last on this device (name and role only, to draw the desk at once). The server still checks
  // every request: without a live session the first answer sends you to the sign-in sheet.
  const ME_KEY = "rxt-me";
  const remembered = () => { try { return JSON.parse(localStorage.getItem(ME_KEY) || "null"); } catch { return null; } };
  function remember(me) {
    const was = remembered();
    if (was && (was.email || was.github) !== (me.email || me.github)) disk.wipe();
    try { localStorage.setItem(ME_KEY, JSON.stringify(me)); } catch { /* private mode */ }
  }
  function signedOut() {
    state.me = null;
    state.cache = {};
    flying.clear();
    thumbs.clear();
    disk.wipe();
    try { localStorage.removeItem(ME_KEY); } catch { /* private mode */ }
  }

  async function boot() {
    wireSignIn();
    const errMatch = /signin-error=([^&]+)/.exec(location.hash);
    const known = errMatch ? null : remembered();
    if (known) { state.me = known; startApp(); }
    const [config, me] = await Promise.all([
      api("/api/config").catch(() => ({})),
      errMatch ? null : api("/api/me", { allow401: true }).catch((e) => (e.offline || e.status >= 500 ? { failed: e } : null)),
    ]);
    state.config = config || {};
    setupSignIn();
    if (errMatch) {
      history.replaceState(null, "", "#top");
      showLanding();
      openSignIn(decodeURIComponent(errMatch[1]));
      return;
    }
    if (me && me.failed) {   // the server can't be reached: keep showing what is on the device
      if (known) toast(`${me.failed.message} Showing what was here last time.`, 7000, "bad"); else showLanding();
      return;
    }
    if (!me) {
      if (known && state.me) { signedOut(); showSignIn("Your session ended. Please sign in again."); } else if (!known) showLanding();
      return;
    }
    const same = known && JSON.stringify(known) === JSON.stringify(me);
    state.me = me;
    remember(me);
    if (!known) startApp();
    else if (!same) { drawMe(); refresh(); }
  }

  // The landing page is the signed-out face of the site. Every link that needs data
  // (the nav pills, the hero buttons) opens the sign-in sheet and goes there afterwards.
  let wanted = null;

  function showLanding() {
    clearTimers();
    closeModal();
    routeSeq++;
    document.body.classList.remove("app");
    setMore(false);
    document.documentElement.classList.remove("was-in");
    document.body.classList.add("landing");
    document.title = "RXT Marketing: Instagram on Autopilot";
    page.innerHTML = "";
    lastRoute = "";
    if (window.rxtLanding) window.rxtLanding();
    const h = location.hash;
    if (h.startsWith("#/") && h.length > 2) wanted = h;
  }

  function openSignIn(error) {
    $("#signin-error").hidden = !error;
    if (error) $("#signin-error").textContent = error;
    $("#signin").hidden = false;
    loadGoogle();
    setTimeout(() => $(".sheet-close").focus(), 0);
  }

  function closeSignIn() {
    $("#signin").hidden = true;
  }

  function wireSignIn() {
    $("#dev-btn").onclick = async () => {
      try { signedIn(await api("/api/auth/dev", { method: "POST", body: {} })); } catch (e) { signInError(e.message); }
    };
    $(".sheet-close").onclick = closeSignIn;
    $("#signin").addEventListener("click", (e) => { if (e.target.id === "signin") closeSignIn(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#signin").hidden) closeSignIn(); });
    document.addEventListener("click", (e) => {
      if (state.me) return;
      const a = e.target.closest("a[href]");
      if (!a) return;
      const href = a.getAttribute("href");
      if (a.hasAttribute("data-signin") || href.startsWith("#/")) {
        e.preventDefault();
        if (href.startsWith("#/")) wanted = href;
        openSignIn();
      }
    });
  }

  function setupSignIn() {
    const c = state.config || {};
    $("#github-btn").hidden = !c.github;
    $("#dev-btn").hidden = !c.devLogin;
    $("#signin-setup").hidden = !!c.googleClientId || c.github || c.devLogin;
    if (!$("#signin").hidden) loadGoogle();
  }

  function loadGoogle() {
    const c = state.config || {};
    if (!c.googleClientId || loadGoogle.loaded) return;
    loadGoogle.loaded = true;
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client";
    s.async = true;
    s.onload = () => {
      google.accounts.id.initialize({ client_id: c.googleClientId, callback: onGoogle, ux_mode: "popup", auto_select: false });
      google.accounts.id.renderButton($("#google-btn"), { theme: "filled_black", size: "large", text: "signin_with", shape: "rectangular", width: 280 });
    };
    s.onerror = () => { loadGoogle.loaded = false; signInError("Could not load Google sign-in. Check your connection and try again."); };
    document.head.appendChild(s);
  }

  function showSignIn(error) {
    showLanding();
    openSignIn(error);
  }

  function signInError(msg) {
    $("#signin-error").textContent = msg;
    $("#signin-error").hidden = false;
  }

  function signedIn(me) {
    state.me = me;
    remember(me);
    startApp();
  }

  async function onGoogle(resp) {
    try {
      signedIn(await api("/api/auth/google", { method: "POST", body: { credential: resp.credential }, allow401: true }));
    } catch (e) {
      signInError(e.message);
    }
  }

  function drawMe() {
    const me = state.me;
    $("#me").innerHTML = `<div class="who">${me.picture ? `<img src="${esc(me.picture)}" alt="" referrerpolicy="no-referrer">` : `<span class="more-avatar">${esc((me.name || me.email || "?").trim().charAt(0).toUpperCase())}</span>`}
      <span class="name" title="${esc(me.email || me.github)}">${esc(me.name || me.email)}<small>${esc(cap(me.role))}</small></span></div>
      <button class="btn btn-ghost btn-sm" id="logout">Sign out</button>`;
    // The phone "More" sheet shows who is signed in and holds Sign out too.
    $("#more-me").innerHTML = `${me.picture ? `<img src="${esc(me.picture)}" alt="" referrerpolicy="no-referrer">` : `<span class="more-avatar">${esc((me.name || me.email || "?").trim().charAt(0).toUpperCase())}</span>`}
      <span class="more-who"><b>${esc(me.name || me.email || me.github)}</b><small>${esc(cap(me.role))}${me.email && me.name ? `, ${esc(me.email)}` : ""}</small></span>
      <button class="btn btn-ghost btn-sm" id="logout-more">Sign out</button>`;
    $("#logout").onclick = logout;
    $("#logout-more").onclick = logout;
  }

  async function logout() {
    setMore(false);
    await api("/api/auth/logout", { method: "POST", body: {} }).catch(() => {});
    if (window.google?.accounts?.id) google.accounts.id.disableAutoSelect();
    signedOut();
    history.replaceState(null, "", "#top");
    showLanding();
    window.scrollTo(0, 0);
  }

  function startApp() {
    closeSignIn();
    document.body.classList.remove("landing");
    document.body.classList.add("app");
    if (wanted) { history.replaceState(null, "", wanted); wanted = null; }
    else if (!location.hash.startsWith("#/")) history.replaceState(null, "", "#/");
    drawMe();
    route();
  }

  const canPost = () => state.me && (state.me.role === "admin" || state.me.role === "editor");
  const isAdmin = () => state.me && state.me.role === "admin";

  // ---------------------------------------------------------------- router

  const pages = {};
  const TITLES = { overview: "Overview", new: "New post", queue: "Queue", slots: "Slots", genres: "Genres", music: "Music", styles: "Styles", posts: "Posts", analytics: "Analytics", learning: "Learning", trends: "Trends", runs: "Runs", alerts: "Alerts", reports: "Reports", audit: "Activity" };

  // ---- work you have typed is never thrown away by a redraw or a stray tap on another tab
  const unsaved = () => page.querySelector("form[data-guard].dirty");
  const uploading = () => !!page.querySelector("form.busy");
  const touched = (e) => { const f = e.target.closest && e.target.closest("form"); if (f) f.classList.add("dirty"); };
  page.addEventListener("input", touched);
  page.addEventListener("change", touched);
  window.addEventListener("beforeunload", (e) => { if (state.me && (unsaved() || uploading())) { e.preventDefault(); e.returnValue = ""; } });

  let here = "", leaving = false;
  window.addEventListener("hashchange", async () => {
    if (!state.me) return;
    if (leaving) { leaving = false; return; }
    if (location.hash === here) return;
    if (here && (unsaved() || uploading())) {
      const to = location.hash;
      leaving = true;
      location.hash = here;
      const up = uploading();
      const ok = await confirmBox({ title: up ? "The upload is still running" : "Leave without saving?", body: up ? "<p>If you leave this page now, the upload stops and nothing is added.</p>" : "<p>What you changed on this page has not been saved yet.</p>", ok: up ? "Stop the upload" : "Leave", no: "Stay here", danger: true });
      if (!ok) return;
      page.querySelectorAll("form").forEach((f) => f.classList.remove("dirty", "busy"));
      location.hash = to;
      return;
    }
    route();
  });
  // The logo points at the landing page's #top; once signed in it means "Overview".
  $(".logo").addEventListener("click", (e) => {
    if (!state.me) return;
    e.preventDefault();
    if (location.hash === "#/") window.scrollTo({ top: 0, behavior: "smooth" }); else location.hash = "#/";
  });

  // ---------------------------------------------------------------- phone navigation
  // A tab bar at the bottom of the screen for the main pages, and a "More" sheet for the rest.
  const moreSheet = $("#more-sheet");
  const moreBtn = $("#tab-more");
  function setMore(open) {
    if (!moreSheet) return;
    if (open === !moreSheet.hidden) return;
    moreBtn.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.classList.toggle("more-open", open);
    if (open) {
      moreSheet.hidden = false;
      requestAnimationFrame(() => moreSheet.classList.add("open"));
      setTimeout(() => moreSheet.querySelector(".more-links a")?.focus({ preventScroll: true }), 50);
    } else {
      moreSheet.classList.remove("open");
      moreSheet.querySelector(".more-box").style.transform = "";
      setTimeout(() => { if (!moreSheet.classList.contains("open")) moreSheet.hidden = true; }, 260);
    }
  }
  moreBtn.addEventListener("click", () => setMore(moreSheet.hidden));
  moreSheet.addEventListener("click", (e) => { if (e.target === moreSheet || e.target.closest(".more-links a")) setMore(false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !moreSheet.hidden) setMore(false); });
  window.matchMedia("(min-width: 901px)").addEventListener?.("change", (m) => { if (m.matches) setMore(false); });
  pullDown(moreSheet.querySelector(".more-box"), () => setMore(false), () => moreSheet.querySelector(".more-box").scrollTop <= 0);
  const morePages = ["slots", "genres", "music", "styles", "analytics", "learning", "trends", "runs", "alerts", "reports", "audit"];

  // ---------------------------------------------------------------- opening and redrawing pages

  const MOVED = {};             // thrown when a page finishes loading after you already moved on
  let lastRoute = "";
  let routeSeq = 0;
  let redrawLater = false;
  const query = () => new URLSearchParams(location.hash.split("?")[1] || "");
  // While a page's first answer is on the way: its real name, with the outline of what is coming under it.
  const HEADS = { overview: "Today, <em>at a glance</em>", new: "Make a <em>new post</em>", queue: "Our own <em>posts</em>", slots: "Daily <em>slots</em>", genres: "Reel <em>genres</em>", music: "Reel <em>music</em>", styles: "Reel <em>styles</em>", posts: "Every <em>post</em>", analytics: "Analytics <em>intelligence</em>", learning: "AI <em>learning</em> engine", trends: "Instagram <em>trend</em> intelligence", runs: "What the <em>bot</em> is doing", alerts: "Bot <em>alerts</em>", reports: "The bot's <em>reports</em>", audit: "Who did <em>what</em>" };
  const skeleton = (name) => `<div class="page-head sk-head"><div><h1>${HEADS[name]}</h1><i class="sk sk-line"></i></div></div><div class="sk-page" aria-busy="true"><span class="sr-only">Loading</span><div class="sk-row"><i class="sk"></i><i class="sk"></i><i class="sk"></i><i class="sk"></i></div><i class="sk sk-block"></i><i class="sk sk-block sk-short"></i></div>`;

  // Each page function gets `v`: v.show(html) puts the page up (and stops there if you moved on meanwhile),
  // v.live() says whether this is still the page on screen.
  function route({ soft = false } = {}) {
    const seq = ++routeSeq;
    const name = (location.hash.replace(/^#\/?/, "").split(/[/?]/)[0]) || "overview";
    const current = pages[name] ? name : "overview";
    const opened = current !== lastRoute;
    if (opened) soft = false;
    here = location.hash;
    redrawLater = false;
    clearTimers();
    hideTip();
    if (!soft) setMore(false);
    if (opened) {
      document.querySelectorAll("#site-nav a, .tabbar a, .more-links a").forEach((a) => {
        const on = a.dataset.page === current;
        a.classList.toggle("active", on);
        if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
      });
      moreBtn.classList.toggle("active", morePages.includes(current));
      document.title = `${TITLES[current]} · RXT Marketing`;
      document.body.dataset.route = current;
      document.dispatchEvent(new CustomEvent("rxt:route", { detail: { name: current } }));
    }
    lastRoute = current;
    const keepY = window.scrollY;
    let first = true, slow = 0;
    const v = {
      live: () => seq === routeSeq,
      soft,
      show(html) {
        if (seq !== routeSeq) throw MOVED;
        clearTimeout(slow);
        page.classList.toggle("enter", first && opened);   // the entrance plays when you open a page, not when it redraws
        page.innerHTML = html;
        page.classList.remove("waiting");
        if (first && !soft) window.scrollTo({ top: 0, behavior: "instant" });
        else window.scrollTo({ top: keepY, behavior: "instant" });
        first = false;
        document.dispatchEvent(new CustomEvent("rxt:page", { detail: { name: current, opened: opened && !soft, soft } }));
        thumbs.watch(page);
      },
    };
    // Nothing flashes when the answer is already here; a slow one gets the outline of a page after a moment.
    if (!soft && !page.querySelector(".sk-page")) slow = setTimeout(() => { if (seq === routeSeq && first) { page.innerHTML = skeleton(current); window.scrollTo({ top: 0, behavior: "instant" }); } }, 140);
    toCheck = new Set();
    drawing = !soft;
    const old = {};
    const seen = () => { drawing = false; toCheck.forEach((k) => { old[k] = state.cache[k] && state.cache[k].text; }); };
    Promise.resolve().then(() => pages[current](v)).then(() => {
      if (seq !== routeSeq) return;
      seen();
      if (!soft) page.focus({ preventScroll: true });
      if (!intelReady) setTimeout(() => loadIntel().catch(() => {}), 2500);   // the other pages' code, once this one is up
      if (toCheck.size) check([...toCheck], old, seq);
      updateAlertCount();
    }, (e) => {
      clearTimeout(slow);
      if (e === MOVED || seq !== routeSeq) return;
      seen();
      if (soft && page.firstElementChild) { oops(e); return; }
      page.innerHTML = `<div class="page-head"><div><h1>${HEADS[current]}</h1></div></div><div class="callout bad"><strong>This page could not load</strong><span>${esc(e.message)}</span><div class="row"><button class="btn btn-sm" id="try-again">Try again</button></div></div>`;
      $("#try-again").onclick = () => route();
    });
  }

  // Redraw the page you are on with fresh answers, without moving it.
  function refresh() { route({ soft: true }); }
  // Before a redraw nobody asked for: is someone in the middle of something?
  const inUse = () => !$("#modal").hidden || !!page.querySelector("form.dirty, form.busy, audio, video, details[open], [data-hold]") || (page.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName));
  function redraw() { if (state.me) { if (inUse()) redrawLater = true; else refresh(); } }

  let checks = 0;
  function check(paths, old, seq) {
    checks++;
    document.body.classList.add("syncing");
    Promise.all(paths.map(fresh)).then(() => {
      if (seq === routeSeq && paths.some((k) => state.cache[k] && state.cache[k].text !== old[k])) redraw();
    }, (e) => {
      if (seq !== routeSeq || !state.me) return;
      const saved = Math.max(0, ...paths.map((k) => (state.cache[k] && (state.cache[k].at || state.cache[k].saved)) || 0));
      toast(`${e.message}${saved ? ` This is from ${ago(new Date(saved).toISOString())}.` : ""}`, 6000, "bad");
    }).finally(() => { if (!--checks) document.body.classList.remove("syncing"); });
  }

  // Back to a tab that was left open: bring the page up to date.
  let hiddenAt = 0;
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { hiddenAt = Date.now(); return; }
    if (state.me && hiddenAt && Date.now() - hiddenAt > 60e3) recheck();
  });
  function recheck() {
    const paths = Object.keys(state.cache).filter((k) => pagePaths().includes(k));
    if (!paths.length) return;
    const old = Object.fromEntries(paths.map((k) => [k, state.cache[k].text]));
    check(paths, old, routeSeq);
  }
  const PATHS = { overview: ["/api/overview", "/api/posts"], new: ["/api/overview"], queue: ["/api/queue"], slots: ["/api/slots"], posts: ["/api/posts"], runs: ["/api/runs"], alerts: ["/api/alerts"] };
  const pagePaths = () => (PATHS[lastRoute] || []).filter((k) => state.cache[k]);

  // Pointing at a tab (or touching it) starts its answer on the way, so the page is usually there by the tap's end.
  const FIRST = { overview: ["/api/overview"], new: ["/api/overview", "/api/slots"], queue: ["/api/queue"], slots: ["/api/slots"], genres: ["/api/genres"], music: ["/api/music"], styles: ["/api/styles"], posts: ["/api/posts", "/api/overview"], analytics: ["/api/intel?part=analytics"], learning: ["/api/intel?part=learning"], trends: ["/api/intel?part=trends"], runs: ["/api/runs"], alerts: ["/api/alerts"], reports: ["/api/docs"] };
  const early = (e) => {
    const a = state.me && e.target instanceof Element && e.target.closest("a[data-page]");
    if (!a || a.dataset.page === lastRoute) return;
    if (INTEL.includes(a.dataset.page)) loadIntel().catch(() => {});
    (FIRST[a.dataset.page] || []).forEach((k) => { const h = state.cache[k]; if (!h || h.old || Date.now() - h.at > 30e3) fresh(k).catch(() => {}); });
  };
  document.addEventListener("pointerdown", early, { passive: true });
  let hoverT = 0;
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse" || !(e.target instanceof Element) || !e.target.closest("a[data-page]")) return;
    clearTimeout(hoverT);
    hoverT = setTimeout(() => early(e), 90);
  });

  // Analytics, Learning and Trends live in intel.js, fetched the first time one of them is wanted.
  const INTEL = ["analytics", "learning", "trends"];
  let intelReady = null;
  function loadIntel() {
    intelReady = intelReady || new Promise((ok, no) => {
      const s = document.createElement("script");
      s.src = "/intel.js";
      s.onload = ok;
      s.onerror = () => { intelReady = null; s.remove(); no(new Error("Could not load this page's code. Check your connection and try again.")); };
      document.head.appendChild(s);
    });
    return intelReady;
  }
  INTEL.forEach((name) => { const stub = pages[name] = async (v) => { await loadIntel(); if (pages[name] === stub) throw new Error("this page's code did not load"); return pages[name](v); }; });

  // The red number next to "Alerts" in the menu: open bot alerts (GitHub issues labelled bot-alert).
  function updateAlertCount() {
    cached("/api/alerts", 60).then((a) => {
      const n = (a.open || []).length;
      ["#alert-count", "#alert-count-more"].forEach((sel) => {
        const el = $(sel);
        if (!el) return;
        el.textContent = n;
        el.hidden = !n;
      });
      const dot = $("#more-dot");
      if (dot) dot.hidden = !n;
    }).catch(() => {});
  }

  // ---------------------------------------------------------------- search (Ctrl or Cmd + K, or the magnifier)
  let findReady = null;
  function openFind() {
    findReady = findReady || new Promise((ok, no) => {
      const s = document.createElement("script");
      s.src = "/find.js";
      s.onload = ok;
      s.onerror = () => { findReady = null; s.remove(); no(new Error("Could not open search. Check your connection.")); };
      document.head.appendChild(s);
    });
    findReady.then(() => window.rxtFind(), oops);
  }
  document.addEventListener("keydown", (e) => {
    if (!state.me) return;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || "") || e.target.isContentEditable;
    if ((e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey)) { e.preventDefault(); openFind(); }
  });
  document.querySelectorAll("[data-find]").forEach((b) => b.addEventListener("click", () => { setMore(false); openFind(); }));

  // ---------------------------------------------------------------- shared data logic

  // Which calendar slot a time falls in (for older log entries without one).
  function slotOf(at, schedule) {
    const m = localMinutes(at);
    let best = null;
    for (const [name, s] of Object.entries(schedule.slots || {})) {
      const [a, b] = s.window.map(hmToMin);
      if (m >= a - 90 && m <= b + 90) best = best || name;
    }
    return best || "extra";
  }
  const whereDay = (p) => p.local_day || (p.at ? localDay(p.at) : p.day);
  const whereSlot = (p, schedule) => p.slot || (p.at ? slotOf(p.at, schedule) : "");

  function today(overview) {
    const day = localDay();
    const posts = (overview.published || []).filter((p) => whereDay(p) === day);
    const done = new Set(posts.map((p) => whereSlot(p, overview.schedule)));
    return { day, posts, done };
  }

  // The queued post of ours (see the Queue page) that this slot will post today, if any.
  function queuedFor(overview, slot) {
    const day = localDay();
    return (overview.queue || []).filter((x) => x.slot === slot && x.not_before <= day)
      .sort((a, b) => a.not_before.localeCompare(b.not_before))[0] || null;
  }

  // The slot plan (queue/days.json, set on the Slots page): which slots run and what each one
  // posts. A change carries on to every day after it until the next change. Mirrors
  // slots.day_plan() in the bot: the latest change that started on or before the day.
  const FORMAT_LABEL = { auto: "Bot decides", reel: "Reel", carousel: "Carousel" };
  const TYPE_LABEL = { auto: "Bot decides", educational: "Educational", "trend-tied": "News or trend", "general trends": "Fun trend", promotional: "Promotional" };
  const slotOrder = (schedule) => Object.keys(schedule.slots || {}).sort((a, b) => hmToMin(schedule.slots[a].window[0]) - hmToMin(schedule.slots[b].window[0]));
  function cleanPlan(v, schedule) {
    if (!v || typeof v !== "object" || Array.isArray(v)) return null;
    const out = {};
    for (const name of slotOrder(schedule)) {
      const x = v[name];
      if (x === undefined || x === null || x === false || (x && x.on === false)) continue;
      const o = x && typeof x === "object" ? x : {};
      out[name] = { format: FORMAT_LABEL[o.format] ? o.format : "auto", type: TYPE_LABEL[o.type] ? o.type : "auto" };
      if (o.genre && o.genre !== "auto") out[name].genre = String(o.genre);
      if (o.style && o.style !== "auto") out[name].style = String(o.style);
    }
    return out;
  }
  function planFor(data, day, schedule) {
    const from = (data && data.from) || {};
    const starts = Object.keys(from).filter((d) => d <= day).sort();
    for (let i = starts.length - 1; i >= 0; i--) {
      const plan = cleanPlan(from[starts[i]], schedule);
      if (plan) return { slots: plan, since: starts[i] };
    }
    return { slots: Object.fromEntries(slotOrder(schedule).map((n) => [n, { format: "auto", type: "auto" }])), since: null };
  }
  // Harish's Reel genres (reel_genres/ in the repo, Genres page): id -> name, filled in by the pages
  // that load them. A Reel slot can name one; "auto" (or none) takes turns through all of them.
  const GENRES = {};
  const noteGenres = (list) => { (list || []).forEach((g) => { GENRES[g.id] = g.name; }); };
  // (pages that haven't loaded the list show the id tidied up: "hidden-cost" -> "Hidden cost")
  const genreName = (id) => (id && id !== "auto" ? (GENRES[id] || cap(String(id).replace(/-/g, " "))) : "");
  // Reel visual styles (reel_styles/ in the repo, Styles page): id -> name, like GENRES.
  const STYLES = {};
  const noteStyles = (list) => { (list || []).forEach((g) => { STYLES[g.id] = g.name; }); };
  const styleName = (id) => (id && id !== "auto" ? (STYLES[id] || cap(String(id).replace(/-/g, " "))) : "");
  // What a slot will post, in words: "Reel, Mini drama", "Bot decides" ...
  function planText(v, reels, name) {
    if (!v) return "Off";
    const fmt = v.format === "auto" ? ((reels?.slots || []).includes(name) && reels?.enabled !== false ? "Bot decides (usually a Reel)" : "Bot decides (usually a carousel)") : FORMAT_LABEL[v.format];
    const bits = [fmt];
    if (v.type !== "auto" && v.format !== "reel") bits.push(TYPE_LABEL[v.type]);  // Reels: Claude invents the idea
    if (v.genre && v.format !== "carousel") bits.push(`${v.format === "auto" ? "Reel genre " : ""}${genreName(v.genre)}`);
    if (v.style && v.format !== "carousel") bits.push(`${styleName(v.style)} style`);
    return bits.join(", ");
  }

  const activeRun = (runs, wf) => (runs || []).find((r) => (!wf || r.workflow === wf) && r.status !== "completed");

  // Mirrors slots.due() and main.publish() in the bot, so people see what a run will do
  // before they press the button. The bot makes the final call.
  function predict(overview, { slot, format, force, genre }) {
    const s = overview.schedule || {};
    const maxDay = s.max_per_day || 3;
    const gapMin = s.min_gap_minutes || 150;
    const t = today(overview);
    const now = localMinutes();
    const latest = overview.latest;
    const waiting = !overview.autoPublish && latest && whereDay(latest) === t.day && !latest.posted ? latest.slot : null;
    const plan = planFor(overview.slotPlan, t.day, s).slots;
    const slots = Object.entries(s.slots || {}).filter(([name]) => plan[name]).map(([name, v]) => ({ name, start: hmToMin(v.window[0]), end: hmToMin(v.window[1]), window: v.window }));
    const lastAt = t.posts.map((p) => p.at).filter(Boolean).sort().pop();
    const gap = lastAt ? (Date.now() - Date.parse(lastAt)) / 60e3 : Infinity;
    const out = { runs: false, slot: null, why: "", notes: [], warnings: [], publishes: overview.autoPublish };

    if (slot && slot !== "next") {
      if (t.done.has(slot) && !force) {
        out.why = `The ${slot} slot already posted today. Tick "Post anyway" to post it again.`;
      } else if (!plan[slot] && !force) {
        out.why = `The ${slot} slot is off in the slot plan today. Tick "Post anyway" to post in it anyway, or switch it on in Slots.`;
      } else {
        out.runs = true;
        out.slot = slot;
        out.why = t.done.has(slot) ? `Makes another ${slot} post (the ${slot} slot already posted today).` : `Makes the ${slot} slot's post now.`;
        if (t.posts.length >= maxDay && !force) {
          out.publishes = false;
          out.warnings.push(`There are already ${t.posts.length} posts today (the limit is ${maxDay}), so the bot will make the post but not publish it. Tick "Post anyway" to publish it too.`);
        }
      }
    } else if (t.posts.length >= maxDay && !force) {
      out.why = `There are already ${t.posts.length} posts today (the limit is ${maxDay}). Tick "Post anyway" for an extra post.`;
    } else if (gap < gapMin && !force) {
      out.why = `The last post went out ${Math.round(gap)} min ago and the bot waits ${gapMin} min between posts. Wait ${Math.ceil(gapMin - gap)} more min, or tick "Post anyway".`;
    } else {
      const open = slots.filter((x) => !t.done.has(x.name) && x.name !== waiting);
      const current = open.find((x) => x.start <= now && now < x.end);
      const next = open.find((x) => now < x.end);
      if (current) { out.runs = true; out.slot = current.name; out.why = `Makes the ${current.name} slot's post now (its window is open until ${current.window[1]} ${tzLabel()}).`; }
      else if (next) { out.runs = true; out.slot = next.name; out.why = `Makes the ${next.name} slot's post now, early (its window opens at ${next.window[0]} ${tzLabel()}).`; }
      else if (force) { out.runs = true; out.slot = "extra"; out.why = "Every slot today is done or closed, so this makes an extra post."; }
      else out.why = slots.length ? `Every slot today is done or closed. Tick "Post anyway" for an extra post.` : `No slots run today in the slot plan. Tick "Post anyway" for an extra post.`;
    }

    const ours = out.runs && out.slot !== "extra" ? queuedFor(overview, out.slot) : null;
    const usesOurs = ours && !(format !== "auto" && (format === "reel") !== ((ours.kind || "reel") === "reel"));
    if (usesOurs) out.notes.push(`The ${out.slot} slot has one of our own posts queued ("${ours.topic || ours.id}", ${kindLabel(ours)}), so this run posts that instead of making a new one.`);
    if (out.runs) {
      const reelsToday = t.posts.filter((p) => p.format === "reel").length;
      const reelCfg = overview.reels || {};
      const picked = plan[out.slot] || { format: "auto", type: "auto" };
      const autoReel = picked.format === "reel" || (picked.format === "auto" && (reelCfg.slots || []).includes(out.slot));
      if (usesOurs) { /* nothing is made, the upload is posted */ } else if (format === "reel" || (format === "auto" && autoReel)) {
        out.notes.push("Reels take about 10 to 15 minutes to make, check and upload.");
        if (format === "reel") out.notes.push("You picked a Reel, so it's made even if the week's Claude budget is spent (the lighter model makes it then), and uses more of your Claude plan.");
        if (format === "auto" && picked.format === "reel") out.notes.push(`The slot plan gives the ${out.slot} slot a Reel. If Claude can't make one (weekly budget, login), it posts a carousel.`);
        if (format === "reel" && picked.format !== "reel" && reelsToday >= (reelCfg.per_day || 1)) out.warnings.push(`A Reel already went out today (the plan is ${reelCfg.per_day || 1} a day).`);
      } else out.notes.push("Carousels usually take about 5 minutes to make and publish.");
      const makesReel = format === "reel" || (format === "auto" && autoReel);
      if (!usesOurs && makesReel) out.notes.push(Object.keys(GENRES).length ? `Claude invents a brand-new Reel following ${genre && genre !== "auto" ? `the genre ${genreName(genre)}` : picked.genre ? `the slot plan's genre, ${genreName(picked.genre)}` : "the next of your genres (they cycle in turn)"}. If Claude can't make one, the carousel follows the slot plan.` : "Claude invents each Reel's idea itself (or makes a sequel of a winning Reel), whatever the slot's content type. If Claude can't make one, the carousel follows the slot plan.");
      else if (!usesOurs) out.notes.push(picked.type !== "auto" ? `The slot plan makes this a${picked.type === "educational" ? "n" : ""} ${TYPE_LABEL[picked.type].toLowerCase()} post (educational if no safe trend is around); the bot picks the topic.` : "The bot picks the topic and the content type (educational, news, general trends or promotional) from what has been working, and keeps promotional posts to one a day.");
      if (force) out.warnings.push(`"Post anyway" skips the bot's own daily limits (${maxDay} a day, ${gapMin} min apart, one post per slot). Instagram's own cap of about 100 API posts a day still applies.`);
      if (!overview.autoPublish) out.publishes = false;
      if (!overview.autoPublish) out.notes.push("Manual approval is on, so the post will wait on the Overview page for someone to preview it and press Publish.");
      if (latest && !latest.posted && whereDay(latest) === t.day) out.warnings.push(`An unpublished draft ("${latest.topic}") is waiting. Making a new post replaces it as the latest draft.`);
      const busy = activeRun(overview.runs);
      if (busy) out.notes.push(`A ${busy.workflow} run is in progress, so this one will wait in line until it finishes.`);
    }
    return out;
  }

  function runLabel(r) {
    const wf = { calendar: "Content calendar", publish: "Publish", weekly: "Weekly recap", health: "Health check" }[r.workflow] || r.name;
    const secs = r.started_at && r.updated_at ? (Date.parse(r.updated_at) - Date.parse(r.started_at)) / 1000 : null;
    const timed = r.event === "schedule" || /\(timer\)/.test(r.title || ""); // timer = Cloudflare timer (timer/)
    const quick = r.workflow === "calendar" && timed && r.status === "completed" && r.conclusion === "success" && secs !== null && secs < 100;
    let badge;
    if (r.status !== "completed") badge = `<span class="badge info"><span class="dot pulse"></span>${r.status === "queued" || r.status === "waiting" || r.status === "pending" ? "Waiting" : "Running"}</span>`;
    else if (r.conclusion === "success") badge = quick ? `<span class="badge">Checked</span>` : `<span class="badge good">Done</span>`;
    else if (r.conclusion === "skipped" || r.conclusion === "cancelled") badge = `<span class="badge">${cap(r.conclusion)}</span>`;
    else badge = `<span class="badge bad">Failed</span>`;
    const how = timed ? "on schedule" : r.event === "workflow_dispatch" ? `started by hand` : r.event;
    return { wf, badge, how, quick, secs };
  }

  const runTime = (r, l) => (r.status !== "completed" ? `running for ${spell((Date.now() - Date.parse(r.started_at || r.created_at)) / 60e3)}` : l.secs ? `took ${spell(l.secs / 60)}` : "");
  const openSteps = new Set();   // runs whose steps are open, so a redraw keeps them open
  function runRow(r) {
    const l = runLabel(r);
    return `<div class="run" data-run="${r.id}">
      ${l.badge}
      <div class="run-main"><div class="title">${esc(l.wf)}${l.quick ? ' <span class="muted small">no post due</span>' : ""}</div>
      <div class="sub">${esc(fmtDate(r.created_at))}, ${esc(l.how)}${runTime(r, l) ? `, ${runTime(r, l)}` : ""}</div></div>
      <div class="row run-acts"><button class="btn btn-ghost btn-sm" data-steps="${r.id}" aria-expanded="${openSteps.has(String(r.id))}">Steps</button><a class="btn btn-ghost btn-sm" href="${esc(r.url)}" target="_blank" rel="noopener">GitHub</a></div>
      <div class="run-steps"></div>
    </div>`;
  }

  function stepIcon(s) {
    if (s.status !== "completed") return s.status === "in_progress" ? '<span class="spinner"></span>' : '<i class="st"></i>';
    return { success: '<i class="st st-ok">✓</i>', skipped: '<i class="st">–</i>', failure: '<i class="st st-bad">✕</i>', cancelled: '<i class="st">⊘</i>' }[s.conclusion] || '<i class="st">•</i>';
  }
  const STEP_WORD = { success: "done", skipped: "skipped", failure: "failed", cancelled: "cancelled" };
  const stepList = (jobs) => jobs.map((j) => `<ol class="steps">${j.steps.filter((s) => !/^(Set up job|Complete job|Post )/.test(s.name))
    .map((s) => `<li class="${s.status === "in_progress" ? "now" : s.status !== "completed" ? "wait" : s.conclusion || ""}">${stepIcon(s)}<span>${esc(s.name)}</span><span class="sr-only">, ${s.status === "completed" ? STEP_WORD[s.conclusion] || s.conclusion : s.status === "in_progress" ? "running now" : "waiting"}</span></li>`).join("")}</ol>`).join("");

  async function loadSteps(row, id) {
    const box = row.querySelector(".run-steps");
    if (!box.innerHTML) box.innerHTML = '<p class="muted small"><span class="spinner"></span> Loading the steps</p>';
    try {
      const { jobs } = await api(`/api/run?id=${id}`);
      if (openSteps.has(String(id))) box.innerHTML = stepList(jobs) || '<p class="muted small">No steps yet.</p>';
    } catch (e) {
      box.innerHTML = `<p class="error small">${esc(e.message)}</p>`;
    }
  }

  function wireRuns(root) {
    root.querySelectorAll("[data-steps]").forEach((b) => {
      const id = String(b.dataset.steps), row = b.closest(".run");
      if (openSteps.has(id)) loadSteps(row, id);
      b.onclick = () => {
        const open = !openSteps.has(id);
        if (open) openSteps.add(id); else openSteps.delete(id);
        b.setAttribute("aria-expanded", open);
        if (open) loadSteps(row, id); else row.querySelector(".run-steps").innerHTML = "";
      };
    });
  }

  // ---------------------------------------------------------------- Overview

  // An answer that is already on this device, without asking the server.
  async function peek(path) {
    if (!state.cache[path]) { const k = await disk.get(path); if (k && !state.cache[path] && state.me) state.cache[path] = { at: 0, saved: k.saved, data: k.data, text: k.text }; }
    const hit = state.cache[path];
    return hit && !hit.old ? hit.data : null;
  }
  // Puts each post's cover into the [data-cover] boxes once the list of picture files is here.
  function covers(files, root = page) {
    root.querySelectorAll("[data-cover]").forEach((el) => {
      const url = mediaFor({ folder: el.dataset.cover }, files)[0];
      if (url) el.insertAdjacentHTML("afterbegin", thumbs.img(url));
      el.removeAttribute("data-cover");
    });
    thumbs.watch(root);
  }

  function hello() {
    const h = new Date().getHours(), first = String((state.me && state.me.name) || "").trim().split(/\s+/)[0];
    return `${h < 5 ? "Still up" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening"}${first ? `, ${first}` : ""}`;
  }

  // Where the day stands, in one line and one sentence.
  function dayNow(o, t, plan, draft) {
    const s = o.schedule, now = localMinutes();
    const names = slotOrder(s).filter((n) => plan[n]);
    const win = (n) => s.slots[n].window.map(hmToMin);
    const made = draft && whereDay(draft) === t.day ? draft.slot : null;
    const left = names.filter((n) => !t.done.has(n));
    const cur = left.find((n) => win(n)[0] <= now && now < win(n)[1]);
    const next = left.find((n) => now < win(n)[0]);
    const posted = `${t.posts.length} of ${names.length} posted`;
    if (!names.length) return { line: "No slots run today", sub: "The slot plan is switched off for today, so the bot stays quiet." };
    if (made && !o.autoPublish && !t.done.has(made)) return { line: `The ${made} post is ready`, sub: `It waits for your yes. ${posted} so far.` };
    if (cur) return { line: `${cap(cur)} is open now`, sub: `The bot checks every 30 minutes until ${s.slots[cur].window[1]}, ${spell(win(cur)[1] - now)} from now.` };
    if (next) return { line: `${cap(next)} opens in ${spell(win(next)[0] - now)}`, sub: `${posted}. Next up at ${s.slots[next].window[0]}: ${planText(plan[next], o.reels, next).toLowerCase().replace("reel", "Reel")}.` };
    if (!left.length) return { line: "Today is done", sub: `${posted}. ${cap(names[0])} opens tomorrow at ${s.slots[names[0]].window[0]}.` };
    return { line: "Today's slots have closed", sub: `${posted}, ${left.length} missed. ${cap(names[0])} opens tomorrow at ${s.slots[names[0]].window[0]}.` };
  }

  // The day as a line: each slot's window, what went out and when, and where the clock is now.
  function dayTrack(o, t, plan) {
    const s = o.schedule, names = slotOrder(s);
    const starts = names.map((n) => hmToMin(s.slots[n].window[0]));
    const from = Math.max(0, Math.floor((Math.min(...starts, 420) - 60) / 60) * 60), to = 1440;
    const at = (m) => `${(((Math.max(from, Math.min(to, m)) - from) / (to - from)) * 100).toFixed(2)}%`;
    const hours = [];
    for (let h = Math.ceil(from / 180) * 180; h <= to - 60; h += 180) hours.push(h);
    const now = localMinutes();
    return `<div class="track" aria-hidden="true">
      <div class="track-line"><i class="track-past" style="width:${at(now)}"></i>
        ${names.map((n) => { const [a, b] = s.slots[n].window.map(hmToMin); return `<span class="track-win ${!plan[n] ? "off" : t.done.has(n) ? "done" : now >= b ? "gone" : now >= a ? "open" : ""}" style="left:${at(a)};width:calc(${at(b)} - ${at(a)})"><b>${esc(cap(n))}</b></span>`; }).join("")}
        ${t.posts.filter((p) => p.at).map((p) => `<span class="track-post" style="left:${at(localMinutes(p.at))}"></span>`).join("")}
        <span class="track-now" style="left:${at(now)}" data-from="${from}" data-to="${to}"><b>${localHM(new Date())}</b></span></div>
      <div class="track-hours">${hours.map((h) => `<span style="left:${at(h)}">${pad(h / 60)}</span>`).join("")}</div>
    </div>`;
  }

  // The last 14 days, slot by slot.
  function fortnight(o) {
    const s = o.schedule, names = slotOrder(s), day0 = localDay(), now = localMinutes();
    const by = {};
    (o.published || []).forEach((p) => { const k = `${whereDay(p)}|${whereSlot(p, s)}`; by[k] = by[k] || p; });
    let due = 0, out = 0;
    const cols = Array.from({ length: 14 }, (_, i) => addDays(day0, i - 13)).map((day) => {
      const plan = planFor(o.slotPlan, day, s).slots;
      const cells = names.map((n) => {
        const p = by[`${day}|${n}`], on = !!plan[n], over = day < day0 || now >= hmToMin(s.slots[n].window[1]);
        if (p || (on && over)) { due++; if (p) out++; }
        const kind = p ? (p.format === "reel" ? "reel" : "still") : !on ? "off" : over ? "miss" : "next";
        const word = p ? `${cap(p.format || "carousel")}: ${p.topic}` : { off: "Slot off", miss: "Nothing went out", next: "Still to come" }[kind];
        const label = `<b>${esc(`${weekday(day)} ${dayLabel(day)}, ${n}`)}</b><br>${esc(word)}`;
        return p ? `<button class="fn ${kind}" data-key="${esc(folderOf(p))}" data-tip="${esc(label)}" aria-label="${esc(`${dayLabel(day)}, ${n}. ${word}`)}"></button>` : `<span class="fn ${kind}" data-tip="${esc(label)}"></span>`;
      }).join("");
      return `<div class="fn-day${day === day0 ? " today" : ""}">${cells}<span>${esc(weekday(day).slice(0, 1))}<b>${Number(day.slice(8))}</b></span></div>`;
    }).join("");
    return { html: `<div class="fn-grid" style="--rows:${names.length}"><div class="fn-names">${names.map((n) => `<span>${esc(cap(n))}</span>`).join("")}<span></span></div>${cols}</div>`, due, out };
  }

  pages.overview = async function (v) {
    const [o, had, live0] = [await cached("/api/overview", 20), await peek("/api/posts"), await peek("/api/live")];
    setOffset(o.schedule.utc_offset);
    const t = today(o);
    const s = o.schedule;
    const now = localMinutes();
    const draft = o.latest && !o.latest.posted ? o.latest : null;
    const busy = activeRun(o.runs);
    const lastPost = (o.published || []).slice(-1)[0];
    const failed = (o.runs || []).filter((r) => r.status === "completed" && r.conclusion === "failure" && Date.now() - Date.parse(r.created_at) < 2 * 86400e3);

    const plan = planFor(o.slotPlan, t.day, s);
    const slotCards = slotOrder(s).map((name) => {
      const w = s.slots[name];
      const p = t.posts.find((x) => whereSlot(x, s) === name);
      const hours = `${esc(w.window[0])} to ${esc(w.window[1])}`;
      if (!plan.slots[name] && !p) {
        return `<div class="slot off"><div class="slot-main"><div class="slot-name">${esc(cap(name))}</div><div class="slot-when">${hours}</div><p>Off in the slot plan</p></div><span class="badge">Off today</span></div>`;
      }
      const [a, b] = w.window.map(hmToMin);
      const open = !p && now >= a && now < b;
      const made = !p && draft && draft.slot === name && whereDay(draft) === t.day;
      const ours = !p && !made && now < b && queuedFor(o, name);
      const status = p ? `<span class="badge good">Posted ${p.at ? localHM(p.at) : ""}</span>`
        : made ? '<span class="badge warn">Ready, needs a yes</span>'
        : open ? '<span class="badge info">Open now</span>' : now >= b ? '<span class="badge bad">Missed</span>' : '<span class="badge">Later</span>';
      const pic = p || made ? folderOf(p || draft) : "";
      return `<div class="slot ${p ? "done" : open || made ? "now" : ""}">
        ${pic ? `<button class="thumb" data-cover="${esc(pic)}" data-key="${esc(pic)}" aria-label="Open the ${esc(name)} post"></button>` : `<span class="thumb thumb-none" aria-hidden="true"></span>`}
        <div class="slot-main"><div class="slot-name">${esc(cap(name))}</div><div class="slot-when">${hours}</div>
          <p>${p ? esc(p.topic) : made ? esc(draft.topic) : ours ? `<a href="#/queue">${esc(ours.topic || "Our own upload")}</a>` : esc(planText(plan.slots[name], o.reels, name))}</p>
          ${p ? `<p class="muted small">${esc([cap(p.format || "carousel"), p.content_type || p.angle].filter(Boolean).join(", "))}</p>` : ours ? `<p class="muted small">Ours, from the queue: ${esc(kindLabel(ours))}</p>` : ""}</div>
        ${status}
      </div>`;
    }).join("");
    const extras = t.posts.filter((x) => !(s.slots || {})[whereSlot(x, s)]);
    const xp = o.crosspost || { facebook: false, youtube: false };
    const xpOn = [xp.facebook && "Facebook", xp.youtube && "YouTube Shorts"].filter(Boolean);
    const xpText = xp.unknown ? "Couldn't read these switches just now; reload to try again"
      : xpOn.length ? `Each Reel also goes to ${xpOn.join(" and ")} after Instagram` : "Reels go to Instagram only";
    const locked = isAdmin() ? "" : " Admins can change this.";
    const day = dayNow(o, t, plan.slots, draft);
    const two = fortnight(o);
    const planned = Math.min(s.max_per_day || 3, Object.keys(plan.slots).length);

    v.show(`
      <div class="page-head"><div><h1>Today, <em>at a glance</em></h1><p class="muted">${esc(hello())}. This is ${esc(o.brand || "RXT")}${o.handle ? ` (${esc(o.handle)})` : ""} for the day, with every time in ${tzLabel()}.</p></div>
        ${canPost() ? '<a class="btn" href="#/new">New post</a>' : ""}</div>
      ${o.alerts && o.alerts.length ? `<a class="notice bad" href="#/alerts"><b>${plural(o.alerts.length, "open alert")}</b><span>${o.alerts.slice(0, 2).map((a) => `${esc(alertName(a.title))}, ${esc(ago(a.updated_at))}`).join("; ")}</span><i>See alerts</i></a>`
      : failed.length ? `<a class="notice bad" href="#/runs"><b>${plural(failed.length, "run")} failed</b><span>In the last 2 days</span><i>See runs</i></a>` : ""}

      ${draft ? `<section class="card draft" id="draft">
        <button class="thumb" id="draft-thumb" data-cover="${esc(folderOf(draft))}" aria-label="Preview the draft"></button>
        <div class="draft-main">
          <p class="draft-flag"><span class="badge warn">Waiting to publish</span> Made for ${esc(draft.slot || "today")}, ${esc(dayLabel(draft.local_day || draft.day))}</p>
          <h2>${esc(draft.topic)}</h2>
          <p class="muted">${esc([cap(draft.format || "carousel"), draft.content_type, draft.reel_genre && genreName(draft.reel_genre), draft.reel_visual_style && styleName(draft.reel_visual_style)].filter(Boolean).join(", "))}</p>
          ${draft.caption ? `<p class="draft-cap">${esc(draft.caption.split("\n").filter((x) => x.trim() && !/^#/.test(x.trim())).slice(0, 3).join(" "))}</p>` : ""}
          <div class="row"><button class="btn" id="draft-view">Preview${canPost() ? " and publish" : ""}</button>${canPost() ? '<button class="btn btn-ghost" id="draft-posted" title="You put it on Instagram yourself: the bot will not post it">Mark as posted</button>' : ""}</div>
        </div></section>` : ""}

      <section class="card day" aria-label="Today's calendar">
        <div class="day-head"><div><h2 id="day-line">${esc(day.line)}</h2><p id="day-sub">${esc(day.sub)}</p></div><a class="btn btn-ghost btn-sm" href="#/slots">${canPost() ? "Change slots" : "Slot plan"}</a></div>
        ${dayTrack(o, t, plan.slots)}
        <div class="slots">${slotCards}</div>
        ${extras.length ? `<p class="small muted">Plus ${plural(extras.length, "extra post")} made with "Post anyway".</p>` : ""}
      </section>

      <div class="tiles ov-stats">
        <div class="tile"><div class="label">Posted today</div><div class="value key">${t.posts.length}<span class="of">of ${planned}</span></div><div class="sub">${planned - t.posts.length > 0 ? `${planned - t.posts.length} to go` : "All out"}</div></div>
        <div class="tile ov-last"><div class="label">Last post</div><div class="value">${lastPost ? esc(ago(lastPost.at).replace(" ago", "")) : "–"}</div><div class="sub">${lastPost ? `ago: ${esc(lastPost.topic)}` : "Nothing posted yet"}</div></div>
        <div class="tile"><div class="label">The bot right now</div><div class="value value-word">${busy ? "Working" : "Resting"}</div><div class="sub">${busy ? `<a href="#/runs?watch=${esc(busy.workflow)}&id=${esc(busy.id)}">${esc(runLabel(busy).wf)}</a>, started ${esc(ago(busy.created_at))}` : "Checks every 30 min in each window"}</div></div>
        <div class="tile" id="followers-tile" ${o.liveEnabled ? "" : "hidden"}><div class="label">Followers</div><div class="value" id="followers">${live0 && live0.account ? num(live0.account.followers_count) : "–"}</div><div class="sub">Live from Instagram</div></div>
      </div>

      <section class="card"><div class="card-head"><h2>Latest posts</h2><a href="#/posts">All posts</a></div><div class="film" id="latest-posts">${Array(6).fill('<span class="post-card sk"></span>').join("")}</div></section>

      <div class="grid grid-2 ov-pair">
        <section class="card"><div class="card-head"><h2>Last 14 days</h2><span class="muted">${two.due ? `${two.out} of ${two.due} slots went out` : ""}</span></div>
          ${two.html}
          <p class="keys"><span><i class="fn reel"></i>Reel</span><span><i class="fn still"></i>Carousel or photo</span><span><i class="fn miss"></i>Missed</span><span><i class="fn off"></i>Slot off</span></p></section>
        <section class="card"><div class="card-head"><h2>Recent runs</h2><a href="#/runs">All runs</a></div><div id="recent-runs">${(o.runs || []).filter((r) => !runLabel(r).quick).slice(0, 5).map(runRow).join("") || '<p class="empty">No runs yet.</p>'}</div></section>
      </div>

      <section class="card" id="settings"><div class="card-head"><h2>How the desk runs</h2></div>
        <div class="set-list">
          <div class="set"><div><b>Publishing</b><p class="muted small">${o.autoPublish ? "Posts go to Instagram by themselves." : "Each post waits here for a preview and Publish."}${locked}</p></div>
            <div class="seg" id="mode" role="radiogroup" aria-label="Publishing mode">
              <button data-v="auto" role="radio" aria-checked="${o.autoPublish}" class="${o.autoPublish ? "on" : ""}" ${isAdmin() ? "" : "disabled"}>Auto-publish</button>
              <button data-v="manual" role="radio" aria-checked="${!o.autoPublish}" class="${o.autoPublish ? "" : "on"}" ${isAdmin() ? "" : "disabled"}>Manual approval</button></div></div>
          <div class="set"><div><b>Also post Reels to</b><p class="muted small">${xpText}.${locked}</p></div>
            <div class="seg" id="xpost" role="group" aria-label="Also post Reels to">
              ${[["facebook", "Facebook"], ["youtube", "YouTube Shorts"]].map(([k, n]) => `<button data-v="${k}" aria-pressed="${!!xp[k]}" class="${xp[k] ? "on" : ""}" ${isAdmin() && !xp.unknown ? "" : "disabled"}>${n}</button>`).join("")}</div></div>
          <div class="set"><div><b>Reel model</b><p class="muted small">${o.reelModel === "sonnet" ? "Sonnet first, Opus if it fails: lighter on your Claude usage." : "Opus first, Sonnet if it fails: best quality."}${locked}</p></div>
            <div class="seg" id="reel-model" role="radiogroup" aria-label="Reel model">
              ${["opus", "sonnet"].map((m) => `<button data-v="${m}" role="radio" aria-checked="${o.reelModel === m}" class="${o.reelModel === m ? "on" : ""}" ${isAdmin() ? "" : "disabled"}>${m === "opus" ? "Opus" : "Sonnet"}</button>`).join("")}</div></div>
          <div class="set"><div><b>Reel style</b><p class="muted small">${o.reelStyle && o.reelStyle.rotate ? "Each Reel takes the next style in turn." : `The default look for new Reels${o.reelStyle ? ` (${o.reelStyle.engine === "web3d" ? "web 3D" : "Blender"})` : ""}.`}</p></div>
            <div class="row"><b>${o.reelStyle ? (o.reelStyle.rotate ? "Rotating" : esc(o.reelStyle.name)) : "–"}</b><a class="btn btn-ghost btn-sm" href="#/styles">${canPost() ? "Change" : "See styles"}</a></div></div>
        </div></section>`);

    wireRuns($("#recent-runs"));
    // A switch moves the moment you say yes; if the save fails it goes back and says why.
    const flip = async (group, b, call, done) => {
      const all = [...document.querySelectorAll(`${group} button`)];
      if (group === "#xpost") b.classList.toggle("on"); else all.forEach((x) => x.classList.toggle("on", x === b));
      all.forEach((x) => { x.disabled = true; });
      try { await call(); toast(done); } catch (e) { oops(e); }
      bust(["/api/overview"]);
      refresh();
    };
    document.querySelectorAll("#mode button").forEach((b) => {
      b.onclick = async () => {
        const enable = b.dataset.v === "auto";
        if (!isAdmin() || enable === o.autoPublish) return;
        const ok = await confirmBox(enable
          ? { title: "Switch to auto-publish?", body: "<p>The bot will publish each new post to Instagram as soon as it is made, up to 3 a day.</p>" + (draft ? "<p class=\"muted small\">The draft waiting now is not published by this; publish it from the Overview if you want it out.</p>" : ""), ok: "Switch to auto-publish" }
          : { title: "Switch to manual approval?", body: "<p>The bot keeps making posts on schedule, but each one waits on this Overview page. Someone previews it and presses <b>Publish</b> to send it to Instagram.</p><div class=\"callout warn\"><strong>Approve each draft before the next slot</strong>Only the newest draft can be published: when the next slot makes a new post, an unapproved draft is replaced.</div><p class=\"muted small\">This sets the AUTO_PUBLISH repository variable to false.</p>", ok: "Switch to manual approval" });
        if (!ok) return;
        flip("#mode", b, () => api("/api/autopublish", { method: "POST", body: { enabled: enable } }), enable ? "Auto-publish is on" : "Manual approval is on");
      };
    });
    document.querySelectorAll("#reel-model button").forEach((b) => {
      b.onclick = () => {
        if (!isAdmin() || b.dataset.v === o.reelModel) return;
        flip("#reel-model", b, () => api("/api/reelmodel", { method: "POST", body: { model: b.dataset.v } }), `Reels now use ${b.dataset.v === "opus" ? "Opus" : "Sonnet"} first`);
      };
    });
    document.querySelectorAll("#xpost button").forEach((b) => {
      b.onclick = async () => {
        if (!isAdmin() || xp.unknown) return;
        const k = b.dataset.v, enable = !xp[k];
        const name = k === "facebook" ? "Facebook" : "YouTube Shorts";
        const keys = k === "facebook" ? "<code>FB_PAGE_ID</code> and <code>FB_PAGE_TOKEN</code>" : "<code>YT_CLIENT_ID</code>, <code>YT_CLIENT_SECRET</code> and <code>YT_REFRESH_TOKEN</code>";
        const ok = await confirmBox(enable
          ? { title: `Post Reels to ${name} too?`, body: `<p>Each new Reel goes to ${name} with the same video and caption, right after it is live on Instagram. Carousels stay on Instagram.</p><p class="muted small">It needs the GitHub secrets ${keys}. Until they are set, the bot skips ${name} and says why in the run's log; Instagram posts as usual.</p>`, ok: `Post to ${name}` }
          : { title: `Stop posting Reels to ${name}?`, body: `<p>New Reels will no longer go to ${name}. Reels already on ${name} stay there.</p>`, ok: "Stop" });
        if (!ok) return;
        flip("#xpost", b, () => api("/api/crosspost", { method: "POST", body: { network: k, enabled: enable } }), enable ? `Reels now also go to ${name}` : `Reels no longer go to ${name}`);
      };
    });

    // pictures, latest posts and followers: at once when they are here already, otherwise as they arrive
    const pictures = (files) => {
      if (!v.live() || !$("#latest-posts")) return;
      const list = postList(files, o.schedule);
      covers(files);
      const strip = $("#latest-posts"), x = strip.scrollLeft;
      strip.innerHTML = list.slice(0, 8).map((p) => postCard(p, files, state.cache["/api/live"]?.data, true)).join("") || '<p class="empty">No posts yet.</p>';
      strip.scrollLeft = x;
      thumbs.watch(strip);
      wirePostCards(strip, list.slice(0, 8), files);
      const open = (key) => openPost(list.find((p) => folderOf(p) === key), files, { list });
      page.querySelectorAll(".slot .thumb[data-key], .fn[data-key]").forEach((b) => { b.onclick = () => (draft && b.dataset.key === folderOf(draft) ? view() : open(b.dataset.key)); });
      const view = () => openPost({ ...draft, draft: true }, files, { onPublish: canPost() ? () => publishDraft(o, draft) : null });
      if (draft) $("#draft-thumb").onclick = $("#draft-view").onclick = view;
    };
    if (draft) {
      $("#draft-thumb").onclick = $("#draft-view").onclick = () => toast("One moment: the preview is still loading");
      if ($("#draft-posted")) $("#draft-posted").onclick = () => markDraftPosted(draft);
    }
    if (had) pictures(had);
    cached("/api/posts", 30).then((files) => { if (files !== had) pictures(files); }).catch((e) => {
      if (!v.live() || had) return;
      $("#latest-posts").innerHTML = `<p class="error small">${esc(e.message)}</p>`;
      if (draft) $("#draft-thumb").onclick = $("#draft-view").onclick = () => openPost({ ...draft, draft: true }, { folders: {}, rawBase: "" }, { onPublish: canPost() ? () => publishDraft(o, draft) : null });
    });
    if (o.liveEnabled) cached("/api/live", 300).then((l) => { if (l.account && v.live() && $("#followers")) $("#followers").textContent = num(l.account.followers_count); }).catch(() => {});

    // The clock on the day's line moves by itself; the page is asked for news only while the bot is working.
    every(30000, () => {
      const n = $(".track-now");
      if (!n) return;
      const m = localMinutes(), a = Number(n.dataset.from), b = Number(n.dataset.to), at = `${((Math.max(a, m) - a) / (b - a)) * 100}%`;
      n.style.left = at;
      n.firstElementChild.textContent = localHM(new Date());
      $(".track-past").style.width = at;
      const d = dayNow(o, today(o), plan.slots, draft);
      $("#day-line").textContent = d.line;
      $("#day-sub").textContent = d.sub;
      if (busy) check(["/api/overview"], { "/api/overview": state.cache["/api/overview"]?.text }, routeSeq);
    });
  };

  async function publishDraft(o, draft) {
    publishDraft.force = false;
    const t = today(o);
    const slotDone = draft.slot && t.done.has(draft.slot);
    const full = t.posts.length >= (o.schedule.max_per_day || 3);
    const oldDay = (draft.local_day || draft.day) !== t.day;
    const needsForce = slotDone || full || (!draft.slot && t.posts.length > 0);
    const body = `<p><b>${esc(draft.topic)}</b> will go to Instagram now (${esc(draft.format || "carousel")}).</p>
      ${oldDay ? `<div class="callout warn">This draft was made for ${esc(dayLabel(draft.local_day || draft.day))}. Check it still fits today.</div>` : ""}
      ${needsForce ? `<div class="callout warn"><strong>Today's limit is already used</strong>${slotDone ? `The ${esc(draft.slot)} slot already posted today.` : full ? `There are already ${t.posts.length} posts today.` : "A post already went out today."}
        <label class="check" style="margin-top:6px"><input type="checkbox" id="pub-force"><span>Post anyway</span></label></div>` : ""}`;
    const asked = confirmBox({ title: "Publish this post?", body, ok: "Publish to Instagram" });
    // The bot refuses a publish over today's limit unless "Post anyway" is ticked, so ask for the tick first.
    if (needsForce) $('#modal [data-act="yes"]').disabled = true;
    const ok = await asked;
    if (!ok) return;
    const force = needsForce ? !!publishDraft.force : false;
    try {
      // the folder pins the publish to this exact draft: the bot refuses any other one
      const res = await api("/api/publish", { method: "POST", body: { force, folder: draft.folder || "" } });
      toast("Publishing started. It takes a few minutes.");
      bust();
      location.hash = `#/runs?watch=publish&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
    } catch (e) {
      oops(e, 8000);
      if (e.data?.changed && e.data.latest) showNewDraft(e.data.latest);
    }
  }
  // Harish (2026-12-15): the draft he was viewing was replaced, so nothing was posted. Refresh the
  // Overview and open the new draft's preview, with its own Publish button, for a fresh look.
  async function showNewDraft(latest) {
    bust();
    refresh();
    try {
      const o = await cached("/api/overview", 0);
      const draft = latest; // straight from the server's check, newer than any cached Overview
      const files = (await cached("/api/posts", 0).catch(() => null)) || { folders: {}, rawBase: "" };
      openPost({ ...draft, draft: true }, files, { onPublish: canPost() ? () => publishDraft(o, draft) : null });
    } catch { /* the Overview still shows the new draft */ }
  }
  // Harish (2026-12-08): he posted the bot's draft on Instagram himself; the bot must not post it again.
  async function markDraftPosted(draft) {
    const ok = await confirmBox({
      title: "Mark as posted?",
      body: `<p>Only press this after you have put <b>${esc(draft.topic)}</b> on Instagram yourself. The bot then counts it as posted and never posts it, even if a run is waiting to post it right now.</p>
        <p class="muted small">Press it soon after posting (within about 15 minutes), so the bot can match it to your Instagram post and measure how it does.</p>`,
      ok: "Mark as posted",
    });
    if (!ok) return;
    try {
      await api("/api/draft/posted", { method: "POST", body: { folder: draft.folder || "" } });
      toast("Marked as posted. The bot won't post it.");
      bust();
      refresh();
    } catch (e) { oops(e); }
  }

  // the checkbox lives inside the confirm box, which is removed on close: remember its value
  document.addEventListener("change", (e) => {
    if (e.target.id !== "pub-force") return;
    publishDraft.force = e.target.checked;
    const yes = $('#modal [data-act="yes"]');
    if (yes) yes.disabled = !e.target.checked;
  });

  // ---------------------------------------------------------------- New post

  pages.new = async function (v) {
    const [o, gd] = await Promise.all([cached("/api/overview", 15), cached("/api/slots", 15).catch(() => ({ genres: [] }))]);
    const genres = gd.genres || [];
    noteGenres(genres);
    const styles = gd.styles || [];
    noteStyles(styles);
    setOffset(o.schedule.utc_offset);
    if (!canPost()) {
      v.show(`<div class="page-head"><div><h1>Make a <em>new post</em></h1></div></div><div class="callout">Your role is <b>viewer</b>, so you can see everything but not make posts. Ask an admin to make you an editor.</div>`);
      return;
    }
    const slots = Object.entries(o.schedule.slots || {});
    const ask = query();   // #/new?format=reel&genre=...: a genre's or a style's own "Make a Reel" link
    const pick = (k, list, d) => (list.includes(ask.get(k)) ? ask.get(k) : d);
    const fmt0 = pick("format", ["auto", "carousel", "reel"], "auto"), style0 = pick("style", styles.map((g) => g.id), "auto"), genre0 = pick("genre", genres.map((g) => g.id), "auto");
    const poster = (id) => `https://raw.githubusercontent.com/${o.repo || ""}/${o.branch || "main"}/reel_styles/${encodeURIComponent(id)}/poster.jpg`;
    v.show(`
      <div class="page-head"><div><h1>Make a <em>new post</em></h1><p class="muted">Make a post right now instead of waiting for the calendar.</p></div></div>
      <div class="grid grid-side new-grid">
        <form class="card" id="new-form">
          <fieldset><legend>Slot</legend><div class="choices">
            <label class="choice"><input type="radio" name="slot" value="next" checked><span>Next open slot<small>recommended</small></span></label>
            ${slots.map(([n, v]) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}"><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}
          </div></fieldset>
          <fieldset><legend>Format</legend><div class="choices">
            <label class="choice"><input type="radio" name="format" value="auto" ${fmt0 === "auto" ? "checked" : ""}><span>Let the bot decide<small>follows the slot plan</small></span></label>
            <label class="choice"><input type="radio" name="format" value="carousel" ${fmt0 === "carousel" ? "checked" : ""}><span>Carousel<small>7 slides</small></span></label>
            <label class="choice"><input type="radio" name="format" value="reel" ${fmt0 === "reel" ? "checked" : ""}><span>Reel<small>20–35 s video</small></span></label>
          </div></fieldset>
          ${genres.length ? `<fieldset id="genre-box"><legend>Reel genre</legend>
            <select name="genre" class="genre-select" aria-label="Reel genre"><option value="auto">Follow the slot plan (or take turns)</option>${genres.map((g) => `<option value="${esc(g.id)}" ${g.id === genre0 ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select>
            <p class="small muted">Used if this post is a Reel. Claude follows the genre's prompt and invents a brand-new Reel. <a href="#/genres">Edit genres</a></p></fieldset>` : ""}
          ${styles.length > 1 ? `<fieldset id="style-box"><legend>Reel style</legend>
            <div class="looks">
              <label class="look look-auto"><input type="radio" name="style" value="auto" ${style0 === "auto" ? "checked" : ""}><span><i></i><b>Automatic</b><small>${gd.rotate ? "Styles take turns" : `Default${gd.defaultStyle ? `: ${esc(styleName(gd.defaultStyle))}` : ""}`}</small></span></label>
              ${styles.map((g) => `<label class="look"><input type="radio" name="style" value="${esc(g.id)}" ${style0 === g.id ? "checked" : ""}><span><i>${o.repo ? `<img src="${esc(poster(g.id))}" alt="" loading="lazy" decoding="async">` : ""}</i><b>${esc(g.name)}</b></span></label>`).join("")}
            </div>
            <p class="small muted">How the Reel looks. Automatic follows the slot plan first. <a href="#/styles">See styles</a></p></fieldset>` : ""}
          <fieldset><legend>Limits</legend>
            <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits: ${o.schedule.max_per_day || 3} posts a day, ${o.schedule.min_gap_minutes || 150} min apart, one per slot.</span></span></label>
          </fieldset>
          <div class="form-foot"><p id="go-line" class="small" aria-live="polite"></p><button class="btn" type="submit" id="go">Make the post</button></div>
        </form>
        <aside class="stack side">
          <div class="card" id="prediction"></div>
          <div class="card"><h2>Today so far</h2><div id="today-mini"></div></div>
        </aside>
      </div>`);
    page.querySelectorAll(".look img").forEach((i) => { i.onerror = () => i.remove(); });

    const t = today(o);
    $("#today-mini").innerHTML = t.posts.length ? `<ul class="mini-list">${t.posts.map((p) => `<li><b>${p.at ? localHM(p.at) : ""}</b><span>${esc(p.topic)}<small class="muted">${esc(cap(whereSlot(p, o.schedule)))}, ${esc(p.format || "carousel")}</small></span></li>`).join("")}</ul>` : '<p class="muted">Nothing posted yet today.</p>';

    const form = $("#new-form");
    const read = () => ({ slot: form.slot.value, format: form.format.value, force: form.force.checked, genre: form.genre ? form.genre.value : "auto", style: form.style ? form.style.value : "auto" });
    const update = () => {
      if ($("#genre-box")) $("#genre-box").hidden = form.format.value === "carousel";
      if ($("#style-box")) $("#style-box").hidden = form.format.value === "carousel";
      const p = predict(o, read());
      $("#prediction").innerHTML = `<h2>What will happen</h2>
        <div class="callout ${p.runs ? (p.publishes ? "good" : "info") : "warn"}"><strong>${p.runs ? (p.publishes ? "A new post will be made and published" : "A new post will be made, not published yet") : "Nothing will be posted"}</strong>${esc(p.why)}</div>
        ${p.warnings.length ? `<div class="callout warn"><strong>Heads up</strong><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : ""}
        ${p.notes.length ? `<ul class="small muted notes">${p.notes.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}`;
      $("#go-line").textContent = p.why;
      $("#go").disabled = !p.runs;
      $("#go").textContent = p.runs ? (p.publishes ? "Make and publish the post" : "Make the post") : "Nothing to post";
      return p;
    };
    form.addEventListener("change", update);
    update();
    form.onsubmit = async (e) => {
      e.preventDefault();
      const input = read();
      const p = update();
      if (!p.runs) return;
      const ok = await confirmBox({
        title: p.publishes ? "Make and publish a post now?" : "Make a post now?",
        body: `<p>${esc(p.why)}</p><dl class="kv"><dt>Slot</dt><dd>${esc(cap(input.slot === "next" ? p.slot + " (next open)" : input.slot))}</dd><dt>Format</dt><dd>${esc(input.format === "auto" ? "Bot decides" : cap(input.format))}</dd>${input.format !== "carousel" && input.genre !== "auto" ? `<dt>Reel genre</dt><dd>${esc(genreName(input.genre))}</dd>` : ""}${input.format !== "carousel" && input.style !== "auto" ? `<dt>Reel style</dt><dd>${esc(styleName(input.style))}</dd>` : ""}<dt>Post anyway</dt><dd>${input.force ? "Yes" : "No"}</dd></dl>
          ${p.warnings.length ? `<div class="callout warn"><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : ""}
          ${p.publishes ? '<p class="small muted">It goes to Instagram automatically when it is ready.</p>' : ""}`,
        ok: p.publishes ? "Make and publish" : "Make the post",
      });
      if (!ok) return;
      $("#go").disabled = true;
      $("#go").innerHTML = '<span class="spinner"></span> Starting…';
      try {
        const res = await api("/api/trigger", { method: "POST", body: input });
        bust();
        location.hash = `#/runs?watch=calendar&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
      } catch (err) {
        oops(err);
        update();
      }
    };
  };

  // ---------------------------------------------------------------- Queue (our own uploads)

  // Our own Reels, photos and carousels, each given a day and a slot. They live in queue/ in the
  // repo; when the calendar runs that slot on that day it posts the upload instead of making a post.
  const KIND_LABEL = { reel: "Reel", image: "Photo", carousel: "Carousel" };
  const TRIAL_LABEL = { auto: "Shared with followers if it does well", manual: "We decide in the Instagram app" };
  const kindLabel = (x) => ((x.kind || "reel") === "reel" && x.trial ? "Trial Reel" : KIND_LABEL[x.kind || "reel"]);
  const ANGLE_LABEL = { educational: "Educational", promotional: "Promotional", "trend-tied": "News or trend", "general trends": "Fun trend" };
  const MAX_VIDEO = 70 * 1024 * 1024; // base64 adds a third; Cloudflare takes 100 MB per request
  const MAX_IMAGE = 20 * 1024 * 1024;
  const QUEUE_DAYS = 14;

  function addDays(day, n) {
    const d = new Date(`${day}T00:00:00Z`);
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  const weekday = (day) => ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][new Date(`${day}T00:00:00Z`).getUTCDay()];
  const mb = (n) => `${(n / 1024 / 1024).toFixed(n < 10 * 1024 * 1024 ? 1 : 0)} MB`;

  // Where an entry stands, worked out the same way queued.py and slots.py decide.
  function queueStatus(x, q) {
    if (x.used && x.used.failed) return { cls: "bad", text: "Could not post", note: x.used.failed };
    if (x.used) {
      const p = (q.published || []).find((e) => e.folder === x.used.folder);
      if (p) return { cls: "good", text: `Posted ${p.at ? fmtDate(p.at) + " " + tzLabel() : ""}` };
      if (q.latest && q.latest.folder === x.used.folder && !q.latest.posted) return { cls: "warn", text: "Made, waiting for Publish", note: "Manual approval is on: publish it from the Overview." };
      return { cls: "", text: `Taken ${dayLabel(x.used.local_day)}` };
    }
    const t = today(q);
    const win = (q.schedule.slots || {})[x.slot];
    const closed = win && localMinutes() >= hmToMin(win.window[1]);
    // the slot must run on a day for the upload to go out (slot plan, Slots page)
    const base = x.not_before < t.day ? t.day : x.not_before;
    const missed = x.not_before < t.day || (x.not_before === t.day && (closed || t.done.has(x.slot)));
    const runsOn = nextRunDay(q, x.slot, base, base === t.day && (closed || t.done.has(x.slot)));
    if (runsOn === null) return { cls: "warn", text: `Waiting: the ${x.slot} slot is off`, note: `The slot plan has the ${x.slot} slot switched off, so this goes out once it is back on. Change it in Slots, or move this post.` };
    if (missed) {
      return { cls: "warn", text: `Missed, goes out ${runsOn === t.day ? "today" : runsOn === addDays(t.day, 1) ? "tomorrow" : weekday(runsOn) + " " + dayLabel(runsOn)}, ${x.slot}`, note: "The slot was already used or closed, so the calendar posts it in the same slot the next day that slot runs." };
    }
    if (runsOn !== base) {
      return { cls: "warn", text: `Goes out ${weekday(runsOn)} ${dayLabel(runsOn)}`, note: `The ${x.slot} slot is off on ${dayLabel(base)} in the slot plan, so it waits for the next day the slot runs.` };
    }
    if (x.not_before === t.day) return { cls: "info", text: `Today, ${x.slot} (${win ? win.window.join("–") : ""} ${tzLabel()})` };
    return { cls: "", text: "Waiting" };
  }

  // The first day from `day` on (skipping `day` itself when `skipFirst`) whose slot plan runs this
  // slot; null if it is off for the next 60 days.
  function nextRunDay(q, slot, day, skipFirst) {
    for (let i = skipFirst ? 1 : 0; i < 60; i++) {
      const d = addDays(day, i);
      if (planFor(q.slotPlan, d, q.schedule).slots[slot]) return d;
    }
    return null;
  }

  const queuedMedia = (x) => x.media || (x.video ? [x.video] : []); // older hand-made entries have "video"

  function queueThumb(x, q) {
    const m = queuedMedia(x)[0];
    if (!m || x.used) return `<div class="q-thumb"><span>${esc(kindLabel(x))}</span></div>`;
    if ((x.kind || "reel") === "reel") return `<button class="q-thumb" data-play="${esc(x.id)}" aria-label="Play the video"><span>▶</span></button>`;
    return `<div class="q-thumb"><img src="${esc(q.rawBase + m)}" alt="" loading="lazy" decoding="async">${queuedMedia(x).length > 1 ? `<span class="q-count">${queuedMedia(x).length}</span>` : ""}</div>`;
  }

  function queueRow(x, q) {
    const s = queueStatus(x, q);
    const open = !x.used;
    return `<div class="q-row" data-id="${esc(x.id)}">
      ${queueThumb(x, q)}
      <div class="q-main">
        <div class="title">${esc(x.topic || x.id)}</div>
        <div class="muted small">${esc(kindLabel(x))}, ${esc(weekday(x.not_before || ""))} ${esc(dayLabel(x.not_before))}, ${esc(cap(x.slot))}, ${esc(ANGLE_LABEL[x.angle] || cap(x.angle || "educational"))}${x.added_by ? `, added by ${esc(x.added_by)}` : ""}</div>
        <div><span class="badge ${s.cls}">${esc(s.text)}</span>${s.note ? ` <span class="muted small">${esc(s.note)}</span>` : ""}</div>
      </div>
      ${open && canPost() ? `<div class="row"><button class="btn btn-ghost btn-sm" data-edit="${esc(x.id)}">Edit</button><button class="btn btn-ghost btn-sm" data-del="${esc(x.id)}">Remove</button></div>` : ""}
    </div>`;
  }

  function queueCalendar(q) {
    const t = today(q);
    const slots = Object.entries(q.schedule.slots || {});
    const waiting = (q.items || []).filter((x) => !x.used);
    const rows = [];
    for (let i = 0; i < QUEUE_DAYS; i++) {
      const day = addDays(t.day, i);
      const cells = slots.map(([name, v]) => {
        const x = waiting.find((e) => e.not_before === day && e.slot === name);
        const on = planFor(q.slotPlan, day, q.schedule).slots[name];
        if (x) return `<td><button class="q-chip ${on ? "" : "q-off"}" data-open="${esc(x.id)}" title="${esc(x.topic || "")}">${(x.kind || "reel") !== "reel" && queuedMedia(x)[0] ? `<img src="${esc(q.rawBase + queuedMedia(x)[0])}" alt="" loading="lazy" decoding="async">` : ""}<b>${esc(kindLabel(x))}</b><span>${esc(x.topic || x.id)}</span></button></td>`;
        const gone = i === 0 && (t.done.has(name) || localMinutes() >= hmToMin(v.window[1]));
        if (gone) return `<td><span class="q-free muted">${t.done.has(name) ? "Posted" : on ? "Closed" : "Off"}</span></td>`;
        if (!on) return `<td><span class="q-free q-off muted" title="Off in the slot plan">Off</span></td>`;
        const label = on.format === "auto" ? "Bot post" : `Bot ${FORMAT_LABEL[on.format].toLowerCase()}`;
        return `<td>${canPost() ? `<button class="q-free" data-pick="${day}|${esc(name)}">${esc(label)}<span>Add ours</span></button>` : `<span class="q-free muted">${esc(label)}</span>`}</td>`;
      }).join("");
      rows.push(`<tr><th scope="row">${esc(weekday(day))} <span class="muted">${esc(i === 0 ? "today" : fmtDate(`${day}T06:30:00Z`, false))}</span></th>${cells}</tr>`);
    }
    return `<div class="q-cal-wrap"><table class="q-cal"><thead><tr><th></th>${slots.map(([n, v]) => `<th>${esc(cap(n))}<span class="muted small">${esc(v.window[0])}–${esc(v.window[1])}</span></th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
  }

  pages.queue = async function (v) {
    const q = await cached("/api/queue", 15);
    setOffset(q.schedule.utc_offset);
    const t = today(q);
    const items = q.items || [];
    const waiting = items.filter((x) => !x.used).sort((a, b) => (a.not_before + a.slot).localeCompare(b.not_before + b.slot));
    const done = items.filter((x) => x.used).sort((a, b) => (b.used.local_day || "").localeCompare(a.used.local_day || "")).slice(0, 12);
    const slots = Object.entries(q.schedule.slots || {});
    v.show(`
      <div class="page-head"><div><h1>Our own <em>posts</em></h1><p class="muted">Upload a Reel, a photo or a carousel and pick its day and slot. The calendar posts it then, instead of making a post itself.</p></div></div>
      <div class="grid grid-2 q-top">
        ${canPost() ? `<form class="card" id="q-form" data-guard novalidate>
          <div class="card-head"><h2>Add a post</h2><button type="button" class="linkish small" id="q-forget" hidden>Start over</button></div>
          <fieldset><legend>What is it?</legend><div class="choices">
            <label class="choice"><input type="radio" name="kind" value="reel" checked><span>Reel<small>one video, 3 s to 15 min</small></span></label>
            <label class="choice"><input type="radio" name="kind" value="image"><span>Photo<small>one picture</small></span></label>
            <label class="choice"><input type="radio" name="kind" value="carousel"><span>Carousel<small>2 to 10 pictures</small></span></label>
          </div></fieldset>
          <fieldset><legend id="q-files-label">Video</legend>
            <label class="q-drop" id="q-drop"><input type="file" id="q-file"><span id="q-drop-text">Choose a video</span><small class="muted q-drop-hint">or drop it here</small></label>
            <div class="q-previews" id="q-previews"></div>
            <p class="small muted" id="q-file-hint"></p>
          </fieldset>
          <fieldset><legend><label for="q-caption">Caption</label></legend>
            <textarea id="q-caption" rows="6" placeholder="The words and hashtags that go under the post"></textarea>
            <p class="small muted"><span id="q-count">0</span>${q.captionFooter ? `, this line is added at the end: <i>${esc(q.captionFooter)}</i>` : ""}</p>
          </fieldset>
          <fieldset><legend>When</legend>
            <div class="row"><input type="date" id="q-day" min="${t.day}" value="${t.day}" aria-label="Day"><span class="muted small" id="q-day-note"></span></div>
            <div class="choices">${slots.map(([n, v], i) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}" ${i === 0 ? "checked" : ""}><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}</div>
          </fieldset>
          <fieldset><legend><label for="q-angle">Kind of post</label></legend>
            <select id="q-angle">${Object.entries(ANGLE_LABEL).map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")}</select>
            <p class="small muted">Only used so the bot balances its own posts around it (for example, one promotional post a day).</p>
          </fieldset>
          <fieldset id="q-cover-box"><legend><label for="q-cover">Cover frame</label></legend>
            <div class="row"><input type="number" id="q-cover" min="0" step="0.5" value="1"><span class="muted small">seconds into the video</span></div>
          </fieldset>
          <fieldset id="q-trial-box"><legend>Trial Reel</legend>
            <label class="check"><input type="checkbox" id="q-trial"><span><b>Post as a trial Reel</b><small class="muted">Instagram shows it to people who don't follow us first, so we can test it before our followers see it.</small></span></label>
            <div class="choices" id="q-trial-how" hidden>
              <label class="choice"><input type="radio" name="trial" value="auto" checked><span>Share if it does well<small>Instagram decides from how it does</small></span></label>
              <label class="choice"><input type="radio" name="trial" value="manual"><span>I'll decide<small>share it in the Instagram app</small></span></label>
            </div>
          </fieldset>
          <div id="q-check"></div>
          <div class="q-progress" id="q-progress" hidden><div></div><span class="small muted"></span></div>
          <div class="form-foot"><button class="btn" type="submit" id="q-go">Add to the queue</button></div>
        </form>` : `<div class="card"><h2>Add a post</h2><div class="callout">Your role is <b>viewer</b>, so you can see the queue but not add to it. Ask an admin to make you an editor.</div></div>`}
        <div class="card"><div class="card-head"><h2>Next ${QUEUE_DAYS} days</h2><span class="muted small">times in ${tzLabel()}</span></div>
          ${queueCalendar(q)}
          <p class="small muted">Each slot posts one of ours if one is queued, otherwise the bot makes its post as usual. The daily limits still apply: one post per slot, ${q.schedule.max_per_day || 3} a day, ${q.schedule.min_gap_minutes || 150} min apart.</p>
        </div>
      </div>
      <div class="card"><div class="card-head"><h2>Waiting</h2><span class="muted small">${waiting.length} post${waiting.length === 1 ? "" : "s"}</span></div>
        <div id="q-waiting">${waiting.map((x) => queueRow(x, q)).join("") || '<p class="empty">Nothing queued yet. Add a post and it shows up here and on the calendar.</p>'}</div></div>
      ${done.length ? `<div class="card"><div class="card-head"><h2>Already taken</h2><a href="#/posts" class="small">See them in Posts</a></div><div>${done.map((x) => queueRow(x, q)).join("")}</div></div>` : ""}`);

    wireQueueList(q);
    page.querySelectorAll("[data-open]").forEach((b) => { b.onclick = () => openQueued(q, b.dataset.open); });
    if (!canPost()) return;
    wireQueueForm(q);
  };

  function wireQueueList(q) {
    page.querySelectorAll("[data-play]").forEach((b) => { b.onclick = () => openQueued(q, b.dataset.play); });
    page.querySelectorAll("[data-edit]").forEach((b) => { b.onclick = () => editQueued(q, b.dataset.edit); });
    page.querySelectorAll("[data-del]").forEach((b) => {
      b.onclick = async () => {
        const x = q.items.find((e) => e.id === b.dataset.del);
        const ok = await confirmBox({ title: "Remove this post from the queue?", body: `<p><b>${esc(x.topic || x.id)}</b> (${esc(kindLabel(x))}, ${esc(dayLabel(x.not_before))} ${esc(x.slot)}) will not be posted, and its uploaded files are deleted. The bot makes its own post in that slot instead.</p>`, ok: "Remove", danger: true });
        if (!ok) return;
        try {
          await api("/api/queue/delete", { method: "POST", body: { id: x.id } });
          toast("Removed from the queue");
          bust();
          refresh();
        } catch (e) { oops(e); }
      };
    });
  }

  // A look at one queued post: its pictures or video, caption and when it goes out.
  function openQueued(q, id) {
    const x = q.items.find((e) => e.id === id);
    if (!x) return;
    const s = queueStatus(x, q);
    const isReel = (x.kind || "reel") === "reel";
    const urls = x.used ? [] : queuedMedia(x).map((m) => q.rawBase + m);
    openModal(`<h2 id="modal-title">${esc(x.topic || x.id)}</h2>
      <div class="detail">
        <div class="viewer">${isReel ? `<div class="frame reel" id="q-frame">${urls[0] ? '<span class="spinner"></span>' : '<span class="muted">The file was removed after posting</span>'}</div>`
          : `<div class="frame"><img src="${esc(urls[0] || "")}" alt="Picture 1" id="q-img"></div>${urls.length > 1 ? `<div class="strip">${urls.map((u, i) => `<button data-i="${i}" class="${i ? "" : "on"}" aria-label="Picture ${i + 1}"><img src="${esc(u)}" alt=""></button>`).join("")}</div>` : ""}`}</div>
        <div class="stack">
          <dl class="kv"><dt>Kind</dt><dd>${esc(kindLabel(x))}</dd><dt>Day</dt><dd>${esc(weekday(x.not_before))} ${esc(dayLabel(x.not_before))}</dd><dt>Slot</dt><dd>${esc(cap(x.slot))}</dd>
            ${isReel && x.trial ? `<dt>Trial</dt><dd>Shown to non-followers first. ${esc(TRIAL_LABEL[x.trial] || "")}.</dd>` : ""}
            <dt>Status</dt><dd><span class="badge ${s.cls}">${esc(s.text)}</span></dd>${x.added_by ? `<dt>Added by</dt><dd>${esc(x.added_by)}${x.added_at ? `, ${esc(fmtDate(x.added_at))}` : ""}</dd>` : ""}</dl>
          <div><h3>Caption</h3><p class="caption">${esc(x.caption || "")}${q.captionFooter ? `\n\n<span class="muted">${esc(q.captionFooter)}</span>` : ""}</p></div>
          ${!x.used && canPost() ? `<div class="row"><button class="btn btn-sm" id="q-edit-open">Edit or move</button></div>` : ""}
        </div>
      </div>`, async (el) => {
      el.querySelectorAll(".strip button").forEach((b) => {
        b.onclick = () => {
          el.querySelector("#q-img").src = urls[Number(b.dataset.i)];
          el.querySelectorAll(".strip button").forEach((o) => o.classList.toggle("on", o === b));
        };
      });
      const ed = el.querySelector("#q-edit-open");
      if (ed) ed.onclick = () => editQueued(q, x.id);
      if (isReel && urls[0]) {
        try {
          const r = await fetch(urls[0]);
          if (!r.ok) throw new Error(`GitHub answered ${r.status}`);
          const blob = new Blob([await r.arrayBuffer()], { type: /\.mov$/i.test(urls[0]) ? "video/quicktime" : "video/mp4" });
          const frame = el.querySelector("#q-frame");
          if (!frame) return;
          frame.innerHTML = `<video controls playsinline src="${URL.createObjectURL(blob)}"></video>`;
          frame.querySelector("video").onerror = () => { frame.innerHTML = '<span class="muted small">This browser cannot play this video, but Instagram will get a converted copy.</span>'; };
        } catch (e) {
          const frame = el.querySelector("#q-frame");
          if (frame) frame.innerHTML = `<span class="muted small">Could not load the video (${esc(e.message)})</span>`;
        }
      }
    });
  }

  function editQueued(q, id) {
    const x = q.items.find((e) => e.id === id);
    if (!x) return;
    const slots = Object.entries(q.schedule.slots || {});
    const t = today(q);
    openModal(`<h2 id="modal-title">Edit or move</h2>
      <form class="stack" id="q-edit">
        <div class="row"><input type="date" id="qe-day" min="${t.day}" value="${esc(x.not_before >= t.day ? x.not_before : t.day)}" aria-label="Day"></div>
        <div class="choices">${slots.map(([n, v]) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}" ${x.slot === n ? "checked" : ""}><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}</div>
        <label class="field"><span>Caption</span><textarea id="qe-caption" rows="7">${esc(x.caption || "")}</textarea></label>
        <label class="field"><span>Kind of post</span><select id="qe-angle">${Object.entries(ANGLE_LABEL).map(([v, l]) => `<option value="${esc(v)}" ${(x.angle || "educational") === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
        ${(x.kind || "reel") === "reel" ? `<label class="field"><span>Trial Reel</span><select id="qe-trial">
          <option value="">No, a normal Reel for our followers</option>
          <option value="auto" ${x.trial === "auto" ? "selected" : ""}>Yes, shared with followers if it does well</option>
          <option value="manual" ${x.trial === "manual" ? "selected" : ""}>Yes, we decide in the Instagram app</option></select></label>` : ""}
        <p class="error small" id="qe-err" hidden></p>
        <div class="row modal-acts"><button type="button" class="btn btn-ghost" id="qe-cancel">Cancel</button><button class="btn" type="submit" id="qe-save">Save</button></div>
      </form>`, (el) => {
      el.querySelector("#qe-cancel").onclick = closeModal;
      el.querySelector("#q-edit").onsubmit = async (e) => {
        e.preventDefault();
        const f = e.target;
        const btn = el.querySelector("#qe-save");
        btn.disabled = true;
        try {
          await api("/api/queue/update", { method: "POST", body: { id: x.id, day: el.querySelector("#qe-day").value, slot: f.slot.value, caption: el.querySelector("#qe-caption").value, angle: el.querySelector("#qe-angle").value, ...(el.querySelector("#qe-trial") ? { trial: el.querySelector("#qe-trial").value || null } : {}) } });
          closeModal();
          toast("Saved");
          bust();
          refresh();
        } catch (err) {
          el.querySelector("#qe-err").textContent = err.message;
          el.querySelector("#qe-err").hidden = false;
          btn.disabled = false;
        }
      };
    });
  }

  function wireQueueForm(q) {
    const form = $("#q-form");
    const picked = []; // { file, url, seconds, w, h }
    const kind = () => form.kind.value;
    const footer = q.captionFooter ? q.captionFooter.length + 2 : 0;

    function readMeta(p) {
      return new Promise((resolve) => {
        if (p.file.type.startsWith("video") || /\.(mp4|mov|m4v)$/i.test(p.file.name)) {
          const v = document.createElement("video");
          v.preload = "metadata";
          v.onloadedmetadata = () => { p.seconds = v.duration; p.w = v.videoWidth; p.h = v.videoHeight; resolve(); };
          v.onerror = () => { p.unreadable = true; resolve(); };
          v.src = p.url;
        } else {
          const img = new Image();
          img.onload = () => { p.w = img.naturalWidth; p.h = img.naturalHeight; resolve(); };
          img.onerror = () => { p.unreadable = true; resolve(); };
          img.src = p.url;
        }
      });
    }

    function problems() {
      const k = kind();
      const out = { errors: [], warnings: [] };
      if (!picked.length) out.errors.push(k === "reel" ? "Choose a video." : k === "carousel" ? "Choose 2 to 10 pictures." : "Choose a picture.");
      if (k === "carousel" && picked.length === 1) out.errors.push("A carousel needs at least 2 pictures (or switch to Photo).");
      if (k === "carousel" && picked.length > 10) out.errors.push("A carousel takes at most 10 pictures.");
      for (const p of picked) {
        const isVideo = /\.(mp4|mov|m4v)$/i.test(p.file.name);
        if (k === "reel" && !isVideo) out.errors.push(`${p.file.name} is not an MP4 or MOV video.`);
        if (k !== "reel" && !/\.(jpe?g|png|webp)$/i.test(p.file.name)) out.errors.push(`${p.file.name} is not a JPG, PNG or WebP picture.`);
        if (isVideo && p.file.size > MAX_VIDEO) out.errors.push(`${p.file.name} is ${mb(p.file.size)}; videos can be up to ${mb(MAX_VIDEO)} here. Export it smaller (1080p is plenty).`);
        if (!isVideo && p.file.size > MAX_IMAGE) out.errors.push(`${p.file.name} is ${mb(p.file.size)}; pictures can be up to ${mb(MAX_IMAGE)}.`);
        if (isVideo && p.seconds !== undefined && (p.seconds < 3 || p.seconds > 900)) out.errors.push(`The video is ${Math.round(p.seconds * 10) / 10} s long; Instagram Reels must be 3 s to 15 min.`);
        if (isVideo && p.unreadable) out.warnings.push("This browser cannot preview the video. It is converted for Instagram when it posts; if it cannot be read then, the slot gets a bot post instead.");
        if (isVideo && p.w && p.h && Math.abs(p.w / p.h - 9 / 16) > 0.05) out.warnings.push(`The video is ${p.w}×${p.h}. Reels look best upright (9:16, e.g. 1080×1920); it is posted as it is.`);
        if (!isVideo && p.w && p.h && (p.w / p.h < 0.8 || p.w / p.h > 1.91)) out.warnings.push(`${p.file.name} is taller or wider than Instagram allows; black bars are added so nothing is cut off.`);
      }
      if (k === "carousel" && picked.length > 1 && picked.some((p) => p.w && picked[0].w && Math.abs(p.w / p.h - picked[0].w / picked[0].h) > 0.02)) out.warnings.push("The pictures are different shapes. Every slide takes the first picture's shape, with black bars where needed.");
      const text = $("#q-caption").value.trim();
      if (!text) out.errors.push("Write a caption.");
      if (text.length + footer > 2200) out.errors.push(`The caption is too long (Instagram allows ${2200 - footer} characters here).`);
      if ((text.match(/#[\p{L}\p{N}_]+/gu) || []).length > 30) out.errors.push("Instagram allows at most 30 hashtags.");
      const day = $("#q-day").value;
      const slot = form.slot.value;
      const t = today(q);
      if (!day || day < t.day) out.errors.push("Choose today or a later day.");
      const taken = (q.items || []).find((x) => !x.used && x.not_before === day && x.slot === slot);
      if (taken) out.errors.push(`The ${slot} slot on ${dayLabel(day)} already has one of ours ("${taken.topic || taken.id}"). Pick another slot, or move that one.`);
      if (day && day >= t.day && !planFor(q.slotPlan, day, q.schedule).slots[slot]) {
        const next = nextRunDay(q, slot, day, false);
        out.warnings.push(next ? `The ${slot} slot is off on ${dayLabel(day)} in the slot plan, so this goes out on ${weekday(next)} ${dayLabel(next)}, the next day the slot runs.` : `The ${slot} slot is switched off in the slot plan, so this waits until it is back on (Slots page).`);
      }
      if (day === t.day) {
        const win = (q.schedule.slots || {})[slot];
        if (t.done.has(slot)) out.warnings.push(`Today's ${slot} slot has already posted, so this goes out in tomorrow's ${slot} slot.`);
        else if (win && localMinutes() >= hmToMin(win.window[1])) out.warnings.push(`Today's ${slot} slot has closed, so this goes out in tomorrow's ${slot} slot.`);
        else if (win && localMinutes() >= hmToMin(win.window[0])) out.warnings.push(`Today's ${slot} slot is open now, so this may go out within the next 30 minutes.`);
      }
      return out;
    }

    function drawFiles() {
      const k = kind();
      $("#q-files-label").textContent = k === "reel" ? "Video" : k === "carousel" ? "Pictures (in order)" : "Picture";
      const input = $("#q-file");
      input.accept = k === "reel" ? "video/mp4,video/quicktime,.mp4,.mov,.m4v" : "image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp";
      input.multiple = k === "carousel";
      $("#q-drop-text").textContent = picked.length ? (k === "carousel" ? "Add more pictures" : "Choose a different file") : k === "reel" ? "Choose a video" : k === "carousel" ? "Choose pictures" : "Choose a picture";
      $("#q-file-hint").textContent = k === "reel" ? `MP4 or MOV, up to ${mb(MAX_VIDEO)}. Upright 9:16 looks best.` : `JPG, PNG or WebP, up to ${mb(MAX_IMAGE)} each. 4:5 (1080×1350) looks best.`;
      $("#q-cover-box").hidden = k !== "reel";
      $("#q-trial-box").hidden = k !== "reel";
      $("#q-previews").innerHTML = picked.map((p, i) => `<div class="q-prev">
        ${/\.(mp4|mov|m4v)$/i.test(p.file.name) ? `<video src="${p.url}" muted playsinline controls preload="metadata"></video>` : `<img src="${p.url}" alt="">`}
        <div class="q-prev-bar"><span class="small">${k === "carousel" ? `${i + 1}. ` : ""}${esc(p.file.name)}, ${mb(p.file.size)}${p.seconds ? `, ${Math.round(p.seconds)} s` : ""}</span>
          <span>${k === "carousel" && i > 0 ? `<button type="button" class="btn btn-ghost btn-sm" data-left="${i}" aria-label="Move earlier">←</button>` : ""}${k === "carousel" && i < picked.length - 1 ? `<button type="button" class="btn btn-ghost btn-sm" data-right="${i}" aria-label="Move later">→</button>` : ""}<button type="button" class="btn btn-ghost btn-sm" data-rm="${i}" aria-label="Remove">×</button></span></div></div>`).join("");
      $("#q-previews").querySelectorAll("[data-rm]").forEach((b) => { b.onclick = () => { const [p] = picked.splice(Number(b.dataset.rm), 1); URL.revokeObjectURL(p.url); drawFiles(); check(); }; });
      $("#q-previews").querySelectorAll("[data-left]").forEach((b) => { b.onclick = () => { const i = Number(b.dataset.left); [picked[i - 1], picked[i]] = [picked[i], picked[i - 1]]; drawFiles(); check(); }; });
      $("#q-previews").querySelectorAll("[data-right]").forEach((b) => { b.onclick = () => { const i = Number(b.dataset.right); [picked[i + 1], picked[i]] = [picked[i], picked[i + 1]]; drawFiles(); check(); }; });
    }

    function check() {
      const p = problems();
      $("#q-count").textContent = `${$("#q-caption").value.trim().length + footer} / 2200 characters`;
      const day = $("#q-day").value;
      $("#q-day-note").textContent = day ? `${weekday(day)}, ${dayLabel(day)}` : "";
      $("#q-check").innerHTML = (p.errors.length && (picked.length || $("#q-caption").value.trim()) ? `<div class="callout bad"><strong>Before it can be added</strong><ul>${p.errors.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "")
        + (p.warnings.length ? `<div class="callout warn"><strong>Heads up</strong><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "");
      $("#q-go").disabled = p.errors.length > 0;
      return p;
    }

    $("#q-file").onchange = async (e) => {
      const files = [...e.target.files];
      e.target.value = "";
      if (kind() !== "carousel") { picked.splice(0).forEach((p) => URL.revokeObjectURL(p.url)); files.splice(1); }
      for (const f of files) {
        const p = { file: f, url: URL.createObjectURL(f) };
        picked.push(p);
        await readMeta(p);
      }
      drawFiles();
      check();
    };
    form.querySelectorAll('input[name="kind"]').forEach((r) => {
      r.onchange = () => { picked.splice(0).forEach((p) => URL.revokeObjectURL(p.url)); drawFiles(); check(); };
    });
    form.addEventListener("input", check);
    form.addEventListener("change", check);
    page.querySelectorAll("[data-pick]").forEach((b) => {
      b.onclick = () => {
        const [day, slot] = b.dataset.pick.split("|");
        $("#q-day").value = day;
        const r = form.querySelector(`input[name="slot"][value="${slot}"]`);
        if (r) r.checked = true;
        check();
        form.scrollIntoView({ behavior: "smooth", block: "start" });
        toast(`Adding to ${weekday(day)} ${dayLabel(day)}, ${slot}`);
      };
    });
    // The words, day and slot you were working on are kept for this tab, so a reload or a look at another page
    // doesn't lose them (a chosen file can't be kept: browsers don't allow it).
    const NOTE = "rxt-queue-draft";
    const forget = () => { try { sessionStorage.removeItem(NOTE); } catch { /* private mode */ } };
    const keep = () => { try { sessionStorage.setItem(NOTE, JSON.stringify({ kind: kind(), caption: $("#q-caption").value, day: $("#q-day").value, slot: form.slot.value, angle: $("#q-angle").value })); } catch { /* private mode */ } };
    // start on the next slot that is really free, not one that has already gone
    (() => {
      const day0 = today(q), now = localMinutes();
      for (let i = 0; i < 60; i++) {
        const day = addDays(day0.day, i), plan = planFor(q.slotPlan, day, q.schedule).slots;
        const free = slotOrder(q.schedule).find((n) => plan[n] && !(q.items || []).some((x) => !x.used && x.not_before === day && x.slot === n)
          && !(i === 0 && (day0.done.has(n) || now >= hmToMin(q.schedule.slots[n].window[1]))));
        if (free) { $("#q-day").value = day; form.slot.value = free; return; }
      }
    })();
    try {
      const n = JSON.parse(sessionStorage.getItem(NOTE) || "null");
      if (n && n.caption && n.caption.trim()) {
        form.kind.value = n.kind || "reel";
        $("#q-caption").value = n.caption;
        if (n.day >= today(q).day) $("#q-day").value = n.day;
        if (n.slot) form.slot.value = n.slot;
        if (n.angle) $("#q-angle").value = n.angle;
        $("#q-forget").hidden = false;
      }
    } catch { /* nothing kept */ }
    $("#q-forget").onclick = () => { forget(); form.classList.remove("dirty"); refresh(); };
    form.addEventListener("input", keep);
    form.addEventListener("change", keep);
    const drop = $("#q-drop");
    ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, () => drop.classList.add("over")));
    ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, () => drop.classList.remove("over")));

    drawFiles();
    $("#q-trial").onchange = () => { $("#q-trial-how").hidden = !$("#q-trial").checked; };
    const trialPick = () => (kind() === "reel" && $("#q-trial").checked ? form.trial.value : null);

    check();

    form.onsubmit = async (e) => {
      e.preventDefault();
      const p = check();
      if (p.errors.length) return;
      const k = kind();
      const day = $("#q-day").value;
      const slot = form.slot.value;
      const ok = await confirmBox({
        title: "Add this to the queue?",
        body: `<dl class="kv"><dt>What</dt><dd>${esc(trialPick() ? "Trial Reel" : KIND_LABEL[k])}${k === "carousel" ? ` (${picked.length} pictures)` : ""}</dd>${trialPick() ? `<dt>Followers</dt><dd>${esc(TRIAL_LABEL[trialPick()])}</dd>` : ""}<dt>When</dt><dd>${esc(weekday(day))} ${esc(dayLabel(day))}, ${esc(cap(slot))} slot</dd><dt>Size</dt><dd>${mb(picked.reduce((s, x) => s + x.file.size, 0))}</dd></dl>
          ${p.warnings.length ? `<div class="callout warn"><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : ""}
          <p class="small muted">${state.cache["/api/overview"]?.data?.autoPublish === false ? "Manual approval is on, so it will wait on the Overview for someone to press Publish." : "It goes to Instagram by itself in that slot."}</p>`,
        ok: "Upload and add",
      });
      if (!ok) return;
      const go = $("#q-go");
      go.disabled = true;
      form.classList.add("busy");
      form.querySelectorAll("input,textarea,select,button").forEach((x) => { x.disabled = true; });
      const bar = $("#q-progress");
      bar.hidden = false;
      const total = picked.reduce((s, x) => s + x.file.size, 0);
      let sent = 0;
      const show = (n, label) => { bar.querySelector("div").style.width = `${Math.min(100, (n / total) * 100)}%`; bar.querySelector("span").textContent = label; };
      try {
        const files = [];
        for (let i = 0; i < picked.length; i++) {
          const x = picked[i];
          show(sent, `Uploading ${picked.length > 1 ? `${i + 1} of ${picked.length}` : x.file.name}…`);
          const sha = await uploadFile(x.file, (f) => show(sent + f * x.file.size, `Uploading ${picked.length > 1 ? `${i + 1} of ${picked.length}` : x.file.name}… ${Math.round(((sent + f * x.file.size) / total) * 100)}%`));
          sent += x.file.size;
          files.push({ sha, name: x.file.name, size: x.file.size });
        }
        show(total, "Saving to the calendar…");
        await api("/api/queue", { method: "POST", body: { kind: k, files, caption: $("#q-caption").value, day, slot, angle: $("#q-angle").value, cover_ms: Math.round(Number($("#q-cover").value || 1) * 1000), trial: trialPick() } });
        picked.splice(0).forEach((x) => URL.revokeObjectURL(x.url));
        toast(`Queued for ${dayLabel(day)}, ${slot} slot`);
        forget();
        form.classList.remove("dirty", "busy");
        bust();
        refresh();
        document.querySelector("#q-waiting")?.scrollIntoView({ behavior: "smooth", block: "center" });
      } catch (err) {
        bar.hidden = true;
        form.querySelectorAll("input,textarea,select,button").forEach((x) => { x.disabled = false; });
        form.classList.remove("busy");
        oops(err, 9000);
        check();
      }
    };
  }

  // One file to /api/queue/file as GitHub's blob JSON, with upload progress (0 to 1).
  async function uploadFile(file, progress) {
    const b64 = await new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result).slice(String(r.result).indexOf(",") + 1));
      r.onerror = () => reject(new Error(`could not read ${file.name}`));
      r.readAsDataURL(file);
    });
    const body = `{"content":"${b64}","encoding":"base64"}`;
    return new Promise((resolve, reject) => {
      const x = new XMLHttpRequest();
      x.open("POST", "/api/queue/file");
      x.setRequestHeader("Content-Type", "application/json");
      x.withCredentials = true;
      x.upload.onprogress = (e) => { if (e.lengthComputable) progress(e.loaded / e.total); };
      x.onload = () => {
        let data = null;
        try { data = JSON.parse(x.responseText); } catch { /* empty */ }
        if (x.status === 401) { signedOut(); showSignIn("Your session ended. Please sign in again."); reject(new Error("please sign in")); return; }
        if (x.status >= 200 && x.status < 300 && data && data.sha) resolve(data.sha);
        else reject(new Error((data && data.error) || (x.status === 413 ? "that file is too big to upload" : `upload failed (${x.status})`)));
      };
      x.onerror = () => reject(new Error("the upload was cut off; check your connection and try again"));
      x.send(body);
    });
  }

  // ---------------------------------------------------------------- Posts

  function folderOf(p) { return p.folder || p.day; }

  function mediaFor(p, files) {
    const list = (files.folders || {})[folderOf(p)] || [];
    const base = `${files.rawBase}posts/${folderOf(p)}/`;
    const slides = list.filter((f) => /^slide_\d+\.(jpe?g|png)$/i.test(f)).sort((a, b) => parseInt(a.slice(6), 10) - parseInt(b.slice(6), 10));
    if (slides.length) return slides.map((f) => base + f);
    const cover = list.find((f) => /^cover\.(jpe?g|png)$/i.test(f));
    return cover ? [base + cover] : [];
  }

  function postList(files, schedule) {
    const out = (files.published || []).map((p) => ({ ...p, posted: true, slot: whereSlot(p, schedule || {}) })).reverse();
    const l = files.latest;
    if (l && !l.posted) out.unshift({ ...l, draft: true });
    return out;
  }

  function metricsFor(p, files, live) {
    const measured = p.media_id && files.insights ? files.insights[p.media_id] : null;
    const l = p.media_id && live && live.posts ? live.posts[p.media_id] : null;
    return { measured: measured && measured.metrics ? measured.metrics : null, live: l, permalink: (measured && measured.permalink) || (l && l.permalink) };
  }

  // One post in a grid: the picture carries it, the words sit under it.
  function postCard(p, files, live, compact) {
    const img = mediaFor(p, files)[0];
    const m = metricsFor(p, files, live);
    const nums = m.measured || m.live;
    const reel = p.format === "reel";
    return `<button class="post-card${reel ? " is-reel" : ""}" data-key="${esc(folderOf(p))}">
      <span class="thumb">${thumbs.img(img)}
        ${p.draft ? '<span class="fmt badge warn">Draft</span>' : reel ? '<span class="fmt fmt-reel" title="Reel"><i></i></span>' : ""}</span>
      <span class="body"><span class="topic">${esc(p.topic)}</span>
        <span class="meta">${esc([dayLabel(whereDay(p)), p.slot && cap(p.slot)].filter(Boolean).join(", "))}</span>
        ${nums && !compact ? `<span class="nums"><span><b>${num(reel && nums.views ? nums.views : nums.reach)}</b> ${reel && nums.views ? "views" : "reached"}</span><span><b>${num(nums.saved)}</b> saves</span><span><b>${num(nums.shares)}</b> shares</span></span>` : ""}
      </span></button>`;
  }

  function wirePostCards(root, list, files) {
    root.querySelectorAll(".post-card").forEach((el) => {
      el.onclick = () => openPost(list.find((p) => folderOf(p) === el.dataset.key), files, { list });
    });
  }

  const SORTS = {
    new: ["Newest first", null],
    old: ["Oldest first", null],
    reach: ["Most reached", (m) => m.reach],
    views: ["Most viewed", (m) => m.views],
    saved: ["Most saved", (m) => m.saved],
    shares: ["Most shared", (m) => m.shares],
  };

  pages.posts = async function (v) {
    const [files, o] = await Promise.all([cached("/api/posts", 30), cached("/api/overview", 30)]);
    setOffset(o.schedule.utc_offset);
    const all = postList(files, o.schedule);
    const types = [...new Set(all.map((p) => p.content_type).filter(Boolean))].sort();
    const fmt = (p) => p.format || "carousel";
    const count = (f) => all.filter((p) => fmt(p) === f).length;
    // what you filtered by lives in the address, so Back and reload bring it back
    const q = query();
    const ui = { format: q.get("format") || "", type: q.get("type") || "", slot: q.get("slot") || "", sort: SORTS[q.get("sort")] ? q.get("sort") : "new", q: q.get("q") || "" };
    v.show(`
      <div class="page-head"><div><h1>Every <em>post</em></h1><p class="muted">${plural(all.length, "post")}. Open one to see its slides or Reel, caption and numbers.</p></div></div>
      <div class="filters">
        <label class="search"><span class="sr-only">Search posts</span><input type="search" id="f-q" placeholder="Search topics and captions" value="${esc(ui.q)}" autocomplete="off" spellcheck="false"></label>
        <div class="seg" id="f-format" role="group" aria-label="Format">${[["", "All", all.length], ["reel", "Reels", count("reel")], ["carousel", "Carousels", count("carousel")], ["image", "Photos", count("image")]].filter(([k, , n]) => !k || n).map(([k, l, n]) => `<button data-v="${k}" aria-pressed="${ui.format === k}" class="${ui.format === k ? "on" : ""}">${l} <span>${n}</span></button>`).join("")}</div>
        <select id="f-type" aria-label="Content type"><option value="">All content types</option>${types.map((t) => `<option value="${esc(t)}" ${ui.type === t ? "selected" : ""}>${esc(cap(t))}</option>`).join("")}</select>
        <select id="f-slot" aria-label="Slot"><option value="">All slots</option>${slotOrder(o.schedule).map((s) => `<option value="${esc(s)}" ${ui.slot === s ? "selected" : ""}>${esc(cap(s))}</option>`).join("")}</select>
        <select id="f-sort" aria-label="Order">${Object.entries(SORTS).map(([k, [l]]) => `<option value="${k}" ${ui.sort === k ? "selected" : ""}>${l}</option>`).join("")}</select>
      </div>
      <p class="muted small found" id="found" role="status"></p>
      <div class="post-grid" id="grid"></div><div id="grid-end"></div>`);
    let live = state.cache["/api/live"]?.data || null, list = [], drawn = 0;
    const STEP = 24, grid = $("#grid");
    const numsOf = (p) => { const m = metricsFor(p, files, live); return m.measured || m.live; };
    const more = () => {
      if (drawn >= list.length) return;
      const part = list.slice(drawn, drawn + STEP);
      drawn += part.length;
      grid.insertAdjacentHTML("beforeend", part.map((p) => postCard(p, files, live)).join(""));
      thumbs.watch(grid);
      wirePostCards(grid, list, files);
    };
    const draw = () => {
      const words = ui.q.toLowerCase().split(/\s+/).filter(Boolean);
      const by = SORTS[ui.sort][1];
      list = all.filter((p) => (!ui.format || fmt(p) === ui.format) && (!ui.type || p.content_type === ui.type) && (!ui.slot || p.slot === ui.slot)
        && (!words.length || words.every((w) => `${p.topic} ${p.hook || ""} ${p.caption || ""} ${p.reel_genre || ""} ${p.topic_area || ""}`.toLowerCase().includes(w))));
      if (ui.sort === "old") list = list.slice().reverse();
      else if (by) list = list.filter((p) => numsOf(p)).sort((a, b) => (by(numsOf(b)) || 0) - (by(numsOf(a)) || 0));
      const on = ui.format || ui.type || ui.slot || words.length;
      $("#found").innerHTML = on || by ? `${plural(list.length, "post")}${by ? " with numbers so far" : ""}${on ? ' <button class="linkish" id="f-clear">Clear filters</button>' : ""}` : "";
      if ($("#f-clear")) $("#f-clear").onclick = () => { Object.assign(ui, { format: "", type: "", slot: "", q: "" }); $("#f-q").value = $("#f-type").value = $("#f-slot").value = ""; save(); };
      grid.innerHTML = list.length ? "" : `<div class="empty"><h2>No posts match</h2><p>${words.length ? `Nothing mentions “${esc(ui.q)}”` : "Nothing fits these filters"}. Clear a filter to see more.</p></div>`;
      drawn = 0;
      more();
    };
    const save = () => {
      document.querySelectorAll("#f-format button").forEach((b) => { const on = b.dataset.v === ui.format; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
      const p = new URLSearchParams();
      Object.entries(ui).forEach(([k, x]) => { if (x && !(k === "sort" && x === "new")) p.set(k, x); });
      here = `#/posts${p.toString() ? `?${p}` : ""}`;
      history.replaceState(null, "", here);
      draw();
    };
    document.querySelectorAll("#f-format button").forEach((b) => { b.onclick = () => { ui.format = b.dataset.v; save(); }; });
    [["#f-type", "type"], ["#f-slot", "slot"], ["#f-sort", "sort"]].forEach(([s, k]) => { $(s).onchange = () => { ui[k] = $(s).value; save(); }; });
    let t = 0;
    $("#f-q").oninput = () => { clearTimeout(t); t = setTimeout(() => { ui.q = $("#f-q") ? $("#f-q").value.trim() : ""; if (v.live()) save(); }, 160); };
    draw();
    new IntersectionObserver((e, io) => { if (!v.live()) io.disconnect(); else if (e.some((x) => x.isIntersecting)) more(); }, { rootMargin: "1200px 0px" }).observe($("#grid-end"));
    if (o.liveEnabled && !live) cached("/api/live", 300).then((l) => {   // today's numbers for posts not measured yet
      live = l;
      if (!v.live() || !l || !l.posts) return;
      grid.querySelectorAll(".post-card").forEach((el) => {
        const p = list.find((x) => folderOf(x) === el.dataset.key);
        if (p && !el.querySelector(".nums") && numsOf(p)) { el.insertAdjacentHTML("afterend", postCard(p, files, live)); el.remove(); }
      });
      thumbs.watch(grid);
      wirePostCards(grid, list, files);
    }).catch(() => {});
  };

  // One post up close. `list` is what it was opened from: arrows (and the arrow keys) step through it.
  function openPost(p, files, { onPublish = null, list = null } = {}) {
    if (!p) return;
    const at0 = list ? list.indexOf(p) : -1, prev = at0 > 0 ? list[at0 - 1] : null, next = at0 >= 0 && at0 < list.length - 1 ? list[at0 + 1] : null;
    const step = (to) => { if (to) openPost(to, files, { list }); };
    const imgs = mediaFor(p, files);
    const isReel = (p.format || "") === "reel";
    const live = state.cache["/api/live"]?.data;
    const m = metricsFor(p, files, live);
    const metricRows = (x, label) => x ? `<h3>${label}</h3><dl class="facts">
        ${x.views !== undefined ? `<div><dt>Views</dt><dd>${num(x.views)}</dd></div>` : ""}<div><dt>Reach</dt><dd>${num(x.reach)}</dd></div><div><dt>Saves</dt><dd>${num(x.saved)}</dd></div><div><dt>Shares</dt><dd>${num(x.shares)}</dd></div>
        <div><dt>Likes</dt><dd>${num(x.likes)}</dd></div><div><dt>Comments</dt><dd>${num(x.comments)}</dd></div>
        ${x.ig_reels_avg_watch_time !== undefined ? `<div><dt>Average watch</dt><dd>${num1(x.ig_reels_avg_watch_time / 1000)} s</dd></div>` : ""}</dl>` : "";
    const reasons = p.plan_reasons ? `<details class="why"><summary>Why the bot chose this</summary><dl class="kv">${Object.entries(p.plan_reasons).map(([k, v]) => `<dt>${esc(cap(k.replace(/_/g, " ")))}</dt><dd>${esc(v)}</dd>`).join("")}</dl></details>` : "";
    openModal(`${list && list.length > 1 ? `<div class="modal-nav"><button class="btn btn-ghost btn-sm" data-to="prev" ${prev ? "" : "disabled"}>Newer</button><span class="muted small">${at0 + 1} of ${list.length}</span><button class="btn btn-ghost btn-sm" data-to="next" ${next ? "" : "disabled"}>Older</button></div>` : ""}<div class="detail">
      <div class="viewer">
        <div class="frame-wrap"><div class="frame ${isReel ? "reel" : ""}" id="frame">${imgs[0] ? `<img src="${esc(imgs[0])}" alt="Slide 1">` : '<span class="muted">No preview</span>'}</div>
          ${isReel ? `<button class="reel-play-btn" id="play" aria-label="Play the Reel (loads the video from GitHub, kept 30 days)" title="Play the Reel">▶</button>` : ""}
          ${!isReel && imgs.length > 1 ? `<button class="nav-arrow prev" data-step="-1" aria-label="Previous slide">‹</button><button class="nav-arrow next" data-step="1" aria-label="Next slide">›</button><span class="slide-count" id="slide-count">1 / ${imgs.length}</span>` : ""}</div>
        ${!isReel && imgs.length > 1 ? `<div class="strip">${imgs.map((u, i) => `<button data-i="${i}" class="${i ? "" : "on"}" aria-label="Slide ${i + 1}"><img src="${esc(u)}" alt=""></button>`).join("")}</div>` : ""}
        ${isReel ? `<div class="reel-status muted small" id="reel-status"></div>` : ""}
      </div>
      <div class="stack">
        <h2 id="modal-title">${esc(p.topic)}</h2>
        <div class="tags">
          ${p.draft ? '<span class="badge warn">Draft, not published</span>' : '<span class="badge good">Published</span>'}
          <span class="badge brand">${esc(cap(p.format || "carousel"))}</span>
          ${p.content_type ? `<span class="badge">${esc(p.content_type)}</span>` : ""}
          ${p.slot ? `<span class="badge">${esc(p.slot)}</span>` : ""}
          ${p.forced ? '<span class="badge warn">posted anyway</span>' : ""}
          ${p.trial ? '<span class="badge info">trial Reel</span>' : ""}
        </div>
        <dl class="kv">
          <dt>When</dt><dd>${p.at ? esc(fmtDate(p.at)) + " " + tzLabel() : esc(dayLabel(whereDay(p)))}</dd>
          ${p.hook ? `<dt>Hook</dt><dd>${esc(p.hook)}</dd>` : ""}
          ${p.hook_style ? `<dt>Hook style</dt><dd>${esc(p.hook_style)}</dd>` : ""}
          ${p.topic_area ? `<dt>Topic area</dt><dd>${esc(p.topic_area)}</dd>` : ""}
          ${p.template && p.template !== "reel" ? `<dt>Design</dt><dd>${esc(p.template)}</dd>` : ""}
          ${p.trend && p.trend.headline ? `<dt>Trend</dt><dd>${p.trend.link && /^https?:/.test(p.trend.link) ? `<a href="${esc(p.trend.link)}" target="_blank" rel="noopener noreferrer">${esc(p.trend.headline)}</a>` : esc(p.trend.headline)}${p.trend.source ? ` <span class="muted">(${esc(p.trend.source)})</span>` : ""}</dd>` : ""}
          ${m.permalink && /^https:\/\/(www\.)?instagram\.com\//.test(m.permalink) ? `<dt>Instagram</dt><dd><a href="${esc(m.permalink)}" target="_blank" rel="noopener noreferrer">Open post</a></dd>` : ""}
        </dl>
        ${metricRows(m.measured, "Results at 3 days")}
        ${!m.measured ? metricRows(m.live, "Live numbers") : ""}
        ${!m.measured && !m.live && !p.draft ? '<p class="muted small">Numbers appear here 3 days after posting, when the bot measures each post.</p>' : ""}
        ${p.caption ? `<div class="cap-head"><h3>Caption</h3><button class="btn btn-ghost btn-sm" id="copy-cap">Copy</button></div><div class="caption">${esc(p.caption)}</div>` : ""}
        ${reasons}
        ${isReel ? `<div class="row"><button class="btn btn-ghost btn-sm" id="reel-download">Download Reel</button><span class="muted small">MP4, to post it on Instagram yourself${p.draft ? " (then press Mark as posted on the Overview)" : ""}</span></div>` : ""}
        ${isReel && canPost() && p.folder && /^\d{4}-\d{2}-\d{2}_\d{6}$/.test(p.folder) && !p.reel_style ? `<div class="row"><button class="btn btn-ghost btn-sm" id="restyle">Remake in another style</button><span class="muted small">Same story and words, new look${p.reel_visual_style ? ` (this one: ${esc(styleName(p.reel_visual_style))})` : ""}</span></div>` : ""}
        ${onPublish ? `<div class="row approve"><button class="btn" id="approve">Approve and publish</button><span class="muted small">Check every slide${isReel ? " and the Reel" : ""} and the caption first.</span></div>` : ""}
      </div></div>`, (el) => {
      const ap = el.querySelector("#approve");
      if (ap) ap.onclick = () => { closeModal(); onPublish(); };
      el.querySelectorAll("[data-to]").forEach((b) => { b.onclick = () => step(b.dataset.to === "prev" ? prev : next); });
      const cc = el.querySelector("#copy-cap");
      if (cc) cc.onclick = async () => {
        try { await navigator.clipboard.writeText(p.caption); cc.textContent = "Copied"; setTimeout(() => { cc.textContent = "Copy"; }, 1800); }
        catch { toast("Your browser didn't allow copying. Select the caption and copy it by hand.", 5000, "bad"); }
      };
      const dl = el.querySelector("#reel-download");
      if (dl) dl.onclick = () => downloadReel(p, dl);
      const rs = el.querySelector("#restyle");
      if (rs) rs.onclick = () => restyleReel(p);
      let at = 0;
      imgs.slice(1).forEach((u) => { const i = new Image(); i.decoding = "async"; i.src = u; });   // the next slides are ready before you flip
      const show = (i) => {
        at = (i + imgs.length) % imgs.length;
        el.querySelectorAll(".strip button").forEach((x) => x.classList.toggle("on", Number(x.dataset.i) === at));
        el.querySelector(".strip button.on")?.scrollIntoView({ block: "nearest", inline: "nearest" });
        el.querySelector("#frame").innerHTML = `<img src="${esc(imgs[at])}" alt="Slide ${at + 1}">`;
        const c = el.querySelector("#slide-count");
        if (c) c.textContent = `${at + 1} / ${imgs.length}`;
      };
      el.querySelectorAll(".strip button").forEach((b) => { b.onclick = () => show(Number(b.dataset.i)); });
      el.querySelectorAll("[data-step]").forEach((b) => { b.onclick = () => show(at + Number(b.dataset.step)); });
      // ← and → flip through the slides of a carousel, or step to the next post; a swipe does the same on a phone.
      const slides = !isReel && imgs.length > 1;
      const turn = (n) => { if (slides) show(at + n); else step(n < 0 ? prev : next); };
      const keys = (e) => {
        if (!el.contains(frame)) { document.removeEventListener("keydown", keys); return; }
        if (/^(INPUT|TEXTAREA|SELECT|VIDEO)$/.test(e.target.tagName)) return;
        if (e.key === "ArrowLeft") turn(-1);
        if (e.key === "ArrowRight") turn(1);
      };
      const frame = el.querySelector("#frame");
      document.addEventListener("keydown", keys);
      let x0 = null, y0 = 0;
      frame.addEventListener("touchstart", (e) => { x0 = e.target.closest("video") ? null : e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
      frame.addEventListener("touchend", (e) => {
        if (x0 == null) return;
        const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
        x0 = null;
        if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.4) turn(dx > 0 ? -1 : 1);
      }, { passive: true });
      const play = el.querySelector("#play");
      if (play) {
        play.onclick = () => playReel(p, el);
        // tapping the preview itself plays it too (until the video is there)
        el.querySelector("#frame").onclick = () => { if (!play.hidden && !play.disabled) playReel(p, el); };
      }
    });
  }

  // "Remake in another style" (Harish, 2026-12-05): the same Reel, same words and story, made again
  // in another visual style. A normal calendar run with RESTYLE set; it costs a full Reel of Claude usage.
  async function restyleReel(p) {
    let d;
    try { d = await cached("/api/slots", 15); } catch (e) { oops(e); return; }
    noteStyles(d.styles);
    const styles = (d.styles || []).filter((x) => x.id !== p.reel_visual_style);
    if (!styles.length) { toast("There is no other style yet. Add one on the Styles page."); return; }
    const slots = Object.entries(d.schedule.slots || {});
    openModal(`<h2 id="modal-title">Remake “${esc(p.topic)}” in another style</h2>
      <form class="stack" id="restyle-form">
        <p class="muted small">Claude remakes the same Reel, keeping its words, order and timing, with a new look. It is a new post in the slot you pick and uses about one Reel's worth of your Claude usage.</p>
        <label class="field genre-field-row"><span class="small muted">Style</span><select name="style" class="genre-select">${styles.map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select></label>
        <label class="field genre-field-row"><span class="small muted">Slot</span><select name="slot" class="genre-select"><option value="next">Next open slot</option>${slots.map(([n, v]) => `<option value="${esc(n)}">${esc(cap(n))} (${esc(v.window[0])}–${esc(v.window[1])})</option>`).join("")}</select></label>
        <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits (posts a day, gap between posts, one per slot).</span></span></label>
        <div class="row modal-acts"><button class="btn btn-ghost" type="button" data-act="no">Cancel</button><button class="btn" type="submit" id="restyle-go">Remake it</button></div>
      </form>`, (el) => {
      el.querySelector('[data-act="no"]').onclick = () => closeModal();
      const f = el.querySelector("#restyle-form");
      f.onsubmit = async (e) => {
        e.preventDefault();
        const btn = el.querySelector("#restyle-go");
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner"></span> Starting…';
        try {
          await api("/api/trigger", { method: "POST", body: { slot: f.slot.value, format: "reel", force: f.force.checked, style: f.style.value, restyle: p.folder } });
          closeModal();
          bust();
          toast(`Started: the Reel is being remade in ${styleName(f.style.value)}. Follow it on Runs.`, 6000);
        } catch (err) {
          oops(err);
          btn.disabled = false;
          btn.textContent = "Remake it";
        }
      };
    });
  }

  // The Reel's MP4 as a blob URL, fetched once per post (play and download share it).
  const reelUrls = {};
  function reelUrl(p) {
    const key = `${p.run_id || ""}|${p.folder || ""}`;
    if (!reelUrls[key]) reelUrls[key] = (async () => {
      const q = new URLSearchParams();
      if (p.run_id) q.set("run_id", p.run_id);
      if (p.folder) q.set("folder", p.folder);
      const r = await fetch(`/api/reel?${q}`, { credentials: "same-origin" });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `could not load the Reel (${r.status})`);
      // the download can hold other posts' videos too (one old Reel sat in git from 6 Dec and went into
      // every download, and it came first): take this post's own folder/reel.mp4, never another folder's
      const mine = p.folder ? `${p.folder}/reel.mp4` : "";
      const mp4 = await unzipFirst(await r.arrayBuffer(), (name) => name === mine || (/\.mp4$/i.test(name) && !name.includes("/")),
        "this post's video is not in the download");
      return URL.createObjectURL(new Blob([mp4], { type: "video/mp4" }));
    })().catch((e) => { delete reelUrls[key]; throw e; });
    return reelUrls[key];
  }

  // Harish (2026-12-08): save the Reel to post it on Instagram by hand (then "Mark as posted").
  async function downloadReel(p, btn) {
    const label = btn.textContent;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Downloading…';
    try {
      const a = document.createElement("a");
      a.href = await reelUrl(p);
      a.download = `rxt-reel-${(p.folder || p.run_id || "video").replace(/[^\w-]/g, "")}.mp4`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (e) { oops(e); }
    btn.disabled = false;
    btn.textContent = label;
  }

  async function playReel(p, el) {
    const status = el.querySelector("#reel-status");
    const btn = el.querySelector("#play");
    btn.disabled = true;
    btn.classList.add("loading");
    btn.innerHTML = '<span class="spinner"></span>';
    status.textContent = "Downloading the video…";
    try {
      const url = await reelUrl(p);
      el.querySelector("#frame").innerHTML = `<video data-keep="1" src="${url}" controls autoplay playsinline></video>`;
      status.textContent = "";
      btn.hidden = true;
    } catch (e) {
      status.innerHTML = `<span class="error">${esc(e.message)}</span>`;
      btn.disabled = false;
      btn.classList.remove("loading");
      btn.textContent = "▶";
    }
  }

  // Every file in a zip: [{name, data}] (a skill's .zip / .skill on the Styles page).
  async function unzipAll(buf) {
    const v = new DataView(buf);
    let eocd = -1;
    for (let i = buf.byteLength - 22; i >= Math.max(0, buf.byteLength - 70000); i--) {
      if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error("that file is not a zip");
    const count = v.getUint16(eocd + 10, true);
    let p = v.getUint32(eocd + 16, true);
    const out = [];
    for (let n = 0; n < count; n++) {
      if (v.getUint32(p, true) !== 0x02014b50) break;
      const method = v.getUint16(p + 10, true);
      const csize = v.getUint32(p + 20, true);
      const nameLen = v.getUint16(p + 28, true);
      const extraLen = v.getUint16(p + 30, true);
      const commentLen = v.getUint16(p + 32, true);
      const off = v.getUint32(p + 42, true);
      const name = new TextDecoder().decode(new Uint8Array(buf, p + 46, nameLen));
      p += 46 + nameLen + extraLen + commentLen;
      if (name.endsWith("/")) continue;
      const start = off + 30 + v.getUint16(off + 26, true) + v.getUint16(off + 28, true);
      const data = new Uint8Array(buf, start, csize);
      if (method === 0) out.push({ name, data });
      else if (method === 8) out.push({ name, data: new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer()) });
      else throw new Error(`${name}: unsupported zip compression`);
    }
    return out;
  }

  // Reads one file out of a zip (GitHub hands out artifacts as zips).
  async function unzipFirst(buf, pattern, missing = "no video in the download") {
    const wanted = typeof pattern === "function" ? pattern : (name) => pattern.test(name);
    const v = new DataView(buf);
    let eocd = -1;
    for (let i = buf.byteLength - 22; i >= Math.max(0, buf.byteLength - 70000); i--) {
      if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error("the download is not a zip");
    const count = v.getUint16(eocd + 10, true);
    let p = v.getUint32(eocd + 16, true);
    for (let n = 0; n < count; n++) {
      if (v.getUint32(p, true) !== 0x02014b50) break;
      const method = v.getUint16(p + 10, true);
      const csize = v.getUint32(p + 20, true);
      const nameLen = v.getUint16(p + 28, true);
      const extraLen = v.getUint16(p + 30, true);
      const commentLen = v.getUint16(p + 32, true);
      const off = v.getUint32(p + 42, true);
      const name = new TextDecoder().decode(new Uint8Array(buf, p + 46, nameLen));
      p += 46 + nameLen + extraLen + commentLen;
      if (!wanted(name)) continue;
      const start = off + 30 + v.getUint16(off + 26, true) + v.getUint16(off + 28, true);
      const data = new Uint8Array(buf, start, csize);
      if (method === 0) return data;
      if (method !== 8) throw new Error("unsupported zip compression");
      const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
      return new Uint8Array(await new Response(stream).arrayBuffer());
    }
    throw new Error(missing);
  }

  // ---------------------------------------------------------------- Reel genres

  // Harish's own kinds of Reel (2026-12-06). Each genre is a name and a prompt, a creative brief
  // Claude follows to invent a brand-new Reel: not a list of ideas, and nothing about the look.
  // Stored as reel_genres/<id>.md in the repo; the bot's genres.py reads them.
  pages.genres = async function (v) {
    const d = await cached("/api/genres", 15);
    setOffset(d.schedule.utc_offset);
    const genres = d.genres || [];
    noteGenres(genres);
    const edit = canPost();
    const day0 = localDay();
    const plan = planFor(d.slotPlan, day0, d.schedule).slots;
    const usedIn = (id) => Object.entries(plan).filter(([, v]) => v.genre === id && v.format !== "carousel").map(([n]) => cap(n));
    const editing = query().get("edit") || "";
    const cur = genres.find((g) => g.id === editing) || null;
    v.show(`
      <div class="page-head"><div><h1>Reel <em>genres</em></h1><p class="muted">Your own kinds of Reel. Each genre is a prompt: Claude follows it and invents a brand-new Reel every time. Genres set the story and content, not the look.</p></div></div>
      <div class="grid grid-side genres-grid">
        <div class="stack">
          <div class="card"><div class="card-head"><h2>Your genres</h2><span class="muted small">${genres.length} genre${genres.length === 1 ? "" : "s"}</span></div>
            ${genres.length ? genres.map((g) => {
              const used = usedIn(g.id);
              return `<article class="genre-item ${g.id === editing ? "is-editing" : ""}">
                <div class="item-head">
                  <div><h3>${esc(g.name)}</h3>${used.length ? ` <span class="genre-used">${esc(used.join(", "))} slot${used.length > 1 ? "s" : ""}</span>` : ""}</div>
                  ${edit ? `<div class="row"><a class="btn btn-ghost btn-sm" href="#/new?format=reel&genre=${esc(g.id)}">Make a Reel</a><a class="btn btn-ghost btn-sm" href="#/genres?edit=${esc(g.id)}">Edit</a><button class="btn btn-ghost btn-sm" data-del="${esc(g.id)}">Delete</button></div>` : ""}
                </div>
                <p class="genre-prompt" role="button" tabindex="0" aria-expanded="false" title="Show the whole prompt">${esc(g.prompt)}</p>
              </article>`;
            }).join("") : '<p class="empty">No genres yet, so Claude invents each Reel freely. Add your first genre.</p>'}
          </div>
        </div>
        <div class="stack">
          ${edit ? `<form class="card" id="genre-form" data-guard>
            <div class="card-head"><h2>${cur ? `Edit “${esc(cur.name)}”` : "Add a genre"}</h2>${cur ? '<a class="small" href="#/genres">Add a new one instead</a>' : ""}</div>
            <label class="field genre-field-row"><span>Name</span><input type="text" name="name" maxlength="60" required placeholder="e.g. Mini drama with a twist" value="${esc(cur ? cur.name : "")}"></label>
            <label class="field genre-field-row"><span>Prompt: what kind of Reel this is</span><textarea name="prompt" rows="11" maxlength="4000" required placeholder="Describe the kind of story, its structure, the angle and how it should end. Claude invents a new idea inside it every time.">${esc(cur ? cur.prompt : "")}</textarea>
              <small class="muted" id="genre-count"></small></label>
            <div class="row form-foot"><button class="btn" type="submit" id="genre-save">${cur ? "Save changes" : "Add genre"}</button>${cur ? '<a class="btn btn-ghost" href="#/genres">Cancel</a>' : ""}</div>
          </form>` : '<div class="card"><div class="callout">Your role is <b>viewer</b>, so you can see the genres but not change them.</div></div>'}
          <div class="card"><h2>How genres work</h2>
            <ul class="small muted genre-help">
              <li>Pick a genre for each Reel slot on <a href="#/slots">Slots</a>, or for one Reel on <a href="#/new">New post</a>.</li>
              <li><b>Bot decides</b> cycles through every genre in turn: the genre used least recently goes next, so each one gets a turn before any repeats.</li>
              <li>Write the prompt as a creative brief, not a list of topics: the kind of story, how it's built, the angle, how it ends. Claude invents a brand-new idea inside it every time and avoids repeating earlier Reels in the same genre.</li>
              <li>Leave the look out: visuals follow the Reel house style. The money-claims rules and the 30-line limit always still apply, even if a genre says otherwise.</li>
              <li>News, checklists and promotional posts stay carousels.</li>
            </ul>
          </div>
        </div>
      </div>`);

    page.querySelectorAll("[data-del]").forEach((b) => {
      b.onclick = async () => {
        const g = genres.find((x) => x.id === b.dataset.del);
        const used = usedIn(g.id);
        if (!(await confirmBox({ title: `Delete “${g.name}”?`, body: `<p>Claude stops using this genre.${used.length ? ` The ${esc(used.join(" and "))} slot${used.length > 1 ? "s" : ""} use${used.length > 1 ? "" : "s"} it now and will take turns through the other genres instead.` : ""}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: "Delete genre", danger: true }))) return;
        b.disabled = true;
        try {
          await api("/api/genres/delete", { method: "POST", body: { id: g.id } });
          bust();
          toast("Genre deleted");
          form0()?.classList.remove("dirty");
          if (editing === g.id) location.hash = "#/genres"; else refresh();
        } catch (err) {
          oops(err);
          b.disabled = false;
        }
      };
    });

    page.querySelectorAll(".genre-prompt").forEach((el) => {
      const flip = () => el.setAttribute("aria-expanded", el.classList.toggle("open"));
      el.onclick = flip;
      el.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flip(); } };
    });
    const form0 = () => $("#genre-form");
    const form = form0();
    if (!form) return;
    const count = () => { $("#genre-count").textContent = `${form.prompt.value.trim().length} / 4,000 characters`; };
    form.prompt.addEventListener("input", count);
    count();
    if (cur && !v.soft) { form.scrollIntoView({ block: "nearest", behavior: "smooth" }); setTimeout(() => { if (form.isConnected) form.elements.name.focus({ preventScroll: true }); }, 60); }
    form.onsubmit = async (e) => {
      e.preventDefault();
      const name = form.elements.name.value.trim(), prompt = form.prompt.value.trim();
      if (name.length < 2) return toast("Give the genre a name");
      if (prompt.length < 20) return toast("Write a prompt of at least a sentence or two");
      const btn = $("#genre-save");
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span> Saving…';
      try {
        await api("/api/genres", { method: "POST", body: { id: cur ? cur.id : undefined, name, prompt } });
        bust();
        form.classList.remove("dirty");
        toast(cur ? "Genre saved" : "Genre added");
        if (cur) location.hash = "#/genres"; else refresh();
      } catch (err) {
        oops(err);
        btn.disabled = false;
        btn.textContent = cur ? "Save changes" : "Add genre";
      }
    };
  };

  // ---------------------------------------------------------------- Reel music

  // Harish's own tracks for Reels (2026-12-08; music_library.py in the bot). Each track plays for the
  // genres ticked on it, from its best part, softly under the voice. The repo is public, so files are
  // stored locked (AES, openssl's "Salted__" format, key MUSIC_KEY): this page locks a file before
  // upload and unlocks it to play, all in the browser.
  const music = { key: null, urls: {} };
  async function musicKey() {
    if (!music.key) music.key = (await api("/api/music/key")).key;
    return music.key;
  }
  async function musicCipher(salt) {
    const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(await musicKey()), "PBKDF2", false, ["deriveBits"]);
    const bits = new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", salt, iterations: 200000, hash: "SHA-256" }, base, 384));
    return { key: await crypto.subtle.importKey("raw", bits.slice(0, 32), "AES-CBC", false, ["encrypt", "decrypt"]), iv: bits.slice(32, 48) };
  }
  async function musicLock(buf) {
    const salt = crypto.getRandomValues(new Uint8Array(8));
    const { key, iv } = await musicCipher(salt);
    const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-CBC", iv }, key, buf));
    const out = new Uint8Array(16 + ct.length);
    out.set(new TextEncoder().encode("Salted__"));
    out.set(salt, 8);
    out.set(ct, 16);
    return out;
  }
  async function musicUnlock(buf) {
    const b = new Uint8Array(buf);
    if (new TextDecoder().decode(b.slice(0, 8)) !== "Salted__") return buf; // a plain file
    const { key, iv } = await musicCipher(b.slice(8, 16));
    try {
      return await crypto.subtle.decrypt({ name: "AES-CBC", iv }, key, b.slice(16));
    } catch {
      throw new Error("this track can't be unlocked: MUSIC_KEY on the website doesn't match the bot's");
    }
  }
  const AUDIO_TYPE = { mp3: "audio/mpeg", m4a: "audio/mp4", aac: "audio/aac", wav: "audio/wav", ogg: "audio/ogg", flac: "audio/flac" };
  const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

  // Mono samples of a decoded file, at a low rate that is plenty for loudness and beats.
  async function musicSamples(buf) {
    const ctx = new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(1, 1, 22050);
    const a = await ctx.decodeAudioData(buf.slice(0));
    const n = a.length, ch = a.numberOfChannels, out = new Float32Array(n);
    for (let c = 0; c < ch; c++) { const d = a.getChannelData(c); for (let i = 0; i < n; i++) out[i] += d[i] / ch; }
    return { x: out, sr: a.sampleRate, seconds: a.duration };
  }
  // Tempo: the strongest repeat (60 to 180 BPM) in the onset strength of a 30 s stretch.
  function musicTempo({ x, sr }) {
    const hop = Math.round(sr / 86), from = Math.min(x.length, Math.round(sr * 15)), to = Math.min(x.length, from + sr * 30);
    const env = [];
    let prev = 0;
    for (let i = from; i + hop <= to; i += hop) {
      let e = 0;
      for (let j = i; j < i + hop; j++) e += x[j] * x[j];
      e = Math.log1p(e * 1000);
      env.push(Math.max(0, e - prev));
      prev = e;
    }
    if (env.length < 200) return 0;
    const m = env.reduce((a, b) => a + b, 0) / env.length;
    const f = env.map((v) => v - m), fps = sr / hop;
    let best = 0, bestLag = 0;
    for (let lag = Math.round(fps * 60 / 180); lag <= Math.round(fps * 60 / 60); lag++) {
      let s = 0;
      for (let i = 0; i + lag < f.length; i++) s += f[i] * f[i + lag];
      if (s > best) { best = s; bestLag = lag; }
    }
    return bestLag ? Math.round(60 * fps / bestLag) : 0;
  }
  // Where a Reel of `seconds` starts: the same rule as best_start() in the bot's music_library.py
  // (the strongest steady stretch, clear of the fade-out, favouring a new section kicking in).
  function musicBest({ x, sr }, seconds) {
    const hop = Math.floor(sr / 2), m = Math.floor(x.length / hop), w = Math.ceil(seconds * 2);
    if (m < w + 2) return 0;
    const db = [];
    for (let i = 0; i < m; i++) { let e = 0; for (let j = i * hop; j < (i + 1) * hop; j++) e += x[j] * x[j]; db.push(10 * Math.log10(e / hop + 1e-10)); }
    const tail = Math.max(4, Math.floor(m / 25)), top = [...db].sort((a, b) => a - b)[Math.floor(db.length * 0.95)];
    const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
    let best = -Infinity, at = 0;
    for (let i = 0; i <= m - w - tail; i++) {
      const seg = db.slice(i, i + w);
      const before = i ? mean(db.slice(Math.max(0, i - 4), i)) : mean(seg.slice(0, 4)) - 3;
      const rise = Math.min(6, Math.max(0, mean(seg.slice(0, 4)) - before));
      const dips = mean(seg.map((v) => Math.max(0, top - 6 - v)));
      const sc = mean(seg) + 0.5 * Math.min(...seg) - 1.5 * dips + 0.6 * rise;
      if (sc > best) { best = sc; at = i; }
    }
    return at / 2;
  }

  pages.music = async function (v) {
    const d = await cached("/api/music", 15);
    const tracks = d.tracks || [], genres = d.genres || [];
    noteGenres(genres);
    const edit = canPost() && d.keySet;
    const gname = (id) => (genres.find((g) => g.id === id) || {}).name || id;
    const editing = query().get("edit") || "";
    const ticks = (name, on) => `<div class="scope-ticks">${genres.map((g) => `<label class="check-inline"><input type="checkbox" name="${name}" value="${esc(g.id)}" ${on.includes(g.id) ? "checked" : ""}> ${esc(g.name)}</label>`).join("")}</div>`;
    const trackRow = (t) => {
      const meta = [t.seconds ? mmss(t.seconds) : "", t.bpm ? `${t.bpm} BPM` : "", (t.moods || []).join(", ")].filter(Boolean).join(", ");
      const on = t.genres || [];
      return `<article class="genre-item music-item ${t.id === editing ? "is-editing" : ""}" data-id="${esc(t.id)}">
        <div class="item-head music-head">
          <div class="music-title">
            <button class="music-play" data-play="${esc(t.id)}" aria-label="Play ${esc(t.title || t.id)}" ${d.keySet ? "" : "disabled"}><i class="ico-play"></i></button>
            <div><h3>${esc(t.title || t.id)}</h3><div class="small muted">${esc(meta)}</div></div>
          </div>
          ${edit ? `<div class="row music-actions"><a class="btn btn-ghost btn-sm" href="#/music?edit=${esc(t.id)}">Edit</a><button class="btn btn-ghost btn-sm" data-del="${esc(t.id)}">Delete</button></div>` : ""}
        </div>
        <div class="music-genres">${on.length ? on.map((g) => `<span class="genre-used">${esc(gname(g))}</span>`).join("") : '<span class="small muted">Not used by any genre yet</span>'}</div>
        <div class="music-player" id="player-${esc(t.id)}" hidden></div>
        ${t.id === editing && edit ? `<form class="music-edit stack" data-guard data-edit="${esc(t.id)}">
          <label class="field genre-field-row"><span>Name</span><input type="text" name="title" maxlength="80" value="${esc(t.title || "")}" required></label>
          <div class="field"><span>Plays for these genres</span>${ticks("g", on)}</div>
          <div class="row"><label class="field genre-field-row grow2"><span>Mood words (optional, comma between)</span><input type="text" name="moods" value="${esc((t.moods || []).join(", "))}" placeholder="e.g. dark, tense"></label>
            <label class="field genre-field-row grow1"><span>Tempo (BPM)</span><input type="number" name="bpm" min="40" max="220" value="${esc(t.bpm || "")}"></label></div>
          <div class="row form-foot"><button class="btn" type="submit">Save</button><a class="btn btn-ghost" href="#/music">Cancel</a></div>
        </form>` : ""}
      </article>`;
    };
    v.show(`
      <div class="page-head"><div><h1>Reel <em>music</em></h1><p class="muted">Your own tracks. Each Reel plays a track picked for its genre, from the track's strongest part, softly under the voice. A genre with no track uses the bot's generated beat.</p></div></div>
      ${d.keySet ? "" : `<div class="callout warn"><strong>One setup step left</strong><span>Add <code>MUSIC_KEY</code> to the website's Cloudflare settings (Workers &amp; Pages → rxt → Settings → Variables and secrets, the same value as the GitHub secret), then redeploy. Until then tracks can't be played or uploaded here.</span></div>`}
      <div class="grid grid-side genres-grid">
        <div class="stack">
          <div class="card"><div class="card-head"><h2>Your tracks</h2><span class="muted small">${tracks.length} track${tracks.length === 1 ? "" : "s"}</span></div>
            ${tracks.length ? tracks.map(trackRow).join("") : '<p class="empty">No tracks yet, so every Reel uses the generated beat. Add your first track.</p>'}
          </div>
        </div>
        <div class="stack">
          <div class="card"><div class="card-head"><h2>Music per genre</h2></div>
            <div>${genres.map((g) => {
              const mine = tracks.filter((t) => (t.genres || []).includes(g.id));
              const others = tracks.filter((t) => !(t.genres || []).includes(g.id));
              return `<div class="music-genre-row">
                <div class="music-genre-name">${esc(g.name)}</div>
                <div class="music-genre-tracks">${mine.length ? mine.map((t) => `<span class="music-chip">${esc(t.title || t.id)}${edit ? `<button data-unlink="${esc(t.id)}" data-genre="${esc(g.id)}" aria-label="Stop using ${esc(t.title || t.id)} for ${esc(g.name)}" title="Remove from this genre">×</button>` : ""}</span>`).join("") : '<span class="small muted">Generated beat</span>'}
                  ${edit && others.length ? `<select class="genre-select music-link" data-genre="${esc(g.id)}" aria-label="Add a track to ${esc(g.name)}"><option value="">+ Add track</option>${others.map((t) => `<option value="${esc(t.id)}">${esc(t.title || t.id)}</option>`).join("")}</select>` : ""}</div>
              </div>`;
            }).join("") || '<p class="empty">No genres yet. Add them on <a href="#/genres">Genres</a>.</p>'}</div>
            <p class="small muted">With two or more tracks in a genre, Claude picks the one that fits each story and the same track doesn't play twice in a row.</p>
          </div>
          ${edit ? `<form class="card" id="music-form" data-guard>
            <div class="card-head"><h2>Add a track</h2></div>
            <label class="field genre-field-row"><span>Audio file (MP3, M4A, WAV, or an MP4 with sound)</span><input type="file" name="file" accept="audio/*,.mp3,.m4a,.wav,.ogg,.aac,.flac,.mp4" required></label>
            <p class="small muted" id="music-info" hidden></p>
            <label class="field genre-field-row"><span>Name</span><input type="text" name="title" maxlength="80" required placeholder="e.g. Knockout"></label>
            <div class="field"><span>Plays for these genres</span>${ticks("g", [])}</div>
            <div class="row"><label class="field genre-field-row grow2"><span>Mood words (optional, comma between)</span><input type="text" name="moods" placeholder="e.g. punchy, confident"></label>
              <label class="field genre-field-row grow1"><span>Tempo (BPM)</span><input type="number" name="bpm" min="40" max="220" placeholder="auto"></label></div>
            <label class="check-inline rights"><input type="checkbox" name="rights" required> I have the rights to use this track on Instagram</label>
            <div class="row form-foot"><button class="btn" type="submit" id="music-save">Add track</button></div>
            <div class="q-progress" id="music-progress" hidden><div></div><span class="small muted"></span></div>
          </form>` : canPost() ? "" : '<div class="card"><div class="callout">Your role is <b>viewer</b>, so you can listen to the tracks but not change them.</div></div>'}
        </div>
      </div>`);

    const done = (msg) => { bust(); toast(msg); };
    const save = async (t, patch) => api("/api/music/update", { method: "POST", body: { id: t.id, title: t.title || t.id, genres: t.genres || [], moods: t.moods || [], bpm: t.bpm || 0, ...patch } });

    // Play: fetch the locked file, unlock it here, and play it with a jump to the part Reels use.
    const icon = (b, k) => { b.innerHTML = `<i class="ico-${k}"></i>`; };
    page.querySelectorAll("[data-play]").forEach((b) => {
      b.onclick = async () => {
        const t = tracks.find((x) => x.id === b.dataset.play);
        const box = $(`#player-${CSS.escape(t.id)}`);
        if (!box.hidden) { box.innerHTML = ""; box.hidden = true; icon(b, "play"); return; }
        page.querySelectorAll(".music-player:not([hidden])").forEach((x) => { x.innerHTML = ""; x.hidden = true; icon(x.closest(".music-item").querySelector("[data-play]"), "play"); });
        b.disabled = true;
        b.innerHTML = '<span class="spinner"></span>';
        try {
          if (!music.urls[t.id]) {
            const r = await fetch(`/api/music/file?id=${encodeURIComponent(t.id)}`, { credentials: "same-origin" });
            if (!r.ok) throw new Error(((await r.json().catch(() => null)) || {}).error || `could not load the track (${r.status})`);
            const plain = await musicUnlock(await r.arrayBuffer());
            const ext = t.file.replace(/\.enc$/, "").split(".").pop();
            let best = null;
            try { best = musicBest(await musicSamples(plain), 25); } catch { /* the browser can't decode it; still try to play */ }
            music.urls[t.id] = { url: URL.createObjectURL(new Blob([plain], { type: AUDIO_TYPE[ext] || "audio/mpeg" })), best };
          }
          const { url, best } = music.urls[t.id];
          box.innerHTML = `<audio controls preload="auto" src="${url}"></audio>
            ${best !== null ? `<div class="row small"><button class="btn btn-ghost btn-sm" data-jump="${best}">Play the part Reels use (from ${mmss(best)})</button><span class="muted">for a 25 s Reel</span></div>` : ""}`;
          box.hidden = false;
          const a = box.querySelector("audio");
          box.querySelector("[data-jump]")?.addEventListener("click", () => { a.currentTime = best; a.play(); });
          a.play().catch(() => {});
          icon(b, "stop");
        } catch (err) {
          oops(err);
          icon(b, "play");
        }
        b.disabled = false;
      };
    });

    page.querySelectorAll("[data-del]").forEach((b) => {
      b.onclick = async () => {
        const t = tracks.find((x) => x.id === b.dataset.del);
        const gs = (t.genres || []).map(gname);
        if (!(await confirmBox({ title: `Delete “${t.title || t.id}”?`, body: `<p>Reels stop using this track.${gs.length ? ` ${esc(gs.join(", "))} will use ${gs.length > 1 ? "their" : "its"} other tracks, or the generated beat if ${gs.length > 1 ? "they have" : "it has"} none.` : ""}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: "Delete track", danger: true }))) return;
        b.disabled = true;
        try {
          await api("/api/music/delete", { method: "POST", body: { id: t.id } });
          done("Track deleted");
          if (editing === t.id) location.hash = "#/music"; else refresh();
        } catch (err) { oops(err); b.disabled = false; }
      };
    });

    page.querySelectorAll("[data-unlink]").forEach((b) => {
      b.onclick = async () => {
        const t = tracks.find((x) => x.id === b.dataset.unlink);
        b.disabled = true;
        try {
          await save(t, { genres: (t.genres || []).filter((g) => g !== b.dataset.genre) });
          done(`${t.title || t.id} no longer plays for ${gname(b.dataset.genre)}`);
          refresh();
        } catch (err) { oops(err); b.disabled = false; }
      };
    });
    page.querySelectorAll(".music-link").forEach((s) => {
      s.onchange = async () => {
        const t = tracks.find((x) => x.id === s.value);
        if (!t) return;
        s.disabled = true;
        try {
          await save(t, { genres: [...(t.genres || []), s.dataset.genre] });
          done(`${t.title || t.id} now plays for ${gname(s.dataset.genre)}`);
          refresh();
        } catch (err) { oops(err); s.disabled = false; s.value = ""; }
      };
    });

    const moodsOf = (v) => v.split(",").map((x) => x.trim()).filter(Boolean);
    page.querySelectorAll("form[data-edit]").forEach((f) => {
      const t = tracks.find((x) => x.id === f.dataset.edit);
      if (!v.soft) f.scrollIntoView({ block: "center", behavior: "smooth" });
      f.onsubmit = async (e) => {
        e.preventDefault();
        const btn = f.querySelector("button[type=submit]");
        btn.disabled = true;
        try {
          await save(t, { title: f.elements.title.value.trim(), genres: [...f.querySelectorAll("input[name=g]:checked")].map((x) => x.value), moods: moodsOf(f.moods.value), bpm: Number(f.bpm.value) || 0 });
          f.classList.remove("dirty");
          done("Track saved");
          location.hash = "#/music";
        } catch (err) { oops(err); btn.disabled = false; }
      };
    });

    const form = $("#music-form");
    if (!form) return;
    let picked = null; // { buf, ext, seconds, bpm, best }
    form.file.onchange = async () => {
      picked = null;
      const f = form.file.files[0];
      const info = $("#music-info");
      if (!f) { info.hidden = true; return; }
      if (f.size > 45 * 1024 * 1024) { toast("That file is over 45 MB; use a shorter or smaller track", 7000); form.file.value = ""; return; }
      const raw = f.name.toLowerCase().split(".").pop();
      const ext = raw === "mp4" || raw === "m4v" ? "m4a" : raw;
      if (!AUDIO_TYPE[ext]) { toast("Choose an MP3, M4A, WAV, OGG, AAC, FLAC or MP4 file", 6000); form.file.value = ""; return; }
      if (!form.elements.title.value.trim()) form.elements.title.value = f.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim().slice(0, 80);
      info.hidden = false;
      info.innerHTML = '<span class="spinner"></span> Listening to the track…';
      const buf = await f.arrayBuffer();
      try {
        const s = await musicSamples(buf);
        const bpm = musicTempo(s), best = musicBest(s, 25);
        picked = { buf, ext, seconds: Math.round(s.seconds), bpm, best };
        if (bpm && !form.bpm.value) form.bpm.value = bpm;
        info.textContent = `${mmss(s.seconds)} long${bpm ? `, about ${bpm} BPM` : ""}, a 25 s Reel would start at ${mmss(best)}.`;
      } catch {
        info.textContent = "This browser can't read that file. Try an MP3 or M4A.";
        form.file.value = "";
      }
    };
    form.onsubmit = async (e) => {
      e.preventDefault();
      if (!picked) return toast("Choose an audio file first");
      const gs = [...form.querySelectorAll("input[name=g]:checked")].map((x) => x.value);
      if (!gs.length && !(await confirmBox({ title: "No genre ticked", body: "<p>The track is saved but no Reel uses it until you tick a genre for it. Add it anyway?</p>", ok: "Add anyway" }))) return;
      const btn = $("#music-save"), bar = $("#music-progress");
      btn.disabled = true;
      form.classList.add("busy");
      bar.hidden = false;
      const step = (p, msg) => { bar.firstElementChild.style.width = `${Math.round(p * 100)}%`; bar.lastElementChild.textContent = msg; };
      try {
        step(0.02, "Locking the file…");
        const locked = await musicLock(picked.buf);
        const sha = await uploadFile(new File([locked], "track.enc"), (p) => step(0.05 + p * 0.85, `Uploading… ${Math.round(p * 100)}%`));
        step(0.95, "Saving…");
        await api("/api/music", { method: "POST", body: { sha, ext: picked.ext, title: form.elements.title.value.trim(), genres: gs, moods: moodsOf(form.moods.value), bpm: Number(form.bpm.value) || 0, seconds: picked.seconds } });
        step(1, "Done");
        form.classList.remove("dirty", "busy");
        done("Track added");
        refresh();
      } catch (err) {
        form.classList.remove("busy");
        oops(err, 8000);
        bar.hidden = true;
        btn.disabled = false;
      }
    };
  };

  // ---------------------------------------------------------------- Reel styles

  // How Reels look (Harish, 2026-12-07). Each style is a Claude skill in reel_styles/<id>/ (visuals
  // only); helper skills in reel_helpers/<id>/ (story, rules, brand, Blender tips) go with the styles
  // ticked for them. The default style makes every Reel unless Slots or New post picks another.
  pages.styles = async function (v) {
    const d = await cached("/api/styles", 15);
    setOffset(d.schedule.utc_offset);
    const styles = d.styles || [], helpers = d.helpers || [];
    noteStyles(styles);
    const edit = canPost();
    const plan = planFor(d.slotPlan, localDay(), d.schedule).slots;
    const usedIn = (id) => Object.entries(plan).filter(([, v]) => v.format !== "carousel" && (v.style === id || (!v.style && id === d.default))).map(([n]) => cap(n));
    const kb = (n) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`);
    const scopeText = (h) => (h.scope === "all" ? "All styles" : h.scope.map(styleName).join(", "));
    v.show(`
      <div class="page-head"><div><h1>Reel <em>styles</em></h1><p class="muted">How Reels look. Each style is a Claude skill with visuals only; Claude still makes every Reel from scratch. Helper skills add the story, rules, brand and Blender know-how.</p></div>
        ${isAdmin() ? '<div class="row"><button class="btn btn-ghost" data-add="helper">Add helper</button><button class="btn" data-add="style">Add style</button></div>' : ""}</div>
      <div class="style-grid">${styles.map((x) => {
        const used = usedIn(x.id);
        return `<article class="style-card ${x.id === d.default ? "is-default" : ""}">
          <div class="style-sample${x.poster ? " has-poster" : ""}" data-sample="${esc(x.sample || "")}" data-poster="${esc(x.poster || "")}">${x.poster ? `<img class="style-poster" src="https://raw.githubusercontent.com/${esc(d.repo)}/${esc(d.branch)}/${esc(x.poster)}" alt="A frame from the ${esc(x.name)} style" loading="lazy" decoding="async">` : ""}${x.sample ? `<button class="style-play" aria-label="Play the ${esc(x.name)} sample clip"><i class="ico-play"></i></button>${x.poster ? "" : '<span class="small muted">Sample clip</span>'}` : (x.poster ? "" : '<span class="small muted">No sample clip yet</span>')}</div>
          <div class="style-body">
            <div class="item-head"><h2>${esc(x.name)}</h2>${x.id === d.default ? '<span class="badge good">Default</span>' : ""}</div>
            <p class="style-desc">${esc(x.description || "No description in its SKILL.md.")}</p>
            <p class="small muted">${esc([x.engine === "web3d" ? "Web 3D (old)" : "Blender", x.posts ? plural(x.posts, "post") : "no posts yet", used.length ? `${used.join(", ")} slot${used.length > 1 ? "s" : ""}` : "", `${plural(x.files, "file")}, ${kb(x.size)}`].filter(Boolean).join(", "))}</p>
            ${edit ? `<div class="row style-acts"><a class="btn btn-sm btn-ghost" href="#/new?format=reel&style=${esc(x.id)}">Make a Reel</a>${x.id === d.default ? "" : `<button class="btn btn-ghost btn-sm" data-default="${esc(x.id)}">Set as default</button>`}
              <a class="btn btn-ghost btn-sm" href="https://github.com/${esc(d.repo)}/tree/${esc(d.branch)}/reel_styles/${esc(x.id)}" target="_blank" rel="noopener noreferrer">GitHub</a>
              ${x.id === d.default ? "" : `<button class="btn btn-ghost btn-sm" data-del-style="${esc(x.id)}">Delete</button>`}</div>` : ""}</div>
        </article>`;
      }).join("") || '<p class="empty">No styles yet.</p>'}</div>
      <div class="card" id="rotate-card"><div class="card-head"><h2>Rotate styles</h2>
          <label class="switch"><input type="checkbox" id="rotate-on" ${d.rotate ? "checked" : ""} ${edit ? "" : "disabled"}><span class="switch-ui" aria-hidden="true"></span><span>${d.rotate ? "On" : "Off"}</span></label></div>
        <p class="muted">When on, each Reel takes the next ticked style in turn, instead of the default. A slot or a single post that picks a style still wins.</p>
        <div class="scope-ticks">${styles.map((x) => `<label class="check-inline"><input type="checkbox" data-rot="${esc(x.id)}" ${(d.rotation || []).includes(x.id) ? "checked" : ""} ${edit ? "" : "disabled"}> ${esc(x.name)}</label>`).join("")}
          ${edit ? '<button class="btn btn-sm" id="rotate-save" hidden>Save</button>' : ""}</div>
      </div>
      <div class="card" id="genre-style-card"><div class="card-head"><h2>Style per genre</h2><span class="muted small">Optional</span></div>
        <p class="muted">Give a genre its own style if you want. Reels in that genre always use it; every other genre keeps ${d.rotate ? "rotating through the ticked styles (this style included)" : "using the default style"}. A slot or a single post that picks a style still wins.</p>
        ${(d.genres || []).length ? `<div class="genre-style-list">${d.genres.map((g) => {
          const cur = (d.genreStyles || {})[g.id] || "auto";
          return `<label class="genre-style-row"><span>${esc(g.name)}</span>
            <select data-genre-style="${esc(g.id)}" ${edit ? "" : "disabled"}><option value="auto">${d.rotate ? "No fixed style (rotate)" : "No fixed style (default)"}</option>${styles.map((x) => `<option value="${esc(x.id)}" ${cur === x.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></label>`;
        }).join("")}</div>` : '<p class="empty">No genres yet. Add them on <a href="#/genres">Genres</a>.</p>'}
      </div>
      <div class="card"><div class="card-head"><h2>Helper skills</h2><span class="muted small">Added to the styles ticked for each</span></div>
        ${helpers.map((h) => `<article class="genre-item helper-item" data-helper="${esc(h.id)}">
          <div class="item-head">
            <div><h3>${esc(h.name)}</h3> <span class="genre-used">${esc(scopeText(h))}</span><p class="small muted">${esc(h.description)}</p></div>
            ${edit ? `<div class="row"><a class="btn btn-ghost btn-sm" href="https://github.com/${esc(d.repo)}/blob/${esc(d.branch)}/reel_helpers/${esc(h.id)}/SKILL.md" target="_blank" rel="noopener noreferrer">Open</a><button class="btn btn-ghost btn-sm" data-del-helper="${esc(h.id)}">Delete</button></div>` : ""}</div>
          <div class="scope-ticks">
            <label class="check-inline"><input type="checkbox" data-scope-all ${h.scope === "all" ? "checked" : ""} ${edit ? "" : "disabled"}> All styles</label>
            ${styles.filter((x) => x.engine === "blender").map((x) => `<label class="check-inline"><input type="checkbox" data-scope="${esc(x.id)}" ${h.scope === "all" || h.scope.includes(x.id) ? "checked" : ""} ${h.scope === "all" || !edit ? "disabled" : ""}> ${esc(x.name)}</label>`).join("")}
            ${edit ? '<button class="btn btn-sm" data-save-scope hidden>Save</button>' : ""}
          </div>
        </article>`).join("") || '<p class="empty">No helper skills yet.</p>'}
        <p class="small muted">Helpers go with Blender styles. The old web 3D style keeps its own playbook (reel3d/DIRECTOR.md).</p>
      </div>
      <div class="card"><h2>How styles work</h2>
        <ul class="small muted genre-help">
          <li>The <b>default</b> style makes every Reel, unless a slot on <a href="#/slots">Slots</a> or one post on <a href="#/new">New post</a> picks another. It stays the default until you change it.</li>
          <li>Turn on <b>Rotate styles</b> to make each Reel in the next ticked style instead, so the look changes every post.</li>
          <li>Under <b>Style per genre</b> you can tie a genre to one style (optional). That genre always gets it; the rest keep rotating, and the style still takes its turn for them.</li>
          <li>A style is a Claude skill: a <code>SKILL.md</code> with a name and description in its front matter, plus any scripts, fonts or images it needs. Add one from a SKILL.md, a skill folder or a .zip / .skill file. Put <code>engine: web3d</code> in the front matter only for the old browser style; everything else is Blender.</li>
          <li>Styles hold <b>visuals only</b>. Story, wording and the money rules live in the helper skills, so every style follows them.</li>
          <li>Add a <code>sample.mp4</code> to a style's folder to show a clip on its card, and a <code>poster.jpg</code> to show one frame on the card before it plays.</li>
          <li>On <a href="#/posts">Posts</a>, open a Reel and press <b>Remake in another style</b> to make the same Reel again with a new look.</li>
        </ul>
      </div>`);

    page.querySelectorAll(".style-poster").forEach((img) => {
      img.onclick = () => img.parentElement.querySelector(".style-play")?.click();
      img.onerror = () => { img.parentElement.classList.remove("has-poster"); img.remove(); };
    });
    page.querySelectorAll(".style-play").forEach((b) => {
      b.onclick = async () => {
        const box = b.closest(".style-sample");
        b.outerHTML = '<span class="spinner"></span>';
        try {
          const r = await fetch(`https://raw.githubusercontent.com/${d.repo}/${d.branch}/${box.dataset.sample}`);
          if (!r.ok) throw new Error(`could not load the clip (${r.status})`);
          const url = URL.createObjectURL(new Blob([await r.arrayBuffer()], { type: "video/mp4" }));
          const poster = box.querySelector(".style-poster");
          box.innerHTML = `<video src="${url}"${poster ? ` poster="${esc(poster.src)}"` : ""} controls autoplay muted playsinline loop></video>`;
        } catch (e) { box.innerHTML = `<span class="small error">${esc(e.message)}</span>`; }
      };
    });
    const after = (msg) => { bust(); toast(msg); refresh(); };
    page.querySelectorAll("[data-default]").forEach((b) => {
      b.onclick = async () => {
        const x = styles.find((y) => y.id === b.dataset.default);
        if (!(await confirmBox({ title: `Make “${x.name}” the default?`, body: `<p>Every new Reel is made in this style from now on, unless a slot or a single post picks another style.</p>${x.engine === "blender" ? '<p class="small muted">Blender Reels render on up to 16 GitHub machines and take about 25 to 40 minutes after Claude finishes.</p>' : ""}`, ok: "Make it the default" }))) return;
        b.disabled = true;
        try { await api("/api/styles/default", { method: "POST", body: { id: x.id } }); after(`${x.name} is the default style`); } catch (e) { oops(e); b.disabled = false; }
      };
    });
    const rotOn = page.querySelector("#rotate-on"), rotSave = page.querySelector("#rotate-save");
    if (rotOn && rotSave) {
      const show = () => { rotSave.hidden = false; };
      rotOn.onchange = () => { show(); rotOn.parentElement.lastElementChild.textContent = rotOn.checked ? "On" : "Off"; };
      page.querySelectorAll("[data-rot]").forEach((t) => { t.onchange = show; });
      rotSave.onclick = async () => {
        const ids = [...page.querySelectorAll("[data-rot]")].filter((t) => t.checked).map((t) => t.dataset.rot);
        if (rotOn.checked && ids.length < 2) return toast("Tick at least two styles to rotate", 5000);
        rotSave.disabled = true;
        try { await api("/api/styles/rotate", { method: "POST", body: { on: rotOn.checked, ids } }); after(rotOn.checked ? "Rotate is on: each Reel takes the next style" : "Rotate is off: Reels use the default style"); }
        catch (e) { oops(e); rotSave.disabled = false; }
      };
    }
    page.querySelectorAll("[data-genre-style]").forEach((sel) => {
      sel.onchange = async () => {
        const g = (d.genres || []).find((x) => x.id === sel.dataset.genreStyle);
        sel.disabled = true;
        try {
          await api("/api/styles/genre", { method: "POST", body: { genre: g.id, style: sel.value } });
          after(sel.value === "auto" ? `${g.name} has no fixed style now` : `${g.name} Reels now use ${styleName(sel.value)}`);
        } catch (e) { oops(e); sel.disabled = false; }
      };
    });
    const del = (kind, id) => async (ev) => {
      const list = kind === "style" ? styles : helpers;
      const x = list.find((y) => y.id === id);
      if (!(await confirmBox({ title: `Delete “${x.name}”?`, body: `<p>${kind === "style" ? "Reels stop using this style. Slots set to it use the default style instead." : "Styles stop getting this helper."}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: `Delete ${kind}`, danger: true }))) return;
      ev.target.disabled = true;
      try { await api("/api/styles/delete", { method: "POST", body: { kind, id } }); after(`${cap(kind)} deleted`); } catch (e) { oops(e); ev.target.disabled = false; }
    };
    page.querySelectorAll("[data-del-style]").forEach((b) => { b.onclick = del("style", b.dataset.delStyle); });
    page.querySelectorAll("[data-del-helper]").forEach((b) => { b.onclick = del("helper", b.dataset.delHelper); });
    page.querySelectorAll(".helper-item").forEach((row) => {
      const all = row.querySelector("[data-scope-all]"), save = row.querySelector("[data-save-scope]");
      const ticks = [...row.querySelectorAll("[data-scope]")];
      const changed = () => {
        ticks.forEach((t) => { t.disabled = all.checked || !edit; if (all.checked) t.checked = true; });
        if (save) save.hidden = false;
      };
      all.onchange = changed;
      ticks.forEach((t) => { t.onchange = changed; });
      if (save) save.onclick = async () => {
        const scope = all.checked ? "all" : ticks.filter((t) => t.checked).map((t) => t.dataset.scope);
        if (scope !== "all" && !scope.length) return toast("Tick All styles or at least one style");
        save.disabled = true;
        try { await api("/api/helpers/scope", { method: "POST", body: { id: row.dataset.helper, scope } }); after("Saved"); } catch (e) { oops(e); save.disabled = false; }
      };
    });
    page.querySelectorAll("[data-add]").forEach((b) => { b.onclick = () => addSkill(b.dataset.add, styles); });
  };

  // + Add style / + Add helper: a SKILL.md, a whole skill folder, or a .zip / .skill (a zip). Unpacked
  // here; every file but SKILL.md goes up as a blob first (the same upload as the Queue).
  function addSkill(kind, styles) {
    openModal(`<h2 id="modal-title">Add a ${kind === "style" ? "Reel style" : "helper skill"}</h2>
      <form class="stack" id="skill-form">
        <p class="muted small">${kind === "style" ? "A style is a Claude skill that sets only how Reels look: no story or content." : "A helper skill is added to the styles you tick, on top of their own skill."} Choose a <b>SKILL.md</b>, a <b>.zip / .skill</b> file, or a whole skill <b>folder</b>.</p>
        <div class="row">
          <label class="btn btn-ghost btn-sm"><input type="file" id="sk-files" accept=".md,.zip,.skill" multiple hidden>Choose files</label>
          <label class="btn btn-ghost btn-sm"><input type="file" id="sk-folder" webkitdirectory multiple hidden>Choose a folder</label>
        </div>
        <div id="sk-list" class="small muted">Nothing chosen yet.</div>
        ${kind === "helper" ? `<fieldset><legend>Used by</legend><label class="check-inline"><input type="checkbox" id="sk-all" checked> All styles</label>
          ${styles.filter((x) => x.engine === "blender").map((x) => `<label class="check-inline"><input type="checkbox" data-scope="${esc(x.id)}" checked disabled> ${esc(x.name)}</label>`).join("")}</fieldset>` : ""}
        <div class="row modal-acts"><button class="btn btn-ghost" type="button" data-act="no">Cancel</button><button class="btn" type="submit" id="sk-go" disabled>Add ${kind}</button></div>
      </form>`, (el) => {
      el.querySelector('[data-act="no"]').onclick = () => closeModal();
      let picked = null, busy = false; // picked = {skill: text, files: [{path, blob}]}
      const list = el.querySelector("#sk-list"), go = el.querySelector("#sk-go");
      const all = el.querySelector("#sk-all");
      if (all) all.onchange = () => el.querySelectorAll("[data-scope]").forEach((t) => { t.disabled = all.checked; if (all.checked) t.checked = true; });
      const show = async (entries) => {
        if (busy) return;   // the upload in progress keeps the bundle it started with
        try {
          picked = await skillFromFiles(entries);
          const name = (/^name:\s*(.+)$/m.exec(picked.skill) || [])[1] || "?";
          list.innerHTML = `<b>${esc(name.trim())}</b>: SKILL.md + ${picked.files.length} other file${picked.files.length === 1 ? "" : "s"} (${Math.round(picked.files.reduce((n, f) => n + f.blob.size, 0) / 1e3)} KB)`;
          go.disabled = busy;
        } catch (e) { picked = null; go.disabled = true; list.innerHTML = `<span class="error">${esc(e.message)}</span>`; }
      };
      el.querySelector("#sk-files").onchange = (e) => show([...e.target.files].map((f) => ({ path: f.name, blob: f })));
      el.querySelector("#sk-folder").onchange = (e) => show([...e.target.files].map((f) => ({ path: f.webkitRelativePath || f.name, blob: f })));
      el.querySelector("#skill-form").onsubmit = async (e) => {
        e.preventDefault();
        if (!picked || busy) return;
        const bundle = picked;   // snapshot: SKILL.md and its files always go together
        busy = true; go.disabled = true;
        el.querySelectorAll("#sk-files, #sk-folder").forEach((i) => { i.disabled = true; });
        try {
          const files = [];
          for (const [i, f] of bundle.files.entries()) {
            go.innerHTML = `<span class="spinner"></span> Uploading ${i + 1} of ${bundle.files.length}…`;
            files.push({ path: f.path, sha: await uploadFile(f.blob, () => {}) });
          }
          go.innerHTML = '<span class="spinner"></span> Saving…';
          const scope = kind !== "helper" || !all || all.checked ? "all" : [...el.querySelectorAll("[data-scope]")].filter((t) => t.checked).map((t) => t.dataset.scope);
          const r = await api("/api/styles/add", { method: "POST", body: { kind, skill: bundle.skill, files, scope } });
          closeModal();
          bust();
          toast(`${kind === "style" ? "Style" : "Helper"} added (${r.id})`);
          refresh();
        } catch (err) {
          oops(err); busy = false; go.disabled = false; go.textContent = `Add ${kind}`;
          el.querySelectorAll("#sk-files, #sk-folder").forEach((i) => { i.disabled = false; });
        }
      };
    });
  }

  // [{path, blob}] (loose files, a folder, or a zip among them) -> {skill: SKILL.md text, files: [{path, blob}]},
  // paths relative to the folder that holds SKILL.md; hidden files and system junk left out.
  async function skillFromFiles(entries) {
    let all = [];
    for (const e of entries) {
      if (/\.(zip|skill)$/i.test(e.path)) {
        for (const z of await unzipAll(await e.blob.arrayBuffer())) all.push({ path: z.name, blob: new Blob([z.data]) });
      } else all.push(e);
    }
    all = all.filter((f) => f.path && !/\/$/.test(f.path) && !f.path.split("/").some((x) => x.startsWith(".") || x === "__MACOSX"));
    const skills = all.filter((f) => /(^|\/)SKILL\.md$/i.test(f.path)).sort((a, b) => a.path.split("/").length - b.path.split("/").length);
    if (!skills.length) throw new Error("No SKILL.md found. A skill needs a SKILL.md at its top.");
    const root = skills[0].path.slice(0, skills[0].path.length - "SKILL.md".length);
    const inside = all.filter((f) => f.path.startsWith(root) && f !== skills[0]).map((f) => ({ path: f.path.slice(root.length), blob: f.blob }));
    if (inside.length > 300) throw new Error(`That's ${inside.length} files; a skill can have up to 300 here.`);
    const big = inside.find((f) => f.blob.size > 70e6);
    if (big) throw new Error(`${big.path} is over 70 MB.`);
    const skill = await skills[0].blob.text();
    if (!/^---\s*\n[\s\S]*?\bname\s*:/m.test(skill)) throw new Error("SKILL.md needs a front matter with a name (--- name: ... ---).");
    return { skill, files: inside };
  }

  // ---------------------------------------------------------------- Slots (the slot plan)

  // How many slots run a day and what each one posts (format and content type). Saved to
  // queue/days.json under the day it starts; it carries on to every day after that until the next
  // change. The bot reads it in slots.py (Harish, 2026-12-01).
  pages.slots = async function (v0) {
    const d = await cached("/api/slots", 15);
    setOffset(d.schedule.utc_offset);
    noteGenres(d.genres);
    noteStyles(d.styles);
    const s = d.schedule;
    const day0 = localDay();
    const names = slotOrder(s);
    const current = planFor(d.slotPlan, day0, s);
    const changes = Object.keys((d.slotPlan && d.slotPlan.from) || {}).sort();
    const upcoming = changes.filter((x) => x > day0);
    const edit = canPost();
    const dis = edit ? "" : "disabled";
    const typeOpts = (v) => Object.entries(TYPE_LABEL).map(([k, l]) => `<option value="${esc(k)}" ${v === k ? "selected" : ""}>${esc(l)}</option>`).join("");
    const genres = d.genres || [];
    const genreOpts = (v) => `<option value="auto">Bot decides (takes turns)</option>` + genres.map((g) => `<option value="${esc(g.id)}" ${v === g.id ? "selected" : ""}>${esc(g.name)}</option>`).join("")
      + (v && v !== "auto" && !genres.some((g) => g.id === v) ? `<option value="auto" selected>Deleted genre (takes turns now)</option>` : "");
    const styles = d.styles || [];
    const styleOpts = (v) => `<option value="auto">${d.rotate ? "Rotate (take turns)" : `Default style${d.defaultStyle ? ` (${esc(styleName(d.defaultStyle))})` : ""}`}</option>` + styles.map((g) => `<option value="${esc(g.id)}" ${v === g.id ? "selected" : ""}>${esc(g.name)}</option>`).join("")
      + (v && v !== "auto" && !styles.some((g) => g.id === v) ? `<option value="auto" selected>Deleted style (default now)</option>` : "");
    const slotBox = (name) => {
      const v = current.slots[name];
      const w = s.slots[name].window;
      return `<fieldset class="slot-edit ${v ? "" : "is-off"}" data-slot="${esc(name)}">
        <div class="slot-edit-head">
          <label class="switch"><input type="checkbox" name="on-${esc(name)}" ${v ? "checked" : ""} ${dis}><span class="switch-ui" aria-hidden="true"></span>
            <span><b>${esc(cap(name))}</b> <span class="muted small">${esc(w[0])}–${esc(w[1])} ${tzLabel()}</span></span></label>
        </div>
        <div class="slot-edit-body">
          <div class="choices">${["auto", "reel", "carousel"].map((f) => `<label class="choice"><input type="radio" name="fmt-${esc(name)}" value="${f}" ${(v ? v.format : "auto") === f ? "checked" : ""} ${dis}><span>${esc(FORMAT_LABEL[f])}<small>${f === "auto" ? ((d.reels.slots || []).includes(name) ? "usually a Reel" : "usually a carousel") : f === "reel" ? "made by Claude" : "7 slides"}</small></span></label>`).join("")}</div>
          <label class="field type-field" ${v && v.format === "reel" ? "hidden" : ""}><span class="cap">Content type${v && v.format === "auto" ? " (carousels)" : ""}</span><select name="type-${esc(name)}" ${dis}>${typeOpts(v && v.format !== "reel" ? v.type : "auto")}</select></label>
          <label class="field genre-field" ${!v || v.format !== "carousel" ? "" : "hidden"}><span class="cap">Reel genre${v && v.format === "auto" ? " (if it's a Reel)" : ""}</span><select name="genre-${esc(name)}" ${dis || (genres.length ? "" : "disabled")}>${genreOpts(v && v.genre)}</select>
            <small class="muted">${genres.length ? `Claude follows the genre's prompt and invents a brand-new Reel. <a href="#/genres">Edit genres</a>` : `No genres yet: Claude invents freely. <a href="#/genres">Add a genre</a>`}</small></label>
          <label class="field style-field" ${!v || v.format !== "carousel" ? "" : "hidden"}><span class="cap">Reel style${v && v.format === "auto" ? " (if it's a Reel)" : ""}</span><select name="style-${esc(name)}" ${dis}>${styleOpts(v && v.style)}</select>
            <small class="muted">How the Reel looks. <a href="#/styles">See styles</a></small></label>
        </div>
      </fieldset>`;
    };
    const minDay = day0;
    v0.show(`
      <div class="page-head"><div><h1>Daily <em>slots</em></h1><p class="muted">Choose how many posts go out a day and what each slot posts. A change carries on every day after it, until you change it again.</p></div></div>
      <div class="grid grid-side">
        <form class="card" id="slots-form" data-guard>
          <div class="card-head"><h2>Slots</h2><span class="muted small" id="slots-count"></span></div>
          ${names.map(slotBox).join("")}
          <fieldset><legend>Starts</legend><div class="choices">
            <label class="choice"><input type="radio" name="start" value="today" ${dis}><span>Today<small>${esc(fmtDate(`${day0}T06:30:00Z`, false))}</small></span></label>
            <label class="choice"><input type="radio" name="start" value="tomorrow" ${dis}><span>Tomorrow<small>${esc(dayLabel(addDays(day0, 1)))}</small></span></label>
            <label class="choice"><input type="radio" name="start" value="date" ${dis}><span>Another day<small>pick below</small></span></label>
          </div>
          <input type="date" id="slots-date" class="slots-date" aria-label="Day the change starts" min="${minDay}" value="${addDays(day0, 2)}" ${dis}></fieldset>
          ${edit ? '<div class="form-foot"><p id="slots-line" class="small" aria-live="polite"></p><button class="btn" type="submit" id="slots-save">Save slots</button></div>' : '<div class="callout">Your role is <b>viewer</b>, so you can see the slot plan but not change it.</div>'}
        </form>
        <aside class="stack side">
          <div class="card" id="slots-what"></div>
          <div class="card"><div class="card-head"><h2>Next 7 days</h2><span class="muted small">as saved</span></div><div id="slots-week"></div></div>
          ${upcoming.length ? `<div class="card"><h2>Changes coming up</h2>${upcoming.map((x) => {
            const pl = cleanPlan(d.slotPlan.from[x], s) || {};
            return `<div class="item-head"><div><b>From ${esc(weekday(x))} ${esc(dayLabel(x))}</b><div class="muted small">${Object.keys(pl).length} slot${Object.keys(pl).length === 1 ? "" : "s"}: ${esc(Object.entries(pl).map(([n, v]) => `${cap(n)} (${planText(v, d.reels, n)})`).join("; ") || "no posts")}</div></div>
              ${edit ? `<button class="btn btn-ghost btn-sm" data-cancel="${esc(x)}">Cancel</button>` : ""}</div>`;
          }).join("")}</div>` : ""}
        </aside>
      </div>`);

    $("#slots-week").innerHTML = `<div class="q-cal-wrap"><table class="q-cal"><thead><tr><th></th>${names.map((n) => `<th>${esc(cap(n))}</th>`).join("")}</tr></thead><tbody>${
      Array.from({ length: 7 }, (_, i) => addDays(day0, i)).map((day) => {
        const pl = planFor(d.slotPlan, day, s).slots;
        return `<tr><th scope="row">${esc(weekday(day))} <span class="muted">${esc(i0(day))}</span></th>${names.map((n) => `<td><span class="q-free ${pl[n] ? "" : "q-off muted"}">${esc(pl[n] ? planText(pl[n], d.reels, n).replace(/ \(usually a (Reel|carousel)\)/, "") : "Off")}</span></td>`).join("")}</tr>`;
      }).join("")}</tbody></table></div>`;
    function i0(day) { return day === day0 ? "today" : fmtDate(`${day}T06:30:00Z`, false); }

    const form = $("#slots-form");
    const read = () => {
      const plan = {};
      for (const n of names) {
        if (!form[`on-${n}`].checked) continue;
        const fmt = form[`fmt-${n}`].value;  // Reels ignore the content type: their genre steers them
        plan[n] = { format: fmt, type: fmt === "reel" ? "auto" : form[`type-${n}`].value };
        const g = form[`genre-${n}`].value;
        if (fmt !== "carousel" && g && g !== "auto") plan[n].genre = g;
        const st = form[`style-${n}`] ? form[`style-${n}`].value : "auto";
        if (fmt !== "carousel" && st && st !== "auto") plan[n].style = st;
      }
      const pick = form.start.value;
      const start = pick === "today" ? day0 : pick === "tomorrow" ? addDays(day0, 1) : pick === "date" ? ($("#slots-date").value || "") : "";
      return { plan, start };
    };
    const posted = new Set((d.published || []).filter((p) => whereDay(p) === day0).map((p) => whereSlot(p, s)));
    function explain() {
      const { plan, start } = read();
      const n = Object.keys(plan).length;
      $("#slots-count").textContent = `${n} slot${n === 1 ? "" : "s"} a day`;
      form.querySelectorAll(".slot-edit").forEach((el) => el.classList.toggle("is-off", !plan[el.dataset.slot]));
      names.forEach((x) => {  // Reel slots pick a genre, carousel slots a content type, Bot decides both
        const fmt = form[`fmt-${x}`].value;
        const box = form.querySelector(`.slot-edit[data-slot="${x}"]`);
        box.querySelector(".type-field").hidden = fmt === "reel";
        box.querySelector(".genre-field").hidden = fmt === "carousel";
        box.querySelector(".style-field").hidden = fmt === "carousel";
        box.querySelector(".style-field .cap").textContent = fmt === "auto" ? "Reel style (if it's a Reel)" : "Reel style";
        box.querySelector(".type-field .cap").textContent = fmt === "auto" ? "Content type (carousels)" : "Content type";
        box.querySelector(".genre-field .cap").textContent = fmt === "auto" ? "Reel genre (if it's a Reel)" : "Reel genre";
      });
      const notes = [], warns = [];
      const reels = Object.values(plan).filter((v) => v.format === "reel").length;
      const promos = Object.values(plan).filter((v) => v.type === "promotional").length;
      if (!start) warns.push("Pick when this starts: today, tomorrow or another day. Nothing changes before that day.");
      else if (start < day0) warns.push("Choose today or a later day for the change to start.");
      if (!n) warns.push("No slots: the bot won't post at all from that day until you add a slot back.");
      if (reels >= 2) warns.push(`${reels} Reels a day uses the weekly Claude budget about ${reels} times as fast. When it runs low, Reels are made by the lighter model, then the Reel slots post carousels until the budget frees up.`);
      if (promos >= 2) warns.push(`${promos} promotional posts a day. The bot normally keeps it to one; your pick wins.`);
      if (start === day0) {
        const now = localMinutes();
        const passed = names.filter((x) => plan[x] && !posted.has(x) && now >= hmToMin(s.slots[x].window[1]));
        if (passed.length) notes.push(`Today's ${passed.join(" and ")} window has already closed, so ${passed.length > 1 ? "those slots start" : "that slot starts"} tomorrow.`);
        const done = names.filter((x) => posted.has(x));
        if (done.length) notes.push(`Already posted today: ${done.join(", ")}. Those posts stay.`);
      }
      const later = upcoming.filter((x) => x > start);
      if (later.length) warns.push(`This replaces the change${later.length > 1 ? "s" : ""} planned from ${later.map(dayLabel).join(", ")}.`);
      if (genres.length) notes.push(`Reel genres set to Bot decides cycle through your ${genres.length} genres, one after another (the one used least recently goes next). A genre picked here always wins.`);
      notes.push("Slots set to Bot decides keep learning which format and content type work best. A Reel slot posts a carousel if Claude can't make a Reel. Our own uploads in the Queue still replace the bot's post in their slot.");
      $("#slots-what").innerHTML = `<h2>What happens</h2>
        <p>${n ? `From <b>${esc(start ? (start === day0 ? "today" : weekday(start) + " " + dayLabel(start)) : "…")}</b> on, every day: ` : ""}${n ? Object.entries(plan).map(([x, v]) => `<b>${esc(cap(x))}</b> ${esc(planText(v, d.reels, x))}`).join("; ") : "no posts."}</p>
        ${warns.map((w) => `<div class="callout warn">${esc(w)}</div>`).join("")}
        ${notes.length ? `<ul class="small muted notes">${notes.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}`;
      $("#slots-line") && ($("#slots-line").textContent = start ? `${plural(n, "post")} a day, from ${start === day0 ? "today" : `${weekday(start)} ${dayLabel(start)}`}` : "Pick when this starts");
      return { plan, start, ok: !!start && start >= day0 };
    }
    form.addEventListener("change", explain);
    form.addEventListener("input", explain);
    $("#slots-date").addEventListener("change", () => { form.querySelector('input[name="start"][value="date"]').checked = true; explain(); });
    explain();

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const { plan, start, ok } = explain();
      if (!edit) return;
      if (!ok) { toast(start ? "Choose today or a later day." : "Pick when this starts: today, tomorrow or another day."); form.querySelector(start ? "#slots-date" : 'input[name="start"]').focus(); return; }
      const n = Object.keys(plan).length;
      const yes = await confirmBox({ title: "Save these slots?", body: `<p>From <b>${esc(start === day0 ? "today" : weekday(start) + " " + dayLabel(start))}</b> on, ${n ? `${n} post${n === 1 ? "" : "s"} a day:` : "no posts."}</p>
        ${n ? `<dl class="kv">${Object.entries(plan).map(([x, v]) => `<dt>${esc(cap(x))}</dt><dd>${esc(planText(v, d.reels, x))}</dd>`).join("")}</dl>` : ""}
        <p class="small muted">It stays like this every day until you change it again.</p>`, ok: "Save slots" });
      if (!yes) return;
      const btn = $("#slots-save");
      btn.disabled = true;
      try {
        await api("/api/slots", { method: "POST", body: { start, plan } });
        bust();
        form.classList.remove("dirty");
        toast("Slots saved");
        refresh();
      } catch (err) {
        oops(err);
        btn.disabled = false;
      }
    });
    page.querySelectorAll("[data-cancel]").forEach((b) => {
      b.onclick = async () => {
        const x = b.dataset.cancel;
        if (!(await confirmBox({ title: "Cancel this change?", body: `<p>The slots planned from <b>${esc(dayLabel(x))}</b> won't start; the current slots carry on.</p>`, ok: "Cancel the change", danger: true }))) return;
        try {
          await api("/api/slots/delete", { method: "POST", body: { start: x } });
          bust();
          toast("Change cancelled");
          refresh();
        } catch (err) { oops(err); }
      };
    });
  };

  // Analytics, Learning and Trends: see intel.js

  // ---------------------------------------------------------------- Runs

  pages.runs = async function (v) {
    const params = query();
    const watch = params.get("watch");
    const since = params.get("since");
    let watchId = params.get("id");
    const first = await cached("/api/runs", 8);
    const kinds = { "": "All", posts: "Posts", checks: "Checks", failed: "Failed" };
    const ui = pages.runs.ui = pages.runs.ui || { kind: "", quick: false };
    v.show(`
      <div class="page-head"><div><h1>What the <em>bot</em> is doing</h1><p class="muted">Every run on GitHub Actions, newest first. This page keeps itself up to date.</p></div></div>
      <div id="watch"></div>
      <div class="filters"><div class="seg" id="run-kind" role="group" aria-label="Kind of run">${Object.entries(kinds).map(([k, l]) => `<button data-v="${k}" class="${ui.kind === k ? "on" : ""}" aria-pressed="${ui.kind === k}">${l}</button>`).join("")}</div>
        <label class="check-inline"><input type="checkbox" id="show-quick" ${ui.quick ? "checked" : ""}> Show quick checks with no post due</label></div>
      <div class="card"><div id="run-list"></div></div>`);

    const fits = (r) => (!ui.kind || (ui.kind === "posts" ? r.workflow === "calendar" || r.workflow === "publish" : ui.kind === "checks" ? r.workflow === "health" || r.workflow === "weekly" : r.status === "completed" && !["success", "skipped", "cancelled"].includes(r.conclusion)));
    let shown = "";
    const list = (runs) => {
      const rows = runs.filter((r) => fits(r) && (ui.quick || !runLabel(r).quick));
      let day = "";
      const html = rows.map((r) => { const d = dayLabel(localDay(r.created_at)), head = d !== day ? `<h3 class="day-label">${esc(d)}</h3>` : ""; day = d; return head + runRow(r); }).join("")
        || `<div class="empty"><h2>${ui.kind === "failed" ? "Nothing has failed" : "No runs here"}</h2><p>${ui.kind === "failed" ? "Every recent run finished cleanly." : "Runs show up as soon as the bot starts one."}</p></div>`;
      if (html === shown) return;
      shown = html;
      $("#run-list").innerHTML = html;
      wireRuns($("#run-list"));
    };

    const draw = async (runs) => {
      if (!runs) { runs = (await fresh("/api/runs")).runs; }
      if (!v.live()) return true;
      list(runs);
      if (!watch) return false;
      let r = watchId ? runs.find((x) => String(x.id) === String(watchId)) : null;
      if (!r && since) {
        r = runs.filter((x) => x.workflow === watch && x.event === "workflow_dispatch" && !/\(timer\)/.test(x.title || "") && Date.parse(x.created_at) >= Date.parse(since) - 20e3)
          .sort((a, b) => a.created_at.localeCompare(b.created_at))[0];
      }
      if (r) watchId = String(r.id);
      await drawWatch(r);
      return r && r.status === "completed";
    };

    const what = watch === "publish" ? "publish" : watch === "health" ? "health check" : watch === "weekly" ? "weekly recap" : "post";
    let told = false;
    const drawWatch = async (r) => {
      if (!r) {
        $("#watch").innerHTML = `<section class="card watch"><h2><span class="spinner"></span> Starting the ${what}</h2><p class="muted">GitHub usually picks it up within a minute.</p></section>`;
        return;
      }
      const l = runLabel(r);
      let steps = "";
      let flat = [];
      try {
        const { jobs } = await api(`/api/run?id=${r.id}`);
        flat = jobs.flatMap((j) => j.steps);
        steps = stepList(jobs);
      } catch { /* steps are optional */ }
      if (!v.live()) return;
      const done = r.status === "completed";
      const gen = flat.find((s) => s.name === "Generate");
      const pub = flat.find((s) => /^Publish/.test(s.name));
      let result = "";
      if (done && r.conclusion === "success" && watch === "health") {
        result = `<div class="callout good"><strong>Check finished</strong><span><a href="#/alerts">See Alerts</a>: anything it found is listed there.</span></div>`;
      } else if (done && r.conclusion === "success") {
        if (watch === "calendar" && gen && gen.conclusion === "skipped") {
          result = `<div class="callout warn"><strong>The bot decided not to post</strong>The slot or today's limit was already used. <a href="${esc(r.url)}" target="_blank" rel="noopener">The run's summary</a> says why. You can try again with "Post anyway".</div>`;
        } else if (watch === "publish" && flat.some((s) => /^Stopped: the draft changed/.test(s.name) && s.conclusion === "success")) {
          result = `<div class="callout warn"><strong>Nothing was posted</strong>A newer post replaced the draft you approved before this run started. <a href="#/">Check the new draft on the Overview</a> and publish it if it looks right.</div>`;
        } else if (watch === "calendar" && pub && pub.conclusion === "skipped") {
          result = `<div class="callout info"><strong>The post is made and waiting</strong>Auto-publish is paused, so it is a draft now. <a href="#/">Publish it from the Overview</a>.</div>`;
        } else {
          result = `<div class="callout good"><strong>Finished</strong><span><a href="#/posts">See it in Posts</a>. If it is not there, <a href="${esc(r.url)}" target="_blank" rel="noopener">the run's log</a> says why the bot held it back.</span></div>`;
        }
      } else if (done) {
        result = `<div class="callout bad"><strong>The run ${esc(r.conclusion || "failed")}</strong><span><a href="${esc(r.url)}" target="_blank" rel="noopener">Open it on GitHub</a> to see what went wrong.</span></div>`;
      }
      const count = flat.filter((s) => s.status === "completed").length;
      const nowStep = flat.find((s) => s.status === "in_progress");
      $("#watch").innerHTML = `<section class="card watch${done ? "" : " going"}"><div class="card-head"><h2>${done ? `The ${what} run` : `The ${what} is on its way`}</h2>${l.badge}</div>
        ${!done && flat.length ? `<div class="meter" role="progressbar" aria-valuemin="0" aria-valuemax="${flat.length}" aria-valuenow="${count}" aria-label="Steps done"><i style="width:${Math.round((count / flat.length) * 100)}%"></i></div>` : ""}
        <p class="muted small">${!done && nowStep ? `Now: ${esc(nowStep.name)}. ` : ""}${esc(l.wf)}, started ${esc(ago(r.created_at))}. <a href="${esc(r.url)}" target="_blank" rel="noopener">Open on GitHub</a></p>
        ${result}${steps}</section>`;
      if (done) {
        bust(["/api/overview", "/api/posts", "/api/alerts", "/api/queue"]);
        if (told === false && document.hidden) document.title = `${r.conclusion === "success" ? "Done" : "Failed"}: ${what} · RXT Marketing`;   // seen from another tab
        told = true;
      }
    };

    $("#show-quick").onchange = (e) => { ui.quick = e.target.checked; draw(state.cache["/api/runs"].data.runs); };
    document.querySelectorAll("#run-kind button").forEach((b) => {
      b.onclick = () => {
        ui.kind = b.dataset.v;
        document.querySelectorAll("#run-kind button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
        list(state.cache["/api/runs"].data.runs);
      };
    });
    list(first.runs);
    let finished = await draw(first.runs);
    if (!v.live()) return;
    if (watch && !finished) state.timers.push(setInterval(async () => {   // keeps going in a background tab, so its title can say when it is done
      if (finished) return;
      try { finished = await draw(); } catch { /* try again next tick */ }
    }, 8000));
    else every(30000, () => draw().catch(() => {}));
  };

  // ---------------------------------------------------------------- Alerts

  function alertName(title) {
    return String(title || "").replace(/^Bot alert:\s*/, "");
  }

  function alertKind(title) {
    if (/token/i.test(title)) return { label: "Token", cls: "bad" };
    if (/missed/i.test(title)) return { label: "Missed post", cls: "warn" };
    return { label: "Run failed", cls: "bad" };
  }

  // When each token runs out. Reminders are emailed 14 days ahead by the nightly health check.
  function tokenCard(tokens) {
    const d = tokens.dashboard ? new Date(tokens.dashboard) : null;
    const days = d ? Math.floor((d - Date.now()) / 86400e3) : null;
    const badge = !d ? '<span class="badge">Not known yet</span>'
      : days < 0 ? '<span class="badge bad">Expired</span>'
      : days < 14 ? `<span class="badge bad">${days} day${days === 1 ? "" : "s"} left</span>`
      : days < 45 ? `<span class="badge warn">${days} days left</span>`
      : `<span class="badge good">${days} days left</span>`;
    return `<div class="card"><div class="card-head"><h2>Token reminders</h2><span class="muted small">emailed 14 days before expiry</span></div>
      <div class="token-row"><div class="token-what"><b>Dashboard GitHub token</b><div class="muted small">Lets this site show runs, start posts and switch the publishing mode.</div></div>
        <div class="token-when">${d ? "Expires " + esc(fmtDate(d.toISOString(), false)) + " " + d.getUTCFullYear() : "Saved after the next page load"}</div>${badge}</div>
    </div>`;
  }

  pages.alerts = async function (v) {
    const loaded = await cached("/api/alerts", 30);
    v.show(`
      <div class="page-head"><div><h1>Bot <em>alerts</em></h1><p class="muted">When a post, Reel or run fails, the dashboard's token is about to expire, or a slot passes without a post. Each alert is also emailed to you as a GitHub issue.</p></div>
        ${canPost() ? '<button class="btn btn-ghost" id="run-health">Run health check now</button>' : ""}</div>
      <div id="alerts"></div>`);
    const draw = (a) => {
      const box = $("#alerts");
      if (!a.enabled) {
        box.innerHTML = `<div class="callout warn"><strong>The dashboard cannot read alerts yet</strong>
          <span>Edit the dashboard's GitHub token and set <b>Issues</b> to <b>Read and write</b> (step 1 of the setup guide in dashboard/README.md). The alert emails still reach you in the meantime.</span></div>` + tokenCard(a.tokens || {});
        return;
      }
      const card = (i) => {
        const k = alertKind(i.title);
        return `<div class="card alert-card">
          <div class="card-head"><h2>${esc(cap(alertName(i.title)))}</h2><span class="badge ${k.cls}">${esc(k.label)}</span></div>
          <p class="muted small">First seen ${esc(fmtDate(i.created_at))} ${tzLabel()}${i.comments ? `, happened again ${i.comments} time${i.comments > 1 ? "s" : ""}, last ${esc(ago(i.updated_at))}` : ""}</p>
          <div class="md">${window.renderMarkdown(i.latest ? i.latest.body.replace(/^\*\*It happened again\.\*\*\s*/, "") : i.body)}</div>
          <div class="row">
            ${canPost() ? `<button class="btn btn-sm" data-close="${i.number}" data-title="${esc(alertName(i.title))}">Mark fixed</button>` : ""}
            <a class="btn btn-ghost btn-sm" href="${esc(i.url)}" target="_blank" rel="noopener">Open on GitHub</a></div>
        </div>`;
      };
      box.innerHTML = (a.open.length ? a.open.map(card).join("")
        : `<div class="callout good"><strong>All clear</strong><span>No open alerts. The daily health check runs at about 22:57 ${tzLabel()}.</span></div>`)
        + tokenCard(a.tokens || {})
        + `<div class="card"><div class="card-head"><h2>Recently fixed</h2></div>${a.closed.length
          ? `<div class="table-wrap"><table><thead><tr><th>Alert</th><th>Started</th><th>Fixed</th><th></th></tr></thead><tbody>${a.closed.map((i) => `<tr>
            <td>${esc(cap(alertName(i.title)))}</td><td class="nowrap">${esc(fmtDate(i.created_at))}</td><td class="nowrap">${esc(fmtDate(i.closed_at))}</td>
            <td><a class="small" href="${esc(i.url)}" target="_blank" rel="noopener">GitHub</a></td></tr>`).join("")}</tbody></table></div>`
          : '<p class="empty">Nothing yet.</p>'}</div>`;
      box.querySelectorAll("[data-close]").forEach((b) => {
        b.onclick = async () => {
          const ok = await confirmBox({ title: "Mark this alert fixed?", body: `<p>This closes “${esc(b.dataset.title)}” on GitHub. If the problem happens again, the bot opens a new alert.</p>`, ok: "Mark fixed" });
          if (!ok) return;
          try {
            await api("/api/alerts/close", { method: "POST", body: { number: Number(b.dataset.close) } });
            toast("Alert closed");
            bust();
            refresh();
            updateAlertCount();
          } catch (e) { oops(e); }
        };
      });
    };
    if ($("#run-health")) {
      $("#run-health").onclick = async () => {
        try {
          const res = await api("/api/health", { method: "POST" });
          toast("Health check started. Any problem shows up here in about a minute.");
          location.hash = `#/runs?watch=health&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
        } catch (e) { oops(e); }
      };
    }
    draw(loaded);
    every(60000, () => { const was = state.cache["/api/alerts"]?.text; fresh("/api/alerts").then((a) => { if (v.live() && !inUse() && state.cache["/api/alerts"]?.text !== was) draw(a); }).catch(() => {}); });
  };

  // ---------------------------------------------------------------- Reports

  pages.reports = async function (v) {
    const params = query();
    const docs = await cached("/api/docs", 60);
    const tab = params.get("doc") || (docs.weekly.length ? "weekly/" + docs.weekly[0] : "report");
    v.show(`
      <div class="page-head"><div><h1>The bot's <em>reports</em></h1><p class="muted">Written by the bot: the Monday recap, what is working, and today's trends.</p></div></div>
      <div class="filters">
        <div class="seg" id="doc-tabs">
          <button data-v="weekly">Weekly recap</button><button data-v="report">What works</button><button data-v="trends">Trends</button></div>
        <span class="row" id="weeks" ${docs.weekly.length ? "" : "hidden"}><button class="btn btn-ghost btn-sm" id="week-older">Older</button><select id="week" aria-label="Week">${docs.weekly.map((w) => `<option value="weekly/${esc(w)}">Week ending ${esc(w.replace(/\.md$/, ""))}</option>`).join("")}</select><button class="btn btn-ghost btn-sm" id="week-newer">Newer</button></span>
      </div>
      <div class="card md" id="doc"></div>`);
    let turn = 0;
    const show = async (name) => {
      const kind = name.startsWith("weekly") ? "weekly" : name;
      document.querySelectorAll("#doc-tabs button").forEach((b) => b.classList.toggle("on", b.dataset.v === kind));
      $("#weeks").hidden = kind !== "weekly" || !docs.weekly.length;
      if (kind === "weekly" && !docs.weekly.length) {
        $("#doc").innerHTML = '<div class="empty"><h2>No weekly recap yet</h2><p>The first one is written on Monday morning (about 05:47 IST) and also emailed as a GitHub issue.</p></div>';
        return;
      }
      if (kind === "weekly" && name === "weekly") name = "weekly/" + docs.weekly[0];
      if (kind === "weekly") {
        $("#week").value = name;
        const i = docs.weekly.indexOf(name.slice(7));
        $("#week-newer").disabled = i <= 0;
        $("#week-older").disabled = i < 0 || i >= docs.weekly.length - 1;
      }
      // the report you are reading lives in the address, so a reload or a shared link opens the same one
      here = `#/reports?doc=${encodeURIComponent(name)}`;
      if (location.hash !== here) history.replaceState(null, "", here);
      const n = ++turn;
      const path = `/api/doc?name=${encodeURIComponent(name)}`;
      if (!state.cache[path]) $("#doc").innerHTML = '<div class="sk-page"><i class="sk sk-line"></i><i class="sk sk-line"></i><i class="sk sk-line sk-short"></i></div>';
      try {
        const d = await cached(path, 60);
        if (!v.live() || n !== turn) return;
        $("#doc").innerHTML = window.renderMarkdown(d.text);
      } catch (e) {
        if (v.live() && n === turn) $("#doc").innerHTML = `<div class="empty">${esc(e.message)}</div>`;
      }
    };
    document.querySelectorAll("#doc-tabs button").forEach((b) => { b.onclick = () => show(b.dataset.v); });
    $("#week").onchange = () => show($("#week").value);
    const move = (by) => { const i = docs.weekly.indexOf($("#week").value.slice(7)) + by; if (docs.weekly[i]) show(`weekly/${docs.weekly[i]}`); };
    $("#week-newer").onclick = () => move(-1);
    $("#week-older").onclick = () => move(1);
    await show(tab);
  };

  // ---------------------------------------------------------------- Activity log

  pages.audit = async function (v) {
    const first = await api("/api/audit");
    v.show(`<div class="page-head"><div><h1>Who did <em>what</em></h1><p class="muted">Who signed in and what they did from this dashboard. Kept for a year.</p></div></div>
      <div class="filters"><label class="search"><span class="sr-only">Search the log</span><input type="search" id="au-q" placeholder="Search people and actions" autocomplete="off"></label>
        <select id="au-who" aria-label="Person"><option value="">Everyone</option></select></div>
      <div class="card"><div id="audit"></div><div id="more"></div></div>`);
    const rows = [];
    const draw = () => {
      const label = (e) => {
        const det = e.details || {};
        if (e.action === "changed the slot plan") return `Changed the slots, from ${esc(det.from)}: ${esc(det.slots)}`;
        if (e.action === "started a post") return `Started a post, slot ${esc(det.slot)}, format ${esc(det.format)}${det.genre && det.genre !== "auto" ? `, genre ${esc(det.genre)}` : ""}${det.force ? ", post anyway" : ""}`;
        if (/a Reel genre$/.test(e.action)) return `${esc(cap(e.action))}, ${esc(det.name || det.id || "")}`;
        if (/Reel (style|helper)|default Reel style|helper's styles|Reel style rotation/.test(e.action)) return `${esc(cap(e.action))}, ${esc(det.name || det.id || "")}${det.scope ? ` (${esc(det.scope)})` : ""}`;
        if (e.action === "remade a Reel in another style") return `Remade a Reel in another style, ${esc(det.restyle || "")} as ${esc(det.style || "")}`;
        if (e.action === "marked the draft as posted") return `Marked the draft “${esc(det.topic)}” as posted (put on Instagram by hand)`;
        if (e.action === "published the draft") return `Published the draft “${esc(det.topic)}”${det.force ? " (post anyway)" : ""}`;
        if (e.action === "ran the health check") return "Ran the health check";
        if (e.action === "marked an alert fixed") return `Marked alert fixed, ${esc(det.title || "")}`;
        if (e.action === "sign-in refused") return `<span class="error">Sign-in refused</span>, ${esc(det.reason || "")}`;
        return esc(cap(e.action));
      };
      const words = $("#au-q").value.toLowerCase().split(/\s+/).filter(Boolean), who = $("#au-who").value;
      const list = rows.filter((e) => (!who || e.who === who) && words.every((w) => `${e.name || ""} ${e.who} ${e.action} ${JSON.stringify(e.details || {})}`.toLowerCase().includes(w)));
      let day = "";
      $("#audit").innerHTML = list.map((e) => {
        const d = dayLabel(localDay(e.at)), head = d !== day ? `<h3 class="day-label">${esc(d)}</h3>` : "";
        day = d;
        const run = e.details?.run ? `<a class="small" href="#/runs?watch=${e.action === "published the draft" ? "publish" : e.action === "ran the health check" ? "health" : "calendar"}&id=${esc(e.details.run)}">See the run</a>` : "";
        return `${head}<div class="log"><time>${esc(localHM(e.at))}</time><div><p>${label(e)}</p><p class="muted small">${esc(e.name || e.who)}${e.name && e.who !== e.name ? `, ${esc(e.who)}` : ""}${e.role ? ` (${esc(e.role)})` : ""}</p></div>${run}</div>`;
      }).join("") || `<div class="empty"><h2>${rows.length ? "Nothing matches" : "Nothing yet"}</h2><p>${rows.length ? "Try another word, or load older entries." : "Sign-ins and changes show up here."}</p></div>`;
    };
    const take = (d) => {
      if (d.disabled) {
        $("#audit").innerHTML = '<div class="callout warn"><strong>The activity log is not switched on</strong>Bind a KV namespace called AUDIT in Cloudflare (step 5 of the setup guide).</div>';
        return;
      }
      rows.push(...d.entries);
      const now = $("#au-who").value, people = [...new Map(rows.map((e) => [e.who, e.name || e.who])).entries()];
      $("#au-who").innerHTML = `<option value="">Everyone</option>${people.map(([k, n]) => `<option value="${esc(k)}">${esc(n)}</option>`).join("")}`;
      $("#au-who").value = now;
      draw();
      $("#more").innerHTML = d.cursor ? '<button class="btn btn-ghost btn-sm">Load older entries</button>' : "";
      if (d.cursor) $("#more button").onclick = async (ev) => {
        ev.target.disabled = true;
        try { const m = await api(`/api/audit?cursor=${encodeURIComponent(d.cursor)}`); if (v.live()) take(m); } catch (e) { oops(e); ev.target.disabled = false; }
      };
    };
    $("#au-q").oninput = draw;
    $("#au-who").onchange = draw;
    take(first);
  };

  // intel.js (Analytics intelligence, Learning, Trends), find.js (search) and desk.js (motion) use these
  window.rxtApp = { pages, $, esc, api, cached, peek, num, num1, cap, plural, fmtDate, ago, dayLabel, setOffset, page, route, refresh, hideTip,
    openModal, closeModal, confirmBox, toast, oops, bust, noteStyles, canPost, isAdmin, thumbs, covers, query,
    postList, folderOf, mediaFor, whereDay, openPost, publishDraft, logout, TITLES,
    get me() { return state.me; }, get route0() { return lastRoute; } };

  // Start after every script on the page has run.
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
