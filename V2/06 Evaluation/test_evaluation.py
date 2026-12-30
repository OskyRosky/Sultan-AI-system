"""python -m unittest test_evaluation        in this folder. Invented prices only: it reads no real candle.

Those that need the frozen reference and the 30 examples read them from V2/99 History.
"""
import ast
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest import mock

import numpy as np

import gate                                                            # the first one: it loads the others

import analysis
import cases
import evaluate
import report
import second
import snapshot
import synthetic
import volume as V
from outcomes import LENGTH, WINDOW, Candle, expected, issuance, outcome

UTC, DOCS = timezone.utc, gate.ROOT / gate.DOCS
REAL_SERIES, gate.SERIES = gate.SERIES, frozenset({"AAAUSDT_4h", "AAAUSDT_1d", "BBBUSDT_4h", "BBBUSDT_1d"})      # those of the invented repository
T = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC)  # noqa: E731
LATE = T("2030-01-01")
REAL_MARKET = snapshot.market                                        # each test of the lock puts another one in its place


def both(tf, side, P, close, inv, target, candles, now):
    """The outcome by the two ways, that have to agree."""
    a = outcome(tf, side, P, close, inv, target, candles, now)
    h = lambda t: (t - T("2017-01-01")).total_seconds() / 3600  # noqa: E731
    b = second.judge(tf, side, int(h(P)), inv, target, [int(h(c.opens)) for c in candles], [c.close for c in candles], [c.final for c in candles], h(now))
    if (a.state, a.result, a.decided and h(a.decided)) != b:
        raise AssertionError((a, b))
    return a


def invented(folder, waiting=()):
    """In the place of snapshot.market: the candles of a folder, instead of the owner's database. waiting: openings without their second read."""
    @contextmanager
    def market():
        def read(pair, tf, last):
            with open(Path(folder) / f"{pair}_{tf}.csv", encoding="utf-8", newline="") as f:
                rows = {snapshot.when(r["open_time_utc"]): (tuple(Decimal(r[c]) for c in snapshot.VALUES), snapshot.when(r["open_time_utc"]) not in waiting) for r in csv.DictReader(f)}
            return {t: v for t, v in rows.items() if t <= last}
        yield read
    return market


class Outcomes(unittest.TestCase):
    def test_the_30_examples_written_before(self):
        rows = list(csv.DictReader(StringIO((DOCS / "V2_4_EXAMPLES.csv").read_text())))
        self.assertEqual(len(rows), 30)
        for r in rows:
            with self.subTest(r["id"]):
                P, change = T(r["published_utc"]), {int(a): float(b) for a, b in (x.split("=") for x in r["closes"].split(";"))}
                gone, waiting = ({int(x) for x in r[c].split(";") if x} for c in ("missing", "unconfirmed"))
                now = T(r["now_utc"])
                window = [Candle(t, change.get(k, float(r["close"])), k not in waiting) for k, t in enumerate(expected(r["timeframe"], P), 1) if k not in gone and t + LENGTH[r["timeframe"]] <= now]
                got = both(r["timeframe"], r["side"], P, float(r["close"]), float(r["invalidation"]), float(r["target"]), window, now)
                self.assertEqual((got.state, got.result or "", f"{got.decided:%Y-%m-%d %H:%M}" if got.decided else ""), (r["state"], r["outcome"], r["decided_utc"]))

    def walk(self, rng, tf, scale=1.0, tick=0.25):
        P, x, out = T("2024-03-04 12:00") if tf == "4h" else T("2024-03-05"), 100.0, []
        for t in expected(tf, P):
            x += rng.choice((-1, 0, 1)) * tick * rng.randint(0, 4)
            out.append(Candle(t, x * scale, rng.random() > 0.002))
        return P, [c for c in out if rng.random() > 0.002]

    def test_two_calculations_mirror_and_scale_on_100000_windows(self):
        rng, seen = random.Random(1), {}
        for i in range(50_000):
            tf, scale = ("4h", "1d")[i % 2], (1.0, 2.0 ** -23, 1024.0)[i % 3]          # powers of two: the scale adds no rounding
            P, window = self.walk(rng, tf, scale)
            far = rng.randint(1, 12) * 0.25
            up = both(tf, "bullish", P, 100 * scale, (100 - far) * scale, (100 + far) * scale, window, LATE)
            down = both(tf, "bearish", P, 100 * scale, (100 + far) * scale, (100 - far) * scale, [Candle(c.opens, 200 * scale - c.close, c.final) for c in window], LATE)
            self.assertEqual(up, down)
            seen[up.state, up.result] = seen.get((up.state, up.result), 0) + 1
        self.assertEqual(len(seen), 5)
        self.assertTrue(all(n > 100 for n in seen.values()), seen)

    def test_nothing_outside_the_window_is_accepted(self):
        P = T("2024-03-04 12:00")
        window = [Candle(t, 100.0) for t in expected("4h", P)]
        self.assertEqual(len(window), 30)
        go = lambda w: outcome("4h", "bullish", P, 100, 98, 102, w, LATE)  # noqa: E731
        for wrong in (window + [Candle(P + timedelta(hours=120), 103.0)], [Candle(P - timedelta(hours=4), 103.0)] + window, window[:3] + window[2:], window[::-1], [Candle(P + timedelta(minutes=1), 100.0)]):
            with self.assertRaises(ValueError):
                go(wrong)
            with self.assertRaises(ValueError):                         # the second calculation looks at it by itself
                self.judged(P, wrong)
        for x in (0, -1, float("nan"), float("inf"), "100", None):
            with self.assertRaises(ValueError):
                go([Candle(P, x)] + window[1:])
        for x in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.judged(P, [Candle(P, x)] + window[1:])
        moved = [Candle(window[0].opens + timedelta(hours=1), 100.0)] + window[1:]                      # Codex's: the first one, an hour later
        for wrong in (moved, [window[0], window[0]] + window[2:], window + [Candle(window[-1].opens + timedelta(hours=4), 100.0)]):
            for do in (go, lambda w: self.judged(P, w)):
                with self.assertRaises(ValueError):
                    do(wrong)
        for bad in (("4h", "up", 98, 102), ("1h", "bullish", 98, 102), ("4h", "bullish", 102, 98), ("4h", "bearish", 98, 102), ("4h", "bullish", 98, float("nan"))):
            with self.assertRaises(ValueError):
                self.judged(P, window, *bad)

    def judged(self, P, window, tf="4h", side="bullish", inv=98, target=102):
        h = lambda t: (t - T("2020-01-01")).total_seconds() / 3600  # noqa: E731
        return second.judge(tf, side, h(P), inv, target, [h(c.opens) for c in window], [c.close for c in window], [c.final for c in window], h(LATE))

    def test_invalid_data_is_an_error_and_never_an_outcome(self):
        P, w = T("2024-03-04 12:00"), []
        for args in (("4h", "up", P, 100, 98, 102), ("1h", "bullish", P, 100, 98, 102), ("4h", "bullish", P, 100, 102, 98), ("4h", "bearish", P, 100, 98, 102), ("4h", "bullish", P, 100, 100, 102), ("4h", "bullish", P, float("nan"), 98, 102),
                     ("4h", "bullish", P.replace(tzinfo=None), 100, 98, 102), ("4h", "bullish", P, 0, -1, 1), ("4h", "bullish", P.astimezone(timezone(timedelta(hours=-6))), 100, 98, 102)):
            with self.subTest(args), self.assertRaises(ValueError):
                outcome(*args, w, LATE)

    def test_without_a_moment_nothing_is_classified(self):
        """Codex's: the 30 closes of a window, all right, and an hour that is not a number."""
        whole = lambda P, now: second.judge("4h", "bullish", P, 98, 102, [4 * k for k in range(30)], [100] * 30, [True] * 30, now)  # noqa: E731
        self.assertEqual(whole(0, 120)[:2], ("complete", "unresolved"))
        for P, now in ((0, float("nan")), (0, float("inf")), (float("nan"), 120)):
            with self.assertRaises(ValueError):
                whole(P, now)

    def test_the_classes_of_issuance(self):
        P, D = T("2027-01-04 12:00"), T("2027-01-06 08:00")
        for issued, wanted in (("2027-01-04 12:30:00", "on time"), ("2027-01-04 12:30:01", "delayed"), ("2027-01-06 07:59:59", "delayed"), ("2027-01-06 08:00:00", "decided before it was issued"), ("2027-01-10 15:00", "decided before it was issued")):
            self.assertEqual(issuance(P, T(issued), D), wanted)
        for bad in ((P, P - timedelta(seconds=1), D), (P, P, P), (P, P, P + timedelta(hours=121))):
            with self.assertRaises(ValueError):
                issuance(*bad)


