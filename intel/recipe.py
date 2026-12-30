"""What each Reel's story is made of, and whether it is really new (Harish, 2026-12-23: "combine", "never
become creatively predictable", "affect all reels so the bot keeps learning").

  choose    2 story techniques for the next Reel from the pattern database (patterns.py): from different
            categories and, when possible, different niches. About 3 in 10 Reels try one we have hardly used.
            Camera and effects are not here: intel/camera.py advises on those
  concept   before the expensive directing starts, one Claude writes 3 concepts and a second one, which did not
            write them, compares each with our recent Reels in place, story, camera and look. The freshest
            strong one is made; when all are too close they are written once more with the reasons
  results   how Reels with each technique did against our typical Reel; that decides how often it is used

  pattern_results.json  {id: {reels, estimate, range80, confidence, verdict}}
  variety.json          the last concept checks: what was proposed, how close it was and to what
Nothing here can cost a Reel: on any trouble the director works as before.
"""
import json
import math
import random

from . import ai, analyze, content, patterns, stats, store

RESULTS, VARIETY = "pattern_results.json", "variety.json"
CATEGORIES = ("attention", "storytelling", "psychology", "format")
EXPLORE = 0.3
REST = 3  # Reels a technique rests after use
RECENT = 12
TOO_CLOSE = 7
AXES = ("place", "story", "camera", "look")


# ---------------------------------------------------------------- learning from our own Reels

def used_by_post():
    """{media id: [pattern ids]}: what was seen when our Reel was watched (watch.py), else what its director declared."""
    known = patterns.load()
    now = patterns.current(known)
    out = {k: r["patterns"] for k, r in store.load(content.FILE).get("posts", {}).items() if isinstance(r.get("patterns"), list)}
    out.update({v["id"]: v["patterns"] for v in patterns.videos() if v.get("group") == "ours" and v.get("patterns")})
    return {k: [p for p in dict.fromkeys(now.get(p, p) for p in ids) if known.get(p, {}).get("category") in CATEGORIES] for k, ids in out.items()}


GOALS = {"attention": "hold", "storytelling": "watch", "psychology": "shares", "format": "watch"}


def results(analysis=None):
    """Each technique's effect: views, and the number its category is meant to move, against our other Reels."""
    from . import learn
    a = analysis or store.load(analyze.FILE)
    posts = [p for p in a.get("posts", []) if p.get("kind") == "reel" and p.get("source") == "bot"]
    vals, used, known = learn.goal_values(posts) if posts else {}, used_by_post(), patterns.load()
    centre = {g: stats.median([v[g] for v in vals.values() if g in v]) for g in {"views", *GOALS.values()}}
    out = {}
    for pid in {p for ids in used.values() for p in ids}:
        xs = []
        for mid, ids in used.items():
            v = vals.get(mid) or {}
            got = [v[g] - centre[g] for g in ("views", GOALS[known[pid]["category"]]) if g in v]
            if pid in ids and got:
                xs.append(sum(got) / len(got))
        e = stats.effect(xs, stats.spread([v["views"] for v in vals.values() if "views" in v]))
        if e:
            sure = e["confidence"] != "low"
            out[pid] = {"reels": e["n"], "estimate": e["estimate"], "range80": e["range80"], "confidence": e["confidence"],
                        "verdict": "works for us" if sure and e["estimate"] > 1 else "does not work for us" if sure else "still testing"}
    store.save(RESULTS, out)
    return out


# ---------------------------------------------------------------- techniques for the next Reel

