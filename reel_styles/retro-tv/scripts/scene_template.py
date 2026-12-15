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
import kit, retro, render, film, dress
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
    # production design (dress.py): a painted city skyline flat behind the stage, a marquee of bulbs
    # and bunting over it, and flight cases near the lens (the stage floor itself stays clear)
    dress.backdrop(11.0, width=40, rows=2, scale=0.3, seed=24)                  # the painted city skyline flat behind the stage
    dress.overhead(-9, 9, 4.5, 5.6, "bulbs", sag=0.6)
    dress.overhead(-9, 9, 6.5, 7.2, "bunting", sag=0.4)
    dress.overhead(-7, 7, 9.0, 3.4, "bulbs", sag=0.3)                          # a low string across the back of the stage
    dress.near((-2.2, -3.2, 0), "crates", rz=0.4)
    dress.flush("stage_dressing")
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
    # the newsroom behind the anchor: tape shelves, a pinned-up wall, a bulb string, a lamp near the lens
    dress.shelves((-2.6, 6.2, 0), "studio", w=2.0, h=2.4, seed=31)
    dress.shelves((2.6, 6.2, 0), "office", w=2.0, h=2.4, seed=32)
    dress.wall(-6, 6, 8.85, "office", z0=0.4, z1=3.2, density=0.8, seed=33)
    dress.overhead(-6, 6, 5.5, 4.2, "bulbs", sag=0.4)
    dress.near((-1.8, -0.8, 0), "lamp")
    for r in range(3):                                                         # the wall of monitors behind the anchor
        for c in range(5):
            x, z = -2.4 + c * 1.2, 2.2 + r * 0.95
            dress.B.box((x, 8.7, z), (1.1, 0.5, 0.85), kit.mat("15151A", 0.4))
            dress.B.box((x, 8.44, z), (0.95, 0.02, 0.7), kit.glow(random.choice([S_["cyan"], S_["blue"], S_["hot"], "F2F2F2"]), 2.2))
    dress.flush("news_dressing")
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
