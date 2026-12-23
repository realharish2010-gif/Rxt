"""Instagram trend intelligence: which Reel FORMATS and creative patterns are working on Instagram right
now, scored for RXT and turned into ready-to-make Reel opportunities. Formats only: no news, money
news, holidays/festivals or broad search trends (Harish's rule: Reels never get news; the news and
general-trend carousels keep their own pipeline in trends.py).

Sources (permitted, public, attributed):
  observed  public Reels of viral-format accounts across niches, big international and Indian ones plus
            Tamil Nadu ones (Harish, 2026-12-22) (Instagram Graph API Business
            Discovery: caption, likes, comments, link; Instagram gives no views/saves for other
            accounts). A Reel counts as a hit when it beats its own account's median engagement.
  reported  Instagram's own creator guidance and published Instagram trend write-ups, found by a
            web search, once worldwide and once for Tamil Nadu; every claim keeps its source URL.
  ours      how RXT's own Reels did when they used a format (from analytics).
  predicted Gemini's judgement (fit, shareability, ...): always labelled as a prediction.
Hashtag search is not used: it needs Meta's Public Content Access feature, which this app does not
have (it failed on every call until it was removed on 2026-11-29).

Files (analytics/intel/trends/):
  formats.json        catalogue: structure, why it works, evidence with sources and dates, lifecycle
                      (emerging / growing / popular / saturated / declining) with history, scores
  opportunities.json  formats adapted into RXT Reel packages (3 hooks, script, direction, caption,
                      CTA, window), status new / used / expired
Runs every 3 days (config intel.trends_every_hours); costs ~30 Instagram calls and 5 AI calls.
"""
import collections
import datetime as dt
import json
import os
import re
import statistics

import learning

from . import store

FORMATS, OPPS = "trends/formats.json", "trends/opportunities.json"
# viral formats across niches, not just finance (Harish, 2026-12-13); edit in config intel.trend_accounts.
# 2026-12-15: "warikoo" was not an Instagram account (business discovery refused it); his handle is ankurwarikoo.
ACCOUNTS = [
    "9gag", "ladbible", "unilad", "sarcastic_us", "ghantaa", "filtercopy", "bhuvan.bam22", "zakirkhan_208",
    "kushakapila", "zachking", "khaby00", "mrbeast", "mkbhd", "dhruvrathee", "ishansharma7390", "ankurwarikoo",
    "financewithsharan", "tanmaybhat",
    # 2026-12-22: Indian money creators and an Indian animator (animated Reels, like ours)
    "ca.sakchijain", "casarthakahuja", "logokuhe",
]
# what goes viral in Tamil Nadu (Harish, 2026-12-22): Chennai and Tamil meme pages, Tamil comedy and a
# Tamil money creator. Edit in config intel.trend_local_accounts. One that Instagram refuses (renamed,
# or not a creator account) is skipped for a week at a time, and shows under errors on the Trends page.
LOCAL_ACCOUNTS = [
    "chennaimemes", "chennai_seigai", "tamilmemes_3", "nakkalites", "parithabangal__official", "kaathadi_club",
    "samosa_mookka", "irjbalaji", "aravindkaasu",
]
MAX_AGE_DAYS = 45  # a hit posted longer ago than this says nothing about what works now
EXCLUDE = re.compile(r"(?i)\b(news|breaking|budget 20\d\d|rbi|sebi|repo rate|election|diwali|holi|christmas|"
                     r"new year|pongal|deepavali|valentine|independence day|festival|stock tip|ipo|crypto|politic)")
STAGES = ["emerging", "growing", "popular", "saturated", "declining"]
FACTORS = {  # name: (weight, observed or predicted)
    "instagram_relevance": (1.0, "predicted"), "popularity": (1.5, "observed"), "momentum": (1.5, "observed"),
    "audience_relevance": (1.2, "predicted"), "shareability": (1.2, "predicted"), "save_potential": (0.8, "predicted"),
    "retention_potential": (1.2, "predicted"), "brand_compatibility": (1.2, "predicted"),
    "freshness": (1.0, "predicted"), "ease_of_adaptation": (1.0, "predicted"),
}


