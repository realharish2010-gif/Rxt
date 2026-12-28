"""Which AI does the intelligence layer's thinking (Harish, 2026-12-13: "you can switch to claude").

Trend research and the Reel ideas use Claude (Claude Code headless on the same subscription login
as the Reels, CLAUDE_CODE_OAUTH_TOKEN), with Claude's own web search for the research. Gemini is
the backup: when Claude isn't set up, fails, or the week's Claude budget (config
reels.claude_weekly_budget_usd, shared with the Reels) is spent. Tagging every new post stays on
Gemini: it runs every 4 hours and is simple sorting, not worth the subscription.

Claude here gets NO shell access and no file of ours: it runs in an empty temp folder, with only the web
tools when a step needs them (or, for watching a video, the pictures put in that folder), and its answer
is plain JSON that the code checks before using.
Costs are logged in analytics/intel/claude_usage.json and count toward the same weekly budget as
the Reels (reels3d.week_spend reads both files).
"""
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
import time

from . import store

USAGE = "claude_usage.json"
_LOCK = threading.Lock()  # the trend scouts ask side by side (discover.py)


def settings():
    s = store.settings()
    return {"engine": s.get("ai", "claude"), "model": s.get("claude_model", "sonnet"),
            "minutes": s.get("claude_minutes", 10), "max_turns": s.get("claude_max_turns", 20),
            "scout_budget": float(s.get("scout_budget_usd", 6))}


RESEARCH_SHARE = .85  # of the week's Claude budget: research stops here, the rest is for making Reels
SCOUT_STEPS = ("scout-", "trend-check", "trend-ideas")  # one round of the trend search (discover.py)


def scout_pot():
    """Dollars of the week's budget only the trend search may use (Harish, 2026-12-27: Reels and other research
    had used the whole budget, so no search had worked for four days). A round starts while less than this was
    spent on searching in the last 7 days, and always runs to its end. 0 = no money kept aside."""
    s = settings()
    return s["scout_budget"] if s["engine"] == "claude" else 0.0


def held_for_scouts(now=None):
    """The part of that pot not used yet: nothing else may spend it."""
    return max(0.0, scout_pot() - week_cost(now, SCOUT_STEPS))


