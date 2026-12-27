"""A walk through the first places made from photos (a test film, not part of the style)."""
import os
import sys

sys.path.insert(0, os.environ["STYLE_SKILL"])
import engine
import kit
import places
from typography import Overlay

FRAMES = 360
F = places.Director.frame
kit.reset(seed=4)
S = engine.setup(FRAMES)
D = places.Director(S, FRAMES)

with D.place("venice", "piazza_san_marco/arcades") as at:
    b1 = at.buddy()
    b1.pose(1, FRAMES, bob=1.0, cheer=0.8)
    b1.mood("happy", 1)
    b1.finish(FRAMES)

with D.place("shops", "times_square/shops") as at:
    b2 = at.buddy(turn=6)
    b2.pose(1, FRAMES, bob=0.7, lean=0.2)
    b2.mood("shocked", 1)
    b2.finish(FRAMES)

with D.place("lake", "resting_place/cabins") as at:
    b3 = at.buddy(right=0.9, away=0.1, turn=35)
    at.walk(b3, F(3.7), F(6.0), right=-0.4, away=0.1)
    b3.pose(F(3.7), F(6.0), walk=1.0)
    b3.pose(F(6.0), FRAMES, bob=0.8)
    b3.mood("determined", 1)
    b3.finish(FRAMES)

with D.place("ballroom", "mirrored_hall/hall") as at:
    b4 = at.buddy(turn=-8)
    b4.pose(1, FRAMES, bob=0.9, wave=0.7)
    b4.mood("happy", 1)
    b4.finish(FRAMES)

with D.place("desert", "goegap_road/horizon") as at:
    b5 = at.buddy(right=-0.1, turn=10)
    b5.pose(1, FRAMES, bob=0.6, lean=0.1)
    b5.mood("worried", 1)
    b5.finish(FRAMES)

with D.place("berlin", "potsdamer_platz/avenue") as at:
    b6 = at.buddy(turn=-6)
    b6.pose(1, FRAMES, bob=1.0, cheer=0.6)
    b6.mood("happy", 1)
    b6.finish(FRAMES)

D.shot(0.0, 2.0, "venice", b1, size="medium", angle="eye", move="dolly_in")
D.shot(2.0, 4.0, "shops", b2, size="close", angle="low", move="arc_left", into="blend")
D.shot(4.0, 6.0, "lake", b3, size="full", angle="eye", move="truck_left", yaw=6, into="blend")
D.shot(6.0, 8.0, "ballroom", b4, size="medium", angle="low", move="dolly_in", into="blend")
D.shot(8.0, 10.0, "desert", b5, size="full", angle="eye", move="truck_right", into="blend")
D.shot(10.0, 12.0, "berlin", b6, size="medium", angle="eye", move="arc_right", into="blend")
D.finish()

ov = Overlay(S)
ov.text("VENICE", "line", F(0.3), F(1.9), y=0.15)
ov.text("NEW YORK", "line", F(2.3), F(3.9), y=0.15)
ov.text("THE LAKE", "line", F(4.3), F(5.9), y=0.15)
ov.text("THE BALLROOM", "line", F(6.3), F(7.9), y=0.15)
ov.text("THE DESERT", "line", F(8.3), F(9.9), y=0.15)
ov.text("BERLIN", "line", F(10.3), None, y=0.15)

engine.run(D, ov)