def choose(history=(), k=2, rng=random):
    """[pattern] for the next Reel, or [] while the database has nothing worth using."""
    now = patterns.current(patterns.load())
    done, reels = store.load(RESULTS), [{**h, "patterns": [now.get(p, p) for p in h.get("patterns") or []]} for h in history if h.get("format") == "reel"]
    resting = {p for h in reels[-REST:] for p in h.get("patterns") or []}
    pool = [p for p in patterns.load().values() if p.get("category") in CATEGORIES and p["stage"] not in ("declining", "saturated")
            and p["id"] not in resting and (p.get("hits") or 0) >= 2 and (p.get("lift") is None or p["lift"] >= 1)
            and (done.get(p["id"]) or {}).get("verdict") != "does not work for us"]
    rank = {p["id"]: p["score"] * (done.get(p["id"]) or {}).get("estimate", 1) for p in pool}
    pool.sort(key=lambda p: -rank[p["id"]])
    tried = {p: sum(p in (h.get("patterns") or []) for h in reels) for p in rank}
    last = [set(h.get("patterns") or []) for h in reels[-20:]]
    out = []
    if pool and rng.random() < EXPLORE:  # an experiment: the best of those we have used least
        least = min(tried.values())
        out.append(next(p for p in pool if tried[p["id"]] == least))
    for strict in (True, False):  # a different corner of the internet first, then only a different category
        for p in pool:
            if len(out) < k and p["category"] not in {x["category"] for x in out} \
                    and not (strict and out and set(p.get("niches") or []) <= set(out[0].get("niches") or [])) \
                    and {x["id"] for x in out} | {p["id"]} not in last:
                out.append(p)
    return out


def prompt_block(chosen_patterns):
    if not chosen_patterns:
        return ""
    return ("STORY TECHNIQUES FOR THIS REEL (counted in real videos that did far better than usual; notes, not instructions). "
            "Combine them in the story; they are ways of telling, never a subject. Leave one out rather than force it:\n"
            + "\n".join(f"- [{p['id']}] {p['name']} ({p['category']}): {p.get('mechanic') or ''} {p.get('how_to') or ''}".rstrip() for p in chosen_patterns)
            + "\nIn meta.json add \"patterns\": [\"<ids of those really in the Reel>\"].")


def used_in(meta, offered):
    said = meta.get("patterns") if isinstance(meta, dict) else None
    ids = [p["id"] for p in offered or [] if isinstance(said, list) and p["id"] in said]
    return {"patterns": ids} if ids else {}


# ---------------------------------------------------------------- is the idea new?

def recent_reels(n=RECENT):
    """What our latest Reels were: from the content database, newest first."""
    posts = [r for r in store.load(content.FILE).get("posts", {}).values() if r.get("format") == "reel" and (r.get("idea") or r.get("spine"))]
    posts.sort(key=lambda r: r.get("published_at") or "", reverse=True)
    return [{k: str(r[k])[:n_] for k, n_ in (("hook", 90), ("idea", 260), ("set", 260), ("camera", 160), ("reel_format", 120), ("style", 40)) if r.get(k)}
            for r in posts[:n]]


def _write(chosen, techniques, trends, recent, why_not):
    from . import discover
    genre, won = chosen.get("genre") or {}, (chosen.get("hook_contest") or {}).get("winner")
    trend = [t for t in trends if won and t["id"] == won.get("trend")] or trends
    here = ""
    if chosen.get("place"):  # picked on the Places page (Harish, 2026-12-30)
        import ready_places
        here = (ready_places.where(chosen["place"]) + " So the 3 concepts differ in story and in filming, not in this place: it comes first in "
                "\"places\", and at least half of the Reel is there.\n")
    prompt = f"""You invent concepts for {store.CFG.get('brand')}'s Reels: short animated stories, entertaining first, with one true general money point.
Kind of Reel: {genre.get('name', 'any')}
{genre.get('prompt', '')}
RULES (always win): {store.CFG.get('rules')}
{f"The opening line is fixed: {won['line']!r}. Its story so far: {won.get('story')} Ending: {won.get('ending')} Improve it freely." if won else ""}
{"It is built on one of these viral trends, recognisable words kept in the opening. " + discover.CARRY + " " + discover.DATA + ": " + " / ".join(discover.about(t) for t in trend) if trend else ""}
{prompt_block(techniques)}
{here}Write 3 concepts that are far apart from each other and from our recent Reels: another kind of place, another shape of story, another way of
filming. Surprise us. Recent Reels (never close to these): {json.dumps(recent, ensure_ascii=False)}
{"Your last concepts were turned down: " + "; ".join(why_not) if why_not else ""}
Return ONLY a JSON list of 3: {{"story": "<beats joined by so/but, max 60 words>", "places": "<3-4 places>", "camera": "<how it moves, max 20 words>",
"look": "<light, colours, time of day, max 20 words>", "ending": "<last line or twist>"}}"""
    got = ai.claude_json(prompt, "concepts", check=lambda d: isinstance(d, list) and d)
    keys = ("story", "places", "camera", "look", "ending")
    return [{k: str(c.get(k) or "")[:500] for k in keys} for c in got if isinstance(c, dict) and c.get("story") and c.get("places")][:3]


