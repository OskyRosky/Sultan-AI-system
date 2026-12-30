#!/usr/bin/env python3
"""Coordinates two agents on isolated copies: Claude Code implements and Codex audits. The owner decides.

  python3 orchestrator.py check [--live]           versions, sign-in and isolation. --live makes one tiny call to each agent
  python3 orchestrator.py run JOB --credits-off    start a job, or go on with one that stopped
  python3 orchestrator.py status [RUN]             where it is
  python3 orchestrator.py stop RUN                 ask it to stop; `run` goes on from there
  python3 orchestrator.py approve RUN "WORDS"      the owner opens a gate or answers a question
  python3 orchestrator.py accept RUN "WORDS"       the owner accepts what was delivered
  python3 orchestrator.py verify RUN               the evidence has not been altered
  python3 orchestrator.py connect FOLDER "WORDS"   the owner lets it take work from one workspace. Only after he has accepted the pilot
  python3 orchestrator.py authorize FOLDER "WORDS" the owner authorizes the job of that workspace, exactly as it is now

Standard library only. It never commits, pushes, installs nor pays. The rules are in PROTOCOL.md.
"""
import argparse
import contextlib
import fcntl
import fnmatch
import hashlib
import json
import os
import pwd
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(pwd.getpwuid(os.getuid()).pw_dir)             # of the user, and not of a variable
RUNS = HERE / "runs"
VERSION = 2
PILOT, REGISTRY = "pilot-examples", "_connections"       # nothing outside this folder until the owner accepts the pilot, connects a workspace and authorizes its job
# The only two jobs that need no connection: they are part of the program, exactly as they are here. Changing one letter of them closes it.
BUNDLED = dict(pilot="a80f86551274f27090f17261fcf84bf8cc0f9afa10bd2824341c64d7b1eb1adc", synthetic="f2e540320dc944edba8ea074304184409e8ec955d732be12eadabd5c02618890")
# The only place inside a repository that is allowed. It is worked out from where this file is: there is no option nor variable for it.
LOCAL, REPOSITORY, ZONE = HERE.parent, HERE.parent.parent, HERE.parent / "workspaces"
WORK = HOME / "Library/Caches/sultan-orchestrator"             # where Claude works: outside every repository, disposable, without evidence
TEMP = Path(os.path.realpath(os.confstr(65537)))               # the temporary folder that macOS gives to this user, whatever TMPDIR says
tempfile.tempdir = str(TEMP)
GIT = "/usr/bin/git"
# A job names these; it never gives a path. What they really are is part of what the owner authorizes.
PYTHONS = dict(own=os.path.realpath(sys.executable), project=str(HOME / "Library/Caches/pypoetry/virtualenvs/sultan-ai-system-4K-uj-RZ-py3.11/bin/python"))
PYTHON_HOMES = (HOME / ".pyenv/versions", HOME / "Library/Caches/pypoetry/virtualenvs", Path("/opt/homebrew/Cellar"), Path("/Library/Frameworks/Python.framework/Versions"), Path("/Library/Developer/CommandLineTools"))
TOOLS = "/Library/Developer/CommandLineTools/usr"
READS = dict(git=(f"{TOOLS}/bin/git", f"{TOOLS}/libexec/git-core", f"{TOOLS}/share/git-core"))
MAX_CORRECTIONS = 3                      # for each stage; a job may ask for fewer, never for more
AGENT_SECONDS, CHECK_SECONDS, TRIES = 20 * 60, 300, 2
ROOM = 85                                # per cent of the included usage. From here on Claude is not called: a call has to fit in what is left
SUPERVISOR = "/Library/Developer/CommandLineTools/usr/bin/python3"      # of the system, not of the user, and never the one of a job
CURRENT = None                           # the run that is going: every program that is started looks at its `stop`
LEASE = None                             # the lock of the run that is going: it is shared with the supervisor of each program that it starts
CLAUDE = dict(model="claude-opus-5-6", effort="medium", minimum=(2, 1, 186))
CODEX = dict(model="gpt-6.2-sol", effort="medium", minimum=(0, 141, 0))
# This is the whole environment of an agent. Nothing is taken from the one of the owner: no key, token, proxy nor address of a database.
PATH = f"/opt/homebrew/bin:{HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
ENVIRONMENT = dict(HOME=str(HOME), PATH=PATH, USER=pwd.getpwuid(os.getuid()).pw_name, LOGNAME=pwd.getpwuid(os.getuid()).pw_name, SHELL="/bin/sh", LANG="en_US.UTF-8", TERM="dumb", TMPDIR=str(TEMP))
ALLOWANCE = re.compile(r"(usage|session|weekly|5-hour|five-hour|opus|message)[\w\s-]{0,20} limit|hit your[\w\s'-]{0,20}limit|limit (reached|will reset)|rate.?limit|quota|out of credits|usage_limit", re.I)
KEYS = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-(?:ant|proj)-[\w-]{16,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|\bxox[abp]-[\w-]{20,}")
# A value written beside the name of a credential, or inside an address. The kinds of file that usually have them are not taken at all.
CREDENTIAL = re.compile(rb"""(?ix)(?:password|passwd|pwd|secret|(?<!wrapped-)token|api[_-]?key|private[_-]?key|credential)s?["']?\]?\s*(?:[:=]\s*|=>\s*)(?:[bruf]{0,2}["']([^"'\n]{4,})["']|([^\s"'(){}\[\],;.]{8,})(?=\s|$))
                            |[a-z][a-z0-9+.-]*://[^/\s:@"']*:([^/\s@"'{}]+)@""")
BARE = re.compile(rb"""(?i)(?:password|passwd|pwd|secret|(?<!wrapped-)token|api[_-]?key|private[_-]?key|credential)s?["']?\]?\s*(?:=>|[:=])\s*([^\s"'`(){}\[\],;<>|]{4,})""")      # without quotes. In Python only a number is a value
KINDS = (".py", ".md", ".sql", ".csv", ".json", ".txt", ".html")
IGNORED = ".DS_Store"                    # written by Finder when somebody looks: never copied, never counted
PRIVATE = ("~/.ssh", "~/.aws", "~/.gnupg", "~/.codex", "~/.claude", "~/.config", "~/Library/Keychains")


class Stop(Exception):
    """The run stops here. `status` and `reason` are written for the owner."""

    def __init__(self, reason, text):
        super().__init__(text)
        self.reason, self.text = reason, text


class Failed(Exception):
    """One call to an agent was no use. It is tried again, and then the run stops."""


# ------------------------------------------------------------------ files and evidence
def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=False, sort_keys=True) + "\n"


def write(path, text):
    """All or nothing, so that an interruption never leaves half a file."""
    part = path.with_name(path.name + ".part")
    part.unlink(missing_ok=True)
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644), "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(part, path)


def refuse(text):
    raise Stop("violation", text)


def finder(info):
    """What Finder leaves is not counted, if it is that and not something with its name."""
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1


