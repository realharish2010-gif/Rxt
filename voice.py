"""Voiceover for Reels (Harish, 2026-12-08: "i want good voice", picked Microsoft "Andrew" from samples).

Claude writes the spoken lines in meta.json timeline.voice: [{"t": seconds, "say": "words"}, ...]
(a returning character's own line also has "who", see CAST).
Each line is spoken by the free Microsoft neural voice en-US-AndrewMultilingualNeural (edge-tts),
then laid on the timeline so the narration flows: no line talks over the next one (a line that runs
long is sped up a little, then nudged later), soft fades on every line, and the music dips gently
while he speaks. Harish: "not too loud and it should flow nice every time".

If the voice service can't be reached the Reel still goes out, with music only (never fails a Reel).
"""
import asyncio
import os
import pathlib
import subprocess
import tempfile

import numpy as np

VOICE = os.environ.get("REEL_VOICE", "en-US-AndrewMultilingualNeural")
# Characters who return in every episode speak with their own fixed voice (2026-12-22: Kaasu and
# Velli in the genre "Who wins?"). A line names one with "who"; every other line is the narrator's.
# Harish: "no need for indian accent, keep something similar to andrew and its female version".
CAST = {"kaasu": "en-US-BrianMultilingualNeural", "velli": "en-US-AvaMultilingualNeural"}
RATE = "+6%"          # a touch brisker than his default, still relaxed
GAP = .12             # least silence between two lines (s)
MAX_SPEEDUP = 1.12    # a line that runs into the next is sped up at most this much (pitch kept)
LEVEL = .5            # voice level (each line set to RMS LEVEL/4, peaks land near this)
DUCK = .35            # music level while he speaks (1 = no dip): voice ~9 dB over the music, music still there


def lines(info):
    """The voice lines from a timeline, sorted, empty ones dropped."""
    out = []
    for v in info.get("voice") or []:
        if isinstance(v, dict) and str(v.get("say", "")).strip():
            try:
                line = {"t": max(0., float(v.get("t", 0))), "say": str(v["say"]).strip()}
            except (TypeError, ValueError):
                continue
            who = str(v.get("who") or "").strip().lower()
            if who in CAST:   # an unknown name is simply read by the narrator
                line["who"] = who
            out.append(line)
    return sorted(out, key=lambda v: v["t"])


def _decode(path, sr):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


CACHE = pathlib.Path(os.environ.get("RXT_VOICE_CACHE", pathlib.Path.home() / ".cache" / "rxt-voice"))


def _speak(ls):
    """One MP3 per line of lines() from edge-tts (a few retries: the service sometimes drops a request).
    Cached by voice + rate + words, so the timing check and the final render use the same take.
    If a character's own voice can't be reached, the narrator reads that line instead."""
    import edge_tts
    import hashlib
    CACHE.mkdir(parents=True, exist_ok=True)

    async def one(text, voice):
        p = CACHE / (hashlib.sha1(f"{voice}|{RATE}|{text}".encode()).hexdigest()[:16] + ".mp3")
        if p.exists() and p.stat().st_size > 1000:
            return p
        err = "empty audio"
        for attempt in range(4):
            try:
                await edge_tts.Communicate(text, voice, rate=RATE).save(str(p))
                if p.exists() and p.stat().st_size > 1000:
                    return p
            except Exception as e:
                err = repr(e)
            await asyncio.sleep(1.5 * (attempt + 1))
        if voice != VOICE:
            print(f"::warning::{voice} can't be reached ({err}); the narrator reads {text!r}", flush=True)
            return await one(text, VOICE)
        raise RuntimeError(f"voice failed for {text!r}: {err}")

    async def go():
        return [await one(v["say"], CAST.get(v.get("who"), VOICE)) for v in ls]
    return asyncio.run(go())


def _trim(x, sr, floor=.01):
    """Cut the silence edge-tts leaves around a line, keeping a hair of air."""
    idx = np.flatnonzero(np.abs(x) > floor * max(1e-6, np.abs(x).max()))
    if not len(idx):
        return x[:0]
    a, b = max(0, idx[0] - int(.02 * sr)), min(len(x), idx[-1] + int(.06 * sr))
    return x[a:b]


def _tempo(x, sr, f):
    """Speed a clip up by f without changing the pitch (ffmpeg atempo)."""
    with tempfile.TemporaryDirectory() as d:
        a, b = pathlib.Path(d) / "a.f32", pathlib.Path(d) / "b.f32"
        x.astype(np.float32).tofile(a)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(a),
                        "-filter:a", f"atempo={f:.4f}", "-f", "f32le", str(b)], check=True)
        return np.fromfile(b, dtype=np.float32)


def _fade(x, sr, a=.015, b=.06):
    x = x.copy()
    na, nb = min(len(x), int(a * sr)), min(len(x), int(b * sr))
    if na:
        x[:na] *= np.linspace(0, 1, na)
    if nb:
        x[-nb:] *= np.linspace(1, 0, nb)
    return x


