"""The capsule: one half engine-turned gold, one half thick emerald glass, a stack of thin minted discs on the axis.
python3 caps.py <name> <w> <h> <spp> <open 0..1> <turn degrees>[,...]"""
from lux import *
FOLD = 12
def engine(w=6144, h=2048):
    """guilloche for the gold half: u is the angle, v runs from the seam to the pole"""
    u = np.linspace(0, 1, w, endpoint=False)[None, :]; v = np.linspace(0, 1, h)[:, None]; tau = 2 * np.pi
    flute = np.abs(np.sin(tau * FOLD * 5 * u)) ** 0.75                                     # fine flutes, seam to pole
    wv = lambda ph: np.sin(tau * FOLD * 5 * u + ph + 4.0 * np.sin(tau * 26 * v))
    knot = np.maximum(np.abs(wv(0)), np.abs(np.sin(tau * FOLD * 5 * u - 4.0 * np.sin(tau * 26 * v)))) ** 0.9
    step = lambda c, k=700: 1 / (1 + np.exp(-np.clip((v - c) * k, -60, 60)))
    belt = step(0.27) * (1 - step(0.40)); cuff = 1 - step(0.09)
    pole = step(0.945)
    g = flute * (1 - belt) + knot * belt; g = g * (1 - pole) + 0.9 * pole; g = g * (1 - cuff) + 0.85 * cuff
    for c, wd in ((0.09, 0.0035), (0.105, 0.002), (0.255, 0.002), (0.27, 0.0035), (0.40, 0.0035), (0.415, 0.002), (0.94, 0.004)): g = g * (1 - np.exp(-((v - c) / wd) ** 4))
    return np.clip(np.broadcast_to(g, (h, w)), 0, 1).astype('float32')
def letters(word='AUTOPILOT', times=3, w=6144, band=0.40):
    """raised gold letters for the enamel ring: u is the angle, v runs toward the seam"""
    from PIL import Image, ImageDraw, ImageFont
    h = round(w * band / 6.2832); S = 3; im = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype('work/play-ring.ttf', int(h * S * 0.74)); cell = w * S / times; adv = [f.getlength(c) for c in word]; gap = h * S * 0.10; tot = sum(adv) + gap * (len(word) - 1); star = h * S * 0.62
    for k in range(times):
        x = k * cell + (cell - star - tot) / 2 + star
        cx, cy = k * cell + star * 0.5, h * S / 2; r = h * S * 0.15
        d.polygon([(cx + (r if i % 2 == 0 else r * 0.34) * math.cos(i * math.pi / 4), cy + (r if i % 2 == 0 else r * 0.34) * math.sin(i * math.pi / 4)) for i in range(8)], fill=255)
        for c, a in zip(word, adv): d.text((x, h * S / 2), c, font=f, fill=255, anchor='lm'); x += a + gap
    return (np.asarray(im.resize((w, h), Image.LANCZOS))[::-1] / 255).astype('float32')
def enamel(img, height=None, depth=0.012, dark='03291c', bright='f6d794'):
    m, nt, b, out = node_mat('enamel'); i = b.inputs; uv = nt.nodes.new('ShaderNodeUVMap'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Cubic'; nt.links.new(uv.outputs[0], t.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = lin(dark); mx.inputs[7].default_value = lin(bright); nt.links.new(t.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], i['Base Color']); nt.links.new(t.outputs[0], i['Metallic'])
    i['Roughness'].default_value = 0.14; i['Coat Weight'].default_value = 0.6; i['Coat Roughness'].default_value = 0.04
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = depth; h = t
    if height is not None: h = nt.nodes.new('ShaderNodeTexImage'); h.image = height; h.interpolation = 'Cubic'; nt.links.new(uv.outputs[0], h.inputs[0])
    nt.links.new(h.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], i['Normal']); return m
