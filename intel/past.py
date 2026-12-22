"""What the bot learned on an account it no longer posts to (archive/<name>/, switch_account.py).

After the 2026-12-20 switch, learning restarted from zero Reels. The archived bot-made Reels come back
here as weaker evidence: each counts as half a Reel (config intel.old_account_weight), and each is
compared only with its own account's typical Reel, never with the new account's numbers.
They also stand in for "a typical Reel" until the new account has enough measured Reels of its own.
Read-only: nothing here writes to the archive.
"""
import json

from . import stats, store

COMPARE_AT = ("7d", "3d", "1d")


def weight():
    return float(store.settings().get("old_account_weight", 0.5))


def reels():
    """Archived bot-made Reels, oldest first, shaped like analysis.json posts, with their lift
    against the typical (median) bot Reel of the same account."""
    out = []
    root = store.ROOT / "archive"
    for f in sorted(root.glob("*/analytics/intel/analysis.json")) if root.is_dir() else []:
        try:
            posts = json.loads(f.read_text()).get("posts", [])
        except (OSError, ValueError) as e:
            print(f"::warning::Could not read {f}: {e}")
            continue
        mine = [p for p in posts if p.get("kind") == "reel" and p.get("source") == "bot"]
        typical = {cp: stats.median([(p.get("values") or {}).get(cp) for p in mine]) for cp in COMPARE_AT}
        for p in mine:
            v = p.get("values") or {}
            cp = next((c for c in COMPARE_AT if v.get(c) is not None and typical[c]), None)
            if not cp:
                continue
            base = typical[cp]
            out.append({**p, "old_account": True, "compare_at": cp, "score": round((v[cp] + 1) / (base + 1), 2),
                        "lift": {cp: {"x": round((v[cp] + 1) / (base + 1), 2), "baseline": base, "n": len(mine),
                                      "log": stats.log_lift(v[cp], base)}}})
    return sorted(out, key=lambda p: p.get("posted_at") or "")
