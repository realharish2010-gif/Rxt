"""People for any look: one skeleton and one acting library, many bodies. Original characters, built from numbers.

    from actor import Actor
    a = Actor("meera", (0, 3, 0), body="block", skin="C98B5E", top="E8503A", bottom="2B3A67", hair="bun", hair_col="221815")
    a.go(1, 60, (0.5, 2))                      walks there, turning into the direction (run=True runs)
    a.act(60, 120, "wave"); a.act(120, 200, "sit", seat=0.45)
    a.face(1, "happy"); a.face(90, "shocked"); a.talk(95, 130)
    a.pose(200, 240, arm_r=(60, 20, 80, 0), head=(0, 30, 0))         any pose, in degrees
    a.hold(phone, "r")
    a.finish(FRAMES)                           always last, once

body: "block" (boxes with soft edges: block-world games), "toon" (big head, soft limbs: animated films), "figure" (grown-up
proportions: story games, mannequins, crowds far away), or a dict that changes any of BODIES' numbers. They face -y at rz=0,
like everything here. "l" and "r" are the sides as the viewer sees them when the character faces the camera.
Everything is computed from the frame number, so any frame is the same on any machine.
"""
import math, os, tempfile, zlib
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import kit

# shares of the height: head (width, depth, height), torso (width, depth, height), leg length, arm length, limb thickness;
# box: corner radius as a share of the part (0.12 = a soft-edged box), None = round forms; face: how eyes are drawn
BODIES = {
    "block":  dict(head=(0.215, 0.20, 0.205), torso=(0.29, 0.155, 0.33), leg=0.405, arm=0.355, limb=0.118, hand=0.11, foot=(0.128, 0.19, 0.07), neck=0.015, box=0.14, face="dots"),
    "toon":   dict(head=(0.33, 0.31, 0.335), torso=(0.215, 0.165, 0.29), leg=0.325, arm=0.32, limb=0.066, hand=0.075, foot=(0.09, 0.17, 0.065), neck=0.02, box=None, face="big"),
    "figure": dict(head=(0.105, 0.125, 0.145), torso=(0.21, 0.125, 0.33), leg=0.475, arm=0.40, limb=0.062, hand=0.055, foot=(0.06, 0.15, 0.05), neck=0.045, box=None, face="small"),
}
REST = dict(arm_l=(0, 7, 8, 0), arm_r=(0, 7, 8, 0), leg_l=(0, 3, 0), leg_r=(0, 3, 0), spine=(0, 0, 0), head=(0, 0, 0), lift=0.0, seat=(0.0, 0.0))

# expression: (eyes, brows (tilt: + angry, - worried; height), mouth)
FACES = {"neutral": ("open", (0, 0), "flat"), "happy": ("open", (0, .1), "smile"), "grin": ("open", (0, .2), "grin"), "laugh": ("closed_up", (0, .3), "laugh"),
         "sad": ("half", (-.8, 0), "frown"), "crying": ("closed", (-1, .1), "wail"), "angry": ("half", (1, -.3), "frown"), "rage": ("open", (1.2, -.3), "teeth"),
         "shocked": ("wide", (0, .8), "o"), "scared": ("wide", (-1, .5), "wobble"), "worried": ("open", (-.8, .2), "wobble"), "smug": ("half", (.2, .1), "smirk"),
         "deadpan": ("half", (0, -.1), "flat"), "sleepy": ("closed", (0, 0), "small"), "confused": ("open", (-.4, .5), "smirk"), "determined": ("open", (.8, -.2), "flat"),
         "wink": ("wink", (0, .2), "grin"), "love": ("hearts", (0, .3), "smile"), "dead": ("crosses", (0, 0), "flat")}


# ---------------------------------------------------------------- shapes
def _mesh(name, bm, m, smooth=True):
    bm.normal_update(); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def part(size, m, box=None, taper=1.0, name="part", z=0.0, bulge=2.5):
    """A box with soft edges (box = corner radius as a share of its smallest side) or a round form; taper: the bottom's
    size against the top's. z: where its middle sits."""
    w, d, h = size; bm = bmesh.new()
    if box:
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((w, d, h, 1)))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=box * min(size), segments=4, profile=0.5, affect="EDGES", clamp_overlap=True)
    else:
        n, k = 28, 16; rings = []
        for i in range(k + 1):
            t = math.pi * i / k; c, s = math.cos(t), math.sin(t); q = 2 / bulge
            zz, r = math.copysign(abs(c) ** q, c) * h / 2, s ** q
            rings.append([bm.verts.new((math.copysign(abs(math.cos(a)) ** (2 / 2.2), math.cos(a)) * r * w / 2, math.copysign(abs(math.sin(a)) ** (2 / 2.2), math.sin(a)) * r * d / 2, zz))
                          for a in (2 * math.pi * j / n for j in range(n))] if 0 < i < k else [bm.verts.new((0, 0, zz))])
        for a, b in zip(rings, rings[1:]):
            for j in range(n):
                q = (a[0], b[j], b[(j + 1) % n]) if len(a) == 1 else (a[j], b[0], a[(j + 1) % n]) if len(b) == 1 else (a[j], b[j], b[(j + 1) % n], a[(j + 1) % n])
                bm.faces.new(q)
    for v in bm.verts:
        k = taper + (1 - taper) * (v.co.z / h + 0.5); v.co.x *= k; v.co.y *= k; v.co.z += z
    o = _mesh(name, bm, m)
    if box:                                                       # flat sides stay flat, only the corners are round
        md = o.modifiers.new("flat", "WEIGHTED_NORMAL"); md.keep_sharp = True
    return o


