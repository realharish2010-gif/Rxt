"""Inked Cutout Diorama kit: stylised bevelled miniature worlds, flat inked 2D cutout characters
standing in them, detailed vehicles, and the 3D effects (tyre smoke, skid marks, gravel, dust).

    import inked
    inked.look()                                    # grade, bloom, caption finish
    kind = inked.opening()                          # "vehicle" or "run": this Reel's opening (50/50)
    inked.sky("day"); inked.sun("day"); inked.ground("dirt")
    inked.house(...), inked.tree(...), inked.lantern(...), inked.sign(...).text("...")
    c = inked.Cutout("ravi", loc, look=dict(hair="quiff", outfit="jacket", outfit_col="#2C3C70"))
    c.face(1, eyes="smug", mouth="smirk"); c.gesture(10, "finger", "left"); c.talk(10, 40)
    c.run(1, 45, to=(4, 0)); inked.run_gravel(c, 1, 45)
    car = inked.Roadster(paint="#9E1B2B"); car.skid_in(1, 40, start=(-9, -1), stop=(0, 0), yaw0=0, yaw1=28)
    c.ride(car); ...
    inked.ready(FRAMES); D.finish(); inked.finish(D, FRAMES)   # cutouts keyed, filmed, face every camera

Everything is computed from the frame number with fixed seeds (any frame renders the same on any machine).
"""
import os, math, random, zlib, json, tempfile
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, render
import cutout as CUT
import setlib as SL                    # scanned objects and photographed surfaces, repainted by hand for this style

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
SERIF = os.path.join(ASSETS, "PlayfairDisplay-ExtraBold.ttf")
FPS = 30

# times of day: key colour, key strength, key elevation, sky top, sky horizon, world strength,
# haze, character tint, head shade
TIMES = {
    "day":    dict(key="FFE3B8", power=3.6, elev=48, top="4F91CC", hor="B8C8DA", world=1.0, haze="C4BABF", tint="FFF8EE", shade="day"),
    "sunset": dict(key="FFB070", power=3.2, elev=10, top="F6BC73", hor="F9E599", world=0.9, haze="E9B98C", tint="FFD9B0", shade="day"),
    "night":  dict(key="9FB4FF", power=0.5, elev=40, top="161D4A", hor="1B2B81", world=0.35, haze="1B2B81", tint="A8B4E0", shade="night"),
    "interior_warm": dict(key="FFD8A0", power=2.2, elev=30, top="722B2C", hor="561B26", world=0.25, haze="561B26", tint="FFD8A0", shade="day"),
    "interior_cool": dict(key="CFE0FF", power=2.0, elev=35, top="1D255A", hor="1D255A", world=0.3, haze="1D255A", tint="A8B4E0", shade="night"),
}


def lin(h):
    return tuple(kit.rgb(h.lstrip("#")))


# the brand mascot, Mr. Fino (a camel in a green FINO cap, green polo with yellow trim, khaki cargo
# shorts; drawn by mascot.py). He is the main character of every Reel in this style.
MR_FINO = dict(species="camel")


# ------------------------------------------------------------------ the opening rule
def opening():
    """This Reel's opening, 50/50 over Reels: "vehicle" (a character arrives in a vehicle: a skid,
    tyre smoke, gravel) or "run" (a character runs in, gravel kicking up, with one dominant 3D thing
    pulling the eye). Fixed per Reel (from its folder name), so every render machine agrees.
    RXT_INKED_OPENING=vehicle|run overrides it for a test."""
    kind = os.environ.get("RXT_INKED_OPENING")
    if kind not in ("vehicle", "run"):
        name = os.path.basename(os.path.normpath(os.getcwd()))
        kind = "vehicle" if zlib.crc32(name.encode()) % 2 == 0 else "run"
    try:
        with open("opening.json", "w") as fh:
            json.dump({"opening": kind}, fh)
    except OSError:
        pass
    print(f"INKED_OPENING {kind}", flush=True)
    return kind


# ------------------------------------------------------------------ look
def look(samples=20):
    """Grade (lifted blue-violet shadows, cream-gold highlights, soft vignette), bloom on practicals,
    no grain; captions with a 3 px black outline and a soft drop shadow, never graded."""
    S = bpy.context.scene
    S.view_settings.view_transform = "AgX"
    try:
        S.view_settings.look = "AgX - Base Contrast"
    except TypeError:
        pass
    c = S.cycles
    c.samples = samples; c.adaptive_threshold = 0.02
    c.diffuse_bounces = 2; c.glossy_bounces = 1; c.transmission_bounces = 2; c.volume_bounces = 0
    c.sample_clamp_indirect = 5.0
    S.render.motion_blur_shutter = 0.4
    lift = np.array([0x3A, 0x40, 0x70], np.float32) / 255
    gain = np.array([0xFF, 0xF4, 0xE4], np.float32) / 255

    def grade(a):
        rgb = a[..., :3]
        lum = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        sh = np.clip(1 - lum * 2.2, 0, 1)
        rgb = rgb + sh * lift * 0.16                                  # never pure black: violet-blue floor
        hi = np.clip((lum - 0.55) / 0.45, 0, 1)
        rgb = rgb * (1 - hi * 0.06) + hi * 0.06 * gain                # highlights roll into cream
        h, w = rgb.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
        rgb = rgb * (1 - 0.18 * np.clip((r - 0.35) / 0.65, 0, 1) ** 1.6)[..., None]
        out = a.copy(); out[..., :3] = np.clip(rgb, 0, 1)
        return out

    def composite(base, top):
        """Captions: 3 px black outline (in the text layer) + black drop shadow 3 px down,
        7 px blur, 70%. Rows run bottom-up."""
        hgt = base.shape[0]
        al = top[..., 3]
        sh = np.clip(np.roll(render._blur(al, 7 * hgt / 1920 / 2), -int(3 * hgt / 1920), axis=0) * 0.7, 0, 0.7)
        out = base.copy()
        out[..., :3] *= (1 - sh[..., None])
        a = al[..., None]
        out[..., :3] = top[..., :3] * a + out[..., :3] * (1 - a)
        out[..., 3] = 1
        return out

    render.GRADE, render.FINISH = grade, None
    render.composite = composite


# ------------------------------------------------------------------ materials (section 5)
def _noise_mat(name, col, rough, metal=0.0, var=0.06, scale=3.0, coat=0.0, emit=None, estr=0.0,
               sss=0.0, trans=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    base = lin(col)
    if var:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 1.5
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        rp = N.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = tuple(max(0, x * (1 - var * 2)) for x in base[:3]) + (1,)
        rp.color_ramp.elements[1].color = tuple(min(1, x * (1 + var)) for x in base[:3]) + (1,)
        rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.65
        nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = base
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.04
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit); b.inputs["Emission Strength"].default_value = estr
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if trans:
        b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.45
    return m


def paint(col, rough=0.62):        return _noise_mat(f"paint_{col}", col, rough, var=0.065)
def plaster(col="EEDDBB"):
    """Hand-painted plaster: soft brush patches and trowel marks in this colour."""
    return SL.surface("beige_wall_001", 2.2, tint=col.lstrip("#"), relief=1.6, coords="object", name=f"plaster_{col}")
def dark_wood(col="5A2A22"):
    """Painted timber with a brushed grain."""
    return SL.surface("wood_table_worn", 1.3, tint=col.lstrip("#"), keep=0.35, relief=1.6, coords="object", name=f"dwood_{col}")
def stone(col="B8A592"):           return SL.surface("stone_block_wall", 1.6, tint=col.lstrip("#"), keep=0.35, relief=2.0, coords="object", name=f"stone_{col}")
def brick(col="B5653F"):           return SL.surface("red_brick_03", 1.4, tint=col.lstrip("#"), keep=0.35, relief=2.0, coords="object", name=f"inkbrick_{col}")
def foliage(col="5E9A3E"):         return _noise_mat(f"leaf_{col}", col, 0.65, var=0.12, scale=2.5, sss=0.15)
def fabric(col="B5283A"):          return SL.surface("rough_linen", 0.7, tint=col.lstrip("#"), relief=2.0, sheen=0.5, coords="object", name=f"fab_{col}")
def gold():                        return _noise_mat("gold", "E7BB83", 0.3, metal=1.0, var=0.03)
def chrome():                      return _noise_mat("chrome", "ECECF2", 0.1, metal=1.0, var=0.0)
def ceramic(col="F6F2EA"):         return _noise_mat(f"ceramic_{col}", col, 0.2, var=0.02, coat=0.5)
def rubber():                      return _noise_mat("rubber", "1E1B1E", 0.75, var=0.0)
def car_paint(col):                return _noise_mat(f"carpaint_{col}", col, 0.32, metal=0.15, var=0.0, coat=1.0)
def glass_glow(col="FFD58A", strength=2.5):
    return _noise_mat(f"glassglow_{col}_{strength}", col, 0.1, var=0.02, emit=col, estr=strength)
def glass():                       return _noise_mat("glass", "DDE6EE", 0.03, var=0.0, trans=1.0)
def skin(col="F2B8A8"):            return _noise_mat(f"skin_{col}", col, 0.5, var=0.06, sss=0.4)


# ------------------------------------------------------------------ geometry (chunky, bevelled)
def box(loc, size, m, rz=0.0, bevel=0.03, seg=3, rot=None):
    """A bevelled box: bevel width = bevel x its smallest side (spec: 2-4%), 2-3 segments."""
    o = kit._new("Cube", lambda bm: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)), calc_uvs=True), loc, rot or (0, 0, rz))
    md = o.modifiers.new("bev", "BEVEL"); md.width = max(0.004, bevel * min(size)); md.segments = seg
    md.limit_method = "ANGLE"
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ball(loc, r, m, scale=(1, 1, 1), sub=3):
    o = kit._new("Icosphere", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, calc_uvs=True), loc)
    o.scale = scale
    return kit._finish(o, m, smooth=True)


