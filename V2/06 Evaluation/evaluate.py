"""V2.4: the only command of the evaluation.

  evaluate.py synthetic [--part N/M]    the test of E-6. Invented outcomes
  evaluate.py checks                    the rest of E-6: the four values of C, and the draws that are lost. Seconds
  evaluate.py register                  snapshot, list of cases and fingerprints. It calculates no outcome
  evaluate.py development               2017 to 2025, once. Only with the audit of the registration and the owner's authorization
  evaluate.py opening                   2026, once. Only with its opening
  evaluate.py reproduce PERIOD          the same bytes again
  evaluate.py close "REASON"            closes a run that was interrupted
  evaluate.py status                    what the lock says
  evaluate.py correct "REASON"          a new registration, after a result, that says what it corrects

On the screen it never writes a price nor a result: only that a run ended, and its fingerprint.
"""
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

import gate                                                            # the first one: it loads the others

import analysis
import cases
import second
import snapshot
import synthetic
from outcomes import outcome

DATA = "data/curated/v2_evaluation"
LEVELS = f"{DATA}/v2_4_levels.csv"
PARTS, SIMULATION, CHECKS = f"{DATA}/simulation", f"{gate.DOCS}/V2_4_SIMULATION.json", f"{gate.DOCS}/V2_4_SIMULATION_CHECKS.json"
AUDITED, MARKS = f"{DATA}/v2_4_cases.csv", f"{gate.DOCS}/V2_4_SNAPSHOT.csv"
CUT = datetime(2026, 12, 27, 16, tzinfo=timezone.utc)
STEP = {"4h": 4, "1d": 24}
EPOCH = datetime(2017, 1, 1, tzinfo=timezone.utc)


def hour(t):
    return int((t - EPOCH).total_seconds() // 3600)


# ------------------------------------------------------------------ registration
def make_snapshot(root, marks):
    """The candles closed by the cut, byte by byte, from the files of the download. Each one has to have its audited fingerprint."""
    folder = Path(root) / snapshot.FOLDER["development"]
    folder.mkdir(parents=True, exist_ok=True)
    for r in marks:
        name = f"{r['asset']}_{r['timeframe']}"
        lines = (Path(root) / "data/curated/v2_candles" / f"{name}.csv").read_bytes().splitlines(keepends=True)
        data = b"".join(lines[:1] + [x for x in lines[1:] if x[:16] <= r["last_open_utc"].encode()])
        if gate.sha(data) != r["sha256"]:
            raise gate.Closed(f"{name}: its candles are not the audited ones")
        (folder / f"{name}.csv").write_bytes(data)
    return snapshot.prints(folder)


def prepare(root):
    """(fingerprints of the series, rows, text of the list). No outcome."""
    root = Path(root)
    with open(root / MARKS, encoding="utf-8") as f:
        marks = [r for r in csv.DictReader(f) if r["part"] == "whole"]
    prints = make_snapshot(root, marks)
    rows = cases.build(root, root / snapshot.FOLDER["development"], sorted({(r["asset"], r["market"]) for r in marks}))
    with open(root / AUDITED, encoding="utf-8") as f:
        wrong = cases.differences(rows, list(csv.DictReader(f)))
    if wrong:
        raise gate.Closed(f"{len(wrong)} cases are not those of the audited list")
    text = cases.write(rows)
    (root / LEVELS).write_text(text, encoding="utf-8")
    if cases.read(text, gate.sha(text)) != rows:
        raise gate.Closed("the list does not survive being written and read")
    return prints, rows, text


def primary(root, period="development"):
    """The rows of the verdicts, without outcome: for the simulation. Of 2026, those whose window is whole in this snapshot."""
    prints, rows, text = prepare(root)
    snap = snapshot.Snapshot(Path(root) / snapshot.FOLDER["development"], prints, text)
    return [c for c in rows if c["case"] and c["period"] == period and c["group"] == "primary" and not snap.missing(c)]


def register(root, reason=None):
    root = Path(root)
    former = gate.results(gate.register(root), "development")
    prints, rows, text = prepare(root)
    done = json.loads((root / SIMULATION).read_text())
    if not done["accepted"] or done["method"] != synthetic.method(root / gate.CODE):
        raise gate.Closed("the test of E-6 has not been passed by this code")
    more = json.loads((root / CHECKS).read_text())
    if not more["accepted"] or more["method"] != synthetic.checks_method(root / gate.CODE):
        raise gate.Closed("the rest of the test of E-6 has not been passed by this code")
    if bool(former) != bool(reason):
        raise gate.Closed("there is a result already: only a correction, with its reason, can be registered" if former else "there is nothing to correct")
    value = dict(version=1, made_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), code=gate.code(root), versions=gate.versions(), periods={k: [t.isoformat() for t in v] for k, v in gate.PERIODS.items()}, snapshot=prints,
                 levels_sha=gate.sha(text), rows=len(rows), cases=dict(Counter(c["period"] for c in rows if c["case"])), issued=dict(Counter(c["period"] for c in rows if c["issued"])), reference_sha=cases.REFERENCE_SHA,
                 rule_sha=gate.sha((root / gate.DOCS / "V2_D2_RULE_1_0.md").read_bytes()), simulation_sha=gate.sha((root / SIMULATION).read_bytes()), checks_sha=gate.sha((root / CHECKS).read_bytes()), labels=done["labels"], corrects=dict(result_sha=former[-1]["result_sha"], reason=reason) if former else None, decisions="E-1 to E-7, approved by the owner on 2026-12-29")
    (root / gate.REGISTRATION).write_text(gate.dump(value), encoding="utf-8")
    return value


