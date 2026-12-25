"""From raw samples to a photograph: the darkroom of the Photorealism style.

Blender hands over raw frames with only a few light samples per point. Here
  1. share()    every point borrows the samples its neighbours in time took of the same spot, along its true
                motion (matte light and screens over +-R frames, reflections in a wet road over +-RG frames),
                so a finished point rests on 28 to 66 samples although each raw frame has 4 to 6;
  2. clean()    Intel's denoiser (the one inside Blender) takes out what noise is left;
  3. shutter()  the motion blur of a shutter that is open half the time;
  4. mist(), print_()  the air, the lens (bloom, darker corners) and the film curve;
  5. grain()    fine noise, last of all, on the picture only (never on the captions).

Pictures are (rows from the top, columns, 3) float32 in scene light until print_(). No Blender in here, except
to find its denoiser. A camera is a Cam: its matrix, its focal length and its lens shift, both in pixels.
"""
import collections
import ctypes as C
import glob
import os
import pathlib

os.environ.setdefault("NUMBA_CACHE_DIR", str(pathlib.Path.home() / ".cache" / "rxt-numba"))   # never inside the repo
os.environ.setdefault("NUMBA_THREADING_LAYER", "workqueue")   # keeps out of the way of Blender's own threads

import cv2
import numba as nb
import numpy as np
import OpenEXR

# 4x4 world matrix (float64); focal length and shift in pixels; what it is focused on (metres) and how wide a point
# at the horizon gets in the picture (pixels, 0 = everything sharp)
Cam = collections.namedtuple("Cam", "M f sh focus blur", defaults=(0.0, 0.0))
PAR = dict(parallel=True, fastmath=True, cache=True)
R, RG = 3, 5            # neighbours on each side: matte light and screens / reflections in the wet road


# ---------------------------------------------------------------- the denoiser that ships with Blender

_lib = None


def _oidn():
    global _lib
    if _lib is None:
        try:
            import bpy
            here = pathlib.Path(bpy.app.binary_path or bpy.__file__).resolve()
        except ImportError:
            here = pathlib.Path("/opt/blend/blender/blender")
        lib = next((p / "lib" for p in here.parents if glob.glob(str(p / "lib" / "libOpenImageDenoise.so*"))), None)
        if lib is None:
            raise RuntimeError(f"no OpenImageDenoise library next to Blender ({here})")
        for p in sorted(glob.glob(str(lib / "libtbb.so*")))[:1]:
            C.CDLL(p, mode=C.RTLD_GLOBAL)
        o = C.CDLL(sorted(glob.glob(str(lib / "libOpenImageDenoise.so*")), key=len)[0], mode=C.RTLD_GLOBAL)
        P, S = C.c_void_p, C.c_char_p
        for name, res, args in (
                ("NewDevice", P, [C.c_int]), ("CommitDevice", None, [P]), ("NewFilter", P, [P, S]),
                ("SetSharedFilterImage", None, [P, S, P, C.c_int] + [C.c_size_t] * 5),
                ("SetFilterBool", None, [P, S, C.c_bool]), ("SetFilterInt", None, [P, S, C.c_int]),
                ("CommitFilter", None, [P]), ("ExecuteFilter", None, [P]),
                ("GetDeviceError", C.c_int, [P, C.POINTER(S)]), ("ReleaseFilter", None, [P]), ("ReleaseDevice", None, [P])):
            f = getattr(o, "oidn" + name)
            f.restype, f.argtypes = res, args
        _lib = o
    return _lib


