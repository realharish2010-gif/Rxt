"""A complete small Reel in this style. Copy it to scene.py and change it: the places, the acting, the shots and the text
come from your story. (python reels_blender.py stills <folder> 1 60 100 150 230 320 previews it.)"""
import os
import sys

sys.path.insert(0, os.environ["STYLE_SKILL"])
import engine
import kit
import places
import setlib as L
from typography import Overlay

FRAMES = 360                        # round(duration * 30)
F = places.Director.frame           # seconds -> frame
kit.reset(seed=11)                  # another seed per Reel
S = engine.setup(FRAMES)
D = places.Director(S, FRAMES)

# --- PLACES: choose spots (SKILL.md lists them), put the characters in, let them act for the whole Reel ---
with D.place("crossing", "times_square/crossing") as at:
    b1 = at.buddy()
    b1.pose(1, FRAMES, bob=1.0, cheer=0.8)
    b1.mood("happy", 1)
    b1.finish(FRAMES)

with D.place("shops", "times_square/shops") as at:
    b2 = at.buddy(turn=6)
    b2.pose(1, FRAMES, bob=0.7, lean=0.2)
    b2.mood("shocked", 1)
    b2.finish(FRAMES)

with D.place("avenue", "times_square/above") as at:
    b3 = at.buddy(turn=-10)
    b3.pose(1, FRAMES, bob=0.6)
    b3.mood("worried", 1)
    b3.finish(FRAMES)

with D.place("trail", "mountains/trail_morning") as at:
    b4 = at.buddy(right=1.5, away=-0.2, turn=-40)
    at.walk(b4, F(5.6), F(8.2), right=-0.3, away=0.2)
    b4.pose(F(5.6), F(8.2), walk=1.0)
    b4.pose(F(8.2), FRAMES, bob=0.8)
    b4.mood("determined", 1)
    b4.finish(FRAMES)

with D.place("firs", "mountains/firs_morning") as at:
    b5 = at.buddy(right=-0.2)
    b5.pose(1, FRAMES, bob=1.0, wave=0.7)
    b5.mood("happy", 1)
    b5.finish(FRAMES)
    L.prop("vintage_suitcase", at.at(right=1.0, away=0.15), rz=at.facing(-25))     # one real thing the story needs

# --- SHOTS: cover the whole Reel, cut on the story's beats ---
D.shot(0.0, 2.2, "crossing", b1, size="medium", angle="eye", move="dolly_in")
D.shot(2.2, 4.2, "shops", b2, size="close", angle="low", move="arc_left", into="blend")
D.shot(4.2, 6.2, "avenue", b3, size="wide", angle="high", move="crane_up", into="blend")
D.shot(6.2, 8.8, "trail", b4, size="full", angle="eye", move="truck_left", into="blend")
D.shot(8.8, 12.0, "firs", b5, size="medium", angle="eye", move="dolly_in", into="blend")
D.finish()

# --- TEXT: every string also in meta.json, word for word ---
ov = Overlay(S)
ov.text("PAYDAY!", "hero", 1, F(2.1), y=0.17, hi="PAYDAY!")
ov.text("EVERY SCREEN", "line", F(2.5), F(4.2), y=0.15, pop="slam")
ov.text("WANTS IT", "line", F(2.9), F(4.2), y=0.23, hi="WANTS", pop="slam")
ov.text("ALL OF IT", "line", F(4.5), F(6.1), y=0.15, hi="ALL", pop="slam")
ov.text("SO I LEFT", "line", F(6.6), F(8.7), y=0.17, hi="LEFT")
ov.text("NOTHING TO BUY", "line", F(9.2), None, y=0.15)
ov.text("UP HERE", "line", F(9.8), None, y=0.23, hi="HERE", pop="slam")

engine.run(D, ov)
