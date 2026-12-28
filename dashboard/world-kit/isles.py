"""Four floating paper islands, one for each step. python3 isles.py <plan|make|approve|learn|stamp> <width> <samples>"""
from bits import *
sys.path.insert(0, BUDDY_KIT)
R90 = math.radians(90); which, W, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); reset(5); import kit, buddy; g = gold(); br = gold_satin(); cream = mat('cream', 'f7efd9', 0.6); inkm = mat('inkm', '0b2a1e', 0.5); em = emerald(); em.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('00573a')

def isle(cols, r=3.1, seed=1, ups=3, downs=10):
    q = random.Random(seed); H = [(n, q.uniform(0.02, 0.075), q.uniform(0, 6.28)) for n in (2, 3, 5, 7)]
    ring = lambda R, w=1.0: [(math.cos(a) * R * (1 + w * sum(A * math.cos(n * a + p) for n, A, p in H)), math.sin(a) * R * 0.82 * (1 + w * sum(A * math.cos(n * a + p) for n, A, p in H))) for a in np.linspace(0, 6.2832, 200, endpoint=False)]
    for k in range(downs):       # below: every sheet a little smaller, so it hangs in the air
        f = 1 - (k / downs) ** 1.35 * 0.8; c = blend(cols[2:], k / (downs - 1)); sheet([ring(r * f, 1 + k * 0.12)], -0.2 * (k + 1), 0.2, gilt('i_' + c, c), 0.02)
    return ring
def step(ring, R, z, c, dx=0.0, dy=0.0): return sheet([[(x + dx, y + dy) for x, y in ring(R)]], z, 0.16, gilt('i_' + c, c), 0.02)
def tag(z, *a): pass

if which == 'plan':
    ring = isle(('5cc4d6', '3aa7c4', '2487ab', '0f4f74', '0b3452'), seed=3); step(ring, 2.5, 0.0, '43b0cb', 0.2, 0.3); step(ring, 1.7, 0.16, '6fd0de', 0.3, 0.7)
    # a calendar as big as a house: three rows of slots, coins where a post goes
    b = [cube((0, 0, 1.55), (3.3, 0.26, 2.5), cream, 0.06), cube((0, -0.02, 2.65), (3.32, 0.3, 0.5), em, 0.05)]
    for i in range(7): b.append(torus((-1.32 + i * 0.44, -0.02, 2.95), 0.11, 0.025, br, (0, R90, 0)))
    pick = {(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2)}
    for c in range(7):
        for r in range(3):
            x, z = -1.32 + c * 0.44, 2.0 - r * 0.6; b.append(cube((x, -0.14, z), (0.36, 0.05, 0.46), mat('cell%d' % r, ['ffd98a', '9ad9d2', 'f0a58c'][r], 0.7), 0.02))
            if c < 3 or (c == 3 and r < 1): b.append(coin((x, -0.19, z), (R90, 0, 0), 0.14, 0.05))
    b.append(text('RXT', 0.3, mat('goldtxt', 'ffd667', 0.3, 1.0), 0.02, 0.004, (0, -0.18, 2.65), (R90, 0, 0), PUB_FONT)); group(b, (0.35, 0.95, 0.25), (0, 0, -0.12))
    # a clock on a post
    c = [cyl((0, 0, 0.9), 0.05, 1.8, br, 24, bev=0), cyl((0, 0, 0.03), 0.3, 0.08, br, 48), cyl((0, 0, 2.05), 0.52, 0.22, g, 96, (R90, 0, 0), 0.04), cyl((0, -0.12, 2.05), 0.44, 0.03, cream, 96, (R90, 0, 0), 0)]
    for k in range(12): a = k / 12 * 6.283; c.append(cube((math.sin(a) * 0.36, -0.145, 2.05 + math.cos(a) * 0.36), (0.025, 0.01, 0.07), inkm, 0, (0, a, 0)))
    for a, L, w in ((1.3, 0.2, 0.045), (0.0, 0.3, 0.03)): c.append(cube((math.sin(a) * L / 2, -0.155, 2.05 + math.cos(a) * L / 2), (w, 0.012, L), inkm, 0.004, (0, a, 0)))
    group(c, (-2.15, -0.1, 0.16), (0, 0, 0.25), 1.05); buddy.build((1.75, -1.35, 0.0), 'idle', 'up', 'think', 0.62, -0.15)
    paper_tree(2.5, 0.7, 0.1, 1.0, seed=3); paper_tree(-2.6, 0.9, 0.0, 0.8, seed=5); paper_tree(-1.2, -1.6, 0.0, 0.6, seed=8)
    for x, y, n in ((-0.2, -1.75, 6), (0.3, -1.95, 3), (-2.0, -1.4, 4)): tower(x, y, 0.0, n, 0.24, n, 0.06)
