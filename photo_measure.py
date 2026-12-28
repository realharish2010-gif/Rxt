"""Turns one 360-degree photo of a real spot into a place a camera can move in (used by photo_places.py).

A photo knows the light and the look of every direction, but not how far away anything is. Two small networks measure
that, on the processor, in about a minute:
  - Depth Anything V2 small (Apache-2.0): which things are nearer than others, with sharp edges;
  - Metric3D ViT-small (BSD-2-Clause): how many metres that is.
They only measure. Nothing in the picture is painted, changed or made up: every pixel a Reel shows is the photo's own.

What the eye forgives and what it doesn't decided how the result is put together. Nobody can see that a wall is 20 metres
away instead of 24, but everybody sees a bent pole or a torn edge when the camera moves. So the measured distances
become the simplest world that fits them:
  - the ground is a level plane at the height the tripod stood on it;
  - it ends at upright, straight walls, where most of what rises above the horizon stands; indoors the ceiling is level, too;
  - what stands or hangs well in front of that (posts, trees, cars, lamps, furniture) is a layer of its own, which slides over it;
  - the sky moves along with whatever it touches, so there are no edges in it.

Directions: bearing 0 is the middle column of the photo and Blender's +Y, bearings grow to the right.
"""
import hashlib
import math
import os
import pathlib
import subprocess
import sys

import cv2
import numpy as np

sys.path.append(str(pathlib.Path(__file__).parent / "reel_styles" / "photorealism" / "scripts"))     # photoview.py

HUB = "https://huggingface.co/onnx-community/"
NETS = {   # file -> (address, pinned to one version; its sha256)
    "nearer.onnx": (HUB + "depth-anything-v2-small-ONNX/resolve/c3b67641fd837b2368757101311e5d21e511441e/onnx/model_fp16.onnx",
                    "3f220770bf259ef0cc1a8253f4f29419d4d15092902d78ded851669291d876e2"),
    "model_fp16.onnx_data": (HUB + "depth-anything-v2-small-ONNX/resolve/c3b67641fd837b2368757101311e5d21e511441e/onnx/model_fp16.onnx_data",
                             "4c3b600a87aa247593ceaafb11cd1f40568dc391cd1305d6ad01075079297ddd"),
    "metres.onnx": (HUB + "metric3d-vit-small/resolve/ee63b95d92d2f629b3e019e88f57eea7c1e97d4b/onnx/model.onnx",
                    "674a665052f01bb2b64687200182f3380f0a462f4b6ef2e51fefd06c84d8ee75"),
}
LUMA = np.array([.2126, .7152, .0722], np.float32)
MAP = (2048, 4096)                 # rows and columns of the map of distances (11 a degree)
SUN = 200.0                        # the photo's brightest points are held at this many times middle grey's light
MIRRORED = 8                       # degrees: what comes into sight behind things is mirrored from beside them; from further aside than that it looks wrong
UNEVEN = .8                        # columns: how much what is put behind things may jump from row to row
SHREDS = .08                       # at most that share of a picture may lie in shreds: clean places have .00 to .07 (trees), torn railings .10 to .15
RELIEF = .35                       # networks see the ends of a thing too far away, as if everything were round: that much of it is kept


# ---------------------------------------------------------------- looking into the photo

def axes(yaw, pitch):
    """A camera's right, up and back in the world."""
    a, p = math.radians(yaw), math.radians(pitch)
    fwd = np.array([math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p)])
    right = np.array([math.cos(a), -math.sin(a), 0.])
    return np.stack([right, np.cross(right, fwd), -fwd], 1)


def rays(yaw, pitch, fov, w, h):
    """The direction of every pixel of a camera (length 1 along its axis). fov: degrees across the width."""
    f = w / 2 / math.tan(math.radians(fov) / 2)
    x, y = np.meshgrid((np.arange(w) + .5 - w / 2) / f, -(np.arange(h) + .5 - h / 2) / f)
    return (np.stack([x, y, -np.ones_like(x)], -1) @ axes(yaw, pitch).T).astype(np.float32)


def at(d, w, h):
    """Where directions lie in a 360-degree picture of w x h."""
    az, el = np.arctan2(d[..., 0], d[..., 1]), np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1]))
    return ((az / (2 * np.pi) + .5) * w - .5).astype(np.float32), ((.5 - el / np.pi) * h - .5).astype(np.float32)


def look(pano, yaw, pitch, fov, w, h=None):
    """What a camera on the tripod sees."""
    u, v = at(rays(yaw, pitch, fov, w, h or w), pano.shape[1], pano.shape[0])
    return cv2.remap(pano, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def tone(x):
    """Scene light -> a plain picture 0..1, for the networks and the judge."""
    x = np.maximum(x, 0)
    x = x * (1 + x / 16) / (1 + x)
    return np.clip(np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055), 0, 1).astype(np.float32)


def elevation(rows):
    """Elevation (radians) of every row of a 360-degree picture with that many rows."""
    return np.pi / 2 - (np.arange(rows) + .5) / rows * np.pi


def row(el, rows):
    return int(round((90 - el) / 180 * rows))


# ---------------------------------------------------------------- light

def _patch(shape, az, el, deg):
    """Angle (degrees) of every pixel near a direction to it: (rows, columns, angles)."""
    h, w = shape
    r0, r1 = max(0, row(el + deg, h)), min(h, row(el - deg, h) + 1)
    wide = min(180, deg / max(.05, math.cos(math.radians(min(89, abs(el) + deg)))))
    c = np.arange(int((az - wide + 180) / 360 * w), int((az + wide + 180) / 360 * w) + 1)
    e = elevation(h)[r0:r1, None]
    a = (c + .5) / w * 2 * np.pi - np.pi - math.radians(az)
    d = np.sin(e) * math.sin(math.radians(el)) + np.cos(e) * math.cos(math.radians(el)) * np.cos(a)[None]
    return np.arange(r0, r1), c % w, np.degrees(np.arccos(np.clip(d, -1, 1)))


def sun(s):
    """(the sun of a photo or None, the photo without it). s: the photo at 4096 x 2048. The sun is a tiny, immensely bright spot:
    taken out of the picture that lights the scene and put back as a lamp, its shadows are clean."""
    h, w = s.shape[:2]
    lum = s @ LUMA
    y, x = np.unravel_index(int(np.argmax(cv2.GaussianBlur(lum, (0, 0), 1.5))), lum.shape)
    el, az = math.degrees(elevation(h)[y]), (x + .5) / w * 360 - 180
    size = (np.pi / h) * (2 * np.pi / w)
    rr, cc, ang = _patch((h, w), az, el, 8)
    near = s[np.ix_(rr, cc)]
    solid = size * np.cos(elevation(h)[rr])[:, None]
    ring = np.median(near[(ang > 4) & (ang < 7)], 0)
    inside = ang < 3
    more = np.maximum(near - ring, 0) * (solid * inside)[..., None]
    power = more.sum((0, 1))                                              # what it lights a surface facing it with
    up = np.maximum(np.sin(elevation(h)), 0) * np.cos(elevation(h))
    level = float((lum * up[:, None]).sum() * size)                       # what everything together lights level ground with
    e = float(power @ LUMA)
    if el < 1 or e * math.sin(math.radians(max(el, 8))) < .12 * level:
        return None, s
    weight = (more @ LUMA).ravel()
    order = np.argsort(ang.ravel())
    half = ang.ravel()[order][np.searchsorted(np.cumsum(weight[order]), weight.sum() / 2)]
    wide = float(np.clip(half * 2, .53, 4))                               # a sun behind haze is wider and throws softer shadows
    out = s.copy()
    fade = np.clip((3.5 - ang) / 1.0, 0, 1)[..., None]
    out[np.ix_(rr, cc)] = near * (1 - fade) + np.minimum(near, ring * 1.15) * fade
    return {"az": round(az, 2), "el": round(el, 2), "power": power, "angle": round(wide, 2)}, out


def falls_on_ground(s):
    """Light (per colour) that everything above the horizon throws on level ground."""
    h, w = s.shape[:2]
    e = elevation(h)
    return (s.sum(1) * (np.maximum(np.sin(e), 0) * np.cos(e))[:, None]).sum(0) * (np.pi / h) * (2 * np.pi / w)


# ---------------------------------------------------------------- distance

def fetch_nets(folder):
    """The two networks, in the versions that were tested (about 200 MB, downloaded once a run)."""
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, want) in NETS.items():
        f = folder / name
        if f.exists() and _sha(f) == want:
            continue
        subprocess.run(["curl", "-fsSL", "--retry", "4", "--retry-delay", "10", "-o", str(f), url], check=True, timeout=900)
        if _sha(f) != want:
            f.unlink()
            raise RuntimeError(f"{name} is not the file that was tested")
    return folder


def _sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as b:
        while c := b.read(1 << 20):
            h.update(c)
    return h.hexdigest()


class Nets:
    def __init__(self, folder):
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads = os.cpu_count() or 4
        o.log_severity_level = 3
        load = lambda n: ort.InferenceSession(str(pathlib.Path(folder) / n), o, providers=["CPUExecutionProvider"])
        self._nearer, self._metres = load("nearer.onnx"), load("metres.onnx")

    def nearer(self, im):
        """How near things are compared with each other (0 = endlessly far). im: n x n x 3, 0..1, n a multiple of 14."""
        x = ((im - [.485, .456, .406]) / [.229, .224, .225]).astype(np.float32).transpose(2, 0, 1)[None]
        return self._nearer.run(None, {self._nearer.get_inputs()[0].name: x})[0][0].astype(np.float32)

    def metres(self, im, fov):
        """Distance along the lens axis. im: 616 x 616 x 3, 0..1."""
        f = im.shape[1] / 2 / math.tan(math.radians(fov) / 2)
        return self._metres.run(None, {"pixel_values": (im * 255).astype(np.float32).transpose(2, 0, 1)[None]})[0][0] * f / 1000


