"""3D Reels directed by Claude: every Reel is a brand-new Three.js scene, written from scratch.

How a Reel is made in the calendar's Reel slot (config.json "reels", style "claude3d"):
  1. main.make_reel plans the post as usual (content type, topic area, trends, promo rules)
  2. Claude Code runs headless on GitHub Actions with Harish's Claude subscription
     (secret CLAUDE_CODE_OAUTH_TOKEN, made with `claude setup-token`). It reads
     reel3d/DIRECTOR.md, picks a trend format and idea, writes posts/<run>/scene.js (a scene
     module built on the toolbox in reel3d/kit.js), previews it with `python reels3d.py stills`,
     looks at the frames, fixes what is off, and writes posts/<run>/meta.json
  3. this file renders the scene frame by frame in headless Chromium (WebGL), makes music and
     sound effects that hit on the scene's events, and encodes a 1080x1920 MP4 for Instagram.
     The frames are rendered in parallel: two browsers on this machine plus a few helper GitHub
     machines (render_farm.py, workflow render-part.yml), joined into one encode in order
  4. a compliance check (Gemini, the same Rules as every post) reads the on-screen text, the voiceover and the caption
  5. if the best model's attempt fails for any reason, the lighter model (Sonnet) tries again;
     only if both fail (or there's no login, or the weekly budget is spent) does the slot post a
     carousel instead. Gemini never makes Reels (Harish, 2026-11-30)

Commands (run from the repo root):
  python reels3d.py stills <scene.js|story.json> [t1 t2 ...]   frames + sheet.jpg next to the scene
  python reels3d.py render <scene.js|story.json> [out.mp4]     the finished video
  python reels3d.py frames <scene.js> <start> <end> <blur> <dir> <browsers>   frames only (a helper machine)
  python reels3d.py sample                                     renders the sample story to previews/
"""
import functools
import http.server
import itertools
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import threading
import time
import concurrent.futures as cf
import multiprocessing as mp
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
KIT = ROOT / "reel3d"
W, H, FPS, SR = 1080, 1920, 30, 48000
# Harish (2026-12-20): no bitrate cap. Reels are made at full crf 18 quality; only a video that
# Instagram refuses is made smaller (reels.shrink, just enough to fit), then sent once more.
# (2026-12-19 fix 1 had capped every Reel at 12 Mbps.) reels_blender.py uses the same list.
VIDEO_CAP = []
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


# ---------------------------------------------------------------- headless studio

class Studio:
    """The scene open in headless Chromium: boot() once, then shot(t) for any time t."""

    def __init__(self, scene):
        self.scene = pathlib.Path(scene).resolve()
        rel = self.scene.relative_to(ROOT.resolve()).as_posix()
        kind = "story" if self.scene.suffix == ".json" else "scene"
        handler = functools.partial(_Quiet, directory=str(ROOT))
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_port}/reel3d/studio.html?{kind}=/{rel}&v={time.time():.0f}"
        self.errors = []

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None, args=GL_ARGS)
        self.page = self.browser.new_page(viewport={"width": W, "height": H})
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and "favicon" not in m.text and self.errors.append(m.text))
        self.page.goto(self.url)
        self.page.wait_for_function("window.READY === true", timeout=180000)
        try:
            self.info = self.page.evaluate("boot()")
        except Exception as e:
            raise RuntimeError(f"the scene did not start: {e}\n" + "\n".join(self.errors[-5:]))
        return self

    def shot(self, t, **kw):
        self.page.evaluate(f"renderAt({t:.4f})")
        return self.page.screenshot(**kw)

    def __exit__(self, *a):
        self.browser.close()
        self.pw.stop()
        self.srv.shutdown()


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def ensure_kit():
    """three.js for the studio (installed once per run; node_modules is not in git)."""
    if not (KIT / "node_modules" / "three" / "build" / "three.module.js").exists():
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=KIT, check=True)


