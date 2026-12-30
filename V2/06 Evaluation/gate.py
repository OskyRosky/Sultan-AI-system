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
from types import ModuleType

import numpy
import pandas

ROOT = Path(__file__).resolve().parents[2]
CODE, DOCS = "V2/06 Evaluation", "V2/99 History"
PRODUCT = ("outcomes.py", "second.py", "volume.py", "gate.py", "snapshot.py", "cases.py", "analysis.py", "synthetic.py", "evaluate.py", "report.py", "store.py", "followup.py", "results.sql")
REGISTRATION, AUDIT, AUTHORIZATION, OPENING, DEVELOPMENT_AUDIT, SECOND = (f"{DOCS}/V2_4_{n}.json" for n in ("REGISTRATION", "REGISTRATION_AUDIT", "AUTHORIZATIONS", "OPENING", "DEVELOPMENT_AUDIT", "SECOND_SNAPSHOT"))
LOG, RUNS, HEAD = f"{DOCS}/V2_DECISION_LOG.md", f"{DOCS}/V2_4_RUNS.csv", f"{DOCS}/V2_4_RUNS.head"
RESULTS = f"{DOCS}/V2_4_RESULTS"                                       # one file for each result, named by its fingerprint: a correction never replaces one
UTC = timezone.utc
# Publication from the first moment on, and end of the window up to the second, that one included
PERIODS = {"development": (datetime(2017, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC)), "2026": (datetime(2026, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))}
COLUMNS = ("run", "event", "at_utc", "purpose", "period", "commit", "registration_sha", "opening_sha", "code_sha", "snapshot_sha", "cases_sha", "python", "numpy", "pandas", "result_sha", "note", "previous_sha")
SERIES = frozenset(f"{a}USDT_{tf}" for a in "ADA AVAX BCH BNB BTC DASH DOGE DOT ETC ETH FET FIL HBAR LINK LTC NEAR PEPE RUNE SHIB SOL SUSHI TAO TRX TWT UNI WOO XLM XMR XRP".split() for tf in ("4h", "1d"))      # the 58 of the scope, and not whatever a registration says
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




def versions():
    return dict(python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__)


def git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    return r.stdout if r.returncode == 0 else None


def committed(root, name, commit="HEAD"):
    return git(root, "show", f"{commit}:{name}")


def head_commit(root):
    """The commit of now, with its forty characters. A run looks at this one from its first condition to its last line, wherever HEAD goes in the meantime."""
    commit = (git(root, "rev-parse", "HEAD") or b"").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise Closed("the commit of now cannot be known")
    return commit


def sealed(root, name, commit):
    """The bytes of a file that is committed there and is the same on disk."""
    path = Path(root) / name
    kept = committed(root, name, commit)
    if kept is None or not path.is_file():
        raise Closed(f"{name} is not committed")
    if path.read_bytes() != kept:
        raise Closed(f"{name} is not the committed one")
    return kept


