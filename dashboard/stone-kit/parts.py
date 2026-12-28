"""The other instruments, cut from the same gold. python3 parts.py <coin|dial|loupe|thumb> [test]"""
import caps
from caps import *
from PIL import Image, ImageDraw, ImageFont
def text_mask(word, n, size, font='work/play-big.ttf', dy=0.0):
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, int(n * size)); d.text((n / 2, n * (0.5 + dy)), word, font=f, fill=255, anchor='mm'); return np.asarray(im).astype('float32')[::-1] / 255
def around(n, words, rad, size, font='work/play-ring.ttf', start=90, gap=0.012):
    """words set round a circle, tops outward; words = [(text, centre angle in degrees)]"""
    im = Image.new('L', (n, n), 0); f = ImageFont.truetype(font, int(n * size))
    for w, mid in words:
        adv = [(f.getlength(c) / n + gap) / rad for c in w]; a = math.radians(mid) + sum(adv) / 2
        for c, v in zip(w, adv):
            a -= v / 2; g = Image.new('L', (int(n * size * 2.2),) * 2, 0); ImageDraw.Draw(g).text((g.width / 2, g.height / 2), c, font=f, fill=255, anchor='mm'); g = g.rotate(math.degrees(a) - 90, Image.BICUBIC); x = n / 2 + rad * n * math.cos(a); y = n / 2 - rad * n * math.sin(a); im.paste(255, (int(x - g.width / 2), int(y - g.height / 2)), g); a -= v / 2
    return np.asarray(im).astype('float32')[::-1] / 255
def grid(n): y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; return np.hypot(x, y), np.arctan2(y, x)
def rosette(r, t, fold=24, rings=16, amp=0.03):
    g = np.zeros_like(r)
    for k in (0, 1): g = np.maximum(g, (0.5 + 0.5 * np.cos((r + amp * np.cos(fold * t + k * np.pi)) * 2 * np.pi * rings)) ** 2)
    return g
