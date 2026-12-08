"""Reel music library: Harish's own tracks (Harish 2026-12-08: "lets just go with the ones i put").

assets/music/library.json lists every track:

    {"tracks": [{"id": "tense-detective", "file": "tense-detective.mp3.enc", "title": "Tense Detective",
                 "moods": ["suspense", "dark"], "genres": ["money-mystery", "scam-exposed"],
                 "energy": "mid", "bpm": 96, "seconds": 142, "start": 8.0,
                 "source": "Pixabay", "licence": "Pixabay Content License"}]}

- Files ending in .enc are AES-256 encrypted with the MUSIC_KEY secret (the repo is public and free
  music licences don't allow sharing the files themselves); plain .mp3/.wav/.m4a/.ogg files work too.
- Claude picks a track per Reel in meta.json timeline.music {"track": "<id>"} from the list in its
  brief. The pipeline keeps it unless it was used in one of the last few Reels; otherwise (or with
  no pick) it chooses the best match for the Reel's genre and moods that hasn't been used lately.
- Each Reel's folder gets music.json saying what played, so the next Reels don't repeat it.
- No usable track (empty library, no MUSIC_KEY, a bad file) -> the old generated beat, so a Reel
  never goes out silent.
"""
import json
import os
import pathlib
import random
import subprocess
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
DIR = ROOT / "assets" / "music"
LIB = DIR / "library.json"
AUDIO = (".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac")
BED_RMS = .2        # the generated beats sit at ~0.19-0.22 RMS: tracks are matched to that, then the mix
                    # sets them soft under the voice (reels3d.soundtrack gain .55, voice.DUCK under speech)
NO_REPEAT = 4       # a track isn't used again within this many Reels (fewer if the library is small)


def tracks():
    """Every track in library.json whose file is in assets/music/."""
    try:
        items = json.loads(LIB.read_text()).get("tracks") or []
    except Exception:
        return []
    return [t for t in items if isinstance(t, dict) and t.get("id") and t.get("file") and (DIR / t["file"]).exists()]


def recent(skip=None, n=12):
    """Track ids played by the latest Reels (newest first), from posts/*/music.json."""
    skip = pathlib.Path(skip).resolve() if skip else None
    out = []
    for d in sorted((ROOT / "posts").glob("20*_*"), reverse=True)[:150]:
        if skip and d.resolve() == skip:
            continue
        try:
            m = json.loads((d / "music.json").read_text())
        except Exception:
            continue
        if m.get("track"):
            out.append(m["track"])
        if len(out) >= n:
            break
    return out


def window(lib):
    return max(0, min(NO_REPEAT, len(lib) - 1))


def prompt_block(genre=None, skip=None):
    """The library as Claude sees it in the brief ("" when there are no tracks)."""
    lib = tracks()
    if not lib:
        return ""
    used = recent(skip)[:window(lib)]
    rows = []
    for t in lib:
        bits = [f"id {t['id']!r}"]
        if t.get("title"):
            bits.append(repr(t["title"]))
        if t.get("genres"):
            bits.append("genres: " + ", ".join(t["genres"]))
        if t.get("moods"):
            bits.append("moods: " + ", ".join(t["moods"]))
        for k in ("energy", "bpm", "seconds"):
            if t.get(k):
                bits.append(f"{k} {t[k]}")
        if t.get("notes"):
            bits.append(str(t["notes"])[:160])
        if genre and genre in (t.get("genres") or []):
            bits.append("MADE FOR THIS REEL'S GENRE")
        if t["id"] in used:
            bits.append("USED RECENTLY: don't pick")
        rows.append("- " + "; ".join(bits))
    return ("MUSIC (Harish's own tracks; pick the one that fits this Reel's genre and mood best and put it in "
            "meta.json timeline.music as {\"track\": \"<id>\"}; set timeline.bpm to the track's bpm so cuts land on "
            "its beat; the music sits softly under the voice, so you never need to fight it):\n" + "\n".join(rows))


def choose(want, genre=None, moods=(), seed=0, skip=None):
    """(track, how) for this Reel: Claude's pick if it is fresh, else the best fresh match."""
    lib = tracks()
    if not lib:
        return None, None
    used = recent(skip)[:window(lib)]
    by_id = {t["id"]: t for t in lib}
    if want in by_id and want not in used:
        return by_id[want], "claude"
    fresh = [t for t in lib if t["id"] not in used] or lib
    moods = {str(m).lower() for m in (moods or ())}
    if want in by_id:  # Claude picked a track used lately: take the closest fresh one
        moods |= {str(m).lower() for m in by_id[want].get("moods") or ()}
        genre = genre or next(iter(by_id[want].get("genres") or []), None)
    rng = random.Random(seed)

    def score(t):
        s = 3 * (genre in (t.get("genres") or [])) if genre else 0
        s += len(moods & {str(m).lower() for m in t.get("moods") or ()})
        return (s, rng.random())
    return max(fresh, key=score), ("auto (claude's pick was used lately)" if want in by_id else "auto")


