"""The Photorealism style and its ready-made places (Harish, 2026-12-25). No Blender and no network needed."""
import importlib.util
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ready_places
import reels3d
import reels_blender
import styles

STYLE = "photorealism"
DIR = ROOT / "reel_styles" / STYLE


class TheStyle(unittest.TestCase):
    def test_it_can_be_picked(self):
        # whether it is the default or in Rotate is Harish's switch on the dashboard (on since 2026-12-27), so not tested
        s = styles.load()[STYLE]
        self.assertEqual((s["engine"], s["look_of"]), ("blender", None))

    def test_the_buddy_is_satin_gold(self):
        """Harish: "buddy, too shiny". The coin's metal scatters what it reflects, it is no mirror."""
        code = (DIR / "scripts" / "buddy.py").read_text()
        rough = re.findall(r"_handled_metal\(nt, b, SILVER if .*? else GOLD, (\.\d+), (\.\d+),", code)
        self.assertEqual(len(rough), 2)                       # the face and the edge
        for low, high in rough:
            self.assertTrue(.25 <= float(low) < float(high), rough)

    def test_it_has_the_film_helpers_settings(self):
        text = (ROOT / "reel_helpers" / "cinematography" / "scripts" / "film.py").read_text()
        self.assertEqual(text.count('"photorealism":'), 3)   # flash, hook, personality

    def test_the_example_is_a_valid_reel(self):
        ex = DIR / "example"
        self.assertEqual(reels_blender.text_check(ex), [])
        scene = (ex / "scene.py").read_text()
        self.assertIn(f"FRAMES = {reels_blender.frame_count(ex)} ", scene)
        self.assertEqual(ready_places.named(ex / "scene.py", ready_places.catalog(STYLE)), ["times_square", "mountains"])

    def test_previews_share_one_start(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "style.json").write_text(json.dumps({"style": STYLE}))
            calls = []

            def run(folder, args, **kw):
                calls.append(args)
                from PIL import Image
                for f in str(args[1]).split(","):
                    Image.new("RGB", (54, 96)).save(pathlib.Path(args[3]) / f"f_{int(f):04d}.png")
            with mock.patch.object(reels_blender, "run_scene", run):
                reels_blender.stills(d, [3, 40, 90])
            self.assertEqual([c[:2] for c in calls], [["--frames", "3,40,90"]])


