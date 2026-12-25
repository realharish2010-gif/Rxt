"""crowd.py: the people of a ready-made city place. They really walk (24 poses of a two-step cycle, feet planted), and each
shot gets its own staging: only who the lens can see, everyone centred on where they look best halfway through the
shot, nobody in front of the lens or the Reel's characters, nobody walking through anybody.

Bodies are heavy, so a body in the distance is one moving person shown in many places; the ones near the lens get a body
and a rhythm of their own.
"""
import math
import random

import bpy
import numpy as np

import film

POSES = 24


def _curves(action, owner, path, keys, index=0):
    """Sets one animation curve in one go. keys: (n, 2) frames and values, straight lines between them."""
    fc = action.fcurve_ensure_for_datablock(owner, path, index=index)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(keys))
    fc.keyframe_points.foreach_set("co", np.asarray(keys, np.float32).ravel())
    fc.keyframe_points.foreach_set("interpolation", np.full(len(keys), 1, np.int32))
    fc.update()


def _action(idb):
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new("crowd")
    return ad.action


class Crowd:
    def __init__(self, data, bodies, parent):
        """data: {"crowd": [[body, x, y, z, heading, sx, sy, sz, speed]...], "walk": {body: {"S": way per pose, "hold"}}};
        bodies: the collection with body_<id> and lining_<id>; parent: the collection the people are put in."""
        self.walk = data["walk"]
        rows = data["crowd"]
        self.body = [r[0] for r in rows]
        self.at = np.array([r[1:5] for r in rows], np.float64)            # x, y, z, heading
        self.size = np.array([r[5:8] for r in rows], np.float64)
        self.walks = np.array([r[8] > 0 and r[0] in self.walk for r in rows])
        self.parts = {}
        for o in list(bodies.objects):
            kind, _, k = o.name.split(".")[0].partition("_")
            self.parts.setdefault(k, []).append(o)
        self.shared = {k: self._source(k, obs) for k, obs in self.parts.items()}
        self.coll = bpy.data.collections.new("crowd")
        parent.children.link(self.coll)
        self.slots = []
        for n, k in enumerate(self.body):
            e = bpy.data.objects.new(f"person{n:03d}", None)
            e.instance_type, e.instance_collection, e.empty_display_size = "COLLECTION", self.shared[k], .1
            e.location, e.scale, e.rotation_euler = self.at[n, :3], self.size[n], (0, 0, self.at[n, 3])
            self.coll.objects.link(e)
            self.slots.append(e)
        self.own = []

    def _source(self, k, obs):
        c = bpy.data.collections.new("body " + k)
        for o in obs:
            c.objects.link(o)
        return c

    def way(self, k, phase):
        """Metres walked at a phase of the step cycle (1 = two steps), for a body of size 1."""
        S = np.asarray(self.walk[k]["S"])
        n = np.floor(phase)
        x = (phase - n) * POSES
        a = np.minimum(x.astype(int), POSES - 1)
        return n * S[POSES] + S[a] + (S[a + 1] - S[a]) * (x - a)

    def _step(self, obs, phase, frames):
        """Writes the walking poses of one body: phase[j] at frames[j]."""
        x = (phase % 1.0) * POSES
        a = x.astype(int) % POSES
        b = x - np.floor(x)
        W = np.zeros((POSES, len(frames)))
        j = np.arange(len(frames))
        W[a, j] += 1 - b
        W[(a + 1) % POSES, j] += b
        for o in obs:
            keys = o.data.shape_keys
            if keys is None:
                continue
            act = _action(keys)
            for p in range(POSES):
                _curves(act, keys, f'key_blocks["k{p:02d}"].value', np.stack([frames, W[p]], -1))

    # ------------------------------------------------------------- staging a shot
    def stage(self, seed, lo, hi, mid, cams, keep_clear, near=17.0, most=22, fps=30.0):
        """People for raw frames lo..hi. mid: the frame at which everybody is at their own spot. cams: [(position, axis,
        half the view across in radians)] along the shot. keep_clear: [(points along the shot (n, 2), radius)]: the Reel's
        characters, and the line from the lens to them."""
        rng = np.random.default_rng(seed)
        frames = np.arange(lo - 2, hi + 3)
        tau = (frames - mid) / fps
        xy = self.at[:, :2]
        seen = np.zeros(len(xy), bool)
        close = np.full(len(xy), 1e9)
        for p, ax, half in cams:
            d = xy - np.array(p[:2])
            r = np.hypot(*d.T)
            off = np.abs((np.arctan2(d[:, 0], d[:, 1]) - math.atan2(ax[0], ax[1]) + math.pi) % (2 * math.pi) - math.pi)
            seen |= (off < half + math.radians(5) + np.arctan2(2.6, np.maximum(r, .1))) & (r > .3)
            close = np.minimum(close, r)
        h = self.at[:, 3]
        ahead = np.stack([np.sin(h), -np.cos(h)], -1)
        side = np.stack([np.cos(h), np.sin(h)], -1)
        # everybody's rhythm: the ones near the lens have their own, the others share it with their double
        phase0, rate = rng.random(len(xy)), rng.uniform(.86, 1.03, len(xy))
        twin = {k: (rng.random(), rng.uniform(.84, 1.0)) for k in self.shared}
        order = [n for n in np.argsort(close) if seen[n] and self.walks[n] and close[n] < near]
        own = set(order[:most])
        path = {}
        for n in np.nonzero(seen)[0]:
            if self.walks[n]:
                ph, fr = (phase0[n], rate[n]) if n in own else twin[self.body[n]]
                w = self.way(self.body[n], ph + fr * tau) - self.way(self.body[n], np.array([ph]))[0]
                path[n] = (xy[n] + ahead[n] * (self.size[n, 1] * w)[:, None], ph + fr * tau)
            else:
                path[n] = (np.repeat(xy[n][None], len(frames), 0), None)
        out = {n for n, (p, _) in path.items() if self._in_the_way(p, keep_clear, frames)}
        for n in out:
            del path[n]
        shift = self._make_room(path, own, side, ahead)
        for n in [n for n, s in shift.items() if s is None]:
            del path[n]
        self._write(path, own, shift, side, twin, tau, frames, rng)
        return len(path), len(own & set(path))

    @staticmethod
    def _in_the_way(p, keep_clear, frames):
        for pts, radius in keep_clear:
            q = pts[np.clip(((np.arange(len(frames)) / max(1, len(frames) - 1)) * (len(pts) - 1)).round().astype(int), 0, len(pts) - 1)]
            a, b = q[:, :2], q[:, 2:4]                      # a line from a to b at every moment (a point when they are the same)
            ab = b - a
            u = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-6), 0, 1)
            if np.hypot(*(p - a - ab * u[:, None]).T).min() < radius:
                return True
        return False

    def _make_room(self, path, own, side, ahead):
        """People near the lens step aside for each other, sideways, up to 0.9 m; who would need more is left out."""
        near = [n for n in path if n in own]
        still = [n for n in path if not self.walks[n]]
        wide = lambda n: .35 if self.walk.get(self.body[n], {}).get("hold") == "umbrella" else 0.0
        shift = {n: 0.0 for n in near}
        while True:
            for _ in range(160):
                moved = 0.0
                for a_, a in enumerate(near):
                    pa = path[a][0][::5] + side[a] * shift[a]
                    for b in near[a_ + 1:] + still:
                        if abs(path[a][0][len(path[a][0]) // 2] - path[b][0][len(path[b][0]) // 2]).max() > 12:
                            continue
                        pb = path[b][0][::5] + side[b] * shift.get(b, 0.0)
                        d = pa - pb
                        r = np.hypot(*d.T)
                        k = int(r.argmin())
                        need = .66 + wide(a) + wide(b)
                        if r[k] >= need:
                            continue
                        push = (need - r[k]) * .3
                        sa = 1.0 if (d[k] @ side[a]) >= 0 else -1.0
                        shift[a] += push * sa * (.5 if b in shift else 1.0)
                        if b in shift:
                            shift[b] += push * .5 * (1.0 if (-d[k] @ side[b]) >= 0 else -1.0)
                        moved = max(moved, push)
                if moved < .004:
                    break
            worst = max(near, key=lambda n: abs(shift[n]), default=None)
            if worst is None or abs(shift[worst]) <= .9:
                return shift
            near.remove(worst)
            shift[worst] = None
            shift = {n: (None if s is None else 0.0) for n, s in shift.items()}
            del path[worst]
            own.discard(worst)
            shift.pop(worst)

    def _write(self, path, own, shift, side, twin, tau, frames, rng):
        for q in self.own:                                  # last shot's own bodies go
            for o in list(q.objects):
                me = o.data
                keys = me.shape_keys
                act = keys.animation_data.action if keys and keys.animation_data else None
                bpy.data.objects.remove(o)
                bpy.data.meshes.remove(me)
                if act:
                    bpy.data.actions.remove(act)
            bpy.data.collections.remove(q)
        self.own = []
        far = {self.body[n] for n in path if self.walks[n] and n not in own}
        for k in far:
            ph, fr = twin[k]
            self._step(self.parts[k], ph + fr * tau, frames)
        for n, e in enumerate(self.slots):
            e.hide_render = n not in path
            if n not in path:
                continue
            p, phase = path[n]
            act = _action(e)
            if self.walks[n]:
                if n in own:
                    p = p + side[n] * shift.get(n, 0.0)
                    c = bpy.data.collections.new(f"own body {n}")
                    for o in self.parts[self.body[n]]:
                        q = o.copy()
                        q.data = o.data.copy()
                        keys = q.data.shape_keys
                        if keys and keys.animation_data:
                            keys.animation_data_clear()
                        c.objects.link(q)
                    self._step(c.objects, phase, frames)
                    e.instance_collection = c
                    self.own.append(c)
                else:
                    e.instance_collection = self.shared[self.body[n]]
                for k in (0, 1):
                    _curves(act, e, "location", np.stack([frames, p[:, k]], -1), k)
                _curves(act, e, "location", [[frames[0], self.at[n, 2]]], 2)
            else:                                           # nobody stands like a statue
                a, w = rng.uniform(0, 6.28, 3), rng.uniform(.9, 1.9, 3)
                f = np.append(frames[::4], frames[-1] + 1)
                u = f / 30.0
                for k, v in enumerate((.007 * np.sin(w[0] * u + a[0]), .006 * np.sin(w[1] * u + a[1]),
                                       self.at[n, 3] + .05 * np.sin(w[2] * .6 * u + a[2]))):
                    _curves(act, e, "rotation_euler", np.stack([f, v], -1), k)


def around(D, i, lo, hi, room=1.05, view=.62, lens=1.7):
    """For stage(): the lens along shot i, and what must stay free (each character's own path, the line from the lens to the
    shot's subject, the space right in front of the lens)."""
    S, sh, spot = D.S, D.shots[i], D.places[D.shots[i].place]
    cam = D.cams[i]
    fs = np.unique(np.linspace(lo, hi, 9).round().astype(int))
    cams, eye, who = [], [], {id(b): [] for b in spot.actors}
    old = D._force
    D._force = i
    for f in fs:
        S.frame_set(int(f))
        M = cam.matrix_world
        half = math.atan(18 / cam.data.lens * S.render.resolution_x / S.render.resolution_y)
        cams.append((np.array(M.translation), np.array(-M.col[2].xyz), half))
        g = getattr(sh.subject, "g", None)
        p = np.array(M.translation)[:2]
        t = np.array(g.matrix_world.translation)[:2] if g is not None else p
        eye.append((*p, *t))
        for b in spot.actors:
            v = b.g.matrix_world.translation
            who[id(b)].append((v.x, v.y, v.x, v.y))
    D._force = old
    clear = [(np.array(w), room) for w in who.values()]
    clear += [(np.array(eye), view), (np.array([(a, b, a, b) for a, b, _, _ in eye]), lens)]
    return cams, clear
