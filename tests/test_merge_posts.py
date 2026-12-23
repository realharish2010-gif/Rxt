"""The dashboard's "Mark as posted" pressed on the dashboard while a run is making or posting (merge_posts.py).
Uses real git and the push script straight from the workflows."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import merge_posts  # noqa: E402


def step(workflow, name):
    """The shell of one workflow step, without its waits."""
    text = (ROOT / ".github" / "workflows" / workflow).read_text()
    body = text[text.index(f"- name: {name}\n"):]
    run = re.search(r"\n        run: \|\n((?:          .*\n|\s*\n)+)", body).group(1)
    return textwrap.dedent(run).replace("sleep 5", "sleep 0")


def draft(folder, **more):
    return {"day": "2026-12-23", "folder": folder, "topic": f"Topic {folder}", "slot": "midday",
            "caption": "Save this ₹500", "run_id": folder[-3:], "posted": False, **more}


def entry(folder, at, **more):
    return {"day": "2026-12-23", "folder": folder, "topic": f"Topic {folder}", "media_id": None, "at": at, **more}


OLD, NEW = "2026-12-23_100111", "2026-12-23_180222"
PAST = entry("2026-12-22_100000", "2026-12-22T08:00:00+00:00", media_id="1")
HAND = entry(OLD, "2026-12-23T12:00:00+00:00", by_hand=True)
MARKED = draft(OLD, posted=True, posted_by_hand={"at": HAND["at"], "by": "H"})


class Clash(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", "origin.git")
        self.web, self.run_ = self.tmp / "web", self.tmp / "run"
        self.git(self.tmp, "clone", "-q", "origin.git", "web")
        for f in (".gitattributes", "merge_posts.py"):
            shutil.copy(ROOT / f, self.web / f)
        (self.web / "posts").mkdir()
        self.save(self.web, draft(OLD), [PAST], "start")
        self.git(self.web, "push", "-q", "-u", "origin", "HEAD:main")
        self.git(self.tmp, "clone", "-q", "-b", "main", "origin.git", "run")

    def git(self, cwd, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True,
                              capture_output=True, text=True).stdout

    def save(self, repo, latest, log, msg=None):
        (repo / "posts/latest.json").write_text(json.dumps(latest, indent=2, ensure_ascii=repo != self.web))
        (repo / "posts/published.json").write_text(json.dumps(log, indent=2, ensure_ascii=repo != self.web))
        if msg:
            self.git(repo, "add", "-A")
            self.git(repo, "commit", "-qm", msg)

    def mark(self, latest=MARKED, log=(PAST, HAND)):
        self.save(self.web, latest, list(log), "Mark posted by hand")
        self.git(self.web, "push", "-q", "origin", "HEAD:main")

    def push(self, workflow, *names):
        script = "\n".join(f"( {step(workflow, n)}\n)" for n in names)
        # the steps run with the job's python; ${{ }} is filled in by GitHub
        script = re.sub(r"\$\{\{.*?\}\}", "midday", script)
        env = {**os.environ, "GH_TOKEN": "x", "PATH": f"{pathlib.Path(sys.executable).parent}:{os.environ['PATH']}"}
        return subprocess.run(["bash", "-ec", script], cwd=self.run_, env=env, capture_output=True, text=True)

    def on_main(self):
        return [json.loads(self.git(self.tmp / "origin.git", "show", f"main:posts/{f}.json"))
                for f in ("latest", "published")]

    LET_PUSH = "Let the steps below push (Claude's scene code has stopped)"

    def test_marked_while_the_next_post_was_being_made(self):
        self.mark()
        self.save(self.run_, draft(NEW), [PAST])
        r = self.push("calendar.yml", self.LET_PUSH, "Commit slides")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        latest, log = self.on_main()
        self.assertEqual(latest, draft(NEW))
        self.assertEqual(log, [PAST, HAND])
        # and the run goes on to post the new one
        done = entry(NEW, "2026-12-23T15:30:00+00:00", media_id="2")
        self.save(self.run_, draft(NEW, posted=True), log + [done])
        r = self.push("calendar.yml", "Save posted state")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.on_main(), [draft(NEW, posted=True), [PAST, HAND, done]])

    def test_marked_while_the_same_post_was_going_out(self):
        self.mark()
        done = entry(OLD, "2026-12-23T12:01:00+00:00", media_id="2")
        self.save(self.run_, draft(OLD, posted=True), [PAST, done])
        r = self.push("publish.yml", "Save posted state")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.on_main(), [draft(OLD, posted=True), [PAST, done]])

    def test_a_failed_publish_keeps_the_hand_mark(self):
        self.mark()
        self.save(self.run_, draft(OLD, blocked={"at": "x", "error": "y"}), [PAST])
        r = self.push("publish.yml", "Save posted state")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.on_main(), [MARKED, [PAST, HAND]])

    def test_any_other_clash_still_stops(self):
        other = draft("2026-12-23_170333")
        self.mark(other, [PAST])
        self.save(self.run_, draft(NEW), [PAST])
        r = self.push("calendar.yml", self.LET_PUSH, "Commit slides")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.on_main()[0], other)


class Log(unittest.TestCase):
    def test_facebook_results_and_a_hand_mark(self):
        fb = {**PAST, "crossposts": {"facebook": {"id": "9"}}}
        self.assertEqual(merge_posts.merge_published([PAST], [PAST, HAND], [fb]), [fb, HAND])

    def test_both_changed_one_entry(self):
        with self.assertRaises(merge_posts.Clash):
            merge_posts.merge_published([PAST], [{**PAST, "x": 1}], [{**PAST, "x": 2}])


if __name__ == "__main__":
    unittest.main()