def settings():
    s = store.settings()
    local = s.get("trend_local_accounts", LOCAL_ACCOUNTS)
    return {"accounts": list(dict.fromkeys([*local, *s.get("trend_accounts", ACCOUNTS)])),
            "local": {a.lower() for a in local}, "local_opportunities": s.get("trend_local_opportunities", 2),
            "every_hours": s.get("trends_every_hours", 72),
            "hit_at": s.get("trend_hit_at", 1.8), "cooldown_days": s.get("trend_cooldown_days", 14),
            "opportunities": s.get("trend_opportunities", 6)}


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]


def posted_on(url=None, timestamp=None):
    """The day a Reel went up (UTC): from Instagram's timestamp, else from its link. The code in an
    Instagram link holds the post's id, and the id holds the time it was made. None if unreadable."""
    try:
        if timestamp:
            return dt.datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%S%z").astimezone(dt.timezone.utc)
        code = re.search(r"instagram\.com/(?:[\w.]+/)?(?:reels?|p|tv)/([\w-]+)", url or "").group(1)[:11]
        n = 0
        for c in code:
            n = n * 64 + "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_".index(c)
        t = dt.datetime.fromtimestamp(((n >> 23) + 1314220021721) / 1000, dt.timezone.utc)
        return t if t <= store.now() + dt.timedelta(days=1) else None
    except (AttributeError, ValueError, OverflowError, OSError):
        return None


def repair_dates(fmts):
    """Until 2026-12-22 every observed Reel was dated by the day we found it, so months-old Reels looked
    new and every format "emerging". Puts the real day in, and keeps the day we found it as "found"."""
    n = 0
    for f in fmts.values():
        for e in f.get("evidence", []):
            if e.get("kind") == "observed" and not e.get("found"):
                t = posted_on(e.get("url"))
                if t:
                    e["found"], e["date"], n = e["date"], store.iso(t), n + 1
    if n:
        print(f"Trends: put the real posting day on {n} Reels")
    return n


# ---------------------------------------------------------------- observed: viral-format accounts

def account_reels(accounts, budget, paused):
    uid = os.environ["IG_USER_ID"]
    fields = "id,caption,media_type,media_product_type,like_count,comments_count,timestamp,permalink"
    out, errors = [], []
    for name in accounts:
        if paused.get(name) and store.now() < dt.datetime.fromisoformat(paused[name]):
            continue
        if budget <= 0:
            break
        budget -= 1
        try:
            ask = lambda k: learning.graph_get(uid, fields=f"business_discovery.username({name}){{username,followers_count,media.limit({k}){{{fields}}}}}")
            try:
                d = ask(25)
            except learning.GraphError as e:
                if "reduce the amount of data" not in str(e).lower() or budget <= 0:
                    raise
                budget -= 1  # a very busy account: Instagram gives fewer of its posts at a time
                d = ask(10)
        except learning.GraphError as e:
            errors.append(f"@{name}: {e}")
            from .collect import BLOCKED
            if any(b in str(e).lower() for b in BLOCKED) or e.err.get("code") == 190:
                raise  # Instagram is limiting us or the token is bad: stop, don't blame the account
            paused[name] = store.iso(store.now() + dt.timedelta(days=7))  # not a business/creator account, or renamed
            continue
        bd = d.get("business_discovery", {})
        media = [m for m in bd.get("media", {}).get("data", []) if m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO"]
        eng = [(m.get("like_count") or 0) + 3 * (m.get("comments_count") or 0) for m in media]
        if len(media) < 5:
            continue
        med = statistics.median(eng) or 1
        for m, e in zip(media, eng):
            m.update(account=bd.get("username", name), followers=bd.get("followers_count"), rel=round(e / med, 2))
            out.append(m)
    return out, errors


# ---------------------------------------------------------------- AI helpers

ENGINES = {}  # step -> "claude" or "gemini", shown on the Trends page


def gemini_json(prompt, check=None, step="trends"):
    """Claude first (intel/ai.py), Gemini as the backup. Kept under this name for the tests."""
    from . import ai
    data, ENGINES[step] = ai.ask_json(prompt, step, check)
    return data


def grounded(prompt):
    """A Gemini call with Google Search grounding. Returns (text, [{"url", "title"}])."""
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    import main
    last = None
    for model in main.candidate_models(client):
        try:
            r = client.models.generate_content(model=model, contents=prompt, config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())]))
            src = []
            for c in (r.candidates or []):
                gm = getattr(c, "grounding_metadata", None)
                for ch in (getattr(gm, "grounding_chunks", None) or []):
                    web = getattr(ch, "web", None)
                    if web and web.uri:
                        src.append({"url": web.uri, "title": web.title})
            return r.text or "", src
        except Exception as e:
            print(f"Grounded search on {model} failed: {e}")
            last = e
    raise last


