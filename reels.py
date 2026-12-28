"""Reels: when a Reel is posted, what it's about, its checks, and publishing it.

How a Reel is made (in the calendar's Reel slot, see config.json "reels"):
  1. idea: about once a week a sequel of a Reel that clearly beat the others on views (Harish,
     2026-12-02); otherwise Claude invents an original concept from scratch (Harish, 2026-12-06:
     the idea bank is gone). News, checklist and promotional topics stay carousels.
  2. Claude directs and renders a brand-new 3D Reel (reels3d.py, reel3d/DIRECTOR.md)
  3. the same compliance reviews as carousels, plus an editor pass on the script
  4. posted with the Instagram Reels API (resumable upload, so the MP4 never goes in git) and
     measured by the learning loop as format "reel"

Gemini never makes Reels (Harish, 2026-11-30). If Claude can't make one, the slot posts a carousel.
Compliance always comes first: every check can only block a Reel, never loosen a rule.
"""
import json
import os
import pathlib
import random
import re
import time

import requests

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())

DEFAULTS = {
    "enabled": True,
    "per_day": 1,  # Reels a day
    "slots": ["evening"],  # calendar slots that post a Reel instead of a carousel
    "remake_share": 0.5,  # share of Reels that remake a proven carousel, when one exists
    "remake_min_rel": 1.2,  # "proven" = scored at least this much better than a typical post
    # Claude (Claude Code on the Claude subscription) writes a brand-new 3D scene for every Reel, see
    # reels3d.py and reel3d/DIRECTOR.md. It is the only way Reels are made: Gemini never makes them.
    "style": "claude3d",
    # Harish wants the best quality and doesn't mind using more of the subscription (2026-11-30)
    "claude_model": "opus",  # the strongest model; falls back to claude_fallback_model when busy
    "claude_fallback_model": "sonnet",
    "claude_effort": "high",
    # pacing so the subscription lasts the week (Harish, 2026-11-30): Claude Code's own cost estimate
    # per Reel is logged to claude_usage.json; past 70% of the weekly budget the cheaper fallback model
    # directs, past 100% the Reel slot posts a carousel until older runs drop out of the 7 days
    # (this is what it is until Harish moves the slider on the dashboard; see claude_budget.py)
    "claude_weekly_budget_usd": 90,  # 50 until 2026-12-23, then 70 for a few hours (Harish)
    "claude_max_turns": 200,
    # Harish (2026-12-22): 3 hours to direct one Reel (60 minutes was too short for the photo-real
    # styles). GitHub stops any job at 6 hours, so directing, a second try included, must end
    # claude_total_minutes after it began: rendering (blender_render_minutes) and posting come after.
    # Raising either needs timeout-minutes in calendar.yml and reserve.yml checked too.
    "claude_minutes": 180,
    "claude_total_minutes": 210,
    "motion_blur": 3,  # sub-frames averaged per video frame (1 = off); smoother motion, slower render
    # rendering in parallel (Harish, 2026-12-02; reels3d.render, render_farm.py): this many GitHub
    # machines share the frames (1 = only the calendar run's own), each running this many browsers
    "render_machines": 16,  # 5 until the richly built places (setlib.js) made web 3D frames slower to draw
    "render_browsers": 2,
    # Blender styles (reels_blender.py; Harish, 2026-12-07): GitHub machines sharing the frames
    # (a public repo can run 20 jobs at once), minutes one helper gets for its stretch before this
    # machine takes it over, and the most the whole render may take
    "blender_machines": 16,
    "blender_part_minutes": 75,
    "blender_render_minutes": 110,
    # render quality for Blender styles (render.py): "standard" or "premium" (native 1080x1920 set,
    # 2x samples, path guiding, bevelled edges: about 5x the render time, measured; Harish decides)
    "blender_quality": "standard",
    # where Reel ideas come from: "invent" (Harish, 2026-12-06) = Claude invents an original concept
    # every time, plus sequels of winners ("bank", the old idea bank, now means the same);
    # "own" = the day's plan minus news/promo; "shared" = the day's plan as it is
    "topics": "invent",
    "sequel_every_days": 7,  # at most one sequel in this many days
    "sequel_min_x": 3.0,  # a winner has at least this many times the typical Reel's views
    "sequel_min_views": 500,  # ...and at least this many views
    # Reel length, Harish's switch on the dashboard (repo variable REEL_LENGTH); this is what it is until set
    "length": "long",
    # finished Reels kept ready for a slot whose own Reel can't be made (Harish, 2026-12-22; reserve.py)
    "reserve": 3,
    "reserve_budget_share": .9,  # no spare is started once this much of the week's Claude budget is used
    "lead_minutes": 180,  # Reel slot runs start this early so the Reel is ready at the planned time (90 until 2026-12-22)
}

