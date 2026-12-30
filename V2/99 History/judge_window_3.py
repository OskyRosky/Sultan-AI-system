"""poetry run python -B "V2/99 History/judge_window_3.py"      from 2027-01-01 10:42 Costa Rica on, on the owner's Mac, with the Python of the daily job.

Judges window 3 of the 48 hours of V2.3 with the approved evaluator, that is not in the engine. Only two files are the approved ones,
validation.py and signals_evidence.py; all the others are those of production, so data, log, launchd and History are the real ones.
It replaces no file of production, and only reads the database. It writes V2_3_OPERATION_WINDOW_3.md and its counts.

  --where    says which files it would use, and stops: no database
"""
import hashlib
import importlib.util
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARKET = ROOT / "V2/02 Data Platform/market"
APPROVED = ROOT / "tools/orchestrator/jobs/v2_3_evaluator/source/V2/02 Data Platform/market"
FILES = {"validation": "18475df24cff10490b0b55112e4dbfb90abe38a98a20b95f7ff59ae8e3dfa55a", "signals_evidence": "cb545d86324bd9ac93694677bf3eb386b2a115680103972f90d75649fd3a8b63"}      # what ChatGPT approved, 2026-12-30
OPENS = datetime(2026, 12, 30, 16, 10, tzinfo=timezone.utc), datetime(2026, 12, 30, 16, 20, tzinfo=timezone.utc)      # the run of 10:10, fixed before the end of the window
READY = datetime(2027, 1, 1, 16, 42, tzinfo=timezone.utc)


def load():
    sys.path.insert(0, str(MARKET))
    for name, mark in FILES.items():
        path = APPROVED / f"{name}.py"
        if hashlib.sha256(path.read_bytes()).hexdigest() != mark:
            sys.exit(f"{name}.py is not the approved one")
        spec = importlib.util.spec_from_file_location(name, path)
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules["signals_evidence"]


def main():
    evidence = load()
    if "--where" in sys.argv:
        for name in ("validation", "signals_evidence", "signals", "load_market", "check_structure", "check_signals", "install_job", "punctuality"):
            print(f"{name:17} {Path(sys.modules[name].__file__).resolve().relative_to(ROOT)}")
        for name, path in (("page", evidence.HERE), ("log", evidence.LOG), ("candles", evidence.CSV)):
            print(f"{name:17} {path.relative_to(ROOT)}")
        return
    if datetime.now(timezone.utc) < READY:
        sys.exit("Window 3 is judged from 2027-01-01 10:42 Costa Rica on")
    db = evidence.market.connect()
    db.set_session(readonly=True)
    found = evidence.ask(db, "SELECT run_id FROM market.runs WHERE job = 'signals' AND started_at >= %s AND started_at < %s", *OPENS)
    db.close()
    if len(found) != 1:
        sys.exit(f"There are {len(found)} runs of signals of 10:10 of 2026-12-30, and there has to be one")
    sys.argv = [sys.argv[0], "--from", str(found[0][0]), "--window", "3"]
    evidence.main()


if __name__ == "__main__":
    main()
