"""Learning engine: turns analysis.json into beliefs (what tends to go with better results, account-wide
and per genre, for every genre alike), a strategy (what to lean into, ease off and test next), a
log of every strategy change with its evidence, and a weekly report. Pure arithmetic: no AI tokens,
no Instagram calls.

  learning/beliefs.json     effect of each option, per goal (views, shares, saves, watch-through),
                            per scope ("account", "genre:<id>"), with sample size and confidence
  learning/strategy.json    the live strategy every post-making path reads (via intel.brief)
  learning/decisions.jsonl  append-only history: what changed, why, evidence, when it is checked
  reports/learning-<date>.md the weekly learning report

Rules that keep it from over-reacting:
- an option only moves to "lean in" or "ease off" at medium or high confidence (stats.py), so one
  viral Reel changes nothing on its own
- genre-level beliefs start from the account-wide belief and only move away with the genre's own posts
- Reels from the account the bot used before count as half a Reel each (intel/past.py)
- everything is labelled correlation; a change is re-checked 14 days later against the posts made
  since, and the check result is logged
- about a third of the guidance is always "test": under-tried options get a fair trial
- the strategy steers HOW a Reel is told (hook, structure, CTA, length), never which genre or style
  runs (Harish's genre rotation and style picks stay in charge) and never past the brand rules
"""
import collections
import datetime as dt
import json
import math
import re

from . import analyze, past, store, stats

BELIEFS, STRATEGY, DECISIONS = "learning/beliefs.json", "learning/strategy.json", "learning/decisions.jsonl"
REPORTS = store.DIR / "reports"
DIMS = ["hook_type", "structure", "cta_type", "topic_cluster", "objective", "length_band", "style", "slot",
        "hook_has_number", "hook_is_question", "hook_says_you", "hook_length",
        "viral", "viral_element", "viral_trend"]  # viral_*: read by discover.learned to rank live trends
LEVER_DIMS = ["hook_type", "structure", "cta_type", "topic_cluster", "length_band", "hook_has_number",
              "hook_is_question", "hook_says_you", "hook_length"]  # what the strategy may steer
GOALS = {"views": "views vs typical", "shares": "shares per 1,000 reached", "saves": "saves per 1,000 reached",
         "watch": "watch-through (estimated)", "hold": "viewers kept past 3 s (1 - skip rate)",
         "rewatch": "views per viewer (rewatches)"}
LEAN, EASE = 1.15, 0.87  # estimate thresholds (x typical) for lean in / ease off


def hook_features(hook):
    """Structural features of a hook, read from its words (no AI)."""
    if not hook:
        return {}
    words = re.findall(r"\w+", hook)
    return {
        "hook_has_number": "number in hook" if re.search(r"\d|₹", hook) else "no number in hook",
        "hook_is_question": "question hook" if "?" in hook else "statement hook",
        "hook_says_you": "speaks to 'you'" if re.search(r"(?i)\b(you|your)\b", hook) else "no 'you'",
        "hook_length": "hook 1-5 words" if len(words) <= 5 else "hook 6-9 words" if len(words) <= 9 else "hook 10+ words",
    }


def goal_values(posts):
    """Per post, one log-lift per goal, each relative to the account's own median for that goal."""
    out = {}
    med = {g: stats.median([p["derived"].get(k) for p in posts]) for g, k in
           (("shares", "shares_per_1k_reach"), ("saves", "saves_per_1k_reach"), ("watch", "watch_through"), ("hold", "hook_hold"), ("rewatch", "views_per_viewer"))}
    for p in posts:
        v = {}
        if p.get("compare_at"):
            v["views"] = p["lift"][p["compare_at"]]["log"]
        for g, k, pad in (("shares", "shares_per_1k_reach", 2.0), ("saves", "saves_per_1k_reach", 2.0), ("watch", "watch_through", 0.05), ("hold", "hook_hold", 0.05), ("rewatch", "views_per_viewer", 0.05)):
            x = p["derived"].get(k)
            if x is not None and med[g] is not None and (p["latest"].get("reach") or 0) >= 30:
                v[g] = math.log((x + pad) / (med[g] + pad))  # padded: one share on a tiny reach is not a 10x signal
        out[p["media_id"]] = v
    return out


