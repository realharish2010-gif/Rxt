"""Ready-made places for a Reel style (Harish, 2026-12-25, for the Photorealism style).

Every other style builds new places for each Reel. A style with a places/ folder films in places that
were built once, in far more detail than one Reel could pay for. Such a place is

    reel_styles/<style>/places/<id>/
        place.json      its spots, light, look and where its data is
        world.py        optional: what moves in it (crowd, steam ...)

Those files are on main. The 3D data (models and pictures, hundreds of MB, and partly under licences that
do not allow handing the models out) is not: it would slow every run of the bot down. It is one encrypted
archive, cut into parts, in a commit of its own on this repo's branch `places-data`. place.json names it:

    "data": {"commit": "<sha>", "file": "times_square-1.bin", "sha256": "...", "bytes": 123}

A machine fetches the places a Reel's scene.py names (that one commit each, nothing else), unlocks them
with the MUSIC_KEY secret (this repo's one key for licensed files, see music_library.py), checks them
against the sha256 and keeps them in ~/.cache/rxt-places/<id>/. This module only downloads and unpacks;
it runs nothing that a scene or a place brings along.

On the calendar run a preview fetches what it needs (reels_blender.run_scene). The helper machines
(render-part.yml) fetch in a step of their own, before any scene code runs, so the scene never sees the key.

Commands (from the repo root):
  python ready_places.py list                               every ready-made place and whether it is here
  python ready_places.py fetch <scene.py or post folder>    the places this Reel names
  python ready_places.py fetch <style>/<place>              one place
  python ready_places.py publish <style>/<place> <data folder> <name>.bin
                                                            lock a finished place's data (needs MUSIC_KEY), put it
                                                            on the data branch and name it in place.json
"""
import ast
import base64
import contextlib
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).parent
STYLES = ROOT / "reel_styles"
ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
CIPHER = ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-pass", "env:MUSIC_KEY"]
READY = ".ready"   # inside a fetched place: the sha256 it came from
PART = 45_000_000  # GitHub takes files up to 100 MB and starts to grumble at 50
BRANCH = "places-data"


def home():
    return pathlib.Path(os.environ.get("RXT_PLACES") or pathlib.Path.home() / ".cache" / "rxt-places")


def catalog(style):
    """{place id: its place.json} of a style's ready-made places ({} for a style without any)."""
    out = {}
    for f in sorted((STYLES / style / "places").glob("*/place.json")):
        if ID.match(f.parent.name):
            out[f.parent.name] = json.loads(f.read_text())
    return out


def named(scene, places):
    """The places a scene.py uses: every "place" or "place/spot" string in it. The file is only read."""
    found = []
    for node in ast.walk(ast.parse(pathlib.Path(scene).read_text())):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            pid = node.value.split("/")[0].strip()
            if pid in places and pid not in found and re.fullmatch(r"[\w-]+(/[\w-]+)?", node.value.strip()):
                found.append(pid)
    return found


def here(pid, info):
    """Is this version of the place on this machine? A folder without data in place.json is a place
    someone is working on: whatever is there counts."""
    folder = home() / pid
    want = (info.get("data") or {}).get("sha256")
    if not want:
        return folder.is_dir()
    try:
        return (folder / READY).read_text().strip() == want
    except OSError:
        return False


@contextlib.contextmanager
def _lock(pid):
    """One fetch of a place at a time on this machine."""
    home().mkdir(parents=True, exist_ok=True)
    with open(home() / f"{pid}.lock", "w") as f:
        try:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        except ImportError:   # Windows: no lock, one person's own machine
            pass
        yield


def _parts(name, have):
    """The parts of a locked file among the file names `have`, in order: <name>.00, <name>.01 ..."""
    parts = sorted(n for n in have if re.fullmatch(re.escape(name) + r"\.\d\d", n))
    if not parts or parts != [f"{name}.{i:02d}" for i in range(len(parts))]:
        raise RuntimeError(f"{name} is not complete in its commit")
    return parts


