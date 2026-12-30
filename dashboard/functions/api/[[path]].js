// The dashboard's backend: one Cloudflare Pages Function that answers every /api/* request.
// It holds the GitHub token (and the optional Instagram token) so they never reach a browser.
import {
  COOKIE, can, cookieHeader, cookies, githubEnabled, githubIdentity, makeSession, randomState,
  readSession, roleFor, verifyGoogle,
} from "../../lib/auth.js";
import {
  EXPIRY_VAR, fileAt, GENRE_DIR, GENRE_ID, MUSIC_DIR, MUSIC_ID, musicAt, GitHubError, HELPER_DIR, PLACE_ID, SKILL_ID, STYLE_DIR, frontMatter, setFront, skillTitle, skillsAt, alerts, branch, closeIssue, commit, dispatch, file, genreFile, genresAt, gh, queueAt, repo, runs, setVariable, slotPlanAt,
  syncTokenExpiry, tokenExpiry, tree, uploadBlob, variable,
} from "../../lib/github.js";

import { clearTrigger, markTriggered, recent, record, recentlyTriggered } from "../../lib/audit.js";

// helpers every Reel needs whatever the dashboard says (the money-claims rules and the shared
// cinematography and set library helpers; styles.REQUIRED)
const REQUIRED_HELPERS = ["rxt-rules", "cinematography", "set-library"];

// The week's Claude budget in dollars (Harish, 2026-12-28), repo variable CLAUDE_WEEKLY_BUDGET; until it is set,
// config.json counts. The ends are the same in claude_budget.py.
const BUDGET = { min: 20, max: 125, step: 5 };

const SLOTS = ["next", "morning", "midday", "evening"]; // the choices calendar.yml accepts
const FORMATS = ["auto", "reel", "carousel"];

// Our own posts waiting for a slot (queue/ in the repo, posted by queued.py in the bot).
const KINDS = { reel: [1, 1], image: [1, 1], carousel: [2, 10] }; // how many files each kind takes
const ANGLES = ["educational", "promotional", "trend-tied", "general trends"];
// The slot plan (queue/days.json): per slot "auto" (the bot decides) or a fixed choice.
const PLAN_FORMATS = ["auto", "reel", "carousel"];
const PLAN_TYPES = ["auto", ...ANGLES];
const VIDEO_EXT = ["mp4", "mov", "m4v"];
const IMAGE_EXT = ["jpg", "jpeg", "png", "webp"];
const MAX_UPLOAD = 98 * 1024 * 1024; // one file, base64 included; Cloudflare's free plan takes 100 MB per request

// {genre id: [style ids]} from styles.json, for styles that still exist (styles.py genre_styles). The file
// holds one id, or a list when the genre shuffles between several.
function genreStyles(sk) {
  const m = (sk.settings && sk.settings.genre_styles) || {};
  const ids = sk.styles.filter((x) => !x.lookOf).map((x) => x.id);
  return Object.fromEntries(Object.entries(typeof m === "object" ? m : {})
    .map(([g, v]) => [g, ids.filter((x) => (Array.isArray(v) ? v : [v]).includes(x))]).filter(([, v]) => v.length));
}

function json(data, status = 200, headers = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...headers },
  });
}

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function isLocal(url) {
  return ["localhost", "127.0.0.1"].includes(url.hostname);
}

async function body(request) {
  try {
    return await request.json();
  } catch {
    throw new HttpError(400, "expected a JSON body");
  }
}

// ---------------------------------------------------------------- routes

