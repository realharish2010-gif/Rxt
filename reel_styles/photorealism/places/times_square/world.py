"""Times Square, New York, on a rainy evening: real survey data of the buildings, invented brands on the screens."""
import json

import numba as nb
import numpy as np
import cv2
import bpy

import crowd
import develop as dev
import places


class World(places.World):
    def prepare(self, S):
        self.clock = bpy.data.node_groups["rxt_clock"]
        self.people = crowd.Crowd(json.loads((self.data / "crowd.json").read_text()), self.parts["people"], self.coll)
        self.coll.children.unlink(self.parts["people"])

    def stage(self, D, i, lo, hi):
        super().stage(D, i, lo, hi)
        sh = D.shots[i]
        mid = (sh.f0 + sh.f1) / 2
        n, own = self.people.stage(1000 + i, lo, hi, mid, *crowd.around(D, i, lo, hi))
        print(f"  {n} people in view, {own} of them close by", flush=True)
        # the screens: t runs on (tickers, glints, a change of advert at 1.9 s), s is the slow zoom (0 to 3.5, never further)
        start = (i * .83) % 2.4
        act = crowd._action(self.clock)
        a, b = sh.f0 - 12, sh.f1 + 12
        t = lambda f: start + (f - sh.f0) / film_fps
        k = min(1.0, 3.5 * film_fps / max(1, sh.f1 - sh.f0))
        crowd._curves(act, self.clock, 'nodes["t"].outputs[0].default_value', [[a, t(a)], [b, t(b)]])
        crowd._curves(act, self.clock, 'nodes["s"].outputs[0].default_value', [[a, k * (a - sh.f0) / film_fps], [b, k * (b - sh.f0) / film_fps]])

    def air(self, im, z, f, cam, s):
        return dev.mist(steam(im, z, f, cam, **self.look["steam"]), z, s, **self.look["mist"])


film_fps = 30.0


# ---------------------------------------------------------------- steam from the street stack

@nb.njit(fastmath=True, cache=True)
def _hash(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 16777216.


@nb.njit(fastmath=True, cache=True)
def _noise(x, y, z):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    u, v, w = x - i, y - j, z - k
    u = u * u * u * (u * (u * 6 - 15) + 10)
    v = v * v * v * (v * (v * 6 - 15) + 10)
    w = w * w * w * (w * (w * 6 - 15) + 10)
    r = 0.
    for a in range(2):
        for b in range(2):
            for c in range(2):
                r += _hash(i + a, j + b, k + c) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return r


@nb.njit(fastmath=True, cache=True)
def _clouds(x, y, z, octaves):
    s, a, t = 0., .5, 0.
    for _ in range(octaves):
        s += a * _noise(x, y, z)
        t += a
        x, y, z = x * 2.03 + 17.1, y * 2.03 + 3.7, z * 1.7 + 9.2
        a *= .52
    return s / t


@nb.njit(**dev.PAR)
def _plume(u0, v0, m, t, x0, x1, y0, y1, height, drift, r0, r1, dens):
    o = np.zeros((y1 - y0, x1 - x0), np.float32)
    for yy in nb.prange(y1 - y0):
        h = (v0 - y0 - yy) * m
        if h < -.02 or h > height * 1.25:
            continue
        q = max(h, 0.) / height
        c = drift * q ** 1.35
        r = r0 + (r1 - r0) * q ** .85
        for xx in range(x1 - x0):
            X = (x0 + xx - u0) * m
            d = (X - c - (_noise(h * .55 - t * 1.1, 3.3, t * .5) - .5) * r * 1.3 * min(1., q * 4)) / r
            if abs(d) > 2.6:
                continue
            px = (X - c) / (.5 + .5 * q) * .9
            py = (2. * height * np.log(1 + max(h, 0.) / height) - t * 2.5) * .9
            pz = t * .5
            wx = _clouds(px * .9 + 5., py * .9, pz, 3) - .5
            wy = _clouds(px * .9 - 9., py * .9 + 4., pz + 7., 3) - .5
            n = _clouds(px * 1.3 + 2.2 * wx, py * 1.3 + 2.2 * wy, pz, 5)
            e = np.exp(-d * d * 1.1)
            k = max(0., (n - .5) * 2.6 + e * 1.15 - .42)
            o[yy, xx] = max(0., k * e * min(1., (h + .02) / .10) * (1 - q / 1.25) ** 1.4 * (r0 / r) ** .55 * dens)
    return o


def steam(im, z, f, cam, pos, height=8.5, drift=-1.9, r0=.24, r1=1.5, dens=2.1):
    """Rolls up, spreads, drifts and thins out, lit by whatever colours the screens throw around it."""
    H, W = z.shape
    p = cam.M[:3, :3].T @ (np.array(pos) - cam.M[:3, 3])
    Z = -p[2]
    if Z < 3:
        return im
    u, v, m = W / 2 + cam.f * p[0] / Z - .5, H / 2 - cam.f * p[1] / Z + cam.sh - .5, Z / cam.f
    x0, x1 = max(0, int(u - 4.2 / m)), min(W, int(u + 3. / m))
    y0, y1 = max(0, int(v - height * 1.25 / m)), min(H, int(v + .1 / m))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return im
    D = np.zeros((y1 - y0, x1 - x0), np.float32)
    for a in np.linspace(-.25, .25, 3):
        D += _plume(u, v, m, 40. + (f + a) / film_fps, x0, x1, y0, y1, height, drift, r0, r1, dens) / 3
    al = 1 - np.exp(-cv2.GaussianBlur(D, (0, 0), 1.1))
    al = (al * (z[y0:y1, x0:x1] > Z))[..., None].astype(np.float32)
    small = np.minimum(cv2.resize(im, (W // 12, H // 12), interpolation=cv2.INTER_AREA), 1.6)
    g = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (W, H), interpolation=cv2.INTER_LINEAR)[y0:y1, x0:x1]
    g = g * .85 + g.mean(-1, keepdims=True) * .55 + .03
    o = im.copy()
    o[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - al) + g * al
    return o
