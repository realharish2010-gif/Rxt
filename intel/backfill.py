"""One-time backfill of the intelligence store from what the bot already kept:
  - content.json from the publish log, the Reel folders still in posts/, and (on a full git clone)
    the folders that were pruned, read back from git history
  - snapshots.json from learning.py's single 3-day reading (analytics/insights.json) and the Reel
    view counts at 1 and 7 days (analytics/reel_views.json), marked "from": "legacy"

Safe to run again: it never overwrites a checkpoint the collector took itself.
"""
import json

from . import collect, content, store

LEGACY_INSIGHTS = store.ROOT / "analytics" / "insights.json"
LEGACY_VIEWS = store.ROOT / "analytics" / "reel_views.json"


def _load(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def nearest_checkpoint(age_h):
    for name, target, latest in collect.CHECKPOINTS:
        if target <= age_h <= latest:
            return name
    return None


def adopt(db, mid, rec, legacy):
    """The older files knew some posts' folder and tags that the publish log lost (posted by hand):
    merge the folder's record into this media id and fill in the tags."""
    posts = db["posts"]
    folder = legacy.get("folder")
    if folder and f"folder:{folder}" in posts:
        old = posts.pop(f"folder:{folder}")
        rec.update({k: v for k, v in old.items() if not rec.get(k)})
        rec["source"] = old.get("source") or "bot"
    for src, dst in (("reel_genre", "genre"), ("reel_visual_style", "style"), ("folder", "folder"), ("topic", "topic"),
                     ("hook", "hook"), ("slot", "slot"), ("post_time", "post_time"), ("angle", "angle"), ("source", "source")):
        if legacy.get(src) and (not rec.get(dst) or (dst == "source" and rec.get(dst) == "instagram app")):
            rec[dst] = legacy[src]
    if rec.get("folder") and rec.get("record") != "full":
        got = content.read_folder(rec["folder"], use_git=True)
        if got.get("on_screen") or got.get("voiceover"):
            rec.update({k: v for k, v in got.items() if not rec.get(k) or k in ("hook", "cta", "caption")})
            rec["record"] = "full"
            content.record_opportunity(rec, got, mid, rec["folder"])
    if rec.get("source") == "instagram app" and (legacy.get("reel_genre") or legacy.get("folder")):
        rec["source"] = "bot"


def link(db, mid, r, media_type):
    """Join a legacy post to its content record: by the folder the legacy file names first, and only
    then by time (attach_caption), so a nearby folder can't claim it."""
    posts = db.setdefault("posts", {})
    folder = r.get("folder")
    if folder and mid not in posts and f"folder:{folder}" in posts:
        posts[mid] = {**posts.pop(f"folder:{folder}"), "media_id": mid}
    rec = content.attach_caption(db, mid, r.get("caption"), r.get("permalink"), r.get("posted_at"), media_type)
    adopt(db, mid, rec, r)


def run():
    db = content.sync(use_git=True)
    snaps = store.load(collect.FILE)
    posts = snaps.setdefault("posts", {})
    added = 0
    for mid, r in _load(LEGACY_INSIGHTS).items():
        m = r.get("metrics") or {}
        if m.get("reach") is None:
            continue
        k = "reel" if r.get("format") == "reel" else "feed"
        rec = posts.setdefault(mid, {"posted_at": r.get("posted_at"), "kind": k})
        age_h = (r.get("age_days") or 3) * 24
        cp = nearest_checkpoint(age_h) or "3d"
        if cp not in rec.setdefault("checkpoints", {}):  # an existing reading is never overwritten
            rec["checkpoints"][cp] = {"at": r.get("measured_at"), "age_h": round(age_h, 1), "metrics": m,
                                      "metric_status": {x: "measured" for x in m}, "status": "done", "from": "legacy"}
            added += 1
        link(db, mid, r, "VIDEO" if k == "reel" else "CAROUSEL_ALBUM")  # content is joined either way
    for mid, r in _load(LEGACY_VIEWS).items():
        rec = posts.setdefault(mid, {"posted_at": r.get("posted_at"), "kind": "reel"})
        for key, cp in (("views_1d", "1d"), ("views_7d", "7d")):
            if r.get(key) is None or cp in rec.setdefault("checkpoints", {}):
                continue
            age_h = (r.get(key + "_age") or (1 if cp == "1d" else 7)) * 24
            if nearest_checkpoint(age_h) != cp:
                rec["checkpoints"].setdefault(cp, {"status": "missed", "note": f"legacy reading at {age_h / 24:.1f} days"})
                continue
            rec["checkpoints"][cp] = {"at": None, "age_h": round(age_h, 1), "metrics": {"views": r[key]},
                                      "metric_status": {"views": "measured"}, "status": "done", "from": "legacy"}
            added += 1
        link(db, mid, r, "VIDEO")
    store.save(collect.FILE, snaps)
    store.save(content.FILE, db)
    store.mark("backfill", True, f"{added} legacy readings added")
    print(f"Backfill: {added} legacy readings, {len(db.get('posts', {}))} posts on record")
