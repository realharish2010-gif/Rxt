"""Offline tests for the 2026-12-22 growth changes: old-account learning, real trend dates, the hook
contest, lengths and endings, follow-ups, the 70/30 genre turns and spare Reels.
    python -m unittest tests.test_growth
"""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import genres  # noqa: E402
import main  # noqa: E402
import reels  # noqa: E402
import reels3d  # noqa: E402
import reserve  # noqa: E402
import slots  # noqa: E402
from intel import ai, analyze, brief, hits, hooks, learn, past, stats, store, tags, trends_ig  # noqa: E402

NOW = dt.datetime(2026, 12, 22, 14, 0, tzinfo=dt.timezone.utc)


def post(mid, views, genre="hot-take", days=1, source="bot", kind="reel", **k):
    return {"media_id": mid, "kind": kind, "source": source, "genre": genre, "hook": f"hook {mid}", "values": {"1d": views},
            "posted_at": (NOW - dt.timedelta(days=days)).isoformat(), "latest": {"views": views, "reach": views},
            "derived": {}, **k}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.enterContext(mock.patch.object(store, "DIR", self.dir / "intel"))
        self.enterContext(mock.patch.object(store, "now", lambda: NOW))
        self.enterContext(mock.patch.object(past, "reels", lambda: []))
        self.addCleanup(self.tmp.cleanup)


class LearningTest(Base):
    def test_team_posts_stay_out_of_the_bots_numbers(self):
        ps = [post(f"b{i}", 100, days=20 - i) for i in range(6)] + [post(f"t{i}", 5000, days=10 - i, source="instagram app") for i in range(6)]
        ps.append(post("new", 200, days=0))
        analyze.add_lifts(ps)
        self.assertEqual(ps[-1]["lift"]["1d"]["baseline"], 100)
        self.assertFalse([m for m in analyze.leaders(ps, "reel")["best"] if m.startswith("t")])

    def test_old_account_fills_in_until_there_are_enough(self):
        ps = [post("n1", 1000)]
        self.assertIsNone(analyze.add_lifts(ps)[0]["compare_at"])
        with mock.patch.object(past, "reels", lambda: [post(f"o{i}", 150, days=30) for i in range(10)]):
            self.assertGreater(analyze.add_lifts(ps)[0]["score"], 6)

    def test_the_real_archive_loads(self):
        mock.patch.stopall()
        self.doCleanups()
        got = past.reels()
        self.assertGreater(len(got), 25)
        self.assertTrue(all(p["source"] == "bot" and p["compare_at"] in p["lift"] for p in got))

    def test_half_weight_counts_half(self):
        full, half = stats.effect([1.0] * 10, .5), stats.effect([1.0] * 10, .5, weights=[.5] * 10)
        self.assertEqual(half["n"], 10)
        self.assertEqual(half["estimate"], stats.effect([1.0] * 5, .5)["estimate"])
        self.assertLess(half["estimate"], full["estimate"])

    def test_beliefs_mix_both_accounts(self):
        now = analyze.add_lifts([post(f"n{i}", 100 + i, days=9 - i, hook_type="question") for i in range(8)])
        old = [{**p, "old_account": True} for p in analyze.add_lifts([post(f"o{i}", 100, days=40 - i, hook_type="pov") for i in range(8)])
               if p["compare_at"]]
        with mock.patch.object(past, "reels", lambda: old):
            b = learn.build_beliefs({"posts": now})
        self.assertEqual((b["reels_used"], b["old_account_reels"]), (8 + len(old), len(old)))
        self.assertEqual(set(b["beliefs"]["views"]["account"]["hook_type"]), {"question", "pov"})

    def test_labels_from_the_directors_words(self):
        got = tags.from_levers({"hook_type": "question: 'Would you date him?'", "structure": "mini story with a twist",
                                "cta_type": "comment (a red flag you've seen), then follow", "objective": "???"})
        self.assertEqual(got, {"hook_type": "question", "structure": "mini story with a twist", "cta_type": "question to comment"})
        self.assertEqual(tags.from_levers(None), {})

    def test_length_is_never_a_test(self):
        s = learn.build_strategy({"beliefs": {}, "genre_posts": {}, "reels_used": 0}, {"posts": []})
        self.assertNotIn("length_band", {t["lever"] for t in s["tests"]})


