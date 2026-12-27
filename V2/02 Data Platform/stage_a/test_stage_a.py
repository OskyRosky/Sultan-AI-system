"""Stage A tools against SYNTHETIC data. No network, no real key, nothing written to the repository.

  python3 -B "V2/02 Data Platform/stage_a/test_stage_a.py"
"""
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import threading
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import analyze
import collect
import common as c

KEY = "synthetic-key-0000"
HOLE = c.ms("2020-12-21 16:00")                       # invented one-candle hole in LUNA 4h


def candle(t, step, micro=False):
    k = 1000 if micro else 1
    return [t * k, "10", "12", "8", "11", "100", (t + step) * k - 1, "1000", 5, "1", "1", "0"]


def listed(pair, step, hole=True):
    out = []
    for i in c.INTERVALS:
        if i["pair"] == pair:
            stop = c.ms(i["end"]) if i["end"] else c.ms("2023-12-01")
            out += c.grid(c.ms(i["listed"]), stop, step)
    if pair == "GONEUSDT":
        out = c.grid(c.ms("2024-01-01"), c.ms("2026-01-20"), step)
    if pair == "BTCUSDT":
        out = c.grid(c.ms("2025-05-01"), c.ms("2025-07-01"), step)
    return [t for t in out if not (hole and pair == "LUNAUSDT" and step == c.STEP["4h"] and t == HOLE)]


