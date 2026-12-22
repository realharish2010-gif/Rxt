"""Also post each Reel to a Facebook Page and to YouTube Shorts, after it is live on Instagram.

Both are off until switched on from the dashboard's Overview (repository variables POST_FACEBOOK
and POST_YOUTUBE = "true"; Harish, 2026-12-15). They reuse the same MP4 and caption.
Instagram always comes first: main.publish only calls this once the Instagram post is out and
recorded, and nothing here can stop the run. A missing key, a refused token or a failed upload is
logged as a warning and recorded with the post; the other network still gets its turn.
Each upload is tried once: a retry could put the same Reel up twice.

Keys (GitHub repository secrets, see the pull request that added this for how to make them):
  Facebook: FB_PAGE_ID, plus FB_PAGE_TOKEN (a Page access token). Without FB_PAGE_TOKEN the Page
            token is asked for with IG_TOKEN, which works when that token has Page permissions.
  YouTube:  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (OAuth, YouTube Data API v3).
Optional, in config.json "crosspost": youtube_privacy (public, unlisted or private),
youtube_category (27 = Education).

Only Reels are cross-posted: YouTube takes videos only, and carousels stay on Instagram.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import time

import requests

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
GRAPH = os.environ.get("IG_GRAPH", "https://graph.facebook.com/v27.0")

DEFAULTS = {
    "youtube_privacy": "public",
    "youtube_category": "27",  # Education
}


class Skip(Exception):
    """A network that is switched on but can't post yet (a missing key): not an error."""


class Failed(RuntimeError):
    """An upload that went wrong after the network made a video (`video_id`), so it may still exist there."""

    def __init__(self, msg, video_id=None):
        super().__init__(msg)
        self.video_id = video_id


def settings():
    return {**DEFAULTS, **CFG.get("crosspost", {})}


def switched_on(name):
    return os.environ.get(name, "").strip().lower() == "true"


def run(post, video, save=None):
    """Cross-post a published Reel. Returns {"facebook": {...}, "youtube": {...}} for the networks
    that are switched on: {"id": ...} when posted, {"skipped": why} or {"error": ...} otherwise.
    `save(done)` is called after each network, so a result is kept even if the run stops later.
    The results are committed to the repo, so an error keeps only a fixed note (and the video id,
    when there is one); the full message from Facebook or Google goes to the run log only."""
    wanted = [n for n, var in (("facebook", "POST_FACEBOOK"), ("youtube", "POST_YOUTUBE")) if switched_on(var)]
    if not wanted:
        return {}
    if post.get("format") != "reel":
        print(f"Not cross-posting to {' and '.join(wanted)}: only Reels go there, this is a {post.get('format') or 'carousel'}")
        return {}
    if post.get("trial"):
        print(f"::warning::Not cross-posting to {' and '.join(wanted)}: this is an Instagram trial Reel, "
              "shown to non-followers first. Post it there by hand if you share it more widely.")
        return {n: {"skipped": "trial Reel: kept to Instagram"} for n in wanted}
    video = pathlib.Path(video)
    done = {}
    for name in wanted:
        send = {"facebook": to_facebook, "youtube": to_youtube}[name]
        label = "Facebook" if name == "facebook" else "YouTube"
        try:
            if not video.exists():
                raise Skip(f"{video.name} is not here (the MP4 is kept as a workflow artifact)")
            print(f"Posting the Reel to {label}", flush=True)
            done[name] = send(post, video)
            if done[name].get("unconfirmed"):
                print(f"::warning::Sent to {label} ({done[name]['id']}), but {done[name]['unconfirmed']}")
            else:
                print(f"Posted to {label}: {done[name]['id']}")
        except Skip as e:
            done[name] = {"skipped": str(e)}
            print(f"::warning::Not posted to {label}: {e}")
        except (Exception, SystemExit) as e:  # never stop the run: Instagram already has the post
            vid = getattr(e, "video_id", None)
            done[name] = {"error": "upload failed, see the run log", **({"id": vid} if vid else {})}
            print(f"::warning::Posting to {label} failed: {str(e)[:500]}")
        if save:
            save(done)
    return done


