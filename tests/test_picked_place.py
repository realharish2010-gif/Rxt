"""A Reel in a place that was picked on the website ("Make a Reel here" on the Places page; Harish, 2026-12-30)."""
import json
import os
import pathlib
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import genres
import main
import ready_places
import reels
import reels3d
import reels_blender
import styles
from intel import ai, hooks, recipe

PLACE = "billiard_hall"
HERE = ready_places.picked(PLACE)


class ThePlace(unittest.TestCase):
    def test_it_brings_its_style(self):
        self.assertEqual((HERE["id"], HERE["style"], HERE["title"]), (PLACE, "photorealism", "Brick billiard hall"))
        self.assertIn("photorealism", styles.load())
        for no in ("", "nowhere", "../photorealism", "times_square/crossing"):
            self.assertIsNone(ready_places.picked(no), no)

    def test_the_director_hears_where_to_film(self):
        for pid, p in ready_places.catalog("photorealism").items():
            text = ready_places.brief(ready_places.picked(pid))
            for part in [p["title"], "at least half", *(f"`{pid}/{s}`" for s in p["spots"])]:
                self.assertIn(part, text)
        self.assertIn("indoors", ready_places.where(HERE))
        self.assertIn("night", ready_places.where(ready_places.picked("times_square")))

    def test_that_place_is_brought_before_claude_starts(self):
        with mock.patch.object(ready_places, "fetch") as fetch:
            self.assertEqual(ready_places.usable("photorealism", PLACE), "")
        fetch.assert_called_once_with("photorealism", PLACE)


class Make(unittest.TestCase):
    def make(self, built=None, **env):
        """main.make_reel up to the director, with everything outside replaced."""
        seen = {}

        def build(history, chosen, ask, outdir, remake=None):
            seen.update(chosen)
            return built
        import learning
        base = {**{d: None for d in learning.DIMENSIONS}, "trend": None, "promo_angle": None, "angle": "educational"}
        env = {"GENRE": "auto", "FORMAT": "reel", "STYLE": "auto", "RESTYLE": "", **env}
        with mock.patch.dict(os.environ, env), mock.patch.object(reels, "can_make", lambda: True), mock.patch.object(reels, "build", build), \
                mock.patch("intel.hooks.contest", return_value=None) as contest, mock.patch("intel.recipe.concept", return_value=None) as concept, \
                mock.patch("intel.hits.follow_up", return_value=None), mock.patch("rejected.keep"):
            why = {}
            got = main.make_reel([], base, why, "", None, "2026-12-31", place=HERE)
        return seen, got, contest, concept

    def test_the_reel_is_made_for_that_place(self):
        chosen, got, contest, concept = self.make()
        self.assertIs(got, False)                                     # nothing was built: generate() then stops, see below
        self.assertEqual((chosen["place"]["id"], chosen["style"]["id"]), (PLACE, "photorealism"))
        self.assertEqual(contest.call_args[0][-1]["id"], PLACE)       # the opening lines are written for it ...
        self.assertEqual(concept.call_args[0][0]["place"]["id"], PLACE)          # ... and so is the story
        self.assertIsNone(chosen["recreate"])
        text = reels_blender.brief(chosen, [])
        self.assertIn("THE PLACE IS CHOSEN", text)
        self.assertIn(f"`{PLACE}/bar`", text)

    def test_a_genre_picked_with_it_counts_but_not_viral_trend(self):
        self.assertEqual(self.make(GENRE="plot-twist")[0]["genre"]["id"], "plot-twist")
        self.assertEqual(self.make(GENRE="plot-twist")[0]["style"]["id"], "photorealism")        # not the genre's own style
        self.assertNotEqual(self.make(GENRE="viral-trend")[0]["genre"]["id"], "viral-trend")     # that one brings its own places

    def test_other_reels_are_as_before(self):
        self.assertNotIn("THE PLACE IS CHOSEN", reels3d.brief({"invent": True, "style": styles.load()["photorealism"]}, []))


class Generate(unittest.TestCase):
    def run_it(self, latest=None, **env):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"RESTYLE": "", "OPPORTUNITY": "", "FORMAT": "reel", "SLOT": "", **env}), \
                mock.patch("render_farm.load_token"), mock.patch.object(main, "LATEST", pathlib.Path(d) / "latest.json"), \
                mock.patch.object(main, "HISTORY", pathlib.Path(d) / "history.json"), mock.patch.object(main, "post_queued") as queued, \
                mock.patch.object(main, "already_made", return_value=True), mock.patch.object(main, "write_carousel") as carousel, \
                mock.patch.object(main, "make_reel", return_value=False) as made:
            if latest:
                main.LATEST.write_text(json.dumps(latest))
            try:
                main.generate()
                out = None
            except SystemExit as e:
                out = str(e)
            queued.assert_not_called()                                # one of our own uploads never takes its turn
            carousel.assert_not_called()                              # and it never turns into some other post
            return out, made

    def test_a_reel_there_or_nothing(self):
        out, made = self.run_it(PLACE=PLACE)
        self.assertIn("Brick billiard hall", out)
        self.assertEqual(made.call_args[1]["place"]["id"], PLACE)

    def test_a_place_that_is_gone(self):
        out, made = self.run_it(PLACE="nowhere")
        self.assertIn("nothing made", out)
        made.assert_not_called()

    def test_not_together_with_a_trend(self):
        with mock.patch("intel.trends_ig.get_open", return_value={"id": "x"}):
            out, made = self.run_it(PLACE=PLACE, OPPORTUNITY="x-20261230")
        self.assertIn("only one", out)
        made.assert_not_called()

    def test_a_rerun_publishes_what_the_run_made(self):
        waiting = {"place": PLACE, "posted": False, "run_id": "77", "folder": "f"}
        out, made = self.run_it(waiting, PLACE=PLACE, GITHUB_RUN_ID="77")
        self.assertIsNone(out)
        made.assert_not_called()