# ------------------------------------------------------------------ runs
def results(rows, snap, given, now):
    """Each row with its state and result, calculated twice, by two different ways."""
    out = []
    for c in rows:
        window = snap.window(c, given)
        a = outcome(c["timeframe"], c["side"], c["published"], c["close"], c["invalidation"], c["target"], window, now)
        b = second.judge(c["timeframe"], c["side"], hour(c["published"]), c["invalidation"], c["target"], [hour(w.opens) for w in window], [w.close for w in window], [w.final for w in window], hour(now))
        if (a.state, a.result, a.decided and hour(a.decided)) != b:
            raise gate.Closed("the two calculations of an outcome do not agree")
        out.append(c | dict(state=a.state, result=a.result))
    return out


def evaluate(root, period, reproduce=False):
    root = Path(root)
    with gate.run(root, period, reproduce) as (given, finish):
        reference = cases.reference(root)                              # the frozen one, or nothing is calculated
        text = (root / (LEVELS if period == "development" else given.opening["levels"])).read_bytes().decode("utf-8")      # the bytes as they are: another end of line is another list
        snap = snapshot.Snapshot(root / snapshot.FOLDER[period], given.snapshot, text)
        snap.belongs(given)
        snap.reaches(period)
        snap.compare_with_market()
        mine = results([c for c in snap.rows if c["period"] == period], snap, given, snap.cutoff)       # every candle of a snapshot is final, and it knows nothing after its cut
        value = analysis.evaluate(mine, period, given.registration["labels"])
        if analysis.same_as_reference(reference, mine, value["comparisons"]):
            raise gate.Closed("the comparisons are not those of the frozen reference")
        between = [c for c in snap.rows if c["period"] == "between periods"]
        value["left_out_between_periods"] = dict(cases=sum(c["case"] for c in between), issued=sum(c["issued"] for c in between))
        value["provenance"] = dict(registration_sha=given.registration_sha, snapshot_sha=given.snapshot_sha, cases_sha=given.cases_sha, code_sha=gate.sha(gate.dump(given.registration["code"])), rule="1.0",
                                   first=gate.PERIODS[period][0].isoformat(), last=gate.PERIODS[period][1].isoformat(), corrects=given.registration.get("corrects"), **gate.versions())
        if period == "2026":
            mark, kept = given.development                              # the one that the opening names, as its permit read it
            value |= dict(readings=analysis.readings(json.loads(kept), value), read_with=mark)
        text = gate.dump(value)
        finish(text)
        return gate.sha(text)


# ------------------------------------------------------------------ the test of E-6
def _cell(job):
    return synthetic.cell(*job)


def _same(job):
    root, rows, kind, seeds = job
    return synthetic.same_as(cases.reference(root), rows, kind, seeds)


