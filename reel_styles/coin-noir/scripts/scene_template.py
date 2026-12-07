"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, noir, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
noir.look()             # black and white, gold kept, grain and vignette

# --- SET (build a new place per Reel; the alley is one example) ---
noir.alley(frames=FRAMES, lamps=2)
noir.lights(hero=(-0.6, 1.4, 1.5))

# --- CHARACTERS AND PROPS ---
b = Buddy(loc=(-0.6, 1.4, 0), hat="beanie")
b.pose(1, FRAMES, bob=0.6)
b.mood("smug", 1)
b.finish(FRAMES)

# --- CAMERA ---
rig = kit.camera(pos=(0.6, -8.8, 1.6), look=(-0.2, 2.0, 2.3), focus=(-0.6, 1.4, 1.5), lens=35, fstop=1.4)
kit.move(rig, "push_in", 1, 150, 0.5)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.13)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.21, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
