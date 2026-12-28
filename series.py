"""Numbered series (Harish, 2026-12-28): a genre whose Reels are episodes with a running score, each
ending on what the next one is, so there is a reason to follow. For now only "Who wins?" (Kaasu against
Velli), after its second Reel got 1,534 views in a day. No slot is fixed: an episode comes whenever the
genre gets a turn (genres.pick).

Only episodes that really went out count (posts/published.json), so a Reel that failed, was turned down or
is still waiting never leaves a hole in the numbers or a wrong score. Each episode is logged with
"series": {"episode", "winner", "score", "next"}; the newest one is all the next episode needs.
"""
import ast
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
PUBLISHED = ROOT / "posts" / "published.json"
FILE = "series.json"  # in the Reel's folder: what check() compares the finished Reel with
SERIES = {"who-wins": ("kaasu", "velli")}
# the two races posted before the episodes were numbered: {post folder: who won}
EARLIER = {"who-wins": {"2026-12-24_113921": "kaasu", "2026-12-25_103955": "kaasu"}}


def _read(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def state(gid):
    """The episode to make now: {"genre", "episode", "score" (before it), "next" (what the last episode
    promised, or None), "due" (who should win, or None)}."""
    cast = SERIES[gid]
    log = [p for p in _read(PUBLISHED, []) if isinstance(p, dict) and p.get("reel_genre") == gid]
    done = [p["series"] for p in log if isinstance(p.get("series"), dict) and p["series"].get("episode")]
    early = [EARLIER.get(gid, {}).get(p.get("folder")) for p in log if not p.get("series")]
    early = [w for w in early if w]
    if done:
        # a turned-down Reel published by hand later can repeat a number: the first one with it counts
        last = max(done, key=lambda s: s["episode"])
        episode, score, promised = last["episode"] + 1, {c: int(last["score"].get(c, 0)) for c in cast}, last.get("next")
    else:
        episode, score, promised = len(early) + 1, {c: early.count(c) for c in cast}, None
    winners = (early + [s.get("winner") for s in sorted(done, key=lambda s: s["episode"])])[-2:]
    due = next(c for c in cast if c != winners[0]) if len(winners) == 2 and winners[0] == winners[1] else None
    return {"genre": gid, "episode": episode, "score": score, "next": promised, "due": due}


def after(st, winner):
    return {c: n + (c == winner) for c, n in st["score"].items()}


def score_line(score):
    (a, x), (b, y) = score.items()
    return f"{a.capitalize()} {x} - {y} {b.capitalize()}"


def prompt_block(st):
    n, cast = st["episode"], list(st["score"])
    out = [f"THIS IS EPISODE {n} OF THE SERIES. The score so far: {score_line(st['score'])}."]
    if st["next"]:
        out.append(f"The last episode told viewers what this one is: {st['next']!r}. Make exactly that race; everything else about it is yours.")
    if st["due"]:
        out.append(f"{st['due'].capitalize()} lost the last two, so choose numbers where {st['due'].capitalize()} really wins this one: it is the comeback.")
    out += [f"On screen, word for word, each in its own text call: a small \"Episode {n}\" tag from the first frame, and at the end the new score: "
            + " or ".join(f"\"{score_line(after(st, c))}\" if {c.capitalize()} wins" for c in cast) + ".",
            "The very last line is the next race: \"Next: ...\", at most 7 words, a question that names both choices (for example \"Next: pay the gym monthly or yearly?\"). "
            "It must be a race this brief allows, not tied to a date or season, and never say when it comes.",
            "In meta.json add \"series\": {\"winner\": \"" + "\" or \"".join(cast) + "\", \"next\": \"<that question, without 'Next:'>\"}. "
            f"In the caption, \"Follow RXT for episode {n + 1}: <that question>\" is the follow line.",
            "A new viewer must understand this episode without having seen another one."]
    return "\n".join(out)


def _norm(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def _shown(scene):
    """The words a scene puts on screen: its text calls (scene.py), or the whole file (scene.js)."""
    src = scene.read_text()
    if scene.suffix != ".py":
        return _norm(src.replace("\\", ""))
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr == "text" and n.args and isinstance(n.args[0], ast.Constant)]
    return _norm(" ".join(str(n.args[0].value) for n in sorted(calls, key=lambda n: n.lineno)))


def check(folder):
    """What is wrong with this episode's number, score or next race. Empty = fine, or not an episode."""
    folder = pathlib.Path(folder)
    st = _read(folder / FILE, None)
    if not st:
        return []
    meta = _read(folder / "meta.json", {})
    said = meta.get("series") if isinstance(meta.get("series"), dict) else {}
    winner, promised = _norm(said.get("winner") or ""), _norm(said.get("next") or "")
    bad = []
    if winner not in st["score"]:
        bad.append(f"meta.json \"series\" needs \"winner\": one of {', '.join(st['score'])}")
    if not promised:
        bad.append("meta.json \"series\" needs \"next\": the next race, as a question")
    want = [f"Episode {st['episode']}"]
    if winner in st["score"]:
        want.append(score_line(after(st, winner)))
    if promised:
        want.append("Next: " + re.sub(r"^next:\s*", "", str(said["next"]).strip(), flags=re.I))
    lines = _norm(" ".join(str(x) for x in [meta.get("hook"), *(meta.get("on_screen") or []), meta.get("cta")]))
    scene = next((folder / n for n in ("scene.py", "scene.js") if (folder / n).exists()), None)
    try:
        shown = _shown(scene) if scene else ""
    except (SyntaxError, OSError, ValueError):
        return bad  # a scene that can't be read fails its own checks
    for w in want:
        for where, text in (("on_screen in meta.json", lines), (scene.name if scene else "the scene", shown)):
            if not re.search(rf"(?<!\w){re.escape(_norm(w))}(?!\w)", text):
                bad.append(f"{w!r} is missing from {where}")
    return bad


def tag(st, meta):
    """What the finished episode is logged with."""
    said = meta.get("series") if isinstance(meta.get("series"), dict) else {}
    winner = _norm(said.get("winner") or "")
    if winner not in st["score"]:
        return None
    promised = re.sub(r"^next:\s*", "", str(said.get("next") or "").strip(), flags=re.I)[:120]
    return {"episode": st["episode"], "winner": winner, "score": after(st, winner), "next": promised or None}