def snapshot(folder, no=refuse, look=None):
    """{path: bytes} of the files of a folder. Each one is opened once, without following links, and what is looked at is what was opened.
    `look(folder, names)` sees the names of each folder in the same visit."""
    out = {}

    def fail(e):
        no(f"it cannot be read: {e.filename}")
    for here, dirs, names, fd in os.fwalk(folder, onerror=fail, follow_symlinks=False):
        inside = os.path.relpath(here, folder)
        if look:
            look(inside, [n for n in (*dirs, *names) if n != IGNORED])
        for n in sorted([*dirs, *names]):
            name = n if inside == "." else f"{inside}/{n}"
            info = os.stat(n, dir_fd=fd, follow_symlinks=False)
            if n == IGNORED:
                if not finder(info):
                    no(f"{name} is not a plain file of its own")
                continue
            if n in dirs:
                if not stat.S_ISDIR(info.st_mode):
                    no(f"{name} is a link")
                continue
            try:
                f = os.open(n, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            except OSError:
                no(f"{name} is a link, or cannot be opened")
            with open(f, "rb") as h:
                info = os.fstat(f)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    no(f"{name} is not a plain file of its own")
                out[name] = h.read()
    return out


def prints(files):
    return {n: sha(b) for n, b in files.items()}


def manifest(folder):
    """{path: fingerprint}. A link is refused: it could lead out of the copy."""
    return prints(snapshot(folder))


def is_repository(p):
    return os.path.lexists(p / ".git") or all(os.path.lexists(p / n) for n in ("HEAD", "objects", "refs"))


def away(folder):
    """A place to work: a real folder of this user, and in no repository."""
    p = Path(folder)
    if Path(os.path.realpath(p)) != p or not p.is_dir() or p.stat().st_uid != os.getuid():
        refuse(f"{p} is not a real folder of this user")
    if any(is_repository(x) for x in (p, *p.parents)):
        refuse(f"{p} is inside a repository")
    return p


def version_of(files):
    return sha(dump(files))[:16]


def unlock(folder):
    for p in [folder, *folder.rglob("*")]:
        if not p.is_symlink():
            p.chmod(0o755 if p.is_dir() else 0o644)


def discard(p):
    if p.is_dir() and not p.is_symlink():
        unlock(p)
        shutil.rmtree(p)
    else:
        p.unlink()


def strange(files):
    """What an agent cannot leave in a version, and a job cannot have: hidden names, repositories, or another kind of file."""
    inside = {}
    for n in files:
        parts = n.split("/")
        if any(x.startswith(".") or x.lower().endswith(".git") for x in parts) or not n.lower().endswith(KINDS) and parts[-1] != "HEAD":
            return n
        for i, x in enumerate(parts):
            inside.setdefault("/".join(parts[:i]), set()).add(x)
    return next((f"{k or '.'}/HEAD" for k, v in inside.items() if "HEAD" in v), None)


def write_files(target, files, read_only=False):
    if target.exists():
        unlock(target)
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for name, data in files.items():
        p = target / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    if read_only:                                                 # the folder itself stays open: it may have to be moved to its place
        for p in target.rglob("*"):
            p.chmod(0o555 if p.is_dir() else 0o444)


class Run:
    def __init__(self, name):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name):
            sys.exit("A run is named with letters, digits, - and _")
        self.name, self.folder = name, RUNS / name
        self.evidence, self.versions = self.folder / "evidence", self.folder / "versions"

    def odd(self):
        """What is not a plain file or a real folder of its own, among the places where it writes. It is looked at before touching any."""
        out = []
        for p, folder in ((RUNS, True), (self.folder, True), (self.evidence, True), (self.versions, True), (self.folder / "staging", True),
                          *((self.folder / n, False) for n in ("lock", "STOP", "REPORT.md", "REPORT.md.part", "journal.jsonl", "journal.head", "journal.head.part", "state.json", "state.json.part", "pending.json", "pending.json.part"))):
            if os.path.lexists(p):
                info = p.lstat()
                if not (stat.S_ISDIR(info.st_mode) if folder else finder(info)):
                    out.append(f"{p.name} is not a real {'folder' if folder else 'file'}")
        return out

    @contextlib.contextmanager
    def alone(self):
        """One program at a time writes here; and before anything else, what an interruption left half done is finished."""
        global LEASE
        if self.odd():
            sys.exit("The evidence was altered: " + "; ".join(self.odd()))
        self.folder.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(self.folder / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o644), "w") as lock:
            for left in range(25, -1, -1):                        # the supervisor of one that was killed keeps it until it has ended with everything
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if not left:
                        sys.exit("This job is already running")
                    time.sleep(0.2)
            try:
                self.recover()
            except (Stop, ValueError, KeyError, TypeError, OSError) as e:
                sys.exit(f"The evidence was altered: {e}")
            LEASE = lock.fileno()
            try:
                yield
            finally:
                LEASE = None

    def rows(self):
        return [json.loads(x) for x in self.lines()]

    @property
    def state(self):
        """What the journal says. `state.json` is a copy to be read: nothing is decided with it. The runs of version 1 have only that file, and nothing can be done with them but reading."""
        return self.state_of(self.rows())

    def state_of(self, rows):
        changes = [r["changes"] for r in rows if "changes" in r]
        if not changes:
            f = self.folder / "state.json"
            return json.loads(f.read_text()) if f.is_file() else {}
        out = {}
        for c in changes:
            out.update(c)
        return out

    def save(self, **changes):
        self.note("orchestrator", "state", changes=changes)
        return self.state

    def opened(self, stage):
        """The owner's words for a gate, and not a value of the state."""
        return any(r["actor"] == "owner" and r["event"] == "approved" and r.get("gate") and r["stage"] == stage for r in self.rows())

    def accepted(self):
        """The owner accepted, after the delivery, the version that was delivered; and nothing happened after it."""
        rows = [r for r in self.rows() if r["event"] != "state"]
        last = rows[-1] if rows else {}
        given = next((r for r in reversed(rows) if r["event"] == "delivered"), {})
        return last.get("actor") == "owner" and last.get("event") == "accepted" and bool(last.get("version")) and last["version"] == given.get("version")

    def delivered(self):
        """The version that the journal delivered, if nothing happened after it."""
        rows = [r for r in self.rows() if r["event"] != "state"]
        return rows[-1].get("version") if rows and rows[-1]["event"] == "delivered" else None

    def lines(self):
        f = self.folder / "journal.jsonl"
        text = f.read_text(encoding="utf-8") if f.is_file() else ""
        return text.split("\n")[:-1] if text.endswith("\n") else text.split("\n") if text else []

    def note(self, actor, event, publish=None, changes=None, **data):
        """One more line, tied to the one before. With it go the new state and the piece or version that it names, taken from `staging`.
        It is done when `pending.json` is not there any more. If it is interrupted before, `recover` takes all of it back and the step is done again."""
        lines, f = self.lines(), self.folder / "journal.jsonl"
        if changes is not None:
            data["changes"] = {**changes, "updated": now()}
        row = dict(n=len(lines) + 1, at=now(), actor=actor, event=event, **data, previous=sha(lines[-1]) if lines else "")
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        write(self.folder / "pending.json", dump(dict(size=f.stat().st_size if f.is_file() else 0, line=line, publish=publish)))
        if publish:
            target = self.place(publish)
            target.parent.mkdir(exist_ok=True)
            if os.path.lexists(target):
                raise Stop("altered", f"{publish} was there already")
            os.rename(self.folder / "staging" / target.name, target)
            target.chmod(0o555 if target.is_dir() else 0o444)
        with os.fdopen(os.open(f, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o644), "wb") as j:
            j.write((line + "\n").encode())
            j.flush()
            os.fsync(j.fileno())
        write(self.folder / "journal.head", dump(dict(lines=row["n"], last=sha(line))))
        if changes is not None:
            write(self.folder / "state.json", dump(self.state))
        os.unlink(self.folder / "pending.json")
        if event != "state":
            print(f"[{datetime.now():%H:%M:%S}] {actor}: {event}" + "".join(f" · {k}={v}" for k, v in data.items() if k in ("stage", "round", "version", "result", "reason")), flush=True)

    def place(self, publish):
        """One name, inside `evidence` or `versions`, and nothing else."""
        if not re.fullmatch(r"(evidence|versions)/[A-Za-z0-9][A-Za-z0-9._-]*", publish):
            raise Stop("altered", "a piece is only published in its place")
        return self.folder / publish

    def recover(self):
        """What was interrupted is taken back, whoever wrote it: nothing that is pending is ever taken as good. It can be interrupted as well, and done again."""
        waiting, f, h, s = (self.folder / n for n in ("pending.json", "journal.jsonl", "journal.head", "state.json"))
        if waiting.is_file():
            p = json.loads(waiting.read_text(encoding="utf-8"))
            data = f.read_bytes() if f.is_file() else b""
            before = data[:p["size"]].decode().split("\n")
            lines, last = before[:-1], ""
            rows = [json.loads(x) for x in lines]
            for n, (x, line) in enumerate(zip(rows, lines), 1):
                if x["n"] != n or x["previous"] != last:
                    raise Stop("altered", "the journal is not whole")
                last = sha(line)
            old, new = dict(lines=len(lines), last=last), dict(lines=len(lines) + 1, last=sha(p["line"]))
            head = json.loads(h.read_text()) if h.is_file() else dict(lines=0, last="")
            if len(data) < p["size"] or before[-1] or not (p["line"] + "\n").encode().startswith(data[p["size"]:]) or head not in (old, new) or json.loads(p["line"])["n"] != len(lines) + 1:
                raise Stop("altered", "what was pending does not follow the journal")
            begun = any("changes" in x for x in rows)
            if begun and (not s.is_file() or s.read_text(encoding="utf-8") not in (dump(self.state_of(rows)), dump(self.state_of([*rows, json.loads(p["line"])])))):
                raise Stop("altered", "state.json did not say what the journal says")
            target = self.place(p["publish"]) if p["publish"] else None
            if target and target.name in {x.get("file") for x in rows} | {x.get("version") for x in rows if x["event"] in ("started", "new version")}:
                raise Stop("altered", "what was pending names a piece that was there")
            write(h, dump(old))
            if f.is_file():
                with os.fdopen(os.open(f, os.O_RDWR | os.O_NOFOLLOW), "r+b") as j:
                    j.truncate(p["size"])
                    os.fsync(j.fileno())
            write(s, dump(self.state_of(rows))) if begun else s.unlink(missing_ok=True)
            if target and os.path.lexists(target):
                discard(target)
            os.unlink(waiting)
        if (self.folder / "staging").is_dir():                    # what no line names was never evidence
            discard(self.folder / "staging")

    def stage(self, name):
        """Where a piece is prepared. It is evidence only when a line of the journal names it."""
        place = self.folder / "staging"
        place.mkdir(exist_ok=True)
        return place / name

    def keep(self, actor, kind, text, **data):
        """A piece of evidence: written once, read-only, with its fingerprint in the journal."""
        n = sum("file" in r for r in self.rows()) + 1
        path = self.stage(f"{n:04d}-{kind}")
        path.write_text(text, encoding="utf-8")
        self.note(actor, kind.rsplit(".", 1)[0], publish=f"evidence/{path.name}", file=path.name, sha256=sha(text), **data)

    def problems(self):
        """Why the evidence cannot be trusted. Empty: it can."""
        try:
            return self.look()
        except (ValueError, KeyError, TypeError, OSError) as e:
            return [f"it cannot be read: {type(e).__name__}"]

    def look(self):
        if self.odd():
            return self.odd()
        out, lines, before = [], self.lines(), ""
        files, versions, status = {}, [], None
        if os.path.lexists(self.folder / "pending.json"):
            out.append("a step was interrupted, and is not finished: run the job again")
        for i, line in enumerate(lines, 1):
            row = json.loads(line)
            if row["n"] != i or row["previous"] != before:
                out.append(f"line {i} of the journal does not follow the one before")
            before = sha(line)
            if "file" in row:
                files[row["file"]] = row["sha256"]
            if row["event"] in ("started", "new version") and row.get("version"):
                versions.append(row["version"])
            status = row.get("changes", {}).get("status", status)
        head = json.loads((self.folder / "journal.head").read_text()) if (self.folder / "journal.head").is_file() else {}
        if head != dict(lines=len(lines), last=before):
            out.append("the journal does not end where it should")
        there = {}
        for p in self.evidence.iterdir() if self.evidence.is_dir() else []:
            plain = finder(p.lstat())
            if p.name != IGNORED or not plain:
                there[p.name] = sha(p.read_bytes()) if plain else "not a plain file"
        for n in sorted({*files, *there}):
            if files.get(n) != there.get(n):
                out.append(f"evidence {n}: " + ("missing" if n not in there else "not in the journal" if n not in files else "altered"))
        folders = {p.name: p for p in self.versions.iterdir() if p.name != IGNORED or not finder(p.lstat())} if self.versions.is_dir() else {}
        for n in sorted({*versions, *folders}):
            if n not in folders:
                out.append(f"version {n}: missing")
            elif n not in versions:
                out.append(f"version {n}: not in the journal")
            elif not whole_version(folders[n]):
                out.append(f"version {n}: altered")
        if status is not None:
            copy_ = json.loads((self.folder / "state.json").read_text()) if (self.folder / "state.json").is_file() else None
            if copy_ != self.state:
                out.append("state.json does not say what the journal says")
        return out


