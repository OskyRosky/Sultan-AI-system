"""Indicators against V1's own functions, against the reference of rule 1.0, and against the future.

The first class needs no database. The second needs a disposable one (see test_market.py).
"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import indicators as I
import load_market as m
from test_market import DSN, Market

V1 = m.REPO / "V1" / "03 Feature Engineering" / "features"
D2 = m.REPO / "V2" / "99 History"


def walk(n=2600, seed=7, start="2024-01-01", scale=100.0):
    r = np.random.default_rng(seed)
    c = scale * np.exp(np.cumsum(r.normal(0, 0.02, n)))
    c[40:60] = c[40]                                                         # a flat stretch
    o = np.r_[scale, c[:-1]]
    d = pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + r.random(n) / 50), "low": np.minimum(o, c) * (1 - r.random(n) / 50),
                      "close": c, "volume": r.lognormal(5, 1, n)})
    d.loc[45, ["open", "high", "low"]] = d.close[45]                         # no range
    d.loc[45, "volume"] = 0.0
    return d


def from_v1(d, timeframe):
    sys.path.insert(0, str(V1))
    try:
        import breakout_context, candle_structure, momentum, returns, trend, volatility, volume
        x = d.assign(exchange="binance", symbol="X", timeframe=timeframe, timestamp=pd.date_range("2020-01-01", periods=len(d), freq="4h", tz="UTC"))
        x = returns.calculate_return_features(x)
        for f in (trend.calculate_trend_features, volatility.calculate_volatility_features, momentum.calculate_momentum_features,
                  breakout_context.calculate_breakout_context_features, volume.calculate_volume_features,
                  candle_structure.calculate_candle_structure_features):
            x = f(x)
        return x
    finally:
        sys.path.remove(str(V1))


class Formulas(unittest.TestCase):
    def same(self, a, b, name):
        a, b = pd.to_numeric(pd.Series(list(a))).astype(float), pd.to_numeric(pd.Series(list(b))).astype(float)
        np.testing.assert_allclose(a, b, rtol=1e-9, atol=1e-15, err_msg=name)

    def test_the_27_of_v1(self):
        for tf in I.YEAR:
            d = walk()
            mine, v1 = I.calculate(d, tf), from_v1(d, tf)
            for name in I.NAMES[:27]:
                self.same(mine[name], v1[name], name)

    def test_inputs_of_rule_1_0(self):
        sys.path.insert(0, str(D2))
        try:
            from diagnostic_d2_signal_rules import CONFIRM, Series
        finally:
            sys.path.remove(str(D2))
        d = walk().round(1)                                                  # rounding makes equal highs and lows
        s, x = Series(d.assign(timestamp=0)), I.calculate(d, "4h")
        self.same(x.atr_14, s.atr, "atr")
        self.same(x.volume_prev_mean_20, s.mean20, "mean20")
        for name, pivots, price in (("pivot_high_known", s.highs, s.h), ("pivot_low_known", s.lows, s.l)):
            known = x[name].dropna()
            self.assertEqual([i - CONFIRM for i in known.index], pivots)
            self.assertEqual(list(known), [price[i] for i in pivots])
            self.assertGreater(len(pivots), 100)

    def test_no_value_uses_a_later_candle(self):
        d = walk(400)
        whole = I.calculate(d, "1d")
        for n in (1, 2, 15, 21, 60, 201, 399):
            part = I.calculate(d.iloc[:n], "1d")
            for name in I.NAMES:
                self.same(part[name], whole[name].iloc[:n], name)


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class Stored(unittest.TestCase):
    open, write, sql = Market.open, Market.write, Market.sql

    def setUp(self):
        self.db = self.open()
        self.assertIn("test", self.db.info.dbname)
        self.sql("DROP SCHEMA IF EXISTS market CASCADE")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj, name, value in ((m, "CSV", Path(tmp.name)), (m.source, "ASSETS", [("AAAUSDT", "spot"), ("BBBUSDT", "spot")]), (I, "FORMULAS", 1)):
            self.addCleanup(setattr, obj, name, getattr(obj, name))
            setattr(obj, name, value)
        self.d = {}
        for k, (pair, _) in enumerate(m.source.ASSETS):
            for tf in I.YEAR:
                self.put(pair, tf, walk(120, seed=k, scale=1e-5 if k else 100))
        m.create(self.db)
        self.load()

    def load(self, confirm=True):
        """Load the files and, unless told otherwise, give every candle its second read."""
        m.load(self.db)
        if confirm:
            self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")

    def put(self, pair, tf, d):
        self.d[pair, tf] = d
        times = pd.date_range("2024-01-01", periods=len(d), freq="4h" if tf == "4h" else "D").strftime("%Y-%m-%d %H:%M")
        self.write(pair, tf, [[t, *(np.format_float_positional(v) for v in r), "1", "1"] for t, r in zip(times, d.values)])

    def check(self):
        for (pair, tf), d in self.d.items():
            got = pd.DataFrame(self.sql(f"SELECT {', '.join(I.NAMES)} FROM market.indicators WHERE pair = %s AND timeframe = %s ORDER BY open_time", pair, tf),
                               columns=I.NAMES)
            for name, x in I.calculate(d, tf).items():
                np.testing.assert_allclose(pd.to_numeric(got[name]).astype(float), pd.to_numeric(x).astype(float), rtol=1e-12, err_msg=name)

    def test_stored_values(self):
        self.assertEqual((I.update(self.db), I.update(self.db)), (480, 0))
        self.assertEqual(I.missing(self.db), [])
        self.check()
        self.assertEqual(self.sql("SELECT count(*), bool_and(rsi_14 IS NOT NULL) FROM market.latest"), [(4, True)])

    def test_new_and_corrected_candles(self):
        I.update(self.db)
        d = walk(121, seed=0)
        self.put("AAAUSDT", "4h", d)                                         # another history: all of it is corrected, one is new
        self.load()
        self.assertEqual(I.missing(self.db), ["AAAUSDT 4h: indicators not up to date"])
        self.assertEqual(I.update(self.db), 121)
        self.check()
        d = d.copy()
        d.loc[100, "volume"] *= 2                                            # one corrected candle also changes the ones after it
        self.put("AAAUSDT", "4h", d)
        self.load()
        self.assertEqual(I.update(self.db), 21)
        self.assertEqual(I.missing(self.db), [])
        self.check()

    def test_new_formulas_recalculate_everything(self):
        I.update(self.db)
        I.FORMULAS = 2
        self.assertEqual(I.update(self.db), 480)
        self.assertEqual(I.missing(self.db), [])


if __name__ == "__main__":
    unittest.main()
