"""Signals of V2.3: the examples of V2_3_EXAMPLES.md, the frozen reference, and the record on a disposable database.

The first two classes need no database. The others need a disposable one (see test_market.py)."""
import re
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pandas as pd
import psycopg2

import check_signals
import load_market as m
import signals as G
import structure as S
import test_indicators
from test_indicators import walk
from test_market import DSN
from test_structure import R, dated

H = timedelta(hours=1)
MONDAY = datetime(2026, 3, 2, tzinfo=timezone.utc)
SPOT = ("AAAUSDT", "spot")


def reaction(at, side="bullish", volume="high volume", condition="ranging", ratio=1.8):
    """A row of market.structure with its candle; at: publication on 4h, in hours after that Monday."""
    r = dict(open_time=MONDAY + at * H - 4 * H, condition=condition, close=103.0 if side == "bullish" else 97.0, volume=ratio * 10, volume_ratio=ratio)
    for zone in G.SIDES.values():
        r |= {f"{zone}_{k}": None for k in ("low", "high", "pivots", "touches", "reaction", "distance")}
    for one, zone, low, high in (("bullish", "support", 95.0, 100.0), ("bearish", "resistance", 100.0, 105.0)):
        if side in (one, "both"):
            r |= {f"{zone}_low": low, f"{zone}_high": high, f"{zone}_pivots": 3, f"{zone}_touches": 2, f"{zone}_reaction": volume, f"{zone}_distance": 0.8}
    return r


def states(*found, **more):
    out = G.calculate("spot", "4h", sorted(found, key=lambda r: r["open_time"]), {}, {}, ())
    return {(side, int((t + 4 * H - MONDAY) / H)): state for (side, t), (state, _) in out.items()}


class Examples(unittest.TestCase):
    def test_silence(self):
        self.assertEqual(states(reaction(0), reaction(116)), {("bullish", 0): "issued", ("bullish", 116): "silenced"})
        self.assertEqual(states(reaction(0), reaction(120)), {("bullish", 0): "issued", ("bullish", 120): "issued"})
        self.assertEqual(states(reaction(0), reaction(124)), {("bullish", 0): "issued", ("bullish", 124): "issued"})
        self.assertEqual(states(reaction(0), reaction(4, "bearish")), {("bullish", 0): "issued", ("bearish", 4): "issued"})
        self.assertEqual(states(reaction(0), reaction(60), reaction(124)), {("bullish", 0): "issued", ("bullish", 60): "silenced", ("bullish", 124): "issued"})
        self.assertEqual(states(reaction(0, volume="ordinary volume"), reaction(4)), {("bullish", 4): "issued"})

    def test_both_sides_of_a_candle(self):
        out = G.calculate("spot", "4h", [reaction(0, "both")], {}, {}, ())
        self.assertEqual([(state, v["both_sides"]) for state, v in out.values()], [("issued", True)] * 2)
        self.assertIn("both sides", G.warnings(next(iter(out.values()))[1]))
        out = G.calculate("spot", "4h", [reaction(-60), reaction(0, "both")], {}, {}, ())       # one of the two is silenced
        self.assertFalse(any(v["both_sides"] for _, v in out.values()))

    def test_levels(self):
        self.assertEqual(G.levels("bullish", 95, 100, 103), (95, 111))
        self.assertEqual(G.levels("bearish", 100, 105, 97), (105, 89))

    def test_daily_context(self):
        sunday, monday, tuesday = (datetime(2026, 3, d, tzinfo=timezone.utc) for d in (8, 9, 10))
        before = {sunday: (True, "falling", set())}

        def label(day=None, published=tuesday + 8 * H, stored=(sunday, monday)):
            return G.daily_context("bullish", published, before | ({monday: day} if day else {}), set(stored))
        self.assertEqual(label(stored=[sunday]), (monday, "unavailable", "daily candle missing"))
        self.assertEqual(label(), (monday, "unavailable", "daily candle not confirmed"))
        self.assertEqual(label((False, None, set()))[1:], ("unavailable", "fewer than 150 earlier daily candles"))
        self.assertEqual(label((True, "ranging", {"bullish", "bearish"}))[1:], ("no daily direction", "signals on both sides"))
        self.assertEqual(label((True, "rising", {"bearish"}))[1:], ("disagree", "bearish signal"))
        self.assertEqual(label((True, "rising", set()))[1:], ("agree", "rising, no new signal"))
        self.assertEqual(label((True, "falling", set()))[1:], ("disagree", "falling, no new signal"))
        for c in ("ranging", "indeterminate"):
            self.assertEqual(label((True, c, set()))[1:], ("no daily direction", f"{c}, no new signal"))
        self.assertEqual(label((True, "rising", set()), published=tuesday), (monday, "agree", "rising, no new signal"))
        self.assertEqual(label((True, "rising", set()), published=monday + 20 * H), (sunday, "disagree", "falling, no new signal"))

    def test_the_only_source(self):
        """Structure is read from market.structure_final and from nowhere else (F-07)."""
        here = Path(G.__file__).parent
        for name in ("signals.py", "signals.sql"):
            read = set(re.findall(r"market\.(structure\w*|indicators\w*|reading|latest)", (here / name).read_text()))
            self.assertEqual(read, {"structure_final"}, name)

    def test_volume_note(self):
        t = datetime(2026, 3, 10, 8, tzinfo=timezone.utc)
        week = {datetime(2026, 3, d, tzinfo=timezone.utc): 50e6 for d in range(3, 10)}
        day = datetime(2026, 3, 9, tzinfo=timezone.utc)
        self.assertEqual(G.volume_note("spot", t, week), "enough volume")
        self.assertEqual(G.volume_note("spot", t, week | {day: 49.3e6}), "little volume")
        self.assertEqual(G.volume_note("spot", t, {k: v for k, v in week.items() if k != day}), "unverified")
        self.assertEqual(G.volume_note("spot", t, week | {day + 24 * H: 0.0}), "enough volume")    # the day of the candle is not over
        self.assertEqual(G.volume_note("perpetual", t, week), "perpetual contract")