def parse_json(text):
    m = re.search(r"\{.*\}|\[.*\]", text or "", re.S)
    return json.loads(m.group(0)) if m else None


# ---------------------------------------------------------------- research

def classify_hits(hits, catalogue):
    """Group outperforming Reels into named formats (structure only, never their topic)."""
    if not hits:
        return {}
    items = {m["id"]: {"account": m["account"], "caption": (m.get("caption") or "")[:400], "x_own_median": m["rel"]}
             for m in hits[:40]}
    known = {f["id"]: f["name"] for f in catalogue.values()}
    prompt = f"""You study Instagram Reels to find reusable FORMATS (how a Reel is built), not topics.
For each Reel below (caption only; its engagement vs its own account's usual), name its format in a few
words (e.g. "POV relatable situation", "expectation vs reality", "one-take visual trick", "rating things
1-10", "street interview", "fake movie trailer", "text-on-screen storytime", "before and after reveal").
Reuse a known format id when it is the same format. Known formats: {json.dumps(known, ensure_ascii=False)}
Captions may be in Tamil or Tamil written in English letters: read them as such, name the format in English.
Skip (format null) anything that is news, politics, a holiday/festival, a giveaway or an ad.
Reels: {json.dumps(items, ensure_ascii=False)}
Return ONLY JSON: {{"<reel id>": {{"format_id": "<known id or null>", "format": "<name or null>",
"structure": "<the beats in order, max 25 words>", "hook_pattern": "<how the first 2 seconds grab, max 15 words>"}}}}"""
    return gemini_json(prompt, lambda d: isinstance(d, dict), step="classify") or {}


WORLD = """Search the web for what is working on Instagram Reels RIGHT NOW (last 30 days): Reel formats,
structures, hook patterns, editing and transition styles, and what makes Reels get shared, saved and
rewatched."""
TAMIL_NADU = """Search the web for what is going viral on Instagram Reels in TAMIL NADU right now (last 30 days),
in English and in Tamil (for example "Tamil viral reels", "Chennai Instagram trend", "Tamil memes trend", names of
Tamil Reel creators): the Reel formats, skit set-ups, running jokes, dialogue patterns and everyday local
situations (families, hostels, buses, tea shops, weddings, offices, salary day) that people in Tamil Nadu are
sharing. Local newspapers, creator interviews and Tamil meme pages are good sources. Only what is really popular
there, described as a format that can be reused; never a film's, song's or person's name as the format."""


def research_reported(catalogue, local=False):
    names = [f["name"] for f in catalogue.values()][-60:]
    prompt = f"""{TAMIL_NADU if local else WORLD} REEL formats only (not carousel or posting strategies, not repurposing tips). Prefer Instagram's own creator guidance (@creators, the Instagram
blog, Adam Mosseri's updates) and recent Instagram trend reports from social media publications.
ONLY Instagram-native content formats. EXCLUDE: news, finance news, holidays/festivals/seasonal events,
trending audio names, politics, generic internet discussion.
Formats we already track: {names}
Return ONLY a JSON list (max {6 if local else 10}) of: {{"format": "<name>", "structure": "<beats, max 25 words>",
"why": "<why it holds attention, max 25 words>", "hook_pattern": "<max 15 words>",
"editing": "<editing/transition style, max 15 words>", "stage_hint": "emerging|growing|popular|saturated|declining",
"evidence": "<what the source says, max 25 words>", "source_title": "<page title>", "source_url": "<the page's https URL>"}}"""
    from . import ai
    ok, why = ai.claude_ready()
    if ok:  # Claude with its own web search; every item names the page it came from
        try:
            data = ai.claude_json(prompt, "research-local" if local else "research", web=True, check=lambda d: isinstance(d, list))
            ENGINES["research"] = "claude"
            sources, seen = [], set()
            for r in data:
                u = r.get("source_url") if isinstance(r, dict) else None
                if isinstance(u, str) and u.startswith("https://") and u not in seen:
                    seen.add(u)
                    sources.append({"url": u, "title": r.get("source_title")})
            return [r for r in data if isinstance(r, dict)], sources
        except Exception as e:
            print(f"::warning::Claude web research failed, using Gemini search: {e}")
    else:
        print(f"research: using Gemini search ({why})")
    ENGINES["research"] = "gemini"
    text, sources = grounded(prompt)
    data = parse_json(text)
    return (data if isinstance(data, list) else []), sources


