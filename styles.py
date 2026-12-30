"""Reel visual styles (Harish, 2026-12-05/07): how a Reel LOOKS, never what it says.

A style is a Claude skill: a folder reel_styles/<id>/ with a SKILL.md (and any scripts or assets
it needs). Its front matter:

    ---
    name: Tiny Money World          # shown on the dashboard
    description: one line on the look
    engine: blender                 # blender (default) or web3d (the old Three.js Reels)
    ---

Claude still makes every Reel from scratch: the style skill only sets the look, the helper
skills set the rest. Harish's rule: a style skill holds visuals only, nothing about story or content.

Helper skills live in reel_helpers/<id>/SKILL.md, with a `scope` in the front matter: `all`
(every Blender style) or a comma-separated list of style ids. They hold what every Reel shares:
storytelling, the money-claims rules, the brand, Blender know-how.

reel_styles/styles.json holds the default style ({"default": "<id>"}) and Rotate ("rotate": true,
"rotation": [ids]) and optional styles per genre ("genre_styles": {genre id: style id, or a
list of style ids that the genre shuffles between}); the
dashboard's Styles page sets them. A Reel's style: New post (STYLE) wins, then the slot plan's style,
then the style set for the Reel's genre (if any), then the next style in the rotation if Rotate is
on, else the default. A genre's own style doesn't move the rotation along, and that style still
takes its turn in the rotation for every other genre (Harish, 2026-12-07). A genre with several styles
shuffles: a random one of them each time, never one it used just before (Harish, 2026-12-27).

A style can come in two looks (Harish, 2026-12-22: "decide if we want realism or cartoonized"). The
second look is a folder of its own whose front matter says `look_of: <style id>` and `look: Cartoonised`
(the first one says `look: Realistic`). styles.json's "looks": {style id: folder id} is the look in use;
a style that isn't listed uses its own folder. The default, Rotate and the styles per genre name the
style and follow that switch. New post and Slots name one exact look.
"""
import json
import os
import pathlib
import random
import re

ROOT = pathlib.Path(__file__).parent
DIR = ROOT / "reel_styles"
HELPERS = ROOT / "reel_helpers"
SETTINGS = DIR / "styles.json"
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
ENGINES = ("blender", "web3d")
FALLBACK = "web-3d-coin"  # the old Three.js Reels, only if styles.json names no style that exists


def front(text):
    """(front matter dict, body) of a SKILL.md. Only simple `key: value` lines are read."""
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            k, sep, v = line.partition(":")
            if sep and k.strip() and not k.startswith((" ", "\t")):
                meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta, body


def title(name, sid):
    """A readable name: skills are often named like `rxt-coin-city`."""
    n = (name or sid).strip()
    if re.fullmatch(r"[a-z0-9-]+", n):
        n = re.sub(r"^rxt-", "", n).replace("-", " ").capitalize()
    return n


def _skill(folder):
    f = folder / "SKILL.md"
    if not (ID.match(folder.name) and folder.name not in ("auto", "default") and f.is_file()):
        return None
    meta, body = front(f.read_text())
    return {"id": folder.name, "name": title(meta.get("title") or meta.get("name"), folder.name),
            "description": meta.get("description", ""), "dir": folder, "skill": f, "meta": meta, "body": body.strip()}


def load():
    """{id: style} for every style folder with a SKILL.md, sorted by name."""
    out = []
    if DIR.is_dir():
        for folder in DIR.iterdir():
            try:
                s = folder.is_dir() and _skill(folder)
            except Exception as e:
                print(f"::warning::Could not read style {folder.name}: {e}")
                continue
            if s:
                eng = s["meta"].get("engine", "blender").lower()
                s["engine"] = eng if eng in ENGINES else "blender"
                s["look"], s["look_of"] = s["meta"].get("look", ""), s["meta"].get("look_of", "").lower() or None
                s["sample"] = next((p for p in (folder / "sample.mp4", folder / "assets" / "sample.mp4") if p.is_file()), None)
                out.append(s)
    ids = {s["id"] for s in out if not s["look_of"]}
    for s in out:
        if s["look_of"] not in ids:  # its style is gone: it stands on its own
            s["look_of"] = None
        s["label"] = f"{s['name']} · {s['look']}" if s["look"] else s["name"]
    return {s["id"]: s for s in sorted(out, key=lambda s: (s["name"].lower(), s["look_of"] or ""))}


def base_id(sid, all_=None):
    """The style a look belongs to (`coin-noir` for `coin-noir-cartoon`); any other id is its own."""
    all_ = all_ if all_ is not None else load()
    return (all_[sid]["look_of"] or sid) if sid in all_ else sid


def family(sid, all_=None):
    """Every look of this id's style, the style's own folder first."""
    all_ = all_ if all_ is not None else load()
    b = base_id(sid, all_)
    return [b] + [i for i, s in all_.items() if s["look_of"] == b]


def in_use(sid, all_=None):
    """The look the Styles page has switched on for this id's style."""
    all_ = all_ if all_ is not None else load()
    b, m = base_id(sid, all_), settings().get("looks")
    w = m.get(b) if isinstance(m, dict) else None
    return w if w in all_ and all_[w]["look_of"] == b else b


def helpers():
    """Every helper skill: [{id, name, description, scope: "all" | [style ids], ...}]."""
    out = []
    if HELPERS.is_dir():
        for folder in sorted(HELPERS.iterdir()):
            try:
                h = folder.is_dir() and _skill(folder)
            except Exception as e:
                print(f"::warning::Could not read helper {folder.name}: {e}")
                continue
            if h:
                raw = (h["meta"].get("scope") or "all").strip().strip("[]")
                ids = [x.strip().strip('"').strip("'") for x in raw.split(",") if x.strip()]
                h["scope"] = "all" if not ids or "all" in ids else ids
                out.append(h)
    return out


