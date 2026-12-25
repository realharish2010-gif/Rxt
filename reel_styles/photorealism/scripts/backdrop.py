"""backdrop.py: a far view that is too big to draw for every frame (a valley with 790,000 trees).

It was drawn once, very well, as a handful of wide pictures with their true depth, from points around the spots where the
lens can stand. For every frame each point of the view is looked up where it really is, in all of them, so near ridges
slide over far ones exactly as they would, and the noise of the pictures averages out. The sky is a picture of its own
that drifts slowly.

Files of one light (folder): keys.json, <key>.exr (colour and cover), <key>_z.exr (depth), sky.exr.
"""
import json
import pathlib

import cv2
import numba as nb
import numpy as np
import OpenEXR

from develop import PAR, _cubic


def _read(path):
    ch = OpenEXR.File(str(path)).channels()
    a = ch["RGBA"] if "RGBA" in ch else ch["RGB"] if "RGB" in ch else next(iter(ch.values()))
    return np.asarray(a.pixels, np.float32)


@nb.njit(**PAR)
def _depth(MT, fT, sT, H, W, Mk, fk, Zk):
    """How far the view is behind every pixel of the present camera, found by following each ray into one key picture."""
    hk, wk = Zk.shape
    o = np.empty((H, W), np.float32)
    R, C = MT[:3, :3].copy(), MT[:3, 3].copy()
    Q, K = Mk[:3, :3].copy(), Mk[:3, 3].copy()
    for y in nb.prange(H):
        for x in range(W):
            a = (x + .5 - W * .5) / fT
            b = -(y + .5 - H * .5) / fT + sT / fT
            dx = R[0, 0] * a + R[0, 1] * b - R[0, 2]
            dy = R[1, 0] * a + R[1, 1] * b - R[1, 2]
            dz = R[2, 0] * a + R[2, 1] * b - R[2, 2]
            z = 1e6
            for i in range(9):
                X, Y, Z = C[0] + z * dx - K[0], C[1] + z * dy - K[1], C[2] + z * dz - K[2]
                pz = -(Q[0, 2] * X + Q[1, 2] * Y + Q[2, 2] * Z)
                if pz <= .01:
                    break
                u = wk * .5 + fk * (Q[0, 0] * X + Q[1, 0] * Y + Q[2, 0] * Z) / pz
                v = hk * .5 - fk * (Q[0, 1] * X + Q[1, 1] * Y + Q[2, 1] * Z) / pz
                zk = Zk[min(hk - 1, max(0, int(v))), min(wk - 1, max(0, int(u)))]
                if zk > 1e5:
                    z = 1e6
                    break
                a2 = (u - wk * .5) / fk
                b2 = -(v - hk * .5) / fk
                X = K[0] + zk * (Q[0, 0] * a2 + Q[0, 1] * b2 - Q[0, 2]) - C[0]
                Y = K[1] + zk * (Q[1, 0] * a2 + Q[1, 1] * b2 - Q[1, 2]) - C[1]
                Z = K[2] + zk * (Q[2, 0] * a2 + Q[2, 1] * b2 - Q[2, 2]) - C[2]
                zn = -(R[0, 2] * X + R[1, 2] * Y + R[2, 2] * Z)
                if zn < .05:
                    break
                if abs(zn - z) < 1e-4 * z:
                    z = zn
                    break
                z = zn if i < 4 else .5 * (z + zn)
            o[y, x] = z
    return o


@nb.njit(**PAR)
def _take(MT, fT, sT, Zt, Mk, fk, Zk, Ik, near, out, ws):
    """Adds one key picture where its depth agrees. near: metres between the two cameras, times a factor: close to the
    lens the nearest key counts most, far away they all count the same."""
    H, W = Zt.shape
    hk, wk = Zk.shape
    R, C = MT[:3, :3].copy(), MT[:3, 3].copy()
    Q, K = Mk[:3, :3].copy(), Mk[:3, 3].copy()
    for y in nb.prange(H):
        for x in range(W):
            z = Zt[y, x]
            a = (x + .5 - W * .5) / fT
            b = -(y + .5 - H * .5) / fT + sT / fT
            X = C[0] + z * (R[0, 0] * a + R[0, 1] * b - R[0, 2]) - K[0]
            Y = C[1] + z * (R[1, 0] * a + R[1, 1] * b - R[1, 2]) - K[1]
            Z = C[2] + z * (R[2, 0] * a + R[2, 1] * b - R[2, 2]) - K[2]
            pz = -(Q[0, 2] * X + Q[1, 2] * Y + Q[2, 2] * Z)
            if pz <= .01:
                continue
            u = wk * .5 + fk * (Q[0, 0] * X + Q[1, 0] * Y + Q[2, 0] * Z) / pz - .5
            v = hk * .5 - fk * (Q[0, 1] * X + Q[1, 1] * Y + Q[2, 1] * Z) / pz - .5
            if u < 1 or v < 1 or u >= wk - 2 or v >= hk - 2:
                continue
            ix, iy = int(u), int(v)
            jx, jy = int(u + .5), int(v + .5)
            best = 1e9
            for i in range(-1, 2):
                for j in range(-1, 2):
                    q = Zk[jy + i, jx + j]
                    e = 0. if (q > 1e5 and pz > 1e5) else abs(q - pz) / pz
                    if e < best:
                        best = e
            w = 1. / (1. + near * 400. / max(z, 30.))
            if best > .03:
                w *= .002
            cx = _cubic(u - ix)
            cy = _cubic(v - iy)
            for k in range(4):
                t = 0.
                for i in range(4):
                    for j in range(4):
                        t += cy[i] * cx[j] * Ik[iy - 1 + i, ix - 1 + j, k]
                out[y, x, k] += w * t
            ws[y, x] += w