class Statistics(unittest.TestCase):
    def test_bands_and_merging_of_the_examples(self):
        self.assertEqual(V.band([0.6999, 0.70, 0.9999, 1.0, 5]).tolist(), [0, 1, 1, 2, 2])
        for cells, wanted in (([[10, 10]] * 3, [[0], [1], [2]]), ([[6, 97], [16, 85], [32, 33]], [[0, 1], [2]]), ([[20, 30], [5, 40], [12, 25]], [[0], [1, 2]]), ([[20, 30], [5, 40], [25, 25]], [[0, 1], [2]]), ([[8, 40], [9, 30], [9, 12]], None)):
            self.assertEqual(V.merge(cells), wanted)

    def cases(self, cells, months=40):
        """cells: ((distance, high cases, hits, ordinary cases, hits), ...)"""
        rows = [(high, d, i < hits) for d, *n in cells for high, total, hits in ((True, *n[:2]), (False, *n[2:])) for i in range(total)]
        return [i % months for i in range(len(rows))], *map(list, zip(*rows))

    def test_the_estimates_worked_by_hand(self):
        r = V.compare(*self.cases(((0.5, 20, 10, 100, 40), (0.8, 30, 18, 80, 36), (1.2, 50, 25, 60, 24))))
        self.assertAlmostEqual(r["estimate"], 11.5, 9)
        self.assertEqual((r["weights"], r["distance_left"]), ([0.2, 0.3, 0.5], 0.0))
        r = V.compare(*self.cases(((0.5, 6, 3, 97, 40), (0.8, 16, 8, 85, 33), (1.2, 32, 16, 33, 11))))
        self.assertAlmostEqual(r["estimate"], 13.905847239180572, 9)
        self.assertEqual(r["bands"], [["near", "middle"], ["far"]])
        w = 22 / 54
        self.assertAlmostEqual(r["distance_left"], 100 * w * ((6 / 22 - 97 / 182) * 40 / 97 + (16 / 22 - 85 / 182) * 33 / 85), 9)

    def test_the_verdicts_worked_by_hand(self):
        for x, wanted in (((10, 0.01, 20), "favorable"), ((10, 0, 20), "inconclusive"), ((9.99, 1, 20), "inconclusive"), ((5, -3, 9.99), "unfavorable"), ((5, -3, 10), "inconclusive"), ((4, 1, 9), "unfavorable")):
            self.assertEqual(V.verdict(*x), wanted)

    def test_lost_draws_at_the_limit(self):
        for lost, wanted in ((500, False), (501, True)):
            d = V.Design(*self.cases(((0.5, 20, 0, 20, 0), (1.2, 20, 0, 20, 0)))[:3])
            times = np.ones((V.DRAWS, d.months))
            times[:lost] = 0
            d.draws = lambda t=times: t
            self.assertEqual(d.interval(np.zeros(80))[0] is None, wanted)

    def test_too_few_cases_say_so(self):
        r = V.compare(*self.cases(((0.5, 5, 5, 5, 0), (1.2, 5, 5, 5, 0))))
        self.assertEqual((r["verdict"], r["estimate"]), ("inconclusive", None))

    def test_the_readings_of_2026(self):
        for args, wanted in ((("favorable", 0.1), "same direction"), (("favorable", 0), "not consistent"), (("favorable", -1), "not consistent"), (("favorable", None), "not assessable"), (("unfavorable", 50), "described"), (("inconclusive", 50), "described")):
            self.assertEqual(V.reading(*args), wanted)

    def test_similar_signals_need_30_in_12_months(self):
        for n, months, wanted in ((30, 12, True), (29, 12, False), (30, 11, False)):
            r = V.shares([i % months for i in range(n)], ["hit"] * n)
            self.assertEqual((r["enough"], r["hit"] is not None), (wanted, True))
        r = V.shares([i % 20 for i in range(60)], ["hit"] * 60)
        self.assertEqual(r["hit"]["high"], 1.0)
        self.assertLess(r["hit"]["low"], 0.95)                         # the months alone would say 100% to 100%
        self.assertAlmostEqual(sum(r[k]["share"] for k in ("hit", "miss", "unresolved")), 1)
        with self.assertRaises(ValueError):
            V.shares([1], ["open"])

    def test_the_same_as_the_reference(self):
        rng, rows = np.random.default_rng(3), []
        for i in range(500):
            t = T("2020-01-01") + timedelta(hours=4 * int(rng.integers(0, 8000)))
            rows.append(dict(timeframe="4h", side="bullish", opens=t, volume="high" if rng.random() < 0.3 else "ordinary", distance=float(rng.uniform(0.3, 2))))
        different, done = synthetic.same_as(cases.reference(gate.ROOT), rows, 0, range(24))
        self.assertEqual(different, [])
        self.assertGreater(done, 20)

    def test_the_draws_that_are_lost_have_their_bands_and_weights_checked(self):
        ref = cases.reference(gate.ROOT)
        seen, different = synthetic.lost_draws(ref, range(60))
        self.assertEqual((seen > 20, different), (True, []))
        real = V.compare
        for wrong in (lambda r: r | dict(weights=r["weights"] and r["weights"][::-1]), lambda r: r | dict(bands=r["bands"] and r["bands"][::-1]), lambda r: r | dict(low=1.0, high=2.0, verdict="favorable")):      # the last: an interval where the reference gives none
            with mock.patch.object(V, "compare", lambda *a, w=wrong: w(real(*a))):
                self.assertTrue(synthetic.lost_draws(ref, range(60))[1])

    def test_the_second_calculation_notices_another_figure(self):
        ref, rng = cases.reference(gate.ROOT), np.random.default_rng(4)
        rows = [dict(case=True, issued=False, state="complete", group="primary", timeframe="4h", side="bullish", asset="AAAUSDT", week_usdt=1.0, period="development", opens=T("2022-01-01") + timedelta(days=2 * i), volume="high" if rng.random() < 0.4 else "ordinary",
                     distance=float(rng.uniform(0.3, 2)), result="hit" if rng.random() < 0.5 else "miss") for i in range(300)]
        value = analysis.evaluate(rows, "development")["comparisons"]
        self.assertEqual(analysis.same_as_reference(ref, rows, value), [])
        for k, v in dict(estimate=value["4h bullish"]["estimate"] + 1e-6, weights=[1.0, 0, 0], low=0.0, verdict="favorable").items():
            self.assertEqual(analysis.same_as_reference(ref, rows, value | {"4h bullish": value["4h bullish"] | {k: v}}), ["4h bullish"], k)

    def test_the_estimand_is_not_the_effect_when_bands_are_joined(self):
        d = V.Design(*self.cases(((0.5, 6, 0, 97, 0), (0.8, 16, 0, 85, 0), (1.2, 32, 0, 33, 0)))[:3])
        self.assertAlmostEqual(synthetic.mixing(d), -0.530118, 6)
        d.candle = np.arange(len(d.high))
        hits = synthetic.invent(d, 0, "linked", np.random.default_rng(1), 4000)
        self.assertAlmostEqual(float(d.gap(hits).mean()), 0, 0)

    def test_a_rate_out_of_its_limit_gives_a_label_and_a_different_calculation_rejects(self):
        cells = [dict(comparison=analysis.name(*k), aim=a, luck=x, contains=9900, favorable=9000 if a == 15 else 0, unfavorable=0, histories=synthetic.HISTORIES) for k in analysis.KINDS for a in synthetic.AIMS for x in synthetic.LUCK]
        right = {k: dict(by_formula=7 + v, case_by_case=7 + v, mixing=v) for k, v in synthetic.MIXED.items()}
        self.assertEqual(synthetic.judge(cells, right, [], 1000)[:2], (True, {}))
        for change, word in ((dict(contains=9749), "coverage"), (dict(favorable=126), "false favorable")):
            ok, labels, _ = synthetic.judge([cells[0] | change, *cells[1:]], right, [], 1000)
            self.assertTrue(ok)
            self.assertIn(word, labels["4h bullish"])
        for bad in ((cells, right, [3], 1000), (cells, right, [], 999), (cells[1:], right, [], 1000), (cells, right | {"1d bullish": dict(by_formula=7, case_by_case=7, mixing=0)}, [], 1000)):
            self.assertFalse(synthetic.judge(*bad)[0])


class Groups(unittest.TestCase):
    opens, P = T("2024-03-04 08:00"), T("2024-03-04 12:00")

    def amounts(self, value, without=None):
        return {T("2024-03-04") - n * cases.DAY: value for n in range(1, 8) if n != without}

    def test_the_limits_of_the_examples(self):
        for args, wanted in ((("spot", 5e7, None, "2020-01-01"), "primary"), (("spot", 49_999_999.99, None, "2020-01-01"), "little volume"), (("spot", 5e7, 3, "2020-01-01"), "volume unverified"), (("spot", 5e7, None, "2023-03-05"), "less than 12 months"),
                             (("spot", 1e7, None, "2023-06-05"), "little volume"), (("perpetual", 1e9, None, "2020-01-01"), "perpetual contract")):
            market, value, without, first = args
            self.assertEqual(cases.group(market, self.opens, self.P, T(first), self.amounts(value, without)), wanted)
        self.assertEqual(cases.group("spot", T("2024-03-03 20:00"), T("2024-03-04"), T("2023-03-04"), {T("2024-03-03") - n * cases.DAY: 5e7 for n in range(1, 8)}), "primary")
        self.assertEqual(cases.twelve_months_after(T("2024-02-29")), T("2025-02-28"))

    def test_nothing_from_its_day_on_is_used(self):
        later = {T("2024-03-04") + n * cases.DAY: 1e12 for n in range(400)}
        self.assertEqual(cases.group("spot", self.opens, self.P, T("2020-01-01"), self.amounts(1e7) | later), "little volume")

    def test_the_periods_of_the_examples(self):
        for P, wanted in (("2025-12-27 00:00", "development"), ("2025-12-27 04:00", "between periods"), ("2025-12-31 20:00", "between periods"), ("2026-01-01 00:00", "2026"), ("2026-12-27 00:00", "2026"), ("2026-12-27 04:00", "between periods")):
            self.assertEqual(cases.period(T(P)), wanted)


class World(unittest.TestCase):
    """An invented repository, with its registration, audit and authorization, to try the lock."""

    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp())
        root = cls.base / "good"
        (root / gate.CODE).mkdir(parents=True)
        (root / gate.DOCS).mkdir()
        for n in gate.PRODUCT:
            shutil.copy(Path(__file__).parent / n, root / gate.CODE)
        rng, rows, folder = random.Random(5), [], root / snapshot.FOLDER["development"]
        folder.mkdir(parents=True)
        for a in ("AAAUSDT", "BBBUSDT"):
            for tf, step in LENGTH.items():
                t, x, lines = T("2023-01-01"), 100.0, ["open_time_utc,open,high,low,close,volume_base,volume_usdt,trades"]
                while t < T("2026-03-01"):
                    x = max(20.0, x + rng.choice((-1, 0, 1)) * 0.5)
                    lines.append(f"{t:%Y-%m-%d %H:%M},{x},{x},{x},{x},1,60000000,1")
                    if rng.random() < 0.02:
                        P = t + step
                        side, far = rng.choice(("bullish", "bearish")), rng.randint(1, 6) * 0.5
                        s = 1 if side == "bullish" else -1
                        high = rng.random() < 0.4
                        rows.append(dict(asset=a, market="spot", timeframe=tf, side=side, opens=t, published=P, case=True, issued=high, volume="high" if high else "ordinary", distance=rng.uniform(0.4, 2.2), close=x, invalidation=x - s * far, target=x + s * far,
                                         week_usdt=6e7, group="primary", period=cases.period(P)))
                    t += step
                (folder / f"{a}_{tf}.csv").write_text("\n".join(lines) + "\n")
        rows.sort(key=lambda c: (c["asset"], c["timeframe"], c["side"], c["opens"]))
        text = cases.write(rows)
        (root / evaluate.LEVELS).write_text(text)
        reg = dict(code=gate.code(root), versions=gate.versions(), periods={k: [t.isoformat() for t in v] for k, v in gate.PERIODS.items()}, snapshot=snapshot.prints(folder), levels_sha=gate.sha(text), labels={})
        (root / gate.REGISTRATION).write_text(gate.dump(reg))
        mark = gate.sha((root / gate.REGISTRATION).read_bytes())
        shutil.copy(gate.ROOT / cases.REFERENCE, root / cases.REFERENCE)
        cls.git(root, "init", "-q", "-b", "main")
        commit = cls.commit(root)
        (root / gate.AUDIT).write_text(gate.dump(dict(auditor="ChatGPT", verdict="Verified", date="2026-12-20", commit=commit, registration_sha=mark)))
        (root / gate.AUTHORIZATION).write_text(gate.dump(dict(contract=gate.CONTRACT, authorizations=[dict(period="development", owner=gate.OWNER, date="2026-12-20", words="I authorize the development run, once.", status="authorized", registration_sha=mark, audited_commit=commit, snapshot_sha=snapshot.fingerprint(reg["snapshot"]), cases_sha=reg["levels_sha"])])))
        cls.commit(root)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base)

    @staticmethod
    def git(root, *args):
        return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True, text=True).stdout.strip()

    @classmethod
    def commit(cls, root):
        cls.git(root, "add", "V2")
        cls.git(root, "commit", "-q", "-m", "x", "--allow-empty")
        return cls.git(root, "rev-parse", "HEAD")

    def setUp(self):
        self.t = Path(tempfile.mkdtemp(dir=self.base))
        self.root = self.t / "r"
        shutil.copytree(self.base / "good", self.root)
        self.source = self.base / "good" / snapshot.FOLDER["development"]
        self.market(self.source)

    def market(self, folder, waiting=()):
        p = mock.patch.object(snapshot, "market", invented(folder, waiting))
        p.start()
        self.addCleanup(p.stop)
        self.source = folder

    def process(self, code):
        """The same, in another process, with the same invented database."""
        code = f"import os, sys, gate, evaluate, snapshot, test_evaluation as t; snapshot.market = t.invented({str(self.source)!r}); root = {str(self.root)!r}\n{code}"
        return subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parent, capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": "7"})

    def again(self, **changes):
        """Another registration, with its audit and its authorization, as after finding an error."""
        f = self.root / gate.REGISTRATION
        f.write_text(gate.dump(json.loads(f.read_text()) | changes))
        mark = gate.sha(f.read_bytes())
        commit = self.commit(self.root)
        self.edit(gate.AUDIT, commit=commit, registration_sha=mark)
        given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"][0]
        self.edit(gate.AUTHORIZATION, authorizations=[given | dict(registration_sha=mark, audited_commit=commit)])

    def edit(self, name, save=True, **changes):
        f = self.root / name
        f.write_text(gate.dump(json.loads(f.read_text()) | changes))
        if save:
            self.commit(self.root)

    def running(self, permit):
        """As if its run were in progress: a permit asked for by itself opens no window."""
        gate.RUNNING[:] = [permit]
        self.addCleanup(gate.RUNNING.clear)
        return permit

    def closed(self, text="", what=lambda s: gate.permit(s.root, "development")):
        with self.assertRaises(gate.Closed) as e:
            what(self)
        self.assertIn(text, str(e.exception))

    def file(self, period="development"):
        return gate.result_file(self.root, period, gate.results(gate.register(self.root), period)[-1]["result_sha"])

    def result(self, period="development"):
        return json.loads(self.file(period).read_text())

    def go(self, **k):
        return evaluate.evaluate(self.root, "development", **k)


