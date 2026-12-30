"""python -m unittest test_database        step 6 on a DISPOSABLE PostgreSQL. Invented signals and prices only.

  SULTAN_TEST_DSN    a database whose name contains "test". Its schemas `market` and `evaluation` are dropped
  SULTAN_MARKET      the folder with schema.sql and signals.sql of the engine. The follow-up needs the correction proposed for them, V2_3_PROPOSAL_S7: block_tests.py makes that copy
"""
import json
import os
import random
import threading
import time
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

import psycopg2

import gate                                                            # the first one: it loads the others

import analysis
import evaluate
import followup
import store
from test_evaluation import Opening, T, World

DSN = os.environ.get("SULTAN_TEST_DSN", "")
MARKET = Path(os.environ.get("SULTAN_MARKET") or gate.ROOT / "V2/02 Data Platform/market")
READY = "test" in (psycopg2.extensions.parse_dsn(DSN).get("dbname", "") if DSN else "") and (MARKET / "signals.sql").is_file()
P = T("2027-01-04 12:00")
MIN, HOUR = timedelta(minutes=1), timedelta(hours=1)


def fresh():
    db = psycopg2.connect(DSN)
    with db, db.cursor() as q:
        q.execute("DROP SCHEMA IF EXISTS evaluation CASCADE; DROP SCHEMA IF EXISTS market CASCADE")
        q.execute((MARKET / "schema.sql").read_text())
        q.execute((MARKET / "signals.sql").read_text())
        q.execute("DROP TABLE IF EXISTS public.other; DROP FUNCTION IF EXISTS public.nothing()")      # Codex's: triggers of the same names, of somebody else
        q.execute("CREATE TABLE public.other (x INT); CREATE FUNCTION public.nothing() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RETURN NEW; END'")
        for name in ("only_add", "same_signal", "next_state"):
            q.execute(f"CREATE TRIGGER {name} BEFORE INSERT ON public.other FOR EACH ROW EXECUTE FUNCTION public.nothing()")
    store.create(db)
    store.create(db)                                                   # safe to run again
    return db


US = timedelta(microseconds=1)


