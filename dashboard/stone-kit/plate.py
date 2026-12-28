"""The enamel plate of the dial, drawn flat so it can turn under a light that stays put."""
import numpy as np, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
N = 2800; y, x = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]; y = -y; x, y = x * 1.0, y * 1.0; r = np.hypot(x, y); t = np.arctan2(y, x)
h = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
mix = lambda a, b, k: a + (b - a) * k[..., None]
# guilloche under the enamel: a rosette in the middle, a barleycorn sunburst outside
ph = 9 * np.sin(r * 2 * np.pi * 5.5); ros = np.maximum((0.5 + 0.5 * np.cos(72 * t + ph)) ** 2, (0.5 + 0.5 * np.cos(72 * t - ph)) ** 2) * np.clip((r - 0.13) / 0.1, 0, 1)
bar = (0.5 + 0.5 * np.cos(240 * t + 1.6 * np.sin(r * 2 * np.pi * 34))) ** 1.4
g = np.where(r < 0.47, ros, bar * 0.75)
depth = np.where(r < 0.47, 0.35 + 0.65 * np.exp(-((r - 0.33) / 0.13) ** 2), 0.30 + 0.70 * np.exp(-((r - 0.66) / 0.16) ** 2))
col = mix(np.broadcast_to(h('021a12'), (N, N, 3)), h('0b5a40'), depth); col = mix(col, h('2c9a70'), g * depth * 0.62); col = col * (1 - 0.35 * np.clip((r - 0.8) / 0.15, 0, 1))[..., None]
line = lambda c, w: np.clip(1.5 - np.abs(r - c) / w * 1.5, 0, 1)
met = np.maximum.reduce([line(0.475, 0.0035), line(0.488, 0.0016), line(0.845, 0.0035), line(0.832, 0.0016), line(0.935, 0.004)])
def tick(n, w, a, b): return np.clip(1.2 - np.abs((((t * n / (2 * np.pi)) + 0.5) % 1) - 0.5) * (2 * np.pi / n) * r / w, 0, 1) * ((r > a) & (r < b))
met = np.maximum.reduce([met, tick(120, 0.0014, 0.862, 0.888), tick(24, 0.0028, 0.862, 0.915)])
for k in range(4):   # a small diamond where the quarters meet
    a = math.pi / 4 + k * math.pi / 2; u = x * math.cos(a) + y * math.sin(a); v = -x * math.sin(a) + y * math.cos(a); met = np.maximum(met, np.clip((0.030 - (np.abs(u - 0.66) * 0.42 + np.abs(v) * 1.5)) * 400, 0, 1)); met = np.maximum(met, np.clip(1.5 - np.abs(v) / 0.0014, 0, 1) * (((u > 0.50) & (u < 0.60)) | ((u > 0.72) & (u < 0.82))))
im = Image.new('L', (N, N), 0); f = ImageFont.truetype('work/play-word.ttf', int(N * 0.049))
for w, deg in (('Plan', 0), ('Make', -90), ('Approve', 180), ('Learn', 90)):
    L = Image.new('L', (N, N), 0); ImageDraw.Draw(L).text((N * (0.5 + 0.66 / 2), N / 2), w, font=f, fill=255, anchor='mm'); im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(L.rotate(deg, Image.BICUBIC, center=(N / 2, N / 2)))))
met = np.maximum(met, np.asarray(im) / 255)
shade = np.asarray(Image.fromarray((met * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(5))).astype(float) / 255; col = col * (1 - 0.45 * shade)[..., None]
col = mix(col, h('f0d596'), met); a = np.clip((0.95 - r) * N / 2, 0, 1)
Image.fromarray((np.dstack([np.clip(col, 0, 1), a]) * 255).astype('uint8'), 'RGBA').resize((1400, 1400), Image.LANCZOS).save('out/plate.png')
