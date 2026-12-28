"""V2.2 criterion 5: input and comparison for an implementation written by somebody else.

  python3 "V2/02 Data Platform/market/independent.py" prepare    write the frozen input files
  python3 "V2/02 Data Platform/market/independent.py" compare    compare the files that the other author delivers
  python3 "V2/02 Data Platform/market/independent.py" explain    why the column `condition` differs

The specification is V2/99 History/V2_2_INDEPENDENT_IMPLEMENTATION.md. The other author must not open this
file nor any code named there.
"""
import csv
import hashlib
import random
import sys
import zipfile
from collections import Counter

import pandas as pd

import structure
from load_market import CSV, REPO

ASSETS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "LINKUSDT", "PEPEUSDT")     # those of the visual review
END = "2026-12-27 12:00"
FOLDER = REPO / "data" / "curated" / "v2_independent"    # ignored by Git
# Fixed on 2026-12-27, before anybody wrote the other implementation
HASHES = {
    "BTCUSDT_4h.csv": "1b6331a60cb40111f983c91f1f02c9dfbdd61ab3e8e07ba08f4248809252bbf4",
    "BTCUSDT_1d.csv": "0c15f0fe4c98d0e2930f95e0c401c8769bae0f926624ad507018b90ec29ed342",
    "ETHUSDT_4h.csv": "722983dd823137f7e0f489994e8e68dffa79b3d5c7c1b20efae2f6d4ed6b58b3",
    "ETHUSDT_1d.csv": "39b2a38d6676a80cb86a6ab5f8b42cd68999e8c62ddd758b8dbdef37e6f35504",
    "SOLUSDT_4h.csv": "c7977335f5e0321bfb553cb7237957a15529bcea87233cc3b3d8a9d88873ddbc",
    "SOLUSDT_1d.csv": "87bdb1864e51f38afc62fcc490971f35ca872b15c24b9d8c4bbcaa6ee0d91136",
    "ADAUSDT_4h.csv": "c6601d85579612f23c3704c7622d28809426319742814e717325dd22e3ae39b1",
    "ADAUSDT_1d.csv": "78fb29031fa4bb497aab08d61e750df5a73d9ff0756afcff9dbc650a32b6e84e",
    "LINKUSDT_4h.csv": "f1c58ea3c445654be48bc9f72e11f6c5f979af86ae2fff320eff49d283b5ebc4",
    "LINKUSDT_1d.csv": "10b9bdacfbf8e27eef20bbf3a032f388b2ff8984a247dba10485cb5136969c42",
    "PEPEUSDT_4h.csv": "7e35b354e10e8ae6d8b3298a675cb3cdb1b5d5de425e1120f50c8189c3e2ce7d",
    "PEPEUSDT_1d.csv": "36696cd48a16a16b6c04a8afaa1d730ab9517c8346d94395e54d125af07eada0",
}
INPUT = ("open_time_utc", "open", "high", "low", "close", "volume")
OUTPUT = ("open_time_utc", "condition", "support_low", "support_high", "resistance_low", "resistance_high",
          "support_reaction", "resistance_reaction", "volume_ratio", "support_distance", "resistance_distance")
WORDS = {"condition", "support_reaction", "resistance_reaction"}
SERIES = [(p, tf) for p in ASSETS for tf in ("4h", "1d")]


