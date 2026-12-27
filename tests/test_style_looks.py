"""Two looks of one style (Realistic / Cartoonised): which folder a Reel gets."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import styles


def skill(root, sid, title, extra=""):
    d = root / sid
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {sid}\ntitle: {title}\n{extra}description: a look\nengine: blender\n---\n\n# {title}\n")


class Folders(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.root = root
        skill(root, "coin-noir", "Coin Noir", "look: Realistic\n")
        skill(root, "coin-noir-cartoon", "Coin Noir", "look: Cartoonised\nlook_of: coin-noir\n")
        skill(root, "retro-tv", "Retro 90s TV")
        self.patches = [mock.patch.object(styles, "DIR", root), mock.patch.object(styles, "SETTINGS", root / "styles.json")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def settings(self, **kw):
        (self.root / "styles.json").write_text(json.dumps(kw))


class LooksTest(Folders):
    def test_labels_and_families(self):
        all_ = styles.load()
        self.assertEqual(all_["coin-noir-cartoon"]["label"], "Coin Noir · Cartoonised")
        self.assertEqual(all_["retro-tv"]["label"], "Retro 90s TV")
        self.assertEqual(styles.base_id("coin-noir-cartoon"), "coin-noir")
        self.assertEqual(styles.family("coin-noir-cartoon"), ["coin-noir", "coin-noir-cartoon"])
        self.assertEqual(styles.family("retro-tv"), ["retro-tv"])

    def test_the_switch_decides_the_default_look(self):
        self.settings(default="coin-noir")
        self.assertEqual(styles.in_use("coin-noir"), "coin-noir")          # nothing chosen: realistic
        self.settings(default="coin-noir", looks={"coin-noir": "coin-noir-cartoon"})
        self.assertEqual(styles.in_use("coin-noir"), "coin-noir-cartoon")
        self.settings(default="coin-noir", looks={"coin-noir": "retro-tv"})
        self.assertEqual(styles.in_use("coin-noir"), "coin-noir")          # another style is never a look of this one

    def test_a_look_takes_no_turn_of_its_own_in_rotate(self):
        self.settings(default="retro-tv", rotate=True)
        self.assertEqual(sorted(styles.rotation()), ["coin-noir", "retro-tv"])

    def test_genres_name_the_style_and_follow_the_switch(self):
        self.settings(default="retro-tv", genre_styles={"scam-exposed": "coin-noir"}, looks={"coin-noir": "coin-noir-cartoon"})
        self.assertEqual(styles.genre_styles(), {"scam-exposed": ["coin-noir-cartoon"]})


class ShuffleTest(Folders):
    """A genre with several styles shuffles between them (Harish, 2026-12-27)."""

    def setUp(self):
        super().setUp()
        for i in "abcd":
            skill(self.root, f"style-{i}", f"Style {i}")
        p = mock.patch.object(styles, "ROOT", self.root)
        p.start()
        self.patches.append(p)
        self.hist = []

    def reel(self, genre="rich", reason="the default style"):
        (self.root / "history.json").write_text(json.dumps(self.hist))
        s, why, by_genre = styles.for_genre(styles.load()["retro-tv"], reason, genre)
        self.hist.append({"reel_genre": genre, "reel_visual_style": s["id"]})
        return s["id"], why, by_genre

    def test_two_styles_take_turns_whatever_other_genres_do(self):
        self.settings(genre_styles={"rich": ["style-a", "style-b"], "other": "style-a"})
        got = []
        for _ in range(12):
            got.append(self.reel()[0])
            self.assertEqual(self.reel("other"), ("style-a", "the style set for this genre", True))
        self.assertEqual(set(got), {"style-a", "style-b"})
        self.assertTrue(all(x != y for x, y in zip(got, got[1:])))

    def test_a_longer_list_is_mixed_and_even(self):
        ids = ["style-a", "style-b", "style-c", "style-d"]
        self.settings(genre_styles={"rich": ids})
        got = [self.reel()[0] for _ in range(80)]
        self.assertEqual(set(got), set(ids))
        self.assertTrue(all(len(set(got[i:i + 3])) == 3 for i in range(78)))   # none within two Reels of its last turn
        self.assertGreater(len({tuple(got[i:i + 4]) for i in range(0, 80, 4)}), 1)   # and no fixed order

    def test_a_deleted_style_drops_out(self):
        self.settings(genre_styles={"rich": ["gone", "style-b"], "empty": ["gone"], "odd": [None, 3]})
        self.assertEqual(styles.genre_styles(), {"rich": ["style-b"]})
        self.assertEqual(self.reel()[:2], ("style-b", "the style set for this genre"))
        self.assertEqual(self.reel("empty"), ("retro-tv", "the default style", False))

    def test_it_shuffles_styles_not_looks(self):
        self.settings(genre_styles={"rich": ["coin-noir", "style-a"]}, looks={"coin-noir": "coin-noir-cartoon"})
        self.hist = [{"reel_genre": "rich", "reel_visual_style": "coin-noir"}]    # its other look, before the switch
        self.assertEqual([self.reel()[0] for _ in range(2)], ["style-a", "coin-noir-cartoon"])

    def test_a_style_picked_by_hand_still_wins(self):
        self.settings(genre_styles={"rich": ["style-a", "style-b"]})
        self.assertEqual(self.reel(reason="chosen on New post"), ("retro-tv", "chosen on New post", False))


if __name__ == "__main__":
    unittest.main()