def cyl(loc, r, d, m, verts=32, rot=(0, 0, 0), bevel=0.25):
    o = kit._new("Cylinder", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=d, calc_uvs=True), loc, rot)
    if bevel:
        md = o.modifiers.new("bev", "BEVEL"); md.width = min(r, d) * bevel; md.segments = 3; md.limit_method = "ANGLE"
    return kit._finish(o, m, smooth=True)


def torus(loc, R, r, m, rot=(0, 0, 0), maj=48, mn=12):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=R, minor_radius=r,
                                     major_segments=maj, minor_segments=mn)
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    return o


def pivot(objs, loc, rz):
    """Parent objs to an empty, then place/rotate the whole group (build at the origin facing -y)."""
    e = kit.empty(loc, "pivot")
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.rotation_euler = (0, 0, rz)
    return e


class _Collect:
    """with _Collect() as c: ... -> c.objs = everything built inside."""
    def __enter__(self):
        self.before = set(bpy.data.objects); return self

    def __exit__(self, *a):
        self.objs = [o for o in bpy.data.objects if o not in self.before]
        return False


# ------------------------------------------------------------------ world: sky, sun, ground
def sky(time="day", top=None, horizon=None, strength=None, haze=1.0):
    """Vertical gradient sky (section 2.7) for this place, plus its aerial-haze colour."""
    T = TIMES[time]
    w = bpy.data.worlds.new(f"sky_{time}"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = lin(horizon or T["hor"]); rp.color_ramp.elements[0].position = 0.0
    rp.color_ramp.elements[1].color = lin(top or T["top"]); rp.color_ramp.elements[1].position = 0.55
    nt.links.new(sp.outputs["Z"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], N["Background"].inputs["Color"])
    N["Background"].inputs["Strength"].default_value = T["world"] if strength is None else strength
    render.fog_world(w, lin(T["haze"]), haze)
    return w


def sun(time="day", az=-52.0, elev=None, power=None, angle=5.0):
    """The key light: a soft sun (3-6 deg) from frame left or right. az: degrees round Z."""
    T = TIMES[time]
    e = T["elev"] if elev is None else elev
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(90 - e), 0, math.radians(az)))
    L = bpy.context.object.data
    L.energy = T["power"] if power is None else power
    L.color = lin(T["key"])[:3]; L.angle = math.radians(angle)
    return bpy.context.object


def rim(loc, target, power=220, col="FFB070", size=2.5):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object; o.data.energy = power; o.data.size = size; o.data.color = lin(col)[:3]
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def ground(kind="dirt", size=200, loc=(0, 10, 0), cols=None):
    """Warm, mid-value, low-detail ground: dirt (default, #C48C59 / #9C5D40), pavement, floor, carpet."""
    pal = {"dirt": ("dirt", 3.0, "C08A58"), "pavement": ("cobblestone_floor_08", 1.5, "BFA07E"), "floor": ("herringbone_parquet", 2.2, "9A6444"),
           "carpet": ("fabric_pattern_05", 1.6, "8A3040"), "grass": ("grass_path_2", 3.2, "79A64A"), "tiles": ("terracotta_floor_tiles", 2.0, "C27A50"),
           "sand": ("coast_sand_01", 3.0, "E2C08A"), "bricks": ("red_brick_pavers", 2.2, "B5714C")}
    sid, sz, col = pal.get(kind, pal["dirt"])
    if cols:
        col = cols[-1].lstrip("#")
    m = SL.surface(sid, sz, tint=col, keep=0.35, relief=2.2, name=f"ground_{kind}_{col}")
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    g = bpy.context.object; g.name = "ground"; g.data.materials.append(m)
    return g


def verge(area, keep=(), seed=1, flowers=True):
    """Living edges for a place: tufts of grass, small stones, fallen leaves and wild flowers over
    area=(x0, x1, y0, y1), leaving the keep spots [(x, y, r)] and the middle ground open."""
    rng = random.Random(seed); x0, x1, y0, y1 = area
    spots = []
    for _ in range(int((x1 - x0) * (y1 - y0) * 1.1)):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if all(math.hypot(x - a, y - b) > r for a, b, r in keep):
            spots.append((x, y, rng.uniform(0.10, 0.3)))
    for k, (x, y, r) in enumerate(spots):
        SL.grass((x - r, x + r, y - r, y + r), density=900, h=rng.uniform(0.09, 0.2), col=rng.choice(["7DB24C", "5E9A3E", "94B052"]), seed=seed + k)
        if flowers and rng.random() < 0.35:
            c = paint(rng.choice(["F2C84B", "E8637A", "F6F2EA", "8E7CD8"]))
            for _ in range(rng.randint(2, 5)):
                ball((x + rng.uniform(-r, r), y + rng.uniform(-r, r), rng.uniform(0.12, 0.24)), 0.028, c, scale=(1, 1, 0.6), sub=2)
    st = stone("A8968A")
    for _ in range(len(spots) // 2 + 2):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if all(math.hypot(x - a, y - b) > r for a, b, r in keep):
            box((x, y, 0.03), (rng.uniform(.1, .3), rng.uniform(.1, .24), rng.uniform(.06, .16)), st, rz=rng.uniform(0, 3), bevel=0.35, seg=3)
    SL.dry_leaves(area, int((x1 - x0) * (y1 - y0) * 7), seed, col="C98A3A")


def pebbles(area=(-3.5, 3.5, -2.5, 4.0), n=160, seed=7):
    """Sparse 1-3 cm dark pebbles in the sharp zone (linked copies: cheap)."""
    rng = random.Random(seed)
    src = ball((0, 0, -5), 0.02, _noise_mat("pebble", "4A3A34", 0.8, var=0.1), sub=2)
    out = []
    for _ in range(n):
        o = kit.instance(src, (rng.uniform(area[0], area[1]), rng.uniform(area[2], area[3]), 0.004))
        s = rng.uniform(0.5, 1.6); o.scale = (s, s * rng.uniform(0.7, 1.2), s * 0.5)
        out.append(o)
    return out


def clouds(time="day", spots=((-30, 80, 30, 1.0), (10, 80, 36, 1.3), (40, 80, 26, 0.9)), seed=3):
    """Big soft cumulus, cream on top, lavender-grey underneath (coral bands at sunset)."""
    rng = random.Random(seed)
    top, under = {"day": ("F6E9D8", "969CAE"), "sunset": ("FBD9B0", "D57E61"), "night": ("3A4270", "1B2050")}.get(time, ("F6E9D8", "969CAE"))
    m = bpy.data.materials.new(f"glow_cloud_{time}"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = lin(under); rp.color_ramp.elements[0].position = 0.25
    rp.color_ramp.elements[1].color = lin(top); rp.color_ramp.elements[1].position = 0.7
    nt.links.new(sp.outputs["Z"], rp.inputs["Fac"])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], N["Material Output"].inputs["Surface"])
    out = []
    for (cx, cy, cz, s) in spots:
        for _ in range(30):                                   # big soft cores, then smaller billows piled on top
            u = rng.uniform(-1, 1); lift = (1 - u * u)
            out.append(ball((cx + u * 12 * s, cy + rng.uniform(-3, 3) * s, cz + rng.uniform(-1, 1 + 6 * lift) * s),
                            rng.uniform(1.6, 3.2 + 2.6 * lift) * s, m, scale=(1.15, 0.6, 0.85)))
    return out


# ------------------------------------------------------------------ set pieces
def hills(y=34.0, width=120, time="day", rows=3, seed=4):
    """What lies beyond every exterior: soft rolling hills in rows, each paler and bluer, with painted
    fields, hedges, little trees and tiny far houses. Never leave a bare horizon."""
    rng = random.Random(seed); hz = TIMES[time]["haze"]
    tones = ["7FA650", "8FAE72", "A3B79A", "B3BFB8"]
    if time == "night":
        tones = ["26345C", "2A3868", "2E3D74", "32427E"]
    elif time == "sunset":
        tones = ["A88A48", "BB9058", "CC9C70", "DBAA86"]
    far = lambda c: _noise_mat(f"far_{c}", c, 0.8, var=0.14, scale=1.2)      # no light inside the leaves: too far to see, slow to draw
    for r in range(rows):
        yy = y + r * 16; m = far(tones[r]) if r else SL.surface("grass_path_2", 7.0, tint=tones[0], relief=1.0, coords="object", name=f"hill_{time}")
        for k in range(int(width / 14) + 1):
            cx = -width / 2 + k * 14 + rng.uniform(-4, 4); hh = rng.uniform(2.6, 5.2) * (1 + r * 0.75)
            ball((cx, yy + rng.uniform(-3, 3), -0.6), 1.0, m, scale=(rng.uniform(10, 16), 8, hh), sub=4)
            for _ in range(5 if r == 0 else 3):
                u = rng.uniform(-0.75, 0.75); tx = cx + u * 11; tz = -0.6 + hh * math.sqrt(max(0.05, 1 - u * u)) - 0.25
                c = far("5E8A3E" if time == "day" else tones[r]); s_ = rng.uniform(0.5, 1.1)
                ball((tx, yy - 0.5, tz + s_ * 0.8), s_, c, scale=(1, 1, rng.uniform(1.0, 1.7)), sub=2)
            if r == 0 and rng.random() < 0.6:
                house(cx + rng.uniform(-3, 3), yy - 7.5, 2.4, 2.0, 2.0, wall="F2E6C8", detail=False, night=time == "night")


