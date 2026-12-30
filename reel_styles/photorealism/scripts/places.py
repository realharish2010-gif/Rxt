"""places.py: the ready-made places of the Photorealism style, and the director that films them.

A ready-made place is a complete, real-looking world that was built once (days of work: real survey data, thousands
of parts) and is loaded, never built, in a Reel. A Reel chooses SPOTS in it and films its own characters there:

    D = places.Director(S, FRAMES)
    with D.place("crossing", "times_square/crossing") as at:      # a name for the shot list, and place/spot
        b1 = at.buddy()                                           # on the spot's mark, facing the lens
        b1.mood("shocked", 1); b1.pose(1, FRAMES); b1.finish(FRAMES)
    D.shot(0.0, 3.0, "crossing", b1, size="medium", move="dolly_in")

Adding a place: a folder places/<id>/ with place.json (what it is, its spots, its light) and, when it needs more than
the World class here gives it, a world.py with `class World(places.World)`. Its data file (place.blend and what goes
with it) is listed in place.json and fetched by ready_places.py; see README.md in the places folder.
"""
import importlib.util
import json
import math
import os
import pathlib
import sys
import time

import bpy
import numpy as np
from mathutils import Quaternion, Vector

import develop as dev
import film
import kit
from buddy import GOLD, Buddy

HERE = pathlib.Path(__file__).resolve().parent.parent / "places"
DATA = pathlib.Path(os.environ.get("RXT_PLACES") or pathlib.Path.home() / ".cache" / "rxt-places")


def catalog():
    """{place id: its place.json} of every ready-made place."""
    return {p.parent.name: json.loads(p.read_text()) for p in sorted(HERE.glob("*/place.json"))}


def world(wid):
    d = HERE / wid
    if not (d / "place.json").exists():
        raise SystemExit(f"no ready-made place {wid!r}: there are {', '.join(catalog())}")
    if not (d / "world.py").exists():
        if "photo" in json.loads((d / "place.json").read_text()):
            import photoplace                 # made by the machine from a 360-degree photo (photo_places.py)
            return photoplace.World(wid)
        return World(wid)
    spec = importlib.util.spec_from_file_location("place_" + wid, d / "world.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m               # numba looks a compiled function's module up by name
    spec.loader.exec_module(m)
    return m.World(wid)


def bearing(v):
    """Compass angle of a direction seen from above: 0 = along +Y, positive towards +X, in degrees."""
    return math.degrees(math.atan2(v[0], v[1]))


def turned(az, near):
    """The same bearing written close to `near` (350 and -10 are one direction)."""
    return near + (az - near + 180) % 360 - 180


def _out(v, turn):
    c, s = math.cos(turn), math.sin(turn)
    return Vector((v[0] * c + v[1] * s, v[1] * c - v[0] * s, v[2] if len(v) > 2 else 0.0))


def _into(v, turn):
    c, s = math.cos(turn), math.sin(turn)
    return Vector((v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]))


