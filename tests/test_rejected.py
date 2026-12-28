"""Rejected Reels are kept with the reason and only a person can publish them (Harish, 2026-12-28)."""
import contextlib
import datetime as dt
import io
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
import claude_limit  # noqa: E402
import main  # noqa: E402
import reels3d  # noqa: E402
import reels_blender  # noqa: E402
import rejected  # noqa: E402
import styles  # noqa: E402

DAY = dt.datetime.now(dt.timezone.utc)
FOLDER = DAY.strftime("%Y-%m-%d_%H%M%S")
META = {"topic": "Trend Reel", "hook": "DANCE SHOW", "caption": "Look at him go", "on_screen": ["Then"], "timeline": {"seconds": 10}}
WRAPPED = "def say(words):\n    ov.text(words)\nsay('DANCE SHOW')\n"
LITERAL = "ov.text('DANCE SHOW')\n"


def git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.dir / "repo/posts").mkdir(parents=True)
        self.repo = self.dir / "repo"
        self.enterContext(mock.patch.dict(os.environ, {
            "RUNNER_TEMP": str(self.dir / "temp"), "GITHUB_REF_NAME": "main", "GEMINI_API_KEY": "", "REEL_MODEL": "", "GITHUB_RUN_ID": "777",
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}))
        self.enterContext(mock.patch.object(rejected, "ROOT", self.repo))
        self.enterContext(mock.patch.object(main, "LATEST", self.repo / "posts/latest.json"))
        self.enterContext(mock.patch.object(main, "HISTORY", self.repo / "history.json"))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def entry(self, **more):
        return {"id": FOLDER, "at": DAY.isoformat(), "by": "text", "problems": ["x"], "scene": "scene.py", "video": None,
                "post": {"folder": FOLDER, "topic": "Trend Reel", "format": "reel", "caption": "c", "hook": "DANCE SHOW"},
                "history": {"topic": "Trend Reel", "hook": "DANCE SHOW", "format": "reel"}, **more}

    def listed(self, *items):
        rejected._write(self.repo / rejected.LIST, list(items))


class Keeping(Case):
    def make(self, *scenes):
        """The real make_reel, build and direct with a fake Claude that writes one scene per try."""
        tries = []

        def claude(cmd, env, seconds, model):
            d = next((self.repo / "posts").glob("20*"))
            (d / "meta.json").write_text(json.dumps(META))
            (d / "scene.py").write_text(scenes[len(tries)])
            tries.append(1)
            return types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
        style = styles.load()["inked-cutout"]
        patches = [mock.patch.object(reels_blender, "brief", lambda *a: "brief"), mock.patch.object(reels_blender, "ensure_blender", lambda: None),
                   mock.patch.object(reels_blender, "timeline", lambda *a: None), mock.patch.object(reels_blender, "keep_art", lambda: None),
                   mock.patch.object(reels_blender, "ROOT", self.repo),
                   mock.patch.object(reels_blender, "render", lambda *a: {"cover_ms": 600, "engine": "blender"}),
                   mock.patch.object(reels3d, "run_claude", claude), mock.patch.object(reels3d, "log_usage", lambda *a: None),
                   mock.patch.object(reels3d, "claude_available", lambda: True), mock.patch.object(reels3d, "pick_model", lambda: "sonnet"),
                   mock.patch.object(claude_limit, "blocked_until", lambda *a: None), mock.patch.object(main, "POSTS", self.repo / "posts"),
                   mock.patch.object(styles, "pick", lambda *a: (style, "test")), mock.patch.object(main.genres, "pick", lambda *a: (None, "")),
                   mock.patch.dict(os.environ, {"FORMAT": "reel"})]
        chosen = {**{d: None for d in main.learning.DIMENSIONS}, "trend": None, "promo_angle": None, "angle": "educational"}
        with contextlib.ExitStack() as st:
            for p in patches:
                st.enter_context(p)
            return main.make_reel([], chosen, {}, "evening", "19:00", "2026-12-28")

    def bundle(self):
        return [json.loads(p.read_text()) for p in (self.dir / "temp").glob("rxt-rejected/*/entry.json")]

    def test_a_reel_no_try_could_fix_is_kept_with_its_scene_and_the_reason(self):
        self.assertIs(self.make(WRAPPED, WRAPPED), False)
        self.assertEqual(list((self.repo / "posts").glob("20*")), [])  # the slot goes on as before
        [e] = self.bundle()
        self.assertEqual((e["by"], e["scene"], e["video"]), ("text", "scene.py", None))
        self.assertIn("text must be a plain string", e["problems"][0])
        self.assertEqual(e["post"]["reel_visual_style"], "inked-cutout")
        self.assertIn("Look at him go", e["post"]["caption"])
        self.assertTrue((self.dir / "temp/rxt-rejected" / e["id"] / "folder/scene.py").exists())

    def test_a_reel_the_second_try_fixed_is_not_on_the_list(self):
        self.assertTrue(self.make(WRAPPED, LITERAL))
        self.assertEqual(self.bundle(), [])

    def test_a_reel_that_never_went_out_is_kept_with_its_video(self):
        post = {**self.entry()["post"], "run_id": "123", "slot": "evening", "blocked": {"refused": True, "error": "no"}}
        self.assertTrue(rejected.keep_draft(post))
        [e] = self.bundle()
        self.assertEqual((e["by"], e["video"]["run_id"]), ("instagram", "123"))
        self.assertNotIn("slot", e["post"])
        self.assertFalse(rejected.keep_draft({**post, "queued": "own"}))
        self.assertFalse(rejected.keep_draft({**post, "format": "carousel"}))
        self.assertFalse(rejected.keep_draft({**post, "folder": "2020-01-01_000000"}))