@nb.njit(**PAR)
def _slide(MT, fT, sT, MP, fP, sP, MN, fN, sN, Zt):
    """How the view moves from frame to frame, in pixels, seen from the camera's own motion."""
    H, W = Zt.shape
    o = np.empty((H, W, 2), np.float32)
    R, C = MT[:3, :3].copy(), MT[:3, 3].copy()
    for y in nb.prange(H):
        for x in range(W):
            z = min(Zt[y, x], 1e6)
            a = (x + .5 - W * .5) / fT
            b = -(y + .5 - H * .5) / fT + sT / fT
            P0 = C[0] + z * (R[0, 0] * a + R[0, 1] * b - R[0, 2])
            P1 = C[1] + z * (R[1, 0] * a + R[1, 1] * b - R[1, 2])
            P2 = C[2] + z * (R[2, 0] * a + R[2, 1] * b - R[2, 2])
            X, Y, Z = P0 - MP[0, 3], P1 - MP[1, 3], P2 - MP[2, 3]
            pz = max(1e-3, -(MP[0, 2] * X + MP[1, 2] * Y + MP[2, 2] * Z))
            u0 = fP * (MP[0, 0] * X + MP[1, 0] * Y + MP[2, 0] * Z) / pz
            v0 = -fP * (MP[0, 1] * X + MP[1, 1] * Y + MP[2, 1] * Z) / pz + sP
            X, Y, Z = P0 - MN[0, 3], P1 - MN[1, 3], P2 - MN[2, 3]
            pz = max(1e-3, -(MN[0, 2] * X + MN[1, 2] * Y + MN[2, 2] * Z))
            u1 = fN * (MN[0, 0] * X + MN[1, 0] * Y + MN[2, 0] * Z) / pz
            v1 = -fN * (MN[0, 1] * X + MN[1, 1] * Y + MN[2, 1] * Z) / pz + sN
            o[y, x, 0] = (u1 - u0) * .5
            o[y, x, 1] = (v1 - v0) * .5
    return o


class Backdrop:
    def __init__(self, folder):
        self.dir = pathlib.Path(folder)
        self.info = json.loads((self.dir / "keys.json").read_text())
        self.keys = [{"M": np.array(k["M"], np.float64), "f": float(k["f"]), "name": k["name"]} for k in self.info["keys"]]
        self.sky, self.sky_cam = _read(self.dir / "sky.exr")[..., :3].copy(), self.info["sky"]

    def _near(self, cam, n):
        """The n key pictures taken closest to the camera, loaded when they are first needed."""
        q = sorted(self.keys, key=lambda k: float(np.linalg.norm(k["M"][:3, 3] - cam.M[:3, 3])))[:n]
        for k in self.keys:
            if not any(k is o for o in q):
                k.pop("im", None)
                k.pop("z", None)
            elif "im" not in k:
                k["im"] = np.ascontiguousarray(_read(self.dir / (k["name"] + ".exr")))
                z = np.nan_to_num(_read(self.dir / (k["name"] + "_z.exr")), nan=1e6, posinf=1e6)
                z = z[..., 0] if z.ndim == 3 else z
                k["z"] = np.ascontiguousarray(np.where(z > 6e4, 1e6, z).astype(np.float32))
        return q

    def picture(self, cam, before, after, H, W, seconds, n=5):
        """(picture in scene light, depth, movement in pixels a frame) of the view behind everything near."""
        keys = self._near(cam, n)
        z = _depth(cam.M, cam.f, cam.sh, H, W, keys[0]["M"], keys[0]["f"], keys[0]["z"])
        out, ws = np.zeros((H, W, 4), np.float32), np.zeros((H, W), np.float32)
        for k in keys:
            _take(cam.M, cam.f, cam.sh, z, k["M"], k["f"], k["z"], k["im"], 2.3 * float(np.linalg.norm(k["M"][:3, 3] - cam.M[:3, 3])), out, ws)
        out /= np.maximum(ws, 1e-9)[..., None]
        cover = np.clip(out[..., 3:], 0, 1)
        return np.maximum(out[..., :3], 0) + self.heaven(cam, H, W, seconds) * (1 - cover), z, \
            _slide(cam.M, cam.f, cam.sh, before.M, before.f, before.sh, after.M, after.f, after.sh, z)

    def heaven(self, cam, H, W, seconds):
        """The sky: a picture around the compass, whose clouds drift (faster overhead than at the horizon)."""
        c = self.sky_cam
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        a, b = (xx + .5 - W / 2) / cam.f, -(yy + .5 - H / 2) / cam.f + cam.sh / cam.f
        M = cam.M.astype(np.float32)
        d = [M[i, 0] * a + M[i, 1] * b - M[i, 2] for i in range(3)]
        el = np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))
        az = (np.degrees(np.arctan2(d[0], d[1])) - c["az"] + 180) % 360 - 180
        drift = c.get("drift", .06) * seconds * (.3 + .7 * np.clip(el / 20, 0, 1))
        h, w = self.sky.shape[:2]
        u = w / 2 + (az - drift) * c["px"] - .5
        v = h - 1 - (el - c["low"]) * c["px"]
        return cv2.remap(self.sky, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
