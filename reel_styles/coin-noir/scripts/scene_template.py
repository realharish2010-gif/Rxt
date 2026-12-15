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
import kit, noir, render, film, dress
from mathutils import Vector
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

# --- PLACE 2 (a detective's office: a genuinely different location, built to the same density) ---
with D.place("office", bounds=((-3.4, -3.5, 0), (3.4, 4.3, 3.1))):
    kit.night_sky(top="05060A", mid="0C0E14", horizon="1A1C22", strength=0.2, light=0.03)
    wall = noir.brick("6A6058", scale=0.8, wet=0.0, side="y")
    kit.cube((0, 4.5, 1.6), (7, 0.2, 3.2), wall)
    for sx in (-1, 1):
        kit.cube((sx * 3.5, 0.5, 1.6), (0.2, 8, 3.2), wall)
    kit.plane((0, 0.5, 0), (7, 8), kit.mat("2A2420", 0.35, bump=0.3, scale=6))
    wood = kit.mat("3A2A20", 0.4)
    kit.cube((0.6, 1.6, 0.76), (1.8, 0.9, 0.06), wood)                      # desk
    for x in (-0.25, 1.45):
        kit.cube((x, 1.6, 0.37), (0.08, 0.85, 0.74), wood)
    kit.cube((-2.6, 3.9, 0.7), (0.6, 0.5, 1.4), kit.mat("4A4C50", 0.35, 0.8))  # filing cabinet
    for k in range(6):                                                       # files on the desk
        kit.cube((1.1, 1.5 + k * 0.03, 0.8 + k * 0.012), (0.32, 0.24, 0.01), kit.mat("C8C2B5", 0.8), rz=0.1 * k)
    # production design, in three layers (dress.py): the back wall and shelves behind him, the
    # things people leave on floors and desks around him, and something soft near the lens
    dress.shelves((1.6, 4.15, 0), "office", w=1.6, h=2.2, seed=4)            # files, ledgers, boxes
    dress.wall(-3.3, 0.7, 4.38, "office", seed=5)                            # pinboard, frames, switchboard, conduit
    dress.wall(-3.0, 4.2, -3.38, "office", facing=1, side=True, seed=6)      # the left wall too (x = -3.38, facing in)
    dress.floor((-3.0, 3.0, 0.4, 4.0), "office", keep=[(-1.2, 1.6, 0.6), (0.6, 1.6, 1.0)], seed=7)
    dress.overhead(-3.2, 3.2, 3.2, 2.85, "cables", sag=0.25)
    dress.near((1.9, -0.6, 0), "chair", rz=2.6)                              # a chair back close to the lens
    dress.flush("office_dressing")
    noir.lamp_at(Vector((0.9, 1.8, 1.5)), energy=420)                       # desk lamp
    noir.blind_light((-3.0, 4.0, 2.6), (-0.6, 4.3, 1.4), energy=2600)       # blind stripes on the wall behind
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
