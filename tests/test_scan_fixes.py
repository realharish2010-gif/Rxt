"""Fixes from the whole-repo scan (2026-12-22): each class names the bug it guards."""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import learning  # noqa: E402
import main  # noqa: E402
import queued  # noqa: E402
import reels  # noqa: E402
import reels3d  # noqa: E402
import reels_blender  # noqa: E402
import slots  # noqa: E402
import trends  # noqa: E402
import weekly  # noqa: E402
from intel import collect, content, store, tags, trends_ig  # noqa: E402

REFUSED = 'Instagram upload error: {"debug_info":{"retriable":false,"type":"ProcessingFailedError"}}'


class RefusedReelTest(unittest.TestCase):
    """Bug 1: the smaller copy of a refused Reel must fit Instagram's limits, or a smaller one is tried."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.video = root / "posts" / "f" / "reel.mp4"
        self.video.parent.mkdir(parents=True)
        self.video.write_bytes(b"original")
        p = mock.patch.object(reels, "ROOT", root)
        p.start()
        self.addCleanup(p.stop)
        self.sources, self.rates = [], []

    def shrink(self, video, source, bps):
        self.sources.append(source.read_bytes())
        self.rates.append(bps)
        video.write_bytes(b"small")
        return True

    def publish(self, answers, shrink=None):
        with mock.patch.object(reels, "_publish_once", side_effect=answers) as once, \
                mock.patch.object(reels, "shrink", side_effect=shrink or self.shrink):
            try:
                return reels.publish({"folder": "f"}, "g", "t", "u"), once.call_count
            except SystemExit as e:
                return str(e.code), once.call_count

    def test_accepted_reel_stays_at_full_quality(self):
        self.assertEqual(self.publish(["id1"]), ("id1", 1))
        self.assertEqual(self.video.read_bytes(), b"original")
        self.assertEqual(self.rates, [])

    def test_two_smaller_copies_both_made_from_the_original(self):
        got = self.publish([SystemExit(REFUSED), SystemExit(REFUSED), "id3"])
        self.assertEqual(got, ("id3", 3))
        self.assertEqual(self.sources, [b"original", b"original"])
        self.assertEqual(self.rates, list(reels.FIT_BPS))
        self.assertGreater(self.rates[0], self.rates[1])

    def test_gives_up_after_the_second_copy(self):
        self.assertEqual(self.publish([SystemExit(REFUSED)] * 3), (REFUSED, 3))

    def test_other_errors_are_not_resent(self):
        self.assertEqual(self.publish([SystemExit("Instagram error: bad token")]), ("Instagram error: bad token", 1))
        self.assertEqual(self.rates, [])

    def test_no_ffmpeg_keeps_instagrams_own_error(self):
        self.assertEqual(self.publish([SystemExit(REFUSED)], shrink=lambda *a: False), (REFUSED, 1))

    def test_busiest_second_fits_the_limit(self):
        # a full buffer spent on top of one second at the cap is the worst the encoder may do
        seen = []

        def run(cmd, **kw):
            seen.append(cmd)
            if cmd[0] == "ffmpeg":
                pathlib.Path(cmd[-1]).write_bytes(b"s")
            return mock.Mock(stdout="30.0\n")
        for bps in reels.FIT_BPS:
            with mock.patch("subprocess.run", side_effect=run), mock.patch.object(reels, "_have_ffmpeg", return_value=True):
                self.assertTrue(reels.shrink(self.video, self.video, bps))
            cmd = seen[-1]
            rate, buf = (int(cmd[cmd.index(k) + 1]) for k in ("-maxrate", "-bufsize"))
            self.assertLess(rate + buf, 25e6)

    def test_ffmpeg_is_installed_only_on_github(self):
        with mock.patch("shutil.which", return_value=None), mock.patch("subprocess.run") as run:
            with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": ""}):
                self.assertFalse(reels._have_ffmpeg())
            run.assert_not_called()
            with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
                self.assertFalse(reels._have_ffmpeg())  # still missing after the try
            self.assertIn("ffmpeg", run.call_args[0][0])


class ClaudeTimeoutTest(unittest.TestCase):
    """Bug 4: a Claude session stopped at its time limit counts in the budget and leaves nothing running."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.usage = pathlib.Path(self.tmp.name) / "claude_usage.json"
        p = mock.patch.object(reels3d, "USAGE", self.usage)
        p.start()
        self.addCleanup(p.stop)

    def test_time_out_is_counted_and_its_children_are_stopped(self):
        pid = pathlib.Path(self.tmp.name) / "pid"
        code = ("import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], "
                "start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
                f"open({str(pid)!r}, 'w').write(str(p.pid)); time.sleep(60)")
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])  # not the session's
        try:
            self.assertIsNone(reels3d.run_claude([sys.executable, "-c", code], dict(os.environ), 3, "opus"))
            child = pathlib.Path("/proc") / pid.read_text()
            time.sleep(.2)
            self.assertTrue(not child.exists() or "\nState:\tZ" in (child / "status").read_text())
            self.assertIsNone(other.poll())
        finally:
            other.kill()
            other.wait()
        row = json.loads(self.usage.read_text())[-1]
        self.assertEqual((row["error"], row["estimated"], row["model"]), ("timed_out", True, "opus"))
        self.assertGreater(row["cost_usd"], 0)

    def test_estimate_uses_the_same_models_usual_cost(self):
        rows = [{"model": "opus", "cost_usd": c, "seconds": 600} for c in (1, 2, 3)]
        rows += [{"model": "sonnet", "cost_usd": 9, "seconds": 600}, {"model": "opus", "cost_usd": 0, "seconds": 1},
                 {"model": "opus", "cost_usd": 50, "seconds": 600, "estimated": True}]
        self.usage.write_text(json.dumps(rows))
        reels3d.log_timeout("opus", 1200)
        row = json.loads(self.usage.read_text())[-1]
        self.assertAlmostEqual(row["cost_usd"], 4.0)
        self.assertGreaterEqual(reels3d.week_spend(), 4.0)  # the budget sees it

    def test_a_finished_session_is_returned_as_before(self):
        r = reels3d.run_claude([sys.executable, "-c", "print('hi')"], dict(os.environ), 30, "opus")
        self.assertEqual(r.stdout.strip(), "hi")
        self.assertFalse(self.usage.exists())


