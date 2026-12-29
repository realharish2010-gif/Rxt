"""Spare Reels (Harish, 2026-12-22): a few finished Reels kept ready, so a Reel slot whose own Reel
can't be made (Claude's usage limit, the week's budget, a failed render) still posts a Reel and not a
carousel. From 16 to 19 December every Reel slot turned into a carousel that way.

  python reserve.py need          should a spare be made now? (writes need=true/false for the workflow)
  python reserve.py make          make one: posts/<folder>/ plus a note in RUNNER_TEMP, no git, no posting
  python reserve.py save          put it on the newest main (needs push access; reserve.yml)

queue/reserve.json lists the spares, oldest first: {"id", "made_at", "post", "history"}. The video itself
is not in git. It is the run's reel-<run_id> artifact, which GitHub keeps 30 days, so a spare is given up
after KEEP_DAYS. When a slot needs one, main.generate puts its "post" in posts/latest.json and the
calendar's own "Fetch the Reel video" step downloads the video, exactly as for a retry.
reserve.yml makes at most one a night, when no slot is due, and only while the week's Claude budget has
room (config reels.reserve, reels.reserve_budget_share).
"""
import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).parent
FILE = ROOT / "queue" / "reserve.json"
KEEP_DAYS = 25  # the artifact goes after 30
NIGHT = (22, 4)  # an automatic run may start one from 22:00 to 04:00 India time: it can take 5 hours


def _now():
    return dt.datetime.now(dt.timezone.utc)


def load():
    try:
        items = json.loads(FILE.read_text())
        return [x for x in items if isinstance(x, dict) and x.get("post") and x.get("made_at")]
    except (OSError, ValueError, TypeError):
        return []


def _save(items):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n")


def ready(now=None):
    """Spares whose video GitHub still has, oldest first."""
    now = now or _now()
    good = [x for x in load() if now - dt.datetime.fromisoformat(x["made_at"]) < dt.timedelta(days=KEEP_DAYS)]
    return sorted(good, key=lambda x: x["made_at"])


def folders():
    """Post folders the clean-up must leave alone: the spares' and the latest post's."""
    out = {x["post"].get("folder") for x in load()}
    try:
        out.add(json.loads((ROOT / "posts" / "latest.json").read_text()).get("folder"))
    except (OSError, ValueError):
        pass
    return out


def waiting():
    """The spares' history lines, so no later Reel repeats their idea and genre turns count them."""
    return [x["history"] for x in ready() if x.get("history")]


def _video_there(item):
    """False only when GitHub says the video is gone. Can't ask: assume it is there."""
    try:
        import render_farm
        if not render_farm.available():
            return True
        run = item["post"]["run_id"]
        r = render_farm._gh("GET", f"/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{run}/artifacts")
        return any(a.get("name") == f"reel-{run}" and not a.get("expired") for a in r.json().get("artifacts", []))
    except Exception as e:
        print(f"Could not check the spare Reel's video ({e})")
        return True


def use(history, slot, post_time, local):
    """Makes the oldest spare this slot's post. False when there is none."""
    import main
    items = ready()
    while items:
        item = items.pop(0)
        if not _video_there(item):
            print(f"::warning::The video of spare Reel {item['id']} is gone, so it is dropped")
            continue
        when = {"local_day": local, **({"slot": slot, "post_time": post_time} if slot else {})}
        day = _now().date().isoformat()
        post = {**item["post"], **when, "day": day, "posted": False}
        post["plan_reasons"] = {**(post.get("plan_reasons") or {}), "format": f"a spare Reel made on {item['made_at'][:10]}, because this slot's own Reel could not be made"}
        main.LATEST.write_text(json.dumps(post, indent=2, ensure_ascii=False))
        history.append({**item["history"], **when, "day": day})
        main.HISTORY.write_text(json.dumps(history, indent=2))
        _save(items)
        print(f"Using a spare Reel: {post['topic']} ({len(items)} left)")
        return True
    if load():
        _save([])  # only expired or lost ones were left
    return False


def put_back(post):
    """A spare that became a draft but was replaced before anyone published it is a spare again."""
    if any(x["id"] == post.get("folder") for x in load()) or not (ROOT / "posts" / str(post.get("folder"))).is_dir():
        return
    clean = {k: v for k, v in post.items() if k not in ("slot", "post_time", "local_day", "blocked")}
    made = dt.datetime.strptime(post["folder"], "%Y-%m-%d_%H%M%S").replace(tzinfo=dt.timezone.utc)
    line = {k: v for k, v in clean.items() if k in ("topic", "template", "hook", "format", "angle") or k.startswith("reel_")}
    _save(load() + [{"id": post["folder"], "made_at": made.isoformat(), "post": clean, "history": line}])
    print(f"The spare Reel {post['topic']!r} was never published, so it is back in the reserve")


# ---------------------------------------------------------------- making one

def need(now=None, manual=False):
    """(bool, why). One at a time, never when Claude is blocked or the budget is needed for the slots."""
    import claude_limit
    import reels
    import reels3d
    now = now or _now()
    s = reels.settings()
    have, target = len(ready(now)), int(s.get("reserve") or 0)
    if not s.get("enabled") or have >= target:
        return False, f"{have} of {target} spare Reels are ready"
    hour = (now + dt.timedelta(hours=5, minutes=30)).hour
    if not manual and not (hour >= NIGHT[0] or hour < NIGHT[1]):
        return False, "scheduled spares are only made at night, away from the posting slots"
    if not manual and any(u.get("for") == "spare" and now - dt.datetime.fromisoformat(u["at"]) < dt.timedelta(hours=12)
                          for u in reels3d.usage_log()):
        return False, "one was tried tonight already"
    if claude_limit.blocked_until():
        return False, "Claude's usage limit is used up"
    budget = float(s.get("claude_weekly_budget_usd") or 0)
    spent = reels3d.week_spend(now)
    if budget and spent >= float(s.get("reserve_budget_share", .9)) * budget:
        return False, f"${spent:.2f} of the week's ${budget:.0f} Claude budget is used; the slots come first"
    return True, f"{have} of {target} spare Reels are ready"