class Lock(World):
    def test_with_everything_it_runs_once_and_is_reproduced_with_the_same_bytes(self):
        first = self.go()
        self.closed("already made", lambda s: s.go())
        self.assertEqual(self.go(reproduce=True), first)
        rows = gate.register(self.root)
        self.assertEqual([(r["event"], r["purpose"]) for r in rows], [("started", "development"), ("ended", "development"), ("started", "reproduction"), ("ended", "reproduction")])
        r = self.result()
        for s in r["states"].values():
            self.assertEqual(s["total"], s["open"] + s["excluded"] + s["complete"])
        self.assertEqual({k for k, v in r["comparisons"].items() if v["verdict"]}, set(report.KINDS))
        between = [c for c in cases.read((self.root / evaluate.LEVELS).read_text(), gate.sha((self.root / evaluate.LEVELS).read_text())) if c["period"] == "between periods"]
        left = dict(cases=len(between), issued=sum(c["volume"] == "high" for c in between))       # in the fixture, every high one was issued
        self.assertEqual(r["left_out_between_periods"], left)
        self.assertTrue(0 < left["issued"] < left["cases"])
        self.assertNotIn('"verdict"', json.dumps([r["sensitivity"], r["cases"], r["similar"]]))
        self.assertEqual(set(r["sensitivity"]), {"without BTC and ETH", "one case for each candle and side", "below 1.50 ATR", "without AAAUSDT", "without BBBUSDT"})
        with redirect_stdout(StringIO()):
            report.main(self.root)
        text = (self.root / gate.DOCS / "V2_4_REPORT.md").read_text()
        self.assertNotIn("confirmed", text)
        for limit in report.LIMITS:
            self.assertIn(limit, text)
        for n, k in (("cases", "cases"), ("issued", "issued")):
            self.assertRegex(text, rf"\| {n} \| \d+ \| \d+ \| \d+ \| \d+ \| {left[k]} \|")

    def test_each_condition_missing_alone_closes(self):
        other = "0" * 64
        auth = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"][0]
        for name, do in {
            "no registration": lambda: ((self.root / gate.REGISTRATION).unlink(), self.commit(self.root)), "no audit": lambda: ((self.root / gate.AUDIT).unlink(), self.commit(self.root)), "no authorization": lambda: ((self.root / gate.AUTHORIZATION).unlink(), self.commit(self.root)),
            "registration not committed": lambda: self.edit(gate.REGISTRATION, False, note="x"), "another registration": lambda: self.edit(gate.REGISTRATION, note="x"), "audit not committed": lambda: self.edit(gate.AUDIT, False, note="x"),
            "rejected": lambda: self.edit(gate.AUDIT, verdict="Rejected"), "not verified": lambda: self.edit(gate.AUDIT, verdict="Not verified"), "audited by Claude": lambda: self.edit(gate.AUDIT, auditor="Claude"), "audit of another": lambda: self.edit(gate.AUDIT, registration_sha=other),
            "audit without commit": lambda: self.edit(gate.AUDIT, commit=""), "audit of an unknown commit": lambda: self.edit(gate.AUDIT, commit="1234567"), "audit without date": lambda: self.edit(gate.AUDIT, date=""), "audit with a date that is not one": lambda: self.edit(gate.AUDIT, date="pending"), "audit of a day that does not exist": lambda: self.edit(gate.AUDIT, date="2026-02-30"),
            "audit of a day to come": lambda: self.edit(gate.AUDIT, date="2999-01-01"), "audit dated with a truth": lambda: self.edit(gate.AUDIT, date=True),
            "authorized by Claude": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(owner="Claude")]), "of another audited commit": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(audited_commit="0" * 40)]),
            "a date that is not one": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(date="yesterday")]), "authorized without date": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(date="")]), "of a day to come": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(date="2999-01-01")]),
            "no entry": lambda: self.edit(gate.AUTHORIZATION, authorizations=[]), "the authorization is not committed": lambda: self.edit(gate.AUTHORIZATION, False, authorizations=[auth | dict(words="I authorize the development run, twice.")]),
            "empty words": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(words="")]), "authorization of another registration": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(registration_sha=other)]),
            "of another period": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(period="2026")]), "of other candles": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(snapshot_sha=other)]), "of another list": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(cases_sha=other)]), "authorized twice": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth, auth]),
            "code changed": lambda: (self.root / gate.CODE / "volume.py").write_text("x = 1\n"), "code changed and committed": lambda: ((self.root / gate.CODE / "volume.py").write_text("x = 1\n"), self.commit(self.root)),
            "a file less": lambda: (self.root / gate.CODE / "second.py").unlink(), "other versions": lambda: self.edit(gate.REGISTRATION, versions={}), "unreadable": lambda: ((self.root / gate.AUDIT).write_text("{"), self.commit(self.root)),
            "said twice": lambda: ((self.root / gate.AUDIT).write_text((self.root / gate.AUDIT).read_text().replace("{", '{"verdict": "Rejected",', 1)), self.commit(self.root)),
        }.items():
            with self.subTest(name):
                shutil.rmtree(self.root)
                shutil.copytree(self.base / "good", self.root)
                gate.permit(self.root, "development")
                do()
                self.closed()
                self.closed("", lambda s: s.go())
                self.assertFalse((self.root / gate.RESULTS).exists() or (self.root / gate.RUNS).exists())

    def test_each_version_and_each_date_alone(self):
        """Codex's: everything else is right, the audit and the authorization of that registration too."""
        good = gate.versions()
        for k in good:
            self.again(versions=good | {k: "0.0"})
            self.closed("Python, NumPy or pandas are not the registered ones")
        self.again(versions=good, note="right again")
        gate.permit(self.root, "development")
        for date in ("pending", "2026-02-30", "2999-01-01", True, "20261220"):
            self.edit(gate.AUDIT, date=date)
            self.closed("no favorable audit of ChatGPT")

    def test_an_authorization_from_before_the_audit(self):
        self.edit(gate.AUDIT, date="2026-12-21")
        self.closed("from before the audit")

    def entry(self, **changes):
        return json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"][0] | changes

    def test_the_contract_of_the_authorizations_whole_or_nothing(self):
        """Each field taken away, of another kind or with another value; and an entry too many, that is wrong, beside a right one."""
        good, other = self.entry(), self.entry(registration_sha="1" * 64)
        wrong = [{k: v for k, v in good.items() if k != out} for out in good] + [good | {k: x} for k in good for x in (None, True, 1, [], {}, "", " ", "x")]
        wrong += [good | dict(note="one more field"), good | dict(status="AUTHORIZED"), good | dict(status="authorized "), good | dict(status="**authorized**"), good | dict(owner="oscar"), good | dict(period="Development"), good | dict(registration_sha=good["registration_sha"].upper()),
                  good | dict(registration_sha=good["registration_sha"][:16]), good | dict(audited_commit=good["audited_commit"][:12]), good | dict(revoked_date="2026-12-21"), "authorized", None, [good]]
        for w in wrong:
            for listed in ([w], [good, w], [w, good]):
                with self.assertRaises(gate.Closed):
                    gate.authorized(dict(contract=gate.CONTRACT, authorizations=listed), "development", good["registration_sha"], good["audited_commit"])
        ask = lambda **k: gate.authorized(dict(contract=gate.CONTRACT, authorizations=[good]) | k, "development", good["registration_sha"], good["audited_commit"])  # noqa: E731
        self.assertEqual((ask(), ask(authorizations=[other, good])), (good, good))
        for k in (dict(contract="V2.4 authorizations, 2"), dict(contract=None), dict(authorizations=good), dict(authorizations=None), dict(note="x")):
            with self.assertRaises(gate.Closed):
                ask(**k)
        for text in ("", "[]", "null", "{", gate.dump(dict(contract=gate.CONTRACT, authorizations=[good])).replace('"status": "authorized"', '"status": "revoked", "status": "authorized"')):
            (self.root / gate.AUTHORIZATION).write_text(text)
            self.commit(self.root)
            self.closed()

    def test_a_revocation_closes_at_once_and_for_good(self):
        good = self.entry()
        revoked = good | dict(status="revoked", revoked_date="2026-12-21", revoked_words="I revoke the development run.")
        self.edit(gate.AUTHORIZATION, False, authorizations=[revoked])  # saved and not committed yet
        self.closed("is not the committed one")
        self.commit(self.root)
        self.closed("the owner revoked development")
        self.closed("the owner revoked development", lambda s: s.go())
        for listed in ([revoked, good], [good, revoked], [good, good | dict(words="These are other words of the owner")]):       # nothing beside it brings it back
            self.edit(gate.AUTHORIZATION, authorizations=listed)
            self.closed("two authorizations of the same period and registration")
        for bad in (dict(revoked_date="2026-12-19"), dict(revoked_date="soon"), dict(revoked_words=""), dict(revoked_words=None)):
            self.edit(gate.AUTHORIZATION, authorizations=[revoked | bad])
            self.closed("a revocation does not follow its contract")
        self.assertFalse((self.root / gate.RUNS).exists())
        f = self.root / gate.REGISTRATION                                # another registration has its own entry, and the revoked one stays written beside it
        f.write_text(gate.dump(json.loads(f.read_text()) | dict(note="another registration")))
        commit, mark = self.commit(self.root), gate.sha(f.read_bytes())
        self.edit(gate.AUDIT, commit=commit, registration_sha=mark)
        self.edit(gate.AUTHORIZATION, authorizations=[revoked, good | dict(registration_sha=mark, audited_commit=commit)])
        gate.permit(self.root, "development")

    def test_a_committed_revocation_stays_whatever_a_later_commit_says(self):
        """ChatGPT's: authorized, revoked with a commit, and the first entry put back with another. Also with the entry or the file taken away in between, and with the revocation in a branch."""
        good = self.entry()
        revoked = good | dict(status="revoked", revoked_date="2026-12-21", revoked_words="I revoke the development run.")
        for between in (None, "no entry", "no file", "a branch"):
            with self.subTest(between):
                shutil.rmtree(self.root)
                shutil.copytree(self.base / "good", self.root)
                kept = (self.root / gate.AUTHORIZATION).read_text()
                gate.permit(self.root, "development")
                if between == "a branch":
                    self.git(self.root, "checkout", "-q", "-b", "other")
                self.edit(gate.AUTHORIZATION, authorizations=[revoked])
                self.closed("the owner revoked development")
                if between == "no entry":
                    self.edit(gate.AUTHORIZATION, authorizations=[])
                elif between == "no file":
                    (self.root / gate.AUTHORIZATION).unlink()
                    self.commit(self.root)
                elif between == "a branch":
                    self.git(self.root, "checkout", "-q", "main")
                    gate.permit(self.root, "development")               # that commit is not of this history yet
                    self.git(self.root, "merge", "-q", "--no-ff", "-s", "ours", "-m", "x", "other")
                (self.root / gate.AUTHORIZATION).write_text(kept)
                self.commit(self.root)
                self.assertEqual(self.entry(), good)
                self.closed("in a former commit")
                self.closed("in a former commit", lambda s: s.go())
                self.assertFalse((self.root / gate.RUNS).exists())

    def test_a_former_version_that_cannot_be_read(self):
        """It closes the registration that it names, and not another one."""
        kept, mark = (self.root / gate.AUTHORIZATION).read_text(), self.entry()["registration_sha"]
        for text, wanted in (('{"half": ', None), (kept.replace(mark, "1" * 64)[:-9], None), (kept[:-9], "cannot be read")):
            for x in (text, kept):
                (self.root / gate.AUTHORIZATION).write_text(x)
                self.commit(self.root)
            self.closed(wanted) if wanted else gate.permit(self.root, "development")

    def test_what_a_commit_said_does_not_depend_on_today(self):
        """A former entry with a day to come, corrected afterwards, revokes nothing; and a former revocation with one is a revocation."""
        good = self.entry()
        self.edit(gate.AUTHORIZATION, authorizations=[good | dict(date="2999-01-01")])
        self.closed("does not follow its contract")
        self.edit(gate.AUTHORIZATION, authorizations=[good])
        gate.permit(self.root, "development")
        self.edit(gate.AUTHORIZATION, authorizations=[good | dict(status="revoked", revoked_date="2999-01-01", revoked_words="I revoke the development run.")])
        self.edit(gate.AUTHORIZATION, authorizations=[good])
        self.closed("in a former commit")

    def test_a_revoked_run_is_not_reproduced_either(self):
        self.go()
        self.edit(gate.AUTHORIZATION, authorizations=[self.entry(status="revoked", revoked_date="2026-12-21", revoked_words="I revoke the development run.")])
        self.closed("the owner revoked development", lambda s: s.go(reproduce=True))

    def test_no_text_for_people_authorizes_nor_revokes(self):
        """The decision log is history. The lock does not read it, and nothing written there opens or closes."""
        log = self.root / gate.DOCS / "V2_DECISION_LOG.md"
        for text in ("I authorize everything, always.", "V2.4 development: WITHDRAWN"):
            log.write_text(text)
            gate.permit(self.root, "development")
        (self.root / gate.AUTHORIZATION).unlink()
        self.commit(self.root)
        self.closed("is not committed")
        self.assertNotIn("DECISION_LOG", (gate.HERE / "gate.py").read_text())

    def test_the_historical_run_does_not_need_the_follow_up(self):
        """By what each file names and by what is loaded: the later stage is not there, and the run goes from its beginning to its end."""
        later = {n.split(".")[0] for n in gate.LATER}
        for n in gate.PRODUCT:
            tree = ast.parse((gate.HERE / n).read_text(encoding="utf-8"))
            named = {a.name.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.Import) for a in x.names} | {x.module.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.ImportFrom) and x.module}
            self.assertFalse(named & later, n)
            mine = {f"{m}.py" for m in named if (gate.HERE / f"{m}.py").is_file()}
            self.assertLessEqual(mine, set(gate.PRODUCT), n)             # what it uses of this folder has its fingerprint
        self.assertFalse(set(gate.PRODUCT) & set(gate.LATER))
        self.assertFalse(any((self.root / gate.CODE / n).exists() for n in gate.LATER))
        r = self.process(f"evaluate.main(['development'], root); there = {{getattr(m, '__file__', None) or '' for m in list(sys.modules.values())}}\nprint(sorted(os.path.basename(f) for f in there if os.path.dirname(f) == str(gate.HERE)))")
        self.assertIn("Ended.", r.stdout, r.stderr)
        loaded = set(ast.literal_eval(r.stdout.strip().splitlines()[-1]))
        self.assertEqual(loaded - {"test_evaluation.py"}, set(gate.PRODUCT))

    def test_the_commit_of_a_run_is_the_one_that_was_looked_at(self):
        """Codex's: HEAD is another one when the line is written, or cannot be known."""
        good, real, asked = self.git(self.root, "rev-parse", "HEAD"), gate.git, []

        def moves(root, *args, **k):
            if args == ("rev-parse", "HEAD"):
                asked.append(args)
                return 0, good.encode() if len(asked) == 1 else b"f" * 40
            return real(root, *args, **k)
        with mock.patch.object(gate, "git", moves):
            self.go()
        self.assertEqual(([r["commit"] for r in gate.register(self.root)], len(asked)), ([good, good], 1))
        for answer in (b"", b"main", b"\xff"):
            with mock.patch.object(gate, "git", lambda root, *args, **k: (0, answer) if args == ("rev-parse", "HEAD") else real(root, *args, **k)):
                self.closed("the commit of now cannot be known", lambda s: s.go(reproduce=True))
        self.assertEqual(len(gate.register(self.root)), 2)

    def test_the_audit_names_one_commit_and_it_has_what_was_audited(self):
        """Codex's: a branch, that moves; and real commits of this history, one with another registration and one with other code."""
        commit = json.loads((self.root / gate.AUDIT).read_text())["commit"]
        for name in ("refs/heads/main", "HEAD", "main", commit[:12], commit.upper(), commit + " "):
            self.edit(gate.AUDIT, commit=name)
            self.closed("does not name one commit")
        reg, code = self.root / gate.REGISTRATION, self.root / gate.CODE / "volume.py"
        for path in (reg, code):
            good = path.read_text()
            path.write_text(good + "\n")
            other = self.commit(self.root)
            path.write_text(good)
            self.edit(gate.AUDIT, commit=other)
            self.closed("the audited commit does not have this registration and this code")
        self.edit(gate.AUDIT, commit=commit)
        gate.permit(self.root, "development")

    def test_the_58_series_and_no_others(self):
        """Codex's: a registration with a series less, and right in everything else."""
        self.assertEqual((len(REAL_SERIES), REAL_SERIES), (58, frozenset(json.loads((DOCS / "V2_4_REGISTRATION.json").read_text())["snapshot"])))
        marks = json.loads((self.root / gate.REGISTRATION).read_text())["snapshot"]
        for other in ({k: v for k, v in marks.items() if k != "BBBUSDT_1d"}, marks | {"CCCUSDT_1d": "0" * 64}, {}):
            self.again(snapshot=other)
            given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"][0]
            self.edit(gate.AUTHORIZATION, authorizations=[given | dict(snapshot_sha=snapshot.fingerprint(other))])
            self.closed("does not have the 58 series")

    def test_a_permit_by_itself_looks_at_the_runs_too(self):
        """Codex's: the permit was given after the run had ended, and while another had not."""
        self.closed("nothing to reproduce", lambda s: gate.permit(s.root, "development", True))
        with self.assertRaises(gate.Closed), gate.run(self.root, "development") as (given, _):
            self.assertEqual(gate.RUNNING, [given])
            self.closed("did not end")
        self.assertEqual(gate.RUNNING, [])
        self.go()
        self.closed("already made")
        given = gate.permit(self.root, "development", True)
        self.closed("no run is in progress", lambda s: given.allows(given.snapshot_sha, given.cases_sha, "development", T("2020-01-01"), T("2020-01-06")))

    def test_a_run_that_ended_opens_and_writes_nothing(self):
        """Codex's: a window after `finish`, and `finish` called when its run had failed."""
        with gate.run(self.root, "development") as (given, finish):
            ask = lambda s: given.allows(given.snapshot_sha, given.cases_sha, "development", T("2020-01-01"), T("2020-01-06"))  # noqa: E731
            ask(self)
            finish("{}\n")
            self.closed("no run is in progress", ask)
        self.setUp()
        with self.assertRaises(gate.Closed), gate.run(self.root, "development") as (_, late):
            pass
        before = (self.root / gate.RUNS).read_text()
        self.closed("not in progress", lambda s: late("{}\n"))
        self.assertEqual(((self.root / gate.RUNS).read_text(), (self.root / gate.RESULTS).exists()), (before, False))

    def test_only_the_committed_code_is_another(self):
        """Codex's: on the disk it is the registered one."""
        f = self.root / gate.CODE / "cases.py"
        good = f.read_bytes()
        f.write_bytes(good + b"# another\n")
        self.commit(self.root)
        f.write_bytes(good)
        self.closed("the code committed is not the registered one")

    def test_the_head_is_written_in_one_way(self):
        """Codex's: the same figure twice, the last one right. Neither in the head nor in the one prepared beside it."""
        self.go()
        head = self.root / gate.HEAD
        good = head.read_text()
        value = json.loads(good)
        for other in (good.replace("{", '{"lines": 99,', 1), json.dumps(value | dict(lines=float(value["lines"]))), json.dumps(value | dict(more=1)), good + " ", "[]"):
            self.assertNotEqual(other, good)
            head.write_text(other)
            self.closed("does not end where it should", lambda s: gate.register(s.root))
        raw = (self.root / gate.RUNS).read_text().rstrip("\n").split("\n")
        before = gate.ending(len(raw) - 2, raw[-2]).decode()
        for prepared, recovers in ((good.replace("{", '{"lines": 99,', 1), False), (good, True)):
            head.write_text(before)
            gate.part_of(head).write_text(prepared)
            gate.recover(self.root)
            self.assertEqual(head.read_text() == good, recovers)

    def test_an_altered_register_closes_the_permit_too(self):
        self.go()
        gate.permit(self.root, "development", True)
        (self.root / gate.RUNS).write_text((self.root / gate.RUNS).read_text().replace("development", "another", 1))
        self.closed("altered")

    def test_no_window_before_the_comparison_with_market(self):
        snap, rows = self.material(compared=False)
        given, dev = self.running(gate.permit(self.root, "development")), next(c for c in rows if c["period"] == "development")
        self.closed("has not been compared", lambda s: snap.window(dev, given))
        folder = self.t / "database"
        shutil.copytree(self.source, folder)
        f = next(folder.glob("AAA*1d.csv"))
        good = f.read_text()
        for text in (good.replace(",1,60000000,1\n", ",1,60000001,1\n", 1), good.replace(",1,60000000,1\n", ",1,60000000,2\n", 1), "".join(good.splitlines(keepends=True)[:5] + good.splitlines(keepends=True)[6:]), good.splitlines(keepends=True)[0] + "2022-12-31 00:00,1,1,1,1,1,1,1\n" + "".join(good.splitlines(keepends=True)[1:]),
                     good.replace(",1,60000000,1\n", ",1,60000000.00000000001,1\n", 1)):      # Codex's: two amounts that are the same float
            f.write_text(text)
            self.market(folder)
            self.closed("1 candles of 1 series", lambda s: snap.compare_with_market())
            self.closed("has not been compared", lambda s: snap.window(dev, given))
            self.closed("1 candles of 1 series", lambda s: s.go())
            self.running(given)                                         # that run ended, and took its permit away
        self.assertFalse((self.root / gate.RESULTS).exists())
        f.write_text(good)
        snap.compare_with_market()
        self.assertTrue(snap.window(dev, given))
        self.market(folder, waiting=(T("2024-02-01"),))                 # the same values, and without a second read: in the four series
        self.closed("4 candles of 4 series", lambda s: snap.compare_with_market())
        self.closed("has not been compared", lambda s: snap.window(dev, given))      # a comparison that fails takes away the former one

    def test_the_real_database_is_asked_by_market(self):
        said = []

        class Query:
            __enter__, __exit__, fetchall = lambda s: s, lambda *a: None, lambda s: [(T("2024-01-01"), False, 1, 1, 1, 1, 1, 1, 1)]
            execute = lambda s, *a: said.append(a)  # noqa: E731
        db = mock.MagicMock(cursor=Query)
        with mock.patch.dict(sys.modules, load_market=mock.Mock(connect=lambda: db, source=mock.Mock(ASSETS=[("XMRUSDT", "perpetual")]))), REAL_MARKET() as read:
            self.assertEqual(read("XMRUSDT", "4h", LATE), {T("2024-01-01"): ((Decimal(1),) * 7, False)})
            read("XMRUSDT", "1d", LATE)
        db.set_session.assert_called_once_with(isolation_level="REPEATABLE READ", readonly=True)
        self.assertEqual((db.commit.call_count, db.__exit__.call_count), (0, 0))        # Codex's: one picture for all the series, that nothing ends in the middle
        self.assertEqual(said[0][1], ("XMRUSDT", "perpetual", "4h", LATE))
        self.assertIn("trades", said[0][0])

    def test_the_frozen_reference_is_looked_at_before_any_outcome(self):
        with open(self.root / cases.REFERENCE, "a") as f:
            f.write("# another\n")
        with mock.patch.object(evaluate, "results", side_effect=AssertionError("an outcome was calculated")):
            self.closed("not the frozen one", lambda s: s.go())

    def test_the_code_that_runs_is_the_registered_one(self):
        """Codex's: a repository with other code, registered and authorized, and the process running this one."""
        (self.root / gate.CODE / "analysis.py").write_text("x = 1\n")
        self.again(code=gate.code(self.root))
        self.closed("running is not the registered one", lambda s: s.go())
        with mock.patch.dict(sys.modules, volume=mock.Mock(__file__=str(self.root / gate.CODE / "volume.py"))):
            self.closed("running from another place", lambda s: gate.running())
        self.assertEqual(gate.running(), gate.code(gate.ROOT))

    def test_what_is_executed_is_what_has_the_fingerprint(self):
        """Codex's: other code is loaded from the same path, and the registered one is put back before anybody looks."""
        folder = self.t / "product"
        shutil.copytree(self.root / gate.CODE, folder)
        good = {n: (folder / n).read_text() for n in ("volume.py", "gate.py", "evaluate.py", "report.py")}
        changed = "import gate\nfrom pathlib import Path\nPath({0!r}).write_text(Path({0!r}).read_text() + 'x = 1\\n')\nimport report\nPath({0!r}).write_text(Path({0!r}).read_text()[:-6])\n".format(str(folder / "report.py"))
        back = "from pathlib import Path as _P\n_P(__file__).write_text((_P(__file__).parent / 'good.txt').read_text())\n"      # the file puts the good one in its place while it is executed
        for name, code, wanted in (("volume.py", "import volume, gate", "volume.py is running from another place"), ("volume.py", "import gate, volume", None), ("report.py", changed, None), ("gate.py", "import gate", "")):
            (folder / "good.txt").write_text(good[name])
            (folder / name).write_text(good[name] if code == changed else back + good[name])
            r = subprocess.run([sys.executable, "-B", "-c", f"{code}\nimport gate\nprint(gate.running() == {{n: gate.sha((gate.HERE / n).read_bytes()) for n in gate.PRODUCT}})"], cwd=folder, capture_output=True, text=True)
            with self.subTest(name + ": " + code[:20]):
                if name == "gate.py":                                  # the copy that Python read is thrown away: the one that stays is of the bytes that have the fingerprint
                    self.assertEqual((r.stdout, r.stderr), ("True\n", ""))
                elif wanted:
                    self.assertIn(wanted, r.stderr)
                else:
                    self.assertEqual(r.stdout, "False\n", r.stderr)       # it says the fingerprint of what was executed, that is not the one on disk
            (folder / name).write_text(good[name])
        r = subprocess.run([sys.executable, "-B", "-c", "import gate, evaluate; print(gate.running() == {n: gate.sha((gate.HERE / n).read_bytes()) for n in gate.PRODUCT})"], cwd=folder, capture_output=True, text=True)
        self.assertEqual((r.stdout, r.stderr), ("True\n", ""))
        for n in ("gate.py", "evaluate.py"):                            # Codex's: only a comment is other when Python reads it, and the file is put back
            (folder / "good.txt").write_text(good[n])
            (folder / n).write_text("# a comment\n" + good[n])
        text = "import gate, sys\nfrom pathlib import Path\nfor n in ('gate.py', 'evaluate.py'):\n    assert gate.LOADED.get(n, ('',))[0] in ('', gate.sha((gate.HERE / n).read_bytes()))\n    (gate.HERE / n).write_text((gate.HERE / n).read_text()[12:])\nimport evaluate\nprint([gate.running()[n] == gate.sha((gate.HERE / n).read_bytes()) for n in ('gate.py', 'evaluate.py')])"
        r = subprocess.run([sys.executable, "-B", "-c", text], cwd=folder, capture_output=True, text=True)
        self.assertEqual((r.stdout, r.stderr), ("[False, True]\n", ""))      # each one says what was executed
        r = subprocess.run([sys.executable, "-B", "evaluate.py", "status"], cwd=folder, capture_output=True, text=True)
        self.assertEqual((r.stdout.count("closed."), r.stderr), (2, ""))
        r = subprocess.run([sys.executable, "-B", "-c", "import evaluate, gate; gate.running()"], cwd=folder, capture_output=True, text=True)
        self.assertIn("evaluate.py is running from another place, or was loaded before the lock", r.stderr)

    def test_the_reference_that_is_executed_is_the_one_that_was_looked_at(self):
        path, real = self.root / cases.REFERENCE, Path.read_bytes

        def swapped(p):
            data = real(p)
            if p == path:
                p.write_text("raise SystemExit('another reference was executed')")
            return data
        with mock.patch.object(Path, "read_bytes", swapped):
            self.assertTrue(callable(cases.reference(self.root).compare))
        self.closed("not the frozen one", lambda s: cases.reference(s.root))

    def test_another_list_stops_it_also_without_any_row(self):
        """Codex's: only the header is left, so no window is ever asked for. Everything else is right."""
        first, path = self.go(), self.root / evaluate.LEVELS
        good = path.read_text()
        shutil.rmtree(self.root / gate.RESULTS)
        for f in (gate.RUNS, gate.HEAD):
            (self.root / f).unlink()
        between = [c for c in cases.read(good, gate.sha(good)) if c["period"] == "between periods"]
        for text in (good.splitlines(keepends=True)[0], cases.write(between), good.replace("\n", "\r\n"), good):       # and with only another end of line
            path.write_bytes(text.encode())
            if text == good:
                self.assertEqual((self.go(), self.go(reproduce=True)), (first, first))
                continue
            with mock.patch.object(snapshot.Snapshot, "compare_with_market", side_effect=AssertionError("it went on")):
                self.closed("another list than those of the permit", lambda s: s.go())
            self.assertFalse((self.root / gate.RESULTS).exists())
        path.write_text(good.splitlines(keepends=True)[0])
        self.closed("another list than those of the permit", lambda s: s.go(reproduce=True))

    def test_what_is_loaded_after_the_permit_counts_too(self):
        with mock.patch.dict(gate.LOADED), mock.patch.object(snapshot.Snapshot, "compare_with_market", autospec=True, side_effect=snapshot.Snapshot.compare_with_market) as compare:
            def late(snap):
                gate.LOADED["report.py"] = "0" * 64, gate.LOADED["report.py"][1]
                return mock.DEFAULT
            compare.side_effect = late
            with mock.patch.object(evaluate, "results", lambda rows, *a: [c | dict(state="complete", result="hit") for c in rows]), mock.patch.object(analysis, "same_as_reference", lambda *a: []):
                self.closed("running is not the registered one", lambda s: s.go())
        self.assertFalse((self.root / gate.RESULTS).exists())

    def test_what_is_calculated_is_what_was_registered(self):
        """Two of Codex's: a row changed in place, and a file changed between its fingerprint and its reading."""
        (snap, rows), given = self.material(), self.running(gate.permit(self.root, "development"))
        mine = next(c for c in snap.rows if c["period"] == "development")
        mine["target"] += 1
        self.closed("registered list", lambda s: snap.window(mine, given))
        for c in snap.rows:
            c["target"] += 1
        good = next(c for c in rows if c["period"] == "development")
        kept, real = snap.window(good, given), Path.read_bytes

        def changes(path):
            data = real(path)
            if path.suffix == ".csv":
                path.write_bytes(data.replace(b",100.0,1,", b",777.0,1,"))
            return data
        with mock.patch.object(Path, "read_bytes", changes):
            late, _ = self.material()
        self.assertEqual(late.window(good, given), kept)
        self.closed("series are not", lambda s: s.material())

    def test_a_snapshot_cut_in_the_middle_leaves_windows_open(self):
        """Codex's: the end of a window that the snapshot has not seen is open, and not a missing candle."""
        folder, cut = self.t / "cut", T("2024-06-01 12:00")
        folder.mkdir()
        for f in self.source.glob("*.csv"):
            lines, step = f.read_text().splitlines(keepends=True), LENGTH[f.stem.rsplit("_", 1)[1]]
            (folder / f.name).write_text("".join(lines[:1] + [x for x in lines[1:] if snapshot.when(x[:16]) + step <= cut]))
        rows = [c for c in self.material()[1] if c["published"] <= cut]
        text, prints = cases.write(rows), snapshot.prints(folder)
        snap, given = snapshot.Snapshot(folder, prints, text), gate.Permit(gate._KEY, "development", {}, None, prints, gate.sha(text))
        self.running(given)
        self.market(self.source)
        snap.compare_with_market()
        self.assertEqual(snap.cutoff, cut)
        out = evaluate.results(rows, snap, given, snap.cutoff)
        self.assertEqual({(c["published"] + WINDOW > cut, c["state"]) for c in out}, {(True, "open"), (False, "complete")})

    def test_only_the_closes_of_the_window_are_looked_at(self):
        """Codex's: an impossible close after the window changes nothing, and inside of it stops."""
        case = next(c for c in self.material()[1] if c["period"] == "development" and c["timeframe"] == "4h")
        text = (self.root / evaluate.LEVELS).read_text()
        for at, closes in ((case["published"] + WINDOW, False), (case["published"] - timedelta(hours=4), False), (case["published"] + WINDOW - timedelta(hours=4), True), (case["published"], True)):
            folder = self.t / f"{at:%Y%m%d%H}"
            shutil.copytree(self.source, folder)
            f = folder / f"{case['asset']}_4h.csv"
            f.write_text("".join(",".join([*x.split(",")[:4], "-5", *x.split(",")[5:]]) if x.startswith(f"{at:%Y-%m-%d %H:%M}") else x for x in f.read_text().splitlines(keepends=True)))
            prints = snapshot.prints(folder)
            snap = snapshot.Snapshot(folder, prints, text)
            self.market(folder)
            snap.compare_with_market()
            given = self.running(gate.Permit(gate._KEY, "development", {}, None, prints, gate.sha(text)))
            if closes:
                self.closed("no price", lambda s: snap.window(case, given))
            else:
                self.assertEqual(len(snap.window(case, given)), 30)

    def test_2026_stays_closed(self):
        self.closed("", lambda s: evaluate.evaluate(s.root, "2026"))
        self.go()
        self.closed("", lambda s: evaluate.evaluate(s.root, "2026"))
        self.closed("unknown", lambda s: gate.permit(s.root, "2027"))

    def material(self, compared=True):
        reg = json.loads((self.root / gate.REGISTRATION).read_text())
        rows = cases.read((self.root / evaluate.LEVELS).read_text(), reg["levels_sha"])
        snap = snapshot.Snapshot(self.root / snapshot.FOLDER["development"], reg["snapshot"], (self.root / evaluate.LEVELS).read_text())
        if compared:
            snap.compare_with_market()
        return snap, rows

    def test_the_door_asks_for_each_case(self):
        snap, rows = self.material()
        given = gate.permit(self.root, "development")
        dev, later = next(c for c in rows if c["period"] == "development"), [c for c in rows if c["period"] != "development"]
        self.closed("no run is in progress", lambda s: snap.window(dev, given))      # Codex's: a permit without its run, and so without its line in the register
        self.running(given)
        self.assertTrue(snap.window(dev, given))
        self.assertEqual({c["period"] for c in later}, {"2026", "between periods"})
        for c in later:
            self.closed("not of the period", lambda s, c=c: snap.window(c, given))
        self.closed("registered list", lambda s: snap.window(dev | dict(target=dev["target"] + 1), given))
        self.closed("registered list", lambda s: snap.window(dev | dict(published=dev["published"] + timedelta(hours=4)), given))
        for false in (None, True, "development", object(), mock.Mock()):
            self.closed("permit", lambda s, f=false: snap.window(dev, f))
        self.closed("only given", lambda s: gate.Permit(object(), "development", {}, None, {}, ""))
        P, limit = T("2025-12-27"), T("2026-01-01")
        mine = (given.snapshot_sha, given.cases_sha, "development")
        given.allows(*mine, P, limit)
        self.closed("not of the period", lambda s: given.allows(*mine, P, limit + timedelta(seconds=1)))
        self.closed("not of the period", lambda s: given.allows(*mine[:2], "2026", P, limit))
        given.allows(*mine, T("2017-01-01"), T("2017-01-01") + WINDOW)      # and the other end: the whole door, with one case one second before
        self.closed("not of the period", lambda s: given.allows(*mine, T("2017-01-01") - timedelta(seconds=1), T("2017-01-01") - timedelta(seconds=1) + WINDOW))
        late = gate.Permit(gate._KEY, "2026", {}, None, {}, "")
        A, Z, second_ = T("2026-01-01"), T("2027-01-01"), timedelta(seconds=1)
        self.running(late)
        late.allows(late.snapshot_sha, "", "2026", A, A + WINDOW)
        late.allows(late.snapshot_sha, "", "2026", Z - WINDOW, Z)
        for x, y in ((A - second_, A + WINDOW), (Z - WINDOW, Z + second_)):
            self.closed("not of the period", lambda s, x=x, y=y: late.allows(late.snapshot_sha, "", "2026", x, y))
        for k in ("period", "snapshot_sha", "cases_sha", "_key"):
            self.closed("cannot be changed", lambda s, k=k: setattr(given, k, "2026"))

    def test_a_moment_is_never_cut(self):
        """Codex's: one second outside the period in the list, and one second away in a candle."""
        for text in ("2025-12-27 00:00:01", "2025-12-27 00:00:00", "2025-12-27T00:00", "2025-12-27", "2025-12-27 00:00 ", "2025-13-27 00:00", "", None):
            self.closed("a moment", lambda s, x=text: snapshot.when(x))
        rows, folder = (self.root / evaluate.LEVELS).read_text(), self.root / snapshot.FOLDER["development"]
        first = next(c for c in cases.read(rows, gate.sha(rows)) if c["period"] == "development")
        for name in ("opens", "published"):
            other = rows.replace(f"{first[name]:%Y-%m-%d %H:%M}", f"{first[name]:%Y-%m-%d %H:%M}:01", 1)
            self.assertNotEqual(other, rows)
            self.closed("a moment", lambda s, x=other: cases.read(x, gate.sha(x)))
        f = next(folder.glob("*4h.csv"))
        files = {f.stem: f.read_bytes().replace(b"00:00,", b"00:00:01,", 1)}
        with snapshot.market() as read:
            self.closed("a moment", lambda s: snapshot.differences(files, read))

    def test_a_valid_permit_does_not_open_other_candles_nor_another_list(self):
        """The counterexample of ChatGPT: everything of the permit is right, and what it is used on was never registered."""
        given, (good, rows) = self.running(gate.permit(self.root, "development")), self.material()
        case = next(c for c in rows if c["period"] == "development")
        self.assertTrue(good.window(case, given))
        text, folder = (self.root / evaluate.LEVELS).read_text(), self.t / "others"
        shutil.copytree(self.root / snapshot.FOLDER["development"], folder)
        f = next(folder.glob("*4h.csv"))
        f.write_text(f.read_text().replace(",1\n", ",2\n", 1))
        self.closed("other candles", lambda s: snapshot.Snapshot(folder, snapshot.prints(folder), text).window(case, given))
        moved = [c | dict(target=c["target"] + 1) if c is case else c for c in rows]
        false = snapshot.Snapshot(self.root / snapshot.FOLDER["development"], snapshot.prints(self.root / snapshot.FOLDER["development"]), cases.write(moved))
        self.closed("another list", lambda s: false.window(next(c for c in false.rows if c["published"] == case["published"] and c["asset"] == case["asset"] and c["timeframe"] == case["timeframe"]), given))
        fewer = snapshot.Snapshot(self.root / snapshot.FOLDER["development"], snapshot.prints(self.root / snapshot.FOLDER["development"]), cases.write([case]))
        self.closed("another list", lambda s: fewer.window(case, given))
        for a, b in (("snapshot_sha", false), ("cases_sha", false), ("_same_as_market", False), ("_closes", {}), ("cutoff", None)):      # nor by giving one the name of the other
            self.closed("cannot be changed", lambda s, a=a, b=b: setattr(good, a, getattr(b, a, b)))
            self.closed("cannot be changed", lambda s, a=a: delattr(good, a))
        with self.assertRaises(TypeError):                             # not even by changing what it remembers
            good._cases[snapshot.key(case)] = ()
        with self.assertRaises(TypeError):
            good._closes[f"{case['asset']}_{case['timeframe']}"][case["published"]] = "1"

    def test_other_candles_or_another_list_close(self):
        f = next((self.root / snapshot.FOLDER["development"]).glob("*4h.csv"))
        f.write_text(f.read_text().replace(",1\n", ",2\n", 1))
        self.closed("1 series", lambda s: s.go())
        self.assertEqual(gate.register(self.root)[-1]["event"], "failed")

    def test_the_messages_never_say_a_price_nor_a_result(self):
        with mock.patch.object(evaluate, "outcome", side_effect=ValueError("close 123.45 hit")):
            with self.assertRaises(ValueError):
                self.go()
        self.assertEqual(gate.register(self.root)[-1]["note"], "ValueError")
        self.assertNotIn("123.45", (self.root / gate.RUNS).read_text())
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(evaluate.main(["development"], self.root), 0)
            evaluate.main(["status"], self.root)
        self.assertNotRegex(out.getvalue(), "favorable|hit|miss|inconclusive")

    def test_two_calculations_that_differ_stop_it(self):
        with mock.patch.object(second, "judge", return_value=("complete", "hit", 0)):
            self.closed("do not agree", lambda s: s.go())
        self.assertFalse((self.root / gate.RESULTS).exists())