def simulate(root, part=0, parts=1):
    """One part of the work, kept in its own file. The last one to be missing joins them all."""
    root = Path(root)
    rows, folder = primary(root), root / PARTS
    folder.mkdir(parents=True, exist_ok=True)
    mark = gate.sha(synthetic.method(root / gate.CODE) + repr((parts, len(rows))))[:12]
    jobs = [(rows, k, a, x) for k in range(4) for a in synthetic.AIMS for x in synthetic.LUCK][part::parts]
    seeds = [(str(root), rows, k, list(range(s, 400, 20))) for k in range(4) for s in range(20)][part::parts]
    with Pool() as pool:
        value = dict(cells=pool.map(_cell, jobs, chunksize=1), same=pool.map(_same, seeds, chunksize=1))
    (folder / f"{mark}-{part}.json").write_text(gate.dump(value))
    found = sorted(folder.glob(f"{mark}-*.json"))
    print(f"part {part + 1} of {parts}: done. {len(found)} of {parts}")
    if len(found) < parts:
        return None
    all_ = [json.loads(p.read_text()) for p in found]
    order = {(synthetic.name(*k), a, x): i for i, (k, a, x) in enumerate((k, a, x) for k in synthetic.KINDS for a in synthetic.AIMS for x in synthetic.LUCK)}
    cells = sorted((c for v in all_ for c in v["cells"]), key=lambda c: order[c["comparison"], c["aim"], c["luck"]])
    different, compared, right = [x for v in all_ for d, _ in v["same"] for x in d], sum(n for v in all_ for _, n in v["same"]), synthetic.right_reference(rows)
    accepted, labels, table = synthetic.judge(cells, right, different, compared)
    out = dict(accepted=accepted, labels=labels, cells=table, reference=right, different=different, compared=compared, seed=synthetic.SEED, method=synthetic.method(root / gate.CODE))
    (root / SIMULATION).write_text(gate.dump(out), encoding="utf-8")
    print(f"RESULT: {'ACCEPTED' if accepted else 'REJECTED'}, {len(labels)} comparisons with a label")
    return out


def checks(root):
    """What the simulation did not look at, added after Codex's audit. It repeats none of its histories and touches none of its code."""
    root = Path(root)
    out = synthetic.checks(cases.reference(root), {p: primary(root, p) for p in gate.PERIODS}) | dict(method=synthetic.checks_method(root / gate.CODE))
    (root / CHECKS).write_text(gate.dump(out), encoding="utf-8")
    print("RESULT:", "ACCEPTED" if out["accepted"] else "REJECTED")
    return out


def main(args, root=gate.ROOT):
    try:
        if args[:1] == ["synthetic"]:
            part, parts = (int(x) for x in args[2].split("/")) if args[1:2] == ["--part"] else (1, 1)
            simulate(root, part - 1, parts)
        elif args == ["checks"]:
            checks(root)
        elif args == ["register"]:
            r = register(root)
            print(f"Registered: {r['rows']:,} rows. Cases: {r['cases']}. No outcome was calculated.\nIt opens nothing: it needs ChatGPT's audit, the owner's commit and his authorization.")
        elif args in (["development"], ["opening"]):
            print("Ended. Result:", evaluate(root, "2026" if args == ["opening"] else "development"))
        elif len(args) == 2 and args[0] == "reproduce":
            print("The same bytes:", evaluate(root, args[1], True))
        elif len(args) == 2 and args[0] == "close" and args[1].strip():
            gate.close_unfinished(root, args[1])
            print("Closed as failed.")
        elif len(args) == 2 and args[0] == "correct" and len(args[1].strip()) >= 15:
            r = register(root, args[1])
            print("Registered as a correction of", r["corrects"]["result_sha"][:16], "- the original stays. It needs its own audit and authorization.")
        elif args == ["status"]:
            for p in gate.PERIODS:
                try:
                    gate.permit(root, p)
                    print(f"{p}: OPEN")
                except gate.Closed as e:
                    print(f"{p}: closed. {e}")
        else:
            print(__doc__)
            return 2
    except gate.Closed as e:
        print("CLOSED:", e)
        return 1
    return 0


if __name__ == "__main__":
    import evaluate as verified                                         # what works is the copy that gate.py loads, from the bytes of its fingerprint

    sys.exit(verified.main(sys.argv[1:]))
