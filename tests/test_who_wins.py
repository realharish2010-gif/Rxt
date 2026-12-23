"""The "Yaaru jeyippa? (Who wins?)" genre: its prompt, look, voices and the no-growth rule."""
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import genres
import reels3d
import styles
import voice

ROOT = Path(__file__).resolve().parents[1]
LINES = {"voice": [{"t": 4, "who": "Velli", "say": "Five thousand extra."}, {"t": 0, "say": "Same loan."},
                   {"t": 2, "who": "kaasu", "say": "Only the EMI."}, {"t": 6, "who": "stranger", "say": "Who is free first?"}]}


class GenreTest(unittest.TestCase):
    def setUp(self):
        self.genre = genres.load()["who-wins"]

    def test_the_dashboard_can_list_and_edit_it(self):
        self.assertTrue(2 <= len(self.genre["name"]) <= 60)      # the Genres page's own limits
        self.assertLess(len(self.genre["prompt"]), 4000)

    def test_it_can_be_picked(self):
        with mock.patch.dict(os.environ, {"GENRE": "who-wins"}):
            self.assertEqual(genres.pick(None, None, [])[0]["id"], "who-wins")

    def test_a_genre_with_its_own_slot_sits_out_the_turns(self):
        """Who wins? has the evening from the 23rd, so no slot before that, nor any midday, takes it."""
        import slots
        reel = {"format": "reel", "type": "auto"}
        plan = {"from": {"2026-12-01": {"midday": reel, "evening": reel},
                         "2026-12-23": {"midday": reel, "evening": {**reel, "genre": "who-wins"}}}}
        pick = lambda slot, day: genres.pick(slot, day, [])[0]["id"]
        with mock.patch.dict(os.environ, {"GENRE": "auto"}):
            with mock.patch.object(slots, "day_plans", lambda: plan):
                self.assertNotEqual(pick("evening", "2026-12-22"), "who-wins")
                self.assertNotEqual(pick("midday", "2026-12-23"), "who-wins")
                self.assertEqual(pick("evening", "2026-12-23"), "who-wins")
            from intel import hits
            with mock.patch.object(slots, "day_plans", lambda: {}), mock.patch.object(hits, "proven", lambda: []):  # no slot of its own: back in the turns
                everyone_else = [{"reel_genre": g} for g in genres.load() if g != "who-wins"]
                self.assertEqual(genres.pick("midday", "2026-12-23", everyone_else)[0]["id"], "who-wins")

    def test_it_rides_on_no_viral_trend_unless_one_is_picked_by_hand(self):
        self.assertEqual(genres.NO_TREND, {"who-wins"})
        brief = reels3d.brief({"invent": True, "genre": self.genre, "viral": []}, [])
        self.assertIn("Kaasu", brief)
        self.assertNotIn("VIRAL TREND", brief)
        self.assertNotIn("FORMAT OPPORTUNITIES", brief)

    def test_its_look(self):
        self.assertEqual(json.loads((ROOT / "reel_styles" / "styles.json").read_text())["genre_styles"]["who-wins"], "cinematic-real")
        self.assertIn("cinematic-real", styles.load())

    def test_the_brief_names_the_cast_and_the_storytelling_helper_allows_it(self):
        brief = genres.prompt_block(self.genre, [])
        for word in ("Kaasu", "Velli", "15 to 18 seconds", "at most 12 lines"):
            self.assertIn(word, brief)
        helper = re.sub(r"\s+", " ", (ROOT / "reel_helpers" / "rxt-storytelling" / "SKILL.md").read_text())
        self.assertIn(self.genre["name"], helper)

    def test_never_growth_at_an_assumed_rate(self):
        with mock.patch.object(reels3d, "settings", lambda: {"illustrative_returns": True}):
            self.assertFalse(reels3d.illustration_ok({"genre": self.genre}))
            self.assertTrue(reels3d.illustration_ok({"genre": {"id": "big-number"}}))
            self.assertTrue(reels3d.illustration_ok({}))


class CastVoiceTest(unittest.TestCase):
    def speak(self, info, down=()):
        """voice._speak with a pretend edge-tts: returns [(voice, words)] in the order they were spoken."""
        said = []

        class Communicate:
            def __init__(self, text, name, rate=None):
                self.text, self.name = text, name

            async def save(self, path):
                if self.name in down:
                    raise OSError("no such voice")
                said.append((self.name, self.text))
                Path(path).write_bytes(b"x" * 2000)

        async def no_wait(_):
            pass
        with tempfile.TemporaryDirectory() as d, mock.patch.object(voice, "CACHE", Path(d)), \
                mock.patch.object(voice.asyncio, "sleep", no_wait), \
                mock.patch.dict(sys.modules, {"edge_tts": types.SimpleNamespace(Communicate=Communicate)}):
            files = voice._speak(voice.lines(info))
        self.assertEqual(len(files), len(info["voice"]))
        return said

    def test_each_character_has_a_fixed_voice_and_the_rest_is_the_narrator(self):
        self.assertEqual([n for n, _ in self.speak(LINES)],
                         [voice.VOICE, voice.CAST["kaasu"], voice.CAST["velli"], voice.VOICE])
        self.assertEqual(len({voice.VOICE, *voice.CAST.values()}), 3)

    def test_same_words_in_two_voices_are_two_takes(self):
        info = {"voice": [{"t": 0, "who": "kaasu", "say": "Me!"}, {"t": 1, "who": "velli", "say": "Me!"}]}
        self.assertEqual(len(self.speak(info)), 2)

    def test_a_missing_character_voice_falls_back_to_the_narrator(self):
        said = self.speak(LINES, down={voice.CAST["velli"]})
        self.assertIn((voice.VOICE, "Five thousand extra."), said)

    def test_lines_without_who_are_unchanged(self):
        self.assertEqual(voice.lines({"voice": [{"t": 1, "say": " Hi "}]}), [{"t": 1.0, "say": "Hi"}])


if __name__ == "__main__":
    unittest.main()
