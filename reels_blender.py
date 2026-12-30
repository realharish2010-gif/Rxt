"""Blender Reels (Harish, 2026-12-07): Claude makes every Reel from scratch in Blender, in a
visual style picked per Reel (styles.py, reel_styles/), and the frames are rendered on many
GitHub machines at once.

How a Reel is made when its style's engine is "blender":
  1. main.make_reel plans the post as usual and picks the style (styles.pick)
  2. Claude Code runs headless with Harish's Claude subscription. It reads the helper skills for
     the style (reel_helpers/: story, rules, brand, Blender tips), the pipeline contract
     (reel_styles/PIPELINE.md) and the style's SKILL.md (the look only), writes
     posts/<run>/meta.json (the story, its text and a timeline) and posts/<run>/scene.py (a Blender
     script), previews frames with `python reels_blender.py stills`, looks at them and fixes
  3. the frames are rendered here and on up to 15 helper machines (render_farm.py with
     engine "blender", workflow render-part.yml), each a stretch of the Reel; then one ffmpeg
     encode at 1080x1920 with music and sound effects on the timeline's events (reels3d.soundtrack)
  4. the same compliance check, model retry and carousel fallback as the web 3D Reels (reels3d.build)

Blender runs as the `bpy` Python module (pip, Blender 5.3) in its own Python 3.13 environment,
so every machine has exactly the same Blender. ensure_blender() sets it up when it's missing.
A style may need more: Python packages (its scripts/requirements.txt) and ready-made places
(its places/ folder, ready_places.py). equip() brings both, on every machine.

Commands (from the repo root):
  python reels_blender.py stills <folder> [frame ...]        preview frames + stills/sheet.jpg
  python reels_blender.py run <folder> -- <args>             run scene.py with Blender (style tools)
  python reels_blender.py render <folder> [out.mp4]          the finished video (tests)
  python reels_blender.py voice <folder>                     speak timeline.voice, print each line's length
  python reels_blender.py shots <folder>                     the shot list + film check (film.json)
  python reels_blender.py text <folder>                      is all on-screen text in meta.json? (the pipeline's check)
  python reels_blender.py frames <scene.py> <start> <end> <dir>   frames only (a helper machine)
  python reels_blender.py setup                              install Blender's Python module
"""
import json
import os
import pathlib
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).parent
FPS, W, H = 30, 1080, 1920
BPY_VERSION = "5.3.0"
BPY_HOME = pathlib.Path(os.environ.get("RXT_BPY_HOME") or pathlib.Path.home() / ".cache" / "rxt-bpy")
# what the bpy module needs from the system (a GitHub runner lacks a few of them)
APT = ["libgl1", "libglx0", "libsm6", "libice6", "libx11-6", "libxext6", "libxfixes3", "libxi6",
       "libxrender1", "libxkbcommon0", "libxxf86vm1"]


# ---------------------------------------------------------------- Blender itself

def _bpy_python():
    return BPY_HOME / "bin" / "python"


def _works(py):
    try:
        r = subprocess.run([str(py), "-c", "import bpy; print(bpy.app.version_string)"],
                           capture_output=True, text=True, timeout=180)
        return r.returncode == 0 and r.stdout.strip().startswith(BPY_VERSION.rsplit(".", 1)[0])
    except Exception:
        return False


def ensure_blender():
    """Path of a Python that can `import bpy` (Blender BPY_VERSION). Installs it if needed."""
    if os.environ.get("BLENDER_PYTHON"):
        return os.environ["BLENDER_PYTHON"]
    py = _bpy_python()
    if py.exists() and _works(py):
        return str(py)
    t0 = time.time()
    base = shutil.which("python3.13")
    if not base:
        raise RuntimeError("Blender needs Python 3.13 (python3.13 not found)")
    if os.environ.get("GITHUB_ACTIONS"):
        subprocess.run("sudo apt-get update -qq && sudo apt-get install -y -qq " + " ".join(APT),
                       shell=True, check=False, capture_output=True)
    shutil.rmtree(BPY_HOME, ignore_errors=True)
    subprocess.run([base, "-m", "venv", str(BPY_HOME)], check=True)
    subprocess.run([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    f"bpy=={BPY_VERSION}", "numpy", "pillow"], check=True)
    if not _works(py):
        raise RuntimeError("Blender's Python module was installed but does not start")
    print(f"Blender {BPY_VERSION} ready ({time.time() - t0:.0f}s)", flush=True)
    return str(py)


