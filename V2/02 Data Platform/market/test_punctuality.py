"""The rule of the seven-day test on invented arrivals. No database."""
import unittest
from datetime import timedelta

import punctuality as p

A = [("AAAUSDT", "spot"), ("BBBUSDT", "spot")]
END = p.LAST + timedelta(hours=1)
MIN = timedelta(minutes=1)


def perfect(night_delay=2 * MIN):
    """The Mac is switched on at 7:00 each day; candles are final two minutes after each run starts."""
    runs, arrivals = [], {}
    day = p.FIRST.replace(hour=7)
    while day <= p.LAST:
        runs += [(day + 3 * MIN, day)] + [(day.replace(hour=h, minute=10), day) for h in (10, 14, 18)]
        day += timedelta(days=1)
    for tf, close in p.expected():
        for a in A:
            if 7 <= close.hour < 21:
                arrivals[(*a, tf, close - p.LENGTH[tf])] = close + 12 * MIN
            else:
                on = next(b for _, b in runs if b > close)
                arrivals[(*a, tf, close - p.LENGTH[tf])] = on + night_delay
    return runs, arrivals


class Rule(unittest.TestCase):
    def verdict(self, runs, arrivals, now=END):
        score, late = p.judge(A, arrivals, runs, now)
        return (*p.result(score, now), late)

    def test_calendar(self):
        e = list(p.expected())
        self.assertEqual((sum(t == "4h" for t, _ in e), sum(t == "1d" for t, _ in e)), (43, 8))
        self.assertEqual({c.hour for t, c in e if t == "4h"}, {2, 6, 10, 14, 18, 22})

    def test_perfect_week(self):
        total, _, verdict, late = self.verdict(*perfect())
        self.assertEqual((total, verdict, late), ({"4h day": [44, 44], "4h night": [42, 42], "1d": [16, 16]}, "PASSED", []))

    def test_limits(self):
        runs, a = perfect(night_delay=30 * MIN)
        self.assertEqual(self.verdict(runs, a)[2], "PASSED")
        runs, a = perfect(night_delay=31 * MIN)
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")

    def test_one_night_candle_is_enough_to_fail(self):
        runs, a = perfect()
        del a[(*A[0], "4h", p.FIRST)]                                        # closes at 22:00
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")

    def test_day_needs_95_percent(self):
        runs, a = perfect()
        day = [k for k in a if k[2] == "4h" and 7 <= (k[3] + p.LENGTH["4h"]).hour < 21]
        for k in day[:2]:
            a[k] += timedelta(hours=5)
        self.assertEqual(self.verdict(runs, a)[2], "PASSED")                 # 42 of 44
        a[day[2]] += timedelta(hours=5)
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")                 # 41 of 44

    def test_mac_off_all_week_fails(self):
        total, _, verdict, _ = self.verdict([], {})
        self.assertEqual((total["4h night"], verdict), ([0, 42], "FAILED"))

    def test_nothing_is_judged_too_early(self):
        runs, a = perfect()
        now = p.FIRST + 10 * MIN
        self.assertEqual(self.verdict([], {}, now)[0]["4h day"], [0, 0])
        self.assertEqual(self.verdict([], {}, now)[2], "IN PROGRESS")
        night = p.FIRST + timedelta(hours=10)                                # 4:00, the Mac is off
        early = {k: v for k, v in a.items() if v <= night}
        self.assertEqual(self.verdict([r for r in runs if r[0] <= night], early, night)[0]["4h night"], [0, 0])

    def test_without_boot_time_the_first_run_counts(self):
        runs, a = perfect()
        self.assertEqual(self.verdict([(s, None) for s, _ in runs], a)[2], "PASSED")


if __name__ == "__main__":
    unittest.main()
