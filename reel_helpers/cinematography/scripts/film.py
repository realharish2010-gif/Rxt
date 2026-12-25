"""film.py: the shared camera crew and location manager for every Blender Reel style.

A style decides how the world LOOKS (its kit, materials, light, grade, characters). This module
decides how it is FILMED: several real places per Reel, a shot list with proper shot sizes,
angles and motivated camera moves, rack focus, and clean transitions between shots and places.
It never draws text and never touches the story.

    import film
    D = film.Director(S, FRAMES)              # after render.setup() and the style's look()

    with D.place("kitchen", exposure=-0.4):   # everything built inside belongs to this place
        kit.night_sky(...)                    # its own sky/world light
        ...set, props, lights...
        b1 = hero(loc=(0, 3, 0), rz=0.3)      # the same character, built the same way in each place

    with D.place("street"):
        ...

    D.shot(0.0, 3.2, "kitchen", b1, size="wide", angle="high", move="dolly_in")
    D.shot(3.2, 6.0, "kitchen", b1, size="close", move="arc_left", into="cut")
    D.shot(6.0, 9.5, "street", b2, size="establishing", angle="low", move="crane_down", into="whip")
    ...
    D.finish()                                # before render.run(...)

Places are built on top of each other at the origin; only the place of the current shot is
rendered (its collection, its world, its exposure), so a place costs build time but no render
time while it is off screen. Every camera pose is computed and baked per frame from the shot
list, so any frame renders the same on any machine. finish() writes film.json (the shot list and
a PASS/FAIL check) next to scene.py and prints it; `python reels_blender.py shots <folder>` shows it.
"""
import bpy, json, math, os, time
from mathutils import Vector, Quaternion

FPS = 30
UP = Vector((0, 0, 1))

# shot size: (frame height as a multiple of the subject's height, where the eye looks on the
# subject as a share of its height, base f-stop). Tuned for the 9:16 frame: the frame is narrow,
# so a round character fills its width long before its height (the buddy is ~0.8 h wide).
SIZES = {
    "establishing": (12.0, 0.50, 8.0),   # the whole place, the character small in it
    "wide":         (6.5, 0.50, 5.6),    # the character and the space round it
    "full":         (3.4, 0.55, 3.2),    # head to toe with room
    "medium":       (2.4, 0.60, 2.4),    # body and face, legs may crop
    "close":        (1.65, 0.60, 2.0),   # the face fills most of the width
    "ecu":          (0.95, 0.62, 1.8),   # eyes and mouth, edges cropped
}
# where the subject's eye line sits, from the top (text lives between 0.12 and 0.62, so faces go low)
SCREEN_Y = {"establishing": 0.62, "wide": 0.64, "full": 0.66, "medium": 0.66, "close": 0.68, "ecu": 0.6}
ORDER = ["establishing", "wide", "full", "medium", "close", "ecu"]

# set design check: the share of a wide/medium frame that must be dressed (props and structure count
# fully; textured, per-face coloured or mirror surfaces half; open sky a quarter). Close shots need 60%
# of it. The retro studio's glossy grid stage floor is part of its look, so it needs less.
SET_NEED = {"default": 0.45, "retro-tv": 0.3}
TEXT_BAND = 0.28     # the top of the frame holds the captions: it is left out of the set check
# camera pitch in degrees (positive = camera above the eye line, looking down)
ANGLES = {"eye": 3.0, "low": -14.0, "worm": -30.0, "high": 26.0, "top": 78.0, "ots": 6.0}
MOVES = ("static", "dolly_in", "dolly_out", "truck_left", "truck_right", "arc_left", "arc_right",
         "crane_up", "crane_down", "pedestal_up", "pedestal_down", "tilt_up", "tilt_down",
         "pan_left", "pan_right", "dolly_zoom", "track")
TRANSITIONS = ("cut", "match", "blend", "whip_left", "whip_right", "whip", "dip", "push", "defocus", "smash")

# Openers: how the first shot arrives (the first ~1 s of the Reel). Each starts from a striking but
# readable camera position and lands, eased out, on the shot's own framing; the shot's own move
# carries on from there. (seconds to land, camera kick on landing). "none" turns it off.
#   rush    a controlled crash-in: starts far back on a wider lens, rushes onto the subject
#   drop    starts high above, swings down to the shot's angle (a crane arrival)
#   rise    starts low near the ground looking up, rises to the shot's angle
#   reveal  glides sideways past the foreground while focus pulls from near to the subject
#   orbit   swings round the subject from the side into the shot's angle
#   snap    the short snap-in and kick (0.4 s), for the loudest styles
# Light effects (2D, on the set only, never the text): on the opener's landing, smash cuts and
# D.flash(t) a short hit (an anamorphic lens streak off the bright parts, a bloom pulse and a
# colour split that settle in ~0.4 s); during the opener a soft coloured light leak drifts across
# one edge. Whip and push cuts get a smaller hit. Never a white flash: colour and glow only.
# Per style: FLASH[style] = (amount, colour split, streak colour, leak colour); amount 0 = off.
FLASH = {
    "default":           (0.8, 0.6, (1.0, 0.85, 0.65), (1.0, 0.55, 0.25)),
    "cinematic-real":    (0.8, 0.45, (1.0, 0.82, 0.6), (1.0, 0.55, 0.22)),
    "coin-noir":         (0.6, 0.3, (0.8, 0.88, 1.0), (0.7, 0.8, 1.0)),
    "photorealism":      (0.6, 0.25, (1.0, 0.86, 0.68), (1.0, 0.6, 0.3)),
    "coin-city":         (1.0, 0.8, (1.0, 0.4, 0.8), (0.25, 0.8, 1.0)),
    "retro-tv":          (0.8, 1.0, (1.0, 0.95, 0.9), (1.0, 0.3, 0.65)),
    "inked-cutout":      (0.0, 0.0, (1.0, 0.94, 0.82), (1.0, 0.8, 0.5)),   # spec: no flashes, glitches or colour split
}
# The hook (the old web 3D cold open Harish's best Reels used): frame 1 is an explosion (Harish
# 2026-12-15): a warm white bang fading out in ~0.4 s, a hard camera shake dying away over ~0.6 s, a
# radial blast blur, gold coins blasting out from the middle and falling away; the first shot's character
# drops in from above and lands at ~0.6 s (squash, bounce, a glowing ring); one more hit on the
# next beat (the opener's landing or 1.5 s). Each hit punches the lens in, kicks the camera and gets
# a lens hit (above). The white bang is the only white flash. Sounds and text slams go on the same
# beats (FILM_HOOK prints them). Per style: (punch-in, shake, white bang, coins).
HOOK = {
    "default":           (0.12, 0.5, 0.92, 36),
    "cinematic-real":    (0.10, 0.4, 0.88, 32),
    "coin-noir":         (0.08, 0.35, 0.9, 24),
    "photorealism":      (0.10, 0.4, 0.88, 32),
    "coin-city":         (0.12, 0.6, 0.9, 30),
    "retro-tv":          (0.12, 0.5, 0.92, 32),
    "inked-cutout":      (0.06, 0.0, 0.0, 0),     # no shake, no white bang, no coins: the vehicle/run opening is its hook
}
EYELIGHT_W = 9.0     # eye light power per metre squared of distance at eyelight 1 (tuned on the samples)

OPENERS = {"rush": (0.9, 0.45), "drop": (1.2, 0.0), "rise": (1.1, 0.0), "reveal": (1.1, 0.0),
           "orbit": (1.1, 0.0), "snap": (0.4, 0.9), "none": (0.0, 0.0)}

# How each style holds the camera. Picked from the style's folder name; any other style gets
# "default". lens per size (mm), handheld breathing (0 = locked off), depth (1 = shallow film
# depth of field, lower = deeper focus), energy (scales how far moves travel).
# opener: the first shot's default arrival (OPENERS) when the shot gives none. eyelight: strength of
# the soft light that travels with the camera on medium and closer shots, so the buddy's face and
# mood always read (a film "eye light"; 0 = off). It falls off fast, so the place keeps its own light.
PERSONALITY = {
    "default":           dict(lens=(20, 24, 32, 40, 50, 65), handheld=0.3, depth=1.0, energy=1.0, opener="rush", eyelight=0.8),
    "cinematic-real":    dict(lens=(20, 24, 32, 40, 50, 65), handheld=0.45, depth=1.0, energy=0.9, opener="reveal", eyelight=1.0),
    "coin-noir":         dict(lens=(21, 28, 35, 45, 55, 75), handheld=0.25, depth=1.1, energy=0.8, opener="rise", eyelight=0.5),
    # a good phone or a small camera in a real street: held by hand, deep focus, moderate moves (the places are ready-made)
    "photorealism":      dict(lens=(20, 24, 30, 36, 45, 60), handheld=0.6, depth=0.6, energy=0.8, opener="rush", eyelight=0.8),
    "coin-city":         dict(lens=(18, 24, 30, 38, 50, 65), handheld=0.2, depth=0.9, energy=1.1, opener="snap", eyelight=0.8),
    "retro-tv":          dict(lens=(22, 28, 35, 45, 60, 75), handheld=0.0, depth=0.35, energy=0.8, opener="rush", eyelight=0.7),
    # perfectly stabilised, big aggressive moves (Harish 2026-12-21); cutouts need no eye light. The
    # Realistic look focuses like a real camera, the Cartoonised one like a macro lens on a miniature
    "inked-cutout":      dict(lens=(24, 26, 28, 35, 45, 58), handheld=0.0, depth=1.0, energy=1.2, opener="orbit", eyelight=0.0,
                              screen_y={"establishing": 0.5, "wide": 0.5, "full": 0.5, "medium": 0.47, "close": 0.45, "ecu": 0.45}),
    "inked-cutout-cartoon": dict(lens=(28, 32, 35, 45, 50, 58), handheld=0.0, depth=1.35, energy=1.3, opener="orbit", eyelight=0.0,
                              screen_y={"establishing": 0.5, "wide": 0.5, "full": 0.5, "medium": 0.47, "close": 0.45, "ecu": 0.45}),  # captions sit low (y 0.695): subject above them
}