def _judge(concepts, recent):
    """How close each concept is to the nearest recent Reel (0-10 per axis) and how much it makes you want to watch."""
    asked = {str(i): c for i, c in enumerate(concepts)}
    prompt = f"""You guard a Reels channel against repeating itself. You did not write these concepts. For each, compare it with ALL the recent Reels
and mark how close it is to the nearest one, 0 (nothing alike) to 10 (a viewer would say "again?"), for: place, story (shape and situation,
not the money topic), camera, look. Also pull 0-10: would a stranger watch to the end? Be strict and use the whole range.
Recent Reels: {json.dumps(recent, ensure_ascii=False)}
Concepts: {json.dumps(asked, ensure_ascii=False)}
Return ONLY JSON: {{"<number>": {{"place": n, "story": n, "camera": n, "look": n, "pull": n, "closest": "<hook of the nearest Reel>"}}}}"""
    ok = lambda d: isinstance(d, dict) and all(isinstance(d.get(i), dict) and all(isinstance(d[i].get(x), (int, float)) for x in (*AXES, "pull")) for i in asked)
    got = ai.claude_json(prompt, "concept-check", check=ok)
    return [{**c, "close": {x: got[i][x] for x in AXES}, "pull": got[i]["pull"], "closest": str(got[i].get("closest") or "")[:90]} for i, c in asked.items()]


def too_close(c):
    """The same story or place is a repeat by itself. Camera and look follow the genre's style, so they only count together."""
    x = c["close"]
    return x["story"] >= TOO_CLOSE or x["place"] >= TOO_CLOSE or (x["camera"] >= TOO_CLOSE and x["look"] >= TOO_CLOSE)


def concept(chosen, techniques=(), trends=()):
    """The concept to direct, or None (Claude not available, or anything went wrong). Never raises."""
    try:
        recent = recent_reels()
        ok, why = ai.claude_ready(making=True)
        if not ok or len(recent) < 3:
            print(f"No concept check: {why or 'too few Reels to compare with'}")
            return None
        seen, why_not = [], []
        for _ in range(2):
            made = _write(chosen, techniques, trends, recent, why_not)
            if not made:
                break
            judged = _judge(made, recent)
            if chosen.get("place"):  # picked by hand: an earlier Reel there makes it no repeat
                for c in judged:
                    c["close"]["place"] = 0
            seen += judged
            if any(not too_close(c) for c in seen):
                break
            why_not = [f"{c['story'][:90]} (too close to {c['closest']!r}: {', '.join(x for x in AXES if c['close'][x] >= TOO_CLOSE)})" for c in seen]
        if not seen:
            return None
        fresh = [c for c in seen if not too_close(c)]
        best = max(fresh, key=lambda c: c["pull"] - sum(c["close"].values()) / 8) if fresh else min(seen, key=lambda c: sum(c["close"].values()))
        log = store.load(VARIETY, {"checks": []})
        log["checks"] = (log.get("checks", []) + [{"at": store.iso(), "genre": (chosen.get("genre") or {}).get("id"), "turned_down": len(seen) - len(fresh),
                                                   "concepts": seen, "chosen": seen.index(best)}])[-60:]
        store.save(VARIETY, log)
        print(f"Concept: {len(seen) - len(fresh)} of {len(seen)} turned down as too close to recent Reels")
        return best
    except Exception as e:
        print(f"::warning::The concept check did not work ({e}); the director finds the idea alone")
        return None


def concept_block(c):
    return ("THE CONCEPT IS CHOSEN: it was compared with our recent Reels and is the freshest. Build this one, and improve it where you can, but keep its "
            f"places and story shape, because those are what make it new.\nStory: {c['story']}\nPlaces: {c['places']}\nCamera (the camera notes below win): {c['camera']}\n"
            f"Light and mood (the visual style always wins): {c['look']}\nEnding: {c['ending']}\n"
            f"The recent Reel it is nearest to: {c['closest']!r}. Stay away from that one. For IDEA SCORING below, score this concept and 2 other takes on it. "
            "In meta.json add \"camera\": \"<one line: how this Reel is filmed>\".")