def score_formats(formats):
    """Predicted factors from Gemini; observed factors are computed in code."""
    brand = store.CFG.get("niche", "")
    items = {f["id"]: {"name": f["name"], "structure": f.get("structure"), "why": f.get("why")} for f in formats}
    prompt = f"""Score each Instagram Reel format 0-10 for how well it would work for this account, as a prediction.
Account: {store.CFG.get('brand')} ({store.CFG.get('handle')}): {brand}
Its Reels are entertainment-first 3D animated stories with a cartoon coin mascot ("Buddy"), rendered in
Blender (no live-action filming, no real people on camera, no trending audio), with one real money lesson
as the payoff. Its team is in Chennai and many of its posts are in Tamil, so people in Tamil Nadu are a big
part of its audience, next to the rest of India. Factors: instagram_relevance, audience_relevance, shareability, save_potential,
retention_potential, brand_compatibility (calm, trustworthy, no fear or hype, no misleading claims),
ease_of_adaptation (can it be done as an animated Reel?). Also saturation 0-10 (10 = everyone is doing it).
Formats: {json.dumps(items, ensure_ascii=False)}
Return ONLY JSON: {{"<id>": {{"instagram_relevance": n, "audience_relevance": n, "shareability": n,
"save_potential": n, "retention_potential": n, "brand_compatibility": n, "ease_of_adaptation": n,
"saturation": n, "fit_note": "<max 20 words>"}}}}"""
    return gemini_json(prompt, lambda d: isinstance(d, dict), step="scoring") or {}


def lifecycle(f):
    """Stage from the evidence over time (observed), with the source's own hint as a tiebreak."""
    seen = sorted(e["date"][:10] for e in f["evidence"])
    today = store.now().date()
    recent = sum(1 for d in seen if dt.date.fromisoformat(d) >= today - dt.timedelta(days=10))
    older = sum(1 for d in seen if today - dt.timedelta(days=30) <= dt.date.fromisoformat(d) < today - dt.timedelta(days=10))
    accounts = {e.get("account") for e in f["evidence"] if e.get("account")}
    first = dt.date.fromisoformat(seen[0]) if seen else today
    sat = (f.get("predicted") or {}).get("saturation", 5)
    if recent == 0 and seen:  # nothing new in 10 days: whatever it was, it is not rising now
        return "declining"
    if sat >= 8 and len(accounts) >= 3:
        return "saturated"
    if len(accounts) >= 4 or recent >= 6:
        return "popular"
    if (today - first).days <= 10:
        return "emerging"
    if recent > older:
        return "growing"
    return f.get("stage_hint") or "popular"


def total_score(f):
    p = f.get("predicted") or {}
    obs = f.get("observed") or {}
    vals = {**{k: p.get(k) for k in FACTORS}, **obs}
    num = den = 0.0
    for k, (w, _) in FACTORS.items():
        if isinstance(vals.get(k), (int, float)):
            num, den = num + w * vals[k], den + w
    return round(num / den, 1) if den else None


WEB_RETRY_HOURS = 12  # when the web part failed, look again this soon instead of in every_hours (3 days)
IDEAS_RETRY_HOURS = 6  # a failed Reel ideas step is retried this often (fix 13)