def settings():
    import claude_budget
    s = {**DEFAULTS, **CFG.get("reels", {})}
    s["claude_weekly_budget_usd"] = claude_budget.weekly(s["claude_weekly_budget_usd"])  # the dashboard's slider
    return s


# Harish (2026-12-22): he picks the default length himself, 24 seconds or 15
LENGTHS = {"long": {"seconds": 24, "range": "22 to 25"}, "short": {"seconds": 15, "range": "13 to 16"}}
OWN_LENGTH = {"who-wins", "viral-trend"}  # genres whose brief sets its own length and its own ending


def can_make():
    """Will Claude get to direct a Reel now (its login is here, no usage limit, budget left)?"""
    import reels3d
    return bool(reels3d.claude_available()) and reels3d.pick_model() is not None


def length():
    """"long" or "short": the dashboard's switch, else config reels.length."""
    for v in (os.environ.get("REEL_LENGTH"), settings().get("length")):
        v = str(v or "").strip().lower()
        if v in LENGTHS:
            return v
    return "long"


def length_block(genre_id=None):
    if genre_id in OWN_LENGTH:
        return "LENGTH: as the genre brief says."
    k = length()
    n = LENGTHS[k]
    text = (f"LENGTH: {n['seconds']} seconds ({n['range']} s, voice and all). This wins over any other length you "
            "read, except a length the genre brief itself sets.")
    if k == "short":
        text += (" At 15 seconds there is room for one situation, one turn and one punchline: the hook, two or three "
                 "beats, the payoff. Choose a smaller story, never a longer one told faster; 3 places are enough.")
    return text


def ending_block(genre_id=None):
    """Harish (2026-12-22): Reels used to end on "Follow RXT", so people left before the end and nobody
    replayed or shared them."""
    if genre_id in OWN_LENGTH:
        return "ENDING: exactly as the genre brief says; \"Follow RXT\" goes in the caption only."
    return ("ENDING: the Reel ends ON ITS PUNCHLINE: the reveal, the comeback or the twist is the last thing said and "
            "the last thing on screen, held about 2 seconds, then it stops (the picture may flow back into the first "
            "frame). That line is meta.json \"cta\". After it comes nothing: no \"Follow RXT\", no \"comment below\", no "
            "lesson, no summary, on screen or spoken. The payoff has to be worth the wait: put it at the very end, not at 60%.\n"
            "WORTH SENDING: before writing, name one real person a viewer would send this to and why (\"the friend who never "
            "pays you back\", \"my sister, this is our dad\") and make the story land for those two. Save it in meta.json "
            "as \"send_to\".\n"
            "CAPTION: line 1 is a question people want to answer (about the people in the story, not about money tips). "
            f"Then one line that says who to send it to, in our own words. Then: \"{CFG.get('cta')}\". Then the hashtags.")

# ---------------------------------------------------------------- when to make a Reel

def reels_today(history, day):
    return sum(1 for h in history if h.get("local_day") == day and h.get("format") == "reel")