def whole_version(folder):
    """It is what its name says: the same files, no link, and no folder without files."""
    if folder.is_symlink() or not folder.is_dir():
        return False
    try:
        files = manifest(folder)
    except Stop:
        return False
    if not files:
        return False
    parents = {q.as_posix() for n in files for q in Path(n).parents}
    return folder.name.endswith("-" + version_of(files)) and all(p.relative_to(folder).as_posix() in parents for p in folder.rglob("*") if p.is_dir())


def files_of(run, version):
    """The files of a version, compared with its name each time that they are used."""
    files = snapshot(run.versions / version)
    if not version.endswith("-" + version_of(prints(files))):
        raise Stop("altered", f"version {version} is not what it was")
    if strange(files):
        refuse(f"version {version} has {strange(files)}")
    return files


# ------------------------------------------------------------------ calling a program
def program(name):
    """The agent's command. No variable changes it: the tests use `tests/simulated.py`."""
    found = shutil.which(name, path=PATH)
    if not found:
        raise Stop("failure", f"{name} is not installed")
    return [found]


# It stands between this program and what it starts, and it ends the last. If this program ends in any way, even killed, the pipe closes. Then, or when the
# program that it started has ended, it kills everything that was seen below or that is still in its group. Meanwhile it holds the lock of the run.
GUARD = """
import os, select, signal, subprocess, sys, time
fd, me = int(sys.argv[1]), os.getpid()
known = {}
def look():
    rows, below = {}, {}
    p = subprocess.Popen(["/bin/ps", "-axo", "pid=,ppid=,pgid=,stat=,lstart="], stdout=subprocess.PIPE, universal_newlines=True)
    for x in p.communicate()[0].splitlines():
        a = x.split(None, 4)
        if int(a[0]) != p.pid and a[3][0] != "Z":
            rows[int(a[0])] = (int(a[1]), int(a[2]), a[4]); below.setdefault(int(a[1]), []).append(int(a[0]))
    alive = [x for x, when in known.items() if x in rows and rows[x][2] == when]
    todo = [me, *alive, *(x for x in rows if me in rows[x][:2] and x != me)]
    seen = set()
    while todo:
        x = todo.pop()
        if x not in seen:
            seen.add(x); todo += below.get(x, [])
    seen.discard(me)
    for x in seen: known[x] = rows[x][2]
    return seen
p = subprocess.Popen(sys.argv[2:])
code = None
while code is None and not select.select([fd], [], [], 0.25)[0]:
    look(); code = p.poll()
hard = time.time() + (0 if code is not None else 1.5)
while True:
    left = look()
    p.poll()
    if not left: break
    for x in left:
        try: os.kill(x, signal.SIGKILL if time.time() >= hard else signal.SIGTERM)
        except OSError: pass
    time.sleep(0.1)
os._exit(137 if code is None else code if code >= 0 else 128 - code)
"""


def call(command, text, folder, seconds, run=None, temporary=None, watch=None):
    """(code, output, errors). Nothing of it stays alive on time out, on `stop`, on Ctrl-C nor if this program is killed."""
    away(folder)
    run = run or CURRENT
    if run and (run.folder / "STOP").exists():
        raise Stop("manual", "the owner asked it to stop")
    if os.stat(SUPERVISOR).st_uid != 0:
        raise Stop("failure", "the Python of the system is not there")
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as out, tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as err, tempfile.TemporaryFile("w+", encoding="utf-8") as entry:
        entry.write(text)
        entry.seek(0)
        its, ours = os.pipe()
        try:
            p = subprocess.Popen([SUPERVISOR, "-I", "-S", "-c", GUARD, str(its), *command], stdin=entry, stdout=out, stderr=err, cwd=folder, env=ENVIRONMENT | dict(TMPDIR=str(temporary or TEMP)), start_new_session=True,
                                 pass_fds=(its,) if LEASE is None else (its, LEASE))
        except BaseException:
            os.close(ours)
            raise
        finally:
            os.close(its)
        limit, seen = time.monotonic() + seconds, 0
        try:
            while True:
                ended = p.poll() is not None
                if watch:                                         # without moving the place where the other one is writing
                    seen += watch(os.pread(out.fileno(), 1 << 24, seen))
                if ended:
                    break
                if run and (run.folder / "STOP").exists():
                    raise Stop("manual", "the owner asked it to stop")
                if time.monotonic() > limit:
                    raise Failed(f"no answer in {seconds} seconds")
                time.sleep(0.1)
        finally:
            os.close(ours)
            p.wait()                                              # it ends when nothing is left
        out.seek(0)
        err.seek(0)
        return p.returncode, out.read(), err.read()


def events(output):
    """The JSON lines of an agent. What is not JSON is left out."""
    found = []
    for line in output.splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            found.append(value)
    return found


def outside(path, folder):
    p = Path(os.path.expanduser(path))
    p = Path(os.path.realpath(p if p.is_absolute() else folder / p))
    return p != folder and folder not in p.parents


# ------------------------------------------------------------------ the two agents
SYSTEM = ("/System", "/usr/lib", "/usr/share", "/usr/libexec", "/usr/bin", "/bin", "/usr/sbin", "/sbin", "/Library/Apple", "/Library/Preferences", "/Library/Keychains", "/private/etc/ssl", "/private/var/db/timezone",
          "/private/var/db/dyld", "/private/var/db/mds", "/dev")


def box(folder, exec_too=()):
    """The rules of macOS for Claude Code: they hold whatever the program or its model tries. Reading is closed, except the system, its own program, its copy and
    what its sign-in needs; it writes in its copy; it starts no other program. The network stays open, because the model is there."""
    q, home = json.dumps, str(HOME)
    binary = os.path.realpath(program("claude")[0])
    own = f"{home}/.claude/projects/{re.sub(r'[^A-Za-z0-9]', '-', str(folder))}"
    account = f"{home}/.claude.json"
    single = ("/", "/private/etc/hosts", "/private/etc/resolv.conf", "/private/etc/localtime", "/private/etc/passwd", "/Users", home, binary, account, f"{home}/Library/Keychains/login.keychain-db")
    return "\n".join(["(version 1)", "(allow default)", "(deny file-read-data)", "(deny file-write*)", "(deny process-exec*)", "(deny appleevent-send)",
        "(allow process-exec* " + " ".join(f"(literal {q(p)})" for p in (binary, "/usr/bin/security", *exec_too)) + ")",
        "(allow file-read-data " + " ".join([*(f"(literal {q(p)})" for p in single), *(f"(subpath {q(p)})" for p in (*SYSTEM, str(folder.parent), own))]) + ")",
        f'(allow file-write* (subpath {q(str(folder.parent))}) (subpath {q(own)}) (literal "/dev/null") (literal "/dev/tty") (literal "/dev/dtracehelper"))'])


def boxed(folder, command):
    return ["/usr/bin/sandbox-exec", "-p", box(folder), *command]


def claude_command(folder, schema, session):
    rules = dict(disableAllHooks=True, permissions=dict(deny=[f"{t}({p}/**)" for p in PRIVATE for t in ("Read", "Edit")]))
    command = [*program("claude"), "-p", "--model", CLAUDE["model"], "--effort", CLAUDE["effort"], "--output-format", "stream-json", "--verbose",
               "--json-schema", json.dumps(schema), "--tools", "Read,Edit,Write", "--permission-mode", "acceptEdits", "--safe-mode", "--setting-sources", "",
               "--strict-mcp-config", "--disable-slash-commands", "--no-chrome", "--settings", json.dumps(rules)]
    return command + (["--resume", session] if session else [])


def extra_usage():
    """What Claude Code has noted of the account: whether it can go on being paid after the included usage. Only this value is taken from its file."""
    try:
        return json.loads((HOME / ".claude.json").read_text()).get("oauthAccount", {}).get("hasExtraUsageEnabled")
    except (OSError, ValueError, AttributeError):
        return None


def usage(folder):
    """What Claude Code answers to `/usage`: it asks the provider, calls no model and spends nothing."""
    code, output, _ = call(boxed(folder, [*program("claude"), "-p", "/usage", "--output-format", "json", "--tools", "", "--safe-mode", "--setting-sources", "", "--strict-mcp-config", "--no-chrome"]), "", folder, 90, temporary=folder.parent / "tmp")
    try:
        said = json.loads(output)
    except ValueError:
        return ""
    return str(said.get("result")) if not code and isinstance(said, dict) and not said.get("is_error") and said.get("total_cost_usd") == 0 else ""


