"""The 48 hours of criterion 9: it passes with proof, and with nothing less. No database."""
import copy
import unittest
from datetime import datetime, timedelta, timezone

import validation as V

START = datetime(2026, 12, 28, 7, 13, tzinfo=V.HERE)
MIN = timedelta(minutes=1)


class Judge(unittest.TestCase):
    def setUp(self):
        """A perfect week-end: first run at 7:10 of the 28th, and all the scheduled ones after it."""
        self.build(START)

    def build(self, start):
        self.start, self.now = start, start + V.WINDOW + timedelta(hours=1)
        self.runs, self.work, self.candles, self.live, n = [], [], {}, [], 0
        before = start - 3 * MIN - timedelta(days=3)
        for t in [start - 3 * MIN, *V.slots(start, self.now)]:
            self.runs.append(dict(run_id=n + 1, job="update", for_run=None, started=t, finished=t + 2 * MIN, status="ok"))
            self.runs.append(dict(run_id=n + 2, job="signals", for_run=n + 1, started=t + 2 * MIN, finished=t + 3 * MIN, status="ok"))
            for pair, tf in V.SERIES:
                a, b = (max((c for c in V.closes(tf, u - timedelta(days=2), u)), default=None) - V.LENGTH[tf] for u in (before, t))
                self.work.append(dict(run_id=n + 2, pair=pair, tf=tf, read=True, after=a, through=b))
                for c in V.closes(tf, before, t):
                    self.candles[pair, tf, c - V.LENGTH[tf]] = t + MIN
            n, before = n + 2, t

    def verdict(self, **more):
        a = dict(start=self.start, now=self.now, runs=self.runs, work=self.work, candles=self.candles, live=self.live, doubts=[]) | more
        return V.judge(**a)

    def failed(self, text, **more):
        verdict, problems, _ = self.verdict(**more)
        self.assertEqual(verdict, "FAILED")
        self.assertTrue(any(text in p for p in problems), problems)

    def test_everything_right(self):
        verdict, problems, facts = self.verdict()
        self.assertEqual((verdict, problems), ("PASSED", []))
        self.assertEqual((facts["scheduled"], len(facts["good"]), facts["candles"], facts["treated"]), (10, 10, 29 * 14, 29 * 14))

    def test_before_the_end_it_does_not_pass(self):
        now = START + timedelta(hours=47)
        early = [r for r in self.runs if r["started"] < now]
        verdict, problems, facts = self.verdict(now=now, runs=early, work=[w for w in self.work if w["run_id"] <= early[-1]["run_id"]])
        self.assertEqual((verdict, problems), ("NOT COMPLETE", []))

    def test_no_activity(self):
        self.failed("nothing was treated", runs=[], work=[], candles={})
        self.failed("nothing was treated", runs=self.runs[:2], work=[w for w in self.work if w["run_id"] == 2])
        self.assertEqual(self.verdict(now=START + timedelta(days=30), runs=[], work=[], candles={})[0], "FAILED")

    def test_a_scheduled_run_is_missing(self):
        for i in range(1, 11):                                              # each of the ten, the download and its signals
            gone = {self.runs[2 * i]["run_id"], self.runs[2 * i + 1]["run_id"]}
            self.failed("no good run for", runs=[r for r in self.runs if r["run_id"] not in gone])

    def test_a_run_out_of_time_does_not_count(self):
        runs = copy.deepcopy(self.runs)
        runs[4]["started"] += 31 * MIN
        self.failed("no good run for", runs=runs)

    def test_a_run_already_going_at_its_time_counts(self):
        """The Mac is switched on at 7:08: the run of the login covers 7:10, because launchd does not start two."""
        runs = copy.deepcopy(self.runs)
        runs[12]["started"] -= 1.5 * MIN
        self.assertEqual(self.verdict(runs=runs)[0], "PASSED")

    def test_failed_and_unfinished_runs(self):
        for i, status, text in ((4, "failed", "(update) failed"), (5, "failed", "(signals) failed"), (5, "running", "(signals) did not end")):
            runs = copy.deepcopy(self.runs)
            runs[i]["status"] = status
            self.failed(text, runs=runs)
        extra = dict(run_id=99, job="update", for_run=None, started=START + 60 * MIN, finished=START + 61 * MIN, status="failed")
        self.failed("run 99 (update) failed", runs=[*self.runs, extra])     # even if it is not a scheduled one

    def test_signals_not_tied_to_their_download(self):
        runs = copy.deepcopy(self.runs)
        runs[5]["for_run"] = None
        self.failed("not tied to a download", runs=runs)
        self.failed("has no run of signals", runs=runs)
        by_hand = dict(self.runs[5], run_id=98, for_run=None)                  # signals.py by hand, with nothing left to treat
        idle = [dict(w, run_id=98, after=w["through"]) for w in self.work if w["run_id"] == 6]
        self.assertEqual(self.verdict(runs=[*self.runs, by_hand], work=[*self.work, *idle])[0], "PASSED")
        runs = copy.deepcopy(self.runs)
        runs[5]["for_run"], runs[7]["for_run"] = runs[7]["for_run"], runs[5]["for_run"]
        self.failed("confirmed by another run", runs=runs)

    def test_candles_not_final_or_not_treated(self):
        key = next(k for k in self.candles if k[2] + V.LENGTH[k[1]] > START)
        self.failed("is not final", candles=self.candles | {key: None})
        self.failed("is not final", candles={k: v for k, v in self.candles.items() if k != key})
        stale = [w | ({"through": w["after"]} if w["pair"] == "BTCUSDT" and w["tf"] == "4h" and w["run_id"] > 4 else {}) for w in self.work]
        self.failed("was not treated by any run", work=stale)
        self.failed("was not treated by any run", work=[w for w in self.work if w["run_id"] == 2])

    def test_signals_long_after_the_window(self):
        """Round 7, case 1: signals 22 hours after the end."""
        for i in range(3, len(self.runs), 2):
            runs = copy.deepcopy(self.runs)
            runs[i]["started"] = START + V.WINDOW + timedelta(hours=22)
            runs[i]["finished"] = runs[i]["started"] + MIN
            self.failed("after its download ended", runs=runs, now=START + timedelta(days=4))

    def test_signals_without_an_end(self):
        """Round 7, case 2: marked as good and without a time of ending."""
        for i in range(1, len(self.runs)):                                  # downloads as well
            runs = copy.deepcopy(self.runs)
            runs[i]["finished"] = None
            self.failed("has no time of ending", runs=runs)

    def test_signals_before_their_download(self):
        """Round 7, case 3: calculated before the download that they are tied to, or while it was going."""
        for i in range(3, len(self.runs), 2):
            for start in (-60 * MIN, -MIN):                                 # its own time is two minutes after the download started
                runs = copy.deepcopy(self.runs)
                runs[i]["started"] += start
                runs[i]["finished"] += start
                self.failed("before its download ended", runs=runs)

    def test_other_impossible_times(self):
        def change(i, **values):
            runs = copy.deepcopy(self.runs)
            runs[i] |= values
            return runs
        good = self.runs[5]
        self.failed("ends before it starts", runs=change(5, finished=good["started"] - MIN))
        self.failed("ends before it starts", runs=change(4, finished=self.runs[4]["started"] - MIN))
        self.failed("is in the future", runs=change(5, finished=self.now + MIN))
        self.failed("after its download ended", runs=change(5, started=good["started"] + 11 * MIN, finished=good["finished"] + 11 * MIN))
        self.failed("more than one run of signals", runs=[*self.runs, dict(good, run_id=97)])
        self.failed("before the download", runs=change(5, run_id=2.5))
        self.assertEqual(self.verdict(runs=change(5, started=self.runs[4]["finished"]))[0], "PASSED")      # just when it ends is right

    def test_the_first_run(self):
        """The window starts inside a run of signals, and that one has to be sound as well."""
        self.assertEqual(self.verdict()[2]["initial"], (self.runs[0], self.runs[1]))
        self.failed("does not start in a run of signals", runs=self.runs[2:])
        runs = copy.deepcopy(self.runs)
        runs[0]["status"] = "failed"
        self.failed("run 1 (update) failed", runs=runs)

    def test_the_first_run_read_every_series(self):
        """Round 8, case 1: the run that opens the window without a proof that it read the 58 series."""
        self.failed("run 2 (signals) read 0 of 58 series", work=[w for w in self.work if w["run_id"] != 2])
        self.failed("run 2 (signals) read 57 of 58 series", work=[w | ({"read": False} if (w["run_id"], w["pair"], w["tf"]) == (2, "ADAUSDT", "4h") else {}) for w in self.work])

    def early(self, i, minutes):
        """The download of scheduled run i starts `minutes` before its time and ends after it, so it cannot have the last candles."""
        runs, work, candles = copy.deepcopy(self.runs), copy.deepcopy(self.work), dict(self.candles)
        slot = V.slots(self.start, self.now)[i - 1]
        runs[2 * i]["started"] = slot - minutes * MIN
        closed = max(V.closes("4h", slot - timedelta(hours=5), slot))
        for w in work:
            if w["run_id"] == runs[2 * i + 1]["run_id"] and w["through"] + V.LENGTH[w["tf"]] == closed:
                w["through"] = w["after"]
        return dict(runs=runs, work=work, candles={k: v for k, v in candles.items() if k[2] + V.LENGTH[k[1]] != closed})

    def test_the_last_candles_are_asked_for_by_schedule(self):
        """Round 8, case 2: the last run, of 18:10, starts at 17:55. The 58 candles that closed at 18:00 are missing."""
        self.build(datetime(2026, 12, 27, 20, 24, tzinfo=V.HERE))           # the owner's window
        self.assertEqual((self.verdict()[0], self.verdict()[2]["candles"], self.verdict()[2]["treated"]), ("PASSED", 406, 406))
        case = self.early(10, 15)
        self.assertEqual(len(self.candles) - len(case["candles"]), 58)
        self.failed("is not final", **case)
        self.assertEqual(self.verdict(**case)[2]["candles"], 406)
        self.failed("no good run for 12-29 18:10", **case)
        self.failed("no good run for 12-29 18:10", runs=case["runs"])       # even if the candles were there

    def test_a_run_that_started_before_the_close_is_not_the_scheduled_one(self):
        """In the middle of the window, where the next run repairs the data."""
        runs = copy.deepcopy(self.runs)
        runs[6]["started"] = V.slots(START, self.now)[2] - 15 * MIN          # 14:10 of the 28th, started at 13:55
        self.failed("no good run for 12-28 14:10", runs=runs)

    def test_a_candle_final_before_its_close(self):
        key = next(k for k in self.candles if k[2] + V.LENGTH[k[1]] > START)
        self.failed("final before it closed", candles=self.candles | {key: key[2] + timedelta(hours=1)})

    def test_no_single_proof_can_be_missing(self):
        """Each of the 406 candles, and each series of each run, taken away one by one."""
        needed = [k for k in self.candles if k[2] + V.LENGTH[k[1]] > START]
        self.assertEqual(len(needed), 406)
        for k in needed:
            self.assertEqual(self.verdict(candles={c: v for c, v in self.candles.items() if c != k})[0], "FAILED", k)
        self.assertEqual(len(self.work), 11 * 58)
        for i in range(len(self.work)):
            self.assertEqual(self.verdict(work=self.work[:i] + self.work[i + 1:])[0], "FAILED", self.work[i])

    def test_series_not_read(self):
        self.failed("read 57 of 58 series", work=[w | ({"read": False} if (w["run_id"], w["pair"], w["tf"]) == (6, "XMRUSDT", "1d") else {}) for w in self.work])

    def test_out_of_date_now(self):
        self.failed("BTCUSDT 4h is out of date", doubts=["BTCUSDT 4h is out of date"])

    def test_a_signal_decided_by_another_run(self):
        t = next(c for c in V.closes("4h", START, self.now)) - V.LENGTH["4h"]
        run = next(w["run_id"] for w in self.work if (w["pair"], w["tf"]) == ("BTCUSDT", "4h") and w["after"] < t <= w["through"])
        self.assertEqual(self.verdict(live=[("BTCUSDT", "4h", "bullish", t, run)])[0], "PASSED")
        self.failed("was decided by run", live=[("BTCUSDT", "4h", "bullish", t, run + 2)])


if __name__ == "__main__":
    unittest.main()