class TrendsTest(Base):
    def test_the_day_is_in_the_link(self):
        self.assertEqual(trends_ig.posted_on("https://www.instagram.com/reel/DXFA4y6k7OT/").date().isoformat(), "2026-04-13")
        self.assertIsNone(trends_ig.posted_on("https://example.com/x"))
        self.assertEqual(trends_ig.posted_on(None, "2026-12-01T10:00:00+0000").day, 1)

    def test_old_finds_get_their_real_date_once(self):
        f = {"x": {"evidence": [{"kind": "observed", "date": "2026-12-13T00:00:00+00:00", "url": "https://www.instagram.com/reel/DXFA4y6k7OT/"},
                                {"kind": "reported", "date": "2026-12-13T00:00:00+00:00"}]}}
        self.assertEqual(trends_ig.repair_dates(f), 1)
        self.assertEqual(f["x"]["evidence"][0]["date"][:10], "2026-04-13")
        self.assertEqual(trends_ig.repair_dates(f), 0)
        self.assertEqual(trends_ig.lifecycle({"evidence": f["x"]["evidence"][:1]}), "declining")

    def test_both_kinds_of_accounts_are_read(self):
        s = trends_ig.settings()
        self.assertTrue({"mrbeast", "khaby00", "chennaimemes", "nakkalites"} <= set(s["accounts"]))
        self.assertEqual(len(s["accounts"]), len(set(s["accounts"])))

    def test_new_ideas_come_even_with_old_ones_waiting_and_some_are_local(self):
        items = [{"id": f"o{i}", "format_id": f"o{i}", "status": "new", "score": 9, "created": (NOW - dt.timedelta(days=5, hours=i)).isoformat()} for i in range(6)]
        store.save(trends_ig.OPPS, {"items": items})
        fm = {f"f{i}": {"id": f"f{i}", "name": f"F{i}", "score": 9 - i, "stage": "growing", "evidence": [], "local": i > 2} for i in range(5)}
        idea = {"title": "T", "hooks": ["a", "b", "c"], "script": ["x"], "fits_genres": []}
        with mock.patch.object(trends_ig, "gemini_json", side_effect=lambda p, *a, **k: {f: idea for f in fm}):
            trends_ig.opportunities({"formats": fm, "researched_at": "x"})
        got = store.load(trends_ig.OPPS)["items"]
        new = [o for o in got if o["status"] == "new"]
        self.assertEqual(len(new), 6)
        self.assertEqual({o["format_id"] for o in new if o.get("local")}, {"f3", "f4"})
        self.assertTrue(any(o.get("local") for o in trends_ig.for_genre("hot-take", 2)))


class HookTest(Base):
    def lines(self, n_hits=5, n_flops=8):
        ps = [post(f"h{i}", 900) for i in range(n_hits)] + [post(f"f{i}", 120) for i in range(n_flops)]
        store.save(analyze.FILE, {"posts": ps})

    def judge(self, good):
        def ask(prompt, step, web=False, check=None):
            if step == "hooks":
                return [{"line": f"line {i}", "story": "s", "ending": "e"} for i in range(8)]
            asked = json.loads(prompt.split("Lines: ")[1].split("\nReturn")[0])
            return {k: (90 if v.startswith("hook h") or v == "line 5" else 10) if good else 50 for k, v in asked.items()}
        return mock.patch.object(ai, "claude_json", side_effect=ask)

    def test_a_judge_that_can_tell_picks_the_line(self):
        self.lines()
        with self.judge(True) as ask, mock.patch.object(ai, "claude_ready", lambda: (True, None)):
            c = hooks.contest({"id": "hot-take", "name": "Hot take", "prompt": "p"})
            self.assertEqual(c["winner"]["line"], "line 5")
            self.assertEqual(ask.call_count, 4)  # two test rounds, the writer, the judge
            hooks.contest({"id": "hot-take", "name": "Hot take", "prompt": "p"})
            self.assertEqual(ask.call_count, 6)  # not tested again
        self.assertIn("'line 5'", hooks.prompt_block(c))

    def test_a_judge_that_guesses_is_not_used(self):
        self.lines()
        with self.judge(False), mock.patch.object(ai, "claude_ready", lambda: (True, None)):
            self.assertIsNone(hooks.contest())
        self.assertEqual(store.load(hooks.JUDGE)["auc"], .5)

    def test_it_never_costs_a_reel(self):
        with mock.patch.object(ai, "claude_ready", lambda: (True, None)), mock.patch.object(hooks, "trusted", side_effect=RuntimeError("x")):
            self.assertIsNone(hooks.contest())
        self.assertIsNone(hooks.contest({"id": "who-wins", "name": "", "prompt": ""}))

    def test_rich_for_a_night_writes_its_own_opening(self):
        """Its first contest winner ("He answered to the wrong name. Once.") hid what the story was about."""
        with mock.patch.object(ai, "claude_ready", side_effect=AssertionError("no contest")), mock.patch("builtins.print") as said:
            self.assertIsNone(hooks.contest(genres.load()["rich-for-a-night"]))
        said.assert_not_called()


