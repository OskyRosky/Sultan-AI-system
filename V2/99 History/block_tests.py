"""Every test of Blocks 3 and 4, on a disposable PostgreSQL that this file makes and removes.

  python -B block_tests.py            runs them and writes V2_3_TEST_RUN.txt and V2_4_TEST_RUN.txt
  python -B block_tests.py --block 4  only those of one block, and only its file

It needs the Python of the project and the programs of PostgreSQL 16 or later. It never connects to the owner's database: the server
lives in a temporary folder, listens only on a socket of that folder, and is stopped at the end. The tests drop their own schemas, and
each group has its own database. Invented prices only.
"""
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MARKET, EVALUATION = ROOT / "V2/02 Data Platform/market", ROOT / "V2/06 Evaluation"
PROPOSED = ROOT / "tools/orchestrator/jobs/v2_3_evaluator/source/V2/02 Data Platform/market"
JOB = HERE / "V2_4_INTEGRATION"                                            # not in the engine either: the follow-up as the last step of the daily job
SHARED = HERE / "SHARED_48H"
FIX = HERE / "V2_3_PROPOSAL_S7"                                            # not in the engine: it is tried on a copy of it, and the test has to fail on another copy without it
# block, what, folder, modules, database
GROUPS = [("3", "The record of signals, corrections and views", MARKET, ["test_signals"], "a"),
          ("3", "The daily job", MARKET, ["test_update"], "b"),
          ("3", "Regression of the engine", MARKET, ["test_structure", "test_indicators", "test_market", "test_condition_after", "test_independent", "test_punctuality"], "c"),
          ("3", "Evaluator of the 48 hours, the one in the engine", MARKET, ["test_validation"], None),
          ("3", "Evaluator of the 48 hours, proposed for the owner's hours", PROPOSED, ["test_validation"], None),
          ("3", "Proposal S7: the engine with its patch, every test of the record", "patched", ["test_signals", "test_proposal"], "e"),
          ("3", "Proposal S7: the daily job with its patch", "patched again", ["test_update"], "g"),
          ("3", "Proposal S7: its two tests on the engine without the patch, that HAVE TO FAIL", "unpatched", ["test_proposal.Proposal.test_a_first_signal_after_a_correction_without_its_second_read", "test_proposal.Proposal.test_what_was_seen_between_two_corrections"], "f"),
          *(("4", f"Engine, lock and report, without database, part {i + 1} of 4", EVALUATION, [f"test_evaluation.{c}" for c in names], None) for i, names in enumerate((["Outcomes", "Statistics", "Groups", "Corrections", "Registration"], ["Lock"], ["Register"], ["Opening"]))),      # the classes, at the same time
          ("4", "Results, publication and follow-up, on the engine with its patch", EVALUATION, ["test_database"], "d"),
          ("4", "The second snapshot and the opening of 2026, in an invented repository", EVALUATION, ["test_second_snapshot"], None),
          ("4", "The daily job with the follow-up as its last step", "patched with the follow-up", ["test_integration"], "h"),
          ("4", "The shared window of 48 hours: the evaluator of the follow-up", SHARED, ["test_window_4"], "i"),
          ("4", "The engine as it would be installed, all of it together, with the run of 9:05", "installed with the follow-up", ["test_signals", "test_integration", "test_market", "test_punctuality"], "j"),
          ("4", "The same, its evaluator of the 48 hours", "installed, the evaluator", ["test_validation"], None),
          ("4", "The installation, and the way back, on a copy", SHARED, ["test_install"], "k")]


def complete():
    """Every class with tests of test_evaluation.py is in one part, and in only one."""
    text = (EVALUATION / "test_evaluation.py").read_text(encoding="utf-8")
    there = [c.split("(")[0] for c in text.split("\nclass ")[1:] if "\n    def test_" in c]
    here = [m.split(".")[1] for g in GROUPS for m in g[3] if m.startswith("test_evaluation.")]
    if sorted(there) != sorted(here):
        sys.exit("some class of test_evaluation.py is in no part, or in two")


def programs():
    for folder in ("/opt/homebrew/opt/postgresql@16/bin", "/opt/homebrew/opt/postgresql@17/bin", os.path.dirname(shutil.which("initdb") or "")):
        if folder and Path(folder, "initdb").exists() and Path(folder, "pg_ctl").exists() and Path(folder, "pg_dump").exists():
            return Path(folder)
    sys.exit("PostgreSQL is not here: nothing was run")


def clean(text):
    """No folder of the computer in the evidence."""
    return re.sub(r"/(?:private/)?(?:var/folders|tmp)/[^\s'\"]+", "<temporary>", text.replace(str(ROOT), "<repository>").replace(str(Path.home()), "<home>"))