const routes = {
  // Public: what the sign-in page needs to show its buttons.
  "GET /api/config": async ({ env, url }) => json({
    googleClientId: env.GOOGLE_CLIENT_ID || "",
    github: githubEnabled(env),
    devLogin: !!(env.DEV_LOGIN && isLocal(url)),
    repo: repo(env),
    branch: branch(env),
  }),

  "POST /api/auth/google": async ({ env, request, url }) => {
    const { credential } = await body(request);
    let identity;
    try {
      identity = await verifyGoogle(env, credential);
    } catch (e) {
      throw new HttpError(401, `Google sign-in failed: ${e.message}`);
    }
    return signIn(env, url, identity);
  },

  // Local testing only: DEV_LOGIN=email in .dev.vars, and only on localhost.
  "POST /api/auth/dev": async ({ env, url }) => {
    if (!env.DEV_LOGIN || !isLocal(url)) throw new HttpError(404, "not found");
    return signIn(env, url, { email: env.DEV_LOGIN.toLowerCase(), name: "Local tester", via: "dev" });
  },

  "GET /api/auth/github": async ({ env, url }) => {
    if (!githubEnabled(env)) throw new HttpError(404, "GitHub sign-in is not set up");
    const state = randomState();
    const to = new URL("https://github.com/login/oauth/authorize");
    to.searchParams.set("client_id", env.GITHUB_OAUTH_CLIENT_ID);
    to.searchParams.set("redirect_uri", `${url.origin}/api/auth/github/callback`);
    to.searchParams.set("scope", "read:user user:email");
    to.searchParams.set("state", state);
    to.searchParams.set("allow_signup", "false");
    return new Response(null, {
      status: 302,
      headers: { Location: to.toString(), "Set-Cookie": cookieHeader("rxt_oauth_state", state, { maxAge: 600, secure: !isLocal(url) }) },
    });
  },

  "GET /api/auth/github/callback": async ({ env, request, url }) => {
    const state = url.searchParams.get("state");
    if (!state || state !== cookies(request).rxt_oauth_state) return redirectHome("GitHub sign-in expired, please try again");
    let identity;
    try {
      identity = await githubIdentity(env, url.searchParams.get("code"));
    } catch (e) {
      return redirectHome(e.message);
    }
    if (!roleFor(env, identity)) {
      await record(env, identity, "sign-in refused", { reason: "not on the allowlist" });
      return redirectHome(`${identity.github} is not on the dashboard's allowlist`);
    }
    const s = await makeSession(env, identity);
    await record(env, { ...identity, role: roleFor(env, identity) }, "signed in");
    const h = new Headers({ Location: "/" });
    h.append("Set-Cookie", cookieHeader(COOKIE, s.value, { maxAge: s.maxAge, secure: !isLocal(url) }));
    h.append("Set-Cookie", cookieHeader("rxt_oauth_state", "", { maxAge: 0, secure: !isLocal(url) }));
    return new Response(null, { status: 302, headers: h });
  },

  "POST /api/auth/logout": async ({ url }) =>
    json({ ok: true }, 200, { "Set-Cookie": cookieHeader(COOKIE, "", { maxAge: 0, secure: !isLocal(url) }) }),

  "GET /api/me": async ({ session }) => json(publicSession(session)),

  // Everything the home page needs in one call.
  "GET /api/overview": async ({ env }) => {
    const [config, published, latest, autoPublish, reelModel, reelLength, aiLabel, reserve, cal, pub, weekly, health, alertList, queue, slotPlan, reelStyle, postFacebook, postYoutube, budgetSet, reelUse, intelUse, rejected] = await Promise.all([
      file(env, "config.json", { json: true, fallback: {} }),
      file(env, "posts/published.json", { json: true, fallback: [] }),
      file(env, "posts/latest.json", { json: true, fallback: null }),
      variable(env, "AUTO_PUBLISH"),
      variable(env, "REEL_MODEL").catch(() => null),
      variable(env, "REEL_LENGTH").catch(() => null),
      variable(env, "AI_LABEL").catch(() => undefined), // undefined = could not read; null = never set (on)
      file(env, "queue/reserve.json", { json: true, fallback: [] }).catch(() => []),
      runs(env, "calendar", 20),
      runs(env, "publish", 8),
      runs(env, "weekly", 4),
      runs(env, "health", 3).catch(() => []),
      alertsOrNull(env),
      queueAt(env).catch(() => null),
      slotPlanAt(env).catch(() => ({})),
      defaultStyle(env).catch(() => null),
      variable(env, "POST_FACEBOOK").catch(() => undefined), // undefined = could not read; null = never set (off)
      variable(env, "POST_YOUTUBE").catch(() => undefined),
      variable(env, "CLAUDE_WEEKLY_BUDGET").catch(() => undefined), // undefined = could not read; null = never set
      file(env, "claude_usage.json", { json: true, fallback: [] }).catch(() => null),
      file(env, "analytics/intel/claude_usage.json", { json: true, fallback: {} }).catch(() => null),
      file(env, REJECTED, { json: true, fallback: [] }).catch(() => []),
    ]);
    return json({
      slotPlan, reelStyle, crosspost: { facebook: isTrue(postFacebook), youtube: isTrue(postYoutube), unknown: postFacebook === undefined || postYoutube === undefined },
      queue: queue ? withUsed(queue).filter((x) => !x.used).map(({ id, kind, slot, not_before, topic, trial }) => ({ id, kind, slot, not_before, topic, trial })) : [],
      alerts: alertList ? alertList.open.map(({ number, title, url, updated_at }) => ({ number, title, url, updated_at })) : null,
      schedule: config.schedule || {}, reels: config.reels || {}, brand: config.brand, handle: config.handle,
      published, latest: latest && slimLatest(latest), autoPublish: autoPublish === "true", autoPublishRaw: autoPublish,
      reelModel: reelModel === "sonnet" ? "sonnet" : "opus",
      reelLength: String(reelLength || config.reels?.length || "").trim().toLowerCase() === "short" ? "short" : "long",
      aiLabel: { on: String(aiLabel ?? "").trim().toLowerCase() !== "false", unknown: aiLabel === undefined },
      claudeBudget: claudeBudget(config, budgetSet, reelUse, intelUse),
      rejectedReels: rejectedList(rejected).filter((x) => x.video).length,
      spareReels: { ready: spareReady(reserve), of: config.reels?.reserve ?? 3 },
      runs: [...cal, ...pub, ...weekly, ...health].sort((a, b) => b.created_at.localeCompare(a.created_at)),
      liveEnabled: liveEnabled(env), repo: repo(env), branch: branch(env),
    });
  },

  "GET /api/posts": async ({ env }) => {
    const [published, latest, history, insights, files, rejected, making] = await Promise.all([
      file(env, "posts/published.json", { json: true, fallback: [] }),
      file(env, "posts/latest.json", { json: true, fallback: null }),
      file(env, "history.json", { json: true, fallback: [] }),
      file(env, "analytics/insights.json", { json: true, fallback: {} }),
      tree(env),
      file(env, REJECTED, { json: true, fallback: [] }).catch(() => []),
      runs(env, "rejected", 10).catch(() => []),
    ]);
    const busy = making.filter((r) => r.status !== "completed").map((r) => r.title || "").join(" ");
    const folders = {};
    for (const f of files) {
      const m = /^posts\/([^/]+)\/([^/]+)$/.exec(f.path);
      if (m && f.type === "blob") (folders[m[1]] ||= []).push(m[2]);
    }
    return json({
      published, latest: latest && slimLatest(latest), history: history.slice(-200), insights, folders,
      rejected: rejectedList(rejected).map((x) => ({
        ...slimLatest(x.post), folder: x.id, run_id: x.video ? String(x.video.run_id) : null,
        rejected: { at: x.at, by: x.by, problems: x.problems || [], video: !!x.video, failed: x.failed || null, making: !x.video && busy.includes(x.id),
          until: new Date(Date.parse(x.video ? x.video.at : x.at) + REJECTED_DAYS * 864e5).toISOString() },
      })).reverse(),
      rawBase: `https://raw.githubusercontent.com/${repo(env)}/${branch(env)}/`,
    });
  },

  "GET /api/analytics": async ({ env }) => {
    const [insights, published, config] = await Promise.all([
      file(env, "analytics/insights.json", { json: true, fallback: {} }),
      file(env, "posts/published.json", { json: true, fallback: [] }),
      file(env, "config.json", { json: true, fallback: {} }),
    ]);
    return json({ insights, published, learning: config.learning || {}, schedule: config.schedule || {}, liveEnabled: liveEnabled(env) });
  },

  // The intelligence layer (bot's intel/ folder, data in analytics/intel/): analytics, learning and
  // Instagram trend research. Read-only; everything is computed by the bot, nothing here calls Instagram.
  "GET /api/intel": async ({ env, url }) => {
    const part = url.searchParams.get("part") || "analytics";
    const f = (name, fallback = {}) => file(env, `analytics/intel/${name}`, { json: true, fallback, ttl: 60 });
    // freshness is optional metadata: if it can't be read, the page still shows its data
    const freshness = await f("freshness.json").catch(() => ({ unavailable: true }));
    if (part === "analytics") {
      const [analysis, content, snapshots, viral, openings, config] = await Promise.all([
        f("analysis.json"), f("content.json"), f("snapshots.json"), f("viral_trend.json").catch(() => ({})), f("openings.json").catch(() => ({})), file(env, "config.json", { json: true, fallback: {} }),
      ]);
      return json({ analysis, content: content.posts || {}, snapshots: snapshots.posts || {}, viral, openings, freshness, schedule: config.schedule || {} });
    }
    if (part === "learning") {
      const [strategy, beliefs, decisions, files, camera] = await Promise.all([
        f("learning/strategy.json"), f("learning/beliefs.json"),
        file(env, "analytics/intel/learning/decisions.jsonl", { fallback: "", ttl: 60 }), tree(env), f("learning/camera.json"),
      ]);
      const list = String(decisions || "").split("\n").map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
      const reports = files.filter((x) => /^analytics\/intel\/reports\/[\w.-]+\.md$/.test(x.path)).map((x) => x.path.split("/").pop()).sort().reverse();
      return json({ strategy, beliefs, decisions: list.slice(-200).reverse(), reports, camera, freshness });
    }
    if (part === "trends") {
      const [patterns, opportunities, results, live] = await Promise.all([f("patterns.json"), f("trends/opportunities.json"), f("pattern_results.json"), f("trends/live.json")]);
      return json({ patterns, opportunities: opportunities.items || [], results, live: { trends: live.trends || {}, updated: live.updated || null }, freshness });
    }
    throw new HttpError(400, "unknown part");
  },

  // Live follower count (only if IG_TOKEN and IG_USER_ID are set). One Instagram call at most every
  // 30 minutes per server instance; per-post numbers come from the bot's 3-day measurements instead,
  // to keep Instagram traffic low (Harish asked, 2026-11-27).
  "GET /api/live": async ({ env }) => {
    if (!liveEnabled(env)) return json({ enabled: false, posts: {} });
    return json(await liveNumbers(env));
  },

  // Facebook Page Reels (cross-posted by crosspost.py): live numbers to look at only. Harish
  // (2026-12-20): shown on Analytics, never fed into the bot's learning or intelligence.
  "GET /api/facebook": async ({ env }) => {
    if (!(env.FB_PAGE_TOKEN || env.IG_TOKEN)) return json({ enabled: false, reels: [] });
    const published = await file(env, "posts/published.json", { json: true, fallback: [] });
    return json(await facebookNumbers(env, Array.isArray(published) ? published : []));
  },

  "GET /api/docs": async ({ env }) => {
    const files = await tree(env);
    const weekly = files.filter((f) => /^analytics\/weekly\/[^/]+\.md$/.test(f.path)).map((f) => f.path.split("/").pop()).sort().reverse();
    return json({ weekly });
  },

  "GET /api/doc": async ({ env, url }) => {
    const name = url.searchParams.get("name") || "";
    const paths = { report: "analytics/report.md", trends: "analytics/trends.md" };
    let path = paths[name];
    if (!path && /^weekly\/[\w.-]+\.md$/.test(name)) path = `analytics/${name}`;
    if (!path && /^intel\/[\w.-]+\.md$/.test(name)) path = `analytics/intel/reports/${name.slice(6)}`;
    if (!path && name === "intel-analysis") path = "analytics/intel/analysis.md";
    if (!path) throw new HttpError(400, "unknown document");
    const text = await file(env, path, { fallback: null, ttl: 60 });
    if (text === null) throw new HttpError(404, "that page has not been written yet");
    return json({ name, path, text });
  },

  "GET /api/runs": async ({ env }) => {
    const all = await Promise.all([runs(env, "calendar", 30), runs(env, "publish", 15), runs(env, "weekly", 8),
      runs(env, "health", 8).catch(() => [])]);
    return json({ runs: all.flat().sort((a, b) => b.created_at.localeCompare(a.created_at)) });
  },

  "GET /api/run": async ({ env, url }) => {
    const id = url.searchParams.get("id");
    if (!/^\d+$/.test(id || "")) throw new HttpError(400, "bad run id");
    const r = await gh(env, `/repos/${repo(env)}/actions/runs/${id}/jobs`, { ttl: 5 });
    return json({
      jobs: (r.jobs || []).map((j) => ({
        name: j.name, status: j.status, conclusion: j.conclusion, url: j.html_url,
        steps: (j.steps || []).map((s) => ({ name: s.name, status: s.status, conclusion: s.conclusion, started_at: s.started_at, completed_at: s.completed_at })),
      })),
    });
  },

  // Streams a Reel's MP4 (zipped, as GitHub stores it) so the browser can play it.
  "GET /api/reel": async ({ env, url }) => {
    const runId = url.searchParams.get("run_id");
    const folder = url.searchParams.get("folder");
    const art = await findReelArtifact(env, runId, folder);
    if (!art) throw new HttpError(404, "the Reel video is not available (GitHub keeps it for 30 days)");
    const r = await fetch(`${env.GITHUB_API || "https://api.github.com"}/repos/${repo(env)}/actions/artifacts/${art.id}/zip`, {
      headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, "User-Agent": "rxt-dashboard", Accept: "application/vnd.github+json" },
      redirect: "manual",
    });
    const loc = r.headers.get("Location");
    if (!loc) throw new HttpError(502, `GitHub did not give a download link (${r.status})`);
    const zip = await fetch(loc);
    if (!zip.ok) throw new HttpError(502, "could not download the Reel from GitHub");
    return new Response(zip.body, { headers: { "Content-Type": "application/zip", "Cache-Control": "private, max-age=3600" } });
  },

  // The bot's failure alerts (GitHub issues labelled bot-alert). null = the token cannot read issues.
  "GET /api/alerts": async ({ env }) => {
    const [a, saved] = await Promise.all([alertsOrNull(env), variable(env, EXPIRY_VAR).catch(() => null)]);
    const tokens = { dashboard: tokenExpiry() || saved || null };
    return json(a ? { ...a, enabled: true, tokens } : { enabled: false, open: [], closed: [], tokens });
  },

  "GET /api/audit": async ({ env, url }) => json(await recent(env, 100, url.searchParams.get("cursor") || undefined)),

  // ------------------------------------------------------------ actions

  "POST /api/trigger": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const slot = SLOTS.includes(b.slot) ? b.slot : "next";
    const format = FORMATS.includes(b.format) ? b.format : "auto";
    const force = b.force === true;
    const genre = GENRE_ID.test(String(b.genre || "")) ? String(b.genre) : "auto";  // Reel genre, see genres.py
    const style = SKILL_ID.test(String(b.style || "")) ? String(b.style) : "auto";  // Reel visual style, see styles.py
    // "Remake in another style" (Posts): the earlier Reel's posts/ folder
    const restyle = /^\d{4}-\d{2}-\d{2}_\d{6}$/.test(String(b.restyle || "")) ? String(b.restyle) : "";
    if (b.restyle && !restyle) throw new HttpError(400, "that Reel can't be remade (no posts folder)");
    if (restyle && style === "auto") throw new HttpError(400, "choose the style to remake it in");
    if (restyle && !(await file(env, `posts/${restyle}/meta.json`, { ttl: 0 }))) throw new HttpError(400, "that Reel's story (posts/" + restyle + "/meta.json) is gone, so it can't be remade");
    // "Make this Reel" on Analytics > Trends: a Reel built on one open Instagram format opportunity (intel/trends_ig.py)
    const opportunity = /^[a-z0-9][a-z0-9-]{0,100}-\d{8}$/.test(String(b.opportunity || "")) ? String(b.opportunity) : "";
    if (b.opportunity && !opportunity) throw new HttpError(400, "that isn't a Reel opportunity id");
    if (opportunity && restyle) throw new HttpError(400, "pick either a remake or a trend opportunity, not both");
    if (opportunity) {
      const opps = await file(env, "analytics/intel/trends/opportunities.json", { json: true, fallback: {}, ttl: 0 });
      const o = (opps.items || []).find((x) => x.id === opportunity);
      if (!o) throw new HttpError(400, "that Reel opportunity is gone; reload the Trends page");
      if (o.status !== "new") throw new HttpError(409, `that Reel opportunity was already ${o.status === "used" ? "used" : "retired (" + o.status + ")"}; reload the Trends page`);
    }
    // "Make a Reel here" on the Places page (Harish, 2026-12-30): a Reel that happens in one ready-made place, in that place's style
    const place = PLACE_ID.test(String(b.place || "")) ? String(b.place) : "";
    if (b.place && !place) throw new HttpError(400, "that isn't a place");
    if (place && (restyle || opportunity)) throw new HttpError(400, "pick only one: a remake, a trend opportunity or a place");
    const there = place && (await file(env, `${STYLE_DIR}/photorealism/places/${place}/place.json`, { json: true, ttl: 0 }));
    if (place && !there) throw new HttpError(400, "that place is gone; reload the Places page");
    if (await recentlyTriggered(env, "calendar")) throw new HttpError(409, "a post was started less than 90 seconds ago; check Runs before starting another");
    await markTriggered(env, "calendar", 90);
    let run;
    try {
      run = await dispatch(env, "calendar", { slot, format: restyle || opportunity || place ? "reel" : format, force: String(force), genre, style, restyle,
        ...(opportunity ? { opportunity } : {}), ...(place ? { place } : {}) });
    } catch (e) {
      await clearTrigger(env, "calendar");
      throw e;
    }
    await record(env, session, restyle ? "remade a Reel in another style" : opportunity ? "started a Reel from a trend opportunity" : place ? "started a Reel in a picked place" : "started a post",
      { slot, format: opportunity || place ? "reel" : format, force, genre, style, restyle, opportunity, place: there ? there.title : "", run: run?.id ? String(run.id) : "" });
    return json({ ok: true, run, started_at: new Date().toISOString() });
  },

  "POST /api/publish": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const latest = await file(env, "posts/latest.json", { json: true, ttl: 0 });
    if (!latest || latest.posted) throw new HttpError(409, "there is no draft waiting to be published");
    // Harish (2026-12-15): publish only the exact draft that was on screen. If a newer post replaced
    // it, post nothing and hand the new draft back so the page can show it for a fresh look.
    const folder = typeof b.folder === "string" ? b.folder : "";
    if (!folder) throw new HttpError(409, "this page is out of date; reload it and check the draft again");
    if (latest.folder !== folder) {
      return json({ error: "a newer draft replaced the one you were looking at, so nothing was posted. Check the new one first.",
        changed: true, latest: slimLatest(latest) }, 409);
    }
    if (await recentlyTriggered(env, "publish")) throw new HttpError(409, "publishing was started less than 90 seconds ago");
    await markTriggered(env, "publish", 90);
    let run;
    try {
      run = await dispatch(env, "publish", { force: String(b.force === true), folder });
    } catch (e) {
      await clearTrigger(env, "publish");
      throw e;
    }
    await record(env, session, "published the draft", { topic: latest.topic, slot: latest.slot || "", folder, force: b.force === true, run: run?.id ? String(run.id) : "" });
    return json({ ok: true, run, started_at: new Date().toISOString() });
  },

  // Rejected Reels (rejected.py; Harish, 2026-12-28): publish one after watching it, make its video, or
  // take it off the list.
  "POST /api/rejected": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const id = String(b.id || "");
    const items = rejectedList(await file(env, REJECTED, { json: true, fallback: [], ttl: 0 }));
    const item = items.find((x) => x.id === id);
    if (!item) throw new HttpError(409, "that Reel is not on the list any more; reload the page");
    if (b.do === "remove") {
      await commit(env, async (head) => {
        const now = await fileAt(env, REJECTED, head, []);
        return { message: `Rejected Reel removed: ${id} (by ${session.name || session.email || session.github} on the dashboard)`,
          entries: [{ path: REJECTED, content: JSON.stringify(now.filter((x) => x.id !== id), null, 2) + "\n" }] };
      });
      await record(env, session, "removed a rejected Reel", { topic: item.post.topic, folder: id });
      return json({ ok: true });
    }
    if (b.do !== "publish" && b.do !== "video") throw new HttpError(400, "unknown action");
    const publish = b.do === "publish";
    if (publish) {
      if (!item.video) throw new HttpError(409, "this Reel has no video yet");
      const latest = await file(env, "posts/latest.json", { json: true, ttl: 0 });
      if (latest && !latest.posted && !latest.blocked?.refused) {
        throw new HttpError(409, `another post is waiting to be published ("${latest.topic}"). Publish it or mark it as posted on the Overview first`);
      }
    } else if (item.video) throw new HttpError(409, "this Reel's video is already there; reload the page");
    const lock = publish ? "publish" : `rejected-${id}`;
    if (await recentlyTriggered(env, lock)) throw new HttpError(409, "this was started less than 90 seconds ago");
    await markTriggered(env, lock, 90);
    let run;
    try {
      run = publish ? await dispatch(env, "publish", { rejected: id }) : await dispatch(env, "rejected", { folder: id });
    } catch (e) {
      await clearTrigger(env, lock);
      throw e;
    }
    await record(env, session, publish ? "published a rejected Reel" : "started a rejected Reel's video",
      { topic: item.post.topic, folder: id, run: run?.id ? String(run.id) : "" });
    return json({ ok: true, run, started_at: new Date().toISOString() });
  },

  // Harish (2026-12-08): the waiting post was put on Instagram by hand, so the bot must never post it.
  // Marks posts/latest.json posted and logs it in posts/published.json (no media id: the bot's
  // measuring matches it to the Instagram post by time, so press this soon after posting).
  "POST /api/draft/posted": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    let topic = "";
    await commit(env, async (head) => {
      const latest = await fileAt(env, "posts/latest.json", head, null);
      if (!latest || latest.posted) throw new HttpError(409, "there is no draft waiting: it may have just been posted");
      if (b.folder && latest.folder && b.folder !== latest.folder) throw new HttpError(409, "the waiting draft changed; reload the page");
      const log = await fileAt(env, "posts/published.json", head, []);
      const now = new Date();
      const config = await fileAt(env, "config.json", head, {});
      const entry = { day: now.toISOString().slice(0, 10), folder: latest.folder || latest.day, topic: latest.topic, template: latest.template ?? null };
      for (const k of LOG_TAGS) if (latest[k]) entry[k] = latest[k];
      Object.assign(entry, { local_day: ownDay(latest, config.schedule), media_id: null, forced: false, by_hand: true,
        ...(latest.run_id ? { run_id: String(latest.run_id) } : {}), at: now.toISOString().replace(/\.\d+Z$/, "+00:00") });
      topic = latest.topic;
      const marked = { ...latest, posted: true, posted_by_hand: { at: entry.at, by: session.name || session.email || session.github || "" } };
      return {
        message: `Mark posted by hand: ${latest.topic} (set by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [
          { path: "posts/latest.json", content: JSON.stringify(marked, null, 2) + "\n" },
          { path: "posts/published.json", content: JSON.stringify([...(Array.isArray(log) ? log : []), entry].slice(-200), null, 2) + "\n" },
        ],
      };
    });
    await record(env, session, "marked the draft as posted", { topic });
    return json({ ok: true });
  },

  "POST /api/health": async ({ env, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    if (await recentlyTriggered(env, "health")) throw new HttpError(409, "a health check was started less than 90 seconds ago");
    await markTriggered(env, "health", 90);
    let run;
    try {
      run = await dispatch(env, "health", {});
    } catch (e) {
      await clearTrigger(env, "health");
      throw e;
    }
    await record(env, session, "ran the health check", { run: run?.id ? String(run.id) : "" });
    return json({ ok: true, run, started_at: new Date().toISOString() });
  },

  "POST /api/alerts/close": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const { number } = await body(request);
    if (!Number.isInteger(number) || number < 1) throw new HttpError(400, "bad alert number");
    const a = await alertsOrNull(env);
    const issue = a && a.open.find((i) => i.number === number);
    if (!issue) throw new HttpError(404, "that alert is not open (or not a bot alert)");
    try {
      await closeIssue(env, number, `Marked as fixed from the dashboard by ${session.name || session.email}.`);
    } catch (e) {
      if (e.status === 403 || e.status === 404) throw new HttpError(403, "the dashboard's GitHub token needs Issues: Read and write to close alerts (see the setup guide)");
      throw e;
    }
    await record(env, session, "marked an alert fixed", { title: issue.title, issue: String(number) });
    return json({ ok: true });
  },

  // ------------------------------------------------------------ the upload queue

  "GET /api/queue": async ({ env }) => {
    const [q, config, published, latest, slotPlan] = await Promise.all([
      queueAt(env),
      file(env, "config.json", { json: true, fallback: {} }),
      file(env, "posts/published.json", { json: true, fallback: [] }),
      file(env, "posts/latest.json", { json: true, fallback: null }),
      slotPlanAt(env).catch(() => ({})),
    ]);
    return json({
      slotPlan, items: withUsed(q), schedule: config.schedule || {}, captionFooter: config.caption_footer || "",
      published: published.slice(-60), latest: latest && slimLatest(latest),
      rawBase: `https://raw.githubusercontent.com/${repo(env)}/${branch(env)}/`,
    });
  },

  // Step 1 of an upload: one file, stored in the repo as a git blob (see uploadBlob).
  "POST /api/queue/file": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    if (!/^application\/json/.test(request.headers.get("Content-Type") || "")) throw new HttpError(400, "expected a JSON body");
    const size = Number(request.headers.get("Content-Length") || 0);
    if (!size) throw new HttpError(411, "the upload needs a Content-Length");
    if (size > MAX_UPLOAD) throw new HttpError(413, "that file is too big to upload (about 70 MB at most)");
    return json({ sha: await uploadBlob(env, request) });
  },

  // Step 2: the entry itself, committed with its files in one go.
  "POST /api/queue": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const config = await file(env, "config.json", { json: true, fallback: {} });
    const entry = checkEntry(b, config);
    if (!KINDS[b.kind]) throw new HttpError(400, "choose a Reel, a photo or a carousel");
    const [min, max] = KINDS[b.kind];
    const files = Array.isArray(b.files) ? b.files : [];
    if (files.length < min || files.length > max) {
      throw new HttpError(400, b.kind === "carousel" ? "a carousel takes 2 to 10 pictures" : `a ${b.kind === "reel" ? "Reel takes one video" : "photo post takes one picture"}`);
    }
    const id = `${entry.not_before}-${entry.slot}-${crypto.randomUUID().slice(0, 6)}`;
    const media = files.map((f, i) => {
      const ext = String(f.name || "").toLowerCase().split(".").pop();
      const ok = b.kind === "reel" ? VIDEO_EXT : IMAGE_EXT;
      if (!ok.includes(ext)) throw new HttpError(400, `${f.name || "a file"} is not a ${b.kind === "reel" ? "MP4 or MOV video" : "JPG, PNG or WebP picture"}`);
      if (!/^[0-9a-f]{40}$/.test(f.sha || "")) throw new HttpError(400, "a file was not uploaded; please try again");
      return { path: `queue/media/${id}/${i + 1}.${ext === "jpeg" ? "jpg" : ext}`, sha: f.sha };
    });
    const item = {
      id, kind: b.kind, media: media.map((m) => m.path), ...entry,
      ...(b.kind === "reel" ? { cover_ms: Math.max(0, Math.min(15 * 60e3, Math.round(Number(b.cover_ms) || 1000))) } : {}),
      ...(b.kind === "reel" && trialOf(b.trial) ? { trial: trialOf(b.trial) } : {}),
      source: "upload", added_by: session.name || session.email || session.github, added_at: new Date().toISOString(),
    };
    await commit(env, async (head) => {
      const q = await queueAt(env, head);
      clash(q, item);
      return {
        message: `Queue: ${item.kind} for ${item.not_before} ${item.slot} (added by ${item.added_by} on the dashboard)`,
        entries: [...media, { path: "queue/queue.json", content: JSON.stringify([...q.items, item], null, 2) + "\n" }],
      };
    });
    await record(env, session, "queued a post", { kind: item.kind, day: item.not_before, slot: item.slot, topic: item.topic });
    return json({ ok: true, item });
  },

  // Move an entry to another day or slot, or change its caption (only before it goes out).
  "POST /api/queue/update": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const config = await file(env, "config.json", { json: true, fallback: {} });
    let changed;
    await commit(env, async (head) => {
      const q = await queueAt(env, head);
      const old = q.items.find((x) => x.id === b.id);
      if (!old) throw new HttpError(404, "that post is no longer in the queue");
      if (old.used || q.used[old.id]) throw new HttpError(409, "that post has already been taken by the calendar");
      changed = { ...old, ...checkEntry({ ...old, angle: old.angle || "educational", ...b, day: b.day || old.not_before }, config) };
      if (old.kind === "reel" && b.cover_ms !== undefined) changed.cover_ms = Math.max(0, Math.round(Number(b.cover_ms) || 0));
      if ((old.kind || "reel") === "reel" && b.trial !== undefined) {
        if (trialOf(b.trial)) changed.trial = trialOf(b.trial);
        else delete changed.trial;
      }
      clash(q, changed);
      return {
        message: `Queue: ${old.id} moved or edited (by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [{ path: "queue/queue.json", content: JSON.stringify(q.items.map((x) => (x.id === old.id ? changed : x)), null, 2) + "\n" }],
      };
    });
    await record(env, session, "changed a queued post", { id: changed.id, day: changed.not_before, slot: changed.slot });
    return json({ ok: true, item: changed });
  },

  "POST /api/queue/delete": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const { id } = await body(request);
    let gone;
    await commit(env, async (head) => {
      const q = await queueAt(env, head);
      gone = q.items.find((x) => x.id === id);
      if (!gone) throw new HttpError(404, "that post is no longer in the queue");
      const files = await tree(env, head);
      const media = files.filter((f) => f.type === "blob" && f.path.startsWith(`queue/media/${id}/`));
      return {
        message: `Queue: removed ${id} (by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [...media.map((f) => ({ path: f.path, sha: null })),
          { path: "queue/queue.json", content: JSON.stringify(q.items.filter((x) => x.id !== id), null, 2) + "\n" }],
      };
    });
    await record(env, session, "removed a queued post", { id, topic: gone.topic || "" });
    return json({ ok: true });
  },

  // ------------------------------------------------------------ the slot plan

  // How many slots run each day and what each one posts. A change carries on to every day
  // after it until the next change (Harish, 2026-12-01).
  "GET /api/slots": async ({ env }) => {
    const [config, slotPlan, published, genres, sk] = await Promise.all([
      file(env, "config.json", { json: true, fallback: {} }),
      slotPlanAt(env),
      file(env, "posts/published.json", { json: true, fallback: [] }),
      genresAt(env).catch(() => []),
      skillsAt(env).catch(() => null),
    ]);
    return json({ slotPlan, schedule: config.schedule || {}, reels: config.reels || {}, published: published.slice(-20), today: localToday(config.schedule), genres: genres.map(({ id, name }) => ({ id, name })),
      styles: sk ? sk.styles.map(({ id, label, engine, lookOf, look }) => ({ id, name: label, engine, lookOf, look })) : [], defaultStyle: sk ? sk.lookInUse(sk.default) : null, rotate: sk ? sk.rotate : false });
  },

  "POST /api/slots": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const config = await file(env, "config.json", { json: true, fallback: {} });
    const today = localToday(config.schedule);
    const start = String(b.start || "");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(start) || Number.isNaN(Date.parse(start))) throw new HttpError(400, "choose the day the change starts");
    if (start < today) throw new HttpError(400, "the change can start today at the earliest");
    const plan = checkPlan(b.plan, config, (await genresAt(env)).map((g) => g.id), (await skillsAt(env)).styles.map((x) => x.id));
    let dropped = [];
    await commit(env, async (head) => {
      const data = await slotPlanAt(env, head);
      const from = { ...(data.from || {}) };
      // later changes would undo this one, which carries on from `start`
      dropped = Object.keys(from).filter((d) => d > start);
      dropped.forEach((d) => delete from[d]);
      from[start] = plan;
      // keep the last 120 days of changes (the weekly recap and alerts read past days)
      // (the newest change from before that still says what those days ran, so it stays)
      const old = Object.keys(from).sort().filter((d) => d < addDays(today, -120));
      old.slice(0, -1).forEach((d) => delete from[d]);
      return {
        message: `Slot plan from ${start}: ${Object.keys(plan).join(", ") || "no slots"} (set by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [{ path: "queue/days.json", content: JSON.stringify({ ...data, from: sortKeys(from) }, null, 2) + "\n" }],
      };
    });
    await record(env, session, "changed the slot plan", { from: start, slots: planSummary(plan), replaced: dropped.join(", ") });
    return json({ ok: true, dropped });
  },

  // Cancel a change that has not started yet.
  "POST /api/slots/delete": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const { start } = await body(request);
    const config = await file(env, "config.json", { json: true, fallback: {} });
    if (!(String(start || "") > localToday(config.schedule))) throw new HttpError(400, "only a change that has not started yet can be cancelled");
    await commit(env, async (head) => {
      const data = await slotPlanAt(env, head);
      const from = { ...(data.from || {}) };
      if (!from[start]) throw new HttpError(404, "that change is no longer planned");
      delete from[start];
      return {
        message: `Slot plan: cancelled the change from ${start} (by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [{ path: "queue/days.json", content: JSON.stringify({ ...data, from }, null, 2) + "\n" }],
      };
    });
    await record(env, session, "cancelled a slot plan change", { from: start });
    return json({ ok: true });
  },

  // ------------------------------------------------------------ Reel genres

  // Harish's own kinds of Reel (2026-12-06): a name and a prompt that Claude follows to invent a
  // brand-new Reel. One file each in reel_genres/ (genres.py in the bot).
  "GET /api/genres": async ({ env }) => {
    const [genres, slotPlan, config] = await Promise.all([genresAt(env), slotPlanAt(env), file(env, "config.json", { json: true, fallback: {} })]);
    return json({ genres, slotPlan, schedule: config.schedule || {}, today: localToday(config.schedule) });
  },

  "POST /api/genres": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const name = String(b.name || "").replace(/\s+/g, " ").trim();
    const prompt = String(b.prompt || "").replace(/\r\n/g, "\n").trim();
    if (name.length < 2 || name.length > 60) throw new HttpError(400, "give the genre a name of 2 to 60 characters");
    if (prompt.length < 20) throw new HttpError(400, "write a prompt of at least a sentence or two");
    if (prompt.length > 4000) throw new HttpError(400, "keep the prompt under 4,000 characters");
    const editing = b.id ? String(b.id) : "";
    if (editing && !GENRE_ID.test(editing)) throw new HttpError(400, "bad genre id");
    let id = editing;
    await commit(env, async (head) => {
      const all = await genresAt(env, head);
      if (editing && !all.some((g) => g.id === editing)) throw new HttpError(404, "that genre was deleted; reload the page");
      if (all.some((g) => g.id !== editing && g.name.toLowerCase() === name.toLowerCase())) throw new HttpError(400, `there is already a genre called ${name}`);
      if (!editing) {
        const base = name.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "genre";
        id = base;
        for (let i = 2; all.some((g) => g.id === id); i++) id = `${base}-${i}`;
      }
      return {
        message: `Reel genre ${editing ? "edited" : "added"}: ${name} (by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [{ path: `${GENRE_DIR}/${id}.md`, content: genreFile(name, prompt) }],
      };
    });
    await record(env, session, editing ? "edited a Reel genre" : "added a Reel genre", { id, name });
    return json({ ok: true, id });
  },

  "POST /api/genres/delete": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const id = String((await body(request)).id || "");
    if (!GENRE_ID.test(id)) throw new HttpError(400, "bad genre id");
    let name = id;
    await commit(env, async (head) => {
      const g = (await genresAt(env, head)).find((x) => x.id === id);
      if (!g) throw new HttpError(404, "that genre is already gone");
      name = g.name;
      return {
        message: `Reel genre deleted: ${g.name} (by ${session.name || session.email || session.github} on the dashboard)`,
        entries: [{ path: `${GENRE_DIR}/${id}.md`, sha: null }],
      };
    });
    await record(env, session, "deleted a Reel genre", { id, name });
    return json({ ok: true });
  },

  // ------------------------------------------------------------ Reel music

  // Harish's own tracks (2026-12-08). Each one plays for the genres ticked on it; a Reel in a genre
  // with tracks only uses those (music_library.py). Files are encrypted with MUSIC_KEY because the
  // repo is public: the browser encrypts before upload and decrypts to play, so the server never
  // spends CPU on audio.
  "GET /api/music": async ({ env }) => {
    const [lib, genres] = await Promise.all([musicAt(env), genresAt(env).catch(() => [])]);
    return json({ tracks: lib.tracks, genres: genres.map(({ id, name }) => ({ id, name })), keySet: !!env.MUSIC_KEY });
  },

  // The key that unlocks the tracks, for signed-in people only (needed to listen and to upload).
  "GET /api/music/key": async ({ env }) => {
    if (!env.MUSIC_KEY) throw new HttpError(404, "MUSIC_KEY is not set on the website yet (Cloudflare Pages settings)");
    return json({ key: env.MUSIC_KEY });
  },

  // One track's encrypted file, streamed from GitHub as it is (the browser decrypts it).
  "GET /api/music/file": async ({ env, url }) => {
    const id = url.searchParams.get("id") || "";
    if (!MUSIC_ID.test(id)) throw new HttpError(400, "bad track id");
    const t = (await musicAt(env)).tracks.find((x) => x.id === id);
    if (!t) throw new HttpError(404, "that track is gone; reload the page");
    const r = await fetch(`${env.GITHUB_API || "https://api.github.com"}/repos/${repo(env)}/contents/${MUSIC_DIR}/${encodeURIComponent(t.file)}?ref=${encodeURIComponent(branch(env))}`, {
      headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github.raw", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "rxt-dashboard" },
    });
    if (!r.ok) throw new HttpError(r.status === 404 ? 404 : 502, r.status === 404 ? "that track's file is missing" : `GitHub: ${r.statusText}`);
    return new Response(r.body, { headers: { "Content-Type": "application/octet-stream", "Cache-Control": "private, max-age=3600" } });
  },

  // Add a track: the browser has already encrypted it and uploaded it as a blob (POST /api/queue/file).
  "POST /api/music": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    if (!env.MUSIC_KEY) throw new HttpError(400, "set MUSIC_KEY on the website first, so tracks are stored locked");
    const b = await body(request);
    const t = checkTrack(b);
    const ext = String(b.ext || "").toLowerCase();
    if (!["mp3", "m4a", "wav", "ogg", "aac", "flac"].includes(ext)) throw new HttpError(400, "choose an MP3, M4A, WAV, OGG, AAC or FLAC file");
    if (!/^[0-9a-f]{40}$/.test(String(b.sha || ""))) throw new HttpError(400, "the file was not uploaded; please try again");
    const seconds = Math.round(Number(b.seconds) || 0);
    if (seconds < 5) throw new HttpError(400, "that track is under 5 seconds");
    let id;
    await commit(env, async (head) => {
      const lib = await musicAt(env, head);
      const base = t.title.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "track";
      id = base;
      for (let i = 2; lib.tracks.some((x) => x.id === id); i++) id = `${base}-${i}`;
      const entry = { id, file: `${id}.${ext}.enc`, title: t.title, genres: t.genres, moods: t.moods, seconds,
        ...(t.bpm ? { bpm: t.bpm } : {}), source: `uploaded by ${who(session)} on the dashboard`, added: new Date().toISOString().slice(0, 10) };
      return { message: `Music: added ${t.title} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${MUSIC_DIR}/${entry.file}`, sha: b.sha },
          { path: `${MUSIC_DIR}/library.json`, content: JSON.stringify({ ...lib, tracks: [...lib.tracks, entry] }, null, 1) + "\n" }] };
    });
    await record(env, session, "added a music track", { id, title: t.title, genres: t.genres.join(", ") });
    return json({ ok: true, id });
  },

  // Change a track's name, genres, moods or tempo.
  "POST /api/music/update": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const id = String(b.id || "");
    if (!MUSIC_ID.test(id)) throw new HttpError(400, "bad track id");
    const t = checkTrack(b);
    await commit(env, async (head) => {
      const lib = await musicAt(env, head);
      const old = lib.tracks.find((x) => x.id === id);
      if (!old) throw new HttpError(404, "that track was deleted; reload the page");
      const next = { ...old, title: t.title, genres: t.genres, moods: t.moods };
      if (t.bpm) next.bpm = t.bpm; else delete next.bpm;
      return { message: `Music: ${t.title} now plays for ${t.genres.join(", ") || "no genre"} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${MUSIC_DIR}/library.json`, content: JSON.stringify({ ...lib, tracks: lib.tracks.map((x) => (x.id === id ? next : x)) }, null, 1) + "\n" }] };
    });
    await record(env, session, "changed a music track", { id, title: t.title, genres: t.genres.join(", ") });
    return json({ ok: true });
  },

  "POST /api/music/delete": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const id = String((await body(request)).id || "");
    if (!MUSIC_ID.test(id)) throw new HttpError(400, "bad track id");
    let title = id;
    await commit(env, async (head) => {
      const lib = await musicAt(env, head);
      const t = lib.tracks.find((x) => x.id === id);
      if (!t) throw new HttpError(404, "that track is already gone");
      title = t.title || id;
      const files = await tree(env, head);
      const has = files.some((f) => f.path === `${MUSIC_DIR}/${t.file}`);
      return { message: `Music: deleted ${title} (by ${who(session)} on the dashboard)`,
        entries: [...(has ? [{ path: `${MUSIC_DIR}/${t.file}`, sha: null }] : []),
          { path: `${MUSIC_DIR}/library.json`, content: JSON.stringify({ ...lib, tracks: lib.tracks.filter((x) => x.id !== id) }, null, 1) + "\n" }] };
    });
    await record(env, session, "deleted a music track", { id, title });
    return json({ ok: true });
  },

  // ------------------------------------------------------------ Reel styles and helper skills

  // How Reels look (Harish, 2026-12-07). A style is a Claude skill in reel_styles/<id>/ (visuals
  // only); helper skills in reel_helpers/<id>/ add story, rules, brand and Blender know-how to the
  // styles in their scope. See styles.py in the bot.
  "GET /api/styles": async ({ env }) => {
    const [sk, slotPlan, config, published, genres] = await Promise.all([skillsAt(env), slotPlanAt(env), file(env, "config.json", { json: true, fallback: {} }),
      file(env, "posts/published.json", { json: true, fallback: [] }), genresAt(env).catch(() => [])]);
    const used = {};
    for (const p of published) if (p.reel_visual_style) used[p.reel_visual_style] = (used[p.reel_visual_style] || 0) + 1;
    const slim = ({ text, meta, ...x }) => x;
    return json({ styles: sk.styles.map((x) => ({ ...slim(x), posts: used[x.id] || 0 })), helpers: sk.helpers.map(slim), default: sk.default,
      rotate: sk.rotate, rotation: sk.rotation,
      genres: genres.map(({ id, name }) => ({ id, name })), genreStyles: genreStyles(sk),
      slotPlan, schedule: config.schedule || {}, today: localToday(config.schedule), repo: repo(env), branch: branch(env) });
  },

  // The ready-made places of the Photorealism style (Harish, 2026-12-30). The nightly run "New place" writes this list and the
  // pictures it names into the repo (photo_places.py gallery()), so a new place is on the page without a change here.
  "GET /api/places": async ({ env }) => {
    const g = await file(env, `${STYLE_DIR}/photorealism/places/gallery.json`, { json: true, fallback: {} });
    return json({ places: g.places || [], types: g.types || [], repo: repo(env), branch: branch(env) });
  },

  "POST /api/styles/default": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const id = String((await body(request)).id || "");
    let name = id;
    await commit(env, async (head) => {
      const sk = await skillsAt(env, head);
      const s = sk.styles.find((x) => x.id === id && !x.lookOf);
      if (!s) throw new HttpError(404, "that style is gone; reload the page");
      name = s.name;
      return { message: `Default Reel style: ${s.name} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${STYLE_DIR}/styles.json`, content: JSON.stringify({ ...sk.settings, default: id }, null, 2) + "\n" }] };
    });
    await record(env, session, "set the default Reel style", { id, name });
    return json({ ok: true });
  },

  // Realistic or Cartoonised (Harish, 2026-12-22): which look of a style its Reels get. The default, Rotate
  // and the styles per genre follow it; New post, Slots and a remake can name either look.
  "POST /api/styles/look": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const id = String(b.id || ""), look = String(b.look || "");
    let name = id, label = look;
    await commit(env, async (head) => {
      const sk = await skillsAt(env, head);
      const s = sk.styles.find((x) => x.id === id && !x.lookOf);
      const l = sk.styles.find((x) => x.id === look && (x.id === id || x.lookOf === id));
      if (!s || !l) throw new HttpError(404, "that look is gone; reload the page");
      name = s.name; label = l.look || l.name;
      const looks = { ...(sk.settings.looks || {}) };
      if (look === id) delete looks[id];
      else looks[id] = look;
      return { message: `Reel style ${s.name}: ${label} look (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${STYLE_DIR}/styles.json`, content: JSON.stringify({ ...sk.settings, looks }, null, 2) + "\n" }] };
    });
    await record(env, session, "changed a Reel style's look", { id, name: `${name}: ${label}` });
    return json({ ok: true });
  },

  // Rotate: every Reel takes the next ticked style (unless a slot or New post picks one)
  "POST /api/styles/rotate": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const on = b.on === true;
    const want = Array.isArray(b.ids) ? b.ids.map(String) : [];
    let names = [];
    await commit(env, async (head) => {
      const sk = await skillsAt(env, head);
      const ids = sk.styles.filter((x) => !x.lookOf && want.includes(x.id)).map((x) => x.id);
      if (on && ids.length < 2) throw new HttpError(400, "tick at least two styles to rotate");
      names = ids.map((x) => sk.styles.find((y) => y.id === x).name);
      return { message: `Reel styles: rotate ${on ? `on (${names.join(", ")})` : "off"} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${STYLE_DIR}/styles.json`, content: JSON.stringify({ ...sk.settings, rotate: on, rotation: ids.length >= 2 ? ids : sk.rotation }, null, 2) + "\n" }] };
    });
    await record(env, session, on ? "turned on Reel style rotation" : "turned off Reel style rotation", { name: names.join(", ") });
    return json({ ok: true });
  },

  // Styles for one genre (optional; Harish, 2026-12-07): Reels in that genre use it, or shuffle between
  // them when there are several (Harish, 2026-12-27), unless a slot or
  // a single post picks a style. Other genres keep rotating (or the default), that style included.
  "POST /api/styles/genre": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const genre = String(b.genre || "");
    if (!Array.isArray(b.styles)) throw new HttpError(400, "reload the page and try again");
    const want = [...new Set(b.styles.map(String))];
    if (!GENRE_ID.test(genre)) throw new HttpError(400, "bad genre id");
    let gname = genre, names = "";
    await commit(env, async (head) => {
      const [sk, genres] = await Promise.all([skillsAt(env, head), genresAt(env, head)]);
      const g = genres.find((x) => x.id === genre);
      if (!g) throw new HttpError(404, "that genre is gone; reload the page");
      gname = g.name;
      const picked = sk.styles.filter((x) => !x.lookOf && want.includes(x.id));
      if (picked.length !== want.length) throw new HttpError(404, "one of those styles is gone; reload the page");
      names = picked.map((x) => x.name).join(", ");
      const all = { ...genreStyles(sk), [genre]: picked.map((x) => x.id) };
      const map = Object.fromEntries(Object.entries(all).filter(([, v]) => v.length).map(([k, v]) => [k, v.length > 1 ? v : v[0]]));
      return { message: `Reel ${picked.length > 1 ? "styles" : "style"} for the genre ${g.name}: ${names || "none (rotate or default)"} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${STYLE_DIR}/styles.json`, content: JSON.stringify({ ...sk.settings, genre_styles: map }, null, 2) + "\n" }] };
    });
    await record(env, session, "set a Reel genre's style", { name: `${gname}: ${names || "none"}` });
    return json({ ok: true });
  },

  "POST /api/helpers/scope": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const id = String(b.id || "");
    if (!SKILL_ID.test(id)) throw new HttpError(400, "bad helper id");
    if (REQUIRED_HELPERS.includes(id) && b.scope !== "all") throw new HttpError(400, `the ${id} helper is used by every style and can't be narrowed`);
    let name = id, scope = "all";
    await commit(env, async (head) => {
      const sk = await skillsAt(env, head);
      const h = sk.helpers.find((x) => x.id === id);
      if (!h) throw new HttpError(404, "that helper is gone; reload the page");
      name = h.name;
      const ids = Array.isArray(b.scope) ? b.scope.filter((x) => sk.styles.some((s) => s.id === x)) : [];
      if (b.scope !== "all" && !ids.length) throw new HttpError(400, "tick All styles or at least one style");
      scope = b.scope === "all" ? "all" : ids.join(", ");
      return { message: `Reel helper ${h.name}: used by ${scope === "all" ? "all styles" : scope} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${HELPER_DIR}/${id}/SKILL.md`, content: setFront(h.text, "scope", scope) }] };
    });
    await record(env, session, "changed a Reel helper's styles", { id, name, scope });
    return json({ ok: true });
  },

  // + Add style / + Add helper: a SKILL.md, a skill folder or a .zip/.skill, unpacked in the browser.
  // The browser uploads every other file first as a blob (POST /api/queue/file, streamed, so big
  // fonts or videos cost the server nothing) and sends SKILL.md's text plus [{path, sha}] here.
  "POST /api/styles/add": async ({ env, request, session }) => {
    // a style can bring Python that runs in the Reel job, so only admins add one
    if (!can.admin(session)) throw new HttpError(403, "only admins can add styles and helpers");
    const b = await body(request);
    const kind = b.kind === "helper" ? "helper" : "style";
    const dir = kind === "helper" ? HELPER_DIR : STYLE_DIR;
    const text = String(b.skill || "").replace(/\r\n/g, "\n");
    if (text.trim().length < 20) throw new HttpError(400, "SKILL.md is empty");
    if (text.length > 200000) throw new HttpError(400, "SKILL.md is over 200 KB");
    const files = (Array.isArray(b.files) ? b.files : []).map((f) => ({ path: String(f.path || "").replace(/\\/g, "/").replace(/^\/+/, ""), sha: String(f.sha || "") }));
    if (files.length > 300) throw new HttpError(400, "a skill can have at most 300 files here");
    if (files.some((f) => !/^[0-9a-f]{40}$/.test(f.sha) || !f.path || f.path === "SKILL.md" || f.path.split("/").some((x) => !x || x === "." || x === ".." || x.startsWith(".")))) throw new HttpError(400, "a file has a bad path");
    const { meta } = frontMatter(text);
    if (!meta.name && !meta.title) throw new HttpError(400, "SKILL.md needs a name in its front matter (--- name: ... ---)");
    const name = skillTitle(meta.title || meta.name, "");
    const base = String(meta.name || meta.title).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || kind;
    const baseId = ["auto", "default"].includes(base) ? `${base}-${kind}` : base;  // "auto"/"default" mean "pick for me" in the pickers
    let skillText = text;
    if (kind === "helper" && (b.scope === "all" || Array.isArray(b.scope))) {
      const ids = Array.isArray(b.scope) ? b.scope.filter((x) => SKILL_ID.test(String(x))) : [];
      if (b.scope !== "all" && !ids.length) throw new HttpError(400, "tick at least one style (or All styles) for this helper");
      skillText = setFront(text, "scope", b.scope === "all" ? "all" : ids.join(", "));
    }
    let id = base;
    await commit(env, async (head) => {
      const sk = await skillsAt(env, head);
      id = baseId;
      for (let i = 2; sk.paths.some((p) => p.startsWith(`${dir}/${id}/`)); i++) id = `${baseId}-${i}`;
      return { message: `Reel ${kind} added: ${name} (by ${who(session)} on the dashboard)`,
        entries: [{ path: `${dir}/${id}/SKILL.md`, content: skillText }, ...files.map((f) => ({ path: `${dir}/${id}/${f.path}`, sha: f.sha }))] };
    });
    await record(env, session, `added a Reel ${kind}`, { id, name, files: files.length + 1 });
    return json({ ok: true, id });
  },

  "POST /api/styles/delete": async ({ env, request, session }) => {
    if (!can.post(session)) throw new HttpError(403, "your role can only view");
    const b = await body(request);
    const kind = b.kind === "helper" ? "helper" : "style";
    const dir = kind === "helper" ? HELPER_DIR : STYLE_DIR;
    const id = String(b.id || "");
    if (!SKILL_ID.test(id)) throw new HttpError(400, "bad id");
    if (kind === "helper" && REQUIRED_HELPERS.includes(id)) throw new HttpError(400, `the ${id} helper is required for every Reel and can't be deleted`);
    let name = id;
    await commit(env, async (head) => {
      const sk = await skillsAt(env, head);
      const x = (kind === "helper" ? sk.helpers : sk.styles).find((y) => y.id === id);
      if (!x) throw new HttpError(404, `that ${kind} is already gone`);
      // a style goes with both its looks
      const gone = kind === "style" ? [id, ...sk.styles.filter((y) => y.lookOf === id).map((y) => y.id)] : [id];
      if (kind === "style" && sk.default === id) throw new HttpError(400, "this is the default style; make another style the default first");
      name = x.name;
      return { message: `Reel ${kind} deleted: ${x.name} (by ${who(session)} on the dashboard)`,
        entries: sk.paths.filter((p) => gone.some((g) => p.startsWith(`${dir}/${g}/`))).map((p) => ({ path: p, sha: null })) };
    });
    await record(env, session, `deleted a Reel ${kind}`, { id, name });
    return json({ ok: true });
  },

  "POST /api/autopublish": async ({ env, request, session }) => {
    if (!can.admin(session)) throw new HttpError(403, "only admins can change the publishing mode");
    const { enabled } = await body(request);
    if (typeof enabled !== "boolean") throw new HttpError(400, "enabled must be true or false");
    await setVariable(env, "AUTO_PUBLISH", enabled ? "true" : "false");
    await record(env, session, enabled ? "switched to auto-publish" : "switched to manual approval");
    return json({ ok: true, autoPublish: enabled });
  },

  // which Claude model makes the Reels first (the other one is the retry), repo variable REEL_MODEL
  "POST /api/reelmodel": async ({ env, request, session }) => {
    if (!can.admin(session)) throw new HttpError(403, "only admins can change the Reel model");
    const { model } = await body(request);
    if (!["opus", "sonnet"].includes(model)) throw new HttpError(400, "model must be opus or sonnet");
    await setVariable(env, "REEL_MODEL", model);
    await record(env, session, `set Reels to ${model} first`);
    return json({ ok: true, reelModel: model });
  },

  // how long the bot's Reels are (Harish, 2026-12-22): long = 24 s, short = 15 s, repo variable REEL_LENGTH
  "POST /api/reellength": async ({ env, request, session }) => {
    if (!can.admin(session)) throw new HttpError(403, "only admins can change the Reel length");
    const { length } = await body(request);
    if (!["long", "short"].includes(length)) throw new HttpError(400, "length must be long or short");
    await setVariable(env, "REEL_LENGTH", length);
    await record(env, session, `set new Reels to ${length === "short" ? "15" : "24"} seconds`);
    return json({ ok: true, reelLength: length });
  },

  // dollars of Claude use the bot may spend in 7 days (claude_budget.py), repo variable CLAUDE_WEEKLY_BUDGET
  "POST /api/claudebudget": async ({ env, request, session }) => {
    if (!can.admin(session)) throw new HttpError(403, "only admins can change the Claude budget");
    const { usd } = await body(request);
    if (!Number.isInteger(usd) || usd < BUDGET.min || usd > BUDGET.max) throw new HttpError(400, `the budget must be a whole number from ${BUDGET.min} to ${BUDGET.max} dollars`);
    await setVariable(env, "CLAUDE_WEEKLY_BUDGET", String(usd));
    await record(env, session, `set the weekly Claude budget to $${usd}`);
    return json({ ok: true, usd });
  },

  // Meta's AI label on Reels with the AI voice (ai_label.py), repo variable AI_LABEL; on unless "false"
  "POST /api/ailabel": async ({ env, request, session }) => {
    if (!can.admin(session)) throw new HttpError(403, "only admins can change the AI label");
    const { enabled } = await body(request);
    if (typeof enabled !== "boolean") throw new HttpError(400, "enabled must be true or false");
    await setVariable(env, "AI_LABEL", enabled ? "true" : "false");
    await record(env, session, enabled ? "switched on the AI label" : "switched off the AI label");
    return json({ ok: true, enabled });
  },

  // also post each Reel to Facebook or YouTube Shorts (crosspost.py), repo variables POST_FACEBOOK
  // and POST_YOUTUBE; off unless switched on here (Harish, 2026-12-15)
  "POST /api/crosspost": async ({ env, request, session }) => {
    if (!can.admin(session)) throw new HttpError(403, "only admins can change where Reels are posted");
    const { network, enabled } = await body(request);
    const name = { facebook: "POST_FACEBOOK", youtube: "POST_YOUTUBE" }[network];
    if (!name) throw new HttpError(400, "network must be facebook or youtube");
    if (typeof enabled !== "boolean") throw new HttpError(400, "enabled must be true or false");
    await setVariable(env, name, enabled ? "true" : "false");
    const label = network === "facebook" ? "Facebook" : "YouTube";
    await record(env, session, enabled ? `switched on Reels to ${label}` : `switched off Reels to ${label}`);
    return json({ ok: true, network, enabled });
  },
};

