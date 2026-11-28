"""Ready-made posts waiting for a calendar slot: queue/queue.json.

Each entry is a finished Reel (an MP4 already in the repo) plus its caption and tags. When the
calendar runs the entry's slot on or after its "not_before" day, `main.py generate` posts it in
that slot instead of making a new post, and `main.py publish` sends it to Instagram as usual.
It is logged like any other Reel, so `main.py learn` measures it 3 days later; "reel_style" and
"template" mark it so its numbers can be compared with the generated Reels.

Entry fields:
  id          unique name
  video       path of the MP4, relative to the repo root
  slot        calendar slot to post in (morning / midday / evening)
  not_before  first local day (YYYY-MM-DD) it may go out
  topic, hook, caption, cover_ms, template, reel_style
  content_type, hook_style, topic_area, angle   (the usual learning tags)
  used        set when it is taken: {"local_day", "folder"}; a used entry is never posted again
"""
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).parent
QUEUE = ROOT / "queue" / "queue.json"


def load():
    return json.loads(QUEUE.read_text()) if QUEUE.exists() else []


def due(slot, local_day, reels_today, reels_per_day):
    """The first unused entry for this slot that may go out today, or None."""
    if not slot or os.environ.get("FORMAT", "").strip().lower() == "carousel":
        return None  # a person asked for a carousel in this run
    for item in load():
        if item.get("used") or item.get("slot") != slot or item.get("not_before", "") > local_day:
            continue
        if reels_today >= reels_per_day:
            print(f"Queued Reel {item['id']!r} waits: today already has {reels_today} Reel(s)")
            return None
        if not (ROOT / item["video"]).exists():
            print(f"::warning::Queued Reel {item['id']!r} skipped: {item['video']} is missing")
            continue
        return item
    return None


def mark_used(item_id, local_day, folder):
    items = load()
    for it in items:
        if it["id"] == item_id:
            it["used"] = {"local_day": local_day, "folder": folder}
    QUEUE.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n")
