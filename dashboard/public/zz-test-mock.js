// Preview only (never shipped with the site): answers the dashboard's /api calls with made-up sample data,
// so every signed-in page can be seen without a sign-in, GitHub or Instagram. Nothing is saved anywhere.
(function () {
  try { window.localStorage.getItem("x"); } catch (e) {
    var mem = {}; try { Object.defineProperty(window, "localStorage", { configurable: true, value: { getItem: function (k) { return k in mem ? mem[k] : null; }, setItem: function (k, v) { mem[k] = String(v); }, removeItem: function (k) { delete mem[k]; } } }); } catch (e2) {}
  }
})();
(function () {
  "use strict";
  var DAY = 864e5;
  var now = Date.now();
  var off = 330 * 60e3;   // IST
  var ist = function (t) { return new Date(t + off).toISOString().slice(0, 10); };
  var iso = function (t) { return new Date(t).toISOString().replace(/\.\d+Z$/, "Z"); };
  var today = ist(now);
  var dayAgo = function (n) { return ist(now - n * DAY); };

  var schedule = {
    utc_offset: "+05:30", max_per_day: 3, min_gap_minutes: 150, max_same_type_per_day: 2, max_promotional_per_day: 1,
    slots: { morning: { window: ["07:00", "10:00"], times: ["08:30"] }, midday: { window: ["12:00", "14:30"], times: ["13:00"] }, evening: { window: ["18:30", "21:30"], times: ["20:00"] } },
  };
  var reels = { enabled: true, per_day: 1, slots: ["evening"], style: "claude3d", seconds: [20], language: "English" };
  var slotPlan = { from: {} };
  slotPlan.from[dayAgo(10)] = { morning: { format: "carousel", type: "auto" }, midday: { format: "auto", type: "educational" }, evening: { format: "reel", type: "auto", genre: "plot-twist" } };

  var TOPICS = [
    ["The 50/30/20 rule, in one minute", "budgeting", "carousel", "educational"],
    ["Why your emergency fund lives in a separate account", "saving", "carousel", "educational"],
    ["SIP vs lump sum: what changes and what doesn't", "investing", "reel", "educational"],
    ["Credit card minimum due: the quiet trap", "credit", "carousel", "educational"],
    ["Festive season: a gift budget that survives Diwali", "budgeting", "reel", "trend-tied"],
    ["Term insurance, explained like you're 25", "insurance", "carousel", "educational"],
    ["Book a free money check-up at RXT", "clinic", "carousel", "promotional"],
    ["Roast my spending: the ₹400 coffee habit", "spending", "reel", "general trends"],
    ["How a home-loan prepayment changes your EMI", "loans", "carousel", "educational"],
    ["Your first salary: the five things to set up", "planning", "reel", "educational"],
    ["What a credit score actually looks at", "credit", "carousel", "educational"],
    ["The wedding budget nobody talks about", "planning", "reel", "trend-tied"],
  ];
  var SLOTS = ["morning", "midday", "evening"];
  var published = [], insights = {}, history = [], folders = {};
  TOPICS.forEach(function (t, i) {
    var age = Math.floor(i / 3);                      // three posts a day, newest last
    var slot = SLOTS[i % 3];
    var at = now - (TOPICS.length / 3 - age) * DAY + [3, 7.5, 14.5][i % 3] * 3600e3 - 5 * 3600e3;
    var day = ist(at), folder = "p" + (i < 10 ? "0" + i : i);
    var id = "1800000000000" + (100 + i);
    var p = { day: day, local_day: day, folder: folder, topic: t[0], topic_area: t[1], format: t[2], template: t[2], angle: t[3], slot: slot,
      media_id: id, forced: false, at: iso(at), content_type: ["simple explainer", "worked example with numbers", "myth vs fact", "quick rule of thumb"][i % 4],
      hook_style: ["bold clear statement", "direct question", "surprising number"][i % 3] };
    if (t[2] === "reel") { p.reel_genre = ["plot-twist", "roast-my-spending", "desi-family-drama"][i % 3]; p.reel_visual_style = ["coin-city", "cinematic-real", "retro-tv"][i % 3]; }
    published.push(p);
    history.push({ day: day, topic: t[0] });
    folders[folder] = t[2] === "reel" ? ["cover.jpg"] : ["slide_1.jpg", "slide_2.jpg", "slide_3.jpg"];
    var r = 220 + ((i * 137) % 900);
    if (now - at > 3 * DAY) insights[id] = { media_id: id, posted_at: iso(at), permalink: "", caption: t[0], topic: t[0], folder: folder, format: t[2],
      metrics: { reach: r, saved: Math.round(r * (0.02 + (i % 4) * 0.01)), shares: Math.round(r * (0.01 + (i % 3) * 0.012)), likes: Math.round(r * 0.06), comments: (i * 3) % 7 },
      measured_at: iso(at + 3 * DAY), age_days: 3, content_type: p.content_type, hook_style: p.hook_style, topic_area: t[1], angle: t[3] };
  });
  var latest = { day: today, local_day: today, folder: "draft", topic: "Three numbers to check before you take a personal loan", template: "carousel", format: "carousel",
    content_type: "worked example with numbers", hook_style: "surprising number", topic_area: "loans", angle: "educational", slot: "evening", post_time: "20:00",
    hook: "₹2 lakh at 14% is not ₹28,000 a year.", caption: "Before you sign, check three numbers: the rate, the processing fee and the total you repay.\n\nEducational content only.",
    plan_reasons: { angle: "educational (the usual share)", content_type: "best so far (1.6x typical)", topic_area: "testing (least tried)", format: "the day's plan" }, posted: false };
  folders[latest.folder] = ["slide_1.jpg", "slide_2.jpg", "slide_3.jpg"];

  var run = function (id, wf, name, mins, concl, title) {
    var t = now - mins * 60e3;
    return { id: id, workflow: wf, name: name, title: title || name, event: wf === "publish" ? "workflow_dispatch" : "schedule", status: concl ? "completed" : "in_progress",
      conclusion: concl, created_at: iso(t), updated_at: iso(t + 180e3), started_at: iso(t), url: "#", actor: "rxt-bot" };
  };
  var runs = [
    run(9007, "calendar", "Calendar", 35, "success", "Calendar: midday carousel"),
    run(9006, "calendar", "Calendar", 300, "success", "Calendar: morning carousel"),
    run(9005, "publish", "Publish", 420, "success", "Publish"),
    run(9004, "calendar", "Calendar", 1000, "failure", "Calendar: evening reel"),
    run(9003, "health", "Health check", 1300, "success"),
    run(9002, "weekly", "Weekly report", 3000, "success"),
    run(9001, "calendar", "Calendar", 1500, "success", "Calendar: midday carousel"),
  ];
  var genres = [
    { id: "plot-twist", name: "Plot twist", prompt: "Open on an ordinary money choice, then turn it around in the last five seconds with one clear number.\nKeep it kind: the joke is on the habit, never the person." },
    { id: "roast-my-spending", name: "Roast my spending", prompt: "A friendly roast of one everyday spend, then the fix in one line.\nNo shaming, no brands." },
    { id: "desi-family-drama", name: "Desi family drama", prompt: "A TV-serial scene where a relative asks for money, played for laughs, ending on a calm, practical plan." },
    { id: "big-number", name: "Big number", prompt: "One surprising number on screen for the whole Reel, built up line by line." },
  ];
  var styles = [
    { id: "cinematic-real", name: "Cinematic Real", description: "Filmic lighting, shallow depth, real-world props.", engine: "blender", files: 6, size: 48000, sample: null, poster: null, posts: 7 },
    { id: "coin-city", name: "Coin City", description: "A miniature city built from coins and notes.", engine: "blender", files: 9, size: 81000, sample: null, poster: null, posts: 4 },
    { id: "retro-tv", name: "Retro TV", description: "A warm 90s TV set with scan lines and big captions.", engine: "blender", files: 5, size: 32000, sample: null, poster: null, posts: 2 },
    { id: "web-3d-coin", name: "Web 3D Coin", description: "The RXT coin in a clean studio, made in the browser.", engine: "web3d", files: 4, size: 22000, sample: null, poster: null, posts: 3 },
  ];
  var helpers = [
    { id: "rxt-rules", name: "RXT rules", description: "Money-claims rules every Reel follows.", files: 1, size: 3000, scope: "all" },
    { id: "rxt-brand", name: "RXT brand", description: "Colours, type and the logo lock-up.", files: 3, size: 9000, scope: "all" },
    { id: "rxt-storytelling", name: "RXT storytelling", description: "Hooks, beats and endings that work for us.", files: 1, size: 4000, scope: ["cinematic-real"] },
  ];
  var tracks = [
    { id: "knockout", file: "knockout.m4a.enc", seconds: 137, title: "Knockout", genres: ["big-number", "roast-my-spending"], moods: ["punchy", "bold"], energy: "high", bpm: 94 },
    { id: "blessed", file: "blessed.m4a.enc", seconds: 129, title: "Blessed", genres: ["desi-family-drama"], moods: ["warm", "festive"], energy: "medium", bpm: 100 },
    { id: "slow-burn", file: "slow-burn.m4a.enc", seconds: 112, title: "Slow Burn", genres: ["plot-twist"], moods: ["tense", "curious"], energy: "medium", bpm: 86 },
  ];
  var queueItems = [
    { id: "clinic-open-day", kind: "carousel", files: ["queue/clinic-open-day/1.jpg", "queue/clinic-open-day/2.jpg"], slot: "morning", not_before: dayAgo(-1), topic: "Clinic open day: free 20-minute money check-ups", angle: "promotional", caption: "Come by for a free money check-up.", used: false },
    { id: "tax-season", kind: "image", files: ["queue/tax-season/1.jpg"], slot: "midday", not_before: dayAgo(-3), topic: "Tax season: the three receipts to keep", angle: "educational", caption: "Keep these three.", used: false },
    { id: "emi-reel", kind: "reel", video: "queue/emi-reel/reel.mp4", cover: "queue/emi-reel/1.jpg", slot: "evening", not_before: dayAgo(5), topic: "What one extra EMI a year does", angle: "educational", caption: "", used: { day: dayAgo(4), slot: "evening" } },
  ];
  var audit = [
    { at: iso(now - 40 * 60e3), action: "changed the slot plan", details: { from: today }, who: "editor@example.com", name: "Sample Editor", via: "google", role: "editor" },
    { at: iso(now - 5 * 3600e3), action: "approved and posted the draft", details: { topic: "The 50/30/20 rule, in one minute" }, who: "admin@example.com", name: "Sample Admin", via: "google", role: "admin" },
    { at: iso(now - 26 * 3600e3), action: "added a genre", details: { name: "Big number" }, who: "admin@example.com", name: "Sample Admin", via: "google", role: "admin" },
    { at: iso(now - 50 * 3600e3), action: "set the default Reel style", details: { name: "Cinematic Real" }, who: "admin@example.com", name: "Sample Admin", via: "google", role: "admin" },
  ];
  var report = "## Weekly report\n\n### What worked\n\n- **Shares** led again: worked examples with numbers were shared 2.1x more than plain explainers.\n- Evening Reels reached the most people; morning carousels were saved the most.\n\n### What to try next\n\n1. One more *myth vs fact* carousel on credit scores.\n2. A Reel in the **Plot twist** genre about insurance.\n\n> Sample text for the preview only.\n\n| Format | Posts | Avg. score |\n|---|---|---|\n| Carousel | 8 | 41 |\n| Reel | 4 | 57 |\n";

  var me = { name: "Sample Admin", email: "admin@example.com", role: "admin", via: "dev" };
  var routes = {
    "/api/config": { devLogin: true },
    "/api/me": me,
    "/api/auth/dev": me,
    "/api/overview": { slotPlan: slotPlan, reelStyle: { id: "cinematic-real", name: "Cinematic Real", engine: "blender", rotate: true },
      queue: queueItems.filter(function (x) { return !x.used; }).map(function (x) { return { id: x.id, kind: x.kind, slot: x.slot, not_before: x.not_before, topic: x.topic }; }),
      alerts: [{ number: 41, title: "Bot alert: evening Reel failed to render", url: "#", updated_at: iso(now - 16 * 3600e3) }],
      schedule: schedule, reels: reels, brand: "RXT Financial Health Clinic", handle: "@rxt.sample", published: published, latest: latest,
      autoPublish: false, autoPublishRaw: "false", reelModel: "opus", runs: runs, liveEnabled: true, repo: "sample/rxt", branch: "main" },
    "/api/posts": { published: published, latest: latest, history: history, insights: insights, folders: folders, rawBase: "mock/" },
    "/api/analytics": { insights: insights, published: published, learning: { measure_after_days: 3, explore_rate: 0.3, min_measured: 5, weights: { reach: 1, shares: 5, saved: 3, comments: 2, likes: 1 } }, schedule: schedule, liveEnabled: true },
    "/api/live": { enabled: true, followers: 1284, posts: {} },
    "/api/docs": { weekly: [dayAgo(1) + ".md", dayAgo(8) + ".md"] },
    "/api/runs": { runs: runs },
    "/api/run": { jobs: [{ name: "post", status: "completed", conclusion: "success", url: "#", steps: [
      { name: "Set up job", status: "completed", conclusion: "success" }, { name: "Plan the post", status: "completed", conclusion: "success" },
      { name: "Make the slides", status: "completed", conclusion: "success" }, { name: "Post to Instagram", status: "completed", conclusion: "success" }] }] },
    "/api/alerts": { enabled: true, tokens: { dashboard: dayAgo(-40) }, open: [{ number: 41, title: "Bot alert: evening Reel failed to render", state: "open", url: "#", comments: 1, created_at: iso(now - 20 * 3600e3), updated_at: iso(now - 16 * 3600e3), body: "The render step stopped after 30 minutes.\n\nThe bot will try again at the next evening slot.", latest: { at: iso(now - 16 * 3600e3), body: "Failed again on retry." } }],
      closed: [{ number: 38, title: "Bot alert: Instagram token expires soon", state: "closed", url: "#", comments: 0, created_at: iso(now - 9 * DAY), updated_at: iso(now - 8 * DAY), closed_at: iso(now - 8 * DAY), body: "Renewed." }] },
    "/api/audit": { entries: audit, cursor: null },
    "/api/queue": { slotPlan: slotPlan, items: queueItems, schedule: schedule, captionFooter: "Educational content only. Not personal financial advice.", published: published, latest: latest, rawBase: "mock/" },
    "/api/slots": { slotPlan: slotPlan, schedule: schedule, reels: reels, published: published, today: today, genres: genres.map(function (g) { return { id: g.id, name: g.name }; }),
      styles: styles.map(function (s) { return { id: s.id, name: s.name, engine: s.engine }; }), defaultStyle: "cinematic-real", rotate: true },
    "/api/genres": { genres: genres, slotPlan: slotPlan, schedule: schedule, today: today },
    "/api/music": { tracks: tracks, genres: genres.map(function (g) { return { id: g.id, name: g.name }; }), keySet: false },
    "/api/styles": { styles: styles, helpers: helpers, default: "cinematic-real", rotate: true, rotation: styles.map(function (s) { return s.id; }),
      genres: genres.map(function (g) { return { id: g.id, name: g.name }; }), genreStyles: { "desi-family-drama": "cinematic-real" }, slotPlan: slotPlan, schedule: schedule, today: today, repo: "sample/rxt", branch: "main" },
    "/api/health": { ok: true },
  };
  window.fetch = function (url, opts) {
    var u = String(url).split("#")[0];
    var path = u.split("?")[0];
    var method = (opts && opts.method) || "GET";
    var body = routes[path];
    if (path === "/api/doc") body = { name: "weekly", path: "analytics/weekly.md", text: report };
    var status = 200;
    if (method !== "GET" && path !== "/api/auth/dev" && path !== "/api/auth/logout") { status = 403; body = { error: "This is a preview with sample data: nothing is saved." }; }
    else if (!body) { status = path === "/api/auth/logout" ? 200 : 404; body = body || { error: "not in the preview" }; }
    var data = JSON.parse(JSON.stringify(body));
    return new Promise(function (res) {
      setTimeout(function () { res({ ok: status < 400, status: status, json: function () { return Promise.resolve(data); }, text: function () { return Promise.resolve(JSON.stringify(data)); } }); }, 120);
    });
  };
  // open signed in
  if (!/^#\//.test(location.hash)) history.replaceState(null, "", "#/");
})();

// Preview only: made-up numbers for the intelligence pages (Analytics, Learning, Trends). Nothing here is real.
(function () {
  "use strict";
  var DAY = 864e5, now = Date.now();
  var rnd = (function () { var s = 7; return function () { s = (s * 9301 + 49297) % 233280; return s / 233280; }; })();
  var iso = function (t) { return new Date(t).toISOString().replace(/\.\d+Z$/, "Z"); };
  var GENRES = ["plot-twist", "roast-my-spending", "desi-family-drama", "money-myths"];
  var STYLES = ["coin-city", "cinematic-real", "retro-tv"];
  var HOOKS = ["Your salary is gone by the 10th. Here's why.", "I tracked every rupee for 30 days", "This ₹400 habit costs ₹1.4 lakh a year",
    "Stop paying the minimum due", "My dad's one rule for EMIs", "Is your emergency fund in the wrong place?", "SIP or lump sum? We tested both",
    "The wedding budget nobody shows you", "Three numbers before any loan", "Why your raise disappeared", "Credit score myths, busted",
    "The 50/30/20 rule in 30 seconds", "What ₹10,000 a month becomes in 10 years", "Diwali gifts without the guilt", "Your first salary checklist", "Term insurance in one minute"];
  var posts = [];
  for (var i = 0; i < 28; i++) {
    var reel = i % 7 !== 3 && i % 7 !== 6;
    var at = now - (28 - i) * 1.1 * DAY;
    var score = Math.round((0.45 + rnd() * 2.1) * 100) / 100;
    var reach = Math.round(180 + rnd() * 1400);
    var views = Math.round(reach * (1.3 + rnd()));
    var shares = Math.round(reach * (0.004 + rnd() * 0.02)), saved = Math.round(reach * (0.006 + rnd() * 0.025));
    posts.push({ media_id: "17900000000" + (100 + i), kind: reel ? "reel" : "feed", format: reel ? "reel" : "carousel", posted_at: iso(at),
      hook: HOOKS[i % HOOKS.length], topic: HOOKS[i % HOOKS.length], genre: reel ? GENRES[i % 4] : "", style: reel ? STYLES[i % 3] : "", angle: reel ? "" : ["educational", "myth vs fact", "worked example"][i % 3],
      topic_cluster: ["budgeting", "credit", "investing", "saving"][i % 4], hook_type: ["number", "question", "confession", "bold claim"][i % 4],
      source: "bot", record: i % 4 ? "full" : "partial", latest_checkpoint: "3d", score: i > 4 ? score : null, slot: ["morning", "midday", "evening"][i % 3],
      latest: { views: views, reach: reach, shares: shares, saved: saved },
      derived: { engagement_rate: 0.02 + rnd() * 0.05, hook_hold: reel ? 0.4 + rnd() * 0.3 : null, watch_through: reel ? 0.22 + rnd() * 0.25 : null,
        shares_per_1k_reach: shares / reach * 1000, saves_per_1k_reach: saved / reach * 1000 } });
  }
  function rows(opts) { return opts.map(function (o, k) { var e = Math.round((0.6 + rnd() * 1.4) * 100) / 100; return { option: o, estimate: e, raw: Math.round(e * (0.9 + rnd() * 0.3) * 100) / 100, range80: [Math.round(e * 0.6 * 100) / 100, Math.round(e * 1.6 * 100) / 100], n: 3 + k * 2, confidence: ["low", "medium", "high"][k % 3] }; }); }
  var account = []; for (var d = 9; d >= 0; d--) account.push({ day: new Date(now - d * DAY).toISOString().slice(0, 10), followers: 1240 + (9 - d) * 5, reach: 900 + Math.round(rnd() * 600), reach_non_follower: 500 + Math.round(rnd() * 300) });
  var fresh = { sources: { instagram: { last_ok: iso(now - 40 * 60e3) }, tagging: { last_ok: iso(now - 2 * 3600e3) }, learning: { last_ok: iso(now - 3 * 3600e3) }, trends: {}, opportunities: {} } };
  var INTEL = {
    analytics: { freshness: fresh, schedule: { utc_offset: "+05:30" }, content: {}, snapshots: {},
      analysis: { posts: posts, account: account,
        findings: [{ severity: "warning", title: "Good engagement, small reach", what: "Two recent Reels got about 1.5x our usual engagement but under 0.8x our usual views.", why: "The first seconds may not stop enough new viewers.", action: "Keep the topics and endings; rework the first 2 seconds.", measure: "Views vs typical on the next 6 Reels", check_on: new Date(now + 12 * DAY).toISOString().slice(0, 10), evidence: { posts: 2 } }],
        checks: [{ name: "Reach turning into followers", status: "ok", note: "sample data" }, { name: "Engaging Reels that do not spread", status: "flagged", note: "2 of the last 15 Reels (sample)" }, { name: "Content attracting the wrong audience", status: "unavailable", note: "needs 100 followers (sample)" }],
        groups: { reel: { genre: rows(GENRES), hook_type: rows(["number", "question", "confession", "bold claim"]), style: rows(STYLES) }, feed: { angle: rows(["educational", "myth vs fact", "worked example"]) } },
        availability: { measured: ["Views", "Reach", "Shares", "Saves", "Skip rate"], estimated: ["Engagement rate", "Watch-through"], unavailable: ["Audience age (under 100 followers)"] } } },
    learning: { freshness: fresh, strategy: {}, beliefs: {}, decisions: [] },
    trends: { freshness: fresh, formats: {}, opportunities: [] }
  };
  var prev = window.fetch;
  window.fetch = function (url, opts) {
    var u = String(url);
    if (u.indexOf("/api/intel") === 0) {
      var part = (u.match(/part=([a-z]+)/) || [])[1] || "analytics";
      var data = JSON.parse(JSON.stringify(INTEL[part] || {}));
      return new Promise(function (res) { setTimeout(function () { res({ ok: true, status: 200, json: function () { return Promise.resolve(data); }, text: function () { return Promise.resolve(JSON.stringify(data)); } }); }, 140); });
    }
    return prev.apply(this, arguments);
  };
})();