def extra_packages(style, py):
    """Installs the packages in a style's scripts/requirements.txt (lines of name==version) next to Blender,
    when this machine does not have them yet."""
    f = style["dir"] / "scripts" / "requirements.txt"
    if not f.is_file():
        return
    want = [ln.split("#")[0].strip() for ln in f.read_text().splitlines()]
    want = [w for w in want if w]
    code = ("import sys, importlib.metadata as m\n"
            "for w in sys.argv[1:]:\n"
            "    n, v = w.split('==')\n"
            "    assert m.version(n) == v\n")
    if subprocess.run([py, "-c", code, *want], capture_output=True).returncode == 0:
        return
    t0 = time.time()
    subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", *want], check=True)
    print(f"Extra packages for {style['name']} ready ({time.time() - t0:.0f}s)", flush=True)


def equip(folder, py):
    """What this Reel needs beyond Blender: its style's packages and the ready-made places its scene names."""
    folder = pathlib.Path(folder)
    if not (folder / "style.json").is_file():
        return
    import ready_places
    style = style_of(folder)
    extra_packages(style, py)
    ready_places.for_scene(style["id"], folder / "scene.py")


def style_of(folder):
    """The style a Reel's folder is made in (style.json, written before Claude starts)."""
    import styles
    folder = pathlib.Path(folder)
    sid = json.loads((folder / "style.json").read_text())["style"]
    s = styles.load().get(sid)
    if not s:
        raise RuntimeError(f"style {sid!r} is not in reel_styles/")
    return s


# Scene code comes from style skills (anyone with style access can add one) and from Claude, so it
# runs without the job's credentials: no GitHub, Claude, Gemini or Instagram tokens.
SECRET_ENV = ("GH_TOKEN", "GITHUB_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
              "IG_TOKEN", "IG_USER_ID", "PEXELS_API_KEY", "PIXABAY_API_KEY", "MUSIC_KEY", "ACTIONS_RUNTIME_TOKEN",
              "ACTIONS_ID_TOKEN_REQUEST_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_URL")


def scene_env(folder):
    s = style_of(folder)
    scripts = s["dir"] / "scripts"
    env = {k: v for k, v in os.environ.items()
           if k not in SECRET_ENV and not any(w in k for w in ("TOKEN", "SECRET", "PASSWORD", "API_KEY"))}
    # helper skills may ship Python too (reel_helpers/<id>/scripts/, e.g. cinematography's film.py):
    # put the ones this style gets on the path, so a scene can `import film` in any style
    import styles
    try:
        hs = styles.helpers_for(s["id"])
    except RuntimeError:
        hs = []
    paths = [str((h["dir"] / "scripts").resolve()) for h in hs if (h["dir"] / "scripts").is_dir()]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env.setdefault("RXT_QUALITY", str(_settings().get("blender_quality", "standard")))
    return {**env, "STYLE_DIR": str(s["dir"].resolve()),
            "STYLE_SKILL": str((scripts if scripts.is_dir() else s["dir"]).resolve()),
            "PYTHONPATH": os.pathsep.join(paths),
            "PYTHONDONTWRITEBYTECODE": "1"}


def run_scene(folder, args, timeout=None, quiet=False, final=False):
    """Runs folder/scene.py with Blender's Python and `args` after `--`. Returns its output.
    final: these are frames of the finished video, so render.lock holds them to the style's quality."""
    folder = pathlib.Path(folder).resolve()
    py = ensure_blender()
    equip(folder, py)
    cmd = [py, str(folder / "scene.py"), "--", *[str(a) for a in args]]
    p = subprocess.Popen(cmd, cwd=folder, env={**scene_env(folder), **({"RXT_FINAL": "1"} if final else {})}, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, bufsize=1)
    _ACTIVE.add(p)
    try:
        return _follow(p, timeout, quiet)
    finally:
        _ACTIVE.discard(p)


_ACTIVE = set()   # Blender processes running now (render() stops them when it gives up)


def _follow(p, timeout, quiet):
    out = []
    t0 = time.time()
    for line in p.stdout:
        out.append(line)
        # Blender is chatty; pass on our own lines, errors and tracebacks
        if not quiet and not line.startswith(("Fra:", "00:")) or "Error" in line or "Traceback" in line:
            print(line, end="", flush=True)
        if timeout and time.time() - t0 > timeout:
            p.kill()
            raise RuntimeError(f"Blender took more than {timeout // 60} minutes")
    if p.wait():
        tail = "".join(out[-25:])
        raise RuntimeError(f"scene.py failed (exit {p.returncode}):\n{tail[-2500:]}")
    return "".join(out)


# ---------------------------------------------------------------- the timeline in meta.json

