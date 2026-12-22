"""Collects Instagram numbers at fixed ages (checkpoints) for every post, plus one daily reading of
the account, within a strict call budget (Instagram already rate-limits this account).

snapshots.json: {"posts": {media_id: {"checkpoints": {"1h": {...}, "1d": {...}, ...}}}}
Each checkpoint holds the true age it was read at, every metric's value, and a status per metric:
  measured     Instagram returned a number
  pending      Instagram returned nothing yet (its data can lag up to 48 hours); asked again next run
  unavailable  Instagram does not offer this metric for this kind of post (or refused it)
A checkpoint is written once and never overwritten, so a rerun can never duplicate or shift data.
A checkpoint missed by too long is recorded as "missed" rather than filled with a misleading late number.

account.json: {"days": {"YYYY-MM-DD": {...}}}: followers, reach and views split by followers and
non-followers, profile link taps, interactions. Follows/unfollows need 100+ followers (Meta's rule).
"""
import datetime as dt
import os

import requests

import learning  # Graph API helpers and error handling, shared with the older loop

from . import content, store

FILE = "snapshots.json"
ACCOUNT = "account.json"
CAPS = "capabilities.json"
# name, target age (hours), latest age at which a reading still counts as this checkpoint
CHECKPOINTS = [("1h", 1, 8), ("1d", 24, 48), ("3d", 72, 120), ("7d", 168, 288), ("28d", 672, 960)]
CORE = {  # proven to work on this account (learning.py has read them since November)
    "reel": ["views", "reach", "likes", "comments", "saved", "shares", "ig_reels_avg_watch_time"],
    "feed": ["reach", "likes", "comments", "saved", "shares"],
}
OPTIONAL = {  # in Meta's docs, some marked "in development": asked once, then only re-checked weekly if refused
    "reel": ["total_interactions", "ig_reels_video_view_total_time", "reposts", "reels_skip_rate"],
    "feed": ["views", "total_interactions", "profile_visits", "profile_activity", "follows", "reposts"],
}
BLOCKED = ("api access blocked", "action is blocked", "5258005", "2207051", "request limit reached", "(#4)", "(#17)", "(#32)")


class Budget:
    def __init__(self, n):
        self.left = n
        self.used = 0

    def take(self):
        if self.left <= 0:
            raise OutOfCalls()
        self.left -= 1
        self.used += 1


class OutOfCalls(Exception):
    pass


def kind(media):
    return "reel" if media.get("media_type") == "VIDEO" or media.get("media_product_type") == "REELS" else "feed"


def read_rows(rows):
    out = {}
    for row in rows or []:
        if "values" in row:
            v = (row.get("values") or [{}])[0].get("value")
        else:
            v = (row.get("total_value") or {}).get("value")
        if isinstance(v, dict):  # profile_activity comes as a breakdown; keep the total
            v = sum(x for x in v.values() if isinstance(x, (int, float)))
        if v is not None:
            out[row["name"]] = v
    return out


def fetch(media_id, k, caps, budget):
    """All metrics for one post, one call in the normal case. Optional metrics Instagram refused are
    left out for a week, then tried once on their own to see if Meta has started offering them."""
    s = store.settings()
    known = caps.setdefault(k, {})
    probe_after = store.now() - dt.timedelta(days=s["probe_every_days"])
    use = [m for m in OPTIONAL[k] if known.get(m, {}).get("ok") is not False]
    retry = [m for m in OPTIONAL[k] if known.get(m, {}).get("ok") is False
             and dt.datetime.fromisoformat(known[m]["checked"]) < probe_after]
    metrics, status = {}, {}
    try:
        budget.take()
        metrics = read_rows(learning.graph_get(f"{media_id}/insights", metric=",".join(CORE[k] + use))["data"])
        for m in use:
            known[m] = {"ok": True, "checked": store.iso()}
    except learning.GraphError as e:
        if e.permission or any(b in str(e).lower() for b in BLOCKED):
            raise
        # one of the optional metrics is not offered: core alone, then each optional one on its own
        budget.take()
        metrics = read_rows(learning.graph_get(f"{media_id}/insights", metric=",".join(CORE[k]))["data"])
        retry = use + retry
    for m in retry:
        try:
            budget.take()
            metrics.update(read_rows(learning.graph_get(f"{media_id}/insights", metric=m)["data"]))
            known[m] = {"ok": True, "checked": store.iso()}
        except learning.GraphError as e:
            if e.permission or any(b in str(e).lower() for b in BLOCKED):
                raise
            known[m] = {"ok": False, "checked": store.iso(), "said": str(e)[:200]}
    for m in CORE[k] + OPTIONAL[k]:
        if m in metrics:
            status[m] = "measured"
        elif known.get(m, {}).get("ok") is False:
            status[m] = "unavailable"
        else:
            status[m] = "pending"
    return metrics, status