def _git(folder, *args, **kw):
    return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, **kw).stdout


def _auth():
    """git options that let a GitHub machine into the repo with its token."""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token or not os.environ.get("GITHUB_ACTIONS"):
        return []
    return ["-c", "http.extraheader=Authorization: Basic " + base64.b64encode(f"x-access-token:{token}".encode()).decode()]


def _download(data, folder, tries=4):
    """Brings the one commit that holds a locked place into `folder` (a bare repo). Returns a function that yields its bytes."""
    repo = os.environ.get("GITHUB_REPOSITORY") or "realharish2010-gif/rxt"
    if not re.fullmatch(r"[0-9a-f]{40}", data["commit"]):
        raise RuntimeError("place.json names no commit")
    _git(folder, "init", "-q", "--bare")
    for n in range(tries):
        try:
            _git(folder, *_auth(), "fetch", "-q", "--depth", "1", f"https://github.com/{repo}.git", data["commit"], timeout=900)
            break
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            if n == tries - 1:
                why = (getattr(e, "stderr", b"") or b"").decode(errors="replace").strip().splitlines()[-1:] or [type(e).__name__]
                raise RuntimeError(f"could not download {data['file']}: {why[0][:200]}") from None
            time.sleep(5 * 2 ** n)
    parts = _parts(data["file"], _git(folder, "ls-tree", "--name-only", data["commit"]).decode().split())

    def read():
        for name in parts:
            p = subprocess.Popen(["git", "-C", str(folder), "cat-file", "blob", f"{data['commit']}:{name}"], stdout=subprocess.PIPE)
            while b := p.stdout.read(1 << 20):
                yield b
            if p.wait():
                raise RuntimeError(f"could not read {name}")
    return read


