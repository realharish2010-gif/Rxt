"""The world under the hero. python3 hero.py <layer back|mid|front|all> <light morning|midday|evening|night> <cam wide|tall> <width> <samples> <name>"""
from bits import *
sys.path.insert(0, BUDDY_KIT)
layer, light, cam, W, spp, name = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
reset()
import kit, buddy
night = light == 'night'
G = {'back': ('0b5a40', '1b8a62', '5fc296', 'cdeed2'), 'mid': ('06452f', '0c7a52', '35ab79', 'a4e0b4'), 'front': ('064a30', '08653f', '0f8a5a', '55bd8c')}
want = lambda l: layer in (l, 'all')
q = random.Random(4)
tall = cam == 'tall'
# on wide screens the headline stands behind the left-hand hills: they stay low there, so its first letters can be read
low = lambda f, at, wide, by: f if tall else (lambda X, Y: f(X, Y) * (1 - by * np.exp(-((X - at) / wide) ** 4)))
if want('back'):
    f = bumps(21, -30, 30, 24, 44, 17, 2.2, 5.6, 3.5, 7.0, 0.2, keep=lambda X, Y: 0.3 + 0.7 * np.clip((np.abs(X - 0.6) / 13) ** 1.5, 0, 1))
    f = low(f, -17, 10, 0.55)
    _, top = hills(f, (-46, 46, 17, 56), step=0.36, levels=22, n=620, cols=G['back'], bev=0.03, tag='b')
    if night:
        for x, y in [(-13, 19), (16, 21), (0, 26)]:
            l = bpy.data.lights.new('p', 'POINT'); l.energy = 420; l.color = (1, 0.66, 0.3); l.shadow_soft_size = 0.5; o = bpy.data.objects.new('p', l); bpy.context.scene.collection.objects.link(o); o.location = (x, y, 4.5)
    for i in range(34):
        x, y = q.uniform(-26, 26), q.uniform(20, 32); paper_tree(x, y, top(x, y), q.uniform(0.9, 1.6), seed=i, cols=('14805a', '7fd3a5'))
    for x, y, n in ([(-14, 22, 20), (-15.6, 23, 34)] if tall else [(-14, 22, 7), (-15.6, 23, 12)]) + [(16.5, 24, 28), (18, 23, 16), (14.6, 25, 40)]: tower(x, y, top(x, y), n, 0.8, n, 0.16)
if want('mid'):
    f = bumps(5, -19, 19, 6, 17, 15, 1.2, 3.5, 2.4, 4.6, 0.26, keep=lambda X, Y: 0.16 + 0.84 * np.clip((np.abs(X - 0.4) / 9) ** 1.7, 0, 1))
    f = low(f, -8, 6.6, 0.66)
    _, top = hills(f, (-32, 32, 2.5, 20), step=0.24, levels=24, n=700, cols=G['mid'], tag='m')
    for i in range(44):
        x, y = q.uniform(-15, 15), q.uniform(4, 15)
        if abs(x - 0.4) < 2.6 and y < 12: continue
        paper_tree(x, y, top(x, y), q.uniform(0.65, 1.3), seed=i)
    for x, y, n in [(9.6, 7.4, 24), (10.7, 6.7, 13), (8.7, 8.5, 34), (11.9, 7.6, 19), (-10.4, 7.2, 20), (-11.5, 6.4, 31), (-9.5, 8.2, 11), (4.4, 12.5, 14), (5.2, 13, 22)]: tower(x, y, top(x, y), n, 0.5, n)
    if night:
        for x, y in [(-8.6, 5.6), (-11.6, 4.6), (9.0, 5.6), (12.0, 5.4), (4.2, 10.6), (-3, 9), (0.8, 5.5)]:
            l = bpy.data.lights.new('p', 'POINT'); l.energy = 110; l.color = (1, 0.68, 0.32); l.shadow_soft_size = 0.25; o = bpy.data.objects.new('p', l); bpy.context.scene.collection.objects.link(o); o.location = (x, y, top(x, y) + 1.1)
            ball((x, y + 0.1, top(x, y) + 0.7), 0.09, mat('lampglow1', 'ffd07a', 0.3, emit=30), 24); cyl((x, y + 0.1, top(x, y) + 0.33), 0.022, 0.66, mat('blk', '161c19', 0.45), 10, bev=0)
    # a road of coins that runs to the horizon
    for i in range(90):
        t = i / 89; x = 0.5 + 1.5 * math.sin(t * 5.4 + 0.5) * (1 - t * 0.35); y = 2.9 + t * 14.5; coin((x, y, top(x, y) + 0.01 + 0.012 * (i % 2)), (0, 0, i), 0.27, 0.05)