def build_beliefs(a):
    posts = [p for p in a["posts"] if p["kind"] == "reel" and p["source"] == "bot"]
    old = [p for p in past.reels() if p["media_id"] not in {q["media_id"] for q in posts}]
    # each account's Reels are measured against that account's own typical numbers
    vals = {**goal_values(old), **goal_values(posts)}
    posts = old + posts
    weight = {p["media_id"]: past.weight() if p.get("old_account") else 1.0 for p in posts}
    for p in posts:
        p.update(hook_features(p.get("hook")))
        p["viral"] = "opens on a viral trend" if p.get("viral_trend") else "no viral trend"
    beliefs = {}
    for goal in GOALS:
        have = [p for p in posts if goal in vals[p["media_id"]]]
        if not have:
            continue
        wt = lambda ps: [weight[p["media_id"]] for p in ps]
        if not sum(wt(have)):
            continue
        centre = sum(vals[p["media_id"]][goal] * weight[p["media_id"]] for p in have) / sum(wt(have))
        sd = stats.spread([vals[p["media_id"]][goal] for p in have])
        x = {p["media_id"]: vals[p["media_id"]][goal] - centre for p in have}
        g = beliefs.setdefault(goal, {"account": {}, "genres": {}})
        for dim in DIMS:
            groups = collections.defaultdict(list)
            for p in have:
                if p.get(dim):
                    groups[p[dim]].append(p)
            acct = {}
            for opt, ps in groups.items():
                e = stats.effect([x[p["media_id"]] for p in ps], sd, weights=wt(ps))
                if not e:
                    continue
                e["posts"] = [p["media_id"] for p in ps]
                acct[opt] = e
            if acct:
                g["account"][dim] = acct
            # every genre gets the same treatment (Harish: no cherry-picking); thin genres lean on the account
            for genre in sorted({p["genre"] for p in have if p.get("genre")}):
                gp = [p for p in have if p.get("genre") == genre and p.get(dim)]
                sub = collections.defaultdict(list)
                for p in gp:
                    sub[p[dim]].append(p)
                for opt, ps in sub.items():
                    prior = math.log(acct[opt]["estimate"]) if opt in acct else 0.0
                    e = stats.effect([x[p["media_id"]] for p in ps], sd, prior_mean=prior, weights=wt(ps))
                    if not e:
                        continue
                    e["posts"] = [p["media_id"] for p in ps]
                    g["genres"].setdefault(genre, {}).setdefault(dim, {})[opt] = e
    genre_counts = collections.Counter(p.get("genre") for p in posts if p.get("genre"))
    return {"goals": GOALS, "reels_used": len(posts), "old_account_reels": len(old), "genre_posts": dict(genre_counts), "beliefs": beliefs}


def classify(e):
    if e["confidence"] in ("medium", "high") and e["estimate"] >= LEAN:
        return "lean in"
    if e["confidence"] in ("medium", "high") and e["estimate"] <= EASE:
        return "ease off"
    return "test"


def build_strategy(b, analysis):
    """Lean in / ease off / test, per lever, from the views belief first, then shares/saves/watch."""
    levers = {}
    for goal in ("views", "shares", "saves", "watch", "hold"):
        acct = b["beliefs"].get(goal, {}).get("account", {})
        for dim in LEVER_DIMS:
            for opt, e in acct.get(dim, {}).items():
                c = classify(e)
                if c != "test":
                    levers.setdefault(dim, {}).setdefault(c, []).append(
                        {"option": opt, "goal": goal, "estimate": e["estimate"], "n": e["n"],
                         "confidence": e["confidence"], "range80": e["range80"], "posts": e["posts"]})
    # what to test next: options of each lever with the fewest Reels behind them
    tested = collections.Counter()
    for dim in ("hook_type", "structure", "cta_type", "length_band"):
        for opt, e in b["beliefs"].get("views", {}).get("account", {}).get(dim, {}).items():
            tested[(dim, opt)] = e["n"]
    from . import tags
    vocab = tags.settings()
    queue = []
    for dim in ("hook_type", "structure", "cta_type"):  # length is Harish's switch (reels.length), never a test
        opts = sorted(vocab[dim], key=lambda o: tested.get((dim, o), 0))
        for o in opts[:2]:
            if dim == "cta_type" and o == "none":
                continue
            queue.append({"lever": dim, "option": o, "reels_so_far": tested.get((dim, o), 0)})
    genres = {}
    for genre, dims in b["beliefs"].get("views", {}).get("genres", {}).items():
        best = []
        for dim in LEVER_DIMS:
            for opt, e in dims.get(dim, {}).items():
                c = classify(e)
                if c != "test":
                    best.append({"lever": dim, "option": opt, "call": c, "estimate": e["estimate"],
                                 "n": e["n"], "confidence": e["confidence"]})
        genres[genre] = {"reels": b["genre_posts"].get(genre, 0), "levers": best}
    top = [p for p in analysis["posts"] if p["kind"] == "reel" and p["source"] == "bot" and p.get("score") is not None]
    top += past.reels()
    top.sort(key=lambda p: p["score"], reverse=True)
    return {
        "version": store.now().strftime("%Y%m%d"),
        "reels_used": b["reels_used"], "old_account_reels": b.get("old_account_reels", 0),
        "levers": levers, "tests": queue[:6], "genres": genres,
        "formats": analysis.get("formats", {}),
        "winners": [{"media_id": p["media_id"], "hook": p.get("hook"), "genre": p.get("genre"), "x": p["score"],
                     **{d: p.get(d) for d in ("hook_type", "structure", "cta_type", "length_band")}} for p in top[:5]],
        "explore_share": 0.33,
    }