def place(clips, starts, duration, sr):
    """Lays the clips on the timeline so they never overlap and the narration flows.
    Returns (voice track, activity envelope 0..1 for ducking, final start times)."""
    n = int(duration * sr)
    track = np.zeros(n, dtype=np.float32)
    t_end, placed = 0., []
    for i, (x, t) in enumerate(zip(clips, starts)):
        t = max(t, t_end + (GAP if placed else 0))
        nxt = starts[i + 1] if i + 1 < len(starts) else duration - .25
        room = nxt - GAP - t
        need = len(x) / sr
        if need > room > 0:                       # runs into the next line: speed up a little
            f = min(MAX_SPEEDUP, need / room)
            if f > 1.01:
                x = _tempo(x, sr, f)
        x = _fade(x, sr)
        a = int(t * sr)
        if a >= n:
            break
        seg = x[:n - a]
        if len(seg) < len(x):                     # the Reel ends: fade out what is cut
            seg = _fade(seg, sr, 0, .12)
        track[a:a + len(seg)] += seg
        t_end = t + len(seg) / sr
        placed.append(round(t, 2))
    # ducking envelope: on while speaking, smooth 120 ms attack / 350 ms release
    act = (np.abs(track) > 1e-4).astype(np.float32)
    hold = int(.45 * sr)            # bridge the short pauses between words so the music doesn't pump
    if hold and act.any():
        k = np.ones(hold, dtype=np.float32)
        act = (np.convolve(act, k, "same") > 0).astype(np.float32)
    env = np.zeros_like(act)
    up, down = 1 / (.12 * sr), 1 / (.35 * sr)
    v = 0.
    # vectorised one-pole follower is awkward; a 48 kHz loop over ~30 s is fine in numpy chunks
    step = 64
    for s in range(0, len(act), step):
        target = act[s]
        rate = up if target > v else down
        v = v + np.clip(target - v, -rate * step, rate * step)
        env[s:s + step] = v
    return track, env, placed


def narration(info, sr):
    """(voice track, ducking envelope, report) or (None, None, report) when there is no voice."""
    ls = lines(info)
    if not ls:
        return None, None, {"voice": "none"}
    try:
        files = _speak(ls)
        clips = [_trim(_decode(f, sr), sr) for f in files]
    except Exception as e:
        print(f"::warning::Voiceover skipped (music only): {e}", flush=True)
        return None, None, {"voice": "failed", "error": str(e)[:200]}
    # every line at the same loudness (RMS), so no line jumps out or drops away
    clips = [c / max(1e-4, float(np.sqrt(np.mean(c ** 2)))) * LEVEL * .25 if len(c) else c for c in clips]
    track, env, placed = place(clips, [v["t"] for v in ls], float(info["duration"]), sr)
    report = {"voice": VOICE, "lines": len(ls), "starts": placed}
    cast = {v["who"]: CAST[v["who"]] for v in ls if v.get("who")}
    return track, env, {**report, "cast": cast} if cast else report


def check(folder, sr=24000):
    """`python reels_blender.py voice <folder>`: speaks every line in meta.json timeline.voice and
    prints how long each one takes, where it ends, and any line that runs into the next one or past
    the end. Writes <folder>/voice.json. Claude uses it to time the on-screen text to the voice."""
    import json
    folder = pathlib.Path(folder)
    meta = json.loads((folder / "meta.json").read_text())
    tl = meta.get("timeline") or {}
    d = float(tl.get("duration") or 0)
    ls = lines(tl)
    if not ls:
        print("meta.json timeline.voice is empty: no voiceover.")
        return []
    files = _speak(ls)
    rows, problems = [], []
    for i, (v, f) in enumerate(zip(ls, files)):
        n = len(_trim(_decode(f, sr), sr)) / sr
        end = v["t"] + n
        nxt = ls[i + 1]["t"] if i + 1 < len(ls) else d
        row = {"t": v["t"], **({"who": v["who"]} if v.get("who") else {}), "say": v["say"], "seconds": round(n, 2), "ends": round(end, 2)}
        if end + GAP > nxt:
            over = end + GAP - nxt
            fix = "fits after a small speed-up" if n / max(.1, nxt - GAP - v["t"]) <= MAX_SPEEDUP else "DOES NOT FIT"
            row["problem"] = f"runs {over:.2f} s into {'the next line' if i + 1 < len(ls) else 'the end of the Reel'} ({fix})"
            if fix == "DOES NOT FIT":
                problems.append(i)
        rows.append(row)
        print(f"{v['t']:6.2f}-{end:6.2f}s ({n:4.2f}s)  {v['who'].capitalize() + ': ' if v.get('who') else ''}{v['say']}" + (f"   <-- {row['problem']}" if "problem" in row else ""))
    (folder / "voice.json").write_text(json.dumps({"voice": VOICE, "duration": d, "lines": rows}, indent=1, ensure_ascii=False))
    print(f"{len(rows)} lines, {sum(r['seconds'] for r in rows):.1f} s of speech in a {d:.1f} s Reel. "
          + ("All lines fit." if not problems else f"{len(problems)} line(s) DO NOT FIT: shorten the words, move the "
             "next line later or lengthen the Reel, then run this again."))
    return rows