class AfterMidnightTest(unittest.TestCase):
    """Bug 5: a post that goes out after midnight counts for its own day, so today's slot still runs."""

    PLAN = {"midday": {"format": "reel", "type": "auto"}, "evening": {"format": "reel", "type": "auto"}}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = pathlib.Path(self.tmp.name)
        self.log, self.latest = d / "published.json", d / "latest.json"
        self.now = dt.datetime(2026, 12, 22, 0, 10, tzinfo=slots.tz())
        (d / "days.json").write_text(json.dumps({"from": {"2026-12-01": self.PLAN}}))
        for p in (mock.patch.object(main, "PUBLISHED", self.log), mock.patch.object(slots, "PUBLISHED", self.log),
                  mock.patch.object(main, "LATEST", self.latest), mock.patch.object(slots, "LATEST", self.latest),
                  mock.patch.object(slots, "DAYS", d / "days.json"),
                  mock.patch.object(slots, "local_now", lambda: self.now),
                  mock.patch.object(slots, "local_day", lambda: self.now.date().isoformat()),
                  mock.patch.object(slots, "plan_time", lambda slot, day: ({"midday": "12:00", "evening": "19:00"}[slot], "test")),
                  mock.patch.object(slots, "lead_minutes", lambda *a: 0),
                  mock.patch.object(main, "marked_by_hand", return_value=False),
                  mock.patch.object(main, "find_live_post", return_value=None),
                  mock.patch.object(main, "send_to_instagram", return_value="m1"),
                  mock.patch.dict(os.environ, {"IG_USER_ID": "u", "IG_TOKEN": "t", "FORCE_PUBLISH": "", "TIMER": "",
                                               "PUBLISH_FOLDER": "", "GITHUB_EVENT_NAME": "workflow_dispatch",
                                               "GITHUB_OUTPUT": str(d / "out")})):
            p.start()
            self.addCleanup(p.stop)

    def entry(self, day, slot, at):
        return {"day": day, "local_day": day, "slot": slot, "topic": "t", "media_id": slot + day, "at": at}

    def draft(self, day="2026-12-21", slot="evening"):
        self.latest.write_text(json.dumps({"posted": False, "folder": "f", "day": day, "local_day": day, "slot": slot,
                                           "topic": "t", "caption": "c", "format": "reel"}))

    def publish(self, *before):
        self.log.write_text(json.dumps(list(before)))
        main.publish()
        return json.loads(self.log.read_text())[len(before):]

    def test_late_evening_post_leaves_todays_evening_free(self):
        self.draft()
        self.assertEqual([p["local_day"] for p in self.publish()], ["2026-12-21"])
        evening = dt.datetime(2026, 12, 22, 19, 5, tzinfo=slots.tz())
        with mock.patch.object(slots, "last_post_at", return_value=self.now):  # the log holds this test's real clock
            self.assertEqual(slots.due(evening)[0], "evening")

    def test_yesterdays_slot_is_not_posted_twice(self):
        self.draft()
        self.assertEqual(self.publish(self.entry("2026-12-21", "evening", "2026-12-21T14:00:00+00:00")), [])

    def test_daily_limit_counts_the_posts_own_day_and_today(self):
        most = slots.settings()["max_per_day"]
        for day in ("2026-12-21", "2026-12-22"):
            self.draft()
            full = [self.entry(day, f"x{i}", "2026-12-21T06:00:00+00:00") for i in range(most)]
            self.assertEqual(self.publish(*full), [], day)
            self.assertEqual(len(self.publish(*full[1:])), 1, day)

    def test_older_draft_counts_for_today(self):
        self.draft(day="2026-12-18")
        self.assertEqual([p["local_day"] for p in self.publish()], ["2026-12-22"])

    def test_gap_is_kept_after_a_post_that_counts_for_yesterday(self):
        self.log.write_text(json.dumps([self.entry("2026-12-21", "evening", "2026-12-22T06:00:00+00:00")]))  # 11:30
        slot, _, why = slots.due(dt.datetime(2026, 12, 22, 12, 30, tzinfo=slots.tz()))
        self.assertIsNone(slot)
        self.assertIn("gap", why)
        self.assertEqual(slots.due(dt.datetime(2026, 12, 22, 14, 1, tzinfo=slots.tz()))[0], "midday")

    def test_weekly_recap_puts_it_in_the_week_and_slot_it_was_made_for(self):
        # Sunday's evening Reel, on Instagram at 00:10 on Monday
        late = {**self.entry("2026-12-20", "evening", "2026-12-20T18:40:00+00:00"), "media_id": "m"}
        media = [{"id": "m", "media_type": "VIDEO", "timestamp": "2026-12-20T18:40:00+0000", "caption": "c"}]
        with mock.patch.object(weekly.learning, "graph_get", return_value={"data": media}), \
                mock.patch.object(weekly.learning, "fetch_metrics", return_value={}), \
                mock.patch.object(weekly.learning, "load_store", return_value={}):
            week = weekly.week_posts(dt.date(2026, 12, 14), dt.date(2026, 12, 20), [late], [])
            after = weekly.week_posts(dt.date(2026, 12, 21), dt.date(2026, 12, 27), [late], [])
        self.assertEqual([(p["local_day"], p["slot"]) for p in week], [("2026-12-20", "evening")])
        self.assertEqual(after, [])