# helpers every Reel must get whatever their scope says (the money-claims rules, and the shared
# camera crew: multi-place filming applies to every style)
REQUIRED = ("rxt-rules", "cinematography", "set-library")


def helpers_for(style_id):
    """Helpers for this style. Raises if a required one (REQUIRED) is missing, so no Reel is
    ever made without the claims rules."""
    hs = helpers()
    missing = [r for r in REQUIRED if r not in {h["id"] for h in hs}]
    if missing:
        raise RuntimeError("required Reel helper missing from reel_helpers/: " + ", ".join(missing))
    return [h for h in hs if h["scope"] == "all" or {style_id, base_id(style_id)} & set(h["scope"]) or h["id"] in REQUIRED]


def settings():
    try:
        return json.loads(SETTINGS.read_text())
    except Exception:
        return {}


def default_id(all_=None):
    all_ = all_ if all_ is not None else load()
    d = str(settings().get("default") or FALLBACK)
    return d if d in all_ else (FALLBACK if FALLBACK in all_ else next(iter(all_), FALLBACK))


def pick(slot, day):
    """(style, reason). New post's STYLE wins, then the slot plan's style, then Rotate or the default
    (which name a style and get the look that is switched on for it).
    None only if there is no style folder at all (the old Three.js Reels then run as before)."""
    import slots
    all_ = load()
    if not all_:
        return None, "no styles in reel_styles/"
    wanted = os.environ.get("STYLE", "").strip().lower()
    src = "chosen on New post"
    if not wanted or wanted in ("auto", "default"):
        wanted = (slots.slot_choice(slot, day).get("style") or "auto") if slot else "auto"
        src = f"the slot plan's style for the {slot} slot"
    if wanted not in ("auto", "default"):
        if wanted in all_:
            return all_[wanted], src
        print(f"::warning::Style {wanted!r} ({src}) no longer exists; using the default style")
    if settings().get("rotate"):
        nxt = next_in_rotation(all_)
        if nxt:
            return all_[in_use(nxt, all_)], "taking turns (Rotate is on)"
    return all_.get(in_use(default_id(all_), all_)), "the default style"


EXPLICIT = ("chosen on New post", "the slot plan", "the place picked")


def genre_styles(all_=None):
    """{genre id: [style ids]} for genres that have their own styles (styles that still exist only), in
    the look that is switched on. styles.json holds one id, or a list when the genre shuffles."""
    all_ = all_ if all_ is not None else load()
    m = settings().get("genre_styles") or {}
    out = {}
    for g, v in m.items() if isinstance(m, dict) else ():
        ids = [in_use(s, all_) for s in (v if isinstance(v, list) else [v]) if isinstance(s, str) and s in all_]
        if ids:
            out[str(g)] = list(dict.fromkeys(ids))
    return out


def shuffle(ids, genre_id, all_=None):
    """One of a genre's styles at random, leaving out the ones its latest Reels had (half of them, so two
    styles take turns and a longer list stays both mixed and even)."""
    if len(ids) < 2:
        return ids[0]
    all_ = all_ if all_ is not None else load()
    try:
        hist = json.loads((ROOT / "history.json").read_text())
    except Exception:
        hist = []
    by_base = {base_id(i, all_): i for i in ids}
    recent = []
    for h in reversed(hist):
        b = base_id(h.get("reel_visual_style"), all_) if h.get("reel_genre") == genre_id else None
        if b in by_base and b not in recent:
            recent.append(b)
    resting = recent[:len(by_base) // 2]
    return random.choice([i for b, i in by_base.items() if b not in resting])


def for_genre(style, reason, genre_id):
    """(style, reason, by_genre). The Reel's genre has its own style, or several it shuffles between
    (optional, Styles page): it replaces a rotated or default pick. A style picked on New post or for the slot still wins."""
    if not genre_id or str(reason).startswith(EXPLICIT):
        return style, reason, False
    all_ = load()
    ids = genre_styles(all_).get(genre_id)
    if not ids:
        return style, reason, False
    why = "the style set for this genre" if len(ids) == 1 else f"shuffled from this genre's {len(ids)} styles"
    return all_[shuffle(ids, genre_id, all_)], why, True


def rotation(all_=None):
    """The styles Rotate takes turns with, in order (styles.json "rotation"; all styles if fewer than 2 are listed)."""
    all_ = all_ if all_ is not None else load()
    ids = list(dict.fromkeys(base_id(i, all_) for i in settings().get("rotation") or [] if i in all_))
    return ids if len(ids) >= 2 else [i for i, s in all_.items() if not s["look_of"]]


def last_style():
    """reel_visual_style of the latest Reel in history.json that took its style from the normal pick
    (a genre's own style doesn't move the rotation along), or None."""
    try:
        hist = json.loads((ROOT / "history.json").read_text())
    except Exception:
        return None
    for h in reversed(hist):
        if h.get("reel_visual_style") and h.get("reel_style_by") != "genre":
            return h["reel_visual_style"]
    return None


def next_in_rotation(all_=None):
    """Rotate (Harish, 2026-12-07): every Reel takes the next style after the last Reel's one."""
    order = rotation(all_)
    if not order:
        return None
    last = base_id(last_style(), all_)
    return order[(order.index(last) + 1) % len(order)] if last in order else order[0]


def rel(p):
    return pathlib.Path(p).resolve().relative_to(ROOT.resolve()).as_posix()
