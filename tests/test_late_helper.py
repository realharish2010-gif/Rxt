"""A render helper that is late still counts when it delivers first (2026-12-29: episode 3 was lost that way)."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rejected  # noqa: E402
import reels3d  # noqa: E402
import render_farm  # noqa: E402


class LateHelper(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "o/r"}))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def watch(self, *statuses, keep_late=True, minutes=20):
        """Runs the watcher over one status per look, with the clock at `minutes` from the start."""
        took, calls, looks = [], [], list(statuses)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for f in (5, 6):
                z.writestr(f"{f:05d}.jpg", b"x")

        def gh(method, path, **kw):
            calls.append((method, path))
            got = {"artifacts": [{"id": 1}]}
            return mock.Mock(json=lambda: got, content=buf.getvalue())
        farm = render_farm.Farm("scene.py", {1: (5, 7)}, 1, 1, self.tmp, lambda *a: took.append(a), started_minutes=12,
                                engine="blender", keep_late=keep_late)
        farm.t0 = render_farm.time.time() - minutes * 60
        farm._runs = lambda: {1: {"id": 9, "html_url": "", **looks.pop(0)}}
        farm.stop = mock.Mock(is_set=lambda: not looks, wait=lambda s: None)
        with mock.patch.object(render_farm, "_gh", gh):
            farm._watch_loop()
        return farm, took, calls

    QUEUED, RUNNING = {"status": "queued"}, {"status": "in_progress"}
    DONE, FAILED = {"status": "completed", "conclusion": "success"}, {"status": "completed", "conclusion": "failure"}

    def test_a_late_helper_that_delivers_first_is_used(self):
        farm, took, calls = self.watch(self.QUEUED, self.RUNNING, self.DONE)
        self.assertEqual(took, [(1, 5, 7)])                         # this machine started on it, once
        self.assertTrue(farm.delivered(5, 7))
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["00005.jpg", "00006.jpg"])
        self.assertFalse([c for c in calls if "cancel" in c[1]])

    def test_a_late_helper_that_fails_changes_nothing(self):
        farm, took, _ = self.watch(self.QUEUED, self.FAILED)
        self.assertEqual((took, farm.state[1]), ([(1, 5, 7)], "local"))

    def test_web_3d_reels_still_cancel_it(self):
        farm, took, calls = self.watch(self.QUEUED, self.DONE, keep_late=False)
        self.assertEqual((took, farm.state[1]), ([(1, 5, 7)], "local"))
        self.assertTrue([c for c in calls if "cancel" in c[1]])

    def test_a_reel_whose_video_failed_is_kept(self):
        kept = []

        def broken(out, late):
            raise RuntimeError("frame 140 never arrived")
        meta = {"topic": "T", "hook": "H", "caption": "c"}
        with mock.patch.object(reels3d, "claude_available", lambda: True), mock.patch.object(reels3d, "pick_model", lambda: "m"), \
                mock.patch.object(rejected, "hold", lambda *a: kept.append(a[2])), mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            made = reels3d.build([], {}, None, self.tmp / "out", director=lambda *a, **k: meta, scene_name="scene.py", renderer=broken)
        self.assertIsNone(made)
        self.assertEqual(set(kept), {"render"})


if __name__ == "__main__":
    unittest.main()
