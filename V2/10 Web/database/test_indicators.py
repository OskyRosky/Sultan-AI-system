"""The technical measures of the web, indicators.sql, on a disposable server with the REAL public candles of the files. No signal, and never the owner's database: see disposable.py.

  python3 -B test_indicators.py [--files DIR]      writes ../../99 History/WEB_PHASES/07_TECHNICAL_ANALYSIS/SQL_TEST_RUN.txt
The measures are calculated by the code of Build, indicators.py, as it is. Here they are worked out again candle by candle, with plain Python and another way of doing it.
"""
import csv
import hashlib
import io
import math
import re
import sys
import tempfile
import time
import unittest
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2

import disposable as d

UTC, H = timezone.utc, timedelta(hours=1)
LENGTH = {"4h": 4 * H, "1d": 24 * H}
FILES = Path(sys.argv[sys.argv.index("--files") + 1]) if "--files" in sys.argv else d.ROOT / "data/curated/v2_candles"
OUT = d.HISTORY / "WEB_PHASES/07_TECHNICAL_ANALYSIS/SQL_TEST_RUN.txt"
NAMES = ["sma_20", "sma_50", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14", "close_vs_high_52w"]
COLUMNS = ["pair", "market", "timeframe", "open_time", "earlier", "formulas", *NAMES]
SIGN = "web.price_indicators(text, text, timestamptz, integer)"
YEAR = {"4h": 2190, "1d": 365}
S = {}


def measures(rows, year):
    """[(high, low, close)] of a series, in order, to the nine measures of each candle. What indicators.py says, written again from its words and without its library."""
    out, closes, ranges, highs, k = [], deque(maxlen=50), deque(maxlen=14), deque(), {n: 2 / (n + 1) for n in (9, 12, 20, 26, 50)}
    e, signal, gain, loss, before = {}, None, None, None, None
    for i, (h, l, c) in enumerate(rows):
        closes.append(c)
        ranges.append(h - l if before is None else max(h - l, abs(h - before), abs(l - before)))      # the first one has no close before
        for n in (12, 20, 26, 50):
            e[n] = c if i == 0 else e[n] + k[n] * (c - e[n])                # it begins with the first close, and not with a mean
        line = e[12] - e[26]
        signal = line if i == 0 else signal + k[9] * (line - signal)
        if before is not None:
            up, down = max(c - before, 0.0), max(before - c, 0.0)
            gain, loss = (up, down) if gain is None else (gain + (up - gain) / 14, loss + (down - loss) / 14)      # it begins with the first change
        while highs and highs[-1][1] <= h:
            highs.pop()
        highs.append((i, h))
        if highs[0][0] <= i - year:
            highs.popleft()
        last = list(closes)
        rsi = None if i < 14 else 0.0 if gain == 0 else 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)
        out.append((math.fsum(last[-20:]) / 20 if i >= 19 else None, math.fsum(last) / 50 if i >= 49 else None, e[20], e[50], rsi, line if i >= 26 else None, signal if i >= 34 else None,
                    math.fsum(ranges) / 14 if i >= 13 else None, c / highs[0][1] if i >= year - 1 else None))
        before = c
    return out


def near(a, b, size):
    """Two values of one measure. `size`: what it is compared with, the price for those that can be near zero."""
    return (a is None) == (b is None) and (a is None or abs(a - b) <= 1e-9 * size)


