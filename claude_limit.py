"""Claude's usage limit (Harish, 2026-12-19, fix 2 of the pipeline check-up).

When the Claude subscription's weekly (or session) limit is used up, Claude Code answers in about
a second with "You've hit your weekly limit · resets 5am (UTC)" and costs $0, so the dollar
budget in config.json can't see it. From 16 to 19 Dec every Reel slot still started 90 minutes
early, installed Blender, asked Claude twice, made a carousel and then sat idle until the planned
time. Now the first answer like that saves the reset time here, and until then:
- Reel slots don't start early (slots.lead_minutes) and the bot's own Reels go straight to a
  carousel, with no Blender install and no Claude call (reels3d.pick_model);
- a Reel picked by hand still tries once, but no second model try (reels3d.build);
- the intelligence layer goes straight to Gemini (intel/ai.py).

Only the standard library is used, so the intelligence job can read it without the Reel stack.
If the reset time can't be read, Claude is treated as blocked for FALLBACK_HOURS, so a wrong
guess costs at most a slot or two of Reels.
"""
import datetime as dt
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
FILE = ROOT / "analytics" / "intel" / "claude_limit.json"
FALLBACK_HOURS = 6
MONTHS = {m: i for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}

OLD_ZONES = {"Asia/Calcutta": "Asia/Kolkata"}  # GitHub's machines only know the new name

HIT = re.compile(r"(hit|reached) your (\w+[- ]?\w*) limit|usage limit reached", re.I)
RESET = re.compile(r"resets\s+(?:(?P<mon>[A-Za-z]{3})[a-z]*\.?\s+(?P<day>\d{1,2}),?\s+(?:at\s+)?)?"
                   r"(?P<h>\d{1,2})(?::(?P<m>\d{2}))?\s*(?P<ap>am|pm)?\s*(?:\((?P<tz>[^)]+)\))?", re.I)


def _now():
    return dt.datetime.now(dt.timezone.utc)


def is_limit(text):
    """True when Claude Code's answer says the subscription's usage limit is used up."""
    return bool(HIT.search(str(text or "")))


def reset_time(text, now=None):
    """The UTC time the limit resets, read from Claude Code's message, or None if it can't be read."""
    now = now or _now()
    m = RESET.search(str(text or ""))
    if not m:
        return None
    h, mins, ap = int(m["h"]), int(m["m"] or 0), (m["ap"] or "").lower()
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if h > 23 or mins > 59:
        return None
    zone = dt.timezone.utc
    name = (m["tz"] or "UTC").strip()
    if name.upper() not in ("UTC", "GMT"):
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo(OLD_ZONES.get(name, name))
        except Exception:
            return None
    local_now = now.astimezone(zone)
    try:
        if m["mon"]:
            mon = MONTHS.get(m["mon"][:3].lower())
            if not mon:
                return None
            at = local_now.replace(month=mon, day=int(m["day"]), hour=h, minute=mins, second=0, microsecond=0)
            if at < local_now - dt.timedelta(days=180):  # "resets Jan 2" read in December
                at = at.replace(year=at.year + 1)
        else:
            at = local_now.replace(hour=h, minute=mins, second=0, microsecond=0)
            if at <= local_now:
                at += dt.timedelta(days=1)
    except ValueError:
        return None
    return at.astimezone(dt.timezone.utc)


def note(text, now=None):
    """If `text` is Claude's limit message, save when it resets and return that time; else None."""
    if not is_limit(text):
        return None
    now = now or _now()
    at = reset_time(text, now) or now + dt.timedelta(hours=FALLBACK_HOURS)
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text(json.dumps({"blocked_until": at.isoformat(timespec="seconds"),
                                    "noted_at": now.isoformat(timespec="seconds"),
                                    "message": str(text)[:200]}, indent=1) + "\n")
    except OSError as e:
        print(f"Could not save Claude's limit time: {e}")
    print(f"::notice::Claude's usage limit is used up until {at:%Y-%m-%d %H:%M} UTC; "
          "Reels wait and research uses Gemini until then")
    return at


def blocked_until(now=None):
    """The UTC time Claude's limit resets, if that is still in the future, else None."""
    try:
        at = dt.datetime.fromisoformat(json.loads(FILE.read_text())["blocked_until"])
    except Exception:
        return None
    if at.tzinfo is None:
        at = at.replace(tzinfo=dt.timezone.utc)
    return at if at > (now or _now()) else None
