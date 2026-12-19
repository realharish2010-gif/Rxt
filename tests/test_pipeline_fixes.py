"""Checks for the 2026-12-19 pipeline check-up fixes (no network, no Instagram, no Claude)."""
import datetime as dt
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import claude_limit  # noqa: E402

UTC = dt.timezone.utc


class ClaudeLimitTest(unittest.TestCase):
    def setUp(self):
        self.old = claude_limit.FILE
        claude_limit.FILE = pathlib.Path(tempfile.mkdtemp()) / "claude_limit.json"
        self.now = dt.datetime(2026, 12, 19, 13, 14, 39, tzinfo=UTC)

    def tearDown(self):
        claude_limit.FILE = self.old

    def test_reads_the_reset_time(self):
        msg = "You've hit your weekly limit · resets 5am (UTC)"
        self.assertTrue(claude_limit.is_limit(msg))
        self.assertEqual(claude_limit.reset_time(msg, self.now), dt.datetime(2026, 12, 20, 5, tzinfo=UTC))
        self.assertEqual(claude_limit.reset_time("resets Dec 20, 5am (UTC)", self.now),
                         dt.datetime(2026, 12, 20, 5, tzinfo=UTC))
        self.assertEqual(claude_limit.reset_time("resets 10:30pm (Asia/Calcutta)", self.now),
                         dt.datetime(2026, 12, 19, 17, 0, tzinfo=UTC))

    def test_ordinary_answers_are_not_a_limit(self):
        self.assertFalse(claude_limit.is_limit("Scene written, every score is 8 or more"))
        self.assertIsNone(claude_limit.note("error_max_turns", self.now))
        self.assertIsNone(claude_limit.blocked_until(self.now))

    def test_blocked_until_the_reset(self):
        claude_limit.note("You've hit your weekly limit · resets 5am (UTC)", self.now)
        self.assertEqual(claude_limit.blocked_until(self.now), dt.datetime(2026, 12, 20, 5, tzinfo=UTC))
        self.assertIsNone(claude_limit.blocked_until(dt.datetime(2026, 12, 20, 5, 1, tzinfo=UTC)))

    def test_unreadable_time_blocks_for_a_few_hours(self):
        at = claude_limit.note("You've hit your weekly limit", self.now)
        self.assertEqual(at, self.now + dt.timedelta(hours=claude_limit.FALLBACK_HOURS))


if __name__ == "__main__":
    unittest.main()


class ReelReadingsFromIntelTest(unittest.TestCase):
    """Fix 7: learning.py takes a Reel's numbers from intel's readings when it has them."""

    def setUp(self):
        import json
        import os
        from unittest import mock
        import learning
        self.learning = learning
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "intel").mkdir()
        self.now = dt.datetime(2026, 12, 13, 6, 0, tzinfo=UTC)
        posted = self.now - dt.timedelta(hours=80)
        self.media = [{"id": "r1", "media_type": "VIDEO", "caption": "a reel",
                       "timestamp": posted.strftime("%Y-%m-%dT%H:%M:%S+0000")},
                      {"id": "r2", "media_type": "VIDEO", "caption": "no intel yet",
                       "timestamp": posted.strftime("%Y-%m-%dT%H:%M:%S+0000")}]
        nums = {"reach": 14, "saved": 1, "shares": 2, "likes": 5, "comments": 0, "views": 46,
                "ig_reels_avg_watch_time": 6718}
        cp = {"age_h": 74.4, "metrics": nums, "metric_status": {k: "measured" for k in nums}, "status": "done"}
        (self.dir / "intel" / "snapshots.json").write_text(json.dumps(
            {"posts": {"r1": {"checkpoints": {"3d": cp, "1d": {"age_h": 25.0, "metrics": {"views": 30},
                                                                "metric_status": {"views": "measured"}}}}}}))
        self.calls = []

        def graph(path, **p):
            self.calls.append(path)
            if path.endswith("/media"):
                return {"data": self.media}
            return {"data": [{"name": m, "values": [{"value": 9}]} for m in p["metric"].split(",")]}

        self.patches = [mock.patch.object(learning, "DIR", self.dir),
                        mock.patch.object(learning, "STORE", self.dir / "insights.json"),
                        mock.patch.object(learning, "VIEWS", self.dir / "reel_views.json"),
                        mock.patch.object(learning, "REPORT", self.dir / "report.md"),
                        mock.patch.object(learning, "PUBLISHED", self.dir / "published.json"),
                        mock.patch.object(learning, "graph_get", graph),
                        mock.patch.object(learning, "now", lambda: self.now),
                        mock.patch.dict(os.environ, {"IG_TOKEN": "x", "IG_USER_ID": "1"})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_uses_intel_and_falls_back(self):
        import json
        self.learning.sync()
        store = json.loads((self.dir / "insights.json").read_text())
        self.assertEqual(store["r1"]["metrics"]["reach"], 14)
        self.assertEqual(store["r1"]["metrics"]["views"], 46)
        self.assertEqual(store["r1"]["age_days"], 3.1)
        self.assertEqual(store["r2"]["metrics"]["reach"], 9)  # no intel reading: asked Instagram
        self.assertNotIn("r1/insights", self.calls)
        self.assertIn("r2/insights", self.calls)
        views = json.loads((self.dir / "reel_views.json").read_text())
        self.assertEqual(views["r1"]["views_1d"], 30)
        self.assertEqual(views["r2"]["views_1d"], 9)
