"""The 48 hours of criterion 9: it passes with proof, and with nothing less. No database.

`Judge` are the tests of rounds 7 to 11, unchanged, with the five runs that were asked for then: everything that did not change still holds.
`Hours` are those of the owner's hours: four runs of the day, and the night brought in 30 minutes."""
import copy
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import validation as V

START = datetime(2026, 12, 28, 7, 13, tzinfo=V.HERE)
MIN, SECOND = timedelta(minutes=1), timedelta(seconds=1)


class Judge(unittest.TestCase):
    def setUp(self):
        """A perfect week-end: first run at 7:10 of the 28th, and all the scheduled ones after it."""
        old = mock.patch.object(V, "SCHEDULE", V.INSTALLED[0])
        old.start()
        self.addCleanup(old.stop)
        nights = mock.patch.object(V, "NIGHTS", 0)
        nights.start()
        self.addCleanup(nights.stop)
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

    def late(self, after, keep_last=False):
        """The last scheduled run brings nothing, or did not take place, and a sound run `after` the window brings the 58 candles."""
        case = self.early(10, 0)
        slot = V.slots(self.start, self.now)[9]
        t = self.start + V.WINDOW + after
        n = self.runs[-1]["run_id"]
        case["runs"] = (case["runs"] if keep_last else case["runs"][:20]) + [
            dict(run_id=n + 1, job="update", for_run=None, started=t, finished=t + 2 * MIN, status="ok"),
            dict(run_id=n + 2, job="signals", for_run=n + 1, started=t + 2 * MIN, finished=t + 3 * MIN, status="ok")]
        if not keep_last:
            case["work"] = [w for w in case["work"] if w["run_id"] != n]
        closed = max(V.closes("4h", slot - timedelta(hours=5), slot))
        for pair, tf in V.SERIES:
            case["work"].append(dict(run_id=n + 2, pair=pair, tf=tf, read=True, after=closed - 2 * V.LENGTH[tf], through=closed - V.LENGTH[tf]))
            case["candles"][pair, tf, closed - V.LENGTH[tf]] = t + MIN
        return case

    def test_a_download_after_the_window_repairs_nothing(self):
        """Round 9: the last 58 candles come in a download that started when the 48 hours were over."""
        self.build(datetime(2026, 12, 27, 20, 24, tzinfo=V.HERE))
        for after in (timedelta(seconds=1), 5 * MIN, 20 * MIN):
            for keep_last in (True, False):
                self.failed("was not treated by any run", **self.late(after, keep_last))
        before = self.late(-MIN, keep_last=True)                            # started in the window: it counts
        self.assertEqual(self.verdict(**before)[0], "PASSED")

    def test_runs_after_the_window_do_not_matter(self):
        """Neither for good nor for bad: a complete window stays complete."""
        t = self.start + V.WINDOW + SECOND
        for status in ("ok", "failed", "running"):
            later = dict(run_id=99, job="update", for_run=None, started=t, finished=None if status == "running" else t + MIN, status=status)
            self.assertEqual(self.verdict(runs=[*self.runs, later])[0], "PASSED")

    def test_each_limit_of_time(self):
        """Exactly at the limit it is right; one second beyond, it is not."""
        end, slot = self.start + V.WINDOW, V.slots(self.start, self.now)

        def pair(i, **t):
            """Scheduled run i with other times: download started (a) and finished (b), signals started (c) and finished (d)."""
            runs = copy.deepcopy(self.runs)
            for name, (k, field) in dict(a=(0, "started"), b=(0, "finished"), c=(1, "started"), d=(1, "finished")).items():
                if name in t:
                    runs[2 * i + k][field] = t[name]
            moved = self.candles if "a" not in t else {k: t["a"] + SECOND if self.runs[2 * i]["started"] <= v <= self.runs[2 * i]["finished"] else v for k, v in self.candles.items()}
            return dict(runs=runs, candles=moved)
        close = slot[3].replace(minute=0)                                   # 18:00 of the 28th, for the run of 18:10
        limits = {
            "the signals end 30 minutes after the window": lambda x: pair(10, b=end + 28 * MIN, c=end + 28 * MIN, d=end + 30 * MIN + x),
            "the download starts 30 minutes after its time": lambda x: pair(4, a=slot[3] + 30 * MIN + x, b=slot[3] + 33 * MIN, c=slot[3] + 33 * MIN, d=slot[3] + 34 * MIN),
            "the signals start 10 minutes after the download": lambda x: pair(4, c=self.runs[8]["finished"] + 10 * MIN + x, d=self.runs[8]["finished"] + 12 * MIN),
            "the download starts when the candle closes": lambda x: pair(4, a=close - x),
            "the signals start when the download ends": lambda x: pair(4, c=self.runs[8]["finished"] - x),
            "the download ends at its scheduled time": lambda x: pair(4, a=slot[3] - 2 * MIN, b=slot[3] - x, c=slot[3], d=slot[3] + MIN),
        }
        for name, case in limits.items():
            self.assertEqual(self.verdict(**case(0 * SECOND))[:2], ("PASSED", []), name)
            self.assertEqual(self.verdict(**case(SECOND))[0], "FAILED", name)
        key = ("BTCUSDT", "4h", close - V.LENGTH["4h"])
        for at, beyond in ((self.runs[8]["started"], -SECOND), (self.runs[8]["finished"], SECOND)):
            self.assertEqual(self.verdict(candles=self.candles | {key: at})[0], "PASSED")
            self.failed("confirmed by another run", candles=self.candles | {key: at + beyond})
        self.assertEqual(self.verdict(now=end + 30 * MIN)[0], "PASSED")
        self.assertEqual(self.verdict(now=end + 30 * MIN - SECOND)[0], "NOT COMPLETE")

    def test_a_run_that_starts_at_the_very_end_is_judged(self):
        """At the first moment in which the window can pass, that run has had its 30 minutes."""
        end = self.start + V.WINDOW
        last = dict(run_id=99, job="update", for_run=None, started=end, finished=end + MIN, status="failed")
        self.failed("run 99 (update) failed", runs=[*self.runs, last], now=end + 30 * MIN)

    def test_runs_that_overlap(self):
        """With two downloads at once, nobody can say which one brought a candle."""
        a, b = self.runs[8], self.runs[9]
        twin = [dict(a, run_id=97, started=a["started"] + SECOND), dict(b, run_id=98, for_run=97)]
        work = [dict(w, run_id=98, after=w["through"]) for w in self.work if w["run_id"] == b["run_id"]]
        self.failed("overlap", runs=[*self.runs, *twin], work=[*self.work, *work])

    def test_the_schedule_is_the_approved_one(self):
        """With fewer hours in install_job.py, the window would ask for less."""
        self.assertEqual(V.DEMANDED, ((9, 30), (10, 10), (14, 10), (18, 10)))
        self.addCleanup(setattr, V, "TIMES", V.TIMES)
        V.TIMES = V.TIMES[:2]
        self.assertEqual(self.verdict()[2]["scheduled"], 10)
        self.failed("not the approved one")

    def extra(self, start, series=58, **signals):
        """The complete window, and one more download at `start` with its signals, that read so many series."""
        n = self.runs[-1]["run_id"]
        runs = [dict(run_id=n + 1, job="update", for_run=None, started=start, finished=start + 2 * MIN, status="ok"),
                dict(run_id=n + 2, job="signals", for_run=n + 1, started=start + 2 * MIN, finished=start + 3 * MIN, status="ok") | signals]
        through = {(w["pair"], w["tf"]): w["through"] for w in self.work}
        work = [dict(run_id=n + 2, pair=p, tf=tf, read=True, after=through[p, tf], through=through[p, tf]) for p, tf in V.SERIES[:series]]
        return dict(runs=[*self.runs, *runs], work=[*self.work, *work])

    def test_a_recent_run_proves_its_series_like_any_other(self):
        """Round 10: a run that starts at the very end, ends well and has no proof of its series, seen at the first moment allowed."""
        self.build(datetime(2026, 12, 27, 20, 24, tzinfo=V.HERE))
        end = self.start + V.WINDOW
        for started in (end, end - SECOND, end - 20 * MIN):
            for now in (end + 30 * MIN, end + 33 * MIN, end + timedelta(days=2)):
                for series in (0, 1, 57):
                    self.failed(f"read {series} of 58 series", now=now, **self.extra(started, series))
                self.assertEqual(self.verdict(now=now, **self.extra(started))[:2], ("PASSED", []))
        slow = dict(started=end + 28 * MIN, finished=end + 30 * MIN)          # the most recent that a signals run can be
        case = self.extra(end, 0, **slow)
        case["runs"][-2] |= {"finished": end + 28 * MIN}
        self.failed("read 0 of 58 series", now=end + 30 * MIN, **case)

    def test_what_is_known_to_be_wrong_is_said_at_once(self):
        """In the middle of the window, one minute after it happened. Only what has not ended yet may wait."""
        t = V.slots(self.start, self.now)[3] + 60 * MIN
        early = dict(now=t + 4 * MIN, runs=[r for r in self.runs if r["started"] < t])
        n = early["runs"][-1]["run_id"]

        def add(series=58, **signals):
            case = self.extra(t, series, **signals)
            return early | dict(runs=[*early["runs"], *case["runs"][-2:]], work=[w for w in self.work if w["run_id"] <= n] + case["work"][len(self.work):])
        self.assertEqual(self.verdict(**add())[:2], ("NOT COMPLETE", []))
        self.failed("read 0 of 58 series", **add(0))
        self.failed("(signals) failed", **add(0, status="failed"))
        self.failed("before its download ended", **add(started=t))
        self.assertEqual(self.verdict(**add(0, status="running", finished=None))[:2], ("NOT COMPLETE", []))       # it is still working
        self.failed("did not end", **(add(0, status="running", finished=None) | dict(now=t + 31 * MIN)))

    def test_the_verdict_does_not_depend_on_the_hour(self):
        """The same evidence, seen at the first moment allowed and a day later, gives the same verdict: nothing is forgiven for being
        recent. With one fault, with every two of them, and with none."""
        end = self.start + V.WINDOW
        base = self.extra(end)
        many = len(base["runs"])

        def run(i, **values):
            def change(case):
                case["runs"][i] = case["runs"][i] | {k: v(case["runs"][i]) if callable(v) else v for k, v in values.items()}
            return change

        def unread(i, series):
            def change(case):
                n, left = case["runs"][i]["run_id"], iter(range(58))
                case["work"] = [w for w in case["work"] if w["run_id"] != n or next(left) < series]
            return change
        faults = {}
        for i in (0, 1, 10, 11, many - 4, many - 3, many - 2, many - 1):     # the first, one in the middle, the last and the extra one
            faults |= {f"{i} failed": run(i, status="failed"), f"{i} going": run(i, status="running", finished=None), f"{i} without end": run(i, finished=None),
                       f"{i} ends before": run(i, finished=lambda r: r["started"] - MIN), f"{i} ends late": run(i, finished=end + 31 * MIN)}
            if i % 2:
                faults |= {f"{i} not tied": run(i, for_run=None), f"{i} read 0": unread(i, 0), f"{i} read 57": unread(i, 57), f"{i} early": run(i, started=lambda r: r["started"] - 3 * MIN)}
        names, seen = list(faults), 0
        for a in range(len(names)):
            for b in range(a, len(names)):
                case = dict(runs=list(base["runs"]), work=base["work"])
                faults[names[a]](case)
                if a != b:
                    faults[names[b]](case)
                verdicts = {self.verdict(now=now, **case)[0] for now in (end + 30 * MIN, end + 31 * MIN, end + 45 * MIN, end + timedelta(days=1))}
                self.assertEqual(verdicts, {"FAILED"}, (names[a], names[b]))
                seen += 1
        self.assertGreater(seen, 1500)
        self.assertEqual({self.verdict(now=now, **base)[0] for now in (end + 30 * MIN, end + 31 * MIN, end + timedelta(days=1))}, {"PASSED"})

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



