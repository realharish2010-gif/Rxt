"""Reel safety fixes (2026-12-15): publish only the approved draft; no git credentials for scene code."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import main  # noqa: E402
import reel_guard  # noqa: E402
import render_farm  # noqa: E402


class PublishFolderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.latest = pathlib.Path(self.tmp.name) / "latest.json"
        self.latest.write_text(json.dumps({"posted": False, "folder": "2026-12-15_090000", "caption": "x"}))
        self.out = pathlib.Path(self.tmp.name) / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def test_replaced_draft_is_not_posted(self):
        env = {"PUBLISH_FOLDER": "2026-12-15_080000", "GITHUB_OUTPUT": str(self.out)}
        with mock.patch.object(main, "LATEST", self.latest), mock.patch.dict(os.environ, env), \
                mock.patch.object(main, "send_to_instagram") as send, mock.patch.object(main, "marked_by_hand") as hand:
            main.publish()
        send.assert_not_called()
        hand.assert_not_called()
        self.assertIn("draft_changed=1", self.out.read_text())

    def test_same_draft_goes_on(self):
        env = {"PUBLISH_FOLDER": "2026-12-15_090000"}
        with mock.patch.object(main, "LATEST", self.latest), mock.patch.dict(os.environ, env), \
                mock.patch.object(main, "marked_by_hand", return_value=True) as hand:
            main.publish()  # stops at the next check, which proves the folder check let it through
        hand.assert_called_once()


class RenderTokenTest(unittest.TestCase):
    def setUp(self):
        render_farm._TOKEN = None

    def tearDown(self):
        render_farm._TOKEN = None

    def test_token_file_is_read_once_and_deleted(self):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "t"
            f.write_text("secret\n")
            with mock.patch.dict(os.environ, {"RXT_GH_TOKEN_FILE": str(f), "GITHUB_ACTIONS": "true",
                                              "GITHUB_REPOSITORY": "o/r"}):
                os.environ.pop("GH_TOKEN", None)
                self.assertTrue(render_farm.available())
                self.assertNotIn("RXT_GH_TOKEN_FILE", os.environ)
                self.assertNotIn("GH_TOKEN", os.environ)
            self.assertFalse(f.exists())
            self.assertEqual(render_farm._TOKEN, "secret")

    def test_scene_commit_uses_the_api_not_git_push(self):
        render_farm._TOKEN = "secret"
        calls = []

        class R:
            def __init__(self, sha):
                self.sha = sha

            def json(self):
                return {"sha": self.sha}

        def gh(method, path, **kw):
            calls.append((method, path, kw.get("json")))
            return R(f"sha{len(calls)}")
        folder = render_farm.ROOT / "posts" / "_test_scene"
        folder.mkdir(parents=True, exist_ok=True)
        try:
            (folder / "scene.py").write_text("print(1)")
            (folder / "reel.mp4").write_bytes(b"0")  # videos stay out
            with mock.patch.object(render_farm, "_gh", gh), mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "o/r"}), \
                    mock.patch.object(subprocess, "run", wraps=subprocess.run) as run:
                render_farm.push_scene(folder, "t1")
            self.assertFalse(any("push" in c.args[0] for c in run.call_args_list))
        finally:
            for p in folder.iterdir():
                p.unlink()
            folder.rmdir()
        self.assertEqual([c[1].rsplit("/", 1)[-1] for c in calls], ["blobs", "trees", "commits", "refs"])
        self.assertEqual([e["path"] for e in calls[1][2]["tree"]], ["posts/_test_scene/scene.py"])
        self.assertEqual(calls[3][2]["ref"], "refs/render/t1")


class ReapTest(unittest.TestCase):
    def test_leftover_process_is_stopped(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(reel_guard, "SNAPSHOT", pathlib.Path(d) / "s"), \
                mock.patch.object(reel_guard, "TOKEN_FILE", pathlib.Path(d) / "t"), mock.patch.dict(os.environ, {"GH_TOKEN": "x"}):
            os.environ.pop("GITHUB_ENV", None)
            reel_guard.hand_over()
            self.assertEqual((pathlib.Path(d) / "t").stat().st_mode & 0o777, 0o600)
            p = subprocess.Popen(["sleep", "60"], start_new_session=True)
            reel_guard.reap()
            for _ in range(50):
                if p.poll() is not None:
                    break
                time.sleep(0.05)
            self.assertIsNotNone(p.poll())
            self.assertFalse((pathlib.Path(d) / "t").exists())


if __name__ == "__main__":
    unittest.main()
