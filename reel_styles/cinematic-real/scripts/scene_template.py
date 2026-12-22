"""Copy to scene.py and edit only the marked blocks. Run through the pipeline:
python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
python reels_blender.py shots <folder>          the shot list and the film check

The two places and the shots below only show how the helpers are called (a real Reel has about
4 places, so the film check of this template fails on that). They are not default content: pick the places and shots from the story (reel_helpers/cinematography/SKILL.md).
"""
import os, sys
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import math
import kit, photo, real, render, film, dress
import setlib as L
from buddy import Buddy
from typography import Overlay

FRAMES = 600            # round(duration * 30)
F = film.Director.frame # seconds -> frame
kit.reset(seed=11)      # change the seed per Reel for a different layout
S = render.setup(frames=FRAMES)
photo.look(warmth=0.2)  # a camera, not a filter: true light, lens glare, a photographic tone curve, deep focus
D = film.Director(S, FRAMES)


def hero(**kw):         # the same buddy in every place: same arguments every time
    return Buddy(scale=0.62, seed=3, **kw)


# --- PLACE 1 (a real place the story starts in; an old kitchen in morning sun is one example) ---
with D.place("home", exposure=3.1, bounds=((-1.8, -2.4, 0), (1.8, 3.2, 2.7))):   # stay inside the walls
    photo.room(3.9, 3.3, 2.78, back=2.6, wall=("painted_plaster_wall", "E8E8E0"), dado=("blue_plaster_weathered", "6F9C95"),
               floor=("terrazzo_tiles", "B9AE9C"), polish=-0.3, windows=((-1, 1.45, 1.72, 1.2, 1.15), (1, -1.35, 1.25, 1.1, 2.3)), bars="grille")      # the second one, behind the camera, is an open door: soft light for the near half
    photo.light("window_shafts", side=-1, az=73, el=24, sky=1.2)      # the sun through that window; everything else is its bounce
    photo.air((0, 0.6, 1.4), (3.55, 5.2, 2.75), 0.045)
    # furnish it: a counter, shelves, then many small things, each at its own angle
    t = L.prop("painted_wooden_table", (-0.7, 2.75, 0), s=0.8)
    for k, (x, kind) in enumerate(((-0.7, "pot"), (-0.35, "jar"), (0.0, "jar"), (0.3, "tumbler"), (0.42, "tumbler"))):
        photo.vessel(kind, L.on(t, x, 0.12 - 0.07 * (k % 3)), rot=(0, 0, k))
    photo.vessel("kadhai", L.on(t, 0.6, 0.1), photo.plain("1E1C1A", 0.6, 0.5))
    L.shelf((1.3, 3.0, 0), "kitchen", 0.0)
    photo.cloth("towel", (-1.0, 2.25, 0.77), "fabric_pattern_05", "9C4A3C")
    L.prop("wooden_stool_01", (-0.55, 1.2, 0), rz=0.4); L.prop("wicker_basket_01", (-0.62, 0.05, 0), rz=0.5)
    L.prop("wall_clock", (-1.2, 3.27, 2.15)); L.prop("wooden_bucket_01", (1.35, 0.55, 0), rz=0.9, h=0.46)
    photo.cloth("heap", (1.05, 0.95, 0), "hessian_230", "A79068", s=0.75)
    photo.bulb((0.4, 1.9, 2.3), watts=0.2, cord=0.45)
    photo.cable([(1.0, 3.26, 1.5), (0.6, 3.2, 1.0), (0.2, 3.1, 0.85)], 0.005, wob=0.012)
    photo.stains(-1.8, 1.8, 3.3, 2.2, 2.75, n=8, strength=0.3)
    photo.litter((-1.8, 1.8, -0.5, 2.6), 400)
    b1 = hero(loc=(0.6, 1.85, 0), rz=-0.1)
    b1.pose(1, FRAMES, bob=0.6, lean=0.2)
    b1.mood("worried", 1)
    b1.finish(FRAMES)

# --- PLACE 2 (where the story moves next: a genuinely different location, time of day and light) ---
with D.place("road", exposure=0.1):
    photo.light("golden", side=1, az=112, el=24)
    b2 = hero(loc=(0.3, 1.7, 0), rz=-0.1)      # before the plants: a full place is slower to add to
    way = photo.bend(turn=-15, start=9, y1=62); photo.road(way)       # it bends out of sight: nobody sees it end
    for off in (-2.05, 2.05):
        photo.road_paint([(x + off, y) for x, y in way], w=0.11)
    photo.horizon(42, clear=way)                                                 # always outdoors: trees and hills all round
    photo.cover((-6, -2.0, -2, 9), "overgrown", 30, seed=2, dry=0.35); photo.cover((2.0, 4.5, -2, 9), "meadow", 34, seed=3, dry=0.35)
    photo.cover((-7, -2.2, 9, 24), "overgrown", 7, seed=4, dry=0.4, scale=1.5); photo.cover((2.2, 7, 9, 24), "overgrown", 7, seed=5, dry=0.4, scale=1.4)
    for k, (x, y, h) in enumerate(((-4.2, 7, 6.5), (5.2, 5, 6.2), (-6, 14, 8), (5.4, 13, 7.4), (-7, 22, 8), (4.2, 23, 8.5))):
        photo.tree((x, y, 0), h, k, rz=k * 2.1)
    posts = [(-2.9, 3.5), (-3.4, 17), (-6.2, 31), (-11, 45)]
    for x, y in posts:
        L.prop("electric_pole", (x, y, 0), rz=0.1 * y)
    photo.wires([(-2.7, -10, 5.9)] + [(x, y, 5.9) for x, y in posts], n=7, sag=0.55, drops=0)
    photo.litter((-2.3, 2.3, -2, 14), 500, kind="garden")
    photo.air((0, 18, 5), (30, 48, 11), 0.003, motes=0)
    b2.walk_to(F(10), F(13), (-0.4, 2.6)); b2.pose(F(10), F(13), walk=1.0); b2.pose(F(13), FRAMES, bob=0.8)
    b2.mood("determined", 1)
    b2.finish(FRAMES)

# --- SHOTS (cover the whole Reel; cut on the story's beats) ---
D.shot(0.0, 3.0, "home", b1, size="medium", angle="eye", move="dolly_in")   # the style's "reveal" opener: glide past the foreground, focus pulls to the face
D.shot(3.0, 6.5, "home", b1, size="close", angle="low", move="arc_left")
D.shot(6.5, 10.0, "home", b1, size="medium", angle="low", move="truck_right", frame="right")
D.shot(10.0, 14.0, "road", b2, size="full", angle="low", move="track", yaw=-8, into="defocus")   # keep the lens over the road, clear of the plants
D.shot(14.0, 17.0, "road", b2, size="establishing", angle="high", move="crane_down")
D.shot(17.0, 20.0, "home", b1, size="wide", angle="high", move="dolly_in", into="dip")   # loops to frame 1
D.finish()

# --- TEXT (strings come from the script given to you; these are placeholders) ---
ov = Overlay(S)
ov.text("[HOOK LINE 1]", "line", 1, 90, y=0.14)
ov.text("[HOOK LINE 2]", "line", 5, 90, y=0.22, hi="[KEY]", pop="slam")

render.run(S, ov, render.cli())
