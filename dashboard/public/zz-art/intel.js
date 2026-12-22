// Intelligence pages: Analytics intelligence (replaces the old Analytics page), AI learning engine,
// Instagram trend intelligence. Data: GET /api/intel?part=..., computed by the bot (intel/ in the repo).
// Every number shows where it comes from: measured (Instagram said so), estimated (worked out by the
// bot from measured numbers) or unavailable (Instagram does not offer it). Nothing here is made up.
(function () {
  "use strict";
  const A = window.rxtApp;
  if (!A) return;
  const { pages, $, esc, cached, num, num1, cap, plural, fmtDate, ago, setOffset } = A;

  const pct = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : `${Math.round(v * 100)}%`);
  const xx = (v) => (v === null || v === undefined ? "–" : `${(Math.round(v * 100) / 100).toFixed(2)}×`);
  const median = (a) => { const v = a.filter((x) => x !== null && x !== undefined && !Number.isNaN(x)).sort((p, q) => p - q); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
  const safeLink = (u) => (u && /^https:\/\//.test(u) ? u : null);
  const CONF = { high: "good", medium: "info", low: "warn" };
  const confBadge = (c) => `<span class="badge ${CONF[c] || "warn"}" data-tip="${esc(c === "high" ? "15+ posts, range clear of typical" : c === "medium" ? "5+ posts pointing the same way" : "Few posts: could easily be chance")}">${esc(c || "low")} confidence</span>`;
  const kindBadge = (k) => `<span class="src src-${k}" data-tip="${esc({ measured: "Instagram reported this number", estimated: "Worked out by the bot from measured numbers", unavailable: "Instagram does not offer this", predicted: "AI judgement, not observed", observed: "Seen in real Instagram data", reported: "Stated by a published source" }[k] || k)}">${esc(k)}</span>`;
  const LEVER = { hook_type: "Hook type", structure: "Structure", cta_type: "Call to action", topic_cluster: "Topic", length_band: "Reel length",
    hook_has_number: "Number in the hook", hook_is_question: "Question hook", hook_says_you: "Hook says “you”", hook_length: "Hook length",
    objective: "Objective", style: "Visual style", slot: "Time slot", genre: "Genre", angle: "Content type", template: "Carousel template", trend_format: "Instagram format used" };
  const GOAL = { views: "Views vs typical", shares: "Shares per 1,000 reached", saves: "Saves per 1,000 reached", watch: "Watch-through (estimated)", hold: "Kept past 3 s" };

  // A finding's evidence as words: {reels: 2, views_vs_typical: 0.77} -> "Reels 2, views vs typical 0.77×"
  function proof(e) {
    if (e === null || e === undefined || e === "") return "–";
    if (typeof e !== "object") return esc(e);
    if (Array.isArray(e)) return e.map(proof).join("; ");
    return `<span class="proof">${Object.entries(e).map(([k, x]) => {
      const word = esc(cap(k.replace(/_/g, " ")));
      const val = x && typeof x === "object" ? proof(x) : typeof x === "number" ? (/typical|vs_|ratio/.test(k) ? xx(x) : /rate|share|pct/.test(k) && Math.abs(x) <= 1 ? pct(x) : num1(x)) : esc(x);
      return `<span>${word} <b>${val}</b></span>`;
    }).join("")}</span>`;
  }

  function freshLine(fr, key, label) {
    const s = (fr.sources || {})[key];
    if (!s) return `${label}: not run yet`;
    return `${label} ${s.last_ok ? ago(s.last_ok) : "never worked"}${s.error ? ", last try failed" : ""}`;
  }
  function freshWarn(fr, keys) {
    const bad = keys.map((k) => [k, (fr.sources || {})[k]]).filter(([, s]) => s && s.error);
    return bad.map(([k, s]) => `<div class="callout warn"><strong>${esc(cap(k))}: last try failed ${esc(ago(s.last_try))}</strong>${esc(s.error)}${s.paused_until ? `<br>Paused until ${esc(fmtDate(s.paused_until))}.` : ""}</div>`).join("");
  }

  // A row per option: point estimate with its 80% range, on a log scale around "typical" (1×).
  function rangeRows(rows, { lo = 0.25, hi = 4, label = (r) => r.option } = {}) {
    if (!rows.length) return '<p class="muted small">No posts with this information yet.</p>';
    const L = Math.log(lo), H = Math.log(hi);
    const pos = (v) => `${Math.max(0, Math.min(100, ((Math.log(Math.max(lo, Math.min(hi, v))) - L) / (H - L)) * 100))}%`;
    return `<div class="rng-head"><span></span><div class="rng-axis"><span style="left:${pos(0.5)}">0.5×</span><span style="left:${pos(1)}">typical</span><span style="left:${pos(2)}">2×</span></div><span></span></div>
      <div class="rng-list">${rows.map((r) => {
        const tip = `<b>${esc(cap(label(r)))}</b><br>${xx(r.estimate)} typical after shrinking (raw ${xx(r.raw)})<br>80% range ${xx(r.range80[0])} to ${xx(r.range80[1])}<br>${r.n} post${r.n > 1 ? "s" : ""}, ${esc(r.confidence)} confidence`;
        const dir = r.confidence !== "low" ? (r.estimate >= 1 ? "up" : "down") : "flat";
        return `<div class="rng-row" data-tip="${esc(tip)}"><span class="lbl">${esc(cap(label(r)))}</span>
          <div class="rng-track"><span class="rng-one" style="left:${pos(1)}"></span>
            <span class="rng-bar ${dir}" style="left:${pos(r.range80[0])};width:calc(${pos(r.range80[1])} - ${pos(r.range80[0])})"></span>
            <span class="rng-dot ${dir}" style="left:${pos(r.estimate)}"></span></div>
          <span class="val">${xx(r.estimate)} <span class="n">${plural(r.n, "post")}</span> ${confBadge(r.confidence)}</span></div>`;
      }).join("")}</div>`;
  }

  // ------------------------------------------------------------------ Analytics intelligence

  pages.analytics = async function (v) {
    const d = await cached("/api/intel?part=analytics", 60);
    setOffset((d.schedule || {}).utc_offset);
    const a = d.analysis || {};
    const all = a.posts || [];
    const q = A.query(), kept = pages.analytics.ui || {};   // your filters stay put while you look at other pages
    const ui = pages.analytics.ui = { kind: "reel", days: "all", genre: "", topic: "", dim: "genre", sort: "posted_at", down: true, ...kept, open: q.get("post") || null };
    v.show(`
      <div class="page-head"><div><h1>Analytics <em>intelligence</em></h1>
        <p class="muted">Every post against this account's own typical post, what goes with better results, and a growth check. ${esc(freshLine(d.freshness, "instagram", "Instagram read"))}.</p></div>
        <a class="btn btn-ghost btn-sm" href="#/reports?doc=intel-analysis">Full report</a></div>
      ${freshWarn(d.freshness, ["instagram", "tagging"])}
      <div class="filters">
        <div class="seg" id="ai-kind" role="group" aria-label="Kind of post"><button data-v="reel">Reels</button><button data-v="feed">Carousels</button></div>
        <select id="ai-days" aria-label="Date range"><option value="all">All time</option><option value="90">Last 90 days</option><option value="30">Last 30 days</option><option value="14">Last 14 days</option></select>
        <select id="ai-genre" aria-label="Genre"></select>
        <select id="ai-topic" aria-label="Topic"></select>
      </div>
      <div id="ai-body"></div>
      <div class="card" id="ai-fb"><div class="card-head"><h2>Facebook Reels</h2><span class="muted small">Live from the Facebook Page. To look at only: the bot does not learn from these.</span></div><p class="muted small">Loading the Facebook numbers</p></div>`);
    facebookCard();
    if (!all.length) {
      $("#ai-body").innerHTML = '<div class="card empty"><h2>No numbers yet</h2><p>The intelligence job reads Instagram every 4 hours. The first results show up after its first run.</p></div>';
      return;
    }
    const genres = [...new Set(all.map((p) => p.genre).filter(Boolean))].sort();
    const topics = [...new Set(all.map((p) => p.topic_cluster).filter(Boolean))].sort();
    $("#ai-genre").innerHTML = `<option value="">All genres</option>${genres.map((g) => `<option value="${esc(g)}">${esc(cap(g.replace(/-/g, " ")))}</option>`).join("")}`;
    $("#ai-topic").innerHTML = `<option value="">All topics</option>${topics.map((g) => `<option value="${esc(g)}">${esc(cap(g))}</option>`).join("")}`;
    $("#ai-topic").hidden = !topics.length;

    const filtered = () => {
      const since = ui.days === "all" ? 0 : Date.now() - Number(ui.days) * 864e5;
      return all.filter((p) => p.kind === ui.kind && Date.parse(p.posted_at || 0) >= since
        && (!ui.genre || ui.kind !== "reel" || p.genre === ui.genre) && (!ui.topic || p.topic_cluster === ui.topic));
    };

    const draw = () => {
      document.querySelectorAll("#ai-kind button").forEach((b) => (b.classList.toggle("on", b.dataset.v === ui.kind), b.setAttribute("aria-pressed", b.dataset.v === ui.kind)));
      $("#ai-genre").hidden = ui.kind !== "reel" || !genres.length;
      const rows = filtered();
      const metric = ui.kind === "reel" ? "views" : "reach";
      const vals = rows.map((p) => p.latest[metric]);
      const scores = rows.map((p) => p.score).filter((x) => x !== null && x !== undefined);
      const acct = (a.account || []).filter((x) => x.followers !== undefined);
      const lastDay = acct[acct.length - 1];
      const nonF = lastDay && lastDay.reach ? (lastDay.reach_non_follower ?? null) : null;
      const findings = a.findings || [];
      $("#ai-body").innerHTML = `
        <div class="tiles">
          <div class="tile"><div class="label">Posts</div><div class="value">${rows.length}</div><div class="sub">${rows.filter((p) => p.record === "full").length} with full script on record</div></div>
          <div class="tile"><div class="label">Median ${metric}</div><div class="value">${num(median(vals))}</div><div class="sub">latest reading per post ${kindBadge("measured")}</div></div>
          <div class="tile"><div class="label">Median vs typical</div><div class="value">${xx(median(scores))}</div><div class="sub">${scores.length} posts with 5+ earlier ones to compare</div></div>
          <div class="tile"><div class="label">Engagement rate</div><div class="value">${pct(median(rows.map((p) => p.derived.engagement_rate)))}</div><div class="sub">median, interactions ÷ reach ${kindBadge("estimated")}</div></div>
          ${ui.kind === "reel" ? `<div class="tile"><div class="label">Kept past 3 s</div><div class="value">${pct(median(rows.map((p) => p.derived.hook_hold)))}</div><div class="sub">median, 1 − skip rate ${kindBadge("measured")}</div></div>` : ""}
          ${ui.kind === "reel" ? `<div class="tile"><div class="label">Watch-through</div><div class="value">${pct(median(rows.map((p) => p.derived.watch_through)))}</div><div class="sub">median avg watch ÷ length ${kindBadge("estimated")}</div></div>` : ""}
          <div class="tile"><div class="label">Followers</div><div class="value">${lastDay ? num(lastDay.followers) : "–"}</div><div class="sub">${lastDay ? `${esc(lastDay.day)}${nonF !== null ? `, ${pct(nonF / lastDay.reach)} of reach from non-followers` : ""}` : "daily account reading starts with the first run"}</div></div>
        </div>
        <div class="card"><div class="card-head"><h2>Growth analyst</h2><span class="muted small">Checked on every analysis. Findings are correlations.</span></div>
          ${findings.length ? findings.map((f) => `<div class="callout ${f.severity === "warning" ? "warn" : "info"} finding"><strong>${esc(f.title)}</strong>
            <dl><dt>What is happening</dt><dd>${esc(f.what)}</dd><dt>Likely why</dt><dd>${esc(f.why)}</dd><dt>Try</dt><dd>${esc(f.action)}</dd><dt>How we will know</dt><dd>${esc(f.measure)}, check on ${esc(f.check_on)}</dd>
            <dt>Evidence</dt><dd>${proof(f.evidence)}</dd></dl></div>`).join("") : '<p class="muted">No problems flagged right now.</p>'}
          <div class="table-wrap"><table><thead><tr><th>Check</th><th>Status</th><th>Note</th></tr></thead><tbody>
            ${(a.checks || []).map((c) => `<tr><td>${esc(c.name)}</td><td><span class="badge ${{ ok: "good", flagged: "warn", unavailable: "info" }[c.status] || "info"}">${esc(c.status)}</span></td><td class="small">${esc(c.note)}</td></tr>`).join("")}</tbody></table></div></div>
        <div class="card"><div class="card-head"><h2>Each ${ui.kind === "reel" ? "Reel" : "post"} vs our typical</h2><span class="muted small">Each dot is one post, against the median of our previous 20 at the same age. Press one for details.</span></div>
          <div id="ai-dots"></div></div>
        <div class="card"><div class="card-head"><h2>What goes with better results</h2>
          <select id="ai-dim" aria-label="Group by">${Object.keys((a.groups || {})[ui.kind] || {}).map((k) => `<option value="${k}">${esc(LEVER[k] || k)}</option>`).join("")}</select></div>
          <div id="ai-groups"></div>
          <p class="muted small">All-time estimates: the date, genre and topic filters don't change this section. Bot-made posts only, each against our other posts. Estimates are pulled toward typical until enough posts back them, so one viral post cannot top a list on its own. Correlation, not proof: a deliberate test is what settles it.</p></div>
        <div class="card"><div class="card-head"><h2>Leaders</h2></div><div class="leaders" id="ai-leaders"></div></div>
        <div class="card" id="ai-drill" hidden></div>
        <div class="card"><div class="card-head"><h2>Every post</h2><button class="btn btn-ghost btn-sm" id="ai-csv">Download as CSV</button></div><div class="table-wrap" id="ai-table"></div></div>
        <div class="card"><div class="card-head"><h2>What Instagram gives us</h2></div><div class="avail">
          ${["measured", "estimated", "unavailable"].map((k) => `<div><h3>${kindBadge(k)}</h3><ul>${((a.availability || {})[k] || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("")}</div></div>`;
      drawDots(rows);
      const dims = Object.keys((a.groups || {})[ui.kind] || {});
      if (!dims.includes(ui.dim)) ui.dim = dims[0];
      if (dims.length) { $("#ai-dim").value = ui.dim; $("#ai-dim").onchange = () => { ui.dim = $("#ai-dim").value; drawGroups(); }; }
      drawGroups();
      drawLeaders(rows);
      drawTable(rows, metric);
      if (ui.open && rows.some((p) => p.media_id === ui.open)) drill(ui.open);
    };

    // Every post as a table: press a column's name to sort by it.
    const drawTable = (rows, metric) => {
      const reel = ui.kind === "reel", m = (k) => (p) => p.latest[k];
      const cols = [["posted_at", "Posted", (p) => p.posted_at, (p) => esc(fmtDate(p.posted_at, false))],
        ["hook", "Hook", (p) => (p.hook || p.topic || "").toLowerCase(), (p) => `<button type="button" class="linkish" data-id="${esc(p.media_id)}">${esc((p.hook || p.topic || "Post").slice(0, 70))}</button>${p.source !== "bot" ? ` <span class="badge info">${esc(p.source)}</span>` : ""}`],
        ...(reel ? [["genre", "Genre", (p) => p.genre, (p) => esc(cap((p.genre || "").replace(/-/g, " ")))], ["style", "Style", (p) => p.style, (p) => esc(cap((p.style || "").replace(/-/g, " ")))]] : [["angle", "Type", (p) => p.angle, (p) => esc(cap(p.angle || ""))]]),
        [metric, cap(metric), m(metric), (p) => num(p.latest[metric]), 1], ["score", "vs typical", (p) => p.score, (p) => xx(p.score), 1], ["shares", "Shares", m("shares"), (p) => num(p.latest.shares), 1], ["saved", "Saves", m("saved"), (p) => num(p.latest.saved), 1],
        ...(reel ? [["watch_through", "Watch-through", (p) => p.derived.watch_through, (p) => pct(p.derived.watch_through), 1]] : []),
        ["age", "Read at", (p) => p.latest_checkpoint, (p) => esc(p.latest_checkpoint)]];
      if (!cols.some((c) => c[0] === ui.sort)) ui.sort = "posted_at";
      const by = cols.find((c) => c[0] === ui.sort)[2];
      const none = (x) => x === null || x === undefined || x === "" || Number.isNaN(x);
      const sorted = rows.slice().sort((p, r) => { const a = by(p), b = by(r); if (none(a) || none(b)) return none(a) - none(b); return (a < b ? -1 : a > b ? 1 : 0) * (ui.down ? -1 : 1); });
      $("#ai-table").innerHTML = `<table><thead><tr>${cols.map(([k, l, , , n]) => `<th class="${n ? "num" : ""}" aria-sort="${ui.sort === k ? (ui.down ? "descending" : "ascending") : "none"}"><button class="sort" data-k="${k}">${esc(l)}</button></th>`).join("")}</tr></thead><tbody>
        ${sorted.map((p) => `<tr class="click" data-id="${esc(p.media_id)}">${cols.map(([, , , show, n]) => `<td class="${n ? "num" : ""}">${show(p)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
      document.querySelectorAll("#ai-table .sort").forEach((b) => { b.onclick = () => { if (ui.sort === b.dataset.k) ui.down = !ui.down; else { ui.sort = b.dataset.k; ui.down = !["hook", "genre", "style", "angle"].includes(ui.sort); } drawTable(rows, metric); document.querySelector(`#ai-table .sort[data-k="${ui.sort}"]`)?.focus(); }; });
      document.querySelectorAll("#ai-table tr.click").forEach((tr) => { tr.onclick = () => drill(tr.dataset.id); });  // the button inside each row gives keyboard access
      $("#ai-csv").onclick = () => {
        const q2 = (x) => { const t = none(x) ? "" : String(x); return /[",\n]|^[=+@-]/.test(t) ? `"${(/^[=+@-]/.test(t) && Number.isNaN(Number(t)) ? "'" : "") + t.replace(/"/g, '""')}"` : t; };
        const heads = ["posted_at", "hook", "topic", "format", "genre", "style", "type", "slot", "views", "reach", "likes", "comments", "saves", "shares", "vs_typical", "watch_through", "kept_past_3s"];
        const lines = sorted.map((p) => [p.posted_at, p.hook, p.topic, p.format, p.genre, p.style, p.angle, p.slot, p.latest.views, p.latest.reach, p.latest.likes, p.latest.comments, p.latest.saved, p.latest.shares, p.score, p.derived.watch_through, p.derived.hook_hold].map(q2).join(","));
        const a2 = document.createElement("a");
        a2.href = URL.createObjectURL(new Blob(["\ufeff" + [heads.join(","), ...lines].join("\r\n")], { type: "text/csv" }));
        a2.download = `rxt-${reel ? "reels" : "carousels"}-${new Date().toISOString().slice(0, 10)}.csv`;
        a2.click();
        setTimeout(() => URL.revokeObjectURL(a2.href), 5000);
      };
    };

    const drawDots = (rows) => {
      const pts = rows.filter((p) => p.score !== null && p.score !== undefined);
      const box = $("#ai-dots");
      if (pts.length < 2) { box.innerHTML = '<p class="muted small">Needs posts with at least 5 earlier ones of the same format.</p>'; return; }
      const W = Math.max(320, Math.round(box.clientWidth || 900)), H = W < 600 ? 210 : 250, L = 46, R = 10, T = 12, B = 26;
      const t0 = Date.parse(pts[0].posted_at), t1 = Date.parse(pts[pts.length - 1].posted_at) || t0 + 1;
      const lo = Math.log(0.25), hi = Math.log(8);
      const X = (t) => L + (W - L - R) * ((t - t0) / Math.max(1, t1 - t0));
      const Y = (v) => T + (H - T - B) * (1 - (Math.log(Math.max(0.25, Math.min(8, v))) - lo) / (hi - lo));
      const ticks = [0.25, 0.5, 1, 2, 4, 8];
      // the line: the median of each post and the four before it, so a trend shows without one hit bending it
      const run = pts.map((p, i) => [X(Date.parse(p.posted_at)), Y(median(pts.slice(Math.max(0, i - 4), i + 1).map((x) => x.score)))]).slice(Math.min(2, pts.length - 1));
      const metric = ui.kind === "reel" ? "views" : "reach";
      box.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Each post compared with our typical post">
        ${ticks.map((v) => `<line class="grid-line${v === 1 ? " one" : ""}" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"></line><text class="axis-text" x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${v === 1 ? "typical" : v + "×"}</text>`).join("")}
        ${run.length > 1 ? `<path class="run-line" d="M${run.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L")}"></path>` : ""}
        ${pts.map((p) => { const t = `<b>${esc((p.hook || p.topic || "").slice(0, 80))}</b><br>${esc(fmtDate(p.posted_at, false))}${p.genre ? ", " + esc(p.genre) : ""}<br>${num((p.values || {})[p.compare_at] ?? p.latest[metric])} ${metric} at ${esc(p.compare_at)}, ${xx(p.score)} typical`;
          return `<g class="pt ${p.score >= 1 ? "up" : "down"}" tabindex="0" role="button" aria-label="${esc(`${(p.hook || p.topic || "Post").slice(0, 60)}, ${xx(p.score)} our typical`)}" data-id="${esc(p.media_id)}" data-tip="${esc(t)}"><circle class="hit" cx="${X(Date.parse(p.posted_at))}" cy="${Y(p.score)}" r="14"></circle><circle cx="${X(Date.parse(p.posted_at))}" cy="${Y(p.score)}" r="${W < 600 ? 4.5 : 5}"></circle></g>`; }).join("")}
        <text class="axis-text" x="${L}" y="${H - 6}">${esc(fmtDate(pts[0].posted_at, false))}</text><text class="axis-text" x="${W - R}" y="${H - 6}" text-anchor="end">${esc(fmtDate(pts[pts.length - 1].posted_at, false))}</text></svg>`;
      box.insertAdjacentHTML("beforeend", '<p class="keys"><span><i class="k-dot up"></i>Above typical</span><span><i class="k-dot down"></i>Below typical</span><span><i class="k-line"></i>Middle of the last 5 posts</span></p>');
      box.querySelectorAll("g.pt").forEach((c) => {
        c.onclick = () => drill(c.dataset.id);
        c.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); drill(c.dataset.id); } };
      });
    };

    const drawGroups = () => {  // whole-history estimates, shown as they are (never cut down by the filters)
      const g = ((a.groups || {})[ui.kind] || {})[ui.dim] || [];
      $("#ai-groups").innerHTML = rangeRows(g, { label: (r) => String(r.option).replace(/-/g, " ") });
    };

    const drawLeaders = (rows) => {  // ranked within the filtered posts, same rules as the bot's analysis
      const scored = rows.filter((p) => p.score !== null && p.score !== undefined);
      const top = (key) => rows.filter((p) => (p.derived[key] || 0) > 0 && (p.latest.reach || 0) >= 30).sort((p, q) => q.derived[key] - p.derived[key]).slice(0, 5);
      const L = { best: scored.slice().sort((p, q) => q.score - p.score).slice(0, 5), worst: scored.slice().sort((p, q) => p.score - q.score).slice(0, 5),
        most_shared: top("shares_per_1k_reach"), most_saved: top("saves_per_1k_reach"), best_watch_through: top("watch_through"), best_hook_hold: top("hook_hold") };
      const list = (key, title, fmt) => {
        const items = L[key] || [];
        return `<div><h3>${esc(title)}</h3>${items.length ? `<ol>${items.map((p) => `<li><button type="button" class="linkish" data-id="${esc(p.media_id)}">${esc((p.hook || p.topic || "").slice(0, 60))}</button> <span class="muted small">${fmt(p)}</span></li>`).join("")}</ol>` : '<p class="muted small">Not enough data</p>'}</div>`;
      };
      $("#ai-leaders").innerHTML = list("best", "Best vs typical", (p) => xx(p.score)) + list("worst", "Weakest vs typical", (p) => xx(p.score))
        + list("most_shared", "Most shared", (p) => `${num1(p.derived.shares_per_1k_reach)} / 1k reached`) + list("most_saved", "Most saved", (p) => `${num1(p.derived.saves_per_1k_reach)} / 1k reached`)
        + (ui.kind === "reel" ? list("best_watch_through", "Watched furthest", (p) => pct(p.derived.watch_through)) + list("best_hook_hold", "Strongest first 3 s", (p) => pct(p.derived.hook_hold)) : "");
      document.querySelectorAll("#ai-leaders [data-id]").forEach((x) => { x.onclick = () => drill(x.dataset.id); });
    };

    const drill = (id) => {
      const p = all.find((x) => x.media_id === id);
      if (!p) return;
      ui.open = id;
      const c = d.content[id] || Object.values(d.content).find((r) => r.media_id === id) || {};
      const s = (d.snapshots[id] || {}).checkpoints || {};
      const cps = ["1h", "1d", "3d", "7d", "28d"];
      const metrics = [...new Set(Object.values(s).flatMap((x) => Object.keys(x.metric_status || x.metrics || {})))];
      const cell = (cp, m) => {
        const x = s[cp];
        if (!x) return '<td class="muted">–</td>';
        if (x.status === "missed") return '<td class="muted small">missed</td>';
        const st = (x.metric_status || {})[m];
        if (x.metrics && x.metrics[m] !== undefined) return `<td class="num">${m === "ig_reels_avg_watch_time" ? num1(x.metrics[m] / 1000) + " s" : num(x.metrics[m])}</td>`;
        return `<td class="small muted">${esc(st || "–")}</td>`;
      };
      const link = safeLink(p.permalink || c.permalink);
      const box = $("#ai-drill");
      box.hidden = false;
      box.innerHTML = `<div class="card-head"><h2>${esc((p.hook || p.topic || "Post").slice(0, 90))}</h2><div class="row"><button class="btn btn-ghost btn-sm" id="ai-see">See the post</button>${link ? `<a class="btn btn-ghost btn-sm" href="${esc(link)}" target="_blank" rel="noopener noreferrer">Open on Instagram</a>` : ""}<button class="btn btn-ghost btn-sm" id="ai-close">Close</button></div></div>
        <p class="muted small">${esc(fmtDate(p.posted_at))}, ${esc(p.format)}${p.genre ? ", " + esc(p.genre) : ""}${p.style ? ", " + esc(p.style) : ""}${p.duration_s ? `, ${num1(p.duration_s)} s` : ""}${p.slot ? ", " + esc(p.slot) : ""}, record ${esc(p.record)}</p>
        <div class="table-wrap"><table><thead><tr><th>Metric</th>${cps.map((x) => `<th class="num">${x}${s[x] && s[x].age_h ? `<div class="muted small">${num1(s[x].age_h)} h</div>` : ""}</th>`).join("")}</tr></thead>
          <tbody>${metrics.map((m) => `<tr><td>${esc(m.replace(/_/g, " "))}</td>${cps.map((cp) => cell(cp, m)).join("")}</tr>`).join("")}</tbody></table></div>
        <div class="drill-grid">
          <div><h3>Worked out ${kindBadge("estimated")}</h3><ul>${Object.entries(p.derived).map(([k, v]) => `<li>${esc(k.replace(/_/g, " "))}: <b>${/rate|through/.test(k) ? pct(v) : num1(v)}</b></li>`).join("") || "<li class='muted'>nothing yet</li>"}</ul>
            ${p.lift && Object.keys(p.lift).length ? `<h3>Vs typical</h3><ul>${Object.entries(p.lift).map(([cp, l]) => `<li>${esc(cp)}: <b>${xx(l.x)}</b> <span class="muted small">(typical ${num(l.baseline)}, ${l.n} earlier posts)</span></li>`).join("")}</ul>` : ""}
            <h3>Tags</h3><p class="small">${["hook_type", "structure", "cta_type", "topic_cluster", "objective"].map((k) => p[k] ? `<span class="chip">${esc(LEVER[k] || k)}: ${esc(p[k])}</span>` : "").join(" ") || '<span class="muted">not tagged yet</span>'} ${c.tags_by ? kindBadge("predicted") : ""}</p></div>
          <div>${c.cta ? `<h3>Call to action</h3><p>${esc(c.cta)}</p>` : ""}
            ${c.spine ? `<h3>Story spine</h3><p class="small">${esc(c.spine)}</p>` : ""}
            ${(c.on_screen || []).length ? `<details><summary class="small">On-screen script (${c.on_screen.length} lines)</summary><ol class="small">${c.on_screen.map((l) => `<li>${esc(l)}</li>`).join("")}</ol></details>` : ""}
            ${(c.idea_scores || []).length ? `<details open><summary class="small">Idea scores before writing ${kindBadge("predicted")}</summary><ol class="small">${c.idea_scores.map((x) => `<li><b>${esc(x.total)}</b> ${esc(x.concept || "")} <span class="muted">${esc(x.reason || "")}</span></li>`).join("")}</ol></details>` : ""}
            ${c.levers ? `<p class="small muted">Test: ${esc(c.levers.test || "–")}${c.levers.opportunity ? `, format: ${esc(c.levers.opportunity)}` : ""}</p>` : ""}</div></div>`;
      $("#ai-see").onclick = async () => {
        try {
          const files = await cached("/api/posts", 120), list = A.postList(files, d.schedule), hit = list.find((x) => x.media_id === id);
          if (hit) A.openPost(hit, files); else A.toast("This post isn't in the Posts list", 4000);
        } catch (e) { A.oops(e); }
      };
      $("#ai-close").onclick = () => { box.hidden = true; ui.open = null; };
      box.scrollIntoView({ behavior: "smooth", block: "start" });
    };

    document.querySelectorAll("#ai-kind button").forEach((b) => { b.onclick = () => { ui.kind = b.dataset.v; ui.open = null; draw(); }; });
    $("#ai-days").onchange = () => { ui.days = $("#ai-days").value; draw(); };
    $("#ai-genre").onchange = () => { ui.genre = $("#ai-genre").value; draw(); };
    $("#ai-topic").onchange = () => { ui.topic = $("#ai-topic").value; draw(); };
    if (ui.days !== "all") $("#ai-days").value = ui.days;
    if (genres.includes(ui.genre)) $("#ai-genre").value = ui.genre; else ui.genre = "";
    if (topics.includes(ui.topic)) $("#ai-topic").value = ui.topic; else ui.topic = "";
    draw();
  };

  // Harish (2026-12-20): Facebook numbers on view only; kept out of intel/ and learning on purpose.
  async function facebookCard() {
    const box = () => $("#ai-fb");
    let d;
    try { d = await cached("/api/facebook", 300); } catch (e) { if (box()) box().querySelector("p").textContent = e.message; return; }
    if (!box()) return;
    const head = box().querySelector(".card-head").outerHTML;
    if (!d.enabled) { box().innerHTML = head + '<p class="muted small">Needs the Page token in the dashboard settings.</p>'; return; }
    const rows = d.reels || [];
    if (!rows.length) { box().innerHTML = head + '<p class="muted small">No Reels on the Facebook Page yet. They show here once the bot cross-posts one.</p>'; return; }
    const sum = (k) => rows.reduce((a, r) => a + (r.metrics[k] || 0), 0);
    const failed = rows.filter((r) => r.error).length;
    box().innerHTML = head + `
      <div class="tiles">
        <div class="tile"><div class="label">Reels</div><div class="value">${rows.length}</div><div class="sub">most recent 25</div></div>
        <div class="tile"><div class="label">Plays</div><div class="value">${num(sum("plays"))}</div><div class="sub">total</div></div>
        <div class="tile"><div class="label">Reached</div><div class="value">${num(sum("reach"))}</div><div class="sub">total</div></div>
        <div class="tile"><div class="label">Reactions</div><div class="value">${num(sum("reactions"))}</div><div class="sub">${num(sum("comments"))} comments, ${num(sum("shares"))} shares</div></div>
      </div>
      ${failed ? `<div class="callout warn small">Facebook didn't give numbers for ${failed} Reel${failed > 1 ? "s" : ""}: ${esc((d.errors || [])[0] || "")}. The Page token may need the <code>read_insights</code> permission.</div>` : ""}
      <div class="table-wrap"><table><thead><tr><th>Posted</th><th>Reel</th><th class="num">Plays</th><th class="num">Reached</th><th class="num">Avg watch</th><th class="num">Reactions</th><th class="num">Comments</th><th class="num">Shares</th></tr></thead><tbody>
        ${rows.map((r) => { const m = r.metrics, link = safeLink(r.link);
          return `<tr><td>${esc(r.posted_at ? fmtDate(r.posted_at, false) : "")}</td><td>${link ? `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer">${esc(r.topic.slice(0, 70))}</a>` : esc(r.topic.slice(0, 70))}</td>
            ${r.error ? '<td colspan="6" class="small muted">no numbers</td>' : `<td class="num">${num(m.plays)}</td><td class="num">${num(m.reach)}</td><td class="num">${m.avg_watch_ms ? num1(m.avg_watch_ms / 1000) + " s" : "–"}</td><td class="num">${num(m.reactions)}</td><td class="num">${num(m.comments)}</td><td class="num">${num(m.shares)}</td>`}</tr>`; }).join("")}
      </tbody></table></div>
      <p class="muted small">Updated ${esc(ago(d.fetched_at))}.</p>`;
  }

  // ------------------------------------------------------------------ AI learning engine

  pages.learning = async function (v) {
    const d = await cached("/api/intel?part=learning", 60);
    const s = d.strategy || {};
    const b = (d.beliefs || {}).beliefs || {};
    const goals = Object.keys(GOAL).filter((g) => b[g]);
    const ui = { goal: goals.includes("views") ? "views" : goals[0], scope: "account", lever: "hook_type" };
    v.show(`
      <div class="page-head"><div><h1>AI <em>learning</em> engine</h1>
        <p class="muted">What the bot has learned from its own Reels, what it changed, and what it is testing next. It steers how every Reel is told, in every genre; it never picks the genre or style for you. ${esc(freshLine(d.freshness, "learning", "Updated"))}.</p></div></div>
      ${freshWarn(d.freshness, ["learning"])}
      <div id="ln-body"></div>`);
    if (!s.version) {
      $("#ln-body").innerHTML = '<div class="card empty"><h2>Nothing learned yet</h2><p>The learning engine runs after each analysis (every 4 hours).</p></div>';
      return;
    }
    const lv = s.levers || {};
    const calls = (k) => Object.entries(lv).flatMap(([dim, c]) => (c[k] || []).map((x) => ({ dim, ...x })));
    const lean = calls("lean in"), ease = calls("ease off");
    const changes = d.decisions.filter((x) => x.type === "change");
    $("#ln-body").innerHTML = `
      <div class="tiles">
        <div class="tile"><div class="label">Reels learned from</div><div class="value">${num(s.reels_used)}</div><div class="sub">bot-made, with numbers</div></div>
        <div class="tile"><div class="label">Patterns acted on</div><div class="value">${lean.length + ease.length}</div><div class="sub">medium or high confidence only</div></div>
        <div class="tile"><div class="label">Tests queued</div><div class="value">${(s.tests || []).length}</div><div class="sub">one per Reel, in turn</div></div>
        <div class="tile"><div class="label">Decisions logged</div><div class="value">${changes.length}</div><div class="sub">strategy ${esc(s.version)}</div></div>
      </div>
      <div class="grid grid-3">
        <div class="card"><div class="card-head"><h2>Leaning in</h2></div>${lean.length ? `<ul class="calls">${lean.map((x) => `<li><b>${esc(LEVER[x.dim] || x.dim)}: ${esc(x.option)}</b><span>${esc(GOAL[x.goal])} ${xx(x.estimate)}, ${x.n} Reels</span>${confBadge(x.confidence)}</li>`).join("")}</ul>` : '<p class="muted">Nothing yet. No pattern has reached medium confidence, so the bot keeps testing instead of guessing.</p>'}</div>
        <div class="card"><div class="card-head"><h2>Easing off</h2></div>${ease.length ? `<ul class="calls">${ease.map((x) => `<li><b>${esc(LEVER[x.dim] || x.dim)}: ${esc(x.option)}</b><span>${esc(GOAL[x.goal])} ${xx(x.estimate)}, ${x.n} Reels</span>${confBadge(x.confidence)}</li>`).join("")}</ul>` : '<p class="muted">Nothing yet.</p>'}</div>
        <div class="card"><div class="card-head"><h2>Testing next</h2></div><ol class="calls">${(s.tests || []).map((t) => `<li><b>${esc(LEVER[t.lever] || t.lever)}: ${esc(t.option)}</b><span>${t.reels_so_far} Reels so far</span></li>`).join("") || '<li class="muted">Nothing queued</li>'}</ol></div>
      </div>
      <div class="card"><div class="card-head"><h2>Beliefs</h2><div class="row">
          <div class="seg" id="ln-goal">${Object.keys(GOAL).filter((g) => b[g]).map((g) => `<button data-v="${g}">${esc(GOAL[g])}</button>`).join("")}</div>
          <select id="ln-scope" aria-label="Scope"></select><select id="ln-lever" aria-label="Lever"></select></div></div>
        <div id="ln-beliefs"></div>
        <p class="muted small">A genre's estimate starts from the account-wide one and only moves with that genre's own Reels. Every genre is treated the same way.</p></div>
      <div class="card"><div class="card-head"><h2>Per genre</h2></div><div class="genre-grid">${Object.entries(s.genres || {}).sort().map(([g, x]) => `<div class="genre-card"><b>${esc(cap(g.replace(/-/g, " ")))}</b><span class="muted small">${x.reels} Reel${x.reels === 1 ? "" : "s"}</span>
        ${x.levers.length ? `<ul>${x.levers.map((c) => `<li>${esc(c.call)}: ${esc(LEVER[c.lever] || c.lever)} = ${esc(c.option)} ${confBadge(c.confidence)}</li>`).join("")}</ul>` : '<p class="small muted">No clear pattern yet: follows account-wide learning.</p>'}</div>`).join("")}</div></div>
      <div class="card"><div class="card-head"><h2>Decision history</h2><span class="muted small">Every change of strategy, with evidence and a check-back 14 days later</span></div>
        ${d.decisions.length ? `<ul class="timeline">${d.decisions.map((x) => x.type === "change"
          ? `<li><span class="when">${esc(fmtDate(x.at, false))}</span><div><b>${esc(LEVER[x.lever] || x.lever)}: ${esc(x.option)}</b> ${esc(x.from)} → <b>${esc(x.to)}</b><div class="small muted">${esc(x.goal)} ${xx(x.estimate)} (80% ${xx(x.range80[0])}–${xx(x.range80[1])}), ${x.n} Reels, ${esc(x.confidence)}, ${esc(x.basis)}, check on ${esc(x.check_on)}</div></div></li>`
          : `<li><span class="when">${esc(fmtDate(x.at, false))}</span><div>Check-back: <b>${esc(LEVER[x.lever] || x.lever)}: ${esc(x.option)}</b> <span class="badge ${x.result === "held" ? "good" : "warn"}">${esc(x.result)}</span><div class="small muted">${Array.isArray(x.posts_since) ? x.posts_since.length : x.posts_since} Reels since, ${xx(x.vs_typical ?? x.views_vs_typical)} typical ${esc(x.goal || "views")}</div></div></li>`).join("")}</ul>` : '<p class="muted">No changes yet. The first one is logged when a pattern reaches medium confidence.</p>'}</div>
      <div class="card"><div class="card-head"><h2>Learning reports</h2>${d.reports.length ? `<select id="ln-rep" aria-label="Report">${d.reports.map((r) => `<option value="${esc(r)}">${esc(r.replace(/^learning-|\.md$/g, ""))}</option>`).join("")}</select>` : ""}</div><div class="md" id="ln-doc">${d.reports.length ? "" : '<p class="muted">The first weekly report is written on Monday.</p>'}</div></div>`;
    const scopes = () => [["account", "Account-wide"], ...Object.keys((b[ui.goal] || {}).genres || {}).sort().map((g) => [g, cap(g.replace(/-/g, " "))])];
    const levers = () => Object.keys(ui.scope === "account" ? ((b[ui.goal] || {}).account || {}) : (((b[ui.goal] || {}).genres || {})[ui.scope] || {}));
    const drawB = () => {
      document.querySelectorAll("#ln-goal button").forEach((x) => x.classList.toggle("on", x.dataset.v === ui.goal));
      const sc = scopes();
      if (!sc.some(([k]) => k === ui.scope)) ui.scope = "account";
      $("#ln-scope").innerHTML = sc.map(([k, l]) => `<option value="${esc(k)}">${esc(l)}</option>`).join("");
      $("#ln-scope").value = ui.scope;
      const lvs = levers();
      if (!lvs.includes(ui.lever)) ui.lever = lvs[0];
      $("#ln-lever").innerHTML = lvs.map((k) => `<option value="${esc(k)}">${esc(LEVER[k] || k)}</option>`).join("");
      if (ui.lever) $("#ln-lever").value = ui.lever;
      const src = ui.scope === "account" ? (b[ui.goal] || {}).account : ((b[ui.goal] || {}).genres || {})[ui.scope];
      const rows = Object.entries((src || {})[ui.lever] || {}).map(([option, e]) => ({ option, ...e })).sort((p, q) => q.estimate - p.estimate);
      $("#ln-beliefs").innerHTML = rangeRows(rows);
    };
    document.querySelectorAll("#ln-goal button").forEach((x) => { x.onclick = () => { ui.goal = x.dataset.v; drawB(); }; });
    $("#ln-scope").onchange = () => { ui.scope = $("#ln-scope").value; drawB(); };
    $("#ln-lever").onchange = () => { ui.lever = $("#ln-lever").value; drawB(); };
    drawB();
    if (d.reports.length) {
      let want = null;
      const show = async (r) => {
        want = r;
        const box = $("#ln-doc");
        box.innerHTML = '<div class="sk-page"><i class="sk sk-line"></i><i class="sk sk-line"></i><i class="sk sk-line sk-short"></i></div>';
        let html;
        try { html = window.renderMarkdown((await cached(`/api/doc?name=${encodeURIComponent("intel/" + r)}`, 60)).text); } catch (e) { html = `<p class="error">${esc(e.message)}</p>`; }
        if (want === r && box.isConnected) box.innerHTML = html;  // only the report still picked
      };
      $("#ln-rep").onchange = () => show($("#ln-rep").value);
      show(d.reports[0]);
    }
  };

  // ------------------------------------------------------------------ Instagram trend intelligence

  const STAGES = ["emerging", "growing", "popular", "saturated", "declining"];
  const FACTOR = { instagram_relevance: "Instagram relevance", popularity: "Popularity now", momentum: "Momentum", audience_relevance: "Audience fit",
    shareability: "Shareability", save_potential: "Save potential", retention_potential: "Retention potential", brand_compatibility: "Brand fit",
    freshness: "Not saturated (AI estimate)", ease_of_adaptation: "Easy to animate" };

  pages.trends = async function (v) {
    const d = await cached("/api/intel?part=trends", 60);
    const cat = d.formats || {};
    const fm = Object.values(cat.formats || {}).filter((f) => (f.evidence || []).length);
    const opps = (d.opportunities || []).filter((o) => o.status === "new").sort((p, q) => (q.score || 0) - (p.score || 0));
    const used = (d.opportunities || []).filter((o) => o.status === "used");
    v.show(`
      <div class="page-head"><div><h1>Instagram <em>trend</em> intelligence</h1>
        <p class="muted">Reel formats that are working on Instagram now, from viral accounts across niches and published Instagram trend write-ups, scored for RXT and turned into Reel ideas. Formats only: no news, holidays or search trends. ${cat.researched_at ? `Researched ${esc(ago(cat.researched_at))}` : "Not researched yet"}${(cat.accounts_checked || []).length ? `, ${cat.accounts_checked.length} accounts read` : ""}${cat.engines && Object.keys(cat.engines).length ? `, AI: ${esc([...new Set(Object.values(cat.engines))].map(cap).join(" + "))}` : ""}.</p></div></div>
      ${freshWarn(d.freshness, ["trends", "opportunities"])}${(cat.errors || []).length ? `<details class="small muted"><summary>${cat.errors.length} source note(s) from the last run</summary><ul>${cat.errors.map((e) => `<li>${esc(e)}</li>`).join("")}</ul></details>` : ""}
      <div id="tr-body"></div>`);
    if (!fm.length) {
      $("#tr-body").innerHTML = '<div class="card empty"><h2>No formats yet</h2><p>Trend research runs every 3 days inside the intelligence job. The first run happens after the update is merged.</p></div>';
      return;
    }
    const sorted = fm.slice().sort((p, q) => (q.score || 0) - (p.score || 0));
    $("#tr-body").innerHTML = `
      <div class="tiles">
        <div class="tile"><div class="label">Formats tracked</div><div class="value">${fm.length}</div><div class="sub">${fm.filter((f) => f.stage === "emerging" || f.stage === "growing").length} emerging or growing</div></div>
        <div class="tile"><div class="label">Reel ideas ready</div><div class="value">${opps.length}</div><div class="sub">offered to every genre's brief</div></div>
        <div class="tile"><div class="label">Used by RXT</div><div class="value">${used.length}</div><div class="sub">results show on Analytics</div></div>
        <div class="tile"><div class="label">Sources</div><div class="value">${(cat.accounts_checked || []).length + (cat.sources_last_run || []).length}</div><div class="sub">accounts + web pages last run</div></div>
      </div>
      <div class="card"><div class="card-head"><h2>Recommended Reel opportunities</h2><span class="muted small">AI-written from observed and reported evidence. Predictions until tested on RXT.</span></div>
        ${opps.length ? `<div class="opp-grid">${opps.map((o) => `<article class="opp">
          <div class="row"><span class="badge brand">${esc(o.score ?? "–")}/10</span><span class="badge info">${esc(o.stage || "")}</span>${confBadge(o.confidence)}</div>
          <h3>${esc(o.title || o.format)}</h3><p class="muted small">${esc([o.format, o.why].filter(Boolean).join(", "))}</p>
          <p>${esc(o.adaptation || "")}</p>
          <h4>Three hooks</h4><ol>${(Array.isArray(o.hooks) ? o.hooks : []).map((h) => `<li>${esc(h)}</li>`).join("")}</ol>
          <details><summary class="small">Script, direction, caption</summary><ol class="small">${(Array.isArray(o.script) ? o.script : o.script ? [String(o.script)] : []).map((l) => `<li>${esc(l)}</li>`).join("")}</ol>
            <p class="small"><b>Visual and editing:</b> ${esc(o.direction || "")}</p><p class="small"><b>Caption:</b> ${esc(o.caption || "")}</p><p class="small"><b>CTA:</b> ${esc(o.cta || "")}</p></details>
          <p class="small muted">Fits: ${(Array.isArray(o.fits_genres) ? o.fits_genres : []).map((g) => `<span class="chip">${esc(g)}</span>`).join(" ") || "any genre"}${o.window ? ` Window: ${esc(o.window)}` : ""}</p>
          <details><summary class="small">Evidence (${(o.evidence || []).length})</summary>${evidence(o.evidence)}</details>
          ${A.canPost && A.canPost() ? `<div class="row opp-act"><button class="btn opp-make" type="button" data-id="${esc(o.id)}">Make this Reel</button></div>` : ""}</article>`).join("")}</div>` : '<p class="muted">No open ideas: every strong format was used recently (14-day cool-down) or none scored high enough.</p>'}</div>
      <div class="card"><div class="card-head"><h2>Formats by lifecycle</h2><span class="muted small">Press a format for its evidence and scores</span></div>
        <div class="lanes">${STAGES.map((st) => `<div class="lane"><h3>${esc(cap(st))} <span class="muted small">${fm.filter((f) => f.stage === st).length}</span></h3>
          ${sorted.filter((f) => f.stage === st).map((f) => `<button class="fmt" data-id="${esc(f.id)}"><b>${esc(f.name)}</b><span class="small muted">${esc(f.score ?? "–")}/10, ${(f.evidence || []).length} evidence, ${esc(f.confidence || "low")}</span></button>`).join("") || '<p class="muted small">none</p>'}</div>`).join("")}</div>
        <div id="tr-fmt"></div></div>
      ${used.length ? `<div class="card"><div class="card-head"><h2>Formats RXT has used</h2></div><div class="table-wrap"><table><thead><tr><th>Format</th><th>Used</th><th>Post</th></tr></thead><tbody>${used.map((o) => `<tr><td>${esc(o.format)}</td><td>${esc(fmtDate(o.used_at, false))}</td><td class="small">${esc(o.used_by || "")}</td></tr>`).join("")}</tbody></table></div></div>` : ""}
      ${(cat.sources_last_run || []).length ? `<div class="card"><div class="card-head"><h2>Web sources from the last run</h2></div><ul class="small">${cat.sources_last_run.map((x) => safeLink(x.url) ? `<li><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title || x.url)}</a></li>` : "").join("")}</ul></div>` : ""}`;
    document.querySelectorAll("#tr-body .opp-make").forEach((btn) => {
      btn.onclick = () => makeReel(opps.find((o) => o.id === btn.dataset.id));
    });
    document.querySelectorAll("#tr-body .fmt").forEach((btn) => { btn.onclick = () => {
      document.querySelectorAll("#tr-body .fmt").forEach((x) => x.classList.toggle("on", x === btn));
      const f = cat.formats[btn.dataset.id];
      const fac = { ...(f.predicted || {}), ...(f.observed || {}) };
      $("#tr-fmt").innerHTML = `<div class="fmt-detail"><h3>${esc(f.name)} <span class="badge info">${esc(f.stage)}</span> ${confBadge(f.confidence)}</h3>
        <p><b>Structure:</b> ${esc(f.structure || "–")}</p><p><b>Why it works:</b> ${esc(f.why || "–")}</p>
        ${f.hook_pattern ? `<p><b>Hook pattern:</b> ${esc(f.hook_pattern)}</p>` : ""}${f.editing ? `<p><b>Editing:</b> ${esc(f.editing)}</p>` : ""}
        <p class="small muted">First seen ${esc(fmtDate(f.first_seen, false))}, last seen ${esc(fmtDate(f.last_seen, false))}, stages: ${(f.stage_history || []).map((h) => `${esc(h.stage)} (${esc(fmtDate(h.date, false))})`).join(" → ")}</p>
        <div class="drill-grid"><div><h4>Scores</h4><div class="bars">${Object.keys(FACTOR).filter((k) => typeof fac[k] === "number").map((k) => `<div class="bar-row"><span class="lbl">${esc(FACTOR[k])}</span><div class="bar-track"><div class="bar-fill ${(cat.factors || {})[k] === "observed" ? "" : "pred"}" style="width:${fac[k] * 10}%"></div></div><span class="val">${num1(fac[k])} ${kindBadge((cat.factors || {})[k] || "predicted")}</span></div>`).join("")}</div>
          ${(f.predicted || {}).fit_note ? `<p class="small muted">${esc(f.predicted.fit_note)}</p>` : ""}</div>
          <div><h4>Evidence</h4>${evidence(f.evidence)}</div></div></div>`;
      $("#tr-fmt").scrollIntoView({ behavior: "smooth", block: "nearest" });
    }; });
  };

  // "Make this Reel" (Harish, 2026-12-14): a hand-picked Reel built on one opportunity, the same as a
  // New post Reel (made even when the week's Claude budget is spent, on the lighter model). The genre
  // starts on the first genre the idea fits; the usual pick order applies to anything left on auto.
  async function makeReel(o) {
    if (!o) return;
    let d;
    try { d = await cached("/api/slots", 15); } catch (e) { A.oops(e); return; }
    A.noteStyles(d.styles);
    const fits = (Array.isArray(o.fits_genres) ? o.fits_genres : []);
    const genres = (d.genres || []).slice().sort((p, q) => (fits.includes(q.id) - fits.includes(p.id)));
    const first = genres.find((g) => fits.includes(g.id));
    const slots = Object.entries((d.schedule || {}).slots || {});
    A.openModal(`<h2 id="modal-title">Make “${esc(o.title || o.format)}” as a Reel</h2>
      <form class="stack" id="opp-form">
        <p class="muted small">Claude makes a new Reel built on this format (its hooks, beats and direction), told inside the genre you pick. It is a normal Reel post in the slot you pick, uses about one Reel's worth of your Claude usage, and is made even if this week's budget is spent (on the lighter model). The idea then leaves this list. If the Reel can't be made, nothing is posted and the idea stays here.</p>
        <label class="field genre-field-row"><span>Genre</span><select name="genre" class="genre-select"><option value="auto"${first ? "" : " selected"}>Auto (slot plan, or take turns)</option>${genres.map((g) => `<option value="${esc(g.id)}"${first && g.id === first.id ? " selected" : ""}>${esc(g.name)}${fits.includes(g.id) ? ", fits this idea" : ""}</option>`).join("")}</select></label>
        <label class="field genre-field-row"><span>Style</span><select name="style" class="genre-select"><option value="auto">Auto (slot plan, genre's style, or default)</option>${(d.styles || []).map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select></label>
        <label class="field genre-field-row"><span>Slot</span><select name="slot" class="genre-select"><option value="next">Next open slot</option>${slots.map(([n, v]) => `<option value="${esc(n)}">${esc(cap(n))}${v.window ? ` (${esc(v.window[0])}–${esc(v.window[1])})` : ""}</option>`).join("")}</select></label>
        <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits (posts a day, gap between posts, one per slot).</span></span></label>
        <div class="row modal-acts"><button class="btn btn-ghost" type="button" data-act="no">Cancel</button><button class="btn" type="submit" id="opp-go">Make this Reel</button></div>
      </form>`, (el) => {
      el.querySelector('[data-act="no"]').onclick = () => A.closeModal();
      const f = el.querySelector("#opp-form");
      f.onsubmit = async (e) => {
        e.preventDefault();
        const btn = el.querySelector("#opp-go");
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner"></span> Starting…';
        try {
          const res = await A.api("/api/trigger", { method: "POST", body: { slot: f.slot.value, format: "reel", force: f.force.checked, genre: f.genre.value, style: f.style.value, opportunity: o.id } });
          A.closeModal();
          A.bust();
          location.hash = `#/runs?watch=calendar&since=${encodeURIComponent(res.started_at)}${res.run?.id ? "&id=" + res.run.id : ""}`;
        } catch (err) {
          A.oops(err);
          btn.disabled = false;
          btn.textContent = "Make this Reel";
        }
      };
    });
  }

  function evidence(list) {
    return `<ul class="ev">${(list || []).slice().reverse().map((e) => `<li>${kindBadge(e.kind)} <span class="muted small">${esc(fmtDate(e.date, false))}</span>
      ${e.kind === "observed" ? `@${esc(e.account || "")}: ${esc(e.metric || "")}` : esc(e.claim || "")}
      ${safeLink(e.url) ? ` <a class="small" href="${esc(e.url)}" target="_blank" rel="noopener noreferrer">${esc(e.source || "source")}</a>` : e.source ? ` <span class="small muted">${esc(e.source)}</span>` : ""}</li>`).join("")}</ul>`;
  }
})();
