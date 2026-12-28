"""The desk at night, seen from above. python3 desk.py <dim|lit> <width> <samples>"""
from bits import *
sys.path.insert(0, BUDDY_KIT)
R90 = math.radians(90); mode, W, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); reset(12); import kit, buddy; g = gold(); br = gold_satin(); q = random.Random(8)
em = mat('enamel', '0a6b47', 0.16, coat=1.0); cream = mat('enamel_c', 'f7efd9', 0.4); inkm = mat('ink2', '0b2a1e', 0.5)
# desk top: green leather in a walnut frame, stitched with gold
cube((0, 0, -0.1), (18, 11, 0.16), mat('walnut', '4a2413', 0.42, coat=0.5, noise=0.5, scale=1.4, col2='2c1409', bump=0.12), 0.04)
cube((0, 0, 0.0), (16.2, 9.4, 0.06), mat('leather', '0d5a40', 0.55, bump=0.35, scale=26, noise=0.16), 0.04)
for sx in (-1, 1):
    tube([(sx * 7.85, -4.4, 0.035), (sx * 7.85, 4.4, 0.035)], 0.018, br); tube([(-7.85, sx * 4.4, 0.035), (7.85, sx * 4.4, 0.035)], 0.018, br)
def veil():
    m = mat('lens', 'e8fff6', 0.02, spec=1.0); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.12; return m
def card(x, y, w, h, m, rz, z=0.05, t=0.03): return cube((x, y, z), (w, h, t), m, 0.012, (0, 0, rz))
# 1 dose: a blister strip with three pills, one popped open
def blister(x, y, rz):
    p = [cube((0, 0, 0.03), (3.0, 1.35, 0.05), mat('foil', 'cfd8d6', 0.22, 1.0, bump=0.25, scale=22), 0.02)]
    for i in range(3):
        cx = -0.95 + i * 0.95
        a = lathe([(0.0001, -0.34), (0.12, -0.32), (0.2, -0.24), (0.225, -0.14), (0.225, 0.02)], g, (cx, 0, 0.2), (R90, 0, 0)); b = lathe([(0.24, -0.04), (0.24, 0.14), (0.21, 0.25), (0.12, 0.33), (0.0001, 0.35)], emerald(), (cx, 0, 0.2), (-R90 * -1, 0, 0)); p += [a, b]
        rim = torus((cx, 0, 0.06), 0.36, 0.035, mat('foil', 'cfd8d6', 0.22, 1.0, bump=0.25, scale=22)); rim.scale = (0.92, 1.36, 1); p.append(rim)
    return group(p, (x, y, 0.03), (0, 0, rz))
blister(-5.75, 0.35, 0.14)
# 2 interval: a pocket watch
def watch(x, y, rz):
    p = [cyl((0, 0, 0.16), 1.12, 0.3, g, 160, bev=0.07), cyl((0, 0, 0.315), 0.98, 0.03, cream, 160, bev=0.0), torus((0, 0, 0.31), 1.02, 0.055, g)]
    for k in range(60): a = k / 60 * 6.283; L = 0.14 if k % 5 == 0 else 0.06; p.append(cube((math.sin(a) * 0.86, math.cos(a) * 0.86, 0.335), (0.018 if k % 5 else 0.034, L, 0.01), inkm, 0, (0, 0, -a)))
    for a, L, w in ((math.radians(75), 0.5, 0.06), (math.radians(180), 0.74, 0.042)): p.append(cube((math.sin(a) * L / 2, math.cos(a) * L / 2, 0.36), (w, L, 0.02), inkm, 0.008, (0, 0, -a)))
    p.append(cyl((0, 0, 0.38), 0.06, 0.05, br, 32)); p.append(cyl((0, 1.24, 0.17), 0.13, 0.22, g, 32, (R90, 0, 0), 0.03)); p.append(torus((0, 1.55, 0.17), 0.22, 0.035, br))
    return group(p, (x, y, 0.03), (0, 0, rz))
watch(-2.35, 0.25, -0.2)
c0 = Vector((-2.02, 1.85, 0.12))
for k in range(26): a = k * 0.13; o = torus((c0.x + k * 0.13, c0.y + math.sin(k * 0.5) * 0.18 - k * 0.012, 0.1), 0.085, 0.02, br, (R90 if k % 2 else 0.2, 0, 0.4)); o.scale = (1.3, 1, 1)
# 3 slots: three cards, morning, midday, evening, each a paper sun over paper hills
def slot(x, y, rz, sky, sunc, sy, hills_):
    p = [cube((0, 0, 0.05), (1.5, 2.0, 0.05), mat('sl' + sky, sky, 0.7), 0.02)]; p.append(cyl((0.12, sy, 0.1), 0.34, 0.05, mat('sn' + sunc, sunc, 0.35, 1.0 if sunc != 'dfe9ea' else 1.0), 64, bev=0.01))
    for i, (h, c) in enumerate(hills_): 
        pts = [(-0.75, -1.0)] + [(xx, h + 0.16 * math.sin(xx * 3 + i * 2)) for xx in np.linspace(-0.75, 0.75, 20)] + [(0.75, -1.0)]; p.append(sheet([pts], 0.09 + i * 0.05, 0.05, gilt('gl' + c, c), 0.01))
    return group(p, (x, y, 0.03), (0, 0, rz))
