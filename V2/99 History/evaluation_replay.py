"""python -B evaluation_replay.py      what V2.4 rests on, made again now. V2_4_REPLAY.md, V2_4_REPLAY_CASES.csv and V2_4_REPLAY_HISTORIES.csv. It writes nothing else.
  evaluation_replay.py --simulation FOLDER [--cells N]    for the auditor: only part 2, from the two lists of cases of that folder, without any candle.
                                                          It writes nothing and compares with the files delivered. N: the first cells only
  evaluation_replay.py --cases                            for the auditor, on the computer that has the candles: only part 1. It writes nothing, compares
                                                          with the files delivered and says fingerprints, counts and openings: never an outcome nor a price

1. The cases. The program that ChatGPT audited and ran in round 13, diagnostic_v2_4_cases.py, with the frozen reference and without any code of
   the product, reads the 58 files of candles again: the fingerprint of each series, its cases, and how many differ from the list that he
   audited and from the one that is registered. It calculates no outcome and says no price.
2. The simulation. The 72 cells, 10,000 invented histories each, and the comparisons with the reference, with the seeds of V2_4_SIMULATION.json.
"""
import csv
import hashlib
import io
import json
import sys
import time
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "V2/06 Evaluation"), str(ROOT / "V2/99 History")]
import cases  # noqa: E402
import diagnostic_v2_4_cases as audited  # noqa: E402
import gate  # noqa: E402
import evaluate  # noqa: E402
import synthetic  # noqa: E402
import volume  # noqa: E402

DOCS, DATA = ROOT / gate.DOCS, ROOT / "data/curated/v2_evaluation"
sha = lambda x: hashlib.sha256(x).hexdigest()  # noqa: E731


def the_cases(save=True):
    with Pool() as pool:
        done = pool.map(audited.one, audited.ASSETS, chunksize=1)
    found, text = sorted(c for d in done for c in d[0]), io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([audited.FIELDS, *found])
    marks = io.StringIO()
    csv.writer(marks, lineterminator="\n").writerows([["asset", "market", "timeframe", "part", "candles", "first_open_utc", "last_open_utc", "sha256"], *(p for d in done for p in d[1])])
    registered = json.loads((ROOT / gate.REGISTRATION).read_text())
    listed = cases.read((ROOT / evaluate.LEVELS).read_text(encoding="utf-8"), registered["levels_sha"])
    wrong = {k[:2] for k in cases.differences(listed, [dict(zip(audited.FIELDS, c)) for c in found])}
    same = lambda a, b: "the same bytes" if a == b else "DIFFERENT"  # noqa: E731
    head = [["The list, against the audited `v2_4_cases.csv`", f"`{sha(text.getvalue().encode())}`", same(text.getvalue().encode(), (DATA / "v2_4_cases.csv").read_bytes())],
            ["The fingerprints, against `V2_4_SNAPSHOT.csv`", f"`{sha(marks.getvalue().encode())}`", same(marks.getvalue().encode(), (DOCS / "V2_4_SNAPSHOT.csv").read_bytes())],
            ["The frozen reference", f"`{sha((ROOT / cases.REFERENCE).read_bytes())}`", "the registered one" if sha((ROOT / cases.REFERENCE).read_bytes()) == registered["reference_sha"] else "DIFFERENT"]]
    rows = []
    for d in done:
        for pair, _, tf, part, candles, first, last, mark in d[1]:
            if part == "whole":
                n = sum(c[:2] == (pair, tf) for c in found)
                rows.append([f"{pair} {tf}", candles, first, last, f"`{mark}`", "yes" if registered["snapshot"][f"{pair}_{tf}"] == mark else "NO", n, "yes" if (pair, tf) in wrong else 0])
    listed = {(c["asset"], c["timeframe"], c["side"], f"{c['opens']:%Y-%m-%d %H:%M}") for c in listed if c["case"]}
    kept = {tuple(r) for r in csv.reader(open(DATA / "v2_4_cases.csv", encoding="utf-8"))}
    each = [[*c[:4], sha(",".join(c).encode())[:16], "yes" if tuple(c) in kept else "NO", "yes" if tuple(c[:4]) in listed and tuple(c) not in wrong else "NO"] for c in (tuple(map(str, c)) for c in found)]
    names = ["asset", "timeframe", "side", "opens_utc", "sha256_of_the_case_now", "in_the_audited_list", "in_the_registered_list"]
    if save:
        write("V2_4_REPLAY_CASES.csv", names, each)
    else:
        with open(DOCS / "V2_4_REPLAY_CASES.csv", encoding="utf-8", newline="") as f:
            head.append(["Case by case, against `V2_4_REPLAY_CASES.csv`", len(each), "the same" if list(csv.reader(f)) == [names, *each] else "DIFFERENT"])
    good = all(r[5:] == ["yes", "yes"] for r in each) and all(not r[2].startswith("DIFF") for r in head) and not wrong and len(rows) == 58 and all(r[5] == "yes" for r in rows)
    return good, len(found), head, rows


