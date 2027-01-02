"""python3 -B test_install_indicators.py [names]    the installation of the technical measures and its way back, over the prices of M-3 put in by their own installer, on a disposable PostgreSQL
with the real candles of the files and the measures of Build. It reads no .env. Writes INDICATORS_TEST_RUN.txt"""
import getpass
import io
import json
import os
import re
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

import psycopg2

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_install_prices as T  # noqa: E402  its disposable place and its helpers; none of its tests

import install_indicators as N  # noqa: E402

P, S, PORT, write = T.I, T.S, T.PORT, json.dumps
Base = T.Install                                                          # main() runs only the tests of this file, by name


class Measures(Base):
    def setUp(self):
        super().setUp()
        for name, value in (("PAGE", self.folder / "INDICATORS_INSTALLED.md"), ("LAST", self.folder / "INDICATORS_LAST_RUN.md"), ("WORDS", self.folder / "INDICATORS_AUTHORIZATION.md")):
            self.patch(N, name, value)
        self.patch(P, "now", lambda: datetime(2027, 1, 1, 20, 0, tzinfo=P.CR))
        self.patch(N.mine, "RECEIPT", self.folder / "web/indicator_installation.json")
        N.WORDS.write_text(self.approval())
        self.assertEqual(self.quick()[0], 0)                               # the prices, by the installer of M-3
        self.prices = P.RECEIPT.read_text(), P.ENV.read_text(), (self.folder / "PRICES_INSTALLED.md").read_text()

    def approval(self, **other):
        """The page of the approval, written here by hand: invented, of a test, and only in its folder."""
        x = dict(status="AUTHORIZED BY OSCAR", day="2027-01-01", mark=N.sha(N.__file__)) | other
        return ("# M-9: installation of web.price_indicators\n\n" f"Status: {x['status']}\nDate: {x['day']}\nInstaller: install_indicators.py\nSHA-256: {x['mark']}\n\n"
                "Oscar authorizes this installation, once M-7 and M-8 are approved, with this installer and no other.\n")

    def patch(self, *a):
        p = mock.patch.object(*a)
        p.start()
        self.addCleanup(p.stop)

    def clean(self):
        for r in ("his",):
            S["admin"].execute(f"DROP ROLE IF EXISTS {r}")
        super().clean()

    def state(self):
        """All that has to be the same: the schema web with its marks, every permission, the tables of market, and the papers of M-3."""
        return N.schema_web(self.db), set(P.ask(self.db, P.GRANTS)), S["picture"](self.db), (P.RECEIPT.read_text(), P.ENV.read_text(), (self.folder / "PRICES_INSTALLED.md").read_text())

    def do(self, what="install", whole=False, **patches):
        out = io.StringIO()
        fast = {} if whole else {"verify": lambda db: []}
        with T.contextlib.redirect_stdout(out), mock.patch.multiple(N, **(fast | patches)) if fast | patches else T.contextlib.nullcontext(), mock.patch.object(P, "picture", S["picture"] if whole else lambda db: P.ask(db, "SELECT count(*) FROM market.candles")):
            code = N.main([what])
        return code, out.getvalue()

    def test_there_and_back_whole(self):
        before = self.state()
        t = time.time()
        code, said = self.do(whole=True)
        self.assertEqual(code, 0, said)
        took = time.time() - t
        page = N.PAGE.read_text()
        self.assertEqual((page.split("\n")[0], N.sha(N.WEB / "indicators.sql") in page), (N.TITLE, True))
        web = re.search(r'TITLE = "(.*?)"', (N.ROOT / "V2/10 Web/platform/src/server/operational/measured.ts").read_text())[1]
        self.assertEqual(web, N.TITLE)                                     # what the web looks for, to the letter
        self.assertIn(f"{S['candles']:,}, of 58 series", page)
        key = P.keys()["WEB_DB_PASSWORD"]
        for text in (page, said, N.LAST.read_text(), (Path(S["base"]) / "log").read_text(errors="replace")):
            self.assertEqual((key in text, T.JOBKEY in text), (False, False))
        after = self.state()
        self.assertEqual(({x[0] for x in after[0] - before[0]}, before[0] - after[0], after[1:]), ({N.SIGN}, set(), before[1:]))
        self.assertEqual(self.do("verify", whole=True)[0], 0)
        self.assertIn("there is a receipt of another installation", self.do()[1])      # a second time changes nothing
        self.assertEqual(self.state(), after)
        code, said = self.do("rollback")
        self.assertEqual((code, self.state() == before, N.PAGE.exists(), N.mine.RECEIPT.exists()), (0, True, False, False), said)
        self.assertIn("nothing to take away", self.do("rollback")[1])
        print(f"      installation whole: {took:.0f} s\n" + "\n".join("      " + x for x in page.split("\n") if x.startswith("| ")), file=S["text"])

    def test_only_the_approval_of_oscar_authorizes(self):
        """Every one of these, but the first and those of the fingerprint, has the right fingerprint."""
        before, good, mark = self.state(), self.approval(), N.sha(N.__file__)
        cases = {"missing": None, "empty": "", "pending": self.approval(status="PENDING"), "rejected": self.approval(status="REJECTED"), "not authorized": self.approval(status="NOT AUTHORIZED"), "draft": self.approval(status="DRAFT"), "authorized, pending": self.approval(status="AUTHORIZED BY OSCAR (PENDING)"),
                 "lower case": self.approval(status="authorized by Oscar"), "by somebody else": self.approval(status="AUTHORIZED BY CLAUDE"), "a draft on top": "DRAFT\n\n" + good, "a no at the end": good + "\nRevoked.\n", "two states": good.replace("Date:", "Status: PENDING\nDate:"), "without a state": good.replace("Status: AUTHORIZED BY OSCAR\n", ""),
                 "only the fingerprint": mark, "a sentence with it": f"M-9 is NOT AUTHORIZED for {mark}", "another fingerprint": self.approval(mark="0" * 64), "of another file": self.approval(mark=N.sha(P.__file__)), "half a fingerprint": self.approval(mark=mark[:40]), "two fingerprints": self.approval(mark=f"{'0' * 64} {mark}"),
                 "no date": self.approval(day="—"), "a day that does not exist": self.approval(day="2026-13-45"), "a day to come": self.approval(day="2027-01-02"), "a day before it was asked for": self.approval(day="2026-12-31")}
        looked = []
        for name, text in cases.items():
            with self.subTest(name):
                looked.clear()
                N.WORDS.unlink(missing_ok=True)
                if text is not None:
                    N.WORDS.write_text(text)
                code, said = self.do(install=lambda: looked.append(name))
                self.assertEqual((code, "it is not authorized" in said, looked), (1, True, []), said)
        self.assertEqual((self.state() == before, N.mine.RECEIPT.exists(), N.PAGE.exists()), (True, False, False))
        N.WORDS.write_text(good)
        self.assertEqual(self.do()[0], 0)                                  # and the right one does
        self.assertEqual(self.do("rollback")[0], 0)

    def test_verify_has_the_same_guards(self):
        """Alone, it does not begin to look if the hour, the lock, the place or the receipts are not right. And it changes nothing."""
        self.assertEqual(self.do()[0], 0)
        was, looked = self.state(), []
        look = dict(verify=lambda db: looked.append(1) or [])

        def stops(why):
            looked.clear()
            code, said = self.do("verify", **look)
            self.assertEqual((code, why in said, looked), (1, True, []), said)
        for hour, minute in ((7, 0), (9, 20), (10, 0), (14, 10), (18, 13)):
            with self.subTest(f"{hour}:{minute:02d}"), mock.patch.object(P, "now", lambda: datetime(2027, 1, 2, hour, minute, tzinfo=P.CR)):
                stops("about to start")
        with self.subTest("the lock"), open(self.folder / "update.lock", "w") as lock:
            T.fcntl.flock(lock, T.fcntl.LOCK_EX)
            stops("a download is working")
        with self.subTest("a run that works"):
            P.ask(self.db, "INSERT INTO market.runs (job) VALUES ('update')")
            stops("a download is working")
            P.ask(self.db, "DELETE FROM market.runs WHERE status = 'running'")
        for file in (N.mine.RECEIPT, P.RECEIPT):
            paper = file.read_text()
            for name, text in (("without it", None), ("of another server", paper.replace(P.identity(self.db)[0], "1")), ("with other numbers", re.sub(r'"objects": \{.*?\n \}', '"objects": {}' if file == N.mine.RECEIPT else '"objects": {"schema web": ["1", "x"]}', paper, flags=re.S))):
                with self.subTest(f"{file.name}, {name}"):
                    self.assertNotEqual(text, paper)
                    file.unlink() if text is None else file.write_text(text)
                    stops("othing was ")
            file.write_text(paper)
        with self.subTest("another mark"):
            P.ask(self.db, f"COMMENT ON FUNCTION {N.SIGN} IS 'his'")
            stops("not of this installation")
            P.ask(self.db, f"COMMENT ON FUNCTION {N.SIGN} IS '{N.mark(N.mine.receipt()['installation'])}'")
        S["admin"].execute("CREATE DATABASE other TEMPLATE ready OWNER sultan_user")
        try:
            for name, socket, port in (("another", S["base2"], PORT + 1), ("other", S["base"], PORT)):
                with self.subTest(name), mock.patch.dict(os.environ, POSTGRES_PORT=str(port), POSTGRES_DB=name), mock.patch.object(P, "SOCKETS", (socket,)):
                    stops("of another server or database")
            key = P.ENV.read_text()
            P.ENV.write_text(key.replace(f"WEB_DB_NAME={self.name}", "WEB_DB_NAME=other"))      # the key of the web leads somewhere else
            code, said = self.do("verify", whole=True)
            self.assertEqual((code, "database.env leads to another" in said), (1, True), said)
            P.ENV.write_text(key)
        finally:
            S["admin"].execute("DROP DATABASE other WITH (FORCE)")
        seen = []
        code, said = self.do("verify", verify=lambda db: seen.append((self.download(), P.ask(db, "SHOW transaction_read_only")[0][0])) or [])
        self.assertEqual((code, [(w, "another update is running" in t, r) for (w, t), r in seen]), (0, [(False, True, "on")]), said)      # the daily job does not begin meanwhile
        self.assertTrue(self.download()[0])
        self.assertEqual((self.do("verify", whole=True)[0], self.state() == was), (0, True))

    def test_verify_only_believes_whole_receipts(self):
        """The eight objects of M-3 and the one of this, of installations that ended verified. With anything less, more or other, it does not begin to look."""
        self.assertEqual(self.do()[0], 0)
        was, looked = self.state(), []

        def verify():
            looked.clear()
            return self.do("verify", verify=lambda db: looked.append(1) or [])
        self.assertEqual((verify()[0], looked), (0, [1]))                  # the two that are valid
        for file, receipt, size in ((P.RECEIPT, P.receipt, 8), (N.mine.RECEIPT, N.mine.receipt, 1)):
            paper, r = file.read_text(), receipt()
            o = r["objects"]
            self.assertEqual((len(o), set(o) == set(N.EIGHT) or size == 1), (size, True))
            cases = {"no objects": r | {"objects": {}}, "without the word objects": {k: v for k, v in r.items() if k != "objects"}, "one more": r | {"objects": o | {"function web.more()": ["1", None]}}, "objects in a list": r | {"objects": list(o)}, "no number of installation": {k: v for k, v in r.items() if k != "installation"},
                     "another installation": r | {"installation": "0" * 16}, "no server": {k: v for k, v in r.items() if k != "server"}, "a list": [r], "nothing": None, "without a state": {k: v for k, v in r.items() if k != "state"}}
            cases |= {f"without {k}": r | {"objects": {x: v for x, v in o.items() if x != k}} for k in o} | {f"only {k}": r | {"objects": {k: o[k]}} for k in o if size > 1}
            cases |= {f"another number, {k}": r | {"objects": o | {k: ["1", v[1]]}} for k, v in o.items()} | {f"another mark, {k}": r | {"objects": o | {k: [v[0], "his"]}} for k, v in o.items()}
            cases |= {f"state {x!r}": r | {"state": x} for x in ("preparing", "committing", "in the database, not verified", "taken away", "INSTALLED AND VERIFIED", "", None)}
            texts = {k: write(v) for k, v in cases.items()} | {"empty": "", "half": paper[:len(paper) // 2], "not a receipt": "installed and verified"}
            for name, text in texts.items():
                with self.subTest(f"{file.name}: {name}"):
                    file.write_text(text)
                    code, said = verify()
                    self.assertEqual((code, "Nothing was verified" in said, looked), (1, True, []), said)
            print(f"      {file.name}: {len(texts)} that are not valid", file=S["text"])
            file.write_text(paper)
        self.assertEqual((verify()[0], looked, self.state() == was), (0, [1], True))
        self.assertEqual(self.do("rollback")[0], 0)

    def test_with_m3(self):
        """The order: the installer of M-3 stops in front of this function and touches nothing; this one first, and then that one."""
        empty = self.state()
        self.assertEqual(self.do()[0], 0)
        was = self.state()
        code, said = self.run_it("rollback")
        self.assertEqual((code, "not of this installation: function web.price_indicators" in said, self.state() == was), (1, True, True), said)
        self.assertEqual(self.run_it()[0], 1)
        self.assertEqual(self.state(), was)
        self.assertEqual((self.do("rollback")[0], self.state() == empty), (0, True))
        self.assertEqual((self.run_it("rollback")[0], P.there(self.db)), (0, []))
        code, said = self.do()
        self.assertEqual((code, "they go first" in said, N.found(self.db)), (1, True, None))
        self.assertEqual(self.quick()[0], 0)                               # and the prices can go in again: for clean()

    def test_what_stops_it_before_touching_anything(self):
        sql = lambda q: P.ask(self.db, q)  # noqa: E731
        make = (N.WEB / "indicators.sql").read_text()
        for do, undo, why in ((make, f"DROP FUNCTION {N.SIGN}", "the function is there already"), ("CREATE FUNCTION web.other() RETURNS int LANGUAGE sql AS 'SELECT 1'", "DROP FUNCTION web.other()", "not of this installation"),
                              ("REVOKE SELECT ON market.indicators_final FROM sultan_web_owner", "GRANT SELECT ON market.indicators_final TO sultan_web_owner", "permissions of M-3"), ("UPDATE market.calculations SET formulas = 2 WHERE pair = 'BTCUSDT' AND result = 'indicators'", "UPDATE market.calculations SET formulas = 1", "has not calculated 2 series"),
                              ("INSERT INTO market.runs (job) VALUES ('update')", "DELETE FROM market.runs WHERE status = 'running'", "a download is working")):
            with self.subTest(why):
                sql(do)
                before = self.state()
                code, said = self.do()
                self.assertEqual((code, why in said, self.state() == before, N.mine.RECEIPT.exists(), N.PAGE.exists()), (1, True, True, False, False), said)
                sql(undo)
        before = self.state()
        for name, value, why in (("APPROVED", {N.WEB / "indicators.sql": "x"}, "is not the one that was audited"), ("FORMULAS", {"indicators.py": "x"}, "formulas have to be looked at again")):
            with self.subTest(why):
                self.assertIn(why, self.do(**{name: value})[1])
        with mock.patch.object(P, "now", lambda: datetime(2027, 1, 2, 10, 0, tzinfo=P.CR)):
            for what in ("install", "rollback"):
                self.assertIn("about to start", self.do(what)[1])
        with open(self.folder / "update.lock", "w") as lock:
            T.fcntl.flock(lock, T.fcntl.LOCK_EX)
            for what in ("install", "rollback"):
                self.assertIn("a download is working", self.do(what)[1])
        self.assertEqual(self.state(), before)

    def test_any_fault_takes_it_away_and_the_prices_stay(self):
        before, put, write = self.state(), N.put, N.write

        def then(sql):
            return lambda db: (put(db), P.ask(db, sql))

        def no_page(path, title, rows):
            if path == N.PAGE:
                raise OSError("full")
            write(path, title, rows)
        body = (N.WEB / "indicators.sql").read_text()
        real = N.verify
        cases = (("after the commit", dict(put=lambda db: (put(db), 1 / 0)), "ZeroDivisionError"), ("the page cannot be written", dict(write=no_page), "OSError"), ("the window is closed", dict(verify=lambda db: os.kill(os.getpid(), signal.SIGHUP)), "SIGHUP"),
                 ("everybody can execute it", dict(put=then(f"GRANT EXECUTE ON FUNCTION {N.SIGN} TO PUBLIC"), verify=real), "not the approved one"), ("with the rights of who asks", dict(put=then(f"ALTER FUNCTION {N.SIGN} SECURITY INVOKER"), verify=real), "not the approved one"),
                 ("another text", dict(put=then(body.replace("i.rsi_14,", "i.rsi_14 + 1,").replace("BEGIN;", "", 1).replace("COMMIT;", "")), verify=real), "not the approved one"))
        for name, patches, why in cases:
            with self.subTest(name):
                code, said = self.do(**patches)
                self.assertEqual((code, why in said, "It was taken away again" in said, "NOT AS BEFORE" in said, "LEFT" in said), (1, True, True, False, False), said)
                self.assertEqual((self.state() == before, N.PAGE.exists(), N.mine.RECEIPT.exists()), (True, False, False))
                self.assertIn("NOT INSTALLED", N.LAST.read_text())

    def test_values_that_are_not_those_of_build(self):
        """The whole verification, with one value of 525,000 spoiled in the table, and with one candle that was not confirmed."""
        P.ask(self.db, "UPDATE market.indicators SET ema_50 = ema_50 * 1.00001 WHERE pair = 'XMRUSDT' AND timeframe = '1d' AND open_time = '2024-06-01 00:00+00'")
        with mock.patch.object(N, "prices", lambda: 1):
            self.assertIn("calculated again from the candles, are others", self.do(whole=True)[1])
            self.assertEqual((N.found(self.db), N.PAGE.exists()), (None, False))
            P.ask(self.db, "UPDATE market.indicators SET ema_50 = ema_50 / 1.00001 WHERE pair = 'XMRUSDT' AND timeframe = '1d' AND open_time = '2024-06-01 00:00+00'")
            P.ask(self.db, "UPDATE market.candles SET confirmed_at = NULL WHERE pair = 'XMRUSDT' AND timeframe = '4h' AND open_time = (SELECT max(open_time) FROM market.candles WHERE pair = 'XMRUSDT' AND timeframe = '4h')")
            self.assertIn("has not calculated 1 series", self.do()[1])

    def test_only_its_own_is_taken_away(self):
        self.assertEqual(self.do()[0], 0)
        paper = N.mine.RECEIPT.read_text()
        sql = lambda q: P.ask(self.db, q)  # noqa: E731
        for name, do, undo, why in (("a view on top", "CREATE VIEW public.v AS SELECT * FROM web.price_indicators('BTCUSDT', '4h')", "DROP VIEW public.v", "somebody else depends"),
                                    ("another mark", f"COMMENT ON FUNCTION {N.SIGN} IS 'his'", f"COMMENT ON FUNCTION {N.SIGN} IS '{N.mark(N.mine.receipt()['installation'])}'", "not of this installation")):
            with self.subTest(name):
                sql(do)
                was = self.state()
                code, said = self.do("rollback")
                self.assertEqual((code, why in said, self.state() == was, N.mine.RECEIPT.read_text() == paper), (1, True, True, True), said)
                sql(undo)
        N.mine.RECEIPT.unlink()
        was = self.state()
        self.assertEqual((self.do("rollback")[0], self.state() == was), (1, True))      # without a receipt, nothing
        N.mine.RECEIPT.write_text(paper)
        sql(f"DROP FUNCTION {N.SIGN}")
        sql((N.WEB / "indicators.sql").read_text())                        # the same name and text, made by somebody else
        was = self.state()
        self.assertEqual((self.do("rollback")[0], self.state() == was), (1, True))
        sql(f"DROP FUNCTION {N.SIGN}")
        self.assertEqual((self.do("rollback")[0], N.mine.RECEIPT.exists()), (0, False))      # its place, without the function: it tidies up

    def test_another_server_or_database_changes_nothing(self):
        self.assertEqual(self.do()[0], 0)
        N.PAGE.write_text("the page")
        S["admin"].execute("CREATE DATABASE other TEMPLATE ready OWNER sultan_user")
        paper, was = N.mine.RECEIPT.read_text(), self.state()
        try:
            for name, socket, port in (("another", S["base2"], PORT + 1), ("other", S["base"], PORT)):
                busy = psycopg2.connect(host=socket, port=port, dbname=name, user=getpass.getuser(), application_name=f"sultan_prices_{N.mine.receipt()['installation']}")
                with mock.patch.dict(os.environ, POSTGRES_PORT=str(port), POSTGRES_DB=name), mock.patch.object(P, "SOCKETS", (socket,)):
                    code, said = self.do("rollback")
                busy.cursor().execute("SELECT 1")                          # its connections go on
                busy.close()
                self.assertEqual((code, "of another server or database" in said, N.mine.RECEIPT.read_text() == paper, N.PAGE.exists(), self.state() == was), (1, True, True, True, True), said)
        finally:
            S["admin"].execute("DROP DATABASE other WITH (FORCE)")
        self.assertEqual(self.do("rollback")[0], 0)

    def test_the_server_stops_in_the_middle(self):
        before, ask = self.state(), N.ask

        def at(after):
            def f(db, sql, *a):
                if sql != "COMMIT" or not N.mine.receipt() or N.mine.receipt()["state"] != "committing":
                    return ask(db, sql, *a)
                if after:
                    ask(db, sql)
                self.server("-m", "immediate", "stop")
                return ask(db, "SELECT 1")
            return f
        for name, patches, left in (("before the commit", dict(ask=at(False)), False), ("after it, without its answer", dict(ask=at(True)), True), ("while verifying", dict(verify=lambda db: (self.server("-m", "immediate", "stop"), ask(db, "SELECT 1"))), True)):
            with self.subTest(name):
                code, said = self.do(**patches)
                self.assertEqual((code, "something may be left" in said, "ROLLBACK_INDICATORS" in said, "NOT KNOWN" in N.LAST.read_text(), N.PAGE.exists()), (1, True, True, True, False), said)
                self.assertEqual(self.do("rollback")[0], 1)                # still stopped
                self.back()
                self.assertEqual((bool(N.found(self.db)), self.do()[0]), (left, 1))      # it does not begin on top of it
                self.assertEqual((self.do("rollback")[0], self.state() == before, N.mine.RECEIPT.exists()), (0, True, False))
        self.assertEqual((self.do()[0], self.do("rollback")[0]), (0, 0))

    def test_the_program_is_killed(self):
        before, put = self.state(), N.put
        for patches, left in ((dict(put=lambda db: (P.ask(db, "BEGIN"), P.ask(db, "CREATE FUNCTION web.price_indicators() RETURNS int LANGUAGE sql AS 'SELECT 1'"), os.kill(os.getpid(), signal.SIGKILL))), False), (dict(put=lambda db: (put(db), os.kill(os.getpid(), signal.SIGKILL))), True)):
            pid = os.fork()
            if not pid:
                try:
                    self.do(**patches)
                finally:
                    os._exit(0)
            self.assertEqual(os.waitpid(pid, 0)[1], signal.SIGKILL)
            time.sleep(0.3)
            self.assertEqual((bool(N.found(self.db)), N.PAGE.exists()), (left, False))
            self.assertEqual((self.do("rollback")[0], self.state() == before), (0, True))

    def test_the_daily_job(self):
        """It never works at once with this, and its schema, of now and with S7, runs over the function."""
        seen, take = [], N.take_away
        self.assertEqual(self.do(verify=lambda db: seen.append(self.download()) or [])[0], 0)
        self.assertEqual(self.do("rollback", take_away=lambda db: (seen.append(self.download()), take(db))[1])[0], 0)
        self.assertEqual([(w, "another update is running" in t) for w, t in seen], [(False, True)] * 2)
        self.assertTrue(self.download()[0])
        self.assertEqual(self.do()[0], 0)
        q = "SELECT md5(string_agg(x::text, '|' ORDER BY open_time)) FROM web.price_indicators('BTCUSDT', '4h', NULL, 1000) x"
        was = P.ask(self.db, q)
        for engine in (S["engine"], S["engine_s7"]):
            job = P.market.connect()
            with job, job.cursor() as c:
                c.execute((engine / "schema.sql").read_text())
            job.close()
            self.assertEqual((P.ask(self.db, q), bool(N.found(self.db))), (was, True))
        # The way back of the installation of 3 January: `market` saved, put aside and put back
        env = {**os.environ, "LC_ALL": "C.UTF-8"}
        where = ["-h", S["base"], "-p", str(PORT), "-U", getpass.getuser()]
        dump = self.folder / "market.dump"
        subprocess.run([S["bin"] / "pg_dump", *where, "-Fc", "-n", "market", "-f", dump, self.name], check=True, env=env, capture_output=True)
        P.ask(self.db, "ALTER SCHEMA market RENAME TO market_aside")
        subprocess.run([S["bin"] / "pg_restore", *where, "--single-transaction", "--exit-on-error", "-d", self.name, dump], check=True, env=env, capture_output=True)
        P.ask(self.db, "DROP SCHEMA market_aside CASCADE")
        db = P.as_web()
        for what, sql in (("measures", q), ("candles, of M-3", "SELECT count(*) FROM web.price_candles('BTCUSDT', '4h', NULL, 1000)")):      # a schema just put back has no statistics: what the web would wait
            t = time.time()
            try:
                said = f"{P.ask(db, sql) and time.time() - t:.2f} s"
            except psycopg2.errors.QueryCanceled:
                said = "more than 5 s, cut"
            print(f"      just put back, without ANALYZE, {what}: {said}", file=S["text"])
        P.ask(self.db, "ANALYZE")                                          # what autovacuum does by itself some time later
        t = time.time()
        self.assertEqual(P.ask(db, q), was)
        print(f"      after ANALYZE, measures: {time.time() - t:.2f} s", file=S["text"])
        db.close()
        self.assertEqual(self.do("rollback")[0], 0)


def main():
    """The place of test_install_prices.py, and the measures of Build calculated in it."""
    bin_, base, me = T.disposable.programs(), tempfile.mkdtemp(prefix="si", dir="/tmp"), getpass.getuser()
    run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C.UTF-8"})  # noqa: E731
    try:
        S.update(bin=bin_, base=base, base2=f"{base}/2", options=f"-k {base} -c listen_addresses=127.0.0.1 -p {PORT} -c fsync=off -c log_statement=all", picture=P.picture, text=io.StringIO())
        os.mkdir(S["base2"])
        for folder, options in ((base, S["options"]), (S["base2"], f"-k {base}/2 -c listen_addresses=127.0.0.1 -p {PORT + 1} -c fsync=off")):
            run(bin_ / "initdb", "-D", f"{folder}/pg", "-U", me, "-A", "trust", "-E", "UTF8", "--locale=C")
            Path(f"{folder}/pg/pg_hba.conf").write_text("local all all trust\nhost all all 127.0.0.1/32 scram-sha-256\n" if folder == base else "local all all trust\nhost all all 127.0.0.1/32 trust\n")
            run(bin_ / "pg_ctl", "-D", f"{folder}/pg", "-o", options, "-l", f"{folder}/log", "-w", "start")
        S["db"] = psycopg2.connect(host=base, port=PORT, dbname="postgres", user=me)
        S["db"].autocommit = True
        S["admin"] = S["db"].cursor()
        S["admin"].execute(f"CREATE ROLE sultan_user LOGIN PASSWORD '{T.JOBKEY}'")
        S["admin"].execute("CREATE DATABASE ready OWNER sultan_user")
        other = psycopg2.connect(host=S["base2"], port=PORT + 1, dbname="postgres", user=me)
        other.autocommit = True
        P.ask(other, "CREATE ROLE sultan_user LOGIN")
        P.ask(other, "CREATE DATABASE another OWNER sultan_user")
        other.close()
        S["engine"], S["engine_s7"] = T.disposable.engine_copy(tempfile.mkdtemp(), False), T.disposable.engine_copy(tempfile.mkdtemp(), True)
        for where, port, name in ((S["base2"], PORT + 1, "another"), (base, PORT, "ready")):
            db = psycopg2.connect(host=where, port=port, dbname=name, user="sultan_user")
            P.market.create(db)
            if name == "ready":
                with db, db.cursor() as q:
                    q.execute((S["engine"] / "signals.sql").read_text())
                S["candles"] = P.market.load(db, job="update")[0]
                with db, db.cursor() as q:
                    q.execute("UPDATE market.candles SET confirmed_at = now(); UPDATE market.runs SET started_at = now() - interval '5 minutes'")
                db.autocommit = True
                P.ask(db, "VACUUM ANALYZE")
                db.autocommit = False
                N.indicators.update(db)                                     # the code of Build, as it is
                db.commit()
                db.autocommit = True
                P.ask(db, "VACUUM ANALYZE")
            db.close()
        S["db"].cursor().execute("CHECKPOINT")
        open(f"{base}/log", "w").close()
        mine = [n for n in vars(Measures) if n.startswith("test_")]
        r = unittest.TextTestRunner(stream=S["text"], verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:] or mine, Measures))
        line = f"{'OK' if r.wasSuccessful() else 'FAILED'}  {r.testsRun} tests, {len(r.failures) + len(r.errors)} failed"
        marks = "\n".join(f"{N.sha(p)}  {p.name}" for p in (HERE / "install_indicators.py", HERE / "test_install_indicators.py", HERE / "install_prices.py", N.WEB / "indicators.sql", N.WEB / "prices.sql"))
        if not sys.argv[1:]:
            (HERE / "INDICATORS_TEST_RUN.txt").write_text(f"Raw output of test_install_indicators.py. Disposable server, {S['candles']:,} real public candles and the measures of Build, no signal.\n{line}\n\n{marks}\n\n{S['text'].getvalue().replace(str(N.ROOT), '<repository>')}", encoding="utf-8")
        print(line if r.wasSuccessful() else line + "\n" + S["text"].getvalue()[-9000:])
        if sys.argv[1:] and r.wasSuccessful():
            print(S["text"].getvalue())
        return int(not r.wasSuccessful())
    finally:
        for folder in (base, f"{base}/2"):
            subprocess.run([str(bin_ / "pg_ctl"), "-D", f"{folder}/pg", "-m", "immediate", "stop"], capture_output=True)
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
