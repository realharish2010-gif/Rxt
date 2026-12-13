import sys

from . import analyze, backfill, collect, tags


def main(cmd):
    if cmd == "backfill":
        backfill.run()
        tags.run()
        analyze.run()
    elif cmd == "run":
        collect.run()
        tags.run()
        analyze.run()
    elif cmd in ("analyse", "analyze"):
        analyze.run()
    else:
        raise SystemExit(__doc__ or "usage: python -m intel backfill|run|analyse")


main(sys.argv[1] if len(sys.argv) > 1 else "run")
