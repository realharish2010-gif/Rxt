"""Content calendar: up to three posts a day, each in its own time slot (morning, midday,
evening, India time), at a posting time the learning loop picks for reach.

    python main.py due   -> decides whether a slot is due right now (run every 30 minutes by
                            .github/workflows/calendar.yml) and prints today's schedule

How a day works:
  - each slot has a window (e.g. evening 18:30 to 22:30 IST) and a few candidate posting times
    inside it (config.json "schedule"). Every day each slot gets one of its candidate times:
    the best-performing one once there is enough 3-day data, otherwise the least-tried one,
    so every time gets a fair test. The pick is seeded by date + slot, so every run that day
    agrees on it without having to save anything.
  - a slot is due from its planned time until its window closes. GitHub's scheduled runs are
    often late and sometimes skipped, so the workflow runs every 30 minutes inside the
    windows; a late run still posts, a window that passes without a run is skipped (an
    evening post never goes out at midnight).
  - each slot posts at most once a day, there are at most `max_per_day` posts a day, and posts
    are at least `min_gap_minutes` apart, even after a late run.
  - which of the 4 content types goes into the slot is decided in learning.plan (per-slot
    results first, then overall results, then the starting shares), with daily caps so a day
    never turns into three promotional posts.

Slot plan (queue/days.json, set on the dashboard's Schedule page; Harish, 2026-12-01): which
slots run, and for each one the format (Reel or carousel) and the content type. A choice carries
on to every day after it until it is changed again: the file keeps each change under the day it
starts, so past days keep the plan they had (the weekly recap and alerts stay right):
    {"from": {"2026-12-01": {"morning": {"format": "reel", "type": "auto"},
                             "evening": {"format": "carousel", "type": "promotional"}}}}
A slot may also name a Reel "genre" (genres.py; Harish, 2026-12-06): the genre a Reel made in that
slot follows ("auto" or missing = take turns), and a Reel visual "style" (styles.py; Harish,
2026-12-07; "auto" or missing = the default style). A plan lists only the slots that run; a slot left
out is off ({} = no posts). "auto" lets the
bot decide as before. With no file, or before the first change, every slot runs and the bot
decides everything.
"""
import collections
import datetime as dt
import json
import os
import pathlib
import random

import learning

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
PUBLISHED = ROOT / "posts" / "published.json"
DAYS = ROOT / "queue" / "days.json"  # day plans, written by people/the dashboard, never by the bot
FORMATS = ("auto", "reel", "carousel")
TYPES = ("auto", *learning.ANGLES)
LATEST = ROOT / "posts" / "latest.json"

DEFAULTS = {
    "utc_offset": "+05:30",  # India Standard Time
    "max_per_day": 3,  # hard cap on posts per local day (Instagram allows far more via the API)
    "min_gap_minutes": 150,  # never two posts closer than this, even when a run was late
    "max_same_type_per_day": 2,  # no content type in more than 2 of a day's slots
    "max_promotional_per_day": 1,  # at most one promotional post a day
    # windows and candidate posting times (24h, local). The first time listed is tried first.
    # Starting points are the usual Instagram peaks in India: commute / breakfast scroll,
    # lunch break, and the evening peak (the strongest). The learning loop then tests the
    # other times and keeps whichever reaches the most people.
    "slots": {
        "morning": {"window": ["07:00", "10:30"], "times": ["08:30", "07:30", "09:30"]},
        "midday": {"window": ["12:00", "15:00"], "times": ["13:00", "12:30", "14:00"]},
        "evening": {"window": ["18:30", "22:30"], "times": ["20:00", "19:00", "21:00"]},
    },
}


def settings():
    return {**DEFAULTS, **CFG.get("schedule", {})}


def tz():
    off = settings()["utc_offset"]
    sign = -1 if off.startswith("-") else 1
    h, m = off.lstrip("+-").split(":")
    return dt.timezone(sign * dt.timedelta(hours=int(h), minutes=int(m)))


def local_now():
    override = os.environ.get("NOW")  # for testing: NOW=2026-11-26T20:05 (local time)
    if override:
        return dt.datetime.fromisoformat(override).replace(tzinfo=tz())
    return dt.datetime.now(tz())


def local_day():
    return local_now().date().isoformat()


def hm(s):
    h, m = s.split(":")
    return dt.time(int(h), int(m))


def at(day, s):
    return dt.datetime.combine(dt.date.fromisoformat(day), hm(s), tz())


def slot_names():
    """Slots in the order they happen in the day."""
    slots = settings()["slots"]
    return sorted(slots, key=lambda n: hm(slots[n]["window"][0]))


# ---------------------------------------------------------------- day plans

