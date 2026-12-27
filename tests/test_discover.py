"""Offline tests for the trend scouts and the viral hook in every Reel (intel/discover.py).
    python -m unittest tests.test_discover
"""
import datetime as dt
import json
import pathlib
import sys
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import genres  # noqa: E402
import reels3d  # noqa: E402
from intel import ai, brief, discover, hooks, learn, store, trends_ig  # noqa: E402
from tests.test_growth import NOW, Base, MakeReelTest, post  # noqa: E402

TOWN = {"name": "In this town", "element": "phrase", "hook": "In this town everybody goes out partying except me",
        "template": "In this town, ___ except me", "mechanism": "one against a whole town", "platforms": ["TikTok"],
        "stage": "accelerating", "evidence": [{"url": "https://knowyourmeme.com/x", "title": "KYM", "claim": "36M views"}]}
GOOD = {"real": True, "safe": True, "stage": "accelerating", "momentum": 8, "saturation": 4, "recognisable": 9, "adaptable": 9,
        "hook_strength": 8, "audience": 7, "brand": 8, "shelf_days": 12, "evidence": [{"url": "https://routenote.com/y", "title": "RN"}]}


def trend(tid, element="phrase", score=7, days=20, **k):
    return {"id": tid, "name": tid, "element": element, "stage": "emerging", "mechanism": "m", "status": "live", "score": score,
            "platforms": ["TikTok"], "evidence": [], "first_seen": NOW.isoformat(), "last_checked": NOW.isoformat(),
            "expires": (NOW + dt.timedelta(days=days)).isoformat(), "adaptations": [], **k}


def put(*ts):
    store.save(discover.FILE, {"trends": {t["id"]: t for t in ts}})


