"""Reel genres (Harish, 2026-12-06): his own kinds of Reel, each a NAME plus a PROMPT, a creative
brief that Claude follows to invent a brand-new Reel. A genre is not a list of ideas and says
nothing about visuals (visual styles are a separate thing); it sets the kind of story.

Each genre is one file, reel_genres/<id>.md:

    # Money myth, busted
    <the prompt, as many lines as needed>

The dashboard's Genres page adds, edits and deletes them; they can also be edited in the repo.
The Slots page (queue/days.json, "genre" per slot) and New post (GENRE) pick one for a Reel;
"auto" cycles: the genre used least recently goes next, so every genre gets a turn before any
repeats, and no weekly sequel breaks the cycle (Harish, 2026-12-06). With no genre files at all,
Claude invents freely as before (and the weekly sequel of a winning Reel comes back).
"""
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
DIR = ROOT / "reel_genres"
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")


def parse(text, gid):
    lines = text.strip().splitlines()
    name = gid.replace("-", " ").capitalize()
    if lines and lines[0].startswith("# "):
        name, lines = lines[0][2:].strip() or name, lines[1:]
    return {"id": gid, "name": name, "prompt": "\n".join(lines).strip()}


def load():
    """{id: {"id", "name", "prompt"}} for every genre with a prompt, sorted by name."""
    out = []
    if DIR.is_dir():
        for f in DIR.glob("*.md"):
            if not ID.match(f.stem):
                continue
            try:
                g = parse(f.read_text(), f.stem)
            except Exception as e:
                print(f"::warning::Could not read genre {f.name}: {e}")
                continue
            if g["prompt"]:
                out.append(g)
    return {g["id"]: g for g in sorted(out, key=lambda g: g["name"].lower())}


def pick(slot, day, history):
    """(genre or None, reason). New post's GENRE wins, then the slot plan's genre, then "auto":
    the genre used least recently (never used first)."""
    import slots
    all_ = load()
    if not all_:
        return None, "no genres yet: Claude invents freely"
    wanted = os.environ.get("GENRE", "").strip().lower()
    src = "chosen on New post"
    if not wanted or wanted == "auto":
        wanted = (slots.slot_choice(slot, day).get("genre") or "auto") if slot else "auto"
        src = f"the slot plan's genre for the {slot} slot"
    if wanted != "auto":
        if wanted in all_:
            return all_[wanted], src
        print(f"::warning::Genre {wanted!r} ({src}) no longer exists; taking turns instead")
    last = {}
    for i, h in enumerate(history):
        if h.get("reel_genre"):
            last[h["reel_genre"]] = i
    g = min(all_.values(), key=lambda g: (last.get(g["id"], -1), g["name"].lower()))
    return g, "taking turns (the genre used least recently)"


def prompt_block(genre, history):
    same = [h.get("topic") for h in history if h.get("reel_genre") == genre["id"] and h.get("topic")][-8:]
    out = [f"THIS REEL'S GENRE: {genre['name']}",
           "Harish wrote this genre's creative brief. Follow it closely: it sets what kind of Reel this is "
           "(story, structure, angle). Inside it, invent a brand-new idea of your own; nothing from past "
           "Reels is reused. It is about content only: the look follows the Reel's visual style. The RULES above "
           "always win over the genre if they ever clash.",
           "CLEAR FIRST (Harish, 2026-12-07): the genre sets the flavour, but a stranger must follow the whole "
           "story on the first watch with the sound off. Keep it to one simple story in five beats, plain "
           "words, at most 2 characters and 3 ₹ amounts" + (" (here: the one big total and the counter that builds "
           "it are fine)" if genre["id"] == "big-number" else "") + ", one thing to read at a time, and a payoff line "
           "that says the point in words. If the genre's idea would need explaining, choose a simpler idea inside the genre.",
           "--- genre brief ---", genre["prompt"], "--- end of genre brief ---"]
    if same:
        out.append("Earlier Reels in this genre (make this one clearly different): " + "; ".join(same))
    return "\n".join(out)
