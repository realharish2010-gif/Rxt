"""The pill airship. python3 ship.py <part front|back|all> <yaws comma list, degrees> <width> <samples> <prefix> [open]"""
from bits import *; import json
sys.path.insert(0, BUDDY_KIT)
from bpy_extras.object_utils import world_to_camera_view
part, yaws, W, spp, name = sys.argv[1], [float(v) for v in sys.argv[2].split(',')], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
apart = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
reset(); import kit, buddy
R90 = math.radians(90)

def logo_paint(m, x0, w, z0):
    """The RxT mark set into the lacquer: cream letters, gold x. Projected from the side."""
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']
    img = bpy.data.images.load(PUB + 'rxt-logo.png'); h = w * img.size[1] / img.size[0]
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); L(tc.outputs['Object'], mp.inputs[0])
    # lathe object space: its height axis (z) runs along the ship, x is up after the turn
    s = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], s.inputs[0]); c = N('ShaderNodeCombineXYZ')
    def lin_map(sock, a, b_):
        mr = N('ShaderNodeMapRange'); mr.clamp = False; mr.inputs[1].default_value = a; mr.inputs[2].default_value = b_; L(sock, mr.inputs[0]); return mr.outputs[0]
    ang = N('ShaderNodeMath'); ang.operation = 'ARCTAN2'; L(s.outputs['X'], ang.inputs[0]); neg = N('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1; L(s.outputs['Y'], neg.inputs[0]); L(neg.outputs[0], ang.inputs[1])
    L(lin_map(s.outputs['Z'], x0, x0 + w), c.inputs[0]); L(lin_map(ang.outputs[0], z0 + h / 2, z0 - h / 2), c.inputs[1])
    t = N('ShaderNodeTexImage'); t.image = img; t.extension = 'CLIP'; t.interpolation = 'Cubic'; L(c.outputs[0], t.inputs[0])
    a = N('ShaderNodeMapRange'); a.inputs[1].default_value = 0.42; a.inputs[2].default_value = 0.6; L(t.outputs['Alpha'], a.inputs[0])
    sp = N('ShaderNodeSeparateColor'); L(t.outputs['Color'], sp.inputs[0]); gy = N('ShaderNodeMath'); gy.operation = 'GREATER_THAN'; gy.inputs[1].default_value = 0.35; L(sp.outputs[0], gy.inputs[0])
    paint = N('ShaderNodeMix'); paint.data_type = 'RGBA'; paint.inputs[6].default_value = lin('fbf3df'); paint.inputs[7].default_value = lin('ffc63a'); L(gy.outputs[0], paint.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = b.inputs['Base Color'].default_value[:]; L(paint.outputs[2], mx.inputs[7]); L(a.outputs[0], mx.inputs[0]); L(mx.outputs[2], b.inputs['Base Color'])

def half(r, a, tip, m, t=0.045, lip=0.03):
    """A hollow half: straight wall from height a up to the dome that ends at tip."""
    c = tip - r; o = [(r - lip * 0.4, a), (r, a + lip)] + [(r * math.cos(k), c + r * math.sin(k)) for k in np.linspace(0, math.pi / 2, 40)]
    ri = r - t; i = [(ri * math.cos(k), c + ri * math.sin(k)) for k in np.linspace(math.pi / 2, 0, 30)] + [(ri, a + 0.02), (r - lip * 1.1, a)]
    return lathe([(max(x, 0.0001), z) for x, z in o + i], m, seg=200)

g = gold(); br = gold_satin(); em = emerald(); front = []; back = []
if part in ('front', 'all'):
    em.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('00573a'); em2 = em.copy(); em2.name = 'emerald_logo'; logo_paint(em2, -0.08, 1.45, 0.06)
    h = half(1.05, -0.3, 2.05, em2); h.rotation_euler = (0, R90, 0); front.append(h)
    # a gold ring and a fine pin line
    for x, r, rr in [(-0.26, 1.06, 0.034), (1.5, 0.93, 0.012)]: front.append(torus((x, 0, 0), r, rr, br, (0, R90, 0)))
    front.append(ball((2.05, 0, 0), 0.07, br, 32)); front.append(cyl((2.19, 0, 0), 0.016, 0.26, br, 12, (0, R90, 0), 0))
if part in ('back', 'all'):
    h = half(0.985, -0.5, 1.95, g); h.rotation_euler = (0, -R90, 0); back.append(h)
    for x, r, rr in [(-0.72, 0.99, 0.03), (-1.24, 0.955, 0.012)]: back.append(torus((x, 0, 0), r, rr, br, (0, R90, 0)))
    # coins packed inside, seen when the halves part
    q = random.Random(3)
    for i in range(70):
        a = q.random() * 6.28; r = math.sqrt(q.random()) * 0.66; back.append(coin((q.uniform(-0.05, 0.42), math.cos(a) * r, math.sin(a) * r), (q.uniform(0, 3), q.uniform(0, 3), q.uniform(0, 3)), 0.24, 0.05))
    # tail: four paper fins with gilded edges, a brass hub and the propeller
    fin = [(0.0, 0.0), (-0.95, 0.14), (-1.16, 0.62), (-1.1, 1.02), (-0.8, 1.02), (-0.42, 0.62)]
    def fine(p, n=14):
        p = np.array(p); out = []
        for i in range(len(p)):
            a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
            for t in np.linspace(0, 1, n, endpoint=False): out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
        return out
    fm = gilt('gilt_fin', '0b6d49', 'ffcf5a', lo=-2, hi=2, rough=0.35)
    for k in range(4):
        f = sheet([fine(fin)], -0.035, 0.07, mat('fin', '0b7a50', 0.22, coat=1.0), 0.02, 'fin'); holder = group([f], (0, 0, 0)); f.location = (-1.02, 0.56, 0); holder.rotation_euler = (math.radians(45 + 90 * k), 0, 0); back.append(holder)
        e = tube([(x - 1.02, y + 0.56, 0) for x, y in fine(fin, 4)], 0.022, br, True); h2 = group([e]); h2.rotation_euler = holder.rotation_euler; back.append(h2)
    back.append(cyl((-2.04, 0, 0), 0.13, 0.26, br, 48, (0, R90, 0), 0.03)); back.append(ball((-2.2, 0, 0), (0.13, 0.1, 0.1), g, 32))
    # gondola: a little boat slung under the seam
    hull = [(0.0001, -0.34), (0.3, -0.33), (0.5, -0.24), (0.6, -0.06), (0.62, 0.12), (0.655, 0.14), (0.655, 0.18), (0.58, 0.18), (0.56, -0.04), (0.4, -0.14), (0.0001, -0.16)]
    b = lathe(hull, mat('hull', '0b6a48', 0.25, coat=0.8), seg=96); b.scale = (1.3, 0.62, 0.92)
    bz = -1.9; gon = [b]
    gon.append(cube((0, 0, 0.17), (0, 0, 0), br, 0)) if False else None
    rim = torus((0, 0, 0.15), 0.64, 0.024, br); rim.scale = (1.3, 0.62, 1); gon.append(rim)
    st2 = torus((0, 0, 0.0), 0.615, 0.018, mat('hull_cream', 'f6eeda', 0.4)); st2.scale = (1.3, 0.62, 1); gon.append(st2)
    for x in (-0.46, 0, 0.46): gon.append(cyl((x, -0.385 + abs(x) * 0.13, -0.1), 0.062, 0.05, br, 32, (R90, 0, 0), 0.01)); gon.append(cyl((x, -0.405 + abs(x) * 0.13, -0.1), 0.044, 0.04, mat('pane', 'ffe2a0', 0.2, emit=1.4), 32, (R90, 0, 0), 0))
    # two mail bags of coins and a little wheel
    for x, s in ((-0.62, 1.0), (-0.5, 0.8)): gon.append(ball((x, -0.02, 0.2), (0.12 * s, 0.11 * s, 0.13 * s), mat('sack', 'd9a86c', 0.9, bump=0.2, scale=30), 32))
    wheel = torus((0.44, 0, 0.42), 0.13, 0.018, br, (0, math.radians(68), 0)); gon.append(wheel)
    for k in range(3): gon.append(cyl((0.44, 0, 0.42), 0.009, 0.25, br, 8, (math.radians(60 * k), 0, 0), 0))
    gon.append(cyl((0.47, 0, 0.26), 0.018, 0.34, br, 10, (0, math.radians(-18), 0), 0))
    gg = group([o for o in gon if o], (-0.42, 0, bz)); back.append(gg)
    p = buddy.build((0.02, 0.0, 0.05), 'out', 'up', 'happy', 0.35, 0.5); p['root'].parent = gg
    for x, y in ((-1.08, -0.33), (-1.08, 0.33), (0.22, -0.33), (0.22, 0.33)):
        back.append(tube([(x * 1.02 - 0.03, y, bz + 0.15), (x * 0.94 - 0.03, y * 1.5, bz + 0.7), (x * 0.86 - 0.03, y * 2.05, -0.72)], 0.018, br))
root = empty()
fr = empty(); fr.parent = root; bk = empty(); bk.parent = root
for o in front: o.parent = fr
for o in back:
    if o.parent is None: o.parent = bk
fr.location.x = apart * 0.5; bk.location.x = -apart * 0.5
world(hdri=LIB + 'skies/brown_photostudio_02.exr', strength=1.0, rot=math.radians(20)) if os.path.exists(LIB + 'skies/brown_photostudio_02.exr') else world(hdri=[LIB + 'skies/' + f for f in os.listdir(LIB + 'skies') if 'photostudio' in f][0], strength=1.0, rot=math.radians(20))
area((3, -7, 6), (0, 0, 0), 520, 'fff2da', 4); area((-6, 3, 3), (0, 0, 0), 300, 'ffd9a0', 3); area((0, -5, -5), (0, 0, -1), 90, 'bfeadb', 5)
H = round(W * 0.76); setup(W, H, spp, 'AgX - Punchy', exposure=0.55); cam = camera((0, -17, -1.5), (-0.1, 0, -0.42), 98)
S = bpy.context.scene; out = {}
for i, y in enumerate(yaws):
    root.rotation_euler = (0, 0, math.radians(y)); bpy.context.view_layer.update()
    pr = lambda v: [round(c, 4) for c in ((lambda q: (q.x, 1 - q.y))(world_to_camera_view(S, cam, root.matrix_world @ Vector(v))))]
    out[i] = dict(yaw=y, prop=pr((-2.12, 0, 0)), pt=pr((-2.12, 0, 0.62)), ps=pr((-2.12, -0.62, 0)), nose=pr((2.3, 0, 0)), green=pr((1.1, -1.05, 0.2)), gold=pr((-1.1, -0.98, 0.2)), seam=pr((-0.28, -1.05, 0.1)), tow=pr((-2.3, 0, 0)), axis=pr((1, 0, 0)), mid=pr((0, 0, 0)))
    shoot('%s-%02d' % (name, i))
json.dump(out, open(OUT + name + '.json', 'w'))