if which == 'make':
    ring = isle(('ffa37f', 'f07f5d', 'd8573c', '8e2a2a', '551a26'), seed=9); step(ring, 2.45, 0.0, 'f58d69', 0.0, 0.35); step(ring, 1.6, 0.16, 'ffb392', 0.1, 0.8)
    f = film_set((0.0, 0.75, 0.3), 0.12, 1.18, 5.0); st = buddy.build((0, 0.3, 0.35), 'out', 'up', 'wow', 0.5, 0.0); st['root'].parent = f
    # a clapper board and film reels
    c = [cube((0, 0, 0.42), (1.1, 0.1, 0.74), mat('blk', '161c19', 0.45), 0.03)]
    for i in range(5): c.append(cube((-0.44 + i * 0.22, -0.02, 0.86), (0.13, 0.11, 0.17), cream if i % 2 else mat('blk', '161c19', 0.45), 0.01, (0, 0.45, 0)))
    c.append(cube((0.02, 0, 1.12), (1.12, 0.1, 0.16), cream, 0.02, (0, -0.3, 0)))
    for i in range(3): c.append(cube((0, -0.06, 0.62 - i * 0.2), (0.9, 0.01, 0.015), cream, 0))
    group(c, (-1.95, -1.05, 0.03), (0, 0, 0.35), 1.0)
    for x, y, z, r, a in ((2.15, -0.95, 0.5, 0.5, -0.5), (2.55, 0.2, 0.42, 0.42, -0.9)):
        p = [cyl((0, 0, 0), r, 0.05, g, 80, (R90, 0, 0), 0.01), cyl((0, 0.17, 0), r, 0.05, g, 80, (R90, 0, 0), 0.01), cyl((0, 0.085, 0), r * 0.8, 0.14, mat('film', '2a1a16', 0.3), 80, (R90, 0, 0), 0)]
        for k in range(5): t = k / 5 * 6.283; p.append(cyl((math.cos(t) * r * 0.55, -0.02, math.sin(t) * r * 0.55), r * 0.19, 0.06, mat('hole', '5a1d1a', 0.8), 32, (R90, 0, 0), 0))
        group(p, (x, y, z), (0, 0, a))
    paper_tree(-2.75, 0.5, 0.0, 0.95, ('b8472f', 'ffb08c'), seed=2); paper_tree(2.0, 1.7, 0.1, 1.1, ('b8472f', 'ffb08c'), seed=6)
    for x, y, n in ((0.9, -1.8, 5), (1.35, -1.9, 2)): tower(x, y, 0.0, n, 0.24, n, 0.06)
if which == 'approve':
    ring = isle(('ffe08a', 'f7c64b', 'dda02c', '8a5512', '54300f'), seed=14); step(ring, 2.4, 0.0, 'f9cf62', -0.1, 0.35); step(ring, 1.6, 0.16, 'ffe596', 0.1, 0.75)
    # a post on an easel, waiting for the stamp
    p = [cube((0, 0, 1.75), (1.72, 0.12, 2.75), mat('phone', '10201a', 0.25, coat=0.8), 0.12), cube((0, -0.065, 1.75), (1.56, 0.02, 2.56), mat('scr', '0f7a55', 0.4), 0.06), cyl((0, -0.08, 2.1), 0.5, 0.03, mat('scr2', 'ffd667', 0.35, 1.0), 64, (R90, 0, 0), 0.01)]
    for i, (h, c) in enumerate(((1.35, '35ab79'), (1.0, '0a5238'))): p.append(sheet([[(-0.77, 0.52)] + [(x, h + 0.14 * math.sin(x * 4 + i * 2)) for x in np.linspace(-0.77, 0.77, 24)] + [(0.77, 0.52)]], 0.09 + i * 0.03, 0.03, mat('sh' + c, c, 0.6), 0.005)); 
    for o in p[-2:]: o.rotation_euler = (R90, 0, 0); o.location = (0, -0.1 - 0.03 * p.index(o) * 0.2, 0.0)
    for i in range(2): p.append(cube((-0.3 + i * 0.1, -0.09, 0.78 - i * 0.16), (0.8 - i * 0.2, 0.012, 0.06), cream, 0.004))
    group(p, (-0.75, 0.7, 0.2), (math.radians(-6), 0, 0.2)); cyl((-0.75, 1.15, 1.2), 0.05, 2.4, br, 16, (math.radians(14), 0, 0), 0)
    # the pad it is stamped on, and a line to sign
    cube((1.35, -0.55, 0.22), (1.7, 1.25, 0.1), mat('paperpad', 'fdf6e2', 0.8), 0.02, (0, 0, -0.14)); torus((1.35, -0.55, 0.285), 0.42, 0.028, mat('stampink', 'c8462f', 0.6)); text('RXT', 0.27, mat('stampink', 'c8462f', 0.6), 0.004, 0.001, (1.35, -0.55, 0.28), (0, 0, -0.14), PUB_FONT)
    buddy.build((-1.55, -1.45, 0.0), 'up', 'up', 'happy', 0.62, 0.1); paper_tree(2.55, 0.9, 0.05, 1.05, ('b8791c', 'ffe28a'), seed=4); paper_tree(-2.75, 0.45, 0.0, 0.85, ('b8791c', 'ffe28a'), seed=7)
    for x, y, n in ((0.0, -1.9, 7), (0.5, -2.0, 4), (2.6, -0.5, 6)): tower(x, y, 0.0, n, 0.24, n, 0.06)
if which == 'stamp':
    wood = mat('wood', '6b3318', 0.32, coat=0.9, noise=0.4, scale=2.5, col2='4a200d'); cyl((0, 0, 0.09), 0.6, 0.18, mat('rubber', 'a5331f', 0.55), 96, bev=0.02); cyl((0, 0, 0.26), 0.64, 0.18, g, 96, bev=0.04)
    P = [(0.36, 0.34), (0.2, 0.5), (0.155, 0.8), (0.18, 1.1), (0.33, 1.35), (0.4, 1.6), (0.31, 1.86), (0.15, 1.97), (0.0001, 1.995)]; Q = []
    for i in range(len(P) - 1):
        a, b, c, d = [np.array(P[max(0, min(len(P) - 1, i + k))]) for k in (-1, 0, 1, 2)]
        for t in np.linspace(0, 1, 10, endpoint=False): Q.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    lathe([(max(0.0001, x), z) for x, z in Q] + [(0.0001, 1.996)], wood); torus((0, 0, 0.42), 0.27, 0.035, g)
