// Every GitHub call goes through here, using the fine-grained token in GITHUB_TOKEN.
// The token stays on the server; the browser only ever talks to /api/*.

const cache = new Map(); // short-lived, per server instance, to stay far below GitHub's rate limit

// GitHub tells us when the dashboard's own token expires (a header on every API answer).
// It is copied into the repo variable DASHBOARD_TOKEN_EXPIRES so the bot's nightly health
// check (alerts.py) can email a reminder before the dashboard stops working.
export const EXPIRY_VAR = "DASHBOARD_TOKEN_EXPIRES";
const expiry = { seen: null, synced: null };

export function tokenExpiry() {
  return expiry.seen;
}

function noteExpiry(r) {
  const h = r.headers.get("github-authentication-token-expiration"); // e.g. "2027-11-26 13:00:00 UTC"
  if (!h) return;
  const d = new Date(h.replace(" UTC", "Z").replace(/ ([+-]\d{2})(\d{2})$/, "$1:$2").replace(" ", "T"));
  if (!Number.isNaN(d.getTime())) expiry.seen = d.toISOString().replace(/\.\d{3}Z$/, "Z");
}

// Called after a request (in the background): save the expiry to the repo variable once
// per server instance, and only when it changed (e.g. after the token was renewed).
export async function syncTokenExpiry(env) {
  if (!expiry.seen || expiry.seen === expiry.synced) return;
  try {
    if ((await variable(env, EXPIRY_VAR)) !== expiry.seen) await setVariable(env, EXPIRY_VAR, expiry.seen);
    expiry.synced = expiry.seen;
  } catch (e) {
    console.error("could not save the token expiry", e);
  }
}

export class GitHubError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function repo(env) {
  const r = env.GITHUB_REPO || "realharish2010-gif/Rxt";
  if (!/^[\w.-]+\/[\w.-]+$/.test(r)) throw new Error("GITHUB_REPO must look like owner/name");
  return r;
}

export function branch(env) {
  return env.GITHUB_BRANCH || "main";
}

export async function gh(env, path, { method = "GET", body, raw = false, ttl = 0, accept } = {}) {
  if (!env.GITHUB_TOKEN) throw new GitHubError(500, "GITHUB_TOKEN is not set on the server");
  const url = /^https?:\/\//.test(path) ? path : `${env.GITHUB_API || "https://api.github.com"}${path}`;
  const key = `${raw}|${url}`;
  if (method === "GET" && ttl) {
    const hit = cache.get(key);
    if (hit && hit.until > Date.now()) return hit.value;
  }
  const r = await fetch(url, {
    method,
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: accept || (raw ? "application/vnd.github.raw+json" : "application/vnd.github+json"),
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "rxt-dashboard",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  noteExpiry(r);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).message || msg; } catch { /* not json */ }
    if (r.status === 403 || r.status === 401) msg += " (check the GITHUB_TOKEN permissions in the setup guide)";
    throw new GitHubError(r.status, `GitHub: ${msg}`);
  }
  let value = null;
  if (r.status !== 204) {
    const text = await r.text();
    value = raw ? text : text ? JSON.parse(text) : null;
  }
  if (method === "GET" && ttl) cache.set(key, { value, until: Date.now() + ttl * 1000 });
  if (method !== "GET") cache.clear(); // anything we change should show up at once
  return value;
}

// A file from the repo's main branch, as text (or parsed JSON). Missing files give `fallback`.
export async function file(env, path, { json = false, fallback = null, ttl = 45 } = {}) {
  try {
    const text = await gh(env, `/repos/${repo(env)}/contents/${path.split("/").map(encodeURIComponent).join("/")}?ref=${encodeURIComponent(branch(env))}`, { raw: true, ttl });
    return json ? JSON.parse(text) : text;
  } catch (e) {
    if (e.status === 404) return fallback;
    throw e;
  }
}

