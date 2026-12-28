"""Kaasu vs Velli as numbered episodes with a running score (Harish, 2026-12-28)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import genres  # noqa: E402
import main  # noqa: E402
import reels  # noqa: E402
import reels3d  # noqa: E402
import reels_blender  # noqa: E402
import rejected  # noqa: E402
import series  # noqa: E402
import slots  # noqa: E402
from intel import hits  # noqa: E402

EARLY = [{"reel_genre": "who-wins", "folder": f} for f in series.EARLIER["who-wins"]]


def episode(n, winner, kaasu, velli, nxt="buy a sofa or rent it?"):
    return {"reel_genre": "who-wins", "folder": f"f{n}", "series": {"episode": n, "winner": winner, "score": {"kaasu": kaasu, "velli": velli}, "next": nxt}}


def meta(winner="velli", nxt="buy a sofa or rent it?", shown=("Episode 3", "Kaasu 2 - 1 Velli", "Next: buy a sofa or rent it?")):
    return {"topic": "T", "hook": "₹50 lakh each", "caption": "c", "on_screen": list(shown), "cta": "Velli wins by ₹500!", "series": {"winner": winner, "next": nxt}}


SCENE = "ov.text('Episode 3', 'label')\nov.text('Kaasu 2 - 1 Velli')\nov.text('Next: buy a sofa')\nov.text('or rent it?')\n"


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(series, "PUBLISHED", self.dir / "published.json"))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.posted(*EARLY)

    def posted(self, *items):
        (self.dir / "published.json").write_text(json.dumps(items))

    def reel(self, m, scene=SCENE, name="scene.py"):
        out = self.dir / "reel"
        out.mkdir(exist_ok=True)
        (out / "series.json").write_text(json.dumps(series.state("who-wins")))
        (out / "meta.json").write_text(json.dumps(m))
        (out / name).write_text(scene)
        return out


class StateTest(Case):
    def test_the_two_posted_races_count(self):
        """Both were won by Kaasu, so this is episode 3 at 2 - 0 and Velli is due a win."""
        s = series.state("who-wins")
        self.assertEqual((s["episode"], s["score"], s["next"], s["due"]), (3, {"kaasu": 2, "velli": 0}, None, "velli"))

    def test_it_goes_on_from_the_newest_posted_episode(self):
        self.posted(*EARLY, episode(3, "velli", 2, 1), {"reel_genre": "hot-take"})
        s = series.state("who-wins")
        self.assertEqual((s["episode"], s["score"], s["next"], s["due"]), (4, {"kaasu": 2, "velli": 1}, "buy a sofa or rent it?", None))
        self.assertIn("buy a sofa or rent it?", series.prompt_block(s))

    def test_a_number_published_twice_changes_nothing(self):
        self.posted(*EARLY, episode(3, "velli", 2, 1), episode(4, "velli", 2, 2), episode(3, "kaasu", 3, 0))
        s = series.state("who-wins")
        self.assertEqual((s["episode"], s["score"]), (5, {"kaasu": 2, "velli": 2}))

    def test_a_new_account_starts_at_one(self):
        self.posted()
        self.assertEqual((series.state("who-wins")["episode"], series.state("who-wins")["due"]), (1, None))


class CheckTest(Case):
    def test_a_right_episode_passes(self):
        self.assertEqual(series.check(self.reel(meta())), [])
        self.assertEqual(series.tag(series.state("who-wins"), meta()),
                         {"episode": 3, "winner": "velli", "score": {"kaasu": 2, "velli": 1}, "next": "buy a sofa or rent it?"})

    def test_a_web_3d_scene_is_read_too(self):
        out = self.reel(meta(), "t('Episode 3'); t('Kaasu 2 - 1 Velli'); t('Next: buy a sofa or rent it?')", "scene.js")
        (out / "scene.py").unlink(missing_ok=True)
        self.assertEqual(series.check(out), [])

    def test_wrong_ones_are_named(self):
        for m, scene, word in ((meta("kaasu"), SCENE, "Kaasu 3 - 0 Velli"), (meta(), SCENE.replace("Episode 3", "Episode 31"), "Episode 3"),
                               (meta(nxt=""), SCENE, "next"), ({**meta(), "series": None}, SCENE, "winner")):
            self.assertIn(word, " ".join(series.check(self.reel(m, scene))))

    def test_other_reels_are_not_checked(self):
        self.assertEqual(series.check(self.dir), [])

    def test_the_director_sees_it_in_the_text_check(self):
        for m, want in ((meta(), "TEXT_CHECK PASS"), (meta("kaasu"), "TEXT_CHECK FAIL")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                reels_blender.text_cli(self.reel(m))
            self.assertIn(want, out.getvalue())
            self.assertEqual("PASS" in out.getvalue(), "PASS" in want)


class PipelineTest(Case):
    def build(self, *metas):
        """reels3d.build with a pretend Claude that hands in one meta per try."""
        todo, said = list(metas), []

        def direct(outdir, chosen, history, remake, feedback, **kw):
            said.append(feedback)
            m = todo.pop(0)
            (outdir / "meta.json").write_text(json.dumps(m))
            (outdir / "scene.py").write_text(SCENE)
            return m
        chosen = {"genre": {"id": "who-wins"}, "series": series.state("who-wins")}
        with mock.patch.object(reels3d, "claude_available", lambda: True), mock.patch.object(reels3d, "pick_model", lambda: "m"), \
                mock.patch.object(rejected, "hold", lambda *a: said.append(a[2])), mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            return reels3d.build([], chosen, None, self.dir / "out", director=direct, scene_name="scene.py", renderer=lambda o, l: {}), said

    def test_a_wrong_score_goes_back_once(self):
        made, said = self.build(meta("kaasu"), meta())
        self.assertTrue(made)
        self.assertEqual(said[1], "series")
        self.assertIn("Kaasu 3 - 0 Velli", said[2])

    def make(self, spare=False, genre="who-wins"):
        seen = {}

        def build(h, chosen, ask, outdir, remake=None):
            seen.update(chosen)
            outdir.mkdir(parents=True)
            (outdir / "meta.json").write_text(json.dumps(meta()))
            return {"topic": "T", "caption": "c", "scenes": [{"say": "Win"}]}, {"cover_ms": 1, "engine": "blender"}, {}
        base = {**{d: None for d in main.learning.DIMENSIONS}, "angle": "educational"}
        hit = {"media_id": "1", "views": 1534, "genre": "who-wins", "number": 1, "hook": "H"}
        with mock.patch.object(main, "POSTS", self.dir), mock.patch.object(main, "LATEST", self.dir / "latest.json"), \
                mock.patch.object(main, "HISTORY", self.dir / "history.json"), mock.patch.object(reels, "build", build), \
                mock.patch.object(reels, "can_make", lambda: False), mock.patch.object(hits, "follow_up", lambda h: hit), \
                mock.patch.object(slots, "day_plans", lambda: {"from": {"2026-12-01": {"midday": {"format": "reel"}}}}), \
                mock.patch.object(genres, "load", lambda: {g: {"id": g, "name": g, "prompt": "P"} for g in ("who-wins", "hot-take")}), \
                mock.patch.dict(os.environ, {"GENRE": "", "FORMAT": "", "RESTYLE": ""}):
            got = main.make_reel([], dict(base), {}, "" if spare else "midday", "13:00", "2026-12-28", spare=spare)
        return got, seen

    def test_an_episode_is_briefed_and_logged(self):
        got, seen = self.make()
        self.assertTrue(got)
        post = json.loads((self.dir / "latest.json").read_text())
        self.assertEqual(post["series"]["score"], {"kaasu": 2, "velli": 1})
        self.assertIn("series", main.learning.TAGS)                       # so the posted log keeps it
        self.assertIn('"series"', (ROOT / "dashboard/functions/api/[[path]].js").read_text())  # and "Mark as posted" too
        text = reels3d.brief(seen, [])
        self.assertIn("EPISODE 3 OF THE SERIES", text)
        self.assertIn("next episode: same two characters", text)
        self.assertNotIn("new characters, new names", text)

    def test_a_spare_is_never_an_episode(self):
        got, seen = self.make(spare=True)
        self.assertEqual(seen["genre"]["id"], "hot-take")
        self.assertNotIn("series", got["post"])


if __name__ == "__main__":
    unittest.main()