class AccountViewsTest(unittest.TestCase):
    """Bug 6: Instagram splits account views by follow_type, not follower_type."""

    def test_views_are_asked_with_the_breakdown_instagram_has(self):
        asked = []

        def graph(path, **p):
            asked.append((p.get("metric"), p.get("breakdown")))
            if not path.endswith("/insights"):
                return {"followers_count": 7}
            return {"data": [{"name": p["metric"], "total_value": {"value": 50, "breakdowns": [{"results": [
                {"dimension_values": ["FOLLOWER"], "value": 5}, {"dimension_values": ["NON_FOLLOWER"], "value": 45}]}]}}]}
        acct = {}
        with mock.patch.object(learning, "graph_get", side_effect=graph), mock.patch.dict(os.environ, {"IG_USER_ID": "u"}):
            collect.collect_account(acct, collect.Budget(10))
        self.assertIn(("views", "follow_type"), asked)
        day = next(iter(acct["days"].values()))
        self.assertEqual((day["views"], day["views_follower"], day["views_non_follower"]), (50, 5, 45))


class TaggingTriesTest(unittest.TestCase):
    """Bug 7: a failed AI call must not use up a post's two tries at getting its labels."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(store, "DIR", pathlib.Path(self.tmp.name))
        p.start()
        self.addCleanup(p.stop)
        # "tag_tries": the old counter, used up by two failed calls
        store.save(content.FILE, {"posts": {"a": {"hook": "Why?", "tag_tries": 2}}})
        self.good = {"a": {d: opts[0] for d, opts in tags.TAXONOMY.items()}}

    def post(self):
        return store.load(content.FILE)["posts"]["a"]

    def test_failed_calls_never_give_up_on_a_post(self):
        for _ in range(3):
            tags.run(ask=mock.Mock(side_effect=RuntimeError("503 busy")))
        self.assertEqual(self.post().get("tag_answers", 0), 0)
        tags.run(ask=lambda p, c: self.good)
        self.assertEqual(self.post()["tags"], self.good["a"])

    def test_useless_answers_still_stop_after_two(self):
        ask = mock.Mock(return_value={"a": {}})
        for _ in range(3):
            tags.run(ask=ask)
        self.assertEqual(ask.call_count, 2)

    def test_a_failed_call_is_retried_after_six_hours_not_every_hour(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "k"}), \
                mock.patch.object(main, "gemini_json", side_effect=RuntimeError("503")) as ask:
            tags.run()
            tags.run()
            self.assertEqual(ask.call_count, 1)
            f = store.load("freshness.json")
            f["sources"]["tagging"]["last_try"] = store.iso(store.now() - dt.timedelta(hours=7))
            store.save("freshness.json", f)
            tags.run()
            self.assertEqual(ask.call_count, 2)

    def test_the_learning_store_counts_answers_too(self):
        posts = {"a": {"caption": "c", "tag_tries": 2}}
        for _ in range(3):
            learning.tag_missing(posts, mock.Mock(side_effect=RuntimeError("503")))
        self.assertEqual(posts["a"].get("tag_answers", 0), 0)
        ask = mock.Mock(return_value={})
        for _ in range(3):
            learning.tag_missing(posts, ask)
        self.assertEqual(ask.call_count, 2)


class SceneSecretsTest(unittest.TestCase):
    """Bug 14: the music key stays out of the scene code's reach, like every other key."""

    def test_music_key_is_hidden(self):
        with mock.patch.object(reels_blender, "style_of", return_value={"id": "x", "dir": pathlib.Path("/none")}), \
                mock.patch("styles.helpers_for", return_value=[]), \
                mock.patch.dict(os.environ, {"MUSIC_KEY": "k", "KEEP_ME": "1"}):
            env = reels_blender.scene_env("f")
        self.assertNotIn("MUSIC_KEY", env)
        self.assertEqual(env["KEEP_ME"], "1")


