"""Builds the set library (models/, surfaces/, skies/, catalog.json) from Poly Haven's CC0 scans.

Only needed to ADD things: the built files are in the repo, so a Reel never downloads anything.
  1. add ids from polyhaven.com to library.json (all CC0; no brands, weapons, tobacco or alcohol)
  2. python3 build_library.py fetch            downloads the 1k originals to /tmp/ph (needs network)
  3. <blender python> build_library.py models [k n]   -> models/<id>.glb, decimated, small textures (part k of n)
  4. python3 build_library.py surfaces         -> surfaces/<id>/{col,hgt,rough}.jpg
  5. <blender python> build_library.py skies   -> skies/<id>.exr (half float, lossy DWAA)
The maker's name on Television_01 and television_02 was painted out of their textures by hand: do it again if you
rebuild those two.
Models are one mesh with a few materials, standing on z=0, centred on x and y, facing -y, real size.
"""
import concurrent.futures as cf
import json, os, pathlib, re, sys, urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
TMP = pathlib.Path("/tmp/ph")
API = "https://api.polyhaven.com/files/"
TIERS = ((0.35, 7000, 512), (0.9, 12000, 512), (99, 18000, 1024))   # up to this size (m): triangles, texture px
LEAFY = ("plant", "shrub", "fern", "pachira", "calathea", "anthurium", "weed", "dandelion", "branches",
         "periwinkle", "celandine", "nettle", "grass_")
TREES = ("tree_small_02", "island_tree_02")                 # millions of leaves: whole leaves are taken out, never collapsed


def thin(o, tris=220000):
    """Takes whole leaves out of a tree until about `tris` are left, and grows the rest to keep the crown full."""
    import numpy as np
    me = o.data; n = len(me.vertices)
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    lab = np.arange(n)
    for _ in range(80):                                     # every loose piece ends up with one label
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy()
        np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m)
        if (new == lab).all():
            break
        lab = new
    _, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True)
    leaf = cnt < 400                                        # bigger pieces are wood
    now = sum(len(p.vertices) - 2 for p in me.polygons)
    wood = now * cnt[~leaf].sum() / n
    keep = min(1.0, max(0.02, (tris - wood) / max(now - wood, 1)))
    rng = np.random.default_rng(5); stay = ~leaf | (rng.random(len(cnt)) < keep)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mid = np.stack([np.bincount(inv, co[:, a]) / cnt for a in range(3)], 1)
    g = np.where(leaf, min(2.2, keep ** -0.42), 1.0)[inv][:, None]
    me.vertices.foreach_set("co", (mid[inv] + (co - mid[inv]) * g).ravel().astype(np.float32))
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[int(k)] for k in np.nonzero(~stay[inv])[0]], context="VERTS")
    bm.to_mesh(me); bm.free()
    print("THIN", o.name, now, "->", sum(len(p.vertices) - 2 for p in me.polygons), "wood", int(wood), "keep", round(keep, 3))


def parts():
    """Things cut out of a bigger kit: {id: [source model, regex of the pieces to keep, "bay"?]}.
    "bay" = a 3 m building bay: pieces share one origin and the wall plane stays at y = 0."""
    return json.loads((HERE / "library.json").read_text())["parts"]


def ids(kind):
    return {i: c for c, v in json.loads((HERE / "library.json").read_text())[kind].items() for i in v.split()}


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=90)


def _get(url, path):
    path = pathlib.Path(path)
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _open(url).read()
    path.with_suffix(".part").write_bytes(data); path.with_suffix(".part").rename(path)


def _fetch(job):
    kind, i = job
    if kind == "models" and i in parts():
        i = parts()[i][0]
    for attempt in range(4):
        try:
            f = json.loads(_open(API + i).read())
            if kind == "models":
                g = f["gltf"]["1k"]["gltf"]
                for rel, x in g["include"].items():
                    _get(x["url"], TMP / "models" / i / rel)
                _get(g["url"], TMP / "models" / i / f"{i}.gltf")
            elif kind == "surfaces":
                for want, key in (("col", "Diffuse"), ("col", "col_01"), ("col", "coll1"), ("hgt", "Displacement"), ("ao", "AO"), ("rough", "Rough")):
                    if key in f:
                        _get(f[key]["1k"]["jpg"]["url"], TMP / "surfaces" / i / f"{want}.jpg")
            else:
                _get(f["hdri"]["2k"]["hdr"]["url"], TMP / "skies" / f"{i}.hdr")
            return None
        except Exception as e:
            err = e
    return f"{kind}/{i}: {err}"


def fetch():
    jobs = [(k, i) for k in ("models", "surfaces", "skies") for i in ids(k)]
    with cf.ThreadPoolExecutor(12) as ex:
        bad = [r for r in ex.map(_fetch, jobs) if r]
    print(len(jobs), "assets;", "failed:", bad)


