"""photoview.py: looks into a 360-degree photo from anywhere near the spot it was taken from.

The photo comes with pictures that say how far every point of it is (photo_measure.py measured that): one for the ground, the
walls and the sky, one for what stands in front of them. A point of a frame is looked up where it really is, so near things slide
over far ones when the camera moves. Used while filming (photoplace.py) and by the machine that makes the places, without Blender.
"""
import math
import pathlib

import cv2
import numba as nb
import numpy as np
import OpenEXR

from develop import PAR, _cubic


@nb.njit(fastmath=True, cache=True, inline="always")
def _behind(X, Y, Z, far):
    """Is a point (seen from the tripod's lens) behind what the photo shows in its direction? > 0: yes, by that share."""
    h, w = far.shape
    r = math.sqrt(X * X + Y * Y + Z * Z)
    u = (math.atan2(X, Y) / (2 * math.pi) + .5) * w - .5
    v = min(max((.5 - math.asin(Z / r) / math.pi) * h - .5, 0.), h - 1.001)
    iu, iv = math.floor(u), int(v)
    fu, fv = u - iu, v - iv
    i0, i1 = int(iu) % w, int(iu + 1) % w
    return r * ((far[iv, i0] * (1 - fu) + far[iv, i1] * fu) * (1 - fv) + (far[iv + 1, i0] * (1 - fu) + far[iv + 1, i1] * fu) * fv) - 1.


@nb.njit(**PAR)
def reach(MT, fT, sT, H, W, eye, far, n=44, first=.35):
    """How far the photo's world is behind every pixel of the present camera (along the lens axis): each ray is followed outwards
    until it goes behind something. What stands in front hides what is behind it, as it should."""
    o = np.empty((H, W), np.float32)
    R, C = MT[:3, :3].copy(), MT[:3, 3].copy()
    for y in nb.prange(H):
        for x in range(W):
            a = (x + .5 - W * .5) / fT
            b = -(y + .5 - H * .5) / fT + sT / fT
            dx = R[0, 0] * a + R[0, 1] * b - R[0, 2]
            dy = R[1, 0] * a + R[1, 1] * b - R[1, 2]
            dz = R[2, 0] * a + R[2, 1] * b - R[2, 2]
            q0 = 1. / first                                # steps are even in one over the distance: most of them near by
            z = 1e6
            for i in range(1, n + 1):
                q = (1. - i / n) / first + 1e-4
                if _behind(C[0] + dx / q, C[1] + dy / q, C[2] + dz / q - eye, far) > 0:
                    for _ in range(9):
                        m = .5 * (q0 + q)
                        if _behind(C[0] + dx / m, C[1] + dy / m, C[2] + dz / m - eye, far) > 0:
                            q = m
                        else:
                            q0 = m
                    z = 2. / (q0 + q)
                    break
                q0 = q
            o[y, x] = z
    return o


@nb.njit(fastmath=True, cache=True, inline="always")
def _read(X, Y, Z, pic, c):
    """The value of a small picture (rows, columns, channels) in the direction of a point."""
    h, w = pic.shape[:2]
    u = (math.atan2(X, Y) / (2 * math.pi) + .5) * w - .5
    v = min(max((.5 - math.asin(Z / math.sqrt(X * X + Y * Y + Z * Z)) / math.pi) * h - .5, 0.), h - 1.001)
    iu, iv = math.floor(u), int(v)
    fu, fv = u - iu, v - iv
    i0, i1 = int(iu) % w, int(iu + 1) % w
    return (pic[iv, i0, c] * (1 - fu) + pic[iv, i1, c] * fu) * (1 - fv) + (pic[iv + 1, i0, c] * (1 - fu) + pic[iv + 1, i1, c] * fu) * fv