def due_checkpoint(rec, age_h):
    """The checkpoint this post needs now, if any, and older ones that were missed for good."""
    cps = rec.setdefault("checkpoints", {})
    missed, due = [], None
    for name, target, latest in CHECKPOINTS:
        if name in cps and cps[name].get("status") != "pending":
            continue
        if name in cps and age_h > latest:  # Instagram never filled the gap: keep what it gave
            cps[name]["status"] = "done"
            continue
        if age_h < target:
            break
        if age_h > latest:
            if name not in cps:
                missed.append(name)
            continue
        due = name
    return due, missed


def collect_posts(db, snaps, caps, budget):
    uid = os.environ["IG_USER_ID"]
    budget.take()
    media = learning.graph_get(f"{uid}/media", fields="id,caption,media_type,media_product_type,timestamp,permalink",
                               limit=50)["data"]
    posts = snaps.setdefault("posts", {})
    oldest = CHECKPOINTS[-1][2]
    done = 0
    for m in media:
        posted = learning.parse_time(m["timestamp"])
        age_h = (store.now() - posted).total_seconds() / 3600
        content.attach_caption(db, m["id"], m.get("caption"), m.get("permalink"), posted.isoformat(), m.get("media_type"))
        if age_h > oldest:
            continue
        rec = posts.setdefault(m["id"], {"posted_at": posted.isoformat(), "kind": kind(m)})
        name, missed = due_checkpoint(rec, age_h)
        for x in missed:
            rec["checkpoints"][x] = {"status": "missed", "note": "no reading was taken in time"}
        if not name:
            continue
        metrics, status = fetch(m["id"], rec["kind"], caps, budget)
        pending = [k for k, v in status.items() if v == "pending" and k in CORE[rec["kind"]]]
        rec["checkpoints"][name] = {
            "at": store.iso(), "age_h": round(age_h, 1), "metrics": metrics, "metric_status": status,
            # a core number Instagram has not filled in yet (data lag): read this checkpoint again next run
            "status": "pending" if pending and age_h < dict((c[0], c[2]) for c in CHECKPOINTS)[name] - 4 else "done",
        }
        done += 1
        print(f"{m['id']} at {age_h:.1f} h ({name}): {metrics}")
    return done


