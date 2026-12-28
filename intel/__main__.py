import sys

from . import analyze, backfill, camera, collect, creative, discover, learn, openings, store, tags, viral_results


def look_at_camera():
    try:  # which camera and effect choices help our Reels; a failure here never loses the analytics above
        camera.run()
    except Exception as e:
        print("::warning::Camera learning failed:", e)


def main(cmd, now=()):
    """now: rounds that "run" should do even when they are not due yet (trends, scouts)."""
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
        try:
            viral_results.run()
        except Exception as e:
            print("::warning::Viral Trend results failed:", e)
        try:
            openings.run()
        except Exception as e:
            print("::warning::Comparing the openings failed:", e)
        look_at_camera()
        try:  # once a day by itself; a failure here never loses the analytics above
            creative.refresh(force="trends" in now)
        except Exception as e:
            print("::warning::Creative intelligence failed:", e)
            store.mark("trends", False, str(e))
        try:  # every 3 days: what is going viral anywhere on the internet (discover.py)
            discover.refresh(force="scouts" in now)
        except Exception as e:
            print("::warning::Trend scouts failed:", e)
    elif cmd == "due":  # does this run need the video tools? (intel.yml)
        print("true" if creative.due() else "false")
    elif cmd in ("analyse", "analyze"):
        analyze.run()
        learn.run()
        viral_results.run()
        openings.run()
        look_at_camera()
    elif cmd == "trends":
        creative.refresh(force=True)
    elif cmd == "scouts":
        discover.refresh(force=True)
    elif cmd == "report":
        analyze.run()
        learn.run(weekly=True)
    else:
        raise SystemExit(__doc__ or "usage: python -m intel backfill|run [trends] [scouts]|analyse|trends|scouts|due|report")


main(sys.argv[1] if len(sys.argv) > 1 else "run", sys.argv[2:])