@unittest.skipUnless(READY, "needs a disposable PostgreSQL")
class FollowUp(unittest.TestCase):
    def setUp(self):
        self.db = fresh()
        self.addCleanup(self.db.close)
        self.sql("INSERT INTO market.assets (pair, market) VALUES ('AAAUSDT', 'spot'), ('BBBUSDT', 'spot'); INSERT INTO market.runs (job, status) VALUES ('update', 'ok')")
        self.n = 0

    def sql(self, text, *args):
        with self.db, self.db.cursor() as q:
            q.execute(text, args or None)
            return q.fetchall() if q.description else None

    def signal(self, published=P, issued=None, state="issued", pair="AAAUSDT", tf="4h", origin="live", close=100, invalidation=98, target=102):
        self.sql("""INSERT INTO market.signals (pair, market, timeframe, side, open_time, rule, published_at, origin, state, decided_at, condition, zone_low, zone_high, zone_pivots, zone_touches, close, volume, volume_mean, volume_ratio, distance, invalidation,
                    target, silenced_by, both_sides, daily_context, volume_note, warnings, explanation, run_id) VALUES (%s, 'spot', %s, 'bullish', %s, '1.0', %s, %s, %s, %s, 'ranging', 1, 1, 2, 2, %s, 1, 1, 2, 1, %s, %s, %s, FALSE, %s, 'enough volume', '', '', 1)""",
                 pair, tf, published - (4 if tf == "4h" else 24) * HOUR, published, origin, state, issued or published + 10 * MIN, close, invalidation, target, published if state == "silenced" else None, "agree" if tf == "4h" else None)
        return self.sql("SELECT max(signal_id) FROM market.signals")[0][0]

    def event(self, signal, kind, state, at, close=100, invalidation=98, target=102):
        self.sql("""INSERT INTO market.signal_events (signal_id, kind, state, decided_at, reason, condition, zone_low, zone_high, zone_pivots, zone_touches, close, volume, volume_mean, volume_ratio, distance, invalidation, target, both_sides, volume_note,
                    warnings, explanation, run_id) VALUES (%s, %s, %s, %s, 'x', 'ranging', 1, 1, 2, 2, %s, 1, 1, 2, 1, %s, %s, FALSE, 'enough volume', '', '', 1)""", signal, kind, state, at, close, invalidation, target)

    def candles(self, change=(), until=31, missing=(), waiting=(), pair="AAAUSDT", tf="4h", start=P):
        change = dict(change)
        for k in range(1, until + 1):
            t = start + (k - 1) * (4 if tf == "4h" else 24) * HOUR
            if k not in missing:
                x = change.get(k, 100)
                self.sql("INSERT INTO market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) VALUES (%s, 'spot', %s, %s, %s, %s, %s, %s, 1, 1, 1, 1, %s) "
                         "ON CONFLICT (pair, market, timeframe, open_time) DO UPDATE SET open = EXCLUDED.open, close = EXCLUDED.close, high = EXCLUDED.high, low = EXCLUDED.low, confirmed_at = EXCLUDED.confirmed_at", pair, tf, t, x, x, x, x, None if k in waiting else t + 5 * HOUR)

    def now(self, signal=None):
        names = [r[0] for r in self.sql("SELECT column_name FROM information_schema.columns WHERE table_schema = 'evaluation' AND table_name = 'followup_now' ORDER BY ordinal_position")]
        rows = [{k: followup.utc(v) for k, v in zip(names, r)} for r in self.sql("SELECT * FROM evaluation.followup_now ORDER BY signal_id")]
        return rows if signal is None else next((r for r in rows if r["signal_id"] == signal), None)

    def sums(self):
        for r in self.sql("SELECT issued, open, running, waiting, excluded, complete, on_time, delayed, decided_before, hit, miss, unresolved FROM evaluation.followup_sums"):
            issued, open_, running, waiting, excluded, complete, a, b, c, hit, miss, unresolved = r
            self.assertEqual((issued, open_, complete, complete), (open_ + excluded + complete, running + waiting, a + b + c, hit + miss + unresolved))

    LATE = P + timedelta(days=9)

    def test_the_five_examples_of_e5(self):
        self.candles({11: 102})                                         # it closes on 6 January at 08:00
        ids = [self.signal(issued=T(t), pair="AAAUSDT", published=P) if i == 0 else None for i, t in enumerate(["2027-01-04 12:10"])]
        followup.update(self.db, self.LATE)
        r = self.now(ids[0])
        self.assertEqual((r["state"], r["result"], r["decided_at"], r["class"], r["window_end"]), ("complete", "hit", T("2027-01-06 08:00"), "on time", T("2027-01-09 12:00")))
        for issued, change, wanted in (("2027-01-05 15:00", {11: 102}, "delayed"), ("2027-01-07 15:10", {11: 102}, "decided before it was issued"), ("2027-01-10 15:00", {}, "decided before it was issued")):
            with self.subTest(issued):
                self.setUp()
                self.candles(change)
                s = self.signal(issued=T(issued))
                followup.update(self.db, T("2027-01-13"))
                r = self.now(s)
                self.assertEqual((r["class"], r["published_at"], r["window_end"]), (wanted, P, P + 120 * HOUR))
        self.setUp()
        self.candles({11: 102})
        s = self.signal()
        self.event(s, "withdrawn", "withdrawn", T("2027-01-05 10:00"))
        self.event(s, "reinstated", "issued", T("2027-01-06 07:00"))
        followup.update(self.db, self.LATE)
        r = self.now(s)
        self.assertEqual((len(self.now()), r["class"], r["issued_at"], r["marks"], r["withdrawn"]), (1, "on time", P + 10 * MIN, "withdrawn 2027-01-05 10:00:00, before it was decided; reinstated 2027-01-06 07:00:00", False))
        self.sums()

    def test_issued_only_after_a_correction_or_after_being_silenced(self):
        self.candles({5: 103})
        s = self.signal(state="silenced")
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(), [])                                # never issued: not followed
        self.event(s, "issued", "issued", T("2027-01-06 09:00"), 101, 99, 103)
        followup.update(self.db, self.LATE)
        r = self.now(s)
        self.assertEqual((r["published_at"], r["issued_at"], r["class"], r["invalidation"], r["target"], r["result"]), (P, T("2027-01-06 09:00"), "decided before it was issued", 99, 103, "hit"))

    def test_revised_levels_keep_the_first_ones(self):
        self.candles({5: 102})
        s = self.signal()
        self.event(s, "revised", "issued", P + 2 * HOUR, 100, 97, 103)
        followup.update(self.db, self.LATE)
        r = self.now(s)
        self.assertEqual((r["target"], r["result"], r["revised_result"], r["marks"], r["change"]), (102, "hit", "unresolved", "revised 2027-01-04 14:00:00", "first version"))
        self.assertEqual((r["rule"], r["run"]), ("1.0", self.sql("SELECT max(run_id) FROM market.runs")[0][0]))       # E-5: each version keeps them

    def test_the_states_and_the_regression_of_round_14(self):
        s = self.signal()
        self.candles({3: 102}, until=10)
        followup.update(self.db, P + 41 * HOUR)
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["result"]), ("open", False, None))       # reached, and still open
        followup.update(self.db, self.LATE)                             # E-5: the window has ended, a candle does not exist and none waits for its second read
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["reason"][:27]), ("excluded", False, "missing: 2027-01-06 04:00, "))
        self.sums()
        self.candles({3: 102}, missing=(12,), waiting=(20,))
        followup.update(self.db, self.LATE)
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["reason"]), ("open", True, "a candle of its window waits for its second read"))
        self.sums()
        self.candles({3: 102}, missing=(12,))
        followup.update(self.db, self.LATE)
        self.assertEqual((self.now(s)["state"], self.now(s)["reason"]), ("excluded", "missing: 2027-01-06 08:00"))
        self.sums()

    def test_the_last_candle_missing_alone_excludes(self):
        """Codex's: the 29 first ones, final, and nothing after. If the last one arrives later, that is another version, with its reason."""
        s = self.signal()
        self.candles({3: 102}, until=29)
        followup.update(self.db, self.LATE)
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["reason"]), ("excluded", False, "missing: 2027-01-09 08:00"))
        self.candles({3: 102}, until=30)
        followup.update(self.db, self.LATE)
        r = self.now(s)
        self.assertEqual((r["state"], r["result"], r["reason"]), ("complete", "hit", ""))
        self.assertIn("the candles of its window are others. state: excluded -> complete", r["change"])

    def test_each_withdrawal_keeps_its_moment_and_the_table_without_them(self):
        s, other = self.signal(), self.signal(pair="BBBUSDT")
        self.candles({11: 102})                                         # decided on 6 January at 08:00
        self.candles({11: 102}, pair="BBBUSDT")
        for kind, state, at in (("withdrawn", "withdrawn", "2027-01-05 10:00"), ("reinstated", "issued", "2027-01-05 11:00"), ("withdrawn", "silenced", "2027-01-06 08:00")):
            self.event(s, kind, state, T(at))
        followup.update(self.db, self.LATE)
        r = self.now(s)
        self.assertEqual((r["withdrawn"], r["result"], r["marks"]), (True, "hit", "withdrawn 2027-01-05 10:00:00, before it was decided; reinstated 2027-01-05 11:00:00; withdrawn 2027-01-06 08:00:00, after it was decided"))
        self.assertFalse(self.now(other)["withdrawn"])
        self.assertEqual(self.sql("SELECT sum(issued), sum(hit), sum(withdrawn) FROM evaluation.followup_sums")[0], (2, 2, 1))
        self.assertEqual(self.sql("SELECT pair, issued, complete, hit FROM evaluation.followup_sums_without_withdrawn"), [("BBBUSDT", 1, 1, 1)])
        self.event(s, "reinstated", "issued", T("2027-01-07 08:00"))
        followup.update(self.db, self.LATE)
        self.assertEqual(self.sql("SELECT sum(issued) FROM evaluation.followup_sums_without_withdrawn")[0][0], 2)
        self.sums()

    def test_a_correction_of_binance_is_another_version_and_the_former_stays(self):
        s = self.signal()
        self.candles({3: 102})
        self.assertEqual(followup.update(self.db, self.LATE), 1)
        self.assertEqual(followup.update(self.db, self.LATE), 0)        # nothing new, nothing written
        self.candles({3: 97}, waiting=(3,))
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(s)["state"], "open")
        self.assertIn("result: hit -> none", self.now(s)["change"])
        self.sql("INSERT INTO market.candle_changes (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, saved_at, replaced_by) "
                 "SELECT pair, market, timeframe, open_time, 1, 1, 1, 1, 1, 1, 1, 1, now(), 1 FROM market.candles WHERE open_time = %s", P + 8 * HOUR)
        self.candles({3: 97})
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(s)["result"], "miss")
        self.sql("UPDATE market.candles SET open = 103, high = 103, low = 103, close = 103 WHERE open_time = %s", P + 8 * HOUR)
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(s)["change"], "candle corrected: 2027-01-04 20:00. result: miss -> hit")
        self.assertTrue(all(r[0] for r in self.sql("SELECT change FROM evaluation.followup")))
        self.sql("UPDATE market.candles SET open = 97, high = 97, low = 97, close = 97 WHERE open_time = %s", P + 8 * HOUR)
        followup.update(self.db, self.LATE)
        self.assertEqual([r[0] for r in self.sql("SELECT result FROM evaluation.followup ORDER BY n")], ["hit", None, "miss", "hit", "miss"])
        for bad in ("UPDATE evaluation.followup SET result = 'hit'", "DELETE FROM evaluation.followup", "TRUNCATE evaluation.followup"):
            with self.assertRaisesRegex(psycopg2.Error, "only grows"):
                self.sql(bad)

    def corrected(self, k, close, at, confirmed=MIN):
        """Binance gives another close for the candle k. at: the moment. confirmed: how long after it comes its second read, or None."""
        t = P + (k - 1) * 4 * HOUR
        self.sql("INSERT INTO market.candle_changes (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, saved_at, confirmed_at, replaced_by, replaced_at) "
                 "SELECT pair, market, timeframe, open_time, open, high, low, close, 1, 1, 1, 1, saved_at, confirmed_at, 1, %s FROM market.candles WHERE open_time = %s", at, t)
        self.sql("UPDATE market.candles SET open = %s, high = %s, low = %s, close = %s, saved_at = %s, confirmed_at = %s WHERE open_time = %s", close, close, close, close, at, confirmed and at + confirmed, t)

    def test_the_waiting_between_a_correction_and_its_second_read(self):
        """Codex's: a hit, a correction at one, its second read at two and a miss. Nobody looked until three, and the waiting is told too."""
        self.candles({3: 102})
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours', confirmed_at = open_time + interval '4 hours 2 minutes'")
        self.signal()
        followup.update(self.db, self.LATE)
        self.corrected(3, 97, self.LATE + HOUR, confirmed=HOUR)
        self.assertEqual(followup.update(self.db, self.LATE + 3 * HOUR), 2)
        self.assertEqual(self.sql("SELECT known_at, state, waiting, result FROM evaluation.followup ORDER BY n"),
                         [(self.LATE, "complete", False, "hit"), (self.LATE + HOUR, "open", True, None), (self.LATE + 2 * HOUR, "complete", False, "miss")])
        self.sums()

    def test_the_waiting_that_begins_when_the_window_ends(self):
        """Codex's: corrected two hours before the end, and its second read two hours after it."""
        self.candles({3: 100.5})
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours', confirmed_at = open_time + interval '4 hours 2 minutes'")
        self.signal()
        end = P + 120 * HOUR
        self.corrected(3, 100.4, end - 2 * HOUR, confirmed=4 * HOUR)
        followup.update(self.db, end + 4 * HOUR)
        rows = self.sql("SELECT known_at, state, waiting FROM evaluation.followup ORDER BY n")
        self.assertEqual(rows[-2:], [(end, "open", True), (end + 2 * HOUR, "complete", False)])

    def test_the_waiting_of_the_last_candle_before_a_later_correction(self):
        """Codex's, round 26: the last candle waits when the window ends, its second read comes an hour later, and another one is corrected an hour after that. Nobody looked until then."""
        self.candles({3: 102})
        end = P + 120 * HOUR
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours', confirmed_at = open_time + interval '4 hours 2 minutes'")
        self.sql("UPDATE market.candles SET confirmed_at = %s WHERE open_time = %s", end + HOUR, P + 29 * 4 * HOUR)
        self.signal()
        followup.update(self.db, end - 3 * HOUR)
        self.corrected(20, 98.5, end + 2 * HOUR)
        followup.update(self.db, end + 4 * HOUR)
        self.assertEqual(self.sql("SELECT known_at, state, waiting, result FROM evaluation.followup ORDER BY n"),
                         [(end - 3 * HOUR, "open", False, None), (end, "open", True, None), (end + HOUR, "complete", False, "hit"), (end + 2 * HOUR, "open", True, None), (end + 2 * HOUR + MIN, "complete", False, "hit")])
        self.sums()

    def test_a_late_candle_before_a_later_correction(self):
        """The same with a candle that arrives late: excluded, waiting and complete, each one when it was so."""
        self.candles({3: 102})
        end = P + 120 * HOUR
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours', confirmed_at = open_time + interval '4 hours 2 minutes'")
        self.sql("UPDATE market.candles SET saved_at = %s, confirmed_at = %s WHERE open_time = %s", end + HOUR, end + 2 * HOUR, P + 29 * 4 * HOUR)
        self.signal()
        self.corrected(20, 98.5, end + 3 * HOUR)
        followup.update(self.db, end + 5 * HOUR)
        rows = self.sql("SELECT known_at, state, waiting FROM evaluation.followup ORDER BY n")
        self.assertEqual(rows, [(end, "excluded", False), (end + HOUR, "open", True), (end + 2 * HOUR, "complete", False), (end + 3 * HOUR, "open", True), (end + 3 * HOUR + MIN, "complete", False)])

    def test_what_one_load_writes_is_seen_at_once(self):
        """Codex's, round 26: one load confirms a candle and corrects another. From one waiting to the next: nobody saw a hit in between."""
        self.candles({3: 102})
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours', confirmed_at = open_time + interval '4 hours 2 minutes'")
        self.signal()
        followup.update(self.db, self.LATE)
        self.corrected(3, 103, self.LATE + HOUR, confirmed=None)
        began, seen = self.LATE + 3 * HOUR, self.LATE + 3 * HOUR + timedelta(seconds=2)
        self.sql("INSERT INTO market.candle_loads VALUES (1, %s, %s)", began, seen)
        self.sql("UPDATE market.candles SET confirmed_at = %s WHERE open_time = %s", began + timedelta(seconds=1), P + 8 * HOUR)
        self.corrected(20, 98.5, began, confirmed=HOUR)
        followup.update(self.db, self.LATE + 6 * HOUR)
        self.assertEqual(self.sql("SELECT known_at, state, result FROM evaluation.followup ORDER BY n"),
                         [(self.LATE, "complete", "hit"), (self.LATE + HOUR, "open", None), (seen, "open", None), (began + HOUR, "complete", "hit")])

    def test_every_version_is_what_there_was_then(self):
        """General, with invented histories at random: each version told afterwards is the one that somebody looking at that very instant would have seen, and between two of them nothing was different."""
        rng = random.Random(26)
        for _ in range(300):
            end, current, former = P + 120 * HOUR, [], []
            for k in range(30):
                t = P + k * 4 * HOUR
                saved = t + 4 * HOUR + (rng.choice((0, 0, 0, 5, 30)) * HOUR if k > 24 else 0 * HOUR)
                read = saved + rng.choice((MIN, MIN, MIN, 6 * HOUR))
                value = rng.choice((100.0, 100.0, 100.0, 97.0, 102.0)) if k in (3, 9, 27) else 100.0
                while rng.random() < (0.5 if k in (3, 27) else 0.02):
                    at = max(saved, t + 4 * HOUR) + rng.randint(1, 60) * HOUR
                    former.append((t, value, saved, at, read if read < at else None))
                    value, saved, read = rng.choice((97.0, 100.0, 102.0)), at, at + rng.choice((MIN, 9 * HOUR))
                if rng.random() > 0.02:
                    current.append((t, value, saved, read))
            history = [dict(signal_id=1, rule="1.0", pair="AAAUSDT", market="spot", timeframe="4h", side="bullish", published_at=P, kind="first", state="issued", decided_at=P + 10 * MIN, close=100, invalidation=98, target=102)]
            def seen(at):  # noqa: E306
                r = followup.follow(history, followup.as_of(at + US, current, former), at)
                return tuple(r[k] for k in ("state", "waiting", "result", "decided_at"))
            told = sorted(followup.instants(current, former, end))
            if not told:
                continue
            for a, b in zip(told, told[1:]):
                for at in (a + (b - a) / 3, b - US):
                    if at > a and at >= end - US:
                        self.assertEqual(seen(at), seen(a), (a, at, b))

    def test_two_corrections_between_two_follow_ups(self):
        """Codex's: a hit, a miss and a hit again. The miss is told, with its moment and its class, although nobody looked while it was in force."""
        self.candles({3: 102, 20: 97})
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours 5 minutes'")
        s = self.signal()
        followup.update(self.db, self.LATE)
        self.corrected(3, 97, self.LATE + HOUR)
        self.corrected(3, 103, self.LATE + 5 * HOUR)
        self.corrected(20, 98.5, self.LATE + 9 * HOUR)
        self.assertEqual((followup.update(self.db, self.LATE + 12 * HOUR), followup.update(self.db, self.LATE + 12 * HOUR)), (6, 0))
        rows = [tuple(followup.utc(v) for v in r) for r in self.sql("SELECT known_at, state, result, decided_at, class, marks FROM evaluation.followup WHERE signal_id = %s ORDER BY n", s)]
        first, second, third = (f"candle of {t} corrected {self.LATE + h * HOUR:%Y-%m-%d %H:%M:%S}" for t, h in (("2027-01-04 20:00", 1), ("2027-01-04 20:00", 5), ("2027-01-07 16:00", 9)))
        decided = P + 12 * HOUR
        waits, one, two, three = ("open", None, None, None), first, f"{first}; {second}", f"{first}; {second}; {third}"
        self.assertEqual(rows, [(self.LATE, "complete", "hit", decided, "on time", ""),
                                (self.LATE + HOUR, *waits, one), (self.LATE + HOUR + MIN, "complete", "miss", decided, "on time", one),
                                (self.LATE + 5 * HOUR, *waits, two), (self.LATE + 5 * HOUR + MIN, "complete", "hit", decided, "on time", two),
                                (self.LATE + 9 * HOUR, *waits, three), (self.LATE + 9 * HOUR + MIN, "complete", "hit", decided, "on time", three)])
        self.assertIn("result: none -> miss", self.sql("SELECT change FROM evaluation.followup ORDER BY n")[2][0])
        self.sums()

    def test_a_value_without_its_second_read_was_never_a_result(self):
        """It is told as waiting, and not as a miss. And another one, whose second read came after the correction of another candle, was not final then."""
        self.candles({3: 102})
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours 5 minutes'")
        self.signal()
        followup.update(self.db, self.LATE)
        self.corrected(3, 97, self.LATE + HOUR, confirmed=None)
        self.corrected(3, 103, self.LATE + 5 * HOUR, confirmed=3 * HOUR)
        self.corrected(20, 98.5, self.LATE + 6 * HOUR)                  # just before it, the 103 had no second read yet
        followup.update(self.db, self.LATE + 12 * HOUR)
        self.assertEqual(self.sql("SELECT state, waiting, result FROM evaluation.followup ORDER BY n"), [("complete", False, "hit"), *[("open", True, None)] * 3, ("complete", False, "hit")])      # with each of the three corrections, and with the last second read

    def test_each_revision_has_its_outcome(self):
        """Codex's: from 102 to 103 and back to 102 before anybody looks. With 103, it was not resolved."""
        self.candles({3: 102})
        s = self.signal()
        self.event(s, "revised", "issued", P + 2 * HOUR, 100, 98, 103)
        self.event(s, "revised", "issued", P + 3 * HOUR, 100, 98, 102)
        followup.update(self.db, self.LATE)
        r = self.now(s)
        self.assertEqual((r["result"], r["revised_result"], r["revisions"]), ("hit", None, "2027-01-04 14:00:00: unresolved; 2027-01-04 15:00:00: hit"))

    def test_nothing_of_after_now(self):
        """Codex's: a second read, a candle, a correction and a decision that come later than the moment that is told."""
        self.candles({3: 102})
        s, now, late = self.signal(), self.LATE, self.LATE + HOUR
        t = P + 29 * 4 * HOUR
        self.sql("UPDATE market.candles SET confirmed_at = %s WHERE open_time = %s", late, t)
        self.event(s, "withdrawn", "withdrawn", late)
        followup.update(self.db, now)
        self.assertEqual([self.now(s)[k] for k in ("state", "waiting", "result", "withdrawn", "marks")], ["open", True, None, False, ""])
        self.sql("UPDATE market.candles SET confirmed_at = saved_at, saved_at = %s WHERE open_time = %s", late, t)
        followup.update(self.db, now)
        self.assertEqual(self.now(s)["state"], "excluded")              # it was not there yet
        self.sql("UPDATE market.candles SET confirmed_at = %s, saved_at = open_time WHERE open_time = %s", now, t)
        self.corrected(3, 97, late)
        followup.update(self.db, now)
        self.assertEqual([self.now(s)[k] for k in ("state", "result", "marks")], ["complete", "hit", ""])
        followup.update(self.db, late + HOUR)
        self.assertEqual([self.now(s)[k] for k in ("result", "withdrawn")], ["miss", True])

    def test_a_correction_counts_from_when_it_can_be_seen(self):
        """Codex's: its load begins before the moment that is told, and ends after it."""
        self.candles({3: 102})
        s, began, seen = self.signal(), self.LATE - 2 * HOUR, self.LATE + HOUR
        self.sql("UPDATE market.candles SET confirmed_at = open_time + interval '5 hours', saved_at = open_time + interval '4 hours 5 minutes'")
        self.sql("INSERT INTO market.candle_loads VALUES (1, %s, %s)", began, seen)
        self.corrected(3, 97, began, confirmed=4 * HOUR)
        followup.update(self.db, self.LATE)
        self.assertEqual([self.now(s)[k] for k in ("state", "waiting", "result", "marks")], ["complete", False, "hit", ""])
        followup.update(self.db, self.LATE + 5 * HOUR)
        self.assertEqual(self.sql("SELECT known_at, state, result FROM evaluation.followup ORDER BY n"), [(self.LATE, "complete", "hit"), (seen, "open", None), (self.LATE + 2 * HOUR, "complete", "miss")])
        self.corrected(3, 102, began + 10 * HOUR)
        self.sql("INSERT INTO market.candle_loads VALUES (1, %s, %s)", began + 10 * HOUR, began + 11 * HOUR)
        followup.update(self.db, self.LATE + 20 * HOUR)
        self.assertEqual(self.now(s)["result"], "hit")

    def test_a_correction_at_the_very_end_of_the_window(self):
        """Codex's: the last candle is missing, and another one is corrected just then. Before that instant it was open, and in it, it waits."""
        self.candles({3: 100.5}, until=29)
        self.sql("UPDATE market.candles SET saved_at = open_time + interval '4 hours', confirmed_at = open_time + interval '4 hours 2 minutes'")
        s, end = self.signal(), P + 120 * HOUR
        self.corrected(3, 100.4, end, confirmed=HOUR)
        followup.update(self.db, end)
        self.assertEqual(self.sql("SELECT known_at, state, waiting FROM evaluation.followup ORDER BY n"), [(end - US, "open", False), (end, "open", True)])
        followup.update(self.db, end + 2 * HOUR)
        self.assertEqual((self.now(s)["state"], self.sql("SELECT count(*) FROM evaluation.followup")), ("excluded", [(3,)]))

    def test_an_older_moment_is_not_written_over_a_later_one(self):
        """Codex's: it had ended, and it is asked for with a moment from before the end."""
        self.candles({3: 102})
        s = self.signal()
        followup.update(self.db, self.LATE)
        good = self.now(s)
        self.assertEqual((followup.update(self.db, P + 119 * HOUR), followup.update(self.db, self.LATE - US), self.now(s)), (0, 0, good))

    def test_now_is_between_two_loads(self):
        """Codex's: a load is written down before `now` and ends after it. It is waited for, and then it is before both."""
        other, answers = psycopg2.connect(DSN), []
        self.addCleanup(other.close)
        self.candles({3: 102}, start=P)
        with other.cursor() as q:
            q.execute("INSERT INTO market.candle_loads VALUES (1, now(), clock_timestamp())")
        mine = psycopg2.connect(DSN)
        self.addCleanup(mine.close)
        worker = threading.Thread(target=lambda: answers.append(followup.update(mine)))
        worker.start()
        for _ in range(200):
            waits = self.sql("SELECT count(*) FROM pg_locks WHERE NOT granted AND relation = 'market.candle_loads'::regclass")[0][0]
            if waits:
                break
            time.sleep(0.02)
        self.assertEqual((waits, answers), (1, []))
        other.commit()
        worker.join(20)
        self.assertEqual(answers, [0])

    def test_the_candles_as_they_were(self):
        t, at = P, lambda h: P + h * HOUR
        current, former = [(t, 3.0, at(20), at(21)), (at(4), 9.0, at(8), at(9)), (at(8), 9.0, at(30), at(31))], [(t, 1.0, at(5), at(10), at(7)), (t, 2.0, at(10), at(20), None)]
        for h, wanted in ((5, {}), (6, {t: (1.0, False)}), (7, {t: (1.0, False)}), (8, {t: (1.0, True)}), (10, {t: (1.0, True), at(4): (9.0, True)}), (11, {t: (2.0, False), at(4): (9.0, True)}), (21, {t: (3.0, False), at(4): (9.0, True)}), (22, {t: (3.0, True), at(4): (9.0, True)})):
            self.assertEqual(followup.as_of(at(h), current, former), wanted, h)

    def test_a_correction_that_changes_nothing_is_told_too(self):
        """Codex's: from 100 to 101, between the two levels, and with its second read."""
        s = self.signal()
        self.candles()
        followup.update(self.db, self.LATE)
        self.sql("INSERT INTO market.candle_changes (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, saved_at, replaced_by, replaced_at) "
                 "SELECT pair, market, timeframe, open_time, open, high, low, close, 1, 1, 1, 1, now(), 1, %s FROM market.candles WHERE open_time = %s", T("2027-01-10 15:30"), P + 8 * HOUR)
        self.candles({3: 101})
        self.assertEqual((followup.update(self.db, self.LATE), followup.update(self.db, self.LATE)), (1, 0))
        r = self.now(s)
        self.assertEqual((r["result"], r["marks"]), ("unresolved", "candle of 2027-01-04 20:00 corrected 2027-01-10 15:30:00"))
        self.assertEqual(r["change"], "marks: none -> candle of 2027-01-04 20:00 corrected 2027-01-10 15:30:00")

    def test_the_levels_of_a_withdrawal_were_never_issued(self):
        """Codex's: silenced by a correction, with other levels. The last ones issued are what is compared."""
        self.candles({5: 102})
        s = self.signal()
        self.event(s, "withdrawn", "silenced", P + 2 * HOUR, 100, 97, 103)
        followup.update(self.db, self.LATE)
        self.assertEqual((self.now(s)["result"], self.now(s)["revised_result"], self.now(s)["withdrawn"]), ("hit", None, True))
        self.event(s, "reinstated", "issued", P + 3 * HOUR, 100, 96, 104)
        self.event(s, "withdrawn", "silenced", P + 4 * HOUR, 100, 98, 101)
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(s)["revised_result"], "unresolved")      # of 96 to 104, and not of 98 to 101

    def test_only_live_signals_from_2027_on(self):
        for k in (dict(published=T("2026-12-31 20:00")), dict(origin="historical", tf="1d", published=T("2027-01-05"))):
            self.signal(**k)
        s = self.signal(published=T("2027-01-01"))
        followup.update(self.db, self.LATE)
        self.assertEqual([r["signal_id"] for r in self.now()], [s])

    def test_the_database_refuses_what_contradicts_itself(self):
        s = self.signal()
        self.candles({3: 102})
        followup.update(self.db, self.LATE)
        copy = "INSERT INTO evaluation.followup (known_at, run, rule, signal_id, pair, timeframe, side, published_at, issued_at, window_end, close, invalidation, target, state, waiting, result, decided_at, class, marks, reason, withdrawn, change, revisions) SELECT known_at, run, {}, signal_id, pair, timeframe, side, {}, '' FROM evaluation.followup"
        for bad, why in (("published_at + interval '4 hours', issued_at + interval '4 hours', window_end + interval '4 hours', close, invalidation, target, state, waiting, result, decided_at, class, '', '', withdrawn, change", "cannot change its publication"),
                         ("published_at, issued_at + interval '1 day', window_end, close, invalidation, target, state, waiting, result, decided_at, class, '', '', withdrawn, change", "cannot change its publication"),
                         ("published_at, issued_at, window_end + interval '1 day', close, invalidation, target, state, waiting, result, decided_at, class, '', '', withdrawn, change", "check constraint"),
                         ("published_at, issued_at, window_end, close, invalidation, target, 'open', FALSE, result, decided_at, class, '', '', withdrawn, change", "check constraint"),
                         ("published_at, issued_at, window_end, close, invalidation, target, 'complete', FALSE, NULL, NULL, NULL, '', '', withdrawn, change", "check constraint")):
            with self.subTest(bad), self.assertRaisesRegex(psycopg2.Error, why):
                self.sql(copy.format("rule", bad))
        same = "published_at, issued_at, window_end, close, invalidation, target, state, waiting, result, decided_at, class, '', '', withdrawn, change"
        with self.assertRaisesRegex(psycopg2.Error, "cannot change its publication"):
            self.sql(copy.format("'1.1'", same))

    def test_a_failure_stays_here_and_market_does_not_change(self):
        self.signal()
        self.candles({3: 102})
        before = [self.sql(f"SELECT md5(string_agg(x::text, '|' ORDER BY x::text)) FROM market.{t} x") for t in ("candles", "signals", "runs")]
        self.assertEqual(followup.step(lambda: psycopg2.connect(DSN)), ("follow-up: 0 changes", []))      # these candles are of the future: nothing of them is told today
        real = followup.update
        with mock.patch.object(followup, "update", lambda db: real(db, self.LATE)):
            text, problems = followup.step(lambda: psycopg2.connect(DSN))
        self.assertEqual((text, problems), ("follow-up: 1 changes", []))
        with mock.patch.object(followup, "update", side_effect=RuntimeError("close 123.45")):
            text, problems = followup.step(lambda: psycopg2.connect(DSN))
        self.assertEqual((text, problems), ("follow-up: failed", ["follow-up: RuntimeError"]))
        self.assertEqual(followup.step(mock.Mock(side_effect=OSError))[1], ["follow-up: OSError"])
        self.assertEqual(before, [self.sql(f"SELECT md5(string_agg(x::text, '|' ORDER BY x::text)) FROM market.{t} x") for t in ("candles", "signals", "runs")])