def choose_format(slot, history, day, posts):
    """("reel" | "carousel", reason) for this slot. FORMAT=reel/carousel forces one.
    A format picked for this slot in the day's plan (slots.day_plan, the dashboard's Schedule
    page) comes first. Otherwise ("auto") Reel slots post a Reel up to per_day; once both
    formats have enough measured posts in the slot, the better one wins (with the usual share
    of tests)."""
    import learning
    s = settings()
    forced = os.environ.get("FORMAT", "").strip().lower()
    if forced in ("reel", "carousel"):
        return forced, "chosen by hand"
    import slots
    picked = slots.slot_choice(slot, day).get("format", "auto") if slot else "auto"
    if picked == "carousel":
        return "carousel", f"the day's plan gives the {slot} slot a carousel"
    if picked == "reel":
        # chosen on the Schedule page: no Reels-per-day cap, but the Claude weekly budget still
        # applies (reels3d.pick_model), and without a Reel the slot posts a carousel
        if not s["enabled"]:
            return "carousel", "the day's plan asks for a Reel, but Reels are switched off in config.json"
        return "reel", f"the day's plan gives the {slot} slot a Reel"
    if not s["enabled"] or s["per_day"] <= 0:
        return "carousel", "Reels are switched off"
    if slot not in s["slots"]:
        return "carousel", f"the {slot or 'unscheduled'} slot is a carousel slot"
    if reels_today(history, day) >= s["per_day"]:
        return "carousel", f"already {s['per_day']} Reel(s) today"
    ls = learning.settings()
    pool = [p for p in posts if p.get("slot") == slot]
    rows = {r[0]: r for r in learning.ranking(pool, "format") if r[2] >= ls["min_per_option"]}
    if len(rows) == 2 and len(pool) >= ls["min_measured"]:
        best = max(rows.values(), key=lambda r: r[1])
        if random.random() >= ls["explore_rate"]:
            return best[0], f"best format in the {slot} slot ({best[1]:.2f}x typical over {best[2]} posts)"
        other = "carousel" if best[0] == "reel" else "reel"
        return other, f"testing (best in the {slot} slot is {best[0]})"
    return "reel", f"the {slot} slot is a Reel slot"


# ---------------------------------------------------------------- what a Reel is about

def invents(s=None):
    """True when Claude invents each Reel's concept itself (the default)."""
    return (s or settings()).get("topics") in ("invent", "bank")


def reel_views():
    import learning
    return learning.load_views()