class RoundTest(Base):
    def go(self, finds, verdict=GOOD, fail=()):
        def ask(prompt, step, web=False, check=None):
            if step in fail:
                raise RuntimeError("down")
            if step.startswith("scout-"):
                return finds.get(step[6:], [])
            if step == "trend-check":
                ids = json.loads(prompt.split("Items: ")[1].split("\nFor each")[0])
                return {i: verdict(i) if callable(verdict) else verdict for i in ids}
            line = lambda s: {"genre": "relatable-skit", "unexpected": True, "line": s, "story": "s", "turn": "t", "beats": ["b"]}
            return {"in-this-town": [line("In this town, everyone pays back except me"), line("A video about a town"),
                                     line("In this town, all save except me"), line("In this town, nobody budgets except me")]}
        with mock.patch.object(ai, "claude_json", side_effect=ask), mock.patch.object(ai, "claude_ready", lambda **k: (True, None)):
            return discover.refresh(force=True)

    def test_two_scouts_one_trend_checked_adapted_and_on_the_cards(self):
        db = self.go({"tiktok": [TOWN], "shorts": [{**TOWN, "name": "the town meme", "platforms": ["Shorts"]}]})
        self.assertEqual(list(db["trends"]), ["in-this-town"])
        t = db["trends"]["in-this-town"]
        self.assertEqual((t["status"], t["confidence"], t["act"]), ("live", "medium", "this week"))
        self.assertEqual(set(t["platforms"]), {"TikTok", "Shorts"})
        self.assertEqual(len(t["adaptations"]), 3)  # the vague one lost the words people recognise
        card = trends_ig.get_open("in-this-town-20261222")
        self.assertEqual(card["viral_trend"], "in-this-town")

    def test_only_confirmed_safe_unworn_trends_go_live(self):
        for bad in ({"real": False}, {"safe": False}, {"momentum": None}, {"stage": "declining"}, {"stage": "saturated", "saturation": 9}):
            with self.subTest(bad):
                db = self.go({"tiktok": [{**TOWN, "name": f"n{json.dumps(bad)}", "hook": f"w {json.dumps(bad)}", "template": None}]}, {**GOOD, **bad})
                self.assertFalse([t for t in db["trends"].values() if t["status"] == "live"])

    def test_vague_unsourced_or_news_finds_are_dropped(self):
        for bad in ({"hook": None, "template": None}, {"evidence": []}, {"evidence": [{"url": "javascript:x"}]}, {"name": "Election meme"}):
            self.assertIsNone(discover.clean_find({**TOWN, **bad}, "x"))
        for junk in (None, "x", {}, {"name": 3}):
            self.assertIsNone(discover.clean_find(junk, "x"))

    def test_one_scout_down_does_not_stop_the_others(self):
        db = self.go({"instagram": [TOWN]}, fail=("scout-tiktok",))
        self.assertIn("error", db["scouts"]["tiktok"])
        self.assertEqual(db["trends"]["in-this-town"]["status"], "live")
        self.assertFalse(db["failed"])

    def test_a_failed_check_keeps_the_finds_for_later(self):
        db = self.go({"tiktok": [TOWN]}, fail=("trend-check",))
        self.assertEqual((db["trends"]["in-this-town"]["status"], db["failed"]), ("unchecked", True))
        self.assertEqual(self.go({})["trends"]["in-this-town"]["status"], "live")

    def test_scouts_take_turns_and_rounds_are_three_days_apart(self):
        first = set(self.go({})["scouts"])
        with mock.patch.object(store, "now", lambda: NOW + dt.timedelta(hours=71)):
            self.assertEqual(set(discover.refresh()["scouts"]), first)
            self.assertFalse(first & set(discover.next_scouts(store.load(discover.FILE), 3)))

    def test_a_started_round_is_finished_on_claude(self):
        asked = mock.Mock(side_effect=[(True, None)] + [(False, "spent")] * 9)  # the pot runs out during the scouts
        with mock.patch.object(ai, "claude_ready", asked), mock.patch.object(ai, "claude_json", mock.Mock(return_value=[])) as claude:
            put(trend("old", status="unchecked"))
            discover.refresh(force=True)
        self.assertIn("trend-check", [c.args[1] for c in claude.call_args_list])

    def test_merged_into_a_known_one(self):
        put(trend("old", hook="old words"))
        db = self.go({"tiktok": [TOWN]}, {**GOOD, "same_as": "old"})
        self.assertEqual(db["trends"]["in-this-town"]["status"], "merged")
        self.assertEqual(db["trends"]["old"]["evidence"][0]["url"], "https://knowyourmeme.com/x")


class PickTest(Base):
    def test_ranked_as_it_is(self):
        put(trend("story", score=9, makeable=1), trend("remake", score=2, makeable=10, momentum=9))
        self.assertEqual([discover.for_reel([], direct=d)[0]["id"] for d in (False, True)], ["story", "remake"])

    def test_words_must_stay(self):
        t = {"element": "phrase", "template": "In this town, ___ except me"}
        self.assertTrue(discover.keeps(t, "In this town, nobody pays rent except me"))
        self.assertFalse(discover.keeps(t, "Welcome to a town where people overspend"))
        self.assertTrue(discover.keeps({"element": "edit", "hook": "zoom"}, "anything"))

    def test_rest_variety_and_expiry(self):
        put(*[trend(f"p{i}", score=9 - i) for i in range(4)], trend("e", "edit", 3), trend("late", score=10, days=-1))
        ids = [t["id"] for t in discover.for_reel([])]
        self.assertEqual(ids, ["p0", "p1", "e", "p2"])
        self.assertNotIn("p0", [t["id"] for t in discover.for_reel([{"format": "reel", "viral_trend": "p0"}])])
        self.assertEqual(discover.for_reel([], spare=True), [])  # none stays current for 3 weeks

    def test_never_the_same_twice_in_a_row_even_when_few(self):
        put(trend("a"), trend("b"))
        used = [{"format": "reel", "viral_trend": x} for x in ("a", "b", "b")]
        self.assertEqual([t["id"] for t in discover.for_reel(used)], ["a"])
        self.assertEqual([t["id"] for t in discover.for_reel(used[:2])], ["a"])  # both used lately: the older one again

    def test_our_results_move_the_ranking(self):
        put(trend("pop", score=8), trend("ours", score=7))
        e = lambda x: {"viral_trend": {"pop": {"estimate": 1 / x}, "ours": {"estimate": x}}}
        store.save(learn.BELIEFS, {"beliefs": {g: {"account": e(1.6)} for g in ("views", "hold", "watch")}})
        self.assertEqual(discover.for_reel([])[0]["id"], "ours")

    def test_learning_groups_them(self):
        ps = [post(f"m{i}", 100 + 50 * (i % 2), compare_at="1d", lift={"1d": {"log": .3 * (i % 2), "x": 1}},
                   **({"viral_trend": "a", "viral_element": "phrase"} if i % 2 else {})) for i in range(6)]
        acct = learn.build_beliefs({"posts": ps})["beliefs"]["views"]["account"]
        self.assertGreater(acct["viral_trend"]["a"]["estimate"], 1)
        self.assertEqual(set(acct["viral"]), {"opens on a viral trend", "no viral trend"})


