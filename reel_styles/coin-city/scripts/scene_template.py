"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames

The tower, counter and confetti below only show how the helpers are called.
They are not default content: use them only when the story and genre ask.
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, city, real, render
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
kit.reset(seed=7)       # change the seed per Reel for a different city layout
S = render.setup(frames=FRAMES)
real.look(split=0.7, warmth=0.8, halation=0.6, grain=0.014, exposure=0.6, vignette=0.6)   # film finish

# --- SET (vary per Reel: street or rooftop, density, cars, people) ---
city.street(frames=FRAMES, cars=10, people=8, steam=True)   # near=70 adds real kerbside detail
kit.night_sky()
kit.hero_lights(hero=(0, 1.2, 1.5))

# --- CHARACTERS AND PROPS ---
b = Buddy(loc=(-0.9, 1.2, 0), hat="beanie")
b.hop(20)
kit.shockwave((-0.9, 1.2, 0.05), 30)
b.pose(1, 300, bob=1)
b.mood("happy", 1); b.mood("shocked", 330); b.mood("grin", 344)
b.pose(300, FRAMES, cheer=1)
kit.tower(1.3, 1.4, 22, grow=(60, 330))
kit.confetti((0.2, 1.2, 2.2), 330)
kit.rays((0.2, 6, 3.4), 330)
b.finish(FRAMES)

# --- CAMERA ---
rig = kit.camera(pos=(0, -9.8, 2.4), look=(0.1, 1.2, 2.5), focus=(0, 1.2, 1.5))
after = kit.intro(rig, hero=(-0.9, 1.2, 1.5))   # flashy cold open, first ~0.5 s
kit.move(rig, "push_in", after, 90, 0.8)
kit.move(rig, "drift", 90, 320)
kit.punch(rig, 330)
kit.move(rig, "pull_back", 335, 420, 0.6)

# --- TEXT (all strings and numbers come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")
ov.text("[HOOK LINE 3]", "line", 9, 90, y=0.30, pop="slam")
ov.text("[LABEL TEXT]", "label", 90)
ov.counter(100, 1234567, 100, 330)
ov.text("[SMALL PRINT LINE]", "small", 100)

render.run(S, ov, render.cli())
