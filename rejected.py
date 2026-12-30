"""Rejected Reels (Harish, 2026-12-28: "is it possible to recover rejected Reels, and let us see; if we
want we can publish manually"). A Reel the bot finished but would not post, or that Instagram would not
take, used to be deleted. Now it is kept, with the reason, and the dashboard's Posts page shows it, so a
person can watch it and decide. Nothing here ever posts by itself, and the checks stay as strict as before.

  python rejected.py save            put what this run kept on the newest main, and start making its video
  python rejected.py render FOLDER   make the video of a kept Reel (rejected.yml)
  python rejected.py use FOLDER      make a kept Reel the latest post, for publish.yml to post now

queue/rejected.json lists them, newest last: {"id" (its posts/ folder), "at", "by", "problems", "scene",
"video": {"run_id", "at"} or null, "failed" (why its video could not be made), "post", "history"}.
"by": "text" = on-screen words the money-claims check can't read, "rules" = that check found a problem,
"render" = it passed the checks but its video failed or took too long, "series" = a wrong episode number or score,
"instagram" = Instagram refused the video file, "unposted" = made, but it never went out.
The video is not in git: it is the reel-<run_id> artifact, which GitHub keeps 30 days.

A Reel is held in RUNNER_TEMP the moment a check turns it down (reels3d.build), because the second try
changes the same files. If a later try passes, forget() drops it again.
"""
import ast
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).parent
LIST = "queue/rejected.json"
KEEP_DAYS = 28  # GitHub deletes the video after 30
MOST = 12
ID = re.compile(r"\d{4}-\d{2}-\d{2}_\d{6}")
SKIP = shutil.ignore_patterns("*.mp4", "*.wav", "*.part", "stills", "review", "test", "check", "bg", "__pycache__")


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _at():
    return _now().isoformat(timespec="seconds")


