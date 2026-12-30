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
        self.go()
        done = gate.results(gate.register(self.root))[-1]["result_sha"]
        self.sha = gate.sha((self.root / gate.REGISTRATION).read_bytes())
        (self.root / gate.DEVELOPMENT_AUDIT).write_text(gate.dump(dict(auditor="ChatGPT", verdict="Verified", date="2026-12-23", registration_sha=self.sha, development_result_sha=done)))
        with open(self.root / evaluate.MARKS, "w") as f:
            csv.writer(f).writerows([["asset", "market", "timeframe", "part"], *([a, "spot", tf, "whole"] for a in ("AAAUSDT", "BBBUSDT") for tf in LENGTH)])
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
        self.at("2027-01-03")
        f = self.source / "BBBUSDT_4h.csv"
        good = f.read_text()
        f.write_text("".join(x for x in good.splitlines(keepends=True) if x[:16] < "2026-12-31 20:00" or x.startswith("open")))
        self.closed("1 series do not reach", lambda s: second.make(s.root))
        f.write_text(good)
        self.market(self.source, waiting=(T("2026-12-31"),))
        self.closed("4 candles of 4 series", lambda s: second.make(s.root))
        self.assertFalse((self.root / gate.SECOND).exists() or (self.root / snapshot.FOLDER["2026"]).exists())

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
