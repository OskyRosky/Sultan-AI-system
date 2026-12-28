"""Finding F-12: the condition after the close uses the ATR that includes the closed candle. No database."""
import unittest

import structure
from condition_after import after_close
from test_indicators import walk
from test_structure import R, WORDS, dated


def reference(d, t):
    """The frozen reference with nothing after candle t: its last state is the one that the next candle finds."""
    return WORDS[R.structure(R.Series(d.iloc[:t + 1].assign(timestamp=d.t)), R.CORRECTED)[-1]["state"]]


class AfterClose(unittest.TestCase):
    def test_every_candle_equals_the_reference(self):
        d, wrong = dated(walk(700, seed=1)), 0
        good, old = after_close(d, "4h"), after_close(d, "4h", updated_atr=False)
        for t in range(structure.HISTORY, len(d)):
            self.assertEqual(good[t], reference(d, t), t)
            wrong += old[t] != good[t]
        self.assertGreater(wrong, 0)                    # the ATR without the closed candle is caught here
        self.assertEqual(good[:structure.HISTORY], [None] * structure.HISTORY)

    def test_the_pepe_case(self):
        """PEPE 4h, 2023-07-30 08:00. Highs 1.38 and 1.36, lows 1.29 and 1.32, in millionths: the lows differ by 0.03.
        ATR before the candle 0.0307, so ranging. A true range of 0.04 leaves and one of 0.03 enters: 0.0300."""
        highs, lows = [1.38, 1.36], [1.29, 1.32]
        self.assertEqual(structure.compare(highs, lows, 0.43 / 14), "ranging")
        self.assertEqual(structure.compare(highs, lows, 0.41 / 14), "indeterminate")   # below 0.03, without the tie

    def test_example_of_the_rule(self):
        d = R.synthetic(1.8, mirror=False).d
        d = dated(d[["open", "high", "low", "close", "volume"]].reset_index(drop=True))
        after = after_close(d, "4h")
        self.assertEqual(after, [None] * structure.HISTORY + [reference(d, t) for t in range(structure.HISTORY, len(d))])

    def test_it_does_not_use_a_later_candle(self):
        d = dated(walk(700, seed=3))
        whole = after_close(d, "4h")
        for n in (2, 151, 300, 455, 699):
            self.assertEqual(after_close(d.iloc[:n], "4h"), whole[:n])

    def test_the_two_conditions_are_different_things(self):
        d = dated(walk(700, seed=1))
        judged, after = list(structure.calculate(d, "4h").condition), after_close(d, "4h")
        self.assertNotEqual(judged, after)
        pivots = structure.indicators.calculate(d, "4h")[["pivot_high_known", "pivot_low_known"]].notna().any(axis=1)
        self.assertTrue(any(a != b for a, b, p in zip(judged, after, pivots) if p))


if __name__ == "__main__":
    unittest.main()
