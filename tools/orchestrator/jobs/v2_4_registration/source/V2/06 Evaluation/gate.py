"""V2.4: the lock and the register of runs. No real close leaves snapshot.py without a permit of this file.

A permit needs, all of it committed and equal on disk: the registration, ChatGPT's audit of that same commit, and the owner's words for
that period and that registration. Whatever is missing, repeated or cannot be read closes. There is no option that skips it.
It does not stop somebody who reads the candles by himself: it stops this program, and it leaves a trace of each run.
"""
import csv
import fcntl
import hashlib
import io
import json
import os
import platform
import subprocess
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import numpy
import pandas

ROOT = Path(__file__).resolve().parents[2]
CODE, DOCS = "V2/06 Evaluation", "V2/99 History"
PRODUCT = ("outcomes.py", "second.py", "volume.py", "gate.py", "snapshot.py", "cases.py", "analysis.py", "synthetic.py", "evaluate.py", "report.py", "store.py", "followup.py", "results.sql")
REGISTRATION, AUDIT, AUTHORIZATION, OPENING = (f"{DOCS}/V2_4_{n}.json" for n in ("REGISTRATION", "REGISTRATION_AUDIT", "AUTHORIZATIONS", "OPENING"))
LOG, RUNS, HEAD = f"{DOCS}/V2_DECISION_LOG.md", f"{DOCS}/V2_4_RUNS.csv", f"{DOCS}/V2_4_RUNS.head"
RESULTS = f"{DOCS}/V2_4_RESULTS"                                       # one file for each result, named by its fingerprint: a correction never replaces one
UTC = timezone.utc
# Publication from the first moment on, and end of the window up to the second, that one included
PERIODS = {"development": (datetime(2017, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC)), "2026": (datetime(2026, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))}
COLUMNS = ("run", "event", "at_utc", "purpose", "period", "commit", "registration_sha", "opening_sha", "code_sha", "snapshot_sha", "cases_sha", "python", "numpy", "pandas", "result_sha", "note", "previous_sha")
_KEY = object()


