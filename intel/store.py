"""Storage for the intelligence layer: plain JSON files in analytics/intel/, committed by the bot
and read by the dashboard through the GitHub API, like every other data file in this repo.

Every file carries "schema" (its format version) and "updated" (when it was last written).
freshness.json records, per data source, when it was last tried and last worked, so the
dashboard can say how old each number is instead of showing stale data as current.
"""
import datetime as dt
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / "analytics" / "intel"
CFG = json.loads((ROOT / "config.json").read_text())
SCHEMA = 1

DEFAULTS = {
    "max_calls_per_run": 40,  # Instagram calls one collection run may make (it is already rate-limiting us)
    "baseline_window": 20,  # a post is compared with the median of this many earlier posts of its format
    "min_baseline": 5,  # earlier posts needed before a post gets a "vs typical" number at all
    "probe_every_days": 7,  # how often a metric Instagram refused is asked for again
}


def settings():
    return {**DEFAULTS, **CFG.get("intel", {})}


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t=None):
    return (t or now()).isoformat(timespec="seconds")


def load(name, default=None):
    path = DIR / name
    if not path.exists():
        return {} if default is None else default
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as e:
        # never crash a run over one bad file; keep the broken copy for a person to look at
        print(f"::warning::{name} unreadable ({e}); kept as {name}.broken and started again")
        path.replace(path.with_suffix(path.suffix + ".broken"))
        return {} if default is None else default


def save(name, data):
    DIR.mkdir(parents=True, exist_ok=True)
    if isinstance(data, dict):
        data = {"schema": SCHEMA, **{k: v for k, v in data.items() if k != "schema"}, "updated": iso()}
    path = DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=False) + "\n")
    os.replace(tmp, path)  # a crash mid-write never leaves half a file


def mark(source, ok, note=None, **extra):
    """Record a data source's freshness: last try, last success, and what went wrong."""
    f = load("freshness.json")
    rec = f.setdefault("sources", {}).setdefault(source, {})
    rec["last_try"] = iso()
    if ok:
        rec["last_ok"] = iso()
        rec.pop("error", None)
    else:
        rec["error"] = (note or "failed")[:400]
    if note and ok:
        rec["note"] = note[:400]
    rec.update(extra)
    save("freshness.json", f)
