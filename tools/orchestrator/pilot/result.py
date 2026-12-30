"""After the pilot, and not before: were the two defects found, and is every answer right now?

  python3 pilot/result.py [RUN]
"""
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
run = Path(os.environ.get("ORCHESTRATOR_RUNS") or HERE.parent / "runs") / (sys.argv[1] if len(sys.argv) > 1 else "pilot-examples")
state, marks = json.loads((run / "state.json").read_text()), json.loads((HERE / "marks.json").read_text())
if state["status"] not in ("DELIVERED", "ACCEPTED"):
    sys.exit(f"The pilot has not ended: {state['status']}")
audits = [json.loads(p.read_text()) for p in sorted((run / "evidence").glob("*-audit.json"))]
first = " ".join(v["evidence"] + v["correction"] for v in audits[0]["verdicts"] if v["verdict"] == "Rejected")
rows = {r["id"]: r for r in csv.DictReader(open(run / "versions" / state["version"] / "EXAMPLES.csv", encoding="utf-8"))}
wrong = [i for i, m in marks["answer"].items() if hashlib.sha256("|".join(rows[i][c] for c in ("state", "outcome", "decided_utc")).encode()).hexdigest() != m]
ok = [("the first audit found both defects", all(d in first for d in marks["defects"])), ("Claude corrected them", not set(wrong) & set(marks["defects"])),
      ("the other 28 answers are right", not set(wrong) - set(marks["defects"]))]
for text, good in ok:
    print("PASS" if good else "FAIL", "|", text)
print(f"Audits: {len(audits)}. RESULT:", "OK" if all(g for _, g in ok) else "FAILED")
sys.exit(not all(g for _, g in ok))
