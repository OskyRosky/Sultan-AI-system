"""structure.py against the frozen reference of rule 1.0, against hand-made charts and against the future.

The first class needs no database. The second needs a disposable one (see test_market.py).
"""
import sys
import unittest

import numpy as np
import pandas as pd

import structure as S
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
        x, s = S.calculate(d, "4h"), R.Series(d.assign(timestamp=d.t))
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
        self.assertTrue(S.calculate(d, "4h").isna().all().all())             # no range, so no ATR to measure with


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class Tables(Base):
    """Repeats the database tests of the indicators, and adds these."""

    def setUp(self):
        self.addCleanup(setattr, S, "RULE", S.RULE)
        super().setUp()

    def test_structure_is_stored_and_kept_up_to_date(self):
        d = walk(400, seed=1)
        self.put("AAAUSDT", "4h", d)
        S.market.load(self.db)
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
        S.market.load(self.db)
        self.assertEqual(S.missing(self.db), ["AAAUSDT 4h: structure not up to date"])
        self.assertGreater(S.update(self.db), 1)
        self.assertEqual(S.missing(self.db), [])
        same(d)
        self.assertEqual(self.sql("SELECT count(*) FROM market.reading"), [(4,)])
        S.RULE = 2
        self.assertEqual(S.update(self.db), 761)


if __name__ == "__main__":
    unittest.main()