# ---------------------------------------------------------------- Facebook Page Reels

def _fb_check(r, what, video_id=None):
    if not r.ok:
        raise Failed(f"Facebook error {what}: {r.text[:400]}", video_id)
    return r.json()


def page_token(page_id):
    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    if token:
        return token
    user = os.environ.get("IG_TOKEN", "").strip()
    if not user:
        raise Skip("the FB_PAGE_TOKEN secret is not set")
    # the token goes in a header, never the address: an error message quotes the address
    r = requests.get(f"{GRAPH}/{page_id}", params={"fields": "access_token"},
                     headers={"Authorization": f"Bearer {user}"}, timeout=30)
    token = r.json().get("access_token") if r.ok else None
    if not token:
        raise Skip("the FB_PAGE_TOKEN secret is not set, and the Instagram token can't post to the Page")
    return token


def to_facebook(post, video):
    """Facebook's Reels Publishing API: start, upload the bytes, finish. Returns {"id": video id},
    plus "unconfirmed" when Facebook had not finished publishing it by the end of the wait."""
    page = os.environ.get("FB_PAGE_ID", "").strip()
    if not page:
        raise Skip("the FB_PAGE_ID secret is not set")
    token = page_token(page)
    start = _fb_check(requests.post(f"{GRAPH}/{page}/video_reels",
                                    data={"upload_phase": "start", "access_token": token}, timeout=60), "starting the upload")
    vid = start["video_id"]
    version = GRAPH.rstrip("/").rsplit("/", 1)[-1]
    url = start.get("upload_url") or f"https://rupload.facebook.com/video-upload/{version}/{vid}"
    with open(video, "rb") as f:  # streamed, not read into memory
        _fb_check(requests.post(url, headers={"Authorization": f"OAuth {token}", "offset": "0",
                                              "file_size": str(video.stat().st_size),
                                              "Content-Type": "application/octet-stream"},
                                data=f, timeout=600), "uploading the video")
    import ai_label
    finish = {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
              "description": post.get("caption", ""), "access_token": token}
    if ai_label.wanted(post):
        finish[ai_label.FIELD] = "true"
    r = requests.post(f"{GRAPH}/{page}/video_reels", data=finish, timeout=60)
    if not r.ok and finish.get(ai_label.FIELD) and ai_label.refused(r.text):
        print(f"::warning::Facebook did not take the AI label, posting without it: {r.text[:300]}")
        finish.pop(ai_label.FIELD)
        r = requests.post(f"{GRAPH}/{page}/video_reels", data=finish, timeout=60)
    _fb_check(r, "publishing the Reel", vid)
    for _ in range(30):  # Facebook processes the video after "finish"; usually under 2 minutes
        try:
            st = requests.get(f"{GRAPH}/{vid}", params={"fields": "status"},
                              headers={"Authorization": f"Bearer {token}"}, timeout=30).json().get("status") or {}
        except (requests.RequestException, ValueError):
            st = {}
        phases = [st.get("video_status")] + [(st.get(k) or {}).get("status") for k in ("processing_phase", "publishing_phase")]
        if "error" in phases:
            raise Failed(f"Facebook could not process or publish the Reel (video {vid}): {json.dumps(st)[:300]}", vid)
        if (st.get("publishing_phase") or {}).get("status") == "complete":
            return {"id": vid}
        time.sleep(10)
    # not uploaded again: it may still go live by itself
    return {"id": vid, "unconfirmed": "Facebook had not confirmed it was published after 5 minutes"}


# ---------------------------------------------------------------- YouTube Shorts

def _no_angles(text):
    return (text or "").replace("<", "").replace(">", "")


