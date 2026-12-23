"""Reel ideas built on creative patterns: what the Trends page offers under "Make this Reel" and what
every Reel's brief may pick from. Until 2026-12-23 this file also looked for popular FORMATS; that is now
the creative pattern engine (creative.py), which learns how videos work whatever they are about.

  trends/opportunities.json  ideas in RXT's own voice (3 hooks, script, direction, caption, CTA), each built
                             on patterns from patterns.json; status new / used / expired
  trends/formats.json        the old format catalogue, kept for the record only; nothing reads it any more

Reels never get news, holidays or search trends (Harish's rule): an idea that has them is dropped.
"""
import datetime as dt
import json
import re

from . import store

OPPS = "trends/opportunities.json"
EXCLUDE = re.compile(r"(?i)\b(news|breaking|budget 20\d\d|rbi|sebi|repo rate|election|diwali|holi|christmas|"
                     r"new year|pongal|deepavali|valentine|independence day|festival|stock tip|ipo|crypto|politic)")
EVERY_HOURS, RETRY_HOURS = 72, 6  # new ideas every 3 days; a failed try is repeated after 6 hours (fix 13)


def settings():
    s = store.settings()
    return {"local_opportunities": s.get("trend_local_opportunities", 2), "cooldown_days": s.get("trend_cooldown_days", 14),
            "opportunities": s.get("trend_opportunities", 6)}


def gemini_json(prompt, check=None, step="ideas"):
    """Claude first (intel/ai.py), Gemini as the backup. Kept under this name for the tests."""
    from . import ai
    return ai.ask_json(prompt, step, check)[0]


def ideas_due(opp):
    ago = lambda k: (store.now() - dt.datetime.fromisoformat(opp[k])).total_seconds() / 3600 if opp.get(k) else 1e9
    return ago("generated_at") >= EVERY_HOURS and ago("ideas_tried_at") >= RETRY_HOURS


