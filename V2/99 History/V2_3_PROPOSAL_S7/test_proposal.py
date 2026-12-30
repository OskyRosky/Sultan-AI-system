"""The findings of Codex on criterion 7, round 17, and on criterion 15, round 18. They fail with version 2 of signals.py and pass with the patch. Only block_tests.py runs them, on a copy."""
import hashlib
import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import psycopg2

import load_market as m
import signals as G
import update_market as u
from test_market import DSN
from test_signals import MONDAY, H, Record as Base, reaction


NEW = "SELECT to_regproc('market.note_validity') IS NOT NULL"


class Proposal(Base):
    def test_a_first_signal_after_a_correction_without_its_second_read(self):
        self.data(reaction(0))
        self.update()
        later = MONDAY + 28 * H                                             # corrected, and without its second read: it is calculated only up to the one before
        self.sql("UPDATE market.candles SET confirmed_at = NULL WHERE timeframe = '4h' AND open_time = %s", later)
        self.sql("DELETE FROM market.structure WHERE timeframe = '4h' AND open_time >= %s", later)
        self.sql("UPDATE market.calculations SET through = %s WHERE timeframe = '4h' AND result = 'structure'", later - 4 * H)
        self.assertEqual(self.update()[1], [])
        self.assertEqual(self.sql("SELECT through FROM market.calculations WHERE timeframe = '4h' AND result = 'signals'")[0][0], later - 4 * H)
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
        self.sql("INSERT INTO market.structure (pair, market, timeframe, open_time, formulas, enough_history, condition, condition_after) "
                 "SELECT pair, market, timeframe, open_time, 1, TRUE, 'ranging', 'rising' FROM market.candles WHERE timeframe = '4h' ON CONFLICT DO NOTHING")
        self.data(reaction(0), reaction(124))                               # its candle had been treated in the first run, and gave nothing
        self.update()
        self.assertEqual([G.AFTER in self.now("warnings")[k] for k in (0, 124)], [False, True])
        last = max(self.sql("SELECT open_time FROM market.candles WHERE timeframe = '4h'"))[0]
        self.sql("INSERT INTO market.candles SELECT (jsonb_populate_record(c, jsonb_build_object('open_time', c.open_time + interval '4 hours'))).* FROM market.candles c WHERE timeframe = '4h' AND open_time = %s", last)
        self.sql("INSERT INTO market.structure SELECT (jsonb_populate_record(c, jsonb_build_object('open_time', c.open_time + interval '4 hours'))).* FROM market.structure c WHERE timeframe = '4h' AND open_time = %s", last)
        new = int((last + 8 * H - MONDAY) / H)
        self.data(reaction(0), reaction(124), reaction(new, "bearish"))     # and one on a candle that nobody had treated has no such warning
        self.update()
        self.assertEqual(G.AFTER in self.now("warnings")[new], False)

    def correct(self, *moments, tf="4h"):
        """Another load, where Binance gives other values for these candles."""
        run = self.sql("INSERT INTO market.runs (job) VALUES ('test') RETURNING run_id")[0][0]
        with self.db:
            return m.save(self.db, run, [("AAAUSDT", "spot", tf, [(t, 100, 111, 90, 100, 10, 60000000, 1) for t in moments])])[2]

    def picture(self, source="market.signals_today"):
        return self.sql(f"SELECT * FROM {source} ORDER BY signal_id")

    def test_what_was_seen_between_two_corrections(self):
        self.data(reaction(0), reaction(124))
        self.update()
        seen = [(self.moment(), self.picture())]
        for candles, tf, states in (([MONDAY + 20 * H, MONDAY + 24 * H], "4h", ("issued", "not verified now")), ([MONDAY - 9 * 24 * H], "1d", ("issued", "not verified now")), ([MONDAY - 8 * H], "4h", ("not verified now",) * 2)):
            self.assertEqual(self.correct(*candles, tf=tf), len(candles))       # each one before the signals are calculated again
            self.assertEqual(tuple(self.now().values()), states)
            seen.append((self.moment(), self.picture()))
        self.assertEqual(len({str(p) for _, p in seen}), 4)
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
        self.data(reaction(0), reaction(124))
        self.update()
        seen.append((self.moment(), self.picture()))
        self.assertEqual([p == self.picture(t) for t, p in seen], [True] * 5)
        self.assertEqual(self.update()[0], {})

    def test_a_fault_there_does_not_stop_the_candles_and_is_recovered(self):
        """Codex's: in three loads nothing can be written of the validity, in any table, and what was shown after each one is known in the end."""
        self.data(reaction(0), reaction(124))
        self.update()
        for t in ("signal_validity", "corrections_noted"):
            self.sql(f"ALTER TABLE market.{t} ADD CONSTRAINT broken CHECK (run_id < 0) NOT VALID")
        seen = []
        for candles, tf in (([MONDAY + 20 * H, MONDAY + 24 * H], "4h"), ([MONDAY - 9 * 24 * H], "1d"), ([MONDAY - 8 * H], "4h")):
            self.assertEqual(self.correct(*candles, tf=tf), len(candles))
            seen.append((self.moment(), self.picture()))
        self.assertEqual((self.sql("SELECT count(*) FROM market.candle_changes"), self.sql("SELECT count(*) FROM market.corrections_noted")), ([(4,)], [(0,)]))
        for t in ("signal_validity", "corrections_noted"):
            self.sql(f"ALTER TABLE market.{t} DROP CONSTRAINT broken")
        self.recovered(seen)

    def recovered(self, seen):
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
        self.data(reaction(0), reaction(124))
        self.update()
        seen.append((self.moment(), self.picture()))
        self.assertEqual(len({str(p) for _, p in seen}), len(seen))
        self.assertEqual([p == self.picture(t) for t, p in seen], [True] * len(seen))
        self.assertEqual(self.sql("SELECT count(DISTINCT replaced_by) FROM market.candle_changes"), self.sql("SELECT count(*) FROM market.corrections_noted"))
        self.assertEqual(self.update()[0], {})
        self.assertEqual([p == self.picture(t) for t, p in seen], [True] * len(seen))

    def test_the_change_fails_the_first_time_and_a_candle_is_corrected(self):
        """Codex's: version 2, the step that puts the new SQL there fails, and the load that follows corrects a candle without any trigger."""
        self.version_2()
        with mock.patch.object(G, "create", side_effect=psycopg2.OperationalError("locked")):
            self.assertEqual(u.signals_ready(self.db), ["signals: OperationalError: locked"])
        self.assertEqual((self.correct(MONDAY + 24 * H), self.sql(NEW)), (1, [(False,)]))
        seen = [(self.moment(), self.picture())]
        self.assertEqual((u.signals_ready(self.db), self.sql(NEW)), ([], [(True,)]))
        self.recovered(seen)

    def test_a_correction_of_before_that_was_calculated_with_is_not_told_again(self):
        former = self.version_2()
        self.correct(MONDAY + 24 * H)
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
        self.data(reaction(0), reaction(124))
        former.update(self.db, self.sql("INSERT INTO market.runs (job) VALUES ('test') RETURNING run_id")[0][0])
        self.db.commit()
        good = self.moment(), self.picture()
        G.create(self.db)
        self.update()
        self.assertEqual((self.picture(good[0]), self.picture()), (good[1], good[1]))

    def test_the_second_read_of_what_was_replaced_is_kept_and_each_origin_is_apart(self):
        self.data(reaction(0), reaction(124))
        self.update()
        read = self.sql("SELECT confirmed_at FROM market.candles WHERE timeframe = '4h' AND open_time = %s", MONDAY + 24 * H)
        self.correct(MONDAY + 24 * H)
        self.assertEqual(self.sql("SELECT confirmed_at FROM market.candle_changes"), read)
        doubt = "SELECT signals_in_doubt, live_in_doubt, historical_in_doubt FROM market.signals_now WHERE timeframe = '4h'"
        self.assertEqual(self.sql(doubt), [(1, 0, 1)])
        self.sql("ALTER TABLE market.signals DISABLE TRIGGER only_add; UPDATE market.signals SET origin = 'live' WHERE open_time < %s; ALTER TABLE market.signals ENABLE TRIGGER only_add", MONDAY + 4 * H)
        self.correct(MONDAY - 8 * H)
        self.assertEqual(self.sql(doubt), [(2, 1, 1)])

    def version_2(self):
        """The database as the version in use leaves it, with two signals. Returns its signals.py."""
        folder = Path(G.__file__).parent
        spec = importlib.util.spec_from_loader("signals_v2", importlib.machinery.SourceFileLoader("signals_v2", str(folder / "signals.py.v2")))
        former = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(former)
        self.assertEqual((former.VERSION, G.VERSION), (2, 3))

        def create(db):
            text = (folder / "signals.sql.v2").read_text()
            with db, db.cursor() as q:
                q.execute(text)
                q.execute("COMMENT ON VIEW market.signals_now IS %s", ("signals.sql " + hashlib.sha256(text.encode()).hexdigest(),))
        with mock.patch.object(G, "create", create):
            self.setUp()
        self.data(reaction(0), reaction(124))
        former.update(self.db, self.run_id)
        self.assertEqual((self.sql(NEW), list(self.now().values())), ([(False,)], ["issued", "issued"]))
        self.db.commit()
        return former

    def test_on_the_database_of_the_version_in_use(self):
        """Codex's: the first load after the change comes before the signals are calculated. The job puts the new SQL there before it loads."""
        self.version_2()
        seen = [(self.moment(), self.picture())]

        def load(db):
            seen.append((self.correct(MONDAY + 24 * H), self.moment(), self.picture()))
            return self.run_id, []
        with mock.patch.object(u, "update", load), mock.patch.object(u, "signals_step", lambda run: []), mock.patch.object(u, "notify"), mock.patch.object(u, "say"), \
                mock.patch.object(m, "connect", lambda: psycopg2.connect(DSN)), tempfile.TemporaryDirectory() as raw, mock.patch.object(u.source, "RAW", Path(raw)):
            self.assertEqual(u.main(), 0)
        (corrected, moment, picture), (before, first) = seen[1], seen[0]
        self.assertEqual((corrected, self.sql(NEW), self.correct(MONDAY - 8 * H)), (1, [(True,)], 1))      # and another correction, before any calculation
        self.assertEqual((picture == first, self.picture() == picture), (False, False))
        self.assertEqual((self.picture(before), self.picture(moment), self.picture(self.moment())), (first, picture, self.picture()))


for name in [n for n in dir(Base) if n.startswith("test_")]:                # those of the engine are run apart
    setattr(Proposal, name, None)
del Base

if __name__ == "__main__":
    unittest.main()
