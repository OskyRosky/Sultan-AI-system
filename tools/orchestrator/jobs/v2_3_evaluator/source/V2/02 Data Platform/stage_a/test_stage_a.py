"""Stage A tools against SYNTHETIC data. No provider, no real key, nothing written to the repository.

  python3 -B "V2/02 Data Platform/stage_a/test_stage_a.py"

`Transport` needs a local server on 127.0.0.1 and curl; if the environment forbids it, those
cases are reported as skipped. Every other case replaces the download function and needs no socket.
"""
import contextlib
import hashlib
import io
import json
import tempfile
import threading
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

import analyze
import collect
import common as c

KEY = "synthetic-key-0000"
HOLE = c.ms("2020-12-21 16:00")                       # invented one-candle hole in LUNA 4h
DAY = c.STEP["1d"]
CUT = c.ms(c.REVIEW["last"]) + DAY


def candle(t, step, micro=False):
    k = 1000 if micro else 1
    return [t * k, "10", "12", "8", "11", "100", (t + step) * k - 1, "1000", 5, "1", "1", "0"]


def opens(pair, step):
    out = []
    for i in c.INTERVALS:
        if i["pair"] == pair:
            out += c.grid(c.ms(i["listed"]), c.ms(i["end"] or i["last"]), step)
    if pair == "GONEUSDT":
        out = c.grid(c.ms("2024-01-01"), c.ms("2026-01-20"), step)
    if pair == "BTCUSDT":
        out = c.grid(c.ms("2025-05-01"), c.ms("2025-07-01"), step)
    return [t for t in out if not (pair == "LUNAUSDT" and step == c.STEP["4h"] and t == HOLE)]


def zipped(name, rows):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(zipfile.ZipInfo(name[:-4] + ".csv"), "\n".join(",".join(map(str, r)) for r in rows))
    return b.getvalue()


def asset(rank, symbol, tags=("layer-1",), price=11, name=None):
    return dict(id=rank, cmc_rank=rank, symbol=symbol, name=name or symbol, tags=list(tags),
                quote=dict(USD=dict(price=price)), last_updated="2026-01-04T23:59:00.000Z")


def cmc(code, message=None, data=None):
    return json.dumps(dict(status=dict(error_code=code, error_message=message, credit_count=1), data=data)).encode()


RANKING_BODY = cmc(0, data=[asset(1, "BTC", name="Bitcoin"), asset(2, "GONE"), asset(3, "NEVER")])


def provider(url):
    """Synthetic Binance and CoinMarketCap: (HTTP status, body)."""
    u, q = urlparse(url), parse_qs(urlparse(url).query)
    if u.path.endswith("/klines"):
        pair, step = q["symbol"][0], c.STEP[q["interval"][0]]
        if pair == "GONEUSDT" or not opens(pair, step):
            return 400, b'{"code":-1121,"msg":"Invalid symbol."}'
        lo, hi = int(q["startTime"][0]), int(q.get("endTime", [10 ** 15])[0])
        return 200, json.dumps([candle(t, step) for t in opens(pair, step) if lo <= t <= hi][:int(q["limit"][0])]).encode()
    if "/data/spot/" in u.path:
        name = u.path.split("/")[-1].replace(".CHECKSUM", "")
        pair, tf, period = name[:-4].split("-", 2)
        rows = [candle(t, c.STEP[tf], period >= "2025") for t in opens(pair, c.STEP[tf]) if c.utc(t).startswith(period)]
        if not rows:
            return 404, b"<Error><Code>NoSuchKey</Code></Error>"
        data = zipped(name, rows)
        return 200, f"{hashlib.sha256(data).hexdigest()}  {name}\n".encode() if u.path.endswith("CHECKSUM") else data
    if "listings/historical" in u.path:
        return 200, RANKING_BODY
    return 200, b'{"serverTime":1}'