def smoother(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


EASES = {"inout": smoother, "out": lambda u: 1 - (1 - min(max(u, 0), 1)) ** 3,
         "in": lambda u: min(max(u, 0), 1) ** 3, "linear": lambda u: min(max(u, 0), 1)}


def _fcurves(action):
    """An action's F-curves, in Blender's older flat actions and its newer layered ones."""
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except TypeError:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


def _breath(t, seed, amp):
    """Deterministic 'operator breathing': a few slow incommensurate sines (no randomness)."""
    if not amp:
        return Vector()
    s = seed * 1.618
    x = math.sin(t * 0.83 + s) * 0.6 + math.sin(t * 1.91 + s * 2.3) * 0.3 + math.sin(t * 3.7 + s * 0.7) * 0.1
    y = math.sin(t * 0.67 + s * 1.3) * 0.6 + math.sin(t * 2.33 + s * 0.4) * 0.3 + math.sin(t * 4.1 + s) * 0.1
    z = math.sin(t * 0.71 + s * 2.9) * 0.6 + math.sin(t * 1.57 + s * 1.1) * 0.4
    return Vector((x, y, z)) * amp


class Place:
    def __init__(self, D, name, exposure, bounds=None):
        self.D, self.name, self.exposure, self.bounds = D, name, exposure, bounds
        self.coll = bpy.data.collections.new("place_" + name)
        D.S.collection.children.link(self.coll)
        self.world = None

    def __enter__(self):
        self._before = set(bpy.data.objects)
        self._t0 = time.time()
        self._world = self.D.S.world
        return self

    def __exit__(self, *exc):
        if exc[0]:
            return False
        S = self.D.S
        new = [o for o in bpy.data.objects if o not in self._before and S.name in {s.name for s in o.users_scene}]
        for o in new:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            self.coll.objects.link(o)
        if S.world is not self._world:
            self.world = S.world
        self.objects = len(new)
        self.build_s = round(time.time() - self._t0, 1)
        print(f"FILM place {self.name!r}: {len(new)} objects, built in {self.build_s}s", flush=True)
        return False


class Shot:
    pass


class Director:
    def __init__(self, scene=None, frames=None, style=None, **personality):
        self.S = scene or bpy.context.scene
        self.frames = frames or self.S.frame_end
        sid = style or os.path.basename(os.path.normpath(os.environ.get("STYLE_DIR", ""))) or "default"
        self.style = sid; sid = sid.removesuffix("-cartoon")      # a style's Cartoonised look is filmed the same way
        self.p = dict(PERSONALITY.get(self.style) or PERSONALITY.get(sid, PERSONALITY["default"]))
        self.p["flash"] = FLASH.get(sid, FLASH["default"])
        if "flash" in personality and not isinstance(personality["flash"], (tuple, list)):
            amt = float(personality.pop("flash"))      # Director(flash=0) off, 0.5 calmer, 1.2 louder
            self.p["flash"] = (self.p["flash"][0] * amt,) + tuple(self.p["flash"][1:])
        self.p["hook"] = HOOK.get(sid, HOOK["default"])
        if "hook" in personality:
            amt = float(personality.pop("hook"))       # Director(hook=0) off, 0.5 calmer
            self.p["hook"] = tuple(v * amt for v in self.p["hook"][:3]) + (int(self.p["hook"][3] * min(1, amt)),)
        self.trend = bool(personality.pop("trend", False))  # a recreated trend (Viral Trend genre): its own cuts and shots
        self.p.update(personality)
        self.flashes = []
        self.extra_hits = 0          # D.flash and D.punch calls, for film.json
        self.hook_at = [] if self.trend else None  # a trend opens the way it opens: no bang, drop-in or coins
        self.hook_drop = True
        self.places, self.shots, self.fx = {}, [], []
        self.base_world = self.S.world

    # ------------------------------------------------------------- places
    def place(self, name, exposure=None, bounds=None):
        """`with D.place("name"):` everything built inside (objects, lights, its world) is this place.
        exposure: this place's exposure (e.g. a bright street after a dark room). bounds: for an
        interior, ((xmin, ymin, zmin), (xmax, ymax, zmax)) the camera must stay inside (inside the
        walls); a shot that would need to stand further back gets a wider lens instead."""
        assert name not in self.places, f"place {name!r} built twice"
        p = Place(self, name, exposure, bounds)
        self.places[name] = p
        return p

    @staticmethod
    def frame(t):
        return int(round(t * FPS)) + 1

    # ------------------------------------------------------------- shots
    def shot(self, t0, t1, place, subject=None, size="medium", angle="eye", move="static", amount=1.0,
             ease="inout", yaw=None, frame="auto", lens=None, fstop=None, over=None, focus=None, rack=None,
             roll=0.0, into="cut", screen_y=None, pos=None, look=None, height=None, open=None, note=""):
        """One shot from t0 to t1 seconds, in a place, framed on a subject.

        subject: a Buddy, any object, or a point (x, y, z) on the ground (give height=).
        size: establishing wide full medium close ecu. angle: eye low worm high top ots (with over=).
        move: one of MOVES, or two joined with '+', e.g. "dolly_in+arc_left". amount scales it.
        yaw: degrees round the subject from its front (0 = straight on); default alternates ±28.
        frame: where the subject sits across the frame: left, right, center, auto.
        rack: [(t, target), ...] pulls focus to target (Buddy/object/point) at time t.
        into: how this shot is entered from the previous one: cut match blend whip_left whip_right dip
        push defocus (soft focus out and in, for a calm change of place or time) smash (a hard cut
        that lands punched-in and settles with a kick: the reveal, at most once or twice).
        Into another place it is always smooth: a cut, match or smash becomes a blend, and the others
        mix both places too.
        pos/look: give exact camera and aim points instead of framing on a subject.
        open: how the first shot arrives (OPENERS: rush drop rise reveal orbit snap none). The first
        shot gets the style's opener when it gives none; it lands in about a second, then the
        shot's own move carries on. Only the first shot uses it.
        """
        assert size in SIZES, f"size must be one of {ORDER}"
        assert angle in ANGLES, f"angle must be one of {list(ANGLES)}"
        for m in str(move).split("+"):
            assert m in MOVES, f"move {m!r} must be one of {MOVES}"
        assert into in TRANSITIONS, f"into must be one of {TRANSITIONS}"
        assert open is None or open in OPENERS, f"open must be one of {list(OPENERS)}"
        assert place in self.places, f"place {place!r} is not built (D.place first)"
        assert subject is not None or (pos and look), "give a subject, or pos= and look="
        sh = Shot()
        sh.__dict__.update(t0=t0, t1=t1, place=place, subject=subject, size=size, angle=angle, move=str(move),
                           amount=amount, ease=ease, yaw=yaw, frame_side=frame, lens=lens, fstop=fstop, over=over,
                           focus=focus, rack=rack or [], roll=roll, into=into, screen_y=screen_y, pos=pos,
                           look=look, height=height, open=open, note=note)
        self.shots.append(sh)
        return sh

    def hook(self, *times, drop=True):
        """The opening hits, in seconds (default: 0, 0.6 and the opener's landing or 1.5). The
        first is the white bang on frame 1 with the coin rain; the second is the first shot's
        character landing (drop=True: it falls in from above the frame and lands with a squash
        and a ring). Give the times your hook lines slam in or your sound hits land, at most 3 in
        2.5 s. D.hook() with no times turns the hook off for a deliberately quiet opening."""
        self.hook_at = [float(t) for t in times]
        self.hook_drop = drop

    def flash(self, t, strength=1.0):
        """A light hit at t (lens streak, bloom pulse, colour split; settles in ~0.4 s), on the set only.
        The opener's landing and smash cuts get one already; add one for the big reveal or the payoff
        beat, at most two or three a Reel. strength 0.5 is a glint, 1 a full hit."""
        self.flashes.append((self.frame(t), strength))
        self.extra_hits += 1

    def punch(self, t, strength=1.0):
        """A short camera kick on an impact (a landing, the big reveal). Decays in ~8 frames."""
        self.kicks = getattr(self, "kicks", []) + [(self.frame(t), strength)]
        self.extra_hits += 1

    def _effects(self):
        """The effects of this Reel, for film.json: intel/camera.py learns from them which ones help."""
        sid = self.style.removesuffix("-cartoon")
        normal = [v for v in HOOK.get(sid, HOOK["default"])[:3]]
        used = [v / n for v, n in zip(self.p["hook"][:3], normal) if n]
        return {"hook": 0.0 if self.hook_at == [] else round(sum(used) / len(used), 2) if used else 0.0,
                "hits": self.extra_hits, "handheld": self.p.get("handheld"), "energy": self.p.get("energy")}

    def cam_at(self, t):
        """World position of the filming camera at time t (after finish())."""
        f = self.frame(t)
        self.S.frame_set(f)
        return self.cams[self.owner[f]].matrix_world.translation.copy()

    # ------------------------------------------------------------- geometry helpers
    def _subject(self, s, f, height=None):
        """(ground point, height, facing) of a subject at frame f."""
        if isinstance(s, (tuple, list, Vector)):
            v = Vector(s[:3])
            return v, height or 1.0, None
        self.S.frame_set(f)
        if hasattr(s, "faces") and hasattr(s, "g"):              # a Buddy
            mw = s.g.matrix_world
            fac = mw.to_3x3() @ Vector((0, -1, 0)); fac.z = 0
            return mw.translation.copy(), height or 2.5 * s.scale, fac.normalized() if fac.length else None
        o = getattr(s, "g", s)
        pts = []

        def walk(x):
            if x.type in ("MESH", "CURVE", "FONT"):
                pts.extend(x.matrix_world @ Vector(c) for c in x.bound_box)
            for c in x.children:
                walk(c)
        walk(o)
        if not pts:
            return o.matrix_world.translation.copy(), height or 1.0, None
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)), height or max(hi.z - lo.z, 0.2), None

    def _point(self, s, f):
        """The point to focus on for a subject (its eye height)."""
        if s is None:
            return None
        p, h, _ = self._subject(s, f)
        return p + UP * (0.6 * h if not isinstance(s, (tuple, list, Vector)) else 0)

    def _lens(self, sh):
        return sh.lens or self.p["lens"][ORDER.index(sh.size)]

    def _frame_pose(self, sh, i, f):
        """Camera position, aim point, lens and subject eye point for the shot's key composition."""
        lens = self._lens(sh)
        if sh.pos and sh.look:
            cam, aim = Vector(sh.pos), Vector(sh.look)
            eye = self._point(sh.subject, f) if sh.subject is not None else aim
            return cam, aim, lens, eye, (cam - aim).length
        p, h, facing = self._subject(sh.subject, f, sh.height)
        mult, lookfrac, _ = SIZES[sh.size]
        vfov = 2 * math.atan(18.0 / lens)
        fh = mult * h
        d = fh / 2 / math.tan(vfov / 2)
        eye = p + UP * (lookfrac * h)
        front = facing or Vector((0, -1, 0))
        yaw = sh.yaw if sh.yaw is not None else (28 if i % 2 == 0 else -28) * (0.4 if sh.size in ("close", "ecu") else 1)
        dirh = Quaternion(UP, math.radians(yaw)) @ front
        if sh.angle == "ots" and sh.over is not None:
            po, ho, _ = self._subject(sh.over, f)
            back = (po - p); back.z = 0
            back = back.normalized() if back.length else dirh
            right = (-back).cross(UP).normalized()
            shoulder = po + UP * (0.62 * ho)
            side = -1 if sh.frame_side == "left" else 1
            cam = shoulder + back * (0.55 * ho) + right * (side * 0.42 * ho) + UP * (0.12 * ho)
            return cam, eye, sh.lens or max(lens, 40), eye, (cam - eye).length
        pitch = math.radians(ANGLES[sh.angle])
        cam = eye + d * (math.cos(pitch) * dirh + math.sin(pitch) * UP)
        fwd = (eye - cam).normalized()
        right = fwd.cross(UP)
        right = right.normalized() if right.length > 1e-4 else Vector((1, 0, 0))
        # composition: subject on a third (or centre), eye line low enough to clear the text zone
        side = sh.frame_side
        if side == "auto":
            side = "center" if sh.size in ("close", "ecu") or sh.angle == "top" else ("left" if i % 2 == 0 else "right")
        fw = fh * 9 / 16
        shift = {"left": 1, "right": -1}.get(side, 0) * fw / 6
        sy = sh.screen_y if sh.screen_y is not None else self.p.get("screen_y", SCREEN_Y)[sh.size]
        lift = (sy - 0.5) * fh * math.cos(pitch)
        aim = eye + right * shift + UP * lift
        cam = cam + right * shift + UP * lift
        cam.z = max(cam.z, p.z + 0.12)
        inside = self._clamp(sh, cam)
        if (inside - cam).length > 1e-3:     # an interior wall is in the way: stand inside it, widen the lens
            nd = max((inside - eye).length, 0.3)
            if nd < d:
                lens = max(14.0, lens * nd / d)
            cam = inside
        return cam, aim, lens, eye, d

    def _clamp(self, sh, v):
        b = self.places[sh.place].bounds
        if not b:
            return v
        (x0, y0, z0), (x1, y1, z1) = b
        m = 0.15
        return Vector((min(max(v.x, x0 + m), x1 - m), min(max(v.y, y0 + m), y1 - m), min(max(v.z, z0 + m), z1 - m)))

    def _moved(self, sh, cam, aim, lens, d, u, sub_offset):
        """Apply the shot's move(s) at eased progress u (0..1)."""
        a = sh.amount * self.p["energy"]
        fwd = (aim - cam).normalized()
        right = fwd.cross(UP)
        right = right.normalized() if right.length > 1e-4 else Vector((1, 0, 0))
        c, t, ln = cam.copy(), aim.copy(), lens
        for m in sh.move.split("+"):
            if m == "dolly_in":
                c -= fwd * d * 0.24 * a * (1 - u)
            elif m == "dolly_out":
                c -= fwd * d * 0.24 * a * u
            elif m in ("truck_left", "truck_right"):
                s = -1 if m == "truck_left" else 1
                off = right * d * 0.16 * a * (u - 0.5) * s
                c += off; t += off
            elif m in ("arc_left", "arc_right"):
                s = 1 if m == "arc_left" else -1
                q = Quaternion(UP, math.radians(18 * a * (u - 0.5) * s))
                c = t + q @ (c - t)
            elif m in ("crane_up", "crane_down"):
                s = 1 if m == "crane_up" else -1
                c += UP * d * 0.32 * a * (u - 0.5) * s
                t += UP * d * 0.1 * a * (u - 0.5) * s
            elif m in ("pedestal_up", "pedestal_down"):
                s = 1 if m == "pedestal_up" else -1
                off = UP * d * 0.12 * a * (u - 0.5) * s
                c += off; t += off
            elif m in ("tilt_up", "tilt_down"):
                s = 1 if m == "tilt_up" else -1
                t += UP * d * 0.35 * a * (u - 1) * s
            elif m in ("pan_left", "pan_right"):
                s = -1 if m == "pan_left" else 1
                t += right * d * 0.3 * a * (u - 1) * s
            elif m == "dolly_zoom":
                k = 0.3 * a * u
                c += fwd * d * k
                ln = lens * (1 - k)
            elif m == "track":
                c += sub_offset; t += sub_offset
        return c, t, ln

    # ------------------------------------------------------------- baking
    def finish(self):
        S = self.S
        self._base_exposure = S.view_settings.exposure
        assert self.shots, "no shots: add D.shot(...) calls"
        shots = sorted(self.shots, key=lambda s: s.t0)
        self.shots = shots
        for sh in shots:
            sh.f0, sh.f1 = self.frame(sh.t0), self.frame(sh.t1) - 1
        problems, notes = [], []
        last = shots[-1]
        if self.frames - last.f1 > 3:
            problems.append(f"the last shot ends at {last.t1}s but the Reel runs {self.frames / FPS:.1f}s: "
                            f"end the last shot at the Reel's duration (it was stretched to fill)")
        if last.f1 != self.frames:
            last.f1 = self.frames
            last.t1 = round(self.frames / FPS, 2)       # report the endpoint that is actually rendered
        if shots[0].f0 != 1:
            problems.append(f"the first shot must start at 0.0 s (starts at {shots[0].t0})")
            shots[0].f0 = 1
        for a, b in zip(shots, shots[1:]):
            if b.f0 != a.f1 + 1:
                problems.append(f"gap or overlap between the shot ending {a.t1}s and the one starting {b.t0}s")
                a.f1 = b.f0 - 1
        self.owner = [0] * (self.frames + 2)
        for i, sh in enumerate(shots):
            for f in range(max(1, sh.f0), min(self.frames, sh.f1) + 1):
                self.owner[f] = i
        self.owner[0] = 0
        self.owner[self.frames + 1] = len(shots) - 1

        # Between places the picture never jumps: a plain cut becomes a blend, and every other transition is
        # mixed too. mix: frame -> (the other shot, how much of it shows). Only those frames render twice.
        self.mix = {}
        for i in range(1, len(shots)):
            a, b = shots[i - 1], shots[i]
            if a.place == b.place and b.into != "blend":
                continue
            if self.trend and b.into in ("cut", "match", "smash"):
                continue  # the trend's hard cuts stay hard
            if b.into in ("cut", "match", "smash"):
                if b.into == "smash":
                    notes.append(f"smash into another place at {b.t0}s became a blend: keep smash for cuts inside a place")
                b.into = "blend"
            half = {"blend": 7, "defocus": 6, "push": 4, "dip": 0}.get(b.into, 3)
            half = min(half, (a.f1 - a.f0) // 3, (b.f1 - b.f0) // 3)
            for k in range(half):
                w = smoother((k + 0.5) / (2 * half))
                self.mix[a.f1 - half + 1 + k] = (i, w)
                self.mix[b.f0 + half - 1 - k] = (i - 1, w)
        self._force = None

        whip = {}   # frame -> extra yaw degrees (camera swing) for whip transitions
        push = {}   # frame -> extra dolly as a share of the distance
        for i, sh in enumerate(shots):
            if i == 0 or sh.into in ("cut", "match"):
                continue
            prev = shots[i - 1]
            if sh.into.startswith("whip"):
                s = -1 if sh.into == "whip_left" else 1
                for k, deg in enumerate((2, 7, 16, 30)):
                    whip[prev.f1 - 3 + k] = s * deg
                for k, deg in enumerate((-30, -16, -7, -2)):
                    whip[sh.f0 + k] = s * deg
                self.fx.append(("whip", prev.f1 - 3, sh.f0 + 3, s))
                self.flashes.append((sh.f0, 0.5))
            elif sh.into == "push":
                for k in range(6):
                    push[prev.f1 - 5 + k] = 0.45 * ((k + 1) / 6) ** 2.2
                    push[sh.f0 + k] = -0.3 * (1 - k / 6) ** 2
                self.fx.append(("push", prev.f1 - 5, sh.f0 + 5, 1))
                self.flashes.append((sh.f0, 0.5))
            elif sh.into == "blend":      # both cameras glide forward through it, so it reads as one move
                for k in range(12):
                    push[prev.f1 - 11 + k] = 0.10 * ((k + 1) / 12) ** 2
                    push[sh.f0 + k] = -0.10 * (1 - k / 12) ** 2
                self.fx.append(("defocus", prev.f1 - 7, sh.f0 + 7, 0.4))     # a soft moment hides the overlap
            elif sh.into == "dip":
                self.fx.append(("dip", prev.f1 - 7, sh.f0 + 7, 1))
            elif sh.into == "defocus":
                self.fx.append(("defocus", prev.f1 - 8, sh.f0 + 8, 1))
            elif sh.into == "smash":
                for k in range(8):
                    push[sh.f0 + k] = 0.16 * (1 - k / 8) ** 2      # lands punched in, settles back
                self.kicks = getattr(self, "kicks", []) + [(sh.f0, 0.6)]
                self.flashes.append((sh.f0, 1.0))

        # the opener: the first shot's arrival (the style's default when the shot gives none)
        for sh in shots:
            sh.open_n = 0
        first = shots[0]
        if first.open is None:
            first.open = "none" if self.trend else self.p.get("opener", "rush")   # a trend gets no arrival it does not have
        land, kk = OPENERS.get(first.open, (0, 0))
        first.open_n = min(int(round(land * FPS)), max(0, first.f1 - first.f0 - 6))
        for sh in shots[1:]:
            sh.open = None
        if first.open_n:     # the opener lands with a hit and a light leak drifts over the arrival
            self.flashes.append((first.f0 + first.open_n, 1.0 if kk else 0.75))
            self.fx.append(("leak", first.f0, first.f0 + first.open_n + 10, 1.0))
        # the hook: ~3 hits in the first ~2.5 s
        punch_k, shake_k, white_k, n_coins = self.p["hook"]
        if self.hook_at is None:
            land_t = (first.f0 + first.open_n - 1) / FPS
            # the old web 3D hook: a warm white bang on frame 1 fading out as coins rain through,
            # the character drops in and lands (~0.6 s), then one more hit on the next beat
            h3 = max(land_t, 1.5)
            self.hook_at = [0.0, 0.6, h3] if h3 <= 2.7 else [0.0, 0.6]
        hits = sorted(self.frame(t) for t in self.hook_at if t * FPS < self.frames)
        hits = [h for i, h in enumerate(hits) if i == 0 or h - hits[i - 1] >= 12]   # never two inside ~0.4 s
        self.hook_frames = hits
        lens_k = {}
        if punch_k > 0 or shake_k > 0:
            for i, fr in enumerate(hits):
                for k in range(14):
                    lens_k[fr + k] = max(lens_k.get(fr + k, 0), punch_k * math.exp(-k / FPS * 7))
                if shake_k > 0 and fr > first.f0 and all(abs(fr - kf) > 3 for kf, _ in getattr(self, "kicks", [])):
                    self.kicks = getattr(self, "kicks", []) + [(fr, shake_k)]
                self.flashes.append((fr, 1.0 if i == 0 else 0.8))
            if hits and white_k > 0:
                self.fx.append(("white", hits[0], hits[0] + 12, white_k))
                self.fx.append(("blast", hits[0], hits[0] + 8, 1))
        if self.p["flash"][0] > 0:
            seen = {}
            for fr, st in self.flashes:          # one hit per frame, the strongest
                seen[fr] = max(seen.get(fr, 0), st)
            self.fx += [("hit", fr, fr + 13, st) for fr, st in sorted(seen.items())]
        else:
            self.fx = [x for x in self.fx if x[0] != "leak"]
        # the bang is an explosion: a hard camera shake (sideways, up and down, a little roll) that
        # dies away over ~0.6 s, on the first hit
        quake = {}
        if hits and shake_k > 0 and white_k > 0:
            for k in range(20):
                e = math.exp(-k / 5.0) * min(1.0, shake_k / 0.5)
                quake[hits[0] + k] = (0.032 * e * math.sin(k * 3.1 + 0.4), 0.026 * e * math.sin(k * 2.3 + 1.7),
                                      2.6 * e * math.sin(k * 2.7 + 0.9))
        kick = {}
        if first.open_n and kk:
            self.kicks = getattr(self, "kicks", []) + [(first.f0 + first.open_n, kk)]
        for fr, st in getattr(self, "kicks", []):
            for k in range(10):
                kick[fr + k] = kick.get(fr + k, 0) + 0.08 * st * math.exp(-k / 3) * math.sin(k * 2.2)
        self.cams = []
        self._path = {}; self._reach = {}      # frame -> camera; (shot, frame) -> the same, a little past both ends
        speeds = []
        for i, sh in enumerate(shots):
            camd = bpy.data.cameras.new(f"shot{i + 1:02d}")
            camd.sensor_fit = "VERTICAL"; camd.sensor_height = 36; camd.clip_start = 0.05; camd.clip_end = 3000
            o = bpy.data.objects.new(f"shot{i + 1:02d}_{sh.size}", camd)
            S.collection.objects.link(o)
            self.cams.append(o)
            ref = sh.f0
            cam0, aim0, lens0, eye0, d = self._frame_pose(sh, i, ref)
            low = min(self._subject(sh.subject, ref, sh.height)[0].z, 0.0) + 0.12 if sh.subject is not None else -1e9
            sub0 = self._subject(sh.subject, ref, sh.height)[0] if sh.subject is not None and "track" in sh.move else None
            fstop = sh.fstop or SIZES[sh.size][2] / max(self.p["depth"], 0.05)
            camd.dof.use_dof = True
            camd.dof.aperture_fstop = fstop
            ease = EASES.get(sh.ease, smoother)
            focus_pts = [(sh.f0, self._point(sh.focus, ref) if sh.focus is not None else eye0)]
            for (tr, tgt) in sh.rack:
                fr = self.frame(tr)
                focus_pts.append((fr, self._point(tgt, fr)))
            prev_dir, prev_rot = None, None
            span = max(1, sh.f1 - sh.f0)
            for f in range(sh.f0 - 9, sh.f1 + 10):     # a little either side: blends and motion blur
                own = min(max(f, sh.f0), sh.f1); past = abs(f - own)      # outside its own frames a move carries on
                u = ease((f - sh.f0) / span)
                off = Vector()
                if sub0 is not None:
                    off = self._subject(sh.subject, min(max(f, sh.f0), sh.f1), sh.height)[0] - sub0
                    off.z = 0
                c, t, ln = self._moved(sh, cam0, aim0, lens0, d, u, off)
                c.z = max(c.z, low)                       # a dolly along a low angle must not sink into the ground
                if f in lens_k:
                    ln *= 1 + lens_k[f]           # the hook's punch-in
                if own in push:
                    c += (t - c).normalized() * d * (push[own] * (1 + 0.12 * past))
                near = None
                if sh.open_n and f < sh.f0 + sh.open_n:
                    c, t, ln, near = self._opener(sh, c, t, ln, d, max(0, f - sh.f0) / sh.open_n)
                if f in kick and past < 2:
                    fw_ = (t - c).normalized(); rt_ = fw_.cross(UP).normalized()
                    sc = max(0.3, d / 9)
                    c += (rt_ * 0.6 + UP - fw_ * 1.2) * kick[f] * sc
                if f in quake:
                    fw_ = (t - c).normalized(); rt_ = fw_.cross(UP).normalized(); up_ = rt_.cross(fw_)
                    c += (rt_ * quake[f][0] + up_ * quake[f][1]) * d
                    t += (rt_ * quake[f][0] + up_ * quake[f][1]) * d * 0.4
                c = self._clamp(sh, c)
                c += _breath(f / FPS, i + 1, self.p["handheld"] * 0.006 * d)
                t += _breath(f / FPS + 7.3, i + 3, self.p["handheld"] * 0.004 * d)
                o.location = c
                q = (t - c).to_track_quat("-Z", "Y")
                if sh.roll:
                    q = q @ Quaternion((0, 0, 1), math.radians(sh.roll))
                if own in whip:
                    q = Quaternion(UP, math.radians(-whip[own] * (1 + 0.5 * past))) @ q
                if f in quake:
                    q = q @ Quaternion((0, 0, 1), math.radians(quake[f][2]))
                rot = q.to_euler("XYZ", prev_rot) if prev_rot else q.to_euler("XYZ")
                o.rotation_euler = rot; prev_rot = rot
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
                camd.lens = ln; camd.keyframe_insert("lens", frame=f)
                # focus: the latest rack target, eased over 0.5 s
                fp = focus_pts[0][1]
                if sh.focus is None and sh.subject is not None:
                    fp = fp + off            # default focus rides with a tracked subject
                pts = [(focus_pts[0][0], fp)] + focus_pts[1:]   # a rack starts from where focus is
                for (fr, pt), (fr0, pt0) in zip(pts[1:], pts[:-1]):
                    if f >= fr:
                        w = smoother((f - fr) / 15)
                        fp = pt0.lerp(pt, w)
                fwd = (t - c).normalized()
                fdist = max(0.1, (fp - c).dot(fwd))
                if near is not None:          # the reveal opener pulls focus from near the lens to the subject
                    fdist = fdist + (min(fdist, 0.35 * d + 0.3) - fdist) * near
                camd.dof.focus_distance = fdist
                self._reach[i, f] = (c.copy(), fp.copy(), d)
                if sh.f0 <= f <= sh.f1:
                    self._path[f] = (c.copy(), fp.copy(), d)
                camd.dof.keyframe_insert("focus_distance", frame=f)
                if sh.f0 <= f <= sh.f1 and f not in whip and f not in push and f not in kick and f not in quake \
                        and not (sh.open_n and f < sh.f0 + sh.open_n):
                    if prev_dir is not None:
                        speeds.append((math.degrees(prev_dir.angle(fwd, 0)) * FPS, i))
                    prev_dir = fwd
            sh.lens_used, sh.fstop_used, sh.dist = lens0, round(fstop, 1), round(d, 2)

        if hits and n_coins:
            self._burst(hits[0], n_coins)
        if len(hits) > 1 and self.hook_drop and white_k > 0 and hasattr(first.subject, "g") and hits[1] > first.f0 + 6:   # no drop-in for styles without the bang
            self._drop(first.subject, hits[1])
        if hits:
            print("FILM_HOOK hits at " + ", ".join(f"{(h - 1) / FPS:.2f}s" for h in hits)
                  + ": put a whoosh then boom/impact on each and slam the hook lines in on them")

        # visibility, world and exposure switch with the shot (rounded frame, so a motion-blur
        # subframe belongs to the frame it is blurred into)
        for p in self.places.values():
            p.coll.hide_render = True
        self._state = None
        handlers = bpy.app.handlers.frame_change_pre
        for h in [h for h in handlers if getattr(h, "__name__", "") == "_film_switch"]:
            handlers.remove(h)
        D = self

        def _film_switch(scene, depsgraph=None):
            if scene != D.S:
                return
            f = int(round(scene.frame_current + scene.frame_subframe))
            D._apply(D.owner[min(max(f, 0), D.frames + 1)] if D._force is None else D._force)
        handlers.append(_film_switch)
        self._apply(0)
        self._eyelight()
        self._install_fx()
        try:                                   # advisory: a failure here must never stop the Reel rendering
            self._set_check(problems, notes)
        except Exception as e:
            import traceback; traceback.print_exc()
            notes.append(f"set check did not complete ({type(e).__name__}: {e}); the set was not measured")
        self._report(problems, notes, speeds)

    def _opener(self, sh, c, t, ln, d, k):
        """The first shot's arrival at progress k (0 -> 1, eased out): returns camera, aim, lens and,
        for the reveal, how far focus is still held near the lens (1 -> 0)."""
        w = 1 - EASES["out"](k)          # 1 at frame 1, 0 when it lands
        fwd = (t - c).normalized()
        right = fwd.cross(UP)
        right = right.normalized() if right.length > 1e-4 else Vector((1, 0, 0))
        floor = self._subject(sh.subject, sh.f0, sh.height)[0].z + 0.12 if sh.subject is not None else c.z
        near = None
        kind = sh.open
        if kind == "snap":
            c = c - fwd * d * 0.2 * w
        elif kind == "rush":             # far back on a wider lens: the perspective stretches, then settles
            c = c - fwd * d * 1.1 * w
            ln = ln * (1 - 0.38 * w)     # inside walls the camera can't back off: the wider lens still rushes
        elif kind in ("drop", "rise"):   # swing over the subject (up) or under it (down) to the shot's angle
            ang = math.radians((34 if kind == "drop" else -22) * w)
            q = Quaternion(right, -ang)
            c = t + q @ (c - t) * (1 + (0.35 if kind == "drop" else -0.15) * w)
            if kind == "rise":
                t = t + UP * d * 0.12 * w
        elif kind == "reveal":           # glide sideways past the foreground, focus pulls to the subject
            c = c + right * d * 0.24 * w - fwd * d * 0.08 * w
            t = t + right * d * 0.1 * w
            near = w
        elif kind == "orbit":
            c = t + Quaternion(UP, math.radians(48 * w)) @ (c - t)
        c = self._clamp(sh, c)
        c.z = max(c.z, floor)
        return c, t, ln, near

    def _drop(self, buddy, land):
        """The character falls in from above the frame and lands at frame `land` with a squash, a
        little bounce and a glowing ring on the ground. Uses delta transforms, so the character's
        own animation (walks, squashes) is untouched; added after the cameras are framed."""
        g = buddy.g
        if land not in self._path:
            return
        c, fp, d = self._path[land]
        hgt = d * 0.95                                  # starts well above the top of the frame
        f0 = max(1, land - 14)
        for f in range(f0, land + 1):
            u = (f - f0) / (land - f0)
            g.delta_location = (0, 0, hgt * (1 - u * u))        # falls with gravity
            g.keyframe_insert("delta_location", frame=f)
        g.delta_location = (0, 0, hgt); g.keyframe_insert("delta_location", frame=1)
        for k, z in enumerate((0, 0.06, 0.09, 0.06, 0.0, 0.015, 0.0)):
            g.delta_location = (0, 0, z * hgt * 0.35); g.keyframe_insert("delta_location", frame=land + 2 * k)
        for k, (sx, sz) in enumerate(((1, 1), (1.22, 0.72), (0.92, 1.1), (1.04, 0.97), (1, 1))):
            g.delta_scale = (sx, sx, sz); g.keyframe_insert("delta_scale", frame=land + (0, 1, 4, 7, 10)[k])
        g.delta_scale = (0.9, 0.9, 1.15); g.keyframe_insert("delta_scale", frame=land - 3)   # stretched as it falls
        # the landing ring
        self.S.frame_set(land)
        base = g.matrix_world.translation.copy()
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.025, major_segments=64, minor_segments=6,
                                         location=(base.x, base.y, base.z + 0.03))
        ring = bpy.context.object; ring.name = "film_land_ring"
        for col in ring.users_collection:
            col.objects.unlink(ring)
        coll = bpy.data.collections.get("film_burst") or bpy.data.collections.new("film_burst")
        if coll.name not in self.S.collection.children:
            self.S.collection.children.link(coll)
        coll.objects.link(ring)
        m = bpy.data.materials.new("film_ring"); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.85, 0.55, 1)
        em.inputs[1].default_value = 6.0
        out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])
        ring.data.materials.append(m)
        r = 1.1 * buddy.scale
        for f, hide in ((1, True), (land, False), (land + 15, True)):
            ring.hide_render = hide; ring.keyframe_insert("hide_render", frame=f)
        for k in (0, 5, 10, 14):
            sc = 0.25 * r + (r * 1.4 - 0.25 * r) * (1 - (1 - k / 14) ** 2)
            ring.scale = (sc, sc, 1); ring.keyframe_insert("scale", frame=land + k)

    def _burst(self, f0, n, life=16):
        """Coins raining down through the frame from the first hit (the old web 3D cold open), in
        camera space so they ride with the opener's move; the character drops in as they clear."""
        import random
        rnd = random.Random(7)
        me = bpy.data.meshes.get("film_coin")
        if me is None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=0.2)
            tmp = bpy.context.object
            me = tmp.data; me.name = "film_coin"
            bpy.data.objects.remove(tmp, do_unlink=True)
            m = bpy.data.materials.new("film_coin_gold"); m.use_nodes = True
            b = m.node_tree.nodes.get("Principled BSDF")
            b.inputs["Base Color"].default_value = (1.0, 0.66, 0.18, 1)
            b.inputs["Metallic"].default_value = 1.0
            b.inputs["Roughness"].default_value = 0.22
            me.materials.append(m)
            for poly in me.polygons:
                poly.use_smooth = True
        coll = bpy.data.collections.get("film_burst") or bpy.data.collections.new("film_burst")
        if coll.name not in self.S.collection.children:
            self.S.collection.children.link(coll)
        for i in range(n):
            o = bpy.data.objects.new(f"film_coin{i:02d}", me)
            coll.objects.link(o)
            # coins blast out from the middle of the frame (an explosion), then fall away; a few
            # come at the lens
            a = rnd.uniform(0.6, 1.2)                       # depth ahead, as a share of the distance
            ang = rnd.uniform(0, 2 * math.pi)
            sp = rnd.uniform(0.25, 0.55) * a
            a0 = (rnd.uniform(-0.03, 0.03) * a, rnd.uniform(-0.05, 0.05) * a, a)
            a1 = (math.cos(ang) * sp, math.sin(ang) * sp * 1.3 + 0.15 * a, a * rnd.uniform(0.25, 0.8))
            life = rnd.randint(18, 26)
            st = f0 + rnd.randint(0, 2)
            spin = Vector((rnd.uniform(-14, 14), rnd.uniform(-14, 14), rnd.uniform(-4, 4)))
            for f, hide in ((1, True), (st, False), (st + life + 1, True)):
                o.hide_render = hide; o.hide_viewport = hide
                o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)
            for k in range(0, life + 1, 2):
                f = st + k
                if f not in self._path:
                    continue
                c, fp, d = self._path[f]
                fw = (fp - c).normalized(); rt = fw.cross(UP).normalized(); up = rt.cross(fw)
                u = 1 - (1 - k / life) ** 2.2                     # fast out, slowing
                r, z, a = (x0 + (x1 - x0) * u for x0, x1 in zip(a0, a1))
                z -= 0.9 * a1[2] * (k / life) ** 2                 # then gravity pulls them down
                o.location = c + (rt * r + up * z + fw * a) * d
                o.scale = (0.042 * d,) * 3
                o.rotation_euler = spin * (k / life)
                o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)

    def _eyelight(self):
        """A soft light that travels with the camera on medium and closer shots (off on wider ones),
        slightly to the key side and above the lens, so the subject's face reads in every place. Its
        power scales with distance so it lights the face the same on every shot and falls off fast
        behind it. Never seen by the camera or in reflections."""
        s = self.p.get("eyelight", 0)
        if not s:
            return
        S = self.S
        # two lights taking turns, one for the even shots and one for the odd ones, so that while two shots
        # blend each face keeps its own light and nothing dims or pops
        lights = []
        for n in range(2):
            ld = bpy.data.lights.new("film_eyelight", "AREA")
            ld.shape = "DISK"; ld.color = (1.0, 0.93, 0.84)
            if hasattr(ld, "use_shadow"):
                ld.use_shadow = True
            o = bpy.data.objects.new("film_eyelight", ld)
            S.collection.objects.link(o)
            for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
                if hasattr(o, attr):
                    setattr(o, attr, False)
            lights.append(o)
        # light linking: the eye light lights only the characters the shots frame, never the place
        rec = bpy.data.collections.new("film_eyelight_receivers")
        seen = set()

        def add(x):
            if x.name in seen:
                return
            seen.add(x.name)
            if x.type in ("MESH", "CURVE", "FONT", "SURFACE", "META"):
                rec.objects.link(x)
            for ch in x.children:
                add(ch)
        for sh in self.shots:
            if hasattr(sh.subject, "g"):                     # characters only, never a prop or the set
                add(sh.subject.g)
        try:
            if not rec.objects:
                raise ValueError("no characters")
            for o in lights:
                o.light_linking.receiver_collection = rec
        except (AttributeError, ValueError):
            # no light linking or nothing to link: no eye light at all, so it never lights the place
            bpy.data.collections.remove(rec)
            for o in lights:
                ld = o.data
                bpy.data.objects.remove(o)
                bpy.data.lights.remove(ld)
            return
        prev_rot = None
        n = len(self.shots)
        for i, sh in enumerate(self.shots):
            on = sh.size in ("medium", "close", "ecu") and hasattr(sh.subject, "g") and sh.angle != "top"
            o = lights[i % 2]; ld = o.data
            # as far past both ends as a blend can reach (never into this light's next turn)
            near = [min(9, (x.f1 - x.f0) // 3 + 1) for x in (self.shots[max(0, i - 1)], self.shots[min(n - 1, i + 1)])]
            a, b = sh.f0 - near[0], sh.f1 + near[1]
            for f in range(a, b + 1):
                if f not in (a, b, sh.f0, sh.f1) and (f - sh.f0) % 3:
                    continue          # key every 3rd frame (and both ends); the light moves slowly
                if (i, f) not in self._reach:
                    continue
                cam, eye, _ = self._reach[i, f]          # the camera and where it focuses (the face)
                to = (eye - cam)
                dist = max(to.length, 0.3)
                fwd = to.normalized()
                right = fwd.cross(UP)
                right = right.normalized() if right.length > 1e-4 else Vector((1, 0, 0))
                side = 1 if i % 2 == 0 else -1
                pos = cam + right * side * dist * 0.35 + UP * dist * 0.22 + fwd * dist * 0.15
                o.location = pos
                q = (eye - pos).to_track_quat("-Z", "Y")
                rot = q.to_euler("XYZ", prev_rot) if prev_rot else q.to_euler("XYZ")
                o.rotation_euler = rot; prev_rot = rot
                ld.size = 0.5 * dist
                ld.energy = (s * EYELIGHT_W * (eye - pos).length ** 2) if on else 0.0
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
                ld.keyframe_insert("energy", frame=f); ld.keyframe_insert("size", frame=f)
        self._eyelights = lights
        self._state = None; self._apply(0)
        for idb in [x for o in lights for x in (o.data, o)]:
            if not (idb.animation_data and idb.animation_data.action):
                continue
            for fc in _fcurves(idb.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"   # keys sit on both sides of every cut, so it switches cleanly

    def _apply(self, i):
        if self._state == i:
            return
        self._state = i
        sh = self.shots[i]
        S = self.S
        S.camera = self.cams[i]
        for k, o in enumerate(getattr(self, "_eyelights", ())):
            o.hide_render = k != i % 2
        for name, p in self.places.items():
            hide = name != sh.place
            if p.coll.hide_render != hide:
                p.coll.hide_render = hide
        pl = self.places[sh.place]
        w = pl.world or self.base_world
        if w is not None and S.world is not w:
            S.world = w
        if pl.exposure is not None:
            S.view_settings.exposure = pl.exposure
        elif hasattr(self, "_base_exposure"):
            S.view_settings.exposure = self._base_exposure

    # ------------------------------------------------------------- set design check
    def _set_check(self, problems, notes, cols=18, rows=32):
        """Looks through every shot's lens (a grid of rays at the shot's middle frame) and measures the set:
        how much of the frame (below the caption band) is bare (no hit, sky, or one big plain face: an empty floor, a blank wall)
        versus dressed (props, structure, foliage, people), and whether the dressing sits in more than one
        depth layer (foreground near the lens, midground around the subject, background behind it).
        The subject itself is left out. Results go in film.json ("set" per shot)."""
        S = self.S
        if os.environ.get("RXT_SETCHECK", "1") == "0":
            return
        t0 = time.time()
        hidden = {n: p.coll.hide_viewport for n, p in self.places.items()}
        subj_objs = set()                  # characters (any shot's): never scored as scenery
        for sh in self.shots:
            g = getattr(sh.subject, "g", None)          # a raw prop is left out only in its own shot (mine)
            if g is not None:
                subj_objs.add(g.name)
                subj_objs.update(o.name for o in g.children_recursive)
        self.set_report = []
        cur = S.frame_current
        try:
            for i, sh in enumerate(self.shots):
                for n, p in self.places.items():
                    p.coll.hide_viewport = n != sh.place
                f = (sh.f0 + sh.f1) // 2
                S.frame_set(f)
                dg = bpy.context.evaluated_depsgraph_get()
                cam = self.cams[i]
                mw = cam.matrix_world
                o = mw.translation.copy()
                corners = [mw @ v for v in cam.data.view_frame(scene=S)]   # tr, br, bl, tl
                tr, br, bl, tl = corners
                d = (self._path.get(f) or (None, None, None))[2] or 3.0
                bare = dressed = void = surf = 0
                seen = hidden_by = 0               # rays on the subject: seen, or blocked by something near the lens
                blockers = {}
                g = self._subject_root(sh.subject)
                mine = {g.name, *(c.name for c in g.children_recursive)} if g is not None else set()
                layers = [0, 0, 0]
                areas = {}
                for r in range(rows):
                    v = (r + 0.5) / rows
                    if v < TEXT_BAND:                  # the caption band stays calm: not judged
                        continue
                    left, right = tl.lerp(bl, v), tr.lerp(br, v)
                    for c in range(cols):
                        u = (c + 0.5) / cols
                        dirv = (left.lerp(right, u) - o).normalized()
                        hit, loc, nrm, idx, ob, _m = S.ray_cast(dg, o, dirv)
                        if not hit:
                            void += 1
                            continue
                        if ob.name in mine or (ob.parent is not None and ob.parent.name in mine):
                            seen += 1                    # this shot's own subject
                            continue
                        if mine and (loc - o).length < 0.75 * d:    # foreground: does it stand in front of the subject?
                            p2 = loc + dirv * 0.01
                            for _ in range(6):
                                h2, l2, _n, _i, o2, _m2 = S.ray_cast(dg, p2, dirv)
                                if not h2:
                                    break
                                if o2.name in mine or (o2.parent is not None and o2.parent.name in mine):
                                    hidden_by += 1
                                    bn = ob.name + (f" ({ob.active_material.name})" if os.environ.get("RXT_SETDEBUG") and ob.active_material else ""); blockers[bn] = blockers.get(bn, 0) + 1
                                    break
                                p2 = l2 + dirv * 0.01
                        if ob.name in subj_objs or (ob.parent and ob.parent.name in subj_objs):
                            continue                     # another character: checked as a blocker above, not scored as set
                        key = (ob.name, idx)
                        a = areas.get(key)
                        if a is None:
                            try:
                                me = ob.evaluated_get(dg).data
                                sc = ob.matrix_world.to_scale()
                                a = me.polygons[idx].area * abs(sc.x * sc.y * sc.z) ** (2 / 3)
                            except Exception:
                                a = 0.0
                            areas[key] = a
                        if a >= 1.5:
                            if self._textured(ob, idx, dg):
                                surf += 1           # a big face with real texture (brick, tiles, cobbles): half credit
                            else:
                                bare += 1
                            continue
                        dressed += 1
                        dist = (loc - o).length
                        layers[0 if dist < 0.6 * d else 1 if dist < 1.7 * d else 2] += 1
                tot = bare + dressed + void + surf
                if hidden_by > 0.12 * max(1, seen + hidden_by) and hidden_by >= 3:
                    problems.append(f"foreground hides the subject in the {sh.size} shot at {sh.t0}s ({sh.place!r}): "
                                    f"{hidden_by / (seen + hidden_by):.0%} of the character is behind {', '.join(sorted(blockers, key=blockers.get)[::-1][:3])} near the lens. "
                                    f"Foreground pieces frame the subject from the edge of the frame; move them aside")
                if not tot:                        # the lens sees only characters: nothing to score as set
                    self.set_report.append({"t0": sh.t0, "place": sh.place, "size": sh.size, "score": 1.0, "layers": 0,
                                            "subject_hidden": round(hidden_by / max(1, seen + hidden_by), 2) if mine else None})
                    continue
                share = (dressed + 0.5 * surf + 0.25 * void) / tot   # open sky counts a little (an exterior needs some)
                lay = sum(1 for k in layers if dressed and k / max(1, dressed) >= 0.06 and k >= 4)
                rep = {"t0": sh.t0, "place": sh.place, "size": sh.size, "score": round(share, 2), "dressed": round(dressed / tot, 2),
                       "textured": round(surf / tot, 2), "bare": round(bare / tot, 2), "void": round(void / tot, 2), "layers": lay,
                       "subject_hidden": round(hidden_by / max(1, seen + hidden_by), 2) if mine else None}   # None: a point subject, not measured
                self.set_report.append(rep)
                wide = sh.size in ("establishing", "wide", "full", "medium")
                need = SET_NEED.get(self.style, SET_NEED["default"]) * (1 if wide else 0.6)
                if round(share, 2) < round(need, 2):
                    problems.append(f"thin set in the {sh.size} shot at {sh.t0}s ({sh.place!r}): set score {share:.0%} (needs {need:.0%}): "
                                    f"{dressed / tot:.0%} of the frame is props/structure, {bare / tot:.0%} plain floor/wall, {void / tot:.0%} empty sky/void). Dress what this "
                                    f"lens sees: props and structure around the subject, a busy back wall or street, something near the lens")
                elif wide and lay < 2:
                    notes.append(f"flat set in the {sh.size} shot at {sh.t0}s ({sh.place!r}): its dressing sits in one depth "
                                 f"layer; add a foreground piece near the lens or detail far behind the subject")
        finally:
            for n, p in self.places.items():
                p.coll.hide_viewport = hidden[n]
            self._state = None
            S.frame_set(cur)
        print(f"FILM set check in {time.time() - t0:.1f}s: " + ", ".join(
            f"{r['t0']}s {r['score']:.0%}/{r['layers']}L" + (f" hidden {r['subject_hidden']:.0%}" if r["subject_hidden"] else "")
            for r in self.set_report), flush=True)

    @staticmethod
    def _subject_root(subj):
        """The object a shot is about: a Buddy's root (.g) or a raw object; None for a point or no subject."""
        g = getattr(subj, "g", None)
        if g is None and isinstance(subj, bpy.types.Object):
            g = subj
        return g

    def _textured(self, ob, idx, dg, cache={}):
        """Does the face's material vary across the surface (a texture driving its colour or bump)?"""
        try:
            me = ob.evaluated_get(dg).data
            m = ob.material_slots[me.polygons[idx].material_index].material
        except Exception:
            return False
        if m is None or not m.use_nodes:
            return False
        if m.name not in cache:
            nodes = m.node_tree.nodes
            glossy = any(n.type == "BSDF_PRINCIPLED" and not n.inputs["Roughness"].is_linked
                         and n.inputs["Roughness"].default_value < 0.2 for n in nodes)   # a mirror floor shows the set
            cache[m.name] = glossy or any(n.type.startswith("TEX_") or n.type in ("ATTRIBUTE", "VERTEX_COLOR")
                                          for n in nodes)       # textures, or per-face colour (low-poly facets)
        return cache[m.name]

    # ------------------------------------------------------------- 2D transition passes
    def _install_fx(self):
        if not self.fx:
            return
        import numpy as np
        fx = list(self.fx)

        def smear(a, amount):          # horizontal motion smear (whip)
            if amount <= 0:
                return a
            w = a.shape[1]
            n = 9
            acc = np.zeros_like(a)
            for k in range(n):
                acc += np.roll(a, int((k / (n - 1) - 0.5) * amount * w), axis=1)
            return acc / n

        def zoom(a, amount):           # radial zoom blur (push)
            if amount <= 0:
                return a
            h, w = a.shape[:2]
            acc = np.zeros_like(a)
            n = 7
            for k in range(n):
                s = 1 + amount * k / (n - 1)
                yi = np.clip(((np.arange(h) - h / 2) / s + h / 2).astype(int), 0, h - 1)
                xi = np.clip(((np.arange(w) - w / 2) / s + w / 2).astype(int), 0, w - 1)
                acc += a[yi][:, xi]
            return acc / n

        def soft(a, r):                # separable box blur, three passes (close to a gaussian)
            r = int(r)
            if r < 1:
                return a
            out = a
            for ax in (0, 1):
                for _ in range(3):
                    c = np.cumsum(np.pad(out, [(r + 1, r) if k == ax else (0, 0) for k in range(out.ndim)], mode="edge"), axis=ax)
                    n = out.shape[ax]
                    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
                    lo = np.take(c, np.arange(0, n), axis=ax)
                    out = (hi - lo) / (2 * r + 1)
            return out

        amt, split, streak_c, leak_c = self.p["flash"]
        streak_c, leak_c = np.array(streak_c, np.float32), np.array(leak_c, np.float32)

        def small(a):                  # quarter size (effects are soft, so cheap)
            return a[::4, ::4, :3]

        def big(q, h, w):
            return np.repeat(np.repeat(q, 4, axis=0), 4, axis=1)[:h, :w]

        def hit(a, k, st):
            """Lens streak + bloom pulse + colour split. k: 1 at the hit, decaying."""
            h, w = a.shape[:2]
            q = small(a)
            lum = q @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            hot = np.clip((lum - 0.55) / 0.45, 0, 1)[..., None] * q
            streak = soft_axis(hot, w // 4 * 0.12, 1)                       # long horizontal streak
            streak = soft_axis(streak, 1, 0)
            glow = soft(hot, w // 4 * 0.03)
            add = streak * streak_c * (2.2 * k) + glow * (0.6 * k)
            out = a.copy()
            out[..., :3] = 1 - (1 - out[..., :3]) * (1 - np.clip(big(add * amt * st, h, w), 0, 1))  # screen
            px = int(round(w * 0.006 * split * st * k ** 1.5))
            if px:
                out[:, px:, 0], out[:, :px, 0] = out[:, :-px, 0].copy(), out[:, :1, 0].copy()          # the frame's edge stays its own
                out[:, :-px, 2], out[:, -px:, 2] = out[:, px:, 2].copy(), out[:, -1:, 2].copy()
            return out

        def leak(a, u, k):
            """A soft coloured light leak drifting down one edge. u: 0..1 through it, k: strength."""
            h, w = a.shape[:2]
            qh, qw = (h + 3) // 4, (w + 3) // 4
            y = np.linspace(0, 1, qh, dtype=np.float32)[:, None]
            x = np.linspace(0, 1, qw, dtype=np.float32)[None, :]
            cy = 0.85 - 0.5 * u                     # rows are bottom-up: starts high, drifts down
            g = np.exp(-((x - 0.02) ** 2) / 0.05 - ((y - cy) ** 2) / 0.09)[..., None] * leak_c
            out = a.copy()
            out[..., :3] = 1 - (1 - out[..., :3]) * (1 - np.clip(big(g * 0.55 * amt * k, h, w), 0, 1))
            return out

        def soft_axis(a, r, ax):       # box blur along one axis, three passes
            r = int(r)
            if r < 1:
                return a
            out = a
            for _ in range(3):
                c = np.cumsum(np.pad(out, [(r + 1, r) if k == ax else (0, 0) for k in range(out.ndim)], mode="edge"), axis=ax)
                n = out.shape[ax]
                out = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(0, n), axis=ax)) / (2 * r + 1)
            return out

        def apply(base, f):
            for kind, a, b, s in fx:
                if not a <= f <= b:
                    continue
                mid = (a + b) / 2
                k = 1 - abs(f - mid) / ((b - a) / 2 + 1)
                if kind == "whip":
                    base = smear(base, 0.16 * k ** 1.5)
                elif kind == "push":
                    base = zoom(base, 0.12 * k ** 2)
                elif kind == "dip":
                    base = base.copy(); base[..., :3] *= (1 - k) ** 1.5
                elif kind == "defocus":
                    base = soft(base, base.shape[1] * 0.012 * s * k ** 1.4)
                elif kind == "blast":       # the explosion's radial blur, gone in ~0.25 s
                    base = zoom(base, 0.09 * (1 - (f - a) / 8) ** 2)
                elif kind == "white":       # the hook's one white bang (at most one in the first 2.5 s)
                    w = s * (1 - min(1.0, (f - a) / 12)) ** 1.6       # full on the hit, fades out in ~0.4 s
                    base = base.copy()
                    base[..., :3] = base[..., :3] * (1 - w) + np.array((1.0, 0.95, 0.82), np.float32) * w
                elif kind == "hit" and amt > 0:
                    base = hit(base, math.exp(-(f - a) / 3.2), s)
                elif kind == "leak" and amt > 0:
                    u = (f - a) / max(1, b - a)
                    base = leak(base, u, math.sin(math.pi * u) ** 1.2 * s)
            return base

        try:
            import render
        except ImportError:
            render = None
        if render is not None and hasattr(render, "MIX"):
            def other(f):
                """The second picture of a blend: (how much of it shows, switch to that shot, switch back)."""
                if f not in self.mix:
                    return None
                i, w = self.mix[f]

                def show(on):
                    self._force = i if on else None
                    self._apply(i if on else self.owner[f])
                return w, show
            render.MIX = other
        if render is not None and hasattr(render, "FX"):
            render.FX.append(apply)
        elif render is not None:
            prev = render.FINISH          # older render.py: falls back to the finished frame

            def finish(a, f):
                a = apply(a, f)
                return prev(a, f) if prev else a
            render.FINISH = finish

    # ------------------------------------------------------------- the check
    def _report(self, problems, notes, speeds):
        shots = self.shots
        dur = self.frames / FPS
        on = {}
        for sh in shots:
            on[sh.place] = on.get(sh.place, 0) + (sh.f1 - sh.f0 + 1) / FPS
        used = [p for p in on if on[p] > 0]
        technical = len(problems)  # what comes after this is our house way of filming, up to the camera speed check
        want = 4 if dur >= 17 else 3 if dur >= 9 else 2
        if len(used) < want:
            problems.append(f"{len(used)} place(s) on screen: a Reel this long needs {want} genuinely different places")
        for p, s in on.items():
            if s < 2.0:
                problems.append(f"place {p!r} is on screen only {s:.1f}s (give each place at least 2 s)")
        unused = [p for p in self.places if p not in on]
        if unused:
            problems.append("built but never filmed (costs build time for nothing): " + ", ".join(unused))
        need = max(4, math.ceil(dur / 4.5))
        if len(shots) < need:
            problems.append(f"{len(shots)} shots for {dur:.0f}s: use at least {need} (a new shot every 2-4 s)")
        if len({s.size for s in shots}) < 3:
            problems.append("use at least 3 different shot sizes (wide, medium, close...)")
        for a, b in zip(shots, shots[1:]):
            if a.place == b.place and a.size == b.size and a.angle == b.angle and a.subject is b.subject \
                    and abs((a.yaw or 0) - (b.yaw or 0)) < 20:
                problems.append(f"jump cut at {b.t0}s: same place, size and angle as the shot before")
        for sh in shots:
            ln = (sh.f1 - sh.f0 + 1) / FPS
            if ln < 0.7:
                problems.append(f"shot at {sh.t0}s is only {ln:.2f}s (too short to read; at least 0.7 s)")
            if ln > 7 and sh.move == "static":
                problems.append(f"static shot at {sh.t0}s holds {ln:.1f}s (give it a move or split it)")
        # retention: the opening, rhythm and a re-hook in the middle (cheap to fix, costly to miss)
        f0 = shots[0]
        if f0.size == "establishing" and not f0.pos:
            problems.append("the first shot is an establishing shot: open on the subject (wide or closer) so the "
                            "viewer knows what the Reel is about in the first second")
        first_len = (f0.f1 - f0.f0 + 1) / FPS
        if len(shots) > 1 and first_len > 4.2:
            problems.append(f"the first shot holds {first_len:.1f}s: cut by about 3.5 s (the hook needs a second look "
                            f"in a new framing before the viewer decides to stay)")
        for a, b, c in zip(shots, shots[1:], shots[2:]):
            if a.size == b.size == c.size:
                problems.append(f"three {a.size} shots in a row from {a.t0}s: change the shot size")
            if a.move == b.move == c.move and a.move != "static":
                notes.append(f"three {a.move} shots in a row from {a.t0}s: vary the move")
        for sh in shots:
            ln = (sh.f1 - sh.f0 + 1) / FPS
            if 6.5 < ln <= 7 or (ln > 7 and sh.move != "static"):
                problems.append(f"shot at {sh.t0}s holds {ln:.1f}s: split it (a new framing every 2-4 s keeps viewers)")
        if dur >= 12 and len(shots) > 3:
            idx = {s: k for k, s in enumerate(ORDER)}
            strong = {"low", "worm", "high", "top"}

            def interrupt(a, b):
                return (a.place != b.place or abs(idx[a.size] - idx[b.size]) >= 2
                        or (b.angle in strong and b.angle != a.angle) or b.into in ("smash", "push", "whip_left", "whip_right", "whip"))
            mids = [b for a, b in zip(shots, shots[1:]) if 0.3 * dur <= b.t0 <= 0.72 * dur and interrupt(a, b)]
            if not mids:
                problems.append(f"no re-hook between {0.3 * dur:.0f}s and {0.72 * dur:.0f}s: put one pattern interrupt "
                                f"there (a new place, a jump of two shot sizes, a strong low/high/top angle or a smash/push cut)")
        if len({s.angle for s in shots}) < 2:
            notes.append("every shot uses the same angle: use low or high where the story's power shifts")
        if shots[-1].place != f0.place:
            notes.append("the last shot is not in the first place: a loop ending (last shot matching the first) helps rewatches")
        if self.trend:  # the trend decides about places, shot count and rhythm
            del problems[technical:]
        fast = [(v, i) for v, i in speeds if v > 70]
        if fast:
            v, i = max(fast)
            problems.append(f"shot {i + 1} turns the camera {v:.0f} deg/s (keep moves under ~70 deg/s; whips are the exception)")
        plan = {"style": self.style, "duration": round(dur, 2),
                "places": {n: {"seconds": round(on.get(n, 0), 2), "objects": getattr(p, "objects", 0),
                               "build_s": getattr(p, "build_s", 0)}
                           for n, p in self.places.items()},
                "shots": [{"t0": s.t0, "t1": s.t1, "place": s.place, "size": s.size, "angle": s.angle,
                           "move": s.move, "into": s.into, "open": s.open, "lens": s.lens_used, "fstop": s.fstop_used,
                           "note": s.note} for s in shots],
                "hook": [round((h - 1) / FPS, 2) for h in getattr(self, "hook_frames", [])],
                "fx": self._effects(),
                "set": getattr(self, "set_report", []),
                "check": "PASS" if not problems else "FAIL", "problems": problems, "notes": notes}
        try:
            with open(os.path.join(os.getcwd(), "film.json"), "w") as fh:
                json.dump(plan, fh, indent=1)
        except OSError:
            pass
        print(f"FILM {len(shots)} shots, places: " + ", ".join(f"{n} {on.get(n, 0):.1f}s" for n in self.places), flush=True)
        for s in shots:
            print(f"FILM  {s.t0:5.1f}-{s.t1:5.1f}s  {s.place:<14} {s.size:<12} {s.angle:<5} {s.move:<22} in:{s.into}", flush=True)
        for n in notes:
            print("FILM_NOTE", n, flush=True)
        print("FILM_CHECK", plan["check"] + ("" if not problems else ": " + " | ".join(problems)), flush=True)
