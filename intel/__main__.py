import sys

from . import analyze, backfill, collect, learn, tags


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
    elif cmd in ("analyse", "analyze"):
        analyze.run()
        learn.run()
    elif cmd == "report":
        analyze.run()
        learn.run(weekly=True)
    else:
        raise SystemExit(__doc__ or "usage: python -m intel backfill|run|analyse")


main(sys.argv[1] if len(sys.argv) > 1 else "run")
