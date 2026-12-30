"""Makes the material of the pilot from the 30 examples of V2.4: it puts two defects in and keeps only fingerprints of the right answers.

  python3 tools/make_pilot.py V2_4_EXAMPLES.csv
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1] / "pilot"
ANSWER = ("state", "outcome", "decided_utc")
DEFECTS = {"A05": dict(outcome="miss", decided_utc="2024-03-04 20:00", why="It touches the invalidation, and later the target"),      # exactly on the level
           "A08": dict(decided_utc="2024-03-09 08:00", why="Candle 30 reaches the target")}                                          # one candle early
mark = lambda row, columns: hashlib.sha256("|".join(row[c] for c in columns).encode()).hexdigest()  # noqa: E731

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
rows = [{**r, "why": r["why"].removeprefix("Round 14: ")} for r in rows]
columns = list(rows[0])
given = [c for c in columns if c not in ANSWER + ("why",)]
(PILOT / "marks.json").write_text(json.dumps(dict(columns=columns, given={r["id"]: mark(r, given) for r in rows}, answer={r["id"]: mark(r, ANSWER) for r in rows}, defects=sorted(DEFECTS)), indent=1) + "\n")
with open(PILOT / "source" / "EXAMPLES.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, columns, lineterminator="\n")
    w.writeheader()
    w.writerows({**r, **DEFECTS.get(r["id"], {})} for r in rows)
print(len(rows), "rows,", len(DEFECTS), "defects")
