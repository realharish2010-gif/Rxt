"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,40,150,330 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
python reels_blender.py shots <folder>          the shot list and the film check

Places, characters, vehicles and shots below only show how the helpers are called. They are not
default content: build the places, people and the vehicle or the dominant 3D thing from the story.
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, photo, render, film, inked
import setlib as L
import village as V
from typography import Overlay

FRAMES = 600                    # round(duration * 30)
F = film.Director.frame         # seconds -> frame
kit.reset(seed=11)              # change the seed per Reel
S = render.setup(frames=FRAMES)
inked.look(warmth=0.17, contrast=1.25)         # a camera, not a filter: true light, lens glare, a photographic tone curve, deep focus
D = film.Director(S, FRAMES)
OPEN = inked.opening()          # "vehicle" or "run": THIS Reel's opening. Never choose it yourself.
RED, CREAM = "A3202B", "EFE3C8"


# --- PLACE 1: where the story opens (an example: a red-and-cream village square on a sunny morning after rain) ---
with D.place("square", exposure=-0.2):
    photo.light("golden", side=1, az=74, el=30, haze=0.003)                      # one sun, low from the right: long shadows, lit characters
    fino = inked.Cutout("fino", (0.2, 0.4, 0), look=inked.MR_FINO, seed=1)       # Mr. Fino, the hero (people first, plants last)
    # the ground: true cobbles where the camera is near, the same stone as a flat surface further out
    V.cobbles((-7.5, 6.5, -3.4, 6.2), step=0.016, hollows=((1.5, -0.7, 1.1, 0.055), (-2.6, 1.9, 0.9, 0.05)), water=-0.014)
    kit.plane((0, 6, -0.03), (44, 44), L.surface("cobblestone_floor_08", 2.4))
    photo.horizon(44, seed=5)                                                    # never a bare edge: trees and hazy hills all round
    # one dominant colour + cream: red shutters, red cloth, cream walls
    h1 = V.house((-13.5, 6.4, 0), 0, 7.0, 4.6, door=(3.4,), windows=((1.3, 1.5), (5.5, 1.5)), upper=(1.3, 3.4, 5.5), seed=2)
    h2 = V.house((-6.5, 6.7, 0), 0, 5.6, 5.6, wall=("peeling_painted_wall", 3.2, "D9A878", .5), door=(1.5,), windows=((3.9, 1.5),), upper=(1.5, 3.9), seed=5)
    V.awning(h2, 2.6, 5.2, seed=3)
    V.house((-1.5, 21, 0), 0.1, 7.2, 5.4, wall=("damaged_plaster", 3.2, "E2CDA6", .5), wood="7E2A28", door=(3.4,), windows=((1.3, 1.5), (5.6, 1.5)), upper=(1.3, 3.4, 5.6), seed=7)
    V.stall((6.4, 6.9, 0), 0, 3.0, seed=8)
    L.prop("CoffeeCart_01", (7.6, 5.9, 0), rz=-0.3); photo.steam((7.5, 5.7, 1.3), h=1.1, r=0.05, density=0.9)
    for x, y, h, k in ((4.6, 10.5, 6.8, 0), (10.5, 8.5, 7.4, 1), (7.5, 15, 8, 0), (-15.5, 9, 8, 1), (3.4, 17, 7, 1)):
        photo.tree((x, y, 0), h, k, rz=x * 2 + y)
    L.prop("painted_wooden_bench", (-2.2, 6.1, 0)); L.prop("wooden_crate_01", (5.2, 4.9, 0), rz=1.2); L.prop("wicker_basket_01", (5.2, 4.9, .3), rz=.4)
    L.prop("wooden_barrels_01", (3.7, 6.4, 0), rz=.5); L.prop("metal_jug", (-1.2, 5.7, 0), rz=1, h=.5)
    for x, y, m, s in ((-6.2, 6.1, "potted_plant_02", 1.0), (-4.2, 6.2, "planter_pot_clay", 1.3), (-0.6, 6.3, "potted_plant_01", .9), (4.6, 6.2, "potted_plant_02", 1.1), (-8.0, 5.8, "potted_plant_01", 1.0)):
        L.prop(m, (x, y, 0), rz=x + y, s=s)
    photo.ivy((-1.2, 6.68), (-2.4, 6.68), up=4.6, normal=(0, -1, 0), seed=3)
    V.bunting((-7, 6.2, 4.4), (6.6, 3.6, 4.6), 36, cols=(RED, CREAM), seed=1); V.bunting((-3, 6.4, 5.2), (9, 9.5, 5.0), 34, cols=(RED, CREAM), seed=2)
    photo.cover((-12, -1, 5.7, 6.5), "cracks", 6, seed=11, scale=.9, dry=.3); photo.litter((-7, 6.5, -2.4, 6), 500, kind="garden", seed=4)
    photo.air((0, 7, 3.4), (22, 20, 7.4), 0.022, col="FFE6C4", motes=80, wisps=.6)
    if OPEN == "vehicle":
        # the opening: he arrives in a vehicle that fits the story (here the ready roadster)
        car = inked.Roadster(paint_col="9E1B2B")
        car.skid_in(F(0.0), F(1.6), start=(-7.6, 2.2), stop=(0.2, 0.9), yaw0=0, yaw1=-32)
        fino.ride(car)
        fino.face(1, eyes="smug", mouth="smirk")
        fino.gesture(F(1.7), "finger", "left")
    else:
        # the opening: he runs in, gravel flying at every step, while one dominant 3D thing pulls the
        # eye (here a huge runaway barrel rolling after him; build what the story needs)
        fino.base = inked.Vector((-6, 0.4, 0))
        fino.run(F(0.0), F(1.8), to=(0.2, 0.4))
        inked.run_gravel(fino, F(0.0), F(1.8))
        fino.face(1, eyes="squeeze", mouth="wide", brows=8)
        fino.face(F(1.9), eyes="surprised", mouth="small")
        fino.gesture(F(1.9), "palm", "both")
        bx = lambda k: -11 + 9.6 * min(1, max(0, (k - 1) / F(2.5)))     # x of the barrel at frame k
        big = inked.barrel((bx(1), 2.6, 1.25), 1.2, 2.1)
        for k in range(F(0.0), F(2.5) + 1):
            big.location = (bx(k), 2.6, 1.25); big.rotation_euler = (0, (bx(k) + 11) / 1.25, 0)
            big.keyframe_insert("location", frame=k); big.keyframe_insert("rotation_euler", frame=k)
        inked.dust(lambda f: inked.Vector((bx(f) - .4, 2.3, 0.05)), F(0.0), F(2.5), every=2, size=2.0)
    fino.talk(F(2.0), F(4.0))

