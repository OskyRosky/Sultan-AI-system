"""python -B evaluation_replay.py      for the auditor, who cannot run it: what V2.4 rests on, made again now. V2_4_REPLAY.md. It writes nothing else.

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
import evaluate  # noqa: E402
import gate  # noqa: E402
import synthetic  # noqa: E402

DOCS, DATA = ROOT / gate.DOCS, ROOT / "data/curated/v2_evaluation"
sha = lambda x: hashlib.sha256(x).hexdigest()  # noqa: E731


def the_cases():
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
    good = all(not r[2].startswith("DIFF") for r in head) and not wrong and len(rows) == 58 and all(r[5] == "yes" for r in rows)
    return good, len(found), head, rows


def the_simulation():
    rows, kept = evaluate.primary(ROOT), json.loads((ROOT / evaluate.SIMULATION).read_text())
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
             ["Cells", len(table), f"{sum(r[-1] != 'the same' for r in table)} different"], ["Histories against `compare()` of the reference", compared, f"{len(different)} different; {kept['compared']} the first time"],
             ["Histories where the reference loses its draws, chosen by the reference alone", seen, f"{len(lost)} different"]]
    return not different and not lost and seen == 100 and compared == kept["compared"] and all(r[-1] == "the same" for r in table) and len(table) == 72, lines, table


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
    sys.exit(main())
