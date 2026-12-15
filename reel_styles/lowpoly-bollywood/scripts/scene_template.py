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
import math, random
import kit, filmi, render, film, dress
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=5)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
filmi.look()            # polished-game finish: warm/cool grade, soft bloom, vignette, faint grain
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    b = Buddy(seed=3, **kw)
    filmi.facet_buddy(b)
    return b


# --- PLACE 1 (the lakeside valley is one example) ---
with D.place("lake"):
    filmi.day_sky()
    filmi.sun(strength=3.6, elev=22, azim=-48, col="FFD6A0")   # low warm sun, long shadows
    filmi.valley(frames=FRAMES, clouds=10)   # a fuller sky: the low opener sees a lot of it
    # production design: someone camps here (a fire, a boat's crates, a flag line between two posts)
    C = filmi.Facets(var=0.12)
    filmi.campfire(C, (2.2, 3.0, 0))
    C.flush("camp")
    dress.near((-2.4, -1.6, 0), "crates", rz=0.5, s=0.9)
    dress.overhead(-4, 4, 5.5, 2.6, "bunting", sag=0.45)
    dress.flush("camp_dressing")
    kit.area("hero_key", (-3, -4, 5), (0, 1.5, 1.4), 600, "FFF0DC", 3)
    b1 = hero(loc=(0, 1.5, 0))
    b1.pose(1, FRAMES, bob=1, wave=0.5)
    b1.mood("happy", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (a village square: a genuinely different landscape, same faceted look) ---
with D.place("village"):
    filmi.day_sky(top="2A6FB8", mid="5A9BD4", horizon="CDE7F2")
    filmi.sun(strength=3.4, elev=30, azim=40, col="FFE2B8")
    V = filmi.Facets(var=0.1)
    ground = lambda x, y: 0.0 if abs(x) < 9 and y < 14 else max(abs(x) - 9, y - 14, 0) * 0.25
    V.surface(24, 22, 2.0, (-24, -8), ground, lambda x, y, z, s: "dirt" if abs(x) < 4 and y < 10 else random.choice(("grass", "meadow")))
    for x, y, rz in ((-7, 6, 0.3), (7, 7, -0.3), (-3.5, 12, 0.1), (4, 13, -0.1)):
        filmi.cabin(V, (x, y, 0), w=3.4, d=3.0, rz=rz)
    V.cone((0, 5, 0.4), 1.0, 1.0, 0.8, "rock", seg=8)                       # the village well
    V.cone((0, 5, 1.5), 1.2, 0.1, 0.7, "roof2", seg=6)
    for k in range(40):
        x = random.uniform(-22, 22); y = random.uniform(16, 40)
        filmi.pine(V, (x, y, ground(x, y)), random.uniform(3.5, 6.5))
    for k in range(10):
        filmi.leaf_tree(V, (random.choice((-1, 1)) * random.uniform(9, 14), random.uniform(0, 12), 0), random.uniform(2.4, 3.4))
    filmi.fence(V, (-9, -1, 0), (-4, -1, 0)); filmi.fence(V, (4, -1, 0), (9, -1, 0))
    filmi.scatter(V, ground, area=(-12, 12, -2, 14), tufts=160, flowers=60, bushes=10, shrooms=6, keep=((0, 2.5, 2.5), (0, 5, 1.8)))
    V.flush("village")
    dress.overhead(-7, 7, 6.5, 3.4, "bunting", y1=7.0, sag=0.6)               # festival bunting across the square
    dress.overhead(-3.5, 4, 12.5, 3.0, "bunting", y1=13.0, sag=0.5)
    dress.floor((-8, 8, 0.5, 10), "shop", n=10, keep=[(0, 2.5, 2.2), (0, 5, 1.8), (-0.5, 2.0, 1.5)], seed=41)   # baskets and crates by the doors
    dress.flush("square_dressing")
    kit.area("hero_key2", (3, -4, 5), (0, 2.5, 1.4), 600, "FFF0DC", 3)
    b2 = hero(loc=(1.5, 2.5, 0), rz=0.3)
    b2.walk_to(F(10), F(13), (-0.5, 2.0)); b2.pose(F(10), F(13), walk=1); b2.pose(F(13), FRAMES, cheer=0.6)
    b2.mood("grin", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "lake", b1, size="wide", angle="low", move="arc_left")   # opens with the style's "drop" opener
D.shot(3.0, 6.5, "lake", b1, size="medium", angle="eye", move="dolly_in")
D.shot(6.5, 10.0, "lake", b1, size="close", move="arc_right")
D.shot(10.0, 14.0, "village", b2, size="wide", angle="high", move="track+truck_left", into="whip_left")
D.shot(14.0, 17.0, "village", b2, size="full", angle="low", move="dolly_out")
D.shot(17.0, 20.0, "lake", b1, size="establishing", angle="high", move="crane_down", into="whip_right")
D.punch(15.0)
D.finish()

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")
render.run(S, ov, render.cli())