class LengthAndEndingTest(Base):
    def test_the_switch(self):
        for v, want in (("short", "15 seconds"), ("LONG", "24 seconds"), ("", "24 seconds"), ("junk", "24 seconds")):
            with mock.patch.dict(os.environ, {"REEL_LENGTH": v}):
                self.assertIn(want, reels.length_block("hot-take"))
        self.assertIn("genre brief", reels.length_block("who-wins"))

    def test_the_brief(self):
        g = genres.load()["hot-take"]
        with mock.patch.dict(os.environ, {"REEL_LENGTH": "short"}):
            text = reels3d.brief({"invent": True, "genre": g, "spare": True}, [])
        for want in ("15 seconds", "ENDS ON ITS PUNCHLINE".lower(), "send_to", "THIS REEL IS A SPARE"):
            self.assertIn(want.lower(), text.lower())
        self.assertNotIn("Call to action to end on", text)

    def test_no_genre_asks_for_a_comment_in_the_video(self):
        for g in genres.load().values():
            self.assertNotIn("End by asking", g["prompt"], g["id"])

    def test_the_follow_line_is_always_in_the_caption(self):
        cap = lambda t: reels.caption({"caption": t}, {})
        self.assertIn("Who pays?\nFollow RXT for better financial health\n\n#money #rxt", cap("Who pays?\n\n#money #rxt"))
        self.assertEqual(cap("Follow RXT for the next race\n#a").lower().count("follow rxt"), 1)
        self.assertIn("Who pays?\nFollow RXT", cap("Who pays?"))


class FollowUpAndTurnsTest(Base):
    def test_a_hit_gets_two(self):
        store.save(analyze.FILE, {"posts": [post("hit", 1091, "red-flag-green-flag"), post("no", 300), post("late", 2000, days=6),
                                            post("team", 9000, source="instagram app")]})
        f = hits.follow_up([])
        self.assertEqual((f["media_id"], f["number"]), ("hit", 1))
        self.assertIn("brand-new story", hits.prompt_block(f))
        self.assertEqual(hits.follow_up([{"follow_up_of": "hit"}])["number"], 2)
        self.assertIsNone(hits.follow_up([{"follow_up_of": "hit"}] * 2))

    def test_seven_in_ten(self):
        h = []
        for _ in range(40):
            h.append({"genre_turn": genres.turn(h)})
        self.assertAlmostEqual([x["genre_turn"] for x in h].count("proven") / 40, .7, delta=.05)

    def test_groups(self):
        env = mock.patch.dict(os.environ, {"GENRE": "auto"})
        with env, mock.patch.object(slots, "day_plans", lambda: {}), mock.patch.object(hits, "proven", lambda: ["hot-take", "plot-twist"]):
            h = [{"reel_genre": "hot-take", "genre_turn": "proven"}]
            g, _ = genres.pick("midday", "2026-12-23", h)
            self.assertEqual((g["id"], g["turn"]), ("plot-twist", "proven"))
            g, _ = genres.pick("midday", "2026-12-23", h * 3)
            self.assertEqual(g["turn"], "experiment")
            self.assertNotIn(g["id"], ("hot-take", "plot-twist"))