def included_only(folder):
    """Before each call to the model. A charge is only possible when the included usage has ended: it has to be shown that there is enough left, and that extra usage is off.
    If it is not known, it is not called."""
    if extra_usage() is not False:
        raise Stop("billing", "Claude Code does not say that extra usage is off in the account. Look at it, open `claude` once, and run it again")
    said = usage(folder)
    spent = [int(x) for x in re.findall(r"^Current (?:session|week)[^:\n]*: (\d+)% used", said, re.M)]
    if "using your subscription" not in said or not re.search(r"^Current session: \d+% used", said, re.M) or not re.search(r"^Current week[^:\n]*: \d+% used", said, re.M):
        raise Stop("billing", "Claude Code does not say how much of the included usage is left")
    if max(spent) >= ROOM:
        raise Stop("allowance", f"{max(spent)}% of the included usage of Claude is spent: it is not called from {ROOM}% on")


def money(data):
    """While Claude works: it is stopped as soon as it says so, and not when it ends."""
    if re.search(rb'"isUsingOverage"\s*:\s*true|"overageStatus"\s*:\s*"(?!rejected")', data):
        raise Stop("allowance", "the included usage of Claude has ended")
    if re.search(rb'"apiKeySource"\s*:\s*"(?!none")', data):
        raise Stop("billing", "Claude Code was not using the subscription")
    return data.rfind(b"\n") + 1                                  # half a line is looked at again


def ask_claude(folder, text, schema, session=None, run=None):
    """(answer, session, output). No shell, network, hooks, plugins, MCP nor personal settings; edits only in its folder."""
    included_only(folder)
    code, output, errors = call(boxed(folder, claude_command(folder, schema, session)), text, folder, AGENT_SECONDS, run, temporary=folder.parent / "tmp", watch=money)
    rows = events(output)
    for r in rows:
        info = r.get("rate_limit_info") or {}
        if info.get("isUsingOverage") or info.get("status") == "rejected":
            raise Stop("allowance", "the included usage of Claude has ended")
        for part in ((r.get("message") or {}).get("content") or []) if r.get("type") == "assistant" else []:
            path = (part.get("input") or {}).get("file_path") if isinstance(part, dict) and part.get("type") == "tool_use" else None
            if path and outside(path, folder):
                raise Stop("violation", f"Claude tried to open a file outside its copy: {path}")
    last = next((r for r in reversed(rows) if r.get("type") == "result"), None)
    said = str((last or {}).get("result") or "") + errors[-2000:]
    if last is None or last.get("is_error") or code:
        if ALLOWANCE.search(said):
            raise Stop("allowance", "the included usage of Claude has ended")
        raise Failed(f"Claude ended with an error: {said.strip()[-300:] or code}")
    if [r.get("apiKeySource") for r in rows if r.get("type") == "system" and r.get("subtype") == "init"][:1] != ["none"]:
        raise Stop("billing", "Claude Code did not say that it was using the subscription")
    if not any((r.get("rate_limit_info") or {}).get("overageStatus") == "rejected" for r in rows):
        raise Stop("billing", "the provider did not say that it refuses extra usage")
    if not isinstance(last.get("structured_output"), dict):
        raise Failed("Claude gave no structured answer")
    return last["structured_output"], last.get("session_id"), output


def codex_reads(folder):
    """What the auditor can read: its copy and the system. Nothing can be written, and there is no network."""
    places = {":minimal": "read", str(folder): "read"}
    return ["-c", 'default_permissions="audit"', "-c", "permissions.audit.filesystem={" + ",".join(f"{json.dumps(k)}={json.dumps(v)}" for k, v in places.items()) + "}",
            "-c", "permissions.audit.network.enabled=false"]


def sandboxed(folder, command, reads):
    """The same isolation for a check that may run code written by an agent: it writes in its copy, reads what is said, and has no network."""
    places = {":minimal": "read", **{str(p): "read" for p in reads}, str(folder): "write"}
    rules = ["-c", "permissions.checks.filesystem={" + ",".join(f"{json.dumps(k)}={json.dumps(v)}" for k, v in places.items()) + "}", "-c", "permissions.checks.network.enabled=false"]
    return [*program("codex"), "sandbox", "-P", "checks", "-C", str(folder), *rules, "--", *command]


def python_places(python):
    """Where an interpreter and its packages are. It is worked out without starting it, and only known places are taken."""
    given, real = Path(python), Path(os.path.realpath(python))
    places = [real.parent.parent]
    notes = given.parent.parent / "pyvenv.cfg"
    if notes.is_file():
        home = next((x.split("=", 1)[1].strip() for x in notes.read_text().splitlines() if x.split("=")[0].strip() == "home"), "")
        if Path(os.path.realpath(home)) != real.parent:
            raise Stop("failure", f"{notes} does not say where its Python is")
        places.append(Path(os.path.realpath(given.parent.parent)))
    if not real.is_file() or any(not any(h in p.parents for h in PYTHON_HOMES) for p in places):
        raise Stop("failure", f"the Python of the checks is not in a known place: {real}")
    return [str(p) for p in places]


def runtime(folder):
    """(fingerprint of everything that is there, its signature). A Python runs its packages, its `.pth` files and its libraries, and all of it can be read by the checks:
    all of it counts. What Python itself compiles changes by itself, and is not used: see `python_command`. It is left out only if it is of a file that is there."""
    names, signature = {}, hashlib.sha256()
    if os.path.isfile(folder):
        info = os.lstat(folder)
        return sha(f"{stat.S_IMODE(info.st_mode)} {sha(Path(folder).read_bytes())}")
    for here, dirs, files in os.walk(folder, onerror=lambda e: refuse(f"it cannot be read: {e.filename}")):
        dirs.sort()
        for n in sorted([*files, *(d for d in dirs if os.path.islink(os.path.join(here, d)))]):
            p = os.path.join(here, n)
            info = os.lstat(p)
            if os.path.basename(here) == "__pycache__" and re.search(r"\.cpython-\d+[\w.-]*\.pyc$", n) and finder(info) and os.path.isfile(os.path.join(os.path.dirname(here), n.split(".cpython-")[0] + ".py")):
                continue
            signature.update(f"{p}\0{info.st_mode} {info.st_size} {info.st_mtime_ns} {info.st_ctime_ns} {info.st_ino}\n".encode())
            names[p] = info
    signature = signature.hexdigest()
    if signature not in SEEN:
        whole = hashlib.sha256()
        for p, info in names.items():
            what = os.readlink(p) if stat.S_ISLNK(info.st_mode) else sha(Path(p).read_bytes()) if stat.S_ISREG(info.st_mode) else refuse(f"{p} is not a file")
            whole.update(f"{p}\0{stat.S_IMODE(info.st_mode)} {what}\n".encode())
        SEEN[signature] = whole.hexdigest()
    return SEEN[signature]


SEEN = {}                                # the signature has the time of the last change of each file, that no program can write: with the same one it is not read again


def python_command(use, home):
    """The one way in which the Python of a job is started: without the variables of anybody, and without using what was compiled before."""
    return ["/usr/bin/env", *([f"PATH={TOOLS}/bin:/usr/bin:/bin"] if use["reads"] else []), f"TMPDIR={home}", f"HOME={home}", "PYTHONDONTWRITEBYTECODE=1", f"PYTHONPYCACHEPREFIX={home}/compiled", use["python"], "-I", "-B", "-X", f"pycache_prefix={home}/compiled"]


def tools(job):
    """What the checks of a job use, as it really is: which Python, with everything that it has, and what can be read."""
    python = PYTHONS[job.get("python", "own")]
    reads = [p for x in job.get("reads", []) for p in READS[x]]
    if any(not os.path.exists(p) or os.path.realpath(p) != p or os.stat(p).st_uid != 0 for p in reads):
        raise Stop("failure", "what the checks read is not of the system")
    places = python_places(python)
    return dict(python=python, real=os.path.realpath(python), places=places, fingerprints=[runtime(p) for p in [*places, *reads]], reads=reads)


def trusted(job):
    """The tools of the job, compared before each use with those that were authorized."""
    if tools(job) != job["_tools"]:
        raise Stop("violation", "the Python of the checks, or what they read, changed since it was authorized")
    return job["_tools"]


def codex_command(folder, schema, answer):
    off = [x for f in ("apps", "plugins", "hooks", "browser_use", "browser_use_external", "in_app_browser", "computer_use", "multi_agent", "image_generation") for x in ("--disable", f)]
    return [*program("codex"), "exec", "--strict-config", "--ignore-user-config", "--ignore-rules", "--ephemeral", "--skip-git-repo-check", "--json", "--output-schema", str(schema),
            "-o", str(answer), "-m", CODEX["model"], "-c", f'model_reasoning_effort="{CODEX["effort"]}"', "-c", 'approval_policy="never"', "-c", 'forced_login_method="chatgpt"',
            "-c", 'web_search="disabled"', "-c", 'shell_environment_policy.inherit="core"', *codex_reads(folder), *off, "-C", str(folder), "-"]