def youtube_title(post):
    """Up to 100 characters, with #Shorts at the end (YouTube refuses < and > in titles)."""
    base = _no_angles(post.get("hook") or post.get("topic") or "RXT").split("\n")[0]
    base = " ".join(re.sub(r"#\w+", "", base).split()) or "RXT"
    room = 100 - len(" #Shorts")
    if len(base) > room:
        base = base[:room - 1].rsplit(" ", 1)[0].rstrip(" ,.;:-") + "…"
    return f"{base} #Shorts"


def youtube_tags(caption):
    """The caption's hashtags as tags, 500 characters in all at most."""
    tags, size = [], 0
    for t in dict.fromkeys(re.findall(r"#(\w+)", caption or "")):
        if t.lower() == "shorts" or size + len(t) + 1 > 500:
            continue
        tags.append(t)
        size += len(t) + 1
    return tags


def youtube_description(post):
    return _no_angles(post.get("caption", ""))[:4900]


def youtube_token():
    keys = {k: os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    missing = [k for k, v in keys.items() if not v]
    if missing:
        raise Skip(f"the {', '.join(missing)} secret{'s are' if len(missing) > 1 else ' is'} not set")
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": keys["YT_CLIENT_ID"], "client_secret": keys["YT_CLIENT_SECRET"],
        "refresh_token": keys["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if not r.ok:
        raise RuntimeError(f"Google refused the YouTube key ({r.text[:300]}); make a new refresh token")
    return r.json()["access_token"]


def video_shape(video):
    """(seconds, width, height) from ffprobe, or None when ffprobe isn't installed or can't read it."""
    if not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", str(video)],
                             capture_output=True, text=True, timeout=60, check=True).stdout
        info = json.loads(out)
        st = info["streams"][0]
        return float(info["format"]["duration"]), int(st["width"]), int(st["height"])
    except (subprocess.SubprocessError, OSError, ValueError, KeyError, IndexError) as e:
        print("Could not measure the video for YouTube:", e)
        return None


def check_short(video):
    """A Short is vertical or square and at most 3 minutes; anything else would be a normal video."""
    shape = video_shape(video)
    if not shape:
        return
    seconds, width, height = shape
    if seconds > 180:
        raise Skip(f"the Reel is {seconds:.0f} seconds long, and a YouTube Short can be 3 minutes at most")
    if width > height:
        raise Skip(f"the Reel is wider than it is tall ({width}x{height}), so YouTube would not show it as a Short")


def to_youtube(post, video):
    """Resumable upload with the YouTube Data API. A vertical video under 3 minutes is a Short.
    Returns {"id": video id}."""
    check_short(video)
    token = youtube_token()
    s = settings()
    meta = {
        "snippet": {"title": youtube_title(post), "description": youtube_description(post),
                    "tags": youtube_tags(post.get("caption")), "categoryId": str(s["youtube_category"])},
        "status": {"privacyStatus": s["youtube_privacy"], "selfDeclaredMadeForKids": False},
    }
    size = video.stat().st_size
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                      params={"uploadType": "resumable", "part": "snippet,status"},
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
                      data=json.dumps(meta), timeout=60)
    if not r.ok or not r.headers.get("Location"):
        raise RuntimeError(f"YouTube error starting the upload: {r.text[:400]}")
    with open(video, "rb") as f:  # streamed, not read into memory
        up = requests.put(r.headers["Location"], headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"},
                          data=f, timeout=600)
    if not up.ok:
        raise RuntimeError(f"YouTube error uploading the video: {up.text[:400]}")
    body = up.json()
    privacy = (body.get("status") or {}).get("privacyStatus") or s["youtube_privacy"]
    if privacy != s["youtube_privacy"]:
        print(f"::warning::YouTube set this Short to {privacy}: an API project that "
              "Google has not audited can only upload private videos")
    return {"id": body["id"], "privacy": privacy}
