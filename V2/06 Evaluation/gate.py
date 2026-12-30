"""V2.4: the lock and the register of runs. No real close leaves snapshot.py without a permit of this file.

A permit needs, all of it committed and equal on disk: the registration, ChatGPT's audit of that same commit, and the owner's words for
that period and that registration. Whatever is missing, repeated or cannot be read closes. There is no option that skips it.
It does not stop somebody who reads the candles by himself: it stops this program, and it leaves a trace of each run.
"""
import csv
import fcntl
import hashlib
import importlib.abc
import importlib.util
import io
import json
import os
import platform
import re
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import numpy
import pandas

ROOT = Path(__file__).resolve().parents[2]
CODE, DOCS = "V2/06 Evaluation", "V2/99 History"
PRODUCT = ("outcomes.py", "second.py", "volume.py", "gate.py", "snapshot.py", "cases.py", "analysis.py", "synthetic.py", "evaluate.py", "report.py", "store.py", "followup.py", "results.sql")
REGISTRATION, AUDIT, AUTHORIZATION, OPENING, DEVELOPMENT_AUDIT = (f"{DOCS}/V2_4_{n}.json" for n in ("REGISTRATION", "REGISTRATION_AUDIT", "AUTHORIZATIONS", "OPENING", "DEVELOPMENT_AUDIT"))
LOG, RUNS, HEAD = f"{DOCS}/V2_DECISION_LOG.md", f"{DOCS}/V2_4_RUNS.csv", f"{DOCS}/V2_4_RUNS.head"
RESULTS = f"{DOCS}/V2_4_RESULTS"                                       # one file for each result, named by its fingerprint: a correction never replaces one
UTC = timezone.utc
# Publication from the first moment on, and end of the window up to the second, that one included
PERIODS = {"development": (datetime(2017, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC)), "2026": (datetime(2026, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))}
COLUMNS = ("run", "event", "at_utc", "purpose", "period", "commit", "registration_sha", "opening_sha", "code_sha", "snapshot_sha", "cases_sha", "python", "numpy", "pandas", "result_sha", "note", "previous_sha")
_KEY = object()
HERE = Path(__file__).resolve().parent


class Closed(Exception):
    """The lock does not open. The message never says a price nor an outcome."""


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"


# ------------------------------------------------------------------ the code that this process is running
LOADED = {}                                                            # {file: (fingerprint of the bytes that were executed, the module)}


