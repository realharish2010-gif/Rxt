"""Analytics: every post against the account's own baseline, what its choices have in common with
the winners and losers, and a growth diagnosis. Pure arithmetic on stored data, no AI and no
Instagram calls, so it is cheap to run after every collection.

Writes analytics/intel/analysis.json (the dashboard reads it) and analysis.md (people read it).

Honesty rules built in:
- Reels are compared with Reels and carousels with carousels (their numbers differ ~30x here).
- A post is only given a "vs typical" number once 5 earlier posts of its format exist. After an account
  switch, the old account's bot Reels fill in for the missing ones (intel/past.py).
- The bot's posts are compared with the bot's, and posts the team makes with the team's: team videos
  used to sit in the bot's "typical" number and in its list of winners.
- Group results are shrunk toward "typical" and carry a confidence label (stats.py); "low" means
  the pattern could easily be chance. Everything here is correlation: a choice and a result moving
  together, not proof that the choice caused it.
- Each metric is labelled measured / estimated (derived from measured numbers by a rule) /
  unavailable (Instagram does not provide it for this kind of post).
"""
import collections
import datetime as dt

from . import collect, content, past, stats, store, tags

FILE = "analysis.json"
REPORT = store.DIR / "analysis.md"
ORDER = [c[0] for c in collect.CHECKPOINTS]
COMPARE_AT = ["7d", "3d", "1d"]  # the oldest checkpoint a post has is the fairest one to compare
LENGTH_BANDS = [(0, 20, "under 20 s"), (20, 30, "20-30 s"), (30, 45, "30-45 s"), (45, 9999, "45 s+")]


def headline_metric(kind):
    return "views" if kind == "reel" else "reach"


def length_band(sec):
    if not sec:
        return None
    return next(label for lo, hi, label in LENGTH_BANDS if lo <= sec < hi)


def idea_score(scores):
    """The made concept's total from a Reel's idea_scores; anything malformed is just ignored."""
    first = scores[0] if isinstance(scores, list) and scores else None
    total = first.get("total") if isinstance(first, dict) else None
    return total if isinstance(total, (int, float)) and not isinstance(total, bool) else None


def derived(m, rec):
    """Rates from one reading. All 'estimated': computed by us from measured numbers."""
    out = {}
    reach = m.get("reach")
    inter = sum(m.get(k) or 0 for k in ("likes", "comments", "shares", "saved"))
    if reach:
        out["engagement_rate"] = round(inter / reach, 4)
        out["saves_per_1k_reach"] = round(1000 * (m.get("saved") or 0) / reach, 1)
        out["shares_per_1k_reach"] = round(1000 * (m.get("shares") or 0) / reach, 1)
        if m.get("profile_visits") is not None:
            out["visit_rate"] = round(m["profile_visits"] / reach, 4)
    if m.get("profile_visits") and m.get("follows") is not None:
        out["visit_to_follow"] = round(m["follows"] / m["profile_visits"], 4)
    dur = rec.get("duration_s")
    if m.get("ig_reels_avg_watch_time") and dur:
        out["watch_through"] = round(min(1.5, m["ig_reels_avg_watch_time"] / 1000 / dur), 3)  # >1 = rewatches
    if m.get("reels_skip_rate") is not None:  # Meta: share of views skipped in the first 3 s (its own estimate)
        out["hook_hold"] = round(1 - m["reels_skip_rate"] / 100, 3)
    if m.get("views") and m.get("reach"):
        out["views_per_viewer"] = round(m["views"] / m["reach"], 2)
    return out