def face(n=2048):
    """the minted face of a disc: a rosette of lines, a rim, a small centre"""
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; r = np.hypot(x, y); t = np.arctan2(y, x); g = np.zeros_like(r)
    for k, (amp, ph) in enumerate(((0.085, 0), (0.085, np.pi / FOLD), (0.05, 0.5 * np.pi / FOLD))): g = np.maximum(g, (0.5 + 0.5 * np.cos((r + amp * np.cos(FOLD * t + ph * FOLD) * np.clip((r - 0.2) * 1.6, 0, 1)) * 2 * np.pi * 9)) ** 2)
    g = g * ((r > 0.3) & (r < 0.86)); rim = np.exp(-((r - 0.93) / 0.045) ** 6); hub = np.exp(-((r - 0.24) / 0.035) ** 6); return np.clip(np.maximum.reduce([g * 0.8, rim, hub]), 0, 1).astype('float32')
def arc(cx, r, a0, a1, n=40): return [(cx + r * math.sin(a), r * math.cos(a)) for a in np.linspace(a0, a1, n)]
def build():
    H = from_array(engine(), 'engine'); G = gold('engine', 'f2cf86', 0.16, H, 0.02); P = gold('polish', 'f4d592', 0.07); Q = gold('discs', 'ffe9bd', 0.1); F = gold('mint', 'ffe6b4', 0.2, from_array(face(), 'face'), 0.012)
    R, W, L = 1.0, 0.07, 1.12; q = math.pi / 2
    shell = lambda r, w, l: [(0.0, r)] + [(x, r) for x in np.linspace(0.02, l, 24)] + arc(l, r, 0, q, 48)[1:]
    # gold half points to -x
    a = lathe('gold', [(-x, r) for x, r in shell(R, W, L)], 512, G); inn = lathe('goldin', [(-x, r) for x, r in [(0, R - W)] + [(0.02, R - W), (L, R - W)] + arc(L, R - W, 0, q, 24)[1:]], 128, P); lip = lathe('lip', [(0, R - W), (0, R)], 256, P)
    col = lathe('collar', [(0.0, R - W), (0.0, R - W - 0.03), (0.26, R - W - 0.03), (0.26, R - W), (0.24, R - W + 0.005), (0.0, R - W + 0.005)], 256, P)
    left = link(D.objects.new('L', None)); [setattr(o, 'parent', left) for o in (a, inn, lip, col)]
    global RING
    RING = lathe('ringword', [(-0.92, R + 0.022), (-0.52, R + 0.022)], 512, enamel(from_array(letters(), 'letters'))); RING.parent = left
    for x in (-0.95, -0.52): e = lathe('edge', [(x, R - 0.01), (x, R + 0.026), (x + 0.006, R + 0.034), (x + 0.024, R + 0.034), (x + 0.03, R + 0.026), (x + 0.03, R - 0.01)], 512, P); e.parent = left
    # glass half: outside and inside in one closed skin
    g = [(0.012, R - W)] + [(0.0, R - W + 0.012), (0.0, R - 0.012), (0.012, R)] + [(x, R) for x in np.linspace(0.05, L, 24)] + arc(L, R, 0, q, 64)[1:]
    g += [(x, r) for x, r in arc(L, R - W, 0, q, 64)[1:][::-1]] + [(x, R - W) for x in np.linspace(L, 0.05, 24)]
    gl = lathe('glass', g[:], 256, glass('emerald', '0a9c62', 21)); right = link(D.objects.new('R', None)); gl.parent = right
    ring = lathe('ring', [(0.05, R + 0.001), (0.05, R + 0.014), (0.105, R + 0.014), (0.105, R + 0.001)], 256, P); ring.parent = right
    # the discs and their spindle
    discs = []
    for i in range(7):
        r, t = 0.8, 0.06; o = lathe('disc%d' % i, [(-t / 2, 0.12), (-t / 2, r - 0.02), (-t / 2 + 0.02, r), (t / 2 - 0.02, r), (t / 2, r - 0.02), (t / 2, 0.12)], 256, Q)
        for s in (-1, 1):
            bpy.ops.mesh.primitive_circle_add(vertices=256, radius=r - 0.018, fill_type='NGON', location=(s * (t / 2 + 0.0015), 0, 0), rotation=(0, s * math.pi / 2, 0)); c = bpy.context.object; c.data.materials.append(F); c.parent = o
        discs.append(o)
    pin = lathe('pin', [(-3.4, 0.0), (-3.4, 0.055), (3.4, 0.055), (3.4, 0.0)], 48, P)
    return left, right, discs, pin