def _denoise(images, hdr, aux_is_clean=False, quality=5):
    """images: {"color"/"albedo"/"normal": (h, w, 3) float32}. quality 5 = balanced, 6 = high."""
    o = _oidn()
    images = {k: np.ascontiguousarray(a, np.float32) for k, a in images.items()}
    out = np.zeros_like(next(iter(images.values())))
    h, w, _ = out.shape
    dev = o.oidnNewDevice(1)
    o.oidnCommitDevice(dev)
    f = o.oidnNewFilter(dev, b"RT")
    for k, a in [*images.items(), ("output", out)]:
        o.oidnSetSharedFilterImage(f, k.encode(), a.ctypes.data_as(C.c_void_p), 3, w, h, 0, 12, w * 12)
    o.oidnSetFilterBool(f, b"hdr", hdr)
    o.oidnSetFilterBool(f, b"cleanAux", aux_is_clean)
    o.oidnSetFilterInt(f, b"maxMemoryMB", 500)
    o.oidnSetFilterInt(f, b"quality", quality)
    o.oidnCommitFilter(f)
    o.oidnExecuteFilter(f)
    err = C.c_char_p()
    code = o.oidnGetDeviceError(dev, C.byref(err))
    o.oidnReleaseFilter(f)
    o.oidnReleaseDevice(dev)
    if code:
        raise RuntimeError(f"denoiser: {err.value!r}")
    return out


def clean(light, albedo, normal, keep=0.12, quality=5):
    """The denoised light. The surface pictures are cleaned first: with noisy ones windows and asphalt grow
    worm patterns. keep: the share of the unfiltered picture that stays, for texture."""
    a = _denoise({"albedo": np.clip(albedo, 0, 1)}, False, quality=quality)
    n = _denoise({"normal": normal}, False, quality=quality)
    r = _denoise({"color": light, "albedo": a, "normal": n}, True, True, quality=quality)
    return r * (1 - keep) + np.clip(light, 0, r * 2 + .03) * keep


# ---------------------------------------------------------------- reading a raw frame

def load(files, glare=None):
    """One raw frame. files: [(path, first row, end row)]: level bands of the same picture, each with its own number
    of samples. Returns its layers: d matte light, g reflections, e glowing things and sky, a surface colour,
    N facing, z depth, v motion, i object index, r roughness, A cover (alpha).
    glare: how bright a light may look in the Reel's own things (object index 2), see calm()."""
    q = {}
    for path, y0, y1 in files:
        for part in OpenEXR.File(str(path)).parts:
            for k, c in part.channels.items():
                k = k.split(".", 1)[1] if "." in k else k
                x = np.asarray(c.pixels)
                if len(files) == 1:
                    q[k] = x
                    continue
                if k not in q:
                    q[k] = np.zeros_like(x)
                q[k][y0:y1] = x[y0:y1]
    noisy = q["Noisy Image"] if "Noisy Image" in q else q["Combined"]
    h, w = noisy.shape[:2]
    rgb = lambda k: np.nan_to_num(np.asarray(q[k][..., :3], np.float32)) if k in q else np.zeros((h, w, 3), np.float32)
    one = lambda k, v: np.nan_to_num(np.asarray(q[k], np.float32)) if k in q else np.full((h, w), v, np.float32)
    n = np.nan_to_num(np.asarray(noisy[..., :3], np.float32))
    e = rgb("Emission" if "Emission" in q else "Emit") + rgb("Environment")
    c = rgb("Glossy Color")
    g = np.minimum((rgb("Glossy Direct") + rgb("Glossy Indirect")) * c, np.maximum(n - e, 0))
    d = np.maximum(n - e - g, 0)
    index = one("Object Index.X", 0)
    if glare:
        g = calm(g, c, index > 1.5, glare)
    v = np.nan_to_num(np.stack([q["Vector." + k] for k in "XYZW"], -1).astype(np.float32))
    v[np.abs(v) > 5000] = 0                              # Blender's mark for "no idea how this moves"
    alpha = np.asarray(noisy[..., 3], np.float32) if noisy.shape[-1] > 3 else np.ones((h, w), np.float32)
    if "ground.X" in q:                                  # a photographed place: which part of every point is plain ground
        alpha = np.dstack([alpha, one("ground.X", 0)])
    return dict(d=d, g=g, e=e, a=rgb("Denoising Albedo"), A=np.clip(np.nan_to_num(alpha), 0, 1),
                N=np.nan_to_num(np.stack([q["Denoising Normal." + k] for k in "XYZ"], -1).astype(np.float32)),
                z=np.asarray(q["Depth.Z"], np.float32), i=index, r=one("Denoising Roughness.X", 1),
                v=v)