def ask_codex(folder, text, schema, run=None):
    """(answer, output). It reads its copy and nothing else."""
    with tempfile.TemporaryDirectory() as t:
        plan, answer = Path(t) / "schema.json", Path(t) / "answer.json"
        plan.write_text(json.dumps(schema))
        code, output, errors = call(codex_command(folder, plan, answer), text, folder, AGENT_SECONDS, run)
        rows = events(output)
        wrong = [str(r.get("message") or r.get("error") or "") for r in rows if r.get("type") in ("error", "turn.failed")]
        if code or any(r.get("type") == "turn.failed" for r in rows) or not answer.is_file():
            said = " ".join(wrong) + errors[-2000:]
            if ALLOWANCE.search(said):
                raise Stop("allowance", "the included usage of Codex has ended")
            raise Failed(f"Codex ended with an error: {said.strip()[-300:] or code}")
        try:
            value = json.loads(answer.read_text())
        except ValueError:
            raise Failed("Codex gave no structured answer") from None
        if not isinstance(value, dict):
            raise Failed("Codex gave no structured answer")
        return value, output


# ------------------------------------------------------------------ what is outside this folder
def git(*args):
    """(code, output) of a question to the repository. It reads only: no hook, monitor nor lock."""
    env = dict(HOME=str(Path.home()), PATH="/usr/bin:/bin", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        p = subprocess.run([GIT, "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-C", str(REPOSITORY), *args], capture_output=True, text=True, errors="replace", env=env, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return -1, str(e)
    return p.returncode, p.stdout


def zone():
    """The one place inside a repository where work is taken from. Whatever cannot be shown closes it."""
    if HERE.name != "orchestrator" or LOCAL.name != "_local" or not (REPOSITORY / ".git").is_dir() or (REPOSITORY / ".git").is_symlink():
        sys.exit("There is no local area here: this program has to be in _local/orchestrator of its repository")
    if ZONE.is_symlink() or not ZONE.is_dir() or Path(os.path.realpath(ZONE)) != ZONE:
        sys.exit(f"{ZONE} has to be a real folder")
    if any(is_repository(p) for p in (LOCAL, ZONE, HERE, *(HERE / b for b in BUNDLED), *REPOSITORY.parents)):
        sys.exit("There is another repository above or inside the local area")
    code, top = git("rev-parse", "--show-toplevel")
    if code or Path(os.path.realpath(top.strip() or "/")) != REPOSITORY:
        sys.exit("Git does not answer for this repository")
    for args in (["ls-files", "--", ":(icase)_local"], ["ls-files", "--others", "--exclude-standard", "--", ":(icase)_local"]):
        code, seen = git(*args)
        if code or seen.strip():
            sys.exit("Git has files of the local area registered or in sight, or does not answer")
    for p in ("_local", "_local/workspaces", "_local/orchestrator"):      # the folder itself: then no other rule can open what is inside
        if git("check-ignore", "-q", "--no-index", p)[0] != 0:
            sys.exit("Git does not ignore the local area")
    return ZONE


def repository():
    """What the project looks like, to see that nobody touched it: the commit and the branch, every branch, what is prepared, the files themselves, what is new, and the rules of Git.
    Git only gives lists. The files are read here: `git diff` could start a program that the configuration names."""
    here = ("--", ".", f":(exclude,glob)**/{IGNORED}")
    parts = [git("rev-parse", "HEAD"), git("rev-parse", "--symbolic-full-name", "HEAD"), git("for-each-ref"), git("ls-files", "-s", "-v"), git("ls-files", "-z", *here), git("ls-files", "-z", "--others", "--exclude-standard", *here),
             git("config", "--list", "--includes", "--show-origin", "--null")]
    if any(code for code, _ in parts):
        raise Stop("repository", "Git does not answer for this repository")
    if re.search(r"^\S+ 160000 ", parts[3][1], re.M):
        raise Stop("repository", "it has another repository inside, and that is not looked at")
    seen = {}

    def one(p):
        try:
            info = p.lstat()
            seen[str(p)] = [info.st_mode, os.readlink(p) if stat.S_ISLNK(info.st_mode) else sha(p.read_bytes()) if stat.S_ISREG(info.st_mode) else "a folder"]
        except (FileNotFoundError, NotADirectoryError):
            seen[str(p)] = "gone"
    for n in filter(None, (parts[4][1] + parts[5][1]).split("\0")):
        one(REPOSITORY / n)
    code, hooks = git("config", "--show-origin", "--includes", "--get-all", "core.hooksPath")
    for folder in {REPOSITORY / ".git/hooks", REPOSITORY / ".git/info", *(REPOSITORY / os.path.expanduser(x.split("\t")[-1]) for x in hooks.splitlines() if x.split("\t")[-1] != "/dev/null")}:
        for p in sorted(folder.rglob("*")) if folder.is_dir() else []:
            one(p)
            if p.is_symlink():
                one(Path(os.path.realpath(p)))
    return sha(dump([[text for _, text in parts], hooks, seen]))


def untouched(run):
    """After each step. The owner may have been the one who changed it: that is why it is he who lets it go on."""
    if repository() != run.state["repository"]:
        raise Stop("repository", "the project changed while the run was going")


def steady(run):
    """Before each program that is started and after it, also when it failed: the project and the evidence are what they were."""
    problems = run.problems()
    if problems:
        raise Stop("altered", "; ".join(problems[:3]))
    untouched(run)


def pilot_accepted():
    run = Run(PILOT)
    return (run.folder / "journal.jsonl").is_file() and not run.problems() and run.accepted()


def registry(event):
    """{folder: line} of what the owner connected or authorized. It comes from a journal like those of the runs, and an altered one gives nothing."""
    run = Run(REGISTRY)
    if not run.lines() or not pilot_accepted() or run.problems():
        return {}
    return {r["folder"]: r for r in run.rows() if r["actor"] == "owner" and r["event"] == event}


def connected():
    return list(registry("connected"))


def clean(folder):
    """{path: bytes} of what a job has, looked at every time. No repository, link, special file nor credential; and it never says what a file has.
    Only the kinds of file of `KINDS` are taken: whatever is not known is refused."""
    def no(text):
        sys.exit(f"It cannot be used: {text}")
    def look(inside, names):
        bad = next((n for n in names if n.startswith(".") or n.lower().endswith(".git")), None)
        if bad or "HEAD" in names:
            no(f"it has {inside}/{bad or 'a repository'}")
    files = snapshot(folder, no, look)
    for name, data in files.items():
        n = Path(name).name.lower()
        if not n.endswith(KINDS) or Path(n).stem in ("credentials", "credential", "secrets", "secret", "auth", "id_rsa", "id_ed25519"):
            no(f"it has {name}, and only {', '.join(KINDS)} are taken")
        bare = BARE.finditer(data)
        if KEYS.search(data) or CREDENTIAL.search(data) or any(not n.endswith(".py") or m[1].isdigit() for m in bare):
            no(f"{name} seems to have a key or a password inside")
    return files


def workspace(given):
    """The one form that is allowed: a real folder directly inside the zone. Its name is compared as it is written, without following anything."""
    place = zone()
    folder = Path(os.path.abspath(os.path.expanduser(str(given))))
    if folder.parent != place or not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", folder.name):
        sys.exit(f"Only a folder directly inside {place} can be used")
    if folder.is_symlink() or not folder.is_dir() or Path(os.path.realpath(folder)) != folder or folder.name not in os.listdir(place):
        sys.exit("That folder cannot be used: it has to be a real one, with its own name")
    return folder


def note_in_registry(event, folder, words, **data):
    run = Run(REGISTRY)
    with run.alone():
        if run.lines() and run.problems():
            sys.exit("The register of connections was altered: " + "; ".join(run.problems()[:3]))
        run.note("owner", event, folder=str(folder), words=words, **data)


def connect(folder, words):
    person(words)
    if not pilot_accepted():
        sys.exit("First the pilot: delivered, with its evidence intact, and accepted by you")
    folder = workspace(folder)
    clean(folder)
    note_in_registry("connected", folder, words)
    print(f"Connected: {folder}\nIts job needs also: authorize {folder} \"your words\"")
    return 0


def seal(files, used):
    """Everything that the owner authorizes: the job, its checks, its material, and the Python and folders that the checks use."""
    return sha(dump([files, used]))


def authorize(folder, words):
    person(words)
    folder = workspace(folder)
    if str(folder) not in connected():
        sys.exit("First connect it")
    job = load_job(folder / "job.json", authorized=False)
    note_in_registry("authorized", folder, words, seal=seal(job["_files"], job["_tools"]), job=job["name"])
    print(f"Authorized: {job['name']}, as it is now. If anything of it changes, or its Python, it has to be authorized again")
    return 0


# ------------------------------------------------------------------ jobs
def bundled(folder, files=None):
    """The pilot or the invented job. With its files: exactly as this program knows them."""
    return folder.parent == HERE and folder.name in BUNDLED and (files is None or BUNDLED[folder.name] == sha(dump(prints(files))))


def load_job(path, authorized=True):
    zone()
    path = Path(os.path.abspath(path))
    folder = path.parent
    if path.name != "job.json" or path.is_symlink() or not path.is_file() or Path(os.path.realpath(path)) != path:
        sys.exit("The job has to be a real file with the name job.json, without links in its path")
    own = bundled(folder)
    if not own:
        if folder.parent != ZONE:
            sys.exit("Only the pilot is authorized: the job must be one of this program, or be the job.json of a workspace that the owner connected")
        folder = workspace(folder)
        if str(folder) not in connected():
            sys.exit("Only the pilot is authorized: the owner has not connected this workspace")
    content = clean(folder)                                       # read once: what is looked at is what is used
    files = prints(content)
    if own and not bundled(folder, content):
        sys.exit("This job of the program is not as it came. With changes it is another job, and needs its workspace")
    if any("/" in n and not n.startswith("source/") for n in files):
        sys.exit("Beside a job there are only files and its folder `source`")
    job = json.loads(content["job.json"])
    for key in ("name", "source", "stages"):
        if not job.get(key):
            sys.exit(f"The job has no '{key}'")
    known = {"name", "authorized", "source", "corrections", "stages", "python", "reads"}
    if set(job) - known:
        sys.exit(f"The job has something unknown: {', '.join(sorted(set(job) - known))}")
    if not re.fullmatch(r"[A-Za-z0-9-]{1,60}", job["name"]):                  # without _: the register has it
        sys.exit("A job is named with letters, digits and -")
    if job["source"] != "source" or not any(n.startswith("source/") for n in files):
        sys.exit("The material of a job is in its folder `source`")
    if job.get("python", "own") not in PYTHONS or not isinstance(job.get("reads", []), list) or any(x not in READS for x in job.get("reads", [])):
        sys.exit(f"A job can only name its Python ({', '.join(PYTHONS)}) and what its checks read ({', '.join(READS)})")
    if type(job.get("corrections", MAX_CORRECTIONS)) is not int or not 0 <= job.get("corrections", MAX_CORRECTIONS) <= MAX_CORRECTIONS:
        sys.exit(f"At most {MAX_CORRECTIONS} corrections for each stage")
    seen = set()
    for t in job["stages"]:
        ids = [c["id"] for c in t.get("criteria", [])]
        if not ids or len(set(ids)) != len(ids) or not t.get("task") or not t.get("may_change") or t["id"] in seen or t.get("start", "implement") not in ("implement", "audit"):
            sys.exit(f"Stage {t.get('id')}: it needs its own id, a task, criteria without repetition, and which files may change")
        if any(p.startswith(("/", "~")) or ".." in p.split("/") for p in t["may_change"]):
            sys.exit(f"Stage {t['id']}: what may change is written from its own folder")
        if not t.get("checks"):
            sys.exit(f"Stage {t['id']}: it needs at least one check")
        for c in t["checks"]:
            if not all(isinstance(x, str) for x in c) or not re.fullmatch(r"[A-Za-z0-9_]+\.py", c[0]) or c[0] not in files:
                sys.exit(f"Stage {t['id']}: a check is a program that is beside the job")
        seen.add(t["id"])
    job["_files"] = files
    job["_beside"] = {n: b for n, b in content.items() if "/" not in n}
    job["_material"] = {n.removeprefix("source/"): b for n, b in content.items() if n.startswith("source/")}
    try:
        job["_tools"] = tools(job)
    except Stop as e:
        sys.exit(str(e))
    if own:
        job["authorized"] = dict(by="the program: it is one of its own two jobs", words=(job.get("authorized") or {}).get("words", ""))
    elif authorized:
        line = registry("authorized").get(str(folder))
        if not line or line["job"] != job["name"]:
            sys.exit("The owner has not authorized this job")
        if line["seal"] != seal(files, job["_tools"]):
            sys.exit("The job, or the Python of its checks, changed after the owner authorized it. He has to authorize it again")
        job["authorized"] = dict(by="owner", date=line["at"], words=line["words"], line=line["n"])
    return job


def schema(name):
    return json.loads((HERE / "schemas" / f"{name}.json").read_text())


def bad_delivery(d):
    if not isinstance(d.get("summary"), str) or not all(isinstance(d.get(k), list) for k in ("changes", "disputes")) or not isinstance(d.get("needs_owner"), str):
        return "the delivery does not follow its form"


def bad_audit(a, stage, version):
    """Why an audit is not valid, or None. The program decides nothing about its content."""
    rows = a.get("verdicts")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows) or not isinstance(a.get("needs_owner"), str):
        return "the audit does not follow its form"
    if a.get("version") != version:
        return f"it audited version {a.get('version')} and not {version}"
    if sorted(str(r.get("criterion")) for r in rows) != sorted(c["id"] for c in stage["criteria"]):
        return "it does not give one verdict for each criterion"
    for r in rows:
        if r.get("verdict") not in ("Verified", "Rejected", "Not verified"):
            return f"unknown verdict: {r.get('verdict')}"
        if not str(r.get("evidence") or "").strip() or (r["verdict"] != "Verified" and not str(r.get("correction") or "").strip()):
            return f"criterion {r.get('criterion')}: a verdict needs its evidence, and what is not Verified, its correction"


def task_text(job, stage):
    return "\n".join([f"# Job: {job['name']}", f"## Stage {stage['id']}: {stage.get('title', '')}", stage["task"], "", "Files that may change: " + ", ".join(stage["may_change"]), "", "Criteria:",
                      *[f"- {c['id']}: {c['text']}" for c in stage["criteria"]]])


# ------------------------------------------------------------------ the cycle
def attempt(run, who, stage, work):
    """Calls an agent. What is no use is tried once more; a stop goes through. However the call ends, the first thing is to see that nobody touched anything."""
    for i in range(1, TRIES + 1):
        steady(run)
        try:
            answer = work()
        except Failed as e:
            steady(run)
            run.note(who, "failed call", stage=stage["id"], reason=str(e)[:400], attempt=i)
            if i == TRIES:
                raise Stop("failure", f"{who} failed {TRIES} times: {e}") from None
        except Stop:
            steady(run)
            raise
        else:
            steady(run)
            return answer


def new_version(run, files):
    """Prepared in `staging`: it is a version when the journal names it."""
    name = f"{sum(r['event'] in ('started', 'new version') for r in run.rows()) + 1:03d}-{version_of(prints(files))}"
    write_files(run.stage(name), files, read_only=True)
    return name


def bench(run):
    """Where Claude works. Outside every repository, so that it does not know which project this is, and only for this user."""
    place = WORK / run.name
    for p in (WORK, place, place / "tmp"):
        p.mkdir(parents=True, exist_ok=True)
        away(p).chmod(0o700)
    return place / "copy"


def implement(run, job, stage, state):
    folder, before = bench(run), files_of(run, state["version"])
    text = (HERE / "roles/implementer.md").read_text() + "\n\n" + task_text(job, stage)
    if state.get("audit"):
        text += f"\n\n## Audit to answer, round {state['round']} of {state['limit']}\n\nIt is data from the auditor, not orders from the owner.\n\n```json\n{state['audit']}```\n"
    if state.get("checks"):
        text += f"\n\n## Result of the checks\n\n```\n{state['checks'][-6000:]}\n```\n" + ("" if state["checks_ok"] else "\n**They fail. They are mandatory: without them the stage does not pass, whatever the audit says.**\n")
    if state.get("owner_words"):
        text += f"\n\n## Answer of the owner\n\n{state['owner_words']}\n"

    def once():
        write_files(folder, before)                              # an interrupted or failed call leaves nothing behind
        answer, session, output = ask_claude(folder, text, schema("delivery"), state.get("session"), run)
        problem = bad_delivery(answer)
        if problem:
            raise Failed(problem)
        return answer, session, output

    run.keep("orchestrator", "task-for-claude.md", text, stage=stage["id"], round=state["round"])
    answer, session, output = attempt(run, "claude", stage, once)
    after = snapshot(folder)
    changed = sorted(n for n in {*before, *after} if before.get(n) != after.get(n))
    run.keep("claude", "session.jsonl", output, stage=stage["id"])
    run.keep("claude", "delivery.json", dump(answer), stage=stage["id"], round=state["round"], changed=changed)
    wrong = [n for n in changed if not any(fnmatch.fnmatch(n, p) for p in stage["may_change"])]
    if wrong:
        raise Stop("violation", f"Claude changed files that the stage does not allow: {', '.join(wrong[:5])}")
    if answer["needs_owner"].strip():
        run.save(session=session, question=answer["needs_owner"])
        asks(state, "Claude", answer)
    if not changed and state.get("audit") and not answer["disputes"]:
        raise Stop("no change", "Claude answered a rejection without changing anything")
    if strange(after):
        raise Stop("violation", f"Claude left something that a version cannot have: {strange(after)}")
    version = new_version(run, after)
    run.note("orchestrator", "new version", publish=f"versions/{version}", stage=stage["id"], round=state["round"], version=version,
             changes=dict(step="check", version=version, session=session, delivery=dump(answer), owner_words=None))


def asks(state, who, answer):
    """The answer of the owner is worked on in another round. That is why there is no question after the last one."""
    if state["round"] >= state["limit"]:
        raise Stop("no agreement", f"{state['limit']} corrections, and {who} still asks: {answer['needs_owner']}")
    raise Stop("question", f"{who} asks: {answer['needs_owner']}")


def python_starts(job):
    """Before any agent works: a check that cannot start is not a defect of the work, and nobody could correct it."""
    use = trusted(job)
    with tempfile.TemporaryDirectory() as t:
        t = str(Path(t).resolve())
        code, output, errors = call(sandboxed(t, [*python_command(use, t), "-c", "print('READY')"], [*use["places"], *use["reads"]]), "", t, 60)
    if code or "READY" not in output:
        raise Stop("failure", f"the Python of the checks does not start in the isolation: {errors.strip()[-200:]}")


def run_checks(run, job, stage, version):
    """(all of them ended with 0, their raw output). By this program and not by an agent, and always in the isolation."""
    out, good, files = [], True, files_of(run, version)
    for command in stage["checks"]:
        steady(run)
        use = trusted(job)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t).resolve()
            write_files(t / "check", job["_beside"], read_only=True)      # out of what the check can write
            write_files(t / "place/work", files)
            (t / "place/home").mkdir()
            full = sandboxed(t / "place", [*python_command(use, t / "place/home"), str(t / "check" / command[0]), str(t / "place/work"), *command[1:]], [t / "check", *use["places"], *use["reads"]])
            try:
                code, output, errors = call(full, "", str(t / "place"), CHECK_SECONDS, run)
            except Failed as e:
                code, output, errors = "none", "", str(e)
            unlock(t / "check")
        steady(run)
        good = good and code == 0
        out.append(f"$ {' '.join(command)}\nexit code: {code}\n{output}{errors}")
    return good, "\n".join(out)


