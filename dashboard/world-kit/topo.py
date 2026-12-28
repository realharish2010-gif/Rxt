"""Hills as a paper relief model: stacked sheets cut along contour lines, each with a gilded edge."""
from studio import *
from contourpy import contour_generator

def paper(name, col, edge='e7b23c', edge_rough=0.32):
    """Coloured card on top, gilded where the sheet was cut."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; out = nt.nodes['Material Output']
    top = nt.nodes['Principled BSDF']; top.inputs['Base Color'].default_value = lin(col); top.inputs['Roughness'].default_value = 0.72; top.inputs['Sheen Weight'].default_value = 0.25
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 26; n.inputs['Detail'].default_value = 8
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.16; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], top.inputs['Normal'])
    g = nt.nodes.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = lin(edge); g.inputs['Metallic'].default_value = 1; g.inputs['Roughness'].default_value = edge_rough
    geo = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.8
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['True Normal'], s.inputs[0]); nt.links.new(s.outputs['Z'], lt.inputs[0]); nt.links.new(lt.outputs[0], mix.inputs[0])
    nt.links.new(top.outputs[0], mix.inputs[1]); nt.links.new(g.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m

def blend(cols, t):
    t = max(0, min(1, t)) * (len(cols) - 1); i = min(int(t), len(cols) - 2); f = t - i
    a, b = [[int(c[k:k + 2], 16) for k in (0, 2, 4)] for c in (cols[i], cols[i + 1])]
    return ''.join('%02x' % round(x + (y - x) * f) for x, y in zip(a, b))

def relief(h, x0, x1, y0, y1, step=0.3, base=0.0, levels=14, cols=('0a3d29', '0c5a3c', '2f9468', '8fd0a6'), n=360, tag='r', edge='e7b23c', gap=0.0):
    """h(X, Y) gives the height; returns the stacked sheets and a function that finds the top of the pile at a point."""
    xs = np.linspace(x0, x1, n); ys = np.linspace(y0, y1, max(60, int(n * (y1 - y0) / (x1 - x0)))); X, Y = np.meshgrid(xs, ys); Z = h(X, Y)
    # a rim lower than everything closes every sheet at the edge of the model
    Z[0, :] = Z[-1, :] = Z[:, 0] = Z[:, -1] = -99
    gen = contour_generator(x=xs, y=ys, z=Z); objs = []
    for k in range(levels):
        lv = base + k * step; loops = gen.lines(lv + 1e-6)
        loops = [l for l in loops if len(l) > 8]
        if not loops: break
        c = bpy.data.curves.new(f'{tag}{k}', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = step / 2 * (1 - gap); c.bevel_depth = min(0.018, step * 0.12); c.bevel_resolution = 2
        for l in loops:
            pts = l[:-1] if np.allclose(l[0], l[-1]) else l
            # smooth and thin out the points
            for _ in range(2): pts = (np.roll(pts, 1, 0) + 2 * pts + np.roll(pts, -1, 0)) / 4
            s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True
            s.points.foreach_set('co', np.c_[pts, np.zeros(len(pts)), np.ones(len(pts))].ravel())
        o = bpy.data.objects.new(f'{tag}{k}', c); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, lv + step / 2)
        col = blend(cols, k / max(1, levels - 1)); c.materials.append(paper(f'paper_{col}_{edge}', col, edge)); objs.append(o)
    def top(x, y):
        z = float(h(np.array([[x]]), np.array([[y]]))[0, 0]); return base + (math.floor((z - base) / step) + 1) * step if z > base else base
    return objs, top

def bumps(seed, x0, x1, y0, y1, n, hmin, hmax, wmin, wmax, floor=0.0, keep=None):
    r = random.Random(seed); G = [(r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(hmin, hmax), r.uniform(wmin, wmax), r.uniform(wmin, wmax), r.uniform(0, 3.14)) for _ in range(n)]
    def f(X, Y):
        Z = np.full_like(X, floor, dtype=float)
        for cx, cy, hh, wx, wy, a in G:
            dx, dy = X - cx, Y - cy; u = dx * math.cos(a) + dy * math.sin(a); v = -dx * math.sin(a) + dy * math.cos(a)
            Z = Z + hh * np.exp(-(u / wx) ** 2 - (v / wy) ** 2)
        Z = Z + 0.12 * np.sin(X * 1.7 + Y * 0.6) * np.cos(Y * 1.3 - X * 0.4)
        return Z * keep(X, Y) if keep else Z
    return f