class World:
    """One ready-made place. It is loaded only when the first of its frames is drawn, so planning a Reel stays quick."""

    def __init__(self, wid):
        self.id = wid
        self.info = json.loads((HERE / wid / "place.json").read_text())
        self.look, self.spots = self.info["look"], self.info["spots"]
        self.turn = math.radians(self.info.get("turn", 0))
        self.data = DATA / wid
        self.changes = []                    # what the Reel changes in it (its own words on a screen...), done on loading
        self.coll, self.skies = None, []
        self.scale = 1.0

    # A place may have axes of its own ("turn": the bearing its y axis runs along): marks, camera boxes and lights in
    # place.json are written in them.
    def out(self, v):
        """A point in the place's own axes -> Blender's world."""
        return _out(v, self.turn)

    def into(self, v):
        """Blender's world -> the place's own axes."""
        return _into(v, self.turn)

    def box_turn(self, spot):
        """The bearing (radians) along which a spot's camera box ("cam") lies."""
        return self.turn

    # ------------------------------------------------------------- loading
    def load(self, S):
        if self.coll:
            return
        t = time.time()
        f = self.data / "place.blend"
        if not f.exists():
            raise SystemExit(f"the place {self.id!r} is not on this machine: python ready_places.py fetch photorealism/{self.id}")
        with bpy.data.libraries.load(str(f)) as (src, dst):
            dst.collections = [c for c in src.collections if c.startswith(self.info["prefix"])]
            dst.worlds = list(src.worlds)
            dst.node_groups = [n for n in src.node_groups if n.startswith("rxt_")]
        self.coll = bpy.data.collections.new("ready_" + self.id)
        S.collection.children.link(self.coll)
        self.parts = {c.name[len(self.info["prefix"]):]: c for c in dst.collections if c}
        for c in self.parts.values():
            self.coll.children.link(c)
        self.skies = [w for w in dst.worlds if w]
        self.coll.hide_viewport = self.coll.hide_render = True      # rendering ignores hide_viewport; planning is quick
        self.curve = np.load(self.data / "curve.npy")
        self.prepare(S)
        for change in self.changes:
            change()
        print(f"PLACE {self.id} loaded in {time.time() - t:.0f}s", flush=True)

    def prepare(self, S):
        """What this place needs once after loading (people, clocks)."""

    def sky_of(self, spot):
        """The sky (a Blender world) over one spot."""
        return self.skies[0] if self.skies else None

    def behind(self, spot):
        """What polished things mirror at one spot (rows for Spot.mirrors): its own or the place's."""
        return spot.spot.get("behind", self.info.get("behind", []))

    def show(self, on):
        if self.coll and self.coll.hide_render == on:
            self.coll.hide_render = not on

    # ------------------------------------------------------------- drawing
    def stage(self, D, i, lo, hi):
        """Called before shot i's raw frames lo..hi are drawn."""
        S = D.S
        self.load(S)
        for p in D.places.values():
            if p.world3d is self:
                p.world = self.sky_of(p)
        D._state = None
        D._apply(i)
        for k, v in self.info.get("cycles", {}).items():
            setattr(S.cycles, k, v)
        r = S.render
        r.use_simplify = True
        r.simplify_subdivision_render = 6
        S.cycles.texture_limit_render = "2048"
        r.film_transparent = bool(self.info.get("transparent"))      # a far view is put in behind it later
        S.view_layers[0].use_pass_environment = not r.film_transparent

    def ground_row(self, cam, h):
        """The row where the ground begins (the horizon), for a level place."""
        fwd = -cam.M[:3, 2]
        down = math.atan2(-fwd[2], math.hypot(fwd[0], fwd[1]))
        return h / 2 + cam.sh - cam.f * math.tan(max(-1.2, min(1.2, down)))

    def bands(self, cam, h, draft=False):
        """Level bands (first row, end row, samples) a raw frame is drawn in."""
        up, low = (self.info["samples"] + self.info["samples"])[:2]
        if draft:
            return [(0, h, 10)]
        cut = int(self.ground_row(cam, h) - .073 * h)
        if up == low or cut < .15 * h:
            return [(0, h, low)]
        return [(0, h, up)] if cut > .92 * h else [(0, cut, up), (cut, h, low)]

    def finish(self, D, i, f, F, cams, scale):
        """The finished picture of frame f of shot i (0..1, rows from the top) from its raw frames F."""
        L, cam, z = self.look, cams[f], np.minimum(F[f]["z"], 1e6)
        s = scale * L.get("scale", .555)
        d, g, e, a, n, _ = dev.share(F, cams, f, road=L.get("road"), scale=scale)
        r = dev.clean((d + g + e).astype(np.float32), a, n, keep=L.get("keep", .12) if scale == 1 else .04)
        if scale == 1:
            r = dev.shutter(r, dev.velocity(F[f]), z)
        r = dev.defocus(r, z, cam.focus, cam.blur)
        r = self.air(r, z, f, cam, s)
        spot = D.places[D.shots[i].place]
        return dev.print_(r.astype(np.float32), self.curve, s=s, bloom=L.get("bloom", .035), vignette=L.get("vignette", .2),
                          ev=L.get("ev", 0) + spot.ev, wb=L.get("wb", (1, 1, 1)))

    def air(self, im, z, f, cam, s):
        return dev.mist(im, z, s, **self.look["mist"]) if "mist" in self.look else im


