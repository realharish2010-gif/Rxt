"""Keeps the calendar run's write credentials away from code Claude wrote (2026-12-15, CodeRabbit).

The Generate step runs Blender scene.py / scene.js that Claude wrote, and Claude Code itself runs
shell commands there. So that step holds no git credentials (calendar.yml checks out with
persist-credentials: false), and:

  python reel_guard.py hand-over   just before Generate: writes the render helpers' token (GH_TOKEN)
                                   to a private file that render_farm.load_token() reads once and
                                   deletes, and notes which processes are already running
  python reel_guard.py reap        right after Generate: stops anything that step left running
                                   (a stray background process could otherwise read the
                                   credentials the later, trusted steps use) and removes the
                                   token file if it is still there

The trusted steps after that (commit, publish) get push access from calendar.yml's
"Let the steps below push" step.
"""
import os
import pathlib
import signal
import sys

TEMP = pathlib.Path(os.environ.get("RUNNER_TEMP") or "/tmp")
TOKEN_FILE = TEMP / "rxt-render-token"
SNAPSHOT = TEMP / "rxt-processes-before-reel"


def _procs():
    """{(pid, start time)} of this user's processes (start time tells a reused pid apart)."""
    me, out = os.getuid(), set()
    for d in pathlib.Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            if d.stat().st_uid != me:
                continue
            stat = (d / "stat").read_text()
            start = stat.rsplit(")", 1)[1].split()[19]  # field 22: start time
            out.add((int(d.name), start))
        except (OSError, IndexError):
            continue  # gone already
    return out


def _ancestors():
    pids, pid = set(), os.getpid()
    while pid > 1:
        pids.add(pid)
        try:
            pid = int((pathlib.Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return pids


def hand_over():
    token = os.environ.get("GH_TOKEN", "").strip()
    if token:
        old = os.umask(0o077)
        try:
            TOKEN_FILE.write_text(token)
        finally:
            os.umask(old)
        TOKEN_FILE.chmod(0o600)
    SNAPSHOT.write_text("\n".join(f"{p} {s}" for p, s in sorted(_procs())))
    out = os.environ.get("GITHUB_ENV")
    if out and token:  # the path only, never the token
        with open(out, "a") as f:
            f.write(f"RXT_GH_TOKEN_FILE={TOKEN_FILE}\n")
    print("Render token handed over" if token else "No render token (helpers off)")


def reap():
    TOKEN_FILE.unlink(missing_ok=True)
    if not SNAPSHOT.exists():
        print("No process snapshot: the Reel step did not run")
        return
    before = {(int(p), s) for p, s in (line.split() for line in SNAPSHOT.read_text().split("\n") if line.strip())}
    keep = _ancestors()
    stray = sorted(p for p, s in _procs() - before if p not in keep)
    for pid in stray:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    SNAPSHOT.unlink(missing_ok=True)
    print(f"Stopped {len(stray)} process(es) left over from the Reel step" if stray else "Nothing left running")


if __name__ == "__main__":
    {"hand-over": hand_over, "reap": reap}[sys.argv[1]]()
