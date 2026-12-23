"""Reel genres (Harish, 2026-12-06): his own kinds of Reel, each a NAME plus a PROMPT, a creative
brief that Claude follows to invent a brand-new Reel. A genre is not a list of ideas and says
nothing about visuals (visual styles are a separate thing); it sets the kind of story.

Each genre is one file, reel_genres/<id>.md:

    # Money myth, busted
    <the prompt, as many lines as needed>

The dashboard's Genres page adds, edits and deletes them; they can also be edited in the repo.
The Slots page (queue/days.json, "genre" per slot) and New post (GENRE) pick one for a Reel;
"auto" (Harish, 2026-12-22): about 7 of 10 turns go to genres that have done better than our typical
Reel (intel/hits.py), the other 3 to the rest, as experiments. Inside each group the genre used least
recently goes next, so proven genres rotate and every other genre still gets its try. Until any genre
is proven they simply all take turns. No weekly sequel breaks this. A genre that the slot plan gives
a slot of its own sits these turns out. With no genre files at all,
Claude invents freely as before (and the weekly sequel of a winning Reel comes back).
"""
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
DIR = ROOT / "reel_genres"
# genres that never show growth at an assumed rate, whatever the "illustrative_returns" setting says
# ("Who wins?" is loan, fee and plain-saving races only; Viral Trend makes no money claims)
NO_GROWTH = {"who-wins", "viral-trend"}
# genres made without a viral trend, so their own format can be judged on its own results
NO_TREND = {"who-wins"}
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


PROVEN_SHARE = 0.7  # Harish, 2026-12-22; before that every genre got equal turns


def explicit(slot, day):
    """True when someone chose this Reel's genre (New post or the slot plan) and it still exists."""
    import slots
    wanted = os.environ.get("GENRE", "").strip().lower()
    if not wanted or wanted == "auto":
        wanted = (slots.slot_choice(slot, day).get("genre") or "auto") if slot else "auto"
    return wanted != "auto" and wanted in load()


def turn(history):
    """"proven" or "experiment" for the next free turn: counted over the last 10 of them, so the mix
    really comes out at 70/30 instead of depending on luck."""
    past = [h["genre_turn"] for h in history if h.get("genre_turn")][-9:]
    return "proven" if past.count("proven") < PROVEN_SHARE * (len(past) + 1) else "experiment"


def pick(slot, day, history, skip=()):
    """(genre or None, reason). New post's GENRE wins, then the slot plan's genre, then "auto":
    a proven genre or an experiment (turn), the one used least recently first. A free turn's genre
    carries "turn", which is logged on the Reel. skip: genres that can't make a Reel now (Viral Trend
    without a trend worth making), even when one of them was asked for."""
    import slots
    all_ = {k: g for k, g in load().items() if k not in skip}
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
        print(f"::warning::Genre {wanted!r} ({src}) can't be used now; taking turns instead")
    # a genre with a slot of its own (now or in a change still to come) leaves the turns to the others
    own = slots.planned_genres(day)
    turns = {k: g for k, g in all_.items() if k not in own} or all_
    last = {}
    for i, h in enumerate(history):
        if h.get("reel_genre"):
            last[h["reel_genre"]] = i
    try:
        from intel import hits
        good = [k for k in hits.proven() if k in turns]
    except Exception as e:  # no numbers must not cost the slot its Reel
        print(f"::warning::Could not tell which genres are proven ({e})")
        good = []
    group, why = list(turns), "taking turns (the genre used least recently)"
    kind = turn(history)
    if good and len(good) < len(turns):
        group = good if kind == "proven" else [k for k in turns if k not in good]
        why = ("a proven genre's turn (7 in 10)" if kind == "proven" else "an experiment's turn (3 in 10)") + ", the one used least recently"
    else:
        kind = None
    g = min((turns[k] for k in group), key=lambda g: (last.get(g["id"], -1), g["name"].lower()))
    return {**g, **({"turn": kind} if kind else {})}, why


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