# --- PLACE 2: a genuinely different place and time of day ---
# (A real Reel in this style has AT LEAST 4 places, each a different location and light; this
#  template shows 2 to keep it short. Add place 3, 4, ... the same way.)
with D.place("home", exposure=3.1, bounds=((-1.8, -2.4, 0), (1.8, 3.2, 2.7))):   # stay inside the walls
    photo.room(3.9, 3.3, 2.78, back=2.6, wall=("painted_plaster_wall", "EFE3C8"), dado=("blue_plaster_weathered", "2E6B4F"),
               floor=("terrazzo_tiles", "B9AE9C"), polish=-0.3, windows=((-1, 1.6, 1.62, 1.5, 1.4), (1, -1.0, 1.25, 1.5, 2.3)), bars="grille")
    photo.light("window_shafts", side=-1, az=73, el=20, sky=2.0)                 # the sun falls beside Meera, never on her white face, and its bounce lights her
    photo.air((0, 0.6, 1.4), (3.55, 5.2, 2.75), 0.045)
    t = L.prop("painted_wooden_table", (-0.7, 2.75, 0), s=0.8)
    for k, (x, kind) in enumerate(((-0.7, "pot"), (-0.35, "jar"), (0.0, "jar"), (0.3, "tumbler"), (0.42, "tumbler"))):
        photo.vessel(kind, L.on(t, x, 0.12 - 0.07 * (k % 3)), rot=(0, 0, k))
    L.shelf((1.3, 3.0, 0), "kitchen", 0.0)
    photo.cloth("towel", (-1.0, 2.25, 0.77), "fabric_pattern_05", "2E6B4F")
    L.prop("wooden_stool_01", (-0.65, 1.35, 0), rz=0.4); L.prop("wicker_basket_01", (-0.75, 0.05, 0), rz=0.5); L.prop("wall_clock", (-1.2, 3.27, 2.15))
    photo.cable([(1.0, 3.26, 1.5), (0.6, 3.2, 1.0), (0.2, 3.1, 0.85)], 0.005, wob=0.012)
    photo.stains(-1.8, 1.8, 3.3, 2.2, 2.75, n=8, strength=0.3); photo.litter((-1.8, 1.8, -0.5, 2.6), 300)
    meera = inked.Cutout("meera", (0.5, 1.35, 0), look=dict(hair="bob", hair_col="#1E1A1C", outfit="saree",
                         outfit_col="#2E6B4F", accent_col="#C9A24A", bindi=True), seed=2)
    meera.face(1, eyes="surprised", mouth="wide", brows=10, brow_up=25)
    meera.gesture(F(5.2), "mouth", "right")

# --- SHOTS: hard cuts every 1-2.5 s inside a place, a smooth change into another; every shot moves; about one in four is a big reveal ---
# The opening shot: a vehicle is framed on the spot where it stops, so it skids INTO the composition;
# a runner is tracked ("track") so whatever chases or passes them stays in frame.
if OPEN == "vehicle":
    D.shot(0.0, 2.0, "square", (0.2, 0.9, 0), height=2.0, size="full", angle="eye", move="dolly_in+arc_left", amount=1.4)
else:
    D.shot(0.0, 2.0, "square", fino, size="full", angle="low", move="track+arc_left", amount=1.2, frame="right")  # room behind him for the chaser
# Film from the sun's side (yaw towards it, 10 to 35), so the front of the cutouts is lit.
D.shot(2.0, 3.6, "square", fino, size="medium", angle="eye", move="dolly_in", yaw=24)
D.shot(3.6, 5.0, "square", fino, size="wide", angle="low", move="truck_right", yaw=12, frame="left")
D.shot(5.0, 7.0, "home", meera, size="medium", angle="eye", move="dolly_in", amount=0.8, yaw=-14, into="blend")
inked.ready(FRAMES)            # before D.finish(): cameras follow the cutouts
D.finish()
inked.finish(D, FRAMES)         # after D.finish(): cutouts face the camera filming them
inked.sparkle(D, meera, 5.3, offset=(0.42, 0, 0.36))    # a 2D idea/shine sparkle over her head

# --- CAPTIONS (strings come from the script; these are placeholders) ---
ov = Overlay(S)
ov.text("[FIRST LINE OF THE SCRIPT]", "caption", 1, F(2.0))
ov.text("[NEXT LINE]", "caption", F(2.0), F(3.6))

render.run(S, ov, render.cli())