// ---------------------------------------------------------------- helpers

async function signIn(env, url, identity) {
  const role = roleFor(env, identity);
  if (!role) {
    await record(env, identity, "sign-in refused", { reason: "not on the allowlist" });
    throw new HttpError(403, `${identity.email} is not on the dashboard's allowlist. Ask an admin to add you.`);
  }
  const s = await makeSession(env, identity);
  await record(env, { ...identity, role }, "signed in");
  return json(publicSession({ ...identity, role }), 200, { "Set-Cookie": cookieHeader(COOKIE, s.value, { maxAge: s.maxAge, secure: !isLocal(url) }) });
}

function redirectHome(message) {
  return new Response(null, { status: 302, headers: { Location: `/#signin-error=${encodeURIComponent(message)}` } });
}

// spare Reels whose video GitHub still keeps (reserve.py KEEP_DAYS)
function spareReady(list) {
  return (Array.isArray(list) ? list : []).filter((x) => x && Date.now() - Date.parse(x.made_at) < 25 * 864e5).length;
}

// The weekly Claude budget as the bot reads it (claude_budget.weekly), what the last 7 days used (reels3d.week_spend)
// and the part still kept for the trend search (intel/ai.py held_for_scouts), which Reels can't use.
function claudeBudget(config, set, reelUse, intelUse) {
  const n = String(set ?? "").trim() === "" ? NaN : Number(set);
  const usd = Number.isFinite(n) ? Math.min(Math.max(n, BUDGET.min), BUDGET.max) : Number(config.reels?.claude_weekly_budget_usd ?? 90);
  const week = (list) => (Array.isArray(list) ? list : []).filter((u) => u && Date.now() - Date.parse(u.at) < 7 * 864e5);
  const sum = (list) => list.reduce((t, u) => t + (Number(u.cost_usd) || 0), 0);
  const research = week(intelUse?.runs), scouts = research.filter((u) => /^(scout-|trend-check|trend-ideas)/.test(u.step || ""));
  const used = reelUse && intelUse ? Math.round((sum(week(reelUse)) + sum(research)) * 100) / 100 : null; // null = could not read
  const pot = (config.intel?.ai ?? "claude") === "claude" ? Number(config.intel?.scout_budget_usd ?? 6) : 0;
  return { ...BUDGET, usd, used, held: Math.max(0, pot - sum(scouts)), unknown: set === undefined };
}