def rows():
    db = store.load(content.FILE).get("posts", {})
    snaps = store.load(collect.FILE).get("posts", {})
    by_media = {r.get("media_id") or k: r for k, r in db.items()}
    out = []
    for mid, s in snaps.items():
        rec = by_media.get(mid, {})
        cps = {k: v for k, v in s.get("checkpoints", {}).items() if v.get("metrics")}
        if not cps:
            continue
        kind = s.get("kind") or ("reel" if rec.get("format") == "reel" else "feed")
        latest = max(cps, key=ORDER.index)
        t = {**tags.from_levers(rec.get("levers")), **(rec.get("tags") or {})}
        out.append({
            "media_id": mid, "posted_at": s.get("posted_at") or rec.get("posted_at"), "kind": kind,
            "format": rec.get("format") or ("reel" if kind == "reel" else "carousel"),
            "source": rec.get("source") or "bot", "permalink": rec.get("permalink"),
            "hook": rec.get("hook"), "topic": rec.get("topic"), "cta": rec.get("cta"),
            "genre": rec.get("genre"), "style": rec.get("style"), "slot": rec.get("slot"),
            "post_time": rec.get("post_time"), "duration_s": rec.get("duration_s"),
            "length_band": length_band(rec.get("duration_s")), "angle": rec.get("angle"), "trend_format": rec.get("trend_format"),
            "viral_trend": rec.get("viral_trend"), "viral_element": rec.get("viral_element"), "viral_kept": rec.get("viral_kept"),
            "opening": rec.get("opening"),
            "test": (rec.get("levers") or {}).get("test"),
            "idea_score": idea_score(rec.get("idea_scores")),
            "template": rec.get("template") if kind == "feed" else None,
            "record": rec.get("record", "partial"), **{d: t.get(d) for d in tags.TAXONOMY},
            "values": {cp: v["metrics"].get(headline_metric(kind)) for cp, v in cps.items()},
            "latest_checkpoint": latest, "latest": cps[latest]["metrics"],
            "latest_status": cps[latest].get("metric_status", {}),
            "derived": derived(cps[latest]["metrics"], rec),
            "legacy": all(v.get("from") == "legacy" for v in cps.values()),
        })
    out.sort(key=lambda r: r["posted_at"] or "")
    return out


def add_lifts(posts):
    """Each post vs the median of the previous N posts of its kind and maker (bot or team) at the
    same checkpoint."""
    s = store.settings()
    for kind, bot in (("reel", True), ("reel", False), ("feed", True), ("feed", False)):
        mine = [p for p in posts if p["kind"] == kind and (p["source"] == "bot") == bot]
        before = past.reels() if kind == "reel" and bot else []
        for i, p in enumerate(mine):
            p["lift"] = {}
            for cp, v in p["values"].items():
                prior = [q["values"].get(cp) for q in mine[:i] if q["values"].get(cp) is not None][-s["baseline_window"]:]
                if len(prior) < s["min_baseline"] and before:  # too few here yet: the old account's Reels fill in
                    old = [x for x in ((q.get("values") or {}).get(cp) for q in before) if x is not None]
                    prior = (old[-(s["baseline_window"] - len(prior)):] + prior)
                if len(prior) >= s["min_baseline"] and v is not None:
                    base = stats.median(prior)
                    p["lift"][cp] = {"x": round((v + 1) / (base + 1), 2), "baseline": base, "n": len(prior),
                                     "log": stats.log_lift(v, base)}
            p["compare_at"] = next((cp for cp in COMPARE_AT if cp in p["lift"]), None)
            p["score"] = p["lift"][p["compare_at"]]["x"] if p["compare_at"] else None
    return posts


GROUPS = {"genre": "Genre", "style": "Visual style", "length_band": "Reel length", "slot": "Time slot",
          "hook_type": "Hook type", "structure": "Story structure", "cta_type": "Call to action",
          "topic_cluster": "Topic", "objective": "Objective", "angle": "Content type", "template": "Carousel template",
          "trend_format": "Instagram format used", "viral_trend": "Viral trend used", "viral_element": "Kind of viral hook"}


def group_effects(posts, kind):
    # bot-made posts only (our own uploads were never steered by these choices), each measured
    # against the other posts of its kind: the account's growth lifts every post vs its past, so
    # the average lift is taken out and "1.0x" means "as good as our other posts"
    mine = [p for p in posts if p["kind"] == kind and p.get("compare_at") and p["source"] == "bot"]
    logs = {p["media_id"]: p["lift"][p["compare_at"]]["log"] for p in mine}
    centre = sum(logs.values()) / len(logs) if logs else 0
    sd = stats.spread(list(logs.values()))
    out = {}
    for dim in GROUPS:
        g = collections.defaultdict(list)
        for p in mine:
            if p.get(dim):
                g[p[dim]].append(p)
        rows_ = []
        for opt, ps in g.items():
            e = stats.effect([logs[p["media_id"]] - centre for p in ps], sd)
            if e:
                e.update(option=opt, posts=[p["media_id"] for p in ps])
                rows_.append(e)
        if rows_:
            out[dim] = sorted(rows_, key=lambda r: r["estimate"], reverse=True)
    return out


