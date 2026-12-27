"""Adaptive Cinematic (Harish, 2026-12-23): no fixed look, belongs to the Viral Trend genre. Blender itself is not needed here."""
import ast
import pathlib
import re
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import reels_blender  # noqa: E402
import styles  # noqa: E402
import viral  # noqa: E402

DIR = ROOT / "reel_styles" / "adaptive-cinematic"


def table(path, name):
    """The keyword names of a module-level dict, read without importing (these files need Blender)."""
    for n in ast.parse((DIR / "scripts" / path).read_text()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == name:
            v = n.value
            if isinstance(v, ast.Dict):
                return {k.value: [q.arg for q in x.keywords] if isinstance(x, ast.Call) else None for k, x in zip(v.keys, v.values)}
            return {k.arg: None for k in v.keywords}
    raise AssertionError(name)


class Adaptive(unittest.TestCase):
    def setUp(self):
        self.skill = (DIR / "SKILL.md").read_text()

    def test_it_can_be_the_viral_genres_style(self):
        mock.patch.object(styles, "genre_styles", lambda all_=None: {viral.ID: ["adaptive-cinematic"]}).start()     # the live link is Harish's to change on the dashboard
        self.addCleanup(mock.patch.stopall)
        s, why, by_genre = styles.for_genre(styles.load()["cinematic-real"], "the default style", viral.ID)
        self.assertEqual((s["id"], s["engine"], by_genre), ("adaptive-cinematic", "blender", True))
        picked = styles.load()["coin-noir"]                                  # a style picked by hand still wins
        self.assertEqual(styles.for_genre(picked, "chosen on New post", viral.ID)[0], picked)

    def test_every_start_uses_real_dials(self):
        dials, starts = table("adapt.py", "DIALS"), table("adapt.py", "STARTS")
        for name, used in starts.items():
            self.assertLessEqual(set(used), set(dials), name)
            self.assertIn(f"`{name}`", self.skill)

    def test_the_guide_lists_every_act_and_face(self):
        for what in ("ACTS", "FACES"):
            for name in table("actor.py", what):
                if name not in ("still",):
                    self.assertTrue(re.search(rf"\b{name}\b", self.skill), name)

    def test_fonts_are_in_the_repo(self):
        for n in ast.parse((DIR / "scripts/typography.py").read_text()).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FONTS":
                for f in ast.literal_eval(n.value).values():
                    self.assertTrue((DIR / "assets" / f).is_file(), f)

    def test_brief_carries_the_trends_visual_identity_and_no_earlier_look(self):
        notes = viral.clean_study({"beats": [{"from": 0, "to": 2, "seen": "a town"}], "visual": {
            "medium": "a block-building game", "signature": "block people", "colour_light": "bright noon", "made_up": "x"}})
        self.assertEqual(set(notes["visual"]), {"medium", "signature", "colour_light"})
        t = {"id": "t1", "name": "In this town", "stage": "emerging", "study": notes}
        chosen = {"recreate": t, "genre": {"id": viral.ID, "name": "Viral Trend", "prompt": "Make it."}, "style": styles.load()["adaptive-cinematic"]}
        old = [{"format": "reel", "reel_visual_style": "adaptive-cinematic", "topic": "an old topic"}]
        text = reels_blender.brief(chosen, old)
        for want in ("a block-building game", "Fans know it by".lower(), "VISUAL LANGUAGE"):
            self.assertIn(want, text)
        self.assertNotIn("an old topic", text)

    def test_a_study_without_a_visual_part_still_works(self):
        self.assertEqual(viral.clean_study({"beats": []})["visual"], {})


if __name__ == "__main__":
    unittest.main()