def sealed_json(root, name, commit):
    """(value, fingerprint), both of the same bytes: the file is read once."""
    def once(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise Closed(f"{name} says something twice")
        return dict(pairs)
    data = sealed(root, name, commit)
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
    """How a row of the decision log authorizes: this period, of this registration, with this word. A refusal cannot be written so."""
    return f"V2.4 {period}, registration {mark[:16]}: AUTHORIZED"


def decision(period, mark, words):
    """The whole cell of the decision, letter by letter. Nothing is looked for in the rest of the row."""
    return f'{reference(period, mark)}. "{words}"'


def is_date(text):
    """A day that exists, written YYYY-MM-DD, and that has already come."""
    try:
        return isinstance(text, str) and bool(re.fullmatch(r"\d{4}-\d\d-\d\d", text)) and datetime.strptime(text, "%Y-%m-%d").date() <= datetime.now().date()
    except ValueError:
        return False


TABLE = ["| Date | Decision | Rationale | Impact |", "| --- | --- | --- | --- |"]


def decisions(text):
    """The cells of each row of the table of decisions, the one that is seen when the file is read: from its header to the first line that is not of it.
    With a block of code or anything of HTML before it nobody knows whether it is seen, and then there are none; a row with HTML, or written in another way, leaves none either.
    Right under another line it could be a row of another table. A row with an escaped bar has other cells than it seems: it is given whole, as one."""
    lines, tag = text.split("\n"), re.compile(r"<[A-Za-z/!?]")
    if lines.count(TABLE[0]) != 1:
        return []
    i = lines.index(TABLE[0])
    if lines[i + 1:i + 2] != TABLE[1:] or i and lines[i - 1] or any("```" in x or "~~~" in x or tag.search(x) for x in lines[:i]):
        return []
    out = []
    for line in lines[i + 2:]:
        if not line.strip():
            break
        if not line.startswith("| ") or tag.search(line):              # it can be a row all the same, and say the contrary: then no row counts
            return []
        out.append([line] if "\\|" in line else [x.strip() for x in line.split("|")])
    return out


def words_in_log(root, given, period, mark, commit):
    """One row of the decision log, and only one, has to have the date, the owner's words, the period and the registration."""
    words, date = given.get("words"), given.get("date")
    if not isinstance(words, str) or len(words.strip()) < 15 or not is_date(date):
        raise Closed("the authorization has no words or no date")
    text = sealed(root, LOG, commit).decode()
    rows = [c for c in decisions(text) if any(reference(period, mark).split(":")[0] in x for x in c)]      # everything that is said of this period and registration: two rows, whatever they say, are a doubt
    if " ".join(text.split()).count(reference(period, mark).split(":")[0]) != 1 or len(rows) != 1 or len(rows[0]) != 6 or rows[0][1] != date or rows[0][2] != decision(period, mark, words) or rows[0][4] != "Owner":
        raise Closed("the decision log has no row with that date, those words, this period and this registration")


RUNNING = []                                                           # the permit of the run in progress: only run() writes here


class Permit:
    """Only this file makes one. It is of one period, one snapshot and one list of cases, and cannot be changed afterwards."""

    __slots__ = ("period", "registration", "registration_sha", "opening", "opening_sha", "development", "snapshot", "snapshot_sha", "cases_sha", "commit", "_key")

    def __init__(self, key, period, registration, opening, marks, cases_sha, registration_sha="", opening_sha="", development=None, commit=""):
        if key is not _KEY:
            raise Closed("a permit is only given by gate.py")
        for k, v in dict(period=period, registration=registration, registration_sha=registration_sha, opening=opening, opening_sha=opening_sha, development=development, snapshot=dict(marks), snapshot_sha=sha(dump(marks)), cases_sha=cases_sha, commit=commit, _key=key).items():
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
        if not any(self is x for x in RUNNING):                        # the line of the register is written before any window, and a permit asked for by itself opens none
            raise Closed("no run is in progress with this permit")


def permit(root, period, reproduce=False):
    """All the conditions of C-1 but those of each case, and the comparison with market.candles, which are looked at in snapshot.py.
    What it reads goes with the permit, with its fingerprint: nobody has to read those files again."""
    root = Path(root)
    if period not in PERIODS:
        raise Closed(f"unknown period: {period}")
    now = head_commit(root)
    rows = register(root, now)                                         # an altered register closes everything, and not only a run
    reg, mark = sealed_json(root, REGISTRATION, now)
    if reg.get("code") != code(root):
        raise Closed("the code on disk is not the registered one")
    if reg.get("code") != running():
        raise Closed("the code that is running is not the registered one")
    if reg.get("code") != code(root, now):
        raise Closed("the code committed is not the registered one")
    if reg.get("versions") != versions():
        raise Closed("Python, NumPy or pandas are not the registered ones")
    if reg.get("periods") != {k: [t.isoformat() for t in v] for k, v in PERIODS.items()}:
        raise Closed("the limits of the periods are not the registered ones")
    audit, _ = sealed_json(root, AUDIT, now)
    if audit.get("auditor") != "ChatGPT" or audit.get("verdict") != "Verified" or not is_date(audit.get("date")):
        raise Closed("the registration has no favorable audit of ChatGPT")
    if audit.get("registration_sha") != mark:
        raise Closed("the audit is of another registration")
    commit = str(audit.get("commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):                       # a name, or the beginning of one, can be of another commit tomorrow
        raise Closed("the audit does not name one commit, with its forty characters")
    if git(root, "merge-base", "--is-ancestor", commit, now) is None:
        raise Closed("the audited commit is not in this history")
    if sha(committed(root, REGISTRATION, commit) or b"") != mark or code(root, commit) != reg["code"]:
        raise Closed("the audited commit does not have this registration and this code")
    if set(reg.get("snapshot") or ()) != SERIES:
        raise Closed("the registration does not have the 58 series")
    marks, listed, opening, opening_sha, development = reg.get("snapshot"), reg.get("levels_sha"), None, "", None
    given = [a for a in sealed_json(root, AUTHORIZATION, now)[0].get("authorizations", []) if a.get("period") == period and a.get("registration_sha") == mark]
    if len(given) != 1 or given[0].get("by") != "Owner" or not given[0].get("date"):
        raise Closed(f"the owner has not authorized {period} for this registration")
    words_in_log(root, given[0], period, mark, now)
    if given[0]["date"] < audit["date"]:
        raise Closed("the authorization is from before the audit")
    if period == "2026":
        opening, opening_sha = sealed_json(root, OPENING, now)
        done = ended(rows, "development", mark)
        if not done:
            raise Closed("development has not been calculated with this registration")
        kept = sealed(root, f"{RESULTS}/{result_file(root, 'development', done['result_sha']).name}", now)
        if opening.get("registration_sha") != mark or opening.get("development_result_sha") != done["result_sha"] or sha(kept) != done["result_sha"]:
            raise Closed("the opening does not match the registration and the development result")
        if results(rows, "development")[-1]["result_sha"] != done["result_sha"]:
            raise Closed("the development result of the opening was corrected afterwards")
        development = (done["result_sha"], kept)
        if opening.get("code_sha") != sha(dump(reg["code"])):
            raise Closed("the opening is not of this code")
        judged, judged_sha = sealed_json(root, DEVELOPMENT_AUDIT, now)       # its own record, of this very result
        if judged.get("auditor") != "ChatGPT" or judged.get("verdict") != "Verified" or not is_date(judged.get("date")):
            raise Closed("the development result has no favorable audit of ChatGPT")
        if judged.get("registration_sha") != mark or judged.get("development_result_sha") != done["result_sha"] or opening.get("development_audit_sha") != judged_sha:
            raise Closed("the audit of development is of another result")
        if not opening.get("snapshot_sha") or not opening.get("cases_sha"):
            raise Closed("the opening needs the second snapshot and its cases")
        if datetime.now(UTC) < PERIODS["2026"][1]:
            raise Closed("2026 has not ended")
        words_in_log(root, opening, period, mark, now)
        calculated = datetime.strptime(done["at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone().strftime("%Y-%m-%d")
        second, second_sha = sealed_json(root, SECOND, now)                  # step 2 of E-2, written the day that the snapshot was made
        if opening.get("second_snapshot_sha") != second_sha or any(second.get(k) != v for k, v in dict(registration_sha=mark, snapshot_sha=opening["snapshot_sha"], cases_sha=opening["cases_sha"]).items()) or not is_date(second.get("date")):
            raise Closed("the record of the second snapshot is not of this opening")
        if not calculated <= judged["date"] <= second["date"] <= min(opening["date"], given[0]["date"]):      # the order of E-2, by the days that are written
            raise Closed("the result, its audit, the second snapshot and the opening are not in this order")
        if second["date"] < PERIODS["2026"][1].strftime("%Y-%m-%d"):
            raise Closed("the second snapshot is from before the end of 2026")
        marks, listed = opening.get("snapshot"), opening["cases_sha"]
        if not isinstance(marks, dict) or sha(dump(marks)) != opening["snapshot_sha"]:
            raise Closed("the second snapshot is not the one of the opening")
        if set(marks) != set(reg["snapshot"]):
            raise Closed("the second snapshot does not have the registered series")
    if not marks or not listed or given[0].get("snapshot_sha") != sha(dump(marks)) or given[0].get("cases_sha") != listed:
        raise Closed(f"the owner's authorization of {period} is not of these candles and this list")
    if unfinished(rows):
        raise Closed("a former run did not end: it has to be closed first, with its reason")
    if bool(ended(rows, period, mark)) != bool(reproduce):
        raise Closed("there is nothing to reproduce" if reproduce else "this run was already made: it can only be reproduced")
    return Permit(_KEY, period, reg, opening, marks, listed, mark, opening_sha, development, now)


# ------------------------------------------------------------------ register of runs
def lines_of(text):
    """Its lines, with every character that is not the end that this file writes: another end of line is another line."""
    return text.removesuffix("\n").split("\n")


def text_of(path):
    """The text of these very bytes, without changing any end of line."""
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise Closed("the register of runs cannot be read") from None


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
    """Its bytes, to be compared whole with the ones that this file would write: nothing said twice nor in another way is the same."""
    try:
        return path.read_bytes()
    except OSError:
        return None


def ending(lines, last):
    return dump(dict(lines=lines, last=sha(last))).encode()


def recover(root):
    """The two files of the register are replaced one after the other. If the process dies between the two, the line is there and the head
    is one line behind, with the new one prepared beside it. Only that exact state is finished here; any other difference stays refused."""
    path, head = Path(root) / RUNS, Path(root) / HEAD
    if not path.is_file():
        return
    raw, new, old = lines_of(text_of(path)), head_of(part_of(head)), head_of(head)
    if len(raw) < 2 or new != ending(len(raw) - 1, raw[-1]):
        return
    if old == ending(len(raw) - 2, raw[-2]) or (len(raw) == 2 and not head.exists()):
        os.replace(part_of(head), head)


def register(root, commit="HEAD"):
    """The lines, as dicts, if the chain is whole, its end is where the head says, and what is committed is its beginning."""
    root = Path(root)
    path, head = root / RUNS, root / HEAD
    kept = committed(root, RUNS, commit)
    if not path.is_file():
        if kept is not None or head.is_file():
            raise Closed("the register of runs has disappeared")
        return []
    text = text_of(path)
    if kept is not None and not text.encode().startswith(kept):
        raise Closed("the register of runs is not a continuation of the committed one")
    raw = lines_of(text)
    if not raw or raw[0] != ",".join(COLUMNS) or not text.endswith("\n"):
        raise Closed("the register of runs cannot be read")
    rows, before = list(csv.DictReader(io.StringIO(text, newline=""))), sha(raw[0])
    if len(rows) != len(raw) - 1:
        raise Closed("the register of runs cannot be read")
    for row, line in zip(rows, raw[1:]):
        if None in row or None in row.values() or row["previous_sha"] != before:
            raise Closed("the register of runs was altered")
        before = sha(line)
    end = head_of(head)
    if end is None:
        raise Closed("the head of the register is missing")
    if end != ending(len(rows), raw[-1]):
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
    text = text_of(path) if path.is_file() else ",".join(COLUMNS) + "\n"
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
        given = permit(root, period, reproduce)
        rows = register(root, given.commit)
        mark = given.registration_sha
        former = ended(rows, period, mark)
        before = [r for r in results(rows, period) if r["registration_sha"] != mark]
        for r in results(rows):
            read_result(root, r)                                     # the former ones, whole, before adding another
        reason = given.registration.get("corrects") or {}
        if before and not reproduce and (reason.get("result_sha") != before[-1]["result_sha"] or len(str(reason.get("reason") or "").strip()) < 15):
            raise Closed("there is a former result: the new registration has to say which one it corrects, and why")
        base = dict(run=str(1 + max((int(r["run"]) for r in rows), default=0)), period=period, purpose="reproduction" if reproduce else "correction" if before else "development" if period == "development" else "opening",
                    commit=given.commit, registration_sha=mark, opening_sha=given.opening_sha, code_sha=sha(dump(given.registration["code"])),
                    snapshot_sha=given.snapshot_sha, cases_sha=given.cases_sha, **versions())
        if reproduce and any(former[k] != base[k] for k in ("registration_sha", "opening_sha", "code_sha", "snapshot_sha", "cases_sha", "python", "numpy", "pandas")):
            raise Closed("this is not a reproduction: what goes in is not what went in the first time")
        add(root, event="started", **base)
        done = []

        def finish(text):
            if done:
                raise Closed("a run has one result")
            if not any(given is x for x in RUNNING):                   # kept, and called when the lock is not taken any more
                raise Closed("this run is not in progress")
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
            RUNNING.clear()                                            # with its end written, it opens no more windows
        RUNNING.append(given)
        try:
            yield given, finish
            if not done:
                raise Closed("the run ended without a result")
        except BaseException as e:
            if not done:                                             # only the kind of error: its text could carry a price
                add(root, event="failed", note=str(e) if isinstance(e, Closed) else type(e).__name__, **base)
            raise
        finally:
            RUNNING.clear()


# ------------------------------------------------------------------ this file too
if globals().get("OWN"):                                               # the copy that stays: it was executed from the bytes of this fingerprint
    LOADED["gate.py"] = OWN, sys.modules[__name__]  # noqa: F821
    sys.meta_path.insert(0, Source())
else:                                                                  # the copy that Python read by itself, nobody knows from which bytes: it only puts the other one in its place
    _data = (HERE / "gate.py").read_bytes()
    _module = ModuleType(__name__)
    _module.__file__, _module.__spec__, _module.OWN = str(HERE / "gate.py"), __spec__, sha(_data)
    sys.modules[__name__] = _module
    exec(compile(_data, _module.__file__, "exec", dont_inherit=True), _module.__dict__)