def models(k=0, n=1):
    import bpy
    from mathutils import Matrix, Vector
    out = HERE / "models"; out.mkdir(exist_ok=True)
    meta = {}
    for i, cat in sorted(ids("models").items())[k::n]:
        dst = out / f"{i}.glb"; info = out / f"{i}.json"
        if dst.exists():
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        src, keep, *flag = parts().get(i, [i, ""])
        bpy.ops.import_scene.gltf(filepath=str(TMP / "models" / src / f"{src}.gltf"))
        obs = [o for o in bpy.data.objects if o.type == "MESH" and re.search(keep, o.name)]
        for o in [o for o in bpy.data.objects if o.type == "MESH" and o not in obs]:
            bpy.data.objects.remove(o)
        bay = "bay" in flag
        if bay:
            for o in obs:
                o.location = (0, 0, 0)
        for m_ in list(bpy.data.materials):
            if not any(m_ == s_.material for o in obs for s_ in o.material_slots):
                bpy.data.materials.remove(m_)
        bpy.data.orphans_purge(do_recursive=True)
        tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
        big = max(max((o.matrix_world @ Vector(c))[a] for o in obs for c in o.bound_box)
                  - min((o.matrix_world @ Vector(c))[a] for o in obs for c in o.bound_box) for a in range(3))
        _, lim, px = next(t for t in TIERS if big <= t[0])
        if any(w in i for w in LEAFY):                       # leaves are cards: they break if collapsed too far
            lim, px = 40000, 512
        if i in TREES:
            px = 1024
            for o in obs:
                thin(o)
        elif tris > lim:
            for o in obs:
                md = o.modifiers.new("d", "DECIMATE"); md.ratio = min(1.0, max(lim / tris, 0.02))
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.convert(target="MESH")
        for o in obs:
            o.data = o.data.copy() if o.data.users > 1 else o.data
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(obs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        lo = Vector([min(v.co[a] for v in o.data.vertices) for a in range(3)])
        hi = Vector([max(v.co[a] for v in o.data.vertices) for a in range(3)])
        c = (lo + hi) / 2
        o.data.transform(Matrix.Translation((-c.x, 0 if bay else -c.y, 0 if bay else -lo.z)))
        size = [round(hi[a] - lo[a], 3) for a in range(3)]
        if len(o.data.materials) > 2:
            px //= 2
        for img in bpy.data.images:
            p = px if any(w in img.name for w in ("diff", "col", "alpha")) else max(256, px // 2)   # relief and gloss need less
            if img.size[0] > p:
                img.scale(p, max(1, int(p * img.size[1] / img.size[0])))
        for x in list(bpy.data.objects):
            if x != o:
                bpy.data.objects.remove(x)
        o.name = i
        o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB", export_image_format="WEBP",
                                  export_image_quality=80, export_animations=False, export_yup=True)
        t2 = sum(len(p.vertices) - 2 for p in o.data.polygons)
        info.write_text(json.dumps({"kind": cat, "size": size, "tris": t2}))
        print("MODEL", i, size, tris, "->", t2, dst.stat().st_size // 1024, "KB", flush=True)


def surfaces():
    from PIL import Image, ImageOps
    for i in ids("surfaces"):
        if (HERE / "surfaces" / i / "col.jpg").exists():
            continue
        d = HERE / "surfaces" / i; d.mkdir(parents=True, exist_ok=True); s = TMP / "surfaces" / i
        Image.open(s / "col.jpg").convert("RGB").save(d / "col.jpg", quality=80)
        # relief as a height map: it works with box projection, so nothing needs UVs
        h = Image.open(next(p for p in (s / "hgt.jpg", s / "ao.jpg", s / "col.jpg") if p.exists())).convert("L")
        ImageOps.autocontrast(h, cutoff=0.2).save(d / "hgt.jpg", quality=88)
        r = Image.open(s / "rough.jpg").convert("L")
        r.resize((512, 512), Image.LANCZOS).save(d / "rough.jpg", quality=78)


def skies():
    import bpy
    out = HERE / "skies"; out.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    st = bpy.context.scene.render.image_settings
    st.file_format = "OPEN_EXR"; st.color_depth = "16"; st.exr_codec = "DWAA"; st.color_mode = "RGB"
    for i in ids("skies"):
        img = bpy.data.images.load(str(TMP / "skies" / f"{i}.hdr"))
        if ids("skies")[i] in ("interior", "studio"):        # rooms: light and reflections only, never seen sharp
            img.scale(1024, 512)
        img.save_render(str(out / f"{i}.exr"), scene=bpy.context.scene)
        print("SKY", i, (out / f"{i}.exr").stat().st_size // 1024, "KB", flush=True)


def catalog():
    from PIL import Image, ImageStat
    f = HERE / "catalog.json"
    was = json.loads(f.read_text())["models"] if f.exists() else {}
    c = {"models": {}, "surfaces": {}, "skies": ids("skies")}
    for i in ids("models"):
        p = HERE / "models" / f"{i}.json"
        c["models"][i] = json.loads(p.read_text()) if p.exists() else was[i]
    for i, cat in ids("surfaces").items():
        im = Image.open(HERE / "surfaces" / i / "col.jpg")
        c["surfaces"][i] = {"kind": cat, "mean": [round(v / 255, 3) for v in ImageStat.Stat(im).mean]}
    (HERE / "catalog.json").write_text(json.dumps(c))
    for i in c["models"]:
        (HERE / "models" / f"{i}.json").unlink(missing_ok=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"fetch": fetch, "surfaces": surfaces, "skies": skies, "catalog": catalog,
     "models": lambda: models(*(int(x) for x in a[1:3]))}[a[0]]()
