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
import kit, render, film, inked
from typography import Overlay

FRAMES = 600                    # round(duration * 30)
F = film.Director.frame         # seconds -> frame
kit.reset(seed=11)              # change the seed per Reel
S = render.setup(frames=FRAMES)
inked.look()
D = film.Director(S, FRAMES)
OPEN = inked.opening()          # "vehicle" or "run": THIS Reel's opening. Never choose it yourself.

LOOK_A = dict(hair="quiff", hair_col="#46302A", outfit="jacket", outfit_col="#2C3C70", accent_col="#C42E34", tie=True)

# --- PLACE 1: where the story opens (an example: a red-and-cream market lane at midday) ---
with D.place("lane", exposure=0.0):
    inked.sky("day"); inked.sun("day", az=-52); inked.ground("dirt"); inked.pebbles()
    inked.clouds("day")
    inked.street(-12, 14, y=8.5, accent="B5283A")            # one dominant local colour + cream
    for x in (-6.8, -2.8, 1.1, 4.9, 8.7):
        inked.tree((x, 14.5, 0))
    inked.lantern((3.4, 4.6, 0))
    inked.sign((-0.2, 8.38, 3.1)).text("[SIGN TEXT FROM META]")   # in-world text: must be in meta.json
    ravi = inked.Cutout("ravi", (0.15, 0, 0), look=LOOK_A, time="day", seed=1)
    if OPEN == "vehicle":
        # the opening: he arrives in a vehicle that fits the story (here the ready roadster)
        car = inked.Roadster(paint_col="9E1B2B")
        car.skid_in(F(0.0), F(1.6), start=(-14, -2.5), stop=(0.3, -0.1), yaw0=0, yaw1=208)
        ravi.ride(car)
        ravi.face(1, eyes="smug", mouth="smirk")
        ravi.gesture(F(1.7), "finger", "left")
        hero = car.rig
    else:
        # the opening: he runs in, gravel flying at every step, while one dominant 3D thing pulls the
        # eye (here a huge runaway barrel rolling after him; build what the story needs)
        ravi.base = inked.Vector((-6, -0.5, 0))
        ravi.run(F(0.0), F(1.8), to=(0.15, 0))
        inked.run_gravel(ravi, F(0.0), F(1.8))
        ravi.face(1, eyes="squeeze", mouth="wide", brows=8)
        ravi.face(F(1.9), eyes="surprised", mouth="small")
        ravi.gesture(F(1.9), "palm", "both")
        bx = lambda k: -12 + 10.5 * min(1, max(0, (k - 1) / F(2.5)))     # x of the barrel at frame k
        big = inked.cyl((bx(1), 2.0, 1.4), 1.4, 2.2, inked.dark_wood("7A3E22"), rot=(math.pi / 2, 0, 0))
        for k in range(F(0.0), F(2.5) + 1):
            big.location = (bx(k), 2.0, 1.4); big.rotation_euler = (math.pi / 2, -(bx(k) + 12) / 1.4, 0)
            big.keyframe_insert("location", frame=k); big.keyframe_insert("rotation_euler", frame=k)
        inked.dust(lambda f: inked.Vector((bx(f), 2.0, 0.05)), F(0.0), F(2.5), every=2, size=2.0)
        hero = ravi
    ravi.talk(F(2.0), F(4.0))

# --- PLACE 2: a genuinely different place and time of day ---
# (A real Reel in this style has AT LEAST 4 places, each a different location and light; this
#  template shows 2 to keep it short. Add place 3, 4, ... the same way.)
with D.place("home", exposure=-0.2):
    inked.sky("sunset"); inked.sun("sunset", az=-150); inked.ground("floor")
    inked.rim((1.5, 3.0, 2.6), (0, 0, 1.4))
    inked.street(-8, 8, y=6, wall=("F2E6C8", "EEDDBB"), accent="1F3A6B")
    meera = inked.Cutout("meera", (0.0, 0, 0), look=dict(hair="bob", hair_col="#1E1A1C", outfit="saree",
                         outfit_col="#2E6B4F", accent_col="#C9A24A", bindi=True), time="sunset", seed=2)
    meera.face(1, eyes="surprised", mouth="wide", brows=10, brow_up=25)
    meera.gesture(F(5.2), "mouth", "right")

# --- SHOTS: hard cuts every 1-2.5 s, every shot moves; about one in four is a big reveal ---
# The opening shot: a vehicle is framed on the spot where it stops, so it skids INTO the composition;
# a runner is tracked ("track") so whatever chases or passes them stays in frame.
if OPEN == "vehicle":
    D.shot(0.0, 2.0, "lane", (0.3, -0.1, 0), height=2.2, size="full", angle="eye", move="dolly_in+arc_left", amount=1.6)
else:
    D.shot(0.0, 2.0, "lane", ravi, size="wide", angle="low", move="track+arc_left", amount=1.2, frame="right")  # room behind him for the chaser
D.shot(2.0, 3.6, "lane", ravi, size="medium", angle="eye", move="dolly_in")
D.shot(3.6, 5.0, "lane", ravi, size="close", angle="low", move="truck_right")
D.shot(5.0, 7.0, "home", meera, size="medium", angle="eye", move="dolly_out", amount=1.4)
inked.ready(FRAMES)            # before D.finish(): cameras follow the cutouts
D.finish()
inked.finish(D, FRAMES)         # after D.finish(): cutouts face the camera filming them
inked.sparkle(D, meera, 5.3)    # a 2D idea/shine sparkle over her head

# --- CAPTIONS (strings come from the script; these are placeholders) ---
ov = Overlay(S)
ov.text("[FIRST LINE OF THE SCRIPT]", "caption", 1, F(2.0))
ov.text("[NEXT LINE]", "caption", F(2.0), F(3.6))

render.run(S, ov, render.cli())
