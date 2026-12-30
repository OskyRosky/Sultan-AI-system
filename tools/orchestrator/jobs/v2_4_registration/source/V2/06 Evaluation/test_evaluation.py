"""python -m unittest test_evaluation        in this folder. Invented prices only: it reads no real candle.

Those that need the frozen reference and the 30 examples read them from V2/99 History.
"""
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

import numpy as np

import analysis
import cases
import evaluate
import gate
import report
import second
import snapshot
import synthetic
import volume as V
from outcomes import LENGTH, Candle, expected, issuance, outcome

UTC, DOCS = timezone.utc, gate.ROOT / gate.DOCS
T = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC)  # noqa: E731
LATE = T("2030-01-01")


def both(tf, side, P, close, inv, target, candles, now):
    """The outcome by the two ways, that have to agree."""
    a = outcome(tf, side, P, close, inv, target, candles, now)
    h = lambda t: (t - T("2017-01-01")).total_seconds() / 3600  # noqa: E731
    b = second.judge(tf, side, int(h(P)), inv, target, [int(h(c.opens)) for c in candles], [c.close for c in candles], [c.final for c in candles], h(now))
    if (a.state, a.result, a.decided and h(a.decided)) != b:
        raise AssertionError((a, b))
    return a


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
        for x in (0, -1, float("nan"), float("inf"), "100", None):
            with self.assertRaises(ValueError):
                go([Candle(P, x)] + window[1:])

    def test_invalid_data_is_an_error_and_never_an_outcome(self):
        P, w = T("2024-03-04 12:00"), []
        for args in (("4h", "up", P, 100, 98, 102), ("1h", "bullish", P, 100, 98, 102), ("4h", "bullish", P, 100, 102, 98), ("4h", "bearish", P, 100, 98, 102), ("4h", "bullish", P, 100, 100, 102), ("4h", "bullish", P, float("nan"), 98, 102),
                     ("4h", "bullish", P.replace(tzinfo=None), 100, 98, 102), ("4h", "bullish", P, 0, -1, 1), ("4h", "bullish", P.astimezone(timezone(timedelta(hours=-6))), 100, 98, 102)):
            with self.subTest(args), self.assertRaises(ValueError):
                outcome(*args, w, LATE)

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
        (root / gate.LOG).write_text("| I authorize the development run, once. |\n")
        cls.git(root, "init", "-q", "-b", "main")
        commit = cls.commit(root)
        mark = gate.sha((root / gate.REGISTRATION).read_bytes())
        (root / gate.AUDIT).write_text(gate.dump(dict(auditor="ChatGPT", verdict="Verified", date="2027-01-05", commit=commit, registration_sha=mark)))
        (root / gate.AUTHORIZATION).write_text(gate.dump(dict(authorizations=[dict(period="development", by="Owner", date="2027-01-05", words="I authorize the development run, once.", registration_sha=mark, snapshot_sha=snapshot.fingerprint(reg["snapshot"]), cases_sha=reg["levels_sha"])])))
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

    def edit(self, name, save=True, **changes):
        f = self.root / name
        f.write_text(gate.dump(json.loads(f.read_text()) | changes))
        if save:
            self.commit(self.root)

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
        self.assertNotIn('"verdict"', json.dumps([r["sensitivity"], r["cases"], r["similar"]]))
        self.assertEqual(set(r["sensitivity"]), {"without BTC and ETH", "one case for each candle and side", "below 1.50 ATR", "without AAAUSDT", "without BBBUSDT"})
        with redirect_stdout(StringIO()):
            report.main(self.root)
        text = (self.root / gate.DOCS / "V2_4_REPORT.md").read_text()
        self.assertNotIn("confirmed", text)
        for limit in report.LIMITS:
            self.assertIn(limit, text)

    def test_each_condition_missing_alone_closes(self):
        other = "0" * 64
        auth = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"][0]
        for name, do in {
            "no registration": lambda: ((self.root / gate.REGISTRATION).unlink(), self.commit(self.root)), "no audit": lambda: ((self.root / gate.AUDIT).unlink(), self.commit(self.root)), "no authorization": lambda: ((self.root / gate.AUTHORIZATION).unlink(), self.commit(self.root)),
            "registration not committed": lambda: self.edit(gate.REGISTRATION, False, note="x"), "another registration": lambda: self.edit(gate.REGISTRATION, note="x"), "audit not committed": lambda: self.edit(gate.AUDIT, False, note="x"),
            "rejected": lambda: self.edit(gate.AUDIT, verdict="Rejected"), "not verified": lambda: self.edit(gate.AUDIT, verdict="Not verified"), "audited by Claude": lambda: self.edit(gate.AUDIT, auditor="Claude"), "audit of another": lambda: self.edit(gate.AUDIT, registration_sha=other),
            "audit without commit": lambda: self.edit(gate.AUDIT, commit=""), "audit of an unknown commit": lambda: self.edit(gate.AUDIT, commit="1234567"), "audit without date": lambda: self.edit(gate.AUDIT, date=""),
            "authorized by Claude": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(by="Claude")]), "words not in the log": lambda: self.edit(gate.AUTHORIZATION, authorizations=[auth | dict(words="I authorize everything, always.")]),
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

    def test_2026_stays_closed(self):
        self.closed("", lambda s: evaluate.evaluate(s.root, "2026"))
        self.go()
        self.closed("", lambda s: evaluate.evaluate(s.root, "2026"))
        self.closed("unknown", lambda s: gate.permit(s.root, "2027"))

    def material(self):
        reg = json.loads((self.root / gate.REGISTRATION).read_text())
        rows = cases.read((self.root / evaluate.LEVELS).read_text(), reg["levels_sha"])
        return snapshot.Snapshot(self.root / snapshot.FOLDER["development"], reg["snapshot"], (self.root / evaluate.LEVELS).read_text()), rows

    def test_the_door_asks_for_each_case(self):
        snap, rows = self.material()
        given = gate.permit(self.root, "development")
        dev, later = next(c for c in rows if c["period"] == "development"), [c for c in rows if c["period"] != "development"]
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
        for k in ("period", "snapshot_sha", "cases_sha", "_key"):
            self.closed("cannot be changed", lambda s, k=k: setattr(given, k, "2026"))

    def test_a_valid_permit_does_not_open_other_candles_nor_another_list(self):
        """The counterexample of ChatGPT: everything of the permit is right, and what it is used on was never registered."""
        given, (good, rows) = gate.permit(self.root, "development"), self.material()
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
        good._cases.clear()                                            # not even by changing what it remembers
        self.closed("registered list", lambda s: good.window(case, given))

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

    def test_what_is_committed_has_to_be_its_beginning(self):
        self.go()
        self.commit(self.root)
        self.go(reproduce=True)
        gate.register(self.root)
        for n in (gate.RUNS, gate.HEAD):
            (self.root / n).unlink()
        self.closed("disappeared", lambda s: gate.register(s.root))
        with mock.patch.object(gate, "committed", return_value=None):   # begins again from nothing, with a good chain
            gate.add(self.root, event="started", run="1")
        self.closed("continuation", lambda s: gate.register(s.root))

    def test_two_at_once(self):
        with gate.alone(self.root):
            r = subprocess.run([sys.executable, "-B", "-c", f"import evaluate; print(evaluate.main(['development'], {str(self.root)!r}))"], cwd=Path(__file__).parent, capture_output=True, text=True)
        self.assertIn("another run is in progress", r.stdout)
        self.assertEqual(gate.register(self.root), [])

    def test_killed_in_the_middle_it_has_to_be_closed_first(self):
        code = f"import evaluate, os; evaluate.analysis.evaluate = lambda *a: os._exit(9); evaluate.main(['development'], {str(self.root)!r})"
        subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parent, capture_output=True)
        self.assertEqual([r["event"] for r in gate.register(self.root)], ["started"])
        self.closed("did not end", lambda s: s.go())
        gate.close_unfinished(self.root, "the Mac was switched off")
        self.closed("no run", lambda s: gate.close_unfinished(s.root, "again"))
        self.go()
        self.assertEqual([r["event"] for r in gate.register(self.root)], ["started", "failed", "started", "ended"])

    def test_a_reproduction_with_another_result_is_not_one(self):
        self.closed("nothing to reproduce", lambda s: s.go(reproduce=True))
        self.go()
        kept = self.file().read_bytes()
        with mock.patch.object(analysis, "evaluate", return_value={"other": 1}):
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


