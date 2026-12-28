"""RXT site renders: shared materials, lights and helpers. Blender 5.3 (bpy), Cycles on the CPU, clear background."""
import bpy, math, os, random, sys, time
import numpy as np
from mathutils import Vector, Matrix, Euler
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
LIB = ROOT + 'reel_helpers/set-library/'
PUB = ROOT + 'dashboard/public/'
OUT = os.environ.get('WORLD_OUT', '/tmp/rxt-world') + '/'            # the big pictures; export.py makes the site's from them
BUDDY_KIT = os.environ.get('BUDDY_KIT', '')                            # the folder with the coin buddy's buddy.py and kit.py
os.makedirs(OUT, exist_ok=True)

def lin(h):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return [f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]

def reset(seed=7):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    return bpy.context.scene

def mat(name, col='ffffff', rough=0.5, metal=0.0, coat=0.0, trans=0.0, ior=1.45, emit=0.0, sss=0.0, sheen=0.0, noise=0.0, scale=8, bump=0.0, col2=None, spec=0.5, coat_rough=0.05):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; c = lin(col); i = b.inputs
    i['Base Color'].default_value = c; i['Roughness'].default_value = rough; i['Metallic'].default_value = metal
    i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = coat_rough
    i['Transmission Weight'].default_value = trans; i['IOR'].default_value = ior; i['Specular IOR Level'].default_value = spec
    if sss: i['Subsurface Weight'].default_value = sss; i['Subsurface Radius'].default_value = (0.4, 0.25, 0.15); i['Subsurface Scale'].default_value = 0.3
    if sheen: i['Sheen Weight'].default_value = sheen; i['Sheen Roughness'].default_value = 0.4
    if emit: i['Emission Color'].default_value = c; i['Emission Strength'].default_value = emit
    if noise or bump:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 7
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        if noise:
            r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
            e[0].position, e[1].position = 0.38, 0.62
            e[0].color = lin(col2) if col2 else [x * (1 - noise) for x in c[:3]] + [1]; e[1].color = c
            nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], i['Base Color'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.03
            nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], i['Normal'])
    return m

def finish(o, m=None, bev=0.0, smooth=True, seg=4):
    if m: o.data.materials.append(m)
    if bev:
        md = o.modifiers.new('bevel', 'BEVEL'); md.width = bev; md.segments = seg; md.limit_method = 'ANGLE'
    if smooth and hasattr(o.data, 'polygons'):
        for p in o.data.polygons: p.use_smooth = True
        md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True
    return o

def cube(loc, size, m, bev=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return finish(o, m, bev)
def cyl(loc, r, d, m, v=96, rot=(0, 0, 0), bev=0.01):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); return finish(bpy.context.object, m, bev)
def ball(loc, s, m, seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc); o = bpy.context.object
    o.scale = (s,) * 3 if isinstance(s, (int, float)) else s; return finish(o, m)