class Planning(unittest.TestCase):
    def test_the_hook_and_the_concept_know_the_place(self):
        asked = []

        def ask(prompt, name, check=None):
            asked.append(prompt)
            return []
        with mock.patch.object(ai, "claude_json", ask):
            hooks.write_lines(None, None, None, [], place=HERE)
            recipe._write({"place": HERE}, (), (), [], [])
            hooks.write_lines(None, None, None, [])
            recipe._write({}, (), (), [], [])
        self.assertEqual(["Brick billiard hall" in p for p in asked], [True, True, False, False])

    def test_being_filmed_before_makes_the_place_no_repeat(self):
        story = {"story": "s", "places": "p", "camera": "c", "look": "l", "ending": "e"}
        judged = lambda made, recent: [{**story, "close": {"place": 10, "story": 1, "camera": 1, "look": 1}, "pull": 7, "closest": "x"}]
        with mock.patch.object(recipe, "recent_reels", return_value=[1, 2, 3]), mock.patch.object(ai, "claude_ready", return_value=(True, "")), \
                mock.patch.object(recipe, "_write", return_value=[story]) as write, mock.patch.object(recipe, "_judge", judged), mock.patch.object(recipe.store, "save"):
            self.assertTrue(recipe.concept({"place": HERE}))
            self.assertEqual(write.call_count, 1)
            self.assertTrue(recipe.concept({}))
            self.assertEqual(write.call_count, 3)                     # any other Reel looks for a fresh place once more


class Directing(unittest.TestCase):
    def test_a_scene_somewhere_else_is_turned_down(self):
        """The real build and direct, with a stand-in for Claude that films in another place first."""
        briefs, scenes = [], ['D.place("a", "comfy_cafe/table")\n', f'D.place("a", "{PLACE}/bar")\n']
        with tempfile.TemporaryDirectory(dir=ROOT) as d:
            d = pathlib.Path(d)

            def claude(cmd, env, seconds, model):
                briefs.append((d / "brief.md").read_text())
                (d / "meta.json").write_text(json.dumps({"topic": "t", "hook": "h", "caption": "c", "timeline": {"seconds": 10}}))
                (d / "scene.py").write_text(scenes[len(briefs) - 1])
                return types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
            fake = {"brief": lambda *a: "brief", "ensure_blender": lambda: None, "timeline": lambda *a: None, "keep_art": lambda: None, "render": lambda *a: {}}
            with mock.patch.multiple(reels_blender, **fake), mock.patch.multiple(reels3d, run_claude=claude, log_usage=lambda *a: None, claude_available=lambda: True, pick_model=lambda: "sonnet"), \
                    mock.patch("claude_limit.blocked_until", lambda *a: None), mock.patch.object(ready_places, "usable", return_value="") as usable, \
                    mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "REEL_MODEL": ""}):
                made = reels_blender.build([], {"style": styles.load()["photorealism"], "place": HERE}, None, d)
            self.assertEqual(json.loads((d / "style.json").read_text()), {"style": "photorealism", "place": PLACE})      # read by the film check in Blender
        self.assertTrue(made)
        self.assertEqual(len(briefs), 2)
        self.assertIn(f"never films in `{PLACE}`", briefs[1])
        usable.assert_called_with("photorealism", PLACE)


class TheButton(unittest.TestCase):
    def test_the_workflow_hands_it_on(self):
        text = (ROOT / ".github" / "workflows" / "calendar.yml").read_text()
        self.assertIn("PLACE: ${{ inputs.place }}", text)
        self.assertEqual(text.count("inputs.opportunity != ''"), text.count("inputs.place != ''"))
        self.assertEqual(text.count("inputs.opportunity == ''"), text.count("inputs.place == ''"))

    def test_the_genre_it_leaves_out_exists(self):
        self.assertIn("viral-trend", genres.load())
        self.assertIn('g.id !== "viral-trend"', (ROOT / "dashboard" / "public" / "app.js").read_text())


if __name__ == "__main__":
    unittest.main()