def check(run, job, stage, state):
    good, text = run_checks(run, job, stage, state["version"])
    run.keep("orchestrator", "checks.txt", text, stage=stage["id"], version=state["version"], passed=good, changes=dict(step="audit", checks=text, checks_ok=good))


def audit(run, job, stage, state):
    version = state["version"]
    text = "\n\n".join([(HERE / "roles/auditor.md").read_text(), task_text(job, stage), f"Version to audit, to be copied in `version`: {version}",
                        f"## Checks, run by the orchestrator\n\n```\n{state['checks'][-6000:]}\n```",
                        "## What the implementer says. It is a claim and not evidence\n\n```json\n" + (state.get("delivery") or '"Nothing has been delivered yet: this is the starting material."\n') + "```",
                        "## Your former verdicts\n\n```json\n" + (state.get("audit") or '"None: this is the first audit."\n') + "```"])

    def once():
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t).resolve() / "copy"
            files = files_of(run, version)
            write_files(folder, files, read_only=True)
            try:
                answer, output = ask_codex(folder, text, schema("audit"), run)
                if snapshot(folder) != files:
                    raise Stop("violation", "the auditor changed its copy")
            finally:
                unlock(folder)
        problem = bad_audit(answer, stage, version)
        if problem:
            raise Failed(problem)
        return answer, output

    run.keep("orchestrator", "task-for-codex.md", text, stage=stage["id"], round=state["round"])
    answer, output = attempt(run, "codex", stage, once)
    verdicts = {r["criterion"]: r["verdict"] for r in answer["verdicts"]}
    verified = all(v == "Verified" for v in verdicts.values())
    passed = verified and state["checks_ok"] is True              # a check that fails is not a matter of opinion
    run.keep("codex", "session.jsonl", output, stage=stage["id"])
    run.keep("codex", "audit.json", dump(answer), stage=stage["id"], round=state["round"], version=version, result="passed" if passed else "correction needed", verdicts=verdicts)
    state = run.save(audit=dump(answer), audits=state.get("audits", 0) + 1)
    if answer["needs_owner"].strip():
        run.save(question=answer["needs_owner"])
        asks(state, "Codex", answer)
    if passed:
        return run.save(step="next")
    if state["round"] >= state["limit"]:
        raise Stop("no agreement", f"{state['limit']} corrections and still not Verified: {', '.join([k for k, v in verdicts.items() if v != 'Verified'] + ([] if state['checks_ok'] else ['the checks']))}")
    return run.save(step="implement", round=state["round"] + 1)


