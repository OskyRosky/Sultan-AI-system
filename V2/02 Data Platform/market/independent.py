"""V2.2 criterion 5: input and comparison for an implementation written by somebody else.

  python3 "V2/02 Data Platform/market/independent.py" prepare    write the frozen input files
  python3 "V2/02 Data Platform/market/independent.py" compare    compare the files that the other author delivers

The specification is V2/99 History/V2_2_INDEPENDENT_IMPLEMENTATION.md. The other author must not open this
file nor any code named there.
"""
import csv
import hashlib
import sys
from collections import Counter

import pandas as pd

import structure
from load_market import CSV, REPO

ASSETS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "LINKUSDT", "PEPEUSDT")     # those of the visual review
END = "2026-12-27 12:00"
FOLDER = REPO / "data" / "curated" / "v2_independent"    # ignored by Git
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


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        for name, rows, digest in prepare():
            print(f"| `{name}` | {rows:,} | `{digest}` |")
    elif sys.argv[1:] == ["compare"]:
        sys.exit(compare())
    else:
        sys.exit(__doc__)