class ThePlaces(unittest.TestCase):
    def test_every_place_is_complete(self):
        places = ready_places.catalog(STYLE)
        self.assertEqual(sorted(k for k, p in places.items() if "photo" not in p), ["mountains", "times_square"])
        table = (DIR / "SKILL.md").read_text() + (DIR / "places" / "MENU.md").read_text()          # built by hand; made from photos
        for pid, p in places.items():
            d = p["data"]
            self.assertRegex(d["sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(d["commit"], r"^[0-9a-f]{40}$")
            self.assertTrue(d["file"].startswith(pid) and d["bytes"] > 1e6)
            for name, s in p["spots"].items():
                self.assertIn(f"`{pid}/{name}`", table)
                self.assertTrue("view" in s or "edge" in s, name)
                lo, hi = s.get("view") or s["edge"]
                self.assertTrue(lo < s["az"] < hi, name)
                (x0, y0, z0), (x1, y1, z1) = s["cam"]
                self.assertTrue(x0 < x1 and y0 < y1 and z0 < z1, name)
                if "light" in s:
                    self.assertIn(s["light"], p["lights"])

    def test_no_place_data_in_git(self):
        big = [f for f in DIR.rglob("*") if f.is_file() and (f.suffix in (".blend", ".bin", ".exr", ".npy") or f.stat().st_size > 12e6)]
        self.assertEqual(big, [])

    def test_only_named_places_are_fetched(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "scene.py"
            places = {"times_square": {}, "mountains": {}}
            f.write_text('D.place("a", "times_square/crossing")\nx = "the mountains are far"\n')
            self.assertEqual(ready_places.named(f, places), ["times_square"])
            f.write_text('for n in ("trail", "firs"):\n    D.place(n, "mountains/" + n)\n')
            self.assertEqual(ready_places.named(f, places), [])      # put together at run time: not visible, so ...
            self.assertIn('"times_square/crossing"', (DIR / "SKILL.md").read_text())   # ... the guide shows it written out

    def test_other_styles_need_nothing(self):
        self.assertEqual(ready_places.for_scene("cinematic-real", DIR / "example" / "scene.py"), [])
        self.assertEqual((ready_places.usable("coin-city"), ready_places.credits("coin-city", DIR / "example" / "scene.py")), ("", ""))

    def test_the_source_is_named(self):
        self.assertIn("swisstopo", ready_places.credits(STYLE, DIR / "example" / "scene.py"))


@unittest.skipUnless(shutil.which("openssl") and shutil.which("git"), "openssl and git are needed")
class TheScripts(unittest.TestCase):
    """Two rules of the scripts that run inside Blender, tried with Blender left out."""

    def load(self, name):
        out = {m: mock.MagicMock() for m in ("bpy", "mathutils", "cv2", "develop", "kit", "buddy", "backdrop", "photoview")}
        out["film"] = types.SimpleNamespace(Place=object, Director=object, _fcurves=lambda action: ())
        if name != "places":
            out["places"] = types.SimpleNamespace(World=object)
        spec = importlib.util.spec_from_file_location(f"photorealism_{name}", DIR / "scripts" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules, out):
            spec.loader.exec_module(module)
        return module

    def test_the_buddy_looks_where_it_walks(self):
        places = self.load("places")

        def turns(turn, right, away, az=40):
            spot = places.Spot.__new__(places.Spot)
            spot.spot = {"az": az}
            g = types.SimpleNamespace(animation_data=None, rotation_euler=types.SimpleNamespace(z=spot.facing(turn)))
            places.kit.key.reset_mock()
            spot._heads(types.SimpleNamespace(g=g), 100, 160, types.SimpleNamespace(x=right, y=away))
            return [round(math.degrees(call.args[3][2]) + az) for call in places.kit.key.call_args_list]
        self.assertEqual(turns(0, -1.3, 0), [0, -35, -35, 0])         # to the left: it turns there, and to the lens again
        self.assertEqual(turns(40, -1.3, 0), [40, -40, -40, 40])      # placed the wrong way round
        self.assertEqual(turns(40, 1.3, .2), [])                      # it looks there already
        self.assertEqual(turns(0, .2, 1.5), [])                       # straight away from the lens

    def test_a_low_sun_draws_a_paler_shadow(self):
        photoplace = self.load("photoplace")

        def depth(**photo):
            w = photoplace.World.__new__(photoplace.World)
            w.photo = photo
            return w._depth()
        low = depth(lit=[.071, .065, .055], ground=[.132, .14, .124], sun={"el": 6.2, "strength": 11.0, "colour": [1, .59, .22]})
        high = depth(lit=[.249, .179, .112], ground=[.096, .085, .056], sun={"el": 32.7, "strength": 13.3, "colour": [1, .76, .66]})
        self.assertAlmostEqual(low, photoplace.PALE, delta=.02)
        self.assertEqual(high, photoplace.DEEP)
        self.assertEqual(depth(lit=[.1, .1, .1], ground=[.2, .2, .2], sun=None), photoplace.SOFT)


class LockAndFetch(unittest.TestCase):
    """Locks a place, puts its parts into a commit of a stand-in for GitHub and fetches it from there."""

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(self.repo), *a], check=True, capture_output=True, text=True).stdout.strip()

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        data = self.tmp / "data"
        (data / "day").mkdir(parents=True)
        (data / "place.blend").write_bytes(os.urandom(200_000))
        (data / "day" / "keys.json").write_text("{}")
        self.repo = self.tmp / "github" / "me" / "reels.git"
        self.repo.mkdir(parents=True)
        self.data, self.info = data, {"title": "Test", "spots": {}}
        env = {"MUSIC_KEY": "a test key", "RXT_PLACES": str(self.tmp / "home"), "GITHUB_REPOSITORY": "me/reels", "GIT_CONFIG_COUNT": "1",
               "GIT_CONFIG_KEY_0": f"url.file://{self.tmp}/github/.insteadOf", "GIT_CONFIG_VALUE_0": "https://github.com/"}
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(ready_places, "PART", 60_000), mock.patch.object(ready_places.time, "sleep"),
                  mock.patch.object(ready_places, "catalog", lambda style: {"cave": self.info})):
            p.start()
            self.addCleanup(p.stop)
        self.git("init", "-q")
        self.git("config", "uploadpack.allowAnySHA1InWant", "true")
        self.info["data"] = ready_places.pack("any", "cave", data, "cave-1.bin", self.repo)
        self.git("add", "-A")
        self.git("commit", "-qm", "cave-1")
        self.info["data"]["commit"] = self.git("rev-parse", "HEAD")

    def test_round_trip(self):
        self.assertEqual(sorted(f.name for f in self.repo.glob("cave*")), [f"cave-1.bin.0{i}" for i in range(4)])
        self.assertNotIn((self.data / "place.blend").read_bytes()[:64], b"".join(f.read_bytes() for f in sorted(self.repo.glob("cave*"))))
        self.assertFalse(ready_places.here("cave", self.info))
        folder = ready_places.fetch("any", "cave")
        for f in ("place.blend", "day/keys.json"):
            self.assertEqual((folder / f).read_bytes(), (self.data / f).read_bytes())
        self.assertEqual([p.name for p in folder.parent.iterdir() if p.name.startswith(".")], [])     # nothing left lying around
        with mock.patch.object(ready_places, "_download", side_effect=AssertionError):
            ready_places.fetch("any", "cave")                      # it stays on the machine
        self.info["data"] = {**self.info["data"], "sha256": "0" * 64}
        self.assertFalse(ready_places.here("cave", self.info))     # a newer version is fetched again
        with self.assertRaisesRegex(RuntimeError, "not the file"):
            ready_places.fetch("any", "cave")
        self.assertTrue((folder / "place.blend").exists())         # and a broken download leaves the old one alone

    def test_the_wrong_key_says_so(self):
        with mock.patch.dict(os.environ, {"MUSIC_KEY": "another key"}):
            with self.assertRaisesRegex(RuntimeError, "MUSIC_KEY"):
                ready_places.fetch("any", "cave")
        with mock.patch.dict(os.environ):
            del os.environ["MUSIC_KEY"]
            self.assertIn("MUSIC_KEY", ready_places.usable("any"))
        self.assertEqual(ready_places.usable("any"), "")

    def test_a_missing_part_or_commit_says_so(self):
        self.git("rm", "-q", "cave-1.bin.01")
        self.git("commit", "-qm", "broken")
        self.info["data"]["commit"] = self.git("rev-parse", "HEAD")
        self.assertIn("not complete", ready_places.usable("any"))
        self.info["data"]["commit"] = "1" * 40
        self.assertIn("could not download cave-1.bin", ready_places.usable("any"))


    def test_publish_keeps_older_versions(self):
        """What a person does to add a place: one command locks it, puts it on the data branch and names it in place.json."""
        here = self.tmp / "repo"
        (here / "reel_styles" / "any" / "places" / "cave").mkdir(parents=True)
        place = here / "reel_styles" / "any" / "places" / "cave" / "place.json"
        place.write_text('{\n "title": "Test",\n "data": {},\n "spots": {}\n}\n')
        for a in (["init", "-q"], ["config", "user.name", "Someone"], ["config", "user.email", "s@example.com"],
                  ["remote", "add", "origin", "https://github.com/me/reels.git"]):
            subprocess.run(["git", "-C", str(here), *a], check=True, capture_output=True)
        with mock.patch.object(ready_places, "ROOT", here), mock.patch.object(ready_places, "STYLES", here / "reel_styles"):
            one = ready_places.publish("any", "cave", self.data, "cave-1.bin")
            (self.data / "place.blend").write_bytes(b"the second version")
            two = ready_places.publish("any", "cave", self.data, "cave-2.bin")
        self.assertEqual(json.loads(place.read_text()), {"title": "Test", "data": two, "spots": {}})
        self.assertEqual(self.git("log", "--format=%H", "places-data").split(), [two["commit"], one["commit"]])
        self.assertEqual(self.git("ls-tree", "--name-only", "places-data").split(), ["cave-2.bin.00"])      # one place a commit
        for data, size in ((two, 18), (one, 200_000)):
            self.info["data"] = data
            self.assertEqual((ready_places.fetch("any", "cave") / "place.blend").stat().st_size, size)

    def test_two_places_can_be_stored_at_the_same_moment(self):
        here, real, other = self.tmp / "repo", ready_places._git, []
        (here / "reel_styles" / "any" / "places" / "cave").mkdir(parents=True)
        (here / "reel_styles" / "any" / "places" / "cave" / "place.json").write_text('{\n "data": {}\n}\n')
        for a in (["init", "-q"], ["config", "user.name", "Someone"], ["config", "user.email", "s@example.com"],
                  ["remote", "add", "origin", "https://github.com/me/reels.git"]):
            subprocess.run(["git", "-C", str(here), *a], check=True, capture_output=True)

        def git(folder, *a, **kw):
            if "push" in a and not other:                                 # another machine is a moment faster
                other.append(self.git("commit-tree", "HEAD^{tree}", "-m", "another place"))
                self.git("update-ref", "refs/heads/places-data", other[0])
            return real(folder, *a, **kw)
        with mock.patch.object(ready_places, "ROOT", here), mock.patch.object(ready_places, "STYLES", here / "reel_styles"), mock.patch.object(ready_places, "_git", git):
            mine = ready_places.publish("any", "cave", self.data, "cave-2.bin")
        self.assertEqual(self.git("log", "--format=%H", "places-data").split(), [mine["commit"], other[0]])