@unittest.skipUnless(READY, "needs a disposable PostgreSQL")
class Publication(Opening):
    """With the invented repository of the lock: development and 2026 calculated, on invented prices."""
    test_it_gives_estimate_and_reading_and_no_verdict = test_each_condition_alone_closes = test_what_was_checked_is_what_is_used = test_the_second_snapshot_is_whole = test_a_reproduction_goes_in_with_the_same = None
    test_the_audit_of_development_is_a_record_of_that_result = test_a_short_snapshot_stops_it_without_any_case_of_2026 = None

    def setUp(self):
        super().setUp()
        self.db = fresh()
        self.addCleanup(self.db.close)

    sql = FollowUp.sql

    def seen(self):
        return tuple(self.sql(f"SELECT count(*) FROM evaluation.{v}")[0][0] for v in ("results_shown", "readings_shown", "shares_shown", "sensitivity_shown", "limits_shown"))

    def test_nothing_is_seen_until_it_is_published_and_a_reading_needs_both(self):
        dev, = store.load(self.db, self.root)
        self.assertEqual(store.load(self.db, self.root), [])
        evaluate.evaluate(self.root, "2026")
        late, = store.load(self.db, self.root)
        self.assertEqual(self.seen(), (0, 0, 0, 0, 0))
        steps = {"not published": [], "published": ["audited", "published"], "withdrawn": ["audited", "published", "withdrawn"]}
        for a, first in steps.items():
            for b, second in steps.items():
                with self.subTest(a + ", " + b):
                    try:
                        with self.db, self.db.cursor() as q:            # each combination, and back
                            for v, moves in ((dev, first), (late, second)):
                                for s in moves:
                                    q.execute("INSERT INTO evaluation.publication (version, state, by, words) VALUES (%s, %s, 'Owner', 'words of the owner')", (v, s))
                            count = lambda x: (q.execute(f"SELECT count(*) FROM evaluation.{x}"), q.fetchone()[0])[1]  # noqa: E731, B023
                            self.assertEqual(count("readings_shown"), 4 if a == b == "published" else 0)
                            for x in ("results_shown", "shares_shown", "sensitivity_shown", "limits_shown"):       # 2026 never without its development
                                seen = (q.execute(f"SELECT DISTINCT period FROM evaluation.{x} ORDER BY 1 DESC"), [r[0] for r in q.fetchall()])[1]  # noqa: B023
                                self.assertEqual(seen, ["development", "2026"] if a == b == "published" else ["development"] if a == "published" else [])
                            raise InterruptedError
                    except InterruptedError:
                        pass
        self.assertEqual(self.sql("SELECT count(*) FROM evaluation.comparisons WHERE version = %s AND (verdict IS NOT NULL OR conclusion IS NOT NULL)", late)[0][0], 0)

    def test_a_direction_is_not_read_with_a_label_on_either_side(self):
        """Codex's: a direction that was saved, beside a comparison with a label of E-6."""
        dev, = store.load(self.db, self.root)
        evaluate.evaluate(self.root, "2026")
        late, = store.load(self.db, self.root)
        for v in (dev, late):
            for state in ("audited", "published"):
                store.move(self.db, v, state, "words of the owner")
        read = "SELECT reading FROM evaluation.readings_shown WHERE timeframe = '4h' AND side = 'bullish'"
        with self.db, self.db.cursor() as q:                            # only here: the tables refuse to be edited
            q.execute("ALTER TABLE evaluation.comparisons DISABLE TRIGGER only_add; ALTER TABLE evaluation.readings DISABLE TRIGGER only_add")
            q.execute("UPDATE evaluation.readings SET reading = 'same direction'")
        self.assertEqual(self.sql(read), [("same direction",)])
        for v in (dev, late):
            self.sql("UPDATE evaluation.comparisons SET label = 'its interval fails', conclusion = CASE WHEN conclusion IS NULL THEN NULL ELSE 'none' END WHERE version = %s AND timeframe = '4h' AND side = 'bullish'", v)
            self.assertEqual(self.sql(read), [("described",)])
            self.assertEqual(self.sql("SELECT count(*) FROM evaluation.readings_shown WHERE reading = 'same direction'")[0][0], 3)
            self.sql("UPDATE evaluation.comparisons SET label = '', conclusion = verdict WHERE version = %s AND timeframe = '4h' AND side = 'bullish'", v)

    def test_the_first_state_can_only_be_calculated(self):
        """Codex's: a version without any state cannot begin by being published."""
        self.sql("INSERT INTO evaluation.versions (period, rule, first_moment, last_moment, run, commit, registration_sha, code_sha, snapshot_sha, cases_sha, result_sha, calculated_at, left_out_cases, left_out_issued) "
                 "VALUES ('development', '1.0', now(), now(), 1, 'x', 'x', 'x', 'x', 'x', 'x', now(), 0, 0)")
        v = self.sql("SELECT max(version) FROM evaluation.versions")[0][0]
        self.sql("INSERT INTO evaluation.limits VALUES (%s, 1, 'a limit')", v)
        for state in ("published", "audited", "withdrawn"):
            with self.assertRaisesRegex(psycopg2.Error, "cannot go from nothing"):
                store.move(self.db, v, state, "words of the owner")
        self.assertEqual((self.seen(), self.sql("SELECT count(*) FROM evaluation.publication")[0][0]), ((0, 0, 0, 0, 0), 0))

    def test_the_command_says_versions_and_never_a_figure(self):
        said, connect = StringIO(), lambda: psycopg2.connect(DSN)  # noqa: E731
        with redirect_stdout(said):
            for args in (["create"], ["state"], ["load"], ["load"], ["move", "1", "audited", "ChatGPT verified it, says the owner"], ["state"]):
                self.assertEqual(store.main(args, connect, self.root), 0)
            self.assertEqual((store.main(["publish"], connect, self.root), store.main(["move", "x", "audited", "words of the owner"], connect, self.root)), (2, 2))
            with self.assertRaisesRegex(psycopg2.Error, "cannot go"):
                store.main(["move", "1", "withdrawn", "words of the owner"], connect, self.root)
        mark = gate.results(gate.register(self.root))[-1]["result_sha"][:16]
        self.assertEqual(said.getvalue().split("\n")[:7], ["The schema evaluation is there.", "No result yet.", "Loaded: 1 new results. Nobody sees them until the owner publishes them.", "Loaded: 0 new results. Nobody sees them until the owner publishes them.",
                                                          "Version 1: audited.", f"1 development {mark} audited", store.__doc__.split("\n")[0]])
        self.assertEqual(self.seen(), (0, 0, 0, 0, 0))

    def test_the_recorded_result_goes_in_whole(self):
        """The real one of 2017 to 2025, if the register of this repository has it: figure by figure against its file, and nothing of it is seen before it is published. The files of the repository do not change."""
        rows = gate.results(gate.register(gate.ROOT)) if (gate.ROOT / gate.RUNS).is_file() else []
        if not rows:
            return
        names = [gate.RUNS, gate.HEAD, *(f"{gate.RESULTS}/{gate.result_file(gate.ROOT, r['period'], r['result_sha']).name}" for r in rows)]
        before = [(gate.ROOT / n).read_bytes() for n in names]
        value = json.loads(gate.read_result(gate.ROOT, rows[0]))
        v, *_ = store.load(self.db, gate.ROOT)
        self.assertEqual((len(store.load(self.db, gate.ROOT)), self.seen()), (0, (0, 0, 0, 0, 0)))
        for state in ("audited", "published"):
            store.move(self.db, v, state, "INVENTED, on a disposable database")
        said = {f"{tf} {side}": rest for tf, side, *rest in self.sql("SELECT timeframe, side, cases_high, cases_ordinary, estimate, low, high, verdict, conclusion FROM evaluation.results_shown WHERE period = 'development'")}
        same = said == {k: [c[x] for x in ("cases_high", "cases_ordinary", "estimate", "low", "high", "verdict", "conclusion")] for k, c in value["comparisons"].items()}
        checks = {(n, f"{tf} {side}"): rest for n, tf, side, *rest in self.sql('SELECT "check", timeframe, side, cases_high, cases_ordinary, estimate, low, high FROM evaluation.sensitivity_shown')}
        same_checks = checks == {(n, k): [c[x] for x in ("cases_high", "cases_ordinary", "estimate", "low", "high")] for n, x4 in value["sensitivity"].items() for k, c in x4.items()}
        cells = lambda c: (c["total"], c["excluded"], c["cases"], c["months"], c["enough"])  # noqa: E731
        told = sorted(self.sql("SELECT total, excluded, complete, months, enough FROM evaluation.shares_shown WHERE kind <> 'similar'")) == sorted(cells(c) for t in value["cases"].values() for c in t)
        quiet = self.sql("SELECT count(*), count(hit), count(*) FILTER (WHERE NOT enough AND (hit IS NOT NULL OR detail <> '{}')) FROM evaluation.shares_shown WHERE kind = 'similar'")[0]
        self.assertEqual((same, same_checks, told, quiet), (True, True, True, (len(value["similar"]), sum(c["enough"] for c in value["similar"]), 0)))      # true or false: a failure does not write a figure
        store.move(self.db, v, "withdrawn", "INVENTED, on a disposable database")
        self.assertEqual((self.seen(), self.sql("SELECT count(*) FROM evaluation.comparisons")[0][0]), ((0, 0, 0, 0, 0), 4))
        self.assertEqual([(gate.ROOT / n).read_bytes() for n in names], before)

    def test_only_the_owner_moves_it_and_in_order(self):
        v, = store.load(self.db, self.root)
        for state in ("published", "withdrawn", "calculated"):
            with self.assertRaisesRegex(psycopg2.Error, "cannot go"):
                store.move(self.db, v, state, "words of the owner")
        with self.assertRaises(psycopg2.Error):
            store.move(self.db, v, "audited", "ok")
        with self.assertRaises(psycopg2.Error):
            self.sql("INSERT INTO evaluation.publication (version, state, by, words) VALUES (%s, 'audited', 'Claude', 'it is right, I think')", v)
        for state in ("audited", "published", "withdrawn", "published"):
            store.move(self.db, v, state, "words of the owner")
        self.assertEqual(self.seen()[0], 4)

    def test_a_correction_replaces_and_the_original_stays(self):
        a, = store.load(self.db, self.root)
        for state in ("audited", "published"):
            store.move(self.db, a, state, "words of the owner")
        first = gate.results(gate.register(self.root), "development")[-1]["result_sha"]
        self.again(corrects=dict(result_sha=first, reason="a close was read in another hour"), labels={"1d bullish": "its interval fails more than declared: coverage"})
        self.go()
        b, = store.load(self.db, self.root)
        self.assertEqual(self.sql("SELECT replaces, reason FROM evaluation.versions WHERE version = %s", b), [(a, "a close was read in another hour")])
        self.assertEqual(self.sql("SELECT DISTINCT version FROM evaluation.results_shown"), [(a,)])           # until the new one is published
        for state in ("audited", "published"):
            store.move(self.db, b, state, "words of the owner")
        self.assertEqual(self.sql("SELECT DISTINCT version FROM evaluation.results_shown"), [(b,)])
        self.assertEqual(self.sql("SELECT conclusion FROM evaluation.results_shown WHERE timeframe = '1d' AND side = 'bullish'"), [("none",)])
        store.move(self.db, b, "withdrawn", "words of the owner")
        self.assertEqual(self.seen()[0], 0)                             # and the corrected one does not come back
        self.assertEqual(self.sql("SELECT count(DISTINCT version) FROM evaluation.comparisons")[0][0], 2)

    def test_a_correction_never_tells_of_one_that_was_not_published(self):
        """Codex's: the original stays in `calculated`, and only its correction is published."""
        a, = store.load(self.db, self.root)
        first = gate.results(gate.register(self.root), "development")[-1]["result_sha"]
        self.again(corrects=dict(result_sha=first, reason="a close was read in another hour"), labels={"1d bullish": "its interval fails more than declared: coverage"})
        self.go()
        b, = store.load(self.db, self.root)
        for state in ("audited", "published"):
            store.move(self.db, b, state, "words of the owner")
        self.assertEqual(self.sql("SELECT replaces, reason FROM evaluation.versions WHERE version = %s", b), [(a, "a close was read in another hour")])       # it is kept
        self.assertEqual(self.sql("SELECT DISTINCT version, replaces, correction FROM evaluation.results_shown"), [(b, None, None)])
        self.assertEqual(self.sql("SELECT version, replaces, reason FROM evaluation.in_force"), [(b, None, None)])
        views = [r[0] for r in self.sql("SELECT table_name FROM information_schema.views WHERE table_schema = 'evaluation'")]
        self.assertGreater(len(views), 8)
        for v in views:                                                # no view at all says its reason
            self.assertNotIn("another hour", str(self.sql(f"SELECT * FROM evaluation.{v}")), v)
        for state, wanted in (("audited", (b, None, None)), ("published", (b, a, "a close was read in another hour")), ("withdrawn", (b, None, None))):      # Codex's: and withdrawn afterwards
            store.move(self.db, a, state, "words of the owner")
            self.assertEqual(self.sql("SELECT DISTINCT version, replaces, correction FROM evaluation.results_shown"), [wanted])
            self.assertEqual(self.sql("SELECT version, replaces, reason FROM evaluation.in_force"), [wanted])

    def test_what_is_stored_is_what_was_recorded(self):
        v, = store.load(self.db, self.root)
        value = self.result()
        for n, c in value["comparisons"].items():
            tf, side = n.split()
            self.assertEqual(self.sql("SELECT cases_high, cases_ordinary, estimate, low, high, verdict, conclusion FROM evaluation.comparisons WHERE version = %s AND timeframe = %s AND side = %s", v, tf, side)[0], tuple(c[k] for k in ("cases_high", "cases_ordinary", "estimate", "low", "high", "verdict", "conclusion")))
        self.assertEqual(self.sql("SELECT sum(total), sum(open), sum(excluded), sum(complete) FROM evaluation.shares WHERE version = %s AND kind = 'all'", v)[0], tuple(value["states"]["cases"][k] for k in ("total", "open", "excluded", "complete")))
        for kind in ("band", "group", "year", "asset"):                # each cell of the result has its row, the small ones too
            cells = value["cases"][kind]
            self.assertEqual(sorted(self.sql("SELECT value, timeframe, side, volume, total, complete FROM evaluation.shares WHERE version = %s AND kind = %s", v, kind)), sorted((c[kind], c["timeframe"], c["side"], c["volume"], c["total"], c["cases"]) for c in cells))
        self.assertEqual(self.sql("SELECT count(DISTINCT band), count(*) FILTER (WHERE band <> value), bool_or(NOT enough AND hit IS NOT NULL) FROM evaluation.shares WHERE version = %s AND kind = 'band'", v)[0], (3, 0, True))
        left = value["left_out_between_periods"]
        self.assertGreater(left["cases"], 0)
        self.assertEqual(self.sql("SELECT left_out_cases, left_out_issued FROM evaluation.versions WHERE version = %s", v)[0], (left["cases"], left["issued"]))
        for bad in ("UPDATE evaluation.comparisons SET verdict = 'favorable'", "DELETE FROM evaluation.versions", "TRUNCATE evaluation.shares"):
            with self.assertRaisesRegex(psycopg2.Error, "only grows|foreign key"):
                self.sql(bad)
        with self.assertRaises(psycopg2.Error):                        # nobody else may look: the schema is closed
            self.sql("SET ROLE sultan_user; SELECT * FROM evaluation.versions")


del World, Opening
assert analysis.KINDS and datetime and timezone
if __name__ == "__main__":
    unittest.main()