def leaders(posts, kind, k=5):
    mine = [p for p in posts if p["kind"] == kind and p["source"] == "bot"]
    scored = [p for p in mine if p.get("score") is not None]

    def top(key, rev=True):
        vals = [p for p in mine if (p["derived"].get(key) or 0) > 0 and (p["latest"].get("reach") or 0) >= 30]
        return [p["media_id"] for p in sorted(vals, key=lambda p: p["derived"][key], reverse=rev)[:k]]

    return {
        "best": [p["media_id"] for p in sorted(scored, key=lambda p: p["score"], reverse=True)[:k]],
        "worst": [p["media_id"] for p in sorted(scored, key=lambda p: p["score"])[:k]],
        "most_shared": top("shares_per_1k_reach"), "most_saved": top("saves_per_1k_reach"),
        "best_watch_through": top("watch_through") if kind == "reel" else [],
        "best_hook_hold": top("hook_hold") if kind == "reel" else [],
    }


def trend_by_format(posts):
    """Is each format improving or declining? Median lift of its last 5 posts vs the 5 before."""
    out = {}
    for kind in ("reel", "feed"):
        sc = [p["score"] for p in posts if p["kind"] == kind and p["source"] == "bot" and p.get("score") is not None]
        if len(sc) >= 10:
            recent, before = stats.median(sc[-5:]), stats.median(sc[-10:-5])
            out[kind] = {"recent": recent, "before": before,
                         "change": round(recent / before, 2) if before else None,
                         "direction": "improving" if recent > before * 1.15 else "declining" if recent < before / 1.15 else "steady"}
        else:
            out[kind] = {"direction": "not enough data", "posts": len(sc)}
    return out


