"""Tests of the load against a real, disposable PostgreSQL. They never use the owner's database.

  SULTAN_TEST_DSN="host=... dbname=sultan_test user=..." python3 test_market.py

Without that variable they are skipped. The database name must contain `test`: schema market is
dropped before each test.
"""
import csv
import os
import tempfile
import unittest
from pathlib import Path

import psycopg2

import load_market as m

DSN = os.getenv("SULTAN_TEST_DSN", "")


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class Market(unittest.TestCase):
    def setUp(self):
        self.db = self.open()
        self.assertIn("test", self.db.info.dbname)
        self.sql("DROP SCHEMA IF EXISTS market CASCADE")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        saved = m.CSV, m.source.ASSETS
        self.addCleanup(lambda: (setattr(m, "CSV", saved[0]), setattr(m.source, "ASSETS", saved[1])))
        m.CSV, m.source.ASSETS = Path(tmp.name), [("AAAUSDT", "spot"), ("BBBUSDT", "perpetual")]
        for pair, _ in m.source.ASSETS:
            for tf, hours in (("4h", (0, 4, 12)), ("1d", (0,))):             # 08:00 is a hole
                self.write(pair, tf, [[f"2024-01-01 {h:02d}:00", "10", "12.50", "9", "11", "0.00000001", "7.1", "3"] for h in hours])
        m.create(self.db)

    def open(self):
        db = psycopg2.connect(DSN)
        self.addCleanup(db.close)
        return db

    def write(self, pair, tf, rows, columns=m.source.COLUMNS):
        with open(m.CSV / f"{pair}_{tf}.csv", "w", newline="") as f:
            csv.writer(f).writerows([columns, *rows])

    def sql(self, text, *values):
        with self.db, self.db.cursor() as q:
            q.execute(text, values)
            return q.fetchall() if q.description else None

    def test_load_and_repeat(self):
        self.assertEqual(m.load(self.db), (8, 8, 0))
        self.assertEqual(m.verify(self.db), (8, []))
        m.create(self.db)                                                      # the schema can be applied again
        self.assertEqual(m.load(self.db), (8, 0, 0))
        self.assertEqual(self.sql("SELECT count(*) FROM market.candle_changes"), [(0,)])
        self.assertEqual(self.sql("SELECT status, candles_new FROM market.runs ORDER BY run_id"), [("ok", 8), ("ok", 0)])

    def test_values_and_times_are_exact(self):
        m.load(self.db)
        self.sql("SET timezone = 'America/Costa_Rica'")
        self.assertEqual(self.sql("SELECT to_char(open_time AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI'), high::text, volume_base::text FROM market.candles "
                                  "WHERE pair = 'AAAUSDT' AND timeframe = '4h' ORDER BY open_time"),
                         [(f"2024-01-01 {h}:00", "12.50", "0.00000001") for h in ("00", "04", "12")])

    def test_correction_keeps_the_old_values(self):
        m.load(self.db)
        self.write("AAAUSDT", "1d", [["2024-01-01 00:00", "10", "13", "9", "11", "2", "7.1", "3"], ["2024-01-02 00:00", "10", "13", "9", "11", "2", "7.1", "3"]])
        self.assertEqual(m.load(self.db), (9, 1, 1))
        self.assertEqual(self.sql("SELECT high::text, run_id, replaced_by FROM market.candle_changes"), [("12.50", 1, 2)])
        self.assertEqual(m.verify(self.db), (9, []))

    def test_a_bad_file_saves_nothing(self):
        self.write("BBBUSDT", "1d", [["2024-01-01 00:00", "10", "9", "9", "11", "1", "1", "1"]])    # high below close
        with self.assertRaises(psycopg2.errors.CheckViolation):
            m.load(self.db)
        self.assertEqual(self.sql("SELECT count(*) FROM market.candles"), [(0,)])
        self.assertEqual(self.sql("SELECT status FROM market.runs"), [("failed",)])
        self.write("BBBUSDT", "1d", [], columns=("a", "b"))
        with self.assertRaisesRegex(psycopg2.Error, "unexpected columns"):
            m.load(self.db)
        self.write("BBBUSDT", "1d", [["2024-01-01 00:00", "10", "12", "9", "11", "1", "1", "1"]])
        self.assertEqual(m.load(self.db), (8, 8, 0))                          # and the next run recovers

    def test_verify_sees_a_changed_or_missing_row(self):
        m.load(self.db)
        self.sql("UPDATE market.candles SET close = 11.0000001 WHERE pair = 'AAAUSDT' AND timeframe = '1d'")
        self.sql("DELETE FROM market.candles WHERE pair = 'BBBUSDT' AND timeframe = '1d'")
        self.assertEqual(len(m.verify(self.db)[1]), 2)

    def test_one_writer_at_a_time_and_interrupted_runs(self):
        other = self.open()
        with other, other.cursor() as q:
            q.execute("SELECT pg_advisory_lock(%s)", (m.LOCK,))
        with self.assertRaises(SystemExit):
            m.load(self.db)
        other.close()
        self.sql("INSERT INTO market.runs (job) VALUES ('cut short')")
        m.load(self.db)
        self.assertEqual(self.sql("SELECT status, message FROM market.runs WHERE job = 'cut short'"), [("failed", "interrupted")])

    def test_coverage(self):
        m.load(self.db)
        self.sql("INSERT INTO market.candles SELECT pair, market, timeframe, date_trunc('day', now(), 'UTC') - interval '1 day', "
                 "open, high, low, close, volume_base, volume_usdt, trades, run_id FROM market.candles WHERE pair = 'AAAUSDT' AND timeframe = '1d'")
        got = {(p, tf): (n, behind, ok) for p, tf, n, behind, ok in
               self.sql("SELECT pair, timeframe, candles, candles_behind, up_to_date FROM market.coverage")}
        self.assertEqual(got["AAAUSDT", "1d"], (2, 0, True))
        self.assertGreater(got["BBBUSDT", "1d"][1], 700)
        self.assertFalse(got["BBBUSDT", "1d"][2])

    def test_removed_asset_keeps_its_candles(self):
        m.load(self.db)
        m.source.ASSETS = m.source.ASSETS[:1]
        m.load(self.db)
        self.assertEqual(self.sql("SELECT DISTINCT pair FROM market.coverage"), [("AAAUSDT",)])
        self.assertEqual(self.sql("SELECT count(*) FROM market.candles"), [(8,)])

    def test_no_permission_is_explained(self):
        self.sql("DROP SCHEMA market CASCADE")
        self.sql(f"REVOKE CREATE ON DATABASE {self.db.info.dbname} FROM sultan_user")   # a role the test server must have
        self.sql("SET ROLE sultan_user")
        with self.assertRaises(SystemExit) as stop:
            m.create(self.db)
        self.assertIn("GRANT CREATE ON DATABASE", str(stop.exception))
        self.sql("RESET ROLE")


if __name__ == "__main__":
    unittest.main()