def pick_sequel(history, views=None, now=None):
    """A Reel that clearly beat the others on views and has no sequel yet, at most once every
    sequel_every_days. Our own uploads count too. Returns its views record or None."""
    import datetime as dt
    s = settings()
    now = now or dt.datetime.now(dt.timezone.utc)
    since = (now - dt.timedelta(days=s["sequel_every_days"])).date().isoformat()
    if any(h.get("sequel_of") and (h.get("day") or "") >= since for h in history):
        return None
    views = reel_views() if views is None else views
    recs = sorted(views.values(), key=lambda r: r["posted_at"])[-20:]
    best = [(r, r.get("views_7d") or r.get("views_1d") or 0) for r in recs]
    counts = sorted(v for _, v in best if v)
    if len(counts) < 4:
        return None
    typical = counts[len(counts) // 2]
    done = {h.get("sequel_of") for h in history if h.get("sequel_of")}
    wins = [(r, v) for r, v in best if r["media_id"] not in done and v >= s["sequel_min_views"]
            and v >= s["sequel_min_x"] * max(typical, 1)]
    if not wins:
        return None
    r, v = max(wins, key=lambda x: x[1])
    return {**r, "views": v, "typical": typical}


def pick_remake(history, posts):
    """The best measured carousel not yet remade, if it beat a typical post clearly. Only
    timeless posts: news and trend posts go stale."""
    s = settings()
    remade = {h.get("remake_of") for h in history if h.get("remake_of")}
    cands = [p for p in posts if p.get("format", "carousel") == "carousel" and p["rel"] >= s["remake_min_rel"]
             and p.get("angle") in (None, "educational", "promotional") and p["media_id"] not in remade]
    if not cands or random.random() >= s["remake_share"]:
        return None
    return max(cands, key=lambda p: p["rel"])


# ---------------------------------------------------------------- script checks

def as_carousel(data):
    """The script in the shape the carousel reviewers (promo/trends checks) expect."""
    slides = []
    for s in data["scenes"]:
        shown = " | ".join(str(x) for x in [s.get("text"), s.get("title"), s.get("label"), s.get("sub"),
                                             *(s.get("items") or []), s.get("left"), s.get("right")] if x)
        slides.append({"title": shown, "body": s["say"]})
    return {"topic": data.get("topic"), "slides": slides, "caption": data.get("caption")}


# Reels may show growth at an assumed rate (Harish's call, 2026-11-30), as long as it is plainly
# an illustration. This is the exact allowance given to Claude and to the checker.
ILLUSTRATION_OK = ("- an illustration of growth at a clearly labelled ASSUMED yearly rate (e.g. 'at an assumed 12% a "
                   "year'), computed correctly, with an on-screen line that returns vary and aren't guaranteed. "
                   "It is NOT promising returns. Block it only if the rate is presented as certain or expected, "
                   "names a product, or the disclaimer is missing.\n")


def review_script(data, ask, allow_illustration=False, note=""):
    """A strict editor pass on every Reel. Only real problems (a broken Rule, a wrong or made-up
    fact) block it; style notes go back to the writer for the next draft but never cost the
    slot its Reel. Returns (ok, blocking problems, style notes)."""
    hook_words = len(data["scenes"][0].get("say", "").split())
    # Loosened for Reels (Harish, 2026-12-01): only clear, serious rule breaks block a Reel;
    # anything borderline or a matter of taste is a note. The checker often runs on a small
    # backup Gemini model that over-blocks, so it is told to block only when sure.
    prompt = f"""You are an editor for {CFG['brand']}'s Instagram Reels. They are fun, flashy,
story-led videos; that is on purpose.
Rules: {CFG.get('rules', '')}
Sort every problem you find into one of two lists.
"blocking" (the Reel must not be posted), ONLY for clear, serious breaks:
- naming or recommending a specific product, fund, stock, lender or app
- promising returns or saying a rate is certain or expected
- telling the viewer to put their own money into something specific ("you should buy X")
- fear-mongering (e.g. "you will go broke", "kills your savings")
- a statistic, study or "fact" about the real world that is made up, or a money concept or
  calculation that is plainly wrong
If you are not sure something is a clear break, put it in "notes", not "blocking".
"notes" (the Reel still goes out) for everything else.
These are all FINE and must never be blocking:
- made-up characters, stories, example amounts, example goals and the sums worked out from them
- comparing two people (e.g. one starts early, one starts late) and saying "Nx more" when the
  maths is right
- energetic, flashy or surprising hooks, countdowns, "guess the number", and endings that ask
  viewers to comment, pick a side, guess, save or follow
- a general action step or rule of thumb ("automate it on salary day", "keep an emergency fund")
- hook length: it is checked in code (this hook has {hook_words} spoken words, the limit is 8)
{ILLUSTRATION_OK if allow_illustration else ""}{note}Script: {json.dumps(data, ensure_ascii=False)}
Return ONLY JSON: {{"blocking": ["..."], "notes": ["..."]}}"""
    r = ask(prompt, lambda d: isinstance(d.get("blocking"), list))
    blocking = [str(x) for x in r.get("blocking", [])][:6]
    notes = [str(x) for x in r.get("notes", [])][:6]
    return not blocking, blocking, notes


# ---------------------------------------------------------------- build (called by main.generate)

def build(history, chosen, ask, outdir, remake=None):
    """Claude directs a brand-new 3D Reel (reels3d.py). Returns (script, render info, quality) or
    None, and then the slot posts a carousel instead. Gemini never makes Reels (Harish, 2026-11-30)."""
    import reels3d
    style = chosen.get("style")
    if style and style.get("engine") == "blender":  # a Blender visual style (styles.py, reels_blender.py)
        import reels_blender
        return reels_blender.build(history, chosen, ask, outdir, remake)
    return reels3d.build(history, chosen, ask, outdir, remake)


# ---------------------------------------------------------------- publishing

# Trial Reels (queue entries with "trial"): Instagram shows them to non-followers first.
# "auto" lets Instagram share it with followers if it does well (SS_PERFORMANCE); "manual" leaves
# that to us in the Instagram app (the API cannot graduate a trial Reel).
TRIAL_STRATEGY = {"auto": "SS_PERFORMANCE", "manual": "MANUAL"}


def rejected(msg):
    """True when Instagram refused the video file itself and says sending it again won't help
    (ProcessingFailedError, "retriable": false), as opposed to a network blip or a block."""
    m = (msg or "").lower().replace(" ", "")
    return "processingfailederror" in m or '"retriable":false' in m


# Instagram's Reel limits (Meta's IG User Media reference): 300 MB file, 25 Mbps video at its busiest.
FIT_BYTES = 280e6
# Video rates tried in turn on a Reel Instagram refuses. The second is only used if the first copy is
# refused too. The encoder may save up half a second of video at most (-bufsize below), so the busiest
# second stays under 25 Mbps: the old 20 Mbps cap with a 2-second buffer let bursts pass 30.
FIT_BPS = (16e6, 10e6)


def _have_ffmpeg():
    """ffmpeg, installed on the spot if this GitHub run hasn't got it. Publish runs and calendar
    retries don't install it up front: they only need it when Instagram refuses a Reel."""
    import shutil
    import subprocess
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return True
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return False
    print("Installing ffmpeg to make the Reel smaller", flush=True)
    try:
        subprocess.run(["sudo", "apt-get", "update", "-q"], capture_output=True, timeout=300)
        subprocess.run(["sudo", "apt-get", "install", "-y", "-q", "ffmpeg"], check=True, capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"Could not install ffmpeg: {type(e).__name__}", flush=True)
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def shrink(video, source=None, bps=FIT_BPS[0]):
    """Re-encode a refused Reel in place, only as small as it needs to be: still crf 18, with the
    video bitrate capped at `bps` and the file under ~280 MB. `source` is the full-quality original,
    so a second, smaller copy is never made from the first one. True if it worked."""
    import subprocess
    source = source or video
    if not _have_ffmpeg():
        print("Could not make a smaller copy of the Reel: ffmpeg is not here", flush=True)
        return False
    small = video.with_name("reel.small.mp4")
    try:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(source)], check=True, capture_output=True, text=True, timeout=60).stdout.strip())
        rate = int(max(2e6, min(bps, FIT_BYTES * 8 / max(dur, 1) - 256e3)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", str(rate), "-bufsize", str(rate // 2),
                        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
                        "-c:a", "copy", "-movflags", "+faststart", str(small)],
                       check=True, capture_output=True, timeout=900)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"Could not make a smaller copy of the Reel: {e}", flush=True)
        small.unlink(missing_ok=True)
        return False
    before, after = source.stat().st_size, small.stat().st_size
    small.replace(video)
    print(f"Made the Reel smaller: {before / 1e6:.0f} MB -> {after / 1e6:.0f} MB (video capped at {rate / 1e6:.1f} Mbps)", flush=True)
    return True


