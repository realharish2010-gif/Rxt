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