def refresh(force=False):
    s = settings()
    cat = store.load(FORMATS)
    fmts = cat.setdefault("formats", {})
    last = cat.get("researched_at")
    every = min(WEB_RETRY_HOURS, s["every_hours"]) if cat.get("web_failed") else s["every_hours"]
    if last and not cat.get("local_since"):
        force = True  # Tamil Nadu was never looked at yet (added 2026-12-22): do it now, not in 3 days
    if not force and last and store.now() - dt.datetime.fromisoformat(last) < dt.timedelta(hours=every):
        print(f"Trend research is fresh (last {last}); next in {every} h")
        opp = store.load(OPPS)
        if opp.get("generated_for") != last:  # the ideas step failed last time: retry only that
            # Harish (2026-12-19, fix 13): at most once every 6 hours, not one AI call every hour
            tried = opp.get("ideas_tried_at")
            if tried and store.now() - dt.datetime.fromisoformat(tried) < dt.timedelta(hours=IDEAS_RETRY_HOURS):
                print(f"The Reel ideas step failed at {tried}; it tries again {IDEAS_RETRY_HOURS} h after that")
            else:
                opportunities(cat)
        return
    from . import ai
    if not os.environ.get("GEMINI_API_KEY") and not ai.claude_ready()[0]:
        store.mark("trends", False, "neither Claude nor GEMINI_API_KEY is available")
        return
    today, errors = store.iso(), []
    repair_dates(fmts)
    is_local = lambda account: (account or "").lower() in s.get("local", ())
    # observed
    hits = []
    from . import collect
    if collect.paused_until():
        errors.append(f"Instagram: skipped, paused until {collect.paused_until()} (Instagram was limiting us)")
    elif os.environ.get("IG_TOKEN") and os.environ.get("IG_USER_ID"):
        try:
            reels, errs = account_reels(s["accounts"], len(s["accounts"]), cat.setdefault("paused", {}))
            errors += errs
            for m in reels:
                m["posted"] = posted_on(m.get("permalink"), m.get("timestamp"))
            fresh = store.now() - dt.timedelta(days=MAX_AGE_DAYS)
            hits = [m for m in reels if m["rel"] >= s["hit_at"] and not EXCLUDE.search(m.get("caption") or "")
                    and (m["posted"] is None or m["posted"] >= fresh)]
            hits.sort(key=lambda m: m["rel"], reverse=True)
            near = [m for m in hits if is_local(m["account"])][:15]  # room for local hits among the 40 looked at
            hits = near + [m for m in hits if m not in near]
            cat["accounts_checked"] = sorted({m["account"] for m in reels})
        except learning.GraphError as e:
            errors.append(f"Instagram: {e}")
            if any(b in str(e).lower() for b in collect.BLOCKED):
                collect.pause(str(e))  # same 6-hour pause the collector uses, so posting is not affected
    tags = classify_hits(hits, fmts) if hits else {}
    for m in hits:
        t = tags.get(m["id"]) or {}
        if not t.get("format"):
            continue
        fid = t.get("format_id") if t.get("format_id") in fmts else slug(t["format"])
        f = fmts.setdefault(fid, {"id": fid, "name": t["format"], "first_seen": today, "evidence": [], "stage_history": []})
        f.setdefault("structure", t.get("structure"))
        f.setdefault("hook_pattern", t.get("hook_pattern"))
        if not any(e.get("url") == m.get("permalink") for e in f["evidence"]):
            f["evidence"].append({"kind": "observed", "date": store.iso(m["posted"]) if m.get("posted") else today, "found": today,
                                  **({"local": True} if is_local(m["account"]) else {}),
                                  "account": m["account"], "url": m.get("permalink"),
                                  "metric": f"{m['rel']}x its account's usual likes+comments",
                                  "likes": m.get("like_count"), "comments": m.get("comments_count")})
    # reported
    try:
        rep, sources = research_reported(fmts)
        try:  # a second search only for Tamil Nadu; if it fails, the worldwide one still counts
            near, more = research_reported(fmts, local=True)
            rep += [{**r, "local": True} for r in near]
            sources += more
        except Exception as e:
            errors.append(f"Tamil Nadu research: {e}")
        for r in rep:
            if not r.get("format") or EXCLUDE.search(json.dumps(r)):
                continue
            fid = slug(r["format"])
            match = next((k for k, f in fmts.items() if slug(f["name"]) == fid), None)
            f = fmts.setdefault(match or fid, {"id": match or fid, "name": r["format"], "first_seen": today,
                                               "evidence": [], "stage_history": []})
            for k in ("structure", "why", "hook_pattern", "editing"):
                if r.get(k) and not f.get(k):
                    f[k] = r[k]
            f["stage_hint"] = r.get("stage_hint")
            src = ({"url": r["source_url"], "title": r.get("source_title")} if isinstance(r.get("source_url"), str)
                   and r["source_url"].startswith("https://") else None) or next((x for x in sources if r.get("source_title") and x.get("title") and
                        r["source_title"].lower()[:30] in x["title"].lower()), sources[0] if sources else {})
            ev = {"kind": "reported", "date": today, **({"local": True} if r.get("local") else {}), "claim": r.get("evidence"),
                  "source": src.get("title") or r.get("source_title"), "url": src.get("url")}
            same = next((e for e in f["evidence"] if e["kind"] == "reported" and e.get("url") == ev["url"]
                         and (e.get("claim") or "").strip().lower() == (ev["claim"] or "").strip().lower()), None)
            if same:  # the same article saying the same thing is not new evidence
                same["last_checked"] = today
            else:
                f["evidence"].append(ev)
        cat["sources_last_run"] = sources[:20]
        cat.pop("web_failed", None)
    except Exception as e:
        errors.append(f"Web research: {e}")
        cat["web_failed"] = today
    # score + lifecycle
    live = [f for f in fmts.values() if f["evidence"]]
    pred = {}
    try:
        pred = score_formats(live) if live else {}
    except Exception as e:
        errors.append(f"Scoring: {e}")
    for f in live:
        if f["id"] in pred:
            f["predicted"] = {k: v for k, v in pred[f["id"]].items() if isinstance(v, (int, float)) or k == "fit_note"}
        obs_acc = {e.get("account") for e in f["evidence"] if e["kind"] == "observed"}
        rec10 = sum(1 for e in f["evidence"] if e["date"] >= store.iso(store.now() - dt.timedelta(days=10)))
        prev10 = sum(1 for e in f["evidence"] if store.iso(store.now() - dt.timedelta(days=20)) <= e["date"] < store.iso(store.now() - dt.timedelta(days=10)))
        f["observed"] = {"popularity": min(10, 2 * len(obs_acc) + sum(e["kind"] == "reported" for e in f["evidence"])),
                         "momentum": max(0, min(10, 5 + 2 * (rec10 - prev10))),
                         "freshness": max(0, 10 - (f.get("predicted") or {}).get("saturation", 5))}
        f["local"] = any(e.get("local") for e in f["evidence"])
        stage = lifecycle(f)
        if not f["stage_history"] or f["stage_history"][-1]["stage"] != stage:
            f["stage_history"].append({"stage": stage, "date": today})
        f["stage"] = stage
        f["score"] = total_score(f)
        f["last_seen"] = max(e["date"] for e in f["evidence"])
        f["confidence"] = "high" if len(f["evidence"]) >= 5 and obs_acc else "medium" if len(f["evidence"]) >= 2 else "low"
    cat["researched_at"] = today
    cat.setdefault("local_since", today)
    cat["errors"] = errors[-20:]
    cat["factors"] = {k: v[1] for k, v in FACTORS.items()}
    cat["engines"] = dict(ENGINES)
    store.save(FORMATS, cat)
    store.mark("trends", not (errors and not live), "; ".join(errors)[:300] or f"{len(live)} formats tracked")
    print(f"Trend research: {len(hits)} hit Reels, {len(live)} formats, {len(errors)} errors")
    opportunities(cat)


