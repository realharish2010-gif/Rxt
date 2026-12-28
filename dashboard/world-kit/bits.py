"""The little things that stand on the relief: paper trees, coin towers, the clinic, a film set, clouds, flags."""
from topo import *

def gilt(name, col, edge='f0bd45', side=None, lo=0.16, hi=0.9, rough=0.7):
    """Coloured card whose cut edge is dark and whose rim carries a thin gold line."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; out = nt.nodes['Material Output']; N = nt.nodes.new; L = nt.links.new
    top = nt.nodes['Principled BSDF']; top.inputs['Roughness'].default_value = rough; top.inputs['Sheen Weight'].default_value = 0.2
    geo = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); L(geo.outputs['True Normal'], s.inputs[0])
    up = N('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = hi; L(s.outputs['Z'], up.inputs[0])
    rim = N('ShaderNodeMath'); rim.operation = 'GREATER_THAN'; rim.inputs[1].default_value = lo; L(s.outputs['Z'], rim.inputs[0])
    tc = N('ShaderNodeTexCoord'); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 22; n.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], n.inputs['Vector'])
    c = lin(col); d = lin(side) if side else [x * 0.42 for x in c[:3]] + [1]
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = d; mx.inputs[7].default_value = c; L(up.outputs[0], mx.inputs[0]); L(mx.outputs[2], top.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.02; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs['Normal'], top.inputs['Normal'])
    g = N('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = lin(edge); g.inputs['Metallic'].default_value = 1; g.inputs['Roughness'].default_value = 0.28
    sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L(rim.outputs[0], sub.inputs[0]); L(up.outputs[0], sub.inputs[1])
    mix = N('ShaderNodeMixShader'); L(sub.outputs[0], mix.inputs[0]); L(top.outputs[0], mix.inputs[1]); L(g.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    return m

def sheet(loops, z, t, m, bev=0.02, name='sheet'):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = max(0.001, t / 2 - bev); c.bevel_depth = bev; c.bevel_resolution = 1; c.offset = -bev
    for pts in loops:
        pts = np.asarray(pts, float); s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True
        s.points.foreach_set('co', np.c_[pts, np.zeros(len(pts)), np.ones(len(pts))].ravel())
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, z + t / 2); c.materials.append(m); return o

def smooth_loop(l, times=3):
    p = l[:-1] if np.allclose(l[0], l[-1]) else l
    for _ in range(times): p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
    return p

def hills(h, box, step=0.3, base=0.0, levels=14, cols=('0a3d29', '0c5a3c', '2f9468', '8fd0a6'), n=420, bev=0.022, tag='hill', edge='f0bd45'):
    x0, x1, y0, y1 = box
    xs = np.linspace(x0, x1, n); ys = np.linspace(y0, y1, max(60, int(n * (y1 - y0) / (x1 - x0)))); X, Y = np.meshgrid(xs, ys); Z = h(X, Y)
    Z[0, :] = Z[-1, :] = Z[:, 0] = Z[:, -1] = -99
    gen = contour_generator(x=xs, y=ys, z=Z); objs = []
    for k in range(levels):
        lv = base + k * step; loops = [smooth_loop(l) for l in gen.lines(lv + 1e-6) if len(l) > 10]
        if not loops: break
        col = blend(cols, k / max(1, levels - 1)); objs.append(sheet(loops, lv, step, gilt(f'gilt_{col}_{edge}', col, edge), bev, f'{tag}{k}'))
    def top(x, y):
        z = float(h(np.array([[x]], float), np.array([[y]], float))[0, 0]); return base + (math.floor((z - base) / step) + 1) * step if z > base else base
    return objs, top

def paper_tree(x, y, z, s=1.0, cols=('0d6a45', '3fae7a'), n=6, seed=0, lobes=9):
    r = random.Random(seed); parts = [cyl((0, 0, 0.32), 0.035, 0.64, gold_satin(), 16, bev=0.0)]
    for i in range(n):
        k = i / (n - 1); R = 0.5 * (1 - k * 0.82); a0 = r.random() * 6.28
        loop = [(math.cos(a) * R * (1 + 0.09 * math.cos(lobes * a + a0)), math.sin(a) * R * (1 + 0.09 * math.cos(lobes * a + a0))) for a in np.linspace(0, 2 * math.pi, 90, endpoint=False)]
        col = blend(cols, k); parts.append(sheet([loop], 0.42 + i * 0.2, 0.09, gilt(f'gilt_{col}_f0bd45', col), 0.012, 'leaf'))
    return group(parts, (x, y, z), (0, 0, r.random() * 6), s)

_coin = {}
def coin_mesh(r=0.42, t=0.09):
    key = (r, t)
    if key in _coin and _coin[key].name in bpy.data.meshes: return _coin[key]
    n = 120; v = []; f = []; prof = [(0.0001, t), (0.80, t), (0.84, t * 1.18), (0.95, t * 1.18), (1.0, t * 0.95), (1.0, 0.05 * t), (0.95, 0), (0.0001, 0)]
    for i in range(n):
        a = 2 * math.pi * i / n; reed = 1 - (0.012 if i % 2 else 0)
        for j, (pr, pz) in enumerate(prof): q = reed if j in (4, 5) else 1; v.append((pr * r * q * math.cos(a), pr * r * q * math.sin(a), pz))
    m = len(prof)
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(m - 1): f.append((i * m + j + 1, i2 * m + j + 1, i2 * m + j, i * m + j))
    me = bpy.data.meshes.new('coin'); me.from_pydata(v, [], f); me.validate(); me.materials.append(gold()); me.update(); _coin[key] = me; return me
def coin(loc, rot=(0, 0, 0), r=0.42, t=0.09):
    o = bpy.data.objects.new('coin', coin_mesh(r, t)); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def tower(x, y, z, n, r=0.42, seed=0, t=0.09):
    q = random.Random(seed); return [coin((x + q.uniform(-.03, .03) * r * 2, y + q.uniform(-.03, .03) * r * 2, z + i * t * 1.2), (0, 0, q.random() * 6), r, t) for i in range(n)]

def clinic(loc, rz=0.0, s=1.0, lit=2.0):
    wall = mat('wall', 'f4eddb', 0.7, bump=0.08, scale=40); roof = gilt('gilt_roof', '0a6a48'); g = gold_satin(); glow = mat('glow%s' % lit, 'ffd27a', 0.3, emit=lit); dark = mat('door', '0a5238', 0.4)
    p = [cube((0, 0, 0.7), (2.4, 1.5, 1.4), wall, 0.03), cube((0, 0, 0.06), (2.8, 1.9, 0.12), gilt('gilt_step', 'e6dcc2'), 0.02), cube((0, 0, 1.46), (2.7, 1.8, 0.12), g, 0.02)]
    p.append(sheet([[(-1.35, -0.9), (1.35, -0.9), (1.35, 0.9), (-1.35, 0.9)]], 1.52, 0.16, roof, 0.03)); p.append(sheet([[(-1.05, -0.66), (1.05, -0.66), (1.05, 0.66), (-1.05, 0.66)]], 1.68, 0.16, roof, 0.03)); p.append(sheet([[(-.72, -0.4), (.72, -0.4), (.72, 0.4), (-.72, 0.4)]], 1.84, 0.16, roof, 0.03))
    for x in (-0.82, 0.82):
        p.append(cube((x, -0.76, 0.72), (0.5, 0.05, 0.62), g, 0.01)); p.append(cube((x, -0.785, 0.72), (0.42, 0.04, 0.54), glow, 0.005)); p.append(cube((x, -0.8, 0.72), (0.03, 0.05, 0.54), g, 0.0)); p.append(cube((x, -0.8, 0.72), (0.42, 0.05, 0.03), g, 0.0))
    p.append(cube((0, -0.76, 0.5), (0.52, 0.06, 0.86), g, 0.02)); p.append(cube((0, -0.79, 0.5), (0.44, 0.05, 0.8), dark, 0.01)); p.append(ball((0.14, -0.83, 0.48), 0.025, g, 16))
    for i in range(7): p.append(cube((-0.39 + i * 0.13, -0.98, 1.06), (0.13, 0.42, 0.05), mat('aw1', '0a6a48', 0.6) if i % 2 else mat('aw2', 'f6f0e0', 0.6), 0.01, (math.radians(24), 0, 0)))
    p.append(cyl((0, 0, 2.2), 0.03, 0.5, g, 12, bev=0)); p.append(coin((0, 0.05, 2.75), (math.radians(90), 0, 0), 0.36, 0.09))
    p.append(cube((0, -0.06, 2.75), (0.13, 0.05, 0.38), dark, 0.015)); p.append(cube((0, -0.06, 2.75), (0.38, 0.05, 0.13), dark, 0.015))
    p.append(text('RXT', 0.26, g, 0.02, 0.004, (0, -0.93, 1.32), (math.radians(90), 0, 0), PUB_FONT))
    return group(p, loc, (0, 0, rz), s)
PUB_FONT = os.environ.get('WORLD_FONT', BUDDY_KIT + '/../assets/Poppins-Bold.ttf')

def film_set(loc, rz=0.0, s=1.0, lit=3.0):
    """A tiny studio: a paper backdrop, a coin on a stand, two lamps, a camera on legs."""
    blk = mat('blk', '161c19', 0.45); g = gold_satin(); p = []
    p.append(cube((0, 0.9, 1.0), (2.2, 0.06, 2.0), mat('drop', 'e58f6c', 0.7), 0.02)); p.append(cube((0, 0.2, 0.03), (2.2, 1.4, 0.06), mat('drop', 'e58f6c', 0.7), 0.02))
    p.append(cyl((0, 0.3, 0.2), 0.42, 0.3, mat('stand', 'f4eddb', 0.6), 64, bev=0.02)); pass
    for x in (-1.15, 1.15):
        p += [cyl((x, -0.35, 0.75), 0.025, 1.5, blk, 12, bev=0), cyl((x, -0.35, 0.02), 0.2, 0.04, blk, 24)]
        p.append(cube((x * 0.96, -0.3, 1.6), (0.5, 0.12, 0.42), blk, 0.03, (math.radians(-14), 0, math.radians(-28 if x > 0 else 28) * -1))); p.append(cube((x * 0.93, -0.235, 1.58), (0.42, 0.04, 0.34), mat('softbox%s' % lit, 'fff1cf', 0.3, emit=lit), 0.01, (math.radians(-14), 0, math.radians(-28 if x > 0 else 28) * -1)))
    for a in (0.2, 2.3, 4.4): p.append(cyl((0.35 + math.cos(a) * 0.16, -1.5 + math.sin(a) * 0.16, 0.38), 0.02, 0.8, blk, 10, (math.sin(a) * -0.36, math.cos(a) * 0.36, 0), 0))
    p.append(cube((0.35, -1.5, 0.95), (0.3, 0.52, 0.34), blk, 0.03)); p.append(cyl((0.35, -1.12, 0.96), 0.12, 0.3, g, 40, (math.radians(90), 0, 0), 0.01))
    for y in (-1.62, -1.34): p.append(cyl((0.35, y, 1.25), 0.15, 0.08, g, 40, (0, math.radians(90), 0), 0.01))
    return group(p, loc, (0, 0, rz), s)

def cloud(loc, s=1.0, seed=0, n=12, m=None):
    """A cotton cloud: many soft balls melted into one."""
    q = random.Random(seed); objs = []
    for i in range(n):
        k = i / (n - 1) * 2 - 1; r = (1 - abs(k) ** 1.7) * 0.75 + 0.28
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(k * 1.9 + q.uniform(-.12, .12), q.uniform(-.35, .35), r * 0.62 * q.uniform(.6, 1.1) + q.uniform(-.05, .12)), radius=r * q.uniform(0.75, 1.0)); objs.append(bpy.context.object)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object
    md = o.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = 0.045
    sm = o.modifiers.new('s', 'SMOOTH'); sm.iterations = 6
    tx = bpy.data.textures.new('cl%d' % seed, 'CLOUDS'); tx.noise_scale = 0.28; tx.noise_depth = 5
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = 0.2; d.mid_level = 0.45
    o.data.materials.clear(); o.data.materials.append(m or mat('cotton', 'fbf7ee', 0.95, sss=0.55, sheen=0.5)); bpy.ops.object.shade_smooth()
    o.location = loc; o.scale = (s, s, s * 0.9); return o