# ---------------------------------------------------------------- drawn faces
def _draw_eyes(kind, brows, style, blink=False):
    from PIL import Image, ImageDraw
    S = 768; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ink = (34, 24, 28, 255)
    big = style == "big"; ex, ey = (S * (.235 if big else .19 if style == "small" else .215)), S * .46
    rx, ry = {"big": (S * .122, S * .158), "dots": (S * .058, S * .092), "small": (S * .06, S * .055)}[style]
    kind = "closed" if blink and kind not in ("closed_up", "hearts", "crosses") else kind
    for sx in (-1, 1):
        x = S / 2 + sx * ex; k = "closed_up" if kind == "wink" and sx > 0 else "open" if kind == "wink" else kind; w = int(S * .022)
        if k in ("closed", "closed_up"):
            r = rx * (1.0 if big else 1.5); a = (200, 340) if k == "closed_up" else (20, 160); yy = ey + (r * .5 if k == "closed_up" else -r * .35)
            d.arc([x - r, yy - r, x + r, yy + r], *a, fill=ink, width=w)
        elif k == "crosses":
            r = rx * (.7 if big else 1.3)
            for q in (-1, 1):
                d.line([x - r, ey - q * r, x + r, ey + q * r], fill=ink, width=w)
        elif k == "hearts":
            r = rx * (.9 if big else 1.6); p = [(x + r * .062 * 16 * math.sin(t) ** 3, ey - r * .062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in (i * math.tau / 40 for i in range(40))]
            d.polygon(p, fill=(232, 40, 72, 255))
        else:
            g = 1.18 if k == "wide" else 1.0; a, b = rx * g, ry * g
            if big or style == "small":
                d.ellipse([x - a, ey - b, x + a, ey + b], fill=(255, 255, 255, 255), outline=(96, 74, 74, 255), width=int(S * .007))
                if k != "half":
                    d.arc([x - a - 3, ey - b - 3, x + a + 3, ey + b + 3], 195, 345, fill=ink, width=int(S * (.022 if big else .014)))
                q = a * (.5 if k == "wide" else .74); cx, cy = x - sx * a * .12, ey + b * .06
                d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=(74, 46, 34, 255)); p = q * .58; d.ellipse([cx - p, cy - p, cx + p, cy + p], fill=ink)
                h = q * .36; d.ellipse([cx - q * .5 - h, cy - q * .5 - h, cx - q * .5 + h, cy - q * .5 + h], fill=(255, 255, 255, 255))
                if k == "half":                                   # the upper lid, in clear: the skin shows through it
                    lid = Image.new("L", im.size, 0); ImageDraw.Draw(lid).rectangle([x - a - 9, ey - b - 9, x + a + 9, ey - b * .12], fill=255)
                    im.paste((0, 0, 0, 0), mask=lid); d = ImageDraw.Draw(im); d.line([x - a, ey - b * .12, x + a, ey - b * .12], fill=ink, width=int(S * .02))
            else:
                if k == "wide":
                    d.ellipse([x - a * 1.7, ey - b * 1.25, x + a * 1.7, ey + b * 1.25], fill=(255, 255, 255, 255)); a, b = a * .75, b * .6
                d.ellipse([x - a, ey - b * (.45 if k == "half" else 1), x + a, ey + b], fill=ink); h = a * .32
                if k != "half":
                    d.ellipse([x - a * .3 - h, ey - b * .5 - h, x - a * .3 + h, ey - b * .5 + h], fill=(255, 255, 255, 255))
        tilt, up = brows; l = rx * (1.0 if big else 1.5); yb = ey - ry * (1.35 if big else 1.75) - S * .02 - up * S * .055
        d.line([x - sx * l, yb + tilt * S * .035, x + sx * l, yb - tilt * S * .035], fill=ink, width=int(S * (.03 if big else .024)), joint="curve")
    return im