if which == 'learn':
    ring = isle(('9fe0a8', '55bd8c', '1f9464', '0a4a34', '06281e'), seed=21); step(ring, 2.45, 0.0, '66c594', 0.0, 0.3); step(ring, 1.7, 0.16, 'a5e3ae', 0.1, 0.7); step(ring, 0.95, 0.32, 'c9f0c0', 0.1, 0.8)
    # the tree the results grow on: a brass trunk, paper leaves, coins for fruit
    tube([(0.1, 0.8, 0.4), (0.02, 0.8, 1.1), (0.16, 0.8, 1.9), (0.1, 0.8, 2.7)], 0.13, br); q = random.Random(3); tips = []
    for a, h, L in ((2.6, 1.45, 1.25), (0.4, 1.6, 1.35), (3.5, 2.1, 1.1), (-0.5, 2.25, 1.2), (1.6, 2.6, 0.9), (2.2, 2.75, 0.7), (0.7, 2.8, 0.85)):
        e = (0.1 + math.cos(a) * L, 0.8 + math.sin(a) * L * 0.35 - 0.1, h + 0.75); tube([(0.1, 0.8, h), (0.1 + math.cos(a) * L * 0.55, 0.8 + math.sin(a) * L * 0.2, h + 0.3), e], 0.05, br); tips.append(e)
    for i, (x, y, z) in enumerate(tips):
        for j in range(4):
            dx, dz, dy = q.uniform(-.42, .42), q.uniform(-.25, .4), q.uniform(-.3, .3); R = q.uniform(0.3, 0.5); a0 = q.random() * 6
            loop = [(math.cos(t) * R * (1 + 0.1 * math.cos(7 * t + a0)), math.sin(t) * R * (1 + 0.1 * math.cos(7 * t + a0))) for t in np.linspace(0, 6.2832, 70, endpoint=False)]; c = blend(('0d6a45', '3fae7a', '8fdcae'), q.random())
            o = sheet([loop], 0, 0.06, gilt('gilt_' + c + '_f0bd45', c), 0.012); o.location = (x + dx, y + dy, z + dz); o.rotation_euler = (q.uniform(-.35, .5), q.uniform(-.4, .4), 0)
        for j in range(2): coin((x + q.uniform(-.45, .45), y - 0.38, z - 0.18 + q.uniform(-.2, .3)), (R90 + q.uniform(-.3, .3), 0, q.uniform(-.4, .4)), 0.17, 0.05)
    for i, n in enumerate((3, 5, 8, 12, 17)): tower(-2.35 + i * 0.52, -1.15 - 0.09 * i, 0.0, n, 0.22, n, 0.06)
    # a magnifier, held by the buddy
    b = buddy.build((1.75, -1.1, 0.0), 'up', 'out', 'happy', 0.62, -0.2); torus((0.93, -1.3, 1.0), 0.33, 0.045, g, (R90, 0, 0.1)); m = mat('lens', 'e8fff6', 0.02, spec=1.0); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.16; cyl((0.93, -1.3, 1.0), 0.31, 0.02, m, 64, (R90, 0, 0.1), 0); cyl((1.12, -1.3, 0.62), 0.04, 0.42, mat('wood', '6b3318', 0.35, coat=0.8), 24, (0, math.radians(-26), 0), 0.01)
    paper_tree(2.6, 0.5, 0.0, 0.9, seed=11); paper_tree(-2.7, 0.3, 0.0, 0.8, seed=12)
blk = mat('blk', '161c19', 0.45)
def base(cols, seed, R=2.5): r = isle(cols, seed=seed); step(r, R, 0.0, cols[1], 0.0, 0.3); step(r, R * 0.68, 0.16, cols[0], 0.1, 0.75); return r
def coins_at(l):
    for x, y, n in l: tower(x, y, 0.0, n, 0.24, n, 0.06)
