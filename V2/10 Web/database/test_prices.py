"""The public prices of the web, prices.sql, on a disposable server with the REAL candles of the files: public data of Binance, and no signal at all.

  python3 -B test_prices.py      writes ../../99 History/MARKET_DATA/PRICE_TEST_RUN.txt
Needs PostgreSQL 16, psycopg2, NumPy and pandas. It never connects to the owner's database: see disposable.py. The files are only read.
"""
import csv
import hashlib
import io
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2

import disposable as d

UTC, H = timezone.utc, timedelta(hours=1)
LENGTH = {"4h": 4 * H, "1d": 24 * H}
FILES = d.ROOT / "data/curated/v2_candles"
OUT = d.HISTORY / "MARKET_DATA/PRICE_TEST_RUN.txt"
CALLS = ("web.price_status()", "web.prices()", "web.price_coverage()", "web.price_candles('BTCUSDT', '4h')", "web.price_candles('XMRUSDT', '1d', NULL, 1000)")
S = {}


def rows(pair, tf):
    """The lines of the file, as text."""
    with open(FILES / f"{pair}_{tf}.csv", newline="") as f:
        return [tuple(r) for r in csv.reader(f)][1:]


def install(q, *names):
    for n in names:
        q.execute((d.HERE / n).read_text(encoding="utf-8"))


