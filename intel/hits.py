"""Which genres are proven, and which Reels deserve a follow-up (Harish, 2026-12-22). Read from what
analytics already stored: no AI, no Instagram calls.

- proven genres get about 70% of the free Reel turns, the others 30% (genres.pick)
- a Reel past 500 views gets two brand-new stories with the same tension within 3 days
"""
import datetime as dt

from . import analyze, past, stats, store

HIT_VIEWS = 500
FOLLOW_UPS = 2      # new stories per hit
FOLLOW_UP_DAYS = 3  # counted from the day the hit was posted plus one: hits pass 500 views on day one
PROVEN_AT = 1.1     # a genre's views vs our typical Reel, after pulling small samples toward typical
MAX_PROVEN = 5


def settings():
    s = store.settings()
    return {"hit_views": s.get("hit_views", HIT_VIEWS), "follow_ups": s.get("follow_ups", FOLLOW_UPS),
            "follow_up_days": s.get("follow_up_days", FOLLOW_UP_DAYS), "proven_at": s.get("proven_at", PROVEN_AT)}


def _posts():
    return [p for p in store.load(analyze.FILE).get("posts", []) if p.get("kind") == "reel" and p.get("source") == "bot"]


def views(p):
    """The most views any reading of this post has shown."""
    return max([v for v in (p.get("values") or {}).values() if v is not None]
               + [(p.get("latest") or {}).get("views") or 0])


def genre_results():
    """{genre id: {"reels", "estimate", "best"}}: views vs our typical Reel, old account at half weight."""
    now = _posts()
    seen = {p["media_id"] for p in now}
    rows = [(p, 1.0) for p in now] + [(p, past.weight()) for p in past.reels() if p["media_id"] not in seen]
    by = {}
    for p, w in rows:
        if p.get("genre") and p.get("compare_at"):
            by.setdefault(p["genre"], []).append((p["lift"][p["compare_at"]]["log"], w, views(p)))
    sd = stats.spread([x for g in by.values() for x, _, _ in g])
    out = {}
    for g, xs in by.items():
        e = stats.effect([x for x, _, _ in xs], sd, weights=[w for _, w, _ in xs])
        if e:
            out[g] = {"reels": e["n"], "estimate": e["estimate"], "best": max(v for _, _, v in xs)}
    return out


def proven():
    """Genre ids that do better than our typical Reel so far, best first."""
    res = genre_results()
    good = [g for g, r in res.items() if r["estimate"] >= settings()["proven_at"]]
    return sorted(good, key=lambda g: -res[g]["estimate"])[:MAX_PROVEN]


def follow_up(history, now=None):
    """The hit to follow up in this slot, or None: {"media_id", "hook", "views", "genre", "number", ...}."""
    s, now = settings(), now or store.now()
    made = {}
    for h in history:
        if h.get("follow_up_of"):
            made[h["follow_up_of"]] = made.get(h["follow_up_of"], 0) + 1
    since = now - dt.timedelta(days=s["follow_up_days"] + 1)
    # a hit in Viral Trend is followed by the next trend, not by the same one again
    hits = [p for p in _posts() if p.get("genre") != "viral-trend" and views(p) >= s["hit_views"] and made.get(p["media_id"], 0) < s["follow_ups"]
            and p.get("posted_at") and dt.datetime.fromisoformat(p["posted_at"]) >= since]
    if not hits:
        return None
    p = max(hits, key=lambda p: (-made.get(p["media_id"], 0), views(p)))
    from . import content
    rec = store.load(content.FILE).get("posts", {}).get(p["media_id"], {})
    return {"media_id": p["media_id"], "views": views(p), "genre": p.get("genre"), "number": made.get(p["media_id"], 0) + 1,
            "hook": p.get("hook"), "topic": p.get("topic"), "idea": rec.get("idea"), "spine": rec.get("spine")}


def prompt_block(f):
    """What the director is told about a follow-up."""
    import series
    if f.get("genre") in series.SERIES:  # its returning characters and score are the point, so it goes on as the next episode
        return (f"THE LAST HIT WAS AN EPISODE OF THIS SERIES ({f['views']} views; its opening: {str(f.get('hook'))[:200]!r}). This Reel is the "
                "next episode: same two characters and the same pull, with a new race, place, props and numbers.")
    about = "; ".join(f"{k}: {str(f[k])[:500]}" for k in ("hook", "topic", "idea", "spine") if f.get(k))
    return (f"THIS REEL FOLLOWS UP A HIT ({f['views']} views; story {f['number']} of 2 made from it). What the hit was: {about}\n"
            "First name its TENSION in one line: the question or feeling that made people stay (for example \"is this "
            "person good or bad for you?\"). Then invent a brand-new story that runs on that same tension. It is not a "
            "part 2 and not a remake: new characters, new names, new place, new numbers and a new opening line, and it "
            "never mentions the earlier Reel. Someone who saw both should feel \"more of this\", not \"again\". "
            "Write the tension line in meta.json as \"tension\".")
