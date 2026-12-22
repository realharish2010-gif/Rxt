"""Reel genres (Harish, 2026-12-06): his own kinds of Reel, each a NAME plus a PROMPT, a creative
brief that Claude follows to invent a brand-new Reel. A genre is not a list of ideas and says
nothing about visuals (visual styles are a separate thing); it sets the kind of story.

Each genre is one file, reel_genres/<id>.md:

    # Money myth, busted
    <the prompt, as many lines as needed>

The dashboard's Genres page adds, edits and deletes them; they can also be edited in the repo.
The Slots page (queue/days.json, "genre" per slot) and New post (GENRE) pick one for a Reel;
"auto" cycles: the genre used least recently goes next, so every genre gets a turn before any
repeats, and no weekly sequel breaks the cycle (Harish, 2026-12-06). A genre that the slot plan gives
a slot of its own sits these turns out. With no genre files at all,
Claude invents freely as before (and the weekly sequel of a winning Reel comes back).
"""
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
DIR = ROOT / "reel_genres"
# genres that never show growth at an assumed rate, whatever the "illustrative_returns" setting says
# ("Who wins?" is loan, fee and plain-saving races only)
NO_GROWTH = {"who-wins"}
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
    # a genre with a slot of its own (now or in a change still to come) leaves the turns to the others
    own = slots.planned_genres(day)
    turns = {k: g for k, g in all_.items() if k not in own} or all_
    last = {}
    for i, h in enumerate(history):
        if h.get("reel_genre"):
            last[h["reel_genre"]] = i
    g = min(turns.values(), key=lambda g: (last.get(g["id"], -1), g["name"].lower()))
    return g, "taking turns (the genre used least recently)"


def prompt_block(genre, history):
    same = [h.get("topic") for h in history if h.get("reel_genre") == genre["id"] and h.get("topic")][-8:]
    out = [f"THIS REEL'S GENRE: {genre['name']}",
           "Harish wrote this genre's creative brief. Follow it closely: it sets what kind of Reel this is "
           "(story, structure, angle). Inside it, invent a brand-new idea of your own; nothing from past "
           "Reels is reused. It is about content only: the look follows the Reel's visual style. The RULES above "
           "always win over the genre if they ever clash.",
           "A STORY THAT MAKES SENSE (Harish, 2026-12-07): whatever the genre, the Reel is one connected story. "
           "Write its spine first, beats joined only by 'so' or 'but' (never 'and then'); one character with one "
           "want; every ₹ amount names what it buys and who pays; the ending answers the hook; everything that matters is set up before it pays off; nothing "
           "random. Follow the storytelling helper.",
           "--- genre brief ---", genre["prompt"], "--- end of genre brief ---"]
    if same:
        out.append("Earlier Reels in this genre (make this one clearly different): " + "; ".join(same))
    return "\n".join(out)
