"""Puts the orchestrator of this folder, that is in Git, in `_local/orchestrator`, where it works. It is the only way in which the installed one changes.

  python3 tools/orchestrator/install.py            install or update
  python3 tools/orchestrator/install.py --check    only compare. It changes nothing

It never touches `runs/` (the pilot, the evidence and the connections) nor a workspace that is there already.
"""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
REPOSITORY = SOURCE.parent.parent
LOCAL = REPOSITORY / "_local"
RUNTIME, ZONE, NOTE = LOCAL / "orchestrator", LOCAL / "workspaces", "INSTALLED.json"
WORKS = ("orchestrator.py", "PROTOCOL.md", "README.md", "roles", "schemas", "pilot", "synthetic", "tests", "tools")      # what is installed. The rest is only of Git
LEFT = (".DS_Store", "__pycache__")


def files(folder, names=None):
    """{path: fingerprint} of plain files. A link is refused."""
    out = {}
    for top in sorted(names if names is not None else [p.name for p in folder.iterdir()] if folder.is_dir() else []):
        p = folder / top
        for f in [p] if not p.is_dir() or p.is_symlink() else sorted(p.rglob("*")):
            if any(x in LEFT for x in f.relative_to(folder).parts):
                continue
            if f.is_symlink() or not (f.is_dir() or f.is_file()):
                sys.exit(f"It is not a plain file, or it is missing: {f}")
            if f.is_file():
                out[f.relative_to(folder).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def fingerprint(what):
    return hashlib.sha256(json.dumps(what, sort_keys=True).encode()).hexdigest()


def compare(a, b):
    return [f"{'missing' if n not in b else 'not of the source' if n not in a else 'different'}: {n}" for n in sorted({*a, *b}) if a.get(n) != b.get(n)]


def put(source, target, names):
    for n in names:
        t = target / n
        t.parent.mkdir(parents=True, exist_ok=True)
        part = t.with_name(t.name + ".part")
        shutil.copyfile(source / n, part)
        os.replace(part, t)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    check = p.parse_args().check
    if SOURCE != REPOSITORY / "tools/orchestrator" or not (REPOSITORY / ".git").exists() or any(x.is_symlink() for x in (LOCAL, RUNTIME, ZONE, RUNTIME / "runs")):
        sys.exit("This program has to be in tools/orchestrator of its repository, and _local cannot be a link")
    wanted, jobs = files(SOURCE, WORKS), sorted(x for x in (SOURCE / "jobs").iterdir() if (x / "job.json").is_file())
    here = lambda: files(RUNTIME, [x.name for x in RUNTIME.iterdir() if x.name not in ("runs", NOTE, *LEFT)] if RUNTIME.is_dir() else [])  # noqa: E731
    if not check:
        for x in (LOCAL, RUNTIME, ZONE):
            x.mkdir(exist_ok=True)
        locks = [open(x) for x in sorted((RUNTIME / "runs").glob("*/lock"))]
        for x in locks:
            try:
                fcntl.flock(x, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                sys.exit("A job is running. Nothing was changed")
        note = RUNTIME / NOTE
        before, now = json.loads(note.read_text())["files"] if note.is_file() else {}, here()
        by_hand = [n for n in now if now[n] not in (before.get(n), wanted.get(n))]
        if by_hand:
            sys.exit("The installed one was changed by hand, and that would be lost. Take it to tools/orchestrator, or put it aside:\n  " + "\n  ".join(by_hand))
        put(SOURCE, RUNTIME, [n for n in wanted if now.get(n) != wanted[n]])
        for n in now:                                             # it was installed by this program, as it is, and the source does not have it any more
            if n not in wanted:
                (RUNTIME / n).unlink()
        part = note.with_name(NOTE + ".part")
        part.write_text(json.dumps(dict(at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), fingerprint=fingerprint(wanted), files=wanted), indent=1) + "\n")
        os.replace(part, note)
        for j in jobs:
            if j.name != "TEMPLATE" and not (ZONE / j.name).exists():
                put(j, ZONE / j.name, files(j))
    wrong = compare(wanted, here())
    print(f"source     {fingerprint(wanted)[:16]}  {len(wanted)} files\ninstalled  {fingerprint(here())[:16]}")
    for x in wrong:
        print("  " + x)
    for j in jobs:
        if j.name != "TEMPLATE":
            other = compare(files(j), files(ZONE / j.name))
            print(f"job {j.name}: " + ("the same as in Git" if not other else "it is not here" if not (ZONE / j.name).exists() else f"{len(other)} differences: " + "; ".join(other[:5])))
            wrong += other
    print("RESULT: " + ("the installed one is the one of the source" if not wrong else "DIFFERENT"))
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
