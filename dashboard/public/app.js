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
  const KEEP = /^\/api\/(overview|posts|queue|slots|genres|music|styles|places|alerts|runs|docs|doc|intel|live|facebook)\b/;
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
    t.setAttribute("role", kind === "bad" ? "alert" : "status");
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
    tip.style.left = `${Math.max(8, x)}px`;
    tip.style.top = `${Math.max(8, y)}px`;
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
    document.body.style.overflow = "hidden";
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
    document.body.style.overflow = "";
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

  function confirmBox({ title, body, ok = "Confirm", no = "Cancel", danger = false, hands = false }) {
    return new Promise((resolve) => {
      let yes = false;
      openModal(`${hands ? '<div class="hands" aria-hidden="true"><i></i><b></b><i></i></div>' : ""}<h2 id="modal-title">${esc(title)}</h2><div class="stack" style="gap:12px">${body}</div>
        <div class="row" style="margin-top:18px;justify-content:flex-end">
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
  const LANDING_TITLE = document.title;

  function showLanding() {
    clearTimers();
    closeModal();
    routeSeq++;
    document.body.classList.remove("app", "menu-open");
    document.body.removeAttribute("data-route");
    document.body.removeAttribute("data-group");
    window.rxtParts?.wear("landing");
    setMore(false);
    document.body.classList.add("landing");
    document.documentElement.classList.add("landing-lock");
    document.title = LANDING_TITLE;
    page.innerHTML = "";
    lastRoute = "";
    document.documentElement.classList.remove("was-in");
    window.rxtParts?.landing();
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
    $("#me").innerHTML = `<div class="who">${me.picture ? `<img src="${esc(me.picture)}" alt="" referrerpolicy="no-referrer">` : ""}
      <span class="name" title="${esc(me.email || me.github)}">${esc(me.name || me.email)}</span><span class="role">${esc(cap(me.role))}</span></div>
      <button class="btn-quiet" id="logout">Sign out</button>`;
    // The phone's list of all pages shows who is signed in and holds Sign out too.
    $("#more-me").innerHTML = `${me.picture ? `<img src="${esc(me.picture)}" alt="" referrerpolicy="no-referrer">` : `<span class="more-avatar">${esc((me.name || me.email || "?").trim().charAt(0).toUpperCase())}</span>`}
      <span class="more-who"><b>${esc(me.name || me.email || me.github)}</b><small>${esc(cap(me.role))}${me.email && me.name ? ` · ${esc(me.email)}` : ""}</small></span>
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
    window.rxtParts?.wear("desk");
    document.body.classList.remove("landing");
    document.body.classList.add("app");
    document.documentElement.classList.remove("landing-lock");
    if (wanted) { history.replaceState(null, "", wanted); wanted = null; }
    else if (!location.hash.startsWith("#/")) history.replaceState(null, "", "#/");
    drawMe();
    route();
  }

  const canPost = () => state.me && (state.me.role === "admin" || state.me.role === "editor");
  const isAdmin = () => state.me && state.me.role === "admin";

  // ---------------------------------------------------------------- router

  const pages = {};
  const TITLES = { overview: "Overview", new: "New post", queue: "Queue", slots: "Slots", genres: "Genres", music: "Music", styles: "Styles", places: "Places", posts: "Posts", analytics: "Analytics", learning: "Learning", trends: "Trends", runs: "Runs", alerts: "Alerts", reports: "Reports", audit: "Activity" };

  // ---- work you have typed is never thrown away by a redraw or a stray tap on another tab
  const unsaved = () => page.querySelector("form[data-guard].dirty");
  const uploading = () => !!page.querySelector("form.busy");
  const touched = (e) => { const f = e.target.closest && e.target.closest("form"); if (f) f.classList.add("dirty"); };
  page.addEventListener("input", touched);
  page.addEventListener("change", touched);
  window.addEventListener("beforeunload", (e) => { if (state.me && (unsaved() || uploading())) { e.preventDefault(); e.returnValue = ""; } });

  let here = "", leaving = false;
  window.addEventListener("hashchange", async (e) => {
    if (!state.me) return;
    // while a page is held back, nothing else that listens for a new page may hear of it either
    if (leaving) { leaving = false; e.stopImmediatePropagation(); return; }
    if (location.hash === here) return;
    if (here && (unsaved() || uploading())) {
      const to = location.hash;
      e.stopImmediatePropagation();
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
  // Once signed in, the logo means "Overview".
  $(".dh-logo").addEventListener("click", (e) => {
    if (!state.me) return;
    e.preventDefault();
    if (location.hash === "#/") window.scrollTo({ top: 0, behavior: "smooth" }); else location.hash = "#/";
  });

  // ---------------------------------------------------------------- phone navigation
  // Five words at the bottom of the screen, one for each group of pages, and a sheet that lists every page.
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
  // The five groups in the header and the tab bar. A page's address does not change with its group.
  const GROUP = { overview: "today", new: "new", queue: "plan", slots: "plan", genres: "plan", styles: "plan", places: "plan", music: "plan", posts: "results", analytics: "results", learning: "results", trends: "results", reports: "results", runs: "desk", alerts: "desk", audit: "desk" };

  // ---------------------------------------------------------------- opening and redrawing pages

  const MOVED = {};             // thrown when a page finishes loading after you already moved on
  let lastRoute = "";
  let routeSeq = 0;
  let redrawLater = false;
  const query = () => new URLSearchParams(location.hash.split("?")[1] || "");
  const TICK = (cls = "") => `<i class="tk ${cls}" aria-hidden="true"><svg viewBox="0 0 24 24"><path pathLength="1" d="M3.5 13 9.5 19 21 4.5"/></svg></i>`;
  // While a page is on its way: the first lines of a plate, being cut.
  const loading = (says) => `<div class="ld wait" role="status"><svg viewBox="-200 -200 400 400" aria-hidden="true">${[[190, 0], [168, 9], [140, 12], [104, 9], [72, 6]].map(([r, k], i) => {
    const d = Array.from({ length: 181 }, (_, j) => { const a = j / 90 * Math.PI, q = r + (k ? 13 * Math.sin(k * a + i) : 0); return `${j ? "L" : "M"}${(q * Math.cos(a)).toFixed(1)} ${(q * Math.sin(a)).toFixed(1)}`; }).join("");
    return `<path pathLength="1" d="${d}" style="--i:${i}"/>`; }).join("")}</svg><p>${says}</p></div>`;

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
      document.querySelectorAll(".sidebar a, .tabbar a, .more-links a").forEach((a) => {
        const on = a.dataset.page === current;
        a.classList.toggle("active", on);
        if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
      });
      document.body.dataset.route = current;
      document.body.dataset.group = GROUP[current];
      document.querySelectorAll("[data-top]").forEach((a) => {
        const on = a.dataset.top === GROUP[current];
        a.classList.toggle("on", on);
        if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
      });
      document.title = `${TITLES[current]} · RXT Marketing`;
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
        const enter = first && opened;
        page.classList.toggle("enter", enter);   // the entrance plays when you open a page, not when it redraws
        page.innerHTML = html;
        if (first && !soft) window.scrollTo({ top: 0, behavior: "instant" });
        else window.scrollTo({ top: keepY, behavior: "instant" });
        first = false;
        document.dispatchEvent(new Event("rxt:page"));   // the decoration scripts dress the page before it is seen
        thumbs.watch(page);
      },
    };
    // Nothing flashes when the answer is already here; a slow one says "Loading" after a moment.
    if (!soft && !page.querySelector(".wait")) slow = setTimeout(() => { if (seq === routeSeq && first) { page.innerHTML = loading(current === "overview" ? "Loading today…" : "Loading…"); window.scrollTo({ top: 0, behavior: "instant" }); } }, page.firstElementChild ? 140 : 0);
    toCheck = new Set();
    drawing = !soft;
    const old = {};
    const seen = () => { drawing = false; toCheck.forEach((k) => { old[k] = state.cache[k] && state.cache[k].text; }); };
    Promise.resolve().then(() => pages[current](v)).then(() => {
      if (seq !== routeSeq) return;
      seen();
      document.dispatchEvent(new Event("rxt:page"));   // and again for the parts a page fills in after its first picture
      if (!soft) page.focus({ preventScroll: true });
      if (!intelReady) setTimeout(() => loadIntel().catch(() => {}), 2500);   // the other pages' code, once this one is up
      if (toCheck.size) check([...toCheck], old, seq);
      updateAlertCount();
    }, (e) => {
      clearTimeout(slow);
      if (e === MOVED || seq !== routeSeq) return;
      seen();
      if (soft && page.firstElementChild) { oops(e); return; }
      page.innerHTML = `<div class="callout bad"><strong>Could not load this page</strong>${esc(e.message)}<div class="row" style="margin-top:10px"><button class="btn btn-sm" id="try-again">Try again</button></div></div>`;
      $("#try-again").onclick = () => route();
    });
  }

  // Redraw the page you are on with fresh answers, without moving it.
  function refresh() { route({ soft: true }); }
  // Before a redraw nobody asked for: is someone in the middle of something?
  const inUse = () => !$("#modal").hidden || !!page.querySelector("form.dirty, form.busy, audio, video, details[open], [data-hold]") || (page.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName));
  function redraw() { if (state.me) { if (inUse()) redrawLater = true; else refresh(); } }

  function check(paths, old, seq) {
    Promise.all(paths.map(fresh)).then(() => {
      if (seq === routeSeq && paths.some((k) => state.cache[k] && state.cache[k].text !== old[k])) redraw();
    }, (e) => {
      if (seq !== routeSeq || !state.me) return;
      const saved = Math.max(0, ...paths.map((k) => (state.cache[k] && (state.cache[k].at || state.cache[k].saved)) || 0));
      toast(`${e.message}${saved ? ` This is from ${ago(new Date(saved).toISOString())}.` : ""}`, 6000, "bad");
    });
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
  const PATHS = { overview: ["/api/overview", "/api/posts"], new: ["/api/overview"], queue: ["/api/queue"], slots: ["/api/slots"], posts: ["/api/posts"], runs: ["/api/runs"], alerts: ["/api/alerts"], places: ["/api/places"] };
  const pagePaths = () => (PATHS[lastRoute] || []).filter((k) => state.cache[k]);

  // Pointing at a tab (or touching it) starts its answer on the way, so the page is usually there by the tap's end.
  const FIRST = { overview: ["/api/overview"], new: ["/api/overview", "/api/slots"], queue: ["/api/queue"], slots: ["/api/slots"], genres: ["/api/genres"], music: ["/api/music"], styles: ["/api/styles"], places: ["/api/places"], posts: ["/api/posts", "/api/overview"], analytics: ["/api/intel?part=analytics"], learning: ["/api/intel?part=learning"], trends: ["/api/intel?part=trends"], runs: ["/api/runs"], alerts: ["/api/alerts"], reports: ["/api/docs"] };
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
      document.querySelectorAll("[data-alert-dot]").forEach((dot) => { dot.hidden = !n; });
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
  // What a slot will post, in words: "Reel · Mini drama", "Bot decides" ...
  function planText(v, reels, name) {
    if (!v) return "Off";
    const fmt = v.format === "auto" ? ((reels?.slots || []).includes(name) && reels?.enabled !== false ? "Bot decides (usually a Reel)" : "Bot decides (usually a carousel)") : FORMAT_LABEL[v.format];
    const bits = [fmt];
    if (v.type !== "auto" && v.format !== "reel") bits.push(TYPE_LABEL[v.type]);  // Reels: Claude invents the idea
    if (v.genre && v.format !== "carousel") bits.push(`${v.format === "auto" ? "Reel genre " : ""}${genreName(v.genre)}`);
    if (v.style && v.format !== "carousel") bits.push(`${styleName(v.style)} style`);
    return bits.join(" · ");
  }

  const activeRun = (runs, wf) => (runs || []).find((r) => (!wf || r.workflow === wf) && r.status !== "completed");

  // Mirrors slots.due() and main.publish() in the bot, so people see what a run will do
  // before they press the button. The bot makes the final call.
  function predict(overview, { slot, format, force, genre, place }) {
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
    // A post that is being made right now has taken its slot by the time this run's turn comes. (A run that only looks is over in seconds.)
    const other = activeRun(overview.runs, "calendar"), making = other && Date.now() - Date.parse(other.started_at) > 4 * 60e3;
    const taken = making ? (slots.find((x) => !t.done.has(x.name) && x.name !== waiting && now < x.end) || {}).name : null;

    if (slot && slot !== "next") {
      if (slot === taken && !force) {
        out.why = `The bot is making the ${slot} slot's post right now. Tick "Post anyway" to get this one too, as soon as that is done.`;
      } else if (t.done.has(slot) && !force) {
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
    } else if (making && !force) {
      out.why = `The bot is making ${taken ? `the ${taken} slot's` : "a"} post right now, and it leaves ${gapMin} min between posts. Tick "Post anyway" to get this one too, as soon as that is done.`;
    } else if (gap < gapMin && !force) {
      out.why = `The last post went out ${Math.round(gap)} min ago and the bot waits ${gapMin} min between posts. Wait ${Math.ceil(gapMin - gap)} more min, or tick "Post anyway".`;
    } else {
      const open = slots.filter((x) => !t.done.has(x.name) && x.name !== waiting && x.name !== taken);
      const current = open.find((x) => x.start <= now && now < x.end);
      const next = open.find((x) => now < x.end);
      if (current) { out.runs = true; out.slot = current.name; out.why = `Makes the ${current.name} slot's post now (its window is open until ${current.window[1]} ${tzLabel()}).`; }
      else if (next) { out.runs = true; out.slot = next.name; out.why = `Makes the ${next.name} slot's post now, early (its window opens at ${next.window[0]} ${tzLabel()}).`; }
      else if (force) { out.runs = true; out.slot = "extra"; out.why = "Every slot today is done or closed, so this makes an extra post."; }
      else out.why = slots.length ? `Every slot today is done or closed. Tick "Post anyway" for an extra post.` : `No slots run today in the slot plan. Tick "Post anyway" for an extra post.`;
    }

    const ours = out.runs && out.slot !== "extra" ? queuedFor(overview, out.slot) : null;
    if (ours && place) out.warnings.push(`The ${out.slot} slot has one of our own posts queued ("${ours.topic || ours.id}"). This Reel takes its place today, and that post goes out in the same slot the next day.`);
    const usesOurs = ours && !place && !(format !== "auto" && (format === "reel") !== ((ours.kind || "reel") === "reel"));
    out.ours = usesOurs ? ours : null;   // for the note on New post: what gets printed
    if (usesOurs) out.notes.push(`The ${out.slot} slot has one of our own posts queued ("${ours.topic || ours.id}", ${kindLabel(ours)}), so this run posts that instead of making a new one.`);
    if (out.runs) {
      const reelsToday = t.posts.filter((p) => p.format === "reel").length;
      const reelCfg = overview.reels || {};
      const picked = plan[out.slot] || { format: "auto", type: "auto" };
      const autoReel = picked.format === "reel" || (picked.format === "auto" && (reelCfg.slots || []).includes(out.slot));
      if (usesOurs) { /* nothing is made, the upload is posted */ } else if (format === "reel" || (format === "auto" && autoReel)) {
        out.notes.push("Reels usually take 1.5 to 2.5 hours to make, check and upload, and up to about 6 when one is hard to finish.");
        if (format === "reel") out.notes.push("You picked a Reel, so it's made even if the week's Claude budget is spent (the lighter model makes it then), and uses more of your Claude plan.");
        if (format === "auto" && picked.format === "reel") out.notes.push(`The slot plan gives the ${out.slot} slot a Reel. If Claude can't make one (weekly budget, login), it posts a carousel.`);
        if (format === "reel" && picked.format !== "reel" && reelsToday >= (reelCfg.per_day || 1)) out.warnings.push(`A Reel already went out today (the plan is ${reelCfg.per_day || 1} a day).`);
      } else out.notes.push("Carousels usually take about 5 minutes to make and publish.");
      const makesReel = format === "reel" || (format === "auto" && autoReel);
      out.makes = makesReel ? "reel" : "carousel";
      out.sure = format !== "auto" || picked.format !== "auto";
      out.plan = picked;
      if (!usesOurs && makesReel) out.notes.push(Object.keys(GENRES).length ? `Claude invents a brand-new Reel following ${genre && genre !== "auto" ? `the genre ${genreName(genre)}` : picked.genre ? `the slot plan's genre, ${genreName(picked.genre)}` : "the next of your genres (they cycle in turn)"}. If Claude can't make one, the carousel follows the slot plan.` : "Claude invents each Reel's idea itself (or makes a sequel of a winning Reel), whatever the slot's content type. If Claude can't make one, the carousel follows the slot plan.");
      else if (!usesOurs) out.notes.push(picked.type !== "auto" ? `The slot plan makes this a${picked.type === "educational" ? "n" : ""} ${TYPE_LABEL[picked.type].toLowerCase()} post (educational if no safe trend is around); the bot picks the topic.` : "The bot picks the topic and the content type (educational, news, general trends or promotional) from what has been working, and keeps promotional posts to one a day.");
      if (force) out.warnings.push(`"Post anyway" skips the bot's own daily limits (${maxDay} a day, ${gapMin} min apart, one post per slot). Instagram's own cap of about 100 API posts a day still applies.`);
      if (!overview.autoPublish) out.publishes = false;
      if (!overview.autoPublish) out.notes.push("Manual approval is on, so the post will wait on the Overview page for someone to preview it and press Publish.");
      if (latest && !latest.posted && whereDay(latest) === t.day) out.warnings.push(`An unpublished draft ("${latest.topic}") is waiting. Making a new post replaces it as the latest draft.`);
      // calendar.yml and publish.yml stand in one line, and GitHub keeps only one waiting there
      const line = (overview.runs || []).filter((r) => /^(calendar|publish)$/.test(r.workflow) && r.status !== "completed" && Date.now() - Date.parse(r.started_at) > 2 * 60e3);
      if (line.length > 1) out.warnings.push("Another post is already waiting in line, and only one can wait: this one would push it out.");
      out.line = line.length === 1 ? "Another post is being made right now, so this one waits in line until that is done." : "";
      if (out.line) out.notes.push(out.line);
    }
    return out;
  }

  function score(m, weights) {
    if (!m) return null;
    const w = Object.keys(weights || {}).length ? weights : { reach: 1, shares: 5, saved: 3, comments: 2, likes: 1 };
    return Object.entries(w).reduce((s, [k, v]) => s + v * (Number(m[k]) || 0), 0);
  }

  function runLabel(r) {
    const wf = { calendar: "Content calendar", publish: "Publish", weekly: "Weekly recap", health: "Health check", rejected: "Rejected Reel video" }[r.workflow] || r.name;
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

  const openSteps = new Set();   // runs whose steps are open, so a redraw keeps them open
  function runRow(r) {
    const l = runLabel(r);
    return `<div class="run" data-run="${r.id}" data-st="${r.status !== "completed" ? "now" : r.conclusion === "success" ? (r.workflow === "health" || r.workflow === "weekly" ? "check" : "good") : r.conclusion === "skipped" || r.conclusion === "cancelled" ? "off" : "bad"}">
      ${l.badge}
      <div><div class="title">${esc(l.wf)}${l.quick ? ' <span class="muted small">no post due</span>' : ""}</div>
      <div class="sub">${esc(fmtDate(r.created_at))} ${tzLabel()} · ${esc(l.how)}${r.status !== "completed" ? ` · ${spell((Date.now() - Date.parse(r.started_at || r.created_at)) / 60e3)}` : l.secs ? ` · ${Math.max(1, Math.round(l.secs / 60))} min` : ""}</div>
      <div class="run-steps"></div></div>
      <div class="row"><button class="btn-quiet" data-steps="${r.id}" aria-expanded="${openSteps.has(String(r.id))}">Steps</button><a class="btn-quiet" href="${esc(r.url)}" target="_blank" rel="noopener">GitHub</a></div>
    </div>`;
  }

  // Every step of a run as a numbered plate: inked when it is done, being inked while it runs, an outline while it waits.
  function passes(jobs) {
    const say = { done: "Done", now: "Working on it", wait: "Waiting", skip: "Skipped", bad: "Failed", off: "Stopped" };
    return jobs.map((j) => `<ol class="passes">${j.steps.filter((x) => !/^(Set up job|Complete job|Post )/.test(x.name)).map((x) => {
      const st = x.status !== "completed" ? (x.status === "in_progress" ? "now" : "wait") : ({ success: "done", failure: "bad", skipped: "skip", cancelled: "off" }[x.conclusion] || "done");
      const sec = x.started_at && x.completed_at && st !== "skip" ? (Date.parse(x.completed_at) - Date.parse(x.started_at)) / 1000 : 0;
      return `<li class="is-${st}"><i aria-hidden="true"></i><b>${esc(x.name)}</b><span>${say[st]}${sec >= 1 ? ` · ${sec < 60 ? Math.round(sec) + " s" : spell(sec / 60)}` : ""}</span></li>`;
    }).join("")}</ol>`).join("");
  }

  async function loadSteps(container, id) {
    const box = container.querySelector(".run-steps");
    if (!box.innerHTML) box.innerHTML = '<span class="spinner"></span>';
    try {
      const { jobs } = await api(`/api/run?id=${id}`);
      if (openSteps.has(String(id))) box.innerHTML = passes(jobs) || '<p class="muted small">No steps yet.</p>';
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

  // Where the day stands, in one line and one sentence.
  function dayNow(o, t, plan, draft) {
    const s = o.schedule, now = localMinutes();
    const names = slotOrder(s).filter((n) => plan[n]);
    const win = (n) => s.slots[n].window.map(hmToMin);
    const made = draft && whereDay(draft) === t.day ? draft.slot : null;
    const left = names.filter((n) => !t.done.has(n));
    const cur = left.find((n) => win(n)[0] <= now && now < win(n)[1]);
    const next = left.find((n) => now < win(n)[0]);
    const posted = `${names.length - left.length} of ${names.length} posted`;
    if (!names.length) return { line: "No slots run today", sub: "The slot plan is switched off for today, so the bot stays quiet." };
    if (made && !o.autoPublish && !t.done.has(made)) return { line: `The ${made} post is ready`, sub: `It waits for your yes. ${posted} so far.` };
    if (cur) return { line: `${cap(cur)} is open now`, sub: `The bot checks every 30 minutes until ${s.slots[cur].window[1]}, ${spell(win(cur)[1] - now)} from now. ${posted} so far.` };
    if (next) return { line: `${cap(next)} opens in ${spell(win(next)[0] - now)}`, sub: `${posted}. Next up at ${s.slots[next].window[0]}: ${planText(plan[next], o.reels, next).replace(/^Bot/, "bot")}.` };
    if (!left.length) return { line: "Today is done", sub: `${posted}. ${cap(names[0])} opens tomorrow at ${s.slots[names[0]].window[0]}.` };
    return { line: "Today's slots have closed", sub: `${posted}, ${left.length} missed.` };
  }

  // The day as a bar: each slot's window on the hours of the day. `win(name)` says how a slot is drawn (a class and,
  // if wanted, a second line); `posts` and `now` add what went out and where the clock is. The words around it say the
  // same, so screen readers skip it.
  function dayTrack(s, win, { posts = [], now = null } = {}) {
    const names = slotOrder(s);
    const from = Math.max(0, Math.floor((Math.min(420, ...names.map((n) => hmToMin(s.slots[n].window[0]))) - 60) / 60) * 60), to = 1440;
    const at = (m) => `${(((Math.max(from, Math.min(to, m)) - from) / (to - from)) * 100).toFixed(2)}%`;
    const hours = [];
    for (let h = Math.ceil(from / 180) * 180; h <= to - 60; h += 180) hours.push(h);
    return `<div class="track" aria-hidden="true">
      <div class="track-line">${now === null ? "" : `<i class="track-past" style="width:${at(now)}"></i>`}
        ${names.map((n) => { const [a, b] = s.slots[n].window.map(hmToMin), w = win(n, a, b); return `<span class="track-win ${w.cls}" style="left:${at(a)};width:calc(${at(b)} - ${at(a)})"><b>${esc(cap(n))}</b>${w.text ? `<small>${esc(w.text)}</small>` : ""}</span>`; }).join("")}
        ${posts.filter((p) => p.at).map((p) => `<span class="track-post" style="left:${at(localMinutes(p.at))}"></span>`).join("")}
        ${now === null ? "" : `<span class="track-now" style="left:${at(now)}" data-from="${from}" data-to="${to}"><b>${localHM(new Date())}</b></span>`}</div>
      <div class="track-hours">${hours.map((h) => `<span ${h === from ? 'class="first" ' : ""}style="left:${at(h)}">${pad(h / 60)}</span>`).join("")}</div>
    </div>`;
  }

  // The last 14 days, slot by slot.
  function fortnight(o) {
    const s = o.schedule, names = slotOrder(s), day0 = localDay(), now = localMinutes();
    const by = {};
    (o.published || []).forEach((p) => { const k = `${whereDay(p)}|${whereSlot(p, s)}`; by[k] = by[k] || p; });
    const first = (o.published || []).map(whereDay).filter(Boolean).sort()[0] || day0;   // nothing was logged before this day, so those slots are not "missed"
    let due = 0, out = 0, blank = false;
    const cols = Array.from({ length: 14 }, (_, i) => addDays(day0, i - 13)).map((day) => {
      const plan = planFor(o.slotPlan, day, s).slots;
      const cells = names.map((n) => {
        const p = by[`${day}|${n}`], on = !!plan[n], over = day < day0 || now >= hmToMin(s.slots[n].window[1]);
        const before = day < first;
        if (!before && (p || (on && over))) { due++; if (p) out++; }
        blank = blank || before;
        const kind = p ? (p.format === "reel" ? "reel" : "still") : before ? "none" : !on ? "off" : over ? "miss" : "next";
        const word = p ? `${cap(p.format || "carousel")}: ${p.topic}` : { none: `No record: the log starts on ${dayLabel(first)}`, off: "Slot off", miss: "Nothing went out", next: "Still to come" }[kind];
        const label = `<b>${esc(`${/^\d/.test(dayLabel(day)) ? `${weekday(day)} ` : ""}${dayLabel(day)}, ${n}`)}</b><br>${esc(word)}`, said = esc(`${dayLabel(day)}, ${n}. ${word}`);
        return p ? `<button class="fn ${kind}" data-key="${esc(folderOf(p))}" data-tip="${esc(label)}" aria-label="${said}"></button>` : `<span class="fn ${kind}" role="img" aria-label="${said}" data-tip="${esc(label)}"></span>`;
      }).join("");
      return `<div class="fn-day${day === day0 ? " today" : ""}">${cells}<span>${esc(weekday(day).slice(0, 1))}<b>${Number(day.slice(8))}</b></span></div>`;
    }).join("");
    return { html: `<div class="fn-grid" style="--rows:${names.length}"><div class="fn-names">${names.map((n) => `<span>${esc(cap(n))}</span>`).join("")}<span></span></div>${cols}</div>`, due, out, blank };
  }

  // ---- the weekly Claude budget (the strip and its coin on the Overview, look/desk.js)
  // What a weekly budget of `usd` means today; the same steps as reels3d.pick_model in the bot. "" = can't tell.
  function budgetState(b, usd) {
    return b.unknown || b.used === null ? "" : b.used < 0.7 * usd ? "room" : b.used < usd - b.held ? "tight" : "spent";
  }
  const budgetLine = (b, state, first) => (b.unknown ? "Budget not read" : { room: first === "sonnet" ? "Sonnet goes first on Reels" : "Opus makes the Reels", tight: "Sonnet makes the Reels", spent: "Spare Reels and carousels" }[state] || "The bot's weekly limit");
  function budgetNote(b, usd, first) {
    if (b.unknown) return "Couldn't read the budget just now; reload to try again.";
    const locked = isAdmin() ? "" : " Admins can change this.";
    if (b.used === null) return `The most the bot may use in any 7 days.${locked}`;
    const then = { room: first === "sonnet" ? "There is room, so Sonnet makes the Reels and Opus steps in if it fails." : "There is room, so Opus makes the Reels.", tight: "It is getting tight, so Sonnet makes the Reels.", spent: "That is all of it, so Reel slots post a spare Reel or a carousel until older use drops out." }[budgetState(b, usd)];
    return `$${b.used.toFixed(2)} used in the last 7 days. ${then}${locked}`;
  }
  // The amounts on the slider that lead to each of the three, or what it would take.
  function budgetStops(b, first) {
    const all = Array.from({ length: Math.floor((b.max - b.min) / b.step) + 1 }, (_, i) => b.min + i * b.step);
    const over = (x) => (Math.floor(x / b.step) + 1) * b.step;
    return [["spent", "Carousels", 0], ["tight", first === "sonnet" ? "Sonnet only" : "Sonnet Reels", over(b.used + b.held)], ["room", first === "sonnet" ? "Sonnet first" : "Opus Reels", over(b.used / 0.7)]].map(([id, name, need]) => {
      const mine = all.filter((v) => budgetState(b, v) === id), from = mine[0], to = mine[mine.length - 1];
      return { id, name, from, to, text: !mine.length ? (need > b.max ? `needs $${need}` : "not this week") : from === to ? `$${from}` : to === b.max ? `from $${from}` : from === b.min ? `up to $${to}` : `$${from} to $${to}` };
    });
  }

  function budgetSection(b, o) {
    const state = budgetState(b, b.usd), first = o.reelModel, off = !isAdmin() || b.unknown;
    const past = (o.published || []).slice().reverse(), reels = past.filter((p) => p.format === "reel"), stills = past.filter((p) => p.format !== "reel");
    const sets = { spent: [stills[0], reels.find((p) => p.spare) || reels[0], stills[1]], tight: reels.slice(0, 3), room: reels.length > 5 ? reels.slice(3, 6) : reels.slice(0, 3) };
    return `<section class="bud ${b.unknown ? "unread" : ""}" id="budget" data-state="${state}" aria-labelledby="bud-title">
      <div class="bud-top">
        <div class="bud-say"><h2 id="bud-title">Weekly Claude budget</h2><p id="budget-note" aria-live="polite">${budgetNote(b, b.usd, first)}</p></div>
        <p class="bud-sum"><output for="budget-range"><span class="eng" data-ink data-t="$${b.usd}">$${b.usd}</span></output> <span class="bud-week">a week</span> <span class="bud-line">${budgetLine(b, state, first)}</span></p>
        <div class="bud-posts">${state ? Object.entries(sets).map(([id, list]) => `<div class="bud-set ${id === state ? "on" : ""}" data-for="${id}">${list.filter(Boolean).map((p) => `<button type="button" class="thumb" data-cover="${esc(folderOf(p))}" data-key="${esc(folderOf(p))}" aria-label="Open the post: ${esc(p.topic)}"></button>`).join("")}</div>`).join("") : ""}</div>
      </div>
      <div class="bud-rig"><canvas aria-hidden="true"></canvas>
        <input type="range" id="budget-range" min="${b.min}" max="${b.max}" step="${b.step}" value="${b.usd}" aria-label="Weekly Claude budget in dollars" aria-describedby="budget-note" ${off ? "disabled" : ""}></div>
      <div class="bud-scale" aria-hidden="true"><span class="edge">$${b.min}</span>${b.used ? `<span class="bud-used" data-usd="${b.used}">$${Math.round(b.used)} used</span>` : ""}<span class="edge">$${b.max}</span></div>
      <div class="bud-foot">
        ${state ? `<div class="bud-stops" role="group" aria-label="What the budget pays for">${budgetStops(b, first).map((s) => `<button type="button" class="bud-stop" ${s.from === undefined ? "disabled" : `data-from="${s.from}" data-to="${s.to}"`} ${s.id === state ? 'aria-current="true"' : ""}><b>${s.name}</b><small>${s.text}</small></button>`).join("")}</div>` : ""}
        <p class="bud-hint">${off ? "" : "Roll the coin. Nothing changes until you save."}</p>
        <span class="row" id="budget-ask" hidden><button class="btn-quiet" id="budget-undo">Undo</button><button class="btn" id="budget-save">Save</button></span></div>
    </section>`;
  }

  function wireBudget(b, first, v) {
    const range = $("#budget-range"), ask = $("#budget-ask"), box = $("#budget"), out = $("#budget output .eng"), save = $("#budget-save"), stops = box.querySelectorAll(".bud-stop:not(:disabled)");
    const dose = window.rxtDose ? window.rxtDose(box, { saved: b.unknown ? null : b.usd, locked: range.disabled, intro: page.classList.contains("enter") }) : null;
    const draw = () => {
      const usd = Number(range.value), changed = usd !== b.usd, state = budgetState(b, usd), line = budgetLine(b, state, first);
      out.textContent = out.dataset.t = `$${usd}`;
      range.setAttribute("aria-valuetext", `$${usd} a week${state ? `: ${line}` : ""}`);
      save.textContent = `Save $${usd}`;
      ask.hidden = !changed;
      box.dataset.state = state;
      $(".bud-line").textContent = line;
      stops.forEach((s) => { if (usd >= Number(s.dataset.from) && usd <= Number(s.dataset.to)) s.setAttribute("aria-current", "true"); else s.removeAttribute("aria-current"); });
      box.querySelectorAll(".bud-set").forEach((s) => s.classList.toggle("on", s.dataset.for === state));
      box.toggleAttribute("data-hold", changed);   // an unsaved choice is not redrawn away
      const note = budgetNote(b, usd, first);
      if ($("#budget-note").textContent !== note) $("#budget-note").textContent = note;
      if (dose) dose.set(usd, { changed, state, line });
    };
    // a word under the strip rolls the coin to the nearest amount that pays for it
    stops.forEach((s) => { s.onclick = () => { if (range.disabled) return; const usd = Number(range.value), a = Number(s.dataset.from), z = Number(s.dataset.to); range.value = usd < a ? a : usd > z ? z : usd; draw(); range.focus({ preventScroll: true }); }; });
    range.oninput = draw;
    $("#budget-undo").onclick = () => { range.value = b.usd; draw(); range.focus({ preventScroll: true }); };
    save.onclick = async () => {
      const usd = Number(range.value);
      save.disabled = range.disabled = true;
      if (dose) dose.saving();
      try {
        await api("/api/claudebudget", { method: "POST", body: { usd } });
        toast(`The weekly Claude budget is now $${usd}`);
        bust();
        ask.hidden = true;
        if (dose) await dose.seal(usd);   // the coin turns over once first, then the page is redrawn
        if (v.live()) refresh();
      } catch (e) { save.disabled = range.disabled = false; if (dose) dose.fail(); oops(e, 6000); }
    };
    $("#budget-go").onclick = () => { box.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" }); range.focus({ preventScroll: true }); };
    draw();
  }

  // A number or a short word in engraved capitals (look/tokens.css: one font for the face, one for its hatched side).
  const engraved = (x) => `<span class="eng" data-ink data-t="${esc(x)}" style="--n:${String(x).length}">${esc(x)}</span>`;   // --n: how many signs, so a long number can be cut smaller

  // "Since 05:20: 1 post went out": what changed while you were away. Kept in this browser only.
  const SEEN_KEY = "rxt-seen";
  function sinceLast(o, live) {
    const box = $("#since");
    if (!box) return;
    let kept = {};
    try { kept = JSON.parse(localStorage.getItem(SEEN_KEY) || "{}") || {}; } catch { /* private mode */ }
    const now = Date.now(), fans = live && live.account ? live.account.followers_count : null;
    if (kept.now && now - kept.now.t > 30 * 60e3) kept.last = kept.now;   // half an hour away counts as a new visit
    kept.now = { t: now, f: fans ?? kept.now?.f ?? null };
    try { localStorage.setItem(SEEN_KEY, JSON.stringify(kept)); } catch { /* private mode */ }
    const last = kept.last;
    if (!last || !last.t) return;
    const out = (o.published || []).filter((p) => p.at && Date.parse(p.at) > last.t).length, more = fans !== null && last.f ? fans - last.f : 0;
    const news = [out && `${plural(out, "post")} went out`, more > 0 && plural(more, "new follower"), o.latest && !o.latest.posted && o.latest.at && Date.parse(o.latest.at) > last.t && "a draft came in"].filter(Boolean);
    const when = localDay(new Date(last.t)) === localDay() ? localHM(new Date(last.t)) : fmtDate(new Date(last.t).toISOString());
    box.textContent = news.length ? `Since ${when}: ${news.join(" and ")}` : `Nothing new since ${when}`;
  }

  // "Your note" (look/note.js draws it): one petal for every post the bot has made, by day, slot and kind.
  // Nothing about how a post did goes in, so it can't read as a score. A post that is in the log can be opened from its petal.
  function notePosts(files, schedule) {
    const out = {};
    (files.published || []).forEach((p) => { out[`${whereDay(p)}|${p.topic}`] = folderOf(p); });
    const made = files.history && files.history.length ? files.history : files.published || [];
    return made.map((p) => ({ day: String(whereDay(p) || ""), slot: whereSlot(p, schedule) || "", reel: p.format === "reel", topic: p.topic || "", hook: p.hook || p.topic || "", key: out[`${whereDay(p)}|${p.topic}`] || "" }))
      .filter((p) => /^\d{4}-\d\d-\d\d$/.test(p.day)).sort((a, b) => a.day.localeCompare(b.day));
  }
  const noteCount = (posts) => (posts.length >= 200 ? "The last 200 posts made" : `${plural(posts.length, "post")} made`);

  // The whole note, with what every part of it means. Walk through it with the slider, or point at a petal.
  function openNote(posts, files, schedule, at = posts.length - 1) {
    const names = slotOrder(schedule), list = postList(files, schedule), n = posts.length, days = n ? Math.max(28, Math.round((Date.parse(posts[n - 1].day) - Date.parse(posts[0].day)) / 864e5) + 1) : 28;
    openModal(`<div class="wn">
      <div class="wn-plate" data-slots="${esc(names.join(","))}"><canvas class="wn-note" aria-hidden="true"></canvas><canvas class="seal" data-seal="${esc(state.me.name || state.me.email || "RXT")}" aria-hidden="true"></canvas></div>
      <div class="wn-say"><h2 id="modal-title">Your note</h2>
        <p>${n ? `One petal for every post made since ${esc(fmtDate(`${posts[0].day}T06:30:00Z`, false))}. ${esc(noteCount(posts))}${n >= 200 ? "." : " so far."}` : "It is still blank. The first post prints the first petal."}</p>
        ${n ? `<div class="wn-read" aria-live="polite"><span class="thumb"></span><div><p class="wn-when"></p><p class="wn-what"></p><button class="btn-quiet" hidden>Open the post</button></div></div>
        <label class="wn-walk"><span>Walk through the posts</span><input type="range" min="0" max="${n - 1}" value="${at}"></label>` : ""}
        <ul class="wn-key"><li><i class="k-reel"></i>A green petal is a Reel</li><li><i class="k-still"></i>A gold petal is a carousel or a photo</li><li><i class="k-extra"></i>A red petal on the rim is an extra post</li>
          <li><i class="k-ring"></i>The rings are the slots: ${esc(names.slice().reverse().join(", then "))} in the middle</li><li><i class="k-day"></i>Once round is ${days} days, with a longer mark on Mondays</li></ul>
        <p class="small muted">It shows what was made and when. It is not a score: reach, likes and followers never change it. Everyone at the desk sees the same petals, and the seal in the middle grows from your name.</p>
      </div></div>`, (el) => {
      const read = el.querySelector(".wn-read"), walk = el.querySelector(".wn-walk input");
      const say = (i) => {
        const p = posts[i];
        if (!p || !read) return;
        const pic = p.key ? mediaFor({ folder: p.key }, files)[0] : "", post = p.key && list.find((x) => folderOf(x) === p.key), b = read.querySelector("button");
        read.querySelector(".thumb").innerHTML = pic ? thumbs.img(pic) : `<i class="fn ${p.reel ? "reel" : "still"}"></i>`;
        thumbs.watch(read);
        read.querySelector(".wn-when").textContent = `${dayLabel(p.day)}, ${names.includes(p.slot) ? p.slot : "extra"}. ${p.reel ? "Reel" : "Carousel or photo"}`;
        read.querySelector(".wn-what").textContent = p.topic;
        b.hidden = !post;
        b.onclick = () => openPost(post, files, { list });
        walk.value = i;
        walk.setAttribute("aria-valuetext", `${dayLabel(p.day)}: ${p.topic}`);
      };
      const art = window.rxtWhole ? window.rxtWhole(el.querySelector(".wn-plate"), posts, at, (i) => say(i)) : null;
      if (walk) walk.oninput = () => { say(Number(walk.value)); if (art) art.pick(Number(walk.value)); };
      say(at);
      window.rxtSeals?.();
    });
  }

  // How many people the last posts reached, for those the bot has measured. The scale starts at nothing.
  function reachBars(files) {
    const m = (files.published || []).map((p) => ({ p, r: metricsFor(p, files, null).measured?.reach })).filter((x) => Number.isFinite(x.r)).slice(-12);
    if (!m.length) return { n: 0, html: '<p class="rc-none">A bar is printed here three days after a post goes out, when the bot measures it.</p>' };
    const top = Math.max(1, ...m.map((x) => x.r)), best = m.findIndex((x) => x.r === top);
    return { n: m.length, html: `<div class="rc" style="--n:${m.length}">${m.map(({ p, r }, i) => `<button type="button" class="rc-bar${i === best ? " best" : ""}" data-key="${esc(folderOf(p))}" style="--h:${(r / top).toFixed(4)};--i:${i}" data-tip="${esc(`<b>${num(r)}</b> reached<br>${esc(dayLabel(whereDay(p)))}: ${esc(p.topic)}`)}" aria-label="${esc(`${num(r)} reached. ${dayLabel(whereDay(p))}: ${p.topic}`)}"><b>${num(r)}</b><i></i></button>`).join("")}</div>
      <p class="rc-ends" aria-hidden="true"><span>${esc(dayLabel(whereDay(m[0].p)))}</span><span>${esc(dayLabel(whereDay(m[m.length - 1].p)))}</span></p>` };
  }

  // ---- Your reach landscape: another look at numbers this page has already loaded; nothing new is asked for, kept or sent.
  // A post stands at the day and the hour it went out, as high as the people it had reached about three days later. A post measured sooner or later than
  // that can't stand beside the others, so it is named and not drawn. look/land.js draws the land; the flat chart and every word are made here.
  const land = { view: "land", id: "" };       // what you were looking at, while the site is open
  const DAYS3 = [2.5, 4], WEEK = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const dayTime = (day) => new Date(`${day}T06:30:00Z`), weekDay = (day) => `${WEEK[local(dayTime(day)).getUTCDay()]} ${fmtDate(dayTime(day), false)}`;
  function landOf(files) {
    const log = new Map((files.published || []).map((p) => [String(p.media_id || folderOf(p)), p])), every = [], now = Date.now();
    const put = (id, at, r, state, p, m) => { const t = Date.parse(at); if (!t || t > now) return; const d = new Date(t);
      every.push({ id, at: t, day: localDay(d), min: localMinutes(d), r, state, hand: !p, key: p ? folderOf(p) : "", what: cap((p || m).format || "post"), age: m ? m.age_days : 0,
        topic: ((p && p.topic) || (m && m.topic) || String((m && m.caption) || "").split("\n").map((x) => x.trim()).find((x) => x && x[0] !== "#") || "A post without words").slice(0, 110),
        link: m && /^https:\/\/(www\.)?instagram\.com\//.test(m.permalink || "") ? m.permalink : "" }); };
    Object.values(files.insights || {}).forEach((m) => { const r = m.metrics ? m.metrics.reach : null, known = Number.isFinite(r); put(String(m.media_id), m.posted_at, known ? r : null, !known ? "none" : m.age_days >= DAYS3[0] && m.age_days < DAYS3[1] ? "in" : "late", log.get(String(m.media_id)), m); });
    log.forEach((p, id) => { if (!(files.insights || {})[id]) put(id, p.at, null, now - Date.parse(p.at) < 4.5 * 864e5 ? "wait" : "none", p); });
    every.sort((a, b) => a.at - b.at);
    const fair = every.filter((p) => p.state === "in"), from = (fair[0] || every.find((p) => p.state === "wait") || { day: localDay() }).day, posts = every.filter((p) => p.day >= from), days = [];
    for (let t = dayTime(from).getTime(), end = localDay(); days.length < 800; t += 864e5) { const day = new Date(t).toISOString().slice(0, 10); if (day > end) break; days.push(day); }
    posts.forEach((p, i) => { p.i = i; p.d = days.indexOf(p.day); });
    const max = Math.max(1, ...fair.map((p) => p.r)); let step = 1; for (let k = 1; max / step > 4; k *= 10) for (const x of [1, 2, 5]) if (max / step > 4) step = x * k;
    return { days, posts, max, step, fair: fair.length, early: every.length - posts.length };
  }
  const landSays = { in: (p) => `${num(p.r)} people in 3 days`, wait: () => "not measured yet", late: (p) => `${num(p.r)} people, but measured after ${Math.round(p.age)} days`, none: () => "no number came back" };
  const landWho = (p) => (p.hand ? "posted by hand" : "posted by the bot"), landWhen = (p) => `${weekDay(p.day)}, ${localHM(new Date(p.at))}`;
  function landCard(p, day) {
    if (!p) return `<p class="lc-n lc-word">No post</p><p class="lc-t">Nothing went out on this day, so its ridge is flat.</p><p class="lc-w">${esc(weekDay(day))}</p>`;
    const due = () => weekDay(localDay(new Date(p.at + 3 * 864e5)));
    return `${p.state === "in" ? `<p class="lc-n">${engraved(num(p.r))} <span>people<br>in 3 days</span></p>` : `<p class="lc-n lc-word">${p.state === "wait" ? "Not measured yet" : p.state === "late" ? "Measured late" : "No number"}</p>`}
      <p class="lc-t">${esc(p.topic)}</p>
      ${p.state === "in" ? "" : `<p class="lc-m">${p.state === "wait" ? `Its number comes about 3 days after it went out, around ${esc(due())}.` : p.state === "late" ? `It had reached ${num(p.r)} people after ${Math.round(p.age)} days, so it can't stand beside the others.` : "The bot could not measure this one."}</p>`}
      <p class="lc-w">${esc(landWhen(p))}<br>${esc(p.what)}, ${landWho(p)}</p>
      ${p.key ? '<button type="button" class="btn-quiet lc-open">Open the post</button>' : p.link ? `<a class="btn-quiet lc-open" href="${esc(p.link)}" target="_blank" rel="noopener noreferrer">See it on Instagram</a>` : ""}`;
  }
  function showLand(el, d, open) {
    if (!el) return;
    const card = el.querySelector(".land-card"), flat = el.querySelector(".land-flat"), { posts, days, max, step } = d;
    const ticks = Array.from({ length: Math.floor(max / step) + 1 }, (_, i) => i * step);
    el.classList.toggle("bare", !d.fair);
    el.querySelector(".land-key").innerHTML = [posts.some((p) => p.hand) && '<span><i class="lk hand"></i>Posted by hand, not by the bot</span>', posts.some((p) => p.state !== "in") && '<span><i class="lk wait"></i>No 3-day number yet</span>',
      d.early && `<span>${plural(d.early, "older post")} ${d.early === 1 ? "was" : "were"} measured later than 3 days, so ${d.early === 1 ? "it is" : "they are"} left out.</span>`].filter(Boolean).join("");
    flat.innerHTML = `<div class="lf-scale" aria-hidden="true"><em>people</em>${ticks.map((v) => `<span style="--v:${(v / max).toFixed(4)}">${num(v)}</span>`).join("")}</div>
      <ol class="lf-days" aria-label="People reached in 3 days, post by post. The arrow keys move from post to post.">${days.map((day, i) => `<li><span class="lf-day">${WEEK[local(dayTime(day)).getUTCDay()]} <b>${Number(day.slice(8))}</b></span><div class="lf-bars">${posts.filter((p) => p.d === i).map((p) => `<button type="button" class="lf-bar${p.hand ? " hand" : ""}${p.state === "in" ? "" : " no"}" data-i="${p.i}" tabindex="-1" style="--h:${p.state === "in" ? (p.r / max).toFixed(4) : 0}" aria-label="${esc(`${cap(landSays[p.state](p))}. ${landWhen(p)}. ${p.topic}. ${cap(landWho(p))}`)}"><i></i></button>`).join("")}</div></li>`).join("")}</ol>`;
    card.innerHTML = `<div class="lc-say"></div>${d.fair && posts.length > 1 ? '<div class="lc-go"><button type="button" data-step="-1" aria-label="Earlier post"></button><button type="button" data-step="1" aria-label="Later post"></button></div>' : ""}`;
    const rail = flat.querySelector(".lf-days"), bars = [...flat.querySelectorAll(".lf-bar")], say = card.querySelector(".lc-say"), steps = [...card.querySelectorAll("[data-step]")];
    const pick = (i, { day = null, from = "" } = {}) => {
      const p = i === null ? null : posts[i]; el._land.at = p ? p.i : null; el._land.day = p ? p.d : days.indexOf(day); land.id = p ? p.id : "";
      bars.forEach((b, k) => { b.tabIndex = k === i ? 0 : -1; if (k === i) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); });
      const of = String(p ? `${p.id}|${p.state}|${p.r}` : day), now = el._land.at, on = el._land.day;
      if (say._of !== of) {
        say._of = of; say.setAttribute("aria-live", from === "step" || from === "land" ? "polite" : "off"); say.innerHTML = landCard(p, day);      // the bars say their own words to a screen reader
        const o = say.querySelector("button.lc-open"); if (o) o.onclick = () => open(p.key);
        if (from && window.rxtRoll && say.querySelector(".eng")) window.rxtRoll(say.querySelector(".eng"), true);
      }
      steps.forEach((b) => { const s = Number(b.dataset.step), to = now === null ? (s < 0 ? posts.filter((x) => x.d < on).pop() : posts.find((x) => x.d > on)) : posts[now + s]; b.setAttribute("aria-disabled", !to); b.onclick = () => to && pick(to.i, { from: "step" }); });
      if (from !== "flat" && i !== null && el.dataset.view === "flat") { const b = bars[i], x = b.getBoundingClientRect(), r = rail.getBoundingClientRect(); if (x.left < r.left + 8 || x.right > r.right - 8) rail.scrollLeft += x.left - r.left - r.width / 2; }
      if (from !== "land" && el._draw) el._draw.picked(from);
    };
    el._land = { ...d, ticks, names: ticks.map(num), pick, at: null, day: -1 };
    bars.forEach((b, i) => { b.onclick = () => pick(i, { from: "flat" }); });
    rail.onclick = (e) => {                        // a bar is narrower than a finger: the nearest one to the tap is meant
      if (e.target.closest(".lf-bar")) return; let best = null, near = 30;
      bars.forEach((b, i) => { const r = b.getBoundingClientRect(), x = Math.abs(e.clientX - (r.left + r.right) / 2); if (x < near) { near = x; best = i; } }); if (best !== null) pick(best, { from: "flat" });
    };
    rail.onkeydown = (e) => { const to = { ArrowLeft: el._land.at - 1, ArrowRight: el._land.at + 1, Home: 0, End: posts.length - 1 }[e.key]; if (to === undefined || !bars[to]) return; e.preventDefault(); pick(to, { from: "flat" }); bars[to].focus(); };
    el.querySelectorAll(".land-seg button").forEach((b) => { b.onclick = () => { if (el.dataset.view !== b.dataset.v) el._view(b.dataset.v); }; });
    el._view = (v) => { land.view = el.dataset.view = v; el.querySelectorAll(".land-seg button").forEach((b) => { const on = b.dataset.v === v; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); }); if (v === "flat") { rail.scrollLeft = rail.scrollWidth; if (el._land.at !== null) pick(el._land.at, { from: "view" }); } if (el._draw) el._draw.view(v); };
    if (d.fair) {
      const newest = posts.filter((p) => p.state === "in").pop().d, was = posts.find((p) => p.id === land.id);      // to begin with: the tallest of the last few days that have their number
      pick((was || posts.filter((p) => p.state === "in" && p.d > newest - 5).reduce((a, b) => (b.r > a.r ? b : a))).i); if (el.dataset.view === "flat") rail.scrollLeft = rail.scrollWidth;
    } else {
      const w = posts.find((p) => p.state === "wait");
      say.innerHTML = `<p class="lc-n lc-word">The land is still flat</p><p class="lc-t">${w ? `The first peak rises around ${esc(weekDay(localDay(new Date(w.at + 3 * 864e5))))}, three days after “${esc(w.topic)}” went out.` : "A peak rises three days after a post goes out, when the bot counts the people it reached."}</p>${w || !canPost() ? "" : '<a class="btn" href="#/new">Make a new post</a>'}`;
    }
    if (el._draw) el._draw.data();
  }

  // A switch shows at once that it is being set. It only turns over when the server has said yes and the page is drawn again.
  const asking = (b, on = true) => { b.toggleAttribute("data-asking", on); if (on) b.setAttribute("aria-busy", "true"); else b.removeAttribute("aria-busy"); };
  const fans = (n) => { const el = $("#followers"); if (el) { el.style.setProperty("--n", num(n).length); el.textContent = el.dataset.t = num(n); } };

  pages.overview = async function (v) {
    const o = await cached("/api/overview", 20), had = await peek("/api/posts"), live0 = await peek("/api/live");
    setOffset(o.schedule.utc_offset);
    const t = today(o);
    const s = o.schedule;
    const now = localMinutes();
    const draft = o.latest && !o.latest.posted ? o.latest : null;
    const busy = activeRun(o.runs);
    const lastPost = (o.published || []).slice(-1)[0];
    const failed = (o.runs || []).filter((r) => r.status === "completed" && r.conclusion === "failure" && Date.now() - Date.parse(r.created_at) < 2 * 86400e3);

    const plan = planFor(o.slotPlan, t.day, s);
    // Every slot is a coupon: what it is, where it stands (st), and the times the rosette and the day's line need.
    const cells = slotOrder(s).map((name) => {
      const w = s.slots[name], [a, b] = w.window.map(hmToMin), p = t.posts.find((x) => whereSlot(x, s) === name);
      const made = !p && draft && draft.slot === name && whereDay(draft) === t.day;
      const ours = !p && !made && now < b && queuedFor(o, name);
      const st = p ? "done" : made ? "made" : !plan.slots[name] ? "off" : now >= b ? "gone" : now >= a ? "open" : "later";
      return { name, w, a, b, p, made, ours, st, at: p && p.at ? localMinutes(p.at) : null };
    });
    const WORD = { done: "good", made: "warn", open: "info", gone: "bad", later: "", off: "" };
    const says = (c) => ({ done: `Posted ${c.p && c.p.at ? localHM(c.p.at) : ""}`, made: o.autoPublish ? "Made, not posted" : "Ready, needs a yes", open: "Open now", gone: "Missed", later: "Later", off: "Off today" }[c.st]);
    const coupons = cells.map((c) => {
      const x = c.p || (c.made ? draft : null), pic = x ? folderOf(x) : "";
      return `<article class="coupon" data-st="${c.st}" data-slot="${esc(c.name)}" data-a="${c.a}" data-b="${c.b}" ${c.at === null ? "" : `data-at="${c.at}"`}>
        <div class="cp-main"><h3>${esc(cap(c.name))}</h3><p class="cp-when">${esc(c.w.window[0])} to ${esc(c.w.window[1])}</p>
          <span class="badge ${WORD[c.st]}" data-say>${esc(says(c))}</span>
          <p class="cp-what">${x ? esc(x.topic) : c.st === "off" ? "Not in the slot plan" : c.ours ? `<a href="#/queue">${esc(c.ours.topic || "Our own upload")}</a>` : esc(planText(plan.slots[c.name], o.reels, c.name))}</p>
          ${x ? `<p class="cp-kind">${esc([cap(x.format || "carousel"), x.content_type || x.angle].filter(Boolean).join(", "))}</p>` : c.ours ? `<p class="cp-kind">Ours, ${esc(kindLabel(c.ours).toLowerCase())} from the queue</p>` : ""}</div>
        <div class="cp-art">${pic ? `<button class="thumb cp-pic ${c.made ? "proof" : ""}" data-cover="${esc(pic)}" data-key="${esc(pic)}" aria-label="Open the ${esc(c.name)} post"></button>` : `<span class="cp-blank" aria-hidden="true"><i class="fn ${plan.slots[c.name] && plan.slots[c.name].format === "carousel" ? "still" : "reel"}"></i></span>`}
          ${c.p && c.p.at ? `<i class="cp-mark" aria-hidden="true"><b>${localHM(c.p.at)}</b>Posted</i>` : ""}</div>
      </article>`;
    }).join("");
    const extras = t.posts.filter((x) => !(s.slots || {})[whereSlot(x, s)]);
    const ai = o.aiLabel || { on: true, unknown: true };
    const xp = o.crosspost || { facebook: false, youtube: false };
    const xpOn = [xp.facebook && "Facebook", xp.youtube && "YouTube Shorts"].filter(Boolean);
    const xpText = xp.unknown ? "Couldn't read these switches just now; reload to try again"
      : xpOn.length ? `Each Reel also goes to ${xpOn.join(" and ")} after Instagram` : "Reels go to Instagram only";
    const locked = isAdmin() ? "" : " Admins can change this.";
    const bud = o.claudeBudget;
    const day = dayNow(o, t, plan.slots, draft), two = fortnight(o);
    const n = t.posts.length, of = Math.min(s.max_per_day || 3, Object.keys(plan.slots).length), face = draft || lastPost;
    const headline = !n && !of ? "No posts are planned today" : `${engraved(n)} <span>${n > of ? "posts are" : `of ${of} ${of === 1 ? "post" : "posts"} ${n === 1 ? "is" : "are"}`}<br>out today</span>`;
    const allOut = Object.keys(plan.slots).length > 0 && Object.keys(plan.slots).every((x) => t.done.has(x));   // every slot of today has really posted
    const set = (id, name, says, control, kind) => `<div class="set set--${kind}"><div class="set-say"><h3 id="${id}-name">${name}</h3><p>${says}</p></div>${control}</div>`;
    const pickOf = (id, label, list, on, locked) => `<div class="seg" id="${id}" role="radiogroup" aria-label="${label}">${list.map(([k, l, more]) => `<button data-v="${k}" role="radio" aria-checked="${on === k}" class="${on === k ? "on" : ""}" ${locked ? "disabled" : ""}>${l}${more ? ` <small>${more}</small>` : ""}</button>`).join("")}</div>`;

    v.show(`
      <div class="today">
      <section class="td-lead" id="day" aria-label="Today">
        <div class="td-say">
          ${o.alerts && o.alerts.length ? `<div class="notice bad"><strong>${o.alerts.length} open alert${o.alerts.length > 1 ? "s" : ""} from the bot</strong>
            <span>${o.alerts.slice(0, 3).map((a) => `${esc(alertName(a.title))}<span class="muted"> (${esc(ago(a.updated_at))})</span>`).join(", ")}. <a href="#/alerts">See alerts</a></span></div>`
          : failed.length ? `<div class="notice bad"><strong>${failed.length} run${failed.length > 1 ? "s" : ""} failed in the last 2 days</strong><span><a href="#/runs">See Runs</a> for details.</span></div>` : ""}
          ${o.rejectedReels ? `<div class="notice"><strong>${plural(o.rejectedReels, "rejected Reel")} to look at</strong><span>Finished, but not posted. <a href="#/posts">Watch on Posts</a> and publish by hand if you like ${o.rejectedReels > 1 ? "one" : "it"}.</span></div>` : ""}
          <p class="td-date"><b>${esc(new Date(`${t.day}T06:30:00Z`).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" }))}</b> <span id="since"></span></p>
          <h1 class="td-h1${!n && !of ? " plain" : ""}">${headline}</h1>
          <p class="td-now"><strong id="day-line">${esc(day.line)}</strong> <span id="day-sub">${esc(day.sub)}</span></p>
          ${draft ? `<div class="ticket ask" id="draft"><button class="thumb tk-pic" data-cover="${esc(folderOf(draft))}" data-key="${esc(folderOf(draft))}" aria-label="Preview the draft"></button>
            <div class="tk-say"><p class="ask-kind">Waiting for your yes</p><h2>${esc(draft.topic)}</h2>
            <p class="ask-meta">${esc(cap(draft.format || "carousel"))}, ${esc(draft.content_type || "")}, made for ${esc(draft.slot || "today")} ${esc(dayLabel(draft.local_day || draft.day).toLowerCase())}</p></div>
            <div class="row"><button class="btn" id="draft-view">Preview${canPost() ? " and publish" : ""}</button>${canPost() ? '<button class="btn-quiet" id="draft-posted" title="You put it on Instagram yourself: the bot will not post it">Mark as posted</button>' : ""}</div></div>`
          : `<div class="ticket ${lastPost ? "" : "ticket--blank"}">${lastPost ? `<button class="thumb tk-pic" data-cover="${esc(folderOf(lastPost))}" data-key="${esc(folderOf(lastPost))}" aria-label="Open the last post"></button>` : '<span class="tk-pic" aria-hidden="true"><i class="fn reel"></i></span>'}
            <div class="tk-say"><p class="ask-kind">${lastPost ? `Last post, ${esc(ago(lastPost.at))}` : "A blank sheet"}</p><h2>${lastPost ? esc(lastPost.topic) : "The first post prints the first petal"}</h2></div>
            ${canPost() ? '<div class="row td-go"><a class="btn" href="#/new">Make a new post</a></div>' : ""}</div>`}
        </div>
        <div class="plate" id="note" data-slots="${esc(slotOrder(s).join(","))}">
          <div class="nt" aria-hidden="true"></div><i class="nt-cut" aria-hidden="true"></i>
          <div class="rose" id="rose" data-slots="${esc(JSON.stringify(cells.map((c) => ({ name: c.name, st: c.st, a: c.a, b: c.b, at: c.at, say: says(c) }))))}">
            <canvas aria-hidden="true"></canvas>
            ${face ? `<button class="thumb oval ${draft ? "proof" : ""}" ${draft ? 'id="draft-thumb"' : `data-key="${esc(folderOf(face))}"`} data-cover="${esc(folderOf(face))}" aria-label="${draft ? "Preview the draft" : "Open the last post"}: ${esc(face.topic)}"></button>` : ""}
            ${allOut ? `<span class="gold-seal" data-day="${t.day}" aria-hidden="true"><b>${n}</b><small>out today</small></span>` : ""}
          </div>
          <button type="button" class="nt-tag" id="note-open"><small>Your note</small><b id="note-count">One petal per post</b><span>See the whole note</span></button>
        </div>
      </section>
      <section class="td-strip" aria-label="Today's calendar">
        <div class="td-line"><span class="td-pull" aria-hidden="true">Pull the line back through the day</span>${dayTrack(s, (name, a, b) => ({ cls: cells.find((c) => c.name === name).st }), { posts: t.posts, now })}
          <input type="range" class="sr-only" id="day-pull" min="0" max="1439" step="15" value="${now}" aria-label="Look back through today" aria-valuetext="${localHM(new Date())}"></div>
        <div class="coupons" style="--n:${cells.length || 1}">${coupons}</div>
        <div class="td-under"><p>${extras.length ? `Plus ${plural(extras.length, "extra post")} made with "Post anyway".` : `Times are in ${tzLabel()}. ${esc(o.brand || "RXT")}${o.handle ? `, ${esc(o.handle)}` : ""}.`}</p><a class="btn-quiet" href="#/slots">${canPost() ? "Change slots" : "See the slot plan"}</a></div>
      </section>
      <section class="land" id="land" data-view="${land.view}" aria-labelledby="land-h">
        <div class="land-say"><h2 id="land-h">Your reach landscape</h2><p>Each ridge is a day. Each peak is a post, as high as the people it reached in 3 days.</p></div>
        <div class="seg land-seg" role="group" aria-label="How to show your reach">${[["land", "Landscape"], ["flat", "Flat chart"]].map(([k, l]) => `<button type="button" data-v="${k}" class="${land.view === k ? "on" : ""}" aria-pressed="${land.view === k}">${l}</button>`).join("")}</div>
        <div class="land-view"><div class="land-draw" aria-hidden="true"></div><div class="land-flat"></div></div>
        <div class="land-card"></div>
        <p class="land-key"></p>
      </section>
      <dl class="td-facts">
        <div class="td-last"><dt>Last post</dt><dd><b>${lastPost ? esc(ago(lastPost.at)) : "None yet"}</b> <span>${lastPost ? esc(lastPost.topic) : ""}</span></dd></div>
        <div class="td-bot${busy ? " busy" : ""}"><dt>The bot right now</dt><dd><b>${busy ? esc(runLabel(busy).wf) : "Idle"}</b> <span>${busy ? `<a href="#/runs">started ${esc(ago(busy.created_at))}</a>` : "checks every 30 min in each window"}</span></dd></div>
        <div id="followers-tile" ${o.liveEnabled ? "" : "hidden"}><dt>Followers</dt><dd><b id="followers" class="eng" data-ink style="--n:${live0 && live0.account ? num(live0.account.followers_count).length : 1}" data-t="${live0 && live0.account ? num(live0.account.followers_count) : "–"}">${live0 && live0.account ? num(live0.account.followers_count) : "–"}</b> <span>live from Instagram</span></dd></div>
        <div class="td-reach" id="reach"><dt>Reach</dt><dd></dd></div>
      </dl>

      <section class="latest" id="latest" aria-labelledby="latest-h"><div class="sec-head"><h2 id="latest-h">Latest posts</h2><a class="btn-quiet" href="#/posts">All posts</a></div>
        <div class="post-grid compact" id="latest-posts"><div class="empty"><span class="spinner"></span></div></div></section>

      <section class="fort" id="fortnight" aria-labelledby="fort-h">
        <div class="fort-say"><h2 id="fort-h">${two.due ? `${engraved(two.out)} <span>of ${two.due} slots went out in the last 14 days</span>` : "<span>The last 14 days</span>"}</h2>
          <div class="fort-look" id="fort-look" aria-hidden="true"><span class="thumb"></span><p></p></div></div>
        <div class="fort-sheet">${two.html}
          <p class="keys"><span><i class="fn reel"></i>Reel</span><span><i class="fn still"></i>Carousel or photo</span><span><i class="fn miss"></i>Missed</span><span><i class="fn next"></i>Still to come</span><span><i class="fn off"></i>Slot off</span>${two.blank ? '<span><i class="fn none"></i>No record</span>' : ""}</p></div></section>

      ${bud ? budgetSection(bud, o) : ""}

      <section class="desk-set" id="settings" aria-labelledby="set-h"><div class="sec-head"><h2 id="set-h">How the desk runs</h2><p class="muted">${isAdmin() ? "A change here counts from the next post." : "Admins can change these."}</p></div>
        <div class="set-list">
          ${set("mode", "Publishing", o.autoPublish ? "Posts go to Instagram by themselves." : "Each post waits here for a preview and Publish.",
            pickOf("mode", "Publishing mode", [["auto", "Auto-publish"], ["manual", "Manual approval"]], o.autoPublish ? "auto" : "manual", !isAdmin()), "gate")}
          ${set("xpost", "Also post Reels to", `${xpText}.`, `<div class="seg marks" id="xpost" role="group" aria-label="Also post Reels to">
              ${[["facebook", "Facebook"], ["youtube", "YouTube Shorts"]].map(([k, l]) => `<button data-v="${k}" aria-pressed="${!!xp[k]}" class="${xp[k] ? "on" : ""}" ${isAdmin() && !xp.unknown ? "" : "disabled"}><span>${l}</span></button>`).join("")}</div>`, "marks")}
          ${set("reel-model", "Reel model", o.reelModel === "sonnet" ? "Sonnet first, Opus if it fails: lighter on your Claude usage." : "Opus first, Sonnet if it fails: best quality.",
            pickOf("reel-model", "Reel model", [["opus", "Opus"], ["sonnet", "Sonnet"]], o.reelModel, !isAdmin()), "coin")}
          ${set("reel-length", "Reel length", `${o.reelLength === "short" ? "New Reels are 15 seconds." : "New Reels are 24 seconds."} "Who wins?" keeps its own length.`,
            pickOf("reel-length", "Reel length", [["short", "Short", "15 s"], ["long", "Long", "24 s"]], o.reelLength, !isAdmin()), "tape")}
          ${set("ai-label", "AI label", `${ai.unknown ? "Couldn't read this switch just now; reload to try again" : ai.on ? "Reels with the AI voice carry Meta's AI label on Instagram and Facebook" : "New Reels go out without Meta's AI label"}.`,
            pickOf("ai-label", "AI label", [["true", "On"], ["false", "Off"]], ai.unknown ? "" : String(!!ai.on), !isAdmin() || ai.unknown), "tag")}
          ${bud ? set("bud-now", "Weekly Claude budget", "The most the bot may use in any 7 days.", `<div class="set-now"><b>${bud.unknown ? "–" : `$${bud.usd}`}</b><button class="btn-quiet" id="budget-go">${isAdmin() ? "Change" : "See it"}</button></div>`, "plain") : ""}
          ${o.spareReels && o.spareReels.of ? set("spare", "Spare Reels", "Posted when a slot's own Reel can't be made. One is made at night while Claude has room.", `<div class="set-now spares"><i aria-hidden="true">${Array.from({ length: Math.min(8, o.spareReels.of) }, (_, i) => `<u class="${i < o.spareReels.ready ? "in" : ""}"></u>`).join("")}</i><b>${o.spareReels.ready} of ${o.spareReels.of} ready</b></div>`, "plain") : ""}
          ${set("style-now", "Reel style", o.reelStyle && o.reelStyle.rotate ? "Each Reel takes the next style in turn." : `The default look for new Reels${o.reelStyle ? ` (${o.reelStyle.engine === "web3d" ? "web 3D" : "Blender"})` : ""}.`,
            `<div class="set-now"><b>${o.reelStyle ? (o.reelStyle.rotate ? "Rotating" : esc(o.reelStyle.name)) : "–"}</b><a class="btn-quiet" href="#/styles">${canPost() ? "Change" : "See styles"}</a></div>`, "plain")}
        </div></section>

      <section class="log" id="runs-now" aria-labelledby="log-h"><div class="sec-head"><h2 id="log-h">Recent runs</h2><a class="btn-quiet" href="#/runs">All runs</a></div>
        <div id="recent-runs">${(o.runs || []).filter((r) => !runLabel(r).quick).slice(0, 5).map(runRow).join("") || '<p class="empty">No runs yet.</p>'}</div></section>
      </div>`);

    sinceLast(o, live0);
    wireRuns($("#recent-runs"));
    document.querySelectorAll("#mode button").forEach((b) => {
      b.onclick = async () => {
        const enable = b.dataset.v === "auto";
        if (!isAdmin() || enable === o.autoPublish) return;
        const ok = await confirmBox(enable
          ? { title: "Switch to auto-publish?", body: "<p>The bot will publish each new post to Instagram as soon as it is made, up to 3 a day.</p>" + (draft ? "<p class=\"muted small\">The draft waiting now is not published by this; publish it from the Overview if you want it out.</p>" : ""), ok: "Switch to auto-publish" }
          : { title: "Switch to manual approval?", body: "<p>The bot keeps making posts on schedule, but each one waits on this Overview page. Someone previews it and presses <b>Publish</b> to send it to Instagram.</p><div class=\"callout warn\"><strong>Approve each draft before the next slot</strong>Only the newest draft can be published: when the next slot makes a new post, an unapproved draft is replaced.</div><p class=\"muted small\">This sets the AUTO_PUBLISH repository variable to false.</p>", ok: "Switch to manual approval" });
        if (!ok) return;
        asking(b);
        try {
          await api("/api/autopublish", { method: "POST", body: { enabled: enable } });
          toast(enable ? "Auto-publish is on" : "Manual approval is on");
          bust();
          refresh();
        } catch (e) { asking(b, false); oops(e, 6000); }
      };
    });
    document.querySelectorAll("#reel-model button").forEach((b) => {
      b.onclick = async () => {
        if (!isAdmin() || b.dataset.v === o.reelModel) return;
        asking(b);
        try {
          await api("/api/reelmodel", { method: "POST", body: { model: b.dataset.v } });
          toast(`Reels now use ${b.dataset.v === "opus" ? "Opus" : "Sonnet"} first`);
          bust();
          refresh();
        } catch (e) { asking(b, false); oops(e, 6000); }
      };
    });
    document.querySelectorAll("#reel-length button").forEach((b) => {
      b.onclick = async () => {
        if (!isAdmin() || b.dataset.v === o.reelLength) return;
        asking(b);
        try {
          await api("/api/reellength", { method: "POST", body: { length: b.dataset.v } });
          toast(`New Reels are now ${b.dataset.v === "short" ? "15" : "24"} seconds`);
          bust();
          refresh();
        } catch (e) { asking(b, false); oops(e, 6000); }
      };
    });
    if (bud) wireBudget(bud, o.reelModel, v);
    document.querySelectorAll("#ai-label button").forEach((b) => {
      b.onclick = async () => {
        const enable = b.dataset.v === "true";
        if (!isAdmin() || ai.unknown || enable === ai.on) return;
        asking(b);
        try {
          await api("/api/ailabel", { method: "POST", body: { enabled: enable } });
          toast(enable ? "New Reels carry the AI label" : "AI label is off for new Reels");
          bust();
          refresh();
        } catch (e) { asking(b, false); oops(e, 6000); }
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
        asking(b);
        try {
          await api("/api/crosspost", { method: "POST", body: { network: k, enabled: enable } });
          toast(enable ? `Reels now also go to ${name}` : `Reels no longer go to ${name}`);
          bust();
          refresh();
        } catch (e) { asking(b, false); oops(e, 6000); }
      };
    });
    // pictures, latest posts and followers: at once when they are here already, otherwise as they arrive
    const pictures = (files) => {
      if (!v.live() || !$("#latest-posts")) return;
      const list = postList(files, o.schedule), few = list.slice(0, 6), made = notePosts(files, o.schedule), reach = reachBars(files);
      $("#note")._posts = made;
      $("#note")._open = (at) => openNote(made, files, o.schedule, at);
      $("#note-open").onclick = () => openNote(made, files, o.schedule);
      $("#note-count").textContent = made.length ? noteCount(made) : "No posts yet";
      showLand($("#land"), landOf(files), (key) => { const p = list.find((x) => folderOf(x) === key); if (p) openPost(p, files, { list }); });
      $("#reach").innerHTML = `<dt>${reach.n > 1 ? `Reach of the last ${reach.n} measured posts` : "Reach"}</dt><dd>${reach.html}</dd>`;
      page.querySelectorAll("[data-cover]").forEach((b) => {
        b.innerHTML = thumbs.img(mediaFor({ folder: b.dataset.cover }, files)[0]);
        b.removeAttribute("data-cover");
      });
      page.querySelectorAll(".fn[data-key]").forEach((b) => { b.dataset.pic = mediaFor({ folder: b.dataset.key }, files)[0] || ""; });
      page.querySelectorAll("[data-key]:not(.post-card)").forEach((b) => {
        const mine = draft && b.dataset.key === folderOf(draft), p = list.find((x) => folderOf(x) === b.dataset.key);
        b.onclick = () => (mine ? openPost({ ...draft, draft: true }, files, { onPublish: canPost() ? () => publishDraft(o, draft) : null }) : p && openPost(p, files, { list }));
      });
      if (draft) {
        $("#draft-thumb").onclick = $("#draft-view").onclick = () => openPost({ ...draft, draft: true }, files, { onPublish: canPost() ? () => publishDraft(o, draft) : null });
      }
      $("#latest-posts").innerHTML = few.map((x) => postCard(x, files, state.cache["/api/live"]?.data, false, true)).join("") || '<p class="empty">No posts yet.</p>';
      wirePostCards($("#latest-posts"), list, files);
      thumbs.watch(page);
      window.rxtDress?.();
    };
    if (draft) {
      $("#draft-thumb").onclick = $("#draft-view").onclick = $("#draft .tk-pic").onclick = () => toast("One moment: the preview is still loading");
      if ($("#draft-posted")) $("#draft-posted").onclick = () => markDraftPosted(draft);
    }
    if (had) pictures(had);
    cached("/api/posts", 30).then((files) => { if (files !== had) pictures(files); }).catch((e) => {
      if (!v.live() || had) return;
      $("#latest-posts").innerHTML = `<p class="error small">${esc(e.message)}</p>`;
      if (draft) $("#draft-thumb").onclick = $("#draft-view").onclick = $("#draft .tk-pic").onclick = () => openPost({ ...draft, draft: true }, { folders: {}, rawBase: "" }, { onPublish: canPost() ? () => publishDraft(o, draft) : null });
    });
    if (o.liveEnabled) cached("/api/live", 300).then((l) => { if (l.account && v.live() && $("#followers")) { fans(l.account.followers_count); sinceLast(o, l); } }).catch(() => {});
    // The clock on the day's bar moves by itself; the page asks for news only while the bot is working.
    every(30000, () => {
      const n = $(".track-now");
      if (n && !page.querySelector(".td-line[data-hold]")) {
        const m = localMinutes(), a = Number(n.dataset.from), b = Number(n.dataset.to), at = `${((Math.max(a, m) - a) / (b - a)) * 100}%`;
        n.style.left = $(".track-past").style.width = at;
        n.firstElementChild.textContent = localHM(new Date());
        const d = dayNow(o, today(o), plan.slots, draft);
        $("#day-line").textContent = d.line;
        $("#day-sub").textContent = d.sub;
      }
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
    const asked = confirmBox({ title: "Publish this post?", body, ok: "Publish to Instagram", hands: true });
    // The bot refuses a publish over today's limit unless "Post anyway" is ticked, so ask for the tick first.
    if (needsForce) $('#modal [data-act="yes"]').disabled = true;
    const ok = await asked;
    if (!ok) return;
    const force = needsForce ? !!publishDraft.force : false;
    try {
      // the folder pins the publish to this exact draft: the bot refuses any other one
      const res = await api("/api/publish", { method: "POST", body: { force, folder: draft.folder || "" } });
      window.rxtMeet?.(); toast("Publishing started. It takes a few minutes.");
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
    } catch (e) { oops(e, 6000); }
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
      v.show(`<div class="page-head"><div><h1>Make a new post</h1></div></div><div class="callout">Your role is <b>viewer</b>, so you can see everything but not make posts. Ask an admin to make you an editor.</div>`);
      return;
    }
    const slots = Object.entries(o.schedule.slots || {});
    // The four choices are the wheels of a numbering machine (look/desk.js turns them); underneath they are plain radio buttons.
    const wheel = (name, title, list, more = "") => `<fieldset class="drum" id="${name}-box" data-drum="${name}"><legend>${title}</legend>${TICK("drum-ok")}
      <div class="drum-win">${list.map(([v, l, sub], i) => `<label class="face"><input type="radio" name="${name}" value="${esc(v)}" ${i ? "" : "checked"}><span>${esc(l)}${sub ? `<small>${esc(sub)}</small>` : ""}</span></label>`).join("")}</div>${more ? `<p class="drum-more">${more}</p>` : ""}</fieldset>`;
    const t = today(o), cap3 = o.schedule.max_per_day || 3;
    // the portrait on the sheet: the last post that went out in that style (or that kind), so you see what the choice looks like
    const lastOut = (kind, id) => (o.published || []).filter((x) => x.folder && (x.format || "carousel") === kind && (!id || x.reel_visual_style === id)).sort((a, b) => String(a.at || a.day || "").localeCompare(String(b.at || b.day || ""))).pop();
    const from = Math.min(...t.posts.map((p) => (p.at ? localMinutes(new Date(p.at)) : 1440)), ...slots.map(([, w]) => hmToMin(w.window[0]))), till = Math.max(...slots.map(([, w]) => hmToMin(w.window[1])), localMinutes());
    const beats = `M0 34${t.posts.filter((p) => p.at).map((p) => (localMinutes(new Date(p.at)) - from) / Math.max(1, till - from) * 300).sort((a, b) => a - b).map((x) => `H${Math.max(0, x - 13).toFixed(1)}l4-4 4 4 3 5 4-27 4 31 4-9`).join("")}H${((localMinutes() - from) / Math.max(1, till - from) * 300).toFixed(1)}`;
    v.show(`
      <div class="mint room">
      <div class="page-head"><h1>Make a new post</h1><p class="muted">Make a post right now instead of waiting for the calendar.</p></div>
      <form id="new-form">
        <div class="machine">
          <div class="rollers" aria-hidden="true"><i><b></b></i><i><b></b></i></div>
          <div class="drums">
          ${wheel("slot", "Slot", [["next", "Next open slot", "recommended"], ...slots.map(([n, w]) => [n, cap(n), `${w.window[0]} to ${w.window[1]}`])])}
          ${wheel("format", "Format", [["auto", "Let the bot decide", "follows the slot plan"], ["reel", "Reel", "20 to 35 s video"], ["carousel", "Carousel", "7 slides"]])}
          ${genres.length ? wheel("genre", "Reel genre", [["auto", "Follow the slot plan", "or take turns"], ...genres.map((g) => [g.id, g.name])], 'Claude follows its prompt and invents a new Reel. <a href="#/genres">Edit genres</a>') : ""}
          ${styles.length > 1 ? wheel("style", "Reel style", [["auto", "Follow the slot plan", gd.rotate ? "or take turns: Rotate is on" : `or the default${gd.defaultStyle ? `: ${styleName(gd.defaultStyle)}` : ""}`], ...styles.map((g) => [g.id, g.name])], 'How the Reel looks. Claude still makes it from scratch. <a href="#/styles">See styles</a>') : ""}
          </div>
        </div>
        <div class="mint-out">
          <div class="mint-left"><div class="mint-sheet"><div class="ms-paper on-paper">
            <div class="ms-art" aria-hidden="true"></div><div class="ms-face" aria-hidden="true"></div>
            <div class="slip-note" id="prediction" aria-live="polite"></div></div></div>
            <div id="mint-way"></div><div id="mint-notes"></div></div>
          <div class="mint-press">
            <button class="btn btn-press" type="submit" id="go">Make the post</button>
            <div class="mint-today on-paper"><h2>Today so far</h2><div id="today-mini"></div><svg viewBox="0 0 300 48" preserveAspectRatio="none" aria-hidden="true"><path class="base" d="M0 34H300"/><path class="beat" pathLength="1" d="${beats}"/></svg></div>
            <label class="force"><input type="checkbox" class="sr-only" name="force"><i aria-hidden="true">Post<br>anyway</i><span><b>Post anyway</b><small>Skip the bot's daily limits: ${cap3} posts a day, ${o.schedule.min_gap_minutes || 150} min apart, one per slot.</small></span></label>
          </div>
        </div>
      </form></div>`);

    $("#today-mini").innerHTML = t.posts.length ? `<ul>${t.posts.map((p) => `<li><b>${p.at ? localHM(p.at) : ""}</b> <span>${esc(cap(whereSlot(p, o.schedule)))}, ${esc((p.format || "carousel") === "reel" ? "Reel" : p.format || "carousel")}: ${esc(p.topic)}</span></li>`).join("")}</ul>` : '<p class="muted">Nothing posted yet today.</p>';

    const form = $("#new-form");
    const read = () => ({ slot: form.slot.value, format: form.format.value, force: form.force.checked, genre: form.genre ? form.genre.value : "auto", style: form.style ? form.style.value : "auto" });
    // the four stages every post goes through, from a bare outline to a finished print
    const also = [["facebook", "Facebook"], ["youtube", "YouTube Shorts"]].filter(([k]) => o.crosspost?.[k]).map(([, n]) => n).join(" and ");
    const way = (p) => [
      ["Made", p.ours ? "Yours is ready already" : p.makes === "reel" ? "Usually 1.5 to 2.5 hours" : "Usually about 5 minutes"],
      p.publishes ? ["No wait", "Auto-publish is on"] : ["Your yes", "It waits on the Overview"],
      ["On Instagram", (p.ours ? (p.ours.kind || "reel") : p.makes) === "reel" && also ? `Then on ${also}` : "With its caption"],
      ["Measured", "After 3 days"]];
    const update = () => {
      // a carousel has no genre and no style: those two wheels are shut
      ["#genre-box", "#style-box"].forEach((id) => { const box = $(id); if (box) { box.inert = form.format.value === "carousel"; box.classList.toggle("shut", box.inert); } });
      const input = read(), p = predict(o, input), slotPlan = p.plan || {}, win = o.schedule.slots?.[p.slot]?.window;
      const reel = p.runs && !p.ours && p.makes === "reel";
      const word = !p.runs ? "NOTHING" : p.ours ? "OURS" : p.makes === "reel" ? "REEL" : "CAROUSEL";
      const fields = !p.runs ? [] : [["Slot", `${cap(p.slot)}${win ? `, ${win[0]} to ${win[1]}` : ""}`],
        p.ours ? ["Our own", `${kindLabel(p.ours)}: ${p.ours.topic || p.ours.id}`] : ["Format", p.sure ? (p.makes === "reel" ? "Reel" : "Carousel") : `The bot's usual pick for ${p.slot === "extra" ? "an extra post" : "this slot"}`],
        reel && ["Genre", input.genre !== "auto" ? genreName(input.genre) : slotPlan.genre ? genreName(slotPlan.genre) : genres.length ? "The next one in turn" : "Claude's own idea"],
        reel && ["Style", input.style !== "auto" ? styleName(input.style) : slotPlan.style ? styleName(slotPlan.style) : gd.rotate ? "The next one in turn" : styleName(gd.defaultStyle) || "The default"]].filter(Boolean);
      const inStyle = input.style !== "auto" ? input.style : slotPlan.style || (gd.rotate ? "" : gd.defaultStyle || ""), inGenre = input.genre !== "auto" ? input.genre : slotPlan.genre || "";
      const face = !p.runs || p.ours ? null : lastOut(p.makes, reel ? inStyle : ""), seal = p.runs && !p.ours && reel && inStyle ? inStyle : p.runs ? word : "", key = `${face ? folderOf(face) : ""}|${seal}`, box = $(".ms-face");
      if (box.dataset.face !== key) {
        box.dataset.face = key;
        box.innerHTML = `<canvas class="seal ms-seal" data-seal="${esc(seal)}"></canvas>${face ? `<span class="thumb proof">${thumbs.img(`https://raw.githubusercontent.com/${o.repo}/${o.branch}/posts/${folderOf(face)}/${p.makes === "reel" ? "cover" : "slide_1"}.jpg`)}</span><small>${esc(p.makes !== "reel" ? "Our last carousel" : inStyle ? `Our last Reel in ${styleName(inStyle)}` : "Our last Reel")}</small>` : ""}`;
        thumbs.watch(box);
      }
      $("#prediction").innerHTML = `<div data-run="${word}" data-slot="${esc(p.slot || "")}" data-mid="${win ? (hmToMin(win[0]) + hmToMin(win[1])) / 2 : ""}" data-genre="${esc(reel ? inGenre : "")}" data-style="${esc(reel ? inStyle : "")}" class="sn ${p.runs ? (p.publishes ? "good" : "info") : "void"} ${reel ? "is-reel" : "is-still"}">
          <div class="sn-top"><span class="sn-no">${p.runs ? `No. <b>${t.posts.length + 1}</b> today` : "Not printed"}</span><h2>What will happen</h2></div>
          <p class="sn-word"><span class="eng" data-t="${word}">${word}</span></p>
          <div class="sn-say"><strong>${p.runs ? (p.publishes ? "A new post will be made and published" : "A new post will be made, not published yet") : "Nothing will be posted"}</strong> <span>${esc(p.why)}</span></div>
          ${fields.length ? `<dl class="sn-fields">${fields.map(([k, x]) => `<div data-k="${k.toLowerCase()}">${TICK()}<dt>${k}</dt><dd>${esc(x)}</dd></div>`).join("")}</dl>` : ""}</div>`;
      $("#mint-way").innerHTML = `${p.runs ? `<ol class="sn-way" aria-label="What happens after you press the button">${way(p).map(([k, x]) => `<li><i aria-hidden="true"></i><b>${k}</b><span>${x}</span></li>`).join("")}</ol>` : ""}`;
      $("#mint-notes").innerHTML = `${p.warnings.length ? `<div class="callout warn"><strong>Heads up</strong><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : ""}
        ${p.notes.length ? `<ul class="fine">${p.notes.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}`;
      $("#go").disabled = !p.runs;
      $("#go").dataset.n = p.runs ? t.posts.length + 1 : "";
      $("#go").textContent = p.runs ? (p.publishes ? "Make and publish the post" : "Make the post") : "Nothing to post";
      window.rxtNew?.();   // the wheels turn to what is chosen, also when a link or the page chose it
      return p;
    };
    form.addEventListener("change", update);
    // a link can set the wheels: #/new?format=reel&genre=...&style=...
    const ask = query();
    ["format", "genre", "style"].forEach((k) => {
      const want = ask.get(k), f = form[k];
      if (!want || !f) return;
      if (f.options ? [...f.options].some((x) => x.value === want) : [...f].some((x) => x.value === want)) f.value = want;
    });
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
        hands: true,
      });
      if (!ok) return;
      $("#go").disabled = true;
      $("#go").innerHTML = '<span class="spinner"></span> Starting…';
      try {
        const res = await api("/api/trigger", { method: "POST", body: input });
        window.rxtMeet?.();
        bust();
        location.hash = `#/runs?watch=calendar&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
      } catch (err) {
        oops(err, 7000);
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
    if (!m || x.used) return `<div class="q-thumb"><i class="fn ${(x.kind || "reel") === "reel" ? "reel" : "still"}"></i></div>`;
    if ((x.kind || "reel") === "reel") return `<button class="q-thumb" data-play="${esc(x.id)}" aria-label="Play the video"><i class="fn reel"></i><span class="q-play" aria-hidden="true"></span></button>`;
    return `<button class="q-thumb thumb proof" data-play="${esc(x.id)}" aria-label="Look at this post">${thumbs.img(q.rawBase + m)}${queuedMedia(x).length > 1 ? `<span class="q-count">${queuedMedia(x).length} pictures</span>` : ""}</button>`;
  }

  function queueRow(x, q) {
    const s = queueStatus(x, q);
    const open = !x.used, d = new Date(`${x.not_before}T06:30:00Z`);
    return `<article class="q-row" data-id="${esc(x.id)}">
      ${queueThumb(x, q)}
      <div class="q-main">
        <h3 class="title">${esc(x.topic || x.id)}</h3>
        <p class="muted small">${esc(kindLabel(x))} · ${esc(ANGLE_LABEL[x.angle] || cap(x.angle || "educational"))}${x.added_by ? ` · added by ${esc(x.added_by)}` : ""}</p>
        <p class="q-state"><span class="badge ${s.cls}">${esc(s.text)}</span>${s.note ? ` <span class="muted small">${esc(s.note)}</span>` : ""}</p>
        ${open && canPost() ? `<div class="row"><button class="btn-quiet" data-edit="${esc(x.id)}">Edit or move</button><button class="btn-quiet" data-del="${esc(x.id)}">Remove</button></div>` : ""}
      </div>
      <div class="q-stub"><span>${esc(weekday(x.not_before || ""))}</span>${isNaN(d) ? "" : `<span class="eng" data-t="${d.getUTCDate()}">${d.getUTCDate()}</span><span>${esc(d.toLocaleDateString("en-GB", { month: "long", timeZone: "UTC" }))}</span>`}<b>${esc(cap(x.slot))}</b></div>
    </article>`;
  }

  // The next days as a sheet: a row for each slot, a column for each day; on a phone the sheet is turned, a row for each day.
  const sheet14 = (names, day0, cell, heads = "") => `<table class="wk" role="table" style="--rows:${names.length}"><tr role="row"><th role="columnheader"><span class="sr-only">Slot</span></th>${Array.from({ length: QUEUE_DAYS }, (_, i) => addDays(day0, i)).map((day, i) => `<th role="columnheader" scope="col" class="${i ? "" : "today"}"><span>${esc(i ? weekday(day) : "Today")}</span><b>${esc(i && !day.endsWith("-01") ? Number(day.slice(8)) : fmtDate(`${day}T06:30:00Z`, false))}</b></th>`).join("")}</tr>
      ${names.map((n) => `<tr role="row"><th role="rowheader" scope="row"><b>${esc(cap(n))}</b>${heads ? `<span class="data">${esc(heads(n))}</span>` : ""}</th>${Array.from({ length: QUEUE_DAYS }, (_, i) => `<td role="cell" style="--c:${i}">${cell(addDays(day0, i), n, i)}</td>`).join("")}</tr>`).join("")}</table>`;

  function queueCalendar(q) {
    const t = today(q);
    const slots = Object.fromEntries(Object.entries(q.schedule.slots || {}));
    const waiting = (q.items || []).filter((x) => !x.used);
    return sheet14(slotOrder(q.schedule), t.day, (day, name, i) => {
        const x = waiting.find((e) => e.not_before === day && e.slot === name);
        const on = planFor(q.slotPlan, day, q.schedule).slots[name];
        if (x) return `<button class="wk-cell q-chip ${on ? "" : "q-off"}" data-open="${esc(x.id)}" title="${esc(x.topic || "")}"><i class="thumb proof">${(x.kind || "reel") !== "reel" && queuedMedia(x)[0] ? thumbs.img(q.rawBase + queuedMedia(x)[0]) : '<u class="fn reel"></u>'}</i><b>${esc(kindLabel(x))}</b><small>${esc(x.topic || x.id)}</small></button>`;
        const gone = i === 0 && (t.done.has(name) || localMinutes() >= hmToMin(slots[name].window[1]));
        if (gone) { const p = t.posts.find((e) => whereSlot(e, q.schedule) === name); return `<span class="wk-cell gone">${t.done.has(name) ? `<i class="fn ${p && p.format !== "reel" ? "still" : "reel"} done"></i><b>Posted</b>` : on ? '<i class="fn miss"></i><b>Closed</b>' : '<i class="fn off"></i><b>Off</b>'}</span>`; }
        if (!on) return `<span class="wk-cell gone" title="Off in the slot plan"><i class="fn off"></i><b>Off</b></span>`;
        const label = on.format === "auto" ? "Bot post" : `Bot ${FORMAT_LABEL[on.format].toLowerCase()}`, mark = `<i class="fn ${on.format === "reel" ? "reel" : on.format === "carousel" ? "still" : "auto"}"></i>`;
        return canPost() ? `<button class="wk-cell q-free" data-pick="${day}|${esc(name)}" aria-label="${esc(`${label}, ${dayLabel(day)}, ${name}. Add ours`)}">${mark}<b>${esc(label)}</b><small>Add ours</small></button>` : `<span class="wk-cell">${mark}<b>${esc(label)}</b></span>`;
    }, (n) => slots[n].window.join("–"));
  }

  pages.queue = async function (v) {
    const q = await cached("/api/queue", 15);
    setOffset(q.schedule.utc_offset);
    const t = today(q);
    const items = q.items || [];
    const waiting = items.filter((x) => !x.used).sort((a, b) => (a.not_before + a.slot).localeCompare(b.not_before + b.slot));
    const done = items.filter((x) => x.used).sort((a, b) => (b.used.local_day || "").localeCompare(a.used.local_day || "")).slice(0, 12);
    const slots = Object.entries(q.schedule.slots || {});
    v.show(`<div class="plan queue">
      <section class="qd-head"><div class="qd-say"><h1>${waiting.length ? `${engraved(waiting.length)} <span>of our own posts ${waiting.length === 1 ? "is" : "are"} waiting</span>` : "<span>Our own posts</span>"}</h1>
        <p>Upload a Reel, a photo or a carousel and pick its day and slot. The calendar posts it then, instead of making a post itself.</p>${canPost() ? '<button type="button" class="btn" id="q-jump">Add a post</button>' : ""}</div>
        <section class="q-tickets" aria-labelledby="q-wait-h"><h2 id="q-wait-h" class="sr-only">Waiting</h2><p class="sr-only">${waiting.length} post${waiting.length === 1 ? "" : "s"}</p>
        <div id="q-waiting" style="--n:${waiting.length}">${waiting.map((x) => queueRow(x, q)).join("") || '<p class="q-blank">Nothing queued yet. Add a post and it shows up here and on the calendar.</p>'}</div></section></section>
      <section class="pl-sheet" aria-labelledby="q-cal-h"><div class="ql"><i class="ql-edge" aria-hidden="true"></i><div class="sec-head"><h2 id="q-cal-h">Next ${QUEUE_DAYS} days</h2><p class="muted">${canPost() ? "Press a day to put one of ours there. " : ""}Times in ${tzLabel()}.</p></div>
        ${queueCalendar(q)}
        <p class="pl-fine">Each slot posts one of ours if one is queued, otherwise the bot makes its post as usual. The daily limits still apply: one post per slot, ${q.schedule.max_per_day || 3} a day, ${q.schedule.min_gap_minutes || 150} min apart.</p><i class="ql-edge" aria-hidden="true"></i></div></section>
      ${canPost() ? `<form class="q-form" id="q-form" data-guard novalidate aria-labelledby="q-form-h">
        <div class="qf-bed">
          <div class="card-head"><h2 id="q-form-h">Add a post</h2><button type="button" class="btn-quiet" id="q-forget" hidden>Start over</button></div>
          <fieldset class="qf-kind"><legend>What is it?</legend><div class="choices">
            <label class="choice"><input type="radio" name="kind" value="reel" checked><span>Reel<small>one video, 3 s to 15 min</small></span></label>
            <label class="choice"><input type="radio" name="kind" value="image"><span>Photo<small>one picture</small></span></label>
            <label class="choice"><input type="radio" name="kind" value="carousel"><span>Carousel<small>2 to 10 pictures</small></span></label>
          </div></fieldset>
          <fieldset class="qf-files"><legend id="q-files-label">Video</legend>
            <div class="qf-sheet"><label class="q-drop" id="q-drop"><input type="file" id="q-file"><span class="q-rose" aria-hidden="true"><i class="fn" id="q-mark"></i></span><span id="q-drop-text">Choose a video</span><small>or drop it here</small></label>
            <div class="q-previews" id="q-previews"></div></div>
            <p class="small muted" id="q-file-hint"></p>
          </fieldset>
        </div>
        <div class="qf-words">
          <div class="q-fills" aria-hidden="true"><div class="q-stub"><span id="qs-wd"></span><span class="eng" id="qs-day"></span><span id="qs-mo"></span><b id="qs-slot"></b></div>
            <ul><li data-f="what">${TICK()}What it is</li><li data-f="file">${TICK()}File</li><li data-f="when">${TICK()}Day and slot</li><li data-f="words">${TICK()}Caption</li></ul></div>
          <fieldset class="qf-cap"><legend><label for="q-caption">Caption</label></legend>
            <textarea id="q-caption" rows="7" placeholder="The words and hashtags that go under the post"></textarea>
            <p class="small muted"><span id="q-count" class="data">0</span>${q.captionFooter ? ` · this line is added at the end: <i>${esc(q.captionFooter)}</i>` : ""}</p>
          </fieldset>
          <fieldset class="qf-when"><legend>When</legend>
            <div class="qf-day"><input type="date" id="q-day" min="${t.day}" value="${t.day}" aria-label="Day"><span class="muted small" id="q-day-note"></span></div>
            <div class="choices">${slots.map(([n, v], i) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}" ${i === 0 ? "checked" : ""}><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}</div>
          </fieldset>
          <div class="qf-pair">
          <fieldset><legend><label for="q-angle">Kind of post</label></legend>
            <select id="q-angle">${Object.entries(ANGLE_LABEL).map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")}</select>
            <p class="small muted">Only used so the bot balances its own posts around it (for example, one promotional post a day).</p>
          </fieldset>
          <fieldset id="q-cover-box"><legend><label for="q-cover">Cover frame</label></legend>
            <div class="qf-cover"><input type="number" id="q-cover" min="0" step="0.5" value="1"><span class="muted small">seconds into the video</span></div>
          </fieldset></div>
          <fieldset id="q-trial-box"><legend>Trial Reel</legend>
            <label class="check"><input type="checkbox" id="q-trial"><span>Post as a trial Reel<small class="muted" style="display:block">Instagram shows it to people who don't follow us first, so we can test it before our followers see it.</small></span></label>
            <div class="choices" id="q-trial-how" hidden>
              <label class="choice"><input type="radio" name="trial" value="auto" checked><span>Share if it does well<small>Instagram decides from how it does</small></span></label>
              <label class="choice"><input type="radio" name="trial" value="manual"><span>I'll decide<small>share it in the Instagram app</small></span></label>
            </div>
          </fieldset>
          <div id="q-check"></div>
          <div class="q-progress" id="q-progress" hidden><div></div><span class="small"></span></div>
          <button class="btn btn-press" type="submit" id="q-go">Add to the queue</button>
        </div>
      </form>` : `<section class="pl-sheet"><h2>Add a post</h2><div class="callout" style="margin-top:16px">Your role is <b>viewer</b>, so you can see the queue but not add to it. Ask an admin to make you an editor.</div></section>`}
      ${done.length ? `<section class="q-taken" aria-labelledby="q-done-h"><div class="sec-head"><h2 id="q-done-h">Already taken</h2><a href="#/posts" class="btn-quiet">See them in Posts</a></div><div>${done.map((x) => queueRow(x, q)).join("")}</div></section>` : ""}</div>`);
    thumbs.watch(page);
    if ($("#q-jump")) $("#q-jump").onclick = () => { $("#q-form").scrollIntoView({ behavior: "smooth", block: "start" }); $("#q-form").querySelector('input[name="kind"]:checked').focus({ preventScroll: true }); };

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
        } catch (e) { oops(e, 7000); }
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
        <div class="stack" style="gap:12px">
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
      <form class="stack" id="q-edit" style="gap:14px">
        <div class="row" style="gap:12px;align-items:center"><input type="date" id="qe-day" min="${t.day}" value="${esc(x.not_before >= t.day ? x.not_before : t.day)}" aria-label="Day"></div>
        <div class="choices">${slots.map(([n, v]) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}" ${x.slot === n ? "checked" : ""}><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}</div>
        <label class="stack" style="gap:6px"><span>Caption</span><textarea id="qe-caption" rows="7">${esc(x.caption || "")}</textarea></label>
        <label class="stack" style="gap:6px"><span>Kind of post</span><select id="qe-angle">${Object.entries(ANGLE_LABEL).map(([v, l]) => `<option value="${esc(v)}" ${(x.angle || "educational") === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
        ${(x.kind || "reel") === "reel" ? `<label class="stack" style="gap:6px"><span>Trial Reel</span><select id="qe-trial">
          <option value="">No, a normal Reel for our followers</option>
          <option value="auto" ${x.trial === "auto" ? "selected" : ""}>Yes, shared with followers if it does well</option>
          <option value="manual" ${x.trial === "manual" ? "selected" : ""}>Yes, we decide in the Instagram app</option></select></label>` : ""}
        <p class="error small" id="qe-err" hidden></p>
        <div class="row" style="justify-content:flex-end"><button type="button" class="btn btn-ghost" id="qe-cancel">Cancel</button><button class="btn" type="submit" id="qe-save">Save</button></div>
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
        else if (win && localMinutes() >= hmToMin(win.window[0]) - 180 && (planFor(q.slotPlan, day, q.schedule).slots[slot] || {}).format === "reel") out.warnings.push(`The bot starts Reels 3 hours early, so it may already be making today's ${slot} Reel. If it is, this goes out in tomorrow's ${slot} slot.`);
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
      form.dataset.kind = k;
      form.classList.toggle("has-files", picked.length > 0);
      $("#q-mark").className = `fn ${k === "reel" ? "reel" : "still"}`;
      $("#q-cover-box").hidden = k !== "reel";
      $("#q-trial-box").hidden = k !== "reel";
      $("#q-previews").innerHTML = picked.map((p, i) => `<div class="q-prev">
        ${/\.(mp4|mov|m4v)$/i.test(p.file.name) ? `<video src="${p.url}" muted playsinline controls preload="metadata"></video>` : `<img src="${p.url}" alt="">`}
        <div class="q-prev-bar"><span class="small">${k === "carousel" ? `${i + 1}. ` : ""}${esc(p.file.name)} · ${mb(p.file.size)}${p.seconds ? ` · ${Math.round(p.seconds)} s` : ""}</span>
          <span>${k === "carousel" && i > 0 ? `<button type="button" class="q-tiny" data-left="${i}" aria-label="Move earlier">←</button>` : ""}${k === "carousel" && i < picked.length - 1 ? `<button type="button" class="q-tiny" data-right="${i}" aria-label="Move later">→</button>` : ""}<button type="button" class="q-tiny" data-rm="${i}" aria-label="Remove">×</button></span></div></div>`).join("");
      $("#q-previews").querySelectorAll("[data-rm]").forEach((b) => { b.onclick = () => { const [p] = picked.splice(Number(b.dataset.rm), 1); URL.revokeObjectURL(p.url); drawFiles(); check(); }; });
      $("#q-previews").querySelectorAll("[data-left]").forEach((b) => { b.onclick = () => { const i = Number(b.dataset.left); [picked[i - 1], picked[i]] = [picked[i], picked[i - 1]]; drawFiles(); check(); }; });
      $("#q-previews").querySelectorAll("[data-right]").forEach((b) => { b.onclick = () => { const i = Number(b.dataset.right); [picked[i + 1], picked[i]] = [picked[i], picked[i + 1]]; drawFiles(); check(); }; });
    }

    function check() {
      const p = problems();
      $("#q-count").textContent = `${$("#q-caption").value.trim().length + footer} / 2200 characters`;
      const day = $("#q-day").value;
      $("#q-day-note").textContent = day ? `${weekday(day)}, ${dayLabel(day)}` : "";
      $("#q-check").innerHTML = (p.errors.length && (picked.length || $("#q-caption").value.trim()) ? `<div class="callout bad" style="margin-top:4px"><strong>Before it can be added</strong><ul>${p.errors.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "")
        + (p.warnings.length ? `<div class="callout warn" style="margin-top:8px"><strong>Heads up</strong><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "");
      $("#q-go").disabled = p.errors.length > 0;
      // the ticket beside the form is printed as you fill it in: a tick means only that this part is there
      const n = picked.length, d = day ? new Date(`${day}T06:30:00Z`) : null, words = $("#q-caption").value.trim(), there = { what: true, file: kind() === "carousel" ? n > 1 && n < 11 : n === 1, when: !!day && day >= today(q).day && !(q.items || []).some((x) => !x.used && x.not_before === day && x.slot === form.slot.value), words: !!words && words.length + footer <= 2200 };
      Object.entries(there).forEach(([k, on]) => form.querySelector(`.q-fills [data-f="${k}"]`).classList.toggle("on", on));
      $("#qs-wd").textContent = day ? weekday(day) : ""; $("#qs-day").textContent = $("#qs-day").dataset.t = d ? d.getUTCDate() : ""; $("#qs-mo").textContent = d ? d.toLocaleDateString("en-GB", { month: "long", timeZone: "UTC" }) : ""; $("#qs-slot").textContent = cap(form.slot.value);
      page.querySelectorAll("[data-pick]").forEach((b) => b.classList.toggle("is-picked", b.dataset.pick === `${day}|${form.slot.value}`));   // the calendar shows where it will go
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
        toast(`Adding to ${weekday(day)} ${dayLabel(day)}, ${slot}`);
        form.scrollIntoView({ behavior: "smooth", block: "start" });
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
      form.querySelectorAll("input,textarea,select,button").forEach((x) => { x.disabled = true; });
      const bar = $("#q-progress");
      bar.hidden = false;
      form.classList.add("busy");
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
        forget();
        form.classList.remove("dirty", "busy");
        toast(`Queued for ${dayLabel(day)}, ${slot} slot`);
        bust();
        refresh();
      } catch (err) {
        bar.hidden = true;
        form.classList.remove("busy");
        form.querySelectorAll("input,textarea,select,button").forEach((x) => { x.disabled = false; });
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

  // Why a Reel is on the rejected list (rejected.py "by"): short, and what it means for the person deciding.
  const REJECTED_BY = {
    text: ["Words not checked", "The bot could not read some on-screen words, so they were never checked for risky money claims. Read every word in the video yourself before you publish it."],
    rules: ["Broke a content rule", "The money-claims check found a problem. Publish it only if you disagree with what it found."],
    render: ["Video was not finished", "The Reel passed its checks, but making its video failed or took too long. If it is a numbered episode, check that this number has not been posted since."],
    series: ["Wrong episode details", "The episode number, score or next race on screen was missing or wrong. If the next episode is already out, this one's number and score are old."],
    instagram: ["Refused by Instagram", "Instagram would not take the video file. Publishing tries again, with a smaller copy if it is refused. You can also download it and post it from the Instagram app."],
    unposted: ["Never went out", "The Reel was finished, but something stopped it before it was posted."],
  };

  function postCard(p, files, live, big, compact) {
    const img = mediaFor(p, files)[0];
    const m = metricsFor(p, files, live);
    const nums = m.measured || m.live, waits = p.draft || p.rejected, day = String(whereDay(p) || "");
    return `<button class="post-card${big ? " is-big" : ""}" data-key="${esc(folderOf(p))}">
      <div class="thumb${waits ? " proof" : ""}">${thumbs.img(img)}
        <span class="fmt badge ${waits ? "warn" : "brand"}">${p.rejected ? (p.rejected.video ? "Rejected" : p.rejected.making ? "Making video" : "No video yet") : p.draft ? "Draft" : esc(cap(p.format || "carousel"))}</span>
        ${waits ? "" : `<i class="pmark" aria-hidden="true"><b>${Number(day.slice(8, 10)) || ""}</b>${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(day.slice(5, 7)) - 1] || ""}</i>`}</div>
      <div class="body"><div class="topic">${esc(p.topic)}</div>
        ${p.rejected ? `<div class="meta">${esc(dayLabel(whereDay(p)))} · ${esc(REJECTED_BY[p.rejected.by]?.[0] || "Turned down")}</div>` : compact ? "" : `<div class="meta">${esc(dayLabel(whereDay(p)))}${p.slot ? " · " + esc(cap(p.slot)) : ""} · ${esc(cap(p.content_type || p.angle || ""))}</div>`}
        ${nums && !compact ? `<div class="nums"><span><b>${num(nums.reach)}</b> reach</span><span><b>${num(nums.saved)}</b> saves</span><span><b>${num(nums.shares)}</b> shares</span></div>` : ""}
      </div></button>`;
  }

  function wirePostCards(root, list, files) {
    root.querySelectorAll(".post-card").forEach((el) => {
      el.onclick = () => openPost(list.find((p) => folderOf(p) === el.dataset.key), files, { list });
    });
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
    const opened = (cur || genres.find((g) => g.id === state.genreOpen) || genres.find((g) => usedIn(g.id).length) || genres[0] || {}).id;
    v.show(`<div class="plan genres">
      <div class="ge-wall">
      <div class="ge-giant" data-seal="${esc(opened || "")}" aria-hidden="true"></div>
      <section class="ge-head"><h1>${genres.length ? `${engraved(genres.length)} <span>Reel ${genres.length === 1 ? "genre" : "genres"} of your own</span>` : "<span>Reel genres</span>"}</h1>
        <p>Each genre is a prompt: Claude follows it and invents a brand-new Reel every time. Genres set the story and content, not the look.</p></section>
        <section class="ge-list" aria-label="Your genres" style="--n:${genres.length}">
            ${genres.length ? genres.map((g) => {
              const used = usedIn(g.id);
              return `<article class="genre-item ${g.id === editing ? "is-editing" : ""} ${g.id === opened ? "open" : ""}" data-genre="${esc(g.id)}">
                <button type="button" class="ge-coin" aria-expanded="${g.id === opened}" aria-controls="ge-${esc(g.id)}"><canvas class="seal" data-seal="${esc(g.id)}" aria-hidden="true"></canvas><span>${esc(g.name)}${used.length ? `<small>${esc(used.join(", "))}</small>` : ""}</span></button>
                <div class="ge-say on-paper" id="ge-${esc(g.id)}">${used.length ? `<span class="genre-used">${esc(used.join(", "))} slot${used.length > 1 ? "s" : ""}</span>` : ""}<h2>${esc(g.name)}</h2>
                <p class="genre-prompt">${esc(g.prompt)}</p>
                ${edit ? `<div class="row"><a class="btn-quiet" href="#/genres?edit=${esc(g.id)}">Edit</a><button class="btn-quiet" data-del="${esc(g.id)}">Delete</button></div>` : ""}<i class="micro" aria-hidden="true">${esc(`${g.name} · `.repeat(Math.ceil(170 / (g.name.length + 3))))}</i></div>
              </article>`;
            }).join("") : '<p class="empty">No genres yet, so Claude invents each Reel freely. Add your first genre.</p>'}
        </section>
        </div><div class="ge-side">
          ${edit ? `<form class="ge-sheet on-paper" id="genre-form" data-guard>
            <canvas class="seal" id="genre-seal" data-seal="${esc(cur ? cur.id : "")}" aria-hidden="true"></canvas>
            <div class="card-head"><h2>${cur ? `Edit “${esc(cur.name)}”` : "Add a genre"}</h2>${cur ? '<a class="small" href="#/genres">Add a new one instead</a>' : ""}</div>
            <label class="field ge-title"><span class="small">Name</span><input type="text" name="name" maxlength="60" required placeholder="e.g. Mini drama with a twist" value="${esc(cur ? cur.name : "")}"></label>
            <label class="field"><span class="small">Prompt: what kind of Reel this is</span><textarea class="ruled" name="prompt" rows="11" maxlength="4000" required placeholder="Describe the kind of story, its structure, the angle and how it should end. Claude invents a new idea inside it every time.">${esc(cur ? cur.prompt : "")}</textarea>
              <small class="data" id="genre-count"></small></label>
            <div class="row"><button class="btn" type="submit" id="genre-save">${cur ? "Save changes" : "Add genre"}</button>${cur ? '<a class="btn btn-ghost" href="#/genres">Cancel</a>' : ""}</div>
          </form>` : '<div class="callout">Your role is <b>viewer</b>, so you can see the genres but not change them.</div>'}
        </div>
      <section class="know" aria-labelledby="know-h"><h2 id="know-h">How genres work</h2>
            <ul>
              <li>Pick a genre for each Reel slot on <a href="#/slots">Slots</a>, or for one Reel on <a href="#/new">New post</a>.</li>
              <li><b>Bot decides</b> gives about 7 of 10 turns to genres that have beaten your typical Reel and 3 to the others, as experiments. In each group the genre used least recently goes next.</li>
              <li><b>A hit gets two follow-ups:</b> when a Reel passes 500 views, the next free turns within 3 days tell two new stories in that genre with the same tension.</li>
              <li>Write the prompt as a creative brief, not a list of topics: the kind of story, how it's built, the angle, how it ends. Claude invents a brand-new idea inside it every time and avoids repeating earlier Reels in the same genre.</li>
              <li>Leave the look out: visuals follow the Reel house style. The money-claims rules and the 30-line limit always still apply, even if a genre says otherwise.</li>
              <li>News, checklists and promotional posts stay carousels.</li>
            </ul></section></div>`);

    page.querySelectorAll("[data-del]").forEach((b) => {
      b.onclick = async () => {
        const g = genres.find((x) => x.id === b.dataset.del);
        const used = usedIn(g.id);
        if (!(await confirmBox({ title: `Delete “${g.name}”?`, body: `<p>Claude stops using this genre.${used.length ? ` The ${esc(used.join(" and "))} slot${used.length > 1 ? "s" : ""} use${used.length > 1 ? "" : "s"} it now and will take turns through the other genres instead.` : ""}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: "Delete genre", danger: true }))) return;
        b.disabled = true;
        try {
          await api("/api/genres/delete", { method: "POST", body: { id: g.id } });
          bust();
          $("#genre-form")?.classList.remove("dirty");
          toast("Genre deleted");
          if (editing === g.id) location.hash = "#/genres"; else refresh();
        } catch (err) {
          oops(err, 6000);
          b.disabled = false;
        }
      };
    });

    // Press a coin of the chain and its genre is the one on the wall.
    page.querySelectorAll(".ge-coin").forEach((b) => {
      b.onclick = () => {
        const item = b.closest(".genre-item"), old = page.querySelector(".genre-item.open");
        if (item === old) return;
        state.genreOpen = item.dataset.genre;
        page.querySelectorAll(".genre-item").forEach((x) => { x.classList.toggle("open", x === item); x.querySelector(".ge-coin").setAttribute("aria-expanded", x === item); });
        page.querySelector(".ge-giant").dataset.seal = item.dataset.genre;
        window.rxtGenre?.(b);
      };
    });
    page.querySelectorAll(".genre-prompt").forEach((el) => { 
      const flip = () => el.setAttribute("aria-expanded", el.classList.toggle("open"));
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      el.setAttribute("aria-expanded", "false");
      el.onclick = flip;
      el.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flip(); } };
    });
    const form = $("#genre-form");
    if (!form) return;
    const count = () => { $("#genre-count").textContent = `${form.prompt.value.trim().length} / 4,000 characters`; };
    form.prompt.addEventListener("input", count);
    count();
    // a genre's rosette comes from its name: while you type, the new one turns into its own
    form.name.addEventListener("input", () => { if (!cur) { $("#genre-seal").dataset.seal = form.name.value.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); window.rxtSeals?.(); } });
    if (cur && !v.soft) { form.scrollIntoView({ block: "start", behavior: "smooth" }); setTimeout(() => { if (form.isConnected) form.name.focus({ preventScroll: true }); }, 60); }
    form.onsubmit = async (e) => {
      e.preventDefault();
      const name = form.name.value.trim(), prompt = form.prompt.value.trim();
      if (name.length < 2) return toast("Give the genre a name");
      if (prompt.length < 20) return toast("Write a prompt of at least a sentence or two");
      const btn = $("#genre-save");
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span> Saving…';
      try {
        await api("/api/genres", { method: "POST", body: { id: cur ? cur.id : undefined, name, prompt } });
        bust();
          $("#genre-form")?.classList.remove("dirty");
        toast(cur ? "Genre saved" : "Genre added");
        if (cur) location.hash = "#/genres"; else refresh();
      } catch (err) {
        oops(err, 6000);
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
    // the track you played last lies across the page; the others wait under it
    const lead = (tracks.find((t) => t.id === editing) || tracks.find((t) => t.id === state.musicLead) || tracks[0] || {}).id;
    const paced = tracks.filter((t) => t.bpm).sort((a, b) => a.bpm - b.bpm), low = paced.length ? Math.min(70, Math.floor(paced[0].bpm / 10) * 10 - 10) : 0, high = paced.length ? Math.max(130, Math.ceil(paced[paced.length - 1].bpm / 10) * 10 + 10) : 0;
    const trackRow = (t) => {
      const meta = [t.seconds ? mmss(t.seconds) : "", t.bpm ? `${t.bpm} BPM` : "", (t.moods || []).join(", ")].filter(Boolean).join(" · ");
      const on = t.genres || [];
      return `<article class="music-item ${t.id === editing ? "is-editing" : ""} ${t.id === lead ? "lead" : ""}" data-id="${esc(t.id)}">
        <button class="music-play" data-play="${esc(t.id)}" aria-label="Play ${esc(t.title || t.id)}" ${d.keySet ? "" : "disabled"}></button>
        <canvas class="wave" data-wave="${esc(t.id)}" data-bpm="${Number(t.bpm) || 0}" data-sec="${Number(t.seconds) || 0}" aria-hidden="true"></canvas>
        <div class="mu-card"><div class="mu-say"><h2>${esc(t.title || t.id)}</h2><p class="data">${esc(meta)}</p></div>
        <div class="mu-foot"><p class="music-genres">${on.length ? `Plays for ${on.map((g) => `<b>${esc(gname(g))}</b>`).join(", ")}` : '<span class="muted">Not used by any genre yet</span>'}</p>
          ${edit ? `<div class="row"><a class="btn-quiet" href="#/music?edit=${esc(t.id)}">Edit</a><button class="btn-quiet" data-del="${esc(t.id)}">Delete</button></div>` : ""}</div>
        <div class="music-player" id="player-${esc(t.id)}" hidden></div>
        ${t.id === editing && edit ? `<form class="music-edit" data-guard data-edit="${esc(t.id)}">
          <label class="field"><span class="small">Name</span><input type="text" name="title" maxlength="80" value="${esc(t.title || "")}" required></label>
          <div class="mu-ticks"><span class="small">Plays for these genres</span>${ticks("g", on)}</div>
          <div class="mu-pair"><label class="field"><span class="small">Mood words (optional, comma between)</span><input type="text" name="moods" value="${esc((t.moods || []).join(", "))}" placeholder="e.g. dark, tense"></label>
            <label class="field"><span class="small">Tempo (BPM)</span><input type="number" name="bpm" min="40" max="220" value="${esc(t.bpm || "")}"></label></div>
          <div class="row"><button class="btn" type="submit">Save</button><a class="btn btn-ghost" href="#/music">Cancel</a></div>
        </form>` : ""}</div>
      </article>`;
    };
    v.show(`<div class="plan music room">
      <section class="pl-head"><h1>${tracks.length ? `${engraved(tracks.length)} <span>${tracks.length === 1 ? "track" : "tracks"} for your Reels</span>` : "<span>Reel music</span>"}</h1>
        <div class="pl-more"><p>Your own tracks. Each Reel plays a track picked for its genre, from the track's strongest part, softly under the voice. A genre with no track uses the bot's generated beat.</p></div></section>
      ${d.keySet ? "" : `<div class="notice"><strong>One setup step left</strong><span>Add <code>MUSIC_KEY</code> to the website's Cloudflare settings (Workers &amp; Pages → rxt → Settings → Variables and secrets, the same value as the GitHub secret), then redeploy. Until then tracks can't be played or uploaded here.</span></div>`}
      <section class="mu-list" aria-label="Your tracks">${tracks.length ? tracks.map(trackRow).join("") : '<p class="empty">No tracks yet, so every Reel uses the generated beat. Add your first track.</p>'}</section>
      ${paced.length ? `<section class="mu-tempo" aria-labelledby="mu-t-h"><h2 id="mu-t-h">Tempo</h2><div class="mt-rule" style="--steps:${high - low}">${Array.from({ length: (high - low) / 10 + 1 }, (_, i) => `<span style="left:${(i * 1000 / (high - low)).toFixed(2)}%">${low + i * 10}</span>`).join("")}
        ${paced.map((t, i) => `<span class="mt-mark" data-near="${esc(t.id)}" style="left:${((t.bpm - low) / (high - low) * 100).toFixed(2)}%;--row:${i % 2};--row4:${i % 4};--beat:${(60 / t.bpm).toFixed(3)}s"><b>${esc(t.title || t.id)}</b><small>${t.bpm} BPM</small></span>`).join("")}</div></section>` : ""}
      <div class="mu-floor"><section class="pl-sheet mu-pairs on-paper" aria-labelledby="mu-g-h"><div class="sec-head"><h2 id="mu-g-h">Music per genre</h2><p class="muted">With two or more tracks in a genre, Claude picks the one that fits each story and the same track doesn't play twice in a row.</p></div>
            <div class="mu-map"><div class="mu-grid">${genres.map((g) => {
              const mine = tracks.filter((t) => (t.genres || []).includes(g.id));
              const others = tracks.filter((t) => !(t.genres || []).includes(g.id));
              return `<div class="music-genre-row">
                <canvas class="seal" data-seal="${esc(g.id)}" aria-hidden="true"></canvas><h3>${esc(g.name)}</h3>
                <div class="music-genre-tracks">${mine.length ? mine.map((t) => `<span class="music-chip" data-to="${esc(t.id)}">${esc(t.title || t.id)}${edit ? `<button data-unlink="${esc(t.id)}" data-genre="${esc(g.id)}" aria-label="Stop using ${esc(t.title || t.id)} for ${esc(g.name)}" title="Remove from this genre">×</button>` : ""}</span>`).join("") : '<span class="muted">Generated beat</span>'}
                  ${edit && others.length ? `<select class="genre-select music-link" data-genre="${esc(g.id)}" aria-label="Add a track to ${esc(g.name)}"><option value="">+ Add track</option>${others.map((t) => `<option value="${esc(t.id)}">${esc(t.title || t.id)}</option>`).join("")}</select>` : ""}</div>
              </div>`;
            }).join("") || '<p class="empty">No genres yet. Add them on <a href="#/genres">Genres</a>.</p>'}</div>
              ${tracks.length && genres.length ? `<ol class="mu-ends" aria-hidden="true">${tracks.map((t) => `<li data-end="${esc(t.id)}"><b>${esc(t.title || t.id)}</b><small>${plural(genres.filter((g) => (t.genres || []).includes(g.id)).length, "genre")}</small></li>`).join("")}</ol>` : ""}</div></section>
      ${edit ? `<form class="q-form mu-form" id="music-form" data-guard aria-labelledby="mu-a-h">
            <div class="qf-bed"><div class="card-head"><h2 id="mu-a-h">Add a track</h2></div>
              <div class="qf-files"><div class="qf-sheet"><label class="q-drop"><input type="file" name="file" accept="audio/*,.mp3,.m4a,.wav,.ogg,.aac,.flac,.mp4" required><canvas class="wave" id="music-wave" data-wave="new" data-bpm="0" data-sec="0" aria-hidden="true"></canvas><span id="music-file">Choose an audio file</span><small>MP3, M4A, WAV, or an MP4 with sound</small></label></div>
              <p class="small" id="music-info" hidden></p></div></div>
            <div class="qf-words">
            <label class="field"><span class="small">Name</span><input type="text" name="title" maxlength="80" required placeholder="e.g. Knockout"></label>
            <div class="mu-ticks"><span class="small">Plays for these genres</span>${ticks("g", [])}</div>
            <div class="mu-pair"><label class="field"><span class="small">Mood words (optional, comma between)</span><input type="text" name="moods" placeholder="e.g. punchy, confident"></label>
              <label class="field"><span class="small">Tempo (BPM)</span><input type="number" name="bpm" min="40" max="220" placeholder="auto"></label></div>
            <label class="check"><input type="checkbox" name="rights" required><span>I have the rights to use this track on Instagram</span></label>
            <button class="btn btn-press" type="submit" id="music-save">Add track</button>
            <div class="q-progress" id="music-progress" hidden><div></div><span class="small"></span></div></div>
          </form>` : canPost() ? "" : '<div class="callout plan-note">Your role is <b>viewer</b>, so you can listen to the tracks but not change them.</div>'}</div></div>`);

    const done = (msg) => { bust(); toast(msg); };
    const save = async (t, patch) => api("/api/music/update", { method: "POST", body: { id: t.id, title: t.title || t.id, genres: t.genres || [], moods: t.moods || [], bpm: t.bpm || 0, ...patch } });

    // Play: fetch the locked file, unlock it here, and play it with a jump to the part Reels use.
    page.querySelectorAll("[data-play]").forEach((b) => {
      b.onclick = async () => {
        const t = tracks.find((x) => x.id === b.dataset.play);
        const box = $(`#player-${CSS.escape(t.id)}`);
        if (box.hidden && state.musicLead !== t.id) { state.musicLead = t.id; window.rxtLead?.(t.id); }
        const sign = (el, on) => { el.innerHTML = ""; el.classList.toggle("on", on); if (!on) el.classList.remove("playing"); el.setAttribute("aria-label", `${on ? "Stop" : "Play"} ${(tracks.find((x) => x.id === el.dataset.play) || {}).title || el.dataset.play}`); };
        if (!box.hidden) { box.innerHTML = ""; box.hidden = true; sign(b, false); window.rxtWave?.(); return; }
        page.querySelectorAll(".music-player:not([hidden])").forEach((x) => { x.innerHTML = ""; x.hidden = true; sign(x.closest(".music-item").querySelector("[data-play]"), false); });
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
            ${best !== null ? `<div class="row"><button class="btn-quiet" data-jump="${best}">Play the part Reels use (from ${mmss(best)})</button><span class="muted small">for a 25 s Reel</span></div>` : ""}`;
          box.hidden = false;
          const a = box.querySelector("audio");
          box.querySelector("[data-jump]")?.addEventListener("click", () => { a.currentTime = best; a.play(); });
          window.rxtWave?.();
          a.play().catch(() => {});
          sign(b, true);
        } catch (err) {
          oops(err, 7000);
          sign(b, false);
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
        } catch (err) { oops(err, 6000); b.disabled = false; }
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
        } catch (err) { oops(err, 6000); b.disabled = false; }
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
        } catch (err) { oops(err, 6000); s.disabled = false; s.value = ""; }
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
          await save(t, { title: f.title.value.trim(), genres: [...f.querySelectorAll("input[name=g]:checked")].map((x) => x.value), moods: moodsOf(f.moods.value), bpm: Number(f.bpm.value) || 0 });
          f.classList.remove("dirty");
          done("Track saved");
          location.hash = "#/music";
        } catch (err) { oops(err, 6000); btn.disabled = false; }
      };
    });

    const form = $("#music-form");
    if (!form) return;
    let picked = null; // { buf, ext, seconds, bpm, best }
    form.file.onchange = async () => {
      picked = null;
      const f = form.file.files[0];
      const info = $("#music-info"), wave = $("#music-wave");
      const show = (bpm, sec) => { wave.dataset.bpm = bpm; wave.dataset.sec = sec; window.rxtWave?.(); };
      $("#music-file").textContent = f ? f.name : "Choose an audio file";
      show(0, 0);
      if (!f) { info.hidden = true; return; }
      if (f.size > 45 * 1024 * 1024) { toast("That file is over 45 MB; use a shorter or smaller track", 7000); form.file.value = ""; $("#music-file").textContent = "Choose an audio file"; return; }
      const raw = f.name.toLowerCase().split(".").pop();
      const ext = raw === "mp4" || raw === "m4v" ? "m4a" : raw;
      if (!AUDIO_TYPE[ext]) { toast("Choose an MP3, M4A, WAV, OGG, AAC, FLAC or MP4 file", 6000); form.file.value = ""; $("#music-file").textContent = "Choose an audio file"; return; }
      if (!form.title.value.trim()) form.title.value = f.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim().slice(0, 80);
      info.hidden = false;
      info.innerHTML = '<span class="spinner"></span> Listening to the track…';
      const buf = await f.arrayBuffer();
      try {
        const s = await musicSamples(buf);
        const bpm = musicTempo(s), best = musicBest(s, 25);
        picked = { buf, ext, seconds: Math.round(s.seconds), bpm, best };
        if (bpm && !form.bpm.value) form.bpm.value = bpm;
        show(bpm, Math.round(s.seconds));
        info.textContent = `${mmss(s.seconds)} long${bpm ? ` · about ${bpm} BPM` : ""} · a 25 s Reel would start at ${mmss(best)}.`;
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
        await api("/api/music", { method: "POST", body: { sha, ext: picked.ext, title: form.title.value.trim(), genres: gs, moods: moodsOf(form.moods.value), bpm: Number(form.bpm.value) || 0, seconds: picked.seconds } });
        step(1, "Done");
        form.classList.remove("dirty", "busy");
        done("Track added");
        refresh();
      } catch (err) {
        oops(err, 8000);
        form.classList.remove("busy");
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
    // a style with two looks (Realistic / Cartoonised) is one card; its looks are the folders behind it
    const looks = d.styles || [], styles = looks.filter((x) => !x.lookOf), helpers = d.helpers || [];
    const looksOf = (x) => looks.filter((y) => y.id === x.id || y.lookOf === x.id);
    noteStyles(styles);
    const edit = canPost();
    const plan = planFor(d.slotPlan, localDay(), d.schedule).slots;
    const raw = (p) => `https://raw.githubusercontent.com/${esc(d.repo)}/${esc(d.branch)}/${esc(p)}`;
    const usedIn = (id) => Object.entries(plan).filter(([, v]) => v.format !== "carousel" && (looks.some((y) => y.id === v.style && (y.lookOf || y.id) === id) || (!v.style && id === d.default))).map(([n]) => cap(n));
    const kb = (n) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`);
    const scopeText = (h) => (h.scope === "all" ? "All styles" : h.scope.map(styleName).join(", "));
    const opened = styles.some((x) => x.id === state.styleOpen) ? state.styleOpen : styles.some((x) => x.id === d.default) ? d.default : (styles[0] || {}).id;
    const print = (x) => { const y = looksOf(x).find((z) => z.inUse && z.poster) || looksOf(x).find((z) => z.poster) || x; return y.poster ? `<img src="${raw(y.poster)}" alt="" loading="lazy" decoding="async">` : `<canvas class="seal" data-seal="${esc(x.id)}"></canvas>`; };
    const tick = (x, on, attr, off) => `<label class="st-tick"><input type="checkbox" ${attr} ${on ? "checked" : ""} ${off ? "disabled" : ""}><i aria-hidden="true">${print(x)}</i><span>${esc(x.name)}</span></label>`;
    const madeIn = styles.map((x) => ({ x, n: looksOf(x).reduce((n, y) => n + (y.posts || 0), 0) })).sort((a, b) => b.n - a.n), most = Math.max(1, ...madeIn.map((m) => m.n));
    v.show(`<div class="plan styles room">
      <section class="pl-head"><h1>${styles.length ? `${engraved(styles.length)} <span>Reel ${styles.length === 1 ? "style" : "styles"} to print in</span>` : "<span>Reel styles</span>"}</h1>
        <div class="pl-more"><p>How Reels look. Each style is a Claude skill with visuals only; Claude still makes every Reel from scratch. Helper skills add the story, rules, brand and Blender know-how.</p>
        ${isAdmin() ? '<div class="row"><button class="btn" data-add="style">Add style</button><button class="btn btn-ghost" data-add="helper">Add helper</button></div>' : ""}</div></section>
      <section class="st-fan" style="--n:${styles.length}" aria-label="Your styles">${styles.map((base) => {
        const both = looksOf(base), x = both.find((y) => y.inUse) || base, open = base.id === opened;
        const used = usedIn(base.id), posts = both.reduce((n, y) => n + (y.posts || 0), 0);
        return `<article class="style-card ${base.id === d.default ? "is-default" : ""} ${open ? "open" : ""}" data-style="${esc(base.id)}">
          <button type="button" class="st-spine" aria-expanded="${open}" aria-controls="st-${esc(base.id)}">${print(base)}<span><b>${esc(x.name)}</b>${base.id === d.default ? "<small>Default</small>" : ""}</span></button>
          <div class="st-body" id="st-${esc(base.id)}" ${open ? "" : "inert"}><div class="st-in">
          <div class="style-sample${x.poster ? " has-poster" : ""}" data-sample="${esc(x.sample || "")}" data-poster="${esc(x.poster || "")}">${x.poster ? `<img class="style-poster" src="${raw(x.poster)}" alt="A frame from the ${esc(x.name)} style" loading="lazy">` : ""}${x.sample ? `<button class="style-play" aria-label="Play the sample clip"></button>${x.poster ? "" : '<span class="small muted">Sample clip</span>'}` : (x.poster ? "" : '<span class="small muted">No sample clip yet</span>')}</div>
          <div class="st-say on-paper">
          <h2>${esc(x.name)}</h2>
          <div class="tags">${base.id === d.default ? '<span class="badge good">Default</span>' : ""}<span class="badge">${x.engine === "web3d" ? "Web 3D (old)" : "Blender"}</span>${x.look ? `<span class="badge info">${esc(x.look)}</span>` : ""}</div>
          <p class="style-desc">${esc(x.description || "No description in its SKILL.md.")}</p>
          ${both.length > 1 ? `<div class="look-picks" role="group" aria-label="Look of ${esc(base.name)}">${both.map((y) => `<button type="button" class="look-pick" data-look="${esc(y.id)}" data-look-of="${esc(base.id)}" aria-pressed="${y.inUse}" ${edit ? "" : "disabled"}>${y.poster ? `<img src="${raw(y.poster)}" alt="" loading="lazy">` : ""}<span>${esc(y.look || y.name)}<small>${y.inUse ? "In use" : edit ? "Use this" : "Off"}</small></span></button>`).join("")}</div>` : ""}
          <dl class="st-facts"><div><dt>Slots</dt><dd>${used.length ? esc(used.join(", ")) : "None right now"}</dd></div><div><dt>Genres that ask for it</dt><dd>${esc((d.genres || []).filter((g) => ((d.genreStyles || {})[g.id] || []).includes(base.id)).map((g) => g.name).join(", ") || "None")}</dd></div><div><dt>Rotation</dt><dd>${(d.rotation || []).includes(base.id) ? (d.rotate ? "Takes its turn" : "Ticked, but Rotate is off") : "Not ticked"}</dd></div><div><dt>${posts === 1 ? "Post" : "Posts"} made in it</dt><dd>${posts ? engraved(posts) : "None yet"}</dd></div></dl>
          <p class="st-file">${x.files} file${x.files > 1 ? "s" : ""} · ${kb(x.size)} · <code>reel_styles/${esc(x.id)}/</code>${x.id === "photorealism" ? ' · <a href="#/places">See its places</a>' : ""}</p>
          ${edit ? `<div class="row">${base.id === d.default ? "" : `<button class="btn" data-default="${esc(base.id)}">Set as default</button>`}
            <a class="btn-quiet" href="https://github.com/${esc(d.repo)}/tree/${esc(d.branch)}/reel_styles/${esc(x.id)}" target="_blank" rel="noopener noreferrer">Open in GitHub</a>
            ${base.id === d.default ? "" : `<button class="btn-quiet" data-del-style="${esc(base.id)}">Delete</button>`}</div>` : ""}</div></div></div>
        </article>`;
      }).join("") || '<p class="empty">No styles yet.</p>'}</section>
      <div class="st-floor">
      <section class="st-made on-paper" aria-labelledby="made-h"><h2 id="made-h">Posts made in each style</h2><ul>${madeIn.map(({ x, n }) => `<li class="${x.id === d.default ? "is-default" : ""}"><span>${esc(x.name)}</span><i style="--w:${(n / most).toFixed(3)}" aria-hidden="true"></i><b>${n}</b></li>`).join("")}</ul></section>
      <section class="st-rotate" id="rotate-card" aria-labelledby="rot-h">
        <div class="st-rot-say"><h2 id="rot-h">Rotate styles</h2>
          <label class="switch"><input type="checkbox" id="rotate-on" ${d.rotate ? "checked" : ""} ${edit ? "" : "disabled"} aria-label="Rotate styles"><span class="switch-ui" aria-hidden="true"></span><b>${d.rotate ? "On" : "Off"}</b></label>
          <p>When on, each Reel takes the next ticked style in turn, instead of the default. A slot or a single post that picks a style still wins.</p></div>
        <div class="st-ticks">${styles.map((x) => tick(x, (d.rotation || []).includes(x.id), `data-rot="${esc(x.id)}"`, !edit)).join("")}
          ${edit ? '<button class="btn" id="rotate-save" hidden>Save</button>' : ""}</div>
      </section></div>
      <div class="st-papers"><section class="pl-sheet on-paper" id="genre-style-card" aria-labelledby="gs-h"><div class="sec-head"><h2 id="gs-h">Styles per genre</h2><p class="muted">Optional</p></div>
        <p class="pl-fine">Open a genre and tick its styles. One style: its Reels always use it. Two or more: its Reels shuffle between them, never the same one twice in a row. None: it ${d.rotate ? "rotates through the ticked styles above" : "uses the default style"}. A slot or a single post that picks a style still wins.</p>
        ${(d.genres || []).length ? `<div class="genre-style-list">${d.genres.map((g) => {
          const cur = (d.genreStyles || {})[g.id] || [];
          return `<details class="genre-style-row" data-genre-style="${esc(g.id)}">
            <summary><canvas class="seal" data-seal="${esc(g.id)}" aria-hidden="true"></canvas><span class="genre-style-name">${esc(g.name)}</span><span class="genre-style-now">${cur.length ? `${cur.length > 1 ? "<b>Shuffle</b> " : ""}${esc(cur.map(styleName).join(", "))}` : d.rotate ? "Rotate" : "Default style"}</span></summary>
            <div class="st-ticks scope-ticks">${styles.map((x) => tick(x, cur.includes(x.id), `value="${esc(x.id)}"`, !edit)).join("")}</div>
            ${edit ? '<div class="genre-style-save" hidden><span class="muted"></span><button class="btn">Save</button></div>' : ""}
          </details>`;
        }).join("")}</div>` : '<p class="empty">No genres yet. Add them on <a href="#/genres">Genres</a>.</p>'}
      </section>
      <section class="st-help on-paper" aria-labelledby="hs-h"><div class="sec-head"><h2 id="hs-h">Helper skills</h2><p class="muted">Added to the styles ticked for each</p></div>
        ${helpers.map((h) => `<article class="helper-item" data-helper="${esc(h.id)}">
          <div><h3>${esc(h.name)}</h3><p class="data">${esc(scopeText(h))}</p></div>
          <div><p>${esc(h.description)}</p>
          <div class="scope-ticks">
            <label class="check-inline"><input type="checkbox" data-scope-all ${h.scope === "all" ? "checked" : ""} ${edit ? "" : "disabled"}> All styles</label>
            ${styles.filter((x) => x.engine === "blender").map((x) => `<label class="check-inline"><input type="checkbox" data-scope="${esc(x.id)}" ${h.scope === "all" || h.scope.includes(x.id) ? "checked" : ""} ${h.scope === "all" || !edit ? "disabled" : ""}> ${esc(x.name)}</label>`).join("")}
            ${edit ? '<button class="btn btn-sm" data-save-scope hidden>Save</button>' : ""}
          </div></div>
          ${edit ? `<div class="row"><a class="btn-quiet" href="https://github.com/${esc(d.repo)}/blob/${esc(d.branch)}/reel_helpers/${esc(h.id)}/SKILL.md" target="_blank" rel="noopener noreferrer">Open</a><button class="btn-quiet" data-del-helper="${esc(h.id)}">Delete</button></div>` : ""}
        </article>`).join("") || '<p class="empty">No helper skills yet.</p>'}
        <p class="pl-fine">Helpers go with Blender styles. The old web 3D style keeps its own playbook (reel3d/DIRECTOR.md).</p>
      </section></div>
      <section class="know" aria-labelledby="know-h"><h2 id="know-h">How styles work</h2>
        <ul>
          <li>The <b>default</b> style makes every Reel, unless a slot on <a href="#/slots">Slots</a> or one post on <a href="#/new">New post</a> picks another. It stays the default until you change it.</li>
          <li>Cinematic Real, Coin Noir, 3D Coin City, Retro 90s TV and Inked Cutout Diorama come in two looks, <b>Realistic</b> and <b>Cartoonised</b>. The one in use is what the default, Rotate and Styles per genre give you. On New post, Slots and a remake you can pick either look for that Reel.</li>
          <li>Turn on <b>Rotate styles</b> to make each Reel in the next ticked style instead, so the look changes every post.</li>
          <li>Under <b>Styles per genre</b> you can give a genre one style, or several to shuffle between (optional). Genres with none keep rotating, and these styles still take their turn for them.</li>
          <li>A style is a Claude skill: a <code>SKILL.md</code> with a name and description in its front matter, plus any scripts, fonts or images it needs. Add one from a SKILL.md, a skill folder or a .zip / .skill file. Put <code>engine: web3d</code> in the front matter only for the old browser style; everything else is Blender.</li>
          <li>Styles hold <b>visuals only</b>. Story, wording and the money rules live in the helper skills, so every style follows them.</li>
          <li>Add a <code>sample.mp4</code> to a style's folder to show a clip on its card, and a <code>poster.jpg</code> to show one frame on the card before it plays.</li>
          <li>On <a href="#/posts">Posts</a>, open a Reel and press <b>Remake in another style</b> to make the same Reel again with a new look.</li>
        </ul></section></div>`);
    page.querySelectorAll(".st-spine").forEach((b) => {
      b.onclick = () => {
        const card = b.closest(".style-card"), phone = window.matchMedia("(max-width: 900px)").matches, was = card.classList.contains("open");
        page.querySelectorAll(".style-card").forEach((c) => {
          const on = c === card && !(phone && was);
          c.classList.toggle("open", on); c.querySelector(".st-spine").setAttribute("aria-expanded", on); c.querySelector(".st-body").inert = !on;
          if (!on) c.querySelectorAll("video").forEach((m) => m.pause());
        });
        state.styleOpen = card.dataset.style;
        window.rxtVeil?.(card);
      };
    });
    page.querySelectorAll(".st-spine img, .st-tick img").forEach((img) => { img.onerror = () => img.remove(); });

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
        try { await api("/api/styles/default", { method: "POST", body: { id: x.id } }); after(`${x.name} is the default style`); } catch (e) { oops(e, 6000); b.disabled = false; }
      };
    });
    page.querySelectorAll('[data-look][aria-pressed="false"]').forEach((b) => {
      b.onclick = async () => {
        const base = styles.find((y) => y.id === b.dataset.lookOf), y = looks.find((z) => z.id === b.dataset.look);
        page.querySelectorAll("[data-look]").forEach((z) => { z.disabled = true; });
        try { await api("/api/styles/look", { method: "POST", body: { id: base.id, look: y.id } }); after(`${base.name} Reels are now ${y.look || y.name}`); }
        catch (e) { toast(e.message, 6000); page.querySelectorAll("[data-look]").forEach((z) => { z.disabled = false; }); }
      };
    });
    const rotOn = page.querySelector("#rotate-on"), rotSave = page.querySelector("#rotate-save");
    if (rotOn && rotSave) {
      const show = () => { rotSave.hidden = false; };
      rotOn.onchange = show;
      page.querySelectorAll("[data-rot]").forEach((t) => { t.onchange = show; });
      rotSave.onclick = async () => {
        const ids = [...page.querySelectorAll("[data-rot]")].filter((t) => t.checked).map((t) => t.dataset.rot);
        if (rotOn.checked && ids.length < 2) return toast("Tick at least two styles to rotate", 5000);
        rotSave.disabled = true;
        try { await api("/api/styles/rotate", { method: "POST", body: { on: rotOn.checked, ids } }); after(rotOn.checked ? "Rotate is on: each Reel takes the next style" : "Rotate is off: Reels use the default style"); }
        catch (e) { oops(e, 6000); rotSave.disabled = false; }
      };
    }
    page.querySelectorAll("[data-genre-style]").forEach((row) => {
      const g = (d.genres || []).find((x) => x.id === row.dataset.genreStyle);
      const ticks = [...row.querySelectorAll("input")], bar = row.querySelector(".genre-style-save");
      if (!bar) return;
      const btn = bar.querySelector("button");
      const picked = () => ticks.filter((t) => t.checked).map((t) => t.value);
      const says = (n) => (n > 1 ? `Shuffles between ${n} styles` : n ? "Always this style" : d.rotate ? "No fixed style (rotate)" : "No fixed style (default)");
      ticks.forEach((t) => {
        t.onchange = () => {
          bar.hidden = ticks.every((x) => x.checked === x.defaultChecked);
          bar.firstElementChild.textContent = says(picked().length);
        };
      });
      btn.onclick = async () => {
        const ids = picked();
        btn.disabled = true;
        try {
          await api("/api/styles/genre", { method: "POST", body: { genre: g.id, styles: ids } });
          after(ids.length > 1 ? `${g.name} Reels now shuffle between ${ids.length} styles` : ids.length ? `${g.name} Reels now use ${styleName(ids[0])}` : `${g.name} has no fixed style now`);
        } catch (e) { oops(e, 6000); btn.disabled = false; }
      };
    });
    const del = (kind, id) => async (ev) => {
      const list = kind === "style" ? styles : helpers;
      const x = list.find((y) => y.id === id);
      if (!(await confirmBox({ title: `Delete “${x.name}”?`, body: `<p>${kind === "style" ? `Reels stop using this style${looksOf(x).length > 1 ? " (both its looks go)" : ""}. Slots set to it use the default style instead.` : "Styles stop getting this helper."}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: `Delete ${kind}`, danger: true }))) return;
      ev.target.disabled = true;
      try { await api("/api/styles/delete", { method: "POST", body: { kind, id } }); after(`${cap(kind)} deleted`); } catch (e) { oops(e, 6000); ev.target.disabled = false; }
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
        try { await api("/api/helpers/scope", { method: "POST", body: { id: row.dataset.helper, scope } }); after("Saved"); } catch (e) { oops(e, 6000); save.disabled = false; }
      };
    });
    page.querySelectorAll("[data-add]").forEach((b) => { b.onclick = () => addSkill(b.dataset.add, styles); });
  };

  // + Add style / + Add helper: a SKILL.md, a whole skill folder, or a .zip / .skill (a zip). Unpacked
  // here; every file but SKILL.md goes up as a blob first (the same upload as the Queue).
  function addSkill(kind, styles) {
    openModal(`<h2 id="modal-title">Add a ${kind === "style" ? "Reel style" : "helper skill"}</h2>
      <form class="stack" id="skill-form" style="gap:12px">
        <p class="muted small">${kind === "style" ? "A style is a Claude skill that sets only how Reels look: no story or content." : "A helper skill is added to the styles you tick, on top of their own skill."} Choose a <b>SKILL.md</b>, a <b>.zip / .skill</b> file, or a whole skill <b>folder</b>.</p>
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <label class="btn btn-ghost"><input type="file" id="sk-files" accept=".md,.zip,.skill" multiple class="sr-only">Choose files</label>
          <label class="btn btn-ghost"><input type="file" id="sk-folder" webkitdirectory multiple class="sr-only">Choose a folder</label>
        </div>
        <div id="sk-list" class="small muted">Nothing chosen yet.</div>
        ${kind === "helper" ? `<fieldset><legend>Used by</legend><label class="check-inline"><input type="checkbox" id="sk-all" checked> All styles</label>
          ${styles.filter((x) => x.engine === "blender").map((x) => `<label class="check-inline"><input type="checkbox" data-scope="${esc(x.id)}" checked disabled> ${esc(x.name)}</label>`).join("")}</fieldset>` : ""}
        <div class="row" style="justify-content:flex-end;gap:8px"><button class="btn btn-ghost" type="button" data-act="no">Cancel</button><button class="btn" type="submit" id="sk-go" disabled>Add ${kind}</button></div>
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
          oops(err, 6000); busy = false; go.disabled = false; go.textContent = `Add ${kind}`;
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

  // ---------------------------------------------------------------- Ready-made places

  // The places Photorealism Reels are filmed in (Harish, 2026-12-30: a page with every one, so he sees each night's new ones by himself).
  // The nightly run "New place" writes the list and a picture of every spot into the repo (photo_places.py), so nothing changes here for a new one.
  pages.places = async function (v) {
    const d = await cached("/api/places", 60);
    const all = d.places || [], kinds = d.types || [], missing = kinds.filter((k) => !k.places);
    const src = (spot) => `https://raw.githubusercontent.com/${d.repo}/${d.branch}/reel_styles/photorealism/places/${spot.picture}`;
    const kind = (p) => cap((kinds.find((k) => k.id === p.type) || {}).name || "");
    const latest = all.reduce((m, p) => (p.made > m ? p.made : m), "");
    const isNew = (p) => p.made === latest && latest >= localDay(Date.now() - 2 * 86400e3);     // "new" wears off when no newer one comes
    const WHERE = { "": ["All", () => true], in: ["Indoors", (p) => p.indoors], out: ["Outdoors", (p) => !p.indoors], night: ["Night", (p) => p.dark] };
    const q = query(), ui = { where: WHERE[q.get("where")] ? q.get("where") : "", kind: kinds.some((k) => k.id === q.get("kind") && k.places) ? q.get("kind") : "" };
    v.show(`<div class="places-page">
      <section class="pc-head"><div class="pc-say"><h1>${all.length ? `${engraved(all.length)} <span>${all.length === 1 ? "place" : "places"} to film in</span>` : "<span>Places to film in</span>"}</h1>
        <p>For Reels in the Photorealism style. New ones are made every night and show up here.</p></div>
        <i class="pc-view" aria-hidden="true"></i></section>
      <div class="filters po-find">
        <div class="choices" id="pc-where" role="radiogroup" aria-label="Which places">${Object.entries(WHERE).map(([k, [l]]) => `<label class="choice"><input type="radio" name="pc-where" value="${k}" ${ui.where === k ? "checked" : ""}><span>${l}</span></label>`).join("")}</div>
        <select id="pc-kind" aria-label="Kind of place"><option value="">Every kind of place</option>${kinds.filter((k) => k.places).map((k) => `<option value="${esc(k.id)}" ${ui.kind === k.id ? "selected" : ""}>${esc(cap(k.name))}</option>`).join("")}</select>
        <span class="muted small" id="found" role="status"></span>
      </div>
      <section class="pc-table room" aria-label="The places"><div class="pc-cards" id="grid"></div></section>
      ${kinds.length ? `<section class="pc-kinds" aria-labelledby="kinds-h"><div><h2 id="kinds-h">${kinds.length} kinds of place</h2>
        <p>The machine shuffles them, so it is another kind every time. ${missing.length ? "It makes three places a night until every kind has one, then one a night." : "Every kind has a place now, so it makes one new place a night."} For each Reel, Claude picks the place that fits its story.</p></div>
        <ul>${kinds.map((k) => `<li><button type="button" data-kind="${esc(k.id)}" ${k.places ? "" : "disabled"}><b>${k.places || "–"}</b><span>${esc(cap(k.name))}${k.places ? "" : "<small>Still to come</small>"}</span></button></li>`).join("")}</ul></section>` : ""}</div>`);
    const grid = $("#grid");
    let list = all;
    const draw = () => {
      list = all.filter((p) => WHERE[ui.where][1](p) && (!ui.kind || p.type === ui.kind));
      $("#found").innerHTML = ui.where || ui.kind ? `${plural(list.length, "place")} <button class="linkish" id="pc-clear">Show all</button>` : "";
      if ($("#pc-clear")) $("#pc-clear").onclick = () => set({ where: "", kind: "" });
      grid.innerHTML = list.map((p, i) => {
        const big = !i && list.length > 4, pic = src(p.spots[0]), day = String(p.made || "");
        return `<button class="pc-card${big ? " is-big" : ""}" data-place="${esc(p.id)}"><span class="pc-pic">${big ? `<img class="in" src="${esc(pic)}" alt="" decoding="async">` : thumbs.img(pic)}
          ${isNew(p) ? `<i class="pmark"><b>New</b>${esc(fmtDate(`${day}T06:30:00Z`, false))}</i>` : ""}</span>
          <span class="pc-name"><b>${esc(p.title)}</b><small>${esc(kind(p))} ${p.spots.length > 1 ? `<span>${p.spots.length} spots</span>` : ""}</small></span></button>`;
      }).join("") || `<p class="empty">${all.length ? "No place like that yet." : "The list of places could not be found."}</p>`;
      thumbs.watch(grid);
      grid.querySelectorAll(".pc-card").forEach((b) => { b.onclick = () => look(list.find((p) => p.id === b.dataset.place), list); });
    };
    const set = (to) => {
      Object.assign(ui, to);
      const p = new URLSearchParams(Object.entries(ui).filter(([, x]) => x));
      here = `#/places${p.toString() ? `?${p}` : ""}`;
      history.replaceState(null, "", here);
      page.querySelector(`#pc-where input[value="${ui.where}"]`).checked = true;
      $("#pc-kind").value = ui.kind;
      draw();
    };
    $("#pc-where").onchange = (e) => set({ where: e.target.value });
    $("#pc-kind").onchange = (e) => set({ kind: e.target.value });
    page.querySelectorAll("[data-kind]").forEach((b) => { b.onclick = () => { set({ where: "", kind: b.dataset.kind }); page.querySelector(".po-find").scrollIntoView({ block: "start", behavior: "smooth" }); }; });
    draw();

    // One place up close: from spot to spot, and at the last one on to the next place. A tap on the picture fills the screen with it.
    function look(p, among) {
      let at = 0, strip = null;
      openModal(`<div class="detail pw pc-look"><div class="viewer">
          <div class="post-nav"><button data-go="-1">Newer</button><span></span><button data-go="1">Older</button></div>
          <div class="frame-wrap"><div class="frame reel" id="frame"><img alt="" decoding="async"></div><span class="slide-count"></span></div>
          <div class="pw-turn"><button class="nav-arrow prev" data-step="-1" aria-label="Previous spot">‹</button><div class="strip"></div><button class="nav-arrow next" data-step="1" aria-label="Next spot">›</button></div>
        </div><div class="pw-say"></div></div>`, (el) => {
        const $$ = (s) => el.querySelector(s), img = $$("#frame img");
        img.onload = img.onerror = () => img.classList.remove("wait");
        const go = (n) => { const to = among[among.indexOf(p) + n]; if (to) { p = to; at = 0; fill(); } };
        const turn = (n) => {
          if (p.spots[at + n]) at += n;
          else { const to = among[among.indexOf(p) + n]; if (!to) return; p = to; at = n < 0 ? p.spots.length - 1 : 0; }
          fill();
        };
        function fill() {
          const i = among.indexOf(p), s = p.spots[at], n = p.spots.length;
          $$(".post-nav").hidden = among.length < 2;
          $$(".post-nav span").textContent = `${i + 1} of ${among.length}`;
          el.querySelectorAll("[data-go]").forEach((b) => { b.disabled = !among[i + Number(b.dataset.go)]; });
          if (img.src !== src(s)) { img.classList.add("wait"); img.src = src(s); }
          img.alt = `${p.title}: ${s.about}`;
          $$(".slide-count").hidden = $$(".pw-turn").hidden = n < 2;
          $$(".slide-count").textContent = `${at + 1} / ${n}`;
          if (strip !== p) {
            strip = p;
            $$(".strip").innerHTML = p.spots.map((x, k) => `<button data-i="${k}" aria-label="Spot ${k + 1}">${thumbs.img(src(x))}</button>`).join("");
            thumbs.watch($$(".strip"));
            el.querySelectorAll(".strip button").forEach((b) => { b.onclick = () => { at = Number(b.dataset.i); fill(); }; });
          }
          el.querySelectorAll(".strip button").forEach((b, k) => b.classList.toggle("on", k === at));
          $$(".pw-say").innerHTML = `<h2 id="modal-title">${esc(p.title)}</h2>
            <div class="tags">${isNew(p) ? '<span class="badge info">New</span>' : ""}<span class="badge">${esc(kind(p) || "Place")}</span><span class="badge">${p.indoors ? "Indoors" : "Outdoors"}</span>${p.dark ? '<span class="badge">Night</span>' : ""}</div>
            <p>${esc(cap(p.about))}${/[.!]$/.test(p.about) ? "" : "."}</p>
            ${canPost() ? '<div class="pw-do pc-do"><button class="btn" id="pc-here">Make a Reel here</button></div>' : ""}
            <dl class="kv"><dt>Behind the buddy</dt><dd>${esc(cap(s.about))}</dd>
              <dt>Made</dt><dd>${p.made ? esc(dayLabel(p.made)) : "Built by hand in 3D"}</dd>
              ${p.photo ? `<dt>Photo</dt><dd><a href="${esc(p.photo.page)}" target="_blank" rel="noopener noreferrer">${esc(p.photo.by.join(", ") || "Poly Haven")}</a>${p.photo.by.length ? ", Poly Haven" : ""}</dd>` : ""}
              ${p.credit ? `<dt>Credit</dt><dd>${esc(p.credit)}</dd>` : ""}</dl>`;
          if ($$("#pc-here")) $$("#pc-here").onclick = async (e) => {
            const b = e.currentTarget, was = b.textContent;
            b.disabled = true;
            b.innerHTML = '<span class="spinner"></span> One moment…';
            await makeHere(p, () => look(p, among));
            b.disabled = false;
            b.textContent = was;
          };
          [p.spots[at + 1], (among[i + 1] || {}).spots?.[0]].forEach((x) => { if (x) new Image().src = src(x); });   // the next ones are there before you swipe
        }
        el.querySelectorAll("[data-go]").forEach((b) => { b.onclick = () => go(Number(b.dataset.go)); });
        el.querySelectorAll("[data-step]").forEach((b) => { b.onclick = () => { at = (at + Number(b.dataset.step) + p.spots.length) % p.spots.length; fill(); }; });
        $$("#frame").onclick = () => $$(".pc-look").classList.toggle("whole");
        fill();
        turning(el, turn);
      });
    }

    // "Make a Reel here" (Harish, 2026-12-30): a new Reel that happens in this place. Slots and daily limits work as on New post.
    async function makeHere(p, back) {
      let o, s;
      try { [o, s] = await Promise.all([cached("/api/overview", 15), cached("/api/slots", 15)]); } catch (e) { oops(e, 6000); return; }
      noteGenres(s.genres || []);
      setOffset(o.schedule.utc_offset);
      const genres = (s.genres || []).filter((g) => g.id !== "viral-trend");                    // a recreated trend brings its own places
      openModal(`<form class="pc-make">
          <div class="pc-make-top">${thumbs.img(src(p.spots[0]))}<div><h2 id="modal-title">A Reel in “${esc(p.title)}”</h2>
            <p>Claude writes a new story that happens here. It uses about one Reel's worth of your Claude plan.</p></div></div>
          <label class="field"><span class="small">Genre</span><select name="genre"><option value="auto">The next one in turn</option>${genres.map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select></label>
          <label class="field"><span class="small">Slot</span><select name="slot"><option value="next">Next open slot</option>${Object.entries(o.schedule.slots || {}).map(([n, w]) => `<option value="${esc(n)}">${esc(cap(n))}, ${esc(w.window[0])} to ${esc(w.window[1])}</option>`).join("")}</select></label>
          <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits (${o.schedule.max_per_day || 3} posts a day, one per slot).</span></span></label>
          <div id="pc-will" aria-live="polite"></div>
          <div class="pc-make-go"><button class="btn btn-ghost" type="button" data-act="no">Back</button><button class="btn" type="submit">Make the Reel</button></div>
        </form>`, (el) => {
        const f = el.querySelector("form"), go = f.querySelector('[type="submit"]');
        const ask = () => ({ slot: f.slot.value, format: "reel", force: f.force.checked, genre: f.genre.value, style: "photorealism", place: p.id });
        const tell = () => {
          const w = predict(o, ask()), more = [...w.warnings.filter((x) => !x.startsWith('"Post anyway"')), w.line].filter(Boolean);
          el.querySelector("#pc-will").innerHTML = `<div class="callout${w.runs ? "" : " warn"}"><strong>${w.runs ? "What will happen" : "Nothing will be posted"}</strong><p>${esc(w.why)}${w.runs ? ` It usually takes 1.5 to 2.5 hours${w.publishes ? " and then goes to Instagram by itself." : ". Then it waits on the Overview for your yes."}` : ""}</p>
            ${more.length ? `<ul>${more.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}</div>`;
          go.disabled = !w.runs;
        };
        f.onchange = tell;
        tell();
        el.querySelector('[data-act="no"]').onclick = back;
        f.onsubmit = async (e) => {
          e.preventDefault();
          go.disabled = true;
          go.innerHTML = '<span class="spinner"></span> Starting…';
          try {
            const res = await api("/api/trigger", { method: "POST", body: ask() });
            closeModal();
            bust();
            location.hash = `#/runs?watch=calendar&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
          } catch (err) {
            oops(err, 7000);
            go.textContent = "Make the Reel";
            tell();
          }
        };
      });
    }
  };

  // ---------------------------------------------------------------- Slots (the slot plan)

  // How many slots run a day and what each one posts (format and content type). Saved to
  // queue/days.json under the day it starts; it carries on to every day after that until the next
  // change. The bot reads it in slots.py (Harish, 2026-12-01).
  pages.slots = async function (v) {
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
    const short = (v, n) => planText(v, d.reels, n).replace(/ \(usually a (Reel|carousel)\)/, "");
    const kindOf = (v) => (!v ? "off" : v.format === "reel" ? "reel" : v.format === "carousel" ? "still" : "auto");
    const whenText = (x) => (x === day0 ? "today" : x === addDays(day0, 1) ? "tomorrow" : `${weekday(x)} ${dayLabel(x)}`);
    const slotBox = (name) => {
      const v = current.slots[name];
      const w = s.slots[name].window;
      return `<fieldset class="slot-edit on-paper ${v ? "" : "is-off"}" data-slot="${esc(name)}" data-a="${hmToMin(w[0])}" data-b="${hmToMin(w[1])}">
        <legend class="sr-only">${esc(cap(name))} slot</legend>
        <label class="switch"><input type="checkbox" name="on-${esc(name)}" ${v ? "checked" : ""} ${dis}><span class="switch-ui" aria-hidden="true"></span>
          <span class="sl-name"><b>${esc(cap(name))}</b> <span class="data">${esc(w[0])}–${esc(w[1])} ${tzLabel()}</span></span></label>
        <div class="sl-plate" aria-hidden="true"><i class="fn ${kindOf(v)}"></i><span class="eng" data-t="OFF">OFF</span></div>
        <p class="slot-was" hidden></p>
        <div class="slot-edit-body">
          <div class="choices">${["auto", "reel", "carousel"].map((f) => `<label class="choice"><input type="radio" name="fmt-${esc(name)}" value="${f}" ${(v ? v.format : "auto") === f ? "checked" : ""} ${dis}><span>${esc(FORMAT_LABEL[f])}<small>${f === "auto" ? ((d.reels.slots || []).includes(name) ? "usually a Reel" : "usually a carousel") : f === "reel" ? "made by Claude" : "7 slides"}</small></span></label>`).join("")}</div>
          <div class="slot-picks">
            <label class="field genre-field"><span class="small">Reel genre</span><select name="genre-${esc(name)}" ${dis || (genres.length ? "" : "disabled")}>${genreOpts(v && v.genre)}</select></label>
            <label class="field style-field"><span class="small">Reel style</span><select name="style-${esc(name)}" ${dis}>${styleOpts(v && v.style)}</select></label>
            <label class="field type-field"><span class="small">Content type</span><select name="type-${esc(name)}" ${dis}>${typeOpts(v && v.format !== "reel" ? v.type : "auto")}</select></label>
          </div>
          ${edit && names.length > 1 ? `<button type="button" class="btn-quiet slot-copy" data-copy="${esc(name)}">Use this for the other slots too</button>` : ""}
        </div>
      </fieldset>`;
    };
    v.show(`<div class="plan slots">
      <section class="pl-head"><h1>Daily slots</h1>
        <p class="sl-lead">Choose how many posts go out a day and what each slot posts. A change carries on every day after it, until you change it again.</p></section>
      <form id="slots-form" data-guard>
        <section class="sl-sheet" id="slots-day" aria-label="The day you are planning">
          <div id="slots-track"></div>
          <div class="sd"><div class="sd-face" id="slots-dial" aria-hidden="true">${(d.published || []).filter((p) => p.at).map((p, i, l) => `<i class="sd-dot" style="--m:${localMinutes(new Date(p.at))};--i:${i};--n:${l.length}" data-tip="${esc(`<b>${localHM(p.at)}</b> ${esc(dayLabel(whereDay(p)))}<br>${esc(p.topic)}`)}"></i>`).join("")}<b class="sd-hand" style="--m:${localMinutes()}"></b></div>
            <div class="sl-count"><h2 id="slots-count" aria-live="polite"></h2></div>
            ${(d.published || []).some((p) => p.at) ? `<p class="sd-key"><i class="sd-dot"></i>Red dots: when the last ${plural((d.published || []).filter((p) => p.at).length, "post")} went out</p>` : ""}</div>
          <div class="sl-coupons" style="--n:${names.length}">${names.map(slotBox).join("")}</div>
          <p class="pl-fine">${genres.length ? 'A genre is what a Reel is about: Claude follows its prompt and invents a new one each time. <a href="#/genres">Edit genres</a>.' : 'No genres yet, so Claude invents freely. <a href="#/genres">Add a genre</a>.'} A style is how it looks. <a href="#/styles">See styles</a>.</p>
        </section>
        <div class="sl-save">
          <fieldset class="slot-start"><legend>When does it start?</legend><div class="choices">
            <label class="choice"><input type="radio" name="start" value="today" ${dis}><span>Today<small>${esc(fmtDate(`${day0}T06:30:00Z`, false))}</small></span></label>
            <label class="choice"><input type="radio" name="start" value="tomorrow" ${dis}><span>Tomorrow<small>${esc(fmtDate(`${addDays(day0, 1)}T06:30:00Z`, false))}</small></span></label>
            <label class="choice"><input type="radio" name="start" value="date" ${dis}><span>Another day<small id="slots-other">pick a date</small></span></label>
            <input type="date" id="slots-date" class="slots-date" aria-label="Day the change starts" min="${day0}" value="${addDays(day0, 2)}" ${dis} hidden></div></fieldset>
          ${edit ? '<div class="form-bar"><p id="slots-line" aria-live="polite"></p><button class="btn btn-ghost" type="button" id="slots-undo" hidden>Undo</button><button class="btn" type="submit" id="slots-save">Save slots</button></div>' : '<p class="sl-view">Your role is <b>viewer</b>, so you can see the slot plan but not change it.</p>'}
        </div>
      </form>
      <section class="pl-sheet" aria-labelledby="sl-week-h"><div class="sec-head"><h2 id="sl-week-h">Next 14 days</h2><p class="muted" id="slots-as"></p></div><div id="slots-week"></div>
        <p class="keys"><span><i class="fn reel"></i>Reel</span><span><i class="fn still"></i>Carousel</span><span><i class="fn auto"></i>Bot decides</span><span><i class="fn off"></i>Off</span></p></section>
      <div class="sl-foot">
        ${upcoming.length ? `<section aria-labelledby="sl-next-h"><h2 id="sl-next-h">Changes coming up</h2>${upcoming.map((x) => {
            const pl = cleanPlan(d.slotPlan.from[x], s) || {}, when = new Date(`${x}T06:30:00Z`);
            return `<div class="slot-next"><span class="q-stub"><span>From ${esc(weekday(x))}</span><span class="eng" data-t="${when.getUTCDate()}">${when.getUTCDate()}</span><span>${esc(when.toLocaleDateString("en-GB", { month: "long", timeZone: "UTC" }))}</span></span><div><b>${plural(Object.keys(pl).length, "slot")}</b><p>${esc(Object.entries(pl).map(([n, y]) => `${cap(n)} (${short(y, n)})`).join(", ") || "no posts")}</p>
              ${edit ? `<div class="row"><button class="btn-quiet" type="button" data-load="${esc(x)}">Edit</button><button class="btn-quiet" type="button" data-cancel="${esc(x)}">Cancel</button></div>` : ""}</div></div>`;
          }).join("")}</section>` : ""}
        <section id="slots-what"></section>
      </div></div>`);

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
    // Put a plan into the form (another slot's settings, or a change that is coming up).
    const fill = (n, x) => {
      form[`on-${n}`].checked = !!x;
      if (!x) return;
      form[`fmt-${n}`].value = x.format;
      [["type", x.type], ["genre", x.genre], ["style", x.style]].forEach(([k, val]) => {
        const f = form[`${k}-${n}`];
        f.value = val || "auto";
        if (f.selectedIndex < 0) f.value = "auto";
      });
    };
    const posted = new Set((d.published || []).filter((p) => whereDay(p) === day0).map((p) => whereSlot(p, s)));
    // A slot as the bot reads it, so two plans can be compared (a Reel's content type, say, changes nothing).
    const same = (a, b) => { const key = (x) => (!x ? "off" : [x.format, x.format === "reel" ? "" : x.type, x.format === "carousel" ? "" : `${x.genre || ""}/${x.style || ""}`].join("|")); return key(a) === key(b); };

    // A calendar cell: what it makes, and under it the genre, style or type if one is picked.
    const cell = (x) => { if (!x) return "<b>Off</b>"; const [what, ...more] = short(x).split(" · "); return `<b>${esc(what)}</b>${more.length ? `<small>${esc(more.join(" · "))}</small>` : ""}`; };

    function week(plan, start) {
      let any = false;
      $("#slots-week").innerHTML = sheet14(names, day0, (day, n) => {
        const saved = planFor(d.slotPlan, day, s).slots, next = start && day >= start ? plan : saved;
        const gone = day === day0 && (posted.has(n) || localMinutes() >= hmToMin(s.slots[n].window[1]));
        if (gone) { const p = (d.published || []).find((e) => whereDay(e) === day0 && whereSlot(e, s) === n); return `<span class="wk-cell gone">${posted.has(n) ? `<i class="fn ${p && p.format !== "reel" ? "still" : "reel"} done"></i><b>Posted</b>` : saved[n] ? '<i class="fn miss"></i><b>Closed</b>' : '<i class="fn off"></i><b>Off</b>'}</span>`; }
        const diff = !same(saved[n], next[n]);
        any = any || diff;
        return `<span class="wk-cell${diff ? " is-new" : ""}"><i class="fn ${kindOf(next[n])}"></i>${cell(next[n])}</span>`;
      });
      $("#slots-as").textContent = any ? "Ringed in red: changes when you save." : "As saved.";
    }

    function explain() {
      const { plan, start } = read();
      const n = Object.keys(plan).length;
      const base = planFor(d.slotPlan, start || day0, s).slots;   // what would run on that day without this change
      const changed = names.filter((x) => !same(plan[x], base[x]));
      const head = n ? `${engraved(n)} <span>${n === 1 ? "post" : "posts"} a day</span>` : "<span>No posts. The bot stays quiet until you switch a slot back on.</span>";
      if ($("#slots-count").dataset.n !== String(n)) { $("#slots-count").dataset.n = n; $("#slots-count").innerHTML = head; }
      $("#slots-track").innerHTML = dayTrack(s, (x) => ({ cls: kindOf(plan[x]), text: plan[x] ? (plan[x].format === "auto" ? "Bot decides" : FORMAT_LABEL[plan[x].format]) : "Off" }));
      names.forEach((x) => {  // Reel slots pick a genre, carousel slots a content type, Bot decides both
        const fmt = form[`fmt-${x}`].value;
        const box = form.querySelector(`.slot-edit[data-slot="${x}"]`), was = box.querySelector(".slot-was");
        box.classList.toggle("is-off", !plan[x]);
        const mark = box.querySelector(".sl-plate .fn"), kind = kindOf(plan[x]);
        if (!mark.classList.contains(kind)) { mark.className = `fn ${kind}`; void mark.offsetWidth; mark.classList.add("struck"); }   // a new print is struck on the coupon
        box.querySelector(".type-field").hidden = fmt === "reel";
        box.querySelector(".genre-field").hidden = fmt === "carousel";
        box.querySelector(".style-field").hidden = fmt === "carousel";
        box.querySelector(".style-field .small").textContent = fmt === "auto" ? "Reel style (if it's a Reel)" : "Reel style";
        box.querySelector(".type-field .small").textContent = fmt === "auto" ? "Content type (carousels)" : "Content type";
        box.querySelector(".genre-field .small").textContent = fmt === "auto" ? "Reel genre (if it's a Reel)" : "Reel genre";
        was.hidden = !changed.includes(x);
        was.textContent = `Was: ${short(base[x], x)}`;
      });
      $("#slots-date").hidden = form.start.value !== "date";
      $("#slots-other").textContent = form.start.value === "date" && start ? `${weekday(start)} ${dayLabel(start)}` : "pick a date";
      const notes = [], warns = [];
      const reels = Object.values(plan).filter((v) => v.format === "reel").length;
      const promos = Object.values(plan).filter((v) => v.type === "promotional").length;
      if (start && start < day0) warns.push("Choose today or a later day for the change to start.");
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
      const later = start ? upcoming.filter((x) => x > start) : [];
      if (later.length) warns.push(`This replaces the change${later.length > 1 ? "s" : ""} planned from ${later.map(dayLabel).join(", ")}.`);
      if (genres.length) notes.push(`Reel genres set to Bot decides cycle through your ${genres.length} genres, one after another (the one used least recently goes next). A genre picked here always wins.`);
      notes.push("Slots set to Bot decides keep learning which format and content type work best. A Reel slot posts a carousel if Claude can't make a Reel. Our own uploads in the Queue still replace the bot's post in their slot.");
      const what = `<h2>Good to know</h2>
        ${warns.map((w) => `<div class="callout warn">${esc(w)}</div>`).join("")}
        <ul class="fine">${notes.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>`;
      if ($("#slots-what").dataset.now !== what) { $("#slots-what").dataset.now = what; $("#slots-what").innerHTML = what; }
      week(plan, start && start >= day0 ? start : "");
      window.rxtSlots?.();
      if (edit) {
        $("#slots-line").textContent = !start ? (changed.length ? "Now pick when it starts." : "Change a slot, then pick when it starts.")
          : `From ${whenText(start)}: ${changed.length ? `${changed.join(", ")} change${changed.length > 1 ? "" : "s"}.` : later.length ? `replaces what was planned from ${dayLabel(later[0])}.` : "same as planned, nothing changes."}`;
        $("#slots-undo").hidden = !changed.length && !start;
      }
      return { plan, start, ok: !!start && start >= day0 };
    }
    form.addEventListener("change", explain);
    form.addEventListener("input", explain);
    explain();
    const edited = () => form.dispatchEvent(new Event("input", { bubbles: true }));
    if (edit) {
      $("#slots-undo").onclick = () => { form.reset(); form.classList.remove("dirty"); explain(); };
      page.querySelectorAll("[data-copy]").forEach((b) => {
        b.onclick = () => {
          const from = read().plan[b.dataset.copy];
          names.filter((x) => x !== b.dataset.copy && form[`on-${x}`].checked).forEach((x) => fill(x, from));
          edited();
          toast(`Every slot that is on now posts the same as ${b.dataset.copy}`);
        };
      });
      page.querySelectorAll("[data-load]").forEach((b) => {
        b.onclick = () => {
          const pl = cleanPlan(d.slotPlan.from[b.dataset.load], s) || {};
          names.forEach((x) => fill(x, pl[x]));
          form.start.value = "date";
          $("#slots-date").value = b.dataset.load;
          edited();
          form.scrollIntoView({ behavior: "smooth", block: "start" });
        };
      });
    }
    names.forEach((x) => { const b = form.querySelector(`.slot-edit[data-slot="${x}"]`), t = () => form.querySelectorAll(".track-win").forEach((w, i) => w.classList.toggle("lit", names[i] === x)); b.addEventListener("pointerenter", t); b.addEventListener("focusin", t); });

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
        oops(err, 6000);
        btn.disabled = false;
      }
    });
    every(30e3, () => { const h = page.querySelector(".sd-hand"); if (h) h.style.setProperty("--m", localMinutes()); });   // the hand of the dial keeps the time
    page.querySelectorAll("[data-cancel]").forEach((b) => {
      b.onclick = async () => {
        const x = b.dataset.cancel;
        if (!(await confirmBox({ title: "Cancel this change?", body: `<p>The slots planned from <b>${esc(dayLabel(x))}</b> won't start; the current slots carry on.</p>`, ok: "Cancel the change", danger: true }))) return;
        try {
          await api("/api/slots/delete", { method: "POST", body: { start: x } });
            bust();
          form.classList.remove("dirty");
          toast("Change cancelled");
          refresh();
        } catch (err) { oops(err, 6000); }
      };
    });
  };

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
    const types = [...new Set(all.map((p) => p.content_type).filter(Boolean))];
    // what you filtered by lives in the address, so Back and reload bring it back
    const q = query();
    const ui = { format: q.get("format") || "", type: q.get("type") || "", slot: q.get("slot") || "", sort: SORTS[q.get("sort")] ? q.get("sort") : "new", q: q.get("q") || "" };
    const opt = (k, x, l) => `<option value="${esc(x)}" ${ui[k] === x ? "selected" : ""}>${esc(l)}</option>`;
    const kinds = [["", "All"], ["reel", "Reels"], ["carousel", "Carousels"], ["image", "Photos"]].filter(([k]) => !k || k === ui.format || all.some((p) => (p.format || "carousel") === k));
    v.show(`<div class="posts-page">
      <section class="po-head"><div class="po-say"><h1>${all.length ? `${engraved(all.length)} <span>${all.length === 1 ? "post" : "posts"} printed so far</span>` : "<span>Every post</span>"}</h1>
        <p>Press one to see its slides or Reel, caption and numbers. Out of every dozen, the large stamp reached the most people.</p></div>
        <div class="po-sky" aria-hidden="true"><canvas></canvas><b class="po-mark"><i></i><span></span></b><small>What each one reached</small></div></section>
      ${(files.rejected || []).length ? `<section class="po-held" id="rejected" aria-labelledby="rej-h"><div class="po-held-say"><h2 id="rej-h">Rejected Reels</h2><p>The bot finished these but a check or Instagram turned them down. Watch one, read why, and publish it by hand if you still want it. They are never posted by themselves.</p></div>
        <div class="post-grid compact" id="rejected-grid">${files.rejected.map((p) => postCard(p, files, null)).join("")}</div></section>` : ""}
      <div class="filters po-find">
        <div class="choices" id="f-format" role="radiogroup" aria-label="Format">${kinds.map(([k, l]) => `<label class="choice"><input type="radio" name="f-format" value="${k}" ${ui.format === k ? "checked" : ""}><span>${l}</span></label>`).join("")}</div>
        <select id="f-type" aria-label="Content type">${opt("type", "", "All content types")}${types.map((t) => opt("type", t, cap(t))).join("")}</select>
        <select id="f-slot" aria-label="Slot">${opt("slot", "", "All slots")}${Object.keys(o.schedule.slots || {}).map((x) => opt("slot", x, cap(x))).join("")}</select>
        <select id="f-sort" aria-label="Order">${Object.entries(SORTS).map(([k, [l]]) => opt("sort", k, l)).join("")}</select>
        <input type="text" enterkeyhint="search" id="f-q" class="find-in" placeholder="Search topics and captions" aria-label="Search posts" value="${esc(ui.q)}" autocomplete="off" spellcheck="false">
        <span class="muted small" id="found" role="status"></span>
      </div>
      <div class="post-grid po-sheet" id="grid"></div><div id="grid-end"></div></div>`);
    let live = state.cache["/api/live"]?.data || null, list = [], drawn = 0;
    const STEP = 24, grid = $("#grid"), bigs = new Set();
    if ($("#rejected-grid")) wirePostCards($("#rejected-grid"), files.rejected, files);
    const numsOf = (p) => { const m = metricsFor(p, files, live); return m.measured || m.live; };
    const more = () => {
      if (drawn >= list.length) return;
      const part = list.slice(drawn, drawn + STEP);
      drawn += part.length;
      for (let i = 0; i + 9 <= part.length; i += 12) {   // one larger stamp to a dozen: the post most people saw
        const top = part.slice(i, i + 12).filter((p) => numsOf(p)?.reach).sort((a, b) => numsOf(b).reach - numsOf(a).reach)[0];
        if (top) bigs.add(top);
      }
      grid.insertAdjacentHTML("beforeend", part.map((p) => postCard(p, files, live, bigs.has(p))).join(""));
      thumbs.watch(grid);
      wirePostCards(grid, list, files);
    };
    // the skyline over the album: what every post you are looking at has reached, oldest to newest
    const sky = () => {
      const box = page.querySelector(".po-sky");
      if (!box) return;
      box.rxt = [list.filter((p) => numsOf(p)?.reach).map((p) => ({ key: folderOf(p), r: numsOf(p).reach, t: p.topic, at: p.at || String(whereDay(p) || "") })), (key) => openPost(list.find((p) => folderOf(p) === key), files, { list })];
      window.rxtSky?.();
    };
    const draw = () => {
      const words = ui.q.toLowerCase().split(/\s+/).filter(Boolean);
      const by = SORTS[ui.sort][1];
      list = all.filter((p) => (!ui.format || (p.format || "carousel") === ui.format) && (!ui.type || p.content_type === ui.type) && (!ui.slot || p.slot === ui.slot)
        && (!words.length || words.every((w) => `${p.topic} ${p.hook || ""} ${p.caption || ""} ${p.reel_genre || ""} ${p.topic_area || ""}`.toLowerCase().includes(w))));
      if (ui.sort === "old") list = list.slice().reverse();
      else if (by) list = list.filter((p) => numsOf(p)).sort((a, b) => (by(numsOf(b)) || 0) - (by(numsOf(a)) || 0));
      const on = ui.format || ui.type || ui.slot || words.length;
      $("#found").innerHTML = on || by ? `${plural(list.length, "post")}${by ? " with numbers so far" : ""}${on ? ' <button class="linkish" id="f-clear">Clear filters</button>' : ""}` : "";
      if ($("#f-clear")) $("#f-clear").onclick = () => { Object.assign(ui, { format: "", type: "", slot: "", q: "" }); $("#f-q").value = $("#f-type").value = $("#f-slot").value = ""; page.querySelector('#f-format input[value=""]').checked = true; save(); };
      grid.innerHTML = list.length ? "" : '<p class="empty">No posts match.</p>';
      drawn = 0;
      bigs.clear();
      more();
      sky();
    };
    const save = () => {
      const p = new URLSearchParams();
      Object.entries(ui).forEach(([k, x]) => { if (x && !(k === "sort" && x === "new")) p.set(k, x); });
      here = `#/posts${p.toString() ? `?${p}` : ""}`;
      history.replaceState(null, "", here);
      draw();
    };
    $("#f-format").onchange = (e) => { ui.format = e.target.value; save(); };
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
        if (p && !el.querySelector(".nums") && numsOf(p)) { el.insertAdjacentHTML("afterend", postCard(p, files, live, bigs.has(p))); el.remove(); }
      });
      thumbs.watch(grid);
      wirePostCards(grid, list, files);
      sky();
    }).catch(() => {});
  };

  // The arrow keys and a swipe over the picture in an open box: turn(-1) goes back, turn(1) goes on.
  function turning(el, turn) {
    const frame = el.querySelector("#frame");
    const keys = (e) => {
      if (!el.contains(frame)) { document.removeEventListener("keydown", keys); return; }
      if (/^(INPUT|TEXTAREA|SELECT|VIDEO)$/.test(e.target.tagName)) return;
      if (e.key === "ArrowLeft") turn(-1);
      if (e.key === "ArrowRight") turn(1);
    };
    document.addEventListener("keydown", keys);
    let x0 = null, y0 = 0;
    frame.addEventListener("touchstart", (e) => { x0 = e.target.closest("video") ? null : e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    frame.addEventListener("touchend", (e) => {
      if (x0 == null) return;
      const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      x0 = null;
      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.4) turn(dx > 0 ? -1 : 1);
    }, { passive: true });
  }

  // One post up close. `list` is what it was opened from: Newer and Older (and the arrow keys) step through it.
  function openPost(p, files, { onPublish = null, list = null } = {}) {
    if (!p) return;
    const at0 = list ? list.indexOf(p) : -1, prev = at0 > 0 ? list[at0 - 1] : null, next = at0 >= 0 && at0 < list.length - 1 ? list[at0 + 1] : null;
    const step = (to) => { if (to) openPost(to, files, { list }); };
    const imgs = mediaFor(p, files);
    const isReel = (p.format || "") === "reel";
    const live = state.cache["/api/live"]?.data;
    const m = metricsFor(p, files, live);
    const metricRows = (x, label) => x ? `<section class="pw-nums"><h3>${label}</h3><dl class="pw-big">${[["Reach", x.reach], ["Saves", x.saved], ["Shares", x.shares]].map(([k, y]) => `<div><dt>${k}</dt><dd>${engraved(num(y))}</dd></div>`).join("")}</dl>
        <dl class="pw-small"><div><dt>Likes</dt><dd>${num(x.likes)}</dd></div><div><dt>Comments</dt><dd>${num(x.comments)}</dd></div>
        ${x.views !== undefined ? `<div><dt>Views</dt><dd>${num(x.views)}</dd></div>` : ""}
        ${x.ig_reels_avg_watch_time !== undefined ? `<div><dt>Avg watch</dt><dd>${num1(x.ig_reels_avg_watch_time / 1000)} s</dd></div>` : ""}</dl></section>` : "";
    const reasons = p.plan_reasons ? `<section><h3>Why the bot chose this</h3><dl class="kv">${Object.entries(p.plan_reasons).map(([k, v]) => `<dt>${esc(cap(k.replace(/_/g, " ")))}</dt><dd>${esc(v)}</dd>`).join("")}</dl></section>` : "";
    openModal(`<div class="detail pw">
      <div class="viewer">
        ${at0 >= 0 && list.length > 1 ? `<div class="post-nav"><button data-to="prev" ${prev ? "" : "disabled"}>Newer</button><span>${at0 + 1} of ${list.length}</span><button data-to="next" ${next ? "" : "disabled"}>Older</button></div>` : ""}
        <div class="frame-wrap"><div class="frame ${isReel ? "reel" : ""}" id="frame">${imgs[0] ? `<img src="${esc(imgs[0])}" alt="Slide 1">` : '<span class="muted">No preview</span>'}</div>
          ${isReel && (!p.rejected || p.rejected.video) ? `<button class="reel-play-btn" id="play" aria-label="Play the Reel (loads the video from GitHub, kept 30 days)" title="Play the Reel"></button>` : ""}
          ${!isReel && imgs.length > 1 ? `<span class="slide-count" id="slide-count">1 / ${imgs.length}</span>` : ""}</div>
        ${!isReel && imgs.length > 1 ? `<div class="pw-turn"><button class="nav-arrow prev" data-step="-1" aria-label="Previous slide">‹</button><div class="strip">${imgs.map((u, i) => `<button data-i="${i}" class="${i ? "" : "on"}" aria-label="Slide ${i + 1}"><img src="${esc(u)}" alt=""></button>`).join("")}</div><button class="nav-arrow next" data-step="1" aria-label="Next slide">›</button></div>` : ""}
        ${isReel ? `<div class="reel-status small" id="reel-status"></div>` : ""}
      </div>
      <div class="pw-say">
        <h2 id="modal-title">${esc(p.topic)}</h2>
        <div class="tags">
          ${p.rejected ? '<span class="badge warn">Rejected, not published</span>' : p.draft ? '<span class="badge warn">Draft, not published</span>' : '<span class="badge good">Published</span>'}
          <span class="badge brand">${esc(cap(p.format || "carousel"))}</span>
          ${p.content_type ? `<span class="badge">${esc(cap(p.content_type))}</span>` : ""}
          ${p.slot ? `<span class="badge">${esc(cap(p.slot))}</span>` : ""}
          ${p.forced ? '<span class="badge warn">Posted anyway</span>' : ""}
          ${p.trial ? '<span class="badge info">Trial Reel</span>' : ""}
        </div>
        ${onPublish ? `<div class="pw-do"><button class="btn btn-press" id="approve">Approve and publish</button><p>Check every slide${isReel ? " and the Reel" : ""} and the caption first.</p></div>` : ""}
        ${p.rejected ? `<div><div class="callout warn"><strong>${esc(REJECTED_BY[p.rejected.by]?.[0] || "Turned down")}</strong><span>${esc(REJECTED_BY[p.rejected.by]?.[1] || "")}</span>
          ${p.rejected.problems.length ? `<details><summary>What was reported</summary><ul>${p.rejected.problems.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>` : ""}</div>
          <p class="pw-fine">${p.rejected.video ? `Kept until ${esc(fmtDate(p.rejected.until, false))}.` : p.rejected.making ? "Its video is being made now. That usually takes 30 to 75 minutes." : p.rejected.failed ? `Its video could not be made: ${esc(p.rejected.failed)}` : "Its video has not been made yet."}</p></div>` : ""}
        ${metricRows(m.measured, "Results at 3 days")}
        ${!m.measured ? metricRows(m.live, "Live numbers") : ""}
        ${!m.measured && !m.live && !p.draft && !p.rejected ? '<p class="pw-fine">Numbers appear here 3 days after posting, when the bot measures each post.</p>' : ""}
        <dl class="kv">
          <dt>When</dt><dd>${p.at ? esc(fmtDate(p.at)) + " " + tzLabel() : esc(dayLabel(whereDay(p)))}</dd>
          ${p.hook ? `<dt>Hook</dt><dd>${esc(p.hook)}</dd>` : ""}
          ${p.hook_style ? `<dt>Hook style</dt><dd>${esc(cap(p.hook_style))}</dd>` : ""}
          ${p.topic_area ? `<dt>Topic area</dt><dd>${esc(cap(p.topic_area))}</dd>` : ""}
          ${p.template && p.template !== "reel" ? `<dt>Design</dt><dd>${esc(cap(p.template))}</dd>` : ""}
          ${p.trend && p.trend.headline ? `<dt>Trend</dt><dd>${p.trend.link && /^https?:/.test(p.trend.link) ? `<a href="${esc(p.trend.link)}" target="_blank" rel="noopener noreferrer">${esc(p.trend.headline)}</a>` : esc(p.trend.headline)}${p.trend.source ? ` <span class="muted">(${esc(p.trend.source)})</span>` : ""}</dd>` : ""}
          ${m.permalink && /^https:\/\/(www\.)?instagram\.com\//.test(m.permalink) ? `<dt>Instagram</dt><dd><a href="${esc(m.permalink)}" target="_blank" rel="noopener noreferrer">Open post</a></dd>` : ""}
        </dl>
        ${p.caption ? `<section><div class="pw-cap"><h3>Caption</h3><button class="btn-quiet" id="copy-cap">Copy</button></div><div class="caption">${esc(p.caption)}</div></section>` : ""}
        ${reasons}
        ${p.rejected && canPost() ? `<div class="pw-do">${p.rejected.video ? '<button class="btn" data-rej="publish">Publish this Reel</button>' : p.rejected.making ? "" : `<button class="btn" data-rej="video">${p.rejected.failed ? "Try the video again" : "Make the video"}</button>`}<button class="btn-quiet" data-rej="remove">Remove from the list</button></div>` : ""}
        ${isReel && !p.rejected && canPost() && p.folder && /^\d{4}-\d{2}-\d{2}_\d{6}$/.test(p.folder) && !p.reel_style ? `<div class="pw-do"><button class="btn" id="restyle">Remake in another style</button><p>Same story and words, new look${p.reel_visual_style ? ` (this one: ${esc(styleName(p.reel_visual_style).replace(/ · Realistic$/, ""))})` : ""}</p></div>` : ""}
        ${isReel && (!p.rejected || p.rejected.video) ? `<div class="pw-do"><button class="btn btn-ghost" id="reel-download">Download Reel</button><p>MP4, to post it on Instagram yourself${p.draft ? " (then press Mark as posted on the Overview)" : ""}</p></div>` : ""}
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
      el.querySelectorAll("[data-rej]").forEach((b) => { b.onclick = () => rejectedDo(p, b.dataset.rej); });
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
      turning(el, (n) => { if (slides) show(at + n); else step(n < 0 ? prev : next); });
      const play = el.querySelector("#play");
      if (play) {
        play.onclick = () => playReel(p, el);
        // tapping the preview itself plays it too (until the video is there)
        el.querySelector("#frame").onclick = () => { if (!play.hidden && !play.disabled) playReel(p, el); };
      }
    });
  }

  // A rejected Reel (Harish, 2026-12-28): publish it by hand, make its video, or take it off the list.
  async function rejectedDo(p, what) {
    const ask = {
      publish: { title: "Publish this rejected Reel?", ok: "Publish to Instagram", body: `<p><b>${esc(p.topic)}</b> will go to Instagram now, as an extra post.</p><div class="callout warn">${esc(REJECTED_BY[p.rejected.by]?.[1] || "")}</div>` },
      remove: { title: "Remove this Reel?", ok: "Remove", danger: true, body: `<p><b>${esc(p.topic)}</b> leaves the list. Download it first if you may want it later.</p>` },
    }[what];
    if (ask && !(await confirmBox(ask))) return;
    try {
      const res = await api("/api/rejected", { method: "POST", body: { id: p.folder, do: what } });
      closeModal();
      bust();
      if (what === "publish") {
        window.rxtMeet?.(); toast("Publishing started. It takes a few minutes.");
        location.hash = `#/runs?watch=publish&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
        return;
      }
      toast(what === "remove" ? "Removed from the list." : "Making the video. It usually takes 30 to 75 minutes, then you can watch it here.", 6000);
      refresh();
    } catch (e) { oops(e, 8000); }
  }

  // "Remake in another style" (Harish, 2026-12-05): the same Reel, same words and story, made again
  // in another visual style. A normal calendar run with RESTYLE set; it costs a full Reel of Claude usage.
  async function restyleReel(p) {
    let d;
    try { d = await cached("/api/slots", 15); } catch (e) { oops(e, 6000); return; }
    noteStyles(d.styles);
    // the same style stays in the list when it has another look to offer
    const styles = (d.styles || []).filter((x) => x.id !== p.reel_visual_style || x.look);
    if (!styles.length) { toast("There is no other style yet. Add one on the Styles page."); return; }
    const slots = Object.entries(d.schedule.slots || {});
    openModal(`<h2 id="modal-title">Remake “${esc(p.topic)}” in another style</h2>
      <form class="stack" id="restyle-form" style="gap:12px">
        <p class="muted small">Claude remakes the same Reel, keeping its words, order and timing, with a new look. It is a new post in the slot you pick and uses about one Reel's worth of your Claude usage.</p>
        <label class="field"><span class="small">Style</span><select name="style">${styles.map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select></label>
        <label class="field"><span class="small">Slot</span><select name="slot"><option value="next">Next open slot</option>${slots.map(([n, v]) => `<option value="${esc(n)}">${esc(cap(n))} (${esc(v.window[0])}–${esc(v.window[1])})</option>`).join("")}</select></label>
        <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits (posts a day, gap between posts, one per slot).</span></span></label>
        <div class="row" style="justify-content:flex-end;gap:8px"><button class="btn btn-ghost" type="button" data-act="no">Cancel</button><button class="btn" type="submit" id="restyle-go">Remake it</button></div>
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
          oops(err, 6000);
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
    } catch (e) { oops(e, 6000); }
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
      btn.textContent = "";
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

  // ---------------------------------------------------------------- Analytics

  // Analytics: see intel.js (Analytics intelligence, Learning and Trends pages)

  // ---------------------------------------------------------------- Runs

  pages.runs = async function (v) {
    const params = query();
    const watch = params.get("watch");
    const since = params.get("since");
    let watchId = params.get("id");
    const first = await cached("/api/runs", 8);
    const kinds = { "": "All", posts: "Posts", checks: "Checks", failed: "Failed" };
    const ui = pages.runs.ui = pages.runs.ui || { kind: "", quick: false };   // stays as you left it while you look at other pages
    v.show(`<div class="res runs-page">
      <section class="pl-head"><h1 id="run-head"><span>What the bot is doing</span></h1><div class="pl-more"><p>What the bot has been doing on GitHub Actions. Open a run to see its steps.</p></div></section>
      <div id="watch"></div>
      <section class="press" aria-labelledby="press-h"><div class="sec-head"><h2 id="press-h">Time on the press</h2><p class="keys" aria-hidden="true"><i class="k-post"></i>Posts <i class="k-check"></i>Checks <i class="k-bad"></i>Failed</p></div><div id="press" class="press-plot"></div><p class="rn-ticks" id="rn-ticks" aria-hidden="true"></p></section>
      <div class="filters po-find"><div class="tabs" id="run-kind" role="group" aria-label="Kind of run">${Object.entries(kinds).map(([k, l]) => `<button data-v="${k}" class="${ui.kind === k ? "on" : ""}" aria-pressed="${ui.kind === k}">${l}</button>`).join("")}</div>
        <label class="check small"><input type="checkbox" id="show-quick" ${ui.quick ? "checked" : ""}><span>Show quick checks with no post due</span></label></div>
      <section class="run-book" aria-label="Runs"><div id="run-list"></div></section></div>`);

    // The answer first: is it working right now, and has it been going well?
    const headline = (runs) => {
      const now = runs.filter((r) => r.status !== "completed"), done = runs.filter((r) => r.status === "completed" && !["skipped", "cancelled"].includes(r.conclusion)), good = done.filter((r) => r.conclusion === "success").length;
      const html = now.length ? `${engraved(now.length)} <span>${now.length === 1 ? "run is" : "runs are"} on the press now</span>` : done.length ? `${engraved(good)} <span>of the last ${done.length} runs finished cleanly</span>` : "<span>What the bot is doing</span>";
      const h = $("#run-head"); if (h.dataset.was !== html) { h.dataset.was = html; h.innerHTML = html; window.rxtTitle?.(); }
    };

    // Every run where it stood on the clock: the taller the bar, the longer it took. Press one to open its steps in the list.
    const minutes = (r) => Math.max(0, ((r.status === "completed" ? Date.parse(r.updated_at) : Date.now()) - Date.parse(r.started_at || r.created_at)) / 60e3) || 0;
    const plot = (runs) => {
      const box = $("#press"), at = (r) => Date.parse(r.started_at || r.created_at);
      if (!runs.length) { box.innerHTML = '<p class="empty">No runs yet.</p>'; return; }
      const end = Date.now(), start = Math.min(...runs.map(at)), wide = Math.max(36e5, end - start), top = Math.max(10, ...runs.map(minutes)), x = (t) => ((t - start) / wide * 100).toFixed(2), days = [];
      const step = wide < 36 * 36e5 ? 6 : 24;
      for (let t = Date.parse(localDay(start) + "T00:00:00Z") - offsetMin * 60e3; t < end; t += step * 36e5) if (t > start) days.push(t);
      const bars = runs.filter((r) => !runLabel(r).quick), told = new Set(bars.filter((r) => r.status !== "completed" || !bars.some((o) => o !== r && Math.abs(x(at(o)) - x(at(r))) < 5 && (minutes(o) > minutes(r) || (minutes(o) === minutes(r) && at(o) > at(r))))).map((r) => r.id));   // a bar says its minutes where there is room for them
      box.innerHTML = `<div class="rn-paper"><div class="press-in${days.length > 5 ? " many" : ""}" style="--bw:${Math.max(1, Math.min(4.4, 60 / Math.max(1, bars.length))).toFixed(2)}%">${days.map((t) => `<span class="press-day" style="left:${x(t)}%"><em>${esc(step === 24 ? dayLabel(localDay(t)) : localHM(t))}</em></span>`).join("")}
        <span class="press-top">${esc(spell(top))}</span>
        ${runs.map((r) => {
          const l = runLabel(r), bad = r.status === "completed" && !["success", "skipped", "cancelled"].includes(r.conclusion), m = minutes(r), check = r.workflow === "health" || r.workflow === "weekly";
          if (l.quick) return `<i class="press-tick" style="left:${x(at(r))}%"></i>`;
          const word = r.status !== "completed" ? "running now" : bad ? "failed" : r.conclusion === "success" ? "done" : r.conclusion, name = `${l.wf}, ${fmtDate(r.created_at)}, ${spell(m)}, ${word}`;
          return `<button class="press-bar ${r.status !== "completed" ? "is-now" : bad ? "is-bad" : check ? "is-check" : ""}" data-run-bar="${r.id}" style="left:${x(at(r))}%;--tall:${Math.max(5, Math.sqrt(m / top) * 100).toFixed(1)}%" aria-label="${esc(name)}. Open its steps" data-tip="${esc(name)}">${told.has(r.id) ? `<em aria-hidden="true"${m >= top ? ' class="is-top"' : ""}>${esc(spell(m))}</em>` : ""}</button>`;
        }).join("")}</div></div><canvas class="rn-drum" aria-hidden="true"></canvas>`;
      $("#rn-ticks").innerHTML = `<span>${runs.length === 1 ? "The last run" : `The last ${runs.length} runs, a tick each`}</span><i>${runs.slice().sort((p, q) => at(p) - at(q)).map((r) => `<u class="${r.status !== "completed" ? "is-now" : r.conclusion === "success" ? "" : r.conclusion === "skipped" || r.conclusion === "cancelled" ? "is-off" : "is-bad"}"></u>`).join("")}</i>`;
      window.rxtRoll?.();
      box.querySelectorAll("[data-run-bar]").forEach((b) => { b.onclick = () => {
        const id = b.dataset.runBar; hideTip();
        if (!$(`#run-list [data-run="${id}"]`)) pick("");
        const row = $(`#run-list [data-run="${id}"]`); if (!row) return;
        if (!openSteps.has(id)) row.querySelector("[data-steps]").click();
        row.scrollIntoView({ block: "center", behavior: "smooth" }); row.classList.remove("found"); row.offsetWidth; row.classList.add("found");
      }; });
    };

    const fits = (r) => (!ui.kind || (ui.kind === "posts" ? r.workflow === "calendar" || r.workflow === "publish" : ui.kind === "checks" ? r.workflow === "health" || r.workflow === "weekly" : r.status === "completed" && !["success", "skipped", "cancelled"].includes(r.conclusion)));
    let shown = "";
    const list = (runs) => {
      const rows = runs.filter((r) => fits(r) && (ui.quick || !runLabel(r).quick));
      headline(runs);
      const days = [...new Set(rows.map((r) => localDay(r.created_at)))];
      const html = days.map((d) => `<section class="run-day"><h2>${esc(dayLabel(d))}</h2><div>${rows.filter((r) => localDay(r.created_at) === d).map(runRow).join("")}</div></section>`).join("") || `<p class="empty">${ui.kind === "failed" ? "Nothing has failed: every recent run finished cleanly." : "No runs yet."}</p>`;
      if (html === shown) return;
      shown = html;
      plot(runs);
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

    let told = false;
    const drawWatch = async (r) => {
      const box = $("#watch");
      if (!v.live() || !box) return;
      if (!r) {
        box.innerHTML = `<section class="rn-watch"><div class="rn-say"><h2>Starting your ${watch === "publish" ? "publish" : watch === "health" ? "health check" : "post"}…</h2><p><span class="spinner"></span> GitHub usually picks it up within a minute.</p></div></section>`;
        return;
      }
      const l = runLabel(r);
      let steps = "";
      let flat = [];
      try {
        const { jobs } = await api(`/api/run?id=${r.id}`);
        flat = jobs.flatMap((j) => j.steps);
        steps = passes(jobs);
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
      const real = flat.filter((x) => !/^(Set up job|Complete job|Post )/.test(x.name)), past = real.filter((x) => x.status === "completed").length;
      box.innerHTML = `<section class="rn-watch"><div class="rn-say"><h2>Your ${watch === "publish" ? "publish" : watch === "health" ? "health check" : "new post"}</h2>${l.badge}
        <p>${esc(l.wf)} · started ${esc(ago(r.created_at))} · <a href="${esc(r.url)}" target="_blank" rel="noopener">GitHub</a></p></div>
        ${real.length ? `<p class="rn-count">${engraved(`${past}/${real.length}`)} <span>steps done</span></p>` : ""}${steps}${result}</section>`;
      if (done) {
        bust(["/api/overview", "/api/posts", "/api/alerts", "/api/queue"]);
        if (!told && document.hidden) document.title = `${r.conclusion === "success" ? "Done" : "Failed"}: ${watch === "publish" ? "publish" : watch === "health" ? "health check" : "new post"} · RXT Marketing`;   // seen from another tab
        told = true;
      }
    };

    $("#show-quick").onchange = (e) => { ui.quick = e.target.checked; draw(state.cache["/api/runs"].data.runs); };
    const pick = (k) => {
      ui.kind = k;
      document.querySelectorAll("#run-kind button").forEach((x) => { x.classList.toggle("on", x.dataset.v === k); x.setAttribute("aria-pressed", x.dataset.v === k); });
      list(state.cache["/api/runs"].data.runs);
    };
    document.querySelectorAll("#run-kind button").forEach((b) => { b.onclick = () => pick(b.dataset.v); });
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
      : days < 0 ? '<span class="badge bad">Expired</span>' : "";
    const far = Math.max(90, days || 0);
    return `<section class="al-token" aria-labelledby="tok-h"><div class="card-head"><h2 id="tok-h">Token reminders</h2>${badge}</div>
      ${d && days >= 0 ? `<p class="al-days">${engraved(days)} <span>${days === 1 ? "day" : "days"} left on the dashboard GitHub token</span></p>
      <div class="al-rule${days < 14 ? " is-late" : ""}" style="--at:${(days / far * 100).toFixed(1)}%;--mail:${(14 / far * 100).toFixed(1)}%" aria-hidden="true"><i></i><b></b></div><p class="al-ends data" style="--mail:${(14 / far * 100).toFixed(1)}%"><span>Email, 14 days before</span><span>${far} days</span></p>` : `<p class="al-days"><span>Dashboard GitHub token</span></p>`}
      <dl class="kv"><dt>Expires</dt><dd>${d ? esc(fmtDate(d.toISOString(), false)) + " " + d.getUTCFullYear() : "Saved after the next page load"}</dd><dt>Reminder</dt><dd>emailed 14 days before expiry</dd></dl>
      <p>Lets this site show runs, start posts and switch the publishing mode.</p></section>`;
  }

  pages.alerts = async function (v) {
    const loaded = await cached("/api/alerts", 30);
    v.show(`<div class="res alerts-page">
      <section class="pl-head"><h1 id="al-head"><span>Bot alerts</span></h1><div class="pl-more"><p>When a post, Reel or run fails, the dashboard's token is about to expire, or a slot passes without a post. Each alert is also emailed to you as a GitHub issue.</p>
        ${canPost() ? '<button class="btn btn-ghost" id="run-health">Run health check now</button>' : ""}</div></section>
      <div id="alerts"></div></div>`);
    const draw = (a) => {
      const box = $("#alerts");
      $("#al-head").innerHTML = !a.enabled ? "<span>Bot alerts</span>" : a.open.length ? `${engraved(a.open.length)} <span>${a.open.length === 1 ? "thing needs" : "things need"} fixing</span>` : `${engraved(0)} <span>things need fixing</span>`;
      window.rxtTitle?.();
      if (!a.enabled) {
        box.innerHTML = `<div class="al-grid"><div class="al-open"><div class="callout warn"><strong>The dashboard cannot read alerts yet</strong>
          <span>Edit the dashboard's GitHub token and set <b>Issues</b> to <b>Read and write</b> (step 1 of the setup guide in dashboard/README.md). The alert emails still reach you in the meantime.</span></div></div>${tokenCard(a.tokens || {})}</div>`;
        return;
      }
      const took = (i) => Math.max(1, (Date.parse(i.closed_at) - Date.parse(i.created_at)) / 60e3) || 1, longest = Math.max(1, ...a.closed.map(took));   // how long each one stayed open
      const card = (i) => {
        const k = alertKind(i.title), day = local(i.created_at);
        return `<article class="al-sheet"><span class="pmark" aria-hidden="true"><b>${day.getUTCDate()}</b>${fmtDate(i.created_at, false).split(" ")[1]}</span>
          <span class="badge ${k.cls}">${esc(k.label)}</span><h2>${esc(cap(alertName(i.title)))}</h2>
          <dl class="kv"><dt>First seen</dt><dd>${esc(fmtDate(i.created_at))} ${tzLabel()}</dd>${i.comments ? `<dt>Happened again</dt><dd>${i.comments} time${i.comments > 1 ? "s" : ""}, last ${esc(ago(i.updated_at))}</dd>` : ""}</dl>
          <div class="md">${window.renderMarkdown(i.latest ? i.latest.body.replace(/^\*\*It happened again\.\*\*\s*/, "") : i.body)}</div>
          <div class="row">
            ${canPost() ? `<button class="btn" data-close="${i.number}" data-title="${esc(alertName(i.title))}">Mark fixed</button>` : ""}
            <a class="btn-quiet" href="${esc(i.url)}" target="_blank" rel="noopener">Open on GitHub</a></div>
        </article>`;
      };
      box.innerHTML = `<div class="al-grid"><div class="al-seal" aria-hidden="true" data-open="${a.open.map((i) => i.number).join(",")}"><span class="al-core">${a.open.length ? engraved(a.open.length) : '<svg viewBox="0 0 24 24"><path pathLength="1" d="M4 13.2 9.4 18.6 20.4 5.6"/></svg>'}</span></div><div class="al-open">${a.open.length ? a.open.map(card).join("")
        : `<div class="al-clear"><h2>All clear</h2><p>No open alerts. The daily health check runs at about 22:57 ${tzLabel()}.</p></div>`}</div>
        ${tokenCard(a.tokens || {})}</div>
        <section class="al-fixed" aria-labelledby="fix-h"><h2 id="fix-h">Recently fixed</h2>${a.closed.length
          ? `<ol class="ledger">${a.closed.map((i) => `<li style="--took:${took(i) / longest}"><i>#${esc(i.number)}</i><b>${esc(cap(alertName(i.title)))}</b><span class="when">Started ${esc(fmtDate(i.created_at))}</span><span class="when">Fixed ${esc(fmtDate(i.closed_at))}</span><span class="when al-took">Open for ${esc(spell(took(i)))}</span>
            <a class="btn-quiet" href="${esc(i.url)}" target="_blank" rel="noopener">GitHub</a></li>`).join("")}</ol>`
          : '<p class="empty">Nothing yet.</p>'}</section>`;
      window.rxtSpoil?.();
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
          } catch (e) { oops(e, 7000); }
        };
      });
    };
    if ($("#run-health")) {
      $("#run-health").onclick = async () => {
        try {
          const res = await api("/api/health", { method: "POST" });
          toast("Health check started. Any problem shows up here in about a minute.");
          location.hash = `#/runs?watch=health&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
        } catch (e) { oops(e, 6000); }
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
    v.show(`<div class="res reports-page">
      <section class="pl-head"><h1 id="doc-head"><span>The bot's reports</span></h1><div class="pl-more"><p>Written by the bot: the Monday recap, what is working, and today's trends.</p></div></section>
      <div class="filters po-find">
        <div class="tabs" id="doc-tabs" role="group" aria-label="Report">
          <button data-v="weekly">Weekly recap</button><button data-v="report">What works</button><button data-v="trends">Trends</button></div>
        <span class="row" id="weeks" ${docs.weekly.length ? "" : "hidden"}><button class="btn-quiet" id="week-older">Older</button><select id="week" aria-label="Week">${docs.weekly.map((w) => `<option value="weekly/${esc(w)}">Week ending ${esc(w.replace(/\.md$/, ""))}</option>`).join("")}</select><button class="btn-quiet" id="week-newer">Newer</button></span>
      </div>
      <div class="broad"><div class="rp-plate room" aria-hidden="true"><div class="rp-seal"></div><span class="rp-core"></span></div><nav id="doc-in" aria-label="In this report" hidden></nav><article class="md" id="doc"></article></div></div>`);
    // The title carries the report's own date; a long report is laid out in columns, each part with its number in the list beside it.
    const months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
    const head = (name, text) => {
      const day = (/(\d{4})-(\d\d)-(\d\d)/.exec(name) || /Updated (\d{4})-(\d\d)-(\d\d)/.exec(text || "") || []).slice(1).map(Number);
      const words = name.startsWith("weekly") ? "The week to" : name === "report" ? "What works, as of" : name === "trends" ? "Trends, as of" : "";
      $("#doc-head").innerHTML = words && day.length ? `<span>${words}</span> ${engraved(day[2])} <span>${months[day[1] - 1]}</span>` : `<span>${words ? cap(words.split(",")[0]) : "The bot's report"}</span>`;
      window.rxtTitle?.();
    };
    const lay = () => {
      const doc = $("#doc"), parts = [...doc.querySelectorAll(":scope > h3")], nav = $("#doc-in");
      parts.forEach((h, i) => {
        const sec = document.createElement("section"); sec.id = `part-${i + 1}`; sec.tabIndex = -1;
        h.before(sec); let n = h; do { const next = n.nextSibling; sec.appendChild(n); n = next; } while (n && !(n.nodeType === 1 && /^H[23]$/.test(n.nodeName)));
        if ([...sec.querySelectorAll("table")].some((t) => t.rows[0].cells.length > 5)) sec.className = "wide";
      });
      nav.hidden = parts.length < 2;
      nav.innerHTML = nav.hidden ? "" : `<h2>In this report</h2><ol>${parts.map((h, i) => `<li><button data-part="part-${i + 1}">${esc(h.textContent)}</button></li>`).join("")}</ol>`;
      nav.querySelectorAll("button").forEach((b) => { b.onclick = () => { const x = $("#" + b.dataset.part); x.scrollIntoView({ block: "start", behavior: "smooth" }); x.focus({ preventScroll: true }); }; });
    };
    let turn = 0;
    const show = async (name) => {
      const kind = name.startsWith("weekly") ? "weekly" : name;
      document.querySelectorAll("#doc-tabs button").forEach((b) => b.classList.toggle("on", b.dataset.v === kind));
      $("#weeks").hidden = kind !== "weekly" || !docs.weekly.length;
      if (kind === "weekly" && !docs.weekly.length) {
        $("#doc-in").hidden = true;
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
      if (!state.cache[path]) $("#doc").innerHTML = '<div class="empty"><span class="spinner"></span></div>';
      try {
        const d = await cached(path, 60);
        if (!v.live() || n !== turn) return;
        $("#doc").innerHTML = window.renderMarkdown(d.text);
        head(name, d.text); lay(); $("#doc").rxt = [name, d.text]; window.rxtFront?.(name, d.text);
      } catch (e) {
        if (v.live() && n === turn) { $("#doc-in").hidden = true; $("#doc").innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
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
    v.show(`<div class="res activity-page">
      <section class="pl-head"><h1 id="au-head"><span>Who did what</span></h1><div class="pl-more"><p>Who signed in and what they did from this dashboard. Kept for a year.</p></div></section>
      <div class="au-people" id="au-people" role="group" aria-label="People"></div>
      <div class="au-desk"><div class="au-hours on-paper" id="au-hours" aria-hidden="true"></div><div class="au-page on-paper"><div class="filters po-find"><select id="au-who" aria-label="Person"><option value="">Everyone</option></select>
        <input type="text" enterkeyhint="search" id="au-q" class="find-in" placeholder="Search people and actions" aria-label="Search the log" autocomplete="off" spellcheck="false"><span class="muted small" id="au-found" role="status"></span></div>
      <section class="au-book" aria-label="The log"><div id="audit"></div><div id="more"></div></section></div></div></div>`);
    const rows = [], order = () => [...new Set(rows.map((e) => e.who))];
    const draw = () => {
      const label = (e) => {
        const det = e.details || {};
        if (e.action === "changed the slot plan") return `Changed the slots · from ${esc(det.from)}: ${esc(det.slots)}`;
        if (e.action === "started a post") return `Started a post · slot ${esc(det.slot)}, format ${esc(det.format)}${det.genre && det.genre !== "auto" ? `, genre ${esc(det.genre)}` : ""}${det.force ? ", post anyway" : ""}`;
        if (/a Reel genre$/.test(e.action)) return `${esc(cap(e.action))} · ${esc(det.name || det.id || "")}`;
        if (/Reel (style|helper)|default Reel style|helper's styles|Reel style rotation/.test(e.action)) return `${esc(cap(e.action))} · ${esc(det.name || det.id || "")}${det.scope ? ` (${esc(det.scope)})` : ""}`;
        if (e.action === "remade a Reel in another style") return `Remade a Reel in another style · ${esc(det.restyle || "")} as ${esc(det.style || "")}`;
        if (e.action === "started a Reel in a picked place") return `Started a Reel in “${esc(det.place)}” · slot ${esc(det.slot)}${det.genre && det.genre !== "auto" ? `, genre ${esc(det.genre)}` : ""}${det.force ? ", post anyway" : ""}`;
        if (e.action === "marked the draft as posted") return `Marked the draft “${esc(det.topic)}” as posted (put on Instagram by hand)`;
        if (e.action === "published the draft") return `Published the draft “${esc(det.topic)}”${det.force ? " (post anyway)" : ""}`;
        if (e.action === "ran the health check") return "Ran the health check";
        if (e.action === "marked an alert fixed") return `Marked alert fixed · ${esc(det.title || "")}`;
        if (e.action === "sign-in refused") return `<span class="refused">Sign-in refused</span> ${esc(det.reason || "")}`;
        return esc(cap(e.action));
      };
      const words = $("#au-q").value.toLowerCase().split(/\s+/).filter(Boolean), who = $("#au-who").value;
      const list = rows.filter((e) => (!who || e.who === who) && words.every((w) => `${e.name || ""} ${e.who} ${e.action} ${JSON.stringify(e.details || {})}`.toLowerCase().includes(w)));
      const days = [...new Set(list.map((e) => localDay(e.at)))];
      $("#au-found").textContent = who || words.length ? `${list.length} of ${rows.length}` : "";
      document.querySelectorAll("#au-people button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.who === who));
      $("#audit").innerHTML = list.length ? days.map((day) => { const here = list.filter((e) => localDay(e.at) === day); return `<section class="run-day"><h2>${esc(dayLabel(day))}</h2><ol class="au-list">${here.map((e) => `<li class="${e.action === "sign-in refused" ? "is-refused" : ""}" data-at="${esc(e.at)}"><i class="au-mini" aria-hidden="true" style="background-image:var(--seal-${order().indexOf(e.who)})"></i><time class="data" datetime="${esc(e.at)}" data-tip="${esc(fmtDate(e.at))} ${tzLabel()}">${esc(localHM(e.at))}</time><span class="sign">${esc(e.name || e.who)}</span>
          <p>${label(e)}</p>${e.details?.run ? `<a class="btn-quiet" href="#/runs?watch=${e.action === "published the draft" ? "publish" : e.action === "ran the health check" ? "health" : "calendar"}&id=${esc(e.details.run)}">See the run</a>` : ""}</li>`).join("")}</ol></section>`; }).join("") : `<p class="empty">${rows.length ? "Nothing matches. Try another word, or load older entries." : "Nothing yet."}</p>`;
      const spots = [...new Set(rows.map((e) => localDay(e.at)))].sort().reverse().slice(0, 7), mins = (iso) => { const [h, m] = localHM(iso).split(":").map(Number); return h * 60 + m; };
      $("#au-hours").innerHTML = rows.length ? `<h2>Who, at what hour</h2><div class="au-dots"><p><span></span><i>${[0, 6, 12, 18].map((h) => `<b style="left:${h / 24 * 100}%">${String(h).padStart(2, "0")}:00</b>`).join("")}</i></p>${spots.map((day) => `<p><span>${esc(dayLabel(day))}</span><i>${rows.filter((e) => localDay(e.at) === day).map((e) => `<u class="c${order().indexOf(e.who) % 4}${e.action === "sign-in refused" ? " no" : ""}${list.includes(e) ? "" : " is-out"}" data-spot="${esc(e.at)}" style="left:${(mins(e.at) / 14.4).toFixed(2)}%" data-tip="${esc(`${localHM(e.at)}, ${e.name || e.who}: ${e.action}`)}"></u>`).join("")}</i></p>`).join("")}</div>` : "";
      window.rxtBook?.();
    };
    // Everyone in the log, each with a seal of their own. Press one to read only what they did.
    const people = () => {
      const by = new Map(); rows.forEach((e) => { const x = by.get(e.who) || { who: e.who, name: e.name || e.who, role: e.role, n: 0, last: e.at }; x.n++; if (e.at > x.last) x.last = e.at; by.set(e.who, x); });
      $("#au-people").innerHTML = [...by.values()].map((x) => `<button data-who="${esc(x.who)}" aria-pressed="false"><canvas class="seal" data-seal="${esc(x.who)}" aria-hidden="true"></canvas><b>${esc(x.name)}</b><span>${esc(x.who)}${x.role ? " · " + esc(x.role) : ""}</span><span>${plural(x.n, "entry", "entries")}, last ${esc(ago(x.last))}</span></button>`).join("");
      document.querySelectorAll("#au-people button").forEach((b) => { b.onclick = () => { $("#au-who").value = $("#au-who").value === b.dataset.who ? "" : b.dataset.who; draw(); }; });
      window.rxtSeals?.();
      $("#au-head").innerHTML = rows.length ? `${engraved(num(rows.length))} <span>${rows.length === 1 ? "thing" : "things"} done from here</span>` : "<span>Who did what</span>";
      window.rxtTitle?.();
    };
    const take = (d) => {
      if (d.disabled) {
        $("#au-people").hidden = $("#au-hours").hidden = true; $("#audit").innerHTML = '<div class="callout warn"><strong>The activity log is not switched on</strong>Bind a KV namespace called AUDIT in Cloudflare (step 5 of the setup guide).</div>';
        return;
      }
      rows.push(...d.entries);
      people();
      const now = $("#au-who").value, names = [...new Map(rows.map((e) => [e.who, e.name || e.who])).entries()];
      $("#au-who").innerHTML = `<option value="">Everyone</option>${names.map(([k, n]) => `<option value="${esc(k)}">${esc(n)}</option>`).join("")}`;
      $("#au-who").value = now;
      draw();
      $("#more").innerHTML = d.cursor ? '<button class="btn btn-ghost">Load more</button>' : "";
      if (d.cursor) $("#more button").onclick = async (ev) => {
        ev.target.disabled = true;
        try { const m = await api(`/api/audit?cursor=${encodeURIComponent(d.cursor)}`); if (v.live()) take(m); } catch (e) { oops(e); ev.target.disabled = false; }
      };
    };
    $("#au-q").oninput = draw;
    $("#au-who").onchange = draw;
    take(first);
  };

  // intel.js (Analytics intelligence, Learning, Trends), and find.js (search) use these
  window.rxtApp = { engraved, pages, $, esc, api, cached, peek, num, num1, cap, plural, fmtDate, ago, dayLabel, setOffset, page, route, refresh, hideTip,
    openModal, closeModal, confirmBox, toast, oops, bust, noteStyles, canPost, isAdmin, thumbs, query,
    postList, folderOf, mediaFor, whereDay, openPost, publishDraft, logout, TITLES,
    get me() { return state.me; }, get route0() { return lastRoute; } };

  // Start after every script on the page has run.
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
