"""Learning loop: measure each Instagram post once it is a few days old, find which content
types, hooks, topic areas and templates reach the most people, and plan the next post so
it leans on what works while still testing new ideas.

    python main.py learn   -> fetch insights for posts that are old enough, update
                              analytics/insights.json and analytics/report.md

Compliance always wins: the learnings only steer format, hook and topic area. They are
added to the Gemini prompt *below* the brand rules, with an explicit instruction that the
rules come first.
"""
import collections
import datetime as dt
import json
import os
import pathlib
import random
import statistics

import requests

import promo

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
DIR = ROOT / "analytics"
STORE = DIR / "insights.json"  # one record per measured post, keyed by Instagram media id
REPORT = DIR / "report.md"  # human-readable summary of what works
VIEWS = DIR / "reel_views.json"  # every Reel's views at 1 and 7 days (ours and uploads), keyed by media id
PUBLISHED = ROOT / "posts" / "published.json"
GRAPH = os.environ.get("IG_GRAPH", "https://graph.facebook.com/v27.0")
METRICS = ["reach", "saved", "shares", "likes", "comments"]

DEFAULTS = {
    "measure_after_days": 3,  # posts are measured once, at this age, so they compare fairly
    "explore_rate": 0.3,  # share of choices that test something other than the current best
    "min_measured": 5,  # measured posts needed before leaning on the results at all
    "min_per_option": 2,  # posts an option needs before it can be called best or worst
    "window": 30,  # only the newest N measured posts count, so old results fade out
    # score = reach plus bonus points for the actions Instagram rewards with more reach
    "weights": {"reach": 1, "shares": 5, "saved": 3, "comments": 2, "likes": 1},
    "content_types": [
        "step-by-step how-to", "myth vs fact", "common mistakes to avoid", "checklist",
        "simple explainer", "worked example with numbers", "quick rule of thumb",
    ],
    "hook_styles": [
        "direct question", "number or list", "bold clear statement", "common mistake",
        "myth-busting", "relatable everyday situation", "surprising but true fact",
    ],
    "topic_areas": [
        "budgeting", "saving", "emergency fund", "debt", "credit",
        "insurance basics", "money habits and mindset", "financial goals and planning",
    ],
}
DIMENSIONS = {"content_type": "content_types", "hook_style": "hook_styles", "topic_area": "topic_areas"}
# trend-tied = prompted by money news or a search trend; general trends = rides a popular
# non-finance trend, meme or hook in a fun, casual tone (both from trends.py);
# promotional = a creative post about RXT itself (promo.py), told through a promo_angle
ANGLES = ["educational", "trend-tied", "general trends", "promotional"]
OLD_ANGLES = {"evergreen": "educational"}  # earlier name, still found in older logs
TAGS = (*DIMENSIONS, "angle", "promo_angle", "trend", "slot", "post_time", "local_day", "format", "remake_of", "reel_idea", "sequel_of", "follow_up_of", "genre_turn", "series", "reel_length", "hook_mark", "viral_trend", "viral_element", "viral_kept", "opening", "patterns", "spare", "ai_label", "reel_genre", "reel_visual_style", "reel_style_by", "restyle_of", "reel_style", "reel_engine", "reel_director", "reel_format", "source", "trial")  # what each post is logged with, besides topic/template/hook
LABELS = {"content_type": "Content type", "hook_style": "Hook style", "topic_area": "Topic area",
          "template": "Template", "angle": "Angle", "promo_angle": "Promotional angle",
          "slot": "Time slot", "post_time": "Posting time", "format": "Format (carousel or Reel)"}
REEL_METRICS = ["views", "ig_reels_avg_watch_time"]  # extra numbers kept for Reels (not scored)


def settings():
    return {**DEFAULTS, **CFG.get("learning", {})}


def now():
    return dt.datetime.now(dt.timezone.utc)


def load_views():
    try:
        return json.loads(VIEWS.read_text()) if VIEWS.exists() else {}
    except (OSError, ValueError) as e:
        print(f"::warning::{VIEWS.name} unreadable ({e}); starting it again")
        return {}