class QueuePruneTest(unittest.TestCase):
    """Bug 17: a broken queue.json must never lead to waiting uploads being deleted."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = pathlib.Path(self.tmp.name)
        self.queue, self.media = root / "queue" / "queue.json", root / "queue" / "media"
        for name in ("waiting", "gone"):
            (self.media / name).mkdir(parents=True)
        for k, v in {"ROOT": root, "QUEUE": self.queue, "MEDIA": self.media, "USED": root / "queue" / "used.json"}.items():
            p = mock.patch.object(queued, k, v)
            p.start()
            self.addCleanup(p.stop)

    def left(self):
        queued.prune("2026-12-22")
        return sorted(d.name for d in self.media.iterdir())

    def test_unreadable_list_deletes_nothing(self):
        for text in ('[{"id": "waiting"},', "", "{}"):
            self.queue.write_text(text)
            self.assertEqual(self.left(), ["gone", "waiting"], text)
        self.queue.unlink()
        self.assertEqual(self.left(), ["gone", "waiting"])

    def test_good_list_still_clears_what_is_no_longer_queued(self):
        self.queue.write_text(json.dumps([{"id": "waiting", "kind": "reel"}]))
        self.assertEqual(self.left(), ["waiting"])


class RefusedQueuedPostTest(unittest.TestCase):
    """Bug 18: our own queued Reel that Instagram refused is not put back to be refused again every day."""

    class Stop(Exception):
        pass

    def generate_after(self, blocked):
        with tempfile.TemporaryDirectory() as d:
            latest = pathlib.Path(d) / "latest.json"
            latest.write_text(json.dumps({"posted": False, "topic": "t", "queued": "q1", "slot": "midday",
                                          "local_day": "2026-12-01", **({"blocked": blocked} if blocked else {})}))
            history = mock.Mock()
            history.exists.side_effect = self.Stop  # the next thing generate() does: stop there
            with mock.patch.object(main, "LATEST", latest), mock.patch.object(main, "HISTORY", history), \
                    mock.patch.object(queued, "mark_failed") as failed, mock.patch.object(queued, "put_back") as back:
                self.assertRaises(self.Stop, main.generate)
        return failed.call_count, back.call_count

    def test_refused_file_is_marked_failed(self):
        self.assertEqual(self.generate_after({"at": "x", "error": "e", "refused": True}), (1, 0))

    def test_other_unposted_queued_posts_go_back_in_the_queue(self):
        self.assertEqual(self.generate_after(None), (0, 1))
        self.assertEqual(self.generate_after({"at": "x", "error": "Action is blocked"}), (0, 1))

    def test_a_refusal_is_noted_on_the_draft(self):
        with tempfile.TemporaryDirectory() as d:
            latest = pathlib.Path(d) / "latest.json"
            latest.write_text(json.dumps({"posted": False, "folder": "f", "caption": "c", "topic": "t", "format": "reel"}))
            with mock.patch.object(main, "LATEST", latest), mock.patch.object(main, "marked_by_hand", return_value=False), \
                    mock.patch.object(main, "find_live_post", return_value=None), mock.patch.object(main.time, "sleep"), \
                    mock.patch.object(main, "send_to_instagram", side_effect=SystemExit(REFUSED)), \
                    mock.patch.dict(os.environ, {"IG_USER_ID": "u", "FORCE_PUBLISH": "true", "PUBLISH_FOLDER": ""}):
                self.assertRaises(SystemExit, main.publish)
            self.assertTrue(json.loads(latest.read_text())["blocked"]["refused"])


class WeeklyAfterSwitchTest(unittest.TestCase):
    """Bug 20: the recap after an account switch leaves out the old account's posts and slots."""

    def test_old_account_is_not_counted(self):
        def e(day, slot, **k):
            return {"day": day, "local_day": day, "slot": slot, "topic": k.pop("topic", "t"), "angle": "educational",
                    "at": f"{day}T08:00:00+00:00", **k}
        log = [e("2026-12-18", "midday", old_account="@old", topic="old post"), e("2026-12-18", "evening"),
               e("2026-12-19", "midday")]
        history = [{"local_day": "2026-12-01", "slot": "midday"}]
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "history.json").write_text(json.dumps(history))
            with mock.patch.object(weekly, "ROOT", root), mock.patch.object(weekly, "STATE", root / "state.json"), \
                    mock.patch.object(slots, "published_log", return_value=log), \
                    mock.patch.object(slots, "day_slots", return_value=["midday", "evening"]), \
                    mock.patch.object(weekly, "leaning", return_value=[]), \
                    mock.patch.object(weekly.learning, "load_store", return_value={}), \
                    mock.patch.dict(os.environ, {"IG_TOKEN": "", "IG_USER_ID": "", "GITHUB_TOKEN": ""}):
                _, text, week = weekly.build(dt.date(2026, 12, 14), dt.date(2026, 12, 20))
        self.assertEqual(week["posts"], 2)
        self.assertNotIn("old post", text)
        self.assertIn("**3 slots had no post:** 19 Dec evening, 20 Dec midday, 20 Dec evening", text)