def torus(loc, R, r, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=R, minor_radius=r, major_segments=128, minor_segments=24); return finish(bpy.context.object, m)
def lathe(pts, m, loc=(0, 0, 0), rot=(0, 0, 0), seg=160):
    """pts: (radius, height) from bottom to top."""
    n = len(pts); v = []; f = []
    for k in range(seg):
        a = 2 * math.pi * k / seg; ca, sa = math.cos(a), math.sin(a)
        v += [(r * ca, r * sa, z) for r, z in pts]
    for k in range(seg):
        k2 = (k + 1) % seg
        for j in range(n - 1): f.append((k * n + j, k2 * n + j, k2 * n + j + 1, k * n + j + 1))
    me = bpy.data.meshes.new('lathe'); me.from_pydata(v, [], f); me.validate(); me.update()
    o = bpy.data.objects.new('lathe', me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    bpy.context.view_layer.objects.active = o
    return o
def tube(pts, r, m, cyclic=False):
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 8; c.use_fill_caps = True; c.resolution_u = 24
    s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for p, co in zip(s.bezier_points, pts): p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('tube', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
def text(body, size, m, depth=0.02, bev=0.004, loc=(0, 0, 0), rot=(0, 0, 0), font=None, align='CENTER'):
    c = bpy.data.curves.new('text', 'FONT'); c.body = body; c.size = size; c.extrude = depth; c.bevel_depth = bev; c.bevel_resolution = 3; c.align_x = align; c.align_y = 'CENTER'
    if font: c.font = bpy.data.fonts.load(font)
    o = bpy.data.objects.new('text', c); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; c.materials.append(m); return o
def empty(loc=(0, 0, 0)):
    o = bpy.data.objects.new('empty', None); bpy.context.scene.collection.objects.link(o); o.location = loc; return o
def group(parts, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0):
    root = empty()
    for p in parts:
        if p.parent is None: p.parent = root
    root.location = loc; root.rotation_euler = rot; root.scale = (s,) * 3; return root
def prop(name, loc=(0, 0, 0), rz=0.0, s=1.0, h=None, w=None):
    """A scanned object from the repo's own free (CC0) library, standing on loc."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=LIB + 'models/' + name + '.glb')
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
    lo = Vector(map(min, *pts)); hi = Vector(map(max, *pts)); size = hi - lo
    k = s if not (h or w) else (h / size.z if h else w / size.x)
    root = empty(); mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for o in new:
        if o.parent is None: o.parent = root; o.matrix_parent_inverse = Matrix.Translation(-mid)
    root.scale = (k,) * 3; root.location = loc; root.rotation_euler = (0, 0, rz); return root

def area(loc, look, power, col='ffffff', size=2.0, sy=None):
    l = bpy.data.lights.new('area', 'AREA'); l.energy = power; l.color = lin(col)[:3]; l.size = size
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new('area', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def sun(rot, power, col='ffffff', angle=3):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = lin(col)[:3]; l.angle = math.radians(angle)
    o = bpy.data.objects.new('sun', l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]; return o
def world(col='202824', strength=1.0, top=None, hdri=None, rot=0.0):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    bg.inputs['Color'].default_value = lin(col); bg.inputs['Strength'].default_value = strength
    if top:
        tc = nt.nodes.new('ShaderNodeTexCoord'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position = 0.42; e[0].color = lin(col); e[1].position = 0.75; e[1].color = lin(top)
        nt.links.new(tc.outputs['Generated'], s.inputs[0]); mt = nt.nodes.new('ShaderNodeMapRange'); mt.inputs[1].default_value = -1; mt.inputs[2].default_value = 1
        nt.links.new(s.outputs['Z'], mt.inputs[0]); nt.links.new(mt.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs['Color'])
    if hdri:
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdri); nt.links.new(env.outputs['Color'], bg.inputs['Color'])
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot
        nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    return w
def camera(loc, look, lens=70, ortho=None, fstop=None, focus=None):
    c = bpy.data.cameras.new('cam'); c.lens = lens
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    o = bpy.data.objects.new('cam', c); S = bpy.context.scene; S.collection.objects.link(o); S.camera = o; o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus or look) - Vector(loc)).length
    return o
def setup(w, h, samples=64, look='AgX - Medium High Contrast', view='AgX', exposure=0.0, clear=True, bounces=8, glass=False):
    S = bpy.context.scene; r = S.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = w, h; r.film_transparent = clear
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if clear else 'RGB'; r.use_persistent_data = True
    c = S.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 5; c.transmission_bounces = 8 if glass else 3; c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6.0; c.film_transparent_glass = glass
    S.view_settings.view_transform = view
    try: S.view_settings.look = look
    except TypeError as e: print('look', e)
    S.view_settings.exposure = exposure
    return S
def shoot(name, frame=None):
    S = bpy.context.scene; t = time.time(); S.render.filepath = OUT + name + '.png'; bpy.ops.render.render(write_still=True); print('%s %.1fs' % (name, time.time() - t), flush=True)
def bounds(objs):
    bpy.context.view_layer.update(); pts = [o.matrix_world @ Vector(c) for o in objs if o.type in ('MESH', 'CURVE', 'FONT') for c in o.bound_box]
    return Vector(map(min, *pts)), Vector(map(max, *pts))

# ---- the house materials
def gold(): return mat('gold', 'f0b93a', 0.2, 1.0, coat=0.3)
def gold_satin(): return mat('gold_satin', 'e9ad35', 0.36, 1.0, coat=0.15, bump=0.06, scale=60)
def gold_dark(): return mat('gold_dark', 'b87d1c', 0.34, 1.0)
def emerald(): return mat('emerald', '07734a', 0.12, 0.0, coat=1.0, coat_rough=0.03, sss=0.08)
def chalk(): return mat('chalk', 'f1efe4', 0.55)
def ink(): return mat('ink', '0b1410', 0.4)
