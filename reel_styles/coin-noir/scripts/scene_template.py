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
import kit, photo, render, film, dress
import setlib as L
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
photo.look(mono=True, contrast=1.25, grain=0.013, glare=0.045)      # black and white film; only gold keeps its colour
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(hat="beanie", scale=0.62, seed=3, **kw)


# --- PLACE 1 (a street in the rain is one example) ---
with D.place("street", exposure=3.6, bounds=((-1.7, -4, 0), (1.7, 16, 5))):
    photo.light("night_lamps", sky=0.9, haze=0.012)
    L.lane(width=5.2, y0=-7, y1=30, paving="cobblestone_floor_08", walls=("worn_brick_wall", "painted_brick", "worn_plaster_wall"), floors=(3, 5),
           lit=0.16, wet=0.9, walk=0.8, ground="doors", seed=12, lamps=False, keep=((0.9, 3.0, 1.0), (-1.4, 4.6, 1)))
    photo.post(-2.05, 5.4, 4.3, reach=0.95, side=1, watts=90, angle=100)              # the lamp whose cone the rain falls through
    photo.lamp((2.45, 2.6, 2.6), (-0.35, 4.4, 0.9), watts=34, angle=62, r=0.045)      # over a door on the right: it lights the buddy, hard, from one side
    photo.post(2.0, 17, 4.5, reach=0.9, side=-1, watts=150, angle=105)                # one more far down the street, for depth
    photo.lamp((-2.45, 11, 2.9), (-1.7, 11, 0), watts=24, angle=95)
    photo.wires([(-2.4, y, 5.6 + 0.2 * (y % 3)) if k % 2 else (2.4, y, 6.0) for k, y in enumerate((-4, 3, 8, 14, 22))], n=4, sag=0.35, drops=0.2)
    L.prop("metal_trash_can", (2.05, 2.3, 0.12), rz=0.4); L.prop("trashbag", (1.75, 2.75, 0.02), rz=1.2)
    L.prop("wooden_crate_01", (-1.95, 2.6, 0.12), rz=1.4); L.prop("wooden_crate_02", (-1.98, 1.4, 0.12), rz=0.1, s=0.8)
    photo.litter((-2.2, 2.2, -3, 9), 160, kind="garden", seed=4)
    photo.stains(1.5, 14, 2.58, 0.3, 3.2, n=16, side=True, seed=4)
    photo.air((0, 11, 3.2), (5.4, 34, 6.4), 0.035, motes=0, wisps=0.8)
    photo.rain(1.0, wind=0.6)
    b1 = hero(loc=(-0.35, 4.4, 0), rz=0.2)
    b1.pose(1, FRAMES, bob=0.5)
    b1.mood("smug", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (a detective's office: a genuinely different location, lit only by the street outside and a desk lamp) ---
with D.place("office", exposure=4.4, bounds=((-1.8, -2.6, 0), (1.8, 3.3, 2.8))):
    photo.room(4.0, 3.5, 3.0, back=3.0, wall=("worn_plaster_wall", "B9B4A8"), dado=("dark_wood", "5A4A3C"), dado_h=1.05, floor=("wood_floor_worn", "6B5540"),
               ceiling="C9C2B2", polish=0.25, windows=((-1, 0.45, 1.75, 1.7, 1.55), (-1, 2.55, 1.75, 0.9, 1.55)), bars="slats")
    photo.light("night_lamps", sky=1.6, haze=0.004)
    # the street lamp outside: through the blinds onto the buddy (window, buddy and lamp stand in one line)
    photo.lamp((-5.6, -2.55, 3.75), (0.1, 2.1, 1.1), watts=1500, angle=34, r=0.045, hood=None)
    photo.air((0, 0.3, 1.5), (3.9, 6.3, 2.95), 0.11, motes=0, wisps=0.55)              # cigarette-thick air: this is what makes the stripes hang in the room
    z, iron = 0.79, photo.plain("2A2C2B", 0.45, 0.4)
    L.prop("metal_office_desk", (0.95, 2.05, 0), rz=-0.05); L.prop("SchoolChair_01", (1.2, 2.75, 0), rz=0.3)
    photo.lamp((1.02, 1.92, z + 0.40), (0.80, 1.75, z), watts=5.5, angle=110, r=0.028)
    photo.cable([(1.3, 2.25, z), (1.31, 2.23, z + 0.32), (1.05, 1.96, z + 0.58)], 0.008, sag=0, m=iron); kit.cyl((1.3, 2.25, z + 0.012), 0.075, 0.024, iron)
    L.prop("office_notepads", (0.75, 1.8, z), rz=0.4, s=0.6); L.prop("clipboard", (0.35, 1.75, z), rz=0.5); L.prop("binder_notebook", (0.42, 2.25, z), rz=-0.3)
    L.prop("book_encyclopedia_set_01", (1.55, 2.25, z), rz=0.1, s=0.9); L.prop("standing_picture_frame_01", (0.18, 2.2, z), rz=0.4)
    photo.vessel("tumbler", (0.55, 2.02, z), photo.plain("C9D2D2", 0.05)); photo.vessel("bottle", (1.62, 1.9, z), photo.plain("3A2A12", 0.06))
    L.prop("drawer_cabinet", (-0.05, 3.2, 0)); L.prop("steel_frame_shelves_01", (1.25, 3.2, 0)); L.prop("cardboard_box_01", (-0.1, 3.2, 1.9), rz=0.2)
    L.row(["binder_notebook", "book_encyclopedia_set_01", "cardboard_box_01", "book_encyclopedia_set_01"], (0.8, 3.2, 1.18), (1.7, 3.2, 1.18), gap=0.03, seed=2, s=0.8, fill=0.95)
    L.prop("vintage_suitcase", (-1.25, 3.1, 0), rz=0.2); L.prop("wall_clock", (-1.05, 3.48, 2.15)); L.prop("hanging_picture_frame_02", (-1.2, 3.48, 1.55), rot=(0, 0.03, 0))
    L.prop("ceiling_fan", (0.1, 1.5, 2.45), rz=0.4); L.prop("ArmChair_01", (1.5, -0.15, 0), rz=-1.9)
    photo.litter((-1.9, 1.9, -1.5, 3.3), 160, seed=5)
    b2 = hero(loc=(-0.42, 1.75, 0), rz=0.1)
    b2.pose(F(10), FRAMES, bob=0.4, lean=0.2)
    b2.mood("worried", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "street", b1, size="wide", angle="low", move="dolly_in")   # the style's "rise" opener: up out of the wet street
D.shot(3.0, 6.5, "street", b1, size="medium", angle="high", move="dolly_in")
D.shot(6.5, 10.0, "street", b1, size="full", angle="low", move="truck_right", frame="right")
D.shot(10.0, 14.0, "office", b2, size="wide", angle="low", move="dolly_in", into="dip")
D.shot(14.0, 17.0, "office", b2, size="close", angle="eye", move="arc_left")
D.shot(17.0, 20.0, "street", b1, size="wide", angle="low", move="dolly_in", into="dip")   # loops to frame 1
D.finish()

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.145)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.225, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