def stills(scene, times=None, out=None):
    """Frames at the given times (default: 12 across the video) + one contact sheet, so a
    director (Claude) can look at the whole Reel in one image. Returns (info, sheet path)."""
    from PIL import Image
    ensure_kit()
    scene = pathlib.Path(scene)
    out = pathlib.Path(out or scene.parent / "stills")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    with Studio(scene) as st:
        info = st.info
        d = info["duration"]
        ts = [float(x) for x in times] if times else [round(d * (i + .5) / 12, 2) for i in range(12)]
        files = []
        for t in ts:
            f = out / f"t{t:06.2f}.jpg"
            st.shot(min(t, d - .01), path=str(f), type="jpeg", quality=82)
            files.append(f)
        errors = st.errors
    cols = min(6, len(files))
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * 640), "white")
    for i, f in enumerate(files):
        sheet.paste(Image.open(f).resize((360, 640)), ((i % cols) * 360, (i // cols) * 640))
    sheet.save(out / "sheet.jpg", quality=85)
    print(json.dumps({"duration": info["duration"], "events": len(info["events"]), "cuts": info.get("cuts"),
                      "frames": [f.name for f in files], "sheet": str(out / "sheet.jpg"), "errors": errors[-8:]}, indent=1))
    return info, out / "sheet.jpg"


def tile(files, out, cols, w=216, h=384, labels=None):
    """Contact sheet of frames, optionally with a time label on each."""
    from PIL import Image, ImageDraw
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), "white")
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(Image.open(f).convert("RGB").resize((w, h)), (x, y))
        if labels:
            d.rectangle([x, y, x + 54, y + 20], fill="black")
            d.text((x + 4, y + 4), labels[i], fill="white")
    sheet.save(out, quality=84)
    return out


def review(scene, out=None):
    """The director's 'watch it' pass: the hook frame by frame (every 0.2 s for 3 s) and the
    whole Reel every 0.5 s, as two labelled sheets (hook.jpg, film.jpg). Motion, pacing and
    dead spots show up here in a way 12 stills can't."""
    ensure_kit()
    scene = pathlib.Path(scene)
    out = pathlib.Path(out or scene.parent / "review")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    with Studio(scene) as st:
        d = st.info["duration"]
        hook_t = [round(i * .2, 2) for i in range(16)]
        film_t = [round(i * .5, 2) for i in range(int(d / .5) + 1) if i * .5 < d]
        shots = {}
        for t in sorted(set(hook_t + film_t)):
            f = out / f"f{t:06.2f}.jpg"
            st.shot(min(t, d - .01), path=str(f), type="jpeg", quality=70)
            shots[t] = f
        errors = st.errors
    tile([shots[t] for t in hook_t], out / "hook.jpg", 8, labels=[f"{t:.1f}s" for t in hook_t])
    tile([shots[t] for t in film_t], out / "film.jpg", 10, labels=[f"{t:.1f}s" for t in film_t])
    for f in shots.values():
        f.unlink()
    print(json.dumps({"duration": d, "hook": str(out / "hook.jpg"), "film": str(out / "film.jpg"), "errors": errors[-8:]}, indent=1))
    return out


# ---------------------------------------------------------------- music and sound effects

def _hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def music(seconds, bpm, seed, style=None):
    """An upbeat, royalty-free loop made from scratch, locked to the scene's tempo so cuts land on
    the beat. Styles: 'bounce' (four-on-the-floor pop/house) or 'trap' (half-time 808s and hat rolls)."""
    rng = np.random.default_rng(seed)
    style = style or rng.choice(["bounce", "bounce", "trap"])
    n = int(seconds * SR)
    beat = 60 / bpm
    out = np.zeros(n)
    root = int(rng.choice([45, 47, 48, 50, 52]))
    prog = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 5, 9, 7], [0, 3, 8, 10]][rng.integers(4)]
    minor = prog == [0, 3, 8, 10]

    def add(x, t, g=1.0):
        i = int(t * SR)
        if i >= n or i < 0:
            return
        x = x[:n - i]
        out[i:i + len(x)] += x * g

    def kick():
        L = int(.32 * SR); t = np.arange(L) / SR
        return np.sin(2 * np.pi * np.cumsum(42 + 130 * np.exp(-t * 32)) / SR) * np.exp(-t * 8)

    def hat(open_=False):
        L = int((.18 if open_ else .05) * SR); x = rng.standard_normal(L)
        x = x - np.convolve(x, np.ones(3) / 3, "same")
        return x * np.exp(-np.arange(L) / SR * (18 if open_ else 75)) * .3

    def clap():
        L = int(.22 * SR); x = rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 22)
        return np.convolve(x, np.ones(6) / 6, "same") * .5

    def pluck(m, d=.28):
        L = int(d * SR); t = np.arange(L) / SR; f = _hz(m)
        return (np.sign(np.sin(2 * np.pi * f * t)) * .3 + np.sin(2 * np.pi * f * t)) * np.exp(-t * 11)

    def sub(m, d):
        L = int(d * SR); t = np.arange(L) / SR
        f = _hz(m) * (1 + .5 * np.exp(-t * 25))
        return np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.minimum(1, (d - t) / .05) * .6

    bar = 4 * beat
    k = 0
    while k * bar < seconds:
        t0 = k * bar
        deg = prog[k % 4]
        third = 3 if (minor or deg in (9, 2, 4)) else 4
        chord = [root + 12 + deg, root + 12 + deg + third, root + 19 + deg]
        intro = t0 < bar * .99  # first bar: lighter, so the hook's impact hits harder
        for b in range(4):
            tb = t0 + b * beat
            if style == "bounce":
                if not intro or b >= 2:
                    add(kick(), tb, .9)
                add(hat(), tb + beat / 2, .55)
                if b % 2 == 1:
                    add(clap(), tb, .55)
                add(sub(root + deg - 12, beat * .45), tb + beat / 2, .55)
            else:  # trap: kick on 1 and the "and" of 3, snare on 3, rolling hats
                if b == 0 or (b == 2 and not intro):
                    add(kick(), tb, .95)
                if b == 2:
                    add(clap(), tb, .7)
                rolls = 4 if (b == 3 and k % 2) else 2
                for r in range(rolls):
                    add(hat(), tb + r * beat / rolls, .45)
                if b in (0, 2):
                    add(sub(root + deg - 12, beat * 1.6), tb, .7)
        for j in range(8):  # plucky chord arpeggio on eighths
            if not intro or j >= 4:
                add(pluck(chord[[0, 1, 2, 1, 0, 2, 1, 2][j]] + 12), t0 + j * beat / 2, .12)
        L = int(bar * SR)
        tt = np.arange(L) / SR
        pad = sum(np.sin(2 * np.pi * _hz(m) * tt) + .3 * np.sin(2 * np.pi * _hz(m) * 1.004 * tt) for m in chord)
        add(pad * np.minimum(1, tt / .3) * np.minimum(1, (bar - tt) / .2), t0, .03)
        k += 1
    t = np.arange(n) / SR
    out *= np.minimum(1, t / .05) * np.minimum(1, (seconds - t) / .6)
    return out / (np.abs(out).max() + 1e-9), style


def sfx(kind, rng, length=1.0):
    t = lambda L: np.arange(L) / SR  # noqa: E731
    if kind == "whoosh":
        L = int(.45 * SR); x = rng.standard_normal(L); y = np.zeros(L); v = 0.0
        for i in range(L):
            a = .02 + .3 * np.sin(np.pi * i / L) ** 2
            v += a * (x[i] - v); y[i] = v
        return y * np.sin(np.pi * t(L) / (L / SR)) ** 2 * 1.4
    if kind in ("impact", "boom", "reveal"):
        L = int(.9 * SR); tl = t(L)
        body = np.sin(2 * np.pi * np.cumsum(38 + 110 * np.exp(-tl * 18)) / SR) * np.exp(-tl * 4.5)
        crack = rng.standard_normal(L) * np.exp(-tl * 30) * .5
        x = body + crack
        if kind == "reveal":
            for f in (1568, 2093, 2637):
                x += .25 * np.sin(2 * np.pi * f * tl) * np.exp(-tl * 4)
        return x * (.9 if kind == "boom" else 1)
    if kind == "boing":
        L = int(.45 * SR); tl = t(L)
        f = 180 + 260 * np.sin(tl * 28) * np.exp(-tl * 6)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tl * 6) * .7
    if kind == "pop":
        L = int(.12 * SR); tl = t(L)
        return np.sin(2 * np.pi * np.cumsum(1100 - 5000 * tl) / SR) * np.exp(-tl * 38) * .8
    if kind in ("clink", "cash"):
        L = int(.4 * SR); tl = t(L); f0 = 2200 + rng.random() * 900
        x = sum(np.sin(2 * np.pi * f0 * r * tl) * np.exp(-tl * (16 + r * 6)) for r in (1, 1.51, 2.33, 3.1)) * .35
        if kind == "cash":
            x = x + .4 * np.sin(2 * np.pi * 2637 * tl) * np.exp(-tl * 5)
        return x
    if kind == "ding":
        L = int(.9 * SR); tl = t(L)
        return (np.sin(2 * np.pi * 1318.5 * tl) + .5 * np.sin(2 * np.pi * 1975.5 * tl)) * np.exp(-tl * 5) * .5
    if kind == "buzz":
        L = int(.5 * SR); tl = t(L)
        gate = (np.sin(2 * np.pi * 9 * tl) > -.2).astype(float)
        return np.sign(np.sin(2 * np.pi * 155 * tl)) * gate * np.exp(-tl * 2) * .25
    if kind == "tick":
        L = int(.05 * SR); return rng.standard_normal(L) * np.exp(-t(L) * 160) * .9
    if kind == "thunk":
        L = int(.25 * SR); tl = t(L)
        return np.sin(2 * np.pi * np.cumsum(120 + 200 * np.exp(-tl * 40)) / SR) * np.exp(-tl * 18)
    if kind == "riser":
        L = int(max(.3, length) * SR); tl = t(L); x = rng.standard_normal(L)
        x = np.convolve(x, np.ones(10) / 10, "same") + .3 * np.sin(2 * np.pi * np.cumsum(200 + 1400 * (tl / tl[-1]) ** 2) / SR)
        return x * (tl / tl[-1]) ** 2 * .6
    if kind == "sad":  # wah-wah-wah-waaah
        out = []
        for i, m in enumerate([63, 62, 61, 60]):
            L = int((.28 if i < 3 else .8) * SR); tl = t(L)
            f = _hz(m - 12) * (1 + .02 * np.sin(2 * np.pi * 6 * tl) * (i == 3))
            out.append(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f * np.ones(L)) / SR)) * np.minimum(1, tl / .03) * np.exp(-tl * 1.5) * .35)
        return np.concatenate(out)
    if kind == "scratch":
        L = int(.35 * SR); tl = t(L); x = rng.standard_normal(L)
        return np.convolve(x, np.ones(5) / 5, "same") * np.abs(np.sin(2 * np.pi * 7 * tl)) * .7
    return np.zeros(1)