def reel(name, x, y, z, w, rz=0, rx=0, frame=None):
    """A real cover of ours, framed: the picture is on the front face."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(PUB + 'reels/' + name + '.webp'); b = m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); m.node_tree.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.35; b.inputs['Roughness'].default_value = 0.35
    h = w * 16 / 9; bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.scale = (w, h, 1); o.data.materials.append(m); o.rotation_euler = (R90, 0, 0); o.location = (0, -0.075, 0)
    return group([cube((0, 0, 0), (w + 0.16, 0.12, h + 0.16), frame or g, 0.03), o], (x, y, z + h / 2 + 0.08), (rx, 0, rz))
if which == 'new':
    base(('ffb6d2', 'f487b0', 'd9517f', '8a2350', '4c0f2c'), 31)
    rose = mat('bodyr', '8a2350', 0.3, coat=0.7); c = [cube((0, 0, 1.75), (2.0, 0.9, 1.25), rose, 0.12), cube((0, 0, 2.42), (2.04, 0.94, 0.14), g, 0.03), cube((0, 0, 1.1), (2.04, 0.94, 0.12), g, 0.03), cube((-0.55, 0, 2.62), (0.62, 0.6, 0.32), blk, 0.05)]
    for i in range(5): c.append(cube((0, -0.52 - i * 0.13, 1.75), (1.02 - i * 0.05, 0.05, 1.02 - i * 0.05), blk if i % 2 else rose, 0.03))
    c += [cyl((0, -1.25, 1.75), 0.52, 0.34, g, 96, (R90, 0, 0), 0.03), cyl((0, -1.4, 1.75), 0.42, 0.2, blk, 96, (R90, 0, 0), 0.02), ball((0, -1.36, 1.75), (0.36, 0.2, 0.36), mat('glassb', '1c3a5a', 0.03, coat=1.0)), cyl((0.72, 0, 2.6), 0.13, 0.22, g, 48, bev=0.02)]
    c += [cyl((1.35, 0, 2.55), 0.04, 0.7, br, 16, (0, math.radians(35), 0), 0), lathe([(0.1, 0), (0.42, 0.16), (0.46, 0.3), (0.43, 0.3), (0.08, 0.06)], g, (1.62, -0.05, 2.85), (R90, 0, 0)), ball((1.62, -0.2, 2.85), 0.13, mat('bulb', 'fff3cf', 0.2, emit=9), 32)]
    for a in (0.5, 2.6, 4.7): c.append(tube([(math.cos(a) * 0.2, math.sin(a) * 0.2, 1.1), (math.cos(a) * 0.95, math.sin(a) * 0.8, 0.0)], 0.05, mat('wood', '6b3318', 0.35, coat=0.8)))
    group(c, (-0.35, 0.75, 0.2), (0, 0, 0.32), 1.05); buddy.build((1.75, -1.0, 0.0), 'up', 'out', 'happy', 0.66, -0.25); coins_at([(-0.6, -1.85, 5), (-1.1, -1.75, 2), (2.6, 0.2, 4)]); paper_tree(-2.65, 0.4, 0.0, 0.9, ('a03464', 'ffb6d2'), seed=2); paper_tree(2.3, 1.4, 0.1, 1.05, ('a03464', 'ffb6d2'), seed=6)
if which == 'queue':
    base(('c9b8fb', 'a08af0', '7758d6', '43299a', '251560'), 33); b = [cube((0, 0, 0.55), (4.6, 0.95, 0.16), blk, 0.06), cube((0, -0.5, 0.5), (4.7, 0.08, 0.3), g, 0.03), cube((0, 0.5, 0.5), (4.7, 0.08, 0.3), g, 0.03)]
    for i in range(12): b.append(cyl((-2.15 + i * 0.39, 0, 0.6), 0.09, 0.9, br, 24, (R90, 0, 0), 0))
    for x in (-1.9, 0, 1.9):
        for y in (-0.36, 0.36): b.append(cyl((x, y, 0.22), 0.05, 0.5, br, 12, bev=0))
    group(b, (0.0, 0.05, 0.12), (0, 0, 0.16)); f = group([cube((0, 0, 1.45), (0.24, 1.5, 0.3), em, 0.06), cube((0, 0.66, 0.75), (0.24, 0.2, 1.4), em, 0.04), cube((0, -0.66, 0.75), (0.24, 0.2, 1.4), em, 0.04), cyl((0, 0, 1.75), 0.2, 0.3, g, 48, bev=0.03), ball((0, 0, 1.98), 0.15, mat('lampg', '7dffb0', 0.2, emit=5), 32)], (0.35, 0.12, 0.05), (0, 0, 0.16), 1.25)
    for n, x in (('gullak', -1.75), ('date', -0.75), ('pool', 1.55)): reel(n, x * 0.98, 0.05 + x * 0.16, 0.78, 0.62, 0.12, math.radians(-5))
    buddy.build((-1.5, -1.55, 0.0), 'out', 'up', 'happy', 0.62, 0.15); coins_at([(1.2, -1.75, 6), (1.7, -1.6, 3), (0.2, -2.0, 2)]); paper_tree(-2.7, 0.9, 0.0, 0.85, ('553bb0', 'c9b8fb'), seed=2); paper_tree(2.55, 1.2, 0.05, 1.1, ('553bb0', 'c9b8fb'), seed=6)
if which == 'genres':
    base(('ffb0a0', 'f07a6c', 'c94350', '7c1c35', '450d20'), 37); wood = mat('woodc', '7a3a18', 0.4, coat=0.6, noise=0.4, scale=3, col2='4e210c')
    c = [cube((0, 0, 0.5), (2.5, 1.4, 1.0), wood, 0.05)]
    for x in (-1.05, 0, 1.05): c.append(cube((x, 0, 0.5), (0.18, 1.46, 1.04), g, 0.02))
    c += [cube((0, -0.72, 0.98), (2.56, 0.06, 0.12), g, 0.02), cube((0, -0.76, 0.72), (0.36, 0.1, 0.42), g, 0.04), cyl((0, -0.83, 0.74), 0.07, 0.05, blk, 24, (R90, 0, 0), 0)]
    lid = lathe([(0.0001, -1.25), (0.72, -1.25), (0.74, -1.2), (0.74, 1.2), (0.72, 1.25), (0.0001, 1.25)], wood, seg=120); lid.rotation_euler = (0, R90, 0); lid.scale = (0.75, 1, 1); L = [lid]
    for x in (-1.05, 0, 1.05): o = torus((x, 0, 0), 0.74, 0.06, g, (0, R90, 0)); o.scale = (0.76, 1, 1.4); L.append(o)
    group(L, (0.05, 1.42, 1.72), (math.radians(-68), 0, 0.0)); group(c, (0.05, 0.75, 0.24), (0, 0, 0.0)); q = random.Random(2)
    for i in range(80): a, b2 = q.uniform(-1.05, 1.05), q.uniform(-0.52, 0.52); coin((0.05 + a, 0.75 + b2, 1.2 + (1 - (a / 1.1) ** 2) * 0.3 * q.random()), (q.uniform(-.6, .6), q.uniform(-.6, .6), q.uniform(0, 3)), 0.17, 0.045)
    cols = ('35ab79', 'f2c94c', '3f8fd0', 'c9b8fb', 'ffffff')
    for i, (x, y, z, rx, ry, rz) in enumerate([(-0.55, 0.45, 1.72, -1.2, 0.3, 0.2), (0.35, 0.6, 1.85, -1.3, -0.35, -0.2), (0.9, 0.35, 1.62, -1.0, -0.2, 0.3), (-1.55, -0.95, 0.12, 0, 0, 0.5), (1.7, -0.7, 0.14, 0, 0, -0.4)]):   # tapes, one for each kind of Reel
        t = [cube((0, 0, 0), (0.86, 0.54, 0.14), mat('tape' + cols[i], cols[i], 0.4), 0.03), cube((0, 0.03, 0.075), (0.6, 0.24, 0.01), mat('labelp', 'fdf6e2', 0.7), 0)]
        for sx in (-1, 1): t += [cyl((sx * 0.16, 0.03, 0.085), 0.07, 0.02, blk, 32, bev=0), cyl((sx * 0.16, 0.03, 0.095), 0.035, 0.02, br, 12, bev=0)]
        group(t, (x, y, z), (rx, ry, rz))
    buddy.build((1.95, 0.35, 0.05), 'up', 'up', 'wow', 0.6, -0.2); coins_at([(-0.3, -1.6, 4), (0.4, -1.75, 7), (-2.3, 0.1, 5)]); paper_tree(-2.6, 0.9, 0.0, 0.95, ('9c2f42', 'ffb0a0'), seed=2)
if which == 'music':
    base(('a6f3e4', '5cd9c5', '1fa593', '0c5f5a', '063736'), 41); wood = mat('woodm', '7a3a18', 0.35, coat=0.8, noise=0.3, scale=3, col2='4e210c')
    c = [cube((0, 0, 0.35), (1.8, 1.8, 0.62), wood, 0.06), cube((0, 0, 0.04), (2.0, 2.0, 0.1), g, 0.03), cube((0, 0, 0.67), (1.86, 1.86, 0.06), g, 0.02), cyl((0, -0.05, 0.75), 0.82, 0.06, mat('vinyl', '101614', 0.22, coat=0.6), 128, bev=0.01), cyl((0, -0.05, 0.785), 0.3, 0.02, mat('vlabel', 'f0644c', 0.5), 64, bev=0), cyl((0, -0.05, 0.82), 0.03, 0.08, br, 16, bev=0)]
    for r in (0.42, 0.52, 0.62, 0.72): c.append(torus((0, -0.05, 0.78), r, 0.006, mat('groove', '35403c', 0.3)))
    c.append(tube([(0.72, 0.72, 0.7), (0.74, 0.75, 1.3), (0.5, 0.72, 1.62), (0.25, 0.45, 1.5), (0.2, 0.2, 1.05), (0.16, 0.05, 0.84)], 0.05, g))
    horn = lathe([(0.06, 0), (0.09, 0.3), (0.16, 0.62), (0.32, 0.95), (0.66, 1.25), (1.05, 1.42), (1.2, 1.44), (1.18, 1.4), (0.62, 1.2), (0.28, 0.9), (0.12, 0.6), (0.05, 0.02)], g, seg=16); [setattr(p, 'use_smooth', False) for p in horn.data.polygons]; horn.location = (0.55, 0.72, 1.55); horn.rotation_euler = (math.radians(62), 0, math.radians(-24)); c.append(horn); c.append(cyl((1.08, 0.3, 0.4), 0.03, 0.4, br, 12, (0, R90, 0), 0)); c.append(cyl((1.28, 0.3, 0.28), 0.03, 0.28, br, 12, bev=0)); c.append(ball((1.28, 0.3, 0.12), 0.07, wood, 24))
    group(c, (-0.35, 0.65, 0.22), (0, 0, 0.3), 1.12)
    for x, y, z, r, k in ((1.55, 0.6, 2.55, 0.2, 1), (2.3, 0.3, 1.9, 0.16, 0), (-2.0, 0.4, 2.7, 0.18, 0)):
        n = [ball((0, 0, 0), (0.2, 0.09, 0.15), em, 32), cyl((0.17, 0, 0.4), 0.03, 0.8, em, 12, bev=0)]; n += [ball((0.55, 0, 0.08), (0.2, 0.09, 0.15), em, 32), cyl((0.72, 0, 0.48), 0.03, 0.8, em, 12, bev=0), cube((0.445, 0, 0.84), (0.6, 0.07, 0.13), em, 0.02, (0, -0.14, 0))] if k else [tube([(0.17, 0, 0.8), (0.35, 0, 0.62), (0.3, 0, 0.42)], 0.03, em)]
        group(n, (x, y, z), (0, r, 0))
    buddy.build((1.8, -0.95, 0.0), 'up', 'up', 'happy', 0.66, -0.2); coins_at([(-0.8, -1.8, 4), (-0.3, -1.95, 6), (-2.45, -0.4, 3)]); paper_tree(-2.65, 0.75, 0.0, 0.9, ('12806f', 'a6f3e4'), seed=2); paper_tree(2.35, 1.45, 0.1, 0.9, ('12806f', 'a6f3e4'), seed=6)
if which == 'posts':
    base(('ffe0b8', 'f8bf80', 'e0924a', '94511f', '552b0c'), 43)
    for n, x, y, w, rz in (('rich', -1.35, 0.85, 1.12, 0.22), ('chai', 0.15, 1.05, 1.34, 0.0), ('minimum', 1.62, 0.8, 1.12, -0.24)): reel(n, x, y, 0.2, w, rz)
    for x in (-1.95, -0.62, 0.95, 2.2): p = [cyl((0, 0, 0.42), 0.045, 0.84, g, 24, bev=0), ball((0, 0, 0.9), 0.085, g, 24), cyl((0, 0, 0.03), 0.17, 0.06, g, 48)]; group(p, (x, -0.55, 0.05))
    vel = mat('rope', 'a8253a', 0.7, sheen=0.6)
    for x0, x1 in ((-1.95, -0.62), (-0.62, 0.95), (0.95, 2.2)): tube([(x0, -0.55, 0.86), ((x0 + x1) / 2, -0.6, 0.55), (x1, -0.55, 0.86)], 0.045, vel)
    buddy.build((-1.35, -1.45, 0.0), 'idle', 'up', 'wow', 0.6, 0.35); coins_at([(1.0, -1.65, 5), (1.5, -1.55, 8), (0.3, -1.95, 2)]); paper_tree(-2.75, 0.4, 0.0, 0.9, ('a86324', 'ffe0b8'), seed=2); paper_tree(2.85, 0.35, 0.0, 0.85, ('a86324', 'ffe0b8'), seed=6)
if which == 'learning':
    base(('e8f9a4', 'c5e566', '94bd31', '54761a', '2f440c'), 47); pg = mat('pgs', 'fbf4e0', 0.8)
    for s in (-1, 1):
        for i in range(7): o = cube((s * 1.05, 0, 0.12 + i * 0.06), (2.05 - i * 0.03, 1.75 - i * 0.02, 0.055), pg, 0.01, (0, s * -0.07, 0)); o.parent = None; o.location.y += 0.45; o.location.z += 0.16; o.location.x += 0.1
        cube((s * 1.08 + 0.1, 0.45, 0.24), (2.2, 1.9, 0.08), em, 0.03, (0, s * -0.07, 0))
        for k in range(5): cube((s * 1.05 + 0.1 - 0.1, -0.1 + k * 0.24, 0.78 + abs(s) * 0.0), (1.4 - (k % 3) * 0.25, 0.045, 0.01), mat('lines', '7f9a86', 0.8), 0, (0, s * -0.07, 0))
    tube([(0.1, 0.45, 0.7), (0.05, 0.45, 1.2), (0.2, 0.45, 1.7), (0.1, 0.45, 2.1)], 0.07, br); bulb = mat('bulbg', 'fff2b8', 0.08, emit=2.2, coat=1.0); ball((0.1, 0.45, 2.85), 0.62, bulb, 64); lathe([(0.0001, 0), (0.2, 0.02), (0.25, 0.1), (0.24, 0.14), (0.26, 0.2), (0.25, 0.26), (0.28, 0.34), (0.32, 0.5), (0.0001, 0.5)], g, (0.1, 0.45, 2.02))
    for a, z, s in ((0.5, 1.25, 0.5), (2.7, 1.5, 0.46), (0.2, 1.75, 0.36)):
        lp = [(t * s, math.sin(t * math.pi) * s * 0.3) for t in np.linspace(0, 1, 16)] + [(t * s, -math.sin(t * math.pi) * s * 0.3) for t in np.linspace(1, 0, 16)][1:-1]; o = sheet([lp], 0, 0.05, gilt('lf', '35ab79'), 0.01); o.location = (0.12, 0.42, z); o.rotation_euler = (0.5, -0.5, a)
    for i in range(10): t = i / 10 * 6.283; cyl((0.1 + math.cos(t) * 0.98, 0.45, 2.85 + math.sin(t) * 0.98), 0.03, 0.26, g, 12, (0, R90 - t, 0), 0)
    buddy.build((1.95, -1.05, 0.0), 'idle', 'up', 'wow', 0.62, -0.3); coins_at([(-1.9, -1.3, 3), (-1.4, -1.5, 5), (-0.9, -1.65, 8)]); paper_tree(-2.75, 0.8, 0.0, 0.85, ('5d8a1c', 'e8f9a4'), seed=2); paper_tree(2.7, 0.95, 0.05, 0.95, ('5d8a1c', 'e8f9a4'), seed=6)
if which == 'trends':
    base(('b0d3ff', '74a8f5', '3f75d6', '1e4190', '0f2255'), 53); t = [lathe([(0.0001, -1.3), (0.3, -1.3), (0.33, -1.24), (0.33, -0.9), (0.3, -0.86), (0.3, 0.1), (0.38, 0.16), (0.38, 0.24), (0.36, 0.3), (0.42, 1.3), (0.5, 1.34), (0.5, 1.6), (0.44, 1.62), (0.42, 1.5), (0.0001, 1.48)], em), torus((0, 0, 0.2), 0.39, 0.04, g), torus((0, 0, -0.88), 0.33, 0.035, g), torus((0, 0, 1.46), 0.5, 0.05, g), cyl((0, 0, 1.55), 0.42, 0.03, mat('glassb', '1c3a5a', 0.03, coat=1.0), 64, bev=0), cyl((0.42, 0, 0.1), 0.09, 0.9, g, 32, bev=0.02)]
    tel = group(t, (-0.1, 0.7, 2.1), (math.radians(-52), 0, 0)); tel.rotation_euler = (math.radians(58), math.radians(18), math.radians(24)); cyl((-0.1, 0.7, 1.9), 0.14, 0.4, g, 48, bev=0.03)
    for a in (0.6, 2.7, 4.8): tube([(-0.1 + math.cos(a) * 0.1, 0.7 + math.sin(a) * 0.1, 1.8), (-0.1 + math.cos(a) * 0.95, 0.7 + math.sin(a) * 0.8, 0.25)], 0.055, mat('wood', '6b3318', 0.35, coat=0.8))
    pts = [(-2.5, 0.75), (-1.75, 1.15), (-1.0, 0.95), (0.0, 1.7), (0.9, 1.55), (1.75, 2.6), (2.45, 3.2)]   # the line everyone is watching
    tube([(x, 1.65, z) for x, z in pts], 0.055, g); [ball((x, 1.65, z), 0.12, mat('dot', 'f0644c', 0.3, coat=0.8), 24) for x, z in pts[:-1]]; sheet_o = lathe([(0.0001, 0.42), (0.22, 0), (0.0001, 0.001)], g, (2.45, 1.65, 3.15), (0, math.radians(38), 0), 4)
    for x, y, z, r in ((-2.0, 0.9, 3.1, 0.14), (-1.3, 1.2, 3.55, 0.1), (0.7, 1.3, 3.5, 0.12)):
        st = [(math.cos(k * math.pi / 5 + R90) * (r if k % 2 == 0 else r * 0.45), math.sin(k * math.pi / 5 + R90) * (r if k % 2 == 0 else r * 0.45)) for k in range(10)]; o = sheet([st], 0, 0.05, g, 0.01); o.rotation_euler = (R90, 0, 0); o.location = (x, y, z)
    buddy.build((1.5, -0.95, 0.0), 'out', 'up', 'wow', 0.64, -0.3); coins_at([(-0.8, -1.8, 3), (-0.3, -1.9, 6), (0.25, -1.95, 10)]); paper_tree(-2.7, 0.3, 0.0, 0.85, ('2a55ad', 'b0d3ff'), seed=2); paper_tree(2.65, 0.4, 0.0, 0.95, ('2a55ad', 'b0d3ff'), seed=6)
if which == 'runs':
    base(('ffd3a8', 'f0a468', 'c97438', '7a3f16', '452007'), 59)
    def gear(x, y, z, r, n, m, rot=0.0, th=0.26):
        lp = []
        for k in range(n):
            a = k / n * 6.2832 + rot; w = 6.2832 / n
            for da, rr in ((-0.27, r * 0.86), (-0.17, r), (0.17, r), (0.27, r * 0.86)): lp.append((math.cos(a + da * w) * rr, math.sin(a + da * w) * rr))
        o = sheet([lp, [(math.cos(t) * r * 0.2, math.sin(t) * r * 0.2) for t in np.linspace(0, 6.2832, 40, endpoint=False)]], 0, th, m, 0.03); p = [o, torus((0, 0, th), r * 0.62, 0.035, br), cyl((0, 0, th / 2), r * 0.19, th * 1.8, br, 48, bev=0.02)]
        for k in range(5): t = k / 5 * 6.283; p.append(cyl((math.cos(t) * r * 0.42, math.sin(t) * r * 0.42, th), r * 0.09, 0.05, br, 24, bev=0.01))
        return group(p, (x, y, z), (R90, 0, 0))
    gear(-0.55, 1.15, 1.75, 1.35, 16, g, 0.0); gear(1.42, 1.1, 2.35, 0.86, 10, em, 0.12); gear(1.28, 1.05, 0.95, 0.62, 8, mat('copper', 'd9713a', 0.25, 1.0), 0.2); cube((0.2, 1.4, 1.5), (3.9, 0.16, 2.9), mat('plate', '3a2113', 0.5, coat=0.4), 0.08)
    for x in (-1.6, 2.0):
        for z in (0.2, 2.8): cyl((x, 1.28, z), 0.08, 0.08, br, 24, (R90, 0, 0), 0.02)
    p = [cyl((0, 0, 0.45), 0.42, 0.9, em, 64, bev=0.04), torus((0, 0, 0.16), 0.43, 0.035, g), torus((0, 0, 0.76), 0.43, 0.035, g), cyl((0, 0, 1.05), 0.13, 0.4, g, 32, bev=0.02), cyl((0, 0, 1.34), 0.3, 0.18, mat('push', 'e0503c', 0.25, coat=0.9), 64, bev=0.05)]; group(p, (-1.95, -0.65, 0.05)); buddy.build((-0.65, -1.2, 0.0), 'up', 'idle', 'happy', 0.64, 0.2); coins_at([(1.2, -1.55, 7), (1.7, -1.4, 4), (0.55, -1.9, 2)]); paper_tree(2.75, 0.2, 0.0, 0.9, ('9c5722', 'ffd3a8'), seed=6)
if which == 'alerts':
    base(('ffc0b0', 'f7887a', 'd9483f', '8a1d25', '4d0e17'), 61); wh = mat('white', 'fbf4e6', 0.5); red = mat('redp', 'd43a34', 0.4, coat=0.4); t = []
    for i in range(5): r0, r1 = 0.72 - i * 0.07, 0.72 - (i + 1) * 0.07; t.append(lathe([(0.0001, 0.44 * i), (r0, 0.44 * i), (r1, 0.44 * (i + 1)), (0.0001, 0.44 * (i + 1))], red if i % 2 == 0 else wh))
    t += [cyl((0, 0, 2.24), 0.56, 0.1, g, 64, bev=0.02), cyl((0, 0, 2.55), 0.3, 0.55, mat('lightg', 'ffe9a0', 0.1, emit=6), 48, bev=0), lathe([(0.0001, 0.5), (0.06, 0.42), (0.44, 0.0), (0.0001, 0.0)], red, (0, 0, 2.82)), ball((0, 0, 3.36), 0.07, g, 24)]
    for k in range(10): a = k / 10 * 6.283; t.append(cyl((math.cos(a) * 0.5, math.sin(a) * 0.5, 2.42), 0.016, 0.28, br, 8, bev=0))
    t.append(torus((0, 0, 2.56), 0.5, 0.018, br)); t.append(cube((0, -0.68, 0.3), (0.3, 0.12, 0.6), em, 0.04)); group(t, (-1.0, 0.85, 0.28), (0, 0, 0), 1.08)
    bell = group([lathe([(0.7, 0), (0.74, 0.05), (0.66, 0.12), (0.52, 0.42), (0.46, 0.8), (0.34, 1.02), (0.12, 1.12), (0.0001, 1.13)], g), lathe([(0.0001, 0.02), (0.68, 0.02)], blk), ball((0, 0, -0.04), 0.15, br, 32), torus((0, 0, 1.24), 0.13, 0.035, br, (R90, 0, 0))], (1.35, 0.55, 0.95), (0.0, 0.22, 0)); tube([(0.5, 0.75, 0.2), (0.55, 0.75, 2.1), (1.55, 0.6, 2.42), (2.25, 0.45, 2.1), (2.3, 0.45, 0.2)], 0.06, mat('wood', '6b3318', 0.35, coat=0.8))
    buddy.build((-0.05, -1.35, 0.0), 'up', 'up', 'wow', 0.62, 0.0); coins_at([(1.6, -1.45, 4), (2.05, -1.2, 2), (-1.4, -1.6, 5)]); paper_tree(-2.7, 0.3, 0.0, 0.85, ('a83038', 'ffc0b0'), seed=2)
if which == 'reports':
    base(('fff2d6', 'f0dbac', 'cdae72', '7f6433', '4a3818'), 67); q = random.Random(5); z = 0.2
    for i, (c, w, th) in enumerate((('0a6b47', 2.9, 0.36), ('a8253a', 2.6, 0.3), ('1d5f8a', 2.75, 0.42), ('d99a26', 2.3, 0.28), ('4b3a8a', 2.05, 0.32))):
        rz = q.uniform(-.22, .22); p = [cube((0, 0, th / 2), (w - 0.12, 1.52, th - 0.1), mat('pgs', 'fbf4e0', 0.8), 0.01), cube((0, 0, 0.03), (w, 1.7, 0.06), mat('bk' + c, c, 0.45), 0.02), cube((0, 0, th - 0.03), (w, 1.7, 0.06), mat('bk' + c, c, 0.45), 0.02), cube((0, -0.82, th / 2), (w, 0.07, th), mat('bk' + c, c, 0.45), 0.03)]
        for x in (-w * 0.36, w * 0.36): p.append(cube((x, -0.862, th / 2), (0.06, 0.01, th - 0.04), g, 0))
        p.append(cube((0, -0.862, th / 2), (w * 0.4, 0.01, 0.05), g, 0)); group(p, (-0.35 + q.uniform(-.08, .08), 0.65, z), (0, 0, rz)); z += th + 0.005
    # the week's recap on top, with a pair of glasses
    pp = [cube((0, 0, 0.03), (1.7, 1.3, 0.05), mat('paperr', 'fffaf0', 0.8), 0.01, (0, 0, 0.1))]; group(pp, (-0.35, 0.62, z)); gl = [torus((-0.27, 0, 0), 0.22, 0.03, g), torus((0.27, 0, 0), 0.22, 0.03, g), cube((0, 0, 0), (0.12, 0.03, 0.03), g, 0.01), cyl((-0.5, 0.3, 0.02), 0.018, 0.6, g, 10, (R90, 0, 0), 0), cyl((0.5, 0.3, 0.02), 0.018, 0.6, g, 10, (R90, 0, 0), 0)]; group(gl, (-0.35, 0.35, z + 0.1), (0.35, 0, 0.15), 1.15)
    ink = [lathe([(0.0001, 0), (0.42, 0), (0.46, 0.08), (0.42, 0.42), (0.24, 0.56), (0.22, 0.68), (0.28, 0.72), (0.27, 0.76), (0.0001, 0.76)], em)]; group(ink, (1.75, 0.35, 0.1)); qu = [(0, 0), (0.05, 0.6), (0.24, 1.1), (0.3, 1.7), (0.05, 2.3), (-0.12, 1.7), (-0.2, 1.1), (-0.06, 0.6)]; o = sheet([smooth_loop(np.array([p for p in qu for _ in range(4)], float), 6)], 0, 0.03, mat('quill', 'fffdf5', 0.7), 0.01); o.rotation_euler = (R90, 0.32, 0.15); o.location = (1.78, 0.35, 0.75)
    buddy.build((1.55, -1.15, 0.0), 'idle', 'up', 'think', 0.62, -0.2); coins_at([(-1.5, -1.5, 3), (-1.0, -1.65, 6), (-0.45, -1.8, 9)]); paper_tree(-2.75, 0.5, 0.0, 0.9, ('8c7038', 'fff2d6'), seed=2); paper_tree(2.65, 1.1, 0.05, 0.95, ('8c7038', 'fff2d6'), seed=6)
if which == 'audit':
    base(('dcebe2', 'afcdbf', '739c8a', '3b6455', '203d33'), 71); b = [cube((0, 0, 0.12), (3.3, 2.3, 0.2), mat('cover', '7a2230', 0.5), 0.05)]
    for s in (-1, 1):
        b.append(cube((s * 0.8, 0, 0.27), (1.56, 2.14, 0.14), mat('leaf', 'fbf4e0', 0.8), 0.02))
        for k in range(8): b.append(cube((s * 0.8, 0.85 - k * 0.24, 0.345), (1.3, 0.014, 0.006), mat('rule2', 'b9c7b8', 0.8), 0))
        for k in range(6): b.append(cube((s * 0.8 - 0.2, 0.89 - k * 0.24, 0.35), (0.72 - (k * 7 % 3) * 0.16, 0.06, 0.008), inkm, 0)); b.append(ball((s * 0.8 + 0.5, 0.9 - k * 0.24, 0.35), (0.06, 0.06, 0.02), [em, g][k % 2], 16))
    group(b, (-0.2, 0.75, 0.32), (math.radians(24), 0, 0.08), 1.12)
    st2 = group([cyl((0, 0, 0.1), 0.42, 0.2, mat('rubber', 'a5331f', 0.55), 64), cyl((0, 0, 0.26), 0.45, 0.14, g, 64, bev=0.03), lathe([(0.2, 0.3), (0.14, 0.5), (0.12, 0.85), (0.27, 1.12), (0.3, 1.3), (0.2, 1.48), (0.0001, 1.52)], mat('wood', '6b3318', 0.35, coat=0.8))], (2.05, 0.35, 0.08), (0, 0, 0), 1.05)
    for i in range(7): x, y = -2.3 + i * 0.5, -1.35 - 0.12 * math.sin(i * 1.1); o = ball((x, y + (0.12 if i % 2 else -0.12), 0.0), (0.13, 0.075, 0.02), inkm, 24); o.rotation_euler = (0, 0, -0.1)
    buddy.build((1.55, -1.25, 0.0), 'out', 'idle', 'happy', 0.62, -0.2); coins_at([(0.3, -1.95, 3), (2.5, -0.55, 5)]); paper_tree(-2.75, 0.6, 0.0, 0.9, ('4c7a69', 'dcebe2'), seed=2); paper_tree(2.6, 1.3, 0.05, 0.9, ('4c7a69', 'dcebe2'), seed=6)
world(col='fff0d8', top='bfe6f2', strength=1.05); sun((48, 0, -38), 4.8, 'ffe3b0', 2.5); area((5, -9, 5), (0, 0, 1), 260, 'fff2da', 5)
if which == 'stamp': setup(W, round(W * 1.4), spp, 'AgX - Punchy', exposure=0.6); camera((0, -20, 7.5), (0, 0, 0.95), 215)
else: setup(W, W, spp, 'AgX - Punchy', exposure=0.6); camera((0, -19, 7.6), (0, 0, 0.72), 96)
shoot('isle-' + which)