class Reference(unittest.TestCase):
    """The frozen reference on random charts: the same signals, zones, volumes and daily labels."""
    def test_signals_and_context(self):
        total = labels = 0
        for seed in range(3):
            four, one = dated(walk(1800, seed=seed)), dated(walk(500, seed=seed + 50))
            one["t"] = pd.date_range("2023-10-20", periods=500, freq="D", tz="UTC")
            found = {}
            for tf, d in (("1d", one), ("4h", four)):
                x = S.calculate(d, tf)
                rows = [dict(open_time=t.to_pydatetime(), close=c, volume=v, **r) for t, c, v, r in zip(d.t, d.close, d.volume, x.to_dict("records"))]
                if tf == "1d":
                    out = G.calculate("spot", tf, rows, {})
                    days = {r["open_time"]: (r["enough_history"], r["condition_after"], {s for (s, t), (state, _) in out.items() if t == r["open_time"] and state == "issued"}) for r in rows}
                else:
                    out = G.calculate("spot", tf, rows, {}, days, set(days))
                found[tf] = out
                expected = {({"alcista": "bullish", "bajista": "bearish"}[e["side"]], e["time"].to_pydatetime()): e for e in R.screen_alerts(R.reactions(R.Series(d.assign(timestamp=d.t)), R.CORRECTED))}
                self.assertEqual({k for k, (state, _) in out.items() if state == "issued"}, set(expected))
                for k, e in expected.items():
                    self.assertEqual(out[k][1]["distance"], e["distance"])
                total += len(expected)
            daily = R.Series(one.assign(timestamp=one.t))
            words = {"coinciden": "agree", "se contradicen": "disagree", "sin dirección diaria": "no daily direction"}
            for (side, t), (state, v) in found["4h"].items():
                if v["daily_context"] != "unavailable" and v["daily_reason"] != "signals on both sides":
                    context = R.daily_context(daily, pd.Timestamp(t) + 4 * H)
                    self.assertEqual(v["daily_context"], words[R.agreement({"bullish": "alcista", "bearish": "bajista"}[side], context)], (side, t))
                    labels += 1
        self.assertGreater(total, 25)
        self.assertGreater(labels, 10)


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class Record(unittest.TestCase):
    """The record, with rows of market.structure written by hand."""
    def setUp(self):
        self.db = psycopg2.connect(DSN)
        self.addCleanup(self.db.close)
        self.sql("DROP SCHEMA IF EXISTS market CASCADE")
        m.create(self.db)
        G.create(self.db)
        self.sql("INSERT INTO market.assets (pair, market) VALUES ('AAAUSDT', 'spot')")
        self.run_id = self.sql("INSERT INTO market.runs (job) VALUES ('test') RETURNING run_id")[0][0]
        for tf, start, n in (("4h", MONDAY - 40 * H, 100), ("1d", MONDAY - 240 * H, 25)):
            self.sql("INSERT INTO market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) "
                     "SELECT 'AAAUSDT', 'spot', %s, %s + g * %s, 100, 110, 90, 100, 10, 60e6, 1, %s, now() FROM generate_series(0, %s) g", tf, start, G.LENGTH[tf], self.run_id, n - 1)
            self.sql("INSERT INTO market.structure (pair, market, timeframe, open_time, formulas, enough_history, condition, condition_after) "
                     "SELECT pair, market, timeframe, open_time, 1, TRUE, 'ranging', 'rising' FROM market.candles WHERE timeframe = %s", tf)
        self.found = {}

    def sql(self, text, *args):
        self.assertIn("test", self.db.info.dbname)
        with self.db, self.db.cursor() as q:
            q.execute(text, args or None)
            return q.fetchall() if q.description else None

    def data(self, *found, tf="4h"):
        """The rule now gives exactly these reactions."""
        self.sql("UPDATE market.structure SET support_reaction = NULL, resistance_reaction = NULL WHERE timeframe = %s", tf)
        for r in found:
            names = [k for k in r if k not in ("open_time", "close", "volume")]
            self.sql(f"UPDATE market.structure SET {', '.join(f'{k} = %s' for k in names)} WHERE timeframe = %s AND open_time = %s", *(r[k] for k in names), tf, r["open_time"])
            self.sql("UPDATE market.candles SET close = %s, volume_base = %s WHERE timeframe = %s AND open_time = %s", r["close"], r["volume"], tf, r["open_time"])
        self.ready()

    def ready(self, *frames):
        for tf in frames or ("4h", "1d"):
            self.sql("INSERT INTO market.calculations (pair, market, timeframe, result, through, saved, formulas) SELECT pair, market, timeframe, 'structure', max(open_time), max(saved_at), 1 "
                     "FROM market.candles WHERE timeframe = %s GROUP BY 1, 2, 3 ON CONFLICT (pair, market, timeframe, result) DO UPDATE SET through = EXCLUDED.through, saved = EXCLUDED.saved", tf)

    def start(self, at):
        self.sql("INSERT INTO market.signal_start (at) VALUES (%s)", at)

    def update(self):
        self.run_id = self.sql("INSERT INTO market.runs (job) VALUES ('test') RETURNING run_id")[0][0]
        return G.update(self.db, self.run_id)

    def now(self, column="state"):
        return {int((t + 4 * H - MONDAY) / H): v for t, v in self.sql(f"SELECT open_time, {column} FROM market.signals_today WHERE timeframe = '4h' ORDER BY open_time")}

    def counts(self):
        return self.sql("SELECT (SELECT count(*) FROM market.signals), (SELECT count(*) FROM market.signal_events)")[0]

    def all(self, source="market.signals_today"):
        """Every field of every signal, as it is shown."""
        return self.sql(f"SELECT * FROM {source} ORDER BY signal_id")

    def kept(self):
        """Every decision in force of the record, in all its fields."""
        return {(r[0], r[1], r[2].astimezone(timezone.utc)): (r[3], tuple(x.astimezone(timezone.utc) if isinstance(x, datetime) else x for x in r[4:]))
                for r in self.sql(f"SELECT timeframe, side, open_time, state, {', '.join(G.VALUES)} FROM market.signals_recorded('infinity') WHERE state <> 'withdrawn' AND pair = 'AAAUSDT'")}

    def assertAsFromZero(self, later=0):
        """What is valid in the record is what the rule gives on the candles as they are now, calculated again without looking at the record.
        later: how many there are after the last candle that can be calculated now. They stay, and nothing says yet whether they are right."""
        found, days, all_days = {}, {}, set()
        amounts = {t.astimezone(timezone.utc): float(a) for t, a in self.sql("SELECT open_time, volume_usdt FROM market.candles WHERE timeframe = '1d' AND confirmed_at IS NOT NULL")}
        for tf in ("1d", "4h"):
            names = ["open_time", "condition", "volume_ratio", "condition_after", "enough_history"] + [f"{z}_{k}" for z in G.SIDES.values() for k in ("low", "high", "pivots", "touches", "reaction", "distance")]
            rows = [dict(zip([*names, "close", "volume"], r)) for r in self.sql(f"SELECT {', '.join('s.' + n for n in names)}, c.close::float8, c.volume_base::float8 FROM market.structure s "
                                                                                "JOIN market.candles c USING (pair, market, timeframe, open_time) WHERE timeframe = %s ORDER BY open_time", tf)]
            rows = [r | dict(open_time=r["open_time"].astimezone(timezone.utc)) for r in rows]
            out = G.calculate("spot", tf, rows, amounts, days, all_days)
            if tf == "1d":
                days = {r["open_time"]: (r["enough_history"], r["condition_after"], {side for (side, t), (state, _) in out.items() if t == r["open_time"] and state == "issued"}) for r in rows}
                all_days = set(days)
            found |= {(tf, *k): (state, tuple(v[x] for x in G.VALUES)) for k, (state, v) in out.items()}
        kept = self.kept()
        last = {tf: t.astimezone(timezone.utc) for tf, t in self.sql("SELECT timeframe, max(open_time) FROM market.structure GROUP BY 1")}
        beyond = {k for k in kept if k[2] > last[k[0]]}
        self.assertEqual((len(beyond), {k: v for k, v in kept.items() if k not in beyond}), (later, found))

    def test_a_b_c(self):
        a, b, c = reaction(0), reaction(60), reaction(124)
        self.data(a, b, c)
        self.update()
        self.assertEqual((self.now(), self.counts()), ({0: "issued", 60: "silenced", 124: "issued"}, (3, 0)))
        moment = self.sql("SELECT clock_timestamp()")[0][0]
        before, good = self.moment(), self.all()
        self.assertEqual((self.update(), self.counts()), (({}, []), (3, 0)))
        self.data(b, c)
        self.update()
        self.assertEqual((self.now(), self.counts()), ({0: "withdrawn", 60: "issued", 124: "silenced"}, (3, 3)))
        self.assertAsFromZero()
        self.assertEqual(self.sql("SELECT kind, count(*) FROM market.signal_events GROUP BY 1 ORDER BY 1"), [("issued", 1), ("withdrawn", 2)])
        self.assertIn("silences it", self.now("reason")[124])
        self.assertIn(G.AFTER, self.now("warnings")[60])
        self.assertEqual((self.update(), self.counts()), (({}, []), (3, 3)))
        self.assertEqual({s for s, in self.sql("SELECT open_time FROM market.signals_at(%s) WHERE state = 'issued'", moment)}, {a["open_time"], c["open_time"]})
        self.assertEqual(self.all(before), good)
        self.data(a, b, c)
        self.update()
        self.assertEqual((self.now(), self.counts()), ({0: "issued", 60: "silenced", 124: "issued"}, (3, 6)))
        self.assertEqual(self.sql("SELECT kind FROM market.signal_events ORDER BY event_id DESC LIMIT 3"), [("reinstated",), ("withdrawn",), ("reinstated",)])
        self.assertAsFromZero()
        self.data(reaction(0, ratio=1.7), b, c)
        self.assertEqual(self.update()[0], {"historical revised": 1})
        self.assertEqual((self.now("volume_ratio")[0], self.sql("SELECT volume_ratio FROM market.signals WHERE open_time = %s", a["open_time"])), (1.7, [(1.8,)]))
        self.assertIn("volume_ratio", self.now("reason")[0])
        self.assertAsFromZero()

    def test_not_confirmed_adds_nothing(self):
        self.data(reaction(0), reaction(60))
        self.update()
        before, good = self.moment(), self.all()
        later = MONDAY + 30 * H                                             # between the two
        self.sql("UPDATE market.candles SET confirmed_at = NULL WHERE timeframe = '4h' AND open_time = (SELECT max(open_time) FROM market.candles WHERE timeframe = '4h' AND open_time < %s)", later)
        self.assertEqual(self.update(), ({"series whose verification changed": 1}, ["AAAUSDT 4h"]))
        self.assertEqual(self.sql("SELECT state FROM market.signals_now WHERE timeframe = '4h'"), [("no definitive reading",)])
        # Calculated again up to the last definitive candle: the later signal cannot be judged, and stays
        self.sql("DELETE FROM market.structure WHERE timeframe = '4h' AND open_time >= %s", later - 8 * H)
        self.sql("UPDATE market.calculations SET through = (SELECT max(open_time) FROM market.structure WHERE timeframe = '4h') WHERE timeframe = '4h' AND result = 'structure'")
        self.assertEqual((self.update()[1], self.counts()), ([], (2, 0)))
        self.assertAsFromZero(later=1)
        self.assertEqual(self.now("recorded_state"), {0: "issued", 60: "silenced"})
        self.assertEqual(self.now(), {0: "issued", 60: "not verified now"})
        self.assertEqual(self.sql("SELECT state FROM market.signals_now WHERE timeframe = '4h'"), [("no definitive reading",)])
        during, hidden = self.moment(), self.all()
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")      # its second read arrives
        self.sql("INSERT INTO market.structure (pair, market, timeframe, open_time, formulas, enough_history, condition, condition_after) "
                 "SELECT pair, market, timeframe, open_time, 1, TRUE, 'ranging', 'rising' FROM market.candles WHERE timeframe = '4h' ON CONFLICT DO NOTHING")
        self.data(reaction(0), reaction(60))
        self.assertEqual((self.update()[1], self.counts(), self.all()), ([], (2, 0), good))
        self.assertAsFromZero()
        self.assertEqual((self.all(before), self.all(during)), (good, hidden))

    def test_live_late_and_historical(self):
        self.data(reaction(0), reaction(4, "bearish"))
        self.start(MONDAY + 2 * H)
        self.assertEqual(self.update()[0], {"historical issued": 1, "live issued": 1})
        self.assertEqual(self.sql("SELECT origin, warnings LIKE '%%issued late%%' FROM market.signals ORDER BY open_time"), [("historical", False), ("live", True)])
        self.data(reaction(0), reaction(4, "bearish", ratio=1.6))           # a revision keeps what was said of its issue
        self.update()
        self.assertIn("issued late", self.now("warnings")[4])

    def test_new_after_a_correction(self):
        self.data(reaction(124))
        self.update()
        before, good = self.moment(), self.all()
        self.data(reaction(0), reaction(124))
        self.update()
        self.assertEqual(self.all(before), good)
        self.assertEqual([G.AFTER in self.now("warnings")[k] for k in (0, 124)], [True, False])
        self.assertAsFromZero()

    def test_daily_context_arrives_later_and_is_not_lost(self):
        self.data(reaction(8))                                              # Monday 08:00: context of Sunday
        sunday = MONDAY - 24 * H
        self.sql("UPDATE market.candles SET confirmed_at = NULL WHERE timeframe = '1d' AND open_time >= %s", sunday)
        self.sql("UPDATE market.calculations SET through = %s WHERE timeframe = '1d' AND result = 'structure'", sunday - 24 * H)
        self.update()
        self.assertEqual((self.now(), self.now("daily_reason")), ({8: "issued"}, {8: "daily candle not confirmed"}))
        self.assertIn("unavailable", self.now("explanation")[8])
        self.sql("UPDATE market.candles SET confirmed_at = now()")
        self.ready()
        self.assertEqual(self.update()[0], {"historical revised": 1})
        self.assertEqual(self.now("daily_context"), {8: "agree"})
        self.assertEqual(self.sql("SELECT daily_context FROM market.signals"), [("unavailable",)])
        self.assertAsFromZero()

    def lose(self, day):
        """The daily candle of that day is corrected and waits for its second read; its structure is calculated up to the day before."""
        self.sql("UPDATE market.candles SET confirmed_at = NULL, saved_at = clock_timestamp() WHERE timeframe = '1d' AND open_time = %s", day)
        self.sql("DELETE FROM market.structure WHERE timeframe = '1d' AND open_time >= %s", day)
        self.sql("UPDATE market.calculations SET through = %s WHERE timeframe = '1d' AND result = 'structure'", day - 24 * H)

    def recover(self):
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
        self.sql("INSERT INTO market.structure (pair, market, timeframe, open_time, formulas, enough_history, condition, condition_after) "
                 "SELECT pair, market, timeframe, open_time, 1, TRUE, 'ranging', 'rising' FROM market.candles WHERE timeframe = '1d' ON CONFLICT DO NOTHING")
        self.ready("1d")

    def look(self, source="market.signals_today"):
        """What is shown of the signal of Monday 08:00: state, verification, context, volume and warnings; and what was recorded."""
        return self.sql(f"SELECT state, verification, daily_context, volume_note, warnings, recorded_daily_context, recorded_volume_note FROM {source} WHERE timeframe = '4h'")[0]

    def moment(self):
        return "market.signals_at('%s')" % self.sql("SELECT clock_timestamp()")[0][0].isoformat()

    def test_context_and_volume_that_lose_their_confirmation(self):
        """The case of ChatGPT's round 6: the labels were kept and shown without a warning."""
        self.data(reaction(8))
        self.update()
        good = ("issued", "verified", "agree", "enough volume", "", "agree", "enough volume")
        lost = ("issued", "verified in part", "unavailable", "unverified", "volume unverified: seven final days are not available; daily context unavailable", "agree", "enough volume")
        self.assertEqual(self.look(), good)
        before = self.moment()
        self.lose(MONDAY - 24 * H)
        self.assertEqual(self.look(), lost)                                 # at once, without waiting for a run
        self.assertEqual(self.update()[0], {"series whose verification changed": 1})
        self.assertEqual((self.look(), self.counts()), (lost, (1, 0)))      # the record has no change
        self.assertIn("NOT VERIFIED NOW", self.now("explanation")[8])
        during = self.moment()
        self.assertEqual(self.update()[0], {})
        self.recover()
        self.assertEqual(self.look(), lost)                                 # final again, and not calculated with it yet
        self.assertEqual(self.update()[0], {"series whose verification changed": 1})
        self.assertEqual((self.look(), self.counts()), (good, (1, 0)))
        self.assertEqual((self.look(before), self.look(during), self.look(self.moment())), (good, lost, good))

    def test_only_what_depends_on_the_candle_is_in_doubt(self):
        self.data(reaction(8))                                              # context of Sunday 1; volume of 23 February to 1 March
        self.update()
        self.lose(MONDAY - 9 * 24 * H)                                      # Saturday 21 February: trend yes, volume no
        self.assertEqual(self.look()[:4], ("issued", "verified in part", "unavailable", "enough volume"))
        self.recover()
        self.update()
        self.lose(MONDAY)                                                   # the day of the signal itself: neither
        self.assertEqual(self.look()[:4], ("issued", "verified", "agree", "enough volume"))

    def test_a_correction_not_calculated_yet_hides_the_signal(self):
        """The first finding of round 6: same last candle, corrected data, signals of before."""
        last = self.sql("SELECT max(open_time) FROM market.structure WHERE timeframe = '4h'")[0][0].astimezone(timezone.utc)
        at = int((last + 4 * H - MONDAY) / H)
        self.data(reaction(0), reaction(at))
        self.update()

        def seen():
            return self.now()[0], self.now()[at], self.sql("SELECT state, last_signal, condition_now, signals_in_doubt FROM market.signals_now WHERE timeframe = '4h'")[0]
        self.assertEqual(seen(), ("issued", "issued", ("bullish signal", "bullish", "rising", 0)))
        before, good = self.moment(), self.all()
        corrected = MONDAY + 20 * H
        self.sql("UPDATE market.candles SET close = 101, saved_at = clock_timestamp(), confirmed_at = NULL WHERE timeframe = '4h' AND open_time = %s", corrected)
        hidden = ("issued", "not verified now", ("no definitive reading", "bullish", None, 1))
        self.assertEqual(seen(), hidden)
        self.sql("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
        self.assertEqual(seen(), hidden)                                    # final, structure not calculated
        self.ready("4h")
        self.assertEqual(seen(), hidden)                                    # structure calculated, signals not: the same last candle
        self.assertIn("signals are not calculated", self.sql("SELECT reason FROM market.signals_now WHERE timeframe = '4h'")[0][0])
        self.assertEqual(self.now("recorded_state"), {0: "issued", at: "issued"})
        self.update()
        self.assertAsFromZero()
        self.assertEqual(self.all(before), good)
        self.assertEqual(seen(), ("issued", "issued", ("bullish signal", "bullish", "rising", 0)))
        self.sql("UPDATE market.calculations SET formulas = 99 WHERE result = 'structure' AND timeframe = '4h'")
        self.assertEqual(seen(), ("not verified now", "not verified now", ("no definitive reading", None, None, 2)))

    def test_work_of_each_run(self):
        self.data(reaction(0))
        self.update()
        work = "SELECT timeframe, read, after_open IS NULL, candles FROM market.signal_work WHERE run_id = %s ORDER BY 1"
        self.assertEqual(self.sql(work, self.run_id), [("1d", True, True, 25), ("4h", True, True, 100)])
        self.update()
        self.assertEqual(self.sql(work, self.run_id), [("1d", True, False, 0), ("4h", True, False, 0)])
        self.sql("UPDATE market.candles SET confirmed_at = NULL WHERE timeframe = '4h' AND open_time = %s", MONDAY)
        self.update()
        self.assertEqual(self.sql(work, self.run_id), [("1d", True, False, 0), ("4h", False, True, 0)])

    def test_a_daily_correction_revises_the_label(self):
        day = dict(reaction(0, "bearish"), open_time=MONDAY - 24 * H)
        self.data(day, tf="1d")
        self.data(reaction(8))
        self.update()
        self.assertEqual((self.now("daily_context"), self.now("daily_reason")), ({8: "disagree"}, {8: "bearish signal"}))
        before, good = self.moment(), self.all()
        self.data(tf="1d")
        self.assertEqual(self.update()[0], {"historical revised": 1, "historical withdrawn": 1})
        self.assertEqual((self.now("daily_context"), self.now("daily_reason")), ({8: "agree"}, {8: "rising, no new signal"}))
        self.assertAsFromZero()
        self.assertEqual(self.all(before), good)

    def test_a_silenced_daily_reaction_is_not_the_signal_of_the_day(self):
        """Its side is against the condition of the day: the context has to be the one of the condition. The day before the silence, the one of the signal."""
        days = [dict(reaction(0, "bearish"), open_time=MONDAY - n * 24 * H) for n in (3, 1)]
        self.data(*days, tf="1d")
        self.data(reaction(-36, "bearish"), reaction(8))                     # published on Saturday, with Friday; and on Monday, with Sunday
        self.update()
        self.assertEqual(self.sql("SELECT state FROM market.signals WHERE timeframe = '1d' ORDER BY open_time"), [("issued",), ("silenced",)])
        self.assertEqual((self.now("daily_context"), self.now("daily_reason")), ({-36: "agree", 8: "agree"}, {-36: "bearish signal", 8: "rising, no new signal"}))
        self.assertAsFromZero()

    def test_the_record_only_grows(self):
        self.data(reaction(0))
        self.update()
        self.data()
        self.update()
        for table, column in (("signals", "decided_at"), ("signal_events", "decided_at"), ("signal_start", "at"), ("signal_versions", "at"), ("signal_work", "through")):
            for text in (f"DELETE FROM market.{table}", f"TRUNCATE market.{table} CASCADE", f"UPDATE market.{table} SET {column} = now()"):
                with self.assertRaisesRegex(psycopg2.errors.RaiseException, "only grows"):
                    self.sql(text)
        self.assertEqual(self.counts(), (1, 1))

    def test_views_are_replaced_and_the_record_stays(self):
        self.data(reaction(0))
        self.update()
        before = self.sql("SELECT * FROM market.signals")
        self.sql("COMMENT ON VIEW market.signals_now IS 'another version'")
        G.create(self.db)                                                   # from this version to a new one
        self.sql("""DROP VIEW market.signals_now; DROP FUNCTION market.signals_at(timestamptz); DROP VIEW market.signals_today;
                    CREATE FUNCTION market.signals_at(moment timestamptz) RETURNS TABLE (n bigint) LANGUAGE sql STABLE AS 'SELECT signal_id FROM market.signals';
                    CREATE VIEW market.signals_today AS SELECT * FROM market.signals_at('infinity')""")
        G.create(self.db)                                                   # from the first version
        self.assertEqual((self.sql("SELECT * FROM market.signals"), self.now()), (before, {0: "issued"}))

    def test_two_at_once(self):
        self.data(reaction(0), reaction(60))
        out = []

        def work():
            db = psycopg2.connect(DSN)
            out.append(G.run(db)[0])
            db.close()
        both = [threading.Thread(target=work) for _ in range(2)]
        [x.start() for x in both], [x.join() for x in both]
        self.assertEqual(sorted(out), ["1 historical issued, 1 historical silenced", "nothing new"])
        self.assertEqual(self.counts(), (2, 0))

    def test_every_state(self):
        last = self.sql("SELECT max(open_time) FROM market.structure WHERE timeframe = '4h'")[0][0].astimezone(timezone.utc)
        at = int((last + 4 * H - MONDAY) / H)

        def state(*found, more=None):
            self.data(*found)
            if more:
                self.sql(f"UPDATE market.structure SET {more} WHERE timeframe = '4h' AND open_time = %s", last)
            self.update()
            return self.sql("SELECT state, reason FROM market.signals_now WHERE timeframe = '4h'")[0]
        self.assertEqual(self.sql("SELECT state FROM market.signals_now"), [("no definitive reading",)] * 2)
        self.assertEqual(state(), ("no confirmed signal", "no reaction at a zone"))
        self.assertIn("ordinary volume, 1.10", state(reaction(at, volume="ordinary volume", ratio=1.1))[1])
        self.assertEqual(state(reaction(at))[0], "bullish signal")
        self.assertEqual(state(reaction(at, "bearish"))[0], "bearish signal")
        self.assertEqual(state(reaction(at, "both"))[0], "bullish and bearish signals")
        self.assertEqual(state(reaction(at - 60), reaction(at)), ("no confirmed signal", "silenced: a signal of the same side was issued less than 120 hours before"))
        self.assertIn("150", state(more="enough_history = FALSE")[1])
        self.sql("UPDATE market.candles SET close = 103 WHERE timeframe = '4h' AND open_time = %s", last)
        self.assertEqual(state(more="enough_history = TRUE, condition = 'falling', support_low = 95, support_high = 100")[1], "a price reaction that the condition does not allow")

    def test_the_words_say_what_the_fields_say(self):
        self.data(reaction(0), reaction(60), reaction(64, "bearish"))
        self.update()
        self.assertEqual(self.sql("SELECT count(*) FROM market.signals_today WHERE verification = 'verified' AND warnings = recorded_warnings AND explanation NOT LIKE 'NOT%%'"), [(3,)])
        for r in G.rows(self.db.cursor(), "SELECT * FROM market.signals"):
            for value in (r["zone_low"], r["zone_high"], r["close"], r["invalidation"], r["target"]):
                self.assertIn(G.number(value), r["explanation"])
            for word in (r["side"], r["pair"], r["condition"], f"{r['volume_ratio']:.2f}", f"{r['distance']:.2f} ATR", r["daily_reason"], r["warnings"], "not yet estimated"):
                self.assertIn(word.lower(), r["explanation"].lower())
            self.assertEqual(r["explanation"].count("not issued"), int(r["state"] == "silenced"))


@unittest.skipUnless(DSN, "SULTAN_TEST_DSN is not set")
class FromCandles(test_indicators.Stored):
    """The whole way: candles, second read, structure and signals, with a correction."""
    def valid(self):
        out = {}
        for tf in ("1d", "4h"):
            d = dated(self.d["AAAUSDT", tf])
            d["t"] = pd.date_range("2024-01-01", periods=len(d), freq="4h" if tf == "4h" else "D", tz="UTC")
            for e in R.screen_alerts(R.reactions(R.Series(d.assign(timestamp=d.t)), R.CORRECTED)):
                out[tf, {"alcista": "bullish", "bajista": "bearish"}[e["side"]], e["time"].to_pydatetime()] = e["distance"]
        return out

    def shown(self):
        return {(tf, side, t.astimezone(timezone.utc)): d for tf, side, t, d in self.sql("SELECT timeframe, side, open_time, distance FROM market.signals_today WHERE pair = 'AAAUSDT' AND state = 'issued'")}

    def assertAsFromZero(self):
        """The record, in all the fields of its decisions, against a calculation from the files: structure and signals, without the database."""
        four, one = (dated(self.d["AAAUSDT", tf]).assign(t=pd.date_range("2024-01-01", periods=len(self.d["AAAUSDT", tf]), freq=f, tz="UTC")) for tf, f in (("4h", "4h"), ("1d", "D")))
        with mock.patch.object(check_signals, "SPOT", dict([SPOT])):
            daily, fast = check_signals.signals_of("AAAUSDT", four, one, {t.to_pydatetime(): 1.0 for t in one.t})
        found = {(tf, *k): (state, tuple(v[x] for x in G.VALUES)) for tf, out in (("1d", daily), ("4h", fast)) for k, (state, v) in out.items()}
        self.assertEqual(Record.kept(self), found)

    def calculate(self):
        S.indicators.update(self.db), S.update(self.db)
        return G.run(self.db)

    def test_correction_in_the_past(self):
        self.put("AAAUSDT", "1d", walk(300, seed=9))
        self.put("AAAUSDT", "4h", walk(1500, seed=1))
        self.load()
        self.calculate()
        first = self.shown()
        self.assertEqual(first, self.valid())
        self.assertGreater(len(first), 5)
        self.assertAsFromZero()
        before, good = Record.moment(self), Record.all(self)
        for at in range(400, 1400, 7):                                       # a correction that matters: other pivots, other trend
            d = walk(1500, seed=1)
            d.loc[at, ["low", "high"]] = d.low[at] * 0.9, d.high[at] * 1.1
            self.put("AAAUSDT", "4h", d)
            if len(set(first) - set(self.valid())) > 1:
                break
        self.load(confirm=False)
        self.calculate()
        recorded = self.sql("SELECT count(*) FROM market.signals_recorded('infinity') WHERE pair = 'AAAUSDT' AND state = 'issued'")
        self.assertEqual((recorded, self.sql("SELECT count(*) FROM market.signal_events")), ([(len(first),)], [(0,)]))
        corrected = min(self.sql("SELECT open_time FROM market.candles WHERE confirmed_at IS NULL"))[0].astimezone(timezone.utc)
        self.assertEqual(set(self.shown()), {k for k in first if k[0] == "1d" or k[2] < corrected})
        during, hidden = Record.moment(self), Record.all(self)
        self.load()
        self.calculate()
        self.assertNotEqual(self.shown(), first)
        self.assertEqual(self.shown(), self.valid())
        self.assertAsFromZero()
        self.assertEqual(self.calculate()[0], "nothing new")
        self.assertEqual((Record.all(self, before), Record.all(self, during)), (good, hidden))
        kinds = dict(self.sql("SELECT kind, count(*) FROM market.signal_events GROUP BY 1"))
        self.assertGreater(kinds.get("withdrawn", 0), 0)


if __name__ == "__main__":
    unittest.main()