def decode(track, seconds, sr):
    """The track as mono float32 at `sr`, `seconds` long, from its `start`, looped with a crossfade
    if it is shorter, matched to the generated beats' loudness, with a soft fade-out."""
    path = DIR / track["file"]
    tmp = None
    try:
        if path.suffix == ".enc":
            key = os.environ.get("MUSIC_KEY")
            if not key:
                raise RuntimeError("no MUSIC_KEY secret to unlock the music")
            tmp = tempfile.NamedTemporaryFile(suffix=pathlib.Path(path.stem).suffix or ".mp3", delete=False)
            tmp.close()
            subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-in", str(path),
                            "-out", tmp.name, "-pass", "env:MUSIC_KEY"], check=True, capture_output=True)
            path = pathlib.Path(tmp.name)
        start = max(0.0, float(track.get("start") or 0))
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path), "-f", "f32le", "-ac", "1",
                            "-ar", str(sr), "-"], capture_output=True, check=True)
    finally:
        if tmp:
            pathlib.Path(tmp.name).unlink(missing_ok=True)
    x = np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)
    if len(x) < sr:
        raise RuntimeError(f"{track['file']} decoded to under a second of audio")
    n = int(seconds * sr)
    if len(x) < n:  # loop it, crossfading 1.5 s each time round
        xf = min(int(1.5 * sr), len(x) // 3)
        ramp = np.linspace(0, 1, xf)
        out = x.copy()
        while len(out) < n:
            out[-xf:] = out[-xf:] * (1 - ramp) + x[:xf] * ramp
            out = np.concatenate([out, x[xf:]])
        x = out
    x = x[:n]
    rms = float(np.sqrt((x ** 2).mean())) + 1e-9  # over the part this Reel actually plays
    x = x * (BED_RMS / rms)
    t = np.arange(n) / sr
    x *= np.minimum(1, t / (.04 if start == 0 else .25)) * np.minimum(1, (seconds - t) / 1.2)
    peak = float(np.abs(x).max())
    return x / peak if peak > 1 else x


def bed(info, seed, sr, folder=None):
    """(samples, label) for this Reel's music, or (None, reason) to use the generated beat.
    Writes folder/music.json with what played."""
    m = info.get("music") or {}
    want = m.get("track") if isinstance(m, dict) else None
    moods = m.get("mood") or m.get("moods") or [] if isinstance(m, dict) else []
    if isinstance(moods, str):
        moods = [moods]
    genre = info.get("genre")
    if not genre and folder:
        try:
            genre = json.loads((pathlib.Path(folder) / "genre.json").read_text()).get("genre")
        except Exception:
            pass
    track, how = choose(want, genre, moods, seed, folder)
    if not track:
        return None, "no tracks in the music library"
    try:
        x = decode(track, float(info["duration"]), sr)
    except Exception as e:
        print(f"::warning::Music track {track['id']} unusable ({e}); generated beat instead", flush=True)
        return None, str(e)
    if folder:
        (pathlib.Path(folder) / "music.json").write_text(json.dumps(
            {"track": track["id"], "title": track.get("title", ""), "picked_by": how}, ensure_ascii=False) + "\n")
    return x, f"{track.get('title') or track['id']} ({track['id']}, {how})"


def add(src, track_id, **tags):
    """Adds an audio file to the library: encrypts it with MUSIC_KEY when that is set, measures its
    length, and writes the entry. `python music_library.py add <file> <id> moods=a,b genres=x,y bpm=96 ...`"""
    src = pathlib.Path(src)
    DIR.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    assert ext in AUDIO, f"{src.name}: not an audio file"
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                       capture_output=True, text=True, check=True)
    seconds = round(float(r.stdout.strip()))
    if os.environ.get("MUSIC_KEY"):
        name = f"{track_id}{ext}.enc"
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-salt", "-pbkdf2", "-iter", "200000", "-in", str(src),
                        "-out", str(DIR / name), "-pass", "env:MUSIC_KEY"], check=True)
    else:
        name = f"{track_id}{ext}"
        (DIR / name).write_bytes(src.read_bytes())
    try:
        lib = json.loads(LIB.read_text())
    except Exception:
        lib = {"tracks": []}
    entry = {"id": track_id, "file": name, "seconds": seconds}
    for k, v in tags.items():
        if k in ("moods", "genres"):
            v = [s.strip() for s in v.split(",") if s.strip()]
        elif k in ("bpm", "start"):
            v = float(v) if "." in v else int(v)
        entry[k] = v
    lib["tracks"] = [t for t in lib.get("tracks", []) if t.get("id") != track_id] + [entry]
    LIB.write_text(json.dumps(lib, indent=1, ensure_ascii=False) + "\n")
    return entry


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 4 and sys.argv[1] == "add":
        print(json.dumps(add(sys.argv[2], sys.argv[3], **dict(a.split("=", 1) for a in sys.argv[4:])), indent=1))
    elif len(sys.argv) >= 2 and sys.argv[1] == "list":
        print(prompt_block() or "(no tracks)")
    else:
        print(__doc__)
