"""Helper machines for rendering a 3D Reel (Harish, 2026-12-02: rendering took 70 of 100 minutes).

The calendar run renders the start of the Reel itself and asks GitHub for a few more machines
(workflow render-part.yml) to render the rest at the same time. Each helper renders its frames as
the same JPEGs the calendar run would have made and hands them back as a run artifact; the
calendar run feeds every frame, in order, into the one ffmpeg encode, so the video is the same as
a render on one machine.

Nothing here can cost a post: if a helper can't be started, fails, or is too slow, the calendar
run renders that part itself (see Farm.takeover).

Blender Reels (reels_blender.py) use the same helpers with engine "blender": each one installs
Blender's Python module and renders its stretch of scene.py.

How a helper gets the scene: scene.js is not in git yet while the Reel is being made, so the run
makes a throwaway commit with the post's folder at refs/render/<tag> (not a branch, so nothing
else sees it) and deletes it when the render is done.

Credentials (2026-12-15, CodeRabbit's flag): the Reel step runs code Claude wrote (Blender scene.py,
scene.js), so it gets no git credentials at all. The checkout keeps none, and the token that
starts the helpers reaches this module through a file the workflow writes just before the step
(RXT_GH_TOKEN_FILE). load_token() reads it once, deletes it, and keeps it in this process only:
never in os.environ, a child's environment or a command line, so nothing Claude wrote can read it.
The throwaway commit is made through GitHub's REST API for the same reason (no `git push`).
"""
import base64
import io
import os
import pathlib
import subprocess
import threading
import time
import zipfile

ROOT = pathlib.Path(__file__).parent
WORKFLOW = "render-part.yml"
API = "https://api.github.com"


_TOKEN = None


def load_token():
    """Take the helpers' token out of the file the workflow left (and delete the file), or out of
    GH_TOKEN for a local run (removed from os.environ, so children never inherit it). Call it
    before any code Claude wrote can run; calling again is harmless."""
    global _TOKEN
    path = os.environ.pop("RXT_GH_TOKEN_FILE", "")
    if path:
        f = pathlib.Path(path)
        try:
            _TOKEN = f.read_text().strip() or _TOKEN
        except OSError:
            pass
        f.unlink(missing_ok=True)
    env = os.environ.pop("GH_TOKEN", "")
    _TOKEN = _TOKEN or env.strip() or None
    return bool(_TOKEN)


def available():
    """Helpers only exist inside GitHub Actions, with a token that can start workflows."""
    load_token()
    return bool(os.environ.get("GITHUB_ACTIONS") and _TOKEN and os.environ.get("GITHUB_REPOSITORY"))


def _gh(method, path, **kw):
    import requests
    load_token()
    if not _TOKEN:
        raise RuntimeError("no GitHub token for the render helpers")
    r = requests.request(method, API + path, timeout=kw.pop("timeout", 30), headers={
        "Authorization": "Bearer " + _TOKEN, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "rxt-reel-render"}, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"GitHub {method} {path}: {r.status_code} {r.text[:300]}")
    return r


def _git(*args):
    """Local, read-only git (no network, no credentials)."""
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def _repo():
    return os.environ["GITHUB_REPOSITORY"]


