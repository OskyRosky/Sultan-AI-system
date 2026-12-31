"""python -m unittest test_install        the whole installation, on a copy of the engine: a disposable PostgreSQL, an invented Binance and an invented launchctl. block_tests.py makes them.

It runs install.py as it is, in another process. Only the date, the hour and the first allowed day are changed."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import psycopg2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DSN = os.environ.get("SULTAN_TEST_DSN", "")
WHERE = psycopg2.extensions.parse_dsn(DSN) if DSN else {}
# one start of the daily job, by launchd: Binance is the one of test_update.py, and the rest is the engine of the copy
JOB = """import sys, time
from pathlib import Path
import confirm, load_market as m, update_market as u
sys.path.insert(0, str(Path(m.source.__file__).parent))
import test_candles as t
m.source.ASSETS[:] = [("AAAUSDT", "spot"), ("BBBUSDT", "perpetual")]
t.START, t.HOLE, u.PAUSE, confirm.WAIT, u.notify = (int(time.time() * 1000) // t.D - 40) * t.D, 0, 0, 0, print
fake = t.Fake()
def fetch(url, path, key=None):
    t.NOW = int(time.time() * 1000)
    return fake(url, path)
m.source.net.fetch = fetch
sys.exit(u.main())
"""
LAUNCHCTL = """#!{python} -B
import os, plistlib, subprocess, sys
from pathlib import Path
said, plist = Path(os.environ["HOME"], "launchctl.txt"), Path(os.environ["HOME"], "Library/LaunchAgents/com.sultan.market.update.plist")
with open(said, "a") as f:
    f.write(sys.argv[1] + "\\n")
here, refuses = said.with_name("loaded"), said.with_name("refuses")
stays = said.with_name("stays")
if sys.argv[1] == "bootout" and stays.exists():
    sys.exit("Boot-out failed: 5: invented")
if sys.argv[1] == "print" and stays.exists() and stays.read_text():
    sys.exit(int(stays.read_text()))
if sys.argv[1] == "bootout":
    here.unlink(missing_ok=True)
if sys.argv[1] == "print" and not here.exists():
    sys.exit(113)
if sys.argv[1] == "bootstrap":
    p = plistlib.loads(plist.read_bytes())
    if refuses.exists() and refuses.read_text() in ("all", str(p["StartCalendarInterval"][0]["Hour"])):
        sys.exit("Bootstrap failed: 5: invented")
    here.write_text("")
    with open(p["StandardOutPath"], "a") as log:
        subprocess.Popen([p["ProgramArguments"][2], "-B", "-u", "-c", {job!r}], cwd=os.path.dirname(p["ProgramArguments"][3]), env={{**os.environ, "PYTHONPATH": os.path.dirname(p["ProgramArguments"][3])}}, stdout=log, stderr=log)
if sys.argv[1] == "print":
    for x in plistlib.loads(plist.read_bytes())["StartCalendarInterval"]:
        print('descriptor = {{ "Hour" => %d "Minute" => %d }}' % (x["Hour"], x["Minute"]))
"""
RUN = """import sys
sys.path.insert(0, sys.argv[1])
import install
from datetime import datetime, timedelta
real = datetime.now(install.COSTA_RICA)
noon = real.replace(hour=12, minute=0, second=0, microsecond=0)
if noon > real: noon -= timedelta(days=1)
install.now, install.FROM = (lambda: noon), noon
{change}
sys.exit(install.main(sys.argv[2:]))
"""
WORDS = "I authorize this invented installation."


@unittest.skipUnless("test" in WHERE.get("dbname", ""), "needs a disposable PostgreSQL")
class Install(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(dir=WHERE["host"] if WHERE["host"].startswith("/") else None))
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.root, self.home = self.folder / "repo", self.folder / "home"
        leave = shutil.ignore_patterns("__pycache__", ".*", "V2_4_RESULTS")
        for n in ("V2/02 Data Platform", "V2/06 Evaluation", "V2/99 History", "tools/orchestrator/jobs/v2_3_evaluator"):
            shutil.copytree(ROOT / n, self.root / n, ignore=leave)
        (self.home / "bin").mkdir(parents=True)
        command = self.home / "bin/launchctl"
        command.write_text(LAUNCHCTL.format(python=sys.executable, job=JOB))
        command.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("SULTAN", "POSTGRES", "PG", "PYTHON"))} | dict(HOME=str(self.home), PATH=f"{self.home / 'bin'}:{os.environ['PATH']}", POSTGRES_HOST=WHERE["host"], POSTGRES_PORT=WHERE["port"], POSTGRES_USER=WHERE["user"], POSTGRES_DB=WHERE["dbname"], POSTGRES_PASSWORD="")
        self.sql("DROP SCHEMA IF EXISTS evaluation CASCADE; DROP SCHEMA IF EXISTS market CASCADE")
        for name, text in (("V2_3_OPERATION_WINDOW_3.md", "- Verdict: PASSED, final\n"), ("V2_1_PUNCTUALITY.md", "invented\n")):
            (self.root / "V2/99 History" / name).write_text(text)
        self.market = self.root / "V2/02 Data Platform/market"
        first = subprocess.run([sys.executable, "-B", str(self.market / "install_job.py")], env=self.env, capture_output=True, text=True)      # the job of now, with its first run
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.sql("""INSERT INTO market.signals (pair, market, timeframe, side, open_time, rule, published_at, origin, state, decided_at, condition, zone_low, zone_high, zone_pivots, zone_touches, close, volume, volume_mean, volume_ratio, distance, invalidation,
                    target, both_sides, volume_note, warnings, explanation, daily_context, run_id) SELECT 'AAAUSDT', 'spot', '1d', 'bullish', '2026-01-01+00', '1.0', '2026-01-02+00', 'live', 'issued', '2026-01-02 01:00+00', 'ranging', 1, 1, 2, 2, 100, 1, 1, 2, 1, 98, 102, FALSE, 'enough volume', '', 'x', NULL, max(run_id) FROM market.runs""")
        subprocess.run([sys.executable, "-B", str(self.market / "install_job.py")], env=self.env, check=True, capture_output=True)      # it withdraws that invented signal, that its candles do not give: one event of before
        self.assertEqual(self.sql("SELECT count(*) FROM market.signal_events"), [(1,)])
        self.before = self.all()

    def sql(self, text):
        db = psycopg2.connect(DSN)
        try:
            with db, db.cursor() as q:
                q.execute(text)
                return q.fetchall() if q.description else None
        finally:
            db.close()

    def all(self):
        """Files of the engine, every row of the two schemas, and the schedule."""
        files = {p.name: p.read_bytes() for p in self.market.iterdir() if p.is_file()}
        tables = {f"{s}.{t}": self.sql(f"SELECT x::text FROM {s}.{t} x ORDER BY 1") for s, t in self.sql("SELECT schemaname, tablename FROM pg_tables WHERE schemaname IN ('market', 'evaluation') ORDER BY 1, 2")}
        made = self.sql("SELECT n.nspname, p.proname, pg_get_functiondef(p.oid) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname IN ('market', 'evaluation') UNION ALL SELECT schemaname, viewname, definition FROM pg_views WHERE schemaname IN ('market', 'evaluation') "
                        "UNION ALL SELECT n.nspname, g.tgname, pg_get_triggerdef(g.oid) FROM pg_trigger g JOIN pg_class c ON c.oid = g.tgrelid JOIN pg_namespace n ON n.oid = c.relnamespace WHERE NOT g.tgisinternal AND n.nspname IN ('market', 'evaluation') ORDER BY 1, 2, 3")
        made = [(n, x, "".join(d.split()).replace("(", "").replace(")", "")) for n, x, d in made]      # a view that was saved and put back is told with other brackets
        return files, tables, made, (self.home / "Library/LaunchAgents/com.sultan.market.update.plist").read_bytes()

    def starts(self):
        """How many times launchd was asked for the job, and whether it has it."""
        return (self.home / "launchctl.txt").read_text().split().count("bootstrap"), (self.home / "loaded").exists()

    def plist(self):
        return (self.home / "Library/LaunchAgents/com.sultan.market.update.plist").exists()

    def run_it(self, *args, change=""):
        r = subprocess.run([sys.executable, "-B", "-c", RUN.format(change=change), str(self.root / "V2/99 History/SHARED_48H"), *args], env=self.env, capture_output=True, text=True)
        self.assertEqual(r.stderr, "")
        return r.returncode, r.stdout

    def same_but_runs(self):
        """As before. The job was started again, so there are more runs; and they found nothing new."""
        now = self.all()
        self.assertEqual((now[0], now[3]), (self.before[0], self.before[3]))
        self.assertEqual(set(now[1]), set(self.before[1]))
        for t in ("market.signals", "market.signal_events", "market.candle_changes", "market.signal_versions", "market.signal_start"):
            self.assertEqual(now[1][t], self.before[1][t], t)
        self.assertEqual(now[2], self.before[2])
        self.assertEqual(self.sql("SELECT count(*) FROM pg_namespace WHERE nspname LIKE '%aside'"), [(0,)])

    def test_there_and_back(self):
        code, said = self.run_it("check")
        self.assertEqual((code, "READY" in said), (0, True), said)
        self.assertEqual(self.all(), self.before)                           # looking changes nothing
        code, said = self.run_it("apply", WORDS)
        self.assertEqual((code, "INSTALLED AND VERIFIED" in said), (0, True), said)
        self.assertEqual(self.sql("SELECT max(version) FROM market.signal_versions"), [(3,)])
        self.assertIn("9:05", said)
        self.assertEqual(self.run_it("verify")[0], 0)
        self.assertEqual((self.run_it("check")[0], self.run_it("apply", WORDS)[0]), (1, 1))      # twice, no
        folder = next((self.root / "_local/installation").iterdir())
        self.assertEqual((oct(folder.stat().st_mode)[-3:], oct((folder / "database.dump").stat().st_mode)[-3:], json.loads((folder / "manifest.json").read_text())["words"]), ("700", "600", WORDS))
        code, said = self.run_it("rollback", "I want to go back, invented.")
        self.assertEqual((code, "table by table" in said), (0, True), said)
        self.same_but_runs()
        self.assertEqual(self.run_it("check")[0], 0)                        # and it could be installed again
        self.assertEqual(len(list(folder.glob("before_going_back_*.dump"))), 1)

    def test_a_failure_in_the_middle_goes_back_by_itself(self):
        for change, why in (('install.CREATE = install.CREATE + "; raise SystemExit(\'invented\')"', "invented"), ('install.CREATE = "import sys; sys.exit(1)"', "no reason"), ("install.FILES['signals.sql'] = (install.FILES['signals.sql'][0], '0')\ninstall.needs = lambda root: []", "not the tested ones"),
                            ('install.CREATE += "; q = db.cursor(); q.execute(\'ALTER TABLE market.signals DISABLE TRIGGER USER; UPDATE market.signals SET explanation = 1\'); db.commit()"', "a signal of before changed")):
            with self.subTest(why):
                code, said = self.run_it("apply", WORDS, change=change)
                self.assertEqual((code, "NOT INSTALLED" in said, why in said, "all is as it was" in said), (1, True, True, True), said)
                self.same_but_runs()
                shutil.rmtree(self.root / "_local")                          # the hour of these tests does not move

    NO_RESTORE = 'real_tool = install.tool\ninstall.tool = lambda db, name, *a: real_tool(db, name, *a) if "--single-transaction" not in a else real_tool(db, name, *a[:-1], "/none")'
    NO_FILES = 'real_put, puts = install.put, []\ndef put(root, files):\n    puts.append(1)\n    if len(puts) == N:\n        real_put(root, dict(list(files.items())[:3]))\n        raise OSError("disk full, invented")\n    real_put(root, files)\ninstall.put = put'

    def rows(self, tables):
        return {t: r for t, r in tables.items() if t in ("market.signals", "market.signal_events", "market.candle_loads", "market.signal_versions", "evaluation.followup")}

    def test_a_return_that_fails_leaves_files_database_and_schedule_together(self):
        """ChatGPT's: the database cannot be put back, and the files of before were already there. And the same the other way round."""
        self.assertEqual(self.run_it("apply", WORDS)[0], 0)
        new, folder = self.all(), next((self.root / "_local/installation").iterdir())
        for change, why in ((self.NO_RESTORE, "pg_restore failed"), (self.NO_FILES.replace("N:", "1:"), "OSError"), ('real = install.picture\ninstall.picture = lambda db: real(db) | {"candles": ["0", "0"]}', "not what was saved")):
            with self.subTest(why):
                code, said = self.run_it("rollback", WORDS, change=change)
                self.assertEqual((code, why in said, "are together as they were before trying" in said), (1, True, True), said)
                now = self.all()
                self.assertEqual((now[0], now[3], set(now[1])), (new[0], new[3], set(new[1])))
                self.assertEqual(self.rows(now[1])["market.signals"], self.rows(new[1])["market.signals"])
                self.assertGreaterEqual(len(now[1]["market.candle_loads"]), len(new[1]["market.candle_loads"]))
                self.assertEqual(self.run_it("verify")[0], 0)                # the job went on, whole
        good = (folder / "database.dump").read_bytes()
        (folder / "database.dump").write_bytes(b"x")
        self.assertIn("not the one that was made", self.run_it("rollback", WORDS)[1])
        self.assertEqual(self.all()[0], new[0])
        (folder / "database.dump").write_bytes(good)
        code, said = self.run_it("rollback", WORDS)                          # and once the cause is gone, it goes back
        self.assertEqual(code, 0, said)
        self.same_but_runs()

    def test_what_is_not_together_is_never_started(self):
        """Neither the way back nor the return to what there was can be made: the job stays stopped, also for the next session. Later, it goes back."""
        self.assertEqual(self.run_it("apply", WORDS)[0], 0)
        runs = self.sql("SELECT count(*) FROM market.runs")
        stuck = 'def settle(db):\n    if puts: raise RuntimeError("the database went away, invented")\ninstall.settle = settle'
        code, said = self.run_it("rollback", WORDS, change=f"{self.NO_FILES.replace('N:', '1:')}\n{stuck}")
        self.assertEqual((code, "THE JOB IS LEFT STOPPED" in said), (1, True), said)
        self.assertEqual((self.starts()[1], self.plist()), (False, False))
        code, said = self.run_it("rollback", WORDS, change="install.version = lambda root: None")
        self.assertEqual((code, "THE JOB IS LEFT STOPPED" in said, self.starts()[1], self.plist()), (1, True, False, False), said)
        self.assertLessEqual(self.sql("SELECT count(*) FROM market.runs")[0][0], runs[0][0])      # nothing ran in the meantime
        code, said = self.run_it("rollback", WORDS)
        self.assertEqual(code, 0, said)
        self.same_but_runs()

    def test_an_installation_that_fails_and_cannot_go_back_does_not_start_the_job(self):
        broken = 'install.CREATE = install.CREATE.replace("; store.create(db)", "; raise SystemExit(1)")'
        code, said = self.run_it("apply", WORDS, change=f"{broken}\n{self.NO_RESTORE}")
        self.assertEqual((code, "IT COULD NOT GO BACK" in said, "THE JOB IS LEFT STOPPED" in said), (1, True, True), said)
        self.assertEqual((self.starts()[1], self.plist()), (False, False))
        code, said = self.run_it("rollback", WORDS)
        self.assertEqual(code, 0, said)
        self.same_but_runs()

    def test_launchd_does_not_take_the_new_job(self):
        (self.home / "refuses").write_text("9")                              # the schedule of 9:05
        code, said = self.run_it("apply", WORDS)
        self.assertEqual((code, "launchd did not take the job" in said, "all is as it was" in said), (1, True, True), said)
        self.same_but_runs()
        self.assertTrue(self.starts()[1])
        shutil.rmtree(self.root / "_local")
        (self.home / "refuses").write_text("all")                            # nor the one of before
        code, said = self.run_it("apply", WORDS)
        self.assertEqual((code, "files and database are right together" in said, "all is as it was" in said), (1, True, False), said)
        self.assertFalse(self.starts()[1])
        self.same_but_runs()

    def test_a_job_that_cannot_be_unloaded_stops_everything(self):
        """ChatGPT's: bootout fails and launchd keeps the job. Also when launchd does not say whether it has it. Installing and going back."""
        quick = "install.TRIES = 2"
        for step in ("apply", "rollback"):
            now, kept = self.all(), sorted(p for p in (self.root / "_local").rglob("*"))
            for answer, why in (("", "still has the job"), ("1", "does not say whether it has the job")):
                with self.subTest(step, why=why):
                    (self.home / "stays").write_text(answer)
                    before = self.starts()
                    code, said = self.run_it(step, WORDS, change=quick)
                    self.assertEqual((code, why in said, "were not touched" in said), (1, True, True), said)
                    self.assertEqual(self.all(), now)                        # files, every row, functions and plist
                    self.assertEqual((self.starts(), before[1], sorted(p for p in (self.root / "_local").rglob("*"))), (before, True, kept))
                    (self.home / "stays").unlink()
            self.assertEqual(self.run_it(step, WORDS)[0], 0)                 # and once it can be unloaded, it goes on
        self.same_but_runs()

    def test_a_check_before_its_day_touches_nothing(self):
        """Without the key of V1, without the database and with the lock as it was."""
        lock = self.root / "data/raw/v2_candles/update.lock"
        found = list(self.root.rglob("update.lock"))
        self.assertEqual(len(found), 1, lock)
        lock = found[0]
        os.utime(lock, (1, 1))
        lock.write_text("as it was")
        os.utime(lock, (1, 1))
        spy = 'import dotenv, psycopg2\ndef no(*a, **k): raise SystemExit("THE KEY OR THE DATABASE WAS ASKED FOR")\ndotenv.load_dotenv = psycopg2.connect = no\n'
        for change in ("install.FROM += timedelta(days=9)", "(install.ROOT / 'V2/99 History/V2_1_PUNCTUALITY.md').unlink()"):
            code, said = self.run_it("check", change=spy + change)
            self.assertEqual((code, "NOT READY" in said, "not looked at" in said), (1, True, True), said)
            self.assertEqual((lock.read_text(), lock.stat().st_mtime), ("as it was", 1))
        (self.root / "V2/99 History/V2_1_PUNCTUALITY.md").write_text("invented\n")
        self.assertEqual(self.run_it("check")[0], 0)                         # nor on its day does it write in the lock
        self.assertEqual((lock.read_text(), lock.stat().st_mtime), ("as it was", 1))

    def test_what_is_needed_before(self):
        cases = (("install.FROM += timedelta(days=9)", "not yet"), ("install.now = lambda: noon.replace(hour=21)", "outside Oscar's hours"), ("install.now = lambda: noon.replace(hour=13, minute=55)", "wait until it ends"),
                 ("install.client = lambda db: (_ for _ in ()).throw(install.Stop('pg_dump is not here'))", "pg_dump is not here"),
                 ("sys.path.insert(0, str(install.ROOT / install.MARKET)); import fcntl, load_market as m; f = open(m.source.RAW / 'update.lock', 'w'); fcntl.flock(f, fcntl.LOCK_EX)", "the daily job is running"),
                 ("p = install.ROOT / install.MARKET / 'signals.py'; p.write_text(p.read_text() + '\\n')", "signals.py"),
                 ("(install.ROOT / 'V2/99 History/V2_3_OPERATION_WINDOW_3.md').write_text('- Verdict: NOT COMPLETE, not final\\n')", "is not final"), ("(install.ROOT / 'V2/99 History/V2_1_PUNCTUALITY.md').unlink()", "V2_1_PUNCTUALITY.md is not there"))
        for change, why in cases:
            with self.subTest(why):
                code, said = self.run_it("apply", WORDS, change=change)
                self.assertEqual((code, why in said, "nothing was changed" in said), (1, True, True), said)
                self.assertFalse((self.root / "_local").exists())
        self.assertIn("words are missing", self.run_it("apply", "yes")[1])
        self.assertIn("there is no backup", self.run_it("rollback", WORDS)[1])


if __name__ == "__main__":
    unittest.main()
