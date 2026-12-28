"""The brass scale. python3 scale.py <part base|beam|pan|weight-5..1|like> <width> <samples>. Same camera for every part, so they line up."""
from bits import *
sys.path.insert(0, BUDDY_KIT)
R90 = math.radians(90); part, W, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); reset(); g = gold(); br = gold_satin(); dk = gold_dark()
def studio(s=1.0): world(hdri=[LIB + 'skies/' + f for f in os.listdir(LIB + 'skies') if 'photostudio' in f][0], strength=s, rot=math.radians(20))
em = mat('enamel', '0a6b47', 0.16, coat=1.0); cream = mat('enamel_c', 'f7efd9', 0.25, coat=0.6)
if part == 'base':
    # plinth of paper steps, a fluted column, an enamel plate for the reading, the fulcrum
    for i, (r, z) in enumerate([(1.9, 0), (1.62, 0.16), (1.34, 0.32)]): cyl((0, 0, z + 0.08), r, 0.16, gilt('gilt_pl%d' % i, ['08402c', '0a5a3f', '0f7a55'][i]), 160, bev=0.03)
    lathe([(0.0001, 0.42), (0.9, 0.42), (0.86, 0.5), (0.5, 0.62), (0.34, 0.8), (0.27, 1.05), (0.3, 1.1), (0.24, 1.18), (0.2, 1.4), (0.18, 3.2), (0.17, 4.35), (0.23, 4.42), (0.29, 4.5), (0.23, 4.58), (0.17, 4.66), (0.15, 4.95), (0.0001, 4.95)], g, seg=200)
    for k in range(12): a = k / 12 * 6.283; cyl((math.cos(a) * 0.185, math.sin(a) * 0.185, 2.3), 0.022, 1.85, br, 12, bev=0)
    cyl((0, -0.32, 3.0), 0.62, 0.1, br, 120, (R90, 0, 0), 0.02); cyl((0, -0.37, 3.0), 0.55, 0.06, cream, 120, (R90, 0, 0), 0.01)
    for k in range(41): a = math.radians(-60 + k * 3); L = 0.09 if k % 5 == 0 else 0.05; cube((math.sin(a) * 0.46, -0.405, 3.0 + math.cos(a) * 0.46), (0.012, 0.012, L), mat('tick', '0b3b29', 0.5), 0, (0, a, 0))
    ball((0, 0, 5.05), 0.2, g); ball((0, 0, 5.3), 0.09, em)
    setup(W, W, spp, 'AgX - Punchy', exposure=0.55); camera((0, -30, 3.6), (0, 0, 2.62), 178)
if part == 'beam':
    # a curved beam with a filigree of coins and hooks at both ends; its middle sits at the picture's middle
    top = [(-3.0, 0, 0.16), (-2.2, 0, 0.34), (-1.0, 0, 0.12), (0, 0, 0.3), (1.0, 0, 0.12), (2.2, 0, 0.34), (3.0, 0, 0.16)]; bot = [(-3.0, 0, 0.1), (-1.8, 0, -0.1), (0, 0, -0.2), (1.8, 0, -0.1), (3.0, 0, 0.1)]
    tube(top, 0.075, g); tube(bot, 0.055, br)
    for x, r in [(-1.9, 0.17), (-1.35, 0.11), (1.9, 0.17), (1.35, 0.11), (-0.8, 0.1), (0.8, 0.1)]: coin((x, 0.05, 0.1), (R90, 0, 0), r, 0.06)
    cyl((0, 0, 0.05), 0.3, 0.26, g, 96, (R90, 0, 0), 0.03); cyl((0, -0.14, 0.05), 0.2, 0.06, em, 96, (R90, 0, 0), 0.02)
    text('Rx', 0.22, br, 0.01, 0.004, (0, -0.18, 0.04), (R90, 0, 0), PUB_FONT)
    for s in (-1, 1): ball((3.0 * s, 0, 0.13), 0.11, g); torus((3.0 * s, 0, -0.06), 0.085, 0.024, br, (R90, 0, 0))
    studio(); setup(W, round(W * 0.2), spp, 'AgX - Punchy', exposure=0.55); camera((0, -30, 0.05), (0, 0, 0.05), 160)
