"""python3 -B test_install_prices.py      the installation of the prices and its way back, on a disposable PostgreSQL with the real candles of the files, the schema of the signals empty, and its
own rules of entry: the user of the job is not an administrator, as it may be on the Mac. It reads no .env. Writes INSTALL_TEST_RUN.txt"""
import contextlib
import getpass
import io
import fcntl
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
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

sys.path.insert(0, str(HERE.parents[1] / "02 Data Platform/market"))
import install_job  # noqa: E402
import update_market as job  # noqa: E402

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
                  mock.patch.object(I, "ENV", self.folder / "web/database.env"), mock.patch.object(I, "RECEIPT", self.folder / "web/price_installation.json"), mock.patch.object(I.market.source, "RAW", self.folder), mock.patch.object(I, "PAUSE", 0.1), mock.patch.object(I, "SOCKETS", (S["base"],)), mock.patch.object(I, "now", lambda: datetime(2026, 12, 31, 20, 0, tzinfo=I.CR))):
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
        self.assertEqual((code, "there is a receipt of another installation" in said), (1, True))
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
            I.ask(db, "BEGIN")
            I.ask(db, (I.ROOT / "V2/10 Web/database/roles.sql").read_text())
            raise OSError("invented")

        def spoils(sql):
            return lambda db: (put(db), I.ask(db, sql))
        cases = (("put", half, "OSError"), ("put", spoils("GRANT SELECT ON market.signals TO sultan_web"), "reaches some table"), ("put", spoils("ALTER ROLE sultan_web CREATEDB"), "attributes"),
                 ("put", spoils("GRANT SELECT ON market.signals TO sultan_web_owner"), "permissions of somebody else"), ("put", spoils("REVOKE SELECT ON market.candles FROM sultan_web_owner"), "InsufficientPrivilege"),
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

    # --- M-5, 1: whose it is

    def quick(self, what="install", **patches):
        """Without comparing the candles again: it is not what is looked at here."""
        with mock.patch.object(I.reconcile, "main", lambda: 0), mock.patch.multiple(I, **({"verify": lambda db: []} | patches)):
            return self.run_it(what)

    def test_only_what_the_receipt_says_is_taken_away(self):
        sql = lambda q: I.ask(self.db, q)  # noqa: E731
        empty = self.all()
        self.assertEqual(self.quick()[0], 0)
        paper, key = I.RECEIPT.read_text(), I.ENV.read_text()
        r = I.receipt()
        self.assertEqual((r["state"], len(r["objects"]), r["server"], oct(I.RECEIPT.parent.stat().st_mode)[-3:]), ("installed and verified", 8, I.identity(self.db), "700"))
        self.assertNotIn(I.keys()["WEB_DB_PASSWORD"], paper)
        mine = self.all()
        for name, do, undo in (("a table in web", "CREATE TABLE web.more (x int)", "DROP TABLE web.more"), ("a function in web", "CREATE FUNCTION web.more() RETURNS int LANGUAGE sql AS 'SELECT 1'", "DROP FUNCTION web.more()"), ("a type in web", "CREATE TYPE web.more AS ENUM ('a')", "DROP TYPE web.more"),
                               ("a table of the role", "CREATE TABLE public.his (x int); ALTER TABLE public.his OWNER TO sultan_web_owner", "DROP TABLE public.his"), ("a member", "GRANT sultan_web_owner TO sultan_user", "REVOKE sultan_web_owner FROM sultan_user"),
                               ("a view on top", "CREATE VIEW public.v AS SELECT * FROM web.price_status()", "DROP VIEW public.v"), ("another mark", "COMMENT ON SCHEMA web IS 'of somebody'", f"COMMENT ON SCHEMA web IS '{I.mark(r['installation'])}'")):
            with self.subTest(name):
                sql(do)
                was = self.all()
                code, said = self.quick("rollback")
                self.assertEqual((code, "Nothing was taken away" in said, self.all() == was, I.RECEIPT.read_text() == paper, I.ENV.read_text() == key), (1, True, True, True, True), said)
                sql(undo)
        self.assertEqual(self.all(), mine)
        for name, change in (("no receipt", None), ("of another server", {"server": ["1", "2", "x"]}), ("no objects", {"objects": {}}), ("other numbers", {"objects": {k: ["1", m] for k, (_, m) in r["objects"].items()}})):
            with self.subTest(name):
                I.RECEIPT.unlink()
                if change:
                    I.receipt(**(r | change))
                code, said = self.quick("rollback")
                self.assertEqual((code, "Nothing was taken away" in said, self.all() == mine, I.ENV.exists()), (1, True, True, True), said)
                I.RECEIPT.write_text(paper)
        I.ENV.write_text("WEB_DB_INSTALLATION=of another\n")
        self.assertEqual(self.quick("rollback")[0], 0)
        self.assertEqual((self.all(), I.ENV.exists(), I.RECEIPT.exists(), len(list(I.RECEIPT.parent.glob("price_installation_*.json")))), (empty, True, False, 1))
        self.assertIn("there is a database.env already", self.quick()[1])
        self.assertEqual((self.all(), I.ENV.read_text()), (empty, "WEB_DB_INSTALLATION=of another\n"))

    def elsewhere(self, name, socket, port):
        """A way back against a place that is not the one of the receipt: it touches nothing, neither there nor here."""
        paper, key, here = I.RECEIPT.read_text(), I.ENV.read_text(), self.all()
        other = psycopg2.connect(host=socket, port=port, dbname=name, user=getpass.getuser())
        other.autocommit = True
        busy = psycopg2.connect(host=socket, port=port, dbname=name, user=getpass.getuser(), application_name=f"sultan_prices_{I.receipt()['installation']}")
        was = I.objects(other), set(I.ask(other, I.GRANTS))
        with mock.patch.dict(os.environ, POSTGRES_PORT=str(port), POSTGRES_DB=name), mock.patch.object(I, "SOCKETS", (socket,)):
            code, said = self.quick("rollback")
            direct = None
            try:
                I.take_away(other)
            except I.Stop as e:
                direct = str(e)
        with busy.cursor() as q:                                          # its connections go on
            q.execute("SELECT 1")
        self.assertEqual((code, "of another server or database" in said, "of another server or database" in (direct or "")), (1, True, True), said)
        self.assertEqual((I.RECEIPT.read_text(), I.ENV.read_text(), self.all(), (I.objects(other), set(I.ask(other, I.GRANTS)))), (paper, key, here, was))
        busy.close()
        other.close()

    def test_another_empty_server_changes_nothing(self):
        self.assertEqual(self.quick()[0], 0)
        self.elsewhere("another", S["base2"], PORT + 1)
        self.assertEqual(self.quick("rollback")[0], 0)                    # and in its own place it works

    def test_another_database_of_the_same_server_changes_nothing(self):
        self.assertEqual(self.quick()[0], 0)
        S["admin"].execute("CREATE DATABASE other TEMPLATE ready OWNER sultan_user")
        try:
            self.elsewhere("other", S["base"], PORT)
        finally:
            S["admin"].execute("DROP DATABASE other WITH (FORCE)")
        self.assertEqual(self.quick("rollback")[0], 0)

    def test_after_a_fault_another_server_answers(self):
        real, n = I.administrator, []

        def admin():
            n.append(1)
            if len(n) == 1:
                return real()
            db = psycopg2.connect(host=S["base2"], port=PORT + 1, dbname="another", user=getpass.getuser())
            db.autocommit = True
            return db
        code, said = self.quick(administrator=admin, verify=lambda db: 1 / 0)
        self.assertEqual((code, "SOMETHING IS LEFT" in said, I.RECEIPT.exists(), I.ENV.exists(), len(I.objects(self.db))), (1, True, True, True, 8), said)
        self.assertEqual((self.quick("rollback")[0], I.there(self.db)), (0, []))

    def test_in_its_place_and_without_objects_it_tidies_up(self):
        before = self.all()
        self.assertEqual(self.quick()[0], 0)
        I.ask(self.db, "DROP SCHEMA web CASCADE; DROP OWNED BY sultan_web, sultan_web_owner; DROP ROLE sultan_web, sultan_web_owner")
        self.assertEqual((self.quick("rollback")[0], I.RECEIPT.exists(), I.ENV.exists(), self.all()), (0, False, False, before))
        self.assertIn("nothing to take away", self.quick("rollback")[1])

    def test_roles_that_were_there_before_are_never_taken_away(self):
        I.ask(self.db, "CREATE ROLE sultan_web_owner; CREATE SCHEMA web; CREATE TABLE web.his AS SELECT 1 AS x")
        before = self.all()
        for what in ("install", "rollback"):
            self.assertEqual((self.quick(what)[0], self.all()), (1, before))
        I.ask(self.db, "DROP SCHEMA web CASCADE")

    def test_something_strange_in_the_middle_is_left_and_said(self):
        put = I.put
        code, said = self.quick(put=lambda db: (put(db), I.ask(db, "CREATE TABLE web.more (x int)"), 1 / 0))
        self.assertEqual((code, "SOMETHING IS LEFT" in said, I.receipt()["state"]), (1, True, "in the database, not verified"), said)
        self.assertIn("STOPPED HALFWAY", (self.folder / "PRICES_INSTALLED.md").read_text())
        I.ask(self.db, "DROP TABLE web.more")
        self.assertEqual((self.quick("rollback")[0], I.there(self.db)), (0, []))

    # --- M-5, 2: a cut in the middle

    def server(self, *what):
        subprocess.run([str(S["bin"] / "pg_ctl"), "-D", f"{S['base']}/pg", *what], check=True, capture_output=True, env={**os.environ, "LC_ALL": "C.UTF-8"})

    def back(self):
        self.server("-o", S["options"], "-l", f"{S['base']}/log", "-w", "start")
        S["db"] = psycopg2.connect(host=S["base"], port=PORT, dbname="postgres", user=getpass.getuser())
        S["db"].autocommit = True
        S["admin"] = S["db"].cursor()
        self.db = psycopg2.connect(host=S["base"], port=PORT, dbname=self.name, user=getpass.getuser())
        self.db.autocommit = True

    def test_the_server_stops_in_the_middle(self):
        before, ask = self.all(), I.ask

        def at(after):
            def f(db, sql, *a):
                if sql != "COMMIT" or not I.receipt() or I.receipt()["state"] != "committing":
                    return ask(db, sql, *a)
                if after:
                    ask(db, sql)
                self.server("-m", "immediate", "stop")
                return ask(db, "SELECT 1")
            return f
        stop = lambda db: (self.server("-m", "immediate", "stop"), ask(db, "SELECT 1"))  # noqa: E731
        for name, patch, left in (("before the commit", dict(ask=at(False)), 0), ("after the commit, without its answer", dict(ask=at(True)), 8), ("while verifying", dict(verify=stop), 8)):
            with self.subTest(name):
                code, said = self.quick(**patch)
                page = (self.folder / "PRICES_INSTALLED.md").read_text()
                self.assertEqual((code, "something may be left" in said, "ROLLBACK_PRICES" in said, "NOT KNOWN" in page, "changed" in said), (1, True, True, True, False), said)
                number = I.receipt()["installation"]
                code, said = self.quick("rollback")                     # the server is still stopped: it can be repeated
                self.assertEqual((code, I.receipt()["installation"], "ROLLBACK_PRICES" in said), (1, number, True), said)
                self.back()
                self.assertEqual(len(I.objects(self.db)), left)
                self.assertEqual((self.quick()[0], len(I.objects(self.db))), (1, left))      # it does not begin again on top of it
                code, said = self.quick("rollback")
                self.assertEqual((code, f"{left} objects taken away" in said, self.all(), I.ENV.exists(), I.RECEIPT.exists()), (0, True, before, False, False), said)
                self.assertTrue((I.RECEIPT.parent / f"price_installation_{number}.json").exists())
        self.assertEqual(self.quick()[0], 0)                               # and then it goes in
        self.assertEqual(self.quick("rollback")[0], 0)

    def test_only_the_connection_is_cut(self):
        before = self.all()
        cut = lambda db: (I.ask(self.db, "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name LIKE 'sultan_prices_%%'"), I.ask(db, "SELECT 1"))  # noqa: E731
        code, said = self.quick(verify=cut)
        self.assertEqual((code, "It was taken away again" in said, "LEFT" in said, self.all(), I.RECEIPT.exists()), (1, True, False, before, False), said)
        self.assertIn("8 objects of this installation were there", (self.folder / "PRICES_INSTALLED.md").read_text())

    def test_the_way_back_is_cut(self):
        before = self.all()
        self.assertEqual(self.quick()[0], 0)
        ask = I.ask

        def f(db, sql, *a):
            if sql == "DROP SCHEMA web":
                self.server("-m", "immediate", "stop")
            return ask(db, sql, *a)
        code, said = self.quick("rollback", ask=f)
        self.assertEqual((code, "can be repeated" in said, "changed" in said), (1, True, False), said)
        self.back()
        self.assertEqual(len(I.objects(self.db)), 8)                       # all or nothing
        self.assertEqual((self.quick("rollback")[0], self.all()), (0, before))

    def child(self, **patches):
        """The same program in another process, that can die."""
        pid = os.fork()
        if not pid:
            try:
                self.quick(**patches)
            finally:
                os._exit(0)
        return pid

    def test_the_program_is_killed(self):
        before = self.all()
        put = I.put
        for name, patch, left in (("with the transaction open", dict(put=lambda db: (I.ask(db, "BEGIN; CREATE ROLE sultan_web"), os.kill(os.getpid(), signal.SIGKILL))), 0), ("when it was in", dict(put=lambda db: (put(db), os.kill(os.getpid(), signal.SIGKILL))), 8)):
            with self.subTest(name):
                self.assertEqual(os.waitpid(self.child(**patch), 0)[1], signal.SIGKILL)
                time.sleep(0.3)
                self.assertEqual((len(I.objects(self.db)), I.RECEIPT.exists()), (left, True))
                self.assertEqual((self.quick("rollback")[0], self.all(), I.ENV.exists()), (0, before, False))
        code, said = self.quick(verify=lambda db: os.kill(os.getpid(), signal.SIGHUP))      # the window is closed
        self.assertEqual((code, "SIGHUP" in said, self.all()), (1, True, before), said)

    # --- M-5, 3: the daily job

    def download(self):
        """The main of the daily job, as it is. update() says whether it came to work."""
        out, worked = io.StringIO(), []
        with contextlib.redirect_stdout(out), mock.patch.object(job, "update", lambda db: worked.append(1) or (None, [])), mock.patch.object(job, "signals_step", lambda n: []), mock.patch.object(job, "notify", lambda t: None), mock.patch.object(job.market, "create", lambda db: None):
            job.main()
        return bool(worked), out.getvalue()

    def test_the_daily_job_and_this_never_work_at_once(self):
        seen = []
        look = lambda db: seen.append(self.download()) or []  # noqa: E731
        ours = I.ours
        self.assertEqual(self.quick(verify=look)[0], 0)
        self.assertEqual(self.quick("rollback", ours=lambda db: look(db) or ours(db))[0], 0)
        self.assertEqual(([w for w, _ in seen], ["another update is running" in t for _, t in seen]), ([False, False], [True, True]))
        self.assertTrue(self.download()[0])                                # let go at the end
        before = self.all()
        with open(self.folder / "update.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for what in ("install", "rollback"):
                self.assertEqual((self.quick(what)[0], "a download is working" in self.quick(what)[1], self.all()), (1, True, before))

    def test_it_never_reaches_a_run(self):
        runs = {h * 60 + m for h, m in I.TIMES}
        self.assertLessEqual({h * 60 + m for h, m in install_job.TIMES}, runs)
        longest, opened = (I.LIMIT + I.GRACE) / 60, 0
        for minute in range(1440):
            with mock.patch.object(I, "now", lambda: datetime(2026, 12, 31, minute // 60, minute % 60, 59, tzinfo=I.CR)):
                try:
                    with I.hold():
                        opened += 1
                        self.assertFalse([x for x in runs if minute <= x % 1440 <= minute + 1 + longest])
                except I.Stop:
                    pass
        self.assertGreater(opened, 1200)

    def test_it_lets_go_in_time(self):
        before = self.all()
        with mock.patch.object(I, "LIMIT", 2):
            code, said = self.quick(verify=lambda db: time.sleep(20))
            self.assertEqual((code, "SIGALRM" in said, self.all()), (1, True, before), said)
            with mock.patch.object(I, "GRACE", 1):                         # not even that answers: the process ends, and the job can work
                pid = self.child(verify=lambda db: (signal.signal(signal.SIGALRM, signal.SIG_IGN), time.sleep(30)))
                self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), 3)
        self.assertTrue(self.download()[0])
        self.assertEqual((self.quick("rollback")[0], self.all()), (0, before))


def main():
    bin_, base = disposable.programs(), tempfile.mkdtemp(prefix="sp", dir="/tmp")
    run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C.UTF-8"})  # noqa: E731
    me = getpass.getuser()
    try:
        run(bin_ / "initdb", "-D", f"{base}/pg", "-U", me, "-A", "trust", "-E", "UTF8", "--locale=C")
        Path(f"{base}/pg/pg_hba.conf").write_text("local all all trust\nhost all all 127.0.0.1/32 scram-sha-256\n")
        S["bin"], S["options"] = bin_, f"-k {base} -c listen_addresses=127.0.0.1 -p {PORT} -c fsync=off -c log_statement=all"
        run(bin_ / "pg_ctl", "-D", f"{base}/pg", "-o", S["options"], "-l", f"{base}/log", "-w", "start")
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
        S["base2"] = f"{base}/2"                                         # another server, without anything of this
        os.mkdir(S["base2"])
        run(bin_ / "initdb", "-D", f"{base}/2/pg", "-U", me, "-A", "trust", "-E", "UTF8", "--locale=C")
        run(bin_ / "pg_ctl", "-D", f"{base}/2/pg", "-o", f"-k {base}/2 -c listen_addresses=127.0.0.1 -p {PORT + 1} -c fsync=off", "-l", f"{base}/2/log", "-w", "start")
        db = psycopg2.connect(host=S["base2"], port=PORT + 1, dbname="postgres", user=me)
        db.autocommit = True
        I.ask(db, "CREATE ROLE sultan_user LOGIN")
        I.ask(db, "CREATE DATABASE another OWNER sultan_user")
        db.close()
        db = psycopg2.connect(host=S["base2"], port=PORT + 1, dbname="another", user="sultan_user")
        I.market.create(db)
        db.close()
        open(f"{base}/log", "w").close()
        text = io.StringIO()
        S["db"].cursor().execute("CHECKPOINT")
        r = unittest.TextTestRunner(stream=text, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:], Install) if sys.argv[1:] else unittest.defaultTestLoader.loadTestsFromTestCase(Install))
        line = f"{'OK' if r.wasSuccessful() else 'FAILED'}  {r.testsRun} tests, {len(r.failures) + len(r.errors)} failed"
        marks = "\n".join(f"{I.hashlib.sha256((HERE / n).read_bytes()).hexdigest()}  {n}" for n in ("install_prices.py", "reconcile.py", "test_install_prices.py"))
        (HERE / "INSTALL_TEST_RUN.txt").write_text(f"Raw output of test_install_prices.py. Disposable server, real public candles, no signal.\n{line}\n\n{marks}\n\n{text.getvalue().replace(str(HERE.parents[2]), '<repository>')}", encoding="utf-8")
        print(line if r.wasSuccessful() else line + "\n" + text.getvalue()[-7000:])
        return int(not r.wasSuccessful())
    finally:
        for where in ("pg", "2/pg"):
            subprocess.run([str(bin_ / "pg_ctl"), "-D", f"{base}/{where}", "-m", "immediate", "stop"], capture_output=True)
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