def _draw_mouth(kind, style):
    from PIL import Image, ImageDraw
    S = 768; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ink, dark, red, white = (34, 24, 28, 255), (84, 22, 26, 255), (226, 96, 100, 255), (255, 255, 255, 255)
    k = {"big": 0.8, "dots": 1.0, "small": 0.8}[style]; x, y = S / 2, S * (.735 if style == "big" else .70); w = int(S * .022)

    def open_(a, b, flat=True, tongue=True, teeth=False):
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); e = ImageDraw.Draw(lay); box = [x - a, y - (b if flat else b / 2), x + a, y + (b if flat else b / 2)]
        shape = Image.new("L", im.size, 0); (ImageDraw.Draw(shape).chord(box, 0, 180, fill=255) if flat else ImageDraw.Draw(shape).ellipse(box, fill=255))
        e.rectangle([0, 0, S, S], fill=dark)
        if tongue:
            e.ellipse([x - a * .6, y + b * (.45 if flat else .1), x + a * .6, y + b * 1.3], fill=red)
        if teeth:
            e.rectangle([x - a, y - b, x + a, y + b * .24], fill=white)
        im.paste(lay, mask=shape)
    s = S * k
    if kind == "smile":
        d.arc([x - s * .13, y - s * .16, x + s * .13, y + s * .07], 25, 155, fill=ink, width=w)
    elif kind == "frown":
        d.arc([x - s * .11, y, x + s * .11, y + s * .2], 205, 335, fill=ink, width=w)
    elif kind == "flat":
        d.line([x - s * .09, y + s * .02, x + s * .09, y + s * .02], fill=ink, width=w)
    elif kind == "smirk":
        d.arc([x - s * .10, y - s * .15, x + s * .16, y + s * .05], 40, 130, fill=ink, width=w)
    elif kind == "wobble":
        d.line([(x + s * (-.11 + .22 * i / 24), y + s * .02 + math.sin(i / 24 * math.tau * 1.5) * s * .016) for i in range(25)], fill=ink, width=w, joint="curve")
    elif kind in ("grin", "laugh"):
        open_(s * (.15 if kind == "grin" else .17), s * (.12 if kind == "grin" else .19), teeth=True)
    elif kind == "teeth":
        d.rounded_rectangle([x - s * .14, y - s * .04, x + s * .14, y + s * .07], radius=int(s * .04), fill=white, outline=ink, width=w)
        d.line([x - s * .14, y + s * .015, x + s * .14, y + s * .015], fill=ink, width=w // 2)
        for i in (-1, 0, 1):
            d.line([x + i * s * .07, y - s * .04, x + i * s * .07, y + s * .07], fill=ink, width=w // 2)
    elif kind == "wail":
        open_(s * .13, s * .24, flat=False)
    else:                                                          # o, and the talking shapes small, mid, wide
        a, b = {"o": (.055, .13), "small": (.045, .045), "mid": (.08, .09), "wide": (.11, .14)}[kind]; open_(s * a, s * b, flat=False, tongue=kind in ("mid", "wide"))
    return im


# ---------------------------------------------------------------- acting: (t seconds, energy, seed) -> a pose
def _s(t, hz, ph=0.0):
    return math.sin(t * math.tau * hz + ph)


def _p(**k):
    return k


ACTS = {
    "idle":    lambda t, e, q: _p(spine=(1.5 * _s(t, .28, q), 1.5 * _s(t, .19, q), 0), head=(1.5 * _s(t, .23, q + 1), 4 * _s(t, .13, q), 0), arm_l=(2 * _s(t, .28, q), 7, 9, 0), arm_r=(-2 * _s(t, .28, q), 7, 9, 0)),
    "still":   lambda t, e, q: {},
    "wave":    lambda t, e, q: _p(arm_r=(0, 88, 78 + 22 * _s(t, 2.0) * e, 90), spine=(0, -4, 0), head=(0, 0, 5)),
    "point":   lambda t, e, q: _p(arm_r=(86, 4, 2, 0), spine=(6, 0, 6), leg_l=(10, 4, 4), head=(0, 0, 0)),
    "up":      lambda t, e, q: _p(arm_r=(0, 172, 4, 0), head=(-14, 0, 0)),
    "cheer":   lambda t, e, q: _p(arm_l=(0, 158 + 10 * _s(t, 2.4), 18, 90), arm_r=(0, 158 - 10 * _s(t, 2.4), 18, 90), lift=.10 * e * abs(_s(t, 1.4)), head=(-10, 0, 0)),
    "shrug":   lambda t, e, q: _p(arm_l=(12, 30, 95, 62), arm_r=(12, 30, 95, 62), head=(0, 0, 12), spine=(-3, 0, 0)),
    "think":   lambda t, e, q: _p(arm_r=(48, -8, 128, -10), arm_l=(34, -14, 92, -60), head=(8, -8, 7), spine=(3, 0, 0)),
    "phone":   lambda t, e, q: _p(arm_l=(40, -6, 88, -14), arm_r=(40, -6, 88 + 4 * _s(t, 1.7), -14), head=(24, 0, 0), spine=(7, 0, 0)),
    "talk":    lambda t, e, q: _p(arm_l=(24 + 16 * _s(t, .9, q), 12, 78 + 16 * _s(t, 1.3, q), 10), arm_r=(24 + 16 * _s(t, .8, q + 2), 12, 78 + 18 * _s(t, 1.1, q + 1), 10), head=(4 * _s(t, 1.2), 6 * _s(t, .5), 3 * _s(t, .8)), spine=(2 + 2 * _s(t, .7), 0, 5 * _s(t, .45))),
    "argue":   lambda t, e, q: _p(arm_l=(40 + 26 * _s(t, 2.1, q), 24, 70, 10), arm_r=(62 + 22 * _s(t, 2.6, q), 8, 40, 0), spine=(12 + 3 * _s(t, 2.1), 0, 8 * _s(t, 1.05)), head=(-6, 5 * _s(t, 1.6), 0), leg_l=(12, 5, 6)),
    "facepalm": lambda t, e, q: _p(arm_r=(70, -16, 138, -18), head=(26, 0, -4), spine=(8, 0, 0)),
    "hands_on_head": lambda t, e, q: _p(arm_l=(10, 118, 128, 80), arm_r=(10, 118, 128, 80), head=(-4, 8 * _s(t, .8), 0), spine=(-4, 0, 0)),
    "crossed": lambda t, e, q: _p(arm_l=(38, -12, 104, -72), arm_r=(44, -10, 104, -72), spine=(-3, 0, 0)),
    "hips":    lambda t, e, q: _p(arm_l=(-16, 46, 96, -80), arm_r=(-16, 46, 96, -80), leg_l=(0, 9, 0), leg_r=(0, 9, 0)),
    "sad":     lambda t, e, q: _p(spine=(20, 0, 0), head=(30 + 2 * _s(t, .3), 0, 0), arm_l=(20, 2, 6, 0), arm_r=(20, 2, 6, 0), leg_l=(0, 2, 4), leg_r=(0, 2, 4)),
    "scared":  lambda t, e, q: _p(arm_l=(58, -4, 122, -8), arm_r=(58, -4, 122, -8), spine=(-8 + 1.5 * _s(t, 9), 1.2 * _s(t, 11), 0), leg_l=(12, -2, 24), leg_r=(12, -2, 24), head=(4, 0, 0)),
    "jumpscare": lambda t, e, q: _p(arm_l=(24, 88, 74, 78), arm_r=(24, 88, 74, 78), spine=(-14, 0, 0), leg_l=(26, 8, 34), leg_r=(-8, 8, 18), lift=.16 * e * max(0, math.sin(min(t, .5) * math.tau))),
    "sit":     lambda t, e, q: _p(leg_l=(88, 6, 88), leg_r=(88, 6, 88), arm_l=(34, 4, 46, 0), arm_r=(34, 4, 46, 0), spine=(3 + 1.2 * _s(t, .27), 0, 0)),
    "floor":   lambda t, e, q: _p(leg_l=(82, 16, 112), leg_r=(82, 16, 112), arm_l=(44, -6, 40, -20), arm_r=(44, -6, 40, -20), spine=(12, 0, 0), seat=.07),
    "crouch":  lambda t, e, q: _p(leg_l=(96, 10, 132), leg_r=(66, 10, 124), arm_l=(60, 0, 60, 0), arm_r=(60, 0, 60, 0), spine=(24, 0, 0), head=(-18, 0, 0)),
    "bounce":  lambda t, e, q: _p(leg_l=(20 + 16 * _s(t, 2) * e, 7, 40 + 32 * _s(t, 2) * e), leg_r=(20 + 16 * _s(t, 2) * e, 7, 40 + 32 * _s(t, 2) * e), arm_l=(30 + 22 * _s(t, 2), 18, 92, 0), arm_r=(30 - 22 * _s(t, 2), 18, 92, 0), spine=(4, 7 * _s(t, 1), 0), head=(8 * _s(t, 2), 0, 6 * _s(t, 1))),
    "sway":    lambda t, e, q: _p(spine=(0, 11 * _s(t, 1) * e, 9 * _s(t, 1)), arm_l=(8, 60 + 40 * _s(t, 1), 62, 90), arm_r=(8, 60 - 40 * _s(t, 1), 62, 90), leg_l=(8 + 8 * _s(t, 1), 8, 16 + 16 * _s(t, 1)), leg_r=(8 - 8 * _s(t, 1), 8, 16 - 16 * _s(t, 1)), head=(0, 0, -8 * _s(t, 1))),
    "lie":     lambda t, e, q: _p(arm_l=(0, 26, 10, 0), arm_r=(0, 26, 10, 0), leg_l=(2, 7, 4), leg_r=(2, 7, 4)),
}


def _gait(ph, run):
    """One full step cycle per 2 pi of ph."""
    c, s = math.cos(ph), math.sin(ph); A, K = (46, 88) if run else (27, 46)
    leg = lambda sg: (A * c * sg + (10 if run else 2), 2, 6 + K * max(0.0, math.sin(ph if sg > 0 else ph + math.pi) * -1) ** 1.1 + (14 if run else 0))
    B = 52 if run else 25
    return dict(leg_l=leg(1), leg_r=leg(-1), arm_l=(-B * c, 7, 88 if run else 16, 0), arm_r=(B * c, 7, 88 if run else 16, 0),
                spine=(13 if run else 3, 0, 7 * c), head=(-8 if run else -1, -5 * c, 0), lift=(.07 * abs(s) if run else 0.0))


class Actor:
    def __init__(self, name, loc=(0, 0, 0), body="toon", height=1.7, rz=0.0, skin="C98B5E", top="3E7CB1", sleeves="short", bottom="2B3A67", legs="trousers",
                 shoes="F2F2F0", hair="short", hair_col="231815", hat=None, hat_col="D8432E", glasses=False, stripe=None, seed=None, rough=0.55):
        """top, bottom, shoes, skin: a hex colour or any material (e.g. L.surface("denim_fabric", .5, coords="object")).
        sleeves: short long none. legs: trousers shorts skirt. hair: short fringe bob long bun curly spiky none. hat: cap beanie."""
        b = {**BODIES["toon"], **body} if isinstance(body, dict) else dict(BODIES[body])
        self.b, self.name, self.height = b, name, height
        self.seed = zlib.crc32(name.encode()) % 97 if seed is None else seed
        self.scale, self.faces = height / 2.5, {}                    # what film.Director reads: size, and "this is a character"
        self._acts, self._moves, self._turns, self._expr, self._talk, self._looks, self._hops = [], [], [(1, 1, rz)], [], [], [], []
        self.base, H, box = Vector(loc), height, b["box"]
        mat = lambda c, r=rough: c if isinstance(c, bpy.types.Material) else kit.mat(c, r)
        skin_, top_, bot_, shoe_, hair_ = mat(skin, .5), mat(top, .8), mat(bottom, .85), mat(shoes, .45), mat(hair_col, .6)
        E = lambda n, p, at=(0, 0, 0): self._child(kit.empty(at, f"{name}_{n}"), p)
        self.g = kit.empty(loc, f"actor_{name}"); self.g.rotation_euler.z = rz
        tw, td, th = (v * H for v in b["torso"]); ll, al, lw = b["leg"] * H, b["arm"] * H, b["limb"] * H; fw, fd, fh = (v * H for v in b["foot"])
        self.thigh, self.shin = (ll - fh * .6) * .5, (ll - fh * .6) * .5; self.sole = fh * .6; self.leg = ll
        P = lambda size, m, parent, at, taper=1.0, bx=box, n="part", bulge=2.5: self._child(part(size, m, bx, taper, f"{name}_{n}", bulge=bulge), parent, at)
        J = self.J = {"hip": E("hip", self.g, (0, 0, ll))}
        J["spine"] = E("spine", J["hip"])
        P((tw, td, th), top_, J["spine"], (0, 0, th * .5), .92 if box else .80, n="torso", bulge=2.8)
        P((tw * (.99 if box else .86), td * (1.02 if box else .96), th * (.2 if box else .3)), bot_, J["hip"], (0, 0, 0 if box else th * .02), n="hips", bulge=3)
        if stripe:
            P((tw * 1.012, td * 1.03, th * .16), mat(stripe, .8), J["spine"], (0, 0, th * .56), n="stripe", bx=box and .1, bulge=6)
        if legs == "skirt":
            P((tw * 1.06, td * 1.12, ll * .56), bot_, J["hip"], (0, 0, -ll * .2), 1.3 if box else 1.55, n="skirt", bulge=9)
        hw, hd, hh = (v * H for v in b["head"]); nk = b["neck"] * H
        P((lw * .8, lw * .8, nk + th * .16), skin_, J["spine"], (0, 0, th + nk * .4), n="neck")
        J["head"] = E("head", J["spine"], (0, 0, th + nk))
        self.headsize = (hw, hd, hh); self.top_ = ll + th + nk + hh
        head = P((hw, hd, hh), skin_, J["head"], (0, 0, hh * .5), 1.0 if box else (.9 if b["face"] == "big" else .8), n="head", bulge=2.4); self._head = head
        if not box:
            for sx in (-1, 1):
                P((hw * .13, hd * .16, hh * .2), skin_, J["head"], (sx * hw * .49, 0, hh * .45), n="ear", bulge=2.2)
            P((hw * .12, hd * .14, hh * .1), skin_, J["head"], (0, -hd * .5, hh * .40), n="nose", bulge=2.1)
        self._hair(hair, hair_, P, J["head"], hat)
        if hat:
            hm = mat(hat_col, .75)
            P((hw * 1.12, hd * 1.12, hh * (.34 if hat == "cap" else .46)), hm, J["head"], (0, 0, hh * (.93 if hat == "cap" else .9)), n="hat", bulge=2.6, bx=box and .2)
            if hat == "cap":
                P((hw * .96, hd * .62, hh * .07), hm, J["head"], (0, -hd * .72, hh * .80), n="peak", bx=box and .3)
            else:
                P((hw * 1.17, hd * 1.17, hh * .16), hm, J["head"], (0, 0, hh * .74), n="cuff", bx=box and .3, bulge=5)
        if glasses:
            gm = kit.mat("1A1A1E", .3); r = hw * (.17 if b["face"] == "big" else .15); ez = hh * .54
            for sx in (-1, 1):
                o = kit.tube([(sx * hw * .235 + r * math.cos(a), -hd * .53, ez + r * math.sin(a)) for a in (k * math.tau / 16 for k in range(17))], hw * .018, gm); self._child(o, J["head"])
            self._child(kit.tube([(-hw * .235 + r, -hd * .54, ez), (hw * .235 - r, -hd * .54, ez)], hw * .016, gm), J["head"])
        for sd, sx in (("l", -1), ("r", 1)):
            sh = J["arm_" + sd] = E("arm_" + sd, J["spine"], (sx * (tw / 2 + (lw * .52 if box else -lw * .1)), 0, th * (.96 if box else .88) - (lw * .3 if box else 0))); sh.rotation_mode = "ZXY"
            u = al * .5; long_, none_ = sleeves == "long", sleeves == "none"; k = 1.14 if box is None else 1.0
            P((lw * k, lw * k, u * (1.12 if box else 1.3)), skin_ if none_ else top_, sh, (0, 0, -u * .5 + (0 if box else u * .02)), n="uparm", bulge=4.5)
            el = J["elbow_" + sd] = E("elbow_" + sd, sh, (0, 0, -u))
            P((lw * (.97 if box else .92), lw * (.97 if box else .92), u * 1.1), top_ if long_ else skin_, el, (0, 0, -u * .42), .96, n="forearm", bulge=4.5)
            hn = J["hand_" + sd] = E("hand_" + sd, el, (0, 0, -u * 1.0)); q = b["hand"] * H
            P((q * (1.02 if box else .9), q * (1.02 if box else .95), q * (.9 if box else 1.2)), skin_, hn, (0, 0, -q * .2), n="hand")
            if not box:
                P((q * .34, q * .4, q * .7), skin_, hn, (-sx * q * .1, -q * .5, -q * .05), n="thumb")
            hp = J["leg_" + sd] = E("leg_" + sd, J["hip"], (sx * (tw * .5 - lw * .56 if box else tw * .24), 0, 0)); hp.rotation_mode = "ZXY"; lk = 1.0 if box else 1.28
            wide = min(lw * 1.13, tw * .497) if box else lw * lk
            P((wide, wide if box else lw * lk, self.thigh * 1.16), bot_ if legs != "skirt" else skin_, hp, (0, 0, -self.thigh * .5), .97, n="thigh", bulge=4.5)
            kn = J["knee_" + sd] = E("knee_" + sd, hp, (0, 0, -self.thigh))
            P((wide * .96, wide * .96, self.shin * 1.12), bot_ if legs == "trousers" else skin_, kn, (0, 0, -self.shin * .46), .96, n="shin", bulge=4.5)
            ft = J["foot_" + sd] = E("foot_" + sd, kn, (0, 0, -self.shin))
            P((fw, fd, fh), shoe_, ft, (0, -fd * .16, -fh * .1), n="shoe", bulge=3.2); P((fw * 1.04, fd * 1.03, fh * .24), kit.mat("F4F1EA", .6), ft, (0, -fd * .16, -fh * .48), n="sole", bulge=5, bx=box and .3)

    @staticmethod
    def _child(o, parent, at=None):
        o.parent = parent
        if at is not None:
            o.location = at
        return o

    def _hair(self, kind, m, P, head, hat):
        w, d, h = self.headsize; bx = self.b["box"]
        if kind == "none":
            return
        cap = lambda: P((w * 1.07, d * 1.07, h * (.34 if bx else .72)), m, head, (0, d * (.03 if bx else .07), h * (.88 if bx else .74)), n="hair", bx=bx and .2, bulge=2.3)
        back = lambda low, k=1.0: P((w * 1.08 * k, d * .5, h * (1.02 - low)), m, head, (0, d * .34, h * (.52 + low / 2)), n="hairback", bx=bx and .2, bulge=3)
        if not hat:
            cap()
        if bx:
            for sx in (-1, 1):
                P((w * .1, d * .7, h * .36), m, head, (sx * w * .51, d * .16, h * .66), n="side", bx=.2)
        back({"bob": .02, "long": -.75, "bun": .2, "fringe": .2}.get(kind, .28))
        if kind in ("fringe", "bob", "long") and not hat:
            if bx:
                P((w * 1.04, d * .3, h * .24), m, head, (0, -d * .42, h * .86), n="fringe", bx=.25)
            for i in range(0 if bx else 6):                       # combed locks lying on the forehead
                a = (i - 2.5) / 2.5; o = P((w * .33, d * .17, h * .36), m, head, (a * w * .37, -d * (.47 - .17 * a * a), h * (.82 - .05 * a * a)), 0.5, n="fringe", bulge=2.3); o.rotation_euler = (-.42, a * .42, a * .75)
        if kind == "short" and not hat:
            P((w * .74, d * .34, h * .2), m, head, (w * .12, -d * .34, h * (1.0 if bx else .95)), n="quiff", bx=bx and .3)
        if kind in ("bob", "long"):
            for sx in (-1, 1):
                P((w * .17, d * .66, h * (.8 if kind == "bob" else 1.15)), m, head, (sx * w * .52, d * .05, h * (.5 if kind == "bob" else .32)), n="lock", bx=bx and .25, bulge=3)
        if kind == "bun":
            P((w * .46, d * .46, h * .4), m, head, (0, d * .3, h * 1.14), n="bun", bx=bx and .25)
        if kind in ("curly", "spiky") and not hat:
            rng = np.random.default_rng(self.seed + 5)
            for i in range(26 if kind == "curly" else 16):
                a, r = i * 2.4, math.sqrt((i + .5) / (26 if kind == "curly" else 16)); x, y = math.cos(a) * r * .5, math.sin(a) * r * .5 + .06; z = 1.02 - r * r * .3; k = rng.uniform(.8, 1.2)
                if kind == "curly":
                    P((w * .3 * k, d * .3 * k, h * .28 * k), m, head, (x * w, y * d, z * h), n="curl", bulge=2.1, bx=bx and .3)
                else:
                    o = P((w * .24 * k, d * .24 * k, h * .5 * k), m, head, (x * w * .9, y * d * .9, z * h), 2.6, n="spike", bx=None); o.rotation_euler = (-y * 1.7, x * 1.7, 0)

    # ------------------------------------------------------------ acting (frames, 1-based)
    def act(self, f0, f1, what, energy=1.0, **over):
        """One of ACTS from f0 to f1; it eases in from whatever came before. over: any joint of pose() on top. seat= (metres)
        for sitting on something. Between acts the character idles."""
        assert what in ACTS, f"act must be one of {sorted(ACTS)}"
        self._acts.append((f0, f1, what, energy, over))

    def pose(self, f0, f1, **joints):
        """Your own pose, in degrees: arm_l / arm_r = (forward, out, elbow, roll: + turns the forearm up), leg_l / leg_r =
        (forward, out, knee), spine = (lean forward, sideways, twist), head = (nod, turn, tilt), lift (off the ground, share of
        a leg), seat (height of the hips when sitting, metres)."""
        assert set(joints) <= set(REST), f"joints are {sorted(REST)}"
        self._acts.append((f0, f1, "still", 1.0, joints))

    def go(self, f0, f1, to, run=False, then=None):
        """Walks (or runs) to (x, y); the steps follow the ground covered. then: the heading in radians to turn to on arrival
        (0 = towards the camera side)."""
        a = self._at(f0); b = Vector((to[0], to[1], to[2] if len(to) > 2 else a.z)); d = b - a
        self._moves.append((f0, f1, a, b, run))
        if d.xy.length > .01:
            self.turn(f0, min(f1, f0 + 7), math.atan2(d.x, -d.y))
        if then is not None:
            self.turn(f1 - 4, f1 + 5, then)

    def slide(self, f0, f1, to):
        """Moves without stepping (on a scooter, carried, in a lift)."""
        self._moves.append((f0, f1, self._at(f0), Vector(to if len(to) > 2 else (*to, self._at(f0).z)), None))

    def turn(self, f0, f1, rz):
        old = self._turns[-1][2]
        while rz - old > math.pi:
            rz -= math.tau
        while rz - old < -math.pi:
            rz += math.tau
        self._turns.append((f0, max(f1, f0 + 1), rz))

    def look(self, f, turn=0, nod=0):
        """From frame f the head turns (degrees, + = the viewer's right) and nods (+ = down), on top of the act."""
        self._looks.append((f, turn, nod))

    def hop(self, f, height=.35, length=14):
        self._hops.append((f, height, length))

    def face(self, f, kind):
        assert kind in FACES, f"face must be one of {sorted(FACES)}"
        self._expr.append((f, kind))

    def talk(self, f0, f1):
        """The mouth speaks (put it on the voice line's frames)."""
        self._talk.append((f0, f1))

    def hold(self, o, side="r", at=(0, -.03, -.05), rot=(0, 0, 0)):
        """Puts an object in a hand (built at the origin)."""
        o.parent = self.J["hand_" + side]; o.location = at; o.rotation_euler = rot
        return o

    def _at(self, f):
        p = self.base
        for f0, f1, a, b, run in self._moves:
            if f >= f0:
                u = min(1.0, max(0.0, (f - f0) / max(1, f1 - f0))); u = u if run else kit.ease(u) * .5 + u * .5; p = a.lerp(b, u)
        return p.copy()

    def _pose_of(self, i, f):
        f0, f1, what, e, over = self._acts[i]
        p = {**REST, **ACTS[what]((f - f0) / 30, e, self.seed), **over}
        if not isinstance(p["seat"], tuple):
            p["seat"] = (float(p["seat"] or 0), float(p["seat"] is not None))      # (height, how much of it counts): so sitting down is smooth
        return p

    def _state(self, f):
        idle = {**REST, **ACTS["idle"](f / 30, 1, self.seed)}; cur = idle; mix = lambda a, b, u: _mix(a, b, u)
        for i, (f0, f1, *_ ) in enumerate(self._acts):               # each act eases in over 7 frames and out after its end
            if f0 <= f:
                w = kit.ease((f - f0 + 1) / 7) if f0 > 1 else 1.0
                w *= 1 - kit.ease((f - f1) / 8) if f > f1 else 1.0
                if w > 0:
                    cur = mix(cur, self._pose_of(i, f), w)
        for f0, f1, a, b, run in self._moves:
            if run is None or not f0 - 5 <= f <= f1 + 6:
                continue
            step = self.leg * (2.5 if run else 1.35); ph = ((self._at(f) - a).length / step + .25) * math.pi
            w = kit.ease((f - f0 + 5) / 7) * (1 - kit.ease((f - f1) / 6)); g = {**REST, **_gait(ph, run)}
            busy = next((x for x in self._acts if x[0] <= f <= x[1]), None)            # an act during a walk keeps the arms, the walk keeps the legs
            if busy:
                g = {**cur, **{k: g[k] for k in ("leg_l", "leg_r", "lift")}}
            cur = mix(cur, g, w)
        return cur

    # ------------------------------------------------------------ baking
    def finish(self, frames, step=2):
        """Keys everything. Call once, last."""
        J, rad = self.J, math.radians; marks = {1, frames}
        for x in self._acts + self._moves + self._turns:
            marks |= {x[0], x[1]}
        for f, _, n in self._hops:
            marks |= {f, f + 3, f + n // 2, f + n}
        for f in sorted(set(range(1, frames + 1, step)) | {m for m in marks if 1 <= m <= frames}):
            p = self._state(f); rz = self._turns[0][2]
            for f0, f1, to in self._turns[1:]:
                if f >= f0:
                    rz = rz + (to - rz) * kit.ease((f - f0) / (f1 - f0))
            nod = turn = 0.0
            for lf, a, b in self._looks:
                if f >= lf:
                    u = kit.ease((f - lf + 1) / 7); turn += (a - turn) * u; nod += (b - nod) * u
            lift, squash = p["lift"] * self.leg, 1.0
            for hf, hh, n in self._hops:
                u = (f - hf - 3) / max(1, n - 3)
                if 0 <= u <= 1:
                    lift += hh * 4 * u * (1 - u)
                squash *= 1 - .14 * math.exp(-((f - hf - 1.5) / 1.6) ** 2) - .18 * math.exp(-((f - hf - n - 1) / 2.0) ** 2)
            low = []
            for sd, sx in (("l", -1), ("r", 1)):
                fwd, out, knee = p["leg_" + sd]; a, k = rad(fwd), rad(knee)
                low.append((self.thigh * math.cos(a) + self.shin * math.cos(a - k)) * math.cos(rad(out)) + self.sole)
                self._key(J["leg_" + sd], f, (-a, -sx * rad(out), 0)); self._key(J["knee_" + sd], f, (k, 0, 0))
                self._key(J["foot_" + sd], f, (min(.9, max(-.9, a - k)) * (1.0 if lift < .02 else .4), 0, 0))
                fwd, out, elbow, roll = p["arm_" + sd]
                self._key(J["arm_" + sd], f, (-rad(fwd), -sx * rad(out), sx * rad(roll))); self._key(J["elbow_" + sd], f, (-rad(elbow), 0, 0))
            sh_, sw_ = p["seat"]; hip = sh_ + max(low) * (1 - sw_)      # the lower foot stands on the ground, whatever the pose
            lying = any(x[2] == "lie" and x[0] <= f <= x[1] for x in self._acts)
            lean, side, twist = p["spine"]; self._key(J["spine"], f, (rad(lean), rad(side), rad(twist)))
            a, b, c = p["head"]; self._key(J["head"], f, (rad(a + nod), rad(c), rad(b + turn)))
            J["hip"].location = (0, 0, hip + lift); J["hip"].keyframe_insert("location", frame=f)
            g = self.g; at = self._at(f); g.location = at + Vector((0, 0, self.b["torso"][1] * self.height * .55 if lying else 0)); g.keyframe_insert("location", frame=f)
            self._key(g, f, (-math.pi / 2 if lying else 0, 0, rz)); g.scale = (squash ** -.5, squash ** -.5, squash); g.keyframe_insert("scale", frame=f)
        self._bake_face(frames)

    @staticmethod
    def _key(o, f, rot):
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)

    def _bake_face(self, frames):
        ex = sorted(self._expr or [(1, "neutral")], key=lambda e: e[0]); eyes, mouths = [], []
        for f in range(1, frames + 1):
            kind = next((k for g, k in reversed(ex) if g <= f), ex[0][1]); e, br, mo = FACES[kind]
            blink = (f + self.seed * 23) % 104 < 4 and e in ("open", "half", "wink") and not any(g <= f < g + 8 for g, _ in ex if g > 1)
            if any(a <= f <= b for a, b in self._talk):
                n = f // 3; mo = ("small", "wide", "mid", "wide", "small", "mid", "o", "mid")[(n * 5 + n // 4 + self.seed) % 8]
            eyes.append((e, br, blink)); mouths.append(mo)
        for keys, what in ((eyes, "eyes"), (mouths, "mouth")):
            for k in dict.fromkeys(keys):
                o = self._decal(what, k); prev = None
                for f, v in enumerate(keys, 1):
                    if (v == k) != prev:
                        prev = v == k
                        for path in ("hide_render", "hide_viewport"):
                            setattr(o, path, not prev); o.keyframe_insert(path, frame=f)

    def _decal(self, what, k):
        """A drawn eye or mouth layer on a skin just in front of the face."""
        st = self.b["face"]; tag = zlib.crc32(repr((what, k, st, 3)).encode()); m = bpy.data.materials.get(f"actorface_{tag}")
        if m is None:
            path = os.path.join(tempfile.gettempdir(), f"rxt_actor_{tag}.png"); im = _draw_eyes(k[0], k[1], st, k[2]) if what == "eyes" else _draw_mouth(k, st)
            im.save(path + f".{os.getpid()}.png"); os.replace(path + f".{os.getpid()}.png", path)
            m = bpy.data.materials.new(f"actorface_{tag}"); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True); t.extension = "CLIP"
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"]); b.inputs["Roughness"].default_value = .35
        w, d, h = self.headsize; bm = bmesh.new(); src = self._head.data; n = 24; off = .0035 if what == "eyes" else .0045; grid = {}
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons([v.co for v in src.vertices], [p.vertices[:] for p in src.polygons]); uvl = bm.loops.layers.uv.new("UVMap"); s = min(w, h) * .96
        for i in range(n + 1):
            for j in range(n + 1):
                x, z = (i / n - .5) * s, (j / n - .5) * s; hit = tree.ray_cast(Vector((x, -d, z)), Vector((0, 1, 0)))
                if hit[0] is not None and hit[0].y < 0:
                    grid[i, j] = bm.verts.new((x, hit[0].y - off * self.height, z))
        for i in range(n):
            for j in range(n):
                q = [grid.get(c) for c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                if all(q):
                    fc = bm.faces.new(q)
                    for lp, (a, b_) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                        lp[uvl].uv = (a / n, b_ / n)
        o = _mesh(f"{self.name}_{what}", bm, m); o.visible_shadow = False
        return self._child(o, self.J["head"], (0, 0, h * .5))


def _mix(a, b, u):
    return {k: tuple(p + (q - p) * u for p, q in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u for k in REST}
