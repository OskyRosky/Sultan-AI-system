"""python -m unittest test_window_4        the follow-up in the shared window. Invented signals, prices, runs and log, on a DISPOSABLE PostgreSQL: block_tests.py makes it."""
import copy
import sys
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import psycopg2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge_window_4 as j  # noqa: E402
import followup  # noqa: E402
from test_database import DSN, HOUR, MIN, READY, FollowUp, T  # noqa: E402

V = j.approved.load().validation
OPENING, END = T("2027-01-04 16:12"), T("2027-01-06 16:12")
RUNS = ["2027-01-04 02:00", "2027-01-04 16:10", "2027-01-04 20:10", "2027-01-05 00:10", "2027-01-05 15:05", "2027-01-05 15:30", "2027-01-05 16:10", "2027-01-05 20:10", "2027-01-06 00:10", "2027-01-06 15:05", "2027-01-06 15:30", "2027-01-06 16:10"]
SECOND = timedelta(seconds=1)


@unittest.skipUnless(READY, "needs a disposable PostgreSQL")
class Window(FollowUp):
    def setUp(self):
        super().setUp()
        self.runs, self.said, self.window = [], [], "PASSED"

    def job(self, at, follow="ok", ends=True, by_hand=False):
        """One run of the daily job: its two rows, its lines in the log and its follow-up, that is the real one."""
        t = T(at)
        ids = [self.sql("INSERT INTO market.runs (job, status) VALUES (%s, 'ok') RETURNING run_id", k)[0][0] for k in ("update", "signals")]
        self.runs += [dict(run_id=ids[0], job="update", for_run=None, started=t, finished=t + MIN, status="ok", boot=t - HOUR), dict(run_id=ids[1], job="signals", for_run=ids[0], started=t + MIN, finished=t + 2 * MIN, status="ok", boot=None)]
        text = None
        if follow == "ok":
            text = f"follow-up: {followup.update(self.db, t + 2 * MIN + SECOND)} changes"
        elif follow == "failed":
            text = followup.step(lambda: 1 / 0)[0]
        here = lambda x: f"[{x.astimezone(V.HERE):%Y-%m-%d %H:%M:%S}]"  # noqa: E731
        if not by_hand:
            self.said += [f"[{t:%Y-%m-%dT%H:%M:%S}.000+00:00] start, 29 assets, 4h and 1d", f"{here(t + 2 * MIN)} signals: nothing new"] + ([f"{here(t + 2 * MIN + SECOND)} {text}"] if text else []) + ([f"{here(t + 2 * MIN + 2 * SECOND)} RESULT: OK, 29 assets up to date"] if ends else [])

    def omits(self, at):
        """A run whose follow-up says 0 changes and has left something out: the real one does not run."""
        with mock.patch.object(followup, "update", lambda db, now: 0):
            self.job(at)

    def every(self, **change):
        for at in RUNS:
            self.job(at, **change.get(at, {}))

    def verdict(self, data=None, now=END + 30 * MIN, text=None):
        text = text or "\n".join(self.said)
        opening = next(i for i, r in enumerate(self.runs) if r["started"] == T(RUNS[1]))
        return j.judge(V, self.window, dict(start=OPENING, end=END, initial=(self.runs[opening], self.runs[opening + 1])), self.runs, V.log_attempts(text), text, data or j.read(self.db), now)

    def failed(self, why, **k):
        verdict, problems, _ = self.verdict(**k)
        self.assertEqual(verdict, "FAILED")
        self.assertTrue(any(why in p for p in problems), problems)

    def lives(self):
        """Everything that E-5 speaks of, within reach of these days."""
        early = T("2027-01-01 00:00")
        self.candles(start=early)                                          # its window ends inside this one
        self.done = self.signal(published=early)
        self.candles(pair="BBBUSDT", start=early, missing=(7,))
        self.excluded = self.signal(published=early, pair="BBBUSDT")
        self.late = self.signal(published=T("2027-01-04 16:00"), issued=T("2027-01-04 20:12"))
        self.moved = self.signal(published=T("2027-01-04 12:00"))
        self.event(self.moved, "withdrawn", "withdrawn", T("2027-01-05 00:11"))
        self.event(self.moved, "reinstated", "issued", T("2027-01-05 15:06"))
        self.revised = self.signal(published=T("2027-01-04 08:00"))
        self.event(self.revised, "revised", "issued", T("2027-01-05 15:06"), target=103)
        self.gone = self.signal(published=T("2027-01-04 20:00"))
        self.event(self.gone, "withdrawn", "withdrawn", T("2027-01-05 20:11"))
        self.never = self.signal(published=T("2027-01-04 04:00"), state="silenced")

    def test_every_run_with_its_follow_up_and_nothing_new(self):
        self.every()
        verdict, problems, f = self.verdict()
        self.assertEqual((verdict, problems, len(f["inside"]), f["versions"], f["latest"]), ("PASSED", [], 11, 0, []))
        text = j.page(verdict, problems, f, "PASSED", 4, V.HERE, END, True)
        self.assertIn("nothing new to write", text)
        self.assertEqual(text.count("**Not seen yet**"), len(j.SITUATIONS))

    def test_what_e5_speaks_of(self):
        self.lives()
        self.every()
        verdict, problems, f = self.verdict()
        self.assertEqual((verdict, problems, len(f["latest"])), ("PASSED", [], 6))
        self.assertEqual({k: n for k, n in f["seen"].items() if n}, {"Issued on time": 5, "Issued late": 1, "Withdrawn": 2, "Reinstated": 1, "Revised": 1, "Its window ended and complete": 1, "Excluded for a missing candle": 1})
        text = j.page(verdict, problems, f, "PASSED", 4, V.HERE, END, True)
        for word in ("hit", "miss", "unresolved", "102"):                   # nothing of how they ended
            self.assertNotIn(word, text.replace("missing", ""))

    def test_a_candle_corrected_by_binance(self):
        self.candles(start=T("2027-01-04 12:00"), until=3)
        s = self.signal(published=T("2027-01-04 12:00"))
        self.every()
        run = self.sql("SELECT max(run_id) FROM market.runs")[0][0]
        self.sql("INSERT INTO market.candle_changes SELECT pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, saved_at, %s, %s, confirmed_at FROM market.candles WHERE open_time = %s", run, T("2027-01-06 15:06"), T("2027-01-04 16:00"))
        self.failed(f"signal {s}: it does not tell that its candle")          # the follow-up of then did not see it
        self.sql("DELETE FROM market.candle_changes")
        self.assertEqual(self.verdict()[0], "PASSED")

    def test_missing_failed_and_incomplete(self):
        at = "2027-01-05 16:10"
        for case, why in ((dict(follow=None), "it has no follow-up"), (dict(follow="failed"), "its follow-up failed"), (dict(follow=None, ends=False), "it did not end"), (dict(follow="ok", ends=False), "it did not end")):
            with self.subTest(case):
                self.setUp()
                self.every(**{at: case})
                self.failed(f"the run of 01-05 10:10 Costa Rica: {why}")
                self.assertEqual(len(self.verdict()[1]), 1)                  # that one, and only that one
        self.setUp()
        self.every(**{RUNS[1]: dict(follow=None)})                           # the one that opens it
        self.failed("the run of 01-04 10:10 Costa Rica: it has no follow-up")
        self.setUp()
        self.every(**{RUNS[0]: dict(follow="failed")})                       # before the window: it spoils nothing
        self.assertEqual(self.verdict()[0], "PASSED")

    def test_the_last_one_may_still_be_working(self):
        self.every(**{RUNS[-1]: dict(follow=None, ends=False)})
        self.assertEqual(self.verdict(now=T(RUNS[-1]) + 29 * MIN)[:2], ("NOT COMPLETE", []))
        self.failed("it did not end", now=END + 30 * MIN)

    def test_what_the_other_evaluator_says_counts(self):
        """A scheduled run that never took place is in no log: that one asks for it."""
        self.every()
        self.window = "FAILED"
        self.failed("the approved evaluator says FAILED")
        self.window = "NOT COMPLETE"
        self.assertEqual(self.verdict()[0], "NOT COMPLETE")
        self.window = "PASSED"
        self.assertEqual(self.verdict(now=END + 29 * MIN)[0], "NOT COMPLETE")

    def test_by_hand_and_twice(self):
        self.every()
        self.job("2027-01-05 18:00", by_hand=True)
        verdict, _, f = self.verdict()
        self.assertEqual((verdict, len(f["by_hand"]), len(f["inside"])), ("PASSED", 1, 11))
        line = next(x for x in self.said if "follow-up" in x and "2027-01-05 10:12" in x)
        self.failed("more than one follow-up", text="\n".join(self.said).replace(line, f"{line}\n{line}"))
        self.failed("the run of 01-05 13:00 Costa Rica: it did not end", text="[2027-01-05 13:00:00] follow-up: 0 changes\n" + "\n".join(self.said))

    def test_a_later_run_does_not_hide_what_one_left_out(self):
        """ChatGPT's: a signal is issued in the opening run, its follow-up says 0 changes, and a later run records it. And the same with each thing that is told later."""
        s = self.signal(published=T("2027-01-04 16:00"), issued=T("2027-01-04 16:11"))
        self.job(RUNS[0])
        self.omits(RUNS[1])
        for at in RUNS[2:]:
            self.job(at)
        verdict, problems, _ = self.verdict()
        self.assertEqual((verdict, problems), ("FAILED", [f"after the run of 01-04 10:10 Costa Rica, signal {s} was issued and is not followed"]))
        for event, why in ((("withdrawn", "withdrawn"), "does not tell that it was withdrawn"), (("revised", "issued"), "does not tell that it was revised")):
            with self.subTest(why):
                self.setUp()
                s = self.signal(published=T("2027-01-04 12:00"))
                self.event(s, *event, T("2027-01-05 16:11"), target=103)
                for at in RUNS:
                    (self.omits if at == "2027-01-05 16:10" else self.job)(at)
                self.failed(f"after the run of 01-05 10:10 Costa Rica, signal {s}: it {why}")
        with self.subTest("the end of its window"):
            self.setUp()
            self.candles(start=T("2027-01-01 00:00"))
            s = self.signal(published=T("2027-01-01 00:00"))
            for at in RUNS:
                (self.omits if at == "2027-01-06 00:10" else self.job)(at)
            self.failed(f"after the run of 01-05 18:10 Costa Rica, signal {s}: its state is not the one of its window")
        with self.subTest("a corrected candle"):
            self.setUp()
            self.candles(start=T("2027-01-04 12:00"), until=3)
            s = self.signal(published=T("2027-01-04 12:00"))
            run = self.sql("SELECT max(run_id) FROM market.runs")[0][0]
            self.sql("INSERT INTO market.candle_changes SELECT pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, saved_at, %s, %s, confirmed_at FROM market.candles WHERE open_time = %s", run, T("2027-01-05 15:30"), T("2027-01-04 16:00"))
            for at in RUNS:
                (self.omits if at == "2027-01-05 15:30" else self.job)(at)
            self.failed(f"after the run of 01-05 09:30 Costa Rica, signal {s}: it does not tell that its candle")

    def test_what_the_job_does_each_time_is_enough(self):
        """The other way: with the real follow-up in every run, none of them is found short."""
        self.lives()
        self.every()
        self.assertEqual(self.verdict()[:2], ("PASSED", []))

    def test_the_log_and_the_database_say_the_same(self):
        self.lives()
        self.every()
        self.failed("changes, and there are", text="\n".join(self.said).replace("follow-up: 1 changes", "follow-up: 2 changes"))
        self.signal(published=T("2027-01-06 16:00"), issued=END + 5 * MIN, pair="BBBUSDT")      # after the last follow-up: it is of the next one
        self.assertEqual(self.verdict()[0], "PASSED")
        self.signal(published=T("2027-01-05 12:00"), pair="BBBUSDT")
        self.failed("was issued and is not followed")

    def test_each_thing_that_could_be_wrong_in_the_record(self):
        """The database refuses most of them, so they are put in what was read of it."""
        self.lives()
        self.every()
        good = j.read(self.db)
        self.assertEqual(self.verdict(good)[1], [])

        def last(data, signal):
            return [r for r in data["rows"] if r["signal_id"] == signal][-1]
        cases = (
            ("first levels", lambda d: last(d, self.revised).update(target=103.0)), ("first levels", lambda d: last(d, self.moved).update(window_end=last(d, self.moved)["window_end"] + HOUR)),
            ("first levels", lambda d: last(d, self.late).update(published_at=last(d, self.late)["published_at"] + 4 * HOUR)), ("first levels", lambda d: last(d, self.moved).update(issued_at=T("2027-01-05 15:06"))),
            ("does not tell that it was withdrawn", lambda d: last(d, self.moved).update(marks="reinstated 2027-01-05 15:06:00")), ("does not tell that it was reinstated", lambda d: last(d, self.moved).update(marks="withdrawn 2027-01-05 00:11:00")),
            ("does not tell that it was revised", lambda d: last(d, self.revised).update(marks="")), ("does not tell what its revision", lambda d: last(d, self.revised).update(revisions="")),
            ("nothing of being withdrawn", lambda d: last(d, self.gone).update(withdrawn=False)), ("that it is withdrawn", lambda d: last(d, self.moved).update(withdrawn=True)),
            ("state is not the one of its window", lambda d: last(d, self.done).update(state="open", result=None, decided_at=None, **{"class": None})), ("state is not the one of its window", lambda d: last(d, self.late).update(state="excluded")),
            ("class is not the one", lambda d: last(d, self.done).update(**{"class": "delayed"})),
            ("versions are out of order", lambda d: last(d, self.moved).update(known_at=T("2027-01-01"))), ("versions are out of order", lambda d: d["rows"].append(copy.deepcopy(last(d, self.moved)))),
            ("versions are out of order", lambda d: d["rows"].remove(next(r for r in d["rows"] if r["signal_id"] == self.moved))),
            ("is not followed", lambda d: d.update(rows=[r for r in d["rows"] if r["signal_id"] != self.gone])), ("was never issued", lambda d: d["rows"].append(last(d, self.gone) | dict(signal_id=self.never))),
            ("are not those of its rows", lambda d: d["sums"][0].update(issued=9)), ("are not those of its rows", lambda d: d["without"].pop()), ("do not close", lambda d: last(d, self.done).update(result=None)),
            ("is not protected", lambda d: d["guards"].remove("only_add")), ("is not protected", lambda d: d["guards"].remove("same_signal")),
        )
        for n, (why, spoil) in enumerate(cases):
            with self.subTest(n, why=why):
                data = copy.deepcopy(good)
                spoil(data)
                self.failed(why, data=data)

    def test_it_only_reads(self):
        self.lives()
        self.every()
        db = psycopg2.connect(DSN)
        db.set_session(readonly=True)
        try:
            self.assertEqual(len({r["signal_id"] for r in j.read(db)["rows"]}), 6)
        finally:
            db.close()


for name in dir(FollowUp):                                                  # those are run in their own group
    if name.startswith("test_"):
        setattr(Window, name, None)
del FollowUp
if __name__ == "__main__":
    unittest.main()
