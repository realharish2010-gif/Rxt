"""Our own posts waiting for a calendar slot: queue/queue.json.

Each entry is a finished post (a video for a Reel, one image, or 2 to 10 images for a carousel)
with its caption. People add them on the dashboard's Queue page (or by hand). When the calendar
runs the entry's slot on its day, `main.py generate` posts it in that slot instead of making a new
post, and `main.py publish` sends it to Instagram as usual. If that slot is missed (a block, a
skipped run) it goes out in the same slot the next day. The day's limits still apply: one post per
slot, at most max_per_day a day, the gap between posts.

Files:
  queue/queue.json   the entries. Written by people and the dashboard, never by the bot, so the
                     bot's commits never clash with an upload made at the same time.
  queue/used.json    {id: {"local_day", "folder"}} or {id: {"local_day", "failed"}}, written only
                     by the bot. A used entry is never posted again.
  queue/media/<id>/  the uploaded files. Removed by the bot two days after the post went out (by
                     then it is copied into posts/<folder>/ and the workflow artifact).

Entry fields:
  id          unique name
  kind        reel | image | carousel   (older entries without it are Reels)
  media       list of file paths relative to the repo root (older entries: "video")
  slot        calendar slot to post in (morning / midday / evening)
  not_before  the local day (YYYY-MM-DD) it goes out; a missed slot moves it to the next day
  caption     the Instagram caption (config caption_footer is added below it)
  topic       short name shown in logs and the dashboard
  cover_ms    Reels: the frame used as the cover, in milliseconds
  trial       Reels only, optional: post it as a trial Reel (shown to non-followers first).
              "auto" = Instagram shares it with followers if it does well; "manual" = we
              decide in the Instagram app (the API cannot do that step)
  angle       educational | promotional | trend-tied | general trends (counts towards the
              daily caps of the posts the bot makes itself, e.g. one promotional a day)
  source      "upload" for posts added on the dashboard; added_by, added_at
  content_type, hook_style, topic_area, hook, template, reel_style   optional learning tags
Uploaded and ready-made posts are measured like any other post, but never steer what Gemini
makes next (learning.measured_posts leaves them out).
"""
import datetime as dt
import json
import os
import pathlib
import shutil

ROOT = pathlib.Path(__file__).parent
QUEUE = ROOT / "queue" / "queue.json"
USED = ROOT / "queue" / "used.json"
MEDIA = ROOT / "queue" / "media"
KEEP_MEDIA_DAYS = 2  # uploads stay this long after posting, then only posts/<folder>/ keeps them


def _read(path, empty):
    try:
        return json.loads(path.read_text()) if path.exists() else empty
    except ValueError:
        print(f"::warning::{path.relative_to(ROOT)} is not valid JSON, ignoring it")
        return empty


def used_log():
    return _read(USED, {})


def _save_used(used):
    USED.parent.mkdir(parents=True, exist_ok=True)
    USED.write_text(json.dumps(used, indent=2, ensure_ascii=False) + "\n")


def load():
    """Every entry, with "used" filled in from used.json (or the entry's own older "used" field)."""
    used = used_log()
    items = _read(QUEUE, [])
    for it in items:
        if it.get("id") in used:
            it["used"] = used[it["id"]]
    return items


def kind(item):
    return item.get("kind") or "reel"


def media(item):
    return item.get("media") or ([item["video"]] if item.get("video") else [])


def due(slot, local_day, reels_today, reels_per_day):
    """The entry to post in this slot today, or None. One planned for today goes first, then any
    that missed their day (oldest day first), then the oldest upload."""
    if not slot:
        return None
    forced = os.environ.get("FORMAT", "").strip().lower()
    cands = [it for it in load() if not it.get("used") and it.get("slot") == slot
             and it.get("id") and it.get("not_before", "") <= local_day]
    cands.sort(key=lambda it: (it.get("not_before") != local_day, it.get("not_before", ""), it.get("added_at", "")))
    for item in cands:
        k = kind(item)
        if forced in ("reel", "carousel") and (forced == "reel") != (k == "reel"):
            print(f"Queued post {item['id']!r} waits: this run was asked for a {forced}")
            return None
        # older hand-made entries keep the Reels-per-day plan; an upload was given its slot on purpose
        if k == "reel" and item.get("source") != "upload" and reels_today >= reels_per_day:
            print(f"Queued Reel {item['id']!r} waits: today already has {reels_today} Reel(s)")
            return None
        missing = [m for m in media(item) if not (ROOT / m).exists()]
        if missing or not media(item):
            print(f"::warning::Queued post {item['id']!r} skipped: {', '.join(missing) or 'no files'} missing")
            continue
        return item
    return None