def load_store():
    return json.loads(STORE.read_text()) if STORE.exists() else {}


def measured_posts(store=None, ready_made=False, reels=False):
    """Measured posts, oldest first, limited to the newest `window`. Ready-made posts from the
    queue (queued.py, tagged reel_style, or source "upload" for our own uploads) are left out unless
    ready_made=True: they show in the report but never steer what Gemini makes next.
    Reels are left out unless reels=True (Harish, 2026-12-13): this is the carousel loop; Reels
    have their own (intel/), and the two never feed each other."""
    store = load_store() if store is None else store
    import slots  # here, not at the top: slots imports this module

    def slot(r):  # posts from before the calendar get their slot from when they went out
        return r.get("slot") or slots.slot_of(dt.datetime.fromisoformat(r["posted_at"]))

    posts = [{**r, "angle": OLD_ANGLES.get(r.get("angle"), r.get("angle")), "slot": slot(r),
              "format": r.get("format") or "carousel"}
             for r in store.values() if r.get("metrics", {}).get("reach") is not None
             and (ready_made or not (r.get("reel_style") or r.get("source") == "upload"))
             and (reels or (r.get("format") or "carousel") != "reel")]
    posts.sort(key=lambda r: r["posted_at"])
    return posts[-settings()["window"]:]


# ---------------------------------------------------------------- fetching insights

class GraphError(Exception):
    def __init__(self, err):
        self.err = err if isinstance(err, dict) else {"message": str(err)}
        super().__init__(self.err.get("message", "Instagram API error"))

    @property
    def paused(self):
        """True when no call was made because Instagram asked us to slow down (fix 9)."""
        return bool(self.err.get("paused"))

    @property
    def permission(self):
        code = self.err.get("code")
        msg = self.err.get("message", "").lower()
        return code in (10, 190) or (isinstance(code, int) and 200 <= code < 300) or "permission" in msg


# The weekly recap reads Instagram once a week and can't wait for a pause to end, so it sets this
# (weekly.run); everything else respects the pause.
IGNORE_PAUSE = False


def instagram_paused_until():
    """When Instagram last limited us, the intelligence layer stops calling it for 6 hours
    (intel/collect.py, analytics/intel/freshness.json). The time that pause ends, or None."""
    try:
        p = json.loads((DIR / "intel" / "freshness.json").read_text())["sources"]["instagram"].get("paused_until")
        return p if p and now() < dt.datetime.fromisoformat(p) else None
    except Exception:
        return None


USAGE = {}  # {"pct": how much of Instagram's hourly allowance is used}, read from its latest answer


def note_usage(headers):
    try:
        u = json.loads(headers.get("x-app-usage") or "{}")
        USAGE["pct"] = max([u.get(k) or 0 for k in ("call_count", "total_cputime", "total_time")])
    except Exception:  # only a hint: never in the way of the answer itself
        pass


def graph_get(path, **params):
    # Harish (2026-12-19, fix 9): the pause used to protect only intel; Learn, the view tracking and
    # the competitor research kept calling Instagram while it was limiting the account
    until = None if IGNORE_PAUSE else instagram_paused_until()
    if until:
        raise GraphError({"message": f"not asked: Instagram asked us to slow down, so calls wait until {until}",
                          "paused": True})
    params["access_token"] = os.environ["IG_TOKEN"]
    r = requests.get(f"{GRAPH}/{path}", params=params, timeout=30)
    note_usage(getattr(r, "headers", None) or {})
    try:
        data = r.json()
    except ValueError:
        data = {}
    if not r.ok or "error" in data:
        raise GraphError(data.get("error") or {"message": r.text[:300]})
    return data


