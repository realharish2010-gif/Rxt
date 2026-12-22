"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
python reels_blender.py shots <folder>          the shot list and the film check

The two places and the shots below only show how the helpers are called (a real Reel has about
4 places, so the film check of this template fails on that). They are not default content: pick the places and shots from the story (reel_helpers/cinematography/SKILL.md).
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import math
import kit, photo, render, film
import tv
import setlib as L
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=9)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
tv.look()               # a studio camera with a star filter, recorded on tape; PLAY in the corner
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(hat="beanie", scale=0.62, seed=3, **kw)


# --- PLACE 1 (a game show is one example) ---
with D.place("show", exposure=2.1, bounds=tv.BOUNDS):
    tv.show(rings=(tv.AMBER, tv.PINK, tv.CYAN))      # round stage, curtains, neon, televisions, desk, mirror ball, foil confetti
    b1 = hero(loc=(0.25, 1.75, 0.30), rz=-0.06)
    b1.pose(1, FRAMES, bob=0.6, wave=0.6)
    b1.mood("grin", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (a news studio: a genuinely different set, built to the same density) ---
with D.place("news", exposure=2.1, bounds=tv.BOUNDS):
    tv.news()                                        # curved desk, oak slats, lit panels, a wall of televisions, clocks
    b2 = hero(loc=(0, 3.35, 0.60))                   # behind the desk, like an anchor
    b2.pose(F(10), FRAMES, bob=0.5, point=0.4)
    b2.mood("determined", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; a studio crew: locked off, cut like a vision mixer) ---
D.shot(0.0, 3.0, "show", b1, size="wide", angle="eye", move="dolly_in")       # the style's "rush" opener: a studio crash zoom
D.shot(3.0, 6.5, "show", b1, size="close", move="pedestal_up")
D.shot(6.5, 10.0, "show", b1, size="establishing", angle="high", move="crane_down")
D.shot(10.0, 14.0, "news", b2, size="full", angle="eye", move="dolly_in", into="dip")
D.shot(14.0, 17.0, "news", b2, size="close", angle="eye", move="pedestal_up", frame="center", into="smash")   # the reveal: a vision-mixer hard cut
D.shot(17.0, 20.0, "show", b1, size="wide", angle="eye", move="dolly_in", into="blend")   # loops to frame 1
D.finish()
tv.glitch(F(9.8), 9)                                 # the tape slips once, as the programme changes

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.145)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.225, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
