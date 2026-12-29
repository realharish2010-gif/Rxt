// Intelligence pages: Analytics intelligence (replaces the old Analytics page), AI learning engine,
// Creative intelligence (Trends). Data: GET /api/intel?part=..., computed by the bot (intel/ in the repo).
// Every number shows where it comes from: measured (Instagram said so), estimated (worked out by the
// bot from measured numbers) or unavailable (Instagram does not offer it). Nothing here is made up.
(function () {
  "use strict";
  const A = window.rxtApp;
  if (!A) return;
  const { pages, $, esc, cached, num, num1, cap, fmtDate, ago, setOffset } = A;
  const engraved = A.engraved || ((x) => `<span class="eng" data-ink data-t="${esc(x)}">${esc(x)}</span>`);

  const pct = (v) => (v === null || v === undefined || Number.isNaN(v) ? "–" : `${Math.round(v * 100)}%`);
  const xx = (v) => (v === null || v === undefined ? "–" : `${(Math.round(v * 100) / 100).toFixed(2)}×`);
  const median = (a) => { const v = a.filter((x) => x !== null && x !== undefined && !Number.isNaN(x)).sort((p, q) => p - q); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };
  const safeLink = (u) => (u && /^https:\/\//.test(u) ? u : null);
  const CONF = { high: "good", medium: "info", low: "warn" };
  const confBadge = (c) => `<span class="badge ${CONF[c] || "warn"}" data-tip="${esc(c === "high" ? "15+ posts, range clear of typical" : c === "medium" ? "5+ posts pointing the same way" : "Few posts: could easily be chance")}">${esc(cap(c || "low"))} confidence</span>`;
  const kindBadge = (k) => `<span class="src src-${k}" data-tip="${esc({ measured: "Instagram reported this number", estimated: "Worked out by the bot from measured numbers", unavailable: "Instagram does not offer this", predicted: "AI judgement, not observed", observed: "Seen in real Instagram data", watched: "The bot watched this video", cover: "Only its cover and caption could be read", reported: "Stated by a published source" }[k] || k)}">${esc(k)}</span>`;
  const LEVER = { hook_type: "Hook type", structure: "Structure", cta_type: "Call to action", topic_cluster: "Topic", length_band: "Reel length",
    hook_has_number: "Number in the hook", hook_is_question: "Question hook", hook_says_you: "Hook says “you”", hook_length: "Hook length",
    objective: "Objective", style: "Visual style", slot: "Time slot", genre: "Genre", angle: "Content type", template: "Carousel template", trend_format: "Instagram format used", viral: "Viral hook", viral_element: "Kind of viral hook", viral_trend: "Viral trend" };
  const GOAL = { views: "Views vs typical", shares: "Shares per 1,000 reached", saves: "Saves per 1,000 reached", watch: "Watch-through (estimated)", hold: "Kept past 3 s", rewatch: "Views per viewer (rewatches)" };

  // a strip of figures: what it is, the number, one line under it
  const facts = (list) => `<dl class="facts" style="--n:${list.length}">${list.map(([l, x, sub]) => `<div><dt>${l}</dt><dd>${x}</dd><dd class="sub">${sub}</dd></div>`).join("")}</dl>`;
  const words = (o) => Object.entries(o || {}).map(([k, x]) => `${esc(cap(k.replace(/_/g, " ")))}: ${esc(typeof x === "object" ? JSON.stringify(x) : x)}`).join(" · ");

  function freshLine(fr, key, label) {
    const s = (fr.sources || {})[key];
    if (!s) return `${label}: not run yet`;
    return `${label} ${s.last_ok ? ago(s.last_ok) : "never worked"}${s.error ? " · last try failed" : ""}`;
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
    return `<div class="rng" style="--one:${pos(1)}"><div class="rng-head"><span></span><div class="rng-axis"><span style="left:${pos(0.5)}">0.5×</span><span style="left:${pos(1)}">typical</span><span style="left:${pos(2)}">2×</span></div><span></span></div>
      <div class="rng-list">${rows.map((r) => {
        const tip = `<b>${esc(cap(label(r)))}</b><br>${xx(r.estimate)} typical after shrinking (raw ${xx(r.raw)})<br>80% range ${xx(r.range80[0])} to ${xx(r.range80[1])}<br>${r.n} post${r.n > 1 ? "s" : ""} · ${esc(r.confidence)} confidence`;
        const dir = r.confidence !== "low" ? (r.estimate >= 1 ? "up" : "down") : "flat";
        return `<div class="rng-row" data-tip="${esc(tip)}"><span class="lbl">${esc(cap(label(r)))}</span>
          <div class="rng-track"><span class="rng-bar ${dir}" style="--gap:${(2.2 + 4.4 / Math.max(0.6, r.estimate * r.estimate)).toFixed(1)}px;left:${pos(r.range80[0])};width:calc(${pos(r.range80[1])} - ${pos(r.range80[0])})"></span>
            <span class="rng-dot ${dir}" style="left:${pos(r.estimate)}"></span></div>
          <span class="val"><b>${xx(r.estimate)}</b><span class="n">${r.n} post${r.n > 1 ? "s" : ""}</span>${confBadge(r.confidence)}</span></div>`;
      }).join("")}</div></div>`;
  }

  // ------------------------------------------------------------------ Analytics intelligence

  // The Viral Trend genre on its own, next to all other genres (intel/viral_results.py).
  function viralCard(x) {
    if (!x || !x.metrics) return "";
    const pct = ["hook_hold", "watch_through"];
    const show = (m, n) => (n == null ? "–" : pct.includes(m) ? `${Math.round(n * 100)}%` : num(Math.round(n * 10) / 10));
    const f = x.follows || {}, per = (g) => (g && g.per_1k_reach != null ? num(g.per_1k_reach) : "–");
    return `<section class="an-pair" id="ai-viral"><h2>Viral Trend genre</h2><p class="data">${num(x.reels)} made · middle value of each group</p>
      <p class="an-verdict">${esc(x.verdict)}</p>
      <table><thead><tr><th></th><th>Viral Trend</th><th>Others</th></tr></thead><tbody>
        ${x.metrics.map((r) => `<tr><td>${esc(r.label)}</td><td><b>${show(r.metric, r.viral)}</b></td><td>${show(r.metric, r.others)}</td></tr>`).join("")}
        <tr><td>New followers per 1,000 (estimated)</td><td><b>${per(f.viral)}</b></td><td>${per(f.others)}</td></tr></tbody></table>
      ${(x.made || []).length ? `<details><summary>Trends we joined (${x.made.length})</summary><ul>${x.made.map((m) => `<li>${/^https:\/\//.test(m.permalink || "") ? `<a href="${esc(m.permalink)}" target="_blank" rel="noopener">${esc(m.hook || m.trend || "Reel")}</a>` : esc(m.hook || m.trend || "Reel")} · ${esc(cap(String(m.trend || "").replace(/-/g, " ")))} · ${num(m.views)} views</li>`).join("")}</ul></details>` : ""}
      <p class="pl-fine">Instagram gives no follower count per Reel, so that line compares days with a Viral Trend Reel to days without one. The genre gets no extra turns: like every genre, it earns them with views.</p></section>`;
  }

  // Reels that open on a trend next to Reels that open on our own hook (intel/openings.py).
  function openingsCard(x) {
    if (!x || !x.metrics) return "";
    const show = (m, n) => (n == null ? "–" : m === "hook_hold" ? pct(n) : num(Math.round(n)));
    return `<section class="an-pair" id="ai-openings"><h2>Trend or our own hook</h2><p class="data">Middle value of each group</p>
      <p class="an-verdict">${esc(x.verdict)}</p>
      <table><thead><tr><th></th><th>Opens on a trend</th><th>Our own hook</th></tr></thead><tbody>
        <tr><td>Reels made</td><td>${num(x.made.trend)}</td><td>${num(x.made.original)}</td></tr>
        ${x.metrics.map((r) => `<tr><td>${esc(r.label)}</td><td>${show(r.metric, r.trend)}</td><td>${show(r.metric, r.original)}</td></tr>`).join("")}</tbody></table>
      <p class="pl-fine">Counted from 28 December 2026. Viral Trend, Who wins and Rich for a night have a fixed opening, so they are not part of this.</p></section>`;
  }

  pages.analytics = async function (v) {
    const d = await cached("/api/intel?part=analytics", 60);
    setOffset((d.schedule || {}).utc_offset);
    const a = d.analysis || {};
    const all = a.posts || [];
    const kept = pages.analytics.ui || {};   // your filters stay put while you look at other pages
    const ui = pages.analytics.ui = { kind: "reel", days: "all", genre: "", topic: "", dim: "genre", sort: "posted_at", down: true, ...kept, open: null };
    v.show(`<div class="res analytics">
      <section class="pl-head"><h1 id="ai-head"><span>Analytics intelligence</span></h1>
        <div class="pl-more"><p>Every post against this account's own typical post, what goes with better results, and a growth check. The number is the median of each post's latest reading ${kindBadge("measured")}. ${esc(freshLine(d.freshness, "instagram", "Instagram read"))}.</p>
        <a class="btn btn-ghost" href="#/reports?doc=intel-analysis">Full report</a></div>
        <div class="an-horizon" aria-hidden="true"><canvas></canvas><b class="po-mark"><i></i><span></span></b><small></small></div></section>
      ${freshWarn(d.freshness, ["instagram", "tagging"])}
      <div class="filters po-find">
        <div class="seg" id="ai-kind" role="group" aria-label="Kind of post"><button data-v="reel">Reels</button><button data-v="feed">Carousels</button></div>
        <select id="ai-days" aria-label="Date range"><option value="all">All time</option><option value="90">Last 90 days</option><option value="30">Last 30 days</option><option value="14">Last 14 days</option></select>
        <select id="ai-genre" aria-label="Genre"></select>
        <select id="ai-topic" aria-label="Topic"></select>
      </div>
      <div id="ai-body"></div>
      ${d.openings || d.viral ? `<div class="an-pairs">${openingsCard(d.openings)}${viralCard(d.viral)}</div>` : ""}
      <section class="pl-sheet" id="ai-fb"><div class="card-head"><h2>Facebook Reels</h2><p class="muted">Live from the Facebook Page. To look at only, the bot does not learn from these.</p></div><p class="muted">Loading…</p></section></div>`);
    facebookCard();
    const horizon = document.querySelector(".an-horizon");   // the account's own daily reading, already in this page's data
    if (horizon) { horizon.rxt = (a.account || []).filter((x) => x.reach !== undefined && x.reach !== null).map((x) => ({ day: x.day, reach: x.reach, followers: x.followers })); window.rxtHorizon?.(); }
    if (!all.length) {
      $("#ai-body").innerHTML = '<div class="empty"><h2>No numbers yet</h2><p>The intelligence job reads Instagram every 4 hours. The first results show up after its first run.</p></div>';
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
      document.querySelectorAll("#ai-kind button").forEach((b) => { b.classList.toggle("on", b.dataset.v === ui.kind); b.setAttribute("aria-pressed", String(b.dataset.v === ui.kind)); });
      $("#ai-genre").hidden = ui.kind !== "reel" || !genres.length;
      const rows = filtered();
      const metric = ui.kind === "reel" ? "views" : "reach";
      const vals = rows.map((p) => p.latest[metric]);
      const scores = rows.map((p) => p.score).filter((x) => x !== null && x !== undefined);
      const acct = (a.account || []).filter((x) => x.followers !== undefined);
      const lastDay = acct[acct.length - 1];
      const nonF = lastDay && lastDay.reach ? (lastDay.reach_non_follower ?? null) : null;
      const findings = a.findings || [];
      const what = ui.kind === "reel" ? "Reel" : "carousel";
      $("#ai-head").innerHTML = rows.length ? `${engraved(num(median(vals)))} <span>${metric === "views" ? "views" : "people reached"} is our middle ${what}</span>` : `<span>No ${what}s here</span>`; window.rxtTitle?.();
      $("#ai-body").innerHTML = `
        <section class="pl-sheet an-chart"><div class="card-head"><h2>Each ${ui.kind === "reel" ? "Reel" : "post"} against our typical</h2><div class="seg" id="ai-view" role="group" aria-label="Chart style" hidden><button type="button" data-v="3d">Coin stacks</button><button type="button" data-v="flat">Flat</button></div></div>
          <div id="ai-dots"></div>
          <p class="pl-fine">Each one is compared with the median of our previous 20 at the same age. Press one for its details.</p></section>
        <div class="an-strip">${facts([["Posts", rows.length, `${rows.filter((p) => p.record === "full").length} with full script on record`],
          ["Median vs typical", xx(median(scores)), `${scores.length} posts with 5+ earlier ones to compare`],
          ["Engagement rate", `${pct(median(rows.map((p) => p.derived.engagement_rate)))}<i class="an-bar" style="--v:${Number(median(rows.map((p) => p.derived.engagement_rate))) || 0}"></i>`, `median, interactions ÷ reach ${kindBadge("estimated")}`],
          ...(ui.kind === "reel" ? [["Kept past 3 s", engraved(pct(median(rows.map((p) => p.derived.hook_hold)))), `median, 1 − skip rate ${kindBadge("measured")}`],
          ["Watch-through", engraved(pct(median(rows.map((p) => p.derived.watch_through)))), `median avg watch ÷ length ${kindBadge("estimated")}`]] : []),
          ["Followers", lastDay ? num(lastDay.followers) : "–", lastDay ? `${esc(lastDay.day)}${nonF !== null ? ` · ${pct(nonF / lastDay.reach)} of reach from non-followers` : ""}` : "daily account reading starts with the first run"]])}</div>
        <section class="an-grow"><div><h2>Growth analyst</h2>
          ${findings.length ? findings.map((f) => `<div class="callout ${f.severity === "warning" ? "warn" : "info"} finding"><strong>${esc(f.title)}</strong>
            <dl><dt>What is happening</dt><dd>${esc(f.what)}</dd><dt>Likely why</dt><dd>${esc(f.why)}</dd><dt>Try</dt><dd>${esc(f.action)}</dd><dt>How we will know</dt><dd>${esc(f.measure)} · check on ${esc(f.check_on)}</dd>
            <dt>Evidence</dt><dd class="data">${words(f.evidence)}</dd></dl></div>`).join("") : '<p class="muted">No problems flagged right now.</p>'}</div>
          <div><h3>Checks run on every analysis</h3><p class="muted">Findings are correlations.</p><ul class="an-checks">
            ${(a.checks || []).map((c) => `<li><span class="badge ${{ ok: "good", flagged: "warn", unavailable: "info" }[c.status] || "info"}">${esc(cap(c.status))}</span><div><b>${esc(c.name)}</b><span>${esc(c.note)}</span></div></li>`).join("")}</ul></div></section>
        <section class="pl-sheet an-groups"><div class="card-head"><h2>What goes with better results</h2>
          <select id="ai-dim" aria-label="Group by">${Object.keys((a.groups || {})[ui.kind] || {}).map((k) => `<option value="${k}">${esc(LEVER[k] || k)}</option>`).join("")}</select></div>
          <div id="ai-groups"></div>
          <p class="pl-fine">All-time estimates: the date, genre and topic filters don't change this section. Bot-made posts only, each against our other posts. Estimates are pulled toward typical until enough posts back them, so one viral post cannot top a list on its own. Correlation, not proof: a deliberate test is what settles it.</p></section>
        <section class="an-lead"><h2>Leaders</h2><div class="leaders" id="ai-leaders"></div></section>
        <section class="an-drill" id="ai-drill" hidden></section>
        <section class="an-every"><div class="card-head"><h2>Every post</h2><button class="btn btn-ghost" id="ai-csv">Download as CSV</button></div><div class="table-wrap" id="ai-table"></div></section>
        <section class="an-avail"><h2>What Instagram gives us</h2><div class="avail">
          ${["measured", "estimated", "unavailable"].map((k) => `<div><h3>${kindBadge(k)}</h3><ul>${((a.availability || {})[k] || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("")}</div></section>`;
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
        ...(reel ? [["genre", "Genre", (p) => p.genre, (p) => esc(p.genre || "")], ["style", "Style", (p) => p.style, (p) => esc(p.style || "")]] : [["angle", "Type", (p) => p.angle, (p) => esc(p.angle || "")]]),
        [metric, cap(metric), m(metric), (p) => num(p.latest[metric]), 1], ["score", "vs typical", (p) => p.score, (p) => xx(p.score), 1], ["shares", "Shares", m("shares"), (p) => num(p.latest.shares), 1], ["saved", "Saves", m("saved"), (p) => num(p.latest.saved), 1],
        ...(reel ? [["watch_through", "Watch-through", (p) => p.derived.watch_through, (p) => pct(p.derived.watch_through), 1]] : []),
        ["age", "At", (p) => p.latest_checkpoint, (p) => `<span class="small muted">${esc(p.latest_checkpoint)}</span>`]];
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
      const metric = ui.kind === "reel" ? "views" : "reach";
      box.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Each post compared with our typical post">
        ${ticks.map((v) => `<line class="grid-line${v === 1 ? " one" : ""}" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"></line><text class="axis-text" x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${v === 1 ? "typical" : v + "×"}</text>`).join("")}
        ${pts.map((p) => { const t = `<b>${esc((p.hook || p.topic || "").slice(0, 80))}</b><br>${esc(fmtDate(p.posted_at, false))}${p.genre ? " · " + esc(p.genre) : ""}<br>${num((p.values || {})[p.compare_at] ?? p.latest[metric])} ${metric} at ${esc(p.compare_at)} · ${xx(p.score)} typical`;
          return `<circle class="pt ${p.score >= 1 ? "up" : "down"}" cx="${X(Date.parse(p.posted_at))}" cy="${Y(p.score)}" r="${W < 600 ? 4.5 : 5.5}" data-id="${esc(p.media_id)}" data-tip="${esc(t)}"></circle>`; }).join("")}
        <text class="axis-text" x="${L}" y="${H - 6}">${esc(fmtDate(pts[0].posted_at, false))}</text><text class="axis-text" x="${W - R}" y="${H - 6}" text-anchor="end">${esc(fmtDate(pts[pts.length - 1].posted_at, false))}</text></svg>`;
      box.querySelectorAll("circle.pt").forEach((c) => { c.onclick = () => drill(c.dataset.id); });
      window.rxtStacks?.(box, pts.map((p) => ({ id: p.media_id, score: p.score, day: fmtDate(p.posted_at, false) })), drill);   // the same posts as stacks of coins (look/desk.js)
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
        return `<div><h3>${esc(title)}</h3>${items.length ? `<ol>${items.map((p) => `<li><span class="data">${fmt(p)}</span><a href="#" data-id="${esc(p.media_id)}">${esc((p.hook || p.topic || "").slice(0, 60))}</a></li>`).join("")}</ol>` : '<p class="muted">Not enough data</p>'}</div>`;
      };
      $("#ai-leaders").innerHTML = list("best", "Best vs typical", (p) => xx(p.score)) + list("worst", "Weakest vs typical", (p) => xx(p.score))
        + list("most_shared", "Most shared", (p) => `${num1(p.derived.shares_per_1k_reach)} / 1k reached`) + list("most_saved", "Most saved", (p) => `${num1(p.derived.saves_per_1k_reach)} / 1k reached`)
        + (ui.kind === "reel" ? list("best_watch_through", "Watched furthest", (p) => pct(p.derived.watch_through)) + list("best_hook_hold", "Strongest first 3 s", (p) => pct(p.derived.hook_hold)) : "");
      document.querySelectorAll("#ai-leaders a[data-id]").forEach((x) => { x.onclick = (e) => { e.preventDefault(); drill(x.dataset.id); }; });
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
      box.innerHTML = `<div class="card-head"><h2>${esc((p.hook || p.topic || "Post").slice(0, 90))}</h2><div class="row"><button class="btn-quiet" id="ai-see">See the post</button>${link ? `<a class="btn-quiet" href="${esc(link)}" target="_blank" rel="noopener noreferrer">Open on Instagram</a>` : ""}<button class="btn-quiet" id="ai-close">Close</button></div></div>
        <p class="data">${esc(fmtDate(p.posted_at))} · ${esc(p.format)}${p.genre ? " · " + esc(p.genre) : ""}${p.style ? " · " + esc(p.style) : ""}${p.duration_s ? ` · ${num1(p.duration_s)} s` : ""}${p.slot ? " · " + esc(p.slot) : ""} · record ${esc(p.record)}</p>
        <div class="table-wrap"><table><thead><tr><th>Metric</th>${cps.map((x) => `<th class="num">${x}${s[x] && s[x].age_h ? `<div class="muted small">${num1(s[x].age_h)} h</div>` : ""}</th>`).join("")}</tr></thead>
          <tbody>${metrics.map((m) => `<tr><td>${esc(cap(m.replace(/^ig_/, "").replace(/_/g, " ")))}</td>${cps.map((cp) => cell(cp, m)).join("")}</tr>`).join("")}</tbody></table></div>
        <div class="drill-grid">
          <div><h3>Worked out ${kindBadge("estimated")}</h3><ul>${Object.entries(p.derived).map(([k, v]) => `<li>${esc(cap(k.replace(/_/g, " ")))}: <b>${/rate|through|hold/.test(k) ? pct(v) : num1(v)}</b></li>`).join("") || "<li class='muted'>nothing yet</li>"}</ul>
            ${p.lift && Object.keys(p.lift).length ? `<h3>Vs typical</h3><ul>${Object.entries(p.lift).map(([cp, l]) => `<li>${esc(cp)}: <b>${xx(l.x)}</b> <span class="muted small">(typical ${num(l.baseline)}, ${l.n} earlier posts)</span></li>`).join("")}</ul>` : ""}
            <h3>Tags</h3><p class="small">${["hook_type", "structure", "cta_type", "topic_cluster", "objective"].map((k) => p[k] ? `<span class="chip">${esc(LEVER[k] || k)}: ${esc(p[k])}</span>` : "").join(" ") || '<span class="muted">not tagged yet</span>'} ${c.tags_by ? kindBadge("predicted") : ""}</p></div>
          <div>${c.cta ? `<h3>Call to action</h3><p>${esc(c.cta)}</p>` : ""}
            ${c.spine ? `<h3>Story spine</h3><p class="small">${esc(c.spine)}</p>` : ""}
            ${(c.on_screen || []).length ? `<details><summary class="small">On-screen script (${c.on_screen.length} lines)</summary><ol class="small">${c.on_screen.map((l) => `<li>${esc(l)}</li>`).join("")}</ol></details>` : ""}
            ${(c.idea_scores || []).length ? `<details open><summary class="small">Idea scores before writing ${kindBadge("predicted")}</summary><ol class="small">${c.idea_scores.map((x) => `<li><b>${esc(x.total)}</b> ${esc(x.concept || "")} <span class="muted">${esc(x.reason || "")}</span></li>`).join("")}</ol></details>` : ""}
            ${c.levers ? `<p class="small muted">Test: ${esc(c.levers.test || "–")}${c.levers.opportunity ? ` · format: ${esc(c.levers.opportunity)}` : ""}</p>` : ""}</div></div>`;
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
    if (!d.enabled) { box().innerHTML = head + '<p class="muted">Needs the Page token in the dashboard settings.</p>'; return; }
    const rows = d.reels || [];
    if (!rows.length) { box().innerHTML = head + '<p class="muted">No Reels on the Facebook Page yet. They show here once the bot cross-posts one.</p>'; return; }
    const sum = (k) => rows.reduce((a, r) => a + (r.metrics[k] || 0), 0);
    const failed = rows.filter((r) => r.error).length;
    box().innerHTML = head + `
      ${facts([["Reels", rows.length, "most recent 25"], ["Plays", num(sum("plays")), "total"], ["Reached", num(sum("reach")), "total"], ["Reactions", num(sum("reactions")), `${num(sum("comments"))} comments · ${num(sum("shares"))} shares`]])}
      ${failed ? `<div class="callout warn">Facebook didn't give numbers for ${failed} Reel${failed > 1 ? "s" : ""}: ${esc((d.errors || [])[0] || "")}. The Page token may need the <code>read_insights</code> permission.</div>` : ""}
      <div class="table-wrap"><table><thead><tr><th>Posted</th><th>Reel</th><th class="num">Plays</th><th class="num">Reached</th><th class="num">Avg watch</th><th class="num">Reactions</th><th class="num">Comments</th><th class="num">Shares</th></tr></thead><tbody>
        ${rows.map((r) => { const m = r.metrics, link = safeLink(r.link);
          return `<tr><td>${esc(r.posted_at ? fmtDate(r.posted_at, false) : "")}</td><td>${link ? `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer">${esc(r.topic.slice(0, 70))}</a>` : esc(r.topic.slice(0, 70))}</td>
            ${r.error ? '<td colspan="6" class="small muted">no numbers</td>' : `<td class="num">${num(m.plays)}</td><td class="num">${num(m.reach)}</td><td class="num">${m.avg_watch_ms ? num1(m.avg_watch_ms / 1000) + " s" : "–"}</td><td class="num">${num(m.reactions)}</td><td class="num">${num(m.comments)}</td><td class="num">${num(m.shares)}</td>`}</tr>`; }).join("")}
      </tbody></table></div>
      <p class="pl-fine">Updated ${esc(ago(d.fetched_at))}.</p>`;
  }

  // ------------------------------------------------------------------ AI learning engine

  // camera and effects (intel/camera.py): what the bot tried, how it did, never the art or the quality
  const CAM = { cam_opener: ["How the camera arrives", "hold"], cam_first_size: ["First framing", "hold"], cam_first_cut: ["First cut", "hold"],
    cam_pace: ["Cutting pace", "watch"], cam_move: ["Main camera move", "watch"], cam_angle: ["Camera angles", "watch"], cam_cuts: ["Kind of cuts", "watch"],
    cam_hits: ["Light hits and kicks", "watch"], cam_hook: ["Opening explosion", "hold"] };
  function cameraCard(c) {
    const reels = Object.keys(c.reels || {}).length, tried = c.tried || {}, b = c.beliefs || {};
    if (!reels) return "";
    const cell = (goal, dim, o) => { const e = ((b[goal] || {})[dim] || {})[o]; return e ? `${xx(e.estimate)}${e.confidence === "low" ? '<span class="muted small"> early</span>' : ` ${confBadge(e.confidence)}`}` : '<span class="muted">–</span>'; };
    const rows = Object.entries(CAM).flatMap(([dim, [label, goal]]) => Object.entries(tried[dim] || {}).sort((p, q) => q[1] - p[1])
      .map(([o, n], i) => `<tr><td>${i ? "" : `<b>${esc(label)}</b>`}</td><td>${esc(cap(o))}</td><td class="num">${num(n)}</td><td class="num">${cell(goal, dim, o)}</td><td class="num">${cell("views", dim, o)}</td></tr>`));
    const calls = c.calls || [];
    return `<section class="ln-cam" id="ln-cam"><div class="card-head"><h2>Camera and effects</h2><p class="muted">${reels} Reels on record, ${num(c.measured || 0)} with results</p></div>
      <p class="ln-lead">The bot chooses the camera and effects of every Reel and tries one new choice each time. The art style and the picture quality are locked.
        ${calls.length ? `Acting on: ${calls.map((x) => `<b>${esc((CAM[x.lever] || [x.lever])[0])}: ${esc(x.option)}</b> (${esc(x.call)}, ${xx(x.estimate)})`).join(", ")}.` : "No choice is proven yet, so it varies them on purpose."}</p>
      <div class="table-wrap"><table><thead><tr><th>Choice</th><th>Tried</th><th class="num">Reels</th><th class="num">Kept or watched</th><th class="num">Views</th></tr></thead><tbody>${rows.join("")}</tbody></table></div>
      <p class="pl-fine">1.0× is our typical Reel. The opening choices are judged on viewers kept past 3 seconds, the others on how much of the Reel is watched. Early means too few Reels to trust.</p></section>`;
  }

  pages.learning = async function (v) {
    const d = await cached("/api/intel?part=learning", 60);
    const s = d.strategy || {};
    const b = (d.beliefs || {}).beliefs || {};
    const goals = Object.keys(GOAL).filter((g) => b[g]);
    const ui = { goal: goals.includes("views") ? "views" : goals[0], scope: "account", lever: "hook_type" };
    v.show(`<div class="res learning">
      <section class="pl-head room"><h1>${s.version ? `${engraved(num(s.reels_used))} <span>${s.reels_used === 1 ? "Reel has" : "Reels have"} taught the bot</span>` : "<span>AI learning engine</span>"}</h1>
        <div class="pl-more"><p>What the bot has learned from its own Reels, what it changed, and what it is testing next. It steers how every Reel is told, in every genre; it never picks the genre or style for you. ${esc(freshLine(d.freshness, "learning", "Updated"))}.</p></div></section>
      ${freshWarn(d.freshness, ["learning"])}
      <div id="ln-body"></div></div>`);
    if (!s.version) {
      $("#ln-body").innerHTML = '<div class="empty"><h2>Nothing learned yet</h2><p>The learning engine runs after each analysis (every 4 hours).</p></div>';
      return;
    }
    const lv = s.levers || {};
    const calls = (k) => Object.entries(lv).flatMap(([dim, c]) => (c[k] || []).map((x) => ({ dim, ...x })));
    const lean = calls("lean in"), ease = calls("ease off");
    const changes = d.decisions.filter((x) => x.type === "change");
    $("#ln-body").innerHTML = `
      <div class="ln-calls room">
        <div class="ln-scales" aria-hidden="true"><canvas></canvas><small>One coin for every Reel behind a pattern</small></div>
        <section class="ln-lean"><h2>Leaning in</h2>${lean.length ? `<ul class="calls">${lean.map((x) => `<li>${engraved(xx(x.estimate))}<b>${esc(LEVER[x.dim] || x.dim)}: ${esc(x.option)}</b><span>${esc(GOAL[x.goal])} · ${x.n} Reels</span>${confBadge(x.confidence)}</li>`).join("")}</ul>` : '<p>Nothing yet. No pattern has reached medium confidence, so the bot keeps testing instead of guessing.</p>'}</section>
        <section class="ln-ease"><h2>Easing off</h2>${ease.length ? `<ul class="calls">${ease.map((x) => `<li>${engraved(xx(x.estimate))}<b>${esc(LEVER[x.dim] || x.dim)}: ${esc(x.option)}</b><span>${esc(GOAL[x.goal])} · ${x.n} Reels</span>${confBadge(x.confidence)}</li>`).join("")}</ul>` : '<p class="muted">Nothing yet.</p>'}</section>
        <section class="ln-next on-paper"><h2>Testing next</h2><ol class="calls ln-tests">${(s.tests || []).map((t) => `<li><b>${esc(LEVER[t.lever] || t.lever)}: ${esc(t.option)}</b><span>${t.reels_so_far} Reel${t.reels_so_far === 1 ? "" : "s"} so far</span></li>`).join("") || '<li class="muted">Nothing queued</li>'}</ol></section>
      </div>
      ${facts([["Reels learned from", num(s.reels_used), "bot-made, with numbers"], ["Patterns acted on", lean.length + ease.length, "medium or high confidence only"], ["Tests queued", (s.tests || []).length, "one per Reel, in turn"], ["Decisions logged", changes.length, `strategy ${esc(s.version)}`]])}
      ${cameraCard(d.camera || {})}
      <section class="pl-sheet ln-bel"><div class="card-head"><h2>Beliefs</h2><div class="row">
          <select id="ln-scope" aria-label="Scope"></select><select id="ln-lever" aria-label="Lever"></select></div></div>
          <div class="tabs" id="ln-goal" role="group" aria-label="Judged by">${Object.keys(GOAL).filter((g) => b[g]).map((g) => `<button data-v="${g}">${esc(GOAL[g])}</button>`).join("")}</div>
        <div id="ln-beliefs"></div>
        <p class="pl-fine">A genre's estimate starts from the account-wide one and only moves with that genre's own Reels. Every genre is treated the same way.</p></section>
      <section class="ln-genres"><h2>Per genre</h2><div class="genre-grid">${Object.entries(s.genres || {}).sort().map(([g, x]) => `<div class="genre-card"><canvas class="seal" data-seal="${esc(g)}" aria-hidden="true"></canvas><div><b>${esc(cap(g.replace(/-/g, " ")))}</b><span class="data">${x.reels} Reel${x.reels === 1 ? "" : "s"}</span>
        ${x.levers.length ? `<ul>${x.levers.map((c) => `<li>${esc(cap(c.call))}: ${esc(LEVER[c.lever] || c.lever)}, ${esc(c.option)} ${confBadge(c.confidence)}</li>`).join("")}</ul>` : '<p>No clear pattern yet: follows account-wide learning.</p>'}</div></div>`).join("")}</div></section>
      <section class="pl-sheet ln-hist"><div class="card-head"><h2>Decision history</h2><p class="muted">Every strategy change, with evidence and a check-back 14 days later</p></div>
        ${d.decisions.length ? `<ul class="ledger">${d.decisions.map((x, i) => x.type === "change"
          ? `<li><i>${String(d.decisions.length - i).padStart(4, "0")}</i><span class="when">${esc(fmtDate(x.at, false))}</span><div><b>${esc(LEVER[x.lever] || x.lever)}: ${esc(x.option)}</b> <span>${esc(cap(x.from))} → ${esc(cap(x.to))}</span><p class="data">${esc(cap(x.goal))} ${xx(x.estimate)} (80% ${xx(x.range80[0])}–${xx(x.range80[1])}), ${x.n} Reels, ${esc(x.confidence)} · ${esc(x.basis)} · check on ${esc(x.check_on)}</p></div></li>`
          : `<li><i>${String(d.decisions.length - i).padStart(4, "0")}</i><span class="when">${esc(fmtDate(x.at, false))}</span><div>Check-back: <b>${esc(LEVER[x.lever] || x.lever)}: ${esc(x.option)}</b> <span class="badge ${x.result === "held" ? "good" : "warn"}">${esc(cap(x.result))}</span><p class="data">${Array.isArray(x.posts_since) ? x.posts_since.length : x.posts_since} Reels since, ${xx(x.vs_typical ?? x.views_vs_typical)} typical ${esc(x.goal || "views")}</p></div></li>`).join("")}</ul>` : '<p class="muted">No changes yet. The first one is logged when a pattern reaches medium confidence.</p>'}</section>
      <section class="ln-rep"><div class="card-head"><h2>Learning reports</h2>${d.reports.length ? `<select id="ln-rep" aria-label="Report">${d.reports.map((r) => `<option value="${esc(r)}">${esc(r.replace(/^learning-|\.md$/g, ""))}</option>`).join("")}</select>` : ""}</div><div class="md" id="ln-doc">${d.reports.length ? "" : '<p class="muted">The first weekly report is written on Monday.</p>'}</div></section>`;
    const scales = document.querySelector(".ln-scales");
    if (scales) { scales.rxt = [lean.map((x) => x.n || 0), ease.map((x) => x.n || 0)]; window.rxtScales?.(); }
    const scopes = () => [["account", "Account-wide"], ...Object.keys((b[ui.goal] || {}).genres || {}).sort().map((g) => [g, cap(g.replace(/-/g, " "))])];
    const levers = () => Object.keys(ui.scope === "account" ? ((b[ui.goal] || {}).account || {}) : (((b[ui.goal] || {}).genres || {})[ui.scope] || {}));
    const drawB = () => {
      document.querySelectorAll("#ln-goal button").forEach((x) => { x.classList.toggle("on", x.dataset.v === ui.goal); x.setAttribute("aria-pressed", String(x.dataset.v === ui.goal)); });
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
        box.innerHTML = '<div class="empty"><span class="spinner"></span></div>';
        let html;
        try { html = window.renderMarkdown((await cached(`/api/doc?name=${encodeURIComponent("intel/" + r)}`, 60)).text); } catch (e) { html = `<p class="error">${esc(e.message)}</p>`; }
        if (want === r && box.isConnected) box.innerHTML = html;  // only the report still picked
      };
      $("#ln-rep").onchange = () => show($("#ln-rep").value);
      show(d.reports[0]);
    }
  };

  // ------------------------------------------------------------------ creative pattern engine (Trends page)

  const CATS = { attention: "Attention", storytelling: "Storytelling", editing: "Editing", visual: "Visual", psychology: "Psychology", format: "Format" };
  const CAT_ABOUT = { attention: "what makes people stop scrolling", storytelling: "curiosity, suspense and endings", editing: "cuts, pace and camera movement",
    visual: "light, look, animation and places", psychology: "why people feel it and pass it on", format: "new ways to present ordinary ideas" };
  const STAGE = { emerging: ["info", "New: showing up in hits now, hardly before"], accelerating: ["good", "A clearly bigger share of hits than a few weeks ago"],
    mainstream: ["info", "Steady, in many niches"], watching: ["", "Too few videos to say yet"], saturated: ["warn", "Common in ordinary videos too, so it no longer helps"],
    declining: ["bad", "A much smaller share of hits than before"] };
  const stageBadge = (x) => `<span class="badge ${(STAGE[x] || [""])[0]}" data-tip="${esc((STAGE[x] || ["", x])[1])}">${esc(cap(x || "watching"))}</span>`;
  const patConf = (c) => `<span class="badge ${CONF[c] || "warn"}" data-tip="${esc(c === "high" ? "8+ hits from 5+ accounts in 4+ niches, and clearly rarer in ordinary videos" : c === "medium" ? "4+ hits from 3+ accounts in 3+ niches" : "Seen too rarely, or in too few niches")}">${esc(cap(c || "low"))} confidence</span>`;
  const MEASURES = [["shot_s", "Average shot", " s"], ["first_cut", "First cut at", " s"], ["opening_motion", "Movement in the first 2 seconds", ""], ["motion", "Movement overall", ""], ["camera_moving", "Time the camera is moving", "%"],
    ["duration", "Length", " s"], ["brightness", "Brightness", "%"], ["colour", "Colour strength", "%"]];

  function measuredCard(m) {
    const rows = MEASURES.filter(([k]) => m[k] && typeof m[k].hit === "number" && typeof m[k].ordinary === "number");
    if (!rows.length) return "";
    const v = (x, u) => (typeof x === "number" ? `${num1(x)}${u}` : "–");
    const at = (x, k) => { const top = Math.max(m[k].hit, m[k].ordinary, typeof m[k].ours === "number" ? m[k].ours : 0) || 1; return typeof x === "number" ? `${Math.round((x / top) * 100)}%` : null; };
    return `<section class="pl-sheet tr-meas"><div class="card-head"><h2>What hits do differently</h2><p class="muted">Hits, ordinary videos and our own Reels, measured from the picture itself (middle value of each)</p></div>
      <div class="table-wrap"><table><thead><tr><th>Measured</th><th class="tr-line"><span class="keys"><i class="hit"></i>Hits <i class="ord"></i>Ordinary <i class="our"></i>Ours</span></th><th class="num">Hits</th><th class="num">Ordinary</th><th class="num">Ours</th></tr></thead>
      <tbody>${rows.map(([k, l, u]) => `<tr><td>${esc(l)}</td><td class="tr-line"><div aria-hidden="true"><i class="ord" style="width:${at(m[k].ordinary, k)}"></i><i class="hit" style="width:${at(m[k].hit, k)}"></i>${at(m[k].ours, k) ? `<i class="our" style="left:${at(m[k].ours, k)}"></i>` : ""}</div></td><td class="num"><b>${v(m[k].hit, u)}</b></td><td class="num">${v(m[k].ordinary, u)}</td><td class="num">${v(m[k].ours, u)}</td></tr>`).join("")}</tbody></table></div></section>`;
  }

  function ideasCard(opps) {
    return `<section class="tr-ideas"><div class="card-head"><h2>Reel ideas</h2><p class="muted">Written by AI from the patterns above; predictions until tested on RXT</p></div>
        ${opps.length ? opps.map((o) => `<article class="opp idea">
          <div class="idea-stub"><span>${engraved(o.score ?? "–")}</span><small>out of 10</small><span class="badge info">${esc(cap(o.stage || ""))}</span>${o.local ? '<span class="badge brand">Tamil Nadu</span>' : ""}${patConf(o.confidence)}</div>
          <div class="idea-main"><h3>${esc(o.title || o.format)}</h3><p class="data">${esc([o.format, o.why].filter(Boolean).join(" · "))}</p>
          <p>${esc(o.adaptation || "")}</p>
          <details><summary>Script, direction, caption</summary><ol>${(Array.isArray(o.script) ? o.script : o.script ? [String(o.script)] : []).map((l) => `<li>${esc(l)}</li>`).join("")}</ol>
            <p><b>Visual and editing:</b> ${esc(o.direction || "")}</p><p><b>Caption:</b> ${esc(o.caption || "")}</p><p><b>CTA:</b> ${esc(o.cta || "")}</p></details>
          <details><summary>Evidence (${(o.evidence || []).length})</summary>${evidence(o.evidence)}</details></div>
          <div class="idea-hooks"><h4>Three hooks</h4><ol>${(Array.isArray(o.hooks) ? o.hooks : []).map((h) => `<li>${esc(h)}</li>`).join("")}</ol>
          <p class="data">Fits ${(Array.isArray(o.fits_genres) ? o.fits_genres : []).map((g) => esc(cap(g.replace(/-/g, " ")))).join(", ") || "any genre"}${o.window ? ` · window: ${esc(o.window)}` : ""}</p>
          ${A.canPost && A.canPost() ? `<button class="btn opp-make" type="button" data-id="${esc(o.id)}">Make this Reel</button>` : ""}</div></article>`).join("") : '<p class="muted">No open ideas right now. New ones are written every 3 days.</p>'}</section>`;
  }

  // Viral trends found across the internet (intel/discover.py): the recognisable part, word for word
  function viralCard(live) {
    const list = Object.values((live || {}).trends || {}).filter((x) => x && x.status === "live").sort((p, q) => (q.score || 0) - (p.score || 0));
    if (!list.length) return "";
    const one = (x) => `<article class="opp viral"><div class="tags"><span class="badge brand">${esc(x.score ?? "–")}/10</span>${stageBadge(x.stage)}<span class="data">${esc([(x.platforms || []).join(", "), (x.origin || {}).country].filter(Boolean).join(" · "))}</span></div>
          ${x.hook ? `<p class="viral-hook">“${esc(x.hook)}”</p>` : ""}<h3>${esc(x.name)}</h3>${x.english ? `<p>In English: ${esc(x.english)}</p>` : ""}
          <p>${esc(x.mechanism || x.why || "")}</p>
          ${(x.adaptations || []).length ? `<details><summary>How RXT could use it (${x.adaptations.length})</summary><ul>${x.adaptations.map((a) => `<li><b>${esc(a.line || "")}</b> <span class="muted">${esc(cap(String(a.genre || "").replace(/-/g, " ")))}${a.unexpected ? ", unexpected mix" : ""}</span><br>${esc(a.story || "")}</li>`).join("")}</ul></details>` : ""}
          <details><summary>Evidence (${(x.evidence || []).length})</summary>${evidence((x.evidence || []).map((e) => ({ kind: "reported", date: e.date, claim: e.claim, source: e.title, url: e.url })))}</details></article>`;
    return `<section class="tr-viral room"><div class="card-head"><h2>Viral right now</h2><p>Hooks and memes from across the internet, checked ${esc(live.updated ? ago(live.updated) : "")}</p></div>
      <div class="opp-grid">${list.slice(0, 6).map(one).join("")}</div>
      ${list.length > 6 ? `<details class="tr-more"><summary>Show ${list.length - 6} more</summary><div class="opp-grid">${list.slice(6).map(one).join("")}</div></details>` : ""}</section>`;
  }

  function patternDetail(p, all, mine) {
    const name = (id) => (all.find((x) => x.id === id) || {}).name;
    const often = Object.entries(p.often_with || {}).filter(([id]) => name(id)).slice(0, 5);
    return `<div class="fmt-detail"><h3>${esc(p.name)} ${stageBadge(p.stage)} ${patConf(p.confidence)}</h3>
      <p>${esc(p.mechanic)}</p><p><b>Why it works:</b> ${esc(p.why)}</p><p><b>In an RXT Reel:</b> ${esc(p.how_to)}</p>
      <div class="drill-grid"><div><h4>Counted</h4><ul>
          <li>In ${num1(p.hits)} hits and ${num1(p.ordinary)} ordinary videos</li>
          <li>${p.lift ? `${xx(p.lift)} as common in hits as in ordinary videos` : "Too few videos to compare yet"}</li>
          <li>${p.accounts} account${p.accounts === 1 ? "" : "s"}: ${(p.niches || []).map(esc).join(", ") || "web articles only"}</li>
          <li>Seen from ${esc(fmtDate(p.first_seen, false))} to ${esc(fmtDate(p.last_seen, false))}</li>
          <li>${(p.stage_history || []).map((h) => `${esc(h.stage)} (${esc(fmtDate(h.date, false))})`).join(" → ")}</li></ul>
          ${often.length ? `<h4>Often seen with</h4><p>${often.map(([id, n]) => `<span class="chip">${esc(name(id))} · ${n}</span>`).join(" ")}</p>` : ""}
          <h4>On our Reels</h4><p>${p.ours ? `Seen in ${p.ours} of our Reels.` : "Not seen in any of our Reels yet."} ${mine ? `${xx(mine.estimate)} typical views from ${mine.reels} Reel${mine.reels === 1 ? "" : "s"}, ${esc(mine.confidence)} confidence${mine.verdict ? `: ${esc(mine.verdict)}` : ""}.` : ""}</p></div>
        <div><h4>Evidence</h4>${evidence(p.evidence)}</div></div></div>`;
  }

  pages.trends = async function (v) {
    const d = await cached("/api/intel?part=trends", 60);
    const db = d.patterns || {}, pats = db.patterns || [], results = d.results || {}, t = db.totals || {}, pan = db.panel || {};
    const opps = (d.opportunities || []).filter((o) => o.status === "new").sort((p, q) => (q.score || 0) - (p.score || 0));
    const used = (d.opportunities || []).filter((o) => o.status === "used");
    const ui = pages.trends.ui = { cat: "all", stage: "all", more: false, ...(pages.trends.ui || {}), open: null };
    v.show(`<div class="res trends">
      <section class="pl-head tr-range${pats.some((p) => p.lift) ? " has-hills" : ""}"><h1>${pats.length ? `${engraved(pats.length)} <span>patterns that hits use more</span>` : "<span>Creative intelligence</span>"}</h1>
        <div class="pl-more"><p>How successful short videos work, whatever they are about. The bot watches hits and ordinary videos from the same accounts across unrelated niches, and keeps the techniques that hits use more. ${db.round_at ? `Last round ${esc(ago(db.round_at))}` : "No round yet"}.</p>
        ${(db.errors || []).length ? `<details class="muted"><summary>${db.errors.length} note${db.errors.length === 1 ? "" : "s"} from the last round</summary><ul>${db.errors.map((e) => `<li>${esc(e)}</li>`).join("")}</ul></details>` : ""}</div>
        ${pats.some((p) => p.lift) ? `<div class="tr-hills" aria-hidden="true"><canvas></canvas><i class="tr-peaks"></i><b class="po-mark"><i></i><span></span></b><small>A hill for each pattern: the higher, the more hits use it</small></div>` : ""}</section>
      ${freshWarn(d.freshness, ["trends", "opportunities"])}
      <div id="tr-body"></div></div>`);
    if (!pats.length) {
      $("#tr-body").innerHTML = `<div class="empty"><h2>No patterns yet</h2><p>The first round runs with the next intelligence job, then once a day.</p></div>${viralCard(d.live)}${opps.length ? ideasCard(opps) : ""}`;
    } else {
      $("#tr-body").innerHTML = `
      <section class="pl-sheet tr-pats"><div class="tr-bar"><h2>Creative patterns</h2><select id="tr-stage" aria-label="Stage"><option value="all">Every stage</option>${Object.keys(STAGE).map((x) => `<option value="${x}">${cap(x)} (${pats.filter((p) => p.stage === x).length})</option>`).join("")}</select></div>
        <div class="tabs" id="tr-cats" role="group" aria-label="Kind of pattern">${[["all", "All"], ...Object.entries(CATS)].map(([k, l]) => `<button type="button" data-v="${k}">${l}</button>`).join("")}</div>
        <div id="tr-list"></div></section>
      ${facts([["Rising", pats.filter((p) => p.stage === "emerging" || p.stage === "accelerating").length, "emerging or accelerating"], ["Videos studied", num((t.hits || 0) + (t.ordinary || 0)), `${num(t.hits)} hits, ${num(t.ordinary)} ordinary`], ["Niches covered", Object.keys(db.coverage || {}).length, `${num(pan.accounts)} accounts, read in turns`], ["Our Reels studied", num(t.ours), "the same way as the others"]])}
      ${viralCard(d.live)}
      ${ideasCard(opps)}
      <div class="tr-two">${measuredCard(db.measured || {})}
      <section class="tr-src"><div class="card-head"><h2>Where the evidence comes from</h2><p class="muted">Videos studied per niche</p></div>
        <ul class="tr-niches">${Object.entries(db.coverage || {}).sort((p, q) => q[1] - p[1]).map(([k, n], i, l) => `<li><span>${esc(cap(k))}</span><i style="width:${Math.max(4, Math.round((n / l[0][1]) * 100))}%"></i><b>${num(n)}</b></li>`).join("")}</ul>
        <p class="pl-fine">Instagram gives the video file for some accounts only. For the others the bot sees the cover and caption, and those count as half. Accounts need at least 1 million followers, except the ones you chose. Every 3 weeks new trend starters come in and the least useful accounts leave.</p></section></div>
      ${used.length ? `<section class="tr-used"><h2>Ideas RXT has used</h2><div class="table-wrap"><table><thead><tr><th>Idea</th><th>Used</th><th>Post</th></tr></thead><tbody>${used.map((o) => `<tr><td>${esc(o.format)}</td><td>${esc(fmtDate(o.used_at, false))}</td><td>${esc(o.used_by || "")}</td></tr>`).join("")}</tbody></table></div></section>` : ""}`;
      const small = window.matchMedia("(max-width: 700px)").matches, SHOWN = small ? 6 : 12;
      const draw = () => {
        document.querySelectorAll("#tr-cats button").forEach((x) => { x.classList.toggle("on", x.dataset.v === ui.cat); x.setAttribute("aria-pressed", String(x.dataset.v === ui.cat)); });
        const rows = pats.filter((p) => (ui.cat === "all" || p.category === ui.cat) && (ui.stage === "all" || p.stage === ui.stage));
        const shown = ui.more ? rows : rows.slice(0, SHOWN);
        $("#tr-list").innerHTML = `${ui.cat !== "all" ? `<p class="tr-about">${esc(cap(CAT_ABOUT[ui.cat]))}.</p>` : ""}
          ${shown.length ? `<div class="pat-grid">${shown.map((p) => `<button type="button" class="fmt" data-id="${esc(p.id)}" aria-expanded="${ui.open === p.id}"><span class="fmt-lift">${p.lift ? `${engraved(`${num1(p.lift)}×`)}<small>as common in hits</small><i class="fmt-two" aria-hidden="true" style="--h:${Math.min(1, p.lift).toFixed(3)};--o:${Math.min(1, 1 / p.lift).toFixed(3)}"></i>` : `${engraved(num1(p.hits))}<small>hit${p.hits === 1 ? "" : "s"} so far</small>`}</span><span class="fmt-say"><span class="tags">${stageBadge(p.stage)}<span class="data">${esc(CATS[p.category] || p.category)}${p.local ? " · Tamil Nadu" : ""}</span></span>
            <b>${esc(p.name)}</b><span>${esc(p.mechanic)}</span>
            <span class="data">${(p.niches || []).length} niche${(p.niches || []).length === 1 ? "" : "s"} · ${esc(p.confidence)} confidence</span></span></button>`).join("")}</div>` : '<p class="muted">Nothing here yet.</p>'}
          ${rows.length > SHOWN ? `<div class="tr-all"><button type="button" class="btn btn-ghost" id="tr-more">${ui.more ? "Show fewer" : `Show all ${rows.length}`}</button></div>` : ""}
          <div id="tr-fmt"></div>`;
        const hills = $(".tr-hills"), at = (id) => [...document.querySelectorAll("#tr-list .fmt")].find((x) => x.dataset.id === id);
        if (hills) { hills.rxt = [pats.filter((p) => p.lift).map((p) => ({ key: p.id, n: p.name, v: p.lift, t: `${num1(p.lift)}×`, on: rows.includes(p) })), (id) => { if (!at(id)) { ui.more = true; draw(); } if (at(id) && ui.open !== id) at(id).click(); }]; window.rxtRange?.(); }
        if ($("#tr-more")) $("#tr-more").onclick = () => { ui.more = !ui.more; draw(); };
        document.querySelectorAll("#tr-list .fmt").forEach((btn) => { btn.onclick = () => {
          ui.open = ui.open === btn.dataset.id ? null : btn.dataset.id;
          document.querySelectorAll("#tr-list .fmt").forEach((x) => { x.classList.toggle("on", x.dataset.id === ui.open); x.setAttribute("aria-expanded", String(x.dataset.id === ui.open)); });
          const p = pats.find((x) => x.id === ui.open);
          $("#tr-fmt").innerHTML = p ? patternDetail(p, pats, results[p.id]) : "";
          if (p) $("#tr-fmt").scrollIntoView({ behavior: "smooth", block: small ? "start" : "nearest" });
        }; });
      };
      document.querySelectorAll("#tr-cats button").forEach((x) => { x.onclick = () => { ui.cat = x.dataset.v; ui.more = false; ui.open = null; draw(); }; });
      $("#tr-stage").value = ui.stage;
      $("#tr-stage").onchange = () => { ui.stage = $("#tr-stage").value; ui.more = false; ui.open = null; draw(); };
      draw();
    }
    document.querySelectorAll("#tr-body .opp-make").forEach((btn) => {
      btn.onclick = () => makeReel(opps.find((o) => o.id === btn.dataset.id));
    });
  };

  // "Make this Reel" (Harish, 2026-12-14): a hand-picked Reel built on one opportunity, the same as a
  // New post Reel (made even when the week's Claude budget is spent, on the lighter model). The genre
  // starts on the first genre the idea fits; the usual pick order applies to anything left on auto.
  async function makeReel(o) {
    if (!o) return;
    let d;
    try { d = await cached("/api/slots", 15); } catch (e) { A.toast(e.message, 6000); return; }
    A.noteStyles(d.styles);
    const fits = (Array.isArray(o.fits_genres) ? o.fits_genres : []);
    const genres = (d.genres || []).slice().sort((p, q) => (fits.includes(q.id) - fits.includes(p.id)));
    const first = genres.find((g) => fits.includes(g.id));
    const slots = Object.entries((d.schedule || {}).slots || {});
    A.openModal(`<h2 id="modal-title">Make “${esc(o.title || o.format)}” as a Reel</h2>
      <form class="stack" id="opp-form" style="gap:12px">
        <p class="muted small">Claude makes a new Reel built on this idea (its hooks, beats and direction), told inside the genre you pick. It is a normal Reel post in the slot you pick, uses about one Reel's worth of your Claude usage, and is made even if this week's budget is spent (on the lighter model). The idea then leaves this list. If the Reel can't be made, nothing is posted and the idea stays here.</p>
        <label class="field"><span class="small">Genre</span><select name="genre"><option value="auto"${first ? "" : " selected"}>Auto (slot plan, or take turns)</option>${genres.map((g) => `<option value="${esc(g.id)}"${first && g.id === first.id ? " selected" : ""}>${esc(g.name)}${fits.includes(g.id) ? " · fits this idea" : ""}</option>`).join("")}</select></label>
        <label class="field"><span class="small">Style</span><select name="style"><option value="auto">Auto (slot plan, genre's style, or default)</option>${(d.styles || []).map((g) => `<option value="${esc(g.id)}">${esc(g.name)}</option>`).join("")}</select></label>
        <label class="field"><span class="small">Slot</span><select name="slot"><option value="next">Next open slot</option>${slots.map(([n, v]) => `<option value="${esc(n)}">${esc(cap(n))}${v.window ? ` (${esc(v.window[0])}–${esc(v.window[1])})` : ""}</option>`).join("")}</select></label>
        <label class="check"><input type="checkbox" name="force"><span><b>Post anyway</b><br><span class="muted small">Skip the bot's daily limits (posts a day, gap between posts, one per slot).</span></span></label>
        <div class="row" style="justify-content:flex-end;gap:8px"><button class="btn btn-ghost" type="button" data-act="no">Cancel</button><button class="btn" type="submit" id="opp-go">Make this Reel</button></div>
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
          A.toast(err.message, 7000);
          btn.disabled = false;
          btn.textContent = "Make this Reel";
        }
      };
    });
  }

  function evidence(list) {
    return `<ul class="ev">${(list || []).slice().sort((p, q) => String(q.date).localeCompare(String(p.date))).map((e) => `<li>${kindBadge(e.kind)} <span class="muted small">${esc(fmtDate(e.date, false))}</span>
      ${e.account ? `@${esc(e.account)}: ${esc(e.metric || (e.rel ? `${num1(e.rel)}× its usual views${e.views ? ` (${num(e.views)})` : ""}` : ""))}${e.note ? `<br><span class="muted">${esc(e.note)}</span>` : ""}` : esc(e.claim || "")}
      ${safeLink(e.url) ? ` <a class="small" href="${esc(e.url)}" target="_blank" rel="noopener noreferrer">${esc(e.source || "source")}</a>` : e.source ? ` <span class="small muted">${esc(e.source)}</span>` : ""}</li>`).join("")}</ul>`;
  }
})();
