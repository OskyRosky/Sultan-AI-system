"""The daily job with the follow-up as its last step: a simulated Binance and a disposable PostgreSQL. block_tests.py runs it on a copy of the engine with its two patches."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import psycopg2

import update_market as u
from test_market import DSN
from test_update import Update

sys.path.append(str(Path(__file__).resolve().parents[2] / "06 Evaluation"))
import store  # noqa: E402

TABLES = ("candles", "structure", "signals", "signal_events", "indicators")


class Integration(Update):
    def setUp(self):
        super().setUp()
        self.sql("DROP SCHEMA IF EXISTS evaluation CASCADE")            # and all the tests of the daily job are repeated with the new step
        db = psycopg2.connect(DSN)
        store.create(db)
        db.close()
        self.lines = []
        p = mock.patch.object(u, "say", self.lines.append)
        p.start()
        self.addCleanup(p.stop)

    def picture(self):
        return [self.sql(f"SELECT count(*), md5(string_agg(x::text, '|' ORDER BY x::text)) FROM market.{t} x") for t in TABLES]

    def test_it_is_the_last_step_and_changes_nothing_of_the_others(self):
        self.assertEqual(u.main(), 0)
        before = self.picture()
        self.assertEqual(u.main(), 0)
        self.assertEqual(self.picture(), before)
        said = [x for x in self.lines if x.startswith(("signals:", "follow-up:", "RESULT"))]
        self.assertEqual([x.split(":")[0] for x in said], ["signals", "follow-up", "RESULT"] * 2)
        self.assertEqual(said[1], "follow-up: 0 changes")
        self.assertEqual(self.notices, [])

    def test_a_failure_of_it_is_noticed_and_stays_there(self):
        """Without its schema, and with its file broken: candles and signals are the same, and their run stays good."""
        u.main()
        before = self.picture()
        self.sql("DROP SCHEMA evaluation CASCADE")
        self.assertEqual(u.main(), 1)
        self.assertIn("PROBLEM: follow-up: UndefinedTable", self.lines)
        with mock.patch.dict(sys.modules, followup=None):
            self.assertEqual(u.main(), 1)
        self.assertIn("PROBLEM: follow-up: ModuleNotFoundError", self.lines)
        self.assertEqual(self.picture(), before)
        self.assertEqual({r[0] for r in self.sql("SELECT status FROM market.runs")}, {"ok"})
        self.assertEqual(len(self.notices), 2)


del Update
if __name__ == "__main__":
    unittest.main()
