"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
python reels_blender.py shots <folder>          the shot list and the film check

The two places and the shots below only show how the helpers are called (a real Reel has about
4 places, so the film check of this template fails on that). They are not default content: pick the places and shots from the story (reel_helpers/cinematography/SKILL.md).
The tower, counter and confetti only show how the helpers are called; use them only when
the story and genre ask.
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import kit, city, real, render, film, dress
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=7)       # change the seed per Reel for a different city layout
S = render.setup(frames=FRAMES)
real.look(split=0.7, warmth=0.8, halation=0.6, grain=0.014, exposure=0.6, vignette=0.6)   # film finish
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(hat="beanie", seed=3, **kw)


# --- PLACE 1 (vary per Reel: street, market, metro, parking garage...) ---
with D.place("street"):
    city.street(frames=FRAMES, cars=10, people=8, steam=True)   # near=70 adds real kerbside detail
    kit.night_sky()
    kit.hero_lights(hero=(-0.9, 1.2, 1.5))
    b1 = hero(loc=(-0.9, 1.2, 0))
    b1.hop(20)
    b1.pose(1, FRAMES, bob=1)
    b1.mood("happy", 1); b1.mood("shocked", F(6))
    b1.finish(FRAMES)

# --- PLACE 2 (a genuinely different location the story moves to) ---
with D.place("rooftop"):
    city.rooftop(frames=FRAMES)
    kit.night_sky(top="05081A", mid="141B44", horizon="5A3A6A")
    # production design: someone lives up here (dress.py): festive bulbs strung over the
    # roof, crates and a plastic stool, potted plants near the lens
    dress.overhead(-6, 6, 1.5, 3.2, "bulbs", y1=3.0, sag=0.5)
    dress.floor((-6, 6, -2.5, 2.0), "street", n=12, keep=[(0.5, 0.0, 1.4), (2.4, 0.5, 0.8)], seed=12)   # beside and behind him, not between him and the lens
    dress.near((-1.9, -4.2, 0), "plant", s=1.2)
    dress.near((3.7, -4.0, 0), "crates", rz=0.3, s=0.75)
    dress.flush("roof_dressing")
    kit.hero_lights(hero=(0.5, 0.0, 1.5))
    b2 = hero(loc=(0.5, 0.0, 0), rz=-0.3)
    b2.pose(F(10), FRAMES, cheer=1)
    b2.mood("grin", 1)
    kit.tower(2.4, 0.5, 22, grow=(F(11), F(16)))
    kit.confetti((0.6, 0.2, 2.2), F(16))
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "street", b1, size="full", angle="low", move="dolly_in", open="snap")
D.shot(3.0, 6.0, "street", b1, size="wide", angle="high", move="crane_down", frame="left")
D.shot(6.0, 10.0, "street", b1, size="close", move="arc_right")
D.shot(10.0, 14.0, "rooftop", b2, size="establishing", angle="high", move="crane_down", into="whip_right")   # every change of place is smooth
D.shot(14.0, 17.0, "rooftop", b2, size="medium", angle="low", move="dolly_in")
D.shot(17.0, 20.0, "rooftop", b2, size="close", move="static", frame="center", into="smash")   # the reveal lands punched in
D.punch(16.0)
D.finish()
kit.intro_fx(hero=(-0.9, 1.2, 1.5), cam_pos=D.cam_at(0))   # the cold open's coin burst, rim flare and ring

# --- TEXT (all strings and numbers come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")
ov.text("[HOOK LINE 3]", "line", 9, 90, y=0.30, pop="slam")
ov.text("[LABEL TEXT]", "label", 90)
ov.counter(100, 1234567, 100, 330)
ov.text("[SMALL PRINT LINE]", "small", 100)

render.run(S, ov, render.cli())
