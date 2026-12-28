"""Half of the Reels open on a trend, half on our own hook (intel/openings.py)."""
import json
import random
import unittest
from unittest import mock

import genres
import reels3d
import test_growth
from intel import analyze, discover, hooks, openings, stats, store


def reel(i, opening, views=0.0, hold=0.5, measured=True):
    return {"media_id": f"m{i}", "kind": "reel", "source": "bot", "opening": opening, "compare_at": "3d" if measured else None,
            "lift": {"3d": {"log": views}}, "latest": {"views": 200}, "derived": {"hook_hold": hold}}


def half(opening, n, views, hold, start=0):
    return [reel(start + i, opening, views + (i % 3 - 1) * .1, hold + (i % 3 - 1) * .01) for i in range(n)]


class DrawTest(unittest.TestCase):
    def play(self, n, share, seed=1):
        random.seed(seed)
        h = []
        for i in range(n):
            slot, genre = ("midday", "evening")[i % 2], random.choice("abcde")
            h.append({"slot": slot, "reel_genre": genre, "opening": openings.draw(h, slot, {"id": genre}, share)})
        return h

    def test_half_and_half_in_every_slot(self):
        for seed in range(20):
            h = self.play(40, .5, seed)
            count = lambda rows: sum(x["opening"] == "trend" for x in rows)
            self.assertAlmostEqual(count(h), 20, delta=1)
            self.assertAlmostEqual(count([x for x in h if x["slot"] == "midday"]), 10, delta=3)
            self.assertTrue(all(3 <= count(h[i:i + 10]) <= 7 for i in range(31)))

    def test_leaning_keeps_both(self):
        for share, want in ((.7, 70), (.3, 30)):
            self.assertAlmostEqual(sum(x["opening"] == "trend" for x in self.play(100, share)), want, delta=5)

    def test_older_and_exempt_reels_do_not_count(self):
        h = [{"viral_trend": "x", "format": "reel"}] * 5 + [{"opening": "trend"}]
        self.assertEqual(openings.draw(h, share=.5), "original")

    def test_which_genres_are_in_the_mix(self):
        out = {g for g in genres.load() if not openings.in_mix({"id": g})}
        self.assertEqual(out, {"viral-trend", "who-wins", "rich-for-a-night"})
        self.assertTrue(openings.in_mix(None))


class CompareTest(unittest.TestCase):
    def test_too_early(self):
        got = openings.compare(half("trend", 10, 1, .6) + half("original", 9, 0, .5, 50) + [reel(99, "original", measured=False)])
        self.assertEqual((got["share"], got["winner"], got["made"]["original"], got["measured"]["original"]), (.5, None, 10, 9))
        self.assertIn("19 of 20", got["verdict"])
        self.assertEqual(openings.compare([])["share"], .5)
        self.assertIsNone(openings.compare(half("trend", 18, 1, .6) + half("original", 4, 0, .5, 50))["winner"])

    def test_a_clear_winner_gets_seven_in_ten(self):
        for a, b, share in (("trend", "original", .7), ("original", "trend", .3)):
            got = openings.compare(half(a, 10, 1, .6) + half(b, 10, 0, .5, 50))
            self.assertEqual((got["winner"], got["share"]), (a, share))

    def test_mixed_or_no_signal_stays_half(self):
        for views, hold in ((1, .4), (0, .5)):  # more views but more early skips; no difference
            self.assertIsNone(openings.compare(half("trend", 10, views, hold) + half("original", 10, 0, .5, 50))["winner"])


class BriefTest(unittest.TestCase):
    def test_the_director_is_told(self):
        g = genres.load()["hot-take"]
        brief = reels3d.brief({"invent": True, "genre": g, "viral": [], "opening": "original"}, [])
        self.assertIn("OPENS ON OUR OWN HOOK", brief)
        for no in ("RIDES ON A VIRAL TREND", "PICK ONE OF THESE VIRAL", "FORMAT OPPORTUNITIES"):
            self.assertNotIn(no, brief)
        self.assertNotIn("OUR OWN HOOK", reels3d.brief({"invent": True, "genre": g, "viral": [], "opening": "trend"}, []))

    def test_the_hook_writer_is_told(self):
        lines = [{"line": f"Papa hid bill {i}", "story": "s", "ending": "e"} for i in range(6)]
        with mock.patch.object(hooks.ai, "claude_json", return_value=lines) as ask:
            self.assertEqual(len(hooks.write_lines(None, None, None, [], [], "original")), 6)
        self.assertIn("does NOT use a trend", ask.call_args[0][0])


class MakeReelTest(test_growth.Base):
    run_it = test_growth.MakeReelTest.run_it

    def make(self, opening, live, used=None):
        t = [{"id": "a", "element": "phrase"}] if live else []
        with mock.patch.object(discover, "for_reel", return_value=t) as offer, mock.patch.object(discover, "used_in", return_value=used or {}), \
                mock.patch("intel.recipe.concept", return_value=None), mock.patch.object(reels3d, "brief", return_value=""):
            _, seen = self.run_it(opening=opening)
        return seen, offer, json.loads(self.hist.read_text())[-1]["opening"]

    def test_logged_as_it_really_opened(self):
        used = {"viral_trend": "a", "viral_element": "phrase", "viral_kept": True}
        seen, _, logged = self.make("trend", True, used)
        self.assertEqual((len(seen["viral"]), logged), (1, "trend"))
        self.assertEqual(self.make("trend", True)[2], "original")   # the director turned it down
        self.assertEqual(self.make("trend", False)[2], "original")  # no trend is live
        seen, offer, logged = self.make("original", True)
        offer.assert_not_called()
        self.assertEqual((seen["viral"], logged), ([], "original"))


if __name__ == "__main__":
    unittest.main()