// read a repo switch the way the bot does (crosspost.switched_on): " TRUE " counts as on
function isTrue(v) {
  return String(v || "").trim().toLowerCase() === "true";
}

function publicSession(s) {
  return { email: s.email, github: s.github || null, name: s.name, picture: s.picture, role: s.role, via: s.via };
}

// what the bot logs with each post in posts/published.json (main.log_published: "hook" + learning.TAGS)
const LOG_TAGS = ["hook", "content_type", "hook_style", "topic_area", "angle", "promo_angle", "trend", "slot", "post_time", "local_day",
  "format", "remake_of", "reel_idea", "sequel_of", "follow_up_of", "genre_turn", "series", "reel_length", "hook_mark", "viral_trend", "viral_element", "viral_kept", "opening", "patterns", "spare", "ai_label", "reel_genre", "reel_visual_style", "reel_style_by", "restyle_of", "reel_style",
  "reel_engine", "reel_director", "reel_format", "source", "trial"];

// Reels the bot or Instagram turned down (rejected.py: the same file, days and id shape)
const REJECTED = "queue/rejected.json", REJECTED_DAYS = 28;
function rejectedList(v) {
  return (Array.isArray(v) ? v : []).filter((x) => x && x.post && /^\d{4}-\d{2}-\d{2}_\d{6}$/.test(x.id || "")
    && Date.now() - Date.parse((x.video || x).at) < REJECTED_DAYS * 864e5);
}

