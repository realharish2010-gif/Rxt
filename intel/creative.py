"""Trend-agnostic creative intelligence (Harish, 2026-12-23): learn HOW successful short videos work, in any
niche, instead of chasing what is popular. One round a day, inside the intelligence job:

  1. read the accounts whose turn it is (panel.py), and pick hits and ordinary videos of the same accounts
  2. watch them, and up to OURS_A_ROUND of our own Reels, the same way (watch.py)
  3. sort what was seen into the pattern database and count everything again (patterns.py)
  4. every 3 weeks a web search brings new accounts in, the least useful ones leave, and what creators and
     Instagram themselves say is changing is kept as evidence
  5. every 3 days, turn patterns into Reel ideas (trends_ig.py)

Costs a round: ~17 Instagram calls, ~16 Gemini Flash-Lite calls (free) and 1-2 small Claude calls, plus at most
watch.CLAUDE_MAX more, once a day, when Gemini is busy. A round that could watch less than half of its videos is
due again after RETRY_HOURS, and the accounts of the missed videos are read first then. Every step may fail on
its own without losing the others.
"""
import datetime as dt
import itertools
import json
import os

import learning

from . import content, panel, patterns, store, watch

ROUND_HOURS, OURS_A_ROUND = 22, 3
RETRY_HOURS = 4  # when Instagram was limiting us or most videos could not be watched
TRIES = 3  # a video that could not be watched this often is left alone


def settings():
    s = store.settings()
    return {"hits": s.get("creative_hits", 8), "ordinary": s.get("creative_ordinary", 5),
            "accounts": panel.settings()["accounts_a_round"], "every_hours": s.get("creative_every_hours", ROUND_HOURS)}


def _ago(when):
    return (store.now() - dt.datetime.fromisoformat(when)).total_seconds() / 3600 if when else 1e9


def due(p=None):
    p = p or store.load(panel.FILE)
    return (p.get("short") or _ago(p.get("round_at")) >= settings()["every_hours"]) and _ago(p.get("tried_at")) >= RETRY_HOURS


def ask(prompt, check, step):
    from . import ai
    return ai.ask_json(prompt, step, check)[0]


def our_reels(known, n=OURS_A_ROUND):
    """Our newest bot Reels nobody has watched yet (known: ids to leave out), with their files (one Instagram call)."""
    recs = store.load(content.FILE).get("posts", {})
    d = learning.graph_get(f"{os.environ['IG_USER_ID']}/media", limit=40,
                           fields="id,caption,media_type,media_product_type,media_url,thumbnail_url,timestamp,permalink")
    mine = [m for m in d.get("data", []) if m["id"] not in known and m.get("media_url") and m.get("timestamp")
            and (recs.get(m["id"]) or {}).get("folder") and (recs[m["id"]].get("reel_engine") or recs[m["id"]].get("genre"))]
    return [{**m, "account": "ours", "niche": "ours"} for m in mine[:n]]


WEB = """Search the web for how short videos on Instagram are CHANGING right now (last 30 days): new ways of opening,
telling, cutting, filming and ending a video that work across subjects, and what Instagram itself (@creators, its blog,
Adam Mosseri) says makes people watch to the end, share and rewatch. Not trending topics, songs, memes, holidays,
news or named challenges: the technique underneath them.
Also find 12 very popular public Instagram creators or brands (business or creator accounts, at least 2 million
followers there, worldwide, Indian ones included) that START trends: in the last 6 months one of their own videos
became a format, opening or joke that many others copied. Up to 2 for each of these thin niches: {thin}; the rest
from anywhere. Not ones we have: {have}. Only accounts whose exact handle and size you saw on a page.
Return ONLY JSON: {{"changes": [{{"category": "attention|storytelling|editing|visual|psychology|format",
"what": "<the technique, free of any subject, max 20 words>", "claim": "<what the source says, max 25 words>",
"source_title": "<page title>", "source_url": "<https address>"}}]  (max 8),
"accounts": [{{"handle": "...", "niche": "<1-3 words>", "starter": <true if you saw proof that others copied it>}}]}}"""


def web(p, errors, vids=()):
    """New accounts for the panel, and what people say is changing: returned as pseudo-videos whose notes
    get named like the rest."""
    from . import ai
    ok, why = ai.claude_ready()
    if not ok:
        errors.append(f"Web research waits: {why}")
        return []
    got = ai.claude_json(WEB.format(thin=", ".join(panel.thin(p)), have=", ".join(sorted(p["accounts"]))), "creative-web", web=True,
                         check=lambda d: isinstance(d, dict) and isinstance(d.get("changes"), list))
    new, left = panel.swap(p, got.get("accounts") if isinstance(got.get("accounts"), list) else [], vids)
    print(f"Panel: {len(new)} new accounts, {len(left)} left")
    out = []
    for i, x in enumerate(got["changes"][:8]):
        if isinstance(x, dict) and x.get("category") in watch.CATEGORIES and isinstance(x.get("what"), str) \
                and str(x.get("source_url") or "").startswith("https://"):
            out.append({"id": f"web{i}", "group": "web", "account": None, "patterns": [],
                        "notes": [{"category": x["category"], "what": x["what"][:180], "effect": None}],
                        "said": {"kind": "reported", "date": store.iso(), "claim": str(x.get("claim") or "")[:220],
                                 "source": str(x.get("source_title") or "")[:120], "url": x["source_url"][:400]}})
    return out


def note_reports(pages, known):
    """Puts what a page said on the patterns it is about. The same page is counted once a pattern."""
    for v in pages:
        for pid in v["patterns"]:
            if pid in known:
                r = known[pid].setdefault("reported", [])
                if not any(e["url"] == v["said"]["url"] for e in r):
                    known[pid]["reported"] = (r + [v["said"]])[-8:]