// A file's text by its git blob sha. The sha names the exact contents, so an answer can be kept for good: genres and
// styles are read many times a day and almost never change. GitHub is asked only the first time a version is seen.
const texts = new Map();
async function blobText(env, sha) {
  if (!texts.has(sha)) {
    const text = await gh(env, `/repos/${repo(env)}/git/blobs/${encodeURIComponent(sha)}`, { raw: true });
    if (texts.size >= 400) texts.delete(texts.keys().next().value);
    texts.set(sha, text);
  }
  return texts.get(sha);
}

export async function tree(env, sha) {
  const t = await gh(env, `/repos/${repo(env)}/git/trees/${encodeURIComponent(sha || branch(env))}?recursive=1`, { ttl: sha ? 0 : 60 });
  return t.tree || [];
}

export const WORKFLOWS = { calendar: "calendar.yml", publish: "publish.yml", weekly: "weekly.yml", health: "health.yml", rejected: "rejected.yml" };

export async function runs(env, workflow, perPage = 15) {
  const r = await gh(env, `/repos/${repo(env)}/actions/workflows/${WORKFLOWS[workflow]}/runs?per_page=${perPage}`, { ttl: 15 });
  return (r.workflow_runs || []).map((x) => ({
    id: x.id, workflow, name: x.name, title: x.display_title, event: x.event, status: x.status,
    conclusion: x.conclusion, created_at: x.created_at, updated_at: x.updated_at,
    started_at: x.run_started_at, url: x.html_url, actor: x.triggering_actor?.login || x.actor?.login,
  }));
}

export async function dispatch(env, workflow, inputs) {
  const path = `/repos/${repo(env)}/actions/workflows/${WORKFLOWS[workflow]}/dispatches`;
  // return_run_details asks GitHub for the new run's id; older API versions just answer 204.
  let res;
  try {
    res = await gh(env, path, { method: "POST", body: { ref: branch(env), inputs, return_run_details: true } });
  } catch (e) {
    if (e.status !== 422 || !/return_run_details/.test(e.message)) throw e;
    res = await gh(env, path, { method: "POST", body: { ref: branch(env), inputs } });
  }
  return res && (res.workflow_run_id || res.id) ? { id: res.workflow_run_id || res.id, url: res.html_url } : null;
}

export async function variable(env, name) {
  try {
    return (await gh(env, `/repos/${repo(env)}/actions/variables/${name}`, { ttl: 15 })).value;
  } catch (e) {
    if (e.status === 404) return null;
    throw e;
  }
}

export async function setVariable(env, name, value) {
  try {
    await gh(env, `/repos/${repo(env)}/actions/variables/${name}`, { method: "PATCH", body: { name, value } });
  } catch (e) {
    if (e.status !== 404) throw e;
    await gh(env, `/repos/${repo(env)}/actions/variables`, { method: "POST", body: { name, value } });
  }
}

// Failure alerts the bot opens as GitHub issues labelled bot-alert (see alerts.py in the repo).
// Open ones come with their latest comment, since a repeat failure is added as a comment.
export async function alerts(env, { closed = 10 } = {}) {
  const list = await gh(env, `/repos/${repo(env)}/issues?labels=bot-alert&state=all&sort=updated&direction=desc&per_page=${20 + closed}`, { ttl: 30 });
  const slim = (i) => ({
    number: i.number, title: i.title, state: i.state, url: i.html_url, comments: i.comments,
    created_at: i.created_at, updated_at: i.updated_at, closed_at: i.closed_at, body: cleanBody(i.body),
  });
  const open = (list || []).filter((i) => i.state === "open" && !i.pull_request).map(slim);
  await Promise.all(open.filter((i) => i.comments).map(async (i) => {
    try {
      const c = await gh(env, `/repos/${repo(env)}/issues/${i.number}/comments?per_page=100`, { ttl: 30 });
      const last = (c || []).slice(-1)[0];
      if (last) i.latest = { at: last.created_at, body: cleanBody(last.body) };
    } catch { /* the issue text is enough */ }
  }));
  const recent = (list || []).filter((i) => i.state === "closed" && !i.pull_request).slice(0, closed).map(slim);
  return { open, closed: recent };
}

function cleanBody(b) {
  return String(b || "").replace(/\n*_cc @[\w-]+_\s*$/, "").trim();
}