def calm(g, colour, own, glare, grow=.12, rich=1.15, soft=.016):
    """Holds back reflections `g` of a strong light (the sun) in the Reel's own things (mask `own`), which reflect in `colour`:
    satin gold that turns towards the sun gets a richer gold instead of burning out white, and the face on it stays
    readable. The light is turned down over whole areas (`soft`, a share of the picture's height), so that scratches,
    smudges and the milled edge stay as clear as they were."""
    m = own.astype(np.float32)
    strength = colour.max(-1)
    b, size = np.maximum(g.max(-1), 1e-6), (0, 0)
    blur = lambda x: cv2.GaussianBlur(x, size, soft * len(g))
    around = np.maximum(blur(b * m) / np.maximum(blur(m), 1e-3), 1e-6)
    knee = glare * np.clip(blur(strength * m) / np.maximum(blur(m), 1e-3), .25, 1)
    over = np.log1p(np.maximum(around / knee - 1, 0) * 2)
    down = np.where(around > knee, knee * (1 + grow * over) / around, 1)
    v = b * down
    v = np.where(v > 1.5 * knee, 1.5 * knee * (1 + .35 * np.log(np.maximum(v / (1.5 * knee), 1))), v)     # single glints
    w = np.clip(over / 4, 0, .8)[..., None]
    shine = (colour / np.maximum(strength, 1e-6)[..., None]) ** rich
    out = (g / b[..., None] * (1 - w) + shine * w) * v[..., None]
    return np.where(own[..., None], out, g).astype(np.float32)


# ---------------------------------------------------------------- borrowing from the neighbours

@nb.njit(fastmath=True, cache=True)
def _cubic(t):
    return (-.5 * t + t * t - .5 * t * t * t, 1 - 2.5 * t * t + 1.5 * t * t * t,
            .5 * t + 2 * t * t - 1.5 * t * t * t, -.5 * t * t + .5 * t * t * t)


@nb.njit(fastmath=True, cache=True)
def _same_spot(z0, Z1, jy, jx, H, W):
    """How far the neighbour's depth is from z0, taking the closest of the 3x3 pixels around."""
    best = 1e9
    for a in range(-1, 2):
        for b in range(-1, 2):
            d = abs(Z1[min(H - 1, max(0, jy + a)), min(W - 1, max(0, jx + b))] - z0)
            if d < best:
                best = d
    return best


@nb.njit(fastmath=True, cache=True)
def _likeness(N0, N1, A0, A1, z0, y, x, jy, jx):
    """1 where facing and surface colour agree, towards 0 where they don't."""
    dn = N0[y, x, 0] * N1[jy, jx, 0] + N0[y, x, 1] * N1[jy, jx, 1] + N0[y, x, 2] * N1[jy, jx, 2]
    da = abs(A0[y, x, 0] - A1[jy, jx, 0]) + abs(A0[y, x, 1] - A1[jy, jx, 1]) + abs(A0[y, x, 2] - A1[jy, jx, 2])
    return np.exp(-da * 3.) * (1. if z0 > 1e4 else min(1., max(.15, dn * 1.4)))


@nb.njit(**PAR)
def gather(px, py, Z0, N0, A0, C1, Z1, N1, A1, lo, hi, out, w, wt, zt):
    """Adds one neighbour frame: C1 (h, w, channels) read smoothly at (px, py) where depth, facing and surface colour
    agree. The first three channels are held inside the present frame's own spread (lo..hi)."""
    H, W, K = C1.shape
    for y in nb.prange(H):
        t = np.empty(K, np.float32)
        for x in range(W):
            fx, fy = px[y, x], py[y, x]
            if not (1 <= fx < W - 2 and 1 <= fy < H - 2):
                continue
            ix, iy = int(fx), int(fy)
            jx, jy = int(fx + .5), int(fy + .5)
            z0 = Z0[y, x]
            if _same_spot(z0, Z1, jy, jx, H, W) > zt * z0 + .02:
                continue
            q = wt * _likeness(N0, N1, A0, A1, z0, y, x, jy, jx)
            cx = _cubic(fx - ix)
            cy = _cubic(fy - iy)
            for k in range(K):
                t[k] = 0
            for a in range(4):
                for b in range(4):
                    g = cy[a] * cx[b]
                    for k in range(K):
                        t[k] += g * C1[iy - 1 + a, ix - 1 + b, k]
            for k in range(K):
                v = t[k]
                if k < 3:
                    v = min(hi[y, x, k], max(lo[y, x, k], v))
                out[y, x, k] += q * v
            w[y, x] += q


