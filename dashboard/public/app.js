// RXT Marketing dashboard: a small single-page app with no build step.
// All data comes from /api/*, which signs requests to GitHub on the server.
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
    const r = await fetch(path, {
      method: opts.method || "GET",
      headers: opts.body ? { "Content-Type": "application/json" } : {},
      body: opts.body ? JSON.stringify(opts.body) : undefined,
      credentials: "same-origin",
    });
    let data = null;
    try { data = await r.json(); } catch { /* empty */ }
    if (r.status === 401 && !opts.allow401) {
      // The 12-hour session ran out: go back to the sign-in sheet and return to this page afterwards.
      state.me = null;
      bust();
      showSignIn("Your session ended. Please sign in again.");
      throw new Error("please sign in");
    }
    if (!r.ok) throw new Error((data && data.error) || `request failed (${r.status})`);
    return data;
  }

  async function cached(path, seconds = 30) {
    const hit = state.cache[path];
    if (hit && Date.now() - hit.at < seconds * 1000) return hit.data;
    const data = await api(path);
    state.cache[path] = { at: Date.now(), data };
    return data;
  }

  function bust() { state.cache = {}; }

  function toast(msg, ms = 3500) {
    const t = $("#toast");
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => { t.hidden = true; }, ms);
  }

  const nf = new Intl.NumberFormat("en-IN");
  const num = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : nf.format(Math.round(v)));
  const num1 = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : (Math.round(v * 10) / 10).toLocaleString("en-IN"));
  const cap = (s) => (s ? String(s).charAt(0).toUpperCase() + String(s).slice(1) : "");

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

  // ---------------------------------------------------------------- tooltip

  const tip = $("#tooltip");
  function showTip(html, ev) {
    tip.innerHTML = html;
    tip.hidden = false;
    moveTip(ev);
  }
  function moveTip(ev) {
    const pad = 14;
    let x = ev.clientX + pad;
    let y = ev.clientY + pad;
    const r = tip.getBoundingClientRect();
    if (x + r.width > window.innerWidth - 8) x = ev.clientX - r.width - pad;
    if (y + r.height > window.innerHeight - 8) y = ev.clientY - r.height - pad;
    tip.style.left = `${Math.max(8, x)}px`;
    tip.style.top = `${Math.max(8, y)}px`;
  }
  function hideTip() { tip.hidden = true; }
  document.addEventListener("pointerover", (ev) => {
    const el = ev.target.closest("[data-tip]");
    if (el) showTip(el.getAttribute("data-tip"), ev);
  });
  document.addEventListener("pointermove", (ev) => { if (!tip.hidden) moveTip(ev); });
  document.addEventListener("pointerout", (ev) => { if (ev.target.closest("[data-tip]")) hideTip(); });

  // ---------------------------------------------------------------- modal

  let onModalClose = null;
  function openModal(html, onOpen, onClose) {
    if (!$("#modal").hidden) closeModal();
    onModalClose = onClose || null;
    $("#modal-body").innerHTML = html;
    $("#modal").hidden = false;
    document.body.style.overflow = "hidden";
    if (onOpen) onOpen($("#modal-body"));
    $(".modal-close").focus();
  }
  function closeModal() {
    const v = $("#modal-body video");
    if (v) { v.pause(); if (v.src.startsWith("blob:")) URL.revokeObjectURL(v.src); }
    $("#modal").hidden = true;
    $("#modal-body").innerHTML = "";
    document.body.style.overflow = "";
    const done = onModalClose;
    onModalClose = null;
    if (done) done();
  }
  $(".modal-close").addEventListener("click", closeModal);
  $("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#modal").hidden) closeModal(); });

  function confirmBox({ title, body, ok = "Confirm", danger = false }) {
    return new Promise((resolve) => {
      openModal(`<h2 id="modal-title">${esc(title)}</h2><div class="stack" style="gap:12px">${body}</div>
        <div class="row" style="margin-top:18px;justify-content:flex-end">
          <button class="btn btn-ghost" data-act="no">Cancel</button>
          <button class="btn ${danger ? "btn-danger" : ""}" data-act="yes">${esc(ok)}</button></div>`, (el) => {
        el.querySelector('[data-act="no"]').onclick = () => closeModal();
        el.querySelector('[data-act="yes"]').onclick = () => { resolve(true); closeModal(); };
      }, () => resolve(false)); // Cancel, ×, Esc and a click outside all mean "no"
    });
  }

  // ---------------------------------------------------------------- sign in

  async function boot() {
    try {
      state.config = await api("/api/config");
    } catch (e) {
      state.config = {};
    }
    setupSignIn();
    const errMatch = /signin-error=([^&]+)/.exec(location.hash);
    if (errMatch) {
      history.replaceState(null, "", "#top");
      showLanding();
      openSignIn(decodeURIComponent(errMatch[1]));
      return;
    }
    try {
      state.me = await api("/api/me", { allow401: true });
      startApp();
    } catch {
      showLanding();
    }
  }

  // The landing page is the signed-out face of the site. Every link that needs data
  // (the nav pills, the hero buttons) opens the sign-in sheet and goes there afterwards.
  let wanted = null;

  function showLanding() {
    clearTimers();
    closeModal();
    document.body.classList.remove("app", "menu-open");
    setMore(false);
    document.body.classList.add("landing");
    document.documentElement.classList.add("landing-lock");
    page.innerHTML = "";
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

  function setupSignIn() {
    const c = state.config || {};
    $("#github-btn").hidden = !c.github;
    $("#dev-btn").hidden = !c.devLogin;
    $("#signin-setup").hidden = !!c.googleClientId || c.github || c.devLogin;
    $("#dev-btn").onclick = async () => {
      try { state.me = await api("/api/auth/dev", { method: "POST", body: {} }); startApp(); } catch (e) { signInError(e.message); }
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
    s.onerror = () => signInError("Could not load Google sign-in. Check your connection and try again.");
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

  async function onGoogle(resp) {
    try {
      state.me = await api("/api/auth/google", { method: "POST", body: { credential: resp.credential }, allow401: true });
      startApp();
    } catch (e) {
      signInError(e.message);
    }
  }

  function startApp() {
    closeSignIn();
    document.body.classList.remove("landing");
    document.body.classList.add("app");
    document.documentElement.classList.remove("landing-lock");
    if (wanted) { history.replaceState(null, "", wanted); wanted = null; }
    else if (!location.hash.startsWith("#/")) history.replaceState(null, "", "#/");
    const me = state.me;
    $("#me").innerHTML = `<div class="who">${me.picture ? `<img src="${esc(me.picture)}" alt="" referrerpolicy="no-referrer">` : ""}
      <span class="name" title="${esc(me.email || me.github)}">${esc(me.name || me.email)}</span></div>
      <span class="badge ${me.role === "admin" ? "brand" : ""}">${esc(cap(me.role))}</span>
      <button class="btn btn-ghost btn-sm" id="logout">Sign out</button>`;
    // The phone "More" sheet shows who is signed in and holds Sign out too.
    $("#more-me").innerHTML = `${me.picture ? `<img src="${esc(me.picture)}" alt="" referrerpolicy="no-referrer">` : `<span class="more-avatar">${esc((me.name || me.email || "?").trim().charAt(0).toUpperCase())}</span>`}
      <span class="more-who"><b>${esc(me.name || me.email || me.github)}</b><small>${esc(cap(me.role))}${me.email && me.name ? ` · ${esc(me.email)}` : ""}</small></span>
      <button class="btn btn-ghost btn-sm" id="logout-more">Sign out</button>`;
    const logout = async () => {
      setMore(false);
      await api("/api/auth/logout", { method: "POST", body: {} }).catch(() => {});
      if (window.google?.accounts?.id) google.accounts.id.disableAutoSelect();
      state.me = null;
      bust();
      history.replaceState(null, "", "#top");
      showLanding();
    };
    $("#logout").onclick = logout;
    $("#logout-more").onclick = logout;
    route();
  }

  const canPost = () => state.me && (state.me.role === "admin" || state.me.role === "editor");
  const isAdmin = () => state.me && state.me.role === "admin";

  // ---------------------------------------------------------------- router

  const pages = {};
  window.addEventListener("hashchange", () => { if (state.me) route(); });
  // The logo points at the landing page's #top; once signed in it means "Overview".
  $(".logo").addEventListener("click", (e) => {
    if (!state.me) return;
    e.preventDefault();
    if (location.hash === "#/") route(); else location.hash = "#/";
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
  // Drag the sheet down to close it.
  (() => {
    const box = moreSheet.querySelector(".more-box");
    let y0 = null, dy = 0;
    box.addEventListener("touchstart", (e) => { y0 = e.touches[0].clientY; dy = 0; box.style.transition = "none"; }, { passive: true });
    box.addEventListener("touchmove", (e) => {
      if (y0 == null) return;
      dy = Math.max(0, e.touches[0].clientY - y0);
      box.style.transform = `translateY(${dy}px)`;
    }, { passive: true });
    box.addEventListener("touchend", () => {
      box.style.transition = "";
      if (dy > 80) setMore(false); else box.style.transform = "";
      y0 = null;
    });
  })();
  const morePages = ["slots", "genres", "music", "styles", "analytics", "runs", "alerts", "reports", "audit"];

  let lastRoute = "";
  function route() {
    clearTimers();
    hideTip();
    setMore(false);
    const name = (location.hash.replace(/^#\/?/, "").split(/[/?]/)[0]) || "overview";
    const fn = pages[name] || pages.overview;
    const current = pages[name] ? name : "overview";
    document.querySelectorAll(".sidebar a, .tabbar a, .more-links a").forEach((a) => {
      const on = a.dataset.page === current;
      a.classList.toggle("active", on);
      if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    moreBtn.classList.toggle("active", morePages.includes(current));
    // Cards fade in when you open a page, not on the 30-second refresh of the same page.
    page.classList.toggle("enter", current !== lastRoute);
    lastRoute = current;
    page.innerHTML = `<div class="empty"><span class="spinner"></span> Loading…</div>`;
    Promise.resolve(fn()).then(() => {
      document.dispatchEvent(new Event("rxt:page"));    // app3d.js adds the page's 3D emblem
    }, (e) => {
      page.innerHTML = `<div class="callout bad"><strong>Could not load this page</strong>${esc(e.message)}</div>`;
    });
    page.focus({ preventScroll: true });
    window.scrollTo(0, 0);
    updateAlertCount();
  }

  // The red number next to "Alerts" in the menu: open bot alerts (GitHub issues labelled bot-alert).
  function updateAlertCount() {
    cached("/api/alerts", 60).then((a) => {
      ["#alert-count", "#alert-count-more"].forEach((sel) => {
        const el = $(sel);
        if (!el) return;
        el.textContent = a.open.length;
        el.hidden = !a.open.length;
      });
      const dot = $("#more-dot");
      if (dot) dot.hidden = !a.open.length;
    }).catch(() => {});
  }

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

  function score(m, weights) {
    if (!m) return null;
    const w = Object.keys(weights || {}).length ? weights : { reach: 1, shares: 5, saved: 3, comments: 2, likes: 1 };
    return Object.entries(w).reduce((s, [k, v]) => s + v * (Number(m[k]) || 0), 0);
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

  function runRow(r) {
    const l = runLabel(r);
    return `<div class="run" data-run="${r.id}">
      ${l.badge}
      <div><div class="title">${esc(l.wf)}${l.quick ? ' <span class="muted small">no post due</span>' : ""}</div>
      <div class="sub">${esc(fmtDate(r.created_at))} ${tzLabel()} · ${esc(l.how)}${l.secs ? ` · ${Math.max(1, Math.round(l.secs / 60))} min` : ""}</div>
      <div class="run-steps"></div></div>
      <div class="row"><button class="btn btn-ghost btn-sm" data-steps="${r.id}">Steps</button><a class="btn btn-ghost btn-sm" href="${esc(r.url)}" target="_blank" rel="noopener">GitHub</a></div>
    </div>`;
  }

  function stepIcon(s) {
    if (s.status !== "completed") return s.status === "in_progress" ? '<span class="spinner"></span>' : '<span class="muted">○</span>';
    return { success: '<span style="color:var(--good)">✓</span>', skipped: '<span class="muted">–</span>', failure: '<span style="color:var(--bad)">✕</span>', cancelled: '<span class="muted">⊘</span>' }[s.conclusion] || "•";
  }

  async function loadSteps(container, id) {
    const box = container.querySelector(".run-steps");
    box.innerHTML = '<span class="spinner"></span>';
    try {
      const { jobs } = await api(`/api/run?id=${id}`);
      box.innerHTML = jobs.map((j) => `<ul class="steps">${j.steps.filter((s) => !/^(Set up job|Complete job|Post )/.test(s.name))
        .map((s) => `<li><span class="ic">${stepIcon(s)}</span><span class="${s.conclusion === "skipped" ? "muted" : ""}">${esc(s.name)}</span></li>`).join("")}</ul>`).join("") || '<p class="muted small">No steps yet.</p>';
    } catch (e) {
      box.innerHTML = `<p class="error small">${esc(e.message)}</p>`;
    }
  }

  function wireRuns(root) {
    root.querySelectorAll("[data-steps]").forEach((b) => {
      b.onclick = () => {
        const row = b.closest(".run");
        const box = row.querySelector(".run-steps");
        if (box.innerHTML.trim()) { box.innerHTML = ""; return; }
        loadSteps(row, b.dataset.steps);
      };
    });
  }

  // ---------------------------------------------------------------- Overview

  pages.overview = async function () {
    const o = await cached("/api/overview", 20);
    setOffset(o.schedule.utc_offset);
    const t = today(o);
    const s = o.schedule;
    const now = localMinutes();
    const draft = o.latest && !o.latest.posted ? o.latest : null;
    const busy = activeRun(o.runs);
    const lastPost = (o.published || []).slice(-1)[0];
    const failed = (o.runs || []).filter((r) => r.status === "completed" && r.conclusion === "failure" && Date.now() - Date.parse(r.created_at) < 2 * 86400e3);

    const plan = planFor(o.slotPlan, t.day, s);
    const slotCards = Object.entries(s.slots || {}).map(([name, v]) => {
      const p = t.posts.find((x) => whereSlot(x, s) === name);
      if (!plan.slots[name] && !p) {
        return `<div class="slot off"><div class="slot-name">${esc(name)} <span class="badge">Off today</span></div>
          <div class="muted small">${esc(v.window[0])}–${esc(v.window[1])} ${tzLabel()}</div><div class="muted small">Not in the slot plan</div></div>`;
      }
      const [a, b] = v.window.map(hmToMin);
      const open = !p && now >= a && now < b;
      const ours = !p && now < b && queuedFor(o, name);
      const status = p ? `<span class="badge good">Posted ${p.at ? localHM(p.at) : ""}</span>`
        : open ? '<span class="badge info">Open now</span>' : now >= b ? '<span class="badge warn">Missed</span>' : '<span class="badge">Later</span>';
      return `<div class="slot ${p ? "done" : open ? "now" : ""}">
        <div class="slot-name">${esc(name)} ${status}</div>
        <div class="muted small">${esc(v.window[0])}–${esc(v.window[1])} ${tzLabel()}</div>
        ${!p && !ours ? `<div class="small">${esc(planText(plan.slots[name], o.reels, name))}</div>` : ""}
        ${p ? `<div class="small"><b>${esc(p.topic)}</b><br><span class="muted">${esc(cap(p.content_type || p.angle || ""))}${p.format ? " · " + esc(cap(p.format)) : ""}</span></div>` : ""}
        ${ours ? `<div class="small"><a href="#/queue"><span class="badge brand">Ours</span> ${esc(ours.topic || "")}</a><br><span class="muted">${esc(kindLabel(ours))} from the queue</span></div>` : ""}
      </div>`;
    }).join("");
    const extras = t.posts.filter((x) => !(s.slots || {})[whereSlot(x, s)]);

    page.innerHTML = `
      <div class="page-head"><div><h1>Today, <em>at a glance</em></h1><p class="muted">${esc(o.brand || "RXT")} ${o.handle ? "· " + esc(o.handle) : ""} · times in ${tzLabel()}</p></div>
        ${canPost() ? '<a class="btn" href="#/new">New post</a>' : ""}</div>
      ${o.alerts && o.alerts.length ? `<div class="callout bad" style="margin-bottom:16px"><strong>${o.alerts.length} open alert${o.alerts.length > 1 ? "s" : ""} from the bot</strong>
        <span>${o.alerts.slice(0, 3).map((a) => `${esc(alertName(a.title))} <span class="muted small">(${esc(ago(a.updated_at))})</span>`).join(" · ")} · <a href="#/alerts">See alerts</a></span></div>`
      : failed.length ? `<div class="callout bad" style="margin-bottom:16px"><strong>${failed.length} run${failed.length > 1 ? "s" : ""} failed in the last 2 days</strong><span><a href="#/runs">See Runs</a> for details.</span></div>` : ""}
      <!-- today in numbers first, then the two settings side by side (no half-empty rows) -->
      <div class="tiles ov-stats">
        <div class="tile"><div class="label">Posted today</div><div class="value key">${t.posts.length} <span class="of">of ${Math.min(s.max_per_day || 3, Object.keys(plan.slots).length)}</span></div><div class="sub">${esc(dayLabel(t.day))}</div></div>
        <div class="tile ov-last"><div class="label">Last post</div><div class="value">${lastPost ? esc(ago(lastPost.at)) : "–"}</div><div class="sub">${lastPost ? esc(lastPost.topic) : ""}</div></div>
        <div class="tile"><div class="label">Bot right now</div><div class="value value-badge">${busy ? `<span class="badge info"><span class="dot pulse"></span>${esc(runLabel(busy).wf)}</span>` : '<span class="badge">Idle</span>'}</div><div class="sub">${busy ? "started " + esc(ago(busy.created_at)) : "checks every 30 min in each window"}</div></div>
        <div class="tile" id="followers-tile" ${o.liveEnabled ? "" : "hidden"}><div class="label">Followers</div><div class="value" id="followers">–</div><div class="sub">live from Instagram</div></div>
      </div>
      <div class="tiles ov-controls">
        <div class="tile ov-control"><div class="label">Publishing mode</div>
          <div style="margin-top:8px"><div class="seg" id="mode" role="radiogroup" aria-label="Publishing mode">
            <button data-v="auto" role="radio" aria-checked="${o.autoPublish}" class="${o.autoPublish ? "on" : ""}" ${isAdmin() ? "" : "disabled"}>Auto-publish</button>
            <button data-v="manual" role="radio" aria-checked="${!o.autoPublish}" class="${o.autoPublish ? "" : "on"}" ${isAdmin() ? "" : "disabled"}>Manual approval</button></div></div>
          <div class="sub" style="margin-top:6px">${o.autoPublish ? "Posts go to Instagram by themselves" : "Each post waits here for a preview and Publish"}${isAdmin() ? "" : " · admins can change this"}</div></div>
        <div class="tile ov-control"><div class="label">Reel model</div>
          <div style="margin-top:8px"><div class="seg" id="reel-model" role="radiogroup" aria-label="Reel model">
            ${["opus", "sonnet"].map((m) => `<button data-v="${m}" role="radio" aria-checked="${o.reelModel === m}" class="${o.reelModel === m ? "on" : ""}" ${isAdmin() ? "" : "disabled"}>${m === "opus" ? "Opus" : "Sonnet"}</button>`).join("")}</div></div>
          <div class="sub" style="margin-top:6px">${o.reelModel === "sonnet" ? "Sonnet first, Opus if it fails: lighter on your Claude usage" : "Opus first, Sonnet if it fails: best quality"}${isAdmin() ? "" : " · admins can change this"}</div></div>
        <div class="tile ov-control"><div class="label">Reel style</div>
          <div class="value" style="margin-top:8px;font-size:20px">${o.reelStyle ? (o.reelStyle.rotate ? "Rotating" : esc(o.reelStyle.name)) : "–"}</div>
          <div class="sub" style="margin-top:6px">${o.reelStyle && o.reelStyle.rotate ? "Each Reel takes the next style in turn" : `The default look for new Reels${o.reelStyle ? ` (${o.reelStyle.engine === "web3d" ? "web 3D" : "Blender"})` : ""}`} · <a href="#/styles">${canPost() ? "Change on Styles" : "See styles"}</a></div></div>
      </div>
      ${draft ? `<div class="card" id="draft"><div class="card-head"><h2>Waiting to publish</h2><span class="badge warn">Draft</span></div>
        <div class="row" style="align-items:flex-start;gap:16px">
          <div style="width:120px" class="thumb" id="draft-thumb"></div>
          <div style="flex:1;min-width:200px;gap:8px" class="stack">
            <div><b>${esc(draft.topic)}</b><div class="muted small">${esc(cap(draft.format || "carousel"))} · ${esc(cap(draft.content_type || ""))} · made for ${esc(draft.slot || "today")} ${esc(dayLabel(draft.local_day || draft.day))}</div></div>
            <div class="row"><button class="btn btn-sm" id="draft-view">Preview${canPost() ? " and publish" : ""}</button>${canPost() ? '<button class="btn btn-sm btn-ghost" id="draft-posted" title="You put it on Instagram yourself: the bot will not post it">Mark as posted</button>' : ""}</div>
          </div></div></div>` : ""}
      <div class="card"><div class="card-head"><h2>Today's calendar</h2><span class="muted small">${esc(dayLabel(t.day))} · ${Object.keys(plan.slots).length} slot${Object.keys(plan.slots).length === 1 ? "" : "s"} · <a href="#/slots">${canPost() ? "Change slots" : "Slot plan"}</a></span></div>
        <div class="slots">${slotCards}</div>
        ${extras.length ? `<p class="small muted" style="margin:10px 0 0">Plus ${extras.length} extra post${extras.length > 1 ? "s" : ""} made with "Post anyway".</p>` : ""}
      </div>
      <div class="grid grid-2" style="margin-top:16px">
        <div class="card"><div class="card-head"><h2>Latest posts</h2><a href="#/posts" class="small">All posts</a></div><div class="post-grid compact" id="latest-posts"><div class="empty"><span class="spinner"></span></div></div></div>
        <div class="card"><div class="card-head"><h2>Recent runs</h2><a href="#/runs" class="small">All runs</a></div><div id="recent-runs">${(o.runs || []).filter((r) => !runLabel(r).quick).slice(0, 5).map(runRow).join("") || '<p class="empty">No runs yet.</p>'}</div></div>
      </div>`;

    wireRuns($("#recent-runs"));
    document.querySelectorAll("#mode button").forEach((b) => {
      b.onclick = async () => {
        const enable = b.dataset.v === "auto";
        if (!isAdmin() || enable === o.autoPublish) return;
        const ok = await confirmBox(enable
          ? { title: "Switch to auto-publish?", body: "<p>The bot will publish each new post to Instagram as soon as it is made, up to 3 a day.</p>" + (draft ? "<p class=\"muted small\">The draft waiting now is not published by this; publish it from the Overview if you want it out.</p>" : ""), ok: "Switch to auto-publish" }
          : { title: "Switch to manual approval?", body: "<p>The bot keeps making posts on schedule, but each one waits on this Overview page. Someone previews it and presses <b>Publish</b> to send it to Instagram.</p><div class=\"callout warn\"><strong>Approve each draft before the next slot</strong>Only the newest draft can be published: when the next slot makes a new post, an unapproved draft is replaced.</div><p class=\"muted small\">This sets the AUTO_PUBLISH repository variable to false.</p>", ok: "Switch to manual approval" });
        if (!ok) return;
        try {
          await api("/api/autopublish", { method: "POST", body: { enabled: enable } });
          toast(enable ? "Auto-publish is on" : "Manual approval is on");
          bust();
          route();
        } catch (e) { toast(e.message, 6000); }
      };
    });
    document.querySelectorAll("#reel-model button").forEach((b) => {
      b.onclick = async () => {
        if (!isAdmin() || b.dataset.v === o.reelModel) return;
        try {
          await api("/api/reelmodel", { method: "POST", body: { model: b.dataset.v } });
          toast(`Reels now use ${b.dataset.v === "opus" ? "Opus" : "Sonnet"} first`);
          bust();
          route();
        } catch (e) { toast(e.message, 6000); }
      };
    });
    if (draft) {
      const files = (await cached("/api/posts", 30).catch(() => null)) || { folders: {}, rawBase: "" };
      const imgs = mediaFor(draft, files);
      if (!$("#draft-thumb")) return; // the person already moved to another page
      $("#draft-thumb").innerHTML = imgs[0] ? `<img src="${esc(imgs[0])}" alt="">` : "";
      $("#draft-thumb").onclick = $("#draft-view").onclick = () => openPost({ ...draft, draft: true }, files, canPost() ? () => publishDraft(o, draft) : null);
    }
    if (draft && $("#draft-posted")) $("#draft-posted").onclick = () => markDraftPosted(draft);
    // latest posts + followers, after the main render
    cached("/api/posts", 30).then((p) => {
      const list = postList(p, o.schedule).slice(0, 3);
      const live = state.cache["/api/live"]?.data;
      $("#latest-posts").innerHTML = list.map((x) => postCard(x, p, live, true)).join("") || '<p class="empty">No posts yet.</p>';
      wirePostCards($("#latest-posts"), list, p);
    }).catch((e) => { $("#latest-posts").innerHTML = `<p class="error small">${esc(e.message)}</p>`; });
    if (o.liveEnabled) cached("/api/live", 300).then((l) => { if (l.account) $("#followers").textContent = num(l.account.followers_count); }).catch(() => {});
    if (busy) state.timers.push(setInterval(() => { bust(); if (location.hash.replace(/^#\/?/, "") === "" && $("#modal").hidden) route(); }, 30000));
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
      const res = await api("/api/publish", { method: "POST", body: { force } });
      toast("Publishing started. It takes a few minutes.");
      bust();
      location.hash = `#/runs?watch=publish&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
    } catch (e) { toast(e.message, 6000); }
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
      route();
    } catch (e) { toast(e.message, 6000); }
  }

  // the checkbox lives inside the confirm box, which is removed on close: remember its value
  document.addEventListener("change", (e) => {
    if (e.target.id !== "pub-force") return;
    publishDraft.force = e.target.checked;
    const yes = $('#modal [data-act="yes"]');
    if (yes) yes.disabled = !e.target.checked;
  });

  // ---------------------------------------------------------------- New post

  pages.new = async function () {
    const [o, gd] = await Promise.all([cached("/api/overview", 15), cached("/api/slots", 15).catch(() => ({ genres: [] }))]);
    const genres = gd.genres || [];
    noteGenres(genres);
    const styles = gd.styles || [];
    noteStyles(styles);
    setOffset(o.schedule.utc_offset);
    if (!canPost()) {
      page.innerHTML = `<h1>Make a <em>new post</em></h1><div class="callout">Your role is <b>viewer</b>, so you can see everything but not make posts. Ask an admin to make you an editor.</div>`;
      return;
    }
    const slots = Object.entries(o.schedule.slots || {});
    page.innerHTML = `
      <div class="page-head"><div><h1>Make a <em>new post</em></h1><p class="muted">Make a post right now instead of waiting for the calendar.</p></div></div>
      <div class="grid grid-2">
        <form class="card" id="new-form">
          <fieldset><legend>Slot</legend><div class="choices">
            <label class="choice"><input type="radio" name="slot" value="next" checked><span>Next open slot<small>recommended</small></span></label>
            ${slots.map(([n, v]) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}"><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}
          </div></fieldset>
          <fieldset><legend>Format</legend><div class="choices">
            <label class="choice"><input type="radio" name="format" value="auto" checked><span>Let the bot decide<small>follows the slot plan</small></span></label>
            <label class="choice"><input type="radio" name="format" value="carousel"><span>Carousel<small>7 slides</small></span></label>
            <label class="choice"><input type="radio" name="format" value="reel"><span>Reel<small>20–35 s video</small></span></label>
          </div></fieldset>
          ${genres.length ? `<fieldset id="genre-box"><legend>Reel genre</legend>
            <select name="genre" class="genre-select"><option value="auto">Follow the slot plan (or take turns)</option>${genres.map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select>
            <p class="small muted" style="margin:6px 0 0">Used if this post is a Reel. Claude follows the genre's prompt and invents a brand-new Reel. <a href="#/genres">Edit genres</a></p></fieldset>` : ""}
          ${styles.length > 1 ? `<fieldset id="style-box"><legend>Reel style</legend>
            <select name="style" class="genre-select"><option value="auto">Follow the slot plan (or ${gd.rotate ? "take turns: Rotate is on" : `the default${gd.defaultStyle ? `: ${esc(styleName(gd.defaultStyle))}` : ""}`})</option>${styles.map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select>
            <p class="small muted" style="margin:6px 0 0">How the Reel looks. Claude still makes it from scratch. <a href="#/styles">See styles</a></p></fieldset>` : ""}
          <fieldset><legend>Limits</legend>
            <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits: ${o.schedule.max_per_day || 3} posts a day, ${o.schedule.min_gap_minutes || 150} min apart, one per slot.</span></span></label>
          </fieldset>
          <button class="btn" type="submit" id="go">Make the post</button>
        </form>
        <div class="stack">
          <div class="card" id="prediction"></div>
          <div class="card"><h2>Today so far</h2><div id="today-mini"></div></div>
        </div>
      </div>`;

    const t = today(o);
    $("#today-mini").innerHTML = t.posts.length ? `<table><tbody>${t.posts.map((p) => `<tr><td>${p.at ? localHM(p.at) : ""}</td><td>${esc(cap(whereSlot(p, o.schedule)))}</td><td>${esc(p.topic)}</td><td>${esc(cap(p.format || "carousel"))}</td></tr>`).join("")}</tbody></table>` : '<p class="muted">Nothing posted yet today.</p>';

    const form = $("#new-form");
    const read = () => ({ slot: form.slot.value, format: form.format.value, force: form.force.checked, genre: form.genre ? form.genre.value : "auto", style: form.style ? form.style.value : "auto" });
    const update = () => {
      if ($("#genre-box")) $("#genre-box").hidden = form.format.value === "carousel";
      if ($("#style-box")) $("#style-box").hidden = form.format.value === "carousel";
      const p = predict(o, read());
      $("#prediction").innerHTML = `<h2>What will happen</h2>
        <div class="callout ${p.runs ? (p.publishes ? "good" : "info") : "warn"}"><strong>${p.runs ? (p.publishes ? "A new post will be made and published" : "A new post will be made, not published yet") : "Nothing will be posted"}</strong>${esc(p.why)}</div>
        ${p.warnings.length ? `<div class="callout warn" style="margin-top:10px"><strong>Heads up</strong><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : ""}
        ${p.notes.length ? `<ul class="small muted" style="margin:12px 0 0;padding-left:18px">${p.notes.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}`;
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
        toast(err.message, 7000);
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
    return `<div class="q-thumb"><img src="${esc(q.rawBase + m)}" alt="" loading="lazy">${queuedMedia(x).length > 1 ? `<span class="q-count">${queuedMedia(x).length}</span>` : ""}</div>`;
  }

  function queueRow(x, q) {
    const s = queueStatus(x, q);
    const open = !x.used;
    return `<div class="q-row" data-id="${esc(x.id)}">
      ${queueThumb(x, q)}
      <div class="q-main">
        <div class="title">${esc(x.topic || x.id)}</div>
        <div class="muted small">${esc(kindLabel(x))} · ${esc(weekday(x.not_before || ""))} ${esc(dayLabel(x.not_before))}, ${esc(cap(x.slot))} · ${esc(ANGLE_LABEL[x.angle] || cap(x.angle || "educational"))}${x.added_by ? ` · added by ${esc(x.added_by)}` : ""}</div>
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
        if (x) return `<td><button class="q-chip ${on ? "" : "q-off"}" data-open="${esc(x.id)}" title="${esc(x.topic || "")}"><b>${esc(kindLabel(x))}</b><span>${esc(x.topic || x.id)}</span></button></td>`;
        const gone = i === 0 && (t.done.has(name) || localMinutes() >= hmToMin(v.window[1]));
        if (gone) return `<td><span class="q-free muted">${t.done.has(name) ? "Posted" : on ? "Closed" : "Off"}</span></td>`;
        if (!on) return `<td><span class="q-free q-off muted" title="Off in the slot plan">Off</span></td>`;
        const label = on.format === "auto" ? "Bot post" : `Bot ${FORMAT_LABEL[on.format].toLowerCase()}`;
        return `<td>${canPost() ? `<button class="q-free" data-pick="${day}|${esc(name)}">${esc(label)}<span>+ add ours</span></button>` : `<span class="q-free muted">${esc(label)}</span>`}</td>`;
      }).join("");
      rows.push(`<tr><th scope="row">${esc(weekday(day))} <span class="muted">${esc(i === 0 ? "today" : fmtDate(`${day}T06:30:00Z`, false))}</span></th>${cells}</tr>`);
    }
    return `<div class="q-cal-wrap"><table class="q-cal"><thead><tr><th></th>${slots.map(([n, v]) => `<th>${esc(cap(n))}<span class="muted small">${esc(v.window[0])}–${esc(v.window[1])}</span></th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
  }

  pages.queue = async function () {
    const q = await cached("/api/queue", 15);
    setOffset(q.schedule.utc_offset);
    const t = today(q);
    const items = q.items || [];
    const waiting = items.filter((x) => !x.used).sort((a, b) => (a.not_before + a.slot).localeCompare(b.not_before + b.slot));
    const done = items.filter((x) => x.used).sort((a, b) => (b.used.local_day || "").localeCompare(a.used.local_day || "")).slice(0, 12);
    const slots = Object.entries(q.schedule.slots || {});
    page.innerHTML = `
      <div class="page-head"><div><h1>Our own <em>posts</em></h1><p class="muted">Upload a Reel, a photo or a carousel and pick its day and slot. The calendar posts it then, instead of making a post itself.</p></div></div>
      <div class="grid grid-2 q-top">
        ${canPost() ? `<form class="card" id="q-form" novalidate>
          <h2 style="margin-bottom:14px">Add a post</h2>
          <fieldset><legend>What is it?</legend><div class="choices">
            <label class="choice"><input type="radio" name="kind" value="reel" checked><span>Reel<small>one video, 3 s to 15 min</small></span></label>
            <label class="choice"><input type="radio" name="kind" value="image"><span>Photo<small>one picture</small></span></label>
            <label class="choice"><input type="radio" name="kind" value="carousel"><span>Carousel<small>2 to 10 pictures</small></span></label>
          </div></fieldset>
          <fieldset><legend id="q-files-label">Video</legend>
            <label class="q-drop" id="q-drop"><input type="file" id="q-file"><span id="q-drop-text">Choose a video</span></label>
            <div class="q-previews" id="q-previews"></div>
            <p class="small muted" id="q-file-hint" style="margin-top:8px"></p>
          </fieldset>
          <fieldset><legend><label for="q-caption">Caption</label></legend>
            <textarea id="q-caption" rows="6" placeholder="The words and hashtags that go under the post"></textarea>
            <p class="small muted" style="margin-top:6px"><span id="q-count">0</span>${q.captionFooter ? ` · this line is added at the end: <i>${esc(q.captionFooter)}</i>` : ""}</p>
          </fieldset>
          <fieldset><legend>When</legend>
            <div class="row" style="gap:12px;align-items:center"><input type="date" id="q-day" min="${t.day}" value="${t.day}" aria-label="Day"><span class="muted small" id="q-day-note"></span></div>
            <div class="choices" style="margin-top:10px">${slots.map(([n, v], i) => `<label class="choice"><input type="radio" name="slot" value="${esc(n)}" ${i === 0 ? "checked" : ""}><span>${esc(cap(n))}<small>${esc(v.window[0])}–${esc(v.window[1])}</small></span></label>`).join("")}</div>
          </fieldset>
          <fieldset><legend><label for="q-angle">Kind of post</label></legend>
            <select id="q-angle">${Object.entries(ANGLE_LABEL).map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("")}</select>
            <p class="small muted" style="margin-top:6px">Only used so the bot balances its own posts around it (for example, one promotional post a day).</p>
          </fieldset>
          <fieldset id="q-cover-box"><legend><label for="q-cover">Cover frame</label></legend>
            <div class="row" style="gap:10px;align-items:center"><input type="number" id="q-cover" min="0" step="0.5" value="1" style="width:90px"><span class="muted small">seconds into the video</span></div>
          </fieldset>
          <fieldset id="q-trial-box"><legend>Trial Reel</legend>
            <label class="check"><input type="checkbox" id="q-trial"><span>Post as a trial Reel<small class="muted" style="display:block">Instagram shows it to people who don't follow us first, so we can test it before our followers see it.</small></span></label>
            <div class="choices" id="q-trial-how" style="margin-top:10px" hidden>
              <label class="choice"><input type="radio" name="trial" value="auto" checked><span>Share if it does well<small>Instagram decides from how it does</small></span></label>
              <label class="choice"><input type="radio" name="trial" value="manual"><span>I'll decide<small>share it in the Instagram app</small></span></label>
            </div>
          </fieldset>
          <div id="q-check"></div>
          <div class="q-progress" id="q-progress" hidden><div></div><span class="small muted"></span></div>
          <button class="btn" type="submit" id="q-go" style="margin-top:12px">Add to the queue</button>
        </form>` : `<div class="card"><h2>Add a post</h2><div class="callout" style="margin-top:10px">Your role is <b>viewer</b>, so you can see the queue but not add to it. Ask an admin to make you an editor.</div></div>`}
        <div class="card"><div class="card-head"><h2>Next ${QUEUE_DAYS} days</h2><span class="muted small">times in ${tzLabel()}</span></div>
          ${queueCalendar(q)}
          <p class="small muted" style="margin-top:10px">Each slot posts one of ours if one is queued, otherwise the bot makes its post as usual. The daily limits still apply: one post per slot, ${q.schedule.max_per_day || 3} a day, ${q.schedule.min_gap_minutes || 150} min apart.</p>
        </div>
      </div>
      <div class="card" style="margin-top:16px"><div class="card-head"><h2>Waiting</h2><span class="muted small">${waiting.length} post${waiting.length === 1 ? "" : "s"}</span></div>
        <div id="q-waiting">${waiting.map((x) => queueRow(x, q)).join("") || '<p class="empty">Nothing queued yet. Add a post and it shows up here and on the calendar.</p>'}</div></div>
      ${done.length ? `<div class="card"><div class="card-head"><h2>Already taken</h2><a href="#/posts" class="small">See them in Posts</a></div><div>${done.map((x) => queueRow(x, q)).join("")}</div></div>` : ""}`;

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
          route();
        } catch (e) { toast(e.message, 7000); }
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
          route();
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
        <div class="q-prev-bar"><span class="small">${k === "carousel" ? `${i + 1}. ` : ""}${esc(p.file.name)} · ${mb(p.file.size)}${p.seconds ? ` · ${Math.round(p.seconds)} s` : ""}</span>
          <span>${k === "carousel" && i > 0 ? `<button type="button" class="btn btn-ghost btn-sm" data-left="${i}" aria-label="Move earlier">←</button>` : ""}<button type="button" class="btn btn-ghost btn-sm" data-rm="${i}" aria-label="Remove">×</button></span></div></div>`).join("");
      $("#q-previews").querySelectorAll("[data-rm]").forEach((b) => { b.onclick = () => { const [p] = picked.splice(Number(b.dataset.rm), 1); URL.revokeObjectURL(p.url); drawFiles(); check(); }; });
      $("#q-previews").querySelectorAll("[data-left]").forEach((b) => { b.onclick = () => { const i = Number(b.dataset.left); [picked[i - 1], picked[i]] = [picked[i], picked[i - 1]]; drawFiles(); }; });
    }

    function check() {
      const p = problems();
      $("#q-count").textContent = `${$("#q-caption").value.trim().length + footer} / 2200 characters`;
      const day = $("#q-day").value;
      $("#q-day-note").textContent = day ? `${weekday(day)}, ${dayLabel(day)}` : "";
      $("#q-check").innerHTML = (p.errors.length && (picked.length || $("#q-caption").value.trim()) ? `<div class="callout bad" style="margin-top:4px"><strong>Before it can be added</strong><ul>${p.errors.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "")
        + (p.warnings.length ? `<div class="callout warn" style="margin-top:8px"><strong>Heads up</strong><ul>${p.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>` : "");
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
      };
    });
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
        bust();
        route();
      } catch (err) {
        bar.hidden = true;
        form.querySelectorAll("input,textarea,select,button").forEach((x) => { x.disabled = false; });
        toast(err.message, 9000);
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
        if (x.status === 401) { state.me = null; bust(); showSignIn("Your session ended. Please sign in again."); reject(new Error("please sign in")); return; }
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

  function postCard(p, files, live, compact) {
    const img = mediaFor(p, files)[0];
    const m = metricsFor(p, files, live);
    const nums = m.measured || m.live;
    return `<button class="post-card" data-key="${esc(folderOf(p))}">
      <div class="thumb">${img ? `<img src="${esc(img)}" alt="" loading="lazy">` : ""}
        <span class="fmt badge ${p.draft ? "warn" : "brand"}">${p.draft ? "Draft" : esc(cap(p.format || "carousel"))}</span></div>
      <div class="body"><div class="topic">${esc(p.topic)}</div>
        ${compact ? "" : `<div class="meta">${esc(dayLabel(whereDay(p)))}${p.slot ? " · " + esc(cap(p.slot)) : ""} · ${esc(cap(p.content_type || p.angle || ""))}</div>`}
        ${nums && !compact ? `<div class="nums"><span><b>${num(nums.reach)}</b> reach</span><span><b>${num(nums.saved)}</b> saves</span><span><b>${num(nums.shares)}</b> shares</span></div>` : ""}
      </div></button>`;
  }

  function wirePostCards(root, list, files) {
    root.querySelectorAll(".post-card").forEach((el) => {
      el.onclick = () => openPost(list.find((p) => folderOf(p) === el.dataset.key), files);
    });
  }

  // ---------------------------------------------------------------- Reel genres

  // Harish's own kinds of Reel (2026-12-06). Each genre is a name and a prompt, a creative brief
  // Claude follows to invent a brand-new Reel: not a list of ideas, and nothing about the look.
  // Stored as reel_genres/<id>.md in the repo; the bot's genres.py reads them.
  pages.genres = async function () {
    const d = await api("/api/genres");
    setOffset(d.schedule.utc_offset);
    const genres = d.genres || [];
    noteGenres(genres);
    const edit = canPost();
    const day0 = localDay();
    const plan = planFor(d.slotPlan, day0, d.schedule).slots;
    const usedIn = (id) => Object.entries(plan).filter(([, v]) => v.genre === id && v.format !== "carousel").map(([n]) => cap(n));
    const editing = new URLSearchParams(location.hash.split("?")[1] || "").get("edit") || "";
    const cur = genres.find((g) => g.id === editing) || null;
    page.innerHTML = `
      <div class="page-head"><div><h1>Reel <em>genres</em></h1><p class="muted">Your own kinds of Reel. Each genre is a prompt: Claude follows it and invents a brand-new Reel every time. Genres set the story and content, not the look.</p></div></div>
      <div class="grid grid-2 genres-grid">
        <div class="stack">
          <div class="card"><div class="card-head"><h2>Your genres</h2><span class="muted small">${genres.length} genre${genres.length === 1 ? "" : "s"}</span></div>
            ${genres.length ? genres.map((g) => {
              const used = usedIn(g.id);
              return `<article class="genre-item ${g.id === editing ? "is-editing" : ""}">
                <div class="row" style="justify-content:space-between;align-items:flex-start;gap:10px">
                  <div><b>${esc(g.name)}</b>${used.length ? ` <span class="genre-used">${esc(used.join(", "))} slot${used.length > 1 ? "s" : ""}</span>` : ""}</div>
                  ${edit ? `<div class="row" style="gap:6px"><a class="btn btn-ghost btn-sm" href="#/genres?edit=${esc(g.id)}">Edit</a><button class="btn btn-ghost btn-sm" data-del="${esc(g.id)}">Delete</button></div>` : ""}
                </div>
                <p class="genre-prompt small">${esc(g.prompt)}</p>
              </article>`;
            }).join("") : '<p class="empty">No genres yet, so Claude invents each Reel freely. Add your first genre.</p>'}
          </div>
        </div>
        <div class="stack">
          ${edit ? `<form class="card" id="genre-form">
            <div class="card-head"><h2>${cur ? `Edit “${esc(cur.name)}”` : "Add a genre"}</h2>${cur ? '<a class="small" href="#/genres">Add a new one instead</a>' : ""}</div>
            <label class="field genre-field-row"><span class="small muted">Name</span><input type="text" name="name" maxlength="60" required placeholder="e.g. Mini drama with a twist" value="${esc(cur ? cur.name : "")}"></label>
            <label class="field genre-field-row"><span class="small muted">Prompt: what kind of Reel this is</span><textarea name="prompt" rows="11" maxlength="4000" required placeholder="Describe the kind of story, its structure, the angle and how it should end. Claude invents a new idea inside it every time.">${esc(cur ? cur.prompt : "")}</textarea>
              <small class="muted" id="genre-count"></small></label>
            <div class="row" style="gap:8px"><button class="btn" type="submit" id="genre-save">${cur ? "Save changes" : "Add genre"}</button>${cur ? '<a class="btn btn-ghost" href="#/genres">Cancel</a>' : ""}</div>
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
      </div>`;

    page.querySelectorAll("[data-del]").forEach((b) => {
      b.onclick = async () => {
        const g = genres.find((x) => x.id === b.dataset.del);
        const used = usedIn(g.id);
        if (!(await confirmBox({ title: `Delete “${g.name}”?`, body: `<p>Claude stops using this genre.${used.length ? ` The ${esc(used.join(" and "))} slot${used.length > 1 ? "s" : ""} use${used.length > 1 ? "" : "s"} it now and will take turns through the other genres instead.` : ""}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: "Delete genre", danger: true }))) return;
        b.disabled = true;
        try {
          await api("/api/genres/delete", { method: "POST", body: { id: g.id } });
          ["/api/slots", "/api/overview"].forEach((k) => delete state.cache[k]);
          toast("Genre deleted");
          if (editing === g.id) location.hash = "#/genres"; else route();
        } catch (err) {
          toast(err.message, 6000);
          b.disabled = false;
        }
      };
    });

    page.querySelectorAll(".genre-prompt").forEach((el) => { el.onclick = () => el.classList.toggle("open"); });
    const form = $("#genre-form");
    if (!form) return;
    const count = () => { $("#genre-count").textContent = `${form.prompt.value.trim().length} / 4,000 characters`; };
    form.prompt.addEventListener("input", count);
    count();
    if (cur) { form.scrollIntoView({ block: "start", behavior: "smooth" }); form.name.focus({ preventScroll: true }); }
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
        ["/api/slots", "/api/overview"].forEach((k) => delete state.cache[k]);
        toast(cur ? "Genre saved" : "Genre added");
        if (cur) location.hash = "#/genres"; else route();
      } catch (err) {
        toast(err.message, 6000);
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

  pages.music = async function () {
    const d = await api("/api/music");
    const tracks = d.tracks || [], genres = d.genres || [];
    noteGenres(genres);
    const edit = canPost() && d.keySet;
    const gname = (id) => (genres.find((g) => g.id === id) || {}).name || id;
    const editing = new URLSearchParams(location.hash.split("?")[1] || "").get("edit") || "";
    const ticks = (name, on) => `<div class="scope-ticks">${genres.map((g) => `<label class="check-inline"><input type="checkbox" name="${name}" value="${esc(g.id)}" ${on.includes(g.id) ? "checked" : ""}> ${esc(g.name)}</label>`).join("")}</div>`;
    const trackRow = (t) => {
      const meta = [t.seconds ? mmss(t.seconds) : "", t.bpm ? `${t.bpm} BPM` : "", (t.moods || []).join(", ")].filter(Boolean).join(" · ");
      const on = t.genres || [];
      return `<article class="genre-item music-item ${t.id === editing ? "is-editing" : ""}" data-id="${esc(t.id)}">
        <div class="row music-head" style="justify-content:space-between;align-items:flex-start;gap:10px">
          <div class="row music-title" style="gap:10px;align-items:center;min-width:0">
            <button class="music-play" data-play="${esc(t.id)}" aria-label="Play ${esc(t.title || t.id)}" ${d.keySet ? "" : "disabled"}>▶</button>
            <div style="min-width:0"><b>${esc(t.title || t.id)}</b><div class="small muted">${esc(meta)}</div></div>
          </div>
          ${edit ? `<div class="row music-actions" style="gap:6px"><a class="btn btn-ghost btn-sm" href="#/music?edit=${esc(t.id)}">Edit</a><button class="btn btn-ghost btn-sm" data-del="${esc(t.id)}">Delete</button></div>` : ""}
        </div>
        <div class="music-genres">${on.length ? on.map((g) => `<span class="genre-used">${esc(gname(g))}</span>`).join("") : '<span class="small muted">Not used by any genre yet</span>'}</div>
        <div class="music-player" id="player-${esc(t.id)}" hidden></div>
        ${t.id === editing && edit ? `<form class="music-edit stack" data-edit="${esc(t.id)}" style="gap:10px;margin-top:10px">
          <label class="field genre-field-row"><span class="small muted">Name</span><input type="text" name="title" maxlength="80" value="${esc(t.title || "")}" required></label>
          <div><span class="small muted">Plays for these genres</span>${ticks("g", on)}</div>
          <div class="row" style="gap:10px"><label class="field genre-field-row" style="flex:2"><span class="small muted">Mood words (optional, comma between)</span><input type="text" name="moods" value="${esc((t.moods || []).join(", "))}" placeholder="e.g. dark, tense"></label>
            <label class="field genre-field-row" style="flex:1"><span class="small muted">Tempo (BPM)</span><input type="number" name="bpm" min="40" max="220" value="${esc(t.bpm || "")}"></label></div>
          <div class="row" style="gap:8px"><button class="btn" type="submit">Save</button><a class="btn btn-ghost" href="#/music">Cancel</a></div>
        </form>` : ""}
      </article>`;
    };
    page.innerHTML = `
      <div class="page-head"><div><h1>Reel <em>music</em></h1><p class="muted">Your own tracks. Each Reel plays a track picked for its genre, from the track's strongest part, softly under the voice. A genre with no track uses the bot's generated beat.</p></div></div>
      ${d.keySet ? "" : `<div class="callout warn" style="margin-bottom:16px"><strong>One setup step left</strong><span>Add <code>MUSIC_KEY</code> to the website's Cloudflare settings (Workers &amp; Pages → rxt → Settings → Variables and secrets, the same value as the GitHub secret), then redeploy. Until then tracks can't be played or uploaded here.</span></div>`}
      <div class="grid grid-2 genres-grid">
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
            <p class="small muted" style="margin:10px 0 0">With two or more tracks in a genre, Claude picks the one that fits each story and the same track doesn't play twice in a row.</p>
          </div>
          ${edit ? `<form class="card" id="music-form">
            <div class="card-head"><h2>Add a track</h2></div>
            <label class="field genre-field-row"><span class="small muted">Audio file (MP3, M4A, WAV, or an MP4 with sound)</span><input type="file" name="file" accept="audio/*,.mp3,.m4a,.wav,.ogg,.aac,.flac,.mp4" required></label>
            <p class="small muted" id="music-info" hidden></p>
            <label class="field genre-field-row"><span class="small muted">Name</span><input type="text" name="title" maxlength="80" required placeholder="e.g. Knockout"></label>
            <div style="margin-bottom:12px"><span class="small muted">Plays for these genres</span>${ticks("g", [])}</div>
            <div class="row" style="gap:10px"><label class="field genre-field-row" style="flex:2"><span class="small muted">Mood words (optional, comma between)</span><input type="text" name="moods" placeholder="e.g. punchy, confident"></label>
              <label class="field genre-field-row" style="flex:1"><span class="small muted">Tempo (BPM)</span><input type="number" name="bpm" min="40" max="220" placeholder="auto"></label></div>
            <label class="check-inline" style="margin:4px 0 14px"><input type="checkbox" name="rights" required> I have the rights to use this track on Instagram</label>
            <div class="row" style="gap:8px"><button class="btn" type="submit" id="music-save">Add track</button></div>
            <div class="q-progress" id="music-progress" hidden><div></div><span class="small muted"></span></div>
          </form>` : canPost() ? "" : '<div class="card"><div class="callout">Your role is <b>viewer</b>, so you can listen to the tracks but not change them.</div></div>'}
        </div>
      </div>`;

    const done = (msg) => { delete state.cache["/api/music"]; toast(msg); };
    const save = async (t, patch) => api("/api/music/update", { method: "POST", body: { id: t.id, title: t.title || t.id, genres: t.genres || [], moods: t.moods || [], bpm: t.bpm || 0, ...patch } });

    // Play: fetch the locked file, unlock it here, and play it with a jump to the part Reels use.
    page.querySelectorAll("[data-play]").forEach((b) => {
      b.onclick = async () => {
        const t = tracks.find((x) => x.id === b.dataset.play);
        const box = $(`#player-${CSS.escape(t.id)}`);
        if (!box.hidden) { box.querySelector("audio")?.pause(); box.hidden = true; b.textContent = "▶"; return; }
        page.querySelectorAll(".music-player audio").forEach((a) => a.pause());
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
            ${best !== null ? `<div class="row small" style="gap:8px;align-items:center"><button class="btn btn-ghost btn-sm" data-jump="${best}">Play the part Reels use (from ${mmss(best)})</button><span class="muted">for a 25 s Reel</span></div>` : ""}`;
          box.hidden = false;
          const a = box.querySelector("audio");
          box.querySelector("[data-jump]")?.addEventListener("click", () => { a.currentTime = best; a.play(); });
          a.play().catch(() => {});
          b.textContent = "■";
        } catch (err) {
          toast(err.message, 7000);
          b.textContent = "▶";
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
          if (editing === t.id) location.hash = "#/music"; else route();
        } catch (err) { toast(err.message, 6000); b.disabled = false; }
      };
    });

    page.querySelectorAll("[data-unlink]").forEach((b) => {
      b.onclick = async () => {
        const t = tracks.find((x) => x.id === b.dataset.unlink);
        b.disabled = true;
        try {
          await save(t, { genres: (t.genres || []).filter((g) => g !== b.dataset.genre) });
          done(`${t.title || t.id} no longer plays for ${gname(b.dataset.genre)}`);
          route();
        } catch (err) { toast(err.message, 6000); b.disabled = false; }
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
          route();
        } catch (err) { toast(err.message, 6000); s.disabled = false; s.value = ""; }
      };
    });

    const moodsOf = (v) => v.split(",").map((x) => x.trim()).filter(Boolean);
    page.querySelectorAll("form[data-edit]").forEach((f) => {
      const t = tracks.find((x) => x.id === f.dataset.edit);
      f.scrollIntoView({ block: "center", behavior: "smooth" });
      f.onsubmit = async (e) => {
        e.preventDefault();
        const btn = f.querySelector("button[type=submit]");
        btn.disabled = true;
        try {
          await save(t, { title: f.title.value.trim(), genres: [...f.querySelectorAll("input[name=g]:checked")].map((x) => x.value), moods: moodsOf(f.moods.value), bpm: Number(f.bpm.value) || 0 });
          done("Track saved");
          location.hash = "#/music";
        } catch (err) { toast(err.message, 6000); btn.disabled = false; }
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
      if (!form.title.value.trim()) form.title.value = f.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim().slice(0, 80);
      info.hidden = false;
      info.innerHTML = '<span class="spinner"></span> Listening to the track…';
      const buf = await f.arrayBuffer();
      try {
        const s = await musicSamples(buf);
        const bpm = musicTempo(s), best = musicBest(s, 25);
        picked = { buf, ext, seconds: Math.round(s.seconds), bpm, best };
        if (bpm && !form.bpm.value) form.bpm.value = bpm;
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
      bar.hidden = false;
      const step = (p, msg) => { bar.firstElementChild.style.width = `${Math.round(p * 100)}%`; bar.lastElementChild.textContent = msg; };
      try {
        step(0.02, "Locking the file…");
        const locked = await musicLock(picked.buf);
        const sha = await uploadFile(new File([locked], "track.enc"), (p) => step(0.05 + p * 0.85, `Uploading… ${Math.round(p * 100)}%`));
        step(0.95, "Saving…");
        await api("/api/music", { method: "POST", body: { sha, ext: picked.ext, title: form.title.value.trim(), genres: gs, moods: moodsOf(form.moods.value), bpm: Number(form.bpm.value) || 0, seconds: picked.seconds } });
        step(1, "Done");
        done("Track added");
        route();
      } catch (err) {
        toast(err.message, 8000);
        bar.hidden = true;
        btn.disabled = false;
      }
    };
  };

  // ---------------------------------------------------------------- Reel styles

  // How Reels look (Harish, 2026-12-07). Each style is a Claude skill in reel_styles/<id>/ (visuals
  // only); helper skills in reel_helpers/<id>/ (story, rules, brand, Blender tips) go with the styles
  // ticked for them. The default style makes every Reel unless Slots or New post picks another.
  pages.styles = async function () {
    const d = await api("/api/styles");
    setOffset(d.schedule.utc_offset);
    const styles = d.styles || [], helpers = d.helpers || [];
    noteStyles(styles);
    const edit = canPost();
    const plan = planFor(d.slotPlan, localDay(), d.schedule).slots;
    const usedIn = (id) => Object.entries(plan).filter(([, v]) => v.format !== "carousel" && (v.style === id || (!v.style && id === d.default))).map(([n]) => cap(n));
    const kb = (n) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`);
    const scopeText = (h) => (h.scope === "all" ? "All styles" : h.scope.map(styleName).join(", "));
    page.innerHTML = `
      <div class="page-head"><div><h1>Reel <em>styles</em></h1><p class="muted">How Reels look. Each style is a Claude skill with visuals only; Claude still makes every Reel from scratch. Helper skills add the story, rules, brand and Blender know-how.</p></div>
        ${isAdmin() ? '<div class="row" style="gap:8px"><button class="btn btn-ghost" data-add="helper">+ Add helper</button><button class="btn" data-add="style">+ Add style</button></div>' : ""}</div>
      <div class="style-grid">${styles.map((x) => {
        const used = usedIn(x.id);
        return `<article class="card style-card ${x.id === d.default ? "is-default" : ""}">
          <div class="style-sample${x.poster ? " has-poster" : ""}" data-sample="${esc(x.sample || "")}" data-poster="${esc(x.poster || "")}">${x.poster ? `<img class="style-poster" src="https://raw.githubusercontent.com/${esc(d.repo)}/${esc(d.branch)}/${esc(x.poster)}" alt="A frame from the ${esc(x.name)} style" loading="lazy">` : ""}${x.sample ? `<button class="style-play" aria-label="Play the sample clip">▶</button>${x.poster ? "" : '<span class="small muted">Sample clip</span>'}` : (x.poster ? "" : '<span class="small muted">No sample clip yet</span>')}</div>
          <div class="row" style="justify-content:space-between;align-items:flex-start;gap:8px">
            <h2 style="margin:0">${esc(x.name)}</h2>
            ${x.id === d.default ? '<span class="badge good">Default</span>' : ""}</div>
          <div class="tags"><span class="badge">${x.engine === "web3d" ? "Web 3D (old)" : "Blender"}</span>${used.length ? `<span class="genre-used">${esc(used.join(", "))} slot${used.length > 1 ? "s" : ""}</span>` : ""}${x.posts ? `<span class="badge">${x.posts} post${x.posts > 1 ? "s" : ""}</span>` : ""}</div>
          <p class="small muted style-desc">${esc(x.description || "No description in its SKILL.md.")}</p>
          <p class="small muted" style="margin:0">${x.files} file${x.files > 1 ? "s" : ""} · ${kb(x.size)} · <code>reel_styles/${esc(x.id)}/</code></p>
          ${edit ? `<div class="row" style="gap:6px;margin-top:auto">${x.id === d.default ? "" : `<button class="btn btn-sm" data-default="${esc(x.id)}">Set as default</button>`}
            <a class="btn btn-ghost btn-sm" href="https://github.com/${esc(d.repo)}/tree/${esc(d.branch)}/reel_styles/${esc(x.id)}" target="_blank" rel="noopener noreferrer">Open in GitHub</a>
            ${x.id === d.default ? "" : `<button class="btn btn-ghost btn-sm" data-del-style="${esc(x.id)}">Delete</button>`}</div>` : ""}
        </article>`;
      }).join("") || '<p class="empty">No styles yet.</p>'}</div>
      <div class="card" id="rotate-card" style="margin-top:16px"><div class="card-head"><h2>Rotate styles</h2>
          <label class="check-inline"><input type="checkbox" id="rotate-on" ${d.rotate ? "checked" : ""} ${edit ? "" : "disabled"}> ${d.rotate ? "On" : "Off"}</label></div>
        <p class="small muted" style="margin:0 0 8px">When on, each Reel takes the next ticked style in turn, instead of the default. A slot or a single post that picks a style still wins.</p>
        <div class="scope-ticks">${styles.map((x) => `<label class="check-inline"><input type="checkbox" data-rot="${esc(x.id)}" ${(d.rotation || []).includes(x.id) ? "checked" : ""} ${edit ? "" : "disabled"}> ${esc(x.name)}</label>`).join("")}
          ${edit ? '<button class="btn btn-sm" id="rotate-save" hidden>Save</button>' : ""}</div>
      </div>
      <div class="card" id="genre-style-card" style="margin-top:16px"><div class="card-head"><h2>Style per genre</h2><span class="muted small">Optional</span></div>
        <p class="small muted" style="margin:0 0 8px">Give a genre its own style if you want. Reels in that genre always use it; every other genre keeps ${d.rotate ? "rotating through the ticked styles (this style included)" : "using the default style"}. A slot or a single post that picks a style still wins.</p>
        ${(d.genres || []).length ? `<div class="genre-style-list">${d.genres.map((g) => {
          const cur = (d.genreStyles || {})[g.id] || "auto";
          return `<label class="genre-style-row"><span>${esc(g.name)}</span>
            <select data-genre-style="${esc(g.id)}" ${edit ? "" : "disabled"}><option value="auto">${d.rotate ? "No fixed style (rotate)" : "No fixed style (default)"}</option>${styles.map((x) => `<option value="${esc(x.id)}" ${cur === x.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></label>`;
        }).join("")}</div>` : '<p class="empty">No genres yet. Add them on <a href="#/genres">Genres</a>.</p>'}
      </div>
      <div class="card" style="margin-top:16px"><div class="card-head"><h2>Helper skills</h2><span class="muted small">Added to the styles ticked for each</span></div>
        ${helpers.map((h) => `<article class="genre-item helper-item" data-helper="${esc(h.id)}">
          <div class="row" style="justify-content:space-between;align-items:flex-start;gap:10px">
            <div><b>${esc(h.name)}</b> <span class="genre-used">${esc(scopeText(h))}</span><p class="small muted" style="margin:4px 0 0">${esc(h.description)}</p></div>
            ${edit ? `<div class="row" style="gap:6px"><a class="btn btn-ghost btn-sm" href="https://github.com/${esc(d.repo)}/blob/${esc(d.branch)}/reel_helpers/${esc(h.id)}/SKILL.md" target="_blank" rel="noopener noreferrer">Open</a><button class="btn btn-ghost btn-sm" data-del-helper="${esc(h.id)}">Delete</button></div>` : ""}</div>
          <div class="scope-ticks">
            <label class="check-inline"><input type="checkbox" data-scope-all ${h.scope === "all" ? "checked" : ""} ${edit ? "" : "disabled"}> All styles</label>
            ${styles.filter((x) => x.engine === "blender").map((x) => `<label class="check-inline"><input type="checkbox" data-scope="${esc(x.id)}" ${h.scope === "all" || h.scope.includes(x.id) ? "checked" : ""} ${h.scope === "all" || !edit ? "disabled" : ""}> ${esc(x.name)}</label>`).join("")}
            ${edit ? '<button class="btn btn-sm" data-save-scope hidden>Save</button>' : ""}
          </div>
        </article>`).join("") || '<p class="empty">No helper skills yet.</p>'}
        <p class="small muted" style="margin:12px 0 0">Helpers go with Blender styles. The old web 3D style keeps its own playbook (reel3d/DIRECTOR.md).</p>
      </div>
      <div class="card" style="margin-top:16px"><h2>How styles work</h2>
        <ul class="small muted genre-help">
          <li>The <b>default</b> style makes every Reel, unless a slot on <a href="#/slots">Slots</a> or one post on <a href="#/new">New post</a> picks another. It stays the default until you change it.</li>
          <li>Turn on <b>Rotate styles</b> to make each Reel in the next ticked style instead, so the look changes every post.</li>
          <li>Under <b>Style per genre</b> you can tie a genre to one style (optional). That genre always gets it; the rest keep rotating, and the style still takes its turn for them.</li>
          <li>A style is a Claude skill: a <code>SKILL.md</code> with a name and description in its front matter, plus any scripts, fonts or images it needs. Add one from a SKILL.md, a skill folder or a .zip / .skill file. Put <code>engine: web3d</code> in the front matter only for the old browser style; everything else is Blender.</li>
          <li>Styles hold <b>visuals only</b>. Story, wording and the money rules live in the helper skills, so every style follows them.</li>
          <li>Add a <code>sample.mp4</code> to a style's folder to show a clip on its card, and a <code>poster.jpg</code> to show one frame on the card before it plays.</li>
          <li>On <a href="#/posts">Posts</a>, open a Reel and press <b>Remake in another style</b> to make the same Reel again with a new look.</li>
        </ul>
      </div>`;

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
    const after = (msg) => { ["/api/slots", "/api/overview"].forEach((k) => delete state.cache[k]); toast(msg); route(); };
    page.querySelectorAll("[data-default]").forEach((b) => {
      b.onclick = async () => {
        const x = styles.find((y) => y.id === b.dataset.default);
        if (!(await confirmBox({ title: `Make “${x.name}” the default?`, body: `<p>Every new Reel is made in this style from now on, unless a slot or a single post picks another style.</p>${x.engine === "blender" ? '<p class="small muted">Blender Reels render on up to 16 GitHub machines and take about 25 to 40 minutes after Claude finishes.</p>' : ""}`, ok: "Make it the default" }))) return;
        b.disabled = true;
        try { await api("/api/styles/default", { method: "POST", body: { id: x.id } }); after(`${x.name} is the default style`); } catch (e) { toast(e.message, 6000); b.disabled = false; }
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
        catch (e) { toast(e.message, 6000); rotSave.disabled = false; }
      };
    }
    page.querySelectorAll("[data-genre-style]").forEach((sel) => {
      sel.onchange = async () => {
        const g = (d.genres || []).find((x) => x.id === sel.dataset.genreStyle);
        sel.disabled = true;
        try {
          await api("/api/styles/genre", { method: "POST", body: { genre: g.id, style: sel.value } });
          after(sel.value === "auto" ? `${g.name} has no fixed style now` : `${g.name} Reels now use ${styleName(sel.value)}`);
        } catch (e) { toast(e.message, 6000); sel.disabled = false; }
      };
    });
    const del = (kind, id) => async (ev) => {
      const list = kind === "style" ? styles : helpers;
      const x = list.find((y) => y.id === id);
      if (!(await confirmBox({ title: `Delete “${x.name}”?`, body: `<p>${kind === "style" ? "Reels stop using this style. Slots set to it use the default style instead." : "Styles stop getting this helper."}</p><p class="small muted">It stays in the repo's history if you ever want it back.</p>`, ok: `Delete ${kind}`, danger: true }))) return;
      ev.target.disabled = true;
      try { await api("/api/styles/delete", { method: "POST", body: { kind, id } }); after(`${cap(kind)} deleted`); } catch (e) { toast(e.message, 6000); ev.target.disabled = false; }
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
        try { await api("/api/helpers/scope", { method: "POST", body: { id: row.dataset.helper, scope } }); after("Saved"); } catch (e) { toast(e.message, 6000); save.disabled = false; }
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
          <label class="btn btn-ghost btn-sm"><input type="file" id="sk-files" accept=".md,.zip,.skill" multiple hidden>Choose files</label>
          <label class="btn btn-ghost btn-sm"><input type="file" id="sk-folder" webkitdirectory multiple hidden>Choose a folder</label>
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
          ["/api/slots", "/api/overview"].forEach((k) => delete state.cache[k]);
          toast(`${kind === "style" ? "Style" : "Helper"} added (${r.id})`);
          route();
        } catch (err) {
          toast(err.message, 6000); busy = false; go.disabled = false; go.textContent = `Add ${kind}`;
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
  pages.slots = async function () {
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
          <label class="field type-field" ${v && v.format === "reel" ? "hidden" : ""}><span class="small muted">Content type${v && v.format === "auto" ? " (carousels)" : ""}</span><select name="type-${esc(name)}" ${dis}>${typeOpts(v && v.format !== "reel" ? v.type : "auto")}</select></label>
          <label class="field genre-field" ${!v || v.format !== "carousel" ? "" : "hidden"}><span class="small muted">Reel genre${v && v.format === "auto" ? " (if it's a Reel)" : ""}</span><select name="genre-${esc(name)}" ${dis || (genres.length ? "" : "disabled")}>${genreOpts(v && v.genre)}</select>
            <small class="muted">${genres.length ? `Claude follows the genre's prompt and invents a brand-new Reel. <a href="#/genres">Edit genres</a>` : `No genres yet: Claude invents freely. <a href="#/genres">Add a genre</a>`}</small></label>
          <label class="field style-field" ${!v || v.format !== "carousel" ? "" : "hidden"}><span class="small muted">Reel style${v && v.format === "auto" ? " (if it's a Reel)" : ""}</span><select name="style-${esc(name)}" ${dis}>${styleOpts(v && v.style)}</select>
            <small class="muted">How the Reel looks. <a href="#/styles">See styles</a></small></label>
        </div>
      </fieldset>`;
    };
    const minDay = day0;
    page.innerHTML = `
      <div class="page-head"><div><h1>Daily <em>slots</em></h1><p class="muted">Choose how many posts go out a day and what each slot posts. A change carries on every day after it, until you change it again.</p></div></div>
      <div class="grid grid-2">
        <form class="card" id="slots-form">
          <div class="card-head"><h2>Slots</h2><span class="muted small" id="slots-count"></span></div>
          ${names.map(slotBox).join("")}
          <fieldset><legend>Starts</legend><div class="choices">
            <label class="choice"><input type="radio" name="start" value="today" ${dis}><span>Today<small>${esc(fmtDate(`${day0}T06:30:00Z`, false))}</small></span></label>
            <label class="choice"><input type="radio" name="start" value="tomorrow" ${dis}><span>Tomorrow<small>${esc(dayLabel(addDays(day0, 1)))}</small></span></label>
            <label class="choice"><input type="radio" name="start" value="date" ${dis}><span>Another day<small>pick below</small></span></label>
          </div>
          <input type="date" id="slots-date" class="slots-date" aria-label="Day the change starts" min="${minDay}" value="${addDays(day0, 2)}" ${dis}></fieldset>
          ${edit ? '<button class="btn" type="submit" id="slots-save">Save slots</button>' : '<div class="callout">Your role is <b>viewer</b>, so you can see the slot plan but not change it.</div>'}
        </form>
        <div class="stack">
          <div class="card" id="slots-what"></div>
          <div class="card"><div class="card-head"><h2>Next 7 days</h2><span class="muted small">as saved</span></div><div id="slots-week"></div></div>
          ${upcoming.length ? `<div class="card"><h2>Changes coming up</h2>${upcoming.map((x) => {
            const pl = cleanPlan(d.slotPlan.from[x], s) || {};
            return `<div class="row" style="justify-content:space-between;margin-top:10px"><div><b>From ${esc(weekday(x))} ${esc(dayLabel(x))}</b><div class="muted small">${Object.keys(pl).length} slot${Object.keys(pl).length === 1 ? "" : "s"}: ${esc(Object.entries(pl).map(([n, v]) => `${cap(n)} (${planText(v, d.reels, n)})`).join(", ") || "no posts")}</div></div>
              ${edit ? `<button class="btn btn-ghost btn-sm" data-cancel="${esc(x)}">Cancel</button>` : ""}</div>`;
          }).join("")}</div>` : ""}
        </div>
      </div>`;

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
        box.querySelector(".style-field .small").textContent = fmt === "auto" ? "Reel style (if it's a Reel)" : "Reel style";
        box.querySelector(".type-field .small").textContent = fmt === "auto" ? "Content type (carousels)" : "Content type";
        box.querySelector(".genre-field .small").textContent = fmt === "auto" ? "Reel genre (if it's a Reel)" : "Reel genre";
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
        <p>${n ? `From <b>${esc(start ? (start === day0 ? "today" : weekday(start) + " " + dayLabel(start)) : "…")}</b> on, every day: ` : ""}${n ? Object.entries(plan).map(([x, v]) => `<b>${esc(cap(x))}</b> ${esc(planText(v, d.reels, x))}`).join(", ") : "no posts."}</p>
        ${warns.map((w) => `<div class="callout warn" style="margin-top:10px">${esc(w)}</div>`).join("")}
        ${notes.map((w) => `<p class="small muted" style="margin-top:10px">${esc(w)}</p>`).join("")}`;
      return { plan, start, ok: !!start && start >= day0 };
    }
    form.addEventListener("change", explain);
    form.addEventListener("input", explain);
    $("#slots-date").addEventListener("change", () => { form.querySelector('input[name="start"][value="date"]').checked = true; explain(); });
    explain();

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const { plan, start, ok } = explain();
      if (!ok || !edit) return;
      const n = Object.keys(plan).length;
      const yes = await confirmBox({ title: "Save these slots?", body: `<p>From <b>${esc(start === day0 ? "today" : weekday(start) + " " + dayLabel(start))}</b> on, ${n ? `${n} post${n === 1 ? "" : "s"} a day:` : "no posts."}</p>
        ${n ? `<dl class="kv">${Object.entries(plan).map(([x, v]) => `<dt>${esc(cap(x))}</dt><dd>${esc(planText(v, d.reels, x))}</dd>`).join("")}</dl>` : ""}
        <p class="small muted">It stays like this every day until you change it again.</p>`, ok: "Save slots" });
      if (!yes) return;
      const btn = $("#slots-save");
      btn.disabled = true;
      try {
        await api("/api/slots", { method: "POST", body: { start, plan } });
        ["/api/slots", "/api/overview", "/api/queue"].forEach((k) => delete state.cache[k]);
        toast("Slots saved");
        route();
      } catch (err) {
        toast(err.message, 6000);
        btn.disabled = false;
      }
    });
    page.querySelectorAll("[data-cancel]").forEach((b) => {
      b.onclick = async () => {
        const x = b.dataset.cancel;
        if (!(await confirmBox({ title: "Cancel this change?", body: `<p>The slots planned from <b>${esc(dayLabel(x))}</b> won't start; the current slots carry on.</p>`, ok: "Cancel the change", danger: true }))) return;
        try {
          await api("/api/slots/delete", { method: "POST", body: { start: x } });
          ["/api/slots", "/api/overview", "/api/queue"].forEach((k) => delete state.cache[k]);
          toast("Change cancelled");
          route();
        } catch (err) { toast(err.message, 6000); }
      };
    });
  };

  pages.posts = async function () {
    const [files, o] = await Promise.all([cached("/api/posts", 30), cached("/api/overview", 30)]);
    setOffset(o.schedule.utc_offset);
    const all = postList(files, o.schedule);
    const types = [...new Set(all.map((p) => p.content_type).filter(Boolean))];
    page.innerHTML = `
      <div class="page-head"><div><h1>Every <em>post</em></h1><p class="muted">${all.length} post${all.length === 1 ? "" : "s"}. Click one to see its slides or Reel, caption and numbers.</p></div></div>
      <div class="filters">
        <select id="f-format" aria-label="Format"><option value="">All formats</option><option value="carousel">Carousels</option><option value="reel">Reels</option><option value="image">Photos</option></select>
        <select id="f-type" aria-label="Content type"><option value="">All content types</option>${types.map((t) => `<option>${esc(t)}</option>`).join("")}</select>
        <select id="f-slot" aria-label="Slot"><option value="">All slots</option>${Object.keys(o.schedule.slots || {}).map((s) => `<option>${esc(s)}</option>`).join("")}</select>
        <span class="muted small" id="live-note"></span>
      </div>
      <div class="post-grid" id="grid"></div>`;
    let live = state.cache["/api/live"]?.data || null;
    const draw = () => {
      const f = { format: $("#f-format").value, type: $("#f-type").value, slot: $("#f-slot").value };
      const list = all.filter((p) => (!f.format || (p.format || "carousel") === f.format) && (!f.type || p.content_type === f.type) && (!f.slot || p.slot === f.slot));
      $("#grid").innerHTML = list.map((p) => postCard(p, files, live)).join("") || '<p class="empty">No posts match.</p>';
      wirePostCards($("#grid"), list, files);
    };
    ["#f-format", "#f-type", "#f-slot"].forEach((s) => $(s).addEventListener("change", draw));
    draw();
  };

  function openPost(p, files, onPublish) {
    if (!p) return;
    const imgs = mediaFor(p, files);
    const isReel = (p.format || "") === "reel";
    const live = state.cache["/api/live"]?.data;
    const m = metricsFor(p, files, live);
    const metricRows = (x, label) => x ? `<h3 style="margin-top:14px">${label}</h3><dl class="kv">
        <dt>Reach</dt><dd>${num(x.reach)}</dd><dt>Saves</dt><dd>${num(x.saved)}</dd><dt>Shares</dt><dd>${num(x.shares)}</dd>
        <dt>Likes</dt><dd>${num(x.likes)}</dd><dt>Comments</dt><dd>${num(x.comments)}</dd>
        ${x.views !== undefined ? `<dt>Views</dt><dd>${num(x.views)}</dd>` : ""}
        ${x.ig_reels_avg_watch_time !== undefined ? `<dt>Avg watch</dt><dd>${num1(x.ig_reels_avg_watch_time / 1000)} s</dd>` : ""}</dl>` : "";
    const reasons = p.plan_reasons ? `<h3 style="margin-top:14px">Why the bot chose this</h3><dl class="kv">${Object.entries(p.plan_reasons).map(([k, v]) => `<dt>${esc(cap(k.replace(/_/g, " ")))}</dt><dd>${esc(v)}</dd>`).join("")}</dl>` : "";
    openModal(`<div class="detail">
      <div class="viewer">
        <div class="frame-wrap"><div class="frame ${isReel ? "reel" : ""}" id="frame">${imgs[0] ? `<img src="${esc(imgs[0])}" alt="Slide 1">` : '<span class="muted">No preview</span>'}</div>
          ${isReel ? `<button class="reel-play-btn" id="play" aria-label="Play the Reel (loads the video from GitHub, kept 30 days)" title="Play the Reel">▶</button>` : ""}
          ${!isReel && imgs.length > 1 ? `<button class="nav-arrow prev" data-step="-1" aria-label="Previous slide">‹</button><button class="nav-arrow next" data-step="1" aria-label="Next slide">›</button><span class="slide-count" id="slide-count">1 / ${imgs.length}</span>` : ""}</div>
        ${!isReel && imgs.length > 1 ? `<div class="strip">${imgs.map((u, i) => `<button data-i="${i}" class="${i ? "" : "on"}" aria-label="Slide ${i + 1}"><img src="${esc(u)}" alt=""></button>`).join("")}</div>` : ""}
        ${isReel ? `<div class="reel-status muted small" id="reel-status"></div>` : ""}
      </div>
      <div>
        <h2 id="modal-title">${esc(p.topic)}</h2>
        <div class="tags" style="margin-bottom:12px">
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
        ${!m.measured && !m.live && !p.draft ? '<p class="muted small" style="margin-top:12px">Numbers appear here 3 days after posting, when the bot measures each post.</p>' : ""}
        ${reasons}
        ${p.caption ? `<h3 style="margin-top:14px">Caption</h3><div class="caption">${esc(p.caption)}</div>` : ""}
        ${isReel ? `<div class="row" style="margin-top:16px"><button class="btn btn-ghost btn-sm" id="reel-download">Download Reel</button><span class="muted small">MP4, to post it on Instagram yourself${p.draft ? " (then press Mark as posted on the Overview)" : ""}</span></div>` : ""}
        ${isReel && canPost() && p.folder && /^\d{4}-\d{2}-\d{2}_\d{6}$/.test(p.folder) && !p.reel_style ? `<div class="row" style="margin-top:16px"><button class="btn btn-ghost btn-sm" id="restyle">Remake in another style</button><span class="muted small">Same story and words, new look${p.reel_visual_style ? ` (this one: ${esc(styleName(p.reel_visual_style))})` : ""}</span></div>` : ""}
        ${onPublish ? `<div class="row" style="margin-top:16px"><button class="btn" id="approve">Approve and publish</button><span class="muted small">Check every slide${isReel ? " and the Reel" : ""} and the caption first.</span></div>` : ""}
      </div></div>`, (el) => {
      const ap = el.querySelector("#approve");
      if (ap) ap.onclick = () => { closeModal(); onPublish(); };
      const dl = el.querySelector("#reel-download");
      if (dl) dl.onclick = () => downloadReel(p, dl);
      const rs = el.querySelector("#restyle");
      if (rs) rs.onclick = () => restyleReel(p);
      let at = 0;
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
      if (!isReel && imgs.length > 1) {
        // ← and → flip through the slides while the post is open.
        const keys = (e) => {
          if ($("#modal").hidden) { document.removeEventListener("keydown", keys); return; }
          if (e.key === "ArrowLeft") show(at - 1);
          if (e.key === "ArrowRight") show(at + 1);
        };
        document.addEventListener("keydown", keys);
      }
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
    try { d = await cached("/api/slots", 15); } catch (e) { toast(e.message, 6000); return; }
    noteStyles(d.styles);
    const styles = (d.styles || []).filter((x) => x.id !== p.reel_visual_style);
    if (!styles.length) { toast("There is no other style yet. Add one on the Styles page."); return; }
    const slots = Object.entries(d.schedule.slots || {});
    openModal(`<h2 id="modal-title">Remake “${esc(p.topic)}” in another style</h2>
      <form class="stack" id="restyle-form" style="gap:12px">
        <p class="muted small">Claude remakes the same Reel, keeping its words, order and timing, with a new look. It is a new post in the slot you pick and uses about one Reel's worth of your Claude usage.</p>
        <label class="field genre-field-row"><span class="small muted">Style</span><select name="style" class="genre-select">${styles.map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select></label>
        <label class="field genre-field-row"><span class="small muted">Slot</span><select name="slot" class="genre-select"><option value="next">Next open slot</option>${slots.map(([n, v]) => `<option value="${esc(n)}">${esc(cap(n))} (${esc(v.window[0])}–${esc(v.window[1])})</option>`).join("")}</select></label>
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
          toast(err.message, 6000);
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
    } catch (e) { toast(e.message, 6000); }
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
      el.querySelector("#frame").innerHTML = `<video src="${url}" controls autoplay playsinline></video>`;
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

  // ---------------------------------------------------------------- Analytics

  const DIMS = [
    ["content_type", "Content type"], ["slot", "Slot"], ["format", "Format"],
    ["hook_style", "Hook style"], ["topic_area", "Topic area"], ["template", "Design"],
  ];
  const METRICS = [["reach", "Reach"], ["saved", "Saves"], ["shares", "Shares"], ["score", "Score"]];

  pages.analytics = async function () {
    const a = await cached("/api/analytics", 60);
    setOffset(a.schedule.utc_offset);
    const weights = a.learning.weights || {};
    const measured = Object.values(a.insights || {}).filter((r) => r.metrics && r.metrics.reach !== undefined).map((r) => ({
      ...r, format: r.format || "carousel", slot: r.slot || (r.posted_at ? slotOf(r.posted_at, a.schedule) : ""),
      at: r.posted_at, m: { ...r.metrics, score: score(r.metrics, weights) },
    }));
    const pubById = Object.fromEntries((a.published || []).filter((p) => p.media_id).map((p) => [p.media_id, p]));
    // live per-post numbers were dropped to keep Instagram calls down (Harish, 2026-11-27)
    const ui = { source: "measured", metric: "reach", dim: "content_type", live: null };

    page.innerHTML = `
      <div class="page-head"><div><h1>What's <em>working</em></h1><p class="muted" id="an-sub"></p></div></div>
      <div id="an-body"></div>`;

    const rowsFor = () => {
      if (ui.source === "measured") return measured;
      const live = ui.live?.posts || {};
      return Object.entries(live).map(([id, x]) => {
        const p = pubById[id] || {};
        const fmt = p.format || (x.media_type === "VIDEO" ? "reel" : "carousel");
        return { ...p, media_id: id, topic: p.topic || "(not posted by the bot)", format: fmt, slot: whereSlot({ ...p, at: p.at || x.timestamp }, a.schedule), at: p.at || x.timestamp, m: { ...x, score: score(x, weights) }, permalink: x.permalink };
      }).filter((r) => r.m.reach !== undefined);
    };

    const draw = () => {
      const rows = rowsFor().sort((x, y) => Date.parse(x.at) - Date.parse(y.at));
      $("#an-sub").textContent = ui.source === "measured"
        ? "Each post is measured once, 3 days after it goes out. This is what the bot learns from."
        : `Live Instagram numbers for the latest 30 posts${ui.live?.fetched_at ? ", fetched " + ago(ui.live.fetched_at) : ""}. Recent posts are still growing.`;
      if (!rows.length) {
        $("#an-body").innerHTML = `<div class="card empty"><h2>No numbers yet</h2><p>${ui.source === "measured"
          ? `The bot measures each post 3 days after it goes out, so the first results show up 3 days after the first post.`
          : "Instagram has no numbers for these posts yet."}</p>
          ${(ui.live?.errors || []).length ? `<p class="error small">${esc(ui.live.errors[0])}</p>` : ""}</div>`;
        return;
      }
      const sum = (k) => rows.reduce((s, r) => s + (Number(r.m[k]) || 0), 0);
      const best = rows.slice().sort((x, y) => y.m.score - x.m.score)[0];
      $("#an-body").innerHTML = `
        <div class="tiles">
          <div class="tile"><div class="label">Posts</div><div class="value">${rows.length}</div><div class="sub">${rows.filter((r) => r.format === "reel").length} Reels</div></div>
          <div class="tile"><div class="label">Total reach</div><div class="value">${num(sum("reach"))}</div><div class="sub">avg ${num(sum("reach") / rows.length)} a post</div></div>
          <div class="tile"><div class="label">Saves</div><div class="value">${num(sum("saved"))}</div><div class="sub">avg ${num1(sum("saved") / rows.length)} a post</div></div>
          <div class="tile"><div class="label">Shares</div><div class="value">${num(sum("shares"))}</div><div class="sub">avg ${num1(sum("shares") / rows.length)} a post</div></div>
          <div class="tile"><div class="label">Best post</div><div class="value value-text">${esc(best.topic || "")}</div><div class="sub">score ${num(best.m.score)}</div></div>
        </div>
        <div class="card"><div class="card-head"><h2 id="by-title"></h2>
          <div class="row"><select id="dim" aria-label="Group by">${DIMS.map(([k, l]) => `<option value="${k}">${l}</option>`).join("")}</select>
          <div class="seg" id="met">${METRICS.map(([k, l]) => `<button data-v="${k}">${l}</button>`).join("")}</div></div></div>
          <div id="by"></div>
          <details style="margin-top:12px"><summary class="small muted">Show as a table</summary><div id="by-table" class="table-wrap"></div></details>
        </div>
        <div class="card"><div class="card-head"><h2 id="tl-title"></h2><span class="muted small">one per post, oldest on the left</span></div><div id="timeline"></div></div>
        <div class="card"><div class="card-head"><h2>Every post</h2></div><div class="table-wrap" id="all-table"></div></div>
        <p class="muted small" style="margin-top:12px">Score = ${Object.entries(Object.keys(weights).length ? weights : { reach: 1, shares: 5, saved: 3, comments: 2, likes: 1 }).map(([k, v]) => `${v}× ${k}`).join(" + ")} (the same formula the bot uses to learn).</p>`;
      $("#dim").value = ui.dim;
      $("#dim").onchange = () => { ui.dim = $("#dim").value; drawGroups(rows); };
      document.querySelectorAll("#met button").forEach((b) => { b.onclick = () => { ui.metric = b.dataset.v; drawGroups(rows); drawTimeline(rows); }; });
      drawGroups(rows);
      drawTimeline(rows);
      $("#all-table").innerHTML = `<table><thead><tr><th>Posted</th><th>Topic</th><th>Type</th><th>Slot</th><th>Format</th><th class="num">Reach</th><th class="num">Saves</th><th class="num">Shares</th><th class="num">Likes</th><th class="num">Score</th></tr></thead><tbody>
        ${rows.slice().reverse().map((r) => `<tr><td>${esc(fmtDate(r.at, false))}</td><td>${r.permalink && /^https:\/\/(www\.)?instagram\.com\//.test(r.permalink) ? `<a href="${esc(r.permalink)}" target="_blank" rel="noopener noreferrer">${esc(r.topic)}</a>` : esc(r.topic)}</td><td>${esc(r.content_type || "")}</td><td>${esc(r.slot || "")}</td><td>${esc(r.format)}</td>
          <td class="num">${num(r.m.reach)}</td><td class="num">${num(r.m.saved)}</td><td class="num">${num(r.m.shares)}</td><td class="num">${num(r.m.likes)}</td><td class="num">${num(r.m.score)}</td></tr>`).join("")}</tbody></table>`;
    };

    const drawGroups = (rows) => {
      document.querySelectorAll("#met button").forEach((b) => b.classList.toggle("on", b.dataset.v === ui.metric));
      const mLabel = METRICS.find((x) => x[0] === ui.metric)[1];
      const dLabel = DIMS.find((x) => x[0] === ui.dim)[1];
      $("#by-title").textContent = `Average ${mLabel.toLowerCase()} by ${dLabel.toLowerCase()}`;
      const groups = {};
      for (const r of rows) {
        const k = r[ui.dim] || "unknown";
        (groups[k] ||= []).push(r);
      }
      const g = Object.entries(groups).map(([k, list]) => ({
        k, n: list.length, avg: list.reduce((s, r) => s + (Number(r.m[ui.metric]) || 0), 0) / list.length,
        reach: list.reduce((s, r) => s + (Number(r.m.reach) || 0), 0) / list.length,
        saved: list.reduce((s, r) => s + (Number(r.m.saved) || 0), 0) / list.length,
        shares: list.reduce((s, r) => s + (Number(r.m.shares) || 0), 0) / list.length,
        score: list.reduce((s, r) => s + (Number(r.m.score) || 0), 0) / list.length,
      })).sort((a, b) => b.avg - a.avg);
      const max = Math.max(...g.map((x) => x.avg), 1);
      $("#by").innerHTML = `<div class="bars">${g.map((x) => `<div class="bar-row">
          <span class="lbl" title="${esc(x.k)}">${esc(cap(x.k))}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${(x.avg / max) * 100}%"></div>
            <span class="bar-hit" data-tip="${esc(`<b>${esc(cap(x.k))}</b><br>${num1(x.avg)} avg ${esc(mLabel.toLowerCase())}<br>${x.n} post${x.n > 1 ? "s" : ""}`)}"></span></div>
          <span class="val">${ui.metric === "reach" || ui.metric === "score" ? num(x.avg) : num1(x.avg)} <span class="n">· ${x.n}</span></span></div>`).join("")}</div>
          ${g.some((x) => x.n < 3) ? '<p class="muted small" style="margin:10px 0 0">Groups with only 1 or 2 posts can swing a lot; give them time.</p>' : ""}`;
      $("#by-table").innerHTML = `<table><thead><tr><th>${esc(dLabel)}</th><th class="num">Posts</th><th class="num">Avg reach</th><th class="num">Avg saves</th><th class="num">Avg shares</th><th class="num">Avg score</th></tr></thead><tbody>
        ${g.map((x) => `<tr><td>${esc(x.k)}</td><td class="num">${x.n}</td><td class="num">${num(x.reach)}</td><td class="num">${num1(x.saved)}</td><td class="num">${num1(x.shares)}</td><td class="num">${num(x.score)}</td></tr>`).join("")}</tbody></table>`;
    };

    const drawTimeline = (rows) => {
      const mLabel = METRICS.find((x) => x[0] === ui.metric)[1];
      $("#tl-title").textContent = `${mLabel} per post`;
      // Drawn at the box's real width, so the labels stay readable on a phone.
      const W = Math.max(300, Math.round($("#timeline").clientWidth || 900)), H = W < 600 ? 190 : 220, L = 44, B = 24, T = 8;
      const vals = rows.map((r) => Number(r.m[ui.metric]) || 0);
      const niceMax = (() => { const m = Math.max(...vals, 1); const p = Math.pow(10, Math.floor(Math.log10(m))); return Math.ceil(m / p) * p; })();
      const n = rows.length;
      const slot = (W - L) / n;
      const bw = Math.max(2, Math.min(28, slot - 2));
      const y = (v) => T + (H - T - B) * (1 - v / niceMax);
      const ticks = [0, niceMax / 2, niceMax];
      const r4 = Math.min(4, bw / 2);
      const bars = rows.map((r, i) => {
        const v = vals[i];
        const x = L + i * slot + (slot - bw) / 2;
        const top = y(v);
        const h = Math.max(0, H - B - top);
        const path = h > r4 ? `M${x},${H - B}V${top + r4}Q${x},${top} ${x + r4},${top}H${x + bw - r4}Q${x + bw},${top} ${x + bw},${top + r4}V${H - B}Z` : `M${x},${H - B}V${top}H${x + bw}V${H - B}Z`;
        const t = `<b>${esc(r.topic || "")}</b><br>${esc(fmtDate(r.at, false))} · ${esc(r.slot || "")} · ${esc(r.format)}<br>${num(v)} ${esc(mLabel.toLowerCase())}`;
        return `<rect class="col-hit" x="${L + i * slot}" y="${T}" width="${slot}" height="${H - T - B}" data-tip="${esc(t)}"></rect><path class="col" d="${path}"></path>`;
      }).join("");
      const labels = rows.map((r, i) => (i % Math.max(1, Math.ceil(n / Math.max(2, Math.floor((W - L) / 70)))) === 0) ? `<text class="axis-text" x="${L + i * slot + slot / 2}" y="${H - 6}" text-anchor="middle">${esc(fmtDate(r.at, false))}</text>` : "").join("");
      $("#timeline").innerHTML = `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(mLabel)} per post">
        ${ticks.map((v) => `<line class="grid-line" x1="${L}" x2="${W}" y1="${y(v)}" y2="${y(v)}"></line><text class="axis-text" x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${num(v)}</text>`).join("")}
        ${bars}${labels}</svg>`;
      // app3d.js draws the same numbers as stacks of gold coins above this chart (this one stays as "Flat")
      window.rxtChart3d = {
        el: $("#timeline"), values: vals, max: niceMax, ticks: ticks.map((v) => num(v)),
        tips: rows.map((r, i) => `<b>${esc(r.topic || "")}</b><br>${esc(fmtDate(r.at, false))} · ${esc(r.slot || "")} · ${esc(r.format)}<br>${num(vals[i])} ${esc(mLabel.toLowerCase())}`),
      };
      document.dispatchEvent(new Event("rxt:chart"));
    };

    draw();
  };

  // ---------------------------------------------------------------- Runs

  pages.runs = async function () {
    const params = new URLSearchParams(location.hash.split("?")[1] || "");
    const watch = params.get("watch");
    const since = params.get("since");
    let watchId = params.get("id");
    page.innerHTML = `
      <div class="page-head"><div><h1>What the <em>bot</em> is doing</h1><p class="muted">What the bot has been doing on GitHub Actions.</p></div>
        <div class="row"><label class="check small"><input type="checkbox" id="show-quick"><span>Show quick checks with no post due</span></label></div></div>
      <div id="watch"></div>
      <div class="card"><div id="run-list"><div class="empty"><span class="spinner"></span></div></div></div>`;

    const draw = async () => {
      const { runs } = await api("/api/runs");
      const showQuick = $("#show-quick")?.checked;
      const list = runs.filter((r) => showQuick || !runLabel(r).quick);
      $("#run-list").innerHTML = list.map(runRow).join("") || '<p class="empty">No runs yet.</p>';
      wireRuns($("#run-list"));
      if (watch) {
        let r = watchId ? runs.find((x) => String(x.id) === String(watchId)) : null;
        if (!r && since) {
          r = runs.filter((x) => x.workflow === watch && x.event === "workflow_dispatch" && !/\(timer\)/.test(x.title || "") && Date.parse(x.created_at) >= Date.parse(since) - 20e3)
            .sort((a, b) => a.created_at.localeCompare(b.created_at))[0];
        }
        if (r) watchId = String(r.id);
        await drawWatch(r);
        return r && r.status === "completed";
      }
      return false;
    };

    const drawWatch = async (r) => {
      const box = $("#watch");
      if (!r) {
        box.innerHTML = `<div class="card" style="margin-bottom:16px"><div class="row"><span class="spinner"></span><b>Starting your ${watch === "publish" ? "publish" : watch === "health" ? "health check" : "post"}…</b></div><p class="muted small" style="margin:6px 0 0">GitHub usually picks it up within a minute.</p></div>`;
        return;
      }
      const l = runLabel(r);
      let steps = "";
      let flat = [];
      try {
        const { jobs } = await api(`/api/run?id=${r.id}`);
        flat = jobs.flatMap((j) => j.steps);
        steps = jobs.map((j) => `<ul class="steps">${j.steps.filter((s) => !/^(Set up job|Complete job|Post )/.test(s.name)).map((s) => `<li><span class="ic">${stepIcon(s)}</span><span class="${s.conclusion === "skipped" ? "muted" : ""}">${esc(s.name)}</span></li>`).join("")}</ul>`).join("");
      } catch { /* steps are optional */ }
      const done = r.status === "completed";
      const gen = flat.find((s) => s.name === "Generate");
      const pub = flat.find((s) => /^Publish/.test(s.name));
      let result = "";
      if (done && r.conclusion === "success" && watch === "health") {
        result = `<div class="callout good" style="margin-top:12px"><strong>Check finished</strong><span><a href="#/alerts">See Alerts</a>: anything it found is listed there.</span></div>`;
      } else if (done && r.conclusion === "success") {
        if (watch === "calendar" && gen && gen.conclusion === "skipped") {
          result = `<div class="callout warn" style="margin-top:12px"><strong>The bot decided not to post</strong>The slot or today's limit was already used. <a href="${esc(r.url)}" target="_blank" rel="noopener">The run's summary</a> says why. You can try again with "Post anyway".</div>`;
        } else if (watch === "calendar" && pub && pub.conclusion === "skipped") {
          result = `<div class="callout info" style="margin-top:12px"><strong>The post is made and waiting</strong>Auto-publish is paused, so it is a draft now. <a href="#/">Publish it from the Overview</a>.</div>`;
        } else {
          result = `<div class="callout good" style="margin-top:12px"><strong>Finished</strong><span><a href="#/posts">See it in Posts</a>. If it is not there, <a href="${esc(r.url)}" target="_blank" rel="noopener">the run's log</a> says why the bot held it back.</span></div>`;
        }
      } else if (done) {
        result = `<div class="callout bad" style="margin-top:12px"><strong>The run ${esc(r.conclusion || "failed")}</strong><span><a href="${esc(r.url)}" target="_blank" rel="noopener">Open it on GitHub</a> to see what went wrong.</span></div>`;
      }
      box.innerHTML = `<div class="card" style="margin-bottom:16px"><div class="card-head"><h2>Your ${watch === "publish" ? "publish" : watch === "health" ? "health check" : "new post"}</h2>${l.badge}</div>
        <p class="muted small" style="margin:0">${esc(l.wf)} · started ${esc(ago(r.created_at))} · <a href="${esc(r.url)}" target="_blank" rel="noopener">GitHub</a></p>${steps}${result}</div>`;
      if (done) bust();
    };

    $("#show-quick").onchange = draw;
    const finished = await draw();
    if (watch && !finished) {
      const id = setInterval(async () => {
        try { if (await draw()) clearInterval(id); } catch { /* try again next tick */ }
      }, 8000);
      state.timers.push(id);
    } else if (!watch) {
      state.timers.push(setInterval(() => draw().catch(() => {}), 30000));
    }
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
    return `<div class="card" style="margin-bottom:16px"><div class="card-head"><h2>Token reminders</h2><span class="muted small">emailed 14 days before expiry</span></div>
      <div class="token-row"><div class="token-what"><b>Dashboard GitHub token</b><div class="muted small">Lets this site show runs, start posts and switch the publishing mode.</div></div>
        <div class="token-when">${d ? "Expires " + esc(fmtDate(d.toISOString(), false)) + " " + d.getUTCFullYear() : "Saved after the next page load"}</div>${badge}</div>
    </div>`;
  }

  pages.alerts = async function () {
    page.innerHTML = `
      <div class="page-head"><div><h1>Bot <em>alerts</em></h1><p class="muted">When a post, Reel or run fails, the dashboard's token is about to expire, or a slot passes without a post. Each alert is also emailed to you as a GitHub issue.</p></div>
        ${canPost() ? '<button class="btn btn-ghost" id="run-health">Run health check now</button>' : ""}</div>
      <div id="alerts"><div class="empty"><span class="spinner"></span></div></div>`;
    const draw = async () => {
      const a = await cached("/api/alerts", 30);
      const box = $("#alerts");
      if (!a.enabled) {
        box.innerHTML = `<div class="callout warn"><strong>The dashboard cannot read alerts yet</strong>
          <span>Edit the dashboard's GitHub token and set <b>Issues</b> to <b>Read and write</b> (step 1 of the setup guide in dashboard/README.md). The alert emails still reach you in the meantime.</span></div>` + `<div style="margin-top:16px">${tokenCard(a.tokens || {})}</div>`;
        return;
      }
      const card = (i) => {
        const k = alertKind(i.title);
        return `<div class="card alert-card" style="margin-bottom:16px">
          <div class="card-head"><h2>${esc(alertName(i.title))}</h2><span class="badge ${k.cls}">${esc(k.label)}</span></div>
          <p class="muted small" style="margin:0 0 10px">First seen ${esc(fmtDate(i.created_at))} ${tzLabel()}${i.comments ? ` · happened again ${i.comments} time${i.comments > 1 ? "s" : ""}, last ${esc(ago(i.updated_at))}` : ""}</p>
          <div class="md">${window.renderMarkdown(i.latest ? i.latest.body.replace(/^\*\*It happened again\.\*\*\s*/, "") : i.body)}</div>
          <div class="row" style="margin-top:12px">
            ${canPost() ? `<button class="btn btn-sm" data-close="${i.number}" data-title="${esc(alertName(i.title))}">Mark fixed</button>` : ""}
            <a class="btn btn-ghost btn-sm" href="${esc(i.url)}" target="_blank" rel="noopener">Open on GitHub</a></div>
        </div>`;
      };
      box.innerHTML = (a.open.length ? a.open.map(card).join("")
        : `<div class="callout good" style="margin-bottom:16px"><strong>All clear</strong><span>No open alerts. The daily health check runs at about 22:57 ${tzLabel()}.</span></div>`)
        + tokenCard(a.tokens || {})
        + `<div class="card"><div class="card-head"><h2>Recently fixed</h2></div>${a.closed.length
          ? `<div class="table-wrap"><table><thead><tr><th>Alert</th><th>Started</th><th>Fixed</th><th></th></tr></thead><tbody>${a.closed.map((i) => `<tr>
            <td>${esc(alertName(i.title))}</td><td style="white-space:nowrap">${esc(fmtDate(i.created_at))}</td><td style="white-space:nowrap">${esc(fmtDate(i.closed_at))}</td>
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
            route();
          } catch (e) { toast(e.message, 7000); }
        };
      });
    };
    if ($("#run-health")) {
      $("#run-health").onclick = async () => {
        try {
          const res = await api("/api/health", { method: "POST" });
          toast("Health check started. Any problem shows up here in about a minute.");
          location.hash = `#/runs?watch=health&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
        } catch (e) { toast(e.message, 6000); }
      };
    }
    await draw();
    state.timers.push(setInterval(() => { delete state.cache["/api/alerts"]; draw().catch(() => {}); }, 60000));
  };

  // ---------------------------------------------------------------- Reports

  pages.reports = async function () {
    const params = new URLSearchParams(location.hash.split("?")[1] || "");
    const docs = await cached("/api/docs", 60);
    const tab = params.get("doc") || (docs.weekly.length ? "weekly/" + docs.weekly[0] : "report");
    page.innerHTML = `
      <div class="page-head"><div><h1>The bot's <em>reports</em></h1><p class="muted">Written by the bot: the Monday recap, what is working, and today's trends.</p></div></div>
      <div class="filters">
        <div class="seg" id="doc-tabs">
          <button data-v="weekly">Weekly recap</button><button data-v="report">What works</button><button data-v="trends">Trends</button></div>
        <select id="week" aria-label="Week" ${docs.weekly.length ? "" : "hidden"}>${docs.weekly.map((w) => `<option value="weekly/${esc(w)}">Week ending ${esc(w.replace(/\.md$/, ""))}</option>`).join("")}</select>
      </div>
      <div class="card md" id="doc"></div>`;
    const show = async (name) => {
      const kind = name.startsWith("weekly") ? "weekly" : name;
      document.querySelectorAll("#doc-tabs button").forEach((b) => b.classList.toggle("on", b.dataset.v === kind));
      $("#week").hidden = kind !== "weekly" || !docs.weekly.length;
      if (kind === "weekly" && !docs.weekly.length) {
        $("#doc").innerHTML = '<div class="empty"><h2>No weekly recap yet</h2><p>The first one is written on Monday morning (about 05:47 IST) and also emailed as a GitHub issue.</p></div>';
        return;
      }
      if (kind === "weekly" && name === "weekly") name = "weekly/" + docs.weekly[0];
      if (kind === "weekly") $("#week").value = name;
      $("#doc").innerHTML = '<div class="empty"><span class="spinner"></span></div>';
      try {
        const d = await cached(`/api/doc?name=${encodeURIComponent(name)}`, 60);
        $("#doc").innerHTML = window.renderMarkdown(d.text);
      } catch (e) {
        $("#doc").innerHTML = `<div class="empty">${esc(e.message)}</div>`;
      }
    };
    document.querySelectorAll("#doc-tabs button").forEach((b) => { b.onclick = () => show(b.dataset.v); });
    $("#week").onchange = () => show($("#week").value);
    show(tab);
  };

  // ---------------------------------------------------------------- Activity log

  pages.audit = async function () {
    page.innerHTML = `<div class="page-head"><div><h1>Who did <em>what</em></h1><p class="muted">Who signed in and what they did from this dashboard. Kept for a year.</p></div></div>
      <div class="card"><div id="audit"><div class="empty"><span class="spinner"></span></div></div><div id="more" style="margin-top:10px"></div></div>`;
    const rows = [];
    const load = async (cursor) => {
      const d = await api(`/api/audit${cursor ? "?cursor=" + encodeURIComponent(cursor) : ""}`);
      if (d.disabled) {
        $("#audit").innerHTML = '<div class="callout warn"><strong>The activity log is not switched on</strong>Bind a KV namespace called AUDIT in Cloudflare (step 5 of the setup guide).</div>';
        return;
      }
      rows.push(...d.entries);
      const label = (e) => {
        const det = e.details || {};
        if (e.action === "changed the slot plan") return `Changed the slots · from ${esc(det.from)}: ${esc(det.slots)}`;
        if (e.action === "started a post") return `Started a post · slot ${esc(det.slot)}, format ${esc(det.format)}${det.genre && det.genre !== "auto" ? `, genre ${esc(det.genre)}` : ""}${det.force ? ", post anyway" : ""}`;
        if (/a Reel genre$/.test(e.action)) return `${esc(cap(e.action))} · ${esc(det.name || det.id || "")}`;
        if (/Reel (style|helper)|default Reel style|helper's styles|Reel style rotation/.test(e.action)) return `${esc(cap(e.action))} · ${esc(det.name || det.id || "")}${det.scope ? ` (${esc(det.scope)})` : ""}`;
        if (e.action === "remade a Reel in another style") return `Remade a Reel in another style · ${esc(det.restyle || "")} as ${esc(det.style || "")}`;
        if (e.action === "marked the draft as posted") return `Marked the draft “${esc(det.topic)}” as posted (put on Instagram by hand)`;
        if (e.action === "published the draft") return `Published the draft “${esc(det.topic)}”${det.force ? " (post anyway)" : ""}`;
        if (e.action === "ran the health check") return "Ran the health check";
        if (e.action === "marked an alert fixed") return `Marked alert fixed · ${esc(det.title || "")}`;
        if (e.action === "sign-in refused") return `<span class="error">Sign-in refused</span> · ${esc(det.reason || "")}`;
        return esc(cap(e.action));
      };
      $("#audit").innerHTML = rows.length ? `<div class="table-wrap"><table><thead><tr><th>When (${tzLabel()})</th><th>Who</th><th>What</th><th></th></tr></thead><tbody>
        ${rows.map((e) => `<tr><td style="white-space:nowrap">${esc(fmtDate(e.at))}</td><td>${esc(e.name || e.who)}<div class="muted small">${esc(e.who)}${e.role ? " · " + esc(e.role) : ""}</div></td><td>${label(e)}</td>
          <td>${e.details?.run ? `<a class="small" href="#/runs?watch=${e.action === "published the draft" ? "publish" : e.action === "ran the health check" ? "health" : "calendar"}&id=${esc(e.details.run)}">run</a>` : ""}</td></tr>`).join("")}</tbody></table></div>` : '<p class="empty">Nothing yet.</p>';
      $("#more").innerHTML = d.cursor ? '<button class="btn btn-ghost btn-sm">Load more</button>' : "";
      if (d.cursor) $("#more button").onclick = () => load(d.cursor);
    };
    await load();
  };

  boot();
})();