export async function closeIssue(env, number, note) {
  if (note) await gh(env, `/repos/${repo(env)}/issues/${number}/comments`, { method: "POST", body: { body: note } });
  await gh(env, `/repos/${repo(env)}/issues/${number}`, { method: "PATCH", body: { state: "closed", state_reason: "completed" } });
}

// ---------------------------------------------------------------- the upload queue (queue/ in the repo)

const enc = (path) => path.split("/").map(encodeURIComponent).join("/");

// A file at one exact commit (so an edit is always made on top of what it read).
export async function fileAt(env, path, sha, fallback) {
  try {
    return JSON.parse(await gh(env, `/repos/${repo(env)}/contents/${enc(path)}?ref=${sha}`, { raw: true }));
  } catch (e) {
    if (e.status === 404) return fallback;
    throw e;
  }
}

// queue/days.json: the slot plan (which slots run, and each one's format and content type), as
// changes keyed by the day they start ({"from": {"2026-12-01": {...}}}); see slots.py in the bot.
export async function slotPlanAt(env, sha) {
  const data = await fileAt(env, "queue/days.json", sha || branch(env), {});
  return data && typeof data === "object" && !Array.isArray(data) ? data : {};
}

// queue/queue.json (people's entries) with queue/used.json (the bot's notes on what it posted).
export async function queueAt(env, sha) {
  const ref = sha || branch(env);
  const [items, used] = await Promise.all([
    fileAt(env, "queue/queue.json", ref, []), fileAt(env, "queue/used.json", ref, {}),
  ]);
  return { items: Array.isArray(items) ? items : [], used: used && typeof used === "object" ? used : {} };
}

// Stores one uploaded file in the repo as a git blob. The browser sends GitHub's own JSON body
// ({"content": base64, "encoding": "base64"}) and it is passed straight through without being read,
// so big videos cost the server almost no CPU. Returns the blob's sha.
export async function uploadBlob(env, request) {
  if (!env.GITHUB_TOKEN) throw new GitHubError(500, "GITHUB_TOKEN is not set on the server");
  const r = await fetch(`${env.GITHUB_API || "https://api.github.com"}/repos/${repo(env)}/git/blobs`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "rxt-dashboard", "Content-Type": "application/json",
      ...(request.headers.get("Content-Length") ? { "Content-Length": request.headers.get("Content-Length") } : {}),
    },
    body: request.body,
  });
  noteExpiry(r);
  let data = {};
  try { data = await r.json(); } catch { /* not json */ }
  if (!r.ok) {
    let msg = data.message || r.statusText;
    if (r.status === 403 || r.status === 404) msg += " (the dashboard's GitHub token needs Contents: Read and write to upload; see the setup guide)";
    throw new GitHubError(r.status === 404 ? 403 : r.status, `GitHub: ${msg}`);
  }
  return data.sha;
}

// One commit on the branch. build(headSha) returns { entries, message } for that head, where
// entries are git tree entries ({ path, content } to write, { path, sha } to add a blob,
// { path, sha: null } to delete). If someone (usually the bot) pushed in between, it builds again.
export async function commit(env, build) {
  for (let i = 0; i < 4; i++) {
    const head = (await gh(env, `/repos/${repo(env)}/git/ref/heads/${encodeURIComponent(branch(env))}`)).object.sha;
    const base = (await gh(env, `/repos/${repo(env)}/git/commits/${head}`)).tree.sha;
    const { entries, message } = await build(head);
    const tree = await gh(env, `/repos/${repo(env)}/git/trees`, {
      method: "POST",
      body: { base_tree: base, tree: entries.map((e) => ({ mode: "100644", type: "blob", ...e })) },
    });
    const c = await gh(env, `/repos/${repo(env)}/git/commits`, { method: "POST", body: { message, tree: tree.sha, parents: [head] } });
    try {
      await gh(env, `/repos/${repo(env)}/git/refs/heads/${encodeURIComponent(branch(env))}`, { method: "PATCH", body: { sha: c.sha, force: false } });
      return c.sha;
    } catch (e) {
      if (e.status !== 422 && e.status !== 409) throw e; // 422: the branch moved on, try again on top
    }
  }
  throw new GitHubError(409, "GitHub: the repository kept changing while saving; please try again");
}