def one(group, base):
    _, _, where, modules, database = group
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PG", "POSTGRES", "SULTAN"))} | {"SULTAN_MARKET": str(Path(base) / "sql"), "PATH": f"{programs()}:{os.environ['PATH']}"}
    if where == SHARED:
        env["PYTHONPATH"] = str(EVALUATION)
    if database:
        env["SULTAN_TEST_DSN"] = f"host={base} port=54999 user=tester dbname=sultan_test_{database}"
    if isinstance(where, str):
        folder = Path(base) / where / "V2/02 Data Platform/market"
        shutil.copytree(MARKET, folder, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        for beside in ("candles", "independent", "stage_a"):
            shutil.copytree(MARKET.parent / beside, folder.parent / beside, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        shutil.copytree(HERE, folder.parents[1] / "99 History", ignore=shutil.ignore_patterns("__pycache__", ".*"))
        shutil.copy(FIX / "test_proposal.py", folder)
        shutil.copy(PROPOSED / "validation.py", folder / "proposed_validation.py")
        shutil.copy(PROPOSED / "signals_evidence.py", folder / "proposed_evidence.py")      # its queries, on a real database
        if where.startswith("installed"):
            sys.path.insert(0, str(SHARED))
            import install
            install.put(Path(base) / where, install.staged(ROOT))
        if where.startswith("patched"):
            subprocess.run(["patch", "-p1", "-s", "-b", "-z", ".v2", "-i", str(FIX / "signals.patch")], cwd=folder, check=True, capture_output=True)
        if where.endswith("with the follow-up"):
            if where.startswith("patched"):
                subprocess.run(["patch", "-p1", "-s", "-b", "-z", ".v3", "-i", str(JOB / "followup.patch")], cwd=folder, check=True, capture_output=True)
            shutil.copy(JOB / "test_integration.py", folder)
            shutil.copytree(EVALUATION, folder.parents[1] / "06 Evaluation", ignore=shutil.ignore_patterns("__pycache__", ".*"))
        where = folder
    start = time.time()
    r = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", *modules], cwd=where, env=env, capture_output=True, text=True)
    return r.returncode, r.stderr, time.time() - start


def main():
    only = sys.argv[2] if sys.argv[1:2] == ["--block"] and sys.argv[2:] in (["3"], ["4"]) else "34"
    if sys.argv[1:] and only == "34":
        sys.exit(__doc__)
    chosen = [g for g in GROUPS if g[0] in only]
    complete()
    bin_, env = programs(), {**os.environ, "LC_ALL": "en_US.UTF-8"}
    base = Path(tempfile.mkdtemp(prefix="sq", dir="/tmp"))                 # short: the name of a socket has a limit
    run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, env=env).stdout  # noqa: E731
    try:
        run(bin_ / "initdb", "-D", base / "pg", "-U", "tester", "-A", "trust", "-E", "UTF8", "--locale=C")
        run(bin_ / "pg_ctl", "-D", base / "pg", "-o", f"-k {base} -c listen_addresses='' -p 54999", "-l", base / "log", "-w", "start")
        sql = lambda *a: run(bin_ / "psql", "-h", base, "-p", 54999, "-U", "tester", "-d", "postgres", "-c", *a)  # noqa: E731
        sql("CREATE ROLE sultan_user")                                    # test_market looks at a role without permission
        for d in "abcdefghijk":
            sql(f"CREATE DATABASE sultan_test_{d}")
        server = run(bin_ / "postgres", "--version").strip()
        shutil.copytree(MARKET, base / "sql", ignore=shutil.ignore_patterns("__pycache__", ".*"))      # the follow-up of Block 4 needs the second reads that the patch keeps
        subprocess.run(["patch", "-p1", "-s", "-i", str(FIX / "signals.patch")], cwd=base / "sql", check=True, capture_output=True)
        with ThreadPoolExecutor(len(chosen)) as pool:
            done = list(pool.map(lambda g: one(g, base), chosen))
    finally:
        subprocess.run([str(bin_ / "pg_ctl"), "-D", str(base / "pg"), "-m", "immediate", "stop"], capture_output=True, env=env)
        shutil.rmtree(base, ignore_errors=True)
    import numpy
    import pandas
    failed = False
    for block in only:
        mine, out = [(g, d) for g, d in zip(chosen, done) if g[0] == block], []
        for (_, what, where, modules, _), (code, text, seconds) in mine:
            count, skipped = re.search(r"^Ran (\d+) test", text, re.M), re.search(r"skipped=(\d+)", text)
            good = code == 0 and count and not skipped
            if where == "unpatched":                                        # two tests, and each fails for its reason and not for another
                good = code != 0 and count and count.group(1) == "2" and "FAILED (failures=2)" in text and "[False, False] != [False, True]" in text and "[True, False, False, False, True] != [True, True, True, True, True]" in text
            failed |= not good
            line = f"{'OK' if good else 'FAILED'}  {count.group(1) if count else 0} tests, {skipped.group(1) if skipped else 0} skipped, exit code {code}, {seconds:.0f} s  {what}: {' '.join(modules)}"
            print(line)
            out.append((line, clean(text)))
        files = sorted({p for (_, _, where, _, _), _ in mine for p in (FIX if isinstance(where, str) else where).iterdir() if p.suffix in (".py", ".sql", ".patch", ".csv")} | {MARKET / n for n in ("schema.sql", "signals.sql")} | ({HERE / "V2_4_EXAMPLES.csv", FIX / "signals.patch", JOB / "followup.patch", JOB / "test_integration.py"} if block == "4" else set()))
        head = [f"V2.{block}. Raw output of block_tests.py, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. Made by the program; only the folders of the computer were taken out.",
                f"{server}, disposable. Python {platform.python_version()}, NumPy {numpy.__version__}, pandas {pandas.__version__}.", ""] + [x for x, _ in out]
        prints = ["", "Fingerprints of the files tested:"] + [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}" for p in files]
        body = [f"\n{'=' * 20} {x}\n{t}" for x, t in out]
        (HERE / f"V2_{block}_TEST_RUN.txt").write_text("\n".join(head + prints + body).rstrip() + "\n", encoding="utf-8")
    print("RESULT:", "FAILED" if failed else "OK")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
