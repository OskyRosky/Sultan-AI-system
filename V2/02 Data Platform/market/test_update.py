"""Tests of the automatic download: simulated Binance, disposable PostgreSQL (see test_market.py)."""
import plistlib
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path

import psycopg2

import confirm
import install_job
import load_market as m
import update_market as u
from test_market import DSN

sys.path.insert(0, str(Path(m.source.__file__).parent))
import test_candles as t  # noqa: E402

k, c, net = m.source, m.source.c, m.source.net


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class Update(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for obj, name, value in ((c, "RAW", root / "raw"), (k, "RAW", root / "raw"), (k, "CURATED", root / "csv"), (m, "CSV", root / "csv"),
                                 (k, "ASSETS", [("AAAUSDT", "spot"), ("BBBUSDT", "perpetual")]), (net, "fetch", None), (t, "START", 0), (t, "NOW", 0),
                                 (t, "HOLE", 0), (u, "PAUSE", 0), (confirm, "WAIT", 0), (u, "notify", None), (m, "connect", None), (time, "time", None)):
            self.addCleanup(setattr, obj, name, getattr(obj, name))
            if value is not None:
                setattr(obj, name, value)
        self.real, self.shift = time.time, 0.0
        time.time = lambda: self.real() + self.shift
        t.START = (int(self.real() * 1000) // t.D - 40) * t.D
        self.notices = []
        u.notify = self.notices.append
        self.binance = t.Fake()
        net.fetch = self.fetch
        self.down = lambda url: False
        m.connect = lambda: psycopg2.connect(DSN)
        self.sql("DROP SCHEMA IF EXISTS market CASCADE")

    def fetch(self, url, path, key=None):
        t.NOW = int(time.time() * 1000)
        return (0, 7) if self.down(url) else self.binance(url, path)

    def sql(self, text):
        db = psycopg2.connect(DSN)
        try:
            with db, db.cursor() as q:
                self.assertIn("test", db.info.dbname)
                q.execute(text)
                return q.fetchall() if q.description else None
        finally:
            db.close()

    def runs(self):
        return self.sql("SELECT status, candles_new FROM market.runs WHERE job = 'update' ORDER BY run_id")

    def test_first_run_then_nothing_new(self):
        self.assertEqual((u.main(), u.main()), (0, 0))
        self.assertEqual([s for s, _ in self.runs()], ["ok", "ok"])
        self.assertGreater(self.runs()[0][1], 500)
        self.assertEqual(self.runs()[1][1], 0)
        self.assertEqual(self.notices, [])

    def test_missed_runs_are_recovered(self):
        self.shift = -10 * 86400                                            # the last good run was ten days ago
        u.main()
        self.shift = 0
        self.assertEqual(self.sql("SELECT bool_or(up_to_date) FROM market.coverage"), [(False,)])
        self.assertEqual(u.main(), 0)
        self.assertEqual(self.runs()[1], ("ok", 2 * (10 * 6 + 10)))
        self.assertEqual(self.sql("SELECT bool_and(up_to_date) FROM market.coverage"), [(True,)])

    def test_no_network_is_a_failure_and_the_next_run_repairs_it(self):
        self.shift = -2 * 86400
        u.main()
        self.shift, self.down = 0, lambda url: True
        self.notices.clear()                                                # the simulated old run was late by today's clock
        self.assertEqual(u.main(), 1)
        self.assertEqual(self.runs()[1], ("failed", 0))
        self.assertEqual(len(self.notices), 1)
        self.down = lambda url: False
        self.assertEqual(u.main(), 0)
        self.assertEqual(self.runs()[2], ("ok", 2 * (2 * 6 + 2)))

    def test_one_asset_down_does_not_stop_the_other(self):
        self.shift = -2 * 86400
        u.main()
        self.shift, self.down = 0, lambda url: "BBB" in url
        self.assertEqual(u.main(), 1)
        self.assertEqual(self.sql("SELECT pair, bool_and(up_to_date) FROM market.coverage GROUP BY pair ORDER BY pair"), [("AAAUSDT", True), ("BBBUSDT", False)])
        self.assertIn("BBBUSDT", self.sql("SELECT message FROM market.runs WHERE job = 'update' ORDER BY run_id DESC LIMIT 1")[0][0])

    def test_short_network_failure_is_retried(self):
        calls = []
        self.down = lambda url: calls.append(url) or len(calls) <= 2
        self.assertEqual(u.main(), 0)

    def test_frozen_source_is_noticed(self):
        self.binance = lambda url, path, key=None, real=t.Fake(): (setattr(t, "NOW", t.NOW - 3 * t.D), real(url, path))[1]
        self.assertEqual(u.main(), 1)                                       # Binance answers, but with old data
        self.assertTrue(re.search("behind", self.sql("SELECT message FROM market.runs")[0][0]))

    def test_database_down_is_noticed(self):
        m.connect = lambda: psycopg2.connect(DSN + " port=1")
        self.assertEqual(u.main(), 1)
        self.assertEqual(len(self.notices), 1)

    def test_every_candle_becomes_final(self):
        u.main()
        self.assertEqual(self.sql("SELECT bool_and(final = candles) FROM market.coverage"), [(True,)])
        self.assertEqual(list(c.RAW.rglob("confirm-*")), [])
        first = self.sql("SELECT min(confirmed_at), max(confirmed_at) FROM market.candles")
        u.main()
        self.assertEqual(self.sql("SELECT min(confirmed_at), max(confirmed_at) FROM market.candles"), first)

    def test_second_read_waits(self):
        confirm.WAIT, slept, sleep = 60, [], time.sleep
        time.sleep = slept.append
        try:
            u.main()
        finally:
            time.sleep = sleep
        self.assertTrue(50 < max(slept) <= 60, slept)     # the short ones belong to subprocess

    def test_a_correction_is_seen_recorded_and_confirmed_later(self):
        self.shift = -2 * 86400
        u.main()
        self.shift = 0
        plain, new = t.candle, {"on": False}
        self.addCleanup(setattr, t, "candle", plain)
        t.candle = lambda at, step, price="10": plain(at, step, "9.5" if new["on"] and at == self.last else price)
        real = net.fetch
        self.last = c.ms(c.utc((int(self.real() * 1000)) // t.D * t.D - t.D)[:10])   # the newest daily candle

        def fetch(url, path, key=None):
            new["on"] = new["on"] or "confirm-" in str(path)                 # Binance corrects it after the first read
            return real(url, path, key)
        net.fetch = fetch
        self.assertEqual(u.main(), 1)
        self.assertIn("changed between two reads", self.sql("SELECT message FROM market.runs WHERE job = 'update' ORDER BY run_id DESC LIMIT 1")[0][0])
        self.assertGreater(self.sql("SELECT count(*) FROM market.candles WHERE confirmed_at IS NULL")[0][0], 0)
        self.assertEqual(self.sql("SELECT DISTINCT state FROM market.candle_states ORDER BY 1"), [("disputed",), ("final",)])
        self.assertEqual(u.main(), 0)
        self.assertGreater(self.sql("SELECT count(*) FROM market.candle_changes WHERE open::text = '10'")[0][0], 0)
        self.assertEqual(self.sql("SELECT count(*) FROM market.candles WHERE confirmed_at IS NULL"), [(0,)])
        self.assertEqual(self.sql("SELECT DISTINCT state FROM market.candle_states"), [("final",)])

    def test_nothing_is_calculated_before_the_second_read(self):
        order, real = [], (confirm.confirm, u.indicators.update, u.structure.update)
        self.addCleanup(lambda: (setattr(confirm, "confirm", real[0]), setattr(u.indicators, "update", real[1]), setattr(u.structure, "update", real[2])))
        confirm.confirm = lambda db: (order.append("second read"), real[0](db))[1]
        u.indicators.update = lambda db: (order.append("indicators"), real[1](db))[1]
        u.structure.update = lambda db: (order.append("structure"), real[2](db))[1]
        self.assertEqual(u.main(), 0)
        self.assertEqual(order, ["second read", "indicators", "structure"])

    def test_second_read_fails_and_the_next_run_repairs_it(self):
        self.shift = -2 * 86400
        u.main()
        final = "SELECT pair, timeframe, max(open_time) FROM market.structure_final GROUP BY 1, 2 ORDER BY 1, 2"
        before = self.sql(final)
        self.shift, self.down = 0, lambda url: False
        real = net.fetch
        net.fetch = lambda url, path, key=None: (0, 7) if "confirm-" in str(path) else real(url, path)
        self.assertEqual(u.main(), 1)
        self.assertEqual(self.sql(final), before)                            # the new candles are saved and not used
        self.assertEqual(self.sql("SELECT sum(candles_waiting) FROM market.reading"), [(2 * (2 * 6 + 2),)])
        self.assertIn("not confirmed", " ".join(self.notices + [self.sql("SELECT message FROM market.runs WHERE job = 'update' ORDER BY run_id DESC LIMIT 1")[0][0]]))
        net.fetch = real
        self.assertEqual(u.main(), 0)
        self.assertEqual(self.sql("SELECT sum(candles_waiting) FROM market.reading"), [(0,)])
        self.assertNotEqual(self.sql(final), before)

    def test_a_fault_of_the_signals_stays_theirs(self):
        import signals
        self.assertEqual(u.main(), 0)
        self.assertEqual(self.sql("SELECT s.status, u.job, u.status FROM market.runs s JOIN market.runs u ON u.run_id = s.for_run WHERE s.job = 'signals'"), [("ok", "update", "ok")])
        self.addCleanup(setattr, signals, "update", signals.update)
        signals.update = lambda *_: 1 / 0
        data = ("SELECT count(*), min(confirmed_at), max(confirmed_at), max(saved_at) FROM market.candles", "SELECT count(*), max(calculated_at) FROM market.structure")
        before = [self.sql(x) for x in data]
        self.assertEqual(u.main(), 1)
        self.assertEqual([self.sql(x) for x in data], before)
        self.assertEqual(self.sql("SELECT job, status FROM market.runs ORDER BY run_id DESC LIMIT 2"), [("signals", "failed"), ("update", "ok")])
        self.assertIn("ZeroDivisionError", self.notices[-1])

    def test_schedule(self):
        p = plistlib.loads(plistlib.dumps(install_job.plist()))
        self.assertEqual([(x["Hour"], x["Minute"]) for x in p["StartCalendarInterval"]], [(7, 10), (9, 30), (10, 10), (14, 10), (18, 10)])
        self.assertTrue(p["RunAtLoad"])
        self.assertTrue(Path(p["ProgramArguments"][-1]).is_file())


if __name__ == "__main__":
    unittest.main()
