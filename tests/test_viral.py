"""The Viral Trend genre: picking a trend, the brief, the trend's sound, and its separate results."""
import inspect
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import genres
import main
import reels
import reels3d
import trend_sound
import viral
from intel import ai, discover, hits, viral_results

T = {"id": "study-i-made-up", "name": "A study I just made up", "element": "sentence shape", "status": "live", "stage": "accelerating",
     "hook": "People who ___ are ___ according to a study I just made up", "template": "People who ___ are ___ according to a study I just made up",
     "mechanism": "Teases a friend.", "opening": "Text over an ordinary clip", "structure": ["The fake study", "proof"], "platforms": ["Instagram"],
     "evidence": [{"url": "https://example.com/a"}], "momentum": 7, "saturation": 3, "recognisable": 8, "makeable": 9, "brand": 8}
SOUND = {"kind": "music", "title": "Night Drive", "artist": "Some Band", "bpm": 100, "role": "cut on the drop", "needed": False}
STUDY = {"alive": True, "makeable": True, "safe": True, "hook": T["hook"], "beats": [{"from": 0, "to": 3, "seen": "a kitchen", "text": "People who ___"}],
         "seconds": 8, "voice": "none", "sound": SOUND, "must_keep": ["the wording"], "vary": "the blank", "fills": ["nap"], "visual": {"medium": "phone video"}, "sources": []}


def ready(answer=None, ok=True):
    return mock.patch.multiple(ai, claude_ready=lambda **k: (ok, None if ok else "no login"), claude_json=mock.Mock(return_value=answer))


class PickTest(unittest.TestCase):
    def test_only_fresh_recognisable_makeable_trends(self):
        self.assertTrue(viral.good(T))
        for change in ({"stage": "saturated"}, {"saturation": 8}, {"makeable": 3}, {"makeable": None}, {"recognisable": 4}, {"momentum": 2}, {"status": "expired"}):
            self.assertFalse(viral.good({**T, **change}), change)

    def test_a_dead_trend_makes_way_for_the_next(self):
        other = {**T, "id": "other"}
        answers = [{**STUDY, "alive": False}, STUDY]
        with mock.patch.object(discover, "for_reel", lambda *a, **k: [T, other]), \
                mock.patch.multiple(ai, claude_ready=lambda **k: (True, None), claude_json=mock.Mock(side_effect=answers)):
            self.assertEqual(viral.choose([])["id"], "other")

    def test_a_trend_that_needs_its_recording_waits_until_that_works(self):
        needs = {**STUDY, "sound": {**SOUND, "needed": True}}
        for works in (False, True):
            with ready(needs), mock.patch.object(trend_sound, "proven", lambda: works):
                self.assertEqual(viral.study(T)[0] is not None, works)

    def test_without_a_study_it_needs_the_format_from_the_engine(self):
        with ready(ok=False):
            self.assertEqual(viral.study(T), ({}, None))
            self.assertIsNone(viral.study({**T, "structure": []})[0])

    def test_never_raises(self):
        with mock.patch.object(discover, "for_reel", side_effect=RuntimeError("x")):
            self.assertIsNone(viral.choose([]))

    def test_messy_study_answers_are_cleaned(self):
        n = viral.clean_study({"beats": ["x", {"seen": 5, "from": True}], "sound": "none", "seconds": 400, "vary": "names", "fills": None, "voice": {"a": 1}})
        self.assertEqual((n["sound"], n["seconds"], n["vary"], n["fills"]), (None, 30, ["names"], []))


class GenreTest(unittest.TestCase):
    def test_the_genre_gives_its_turn_away(self):
        with mock.patch.dict(os.environ, {"GENRE": "viral-trend"}):
            self.assertEqual(genres.pick(None, None, [])[0]["id"], "viral-trend")
            self.assertNotEqual(genres.pick(None, None, [], skip={"viral-trend"})[0]["id"], "viral-trend")

    def test_it_fits_the_dashboard(self):
        self.assertLess(len(genres.load()["viral-trend"]["prompt"]), 4000)

    def test_a_viral_hit_gets_no_follow_up_of_itself(self):
        from intel import store
        post = {"media_id": "1", "genre": "viral-trend", "values": {"1d": 5000}, "posted_at": store.iso(), "hook": "x"}
        with mock.patch.object(hits, "_posts", lambda: [post]):
            self.assertIsNone(hits.follow_up([]))
        with mock.patch.object(hits, "_posts", lambda: [{**post, "genre": "plot-twist"}]):
            self.assertEqual(hits.follow_up([])["media_id"], "1")