class Spot(film.Place):
    """One spot of a ready-made place, with the Reel's own characters and props in it."""

    def __init__(self, D, name, w, spot, ev=0.0):
        if spot not in w.spots:
            raise SystemExit(f"{w.id} has no spot {spot!r}: {', '.join(w.spots)}")
        self.spot, self.world3d, self.ev = w.spots[spot], w, ev + w.spots[spot].get("ev", 0.0)
        self.mark = w.out(self.spot["mark"])
        self.turn = w.box_turn(self.spot)
        super().__init__(D, name, 0.0, self.spot["cam"])
        self.actors = []

    def out(self, v):
        """A point in the axes of the spot's camera box -> Blender's world."""
        return _out(v, self.turn)

    def into(self, v):
        return _into(v, self.turn)

    def __exit__(self, *exc):
        super().__exit__(*exc)
        if not exc[0]:
            self.mirrors(self.world3d.behind(self))
        return False

    def mirrors(self, rows):
        """What stands behind the camera in a real place (more screens, a bright sky) is not built, but polished things in
        front of it must mirror something: soft lights there, seen only by what this Reel puts in the place. A row is
        [right, back, up, width, height, red, green, blue, brightness]: metres from the mark as the lens sees it, `back`
        counted towards the lens."""
        for o in [o for o in self.coll.objects if o.name.startswith("behind")]:
            bpy.data.objects.remove(o)
        mine = [o for o in self.coll.objects if o.type in ("MESH", "CURVE", "FONT")]
        if not mine:
            return
        name = "mirrors_" + self.name
        rec = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        for o in mine:
            if o.name not in rec.objects:
                rec.objects.link(o)
        dark = self.world3d.info.get("dark_behind")
        if dark:                                     # a street behind the lens, not open sky: only mirrors see this wall
            self._wall(*dark)
        for n, (right, back, up, w, h, r, g, b, bright) in enumerate(rows):
            ld = bpy.data.lights.new(f"behind{n}", "AREA")
            ld.shape, ld.size, ld.size_y, ld.color = "RECTANGLE", w, h, (r, g, b)
            ld.energy = bright * math.pi * w * h
            o = bpy.data.objects.new(ld.name, ld)
            o.location = self.at(right, -back, up)
            o.rotation_euler = (self.at(up=1.0) - o.location).to_track_quat("-Z", "Y").to_euler()
            o.visible_camera = False
            o.light_linking.receiver_collection = rec
            self.coll.objects.link(o)

    def _wall(self, back, w, h, r, g, b):
        me = bpy.data.meshes.new("behind_wall")
        me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new("behind_wall")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs["Color"].default_value = (r, g, b, 1)
        nt.links.new(e.outputs[0], out.inputs[0])
        m.cycles.emission_sampling = "NONE"
        me.materials.append(m)
        o = bpy.data.objects.new("behind_wall", me)
        o.location, o.rotation_euler = self.at(0, -back, -.5), (0, 0, self.facing())
        for k in ("camera", "diffuse", "transmission", "volume_scatter", "shadow"):
            setattr(o, "visible_" + k, False)
        self.coll.objects.link(o)

    def at(self, right=0.0, away=0.0, up=0.0):
        """A point seen from the lens: metres to the right of the mark, further away from it, and above the ground."""
        a = math.radians(self.spot["az"])
        x = self.mark.x + right * math.cos(a) + away * math.sin(a)
        y = self.mark.y - right * math.sin(a) + away * math.cos(a)
        return Vector((x, y, self.height(x, y) + up))

    def height(self, x, y):
        """Height of the ground there."""
        return self.world3d.height(x, y) if hasattr(self.world3d, "height") else self.spot.get("z", 0.0)

    def view(self, lens):
        """The bearings the lens axis may take. "view" is that range itself; "edge" is what the picture's own edges may
        show, so a wide lens gets less room than a long one."""
        lo, hi = self.spot.get("view", (-360, 720))
        if "edge" in self.spot:
            half = math.degrees(math.atan(18.0 / lens * 9 / 16))
            lo, hi = max(lo, self.spot["edge"][0] + half), min(hi, self.spot["edge"][1] - half)
        return (lo, hi) if lo < hi else ((lo + hi) / 2 - .1, (lo + hi) / 2 + .1)

    def facing(self, turn=0.0):
        """The rz that makes something face the lens (turn: degrees away from it)."""
        return math.radians(turn - self.spot["az"])

    def buddy(self, right=0.0, away=0.0, turn=0.0, **kw):
        """The coin buddy on the spot's mark (or `right`/`away` metres from it), facing the lens (or `turn` degrees off)."""
        kw = {"scale": .62, "seed": 3, **kw}
        b = Buddy(loc=self.at(right, away), rz=self.facing(turn), **kw)
        self.actors.append(b)
        return b

    def walk(self, b, f0, f1, right, away):
        """Walks a buddy to a point given like at(), feet on the ground all the way (pose it with walk=1 yourself).
        Going sideways it turns to where it goes, its face still to the lens, and back again when it is there."""
        a, e = b.g.location.copy(), self.at(right, away)
        self._heads(b, f0, f1, _into(e - a, math.radians(self.spot["az"])))
        b.walk_to(f0, f1, (e.x, e.y))
        for fc in film._fcurves(b.g.animation_data.action):
            if fc.data_path == "location" and fc.array_index == 2:
                for kp in fc.keyframe_points:
                    if f0 <= kp.co.x <= f1:
                        u = min(max((kp.co.x - f0) / max(1, f1 - f0), 0), 1)
                        u = u * u * (3 - 2 * u)
                        kp.co.y = self.height(a.x + (e.x - a.x) * u, a.y + (e.y - a.y) * u)
                fc.update()
        b.g.location.z = e.z

    def _heads(self, b, f0, f1, way, least=35, most=60):
        """Turns the buddy the way it walks (`way`: to the right, away from the lens). Without it, it would slide along sideways."""
        if abs(way.x) < .5 * abs(way.y) or abs(way.x) < .15:
            return                                              # to the lens or away from it: as it was placed
        z = lambda f: next((c.evaluate(f) for c in (film._fcurves(b.g.animation_data.action) if b.g.animation_data and b.g.animation_data.action else ())
                            if c.data_path == "rotation_euler" and c.array_index == 2), b.g.rotation_euler.z)
        was = z(f0)
        turn = (math.degrees(was - self.facing()) + 180) % 360 - 180          # degrees away from the lens, to its right
        side = math.copysign(1, way.x)
        if least <= turn * side <= 110:
            return                                              # it looks that way already
        now = was + math.radians(side * min(max(abs(turn), least), most) - turn)
        for f, rz in ((f0 - 5, was), (f0 + 3, now), (f1 - 3, now), (f1 + 6, was)):
            kit.key(b.g, "rotation_euler", f, (0, 0, rz))