def _line(q, inv, use=None):
    """a, b with a * q + b = inv for most points (outliers count little)."""
    q, inv = q[::3, ::3].ravel(), inv[::3, ::3].ravel()
    u = np.ones_like(q) if use is None else use[::3, ::3].ravel().astype(np.float32)
    w = u.copy()
    for _ in range(5):
        r = np.sqrt(w)
        a, b = np.linalg.lstsq(np.stack([q, np.ones_like(q)], 1) * r[:, None], inv * r, rcond=None)[0]
        e = np.abs(a * q + b - inv)
        w = u / (1 + (e / (np.median(e[u > 0]) * 2 + 1e-4)) ** 2)
    return a, b


def distances(s, nets, fov=80, n=1036, say=print):
    """(one over the distance for every direction, 0 = sky or endless; height of the lens above the ground). s: the photo
    without its sun, exposed so that middle grey is about 0.18, 4096 x 2048."""
    h0, w0 = MAP
    e = elevation(h0)[:, None]
    a = ((np.arange(w0) + .5) / w0 * 2 * np.pi - np.pi)[None]
    dirs = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e) * np.ones_like(a)], -1).astype(np.float32)
    num, den = np.zeros((h0, w0), np.float32), np.full((h0, w0), 1e-9, np.float32)

    def lay(yaw, pitch, inv, weight):
        c = dirs @ axes(yaw, pitch).astype(np.float32)
        f, z = n / 2 / math.tan(math.radians(fov) / 2), np.maximum(-c[..., 2], .2)
        u, v = c[..., 0] / z * f + n / 2 - .5, -c[..., 1] / z * f + n / 2 - .5
        x = cv2.remap(inv, u, v, cv2.INTER_LINEAR, borderValue=0)
        rim = np.minimum(np.minimum(u, n - 1 - u), np.minimum(v, n - 1 - v)) / (n / 2)
        g = (np.clip(rim * 2.2, 0, 1) ** 2 * (c[..., 2] < -.2) * weight).astype(np.float32)
        num[:] += g * x
        den[:] += g

    level = []
    for yaw in range(0, 360, 40):                                         # level views first: they see the ground, which gives the scale
        im = tone(look(s, yaw, -10, fov, n))
        q = nets.nearer(im)
        m = nets.metres(tone(look(s, yaw, -10, fov, 616)), fov)
        inv = 1 / np.maximum(cv2.resize(m, (n, n), interpolation=cv2.INTER_LINEAR), .3)
        k, b = _line(q, inv)
        d = rays(yaw, -10, fov, n, n)
        ln = np.linalg.norm(d, axis=-1)
        inv = np.where(q < .012 * q.max(), 0, np.maximum(k * q + b, 1 / 300)) / ln
        low = d[..., 2] / ln < -.3
        level.append((yaw, inv.astype(np.float32), float(np.median(-(d[..., 2] / ln)[low] / np.maximum(inv[low], 1e-4)))))
    heights = np.array([x[2] for x in level])
    eye = float(np.clip(np.median(heights), .9, 2.2))
    say(f"the lens stood {np.median(heights):.2f} m above the ground ({heights.min():.2f} to {heights.max():.2f})")
    for yaw, inv, hh in level:
        lay(yaw, -10, inv * (hh / eye), 1.)
    base = np.where(den > .05, num / den, -1).astype(np.float32)
    for yaw in range(20, 380, 60):                                        # higher up there is little to measure by: fitted to what is known
        q = nets.nearer(tone(look(s, yaw, 38, fov, n)))
        d = rays(yaw, 38, fov, n, n)
        ln = np.linalg.norm(d, axis=-1)
        u, v = at(d, w0, h0)
        known = cv2.remap(base, u, v, cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP)
        use = known >= 0
        k, b = _line(q, np.where(use, known * ln, 0), use)
        inv = np.maximum(k * q + b, 0) if k > 0 else np.zeros_like(q)
        air, span = use & (known == 0), q.max() - q.min()
        if air.sum() > 2000:
            inv[q <= np.percentile(q[air], 92) + .03 * span] = 0
        inv[(q <= q.min() + .04 * span) & (d[..., 2] / ln > .17)] = 0
        inv[inv < 1 / 250] = 0
        lay(yaw, 38, (inv / ln).astype(np.float32), .5)
    return _posts(np.where(den < 1e-3, 0, num / den).astype(np.float32), s, nets), eye