def barrel(loc=(0, 0, 0), r=1.4, w=2.4, col="8A5230"):
    """A big wooden barrel lying on its side along y: separate bulging staves, iron hoops with rivets, a
    planked head and a bung. Returns its pivot (centre): keyframe location and rotation_euler.y to roll it."""
    with _Collect() as c:
        n = 22; tones = [dark_wood(col), dark_wood("9A6238"), dark_wood("7A4628")]
        for k in range(n):
            a = k * math.tau / n; wd = math.tau * r / n * 0.98
            for q in range(6):                                       # each stave in six segments along the bulge
                t0, t1 = -0.5 + q / 6, -0.5 + (q + 1) / 6; f = lambda t: r * (1 - 0.62 * t * t)
                rm = (f(t0) + f(t1)) / 2; sl = math.atan2(f(t1) - f(t0), w / 6)
                box((math.cos(a) * rm, (t0 + t1) / 2 * w, math.sin(a) * rm), (0.1, w / 6 * 1.03, wd * rm / r), tones[(k * 7) % 3], bevel=0.12, seg=2, rot=(0, -a, 0) if abs(sl) < 9 else None)
        iron = paint("3A3A44", 0.4)
        for t in (-0.44, -0.24, 0.24, 0.44):
            torus((0, t * w, 0), r * (1 - 0.62 * t * t) + 0.045, 0.05, iron, rot=(math.pi / 2, 0, 0), mn=8)
            for k in range(6):
                a = k * math.tau / 6; ball((math.cos(a) * (r * (1 - 0.62 * t * t) + 0.1), t * w, math.sin(a) * (r * (1 - 0.62 * t * t) + 0.1)), 0.03, gold(), sub=2)
        for s in (-1, 1):
            cyl((0, s * w * 0.43, 0), r * 0.85, 0.06, dark_wood("7A4628"), rot=(math.pi / 2, 0, 0))
            for k in range(-3, 4):
                hh = 2 * math.sqrt(max(0.02, (r * 0.8) ** 2 - (k * r * 0.23) ** 2)); box((k * r * 0.23, s * w * 0.45, 0), (r * 0.225, 0.06, hh), tones[k % 3], bevel=0.12, seg=2)
    return pivot(c.objs, loc, 0)