ease = lambda t: t * t * t * (t * (6 * t - 15) + 10)
def pose(parts, o, turn, disc=0):
    left, right, discs, pin = parts; e = ease(o); s = 1.72 * e; tr = math.radians(turn)
    left.location.x = -s; right.location.x = s; left.rotation_euler.x = 0; RING.rotation_euler.x = tr
    n = len(discs)
    for i, d in enumerate(discs):
        k = i - (n - 1) / 2; closed = 0.6 + k * 0.125; opened = k * 0.46; d.location.x = closed * (1 - e) + opened * e; d.rotation_euler.x = math.radians(disc) * (1 if i % 2 else -1)
    pin.scale.x = 0.5 + 0.5 * e if False else 1; pin.scale = ((0.3 + 0.5 * e), 1, 1)
def stage(w, h, spp, o=0.0, **k):
    setup(w, h, spp, **k); sky('studio_small_09', 0.4, 40, 'dff0e6')
    panel((3.5, 7, 1.5), (9, 7), 3.4, 'd8ffe9', (0, 0, 0), 1.6)
    box((3.2, -3.5, 5.5), (3.5, 1.2), 420, 'fff0cf', (1.2, 0, 0.6))
    box((-7.5, -7, 2.5), (3.2, 3.2), 620, 'fff2d6', (0.2, 0, 0))
    box((-3, -5, 6.5), (7, 1.6), 900, 'fff1d8', (0, 0, 0)); box((6.5, -2, 3), (1.2, 7), 520, 'e9fff4', (0.5, 0, 0)); box((-7, -1, -1), (1, 6), 260, 'ffd79a', (0, 0, 0)); box((1.5, 6, 2.5), (8, 3), 700, 'c9ffe6', (0.5, 0, 0)); box((0, -6, -5), (8, 2), 120, 'bfe8d2', (0, 0, 0))
def rig(parts, o=0.0):
    root = link(D.objects.new('root', None))
    for p in (parts[0], parts[1], parts[3], *parts[2]): p.parent = root
    root.rotation_euler = Euler((0, math.radians(-22), math.radians(33)), 'XYZ'); return root
def view(o): e = ease(o); camera((0, -(17 + 3.6 * e), 0.6), (0, 0, 0), 70)
K = 30
def frames(kind):
    if kind == 'still': return [('closed', 0, HOME, 0), ('open', 1, HOME, 90)]
    if kind == 'ring': return [('ring-%02d' % i, 0, HOME + 3 * i, 0) for i in range(40)]
    return [('part-%02d' % i, i / (K - 1), HOME, 90 * ease(i / (K - 1))) for i in range(K)]
HOME = -18
if __name__ == '__main__':
    reset(); parts = build(); rig(parts)
    if sys.argv[1] == 'seq':
        W, H, spp = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); stage(W, H, spp); view(0); tag = sys.argv[6] if len(sys.argv) > 6 else 'cap'
        for kind in sys.argv[5].split(','):
            if len(sys.argv) > 7:
                r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, sys.argv[7].split(','))
            for n, o, t, d in frames(kind):
                if os.path.exists(OUT + tag + '-' + n + '.png'): continue
                bpy.data.objects.remove(bpy.context.scene.camera); view(o); pose(parts, o, t, d); shoot(tag + '-' + n)
    else:
        name, w, h, spp, o = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); stage(w, h, spp); view(o); pose(parts, o, float(sys.argv[6]), 90 * ease(o)); shoot(name)