def coin_face(word, n=2048):
    from PIL import ImageFilter
    r, t = grid(n); T = text_mask(word, n, 0.30, dy=-0.012); soft = np.asarray(Image.fromarray((T * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(3))).astype('float32') / 255
    band = rosette(r, t, 36, 15, 0.022) * ((r > 0.70) & (r < 0.885)); beads = np.clip(1 - ((r - 0.665) / 0.016) ** 2 - (np.abs(((t * 72 / (2 * np.pi)) % 1) - 0.5) / 0.36) ** 2, 0, 1) ** 0.5; rim = np.exp(-((r - 0.955) / 0.045) ** 8)
    field = 0.10 * (0.5 + 0.5 * np.cos(t * 180)) * (r < 0.63)
    H = np.clip(np.maximum.reduce([band * 0.55, beads * 0.7, rim, soft * 0.95, field]), 0, 1).astype('float32'); M = np.clip(np.maximum(T, (r > 0.632).astype('float32')), 0, 1).astype('float32'); return H, M
def disc_face(mat, rad, x, s, parent=None):
    bpy.ops.mesh.primitive_circle_add(vertices=512, radius=rad, fill_type='NGON', location=(x, 0, 0), rotation=(math.pi / 2, 0, math.pi / 2) if s > 0 else (math.pi / 2, 0, -math.pi / 2)); c = bpy.context.object; c.data.materials.append(mat); c.parent = parent; return c
def coin():
    test = 'test' in sys.argv; reset(); pv = link(D.objects.new('pv', None)); u = np.linspace(0, 1, 4096, endpoint=False)[None, :]; ed = np.broadcast_to(np.abs(np.sin(2 * np.pi * 90 * u)) ** 0.6, (8, 4096)).astype('float32')
    (h1, m1), (h2, m2) = coin_face('Post'), [a[::-1, ::-1] for a in coin_face('Wait')]
    E = gold('edge', 'f2cf86', 0.16, from_array(ed, 'ed'), 0.012); A = enamel(from_array(m1, 'm1'), from_array(h1, 'h1'), 0.03, '043324', 'ffdf9f'); B = enamel(from_array(m2.copy(), 'm2'), from_array(h2.copy(), 'h2'), 0.03, '043324', 'ffdf9f')
    h = 0.075; o = lathe('edge', [(-h, 0.985), (-h + 0.015, 1.0), (h - 0.015, 1.0), (h, 0.985)], 720, E); o.parent = pv; disc_face(A, 0.987, h, 1, pv); disc_face(B, 0.987, -h, -1, pv)
    stage(560, 560, 24 if test else 48); camera((0, -9.2, 0.0), (0, 0, 0), 128)
    n = 30
    for i in ([0, 3, 15] if test else range(n)):
        if not test and os.path.exists(OUT + 'coin-%02d.png' % i): continue
        # +x of the coin faces the camera, then it turns head over heels
        pv.rotation_mode = 'QUATERNION'; pv.rotation_quaternion = Quaternion((1, 0, 0), math.radians(-360 * i / n - 9)) @ Quaternion((0, 0, 1), -math.pi / 2); shoot('coin-%02d' % i)
def thumb():
    test = 'test' in sys.argv; reset(); parts = build(); root = rig(parts); root.rotation_euler = Euler((0, 0, math.radians(8)), 'XYZ'); stage(1000, 520, 24 if test else 64); camera((0, -17, 1.2), (0, 0, 0), 118); pose(parts, 0, HOME, 0); shoot('thumb')
def loupe():
    test = 'test' in sys.argv; reset(); P = gold('polish', 'f4d592', 0.07); u = np.linspace(0, 1, 4096, endpoint=False)[None, :]; kn = np.broadcast_to(np.abs(np.sin(2 * np.pi * 110 * u)) ** 0.6, (8, 4096)).astype('float32'); K = gold('knurl', 'f2cf86', 0.16, from_array(kn, 'kn'), 0.014)
    root = link(D.objects.new('r', None)); a = lathe('band', [(-0.11, 1.115), (0.11, 1.115)], 512, K); prof = lambda x0, x1, r0, r1: [(x0, r0), (x0, r1 - 0.02), (x0 + 0.015, r1), (x1 - 0.015, r1), (x1, r1 - 0.02), (x1, r0)]
    b = lathe('rimf', prof(0.10, 0.17, 1.0, 1.13), 512, P); c = lathe('rimb', prof(-0.17, -0.10, 1.0, 1.13), 512, P); i = lathe('in', [(-0.14, 1.0), (0.14, 1.0)], 512, P)
    for o in (a, b, c, i): o.parent = root
    m, nt, bs, out = node_mat('lacquer'); bs.inputs['Base Color'].default_value = lin('04301f'); bs.inputs['Roughness'].default_value = 0.12; bs.inputs['Coat Weight'].default_value = 1
    hd = link(D.objects.new('h', None)); hd.parent = root; hd.rotation_euler = (0, 0, 0)
    for nm, pr, mt in (('neck', [(1.1, 0.0), (1.1, 0.075), (1.32, 0.062), (1.34, 0.11), (1.40, 0.115), (1.42, 0.09)], P), ('grip', [(1.40, 0.10), (1.48, 0.125), (1.75, 0.15), (2.2, 0.165), (2.7, 0.155), (3.0, 0.13), (3.02, 0.12)], m), ('cap', [(3.0, 0.12), (3.0, 0.14), (3.07, 0.145), (3.12, 0.11), (3.15, 0.05), (3.155, 0.0)], P)): o = lathe(nm, pr, 128, mt); o.parent = hd
    hd.rotation_euler = Euler((0, 0, math.radians(-47)), 'XYZ'); hd.rotation_euler = Matrix.Rotation(math.radians(-47), 4, 'X').to_euler() if False else (Matrix.Rotation(math.radians(-47), 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Z')).to_euler()
    root.rotation_euler = (0, 0, -math.pi / 2); stage(1200, 1200, 24 if test else 72); camera((0.9, -22, -0.9), (0.9, 0, -0.9), 150); shoot('loupe')
def dial():
    """three layers seen from straight above: the plate (even light, so it can turn), the fixed bezel, the fixed knob"""
    test = 'test' in sys.argv; n = 1024 if test else 1800; size = 560 if test else 1400
    def top(spp):
        setup(size, size, spp); c = D.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 2.62; o = link(D.objects.new('c', c)); o.location = (12, 0, 0); o.rotation_euler = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler(); bpy.context.scene.camera = o
    # plate
    reset(); r, t = grid(n); q = 0.045
    waves = 0.5 + 0.5 * np.cos(144 * t + 7.0 * np.sin(r * 2 * np.pi * 9)); sun = 0.5 + 0.5 * np.cos(144 * t)
    words = around(n, [('Plan', 180), ('Make', 90), ('Approve', 0), ('Learn', 270)], 0.352, 0.058)
    line = lambda c, w: np.exp(-((r - c) / w) ** 6)
    spokes = np.zeros_like(r)
    for k in range(4): a = math.pi / 4 + k * math.pi / 2; spokes = np.maximum(spokes, (np.abs(np.sin(t - a)) * r < 0.0035) * (np.cos(t - a) > 0) * (r > 0.60) * (r < 0.815))
    ticks = ((np.abs(((t * 120 / (2 * np.pi)) % 1) - 0.5) < 0.12) * (r > 0.86) * (r < 0.90)) + ((np.abs(((t * 24 / (2 * np.pi)) % 1) - 0.5) < 0.05) * (r > 0.845) * (r < 0.915))
    met = np.clip(np.maximum.reduce([words, line(0.83, 0.006), line(0.585, 0.007), line(0.935, 0.012), spokes.astype('float32'), ticks.astype('float32')]), 0, 1).astype('float32')
    hgt = np.clip(np.maximum(met, 0.42 * (waves * (r < 0.585) + sun * 0.6 * ((r >= 0.585) & (r < 0.83)))), 0, 1).astype('float32')
    M = enamel(from_array(met, 'met'), from_array(hgt, 'hgt'), 0.010, '0b6b4b', 'ffe2a8'); disc_face(M, 0.95, 0, 1)
    top(24 if test else 96); sky(None, 0.75, tint='fff6e2'); [box((4, 5 * math.cos(a), 5 * math.sin(a)), (2.4, 2.4), 60, 'fff4dc', (0, 0, 0)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]; shoot('dial-plate')
    # bezel and knob under the studio lights
    for nm in ('bezel', 'knob'):
        reset(); P = gold('polish', 'f4d592', 0.07); u = np.linspace(0, 1, 4096, endpoint=False)[None, :]
        if nm == 'bezel':
            kn = np.broadcast_to(np.abs(np.sin(2 * np.pi * 120 * u)) ** 0.7, (8, 4096)).astype('float32'); K = gold('coin', 'f2cf86', 0.16, from_array(kn, 'kn'), 0.03)
            lathe('a', [(0.0, 0.94), (0.05, 0.955), (0.09, 0.985), (0.10, 1.01), (0.09, 1.03)], 720, P); lathe('b', [(0.09, 1.03), (0.075, 1.04), (0.06, 1.12), (0.045, 1.13)], 720, K); lathe('c', [(0.045, 1.13), (0.065, 1.14), (0.065, 1.165), (0.02, 1.19), (-0.1, 1.195)], 720, P)
        else:
            kn = np.broadcast_to(np.abs(np.sin(2 * np.pi * 45 * u)) ** 0.7, (8, 4096)).astype('float32'); K = gold('coin', 'f2cf86', 0.16, from_array(kn, 'kn'), 0.03)
            lathe('a', [(0.0, 0.30), (0.02, 0.30), (0.03, 0.29), (0.05, 0.285)], 360, P); lathe('b', [(0.05, 0.285), (0.22, 0.245)], 360, K); lathe('c', [(0.22, 0.245), (0.235, 0.235), (0.24, 0.22), (0.225, 0.20), (0.205, 0.12), (0.20, 0.0)], 360, gold('sat', 'f4d592', 0.24))
        top(24 if test else 96); sky('studio_small_09', 0.6, 40, 'f3f1e2'); box((7, -5, 5), (4, 1.6), 420, 'fff1d8', (0, 0, 0)); box((6, 5, 2), (1.4, 5), 260, 'e2fff0', (0, 0, 0)); box((5, 1, -6), (5, 1.4), 140, 'ffdca6', (0, 0, 0)); shoot('dial-' + nm)
if __name__ == '__main__': globals()[sys.argv[1]]()