def mark_used(item_id, local_day, folder):
    used = used_log()
    used[item_id] = {"local_day": local_day, "folder": folder}
    _save_used(used)


def mark_failed(item_id, local_day, reason):
    """A file Instagram could never take (too short, unreadable): stop trying it, say why."""
    used = used_log()
    used[item_id] = {"local_day": local_day, "failed": str(reason)[:300]}
    _save_used(used)


def put_back(item_id):
    """The draft made from this entry was replaced before anyone published it: queue it again."""
    used = used_log()
    if used.pop(item_id, None) is not None:
        _save_used(used)
        print(f"Queued post {item_id!r} was never published, so it is back in the queue")


def prune(local_day):
    """Deletes uploaded files a while after their post went out (or failed), and files of entries
    that are no longer in the queue. Only touches queue/media/."""
    if not MEDIA.exists():
        return
    try:  # an unreadable list says nothing about which files are still needed, so keep them all
        readable = isinstance(json.loads(QUEUE.read_text()), list)
    except (OSError, ValueError):
        readable = False
    if not readable:
        print("::warning::queue/queue.json is missing or not valid, so no uploaded files are removed")
        return
    items = {it["id"]: it for it in load() if it.get("id")}
    cutoff = (dt.date.fromisoformat(local_day) - dt.timedelta(days=KEEP_MEDIA_DAYS)).isoformat()
    for d in MEDIA.iterdir():
        if not d.is_dir():
            continue
        it = items.get(d.name)
        if it is None or (it.get("used") and it["used"].get("local_day", "9999") <= cutoff):
            shutil.rmtree(d)
            print(f"Removed the uploaded files of {d.name!r} (no longer needed)")


# ---------------------------------------------------------------- getting files ready for Instagram

class BadMedia(Exception):
    """The upload cannot be posted (wrong length, unreadable file)."""


def _run(cmd):
    import subprocess
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise BadMedia(f"{cmd[0]} could not read the file: {(r.stderr or '').strip().splitlines()[-1:] or ['?']}")
    return r.stdout


def video_seconds(path):
    out = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)])
    try:
        return float(out.strip())
    except ValueError:
        raise BadMedia("could not tell how long the video is")


def prepare_reel(src, outdir, cover_ms):
    """A video Instagram accepts as a Reel: H.264 + AAC MP4, at most 1080x1920 (shape kept),
    30 fps, 3 s to 15 min. Writes reel.mp4 and cover.jpg (the frame at cover_ms)."""
    secs = video_seconds(src)
    if secs < 3 or secs > 15 * 60:
        raise BadMedia(f"the video is {secs:.1f} s long; Instagram Reels must be 3 s to 15 min")
    out = outdir / "reel.mp4"
    _run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0?",
          "-vf", "scale=w='min(1080,iw)':h='min(1920,ih)':force_original_aspect_ratio=decrease,"
                 "scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=30,format=yuv420p",
          "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "20", "-maxrate", "8M",
          "-bufsize", "16M", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", str(out)])
    at = min(max(cover_ms, 0) / 1000, max(secs - 0.1, 0))
    try:
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(out), "-frames:v", "1",
              "-q:v", "3", str(outdir / "cover.jpg")])
    except BadMedia as e:  # the cover is only for the dashboard
        print("No cover picture:", e)
    return out


def image_ratio(path):
    out = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                "-of", "csv=p=0", str(path)])
    try:
        w, h = (int(x) for x in out.strip().split(",")[:2])
        return w / h
    except ValueError:
        raise BadMedia("could not read the picture's size")


def prepare_images(srcs, outdir):
    """JPEGs Instagram accepts: 1080 wide, between 4:5 (portrait) and 1.91:1 (landscape). Every
    slide of a carousel gets the first picture's shape (Instagram crops the others to it), with
    black bars where a picture does not fill it, so nothing is cut off. Returns the file names."""
    ratio = min(max(image_ratio(srcs[0]), 0.8), 1.91)
    w, h = 1080, int(round(1080 / ratio / 2)) * 2
    names = []
    for i, src in enumerate(srcs, 1):
        name = f"slide_{i}.jpg"
        _run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-frames:v", "1",
              "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,"
                     "format=yuvj420p", "-q:v", "2", str(outdir / name)])
        names.append(name)
    return names