class Prices(unittest.TestCase):
    n = 0

    def base(self, template="ready"):
        """A copy of the database, as its administrator and as the user of the web."""
        Prices.n += 1
        name = f"t{Prices.n}"
        S["admin"].execute(f"CREATE DATABASE {name} TEMPLATE {template}")
        a, w = S["connect"](name), S["connect"](name, "sultan_web")
        self.addCleanup(S["admin"].execute, f"DROP DATABASE {name} WITH (FORCE)")      # each one is half a million candles
        return a.cursor(), w.cursor()

    def ask(self, q, what):
        q.execute(f"SELECT * FROM {what}")
        names = [c.name for c in q.description]
        return [dict(zip(names, r)) for r in q.fetchall()]

    def test_every_candle_digit_by_digit(self):
        """File = PostgreSQL = what the web receives, for the 58 series, page by page as the web asks for them."""
        _, w = self.base()
        total = gaps = 0
        for pair, market in S["assets"]:
            for tf, length in LENGTH.items():
                wanted, got, before, pages = rows(pair, tf), [], None, 0
                while True:
                    w.execute("SELECT * FROM web.price_candles(%s, %s, %s, 1000)", (pair, tf, before))
                    names, page = [c.name for c in w.description], w.fetchall()
                    page = [dict(zip(names, r)) for r in page]
                    got, pages = page + got, pages + 1
                    if not page[0]["earlier"]:
                        break
                    before = page[0]["open_time"]
                mine = [(f"{r['open_time'].astimezone(UTC):%Y-%m-%d %H:%M}", r["open"], r["high"], r["low"], r["close"], r["volume_base"], r["volume_usdt"], str(r["trades"])) for r in got]
                self.assertEqual(mine == wanted, True, f"{pair} {tf}")      # without writing twenty thousand lines
                self.assertEqual({(r["pair"], r["market"], r["timeframe"], r["confirmation"], r["close_time"] - r["open_time"]) for r in got}, {(pair, market, tf, "confirmed", length)})
                self.assertEqual(sum(r["missing_before"] for r in got), (got[-1]["open_time"] - got[0]["open_time"]) // length + 1 - len(got))
                total, gaps = total + len(got), gaps + sum(r["missing_before"] for r in got)
        print(f"      {total:,} candles of 58 series equal, digit by digit; {gaps} missing at Binance", file=sys.stderr)
        self.assertEqual(total, S["candles"])
        S["gaps"] = gaps

    def test_coverage(self):
        _, w = self.base()
        got = self.ask(w, "web.price_coverage()")
        series = {(r["pair"], r["timeframe"]): r for r in got}
        self.assertEqual((len(series), sum(r["candles"] for r in series.values())), (58, S["candles"]))
        self.assertEqual(sum(r["missing"] for r in series.values()), sum(r["gap_candles"] or 0 for r in got))
        self.assertEqual({r["timeframe"] for r in got if r["gap_from"]}, {"4h"})
        self.assertEqual(len({r["gap_from"] + k * 4 * H for r in got if r["gap_from"] for k in range(r["gap_candles"])}), 16)
        self.assertEqual(sum(r["missing"] for r in series.values()), 127)
        self.assertEqual(self.ask(w, "web.price_coverage('BTCUSDT')"), [r for r in got if r["pair"] == "BTCUSDT"])

    def test_the_last_price_and_its_state(self):
        a, w = self.base()
        last = {(p, tf): rows(p, tf)[-1] for p, _ in S["assets"] for tf in LENGTH}
        for late, states in ((timedelta(minutes=20), {"4h": ("current", 0), "1d": ("current", 0)}), (4 * H, {"4h": ("waiting", 1), "1d": ("current", 0)}), (24 * H, {"4h": ("old", 6), "1d": ("waiting", 1)}), (72 * H, {"4h": ("old", 18), "1d": ("old", 3)}), (-5 * H, None)):
            d.set_clock(a, S["at"] + late)
            got = self.ask(w, "web.prices()")
            self.assertEqual(len(got), 58)
            for r in got:
                f = last[r["pair"], r["timeframe"]]
                self.assertEqual((f"{r['open_time'].astimezone(UTC):%Y-%m-%d %H:%M}", r["open"], r["high"], r["low"], r["close"], r["volume_base"], r["volume_usdt"], str(r["trades"])), f)
                self.assertEqual((r["price_state"], r["behind"]) if states else r["price_state"], states[r["timeframe"]] if states else "clock", (late, r["pair"]))
        d.set_clock(a, S["at"])
        self.assertEqual(self.ask(w, "web.prices('XMRUSDT')"), [r for r in self.ask(w, "web.prices()") if r["pair"] == "XMRUSDT"])
        self.assertEqual({(r["pair"], r["market"]) for r in self.ask(w, "web.prices()") if r["market"] != "spot"}, {("XMRUSDT", "perpetual")})

    def test_what_is_not_confirmed_is_never_the_price(self):
        a, w = self.base()
        before = rows("BTCUSDT", "4h")[-2]
        where = "pair = 'BTCUSDT' AND timeframe = '4h' AND open_time = (SELECT max(open_time) FROM market.candles WHERE pair = 'BTCUSDT' AND timeframe = '4h')"
        for change, word, disputed in (("confirmed_at = NULL", "pending", 0), ("disputed_at = now()", "disputed", 1)):
            a.execute(f"UPDATE market.candles SET {change} WHERE {where}")
            r = self.ask(w, "web.prices('BTCUSDT')")[0]
            self.assertEqual((r["timeframe"], r["close"], r["price_state"], r["pending"], r["disputed"]), ("4h", before[4], "waiting", 1, disputed))
            self.assertEqual(self.ask(w, "web.price_candles('BTCUSDT', '4h', NULL, 1)")[0]["confirmation"], word)
        a.execute("UPDATE market.candles SET confirmed_at = NULL WHERE pair = 'BTCUSDT' AND timeframe = '1d'")
        self.assertEqual([(r["price_state"], r["close"]) for r in self.ask(w, "web.prices('BTCUSDT')") if r["timeframe"] == "1d"], [("no data", None)])

    def test_when_it_was_brought(self):
        a, w = self.base()
        good = self.ask(w, "web.price_status()")[0]
        self.assertEqual((good["clock_ok"], good["last_status"], good["last_success"]), (True, "ok", good["last_finished"]))
        a.execute("INSERT INTO market.runs (job, status, started_at, finished_at, message) VALUES ('update', 'failed', %s, %s, 'SECRET'), ('signals', 'failed', %s, %s, 'SECRET')", (S["at"],) * 4)
        bad = self.ask(w, "web.price_status()")[0]
        self.assertEqual((bad["last_status"], bad["last_success"], "SECRET" in str(bad)), ("failed", good["last_success"], False))      # a failure does not look like an update

    def test_the_signals_change_nothing_here(self):
        """Without the signal engine, with it and with the rest of the web, before and after, and with its step failed: the same answers."""
        a, w = self.base()
        before = [self.ask(w, c) for c in CALLS]
        a.execute("SELECT to_regclass('market.signals'), count(*) FILTER (WHERE prosrc ~* 'signal|structure|zone') FROM pg_proc WHERE pronamespace = 'web'::regnamespace")
        self.assertEqual(a.fetchone(), (None, 0))                            # the engine is not even there
        a.execute((S["engine"] / "signals.sql").read_text())
        install(a, "web.sql")
        d.set_clock(a, S["at"])
        self.assertEqual([self.ask(w, c) for c in CALLS], before)
        a.execute("INSERT INTO market.runs (job, status, started_at) VALUES ('signals', 'failed', %s)", (S["at"] + 9 * H,))
        self.assertEqual([self.ask(w, c) for c in CALLS], before)
        self.assertEqual({r["data_state"] for r in self.ask(w, "web.market()")}, {"no definitive reading"})      # what the page of today would say, with every price there
        install(a, "prices.sql")                                            # and in the other order
        d.set_clock(a, S["at"])
        self.assertEqual([self.ask(w, c) for c in CALLS], before)

    def test_the_job_of_every_day_goes_on(self):
        """Its schema.sql runs in each download, as it is and with S7: it neither stops nor takes the permissions away."""
        a, w = self.base()
        before = [self.ask(w, c) for c in CALLS]
        for engine in (S["engine"], S["engine_s7"]):
            a.execute((engine / "schema.sql").read_text())
            self.assertEqual([self.ask(w, c) for c in CALLS], before)

    def test_permissions(self):
        a, w = self.base()
        for sql in ("SELECT 1 FROM market.candles", "SELECT 1 FROM market.runs", "INSERT INTO market.assets VALUES ('X', 'spot')", "UPDATE market.candles SET close = 1", "DELETE FROM market.candles", "SELECT web.clock()", "CREATE TABLE web.x (x int)", "SET ROLE sultan_web_owner", "SELECT nextval('market.runs_run_id_seq')"):
            w.execute("SET default_transaction_read_only = off")
            with self.assertRaises(psycopg2.Error) as e:
                w.execute(sql)
            self.assertEqual(e.exception.pgcode, "42501", sql)
        a.execute("SELECT p.proname, p.prosecdef, p.proowner::regrole::text, p.proconfig, has_function_privilege('sultan_web', p.oid, 'EXECUTE') FROM pg_proc p WHERE p.pronamespace = 'web'::regnamespace ORDER BY 1")
        self.assertEqual(a.fetchall(), [(n, True, "sultan_web_owner", ["search_path=pg_catalog, pg_temp"] + ([] if n == "clock" else ["jit=off"]), n != "clock") for n in ("clock", "price_candles", "price_coverage", "price_status", "prices")])
        a.execute("SELECT count(*) FROM information_schema.role_table_grants WHERE grantee IN ('sultan_web', 'sultan_web_owner') AND privilege_type <> 'SELECT'")
        self.assertEqual(a.fetchone()[0], 0)
        a.execute("SELECT has_column_privilege('sultan_web_owner', 'market.runs', 'message', 'SELECT'), has_table_privilege('sultan_web_owner', 'market.structure_final', 'SELECT')")
        self.assertEqual(a.fetchone(), (False, False))

    def test_questions_that_are_not_right(self):
        _, w = self.base()
        for x in ("'BTCUSDT', '4h', NULL, 1001", "'BTCUSDT', '4h', NULL, 0", "'BTCUSDT', '4h', NULL, NULL", "'BTCUSDT', '5h'", "'NOTHING', '4h'", "NULL, NULL", "'BTCUSDT', '4h', '2010-01-01'"):
            self.assertEqual(self.ask(w, f"web.price_candles({x})"), [], x)

    def test_time(self):
        _, w = self.base()
        for c in CALLS:
            t = time.time()
            self.ask(w, c)
            self.assertLess(time.time() - t, 5)
            print(f"      {c}: {time.time() - t:.2f} s", file=sys.stderr)


def main():
    with d.server() as connect, tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
        S["connect"], S["admin"] = connect, connect().cursor()
        S["engine"], S["engine_s7"] = d.engine_copy(one, False), d.engine_copy(two, True)
        engine = d.Engine(S["engine"])
        engine.market.CSV, S["assets"] = FILES, engine.assets
        S["admin"].execute("CREATE DATABASE ready")
        db = connect("ready", autocommit=False)
        engine.market.create(db)
        S["candles"] = engine.market.load(db, job="update")[0]                # the loader of the daily job, on a copy
        last = max(datetime.strptime(rows(p, "4h")[-1][0], "%Y-%m-%d %H:%M").replace(tzinfo=UTC) for p, _ in S["assets"])
        S["at"] = last + 4 * H + timedelta(minutes=15)
        db.autocommit = True
        q = db.cursor()
        q.execute("UPDATE market.candles SET confirmed_at = %s; UPDATE market.runs SET started_at = %s, finished_at = %s", (S["at"] - 5 * MIN, S["at"] - 9 * MIN, S["at"] - 5 * MIN))
        install(q, "roles.sql", "prices.sql", "prices.sql")                   # twice: it can be repeated
        d.set_clock(q, S["at"])
        q.execute("VACUUM ANALYZE")
        db.close()
        text = sys.stderr = io.StringIO()
        try:
            r = unittest.TextTestRunner(stream=text, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Prices))
        finally:
            sys.stderr = sys.__stderr__
        line = f"{'OK' if r.wasSuccessful() else 'FAILED'}  {r.testsRun} tests, {len(r.skipped)} skipped, {len(r.failures) + len(r.errors)} failed"
        files = [d.HERE / n for n in ("roles.sql", "prices.sql", "web.sql", "test_prices.py", "disposable.py")] + [d.ENGINE / "market" / n for n in ("schema.sql", "load_market.py")]
        data = hashlib.sha256("".join(f"{p.name} {hashlib.sha256(p.read_bytes()).hexdigest()}\n" for p in sorted(FILES.glob("*.csv"))).encode()).hexdigest()
        OUT.write_text("\n".join([f"Public prices of the web. Raw output of V2/10 Web/database/test_prices.py, {datetime.now(UTC):%Y-%m-%d %H:%M} UTC. Disposable server, real public candles of Binance, no signal.", f"{connect.version}. Clock of the test: {S['at']:%Y-%m-%d %H:%M} UTC.",
                                  line, "", "Fingerprints:"] + [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(d.ROOT)}" for p in files] + [f"{data}  the 58 files of candles, together"]).replace(str(d.ROOT), "<repository>") + "\n\n" + text.getvalue().replace(str(d.ROOT), "<repository>").rstrip() + "\n", encoding="utf-8")
        print(line)
        if not r.wasSuccessful():
            print(text.getvalue()[-6000:])
        return int(not r.wasSuccessful())


MIN = timedelta(minutes=1)
if __name__ == "__main__":
    sys.exit(main())