def fetch_metrics(media_id):
    """reach, saved, shares, likes, comments for one post. Falls back to one metric at a
    time if Instagram rejects the combined request (metric names change between versions)."""
    try:
        rows = graph_get(f"{media_id}/insights", metric=",".join(METRICS))["data"]
    except GraphError as e:
        if e.permission:
            raise
        rows = []
        for m in METRICS:
            try:
                rows += graph_get(f"{media_id}/insights", metric=m)["data"]
            except GraphError as e2:
                if e2.permission:
                    raise
                print(f"Metric {m} unavailable for {media_id}: {e2}")
    out = {}
    for row in rows:
        if "values" in row:
            value = (row["values"] or [{}])[0].get("value")
        else:
            value = row.get("total_value", {}).get("value")
        out[row["name"]] = int(value or 0)
    return out if "reach" in out else None


def intel_reading(media_id, checkpoint, snaps=None):
    """The intelligence layer's reading of this post at `checkpoint` ("1d", "3d", "7d"), as
    {metric: number} for the metrics Instagram returned, or {} when intel has none yet.
    Harish (2026-12-19, fix 7): intel (intel/collect.py) already reads every Reel at 1 h, 1, 3, 7
    and 28 days, so the Reel numbers here are taken from it when it has them, and Instagram is
    only asked (as before) when it hasn't."""
    try:
        if snaps is None:
            snaps = json.loads((DIR / "intel" / "snapshots.json").read_text())
        cp = snaps["posts"][media_id]["checkpoints"][checkpoint]
    except Exception:
        return {}
    status = cp.get("metric_status") or {}
    out = {k: v for k, v in (cp.get("metrics") or {}).items()
           if status.get(k) == "measured" and isinstance(v, (int, float))}
    if out and isinstance(cp.get("age_h"), (int, float)):
        out["_age_h"] = cp["age_h"]  # how old the post was when intel read it
    return out


