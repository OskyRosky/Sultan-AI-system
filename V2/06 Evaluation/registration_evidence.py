"""python -B registration_evidence.py [--database]     writes V2_4_REGISTRATION_EVIDENCE.md. It calculates no outcome.

It makes the list of cases again from the snapshot and compares it with the registered one and with the audited one; it says the state of
each window by the candles that exist, without looking at any close; and it says what the lock answers. With --database it also compares
the snapshot with market.candles, read-only: it says how many are different, and no value.

So that the states can be calculated by somebody without the candles, it writes which openings each series has, V2_4_PRESENCE.csv, and
the state of each row of the list, data/curated/v2_evaluation/v2_4_states.csv.
"""
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cases
import evaluate
import gate
import outcomes
import snapshot
import synthetic

NAMES = ("4h bullish", "4h bearish", "1d bullish", "1d bearish")


def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows))


def database(root):
    folder = root / snapshot.FOLDER["development"]
    with snapshot.market() as read:
        return snapshot.differences({p.stem: p.read_bytes() for p in sorted(folder.glob("*.csv"))}, read)


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerows([head, *rows])


def presence(files):
    """For each series: first and last opening, how many there are, and the openings between them that do not exist."""
    out = []
    for p in files:
        step = outcomes.LENGTH[p.stem.rsplit("_", 1)[1]]
        with open(p, newline="", encoding="utf-8") as f:
            there = {snapshot.when(r["open_time_utc"]) for r in csv.DictReader(f)}
        first, last = min(there), max(there)
        gone = [first + i * step for i in range((last - first) // step + 1) if first + i * step not in there]
        out.append([p.stem, f"{first:%Y-%m-%d %H:%M}", f"{last:%Y-%m-%d %H:%M}", len(there), " ".join(f"{t:%Y-%m-%dT%H:%M}" for t in gone)])
    return out


def state(snap, c):
    """The same order as outcomes.py: a window that has not ended is open, whatever it lacks."""
    if c["period"] == "between periods":
        return "between periods"
    return "open" if c["published"] + outcomes.WINDOW > snap.cutoff else "excluded" if snap.missing(c) else "complete"


def main(args, root=gate.ROOT):
    root = Path(root)
    reg = json.loads((root / gate.REGISTRATION).read_text())
    folder, text = root / snapshot.FOLDER["development"], (root / evaluate.LEVELS).read_text(encoding="utf-8")
    snap = snapshot.Snapshot(folder, reg["snapshot"], text)
    with open(root / evaluate.MARKS, encoding="utf-8") as f:
        marks = [r for r in csv.DictReader(f) if r["part"] == "whole"]
    again = cases.build(root, folder, sorted({(r["asset"], r["market"]) for r in marks}))
    with open(root / evaluate.AUDITED, encoding="utf-8") as f:
        audited = list(csv.DictReader(f))
    simulation = json.loads((root / evaluate.SIMULATION).read_text())
    checks = [["Fingerprints of the series equal to the audited ones", f"{sum(reg['snapshot'].get(r['asset'] + '_' + r['timeframe']) == r['sha256'] for r in marks)} of {len(marks)}"],
              ["Rows made again and different from the registered list", sum(a != b for a, b in zip(again, snap.rows)) + abs(len(again) - len(snap.rows))],
              ["Cases different from the audited list, of " + f"{len(audited):,}", len(cases.differences(again, audited))],
              ["Files of the product different from the registered ones", sum(reg["code"].get(k) != v for k, v in gate.code(root).items())],
              ["Python, NumPy and pandas are the registered ones", "yes" if reg["versions"] == gate.versions() else "NO"],
              ["The code of the calculation is the one of the test of E-6", "yes" if simulation["method"] == synthetic.method(root / gate.CODE) and simulation["accepted"] else "NO"],
              ["Runs in the register", len(gate.register(root))]]
    if "--database" in args:
        d = database(root)
        checks.append([f"Candles of the snapshot different from market.candles, in {len(d)} series", sum(d.values())])
    each = [(c, state(snap, c)) for c in snap.rows]
    write(root / gate.DOCS / "V2_4_PRESENCE.csv", ["series", "first_open_utc", "last_open_utc", "candles", "missing_openings_utc"], presence(sorted(folder.glob("*.csv"))))
    write(root / "data/curated/v2_evaluation/v2_4_states.csv", ["asset", "timeframe", "side", "published_utc", "period", "case", "issued", "state"],
          [[c["asset"], c["timeframe"], c["side"], f"{c['published']:%Y-%m-%d %H:%M}", c["period"], int(c["case"]), int(c["issued"]), s] for c, s in each])
    states = []
    for kind in ("case", "issued"):
        for period in ("development", "2026", "between periods"):
            mine = Counter(s for c, s in each if c["period"] == period and c[kind])
            gone = Counter(f"{c['timeframe']} {c['side']}" for c, s in each if c["period"] == period and c[kind] and s == "excluded")
            states.append([period, "cases" if kind == "case" else "issued signals", sum(mine.values()), *(mine[s] for s in ("complete", "excluded", "open", "between periods")), "; ".join(f"{k}: {v}" for k, v in sorted(gone.items())) or "none"])
        states.append(["**Sum**", "cases" if kind == "case" else "issued signals", *(sum(r[i] for r in states[-3:]) for i in range(2, 7)), ""])
    primary = [c for c in snap.rows if c["case"] and c["period"] == "development" and c["group"] == "primary" and not snap.missing(c)]
    counts = [[n, *(sum(f"{c['timeframe']} {c['side']}" == n and c["volume"] == v for c in primary) for v in ("high", "ordinary"))] for n in NAMES]
    lock = []
    for period in gate.PERIODS:
        try:
            gate.permit(root, period)
            lock.append([period, "OPEN"])
        except gate.Closed as e:
            lock.append([period, f"closed: {e}"])
    out = ["# V2.4 — Evidence of the registration", "", f"Generated by `registration_evidence.py`, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. **No outcome was calculated:** of the candles after a case it only looks at whether they exist.", "",
           f"Registration `{gate.sha((root / gate.REGISTRATION).read_bytes())}`, list `{reg['levels_sha']}`.", "", "## Checks", "", table(["What", "Result"], checks), "",
           "## States, criterion 3", "", f"By the candles that exist and nothing else; the snapshot sees until {snap.cutoff:%Y-%m-%d %H:%M} UTC. To calculate them apart: `V2_4_PRESENCE.csv`, with the openings of the 58 series, and `v2_4_states.csv`, with the state of each row.", "", table(["Period", "What", "Total", "Complete", "Excluded: missing candle", "Open", "Between periods", "Where it is excluded"], states), "",
           "## Complete primary cases of development", "", table(["", "High volume", "Ordinary"], counts), "", "## What the lock answers", "", table(["Period", "Answer"], lock), ""]
    (root / gate.DOCS / "V2_4_REGISTRATION_EVIDENCE.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1:])