if want('front'):
    f = bumps(9, -14, 14, -6, 3, 12, 0.35, 1.2, 1.9, 4.2, 0.12, keep=lambda X, Y: 0.42 + 0.58 * np.clip((np.abs(X - 0.2) / 7.5) ** 1.5, 0, 1))
    _, top = hills(f, (-26, 26, -13, 5.2), step=0.15, levels=20, n=900, cols=G['front'], tag='f')
    for i in range(30):
        x, y = q.uniform(-13, 13), q.uniform(-3.5, 4.4)
        if abs(x) < 3.0 or (4.2 < x < 8.2 and -1.5 < y < 4) or (-8.6 < x < -4 and -1.5 < y < 3.2): continue
        paper_tree(x, y, top(x, y), q.uniform(0.6, 1.2), seed=i + 60)
    cx, cy = (6.2, 1.4) if not tall else (2.6, 1.9)
    clinic((cx, cy, top(cx, cy)), -0.32, 1.12, 9.0 if night else 1.6 if light == 'evening' else 0.7)
    sx, sy = (-6.2, 0.4) if not tall else (-2.7, 0.2)
    g = film_set((sx, sy, top(sx, sy)), 0.42, 1.0, 16.0 if night else 6.0 if light == 'evening' else 2.4)
    st = buddy.build((0, 0.3, 0.35), 'out', 'up', 'wow', 0.42, 0.0); st['root'].parent = g
    for x, y, n in [(9.3, 0.6, 9), (10.2, 1.6, 16), (-9.8, -0.6, 8), (-10.7, 0.6, 14), (3.4, 3.2, 5)]: tower(x, y, top(x, y), n, 0.42, n)
    for cx2, cy2, a in [(-9.3, -2.2, 0.4), (-3.3, -0.2, -0.6), (3.6, -1.6, 0.5), (9.4, -2.4, -0.3), (-2.9, -0.5, 0.9), (11.2, -1.2, 0.2)]: coin((cx2, cy2, top(cx2, cy2) + 0.2), (1.35, 0, a), 0.22, 0.05)
    # the buddy, waving from in front of the clinic
    b = buddy.build((cx - 2.25, cy - 0.9, top(cx - 2.25, cy - 0.9)), 'idle', 'up', 'happy', 0.52, -0.1)
    if night or light == 'evening':
        for x, y in [(-3.4, 2.2), (3.6, 0.2), (8.4, 0.2), (-8.6, 1.4), (-1.6, 3.6)]:
            z = top(x, y); cyl((x, y, z + 0.55), 0.025, 1.1, mat('blk', '161c19', 0.45), 10, bev=0); ball((x, y, z + 1.16), 0.1, mat('lampglow%d' % night, 'ffd07a', 0.3, emit=30 if night else 8), 24)
            l = bpy.data.lights.new('p', 'POINT'); l.energy = 60 if night else 14; l.color = (1, 0.7, 0.32); l.shadow_soft_size = 0.12; o = bpy.data.objects.new('p', l); bpy.context.scene.collection.objects.link(o); o.location = (x, y - 0.12, z + 1.3)
L = {'morning': (dict(col='ffe0c4', top='9fd6e0', strength=1.15), (62, 0, -60), 5.2, 'ffcf9a', 0.75),
     'midday': (dict(col='f2fbee', top='8fd6e2', strength=1.25), (42, 0, -30), 5.0, 'fff3d8', 0.55),
     'evening': (dict(col='ff9a66', top='7a5fa8', strength=0.95), (66, 0, 62), 5.4, 'ffb266', 0.6),
     'night': (dict(col='2a7078', top='132c55', strength=0.8), (50, 0, 40), 1.3, 'a9cfff', 0.75)}[light]
world(**L[0]); sun(L[1], L[2], L[3], 2)
if tall: H = round(W * 1.45); setup(W, H, spp, 'AgX - Punchy', exposure=L[4]); camera((0, -15.5, 9.6), (0, 6, 1.5), 40)
else: H = round(W * 0.5); setup(W, H, spp, 'AgX - Punchy', exposure=L[4]); camera((0, -14.5, 6.3), (0, 10, 2.45), 30)
shoot(name)