class Source(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Loads the other files of the product. Each one is read once: what is executed is what has the fingerprint. No cache of Python is used."""

    def find_spec(self, name, path=None, target=None):
        if path is None and f"{name}.py" in PRODUCT and (HERE / f"{name}.py").is_file():
            return importlib.util.spec_from_file_location(name, HERE / f"{name}.py", loader=self)
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        path = HERE / f"{module.__name__}.py"
        data = path.read_bytes()
        exec(compile(data, str(path), "exec", dont_inherit=True), module.__dict__)
        LOADED[path.name] = sha(data), module


def itself(name, frame):
    """For the two files that Python loads by itself, this one and the command. Their fingerprint counts only if the file gives the very code that is being executed."""
    data = (HERE / name).read_bytes()
    if compile(data, frame.f_code.co_filename, "exec", dont_inherit=True) != frame.f_code:
        raise Closed(f"{name} is not the code that is running")
    LOADED[name] = sha(data), sys.modules[frame.f_globals["__name__"]]


def running():
    """The fingerprints of the code of this process. A module of the product that was loaded in any other way closes. What is not loaded is not running: it is said as it is on disk."""
    out = {}
    for n in PRODUCT:
        module = sys.modules.get(n.removesuffix(".py")) if n.endswith(".py") else None
        mark, mine = LOADED.get(n, (None, None))
        if module is not None and module is not mine:
            raise Closed(f"{n} is running from another place, or was loaded before the lock")
        out[n] = mark or sha((HERE / n).read_bytes())
    return out


itself("gate.py", sys._getframe())
sys.meta_path.insert(0, Source())


def versions():
    return dict(python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__)


def git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    return r.stdout if r.returncode == 0 else None


def committed(root, name, commit="HEAD"):
    return git(root, "show", f"{commit}:{name}")


def sealed(root, name):
    """The bytes of a file that is committed and has not changed on disk since."""
    path = Path(root) / name
    kept = committed(root, name)
    if kept is None or not path.is_file():
        raise Closed(f"{name} is not committed")
    if path.read_bytes() != kept:
        raise Closed(f"{name} is not the committed one")
    return kept


def sealed_json(root, name):
    """(value, fingerprint), both of the same bytes: the file is read once."""
    def once(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise Closed(f"{name} says something twice")
        return dict(pairs)
    data = sealed(root, name)
    try:
        value = json.loads(data, object_pairs_hook=once)
    except ValueError:
        raise Closed(f"{name} cannot be read") from None
    if not isinstance(value, dict):
        raise Closed(f"{name} cannot be read")
    return value, sha(data)


def code(root, commit=None):
    """{file: fingerprint} of the product, on disk or in a commit."""
    out = {}
    for n in PRODUCT:
        data = committed(root, f"{CODE}/{n}", commit) if commit else (Path(root) / CODE / n).read_bytes() if (Path(root) / CODE / n).is_file() else None
        if data is None:
            raise Closed(f"{n} is missing")
        out[n] = sha(data)
    return out


def reference(period, mark):
    """How a row of the decision log names what it authorizes: this period, of this registration."""
    return f"V2.4 {period}, registration {mark[:16]}"


def is_date(text):
    """A day that exists, written YYYY-MM-DD, and that has already come."""
    try:
        return isinstance(text, str) and bool(re.fullmatch(r"\d{4}-\d\d-\d\d", text)) and datetime.strptime(text, "%Y-%m-%d").date() <= datetime.now().date()
    except ValueError:
        return False


def words_in_log(root, given, period, mark):
    """One row of the decision log, and only one, has to have the date, the owner's words, the period and the registration."""
    words, date = given.get("words"), given.get("date")
    if not isinstance(words, str) or len(words.strip()) < 15 or not is_date(date):
        raise Closed("the authorization has no words or no date")
    rows = [r for r in sealed(root, LOG).decode().splitlines() if r.startswith(f"| {date} |") and f'"{words}"' in r and reference(period, mark) in r]
    if len(rows) != 1:
        raise Closed("the decision log has no row with that date, those words, this period and this registration")


class Permit:
    """Only this file makes one. It is of one period, one snapshot and one list of cases, and cannot be changed afterwards."""

    __slots__ = ("period", "registration", "registration_sha", "opening", "opening_sha", "development", "snapshot", "snapshot_sha", "cases_sha", "_key")

    def __init__(self, key, period, registration, opening, marks, cases_sha, registration_sha="", opening_sha="", development=None):
        if key is not _KEY:
            raise Closed("a permit is only given by gate.py")
        for k, v in dict(period=period, registration=registration, registration_sha=registration_sha, opening=opening, opening_sha=opening_sha, development=development, snapshot=dict(marks), snapshot_sha=sha(dump(marks)), cases_sha=cases_sha, _key=key).items():
            object.__setattr__(self, k, v)

    def __setattr__(self, *_):
        raise Closed("a permit cannot be changed")

    __delattr__ = __setattr__

    def allows(self, snapshot_sha, cases_sha, period, published, end):
        """For one case: the candles and the list that it comes from have to be the ones of this permit."""
        if self._key is not _KEY or snapshot_sha != self.snapshot_sha or cases_sha != self.cases_sha:
            raise Closed("other candles or another list than those of the permit")
        first, last = PERIODS[self.period]
        if period != self.period or not first <= published or not end <= last or published >= end:
            raise Closed(f"a window that is not of the period {self.period}")


def permit(root, period):
    """All the conditions of C-1 but those of each case, and the comparison with market.candles, which are looked at in snapshot.py.
    What it reads goes with the permit, with its fingerprint: nobody has to read those files again."""
    root = Path(root)
    if period not in PERIODS:
        raise Closed(f"unknown period: {period}")
    rows = register(root)                                              # an altered register closes everything, and not only a run
    reg, mark = sealed_json(root, REGISTRATION)
    if reg.get("code") != code(root):
        raise Closed("the code on disk is not the registered one")
    if reg.get("code") != running():
        raise Closed("the code that is running is not the registered one")
    if reg.get("code") != code(root, "HEAD"):
        raise Closed("the code committed is not the registered one")
    if reg.get("versions") != versions():
        raise Closed("Python, NumPy or pandas are not the registered ones")
    if reg.get("periods") != {k: [t.isoformat() for t in v] for k, v in PERIODS.items()}:
        raise Closed("the limits of the periods are not the registered ones")
    audit, _ = sealed_json(root, AUDIT)
    if audit.get("auditor") != "ChatGPT" or audit.get("verdict") != "Verified" or not is_date(audit.get("date")):
        raise Closed("the registration has no favorable audit of ChatGPT")
    if audit.get("registration_sha") != mark:
        raise Closed("the audit is of another registration")
    commit = str(audit.get("commit") or "")
    if len(commit) < 7 or git(root, "merge-base", "--is-ancestor", commit, "HEAD") is None:
        raise Closed("the audited commit is not in this history")
    if sha(committed(root, REGISTRATION, commit) or b"") != mark or code(root, commit) != reg["code"]:
        raise Closed("the audited commit does not have this registration and this code")
    marks, listed, opening, opening_sha, development = reg.get("snapshot"), reg.get("levels_sha"), None, "", None
    given = [a for a in sealed_json(root, AUTHORIZATION)[0].get("authorizations", []) if a.get("period") == period and a.get("registration_sha") == mark]
    if len(given) != 1 or given[0].get("by") != "Owner" or not given[0].get("date"):
        raise Closed(f"the owner has not authorized {period} for this registration")
    words_in_log(root, given[0], period, mark)
    if period == "2026":
        opening, opening_sha = sealed_json(root, OPENING)
        done = ended(rows, "development", mark)
        if not done:
            raise Closed("development has not been calculated with this registration")
        kept = sealed(root, f"{RESULTS}/{result_file(root, 'development', done['result_sha']).name}")
        if opening.get("registration_sha") != mark or opening.get("development_result_sha") != done["result_sha"] or sha(kept) != done["result_sha"]:
            raise Closed("the opening does not match the registration and the development result")
        if results(rows, "development")[-1]["result_sha"] != done["result_sha"]:
            raise Closed("the development result of the opening was corrected afterwards")
        development = (done["result_sha"], kept)
        if opening.get("code_sha") != sha(dump(reg["code"])):
            raise Closed("the opening is not of this code")
        judged, judged_sha = sealed_json(root, DEVELOPMENT_AUDIT)       # its own record, of this very result
        if judged.get("auditor") != "ChatGPT" or judged.get("verdict") != "Verified" or not is_date(judged.get("date")):
            raise Closed("the development result has no favorable audit of ChatGPT")
        if judged.get("registration_sha") != mark or judged.get("development_result_sha") != done["result_sha"] or opening.get("development_audit_sha") != judged_sha:
            raise Closed("the audit of development is of another result")
        if not opening.get("snapshot_sha") or not opening.get("cases_sha"):
            raise Closed("the opening needs the second snapshot and its cases")
        if datetime.now(UTC) < PERIODS["2026"][1]:
            raise Closed("2026 has not ended")
        words_in_log(root, opening, period, mark)
        marks, listed = opening.get("snapshot"), opening["cases_sha"]
        if not isinstance(marks, dict) or sha(dump(marks)) != opening["snapshot_sha"]:
            raise Closed("the second snapshot is not the one of the opening")
        if set(marks) != set(reg["snapshot"]):
            raise Closed("the second snapshot does not have the registered series")
    if not marks or not listed or given[0].get("snapshot_sha") != sha(dump(marks)) or given[0].get("cases_sha") != listed:
        raise Closed(f"the owner's authorization of {period} is not of these candles and this list")
    return Permit(_KEY, period, reg, opening, marks, listed, mark, opening_sha, development)


# ------------------------------------------------------------------ register of runs
def lines_of(text):
    return text.splitlines()


def replace(path, content):
    """All of the file or nothing, and on the disk before going on."""
    part = part_of(path)
    write(part, content)
    os.replace(part, path)


def part_of(path):
    return path.with_name(path.name + ".part")


def write(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())


def head_of(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def recover(root):
    """The two files of the register are replaced one after the other. If the process dies between the two, the line is there and the head
    is one line behind, with the new one prepared beside it. Only that exact state is finished here; any other difference stays refused."""
    path, head = Path(root) / RUNS, Path(root) / HEAD
    if not path.is_file():
        return
    raw, new, old = lines_of(path.read_text(encoding="utf-8")), head_of(part_of(head)), head_of(head)
    if len(raw) < 2 or new != dict(lines=len(raw) - 1, last=sha(raw[-1])):
        return
    if old == dict(lines=len(raw) - 2, last=sha(raw[-2])) or (len(raw) == 2 and not head.exists()):
        os.replace(part_of(head), head)


def register(root):
    """The lines, as dicts, if the chain is whole, its end is where the head says, and what is committed is its beginning."""
    root = Path(root)
    path, head = root / RUNS, root / HEAD
    kept = committed(root, RUNS)
    if not path.is_file():
        if kept is not None or head.is_file():
            raise Closed("the register of runs has disappeared")
        return []
    text = path.read_text(encoding="utf-8")
    if kept is not None and not text.encode().startswith(kept):
        raise Closed("the register of runs is not a continuation of the committed one")
    raw = lines_of(text)
    if not raw or raw[0] != ",".join(COLUMNS) or not text.endswith("\n"):
        raise Closed("the register of runs cannot be read")
    rows, before = list(csv.DictReader(io.StringIO(text))), sha(raw[0])
    if len(rows) != len(raw) - 1:
        raise Closed("the register of runs cannot be read")
    for row, line in zip(rows, raw[1:]):
        if None in row or None in row.values() or row["previous_sha"] != before:
            raise Closed("the register of runs was altered")
        before = sha(line)
    end = head_of(head)
    if end is None:
        raise Closed("the head of the register is missing")
    if end != dict(lines=len(rows), last=before):
        raise Closed("the register of runs does not end where it should")
    return rows


def result_file(root, period, mark):
    return Path(root) / RESULTS / f"{period}-{mark[:16]}.json"


def results(rows, period=None):
    """The results recorded, in order: the first one is the original, and the last one is in force."""
    return [r for r in rows if r["event"] == "ended" and r["purpose"] != "reproduction" and period in (None, r["period"])]


def read_result(root, row):
    """A result as it was recorded, or nothing."""
    path = result_file(root, row["period"], row["result_sha"])
    data = path.read_bytes() if path.is_file() else None                 # read once: what is checked is what is given
    if data is None or sha(data) != row["result_sha"]:
        raise Closed(f"the result of run {row['run']} is missing or was altered")
    return data


def ended(rows, period, registration, purpose=("development", "opening", "correction")):
    return next((r for r in rows if r["event"] == "ended" and r["period"] == period and r["registration_sha"] == registration and r["purpose"] in purpose), None)


def unfinished(rows):
    closed = {r["run"] for r in rows if r["event"] in ("ended", "failed")}
    return next((r for r in rows if r["event"] == "started" and r["run"] not in closed), None)


def add(root, **row):
    """One more line. Only with the lock taken."""
    rows, path = register(root), Path(root) / RUNS
    text = path.read_text(encoding="utf-8") if path.is_file() else ",".join(COLUMNS) + "\n"
    row = {c: "" for c in COLUMNS} | {k: " ".join(str(v).split()) for k, v in row.items()} | dict(at_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), previous_sha=sha(lines_of(text)[-1]))
    out = io.StringIO()
    csv.DictWriter(out, COLUMNS, lineterminator="\n").writerow(row)
    head = Path(root) / HEAD
    write(part_of(head), dump(dict(lines=len(rows) + 1, last=sha(out.getvalue().rstrip("\n")))))      # prepared first: see recover()
    replace(path, text + out.getvalue())
    os.replace(part_of(head), head)
    return row


@contextmanager
def alone(root):
    """One process at a time, from before the first line until after the last one."""
    with open(Path(root) / f"{RUNS}.lock", "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Closed("another run is in progress") from None
        recover(root)
        yield


def close_unfinished(root, reason):
    """An interrupted run is closed as failed, with its reason, before another one."""
    if not isinstance(reason, str) or not reason.strip():
        raise Closed("it has to say why the run did not end")
    with alone(root):
        row = unfinished(register(root))
        if not row:
            raise Closed("no run is unfinished")
        add(root, **{k: row[k] for k in COLUMNS if k not in ("event", "note", "at_utc", "previous_sha")}, event="failed", note=reason)


@contextmanager
def run(root, period, reproduce=False):
    """Yields (permit, finish). `finish(text)` records the result; without it, the run has failed."""
    root = Path(root)
    with alone(root):
        given, rows = permit(root, period), register(root)
        mark = given.registration_sha
        if unfinished(rows):
            raise Closed("a former run did not end: it has to be closed first, with its reason")
        former = ended(rows, period, mark)
        if former and not reproduce:
            raise Closed("this run was already made: it can only be reproduced")
        if reproduce and not former:
            raise Closed("there is nothing to reproduce")
        before = [r for r in results(rows, period) if r["registration_sha"] != mark]
        for r in results(rows):
            read_result(root, r)                                     # the former ones, whole, before adding another
        reason = given.registration.get("corrects") or {}
        if before and not reproduce and (reason.get("result_sha") != before[-1]["result_sha"] or len(str(reason.get("reason") or "").strip()) < 15):
            raise Closed("there is a former result: the new registration has to say which one it corrects, and why")
        base = dict(run=str(1 + max((int(r["run"]) for r in rows), default=0)), period=period, purpose="reproduction" if reproduce else "correction" if before else "development" if period == "development" else "opening",
                    commit=(git(root, "rev-parse", "HEAD") or b"").decode().strip(), registration_sha=mark, opening_sha=given.opening_sha, code_sha=sha(dump(given.registration["code"])),
                    snapshot_sha=given.snapshot_sha, cases_sha=given.cases_sha, **versions())
        if reproduce and any(former[k] != base[k] for k in ("registration_sha", "opening_sha", "code_sha", "snapshot_sha", "cases_sha", "python", "numpy", "pandas")):
            raise Closed("this is not a reproduction: what goes in is not what went in the first time")
        add(root, event="started", **base)
        done = []

        def finish(text):
            if done:
                raise Closed("a run has one result")
            if running() != given.registration["code"]:                 # also what was loaded after the permit
                raise Closed("the code that is running is not the registered one")
            mine = sha(text)
            if reproduce and mine != former["result_sha"]:
                raise Closed("the reproduction gives another result")
            if not reproduce:
                target = result_file(root, period, mine)
                target.parent.mkdir(exist_ok=True)
                if any(r["result_sha"] == mine for r in results(rows)):
                    raise Closed("this result is already in the register")
                if not target.exists():
                    replace(target, text)
                    target.chmod(0o444)
                elif sha(target.read_bytes()) != mine:               # the same bytes are those of a run that died before writing its end
                    raise Closed("there is already another file with that name")
            add(root, event="ended", result_sha=mine, **base)
            done.append(mine)
        try:
            yield given, finish
            if not done:
                raise Closed("the run ended without a result")
        except BaseException as e:
            if not done:                                             # only the kind of error: its text could carry a price
                add(root, event="failed", note=str(e) if isinstance(e, Closed) else type(e).__name__, **base)
            raise
