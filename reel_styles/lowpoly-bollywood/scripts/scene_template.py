"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, filmi, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=3)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
S.view_settings.look = "AgX - Punchy"

# --- SET (build a new filmi place per Reel; the stage is one example) ---
filmi.sky()
filmi.stage()
filmi.beam((-6, 4, 12), (0, 1.5, 0), col="FFE9B0")
filmi.beam((6, 6, 12), (0.5, 2, 0), col="FF7AC8")
filmi.lights(hero=(0, 1.5, 1.6))

# --- CHARACTERS ---
b = Buddy(loc=(0, 1.5, 0), shades=True)
filmi.facet_buddy(b)
b.pose(1, FRAMES, bob=1, cheer=0.4)
b.mood("smug", 1)
b.finish(FRAMES)

# --- CAMERA ---
rig = kit.camera(pos=(0, -7.2, 1.3), look=(0, 2.5, 2.9), focus=(0, 1.5, 1.6), lens=28, fstop=2.0)
after = filmi.whip(rig, 1, 10)          # dramatic whip on the hook
kit.move(rig, "push_in", after + 2, 150, 0.5)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