class MakeReelTest(Base):
    """main.make_reel with everything expensive faked: what gets decided and logged."""

    def run_it(self, history=(), spare=False, made=True, slot="midday"):
        self.latest, self.hist = self.dir / "latest.json", self.dir / "history.json"
        seen = {}

        def build(h, chosen, ask, outdir, remake=None):
            seen.update(chosen)
            if not made:
                return None
            outdir.mkdir(parents=True, exist_ok=True)
            return ({"topic": "T", "caption": "c", "scenes": [{"say": "Win"}]}, {"cover_ms": 1, "engine": "blender"}, {})
        contest = {"winner": {"line": "WIN", "mark": 88, "story": "", "ending": ""}, "reserves": [], "of": 9}
        chosen = {**{d: None for d in main.learning.DIMENSIONS}, "angle": "educational"}
        with mock.patch.object(main, "POSTS", self.dir), mock.patch.object(main, "LATEST", self.latest), \
                mock.patch.object(main, "HISTORY", self.hist), mock.patch.object(reels, "build", build), \
                mock.patch.object(reels, "can_make", lambda: True), mock.patch.object(hooks, "contest", lambda *a: contest), \
                mock.patch.object(slots, "day_plans", lambda: {"from": {"2026-12-01": {"midday": {"format": "reel"}, "morning": {"format": "carousel"}}}}), \
                mock.patch.dict(os.environ, {"GENRE": "", "FORMAT": "", "RESTYLE": "", "GITHUB_RUN_ID": "7"}):
            return main.make_reel(list(history), chosen, {}, slot, "13:00", "2026-12-23", spare=spare), seen

    def test_a_follow_up_goes_first_and_is_logged(self):
        store.save(analyze.FILE, {"posts": [post("hit", 1091, "red-flag-green-flag")]})
        ok, seen = self.run_it()
        self.assertTrue(ok)
        p = json.loads(self.latest.read_text())
        self.assertEqual((p["follow_up_of"], p["reel_genre"], p["reel_length"], p["hook_mark"]), ("hit", "red-flag-green-flag", "long", 88))
        self.assertNotIn("genre_turn", p)

    def test_a_spare_touches_nothing_and_is_no_follow_up(self):
        store.save(analyze.FILE, {"posts": [post("hit", 1091, "red-flag-green-flag")]})
        got, seen = self.run_it(spare=True, slot="")
        self.assertFalse(self.latest.exists() or self.hist.exists())
        self.assertTrue(got["post"]["spare"] and seen["spare"])
        self.assertIsNone(seen["follow_up"])
        self.assertEqual(got["post"]["run_id"], "7")

    def test_three_answers(self):
        self.assertIs(self.run_it(made=False)[0], False)
        self.assertIsNone(self.run_it(slot="morning")[0])


