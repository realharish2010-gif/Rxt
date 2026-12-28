"""Small sprites. python3 items.py <which> ..."""
from bits import *
sys.path.insert(0, BUDDY_KIT)
R90 = math.radians(90)
def studio(strength=1.0): world(hdri=[LIB + 'skies/' + f for f in os.listdir(LIB + 'skies') if 'photostudio' in f][0], strength=strength, rot=math.radians(20))
def big_coin(t=0.16, r=1.0, sym='Rx', m=None):
    """A thick gold coin with a raised rim, a ring of beads, and the mark on both faces. Lies in the xz plane, faces -y."""
    g = m or gold(); d = gold_dark(); p = []
    prof = [(0.0001, -t / 2), (0.80 * r, -t / 2), (0.83 * r, -t * .62), (0.95 * r, -t * .62), (r, -t * .45), (r, t * .45), (0.95 * r, t * .62), (0.83 * r, t * .62), (0.80 * r, t / 2), (0.0001, t / 2)]
    c = lathe(prof, g, seg=240); c.rotation_euler = (R90, 0, 0); p.append(c)
    for k in range(120):
        a = k / 120 * 2 * math.pi; n = cube((math.cos(a) * r, 0, math.sin(a) * r), (0.018, t * 0.8, 0.02), g, 0, (0, -a, 0)); p.append(n)
    for s in (-1, 1):
        for k in range(48):
            a = k / 48 * 2 * math.pi; p.append(ball((math.cos(a) * 0.72 * r, s * t / 2, math.sin(a) * 0.72 * r), (0.022, 0.014, 0.022), g, 12))
        tx = text(sym, 0.86 * r if len(sym) < 3 else 0.6 * r, d if m is None else g, 0.03, 0.012, (0, s * t / 2, -0.02), (R90, 0, 0 if s < 0 else math.pi), PUB_FONT); p.append(tx)
    return group(p)
w = sys.argv[1]; reset()
if w == 'coin':      # 24 frames of a full turn; the pocket money of the whole site
    studio(1.1); area((3, -6, 5), (0, 0, 0), 420, 'fff0cf', 3); c = big_coin(); setup(192, 192, 24, 'AgX - Punchy', exposure=0.5); camera((0, -12, 1.6), (0, 0, 0), 178)
    for i in range(24): c.rotation_euler = (math.radians(-8), 0, math.radians(i * 15)); shoot('coin-%02d' % i)
if w == 'sun':
    studio(1.2); area((3, -6, 5), (0, 0, 0), 700, 'ffe2a0', 3); area((-4, -5, -3), (0, 0, 0), 300, 'ffb05a', 4); c = big_coin(0.2, 1.0, 'IST'); c.rotation_euler = (math.radians(-6), 0, math.radians(14))
    setup(420, 420, 48, 'AgX - Punchy', exposure=0.8); camera((0, -12, 0), (0, 0, 0), 185); shoot('sun')
if w == 'moon':
    studio(0.55); area((4, -5, 5), (0, 0, 0), 620, 'dff0ff', 1.6); m = mat('silver', 'dfe9ea', 0.26, 1.0, bump=0.12, scale=5); c = big_coin(0.2, 1.0, 'IST', m); c.rotation_euler = (math.radians(-6), 0, math.radians(14))
    setup(420, 420, 48, 'AgX - Punchy', exposure=0.5); camera((0, -12, 0), (0, 0, 0), 185); shoot('moon')
if w == 'cloud':
    # a cloud in the same language as the hills: sheets of white card with a gold rim, stacked toward you
    i = int(sys.argv[2]); q = random.Random(5 + i * 13); n = [7, 9, 5, 8][i]; half = [2.6, 3.2, 1.9, 2.9][i]; blobs = []
    for k in range(n):
        u = k / (n - 1) * 2 - 1; r = (1 - abs(u) ** 1.8) * 0.72 + 0.42; blobs.append((u * half + q.uniform(-.15, .15), r * 0.55 * q.uniform(0.7, 1.15), r * q.uniform(0.85, 1.1)))
    def h(X, Y):
        Z = np.full_like(X, -9.0)
        for bx, by, r in blobs: Z = np.maximum(Z, 1.15 * (1 - np.sqrt((X - bx) ** 2 + (Y - by) ** 2) / r) + 0.02)
        soft = np.zeros_like(X)
        for bx, by, r in blobs: soft += np.exp(-((X - bx) ** 2 + (Y - by) ** 2) / (r * r * 0.5))
        Z = np.where(Z > 0, 0.55 * np.minimum(1, Z) + 0.34 * np.minimum(1.4, soft), Z)
        base = -0.12 + 0.05 * np.sin(X * 2.1 + i); Z = np.where(Y < base, -9, np.minimum(Z, (Y - base) * 1.6 + 0.02)); return Z
    objs, _ = hills(h, (-half - 1.6, half + 1.6, -1.2, 2.2), step=0.15, levels=6, cols=('cfe3e6', 'e6f1ee', 'f8f7ee', 'fffdf4'), n=520, bev=0.032, tag='cl')
    world(col='dfeef2', top='ffffff', strength=0.9); area((-5, 7, 7), (0, 0.5, 0), 1100, 'fff3dc', 2.5)
    setup(900, 460, 32, 'AgX - Punchy', exposure=1.15); cam = camera((0, 0.62, 20), (0, 0.62, 0), [100, 84, 128, 92][i]); cam.rotation_euler = (0, 0, 0); shoot('cloud-%d' % i)
if w == 'chute':
    # a paper parachute with gold ribs: the Reel hangs from its strings
    studio(1.0); area((4, -6, 6), (0, 0, 0), 520, 'fff2da', 4); n = 12; cols = [mat('ch_a', '0b7a50', 0.5, sheen=0.3), mat('ch_b', 'f6eeda', 0.6, sheen=0.3)]
    for k in range(n):
        v = []; f = []; a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; U, V = 14, 18
        for j in range(V + 1):
            ph = j / V * math.radians(82)
            for u in range(U + 1):
                s = u / U; a = a0 + (a1 - a0) * s; bulge = 1 + 0.07 * math.sin(math.pi * s) * math.sin(ph); r = 1.5 * math.sin(ph) * bulge; v.append((r * math.cos(a), r * math.sin(a), 1.12 * math.cos(ph) * bulge + (0.08 * math.sin(math.pi * s) if j == V else 0)))
        for j in range(V):
            for u in range(U): b = j * (U + 1) + u; f.append((b, b + 1, b + U + 2, b + U + 1))
        me = bpy.data.meshes.new('ch'); me.from_pydata(v, [], f); me.update(); me.materials.append(cols[k % 2])
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new('ch', me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = 0.02
        tube([(1.51 * math.sin(p) * math.cos(a0), 1.51 * math.sin(p) * math.sin(a0), 1.13 * math.cos(p)) for p in np.linspace(0.02, math.radians(82), 9)], 0.013, gold_satin())
        e = (1.5 * math.sin(math.radians(82)) * math.cos(a0), 1.5 * math.sin(math.radians(82)) * math.sin(a0), 1.12 * math.cos(math.radians(82)))
        side = 1 if math.cos(a0) > 0 else -1; tube([e, (0.72 * side, 0, -1.62)], 0.007, mat('string', 'f6e6bd', 0.6))
    ball((0, 0, 1.15), 0.07, gold(), 32)
    setup(520, 480, 48, 'AgX - Punchy', exposure=0.45); camera((0, -14, 0.2), (0, 0, -0.22), 150); shoot('chute')