def diagnose(posts, account):
    """Growth checks. Each finding: what, evidence, likely why, what to do, how we will know."""
    today = store.now().date()
    checks, findings = [], []
    reels = [p for p in posts if p["kind"] == "reel" and p["source"] == "bot"]

    def check(cid, name, status, note=""):
        checks.append({"id": cid, "name": name, "status": status, "note": note})

    def finding(cid, title, what, evidence, why, action, measure, severity="warning"):
        findings.append({"id": cid, "title": title, "what": what, "evidence": evidence, "why": why,
                         "action": action, "measure": measure, "severity": severity,
                         "check_on": (today + dt.timedelta(days=14)).isoformat(), "basis": "correlation"})

    # 1. reach that does not turn into followers (account-level: per-post follows are not offered for Reels)
    days = sorted(account.get("days", {}).items())
    with_f = [(d, r) for d, r in days if r.get("followers") is not None]
    if len(with_f) >= 8:
        last7 = with_f[-7:]
        gained = last7[-1][1]["followers"] - with_f[-8][1]["followers"]
        reach7 = sum(r.get("reach") or 0 for _, r in last7)
        rate = 1000 * gained / reach7 if reach7 else None
        check("reach_to_follow", "Reach turning into followers", "ok" if rate and rate >= 2 else "flagged",
              f"{gained:+d} followers from {reach7} accounts reached in 7 days" + (f" ({rate:.1f} per 1,000)" if rate is not None else ""))
        if rate is not None and rate < 2 and reach7 >= 300:
            finding("reach_to_follow", "People watch, but few follow",
                    f"{reach7} accounts were reached in the last 7 days and followers changed by {gained:+d}.",
                    {"reach_7d": reach7, "followers_gained": gained, "per_1k": round(rate, 2), "days": [d for d, _ in last7]},
                    "Likely: Reels are enjoyable on their own but do not show what else the account offers, "
                    "so there is no reason to follow for more (estimated: Instagram gives no per-Reel follows).",
                    "Test an ending that promises a series ('part 2 tomorrow') or names what following gets, on half the Reels for 2 weeks.",
                    "Followers gained per 1,000 accounts reached, test Reels vs the rest, 14 days.")
    else:
        check("reach_to_follow", "Reach turning into followers", "not enough data",
              "needs 8 daily account readings (collected from now on)")
    # 2. engaging posts that Instagram does not spread
    sc = [p for p in reels if p.get("score") is not None and p["derived"].get("engagement_rate") is not None]
    if len(sc) >= 8:
        med_er = stats.median([p["derived"]["engagement_rate"] for p in sc])
        hits = [p for p in sc[-15:] if med_er and p["derived"]["engagement_rate"] >= 1.5 * med_er and p["score"] <= 0.8]
        check("engaged_low_reach", "Engaging Reels that do not spread", "flagged" if len(hits) >= 2 else "ok",
              f"{len(hits)} of the last {min(15, len(sc))} Reels")
        if len(hits) >= 2:
            finding("engaged_low_reach", "Good engagement, poor reach",
                    f"{len(hits)} recent Reels got at least 1.5x our usual engagement rate but at most 0.8x our usual views.",
                    {"posts": [p["media_id"] for p in hits], "median_engagement_rate": med_er},
                    "Likely: the people who see them like them, but the first seconds do not stop enough "
                    "non-followers, so Instagram stops testing them on new audiences.",
                    "Keep these Reels' topics and endings; rework only the first 2 seconds (visual hook + text on frame 1).",
                    "Views vs typical for Reels with the reworked opening, next 6 Reels.")
    else:
        check("engaged_low_reach", "Engaging Reels that do not spread", "not enough data", f"{len(sc)} Reels with numbers, needs 8")
    # 3. strong first day, no growth after
    pairs = [p for p in reels if p["values"].get("1d") and p["values"].get("7d")]
    if len(pairs) >= 6:
        ratio = {p["media_id"]: p["values"]["7d"] / p["values"]["1d"] for p in pairs}
        med = stats.median(list(ratio.values()))
        weak = [p for p in pairs if p.get("lift", {}).get("1d", {}).get("x", 0) >= 1.2 and ratio[p["media_id"]] < 0.7 * med]
        check("early_fade", "Strong first day that fades", "flagged" if weak else "ok",
              f"typical 7-day/1-day view ratio {med:.2f}")
        if weak:
            finding("early_fade", "Strong initial views, weak follow-through",
                    f"{len(weak)} Reels beat our usual first-day views but grew much less than usual afterwards.",
                    {"posts": [p["media_id"] for p in weak], "typical_7d_over_1d": round(med, 2)},
                    "Likely: the hook pulled people in but watch time or shares were too low for Instagram to keep pushing.",
                    "Compare these Reels' watch-through with the rest; tighten the middle and make the payoff land earlier.",
                    "7-day/1-day view ratio on the next 6 Reels.")
    else:
        check("early_fade", "Strong first day that fades", "not enough data", f"{len(pairs)} Reels with 1- and 7-day views, needs 6")
    # 4. weak retention (estimated: average watch time / length; Instagram gives no retention curve)
    wt = [p for p in reels if p["derived"].get("watch_through") is not None]
    if len(wt) >= 10:
        recent = stats.median([p["derived"]["watch_through"] for p in wt[-5:]])
        before = stats.median([p["derived"]["watch_through"] for p in wt[-10:-5]])
        low = recent < 0.85 * before
        check("retention", "Viewers watching less of each Reel", "flagged" if low else "ok",
              f"median watch-through {recent:.0%} (last 5) vs {before:.0%} (5 before); estimated")
        if low:
            finding("retention", "Viewers are watching less of each Reel",
                    f"Median watch-through fell from {before:.0%} to {recent:.0%} over the last 10 Reels.",
                    {"posts": [p["media_id"] for p in wt[-10:]], "recent": recent, "before": before},
                    "Likely: recent Reels are longer or slower to get going; watch-through is our estimate "
                    "(average watch time divided by length), since Instagram does not share a retention curve.",
                    "Cut setup lines before the first beat of the story; aim for the hook's question to be answered by 70% of the run time.",
                    "Median watch-through of the next 5 Reels.")
    else:
        check("retention", "Viewers watching less of each Reel", "not enough data",
              f"{len(wt)} Reels with watch time and a known length, needs 10")
    # 5. profile visits that do not convert (carousels only: Instagram gives these per feed post)
    feed = [p for p in posts if p["kind"] == "feed" and p["latest"].get("profile_visits") is not None]
    visits = sum(p["latest"]["profile_visits"] for p in feed)
    follows = sum(p["latest"].get("follows") or 0 for p in feed)
    if visits >= 20:
        rate = follows / visits
        check("visits_to_follows", "Profile visits turning into follows", "flagged" if rate < 0.05 else "ok",
              f"{follows} follows from {visits} profile visits on carousels")
        if rate < 0.05:
            finding("visits_to_follows", "Profile visits, few follows",
                    f"Carousels sent {visits} people to the profile and {follows} followed ({rate:.0%}).",
                    {"posts": [p["media_id"] for p in feed], "visits": visits, "follows": follows},
                    "Likely: the profile (bio, highlights, first 9 posts) does not show a clear reason to follow.",
                    "Rewrite the bio to say what a follower gets, and pin 3 of the best-performing Reels.",
                    "Follows per profile visit over the next 14 days.")
    else:
        check("visits_to_follows", "Profile visits turning into follows",
              "not enough data", "Instagram gives profile visits per post only for carousels and photos; "
              f"{visits} so far, needs 20")
    # 6. wrong audience: needs audience demographics, which Meta only gives from 100 followers
    fol = next((r.get("followers") for _, r in reversed(days) if r.get("followers") is not None), None)
    check("audience_fit", "Content attracting the wrong audience", "unavailable",
          "Instagram shares audience demographics only from 100 followers"
          + (f" (now {fol})" if fol is not None else ""))
    return checks, findings