def cases_for_the_auditor():
    """Part 1, and the openings of the 58 series against V2_4_PRESENCE.csv. Of each candle it looks at its hour here, and at nothing else."""
    import registration_evidence
    good, n, head, series = the_cases(save=False)
    openings = registration_evidence.presence(sorted((DATA / "snapshot").glob("*.csv")))
    with open(DOCS / "V2_4_PRESENCE.csv", encoding="utf-8", newline="") as f:
        alike = list(csv.reader(f))[1:] == [list(map(str, r)) for r in openings]
    head.append(["Openings of each series, against `V2_4_PRESENCE.csv`", len(openings), "the same" if alike else "DIFFERENT"])
    good = good and alike and len(openings) == 58 and all(not str(r[2]).startswith("DIFF") for r in head)
    for r in series:
        print(f"{r[0]:<14} candles {r[1]:>6}  {r[2]} to {r[3]}  sha256 {r[4].strip('`')}  registered {r[5]}  cases {r[6]:>4}  different {r[7]}")
    print()
    for what, value, result in head:
        print(f"{what}: {str(value).strip('`')}: {result}")
    print(f"\nSeries: {len(series)}. Cases: {n:,}. RESULT: {'OK' if good else 'FAILED'}")
    return 0 if good else 1


def write(name, head, rows):
    with open(DOCS / name, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([head, *rows])


def from_lists(folder):
    """The rows of the verdicts, as evaluate.primary() gives them, but from the two lists: the audited one says which windows are whole."""
    with open(Path(folder) / "v2_4_cases.csv", encoding="utf-8") as f:
        whole = {(r["asset"], r["timeframe"], r["side"], r["opens_utc"]) for r in csv.DictReader(f) if r["candles"] == "complete"}
    listed = cases.read((Path(folder) / "v2_4_levels.csv").read_text(encoding="utf-8"), json.loads((ROOT / gate.REGISTRATION).read_text())["levels_sha"])
    return [c for c in listed if c["case"] and c["period"] == "development" and c["group"] == "primary" and (c["asset"], c["timeframe"], c["side"], f"{c['opens']:%Y-%m-%d %H:%M}") in whole]


HISTORIES = ["what", "comparison", "history", "cases", *(f"{who}_{k}" for who in ("product", "reference") for k in ("result", "estimate", "low", "high"))]


def histories(rows):
    """Each history that synthetic.py compares with the reference, with what each one said. It listens to the two functions while they are called."""
    reference, out, product = cases.reference(ROOT), [], volume.compare
    frozen, last = reference.compare, {}

    def say(what, comparison):
        a, b = last.pop("a"), last.pop("b")
        out.append([what, comparison, last["seed"], last["n"], *(x if isinstance(x, str) else "" if x is None else repr(round(float(x), 9)) for x in (a["verdict"], a["estimate"], a["low"], a["high"], b["result"], b.get("estimate"), b.get("low"), b.get("high")))])

    def mine(m, *a):
        last.update(a=product(m, *a), n=len(m))
        return last["a"]

    def theirs(*a):
        last["b"] = frozen(*a)
        return last["b"]
    volume.compare, reference.compare = mine, theirs
    try:
        different = []
        for k, kind in enumerate(synthetic.KINDS):
            for s in range(400):
                last["seed"] = s
                wrong, n = synthetic.same_as(reference, rows, k, [s])
                different += wrong
                if n:
                    say("bands", synthetic.name(*kind))
        seen, s = 0, 0
        while seen < 100:
            last["seed"] = s
            n, wrong = synthetic.lost_draws(reference, [s])
            different += wrong
            if n:
                say("lost draws", "")
            seen, s = seen + n, s + 1
    finally:
        volume.compare, reference.compare = product, frozen
    return out, different


def for_the_auditor(folder, cells):
    rows, kept = from_lists(folder), json.loads((ROOT / evaluate.SIMULATION).read_text())
    made, different = histories(rows)
    with open(DOCS / "V2_4_REPLAY_HISTORIES.csv", encoding="utf-8", newline="") as f:
        said = list(csv.reader(f))
    print(f"{len(rows)} cases. {len(made)} histories, {len(different)} where the product and the reference differ. The file delivered: {'the same' if said == [HISTORIES, *(list(map(str, r)) for r in made)] else 'DIFFERENT'}", flush=True)
    print("Method:", synthetic.method(ROOT / gate.CODE) == kept["method"], "Shares:", synthetic.right_reference(rows), flush=True)
    before = {(c["comparison"], c["aim"], c["luck"]): c for c in kept["cells"]}
    for k, a, x in [(k, a, x) for k in range(4) for a in synthetic.AIMS for x in synthetic.LUCK][:cells]:
        c = synthetic.cell(rows, k, a, x)
        print(c["comparison"], c["luck"], c["aim"], c["contains"], c["favorable"], c["unfavorable"], c["histories"], "the same" if all(c[n] == before[c["comparison"], a, x][n] for n in ("contains", "favorable", "unfavorable", "histories")) else "DIFFERENT", flush=True)
    return 0


def the_simulation():
    rows, kept = evaluate.primary(ROOT), json.loads((ROOT / evaluate.SIMULATION).read_text())
    alike = from_lists(DATA) == rows
    listened, wrong = histories(rows)
    write("V2_4_REPLAY_HISTORIES.csv", HISTORIES, listened)
    jobs = [(rows, k, a, x) for k in range(4) for a in synthetic.AIMS for x in synthetic.LUCK]
    seeds = [(str(ROOT), rows, k, list(range(s, 400, 20))) for k in range(4) for s in range(20)]
    with Pool() as pool:
        made, same = pool.map(evaluate._cell, jobs, chunksize=1), pool.map(evaluate._same, seeds, chunksize=1)
    before = {(c["comparison"], c["aim"], c["luck"]): c for c in kept["cells"]}
    keys = ("contains", "favorable", "unfavorable", "histories")
    table = [[c["comparison"], c["luck"], c["aim"], *(c[k] for k in keys), "the same" if all(c[k] == before[c["comparison"], c["aim"], c["luck"]][k] for k in keys) else "DIFFERENT"] for c in made]
    different, compared = [x for d, _ in same for x in d], sum(n for _, n in same)
    seen, lost = synthetic.lost_draws(cases.reference(ROOT))
    lines = [["Method of the calculation", f"`{synthetic.method(ROOT / gate.CODE)}`", "the one of the simulation" if synthetic.method(ROOT / gate.CODE) == kept["method"] else "DIFFERENT"],
             ["Cases, from the candles", len(rows), "the same ones from the two lists alone" if alike else "DIFFERENT"], ["Histories of `V2_4_REPLAY_HISTORIES.csv`, one by one", len(listened), f"{len(wrong)} different"],
             ["Cells", len(table), f"{sum(r[-1] != 'the same' for r in table)} different"], ["Histories against `compare()` of the reference", compared, f"{len(different)} different; {kept['compared']} the first time"],
             ["Histories where the reference loses its draws, chosen by the reference alone", seen, f"{len(lost)} different"]]
    return alike and not wrong and len(listened) == compared + seen and not different and not lost and seen == 100 and compared == kept["compared"] and all(r[-1] == "the same" for r in table) and len(table) == 72, lines, table


def main():
    began = time.time()
    a, n, head, series = the_cases()
    b, lines, cells = the_simulation()
    t = audited.table
    text = "\n".join(["# V2.4 — The cases and the simulation, made again", "", f"Generated by `evaluation_replay.py`, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, in {time.time() - began:.0f} s. **No outcome was calculated and no price is said.**", "",
                      f"**RESULT: {'OK' if a and b else 'FAILED'}**", "", "## The cases, from the 58 files", "",
                      f"{n:,} cases, made by the program that was audited and run in round 13, `diagnostic_v2_4_cases.py`, `{sha(Path(audited.__file__).read_bytes())[:16]}`. It uses no code of the product.", "", t(["What", "SHA-256 now", "Result"], head), "",
                      "`Different`: cases of that series whose volume, band, group or period is not the one of the registered list, or that are only in one of the two.", "",
                      t(["Series", "Candles", "First opening", "Last", "SHA-256 of its candles", "Registered", "Cases", "Different"], series), "", "## The simulation", "", "Every hit is invented.", "", t(["What", "Now", "Result"], lines), "",
                      t(["Comparison", "Luck", "T", "Contain T", "Favorable", "Unfavorable", "Histories", "Against the first time"], cells), ""])
    (DOCS / "V2_4_REPLAY.md").write_text(text, encoding="utf-8")
    print(text[:3000])
    return 0 if a and b else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--cases"]:
        sys.exit(cases_for_the_auditor())
    if a and a[0] != "--simulation":
        sys.exit(__doc__)
    sys.exit(for_the_auditor(a[1], int(a[3]) if a[2:3] == ["--cells"] else 72) if a[:1] == ["--simulation"] else main())
