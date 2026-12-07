"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, retro, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=9)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
retro.look()            # CRT scanlines, colour fringing, VHS grain, PLAY display

# --- SET (build a new 90s TV place per Reel; the game show is one example) ---
kit.night_sky(top="0A0618", mid="1A0D33", horizon="2A1450", strength=0.6, light=1.0)
retro.gameshow()
retro.studio()          # the real studio around the set: truss, lamps, audience, camera, tape marks
retro.lights(hero=(0, 1.5, 1.6), power=1.3)

# --- CHARACTERS ---
b = Buddy(loc=(0, 1.5, 0), hat="beanie")
b.pose(1, FRAMES, bob=1, wave=0.5)
b.mood("grin", 1)
b.finish(FRAMES)

# --- CAMERA ---
rig = kit.camera(pos=(1.0, -7.6, 1.5), look=(-0.3, 3, 4.2), focus=(0, 1.5, 1.6), lens=24, fstop=2.2)
kit.move(rig, "push_in", 1, 150, 0.4)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
