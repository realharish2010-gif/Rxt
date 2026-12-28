"""The weekly Claude budget from the dashboard's slider (claude_budget.py). Run: python -m unittest tests.test_claude_budget"""
import os
import pathlib
import re
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import claude_budget  # noqa: E402
import reels  # noqa: E402
import reels3d  # noqa: E402
from intel import ai, store  # noqa: E402


def slider(v):
    return mock.patch.dict(os.environ, {"CLAUDE_WEEKLY_BUDGET": v, "FORMAT": "", "CLAUDE_CODE_OAUTH_TOKEN": "x"})


class Budget(unittest.TestCase):
    def test_reading(self):
        for v, want in (("", 90), ("abc", 90), ("nan", 90), ("inf", 90), ("60", 60), (" 125 ", 125), ("5", 20), ("900", 125)):
            with slider(v):
                self.assertEqual(claude_budget.weekly(90), want, v)

    def test_reels_and_research_follow_it(self):
        import claude_limit
        with mock.patch.object(claude_limit, "blocked_until", lambda *a: None), mock.patch.object(reels3d, "week_spend", lambda *a: 95), \
                mock.patch.object(ai, "reels_week_cost", lambda: 95), mock.patch.object(ai, "week_cost", lambda *a, **k: 0), \
                mock.patch.object(ai.shutil, "which", lambda x: x), mock.patch.dict(store.CFG, {"reels": {"claude_weekly_budget_usd": 90}}):
            for v, model, research in (("90", None, False), ("110", "sonnet", False), ("125", "sonnet", True)):
                with slider(v):
                    self.assertEqual(reels.settings()["claude_weekly_budget_usd"], float(v))
                    self.assertEqual(reels3d.pick_model(), model)
                    self.assertEqual(ai.claude_ready()[0], research)

    def test_every_step_with_claude_gets_it(self):
        for f in (ROOT / ".github/workflows").glob("*.yml"):
            for step in re.split(r"\n      - ", f.read_text()):
                if "CLAUDE_CODE_OAUTH_TOKEN:" in step or "reserve.py need" in step:
                    self.assertIn("CLAUDE_WEEKLY_BUDGET:", step, f"{f.name}: {step[:60]}")

    def test_the_website_has_the_same_ends(self):
        js = (ROOT / "dashboard/functions/api/[[path]].js").read_text()
        self.assertIn(f"const BUDGET = {{ min: {claude_budget.LOWEST}, max: {claude_budget.HIGHEST},", js)


if __name__ == "__main__":
    unittest.main()