def timeline(folder):
    """meta.json "timeline" as the soundtrack wants it: duration, bpm, music, cover, events."""
    meta = json.loads((pathlib.Path(folder) / "meta.json").read_text())
    tl = meta.get("timeline") or {}
    d = float(tl.get("duration") or 0)
    assert 5 <= d <= 75, f"meta.json timeline.duration is {d}: a Reel must be 5 to 75 s"
    events = [e for e in (tl.get("events") or []) if isinstance(e, dict) and "t" in e]
    return {"duration": d, "bpm": tl.get("bpm") or 120, "music": tl.get("music") or {},
            "cover": float(tl.get("cover", .6)), "events": events, "voice": tl.get("voice") or []}


def frame_count(folder):
    return int(round(timeline(folder)["duration"] * FPS))


# ---------------------------------------------------------------- previews

def stills(folder, frames=None):
    """Renders preview frames (1-based) to folder/stills/ and a labelled sheet.jpg."""
    from PIL import Image, ImageDraw
    folder = pathlib.Path(folder).resolve()
    out = folder / "stills"
    out.mkdir(exist_ok=True)
    try:
        n = frame_count(folder)
    except Exception as e:
        n = 600
        print(f"(no usable timeline in meta.json yet: {e}; previewing as a 20 s Reel)")
    if not frames:
        frames = sorted({max(1, min(n, round(1 + (n - 1) * k / 5))) for k in range(6)})
    if style_of(folder)["meta"].get("stills") == "together":   # loading its place takes longer than a preview: one start for all
        t0 = time.time()
        run_scene(folder, ["--frames", ",".join(map(str, frames)), "--out", out], quiet=True)
        print(f"{len(frames)} frames rendered in {time.time() - t0:.0f}s: {out}/", flush=True)
    else:
        for f in frames:
            t0 = time.time()
            run_scene(folder, ["--start", f, "--end", f, "--out", out], quiet=True)
            print(f"frame {f} (t={(f - 1) / FPS:.2f}s) rendered in {time.time() - t0:.0f}s: {out / f'f_{f:04d}.png'}", flush=True)
    files = [out / f"f_{f:04d}.png" for f in frames]
    missing = [p.name for p in files if not p.exists()]
    if missing:
        raise RuntimeError(f"scene.py did not write {', '.join(missing)} (it must write DIR/f_####.png for --start/--end/--out)")
    cols = 3 if len(files) > 4 else len(files)
    rows = -(-len(files) // cols)
    tw, th = 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * (th + 24)), "black")
    d = ImageDraw.Draw(sheet)
    for i, (f, p) in enumerate(zip(frames, files)):
        x, y = (i % cols) * tw, (i // cols) * (th + 24)
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y + 24))
        d.text((x + 6, y + 5), f"frame {f}  t={(f - 1) / FPS:.1f}s", fill="white")
    sheet.save(folder / "stills" / "sheet.jpg", quality=88)
    print(f"Sheet: {folder / 'stills' / 'sheet.jpg'}")


# ---------------------------------------------------------------- frames (any machine)

def frames(scene, start, end, outdir, done=None):
    """Frames [start, end) (0-based, like the web Reels) as outdir/NNNNN.jpg at 1080x1920, each
    written atomically. Blender's own numbering is 1-based: frame f here is Blender's f + 1."""
    from PIL import Image
    scene = pathlib.Path(scene).resolve()
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    raw = pathlib.Path(tempfile.mkdtemp(prefix="blender-raw-"))
    stop = threading.Event()

    def convert(path):
        f = int(path.stem.split("_")[1]) - 1
        img = Image.open(path).convert("RGB")
        if img.size != (W, H):
            img = img.resize((W, H), Image.LANCZOS)
        part = outdir / f"{f:05d}.part"
        img.save(part, "JPEG", quality=96, subsampling=0)   # 4:4:4: no extra colour loss before the CRF 18 encode
        part.rename(outdir / f"{f:05d}.jpg")
        path.unlink()
        made.add(f)
        if done:
            done(f)

    made = set()

    def watch():  # hand each frame on as soon as Blender has written it (the next one has started)
        while not stop.is_set():
            ready = sorted(raw.glob("f_*.png"))
            for p in ready[:-1]:
                convert(p)
            stop.wait(2)

    w = threading.Thread(target=watch, daemon=True)
    w.start()
    try:
        run_scene(scene.parent, ["--start", start + 1, "--end", end, "--out", raw], quiet=True, final=True)
    finally:
        stop.set()
        w.join()
    for p in sorted(raw.glob("f_*.png")):
        convert(p)
    shutil.rmtree(raw, ignore_errors=True)
    got = [f for f in range(start, end) if f in made]   # the reader may already have taken the files
    if len(got) != end - start:
        raise RuntimeError(f"Blender made {len(got)} of {end - start} frames ({start}-{end - 1})")