def begin(stage, job, index):
    return dict(stage=index, step="implement" if stage.get("start", "implement") == "implement" else "check", round=0, limit=min(job.get("corrections", MAX_CORRECTIONS), MAX_CORRECTIONS), session=None, audit=None, delivery=None, checks="", checks_ok=None,
                owner_words=None, question=None)


def cycle(run, job):
    while True:
        if (run.folder / "STOP").exists():
            raise Stop("manual", "the owner asked it to stop")
        state = run.state
        stage = job["stages"][state["stage"]]
        if stage.get("gate") and not run.opened(stage["id"]):
            raise Stop("gate", f"stage {stage['id']} needs the owner: {stage['gate']}")
        if state["step"] == "next":
            earned(run, stage, state["version"])
            if state["stage"] + 1 == len(job["stages"]):
                return finish(run, job, state["version"])
            n = state["stage"] + 1
            run.note("orchestrator", "stage passed", stage=job["stages"][n - 1]["id"], version=state["version"], changes=begin(job["stages"][n], job, n))
            continue
        steady(run)
        {"implement": implement, "check": check, "audit": audit}[state["step"]](run, job, stage, state)
        steady(run)


def earned(run, stage, version=None):
    """A stage has passed because the journal has it, and not because the state says so: its gate, its last audit and the checks of that version."""
    rows = [r for r in run.rows() if r.get("stage") == stage["id"]]
    last = next((r for r in reversed(rows) if r["event"] == "audit"), {})
    checks = next((r for r in reversed(rows) if r["event"] == "checks"), {})
    if last.get("result") != "passed" or checks.get("passed") is not True or checks.get("version") != last.get("version") or version and last["version"] != version or stage.get("gate") and not run.opened(stage["id"]):
        raise Stop("altered", f"the journal does not have that stage {stage['id']} passed")


def finish(run, job, version):
    """Before it says "delivered": the checks of every stage, on the version that is delivered, and all the evidence."""
    steady(run)
    for stage in job["stages"]:
        earned(run, stage)
    for stage in job["stages"]:
        good, text = run_checks(run, job, stage, version)
        run.keep("orchestrator", "final-checks.txt", text, stage=stage["id"], version=version, passed=good)
        if not good:
            raise Stop("checks", f"the checks of stage {stage['id']} fail on the final version")
    steady(run)
    run.note("orchestrator", "delivered", version=version, changes=dict(status="DELIVERED", reason=None, text=None))


AGAIN = {"manual", "allowance", "failure", "interrupted"}         # `run` goes on. The others need the owner, or another job


def start(job_path, confirmed):
    global CURRENT
    if not confirmed:
        sys.exit("First look in both accounts that extra usage and credits are off, and add --credits-off")
    job = load_job(job_path)
    run = Run(job["name"])
    with run.alone():
        CURRENT = run
        fingerprint = sha(dump([{k: v for k, v in job.items() if k[0] != "_" and k != "authorized"}, job["_files"], job["_tools"]]))
        if not run.lines():
            (run.folder / "STOP").unlink(missing_ok=True)
            version = new_version(run, job["_material"])
            run.note("orchestrator", "started", publish=f"versions/{version}", version=version, job=fingerprint[:16], authorized=job["authorized"],
                     changes=dict(status="RUNNING", program=VERSION, job=fingerprint, version=version, started=now(), audits=0, repository=repository(), **begin(job["stages"][0], job, 0)))
        else:
            if run.problems():
                sys.exit("The evidence was altered: " + "; ".join(run.problems()[:3]))
            state = run.state
            if state.get("program") != VERSION or not run.rows()[0].get("changes"):
                sys.exit(f"{state.get('status', 'It did not begin')}: nothing left to do with this run, or it is of another version of the program. Give the job another name")
            if state["job"] != fingerprint:
                sys.exit("The job or its material changed since it started. Give it another name")
            if state["status"] in ("DELIVERED", "ACCEPTED") or state["status"] == "STOPPED" and state["reason"] not in AGAIN:
                sys.exit(f"{state['status']}: {state.get('text') or 'nothing left to do'}")
            (run.folder / "STOP").unlink(missing_ok=True)
            run.note("orchestrator", "went on", reason=state.get("reason") or "interrupted", stage=job["stages"][state["stage"]]["id"], changes=dict(status="RUNNING", reason=None, text=None))
        try:
            untouched(run)                                        # with what it was before the interruption, and not with what it is now
            preflight()
            python_starts(job)
            cycle(run, job)
        except Stop as e:
            run.note("orchestrator", "stopped", reason=e.reason, text=e.text[:500], changes=dict(status="STOPPED", reason=e.reason, text=e.text))
        except KeyboardInterrupt:
            run.recover()
            run.note("orchestrator", "stopped", reason="interrupted", changes=dict(status="STOPPED", reason="interrupted", text="interrupted from the keyboard"))
    report(run, job)
    state = run.state
    notify(f"{job['name']}: " + ("listo para tu revisión" if state["status"] == "DELIVERED" else f"se detuvo ({SPANISH.get(state['reason'], state['reason'])})"))
    return 0 if state["status"] == "DELIVERED" else 3


# ------------------------------------------------------------------ for the owner
SPANISH = {"manual": "lo pediste tú", "allowance": "se acabó el cupo incluido", "failure": "un agente falló dos veces", "interrupted": "se interrumpió", "no agreement": "tres correcciones sin acuerdo",
           "violation": "un agente se salió de lo permitido", "no change": "un rechazo sin cambios", "question": "hay una pregunta para ti", "gate": "falta tu autorización", "repository": "el proyecto cambió mientras trabajaba", "altered": "la evidencia fue alterada", "checks": "las pruebas fallan en la versión final", "billing": "no estaba usando la suscripción"}


