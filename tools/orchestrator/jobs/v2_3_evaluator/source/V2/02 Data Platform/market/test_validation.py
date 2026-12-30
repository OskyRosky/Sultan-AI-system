"""The 48 hours of criterion 9: it passes with proof, and with nothing less. No database.

`Judge` are the tests of rounds 7 to 11, unchanged, with the five runs that were asked for then: everything that did not change still holds.
`Hours` are those of the owner's hours: four runs of the day, and the night brought in 30 minutes."""
import copy
import hashlib
import inspect
import multiprocessing
import plistlib
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import install_job
import signals_evidence as S
import update_market
import validation as V

START = datetime(2026, 12, 28, 7, 13, tzinfo=V.HERE)
DEMANDED = V.demanded(V.INSTALLED[0])
MIN, SECOND = timedelta(minutes=1), timedelta(seconds=1)


def attempts_of(runs):
    """What the log would say, if launchd had made all these downloads."""
    out = []
    for r in (r for r in runs if r["job"] == "update"):
        both = [r, *(s for s in runs if s["job"] == "signals" and s["for_run"] == r["run_id"])]
        states = {x["status"] for x in both}
        ends = [x["finished"] for x in both if x["finished"]]
        out.append(dict(started=r["started"], ended=max(ends) if ends and "running" not in states else None, result=None if "running" in states or len(both) == 1 else "ok" if states == {"ok"} else "failed"))
    return out