class Measures(unittest.TestCase):
    def setUp(self):
        """One database for all: what a test changes is undone at its end."""
        self.db = S["connect"]("ready", autocommit=False)
        self.q = self.db.cursor()
        self.addCleanup(lambda: (self.db.rollback(), self.db.close()))

    def web(self, sql, args=()):
        """As the user of the web, inside of the same change."""
        self.q.execute("SET LOCAL ROLE sultan_web")
        try:
            self.q.execute(sql, args)
            return [c.name for c in self.q.description], self.q.fetchall()
        finally:
            self.q.execute("RESET ROLE")

    def ask(self, pair, tf, before=None, count=1000):
        names, got = self.web("SELECT * FROM web.price_indicators(%s, %s, %s, %s)", (pair, tf, before, count))
        return [dict(zip(names, r)) for r in got]

    def whole(self, pair, tf):
        got, before = [], None
        while True:
            page = self.ask(pair, tf, before)
            got = page + got
            if not page[0]["earlier"]:
                return got
            before = page[0]["open_time"]

    def test_the_58_series_whole(self):
        """What the web receives = the table of Build, to the last bit = another calculation, for every candle. And its pages are those of the candles."""
        total, given, worst = 0, dict.fromkeys(NAMES, 0), 0.0
        for pair, market in S["assets"]:
            for tf in LENGTH:
                got = self.whole(pair, tf)
                self.q.execute(f"SELECT c.open_time, c.high::float8, c.low::float8, c.close::float8, {', '.join('i.' + n for n in NAMES)} FROM market.candles c JOIN market.indicators i USING (pair, market, timeframe, open_time) "
                               "WHERE (c.pair, c.market, c.timeframe) = (%s, %s, %s) ORDER BY 1", (pair, market, tf))
                table = self.q.fetchall()
                self.assertEqual([(r["open_time"], *(r[n] for n in NAMES)) for r in got] == [(r[0], *r[4:]) for r in table], True, f"{pair} {tf}")
                self.assertEqual({(r["pair"], r["market"], r["timeframe"], r["formulas"]) for r in got}, {(pair, market, tf, 1)})
                mine = measures([r[1:4] for r in table], YEAR[tf])
                for r, m in zip(table, mine):
                    for n, a, b in zip(NAMES, r[4:], m):
                        size = r[3] if n.startswith(("sma", "ema", "macd", "atr")) else 100 if n == "rsi_14" else 1
                        if not near(a, b, size):
                            self.fail(f"{pair} {tf} {r[0]} {n}: {a} and {b}")
                        if a is not None:
                            given[n] += 1
                            worst = max(worst, abs(a - b) / size)
                total += len(got)
        print(f"      {total:,} candles, {sum(given.values()):,} values: the same ones as the table, and another calculation at {worst:.0e} at most", file=sys.stderr)
        print("      " + ", ".join(f"{n} {v:,}" for n, v in given.items()), file=sys.stderr)
        self.assertEqual(total, S["candles"])

    def test_it_begins_when_there_is_enough_history(self):
        for pair, tf in (("BTCUSDT", "4h"), ("TAOUSDT", "1d"), ("XMRUSDT", "4h")):
            got = self.whole(pair, tf)
            first = {n: next(i for i, r in enumerate(got) if r[n] is not None) for n in NAMES}
            self.assertEqual(first, dict(sma_20=19, sma_50=49, ema_20=0, ema_50=0, rsi_14=14, macd=26, macd_signal=34, atr_14=13, close_vs_high_52w=YEAR[tf] - 1))
            self.assertTrue(all(r[n] is not None for n in NAMES for r in got[first[n]:]))

    def test_the_same_pages_as_the_candles(self):
        """The two functions, with the same arguments: the same candles, and the same word about the earlier ones. With gaps too."""
        gap = datetime(2018, 2, 9, 12, tzinfo=UTC)
        for pair, tf, before, count in (("BTCUSDT", "4h", None, 1000), ("BTCUSDT", "4h", gap, 7), ("BTCUSDT", "4h", gap, 1000), ("BTCUSDT", "4h", datetime(2017, 8, 18, tzinfo=UTC), 1000), ("XMRUSDT", "1d", None, 1), ("TAOUSDT", "1d", None, 1000)):
            _, a = self.web("SELECT pair, market, timeframe, open_time, earlier FROM web.price_candles(%s, %s, %s, %s)", (pair, tf, before, count))
            self.assertEqual([(r["pair"], r["market"], r["timeframe"], r["open_time"], r["earlier"]) for r in self.ask(pair, tf, before, count)], a)

    def test_a_later_candle_changes_none(self):
        """No look-ahead: the series is cut at five moments and calculated again by Build. What there was of each candle is what there is with all of them."""
        for pair, tf in (("ETHUSDT", "1d"), ("SOLUSDT", "4h")):
            all_, n = self.whole(pair, tf), 0
            self.q.execute("SELECT open::float8, high::float8, low::float8, close::float8, volume_base::float8 FROM market.candles WHERE pair = %s AND timeframe = %s ORDER BY open_time", (pair, tf))
            rows = self.q.fetchall()
            pd = S["module"].pd
            for cut in (60, 400, len(rows) // 2, len(rows) - 2, len(rows) - 1):
                x = S["module"].calculate(pd.DataFrame(rows[:cut], columns=["open", "high", "low", "close", "volume"]), tf)
                for i in range(cut):
                    for name in NAMES:
                        v = float(x[name].iloc[i])
                        self.assertEqual(None if v != v else v, all_[i][name], (pair, tf, cut, i, name))
                        n += 1
            print(f"      {pair} {tf}: {n:,} values, the same ones without the candles that came after", file=sys.stderr)

    def test_what_is_not_confirmed_has_none(self):
        last = "open_time = (SELECT max(open_time) FROM market.candles WHERE pair = 'BTCUSDT' AND timeframe = '4h')"
        whole = self.ask("BTCUSDT", "4h", None, 3)
        for change in ("confirmed_at = NULL", "disputed_at = now()"):
            self.q.execute(f"UPDATE market.candles SET {change} WHERE pair = 'BTCUSDT' AND timeframe = '4h' AND {last}")
            got = self.ask("BTCUSDT", "4h", None, 3)
            self.assertEqual([r["open_time"] for r in got], [r["open_time"] for r in whole])      # the candle is there
            self.assertEqual({got[2][n] for n in [*NAMES, "formulas"]}, {None})
        self.assertEqual(len(self.ask("ETHUSDT", "4h", None, 3)), 3)
        self.assertNotIn(None, self.ask("ETHUSDT", "4h", None, 1)[0].values())                     # and the other series go on

    def test_a_correction_leaves_it_empty_until_build_calculates(self):
        """An old candle is corrected: what was calculated with it is not true any more, in the whole series, and nothing of before is given."""
        self.q.execute("UPDATE market.candles SET close = close * 1.01, saved_at = clock_timestamp() + interval '1 day' WHERE pair = 'LTCUSDT' AND timeframe = '1d' AND open_time = '2024-03-01 00:00+00'")
        self.assertEqual(self.q.rowcount, 1)
        self.assertEqual({r[n] for r in self.ask("LTCUSDT", "1d") for n in [*NAMES, "formulas"]}, {None})
        self.assertNotIn(None, self.ask("LTCUSDT", "4h", None, 1)[0].values())

    def test_other_formulas_give_nothing(self):
        self.q.execute("UPDATE market.indicators SET formulas = 2 WHERE pair = 'ADAUSDT'")
        self.assertEqual({r[n] for tf in LENGTH for r in self.ask("ADAUSDT", tf) for n in [*NAMES, "formulas"]}, {None})
        self.assertEqual(S["module"].FORMULAS, 1, "Build has changed its formulas: this function, its explanations and its tests have to be reviewed")

    def test_spot_and_perpetual_are_never_joined(self):
        """Another market of the same asset, with its own indicators: it is not given, nor mixed."""
        before = self.ask("XMRUSDT", "1d")
        self.q.execute("INSERT INTO market.assets (pair, market, active) VALUES ('XMRUSDT', 'spot', FALSE)")
        self.q.execute("CREATE TEMP TABLE k ON COMMIT DROP AS SELECT * FROM market.candles WHERE pair = 'XMRUSDT' AND timeframe = '1d'; UPDATE k SET market = 'spot', close = low; INSERT INTO market.candles SELECT * FROM k")
        self.q.execute("CREATE TEMP TABLE m ON COMMIT DROP AS SELECT * FROM market.indicators WHERE pair = 'XMRUSDT' AND timeframe = '1d'; UPDATE m SET market = 'spot', sma_20 = 1, rsi_14 = 1; INSERT INTO market.indicators SELECT * FROM m")
        self.q.execute("INSERT INTO market.calculations SELECT pair, 'spot', timeframe, result, through, now() + interval '1 day', formulas FROM market.calculations WHERE pair = 'XMRUSDT' AND timeframe = '1d' AND result = 'indicators'")
        self.assertEqual(self.ask("XMRUSDT", "1d"), before)
        self.assertEqual({r["market"] for r in before}, {"perpetual"})

    def test_questions_that_are_not_right(self):
        for x in ("'BTCUSDT', '4h', NULL, 1001", "'BTCUSDT', '4h', NULL, 0", "'BTCUSDT', '4h', NULL, -1", "'BTCUSDT', '4h', NULL, NULL", "'BTCUSDT', '5h'", "'NOTHING', '4h'", "NULL, NULL", "'BTCUSDT', '4h', '2010-01-01'", "'BTCUSDT'' OR TRUE --', '4h'"):
            self.assertEqual(self.web(f"SELECT * FROM web.price_indicators({x})")[1], [], x)
        self.q.execute("UPDATE market.assets SET active = FALSE WHERE pair = 'TWTUSDT'")
        self.assertEqual(self.ask("TWTUSDT", "4h"), [])

    def test_permissions(self):
        q = S["connect"]("ready", "sultan_web").cursor()
        q.execute("SET default_transaction_read_only = off")
        for sql in ("SELECT 1 FROM market.indicators", "SELECT 1 FROM market.indicators_final", "SELECT 1 FROM market.structure", "SELECT 1 FROM market.calculations", "UPDATE market.indicators SET rsi_14 = 1", "DELETE FROM market.indicators",
                    "DROP FUNCTION web.price_indicators(text, text, timestamptz, integer)", "ALTER FUNCTION web.price_indicators(text, text, timestamptz, integer) VOLATILE", "SET ROLE sultan_web_owner"):
            with self.assertRaises(psycopg2.Error) as e:
                q.execute(sql)
            self.assertEqual(e.exception.pgcode, "42501", sql)
        self.q.execute("CREATE ROLE nobody_else NOLOGIN; GRANT USAGE ON SCHEMA web TO nobody_else")
        self.q.execute("SELECT p.prosecdef, p.proowner::regrole::text, p.proconfig, p.provolatile, has_function_privilege('sultan_web', p.oid, 'EXECUTE'), has_function_privilege('nobody_else', p.oid, 'EXECUTE') FROM pg_proc p WHERE p.oid = %s::regprocedure", (SIGN,))
        self.assertEqual(self.q.fetchone(), (True, "sultan_web_owner", ["search_path=pg_catalog, pg_temp", "jit=off"], "s", True, False))
        q.connection.close()

    def test_it_adds_one_function_and_nothing_else(self):
        """Everything in the database before and after, and after the way back: tables, views, functions, triggers and permissions."""
        self.assertEqual(S["after"] - S["before"], S["only"])
        self.assertEqual(S["before"] - S["after"], set())
        self.assertEqual(S["back"], S["before"])
        self.assertEqual({x[1] for x in S["only"]}, {"price_indicators"})

    def test_nothing_of_a_signal(self):
        """Neither in what it gives nor in what it reads."""
        names, _ = self.web("SELECT * FROM web.price_indicators('BTCUSDT', '4h', NULL, 1)")
        self.assertEqual(names, COLUMNS)
        self.q.execute("SELECT prosrc FROM pg_proc WHERE oid = %s::regprocedure", (SIGN,))
        code = re.sub(r"--.*", "", self.q.fetchone()[0])
        self.assertEqual(re.findall(r"(?i)pivot|zone|signal(?!\b)|structure|condition|volume|reaction|support|resistance", code.replace("macd_signal", "")), [])
        self.assertEqual(set(re.findall(r"market\.(\w+)", code)) - {"market"}, {"candles", "assets", "indicators_final"})

    def test_the_prices_do_not_change(self):
        """The four functions of before answer the same with this one installed, and the schema of the daily job runs over it."""
        for c, was in S["answers"].items():
            self.assertEqual(self.web(f"SELECT * FROM {c}")[1], was, c)
        before = self.ask("BTCUSDT", "4h", None, 50)
        self.q.execute((S["engine"] / "schema.sql").read_text())
        self.assertEqual(self.ask("BTCUSDT", "4h", None, 50), before)

    def test_time(self):
        for what in ("'BTCUSDT', '4h', NULL, 1000", "'BTCUSDT', '4h', '2018-06-01', 1000", "'XMRUSDT', '1d', NULL, 1"):
            t = time.time()
            self.web(f"SELECT * FROM web.price_indicators({what})")
            took = time.time() - t
            self.assertLess(took, .3)
            print(f"      web.price_indicators({what}): {took:.3f} s", file=sys.stderr)


def everything(q):
    """What there is in the database, and who can do what with it. Functions with the fingerprint of their text."""
    out = set()
    for sql in ("SELECT 'function', p.proname, pg_get_function_identity_arguments(p.oid), md5(p.prosrc), p.proowner::regrole::text, p.proacl::text FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname IN ('web', 'market', 'public')",
                "SELECT c.relkind::text, c.relname, c.relowner::regrole::text, c.relacl::text, (SELECT string_agg(attname || COALESCE(attacl::text, ''), ',' ORDER BY attnum) FROM pg_attribute WHERE attrelid = c.oid AND attnum > 0) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname IN ('web', 'market', 'public')",
                "SELECT 'schema', nspname, nspowner::regrole::text, nspacl::text FROM pg_namespace WHERE nspname !~ '^pg_(toast|temp)'", "SELECT 'role', rolname, rolsuper, rolcreatedb, rolcanlogin, rolconfig::text FROM pg_roles",
                "SELECT 'trigger', tgname, tgrelid::regclass::text FROM pg_trigger WHERE NOT tgisinternal", "SELECT 'member', roleid::regrole::text, member::regrole::text FROM pg_auth_members"):
        q.execute(sql)
        out |= set(q.fetchall())
    return out


def main():
    with d.server() as connect, tempfile.TemporaryDirectory() as folder:
        S["connect"], S["engine"] = connect, d.engine_copy(folder, False)
        engine = d.Engine(S["engine"])
        S["module"], S["assets"] = engine.indicators, engine.assets
        connect().cursor().execute("CREATE DATABASE ready")
        db = connect("ready", autocommit=False)
        engine.market.CSV = FILES
        engine.market.create(db)
        S["candles"] = engine.market.load(db, job="update")[0]                # the loader of the daily job, on a copy
        last = 0
        for p, _ in S["assets"]:
            with open(FILES / f"{p}_4h.csv", newline="") as f:
                last = max(last, datetime.strptime(list(csv.reader(f))[-1][0], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp())
        at = datetime.fromtimestamp(last, UTC) + 4 * H + timedelta(minutes=15)
        db.autocommit = True
        q = db.cursor()
        q.execute("UPDATE market.candles SET confirmed_at = %s; UPDATE market.runs SET started_at = %s, finished_at = %s", (at, at - timedelta(minutes=9), at - timedelta(minutes=5)))
        q.execute("VACUUM ANALYZE")
        db.autocommit = False
        written = engine.indicators.update(db)                                # the code of Build, as it is
        left = engine.indicators.missing(db)
        db.commit()
        db.autocommit = True
        for n in ("roles.sql", "prices.sql"):
            q.execute((d.HERE / n).read_text(encoding="utf-8"))
        d.set_clock(q, at)
        q.execute("VACUUM ANALYZE")
        S["answers"] = {}
        for c in ("web.price_status()", "web.prices()", "web.price_coverage()", "web.price_candles('BTCUSDT', '4h')", "web.price_candles('XMRUSDT', '1d', NULL, 1000)"):
            q.execute(f"SELECT * FROM {c}")
            S["answers"][c] = q.fetchall()
        S["before"] = everything(q)
        new = (d.HERE / "indicators.sql").read_text(encoding="utf-8")
        q.execute(new)
        S["after"] = everything(q)
        S["only"] = {x for x in S["after"] if x[1] == "price_indicators"}
        q.execute((d.HERE / "indicators_remove.sql").read_text(encoding="utf-8"))
        S["back"] = everything(q)
        q.execute(new)
        q.execute(new)                                                        # twice: it can be repeated
        db.close()
        text = sys.stderr = io.StringIO()
        try:
            r = unittest.TextTestRunner(stream=text, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Measures))
        finally:
            sys.stderr = sys.__stderr__
        good = r.wasSuccessful() and not left and written == S["candles"]
        line = f"{'OK' if good else 'FAILED'}  {r.testsRun} tests, {len(r.skipped)} skipped, {len(r.failures) + len(r.errors)} failed. Measures calculated by Build: {written:,} of {S['candles']:,} candles"
        files = [d.HERE / n for n in ("indicators.sql", "indicators_remove.sql", "roles.sql", "prices.sql", "test_indicators.py", "disposable.py")] + [d.ENGINE / "market" / n for n in ("schema.sql", "indicators.py", "derived.py", "load_market.py")]
        data = hashlib.sha256("".join(f"{p.name} {hashlib.sha256(p.read_bytes()).hexdigest()}\n" for p in sorted(FILES.glob("*.csv"))).encode()).hexdigest()
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join([f"Technical measures for the web. Raw output of V2/10 Web/database/test_indicators.py, {datetime.now(UTC):%Y-%m-%d %H:%M} UTC. Disposable server, real public candles of Binance, no signal.", f"{connect.version}. Last candle: {at - 4 * H - timedelta(minutes=15):%Y-%m-%d %H:%M} UTC.",
                                  line, "", "Fingerprints:"] + [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(d.ROOT)}" for p in files] + [f"{data}  the 58 files of candles, together"]) + "\n\n" + text.getvalue().replace(str(d.ROOT), "<repository>").rstrip() + "\n", encoding="utf-8")
        print(line)
        if not good:
            print(left, text.getvalue()[-6000:])
        return int(not good)


if __name__ == "__main__":
    sys.exit(main())
