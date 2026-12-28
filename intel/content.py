"""Content intelligence database (analytics/intel/content.json): one record per published post with
what it was (topic, hook, script, caption, CTA, format, length, genre, style, time) so results can
be traced back to choices. Reel folders in posts/ are pruned after ~21 runs, so this runs often
and copies what matters before the folder goes.

Record keys: the Instagram media id once known, else "folder:<posts folder>".
"record": "full" when the Reel's script and meta were read, "partial" when only the publish log
or caption was available (older posts, carousels, our own uploads).
"""
import json
import pathlib
import re
import subprocess

from . import store

POSTS = store.ROOT / "posts"
PUBLISHED = POSTS / "published.json"
HISTORY = store.ROOT / "history.json"
FILE = "content.json"
LOG_FIELDS = ("topic", "hook", "template", "content_type", "hook_style", "topic_area", "angle", "promo_angle",
              "slot", "post_time", "local_day", "format", "source", "reel_genre", "reel_visual_style",
              "reel_style_by", "reel_engine", "reel_director", "reel_format", "reel_idea", "sequel_of",
              "follow_up_of", "genre_turn", "reel_length", "hook_mark", "viral_trend", "viral_element", "viral_kept", "opening", "patterns", "spare", "ai_label",
              "restyle_of", "remake_of", "trial", "run_id", "forced")


def _json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _git_json(rel):
    """A file that was pruned from posts/: its last committed version, from git history (works on a
    full clone; GitHub Actions' shallow checkout has no history, so the backfill is run once by hand)."""
    try:
        rev = subprocess.run(["git", "log", "-1", "--format=%H", "--diff-filter=D", "--", rel], cwd=store.ROOT,
                             capture_output=True, text=True, timeout=30).stdout.strip()
        if not rev:
            return None
        out = subprocess.run(["git", "show", f"{rev}^:{rel}"], cwd=store.ROOT, capture_output=True, text=True, timeout=30)
        return json.loads(out.stdout) if out.returncode == 0 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def read_folder(folder, use_git=False):
    """What a Reel's folder says about it: script, hook, spine, CTA, length, genre, style, music."""
    base = POSTS / folder

    def get(name):
        p = base / name
        if p.exists():
            return _json(p)
        return _git_json(f"posts/{folder}/{name}") if use_git else None

    meta = get("meta.json")
    if not isinstance(meta, dict):
        return {}
    voice = get("voice.json") or {}
    timeline = meta.get("timeline") if isinstance(meta.get("timeline"), dict) else {}
    out = {
        "topic": meta.get("topic"), "idea": meta.get("idea"), "reel_format": meta.get("format"),
        "set": meta.get("set"), "spine": meta.get("spine"), "hook": meta.get("hook"),
        "on_screen": meta.get("on_screen") if isinstance(meta.get("on_screen"), list) else None,
        "voiceover": [ln.get("say") for ln in voice.get("lines", []) if isinstance(ln, dict) and ln.get("say")] or None,
        "camera": meta["camera"][:300] if isinstance(meta.get("camera"), str) else None,
        "cta": meta.get("cta"), "caption": meta.get("caption"),
        "duration_s": voice.get("duration") or timeline.get("duration"),
        # from the intelligence brief (intel/brief.py): the 3 scored concepts and the levers used
        "idea_scores": [x for x in meta["idea_scores"] if isinstance(x, dict)][:3] or None
        if isinstance(meta.get("idea_scores"), list) else None,
        "levers": meta.get("levers") if isinstance(meta.get("levers"), dict) else None,
    }
    g, s, m = get("genre.json") or {}, get("style.json") or {}, get("music.json") or {}
    if g.get("genre"):
        out["genre"] = g["genre"]
    if s.get("style"):
        out["style"] = s["style"]
    if m.get("track"):
        out["music"] = m["track"]
    return {k: v for k, v in out.items() if v not in (None, "", [])}


def cta_from_caption(caption):
    """The caption's call to action: its last question or its 'Follow/Save/Share/Comment' line."""
    lines = [ln.strip() for ln in (caption or "").split("\n") if ln.strip() and not ln.strip().startswith("#")]
    lines = [ln for ln in lines if "not personalised financial advice" not in ln.lower()
             and not ln.lower().startswith("illustration at an assumed")]
    for ln in reversed(lines):
        if re.match(r"(?i)^(follow|save|share|comment|tag|send|drop|tell)\b", ln) or re.sub(r"[^\w?!.)]+$", "", ln).endswith("?"):
            return ln[:200]
    return None