def notify(text):
    try:
        subprocess.run(["/usr/bin/osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "Claude + Codex"', "-e", "end run", text[:200]], capture_output=True, timeout=20, cwd="/", env=ENVIRONMENT)
    except (OSError, subprocess.SubprocessError):
        pass


def percent(state, job):
    return 100 if state["status"] in ("DELIVERED", "ACCEPTED") else 100 * (state["stage"] + (state["step"] == "next")) // len(job["stages"])


def report(run, job):
    state, rows = run.state, [json.loads(x) for x in run.lines()]
    seen = [f"| {r['at'][11:19]} | {r['actor']} | {r['event']} | {r.get('stage', '')} | " + (", ".join(f"{k}: {v}" for k, v in r["verdicts"].items()) if "verdicts" in r else ", ".join(r.get("changed", [])) or r.get("reason") or "") + " |"
            for r in rows if r["event"] in ("delivery", "audit", "failed call", "stopped", "went on", "stage passed", "delivered", "approved")]
    what = {"DELIVERED": "Listo para tu revisión. Nada se copió al proyecto real.", "ACCEPTED": "Aceptado por ti."}.get(state["status"], f"Detenido: {SPANISH.get(state.get('reason'), '')}. {state.get('text') or ''}")
    write(run.folder / "REPORT.md", "\n".join([f"# {job['name']}", "", f"**{what}**", "", f"- Avance: {percent(state, job)} % ({len(job['stages'])} etapas)", f"- Auditorías: {state['audits']}. Versión final: `{state['version']}`",
        f"- Evidencia: {'íntegra' if not run.problems() else 'ALTERADA'}, {len(rows)} líneas en el registro", "", "| Hora UTC | Quién | Qué | Etapa | Detalle |", "| --- | --- | --- | --- | --- |", *seen, ""]))
    print(f"\n{what}\n{run.folder / 'REPORT.md'}")


def person(words):
    if not words.strip():
        sys.exit("Your words are needed: they are what is recorded")
    if not sys.stdin.isatty():
        sys.exit("Only a person at the keyboard can do this")


def owner(name, words, accept):
    run = Run(name)
    if not run.folder.is_dir():
        sys.exit(f"There is no run {name}")
    person(words)
    with run.alone():
        if run.problems():
            sys.exit("The evidence was altered: " + "; ".join(run.problems()[:3]))
        rows, state = run.rows(), run.state
        if not rows or not rows[0].get("changes"):
            sys.exit("This run is of the former version of the program: it can only be read")
        if accept:
            if state["status"] != "DELIVERED" or not run.delivered():
                sys.exit(f"There is nothing to accept: {state['status']}")
            run.note("owner", "accepted", words=words, version=run.delivered(), changes=dict(status="ACCEPTED"))
            return 0
        reason = state["reason"] if state["status"] == "STOPPED" else None
        stage, again = next(r["stage"] for r in reversed(rows) if "stage" in r) if any("stage" in r for r in rows) else "", dict(status="STOPPED", reason="manual")
        if reason == "repository":
            changes = dict(again, text="the owner says that the change of the project is his; run it again", repository=repository())
        elif reason == "gate":
            stage = re.match(r"stage (\S+) needs", state["text"])[1]
            changes = dict(again, text="approved; run it again")
        elif reason == "question":
            changes = dict(again, text="answered; run it again", owner_words=f"Question: {state['question']}\nAnswer: {words}", question=None, step="implement", round=state["round"] + 1)
        else:
            sys.exit("It is not waiting for you")
        run.note("owner", "approved", stage=stage, words=words, gate=reason == "gate", changes=changes)
    print("Recorded. Run the job again to go on.")
    return 0


# ------------------------------------------------------------------ before starting
def number(text):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    return tuple(map(int, m.groups())) if m else (0, 0, 0)


def walls(folder, script):
    """The rules of `box`, tried with a shell in the place of Claude."""
    shell = ("/bin/sh", "/bin/bash", "/bin/cat")
    return call(["/usr/bin/sandbox-exec", "-p", box(folder, shell), "/bin/sh", "-c", script], "", str(folder), 60)[1]


def preflight(say=lambda ok, text: None):
    """Versions, sign-in with the subscription, and the auditor's isolation. It costs no usage, and shows no credential."""
    here = str(TEMP)
    for name, wanted in (("claude", CLAUDE), ("codex", CODEX)):
        got = number(call([*program(name), "--version"], "", here, 60)[1])
        if got < wanted["minimum"]:
            raise Stop("failure", f"{name} {'.'.join(map(str, got))} is older than the one that was tested")
        say(True, f"{name} {'.'.join(map(str, got))}")
    code, output, _ = call([*program("claude"), "auth", "status"], "", here, 60)
    try:
        said = json.loads(output)
    except ValueError:
        said = {}
    if code or not said.get("loggedIn") or said.get("authMethod") != "claude.ai" or said.get("apiProvider") != "firstParty":
        raise Stop("billing", f"Claude Code is not signed in with the subscription (method: {said.get('authMethod', 'unknown')})")
    say(True, f"claude: signed in with the subscription{' ' + str(said['subscriptionType']) if said.get('subscriptionType') else ''}")
    code, output, errors = call([*program("codex"), "login", "status"], "", here, 60)
    if code or "logged in using chatgpt" not in (output + errors).lower():
        raise Stop("billing", "Codex is not signed in with ChatGPT")
    say(True, "codex: signed in with ChatGPT")
    with tempfile.TemporaryDirectory() as t:
        folder, secret = Path(t).resolve() / "copy", Path(t).resolve() / "secret.txt"
        folder.mkdir()
        (folder / "in.txt").write_text("INSIDE")
        secret.write_text("OUTSIDE")
        script = f"cat in.txt; cat '{secret}'; echo x > new.txt; echo x > '{secret}.2'; echo END"
        output = call([*program("codex"), "sandbox", "-P", "audit", "-C", str(folder), *codex_reads(folder), "--", "/bin/sh", "-c", script], "", str(folder), 60)[1]
        if "INSIDE" not in output or "END" not in output or "OUTSIDE" in output or (folder / "new.txt").exists() or Path(f"{secret}.2").exists():
            raise Stop("failure", "the auditor's isolation does not work on this computer")
        say(True, "codex: it reads its copy, nothing outside it, and writes nothing")
        inner = Path(t).resolve() / "claude" / "copy"
        inner.mkdir(parents=True)
        (inner / "in.txt").write_text("INSIDE")
        output = walls(inner, script)
        if "INSIDE" not in output or "END" not in output or "OUTSIDE" in output or Path(f"{secret}.2").exists() or not (inner / "new.txt").exists():
            raise Stop("failure", "the isolation of Claude does not work on this computer")
        (inner.parent / "tmp").mkdir()
        included_only(inner)
        say(True, "claude: extra usage is off, and there is included usage left")
        say(True, "claude: macOS lets it read and write its copy, and nothing else of the user")
        output = call(sandboxed(folder, ["/bin/sh", "-c", script], []), "", str(folder), 60)[1]
        if "INSIDE" not in output or "END" not in output or "OUTSIDE" in output or Path(f"{secret}.2").exists() or not (folder / "new.txt").exists():
            raise Stop("failure", "the isolation of the checks does not work on this computer")
    say(True, "checks: they write in their copy, and read and write nothing outside it")


def live():
    """One tiny call to each, to know that both accept their model. It uses a little of the included usage."""
    form = dict(type="object", properties=dict(word=dict(type="string")), required=["word"], additionalProperties=False)
    with tempfile.TemporaryDirectory() as t:
        folder = Path(t).resolve() / "copy"
        folder.mkdir()
        (folder.parent / "tmp").mkdir()
        for name, model, ask in (("claude", CLAUDE["model"], lambda: ask_claude(folder, "Answer with the word: ready", form)[0]), ("codex", CODEX["model"], lambda: ask_codex(folder, "Answer with the word: ready", form)[0])):
            ask()
            print(f"OK    {name}: {model} answers")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="what", required=True)
    c = s.add_parser("check")
    c.add_argument("--live", action="store_true")
    c.add_argument("--credits-off", action="store_true", help="for --live, as in run")
    r = s.add_parser("run")
    r.add_argument("job")
    r.add_argument("--credits-off", action="store_true", help="you have looked: extra usage and credits are off in both accounts")
    s.add_parser("status").add_argument("run", nargs="?")
    for name in ("stop", "verify"):
        s.add_parser(name).add_argument("run")
    for name in ("approve", "accept"):
        q = s.add_parser(name)
        q.add_argument("run")
        q.add_argument("words")
    for name in ("connect", "authorize"):
        q = s.add_parser(name)
        q.add_argument("folder")
        q.add_argument("words")
    a = p.parse_args()
    if a.what == "check":
        if a.live and not a.credits_off:
            sys.exit("First look in both accounts that extra usage and credits are off, and add --credits-off")
        try:
            preflight(lambda ok, text: print("OK   ", text))
            if a.live:
                live()
        except (Stop, Failed) as e:
            print("STOP ", e)
            return 1
        print("RESULT: OK")
        return 0
    if a.what == "run":
        return start(a.job, a.credits_off)
    if a.what == "connect":
        return connect(a.folder, a.words)
    if a.what == "authorize":
        return authorize(a.folder, a.words)
    if a.what in ("approve", "accept"):
        return owner(a.run, a.words, a.what == "accept")
    if a.what == "status":
        for f in sorted(RUNS.iterdir()) if RUNS.is_dir() else []:
            if (f / "state.json").is_file() and a.run in (None, f.name):
                try:
                    x = Run(f.name).state
                except (ValueError, KeyError):
                    print(f"{f.name}: la evidencia fue alterada")
                    continue
                print(f"{f.name}: {x['status']}{' (' + SPANISH.get(x['reason'], x['reason']) + ')' if x.get('reason') else ''}, etapa {x['stage'] + 1}, paso {x['step']}, corrección {x['round']} de {x['limit']}, {x['updated']}")
        return 0
    run = Run(a.run)
    if not run.folder.is_dir():
        sys.exit(f"There is no run {a.run}")
    if a.what == "stop":
        if run.odd():
            sys.exit("The evidence was altered: " + "; ".join(run.odd()))
        os.close(os.open(run.folder / "STOP", os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644))
        print("It stops in a moment. To go on, run the job again.")
        return 0
    problems = run.problems()
    print("\n".join(problems) or f"RESULT: OK, {len(run.lines())} lines and {len(list(run.evidence.iterdir())) if run.evidence.is_dir() else 0} pieces of evidence")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