class MakeTest(unittest.TestCase):
    """main.make_reel up to the director, with everything outside replaced."""

    def make(self, trend, **kw):
        seen = {}

        def build(history, chosen, ask, outdir, remake=None):
            seen.update(chosen)
            return None
        with mock.patch.dict(os.environ, {"GENRE": "viral-trend", "FORMAT": "reel", "STYLE": "auto", "RESTYLE": ""}), mock.patch.object(viral, "choose", return_value=trend) as choose, \
                mock.patch.object(reels, "can_make", lambda: True), mock.patch.object(reels, "build", build), \
                mock.patch("intel.hooks.contest", return_value=None) as contest:
            import learning
            base = {**{d: None for d in learning.DIMENSIONS}, "trend": None, "promo_angle": None, "angle": "educational"}
            try:
                main.make_reel([], base, {}, "", None, "2026-12-24", **kw)
            except SystemExit:  # a hand-picked Reel that is not made stops the run
                self.assertIn("opportunity", kw)
        return seen, choose, contest

    def test_the_trend_is_the_brief(self):
        t = {**T, "study": viral.clean_study(STUDY)}
        got, _, contest = self.make(t)
        self.assertEqual((got["genre"]["id"], got["recreate"]["id"], [x["id"] for x in got["viral"]]), ("viral-trend", T["id"], [T["id"]]))
        contest.assert_not_called()
        text = reels3d.brief(got, [])
        for part in (T["hook"], "a kitchen", "THIS BRIEF WINS", "trend=True", "Night Drive", "100 bpm"):
            self.assertIn(part, text)
        for part in ("WHAT RXT HAS LEARNED", "one concrete, realistic example", "WORTH SENDING", reels.CFG["cta"]):
            self.assertNotIn(part, text)

    def test_no_trend_no_viral_reel(self):
        got, _, contest = self.make(None)
        self.assertNotEqual(got["genre"]["id"], "viral-trend")
        self.assertIsNone(got["recreate"])
        contest.assert_called_once()

    def test_a_spare_is_never_one(self):
        got, choose, _ = self.make({**T, "study": {}}, spare=True)
        choose.assert_not_called()
        self.assertNotEqual(got["genre"]["id"], "viral-trend")

    def test_a_trend_picked_by_hand(self):
        _, choose, _ = self.make({**T, "study": {}}, opportunity={"id": "o", "viral_trend": T["id"], "format": "x"})
        self.assertEqual(choose.call_args[0][1], T["id"])

    def test_one_light_money_mention_not_forced_into_the_opening(self):
        prompt = genres.load()["viral-trend"]["prompt"]
        self.assertIn("ONE LIGHT MONEY MENTION, ALWAYS", prompt)
        self.assertIn("first line does not have to be about money", prompt)
        self.assertNotIn("not a finance video", prompt)
        self.assertIn("everyday money", viral.STUDY_PROMPT)
        self.assertIn("{", viral.STUDY_PROMPT.format(today="2026-12-23", trend="{}"))

    def test_the_first_two_seconds_move(self):
        prompt = genres.load()["viral-trend"]["prompt"]
        self.assertIn("MOVING FROM THE FIRST FRAME", prompt)
        self.assertIn("Only when the trend's joke IS standing still", prompt)
        self.assertLess(len(prompt), 4000)
        self.assertIn("frames 1, 15, 30, 45 and 60", inspect.getsource(viral.brief))

    def test_caption_footer_only_with_money(self):
        self.assertFalse(viral.footer("People who nap are geniuses"))
        self.assertTrue(viral.footer("my salary on the 3rd"))
        self.assertNotIn("financial advice", reels.caption({"caption": "ha\n\nFollow RXT for more.\n\n#a"}, {}, False))