function slimLatest(l) {
  const { render, ...rest } = l; // the Reel render timeline is large and not needed
  return { ...rest, render: render ? { duration: render.duration, tts: render.tts, music: render.music } : undefined };
}

function withUsed(q) {
  return q.items.map((x) => ({ ...x, used: q.used[x.id] || x.used || null }));
}

// A music track's fields from the Music page, checked.
function checkTrack(b) {
  const title = String(b.title || "").replace(/\s+/g, " ").trim();
  if (title.length < 2 || title.length > 80) throw new HttpError(400, "give the track a name of 2 to 80 characters");
  const list = (v, n) => (Array.isArray(v) ? v : []).map((x) => String(x).trim()).filter(Boolean).slice(0, n);
  const genres = [...new Set(list(b.genres, 30).filter((g) => GENRE_ID.test(g)))];
  const moods = [...new Set(list(b.moods, 8).map((m) => m.toLowerCase().replace(/[^a-z0-9 -]/g, "").slice(0, 24)).filter(Boolean))];
  const bpm = Math.round(Number(b.bpm) || 0);
  if (bpm && (bpm < 40 || bpm > 220)) throw new HttpError(400, "the tempo should be between 40 and 220 BPM (or leave it empty)");
  return { title, genres, moods, bpm };
}