def _roof(w, d, h, col, kind="gable"):
    """A roof of separate, slightly crooked clay tiles, with ridge tiles and a timber eave."""
    rng = random.Random(int(w * 100 + h * 10)); rise = 0.62 * d / 2 + 0.25; run = d / 2 + 0.3; a = math.atan2(rise, run); ln = math.hypot(rise, run)
    bm = bmesh.new(); cols = [paint(col, 0.7), paint(col[:4] + ("20" if col[4:] > "80" else "48"), 0.7), dark_wood("7A4630")]
    nx, ny = max(4, int(w / 0.26)), max(4, int(ln / 0.24))
    for side in (-1, 1):
        for j in range(ny):
            for i in range(nx + 1):
                x = -w / 2 - 0.15 + (i + (0.5 if j % 2 else 0)) * (w + 0.3) / nx; t = (j + 0.5) / ny
                if x > w / 2 + 0.2:
                    continue
                p = Vector((x, d / 2 + side * (run - t * run), h + t * rise + 0.05 + rng.uniform(0, 0.012)))
                M = Matrix.LocRotScale(p, Euler(((a - 0.09) * -side, rng.uniform(-0.05, 0.05), rng.uniform(-0.03, 0.03))).to_quaternion(), Vector(((w + 0.3) / nx * 0.96, 0.33, 0.045)))
                g = bmesh.ops.create_cube(bm, size=1, matrix=M); k = 1 if rng.random() < 0.3 else 0
                for f in {f for v in g["verts"] for f in v.link_faces}:
                    f.material_index = k
    me = bpy.data.meshes.new("roof"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("roof", me); bpy.context.scene.collection.objects.link(o)
    for m in cols[:2]:
        me.materials.append(m)
    md = o.modifiers.new("bev", "BEVEL"); md.width = 0.012; md.segments = 2
    for i in range(nx):
        cyl((-w / 2 + (i + 0.5) * w / nx, d / 2, h + rise + 0.07), 0.085, w / nx * 1.06, cols[0], verts=12, rot=(0, math.pi / 2, 0), bevel=0.15)
    box((0, -0.22, h + 0.02), (w + 0.36, 0.09, 0.12), cols[2], bevel=0.2)
    n = max(3, int(w / 0.5))
    for i in range(n):                                               # rafter tails
        box((-w / 2 + (i + 0.5) * w / n, -0.12, h - 0.06), (0.09, 0.34, 0.1), cols[2], bevel=0.2)
    for s in (-1, 1):                                                # gable ends
        bm = bmesh.new(); v = [bm.verts.new((s * w / 2, y, z)) for y, z in ((0, h), (d, h), (d / 2, h + rise - 0.03))]; bm.faces.new(v)
        me = bpy.data.meshes.new("gable"); bm.to_mesh(me); bm.free(); g = bpy.data.objects.new("gable", me); bpy.context.scene.collection.objects.link(g); me.materials.append(cols[2])
    return rise


def house(x, y, w=3.6, h=4.2, d=3.0, wall="EEDDBB", trim="722B2C", accent="B5283A", rz=0.0,
          door=True, awning=False, awning_b="F3E7D0", night=False, detail=True):
    """A richly made miniature house front (one dominant local colour + cream), built facing -y then
    turned by rz round its own front-centre (x, y): painted plaster on a course of real stones, corner
    quoins, a roof of separate crooked tiles, a chimney, panelled door with steps, windows with slatted
    shutters, curtains and a lit room, flower boxes full of leaves and blooms, a wall lantern, a
    drainpipe. Windows glow warmer at night. detail=False: a cheaper copy for far away."""
    wall, trim, accent = wall.lstrip("#"), trim.lstrip("#"), accent.lstrip("#"); rng = random.Random(int(x * 37 + y * 91 + w * 13))
    with _Collect() as c:
        P = plaster(wall); T = dark_wood(trim); A = dark_wood(accent); CR = paint("F6E9D8", 0.6)
        G = glass_glow("FFD58A", 5.0 if night else 1.6)
        box((0, d / 2, h / 2), (w, d, h), P, bevel=0.02)
        _roof(w, d, h, "B5583A" if accent != "1F3A6B" else "5A6E9A")
        if detail:
            tones = [stone("B8A592"), stone("A08C7C"), stone("C9B8A0")]
            px = -w / 2
            while px < w / 2 - 0.1:                                 # the stone course
                bw = min(rng.uniform(0.28, 0.5), w / 2 - px)
                box((px + bw / 2, -0.05, 0.15), (bw - 0.02, 0.16, 0.29), rng.choice(tones), bevel=0.14); px += bw
            px = -w / 2 - 0.12
            while px < w / 2:
                bw = min(rng.uniform(0.28, 0.5), w / 2 + 0.05 - px)
                box((px + bw / 2, -0.04, 0.42), (bw - 0.02, 0.13, 0.22), rng.choice(tones), bevel=0.14); px += bw
            for s in (-1, 1):                                        # quoins up the corners
                for k in range(int((h - 0.7) / 0.32)):
                    box((s * (w / 2 - (0.13 if k % 2 else 0.09)), -0.03, 0.72 + k * 0.32), (0.3 if k % 2 else 0.22, 0.1, 0.28), rng.choice(tones), bevel=0.14)
            for _ in range(3):                                       # patches where bricks show through
                bx, bz = rng.uniform(-w / 2 + 0.6, w / 2 - 0.6), rng.uniform(1.0, h - 0.5)
                for q in range(4):
                    box((bx + (q % 2) * 0.2 + (0.08 if q > 1 else 0), -0.008, bz + (q // 2) * 0.09), (0.18, 0.03, 0.075), brick(), bevel=0.15, seg=2)
            cx = rng.choice((-1, 1)) * w * 0.28
            box((cx, d * 0.7, h + 0.95), (0.5, 0.5, 1.5), brick(), bevel=0.03); box((cx, d * 0.7, h + 1.72), (0.62, 0.62, 0.12), tones[0], bevel=0.2)
            for s in (-0.11, 0.11):
                cyl((cx + s, d * 0.7, h + 1.9), 0.08, 0.26, paint("B5653F"), verts=14)
            cyl((w / 2 - 0.36, -0.1, h / 2), 0.045, h, T, verts=12, bevel=0.0)                    # drainpipe
        else:
            box((0, -0.04, 0.25), (w + 0.05, 0.12, 0.5), T, bevel=0.1)
        nwin = max(1, int(w // 1.6)); wz = min(h * 0.62, h - 1.0) + 0.1
        for k in range(nwin):
            wx = -w / 2 + (k + 0.5) * w / nwin
            box((wx, -0.05, wz), (0.95, 0.16, 1.25), CR, bevel=0.12)
            box((wx, -0.10, wz), (0.76, 0.08, 1.06), G, bevel=0.05)
            for s in (-1, 1):                                        # curtains drawn back inside the glass
                box((wx + s * 0.29, -0.142, wz + 0.02), (0.16, 0.012, 1.0), fabric("F3E7D0"), bevel=0.4)
            box((wx, -0.16, wz), (0.05, 0.05, 1.06), CR, bevel=0.3); box((wx, -0.16, wz + 0.16), (0.76, 0.05, 0.05), CR, bevel=0.3)
            box((wx, -0.13, wz + 0.68), (1.12, 0.22, 0.1), T, bevel=0.25)
            for s in (-1, 1):                                        # shutters
                box((wx + s * 0.70, -0.09, wz), (0.40, 0.05, 1.2), A, bevel=0.2)
                if detail:
                    for q in range(8):
                        box((wx + s * 0.70, -0.13, wz - 0.48 + q * 0.137), (0.30, 0.02, 0.1), A, bevel=0.25, seg=2, rot=(-0.35, 0, 0))
            box((wx, -0.24, wz - 0.72), (1.14, 0.3, 0.2), T, bevel=0.15)                         # flower box
            if detail:
                SL.bush((wx - 0.28, -0.27, wz - 0.62), 0.22, "5E9A3E", seed=k + 1, leaves=260); SL.bush((wx + 0.26, -0.27, wz - 0.62), 0.24, "7DB24C", seed=k + 9, leaves=260)
                fl = paint(rng.choice(["E8637A", "F2C84B", "F6F2EA", "D8455A"]))
                for _ in range(14):
                    ball((wx + rng.uniform(-0.5, 0.5), -0.36 - rng.uniform(-0.1, 0.1), wz - 0.55 + rng.uniform(-0.04, 0.2)), 0.035, fl, scale=(1, 1, 0.8), sub=2)
        if door:
            dx = w * 0.2 if nwin < 2 else 0.0
            box((dx, -0.06, 1.12), (1.26, 0.14, 2.24), CR, bevel=0.06); box((dx, -0.10, 1.10), (1.02, 0.12, 2.1), A, bevel=0.05)
            for s in (-1, 1):                                        # raised panels, a small lit pane on top
                box((dx + s * 0.24, -0.165, 0.58), (0.36, 0.03, 0.72), A, bevel=0.35); box((dx + s * 0.24, -0.165, 1.36), (0.36, 0.03, 0.62), A, bevel=0.35)
                box((dx + s * 0.24, -0.165, 1.9), (0.34, 0.02, 0.24), G, bevel=0.2)
            box((dx, -0.1, 2.32), (1.5, 0.3, 0.14), T, bevel=0.25); ball((dx + 0.42, -0.2, 1.0), 0.05, gold(), sub=2); torus((dx, -0.18, 1.5), 0.07, 0.014, gold(), rot=(math.pi / 2, 0, 0), maj=24)
            box((dx, -0.32, 0.07), (1.5, 0.5, 0.14), stone("C9B8A0"), bevel=0.12); box((dx, -0.55, 0.035), (1.7, 0.5, 0.07), stone("B8A592"), bevel=0.12)
            if detail:                                               # a wall lantern beside the door
                lx = dx + 0.92
                box((lx, -0.16, 1.98), (0.04, 0.24, 0.04), T, bevel=0.2); box((lx, -0.28, 1.84), (0.15, 0.15, 0.22), glass_glow("FFC870", 7.0 if night else 3.0), bevel=0.15); box((lx, -0.28, 1.98), (0.21, 0.21, 0.05), gold(), bevel=0.3)
        if awning:
            n = 8
            for k in range(n):
                sx = -w / 2 + 0.2 + (k + 0.5) * (w - 0.4) / n; f = fabric(accent if k % 2 == 0 else awning_b)
                box((sx, -0.62, 2.68), ((w - 0.4) / n * 1.01, 1.25, 0.05), f, bevel=0.3, rot=(0.38, 0, 0))
                box((sx, -1.2, 2.35), ((w - 0.4) / n * 0.98, 0.03, 0.26), f, bevel=0.45)          # scalloped edge
            for s in (-1, 1):
                cyl((s * (w / 2 - 0.25), -1.1, 1.2), 0.03, 2.3, gold(), verts=10, bevel=0.0)
    return pivot(c.objs, (x, y, 0), rz)


def street(x0, x1, y=8.5, facing=0.0, seed=5, wall=("EEDDBB", "F2E6C8"), trim="722B2C", accent="B5283A", night=False, dressed=True):
    """A row of houses from x0 to x1 along y (facing -y by default; facing=pi for the other side), with
    what people keep outside their doors: pots, benches, crates, barrels, baskets, bicycles' worth of life."""
    rng = random.Random(seed)
    x, out, k = x0, [], 0; sg = -1 if facing == 0 else 1
    while x < x1:
        w = rng.choice((3.2, 3.6, 4.0))
        out.append(house(x + w / 2, y + rng.uniform(-0.15, 0.15), w, rng.uniform(3.4, 4.8), wall=wall[k % len(wall)],
                         trim=trim, accent=accent, rz=facing, awning=rng.random() < 0.4, night=night))
        if dressed:
            for s in (-1, 1):
                if rng.random() < 0.8:
                    mid = rng.choice(["planter_box_01", "planter_pot_clay", "potted_plant_01", "potted_plant_02", "wooden_barrels_01", "wicker_basket_02", "wooden_crate_01", "painted_wooden_bench", "wooden_bucket_01", "watering_can_metal_01"])
                    SL.prop(mid, (x + w / 2 + s * w * 0.36, y + sg * 0.62, 0), facing + rng.uniform(-0.4, 0.4), 1.15)
        x += w + 0.12; k += 1
    return out


def tree(loc, kind="column", col="5E9A3E", col2="7DB24C", h=4.2):
    """A storybook tree in thousands of painted leaves: a columnar cypress, or a round-headed broadleaf
    with a branching trunk."""
    x, y, z = loc; rng = random.Random(int(x * 57 + y * 131)); near = y < 12
    if kind != "column":
        SL.tree(loc, h * 1.25, col.lstrip("#"), seed=rng.randrange(999), spread=0.4, leaves=7000 if near else 3200)
        return []
    t = cyl((x, y, z + h * 0.2), 0.13, h * 0.42, dark_wood("6B4630"), verts=12)
    out = [t, ball((x, y, z + h * 0.82), 0.72, foliage("3E6E2C"), scale=(1, 1, 2.35))]              # a dark core, so no light leaks through
    for c_, n, r in ((col, 3400 if near else 1500, 0.98), (col2, 1700 if near else 700, 1.04)):
        pts = []
        for _ in range(n):
            u = rng.uniform(-1, 1); a = rng.uniform(0, math.tau); q = math.sqrt(1 - u * u) * (1 - 0.28 * u) * r * (1 + 0.13 * math.sin(a * 5 + u * 9))
            pts.append((x + math.cos(a) * q * 0.86, y + math.sin(a) * q * 0.86, z + h * 0.84 + u * 1.95, math.cos(a), math.sin(a), 0.7))
        out.append(SL._leaves(pts, c_.lstrip("#"), 0.2 if near else 0.3, rng, "cypress"))
    return out


def lantern(loc, col="FFC870", height=2.2, power=40):
    """A lantern post: a practical light that blooms (plus a small point light)."""
    x, y, z = loc
    p = cyl((x, y, z + height / 2), 0.05, height, dark_wood(), verts=12)
    g = box((x, y, z + height + 0.1), (0.3, 0.3, 0.4), glass_glow(col, 6.0), bevel=0.2)
    cap = box((x, y, z + height + 0.35), (0.4, 0.4, 0.1), gold(), bevel=0.3)
    bpy.ops.object.light_add(type="POINT", location=(x, y, z + height + 0.1))
    L = bpy.context.object.data; L.energy = power; L.color = lin(col)[:3]; L.shadow_soft_size = 0.2
    return [p, g, cap, bpy.context.object]


class Sign:
    """In-world text lives on 3D objects: a bold classic serif in cream/gold on a deep field, framed
    by a moulding. Every string must also be in meta.json (the pipeline checks .text calls)."""
    def __init__(self, loc, size=(1.5, 0.5), rz=0.0, field="161D4A", frame="E7BB83"):
        self.loc, self.size, self.rz = Vector(loc), size, rz
        self.parts = [box(loc, (size[0], 0.08, size[1]), paint(field, 0.5), rz=rz, bevel=0.15),
                      box(Vector(loc) + Vector((0, 0.02, 0)), (size[0] + 0.12, 0.06, size[1] + 0.12), gold(), rz=rz, bevel=0.15)]

    def text(self, body, color="F6E9D8", scale=0.55):
        f = bpy.data.fonts.load(SERIF)
        nrm = Vector((math.sin(self.rz), -math.cos(self.rz), 0))
        bpy.ops.object.text_add(location=self.loc + nrm * 0.045, rotation=(math.pi / 2, 0, self.rz))
        t = bpy.context.object; t.data.body = body; t.data.font = f
        t.data.size = self.size[1] * scale; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
        t.data.extrude = 0.004
        t.data.materials.append(_noise_mat(f"signtxt_{color}", color, 0.4, metal=0.6 if color == "E7BB83" else 0.0, var=0.0))
        bpy.context.view_layer.update()
        if t.dimensions.x > self.size[0] * 0.9:
            k = self.size[0] * 0.9 / t.dimensions.x; t.scale = (k, k, k)
        self.parts.append(t)
        return t


def sign(loc, size=(1.5, 0.5), rz=0.0, field="161D4A", frame="E7BB83"):
    return Sign(loc, size, rz, field, frame)


def shafts(origin, direction, length=4.0, radius=0.5, col="FFE2B0", strength=0.6, n=3):
    """Fake volumetric light shafts (interiors, backlight): emissive cones fading to clear."""
    out = []
    d = Vector(direction).normalized()
    for k in range(n):
        m = bpy.data.materials.new(f"haze_shaft_{k}"); m.use_nodes = True
        nt = m.node_tree; N = nt.nodes; N.remove(N["Principled BSDF"])
        tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sp.inputs[0])
        rp = N.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = (0, 0, 0, 1); rp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(sp.outputs["Z"], rp.inputs["Fac"])
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(col)
        em.inputs["Strength"].default_value = strength
        tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.25
        nt.links.new(rp.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
        kit.no_light_sampling(m)
        off = Vector(((k - 1) * radius * 0.8, 0, 0))
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=radius * 1.6, radius2=radius * 0.6, depth=length,
                                        location=Vector(origin) + off + d * length / 2)
        o = bpy.context.object; o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        o.data.materials.append(m); o.visible_shadow = False
        out.append(o)
    return out


# ------------------------------------------------------------------ paths
def _catmull(pts, n=200):
    P = [Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0)) for p in pts]
    if len(P) == 2:
        return [P[0].lerp(P[1], i / n) for i in range(n + 1)]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    seg = len(P) - 3
    for s in range(seg):
        p0, p1, p2, p3 = P[s:s + 4]
        for i in range(n // seg + (1 if s == seg - 1 else 0)):
            t = i / (n // seg)
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


class Path:
    """A smooth path through points; at(u) -> (position, heading radians, distance) for u 0..1 of its length."""
    def __init__(self, pts):
        self.p = _catmull(pts)
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.L = self.s[-1] or 1e-6

    def at(self, u):
        d = min(max(u, 0.0), 1.0) * self.L
        i = max(0, min(len(self.s) - 2, next((k for k, v in enumerate(self.s) if v >= d), len(self.s) - 1) - 1))
        a, b = self.p[i], self.p[i + 1]
        seg = (self.s[i + 1] - self.s[i]) or 1e-6
        p = a.lerp(b, (d - self.s[i]) / seg)
        t = (b - a)
        return p, math.atan2(t.y, t.x), d


EASES = {"inout": lambda u: u * u * (3 - 2 * u), "in": lambda u: u ** 2.2, "out": lambda u: 1 - (1 - u) ** 2.6,
         "linear": lambda u: u, "brake": lambda u: 1 - (1 - u) ** 3.2}


# ------------------------------------------------------------------ 2D cutout characters
_CUTOUTS = []


class Cutout:
    """A flat inked 2D cutout character on a camera-facing plane, drawn frame by frame (front or
    three-quarter; profile only for walking and running; turns are drawing swaps).

    look: see cutout.py (hair, hair_col, hat, outfit, outfit_col, accent_col, shoe_col, tie, glasses,
    mustache, bindi). time: the place's light (day sunset night interior_warm interior_cool) tints it.
    """
    def __init__(self, name, loc=(0, 0, 0), height=1.7, look=None, time="day", seed=1, tint=None):
        self.name, self.height, self.seed = name, height, seed
        self.look = dict(look or {})
        self.look.setdefault("shade", TIMES[time]["shade"])
        px = (CUT.FOOT - CUT.TOP) * CUT.U                 # character height in image pixels
        self.mpp = height / px
        self.g = kit.empty(loc, f"cut_{name}")
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        pl = bpy.context.object; pl.name = f"cut_{name}_card"
        pl.scale = (CUT.CW * self.mpp, CUT.CH * self.mpp, 1)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        foot = CUT.FOOT * CUT.U                           # px from the top of the image
        for v in pl.data.vertices:
            v.co.z += CUT.CH * self.mpp / 2 - (CUT.CH - foot) * self.mpp
        pl.parent = self.g
        self.card = pl
        self.img = bpy.data.images.new(f"cut_{name}", 4, 4, alpha=True)
        self.img.source = "FILE"
        self._mat(tint or TIMES[time]["tint"])
        self.faces, self.gest, self.talks, self.gaits, self.moves, self.sits = [], [], [], [], [], []
        self.parent, self.seat = None, None
        self.base = Vector(loc)
        self.cache = os.path.join(tempfile.gettempdir(), "rxt_cutouts", f"{os.path.basename(os.getcwd())}_{name}_{zlib.crc32(json.dumps(self.look, sort_keys=True).encode())}")
        os.makedirs(self.cache, exist_ok=True)
        self._shown = None
        self._keyed = False
        _CUTOUTS.append(self)

    @property
    def scale(self):
        """Size relative to the coin buddy (2.5 m), so the film helper frames it the same way."""
        return self.height / 2.5

    def _mat(self, tint):
        m = bpy.data.materials.new(f"face_cut_{self.name}"); m.use_nodes = True
        nt = m.node_tree; N = nt.nodes; N.remove(N["Principled BSDF"])
        tx = N.new("ShaderNodeTexImage"); tx.image = self.img; tx.interpolation = "Cubic"
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0; mul.inputs[7].default_value = lin(tint)
        nt.links.new(tx.outputs["Color"], mul.inputs[6])
        dif = N.new("ShaderNodeBsdfDiffuse"); em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.55
        nt.links.new(mul.outputs[2], dif.inputs["Color"]); nt.links.new(mul.outputs[2], em.inputs["Color"])
        mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.85     # mostly flat: no 3D shading
        nt.links.new(dif.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        tr = N.new("ShaderNodeBsdfTransparent"); ma = N.new("ShaderNodeMixShader")
        nt.links.new(tx.outputs["Alpha"], ma.inputs[0]); nt.links.new(tr.outputs[0], ma.inputs[1]); nt.links.new(mx.outputs[0], ma.inputs[2])
        nt.links.new(ma.outputs[0], N["Material Output"].inputs["Surface"])
        self.card.data.materials.append(m)

    # ---- acting (frames are 1-based)
    def face(self, f, eyes=None, mouth=None, brows=None, brow_up=None):
        """Swap expression drawings at frame f (eyes: dot smug surprised squeeze closed sad;
        mouth: closed flat frown small smirk wide; brows: angle, + worried/raised, - smug/angry)."""
        self.faces.append((f, dict(eyes=eyes, mouth=mouth, brows=brows, brow_up=brow_up)))

    def gesture(self, f, pose="finger", hand="left"):
        """One clear gesture, eased in over 6 frames then held (rest finger palm wave point chin
        mouth shrug cheer salute hips hold). hand: left, right or both (screen sides)."""
        self.gest.append((f, pose, hand))

    def talk(self, f0, f1):
        """Mouth drawings swap on syllables (closed / small / wide), roughly every 3-4 frames."""
        self.talks.append((f0, f1))

    def walk(self, f0, f1, to, facing=None, ease="linear"):
        self._gait(f0, f1, to, "walk", facing, ease)

    def run(self, f0, f1, to, facing=None, ease="linear"):
        self._gait(f0, f1, to, "run", facing, ease)

    def _gait(self, f0, f1, to, kind, facing, ease):
        p0 = self.pos(f0)
        to = Vector((to[0], to[1], p0.z))
        if facing is None:
            facing = 1 if (to - p0).x >= 0 else -1
        self.gaits.append((f0, f1, kind, facing))
        self.moves.append((f0, f1, p0, to, ease))

    def move(self, f0, f1, to, ease="inout"):
        """Slide without stepping (being carried, standing on something moving)."""
        p0 = self.pos(f0)
        self.moves.append((f0, f1, p0, Vector((to[0], to[1], to[2] if len(to) > 2 else p0.z)), ease))

    def sit(self, f0, f1=None):
        self.sits.append((f0, f1 or 10 ** 6))

    def ride(self, vehicle, seat="driver", f0=1, f1=None):
        """Sit in a vehicle (Roadster or any object): parented to it, seated, legs hidden by the body."""
        obj = getattr(vehicle, "body", vehicle)
        loc = Vector(vehicle.seats[seat]) if hasattr(vehicle, "seats") else Vector(seat)
        self.g.parent = obj
        hip = (CUT.FOOT - 1330) * CUT.U * self.mpp     # standing hip height; seated legs fold under
        self.base = loc - Vector((0, 0, hip - 0.12))
        self.g.location = self.base
        self.parent = obj
        self.sit(f0, f1)

    # ---- state
    def pos(self, f):
        p = Vector(self.base)
        for f0, f1, a, b, e in self.moves:
            if f >= f0:
                u = 1.0 if f1 <= f0 else min(1.0, (f - f0) / (f1 - f0))
                p = a.lerp(b, EASES.get(e, EASES["linear"])(u))
        return p

    def _gait_at(self, f):
        for f0, f1, kind, facing in self.gaits:
            if f0 <= f <= f1:
                return kind, facing, f0
        return None

    def state(self, f):
        st = dict(eyes="dot", mouth="closed", brows=0, brow_up=0)
        for k, d in sorted(self.faces, key=lambda x: x[0]):
            if k <= f:
                st.update({a: b for a, b in d.items() if b is not None})
        for f0, f1 in self.talks:
            if f0 <= f <= f1:
                st["mouth"] = ("closed", "small", "wide", "small", "closed", "wide", "small", "closed")[((f - f0) // 4) % 8]
        rng = random.Random(self.seed * 7919)
        t, blinks = 1, []
        while t < f + 4:
            t += rng.randint(60, 120); blinks.append(t)
        st["blink"] = any(b <= f < b + 3 for b in blinks)
        g = self._gait_at(f)
        if g:
            kind, facing, f0 = g
            cyc = 12 if kind == "run" else 18
            st.update(view="side", facing=facing, gait=kind, phase=((f - f0) % cyc) / cyc)
            return st
        if any(a <= f <= b for a, b in self.sits):
            st["gait"] = "sit"
        arms = {"left": CUT.arm_pose("rest", "left"), "right": CUT.arm_pose("rest", "right")}
        for k, pose, hand in sorted(self.gest, key=lambda x: x[0]):
            if k > f:
                break
            u = min(1.0, (f - k) / 6.0)
            for side in (("left", "right") if hand == "both" else (hand,)):
                tgt = CUT.arm_pose(pose, side)
                if pose == "wave" and f - k > 6:
                    e, h, ang, kind = tgt
                    w = math.sin((f - k) * 0.55)
                    tgt = (e, (h[0] + 40 * w * (1 if side == "left" else -1), h[1]), ang + 18 * w, kind)
                arms[side] = CUT.blend_pose(arms[side], tgt, u)
            if pose == "rest":
                pass
        st["arms"] = arms
        return st

    def picture(self, f):
        """The drawing for frame f, cached by what it shows (frames with the same pose share one)."""
        st = self.state(f)
        key = zlib.crc32(json.dumps(st, sort_keys=True, default=str).encode())
        path = os.path.join(self.cache, f"s_{key:08x}.png")
        if not os.path.exists(path):
            tmp = path + f".{os.getpid()}.png"
            CUT.draw(self.look, st).save(tmp, compress_level=1)
            os.replace(tmp, path)
        return path

    def show(self, f):
        if self._shown == f:
            return
        self.img.filepath = self.picture(f)
        self.img.reload()
        self._shown = f

    def finish(self, frames):
        """Keys the position (moves, idle bob 1-2% of height on a ~2 s cycle, walk/run bounce)."""
        if self._keyed:
            return
        self._keyed = True
        for f in range(1, frames + 1):
            p = self.pos(f)
            g = self._gait_at(f)
            if g:
                kind, facing, f0 = g
                cyc = 12 if kind == "run" else 18
                bounce = abs(math.sin(math.pi * 2 * (f - f0) / cyc)) * self.height * (0.035 if kind == "run" else 0.012)
            else:
                bounce = math.sin(2 * math.pi * f / 60.0 + self.seed) * self.height * 0.008
            self.g.location = p + Vector((0, 0, bounce))
            self.g.keyframe_insert("location", frame=f)

    def head(self, f):
        """World point of the head centre at frame f (for sparkles, focus)."""
        bpy.context.scene.frame_set(f)
        return self.card.matrix_world @ Vector((0, 0, (CUT.FOOT - CUT.HCY) * CUT.U * self.mpp))


def _cut_handler(scene, depsgraph=None):
    f = int(round(scene.frame_current + scene.frame_subframe))
    f = max(1, f)
    for c in _CUTOUTS:
        try:
            c.show(f)
        except ReferenceError:
            pass


def ready(frames):
    """Before D.finish(): keys where every cutout stands on every frame, so the cameras follow them."""
    for c in _CUTOUTS:
        c.finish(frames)


def finish(D, frames):
    """After D.finish(): every cutout faces whichever camera is filming (Locked Track per shot
    camera, switched on that shot's frames), and the drawings update every frame."""
    for c in _CUTOUTS:
        c.finish(frames)
        cams = getattr(D, "cams", None) or [bpy.context.scene.camera]
        owner = getattr(D, "owner", None)
        if owner is not None:
            # while two places blend, a cutout in the other place faces the camera filming that place
            owner, mix, shots = list(owner), getattr(D, "mix", {}), D.shots
            home = {n for n, p in D.places.items() if c.card.name in p.coll.all_objects}
            for f, (i, _) in mix.items():
                if f < len(owner) and shots[i].place in home and shots[owner[f]].place not in home:
                    owner[f] = i
        for i, cam in enumerate(cams):
            con = c.card.constraints.new("LOCKED_TRACK")
            con.target = cam; con.track_axis = "TRACK_NEGATIVE_Y"; con.lock_axis = "LOCK_Z"
            if owner is None:
                continue
            prev = None
            for f in range(0, frames + 2):
                v = 1.0 if owner[min(f, len(owner) - 1)] == i else 0.0
                if v != prev:
                    con.influence = v; con.keyframe_insert("influence", frame=f)
                    prev = v
        if c.card.animation_data and c.card.animation_data.action:
            for fc in _fcurves(c.card.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    hs = bpy.app.handlers.frame_change_pre
    for h in [h for h in hs if getattr(h, "__name__", "") == "_cut_handler"]:
        hs.remove(h)
    hs.append(_cut_handler)
    _cut_handler(bpy.context.scene)


def _fcurves(action):
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except TypeError:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


# ------------------------------------------------------------------ 3D effects (keyframed, seeded)
def _smoke_mat(col="F3EEE8", name="steam_smoke"):
    key = f"{name}_{col}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(col); b.inputs["Roughness"].default_value = 1.0
    b.inputs["Subsurface Weight"].default_value = 0.6; b.inputs["Subsurface Radius"].default_value = (0.4, 0.4, 0.45)
    b.inputs["Emission Color"].default_value = lin("F6E9D8"); b.inputs["Emission Strength"].default_value = 0.1
    return m


def _src(src, f):
    return Vector(src(f)) if callable(src) else Vector(src)


def puffs(src, f0, f1, every=2, life=26, r0=0.08, r1=0.5, drift=(0.0, 0.0, 0.03), spread=0.15,
          col="F3EEE8", seed=1, squash=0.85):
    """Soft billowing puffs born at src (a point or a function frame -> point) every `every` frames
    from f0 to f1; each drifts, grows from r0 to r1 and shrinks away over `life` frames."""
    rng = random.Random(seed)
    m = _smoke_mat(col)
    src_mesh = ball((0, 0, -50), 1.0, m, sub=3)
    out = []
    for born in range(f0, f1 + 1, every):
        o = kit.instance(src_mesh, (0, 0, -50)); out.append(o)
        p0 = _src(src, born) + Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), rng.uniform(0, spread)))
        dv = Vector(drift) + Vector((rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01), rng.uniform(0, 0.01)))
        for f in (born - 1, born + life + 1):
            o.location = (0, 0, -50); o.scale = (0.001,) * 3
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        for a in range(0, life + 1, 2):
            u = a / life
            r = (r0 + (r1 - r0) * (1 - (1 - u) ** 2)) * (1 - u ** 4)
            o.location = p0 + dv * a; o.scale = (r, r, r * squash)
            o.keyframe_insert("location", frame=born + a); o.keyframe_insert("scale", frame=born + a)
    return out


def tyre_smoke(src, f0, f1, heavy=1.0, seed=2):
    """Thick tyre-screech smoke from a sliding/spinning wheel: dense, rising, cream-grey."""
    return puffs(src, f0, f1, every=1, life=int(30 * heavy) + 6, r0=0.12, r1=0.55 * heavy + 0.15,
                 drift=(0.0, 0.0, 0.025), spread=0.25, col="F1ECE6", seed=seed)


def exhaust(src, f0, f1, seed=3):
    return puffs(src, f0, f1, every=4, life=24, r0=0.05, r1=0.3, drift=(0, 0, 0.02), spread=0.05, col="E9DCCB", seed=seed)


def dust(src, f0, f1, every=3, seed=4, size=1.0):
    """Sandy dust kicked up by feet or wheels (the ground's colour)."""
    return puffs(src, f0, f1, every=every, life=20, r0=0.05 * size, r1=0.28 * size, drift=(0, 0, 0.012),
                 spread=0.12, col="D9A574", seed=seed, squash=0.7)


def gravel(src, f, n=24, toward=(0, -1, 0), speed=3.0, spread=0.6, life=16, seed=5):
    """Pebbles flung from src at frame f: ballistic arcs (gravity-correct), then gone."""
    rng = random.Random(seed * 131 + f)
    m = _noise_mat("pebble_fly", "4A3A34", 0.8, var=0.1)
    proto = ball((0, 0, -50), 1.0, m, sub=1)
    d = Vector(toward).normalized()
    out = []
    for _ in range(n):
        o = kit.instance(proto, (0, 0, -50)); out.append(o)
        r = rng.uniform(0.012, 0.03); o.scale = (r, r, r * 0.8)
        v = (d + Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), 0))).normalized() * speed * rng.uniform(0.5, 1.1)
        v.z = speed * rng.uniform(0.4, 1.1)
        p0 = _src(src, f)
        o.location = (0, 0, -50); o.keyframe_insert("location", frame=f - 1)
        for a in range(0, life + 1):
            t = a / FPS
            p = p0 + v * t + Vector((0, 0, -4.9 * t * t))
            p.z = max(p.z, 0.01)
            o.location = p; o.keyframe_insert("location", frame=f + a)
        o.location = (0, 0, -50); o.keyframe_insert("location", frame=f + life + 1)
    return out


def skid_marks(points, width=0.2, seed=6, appear=None):
    """Dark rubber tyre marks along a path on the ground. appear=(f0, f1): the marks are laid down
    along the path between those frames (as the tyre passes); None = there from the start."""
    m = _noise_mat("skid", "2A2024", 0.7, var=0.05)
    P = Path(points)
    out = []
    n = max(4, int(P.L / 0.18))
    for i in range(n):
        u = i / (n - 1)
        p, hd, _ = P.at(u)
        o = box((p.x, p.y, 0.004), (0.2, width * (0.6 + 0.4 * u), 0.004), m, rz=hd, bevel=0.3, seg=1)
        o.visible_shadow = False
        if appear:
            fa = int(round(appear[0] + u * (appear[1] - appear[0])))
            o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=max(0, fa - 1))
            o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=fa)
            for fc in _fcurves(o.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
        out.append(o)
    return out


def run_gravel(c, f0, f1, seed=8):
    """Gravel and dust kicked up at every footfall of a running/walking cutout."""
    out = []
    g = c._gait_at(f0) or ("run", 1, f0)
    cyc = 12 if g[0] == "run" else 18
    for f in range(f0, f1 + 1):
        if (f - f0) % (cyc // 2) == 0:
            kind, facing, _ = c._gait_at(f) or g
            p = c.pos(f) + Vector((-facing * 0.15, 0, 0.03))
            out += gravel(p, f, n=10 if kind == "run" else 5, toward=(-facing, -0.4, 0), speed=2.2, seed=seed + f)
            out += dust(p, f, f, every=1, seed=seed + f, size=0.9 if kind == "run" else 0.6)
    return out


def sparkle(D, target, t, size=60, offset=(0.0, 0.0, 0.0)):
    """A 2D yellow four-point sparkle star (#F5D84A, white core) that pops in at time t (0 -> 110%
    -> 100% over 5 frames, then twinkles) over a 3D point or a cutout's head. Set only, never text."""
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw
    f0 = D.frame(t)
    S = bpy.context.scene

    def fx(base, f):
        k = f - f0
        if k < 0:
            return base
        s = 1.1 * k / 3 if k < 3 else (1.1 - 0.05 * (k - 3) if k < 5 else 1.0 + 0.1 * math.sin(k * 0.7))
        p = (target.head(f) if hasattr(target, "head") else Vector(target)) + Vector(offset)
        S.frame_set(f)
        q = world_to_camera_view(S, S.camera, p)
        if q.z <= 0:
            return base
        h, w = base.shape[:2]
        x, y = q.x * w, (1 - q.y) * h
        im = Image.fromarray((np.clip(base[::-1, :, :3], 0, 1) * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        r = size * s * w / 1080
        pts = []
        for i in range(8):
            a = math.radians(k * 0.8 + i * 45)
            rr = r if i % 2 == 0 else r * 0.3
            pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
        d.polygon(pts, fill=(245, 216, 74), outline=(30, 26, 32), width=max(2, int(r * 0.07)))
        q2 = r * 0.15
        d.ellipse([x - q2, y - q2, x + q2, y + q2], fill=(255, 255, 255))
        out = base.copy()
        out[..., :3] = (np.asarray(im, np.float32) / 255)[::-1]
        return out
    render.FX.append(fx)


# ------------------------------------------------------------------ vehicles
class Roadster:
    """A detailed vintage open-top roadster (two-tone paint, chrome grille with bars, bowl headlamps,
    spoked whitewall wheels, wood dash, tufted bench, spare wheel, bumpers with overriders, a
    number plate). Faces +x. Use .drive / .skid_in / .drive_off; riders sit with Cutout.ride(car)."""
    WR = 0.37

    def __init__(self, paint_col="9E1B2B", cream="F1E4C8", plate="RXT", loc=(0, 0, 0), rz=0.0):
        self.parts, self.wheels = [], []
        P = car_paint(paint_col); C = car_paint(cream); CH = chrome(); R = rubber()
        L = _noise_mat("leather", "5A2A22", 0.5, var=0.04, coat=0.3); DK = _noise_mat("cardark", "2A2228", 0.6, var=0.0)
        LAMP = glass_glow("FFF1C8", 6.0); TAIL = _noise_mat("tail", "C81E28", 0.2, var=0.0, emit="FF3020", estr=3.0)
        WD = _noise_mat("dashwood", "7A3E22", 0.35, var=0.04, coat=0.6); WW = _noise_mat("whitewall", "F4F0E6", 0.6, var=0.0)
        add = self.parts.append
        WR = self.WR
        AX = [(1.42, 0.78), (1.42, -0.78), (-1.35, 0.78), (-1.35, -0.78)]
        tub = box((-0.25, 0, 0.66), (3.0, 1.46, 0.6), P, bevel=0.22 / 0.6 * 0.6 / 1.46, seg=5); add(tub)
        cut = box((-0.45, 0, 1.05), (1.55, 1.22, 0.7), P, bevel=0.2)
        bo = tub.modifiers.new("cockpit", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"
        cut.hide_render = True; cut.hide_viewport = True; add(cut)
        for o in (box((-0.45, 0.62, 0.95), (1.6, 0.09, 0.07), L, bevel=0.45), box((-0.45, -0.62, 0.95), (1.6, 0.09, 0.07), L, bevel=0.45),
                  box((-1.25, 0, 0.95), (0.09, 1.3, 0.07), L, bevel=0.45)):
            add(o)
        add(box((1.35, 0, 0.78), (1.55, 1.12, 0.46), P, bevel=0.3, seg=5))
        add(box((1.35, 0, 1.015), (1.5, 0.05, 0.03), CH, bevel=0.4, seg=2))
        for s in (-1, 1):
            for k in range(9):
                add(box((0.85 + k * 0.11, s * 0.565, 0.8), (0.05, 0.03, 0.22), DK, bevel=0.4, seg=2))
        add(box((0.42, 0, 0.88), (0.35, 1.3, 0.3), C, bevel=0.3, seg=4))
        add(box((-1.55, 0, 0.72), (0.75, 1.36, 0.5), P, bevel=0.35, seg=5))
        for (x, y) in AX:
            f_ = ball((x - 0.05, y * 1.04, WR + 0.17), 1.0, C, scale=(0.62, 0.16, 0.22), sub=4)
            f_.rotation_euler = (0, -0.2 if x > 0 else 0.2, 0); add(f_)
        for s in (-1, 1):
            add(box((0.03, s * 0.86, 0.3), (1.9, 0.26, 0.05), DK, bevel=0.3))
            for k in range(5):
                add(box((-0.55 + k * 0.28, s * 0.86, 0.33), (0.18, 0.22, 0.012), R, bevel=0.4, seg=1))
            add(box((-0.05, s * 0.735, 0.68), (0.012, 0.012, 0.48), DK, bevel=0.3, seg=1))
            add(box((-0.2, s * 0.745, 0.85), (0.12, 0.025, 0.025), CH, bevel=0.45, seg=2))
            add(box((0.3, s * 0.745, 0.62), (2.6, 0.02, 0.03), CH, bevel=0.45, seg=2))
            add(cyl((0.62, s * 0.72, 1.07), 0.012, 0.16, CH, verts=10))
            add(cyl((0.62, s * 0.74, 1.17), 0.06, 0.03, CH, rot=(0, math.pi / 2, 0), verts=24))
        add(box((2.16, 0, 0.74), (0.06, 0.62, 0.52), DK, bevel=0.2))
        t = torus((2.2, 0, 0.74), 0.3, 0.035, CH, rot=(0, math.pi / 2, 0)); t.scale = (1, 1.05, 0.92); add(t)
        for k in range(13):
            add(cyl((2.2, -0.25 + k * 0.042, 0.74), 0.009, 0.48, CH, verts=8, bevel=0.3))
        add(ball((2.23, 0, 1.02), 0.05, gold(), scale=(1.6, 0.5, 1.0)))
        for s in (-1, 1):
            hl = Vector((2.05, s * 0.55, 0.98))
            add(ball(hl, 0.15, CH, scale=(0.9, 1, 1)))
            add(cyl(hl + Vector((0.13, 0, 0)), 0.125, 0.03, LAMP, rot=(0, math.pi / 2, 0), verts=40))
            add(torus(hl + Vector((0.14, 0, 0)), 0.13, 0.016, CH, rot=(0, math.pi / 2, 0)))
            add(cyl(hl + Vector((-0.05, -s * 0.08, -0.15)), 0.02, 0.3, CH, rot=(0.4 * s, 0, 0), verts=10))
            fl = Vector((2.27, s * 0.38, 0.45))
            add(ball(fl, 0.065, CH)); add(cyl(fl + Vector((0.055, 0, 0)), 0.05, 0.02, LAMP, rot=(0, math.pi / 2, 0), verts=24))
        for (x, z) in ((2.36, 0.42), (-2.08, 0.42)):
            add(cyl((x, 0, z), 0.045, 1.7, CH, rot=(math.pi / 2, 0, 0), verts=24, bevel=0.4))
            for s in (-1, 1):
                add(box((x, s * 0.35, z + 0.07), (0.07, 0.07, 0.24), CH, bevel=0.45))
        font = bpy.data.fonts.load(os.path.join(ASSETS, "Montserrat-ExtraBold.ttf"))
        for (x, r) in ((2.42, math.pi / 2), (-2.14, -math.pi / 2)):
            add(box((x, 0, 0.28), (0.02, 0.42, 0.13), _noise_mat("plate", "161D4A", 0.5, var=0.0), bevel=0.3, seg=2))
            if plate:
                bpy.ops.object.text_add(location=(x + math.copysign(0.012, x), 0, 0.28), rotation=(math.pi / 2, 0, r))
                tx = bpy.context.object; tx.data.body = plate; tx.data.font = font; tx.data.size = 0.085
                tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.extrude = 0.003
                tx.data.materials.append(gold()); add(tx)
        ws = Vector((0.32, 0, 1.2))
        add(box(ws, (0.02, 1.2, 0.42), glass(), bevel=0.1, seg=2, rot=(0, -0.28, 0)))
        for s in (-1, 1):
            add(cyl(ws + Vector((0, s * 0.61, 0)), 0.022, 0.48, CH, rot=(0, -0.28, 0), verts=12))
        add(cyl(ws + Vector((0.06, 0, 0.21)), 0.02, 1.24, CH, rot=(math.pi / 2, 0, 0), verts=12))
        add(box((0.18, 0, 0.98), (0.12, 1.22, 0.18), WD, bevel=0.3))
        for y in (-0.35, -0.18, 0.2):
            add(cyl((0.25, y, 1.0), 0.05, 0.02, CH, rot=(0, math.pi / 2, 0), verts=24))
            add(cyl((0.262, y, 1.0), 0.04, 0.01, C, rot=(0, math.pi / 2, 0), verts=24))
        add(torus((-0.05, 0.3, 1.1), 0.19, 0.016, WD, rot=(0, math.pi / 2 - 0.5, 0)))
        add(cyl((0.06, 0.3, 1.04), 0.018, 0.3, CH, rot=(0, math.pi / 2 - 0.5, 0), verts=10))
        add(box((-0.75, 0, 0.62), (0.6, 1.2, 0.18), L, bevel=0.4, seg=4))
        add(box((-1.05, 0, 0.95), (0.16, 1.2, 0.6), L, bevel=0.4, seg=4, rot=(0, -0.15, 0)))
        for s in (-1, 1):
            add(cyl((-1.95, s * 0.62, 0.72), 0.055, 0.06, TAIL, rot=(0, math.pi / 2, 0), verts=24))
        add(torus((-2.0, 0, 0.82), 0.27, 0.085, R, rot=(0, math.pi / 2, 0)))
        add(cyl((-2.0, 0, 0.82), 0.2, 0.08, C, rot=(0, math.pi / 2, 0), verts=40))
        add(cyl((-1.7, -0.45, 0.22), 0.04, 0.85, CH, rot=(0, math.pi / 2, 0), verts=16))
        add(box((0, 0, 0.32), (3.9, 1.2, 0.18), DK, bevel=0.2))
        for (x, y) in AX:
            w = kit.empty((x, y, WR), "wheel"); self.wheels.append(w)
            side = 1 if y > 0 else -1
            pieces = [torus((0, 0, 0), WR - 0.085, 0.085, R, rot=(math.pi / 2, 0, 0), maj=64, mn=16),
                      torus((0, side * 0.055, 0), WR - 0.12, 0.03, WW, rot=(math.pi / 2, 0, 0), maj=64),
                      torus((0, side * 0.03, 0), WR - 0.17, 0.02, CH, rot=(math.pi / 2, 0, 0)),
                      ball((0, side * 0.07, 0), 0.075, CH, scale=(1, 0.6, 1)),
                      cyl((0, side * 0.02, 0), 0.1, 0.06, CH, rot=(math.pi / 2, 0, 0), verts=32)]
            for k in range(16):
                a = k * math.pi / 8
                pieces.append(cyl((0.15 * math.cos(a), side * 0.02, 0.15 * math.sin(a)), 0.006, 0.11, CH,
                                  rot=(0, -a + math.pi / 2, 0), verts=6, bevel=0.0))
            for p in pieces:
                loc = Vector(p.location); p.parent = w; p.location = loc
        self.rig = kit.empty(loc, "car_rig"); self.rig.rotation_euler = (0, 0, rz)
        self.body = kit.empty((0, 0, 0), "car_body"); self.body.parent = self.rig
        for o in self.parts:
            if o.parent is None:
                o.parent = self.body
        for w in self.wheels:
            w.parent = self.rig
        self.seats = {"driver": (-0.62, 0.3, 0.62), "passenger": (-0.62, -0.3, 0.62), "middle": (-0.62, 0.0, 0.62)}
        self.g = self.rig

    def world(self, local, f=None):
        if f is not None:
            bpy.context.scene.frame_set(f)
        return self.rig.matrix_world @ Vector(local)

    def wheel_point(self, which="rear_near", f=None):
        local = {"rear_near": (-1.35, -0.78, 0.05), "rear_far": (-1.35, 0.78, 0.05),
                 "front_near": (1.42, -0.78, 0.05), "front_far": (1.42, 0.78, 0.05), "exhaust": (-2.15, -0.45, 0.22)}[which]
        return local

    def _key(self, f, pos, yaw, dist, roll=0.0, pitch=0.0, bob=0.0):
        self.rig.location = pos; self.rig.rotation_euler = (0, 0, yaw)
        self.rig.keyframe_insert("location", frame=f); self.rig.keyframe_insert("rotation_euler", frame=f)
        self.body.location = (0, 0, bob); self.body.rotation_euler = (roll, pitch, 0)
        self.body.keyframe_insert("location", frame=f); self.body.keyframe_insert("rotation_euler", frame=f)
        for w in self.wheels:
            w.rotation_euler = (0, dist / self.WR, 0); w.keyframe_insert("rotation_euler", frame=f)

    def _pose_fn(self, f0, f1, path, ease, yaw_fn=None):
        P = Path(path)
        e = EASES.get(ease, EASES["inout"])

        def at(f):
            u = e(min(max((f - f0) / max(1, f1 - f0), 0.0), 1.0))
            p, hd, d = P.at(u)
            return p, (yaw_fn(f, hd) if yaw_fn else hd), d
        return at

    def drive(self, f0, f1, path, ease="inout", start_dist=0.0):
        """Drive along path points [(x, y), ...] from f0 to f1, heading along the road, wheels turning."""
        at = self._pose_fn(f0, f1, path, ease)
        for f in range(f0, f1 + 1):
            p, hd, d = at(f)
            self._key(f, p, hd, start_dist + d, bob=0.01 * math.sin(f * 1.3))
        self.at = at
        return at

    def skid_in(self, f0, f1, start, stop, yaw0=0.0, yaw1=30.0, smoke=True, marks=True, spray=True, seed=11):
        """The vehicle opening: races in from `start`, brakes hard and slides sideways to `stop`,
        its tail swinging out (heading yaw0 -> yaw1 degrees), body rolling into the slide and
        rocking back as it halts. Tyre smoke pours off the rear tyres, dark skid marks are laid
        down, and gravel and dust spray out at the stop."""
        P = Path([start, stop])
        e = EASES["brake"]
        y0, y1 = math.radians(yaw0), math.radians(yaw1)
        slide = lambda u: min(1.0, max(0.0, (u - 0.35) / 0.65))
        frames = range(f0, f1 + 1)

        def at(f):
            u = min(max((f - f0) / max(1, f1 - f0), 0.0), 1.0)
            p, hd, d = P.at(e(u))
            s = slide(u)
            yaw = y0 + (y1 - y0) * (1 - (1 - s) ** 2)
            return p, yaw, d
        for f in frames:
            u = (f - f0) / max(1, f1 - f0)
            p, yaw, d = at(f)
            s = slide(u)
            roll = -math.radians(6) * math.sin(math.pi * s) if u < 1 else 0.0
            pitch = math.radians(2.5) * math.exp(-max(0, f - f1 + 6) / 4.0) * (1 if s > 0.7 else 0)
            self._key(f, p, yaw, d * (1 - 0.6 * s), roll=roll, pitch=pitch)
        for k in range(1, 16):                       # rocks back on its springs after the stop
            p, yaw, d = at(f1)
            self._key(f1 + k, p, yaw, d * 0.4, roll=math.radians(2.0) * math.exp(-k / 4) * math.sin(k * 1.4))
        self.at = at
        fs = f0 + int((f1 - f0) * 0.35)
        if smoke:
            for wname, sd in (("rear_near", 1), ("rear_far", 2), ("front_near", 3)):
                loc = self.wheel_point(wname)
                src = (lambda L: (lambda f: self._world_at(at, f, L)))(loc)
                tyre_smoke(src, fs, f1 + 4, heavy=0.8 if "rear" in wname else 0.45, seed=seed + sd)
        if marks:
            for wname in ("rear_near", "rear_far", "front_near", "front_far"):
                loc = self.wheel_point(wname)
                pts = [tuple(self._world_at(at, f, loc))[:2] for f in range(fs, f1 + 1, max(1, (f1 - fs) // 6))]
                if len(pts) >= 2:
                    skid_marks(pts, width=0.18, appear=(fs, f1))
        if spray:
            for wname in ("front_near", "rear_near"):
                gravel(lambda f, L=self.wheel_point(wname): self._world_at(at, f, L), f1 - 3, n=30,
                       toward=(math.cos(y1 - math.pi / 2), math.sin(y1 - math.pi / 2), 0), speed=3.2, seed=seed)
                dust(lambda f, L=self.wheel_point(wname): self._world_at(at, f, L), f1 - 6, f1 + 6, every=2, seed=seed, size=1.4)
        return at

    def drive_off(self, f0, f1, start, path_to, smoke=True, seed=21):
        """Pull away hard: wheelspin smoke for a moment, exhaust puffs, dust, accelerating away."""
        at = self.drive(f0, f1, [start] + list(path_to), ease="in")
        if smoke:
            loc = self.wheel_point("rear_near")
            tyre_smoke(lambda f: self._world_at(at, f, loc), f0, f0 + 10, heavy=0.7, seed=seed)
        exhaust(lambda f: self._world_at(at, f, self.wheel_point("exhaust")), f0, f1, seed=seed + 1)
        dust(lambda f: self._world_at(at, f, self.wheel_point("rear_near")), f0 + 6, f1, every=3, seed=seed + 2)
        return at

    @staticmethod
    def _world_at(at, f, local):
        p, yaw, _ = at(f)
        c, s = math.cos(yaw), math.sin(yaw)
        return Vector((p.x + local[0] * c - local[1] * s, p.y + local[0] * s + local[1] * c, local[2]))