def day_plans():
    try:
        data = json.loads(DAYS.read_text()) if DAYS.exists() else {}
    except ValueError:
        print("::warning::queue/days.json is not valid JSON, so every slot runs and the bot decides")
        data = {}
    return data if isinstance(data, dict) else {}


def _clean(day_value):
    """{slot: {"format", "type"}} for the known slots listed, in time order."""
    if not isinstance(day_value, dict):
        return None
    out = {}
    for name in slot_names():
        v = day_value.get(name)
        if v is None or v is False:
            continue
        v = v if isinstance(v, dict) else {}
        if v.get("on") is False:
            continue
        fmt = v.get("format") if v.get("format") in FORMATS else "auto"
        typ = learning.OLD_ANGLES.get(v.get("type"), v.get("type"))
        out[name] = {"format": fmt, "type": typ if typ in TYPES else "auto"}
        genre = str(v.get("genre") or "auto").strip().lower()  # Reel genre (genres.py): "auto" or a genre id
        if genre != "auto":
            out[name]["genre"] = genre
        style = str(v.get("style") or "auto").strip().lower()  # Reel visual style (styles.py): "auto" or a style id
        if style != "auto":
            out[name]["style"] = style
    return out


def day_plan(day):
    """({slot: {"format", "type"}} for the slots that run on this local day, where it came from):
    the latest change that started on or before that day."""
    changes = day_plans().get("from") or {}
    starts = sorted(d for d in changes if isinstance(d, str) and d <= day)
    for start in reversed(starts):
        plan = _clean(changes[start])
        if plan is not None:
            return plan, f"the slot plan set from {start}"
    return {n: {"format": "auto", "type": "auto"} for n in slot_names()}, "the default plan"


def planned_genres(day=None):
    """Genres that the slot plan names for a slot, on this local day or in a change that starts later."""
    day = day or local_day()
    changes = day_plans().get("from") or {}
    plans = [day_plan(day)[0]] + [_clean(v) or {} for d, v in changes.items() if isinstance(d, str) and d > day]
    return {c["genre"] for p in plans for c in p.values() if c.get("genre")}


def day_slots(day):
    """The slots that run on this local day, in time order."""
    return list(day_plan(day)[0])


def slot_choice(slot, day):
    """{"format", "type"} chosen for this slot on this day ("auto" = the bot decides); {} when
    the slot is off that day or is not a calendar slot (an extra post)."""
    return day_plan(day)[0].get(slot) or {}


def slot_of(when):
    """Which slot a moment (any timezone) falls in, or None."""
    t = when.astimezone(tz()).time()
    for name in slot_names():
        start, end = settings()["slots"][name]["window"]
        if hm(start) <= t < hm(end):
            return name
    return None


# ---------------------------------------------------------------- what has been posted

def published_log():
    return json.loads(PUBLISHED.read_text()) if PUBLISHED.exists() else []


def where(entry):
    """(local day, slot) of a published.json entry; older entries without them are worked out
    from their publish time."""
    when = dt.datetime.fromisoformat(entry["at"]) if entry.get("at") else None
    day = entry.get("local_day") or (when.astimezone(tz()).date().isoformat() if when else entry.get("day"))
    slot = entry.get("slot") or (slot_of(when) if when else None)
    return day, slot


def posted_on(day):
    return [p for p in published_log() if where(p)[0] == day]


def own_day(post, today=None):
    """The local day a post counts for: the day its slot belongs to when it goes out just after
    midnight or the next morning, otherwise today. So a late evening post fills yesterday's evening
    slot and never uses up today's. (Older drafts and posts without a slot count for today.)"""
    today = today or local_day()
    yesterday = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
    return yesterday if post.get("slot") and post.get("local_day") == yesterday else today


def last_post_at():
    """When anything last went out, whichever day it counts for."""
    return max((dt.datetime.fromisoformat(p["at"]) for p in published_log() if p.get("at")), default=None)


def latest():
    return json.loads(LATEST.read_text()) if LATEST.exists() else {}


def types_today(history, day):
    """Content types (angles) already planned for today's earlier slots."""
    return [learning.OLD_ANGLES.get(h.get("angle"), h.get("angle"))
            for h in history if h.get("local_day") == day and h.get("angle")]


# ---------------------------------------------------------------- planning times

def reel_slot(slot, day):
    """Does this slot post a Reel today? (its format is set to Reel, or it is a Reel slot on "auto")"""
    pick = slot_choice(slot, day).get("format", "auto")
    if pick != "auto":
        return pick == "reel"
    r = CFG.get("reels") or {}
    return bool(r.get("enabled", True)) and slot in (r.get("slots") or [])