class TheMachines(unittest.TestCase):
    def test_the_key_never_meets_scene_code(self):
        text = (ROOT / ".github" / "workflows" / "render-part.yml").read_text()
        steps = text.split("\n      - ")[1:]
        keyed = [s for s in steps if "MUSIC_KEY" in s]
        self.assertEqual(len(keyed), 1)
        self.assertIn("ready_places.py fetch", keyed[0])
        self.assertNotIn("frames", keyed[0].split("run:")[1].split("\n")[0])
        order = [i for i, s in enumerate(steps) if "ready_places.py fetch" in s or "reels_blender.py frames" in s]
        self.assertIn("ready_places.py fetch", steps[order[0]])
        self.assertIn("MUSIC_KEY", reels_blender.SECRET_ENV)     # and on the calendar run a scene never sees it either

    def test_packages_are_pinned(self):
        lines = (DIR / "scripts" / "requirements.txt").read_text().split()
        self.assertTrue(lines and all("==" in x for x in lines))

    def test_time_for_a_part_fits_the_machine(self):
        text = (ROOT / ".github" / "workflows" / "render-part.yml").read_text()
        limit = int(text.split("timeout-minutes:")[1].split()[0])
        meta = styles.load()[STYLE]["meta"]
        self.assertGreater(limit, int(meta["part_minutes"]))
        self.assertGreater(int(meta["render_minutes"]), int(meta["part_minutes"]))

    def test_machines_get_equal_shares_of_work(self):
        work = [1.0] * 300 + [2.0] * 14 + [0.5] * 286           # the city, two places mixing, the mountains
        parts = reels3d.split(600, 10, work=work)
        self.assertEqual((parts[0][0], parts[-1][1]), (0, 600))
        self.assertTrue(all(a[1] == b[0] for a, b in zip(parts, parts[1:])))
        loads = [sum(work[a:b]) for a, b in parts]
        self.assertLess(max(loads) - min(loads), 3)

    def test_work_is_read_from_the_film_check(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "film.json"
            self.assertIsNone(reels_blender.frame_work(d, 5))    # no film check
            f.write_text(json.dumps({"check": "PASS"}))
            self.assertIsNone(reels_blender.frame_work(d, 5))    # another style: frames are shared out by number
            f.write_text(json.dumps({"work": [[3, 1.0], [2, 0.5]]}))
            self.assertEqual(reels_blender.frame_work(d, 5), [1, 1, 1, 0.5, 0.5])
            self.assertIsNone(reels_blender.frame_work(d, 6))    # the Reel's length changed since


if __name__ == "__main__":
    unittest.main()