def publish(post, graph, token, uid):
    """Resumable upload of the local MP4 to Instagram as a Reel. Returns the media id.
    Reels go up at full quality (Harish, 2026-12-20). Only when Instagram refuses the file and says a
    resend won't help is a smaller copy made and sent in the same run, and then a smaller one still."""
    import shutil
    import tempfile
    video = ROOT / "posts" / post["folder"] / "reel.mp4"
    if not video.exists():
        raise SystemExit(f"{video} is missing (the MP4 is kept as a workflow artifact, not in git)")
    with tempfile.TemporaryDirectory() as tmp:
        cid = _with_trend_sound(post, graph, token, uid, video, tmp)
        if cid:
            return _go_live(cid, graph, token, uid)
        original = None
        for bps in (*FIT_BPS, None):
            try:
                return _publish_once(post, graph, token, uid, video)
            except SystemExit as e:
                if bps is None or not rejected(str(e.code)):
                    raise
                print(f"Instagram refused the video file ({video.stat().st_size / 1e6:.0f} MB): {e.code}", flush=True)
                if original is None:
                    original = pathlib.Path(tmp) / "original.mp4"
                    shutil.copyfile(video, original)
                if not shrink(video, original, bps):
                    raise
                print("Sending the smaller Reel", flush=True)


def _with_trend_sound(post, graph, token, uid, video, tmp):
    """The container of a Viral Trend Reel with the trend's own recording on it (trend_sound.py), ready to
    go live, or None: then the Reel is posted as it was rendered. Nothing is public yet at this point."""
    import trend_sound
    got = trend_sound.attach(post, graph, token, uid, video, tmp)
    if not got:
        return None
    try:
        cid = _container(post, graph, token, uid, *got)
    except (SystemExit, requests.RequestException) as e:
        why = str(e.code) if isinstance(e, SystemExit) else type(e).__name__  # a request error's text holds the token
        print(f"::warning::Instagram did not take the trend's sound, posting with our own music: {why[:300]}")
        trend_sound.note(False, why)
        return None
    trend_sound.note(True)
    post["trend_sound"]["on_instagram"] = True
    print(f"Trend sound: {post['trend_sound']['title']!r} from Instagram's library", flush=True)
    return cid


