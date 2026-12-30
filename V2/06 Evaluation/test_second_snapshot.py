"""python -m unittest test_second_snapshot        steps 2 to 4 of E-2, from the beginning to the end, in an invented repository. No real price."""
import csv
import json
import shutil
from datetime import datetime, timedelta
from unittest import main, mock

import gate                                                            # the first one: it loads the others

import cases
import evaluate
import second_snapshot as second
import snapshot
from outcomes import LENGTH
from test_evaluation import T, World, invented

WORDS = "I open the year 2026, once, in this invented repository."


class Second(World):
    def setUp(self):
        super().setUp()
        clock = mock.patch.object(gate, "datetime", wraps=datetime)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.at("2026-12-22T18:00")
        marks = json.loads((self.root / gate.REGISTRATION).read_text())["snapshot"]
        with open(self.root / evaluate.MARKS, "w") as f:                # before the audit, and in its commit
            csv.writer(f, lineterminator="\n").writerows([["asset", "market", "timeframe", "part", "sha256"], *([a, "spot", tf, "whole", marks[f"{a}_{tf}"]] for a in ("AAAUSDT", "BBBUSDT") for tf in LENGTH)])
        self.again()
        self.go()
        done = gate.results(gate.register(self.root))[-1]["result_sha"]
        self.sha = gate.sha((self.root / gate.REGISTRATION).read_bytes())
        (self.root / gate.DEVELOPMENT_AUDIT).write_text(gate.dump(dict(auditor="ChatGPT", verdict="Verified", date="2026-12-23", registration_sha=self.sha, development_result_sha=done)))
        self.source = self.root / "data/curated/v2_candles"
        shutil.copytree(self.root / snapshot.FOLDER["development"], self.source)
        for f in self.source.glob("*.csv"):                            # the download goes on: until the second day of 2027
            t, step, more, x = T("2026-03-01"), LENGTH[f.stem.rsplit("_", 1)[1]], [], 100.0
            while t < T("2027-01-02"):
                x += (1, -1, 2, -2, 0.5)[int(t.timestamp() // 14400) % 5]
                more.append(f"{t:%Y-%m-%d %H:%M},{x},{x + 1},{x - 1},{x},1,60000000,1\n")
                t += step
            f.write_text(f.read_text() + "".join(more))
        self.market(self.source)
        self.at("2027-01-03")

    def at(self, moment):
        self.clock.now.side_effect = lambda tz=None: T(moment)
        for name, value in (("moment", T(moment)), ("today", moment[:10])):
            p = mock.patch.object(second, name, lambda v=value: v)
            p.start()
            self.addCleanup(p.stop)

    def test_from_the_second_snapshot_to_the_result(self):
        made = second.make(self.root)
        self.assertEqual((made["date"], made["differences"], set(made["snapshot"])), ("2027-01-03", [], set(gate.SERIES)))
        for f in (self.root / snapshot.FOLDER["2026"]).glob("*.csv"):
            last = snapshot.when(f.read_text().strip().split("\n")[-1][:16])
            self.assertEqual(last + LENGTH[f.stem.rsplit("_", 1)[1]], T("2027-01-01"))
        text = (self.root / second.LEVELS).read_text()
        mine = [c for c in cases.read(text, made["cases_sha"]) if c["period"] == "2026"]
        self.assertEqual(made["cases"], dict(total=sum(c["case"] for c in mine), complete=sum(c["case"] for c in mine), excluded=0))
        self.assertGreater(made["cases"]["total"], 0)
        self.assertEqual((made["universe"], set(made["cases_by_series"]), sum(made["cases_by_series"].values())), ({"AAAUSDT": "spot", "BBBUSDT": "spot"}, set(gate.SERIES), made["cases"]["total"]))
        self.assertEqual({c["asset"] for c in mine if c["case"]}, {"AAAUSDT", "BBBUSDT"})
        self.assertFalse({"hit", "miss", "result", "outcome", "close"} & set(json.dumps(made).replace('"', " ").split()))      # counts, and nothing of how they ended
        self.closed("has not authorized 2026", lambda s: gate.permit(s.root, "2026"))
        second.opening(self.root, WORDS, "2027-01-03")
        self.closed("is not the committed one", lambda s: gate.permit(s.root, "2026"))
        self.commit(self.root)
        gate.permit(self.root, "2026")
        self.assertTrue(evaluate.evaluate(self.root, "2026"))
        self.closed("already made", lambda s: evaluate.evaluate(s.root, "2026"))
        self.closed("there is one already", lambda s: second.make(s.root))

    def test_not_before_its_time(self):
        self.at("2026-12-31T23:59")
        self.closed("has not ended", lambda s: second.make(s.root))
        self.at("2027-01-01T00:30")
        with mock.patch.object(second, "today", lambda: "2026-12-31"):  # 18:30 of 31 December in Costa Rica
            self.closed("from 1 January 2027 on", lambda s: second.make(s.root))
        self.at("2027-01-03")
        f = self.source / "BBBUSDT_4h.csv"
        good = f.read_text()
        f.write_text("".join(x for x in good.splitlines(keepends=True) if x[:16] < "2026-12-31 20:00" or x.startswith("open")))
        self.closed("1 series do not reach", lambda s: second.make(s.root))
        f.write_text(good)
        self.market(self.source, waiting=(T("2026-12-31"),))
        self.closed("4 candles of 4 series", lambda s: second.make(s.root))
        self.assertFalse((self.root / gate.SECOND).exists() or (self.root / snapshot.FOLDER["2026"]).exists())

    def nothing_was_made(self):
        self.assertFalse((self.root / gate.SECOND).exists() or (self.root / snapshot.FOLDER["2026"]).exists() or (self.root / second.LEVELS).exists())

    def altered(self):
        """{what it is: (the manifest so altered, what is said)}. The first one is the defect that ChatGPT reproduced."""
        good = (self.root / evaluate.MARKS).read_text()
        lines = good.splitlines(keepends=True)
        return {"an asset omitted": ("".join(x for x in lines if not x.startswith("BBB")), "2 series omitted, 0 unexpected"),
                "a timeframe omitted": ("".join(x for x in lines if not x.startswith("BBBUSDT,spot,1d")), "1 series omitted, 0 unexpected"),
                "an asset more": (good + "CCCUSDT,spot,4h,whole,x\nCCCUSDT,spot,1d,whole,x\n", "0 series omitted, 2 unexpected"),
                "one in the place of another": (good.replace("BBB", "CCC"), "2 series omitted, 2 unexpected"),
                "another market": (good.replace("BBBUSDT,spot", "BBBUSDT,perpetual"), "another market"),
                "another market in one timeframe": (good.replace("BBBUSDT,spot,4h", "BBBUSDT,perpetual,4h"), "another market"),
                "a series twice": (good + lines[-1], "a series twice"),
                "another fingerprint": (good.replace(lines[-1].strip()[-64:], "0" * 64), "not the audited one")}

    def test_the_assets_and_their_markets_are_the_audited_ones(self):
        path = self.root / evaluate.MARKS
        good = path.read_text()
        for name, (text, why) in self.altered().items():
            for commit in (False, True):                               # a later commit does not make it the audited one
                with self.subTest(name, commit=commit):
                    path.write_text(text)
                    if commit:
                        self.commit(self.root)
                    self.closed(why, lambda s: second.make(s.root))
                    self.nothing_was_made()
        path.write_text(good)
        self.closed("in the commit of now", lambda s: second.make(s.root))      # right on disk, and another one committed
        path.unlink()
        self.closed("there is no manifest", lambda s: second.make(s.root))
        self.nothing_was_made()
        path.write_text(good)
        self.commit(self.root)
        second.make(self.root)

    def test_a_manifest_that_was_wrong_in_the_audited_commit(self):
        path = self.root / evaluate.MARKS
        for name, (text, _) in self.altered().items():
            with self.subTest(name):
                path.write_text(text)
                self.again()
                if name != "another market":                           # the audit is what says which market is the right one
                    self.closed("twice" if "twice" in name else "two markets" if "one timeframe" in name else "does not have the registered series", lambda s: second.make(s.root))
                self.nothing_was_made()

    def test_a_registered_series_that_is_not_in_the_download(self):
        (self.source / "BBBUSDT_1d.csv").unlink()
        self.closed("1 registered series are not in the download", lambda s: second.make(s.root))
        self.nothing_was_made()

    def test_an_opening_with_a_list_that_lacks_an_asset(self):
        """What was found: every fingerprint agrees with the others, and the list has only one of the two assets. The lock would accept it."""
        second.make(self.root)
        path, folder = self.root / gate.SECOND, self.root / snapshot.FOLDER["2026"]
        good = json.loads(path.read_text())
        text = cases.write(cases.build(self.root, folder, [("AAAUSDT", "spot")]))
        (self.root / second.LEVELS).write_text(text)
        path.write_text(gate.dump(good | dict(cases_sha=gate.sha(text))))
        self.closed("not the one that all the audited assets give", lambda s: second.opening(s.root, WORDS, "2027-01-03"))
        for change in (dict(universe={"AAAUSDT": "spot"}), dict(universe={"AAAUSDT": "spot", "BBBUSDT": "perpetual"}), dict(manifest_sha="0" * 64), dict(audited_commit="0" * 40)):
            path.write_text(gate.dump(good | change))
            self.closed("not made with the audited assets", lambda s: second.opening(s.root, WORDS, "2027-01-03"))
        path.write_text(gate.dump({k: v for k, v in good.items() if k != "universe"}))
        self.closed("not made with the audited assets", lambda s: second.opening(s.root, WORDS, "2027-01-03"))
        self.assertFalse((self.root / gate.OPENING).exists())

    def test_what_binance_corrected_is_said_without_its_values(self):
        f = self.source / "AAAUSDT_1d.csv"
        lines = f.read_text().splitlines(keepends=True)
        gone, day = lines.pop(40)[:16], lines[60].split(",")
        lines[60] = ",".join([day[0], "77.25", "78.25", "76.25", "77.25", *day[5:]])
        f.write_text("".join(lines))
        made = second.make(self.root)
        self.assertEqual(made["differences"], [dict(series="AAAUSDT_1d", open_time_utc=gone, what="taken away"), dict(series="AAAUSDT_1d", open_time_utc=day[0], what="corrected")])
        self.assertNotIn("77.25", (self.root / gate.SECOND).read_text())

    def test_an_opening_needs_all_that_comes_before(self):
        second.make(self.root)
        before = {n: (self.root / n).read_bytes() for n in (gate.AUTHORIZATION, gate.DEVELOPMENT_AUDIT)}
        for words, date in (("short", "2027-01-03"), (WORDS, "tomorrow"), (WORDS, "2999-01-01")):
            self.closed("does not follow its contract", lambda s: second.opening(s.root, words, date))
        for change in (dict(verdict="Rejected"), dict(development_result_sha="0" * 64), dict(registration_sha="0" * 64)):
            (self.root / gate.DEVELOPMENT_AUDIT).write_text(gate.dump(json.loads(before[gate.DEVELOPMENT_AUDIT]) | change))
            self.closed("no favorable audit", lambda s: second.opening(s.root, WORDS, "2027-01-03"))
        (self.root / gate.DEVELOPMENT_AUDIT).write_bytes(before[gate.DEVELOPMENT_AUDIT])
        self.assertEqual(((self.root / gate.AUTHORIZATION).read_bytes(), (self.root / gate.OPENING).exists()), (before[gate.AUTHORIZATION], False))
        second.opening(self.root, WORDS, "2027-01-03")
        self.closed("has an entry already", lambda s: second.opening(s.root, WORDS, "2027-01-03"))


del World
assert invented and timedelta
if __name__ == "__main__":
    main()
