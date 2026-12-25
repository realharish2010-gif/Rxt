"""tryout.py: films the coin buddy at every spot of a new place from three camera positions, the way a Reel would.

photo_places.py copies this file as scene.py into a folder with spots.json (["place/spot", ...]) and has the frames in the
middle of the shots drawn: the pictures a new place is judged by. The first two seconds only take the opening's effects.
"""
import json
import os
import pathlib
import sys

sys.path.insert(0, os.environ["STYLE_SKILL"])
import engine
import kit
import places
from typography import Overlay

SPOTS = json.loads(pathlib.Path("spots.json").read_text())
SHOTS = [dict(size="full", angle="eye", yaw=-8, move="dolly_in"), dict(size="medium", angle="low", yaw=10, move="truck_right"),
         dict(size="wide", angle="eye", yaw=0, move="truck_left")]
FRAMES = 60 + 30 * len(SHOTS) * len(SPOTS)
kit.reset(seed=11)
S = engine.setup(FRAMES)
D = places.Director(S, FRAMES)
who = {}
for s in SPOTS:
    with D.place(s.replace("/", "_"), s) as at:
        who[s] = b = at.buddy()
        b.pose(1, FRAMES, bob=.6)
        b.mood("happy", 1)
        b.finish(FRAMES)
first = SPOTS[0]
D.shot(0.0, 2.0, first.replace("/", "_"), who[first], size="full")
t = 2.0
for s in SPOTS:
    for kw in SHOTS:
        D.shot(t, t + 1.0, s.replace("/", "_"), who[s], into="cut", **kw)
        t += 1.0
D.finish()
engine.run(D, Overlay(S))
