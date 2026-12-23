"""Copy to scene.py. It only shows the ORDER of things and how they are called. The look, the place, the people and the
shot below are placeholders: decide your own from the trend or story (SKILL.md, "Decide the look first").

python reels_blender.py run <folder> -- --check 1,60,120 --out test
python reels_blender.py shots <folder>
"""
import math, os, sys
sys.path.insert(0, os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__))))
import kit, photo, render, film, adapt, dress
import setlib as L
import blocks as W                  # only for a block-game world
from actor import Actor
from typography import Overlay

FRAMES = 240                        # round(duration * 30)
F = film.Director.frame             # seconds -> frame
kit.reset(seed=11)
S = render.setup(frames=FRAMES)

# --- LOOK (first: everything built after it obeys it) ---
CAM = adapt.look("blockgame")       # a starting point + your own dials
D = film.Director(S, FRAMES, trend=True, **CAM)       # trend=True for a recreated trend; leave it out for our own stories

# --- PLACE ---
with D.place("street", exposure=-0.7):
    photo.light("afternoon", side=-1, az=60, el=38); adapt.backdrop("BFE6FF", "2F8FE8")
    W.ground((-34, 34, -12, 80), keep=[(-4.9, 4.9, -12, 80)]); W.road((0, -12), (0, 80)); W.crossing(-0.6)
    for i, y in enumerate((3, 13, 23, 34, 46)):
        W.house((-8.2, y + 3.5), math.pi / 2, wall=("F2C879", "9AD1E8", "F6A5B0")[i % 3], roof=("C2503F", "4A5A8C")[i % 2], seed=i)
        W.house((8.2, y + 3.5), -math.pi / 2, wall=("BFE3A3", "FFF1D6", "F2A65A")[i % 3], roof=("3C7A9E", "B5654A")[i % 2], seed=9 + i, shop="4ECDC4" if i == 0 else None)
        W.tree((-6.6, y - 1.2), 4.2); W.tree((6.7, y - 1.0), 4.6)
    W.flowers((-7.4, -5.2, -6, 12), 60); W.hills(); W.clouds()
    for y in (1, 11, 21): W.lamp((-4.2, y)); W.lamp((4.2, y + 5))
    W.flush(); W.car((1.6, 16), 0, "3A86C8"); W.car((-1.6, 27), math.pi, "FFD23F", "van")
    a = Actor("one", (0, 9, 0.03), body="block", top="E8503A", hair="fringe")
    a.go(1, F(3), (0, 2.5)); a.act(F(3.2), F(6), "wave"); a.face(1, "happy"); a.face(F(6), "confused"); a.act(F(6), FRAMES, "shrug")
    a.finish(FRAMES)

# --- SHOTS (the trend's own) ---
D.shot(0.0, 6.0, "street", a, size="full", move="static", pos=(0.3, -3.4, 1.3), look=(0, 3, 1.5), lens=28)     # it walks up to a fixed camera
D.shot(6.0, 8.0, "street", a, size="close", move="static")
D.finish(); adapt.ready(D)

# --- TEXT (the trend's own look; strings come from meta.json) ---
ov = Overlay(S, font="comic", outline=0.16, shadow=0.4)
ov.text("[HOOK LINE]", "line", 1, F(6), y=0.16)

render.run(S, ov, render.cli())