def _bundle():
    return pathlib.Path(os.environ.get("RUNNER_TEMP") or "/tmp") / "rxt-spare"


def make():
    """Makes one spare Reel. The finished folder and its entry go to the bundle that save() reads."""
    import render_farm
    render_farm.load_token()  # first, before anything Claude wrote can run
    import learning
    import main
    import slots
    os.environ.pop("FORMAT", None)  # "picked by hand" would ignore the budget
    os.environ["RXT_SPARE"] = "1"  # marks this run in claude_usage.json, so a failed try is not repeated the same night
    history = json.loads(main.HISTORY.read_text()) if main.HISTORY.exists() else []
    chosen = {**{d: None for d in learning.DIMENSIONS}, "trend": None, "promo_angle": None, "angle": "educational"}
    got = main.make_reel(history, chosen, {}, "", None, slots.local_day(), spare=True)
    if not got:
        print("::warning::No spare Reel tonight; it tries again tomorrow")
        return False
    out = _bundle()
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    folder = got["post"]["folder"]
    got["history"].pop("local_day", None)  # it belongs to no day until a slot uses it
    got["post"].pop("local_day", None)
    (out / "entry.json").write_text(json.dumps({"id": folder, "made_at": _now().isoformat(timespec="seconds"), **got}, ensure_ascii=False))
    print("Made a spare Reel:", got["post"]["topic"])
    return True


# files the run adds lines to, next to the Reel itself: {path: key of the list (None = the file is the list)}
LOGS = {"claude_usage.json": None, "analytics/intel/claude_usage.json": "runs", "analytics/intel/hook_contests.json": "runs",
        "analytics/intel/variety.json": "checks"}
STATES = ("analytics/intel/hook_judge.json", "analytics/intel/claude_limit.json")  # the newer whole file wins


def _read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _add_lines(rel, key, ours):
    """Adds our lines (by their "at") to the file as main has it now."""
    if ours is None:
        return
    path = ROOT / rel
    theirs = _read(path)
    if theirs is None:
        theirs = [] if key is None else {key: []}
    a, b = (theirs, ours) if key is None else (theirs.setdefault(key, []), ours.get(key, []))
    known = {json.dumps(x, sort_keys=True) for x in a}
    a += [x for x in b if json.dumps(x, sort_keys=True) not in known]
    a.sort(key=lambda x: str(x.get("at")))
    del a[:-200]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(theirs, indent=1, ensure_ascii=False))


def used():
    """What this run leaves in the logs of Claude's work: {path: content}."""
    return {rel: _read(ROOT / rel) for rel in (*LOGS, *STATES)}


def add_used(ours):
    """Puts that into the files as main has them now. Returns the files to commit."""
    for rel, key in LOGS.items():
        _add_lines(rel, key, ours[rel])
    for rel in STATES:
        theirs = _read(ROOT / rel) or {}
        when = lambda d: str(d.get("at") or d.get("noted_at") or "")
        if ours[rel] and when(ours[rel]) > when(theirs):
            (ROOT / rel).write_text(json.dumps(ours[rel], indent=1, ensure_ascii=False))
    return [r for r in (*LOGS, *STATES) if (ROOT / r).exists()]


def save():
    """Commits the spare (when one was made) and what Claude used, on top of the newest main. The run
    takes hours and other runs commit meanwhile, so this starts from their state instead of merging."""
    git = lambda *a, check=True: subprocess.run(["git", *a], cwd=ROOT, check=check)
    entry = _read(_bundle() / "entry.json")
    folder = entry["post"]["folder"] if entry else None
    if folder:
        shutil.copytree(ROOT / "posts" / folder, _bundle() / folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns("reel.mp4"))
    ours = used()
    branch = os.environ.get("GITHUB_REF_NAME") or "main"
    for _ in range(4):
        git("fetch", "-q", "origin", branch)
        git("reset", "-q", "--hard", "FETCH_HEAD")
        logs = add_used(ours)
        if folder:
            shutil.copytree(_bundle() / folder, ROOT / "posts" / folder, dirs_exist_ok=True)
            _save([x for x in ready() if x["id"] != entry["id"]] + [entry])
            git("add", "-A", f"posts/{folder}", "queue/reserve.json")
        git("add", *logs)
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            print("Nothing to save")
            return
        git("commit", "-q", "-m", f"Spare Reel ready: {entry['post']['topic'][:60]}" if entry else "Claude usage of a spare Reel that did not work out")
        if git("push", "-q", "origin", f"HEAD:{branch}", check=False).returncode == 0:
            return
        print("Push refused (main moved on), trying again on the newest main")
    raise SystemExit("Could not save the spare Reel")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "need":
        yes, why = need(manual=os.environ.get("MANUAL") == "true")
        print(f"Spare Reel {'needed' if yes else 'not made'}: {why}")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"need={'true' if yes else 'false'}\n")
    elif cmd in ("make", "save"):
        {"make": make, "save": save}[cmd]()
    else:
        print(__doc__)