slot(0.1, 1.55, 0.14, '9fd9d6', 'f2c94c', 0.15, [(-0.1, '1b8a62'), (-0.45, '0c6a48')]); slot(1.35, 1.25, -0.04, '4fb7d3', 'ffd24a', 0.55, [(-0.2, '35ab79'), (-0.5, '0c7a52')]); slot(2.55, 1.5, -0.2, 'e07a5a', 'ffb347', -0.12, [(-0.2, '5b3a6e'), (-0.5, '0a3d3a')])
# 4 review: a page of figures under a magnifier
card(-5.5, -2.55, 2.75, 3.3, mat('page', 'f6f0df', 0.8), -0.12)
pg = group([cube((-0.95 + i * 0.42, -1.2 + h / 2, 0.075), (0.26, h, 0.03), mat('bar%d' % (i % 2), ['0c7a52', 'e8b23c'][i % 2], 0.5), 0.008) for i, h in enumerate([0.5, 0.9, 0.7, 1.4, 1.9])] + [cube((0, 1.5 - i * 0.2, 0.068), (2.1 - (i % 3) * 0.4, 0.05, 0.012), mat('rule', '9aa89c', 0.7), 0) for i in range(4)], (-5.5, -2.6, 0.0), (0, 0, -0.12), 0.92)
torus((-4.85, -2.15, 0.42), 0.92, 0.09, g); cyl((-4.85, -2.15, 0.42), 0.86, 0.05, veil(), 96, bev=0.0); cyl((-3.68, -3.45, 0.4), 0.11, 1.7, mat('wood', '6b3318', 0.35, coat=0.8), 32, (R90, 0, math.radians(41.5)), 0.03); cyl((-4.22, -2.85, 0.41), 0.12, 0.25, br, 32, (R90, 0, math.radians(41.5)), 0.02)
# 5 record: an open ledger with a pen, a stamp beside it
for s in (-1, 1): 
    for i in range(5): card(-0.1 + s * 1.38, -2.5, 2.7 - i * 0.02, 3.5 - i * 0.02, mat('leaf', 'f4ecd6', 0.8), 0.06 * 0, 0.05 + i * 0.035, 0.03)
cube((-0.1, -2.5, 0.03), (5.7, 3.72, 0.05), mat('cover', '7a2230', 0.5, bump=0.2, scale=30), 0.03)
for s in (-1, 1):
    for i in range(11): cube((-0.1 + s * 1.38, -1.05 - i * 0.28, 0.215), (2.3, 0.014, 0.006), mat('rule2', 'b9c7b8', 0.8), 0)
    for i in range(6): cube((-0.1 + s * 1.38 - 0.55 + q.uniform(-.1, .1), -1.0 - i * 0.28, 0.217), (1.0 + q.uniform(-.3, .3), 0.06, 0.006), inkm, 0)
pen = group([lathe([(0.0001, 0), (0.02, 0.03), (0.09, 0.4), (0.1, 0.45), (0.12, 0.5), (0.13, 1.6), (0.12, 2.3), (0.07, 2.5), (0.0001, 2.52)], emerald()), lathe([(0.123, 0.48), (0.135, 0.5), (0.135, 0.58), (0.123, 0.6)], g), lathe([(0.133, 1.5), (0.14, 1.52), (0.14, 1.6), (0.133, 1.62)], g), lathe([(0.0001, -0.06), (0.012, 0), (0.05, 0.16), (0.092, 0.4), (0.0001, 0.41)], g)], (0.55, -3.2, 0.36), (math.radians(82), 0, math.radians(-38)))
st = group([cyl((0, 0, 0.1), 0.5, 0.2, mat('rubber', '16241d', 0.5), 64), cyl((0, 0, 0.26), 0.52, 0.14, br, 64, bev=0.03), lathe([(0.2, 0.3), (0.16, 0.5), (0.14, 0.9), (0.3, 1.15), (0.34, 1.35), (0.22, 1.52), (0.0001, 1.56)], mat('wood', '6b3318', 0.35, coat=0.8))], (3.3, -3.5, 0.03)); torus((3.25, -1.9, 0.05), 0.46, 0.03, mat('stamp', 'c8462f', 0.7)); text('RXT', 0.34, mat('stamp', 'c8462f', 0.7), 0.004, 0.001, (3.25, -1.9, 0.05), (0, 0, 0.2), PUB_FONT)
# loose change and the buddy, asleep on the job when the lamp is off
for x, y in [(-7.3, -0.75), (-3.95, -0.75), (-3.6, -0.45), (0.9, -0.2), (7.25, 3.9), (6.9, 3.6), (7.3, -3.9), (6.7, -4.0), (3.4, 3.6), (-7.35, 3.95)]: coin((x, y, 0.05), (0, 0, q.random() * 6), 0.3, 0.07)
for i in range(6): coin((3.2 + q.uniform(-.03, .03), -0.35 + q.uniform(-.03, .03), 0.05 + i * 0.085), (0, 0, i), 0.32, 0.075)
S = setup(W, round(W * 0.6), spp, 'AgX - Punchy', exposure=0.0, clear=False, bounces=8)
camera((0, -4.2, 26), (0, -0.12, 0), 58)
if mode == 'dim': world(col='1d4a63', top='14304a', strength=0.9); area((-7, 6, 8), (0, 0, 0), 700, '7fb2ff', 6); area((8, -4, 9), (0, 0, 0), 260, '5f7fd0', 6)
else: world(hdri=[LIB + 'skies/' + f for f in os.listdir(LIB + 'skies') if 'photostudio' in f][0], strength=0.55, rot=0.4); area((2, 3, 13), (0, 0, 0), 2100, 'ffd9a0', 5); area((-8, 5, 7), (0, 0, 0), 420, 'fff2da', 3)
shoot('desk-' + mode)