class Hours(unittest.TestCase):
    """From the run of 10:10 of Wednesday 30 December to Friday 1 January at 10:12. The Mac is switched on at 9:05."""
    START = datetime(2026, 12, 30, 10, 12, 30, tzinfo=V.HERE)
    failed, verdict = Judge.failed, Judge.verdict

    def setUp(self):
        self.build()

    def build(self, on=(9, 5), took=3 * MIN, skip=(), more=()):
        """The Mac is on from `on` to 20:30. A run when it is switched on, that takes `took`, and those of the day. skip, more: (day, hour, minute)."""
        self.start, self.now = self.START, self.START + V.WINDOW + timedelta(hours=12)
        times = []
        for day in (30, 31, 32):
            d = datetime(2026, 12, 30, tzinfo=V.HERE) + timedelta(days=day - 30)
            boot = d.replace(hour=on[0], minute=on[1]) if day > 30 else d.replace(hour=9, minute=5)
            times.append((boot, boot, took if day > 30 else 3 * MIN))
            times += [(d.replace(hour=h, minute=m), boot, 3 * MIN) for h, m in V.DEMANDED if d.replace(hour=h, minute=m) > boot + (took if day > 30 else 3 * MIN) and (day, h, m) not in skip]
        times = sorted(times + [(datetime(2026, 12, 30, tzinfo=V.HERE) + timedelta(days=d - 30, hours=h, minutes=m), None, 3 * MIN) for d, h, m in more], key=lambda x: x[0])
        self.runs, self.work, self.candles, self.live, n, before = [], [], {}, [], 0, times[0][0] - timedelta(days=2)
        for t, boot, takes in times:
            self.runs += [dict(run_id=n + 1, job="update", for_run=None, started=t, finished=t + takes - MIN, status="ok", boot=boot), dict(run_id=n + 2, job="signals", for_run=n + 1, started=t + takes - MIN, finished=t + takes, status="ok", boot=None)]
            for pair, tf in V.SERIES:
                a, b = (max(c for c in V.closes(tf, u - timedelta(days=2), u)) - V.LENGTH[tf] for u in (before, t))
                self.work.append(dict(run_id=n + 2, pair=pair, tf=tf, read=True, after=a, through=b))
                self.candles |= {(pair, tf, c - V.LENGTH[tf]): t + takes - 2 * MIN for c in V.closes(tf, before, t)}
            n, before = n + 2, t

    def test_his_normal_days_pass_without_the_mac_at_night(self):
        verdict, problems, facts = self.verdict()
        self.assertEqual((verdict, problems), ("PASSED", []))
        self.assertEqual((facts["scheduled"], len(facts["good"]), facts["nights"], facts["treated"] == facts["candles"]), (8, 8, 2, True))
        self.assertEqual(facts["candles"], 29 * (3 + 3 + 3 + 3 + 2))              # 4h: 10, 14 and 18 of two days and two nights of three; 1d: two

    def test_a_missing_run_of_the_day_fails(self):
        for day, times in ((30, V.DEMANDED[2:]), (31, V.DEMANDED), (32, V.DEMANDED[:2])):
            for h, m in times:
                with self.subTest((day, h, m)):
                    self.build(skip=((day, h, m),))
                    self.failed(f"no good run for {'01-01' if day == 32 else f'12-{day}'} {h:02d}:{m:02d}")

    def test_a_failed_run_of_the_day_fails_even_if_the_next_one_repairs_it(self):
        for i, r in enumerate(self.runs):
            if self.start - 3 * MIN < r["started"] <= self.start + V.WINDOW:
                runs = copy.deepcopy(self.runs)
                runs[i]["status"] = "failed"
                self.assertEqual(self.verdict(runs=runs)[0], "FAILED")

    def test_the_night_has_30_minutes(self):
        self.build(took=30 * MIN)
        self.assertEqual(self.verdict()[:2], ("PASSED", []))
        self.build(took=30 * MIN + SECOND)
        self.failed("of the night, was not ready 30 minutes after the Mac was switched on")

    def test_the_thirty_minutes_count_from_the_boot_and_not_from_the_run(self):
        """Switched on at 9:01 and the first run at 9:25, slow: the run alone would look punctual."""
        self.build(on=(9, 25), took=8 * MIN)
        self.assertEqual(self.verdict()[0], "PASSED")
        runs = [r | ({"boot": r["started"].replace(hour=9, minute=1)} if r["started"].day == 31 and r["job"] == "update" else {}) for r in self.runs]
        self.failed("of the night, was not ready", runs=runs)

    def test_he_switches_it_on_too_late(self):
        self.build(on=(9, 59))
        self.assertEqual(self.verdict()[0], "PASSED")                       # the run of 9:30 has until 10:00
        self.build(on=(10, 1))
        self.failed("no good run for 12-31 09:30")

    def test_on_all_night_is_no_worse(self):
        self.build(more=((30, 22, 5), (31, 2, 5), (31, 6, 5), (31, 7, 10)))
        self.assertEqual(self.verdict()[:2], ("PASSED", []))

    def test_switched_on_before_nine(self):
        """At 8:40: the night has until 9:10, and a login that brings nothing is not saved by the run of 9:30."""
        self.build(on=(8, 40))
        self.assertEqual(self.verdict()[:2], ("PASSED", []))
        gone = {r["run_id"] for r in self.runs if r["started"].hour == 8}
        runs = [r for r in self.runs if r["run_id"] not in gone]
        moved = {k: v if v.hour != 8 else v.replace(hour=9, minute=31) for k, v in self.candles.items()}
        work = [w for w in self.work if w["run_id"] not in gone]
        for w in work:
            prev = [x for x in self.work if x["run_id"] in gone and x["run_id"] == w["run_id"] - 2 and (x["pair"], x["tf"]) == (w["pair"], w["tf"])]
            if prev:
                w["after"] = prev[0]["after"]
        self.failed("of the night, was not ready", runs=runs, work=work, candles=moved)

    def test_a_window_with_one_night_does_not_pass(self):
        self.START = datetime(2026, 12, 30, 9, 8, tzinfo=V.HERE)
        self.build()
        self.failed("the window holds 1 nights and 2 are asked for")

    def test_a_day_without_the_mac_fails(self):
        gone = {r["run_id"] for r in self.runs if r["started"].day == 31}
        self.failed("no run on the day of 12-31", runs=[r for r in self.runs if r["run_id"] not in gone], work=[w for w in self.work if w["run_id"] not in gone])

    def test_the_exempt_runs_are_fixed_and_only_those_of_the_night(self):
        for hours in V.INSTALLED:
            for h in set(hours) - set(V.DEMANDED):
                self.assertTrue(h < V.OPEN or h == (9, 5), h)
            self.assertLessEqual(set(V.DEMANDED), set(hours))
        for times, good in ((V.INSTALLED[0], True), (V.INSTALLED[1], True), (V.DEMANDED, False), (((9, 30),), False)):
            with mock.patch.object(V, "TIMES", times):
                self.assertEqual(self.verdict()[0] == "PASSED", good)

    def test_the_former_windows_do_not_pass_by_this_rule_either(self):
        """The first window of the owner, with its 7:10 missing and nothing else, stays failed: it is judged by its own rule, in its own file."""
        with mock.patch.object(V, "SCHEDULE", V.INSTALLED[0]):
            self.failed("no good run for 12-31 07:10")

if __name__ == "__main__":
    unittest.main()