class Fake(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def send(self, code, body):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u, q = urlparse(self.path), parse_qs(urlparse(self.path).query)
        Fake.seen.append((u.path, self.headers.get("X-CMC_PRO_API_KEY")))
        if u.path.endswith("/time"):
            return self.send(200, b'{"serverTime":1}')
        if u.path.endswith("/klines") and q["symbol"][0] == "GONEUSDT":     # withdrawn: only the archive has it
            return self.send(400, b'{"code":-1121}')
        if u.path.endswith("/klines"):
            step = c.STEP[q["interval"][0]]
            lo, hi = int(q["startTime"][0]), int(q.get("endTime", [10 ** 15])[0])
            rows = [candle(t, step) for t in listed(q["symbol"][0], step) if lo <= t <= hi][:int(q["limit"][0])]
            return self.send(200, json.dumps(rows).encode()) if listed(q["symbol"][0], step) else self.send(400, b'{"code":-1121}')
        if "/data/spot/" in u.path:
            name = u.path.split("/")[-1].replace(".CHECKSUM", "")
            pair, tf, period = name[:-4].split("-", 2)
            step = c.STEP[tf]
            rows = [candle(t, step, period >= "2025") for t in listed(pair, step) if c.utc(t).startswith(period)]
            if not rows:
                return self.send(404, b"<Error>NoSuchKey</Error>")
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr(zipfile.ZipInfo(name[:-4] + ".csv"), "\n".join(",".join(map(str, r)) for r in rows))
            data = b.getvalue()
            return self.send(200, f"{hashlib.sha256(data).hexdigest()}  {name}".encode() if u.path.endswith("CHECKSUM") else data)
        data = [dict(id=n, cmc_rank=n, symbol=x, name=x, tags=[], quote=dict(USD=dict(price=11)))
                for n, x in enumerate(("BTC", "GONE", "NEVER"), 1)] if "listings" in u.path else []
        self.send(200, json.dumps(dict(status=dict(error_code=0, credit_count=1), data=data)).encode())


class Collection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.tmp = tempfile.TemporaryDirectory()
        c.RAW = Path(cls.tmp.name) / "raw"
        c.RAW.mkdir()
        collect.API = collect.CMC = base
        collect.ARCHIVE = base + "/data/spot"
        collect.ENV = Path(cls.tmp.name) / ".env"
        collect.ENV.write_text(f"CMC_PRO_API_KEY={KEY}\n")
        cls.printed = io.StringIO()
        with contextlib.redirect_stdout(cls.printed), ThreadPoolExecutor(8) as pool:
            collect.a4(pause=0)
            collect.a1(pool, "2023-11")
            collect.a3(pool)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    def test_nothing_failed(self):
        self.assertEqual(collect.FAILED, [])

    def test_key_is_sent_only_to_the_ranking_provider_and_never_stored(self):
        self.assertTrue(any(k == KEY for p, k in Fake.seen if "cryptocurrency" in p))
        self.assertFalse(any(k for p, k in Fake.seen if "cryptocurrency" not in p and "key/info" not in p))
        self.assertNotIn(KEY, self.printed.getvalue())
        for f in c.RAW.rglob("*"):
            if f.is_file():
                self.assertNotIn(KEY.encode(), f.read_bytes(), f.name)

    def test_second_run_requests_nothing(self):
        collect.DONE.clear()
        collect.load_done()
        before = len(Fake.seen)
        with contextlib.redirect_stdout(io.StringIO()):
            collect.a4(pause=0)
        self.assertEqual(len(Fake.seen), before)

    def test_review_keeps_a_pair_withdrawn_later_apart_from_one_never_listed(self):
        text, rows = analyze.a3()
        r = {x["symbol"]: x for x in rows}
        self.assertEqual(r["GONE"]["checks"]["volume"], "fail")              # 1,000 USDT a day, read from the archive
        self.assertEqual(r["GONE"]["checks"]["12 months"], "unverified")
        self.assertIn("no Binance USDT candles", r["NEVER"]["result"])
        self.assertNotIn("GONE", text)                                       # derived names stay out of the tracked file

    def test_coverage_table(self):
        real = analyze.v1_rows
        analyze.v1_rows = lambda s, tf: {t: {} for t in c.grid(c.ms("2017-08-17"), c.ms("2024-01-01"), c.STEP[tf])}
        try:
            text, rows = analyze.a1()
        finally:
            analyze.v1_rows = real
        by = {(r[0], r[1]): r for r in rows}
        self.assertEqual(by[("LUNA-old", "4h")][8], 1)                       # the invented hole, and only it
        self.assertEqual(sum(r[8] for r in rows if r[0] not in ("LUNA-old",)), 0)
        self.assertEqual(by[("BCHSV", "1d")][6], 158)                        # 2018-11-16 to 2019-04-22, both included
        self.assertIn("2020-12-21 16:00 | 2020-12-21 20:00 | 1 | 0 | 0 | only this pair", text)
        self.assertIn("| FTT-1 to FTT-2 | 1d | 2022-11-15 04:30 | 2023-09-22 08:00 | 310 | 0 |", text)

    def test_volume_table(self):
        real = analyze.v1_rows
        row = dict(open=10.0, high=12.0, low=8.0, close=11.0, volume=100.0)
        analyze.v1_rows = lambda s, tf: {t: row for t in c.grid(c.ms("2025-05-01"), c.ms("2025-07-01"), c.STEP[tf])}
        try:
            text, problems = analyze.a4()
            self.assertEqual(problems, [])                                   # microsecond archive rows match too
            self.assertIn("| Sum | 700 |  |  | 7,000.00 |", text)
            row["volume"] = 101.0
            self.assertEqual(len(analyze.a4()[1]), 7)                        # a V1 difference is reported
        finally:
            analyze.v1_rows = real


class Rules(unittest.TestCase):
    def test_grid_counts_partial_first_and_last_candle(self):
        g = c.grid(c.ms("2020-08-21 10:00"), c.ms("2020-08-22 00:40"), c.STEP["4h"])
        self.assertEqual([c.utc(t)[11:] for t in g], ["08:00", "12:00", "16:00", "20:00", "00:00"])

    def test_stop_on_a_boundary_adds_no_candle(self):
        self.assertEqual(len(c.grid(c.ms("2020-01-01"), c.ms("2020-01-02"), c.STEP["4h"])), 6)

    def asset(self, rank, symbol, tags=(), price=11):
        return dict(id=rank, cmc_rank=rank, symbol=symbol, name=symbol, tags=list(tags), quote=dict(USD=dict(price=price)))

    def week(self, quote, n=7):
        t0 = c.ms(c.REVIEW["first"])
        return {t0 + i * c.STEP["1d"]: dict(close=Decimal(11), quote=Decimal(quote)) for i in range(n)}

    def test_review(self):
        old, new = c.ms("2020-01-01"), c.ms("2025-06-01")
        data = {"BTC": (old, self.week(9e8)), "GOOD": (old, self.week(9e7)), "THIN": (old, self.week(1e7)), "YOUNG": (new, self.week(9e7)),
                "SHORT": (old, self.week(9e7, 6)), "OTHER": (old, self.week(9e7)), "EDGE": (old, self.week(51_000_000))}
        assets = [self.asset(1, "BTC"), self.asset(2, "USDX", ["stablecoin"]), self.asset(3, "WBTC", ["wrapped-tokens"]),
                  self.asset(4, "PAXG", ["tokenized-gold"]), self.asset(5, "NOPAIR"), self.asset(6, "GOOD"), self.asset(7, "THIN"),
                  self.asset(8, "YOUNG"), self.asset(9, "SHORT"), self.asset(10, "OTHER", price=500), self.asset(11, "EDGE")]
        rows, places = analyze.review(assets, lambda s: data.get(s, (None, {})))
        r = {x["symbol"]: x for x in rows}
        self.assertEqual(places, 6)
        for s in ("USDX", "WBTC", "PAXG", "NOPAIR"):
            self.assertIn("removed before counting", r[s]["result"])
        self.assertEqual((r["THIN"]["result"], r["YOUNG"]["result"]), ("excluded", "excluded"))
        self.assertEqual(r["GOOD"]["result"], "unverified")                  # spread and others have no evidence
        self.assertEqual(r["SHORT"]["checks"]["volume"], "unverified")       # a missing day is not filled
        self.assertEqual(r["OTHER"]["checks"]["same asset, price within 5%"], "unverified")
        self.assertTrue(r["EDGE"]["changes_at_95_105"])

    def test_ceiling_is_20_altcoins_and_excluded_places_are_not_refilled(self):
        assets = [self.asset(n, f"A{n}") for n in range(1, 31)]
        rows, places = analyze.review(assets, lambda s: (c.ms("2020-01-01"), self.week(1e7 if s == "A1" else 9e7)))
        self.assertEqual((places, len(rows), rows[0]["result"]), (20, 20, "excluded"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
