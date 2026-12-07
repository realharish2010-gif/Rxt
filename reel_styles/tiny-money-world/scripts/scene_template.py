"""Copy to scene.py and edit only the marked blocks.
blender -b -P scene.py -- --check 1,200,500,740 --out test
blender -b -P scene.py -- --start 1 --end 47 --out frames
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, buddy, sets, render
from typography import Overlay

kit.reset(seed=7)
S = render.setup(frames=750)

# --- SET (vary per Reel) ---
sets.SETS["street"]()
kit.sky(hdri=os.environ.get("HDRI"))
kit.lights()
kit.dust(frames=S.frame_end)

# --- PROPS AND BUDDY ---
kit.stack(1.45, 1.55, 32, grow=(150, 520))
kit.stack(0.65, 2.1, 12); kit.stack(2.1, 1.0, 6); kit.stack(-1.7, 0.7, 1)
b = buddy.build(left="idle", right="up", mood="happy")
buddy.animate(b, 1, S.frame_end, wave_arm=1, hop_at=(525,))
kit.coin_burst((1.45, 1.4, 3.5), 520)

# --- CAMERA ---
rig = kit.camera()
kit.move(rig, "push_in", 1, 150)
kit.move(rig, "pull_up", 450, 540)

# --- TEXT (all strings and numbers come from the script given to you; these are placeholders) ---
S_ov = Overlay(S)
S_ov.text("[LABEL TEXT]", "label", 1)
S_ov.counter(1000, 1234567, 150, 520)
S_ov.text("[SMALL PRINT LINE ONE]", "small", 150, y=0.33)
S_ov.text("[SMALL PRINT LINE TWO]", "small", 150, y=0.37)

render.run(S, S_ov, render.cli())
