"""Gemini going silent (2026-12-27: a run hung for almost six hours) must end in a retry or a quick failure."""
import os
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import main  # noqa: E402

KEY = mock.patch.dict(os.environ, {"GEMINI_API_KEY": "k"})


class GeminiTimeout(unittest.TestCase):
    def test_every_request_has_a_time_limit(self):
        genai = mock.MagicMock()  # Google's library is not installed where the tests run
        with KEY, mock.patch.dict(sys.modules, {"google": mock.MagicMock(genai=genai), "google.genai": genai}):
            main.gemini_client()
        self.assertEqual(genai.Client.call_args.kwargs["http_options"], {"timeout": main.GEMINI_TIMEOUT * 1000})

    def test_a_silent_model_hands_over_to_the_backup(self):
        client = mock.Mock()
        client.models.generate_content.side_effect = [TimeoutError("timed out"), mock.Mock(text='{"a": 1}')]
        with mock.patch.object(main, "gemini_client", return_value=client), \
                mock.patch.object(main, "_MODELS", ["first", "backup"]):
            self.assertEqual(main.gemini_json("p"), {"a": 1})
        self.assertEqual([c.kwargs["model"] for c in client.models.generate_content.call_args_list], ["first", "backup"])

    def tries(self, seconds_each):
        """How often a carousel is asked for when every round fails after this many seconds."""
        now = [0.0]

        def ask(*a):
            now[0] += seconds_each
            raise TimeoutError("timed out")

        with mock.patch.object(main, "ask_gemini", side_effect=ask) as asked, \
                mock.patch.object(main.learning, "prompt_block", return_value=""), \
                mock.patch.object(main.time, "monotonic", lambda: now[0]), \
                mock.patch.object(main.time, "sleep", lambda s: now.__setitem__(0, now[0] + s)):
            with self.assertRaises(SystemExit):
                main.write_carousel([], {"content_type": "simple explainer"}, [])
        return asked.call_count

    def test_total_silence_stops_early(self):
        self.assertEqual(self.tries(5 * main.GEMINI_TIMEOUT), 2)  # five models, all silent: about half an hour

    def test_a_busy_gemini_still_gets_all_six_tries(self):
        self.assertEqual(self.tries(10), 6)


if __name__ == "__main__":
    unittest.main()