def _flat(strategy):
    return {(dim, x["option"], x["goal"]): (call, x) for dim, calls in strategy.get("levers", {}).items()
            for call, xs in calls.items() for x in xs}


def log_decisions(old, new, analysis):
    """Every change between the previous and the new strategy, with evidence, plus check-backs."""
    path = store.DIR / DECISIONS
    path.parent.mkdir(parents=True, exist_ok=True)
    today = store.now().date()
    before, after = _flat(old), _flat(new)
    out = []
    for key in sorted(set(before) | set(after)):
        b, a = before.get(key, ("test", None))[0], after.get(key, ("test", None))[0]
        if a == b:
            continue
        x = (after.get(key) or before.get(key))[1]
        out.append({"at": store.iso(), "type": "change", "lever": key[0], "option": key[1], "goal": GOALS[key[2]], "goal_id": key[2],
                    "from": b, "to": a, "estimate": x["estimate"], "range80": x["range80"], "n": x["n"],
                    "confidence": x["confidence"] if a != "test" else "back to testing", "evidence": x["posts"],
                    "basis": "correlation", "check_on": (today + dt.timedelta(days=14)).isoformat()})
    # check-backs: a change made 14+ days ago, judged on the Reels made since
    past = read_decisions()
    by_label = {v: k for k, v in GOALS.items()}
    gid = lambda d: d.get("goal_id") or by_label.get(d.get("goal"), "views")
    done = {(d.get("of_at"), d.get("lever"), d.get("option"), gid(d)) for d in past if d["type"] == "check"}
    reels = [p for p in analysis["posts"] if p["kind"] == "reel" and p["source"] == "bot" and p.get("derived") is not None and p.get("latest") is not None]
    gv = goal_values(reels)
    for d in past:
        goal = gid(d)
        if d["type"] != "change" or d["check_on"] > today.isoformat() or (d["at"], d["lever"], d["option"], goal) in done:
            continue
        # judged on the decision's own goal (hook hold on hold, views on views); no reading = still pending
        since = [gv[p["media_id"]][goal] for p in reels if (p["posted_at"] or "") > d["at"]
                 and p.get(d["lever"]) == d["option"] and goal in gv.get(p["media_id"], {})]
        if not since:
            continue  # nothing measured with it yet; checked again next time
        avg = math.exp(sum(since) / len(since))
        held = (avg >= 1 if d["to"] == "lean in" else avg < 1 if d["to"] == "ease off" else None)
        out.append({"at": store.iso(), "type": "check", "of_at": d["at"], "lever": d["lever"], "option": d["option"],
                    "goal": GOALS.get(goal, goal), "goal_id": goal, "posts_since": len(since), "vs_typical": round(avg, 2),
                    "result": "held" if held else "did not hold" if held is False else "noted"})
    with path.open("a") as f:
        for d in out:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return out


def read_decisions():
    path = store.DIR / DECISIONS
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


