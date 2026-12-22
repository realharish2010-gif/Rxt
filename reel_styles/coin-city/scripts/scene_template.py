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
import nyc
import setlib as L
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
photo.look(sat=1.2, contrast=1.15, glare=0.05, halo=0.06)      # a camera at night: neon burns white in the tube, its colour lives in the light it throws
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(hat="beanie", scale=0.62, seed=3, **kw)


PINK, CYAN, VIOLET, AMBER = "FF2E7E", "28D8FF", "8A4DFF", "FFB03A"

# --- PLACE 1 (a New York side street after rain is one example) ---
with D.place("street", exposure=2.35, bounds=((-7.6, -5, 0), (2.4, 12, 6))):
    photo.light("night_lamps", sky=1.0, haze=0.0026, glow=("B08088", 0.012))
    nyc.avenue(width=18, walk=4.2, seed=3, stage=(-9, 1, -14, 12))      # the whole street, true size: fronts, fire escapes, shops, kerbs, lamps, parked cars
    nyc.towers(spots=[(-40, 240, 34, 30, 215, "stone"), (46, 300, 34, 32, 260, "glass"), (4, 520, 40, 34, 300, "stone"), (64, 180, 30, 28, 150, "stone")],
               area=(-300, 300, 60, 700), n=60, clear=((-36, 36, -80, 470),), seed=4)      # skyscrapers over and behind the roofs, one closing the street
    nyc.cab((-1.35, 17.5, 0), rz=0.02); nyc.manhole((0.9, 24, 0), h=4.6, r=0.5)
    photo.lamp((-8.6, 1.3, 3.7), (-5.4, 3.7, 1.1), watts=110, col="FFDCB4", angle=80, r=0.06)      # the shop's own lamp: warm light on the buddy's face
    photo.sign("wave", (-8.93, 1.4, 3.0), (1.5, 0.8), (1, 0, 0), PINK, VIOLET, 14); photo.neon([(-8.88, 2.6, 3.35), (-8.88, 6.6, 3.35)], CYAN, 12, out=(0.12, 0, 0))      # neon flat on the near front
    L.prop("trashbag", (-8.3, 6.6, 0.15), rz=0.5); L.prop("trashbag", (-7.8, 6.9, 0.15), rz=1.7); L.prop("cardboard_box_01", (-8.2, 7.5, 0.15), rz=0.3); L.prop("fire_hydrant", (-5.3, 8.6, 0.15), rz=0.2); L.prop("metal_trash_can", (-8.4, 2.4, 0.15), rz=0.4)
    photo.litter((-8.8, -3, -3, 10), 170, z=0.156, kind="garden", seed=4)
    photo.air((0, 16, 4), (18, 48, 8), 0.006, motes=0, wisps=0.8)
    b1 = hero(loc=(-5.1, 4.3, 0.15), rz=0.06)
    b1.pose(1, FRAMES, bob=0.6)
    b1.mood("happy", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (a rooftop above the same city: a genuinely different location, built to the same density) ---
with D.place("roof", exposure=3.0, bounds=((-3, -4, 0), (1.4, 6, 6))):
    photo.light("night_lamps", sky=1.2, haze=0.0028, glow=("B0809A", 0.02))
    B = L._Boxes(); iron = photo.plain("3A3D3C", 0.5, 0.6); wall = L.surface("red_brick_03", 1.1, tint="6B4A3E", keep=0.45, dirt=0.5)
    kit.plane((0, 0.5, 0), (14, 13), L.surface("concrete_floor_worn_001", 2.6, tint="7C7A76", keep=0.6, wet=0.8, relief=1.0))
    for c, s in (((0, 6.6, 0.28), (14, 0.25, 0.56)), ((-7, 0.5, 0.28), (0.25, 13, 0.56)), ((7, 0.5, 0.28), (0.25, 13, 0.56)), ((0, -6, 0.28), (14, 0.25, 0.56))):
        B.box(c, s, wall)                                                                         # a parapet all round
    B.box((3.2, 4.7, 1.35), (3.2, 3.0, 2.7), wall); B.box((3.2, 4.7, 2.74), (3.5, 3.3, 0.1), wall)      # the stair house
    B.flush("roof")
    for z in (0.85, 1.1):
        photo.cable([(-7, 6.6, z), (1.6, 6.6, z)], 0.018, sag=0, m=iron)
    for k in range(8):
        kit.cyl((-7 + k * 1.2, 6.6, 0.86), 0.016, 0.52, iron)
    nyc.block(1, 27, 17, 13, 37.4, "brick", seed=8, z=-38, shop=False, eye=(0, -2, 1), lod=0); nyc.tank((2.0, 24.5, -0.4), 1.25); photo.bulb((0.35, 21.2, 1.5), watts=60, col="FFC98A", r=0.05)      # the roof next door and its water tank
    nyc.towers(spots=[(-62, 210, 34, 30, 190, "stone"), (30, 260, 30, 30, 235, "glass"), (-6, 350, 40, 34, 290, "stone"), (66, 230, 32, 28, 185, "stone"), (12, 200, 26, 26, 128, "stone"), (-30, 190, 28, 26, 150, "slab"), (-120, 300, 36, 30, 205, "glass"),
                      (-13, 62, 20, 18, 41, "brick"), (9, 84, 22, 20, 46, "brick"), (-34, 98, 24, 22, 66, "stone"), (-70, 130, 26, 22, 74, "slab"), (64, 140, 26, 24, 82, "slab")],
               area=(-420, 420, 62, 900), n=170, h=(38, 240), clear=((-14, 14, -12, 50),), seed=6, z=-38, streets=5000)      # the streets lie 38 m below
    nyc.towers(area=(-520, 520, 400, 1150), n=95, h=(120, 300), clear=((-60, 0, 330, 380),), seed=9, z=-38, kinds=(0, 5, 5, 2))      # the far skyline
    nyc.towers(area=(-300, 300, -460, -40), n=110, h=(38, 200), seed=8, z=-38, streets=2000)      # and behind the camera, for the shots that turn round
    photo.sign("cup", (2.12, 3.14, 1.5), (0.62, 0.85), (0, -1, 0), CYAN, PINK, 36); photo.sign("arrow", (1.54, 4.5, 1.85), (1.5, 0.8), (-1, 0, 0), PINK, VIOLET, 22)
    photo.lamp((1.15, 1.75, 2.3), (-0.45, 3.6, 0.75), watts=20, col="FFCF9A", angle=95, r=0.045); photo.cable([(1.15, 1.75, 2.45), (1.75, 3.2, 2.75)], 0.012, sag=0, m=iron)
    for x in (-6.6, -2.0):                                                                        # bulbs strung between two poles and the wall
        photo.cable([(x, 6.3, 0), (x, 6.3, 2.9)], 0.03, sag=0, m=iron)
    photo.cable([(-6.6, 6.3, 2.85), (-2.0, 6.3, 2.85), (1.5, 5.4, 2.7)], 0.006, sag=0.35)
    for a, c in (((-6.6, 6.3, 2.85), (-2.0, 6.3, 2.85)), ((-2.0, 6.3, 2.85), (1.5, 5.4, 2.7))):
        for k in range(5):
            q = (k + 0.6) / 5.2; photo.bulb([a[i] + (c[i] - a[i]) * q - (0.35 * 4 * q * (1 - q) + 0.05) * (i == 2) for i in range(3)], watts=1.6, col="FFC070")
    L.prop("exterior_aircon_unit", (-2.9, 5.3, 0), rz=0.1); L.prop("exterior_aircon_unit", (-3.9, 5.35, 0), rz=-0.05); L.prop("plastic_crate_01", (-1.3, 5.6, 0), rz=0.4)
    L.prop("plastic_monobloc_chair_01", (-1.62, 2.7, 0), rz=0.8); L.prop("plastic_crate_02", (-1.75, 1.35, 0), rz=0.4); L.prop("potted_plant_04", (-1.75, 1.35, 0.3), rz=0.4)
    L.prop("potted_plant_02", (1.2, 5.8, 0), rz=0.4); L.prop("planter_box_01", (0.6, 6.2, 0), rz=0.02)
    photo.litter((-5, 2.2, -2, 6.2), 160, kind="garden", seed=3)
    photo.air((0, 2.5, 2.4), (13, 12, 4.8), 0.012, motes=0, wisps=0.7)
    b2 = hero(loc=(-0.5, 3.7, 0), rz=0.15)
    b2.pose(F(10), FRAMES, bob=0.6)
    b2.mood("determined", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "street", b1, size="wide", angle="low", move="dolly_in", open="snap")   # the style's signature: snap in from low over the wet road
D.shot(3.0, 6.5, "street", b1, size="medium", angle="eye", move="arc_left")
D.shot(6.5, 10.0, "street", b1, size="full", angle="low", move="truck_right", frame="right")
D.shot(10.0, 14.0, "roof", b2, size="wide", angle="low", move="dolly_in", into="whip")
D.shot(14.0, 17.0, "roof", b2, size="close", angle="eye", move="arc_right")
D.shot(17.0, 20.0, "street", b1, size="wide", angle="low", move="dolly_in", into="blend")   # loops to frame 1
D.finish()
kit.intro_fx(hero=(-5.1, 4.3, 1.3), cam_pos=D.cam_at(0), ground=0.15, flare=0.12)      # the cold open: rim flare, coin burst, ring; hero = the middle of the first shot's buddy

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.145)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.225, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
