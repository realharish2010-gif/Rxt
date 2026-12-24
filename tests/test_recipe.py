"""Offline tests for story techniques, the concept check and their results (intel/recipe.py).
    python -m unittest tests.test_recipe
"""
import json
import pathlib
import sys
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import genres  # noqa: E402
import reels3d  # noqa: E402
from intel import ai, content, patterns, recipe, store  # noqa: E402
from tests.test_growth import Base, MakeReelTest, post  # noqa: E402


def pat(pid, category="storytelling", score=6, niches=("food",), **k):
    return {"id": pid, "category": category, "name": pid, "mechanic": "m", "how_to": "h", "stage": "emerging", "confidence": "medium",
            "hits": 4, "lift": 2, "niches": list(niches), "score": score, **k}


class Dice:
    def __init__(self, x):
        self.x = x

    def random(self):
        return self.x


class ChooseTest(Base):
    def put(self, *ps):
        store.save(patterns.FILE, {"patterns": list(ps)})

    def pick(self, history=(), dice=.9):
        return [p["id"] for p in recipe.choose(history, rng=Dice(dice))]

    def test_two_categories_two_niches_no_camera(self):
        self.put(pat("a", score=9), pat("a2", score=8), pat("b", "attention", 7), pat("c", "psychology", 5, ("sport",)), pat("cam", "editing", 10))
        self.assertEqual(self.pick(), ["a", "c"])

    def test_worn_weak_failed_and_resting_ones_stay_out(self):
        self.put(pat("sat", stage="saturated"), pat("weak", lift=.6), pat("bad"), pat("rest"), pat("ok", score=1))
        store.save(recipe.RESULTS, {"bad": {"verdict": "does not work for us", "estimate": .5}})
        self.assertEqual(self.pick([{"format": "reel", "patterns": ["rest"]}]), ["ok"])

    def test_our_results_and_experiments(self):
        self.put(pat("a", score=7), pat("b", score=6))
        store.save(recipe.RESULTS, {"b": {"estimate": 1.5}})
        self.assertEqual(self.pick(), ["b"])
        old = [{"format": "reel", "patterns": ["b"]}] + [{"format": "reel"}] * 3
        self.assertEqual(self.pick(old, dice=.1), ["a"])
        self.assertEqual(recipe.choose([]) and self.put() or recipe.choose([]), [])

    def test_results_prefer_what_was_seen(self):
        self.put(pat("a"), pat("b"), pat("cam", "editing"))
        ps = [post(f"m{i}", 100, compare_at="1d", lift={"1d": {"log": 1.0 if i < 8 else -1.0, "x": 1}}) for i in range(16)]
        store.save(content.FILE, {"posts": {f"m{i}": {"patterns": ["b", "cam"]} for i in range(8)}})
        store.save(patterns.VIDEOS, {"videos": [{"id": f"m{i}", "group": "ours", "patterns": ["a"]} for i in range(8)]})
        got = recipe.results({"posts": ps})
        self.assertEqual(got["a"]["verdict"], "works for us")
        self.assertFalse({"b", "cam"} & set(got))


class ConceptTest(Base):
    def go(self, marks, n=5):
        store.save(content.FILE, {"posts": {str(i): {"format": "reel", "idea": f"idea {i}", "hook": f"h{i}", "published_at": str(i)} for i in range(n)}})
        rounds = iter(marks)

        def ask(prompt, step, web=False, check=None):
            if step == "concepts":
                return [{"story": f"s{i}", "places": "p", "camera": "c", "look": "l", "ending": "e"} for i in range(3)]
            return {str(i): {"place": 1, "story": s, "camera": 9, "look": 1, "pull": pull, "closest": "h1"} for i, (s, pull) in enumerate(next(rounds))}
        with mock.patch.object(ai, "claude_json", side_effect=ask) as self.ask, mock.patch.object(ai, "claude_ready", lambda **k: (True, None)):
            return recipe.concept({"genre": genres.load()["hot-take"]})

    def test_the_best_fresh_one_wins(self):
        self.assertEqual(self.go([[(9, 10), (2, 5), (2, 8)]])["story"], "s2")
        self.assertEqual(store.load(recipe.VARIETY)["checks"][0]["turned_down"], 1)

    def test_all_repeats_get_one_more_try(self):
        got = self.go([[(9, 9)] * 3, [(8, 9), (1, 6), (9, 9)]])
        self.assertEqual((got["story"], self.ask.call_count), ("s1", 4))
        self.assertIn("turned down", self.ask.call_args_list[2][0][0])
        self.assertEqual(self.go([[(9, 9), (8, 1), (9, 9)]] * 2)["story"], "s1")  # still all close: the least close

    def test_trouble_never_costs_a_reel(self):
        self.assertIsNone(self.go([], n=1))
        self.assertIsNone(self.go([]))

    def test_brief_and_log(self):
        c = {"story": "STORY X", "places": "p", "camera": "c", "look": "l", "ending": "e", "closest": "h1"}
        g = genres.load()["hot-take"]
        text = reels3d.brief({"invent": True, "genre": g, "patterns": [pat("a")], "concept": c}, [])
        self.assertIn("STORY X", text)
        self.assertIn("[a] a (storytelling)", text)
        self.assertEqual(recipe.used_in({"patterns": ["a", "made-up"]}, [pat("a")]), {"patterns": ["a"]})
        with mock.patch.object(recipe, "choose", return_value=[pat("a")]), mock.patch.object(recipe, "concept", return_value=c), \
                mock.patch.object(recipe, "used_in", return_value={"patterns": ["a"]}):
            ok, seen = MakeReelTest.run_it(self)
        self.assertEqual(seen["concept"], c)
        self.assertEqual(json.loads(self.hist.read_text())[-1]["patterns"], ["a"])


class RulesCheckTest(Base):
    def test_claude_checks_the_rules_when_gemini_cannot(self):
        def down(prompt, check=None):
            raise RuntimeError("429 quota")
        shape = lambda d: isinstance(d.get("blocking"), list)
        with mock.patch.object(ai, "claude_ready", lambda making=False: (True, None)), \
                mock.patch.object(ai, "claude_json", return_value={"blocking": ["promises money"]}) as claude:
            self.assertEqual(reels3d.backed_up(down)("p", shape), {"blocking": ["promises money"]})
            self.assertEqual(reels3d.backed_up(lambda p, c=None: {"blocking": []})("p", shape), {"blocking": []})
            self.assertEqual(claude.call_count, 1)
            claude.return_value = {"x": 1}
            with self.assertRaises(ValueError):
                reels3d.backed_up(down)("p", shape)
        with mock.patch.object(ai, "claude_ready", lambda making=False: (False, "spent")), self.assertRaises(RuntimeError):
            reels3d.backed_up(down)("p", shape)