LABEL = {"hook_type": "Hook type", "structure": "Structure", "cta_type": "Call to action", "topic_cluster": "Topic",
         "length_band": "Length", "hook_has_number": "Number in the hook", "hook_is_question": "Question hook",
         "hook_says_you": "Hook says 'you'", "hook_length": "Hook length", "objective": "Objective",
         "style": "Visual style", "viral": "Viral hook", "viral_element": "Kind of viral hook", "viral_trend": "Viral trend", "slot": "Time slot"}


def report(strategy, changes, analysis):
    """The weekly learning report (Mondays, or when asked)."""
    REPORTS.mkdir(parents=True, exist_ok=True)
    day = store.now().date().isoformat()
    L = [f"# What RXT learned (week to {day})", "",
         f"Based on {strategy['reels_used']} bot-made Reels ({strategy.get('old_account_reels', 0)} from the old account, "
         "each counted as half). Everything below is correlation unless marked as a test; "
         "'medium' confidence = 5+ Reels pointing the same way, 'high' = 15+. Nothing changes on one Reel.", ""]
    ch = [c for c in changes if c["type"] == "change"]
    L += ["## Strategy changes", ""]
    L += [f"- **{LABEL.get(c['lever'], c['lever'])}: {c['option']}** moved from {c['from']} to {c['to']} "
          f"({c['goal']}: {c['estimate']}x typical, range {c['range80'][0]}-{c['range80'][1]}x, {c['n']} Reels, "
          f"{c['confidence']}). Checked again on {c['check_on']}." for c in ch] or ["- None this week: no pattern reached medium confidence yet."]
    chk = [c for c in changes if c["type"] == "check"]
    if chk:
        L += ["", "## Earlier changes checked", ""]
        L += [f"- {LABEL.get(c['lever'], c['lever'])}: {c['option']}: {c['result']} "
              f"({c['posts_since'] if isinstance(c['posts_since'], int) else len(c['posts_since'])} Reels since, "
              f"{c.get('vs_typical', c.get('views_vs_typical'))}x typical, {c.get('goal') or 'views'})" for c in chk]
    L += ["", "## Formats", ""]
    for k, f in strategy["formats"].items():
        L.append(f"- {'Reels' if k == 'reel' else 'Carousels'}: {f['direction']}"
                 + (f" (last 5 posts {f['recent']}x typical vs {f['before']}x the 5 before)" if f.get("recent") else ""))
    L += ["", "## Leaning in / easing off", ""]
    lv = strategy["levers"]
    rows = [(dim, call, x) for dim, calls in lv.items() for call, xs in calls.items() for x in xs]
    L += [f"- {call}: {LABEL.get(dim, dim)} = {x['option']} ({GOALS[x['goal']]} {x['estimate']}x, {x['n']} Reels, {x['confidence']})"
          for dim, call, x in rows] or ["- Nothing yet: every option is still being tested."]
    L += ["", "## Testing next", ""]
    L += [f"- {LABEL.get(t['lever'], t['lever'])}: {t['option']} ({t['reels_so_far']} Reels so far)" for t in strategy["tests"]]
    L += ["", "## Per genre", ""]
    for g, info in sorted(strategy["genres"].items()):
        calls = "; ".join(f"{c['call']} {LABEL.get(c['lever'], c['lever']).lower()} = {c['option']}" for c in info["levers"])
        L.append(f"- {g} ({info['reels']} Reels): {calls or 'no clear pattern yet, follows account-wide learning'}")
    f = REPORTS / f"learning-{day}.md"
    f.write_text("\n".join(L) + "\n")
    return f


def run(weekly=None):
    analysis = store.load(analyze.FILE)
    if not analysis.get("posts"):
        print("No analysis yet: run analytics first")
        return None
    b = build_beliefs(analysis)
    old = store.load(STRATEGY)
    new = build_strategy(b, analysis)
    changes = log_decisions(old, new, analysis)
    try:  # how each story technique did for us (recipe.choose reads it for the next Reel)
        from . import recipe
        recipe.results(analysis)
    except Exception as e:
        print("::warning::Story technique results failed:", e)
    store.save(BELIEFS, b)
    store.save(STRATEGY, new)
    if weekly is None:
        weekly = store.now().weekday() == 0 and not (REPORTS / f"learning-{store.now().date()}.md").exists()
    if weekly or changes:
        print("Learning report:", report(new, changes, analysis))
    store.mark("learning", True, f"{b['reels_used']} Reels, {len(changes)} changes")
    print(f"Learning: {b['reels_used']} Reels, {len(changes)} strategy changes")
    return new
