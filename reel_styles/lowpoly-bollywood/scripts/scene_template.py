"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, filmi, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=5)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = -0.35

# --- SET (build a new low-poly place per Reel; the lakeside valley is one example) ---
filmi.day_sky()
filmi.sun(elev=32, azim=-40)
filmi.valley(frames=FRAMES)
kit.area("hero_key", (-3, -4, 5), (0, 1.5, 1.4), 600, "FFF0DC", 3)

# --- CHARACTERS ---
b = Buddy(loc=(0, 1.5, 0))
filmi.facet_buddy(b)
b.pose(1, FRAMES, bob=1, wave=0.5)
b.mood("happy", 1)
b.finish(FRAMES)

# --- CAMERA ---
rig = kit.camera(pos=(0.8, -9.5, 2.0), look=(0, 4, 3.4), focus=(0, 1.5, 1.4), lens=26, fstop=4.0)
kit.move(rig, "push_in", 1, 150, 0.3)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")
render.run(S, ov, render.cli())