def frames_cli(scene, start, end, outdir):
    """A helper machine's job (render-part.yml)."""
    t0 = time.time()
    ensure_blender()
    frames(scene, start, end, outdir, done=lambda f: print(f"  frame {f} ({time.time() - t0:.0f}s)", flush=True))
    print(f"Rendered frames {start}-{end - 1} in {time.time() - t0:.0f}s")


# ---------------------------------------------------------------- the finished Reel

def _settings():
    try:
        import reels
        return reels.settings()
    except Exception:
        return {}


def render_machines(style=None):
    """This machine + helpers. 16 by default: GitHub lets a public repo run 20 jobs at once."""
    import render_farm
    try:
        n = int(os.environ.get("BLENDER_MACHINES") or (style or {}).get("machines") or _settings().get("blender_machines", 16))
    except Exception:
        n = 16
    return max(1, min(n, 18)) if render_farm.available() else 1


def frame_work(folder, n):
    """How long every frame takes compared with the others, if the style's engine says so (film.json "work": how many
    frames, how long each, and so on). None for the other styles: their frames are shared out by number."""
    try:
        runs = json.loads((pathlib.Path(folder) / "film.json").read_text())["work"]
        work = [float(w) for k, w in runs for _ in range(int(k))]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return work if len(work) == n and min(work) > 0 else None


def render(folder, video=None, seed=None):
    """folder/scene.py + meta.json -> 1080x1920 30 fps H.264 MP4 with music and effects (+ cover.jpg)."""
    import random
    import reels3d
    folder = pathlib.Path(folder)
    video = pathlib.Path(video or folder / "reel.mp4")
    seed = seed if seed is not None else random.randrange(1 << 30)
    t0 = time.time()
    ensure_blender()
    info = timeline(folder)
    d = info["duration"]
    n = int(round(d * FPS))
    audio = video.with_name("mix.wav")
    track = reels3d.soundtrack(info, seed, audio)
    cover_f = min(n - 1, int(round(info["cover"] * FPS)))
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="blender-frames-"))
    look = style_of(folder)["meta"]
    machines = render_machines(look) if n >= 120 else 1
    work = frame_work(folder, n)
    parts = reels3d.split(n, machines, lead=1.05 if work else 1.15, work=work)  # this machine has Blender ready; helpers need ~3 min to set up
    jobs, errors = queue.Queue(), []

    def worker():  # this machine renders one stretch at a time (Blender already uses every core)
        while True:
            job = jobs.get()
            if job is None:
                return
            if farm and farm.delivered(*job):  # a late helper was quicker after all
                continue
            try:
                frames(folder / "scene.py", *job, tmp)
            except Exception as e:
                if not (farm and farm.delivered(*job)):
                    errors.append(e)

    farm = None
    local = threading.Thread(target=worker, daemon=True)
    local.start()
    jobs.put(parts[0])
    enc = None
    try:
        if len(parts) > 1:
            import render_farm
            mins = int(look.get("part_minutes") or _settings().get("blender_part_minutes", 75))
            farm = render_farm.Farm(folder / "scene.py", dict(enumerate(parts[1:], 1)), 1, 1, tmp,
                                    lambda k, a, b: jobs.put((a, b)), started_minutes=12, done_minutes=mins,
                                    engine="blender", keep_late=True)
            if not farm.start():
                farm = None
                for p in parts[1:]:
                    jobs.put(p)
        print(f"  rendering {n} frames in Blender: this machine" + (f" + {len(parts) - 1} helper machines" if farm else ""), flush=True)
        enc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
             "-i", str(audio), "-map", "0:v", "-map", "1:a",
             "-c:v", "libx264", "-preset", os.environ.get("X264_PRESET", "medium"), "-crf", "18", *reels3d.VIDEO_CAP, "-pix_fmt", "yuv420p",
             "-profile:v", "high", "-level", "4.1", "-r", str(FPS), "-g", str(FPS * 2),
             "-af", reels3d.loudness_filter(audio), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", "-shortest", str(video)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        limit = float(look.get("render_minutes") or _settings().get("blender_render_minutes", 110)) * 60
        for f in range(n):
            fp = tmp / f"{f:05d}.jpg"
            while not fp.exists():
                if errors:
                    raise RuntimeError(f"Blender failed on this machine: {errors[0]}")
                if time.time() - t0 > limit:
                    raise RuntimeError(f"frame {f} never arrived (render over {limit / 60:.0f} minutes)")
                time.sleep(.2)
            shot = fp.read_bytes()
            fp.unlink()
            enc.stdin.write(shot)
            if f == cover_f:
                video.with_name("cover.jpg").write_bytes(shot)
            if f % 60 == 0:
                print(f"  frame {f}/{n} ({time.time() - t0:.0f}s)", flush=True)
    except BaseException:
        if enc:
            enc.kill()
        while not jobs.empty():   # drop stretches not started yet and stop Blender before removing its folder
            try:
                jobs.get_nowait()
            except queue.Empty:
                break
        for p in list(_ACTIVE):
            p.kill()
        raise
    finally:
        for p in list(_ACTIVE):  # every frame is in, so this could only be a part a late helper delivered first
            p.kill()
        jobs.put(None)
        local.join(timeout=60)
        if farm:
            farm.close()
        shutil.rmtree(tmp, ignore_errors=True)
    enc.stdin.close()
    err = enc.stderr.read().decode()
    if enc.wait():
        raise RuntimeError("ffmpeg failed: " + err[-800:])
    audio.unlink(missing_ok=True)
    print(f"Rendered {video} ({d:.1f}s, {video.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f}s)")
    return {"duration": round(d, 1), "music": track, "cover_ms": int(cover_f / FPS * 1000), "seed": seed,
            "events": len(info["events"]), "engine": "blender"}