// Reel genres (Harish, 2026-12-06): reel_genres/<id>.md, "# Name" then the prompt Claude follows to
// invent a brand-new Reel. See genres.py in the bot. Returns [{id, name, prompt}] sorted by name.
export const GENRE_DIR = "reel_genres";
export const GENRE_ID = /^[a-z0-9][a-z0-9-]{0,47}$/;
export function parseGenre(text, id) {
  const lines = String(text || "").trim().split(/\r?\n/);
  let name = id.replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());
  if (lines[0] && lines[0].startsWith("# ")) name = lines.shift().slice(2).trim() || name;
  return { id, name, prompt: lines.join("\n").trim() };
}
export function genreFile(name, prompt) {
  return `# ${name}\n${prompt.trim()}\n`;
}
export async function genresAt(env, sha) {
  const ref = sha || branch(env);
  let list;
  try {
    list = await gh(env, `/repos/${repo(env)}/contents/${GENRE_DIR}?ref=${encodeURIComponent(ref)}`, {});
  } catch (e) {
    if (e.status === 404) return [];
    throw e;
  }
  const files = (Array.isArray(list) ? list : []).filter((f) => f.type === "file" && f.name.endsWith(".md") && GENRE_ID.test(f.name.slice(0, -3)));
  const out = await Promise.all(files.map(async (f) => {
    const id = f.name.slice(0, -3);
    const text = await blobText(env, f.sha);
    return { ...parseGenre(text, id), sha: f.sha };
  }));
  return out.filter((g) => g.prompt).sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
}