def _read(path, empty=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return empty


def _write(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def load(root=None):
    """The kept Reels GitHub can still have a video for, oldest first."""
    items = _read((root or ROOT) / LIST, [])
    fresh = []
    for x in items if isinstance(items, list) else []:
        try:
            since = (x.get("video") or {}).get("at") or x["at"]
            if ID.fullmatch(x["id"]) and x["post"] and _now() - dt.datetime.fromisoformat(since) < dt.timedelta(days=KEEP_DAYS):
                fresh.append(x)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return fresh


def folders():
    """Post folders the weekly clean-up must leave alone."""
    return {x["id"] for x in load()}


def _bundle():
    return pathlib.Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir()) / "rxt-rejected"


# ---------------------------------------------------------------- keeping one

def hold(outdir, scene, by, problems):
    """A check turned this finished Reel down: copy it now, before the second try changes it."""
    outdir = pathlib.Path(outdir)
    try:
        if not ID.fullmatch(outdir.name) or not isinstance(_read(outdir / "meta.json"), dict):
            return False
        if scene.endswith(".py"):
            ast.parse((outdir / scene).read_text())  # a scene that doesn't parse can never be a video
        spot = _bundle() / outdir.name
        shutil.rmtree(spot, ignore_errors=True)
        shutil.copytree(outdir, spot / "folder", ignore=SKIP, symlinks=True)
        _write(spot / "held.json", {"scene": scene, "by": by, "problems": [str(p)[:300] for p in problems][:10]})
        return True
    except Exception as e:  # never in the way of the slot's post
        print(f"::warning::Could not keep the rejected Reel: {e}")
        return False


def forget(folder):
    """A later try passed, so the held version is not needed."""
    shutil.rmtree(_bundle() / folder, ignore_errors=True)


def keep(folder, chosen, local):
    """No try passed: the held Reel becomes an entry (written to the bundle; save() puts it on main)."""
    spot = _bundle() / folder
    held = _read(spot / "held.json")
    if not held:
        return False
    try:
        post = _post(spot / "folder", folder, chosen, local)
        line = {k: v for k, v in post.items() if k not in ("folder", "caption", "plan_reasons", "posted", "sound")}
        _write(spot / "entry.json", {"id": folder, "at": _at(), **held, "video": None, "post": post, "history": line})
        print(f"::notice::The rejected Reel is kept on the dashboard's Posts page: {post['topic']}")
        return True
    except Exception as e:
        print(f"::warning::Could not keep the rejected Reel: {e}")
        forget(folder)
        return False


def _post(where, folder, chosen, local):
    """What main.make_reel would have saved as the latest post, without marking anything as used."""
    import learning
    import reels
    import reels3d
    meta = json.loads((where / "meta.json").read_text())
    data = reels3d.as_script(meta)
    style, genre = chosen.get("style") or {}, chosen.get("genre") or {}
    tags = {d: chosen.get(d) for d in learning.DIMENSIONS}
    tags.update(angle=chosen.get("angle") or "educational", format="reel", hook=meta["hook"], local_day=local,
                reel_engine="blender" if style.get("engine") == "blender" else "3d", reel_director="claude",
                reel_format=meta.get("format"), promo_angle=chosen.get("promo_angle"),
                reel_genre=genre.get("id"), genre_turn=genre.get("turn"),
                reel_visual_style=style.get("id"), reel_style_by=chosen.get("style_by") if style else None,
                restyle_of=(chosen.get("restyle") or {}).get("folder"))
    if chosen.get("series"):
        import series
        tags["series"] = series.tag(chosen["series"], meta)
    if not chosen.get("restyle"):
        tags["reel_length"] = "own" if genre.get("id") in reels.OWN_LENGTH else reels.length()
    try:
        from intel import discover, recipe
        if chosen.get("viral"):
            tags.update(discover.used_in(meta, chosen["viral"]))
        if chosen.get("opening"):
            tags["opening"] = "trend" if tags.get("viral_trend") else "original"
        if chosen.get("patterns"):
            tags.update(recipe.used_in(meta, chosen["patterns"]))
    except Exception as e:
        print(f"::warning::Could not read which trend the rejected Reel used ({e})")
    footer = True
    if chosen.get("recreate"):
        import viral
        footer = viral.footer(json.dumps({k: data.get(k) for k in ("scenes", "caption")}, ensure_ascii=False))
        sound = (chosen["recreate"].get("study") or {}).get("sound")
        if sound:
            tags["sound"] = sound  # becomes trend_sound once the video has a version without music
    return {"day": folder[:10], "folder": folder, "topic": meta["topic"], "template": "reel",
            **{k: v for k, v in tags.items() if v is not None},
            "caption": reels.caption(data, {}, footer), "posted": False}


def keep_draft(post):
    """A finished Reel that never went out is about to be replaced as the latest post: keep it."""
    folder, run = str(post.get("folder") or ""), str(post.get("run_id") or "")
    if post.get("format") != "reel" or post.get("queued") or not ID.fullmatch(folder) or not run.isdigit():
        return False
    made = dt.datetime.strptime(folder, "%Y-%m-%d_%H%M%S").replace(tzinfo=dt.timezone.utc)
    if _now() - made > dt.timedelta(days=KEEP_DAYS):
        return False
    stop = post.get("blocked") or {}
    try:
        clean = {k: v for k, v in post.items() if k not in ("blocked", "slot", "post_time", "spare")}
        line = {k: v for k, v in clean.items()
                if k in ("day", "topic", "template", "hook", "format", "angle", "viral_trend", "opening") or k.startswith("reel_")}
        spot = _bundle() / folder
        if (ROOT / "posts" / folder).is_dir():
            shutil.copytree(ROOT / "posts" / folder, spot / "folder", ignore=SKIP, symlinks=True, dirs_exist_ok=True)
        _write(spot / "entry.json", {
            "id": folder, "at": _at(), "scene": None, "by": "instagram" if stop.get("refused") else "unposted",
            "problems": [str(stop["error"])[:300]] if stop.get("error") else [],
            "video": {"run_id": run, "at": made.isoformat()}, "post": clean, "history": line})
        print(f"::notice::The Reel that never went out is kept on the dashboard's Posts page: {post.get('topic')}")
        return True
    except Exception as e:
        print(f"::warning::Could not keep the Reel that never went out: {e}")
        return False


# ---------------------------------------------------------------- saving (the only part with push access)

def _apply(root, entry, folder):
    """Puts one entry (and its folder) into a checkout. False when there is nothing to do."""
    items = load(root)
    known = next((x for x in items if x["id"] == entry["id"]), None)
    if entry.pop("update", False):
        if not known:
            return False  # removed or published while its video was being made
        entry = {**known, **entry}
    elif known:
        return False
    if folder.is_dir():
        shutil.copytree(folder, root / "posts" / entry["id"], ignore=SKIP, symlinks=True, dirs_exist_ok=True)
    _write(root / LIST, ([x for x in items if x["id"] != entry["id"]] + [entry])[-MOST:])
    return True


def save():
    """Commits what this run kept on top of the newest main, from a checkout of its own: the calendar's
    working folder holds a post that is not committed yet. Returns the saved entries."""
    spots = sorted(p.parent for p in _bundle().glob("*/entry.json"))
    if not spots:
        print("No rejected Reel to keep")
        return []
    git = lambda *a, cwd=ROOT, check=True: subprocess.run(["git", *a], cwd=cwd, check=check)
    branch = os.environ.get("GITHUB_REF_NAME") or "main"
    tree = pathlib.Path(tempfile.mkdtemp(prefix="rxt-keep-")) / "main"
    git("fetch", "-q", "origin", branch)
    git("worktree", "add", "-q", "--detach", str(tree), "FETCH_HEAD")
    try:
        for _ in range(4):
            done = []
            for s in spots:
                entry = _read(s / "entry.json")
                if entry and ID.fullmatch(str(entry.get("id"))) and _apply(tree, entry, s / "folder"):
                    done.append(entry)
            if not done:
                print("Nothing to save: already on the list, or taken off it meanwhile")
                return []
            git("add", "-A", LIST, *[f"posts/{e['id']}" for e in done if (tree / "posts" / e["id"]).is_dir()], cwd=tree)
            git("commit", "-q", "-m", "Rejected Reel kept: " + ", ".join(e["id"] for e in done), cwd=tree)
            if git("push", "-q", "origin", f"HEAD:{branch}", cwd=tree, check=False).returncode == 0:
                shutil.rmtree(_bundle(), ignore_errors=True)
                return done
            print("Push refused (main moved on), trying again on the newest main")
            git("fetch", "-q", "origin", branch)
            git("reset", "-q", "--hard", "FETCH_HEAD", cwd=tree)
        raise SystemExit("Could not save the rejected Reel")
    finally:
        git("worktree", "remove", "--force", str(tree), check=False)


def start_videos(entries):
    """Starts rejected.yml for the kept Reels that have no video yet. The dashboard can start it too."""
    import render_farm
    for e in entries:
        if e.get("video") or not e.get("scene") or e.get("failed"):
            continue
        try:
            render_farm._gh("POST", f"/repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/rejected.yml/dispatches",
                            json={"ref": os.environ.get("GITHUB_REF_NAME") or "main", "inputs": {"folder": e["id"]}})
            print(f"Making the video of {e['id']} to look at")
        except Exception as x:
            print(f"::warning::Could not start the video of {e['id']}; press Make the video on the dashboard ({x})")


# ---------------------------------------------------------------- its video

def find(folder):
    item = next((x for x in load() if x["id"] == folder), None)
    if not item:
        raise SystemExit(f"{folder!r} is not on the list of rejected Reels")
    return item


def render(folder):
    """The full render every Reel gets, without Claude. The result goes to the bundle for save()."""
    import render_farm
    render_farm.load_token()  # first, before the scene code can run
    item, out = find(folder), ROOT / "posts" / folder
    spot = _bundle() / folder
    if not item.get("scene"):
        raise SystemExit("This Reel already has its video")
    try:
        if item["scene"] == "scene.py":
            import ready_places
            import reels_blender
            missing = ready_places.usable(json.loads((out / "style.json").read_text())["style"])
            if missing:
                raise RuntimeError(f"its ready-made places can't be used: {missing}")
            info = reels_blender.render(out)
        else:
            import reels3d
            info = reels3d.render(out / "scene.js", out / "reel.mp4")
    except Exception as e:
        _write(spot / "entry.json", {"id": folder, "update": True, "failed": str(e)[:300]})
        raise SystemExit(f"The video could not be made: {str(e)[:600]}")
    post = {**item["post"], "render": info, "cover_ms": info["cover_ms"]}
    sound = post.pop("sound", None)
    if sound and (out / "no_music.m4a").exists():
        post["trend_sound"] = sound
    shutil.copytree(out, spot / "folder", ignore=SKIP, symlinks=True, dirs_exist_ok=True)
    _write(spot / "entry.json", {"id": folder, "update": True, "failed": None, "post": post,
                                 "video": {"run_id": os.environ.get("GITHUB_RUN_ID"), "at": _at()}})
    print(f"The video of {folder} is ready to watch")


# ---------------------------------------------------------------- publishing one by hand

def use(folder):
    """Someone watched it and pressed Publish: it becomes the latest post, which publish.yml then posts."""
    import main
    import slots
    item = find(folder)
    if not (item.get("video") or {}).get("run_id"):
        raise SystemExit("This Reel has no video yet")
    last = _read(main.LATEST, {})
    if last and not last.get("posted") and not (last.get("blocked") or {}).get("refused"):
        raise SystemExit(f"Another post is waiting to be published ({last.get('topic')}): publish it or mark it as posted first")
    rest = [x for x in load() if x["id"] != folder]
    if last and not last.get("posted") and keep_draft(last):  # refused by Instagram: it goes on the list instead
        spot = _bundle() / last["folder"]
        rest.append(_read(spot / "entry.json"))
        shutil.rmtree(spot, ignore_errors=True)
    # an extra post: it must not use up the calendar slot whose window happens to be open
    when = {"day": _now().date().isoformat(), "local_day": slots.local_day(), "slot": "extra",
            "post_time": _now().astimezone(slots.tz()).strftime("%H:%M")}
    post = {**item["post"], **when, "posted": False, "run_id": str(item["video"]["run_id"]),
            "plan_reasons": {"format": "a rejected Reel, watched and published by hand"}}
    history = _read(main.HISTORY, [])
    _write(main.LATEST, post)
    line = {**item["history"], **when}
    if not any(h.get("topic") == line.get("topic") and h.get("hook") == line.get("hook") for h in history):
        history.append(line)  # a draft is in the history already
    main.HISTORY.write_text(json.dumps(history, indent=2))
    _write(ROOT / LIST, rest)
    print(f"Publishing the rejected Reel: {post['topic']}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "save":
        start_videos(save())
    else:
        {"render": render, "use": use}[cmd](sys.argv[2])