def reel_results(slot):
    """This slot's Reels from the intelligence layer (intel/), shaped for learning.ranking:
    each with post_time and rel (= views vs our typical Reel)."""
    try:
        from intel import analyze, store
        rows = store.load(analyze.FILE).get("posts", [])
    except Exception as e:
        print("Reel results unavailable:", e)
        return []
    return [{"post_time": p.get("post_time"), "rel": p["score"], "slot": p.get("slot"),
             "metrics": {"reach": (p.get("latest") or {}).get("reach") or 0}} for p in rows
            if p.get("kind") == "reel" and p.get("source") == "bot" and p.get("slot") == slot
            and p.get("post_time") and p.get("score") is not None]


def plan_time(slot, day):
    """(time, reason) for this slot today. Exploits the best measured time in the slot,
    otherwise tests the least-tried one. Seeded so every run that day agrees."""
    cands = settings()["slots"][slot]["times"]
    ls = learning.settings()
    rng = random.Random(f"{day}:{slot}")
    if reel_slot(slot, day):  # Reel slots learn their time from Reels only, measured by intel/
        posts = reel_results(slot)
    else:
        posts = [p for p in learning.scored(learning.measured_posts()) if p.get("slot") == slot]
    ranked = [r for r in learning.ranking(posts, "post_time") if r[2] >= ls["min_per_option"] and r[0] in cands]
    if len(posts) >= ls["min_measured"] and ranked and ranked[0][1] >= 1.0 and rng.random() >= ls["explore_rate"]:
        return ranked[0][0], f"best {slot} time so far ({ranked[0][1]:.2f}x typical over {ranked[0][2]} posts)"
    # least tried, counting posts made before today so the pick holds all day
    counts = collections.Counter(p.get("post_time") for p in published_log()
                                 if where(p)[1] == slot and where(p)[0] < day)
    fewest = min(counts[c] for c in cands)
    pick = next(c for c in cands if counts[c] == fewest)
    return pick, f"testing {slot} times (least tried; {counts[pick]} posts so far at {pick})"


def today_schedule(day=None):
    day = day or local_day()
    done = {where(p)[1]: p for p in posted_on(day)}
    plan, _ = day_plan(day)
    rows = []
    for name in slot_names():
        if name not in plan:
            if name in done:  # a slot switched off after it posted still shows its post
                rows.append({"slot": name, "time": done[name].get("post_time") or "", "window_end": "",
                             "why": "off in today's plan", "posted": done[name], "off": True})
            continue
        t, why = plan_time(name, day)
        end = settings()["slots"][name]["window"][1]
        rows.append({"slot": name, "time": t, "window_end": end, "why": why, "posted": done.get(name),
                     **plan[name]})
    return rows


# ---------------------------------------------------------------- is a post due?

