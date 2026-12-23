"""Git merge driver for posts/latest.json and posts/published.json.

Harish (2026-12-23): pressing "Mark as posted" on the dashboard while a run was making the next post
changed the same lines of posts/latest.json as the run. Git could not combine them, so the run
failed and its new post was lost. This keeps both: the old post stays logged as posted by hand and
the new one stays the waiting draft.

Git runs it as `merge_posts.py <base> <main's copy> <the run's copy> <path>` when both sides changed
the file, and takes the result from <main's copy>. (In the workflows' `git pull --rebase`, "ours" is
main.) Any other kind of clash ends with exit code 1, which is a normal git conflict: the run stops.
"""

import json
import pathlib
import sys

KEEP = 200  # same as main.log_published and the dashboard


class Clash(Exception):
    """Not a case this file knows how to combine safely."""


def merge_latest(base, main, run):
    if main.get("folder") == run.get("folder"):
        # marked by hand while this run was handling the very same post
        if run.get("posted") and run.get("posted_by_hand") is None:
            return run  # the run really posted it, so its copy knows more
        if main.get("posted"):
            return main
        raise Clash("both changed the same draft")
    # the run made a new post; main may only have marked the old one as posted by hand
    unmarked = {k: v for k, v in main.items() if k not in ("posted", "posted_by_hand")}
    old = {k: v for k, v in base.items() if k not in ("posted", "posted_by_hand")}
    if main.get("posted") and main.get("posted_by_hand") and unmarked == old:
        return run
    raise Clash("main has a different draft")


def _keyed(log):
    out = {(e.get("folder"), e.get("at"), e.get("media_id")): e for e in log}
    if len(out) != len(log):
        raise Clash("two log entries look the same")
    return out


def merge_published(base, main, run):
    b, m, r = _keyed(base), _keyed(main), _keyed(run)
    out = dict(m)
    for k, e in r.items():
        if k not in b:
            if m.get(k, e) != e:
                raise Clash("the same new entry differs")
            # both logged the same post: keep the run's entry, it has the Instagram id
            for twin in [t for t, x in out.items() if t not in b and t != k and x.get("by_hand")
                         and x.get("folder") == e.get("folder")]:
                del out[twin]
            out[k] = e
        elif e != b[k]:  # e.g. Facebook results added to an older entry
            if k not in m or m[k] not in (b[k], e):
                raise Clash("both changed the same entry")
            out[k] = e
    new = sorted((e for k, e in out.items() if k not in b), key=lambda e: e.get("at") or "")
    return ([e for k, e in out.items() if k in b] + new)[-KEEP:]


def main(argv):
    base, ours, theirs, path = argv
    merge = {"latest.json": merge_latest, "published.json": merge_published}[pathlib.PurePath(path).name]
    try:
        merged = merge(*(json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in (base, ours, theirs)))
    except (Clash, ValueError, AttributeError, TypeError) as e:
        print(f"Could not combine {path} with main's copy: {e}")
        return 1
    pathlib.Path(ours).write_text(json.dumps(merged, indent=2), encoding="utf-8")
    print(f"{path} changed on main too (Mark as posted?): combined both")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
