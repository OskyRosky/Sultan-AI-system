"""structure.py against the frozen reference of rule 1.0, against hand-made charts and against the future.

The first class needs no database. The second needs a disposable one (see test_market.py).
"""
import sys
import unittest

import numpy as np
import pandas as pd

import check_structure as K
import structure as S
import verify_structure
from test_indicators import D2, Stored as Base, walk
from test_market import DSN

sys.path.insert(0, str(D2))
import diagnostic_d2_signal_rules as R  # noqa: E402

sys.path.remove(str(D2))
WORDS = {"alza": "rising", "baja": "falling", "lateral": "ranging", "indeterminada": "indeterminate", None: None}


def dated(d):
    return d.assign(t=pd.date_range("2024-01-01", periods=len(d), freq="4h", tz="UTC"))


class Rule(unittest.TestCase):
    def against_reference(self, d):
        x, s = S.calculate(d, "4h", warm_up=True), R.Series(d.assign(timestamp=d.t))
        state = R.structure(s, R.CORRECTED)[:-1]
        self.assertEqual(list(x.condition), [WORDS[r["state"]] for r in state])
        self.assertEqual(list(x.broken_level), [r["pending"]["level"] if r["pending"] else None for r in state])
        self.assertEqual(list(x.broken_since), [d.t[r["pending"]["at"]] if r["pending"] else None for r in state])
        for side, name, all_pivots in (("alcista", "support", s.lows), ("bajista", "resistance", s.highs)):
            for t in range(S.HISTORY, len(d)):
                known = [[i for i in p if i + 3 < t] for p in (s.lows, s.highs)]
                zone = R.zones(s, side, [i for i in all_pivots if i + 3 < t], t, R.CORRECTED) if min(map(len, known)) >= 2 else []
                expected = (zone[0]["lo"], zone[0]["hi"], len(zone[0]["group"]), len(zone[0]["touches"])) if zone else (None,) * 4
                self.assertEqual(tuple(x[f"{name}_{k}"][t] for k in ("low", "high", "pivots", "touches")), expected, (side, t))
        reactions = {(r["t"], r["side"]): (r["high"], r["distance"]) for r in R.reactions(s, R.CORRECTED)}
        mine = {(t, side): (x[f"{name}_reaction"][t] == "high volume", x[f"{name}_distance"][t])
                for side, name in (("alcista", "support"), ("bajista", "resistance")) for t in range(len(d)) if x[f"{name}_reaction"][t]}
        self.assertEqual(mine, reactions)
        self.assertEqual(K.differences(d, x)[0].total() if hasattr(K.Counter, "total") else sum(K.differences(d, x)[0].values()), 0)
        return x, len(mine)

    def test_random_charts(self):
        total = 0
        for seed in range(4):
            x, n = self.against_reference(dated(walk(900, seed=seed)))
            total += n
        self.assertEqual(set(x.condition), {"rising", "falling", "ranging", "indeterminate", None})
        self.assertGreater(total, 30)

    def test_charts_of_the_rule_and_their_mirror(self):
        for mirror in (False, True):
            for ratio, word in ((1.8, "high volume"), (1.1, "ordinary volume")):
                d = R.synthetic(ratio, mirror=mirror).d
                x, _ = self.against_reference(dated(d[["open", "high", "low", "close", "volume"]].reset_index(drop=True)))
                self.assertEqual(x["resistance_reaction" if mirror else "support_reaction"][R.SIGNAL], word)

    def test_no_value_uses_a_later_candle(self):
        d = dated(walk(700, seed=3))
        whole = S.calculate(d, "4h")
        for n in (2, 40, 151, 152, 300, 455, 699):
            pd.testing.assert_frame_equal(S.calculate(d.iloc[:n], "4h"), whole.iloc[:n])

    def test_flat_chart_says_nothing(self):
        d = dated(pd.DataFrame(1.0, index=range(300), columns=["open", "high", "low", "close", "volume"]))
        x = S.calculate(d, "4h")
        self.assertTrue(x.drop(columns="enough_history").isna().all().all())  # no range, so no ATR to measure with
        self.assertEqual(x.enough_history.sum(), 150)

    def test_nothing_is_given_before_150_candles_but_the_trend_is_remembered(self):
        remembered = 0
        for seed in range(6):
            d = dated(walk(400, seed=seed))
            x, early = S.calculate(d, "4h"), S.calculate(d, "4h", warm_up=True)
            self.assertEqual(list(x.enough_history), [False] * 150 + [True] * 250)
            self.assertTrue(x.iloc[:150].drop(columns="enough_history").isna().all().all())
            self.assertGreater(early.condition.iloc[:150].notna().sum(), 50)
            pd.testing.assert_frame_equal(x.iloc[150:], early.iloc[150:])
            since = x.broken_since[150]
            remembered += since is not None and since < d.t[150]
        self.assertGreater(remembered, 0)                                    # a break from before candle 150 still counts

    def test_the_test_of_later_candles_catches_deliberate_leaks(self):
        d = dated(walk(420, seed=2))
        d["t"] = pd.date_range("2024-01-01", periods=len(d), freq="D", tz="UTC")
        right = lambda q: S.calculate(q, "1d")  # noqa: E731
        self.assertEqual(K.moved(right, d, 0), 0)                            # every candle, once the last one known
        self.assertTrue(all(K.moments(d, 150)[k] for k in ("pivots", "breaks", "recoveries")))

        def hidden(q):                                                       # the auditor's case: only inside each quarter
            x, after = right(q), q.t.shift(-1)
            x["condition"] = x.condition.where(~((after.dt.quarter == q.t.dt.quarter) & (q.close.shift(-1) > q.close)), "rising")
            return x
        whole = hidden(d)
        quarters = [int((d.t < c).sum()) for c in pd.to_datetime(["2024-04-01", "2024-07-01", "2024-10-01", "2025-01-01"], utc=True)]
        self.assertTrue(all(hidden(d.iloc[:n]).equals(whole.iloc[:n]) for n in quarters))   # the first test does not see it
        self.assertGreater(K.moved(hidden, d, 150), 0)

        real = S.indicators.calculate
        self.addCleanup(setattr, S.indicators, "calculate", real)
        # A pivot confirmed by the next candle (known at the close, it is used one later: hence 2), and tomorrow's volume
        for column, ahead in (("pivot_low_known", 2), ("volume_prev_ratio_20", 1)):
            S.indicators.calculate = lambda q, tf: real(q, tf).assign(**{column: real(q, tf)[column].shift(-ahead)})
            self.assertGreater(sum(K.moved(right, dated(walk(420, seed=k)), 150) for k in (2, 3)), 0, column)

    def test_seven_days_in_a_row(self):
        d = pd.DataFrame(dict(open_time_utc=[f"2026-12-{n:02d} 00:00" for n in range(15, 28)], volume_usdt=[float(n) for n in range(15, 28)]))
        self.assertEqual(K.week(d), 23.0)                                    # 20 to 26, not the candle of the 27th
        self.assertIsNone(K.week(d.drop(index=8)))                           # the 23rd is missing: no older day replaces it


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class Tables(Base):
    """Repeats the database tests of the indicators, and adds these."""

    def setUp(self):
        self.addCleanup(setattr, S, "RULE", S.RULE)
        super().setUp()

    def test_structure_is_stored_and_kept_up_to_date(self):
        d = walk(400, seed=1)
        self.put("AAAUSDT", "4h", d)
        self.load()
        self.assertEqual((S.update(self.db), S.update(self.db)), (400 + 360, 0))
        names = ", ".join(S.NAMES)

        def stored():
            return pd.DataFrame(self.sql(f"SELECT {names} FROM market.structure WHERE pair = 'AAAUSDT' AND timeframe = '4h' ORDER BY open_time"),
                                columns=S.NAMES, dtype=object)

        def same(d):
            x, got = S.calculate(dated(d), "4h"), stored()
            for name in S.NAMES:
                self.assertEqual([None if v != v else v for v in got[name]], list(x[name]), name)
        same(d)
        d = walk(401, seed=1)
        d.loc[350, "low"] *= 0.9                                             # a corrected candle, and a new one
        self.put("AAAUSDT", "4h", d)
        self.load()
        self.assertEqual(S.missing(self.db), ["AAAUSDT 4h: structure not up to date"])
        self.assertGreater(S.update(self.db), 1)
        self.assertEqual(S.missing(self.db), [])
        same(d)
        self.assertEqual(self.sql("SELECT count(*) FROM market.reading"), [(4,)])
        candles, rows, wrong, kinds, incomplete = verify_structure.verify(self.db)
        self.assertEqual((candles, rows, wrong, incomplete), (761, 761, {}, 0))
        self.assertGreater(sum(kinds.values()), 0)
        self.sql("UPDATE market.structure SET volume_ratio = volume_ratio + 1 WHERE volume_ratio IS NOT NULL")
        self.assertEqual(verify_structure.verify(self.db)[2], {"volume_ratio": len(self.sql("SELECT 1 FROM market.structure WHERE volume_ratio IS NOT NULL"))})
        S.RULE += 1
        self.assertEqual(S.update(self.db), 761)
        self.assertEqual(verify_structure.verify(self.db)[2], {})

    def shown(self, view="structure_final"):
        return self.sql(f"SELECT count(*), max(open_time)::text FROM market.{view} WHERE pair = 'AAAUSDT' AND timeframe = '4h'")[0]

    def ready(self, d=None):
        self.sql("SET timezone = 'UTC'")
        self.put("AAAUSDT", "4h", walk(400, seed=1) if d is None else d)
        self.load()
        S.indicators.update(self.db), S.update(self.db)
        self.assertEqual(self.shown()[0], 400)

    def test_a_new_candle_waits_for_its_second_read(self):
        d = walk(402, seed=1)
        self.ready(d.iloc[:400])
        before = self.shown()
        self.put("AAAUSDT", "4h", d)
        self.load(confirm=False)
        self.assertEqual((S.indicators.update(self.db), S.update(self.db)), (0, 0))   # nothing new to calculate with
        self.assertEqual(self.shown(), before)
        self.assertEqual(self.sql("SELECT candles_waiting, open_time::text FROM market.reading WHERE pair = 'AAAUSDT' AND timeframe = '4h'"), [(2, before[1])])
        self.assertEqual(S.missing(self.db), ["AAAUSDT 4h: 2 candles not confirmed, not used for structure"])
        # Only the second of the two is confirmed: it still rests on the first
        self.sql("UPDATE market.candles SET confirmed_at = now() WHERE open_time = (SELECT max(open_time) FROM market.candles WHERE timeframe = '4h')")
        self.assertEqual((S.update(self.db), self.shown()), (0, before))
        self.sql("UPDATE market.candles SET confirmed_at = now() WHERE confirmed_at IS NULL")
        self.assertEqual((S.update(self.db), self.shown()[0]), (2, 402))
        self.assertEqual(verify_structure.verify(self.db)[2], {})

    def test_a_correction_hides_the_series_until_it_is_confirmed_and_calculated_again(self):
        self.ready()
        d = walk(400, seed=1)
        d.loc[300, "low"] *= 0.9
        self.put("AAAUSDT", "4h", d)
        self.load(confirm=False)
        for view in ("structure_final", "indicators_final"):
            self.assertEqual(self.shown(view), (0, None))                    # at once, before anything is calculated
        reading = "SELECT condition, close, open_time FROM market.reading WHERE pair = 'AAAUSDT' AND timeframe = '4h'"
        self.assertEqual(self.sql(reading), [(None, None, None)])
        self.assertIn("row with a candle not confirmed", verify_structure.verify(self.db)[2])
        S.update(self.db)
        self.assertEqual(self.shown()[0], 300)                               # up to the candle before the corrected one
        self.assertEqual(self.sql("SELECT count(*) FROM market.structure WHERE pair = 'AAAUSDT' AND timeframe = '4h'"), [(300,)])
        self.sql("UPDATE market.candles SET confirmed_at = now() WHERE confirmed_at IS NULL")
        self.assertEqual(self.shown()[0], 300)                               # confirmed, not calculated yet: not shown
        S.update(self.db)
        self.assertEqual(self.shown()[0], 400)
        self.assertEqual(verify_structure.verify(self.db)[2], {})
        self.assertEqual(self.sql("SELECT count(*) FROM market.structure_final WHERE pair = 'BBBUSDT'"), [(240,)])   # the others never left

    def test_confirmed_correction_is_not_shown_with_the_old_result(self):
        self.ready()
        self.sql("UPDATE market.candles SET low = low * 0.9, saved_at = clock_timestamp(), confirmed_at = clock_timestamp() WHERE pair = 'AAAUSDT' "
                 "AND timeframe = '4h' AND open_time = '2024-01-20'")
        self.assertEqual(self.shown(), (0, None))
        S.update(self.db)
        self.assertEqual(self.shown()[0], 400)

    def test_a_series_never_confirmed_shows_nothing(self):
        self.sql("UPDATE market.candles SET confirmed_at = NULL WHERE pair = 'BBBUSDT'")
        S.indicators.update(self.db), S.update(self.db)
        for view in ("structure_final", "indicators_final"):
            self.assertEqual(self.sql(f"SELECT DISTINCT pair FROM market.{view}"), [("AAAUSDT",)])
        self.assertEqual(self.sql("SELECT count(*) FROM market.reading WHERE pair = 'BBBUSDT' AND open_time IS NULL AND candles_waiting = 120"), [(2,)])

    def test_label_of_volume(self):
        def label():
            return self.sql("SELECT DISTINCT little_volume, split_part(volume_note, ':', 1) FROM market.reading WHERE pair = 'AAAUSDT'")
        self.assertEqual(label(), [(None, "unverified")])                    # the test candles are of 2024
        self.sql("UPDATE market.candles c SET open_time = open_time + (SELECT date_trunc('day', now(), 'UTC') - interval '1 day' - max(open_time) "
                 "FROM market.candles WHERE timeframe = '1d'), confirmed_at = NULL WHERE timeframe = '1d'")
        self.assertEqual(label(), [(None, "unverified")])                    # not final yet
        self.sql("UPDATE market.candles SET confirmed_at = now()")
        self.assertEqual(label(), [(True, "spot")])
        self.sql("UPDATE market.candles SET volume_usdt = 60000000")
        self.assertEqual(label(), [(False, "spot")])
        self.sql("DELETE FROM market.candles WHERE timeframe = '1d' AND open_time = date_trunc('day', now(), 'UTC') - interval '3 days'")
        self.assertEqual(label(), [(None, "unverified")])                    # six days are not seven
        self.assertEqual(self.sql("SELECT DISTINCT million_usdt_per_day FROM market.reading WHERE pair = 'AAAUSDT'"), [(None,)])   # nor shown as a mean

    def test_perpetual_volume_gets_no_spot_label(self):
        self.sql("INSERT INTO market.assets (pair, market) VALUES ('AAAUSDT', 'perpetual')")
        self.sql("INSERT INTO market.candles SELECT pair, 'perpetual', timeframe, date_trunc('day', now(), 'UTC') - n * interval '1 day', open, high, low, close, volume_base, "
                 "1, trades, run_id, now(), now(), now() FROM (SELECT * FROM market.candles WHERE pair = 'AAAUSDT' AND timeframe = '1d' LIMIT 1) c, generate_series(1, 7) n")
        self.assertEqual(self.sql("SELECT little_volume, split_part(volume_note, ':', 1) FROM market.reading WHERE market = 'perpetual' AND timeframe = '1d'"), [(None, "perpetual contract")])


if __name__ == "__main__":
    unittest.main()
