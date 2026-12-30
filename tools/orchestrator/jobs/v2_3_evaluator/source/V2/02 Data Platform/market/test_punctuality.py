"""The rule of the seven-day test on invented arrivals. No database."""
import unittest
from collections import Counter
from datetime import timedelta

import load_market
import punctuality as p

END = p.LAST + timedelta(hours=1)
MIN = timedelta(minutes=1)
HOUR = timedelta(hours=1)


def perfect(night_delay=2 * MIN):
    """The Mac is switched on at 7:00 each day; candles are final two minutes after each run starts."""
    runs, arrivals = [], {}
    day = p.FIRST.replace(hour=7)
    while day <= p.LAST:
        runs += [(day + 3 * MIN, day)] + [(day.replace(hour=h, minute=10), day) for h in (10, 14, 18)]
        day += timedelta(days=1)
    for group, tf, close in p.expected():
        for a in p.ASSETS:
            on = close + 12 * MIN if group != "4h night" else next(b for _, b in runs if b > close) + night_delay
            arrivals[(*a, tf, close - p.LENGTH[tf])] = on
    return runs, arrivals


def key(arrivals, group):
    closes = {(tf, close - p.LENGTH[tf]) for g, tf, close in p.expected() if g == group}
    return [k for k in arrivals if k[2:] in closes]


class Rule(unittest.TestCase):
    def verdict(self, runs, arrivals, now=END, assets=p.ASSETS, unavailable=None):
        return p.result(*p.judge(assets, arrivals, runs, now, unavailable), now)

    def test_frozen_numbers(self):
        self.assertEqual(Counter(g for g, _, _ in p.expected() for _ in p.ASSETS), p.EXPECTED)
        self.assertEqual(sum(p.EXPECTED.values()), 1479)
        self.assertEqual((len(p.ASSETS), set(p.ASSETS)), (29, set(load_market.source.ASSETS)))   # the owner's list today
        self.assertEqual({c.hour for g, _, c in p.expected() if g == "4h night"}, {22, 2, 6})

    def test_perfect_week(self):
        total, reasons, verdict = self.verdict(*perfect())
        self.assertEqual(({g: dict(t) for g, t in total.items()}, reasons, verdict), ({g: {"on time": n} for g, n in p.EXPECTED.items()}, [], "PASSED"))

    # The two false approvals reproduced by the auditor on 2026-12-27.
    def test_auditor_no_assets(self):
        runs, a = perfect()
        self.assertEqual(self.verdict(runs, a, assets=[])[2], "FAILED")
        self.assertEqual(p.result([], Counter(), END)[2], "FAILED")

    def test_auditor_day_right_and_no_night_judged(self):
        runs, a = perfect()
        judged, left = p.judge(p.ASSETS, a, runs, END)
        self.assertEqual(p.result([x for x in judged if x[0] != "4h night"], left, END)[2], "FAILED")
        for k in key(a, "4h night"):
            del a[k]
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")
        self.assertEqual(self.verdict([], a)[2], "FAILED")

    def test_any_missing_denominator_fails(self):
        runs, a = perfect()
        self.assertEqual(self.verdict(runs, a, assets=p.ASSETS[:28])[2], "FAILED")
        judged, left = p.judge(p.ASSETS, a, runs, END)
        self.assertEqual(p.result(judged[:-1], left, END)[2], "FAILED")

    def test_states(self):
        close = p.FIRST
        limit = close + p.MARGIN
        for name, arrived, now, expected in (
                ("on time", close + 5 * MIN, END, "on time"), ("at the limit", limit, END, "on time"), ("late", limit + MIN, END, "late"),
                ("never", None, END, "missing"), ("not yet", None, close + MIN, "pending"), ("before closing", close - MIN, END, "invalid"),
                ("in the future", close + 10 * MIN, close + 5 * MIN, "invalid"), ("limit passed during the test", None, limit + MIN, "missing")):
            with self.subTest(name):
                self.assertEqual(p.state(arrived, close, limit, now), expected)
        self.assertEqual(p.state(None, close, None, close + 5 * HOUR), "pending")            # night, the Mac is still off
        self.assertEqual(p.state(None, close, None, END), "missing")                         # the test ended and it never ran
        self.assertEqual(p.state(close + 5 * MIN, close, None, END), "invalid")              # a candle that no run explains

    def test_one_arrival_before_its_close_is_not_on_time(self):
        runs, a = perfect()
        k = key(a, "4h night")[0]
        a[k] = k[3] + p.LENGTH["4h"] - MIN
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")

    def test_night_limit(self):
        self.assertEqual(self.verdict(*perfect(night_delay=30 * MIN))[2], "PASSED")
        self.assertEqual(self.verdict(*perfect(night_delay=31 * MIN))[2], "FAILED")
        runs, a = perfect()
        del a[key(a, "4h night")[5]]                                                         # one is enough
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")
        runs, a = perfect()
        self.assertEqual(self.verdict([(s, None) for s, _ in runs], a)[2], "PASSED")         # only asleep: the first run counts

    def test_95_percent_of_the_frozen_number(self):
        for group, allowed in (("4h day", 31), ("1d", 11)):                                  # 607 of 638, 221 of 232
            runs, a = perfect()
            keys = key(a, group)
            for k in keys[:allowed]:
                del a[k]
            self.assertEqual(self.verdict(runs, a)[2], "PASSED", group)
            a[keys[allowed]] += 5 * HOUR
            self.assertEqual(self.verdict(runs, a)[2], "FAILED", group)

    def test_in_progress(self):
        runs, a = perfect()
        now = p.FIRST + 10 * HOUR                                                            # 4:00, the Mac is off
        early = {k: v for k, v in a.items() if v <= now}
        total, reasons, verdict = self.verdict([r for r in runs if r[0] <= now], early, now)
        self.assertEqual((total["4h night"]["pending"], reasons, verdict), (609, [], "IN PROGRESS"))
        now = p.FIRST + 25 * HOUR                                                            # nothing arrived since the start
        _, reasons, verdict = self.verdict([r for r in runs if r[0] <= now], {}, now)
        self.assertTrue(any("4h night" in r for r in reasons))
        self.assertEqual(verdict, "IN PROGRESS")

    def test_documented_unavailability(self):
        runs, a = perfect()
        gone = {("WOOUSDT", "spot"): (p.FIRST + timedelta(days=3), "https://example.org/notice")}
        for k in [k for k in a if k[0] == "WOOUSDT" and k[3] + p.LENGTH[k[2]] >= gone["WOOUSDT", "spot"][0]]:
            del a[k]
        self.assertEqual(self.verdict(runs, a)[2], "FAILED")                                 # its night candles are missing
        self.assertEqual(self.verdict(runs, a, unavailable=gone)[2], "PASSED")
        everything = {x: (p.FIRST, "https://example.org/notice") for x in p.ASSETS}
        self.assertEqual(self.verdict(runs, a, unavailable=everything)[2], "FAILED")
        self.assertEqual(p.UNAVAILABLE, {})


if __name__ == "__main__":
    unittest.main()