if part == 'pan':
    for a in (0.3, 0.3 + 2.094, 0.3 + 4.189): 
        p0, p1 = Vector((0, 0, 2.0)), Vector((math.cos(a) * 1.02, math.sin(a) * 1.02, 0.12))
        for k in range(34): t = (k + 0.5) / 34; q = p0.lerp(p1, t); o = torus(q, 0.042, 0.011, br); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (p1 - p0).to_track_quat('X' if k % 2 else 'Y', 'Z'); o.scale = (1.35, 1, 1) if k % 2 else (1, 1.35, 1)
    torus((0, 0, 2.03), 0.07, 0.02, br, (R90, 0, 0))
    lathe([(0.0001, -0.2), (0.45, -0.18), (0.85, -0.08), (1.1, 0.08), (1.14, 0.12), (1.09, 0.13), (0.82, -0.02), (0.42, -0.11), (0.0001, -0.13)], g, seg=200); torus((0, 0, 0.11), 1.11, 0.03, br)
    setup(W, round(W * 1.02), spp, 'AgX - Punchy', exposure=0.55); camera((0, -30, 4.2), (0, 0, 0.92), 395)
if part.startswith('w'):
    # the weights: brass, taller for more; the word is set in type on the page, the figure is on the brass
    n = int(part[1]); h = {5: 1.5, 3: 1.12, 2: 0.86, 1: 0.6}[n]; r = {5: 0.62, 3: 0.52, 2: 0.45, 1: 0.38}[n]; col = {'5': g, '3': g, '2': g, '1': g}[str(n)]
    lathe([(0.0001, 0), (r * 0.94, 0), (r, 0.05), (r, h * 0.12), (r * 0.94, h * 0.14), (r * 0.94, h * 0.84), (r, h * 0.86), (r, h - 0.05), (r * 0.94, h), (r * 0.3, h), (r * 0.2, h + 0.06), (r * 0.18, h + 0.14), (r * 0.34, h + 0.22), (r * 0.4, h + 0.32), (r * 0.3, h + 0.42), (0.0001, h + 0.46)], g, seg=200)
    c = mat('band%d' % n, {5: '0a6b47', 3: 'c8462f', 2: '1d5f8a', 1: '6b4a9b'}[n], 0.18, coat=1.0); lathe([(r * 0.95, h * 0.18), (r * 0.955, h * 0.18), (r * 0.955, h * 0.8), (r * 0.95, h * 0.8)], c, seg=200)
    o = text('\u00d7%d' % n if False else 'x%d' % n, h * 0.5 if n > 1 else h * 0.55, cream, 0.02, 0.006, (0, -r * 0.97, h * 0.47), (R90, 0, 0), PUB_FONT)
    setup(W, round(W * 1.5), spp, 'AgX - Punchy', exposure=0.55); camera((0, -30, 6.5), (0, 0, 0.92), 470)
if part == 'like':
    coin((0, 0, 0), (0, 0, 0), 0.6, 0.16)
    # a small raised heart: a like
    pts = [(16 * math.sin(t) ** 3 / 17 * 0.3, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17 * 0.3 + 0.02) for t in np.linspace(0, 2 * math.pi, 80, endpoint=False)]
    sheet([pts], 0.16, 0.05, mat('heart', 'd8402f', 0.3, coat=0.8), 0.012)
    setup(W, round(W * 0.56), spp, 'AgX - Punchy', exposure=0.6); camera((0, -20, 9.5), (0, 0, 0.07), 520)
if part != 'beam': studio()
area((5, -8, 8), (0, 0, 1.5), 520, 'fff2da', 4); area((-7, -3, 4), (0, 0, 1.5), 260, 'ffd9a0', 3)
shoot('scale-' + part)
