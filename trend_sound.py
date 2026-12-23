"""The trend's own sound on a Viral Trend Reel (Harish, 2026-12-23: "relevant trending audio, where properly
licensed"). Instagram's Audio API lets a business account put a recording from Instagram's own library on a
Reel while posting it: developers.facebook.com/docs/instagram-platform/content-publishing/audio-api
Nothing is downloaded or mixed in by us, and the library only offers what this account may use.

- The Reel is always rendered with our own music as well (reel.mp4), which Facebook, YouTube and the fallback use.
- no_music.m4a (made with it) holds the voice and the sound effects alone. When Instagram has the exact
  recording, a copy of the Reel with that soundtrack goes up and Instagram plays the recording under it.
- Anything that goes wrong before the Reel is live means it is posted with our own music instead.

It plays from the recording's start and can't be previewed (Meta's limits). Only Viral Trend Reels use it.
STATE remembers whether it has ever worked on this account: until then viral.study passes over trends that
nobody would recognise without their recording.
"""
import datetime as dt
import json
import pathlib
import re
import subprocess

import requests

ROOT = pathlib.Path(__file__).resolve().parent
STATE = ROOT / "analytics" / "intel" / "trend_sound.json"
CLEAN = "no_music.m4a"
UNDER_VOICE = 35  # Instagram's 0-100: about as far under the voice as our own music sits


def proven():
    try:
        return json.loads(STATE.read_text()).get("works") is True
    except (OSError, ValueError, AttributeError):
        return False


def _words(text):
    return re.findall(r"[^\W_]+", re.sub(r"\(.*?\)|\[.*?\]|['’]", "", str(text or "").lower()))


def matches(want, item):
    """Is this library item the recording we mean? Same title, and the same artist or creator. The wrong song
    is worse than none, so a sound without a known artist never matches."""
    who, theirs = set(_words(want.get("artist"))), set(_words(item.get("display_artist") or item.get("ig_username")))
    return bool(who and theirs and _words(want.get("title")) == _words(item.get("title")) and (who <= theirs or theirs <= who))


def find(want, graph, token, uid):
    """The library's item for this sound, or None. One Instagram call."""
    r = requests.get(f"{graph}/ig_audio", params={"audio_type": want["kind"], "user_id": uid, "search_query": f"{want['title']} {want.get('artist') or ''}".strip(),
                                                  "access_token": token}, timeout=30)
    if not r.ok:
        print(f"::warning::Instagram's audio library could not be searched: {r.text[:300]}")
        return None
    return next((x for x in r.json().get("data") or [] if isinstance(x, dict) and x.get("audio_id") and matches(want, x)), None)


def without_music(video, out):
    """A copy of the Reel with only the voice and effects. The picture is copied untouched."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(pathlib.Path(video).with_name(CLEAN)), "-map", "0:v", "-map", "1:a",
                    "-c", "copy", "-movflags", "+faststart", str(out)], check=True)


def attach(post, graph, token, uid, video, tmp):
    """(video to send, extra fields for Instagram), or None to post the Reel as it is. Never raises."""
    want = post.get("trend_sound")
    if not (isinstance(want, dict) and want.get("title") and pathlib.Path(video).with_name(CLEAN).exists()):
        return None
    try:
        item = find(want, graph, token, uid)
        if not item:
            print(f"The trend's sound {want['title']!r} is not in Instagram's library for this account: posting with our own music")
            return None
        copy = pathlib.Path(tmp) / "trend-sound.mp4"
        without_music(video, copy)
        voice = "+ voice (" in str((post.get("render") or {}).get("music") or "")
        return copy, {"audio_configuration": json.dumps({"audio_id": item["audio_id"], "audio_volume": UNDER_VOICE if voice else 100, "video_volume": 100})}
    except Exception as e:
        # never the error's own words: a failed request's address holds the token
        print(f"::warning::The trend's sound could not be prepared ({type(e).__name__}): posting with our own music")
        return None


def note(works, why=""):
    """Remembers whether this account can do it at all. A later failure never undoes a success."""
    if proven():
        return
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"works": works, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "why": str(why)[:300]}, indent=1) + "\n")
