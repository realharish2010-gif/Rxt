"""A Reel turned down by the on-screen text check tells the second try why (Harish, 2026-12-28)."""
import contextlib
import io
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
import claude_limit  # noqa: E402
import reels3d  # noqa: E402
import reels_blender  # noqa: E402
import styles  # noqa: E402

META = {"topic": "t", "hook": "DANCE SHOW", "caption": "c", "timeline": {"seconds": 10}}
WRAPPED = "def say(words):\n    ov.text(words)\nsay('DANCE SHOW')\n"
LITERAL = "ov.text('DANCE SHOW')\n"


class TextFeedback(unittest.TestCase):
    def reel(self, second):
        """The real build + direct, with a fake Claude that writes a wrapped text call first, then `second`."""
        prompts, briefs = [], []
        with tempfile.TemporaryDirectory(dir=ROOT) as d:
            d = pathlib.Path(d)

            def claude(cmd, env, seconds, model):
                prompts.append(cmd)
                briefs.append((d / "brief.md").read_text())
                (d / "meta.json").write_text(json.dumps(META))
                (d / "scene.py").write_text(second if len(prompts) > 1 else WRAPPED)
                return types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
            out = io.StringIO()
            with mock.patch.object(reels_blender, "brief", lambda *a: "brief"), \
                    mock.patch.object(reels_blender, "ensure_blender", lambda: None), \
                    mock.patch.object(reels_blender, "timeline", lambda *a: None), \
                    mock.patch.object(reels_blender, "keep_art", lambda: None), \
                    mock.patch.object(reels_blender, "render", lambda *a: {}), \
                    mock.patch.object(reels3d, "run_claude", claude), \
                    mock.patch.object(reels3d, "log_usage", lambda *a: None), \
                    mock.patch.object(reels3d, "claude_available", lambda: True), \
                    mock.patch.object(reels3d, "pick_model", lambda: "sonnet"), \
                    mock.patch.object(claude_limit, "blocked_until", lambda *a: None), \
                    mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "REEL_MODEL": ""}), \
                    contextlib.redirect_stdout(out):
                made = reels_blender.build([], {"style": styles.load()["inked-cutout"]}, None, d)
        return made, prompts, briefs, out.getvalue()

    def test_the_second_try_is_told_which_line_failed(self):
        made, prompts, briefs, log = self.reel(LITERAL)
        self.assertTrue(made)
        self.assertEqual(briefs[0], "brief")
        self.assertIn("YOUR LAST VERSION WAS TURNED DOWN", briefs[1])
        self.assertIn("line 2: text must be a plain string", briefs[1])
        self.assertIn("line 2: text must be a plain string", log)

    def test_the_check_is_as_strict_as_before(self):
        made, prompts, _, _ = self.reel(WRAPPED)
        self.assertIsNone(made)
        self.assertEqual(len(prompts), 2)

    def test_claude_is_told_and_allowed_to_run_the_check(self):
        _, prompts, _, _ = self.reel(LITERAL)
        cmd = prompts[0]
        self.assertIn("python reels_blender.py text ", cmd[2])
        self.assertIn("Bash(python reels_blender.py text:*)", cmd[cmd.index("--allowedTools") + 1])

    def test_the_command(self):
        def run(d):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                reels_blender.main(["text", str(d)])
            return out.getvalue()
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            self.assertIn("not written yet", run(d))
            (d / "meta.json").write_text(json.dumps(META))
            (d / "scene.py").write_text(WRAPPED)
            self.assertIn("TEXT_CHECK FAIL", run(d))
            (d / "scene.py").write_text(LITERAL)
            self.assertEqual(run(d).strip(), "TEXT_CHECK PASS")


if __name__ == "__main__":
    unittest.main()