@nb.njit(**PAR)
def gather_near(px, py, Z0, N0, A0, C1, Z1, N1, A1, lo, hi, out, w, wt, zt, wr):
    """Like gather, but takes the nearest single point: the noise stays grain by grain, so the denoiser can still tell
    it from detail. On the road (hi is open there) every frame counts nearly the same (wr)."""
    H, W, K = C1.shape
    for y in nb.prange(H):
        for x in range(W):
            fx, fy = px[y, x], py[y, x]
            if not (1 <= fx < W - 2 and 1 <= fy < H - 2):
                continue
            jx, jy = int(fx + .5), int(fy + .5)
            z0 = Z0[y, x]
            if _same_spot(z0, Z1, jy, jx, H, W) > zt * z0 + .02:
                continue
            q = wr if hi[y, x, 0] > 1e5 else wt * _likeness(N0, N1, A0, A1, z0, y, x, jy, jx)
            for k in range(K):
                out[y, x, k] += q * min(hi[y, x, k], max(lo[y, x, k], C1[jy, jx, k]))
            w[y, x] += q


@nb.njit(**PAR)
def _follow(px, py, V):
    """Moves every point one frame on, along the motion stored at the spot it is at now."""
    H, W = px.shape
    for y in nb.prange(H):
        for x in range(W):
            jx = int(px[y, x] + .5)
            jy = int(py[y, x] + .5)
            if 0 <= jx < W and 0 <= jy < H and px[y, x] > -1:
                px[y, x] += V[jy, jx, 0]
                py[y, x] += V[jy, jx, 1]
            else:
                px[y, x] = -9


@nb.njit(**PAR)
def _virtual(MT, fT, sT, MK, fK, sK, z, far, px, py):
    """Where the point `far` metres straight on behind each pixel's surface is in another frame: 0 = the surface itself
    as if it stood still; more = a thing mirrored in a level wet road, which lies behind the surface."""
    H, W = z.shape
    A = MT[:3, :3].copy()
    c = MT[:3, 3].copy()
    Q = MK[:3, :3].copy()
    k = MK[:3, 3].copy()
    for y in nb.prange(H):
        for x in range(W):
            t = min(z[y, x], 1e5) + far
            a = (x + .5 - W * .5) / fT
            b = -(y + .5 - H * .5) / fT + sT / fT
            X = c[0] + t * (A[0, 0] * a + A[0, 1] * b - A[0, 2]) - k[0]
            Y = c[1] + t * (A[1, 0] * a + A[1, 1] * b - A[1, 2]) - k[1]
            Z = c[2] + t * (A[2, 0] * a + A[2, 1] * b - A[2, 2]) - k[2]
            pz = max(1e-3, -(Q[0, 2] * X + Q[1, 2] * Y + Q[2, 2] * Z))
            px[y, x] = W * .5 + fK * (Q[0, 0] * X + Q[1, 0] * Y + Q[2, 0] * Z) / pz - .5
            py[y, x] = H * .5 - fK * (Q[0, 1] * X + Q[1, 1] * Y + Q[2, 1] * Z) / pz + sK - .5


def _spread(c, r=2, g=1.6):
    k = (2 * r + 1,) * 2
    m = cv2.blur(c, k)
    s = np.sqrt(np.maximum(cv2.blur(c * c, k) - m * m, 0))
    return m - g * s, m + g * s


def _motion(v, side):
    """Blender's motion pass as steps in pixels (x right, y down) to the next (side 1) or the previous (-1) frame."""
    return np.stack([-v[..., 2], v[..., 3]], -1) if side > 0 else np.stack([v[..., 0], -v[..., 1]], -1)