class ReserveTest(Base):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(reserve, "FILE", self.dir / "reserve.json"))
        self.enterContext(mock.patch.object(main, "LATEST", self.dir / "latest.json"))
        self.enterContext(mock.patch.object(main, "HISTORY", self.dir / "history.json"))

    def item(self, n, days):
        return {"id": f"s{n}", "made_at": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat(),
                "post": {"folder": f"s{n}", "topic": f"T{n}", "run_id": str(n), "posted": False, "format": "reel"},
                "history": {"topic": f"T{n}", "format": "reel", "reel_genre": "hot-take"}}

    def test_the_oldest_good_one_is_used(self):
        reserve._save([self.item(1, 2), self.item(2, 9), self.item(3, 26)])
        self.assertEqual(len(reserve.waiting()), 2)
        h = []
        self.assertTrue(reserve.use(h, "evening", "20:00", "2026-12-23"))
        p = json.loads(main.LATEST.read_text())
        self.assertEqual((p["folder"], p["slot"], p["local_day"], p["run_id"]), ("s2", "evening", "2026-12-23", "2"))
        self.assertEqual((h[0]["slot"], h[0]["local_day"]), ("evening", "2026-12-23"))
        self.assertEqual([x["id"] for x in reserve.load()], ["s1"])
        with mock.patch.object(reserve, "_video_there", lambda i: False):
            self.assertFalse(reserve.use(h, "evening", "20:00", "2026-12-24"))
        self.assertEqual(reserve.load(), [])

    def test_when_one_is_made(self):
        import claude_limit
        night, noon = NOW.replace(hour=20), NOW.replace(hour=7)
        with mock.patch.object(claude_limit, "blocked_until", lambda *a: None), mock.patch.object(reels3d, "week_spend", lambda *a: 10), \
                mock.patch.object(reels3d, "usage_log", lambda: []):
            self.assertTrue(reserve.need(night)[0])
            self.assertFalse(reserve.need(noon)[0])
            after_health = NOW.replace(hour=17, minute=28)  # 22:58 India time, right after the daily health check
            self.assertTrue(reserve.need(after_health)[0])
            self.assertTrue(reserve.need(noon, manual=True)[0])
            almost = reels.settings()["claude_weekly_budget_usd"] * .92  # past the spares' 90% share, whatever the budget is
            with mock.patch.object(reels3d, "week_spend", lambda *a: almost):
                self.assertFalse(reserve.need(night)[0])
            with mock.patch.object(reels3d, "usage_log", lambda: [{"at": (night - dt.timedelta(hours=1)).isoformat(), "for": "spare"}]):
                self.assertFalse(reserve.need(night)[0])
            with mock.patch.object(claude_limit, "blocked_until", lambda *a: night):
                self.assertFalse(reserve.need(night)[0])

    def test_save_lands_on_a_main_that_moved_on(self):
        git = lambda *a, cwd: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True)
        up, bot, other = self.dir / "up.git", self.dir / "bot", self.dir / "other"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(up)], check=True)
        git("clone", "-q", str(up), str(other), cwd=self.dir)
        (other / "claude_usage.json").write_text('[{"at": "1"}]')
        (other / "posts").mkdir()
        (other / "posts" / "keep").write_text("")
        git("add", "-A", cwd=other), git("commit", "-qm", "a", cwd=other), git("push", "-q", "origin", "HEAD:main", cwd=other)
        git("clone", "-q", str(up), str(bot), cwd=self.dir)
        git("config", "user.name", "t", cwd=bot), git("config", "user.email", "t@t", cwd=bot)
        (other / "claude_usage.json").write_text('[{"at": "1"}, {"at": "2"}]')
        git("commit", "-qam", "b", cwd=other), git("push", "-q", "origin", "HEAD:main", cwd=other)
        folder = "2026-12-22_200000"
        (bot / "posts" / folder).mkdir(parents=True)
        (bot / "posts" / folder / "meta.json").write_text("{}")
        (bot / "claude_usage.json").write_text('[{"at": "1"}, {"at": "3", "for": "spare"}]')
        tmp = self.dir / "runner"
        (tmp / "rxt-spare").mkdir(parents=True)
        entry = {**self.item(1, 0), "id": folder}
        entry["post"]["folder"] = folder
        (tmp / "rxt-spare" / "entry.json").write_text(json.dumps(entry))
        with mock.patch.object(reserve, "ROOT", bot), mock.patch.object(reserve, "FILE", bot / "queue" / "reserve.json"), \
                mock.patch.dict(os.environ, {"RUNNER_TEMP": str(tmp), "GITHUB_REF_NAME": "main"}):
            reserve.save()
        git("pull", "-q", "origin", "main", cwd=other)
        self.assertEqual([x["at"] for x in json.loads((other / "claude_usage.json").read_text())], ["1", "2", "3"])
        self.assertEqual(json.loads((other / "queue" / "reserve.json").read_text())[0]["id"], folder)
        self.assertTrue((other / "posts" / folder / "meta.json").exists())


class BriefTest(Base):
    def test_exact_labels_and_no_hook_test_when_the_hook_is_chosen(self):
        store.save(learn.STRATEGY, {"tests": [{"lever": "hook_type", "option": "pov", "reels_so_far": 0},
                                              {"lever": "cta_type", "option": "save", "reels_so_far": 0}]})
        text = brief.block("hot-take", 0, hook_chosen=True)
        self.assertIn("never in the video) = save", text)
        self.assertIn("hook_type: question | ", text)
        self.assertNotIn("THIS REEL'S TEST", brief.block("hot-take", 0, follow_up=True))


if __name__ == "__main__":
    unittest.main()
