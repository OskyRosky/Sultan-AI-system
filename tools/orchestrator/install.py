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
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
REPOSITORY = SOURCE.parent.parent
LOCAL = REPOSITORY / "_local"
RUNTIME, ZONE, NOTE, PROGRAM = LOCAL / "orchestrator", LOCAL / "workspaces", "INSTALLED.json", "orchestrator.py"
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
        fd, part = tempfile.mkstemp(prefix=".install-", dir=t.parent)      # a name that nobody has
        with os.fdopen(fd, "wb") as f:
            f.write((source / n).read_bytes())
        os.chmod(part, 0o644)
        os.replace(part, t)


def plain():
    """None of the places where it reads or writes can be a link. From the outside in: none is opened before it was looked at."""
    runs = RUNTIME / "runs"
    for get in (lambda: (LOCAL, SOURCE / "jobs"), lambda: (RUNTIME, ZONE), lambda: (runs, RUNTIME / NOTE, *(SOURCE / "jobs").iterdir()), lambda: (*(ZONE.iterdir() if ZONE.is_dir() else ()), *(runs.iterdir() if runs.is_dir() else ())), lambda: runs.glob("*/lock")):
        for p in get():
            if p.is_symlink():
                sys.exit(f"It is a link, and it is not followed: {p}")


def quiet(but=()):
    """The locks of all the runs, taken. If one is running, it ends here."""
    held = {}
    for p in sorted(set((RUNTIME / "runs").glob("*/lock")) - set(but)):
        held[p] = os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW))
        try:
            fcntl.flock(held[p], fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("A job is running. Wait until it ends, and install again")
    return held


def installed():
    return files(RUNTIME, [x.name for x in RUNTIME.iterdir() if x.name not in ("runs", NOTE, *LEFT)] if RUNTIME.is_dir() else [])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    check = p.parse_args().check
    if SOURCE != REPOSITORY / "tools/orchestrator" or not (REPOSITORY / ".git").exists():
        sys.exit("This program has to be in tools/orchestrator of its repository")
    plain()
    jobs = sorted(x for x in (SOURCE / "jobs").iterdir() if (x / "job.json").is_file() and x.name != "TEMPLATE")
    wanted = files(SOURCE, WORKS)
    says = dict(fingerprint=fingerprint(wanted), files=wanted, jobs={j.name: fingerprint(files(j)) for j in jobs})
    note = RUNTIME / NOTE
    for j in sorted((SOURCE / "jobs").iterdir()):
        files(j)
    for j in jobs:
        files(ZONE / j.name)                                      # it ends here if there is a link inside
    if not check:
        held = quiet()                                            # before anything is written
        old = json.loads(note.read_text()) if note.is_file() else {}
        before, now = old.get("files", {}), installed()
        if old and fingerprint({k: v for k, v in old.items() if k != "seal"}) != old.get("seal"):
            sys.exit(f"{NOTE} was changed by hand. Put it aside")
        by_hand = [n for n in now if now[n] not in (before.get(n), wanted.get(n))] + [f"{n} (deleted)" for n in before if n not in now and n in wanted and n != PROGRAM]
        if by_hand:
            sys.exit("The installed one was changed by hand, and that would be lost. Take it to tools/orchestrator, or put it aside with its INSTALLED.json:\n  " + "\n  ".join(by_hand))
        for x in (LOCAL, RUNTIME, ZONE):
            x.mkdir(exist_ok=True)
        (RUNTIME / PROGRAM).unlink(missing_ok=True)               # without it nothing can be started. It is put back at the end; if this is interrupted, by installing again
        held |= quiet(held)                                       # and what was started just before
        put(SOURCE, RUNTIME, [n for n in wanted if now.get(n) != wanted[n] and n != PROGRAM])
        for n in now:                                             # it was installed by this program, as it is, and the source does not have it any more
            if n not in wanted:
                (RUNTIME / n).unlink()
        for j in jobs:
            if not (ZONE / j.name).exists():
                put(j, ZONE / j.name, files(j))
        put(SOURCE, RUNTIME, [PROGRAM])
        fd, part = tempfile.mkstemp(prefix=".install-", dir=LOCAL)
        with os.fdopen(fd, "w") as f:
            new = dict(at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **says)
            f.write(json.dumps(dict(**new, seal=fingerprint(new)), indent=1) + "\n")
        os.replace(part, note)
    now = installed()
    wrong = compare(wanted, now)
    print(f"source     {fingerprint(wanted)[:16]}  {len(wanted)} files\ninstalled  {fingerprint(now)[:16]}")
    if not note.is_file() or {k: v for k, v in json.loads(note.read_text()).items() if k not in ("at", "seal")} != says:
        wrong.append(f"{NOTE} is missing or it is of another version")
    for x in wrong:
        print("  " + x)
    for j in jobs:
        other = compare(files(j), files(ZONE / j.name))
        print(f"job {j.name}: " + ("the same as in Git" if not other else "it is not here" if not (ZONE / j.name).exists() else f"{len(other)} differences: " + "; ".join(other[:5])))
        wrong += other
    print("RESULT: " + ("the installed one is the one of the source" if not wrong else "DIFFERENT"))
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