def claude_ready(making=False, scouts=False):
    """(may Claude be used, why not). making=True: the answer is part of a Reel being made right now, so it may use
    the week's budget, less what is kept for the trend search; everything else is research and stops at RESEARCH_SHARE
    (Reels come first). scouts=True: a round of the trend search, which has its own pot (scout_pot)."""
    if settings()["engine"] != "claude":
        return False, "config intel.ai is not 'claude'"
    if not (os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY")) or not shutil.which("claude"):
        return False, "Claude Code or its login is not available here"
    try:
        import claude_limit  # Harish (2026-12-19, fix 2): Claude's subscription limit is used up
        until = claude_limit.blocked_until()
        if until:
            return False, f"Claude's usage limit is used up until {until:%Y-%m-%d %H:%M} UTC"
    except ImportError:
        pass
    try:
        import claude_budget  # the dashboard's slider, else config.json
        budget = claude_budget.weekly((store.CFG.get("reels") or {}).get("claude_weekly_budget_usd"))
        pot = scout_pot()
        if scouts and budget and pot:
            used = week_cost(steps=SCOUT_STEPS)
            print(f"Trend search budget: ${used:.2f} of ${pot:.0f} used in the last 7 days")
            return (True, None) if used < pot else (False, f"the week's ${pot:.0f} for the trend search is spent")
        spent = reels_week_cost() + week_cost()
        held = held_for_scouts()
        if budget and making and budget - held <= spent < budget:
            return False, f"${spent:.2f} of the week's ${budget:.0f} Claude budget is used and ${held:.2f} is kept for the trend search"
        if budget and spent >= budget * (1 if making else RESEARCH_SHARE):
            return False, (f"the week's Claude budget is spent (${spent:.2f} of ${budget:.0f}); Reels come first" if spent >= budget else
                           f"${spent:.2f} of the week's ${budget:.0f} Claude budget is used; the rest is kept for making Reels")
        print(f"Claude budget: ${spent:.2f} of ${budget:.0f} used in the last 7 days (Reels + research)")
    except Exception as e:  # budget unreadable: don't block, the Reels have their own guard
        print("Claude budget check skipped:", e)
    return True, None


def reels_week_cost(now=None):
    """The Reels' Claude cost in the last 7 days (claude_usage.json at the repo root, as reels3d logs it;
    read here directly so this job doesn't need the Reel tool stack)."""
    now = now or store.now()
    try:
        log = json.loads((store.ROOT / "claude_usage.json").read_text())
    except Exception:
        return 0.0
    total = 0.0
    for u in log if isinstance(log, list) else []:
        try:
            if now - dt.datetime.fromisoformat(u["at"]) < dt.timedelta(days=7):
                total += float(u.get("cost_usd") or 0)
        except Exception:
            pass
    return total


def parse_json(text):
    m = re.search(r"\{.*\}|\[.*\]", text or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except ValueError:
        return None


def _log(res, seconds, step):
    with _LOCK:
        log = store.load(USAGE, {"runs": []})
        log.setdefault("runs", []).append({
            "at": store.iso(), "step": step, "model": settings()["model"],
            "cost_usd": round(float(res.get("total_cost_usd") or 0), 3), "turns": res.get("num_turns"),
            "seconds": round(seconds), "error": res.get("subtype") if res.get("is_error") else None})
        log["runs"] = log["runs"][-200:]
        store.save(USAGE, log)


def claude_json(prompt, step, web=False, check=None, pictures=None):
    """Ask Claude for JSON. Returns the parsed value, or raises so the caller can fall back.
    pictures: {file name: bytes} put in its empty folder; it may read those and nothing else."""
    s = settings()
    tools = "WebSearch,WebFetch" if web else ""
    cmd = ["claude", "-p", prompt + "\n\nAnswer with ONLY the JSON, no other text.", "--output-format", "json",
           "--max-turns", str(s["max_turns"] if web else 3 + 2 * len(pictures or {})), "--model", s["model"]]
    tools = "Read(./**)" if pictures else tools
    cmd += ["--allowedTools", tools] if tools else []
    cmd += ["--disallowedTools", "Bash,Write,Edit,Glob,Grep,NotebookEdit,Task" + ("" if pictures else ",Read")]
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN", "IG_TOKEN", "GEMINI_API_KEY")}
    t0 = time.time()
    with tempfile.TemporaryDirectory() as empty:  # nothing of the repo in reach
        for name, data in (pictures or {}).items():
            (pathlib.Path(empty) / name).write_bytes(data)
        r = subprocess.run(cmd, cwd=empty, capture_output=True, text=True, env=env, timeout=s["minutes"] * 60)
    try:
        res = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(f"Claude gave no answer (exit {r.returncode}): {(r.stderr or r.stdout)[-300:]}")
    _log(res, time.time() - t0, step)
    if res.get("is_error"):
        try:
            import claude_limit
            claude_limit.note(res.get("result"))
        except ImportError:
            pass
        raise RuntimeError(f"Claude: {res.get('subtype')} {str(res.get('result'))[:200]}")
    data = parse_json(res.get("result"))
    if data is None or (check and not check(data)):
        raise RuntimeError("Claude's answer was not the JSON asked for")
    print(f"Claude ({step}): {time.time() - t0:.0f}s, ${float(res.get('total_cost_usd') or 0):.3f}")
    return data


def ask_json(prompt, step, check=None, ready=None):
    """Claude first, Gemini if Claude can't. Returns (data, engine). ready: a claude_ready() answer the caller already has."""
    ok, why = ready or claude_ready()
    if ok:
        try:
            return claude_json(prompt, step, check=check), "claude"
        except Exception as e:
            print(f"::warning::Claude failed at {step}, using Gemini: {e}")
    else:
        print(f"{step}: using Gemini ({why})")
    import main
    return main.gemini_json(prompt, check), "gemini"


def week_cost(now=None, steps=None):
    """Cost of this layer's Claude use in the last 7 days. steps: only steps starting with one of these."""
    now = now or store.now()
    total = 0.0
    for u in store.load(USAGE, {"runs": []}).get("runs", []):
        try:
            if steps and not str(u.get("step")).startswith(steps):
                continue
            if now - dt.datetime.fromisoformat(u["at"]) < dt.timedelta(days=7):
                total += float(u.get("cost_usd") or 0)
        except Exception:
            pass
    return total