def prepare():
    (FOLDER / "input").mkdir(parents=True, exist_ok=True)
    (FOLDER / "output").mkdir(exist_ok=True)
    out = []
    for pair, tf in SERIES:
        with open(CSV / f"{pair}_{tf}.csv", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["open_time_utc"] <= END]
        path = FOLDER / "input" / f"{pair}_{tf}.csv"
        with open(path, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(INPUT)
            w.writerows([r["open_time_utc"], r["open"], r["high"], r["low"], r["close"], r["volume_base"]] for r in rows)
        out.append((path.name, len(rows), hashlib.sha256(path.read_bytes()).hexdigest()))
    return out


def wrong_inputs():
    """Input files that are missing or are not the frozen ones."""
    out = []
    for name, digest in HASHES.items():
        path = FOLDER / "input" / name
        if not path.is_file():
            out.append(f"{name}: missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            out.append(f"{name}: not the frozen file")
    return out


def clean_room():
    """One file for the other author: rule, specification and inputs, and nothing that he must not see."""
    history = REPO / "V2" / "99 History"
    rule = (history / "V2_D2_RULE_1_0.md").read_text()
    signal = rule[rule.index("### 1. Signal rule"):rule.index("### 2. Two purposes")]
    lengths = rule[rule.index("### 7. Two timeframes"):rule.index("Recommended default: the same candle counts")]
    text = "# Signal rule 1.0, exact extract: section 1 and the table of section 7\n\n" + signal + lengths
    package = FOLDER / "V2_2_clean_room.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("RULE.md", text)
        z.write(history / "V2_2_CLEAN_ROOM_BRIEF.md", "BRIEF.md")
        for name in HASHES:
            z.write(FOLDER / "input" / name, f"input/{name}")
    return package.relative_to(REPO)


def differences(mine, other):
    """Counter of cells that differ; numbers are equal within one part in a thousand million."""
    bad = Counter()
    if list(mine.open_time_utc) != list(other.open_time_utc):
        bad["rows"] = 1
        return bad
    for name in OUTPUT[1:]:
        a, b = mine[name], other[name]
        if name in WORDS:
            bad[name] = int((a.fillna("") != b.fillna("")).sum())
        else:
            a, b = pd.to_numeric(a), pd.to_numeric(b)
            bad[name] = int((~((a.isna() & b.isna()) | ((a - b).abs() <= 1e-9 * a.abs()))).sum())
    return bad


def ours(pair, tf):
    d = pd.read_csv(FOLDER / "input" / f"{pair}_{tf}.csv")
    d["t"] = pd.to_datetime(d.open_time_utc, utc=True)
    return structure.calculate(d, tf).assign(open_time_utc=d.open_time_utc)[list(OUTPUT)]


def compare():
    wrong = wrong_inputs()
    if wrong:
        print("INPUT NOT VALID:", "; ".join(wrong))
        print("RESULT: NOT COMPARED")
        return 1
    total, missing = Counter(), []
    for pair, tf in SERIES:
        path = FOLDER / "output" / f"{pair}_{tf}.csv"
        if not path.is_file():
            missing.append(path.name)
            continue
        mine, other = ours(pair, tf), pd.read_csv(path)
        absent = set(OUTPUT) - set(other.columns)
        if absent:
            missing.append(f"{path.name}: without {', '.join(sorted(absent))}")
            continue
        bad = differences(mine, other)
        total += bad
        print(f"{pair} {tf}: {len(mine)} candles, " + (", ".join(f"{k}: {n}" for k, n in bad.items() if n) or "equal"))
        for name in [k for k, n in bad.items() if n and k != "rows"][:3]:
            a, b = mine[name], other[name]
            differ = (a.fillna("") != b.fillna("")) if name in WORDS else ~((a.isna() & b.isna()) | ((pd.to_numeric(a) - b).abs() <= 1e-9 * pd.to_numeric(a).abs()))
            t = differ.idxmax()
            print(f"    first difference in {name}: {mine.open_time_utc[t]}, ours {a[t]}, theirs {b[t]}")
    for name in missing:
        print("NOT DELIVERED:", name)
    ok = not missing and not sum(total.values())
    print("RESULT:", "EQUAL" if ok else "DIFFERENT OR INCOMPLETE")
    return 0 if ok else 1


def explain():
    """The other author's column `condition` is the one after the close; ours is the one that judges the candle.
    His program follows both. Compare each with its equal: ours, and the frozen reference cut at that candle."""
    sys.path[:0] = [str(REPO / "V2/02 Data Platform/independent"), str(REPO / "V2/99 History")]
    import diagnostic_d2_signal_rules as R
    import implementation
    words = {"alza": "rising", "baja": "falling", "lateral": "ranging", "indeterminada": "indeterminate"}
    rows = judged = moved = seen = after = 0
    for pair, tf in SERIES:
        d = pd.read_csv(FOLDER / "input" / f"{pair}_{tf}.csv")
        trace = []
        implementation.run(list(d[list(INPUT)].itertuples(index=False, name=None)), trace)
        mine = ours(pair, tf).condition
        d["timestamp"] = pd.to_datetime(d.open_time_utc, utc=True)
        later = [t for t in range(structure.HISTORY, len(d)) if trace[t][0] != trace[t][1]]
        rows, moved = rows + len(d) - structure.HISTORY, moved + len(later)
        judged += sum(mine[t] != trace[t][0] for t in range(structure.HISTORY, len(d)))
        chosen = random.Random(7)
        for t in chosen.sample(later, 12) + chosen.sample(range(structure.HISTORY, len(d)), 12):
            state = words[R.structure(R.Series(d.iloc[:t + 1].reset_index(drop=True)), R.CORRECTED)[-1]["state"]]
            seen += 1
            if state != trace[t][1]:
                after += 1
                print(f"{pair} {tf} {d.open_time_utc[t]}: reference {state}, theirs {trace[t][1]}")
    print(f"{rows} candles. Condition that judges the candle: {judged} differ. It changes at the close, by a new pivot, in {moved}.")
    print(f"Condition after the close, against the reference: {after} of {seen} sampled candles differ")
    return bool(judged)


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        for name, rows, digest in prepare():
            print(f"| `{name}` | {rows:,} | `{digest}` |")
        package = clean_room()
        wrong = wrong_inputs()
        print("RESULT: " + ("NOT THE FROZEN INPUT: " + "; ".join(wrong) if wrong else f"OK, package {package}"))
        sys.exit(bool(wrong))
    elif sys.argv[1:] == ["compare"]:
        sys.exit(compare())
    elif sys.argv[1:] == ["explain"]:
        sys.exit(explain())
    else:
        sys.exit(__doc__)
