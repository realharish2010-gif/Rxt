"""Fixes from the whole-repo scan (2026-12-22): each class names the bug it guards."""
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

import reels  # noqa: E402
import reels3d  # noqa: E402

REFUSED = 'Instagram upload error: {"debug_info":{"retriable":false,"type":"ProcessingFailedError"}}'


class RefusedReelTest(unittest.TestCase):
    """Bug 1: the smaller copy of a refused Reel must fit Instagram's limits, or a smaller one is tried."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.video = root / "posts" / "f" / "reel.mp4"
        self.video.parent.mkdir(parents=True)
        self.video.write_bytes(b"original")
        p = mock.patch.object(reels, "ROOT", root)
        p.start()
        self.addCleanup(p.stop)
        self.sources, self.rates = [], []

    def shrink(self, video, source, bps):
        self.sources.append(source.read_bytes())
        self.rates.append(bps)
        video.write_bytes(b"small")
        return True

    def publish(self, answers, shrink=None):
        with mock.patch.object(reels, "_publish_once", side_effect=answers) as once, \
                mock.patch.object(reels, "shrink", side_effect=shrink or self.shrink):
            try:
                return reels.publish({"folder": "f"}, "g", "t", "u"), once.call_count
            except SystemExit as e:
                return str(e.code), once.call_count

    def test_accepted_reel_stays_at_full_quality(self):
        self.assertEqual(self.publish(["id1"]), ("id1", 1))
        self.assertEqual(self.video.read_bytes(), b"original")
        self.assertEqual(self.rates, [])

    def test_two_smaller_copies_both_made_from_the_original(self):
        got = self.publish([SystemExit(REFUSED), SystemExit(REFUSED), "id3"])
        self.assertEqual(got, ("id3", 3))
        self.assertEqual(self.sources, [b"original", b"original"])
        self.assertEqual(self.rates, list(reels.FIT_BPS))
        self.assertGreater(self.rates[0], self.rates[1])

    def test_gives_up_after_the_second_copy(self):
        self.assertEqual(self.publish([SystemExit(REFUSED)] * 3), (REFUSED, 3))

    def test_other_errors_are_not_resent(self):
        self.assertEqual(self.publish([SystemExit("Instagram error: bad token")]), ("Instagram error: bad token", 1))
        self.assertEqual(self.rates, [])

    def test_no_ffmpeg_keeps_instagrams_own_error(self):
        self.assertEqual(self.publish([SystemExit(REFUSED)], shrink=lambda *a: False), (REFUSED, 1))

    def test_busiest_second_fits_the_limit(self):
        # a full buffer spent on top of one second at the cap is the worst the encoder may do
        seen = []

        def run(cmd, **kw):
            seen.append(cmd)
            if cmd[0] == "ffmpeg":
                pathlib.Path(cmd[-1]).write_bytes(b"s")
            return mock.Mock(stdout="30.0\n")
        for bps in reels.FIT_BPS:
            with mock.patch("subprocess.run", side_effect=run), mock.patch.object(reels, "_have_ffmpeg", return_value=True):
                self.assertTrue(reels.shrink(self.video, self.video, bps))
            cmd = seen[-1]
            rate, buf = (int(cmd[cmd.index(k) + 1]) for k in ("-maxrate", "-bufsize"))
            self.assertLess(rate + buf, 25e6)

    def test_ffmpeg_is_installed_only_on_github(self):
        with mock.patch("shutil.which", return_value=None), mock.patch("subprocess.run") as run:
            with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": ""}):
                self.assertFalse(reels._have_ffmpeg())
            run.assert_not_called()
            with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
                self.assertFalse(reels._have_ffmpeg())  # still missing after the try
            self.assertIn("ffmpeg", run.call_args[0][0])


class ClaudeTimeoutTest(unittest.TestCase):
    """Bug 4: a Claude session stopped at its time limit counts in the budget and leaves nothing running."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.usage = pathlib.Path(self.tmp.name) / "claude_usage.json"
        p = mock.patch.object(reels3d, "USAGE", self.usage)
        p.start()
        self.addCleanup(p.stop)

    def test_time_out_is_counted_and_its_children_are_stopped(self):
        pid = pathlib.Path(self.tmp.name) / "pid"
        code = ("import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], "
                "start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
                f"open({str(pid)!r}, 'w').write(str(p.pid)); time.sleep(60)")
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])  # not the session's
        try:
            self.assertIsNone(reels3d.run_claude([sys.executable, "-c", code], dict(os.environ), 3, "opus"))
            child = pathlib.Path("/proc") / pid.read_text()
            time.sleep(.2)
            self.assertTrue(not child.exists() or "\nState:\tZ" in (child / "status").read_text())
            self.assertIsNone(other.poll())
        finally:
            other.kill()
            other.wait()
        row = json.loads(self.usage.read_text())[-1]
        self.assertEqual((row["error"], row["estimated"], row["model"]), ("timed_out", True, "opus"))
        self.assertGreater(row["cost_usd"], 0)

    def test_estimate_uses_the_same_models_usual_cost(self):
        rows = [{"model": "opus", "cost_usd": c, "seconds": 600} for c in (1, 2, 3)]
        rows += [{"model": "sonnet", "cost_usd": 9, "seconds": 600}, {"model": "opus", "cost_usd": 0, "seconds": 1},
                 {"model": "opus", "cost_usd": 50, "seconds": 600, "estimated": True}]
        self.usage.write_text(json.dumps(rows))
        reels3d.log_timeout("opus", 1200)
        row = json.loads(self.usage.read_text())[-1]
        self.assertAlmostEqual(row["cost_usd"], 4.0)
        self.assertGreaterEqual(reels3d.week_spend(), 4.0)  # the budget sees it

    def test_a_finished_session_is_returned_as_before(self):
        r = reels3d.run_claude([sys.executable, "-c", "print('hi')"], dict(os.environ), 30, "opus")
        self.assertEqual(r.stdout.strip(), "hi")
        self.assertFalse(self.usage.exists())


if __name__ == "__main__":
    unittest.main()