class NoAnswerTest(unittest.TestCase):
    """Bug 24: when Instagram gives no answer, the run keeps what it read and carries on, token unseen."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)
        self.error = requests.ConnectTimeout("https://graph/x?access_token=SECRET")
        for p in (mock.patch.dict(os.environ, {"IG_USER_ID": "u", "IG_TOKEN": "SECRET"}),
                  mock.patch.object(learning, "graph_get", side_effect=self.error),
                  mock.patch.object(learning, "DIR", self.dir), mock.patch.object(learning, "STORE", self.dir / "posts.json"),
                  mock.patch.object(store, "DIR", self.dir / "intel"),
                  mock.patch.object(content, "sync", return_value={"posts": {"a": {"hook": "h"}}})):
            p.start()
            self.addCleanup(p.stop)

    def test_learning_still_saves_and_reports(self):
        with mock.patch.object(learning, "write_report") as report:
            learning.sync()
        self.assertTrue((self.dir / "posts.json").exists())
        self.assertIn("ConnectTimeout", report.call_args[0][1])
        self.assertNotIn("SECRET", report.call_args[0][1])

    def test_collection_saves_what_it_has(self):
        collect.run()
        self.assertEqual(store.load(content.FILE)["posts"]["a"]["hook"], "h")
        note = json.dumps(store.load("freshness.json"))
        self.assertIn("ConnectTimeout", note)
        self.assertNotIn("SECRET", note)


class AlreadyLiveTest(unittest.TestCase):
    """Bug 25: a rerun or a lost connection must not put the same post up twice."""

    def publish(self, live, send, attempt="1"):
        with tempfile.TemporaryDirectory() as d:
            latest, log = pathlib.Path(d) / "latest.json", pathlib.Path(d) / "published.json"
            latest.write_text(json.dumps({"posted": False, "folder": "f", "caption": "c", "topic": "t", "day": "2026-12-22",
                                          "run_id": "7"}))
            env = {"IG_USER_ID": "u", "FORCE_PUBLISH": "true", "PUBLISH_FOLDER": "", "GITHUB_RUN_ID": "7",
                   "GITHUB_RUN_ATTEMPT": attempt, "GITHUB_OUTPUT": ""}
            with mock.patch.object(main, "LATEST", latest), mock.patch.object(main, "PUBLISHED", log), \
                    mock.patch.object(slots, "PUBLISHED", log), mock.patch.object(main, "marked_by_hand", return_value=False), \
                    mock.patch.object(main, "find_live_post", side_effect=live), mock.patch.object(main.time, "sleep"), \
                    mock.patch.object(main, "send_to_instagram", side_effect=send) as sent, mock.patch.dict(os.environ, env):
                try:
                    main.publish()
                    error = None
                except SystemExit as e:
                    error = str(e.code)
            return sent.call_count, json.loads(latest.read_text())["posted"], error

    def test_rerun_finds_the_post_that_is_already_up(self):
        self.assertEqual(self.publish(["m1"], ["m2"], attempt="2"), (0, True, None))

    def test_first_attempt_does_not_look(self):
        self.assertEqual(self.publish(AssertionError("asked"), ["m2"]), (1, True, None))

    def test_lost_connection_is_checked_then_reported_without_the_token(self):
        lost = requests.ReadTimeout("https://graph/x?access_token=SECRET")
        self.assertEqual(self.publish(["m1"], lost), (1, True, None))
        sent, posted, error = self.publish([None], lost)
        self.assertEqual((sent, posted), (1, False))
        self.assertIn("ReadTimeout", error)
        self.assertNotIn("SECRET", error)


class TrendWebRetryTest(unittest.TestCase):
    """Bug 16: a failed web search is tried again after 12 hours, not counted as done for 3 days."""

    def test_failed_search_is_retried_sooner_and_a_good_one_is_not(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(store, "DIR", pathlib.Path(d)), \
                mock.patch.object(trends_ig, "opportunities"), mock.patch.object(trends_ig, "score_formats", return_value={}), \
                mock.patch.dict(os.environ, {"IG_TOKEN": "", "IG_USER_ID": "", "GEMINI_API_KEY": "k"}), \
                mock.patch.object(trends_ig, "research_reported", side_effect=RuntimeError("no web")) as web:
            def ago(hours):
                cat = store.load(trends_ig.FORMATS)
                cat["researched_at"] = store.iso(store.now() - dt.timedelta(hours=hours))
                store.save(trends_ig.FORMATS, cat)
                store.save(trends_ig.OPPS, {"generated_for": cat["researched_at"]})
            trends_ig.refresh()
            self.assertEqual(web.call_count, 1)
            ago(11)
            trends_ig.refresh()
            self.assertEqual(web.call_count, 1)
            ago(13)
            web.side_effect = None
            web.return_value = ([], [])
            trends_ig.refresh()
            self.assertEqual(web.call_count, 3)  # the worldwide search, then the one for Tamil Nadu
            ago(13)
            trends_ig.refresh()
            self.assertEqual(web.call_count, 3)  # it worked: back to every 3 days


class ReelLabelsTest(unittest.TestCase):
    """Inefficiency 2: the carousel loop no longer asks for labels on Reels, which nothing reads."""

    def test_only_other_posts_are_asked_about(self):
        ask = mock.Mock(return_value={})
        posts = {"r1": {"format": "reel", "caption": "c"}, "c1": {"format": "carousel", "caption": "c"}}
        learning.tag_missing(posts, ask)
        self.assertNotIn("r1", ask.call_args[0][0])
        self.assertIn("c1", ask.call_args[0][0])
        ask.reset_mock()
        learning.tag_missing({"r1": posts["r1"]}, ask)
        ask.assert_not_called()


class ReelSlotTrendsTest(unittest.TestCase):
    """Inefficiency 3: Reel slots skip the news step also when the saved trends are old; a carousel
    fallback then refreshes them first, so it is planned exactly as before."""

    class Stop(Exception):
        pass

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = pathlib.Path(self.tmp.name)
        self.store = d / "trends.json"
        old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=60)).isoformat()
        self.old = {"updated": old, "picks": [{"id": "p"}], "patterns": {"updated": old, "notes": ["n"]}}
        self.store.write_text(json.dumps(self.old))
        for p in (mock.patch.object(trends, "STORE", self.store), mock.patch.object(trends, "DIR", d),
                  mock.patch.dict(os.environ, {"FORMAT": "reel", "SLOT": "evening", "TEMPLATE": "", "RESTYLE": "",
                                               "OPPORTUNITY": "", "GEMINI_API_KEY": "", "IG_TOKEN": "t", "IG_USER_ID": "u"})):
            p.start()
            self.addCleanup(p.stop)

    def test_reel_slot_only_refreshes_the_similar_accounts(self):
        with mock.patch.object(main, "already_made", return_value=False), mock.patch.object(main, "queued_due", return_value=None), \
                mock.patch.object(trends, "collect_candidates") as news, mock.patch.object(trends, "competitor_posts", return_value=[]) as ig:
            main.main("trends")
            main.main("trends")
        news.assert_not_called()
        self.assertEqual(ig.call_count, 1)  # at most once in 36 hours, as when both were refreshed together
        now = json.loads(self.store.read_text())
        self.assertEqual((now["updated"], now["picks"]), (self.old["updated"], self.old["picks"]))
        self.assertEqual(trends.current(), {})

    def generate(self, reel_made, fmt="reel"):
        plans = []

        def fresh():
            self.store.write_text(json.dumps({**self.old, "updated": dt.datetime.now(dt.timezone.utc).isoformat()}))
            return True
        nothing = mock.Mock(**{"exists.return_value": False})
        with mock.patch.dict(os.environ, {"FORMAT": fmt}), mock.patch.object(main, "LATEST", nothing), \
                mock.patch.object(main, "HISTORY", nothing), mock.patch.object(main, "already_made", return_value=False), \
                mock.patch.object(main, "post_queued", return_value=False), \
                mock.patch.object(learning, "plan", side_effect=lambda h, t, e, info, **k: (plans.append(bool(info)) or {}, {})), \
                mock.patch.object(main, "make_reel", return_value=reel_made), \
                mock.patch.object(main, "write_carousel", side_effect=self.Stop), \
                mock.patch.object(main, "refresh_trends_now", side_effect=fresh) as refreshed:
            try:
                main.generate()
            except self.Stop:
                pass
        return plans, refreshed.call_count

    def test_a_reel_needs_no_refresh(self):
        self.assertEqual(self.generate(True), ([False], 0))

    def test_a_carousel_fallback_is_planned_with_fresh_trends(self):
        self.assertEqual(self.generate(False), ([False, True], 1))

    def test_a_carousel_slot_is_not_refreshed_twice(self):
        self.assertEqual(self.generate(False, fmt="carousel"), ([False], 0))


if __name__ == "__main__":
    unittest.main()