def soundtrack(info, seed, out):
    """Music (Harish's own tracks from the music library, music_library.py; the generated beat at the
    scene's tempo only if none can be used) plus sound effects on every event; the music dips right
    before a reveal so the hit lands."""
    import music_library
    d = info["duration"]
    n = int(d * SR)
    rng = np.random.default_rng(seed)
    bed, name = music_library.bed(info, seed, SR, pathlib.Path(out).parent)
    if bed is None:
        bed, style = music(d, info.get("bpm") or 120, seed, (info.get("music") or {}).get("style"))
        name = f"generated ({style}, {info.get('bpm') or 120} bpm)"
    bed = bed[:n] if len(bed) >= n else np.pad(bed, (0, n - len(bed)))
    gain = np.full(n, .55)
    fx = np.zeros(n)
    for e in info["events"]:
        k = e.get("kind")
        x = sfx(k, rng, float(e.get("len", 1)))
        i = int(float(e["t"]) * SR)
        if k == "riser":
            i = max(0, i)
        if 0 <= i < n:
            x = x[:n - i]
            fx[i:i + len(x)] += x * float(e.get("gain", 1)) * .8
        if k in ("reveal", "drop"):
            a, b = max(0, i - int(.4 * SR)), i
            gain[a:b] = np.minimum(gain[a:b], .12)
    mix = bed * gain + fx
    mix = np.tanh(mix * 1.1) * .9
    # Voiceover (voice.py, Harish 2026-12-08): the music and effects dip gently under the voice.
    import voice
    said, env, report = voice.narration(info, SR)
    if said is not None:
        mix = mix * (1 - env * (1 - voice.DUCK)) + said
        peak = float(np.abs(mix).max())
        if peak > .97:
            mix = mix * (.97 / peak)
        name = f"{name} + voice ({report['lines']} lines)"
    write_wav(mix, out)
    if trend_has_sound(pathlib.Path(out).parent):  # Instagram adds the trend's recording itself (trend_sound.py)
        clean = np.tanh(fx * 1.1) * .9
        if said is not None:
            clean = clean * (1 - env * (1 - voice.DUCK)) + said
        no_music(clean * min(1, .97 / max(1e-6, float(np.abs(clean).max()))), pathlib.Path(out).parent)
    return name


def write_wav(mix, out):
    import wave
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(np.stack([mix, mix], 1), -1, 1) * 32767).astype("<i2").tobytes())


def trend_has_sound(folder):
    try:
        return bool((json.loads((folder / "viral.json").read_text()).get("study") or {}).get("sound"))
    except (OSError, ValueError, AttributeError):
        return False


def no_music(mix, folder):
    """The voice and sound effects alone, small enough to keep in git with the Reel."""
    import trend_sound
    wav = folder / "clean.wav"
    write_wav(mix, wav)
    try:
        level = ["-af", loudness_filter(wav)] if float(np.abs(mix).max()) > .01 else []  # silence has no loudness
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), *level, "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        str(folder / trend_sound.CLEAN)], check=True)
    except Exception as e:  # the Reel then simply keeps our own music
        print(f"::warning::No version without music ({e})")
    finally:
        wav.unlink(missing_ok=True)


