"""Form only: columns, rows, and that the data given has not been touched. It never says whether an answer is right."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

marks = json.loads((Path(__file__).resolve().parent / "marks.json").read_text())
wrong = []
with open(Path(sys.argv[1]) / "EXAMPLES.csv", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
if reader.fieldnames != marks["columns"]:
    sys.exit("The columns are not those of the starting material")
if [r["id"] for r in rows] != list(marks["given"]):
    sys.exit("The rows are not the 30 of the starting material, in their order")
given = [c for c in marks["columns"] if c not in ("state", "outcome", "decided_utc", "why")]
for r in rows:
    if None in r or None in r.values():
        wrong.append(f"{r['id']}: number of cells")
        continue
    if hashlib.sha256("|".join(r[c] for c in given).encode()).hexdigest() != marks["given"][r["id"]]:
        wrong.append(f"{r['id']}: a column of data was changed")
    if r["state"] not in ("open", "excluded", "complete") or (r["outcome"] not in ("hit", "miss", "unresolved") if r["state"] == "complete" else r["outcome"] or r["decided_utc"]):
        wrong.append(f"{r['id']}: a value that does not exist")
    if r["state"] == "complete" and not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", r["decided_utc"]):
        wrong.append(f"{r['id']}: decided_utc is not a moment")
print("\n".join(wrong) or "Form: 30 rows, same columns and same data given. Whether the answers are right is not looked at here.")
sys.exit(bool(wrong))