class Saving(Case):
    def setUp(self):
        super().setUp()
        git(self.dir, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "a.txt").write_text("a")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "a")
        git(self.repo, "remote", "add", "origin", str(self.dir / "origin.git"))
        git(self.repo, "push", "-q", "origin", "main")

    def put(self, entry):
        spot = self.dir / "temp/rxt-rejected" / FOLDER
        rejected._write(spot / "entry.json", entry)
        (spot / "folder").mkdir(exist_ok=True)
        (spot / "folder/scene.py").write_text("x")
        (spot / "folder/reel.mp4").write_text("big")

    def main_has(self, path):
        return git(self.dir / "origin.git", "show", f"main:{path}")

    def test_it_lands_on_main_and_leaves_the_waiting_post_alone(self):
        (self.repo / "posts/latest.json").write_text("not committed yet")
        self.put(self.entry())
        self.assertEqual([e["id"] for e in rejected.save()], [FOLDER])
        self.assertEqual(json.loads(self.main_has(rejected.LIST))[0]["id"], FOLDER)
        files = git(self.dir / "origin.git", "ls-tree", "-r", "--name-only", "main")
        self.assertIn(f"posts/{FOLDER}/scene.py", files)
        self.assertNotIn("reel.mp4", files)
        self.assertNotIn("latest.json", files)
        # and the calendar's own commit still goes on top
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "carousel")
        git(self.repo, "pull", "-q", "--rebase", "origin", "main")
        git(self.repo, "push", "-q", "origin", "main")
        self.assertIn("latest.json", git(self.dir / "origin.git", "ls-tree", "-r", "--name-only", "main"))

    def test_the_video_is_added_unless_the_reel_was_removed_meanwhile(self):
        update = {"id": FOLDER, "update": True, "failed": None, "video": {"run_id": "9", "at": DAY.isoformat()}}
        self.put(dict(update))
        self.assertEqual(rejected.save(), [])
        self.put(self.entry())
        rejected.save()
        self.put(dict(update))
        rejected.save()
        [e] = json.loads(self.main_has(rejected.LIST))
        self.assertEqual((e["video"]["run_id"], e["by"], e["post"]["topic"]), ("9", "text", "Trend Reel"))
        self.assertNotIn("update", e)


class Publishing(Case):
    def ready(self):
        return self.entry(video={"run_id": "9", "at": DAY.isoformat()})

    def test_it_becomes_the_latest_post_as_an_extra(self):
        self.listed(self.ready())
        rejected.use(FOLDER)
        post = json.loads(main.LATEST.read_text())
        self.assertEqual((post["folder"], post["run_id"], post["posted"], post["slot"]), (FOLDER, "9", False, "extra"))
        self.assertEqual(rejected.load(), [])
        self.assertEqual(len(json.loads(main.HISTORY.read_text())), 1)

    def test_never_over_a_waiting_post_or_without_a_video(self):
        self.listed(self.ready())
        main.LATEST.write_text(json.dumps({"topic": "waiting", "posted": False}))
        with self.assertRaises(SystemExit):
            rejected.use(FOLDER)
        main.LATEST.write_text(json.dumps({"topic": "old", "posted": True}))
        self.listed(self.entry())
        with self.assertRaises(SystemExit):
            rejected.use(FOLDER)

    def test_a_refused_draft_swaps_places_with_it(self):
        old = (DAY - dt.timedelta(days=1)).strftime("%Y-%m-%d_%H%M%S")
        self.listed(self.ready())
        main.LATEST.write_text(json.dumps({"topic": "refused", "folder": old, "format": "reel", "run_id": "5", "posted": False, "blocked": {"refused": True}}))
        rejected.use(FOLDER)
        self.assertEqual([x["id"] for x in rejected.load()], [old])

    def test_render_adds_the_video_or_says_why_not(self):
        self.listed(self.entry())
        out = self.repo / "posts" / FOLDER
        out.mkdir()
        (out / "style.json").write_text('{"style": "inked-cutout"}')
        with mock.patch.object(reels_blender, "render", lambda f: {"cover_ms": 600}):
            rejected.render(FOLDER)
        e = json.loads((self.dir / "temp/rxt-rejected" / FOLDER / "entry.json").read_text())
        self.assertEqual((e["video"]["run_id"], e["post"]["cover_ms"]), ("777", 600))
        with mock.patch.object(reels_blender, "render", side_effect=RuntimeError("frame 3 broke")), self.assertRaises(SystemExit):
            rejected.render(FOLDER)
        e = json.loads((self.dir / "temp/rxt-rejected" / FOLDER / "entry.json").read_text())
        self.assertEqual(e["failed"], "frame 3 broke")

    def test_old_ones_drop_off(self):
        self.listed(self.entry(at=(DAY - dt.timedelta(days=40)).isoformat()))
        self.assertEqual(rejected.load(), [])


if __name__ == "__main__":
    unittest.main()