def _posts(inv, s, nets, fov=30, n=714, pitch=-4):
    """Along the horizon once more from close up: thin things that stand there (bollards, the feet of lamp posts) come out blurred or
    not at all in a wide look. Whatever is upright and clearly nearer than what is right beside it goes into the map. A mast against
    the sky that the wide look left where the houses are stays there: its thin arms would not come along."""
    h0, w0 = inv.shape
    new, half, tall = np.zeros_like(inv), 12, 2 * h0 // 180
    e = elevation(h0)[row(pitch + half, h0):row(pitch - half, h0), None]
    for yaw in range(0, 360, 2 * half):
        q = nets.nearer(tone(look(s, yaw, pitch, fov, n)))
        d = rays(yaw, pitch, fov, n, n)
        ln = np.linalg.norm(d, axis=-1)
        known = cv2.remap(inv, *at(d, w0, h0), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) * ln
        k, b = _line(q, known, known > 0)
        if k <= 0:
            continue
        z = (np.maximum(k * q + b, 0) / ln).astype(np.float32)
        around = cv2.morphologyEx(z, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (39, 39)))          # 1.6 degrees
        z = cv2.dilate(np.where(z > 1.18 * around + .003, z, 0), np.ones((3, 3), np.uint8))
        cols = np.arange(int((yaw - half + 180) / 360 * w0), int((yaw + half + 180) / 360 * w0))
        a = (cols + .5) / w0 * 2 * np.pi - np.pi
        c = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e) * np.ones_like(a)], -1) @ axes(yaw, pitch)
        f = n / 2 / math.tan(math.radians(fov) / 2)
        x = cv2.remap(z, (c[..., 0] / -c[..., 2] * f + n / 2 - .5).astype(np.float32), (c[..., 1] / c[..., 2] * f + n / 2 - .5).astype(np.float32), cv2.INTER_LINEAR)
        up = cv2.morphologyEx((x > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((tall, 1), np.uint8))
        here = np.ix_(np.arange(len(e)) + row(pitch + half, h0), cols % w0)
        new[here] = x * up
    ell = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    known = inv > 1.15 * _round(inv, 40, lambda y: cv2.morphologyEx(y, cv2.MORPH_OPEN, ell(19)))
    n, lab, box, _ = cv2.connectedComponentsWithStats(_twice(new > 0))
    for i in range(1, n):
        x, y, wide, high, area = box[i]
        if x >= w0:
            continue
        m = lab[y:y + high] == i
        m = m[:, :w0] | m[:, w0:]
        if y < row(3, h0) and known[y:y + high][m].mean() < .3:
            new[y:y + high][m] = 0
    return np.maximum(inv, new)


def _round(x, m, fn):
    """fn on a picture that goes all the way round, without a seam (m: how far fn reaches)."""
    return fn(np.concatenate([x[:, -m:], x, x[:, :m]], 1))[:, m:-m]


def _blur1(y, sigma):
    n = len(y)
    return cv2.GaussianBlur(np.concatenate([y] * 3)[None].astype(np.float32), (0, 0), sigma)[0][n:2 * n]


def _open(m, wide):
    """Which columns of a ring belong to a stretch of at least that many."""
    n = len(m)
    return cv2.morphologyEx(np.concatenate([m] * 3).astype(np.uint8)[None], cv2.MORPH_OPEN, np.ones((1, wide), np.uint8))[0][n:2 * n] > 0


def _twice(m):
    """Two rounds side by side, so that nothing is cut where the picture begins."""
    return np.concatenate([m.astype(np.uint8)] * 2, 1)


def _nearest(m, most=64):
    """For every direction the nearest one in m, all the way round: (how far, its column, its row)."""
    wide = np.concatenate([m[:, -most:], m, m[:, :most]], 1)
    far, lab = cv2.distanceTransformWithLabels((~wide).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    r, c = np.nonzero(wide)
    at_ = np.zeros((lab.max() + 1, 2), np.float32)
    at_[lab[r, c]] = np.stack([c - most, r], 1)
    at_ = at_[lab[:, most:-most]]
    return far[:, most:-most], at_[..., 0], at_[..., 1]


def _layer(mask, inv, hides, behind, air, soft=5, reach=40):
    """What photoview.py needs to draw things in front of the rest: near (one over their distance, continued around them so that a
    ray finds their edge), rim (1 on them, fading out right around them), aside (how far aside of it, in columns and rows, the
    photo shows something that may be behind them)."""
    h, w = mask.shape
    none = np.zeros((h, w), np.float32)
    if not mask.any():
        return {"near": none, "rim": none, "aside": np.zeros((h, w, 2), np.float32)}
    far, c, r = _nearest(mask)
    near = np.where(far < reach, inv[r.astype(int), c.astype(int) % w], 0).astype(np.float32)
    rim = np.clip((soft - far) / (soft - 2), 0, 1).astype(np.float32)
    rim = rim * rim * (3 - 2 * rim)
    free = (hides != 0) | _beside(hides, soft)
    moves_along = (near > 0) & (np.abs(near - behind) <= .0012)           # as the sky does with what stands before it
    hidden = (far < soft) & ~free & ~moves_along
    # small gaps, between a post and the lamps on it, go with it, and the outline is made plain: what is put there looks calmer
    k = (4 * h // 180 | 1, w * 13 // 3600 | 1)
    hole = _round(hidden.astype(np.float32), 60, lambda y: cv2.GaussianBlur(cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones(k, np.uint8)), (0, 0), 6)) > .5
    hole = (hole & ~free & ~moves_along) | hidden
    aside = np.zeros((h, w, 2), np.float32)
    aside[..., 0] = _across(hole, (hides != 0) | air)
    aside[..., 1] = _level(aside[..., 0], behind)
    # that is right for posts before a house; around leaves every row would look somewhere else: there to the nearest edge, whichever way
    jumps = np.minimum(np.abs(np.diff(aside[..., 0], axis=0, prepend=0)), 9) * hole
    wide_ = lambda y: _round(y.astype(np.float32), 60, lambda z: cv2.GaussianBlur(z, (0, 0), 14))
    leaves = hole & (wide_(jumps) > UNEVEN * wide_(hole))
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    in_ = lambda m, to: m[np.clip(y + to[..., 1], 0, h - 1).astype(int), (x + to[..., 0]).astype(int) % w]

    def any_way(good, bad):
        deep, c, r = _nearest(good)
        k = 1 + np.minimum(1, reach / np.maximum(deep, 1e-3))
        to = np.stack([(c - x) * k, (r - y) * k], -1).astype(np.float32) * hidden[..., None]
        return np.where(in_(bad, to)[..., None], np.stack([c - x, r - y], -1), to)              # another thing: only to its edge
    good = ~hidden & (hides == 0)
    aside = np.where(leaves[..., None], any_way(good, hidden), aside).astype(np.float32)
    # behind a bush the land goes on: no sky below the line where the sky ends to its left and right, that would be a white hole
    sky = _round(air.astype(np.uint8), 40, lambda z: cv2.dilate(z, np.ones((5, 5), np.uint8))) > 0
    hole = hidden & (y > _skyline(air, mask)[None] + 1) & in_(sky, aside)
    if hole.any():
        aside = np.where(hole[..., None], any_way(good & ~sky, hidden | sky), aside).astype(np.float32)
    aside[..., 0] += hides
    return {"near": near, "rim": rim, "aside": aside}


def _skyline(air, mask, clear=8):
    """The last row of the sky in every column. Where something stands before it: as it goes on from the one side to the other."""
    h, w = air.shape
    last = np.where(air & ~mask, np.arange(h)[:, None], -1).max(0)
    under = np.minimum(last[None] + 1 + np.arange(clear)[:, None], h - 1)
    seen = np.nonzero((last > 0) & ~mask[under, np.arange(w)].any(0))[0]
    return np.interp(np.arange(w), seen, last[seen], period=w) if len(seen) else np.full(w, h, np.float32)


def _level(across, behind, most=1.7):
    """How many rows up or down the photo shows the same height on a wall that many columns aside: so the floors of a house and its
    rows of windows go on straight, however slanted they are in the photo. The ground and the sky need none of that."""
    h, w = across.shape
    y, x = np.nonzero(across)
    e = elevation(h).ravel()
    flat = behind / np.cos(e)[:, None].astype(np.float32)                 # one over the level distance
    here, to, r = flat[y, x], (x + across[y, x]).astype(int) % w, y
    for _ in range(3):
        k = flat[r, to] / np.maximum(here, 1e-6)
        k = np.where((here > 1 / 400) & (k < most) & (k > 1 / most), k, 1)
        r = np.clip(np.rint((.5 - np.arctan(np.tan(e[y]) * k) / np.pi) * h - .5), 0, h - 1).astype(int)
    rows = np.zeros((h, w), np.float32)
    rows[y, x] = r - y
    return rows


def _across(hole, never, least=34):
    """For every point of the holes: how many columns aside the photo goes on, as if a mirror stood upright at the hole's nearer edge.
    never: what must not be taken either. least: a stretch between two holes narrower than that is no good."""
    h, w = hole.shape
    p = w // 4
    wrap = lambda y: np.concatenate([y[:, -p:], y, y[:, :p]], 1)
    good = ~wrap(hole | never)
    n = good.shape[1]
    x = np.broadcast_to(np.arange(n, dtype=np.int32), good.shape)
    last = lambda m: np.maximum.accumulate(np.where(m, x, -1), 1)
    # of every point: the last good column to the left, and how many good ones there are before that
    left, stop = last(good), last(~good)
    run_l = np.take_along_axis(left - stop, np.maximum(left, 0), 1)
    right, stop = (n - 1 - last(m[:, ::-1])[:, ::-1] for m in (good, ~good))
    run_r = np.take_along_axis(stop - right, np.minimum(right, n - 1), 1)
    a, b = x - left, right - x                                            # steps to either side
    a = np.where((left < 0) | (run_l < least), 10 ** 6, a)
    b = np.where((right >= n) | (run_r < least), 10 ** 6, b)
    use_l = a <= b
    step, run = np.where(use_l, a, b) - 1, np.maximum(np.where(use_l, run_l, run_r) - 1, 1)
    back = step % (2 * run)
    back = np.where(back > run, 2 * run - back, back)                     # there and back again within the good stretch
    to = np.where(use_l, left - back, right + back)
    move = np.where((np.minimum(a, b) < 10 ** 6) & ~good, to - x, 0)
    return (move[:, p:-p] * hole).astype(np.float32)


def _depths(own, inv, seen_from, plane):
    """One over the level distance of things, cleaned: at their rims the networks measure something between them and what is behind,
    so it is taken from further inside. A post is upright, so all of it is as far away as its foot; a lamp that hangs is far
    away as a whole."""
    h, w = own.shape
    if not own.any():
        return np.zeros((h, w), np.float32)
    ell = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    inside = _round(own.astype(np.uint8), 40, lambda y: cv2.erode(y, ell(7))) > 0
    thin = own & ~(_round(inside.astype(np.uint8), 40, lambda y: cv2.dilate(y, ell(13))) > 0)
    best = _round(np.where(own, inv, 0).astype(np.float32), 40, lambda y: cv2.dilate(y, ell(7)))
    inv = np.where(thin, best, inv)
    _, c, r = _nearest(inside | thin)
    inv = inv[r.astype(int), c.astype(int) % w] * own
    n, lab, box, _ = cv2.connectedComponentsWithStats(_twice(own))
    lab, up, done, was = lab[:, :w], np.degrees(seen_from[:, 0]), np.zeros_like(own), inv
    inv = inv.copy()
    foot = (up > -9) & (up < 5)
    for i in range(1, n):
        x, y, wide, high, area = box[i]
        hangs = up[min(y + high - 1, h - 1)] > -1.5
        if wide > (40 if hangs else 25) * w / 360 or not hangs and (high < 14 * h / 180 or up[y] < 6):
            continue
        m = lab == i
        if hangs and m.any():
            inv[m] = np.median(inv[m])
            done |= m
        elif m.any() and np.median(m[up > 0].sum(1)[m[up > 0].any(1)]) < 6 * w / 360:
            at_ = m & foot[:, None]
            if at_.sum() > 20:
                inv[m] = np.median(inv[at_])
                done |= m
    # a trunk or post that grows out of something wide (a lawn that rises, a hedge, a fence): the same, down to where it meets the ground
    for tall in (3 * h // 180, 1):
        slim = own & ~done & ~(_round(own.astype(np.uint8), 200, lambda y: cv2.morphologyEx(y, cv2.MORPH_OPEN, np.ones((tall, 6 * w // 360), np.uint8))) > 0)
        n, lab, box, _ = cv2.connectedComponentsWithStats(_twice(slim))
        for i in range(1, n):
            x, y, wide, high, area = box[i]
            end = y + high - 1
            if x >= w or wide > 12 * w / 360 or high < 10 * h / 180 or up[y] < 6 or up[end] > 6 or area / high < 3:
                continue
            m = lab[y:end + 1] == i
            m = m[:, :w] | m[:, w:]
            low = m[-(4 * h // 180):]
            far = float(np.median(inv[end + 1 - len(low):end + 1][low]))
            inv[y:end + 1][m] = far
            done[y:end + 1] |= m
            # with everything that is part of it higher up (lamps, a crown), however far away that was measured; further aside than 8 degrees less and less
            top, side = max(0, y - 40 * h // 180), 16 * w // 360
            cols = np.arange(x - side, x + wide + side) % w
            part = np.ascontiguousarray(np.log(np.maximum(was[top:end - 2 * h // 180][:, cols], 1e-6)).astype(np.float32))
            wall = np.ones((part.shape[0] + 2, part.shape[1] + 2), np.uint8)
            wall[1:-1, 1:-1] = ~own[top:end - 2 * h // 180][:, cols] | (np.abs(part - np.log(far)) > .6)
            for r, c in np.argwhere(m[:, cols][:max(0, end - 2 * h // 180 - y)])[::40]:
                if not wall[r + y - top + 1, c + 1]:
                    cv2.floodFill(part, wall, (int(c), int(r + y - top)), 0, .06, .06, 4 | cv2.FLOODFILL_MASK_ONLY | 2 << 8)
            rr, cc = np.nonzero(wall[1:-1, 1:-1] == 2)
            near = np.clip(2 - np.maximum(side - cc, cc - side - wide + 1) / (8 * w / 360), 0, 1)
            near = near * near * (3 - 2 * near)
            inv[rr + top, cols[cc]] = np.exp(part[rr, cc] * (1 - near) + np.log(far) * near)
            done[rr + top, cols[cc]] = True
            # and with small things beside it, which the networks saw elsewhere: lamps, signs
            n_, lab_, box_, _ = cv2.connectedComponentsWithStats((own[top:end][:, cols] & ~done[top:end][:, cols]).astype(np.uint8))
            for j in range(1, n_):
                left, _, wide_, high_, _ = box_[j]
                if max(wide_ * h, high_ * h) < 8 * h * h / 180 and max(side - left - wide_, left - side - wide) < 5 * w / 360:
                    rr, cc = np.nonzero(lab_ == j)
                    inv[rr + top, cols[cc]] = far
                    done[rr + top, cols[cc]] = True
            cols = np.nonzero(m[-max(1, h // 360):].any(0))[0]
            for r in range(end + 1, h):
                if plane[r, 0] >= far:
                    break
                inv[r, cols] = np.where(own[r, cols], far, inv[r, cols])
    # and a short one, a bollard, is as far away as a whole
    slim = own & ~done & ~(_round(own.astype(np.uint8), 200, lambda y: cv2.morphologyEx(y, cv2.MORPH_OPEN, np.ones((1, 2 * w // 360), np.uint8))) > 0)
    n, lab, box, _ = cv2.connectedComponentsWithStats(_twice(slim))
    for i in range(1, n):
        x, y, wide, high, area = box[i]
        if x < w and high > 1.5 * h / 180 and high > 2.5 * area / high:
            m = lab[y:y + high] == i
            m = m[:, :w] | m[:, w:]
            inv[y:y + high][m] = np.median(inv[y:y + high][m])
    k = lambda y: _round(y.astype(np.float32), 40, lambda z: cv2.GaussianBlur(z, (0, 0), 2))
    return np.where(own, k(inv) / np.maximum(k(own), 1e-3), 0).astype(np.float32)


def _relief(own, whole, base, e, wide=15, clear=5):
    """Big things below a ceiling (chandeliers, beams, ducts) become a relief of it. Nobody can tell where they end: cut out they
    would come apart, and near the lens at that. wide: at least so many degrees; clear: they end so many degrees above the horizon.
    Returns what still stands or hangs on its own, and one over the distance of what is behind that."""
    h, w = own.shape
    n, lab, box, _ = cv2.connectedComponentsWithStats(_twice(own))
    up = np.degrees(e[:, 0])
    hangs = np.zeros(n, bool)
    for i in range(1, n):
        _, y, across, high, _ = box[i]
        hangs[i] = up[y + high - 1] > clear and across * math.cos(math.radians(up[y + high // 2])) > wide * w / 360
    if not hangs.any():
        return own, base
    # smooth and only a little nearer: that is the ceiling itself, measured a bit wrong, and it is flat
    t = np.log(np.maximum(whole, 1e-5)).astype(np.float32)
    bumps = np.abs(t - _round(t, 120, lambda y: cv2.GaussianBlur(y, (0, 0), 34)))
    for i in np.flatnonzero(hangs):
        it = (lab[:, :w] == i) | (lab[:, w:] == i)
        if np.median(bumps[it]) < .03 and np.percentile((whole / base)[it], 90) < 1.5:
            hangs[i], own = False, own & ~it
    part = hangs[lab][:, :w] | hangs[lab][:, w:]
    soft = lambda x: _round(x.astype(np.float32), 80, lambda y: cv2.GaussianBlur(y, (0, 0), 16))
    shape = np.exp(soft(np.log(np.maximum(np.where(part, whole, base), 1e-5))))
    near_ = np.clip(soft(_round(part.astype(np.uint8), 80, lambda y: cv2.dilate(y, np.ones((49, 49), np.uint8)))) * 1.6 - .3, 0, 1)
    return own & ~part, (base * (1 - near_) + shape * near_).astype(np.float32)


def _upright(own, gaps, inv, plane, least=.12, half=20):
    """Railings and fences, which are things with many small gaps, stand upright and straight on the ground: all of a column is as far
    away as the line their posts stand on. What was measured there wavers between the bars and what is behind them. inv: one over the
    level distance. half: that line is found from this many degrees to the left and right."""
    h, w = own.shape
    wide = lambda y: _round(y.astype(np.float32), 60, lambda z: cv2.GaussianBlur(z, (0, 0), 24))
    lattice = (own & (wide(gaps) > least * wide(own))).astype(np.uint8)
    lattice = own & (_round(lattice, 60, lambda y: cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones((5, 10 * w // 360), np.uint8))) > 0)      # the posts, too
    ends = own & ~np.concatenate([own[1:], np.zeros((1, w), bool)])       # the lowest row of a thing
    foot, below = np.zeros((h, w), np.float32), np.zeros(w, np.float32)
    for r in range(h - 1, -1, -1):
        below = np.where(ends[r], plane[min(r + 1, h - 1)], np.where(own[r], below, 0))
        foot[r] = below
    stands = lattice & (foot > 1 / 60) & (np.abs(np.log(np.maximum(inv, 1e-6) / np.maximum(foot, 1e-6))) < .7)
    n, k = 512, half * 512 // 360                                         # in steps of 0.7 degrees
    share = lambda x: x.reshape(h, n, -1).swapaxes(0, 1).reshape(n, -1)
    column = np.array([np.median(f[on]) if on.sum() > 100 else 0 for f, on in zip(share(foot), share(stands))])
    near_, line = np.arange(-k, k + 1), np.zeros(n, np.float32)
    for c in np.flatnonzero(column):
        v = column[(c + near_) % n]
        on = (near_ > max(near_[(v == 0) & (near_ < 0)], default=-n)) & (near_ < min(near_[(v == 0) & (near_ > 0)], default=n))      # as far as this railing goes
        straight_, much = np.stack([np.sin(near_ * 2 * np.pi / n), np.cos(near_ * 2 * np.pi / n)], 1)[on], np.ones(on.sum())
        for _ in range(8):                                                # between two posts the lowest bar hangs in the air: the nearest feet count
            fit = np.linalg.lstsq(straight_ * much[:, None], v[on] * much, rcond=None)[0]
            much = np.where(v[on] > .98 * (straight_ @ fit), 1, .1)
        line[c] = fit[1]
    line = np.repeat(line, w // n)[None]
    solid = stands & ~gaps & (line > 0)
    if solid.any():                                                       # things are cut off a bit above their foot, where they stand out from the ground
        line = line * np.clip(np.median((inv / np.maximum(line, 1e-6))[solid]), 1, 1.25)
    return np.where(stands & (np.abs(np.log(np.maximum(line, 1e-6) / np.maximum(inv, 1e-6))) < .7), line, inv).astype(np.float32)


def _mean(own, x, g=8):
    """How far away each thing is as a whole: x (log of one over the distance), averaged over about 5 degrees, without mixing things
    that are nearer or further away."""
    small = np.where(own, x, -20)[g // 2::g, g // 2::g].astype(np.float32)
    on = small > -19
    less = np.where(on, _round(small, 12, lambda y: cv2.bilateralFilter(np.ascontiguousarray(y), 19, .15, 6)) - small, 0)
    big = lambda y: _round(y.astype(np.float32), 4, lambda z: cv2.resize(z, None, fx=g, fy=g, interpolation=cv2.INTER_LINEAR)[:, (g - 1) * 4:-(g - 1) * 4])
    return np.where(own, x + big(less) / np.maximum(big(on), 1e-3), x).astype(np.float32)


def _without_posts(wall, narrow=25, most=.2):
    """One over the distance of every column's wall, without what is narrow (degrees) and stands in front of it: a tree, a pillar, a
    kiosk. The corner of a house comes towards the camera, too, but not in one jump: a stretch that goes on steadily (at most that much
    nearer, as a share, per degree) from where there surely is a wall belongs to it. Behind a post the wall goes on from its one side
    to the other; where the two sides are different walls, the further one does."""
    w = len(wall)
    wide = cv2.morphologyEx(np.concatenate([wall] * 3)[None], cv2.MORPH_OPEN, np.ones((1, int(narrow * w / 360) | 1), np.uint8))[0][w:2 * w]
    sure = wall <= 1.2 * wide
    t = np.log(wall)
    calm = np.abs(np.roll(t, -3) - np.roll(t, 3)) < most * 6 * 360 / w
    for way in (1, -1):
        go = np.concatenate([sure, sure])[::way]
        on = np.concatenate([calm, calm])[::way]
        start = np.maximum.accumulate(np.where(go, np.arange(2 * w), -1))
        off = np.maximum.accumulate(np.where(on | go, -1, np.arange(2 * w)))
        reach = ((start >= 0) & (off < start))[::way]
        sure = sure | (reach[w:] if way > 0 else reach[:w])
    out, at_ = np.where(sure, wall, wide), np.nonzero(sure)[0]
    for i, j in zip(at_, np.append(at_[1:], at_[:1] + w)):
        if j - i > 1:
            side = [float(np.median(wall[c % w][sure[c % w]])) for c in (np.arange(i - 9, i + 1), np.arange(j, j + 10))]
            if max(side) < 1.6 * min(side):
                out[np.arange(i + 1, j) % w] = np.interp(np.arange(i + 1, j), [i, j], side)
    return out


def _faces(own, inv, e, dirs, g=8, close=.035, tries=120):
    """Things with flat sides get truly flat ones: networks round the corners of a house, and it would bulge when the camera moves.
    One over the distance of a flat side is a plain sum over the direction, p x + q y + r z, so the largest patches that fit one are
    taken out one after the other. Everything else (bushes, people-sized things) keeps what was measured. inv: one over the level distance."""
    h, w = own.shape
    q = np.where(own, inv * np.cos(e), 0).astype(np.float32)
    d, v, left = dirs[g // 2::g, g // 2::g], q[g // 2::g, g // 2::g], own[g // 2::g, g // 2::g].copy()
    solid = np.cos(e[g // 2::g]) * (180 / h * g) ** 2                     # square degrees of a cell
    fit = lambda m: np.linalg.lstsq(d[m] / v[m][:, None], np.ones(int(m.sum())), rcond=None)[0].astype(np.float32)      # errors count by their share

    def patch(p, at_):
        """What lies on the plane p, all in one piece with the cell at_."""
        n, lab = cv2.connectedComponents(_twice((np.abs(d @ p - v) < close * v) & left), connectivity=4)
        k = lab[at_]
        return (lab[:, :w // g] == k) | (lab[:, w // g:] == k) if k else np.zeros_like(left)
    rng, parts = np.random.default_rng(1), []
    while len(parts) < 24:
        r, c = np.nonzero(left)
        if len(r) < 40:
            break
        best = (0, None, None)
        for t in rng.integers(0, len(r), tries):
            m = np.zeros_like(left)
            m[max(0, r[t] - 3):r[t] + 4, np.arange(c[t] - 3, c[t] + 4) % (w // g)] = True
            m &= left
            if m.sum() < 25:
                continue
            on = patch(fit(m), (r[t], c[t]))
            size = float((on * solid).sum())
            if size > best[0]:
                best = (size, on, (r[t], c[t]))
        if best[0] < 20:                                                  # square degrees
            break
        on = best[1]
        for _ in range(3):
            more = patch(fit(on), best[2])
            if more.sum() < on.sum():
                break
            on = more
        parts.append((fit(on), on))
        left &= ~on
    if not parts:
        return inv
    miss, which = np.full((h, w), close * 1.6, np.float32), np.zeros((h, w), np.uint8)
    for n, (p, on) in enumerate(parts, 1):
        there = cv2.resize(_round(on.astype(np.uint8), 4, lambda y: cv2.dilate(y, np.ones((3, 3), np.uint8))), (w, h), interpolation=cv2.INTER_NEAREST) > 0
        off = np.where(there & own, np.abs(dirs @ p / np.maximum(q, 1e-6) - 1), 9)
        which, miss = np.where(off < miss, n, which).astype(np.uint8), np.minimum(off, miss)
    which = np.where(own, _round(which, 40, lambda y: cv2.medianBlur(y, 9)), 0)
    soft = lambda x: _round(x.astype(np.float32), 40, lambda y: cv2.GaussianBlur(y, (0, 0), 4))
    much = soft(own & (which == 0))
    out = much * q
    for n, (p, on) in enumerate(parts, 1):
        k = soft(which == n)
        out += k * (dirs @ p)
        much += k
    return np.where(own, out / np.maximum(much, 1e-6) / np.cos(e), 0).astype(np.float32)


def _beside(hides, soft):
    """Right beside the strip of a wall that was put in front: there the wall goes on, nothing is hidden."""
    on = (hides != 0).astype(np.uint8)
    return (_round(on, 40, lambda y: cv2.dilate(y, np.ones((2 * soft + 1, 2 * soft + 1), np.uint8))) > 0) & (on == 0)


def _film(x, free, turns=60):
    """x with everything in `free` replaced by the smoothest surface that joins the rest, as a film of soap would."""
    h, w = x.shape
    if h > 48:                                                            # a rough answer first, at half the size
        have = (~free).astype(np.float32)
        half = lambda y: cv2.resize(y, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        much = half(have)
        x = np.where(free, cv2.resize(_film(half(x * have) / np.maximum(much, 1e-6), much < .02, turns), (w, h), interpolation=cv2.INTER_LINEAR), x)
    elif free.all():
        return x
    else:
        x = np.where(free, x[~free].mean(), x)
    k = np.float32([[0, .25, 0], [.25, 0, .25], [0, .25, 0]])
    x, mask = x.astype(np.float32), free.astype(np.uint8)
    for _ in range(turns if h > 48 else 400):
        y = cv2.filter2D(np.concatenate([x[:, -1:], x, x[:, :1]], 1), -1, k, borderType=cv2.BORDER_REPLICATE)[:, 1:-1]
        cv2.copyTo(y, mask, x)
    return x


def straight(w, foot, n=512, each=.05, least=4, most=24):
    """Walls are straight: `w` (one over the measured level distance of the wall in every column) becomes a few flat walls, seen from
    above a few straight lines. One over the distance of a straight wall is p sin(bearing) + q cos(bearing), so every stretch of
    columns can be fitted at once, and the best way to cut the circle into stretches is found exactly (each: what one more wall
    costs). How far a wall is then follows from where it meets the ground (foot: one over the distance at which the ground ends in
    every column; things in front of a wall only make that shorter). Among trees there are no walls: a few that stand about where the
    trees do are better than one for each tree (most). Returns the walls' w and how many there are."""
    w0, k = len(w), len(w) // n
    small = np.median(w.reshape(n, k), 1).astype(np.float64)
    first = int(np.argmax(np.abs(np.log(small / np.roll(small, 1)))))     # begin where one wall surely ends
    a = np.roll((np.arange(n) + .5) / n * 2 * np.pi - np.pi, -first)
    small = np.roll(small, -first)
    si, co = np.sin(a), np.cos(a)
    i, j = np.meshgrid(np.arange(n), np.arange(1, n + 1), indexing="ij")
    calm = np.ones(n)
    for _ in range(3):
        g = calm / small ** 2
        c = [np.concatenate([[0], np.cumsum(g * v)]) for v in (si * si, co * co, si * co, small * si, small * co, small * small)]
        ss, cc, sc, ws, wc, ww = (v[j] - v[i] for v in c)
        det = np.maximum(ss * cc - sc * sc, 1e-12 * (ss * cc + 1e-30))
        p, q = (ws * cc - wc * sc) / det, (wc * ss - ws * sc) / det
        cost = np.maximum(ww - p * ws - q * wc, 0) + each
        low = np.minimum(p * si[i] + q * co[i], p * si[j - 1] + q * co[j - 1])            # in front of the lens all along
        cost[(j - i < least) | (j - i > n * 5 // 12) | (low <= 1 / 900)] = 1e9
        best, cut = np.concatenate([[0.], np.full(n, 1e18)]), np.zeros(n + 1, int)
        for e in range(1, n + 1):
            t = best[:e] + cost[:e, e - 1]
            cut[e] = int(np.argmin(t))
            best[e] = t[cut[e]]
        parts, e = [], n
        while e > 0:
            parts.insert(0, [cut[e], e, p[cut[e], e - 1], q[cut[e], e - 1]])
            e = cut[e]
        fit = np.concatenate([u * si[b:e] + v * co[b:e] for b, e, u, v in parts])
        calm = 1 / (1 + ((fit / small - 1) / .06) ** 2)                   # what stands out of a wall doesn't bend it
    if len(parts) > most:
        return straight(w, foot, n, each * 2, least, most)
    # how far: neighbouring walls share the error of the measured metres, so they are moved together
    says = np.log(fit / np.roll(np.median(foot.reshape(n, k), 1), -first))                 # the ground ends this much further away
    known = np.abs(says) < .5
    move = np.array([np.percentile(says[b:e][known[b:e]], 70) if known[b:e].sum() > 2 else 0. for b, e, *_ in parts])
    sure = np.array([known[b:e].sum() for b, e, *_ in parts], float)
    mid = np.array([np.arctan2(si[b:e].mean(), co[b:e].mean()) for b, e, *_ in parts])
    near = np.exp(-(np.angle(np.exp(1j * (mid[:, None] - mid[None]))) / .5) ** 2 / 2) * sure[None] + 1e-6
    move = (near * move[None]).sum(1) / near.sum(1)
    for part, m in zip(parts, move):
        part[2], part[3] = part[2] * np.exp(-m), part[3] * np.exp(-m)
    # two walls meet in a corner if they cross near by; else one ends in front of the other, where the photo says so
    fine = (np.arange(w0) + .5) / w0 * 2 * np.pi - np.pi
    line = lambda part, c: np.maximum(part[2] * np.sin(fine[c]) + part[3] * np.cos(fine[c]), 1 / 900)
    ends = []
    for m, (b, e, *_), after in zip(move, parts, parts[1:] + parts[:1]):
        c = (first + e) * k
        side = [np.log(np.median(w[np.arange(c + x, c + x + 2 * k) % w0])) for x in (-3 * k, k)]
        reach = (3 if abs(side[0] - side[1]) > .15 else 10) * k           # a corner in the photo: the walls are off a little, not apart
        near = np.arange(c - reach, c + reach) % w0
        gap = np.sign(line(parts[len(ends)], near) - line(after, near))
        turn = np.nonzero(gap[1:] != gap[:-1])[0]
        if len(turn):
            ends.append(c - reach + 1 + int(turn[np.argmin(np.abs(turn - reach))]))
            continue
        near = np.arange(c - 12, c + 12) % w0
        seen = np.log(w[near]) - m
        miss = [np.abs(seen - np.log(line(q_, near))) for q_ in (parts[len(ends)], after)]
        ends.append(c - 12 + int(np.argmin([miss[0][:x].sum() + miss[1][x:].sum() for x in range(1, 24)])) + 1)
    out = np.empty(w0)
    for m, part in enumerate(parts):
        c = np.arange(ends[m - 1] - (0 if m else w0), ends[m]) % w0
        out[c] = line(part, c)
    jumps = []                                                            # where a wall ends in front of another: (column, the nearer, the further one, side)
    for m, part in enumerate(parts):
        c, after = ends[m] % w0, parts[(m + 1) % len(parts)]
        here, there = line(part, np.array([(c - 1) % w0]))[0], line(after, np.array([c]))[0]
        if abs(here - there) > .008 and max(here, there) > 1.08 * min(here, there):
            jumps.append((c, part[2:], after[2:], 1) if here > there else (c, after[2:], part[2:], -1))
    return out.astype(np.float32), len(parts), jumps


class NoGround(Exception):
    """The photo shows no ground to stand on."""


def world(inv, eye, say=print):
    """The simple world that fits the measured distances. Returns a dict: inv (one over the distance of ground, walls and sky, every
    direction), near, rim, aside (what stands in front of them, see _layer; least: nothing there is further away than one over
    this), level (where a character could stand), ends (how far the ground reaches, metres, per column), wall (one over the level
    distance of each column's wall), rough (how uneven the ground is, per column)."""
    h0, w0 = inv.shape
    e = elevation(h0)[:, None]
    ell = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    a = ((np.arange(w0) + .5) / w0 * 2 * np.pi - np.pi)[None]
    dirs = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e) * np.ones_like(a)], -1).astype(np.float32)
    # The networks see far things too near, more so among trees than on a square. The ground tells how much: where a level plane
    # lies is known in every row. Ground is what gets further away from row to row, as a floor does and a wall does not.
    ih, plane = inv / np.cos(e), np.maximum(-np.tan(e), 0) / eye * np.ones((1, w0), np.float32)      # one over level distances
    calm = cv2.GaussianBlur(np.log(np.maximum(ih, 1e-5)), (0, 0), sigmaX=8, sigmaY=6)
    step = 8
    lies = np.zeros((h0, w0), np.float32)
    lies[step:-step] = calm[2 * step:] - calm[:-2 * step]
    known = np.log(np.maximum(plane[:, :1], 1e-5))
    lies[step:-step] /= np.maximum(known[2 * step:] - known[:-2 * step], 1e-3)       # 1 on a floor, 0 on a wall
    gone, there, feet = np.zeros(w0, int), np.ones(w0, bool), np.zeros(w0, int)
    for r in range(row(-47, h0), row(-2, h0), -1):                        # from the feet of the tripod outwards, until something stands there
        gone = np.where(lies[r] > .3, 0, gone + 1)
        feet[there & (gone >= 12)] = r + 12 - step
        there &= gone < 12
        lies[r] = there & (gone == 0)
    lies = lies > 0
    seen, true = [], []
    for d in range(46, 2, -1):                                            # degrees below the horizon, near ground first
        r = row(-d, h0)
        v = np.log(np.maximum(ih[r], 1e-5))[lies[r]]
        if len(v) > .06 * w0:
            seen.append(float(np.percentile(v, 35)))
            true.append(float(known[r, 0]))
        elif len(seen) > 6:
            break                                                         # further away no ground is in sight
    if len(seen) < 8:
        raise NoGround("no ground around the tripod")
    seen, true = np.array(seen, np.float32), np.array(true)
    seen = np.minimum.accumulate(cv2.GaussianBlur(seen[None], (0, 0), 1.5, borderType=cv2.BORDER_REPLICATE)[0] - 1e-4 * np.arange(len(seen)))
    more = float(np.clip(np.polyfit(seen[-14:], true[-14:], 1)[0], 1, 2.4))
    truly = lambda x: np.where(x < seen[-1], true[-1] + more * (x - seen[-1]), np.where(x > seen[0], true[0] + x - seen[0], np.interp(x, seen[::-1], true[::-1])))
    told = np.log(np.maximum(ih, 1e-5)).astype(np.float32)
    ih = np.where(inv > 0, np.exp(truly(told)), 0).astype(np.float32)
    inv = (ih * np.cos(e)).astype(np.float32)
    say(f"what is measured {math.exp(-seen[-1]):.0f} m away is {math.exp(-true[-1]):.0f} m away")
    # the ground: everything below the horizon up to the first thing that stands higher on it than a hand
    off = np.log(np.maximum(ih, 1e-6) / np.maximum(plane, 1e-6))
    calm = cv2.GaussianBlur(ih, (0, 0), 2)
    high = eye * (1 - plane / np.maximum(calm, 1e-6))
    things = (high > .16) & (e < np.radians(-.6)) & (e > np.radians(-48))
    things = _round(things.astype(np.uint8), 40, lambda y: cv2.morphologyEx(y, cv2.MORPH_OPEN, ell(13)))
    n, lab = cv2.connectedComponents(things)
    tall = np.zeros(n, np.float32)
    np.maximum.at(tall, lab[h0 // 2:].ravel(), high[h0 // 2:].ravel())
    tall[0] = 0
    low, things = things > 0, tall[lab] > .4                              # a leaf, a kerb or a low plant lies on the ground
    rows = np.arange(h0)[:, None] * np.ones((1, w0), int)
    # what lies equally far away over a wide stretch is a bend in the measured floor: a kerb and a step are straight, a carpet ends
    n, lab, box, _ = cv2.connectedComponentsWithStats((low & ~things).astype(np.uint8))
    for k in np.flatnonzero(box[1:, cv2.CC_STAT_WIDTH] > w0 / 6) + 1:
        strip = lab == k
        many = strip.sum(0)
        middle = (rows * strip).sum(0)[many > 0] / many[many > 0]
        if np.ptp(np.percentile(middle, (10, 90))) < 3 * h0 / 180:
            low[strip] = False
    low |= (high < -.3) & (e < np.radians(-12)) & (e > np.radians(-48))   # steps down, a ditch
    stop = np.maximum(np.where(things, rows, 0).max(0) + 1, row(-.6, h0))
    below = lambda r: np.tan(np.radians(np.maximum((r - h0 / 2) * 180 / h0, .2)))
    foot = below(stop) / (eye - .16)                                      # one over the distance of what stands there
    # a thing begins where the picture stops getting further away from row to row, also if its distance was measured a bit wrong
    stop = np.where((feet > stop) & (feet - stop < 5 * h0 / 180) & things[np.maximum(stop - 3, 0), np.arange(w0)], feet, stop)
    stop = np.median(np.lib.stride_tricks.sliding_window_view(np.concatenate([stop[-7:], stop, stop[:7]]), 15), 1).astype(int)
    ground = rows >= stop[None]
    ends = eye / below(stop)
    # the wall of each direction: where most of what rises above the horizon there stands
    air = (inv < 1 / 300) & (e > np.radians(1))
    air = cv2.morphologyEx(air.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
    thin = _round(ih, 40, lambda y: cv2.morphologyEx(y, cv2.MORPH_OPEN, ell(17)))      # poles, wires and twigs go with what is behind them
    air |= (thin < 1 / 300) & (e > np.radians(1))
    n, lab = cv2.connectedComponents(np.concatenate([(~air).astype(np.uint8)] * 2, 1), connectivity=4)
    stands = np.zeros(n, bool)
    stands[np.unique(lab[row(1, h0) + 2])] = True                         # an island in the sky is a cloud, or belongs to it
    stands = stands[lab]
    air |= ~(stands[:, :w0] | stands[:, w0:])
    whole = ih
    ih = np.where(ground, ih, _round(thin.astype(np.float32), 40, lambda y: cv2.medianBlur(y, 5))).astype(np.float32)
    use = ~air & (e < np.radians(28)) & (e > np.radians(.3))
    srt, many = np.sort(np.where(use, ih, np.inf)[:h0 // 2], 0), use.sum(0)
    wall = srt[np.minimum(many // 2, h0 // 2 - 1), np.arange(w0)]
    wall = np.where((many > 8) & np.isfinite(wall), np.maximum(wall, 1 / 300), 1 / 300).astype(np.float32)
    # above a low wall something further away may show: that is the wall then, and the low one stands before it
    beyond = ~air & (e < np.radians(45)) & (e > np.radians(.3)) & (ih < wall[None] / 2)
    srt, many = np.sort(np.where(beyond, ih, np.inf)[:h0 // 2], 0), beyond.sum(0)
    # (in a stretch of 8 degrees at least: where two walls and the ceiling of a room meet, the networks often see a narrow deep hole)
    many = np.where(_open(many > 5 * h0 // 180, 8 * w0 // 360 | 1), many, 0)
    wall = np.where(many > 0, np.maximum(srt[np.minimum(many // 2, h0 // 2 - 1), np.arange(w0)], 1 / 300), wall).astype(np.float32)
    wall = _without_posts(wall)
    straight_, walls, jumps = straight(wall, foot)
    off_ = _blur1(np.log(straight_ / wall).clip(-.5, .5), 60)            # what is about as far away as the wall is put right with it
    right_ = lambda y, wall=wall: (y * np.exp(off_[None] * np.clip(1 - np.log(np.maximum(y, 1e-6) / wall[None]) / math.log(2), 0, 1))).astype(np.float32)
    wall, ih, whole = straight_, right_(ih), right_(whole)
    # indoors the ceiling is level, too
    high = np.where(air | (e < np.radians(50)) | (e > np.radians(76)), np.nan, np.tan(e) / np.maximum(ih, 1e-6))[row(75, h0):row(50, h0):4, ::8]
    roof = float(np.nanmedian(high)) if np.isfinite(high).mean() > .85 else 0.
    if roof:
        lo, hi = np.nanpercentile(high, [20, 80])
        roof = roof if hi / lo < 1.5 else 0.
    if roof:
        air &= e < np.radians(50)                                         # right above the lens nothing was measured: no hole, the ceiling goes on
    base = np.maximum(plane, wall[None])
    if roof:
        base = np.maximum(base, np.maximum(np.tan(e), 0) / roof)
    base = base.astype(np.float32)
    ground &= plane >= wall[None]
    # What stands or hangs well in front of all that gets a layer of its own: posts, trees, cars, lamps, furniture. When the camera
    # moves they slide over what is behind them. What comes into sight there no photo shows: it is mirrored from right beside them.
    more = (whole - base) * np.cos(e)                                     # how much faster it slides past (radians for every metre)
    sky = (inv < 1 / 300) & (e > np.radians(1))
    over = np.where(sky | (e < np.radians(-48)), 0, whole / base)
    seed = cv2.morphologyEx(((over > 1.3) & (more > .025)).astype(np.uint8), cv2.MORPH_OPEN, ell(7))
    post = (over > 1.3) & (more > .012) & (e > np.radians(-20)) & (e < np.radians(12))      # thin ones, where they are tall
    seed |= cv2.morphologyEx(post.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2 * h0 // 180, 3), np.uint8))
    n, lab = cv2.connectedComponents(_twice((over > np.where(e < np.radians(-2), 1.22, 1.12)) & (more > .012)))
    hit = np.zeros(n, bool)
    hit[np.unique(lab[_twice(seed) > 0])] = True
    hit[0] = False
    hit = hit[lab]
    own = _round((hit[:, :w0] | hit[:, w0:]).astype(np.float32), 40, lambda y: cv2.GaussianBlur(cv2.morphologyEx(y, cv2.MORPH_CLOSE, ell(5)), (0, 0), 2)) > .45
    # a railing, a fence: what shows between its bars goes along with them, else both tear into shreds when the camera moves
    bars = own
    own = _round(own.astype(np.uint8), 40, lambda y: cv2.morphologyEx(y, cv2.MORPH_CLOSE, ell(4 * h0 // 180 | 1))) > 0
    if own.any():
        _, c, r = _nearest(bars)
        told = np.where(own & ~bars, told[r.astype(int), c.astype(int) % w0], told)
    if roof:
        own, base = _relief(own, whole, base, e)
    mean = _mean(own, told)
    front = right_(np.where(own, np.exp(truly(mean) + RELIEF * (told - mean)), 0))
    front = _upright(own, own & ~bars, front, plane)
    front = _faces(own, _depths(own, front, e, plane), e, dirs)
    # what hardly stands out stays where it was; between that and a thing on its own (a lawn that rises) there is no step
    soft = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((x - lo) / (hi - lo), 0, 1))
    more = np.where(own, (front - base) * np.cos(e), 0).astype(np.float32)
    counts = lambda m: soft(m, .012, .028)
    own &= more * counts(more) > .003
    around = _round(np.where(own, more, 0).astype(np.float32), 40, lambda y: cv2.dilate(y, ell(25)))
    front = np.where(own, base + (front - base) * counts(around), 0).astype(np.float32)
    down, run = np.zeros(w0, np.float32), np.zeros(w0, int)
    for r in range(row(12, h0), row(-48, h0)):                            # each reaches down to its foot
        there = front[r] > 0
        run = np.where(there, 0, run + 1)
        down = np.where(there, front[r], np.where((down > plane[r]) & (run < 6 * h0 / 180), down, 0))
        front[r] = down
    # the end of a wall in front of one further away is such an edge, too: the last degrees of the nearer wall go in front,
    # and the other one is continued behind them
    hides = np.zeros((h0, w0), np.float32)                                # how far aside the photo shows what may lie behind (columns)
    strip = int(7 * w0 / 360)
    for c, near_, far_, side in jumps:                                    # side: +1 if the nearer wall is left of column c
        k = np.arange(strip)
        at_ = (c - 1 - k if side > 0 else c + k) % w0
        a_ = (at_ + .5) / w0 * 2 * np.pi - np.pi
        line = far_[0] * np.sin(a_) + far_[1] * np.cos(a_)
        nearer = wall[at_].copy()
        if not (line > 1 / 900).all() or not (line < nearer - .004).all():
            continue
        behind = np.maximum(plane[:, at_], line[None])
        if roof:
            behind = np.maximum(behind, np.maximum(np.tan(e), 0) / roof)
        covers = ~air[:, at_] & (base[:, at_] > behind + .003)
        front[:, at_] = np.where(covers, np.maximum(front[:, at_], base[:, at_]), front[:, at_])
        hides[:, at_] = np.where(covers, side * (2. * k + 1), hides[:, at_])
        base[:, at_] = behind.astype(np.float32)
        ground[:, at_] = (rows >= stop[None])[:, at_] & (plane[:, at_] >= line[None])
    mask = front > 0
    deep, c, r = _nearest(~mask)
    airy = _round(air.astype(np.uint8), 40, lambda y: cv2.morphologyEx(y, cv2.MORPH_CLOSE, ell(31))) > 0
    skyward = mask & airy[r.astype(int), c.astype(int) % w0]              # what lies behind a thing here is sky
    least = float(front[mask].min() * .4) if mask.any() else .01          # nothing in front is further away than one over this
    # the sky goes along with whatever it touches, a roof or a tree top: no edge, no seam in the clouds
    held = skyward & (deep < 9)
    ih = np.where(ground, plane, np.where(held, front, base)).astype(np.float32)
    free = (air | (mask & (e > 0) & (not roof))) & ~ground & ~held
    ih = np.exp(_film(np.log(np.maximum(ih, 1 / 3000)), free))
    ih = np.where(ground, plane, _round(ih, 40, lambda z: cv2.GaussianBlur(z, (0, 0), 1.2)))
    ih = np.where(e < 0, np.maximum(ih, plane), ih)                       # nothing is below the ground
    far = (np.maximum(ih, 1 / 3000) * np.cos(e)).astype(np.float32)
    layer = _layer(mask, front * np.cos(e), hides, far, airy)
    ground &= ~(cv2.dilate(mask.astype(np.uint8), ell(7)) > 0)
    lumps = np.where(ground, np.clip(off, -.5, .5), 0).astype(np.float32)   # how uneven the ground is where characters stand, 1.5 to 6 m away
    lumps -= _round(lumps, 200, lambda y: cv2.GaussianBlur(y, (0, 0), 40))
    close = ground & (e < np.radians(-14)) & (e > np.radians(-45))
    rough = np.sqrt((lumps ** 2 * close).sum(0) / np.maximum(close.sum(0), 1))
    say(f"{walls} walls{f', a ceiling {roof + eye:.1f} m high' if roof else ''}; the ground reaches {np.percentile(ends, 10):.0f} to {np.percentile(ends, 90):.0f} m; "
        f"{float(mask[row(28, h0):row(-12, h0)].mean()) * 100:.0f}% of the view stands in front of the walls")
    return {"inv": far, "level": ground & ~low, "ends": ends, "wall": wall, "rough": rough, **layer, "least": least}


# ---------------------------------------------------------------- where to film

def _filmed(x, y, z, az, turn, lens, H):
    """A camera x metres to the right of the tripod, y along bearing az and z above the ground, that looks along az + turn, framed like
    a Reel (the horizon below the middle, lots of ceiling or sky above the character): (its matrix, focal length in pixels, how far
    the picture is shifted up, its width, the ray through every pixel, how much each looks up)."""
    W, f, a, look = H * 9 // 16, lens / 36 * H, math.radians(az), math.radians(az + turn)
    right, ahead, up = np.array([math.cos(look), -math.sin(look), 0.]), np.array([math.sin(look), math.cos(look), 0.]), np.array([0., 0., 1.])
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = right, up, -ahead, (x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a), z)
    s = .15 * H
    u, v = np.meshgrid((np.arange(W) + .5 - W / 2) / f, (H / 2 + s - np.arange(H) - .5) / f)
    return M, f, s, W, u[..., None] * right + v[..., None] * up + ahead, v


def pulled(shape, eye, x, y, z, az, turn=0.0, lens=22.0, H=128):
    """The share of a frame that is pulled into streaks because the camera sees what the tripod only saw edge-on or not at all."""
    import photoview
    M, f, s, W, rays_, v = _filmed(x, y, z, az, turn, lens, H)

    def least(d):
        """How far the direction moves from one point to the next, at least."""
        d = d / np.linalg.norm(d, axis=-1, keepdims=True)
        i, j = d[1:, 1:] - d[1:, :-1], d[1:, 1:] - d[:-1, 1:]
        ii, jj, ij = (i * i).sum(-1), (j * j).sum(-1), (i * j).sum(-1)
        return np.sqrt(np.maximum((ii + jj - np.sqrt((ii - jj) ** 2 + 4 * ij ** 2)) / 2, 1e-16))
    even = least(rays_)

    def torn(deep):
        deep = deep.astype(np.float64)[..., None]
        on_ground = (z + deep[1:, 1:, 0] * v[1:, 1:]) < .04               # only made bigger there, and out of focus that near
        return even / least(M[:3, 3] - (0, 0, eye) + deep * rays_) > np.where(on_ground, 12, 4)
    deep = photoview.reach(M, f, s, H, W, eye, shape["inv"])
    bad = torn(deep)
    if shape["near"].any():
        d = M[:3, 3] - (0, 0, eye) + deep[..., None] * rays_
        c, r = at(d, MAP[1], MAP[0])                                      # more than a narrow strip that is only mirrored looks wrong, too
        bad |= (np.abs(cv2.remap(shape["aside"], c, r, cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP)).max(-1) > MIRRORED * MAP[1] / 360)[1:, 1:]
        zt, cover = photoview.things(M, f, s, H, W, eye, shape["near"], shape["rim"][..., None], shape["least"])
        on = cover > .5
        whole = on[1:, 1:] & on[1:, :-1] & on[:-1, 1:]
        bad = np.where(on[1:, 1:], whole & torn(np.maximum(zt, .1)), bad)
    return float((cv2.blur(bad.astype(np.float32), (5, 5)) > .6).mean())  # single leaves and twigs don't matter


def shredded(shape, eye, x, y, z, az, turn=0.0, lens=22.0, H=192):
    """The share of a frame that lies in shreds: where from one point to the next the photo is taken now from here and now from there.
    (Railings, gratings and twigs whose distance was measured half right. The judge does not always see it.)"""
    import photoview
    M, f, s, W, rays_, _ = _filmed(x, y, z, az, turn, lens, H)
    deep = photoview.reach(M, f, s, H, W, eye, shape["inv"]).astype(np.float64)
    if shape["near"].any():
        zt, cover = photoview.things(M, f, s, H, W, eye, shape["near"], shape["rim"][..., None], shape["least"])
        deep = np.where(cover > .5, np.maximum(zt, .1), deep)
    d = M[:3, 3] - (0, 0, eye) + deep[..., None] * rays_
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    bend = np.zeros((H, W))
    bend[:, 1:-1] = np.linalg.norm(d[:, 2:] - 2 * d[:, 1:-1] + d[:, :-2], axis=-1)
    bend[1:-1] = np.maximum(bend[1:-1], np.linalg.norm(d[2:] - 2 * d[1:-1] + d[:-2], axis=-1))
    return float((cv2.blur((bend * f > .4).astype(np.float32), (13, 13)) > .35).mean())         # an outline is one line, shreds are many


def standing_room(shape, eye, az, away, tight=False):
    """Where the camera may be for a spot: [[left, back, low], [right, front, high]] in metres from the tripod, seen the way it looks.
    None if there is hardly any room. tight: a room full of furniture, where the camera stays near the tripod (what a step aside
    would show there, no photo knows)."""
    turn, least, most, asides = (10, .3, .01, (.35, .22, .12)) if tight else (14, .7, .006, (.75, .55, .35, .2))
    near_, far_ = min(away - 1.2, .5), away - 1.2                         # how far forward
    ways = [(z, y) for z in ((.8, 1.5), (.8, 1.2), (eye - .2, eye + .1)) for y in ((.7, near_), (.45, near_), (.25, near_), (.25, .25))] if tight else \
        [(z, (back, far_)) for z in ((.6, 2.0), (.6, 1.4)) for back in (1.9, 1.5, 1.1, .7)]                       # under beams it has to stay low
    clean = lambda *v, k=1: pulled(shape, eye, *v[:3], az, v[3]) <= k * most and shredded(shape, eye, *v[:3], az, v[3]) <= k * SHREDS
    (low, high), (back, front) = ways[-1]                                 # where even the smallest room looks bad there is no need to try them all
    if not all(clean(s * asides[-1], y, z, 0, k=2) for s in (-1, 1) for y, z in ((-back, low), (-back, high), (front, min(high, 1.2)))):
        return None
    for (low, high), (back, front) in ways:
        side = {}
        for s in (-1, 1):
            for x in asides:
                if all(clean(s * x, y, z, t) for y, z in ((-back, low), (-back, high), (front, min(high, 1.2))) for t in (-turn, turn)):
                    side[s] = x
                    break
            else:
                break
        if len(side) == 2 and side[-1] + side[1] >= least:
            if tight:
                return [[-side[-1], -back, round(low - .1, 2)], [side[1], round(front, 2), round(high + .1, 2)]]
            return [[-side[-1], -back, .3], [side[1], round(front + .3, 2), round(high + .1, 2)]]
    return None


def views(shape, s, block, most=8, apart=30):
    """The directions worth filming in, best first: [{"az", "away" (metres to the mark), "room", "cam", "why" (its numbers)}].
    Free, even ground for a character, the same light as where the photo was taken, something to see, room for the camera."""
    h, w = s.shape[:2]
    h0, w0 = shape["inv"].shape
    lum, eye = s @ LUMA, block["eye"]
    fine = np.log(np.maximum(cv2.resize(lum, (2048, 1024), interpolation=cv2.INTER_AREA), 1e-4))
    busy = np.hypot(cv2.Sobel(fine, cv2.CV_32F, 1, 0), cv2.Sobel(fine, cv2.CV_32F, 0, 1))
    air = shape["inv"] < 1 / 2500
    cols = lambda az, half, n: np.arange(int((az - half + 180) / 360 * n), int((az + half + 180) / 360 * n) + 1) % n

    def ground_light(az, away, r=.7):
        """How bright the ground is around a point."""
        a = math.radians(az)
        x, y = np.meshgrid(np.linspace(-r, r, 24), np.linspace(-r, r, 24))
        p = np.stack([away * math.sin(a) + x, away * math.cos(a) + y, np.full_like(x, -eye)], -1)
        u, v = at(p, w, h)
        return float(np.median(cv2.remap(lum, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)))

    def free(az, away, side, lane=None):
        """Is the ground free from the camera to behind a character, `side` metres to the left and right? lane: only there around it,
        and this much from the camera to there."""
        a = math.radians(az)
        x, y = np.meshgrid(np.linspace(-side, side, 25), np.linspace(1.1, away + side + .1, 40))
        if lane:
            here = (np.hypot(x, y - away) < side) | ((np.abs(x) < lane) & (y < away))
            x, y = x[here], y[here]
        p = np.stack([y * math.sin(a) + x * math.cos(a), y * math.cos(a) - x * math.sin(a), np.full_like(x, -eye)], -1)
        u, v = at(p, w0, h0)
        g = cv2.remap(shape["level"].astype(np.float32), u, v, cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP)
        return g.mean() > .985

    usual = np.percentile([ground_light(a, d) for a in range(0, 360, 20) for d in (1.8, 2.8)], 60)
    out = []
    for az in range(-180, 180, 5):
        away = next((d for d in (2.9, 2.6, 2.3) if free(az, d, .8)), None)
        tight = not away                                                  # an aisle, a shop: room to stand and not to walk
        away = away or next((d for d in (2.9, 2.6, 2.3, 2.0, 1.8) if free(az, d, .62, .4)), None)
        rough = float(np.median(shape["rough"][cols(az, 12, w0)]))
        if not away or rough > .1:
            continue
        light = ground_light(az, away) / max(usual, 1e-6)
        if not .5 < light < 2.2:
            continue
        c = cols(az, 20, 2048)
        detail = float(busy[row(30, 1024):row(0, 1024)][:, c].mean())
        deep = -float(np.log(np.median(shape["wall"][cols(az, 20, w0)])))
        score = 1.2 * math.log(detail + .02) + .25 * deep - 2 * rough - .5 * abs(math.log(light))
        if block.get("sun"):
            side = abs((az - block["sun"]["az"] + 180) % 360 - 180)       # into the sun the character's face is in its own shade
            score -= .9 * max(0., 1 - side / 60) * (block["sun"]["el"] < 45)
        out.append({"az": az, "away": round(away, 2), "room": .4 if tight else 1.3 if free(az, away, 1.4) else .7, "score": round(score, 2),
                    "why": {"rough": round(rough, 3), "light": round(light, 2), "detail": round(detail, 3)}})
    best = []
    for tight in (False, True):                                           # tight spots only where there are hardly any others
        for v in sorted(out, key=lambda v: -v["score"]):
            if len(best) < (4 if tight else most) and all(abs((v["az"] - b["az"] + 180) % 360 - 180) >= apart for b in best):
                v["cam"] = standing_room(shape, eye, v["az"], v["away"], tight) if tight or v["room"] > .4 else None
                if v["cam"]:
                    v["room"] = .4 if tight else v["room"]
                    best.append(v)
        if len(best) >= 2:
            break
    return best
