"""More time for Reels (Harish, 2026-12-22): 3 hours to direct one, a second try that continues the
unfinished scene, and Reel slots that start 3 hours early."""
import contextlib
import datetime as dt
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import claude_limit  # noqa: E402
import main  # noqa: E402
import queued  # noqa: E402
import reels  # noqa: E402
import reels3d  # noqa: E402
import reels_blender  # noqa: E402
import slots  # noqa: E402


class SecondTryTest(unittest.TestCase):
    def build(self, first):
        """reels3d.build with a fake director and clock. first(outdir, clock) is the failing first try."""
        clock, calls = [1000.0], []

        def director(outdir, chosen, history, remake, feedback, model, minutes, resume):
            calls.append({"model": model, "minutes": minutes, "resume": resume})
            if len(calls) == 1:
                first(outdir, clock)
                return None
            return {"topic": "t", "hook": "h", "caption": "c"}
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(reels3d.time, "time", lambda: clock[0]), \
                mock.patch.object(reels3d, "claude_available", lambda: True), \
                mock.patch.object(reels3d, "pick_model", lambda: "opus"), \
                mock.patch.object(claude_limit, "blocked_until", lambda *a: None), \
                mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "REEL_MODEL": ""}), \
                contextlib.redirect_stdout(io.StringIO()):
            made = reels3d.build([], {}, None, pathlib.Path(d) / "p", director=director, scene_name="scene.py",
                                 renderer=lambda out, late: {"late": late})
        return made, calls

    def test_a_timed_out_reel_is_continued_in_the_time_left(self):
        def first(outdir, clock):
            (outdir / "scene.py").write_text("x")
            clock[0] += 180 * 60
        made, calls = self.build(first)
        self.assertTrue(made)
        self.assertEqual(calls[0], {"model": "opus", "minutes": 180, "resume": False})
        self.assertEqual(calls[1], {"model": "sonnet", "minutes": 30, "resume": True})

    def test_a_quick_failure_with_nothing_written_starts_fresh_with_the_full_time(self):
        _, calls = self.build(lambda outdir, clock: None)
        self.assertEqual(calls[1], {"model": "sonnet", "minutes": 180, "resume": False})

    def test_no_second_try_without_time_to_finish_it(self):
        def first(outdir, clock):
            clock[0] += 200 * 60
        made, calls = self.build(first)
        self.assertIsNone(made)
        self.assertEqual(len(calls), 1)

    def test_blender_prompt_says_to_continue(self):
        seen = []
        with tempfile.TemporaryDirectory(dir=ROOT) as d, \
                mock.patch.object(reels_blender, "brief", lambda *a: "brief"), \
                mock.patch.object(reels_blender, "ensure_blender", lambda: None), \
                mock.patch.object(reels3d, "run_claude", lambda cmd, env, seconds, model: seen.append((cmd[2], seconds))), \
                contextlib.redirect_stdout(io.StringIO()):
            import styles
            style = styles.load()["inked-cutout"]
            for resume in (False, True):
                reels_blender.direct(d, {"style": style}, [], minutes=30, resume=resume)
        self.assertNotIn("CONTINUE AN UNFINISHED REEL", seen[0][0])
        self.assertTrue(seen[1][0].startswith("CONTINUE AN UNFINISHED REEL"))
        self.assertIn("You have 30 minutes", seen[1][0])
        self.assertEqual(seen[1][1], 1800)

    def test_everything_fits_in_the_job(self):
        s = reels.settings()
        self.assertGreater(s["claude_total_minutes"], s["claude_minutes"])
        for wf in ("calendar.yml", "reserve.yml"):
            text = (ROOT / ".github/workflows" / wf).read_text()
            limit = max(int(x) for x in re.findall(r"^    timeout-minutes: (\d+)", text, re.M))
            self.assertLess(limit, 360)
            self.assertGreater(limit, s["claude_total_minutes"] + s["blender_render_minutes"] + 30)


class EarlyStartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = pathlib.Path(self.tmp.name)
        self.log = d / "published.json"
        (d / "days.json").write_text(json.dumps({"from": {"2026-12-01": {
            "midday": {"format": "reel"}, "evening": {"format": "reel"}}}}))
        for p in (mock.patch.object(slots, "PUBLISHED", self.log), mock.patch.object(slots, "LATEST", d / "latest.json"),
                  mock.patch.object(slots, "DAYS", d / "days.json"),
                  mock.patch.object(slots, "plan_time", lambda slot, day: ({"midday": "14:00", "evening": "19:00"}[slot], "test")),
                  mock.patch.object(claude_limit, "blocked_until", lambda *a: None),
                  mock.patch.object(queued, "load", lambda: self.queue),
                  mock.patch.dict(os.environ, {"FORMAT": ""})):
            p.start()
            self.addCleanup(p.stop)
        self.queue = []

    def due(self, hm, midday_at=None, **kw):
        self.log.write_text(json.dumps([{"local_day": "2026-12-23", "slot": "midday", "at": f"2026-12-23T{midday_at}:00+05:30"}]
                                       if midday_at else []))
        return slots.due(dt.datetime.fromisoformat(f"2026-12-23T{hm}:00+05:30"), **kw)

    def test_starts_three_hours_before_even_when_the_window_is_closed(self):
        self.assertIsNone(self.due("15:37", "14:05")[0])
        self.assertEqual(self.due("16:07", "14:05")[:2], ("evening", "19:00"))
        self.assertEqual(self.due("11:07")[0], "midday")

    def test_the_gap_is_counted_to_the_planned_time(self):
        self.assertIsNone(self.due("17:07", "17:00")[0])  # 19:00 is only 2 h after it
        self.assertIsNone(self.due("19:07", "17:00")[0])
        self.assertEqual(self.due("19:37", "17:00")[0], "evening")

    def test_a_person_still_waits_for_the_gap(self):
        self.assertIsNone(self.due("16:07", "14:05", manual=True)[0])

    def test_our_own_queued_upload_starts_on_time(self):
        f = pathlib.Path(self.tmp.name) / "v.mp4"
        f.write_bytes(b"x")
        self.queue = [{"id": "q", "slot": "evening", "source": "upload", "video": str(f)}]
        with mock.patch.object(queued, "media", lambda item: [str(f)]):
            self.assertIsNone(self.due("16:07", "14:05")[0])
            self.assertEqual(self.due("19:07", "14:05")[0], "evening")

    def test_an_early_reel_is_held_until_its_time(self):
        slept = []
        with mock.patch.object(slots, "timed_run", lambda: True), \
                mock.patch.object(slots, "latest", lambda: {"post_time": "19:00", "local_day": "2026-12-23"}), \
                mock.patch.object(slots, "local_now", lambda: dt.datetime.fromisoformat("2026-12-23T16:05:00+05:30")), \
                mock.patch.object(main.time, "sleep", slept.append), contextlib.redirect_stdout(io.StringIO()):
            main.wait_for_post_time()
        self.assertEqual(slept, [175 * 60])

    def test_the_timer_and_github_cover_the_early_starts(self):
        def hours(text):
            out = set()
            for m in re.findall(r'"7,37 ([\d,-]+) \* \* \*"', text):
                for part in m.split(","):
                    a, _, b = part.partition("-")
                    out |= set(range(int(a), int(b or a) + 1))
            return out
        want = set()
        for v in slots.settings()["slots"].values():
            for t in v["times"]:
                start = dt.datetime.fromisoformat(f"2026-12-23T{t}:00+05:30") - dt.timedelta(minutes=reels.settings()["lead_minutes"])
                want.add((start + dt.timedelta(minutes=37)).astimezone(dt.timezone.utc).hour)  # the first check after it
        for f in (".github/workflows/calendar.yml", "timer/worker.js", "timer/wrangler.toml"):
            self.assertLessEqual(want, hours((ROOT / f).read_text()), f)


if __name__ == "__main__":
    unittest.main()
