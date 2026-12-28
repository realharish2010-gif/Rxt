"""RXT studio renders, round 2: stone, glass and engraved gold under soft boxes. Blender (bpy) + Cycles on the CPU."""
import bpy, bmesh, math, os, random, sys, time
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
LIB = os.environ.get('RXT_LIB', '../../reel_helpers/set-library/'); OUT = os.environ.get('RXT_OUT', 'work/out/')
os.makedirs(OUT, exist_ok=True)
D = bpy.data
def lin(h):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return [f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def link(o): bpy.context.scene.collection.objects.link(o); return o
def node_mat(name):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF'], nt.nodes['Material Output']
def image(path, raw=False):
    i = D.images.load(path); i.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; return i
def from_array(a, name):
    """a float height map as an image, 0..1"""
    h, w = a.shape; i = D.images.new(name, w, h, float_buffer=True, is_data=True); px = np.ones((h, w, 4), 'float32'); px[..., 0] = px[..., 1] = px[..., 2] = a; i.pixels.foreach_set(px.ravel()); i.pack(); return i
def gold(name='gold', col='d9b169', rough=0.2, height=None, depth=0.01, aniso=0.0, edge='f4dca0'):
    m, nt, b, out = node_mat(name); i = b.inputs; i['Metallic'].default_value = 1; i['Base Color'].default_value = lin(col); i['Roughness'].default_value = rough; i['Specular Tint'].default_value = lin(edge)
    if aniso: i['Anisotropic'].default_value = aniso
    if height is not None:
        uv = nt.nodes.new('ShaderNodeUVMap'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = height; t.interpolation = 'Cubic'; t.extension = 'REPEAT'
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = depth
        nt.links.new(uv.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], i['Normal'])
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough + 0.12; r.inputs['To Max'].default_value = rough; nt.links.new(t.outputs[0], r.inputs['Value']); nt.links.new(r.outputs[0], i['Roughness'])
    return m
def glass(name='glass', tint='0f7a55', dens=1.6, rough=0.0, ior=1.5, shade='bff0d8'):
    m, nt, b, out = node_mat(name); nt.nodes.remove(b); g = nt.nodes.new('ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = rough; g.inputs['IOR'].default_value = ior
    v = nt.nodes.new('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value = lin(tint); v.inputs['Density'].default_value = dens
    lp = nt.nodes.new('ShaderNodeLightPath'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = lin(shade); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(g.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); nt.links.new(v.outputs[0], out.inputs['Volume']); return m
def lathe(name, prof, seg=256, m=None, closed=False, axis='X'):
    """a turned part: prof is a list of (along, radius); uv = (angle, distance along the profile)"""
    P = np.array(prof, float); n = len(P); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s /= s[-1]
    vs, fs, uv = [], [], []
    for j in range(seg):
        a = j / seg * 2 * math.pi
        for x, r in P: vs.append((x, r * math.cos(a), r * math.sin(a)))
    for j in range(seg):
        k = (j + 1) % seg
        for i in range(n - 1 if not closed else n):
            q = (i + 1) % n; fs.append((j * n + i, j * n + q, k * n + q, k * n + i)); uv += [(j / seg, s[i]), (j / seg, s[q] if q else 1), ((j + 1) / seg, s[q] if q else 1), ((j + 1) / seg, s[i])]
    me = D.meshes.new(name); me.from_pydata(vs, [], fs); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(uv, 'float32').ravel()); me.validate(); me.update(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(D.objects.new(name, me))
    if m: me.materials.append(m)
    return o
def box(loc, size, power, col='ffffff', look=(0, 0, 0), spread=None, shape='RECTANGLE', vis=True):
    l = D.lights.new('box', 'AREA'); l.shape = shape; l.size = size[0]; l.size_y = size[1]; l.energy = power; l.color = lin(col)[:3]
    if spread: l.spread = math.radians(spread)
    o = link(D.objects.new('box', l)); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = vis; return o
def sky(name='studio_small_09', strength=0.4, rot=0, tint=None):
    w = D.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[1].default_value = strength
    if name:
        t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = D.images.load(LIB + 'skies/' + name + '.exr'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
        if tint:
            x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[7].default_value = lin(tint); nt.links.new(t.outputs[0], x.inputs[6]); nt.links.new(x.outputs[2], bg.inputs[0])
        else: nt.links.new(t.outputs[0], bg.inputs[0])
    else: bg.inputs[0].default_value = lin(tint or '000000')
def camera(loc, look, lens=85, fstop=None, focus=None):
    c = D.cameras.new('c'); c.lens = lens; o = link(D.objects.new('c', c)); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus or look) - Vector(loc)).length
    return o
def setup(w, h, spp=64, clear=True, look='AgX - Medium High Contrast', exposure=0.0, noise=0.02, bounces=10):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = bounces; c.glossy_bounces = 6; c.transmission_bounces = bounces; c.transparent_max_bounces = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.film_transparent_glass = False; s.render.film_transparent = clear
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.view_settings.view_transform = 'AgX'; s.view_settings.look = look; s.view_settings.exposure = exposure; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if clear else 'RGB'; s.render.use_persistent_data = True
def shoot(name):
    t = time.time(); bpy.context.scene.render.filepath = OUT + name + '.png'; bpy.ops.render.render(write_still=True); print(name, round(time.time() - t, 1), 's', flush=True)
def bake_mods(o):
    dg = bpy.context.evaluated_depsgraph_get(); return dg

def panel(loc, size, strength, col='ffffff', look=(0, 0, 0), grad=None):
    """a lit card that only glass and metal can see"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object; o.scale = (size[0], size[1], 1); o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    m = D.materials.new('panel'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], out.inputs[0]); e.inputs[0].default_value = lin(col); e.inputs[1].default_value = strength
    if grad:
        tc = nt.nodes.new('ShaderNodeTexCoord'); g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 2); nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], g.inputs[0]); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = strength; pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = grad; nt.links.new(g.outputs[1], pw.inputs[0]); nt.links.new(pw.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], e.inputs[1])
    o.data.materials.append(m); o.visible_camera = False; o.visible_diffuse = False; o.visible_shadow = False; return o
