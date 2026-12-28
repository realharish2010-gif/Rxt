// Preview only (never shipped with the site): answers the dashboard's /api calls in the browser, so every
// signed-in page can be clicked through without a sign-in, GitHub or Instagram. The pictures and titles are
// RXT's own posts; every number, date and name is made up. Changes last until you reload; nothing is sent.
(function () {
  "use strict";
  var Q = new URLSearchParams(window.__Q || location.search), LAT = Number(Q.get("lat") || window.__MOCK_LAT || 140);
  // the hour to show, for checking the look at another time of day: at=18:40 (India)
  var AT = Q.get("at"); if (AT) (function () { var R = Date, p = AT.split(":"), n = R.now() + 330 * 6e4, day = n - n % 864e5, d = day + p[0] * 36e5 + p[1] * 6e4 - 330 * 6e4 - R.now(); function N(a, b, c, e, f, g, h) { if (!(this instanceof N)) return new R(R.now() + d).toString(); var k = arguments.length; return k === 0 ? new R(R.now() + d) : k === 1 ? new R(a) : new R(a, b, c || 1, e || 0, f || 0, g || 0, h || 0); } N.prototype = R.prototype; N.now = function () { return R.now() + d; }; N.parse = R.parse; N.UTC = R.UTC; window.Date = N; })();
  var RAW = "https://raw.githubusercontent.com/realharish2010-gif/rxt/claude/rxt-dashboard-upgrade-83a879/";
  ["localStorage", "sessionStorage"].forEach(function (name) {
    try { window[name].getItem("x"); } catch (e) {
      var mem = {}; try { Object.defineProperty(window, name, { configurable: true, value: { getItem: function (k) { return k in mem ? mem[k] : null; }, setItem: function (k, v) { mem[k] = String(v); }, removeItem: function (k) { delete mem[k]; }, key: function (i) { return Object.keys(mem)[i]; }, get length() { return Object.keys(mem).length; } } }); } catch (e2) {}
    }
  });
  // the sample sign-in lives in this page's memory only
  (function () {
    try {
      var KEY = "rxt-me", mine = null, P = window.Storage && window.Storage.prototype; if (!P || !(localStorage instanceof window.Storage)) return;
      var get = P.getItem, set = P.setItem, del = P.removeItem, left = get.call(localStorage, KEY);
      if (left && /"Sample (Admin|Editor|Viewer)"/.test(left)) del.call(localStorage, KEY);   // one that an earlier sample page left behind
      P.getItem = function (k) { return this === localStorage && k === KEY ? mine : get.call(this, k); };
      P.setItem = function (k, v) { if (this === localStorage && k === KEY) mine = String(v); else set.call(this, k, v); };
      P.removeItem = function (k) { if (this === localStorage && k === KEY) mine = null; else del.call(this, k); };
    } catch (e) {}
  })();
  var POSTS = [{"f":"2026-12-09_141028","reel":true,"t":"Emergency fund: the 'villain' dabba that took ₹2,000 every salary day turns out to be the hero","h":"Meet the villain of my salary.","g":"plot-twist","s":"cinematic-real","n":1},{"f":"2026-12-10_063929","reel":true,"t":"Red flag, green flag: a flatmate's money habits","h":"Flatmate wanted: red flag or green?","g":"red-flag-green-flag","s":"retro-tv","n":1},{"f":"2026-12-10_140916","reel":true,"t":"Survive the month: ₹9,000 for 30 days, where a ₹1,500 sale (not a ₹1,500 cracked screen) breaks the budget","h":"₹9,000 for 30 days.","g":"survive-the-month","s":"cinematic-real","n":1},{"f":"2026-12-11_063418","reel":true,"t":"What ₹10,000 a month of food-app dinners becomes as a coin stack over 25 years","h":"Guess the number before it shows","g":"big-number","s":"coin-city","n":1},{"f":"2026-12-11_141315","reel":true,"t":"Prices rise while saved money sits still: what ₹100 buys in chais, then vs now","h":"He brought ₹100 from 2006","g":"time-traveller","s":"coin-city","n":1},{"f":"2026-12-12_064059","reel":true,"t":"A calm 'functions dabba': saving a small fixed amount every salary day for family weddings, so a big gift demand is not a panic","h":"Bua ji wants a ₹11,000 gift. Today.","g":"desi-family-drama","s":"cinematic-real","n":1},{"f":"2026-12-12_141353","reel":false,"t":"Day-one movie tickets without the guilt","h":"Day-one movie tickets without the guilt","g":"","s":"","n":7},{"f":"2026-12-13_064143","reel":true,"t":"Free delivery that isn't free: padding a cart to dodge a delivery fee","h":"FREE DELIVERY COST ME ₹150","g":"relatable-skit","s":"cinematic-real","n":1},{"f":"2026-12-13_142024","reel":false,"t":"Expectation: fun ruins budgets. Reality: it shouldn't","h":"Expectation: fun ruins budgets. Reality: it shouldn't","g":"","s":"","n":7},{"f":"2026-12-14_071133","reel":true,"t":"Money mystery: a forgotten gym auto-pay quietly takes the same ₹499 on the 5th of every month","h":"POV: your money keeps vanishing.","g":"money-mystery","s":"coin-noir","n":1},{"f":"2026-12-14_153713","reel":true,"t":"Scam exposed: the 'approve to receive' request trick, where a PIN is only ever for sending money","h":"MYTH: a PIN gets you paid.","g":"scam-exposed","s":"coin-noir","n":1},{"f":"2026-12-15_064256","reel":true,"t":"A first salary of ₹30,000 as a movie trailer: split it into three jars (50/30/20) before the Flash Sale strikes","h":"THIS MONTH… ONE SALARY.","g":"trailer-parody","s":"coin-city","n":1},{"f":"2026-12-15_131201","reel":true,"t":"Roast my spending: a 90s TV Spending Court puts Buddy's treats on trial, then the glow-up","h":"WHERE DID HIS SALARY GO?","g":"roast-my-spending","s":"retro-tv","n":1},{"f":"2026-12-16_071415","reel":false,"t":"If an IPL purse were your monthly salary","h":"If an IPL purse were your monthly salary","g":"","s":"","n":7},{"f":"2026-12-16_141122","reel":false,"t":"Rising interest rates change your loan quietly","h":"Rising interest rates change your loan quietly","g":"","s":"","n":7},{"f":"2026-12-17_065514","reel":false,"t":"A static budget does not work forever","h":"A static budget does not work forever","g":"","s":"","n":7},{"f":"2026-12-17_131614","reel":false,"t":"Health insurance protects savings, not just health","h":"Health insurance protects savings, not just health","g":"","s":"","n":7},{"f":"2026-12-18_064146","reel":false,"t":"Never act on unverified financial advice","h":"Never act on unverified financial advice","g":"","s":"","n":7},{"f":"2026-12-18_141708","reel":false,"t":"Speedy digital payments come with a trade-off","h":"Speedy digital payments come with a trade-off","g":"","s":"","n":7},{"f":"2026-12-19_064322","reel":false,"t":"Not all money goals are the same","h":"Not all money goals are the same","g":"","s":"","n":7},{"f":"2026-12-19_131435","reel":false,"t":"A surprising shift in how we borrow","h":"A surprising shift in how we borrow","g":"","s":"","n":7},{"f":"2026-12-20_063855","reel":true,"t":"Hot take: hide half of every raise on salary day, before you get used to it","h":"GOT A RAISE? HIDE HALF.","g":"hot-take","s":"retro-tv","n":1},{"f":"2026-12-20_131121","reel":true,"t":"Paying only a credit card's minimum due: never late, still in debt","h":"Never missed a card bill. Not once.","g":"plot-twist","s":"cinematic-real","n":1},{"f":"2026-12-21_064444","reel":true,"t":"Red flag, green flag: a first date's money moves (checking prices, paying a date bill with grocery money, saying yes to a split)","h":"WOULD YOU DATE HIM?","g":"red-flag-green-flag","s":"retro-tv","n":1},{"f":"2026-12-21_131137","reel":true,"t":"Survive the month: keep an 'oops' line in the budget so surprises don't eat the food money","h":"The smartest budget line? 'Oops.'","g":"survive-the-month","s":"cinematic-real","n":1},{"f":"2026-12-21_175500","reel":true,"t":"Tap payments hide how much you spend: a 2006 time traveller thinks a man who never opens a wallet must be rich","h":"Fino ran in from 2006.","g":"time-traveller","s":"inked-cutout","n":1}];
  var DAY = 864e5, H = 36e5, now = Date.now(), off = 330 * 6e4;
  var ist = function (t) { return new Date(t + off).toISOString().slice(0, 10); };
  var iso = function (t) { return new Date(t).toISOString().replace(/\.\d+Z$/, "Z"); };
  var today = ist(now), dayAgo = function (n) { return ist(now - n * DAY); };
  var at = function (day, hm) { var p = hm.split(":"); return Date.parse(day + "T00:00:00Z") - off + p[0] * H + p[1] * 6e4; };
  var seed = 11, rnd = function () { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
  var pick = function (a) { return a[Math.floor(rnd() * a.length)]; };

  var schedule = { utc_offset: "+05:30", max_per_day: 3, min_gap_minutes: 150, max_same_type_per_day: 2, max_promotional_per_day: 1,
    slots: { morning: { window: ["07:00", "10:30"], times: ["08:30"] }, midday: { window: ["12:00", "15:00"], times: ["13:00"] }, evening: { window: ["18:30", "22:30"], times: ["20:00"] } } };
  var reels = { enabled: true, per_day: 1, slots: ["evening"], style: "claude3d", language: "English" };
  var slotPlan = { from: {} };
  slotPlan.from[dayAgo(10)] = { morning: { format: "carousel", type: "auto" }, midday: { format: "auto", type: "educational" }, evening: { format: "reel", type: "auto", genre: "plot-twist" } };
  slotPlan.from[dayAgo(-4)] = { midday: { format: "reel", type: "auto" }, evening: { format: "reel", type: "auto" } };

  // ---- posts: newest first onto the slots that have already passed
  var draftSrc = POSTS.filter(function (p) { return p.f === "2026-12-21_131137"; })[0];
  var list = POSTS.filter(function (p) { return p !== draftSrc; }).reverse();
  var times = [["evening", "20:0"], ["midday", "13:0"], ["morning", "08:3"]];
  var published = [], insights = {}, folders = {}, all = [], k = 0;
  for (var d = 0; k < list.length && d < 30; d++) {
    for (var s = 0; s < 3 && k < list.length; s++) {
      if (d % 5 === 2 && s === 1) continue;                         // a missed slot now and then
      var day = dayAgo(d), t = at(day, times[s][1] + (d * 3 + s) % 10);
      if (t > now - 20 * 6e4) continue;
      var p = list[k++], id = "1800000000000" + (100 + k);
      folders[p.f] = p.reel ? ["cover.jpg"] : Array.from({ length: p.n }, function (_, i) { return "slide_" + (i + 1) + ".jpg"; });
      var reach = Math.round((p.reel ? 620 : 260) * (0.45 + rnd() * 2.2)), m = { reach: reach, saved: Math.round(reach * (0.006 + rnd() * 0.03)), shares: Math.round(reach * (0.004 + rnd() * 0.028)), likes: Math.round(reach * (0.03 + rnd() * 0.05)), comments: Math.round(rnd() * 9) };
      if (p.reel) { m.views = Math.round(reach * (1.25 + rnd() * 0.8)); m.ig_reels_avg_watch_time = Math.round(5200 + rnd() * 5200); }
      var post = { day: day, local_day: day, folder: p.f, topic: p.t, hook: p.h, topic_area: pick(["budgeting", "credit", "saving", "scams", "insurance"]), format: p.reel ? "reel" : "carousel", template: p.reel ? "reel" : "arches",
        caption: p.t + "\n\nSave this for the next time you need it.\n#RXT #MoneyTips\n\nEducational content only. This is not personalised financial advice.", angle: k % 6 === 4 ? "trend-tied" : "educational", slot: times[s][0], post_time: times[s][1], media_id: id, forced: false, at: iso(t), content_type: ["worked example with numbers", "simple explainer", "myth vs fact", "quick rule of thumb"][k % 4],
        hook_style: ["bold clear statement", "direct question", "surprising number"][k % 3], run_id: "50" + k };
      if (p.reel) { post.reel_genre = p.g; post.reel_visual_style = p.s; }
      published.unshift(post); all.push({ p: post, m: m, t: t });
      if (now - t > 3 * DAY) insights[id] = { media_id: id, posted_at: iso(t), permalink: "", caption: p.t, topic: p.t, folder: p.f, format: post.format, metrics: m, measured_at: iso(t + 3 * DAY), age_days: 3, content_type: post.content_type, hook_style: post.hook_style, topic_area: post.topic_area, angle: post.angle };
    }
  }
  var latest = { day: today, local_day: today, folder: draftSrc.f, topic: draftSrc.t, hook: draftSrc.h, template: "reel", format: "reel", content_type: "worked example with numbers", topic_area: "budgeting", angle: "educational",
    slot: "evening", post_time: "20:00", reel_genre: draftSrc.g, reel_visual_style: draftSrc.s, run_id: "7001",
    caption: "Which line is missing from your budget? \ud83d\udc47\nRent, food, travel, savings. And then a phone screen cracks.\nGive surprises a line of their own: even \u20b9500 a month means the food money stays food money.\nFollow RXT for better financial health.\n#RXT #MoneyTips #Budgeting #PersonalFinance\n\nEducational content only. This is not personalised financial advice.",
    plan_reasons: { angle: "educational (the usual share)", content_type: "best so far (1.6x typical)", topic_area: "testing (least tried)", format: "the day's plan" }, posted: false };
  folders[draftSrc.f] = ["cover.jpg"];

  // a visit nine hours ago, so the Overview has something to tell
  try { var then = now - 9 * H; localStorage.setItem("rxt-seen", JSON.stringify({ last: { t: then, f: 1256, a: 1, p: published.filter(function (x) { return Date.parse(x.at) < then; }).map(function (x) { return x.folder; }) } })); } catch (e) {}
  // ---- runs
  var runId = 9100;
  var mkRun = function (wf, mins, len, concl, how) { var t = now - mins * 6e4; return { id: ++runId, workflow: wf, name: wf, title: how === "timer" ? "Content calendar (timer)" : wf, event: how || "schedule", status: concl ? "completed" : "in_progress", conclusion: concl, created_at: iso(t), started_at: iso(t), updated_at: iso(concl ? t + len * 6e4 : now), url: "#", actor: "rxt-bot" }; };
  var runs = [mkRun("calendar", 6, 0, null), mkRun("calendar", 35, 0.7, "success", "timer"), mkRun("calendar", 330, 38, "success"), mkRun("health", 610, 1, "success"), mkRun("publish", 760, 3, "success", "workflow_dispatch"), mkRun("calendar", 1010, 31, "failure"),
    mkRun("calendar", 1210, 6, "success"), mkRun("weekly", 2000, 4, "success"), mkRun("calendar", 2380, 41, "success"), mkRun("calendar", 2700, 5, "success"), mkRun("calendar", 3500, 44, "success"), mkRun("health", 3530, 1, "success")];
  var STEPS = ["Plan the post", "Write the story", "Build the scene", "Render the frames", "Check every shot", "Publish"];
  var jobs = function (id) { var r = runs.filter(function (x) { return String(x.id) === String(id); })[0] || runs[0], doneN = r.status === "completed" ? (r.conclusion === "failure" ? 3 : 6) : Math.min(5, 2 + Math.floor((Date.now() - Date.parse(r.created_at)) / 4e5));
    return { jobs: [{ name: "post", status: r.status, conclusion: r.conclusion, url: "#", steps: STEPS.map(function (n, i) { return { name: n, status: i < doneN || r.status === "completed" ? "completed" : i === doneN ? "in_progress" : "queued", conclusion: i < doneN ? "success" : r.conclusion === "failure" ? (i === doneN ? "failure" : "skipped") : r.status === "completed" ? "success" : null }; }) }] }; };

  var genres = [
    { id: "plot-twist", name: "Plot twist", prompt: "Open on an ordinary money choice, then turn it around in the last five seconds with one clear number.\nKeep it kind: the joke is on the habit, never the person." },
    { id: "roast-my-spending", name: "Roast my spending", prompt: "A friendly roast of one everyday spend, then the fix in one line.\nNo shaming, no brands." },
    { id: "desi-family-drama", name: "Desi family drama", prompt: "A TV-serial scene where a relative asks for money, played for laughs, ending on a calm, practical plan." },
    { id: "red-flag-green-flag", name: "Red flag, green flag", prompt: "Two people, one shared bill. Show each money habit as a clip, then rule it a red flag or a green flag. End on the one habit worth copying." },
    { id: "money-mystery", name: "Money mystery", prompt: "Money keeps vanishing. Follow the clues to one quiet leak, then close the case with the fix." },
    { id: "big-number", name: "Big number", prompt: "One surprising number on screen for the whole Reel, built up line by line." }];
  var styles = [["cinematic-real", "Cinematic Real", "Filmic lighting, shallow depth and real-world sets.", 7], ["retro-tv", "Retro TV", "A 90s studio with scan lines, big captions and a live audience.", 5], ["coin-noir", "Coin Noir", "Black and white detective film, one gold light.", 3], ["coin-city", "Coin City", "Neon streets built around stacks of coins.", 4], ["inked-cutout", "Inked Cutout", "Hand-inked paper characters on small dioramas.", 2], ["web-3d-coin", "Web 3D Coin", "The RXT coin in a clean studio, made in the browser.", 3]].map(function (x) {
    return { id: x[0], name: x[1], description: x[2], engine: x[0] === "web-3d-coin" ? "web3d" : "blender", files: 6, size: 2148000, sample: "reel_styles/" + x[0] + "/sample.mp4", poster: "reel_styles/" + x[0] + "/poster.jpg", posts: x[3] }; });
  ["coin-noir", "coin-city"].forEach(function (id) {
    var x = styles.filter(function (y) { return y.id === id; })[0], c = JSON.parse(JSON.stringify(x)), d = id + "-cartoon";
    x.look = "Realistic"; x.lookOf = null; x.inUse = true; x.sample = "";
    c.id = d; c.look = "Cartoonised"; c.lookOf = id; c.inUse = false; c.posts = 0; c.sample = "reel_styles/" + d + "/sample.mp4"; c.poster = "reel_styles/" + d + "/poster.jpg";
    styles.push(c);
  });
  var helpers = [{ id: "rxt-rules", name: "RXT rules", description: "Money-claims rules every Reel follows.", files: 1, size: 3000, scope: "all" }, { id: "cinematography", name: "Cinematography", description: "Lenses, light and camera moves.", files: 3, size: 9000, scope: "all" }, { id: "rxt-storytelling", name: "RXT storytelling", description: "Hooks, beats and endings that work for us.", files: 1, size: 4000, scope: ["cinematic-real", "retro-tv"] }];
  var tracks = [{ id: "knockout", file: "knockout.m4a.enc", seconds: 137, title: "Knockout", genres: ["big-number", "roast-my-spending"], moods: ["punchy", "bold"], bpm: 94 }, { id: "pretty-chill", file: "pretty-chill.m4a.enc", seconds: 129, title: "Pretty Chill", genres: ["desi-family-drama", "plot-twist"], moods: ["warm", "easy"], bpm: 100 }, { id: "slow-burn", file: "slow-burn.m4a.enc", seconds: 112, title: "Slow Burn", genres: ["money-mystery"], moods: ["tense", "curious"], bpm: 86 }];
  var queueItems = [
    { id: "q1", kind: "carousel", media: ["posts/2026-12-19_131435/slide_1.jpg", "posts/2026-12-19_131435/slide_2.jpg"], slot: "morning", not_before: dayAgo(-1), topic: "Clinic open day: free 20-minute money check-ups", angle: "promotional", caption: "Come by for a free money check-up.\n#RXT", added_by: "Sample Editor", added_at: iso(now - 9 * H) },
    { id: "q2", kind: "image", media: ["posts/2026-12-12_141353/slide_1.jpg"], slot: "midday", not_before: dayAgo(-3), topic: "Tax season: the three receipts to keep", angle: "educational", caption: "Keep these three.", added_by: "Sample Admin", added_at: iso(now - 30 * H) },
    { id: "q3", kind: "reel", media: ["queue/media/q3/1.mp4"], slot: "evening", not_before: dayAgo(5), topic: "What one extra EMI a year does", angle: "educational", caption: "", used: { local_day: dayAgo(5), folder: "x" } }];
  var issue = function (n, title, h, body, closed) { return { number: n, title: "Bot alert: " + title, state: closed ? "closed" : "open", url: "#", comments: closed ? 0 : 1, created_at: iso(now - (h + 4) * H), updated_at: iso(now - h * H), closed_at: closed ? iso(now - h * H) : null, body: body, latest: closed ? undefined : { at: iso(now - h * H), body: body } }; };
  var alerts = { open: [issue(41, "the evening Reel failed to render", 16, "The render step stopped after 30 minutes.\n\nThe bot tries again at the next evening slot. **Nothing was posted.**")], closed: [issue(38, "Instagram token expires soon", 190, "Renewed.", true), issue(33, "midday slot missed", 340, "Posted by hand.", true)] };
  var who = [["Sample Admin", "admin@example.com", "admin"], ["Sample Editor", "editor@example.com", "editor"]];
  var act = function (h, a, det, w) { return { at: iso(now - h * H), action: a, details: det || {}, name: who[w || 0][0], who: who[w || 0][1], role: who[w || 0][2], via: "google" }; };
  var audit = [act(0.6, "signed in"), act(0.7, "changed the slot plan", { from: dayAgo(-4), slots: "midday reel, evening reel" }, 1), act(5, "published the draft", { topic: list[1].t, run: "9105" }), act(9, "queued a post", { topic: "Clinic open day" }, 1), act(26, "added a Reel genre", { name: "Money mystery" }), act(28, "started a post", { slot: "evening", format: "reel", genre: "plot-twist", run: "9106" }), act(50, "set the default Reel style", { name: "Cinematic Real" }), act(52, "marked an alert fixed", { title: "Instagram token expires soon" }), act(74, "sign-in refused", { reason: "not on the allowlist" }, 1), act(75, "ran the health check", { run: "9104" })];

  // ---- the intelligence pages
  var typical = {}, posts = all.slice().reverse().map(function (x, i) {
    var reel = x.p.format === "reel", v = reel ? x.m.views : x.m.reach, prev = (typical[reel] = typical[reel] || []), base = prev.length >= 4 ? prev.slice().sort(function (a, b) { return a - b; })[prev.length >> 1] : null;
    prev.push(v);
    return { media_id: x.p.media_id, kind: reel ? "reel" : "feed", format: x.p.format, posted_at: x.p.at, hook: x.p.hook, topic: x.p.topic, genre: x.p.reel_genre || "", style: x.p.reel_visual_style || "", angle: x.p.angle, slot: x.p.slot, duration_s: reel ? 24 + i % 9 : null,
      topic_cluster: x.p.topic_area, hook_type: ["number", "question", "story cold open", "bold claim"][i % 4], structure: ["mini story with a twist", "skit or dialogue", "list"][i % 3], cta_type: "follow", objective: "educate", source: i === 4 ? "manual" : "bot", record: i % 4 ? "full" : "partial", compare_at: "3d", latest_checkpoint: now - x.t > 3 * DAY ? "3d" : "1d",
      values: { "3d": v }, score: base ? Math.round(v / base * 100) / 100 : null, lift: base ? { "3d": { x: Math.round(v / base * 100) / 100, baseline: base, n: prev.length - 1 } } : {}, latest: Object.assign({ views: v }, x.m),
      derived: Object.assign({ engagement_rate: (x.m.likes + x.m.saved + x.m.shares + x.m.comments) / x.m.reach, shares_per_1k_reach: x.m.shares / x.m.reach * 1000, saves_per_1k_reach: x.m.saved / x.m.reach * 1000 }, reel ? { hook_hold: 0.38 + rnd() * 0.32, watch_through: 0.2 + rnd() * 0.28 } : {}) };
  });
  var snapshots = {}; posts.forEach(function (p) { var o = {}; ["1h", "1d", "3d"].forEach(function (c, i) { var f = [0.22, 0.7, 1][i], m = {}; Object.keys(p.latest).forEach(function (n) { m[n] = n.indexOf("avg") > 0 ? p.latest[n] : Math.round(p.latest[n] * f); }); o[c] = { status: "ok", age_h: [1.1, 24.6, 72.4][i], metrics: m, metric_status: {} }; }); snapshots[p.media_id] = { checkpoints: o }; });
  var rows = function (o) { return o.map(function (x, i) { var e = Math.round((1.75 - i * 0.24 + rnd() * 0.1) * 100) / 100; return { option: x, estimate: e, raw: Math.round(e * 1.12 * 100) / 100, range80: [Math.round(e * (0.6 + (i % 3) * 0.1) * 100) / 100, Math.round(e * (1.5 - (i % 3) * 0.12) * 100) / 100], n: 17 - i * 3, confidence: i === 0 ? "high" : i < 3 ? "medium" : "low" }; }); };
  var account = []; for (d = 13; d >= 0; d--) account.push({ day: dayAgo(d), followers: 1210 + (13 - d) * 6 + (d % 3), reach: 900 + Math.round(rnd() * 900), reach_non_follower: 500 + Math.round(rnd() * 380) });
  var fresh = { sources: { instagram: { last_ok: iso(now - 40 * 6e4) }, tagging: { last_ok: iso(now - 2 * H) }, learning: { last_ok: iso(now - 3 * H) }, trends: { last_ok: iso(now - 20 * H) }, opportunities: { last_ok: iso(now - 20 * H) } } };
  var HOOKS = rows(["story cold open", "number", "question", "bold claim"]), byOpt = function (r) { var o = {}; r.forEach(function (x) { o[x.option] = x; }); return o; };
  var ev = [{ kind: "observed", date: iso(now - 3 * DAY), account: "sample_account", metric: "6.5x its account's usual likes and comments", url: "" }, { kind: "reported", date: iso(now - 5 * DAY), claim: "Short sketches with one clear turn keep people to the end.", source: "Sample write-up", url: "" }];
  var fmtOf = function (id, name, stage, score, conf) { return { id: id, name: name, stage: stage, score: score, confidence: conf, first_seen: iso(now - 12 * DAY), last_seen: iso(now - DAY), evidence: ev, stage_history: [{ stage: "emerging", date: iso(now - 12 * DAY) }, { stage: stage, date: iso(now - 2 * DAY) }], structure: "Set up an ordinary moment, break it once, then answer it.", why: "People recognise the moment in the first second.", hook_pattern: "Start mid-sentence.", predicted: { instagram_relevance: 8, audience_relevance: 7, shareability: 8, save_potential: 5, retention_potential: 7, brand_compatibility: 8, ease_of_adaptation: 7 }, observed: { popularity: 6, momentum: 8, freshness: 7 } }; };
  var formats = {}; [["pov-sketch", "POV relatable sketch", "growing", 7.6, "medium"], ["visual-trick", "Visual illusion trick", "emerging", 5.2, "medium"], ["street-quiz", "Street quiz", "popular", 6.4, "high"], ["split-screen", "Split-screen comparison", "popular", 6.1, "medium"], ["green-screen", "Green-screen reaction", "saturated", 4.1, "medium"], ["dance-text", "Text over a dance", "declining", 2.4, "low"]].forEach(function (x) { formats[x[0]] = fmtOf.apply(null, x); });
  var ex = [{ kind: "observed", date: iso(now - 40 * H), claim: "Sample evidence line", source: "Sample source", url: "https://example.com" }];
  var PT = [["Open on the consequence", "attention", "accelerating", 2.4, "high", "Shows the end result first, then how it happened."], ["The object talks back", "storytelling", "emerging", 1.9, "medium", "An everyday thing answers the person using it."], ["Cut on the number", "editing", "accelerating", 2.1, "high", "Every new figure lands on a cut."], ["One warm light", "visual", "mainstream", 1.3, "medium", "One lamp in a dark room, everything else falls away."], ["Two sides, one choice", "psychology", "accelerating", 1.8, "medium", "Two people make different choices with the same amount."], ["Slow push to a face", "visual", "watching", 0, "low", "The camera creeps in while nothing else moves."], ["Quiet before the drop", "editing", "emerging", 1.7, "medium", "Half a second of silence before the reveal."], ["The list that turns", "format", "saturated", 0.9, "medium", "Item three breaks the rule of the first two."], ["Unfinished sentence", "attention", "declining", 0.7, "low", "The first line stops one word early."]];
  var patterns = { round_at: iso(now - 20 * H), errors: [], totals: { hits: 412, ordinary: 1380, ours: 14 }, panel: { accounts: 96 }, coverage: { cooking: 180, football: 140, travel: 122, "home repair": 96, comedy: 210 },
    measured: { shot_s: { hit: 1.6, ordinary: 2.9, ours: 2.2 }, first_cut: { hit: 1.1, ordinary: 2.4, ours: 1.5 }, camera_moving: { hit: 62, ordinary: 41, ours: 55 }, duration: { hit: 24, ordinary: 38, ours: 27 } },
    patterns: PT.map(function (p, i) { return { id: "p" + i, name: p[0], category: p[1], stage: p[2], lift: p[3], confidence: p[4], mechanic: p[5], why: "Sample explanation.", how_to: "Sample direction.", hits: 30 - i * 3, ordinary: 12, accounts: 9, niches: ["cooking", "travel", "comedy"], first_seen: iso(now - 30 * DAY), last_seen: iso(now - DAY), stage_history: [{ stage: "emerging", date: iso(now - 20 * DAY) }], often_with: { p1: 4 }, ours: 2, evidence: ex }; }) };
  var live = { updated: iso(now - 5 * H), trends: { a: { status: "live", score: 8, stage: "accelerating", platforms: ["Instagram", "TikTok"], origin: { country: "India" }, name: "The receipt reveal", hook: "Guess what this cost", mechanism: "The price is hidden until the last second.", adaptations: [{ line: "Guess the bill", genre: "big-number", story: "Sample story." }], evidence: [{ date: iso(now - DAY), claim: "Sample", title: "Sample", url: "https://example.com" }] }, b: { status: "live", score: 7, stage: "emerging", platforms: ["YouTube"], origin: { country: "Brazil" }, name: "Reply in one word", hook: "One word only", mechanism: "Long question, one-word answer, hard cut.", adaptations: [], evidence: [] }, c: { status: "live", score: 6, stage: "mainstream", platforms: ["Instagram"], origin: { country: "UK" }, name: "Then the camera turns", hook: "", mechanism: "The filmer turns out to be part of the scene.", adaptations: [], evidence: [] } } };
  var opps = [["The ghost subscription", "POV relatable sketch", 7.6, "growing", ["relatable-skit", "roast-my-spending"], "Buddy walks into a tiny Bank of Autopay to ask who signed him up for five apps he never opens."], ["Guess the bill", "Street quiz", 6.9, "popular", ["big-number"], "Three strangers guess what one year of food delivery adds up to, then see the coin stack."]].map(function (x, i) { return { id: "sample-" + i + "-20261213", format: x[1], title: x[0], status: "new", score: x[2], stage: x[3], confidence: "medium", why: "", evidence: ev, window: "morning (best so far for Reels)", adaptation: x[5], hooks: ["Who authorised this?", "I came for my salary, not a donation.", "Five apps. Zero opened."], script: ["CLERK: You accepted the terms.", "BUDDY: It said FREE.", "CARD: Silent money leak."], direction: "Snappy cuts, one deadpan stamp.", caption: "Check your auto-pays today.", cta: "Which one did you find?", fits_genres: x[4] }; });
  var INTEL = {
    analytics: { freshness: fresh, schedule: schedule, content: {}, snapshots: snapshots, analysis: { posts: posts, account: account,
      findings: [{ severity: "warning", title: "Good engagement, small reach", what: "Two recent Reels got about 1.5x our usual engagement but under 0.8x our usual views.", why: "The first seconds may not stop enough new viewers.", action: "Keep the topics and endings; rework the first 2 seconds.", measure: "Views vs typical on the next 6 Reels", check_on: dayAgo(-12), evidence: { reels: 2, engagement_vs_typical: 1.52, views_vs_typical: 0.77 } }],
      checks: [{ name: "Reach turning into followers", status: "ok", note: "6 new followers a day" }, { name: "Engaging Reels that do not spread", status: "flagged", note: "2 of the last 15 Reels" }, { name: "Content attracting the wrong audience", status: "unavailable", note: "needs more followers" }],
      groups: { reel: { genre: rows(["plot-twist", "red-flag-green-flag", "money-mystery", "roast-my-spending", "big-number"]), hook_type: HOOKS, style: rows(["cinematic-real", "retro-tv", "coin-noir", "coin-city"]), slot: rows(["evening", "morning", "midday"]) }, feed: { angle: rows(["educational", "trend-tied", "promotional"]), slot: rows(["morning", "midday", "evening"]) } },
      availability: { measured: ["Views", "Reach", "Shares", "Saves", "Skip rate"], estimated: ["Engagement rate", "Watch-through"], unavailable: ["Audience age (under 100 followers)"] } } },
    learning: { freshness: fresh, reports: ["learning-" + dayAgo(1) + ".md"], strategy: { version: "20261222", reels_used: 14, levers: { hook_type: { "lean in": [Object.assign({ goal: "views" }, HOOKS[0])], "ease off": [Object.assign({ goal: "views" }, HOOKS[3])] }, length_band: { "lean in": [{ option: "20-30 s", goal: "watch", estimate: 1.31, n: 9, confidence: "medium" }] } }, tests: [{ lever: "structure", option: "skit or dialogue", reels_so_far: 2 }, { lever: "cta_type", option: "question to comment", reels_so_far: 0 }, { lever: "hook_type", option: "question", reels_so_far: 1 }], genres: { "plot-twist": { reels: 4, levers: [{ call: "lean in", lever: "hook_type", option: "story cold open", confidence: "medium" }] }, "money-mystery": { reels: 2, levers: [] }, "roast-my-spending": { reels: 3, levers: [] }, "big-number": { reels: 2, levers: [] } } },
      beliefs: { beliefs: { views: { account: { hook_type: byOpt(HOOKS), structure: byOpt(rows(["mini story with a twist", "skit or dialogue", "list"])) }, genres: { "plot-twist": { hook_type: byOpt(HOOKS.slice(0, 2)) } } }, shares: { account: { hook_type: byOpt(rows(["question", "number", "story cold open"])) }, genres: {} }, watch: { account: { length_band: byOpt(rows(["20-30 s", "30-45 s"])) }, genres: {} } } },
      decisions: [{ type: "change", at: iso(now - 2 * DAY), lever: "hook_type", option: "story cold open", from: "testing", to: "lean in", goal: "views", estimate: 1.42, range80: [1.1, 1.8], n: 9, confidence: "medium", basis: "account-wide", check_on: dayAgo(-12) }, { type: "check", at: iso(now - 6 * DAY), lever: "length_band", option: "20-30 s", result: "held", posts_since: 5, vs_typical: 1.24, goal: "watch" }] },
    trends: { patterns: patterns, live: live, freshness: fresh, opportunities: opps, formats: { formats: formats, researched_at: iso(now - 20 * H), accounts_checked: ["a", "b", "c", "d"], errors: [], engines: { a: "claude" }, factors: { popularity: "observed", momentum: "observed", freshness: "observed" }, sources_last_run: [] } } };
  var report = "## Weekly recap\n\n### What worked\n\n- **Shares** led again: worked examples with numbers were shared 2.1x more than plain explainers.\n- Evening Reels reached the most people; morning carousels were saved the most.\n\n### What to try next\n\n1. One more *myth vs fact* carousel on credit scores.\n2. A Reel in the **Plot twist** genre about insurance.\n\n> Sample text for the preview only.\n\n### By format\n\n| Format | Posts | Average reach |\n|---|---|---|\n| Carousel | 8 | 312 |\n| Reel | 13 | 904 |\n";

  var genreStyles = { "desi-family-drama": ["cinematic-real", "retro-tv"] };
  var budget = { min: 20, max: 125, step: 5, usd: Number(Q.get("usd") || 65), used: Q.has("used") ? (Q.get("used") === "x" ? null : Number(Q.get("used"))) : 61.4, held: 2.1, unknown: Q.has("unread") };
  if (Q.has("viewer")) setTimeout(function () { me.role = "viewer"; }, 0);
  if (Q.has("sonnet")) setTimeout(function () { state.model = "sonnet"; }, 0);
  var state = { auto: false, length: "long", ai: true, model: "opus", xp: { facebook: true, youtube: false, unknown: false }, def: "cinematic-real", rotate: true };
  var me = { name: "Sample Admin", email: "admin@example.com", role: "admin", via: "dev" };
  var names = function (a) { return a.map(function (x) { return { id: x.id, name: x.look ? x.name + " \u00b7 " + x.look : x.name, engine: x.engine, look: x.look, lookOf: x.lookOf }; }); };
  var GET = {
    "/api/config": function () { return { devLogin: true }; }, "/api/me": function () { return me; },
    "/api/overview": function () { return { slotPlan: slotPlan, reelStyle: { id: state.def, name: "Cinematic Real", engine: "blender", rotate: state.rotate }, crosspost: state.xp, queue: queueItems.filter(function (x) { return !x.used; }),
      alerts: alerts.open, schedule: schedule, reels: reels, brand: "RXT Financial Health Clinic", handle: "@rxt.sample", published: published, latest: latest, autoPublish: state.auto, reelModel: state.model, reelLength: state.length, aiLabel: { on: state.ai, unknown: false }, claudeBudget: Object.assign({}, budget), spareReels: { ready: 2, of: 3 }, runs: runs, liveEnabled: true, repo: "realharish2010-gif/rxt", branch: "main" }; },
    "/api/posts": function () { return { published: published, latest: latest, history: [], insights: insights, folders: folders, rawBase: RAW }; },
    "/api/live": function () { return { enabled: true, account: { followers_count: 1294 }, posts: {} }; },
    "/api/docs": function () { return { weekly: [dayAgo(1) + ".md", dayAgo(8) + ".md", dayAgo(15) + ".md"] }; },
    "/api/doc": function () { return { name: "weekly", path: "", text: report }; },
    "/api/runs": function () { return { runs: runs }; }, "/api/run": function (q) { return jobs(q.get("id")); },
    "/api/alerts": function () { return { enabled: true, tokens: { dashboard: new Date(now + 40 * DAY).toISOString() }, open: alerts.open, closed: alerts.closed }; },
    "/api/audit": function () { return { entries: audit, cursor: null }; },
    "/api/queue": function () { return { slotPlan: slotPlan, items: queueItems, schedule: schedule, captionFooter: "Educational content only. This is not personalised financial advice.", published: published, latest: latest, rawBase: RAW }; },
    "/api/slots": function () { return { slotPlan: slotPlan, schedule: schedule, reels: reels, published: published, today: today, genres: names(genres), styles: names(styles), defaultStyle: state.def, rotate: state.rotate }; },
    "/api/genres": function () { return { genres: genres, slotPlan: slotPlan, schedule: schedule, today: today }; },
    "/api/music": function () { return { tracks: tracks, genres: names(genres), keySet: false }; },
    "/api/styles": function () { return { styles: styles, helpers: helpers, default: state.def, rotate: state.rotate, rotation: styles.filter(function (s) { return !s.lookOf; }).map(function (s) { return s.id; }), genres: names(genres), genreStyles: genreStyles, slotPlan: slotPlan, schedule: schedule, today: today, repo: "realharish2010-gif/rxt", branch: "main" }; },
    "/api/facebook": function () { return { enabled: true, fetched_at: iso(now - 6e5), errors: [], reels: all.filter(function (x) { return x.p.format === "reel"; }).slice(0, 6).map(function (x) { return { posted_at: x.p.at, topic: x.p.topic, link: "", metrics: { plays: Math.round(x.m.views * 0.3), reach: Math.round(x.m.reach * 0.3), avg_watch_ms: 5200, reactions: 4, comments: 1, shares: 2 } }; }) }; },
    "/api/intel": function (q) { return INTEL[q.get("part") || "analytics"]; }
  };
  var log = function (a, det) { audit.unshift({ at: new Date().toISOString(), action: a, details: det || {}, name: me.name, who: me.email, role: me.role }); };
  var start = function (wf, det) { var r = { id: ++runId, workflow: wf, name: wf, title: wf, event: "workflow_dispatch", status: "in_progress", conclusion: null, created_at: new Date().toISOString(), started_at: new Date().toISOString(), updated_at: new Date().toISOString(), url: "#" }; runs.unshift(r);
    setTimeout(function () { r.status = "completed"; r.conclusion = "success"; r.updated_at = new Date().toISOString(); if (wf === "publish") latest.posted = true; }, 26000); return { ok: true, run: { id: r.id }, started_at: r.created_at }; };
  var POST = {
    "/api/auth/dev": function () { return me; }, "/api/auth/logout": function () { return { ok: true }; },
    "/api/autopublish": function (b) { state.auto = b.enabled; log(b.enabled ? "switched to auto-publish" : "switched to manual approval"); return { ok: true }; },
    "/api/reelmodel": function (b) { state.model = b.model; log("set Reels to " + b.model + " first"); return { ok: true }; },
    "/api/reellength": function (b) { state.length = b.length; log("set new Reels to " + b.length); return { ok: true }; },
    "/api/ailabel": function (b) { state.ai = b.enabled; log(b.enabled ? "turned the AI label on" : "turned the AI label off"); return { ok: true }; },
    "/api/claudebudget": function (b) { if (Q.has("failsave")) throw new Error("GitHub did not answer. Try again in a moment."); budget.usd = b.usd; log("set the weekly Claude budget to $" + b.usd); return { ok: true }; },
    "/api/crosspost": function (b) { state.xp = Object.assign({}, state.xp); state.xp[b.network] = b.enabled; return { ok: true }; },
    "/api/trigger": function (b) { log("started a post", b); return start("calendar"); }, "/api/publish": function () { log("published the draft", { topic: latest.topic }); return start("publish"); }, "/api/health": function () { log("ran the health check"); return start("health"); },
    "/api/draft/posted": function () { latest.posted = true; return { ok: true }; },
    "/api/alerts/close": function (b) { alerts.open = alerts.open.filter(function (x) { if (x.number !== b.number) return true; x.closed_at = new Date().toISOString(); alerts.closed.unshift(x); return false; }); return { ok: true }; },
    "/api/slots": function (b) { Object.keys(slotPlan.from).forEach(function (d) { if (d > b.start) delete slotPlan.from[d]; }); slotPlan.from[b.start] = b.plan; log("changed the slot plan", { from: b.start, slots: Object.keys(b.plan).join(", ") }); return { ok: true }; },
    "/api/slots/delete": function (b) { delete slotPlan.from[b.start]; return { ok: true }; },
    "/api/genres": function (b) { var g = genres.filter(function (x) { return x.id === b.id; })[0]; if (g) { g.name = b.name; g.prompt = b.prompt; } else genres.push({ id: b.name.toLowerCase().replace(/[^a-z0-9]+/g, "-"), name: b.name, prompt: b.prompt }); return { ok: true }; },
    "/api/genres/delete": function (b) { genres = genres.filter(function (x) { return x.id !== b.id; }); return { ok: true }; },
    "/api/queue/update": function (b) { var x = queueItems.filter(function (q) { return q.id === b.id; })[0]; x.not_before = b.day || x.not_before; x.slot = b.slot || x.slot; if (b.caption) x.caption = b.caption; return { ok: true }; },
    "/api/queue/delete": function (b) { queueItems = queueItems.filter(function (x) { return x.id !== b.id; }); return { ok: true }; },
    "/api/styles/look": function (b) { styles.forEach(function (x) { if ((x.lookOf || x.id) === b.id) x.inUse = x.id === b.look; }); return { ok: true }; },
    "/api/styles/default": function (b) { state.def = b.id; return { ok: true }; }, "/api/styles/rotate": function (b) { state.rotate = b.on; return { ok: true }; }, "/api/styles/genre": function (b) { genreStyles[b.genre] = b.styles; return { ok: true }; }, "/api/helpers/scope": function () { return { ok: true }; },
    "/api/music/update": function (b) { var t = tracks.filter(function (x) { return x.id === b.id; })[0]; Object.assign(t, { title: b.title, genres: b.genres, moods: b.moods, bpm: b.bpm }); return { ok: true }; }
  };
  window.__calls = [];
  var real = window.fetch && window.fetch.bind(window);
  window.fetch = function (url, opts) {
    var u = new URL(String(url), document.baseURI);
    if (u.pathname.indexOf("/api/") < 0) return real(url, opts);
    var path = u.pathname.slice(u.pathname.indexOf("/api/")), method = (opts && opts.method) || "GET";
    window.__calls.push(method + " " + path + u.search);
    return new Promise(function (ok) {
      setTimeout(function () {
        var fn = (method === "GET" ? GET : POST)[path], body, status = 200;
        try { body = fn ? fn(method === "GET" ? u.searchParams : JSON.parse((opts && opts.body) || "{}")) : null; } catch (e) { body = { error: String(e) }; status = 500; }
        if (!body) { status = 404; body = { error: "This is a preview with sample data, so this part is switched off." }; }
        var text = JSON.stringify(body);
        ok({ ok: status < 400, status: status, headers: new Headers(), json: function () { return Promise.resolve(JSON.parse(text)); }, text: function () { return Promise.resolve(text); } });
      }, LAT);
    });
  };
  if (!/^#\//.test(location.hash) && !(Q.has("landing") || window.__LAND)) { var h0 = "#/" + (window.__R !== undefined ? window.__R : (Q.get("r") || "")); try { history.replaceState(null, "", location.search + h0); } catch (e) { location.hash = h0; } }
  if ((Q.has("landing") || window.__LAND)) { GET["/api/me"] = function () { return null; }; try { localStorage.removeItem("rxt-me"); } catch (e) {} }
  try { localStorage.setItem("rxt-me", JSON.stringify(me)); } catch (e) {}   // open on the signed-in pages
})();