def loudness_filter(wav, target=-16):
    """Two-pass loudnorm in linear mode: the whole mix is turned up or down by one fixed amount,
    so the voice and music never pump or swell (Harish 2026-12-08: not too loud, flows nicely).
    Falls back to the one-pass filter if the measuring pass fails."""
    base = f"loudnorm=I={target}:TP=-2:LRA=11"
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", base + ":print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True, timeout=120)
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        return (f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except Exception as e:
        print(f"  loudness: one-pass ({e})", flush=True)
        return base


# ---------------------------------------------------------------- render

def render(scene, video, seed=None, blur=None):
    """scene.js / story.json -> 1080x1920 30 fps H.264 MP4 with music and effects (+ cover.jpg).
    blur = sub-frames averaged per frame over a 180-degree shutter (real motion blur)."""
    ensure_kit()
    if blur is None:
        try:
            blur = int(settings().get("motion_blur", 1))
        except Exception:
            blur = 1
    blur = max(1, blur)
    video = pathlib.Path(video)
    video.parent.mkdir(parents=True, exist_ok=True)
    seed = seed if seed is not None else random.randrange(1 << 30)
    t0 = time.time()
    with Studio(scene) as st:
        info = st.info
        d = float(info["duration"])
        assert 5 <= d <= 75, f"a {d:.1f}s Reel is too short or too long"
        audio = video.with_name("mix.wav")
        track = soundtrack(info, seed, audio)
        enc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
             "-i", str(audio), "-map", "0:v", "-map", "1:a",
             "-c:v", "libx264", "-preset", os.environ.get("X264_PRESET", "medium"), "-crf", "18", *VIDEO_CAP, "-pix_fmt", "yuv420p",
             "-profile:v", "high", "-level", "4.1", "-r", str(FPS), "-g", str(FPS * 2),
             "-af", loudness_filter(audio), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", "-shortest", str(video)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        cover_t = min(float(info.get("cover", .6)), d - .1)
        frames = int(round(d * FPS))
        errors = list(st.errors)
        try:  # the shot list (reel3d/cine.js), so camera and effects learning covers web 3D Reels too
            film = st.page.evaluate("globalThis.RXT_FILM ? globalThis.RXT_FILM() : null")
            if film:
                pathlib.Path(scene).with_name("film.json").write_text(json.dumps(film, indent=1))
        except Exception as e:
            print(f"::warning::no camera record for this Reel: {e}")
    # Harish (2026-12-02): rendering took 70 of a 100-minute run, so the frames are now made in
    # parallel: several browsers on this machine, plus helper machines (render_farm.py) for the
    # later part of the Reel. Every piece starts PREROLL frames early (thrown away) so it matches
    # one straight-through render, and every frame goes into the same single encode in order.
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="reel3d-"))
    browsers = render_browsers()
    machines = render_machines() if frames >= 240 else 1
    parts = split(frames, machines, lead=1.4)  # this machine skips the helpers' ~4 min of setup
    farm = None
    pool = cf.ProcessPoolExecutor(browsers, mp_context=mp.get_context("spawn"))
    jobs = []

    def local(a, b):
        for x, y in split(b - a, min(browsers, max(1, (b - a) // 40))):
            jobs.append(pool.submit(render_frames, str(scene), a + x, a + y, blur, str(tmp)))

    try:
        local(*parts[0])
        if len(parts) > 1:
            import render_farm
            farm = render_farm.Farm(scene, dict(enumerate(parts[1:], 1)), blur, browsers, tmp, lambda k, a, b: local(a, b))
            if not farm.start():
                farm = None
                for a, b in parts[1:]:
                    local(a, b)
        print(f"  rendering {frames} frames: {browsers} browsers here" + (f" + {len(parts) - 1} helper machines" if farm else ""), flush=True)
        for f in range(frames):
            fp = tmp / f"{f:05d}.jpg"
            waited = time.time()
            while not fp.exists():
                bad = [j for j in jobs if j.done() and j.exception()]
                if bad:
                    raise RuntimeError(f"a render browser failed: {bad[0].exception()}")
                if time.time() - waited > 50 * 60:
                    raise RuntimeError(f"frame {f} never arrived")
                time.sleep(.05)
            shot = fp.read_bytes()
            fp.unlink()
            enc.stdin.write(shot)
            if abs(f / FPS - cover_t) < .5 / FPS:
                video.with_name("cover.jpg").write_bytes(shot)
            if f % 150 == 0:
                print(f"  frame {f}/{frames} ({time.time() - t0:.0f}s)", flush=True)
        errors += [e for j in jobs if j.done() and not j.exception() for e in j.result()]
    except BaseException:
        enc.kill()
        for p in list((getattr(pool, "_processes", None) or {}).values()):
            p.terminate()  # stop browsers still rendering, before a retry renders again
        raise
    finally:
        if farm:
            farm.close()
        pool.shutdown(wait=False, cancel_futures=True)
        shutil.rmtree(tmp, ignore_errors=True)
    enc.stdin.close()
    err = enc.stderr.read().decode()
    if enc.wait():
        raise RuntimeError("ffmpeg failed: " + err[-800:])
    audio.unlink(missing_ok=True)
    if errors:
        print("Scene console errors:", errors[-5:])
    print(f"Rendered {video} ({d:.1f}s, {video.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f}s)")
    return {"duration": round(d, 1), "music": track, "cover_ms": int(cover_t * 1000), "seed": seed,
            "events": len(info["events"]), "cuts": info.get("cuts") or [], "engine": "reel3d"}


PREROLL = 15  # frames rendered and thrown away before each piece (Chromium keeps a little state between frames)


def split(n, k, lead=1.0, work=None):
    """[0, n) into k contiguous (start, end) pieces; the first is `lead` times the size of the others.
    work: how long each frame takes compared with the others (all the same if not given); every piece then gets
    the same amount of work instead of the same number of frames."""
    k = max(1, min(k, n))
    w = [lead] + [1.0] * (k - 1)
    cuts = [0]
    for i in range(1, k):
        cuts.append(int(round(n * sum(w[:i]) / sum(w))))
    if work:
        done = [0.0, *itertools.accumulate(work)]
        cuts = [min(range(n + 1), key=lambda f: abs(done[f] - done[n] * sum(w[:i]) / sum(w))) for i in range(k)]
    cuts.append(n)
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if b > a]


def _setting(env, key, default):
    try:
        v = os.environ.get(env) or settings().get(key, default)
    except Exception:
        v = default
    return int(v)


def render_browsers():
    """Browsers rendering at once on one machine. SwiftShader already spreads one browser over
    the cores; a second one fills the gaps (screenshots, JPEG work) and was ~1.2x faster on 4 cores."""
    return max(1, min(_setting("RENDER_BROWSERS", "render_browsers", 2), (os.cpu_count() or 2), 6))


def render_machines():
    """This machine + helpers (only inside GitHub Actions; render_farm.py)."""
    import render_farm
    return max(1, min(_setting("RENDER_MACHINES", "render_machines", 16), 16)) if render_farm.available() else 1


def render_frames(scene, start, end, blur, tmp, preroll=PREROLL):
    """Worker process: frames [start, end) to tmp/NNNNN.jpg (written atomically), starting
    `preroll` frames early so the result matches a render that ran straight through."""
    tmp = pathlib.Path(tmp)
    with Studio(scene) as st:
        for f in range(max(0, start - preroll), end):
            shot = st.shot(f / FPS, type="jpeg", quality=92) if blur == 1 else _blurred(st, f / FPS, blur)
            if f < start:
                continue
            part = tmp / f"{f:05d}.part"
            part.write_bytes(shot)
            part.rename(tmp / f"{f:05d}.jpg")
        return st.errors[-5:]


def frames_cli(scene, start, end, blur, out, browsers):
    """A helper machine's job (render-part.yml): frames [start, end) to out/ with several browsers."""
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ensure_kit()
    t0 = time.time()
    pieces = split(end - start, min(browsers, max(1, (end - start) // 40)))
    with cf.ProcessPoolExecutor(len(pieces), mp_context=mp.get_context("spawn")) as pool:
        for j in [pool.submit(render_frames, scene, start + a, start + b, blur, str(out)) for a, b in pieces]:
            j.result()
    got = len(list(out.glob("*.jpg")))
    assert got == end - start, f"rendered {got} of {end - start} frames"
    print(f"Rendered frames {start}-{end - 1} with {len(pieces)} browsers in {time.time() - t0:.0f}s")


def _blurred(st, t, n, shutter=.5):
    """Average n sub-frames spread over the shutter (centred on t) into one JPEG."""
    import io
    import numpy as np
    from PIL import Image
    acc = None
    for k in range(n):
        tt = max(0.0, t + (k / (n - 1) - .5) * shutter / FPS) if n > 1 else t
        img = np.asarray(Image.open(io.BytesIO(st.shot(tt, type="jpeg", quality=95))), dtype=np.float32)
        acc = img if acc is None else acc + img
    out = io.BytesIO()
    Image.fromarray((acc / n).round().astype(np.uint8)).save(out, "JPEG", quality=92)
    return out.getvalue()


# ---------------------------------------------------------------- Claude as director

def settings():
    import reels
    return reels.settings()


def brief(chosen, history, remake=None):
    """What this Reel should be about, from the same planning as every other post."""
    if chosen.get("recreate"):  # the Viral Trend genre: the trend is the brief
        import viral
        return viral.brief(chosen, history)
    import learning
    lines = [f"Brand: {CFG['brand']} ({CFG['handle']}). Audience and business: {CFG['niche']}",
             f"Voice: {CFG.get('voice', '')}",
             f"RULES (always win): {CFG.get('rules', '')}"]
    if not chosen.get("restyle"):  # a remake in another style keeps its words, timing and ending
        import reels
        gid = (chosen.get("genre") or {}).get("id")
        lines += [reels.length_block(gid), reels.ending_block(gid)]
    if chosen.get("spare"):
        lines.append("THIS REEL IS A SPARE: it may go out on any day in the next 3 weeks, so nothing in it may be tied to "
                     "a date, season, festival, month, exam, match or anything in the news.")
    invent, sequel = chosen.get("invent"), chosen.get("sequel")
    if sequel:
        lines.append(
            f"THIS REEL IS A SEQUEL of our Reel that won on views ({sequel['views']} views; a typical Reel gets "
            f"~{sequel['typical']}): {sequel.get('permalink')}\nIts caption: {sequel.get('caption', '')!r}\n"
            "Keep what made it work"
            " (but no live ₹ counter, two-friends comparison or guess-the-number), and make it new: new characters, new numbers, new setting and a "
            "fresh look, so it feels like part 2, not a copy. If it is one of the Reels in reel3d/reference/, "
            "study that one closely.")
    elif invent and chosen.get("genre"):
        import genres
        lines.append("INVENT THIS REEL'S IDEA YOURSELF, inside the genre below: an original concept of your own, "
                     "from scratch. There is no idea list to pick from and nothing to copy.\n"
                     + genres.prompt_block(chosen["genre"], history))
        if chosen.get("follow_up"):
            from intel import hits
            lines.append(hits.prompt_block(chosen["follow_up"]))
    elif invent:
        lines.append("INVENT THIS REEL'S IDEA YOURSELF: an original concept of your own, from scratch. There is no "
                     "idea list to pick from and nothing to copy. Make it clearly different in story, structure and "
                     "look from the recent Reels below.")
    else:
        lines.append(f"Content type: {chosen.get('content_type') or chosen.get('angle')}; topic area: "
                     f"{chosen.get('topic_area')}; hook style: {chosen.get('hook_style')}")
    # Harish (2026-12-13): Reels never get news or search trends; Instagram formats come from intel/
    if chosen.get("promo_angle"):
        import promo
        lines.append("This is a PROMOTIONAL Reel about RXT itself. " + promo.prompt_block(chosen["promo_angle"], 7).split("FORMAT:")[0]
                     + "\nOnly claim what is in this list of facts: " + json.dumps(CFG.get("promotional", {}).get("facts", [])))
    if illustration_ok(chosen):
        lines.append("ALLOWED in this Reel, as the one exception to 'never imply returns': growth at a clearly "
                     "labelled ASSUMED yearly rate (say 'at an assumed 12% a year'), computed in code, with this "
                     "line on screen while the numbers show: 'Illustration at an assumed X% yearly return. Real "
                     "returns vary and aren't guaranteed.' Never name a product, never say it is expected or certain. "
                     "Plain-saving maths is still great; use growth only when the story needs it.")
    if chosen.get("place"):  # "Make a Reel here" on the Places page (Harish, 2026-12-30)
        import ready_places
        lines.append(ready_places.brief(chosen["place"]))
    if chosen.get("hook_contest"):
        from intel import hooks
        lines.append(hooks.prompt_block(chosen["hook_contest"]))
    if chosen.get("opening") == "original":  # Harish (2026-12-28): half of the Reels open on our own hook
        from intel import openings
        lines.append(openings.BLOCK)
    if chosen.get("viral"):  # Harish (2026-12-23): the actual viral hook, not a vague idea of it
        try:
            from intel import discover, hooks
            won = (chosen.get("hook_contest") or {}).get("winner") or {}
            lines.append(discover.prompt_block(chosen["viral"], won.get("trend"), (chosen.get("genre") or {}).get("id") in hooks.OWN_OPENING))
        except Exception as e:  # never cost a Reel its brief
            print(f"::warning::viral trend block unavailable: {e}")
    if chosen.get("patterns") or chosen.get("concept"):  # story techniques and the checked concept (intel/recipe.py)
        from intel import recipe
        lines += [x for x in (recipe.prompt_block(chosen.get("patterns")), chosen.get("concept") and recipe.concept_block(chosen["concept"])) if x]
    if chosen.get("restyle"):  # the same Reel again in another visual style (Posts page)
        import reels_blender
        lines.append(reels_blender.restyle_block(chosen["restyle"]))
    if remake:
        lines.append(f"Remake a proven post as a Reel (same core idea, new video): topic {remake.get('topic')!r}, hook {remake.get('hook')!r}")
    try:  # Harish's music library (2026-12-08): Claude picks the track that fits
        import music_library
        tune = music_library.prompt_block((chosen.get("genre") or {}).get("id"))
        if tune:
            lines.append(tune)
    except Exception as e:
        print(f"::warning::music library: {e}")
    try:  # Harish (2026-12-23): every Reel decides its own camera and effects and learns from the results; never the art or quality
        from intel import camera
        lines.append(camera.block((chosen.get("style") or {}).get("id") or "web-3d-coin", sum(h.get("format") == "reel" for h in history)))
    except Exception as e:  # never cost a Reel its brief
        print(f"::warning::camera learning unavailable: {e}")
    if chosen.get("restyle"):  # same story again: no "pick something fresh" lists
        return "\n".join(lines)
    past = [h for h in history if h.get("format") == "reel"][-12:]
    if past:
        lines.append("Recent Reels (do something different in idea, format and look): "
                     + "; ".join(f"{h.get('topic')} [{h.get('reel_format', '?')}]" for h in past))
    try:  # what has actually worked, from the intelligence layer's measurements (intel/): the bot's own Reels only
        from intel import analyze as intel_analyze, store as intel_store
        rows = [p for p in intel_store.load(intel_analyze.FILE).get("posts", [])
                if p.get("kind") == "reel" and p.get("source") == "bot" and (p.get("latest") or {}).get("views") is not None][-20:]
        if len(rows) >= 3:
            rows.sort(key=lambda p: p["latest"]["views"], reverse=True)
            name = lambda p: (p.get("hook") or p.get("topic") or "")[:90]
            lines.append("How our recent Reels did on views (context only: never reuse their ideas, characters, names or formats): "
                         + "; ".join(f"{name(p)!r}: {p['latest']['views']} views" for p in rows[:5])
                         + " ... lowest: " + "; ".join(f"{name(p)!r}: {p['latest']['views']}" for p in rows[-3:]))
    except Exception as e:
        print("Reel view stats unavailable:", e)
    lines.append("Topics already covered recently (pick a fresh one): " + "; ".join(h.get("topic", "") for h in history[-30:]))
    try:  # intelligence layer (intel/): learning + Instagram format opportunities, for every genre alike
        from intel import brief as intel_brief
        block = intel_brief.block((chosen.get("genre") or {}).get("id"), sum(h.get("format") == "reel" for h in history),
                                 picked=chosen.get("opportunity"), hook_chosen=bool(chosen.get("hook_contest")),
                                 follow_up=bool(chosen.get("follow_up")), viral=bool(chosen.get("viral") or chosen.get("opening")))  # "Make this Reel" on the Trends page
        if block:
            lines.append(block)
    except Exception as e:  # never cost a Reel its brief
        print(f"::warning::intelligence brief unavailable: {e}")
    if not (invent or sequel or chosen.get("restyle")):  # carousel learnings (content types, hooks) only steer plan-based Reels
        try:
            lines.append(learning.prompt_block(chosen))
        except Exception:
            pass
    return "\n".join(lines)


USAGE = ROOT / "claude_usage.json"


def usage_log():
    try:
        return json.loads(USAGE.read_text())
    except Exception:
        return []


def week_spend(now=None):
    """Claude Code's estimated cost in the last 7 days: the Reels it directed plus intel's research."""
    import datetime as dt
    now = now or dt.datetime.now(dt.timezone.utc)
    total = 0.0
    try:  # the intelligence layer's Claude use (trend research, Reel ideas) shares the same budget
        intel = json.loads((ROOT / "analytics/intel/claude_usage.json").read_text()).get("runs", [])
    except Exception:
        intel = []
    for u in usage_log() + intel:
        try:
            if now - dt.datetime.fromisoformat(u["at"]) < dt.timedelta(days=7):
                total += float(u.get("cost_usd") or 0)
        except Exception:
            pass
    return total


def pick_model():
    """Model for today's Reel under the weekly budget: the best model while there is room, the
    fallback model when the week is getting tight, None (the slot posts a carousel) when it's spent."""
    import claude_limit
    until = claude_limit.blocked_until()
    if until:
        # Harish (2026-12-19, fix 2): Claude's subscription limit is used up, so asking it would
        # fail in a second; the slot posts a carousel without installing Blender or calling Claude.
        # A Reel picked by hand still tries once (in case the limit was lifted early).
        if os.environ.get("FORMAT", "").strip().lower() != "reel":
            print(f"::warning::Claude's usage limit is used up until {until:%Y-%m-%d %H:%M} UTC; "
                  "this slot posts a carousel instead")
            return None
        print(f"::notice::Claude's usage limit looked used up until {until:%Y-%m-%d %H:%M} UTC, "
              "but this Reel was picked by hand, so it tries once")
    s = settings()
    budget = float(s.get("claude_weekly_budget_usd") or 0)
    spent = week_spend()
    best, light = s.get("claude_model") or "", s.get("claude_fallback_model") or ""
    if not budget:
        return best
    print(f"Claude budget: ${spent:.2f} of ${budget:.0f} used in the last 7 days")
    if spent < .7 * budget:
        return best
    held = 0.0
    try:
        from intel import ai
        held = ai.held_for_scouts()  # kept for the trend search (Harish, 2026-12-27)
    except Exception as e:
        print("Trend search budget not read:", e)
    if spent < budget - held:
        print("::notice::The week's Claude budget is getting tight; the lighter model directs today")
        return light or best
    if os.environ.get("FORMAT", "").strip().lower() == "reel":
        # Harish (2026-12-08): a Reel picked by hand (New post, remake in another style) is made
        # anyway on the lighter model; only the bot's own Reels wait for the budget to free up
        print("::notice::The week's Claude budget is spent, but this Reel was picked by hand, "
              "so the lighter model makes it anyway")
        return light or best
    print(f"::warning::The week's Claude budget is spent{f' (${held:.2f} is kept for the trend search)' if held else ''}; this slot posts a carousel instead")
    return None


def _spare():
    """Marks a session that made a spare Reel (reserve.py)."""
    return {"for": "spare"} if os.environ.get("RXT_SPARE") else {}


def log_usage(res, model, seconds):
    log = usage_log()
    import datetime as dt
    log.append({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "model": model or "default",
                "cost_usd": round(float(res.get("total_cost_usd") or 0), 3), "turns": res.get("num_turns"),
                "seconds": round(seconds), "error": res.get("subtype") if res.get("is_error") else None, **_spare()})
    USAGE.write_text(json.dumps(log[-200:], indent=1))


def log_timeout(model, seconds):
    """A session stopped at its time limit prints no cost, but it was used all the same. Counts it in
    the weekly budget at the usual cost a minute of earlier sessions (marked as an estimate)."""
    import datetime as dt
    import statistics
    log = usage_log()
    known = [(u.get("model"), float(u["cost_usd"]) / float(u["seconds"])) for u in log
             if float(u.get("seconds") or 0) > 300 and float(u.get("cost_usd") or 0) > 0 and not u.get("estimated")]
    rates = [r for m, r in known if m == (model or "default")] or [r for _, r in known] or [.2 / 60]
    cost = round(statistics.median(rates[-20:]) * seconds, 3)
    log.append({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "model": model or "default",
                "cost_usd": cost, "turns": None, "seconds": round(seconds), "error": "timed_out", "estimated": True, **_spare()})
    USAGE.write_text(json.dumps(log[-200:], indent=1))
    print(f"Counted about ${cost:.2f} for the stopped session in the week's Claude budget")


CLAUDE_MARK = "RXT_CLAUDE_RUN"  # set for a Claude session and everything it starts, so leftovers can be found


def stop_leftovers(mark):
    """Stops what a killed Claude session left running (Blender or browser previews keep the
    machine busy while the fallback post is made). Only processes started with this session's mark."""
    import signal
    want, me, stopped = f"{CLAUDE_MARK}={mark}".encode(), os.getpid(), 0
    for _ in range(3):  # again, in case one of them started another meanwhile
        found = []
        for p in pathlib.Path("/proc").glob("[0-9]*"):
            try:
                if int(p.name) != me and want in (p / "environ").read_bytes().split(b"\0"):
                    found.append(int(p.name))
            except OSError:  # gone already, or not ours
                continue
        if not found:
            break
        for pid in found:
            try:
                os.kill(pid, signal.SIGKILL)
                stopped += 1
            except OSError:
                pass
        time.sleep(.5)
    if stopped:
        print(f"Stopped {stopped} program(s) the session left running")


def run_claude(cmd, env, seconds, model):
    """One Claude Code session with a time limit. Returns the finished process, or None when time ran out."""
    import uuid
    mark, t0 = uuid.uuid4().hex, time.time()
    try:
        return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env={**env, CLAUDE_MARK: mark}, timeout=seconds)
    except subprocess.TimeoutExpired:
        try:
            stop_leftovers(mark)
            log_timeout(model, time.time() - t0)
        except Exception as e:  # never in the way of the fallback post
            print(f"::warning::Could not tidy up after the stopped session: {e}")
        return None


def claude_available():
    return bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY")) and shutil.which("claude")


def unfinished(outdir, scene_name):
    """What an earlier try left in the folder that is worth continuing: the names of its files."""
    return [n for n in (scene_name, "meta.json") if (pathlib.Path(outdir) / n).exists()]


class Rejected(Exception):
    """A director's finished Reel failed one of the pipeline's own checks. The message says what to fix,
    and goes to the second try."""


def continue_block(rel, scene_name, minutes):
    """Goes in front of the second session's prompt: finish the first one's Reel, don't start over
    (Harish, 2026-12-22)."""
    return f"""CONTINUE AN UNFINISHED REEL. An earlier session began this Reel and stopped before it was done. Its files
are in {rel}/: {scene_name}, meta.json, critique.md and stills/ (whichever exist). You have {minutes:.0f} minutes in
all, so finish it and do not start over. This wins over the steps below where they differ:
- Read what is there first and look at the latest stills. Keep the idea, story, words, places and shots.
- Do only what is missing or broken: write the parts not written yet, then fix what the end of the brief, the
  checks or the stills show is wrong. Do not redo parts that already work.
- Keep {scene_name} and meta.json complete and working after every change, and stop once the checks pass.

"""


def direct(outdir, chosen, history, remake=None, feedback="", model="", minutes=None, resume=False):
    """Claude Code (with `model`) writes outdir/scene.js + meta.json, previewing and fixing it
    itself. resume = an earlier try's files are there: finish those. Returns meta or None."""
    s = settings()
    outdir = pathlib.Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "brief.md").write_text(brief(chosen, history, remake) + feedback)
    rel = outdir.relative_to(ROOT.resolve()).as_posix()
    prompt = f"""You are the director of today's Instagram Reel for RXT. Read reel3d/DIRECTOR.md first and follow it.
Make visuals look better.
The brief for this Reel is in {rel}/brief.md.
Write the scene to {rel}/scene.js and the post details to {rel}/meta.json, preview with
`python reels3d.py stills {rel}/scene.js`, look at {rel}/stills/sheet.jpg (and single frames when
needed), and keep fixing. Before you finish, do the critic pass in DIRECTOR.md ("Watch it like a
viewer"): run `python reels3d.py review {rel}/scene.js`, compare it with the reference Reels in
reel3d/reference/, write {rel}/critique.md, and fix until every score is 8 or more. Do not render
the final video and do not touch any other file."""
    if resume:
        prompt = continue_block(rel, "scene.js", minutes or s.get("claude_minutes", 35)) + prompt
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--max-turns", str(s.get("claude_max_turns", 80)),
           "--permission-mode", "acceptEdits",
           "--allowedTools", "Read,Write,Edit,Glob,Grep,Bash(python reels3d.py stills:*),Bash(python3 reels3d.py stills:*),Bash(python reels3d.py review:*),Bash(python3 reels3d.py review:*),Bash(ls:*),Bash(cat:*)"]
    if model:
        cmd += ["--model", model]
        if s.get("claude_fallback_model") and s["claude_fallback_model"] != model:
            cmd += ["--fallback-model", s["claude_fallback_model"]]
    if s.get("claude_effort"):
        cmd += ["--effort", s["claude_effort"]]
    t0 = time.time()
    # GH_TOKEN is only for the render helpers; Claude doesn't need GitHub access
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    r = run_claude(cmd, env, (minutes or s.get("claude_minutes", 35)) * 60, model)
    if r is None:
        print("::warning::Claude ran out of time directing the Reel")
        return None
    print(f"Claude directed the Reel in {time.time() - t0:.0f}s (exit {r.returncode})")
    try:
        res = json.loads(r.stdout)
        log_usage(res, model, time.time() - t0)
        print("Claude:", str(res.get("result", ""))[:1500])
        if res.get("is_error"):
            print("::warning::Claude Code reported an error:", res.get("subtype"))
            import claude_limit
            claude_limit.note(res.get("result"))
    except Exception:
        print((r.stdout or "")[-1500:], (r.stderr or "")[-1500:])
    import reels_blender
    reels_blender.keep_art()
    if not (outdir / "scene.js").exists() or not (outdir / "meta.json").exists():
        print("::warning::Claude did not finish the scene")
        return None
    try:
        meta = json.loads((outdir / "meta.json").read_text())
        assert meta.get("caption") and meta.get("topic") and meta.get("hook"), "meta.json needs topic, hook and caption"
        return meta
    except Exception as e:
        print(f"::warning::meta.json is not usable: {e}")
        return None


def as_script(meta):
    """meta.json in the shape reels.review_script / reels.as_carousel expect."""
    shown = meta.get("on_screen") or []
    scenes = [{"type": "hook", "say": meta["hook"], "text": meta["hook"]}]
    scenes += [{"type": "statement", "say": str(x), "text": str(x)} for x in shown]
    scenes.append({"type": "cta", "say": meta.get("cta", ""), "text": meta.get("cta", "")})
    # the voiceover is checked like the on-screen words (it says money things out loud too)
    scenes += [{"type": "voiceover", "say": str(v.get("say", "")), "text": ""}
               for v in ((meta.get("timeline") or {}).get("voice") or []) if isinstance(v, dict)]
    return {"topic": meta["topic"], "scenes": scenes, "caption": meta["caption"], "format": meta.get("format")}


def illustration_ok(chosen):
    """Growth at an assumed rate is allowed in Reels (with the disclaimer), never in promotional ones
    or in a genre that rules it out."""
    import genres
    if (chosen.get("genre") or {}).get("id") in genres.NO_GROWTH:
        return False
    return bool(settings().get("illustrative_returns")) and not chosen.get("promo_angle")


def compliance(script, chosen, ask):
    """Same Rules as every post: blocking problems only (a broken Rule or a made-up fact).
    No trend check on Reels (Harish, 2026-12-01): it kept blocking good Reels over a trend
    Claude hadn't even used. Carousels still get it."""
    import reels
    import promo
    note = ""
    if chosen.get("recreate"):
        import viral
        note = viral.CHECK_NOTE
    ok, problems, notes = reels.review_script(script, ask, allow_illustration=illustration_ok(chosen), note=note)
    if ok and chosen.get("promo_angle"):
        ok, problems = promo.check(reels.as_carousel(script), ask)
    return ok, problems, notes


def backed_up(ask):
    """ask (Gemini), with Claude behind it: on 2026-12-24 Gemini's daily quota was used up and a Reel went out
    without its rules check."""
    def both(prompt, check=None):
        try:
            return ask(prompt, check)
        except Exception as e:
            print(f"::warning::Gemini could not do the rules check ({str(e)[:120]}); Claude does it")
            from intel import ai
            ok, why = ai.claude_ready(making=True)
            if not ok:
                raise RuntimeError(f"{str(e)[:200]}; no Claude either: {why}")
            data = ai.claude_json(prompt, "rules-check")
            if check and check(data) is False:  # checks either assert or return True/False (main.gemini_json)
                raise ValueError("the answer was not in the shape asked for")
            return data
    return both


def build(history, chosen, ask, outdir, remake=None, director=None, scene_name="scene.js", renderer=None):
    """Claude directs and checks -> render. Returns (script, render info, quality) or None.
    director / scene_name / renderer: the Blender styles (reels_blender.build) swap these in;
    by default the web 3D Reel (scene.js, rendered in a browser)."""
    import claude_limit
    import rejected
    outdir = pathlib.Path(outdir)
    director = director or direct
    renderer = renderer or (lambda out, late: render(out / "scene.js", out / "reel.mp4", blur=1 if late else None))
    if not claude_available():
        print("::warning::No CLAUDE_CODE_OAUTH_TOKEN (or the claude CLI); this slot posts a carousel instead")
        return None
    # Harish (2026-12-01): the best model tries first; if anything fails (plan limit, error,
    # timeout, blocked by a check, won't render) the lighter model gets a second try, and only
    # if both fail does the slot post a carousel
    first = pick_model()
    if first is None:
        return None
    s = settings()
    best, light = s.get("claude_model") or first, s.get("claude_fallback_model") or first
    # the dashboard's Reel model switch (repo variable REEL_MODEL): that model goes first and the
    # other one is the retry, unless the weekly budget already moved Reels to the lighter model
    # (named "switch", not "chosen": "chosen" is the day's plan that direct() needs below)
    switch = os.environ.get("REEL_MODEL", "").strip().lower()
    if switch in (best, light) and first == best:
        first, light = switch, (light if switch == best else best)
        print(f"Reel model chosen on the dashboard: {first} (retry with {light})")
    outdir.mkdir(parents=True, exist_ok=True)
    if chosen.get("genre"):  # the music library matches tracks to the genre
        (outdir / "genre.json").write_text(json.dumps({"genre": chosen["genre"]["id"]}) + "\n")
    if chosen.get("series"):  # the episode's number and score, for the check below and the director's own
        import series
        (outdir / series.FILE).write_text(json.dumps(chosen["series"]) + "\n")
    if chosen.get("recreate"):
        import viral
        viral.record(chosen, outdir)
    feedback, resume = "", False
    start = time.time()
    for attempt, model in enumerate([first, light]):
        minutes = s.get("claude_minutes", 35)
        if attempt and claude_limit.blocked_until():
            print("::warning::Claude's usage limit is used up, so the second model can't try either")
            break
        if attempt:
            # all directing ends claude_total_minutes after it began, so the job still has time to
            # render and post before GitHub's 6-hour limit
            minutes = min(minutes, s.get("claude_total_minutes", 80) - (time.time() - start) / 60)
            if minutes < 15:
                print("::warning::No time left for a second try")
                break
            left = unfinished(outdir, scene_name)
            print(f"::notice::Trying again with {model or 'the default model'} for up to {minutes:.0f} minutes"
                  + (f", continuing the unfinished Reel ({', '.join(left)})" if left else ""))
            resume = bool(left)
        try:
            meta = director(outdir, chosen, history, remake, feedback, model=model, minutes=minutes, resume=resume)
        except Rejected as e:
            # Harish (2026-12-28): the second try must know why the first was turned down
            print(f"::warning::The Reel was turned down: {str(e)[:600]}".replace("\n", " "))
            rejected.hold(outdir, scene_name, "text", [l[2:] for l in str(e).split("\n") if l.startswith("- ")])
            feedback = f"\n\nYOUR LAST VERSION WAS TURNED DOWN by the pipeline's check. Fix all of this first:\n{e}"
            continue
        if not meta:
            continue
        script = as_script(meta)
        if os.environ.get("GEMINI_API_KEY"):
            try:
                ok, problems, notes = compliance(script, chosen, backed_up(ask))
            except Exception as e:
                # Harish (2026-12-01): Gemini being down or out of quota says nothing about the
                # Reel, so it still goes out. Promotional Reels stay blocked: their claims about
                # RXT must be checked.
                if chosen.get("promo_angle"):
                    ok, problems, notes = False, [f"the compliance check could not run: {e}"], []
                else:
                    print(f"::warning::The rules check could not run ({str(e)[:300]}); posting the Reel anyway")
                    ok, problems, notes = True, [], []
            if not ok:
                print("Compliance check blocked the Reel:", problems)
                rejected.hold(outdir, scene_name, "rules", problems)
                feedback = ("\n\nYOUR LAST VERSION WAS BLOCKED by the compliance check. Fix all of these and "
                            f"update {scene_name} and meta.json:\n" + "\n".join(f"- {p}" for p in problems))
                continue
        if chosen.get("series"):
            import series
            wrong = series.check(outdir)
            if wrong:
                print("::warning::The episode's number, score or next race is wrong: " + "; ".join(wrong))
                rejected.hold(outdir, scene_name, "series", wrong)
                feedback = (f"\n\nYOUR LAST VERSION WAS TURNED DOWN. Fix these in {scene_name} and meta.json:\n"
                            + "\n".join(f"- {p}" for p in wrong))
                continue
        try:
            late = time.time() - start > 200 * 60  # short on time: skip motion blur (3x faster render)
            info = renderer(outdir, late)
        except Exception as e:
            print(f"::warning::The scene would not render ({e})")
            # it passed every check, so it is kept: its video can still be made on the Posts page
            rejected.hold(outdir, scene_name, "render", [e])
            feedback = f"\n\nYOUR LAST SCENE FAILED TO RENDER: {str(e)[:800]}. Fix it."
            continue
        info["director"] = "claude"
        info["model"] = model
        script["meta"] = meta
        return script, info, {"director": "claude", "format": meta.get("format"), "model": model}
    print("::warning::Claude's Reel did not make it; this slot posts a carousel instead")
    return None


MAX_HASHTAGS = 5  # like our winning Reels (Harish, 2026-12-02)


def trim_hashtags(text, keep=MAX_HASHTAGS):
    """Keeps the first `keep` hashtags and drops the rest (and any line left empty by that)."""
    import re
    seen = 0

    def one(m):
        nonlocal seen
        seen += 1
        return m.group(0) if seen <= keep else ""
    out = re.sub(r"(?<!\w)#\w+", one, text)
    return "\n".join(re.sub(r"[ \t]{2,}", " ", l).rstrip() for l in out.split("\n")).strip()


# ---------------------------------------------------------------- CLI

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "stills":
        stills(sys.argv[2], sys.argv[3:] or None)
    elif cmd == "review":
        review(sys.argv[2])
    elif cmd == "frames":  # scene start end blur out_dir browsers (a helper machine, render-part.yml)
        frames_cli(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6], int(sys.argv[7]))
    elif cmd == "render":
        out = sys.argv[3] if len(sys.argv) > 3 else str(pathlib.Path(sys.argv[2]).with_name("reel.mp4"))
        print(json.dumps(render(sys.argv[2], out), indent=1))
    elif cmd == "sample":
        for f in sorted((KIT / "samples").glob("*")):
            src = f / "scene.js" if f.is_dir() else f
            print(json.dumps(render(src, ROOT / "previews" / "reels3d" / f"{f.stem}.mp4", seed=7), indent=1))
    else:
        print(__doc__)