# ---------------------------------------------------------------- Claude as director

def restyle_block(restyle):
    """A Reel remade in another style: same story, same words, new look."""
    m = restyle.get("meta") or {}
    keep = {k: m[k] for k in ("topic", "format", "idea", "hook", "on_screen", "cta", "caption", "timeline") if k in m}
    lines = ["THIS REEL IS A RESTYLE of an earlier Reel: the SAME story in a new visual style. Keep its words "
             "exactly (hook, every on-screen line, the call to action), in the same order, with "
             "about the same timing and length. Only the look changes. Do not invent a new idea. Reword the "
             "caption's first line (same facts and question) so the new post's caption is not identical.",
             f"The earlier Reel ({restyle.get('folder')}): " + json.dumps(keep, ensure_ascii=False)]
    if not m.get("timeline"):
        lines.append("It has no timeline: make one with the same pacing (look at its scene file in "
                     f"posts/{restyle.get('folder')}/ for when each line appears, if there is one).")
    return "\n".join(lines)


def brief(chosen, history, remake=None, outdir=None):
    import reels3d
    import styles
    s = chosen["style"]
    text = reels3d.brief(chosen, history, remake)
    text = text.replace(" If it is one of the Reels in reel3d/reference/, study that one closely.", "")
    if chosen.get("recreate"):
        return text  # a recreated trend sets its own look and places: earlier Reels neither lead nor limit it
    looks = styles.family(s["id"])  # both looks of a style share one list of places
    others = [h for h in history if h.get("reel_visual_style") in looks and h.get("topic")][-6:]
    if others:
        text += "\nEarlier Reels in this style (vary the setting, layout and camera): " + "; ".join(h["topic"] for h in others)
    places = recent_sets(looks, skip=outdir)
    if places:
        import ready_places
        rule = ("film in other places wherever the story allows" if ready_places.catalog(s["id"])
                else "never repeat the first 3")
        if chosen.get("place"):
            rule = "the place chosen above stays, whoever used it; for the others, " + rule
        text += (f"\nPlaces used by the latest Reels in this style, newest first ({rule}; "
                 "put a one-line description of yours in meta.json as \"set\"): " + " | ".join(places))
    return text


def recent_sets(style_ids, n=8, skip=None):
    """meta.json "set" lines of the latest Reels made in these styles (newest first), leaving out
    the folder being made now (`skip`)."""
    root = pathlib.Path(__file__).resolve().parent / "posts"
    skip = pathlib.Path(skip).resolve() if skip else None
    out = []
    for d in sorted(root.glob("20*_*"), reverse=True)[:120]:
        if skip and d.resolve() == skip:
            continue
        try:
            if json.loads((d / "style.json").read_text()).get("style") not in style_ids:
                continue
            m = json.loads((d / "meta.json").read_text())
        except Exception:
            continue
        if m.get("set"):
            out.append(str(m["set"])[:160])
        if len(out) >= n:
            break
    return out


