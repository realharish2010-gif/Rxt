"""Offline tests for camera and effects learning (intel/camera.py) and the lock on art and render quality.
    python -m unittest tests.test_camera
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import reels3d  # noqa: E402
import reels_blender  # noqa: E402
from intel import camera, content, past, patterns, store  # noqa: E402


def film(first=2.0, move="dolly_in", opener="snap", n=8, into="cut", angle="eye", **fx):
    shots = [{"t0": 0, "t1": first, "size": "medium", "angle": angle, "move": move, "into": "cut", "open": opener}]
    shots += [{"t0": first + i * 2, "t1": first + i * 2 + 2, "size": "wide", "angle": angle, "move": move, "into": into} for i in range(n - 1)]
    return {"style": "coin-city", "duration": shots[-1]["t1"], "shots": shots, **({"fx": fx} if fx else {})}


def reel(i, hold, views=100, **k):
    return {"media_id": str(i), "kind": "reel", "source": "bot", "derived": {"hook_hold": hold, "watch_through": .3},
            "latest": {"reach": 100}, "compare_at": "1d", "lift": {"1d": {"log": 0.0}}, **k}


class CameraTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        for target, attr, value in ((store, "DIR", self.dir / "intel"), (content, "POSTS", self.dir / "posts"), (past, "reels", lambda: [])):
            p = mock.patch.object(target, attr, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(store, "ROOT", self.dir)
        p.start()
        self.addCleanup(p.stop)

    def add(self, i, f):
        d = self.dir / "posts" / f"2026-12-{i:02d}_120000"
        d.mkdir(parents=True)
        (d / "film.json").write_text(json.dumps(f))
        return d.name

    def test_choices_are_read_from_what_was_filmed(self):
        c = camera.features(film(first=1.2, move="arc_left+dolly_in", into="whip_left", angle="low", hits=1, hook=.5))
        self.assertEqual(c, {"cam_first_size": "opens on the body", "cam_first_cut": "first cut before 1.6 s", "cam_opener": "snap",
                             "cam_pace": "steady: a shot every 1.8 to 2.4 s", "cam_move": "sideways moves and arcs",
                             "cam_angle": "more than half from low, high or top", "cam_cuts": "three or more hard hits",
                             "cam_hits": "one or two", "cam_hook": "softer than the style's normal"})
        self.assertNotIn("cam_hits", camera.features(film()))  # older Reels have no effects on record
        self.assertEqual(camera.features({"shots": []}), {})
        for dim, o in c.items():
            self.assertIn(o, camera.DIMS[dim][2])

    def test_a_broken_record_costs_nothing(self):
        self.add(1, film())
        bad = self.dir / "posts" / self.add(2, {})
        (bad / "film.json").write_text("{")
        self.assertEqual(len(camera.collect({})["reels"]), 1)

    def test_learns_from_our_results_and_only_acts_when_sure(self):
        posts, folders = [], {}
        for i in range(1, 25):
            good = i % 2 == 0
            folders[str(i)] = {"folder": self.add(i, film(opener="drop" if good else "snap"))}
            posts.append(reel(i, .8 if good else .5))
        store.save(content.FILE, {"posts": folders})
        db = camera.learn_from(camera.collect({}), {"posts": posts})
        got = {(c["option"], c["call"]) for c in db["calls"]}
        self.assertEqual(got, {("drop", "lean in"), ("snap", "ease off")})
        few = camera.learn_from(camera.collect({}), {"posts": posts[:4]})
        self.assertEqual(few["calls"], [])  # four Reels prove nothing
        self.assertNotEqual(camera.test_for(db, 0)["option"], "snap")  # it did worse: not tried again
        store.save(camera.FILE, db)
        text = camera.block("coin-city", 1)
        self.assertIn("how the camera arrives = drop", text)
        self.assertIn("avoid: how the camera arrives = snap", text)

    def test_tests_take_turns_and_respect_the_style(self):
        db = {"tried": {"cam_opener": {o: 1 for o in ("rush", "drop", "rise", "reveal", "snap")}}}
        self.assertEqual(camera.test_for(db, 0)["option"], "orbit")
        self.assertEqual(len({camera.test_for(db, i)["lever"] for i in range(len(camera.TESTS))}), len(camera.TESTS))
        for i in range(20):  # this look's own guide forbids flashes and shake
            self.assertNotIn(camera.test_for(db, i, "inked-cutout-cartoon")["lever"], {"cam_hits", "cam_hook"})

    def test_only_proven_camera_patterns_from_others(self):
        p = lambda i, **k: {"id": i, "name": i, "how_to": "h", "category": "editing", "confidence": "medium", "stage": "accelerating", "lift": 2, "score": 7, **k}
        store.save(patterns.FILE, {"patterns": [p("yes"), p("story", category="storytelling"), p("unsure", confidence="low"),
                                                p("old", stage="declining"), p("weak", lift=1.0)]})
        self.assertEqual([x["id"] for x in camera.outside()], ["yes"])

    def test_every_kind_of_reel_gets_the_block(self):
        restyle = {"folder": "x", "meta": {"topic": "t", "hook": "h", "caption": "c"}}
        for chosen in ({"invent": True}, {"invent": True, "spare": True}, {"restyle": restyle, "style": {"id": "coin-noir"}},
                       {"sequel": {"views": 900, "typical": 200}}, {"content_type": "educational"}):
            text = reels3d.brief(chosen, [])
            self.assertEqual(text.count("CAMERA AND EFFECTS (yours to decide"), 1, chosen)
            self.assertIn("LOCKED", text)


class LockTest(unittest.TestCase):
    """Harish, 2026-12-23: camera and effects may change, visual quality and art may not."""

    def lock(self, **cycles):
        src = (ROOT / "reel_styles/cinematic-real/scripts/render.py").read_text()
        ns = {"OUT": (1080, 1920), "PREMIUM": False}
        exec(src[src.index("def lock(S):"):src.index("def run(main")], ns)
        S = types.SimpleNamespace(render=types.SimpleNamespace(resolution_x=405, resolution_y=720, resolution_percentage=50),
                                  cycles=types.SimpleNamespace(**{**dict(samples=7, adaptive_threshold=.05, use_denoising=True,
                                                                         denoising_prefilter="FAST", denoising_quality="BALANCED"), **cycles}))
        ns["lock"](S)
        return S

    def test_a_cheaper_render_is_put_back(self):
        S = self.lock()
        self.assertEqual((S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage), (810, 1440, 100))
        self.assertEqual((S.cycles.samples, S.cycles.adaptive_threshold, S.cycles.denoising_quality, S.cycles.denoising_prefilter), (11, .03, "HIGH", "ACCURATE"))
        self.assertEqual(self.lock(samples=20, adaptive_threshold=.02).cycles.samples, 20)  # better than the floor stays

    def test_every_style_has_the_same_lock(self):
        self.assertEqual(len({p.read_text() for p in ROOT.glob("reel_styles/*/scripts/render.py")}), 1)

    def test_only_the_finished_video_is_locked(self):
        seen = []
        with mock.patch.object(reels_blender, "ensure_blender", return_value="py"), mock.patch.object(reels_blender, "scene_env", return_value={}), \
                mock.patch.object(reels_blender, "_follow", return_value=""), \
                mock.patch.object(reels_blender.subprocess, "Popen", side_effect=lambda *a, **k: seen.append(k["env"])):
            reels_blender.run_scene("x", [])
            reels_blender.run_scene("x", [], final=True)
        self.assertEqual(seen, [{}, {"RXT_FINAL": "1"}])

    def test_shared_style_files_are_put_back(self):
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=t, check=True, capture_output=True)
            for d in ("reel_styles", "reel_helpers", "reel3d", "posts"):
                (t / d).mkdir()
                (t / d / "a.txt").write_text("art")
            git("init"), git("add", "-A"), git("commit", "-m", "x")
            for d in ("reel_styles", "posts"):
                (t / d / "a.txt").write_text("changed")
            with mock.patch.object(reels_blender, "ROOT", t):
                with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": ""}):
                    self.assertEqual(reels_blender.keep_art(), [])  # on a person's computer nothing is touched
                with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
                    self.assertEqual(reels_blender.keep_art(), ["reel_styles/a.txt"])
            self.assertEqual((t / "reel_styles/a.txt").read_text(), "art")
            self.assertEqual((t / "posts/a.txt").read_text(), "changed")


if __name__ == "__main__":
    unittest.main()