def together(page, name):
    """For two processes at once."""
    try:
        S.save(Path(page), f"- Verdict: FAILED, final\n- Opening run: 13\n{name}\n{{COUNTS}} {{COUNTS_SHA}}\n", f"counts of {name}\n", True, 13)
    except SystemExit:
        pass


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
            self.runs.append(dict(run_id=n + 1, job="update", for_run=None, started=t, finished=t + 2 * MIN, status="ok", boot=start - (4 * MIN if t < start else timedelta(days=3))))       # the first one, in the start of the session
            self.runs.append(dict(run_id=n + 2, job="signals", for_run=n + 1, started=t + 2 * MIN, finished=t + 3 * MIN, status="ok"))
            for pair, tf in V.SERIES:
                a, b = (max((c for c in V.closes(tf, u - timedelta(days=2), u)), default=None) - V.LENGTH[tf] for u in (before, t))
                self.work.append(dict(run_id=n + 2, pair=pair, tf=tf, read=True, after=a, through=b))
                for c in V.closes(tf, before, t):
                    self.candles[pair, tf, c - V.LENGTH[tf]] = t + MIN
            n, before = n + 2, t

    def verdict(self, **more):
        long_ago = self.start - timedelta(days=3)
        a = dict(start=self.start, now=self.now, runs=self.runs, work=self.work, candles=self.candles, live=self.live, doubts=[], installed={}, again={}, held=[]) | more
        a["runs"] = [r if r["job"] != "update" or "boot" in r else r | dict(boot=long_ago) for r in a["runs"]]
        a = dict(attempts=attempts_of(a["runs"]), boots=[long_ago, *{r["boot"] for r in a["runs"] if r.get("boot")}]) | a
        a = dict(offs=[b.replace(hour=0, minute=0, second=0) for b in a["boots"]]) | a      # switched off the evening before
        if a["installed"] is not None:                                 # what is not said, as it should be
            a["installed"] = dict(times=V.TIMES, loaded=V.TIMES, since=long_ago, alike=True, runs=sum(x.get("until", x["started"]) >= max(a["boots"], default=self.now) for x in a["attempts"])) | a["installed"]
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
        runs[12]["boot"] = runs[12]["started"] - MIN                         # and the run says so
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
        slot = V.slots(self.start, self.now)

        def pair(i, **t):
            """Scheduled run i with other times: download started (a) and finished (b), signals started (c) and finished (d)."""
            runs = copy.deepcopy(self.runs)
            for name, (k, field) in dict(a=(0, "started"), b=(0, "finished"), c=(1, "started"), d=(1, "finished")).items():
                if name in t:
                    runs[2 * i + k][field] = t[name]
            if "a" in t:
                runs[2 * i]["boot"] = t["a"] - MIN                          # one that starts before its time is only good if the Mac had just been switched on
            moved = self.candles if "a" not in t else {k: t["a"] + SECOND if self.runs[2 * i]["started"] <= v <= self.runs[2 * i]["finished"] else v for k, v in self.candles.items()}
            return dict(runs=runs, candles=moved)
        close = slot[3].replace(minute=0)                                   # 18:00 of the 28th, for the run of 18:10
        limits = {
            "the signals end 30 minutes after their download starts": lambda x: pair(10, d=slot[9] + 30 * MIN + x, c=slot[9] + 9 * MIN, b=slot[9] + 9 * MIN),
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
        end = self.start + V.WINDOW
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
        self.assertEqual(DEMANDED, ((9, 30), (10, 10), (14, 10), (18, 10)))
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

    def test_a_series_corrected_after_the_window_waits(self, *_):
        """Codex's: neither is it a failure of the window nor is it left out, because another fault could be behind it."""
        self.assertEqual(self.verdict(held=["BTCUSDT 4h: a doubt"])[:2], ("NOT COMPLETE", []))
        self.assertEqual(self.verdict(held=["BTCUSDT 4h: a doubt"])[2]["held"], ["BTCUSDT 4h: a doubt"])
        self.failed("another", held=["BTCUSDT 4h: a doubt"], doubts=["another"])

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
            times += [(d.replace(hour=h, minute=m), boot, 3 * MIN) for h, m in DEMANDED if d.replace(hour=h, minute=m) > boot + (took if day > 30 else 3 * MIN) and (day, h, m) not in skip]
        times = sorted(times + [(datetime(2026, 12, 30, tzinfo=V.HERE) + timedelta(days=d - 30, hours=h, minutes=m), datetime(2026, 12, 30, 9, 5, tzinfo=V.HERE), 3 * MIN) for d, h, m in more], key=lambda x: x[0])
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
        for day, times in ((30, DEMANDED[2:]), (31, DEMANDED), (32, DEMANDED[:2])):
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
        self.failed("the window holds 1 whole nights and 2 are asked for")

    def test_a_window_that_starts_inside_a_night_does_not_count_it(self):
        """Codex's: a sound opening run that ends at 22:05, after the first close of the night."""
        self.build(more=((30, 22, 2),))
        self.start, self.now = datetime(2026, 12, 30, 22, 5, tzinfo=V.HERE), datetime(2027, 1, 2, 9, tzinfo=V.HERE)
        self.failed("the window holds 1 whole nights and 2 are asked for")
        self.assertEqual(len(V.whole_nights(datetime(2026, 12, 30, 21, 59, 59, tzinfo=V.HERE), datetime(2027, 1, 1, 18, 10, tzinfo=V.HERE))), 2)
        self.assertEqual(len(V.whole_nights(datetime(2026, 12, 30, 22, tzinfo=V.HERE), datetime(2027, 1, 1, 18, 10, tzinfo=V.HERE))), 1)

    def night(self, boot, more=(), took=8 * MIN):
        """The first run of the 31st at 9:25, that brings the night at 9:33. boot: the one of that run. more: other boots of the list of the system."""
        self.build(on=(9, 25), took=took)
        runs = [r | (dict(boot=boot) if r["job"] == "update" and r["started"].day == 31 else {}) for r in self.runs]
        return dict(runs=runs, boots=[self.START - timedelta(days=3), *more, *{r["boot"] for r in runs if r.get("boot")}])

    def test_the_boot_of_that_morning_whatever_happened_after(self):
        at = lambda h, m, day=31: datetime(2026, 12, day, h, m, tzinfo=V.HERE)  # noqa: E731
        for boot, others in ((at(5, 59), ()), (at(0, 0), ()), (at(9, 20), (at(9, 1),)), (at(9, 20), (at(5, 30), at(7, 0)))):       # before 6:00, and a reboot that would hide the first one
            self.failed("of the night, was not ready", **self.night(boot, others))
        self.failed("of the night, was not ready", **self.night(datetime(2026, 12, 31, 9, 3, 1, tzinfo=V.HERE), (at(9, 2),)))
        exact = datetime(2026, 12, 31, 9, 3, 1, tzinfo=V.HERE)               # Codex's: the list says 9:03 and the run 9:03:01, and they are the same boot
        self.assertEqual(self.verdict(**self.night(exact, (at(9, 3),), took=8 * MIN + SECOND))[:2], ("PASSED", []))      # exactly 30 minutes
        self.failed("of the night, was not ready", **self.night(exact, (at(9, 3),), took=8 * MIN + 2 * SECOND))
        self.failed("of the night, was not ready", **self.night(exact, (at(9, 3), at(9, 3)), took=8 * MIN + SECOND))      # two of that minute: one is another boot
        for boot, others in ((at(9, 3), ()), (at(9, 20), (at(9, 4),))):         # exactly 30 minutes
            self.assertEqual(self.verdict(**self.night(boot, others))[:2], ("PASSED", []), (boot, others))

    def test_on_since_the_day_before(self):
        """On or asleep: the night can be in time, and 7:10 has to have its word all the same."""
        self.assertEqual(self.verdict(**self.night(datetime(2026, 12, 30, 21, 0, tzinfo=V.HERE)))[1], ["nothing says what happened at 12-31 07:10 Costa Rica: the Mac was on, or nothing says that it was off, and its log has no start"])

    def test_without_evidence_of_the_boot_nothing_is_supposed(self):
        early = datetime(2026, 12, 31, 9, 24, tzinfo=V.HERE)
        self.failed("nothing says when the Mac was switched on", **self.night(None))
        for boots in ([], [early]):                                         # a list that does not go back to before that day
            self.failed("nothing says when the Mac was switched on", **(self.night(early) | dict(boots=boots)))

    def test_switched_on_before_a_close_the_30_minutes_are_the_same(self):
        """The rule as it was written: from the start of the day, and nothing gives more time. With the Mac on since 5:00, the candle of 6:00 cannot be in time."""
        self.build(on=(9, 5), more=((31, 6, 20),))
        runs = [r | (dict(boot=r["started"].replace(hour=5, minute=0)) if r["job"] == "update" and r["started"].day == 31 else {}) for r in self.runs]
        self.failed("of the night, was not ready", runs=runs)      # the one of 22:00 had until 5:30
        _, problems, _ = self.verdict(runs=runs)
        self.assertTrue(any("and 82 candles more of the night" in p for p in problems), problems)       # the 87: 29 of 22:00, of 2:00 and of 6:00

    def test_a_day_without_the_mac_fails(self):
        gone = {r["run_id"] for r in self.runs if r["started"].day == 31}
        self.failed("no run on the day of 12-31", runs=[r for r in self.runs if r["run_id"] not in gone], work=[w for w in self.work if w["run_id"] not in gone])

    def test_the_exempt_runs_are_fixed_and_only_those_out_of_his_hours(self):
        self.assertEqual([set(x) - set(V.demanded(x)) for x in V.INSTALLED], [{(7, 10)}, set()])
        self.assertEqual(V.demanded(((8, 59), (9, 0), (20, 30), (20, 31))), ((9, 0), (20, 30)))

    def test_the_run_of_9_05_is_asked_for_when_it_is_installed(self):
        """Codex's: it is inside the owner's hours, so the night brought in time does not replace it."""
        times = V.INSTALLED[1]
        with mock.patch.object(V, "TIMES", times):
            self.build()
            self.assertEqual(self.verdict()[:2], ("PASSED", []))
            self.assertEqual(self.verdict()[2]["scheduled"], 10)
            self.build(on=(9, 36))
            self.failed("no good run for 12-31 09:05")
        self.assertEqual(self.verdict()[0], "PASSED")                       # with the schedule of today, the same day is good

    def test_what_is_judged_is_the_schedule_that_launchd_has(self):
        ok, before = V.TIMES, self.START - timedelta(days=1)
        self.failed("is not the one of install_job.py", installed=dict(alike=False))
        self.failed("not an approved one", installed=dict(times=(*ok, (-1, -1)), loaded=(*ok, (-1, -1))))      # one more, of some days only
        self.assertEqual(self.verdict(installed=dict(times=ok[::-1], loaded=ok, since=self.START))[:2], ("PASSED", []))
        for what, text in ((None, "is not an approved one"), (dict(times=(), loaded=(), since=before), "is not an approved one"), (dict(times=ok[1:], loaded=ok[1:], since=before), "is not an approved one"),
                           (dict(times=(*ok, (12, 0)), loaded=(*ok, (12, 0)), since=before), "is not an approved one"), (dict(times=ok, loaded=ok[1:], since=before), "has not loaded"), (dict(times=ok, loaded=(), since=before), "has not loaded"),
                           (dict(times=ok, loaded=ok, since=self.START + SECOND), "was installed after the window began"), (dict(times=V.INSTALLED[1], loaded=V.INSTALLED[1], since=before), "install_job.py is not the approved one that is installed")):
            with self.subTest(what):
                self.failed(text, installed=what)

    def test_a_start_of_the_job_that_never_reached_the_database(self):
        """PostgreSQL stopped: there is no row of any run, and the log says it. Exempt or not."""
        for at in (datetime(2026, 12, 31, 7, 10, tzinfo=V.HERE), datetime(2026, 12, 31, 14, 12, tzinfo=V.HERE)):
            for result, text in (("failed", "failed, says its log"), (None, "did not end, says its log")):
                self.failed(text, attempts=attempts_of(self.runs) + [dict(started=at, ended=at if result else None, result=result)])
        for at, result in ((self.start - MIN, "failed"), (self.start + V.WINDOW + SECOND, "failed"), (datetime(2026, 12, 31, 14, 11, tzinfo=V.HERE), "busy")):      # out of the window, or one that found another working
            self.assertEqual(self.verdict(attempts=attempts_of(self.runs) + [dict(started=at, ended=at, result=result)])[:2], ("PASSED", []))

    def test_a_download_by_hand_is_not_the_run_of_any_time(self):
        """Codex's: with the Mac already on, one by hand from 9:20 to 9:32, and the run of 9:30 did not take place."""
        self.build(skip=((31, 9, 30),), more=((31, 9, 28),))
        hand = datetime(2026, 12, 31, 9, 28, tzinfo=V.HERE)
        runs = [r | (dict(boot=hand.replace(minute=5)) if r["job"] == "update" and r["started"] == hand else {}) for r in self.runs]
        log = [a for a in attempts_of(runs) if a["started"] != hand]
        self.failed("no good run for 12-31 09:30", runs=runs, attempts=log)
        late = [r | {k: r[k] + 4 * MIN for k in ("started", "finished")} if r["started"].day == 31 and r["started"].hour == 9 and r["started"].minute >= 28 else r for r in runs]      # by hand and after 9:30
        self.failed("no good run for 12-31 09:30", runs=late, attempts=log)
        self.assertEqual(self.verdict(runs=runs)[:2], ("PASSED", []))      # the same one, if launchd had made it on switching on
        two = attempts_of(runs)                                            # Codex's: by hand, beside a start of launchd that found it working, that failed, or that is of another moment
        mine = next(a for a in two if a["started"] == hand)
        for false in (dict(result="busy"), dict(result="failed"), dict(result=None, ended=None), dict(started=hand - 11 * SECOND), dict(started=hand + 11 * SECOND), dict(ended=mine["ended"] + 11 * SECOND), dict(ended=mine["ended"] - 11 * SECOND)):
            with self.subTest(false):
                self.failed("no good run for 12-31 09:30", runs=runs, attempts=[a | false if a is mine else a for a in two])
        self.assertEqual(self.verdict(runs=runs, attempts=[a | dict(started=hand + 10 * SECOND, ended=mine["ended"] - 10 * SECOND) if a is mine else a for a in two])[:2], ("PASSED", []))
        old = [r | (dict(boot=hand - timedelta(minutes=31)) if r["job"] == "update" and r["started"] == hand else {}) for r in self.runs]
        self.failed("no good run for 12-31 09:30", runs=old)               # and neither one of launchd that has nothing to do with it

    def test_the_run_that_opens_the_window_is_of_launchd_too(self):
        opens = next(r for r in self.runs if r["job"] == "signals" and r["finished"] >= self.start)
        n = next(i for i, a in enumerate(attempts_of(self.runs)) if a["ended"] == opens["finished"])
        for other in ([], [dict(attempts_of(self.runs)[n], result="failed")]):
            log = attempts_of(self.runs)
            self.failed("was not started by launchd", attempts=log[:n] + other + log[n + 1:])

    def test_the_run_that_opens_the_window_is_in_time(self):
        """Codex's: the one of 10:10 did not take place, and another of launchd at 10:45 opens the window."""
        def opening(at):
            self.build(skip=((30, 10, 10),), more=((30, *at),))
            self.start = datetime(2026, 12, 30, *at, tzinfo=V.HERE) + 3 * MIN
            return self.verdict()[:2]
        self.assertEqual(opening((10, 40)), ("PASSED", []))
        verdict, problems = opening((10, 45))
        self.assertEqual((verdict, [p for p in problems if "is late" in p]), ("FAILED", ["the run that opens the window is late: it is of no scheduled time and of no start of the session"]))
        self.build(skip=((30, 10, 10),), more=((30, 10, 45),))
        self.start = datetime(2026, 12, 30, 10, 48, tzinfo=V.HERE)
        runs = [r | (dict(boot=r["started"] - 30 * MIN) if r["job"] == "update" and r["started"].day == 30 and r["started"].hour == 10 else {}) for r in self.runs]
        self.assertEqual(self.verdict(runs=runs)[:2], ("PASSED", []))      # the Mac had just been switched on again
        self.build(skip=((30, 9, 30), (30, 10, 10)), more=((30, 10, 45),))
        self.start = datetime(2026, 12, 30, 10, 48, tzinfo=V.HERE)
        self.assertIn("is late", " ".join(self.verdict()[1]))               # Codex's: the first one of the day, with the Mac on since the day before

    def test_the_start_of_the_log_has_the_same_limit(self):
        """Codex's: the database says 14:40:00 and the log 14:40:01."""
        limit = datetime(2026, 12, 31, 14, 40, tzinfo=V.HERE)
        slot = datetime(2026, 12, 31, 14, 10, tzinfo=V.HERE)
        early = [a | (dict(started=slot - SECOND) if a["started"] == slot else {}) for a in attempts_of(self.runs)]
        self.assertNotEqual(early, attempts_of(self.runs))
        self.failed("no good run for 12-31 14:10", attempts=early)          # Codex's: its log says that it began before its time
        self.build(skip=((31, 14, 10),), more=((31, 14, 40),))
        log = attempts_of(self.runs)
        self.assertEqual(self.verdict()[:2], ("PASSED", []))
        self.failed("no good run for 12-31 14:10", attempts=[a | (dict(started=limit + SECOND) if a["started"] == limit else {}) for a in log])

    def test_a_start_of_a_later_boot_says_nothing_of_before(self):
        """Codex's: on all night, the start of 7:10 dies without a word, off at 7:11, and on again at 7:20 with a good run."""
        day = lambda d, h, m: datetime(2026, 12, 30, h, m, tzinfo=V.HERE) + timedelta(days=d - 30)  # noqa: E731
        for on, took in (((7, 20), 3 * MIN), ((7, 35), 10 * MIN)):
            self.build(on=on, took=took)
            runs = [x | (dict(boot=day(31, 7, 20)) if x["job"] == "update" and x["started"].day == 31 else {}) for x in self.runs]
            self.failed("nothing says what happened at 12-31 07:10", runs=runs, boots=[self.START - timedelta(days=3), day(30, 9, 5), day(31, 7, 20), day(32, *on)], offs=[day(29, 20, 30), day(31, 7, 11), day(31, 20, 30)])
        self.assertEqual(V.without_a_word(self.start, self.start + V.WINDOW, V.TIMES, [day(30, 9, 5), day(31, 7, 20)], [day(30, 20, 30)], []), [day(32, 7, 10)])      # off all night: that day it is known

    def test_a_run_has_30_minutes_with_its_signals(self):
        """Codex's: it starts at 14:10 and its signals end at 15:00."""
        slot = datetime(2026, 12, 31, 14, 10, tzinfo=V.HERE)
        n = next(x["run_id"] for x in self.runs if x["job"] == "update" and x["started"] == slot)
        ends = lambda t: [x | (dict(finished=t) if x["for_run"] == n else {}) for x in self.runs]  # noqa: E731
        self.assertEqual(self.verdict(runs=ends(slot + 30 * MIN))[:2], ("PASSED", []))
        for late in (30 * MIN + SECOND, 50 * MIN):
            self.failed(f"run {n} (update) and its signals took more than 30 minutes", runs=ends(slot + late))

    def test_the_opening_run_has_both_of_its_moments_at_its_time(self):
        """Codex's: the log says 10:10:00 and the database 10:09:59, or the other way."""
        log, slot = attempts_of(self.runs), datetime(2026, 12, 30, 10, 10, tzinfo=V.HERE)
        for runs, attempts in ((True, False), (False, True)):
            self.failed("the run that opens the window is late", runs=[x | (dict(started=slot - SECOND) if runs and x["started"] == slot else {}) for x in self.runs], attempts=[x | (dict(started=slot - SECOND) if attempts and x["started"] == slot else {}) for x in log])

    def test_what_the_log_says_has_to_be_in_the_database(self):
        """Codex's: a start of 7:10 that ended well or found another one working, by its log, and nothing of it in the database."""
        at = datetime(2026, 12, 31, 7, 10, tzinfo=V.HERE)
        for a, text in ((dict(started=at, ended=at + MIN, result="ok"), "has no sound run in the database"), (dict(started=at, ended=at, result="busy"), "there is no sound run of that moment")):
            self.failed(text, attempts=[*attempts_of(self.runs), a])
        yesterday = [r | (dict(boot=self.START.replace(hour=9, minute=5, second=0)) if r["job"] == "update" else {}) for r in self.runs]
        self.failed("of the night, was not ready", runs=yesterday, attempts=[*attempts_of(yesterday), dict(started=at, ended=at + MIN, result="ok")])      # and the day began there

    def test_with_the_mac_on_an_exempt_time_leaves_a_word(self):
        """Codex's: a start of 7:10 that dies without writing, and the Mac is switched off before anybody looks."""
        day = lambda d, h, m: datetime(2026, 12, 30, h, m, tzinfo=V.HERE) + timedelta(days=d - 30)  # noqa: E731
        long_ago, usual = self.START - timedelta(days=3), [day(d, 9, 5) for d in (30, 31, 32)]
        off = dict(boots=[long_ago, *usual], offs=[day(d, 20, 30) for d in (29, 30, 31)])
        self.assertEqual(self.verdict(**off)[:2], ("PASSED", []))           # off at night: nothing was going to start
        self.failed("nothing says what happened at 12-31 07:10", **(off | dict(offs=[day(31, 20, 30)])))
        self.failed("nothing says what happened at 12-31 07:10", **(off | dict(boots=[*off["boots"], day(31, 6, 0)], offs=[day(29, 20, 30), day(31, 7, 10), day(31, 20, 30)])))      # Codex's: switched off in the minute of the run, before or after it
        self.failed("nothing says what happened at 12-31 07:10", **(off | dict(boots=[long_ago, day(31, 5, 0), *usual])))
        for boot in (day(31, 7, 9), day(31, 7, 9) + 20 * SECOND):           # Codex's: off and on again in the minute before it
            self.failed("nothing says what happened at 12-31 07:10", **(off | dict(boots=[*off["boots"], day(31, 6, 0), boot], offs=[*off["offs"], day(31, 7, 9)])))
        self.assertEqual(V.without_a_word(self.start, self.start + V.WINDOW, V.TIMES, [*off["boots"], day(31, 6, 0)], [*off["offs"], day(31, 7, 9)], []), [])      # and off until then
        for minute, silent in ((10, []), (40, []), (41, [day(31, 7, 10)])):       # Codex's: one of 8:40 says nothing of the one of 7:10
            log = [dict(started=day(31, 7, minute)), dict(started=day(32, 7, 10))]
            self.assertEqual(V.without_a_word(self.start, self.start + V.WINDOW, V.TIMES, [long_ago], [], log), silent)
        self.build(more=((31, 7, 10), (32, 7, 10)))
        self.assertEqual(V.without_a_word(self.start, self.start + V.WINDOW, V.TIMES, [long_ago], [], attempts_of(self.runs)), [])

    def test_a_boot_after_its_own_run_is_no_evidence(self):
        first = datetime(2026, 12, 31, 9, 25, tzinfo=V.HERE)
        self.failed("nothing says when the Mac was switched on", **self.night(first + SECOND))
        self.assertEqual(self.verdict(**self.night(first))[:2], ("PASSED", []))

    def test_a_boot_after_an_earlier_start_does_not_begin_the_day_again(self):
        """Codex's: on since the day before, a start of the log at 6:00:01 whose run says 5:59:55, and switched on again at 7:10."""
        day = datetime(2026, 12, 31, tzinfo=V.HERE)
        first, boot = dict(job="update", started=day + timedelta(hours=7, minutes=12), boot=day + timedelta(hours=7, minutes=10)), day + timedelta(hours=7, minutes=10)
        log = [dict(started=day + timedelta(hours=6, seconds=1))]
        args = day + timedelta(hours=9), [first], [day - timedelta(hours=12), boot]
        self.assertEqual((V.switched_on(*args, log), V.switched_on(*args, [])), ((day + timedelta(hours=6, seconds=1), None), (boot, None)))

    def test_a_correction_is_of_the_window_or_not(self):
        """Codex's: one after the end gives the same window without its second read and with it."""
        first, second = self.start + MIN, self.start + timedelta(hours=5)
        k = ("BTCUSDT", "4h", self.start)
        one, two = first + MIN, first + 2 * MIN
        for (confirmed, before, last, later), wanted in {(first, None, None, False): (first, {}), (None, None, None, False): (None, {}), (None, None, None, True): (first, {}), (second, None, None, True): (first, {}), (None, one, two, False): (None, {}),
                                                         (second, one, two, False): (first, {k: (second, one, two)}), (second, one, one, True): (None, {}), (None, one, one, True): (None, {})}.items():
            self.assertEqual(S.as_it_was([(*k, confirmed, first, before, last, later)]), ({k: wanted[0]}, wanted[1]), (confirmed, before, last, later))

    test_a_series_corrected_after_the_window_waits = Judge.test_a_series_corrected_after_the_window_waits

    def test_a_candle_of_the_night_corrected_before_its_limit(self):
        """Codex's: what was ready at 9:08 is corrected before 9:35. The new values have the same limit."""
        key = next(k for k, v in self.candles.items() if k[1] == "4h" and v.day == 31 and v.hour == 9)
        limit = datetime(2026, 12, 31, 9, 35, tzinfo=V.HERE)
        later, soon = datetime(2026, 12, 31, 10, 11, tzinfo=V.HERE), datetime(2026, 12, 31, 9, 31, tzinfo=V.HERE)
        verdict = lambda *a, **more: self.verdict(again={key: a}, **more)[:2]  # noqa: E731
        self.assertEqual(verdict(later, limit + SECOND, limit + SECOND), ("PASSED", []))      # corrected after the limit: at the limit it was ready
        self.assertEqual(verdict(soon, limit - 4 * MIN, limit - 4 * MIN), ("PASSED", []))     # in the run of 9:30, that ends at 9:33
        for a in ((later, limit, limit), (soon, limit - 5 * MIN, limit + SECOND)):            # Codex's; and corrected twice, the last time after the limit
            self.failed("of the night, was not ready", again={key: a})
        ends = lambda t: [x | (dict(finished=t) if x["job"] == "signals" and x["started"] == datetime(2026, 12, 31, 9, 32, tzinfo=V.HERE) else {}) for x in self.runs]  # noqa: E731
        self.assertEqual(verdict(soon, soon, soon, runs=ends(limit)), ("PASSED", []))         # exactly 30 minutes
        self.failed("of the night, was not ready", again={key: (soon, soon, soon)}, runs=ends(limit + SECOND))

    def test_a_candle_corrected_after_its_second_read(self):
        """Codex's: what was final at first is not what is there now. The new values need their own second read, in a sound run that treats them."""
        key = next(k for k, v in self.candles.items() if v.day == 30 and v > self.start)
        inside, end = next(r for r in self.runs if r["job"] == "update" and r["started"].day == 31), self.start + V.WINDOW
        night = self.candles[key] + timedelta(hours=1)
        self.assertEqual(self.verdict(again={key: (inside["started"] + MIN, night, night)})[:2], ("PASSED", []))
        self.failed("was corrected, and no sound run confirmed its new values", again={key: (inside["started"] - MIN, night, night)})
        self.failed("was corrected, and no sound run confirmed its new values", again={key: (end + V.MARGIN + SECOND, night, night)})
        own = next(r["run_id"] for r in self.runs if r["for_run"] == inside["run_id"])       # Codex's: that run read the series, and only up to an earlier candle
        short = [w | (dict(after=key[2] - 8 * timedelta(hours=1), through=key[2] - 4 * timedelta(hours=1)) if (w["run_id"], w["pair"], w["tf"]) == (own, *key[:2]) else {}) for w in self.work]
        self.failed("was corrected, and no sound run confirmed its new values", again={key: (inside["started"] + MIN, night, night)}, work=short)

    def test_launchd_and_the_log_count_the_same_starts(self):
        """Codex's: a start that dies without a word, or a schedule put and taken away in the middle, that begins the count again."""
        boot = max(r["boot"] for r in self.runs if r["boot"])
        told = sum(a["started"] >= boot for a in attempts_of(self.runs))
        self.assertGreater(told, 1)
        self.assertEqual(self.verdict(installed=dict(runs=told))[:2], ("PASSED", []))
        for n in (told + 1, told - 1, 0, None):
            self.failed(f"launchd counts {n} starts of the job and its log tells {told}", installed=dict(runs=n))
        later = [self.START - timedelta(days=3), *{r["boot"] for r in self.runs if r["boot"]}, self.start + V.WINDOW + MIN]
        self.assertEqual(self.verdict(installed=dict(runs=0), boots=later)[:2], ("PASSED", []))      # switched on again after the window: that count is of others

    def test_an_error_without_an_hour_fails_if_it_can_be_of_the_window(self):
        end = self.start + V.WINDOW
        for a, b, wanted in ((self.start - MIN, self.start + MIN, "FAILED"), (end - MIN, V.NEVER, "FAILED"), (self.start - 2 * MIN, self.start - MIN, "PASSED"), (end + MIN, V.NEVER, "PASSED")):
            lost = dict(started=a, until=b, ended=None, result="failed")
            self.assertEqual(self.verdict(attempts=[*attempts_of(self.runs), lost])[0], wanted, (a, b))

    def test_the_former_windows_do_not_pass_by_this_rule_either(self):
        """The first window of the owner, with its 7:10 missing and nothing else, stays failed: it is judged by its own rule, in its own file."""
        with mock.patch.object(V, "SCHEDULE", V.INSTALLED[0]):
            self.failed("no good run for 12-31 07:10")


LOG = """[2026-12-31T13:10:04.000+00:00] start, 29 assets, 4h and 1d
[2026-12-31T13:10:05.000+00:00] BTCUSDT spot 4h: FAILED
[2026-12-31 07:10:06] 1 downloads failed, trying again in 60 s
[2026-12-31T13:11:06.000+00:00] start, 29 assets, 4h and 1d
[2026-12-31 07:12:00] another update is running; nothing to do
[2026-12-31 07:12:30] RESULT: OK, 29 assets up to date
[2026-12-31 09:30:03] PROBLEM: OperationalError: connection refused
[2026-12-31 09:30:04] RESULT: FAILED
[2026-12-31T16:10:04.000+00:00] start, 29 assets, 4h and 1d
[2026-12-31 10:11:00] 29 new candles, 0 corrected
Traceback (most recent call last):
  File "update_market.py", line 1, in <module>
KeyboardInterrupt
[2026-12-31T20:10:04.000+00:00] start, 29 assets, 4h and 1d
"""


class Evidence(unittest.TestCase):
    """What is read from the Mac, and how it is written. Invented texts, in a temporary folder."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.page, self.csv = self.folder / "V2_3_OPERATION_WINDOW_3.md", lambda text: self.folder / f"V2_3_OPERATION_WINDOW_3_COUNTS-{hashlib.sha256(text.encode()).hexdigest()[:12]}.csv"

    def test_the_log(self):
        at = lambda *x: datetime(2026, 12, 31, *x, tzinfo=V.HERE)  # noqa: E731
        self.assertEqual([(a["started"], a["ended"], a["result"]) for a in V.log_attempts(LOG)],
                         [(at(7, 10, 4), at(7, 12, 30), "ok"), (at(7, 12), at(7, 12), "busy"), (at(9, 30, 3), at(9, 30, 4), "failed"), (at(10, 10, 4), None, "failed"), (at(14, 10, 4), None, None)])
        self.assertEqual(V.log_attempts(""), [])

    def test_only_a_real_retry_is_the_same_start(self):
        """Codex's: it says that it will try again and dies, and hours later another one begins and ends well."""
        self.assertEqual((V.RETRIES, V.PAUSE), (update_market.TRIES - 1, update_market.PAUSE * SECOND))
        T0 = datetime(2026, 12, 31, 9, 30, tzinfo=V.HERE)

        def log(*waits):
            """Beginnings, each so many seconds after the one before said that it would try again; and the last one ends well."""
            t, out = T0, []
            for w in waits:
                out += [f"[{t.astimezone(timezone.utc).isoformat(timespec='milliseconds')}] start, 29 assets, 4h and 1d", f"[{t:%Y-%m-%d %H:%M:%S}] 1 downloads failed, trying again in 60 s"]
                t += timedelta(seconds=w)
            return "\n".join([*out, f"[{t.astimezone(timezone.utc).isoformat(timespec='milliseconds')}] start, 29 assets, 4h and 1d", f"[{t:%Y-%m-%d %H:%M:%S}] RESULT: OK, 29 assets up to date"])
        for waits, wanted in (((60,), ["ok"]), ((70,), ["ok"]), ((60, 61), ["ok"]), ((71,), [None, "ok"]), ((57,), [None, "ok"]), ((16800,), [None, "ok"]), ((60, 60, 60), [None, "ok"]), ((60, 3600), [None, "ok"])):
            self.assertEqual([a["result"] for a in V.log_attempts(log(*waits))], wanted, waits)

    def test_an_error_before_the_first_line_is_a_start_that_died(self):
        """Codex's: Python stops before the job can say its hour."""
        ok = "[2026-12-31 {}] RESULT: OK, 29 assets up to date\n"
        broken = 'Traceback (most recent call last):\n  File "update_market.py"\nModuleNotFoundError: x\n'
        at = lambda *x: datetime(2026, 12, 31, *x, tzinfo=V.HERE)  # noqa: E731
        got = V.log_attempts(ok.format("09:31:00") + broken + ok.format("14:11:00") + broken)
        self.assertEqual([(a["started"], a.get("until"), a["result"]) for a in got], [(at(9, 31), None, "ok"), (at(9, 31), at(14, 11), "failed"), (at(14, 11), None, "ok"), (at(14, 11), V.NEVER, "failed")])
        self.assertEqual([a["result"] for a in V.log_attempts(broken + ok.format("14:11:00"))], ["failed", "ok"])
        self.assertEqual([a["result"] for a in V.log_attempts(broken)], ["failed"])

    def test_the_schedule_and_the_boots(self):
        self.assertEqual(S.loaded('x = { descriptor = {\n "Minute" => 10\n "Hour" => 7\n }\n } y = { descriptor = { "Hour" => 9 "Minute" => 30 } } z = { descriptor = { "Day" => 1 } } w = { descriptor = { "Weekday" => 1 "Hour" => 9 "Minute" => 30 } }'), [(7, 10), (9, 30), (-1, -1), (-1, -1)])
        now = datetime(2027, 1, 1, 10, 30, tzinfo=V.HERE)
        text = "reboot time                                Fri Jan  1 09:01\nshutdown time                              Thu Dec 31 21:19\nreboot time                                Thu Dec 31 08:18\n"
        self.assertEqual(S.boots(text, now), [datetime(2027, 1, 1, 9, 1, tzinfo=V.HERE), datetime(2026, 12, 31, 8, 18, tzinfo=V.HERE)])
        plist, p = self.folder / "job.plist", install_job.plist()
        job = "x = {\n\tminimum runtime = 10\n\tinherited environment = {\n\t\tSSH_AUTH_SOCK => /x\n\t}\n\tdefault environment = {\n\t\tPATH => /usr/bin:/bin:/usr/sbin:/sbin\n\t}\n\tenvironment = {\n\t\tXPC_SERVICE_NAME => x\n\t}\n\tevent triggers = {\n\t\ty = {\n\t\t\tkeepalive = 0\n\t\t\tstream = com.apple.launchd.calendarinterval\n\t\t}\n\t}\n\tproperties = runatload | inferred program\n\tprogram = /usr/bin/caffeinate\n\targuments = {\n" + "".join(f"\t\t{x}\n" for x in p["ProgramArguments"]) + f"\t}}\n\n\tworking directory = {p['WorkingDirectory']}\n\tstdout path = {p['StandardOutPath']}\n" \
              f"\tstderr path = {p['StandardErrorPath']}\n\truns = 3\n\t\t\tdescriptor = {{ \"Hour\" => 7 \"Minute\" => 10 }}\n}}\n"
        self.assertTrue(S.same_job(job, p))
        for a, b in (("program = /usr/bin/caffeinate", "program = /bin/sh"), ("\t\t-i\n", ""), ("update_market.py", "other.py"), ("working directory = ", "working directory = /x"), ("stdout path = ", "stdout path = /x"), ("stderr path = ", "stderr path = /x"), (job, "")):
            self.assertFalse(S.same_job(job.replace(a, b), p), a)
        event = "\t\t\tstream = com.apple.launchd.calendarinterval\n"
        for a, b in (("\truns = 3\n", "\truns = 3\n\trun interval = 600 seconds\n"), ("\truns = 3\n", "\truns = 3\n\tstart interval = 600 seconds\n"), ("keepalive = 0", "keepalive = 1"), ("runatload |", "runatload | keepalive |"), ("runatload | ", ""),
                     (event, event + "\t\t\tstream = com.apple.fsevents.matching\n"), (event, event * 2), (event, ""), *(("\truns = 3\n", f"\truns = 3\n\t{k} = {{\n") for k in ("semaphores", "endpoints", "sockets", "umask", "anything else", "runs")), ("runatload |", "runatload | one-shot |"), ("minimum runtime = 10", "minimum runtime = 1"),
                     ("\t\tXPC_SERVICE_NAME => x\n", "\t\tXPC_SERVICE_NAME => x\n\t\tPYTHONOPTIMIZE => 1\n"), ("\t\tSSH_AUTH_SOCK => /x\n", "\t\tPYTHONPATH => /x\n"), ("PATH => /usr/bin", "PATH => /x:/usr/bin"), ("PATH => /usr/bin:/bin:/usr/sbin:/sbin\n", "PATH => /usr/bin:/bin:/usr/sbin:/sbin\n\t\tHOME => /x\n")):
            self.assertIn(a, job)
            self.assertFalse(S.same_job(job.replace(a, b), p), b)          # Codex's: launchd has the approved times, and something else that starts it          # Codex's: the file is right, and launchd has another job loaded
        loaded_from = f"\tpath = {plist}\n"
        with mock.patch.object(S, "PLIST", plist):
            self.assertIsNone(S.installed())
            for change, times, alike in (({}, list(V.TIMES), True), (dict(StartCalendarInterval=[dict(Hour=7, Minute=10), dict(Hour=9, Minute=30, Weekday=1)]), [(7, 10), (-1, -1)], True), (dict(StartCalendarInterval=dict(Hour=7, Minute=10)), [(7, 10)], True),
                                         (dict(StartInterval=600), list(V.TIMES), False), (dict(RunAtLoad=False), list(V.TIMES), False), (dict(ProgramArguments=["/usr/bin/caffeinate", "-i", "python", "other.py"]), list(V.TIMES), False),
                                         (dict(ProgramArguments=["/usr/bin/caffeinate", "-i", "another python", str(install_job.HERE / "update_market.py")]), list(V.TIMES), False),
                                         (dict(StartCalendarInterval=[dict(Hour=7, Minute=10.9)]), [(-1, -1)], True), (dict(StartCalendarInterval=[dict(Hour=True, Minute=10)]), [(-1, -1)], True), (dict(StartCalendarInterval=[dict(Hour="7", Minute="10")]), [(-1, -1)], True)):
                plist.write_bytes(plistlib.dumps(install_job.plist() | change))
                with mock.patch.object(S.subprocess, "run", return_value=SimpleNamespace(stdout=loaded_from + job)):
                    got = S.installed()
                self.assertEqual((got["times"], got["alike"], got["runs"]), (times, alike, 3), change)
        since = plist.stat().st_mtime
        plist.write_bytes(plistlib.dumps(p))
        for text, alike in ((loaded_from + job, True), (loaded_from + job.replace("update_market.py", "other.py"), False), (job, False), (f"\tpath = {plist}.other\n" + job, False)):      # Codex's: the same job, loaded from another file
            with mock.patch.object(S, "PLIST", plist), mock.patch.object(S.subprocess, "run", return_value=SimpleNamespace(stdout=text)):
                self.assertEqual(S.installed()["alike"], alike)
        self.assertEqual((got["loaded"], round(got["since"].timestamp(), 3)), ([(7, 10)], round(since, 3)))

    def test_what_is_out_of_date(self):
        rows = {"no definitive reading' ORDER": [("BTCUSDT", "1d", "waits")], "NOT up_to_date": [("BTCUSDT", "4h")], "signals_today": [("historical", "ETHUSDT", "4h", 2)]}
        with mock.patch.object(S, "ask", lambda db, sql: next(v for k, v in rows.items() if k in sql)):
            self.assertEqual(S.doubts(None), [("BTCUSDT", "1d", "BTCUSDT 1d: waits"), ("BTCUSDT", "4h", "BTCUSDT 4h: its last candle is not the last one that closed"), ("ETHUSDT", "4h", "ETHUSDT 4h: 2 historical signals are not fully verified")])

    def test_everything_reaches_the_judge(self):
        t, log = datetime(2026, 12, 31, 15, 5, tzinfo=timezone.utc), self.folder / "log"
        log.write_text(LOG)
        answers = {"signal_work": [(8, "BTCUSDT", "4h", True, t, t)], "market.candles c": [("BTCUSDT", "4h", t, t + MIN, t, t, t, False)], "FROM market.signals ": [("BTCUSDT", "4h", "bullish", t, 8)]}
        said = [("BTCUSDT", "4h", "a"), ("BTCUSDT", "1d", "b"), ("ETHUSDT", "4h", "c"), ("ETHUSDT", "1d", "d")]
        run = dict(run_id=7, job="update", for_run=None, started_at=t, finished_at=t, status="ok", boot_at=t - MIN)

        def ask(db, sql, *a):
            """Of market.runs, the columns that the query really asks for: with NULL in the place of one, there is none."""
            if "FROM market.runs" in sql:
                return [tuple(run[c.strip()] for c in sql.split("SELECT")[1].split("FROM")[0].split(","))]
            return [(False,)] if "to_regclass" in sql else next(v for k, v in answers.items() if k in sql)
        with mock.patch.object(S, "ask", ask), mock.patch.object(S, "doubts", lambda db: said), mock.patch.object(S, "installed", lambda: "what launchd has"), mock.patch.object(S, "LOG", log), \
                mock.patch.object(S.subprocess, "run", return_value=SimpleNamespace(stdout="shutdown time   Thu Dec 31 08:10\nreboot time   Thu Dec 31 08:18\n")):
            got = S.gather(None, t)
        self.assertEqual(got["runs"][0], dict(run_id=7, job="update", for_run=None, started=t, finished=t, status="ok", boot=t - MIN))
        self.assertEqual((len(got["attempts"]), got["installed"], got["doubts"], len(got["live"]), len(got["candles"]), [f"{b:%m-%d %H:%M}" for b in got["boots"]]), (5, "what launchd has", ["a", "b", "c", "d"], 1, 1, ["12-31 08:18"]))
        self.assertEqual(([f"{b:%H:%M}" for b in got["offs"]], got["again"]), (["08:10"], {("BTCUSDT", "4h", t): (t + MIN, t, t)}))
        self.assertEqual(got["held"], [])
        self.assertEqual(set(got) | {"now"}, set(inspect.signature(V.judge).parameters))
        answers["market.candles c"] = [("BTCUSDT", "4h", t, None, t, None, None, True), ("ETHUSDT", "1d", t, None, t, None, None, True)]
        with mock.patch.object(S, "ask", ask), mock.patch.object(S, "doubts", lambda db: said), mock.patch.object(S, "installed", lambda: None), mock.patch.object(S.subprocess, "run", return_value=SimpleNamespace(stdout="")):
            got = S.gather(None, t)
        self.assertEqual((got["doubts"], got["held"], got["candles"]), (["b"], ["a", "c", "d"], {("BTCUSDT", "4h", t): t, ("ETHUSDT", "1d", t): t}))      # with a correction of after the end nothing is hidden: it waits
        with mock.patch.object(S, "ask", ask), mock.patch.object(S, "doubts", lambda db: []), mock.patch.object(S, "installed", lambda: None), mock.patch.object(S, "LOG", self.folder / "none"), \
                mock.patch.object(S.subprocess, "run", return_value=SimpleNamespace(stdout="")):
            got = S.gather(None, t)
        self.assertEqual((got["attempts"], got["installed"], got["boots"]), ([], None, []))         # and with nothing of that no window passes
        self.assertEqual(V.judge(now=t + timedelta(days=3), **got)[0], "FAILED")

    def test_windows_1_and_2_cannot_be_written(self):
        for args in (["--window", "1"], ["--window", "2"], ["--window", "x"], []):
            with self.assertRaises(SystemExit):
                S.target(["x", *args])
        with mock.patch.object(S, "HERE", self.folder):
            self.assertEqual(S.target(["x", "--window", "3"]), self.page)
            self.page.write_text("- Verdict: PASSED, final\n")
            with self.assertRaises(SystemExit):
                S.target(["x", "--window", "3"])

    def test_a_final_verdict_is_not_written_over(self):
        S.save(self.page, "- Verdict: NOT COMPLETE, not final\n- Opening run: 13\n{COUNTS} {COUNTS_SHA}\n", "one\n", False, 13)
        S.save(self.page, "- Verdict: FAILED, final\n- Opening run: 13\nA run said: NOT COMPLETE\n- Verdict: PASSED, not final\n{COUNTS} {COUNTS_SHA}\n", "two\n", True, 13)       # words of the database do not decide
        text = self.page.read_text()
        with self.assertRaises(SystemExit):
            S.save(self.page, "- Verdict: PASSED, final\n- Opening run: 13\n{COUNTS}\n", "three\n", True, 13)
        self.assertEqual((self.page.read_text(), self.csv("two\n").read_text()), (text, "two\n"))
        self.assertIn(hashlib.sha256(b"two\n").hexdigest(), text)
        self.assertEqual({p.name for p in self.folder.iterdir()}, {self.page.name, self.csv("two\n").name})
        self.page.chmod(0o644)
        self.page.write_text("something that is not understood")
        self.assertTrue(S.final(self.page))

    def test_a_window_is_not_written_in_the_page_of_another(self):
        """Codex's: the page that is not final yet, asked again with another opening run."""
        page = "- Verdict: NOT COMPLETE, not final\n- Opening run: {}\n{{COUNTS}}\n"
        S.save(self.page, page.format(13), "one\n", False, 13)
        self.assertIsNone(S.refused(self.page, 13))
        with self.assertRaises(SystemExit):
            S.save(self.page, page.format(15), "two\n", False, 15)
        for bad, run in ((page.format(15), 13), ("- Verdict: FAILED, final\n{COUNTS}\n", 13), ("- Opening run: 13\n{COUNTS}\n", 13), (page.format(13).replace("{COUNTS}", ""), 13)):
            with self.assertRaises(ValueError):
                S.save(self.page, bad, "two\n", False, run)
        self.assertTrue(self.csv("one\n").exists() and not self.csv("two\n").exists())
        self.page.write_text("- Verdict: NOT COMPLETE, not final\n")
        self.assertIn("unknown", S.refused(self.page, 13))

    def test_an_opening_run_has_one_window(self):
        """Codex's: the same run asked for as window 3 and as window 4, or one of the two that failed."""
        page = "- Verdict: FAILED, final\n- Opening run: 13\n{COUNTS}\n"
        S.save(self.page, page, "one\n", True, 13)
        other = self.folder / "V2_3_OPERATION_WINDOW_4.md"
        self.assertIn("opens another window already", S.refused(other, 13))
        self.assertIsNone(S.refused(other, 15))
        self.assertEqual([S.refused(other, r)[:22] for r in (8, 10)], ["run 8 opened window 1,", "run 10 opened window 2"])
        with self.assertRaises(SystemExit):
            S.save(other, page, "one\n", True, 13)
        self.assertFalse(other.exists())

    def test_stopped_at_any_point_the_page_has_its_counts(self):
        """Codex's: the disk fills up, or the Mac goes off, between the two files."""
        page = "- Verdict: NOT COMPLETE, not final\n- Opening run: 13\n{COUNTS} {COUNTS_SHA}\n"
        S.save(self.page, page, "one\n", False, 13)
        real, seen = S.os.replace, set()
        for n in (1, 2):
            for after in (False, True):
                count = [0]

                def stops(a, b, n=n, after=after, count=count):
                    count[0] += 1
                    if count[0] == n:
                        if after:
                            real(a, b)
                        raise OSError("no space")
                    real(a, b)
                with mock.patch.object(S.os, "replace", stops), self.assertRaises(OSError):
                    S.save(self.page, page, f"{n} {after}\n", False, 13)
                name, mark = self.page.read_text().splitlines()[2].split()
                self.assertEqual(hashlib.sha256((self.folder / name).read_bytes()).hexdigest(), mark)
                seen.add(name)
        self.assertEqual(len(seen), 2)                                      # the former one, and the last, when the page was already in its place
        S.save(self.page, page, "last\n", False, 13)
        self.assertEqual([p.name for p in self.folder.glob("*.csv")], [self.csv("last\n").name])

    def test_two_at_once_leave_the_page_of_one_with_its_counts(self):
        for _ in range(5):
            for p in self.folder.iterdir():
                p.unlink()
            both = [multiprocessing.get_context("fork").Process(target=together, args=(str(self.page), n)) for n in ("one", "two")]
            for p in both:
                p.start()
            for p in both:
                p.join()
            only, = self.folder.glob("*.csv")
            text, counts = self.page.read_text(), only.read_text()
            self.assertIn(hashlib.sha256(counts.encode()).hexdigest(), text)
            self.assertIn(counts.removeprefix("counts of ").strip(), text)

    def test_the_page_never_adds_the_two_origins(self):
        """Codex's: the whole report, with decisions of both, one difference and one doubt of each. Invented answers of the database."""
        t = datetime(2026, 12, 30, 16, 12, tzinfo=timezone.utc)
        cells = [("BTCUSDT", "4h", "bullish", 2026, "enough volume", "issued", "live", 1), ("BTCUSDT", "4h", "bullish", 2026, "enough volume", "issued", "historical", 4)]
        values = tuple(f"v{i}" for i in range(len(S.G.VALUES)))
        answers = [("signal_start", [(t,)]), ("signal_versions", [(S.G.VERSION, t)]), ("job = 'signals' AND started_at", [(13,)]), ("GROUP BY 1, 2, 3, 4 ORDER BY 1 DESC", [("live", "4h", "bullish", "issued", 1), ("historical", "4h", "bullish", "issued", 4)]),
                   ("e.kind", [("live", "revised", 1), ("historical", "revised", 3)]), ("SELECT origin, verification", [("live", "verified", 1), ("historical", "verified", 4)]), ("verification <> 'verified'", [("historical", "BTCUSDT", "4h", 2), ("live", "BTCUSDT", "4h", 1)]),
                   ("signal_validity", []), ("t.origin = 'live' ORDER", []), ("regexp_replace", [("4h", "no confirmed signal", "x", 58)]), ("pg_trigger", [(6,)]), ("position('not yet", [(0,)]), ("published_at <= %s", cells[:1]), ("recorded_volume_note", cells),
                   ("signals_recorded", [("BTCUSDT", "4h", "bullish", t, "issued", *values, "live"), *(("BTCUSDT", "4h", "bearish", t - timedelta(days=n), "issued", *values, "historical") for n in range(1, 5))]), ("signal_inputs", [(p, tf, t) for p in S.SPOT for tf in ("1d", "4h")])]
        ask = lambda db, sql, *a: next((v for k, v in answers if k in sql), [(0,)] if "count(*) FROM market.candle_changes" in sql else [(False,)] if "to_regclass" in sql else [])  # noqa: E731
        out = StringIO()
        with mock.patch.object(S, "ask", ask), mock.patch.object(S.market, "connect", mock.Mock()), mock.patch.object(S, "HERE", self.folder), mock.patch.object(S, "signals_of", lambda *a: ({}, {})), mock.patch.object(S, "candles", mock.Mock()), \
                mock.patch.object(S, "amounts", mock.Mock()), mock.patch.object(S, "installed", lambda: None), mock.patch.object(S.sys, "argv", ["x", "--window", "3"]), mock.patch.object(S, "LOG", self.folder / "none"), redirect_stdout(out):
            self.assertEqual(S.main(), 1)
        page, lines = self.page.read_text(), next(self.folder.glob("*.csv")).read_text().splitlines()
        for row in ("| live | 1 | 1 | BTCUSDT 4h bullish 2026-12-30 16:12 |", "| historical | 4 | 4 | ", "| live | 1 | 1 revised |", "| historical | 3 | 3 revised |", "| live | 1 | 1 verified |", "| historical | 4 | 4 verified |",
                    "- BTCUSDT 4h: 2 historical signals are not fully verified", "- BTCUSDT 4h: 1 live signals are not fully verified"):
            self.assertIn(row, page)
        self.assertIn("live: 1 decisions, 1 different from zero; historical: 4 decisions, 4 different from zero", out.getvalue())
        for text in (page.split("## Criteria 3 and 6")[1], out.getvalue()):
            self.assertNotRegex(text, r"(?<![\d:.-])5(?![\d:.-])")               # the sum of both, nowhere
        self.assertEqual(lines, ["scope,origin,asset,timeframe,side,year,volume,issued,silenced,withdrawn", "window,live,BTCUSDT,4h,bullish,2026,enough volume,1,0,0", "whole record,live,BTCUSDT,4h,bullish,2026,enough volume,1,0,0",
                                 "whole record,historical,BTCUSDT,4h,bullish,2026,enough volume,4,0,0"])

    def test_live_and_historical_are_counted_apart(self):
        """Codex's: the same asset, timeframe, side, year, volume and state, one of each origin."""
        cell = ("BTCUSDT", "4h", "bullish", 2026, "enough volume", "issued")
        tables, lines = S.by_origin({(*cell, "live"): 1, (*cell, "historical"): 4})
        self.assertEqual(lines, "origin,asset,timeframe,side,year,volume,issued,silenced,withdrawn\nlive,BTCUSDT,4h,bullish,2026,enough volume,1,0,0\nhistorical,BTCUSDT,4h,bullish,2026,enough volume,4,0,0\n")
        self.assertIn("1 / 0 / 0", tables.split("### Historical")[0])
        self.assertIn("4 / 0 / 0", tables.split("### Historical")[1])
        self.assertIn("None.", S.by_origin({(*cell, "historical"): 4})[0])
        with self.assertRaises(ValueError):
            S.by_origin({(*cell, "other"): 1})
        rows = S.apart([("live", "withdrawn", 1), ("live", "issued", 2), ("historical", "withdrawn", 5)]).splitlines()      # and so the events and what can be verified
        self.assertEqual(rows[2:], ["| live | 3 | 1 withdrawn, 2 issued |", "| historical | 5 | 5 withdrawn |"])
        self.assertIn("| live | 0 | none |", S.apart([("historical", "withdrawn", 5)]))
        with self.assertRaises(ValueError):
            S.apart([("other", "withdrawn", 1)])


if __name__ == "__main__":
    unittest.main()
