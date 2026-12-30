"""python -m unittest test_database        step 6 on a DISPOSABLE PostgreSQL. Invented signals and prices only.

  SULTAN_TEST_DSN    a database whose name contains "test". Its schemas `market` and `evaluation` are dropped
  SULTAN_MARKET      the folder with schema.sql and signals.sql of the engine; by default, the one of this repository
"""
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import psycopg2

import analysis
import evaluate
import followup
import gate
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
    store.create(db)
    store.create(db)                                                   # safe to run again
    return db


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
        self.assertEqual((len(self.now()), r["class"], r["issued_at"], r["marks"]), (1, "on time", P + 10 * MIN, "withdrawn before it was decided; reinstated"))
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
        self.assertEqual((r["target"], r["result"], r["revised_result"], r["marks"]), (102, "hit", "unresolved", "revised"))

    def test_the_states_and_the_regression_of_round_14(self):
        s = self.signal()
        self.candles({3: 102}, until=10)
        followup.update(self.db, P + 41 * HOUR)
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["result"]), ("open", False, None))       # reached, and still open
        followup.update(self.db, self.LATE)                             # the Mac was off: what is not there has not been downloaded
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["reason"]), ("open", True, "a candle of its window has not been downloaded yet"))
        self.candles({3: 102}, missing=(12,), waiting=(20,))
        followup.update(self.db, self.LATE)
        self.assertEqual((self.now(s)["state"], self.now(s)["waiting"], self.now(s)["reason"]), ("open", True, "a candle of its window waits for its second read"))
        self.sums()
        self.candles({3: 102}, missing=(12,))
        followup.update(self.db, self.LATE)
        self.assertEqual((self.now(s)["state"], self.now(s)["reason"]), ("excluded", "missing: 2027-01-06 08:00"))
        self.sums()

    def test_a_correction_of_binance_is_another_version_and_the_former_stays(self):
        s = self.signal()
        self.candles({3: 102})
        self.assertEqual(followup.update(self.db, self.LATE), 1)
        self.assertEqual(followup.update(self.db, self.LATE), 0)        # nothing new, nothing written
        self.candles({3: 97}, waiting=(3,))
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(s)["state"], "open")
        self.candles({3: 97})
        followup.update(self.db, self.LATE)
        self.assertEqual(self.now(s)["result"], "miss")
        self.assertEqual([r[0] for r in self.sql("SELECT result FROM evaluation.followup ORDER BY n")], ["hit", None, "miss"])
        for bad in ("UPDATE evaluation.followup SET result = 'hit'", "DELETE FROM evaluation.followup", "TRUNCATE evaluation.followup"):
            with self.assertRaisesRegex(psycopg2.Error, "only grows"):
                self.sql(bad)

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
        copy = "INSERT INTO evaluation.followup (signal_id, pair, timeframe, side, published_at, issued_at, window_end, close, invalidation, target, state, waiting, result, decided_at, class, marks, reason) SELECT signal_id, pair, timeframe, side, {} FROM evaluation.followup"
        for bad, why in (("published_at + interval '4 hours', issued_at + interval '4 hours', window_end + interval '4 hours', close, invalidation, target, state, waiting, result, decided_at, class, '', ''", "cannot change its publication"),
                         ("published_at, issued_at + interval '1 day', window_end, close, invalidation, target, state, waiting, result, decided_at, class, '', ''", "cannot change its publication"),
                         ("published_at, issued_at, window_end + interval '1 day', close, invalidation, target, state, waiting, result, decided_at, class, '', ''", "check constraint"),
                         ("published_at, issued_at, window_end, close, invalidation, target, 'open', FALSE, result, decided_at, class, '', ''", "check constraint"),
                         ("published_at, issued_at, window_end, close, invalidation, target, 'complete', FALSE, NULL, NULL, NULL, '', ''", "check constraint")):
            with self.subTest(bad), self.assertRaisesRegex(psycopg2.Error, why):
                self.sql(copy.format(bad))

    def test_a_failure_stays_here_and_market_does_not_change(self):
        self.signal()
        self.candles({3: 102})
        before = [self.sql(f"SELECT md5(string_agg(x::text, '|' ORDER BY x::text)) FROM market.{t} x") for t in ("candles", "signals", "runs")]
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
    test_it_gives_estimate_and_reading_and_no_verdict = test_each_condition_alone_closes = None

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
                            self.assertEqual(count("results_shown"), 4 * ((a == "published") + (b == "published")))
                            raise InterruptedError
                    except InterruptedError:
                        pass
        self.assertEqual(self.sql("SELECT count(*) FROM evaluation.comparisons WHERE version = %s AND (verdict IS NOT NULL OR conclusion IS NOT NULL)", late)[0][0], 0)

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
        f = self.root / gate.REGISTRATION
        f.write_text(gate.dump(json.loads(f.read_text()) | dict(corrects=dict(result_sha=first, reason="a close was read in another hour"), labels={"1d bullish": "its interval fails more than declared: coverage"})))
        commit, mark = self.commit(self.root), gate.sha(f.read_bytes())
        self.edit(gate.AUDIT, commit=commit, registration_sha=mark)
        given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"]
        self.edit(gate.AUTHORIZATION, authorizations=[given[0] | dict(registration_sha=mark)])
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

    def test_what_is_stored_is_what_was_recorded(self):
        v, = store.load(self.db, self.root)
        value = self.result()
        for n, c in value["comparisons"].items():
            tf, side = n.split()
            self.assertEqual(self.sql("SELECT cases_high, cases_ordinary, estimate, low, high, verdict, conclusion FROM evaluation.comparisons WHERE version = %s AND timeframe = %s AND side = %s", v, tf, side)[0], tuple(c[k] for k in ("cases_high", "cases_ordinary", "estimate", "low", "high", "verdict", "conclusion")))
        self.assertEqual(self.sql("SELECT sum(total), sum(open), sum(excluded), sum(complete) FROM evaluation.shares WHERE version = %s AND kind = 'all'", v)[0], tuple(value["states"]["cases"][k] for k in ("total", "open", "excluded", "complete")))
        for bad in ("UPDATE evaluation.comparisons SET verdict = 'favorable'", "DELETE FROM evaluation.versions", "TRUNCATE evaluation.shares"):
            with self.assertRaisesRegex(psycopg2.Error, "only grows|foreign key"):
                self.sql(bad)
        with self.assertRaises(psycopg2.Error):                        # nobody else may look: the schema is closed
            self.sql("SET ROLE sultan_user; SELECT * FROM evaluation.versions")


del World, Opening
assert analysis.KINDS and datetime and timezone
if __name__ == "__main__":
    unittest.main()