class Corrections(World):
    def again(self, **changes):
        """Another registration, with its audit and its authorization, as after finding an error."""
        f = self.root / gate.REGISTRATION
        f.write_text(gate.dump(json.loads(f.read_text()) | changes))
        commit = self.commit(self.root)
        mark = gate.sha(f.read_bytes())
        self.edit(gate.AUDIT, commit=commit, registration_sha=mark)
        given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"][0]
        self.edit(gate.AUTHORIZATION, authorizations=[given | dict(registration_sha=mark)])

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


class Opening(World):
    def setUp(self):
        super().setUp()
        self.go()
        folder = self.root / snapshot.FOLDER["2026"]
        shutil.copytree(self.root / snapshot.FOLDER["development"], folder)
        for f in folder.glob("*.csv"):                                   # the second snapshot is another one: it has a candle more
            f.write_text(f.read_text() + f"{T('2026-06-01'):%Y-%m-%d %H:%M},50,50,50,50,1,60000000,1\n")
        mark = gate.sha((self.root / gate.REGISTRATION).read_bytes())
        text = (self.root / evaluate.LEVELS).read_text()
        prints, words = snapshot.prints(folder), "I open the year 2026, once."
        with open(self.root / gate.LOG, "a") as f:
            f.write(f"| {words} |\n")
        given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"]
        (self.root / gate.AUTHORIZATION).write_text(gate.dump(dict(authorizations=given + [given[0] | dict(period="2026", words=words, snapshot_sha=snapshot.fingerprint(prints), cases_sha=gate.sha(text))])))
        (self.root / gate.OPENING).write_text(gate.dump(dict(registration_sha=mark, development_result_sha=gate.sha(self.file().read_bytes()), development_audit="Verified", snapshot=prints, snapshot_sha=snapshot.fingerprint(prints),
                                                             cases_sha=gate.sha(text), levels=evaluate.LEVELS, words=words)))
        self.commit(self.root)
        clock = mock.patch.object(gate, "datetime", wraps=datetime)
        self.clock = clock.start()
        self.clock.now.side_effect = lambda tz=None: T("2027-01-10")
        self.addCleanup(clock.stop)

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
        for k, v in dict(registration_sha="x", development_result_sha="x", development_audit="Pending", snapshot_sha="", cases_sha="", words="Another sentence that is not there").items():
            with self.subTest(k):
                shutil.rmtree(self.root)
                shutil.copytree(before, self.root)
                self.edit(gate.OPENING, **{k: v})
                self.closed("", lambda s: evaluate.evaluate(s.root, "2026"))
        shutil.rmtree(self.root)
        shutil.copytree(before, self.root)
        given = json.loads((self.root / gate.AUTHORIZATION).read_text())["authorizations"]
        self.edit(gate.AUTHORIZATION, authorizations=[given[0], given[1] | dict(snapshot_sha=given[0]["snapshot_sha"])])      # the owner's words were for the first candles
        self.closed("not of these candles", lambda s: evaluate.evaluate(s.root, "2026"))
        shutil.rmtree(self.root)
        shutil.copytree(before, self.root)
        self.clock.now.side_effect = lambda tz=None: T("2026-12-31 23:59:59")
        self.closed("has not ended", lambda s: evaluate.evaluate(s.root, "2026"))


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
        r = subprocess.run([sys.executable, "-B", "-c", f"import evaluate; evaluate.main(['reproduce', 'development'], {str(self.root)!r})"], cwd=Path(__file__).parent, capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": "7"})
        self.assertIn(a, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
