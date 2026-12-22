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
import kit, noir, render, film, dress
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
noir.look()             # black and white, gold kept, grain and vignette
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(hat="beanie", scale=0.62, seed=3, **kw)


# --- PLACE 1 (the alley is one example) ---
with D.place("alley", exposure=0.25, bounds=((-3.2, -9, 0), (3.2, 60, 20))):
    noir.alley(frames=FRAMES, lamps=3)
    noir.lights(hero=(-0.6, 1.4, 1.5))
    b1 = hero(loc=(-0.6, 1.4, 0))
    b1.pose(1, FRAMES, bob=0.6)
    b1.mood("smug", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (a detective's office at night: a genuinely different location, built to the same density) ---
with D.place("office", bounds=((-3.4, -3.5, 0), (3.4, 4.3, 3.1))):
    kit.night_sky(top="05060A", mid="0C0E14", horizon="1A1C22", strength=0.2, light=0.03)
    noir.office(hero=(-1.2, 1.6))      # any other room: L.shell(...) (set-library) and furnish it the same way
    # production design (dress.py) on top: this man's pinboard, cables, a chair back close to the lens
    dress.wall(-1.2, 3.2, 3.36, "office", facing=-1, side=True, seed=6)      # the right wall (x = 3.36, facing in)
    dress.near((1.9, -0.6, 0), "chair", rz=2.6)
    dress.flush("office_dressing")
    noir.lights(hero=(-1.2, 1.6, 1.0), power=0.4)
    b2 = hero(loc=(-1.2, 1.6, 0), rz=0.3)   # beside the desk, not behind it
    b2.pose(F(10), FRAMES, bob=0.4, lean=0.2)
    b2.mood("worried", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "alley", b1, size="full", angle="low", move="dolly_in")   # the style's "rise" opener: up out of the wet street
D.shot(3.0, 6.5, "alley", b1, size="close", angle="high", move="static", rack=[(5.0, (0, 8, 2))], focus=None)
D.shot(6.5, 10.0, "alley", b1, size="wide", angle="eye", move="crane_up")
D.shot(10.0, 14.0, "office", b2, size="medium", angle="eye", move="dolly_in", into="dip")
D.shot(14.0, 17.0, "office", b2, size="close", angle="low", move="arc_left", roll=7)
D.shot(17.0, 20.0, "alley", b1, size="full", angle="low", move="dolly_in", into="dip")   # loops to frame 1
D.finish()

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.13)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.21, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