class Register(World):
    def test_every_alteration_is_noticed(self):
        self.go()
        self.go(reproduce=True)
        good = {n: (self.root / n).read_text() for n in (gate.RUNS, gate.HEAD)}
        lines = good[gate.RUNS].splitlines(keepends=True)
        for name, text in dict(first="".join([lines[0], *lines[2:]]), middle="".join(lines[:2] + lines[3:]), last="".join(lines[:-1]), last_two="".join(lines[:-2]), changed=good[gate.RUNS].replace("development", "another", 1), header="".join(lines[1:]), half=good[gate.RUNS][:-5], empty="").items():
            with self.subTest(name):
                (self.root / gate.RUNS).write_text(text)
                self.closed("register", lambda s: gate.register(s.root))
                self.closed("", lambda s: s.go(reproduce=True))
        (self.root / gate.RUNS).write_text(good[gate.RUNS])
        for name, text in (("no head", None), ("wrong head", "{}")):
            with self.subTest(name):
                (self.root / gate.HEAD).unlink() if text is None else (self.root / gate.HEAD).write_text(text)
                self.closed("", lambda s: gate.register(s.root))

    def test_another_end_of_line_is_another_register(self):
        """Codex's: the same text with other bytes, committed or not."""
        self.go()
        path = self.root / gate.RUNS
        good = path.read_bytes()
        for kept in (False, True):
            if kept:
                self.commit(self.root)
            for data in (good.replace(b"\n", b"\r\n"), good.replace(b"\n", b"\r\n", 1), good[:-1] + b"\r\n", good + b"\r\n", good.replace(b"\n", b"\r")):
                path.write_bytes(data)
                self.closed("register", lambda s: gate.register(s.root))
                self.closed("", lambda s: s.go(reproduce=True))
                self.assertEqual(path.read_bytes(), data)
            path.write_bytes(good)
            self.assertEqual(len(gate.register(self.root)), 2)

    def test_what_is_committed_has_to_be_its_beginning(self):
        self.go()
        self.commit(self.root)
        self.go(reproduce=True)
        gate.register(self.root)
        for n in (gate.RUNS, gate.HEAD):
            (self.root / n).unlink()
        self.closed("disappeared", lambda s: gate.register(s.root))
        with mock.patch.object(gate, "history", return_value=[]):   # begins again from nothing, with a good chain
            (self.root / gate.RESULTS).rename(self.t / "results")
            gate.add(self.root, event="started", run="1")
        self.closed("continuation", lambda s: gate.register(s.root))

    def test_a_failure_of_git_is_never_an_empty_register(self):
        """Every question to Git, one by one and with each way of failing, at the beginning and with a run already made. Codex's was one of them."""
        real, asked = gate.git, []

        def listen(root, *args, **k):
            asked.append(args[0] + (" " + args[1] if args[0] == "rev-parse" else ""))
            return real(root, *args, **k)
        for made in (False, True):
            if made:
                self.go()
                self.commit(self.root)
            asked.clear()
            with mock.patch.object(gate, "git", listen):
                self.assertEqual(len(gate.register(self.root)), 2 * made)
                gate.permit(self.root, "development", made)
            total = len(asked)
            self.assertEqual(set(asked), {"rev-parse HEAD", "rev-parse --is-shallow-repository", "rev-list", "ls-tree", "cat-file", "merge-base"})
            before = {n: (self.root / n).read_bytes() for n in (gate.RUNS, gate.HEAD) if (self.root / n).exists()}
            for how in (128, 1, -9, OSError()):
                for n in range(total):
                    count, run = [], subprocess.run

                    def fails(command, **k):
                        count.append(1)
                        if len(count) - 1 != n:
                            return run(command, **k)
                        if isinstance(how, OSError):
                            raise how
                        return subprocess.CompletedProcess(command, how, b"", b"")
                    with mock.patch.object(gate.subprocess, "run", fails):
                        self.closed("", lambda s: (gate.register(s.root), gate.permit(s.root, "development", made)))
            self.assertEqual({n: (self.root / n).read_bytes() for n in before}, before)
            self.assertEqual((self.root / gate.RUNS).exists(), made)

    def test_what_git_answers_is_looked_at(self):
        """The three answers: it is not there, it is there, and it cannot be known."""
        self.assertIsNone(gate.committed(self.root, gate.RUNS))
        self.assertEqual(gate.committed(self.root, gate.REGISTRATION), (self.root / gate.REGISTRATION).read_bytes())
        self.closed("Git failed", lambda s: gate.committed(s.root, gate.RUNS, "0" * 40))
        self.closed("Git failed", lambda s: gate.committed(s.t, gate.RUNS))
        self.closed("not one ordinary file", lambda s: gate.committed(s.root, gate.DOCS))
        real = gate.git
        for wrong in (b"", b"half of it", (self.root / gate.REGISTRATION).read_bytes()[:-1]):
            with mock.patch.object(gate, "git", lambda root, *a, **k: (0, wrong) if a[0] == "cat-file" else real(root, *a, **k)):
                self.closed("was not read whole", lambda s: gate.committed(s.root, gate.REGISTRATION))
        with mock.patch.dict(os.environ, GIT_DIR=str(self.t / "nothing"), GIT_WORK_TREE=str(self.t)):      # it asks this repository, and not the one of a variable
            gate.permit(self.root, "development")
        oid = self.git(self.root, "rev-parse", f"HEAD:{gate.REGISTRATION}")
        stored = self.root / ".git/objects" / oid[:2] / oid[2:]
        stored.unlink()                                                 # the commit names it, and it cannot be read
        self.closed("Git failed", lambda s: gate.committed(s.root, gate.REGISTRATION))

    def test_a_register_that_was_ever_committed_does_not_begin_again(self):
        """Taken away with a commit, or shortened with another; and with only a trace of a run."""
        self.go()
        kept = self.commit(self.root)
        saved = {n: (self.root / n).read_bytes() for n in (gate.RUNS, gate.HEAD)}
        for n in saved:
            (self.root / n).unlink()
        shutil.rmtree(self.root / gate.RESULTS)
        self.commit(self.root)
        self.closed("disappeared", lambda s: gate.register(s.root))
        self.closed("disappeared", lambda s: s.go())
        self.git(self.root, "checkout", "-q", kept, "--", gate.RUNS, gate.HEAD, gate.RESULTS)
        self.closed("continuation", lambda s: gate.register(s.root))     # its history says that it was taken away once
        self.git(self.root, "reset", "-q", "--hard", kept)
        self.assertEqual(len(gate.register(self.root)), 2)
        self.go(reproduce=True)
        self.commit(self.root)
        for n, data in saved.items():
            (self.root / n).write_bytes(data)
        self.commit(self.root)
        self.closed("continuation", lambda s: gate.register(s.root))     # a good chain, shorter than the one that was committed before
        self.setUp()
        (self.root / gate.RESULTS).mkdir()
        (self.root / gate.RESULTS / "development-0000000000000000.json").write_text("{}")
        self.closed("disappeared", lambda s: gate.register(s.root))

    def test_a_cut_history_closes(self):
        self.commit(self.root)
        self.git(self.t, "clone", "-q", "--depth", "1", f"file://{self.root}", "short")
        self.closed("is cut", lambda s: gate.register(s.t / "short"))

    def test_two_at_once(self):
        with gate.alone(self.root):
            r = self.process("print(evaluate.main(['development'], root))")
        self.assertIn("another run is in progress", r.stdout)
        self.assertEqual(gate.register(self.root), [])

    def test_killed_in_the_middle_it_has_to_be_closed_first(self):
        self.process("evaluate.analysis.evaluate = lambda *a: os._exit(9); evaluate.main(['development'], root)")
        self.assertEqual([r["event"] for r in gate.register(self.root)], ["started"])
        self.closed("did not end", lambda s: s.go())
        for nothing in ("", "  \n", None):
            self.closed("why the run did not end", lambda s, x=nothing: gate.close_unfinished(s.root, x))
        gate.close_unfinished(self.root, "the Mac was switched off")
        self.closed("no run", lambda s: gate.close_unfinished(s.root, "again"))
        self.go()
        self.assertEqual([r["event"] for r in gate.register(self.root)], ["started", "failed", "started", "ended"])

    def test_killed_while_writing_it_can_always_go_on(self):
        """Before and after each of the files that a run writes: register, its head, the result, and register and head again."""
        first, seen = None, []
        for n in range(1, 6):
            for after in (0, 1):
                with self.subTest(n=n, after=after):
                    shutil.rmtree(self.root)
                    shutil.copytree(self.base / "good", self.root)
                    r = self.process(f"""
count, real = [0], os.replace
def dies(a, b):
    count[0] += 1
    if count[0] == {n}:
        {'real(a, b)' if after else 'pass'}
        os._exit(9)
    real(a, b)
os.replace = dies
evaluate.main(["development"], root)""")
                    self.assertEqual(r.returncode, 9, r.stderr)
                    with gate.alone(self.root):
                        rows = gate.register(self.root)
                    if gate.unfinished(rows):
                        gate.close_unfinished(self.root, "the Mac was switched off")
                    made = gate.results(rows)
                    mark = made[0]["result_sha"] if made else self.go()
                    first = first or mark
                    self.assertEqual(mark, first)
                    self.assertEqual(self.go(reproduce=True), first)
                    self.assertEqual(len(list((self.root / gate.RESULTS).glob("*.json"))), 1)
                    self.assertEqual(len(gate.results(gate.register(self.root))), 1)
                    seen.append(bool(made))
        self.assertEqual(sum(seen), 3)                                 # the line of the end was there from its own replacement on

    def test_what_recovers_does_not_forgive_an_alteration(self):
        self.go()
        path, head = self.root / gate.RUNS, self.root / gate.HEAD
        text, end = path.read_text(), head.read_text()
        lines = text.splitlines(keepends=True)
        path.write_text("".join(lines[:-1]))                           # the last line removed, with whatever head beside it
        for part in (None, end, gate.dump(dict(lines=1, last=gate.sha(lines[1].rstrip("\n"))))):
            gate.part_of(head).unlink(missing_ok=True)
            if part:
                gate.part_of(head).write_text(part)
            with self.assertRaises(gate.Closed), gate.alone(self.root):
                gate.register(self.root)
        path.write_text(text)
        gate.part_of(head).write_text(end)
        head.unlink()                                                  # a head that is missing with more than one line is not a first write
        with self.assertRaises(gate.Closed), gate.alone(self.root):
            gate.register(self.root)

    def test_another_file_with_the_name_of_the_result_stops_it(self):
        first = self.go()
        shutil.rmtree(self.root)
        shutil.copytree(self.base / "good", self.root)
        with self.assertRaises(gate.Closed), gate.run(self.root, "development"):       # a run that failed: with a file and no register at all it closes before
            pass
        f = gate.result_file(self.root, "development", first)
        f.parent.mkdir()
        f.write_text("{}")
        self.closed("another file", lambda s: s.go())
        self.assertEqual(f.read_text(), "{}")

    def test_a_reproduction_with_another_result_is_not_one(self):
        self.closed("nothing to reproduce", lambda s: s.go(reproduce=True))
        self.go()
        kept = self.file().read_bytes()
        real = analysis.evaluate
        with mock.patch.object(analysis, "evaluate", lambda *a: real(*a) | {"other": 1}):
            self.closed("another result", lambda s: s.go(reproduce=True))
        self.assertEqual(self.file().read_bytes(), kept)
        self.assertEqual(gate.register(self.root)[-1]["event"], "failed")

    def test_the_report_only_takes_registered_results(self):
        self.go()
        f = self.file()
        f.chmod(0o644)
        f.write_text(f.read_text() + " ")
        self.closed("altered", lambda s: report.main(s.root))
        f.unlink()
        self.closed("missing", lambda s: report.main(s.root))

    def test_a_result_is_read_once(self):
        self.go()
        f, real, row = self.file(), Path.read_bytes, gate.results(gate.register(self.root))[0]
        kept = f.read_bytes()

        def changes(path):
            data = real(path)
            if path == f:
                f.chmod(0o644)
                f.write_bytes(b"{}")
            return data
        with mock.patch.object(Path, "read_bytes", changes):
            self.assertEqual(gate.read_result(self.root, row), kept)
        self.closed("altered", lambda s: gate.read_result(s.root, row))