class Director(film.Director):
    """film.Director for ready-made places: the lens stays where the place was built to be seen from."""

    def __init__(self, scene=None, frames=None, **personality):
        super().__init__(scene, frames, style="photorealism", **personality)
        self.worlds = {}

    def place(self, name, spot, ev=0.0):
        """`with D.place("crossing", "times_square/crossing") as at:` puts the Reel's characters at a spot of a ready-made
        place. ev: a little more or less light, in stops (the place sets the right exposure itself)."""
        assert name not in self.places, f"place {name!r} built twice"
        wid, _, sp = spot.partition("/")
        if wid not in self.worlds:
            self.worlds[wid] = world(wid)
        p = self.places[name] = Spot(self, name, self.worlds[wid], sp, ev)
        return p

    def shot(self, t0, t1, place, *args, **kw):
        """film.Director.shot. A place whose picture ends somewhere ("edge") can't be swept past: a whip there becomes a blend."""
        ends = [p for p in {place, *(s.place for s in self.shots[-1:])} if p in self.places and "edge" in self.places[p].spot]
        if ends and str(kw.get("into", "")).startswith("whip"):
            print(f"NOTE no whip beside {ends[0]!r}, its picture ends there: blended instead", flush=True)
            kw["into"] = "blend"
        return super().shot(t0, t1, place, *args, **kw)

    def finish(self):
        super().finish()
        extra = bpy.data.collections.get("film_burst")               # the opening's coins and ring
        for coll in [p.coll for p in self.places.values()] + ([extra] if extra else []):
            for o in coll.all_objects:
                o.pass_index = 2                                     # develop.share: things that move by the Reel's story
        coin = bpy.data.materials.get("film_coin_gold")              # those coins are of the buddy's satin gold
        if coin:
            b = coin.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*GOLD, 1), .36
        self._work()

    def _report(self, problems, notes, speeds):
        """The film check. A Reel whose place was picked on the website (ready_places.brief) happens in that place."""
        try:
            want = json.loads(pathlib.Path("style.json").read_text()).get("place")
        except (OSError, ValueError):
            want = None
        if want:
            there = [s for s in self.shots if self.places[s.place].world3d.id == want]
            share = sum(s.f1 - s.f0 + 1 for s in there) / self.frames
            if share < .5:
                problems.append(f"only {share:.0%} of the Reel is filmed in {want}, the place picked for it: film at least half of it there")
            if self.shots[0] not in there:
                problems.append(f"the Reel does not open in {want}, the place picked for it")
        super()._report(problems, notes, speeds)

    def _work(self):
        """Adds to film.json how long each frame takes compared with the others, so that the render machines get equal
        shares: where two places mix both are drawn, and some places are quicker than others ("work" in place.json)."""
        runs = []
        for f in range(1, self.frames + 1):
            w = sum(self.places[self.shots[i].place].world3d.info.get("work", 1.0) for i in {self.owner[f], *self.mix.get(f, ())[:1]})
            if runs and runs[-1][1] == w:
                runs[-1][0] += 1
            else:
                runs.append([1, w])
        p = pathlib.Path("film.json")                                # written by film.Director.finish just now
        try:
            p.write_text(json.dumps({**json.loads(p.read_text()), "work": runs}, indent=1))
        except (OSError, ValueError):
            pass

    def _apply(self, i):
        if self._state == i:
            return
        super()._apply(i)
        now = self.places[self.shots[i].place].world3d
        for w in self.worlds.values():
            w.show(w is now)

    def _clamp(self, sh, v):
        p = self.places[sh.place]
        return p.out(super()._clamp(sh, p.into(v)))

    def _frame_pose(self, sh, i, f):
        """Keeps the lens axis inside the angles the place holds up in: the camera swings round its subject instead."""
        cam, aim, lens, eye, d = super()._frame_pose(sh, i, f)
        lo, hi = self.places[sh.place].view(lens)
        mid, room = (lo + hi) / 2, max(0.0, (hi - lo) / 2 - 4)
        az = turned(bearing(aim - cam), mid)
        off = min(max(az, mid - room), mid + room) - az
        if abs(off) > .01 and not (sh.pos and sh.look):
            q = Quaternion((0, 0, 1), math.radians(-off))
            cam, aim = eye + q @ (cam - eye), eye + q @ (aim - eye)
            inside = self._clamp(sh, cam)
            if (inside - cam).length > 1e-3:
                nd = max((inside - eye).length, .3)
                lens = max(14.0, lens * min(1, nd / max((cam - eye).length, .3)))
                cam = inside
        return cam, aim, lens, eye, d

    def _hold(self, sh, cam, aim, lens):
        """Turns the aim back where a move (or the opening's wide lens) would look past the angles the place holds up in."""
        lo, hi = self.places[sh.place].view(lens)
        mid, room = (lo + hi) / 2, max(0.0, (hi - lo) / 2 - .5)
        az = turned(bearing(aim - cam), mid)
        off = min(max(az, mid - room), mid + room) - az
        if abs(off) > .01 and not (sh.pos and sh.look):
            aim = cam + Quaternion((0, 0, 1), math.radians(-off)) @ (aim - cam)
            sh.held = max(getattr(sh, "held", 0.0), abs(off))
        return aim

    def _moved(self, sh, *a):
        cam, aim, lens = super()._moved(sh, *a)
        return cam, self._hold(sh, cam, aim, lens), lens

    def _opener(self, sh, *a):
        cam, aim, lens, near = super()._opener(sh, *a)
        return cam, self._hold(sh, cam, aim, lens), lens, near

    def _set_check(self, problems, notes, **_):
        """Ready-made places need no check of their dressing. What can go wrong is where the lens stands and looks."""
        self.set_report = []
        for i, sh in enumerate(self.shots):
            p = self.places[sh.place]
            beyond, outside, seen, gone = 0.0, False, [], []
            a, b = p.spot["cam"]
            for f in range(sh.f0, sh.f1 + 1, 5):
                who = self._point(sh.subject, f)
                self.S.frame_set(f)
                M = self.cams[i].matrix_world
                if who is not None:
                    v = M.inverted() @ who
                    gone.append(v.z >= 0 or abs(v.x / v.z) * self.cams[i].data.lens / 20.25 > .3)      # .5 is the edge of the picture (upright: 20.25 mm wide)
                lo, hi = p.view(self.cams[i].data.lens)
                az = turned(bearing(-M.col[2].xyz), (lo + hi) / 2)
                seen.append(az)
                beyond = max(beyond, lo - az, az - hi)
                v = p.into(M.translation)
                outside |= any(v[k] < a[k] - .3 or v[k] > b[k] + .3 for k in range(3))
            held = getattr(sh, "held", 0.0)
            if held > 9:
                problems.append(f"the move of the shot at {sh.t0}s swings {held:.0f} degrees past what {sh.place!r} is built for and loses its "
                                f"subject: a smaller move (amount=), another yaw= or a longer lens")
            if beyond > 1:
                problems.append(f"the shot at {sh.t0}s looks {beyond:.0f} degrees past what {sh.place!r} is built for "
                                f"(bearings {min(seen):.0f} to {max(seen):.0f}): change yaw=, use a longer lens or a smaller move")
            if sum(gone) > len(gone) / 3:
                problems.append(f"the subject of the shot at {sh.t0}s is at the edge of the picture or outside it for {sum(gone) / len(gone):.0%} of the shot: "
                                f"follow it (a track move), let it walk less far, or change yaw=")
            if outside:
                problems.append(f"the camera of the shot at {sh.t0}s leaves the part of {sh.place!r} that is built for it")
        for name, p in self.places.items():
            for b in p.actors:
                for f in range(1, self.frames + 1, 15):
                    self.S.frame_set(f)
                    v = b.g.matrix_world.translation
                    away = math.hypot(v.x - p.mark.x, v.y - p.mark.y)
                    if away > p.spot.get("room", 3.0) + .2:
                        problems.append(f"a character in {name!r} walks {away:.1f} m from the mark (at most {p.spot.get('room', 3.0)} m is free there)")
                        break
        self.S.frame_set(1)
