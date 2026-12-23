"""Does taking part in trends directly pay off? (Harish, 2026-12-23) The Viral Trend genre next to every other
genre, on reach, retention, shares and new followers. Written to viral_trend.json for the Analytics page.
Plain arithmetic from numbers already stored. It is a report: it gives the genre no extra turns
(intel/hits.py treats every genre alike).

Follows: Instagram gives none per Reel, so days with a Viral Trend Reel are set against days with only
other Reels. That is an estimate, and it is labelled as one.
"""
import datetime as dt

from . import analyze, collect, stats, store

GENRE = "viral-trend"
FILE = "viral_trend.json"
ENOUGH = 5  # Reels before the two groups are compared in words
METRICS = {"views": ("Views", lambda p: (p.get("latest") or {}).get("views")),
           "reach": ("Accounts reached", lambda p: (p.get("latest") or {}).get("reach")),
           "hook_hold": ("Kept past 3 seconds", lambda p: (p.get("derived") or {}).get("hook_hold")),
           "watch_through": ("Share of the Reel watched", lambda p: (p.get("derived") or {}).get("watch_through")),
           "shares": ("Shares per 1,000 reached", lambda p: (p.get("derived") or {}).get("shares_per_1k_reach")),
           "saves": ("Saves per 1,000 reached", lambda p: (p.get("derived") or {}).get("saves_per_1k_reach"))}


def _day(p):
    return (dt.datetime.fromisoformat(p["posted_at"]) + dt.timedelta(hours=5, minutes=30)).date().isoformat()


def follows(posts, days):
    """New followers per 1,000 accounts reached, on posting days with and without a Viral Trend Reel."""
    ours = {_day(p) for p in posts if p.get("genre") == GENRE}
    other = {_day(p) for p in posts} - ours
    gained, before = {}, None
    for d in sorted(days):  # a missing day in between would put its followers on the wrong day
        n = days[d].get("followers")
        prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
        if n is not None and before and before[0] == prev and days[d].get("reach"):
            gained[d] = (n - before[1], days[d]["reach"])
        before = (d, n) if n is not None else None

    def rate(which):
        got = [gained[d] for d in which if d in gained]
        reach = sum(r for _, r in got)
        return {"days": len(got), "gained": sum(g for g, _ in got), "per_1k_reach": round(1000 * sum(g for g, _ in got) / reach, 1) if reach else None}
    return {"viral": rate(ours), "others": rate(other)}


def build(posts, days):
    """posts: analysis.json posts; days: account.json days."""
    posts = [p for p in posts if p.get("kind") == "reel" and p.get("source") == "bot" and p.get("posted_at") and p.get("genre")]
    ours, others = [p for p in posts if p["genre"] == GENRE], [p for p in posts if p["genre"] != GENRE]
    # only Reels old enough to compare: a Reel posted an hour ago would drag its group down
    aged = lambda ps: [p for p in ps if p.get("compare_at")]
    rows = []
    for key, (label, get) in METRICS.items():
        a, b = ([v for v in map(get, aged(ps)) if v is not None] for ps in (ours, others))
        rows.append({"metric": key, "label": label, "viral": stats.median(a), "others": stats.median(b), "n": [len(a), len(b)]})
    log = lambda p: p["lift"][p["compare_at"]]["log"]
    centre = stats.median([log(p) for p in aged(others)]) or 0
    effect = stats.effect([log(p) - centre for p in aged(ours)], stats.spread([log(p) for p in aged(posts)]))
    n = len(aged(ours))
    if n < ENOUGH:
        verdict = f"Too early to say: {n} of {ENOUGH} Viral Trend Reels measured."
    elif effect["confidence"] == "low":
        verdict = "No clear difference in views from the other genres so far."
    else:
        verdict = f"Viral Trend Reels do {'better' if effect['estimate'] > 1 else 'worse'} than the other genres on views ({effect['estimate']}x, {effect['confidence']} confidence)."
    made = [{"media_id": p["media_id"], "posted_at": p["posted_at"], "permalink": p.get("permalink"), "hook": p.get("hook"), "trend": p.get("viral_trend"),
             "views": (p.get("latest") or {}).get("views"), "score": p.get("score")} for p in reversed(ours)][:30]
    return {"updated_at": store.iso(), "reels": len(ours), "measured": n, "other_reels": len(aged(others)), "verdict": verdict, "views_effect": effect,
            "metrics": rows, "follows": follows(posts, days), "made": made}


def run():
    out = build(store.load(analyze.FILE).get("posts", []), store.load(collect.ACCOUNT).get("days", {}))
    store.save(FILE, out)
    print("Viral Trend:", out["verdict"])
    return out