def opportunities(cat=None):
    """Top formats that RXT has not just used, adapted into Reel packages for every genre to draw on."""
    s = settings()
    cat = cat or store.load(FORMATS)
    opp = store.load(OPPS)
    items = opp.setdefault("items", [])
    now = store.now()
    for o in items:  # stale ideas go; used ones stay as history
        if o["status"] == "new" and now - dt.datetime.fromisoformat(o["created"]) > dt.timedelta(days=10):
            o["status"] = "expired"
    recently = {o["format_id"] for o in items if o["status"] == "used"
                and now - dt.datetime.fromisoformat(o.get("used_at") or o["created"]) < dt.timedelta(days=s["cooldown_days"])}
    open_ = {o["format_id"] for o in items if o["status"] == "new"}
    pool = [f for f in cat.get("formats", {}).values() if f.get("score") and f.get("stage") not in ("declining", "saturated")
            and f["id"] not in recently and f["id"] not in open_]
    pool.sort(key=lambda f: f["score"], reverse=True)
    # each research round brings at least 2 fresh ideas, even while older ones wait unused (4 waiting ideas
    # once blocked every new one for 10 days), and some of the open ones are always from Tamil Nadu
    room = max(2, s["opportunities"] - len(open_))
    want = max(0, s.get("local_opportunities", 2) - sum(o["status"] == "new" and bool(o.get("local")) for o in items))
    near = [f for f in pool if f.get("local")][:min(want, room)]
    pick = near + [f for f in pool if f not in near][:room - len(near)]
    if not pick:
        opp["generated_for"] = cat.get("researched_at")
        store.save(OPPS, opp)
        return
    strategy = store.load("learning/strategy.json")
    genres = sorted(p.stem for p in (store.ROOT / "reel_genres").glob("*.md") if p.stem.lower() != "readme")
    slots_ = (store.load("learning/beliefs.json").get("beliefs", {}).get("views", {}).get("account", {}).get("slot") or {})
    ranked = sorted(((o, e) for o, e in slots_.items() if e["n"] >= 3), key=lambda x: -x[1]["estimate"])
    best_slot = (f"{ranked[0][0]} (best so far for Reels, {ranked[0][1]['estimate']}x typical, {ranked[0][1]['confidence']} confidence)"
                 if ranked else f"{(store.CFG.get('reels', {}).get('slots') or ['evening'])[0]} (default Reel slot; not enough data to pick)")
    fmt = {f["id"]: {k: f.get(k) for k in ("name", "structure", "why", "hook_pattern", "editing", "stage", "local")} for f in pick}
    prompt = f"""Turn each Instagram Reel format into an ORIGINAL Reel idea for {store.CFG.get('brand')} ({store.CFG.get('handle')}).
Account: {store.CFG.get('niche')}
Voice: {store.CFG.get('voice')}. RULES (always win): {store.CFG.get('rules')}
Reels are entertainment-first animated stories (cartoon coin mascot "Buddy", Blender 3D, any visual style),
with one real, general money lesson as the payoff. No news, no holidays, no trending audio, no copying any
creator's content: use only the format's structure. Never: live rupee counters, two-friends/same-salary
comparisons, guess-the-number. Feel native to Instagram, not like an ad.
What our audience responds to so far: {json.dumps({k: strategy.get(k) for k in ("levers", "winners")}, ensure_ascii=False)[:1500]}
Formats marked "local" are popular in Tamil Nadu: set those ideas in everyday Tamil Nadu life (places, food,
family, how people talk about money there) while keeping every line in simple English.
Our genres (say which fit): {genres}
Formats: {json.dumps(fmt, ensure_ascii=False)}
Return ONLY JSON: {{"<format id>": {{"title": "...", "adaptation": "<how RXT does this format, max 40 words>",
"hooks": ["...", "...", "..."], "script": ["<on-screen line or beat>", "..."], "direction": "<visual and editing
direction that works in any of our styles, max 40 words>", "caption": "...", "cta": "...",
"fits_genres": ["<genre id>", "..."], "shareability_note": "<max 15 words>"}}}}"""
    opp["ideas_tried_at"] = store.iso()  # when a failure may be retried (refresh, fix 13)
    try:
        got = gemini_json(prompt, lambda d: isinstance(d, dict), step="ideas")
    except Exception as e:
        store.save(OPPS, opp)
        store.mark("opportunities", False, str(e))
        return
    for fid, o in (got or {}).items():
        f = cat["formats"].get(fid)
        o = clean_opportunity(o, genres)
        if fid not in fmt or not f or not o:  # only the formats we asked about, only well-formed ideas
            continue
        items.append({"id": f"{fid}-{now:%Y%m%d}", "format_id": fid, "format": f["name"], "created": store.iso(),
                      "local": bool(f.get("local")),
                      "status": "new", "score": f["score"], "stage": f["stage"], "confidence": f.get("confidence"),
                      "why": f.get("why"), "evidence": f["evidence"][-5:], "window": best_slot,
                      **o,
                      "label": "AI-generated idea from observed/reported evidence; predicted, not yet tested on RXT"})
    waiting = sorted((o for o in items if o["status"] == "new"), key=lambda o: o["created"])
    for o in waiting[:max(0, len(waiting) - s["opportunities"])]:  # the oldest unused ideas make room
        o["status"] = "expired"
    opp["items"] = items[-80:]
    if not any(o["format_id"] in fmt and o["status"] == "new" and o["id"].endswith(f"{now:%Y%m%d}") for o in items):
        store.save(OPPS, opp)  # nothing usable came back: left for the next run to retry
        store.mark("opportunities", False, "the AI returned no usable Reel ideas; retrying next run")
        return
    opp["generated_for"] = cat.get("researched_at")
    store.save(OPPS, opp)
    store.mark("opportunities", True, f"{sum(o['status'] == 'new' for o in items)} open")