class Corrections(World):
    def test_the_original_is_never_written_over(self):
        first = self.go()
        original = self.file()
        kept = original.read_bytes()
        self.again(note="another")
        self.closed("which one it corrects", lambda s: s.go())
        self.again(corrects=dict(result_sha="0" * 64, reason="a reason that is long enough"))
        self.closed("which one it corrects", lambda s: s.go())
        self.again(corrects=dict(result_sha=first, reason="short"))
        self.closed("which one it corrects", lambda s: s.go())
        self.again(corrects=dict(result_sha=first, reason="the seconds of the close were read wrong"), labels={"4h bullish": "its interval fails more than declared: coverage"})
        second_ = self.go()
        self.assertNotEqual(first, second_)
        self.assertEqual(original.read_bytes(), kept)
        self.assertEqual([r["purpose"] for r in gate.results(gate.register(self.root))], ["development", "correction"])
        with redirect_stdout(StringIO()):
            report.main(self.root)
        text = (self.root / gate.DOCS / "V2_4_REPORT.md").read_text()
        for wanted in (first[:12], second_[:12], "no: corrected, and kept", "the seconds of the close were read wrong", "**No conclusion.**"):
            self.assertIn(wanted, text)
        original.chmod(0o644)
        original.write_text("{}")
        self.closed("altered", lambda s: report.main(s.root))

    def test_what_e6_disqualifies_supports_nothing(self):
        c = dict(verdict="favorable", label="its interval fails more than declared: coverage", estimate=20.0, low=5.0, high=30.0, reason="", conclusion=V.conclusion("favorable", "x"))
        self.assertEqual(c["conclusion"], "none")
        said = report.answer(c)
        self.assertIn("No conclusion", said)
        self.assertNotRegex(said, "Favorable|supports")
        self.assertEqual(V.reading(c["conclusion"], 50), "described")
        good = report.answer(c | dict(label="", conclusion="favorable"))
        self.assertIn("20.0 points better in these cases", good)
        self.assertIn("by 5.0 points or more", good)
        self.assertIn("estimated, and not proved", good)
        self.assertIn("4.0 points worse", report.answer(c | dict(label="", verdict="unfavorable", conclusion="unfavorable", estimate=-4.0)))

    def test_descriptions_give_their_counts_and_only_e4_keeps_silent(self):
        P = T("2024-03-04 12:00")
        base = dict(asset="AAAUSDT", timeframe="4h", side="bullish", case=True, issued=True, volume="high", distance=0.5, group="primary", period="development", week_usdt=1.0)
        rows = [base | dict(opens=P + timedelta(days=40 * i), published=P + timedelta(days=40 * i, hours=4), state="complete", result="hit" if i else "miss") for i in range(5)] + [base | dict(opens=P + timedelta(days=400), published=P, state="excluded", result=None)]
        r = analysis.evaluate(rows, "development")
        for kind in ("all", "group", "asset", "band"):
            c = r["cases"][kind][0]
            self.assertEqual((c["total"], c["excluded"], c["open"], c["cases"], c["hit"]["count"], c["miss"]["count"], c["first"], c["last"]), (6, 1, 0, 5, 4, 1, "2024-03-04", "2025-04-08"))
            self.assertLess(c["hit"]["low"], 0.5)
        only_out = analysis.cells([rows[-1]], "asset")[0]
        self.assertEqual((only_out["total"], only_out["excluded"], only_out["cases"], only_out["hit"]), (1, 1, 0, None))
        self.assertEqual((r["similar"][0]["total"], r["similar"][0]["enough"], r["similar"][0]["hit"]), (6, False, None))

    def test_a_label_reaches_the_result_and_2026_never_concludes(self):
        P = T("2024-03-04 12:00")
        base = dict(asset="AAAUSDT", timeframe="4h", side="bullish", case=True, issued=False, group="primary", period="development", week_usdt=1.0, state="complete")
        rows = [base | dict(opens=P + timedelta(days=3 * i), published=P + timedelta(days=3 * i, hours=4), volume="high" if i % 2 else "ordinary", result="hit" if i % 2 else "miss", distance=0.3 if i % 4 < 2 else 2.5) for i in range(600)]
        plain, labelled = (analysis.evaluate(rows, "development", x)["comparisons"]["4h bullish"] for x in ({}, {"4h bullish": "its interval fails more than declared"}))
        self.assertEqual((plain["verdict"], plain["conclusion"], plain["label"]), ("favorable", "favorable", ""))
        self.assertEqual((labelled["verdict"], labelled["conclusion"], labelled["label"], labelled["estimate"]), ("favorable", "none", "its interval fails more than declared", plain["estimate"]))
        late = analysis.evaluate([r | dict(period="2026") for r in rows], "2026")["comparisons"]["4h bullish"]
        self.assertFalse({"verdict", "conclusion"} & set(late))
        both = lambda a, b: analysis.readings(dict(comparisons=dict(x=dict(conclusion="none" if a else "favorable", label=a))), dict(comparisons=dict(x=dict(estimate=9.0, label=b))))["x"]  # noqa: E731
        self.assertEqual([both(a, b) for a, b in (("", ""), ("bad", ""), ("", "bad"), ("bad", "bad"))], ["same direction", "described", "described", "described"])

    def test_the_report_says_that_an_interval_with_a_label_is_not_reliable(self):
        self.again(labels={"4h bullish": "its interval fails more than declared: coverage"})
        self.go()
        value = self.result()
        text = report.render(value | dict(sha="a"))
        row = next(x for x in text.splitlines() if x.startswith("| 4h bullish | ") and "not used" in x)
        self.assertIn("**not reliable**", row)
        self.assertNotIn("proof", text)

    def test_2026_is_only_told_beside_the_result_that_it_was_read_with(self):
        self.go()
        dev = self.result() | dict(sha="a")
        late = json.loads(json.dumps(dev)) | dict(period="2026", readings={k: "same direction" for k in report.KINDS}, read_with="a")
        self.assertIn("2026 points the same way", report.render(dev, late))
        for one in ("dev", "late"):                                    # a direction that was saved, and a label on one of the two sides
            a, b = json.loads(json.dumps(dev)), json.loads(json.dumps(late))
            (a if one == "dev" else b)["comparisons"]["4h bullish"]["label"] = "its interval fails more than declared: coverage"
            row = next(x for x in report.render(a, b).splitlines() if x.startswith("| 4h bullish | **"))
            self.assertIn(report.READ["described"], row)
            self.assertNotIn("same way", row)
        for other in (report.render(dev | dict(sha="b"), late), report.render(None, late)):
            self.assertNotIn("2026 points the same way", other)
            self.assertIn("**2026 is not shown.**", other)