def _under(m, scale):
    """Where on a wet road the mirror image or the light of the things in mask m can be: below them, and close around."""
    if not m.any():
        return np.zeros(m.shape, np.float32)
    wide = cv2.dilate(m.astype(np.uint8), np.ones((1, int(110 * scale) | 1), np.uint8))
    below = np.maximum.accumulate(wide, axis=0)
    q = int(260 * scale) | 1
    around = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q, q)))
    return cv2.GaussianBlur(np.maximum(below, around).astype(np.float32), (0, 0), 8 * scale)


def share(F, cams, t, road=None, reach=(R, RG), scale=1.0, mirror=30.0, zt=.02):
    """The light of frame t joined with its neighbours. F: {frame: layers}, cams: {frame: Cam}, road: height (metres) of
    a level wet road, or None. Returns (matte light, reflections, glowing things, surface colour, facing, cover)."""
    r, rg = reach
    f = F[t]
    H, W = f["z"].shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    stack = lambda g: np.dstack([g["d"], g["a"], g["N"], g["A"]]).astype(np.float32)
    D = stack(f)
    wd = np.ones((H, W), np.float32)
    lo, hi = _spread(D[..., :3])
    G, wg = f["g"].copy(), np.ones((H, W), np.float32)
    gl, gh = _spread(f["g"], 2, 1.25)
    E, we = f["e"].copy(), np.ones((H, W), np.float32)
    el, eh = _spread(f["e"], 1, .8)
    own_life = f["i"] == 1                       # screens that change by themselves never borrow
    M, fy, sh = cams[t][:3]
    if road is None:
        wet = np.zeros((H, W), bool)
    else:
        height = M[2, 3] + f["z"] * (M[2, 0] * ((xx + .5 - W * .5) / fy) + M[2, 1] * (-(yy + .5 - H * .5) / fy + sh / fy) - M[2, 2])
        wet = (height < road) & (f["z"] < 400)
        gl = np.where(wet[..., None], 0., gl).astype(np.float32)     # tiny glints are real: never clamp them on the road
        gh = np.where(wet[..., None], 1e6, gh).astype(np.float32)
    rough = wet & (f["r"] > .26)                 # asphalt grain keeps its glints; puddles follow the mirrored world
    vx, vy, sx, sy = (np.empty((H, W), np.float32) for _ in range(4))
    tone = lambda x, s=2.5: np.log(np.maximum(cv2.GaussianBlur(x, (0, 0), s), 0) + .03)
    g0, g4 = tone(f["g"].mean(-1)), tone(f["g"].mean(-1), 4)
    feet, mine = None, _under(f["i"] == 2, scale) if wet.any() else None
    for s in (1, -1):
        px, py = xx.copy(), yy.copy()
        for k in range(1, max(r, rg if wet.any() else 0) + 1):
            if t + s * k not in F or t + s * (k - 1) not in F:
                break
            g = F[t + s * k]
            wt = 1. / (1 + .12 * k)
            T, K = cams[t], cams[t + s * k]
            _virtual(T.M, T.f, T.sh, K.M, K.f, K.sh, f["z"], 0., sx, sy)
            if k <= r:
                _follow(px, py, _motion(F[t + s * (k - 1)]["v"], s))
                gather(px, py, f["z"], f["N"], f["a"], stack(g), g["z"], g["N"], g["a"], lo, hi, D, wd, wt, zt)
                pe = np.where(own_life, -9., px).astype(np.float32)
                gather(pe, py, f["z"], f["N"], f["a"], g["e"], g["z"], g["N"], g["a"], el, eh, E, we, wt, zt)
                moves = np.abs(px - sx) + np.abs(py - sy) > .6 + .3 * k
                if feet is None and wet.any():   # where walkers and their mirror images may be: beside and below all that moves
                    m = cv2.morphologyEx((moves & ~wet & (f["z"] < 60)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                    q = int(150 * scale)
                    m = cv2.dilate(m, np.ones((q, int(55 * scale)), np.uint8), anchor=(int(27 * scale), q - 1))
                    feet = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 6)
            if k > rg or not wet.any():
                if k <= r:                       # a dry place: reflections travel with their surface
                    G1, w1 = np.zeros_like(G), np.zeros((H, W), np.float32)
                    gather(px, py, f["z"], f["N"], f["a"], g["g"], g["z"], g["N"], g["a"], gl, gh, G1, w1, wt * .8, zt)
                    G += G1
                    wg += w1
                continue
            _virtual(T.M, T.f, T.sh, K.M, K.f, K.sh, f["z"], mirror, vx, vy)
            own = (rough | moves) if k <= r else rough
            ax, ay = (px, py) if k <= r else (sx, sy)
            qx = np.where(own, ax, vx)
            qx = (qx if k <= r else np.where(wet, qx, -9.)).astype(np.float32)
            qy = np.where(own, ay, vy).astype(np.float32)
            G1, w1 = np.zeros_like(G), np.zeros((H, W), np.float32)
            gather_near(qx, qy, f["z"], f["N"], f["a"], g["g"], g["z"], g["N"], g["a"], gl, gh, G1, w1, wt * .8, .09, 1. / (1. + .04 * k))
            other = np.where(w1 > 0, G1.mean(-1) / np.maximum(w1, 1e-6), f["g"].mean(-1))
            alike = 1. / (1. + ((tone(other) - g0) / 1.1) ** 4)
            ws = np.where(wet, 1. - feet * (1. - alike), 1.).astype(np.float32)
            under = np.maximum(mine, _under(g["i"] == 2, scale))         # the Reel's own characters and their light move fast
            ws *= np.where(wet, 1. - under * (1. - 1. / (1. + ((tone(other, 4) - g4) / .45) ** 4)), 1.).astype(np.float32)
            G += G1 * ws[..., None]
            wg += w1 * ws
    D /= wd[..., None]
    G /= wg[..., None]
    E /= we[..., None]
    return np.maximum(D[..., :3], 0), np.maximum(G, 0), np.maximum(E, 0), np.clip(D[..., 3:6], 0, 1), D[..., 6:9], np.clip(D[..., 9:], 0, 1)


def velocity(layers):
    """Pixels each point moves per frame (x right, y down), the mean of the way in and the way out."""
    v = layers["v"]
    return np.stack([(-v[..., 2] - v[..., 0]) * .5, (v[..., 3] + v[..., 1]) * .5], -1).astype(np.float32)


# ---------------------------------------------------------------- shutter

@nb.njit(**PAR)
def _shutter(im, vx, vy, z, mx, my, n, out, T):
    H, W, _ = im.shape
    for y in nb.prange(H):
        for x in range(W):
            ux, uy = mx[y // T, x // T], my[y // T, x // T]
            L = np.sqrt(ux * ux + uy * uy)
            if L < .35:
                for c in range(3):
                    out[y, x, c] = im[y, x, c]
                continue
            z0 = z[y, x]
            l0 = np.sqrt(vx[y, x] ** 2 + vy[y, x] ** 2)
            r = (((x * 12.9898 + y * 78.233) % 1.) * 43758.5453) % 1. - .5
            s0 = s1 = s2 = 0.
            ws = 0.
            K = min(n, int(L * 1.6) + 3)
            for k in range(K):
                t = (k + .5 + r * .9) / K - .5
                fx = x + ux * t
                fy = y + uy * t
                ix = min(W - 2, max(0, int(np.floor(fx))))
                iy = min(H - 2, max(0, int(np.floor(fy))))
                a = min(1., max(0., fx - ix))
                b = min(1., max(0., fy - iy))
                jx = min(W - 1, max(0, int(fx + .5)))
                jy = min(H - 1, max(0, int(fy + .5)))
                z1 = z[jy, jx]
                l1 = np.sqrt(vx[jy, jx] ** 2 + vy[jy, jx] ** 2)
                d = abs(t) * L
                near = .04 * min(z0, z1)
                front = min(1., max(0., 1 + (z0 - z1) / near))
                back = min(1., max(0., 1 + (z1 - z0) / near))
                c1 = min(1., max(0., 1. + .5 * l1 - d))
                c0 = min(1., max(0., 1. + .5 * l0 - d))
                w = front * c1 + back * c0 + 1e-3
                g0 = (1 - a) * (1 - b) * w
                g1 = a * (1 - b) * w
                g2 = (1 - a) * b * w
                g3 = a * b * w
                s0 += g0 * im[iy, ix, 0] + g1 * im[iy, ix + 1, 0] + g2 * im[iy + 1, ix, 0] + g3 * im[iy + 1, ix + 1, 0]
                s1 += g0 * im[iy, ix, 1] + g1 * im[iy, ix + 1, 1] + g2 * im[iy + 1, ix, 1] + g3 * im[iy + 1, ix + 1, 1]
                s2 += g0 * im[iy, ix, 2] + g1 * im[iy, ix + 1, 2] + g2 * im[iy + 1, ix, 2] + g3 * im[iy + 1, ix + 1, 2]
                ws += w
            out[y, x, 0] = s0 / ws
            out[y, x, 1] = s1 / ws
            out[y, x, 2] = s2 / ws


def shutter(im, v, z, open_=.5, n=48, T=20):
    """The blur of a shutter that is open for a part of the frame time, along the motion v (pixels per frame)."""
    H, W = z.shape
    vx, vy = np.ascontiguousarray(v[..., 0] * open_, np.float32), np.ascontiguousarray(v[..., 1] * open_, np.float32)
    h, w = (H + T - 1) // T, (W + T - 1) // T
    pv = np.zeros((h * T, w * T, 2), np.float32)
    pv[:H, :W, 0], pv[:H, :W, 1] = vx, vy
    pv = pv.reshape(h, T, w, T, 2).transpose(0, 2, 1, 3, 4).reshape(h, w, -1, 2)
    I, J = np.mgrid[0:h, 0:w]
    m = pv[I, J, (pv ** 2).sum(-1).argmax(-1)]           # the fastest thing in every tile, then in the tiles around it
    M, b = m.copy(), (m ** 2).sum(-1)
    far = min(12, 1 + int(np.ceil(np.sqrt(b.max()) / 2 / T)))        # tiles the fastest thing sweeps over
    for dy in range(-far, far + 1):
        for dx in range(-far, far + 1):
            a = np.roll(m, (dy, dx), (0, 1))
            c = (a ** 2).sum(-1)
            L = np.sqrt(np.maximum(c, 1e-9))
            along, beside = np.abs(a[..., 0] * dx + a[..., 1] * dy) / L * T, np.abs(a[..., 0] * dy - a[..., 1] * dx) / L * T
            u = (c > b) & ((max(abs(dx), abs(dy)) <= 1) | ((along < L / 2 + 1.5 * T) & (beside < 1.5 * T)))
            M[u], b[u] = a[u], c[u]
    im = np.ascontiguousarray(im, np.float32)
    out = np.empty_like(im)
    _shutter(im, vx, vy, np.minimum(z, 1e6).astype(np.float32), M[..., 0].copy(), M[..., 1].copy(), n, out, T)
    return out


# ---------------------------------------------------------------- depth of field

def _disc(r):
    n = int(np.ceil(r))
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    k = np.clip(r + .5 - np.hypot(x, y), 0, 1).astype(np.float32)
    return k / k.sum()


def defocus(im, z, focus, width):
    """What lies clearly behind the focus distance goes soft in small discs, as in a real lens (width: a point's size in
    pixels at the horizon). The subject and everything near its distance stay sharp, and never bleed into the blur."""
    if width < 1.6 or focus <= 0:
        return im
    z = np.maximum(z, .05)
    c = cv2.blur((width * np.maximum(1 - focus / z, 0)).astype(np.float32), (3, 3))
    far = (z > focus * 1.12).astype(np.float32)
    out = im.copy()
    steps = [q * width for q in (.25, .5, .75, 1.0)]
    last, low = im, 0.0
    for q in steps:
        k = _disc(max(q / 2, .5))
        b = cv2.filter2D(im * far[..., None], -1, k, borderType=cv2.BORDER_REPLICATE)
        w = cv2.filter2D(far, -1, k, borderType=cv2.BORDER_REPLICATE)
        b = np.where(w[..., None] > .02, b / np.maximum(w, .02)[..., None], im)
        m = (c > low) & (c <= q + 1e-6) & (far > 0)
        u = ((c - low) / (q - low))[..., None]
        out = np.where(m[..., None], last * (1 - u) + b * u, out)
        last, low = b, q
    return out.astype(np.float32)


# ---------------------------------------------------------------- air, lens, film

def blur(a, s):
    f = max(1, int(s / 2.))
    h, w = a.shape[:2]
    if f > 1:                                            # wide blurs are worked out small
        b = cv2.resize(a, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(b, (0, 0), s / f, borderType=cv2.BORDER_REPLICATE), (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def mist(im, z, s, thick=.0011, glow=(.055, .060, .070), amb=.8):
    """Damp city air: far things pale towards the light around them, bright lamps get a halo."""
    clear = np.exp(-np.where(z > 1e4, 900., z) * thick).astype(np.float32)
    clear = cv2.GaussianBlur(clear, (0, 0), .7)[..., None]     # depth has hard pixel steps where the picture has soft edges
    im = im * clear + (1 - clear) * (blur(im, 70 * s) * .5 + blur(im, 300 * s) * .5 + np.array(glow, np.float32) * amb)
    hot = np.clip(im - 3, 0, 60.)
    return im + blur(hot, 9 * s) * .030 + blur(hot, 34 * s) * .028 + blur(hot, 120 * s) * .016


@nb.njit(**PAR)
def _curve(a, L, lo, hi):
    H, W, _ = a.shape
    N = L.shape[0]
    o = np.empty((H, W, 3), np.float32)
    k = (N - 1) / (hi - lo)
    for y in nb.prange(H):
        for x in range(W):
            f0 = min((np.log2(max(a[y, x, 0], 2. ** lo)) - lo) * k, N - 1.001)
            f1 = min((np.log2(max(a[y, x, 1], 2. ** lo)) - lo) * k, N - 1.001)
            f2 = min((np.log2(max(a[y, x, 2], 2. ** lo)) - lo) * k, N - 1.001)
            i, j, m = int(f0), int(f1), int(f2)
            u, v, w = f0 - i, f1 - j, f2 - m
            for c in range(3):
                o[y, x, c] = (((L[i, j, m, c] * (1 - w) + L[i, j, m + 1, c] * w) * (1 - v)
                               + (L[i, j + 1, m, c] * (1 - w) + L[i, j + 1, m + 1, c] * w) * v) * (1 - u)
                              + ((L[i + 1, j, m, c] * (1 - w) + L[i + 1, j, m + 1, c] * w) * (1 - v)
                                 + (L[i + 1, j + 1, m, c] * (1 - w) + L[i + 1, j + 1, m + 1, c] * w) * v) * u)
    return o


def print_(im, curve, s=.6, bloom=.035, vignette=.20, ev=0., wb=(1, 1, 1), lo=-11., hi=6.5):
    """Scene light -> the picture (0..1): a little lens glow, darker corners, exposure, white balance and the film
    curve (Blender's AgX with this place's colour touches, as a table that covers 2**lo .. 2**hi)."""
    im = im * (1 - bloom) + bloom * (blur(im, 4 * s) * .35 + blur(im, 22 * s) * .35 + blur(im, 95 * s) * .30)
    H, W = im.shape[:2]
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    r = ((X - W / 2) ** 2 + (Y - H / 2) ** 2) / ((W / 2) ** 2 + (H / 2) ** 2)
    im = np.maximum(im, 0) * (1 - vignette * r ** 1.15)[..., None] * np.array(wb, np.float32) * 2 ** ev
    return _curve(np.ascontiguousarray(im, np.float32), curve, lo, hi)


def grain(a, frame, amount=.0075):
    """Fine sensor noise, strongest in the middle tones, different on every frame and the same on every machine."""
    H, W = a.shape[:2]
    rng = np.random.default_rng(1000 + frame)
    L = a[..., :3] @ np.array([.3, .59, .11], np.float32)
    q = rng.standard_normal((H, W, 3), np.float32)
    q = cv2.GaussianBlur(q * .55 + q.mean(-1, keepdims=True) * .95, (0, 0), .55)
    q /= q.std()
    return a + q * (amount * (.45 + 1.1 * np.sqrt(np.clip(L * (1 - L), 0, 1))))[..., None]
