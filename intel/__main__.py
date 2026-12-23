import sys

from . import analyze, backfill, collect, discover, learn, tags, trends_ig


def main(cmd):
    if cmd == "backfill":
        backfill.run()
        tags.run()
        analyze.run()
        learn.run()
    elif cmd == "run":
        collect.run()
        tags.run()
        analyze.run()
        learn.run()
        try:  # every 3 days by itself; a failure here never loses the analytics above
            trends_ig.refresh()
        except Exception as e:
            print("::warning::Trend research failed:", e)
        try:  # once a day: what is going viral anywhere on the internet (discover.py)
            discover.refresh()
        except Exception as e:
            print("::warning::Trend scouts failed:", e)
    elif cmd in ("analyse", "analyze"):
        analyze.run()
        learn.run()
    elif cmd == "trends":
        trends_ig.refresh(force=True)
    elif cmd == "scouts":
        discover.refresh(force=True)
    elif cmd == "report":
        analyze.run()
        learn.run(weekly=True)
    else:
        raise SystemExit(__doc__ or "usage: python -m intel backfill|run|analyse")


main(sys.argv[1] if len(sys.argv) > 1 else "run")
