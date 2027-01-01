"""python3 -B test_install_prices.py      the installation of the prices and its way back, on a disposable PostgreSQL with the real candles of the files, the schema of the signals empty, and its
own rules of entry: the user of the job is not an administrator, as it may be on the Mac. It reads no .env. Writes INSTALL_TEST_RUN.txt"""
import contextlib
import getpass
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import dotenv
import psycopg2

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "V2/10 Web/database")]
import disposable  # noqa: E402

for k in [k for k in os.environ if k.startswith(("PG", "POSTGRES", "SULTAN"))]:
    del os.environ[k]
dotenv.load_dotenv = lambda *a, **k: None                                 # never the one of the owner
import install_prices as I  # noqa: E402

PORT, JOBKEY = 54996, "invented-key-of-the-job"
S = {}


class Install(unittest.TestCase):
    n = 0

    def setUp(self):
        Install.n += 1
        self.name = f"t{Install.n}"
        S["admin"].execute(f"CREATE DATABASE {self.name} TEMPLATE ready OWNER sultan_user")
        self.folder = Path(tempfile.mkdtemp())
        shutil.copy(HERE / "BINANCE_LIVE.json", self.folder)
        for p in (mock.patch.dict(os.environ, dict(POSTGRES_HOST="127.0.0.1", POSTGRES_PORT=str(PORT), POSTGRES_DB=self.name, POSTGRES_USER="sultan_user", POSTGRES_PASSWORD=JOBKEY)), mock.patch.object(I, "HERE", self.folder), mock.patch.object(I.reconcile, "HERE", self.folder),
                  mock.patch.object(I, "ENV", self.folder / "web/database.env"), mock.patch.object(I, "SOCKETS", (S["base"],)), mock.patch.object(I, "now", lambda: datetime(2026, 12, 31, 20, 0, tzinfo=I.CR))):
            p.start()
            self.addCleanup(p.stop)
        self.db = psycopg2.connect(host=S["base"], port=PORT, dbname=self.name, user=getpass.getuser())
        self.db.autocommit = True
        self.addCleanup(self.clean)

    def clean(self):
        self.db.close()
        if I.there(S["db"]):                                            # the roles are of the whole server
            S["admin"].execute(f"DROP DATABASE {self.name} WITH (FORCE)")
            for r in I.ROLES:
                S["admin"].execute(f"DROP ROLE IF EXISTS {r}")
        else:
            S["admin"].execute(f"DROP DATABASE {self.name} WITH (FORCE)")
        shutil.rmtree(self.folder)

    def all(self):
        return I.picture(self.db), set(I.ask(self.db, I.GRANTS)), I.there(self.db)

    def run_it(self, what="install"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = I.main([what])
        return code, out.getvalue()

    def test_there_and_back(self):
        before = self.all()
        code, said = self.run_it()
        self.assertEqual(code, 0, said)
        page, key = (self.folder / "PRICES_INSTALLED.md").read_text(), I.keys()["WEB_DB_PASSWORD"]
        self.assertIn("installed and verified", page)
        self.assertIn(f"{S['candles']:,}", page)
        self.assertIn("another one is refused", page)
        self.assertEqual((oct(I.ENV.stat().st_mode)[-3:], oct(I.ENV.parent.stat().st_mode)[-3:], len(key) > 40), ("600", "700", True))
        log = (Path(S["base"]) / "log").read_text(errors="replace")
        for where in (page, said, log, (self.folder / "POSTGRES_RECONCILIATION.md").read_text()):
            self.assertEqual((key in where, JOBKEY in where), (False, False))      # the server writes every question in its log
        self.assertEqual(self.run_it("verify")[0], 0)
        code, said = self.run_it()
        self.assertEqual((code, "there is something of this already" in said), (1, True))
        self.assertEqual(I.there(self.db), ["sultan_web", "sultan_web_owner", "schema web"])      # a second time breaks nothing
        for engine in (S["engine"], S["engine_s7"]):                       # the daily job, with its own user
            job = I.market.connect()
            with job, job.cursor() as q:
                q.execute((engine / "schema.sql").read_text())
            job.close()
            if engine == S["engine"]:
                self.assertEqual(self.run_it("verify")[0], 0)
        self.assertEqual(self.run_it("verify")[0], 0)
        code, said = self.run_it("rollback")
        self.assertEqual((code, self.all()[1] - before[1] - {x for x in self.all()[1] if "candle_loads" in x[2] or "candles_loaded" in x[2]}, before[1] - self.all()[1], I.there(self.db), I.ENV.exists()), (0, set(), set(), [], False), said)
        self.assertEqual(self.run_it("rollback")[0], 1)

    def test_going_back_leaves_everything_as_it_was(self):
        before = self.all()
        self.assertEqual(self.run_it()[0], 0)
        self.assertEqual(self.run_it("rollback")[0], 0)
        self.assertEqual(self.all(), before)

    def test_any_fault_takes_it_away_by_itself(self):
        before, put, verify = self.all(), I.put, I.verify

        def half(db):
            I.ask(db, (I.ROOT / "V2/10 Web/database/roles.sql").read_text())
            raise OSError("invented")

        def spoils(sql):
            return lambda db: (put(db), I.ask(db, sql))
        cases = (("put", half, "OSError"), ("put", spoils("GRANT SELECT ON market.signals TO sultan_web"), "reaches some table"), ("put", spoils("ALTER ROLE sultan_web CREATEDB"), "attributes"),
                 ("put", spoils("CREATE TABLE web.more (x int)"), "a table or a view"), ("put", spoils("GRANT SELECT ON market.signals TO sultan_web_owner"), "permissions of somebody else"), ("put", spoils("REVOKE SELECT ON market.candles FROM sultan_web_owner"), "InsufficientPrivilege"),
                 ("put", spoils("ALTER FUNCTION web.prices(text) SECURITY INVOKER"), "InsufficientPrivilege"), ("verify", lambda db: (_ for _ in ()).throw(KeyboardInterrupt()), "KeyboardInterrupt"))
        for name, fault, why in cases:
            with self.subTest(why), mock.patch.object(I, name, fault):
                code, said = self.run_it()
                self.assertEqual((code, why in said, "SOMETHING IS LEFT" in said), (1, True, False), said)
                self.assertEqual((self.all(), I.ENV.exists()), (before, False))
                self.assertIn("NOT INSTALLED", (self.folder / "PRICES_INSTALLED.md").read_text())
        with mock.patch.object(I, "verify", lambda db: (verify(db), I.ask(db, "UPDATE market.assets SET added_at = added_at + interval '1 second' WHERE pair = 'BTCUSDT'"))[0]):
            self.assertIn("something of market changed", self.run_it()[1])
        self.assertEqual(I.there(self.db), [])

    def test_what_stops_it_before_touching_anything(self):
        sql = lambda s: I.ask(self.db, s)  # noqa: E731
        for do, undo, why in (("CREATE TABLE public.v1 (x int); GRANT SELECT ON public.v1 TO PUBLIC", "DROP TABLE public.v1", "open to everybody"), ("GRANT CREATE ON SCHEMA public TO PUBLIC", "REVOKE CREATE ON SCHEMA public FROM PUBLIC", "everybody can create"),
                              ("CREATE FUNCTION public.f() RETURNS int LANGUAGE sql SECURITY DEFINER AS 'SELECT 1'", "DROP FUNCTION public.f()", "rights of their owner"), ("CREATE ROLE sultan_web", "DROP ROLE sultan_web", "something of this already"),
                              ("INSERT INTO market.runs (job) VALUES ('update')", "UPDATE market.runs SET status = 'failed' WHERE status = 'running'", "a download is working"), ("UPDATE market.candles SET volume_usdt = volume_usdt + 0.00000001 WHERE pair = 'TAOUSDT' AND open_time = '2025-01-01 00:00+00'", "UPDATE market.candles SET volume_usdt = volume_usdt - 0.00000001 WHERE pair = 'TAOUSDT' AND open_time = '2025-01-01 00:00+00'", "does not match")):
            with self.subTest(why):
                sql(do)
                before = self.all()
                code, said = self.run_it()
                self.assertEqual((code, why in said, self.all() == before), (1, True, True), said)
                sql(undo)
        for name, value, why in (("SQL", {"roles.sql": "x"}, "is not the approved one"), ("SOCKETS", ("/nowhere",), "no user of this Mac can make roles"), ("now", lambda: datetime(2027, 1, 1, 10, 0, tzinfo=I.CR), "about to start")):
            with self.subTest(why), mock.patch.object(I, name, value):
                code, said = self.run_it()
                self.assertEqual((code, why in said, I.there(self.db)), (1, True, []), said)
        with mock.patch.dict(os.environ, POSTGRES_PORT="1"):
            self.assertIn("does not answer", self.run_it("verify")[1])


def main():
    bin_, base = disposable.programs(), tempfile.mkdtemp(prefix="sp", dir="/tmp")
    run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C.UTF-8"})  # noqa: E731
    me = getpass.getuser()
    try:
        run(bin_ / "initdb", "-D", f"{base}/pg", "-U", me, "-A", "trust", "-E", "UTF8", "--locale=C")
        Path(f"{base}/pg/pg_hba.conf").write_text("local all all trust\nhost all all 127.0.0.1/32 scram-sha-256\n")
        run(bin_ / "pg_ctl", "-D", f"{base}/pg", "-o", f"-k {base} -c listen_addresses=127.0.0.1 -p {PORT} -c fsync=off -c log_statement=all", "-l", f"{base}/log", "-w", "start")
        S["base"], S["db"] = base, psycopg2.connect(host=base, port=PORT, dbname="postgres", user=me)
        S["db"].autocommit = True
        S["admin"] = S["db"].cursor()
        S["admin"].execute(f"CREATE ROLE sultan_user LOGIN PASSWORD '{JOBKEY}'; ")
        S["admin"].execute("CREATE DATABASE ready OWNER sultan_user")
        one, two = tempfile.mkdtemp(), tempfile.mkdtemp()
        S["engine"], S["engine_s7"] = disposable.engine_copy(one, False), disposable.engine_copy(two, True)
        db = psycopg2.connect(host=base, port=PORT, dbname="ready", user="sultan_user")
        I.market.create(db)
        with db, db.cursor() as q:
            q.execute((S["engine"] / "signals.sql").read_text())
        S["candles"] = I.market.load(db, job="update")[0]
        with db, db.cursor() as q:
            q.execute("UPDATE market.candles SET confirmed_at = now(); UPDATE market.runs SET started_at = now() - interval '5 minutes'; CREATE TABLE public.ohlcv_v1 (x int)")
        db.close()
        open(f"{base}/log", "w").close()
        text = io.StringIO()
        r = unittest.TextTestRunner(stream=text, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Install))
        line = f"{'OK' if r.wasSuccessful() else 'FAILED'}  {r.testsRun} tests, {len(r.failures) + len(r.errors)} failed"
        marks = "\n".join(f"{I.hashlib.sha256((HERE / n).read_bytes()).hexdigest()}  {n}" for n in ("install_prices.py", "reconcile.py", "test_install_prices.py"))
        (HERE / "INSTALL_TEST_RUN.txt").write_text(f"Raw output of test_install_prices.py. Disposable server, real public candles, no signal.\n{line}\n\n{marks}\n\n{text.getvalue().replace(str(HERE.parents[2]), '<repository>')}", encoding="utf-8")
        print(line if r.wasSuccessful() else line + "\n" + text.getvalue()[-7000:])
        return int(not r.wasSuccessful())
    finally:
        subprocess.run([str(bin_ / "pg_ctl"), "-D", f"{base}/pg", "-m", "immediate", "stop"], capture_output=True)
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