def push_scene(folder, tag):
    """A commit of HEAD plus the post folder (minus videos and stills) at refs/render/<tag>, made
    with GitHub's REST API: upload each file as a blob, a tree on top of HEAD's, a commit, a ref."""
    folder = pathlib.Path(folder).resolve()
    root = ROOT.resolve()
    files = sorted(p for p in folder.rglob("*") if p.is_file()
                   and p.suffix not in (".mp4", ".wav") and "stills" not in p.relative_to(folder).parts
                   and p.stat().st_size < 20e6)
    if len(files) > 150:  # GitHub limits how fast content can be created; render here instead
        raise RuntimeError(f"the post folder has {len(files)} files, too many to send to helpers")
    head, base = _git("rev-parse", "HEAD"), _git("rev-parse", "HEAD^{tree}")
    entries = []
    for p in files:
        blob = _gh("POST", f"/repos/{_repo()}/git/blobs", timeout=120,
                   json={"content": base64.b64encode(p.read_bytes()).decode(), "encoding": "base64"}).json()["sha"]
        entries.append({"path": p.relative_to(root).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    tree = _gh("POST", f"/repos/{_repo()}/git/trees", json={"base_tree": base, "tree": entries}).json()["sha"]
    bot = {"name": "carousel-bot", "email": "carousel-bot@users.noreply.github.com"}
    sha = _gh("POST", f"/repos/{_repo()}/git/commits", json={
        "message": f"Reel scene for render {tag} (throwaway)", "tree": tree, "parents": [head],
        "author": bot, "committer": bot}).json()["sha"]
    _gh("POST", f"/repos/{_repo()}/git/refs", json={"ref": f"refs/render/{tag}", "sha": sha})
    return sha


def drop_scene(tag):
    try:
        _gh("DELETE", f"/repos/{_repo()}/git/refs/render/{tag}")
    except Exception as e:
        if " 404 " in str(e) or " 422 " in str(e):  # never made (the push itself failed)
            return
        print(f"  (could not delete refs/render/{tag}: {e})")


class Farm:
    """Starts the helpers, then lands each helper's frames in `tmp` as NNNNN.jpg.

    parts: {k: (start, end)} for the helpers. takeover(k, start, end) is called (once per part)
    when a helper can't deliver, so the caller renders that part itself."""

    def __init__(self, scene, parts, blur, browsers, tmp, takeover, started_minutes=8, done_minutes=45, engine="web3d", keep_late=False):
        self.scene, self.parts, self.blur, self.browsers = pathlib.Path(scene).resolve(), parts, blur, browsers
        # keep_late: a helper that is slow or waiting for a machine keeps going after this machine took over its
        # part, and whoever is first wins (2026-12-29: one waited 46 minutes, was done in 31 more, and the Reel
        # was lost because its frames were no longer looked at)
        self.keep_late = keep_late
        self.engine = engine  # web3d (scene.js in a browser) or blender (scene.py, reels_blender.py)
        self.tmp, self.takeover = pathlib.Path(tmp), takeover
        self.repo = os.environ["GITHUB_REPOSITORY"]
        self.tag = f"{os.environ.get('GITHUB_RUN_ID', 'local')}-{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}-{int(time.time()) % 100000}"
        self.started_minutes, self.done_minutes = started_minutes, done_minutes
        self.state = {k: "waiting" for k in parts}
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.thread = None

    def title(self, k):
        return f"Render {self.tag} part {k}"

    def start(self):
        """Push the scene and start one helper per part. False if that didn't work (the caller
        then renders everything itself)."""
        try:
            self.sha = push_scene(self.scene.parent, self.tag)
            ref = os.environ.get("GITHUB_REF_NAME") or "main"
            rel = self.scene.relative_to(ROOT.resolve()).as_posix()
            for k, (a, b) in self.parts.items():
                _gh("POST", f"/repos/{self.repo}/actions/workflows/{WORKFLOW}/dispatches", json={"ref": ref, "inputs": {
                    "ref": f"refs/render/{self.tag}", "scene": rel, "start": str(a), "end": str(b),
                    "blur": str(self.blur), "browsers": str(self.browsers), "title": self.title(k), "name": f"frames-{self.tag}-{k}",
                    "engine": self.engine}})
        except Exception as e:
            print(f"::warning::Could not start the render helpers ({str(e)[:300]}); rendering on this machine only")
            drop_scene(self.tag)
            return False
        self.t0 = time.time()
        self.thread = threading.Thread(target=self._watch, daemon=True)
        self.thread.start()
        print(f"  started {len(self.parts)} helper machine(s): " + ", ".join(f"{a}-{b - 1}" for a, b in self.parts.values()), flush=True)
        return True

    def delivered(self, start, end):
        """Did the helper with exactly these frames hand them in?"""
        return any(p == (start, end) and self.state[k] == "done" for k, p in self.parts.items())

    def _give_up(self, k, why, late=False):
        late = late and self.keep_late
        with self.lock:
            if self.state[k] != "waiting":
                if self.state[k] == "late" and not late:
                    self.state[k] = "local"  # this machine has been on it since the helper was late
                return
            self.state[k] = "late" if late else "local"
        print(f"::warning::Render helper {k} {why}; this machine renders frames {self.parts[k][0]}-{self.parts[k][1] - 1} itself")
        run = getattr(self, "runs", {}).get(k)
        if run and not late:
            try:
                _gh("POST", f"/repos/{self.repo}/actions/runs/{run}/cancel")
            except Exception:
                pass
        self.takeover(k, *self.parts[k])

    def _runs(self):
        r = _gh("GET", f"/repos/{self.repo}/actions/workflows/{WORKFLOW}/runs?event=workflow_dispatch&per_page=50").json()
        by_title = {x.get("display_title"): x for x in r.get("workflow_runs", [])}
        return {k: by_title.get(self.title(k)) for k in self.parts}

    def _fetch(self, k):
        name = f"frames-{self.tag}-{k}"
        arts = _gh("GET", f"/repos/{self.repo}/actions/artifacts?name={name}&per_page=5").json().get("artifacts", [])
        arts = [a for a in arts if not a.get("expired")]
        if not arts:
            return False
        z = _gh("GET", f"/repos/{self.repo}/actions/artifacts/{arts[0]['id']}/zip", timeout=300)
        a, b = self.parts[k]
        with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
            names = set(zf.namelist())
            missing = [f for f in range(a, b) if f"{f:05d}.jpg" not in names]
            if missing:
                raise RuntimeError(f"{len(missing)} frames missing from its artifact")
            for f in range(a, b):
                part = self.tmp / f"{f:05d}.helper"  # not .part: this machine may be making the same frame
                part.write_bytes(zf.read(f"{f:05d}.jpg"))
                part.rename(self.tmp / f"{f:05d}.jpg")
        return True

    def _watch(self):
        try:
            self._watch_loop()
        except Exception as e:  # never leave the render waiting on a helper nobody is watching
            for k in self.parts:
                self._give_up(k, f"could not be watched ({str(e)[:200]})")

    def _watch_loop(self):
        self.runs, self.empty = {}, {}
        while not self.stop.is_set() and any(s in ("waiting", "late") for s in self.state.values()):
            mins = (time.time() - self.t0) / 60
            try:
                runs = self._runs()
            except Exception as e:
                print(f"  (could not read helper runs: {str(e)[:200]})")
                runs = {}
            for k, run in runs.items():
                if self.state[k] not in ("waiting", "late"):
                    continue
                if run:
                    self.runs[k] = run["id"]
                if run and run["status"] == "completed":
                    if run.get("conclusion") != "success":
                        self._give_up(k, f"failed ({run.get('conclusion')}, {run.get('html_url')})")
                        continue
                    try:
                        if self._fetch(k):
                            with self.lock:
                                if self.state[k] in ("waiting", "late"):
                                    self.state[k] = "done"
                                    print(f"  helper {k} delivered frames {self.parts[k][0]}-{self.parts[k][1] - 1} ({mins:.1f} min)", flush=True)
                        else:  # finished, but its artifact isn't listed yet: try again for a minute
                            self.empty[k] = self.empty.get(k, 0) + 1
                            if self.empty[k] > 4:
                                self._give_up(k, "finished without sending its frames")
                    except Exception as e:
                        self._give_up(k, f"sent frames that could not be used ({str(e)[:200]})")
                elif self.state[k] == "late":
                    continue
                elif (not run or run["status"] in ("queued", "waiting", "pending", "requested")) and mins > self.started_minutes:
                    self._give_up(k, f"had not started after {self.started_minutes} minutes", late=True)
                elif mins > self.done_minutes:
                    self._give_up(k, f"was not done after {self.done_minutes} minutes", late=True)
            self.stop.wait(15)

    def close(self):
        self.stop.set()
        for k, s in self.state.items():
            if s in ("waiting", "late") and self.runs.get(k):
                try:
                    _gh("POST", f"/repos/{self.repo}/actions/runs/{self.runs[k]}/cancel")
                except Exception:
                    pass
        drop_scene(self.tag)
