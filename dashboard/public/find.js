// Search: one box for every page, action, post, genre and weekly report. Opens with Ctrl or Cmd + K, "/" or the
// magnifier; arrow keys move, Enter opens. Fetched the first time it is used. It reads the same answers the pages do.
(function () {
  "use strict";
  const A = window.rxtApp;
  if (!A) return;
  const { esc, cap, plural } = A;
  const PAGES = {
    overview: "today calendar draft publish switches home", new: "make create post carousel reel", queue: "upload our own reel photo schedule", slots: "plan times formats a day", genres: "reel prompts stories", music: "tracks songs beats",
    styles: "looks visual skills helpers", places: "photorealism locations environments backgrounds sets indoors outdoors night new", posts: "published slides captions numbers", analytics: "views reach shares growth", learning: "what the bot learned tests", trends: "creative patterns instagram ideas opportunities hooks", runs: "github actions steps bot", alerts: "problems failures token", reports: "weekly recap what works", audit: "activity log who did what",
  };
  const actions = () => [
    A.canPost() && ["Make a Reel", "#/new?format=reel", "New post, set to a Reel", "reel create"],
    A.canPost() && ["Make a carousel", "#/new?format=carousel", "New post, set to a carousel", "carousel create"],
    A.canPost() && ["Upload our own post", "#/queue", "Adds it to the queue", "upload queue"],
    [document.documentElement.getAttribute("data-desk") === "light" ? "Switch to dark" : "Switch to light", () => window.rxtFlipMode && window.rxtFlipMode(), "Changes how the desk looks on this device", "theme mode light dark cream"],
    ["Sign out", () => A.logout(), "On this device", "log out leave"],
  ].filter(Boolean);

  let box = null, from = null, rows = [], on = 0, watcher = null;
  function close() {
    if (!box) return;
    box.remove();
    box = null;
    document.body.style.overflow = "";
    document.querySelector(".page").inert = false;
    if (watcher) { const w = watcher; watcher = null; w.onclose = null; w.destroy(); }
    if (from && from.isConnected) from.focus({ preventScroll: true });
  }

  // How well some words fit: every word has to appear; a start of the name counts most.
  function score(words, name, more) {
    const n = name.toLowerCase(), all = `${n} ${more}`.toLowerCase();
    let s = 0;
    for (const w of words) {
      if (n.startsWith(w)) s += 6; else if (n.includes(` ${w}`)) s += 4; else if (n.includes(w)) s += 3; else if (all.includes(w)) s += 1; else return 0;
    }
    return s;
  }

  let data = { posts: [], files: null, genres: [], weeks: [] };
  async function gather() {
    const quiet = (p) => p.catch(() => null);
    const [o, files, g, docs] = await Promise.all([quiet(A.cached("/api/overview", 300)), quiet(A.cached("/api/posts", 300)), quiet(A.cached("/api/genres", 300)), quiet(A.cached("/api/docs", 300))]);
    data = { files, posts: files ? A.postList(files, (o && o.schedule) || {}) : [], genres: (g && g.genres) || [], weeks: (docs && docs.weekly) || [] };
    if (box) draw();
  }

  function results(q) {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean), out = [];
    const best = (list, n) => list.map((x) => ({ x, s: words.length ? score(words, x.name, x.more || "") : 1 })).filter((r) => r.s).sort((a, b) => b.s - a.s).slice(0, n).map((r) => r.x);
    const pages = best(Object.keys(PAGES).map((k) => ({ name: A.TITLES[k], more: PAGES[k], go: k === "overview" ? "#/" : `#/${k}`, icon: A.TITLES[k].charAt(0), sub: "" })), words.length ? 5 : 16);
    const acts = best(actions().map(([name, go, sub, more]) => ({ name, go, sub, more, icon: "+" })), 5);
    if (!words.length) return [["Do something", acts], ["Go to", pages]];
    if (pages.length) out.push(["Pages", pages]);
    if (acts.length) out.push(["Actions", acts]);
    const posts = best(data.posts.map((p) => ({ name: p.topic || "Post", more: `${p.hook || ""} ${p.caption || ""} ${p.format || "carousel"} ${p.reel_genre || ""}`, post: p, sub: `${cap(p.format || "carousel")}, ${A.dayLabel(A.whereDay(p))}` })), 8);
    if (posts.length) out.push(["Posts", posts]);
    const genres = best(data.genres.map((g) => ({ name: g.name, more: g.prompt, go: `#/genres?edit=${g.id}`, icon: "G", sub: "Reel genre" })), 4);
    if (genres.length) out.push(["Genres", genres]);
    const weeks = best(data.weeks.map((w) => ({ name: `Weekly recap ${w}`, more: "report week", go: `#/reports?doc=${encodeURIComponent(`weekly/${w}`)}`, icon: "R", sub: "Report" })), 4);
    if (weeks.length) out.push(["Reports", weeks]);
    return out;
  }

  function mark(i, scroll = true) {
    const els = box.querySelectorAll(".find-list a");
    if (!els.length) return;
    on = (i + els.length) % els.length;
    els.forEach((e, n) => { e.classList.toggle("on", n === on); e.setAttribute("aria-selected", n === on); });
    box.querySelector("input").setAttribute("aria-activedescendant", els[on].id);
    if (scroll) els[on].scrollIntoView({ block: "nearest" });
  }
  function draw() {
    const q = box.querySelector("input").value.trim(), groups = results(q);
    rows = groups.flatMap(([, list]) => list);
    let n = 0;
    box.querySelector(".find-list").innerHTML = groups.map(([title, list]) => `<h3>${title}</h3>${list.map((r) => {
      const img = r.post && data.files ? A.mediaFor(r.post, data.files)[0] : "";
      return `<a href="${typeof r.go === "string" ? esc(r.go) : "#"}" role="option" id="find-${n}" data-n="${n++}" tabindex="-1"><i aria-hidden="true">${img ? A.thumbs.img(img) : esc(r.icon || "")}</i><span><b>${esc(r.name)}</b></span><small>${esc(r.sub)}</small></a>`;
    }).join("")}`).join("") || `<p>Nothing matches “${esc(q)}”. Try a topic, a page or a word from a caption.</p>`;
    box.querySelector("[role=status]").textContent = q ? plural(rows.length, "result") : "";
    A.thumbs.watch(box);
    mark(0, false);
    box.querySelector(".find-list").scrollTop = 0;
  }
  function open(r) {
    close();
    if (r.post) A.openPost(r.post, data.files, r.post.draft ? {} : { list: data.posts.filter((p) => !p.draft) });
    else if (typeof r.go === "function") r.go();
    else location.hash = r.go;
  }

  window.rxtFind = function () {
    if (box) { close(); return; }
    A.closeModal();
    from = document.activeElement;
    box = document.createElement("div");
    box.className = "modal";
    box.innerHTML = `<div class="modal-box find-box" role="dialog" aria-modal="true" aria-label="Search the desk">
      <label><input type="search" placeholder="Search posts, pages and actions" autocomplete="off" spellcheck="false" enterkeyhint="go" role="combobox" aria-expanded="true" aria-controls="find-list" aria-label="Search posts, pages and actions"></label>
      <div class="find-list" id="find-list" role="listbox" aria-label="Results"></div><span class="sr-only" role="status"></span></div>`;
    document.body.append(box);
    document.body.style.overflow = "hidden";
    document.querySelector(".page").inert = true;
    if ("CloseWatcher" in window) { try { watcher = new CloseWatcher(); watcher.onclose = () => { watcher = null; close(); }; } catch { watcher = null; } }
    const input = box.querySelector("input");
    input.focus();
    input.addEventListener("input", draw);
    box.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); mark(on + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); mark(on - 1); }
      else if (e.key === "Enter") { e.preventDefault(); if (rows[on]) open(rows[on]); }
      else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
      else if (e.key === "Tab") e.preventDefault();   // the arrows do the moving in here
    });
    box.addEventListener("pointerdown", (e) => { if (e.target === box) close(); });
    box.addEventListener("click", (e) => { const a = e.target.closest("a[data-n]"); if (a) { e.preventDefault(); open(rows[Number(a.dataset.n)]); } });
    box.addEventListener("pointermove", (e) => { const a = e.target.closest("a[data-n]"); if (a && Number(a.dataset.n) !== on) mark(Number(a.dataset.n), false); }, { passive: true });
    draw();
    gather();
  };
})();
