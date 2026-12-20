"""Switch the bot to a different Instagram account (Harish, 2026-12-20).

Run by .github/workflows/switch-account.yml AFTER the IG_TOKEN and IG_USER_ID secrets hold the
new account. It:

1. checks the new token really is the new account (asks Instagram for its username) and stops,
   changing nothing, if it is not;
2. copies the old account's history into archive/<old handle>-<date>/ (kept for people to look at;
   nothing in the bot reads it);
3. empties what the bot measures and learns from, so analytics, learning, Reel sequels and the
   dashboard start fresh on the new account. Today's posts stay in the publish log, marked
   "old_account", only so today's slots still count as done (no repeat posts, no missed-post alert);
4. puts the new handle everywhere the old one was written (config.json, Reel playbook, brand skill,
   Reel end cards).

Kept as they are, because they are about content, not the account: history.json (topic and idea
repeats), post folders in posts/, trend research, genres, styles, music, the slot plan and the
Claude usage budget.

    python switch_account.py @newhandle            # the real switch
    python switch_account.py @newhandle --dry-run  # list what would happen, change nothing
"""
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
PUBLISHED = ROOT / "posts" / "published.json"
ARCHIVE = ROOT / "archive"

# Old account's measurements and learning: archived, then removed (every reader starts from empty
# when its file is missing).
MOVE = [
    "analytics/insights.json", "analytics/reel_views.json", "analytics/report.md",
    "analytics/intel/account.json", "analytics/intel/analysis.json", "analytics/intel/analysis.md",
    "analytics/intel/content.json", "analytics/intel/snapshots.json", "analytics/intel/capabilities.json",
    "analytics/intel/learning", "analytics/intel/reports", "analytics/weekly",
]
# Copied into the archive for reference, left in place.
COPY = ["history.json", "config.json"]
# Where the handle may be written, besides config.json (never the archive or old post folders).
HANDLE_SKIP = ("posts/", "archive/", "analytics/", "history.json", "config.json")


def norm(handle):
    h = handle.strip().lstrip("@").lower()
    if not re.fullmatch(r"[a-z0-9._]{1,30}", h):
        raise SystemExit(f"{handle!r} is not an Instagram handle")
    return "@" + h


def live_username():
    """The username the IG_TOKEN / IG_USER_ID secrets belong to."""
    import requests
    uid, token = os.environ.get("IG_USER_ID", "").strip(), os.environ.get("IG_TOKEN", "").strip()
    if not uid or not token:
        raise SystemExit("IG_TOKEN and IG_USER_ID are not set. Put the new account's token and id in the repo secrets first.")
    graph = os.environ.get("IG_GRAPH", "https://graph.facebook.com/v27.0")
    r = requests.get(f"{graph}/{uid}", params={"fields": "username", "access_token": token}, timeout=30)
    data = r.json() if r.content else {}
    if "username" not in data:
        raise SystemExit(f"Instagram did not accept the new token / account id: {data.get('error', {}).get('message') or r.status_code}. Nothing was changed.")
    return norm(data["username"])


def local_day():
    sys.path.insert(0, str(ROOT))
    import slots
    return slots.local_day(), slots.where


def handle_files(old):
    out = subprocess.run(["git", "grep", "-l", "-i", "-F", old], cwd=ROOT, capture_output=True, text=True).stdout
    return [p for p in out.splitlines() if p and not p.startswith(HANDLE_SKIP)]


def replace_handle(path, old, new):
    text = path.read_text()
    low = text.lower()
    i, parts = 0, []
    while (j := low.find(old, i)) >= 0:  # case-insensitive, keeps everything else as it was
        parts += [text[i:j], new]
        i = j + len(old)
    path.write_text("".join(parts) + text[i:])


def switch(new, dry=False, today=None, where=None, check=True):
    cfg = json.loads(CONFIG.read_text())
    old = norm(cfg["handle"])
    new = norm(new)
    if new == old:
        raise SystemExit(f"The bot is already on {new}. Nothing to do.")
    if check:
        got = live_username()
        if got != new:
            raise SystemExit(f"The IG_TOKEN / IG_USER_ID secrets belong to {got}, not {new}. Fix the secrets (or the handle) and run again. Nothing was changed.")
    if today is None:
        today, where = local_day()
    stamp = dt.date.today().isoformat()
    dest = ARCHIVE / f"{old.lstrip('@')}-{stamp}"
    n = 2
    while dest.exists():
        dest = ARCHIVE / f"{old.lstrip('@')}-{stamp}-{n}"
        n += 1
    log = json.loads(PUBLISHED.read_text()) if PUBLISHED.exists() else []
    keep = [{**e, "old_account": old} for e in log if where(e)[0] == today]
    handles = handle_files(old)
    plan = [f"archive to {dest.relative_to(ROOT)}/",
            *[f"  move {p}" for p in MOVE if (ROOT / p).exists()],
            *[f"  copy {p}" for p in COPY + ["posts/published.json"] if (ROOT / p).exists()],
            f"publish log: {len(log)} entries archived, {len(keep)} of today's kept (marked old_account) so today's slots stay done",
            "freshness.json: Instagram rate-limit pause cleared",
            f"handle {old} -> {new} in config.json" + (" and " + ", ".join(handles) if handles else "")]
    print("\n".join(plan))
    if dry:
        return dest
    dest.mkdir(parents=True)
    for p in COPY + ["posts/published.json"]:
        src = ROOT / p
        if src.exists():
            (dest / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / p)
    for p in MOVE:
        src = ROOT / p
        if src.exists():
            (dest / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest / p))
    PUBLISHED.write_text(json.dumps(keep, indent=2) + "\n")
    fresh = ROOT / "analytics" / "intel" / "freshness.json"
    if fresh.exists():
        f = json.loads(fresh.read_text())
        f.get("sources", {}).pop("instagram", None)  # the old account's rate limit is not the new one's
        fresh.write_text(json.dumps(f, indent=1, ensure_ascii=False) + "\n")
    for p in ["config.json", *handles]:  # text swap, so config.json keeps its own layout
        replace_handle(ROOT / p, old, new)
    if norm(json.loads(CONFIG.read_text())["handle"]) != new:
        raise SystemExit(f"config.json handle did not change to {new}; check it by hand")
    (dest / "README.md").write_text(
        f"# {old} history (archived {stamp})\n\n"
        f"The bot switched from {old} to {new} on {stamp}. These are {old}'s files as they were that day:\n"
        "posts published (`posts/published.json`), what each post did (`analytics/`), what the bot learned "
        "(`analytics/intel/learning/`), the weekly recaps (`analytics/weekly/`) and the config at the time.\n\n"
        "Nothing in the bot reads this folder. The post folders it names are still in `posts/` "
        "(and in git history once pruned).\n")
    print(f"Switched to {new}. Old history is in {dest.relative_to(ROOT)}/")
    return dest


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        raise SystemExit(__doc__)
    switch(args[0], dry="--dry-run" in sys.argv)