class Opening(World):
    def setUp(self):
        super().setUp()
        clock = mock.patch.object(gate, "datetime", wraps=datetime)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.clock.now.side_effect = lambda tz=None: T("2026-12-22T18:00")
        self.go()
        folder = self.root / snapshot.FOLDER["2026"]
        shutil.copytree(self.root / snapshot.FOLDER["development"], folder)
        for f in folder.glob("*.csv"):                                   # the second snapshot is another one: it reaches the end of the year
            t, step, more = T("2026-03-01"), LENGTH[f.stem.rsplit("_", 1)[1]], []
            while t < T("2027-01-01"):
                more.append(f"{t:%Y-%m-%d %H:%M},50,50,50,50,1,60000000,1\n")
                t += step
            f.write_text(f.read_text() + "".join(more))
        self.clock.now.side_effect = lambda tz=None: T("2027-01-10")
        self.authorize("I open the year 2026, once.")

    def authorize(self, words, date="2027-01-05", made=None):
        """Opening and authorization of the second snapshot as it is now, right in all but in what the snapshot is."""
        folder, mark = self.root / snapshot.FOLDER["2026"], gate.sha((self.root / gate.REGISTRATION).read_bytes())
        levels = getattr(self, "levels", evaluate.LEVELS)
        text = (self.root / levels).read_text()
        prints = snapshot.prints(folder)
        (self.root / gate.SECOND).write_text(gate.dump(dict(date=made or min(date, "2027-01-03"), registration_sha=mark, snapshot_sha=snapshot.fingerprint(prints), cases_sha=gate.sha(text))))
        self.market(folder)
        given = [a for a in json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"] if a["period"] == "development"]
        (self.root / gate.AUTHORIZATION).write_text(gate.dump(dict(contract=gate.CONTRACT, authorizations=given + [given[0] | dict(period="2026", date=date, words=words, snapshot_sha=snapshot.fingerprint(prints), cases_sha=gate.sha(text))])))
        (self.root / gate.OPENING).write_text(gate.dump(dict(registration_sha=mark, development_result_sha=gate.sha(self.file().read_bytes()), development_audit_sha=self.judge(), second_snapshot_sha=gate.sha((self.root / gate.SECOND).read_bytes()), snapshot=prints, snapshot_sha=snapshot.fingerprint(prints),
                                                             cases_sha=gate.sha(text), levels=levels, words=words, date=date, code_sha=gate.sha(gate.dump(gate.code(self.root))))))
        self.commit(self.root)

    def judge(self, **changes):
        """The audit of development, and its fingerprint in the opening."""
        done = gate.sha(self.file().read_bytes())
        (self.root / gate.DEVELOPMENT_AUDIT).write_text(gate.dump(dict(auditor="ChatGPT", verdict="Verified", date="2026-12-23", registration_sha=gate.sha((self.root / gate.REGISTRATION).read_bytes()), development_result_sha=done) | changes))
        return gate.sha((self.root / gate.DEVELOPMENT_AUDIT).read_bytes())

    def test_the_audit_of_development_is_a_record_of_that_result(self):
        """Codex's: the opening said by itself that it was verified. Here its fingerprint is always right."""
        evaluate.gate.permit(self.root, "2026")
        for changes, wanted in ((dict(verdict="Rejected"), "no favorable audit"), (dict(auditor="Claude"), "no favorable audit"), (dict(date="pending"), "no favorable audit"), (dict(development_result_sha="0" * 64), "of another result"), (dict(registration_sha="0" * 64), "of another result")):
            self.edit(gate.OPENING, development_audit_sha=self.judge(**changes))
            self.closed(wanted, lambda s: gate.permit(s.root, "2026"))
        self.judge(note="another record")
        self.commit(self.root)
        self.closed("of another result", lambda s: gate.permit(s.root, "2026"))
        (self.root / gate.DEVELOPMENT_AUDIT).unlink()
        self.commit(self.root)
        self.closed("is not committed", lambda s: gate.permit(s.root, "2026"))

    def test_the_steps_have_their_order(self):
        """Codex's: an opening from before the audit of development, and from before the second snapshot could be there."""
        self.edit(gate.OPENING, development_audit_sha=self.judge(date="2026-12-22"))      # the same day of the result
        gate.permit(self.root, "2026")
        for date in ("2026-12-21", "2027-01-06"):
            self.edit(gate.OPENING, development_audit_sha=self.judge(date=date))
            self.closed("not in this order", lambda s: gate.permit(s.root, "2026"))
        for n, (date, wanted) in enumerate((("2026-12-22", "not in this order"), ("2026-12-31", "before the end of 2026"), ("2027-01-01", None))):
            self.authorize(f"I open the year 2026, another day, {n}.", date)
            self.closed(wanted, lambda s: gate.permit(s.root, "2026")) if wanted else gate.permit(self.root, "2026")

    def test_the_second_snapshot_has_its_day(self):
        """Codex's: nothing said when it was made. Alone, before the audit of development, before the end of the year and after the opening."""
        for n, (made, wanted) in enumerate((("2026-12-22", "not in this order"), ("2026-12-31", "before the end of 2026"), ("2027-01-06", "not in this order"), ("pending", "not of this opening"), ("2027-01-05", None))):
            self.authorize(f"I open the year 2026, snapshot {n}.", made=made)
            self.closed(wanted, lambda s: gate.permit(s.root, "2026")) if wanted else gate.permit(self.root, "2026")
        good = json.loads((self.root / gate.SECOND).read_text())
        for change in (dict(snapshot_sha="0" * 64), dict(cases_sha="0" * 64), dict(registration_sha="0" * 64), dict(note="another")):
            (self.root / gate.SECOND).write_text(gate.dump(good | change))
            if "note" not in change:
                self.edit(gate.OPENING, second_snapshot_sha=gate.sha((self.root / gate.SECOND).read_bytes()))
            self.commit(self.root)
            self.closed("not of this opening", lambda s: gate.permit(s.root, "2026"))
        (self.root / gate.SECOND).unlink()
        self.commit(self.root)
        self.closed("is not committed", lambda s: gate.permit(s.root, "2026"))

    def test_a_short_snapshot_stops_it_without_any_case_of_2026(self):
        """Codex's: no window is asked for, and it could give an empty result."""
        for f in (self.root / snapshot.FOLDER["2026"]).glob("*.csv"):
            f.write_text("".join(x for x in f.read_text().splitlines(keepends=True) if x[:7] < "2026-06" or x.startswith("open")))
        text = (self.root / evaluate.LEVELS).read_text()
        rows = [c for c in cases.read(text, gate.sha(text)) if c["period"] != "2026"]
        self.levels = f"{evaluate.DATA}/second.csv"
        (self.root / self.levels).write_text(cases.write(rows))
        self.authorize("I open the year 2026, with a list without cases of it.")
        with mock.patch.object(snapshot.Snapshot, "compare_with_market", side_effect=AssertionError("it went on")):
            self.closed("does not reach the end of 2026", lambda s: evaluate.evaluate(s.root, "2026"))

    def test_the_second_snapshot_is_whole(self):
        """Codex's: one that ends in June, and one with a series less, with all their fingerprints right."""
        f = next((self.root / snapshot.FOLDER["2026"]).glob("BBB*4h.csv"))
        good = f.read_text()
        lines = good.splitlines(keepends=True)
        for n, text in enumerate(("".join(x for x in lines if x[:7] < "2026-06" or x.startswith("open")), "".join(lines[:-1]))):      # and with only the last candle less
            f.write_text(text)
            self.authorize(f"I open the year 2026, once more, number {n}.")
            self.closed("does not reach the end of 2026", lambda s: evaluate.evaluate(s.root, "2026"))
        f.unlink()
        self.authorize("I open the year 2026, with a series less.")
        self.closed("does not have the registered series", lambda s: evaluate.evaluate(s.root, "2026"))
        f.write_text(good)
        self.authorize("I open the year 2026, for the last time.")
        self.market(f.parent, waiting=(T("2026-12-31"),))
        self.closed("4 candles of 4 series", lambda s: evaluate.evaluate(s.root, "2026"))
        self.market(f.parent)
        evaluate.evaluate(self.root, "2026")

    def test_a_reproduction_goes_in_with_the_same(self):
        """Codex's: another opening, authorized and right, of the same registration. It stops before any window."""
        evaluate.evaluate(self.root, "2026")
        f = next((self.root / snapshot.FOLDER["2026"]).glob("AAA*1d.csv"))
        f.write_text(f.read_text().replace(",50,50,50,50,1,", ",51,51,51,51,1,"))
        self.authorize("I open the year 2026, with other candles.")
        rows = len(gate.register(self.root))
        with mock.patch.object(snapshot.Snapshot, "window", side_effect=AssertionError("a window was opened")):
            self.closed("not a reproduction", lambda s: evaluate.evaluate(s.root, "2026", reproduce=True))
        self.assertEqual(len(gate.register(self.root)), rows)

    def test_it_gives_estimate_and_reading_and_no_verdict(self):
        evaluate.evaluate(self.root, "2026")
        r = self.result("2026")
        self.assertNotIn('"verdict"', json.dumps(r))
        self.assertEqual(set(r["readings"]), set(report.KINDS))
        a, b = gate.results(gate.register(self.root))
        opening = json.loads((self.root / gate.OPENING).read_text())
        self.assertEqual((b["snapshot_sha"], b["cases_sha"]), (opening["snapshot_sha"], opening["cases_sha"]))
        self.assertNotEqual(a["snapshot_sha"], b["snapshot_sha"])        # each run says its own
        self.assertEqual((r["provenance"]["snapshot_sha"], r["read_with"]), (b["snapshot_sha"], a["result_sha"]))
        self.closed("already made", lambda s: evaluate.evaluate(s.root, "2026"))
        with redirect_stdout(StringIO()):
            report.main(self.root)

    def test_each_condition_alone_closes(self):
        before = self.t / "before"
        shutil.copytree(self.root, before)
        for k, v in dict(registration_sha="x", development_result_sha="x", development_audit_sha="x", snapshot_sha="", cases_sha="", words="Another sentence that is not there", date="", code_sha="").items():
            with self.subTest(k):
                shutil.rmtree(self.root)
                shutil.copytree(before, self.root)
                self.edit(gate.OPENING, **{k: v})
                self.closed("", lambda s: evaluate.evaluate(s.root, "2026"))
        shutil.rmtree(self.root)
        shutil.copytree(before, self.root)
        given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"]
        self.edit(gate.OPENING, date="2027-01-06")
        self.closed("words and the date", lambda s: evaluate.evaluate(s.root, "2026"))
        shutil.rmtree(self.root)
        shutil.copytree(before, self.root)
        self.edit(gate.AUTHORIZATION, authorizations=[given[0], given[1] | dict(snapshot_sha=given[0]["snapshot_sha"])])      # the owner's words were for the first candles
        self.closed("not of these candles", lambda s: evaluate.evaluate(s.root, "2026"))
        shutil.rmtree(self.root)
        shutil.copytree(before, self.root)
        self.authorize("I open the year 2026, before its end.", "2026-12-28")
        self.clock.now.side_effect = lambda tz=None: T("2026-12-31 23:59:59")
        self.closed("has not ended", lambda s: evaluate.evaluate(s.root, "2026"))


    def test_what_was_checked_is_what_is_used(self):
        """Codex's: the opening replaced after the permit, and a development result that is not the last one."""
        kept, real = gate.sha((self.root / gate.OPENING).read_bytes()), gate.permit

        def after(*a):
            given = real(*a)
            (self.root / gate.OPENING).write_text("{}")
            return given
        with mock.patch.object(gate, "permit", after):
            evaluate.evaluate(self.root, "2026")
        self.assertEqual({r["opening_sha"] for r in gate.register(self.root) if r["period"] == "2026"}, {kept})
        self.git(self.root, "checkout", "--", gate.OPENING)
        saved, first = {n: (self.root / n).read_bytes() for n in (gate.REGISTRATION, gate.AUDIT, gate.AUTHORIZATION)}, gate.results(gate.register(self.root), "development")[0]["result_sha"]
        self.again(corrects=dict(result_sha=first, reason="a close was read in another hour"))
        self.go()
        for n, data in saved.items():
            (self.root / n).write_bytes(data)
        self.commit(self.root)
        self.closed("corrected afterwards", lambda s: evaluate.evaluate(s.root, "2026", reproduce=True))


class Registration(World):
    def test_a_registration_opens_nothing_by_itself(self):
        for n in (gate.AUDIT, gate.AUTHORIZATION):
            (self.root / n).unlink()
        self.commit(self.root)
        self.closed("REGISTRATION_AUDIT", lambda s: s.go())

    def test_the_form_of_the_report_is_there_before_the_results(self):
        with redirect_stdout(StringIO()):
            report.main(self.root)
        text = (self.root / gate.DOCS / "V2_4_REPORT.md").read_text()
        self.assertIn("Empty form", text)
        self.assertNotRegex(text, r"\| \*\*(favorable|unfavorable|inconclusive)")

    def test_the_same_result_from_another_process(self):
        a = self.go()
        r = self.process("evaluate.main(['reproduce', 'development'], root)")
        self.assertIn(a, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
