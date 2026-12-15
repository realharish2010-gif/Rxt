"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
python reels_blender.py shots <folder>          the shot list and the film check

Two places and the shots below only show how the helpers are called. They are not default
content: pick the places and shots from the story (reel_helpers/cinematography/SKILL.md).
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import math, random
import kit, retro, render, film
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=9)       # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
retro.look()            # CRT scanlines, colour fringing, VHS grain, PLAY display
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(hat="beanie", seed=3, **kw)


# --- PLACE 1 (the game show is one example) ---
with D.place("gameshow"):
    kit.night_sky(top="0A0618", mid="1A0D33", horizon="2A1450", strength=0.6, light=1.0)
    retro.gameshow()
    retro.studio()          # the real studio around the set: truss, lamps, audience, camera, tape marks
    retro.lights(hero=(0, 1.5, 1.6), power=1.3)
    b1 = hero(loc=(0, 1.5, 0))
    b1.pose(1, FRAMES, bob=1, wave=0.5)
    b1.mood("grin", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (the news desk: another studio set, built to the same density) ---
with D.place("newsdesk"):
    kit.night_sky(top="02060F", mid="061A33", horizon="0B2A4F", strength=0.6, light=0.8)
    S_ = retro.SHOW
    kit.plane((0, 8, 0), (40, 30), kit.mat("0E1424", 0.15))
    kit.plane((0, 9, 8), (40, 20), kit.mat(S_["blue"], 0.5), rot=(math.pi / 2, 0, 0))
    for k in range(26):
        retro.star((random.uniform(-14, 14), 8.8, random.uniform(1.5, 14)), random.uniform(0.2, 0.5), random.choice(["cyan", "gold"]))
    kit.ball((5.5, 8.4, 5.5), 2.4, kit.mat(S_["cyan"], 0.3, emit=0.4, sample=False))      # spinning-globe backdrop
    kit.cube((0, 3.0, 0.55), (5.5, 1.4, 1.1), kit.mat(S_["violet"], 0.25, coat=0.6), bev=0.12)   # the desk
    kit.cube((0, 2.28, 0.6), (5.2, 0.04, 0.22), kit.glow(S_["hot"], 6))
    for x in (-4.5, 4.5):                                                   # blank monitors
        kit.cube((x, 4.5, 2.2), (2.4, 0.3, 1.6), kit.mat("15151A", 0.4))
        kit.cube((x, 4.33, 2.2), (2.1, 0.02, 1.3), kit.glow(S_["cyan"], 2.5))
    retro.studio(audience=False)
    retro.lights(hero=(0, 3.6, 1.6), power=1.1)
    kit.cube((0, 3.9, 0.175), (2.6, 1.6, 0.35), kit.mat(S_["purple"], 0.4))   # the anchor's riser
    b2 = hero(loc=(0, 3.9, 0.35))   # on a riser behind the desk, like an anchor
    b2.pose(F(10), FRAMES, bob=0.5, point=0.4)
    b2.mood("determined", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; a studio crew: locked off, cut like a vision mixer) ---
D.shot(0.0, 3.0, "gameshow", b1, size="full", angle="eye", move="dolly_in")   # the style's "rush" opener: a studio crash zoom
D.shot(3.0, 6.5, "gameshow", b1, size="close", move="pedestal_up")
D.shot(6.5, 10.0, "gameshow", b1, size="establishing", angle="high", move="crane_down")
D.shot(10.0, 14.0, "newsdesk", b2, size="medium", angle="high", move="dolly_in", into="dip")
D.shot(14.0, 17.0, "newsdesk", b2, size="close", angle="eye", move="pedestal_up", frame="center", into="smash")   # the reveal: a vision-mixer hard cut
D.shot(17.0, 20.0, "gameshow", b1, size="wide", angle="eye", move="dolly_in", into="cut")
D.finish()

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