@nb.njit(fastmath=True, cache=True, inline="always")
def _elsewhere(X, Y, Z, pic, most=6.):
    """How far aside (columns, rows) to look for what is behind a thing. Where one point looks to the one side and the next one to the
    other, there is nothing in between: a mean of the two would run over everything that lies there, a thin bright line in the frame."""
    h, w = pic.shape[:2]
    u = (math.atan2(X, Y) / (2 * math.pi) + .5) * w - .5
    v = min(max((.5 - math.asin(Z / math.sqrt(X * X + Y * Y + Z * Z)) / math.pi) * h - .5, 0.), h - 1.001)
    iu, iv = math.floor(u), int(v)
    fu, fv = u - iu, v - iv
    i0, i1 = int(iu) % w, int(iu + 1) % w
    a, b, c, d = pic[iv, i0], pic[iv, i1], pic[iv + 1, i0], pic[iv + 1, i1]
    for k in (0, 1):
        if max(a[k], b[k], c[k], d[k]) - min(a[k], b[k], c[k], d[k]) > most:
            one = (d if fu > .5 else c) if fv > .5 else (b if fu > .5 else a)
            return one[0], one[1]
    g, i, j, m = (1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv
    return a[0] * g + b[0] * i + c[0] * j + d[0] * m, a[1] * g + b[1] * i + c[1] * j + d[1] * m


@nb.njit(**PAR)
def things(MT, fT, sT, H, W, eye, near, rim, least, n=56, first=.8):
    """What stands in front of the walls: (how far it is behind every pixel, how much of the pixel it covers). A ray meets it where
    it gets behind it from in front; one that comes into its direction further away passes behind it."""
    z, cover = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    R, C = MT[:3, :3].copy(), MT[:3, 3].copy()
    for y in nb.prange(H):
        for x in range(W):
            a = (x + .5 - W * .5) / fT
            b = -(y + .5 - H * .5) / fT + sT / fT
            dx = R[0, 0] * a + R[0, 1] * b - R[0, 2]
            dy = R[1, 0] * a + R[1, 1] * b - R[1, 2]
            dz = R[2, 0] * a + R[2, 1] * b - R[2, 2]
            q0 = 1. / first
            was = _behind(C[0] + dx / q0, C[1] + dy / q0, C[2] + dz / q0 - eye, near) > 0
            for i in range(1, n + 1):
                q = 1. / first + (least - 1. / first) * i / n
                now = _behind(C[0] + dx / q, C[1] + dy / q, C[2] + dz / q - eye, near) > 0
                if now and not was:
                    lo, hi = q0, q
                    for _ in range(12):
                        m = .5 * (lo + hi)
                        if _behind(C[0] + dx / m, C[1] + dy / m, C[2] + dz / m - eye, near) > 0:
                            hi = m
                        else:
                            lo = m
                    much = _read(C[0] + dx / hi, C[1] + dy / hi, C[2] + dz / hi - eye, rim, 0)
                    if much > .004:
                        z[y, x], cover[y, x] = 1. / hi, much
                        break
                was = now
                q0 = q
    return z, cover


@nb.njit(**PAR)
def _look(MT, fT, sT, Z, eye, im, light, sub, aside):
    """The photo as the present camera sees it: every point is looked up in the photo, sub x sub times a pixel (none where Z is 0).
    The photo stays in the 16 bits a channel it is stored in; light[] says what each of the 65536 values means. aside: where the
    tripod didn't see what is behind a thing, how far aside the photo shows something like it (columns and rows of that picture)."""
    H, W = Z.shape
    h, w = im.shape[:2]
    big = w / max(aside.shape[1], 1)
    out = np.zeros((H, W, 3), np.float32)
    R, C = MT[:3, :3].copy(), MT[:3, 3].copy()
    n = 1. / (sub * sub)
    for y in nb.prange(H):
        for x in range(W):
            z = Z[y, x]
            if z <= 0:
                continue
            for k in range(sub * sub):
                a = (x + (k % sub + .5) / sub - W * .5) / fT
                b = -(y + (k // sub + .5) / sub - H * .5) / fT + sT / fT
                X = C[0] + z * (R[0, 0] * a + R[0, 1] * b - R[0, 2])
                Y = C[1] + z * (R[1, 0] * a + R[1, 1] * b - R[1, 2])
                V = C[2] + z * (R[2, 0] * a + R[2, 1] * b - R[2, 2]) - eye
                u = (math.atan2(X, Y) / (2 * math.pi) + .5) * w - .5
                v = (.5 - math.asin(V / math.sqrt(X * X + Y * Y + V * V)) / math.pi) * h - .5
                if aside.shape[0] > 1:
                    du, dv = _elsewhere(X, Y, V, aside)
                    u += du * big
                    v += dv * big
                v = min(max(v, 1.), h - 2.001)
                iu, iv = int(math.floor(u)), int(v)
                cx, cy = _cubic(u - iu), _cubic(v - iv)
                for i in range(4):
                    row = im[iv - 1 + i]
                    for j in range(4):
                        c = cy[i] * cx[j] * n
                        p = row[(iu - 1 + j) % w]
                        out[y, x, 0] += c * light[p[0]]
                        out[y, x, 1] += c * light[p[1]]
                        out[y, x, 2] += c * light[p[2]]
    return out


NOTHING = np.zeros((1, 1, 2), np.float32)


def shot(MT, fT, sT, H, W, eye, im, light, shape, sub=2):
    """(how far everything is behind every pixel, the picture) for a camera near the tripod. shape: inv, near, rim, aside."""
    z = reach(MT, fT, sT, H, W, eye, shape["inv"])
    front = shape.get("near")
    front = front is not None and front.max() > 0
    out = _look(MT, fT, sT, z, eye, im, light, sub, shape["aside"] if front else NOTHING)
    if front:
        least = float(shape["near"][shape["near"] > 0].min()) * .6
        off = math.sqrt(MT[0, 3] ** 2 + MT[1, 3] ** 2 + (MT[2, 3] - eye) ** 2)
        first = min(max(1. / float(shape["near"].max()) - off, .3), .8)       # a table can stand closer to the camera than .8 m
        steps = round(56 * (1. / first - least) / (1. / .8 - least))
        zt, cover = things(MT, fT, sT, H, W, eye, shape["near"], shape["rim"][..., None], least, steps, first)
        if cover.any():
            out += (_look(MT, fT, sT, zt, eye, im, light, sub, NOTHING) - out) * cover[..., None]
            z = np.where(cover > .5, zt, z)
    return z, np.maximum(out, 0)


class View:
    """The photo and the distances measured in it."""

    def __init__(self, folder, info):
        folder = pathlib.Path(folder)
        self.eye = float(info["eye"])
        self.im = np.ascontiguousarray(OpenEXR.File(str(folder / "photo.exr")).channels()["RGB"].pixels).view(np.uint16)
        self.light = np.nan_to_num(np.arange(65536, dtype=np.uint16).view(np.float16).astype(np.float32), posinf=0, neginf=0)
        self.shape = unpack(folder, float(info["near"]))

    def shot(self, cam, H, W, sub=2):
        return shot(cam.M, cam.f, cam.sh, H, W, self.eye, self.im, self.light, self.shape, sub)


def pack(folder, shape, near):
    """The distances as pictures of 16 bits: far.png (ground, walls, sky) and front.png (what stands in front: near, rim, aside)."""
    folder = pathlib.Path(folder)
    small = lambda x: np.clip(x * near * 65535, 0, 65535).astype(np.uint16)
    cv2.imwrite(str(folder / "far.png"), np.maximum(small(shape["inv"]), 1))
    aside = np.clip(shape["aside"] * 64 + 32768, 0, 65535).astype(np.uint16)
    cv2.imwrite(str(folder / "front.png"), np.dstack([small(shape["near"]), (shape["rim"] * 65535).astype(np.uint16), aside]))


def unpack(folder, near):
    read = lambda n: cv2.imread(str(pathlib.Path(folder) / n), cv2.IMREAD_UNCHANGED).astype(np.float32)
    front = read("front.png")
    even = lambda x: np.ascontiguousarray(x).astype(np.float32)
    return {"inv": even(read("far.png") / 65535 / near), "near": even(front[..., 0] / 65535 / near), "rim": even(front[..., 1] / 65535),
            "aside": even((front[..., 2:] - 32768) / 64)}