def sync(use_git=False):
    """Bring content.json up to date with the publish log and the Reel folders still in posts/."""
    db = store.load(FILE)
    posts = db.setdefault("posts", {})
    log = _json(PUBLISHED) or []
    audience = store.CFG.get("audience") or store.CFG.get("niche", "")
    changed = 0
    for e in log:
        if not isinstance(e, dict) or not (e.get("media_id") or e.get("folder")) or e.get("old_account"):
            continue  # old_account: posted on the account we switched away from (switch_account.py)
        key = e.get("media_id") or f"folder:{e['folder']}"
        old_key = f"folder:{e['folder']}" if e.get("folder") else None
        if not e.get("media_id") and e.get("folder"):
            # posted by hand: once matched to its Instagram media id (attach_caption) the record lives there
            key = next((k for k, r in posts.items() if not k.startswith("folder:") and r.get("folder") == e["folder"]), key)
        rec = posts.pop(old_key, None) if (old_key and old_key != key and old_key in posts) else None
        rec = rec or posts.get(key) or {}
        before = json.dumps(rec, sort_keys=True)
        rec.update({k: e[k] for k in LOG_FIELDS if e.get(k) not in (None, "")})
        rec.update(media_id=e.get("media_id") or rec.get("media_id"), folder=e.get("folder"), published_at=e.get("at"),
                   by_hand=bool(e.get("by_hand")) or None)
        if e.get("trend"):
            rec["trend"] = {k: e["trend"].get(k) for k in ("id", "headline", "source", "link") if e["trend"].get(k)}
        if rec.get("record") != "full" and e.get("folder"):
            got = read_folder(e["folder"], use_git=use_git)
            if got.get("on_screen") or got.get("voiceover"):
                rec.update(got)
                rec["record"] = "full"
                record_opportunity(rec, got, rec.get("media_id") or e["folder"], e["folder"])
        rec.setdefault("format", "reel" if rec.get("reel_genre") or rec.get("genre") else rec.get("format"))
        rec["genre"] = rec.get("genre") or rec.get("reel_genre")
        rec["style"] = rec.get("style") or rec.get("reel_visual_style")
        rec.setdefault("target_audience", audience[:300])
        rec.setdefault("record", "partial")
        rec = {k: v for k, v in rec.items() if v not in (None, "", [])}
        if json.dumps(rec, sort_keys=True) != before:
            posts[key] = rec
            changed += 1
    db["posts"] = posts
    store.save(FILE, db)
    store.mark("content", True, f"{len(posts)} posts on record, {changed} updated")
    print(f"Content database: {len(posts)} posts, {changed} updated")
    return db


def record_opportunity(rec, got, owner, folder=None):
    """A Reel names the opportunity it used (levers.opportunity). Count it only if it is one we offered."""
    opp = (got.get("levers") or {}).get("opportunity")
    if not (opp and isinstance(opp, str) and opp.lower() not in ("null", "none")):
        return
    from . import trends_ig
    o = trends_ig.mark_used(opp, owner, also=(folder, f"folder:{folder}" if folder else None, rec.get("media_id")))
    if o:
        rec["opportunity"], rec["trend_format"] = o["id"], o["format_id"]
    else:  # kept for diagnosis, not counted as a format
        rec["opportunity_unverified"] = opp


FMT = {"VIDEO": "reel", "REELS": "reel", "CAROUSEL_ALBUM": "carousel", "IMAGE": "image"}


def attach_caption(db, media_id, caption, permalink=None, posted_at=None, media_type=None):
    """Fill in what only Instagram knows (the caption as posted, the link), and the CTA from it."""
    posts = db.setdefault("posts", {})
    rec = posts.get(media_id)
    if posted_at and (rec is None or (rec.get("source") == "instagram app" and not rec.get("folder"))):
        # a bot post logged without its media id (posted by hand): match by time, same format, and only
        # when exactly one folder fits; otherwise leave it unresolved rather than guess
        import datetime as dt
        t = dt.datetime.fromisoformat(posted_at)
        kind = FMT.get(media_type)
        cands = [k for k, r in posts.items() if k.startswith("folder:") and r.get("published_at")
                 and abs((dt.datetime.fromisoformat(r["published_at"]) - t).total_seconds()) < 15 * 60
                 and (not kind or not r.get("format") or r["format"] == kind)]
        if len(cands) == 1:
            ig = {k: v for k, v in (rec or {}).items() if k in ("caption", "permalink", "posted_at")}
            rec = posts[media_id] = {**posts.pop(cands[0]), **ig, "media_id": media_id}
            if rec.get("source") == "instagram app":  # only the placeholder goes; "upload" etc. stay
                rec.pop("source")
    if rec is None:  # posted in the app by hand, not through the bot
        rec = posts[media_id] = {"media_id": media_id, "source": "instagram app", "record": "partial",
                                 "format": FMT.get(media_type)}
    if caption and not rec.get("caption"):
        rec["caption"] = caption[:2200]
    if not rec.get("cta"):
        cta = cta_from_caption(rec.get("caption"))
        if cta:
            rec["cta"], rec["cta_from"] = cta, "caption"
    if not rec.get("hook") and rec.get("caption"):
        rec["hook"], rec["hook_from"] = rec["caption"].split("\n")[0][:160], "caption"
    if permalink:
        rec["permalink"] = permalink
    if posted_at:
        rec["posted_at"] = posted_at
    return rec