// Reel visual styles and helper skills (Harish, 2026-12-07): reel_styles/<id>/SKILL.md (+ files) and
// reel_helpers/<id>/SKILL.md, each a Claude skill. See styles.py in the bot.
export const STYLE_DIR = "reel_styles";
export const HELPER_DIR = "reel_helpers";
export const SKILL_ID = /^[a-z0-9][a-z0-9-]{0,47}$/;
export const PLACE_ID = /^[a-z0-9][a-z0-9_-]{0,47}$/;  // a ready-made place, see ready_places.py
export function frontMatter(text) {
  const meta = {};
  let body = String(text || "");
  const m = /^---\s*\n([\s\S]*?)\n---\s*\n?/.exec(body);
  if (m) {
    body = body.slice(m[0].length);
    for (const line of m[1].split(/\r?\n/)) {
      const i = line.indexOf(":");
      if (i > 0 && !/^\s/.test(line)) meta[line.slice(0, i).trim().toLowerCase()] = line.slice(i + 1).trim().replace(/^["']|["']$/g, "");
    }
  }
  return { meta, body };
}
// sets (or adds) one `key: value` line in a SKILL.md's front matter
export function setFront(text, key, value) {
  const s = String(text || "");
  const m = /^---\s*\n([\s\S]*?)\n---\s*\n?/.exec(s);
  if (!m) return `---\n${key}: ${value}\n---\n\n${s}`;
  const lines = m[1].split(/\r?\n/).filter((l) => !new RegExp(`^${key}\\s*:`, "i").test(l));
  lines.push(`${key}: ${value}`);
  return `---\n${lines.join("\n")}\n---\n${s.slice(m[0].length)}`;
}
export function skillTitle(name, id) {
  let n = String(name || id).trim();
  if (/^[a-z0-9-]+$/.test(n)) n = n.replace(/^rxt-/, "").replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());
  return n;
}
export function helperScope(meta) {
  const ids = String(meta.scope || "all").replace(/^\[|\]$/g, "").split(",").map((x) => x.trim().replace(/^["']|["']$/g, "")).filter(Boolean);
  return !ids.length || ids.includes("all") ? "all" : ids;
}
// Every style and helper at a commit: one tree read plus one read per SKILL.md.
export async function skillsAt(env, sha) {
  const ref = sha || branch(env);
  const paths = (await tree(env, sha)).filter((t) => t.type === "blob");
  const read = async (dir) => {
    const ids = new Map();
    for (const t of paths) {
      const m = new RegExp(`^${dir}/([^/]+)/(.+)$`).exec(t.path);
      if (!m || !SKILL_ID.test(m[1])) continue;
      const e = ids.get(m[1]) || { files: [], size: 0 };
      e.files.push(m[2]);
      e.size += t.size || 0;
      if (m[2] === "SKILL.md") e.skillSha = t.sha;
      ids.set(m[1], e);
    }
    const out = await Promise.all([...ids].filter(([, e]) => e.skillSha).map(async ([id, e]) => {
      const text = await blobText(env, e.skillSha);
      const { meta } = frontMatter(text);
      const sample = e.files.find((f) => f === "sample.mp4" || f === "assets/sample.mp4");
      const poster = ["poster.jpg", "poster.png", "assets/poster.jpg", "assets/poster.png"].find((f) => e.files.includes(f));
      return { id, name: skillTitle(meta.title || meta.name, id), description: meta.description || "", meta, text,
        files: e.files.length, size: e.size, sample: sample ? `${dir}/${id}/${sample}` : null,
        poster: poster ? `${dir}/${id}/${poster}` : null };
    }));
    return out.sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
  };
  const [styles, helpers, settings] = await Promise.all([
    read(STYLE_DIR), read(HELPER_DIR), fileAt(env, `${STYLE_DIR}/styles.json`, ref, {}),
  ]);
  styles.forEach((s) => { s.engine = (s.meta.engine || "blender").toLowerCase() === "web3d" ? "web3d" : "blender"; });
  helpers.forEach((h) => { h.scope = helperScope(h.meta); });
  // Two looks of one style (Harish, 2026-12-22: Realistic or Cartoonised): the second is a folder of its
  // own with `look_of: <style id>` in its front matter. styles.json "looks" says which one is in use.
  styles.forEach((s) => {
    const of = String(s.meta.look_of || "").toLowerCase();
    s.look = s.meta.look || "";
    s.lookOf = of !== s.id && styles.some((x) => x.id === of && !x.meta.look_of) ? of : null;
    s.label = s.look ? `${s.name} · ${s.look}` : s.name;
  });
  styles.sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()) || String(a.lookOf || "").localeCompare(String(b.lookOf || "")));
  const looks = settings && typeof settings.looks === "object" && settings.looks ? settings.looks : {};
  const lookInUse = (id) => (styles.some((s) => s.id === looks[id] && s.lookOf === id) ? looks[id] : id);
  styles.forEach((s) => { s.inUse = lookInUse(s.lookOf || s.id) === s.id; });
  const ids = styles.filter((s) => !s.lookOf).map((s) => s.id);
  const want = settings && settings.default;
  const def = ids.includes(want) ? want : ids.includes("web-3d-coin") ? "web-3d-coin" : ids[0] || null;
  // Rotate (Harish, 2026-12-07): each Reel takes the next of these styles (styles.py next_in_rotation)
  const listed = Array.isArray(settings && settings.rotation) ? settings.rotation.filter((x) => ids.includes(x)) : [];
  return { styles, helpers, default: def, rotate: !!(settings && settings.rotate), rotation: listed.length >= 2 ? listed : ids, lookInUse,
    settings: settings || {}, paths: paths.map((t) => t.path) };
}

// ---------------------------------------------------------------- Reel music (Music page)

// Harish's own tracks for Reels (2026-12-08; music_library.py in the bot). assets/music/library.json
// lists them, each with the genres it plays for; the files are AES-encrypted with MUSIC_KEY
// (openssl enc format) because the repo is public. The browser encrypts uploads and decrypts to play.
export const MUSIC_DIR = "assets/music";
export const MUSIC_ID = /^[a-z0-9][a-z0-9-]{0,47}$/;
export async function musicAt(env, sha) {
  const data = await fileAt(env, `${MUSIC_DIR}/library.json`, sha || branch(env), { tracks: [] });
  const tracks = data && Array.isArray(data.tracks) ? data.tracks.filter((t) => t && MUSIC_ID.test(String(t.id || "")) && t.file) : [];
  return { ...(data && typeof data === "object" ? data : {}), tracks };
}
