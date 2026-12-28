"""How a Reel opens: on a live viral trend, or on a hook of our own (Harish, 2026-12-28: "half half").
Until then every Reel opened on a trend. Trends are recognised fast but wear out, and Reels that all
open on one start to feel the same.

  draw      which of the two this Reel gets. Half and half over the last Reels, evened out inside each
            time slot and genre too, so neither half simply gets the better slot
  compare   once ENOUGH Reels are measured (at least EACH of both kinds): views and early skips of the two
            halves. A clear winner gets LEAN of the Reels, the other keeps the rest, so the comparison
            goes on and can turn round. No clear winner: still half and half

Outside the mix (not drawn, not compared): Viral Trend (always its trend), Who wins? (never one), Rich
for a night (its brief fixes the first frame; a trend comes in after it), remakes and Reels picked by hand
on the Trends page. Written to openings.json for the Analytics page. Plain arithmetic, no AI.
"""
import math
import random

from . import analyze, stats, store

FILE = "openings.json"
TREND, ORIGINAL = "trend", "original"
WINDOW = 10
ENOUGH, EACH = 20, 8
LEAN = 0.7

BLOCK = """THIS REEL OPENS ON OUR OWN HOOK, NOT ON A TREND (Harish, 2026-12-28: half of our Reels, so they don't all feel the same).
The first 2 seconds do one of these, whichever fits the story best:
- a shocking ₹ amount, with what it is for (a statement, never a guessing game)
- a character already in trouble: no build-up, the bad moment is happening on frame 1
- a question people need answered, about a person and what they did
No meme, viral phrase, catchphrase or known Reel format in the opening or as the Reel's shape, and skip the director guide's
"Trend formats" list. If the genre brief has a format of its own, that one stays. In meta.json set "viral_trend" to null."""

WRITER = ("\nThis Reel does NOT use a trend: no meme, viral phrase or known Reel format. Make about a third of the lines a shocking ₹ amount "
          "with what it is for, a third a character already in trouble, a third a question people need answered.")


def in_mix(genre):
    """Can this genre open either way?"""
    import genres
    from . import hooks
    return (genre or {}).get("id") not in genres.NO_TREND | hooks.OWN_OPENING


def _behind(past, share):
    """How many trend openings these Reels are short of their share (negative: too many)."""
    return share * len(past) - sum(h["opening"] == TREND for h in past)


def draw(history, slot=None, genre=None, share=None):
    """"trend" or "original" for the next Reel. history: published Reels and waiting spares, oldest first."""
    if share is None:
        try:
            share = compare(store.load(analyze.FILE).get("posts", []))["share"]
        except Exception as e:  # no numbers must not cost the slot its Reel
            print(f"::warning::Could not compare trend and original openings ({e})")
            share = 0.5
    past = [h for h in history if h.get("opening") in (TREND, ORIGINAL)]
    gap = _behind(past[-WINDOW:], share)
    if abs(gap) < 0.5:  # even: the slot's and the genre's own record decide who goes first
        gap = sum(_behind([h for h in past if h.get(k) == v][-WINDOW:], share)
                  for k, v in (("slot", slot), ("reel_genre", (genre or {}).get("id"))) if v)
    if abs(gap) < 1e-9:
        return TREND if random.random() < share else ORIGINAL
    return TREND if gap > 0 else ORIGINAL


def _difference(a, b):
    """Mean of a minus mean of b with its 80% range, both pulled toward their common middle (stats.py)."""
    both = a + b
    mid, sd = sum(both) / len(both), stats.spread(both)
    pull = lambda v: sum(x - mid for x in v) / (len(v) + stats.PRIOR)
    d = pull(a) - pull(b)
    se = sd * math.sqrt(1 / (len(a) + stats.PRIOR) + 1 / (len(b) + stats.PRIOR))
    return d, d - stats.Z80 * se, d + stats.Z80 * se


def compare(posts):
    """posts: analysis.json posts."""
    mine = [p for p in posts if p.get("kind") == "reel" and p.get("source") == "bot" and p.get("opening") in (TREND, ORIGINAL)]
    old = [p for p in mine if p.get("compare_at")]  # a Reel posted an hour ago would drag its half down
    side = {k: [p for p in old if p["opening"] == k] for k in (TREND, ORIGINAL)}
    log = lambda p: p["lift"][p["compare_at"]]["log"]
    hold = lambda p: (p.get("derived") or {}).get("hook_hold")
    views = lambda p: (p.get("latest") or {}).get("views")
    values = lambda f, k: [v for v in map(f, side[k]) if v is not None]
    n = {k: len(v) for k, v in side.items()}
    winner = None
    if sum(n.values()) < ENOUGH or min(n.values()) < EACH:
        verdict = (f"Too early to say: {sum(n.values())} of {ENOUGH} Reels measured ({n[TREND]} with a trend, {n[ORIGINAL]} with our own hook). "
                   "Half and half until then.")
    else:
        # +1 trend clearly better, -1 clearly worse, 0 could be chance; and which way each leans at all
        found = []
        for f in (log, hold):
            a, b = values(f, TREND), values(f, ORIGINAL)
            d, lo, hi = _difference(a, b) if min(len(a), len(b)) >= EACH else (0, 0, 0)
            found.append((1 if lo > 0 else -1 if hi < 0 else 0, d))
        clear = {c for c, _ in found if c}
        if len(clear) == 1:
            way = clear.pop()
            if all(d * way >= 0 for _, d in found):  # one clearly better and the other not pointing the other way
                winner = TREND if way > 0 else ORIGINAL
        name = {TREND: "Trend openings", ORIGINAL: "Our own hooks"}
        verdict = (f"{name[winner]} do better on views and early skips, so they now get about {round(LEAN * 10)} in 10 Reels." if winner
                   else "No clear winner on views and early skips yet. Still half and half.")
    share = LEAN if winner == TREND else 1 - LEAN if winner == ORIGINAL else 0.5
    rows = [{"metric": m, "label": label, **{k: stats.median(values(f, k)) for k in side}}
            for m, label, f in (("views", "Views", views), ("hook_hold", "Kept past 3 seconds", hold))]
    return {"updated_at": store.iso(), "made": {k: sum(p["opening"] == k for p in mine) for k in side}, "measured": n,
            "winner": winner, "share": round(share, 2), "verdict": verdict, "metrics": rows}


def run():
    out = compare(store.load(analyze.FILE).get("posts", []))
    store.save(FILE, out)
    print("Openings:", out["verdict"])
    return out
