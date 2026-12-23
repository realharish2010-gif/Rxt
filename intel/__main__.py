import sys

from . import analyze, backfill, camera, collect, creative, learn, store, tags


def look_at_camera():
    try:  # which camera and effect choices help our Reels; a failure here never loses the analytics above
        camera.run()
    except Exception as e:
        print("::warning::Camera learning failed:", e)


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
        look_at_camera()
        try:  # once a day by itself; a failure here never loses the analytics above
            creative.refresh()
        except Exception as e:
            print("::warning::Creative intelligence failed:", e)
            store.mark("trends", False, str(e))
    elif cmd == "due":  # does this run need the video tools? (intel.yml)
        print("true" if creative.due() else "false")
    elif cmd in ("analyse", "analyze"):
        analyze.run()
        learn.run()
        look_at_camera()
    elif cmd == "trends":
        creative.refresh(force=True)
    elif cmd == "report":
        analyze.run()
        learn.run(weekly=True)
    else:
        raise SystemExit(__doc__ or "usage: python -m intel backfill|run|analyse|trends|due|report")


main(sys.argv[1] if len(sys.argv) > 1 else "run")