class SoundTest(unittest.TestCase):
    def test_only_the_exact_recording(self):
        item = {"audio_id": "9", "title": "Night Drive (Remastered)", "display_artist": "Some Band"}
        self.assertTrue(trend_sound.matches(SOUND, item))
        self.assertFalse(trend_sound.matches(SOUND, {**item, "display_artist": "Cover Kids"}))
        self.assertFalse(trend_sound.matches({**SOUND, "artist": None}, item))
        self.assertFalse(trend_sound.matches(SOUND, {**item, "title": "Night Drive Home"}))

    def publish(self, refuse=False, live_fails=False):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            folder = root / "posts" / "f"
            folder.mkdir(parents=True)
            (folder / "reel.mp4").write_bytes(b"v")
            (folder / trend_sound.CLEAN).write_bytes(b"a")
            calls = []

            def container(post, graph, token, uid, video, extra=None):
                calls.append(("up", bool(extra)))
                if extra and refuse:
                    raise SystemExit("Instagram error: no")
                return "cid"

            def live(*a):
                calls.append(("live",))
                if live_fails:
                    raise SystemExit("Instagram error: unknown")
                return "media"
            post = {"folder": "f", "caption": "c", "trend_sound": dict(SOUND), "render": {}}
            with mock.patch.object(reels, "ROOT", root), mock.patch.object(trend_sound, "STATE", root / "s" / "state.json"), \
                    mock.patch.object(trend_sound, "find", lambda *a: {"audio_id": "9"}), mock.patch.object(trend_sound, "without_music", lambda v, o: None), \
                    mock.patch.object(reels, "_container", container), mock.patch.object(reels, "_go_live", live):
                try:
                    got = reels.publish(post, "g", "t", "u")
                except SystemExit:
                    got = "failed"
                return got, calls, trend_sound.proven()

    def test_posted_with_the_sound(self):
        self.assertEqual(self.publish(), ("media", [("up", True), ("live",)], True))

    def test_refused_sound_falls_back_to_our_music(self):
        self.assertEqual(self.publish(refuse=True), ("media", [("up", True), ("up", False), ("live",)], False))

    def test_never_posts_twice_after_an_unclear_answer(self):
        self.assertEqual(self.publish(live_fails=True)[1], [("up", True), ("live",)])

    def test_soundtrack_without_music(self):
        """The mix handed on for Instagram has the effect in it and no music (no ffmpeg needed: CI has none)."""
        import music_library
        import numpy as np
        info = {"duration": 6, "bpm": 100, "events": [{"t": 1, "kind": "boom"}], "voice": []}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(reels3d, "no_music") as made, \
                mock.patch.object(music_library, "bed", lambda *a: (np.ones(6 * reels3d.SR) * .2, "x")):
            out = pathlib.Path(d) / "mix.wav"
            reels3d.soundtrack(info, 1, out)
            made.assert_not_called()  # no trend sound: nothing extra is made
            (out.parent / "viral.json").write_text(json.dumps({"study": {"sound": SOUND}}))
            reels3d.soundtrack(info, 1, out)
        mix, folder = made.call_args[0]
        self.assertEqual(folder, out.parent)
        self.assertGreater(np.abs(mix[reels3d.SR:2 * reels3d.SR]).max(), .1)
        self.assertLess(np.abs(mix[-reels3d.SR:]).mean(), .02)


class ResultsTest(unittest.TestCase):
    def post(self, i, genre, views, day):
        return {"media_id": str(i), "kind": "reel", "source": "bot", "genre": genre, "posted_at": f"2026-12-{day:02d}T06:00:00+00:00", "compare_at": "1d",
                "lift": {"1d": {"log": __import__("math").log(views / 100)}}, "latest": {"views": views, "reach": views}, "derived": {"hook_hold": .5}, "score": views / 100}

    def test_kept_apart_and_careful(self):
        posts = [self.post(i, "plot-twist", 90 + 5 * i, 2 + i) for i in range(5)]
        few = viral_results.build([*posts, self.post(9, "viral-trend", 900, 12)], {})
        self.assertIn("Too early", few["verdict"])
        self.assertEqual((few["metrics"][0]["viral"], few["metrics"][0]["others"]), (900, 100))
        many = viral_results.build([*posts, *[self.post(20 + i, "viral-trend", 800, 12 + i) for i in range(6)]], {})
        self.assertIn("better", many["verdict"])

    def test_followers_by_day(self):
        days = {"2026-12-01": {"followers": 100, "reach": 1000}, "2026-12-02": {"followers": 102, "reach": 1000}, "2026-12-03": {"followers": 112, "reach": 1000},
                "2026-12-05": {"followers": 150, "reach": 1000}}
        f = viral_results.follows([self.post(1, "plot-twist", 100, 2), self.post(2, "viral-trend", 100, 3), self.post(3, "viral-trend", 100, 5)], days)
        self.assertEqual((f["others"]["per_1k_reach"], f["viral"]["per_1k_reach"], f["viral"]["days"]), (2.0, 10.0, 1))

    def test_empty(self):
        self.assertIn("Too early", viral_results.build([], {})["verdict"])


if __name__ == "__main__":
    unittest.main()