def parse_time(s):
    return dt.datetime.strptime(s.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")


def match_log(media, posted, log):
    """The published.json entry for this Instagram post: by media id, else by publish time."""
    log = [p for p in log if not p.get("old_account")]  # posts of the account we switched away from
    for p in log:
        if p.get("media_id") == media["id"]:
            return p
    best = None
    for p in log:
        if p.get("media_id") or not p.get("at"):
            continue
        gap = abs((dt.datetime.fromisoformat(p["at"]) - posted).total_seconds())
        if gap < 15 * 60 and (best is None or gap < best[0]):
            best = (gap, p)
    return best[1] if best else {}


def sync(classify=None):
    """Measure every carousel that has reached `measure_after_days` and is not measured yet."""
    s = settings()
    if not (os.environ.get("IG_TOKEN") and os.environ.get("IG_USER_ID")):
        print("IG_TOKEN / IG_USER_ID not set, skipping insights")
        return
    store = load_store()
    log = json.loads(PUBLISHED.read_text()) if PUBLISHED.exists() else []
    status = "ok"
    try:
        media = graph_get(f"{os.environ['IG_USER_ID']}/media",
                          fields="id,caption,media_type,timestamp,permalink", limit=50)["data"]
        for m in media:
            # carousels and Reels; single photos only when the bot posted them (our own uploads)
            if m.get("media_type") not in ("CAROUSEL_ALBUM", "VIDEO", "IMAGE"):
                continue
            rec = store.get(m["id"], {})
            if rec.get("metrics"):
                continue  # measured once at the same age, never overwritten
            posted = parse_time(m["timestamp"])
            age = now() - posted
            if age < dt.timedelta(days=s["measure_after_days"]):
                continue
            meta = match_log(m, posted, log)
            if m["media_type"] == "IMAGE" and not meta:
                continue  # a photo someone posted in the app, not one of ours
            fmt = meta.get("format") or {"VIDEO": "reel", "IMAGE": "image"}.get(m["media_type"], "carousel")
            known = intel_reading(m["id"], "3d") if fmt == "reel" else {}
            if all(k in known for k in METRICS + REEL_METRICS):
                # intel's 3-day reading of this Reel (fix 7): the same numbers, no Instagram calls
                metrics = {k: int(known[k] or 0) for k in METRICS + REEL_METRICS}
                if "_age_h" in known:
                    age = dt.timedelta(hours=known["_age_h"])
                print(f"Using the intelligence layer's 3-day reading for Reel {m['id']}")
            else:
                metrics = fetch_metrics(m["id"])
            if metrics is None:
                print(f"No reach reported yet for {m['id']}, will retry next run")
                continue
            if fmt == "reel":
                for extra in REEL_METRICS:
                    if extra in metrics:
                        continue  # already from intel's reading
                    try:
                        row = graph_get(f"{m['id']}/insights", metric=extra)["data"][0]
                        v = (row.get("values") or [{}])[0].get("value") if "values" in row else row.get("total_value", {}).get("value")
                        metrics[extra] = int(v or 0)
                    except (GraphError, IndexError, KeyError) as e:
                        print(f"Reel metric {extra} unavailable for {m['id']}: {e}")
            rec.update({
                "media_id": m["id"], "posted_at": posted.isoformat(), "permalink": m.get("permalink"),
                "caption": (m.get("caption") or "")[:600],
                **{k: meta[k] for k in ("topic", "template", "hook", "folder", *TAGS) if meta.get(k)},
                "format": fmt, "metrics": metrics, "measured_at": now().isoformat(timespec="seconds"),
                "age_days": round(age.total_seconds() / 86400, 1),
            })
            store[m["id"]] = rec
            print(f"Measured {m['id']} ({rec.get('topic', 'untitled')}): {metrics}")
        try:
            track_views(media, log)
        except GraphError:
            raise
        except Exception as e:  # view tracking must never cost this run its carousel measurements
            print(f"::warning::Reel view tracking failed: {e}")
    except GraphError as e:
        if e.paused:
            status = f"Measuring waits: {e}"
        elif any(x in str(e.err).lower() for x in ("api access blocked", "action is blocked", "5258005", "2207051")):
            status = ("Instagram is temporarily blocking this account's API activity (not a permissions "
                      f"problem); measuring resumes once the block lifts. Instagram said: {e}")
        elif e.permission:
            status = ("Instagram refused the insights request. The IG_TOKEN needs the "
                      "instagram_manage_insights permission (and must not be expired). "
                      f"Instagram said: {e}")
        else:
            status = f"Instagram API error: {e}"
        print("::warning::" + status)
    except requests.RequestException as e:  # no answer at all (never print it: the address holds the token)
        status = f"Instagram could not be reached ({type(e).__name__}); what is missing is measured on the next run"
        print("::warning::" + status)

    if classify:
        tag_missing(store, classify)
    DIR.mkdir(exist_ok=True)
    STORE.write_text(json.dumps(store, indent=2, ensure_ascii=False))
    write_report(store, status)


def track_views(media, log):
    """Reel views at 1 and 7 days, for every Reel including our own uploads (Harish, 2026-12-02).
    Reels are judged on views; reach-based scoring stays for carousels. Two calls per Reel in all."""
    views, changed = load_views(), False
    try:
        snaps = json.loads((DIR / "intel" / "snapshots.json").read_text())
    except Exception:
        snaps = {}
    for m in media:
        if m.get("media_type") != "VIDEO":
            continue
        posted = parse_time(m["timestamp"])
        age = (now() - posted).total_seconds() / 86400
        rec = views.get(m["id"], {})
        todo = [k for k, d in (("views_1d", 1), ("views_7d", 7)) if age >= d and k not in rec]
        if not todo:
            continue
        # fix 7: intel's reading at the newest of these ages, when it has one (no Instagram call)
        known = intel_reading(m["id"], todo[-1].split("_")[1], snaps)
        v = known.get("views")
        if v is not None and "_age_h" in known:
            age = known["_age_h"] / 24
        try:
            if v is None:
                row = graph_get(f"{m['id']}/insights", metric="views")["data"][0]
                v = (row.get("values") or [{}])[0].get("value") if "values" in row else row.get("total_value", {}).get("value")
        except (GraphError, IndexError, KeyError) as e:
            if isinstance(e, GraphError) and e.permission:
                raise
            print(f"Views unavailable for {m['id']}: {e}")
            continue
        meta = match_log(m, posted, log)
        rec.update({"media_id": m["id"], "posted_at": posted.isoformat(), "permalink": m.get("permalink"),
                    "caption": (m.get("caption") or "")[:400],
                    **{k: meta[k] for k in ("topic", "hook", "folder", "source", "reel_idea", "sequel_of", "reel_genre", "reel_visual_style", "reel_format") if meta.get(k)}})
        for k in todo:  # a 7-day reading taken late also fills a missing 1-day one, marked with its age
            rec[k] = int(v or 0)
            rec[k + "_age"] = round(age, 1)
        views[m["id"]] = rec
        changed = True
        print(f"Reel views {m['id']} at {age:.1f} days: {v}")
    if changed:
        DIR.mkdir(exist_ok=True)
        VIEWS.write_text(json.dumps(views, indent=2, ensure_ascii=False))


def tag_missing(store, classify):
    """Posts made before tagging existed (or posted by hand) get tagged from their caption."""
    s = settings()
    todo = {k: r for k, r in store.items()
            if r.get("format") != "reel"  # nothing reads these labels on Reels (intel/tags.py labels them for the Reel loop)
            and (any(not r.get(d) for d in DIMENSIONS) or not r.get("hook")) and r.get("tag_answers", 0) < 2}
    if not todo:
        return
    options = "\n".join(f"- {d}: one of {s[key]}" for d, key in DIMENSIONS.items())
    posts = {k: {"topic": r.get("topic"), "caption": r.get("caption")} for k, r in todo.items()}
    prompt = f"""Classify these Instagram carousel posts. For each post id return:
{options}
- topic: a short name for the specific topic
- hook: the post's opening hook line (the first line of the caption if unsure)
Use the exact option wording. Posts: {json.dumps(posts, ensure_ascii=False)}
Return ONLY JSON: {{"<post id>": {{"content_type": "...", "hook_style": "...", "topic_area": "...", "topic": "...", "hook": "..."}}}}"""
    try:
        tags = classify(prompt)
    except Exception as e:
        print("Could not tag old posts:", e)
        return
    for r in todo.values():  # only an answer counts as a try, not a call that failed
        r["tag_answers"] = r.get("tag_answers", 0) + 1
    for k, t in (tags or {}).items():
        if k not in store or not isinstance(t, dict):
            continue
        for d, key in DIMENSIONS.items():
            value = str(t.get(d, "")).strip().lower()
            match = next((o for o in s[key] if o.lower() == value), None)
            if match and not store[k].get(d):
                store[k][d] = match
        for f in ("topic", "hook"):
            if t.get(f) and not store[k].get(f):
                store[k][f] = t[f]


# ---------------------------------------------------------------- scoring

def score(rec):
    w = settings()["weights"]
    return sum(w.get(k, 0) * rec["metrics"].get(k, 0) for k in w)


def scored(posts):
    """Each post with `rel`: its score divided by the typical (median) score, so 1.5 means
    50% better than usual. Comparing to the recent median keeps follower growth from
    making newer posts look better than they are."""
    scores = [score(p) for p in posts]
    mid = statistics.median(scores) if scores else 0
    return [{**p, "score": sc, "rel": (sc / mid) if mid else 1.0} for p, sc in zip(posts, scores)]


def ranking(posts, dim):
    """[(option, avg rel, n posts, avg reach)] best first, for options with enough posts."""
    groups = collections.defaultdict(list)
    for p in posts:
        if p.get(dim):
            groups[p[dim]].append(p)
    rows = [(o, statistics.mean(x["rel"] for x in g), len(g), statistics.mean(x["metrics"]["reach"] for x in g))
            for o, g in groups.items()]
    return sorted(rows, key=lambda r: r[1], reverse=True)


# ---------------------------------------------------------------- planning the next post

def choose(dim, options, history, posts, avoid=None, explore_pick=None, hints=None):
    """Mostly the best-scoring option so far; with probability explore_rate (or while there
    is too little data) something less tested, so new ideas keep getting a fair trial.
    `hints` are options that are outperforming for similar accounts (trends.py): half of
    the tests go to them, the other half to whatever we have tried least."""
    s = settings()
    ranked = [r for r in ranking(posts, dim) if r[2] >= s["min_per_option"] and r[0] in options]
    if avoid:  # e.g. not the same template or topic area two posts in a row
        ranked = [r for r in ranked if r[0] != avoid]
    enough = len(posts) >= s["min_measured"]
    # only exploit an option that beats a typical post; otherwise trying something new is better
    if enough and ranked and ranked[0][1] >= 1.0 and random.random() >= s["explore_rate"]:
        return ranked[0][0], f"best so far ({ranked[0][1]:.2f}x typical over {ranked[0][2]} posts)"
    if explore_pick:
        return explore_pick(), "testing (rotation)"
    counts = collections.Counter(h.get(dim) for h in history)
    pool = [o for o in options if o != avoid] or options
    best = ranked[0][0] if enough and ranked else None
    hinted = [o for o in (hints or []) if o in pool and o != best]
    if hinted and random.random() < 0.5:
        return hinted[0], "testing (working for similar accounts)"
    fewest = min(counts[o] for o in pool)
    return random.choice([o for o in pool if counts[o] == fewest]), "testing (least tried)"


def choose_angle(posts, shares, available, slot=None, today=()):
    """Which of the 4 content types goes into this post: educational (no trend), tied to a
    news/search trend ("trend-tied"), riding a popular non-finance trend ("general trends"),
    or about RXT itself ("promotional"). `shares` = {angle: starting share} for the
    non-educational ones; `available` = the ones usable right now; `today` = types already
    used in today's earlier slots.
    Order of evidence: how each type does in THIS time slot (once every type has enough
    measured posts there), else how it does overall, else the starting shares. Daily caps
    keep a day varied: no type in more than 2 slots, at most 1 promotional post."""
    cfg = CFG.get("schedule", {})
    caps = {a: cfg.get("max_same_type_per_day", 2) for a in ANGLES}
    caps["promotional"] = min(caps["promotional"], cfg.get("max_promotional_per_day", 1))
    today = list(today)
    full = [a for a in ANGLES if today.count(a) >= caps[a]]
    avail = [a for a in ["educational"] + [a for a in ANGLES[1:] if a in available] if a not in full]
    note = f" ({', '.join(full)} already used enough today)" if full else ""
    if not avail:
        return "educational", "every type hit its daily cap" + note
    if len(avail) == 1:
        return avail[0], ("only type available right now" if avail[0] != "educational"
                          else "no safe trend available right now") + note
    s = settings()
    scopes = [("overall", posts)]
    if slot:
        scopes.insert(0, (f"in the {slot} slot", [p for p in posts if p.get("slot") == slot]))
    for scope, pool in scopes:
        rows = {r[0]: r for r in ranking(pool, "angle") if r[2] >= s["min_per_option"] and r[0] in avail}
        if len(rows) == len(avail):
            best = max(rows.values(), key=lambda r: r[1])
            if random.random() >= s["explore_rate"]:
                return best[0], f"best {scope} ({best[1]:.2f}x typical over {best[2]} posts)" + note
            return random.choice([a for a in avail if a != best[0]]), f"testing ({scope} best is {best[0]})" + note
    roll, acc = random.random(), 0.0
    for a in avail:
        if a == "educational":
            continue
        acc += shares.get(a, 0)
        if roll < acc:
            return a, f"testing {a} posts ({shares.get(a, 0):.0%} of posts until there is data)" + note
    if "educational" in avail:
        return "educational", "educational until there is data on the other types" + note
    return random.choice(avail), "testing" + note


def plan(history, templates, explore_template, trend_info=None, slot=None, today=(), want=None):
    """Content type, hook style, topic area, template and angle for the next post, with
    reasons. `trend_info` is trends.current(): today's safe trend picks and the patterns
    that are working for similar accounts. `slot` is the calendar slot being filled and
    `today` the content types already used in today's earlier slots. `want` is a content type
    picked for this slot in the day's plan (dashboard Schedule page): it skips the learning and
    the daily caps, falling back to educational when no safe trend is available for it."""
    s = settings()
    posts = scored(measured_posts())
    last = history[-1] if history else {}
    trend_info = trend_info or {}
    hints = trend_info.get("patterns", {}).get("hints", {})
    picks = trend_info.get("picks") or []
    general = trend_info.get("general_picks") or []
    promo_share = promo.settings()["share"]
    shares = {"trend-tied": trend_info.get("share", 0.3), "general trends": trend_info.get("general_share", 0.2),
              "promotional": promo_share}
    available = [a for a, ok in (("trend-tied", picks), ("general trends", general),
                                 ("promotional", promo_share > 0)) if ok]
    out, why = {}, {}
    if want in ANGLES and (want == "educational" or want in available):
        out["angle"], why["angle"] = want, "picked for this slot in the day's plan"
    else:
        out["angle"], why["angle"] = choose_angle(posts, shares, available, slot, today)
        if want in ANGLES:
            why["angle"] = (f"the day's plan picked {want}, but none is available right now "
                            f"(no safe trend or promotional posts are off); " + why["angle"])
    out["trend"] = None
    out["promo_angle"] = None
    for dim, key in DIMENSIONS.items():
        out[dim], why[dim] = choose(dim, s[key], history, posts, hints=hints.get(dim),
                                    avoid=last.get(dim) if dim == "topic_area" else None)
    if out["angle"] == "promotional":
        out["promo_angle"], why["promo_angle"] = choose("promo_angle", list(promo.settings()["angles"]),
                                                        history, posts)
    elif out["angle"] != "educational":
        # prefer a trend in the planned topic area, else the most relevant one
        pool = picks if out["angle"] == "trend-tied" else general
        pick = next((p for p in pool if p["topic_area"] == out["topic_area"]), pool[0])
        out["trend"], out["topic_area"] = pick, pick["topic_area"]
        why["topic_area"] = f"from the trend: {pick['headline'][:80]}"
    out["template"], why["template"] = choose("template", templates, history, posts,
                                              avoid=last.get("template"), explore_pick=explore_template)
    for k in why:
        print(f"Plan {k}: {out[k]} ({why[k]})")
    return out, why


def prompt_block(chosen):
    """Text added to the Gemini prompt: what has worked, what has not, and this post's plan."""
    s = settings()
    posts = scored(measured_posts())
    lines = []
    if len(posts) >= s["min_measured"]:
        ranked = sorted(posts, key=lambda p: p["rel"], reverse=True)
        k = min(3, len(ranked) // 2)

        def describe(p):
            m = p["metrics"]
            tags = ", ".join(p[d] for d in DIMENSIONS if p.get(d))
            return (f'- "{p.get("hook") or p.get("topic")}" ({tags}): reach {m.get("reach", 0)}, '
                    f'saves {m.get("saved", 0)}, shares {m.get("shares", 0)}')

        lines.append(f"WHAT OUR AUDIENCE RESPONDS TO (from our last {len(posts)} posts, measured "
                     f"{s['measure_after_days']} days after posting):")
        lines.append("Strongest posts:")
        lines += [describe(p) for p in ranked[:k]]
        lines.append("Weakest posts:")
        lines += [describe(p) for p in ranked[-k:]]
        for dim in DIMENSIONS:
            rows = [r for r in ranking(posts, dim) if r[2] >= s["min_per_option"]]
            if len(rows) >= 2:
                lines.append(f"{LABELS[dim]}s, best to worst: "
                             + "; ".join(f"{o} ({rel:.1f}x typical)" for o, rel, _, _ in rows))
        lines.append("Learn from the strongest posts' format and hook, and avoid what made the weakest "
                     "ones fall flat. Do not copy their topics.")
    else:
        lines.append("We are still collecting results on what our audience responds to, so this post "
                     "tests the plan below.")
    lines.append("")
    lines.append("PLAN FOR THIS POST (follow it):")
    lines.append(f"- Content type: {chosen['content_type']}")
    lines.append(f"- Hook style for slide 1: {chosen['hook_style']}")
    lines.append(f"- Topic area: {chosen['topic_area']} (pick a fresh, specific topic inside it)")
    lines.append("The Rules above always come first. Never make a post less accurate, more salesy, "
                 "fear-based, clickbait or closer to personal advice to chase reach. If the plan would "
                 "need that, keep the topic area and use a safer angle.")
    return "\n".join(lines)


# ---------------------------------------------------------------- report

def write_report(store, status="ok"):
    s = settings()
    posts = scored(measured_posts(store, ready_made=True))
    out = ["# What works on Instagram", "",
           f"Updated {now():%Y-%m-%d %H:%M} UTC. Each post is measured once, "
           f"{s['measure_after_days']} days after it goes out. Score = "
           + " + ".join(f"{w}x {k}" for k, w in s["weights"].items())
           + "; \"vs typical\" compares it to the median of the last "
           f"{s['window']} measured posts.", ""]
    if status != "ok":
        out += [f"> **Warning:** {status}", ""]
    out.append(f"Measured posts: **{len(posts)}**"
               + ("" if len(posts) >= s["min_measured"] else
                  f" (the bot starts leaning on results at {s['min_measured']}; until then it rotates "
                  "through every option to collect data)"))
    out.append("")
    if posts:
        ranked = sorted(posts, key=lambda p: p["rel"], reverse=True)
        head = ["| Post | Type | Hook | Topic area | Template | Reach | Saves | Shares | Likes | Comments | vs typical |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]

        def row(p):
            m = p["metrics"]
            name = (p.get("hook") or p.get("topic") or p["media_id"]).replace("|", "/")
            link = f"[{name}]({p['permalink']})" if p.get("permalink") else name
            return (f"| {p['posted_at'][:10]} {link} | {p.get('content_type', '?')} | {p.get('hook_style', '?')} | "
                    f"{p.get('topic_area', '?')} | {p.get('template', '?')} | {m.get('reach', 0)} | {m.get('saved', 0)} | "
                    f"{m.get('shares', 0)} | {m.get('likes', 0)} | {m.get('comments', 0)} | {p['rel']:.2f}x |")

        k = min(5, max(1, len(ranked) // 2))
        out += ["## Best performers", "", *head, *[row(p) for p in ranked[:k]], ""]
        if len(ranked) > 1:
            out += ["## Worst performers", "", *head, *[row(p) for p in ranked[::-1][:k]], ""]
        for dim in ["format", "slot", "post_time", *DIMENSIONS, "template", "angle", "promo_angle"]:
            rows = ranking(posts, dim)
            if rows:
                out += [f"## {LABELS[dim]}", "", "| Option | Posts | Avg reach | vs typical |", "|---|---|---|---|"]
                out += [f"| {o} | {n} | {reach:.0f} | {rel:.2f}x |" for o, rel, n, reach in rows]
                out.append("")
        cells = collections.defaultdict(list)  # which content type works in which slot
        for p in posts:
            if p.get("slot") and p.get("angle"):
                cells[(p["slot"], p["angle"])].append(p["rel"])
        if cells:
            used = sorted({a for _, a in cells}, key=ANGLES.index if all(a in ANGLES for _, a in cells) else str)
            out += ["## Content type by time slot (vs typical, posts)", "",
                    "| Slot | " + " | ".join(used) + " |", "|---" * (len(used) + 1) + "|"]
            for sl in sorted({sl for sl, _ in cells}):
                out.append(f"| {sl} | " + " | ".join(
                    f"{statistics.mean(cells[(sl, a)]):.2f}x ({len(cells[(sl, a)])})" if cells.get((sl, a)) else "-"
                    for a in used) + " |")
            out.append("")
    DIR.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(out) + "\n")