def due(now=None, wanted=None, manual=False, force=False, auto_publish=True):
    """(slot, post_time, reason). slot is None when nothing should run."""
    now = now or local_now()
    day = now.date().isoformat()
    s = settings()
    today = posted_on(day)
    done = {where(p)[1] for p in today}
    last = latest()
    waiting = (not auto_publish and last.get("local_day") == day and not last.get("posted")
               and last.get("slot"))  # made, waiting for a manual publish
    blocked = (last.get("slot") if last.get("local_day") == day and not last.get("posted")
               and last.get("blocked") else None)  # Instagram blocked it: don't retry this slot today
    rows = today_schedule(day)

    if wanted and wanted not in ("", "next"):
        if wanted not in s["slots"]:
            return None, None, f"unknown slot {wanted!r}; choose from {', '.join(slot_names())}"
        if wanted in done and not force:
            return None, None, f"the {wanted} slot already posted today (tick 'force' to post again)"
        row = next((r for r in rows if r["slot"] == wanted and not r.get("off")), None)
        if not row:
            if not force:
                return None, None, (f"the {wanted} slot is off in today's plan (Schedule page); "
                                    "tick 'force' to post in it anyway")
            return wanted, plan_time(wanted, day)[0], f"manual run with force for the {wanted} slot (off in today's plan)"
        t = row["time"]
        return wanted, t, f"manual run for the {wanted} slot"

    if len(today) >= s["max_per_day"] and not force:
        return None, None, f"already {len(today)} posts today (max {s['max_per_day']})"
    last_at = last_post_at()
    gap = dt.timedelta(minutes=s["min_gap_minutes"])
    waiting_gap = (f"last post was {int((now - last_at).total_seconds() // 60)} min ago; "
                   f"waiting for the {s['min_gap_minutes']} min gap") if last_at and not force and now - last_at < gap else ""
    if waiting_gap and manual:  # a person's run posts as soon as it is made
        return None, None, waiting_gap

    rows = [r for r in rows if not r.get("off")]
    for r in rows:
        if r["slot"] in done or r["slot"] == waiting:
            continue
        start, end = at(day, r["time"]), at(day, r["window_end"])
        lead = lead_minutes(r["slot"], day)
        if lead:  # slow posts (Claude-made Reels) start early and wait for their time before posting
            # (before the slot's window opens too: only the post itself has to fall inside it)
            start -= dt.timedelta(minutes=lead)
        if start <= now < end and r["slot"] == blocked:
            return None, None, (f"Instagram blocked the {blocked} post at "
                                f"{dt.datetime.fromisoformat(last['blocked']['at']).astimezone(tz()):%H:%M}, "
                                "so this slot is not retried today (the next slot tries again)")
        if start <= now < end:
            # an early start posts at the planned time, so that is what the gap is counted to
            if waiting_gap and max(now, at(day, r["time"])) - last_at < gap:
                return None, None, waiting_gap
            late = int((now - at(day, r["time"])).total_seconds() // 60)
            return r["slot"], r["time"], (f"{r['slot']} slot planned for {r['time']} ({r['why']})"
                                          + (f", running {late} min after" if late >= 5 else "")
                                          + (f", starting {-late} min early so the Reel is ready" if late < 0 else ""))
    if waiting_gap:
        return None, None, waiting_gap
    if manual:  # a person pressed Run: post the next open slot early
        for r in rows:
            if r["slot"] not in done and r["slot"] not in (waiting, blocked) and now < at(day, r["window_end"]):
                return r["slot"], r["time"], f"manual run: posting the {r['slot']} slot early"
        if force:
            return "extra", now.strftime("%H:%M"), "manual run with force: an extra post"
        return None, None, "every slot today is done or closed (tick 'force' to post anyway)"
    return None, None, "no slot is due right now"


def lead_minutes(slot, day=None):
    """How early a slot's run starts: Reel slots made by Claude take hours to direct and render,
    so they start reels.lead_minutes before the planned time (often before the slot's window
    opens) and `main.py wait` holds the post until the planned time. A Reel slot is one the
    day's plan gives a Reel, or an "auto" slot listed in config reels.slots. A slot with one of
    our own uploads queued has nothing to make, so it starts on time."""
    try:
        import reels
        r = reels.settings()
        fmt = slot_choice(slot, day or local_day()).get("format", "auto")
        reel_slot = fmt == "reel" or (fmt == "auto" and slot in (r.get("slots") or []))
        if r.get("enabled") and r.get("style") == "claude3d" and reel_slot:
            import claude_limit
            if claude_limit.blocked_until():  # no Reel can be made, so no early start (fix 2, 2026-12-19)
                return 0
            import queued
            if queued.due(slot, day or local_day(), 0, 1):
                return 0
            return int(r.get("lead_minutes", 0))
    except Exception:
        pass
    return 0


def timed_run():
    """True for a run started by the clock: GitHub's own schedule, or the Cloudflare timer
    (timer/), which starts the calendar through workflow_dispatch with timer=true because
    GitHub often runs scheduled workflows late or skips them."""
    timer = os.environ.get("TIMER", "").strip().lower() in ("1", "true", "yes")
    return os.environ.get("GITHUB_EVENT_NAME", "") == "schedule" or timer


def cli():
    event = os.environ.get("GITHUB_EVENT_NAME", "")
    force = os.environ.get("FORCE_PUBLISH", "").strip().lower() in ("1", "true", "yes")
    auto = os.environ.get("AUTO_PUBLISH", "true").strip().lower() == "true"
    slot, t, reason = due(wanted=os.environ.get("SLOT_INPUT", "").strip(), force=force,
                          manual=event == "workflow_dispatch" and not timed_run(), auto_publish=auto)
    now = local_now()
    day = now.date().isoformat()
    lines = [f"Now: {now:%Y-%m-%d %H:%M} (UTC{settings()['utc_offset']})",
             f"Slots today, from {day_plan(day)[1]}: {', '.join(day_slots(day)) or 'none'}", "",
             "| Slot | Planned time | Format | Type | Why | Status |", "|---|---|---|---|---|---|"]
    for r in today_schedule(day):
        p = r["posted"]
        status = f"posted at {dt.datetime.fromisoformat(p['at']).astimezone(tz()):%H:%M}" if p and p.get("at") \
            else "posted" if p else f"open until {r['window_end']}"
        lines.append(f"| {r['slot']} | {r['time']} | {r.get('format', '-')} | {r.get('type', '-')} | {r['why']} | {status} |")
    lines += ["", ("Running: " if slot else "Nothing to do: ") + reason]
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("## Content calendar\n\n" + "\n".join(lines) + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"slot={slot or ''}\ntime={t or ''}\n")