class Closed(Exception):
    """The lock does not open. The message never says a price nor an outcome."""


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"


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
    def once(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise Closed(f"{name} says something twice")
        return dict(pairs)
    try:
        return json.loads(sealed(root, name), object_pairs_hook=once)
    except ValueError:
        raise Closed(f"{name} cannot be read") from None


def code(root, commit=None):
    """{file: fingerprint} of the product, on disk or in a commit."""
    out = {}
    for n in PRODUCT:
        data = committed(root, f"{CODE}/{n}", commit) if commit else (Path(root) / CODE / n).read_bytes() if (Path(root) / CODE / n).is_file() else None
        if data is None:
            raise Closed(f"{n} is missing")
        out[n] = sha(data)
    return out


def words_in_log(root, words):
    if not isinstance(words, str) or len(words.strip()) < 15 or words not in sealed(root, LOG).decode():
        raise Closed("the words of the owner are not in the decision log")


class Permit:
    """Only this file makes one. It is of one period, one snapshot and one list of cases, and cannot be changed afterwards."""

    __slots__ = ("period", "registration", "opening", "snapshot", "snapshot_sha", "cases_sha", "_key")

    def __init__(self, key, period, registration, opening, marks, cases_sha):
        if key is not _KEY:
            raise Closed("a permit is only given by gate.py")
        for k, v in dict(period=period, registration=registration, opening=opening, snapshot=dict(marks), snapshot_sha=sha(dump(marks)), cases_sha=cases_sha, _key=key).items():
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
    """All the conditions of C-1 but those of each case, which are looked at in snapshot.py."""
    root = Path(root)
    if period not in PERIODS:
        raise Closed(f"unknown period: {period}")
    reg = sealed_json(root, REGISTRATION)
    mark = sha(sealed(root, REGISTRATION))
    if reg.get("code") != code(root):
        raise Closed("the code on disk is not the registered one")
    if reg.get("code") != code(root, "HEAD"):
        raise Closed("the code committed is not the registered one")
    if reg.get("versions") != versions():
        raise Closed("Python, NumPy or pandas are not the registered ones")
    if reg.get("periods") != {k: [t.isoformat() for t in v] for k, v in PERIODS.items()}:
        raise Closed("the limits of the periods are not the registered ones")
    audit = sealed_json(root, AUDIT)
    if audit.get("auditor") != "ChatGPT" or audit.get("verdict") != "Verified" or not audit.get("date"):
        raise Closed("the registration has no favorable audit of ChatGPT")
    if audit.get("registration_sha") != mark:
        raise Closed("the audit is of another registration")
    commit = str(audit.get("commit") or "")
    if len(commit) < 7 or git(root, "merge-base", "--is-ancestor", commit, "HEAD") is None:
        raise Closed("the audited commit is not in this history")
    if sha(committed(root, REGISTRATION, commit) or b"") != mark or code(root, commit) != reg["code"]:
        raise Closed("the audited commit does not have this registration and this code")
    marks, listed, opening = reg.get("snapshot"), reg.get("levels_sha"), None
    given = [a for a in sealed_json(root, AUTHORIZATION).get("authorizations", []) if a.get("period") == period and a.get("registration_sha") == mark]
    if len(given) != 1 or given[0].get("by") != "Owner" or not given[0].get("date"):
        raise Closed(f"the owner has not authorized {period} for this registration")
    words_in_log(root, given[0].get("words"))
    if period == "2026":
        opening = sealed_json(root, OPENING)
        done = ended(register(root), "development", mark)
        if not done:
            raise Closed("development has not been calculated with this registration")
        if opening.get("registration_sha") != mark or opening.get("development_result_sha") != done["result_sha"] or sha(sealed(root, f"{RESULTS}/{result_file(root, 'development', done['result_sha']).name}")) != done["result_sha"]:
            raise Closed("the opening does not match the registration and the development result")
        if opening.get("development_audit") != "Verified" or not opening.get("snapshot_sha") or not opening.get("cases_sha"):
            raise Closed("the opening needs the audit of development, the second snapshot and its cases")
        if datetime.now(UTC) < PERIODS["2026"][1]:
            raise Closed("2026 has not ended")
        words_in_log(root, opening.get("words"))
        marks, listed = opening.get("snapshot"), opening["cases_sha"]
        if not isinstance(marks, dict) or sha(dump(marks)) != opening["snapshot_sha"]:
            raise Closed("the second snapshot is not the one of the opening")
    if not marks or not listed or given[0].get("snapshot_sha") != sha(dump(marks)) or given[0].get("cases_sha") != listed:
        raise Closed(f"the owner's authorization of {period} is not of these candles and this list")
    return Permit(_KEY, period, reg, opening, marks, listed)


# ------------------------------------------------------------------ register of runs
def lines_of(text):
    return text.splitlines()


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
    try:
        end = json.loads(head.read_text())
    except (OSError, ValueError):
        raise Closed("the head of the register is missing") from None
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
    if not path.is_file() or sha(path.read_bytes()) != row["result_sha"]:
        raise Closed(f"the result of run {row['run']} is missing or was altered")
    return path.read_bytes()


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
    for name, content in ((path, text + out.getvalue()), (Path(root) / HEAD, dump(dict(lines=len(rows) + 1, last=sha(out.getvalue().rstrip("\n")))))):
        part = name.with_name(name.name + ".part")
        part.write_text(content, encoding="utf-8")
        os.replace(part, name)
    return row


@contextmanager
def alone(root):
    """One process at a time, from before the first line until after the last one."""
    with open(Path(root) / f"{RUNS}.lock", "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Closed("another run is in progress") from None
        yield


def close_unfinished(root, reason):
    """An interrupted run is closed as failed, with its reason, before another one."""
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
        mark = sha(sealed(root, REGISTRATION))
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
        opening = root / OPENING
        base = dict(run=str(1 + max((int(r["run"]) for r in rows), default=0)), period=period, purpose="reproduction" if reproduce else "correction" if before else "development" if period == "development" else "opening",
                    commit=(git(root, "rev-parse", "HEAD") or b"").decode().strip(), registration_sha=mark, opening_sha=sha(opening.read_bytes()) if period == "2026" else "", code_sha=sha(dump(given.registration["code"])),
                    snapshot_sha=given.snapshot_sha, cases_sha=given.cases_sha, **versions())
        add(root, event="started", **base)
        done = []

        def finish(text):
            if done:
                raise Closed("a run has one result")
            mine = sha(text)
            if reproduce and mine != former["result_sha"]:
                raise Closed("the reproduction gives another result")
            if not reproduce:
                target = result_file(root, period, mine)
                target.parent.mkdir(exist_ok=True)
                if target.exists():
                    raise Closed("there is already a file with this result")
                part = target.with_name(target.name + ".part")
                part.write_text(text, encoding="utf-8")
                os.replace(part, target)
                target.chmod(0o444)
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
