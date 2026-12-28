"""The week's Claude budget in dollars (Harish, 2026-12-28): the "Weekly Claude budget" slider on the dashboard's
Overview. It saves the repository variable CLAUDE_WEEKLY_BUDGET; until that is set, config.json
reels.claude_weekly_budget_usd counts. Every step that may use Claude needs the variable in its env.

Only the standard library is used, so the intelligence job can read it without the Reel stack.
"""
import math
import os

LOWEST, HIGHEST = 20, 125  # the slider's ends; keep in step with BUDGET in dashboard/functions/api/[[path]].js


def weekly(default=0):
    """Dollars for 7 days. A value that isn't a number is ignored; one past the slider's ends counts as that end."""
    try:
        v = float(os.environ.get("CLAUDE_WEEKLY_BUDGET", "").strip())
    except ValueError:
        v = math.nan
    return float(default or 0) if not math.isfinite(v) else min(max(v, LOWEST), HIGHEST)