def write_report(a):
    lines = [f"# Analytics intelligence", "", f"Updated {a['updated_at']} UTC. Posts with numbers: "
             f"{a['counts']['reel']} Reels, {a['counts']['feed']} carousels/photos. "
             "Group results are correlations, shrunk toward typical; 'low' confidence can easily be chance.", ""]
    for f in a["findings"]:
        lines += [f"## {f['title']}", "", f"- What: {f['what']}", f"- Likely why: {f['why']}",
                  f"- Try: {f['action']}", f"- Measure: {f['measure']} (check on {f['check_on']})", ""]
    lines += ["## Checks", "", "| Check | Status | Note |", "|---|---|---|"]
    lines += [f"| {c['name']} | {c['status']} | {c['note']} |" for c in a["checks"]]
    for kind, label in (("reel", "Reels"), ("feed", "Carousels")):
        g = a["groups"].get(kind) or {}
        for dim, rs in g.items():
            lines += ["", f"## {label} by {GROUPS[dim].lower()}", "",
                      "| Option | Posts | vs typical (shrunk) | 80% range | Confidence |", "|---|---|---|---|---|"]
            lines += [f"| {r['option']} | {r['n']} | {r['estimate']}x | {r['range80'][0]}-{r['range80'][1]}x | {r['confidence']} |" for r in rs]
    REPORT.write_text("\n".join(lines) + "\n")


def run():
    posts = add_lifts(rows())
    acct = store.load(collect.ACCOUNT)
    checks, findings = diagnose(posts, acct)
    a = {
        "updated_at": store.iso(),
        "counts": {k: sum(p["kind"] == k for p in posts) for k in ("reel", "feed")},
        "posts": posts,
        "groups": {k: group_effects(posts, k) for k in ("reel", "feed")},
        "leaders": {k: leaders(posts, k) for k in ("reel", "feed")},
        "formats": trend_by_format(posts),
        "checks": checks, "findings": findings,
        "account": [{"day": d, **{k: v for k, v in r.items() if k != "status"}} for d, r in sorted(acct.get("days", {}).items())],
        "availability": {
            "measured": ["views", "reach", "likes", "comments", "saves", "shares", "average watch time", "skip rate in the first 3 s (Reels; Meta's own estimate)",
                         "total watch time (Reels, when Meta returns it)", "profile visits and follows (carousels/photos)",
                         "account reach and views by followers / non-followers", "followers"],
            "estimated": ["engagement rate", "watch-through (average watch time / length)", "saves and shares per 1,000 reached",
                          "follows from Reels (account follower change, not per Reel)"],
            "unavailable": ["retention curve (Instagram has none in its API)", "profile visits and follows per Reel",
                            "follower vs non-follower split per post", "audience demographics (under 100 followers)"],
        },
    }
    store.save(FILE, a)
    write_report(a)
    store.mark("analysis", True, f"{len(posts)} posts analysed, {len(findings)} findings")
    print(f"Analysis: {len(posts)} posts, {len(findings)} findings")
    return a