def collect_account(acct, budget):
    """Yesterday's account numbers (India time), once a day."""
    import slots
    day = (store.now().astimezone(slots.tz()) - dt.timedelta(days=1)).date()
    key = day.isoformat()
    days = acct.setdefault("days", {})
    if key in days and days[key].get("complete"):
        return False
    uid = os.environ["IG_USER_ID"]
    start = dt.datetime.combine(day, dt.time(), slots.tz())
    span = {"since": int(start.timestamp()), "until": int((start + dt.timedelta(days=1)).timestamp())}
    rec = days.setdefault(key, {})
    status = rec.setdefault("status", {})

    def ask(label, **params):
        try:
            budget.take()
            return learning.graph_get(f"{uid}/insights", period="day", metric_type="total_value", **span, **params)["data"]
        except learning.GraphError as e:
            if e.permission or any(b in str(e).lower() for b in BLOCKED):
                raise
            status[label] = "unavailable: " + str(e)[:160]
            return None

    budget.take()
    user = learning.graph_get(uid, fields="followers_count,media_count")
    rec["followers"] = user.get("followers_count")  # read today, stands for the end of yesterday
    rec["media_count"] = user.get("media_count")
    for metric, brk in (("reach", "follow_type"), ("views", "follow_type")):
        rows = ask(metric, metric=metric, breakdown=brk)
        if rows:
            res = (rows[0].get("total_value") or {})
            rec[metric] = res.get("value")
            for b in res.get("breakdowns", []):
                for r in b.get("results", []):
                    rec[f"{metric}_{'_'.join(r.get('dimension_values', [])).lower()}"] = r.get("value")
            status[metric] = "measured"
    rows = ask("interactions", metric="total_interactions,profile_links_taps,accounts_engaged")
    if rows:
        rec.update(read_rows(rows))
        status["interactions"] = "measured"
    if (rec.get("followers") or 0) >= 100:
        rows = ask("follows", metric="follows_and_unfollows", breakdown="follow_type")
        if rows:
            for b in (rows[0].get("total_value") or {}).get("breakdowns", []):
                for r in b.get("results", []):
                    rec["_".join(r.get("dimension_values", [])).lower()] = r.get("value")
            status["follows"] = "measured"
    else:
        status["follows"] = "unavailable: Instagram reports follows and unfollows only for accounts with 100+ followers"
    rec["complete"] = True
    rec["at"] = store.iso()
    return True


def paused_until():
    """When Instagram limited us, every Instagram call in intel waits until this time (or None)."""
    p = store.load("freshness.json").get("sources", {}).get("instagram", {}).get("paused_until")
    return p if p and store.now() < dt.datetime.fromisoformat(p) else None


def pause(note):
    until = store.iso(store.now() + dt.timedelta(hours=6))
    store.mark("instagram", False, "Instagram is limiting API calls; paused for 6 hours. Instagram said: " + note,
               paused_until=until)
    return until


def run():
    if not (os.environ.get("IG_TOKEN") and os.environ.get("IG_USER_ID")):
        print("IG_TOKEN / IG_USER_ID not set: skipping Instagram collection")
        store.mark("instagram", False, "IG_TOKEN / IG_USER_ID not set")
        return
    paused = paused_until()
    if paused:
        print(f"Instagram collection paused until {paused} (Instagram was limiting us)")
        return
    db = content.sync()
    snaps, caps, acct = store.load(FILE), store.load(CAPS), store.load(ACCOUNT)
    budget = Budget(store.settings()["max_calls_per_run"])
    ok, note, extra = True, None, {"paused_until": None}
    try:
        n = collect_posts(db, snaps, caps, budget)
        collect_account(acct, budget)
        note = f"{n} readings, {budget.used} calls"
    except OutOfCalls:
        note = f"stopped at the call budget ({budget.used} calls); the rest waits for the next run"
    except learning.GraphError as e:
        ok, note = False, str(e)
        if any(b in note.lower() for b in BLOCKED):
            # Instagram is limiting us: leave it alone for 6 hours so posting is not affected
            extra["paused_until"] = store.iso(store.now() + dt.timedelta(hours=6))
            note = "Instagram is limiting API calls; collection paused for 6 hours. Instagram said: " + note
        elif e.permission:
            note = "Instagram refused the request (IG_TOKEN needs instagram_manage_insights). Instagram said: " + note
        print("::warning::" + note)
    except requests.RequestException as e:  # no answer at all (never print it: the address holds the token)
        ok, note = False, f"Instagram could not be reached ({type(e).__name__}); the rest waits for the next run"
        print("::warning::" + note)
    finally:  # whatever was read before a stop is kept
        store.save(FILE, snaps)
        store.save(CAPS, caps)
        store.save(ACCOUNT, acct)
        store.save(content.FILE, db)
    store.mark("instagram", ok, note, calls_last_run=budget.used, **extra)
    print(note)