def refresh(force=False):
    p = panel.load()
    if not force and not due(p):
        return ideas()
    s, errors = settings(), []
    vids, known = patterns.prune(patterns.videos()), patterns.load()
    # twice the size until there are enough ordinary videos to compare the hits with
    big = 2 if sum(v["group"] == "ordinary" for v in vids) < patterns.MIN_EACH else 1
    p["tried_at"] = store.iso()
    read_before = {a: r.get("last_read") for a, r in p["accounts"].items()}
    missed = p.setdefault("missed", {})  # video id: how often it could not be watched
    skip = {v["id"] for v in vids} | {i for i, n in missed.items() if n >= TRIES}
    new, found = [], {}
    from . import collect
    if collect.paused_until():
        errors.append(f"Instagram asked us to slow down; no videos until {collect.paused_until()}")
    elif os.environ.get("IG_TOKEN") and os.environ.get("IG_USER_ID"):
        ours = []
        try:
            try:
                ours = our_reels(skip)
            except learning.GraphError as e:
                errors.append(f"Our own Reels: {e}")
            found, errs = panel.read(p, panel.choose(p, s["accounts"] * big))
            errors += errs
        except learning.GraphError as e:
            errors.append(f"Instagram: {e}")
            if any(b in str(e).lower() for b in collect.BLOCKED):
                collect.pause(str(e))  # the same 6-hour pause the collector uses, so posting is not affected
        hits, ordinary = panel.pick(found, skip, s["hits"] * big, s["ordinary"] * big)
        # hits and ordinary ones in turn, so there is something to compare even when only a few can be watched
        todo = [m for three in itertools.zip_longest(hits, ordinary, ours) for m in three if m]
        backup = _ago(p.get("backup_at")) >= 20  # Claude steps in once a day, not at every retry
        try:
            seen = watch.describe(todo, minutes=14 + 6 * (big - 1), claude_max=watch.CLAUDE_MAX if backup else 0)
        except Exception as e:
            errors.append(f"Watching: {e}")
            seen = {}
        if any(d.get("by") == "claude" for d in seen.values()):
            p["backup_at"] = store.iso()
        p["short"] = 2 * len(seen) < len(todo)
        for m in todo:
            m["posted"] = store.iso(panel.posted(m))
            if m["id"] in seen:
                missed.pop(m["id"], None)
            else:
                if not p["short"]:  # most others worked, so it is this video, not a busy AI
                    missed[m["id"]] = missed.pop(m["id"], 0) + 1
                if missed.get(m["id"], 0) < TRIES and m["account"] in p["accounts"]:
                    p["accounts"][m["account"]]["last_read"] = read_before.get(m["account"])  # its turn comes again
        p["missed"] = dict(list(missed.items())[-300:])
        for h in (h for h in hits if h["id"] in seen):
            p["accounts"][h["account"]]["hits"] = p["accounts"][h["account"]].get("hits", 0) + 1
        new = (patterns.add_videos(hits, seen, "hit") + patterns.add_videos(ordinary, seen, "ordinary")
               + patterns.add_videos(ours, seen, "ours"))
        print(f"Creative round: {len(found)} accounts read, {len(hits)} hits and {len(ordinary)} ordinary picked, "
              f"{len(new)} of {len(todo)} watched")
    pages = []
    if panel.swap_due(p) and _ago(p.get("web_tried_at")) >= 24:
        p["web_tried_at"] = store.iso()
        try:
            pages = web(p, errors, vids)
        except Exception as e:
            errors.append(f"Web research: {e}")
    vids += new
    store.save(patterns.VIDEOS, {"videos": vids})  # what was seen is kept even if the next step fails
    waiting = [v for v in vids if "notes" in v] + pages
    if waiting and not patterns.name(waiting, known, ask):
        errors.append("Sorting the notes into patterns failed; they wait for the next round")
    note_reports(pages, known)
    # merge() may have changed older videos on disk: keep its version of those, and ours of the new ones
    fresh = {v["id"]: v for v in vids if v["id"] in {n["id"] for n in waiting}}
    vids = [fresh.get(v["id"], v) for v in patterns.videos()]
    if patterns.too_fine(known, vids) and _ago(p.get("tidied_at")) >= 24 * patterns.TIDY_DAYS:
        p["tidied_at"] = store.iso()
        patterns.tidy(known, vids, ask)
    store.save(patterns.VIDEOS, {"videos": vids})
    db = patterns.rebuild(known, vids)
    if new:
        p["round_at"] = store.iso()
    db.update(round_at=p.get("round_at"), swapped_at=p.get("swapped_at"), errors=errors[-20:],
              panel={"accounts": len(p["accounts"]), "niches": len({r["niche"] for r in p["accounts"].values()}),
                     "read": sum(bool(r.get("reads")) for r in p["accounts"].values()),
                     "with_files": sum(bool(r.get("files")) for r in p["accounts"].values())})
    store.save(patterns.FILE, db)
    store.save(panel.FILE, p)
    store.mark("trends", bool(new or not errors), "; ".join(errors)[:300] or
               f"{len(db['patterns'])} patterns from {db['totals']['hits']} hits and {db['totals']['ordinary']} ordinary videos")
    print(f"Creative patterns: {len(db['patterns'])} on record, {len(errors)} notes")
    ideas(force)


def ideas(force=False):
    from . import trends_ig
    if force or trends_ig.ideas_due(store.load(trends_ig.OPPS)):
        trends_ig.opportunities()