def _unlock(chunks, folder):
    """The bytes of an encrypted archive -> its files in `folder`. Returns the sha256 of what was read."""
    h, problem = hashlib.sha256(), []
    p = subprocess.Popen([*CIPHER, "-d"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def feed():
        try:
            for b in chunks:
                h.update(b)
                p.stdin.write(b)
        except BrokenPipeError:
            pass                                         # openssl gave up: said below
        except Exception as e:
            problem.append(e)
        finally:
            with contextlib.suppress(OSError):
                p.stdin.close()
    t = threading.Thread(target=feed)
    t.start()
    ok = True
    try:
        with tarfile.open(fileobj=p.stdout, mode="r|") as tar:
            tar.extractall(folder, filter="data")
        p.stdout.read()
    except tarfile.TarError:
        ok = False
        p.kill()
    finally:
        p.stdout.close()
        code = p.wait()
        t.join()
    if problem:
        raise problem[0]
    if code or not ok:
        raise RuntimeError("the place could not be unlocked (is MUSIC_KEY the key it was locked with?)")
    return h.hexdigest()


def fetch(style, pid):
    """Makes sure one place is on this machine and returns its folder."""
    info = catalog(style).get(pid)
    if info is None:
        raise RuntimeError(f"no ready-made place {style}/{pid}")
    folder = home() / pid
    if here(pid, info):
        return folder
    data = info.get("data") or {}
    if not data.get("sha256"):
        raise RuntimeError(f"{style}/{pid} has no data yet (place.json \"data\")")
    if not os.environ.get("MUSIC_KEY"):
        raise RuntimeError(f"no MUSIC_KEY secret to unlock the ready-made place {pid}")
    with _lock(pid):
        if here(pid, info):   # another process has just brought it
            return folder
        t0 = time.time()
        tmp = pathlib.Path(tempfile.mkdtemp(prefix=f".{pid}-", dir=home()))
        try:
            locked, new = tmp / "locked", tmp / "place"
            locked.mkdir()
            new.mkdir()
            got = _unlock(_download(data, locked)(), new)
            if got != data["sha256"]:
                raise RuntimeError(f"{data['file']} is not the file place.json names (sha256 {got[:12]}...)")
            (new / READY).write_text(got)
            if folder.is_symlink():
                folder.unlink()
            elif folder.exists():
                shutil.rmtree(folder)
            new.rename(folder)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        print(f"Ready-made place {pid} is here ({int(data.get('bytes') or 0) / 1e6:.0f} MB, {time.time() - t0:.0f}s)", flush=True)
    return folder


def for_scene(style, scene):
    """Fetches the ready-made places a scene.py names. Nothing to do for every other style."""
    places = catalog(style)
    if not places or not pathlib.Path(scene).is_file():
        return []
    try:
        wanted = named(scene, places)
    except SyntaxError:
        return []   # Blender's Python will say what is wrong with it
    for pid in wanted:
        fetch(style, pid)
    return wanted


def picked(pid):
    """The place somebody chose for a Reel on the website ("Make a Reel here"; Harish, 2026-12-30): its place.json with its
    "id" and "style", or None when there is no such place (any more)."""
    for f in sorted(STYLES.glob("*/places")):
        info = catalog(f.parent.name).get(pid)
        if info:
            return {**info, "id": pid, "style": f.parent.name}
    return None


def where(place):
    """The chosen place in a sentence or two, for every step that thinks up the Reel's story."""
    seen = f"{place['about'].rstrip('. ')}, {'indoors' if place.get('indoors') else 'outdoors'}{', in the evening or at night' if place.get('dark') else ''}"
    return (f"THE PLACE IS CHOSEN: this Reel happens in a place that was picked by hand: {place['title']} ({seen}). "
            "The story has to belong there: what people do, want or argue about in exactly such a place.")


def brief(place):
    """The chosen place, for the director."""
    spots = "; ".join(f"`{place['id']}/{s}` ({v['about']})" for s, v in place["spots"].items())
    return (f"{where(place)}\nIts spots: {spots}. Open the Reel there, pay it off there and film at least half of it there, from every side "
            "it has (the film check counts). The other places are only for where the story goes in between. This wins over what the "
            "visual style says about choosing places.")


def usable(style, pid=None):
    """Can this machine film in the style's ready-made places? Returns the problem, or "" when it can. Asked
    before Claude starts on a Reel, so that a missing key or file costs no usage: it brings one place here
    (pid: the one chosen for this Reel)."""
    places = catalog(style)
    if not places:
        return ""
    try:
        fetch(style, pid or min(places, key=lambda p: (not here(p, places[p]), (places[p].get("data") or {}).get("bytes") or 0)))
        return ""
    except Exception as e:
        return str(e)


def credits(style, scene):
    """The sources that have to be named when a Reel films in their data (place.json "credit"), as one line."""
    places = catalog(style)
    if not places:
        return ""
    lines = dict.fromkeys(places[p]["credit"] for p in named(scene, places) if places[p].get("credit"))
    return " ".join(lines)


def pack(style, pid, folder, name, out):
    """Locks a finished place's data folder into the parts of <name> in `out`. Returns the "data" block (without its commit)."""
    if pid not in catalog(style):
        raise SystemExit(f"write reel_styles/{style}/places/{pid}/place.json first")
    if not os.environ.get("MUSIC_KEY"):
        raise SystemExit("MUSIC_KEY is needed to lock the place")
    folder, out = pathlib.Path(folder).resolve(), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen([*CIPHER, "-salt"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def fill():
        with tarfile.open(fileobj=p.stdin, mode="w|") as t:   # the .blend inside is compressed already
            for f in sorted(folder.rglob("*")):
                if f.is_file() and f.name != READY:
                    i = t.gettarinfo(f, f.relative_to(folder).as_posix())
                    i.uid = i.gid = 0
                    i.uname = i.gname = ""
                    with open(f, "rb") as b:
                        t.addfile(i, b)
        p.stdin.close()
    feeder = threading.Thread(target=fill)
    feeder.start()
    h, size, n = hashlib.sha256(), 0, 0
    while b := p.stdout.read(PART):
        (out / f"{name}.{n:02d}").write_bytes(b)
        h.update(b)
        size, n = size + len(b), n + 1
    feeder.join()
    if p.wait():
        raise SystemExit("openssl could not lock the place")
    return {"commit": "", "file": name, "sha256": h.hexdigest(), "bytes": size}


def publish(style, pid, folder, name, branch=BRANCH):
    """Locks a place's data folder, adds it to the data branch as a commit that holds nothing else (older versions stay
    behind it in the history) and names it in place.json. Returns the "data" block."""
    if not re.fullmatch(re.escape(pid) + r"-\d+\.bin", name):
        raise SystemExit(f"call it {pid}-<version>.bin")
    remote = _git(ROOT, "remote", "get-url", "origin").decode().strip()
    who = re.match(r"(.*) <(.*?)>", _git(ROOT, "var", "GIT_COMMITTER_IDENT").decode()).groups()
    with tempfile.TemporaryDirectory(prefix="places-") as t:
        t = pathlib.Path(t)
        data = pack(style, pid, folder, name, t / "parts")
        _git(t, "init", "-q", "--bare", "git")
        repo, tree = t / "git", ""
        for f in sorted((t / "parts").iterdir()):
            tree += f"100644 blob {_git(repo, 'hash-object', '-w', '--', str(f)).decode().strip()}\t{f.name}\n"
            f.unlink()
        tree = _git(repo, "mktree", input=tree.encode()).decode().strip()
        for again in (5, 10, 20, 0):
            tip = _git(repo, *_auth(), "ls-remote", remote, f"refs/heads/{branch}").decode().split()[:1]
            if tip:
                _git(repo, *_auth(), "fetch", "-q", "--depth", "1", "--filter=blob:none", remote, tip[0])
            parent = [x for p in tip for x in ("-p", p)]
            data["commit"] = _git(repo, "-c", f"user.name={who[0]}", "-c", f"user.email={who[1]}", "commit-tree", tree, *parent,
                                  "-m", f"{style}: {name}").decode().strip()
            try:
                _git(repo, *_auth(), "push", "-q", remote, f"{data['commit']}:refs/heads/{branch}")
                break
            except subprocess.CalledProcessError:                         # another place was stored in the meantime: behind that one
                if not again:
                    raise
                time.sleep(again)
    f = STYLES / style / "places" / pid / "place.json"
    text, n = re.subn(r'"data": \{[^{}]*\}', lambda m: '"data": ' + json.dumps(data), f.read_text(), count=1)
    if n:
        f.write_text(text)
    return data


def _style_of(path):
    """(style id, scene.py) of a post folder or its scene.py."""
    p = pathlib.Path(path)
    folder = p if p.is_dir() else p.parent
    return json.loads((folder / "style.json").read_text())["style"], folder / "scene.py"


def main(argv):
    if argv == ["list"]:
        for f in sorted(STYLES.glob("*/places")):
            for pid, info in catalog(f.parent.name).items():
                d = info.get("data") or {}
                print(f"{f.parent.name}/{pid}: {info.get('title', pid)}, {int(d.get('bytes') or 0) / 1e6:.0f} MB, "
                      + ("here" if here(pid, info) else "not fetched"))
    elif len(argv) == 2 and argv[0] == "fetch":
        a = argv[1]
        if re.fullmatch(r"[a-z0-9-]+/[a-z0-9_-]+", a) and (STYLES / a.split("/")[0]).is_dir():
            fetch(*a.split("/"))
        else:
            style, scene = _style_of(a)
            print("Ready-made places: " + (", ".join(for_scene(style, scene)) or "none needed"))
    elif len(argv) == 4 and argv[0] == "publish":
        style, pid = argv[1].split("/")
        print("place.json: " + json.dumps(publish(style, pid, *argv[2:])))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
