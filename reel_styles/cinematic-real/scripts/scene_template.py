"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Places, props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, real, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
real.look(exposure=-0.3)   # full-colour film grade: teal shadows, amber highlights, halation, grain

# --- SET (build a new real place per Reel; the living room is one example) ---
kit.night_sky(top="1A2238", mid="3A3A55", horizon="C9875E", strength=0.4, light=0.08)
real.room(frames=FRAMES, tube=False, lamp_power=420)
real.dining_edge((1.55, 0.7, 0), rz=0.3)     # out-of-focus foreground for depth
real.B.flush("fg")
real.lights(hero=(-0.9, 3.5, 0.9), power=0.5)

# --- CHARACTERS ---
b = Buddy(loc=(-0.9, 3.5, 0), scale=0.62, rz=0.4)
b.pose(1, FRAMES, bob=0.6, lean=0.2)
b.mood("worried", 1)
b.finish(FRAMES)

# --- CAMERA ---
rig = kit.camera(pos=(1.3, -0.4, 1.1), look=(-1.0, 4.2, 1.0), focus=(-0.9, 3.5, 0.7), lens=30, fstop=2.0)
kit.move(rig, "push_in", 1, 150, 0.4)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