// The fields people can set on a queue entry, checked. day must be today or later (local time).
function checkEntry(b, config) {
  const slots = Object.keys(config.schedule?.slots || {});
  if (!slots.includes(b.slot)) throw new HttpError(400, `choose a slot: ${slots.join(", ")}`);
  const day = String(b.day || "");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || Number.isNaN(Date.parse(day))) throw new HttpError(400, "choose a day");
  if (day < localToday(config.schedule)) throw new HttpError(400, "that day is in the past");
  const caption = String(b.caption || "").replace(/\r\n/g, "\n").trim();
  if (!caption) throw new HttpError(400, "write a caption");
  const room = 2200 - (config.caption_footer ? config.caption_footer.length + 2 : 0);
  if (caption.length > room) throw new HttpError(400, `the caption is too long (${caption.length} characters; Instagram allows ${room} with the footer)`);
  if ((caption.match(/#[\p{L}\p{N}_]+/gu) || []).length > 30) throw new HttpError(400, "Instagram allows at most 30 hashtags");
  const angle = ANGLES.includes(b.angle) ? b.angle : "educational";
  const topic = String(b.topic || "").trim().slice(0, 100) || caption.split("\n")[0].slice(0, 80);
  return { slot: b.slot, not_before: day, caption, topic, angle };
}

// A slot plan from the dashboard: {slot: {format, type}} for the slots that run, checked.
function checkPlan(plan, config, genreIds = [], styleIds = []) {
  if (!plan || typeof plan !== "object" || Array.isArray(plan)) throw new HttpError(400, "send the slots that run");
  const slots = Object.keys(config.schedule?.slots || { morning: 1, midday: 1, evening: 1 });
  const out = {};
  for (const name of slots) {
    const v = plan[name];
    if (!v) continue;
    out[name] = { format: PLAN_FORMATS.includes(v.format) ? v.format : "auto", type: PLAN_TYPES.includes(v.type) ? v.type : "auto" };
    // the Reel genre a Reel in this slot follows ("auto" = take turns); never for carousel-only slots
    if (v.genre && v.genre !== "auto" && out[name].format !== "carousel") {
      if (!genreIds.includes(v.genre)) throw new HttpError(400, `that Reel genre no longer exists: ${v.genre}`);
      out[name].genre = v.genre;
    }
    // the visual style a Reel in this slot is made in ("auto" = the default style)
    if (v.style && v.style !== "auto" && out[name].format !== "carousel") {
      if (!styleIds.includes(v.style)) throw new HttpError(400, `that Reel style no longer exists: ${v.style}`);
      out[name].style = v.style;
    }
  }
  const unknown = Object.keys(plan).filter((k) => !slots.includes(k));
  if (unknown.length) throw new HttpError(400, `unknown slot: ${unknown.join(", ")}`);
  return out;
}

function who(session) {
  return session.name || session.email || session.github;
}

// The default Reel style's id and name, for the Overview (two small reads, not the whole tree).
async function defaultStyle(env) {
  const settings = await file(env, `${STYLE_DIR}/styles.json`, { json: true, fallback: {} });
  const id = SKILL_ID.test(String(settings.default || "")) ? settings.default : "web-3d-coin";
  const look = String((settings.looks || {})[id] || "");  // its other look, if that one is switched on
  const text = (SKILL_ID.test(look) && await file(env, `${STYLE_DIR}/${look}/SKILL.md`, { fallback: null })) || await file(env, `${STYLE_DIR}/${id}/SKILL.md`, { fallback: null });
  if (text === null) return null;
  const { meta } = frontMatter(text);
  return { id, name: skillTitle(meta.title || meta.name, id) + (meta.look ? ` · ${meta.look}` : ""), engine: (meta.engine || "blender").toLowerCase() === "web3d" ? "web3d" : "blender",
    rotate: !!settings.rotate };
}

function planSummary(plan) {
  return Object.entries(plan).map(([n, v]) => `${n} ${v.format}/${v.type}${v.genre ? ` genre ${v.genre}` : ""}${v.style ? ` style ${v.style}` : ""}`).join(", ") || "no slots";
}

function sortKeys(o) {
  return Object.fromEntries(Object.keys(o).sort().map((k) => [k, o[k]]));
}

function addDays(day, n) {
  const d = new Date(day + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

// A Reel posted as a trial (shown to non-followers first): "auto" lets Instagram share it with
// followers if it does well, "manual" leaves that to us in the app. Anything else: a normal Reel.
function trialOf(v) {
  return v === "auto" || v === "manual" ? v : null;
}

function localToday(schedule) {
  const m = /^([+-])(\d{2}):(\d{2})$/.exec(schedule?.utc_offset || "+05:30");
  const off = m ? (m[1] === "-" ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3])) : 330;
  return new Date(Date.now() + off * 60e3).toISOString().slice(0, 10);
}

// The day a draft counts for once it is posted: yesterday when it was made for a slot of yesterday
// (put up after midnight), so it never uses up today's slot. Same rule as own_day in slots.py.
function ownDay(post, schedule) {
  const today = localToday(schedule);
  const yesterday = new Date(Date.parse(today) - 864e5).toISOString().slice(0, 10);
  return post.slot && post.local_day === yesterday ? yesterday : today;
}

// One waiting post per slot per day, so the calendar never has to choose between two of ours.
function clash(q, item) {
  const other = q.items.find((x) => x.id !== item.id && !(x.used || q.used[x.id]) && x.slot === item.slot && x.not_before === item.not_before);
  if (other) throw new HttpError(409, `the ${item.slot} slot on ${item.not_before} already has a queued post ("${other.topic || other.id}"); pick another slot or move that one`);
}

async function alertsOrNull(env) {
  try {
    return await alerts(env);
  } catch (e) {
    if (e.status === 403 || e.status === 404) return null; // token has no Issues permission
    throw e;
  }
}

function liveEnabled(env) {
  return !!(env.IG_TOKEN && env.IG_USER_ID);
}

async function findReelArtifact(env, runId, folder) {
  if (runId && /^\d+$/.test(runId)) {
    const r = await gh(env, `/repos/${repo(env)}/actions/runs/${runId}/artifacts`, { ttl: 300 });
    const a = (r.artifacts || []).find((x) => x.name === `reel-${runId}` && !x.expired);
    if (a) return a;
  }
  // Log entries made before 2026-12-08 have no run id: take the first Reel video saved after the
  // post's folder was made. A Blender Reel's video is saved about an hour after its folder (the
  // render takes that long), and slots are hours apart, so look up to 3 hours ahead. The earliest
  // one wins: a later rerun of the same slot saves a copy without this Reel in it.
  const m = /^(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})(\d{2})$/.exec(folder || "");
  if (!m) return null;
  const made = Date.parse(`${m[1]}T${m[2]}:${m[3]}:${m[4]}Z`);
  let best = null;
  // the helper machines' frame artifacts fill the list too, so read a few pages (newest first)
  for (let page = 1; page <= 3; page++) {
    const r = await gh(env, `/repos/${repo(env)}/actions/artifacts?per_page=100&page=${page}`, { ttl: 300 });
    const list = r.artifacts || [];
    for (const x of list) {
      const at = Date.parse(x.created_at);
      if (!/^reel-\d+$/.test(x.name) || x.expired || at < made - 60e3 || at > made + 3 * 3600e3) continue;
      if (!best || at < Date.parse(best.created_at)) best = x;
    }
    if (list.length < 100 || (list.length && Date.parse(list[list.length - 1].created_at) < made - 60e3)) break;
  }
  return best;
}

const liveCache = { at: 0, value: null };

async function liveNumbers(env) {
  if (liveCache.value && Date.now() - liveCache.at < 30 * 60e3) return liveCache.value;
  const graph = env.IG_GRAPH || "https://graph.facebook.com/v27.0";
  const get = async (path, params) => {
    const u = new URL(`${graph}/${path}`);
    for (const [k, v] of Object.entries(params)) u.searchParams.set(k, v);
    u.searchParams.set("access_token", env.IG_TOKEN);
    const r = await fetch(u);
    const d = await r.json();
    if (!r.ok) throw new Error(d.error?.message || `Instagram ${r.status}`);
    return d;
  };
  const out = { enabled: true, posts: {}, account: null, errors: [] };
  try {
    out.account = await get(env.IG_USER_ID, { fields: "followers_count,media_count,username" });
  } catch (e) {
    out.errors.push(`account: ${e.message}`);
  }
  out.errors = out.errors.slice(0, 5);
  out.fetched_at = new Date().toISOString();
  liveCache.at = Date.now();
  liveCache.value = out;
  return out;
}

const fbCache = { at: 0, key: "", value: null };
// Reels metrics of GET /{video-id}/video_insights (needs read_insights on the Page token)
const FB_METRICS = ["blue_reels_play_count", "post_impressions_unique", "post_video_avg_time_watched", "post_video_social_actions", "post_video_likes_by_reaction_type"];
async function facebookNumbers(env, published) {
  const posts = published.filter((p) => p && p.crossposts && p.crossposts.facebook && p.crossposts.facebook.id && !p.crossposts.facebook.error)
    .slice(-25).reverse();
  const key = posts.map((p) => p.crossposts.facebook.id).join(",");
  if (fbCache.value && fbCache.key === key && Date.now() - fbCache.at < 30 * 60e3) return fbCache.value;
  const graph = env.IG_GRAPH || "https://graph.facebook.com/v27.0";
  const token = env.FB_PAGE_TOKEN || env.IG_TOKEN;
  const get = async (path, params) => {
    const u = new URL(`${graph}/${path}`);
    for (const [k, v] of Object.entries(params)) u.searchParams.set(k, v);
    u.searchParams.set("access_token", token);
    const r = await fetch(u);
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error?.message || `Facebook ${r.status}`);
    return d;
  };
  const out = { enabled: true, reels: [], errors: [] };
  await Promise.all(posts.map(async (p) => {
    const id = String(p.crossposts.facebook.id);
    const row = { id, topic: p.hook || p.topic || "", posted_at: p.at || null, metrics: {},
      // built here, not asked for: a second call per Reel would pass Cloudflare's limit of 50 calls a request
      link: /^\d+$/.test(id) ? `https://www.facebook.com/reel/${id}` : null };
    try {
      const ins = await get(`${id}/video_insights`, { metric: FB_METRICS.join(",") });
      for (const m of ins.data || []) {
        const v = (m.values || [])[0]?.value;
        if (m.name === "post_video_social_actions" && v && typeof v === "object") {
          row.metrics.comments = v.COMMENT || 0;
          row.metrics.shares = v.SHARE || 0;
        } else if (m.name === "post_video_likes_by_reaction_type" && v && typeof v === "object") {
          row.metrics.reactions = Object.values(v).reduce((a, b) => a + (Number(b) || 0), 0);
        } else if (typeof v === "number") {
          row.metrics[{ blue_reels_play_count: "plays", post_impressions_unique: "reach", post_video_avg_time_watched: "avg_watch_ms" }[m.name] || m.name] = v;
        }
      }
    } catch (e) {
      row.error = e.message;
      out.errors.push(e.message);
    }
    out.reels.push(row);
  }));
  out.reels.sort((a, b) => String(b.posted_at || "").localeCompare(String(a.posted_at || "")));
  out.errors = [...new Set(out.errors)].slice(0, 3);
  out.fetched_at = new Date().toISOString();
  Object.assign(fbCache, { at: Date.now(), key, value: out });
  return out;
}