def opportunities(found=None):
    """The strongest patterns RXT has not just used, turned into Reel ideas for every genre to draw on.
    found: patterns.json's list (read from disk when not given)."""
    s = settings()
    if found is None:
        found = store.load("patterns.json").get("patterns", [])
    known = {p["id"]: p for p in found}
    opp = store.load(OPPS)
    items = opp.setdefault("items", [])
    now = store.now()
    for o in items:  # stale ideas go; used ones stay as history
        if o["status"] == "new" and now - dt.datetime.fromisoformat(o["created"]) > dt.timedelta(days=10):
            o["status"] = "expired"
    recently = {o["format_id"] for o in items if o["status"] == "used"
                and now - dt.datetime.fromisoformat(o.get("used_at") or o["created"]) < dt.timedelta(days=s["cooldown_days"])}
    open_ = {o["format_id"] for o in items if o["status"] == "new"}
    pool = [f for f in known.values() if f.get("score") and f.get("stage") not in ("declining", "saturated")
            and f.get("hits", 1) and f["id"] not in recently and f["id"] not in open_]
    pool.sort(key=lambda f: f["score"], reverse=True)
    nth, seen = {}, {}  # the best of each category first, so one kind of pattern never fills the list
    for f in pool:
        seen[f.get("category")] = nth[f["id"]] = seen.get(f.get("category"), 0) + 1
    pool.sort(key=lambda f: (nth[f["id"]] > 2, -f["score"]))
    # each research round brings at least 2 fresh ideas, even while older ones wait unused (4 waiting ideas
    # once blocked every new one for 10 days), and some of the open ones are always from Tamil Nadu
    room = max(2, s["opportunities"] - len(open_))
    want = max(0, s.get("local_opportunities", 2) - sum(o["status"] == "new" and bool(o.get("local")) for o in items))
    near = [f for f in pool if f.get("local")][:min(want, room)]
    pick = near + [f for f in pool if f not in near][:room - len(near)]
    if not pick:
        opp["ideas_tried_at"] = store.iso()
        store.save(OPPS, opp)
        return
    strategy = store.load("learning/strategy.json")
    genres = sorted(p.stem for p in (store.ROOT / "reel_genres").glob("*.md") if p.stem.lower() != "readme")
    slots_ = (store.load("learning/beliefs.json").get("beliefs", {}).get("views", {}).get("account", {}).get("slot") or {})
    ranked = sorted(((o, e) for o, e in slots_.items() if e["n"] >= 3), key=lambda x: -x[1]["estimate"])
    best_slot = (f"{ranked[0][0]} (best so far for Reels, {ranked[0][1]['estimate']}x typical, {ranked[0][1]['confidence']} confidence)"
                 if ranked else f"{(store.CFG.get('reels', {}).get('slots') or ['evening'])[0]} (default Reel slot; not enough data to pick)")
    fmt = {f["id"]: {k: f.get(k) for k in ("category", "name", "mechanic", "why", "how_to", "stage", "local")} for f in pick}
    prompt = f"""Turn each creative pattern into an ORIGINAL Reel idea for {store.CFG.get('brand')} ({store.CFG.get('handle')}).
Account: {store.CFG.get('niche')}
Voice: {store.CFG.get('voice')}. RULES (always win): {store.CFG.get('rules')}
Reels are entertainment-first animated stories (cartoon coin mascot "Buddy", Blender 3D, any visual style),
with one real, general money lesson as the payoff. No news, no holidays, no trending audio, no copying any
creator's content: a pattern is a technique, so use the technique with a story, place and look of our own, and
make every idea differ from the others in place, story shape and mood. Never: live rupee counters, two-friends/same-salary
comparisons, guess-the-number. Feel native to Instagram, not like an ad.
What our audience responds to so far: {json.dumps({k: strategy.get(k) for k in ("levers", "winners")}, ensure_ascii=False)[:1500]}
Patterns marked "local" were seen in videos that are popular in Tamil Nadu: set those ideas in everyday Tamil Nadu life (places, food,
family, how people talk about money there) while keeping every line in simple English.
Our genres (say which fit): {genres}
Patterns: {json.dumps(fmt, ensure_ascii=False)}
Return ONLY JSON: {{"<pattern id>": {{"title": "...", "adaptation": "<how RXT uses this pattern, max 40 words>",
"hooks": ["...", "...", "..."], "script": ["<on-screen line or beat>", "..."], "direction": "<visual and editing
direction that works in any of our styles, max 40 words>", "caption": "...", "cta": "...",
"fits_genres": ["<genre id>", "..."], "shareability_note": "<max 15 words>"}}}}"""
    opp["ideas_tried_at"] = store.iso()  # when a failure may be retried (fix 13)
    try:
        got = gemini_json(prompt, lambda d: isinstance(d, dict), step="ideas")
    except Exception as e:
        store.save(OPPS, opp)
        store.mark("opportunities", False, str(e))
        return
    for fid, o in (got or {}).items():
        f = known.get(fid)
        o = clean_opportunity(o, genres)
        if fid not in fmt or not f or not o:  # only the patterns we asked about, only well-formed ideas
            continue
        items.append({"id": f"{fid}-{now:%Y%m%d}", "format_id": fid, "format": f["name"], "patterns": [fid], "created": store.iso(),
                      "local": bool(f.get("local")),
                      "status": "new", "score": f["score"], "stage": f["stage"], "confidence": f.get("confidence"),
                      "why": f.get("why"), "evidence": f.get("evidence", [])[:5], "window": best_slot,
                      **o,
                      "label": "AI-written idea from patterns counted in real videos; predicted, not yet tested on RXT"})
    waiting = sorted((o for o in items if o["status"] == "new"), key=lambda o: o["created"])
    for o in waiting[:max(0, len(waiting) - s["opportunities"])]:  # the oldest unused ideas make room
        o["status"] = "expired"
    opp["items"] = items[-80:]
    if not any(o["format_id"] in fmt and o["status"] == "new" and o["id"].endswith(f"{now:%Y%m%d}") for o in items):
        store.save(OPPS, opp)  # nothing usable came back: left for the next run to retry
        store.mark("opportunities", False, "the AI returned no usable Reel ideas; retrying next run")
        return
    opp["generated_at"] = store.iso()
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
