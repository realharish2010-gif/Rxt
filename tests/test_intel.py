"""Offline tests for the intelligence layer: Instagram is faked, files go to a temp folder.
    python -m unittest tests.test_intel
"""
import datetime as dt
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import learning  # noqa: E402
from intel import ai, analyze, collect, content, learn, stats, store, trends_ig  # noqa: E402

NOW = dt.datetime(2026, 12, 13, 6, 0, tzinfo=dt.timezone.utc)


def ts(hours_ago):
    return (NOW - dt.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%S+0000")


class FakeGraph:
    """Answers like the Graph API; refuses the metrics in `refuse`, counts calls."""

    def __init__(self, media, refuse=(), block=False):
        self.media, self.refuse, self.block, self.calls = media, set(refuse), block, []

    def __call__(self, path, **p):
        self.calls.append((path, p))
        if self.block:
            raise learning.GraphError({"message": "Application request limit reached", "code": 4})
        if path.endswith("/media"):
            return {"data": self.media}
        if path.endswith("/insights") and "breakdown" not in p and "period" not in p:
            ms = p["metric"].split(",")
            bad = [m for m in ms if m in self.refuse]
            if bad:
                raise learning.GraphError({"message": f"metric {bad[0]} not supported", "code": 100})
            return {"data": [{"name": m, "values": [{"value": 10}]} for m in ms]}
        if path.endswith("/insights"):
            if p.get("breakdown") not in (None, "follow_type"):  # the only account split the bot may ask for
                raise learning.GraphError({"message": f"breakdown {p['breakdown']} not supported", "code": 100})
            return {"data": [{"name": p["metric"].split(",")[0], "total_value": {"value": 50, "breakdowns": [
                {"results": [{"dimension_values": ["FOLLOWER"], "value": 5}, {"dimension_values": ["NON_FOLLOWER"], "value": 45}]}]}}]}
        return {"followers_count": 7, "media_count": 60}


class IntelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.patches = [mock.patch.object(store, "DIR", self.dir), mock.patch.object(store, "now", lambda: NOW),
                        mock.patch.object(analyze, "REPORT", self.dir / "analysis.md"),
                        mock.patch.object(learn, "REPORTS", self.dir / "reports"),
                        mock.patch.object(content, "PUBLISHED", self.dir / "published.json"),
                        mock.patch.dict(os.environ, {"IG_TOKEN": "x", "IG_USER_ID": "1"})]
        for p in self.patches:
            p.start()
        (self.dir / "published.json").write_text(json.dumps([
            {"media_id": "r1", "folder": "none", "format": "reel", "reel_genre": "hot-take", "at": ts(30)}]))

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_collect(self, graph):
        with mock.patch.object(learning, "graph_get", graph):
            collect.run()
        return store.load(collect.FILE).get("posts", {})

    def test_checkpoints_once_and_no_duplicates(self):
        g = FakeGraph([{"id": "r1", "media_type": "VIDEO", "timestamp": ts(30), "caption": "Hook?\nFollow RXT"}])
        posts = self.run_collect(g)
        self.assertEqual(set(posts["r1"]["checkpoints"]), {"1h", "1d"})  # 1h missed, 1d read
        self.assertEqual(posts["r1"]["checkpoints"]["1h"]["status"], "missed")
        n = len(g.calls)
        posts = self.run_collect(g)  # a rerun at the same age reads nothing new
        self.assertEqual(len(posts["r1"]["checkpoints"]), 2)
        insight_calls = [c for c in g.calls[n:] if c[0] == "r1/insights"]
        self.assertEqual(insight_calls, [])

    def test_refused_metric_marked_unavailable(self):
        g = FakeGraph([{"id": "r1", "media_type": "VIDEO", "timestamp": ts(30)}], refuse={"reels_skip_rate"})
        cp = self.run_collect(g)["r1"]["checkpoints"]["1d"]
        self.assertEqual(cp["metric_status"]["reels_skip_rate"], "unavailable")
        self.assertEqual(cp["metric_status"]["views"], "measured")
        caps = store.load(collect.CAPS)
        self.assertFalse(caps["reel"]["reels_skip_rate"]["ok"])

    def test_block_pauses_collection(self):
        self.run_collect(FakeGraph([], block=True))
        fresh = store.load("freshness.json")["sources"]["instagram"]
        self.assertIn("paused_until", fresh)
        self.assertIn("limiting", fresh["error"])
        g = FakeGraph([])
        self.run_collect(g)
        self.assertEqual(g.calls, [])  # paused: no calls at all

    def test_budget_stops_cleanly(self):
        media = [{"id": f"m{i}", "media_type": "VIDEO", "timestamp": ts(30)} for i in range(60)]
        g = FakeGraph(media)
        with mock.patch.object(store, "settings", lambda: {**store.DEFAULTS, "max_calls_per_run": 5}):
            posts = self.run_collect(g)
        self.assertEqual(len(g.calls), 5)
        self.assertEqual(sum("1d" in p["checkpoints"] for p in posts.values()), 4)  # kept what it read

    def test_account_day(self):
        self.run_collect(FakeGraph([]))
        day = store.load(collect.ACCOUNT)["days"]["2026-12-12"]
        self.assertEqual(day["followers"], 7)
        self.assertEqual(day["reach_non_follower"], 45)
        self.assertEqual(day["views_non_follower"], 45)
        self.assertIn("100+ followers", day["status"]["follows"])

    def test_shrinkage_and_confidence(self):
        one = stats.effect([2.0], 0.6)  # one viral post
        self.assertEqual(one["confidence"], "low")
        self.assertLess(one["estimate"], 2.0)  # pulled toward typical
        many = stats.effect([0.5] * 16, 0.3)
        self.assertEqual(many["confidence"], "high")

    def test_cta_from_caption(self):
        cap = "Hot take\nAgree or disagree? 👇\n#x\n\nEducational content only. This is not personalised financial advice."
        self.assertEqual(content.cta_from_caption(cap), "Agree or disagree? 👇")


    def fake_analysis(self, special):
        """20 typical Reels plus `special` Reels with a 'pov' hook that scored 2x."""
        posts = []
        for i in range(20 + len(special)):
            pov = i >= 20
            x = special[i - 20] if pov else 1.0
            posts.append({"media_id": f"p{i}", "kind": "reel", "source": "bot", "posted_at": f"2026-12-{i % 28 + 1:02d}",
                          "genre": "hot-take" if i % 2 else "plot-twist", "hook": "Hook", "compare_at": "1d",
                          "lift": {"1d": {"log": stats.log_lift(100 * x, 100)}}, "score": x,
                          "hook_type": "pov" if pov else "question", "derived": {}, "latest": {}})
        return {"posts": posts, "formats": {}}

    def test_one_viral_reel_changes_nothing(self):
        b = learn.build_beliefs(self.fake_analysis([3.0]))
        s = learn.build_strategy(b, self.fake_analysis([3.0]))
        self.assertNotIn("hook_type", s["levers"])

    def test_consistent_pattern_leans_in_and_is_logged(self):
        a = self.fake_analysis([2.0] * 8)
        s = learn.build_strategy(learn.build_beliefs(a), a)
        self.assertEqual(s["levers"]["hook_type"]["lean in"][0]["option"], "pov")
        changes = learn.log_decisions({}, s, a)
        self.assertTrue(any(c["option"] == "pov" and c["to"] == "lean in" and c["evidence"] for c in changes))
        self.assertEqual(learn.log_decisions(s, s, a), [])  # no change, no new decision
        g = s["genres"]["hot-take"]["levers"]  # every genre gets its own view
        self.assertIsInstance(g, list)

    def test_check_back_uses_its_goal_and_report_reads_it(self):
        old = {"at": "2026-11-20T00:00:00+00:00", "type": "change", "lever": "hook_type", "option": "pov",
               "goal": learn.GOALS["views"], "goal_id": "views", "from": "test", "to": "lean in", "estimate": 2,
               "range80": [1, 3], "n": 8, "confidence": "medium", "evidence": [], "basis": "correlation",
               "check_on": "2026-12-04"}
        hold = dict(old, goal=learn.GOALS["hold"], goal_id="hold")
        (self.dir / learn.DECISIONS).parent.mkdir(parents=True, exist_ok=True)
        (self.dir / learn.DECISIONS).write_text(json.dumps(old) + "\n" + json.dumps(hold) + "\n")
        a = self.fake_analysis([2.0] * 3)
        for p in a["posts"]:
            p["posted_at"] = "2026-12-10"
        out = learn.log_decisions({}, {}, a)
        self.assertEqual([(c["goal_id"], c["result"]) for c in out if c["type"] == "check"], [("views", "held")])  # hold: no reading yet
        s = learn.build_strategy(learn.build_beliefs(a), a)
        learn.report(s, out, a)  # must not crash on the check-back


    def test_trend_research_end_to_end(self):
        def bd(path, **p):
            name = p["fields"].split("(")[1].split(")")[0]
            if name == "personal_acc":
                raise learning.GraphError({"message": "Invalid user id", "code": 110})
            media = [{"id": f"{name}{i}", "media_type": "VIDEO", "media_product_type": "REELS", "like_count": 100,
                      "comments_count": 0, "caption": "normal", "permalink": f"https://ig/{name}{i}"} for i in range(6)]
            media[0].update(like_count=900, caption="POV: your friend asks to split the bill")
            media[1].update(like_count=900, caption="Breaking news: budget 2027")  # excluded
            return {"business_discovery": {"username": name, "followers_count": 10, "media": {"data": media}}}

        def ask(prompt, check=None, step=None):
            if "find reusable FORMATS" in prompt:
                return {"a0": {"format_id": None, "format": "POV relatable situation", "structure": "POV line, reaction, twist",
                               "hook_pattern": "POV text on frame 1"}}
            if "Score each" in prompt:
                return {"pov-relatable-situation": {"instagram_relevance": 9, "audience_relevance": 8, "shareability": 8,
                        "save_potential": 4, "retention_potential": 7, "brand_compatibility": 8, "ease_of_adaptation": 9,
                        "saturation": 6, "fit_note": "ok"}}
            return {"pov-relatable-situation": {"title": "POV: Buddy splits the bill", "adaptation": "x", "hooks": ["a", "b", "c"],
                    "script": ["1"], "direction": "d", "caption": "c", "cta": "Comment", "fits_genres": ["relatable-skit"]}}

        with mock.patch.object(learning, "graph_get", bd), mock.patch.object(trends_ig, "gemini_json", ask), \
                mock.patch.object(trends_ig, "grounded", lambda p: ('[{"format": "Holi special", "evidence": "x"}]', [])), \
                mock.patch.object(trends_ig, "settings", lambda: {"accounts": ["a", "personal_acc"], "every_hours": 72,
                                                                   "hit_at": 1.8, "cooldown_days": 14, "opportunities": 4}), \
                mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x"}):
            trends_ig.refresh(force=True)
        cat = store.load(trends_ig.FORMATS)
        self.assertEqual(list(cat["formats"]), ["pov-relatable-situation"])  # news + holiday excluded
        f = cat["formats"]["pov-relatable-situation"]
        self.assertEqual(f["evidence"][0]["kind"], "observed")
        self.assertEqual(f["stage"], "emerging")
        self.assertIn("personal_acc", cat["paused"])
        opp = store.load(trends_ig.OPPS)["items"]
        self.assertEqual(len(opp), 1)
        self.assertEqual(trends_ig.for_genre("relatable-skit")[0]["format_id"], "pov-relatable-situation")
        self.assertEqual(trends_ig.for_genre("hot-take"), [])  # meant for another genre: never offered
        oid = opp[0]["id"]
        self.assertIsNone(trends_ig.mark_used("made-up-id", "m1"))
        self.assertEqual(trends_ig.mark_used(oid, "m1")["format_id"], "pov-relatable-situation")
        self.assertIsNone(trends_ig.mark_used(oid, "m2"))  # another Reel can't take it over
        self.assertEqual(store.load(trends_ig.OPPS)["generated_for"], cat["researched_at"])

    def test_claude_first_gemini_backup_and_cost_logged(self):
        class R:
            returncode, stderr = 0, ""
            stdout = json.dumps({"result": 'Here: {"a": 1}', "total_cost_usd": 0.12, "num_turns": 1})
        seen = {}

        def run(cmd, cwd=None, **kw):
            seen["cmd"], seen["cwd"], seen["env"] = cmd, cwd, kw["env"]
            return R()
        with mock.patch.object(ai, "claude_ready", lambda: (True, None)), mock.patch.object(ai.subprocess, "run", run), \
                mock.patch.dict(os.environ, {"GH_TOKEN": "secret"}):
            self.assertEqual(ai.ask_json("p", "ideas", lambda d: isinstance(d, dict)), ({"a": 1}, "claude"))
        self.assertNotIn("GH_TOKEN", seen["env"])  # no repo credentials for Claude
        self.assertNotIn("Rxt", seen["cwd"])  # runs in an empty folder
        self.assertIn("Bash", seen["cmd"][seen["cmd"].index("--disallowedTools") + 1])
        self.assertAlmostEqual(ai.week_cost(), 0.12)
        import main
        with mock.patch.object(ai, "claude_ready", lambda: (True, None)), \
                mock.patch.object(ai, "claude_json", mock.Mock(side_effect=RuntimeError("down"))), \
                mock.patch.object(main, "gemini_json", lambda p, c=None: {"b": 2}):
            self.assertEqual(ai.ask_json("p", "ideas"), ({"b": 2}, "gemini"))

    def test_bad_opportunity_and_idea_scores_are_dropped(self):
        g = ["hot-take"]
        self.assertIsNone(trends_ig.clean_opportunity({"title": "t", "hooks": ["a", "b"], "script": ["x"]}, g))
        self.assertIsNone(trends_ig.clean_opportunity({"title": "Breaking news twist", "hooks": ["a", "b", "c"], "script": ["x"]}, g))
        o = trends_ig.clean_opportunity({"title": "t", "hooks": ["a", "b", "c"], "script": "one\ntwo", "fits_genres": ["hot-take", "nope"]}, g)
        self.assertEqual((o["script"], o["fits_genres"]), (["one", "two"], ["hot-take"]))
        self.assertIsNone(analyze.idea_score(["first", {}, {}]))
        self.assertEqual(analyze.idea_score([{"total": 7.5}]), 7.5)

    def test_make_this_reel_brief_and_open_check(self):
        from intel import brief
        mk = lambda i, st, g: {"id": i, "format_id": i[:-9], "format": "POV skit", "status": st, "score": 8, "stage": "growing",
                               "title": "Rent day POV", "adaptation": "Buddy lives it", "hooks": ["h1", "h2", "h3"],
                               "script": ["beat one", "beat two"], "direction": "handheld", "fits_genres": g}
        store.save(trends_ig.OPPS, {"items": [mk("pov-skit-20261213", "new", ["hot-take"]),
                                              mk("other-fmt-20261213", "new", ["hot-take"]),
                                              mk("old-fmt-20261201", "used", [])]})
        self.assertIsNone(trends_ig.get_open("old-fmt-20261201"))
        self.assertIsNone(trends_ig.get_open("nope-20261213"))
        picked = trends_ig.get_open("pov-skit-20261213")
        text = brief.block("hot-take", 3, picked=picked)
        self.assertIn("HAND-PICKED INSTAGRAM FORMAT ([pov-skit-20261213]", text)
        self.assertIn("beat one | beat two", text)
        self.assertIn('"opportunity": "pov-skit-20261213"', text)
        self.assertNotIn("other-fmt-20261213", text)  # no other ideas offered beside the picked one
        self.assertIn("other-fmt-20261213", brief.block("hot-take", 3))  # unpicked Reels still see them
        self.assertEqual(trends_ig.mark_used("pov-skit-20261213", "2026-12-14_100000")["status"], "used")
        self.assertIsNone(trends_ig.get_open("pov-skit-20261213"))

    def test_hand_posted_folder_joins_once_and_only_when_unambiguous(self):
        db = {"posts": {"folder:A": {"folder": "A", "format": "reel", "published_at": ts(10)},
                        "folder:B": {"folder": "B", "format": "carousel", "published_at": ts(10)}}}
        t = (NOW - dt.timedelta(hours=10, minutes=-5)).isoformat()
        content.attach_caption(db, "m1", "cap", posted_at=t, media_type="VIDEO")  # only A is a Reel
        self.assertEqual(db["posts"]["m1"]["folder"], "A")
        self.assertIn("folder:B", db["posts"])
        db["posts"]["folder:C"] = {"folder": "C", "format": "reel", "published_at": ts(10)}
        db["posts"]["folder:D"] = {"folder": "D", "format": "reel", "published_at": ts(10)}
        content.attach_caption(db, "m2", "cap", posted_at=t, media_type="VIDEO")  # two fit: left unresolved
        self.assertEqual(db["posts"]["m2"]["source"], "instagram app")
        # the next sync finds A under its media id instead of making a second record
        (self.dir / "published.json").write_text(json.dumps([{"media_id": None, "folder": "A", "format": "reel", "at": ts(10)}]))
        store.save(content.FILE, {"posts": {"m1": db["posts"]["m1"]}})
        out = content.sync()
        self.assertEqual(list(out["posts"]), ["m1"])
        self.assertEqual(out["posts"]["m1"]["media_id"], "m1")


if __name__ == "__main__":
    unittest.main()