class Offline(unittest.TestCase):
    """Temporary folder and a replaced download function. `answers` overrides the provider by URL fragment."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.answers, self.requests, self.screen = {}, [], io.StringIO()
        raw = Path(self.tmp.name) / "raw"
        raw.mkdir()
        env = Path(self.tmp.name) / ".env"
        env.write_text(f"CMC_PRO_API_KEY={KEY}\n")

        def fetch(url, path, key=None):
            self.requests.append((url, key))
            for part, answer in self.answers.items():
                if url.endswith(part) or part in url and not part.endswith(".zip"):
                    break
            else:
                answer = provider(url)
            if answer is None:                        # no connection, or a proxy that refuses it
                return 0, 56
            path.write_bytes(answer[1])
            return answer[0], 0
        self.patch(c, "RAW", raw)
        self.patch(collect, "ENV", env)
        self.patch(collect, "fetch", fetch)
        self.enterContext(contextlib.redirect_stdout(self.screen)) if hasattr(self, "enterContext") else self.redirect()
        self.restart()

    def redirect(self):
        r = contextlib.redirect_stdout(self.screen)
        r.__enter__()
        self.addCleanup(r.__exit__, None, None, None)

    def patch(self, target, name, value):
        p = mock.patch.object(target, name, value)
        p.start()
        self.addCleanup(p.stop)

    def restart(self):
        """What a new process would know."""
        collect.FAILED.clear()
        collect.load_done()

    def v1(self, row, start, stop):
        self.patch(analyze, "v1_rows", lambda s, tf: {t: row for t in c.grid(c.ms(start), c.ms(stop), c.STEP[tf])})


ZIP = "BCHSVUSDT-1d-2019-01.zip"


class ArchiveIntegrity(Offline):
    def fetch_month(self):
        return collect.archive("BCHSVUSDT", "1d", "2019-01")

    def count(self, kind="monthly"):
        return len(analyze.archive_rows("BCHSVUSDT", "1d", c.read_log(), kind)[0])

    def state(self):
        return analyze.archive_rows("BCHSVUSDT", "1d", c.read_log())[2]

    def good(self):
        return provider("x/data/spot/monthly/klines/BCHSVUSDT/1d/" + ZIP)[1]

    def test_valid_checksum(self):
        self.assertIsNotNone(self.fetch_month())
        self.assertEqual((self.count(), collect.FAILED), (31, []))

    def test_missing_checksum(self):
        for answer in ((404, b"<Error><Code>NoSuchKey</Code></Error>"), (500, b""), None):
            with self.subTest(answer=answer):
                self.answers = {ZIP + ".CHECKSUM": answer}
                self.restart()
                self.assertIsNone(self.fetch_month())
                self.assertEqual((self.count(), self.state()[ZIP]), (0, "published checksum missing"))
                self.assertTrue(collect.FAILED)

    def test_mismatch_and_wrong_name(self):
        sha = hashlib.sha256(self.good()).hexdigest()
        for body, why in ((f"{'0' * 64}  {ZIP}", "checksum mismatch"), (f"{sha}  OTHER.zip", "published checksum unreadable"),
                          ("<html>blocked</html>", "published checksum unreadable")):
            with self.subTest(why=why):
                self.answers = {ZIP + ".CHECKSUM": (200, body.encode())}
                self.restart()
                self.assertIsNone(self.fetch_month())
                self.assertEqual((self.count(), self.state()[ZIP]), (0, why))

    def test_analysis_alone_rejects_files_already_present(self):
        folder = c.RAW / "archive" / "monthly" / "BCHSVUSDT" / "1d"
        folder.mkdir(parents=True)
        (folder / ZIP).write_bytes(self.good())                              # readable, but from nowhere
        self.assertEqual(self.count(), 0)
        (folder / (ZIP + ".CHECKSUM")).write_text(f"{hashlib.sha256(self.good()).hexdigest()}  {ZIP}")
        self.assertEqual((self.count(), self.state()[ZIP]), (0, "no valid download record"))   # a local fingerprint is not enough
        self.restart()
        self.fetch_month()
        self.assertEqual(self.count(), 31)
        (folder / ZIP).write_bytes(self.good()[:-9] + b"corrupted")          # changed after a good download
        self.assertEqual(self.count(), 0)

    def test_bad_zip_recovers_on_the_next_run_and_counts_once(self):
        self.answers = {ZIP: (200, b"PK damaged")}
        self.assertIsNone(self.fetch_month())
        self.assertEqual(self.count(), 0)
        self.answers = {}
        self.restart()
        self.assertIsNotNone(self.fetch_month())
        self.assertEqual((self.count(), len(self.state())), (31, 1))
        kept = list((c.RAW / "archive" / "_rejected").rglob("*.zip.*"))
        self.assertIn(b"PK damaged", [p.read_bytes() for p in kept])
        events = [json.loads(x) for x in (c.RAW / "manifest.jsonl").read_text().splitlines()]
        self.assertTrue(any(e.get("event") == "set aside" and e["reason"] == "checksum mismatch" for e in events))
        before = len(self.requests)
        self.restart()
        self.fetch_month()
        self.assertEqual(len(self.requests), before)                         # a verified file is not requested again

    def test_bad_checksum_recovers_on_the_next_run(self):
        self.answers = {ZIP + ".CHECKSUM": (200, f"{'0' * 64}  {ZIP}".encode())}
        self.fetch_month()
        self.answers = {}
        self.restart()
        self.fetch_month()
        self.assertEqual((self.count(), len(self.state()), collect.FAILED), (31, 1, []))

    def test_daily_files_follow_the_same_rule(self):
        name = "BCHSVUSDT-1d-2019-01-05.zip"
        self.answers = {name + ".CHECKSUM": (200, f"{'0' * 64}  {name}".encode())}
        collect.archive("BCHSVUSDT", "1d", "2019-01-05", "daily")
        self.assertEqual(self.count("daily"), 0)
        self.answers = {}
        self.restart()
        collect.archive("BCHSVUSDT", "1d", "2019-01-05", "daily")
        self.assertEqual(self.count("daily"), 1)

    def test_only_the_archive_itself_can_say_not_published(self):
        self.answers = {ZIP: (404, b"<html>proxy page</html>")}
        self.fetch_month()
        self.assertTrue(collect.FAILED)
        self.restart()
        self.assertNotIn(f"archive/monthly/BCHSVUSDT/1d/{ZIP}", collect.DONE)
        self.answers = {}
        self.restart()
        collect.archive("BCHSVUSDT", "1d", "2018-01")
        self.assertEqual((self.state()["BCHSVUSDT-1d-2018-01.zip"], collect.FAILED), ("not published", []))


class Tables(Offline):
    def test_coverage(self):
        self.v1({}, "2017-08-17", "2026-12-20")
        with ThreadPoolExecutor(8) as pool:
            collect.a1(pool)
        self.assertEqual(collect.FAILED, [])
        text, rows = analyze.a1()
        by = {(r[0], r[1]): r for r in rows}
        self.assertEqual((by[("LUNA-old", "4h")][9], sum(r[9] for r in rows)), (1, 1))    # the invented hole, and only it
        self.assertEqual(by[("BCHSV", "1d")][7:9], [158, 158])
        self.assertIn("2020-12-21 16:00 | 2020-12-21 20:00 | 1 | verified | 0 | 0 | only this pair", text)
        self.assertIn("| FTT-1 to FTT-2 | 1d | 2022-11-15 04:30 | 2023-09-22 08:00 | 310 | 0 |", text)
        self.assertNotIn("INCOMPLETE", text)
        # one bad month, the last of a pair that still trades: it must not shorten what is expected
        expected = by[("FTT-2", "1d")][7]
        bad = c.RAW / "archive/monthly/FTTUSDT/1d/FTTUSDT-1d-2026-11.zip"
        bad.write_bytes(bad.read_bytes() + b"x")
        text, rows = analyze.a1()
        r = next(r for r in rows if r[:2] == ["FTT-2", "1d"])
        self.assertEqual((r[7], r[8]), (expected, expected - 30))
        self.assertIn("**INCOMPLETE: 1 monthly files are not evidence.**", text)
        self.assertIn("| FTT-2 | 1d | 2026-11 | no valid download record |", text)

    def test_volume(self):
        row = dict(open=10.0, high=12.0, low=8.0, close=11.0, volume=100.0)
        self.v1(row, "2025-05-01", "2025-07-01")
        collect.a4(pause=0)
        text, problems = analyze.a4()
        self.assertEqual(problems, [])                                       # microsecond archive rows match too
        self.assertIn("| Sum | 700 |  |  | 7,000.00 |", text)
        row["volume"] = 101.0
        self.assertEqual(len(analyze.a4()[1]), 7)                            # a V1 difference is reported
        row["volume"] = 100.0
        bad = c.RAW / "archive/monthly/BTCUSDT/1d/BTCUSDT-1d-2025-05.zip.CHECKSUM"
        bad.write_text(f"{'0' * 64}  BTCUSDT-1d-2025-05.zip")
        problems = analyze.a4()[1]
        self.assertEqual(sum("less than 60 seconds" in x for x in problems), 6)   # 26 to 31 May lose the archive's support

    def spaced(self, seconds, archive=True, second=None):
        """A4 evidence with the recorded request times set `seconds` apart."""
        self.v1(dict(open=10.0, high=12.0, low=8.0, close=11.0, volume=100.0), "2025-05-01", "2025-07-01")
        self.answers = {} if archive else {"/data/spot/": (404, b"<Error><Code>NoSuchKey</Code></Error>")}
        self.restart()
        collect.a4(pause=0)
        if second is not None:
            (c.RAW / "rest/a4_read2.json").write_text(json.dumps(second))
        start = datetime(2026, 12, 27, 15, 0, 0, tzinfo=timezone.utc)
        lines = [json.loads(x) for x in (c.RAW / "manifest.jsonl").read_text().splitlines()]
        for e in lines:
            if e["file"].startswith("rest/a4_read"):
                late = e["file"].endswith("read2.json")
                e["started"] = (start + timedelta(seconds=seconds * late)).isoformat(timespec="milliseconds")
                e["sha256"] = c.sha256(c.RAW / e["file"])
        (c.RAW / "manifest.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
        text, problems = analyze.a4()
        basis = [x.split(" | ")[-1].rstrip(" |") for x in text.splitlines() if x.startswith("| 2025-")]
        self.assertEqual(len(basis), 7)
        return set(basis), text, problems

    def test_reads_alone_need_60_recorded_seconds(self):
        for seconds, want, confirmed in ((0, "unverified: requests less than 60 seconds apart", 0),
                                         (59, "unverified: requests less than 60 seconds apart", 0), (60, "two reads", 7)):
            with self.subTest(seconds=seconds):
                basis, text, problems = self.spaced(seconds, archive=False)
                self.assertEqual((basis, sum("2025-0" in x and "zip" not in x for x in problems)), ({want}, 7 - confirmed))
                self.assertEqual(sum("not published, not used" in x for x in problems), 2)
                self.assertIn(f"**Confirmed: {confirmed} of 7.** The two requests started {seconds}.0 seconds apart", text)

    def test_archive_only_and_both(self):
        for seconds, want in ((0, "archive"), (59, "archive"), (60, "both")):
            with self.subTest(seconds=seconds):
                basis, text, problems = self.spaced(seconds)
                self.assertEqual((basis, problems), ({want}, []))
                self.assertIn(f"started {seconds}.0 seconds apart", text)

    def test_reads_that_differ(self):
        other = [candle(t, DAY) for t in c.grid(c.ms("2025-05-26"), c.ms("2025-06-02"), DAY)]
        for row in other:
            row[7] = "1001"
        self.assertEqual(self.spaced(60, archive=False, second=other)[0], {"unverified: the two reads differ"})
        first = {1: "a"}
        self.assertEqual(analyze.confirmation(1, first, {1: "a"}, {1: "b"}, 60, True), "unverified: differs from the archive")
        self.assertEqual(analyze.confirmation(1, first, {1: "b"}, {1: "a"}, 60, True), "archive")   # the archive settles it
        self.assertEqual(analyze.confirmation(1, first, {1: "a"}, {}, 60, False), "unverified: a request started before the close")
        self.assertEqual(analyze.confirmation(1, first, {}, {}, None, False), "unverified: no second read")


def dated(**k):
    return {"source": "https://example.org/notice", "dated": "2026-02-01", **k}


def pair(name, start="2020-01-01", end=None):
    return dated(pair=name, valid_from=start, valid_to=end)


def week(quote=9e7, days=7, close=11, trades=5):
    t0 = c.ms(c.REVIEW["first"])
    return {t0 + i * DAY: dict(close=Decimal(close), quote=Decimal(quote), trades=trades) for i in range(days)}


class Membership(unittest.TestCase):
    """24 clean altcoins, A1 to A24. Each case damages the evidence of some of them."""

    def run_review(self, assets=None, notes=None, candles=None):
        assets = assets or [asset(n, f"A{n}") for n in range(1, 25)]
        evidence = {str(a["id"]): {"pair": pair(a["symbol"] + "USDT")} for a in assets}
        for k, v in (notes or {}).items():
            evidence[k] = {**evidence.get(k, {}), **v}
            evidence[k] = {x: y for x, y in evidence[k].items() if y is not None}
        source = lambda p: (candles or {}).get(p, ("ok", week(), c.ms("2020-01-01")))
        rows, total = analyze.review(assets, evidence, source)
        return {r["symbol"]: r for r in rows}, total

    def test_clean_ranking(self):
        r, total = self.run_review()
        self.assertEqual((total["members"], total["fixed_positions"], len(r)), (20, list(range(1, 21)), 20))
        self.assertEqual(r["A1"]["eligibility"], "unverified")               # spread and others have no evidence

    def test_failed_and_empty_downloads_do_not_remove_a_candidate(self):
        for state in ("failed: HTTP 0, curl 56", "empty", "ticker unknown"):
            with self.subTest(state=state):
                r, total = self.run_review(candles={"A5USDT": (state, {}, None)})
                self.assertEqual((r["A5"]["counting"], r["A5"]["membership"]), ("uncertain", "uncertain"))
                self.assertEqual(total["fixed_positions"], [1, 2, 3, 4])     # before the doubt nothing moves
                self.assertEqual(r["A20"]["membership"], "in")               # 20th if A5 counts, 19th if not: inside both ways
                self.assertEqual((r["A21"]["membership"], r["A21"]["position"]), ("uncertain", (20, 21)))
                self.assertNotIn("A22", r)
                self.assertEqual((total["members"], total["uncertain_members"], total["open_places"]), (19, 2, 1))

    def test_unknown_ticker_without_dated_evidence_is_not_absence(self):
        r, _ = self.run_review(notes={"5": {"pair": None}}, candles={"A5USDT": ("ticker unknown", {}, None)})
        self.assertEqual(r["A5"]["counting"], "uncertain")                   # it may trade under another ticker, as BCHSV did

    OLD = pair("A5USDT", start="2019-12-20", end="2023-06-01")               # a listing that ended in 2023

    def test_old_interval_alone_leaves_the_later_status_open(self):
        for state in (("ok", week(), c.ms("2019-12-20")), ("ticker unknown", {}, None), ("empty", {}, None)):
            with self.subTest(state=state[0]):
                r, total = self.run_review(notes={"5": {"pair": self.OLD}}, candles={"A5USDT": state})
                self.assertEqual((r["A5"]["pair_state"], r["A5"]["counting"]), ("unverified", "uncertain"))
                self.assertIn("later status not established", r["A5"]["why"][1])
                self.assertEqual((r["A20"]["membership"], r["A21"]["membership"]), ("in", "uncertain"))
                self.assertEqual((total["members"], total["fixed_positions"]), (19, [1, 2, 3, 4]))

    def test_confirmed_relisting(self):
        r, total = self.run_review(notes={"5": {"pair": [self.OLD, pair("A5USDT", start="2023-09-22")]}})
        self.assertEqual((r["A5"]["pair_state"], r["A5"]["counting"], r["A5"]["position"]), ("present", "counted", (5, 5)))
        self.assertEqual((total["members"], "A21" in r), (20, False))
        self.assertEqual(r["A5"]["checks"]["12 months"], "pass")             # counted from 2023-09-22, not from 2019

    def test_confirmed_absence(self):
        for note in (pair(None), [self.OLD, pair(None, start="2023-06-01")]):
            with self.subTest(note=note):
                r, total = self.run_review(notes={"5": {"pair": note}})
                self.assertEqual((r["A5"]["pair_state"], r["A5"]["counting"]), ("absent", "not counted"))
                self.assertEqual((r["A21"]["membership"], total["fixed_positions"]), ("in", list(range(1, 21))))
        early = dict(pair(None), dated="2023-06-02")                         # said in 2023 that there was no pair
        r, _ = self.run_review(notes={"5": {"pair": [self.OLD, early]}})
        self.assertEqual(r["A5"]["counting"], "uncertain")

    def test_listing_status_at_the_20th_place(self):
        old = pair("A20USDT", start="2019-12-20", end="2023-06-01")
        cases = ((old, ("uncertain", (20, 20)), ("uncertain", (20, 21)), 19),
                 ([old, pair("A20USDT", start="2023-09-22")], ("in", (20, 20)), None, 20),
                 ([old, pair(None, start="2023-06-01")], ("out", None), ("in", (20, 20)), 20))
        for note, a20, a21, members in cases:
            with self.subTest(note=note):
                r, total = self.run_review(notes={"20": {"pair": note}})
                self.assertEqual((r["A20"]["membership"], r["A20"]["position"]), a20)
                self.assertEqual((r["A21"]["membership"], r["A21"]["position"]) if "A21" in r else None, a21)
                self.assertEqual((total["members"], total["fixed_positions"][:19]), (members, list(range(1, 20))))

    def test_sources_that_disagree_at_the_cut_off(self):
        r, _ = self.run_review(notes={"5": {"pair": [pair("A5USDT"), pair(None)]}})
        self.assertEqual(r["A5"]["counting"], "uncertain")

    def test_relisted_pair_restarts_its_history(self):
        r, _ = self.run_review(notes={"5": {"pair": pair("A5USDT", start="2025-09-22")}})
        self.assertEqual((r["A5"]["counting"], r["A5"]["checks"]["12 months"], r["A5"]["eligibility"]), ("counted", "fail", "excluded"))
        self.assertEqual(r["A20"]["position"], (20, 20))                     # it fails a filter and keeps its place

    def test_reused_ticker_with_a_similar_price(self):
        old = pair("A5USDT", end="2022-05-13")                               # the evidence is about the old project
        r, _ = self.run_review(notes={"5": {"pair": None}})
        self.assertEqual(r["A5"]["counting"], "uncertain")
        self.assertIn("similar price, not proof", r["A5"]["why"][1])
        self.assertEqual(r["A5"]["checks"]["volume"], "unverified")          # another project's volume is not used
        r, _ = self.run_review(notes={"5": {"pair": old}})
        self.assertEqual(r["A5"]["counting"], "uncertain")
        self.assertIn("similar price, not proof", r["A5"]["why"][1])
        r, _ = self.run_review(candles={"A5USDT": ("ok", week(close=500), c.ms("2020-01-01"))})
        self.assertEqual(r["A5"]["counting"], "uncertain")                   # a different price contradicts the evidence

    def test_missing_unknown_and_contradictory_classes(self):
        base = [asset(n, f"A{n}") for n in range(1, 25)]
        for tags, note, want in (((), None, "unverified"), (("new-label",), None, "unverified"), (("layer-1", "staked-thing"), None, "unverified"),
                                 ((), dated(value="crypto asset", valid_from="2020-01-01"), "crypto asset"), ((), dict(value="crypto asset"), "unverified"),
                                 (("stablecoin",), None, "stablecoin"), (("stablecoin",), dated(value="crypto asset", valid_from="2020-01-01"), "unverified")):
            with self.subTest(tags=tags, note=note):
                base[4] = asset(5, "A5", tags)
                r, _ = self.run_review(base, {"5": {"class": note}})
                self.assertEqual(r["A5"]["class"], want)
                self.assertEqual(r["A5"]["counting"], {"unverified": "uncertain", "stablecoin": "not counted"}.get(want, "counted"))

    def test_class_source_must_cover_the_cut_off(self):
        note = lambda **k: dict(value="crypto asset", source="https://example.org/class", **k)
        for n, want in ((note(dated="2026-12-01"), "unverified"),                                   # the audited case: later, no period
                        (note(dated="2026-12-01", valid_from="2026-03-01"), "unverified"),          # describes only what came later
                        (note(dated="2026-12-01", valid_from="2020-01-01"), "crypto asset"),        # later, states the period
                        (note(dated="2026-12-01", valid_from="2020-01-01", valid_to="2025-06-01"), "unverified"),
                        (note(dated="2025-06-01", valid_from="2020-01-01"), "unverified"),          # earlier, silent about January 2026
                        (note(dated="2025-06-01", valid_from="2020-01-01", valid_to="2026-06-01"), "crypto asset"),
                        (note(dated="2026-12-01", valid_from="someday"), "unverified")):
            with self.subTest(note=n):
                kind, why = analyze.classify(asset(5, "A5", ()), n, c.REVIEW["ranking"], CUT)
                self.assertEqual(kind, want)
                self.assertIn(f"published {n['dated']}, effective {n.get('valid_from', 'not stated')}", why)

    def test_tags_of_another_day_decide_nothing(self):
        for tags in (("stablecoin",), ("layer-1",)):
            late = dict(asset(5, "A5", tags), last_updated="2026-12-27T15:41:25.491Z")
            kind, why = analyze.classify(late, None, c.REVIEW["ranking"], CUT)
            self.assertEqual((kind, why), ("unverified", "tags are of 2026-12-27, not of the cut-off"))
        note = dated(value="stablecoin", valid_from="2020-01-01")
        self.assertEqual(analyze.classify(late, note, c.REVIEW["ranking"], CUT)[0], "stablecoin")   # a dated source still decides

    def test_doubt_at_the_20th_place(self):
        base = [asset(n, f"A{n}", () if n == 20 else ("layer-1",)) for n in range(1, 25)]
        r, total = self.run_review(base)
        self.assertEqual(total["fixed_positions"], list(range(1, 20)))
        self.assertEqual([s for s, x in r.items() if x["membership"] == "uncertain"], ["A20", "A21"])
        base = [asset(n, f"A{n}", () if n == 21 else ("layer-1",)) for n in range(1, 25)]
        self.assertEqual(self.run_review(base)[1]["members"], 20)            # a doubt after the 20th changes nothing

    def test_rank_missing_from_the_response(self):
        _, total = self.run_review([asset(n, f"A{n}") for n in range(1, 25) if n != 3])
        self.assertEqual((total["fixed_positions"], total["members"]), ([1, 2], 19))

    def test_short_ranking_leaves_places_open(self):
        self.assertEqual(self.run_review([asset(n, f"A{n}") for n in range(1, 11)])[1]["open_places"], 10)

    def test_filters_and_independent_failure(self):
        notice = lambda day: {"checks": {"delisting notice": dated(result="fail", dated=day)}}
        r, total = self.run_review(notes={"5": dict(notice("2025-12-20"), pair=None), "6": notice("2026-01-09")},
                                   candles={"A7USDT": ("ok", week(1e7), c.ms("2020-01-01")), "A8USDT": ("ok", {k: v for k, v in list(week().items())[1:]}, c.ms("2020-01-01")),
                                            "A9USDT": ("ok", week(51_000_000), c.ms("2020-01-01"))})
        self.assertEqual((r["A5"]["eligibility"], r["A5"]["counting"]), ("excluded", "uncertain"))   # fails for sure, place still unknown
        self.assertEqual(r["A6"]["checks"]["delisting notice"], "unverified")                         # published after the cut-off
        self.assertEqual((r["A7"]["eligibility"], r["A7"]["membership"]), ("excluded", "in"))
        self.assertEqual(r["A8"]["checks"]["volume"], "unverified")                                   # a missing day is not filled
        self.assertTrue(r["A9"]["changes_at_95_105"])

    def test_bitcoin_and_ether_take_no_place_and_impostors_do_not_pass(self):
        base = [asset(1, "BTC", name="Bitcoin"), asset(2, "ETH", (), name="Other Ether")] + [asset(n, f"A{n}") for n in range(3, 25)]
        r, _ = self.run_review(base, {"1": {"pair": None}, "2": {"pair": None}})
        self.assertEqual((r["BTC"]["counting"], r["ETH"]["counting"], r["A3"]["position"]), ("core", "uncertain", (1, 2)))


class ProposedRules(Membership):
    """P-A and P-B change only the second result. Everything in Membership must also hold with them off."""

    OLD_NOTICE = dict(pair="A5USDT", valid_from="2020-01-01", source="https://example.org/listing", dated="2020-01-01")

    def decide(self, note, unbroken=True, tags=("layer-1",), rule=True, added="2019-01-01", state=("ok", None)):
        a = dict(asset(5, "A5", tags), date_added=added)
        source = lambda p: (state[0], week() if state[0] == "ok" else {}, c.ms("2020-01-01"))
        proposed = dict(unbroken=lambda *x: unbroken) if rule else None
        rows, _ = analyze.review([a], {"5": note}, source, proposed)
        return next(r for r in rows if r["symbol"] == "A5")

    def test_unbroken_series_extends_a_listing_notice(self):
        self.assertEqual(self.decide({"pair": self.OLD_NOTICE})["pair_state"], "present")
        self.assertEqual(self.decide({"pair": self.OLD_NOTICE}, unbroken=False)["pair_state"], "unverified")
        self.assertEqual(self.decide({"pair": self.OLD_NOTICE}, rule=False)["pair_state"], "unverified")
        early = dict(self.OLD_NOTICE, dated="2019-12-30")                            # published before the opening
        self.assertEqual(self.decide({"pair": early})["pair_state"], "present")
        ended = dict(self.OLD_NOTICE, valid_to="2022-05-13", dated="2022-05-14")
        self.assertEqual(self.decide({"pair": ended})["pair_state"], "unverified")   # a known end is never bridged

    def test_every_known_interval_counts(self):
        def entry(start, end=None, dated=None, pair="A5USDT"):
            return dict(pair=pair, valid_from=start, valid_to=end, source="https://example.org/notice", dated=dated or end or start)
        first, withdrawn = self.OLD_NOTICE, entry("2020-01-01", "2023-05-01")
        for name, entries, expected in (
                ("listing and a later withdrawal, the auditor's case", [first, withdrawn], "unverified"),
                ("the same, in the other order", [withdrawn, first], "unverified"),
                ("withdrawn and listed again", [first, withdrawn, entry("2023-09-22")], "present"),
                ("withdrawn twice", [first, withdrawn, entry("2023-09-22"), entry("2023-09-22", "2024-06-01")], "unverified"),
                ("a period without pair", [first, entry("2024-01-01", pair=None)], "unverified"),
                ("moved to another pair, no end known", [first, entry("2024-01-01", pair="A5NEWUSDT")], "unverified"),
                ("moved, with the end of the old pair", [first, entry("2020-01-01", "2024-01-01"), entry("2024-01-01", pair="A5NEWUSDT")], "present"),
                ("withdrawn after the cut-off", [first, entry("2020-01-01", "2026-08-01")], "present"),
                ("an end that cannot be read", [first, dict(withdrawn, valid_to="May 2023")], "unverified")):
            with self.subTest(name):
                self.assertEqual(self.decide({"pair": entries})["pair_state"], expected)

    def test_a_silent_ticker_proves_no_absence(self):
        note = {"pair": dict(pair=None, ticker="A5USDT", source="https://example.org/not-listed", dated="2026-02-06")}
        self.assertEqual(self.decide(note, state=("ticker unknown", None))["pair_state"], "unverified")   # P-C, rejected
        note["pair"]["valid_from"] = "2025-06-01"                                    # the source itself covers the cut-off
        self.assertEqual(self.decide(note, state=("ticker unknown", None))["pair_state"], "absent")

    def test_class_by_design(self):
        note = {"class": dict(value="crypto asset", design=True, source="https://example.org/design", dated="2026-03-17", valid_from="2019-01-01",
                              valid_to=None)}
        strict = {"class": dict(note["class"], dated="2025-06-01")}                  # published too early to cover the cut-off by itself
        self.assertEqual(self.decide(strict, tags=())["class"], "crypto asset")
        self.assertEqual(self.decide(strict, tags=(), rule=False)["class"], "unverified")
        for since in (None, "2026-02-01", "2026-01-05", "soon"):                     # not stated, or later than the ranking
            self.assertEqual(self.decide({"class": dict(note["class"], valid_from=since)}, tags=())["class"], "unverified", since)
        note = strict
        self.assertEqual(self.decide(note, tags=())["class"], "crypto asset")
        self.assertEqual(self.decide(note, tags=(), added="2026-02-01")["class"], "unverified")   # did not exist yet
        self.assertEqual(self.decide(note, tags=(), added="")["class"], "unverified")
        self.assertEqual(self.decide(note, tags=(), rule=False)["class"], "unverified")
        plain = {"class": {k: v for k, v in note["class"].items() if k != "design"}}
        self.assertEqual(self.decide(plain, tags=())["class"], "unverified")


class PairHistory(Offline):
    def test_series_with_a_hole(self):
        (c.RAW / "derived").mkdir()
        notes = {"2": {"pair": dict(pair="FTTUSDT", valid_from="2023-09-22 08:00", source="s", dated="2023-09-21")}}
        (c.RAW / "derived" / "a3_evidence.json").write_text(json.dumps(notes))
        with ThreadPoolExecutor(2) as pool:
            collect.a3(pool)
        self.assertEqual(collect.FAILED, [])
        h = analyze.pair_history(c.read_log())
        self.assertTrue(h["unbroken"]("FTTUSDT", c.ms("2023-09-22 08:00"), CUT))
        self.assertFalse(h["unbroken"]("FTTUSDT", c.ms("2022-11-01"), CUT))          # the hole between its two listings
        self.assertFalse(h["unbroken"]("NEVERUSDT", c.ms("2023-09-22"), CUT))        # nothing downloaded
        page = c.RAW / "rest/a3/FTTUSDT_days_000.json"
        page.write_text(page.read_text() + " ")                                     # changed on disk
        self.assertFalse(analyze.pair_history(c.read_log())["unbroken"]("FTTUSDT", c.ms("2023-09-22 08:00"), CUT))


OUTCOMES = [  # name, answer, outcome
    ("proxy refuses the connection", None, "network or proxy failure"),
    ("generic 403 page", (403, b"<html>Forbidden</html>"), "access blocked, source unknown"),
    ("region block", (451, b"unavailable"), "access blocked, source unknown"),
    ("403 without a known code", (403, cmc(4999, "Forbidden")), "unclassified error"),
    ("plan code without its message", (403, cmc(1006)), "unclassified error"),
    ("invalid key", (401, cmc(1001, "This API Key is invalid.")), "invalid credentials"),
    ("disabled key", (403, cmc(1007, "This API Key has been disabled.")), "invalid credentials"),
    ("payment state", (402, cmc(1003, "Your API Key must be activated.")), "account or payment state"),
    ("rate limit", (429, cmc(1008, "Too many requests.")), "rate limit"),
    ("rate limit without a body", (429, b""), "rate limit"),
    ("server error", (503, b"<html>try later</html>"), "transient failure"),
    ("200 that is not JSON", (200, b"<html>login</html>"), "malformed response"),
    ("200 without ranks", (200, cmc(0, data=[{"symbol": "A"}])), "malformed response"),
    ("200 with repeated ranks", (200, cmc(0, data=[asset(1, "A"), asset(1, "B")])), "malformed response"),
    ("200 with no assets", (200, cmc(0, data=[])), "empty response"),
    ("bad request", (400, cmc(400, "\"date\" is invalid")), "unclassified error"),
    ("explicit plan message", (403, cmc(1006, "Your API Key subscription plan doesn't support this endpoint.")), "explicit plan restriction"),
]


class RankingAccess(Offline):
    def attempt(self):
        with ThreadPoolExecutor(2) as pool:
            collect.a3(pool)
        return analyze.a3()

    def asked(self):
        return [u for u, _ in self.requests if "coinmarketcap" in u]

    def test_each_failure_is_named_and_leaves_a3_open(self):
        for name, answer, want in OUTCOMES:
            with self.subTest(name):
                self.answers = {"listings/historical": answer}
                self.restart()
                text, outcome = self.attempt()
                self.assertEqual(outcome, want)
                self.assertIn("A3 stays open", text)
                self.assertEqual("states a plan limit" in text, want == "explicit plan restriction")
        self.assertEqual(len(self.asked()), len(OUTCOMES))                   # one request per run, never a silent retry

    def test_missing_key_requests_nothing(self):
        collect.ENV.write_text("CMC_PRO_API_KEY=\n")
        text, outcome = self.attempt()
        self.assertEqual((outcome, self.requests), ("missing credentials", []))
        self.assertIn("does not show a limit", text)

    def test_success_is_one_request_and_is_not_repeated(self):
        text, rows = self.attempt()
        self.assertEqual(len(self.asked()), 1)
        self.assertIn("/v1/cryptocurrency/listings/historical?date=2026-01-04&limit=100&convert=USD", self.asked()[0])
        self.restart()
        self.attempt()
        self.assertEqual(len(self.asked()), 1)
        self.assertEqual([k for u, k in self.requests if k and "coinmarketcap" not in u], [])
        for f in c.RAW.rglob("*"):
            self.assertFalse(f.is_file() and KEY.encode() in f.read_bytes(), f.name)
        self.assertNotIn(KEY, self.screen.getvalue())
        r = {x["symbol"]: x for x in rows}
        self.assertEqual((r["GONE"]["counting"], r["NEVER"]["counting"]), ("uncertain", "uncertain"))
        self.assertNotIn("GONE", text)                                       # ranked names stay out of the tracked file
        self.assertIn("unanswered", text)

    def test_pair_withdrawn_later_is_read_from_the_verified_archive(self):
        (c.RAW / "derived").mkdir()
        (c.RAW / "derived" / "a3_evidence.json").write_text(json.dumps({"2": {"pair": pair("GONEUSDT")}}))
        r = {x["symbol"]: x for x in self.attempt()[1]}
        self.assertEqual((r["GONE"]["counting"], r["GONE"]["checks"]["volume"], r["GONE"]["checks"]["12 months"]), ("counted", "fail", "unverified"))
        f = c.RAW / "archive/monthly/GONEUSDT/1d/GONEUSDT-1d-2026-01.zip"
        f.write_bytes(f.read_bytes() + b"x")
        r = {x["symbol"]: x for x in analyze.a3()[1]}
        self.assertEqual(r["GONE"]["counting"], "uncertain")                 # an unverified archive supports nothing

    def test_ranking_changed_on_disk_is_not_used(self):
        self.attempt()
        (c.RAW / collect.RANKING).write_bytes(RANKING_BODY + b" ")
        self.assertEqual(analyze.a3()[1], "malformed response")


class Transport(unittest.TestCase):
    """The real curl call, against a local synthetic server."""

    def test_download_with_curl(self):
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                seen.append((self.path, self.headers.get("X-CMC_PRO_API_KEY")))
                code, body = provider(self.path)
                self.send_response(code)
                self.end_headers()
                self.wfile.write(body)
        try:
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        except OSError as e:
            self.skipTest(f"the environment does not allow a local server: {e}")
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_port}"
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as screen, ThreadPoolExecutor(4) as pool, \
                mock.patch.object(c, "RAW", Path(t) / "raw"), mock.patch.object(collect, "ENV", Path(t) / ".env"), \
                mock.patch.multiple(collect, API=base, CMC=base, ARCHIVE=base + "/data/spot"), \
                mock.patch.object(c, "INTERVALS", [i for i in c.INTERVALS if i["id"] == "BCHSV"]), mock.patch.object(collect.time, "sleep"), \
                mock.patch.object(collect, "FAILED", []):
            (Path(t) / ".env").write_text(f"CMC_PRO_API_KEY={KEY}\n")
            self.assertEqual(collect.main(), False)
            self.assertEqual([len(analyze.archive_rows("BCHSVUSDT", tf, c.read_log())[0]) for tf in c.STEP], [943, 158])
            for f in c.RAW.rglob("*"):
                self.assertFalse(f.is_file() and KEY.encode() in f.read_bytes(), f.name)
            self.assertNotIn(KEY, screen.getvalue())
        self.assertEqual([p.split("?")[0] for p, k in seen if k], ["/v1/cryptocurrency/listings/historical"])


class Counting(unittest.TestCase):
    def test_disagreements_between_the_two_sources(self):
        row = dict(zip(c.FIELDS, [Decimal(x) for x in (10, 12, 8, 11, 100, 1000)] + [5]))
        live = {1: row, 2: dict(row, base=Decimal(110), quote=Decimal(1100), trades=6), 3: row}
        self.assertEqual(analyze.disagreements({1: row, 2: row}, live), [["1970-01-01 00:00", "base, quote, trades", 5, 6, "+10.00%", "+10.00%"]])

    def test_grid_counts_partial_first_and_last_candle(self):
        g = c.grid(c.ms("2020-08-21 10:00"), c.ms("2020-08-22 00:40"), c.STEP["4h"])
        self.assertEqual([c.utc(t)[11:] for t in g], ["08:00", "12:00", "16:00", "20:00", "00:00"])

    def test_stop_on_a_boundary_adds_no_candle(self):
        self.assertEqual(len(c.grid(c.ms("2020-01-01"), c.ms("2020-01-02"), c.STEP["4h"])), 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