class IntoTheReelTest(Base):
    def test_the_contest_only_takes_lines_that_keep_the_words(self):
        t = trend("in-this-town", template="In this town, ___ except me")
        got = [{"line": f"In this town, {w} saves except me", "trend": "in-this-town", "story": "s", "ending": "e"} for w in "abcdef"]
        got += [{"line": "Our town is broke", "trend": "in-this-town"}, {"line": "In this town, x except me", "trend": "nope"}]
        with mock.patch.object(ai, "claude_json", return_value=got) as ask:
            lines = hooks.write_lines(None, None, None, [], [t])
        self.assertEqual(len(lines), 6)
        self.assertIn("In this town, ___ except me", ask.call_args[0][0])

    def test_the_brief_carries_the_words_and_one_trend(self):
        ts = [trend("a", hook="EXACT WORDS A"), trend("b", hook="EXACT WORDS B")]
        win = {"line": "L", "mark": 9, "story": "", "ending": "", "trend": "b"}
        g = genres.load()["money-mystery"]
        text = reels3d.brief({"invent": True, "genre": g, "viral": ts, "hook_contest": {"winner": win, "reserves": [], "of": 5}}, [])
        self.assertIn("EXACT WORDS B", text)
        self.assertLess(text.index("EXACT WORDS B"), text.index("Spare trends"))  # the winner first, the other only as a spare
        self.assertGreater(text.index("EXACT WORDS A"), text.index("Spare trends"))
        self.assertIn(discover.CARRY, text)
        self.assertNotIn("OPPORTUNITIES", brief.block("money-mystery", 1, viral=True))
        both = reels3d.brief({"invent": True, "genre": genres.load()["who-wins"], "viral": ts}, [])
        self.assertIn("PICK ONE", both)
        self.assertIn("fixes its own first frame", both)

    def test_what_was_really_used(self):
        t = trend("a", template="In this town, ___ except me")
        m = {"viral_trend": {"id": "a"}, "hook": "In this town, all pay except me"}
        self.assertEqual(discover.used_in(m, [t]), {"viral_trend": "a", "viral_element": "phrase", "viral_kept": True})
        self.assertFalse(discover.used_in({**m, "hook": "Pay up"}, [t])["viral_kept"])
        self.assertEqual(discover.used_in({"viral_trend": {"id": "z"}}, [t]), {})
        self.assertEqual(discover.used_in({"viral_trend": "a"}, [t]), {})

    def test_make_reel_logs_it(self):
        put(trend("a", hook="win"))
        with mock.patch.object(discover, "used_in", return_value={"viral_trend": "a", "viral_element": "phrase", "viral_kept": True}):
            ok, seen = MakeReelTest.run_it(self)
        self.assertEqual([t["id"] for t in seen["viral"]], ["a"])
        self.assertEqual(json.loads(self.hist.read_text())[-1]["viral_trend"], "a")
