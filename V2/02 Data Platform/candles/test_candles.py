"""Synthetic tests. No network: the download function is replaced."""
import csv
import json
import re
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import collect_candles as k

c, net = k.c, k.net
H4, D = c.STEP["4h"], c.STEP["1d"]
START, NOW = c.ms("2024-01-01"), c.ms("2024-09-30 09:30")
HOLE = c.ms("2024-03-01 04:00")


def candle(t, step, price="10"):
    n = step // H4
    return [t, price, "12", "9", "11", str(n), t + step - 1, str(n * 10), 5, "0", "0", "0"]


class Fake:
    """Binance as the script sees it: GOOD has one 4h hole, GONE does not exist, DOWN fails."""
    def __init__(self):
        self.urls = []

    def __call__(self, url, path, key=None):
        self.urls.append(url)
        q = dict(re.findall(r"(\w+)=(\w+)", url))
        if q["symbol"] == "GONEUSDT":
            Path(path).write_text('{"code":-1121,"msg":"Invalid symbol."}')
            return 400, 0
        if q["symbol"] == "DOWNUSDT":
            return 0, 7
        step = c.STEP[q["interval"]]
        first, stop = max(int(q["startTime"]), START), min(int(q.get("endTime", NOW)), NOW)
        rows = [candle(t, step) for t in range(-(-first // step) * step, stop + 1, step) if not (step == H4 and t == HOLE)]
        Path(path).write_text(json.dumps(rows[:int(q["limit"])]))
        return 200, 0


class Candles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        saved = c.RAW, k.CURATED, k.REPORT, k.ASSETS, net.fetch
        self.addCleanup(lambda: (setattr(c, "RAW", saved[0]), setattr(k, "CURATED", saved[1]), setattr(k, "REPORT", saved[2]),
                                 setattr(k, "ASSETS", saved[3]), setattr(net, "fetch", saved[4])))
        c.RAW, k.CURATED, k.REPORT = root / "raw", root / "curated", root / "COVERAGE.md"
        c.RAW.mkdir(), k.CURATED.mkdir()
        k.ASSETS = [("GONEUSDT", "spot"), ("DOWNUSDT", "spot"), ("GOODUSDT", "spot"), ("GOODUSDT", "perpetual")][:3]
        self.net = net.fetch = Fake()
        net.load_done(), net.FAILED.clear()

    def go(self, now=NOW):
        with ThreadPoolExecutor(3) as pool:
            out = k.run(pool, now)
        k.report(out, now)
        return {(r["pair"], r["tf"]): r for r in out}

    def test_one_failure_does_not_stop_the_rest(self):
        r = self.go()
        self.assertEqual(r["GONEUSDT", "4h"]["problem"], "ticker unknown")
        self.assertIn("curl 7", r["DOWNUSDT", "1d"]["problem"])
        self.assertIsNone(r["GOODUSDT", "4h"]["problem"])
        self.assertIn("GONEUSDT", k.REPORT.read_text())

    def test_pages_join_and_the_hole_is_seen(self):
        r = self.go()["GOODUSDT", "4h"]
        self.assertGreater(r["present"], k.PAGE)
        self.assertEqual(r["missing"], [HOLE])
        self.assertEqual(r["expected"], r["present"] + 1)
        self.assertEqual((r["conflicts"], r["bad"], r["stray"]), (0, [], []))

    def test_open_candle_is_never_asked_for(self):
        r = self.go()
        self.assertEqual(r["GOODUSDT", "4h"]["last"], "2024-09-30 04:00")     # the one of 08:00 is still open
        self.assertEqual(r["GOODUSDT", "1d"]["last"], "2024-09-29 00:00")
        self.assertEqual(c.utc(k.last_closed(c.ms("2024-09-30 08:00"), H4)), "2024-09-30 00:00")

    def test_second_run_asks_only_for_what_is_new(self):
        k.ASSETS = [("GOODUSDT", "spot")]
        self.go()
        self.net.urls.clear()
        self.go()
        self.assertEqual(self.net.urls, [])
        r = self.go(NOW - 1)
        self.assertEqual(self.net.urls, [])
        self.assertEqual(r["GOODUSDT", "4h"]["conflicts"], 0)

    def test_next_run_keeps_one_last_page_and_never_loses_candles(self):
        k.ASSETS = [("GOODUSDT", "spot")]
        self.go(NOW - 5 * D)
        folder = c.RAW / "rest/spot/GOODUSDT/4h"
        before = len(list(folder.glob("*-*.json")))
        self.go()
        self.assertEqual(len(list(folder.glob("*-*.json"))), before)            # the older last page was repeated, so it goes
        size = len((k.CURATED / "GOODUSDT_4h.csv").read_text())
        works, net.fetch = net.fetch, lambda url, path, key=None: (0, 7)
        r = self.go(NOW + 2 * D)                                                # the network fails on the new page
        self.assertIn("curl 7", r["GOODUSDT", "4h"]["problem"])
        self.assertEqual(len((k.CURATED / "GOODUSDT_4h.csv").read_text()), size)
        net.fetch = works

    def test_a_different_older_page_is_kept(self):
        k.ASSETS = [("GOODUSDT", "spot")]
        self.go(NOW - 5 * D)
        net.fetch = lambda url, path, key=None: (Path(path).write_text(json.dumps([candle(START, D, "9.5")])), (200, 0))[1]
        net.load_done()
        folder = c.RAW / "rest/spot/GOODUSDT/1d"
        before = len(list(folder.glob("*-*.json")))
        self.go()
        self.assertEqual(len(list(folder.glob("*-*.json"))), before + 1)

    def test_csv(self):
        self.go()
        rows = list(csv.DictReader(open(k.CURATED / "GOODUSDT_1d.csv")))
        self.assertEqual(tuple(rows[0]), k.COLUMNS)
        self.assertEqual((rows[0]["open_time_utc"], rows[0]["close"], rows[0]["volume_base"], rows[0]["volume_usdt"]), ("2024-01-01 00:00", "11", "6", "60"))
        self.assertEqual(sorted(p.name for p in k.CURATED.iterdir()), ["GOODUSDT_1d.csv", "GOODUSDT_4h.csv"])

    def test_checks_catch_bad_data(self):
        four = dict(c.parse_row(candle(START + i * H4, H4)) for i in range(6))
        day = dict([c.parse_row(candle(START, D))])
        self.assertEqual(k.daily_differences(four, day), [])
        four[START]["base"] += 1
        self.assertEqual(k.daily_differences(four, day), [START])
        self.assertEqual(k.check(dict([c.parse_row(candle(START, D, "13"))]), "1d", START + 2 * D)["bad"], [START])

    def test_owner_list(self):
        names = [p for p, _ in ASSETS]
        self.assertEqual((len(names), len(set(names))), (29, 29))
        self.assertIn(("XMRUSDT", "perpetual"), ASSETS)


ASSETS = list(k.ASSETS)

if __name__ == "__main__":
    unittest.main()
