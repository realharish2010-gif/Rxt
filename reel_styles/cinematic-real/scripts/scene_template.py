"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
python reels_blender.py shots <folder>          the shot list and the film check

Two places and the shots below only show how the helpers are called. They are not default
content: pick the places and shots from the story (reel_helpers/cinematography/SKILL.md).
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import math
import kit, real, render, film, dress
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
real.look(exposure=-0.3)   # full-colour film grade: teal shadows, amber highlights, halation, grain
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(scale=0.62, seed=3, **kw)


# --- PLACE 1 (a real place the story starts in; the living room is one example) ---
with D.place("home", exposure=-0.3, bounds=((-3.2, -3.9, 0), (3.2, 5.9, 3.05))):   # stay inside the walls
    kit.night_sky(top="1A2238", mid="3A3A55", horizon="C9875E", strength=0.4, light=0.08)
    real.room(frames=FRAMES, tube=False, lamp_power=420)
    real.dining_edge((1.55, 0.7, 0), rz=0.3)     # out-of-focus foreground for depth
    real.B.flush("fg")
    # production design (dress.py): this family's things on the walls and floor, a shelf, a plant by the lens
    dress.wall(-3.2, -0.9, 5.88, "home", seed=2)
    dress.wall(-2.5, 4.5, 3.18, "home", facing=-1, side=True, seed=3)     # the right wall (x = 3.18, facing in)
    dress.shelves((-3.0, 1.2, 0), "home", w=1.0, h=1.8, rz=math.pi / 2, seed=4)   # against the left wall
    dress.floor((-2.8, 2.8, -3.0, 5.4), "home", n=10, keep=[(-0.9, 3.5, 1.1), (-1.5, 3.2, 1.0), (1.55, 0.7, 1.0)], seed=5)
    dress.near((-2.2, -1.2, 0), "plant", s=1.1)
    dress.flush("home_dressing")
    real.lights(hero=(-0.9, 3.5, 0.9), power=0.5)
    b1 = hero(loc=(-0.9, 3.5, 0), rz=0.4)
    b1.pose(1, FRAMES, bob=0.6, lean=0.2)
    b1.mood("worried", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (where the story moves next: a genuinely different location) ---
with D.place("lane", exposure=-0.5, bounds=((-3.2, -6, 0), (3.2, 40, 18))):
    kit.night_sky(top="0B1020", mid="1A2238", horizon="4A3A5A", strength=0.5, light=0.06)
    real.alley(frames=FRAMES, depth=40, lamps=1, clutter=0.8)
    # the lane is lived in: washing and bulbs strung across, crates by a door, the city beyond its end
    dress.overhead(-3.2, 3.2, 6.0, 4.2, "washing", sag=0.4)
    dress.overhead(-3.2, 3.2, 11.0, 5.0, "bulbs", y1=12.5, sag=0.6)
    dress.floor((-3.0, 3.0, 3.5, 20), "street", n=10, keep=[(0.3, 1.5, 1.2), (-0.4, 2.6, 1.0)], seed=8)
    dress.near((2.1, -1.8, 0), "crates", rz=0.3)
    dress.backdrop(40, width=50, rows=2, seed=9)
    dress.flush("lane_dressing")
    real.lights(hero=(0.3, 1.5, 0.9), power=0.6)
    b2 = hero(loc=(0.3, 1.5, 0), rz=-0.2)
    b2.walk_to(F(10), F(13), (-0.4, 2.6)); b2.pose(F(10), F(13), walk=1.0); b2.pose(F(13), FRAMES, bob=0.8)
    b2.mood("determined", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "home", b1, size="medium", angle="eye", move="dolly_in")   # the style's "reveal" opener: glide past the foreground, focus pulls to the face
D.shot(3.0, 6.5, "home", b1, size="close", angle="low", move="arc_left")
D.shot(6.5, 10.0, "home", b1, size="medium", angle="low", move="truck_right", frame="right")
D.shot(10.0, 14.0, "lane", b2, size="full", angle="low", move="track", into="defocus")
D.shot(14.0, 17.0, "lane", b2, size="establishing", angle="high", move="crane_down")
D.shot(17.0, 20.0, "home", b1, size="wide", angle="high", move="dolly_in", into="dip")   # loops to frame 1
D.finish()

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