def keep_art(paths=("reel_styles", "reel_helpers", "reel3d")):
    """Harish (2026-12-23): a Reel may change its camera and effects, never the art. The shared style files
    belong to every Reel, so on the bot's own machine any change a Reel made to them is undone."""
    if not os.environ.get("GITHUB_ACTIONS"):
        return []  # someone may be working on a style here
    changed = subprocess.run(["git", "diff", "--name-only", "--", *paths], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    changed = [c for c in changed if c and "/samples/" not in c]
    if changed:
        print("::warning::the Reel changed shared style files; put back: " + ", ".join(changed[:8]))
        subprocess.run(["git", "checkout", "--", *changed], cwd=ROOT, check=False)
    return changed


def direct(outdir, chosen, history, remake=None, feedback="", model="", minutes=None, resume=False):
    """Claude Code (with `model`) writes outdir/meta.json + scene.py in the chosen style, previewing
    and fixing it itself. resume = an earlier try's files are there: finish those. Returns meta or None."""
    import reels3d
    import styles
    s = reels3d.settings()
    style = chosen["style"]
    outdir = pathlib.Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    place = (chosen.get("place") or {}).get("id")  # picked on the Places page; the style's film check reads it here
    (outdir / "style.json").write_text(json.dumps({"style": style["id"], **({"place": place} if place else {})}))
    (outdir / "brief.md").write_text(brief(chosen, history, remake, outdir) + feedback)
    rel = outdir.relative_to(ROOT.resolve()).as_posix()
    try:
        helpers = styles.helpers_for(style["id"])
    except RuntimeError as e:
        print(f"::warning::{e}; no Blender Reel")
        return None
    helper_list = "\n".join(f"- {styles.rel(h['skill'])}: {h['description']}" for h in helpers) or "- (none)"
    restyle = bool(chosen.get("restyle"))
    own = """, and the brief's CAMERA AND EFFECTS part says what is yours to choose, what has
   worked and this Reel's camera test (the art and the render quality never change)"""
    filming = """plan the opening, the retention map, the places and shots ("film" in
   meta.json), then build {rel}/scene.py with film.Director (a striking but clear first second, about 4 genuinely
   different places, a varied shot list with a re-hook in the middle). `python reels_blender.py shots {rel}`
   shows the film check; fix every FAIL. The film helper adds the opening hook (3 hits in ~2.5 s); put the
   whoosh/boom/impact sounds and the hook-line slams on the FILM_HOOK times it prints.""".format(rel=rel)
    if chosen.get("recreate"):
        own = ""
        filming = f"""plan the trend's own shots, beat by beat ("film" in
   meta.json), then build {rel}/scene.py with film.Director(..., trend=True), which films the shots as you
   list them: no added opening, real hard cuts, one place is fine. `python reels_blender.py shots {rel}` shows
   the film check; fix every FAIL. The brief wins over the helpers wherever they differ."""
    prompt = f"""You are making today's Instagram Reel for RXT in Blender, in the visual style "{style['label']}".
Make visuals look better.

1. Read these helper skills. They decide what the Reel says, the rules, the brand and Blender know-how:
{helper_list}
2. Read the brief in {rel}/brief.md. {"It is a restyle: copy the earlier Reel's words and timing into" if restyle else "Invent the Reel and write"} {rel}/meta.json
   with its timeline and its voiceover (timeline.voice), as reel_styles/PIPELINE.md describes. Run
   `python reels_blender.py voice {rel}` to hear how long each spoken line takes, and time the on-screen text to it.
3. Read reel_styles/PIPELINE.md (how the scene must work), then the style skill {styles.rel(style['skill'])} and the
   files it points to in {styles.rel(style['dir'])}/. The style decides the look only; the cinematography helper
   decides how it is directed and filmed{own}: {filming}
4. Preview with `python reels_blender.py stills {rel}`, look at {rel}/stills/sheet.jpg and single frames, and keep
   fixing. Run the style's own tools with `python reels_blender.py run {rel} -- <args>`. Blender is slow here (about
   30-60 s a frame on CPU): preview a few frames at a time and leave time for the critic pass.
   Before you finish, write {rel}/critique.md (the "watch it like a viewer" pass) and fix until it passes.
   Last of all, after your final change, run `python reels_blender.py text {rel}` and fix until it prints
   TEXT_CHECK PASS: a Reel that fails it is not posted.
Do not render the full video and do not change any file outside {rel}/."""
    if resume:
        prompt = reels3d.continue_block(rel, "scene.py", minutes or s.get("claude_minutes", 35)) + prompt
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--max-turns", str(s.get("claude_max_turns", 80)),
           "--permission-mode", "acceptEdits",
           "--allowedTools", "Read,Write,Edit,Glob,Grep,Bash(python reels_blender.py stills:*),Bash(python3 reels_blender.py stills:*),"
                             "Bash(python reels_blender.py run:*),Bash(python3 reels_blender.py run:*),"
                             "Bash(python reels_blender.py voice:*),Bash(python3 reels_blender.py voice:*),"
                             "Bash(python reels_blender.py shots:*),Bash(python3 reels_blender.py shots:*),"
                             "Bash(python reels_blender.py text:*),Bash(python3 reels_blender.py text:*),Bash(ls:*),Bash(cat:*)"]
    if model:
        cmd += ["--model", model]
        if s.get("claude_fallback_model") and s["claude_fallback_model"] != model:
            cmd += ["--fallback-model", s["claude_fallback_model"]]
    if s.get("claude_effort"):
        cmd += ["--effort", s["claude_effort"]]
    ensure_blender()  # before the clock starts on Claude
    import ready_places
    missing = ready_places.usable(style["id"], place)
    if missing:
        print(f"::warning::the ready-made places of {style['name']} can't be used: {missing}; no Blender Reel")
        return None
    t0 = time.time()
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    # a Blender preview takes minutes (about 30-60 s a frame), past Claude Code's usual 2-minute command limit
    env.update(BASH_DEFAULT_TIMEOUT_MS="900000", BASH_MAX_TIMEOUT_MS="1800000")
    r = reels3d.run_claude(cmd, env, (minutes or s.get("claude_minutes", 35)) * 60, model)
    if r is None:
        print("::warning::Claude ran out of time directing the Blender Reel")
        return None
    print(f"Claude directed the Blender Reel in {time.time() - t0:.0f}s (exit {r.returncode})")
    try:
        res = json.loads(r.stdout)
        reels3d.log_usage(res, model, time.time() - t0)
        print("Claude:", str(res.get("result", ""))[:1500])
        if res.get("is_error"):
            print("::warning::Claude Code reported an error:", res.get("subtype"))
            import claude_limit
            claude_limit.note(res.get("result"))
    except Exception:
        print((r.stdout or "")[-1500:], (r.stderr or "")[-1500:])
    keep_art()
    if not (outdir / "scene.py").exists() or not (outdir / "meta.json").exists():
        print("::warning::Claude did not finish the Blender scene")
        return None
    try:
        meta = json.loads((outdir / "meta.json").read_text())
        assert meta.get("caption") and meta.get("topic") and meta.get("hook"), "meta.json needs topic, hook and caption"
        timeline(outdir)
    except Exception as e:
        print(f"::warning::meta.json is not usable: {e}")
        return None
    old = ((chosen.get("restyle") or {}).get("meta") or {}).get("caption")
    same = lambda a, b: " ".join(a.split()).lower()[:150] == " ".join(b.split()).lower()[:150]
    if old and same(old, meta["caption"]):
        # the publish step matches captions on their first 150 characters: an identical start would
        # let it mistake the earlier post for this one
        meta["caption"] = "Same story, new look. " + meta["caption"].lstrip()
        (outdir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    credit = ready_places.credits(style["id"], outdir / "scene.py")
    if credit and credit not in meta["caption"]:   # a ready-made place whose data asks for its source to be named
        meta["caption"] = meta["caption"].rstrip() + "\n\n" + credit
        (outdir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    if place and place not in ready_places.named(outdir / "scene.py", ready_places.catalog(style["id"])):
        raise reels3d.Rejected(f"- scene.py never films in `{place}`, the place that was picked by hand for this Reel: film it there, as the brief says")
    film = film_check(outdir)
    if film:
        # visual only: the Reel still renders (a camera rule never costs a Reel), but the run says so
        print("::warning::film check: " + film)
    bad = text_check(outdir)
    if bad:
        raise reels3d.Rejected(text_problems(bad, outdir.relative_to(ROOT.resolve()).as_posix()))
    return meta


def film_check(folder):
    """The cinematography helper's check (film.json, written whenever scene.py runs film.Director).
    Returns a problem line, or "" when it passed."""
    p = pathlib.Path(folder) / "film.json"
    if not p.exists():
        return "scene.py does not use film.Director (one place, one camera)"
    try:
        f = json.loads(p.read_text())
    except Exception as e:
        return f"film.json unreadable: {e}"
    return "" if f.get("check") == "PASS" else "; ".join(f.get("problems") or ["FAIL"])


def shots(folder):
    """Prints the shot list and film check from the last run of scene.py."""
    p = pathlib.Path(folder) / "film.json"
    if not p.exists():
        print("No film.json yet: scene.py must use film.Director and call D.finish(); run stills or run first.")
        return
    f = json.loads(p.read_text())
    print("Places: " + ", ".join(f"{n} {v['seconds']}s" for n, v in f["places"].items()))
    for s in f["shots"]:
        print(f"  {s['t0']:5.1f}-{s['t1']:5.1f}s  {s['place']:<14} {s['size']:<12} {s['angle']:<5} {s['move']:<22} "
              f"in:{s['into']:<11} {s['lens']:.0f}mm f/{s['fstop']}  {s.get('note') or ''}")
    if f.get("hook"):
        print("FILM_HOOK hits at " + ", ".join(f"{h:.2f}s" for h in f["hook"]) + " (sounds and hook-line slams go here)")
    print("FILM_CHECK " + f["check"] + "".join("\n  - " + x for x in f["problems"]))


def text_check(folder):
    """Every string the scene puts on screen through a text call (`.text(...)`, `.counter(...)`) must
    be written literally in scene.py and appear in meta.json, because only meta.json goes through the
    money-claims check. Returns the problems (empty = fine)."""
    import ast
    import re
    folder = pathlib.Path(folder)
    meta = json.loads((folder / "meta.json").read_text())
    texts, exact, nums = [], [], []

    def walk(v):   # every string in meta.json except the timeline, decoded
        if isinstance(v, str):
            texts.append(v)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            exact.append(str(v))                  # exact, for .text()
            nums.append(str(int(round(v))))       # rounded, for .counter() only
        elif isinstance(v, dict):
            for k, x in v.items():
                if k != "timeline":
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(meta)
    norm = lambda t: re.sub(r"\s+", " ", t).strip().lower()
    words = "\n".join(norm(t) for t in texts)
    exact = {norm(t) for t in exact}   # a bare number in meta matches only that whole number
    digits = "\n".join([re.sub(r"\D", "", t) for t in texts] + nums)
    try:
        tree = ast.parse((folder / "scene.py").read_text())
    except SyntaxError as e:
        return [f"scene.py does not parse: {e}"]
    bad = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        name = node.func.attr
        if name == "text" and node.args:
            a = node.args[0]
            if not (isinstance(a, ast.Constant) and isinstance(a.value, str)):
                bad.append(f"line {node.lineno}: text must be a plain string")
            elif norm(a.value) not in words and norm(a.value) not in exact:
                bad.append(f"line {node.lineno}: {a.value!r}")
        elif name == "counter" and len(node.args) >= 2:
            for a in node.args[:2]:
                if not (isinstance(a, ast.Constant) and isinstance(a.value, (int, float))):
                    bad.append(f"line {node.lineno}: counter values must be plain numbers")
                elif a.value and str(int(round(a.value))) not in digits:
                    bad.append(f"line {node.lineno}: number {a.value} is not in meta.json")
    return bad


def text_problems(bad, rel):
    """What Claude is told when text_check fails."""
    return ("On-screen text in scene.py that the money-claims check can't see (it only reads meta.json):\n"
            + "\n".join(f"- {b}" for b in bad)
            + "\nWrite the words themselves inside every `.text(...)` call (and the numbers in `.counter(...)`): no variable, "
              "f-string, loop or helper function that passes them on. The same words must be in meta.json, word for word. "
              f"`python reels_blender.py text {rel}` must print TEXT_CHECK PASS.")


def text_cli(folder):
    """Prints the text check, so Claude can fix it before it finishes."""
    folder = pathlib.Path(folder)
    missing = [n for n in ("scene.py", "meta.json") if not (folder / n).exists()]
    if missing:
        print(f"TEXT_CHECK FAIL\nnot written yet: {', '.join(missing)}")
        return
    try:
        bad = text_check(folder)
    except ValueError as e:
        print(f"TEXT_CHECK FAIL\nmeta.json is not valid JSON: {e}")
        return
    import series
    episode = series.check(folder)
    if episode:
        print("TEXT_CHECK FAIL\nThe episode's number, score or next race:\n" + "\n".join(f"- {b}" for b in episode))
    if bad:
        print("TEXT_CHECK FAIL\n" + text_problems(bad, folder.as_posix()))
    if not (bad or episode):
        print("TEXT_CHECK PASS")


def build(history, chosen, ask, outdir, remake=None):
    """Same steps as the web 3D Reels (model choice, retry, compliance), in Blender."""
    import reels3d
    return reels3d.build(history, chosen, ask, outdir, remake, director=direct, scene_name="scene.py",
                         renderer=lambda out, late: {**render(out), "style": chosen["style"]["id"]})


# ---------------------------------------------------------------- command line

def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd, rest = argv[0], argv[1:]
    if cmd == "setup":
        print(ensure_blender())
    elif cmd == "stills":
        stills(rest[0], [int(x) for x in rest[1:]] or None)
    elif cmd == "run":
        args = rest[1:]
        if args and args[0] == "--":
            args = args[1:]
        run_scene(rest[0], args)
    elif cmd == "render":
        render(rest[0], rest[1] if len(rest) > 1 else None)
    elif cmd == "shots":
        shots(rest[0])
    elif cmd == "text":
        text_cli(rest[0])
    elif cmd == "voice":
        import voice
        voice.check(rest[0])
    elif cmd == "frames":
        frames_cli(rest[0], int(rest[1]), int(rest[2]), rest[3])
    else:
        sys.exit(f"unknown command {cmd!r}; see python reels_blender.py --help")


if __name__ == "__main__":
    main(sys.argv[1:])