def _publish_once(post, graph, token, uid, video):
    return _go_live(_container(post, graph, token, uid, video), graph, token, uid)


def _container(post, graph, token, uid, video, extra=None):
    """Uploads the video and waits until Instagram has processed it. Returns the container's id."""
    fields = {"media_type": "REELS", "upload_type": "resumable", "caption": post["caption"],
              "share_to_feed": "true", "thumb_offset": str(post.get("cover_ms", 1000)), "access_token": token, **(extra or {})}
    trial = TRIAL_STRATEGY.get(post.get("trial"))
    if trial:  # shown to non-followers first; Meta's trial example sends no share_to_feed
        fields.pop("share_to_feed")
        fields["trial_params"] = json.dumps({"graduation_strategy": trial})
        print(f"Posting as a trial Reel (graduation: {trial})", flush=True)
    import ai_label
    post.pop("ai_label", None)
    if ai_label.wanted(post):
        fields[ai_label.FIELD] = "true"
    r = requests.post(f"{graph}/{uid}/media", data=fields, timeout=60)
    if not r.ok and fields.get(ai_label.FIELD) and ai_label.refused(r.text):
        print(f"::warning::Instagram did not take the AI label, posting without it: {r.text[:300]}")
        fields.pop(ai_label.FIELD)
        r = requests.post(f"{graph}/{uid}/media", data=fields, timeout=60)
    if r.ok and fields.get(ai_label.FIELD):
        post["ai_label"] = True  # logged with the post
        print("AI label: on", flush=True)
    if not r.ok:
        # never quietly post a trial to followers instead: it fails here and the alert says why
        raise SystemExit(f"Instagram error{' creating the trial Reel' if trial else ''}: {r.text}")
    cid = r.json()["id"]
    version = graph.rstrip("/").rsplit("/", 1)[-1]
    up = requests.post(f"https://rupload.facebook.com/ig-api-upload/{version}/{cid}",
                       headers={"Authorization": f"OAuth {token}", "offset": "0",
                                "file_size": str(video.stat().st_size)},
                       data=video.read_bytes(), timeout=600)
    if not up.ok:
        raise SystemExit(f"Instagram upload error: {up.text}")
    for _ in range(60):  # video processing usually takes 30 s to 2 min
        st = requests.get(f"{graph}/{cid}", params={"fields": "status_code,status", "access_token": token},
                          timeout=30).json()
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise SystemExit(f"Instagram could not process the Reel: {st.get('status')}")
        time.sleep(10)
    else:
        raise SystemExit("Instagram is still processing the Reel after 10 minutes")
    return cid


def _go_live(cid, graph, token, uid):
    r = requests.post(f"{graph}/{uid}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=60)
    if not r.ok:
        raise SystemExit(f"Instagram error: {r.text}")
    return r.json().get("id")


def caption(data, info, footer=True):
    import reels3d
    text = reels3d.trim_hashtags(data["caption"].strip())
    if CFG.get("cta") and not re.search(r"(?i)\bfollow\s+@?rxt", text):
        # the video ends on its punchline (Harish, 2026-12-22), so the follow line is always here,
        # above the hashtags when they stand on lines of their own at the end
        lines = text.split("\n")
        at = len(lines)
        while at and (not lines[at - 1].strip() or re.fullmatch(r"(#\w+\s*)+", lines[at - 1].strip())):
            at -= 1
        text = "\n".join([*lines[:at], CFG["cta"], *(["", *[x for x in lines[at:] if x.strip()]] if at < len(lines) else [])]).strip()
    srcs = sorted({b["source"] for b in info.get("broll", [])})
    if srcs:
        text += "\n\nStock footage: " + " and ".join(srcs)
    return (text + "\n\n" + (CFG.get("caption_footer", "") if footer else "")).strip()
