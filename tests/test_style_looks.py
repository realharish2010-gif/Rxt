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


class LooksTest(unittest.TestCase):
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
        self.assertEqual(styles.genre_styles(), {"scam-exposed": "coin-noir-cartoon"})


if __name__ == "__main__":
    unittest.main()