def for_genre(genre, k=2):
    """Open opportunities that fit a genre (all genres can use format-agnostic ones)."""
    items = [o for o in store.load(OPPS).get("items", []) if o["status"] == "new"]
    fit = [o for o in items if genre and genre in (o.get("fits_genres") or [])]
    # Harish (2026-12-23): genres are no fence, so ideas first meant for another genre come last but do come
    rest = [o for o in items if o not in fit]
    ranked = sorted(fit, key=lambda o: -(o.get("score") or 0)) + sorted(rest, key=lambda o: -(o.get("score") or 0))
    top = ranked[:k]
    near = next((o for o in ranked if o.get("local")), None)
    if near and k > 1 and not any(o.get("local") for o in top):  # one of the two is from Tamil Nadu when one fits
        top[-1] = near
    return top


def get_open(opp_id):
    """The open (not yet used or expired) opportunity with this id, or None. Used when Harish presses
    "Make this Reel" on the Trends page (OPPORTUNITY on the calendar run)."""
    for o in store.load(OPPS).get("items", []):
        if o.get("id") == opp_id and o.get("status") == "new":
            return o
    return None


def mark_used(opp_id, media_or_folder, also=()):
    """Record that a Reel used an opportunity. Returns the opportunity, or None when the id is not one we
    offered (the model may write anything) or another Reel already used it."""
    opp = store.load(OPPS)
    mine = {media_or_folder, *also} - {None}
    for o in opp.get("items", []):
        if o["id"] != opp_id:
            continue
        if o["status"] == "used":
            return o if o.get("used_by") in mine else None
        if o["status"] != "new":
            return None
        o.update(status="used", used_at=store.iso(), used_by=media_or_folder)
        store.save(OPPS, opp)
        return o
    return None


def clean_opportunity(o, genres):
    """Keep a model-written idea only if it has the right shape and stays formats-only (no news etc.)."""
    if not isinstance(o, dict):
        return None
    txt = lambda v, n=400: v.strip()[:n] if isinstance(v, str) and v.strip() else None
    script = o.get("script")
    if isinstance(script, str):
        script = [ln for ln in script.split("\n")]
    out = {
        "title": txt(o.get("title"), 120), "adaptation": txt(o.get("adaptation")),
        "hooks": [h for h in (txt(x, 160) for x in (o.get("hooks") if isinstance(o.get("hooks"), list) else [])) if h][:3],
        "script": [b for b in (txt(x, 200) for x in (script if isinstance(script, list) else [])) if b][:20],
        "direction": txt(o.get("direction")), "caption": txt(o.get("caption"), 1000), "cta": txt(o.get("cta"), 200),
        "fits_genres": [g for g in (o.get("fits_genres") if isinstance(o.get("fits_genres"), list) else []) if g in genres],
        "shareability_note": txt(o.get("shareability_note"), 160),
    }
    if not out["title"] or len(out["hooks"]) < 3 or not out["script"] or EXCLUDE.search(json.dumps(out, ensure_ascii=False)):
        return None
    return out
