"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, toy, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=5)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
S.view_settings.look = "AgX - Base Contrast"

# --- SET (build a new desk scene per Reel; these props are examples) ---
toy.studio(seamless=False)
toy.room(wall="7A8FD0")                 # a blurred room: shelf of books, window, fairy-light bokeh
toy.desk()
top = toy.base((0, 1.2, 0))
toy.package((6.5, 9.5, 0), col="FF8FB1", rz=-0.35)
toy.mug((-8, 10, 0), col="7FD6FF")
toy.plant((9.5, 12, 0))
toy.pencil((-5.5, 4.5, 0), rz=1.2)
toy.ruler((1, -2.6, 0), rz=0.12)
toy.eraser((4.4, 1.2, 0), rz=0.5)
toy.tape_roll((-4.2, 0.6, 0))
toy.paperclips((3.5, -0.6, 0))
toy.sticky((-7.5, 2.2, 0), rz=-0.2)
toy.blocks(n=4, area=((-9, -3), (5, 11)))
toy.toy_car((-10, 6, 0), rz=0.6)
toy.lights(hero=(0, 1.2, 2.2))

# --- CHARACTERS ---
b = Buddy(loc=tuple(top), hat="beanie")
toy.figure(b)
b.pose(1, FRAMES, bob=0.5)
b.mood("happy", 1)
b.finish(FRAMES)

# --- CAMERA (macro product shot) ---
rig = kit.camera(pos=(0, -16, 5.5), look=(0, 2, 2.6), focus=(0, 1.2, 2.0), lens=62, fstop=1.4)
kit.move(rig, "orbit_l", 1, 200, 0.4)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
