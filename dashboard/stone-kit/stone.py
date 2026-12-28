"""Malachite: growth rings around a few seeds, warped, coloured by a one-dimensional table of uneven bands.
python3 stone.py <name> <w> <h> <seed> <scale> [n seeds]  -> out/<name>-col.png, -rough.png, -vein.png, -field.npy"""
import sys, numpy as np
from PIL import Image
def smooth1(n, k, r):                                   # smooth random curve
    x = r.random(n); g = np.exp(-(np.arange(-3 * k, 3 * k + 1) / k) ** 2 / 2); return np.convolve(np.r_[x, x, x], g / g.sum(), 'same')[n:2 * n]
def vnoise(X, Y, r, octs=5, f=1.0, gain=0.5):
    out = np.zeros_like(X); a = 1.0
    for o in range(octs):
        G = r.random((66, 66)); G[-1] = G[0]; G[:, -1] = G[:, 0]
        x = (X * f) % 65; y = (Y * f) % 65; i = x.astype(int); j = y.astype(int); u = x - i; v = y - j; u = u * u * u * (u * (6 * u - 15) + 10); v = v * v * v * (v * (6 * v - 15) + 10)
        out += a * ((G[j, i] * (1 - u) + G[j, i + 1] * u) * (1 - v) + (G[j + 1, i] * (1 - u) + G[j + 1, i + 1] * u) * v - 0.5); f *= 2.03; a *= gain
    return out
def field(w, h, seed, scale=1.0, n=9):
    r = np.random.default_rng(seed); X, Y = np.meshgrid(np.linspace(0, w / h, w), np.linspace(0, 1, h)); X, Y = X * scale, Y * scale
    wx = vnoise(X + 3, Y + 7, r, 4, 1.7) * 0.5; wy = vnoise(X + 11, Y + 2, r, 4, 1.7) * 0.5
    XX, YY = X + wx * 0.55, Y + wy * 0.55; D = None; k = 13.0; A = 0
    for i in range(n):
        cx, cy = r.uniform(-0.15, w / h + 0.15) * scale, r.uniform(-0.15, 1.15) * scale; ex = r.uniform(0.7, 1.35); an = r.uniform(0, 3.14); off = r.uniform(-0.18, 0.18) * scale
        dx, dy = XX - cx, YY - cy; u = dx * np.cos(an) + dy * np.sin(an); v = -dx * np.sin(an) + dy * np.cos(an)
        d = np.sqrt((u * ex) ** 2 + (v / ex) ** 2) + off; A = A + np.exp(-k * d)
    D = -np.log(A) / k
    return D + vnoise(X * 1.3, Y * 1.3, r, 6, 6.0, 0.55) * 0.018, r
PAL = [(0.0, '#021a13'), (0.18, '#04271c'), (0.38, '#083d2c'), (0.56, '#0f5a41'), (0.72, '#1d7a5a'), (0.86, '#4aa17e'), (1.0, '#a3d2b6')]
JADE = [(0.0, '#a9c0ae'), (0.16, '#bccfbd'), (0.4, '#cddac9'), (0.7, '#dbe4d5'), (0.9, '#e4eadc'), (1.0, '#eef1e5')]
IVORY = [(0.0, '#d3c6a8'), (0.16, '#dfd4bb'), (0.4, '#e6ddc8'), (0.7, '#ece5d5'), (0.9, '#f1ecdf'), (1.0, '#f6f3ea')]
PALS = {'malachite': PAL, 'jade': JADE, 'ivory': IVORY}
def lut(vals, pal=PAL):
    p = np.array([a for a, _ in pal]); c = np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for _, h in pal]); return np.stack([np.interp(vals, p, c[:, k]) for k in range(3)], -1)
def bands(D, r, n=8192, rng=(-0.4, 1.8), fine=26):
    """uneven bands: wide soft tones with fine dark and pale lines on top"""
    a = smooth1(n, 90, r); b = smooth1(n, fine, r); c = smooth1(n, 7, r)
    t = (a - a.min()) / np.ptp(a) * 0.62 + (b - b.min()) / np.ptp(b) * 0.3 + (c - c.min()) / np.ptp(c) * 0.2
    t = (t - np.percentile(t, 2)) / (np.percentile(t, 98.5) - np.percentile(t, 2)); t = np.clip(t, 0, 1) ** 1.35
    pos = np.clip((D - rng[0]) / (rng[1] - rng[0]), 0, 1) * (n - 1); i = pos.astype(int); f = pos - i; j = np.minimum(i + 1, n - 1)
    return t[i] * (1 - f) + t[j] * f
if __name__ == '__main__':
    name, w, h, seed, scale = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); n = int(sys.argv[6]) if len(sys.argv) > 6 else 9
    D, r = field(w, h, seed, scale, n); T = bands(D, r); g = vnoise(np.linspace(0, 90, w)[None, :].repeat(h, 0), np.linspace(0, 90 * h / w, h)[:, None].repeat(w, 1), r, 4, 1.0) * 0.05
    pal = sys.argv[7] if len(sys.argv) > 7 else 'malachite'; C = lut(np.clip(T + g, 0, 1), PALS[pal])
    gy, gx = np.gradient(D); m = np.hypot(gx, gy) + 1e-9; silk = ((gx * -0.55 + gy * -0.83) / m) * vnoise(np.linspace(0, 7, w)[None, :].repeat(h, 0), np.linspace(0, 7 * h / w, h)[:, None].repeat(w, 1), r, 2, 1.0); C = C * (1 + (0.34 if pal == 'malachite' else 0.06) * silk[..., None])   # the silky sheen across the bands
    Image.fromarray((np.clip(C, 0, 1) * 255).astype('uint8')).save(f'out/{name}-col.png')
    Image.fromarray((np.clip(0.2 + T * 0.25, 0, 1) * 255).astype('uint8')).save(f'out/{name}-rough.png'); np.save(f'out/{name}-field.npy', D.astype('float32'))
