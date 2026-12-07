"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

Props and effects below only show how the helpers are called. They are not default content.
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, iso, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=11)      # change the seed per Reel for a different city layout
S = render.setup(frames=FRAMES)
iso.look()

# --- SET (build a new mini city per Reel: size, block mix, water, time of day) ---
iso.sky(top="121A44", bottom="6FA0DA")   # deep blue top for the text, lighter low down
centres, lines, half = iso.board(n=4, size=1.7, road=0.5, plaza=(1, 1),
                                 kinds={(2, 0): "park", (0, 3): "towers", (1, 3): "towers", (0, 2): "towers",
                                        (2, 3): "towers", (3, 3): "shops", (3, 1): "shops", (1, 0): "houses", (2, 1): "houses"})
for k, line in enumerate(lines):
    iso.car(line, half, FRAMES, speed=0.04 + 0.006 * k, offset=k * 1.7)
iso.clouds(n=4, z=4.5, spread=9.5)
iso.lights(hero=(*centres[(1, 1)], 1.6))

# --- CHARACTERS (the buddy is a giant in the mini city) ---
b = Buddy(loc=(*centres[(1, 1)], 0.06), scale=1.5, rz=math.radians(45))
b.pose(1, FRAMES, bob=1, wave=0.6)
b.mood("happy", 1)
b.finish(FRAMES)

# --- CAMERA (true isometric; zoom with iso.zoom, slide with kit.move "drift") ---
rig = iso.camera(target=(0, 0, 3.9), scale=27.5)   # the whole island fits, text above it
iso.zoom(rig, 1, 150, 26.5)

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