// ---------------------------------------------------------------- entry point

const PUBLIC = new Set(["GET /api/config", "POST /api/auth/google", "POST /api/auth/dev", "GET /api/auth/github",
  "GET /api/auth/github/callback", "POST /api/auth/logout"]);

export async function onRequest({ request, env, waitUntil }) {
  const res = await handle(request, env);
  if (env.GITHUB_TOKEN) {
    const sync = syncTokenExpiry(env);
    if (waitUntil) waitUntil(sync); else await sync;
  }
  return res;
}

async function handle(request, env) {
  const url = new URL(request.url);
  const key = `${request.method} ${url.pathname.replace(/\/+$/, "")}`;
  const handler = routes[key];
  if (!handler) return json({ error: "not found" }, 404);
  try {
    if (request.method !== "GET") {
      // Cookies are SameSite=Lax; also refuse any write that did not come from this site.
      const origin = request.headers.get("Origin");
      if (origin && origin !== url.origin) throw new HttpError(403, "cross-site request refused");
      if (!origin && key !== "POST /api/auth/logout") throw new HttpError(403, "missing Origin header");
    }
    let session = null;
    if (!PUBLIC.has(key)) {
      session = await readSession(env, request);
      if (!session) throw new HttpError(401, "please sign in");
    }
    return await handler({ request, env, url, session });
  } catch (e) {
    const status = e instanceof HttpError || e instanceof GitHubError ? e.status : 500;
    if (status === 500) console.error(e);
    return json({ error: e.message || "something went wrong" }, status >= 400 && status < 600 ? status : 500);
  }
}
