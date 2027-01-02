"""Pages that are ALREADY OPEN, and the function of the measures that is installed, taken away or changed, and a series that Build calculates again. Nobody touches the pages: neither a click, nor the
focus, nor a download. On a DISPOSABLE server, with the real files of candles and a FALSE Binance. Nobody reaches the real one, nor the owner's database.

  python3 -B check_installed.py --files DIR      a quarter of an hour: what is waited for is the minute of the page, in real time. Exit code 1 if anything fails.
"""
import hashlib, io, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import check_technical as k  # noqa: E402  its words, and its other calculation

c, d, r, m, indicators, ok, get, iso, UTC, B, ROOT, REPO, PAGE, SQL = k.c, k.d, k.r, k.m, k.indicators, k.ok, k.get, k.iso, k.UTC, k.B, k.ROOT, k.REPO, k.PAGE, k.SQL
TITLE, LIMIT = "# The technical measures in the owner's database: installed and verified", 75


def quiet_correction(rows, tf, last=200):
    """How many candles before the end there is one whose close, moved to its low, changes its own past and leaves the last rows of Build the same ones, to the last bit. It is looked for with the code of Build."""
    table = indicators.pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"])
    was = indicators.calculate(table, tf).iloc[-last:]
    for back in range(1500, min(len(rows) - 100, 9000), 187):
        other, i = table.copy(), len(rows) - back
        if other.loc[i, "close"] == other.loc[i, "low"]:
            continue
        other.loc[i, "close"] = other.loc[i, "low"]
        if indicators.calculate(other, tf).iloc[-last:].equals(was):
            return back
    raise LookupError("none was found")


def main():
    data = {x: (mk, [tuple(y) for y in rows]) for x, (mk, rows) in c.source(sys.argv[sys.argv.index("--files") + 1]).items()}
    pairs, last = sorted({p for p, _ in data}), max(x[-1][0] for (_, tf), (_, x) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + 14400, UTC) + timedelta(minutes=15)
    other = lambda key: m.measures([(float(x[2]), float(x[3]), float(x[4])) for x in data[key][1]], m.YEAR[key[1]])
    with d.server() as connect, tempfile.TemporaryDirectory() as home:
        connect().cursor().execute("CREATE DATABASE prices")
        q = connect("prices").cursor()
        q.execute((d.ENGINE / "market/schema.sql").read_text(encoding="utf-8"))
        q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', %s, %s) RETURNING run_id", (at - timedelta(minutes=9), at - timedelta(minutes=8)))
        one = q.fetchone()[0]
        for p in pairs:
            q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s)", (p, data[p, "4h"][0]))
        for (pair, tf), (market, rows) in data.items():
            q.copy_expert("COPY market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) FROM STDIN", io.StringIO("".join(f"{pair}\t{market}\t{tf}\t{iso(x[0])}\t" + "\t".join(x[1:8]) + f"\t{one}\t{at.isoformat()}\n" for x in rows)))

        def build():
            db = connect("prices")
            db.autocommit = False
            n = indicators.update(db)
            db.commit()
            db.close()
            return n
        q.execute("VACUUM ANALYZE market.candles")
        build()
        for name in ("roles.sql", "prices.sql", "indicators.sql"):
            q.execute((d.HERE / name).read_text(encoding="utf-8"))
        q.execute("ALTER DATABASE prices SET track_functions = 'all'")
        q.execute("VACUUM ANALYZE")
        d.set_clock(q, at)
        home = Path(home)
        fake, log, key, page, sql = home / "binance.json", home / "log", home / "_local/web/database.env", home / PAGE, home / SQL
        fake.write_text(json.dumps({"shift": round(at.timestamp() * 1000 - time.time() * 1000)}))
        for f in ("V2/99 History/V2_D2_RULE_1_0.md", "V2/99 History/MASTER_STATUS.md", "V2/02 Data Platform/market/indicators.py", SQL):
            (home / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / f, home / f)
        page.parent.mkdir(parents=True)
        secret = "only-for-this-test-" + os.urandom(8).hex()
        q.execute("ALTER ROLE sultan_web PASSWORD %s", (secret,))
        q.execute("SHOW unix_socket_directories")
        host = q.fetchone()[0]
        key.parent.mkdir(parents=True)
        key.write_text("".join(f"WEB_DB_{a}={b}\n" for a, b in {"HOST": host, "PORT": d.PORT, "NAME": "prices", "USER": "sultan_web", "PASSWORD": secret}.items()))
        key.chmod(0o600)
        web = subprocess.Popen(["node", "--require", str(HERE / "fake_binance.cjs"), str(ROOT / "node_modules/next/dist/bin/next"), "start", "-H", "127.0.0.1", "-p", "3096"], cwd=ROOT, env={**os.environ, "SULTAN_REPO": str(home), "FAKE_BINANCE": str(fake)}, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
        good = lambda: f"{TITLE}\n\n- Fingerprint of indicators.sql: `{hashlib.sha256(sql.read_bytes()).hexdigest()}`\n"

        def price():
            x = dict(get("price?pair=BTCUSDT&timeframe=4h")["data"])
            return x.pop("measures"), x
        try:
            for _ in range(80):
                try:
                    get("prices")
                    break
                except Exception:
                    time.sleep(.25)
            with sync_playwright() as w:
                b = w.chromium.launch()
                errors, asked, opened = [], [], {}
                for name, path in (("asset", "/activo?activo=BTCUSDT"), ("precios", "/precios?activo=BTCUSDT&marco=4h"), ("market", "/?vista=tecnica")):
                    ctx = b.new_context(viewport=dict(width=1512, height=1000))      # each one in its own window: none of them is hidden
                    ctx.add_cookies([dict(name="view", value="operational", url=B)])
                    g = opened[name] = ctx.new_page()
                    g.on("pageerror", lambda e: errors.append(str(e)))
                    g.on("request", lambda x, name=name: asked.append((name, x.url)) if "/api/v1/candles?" in x.url else None)
                    g.goto(B + path)
                A, P, M = opened.values()
                STATE = {"asset": ("() => [...document.querySelectorAll('[data-mean], [data-pane], [data-measure]')].length", lambda n: n > 10), "precios": ("() => [...document.querySelectorAll('[data-mean], [data-pane]')].length", lambda n: n == 3),
                         "market": ("() => [...document.querySelectorAll('[data-tech=rsi]')].filter((x) => x.dataset.value).length", lambda n: n == 29)}

                def wait(good_, limit=LIMIT):
                    """{page: seconds until it is so}, or None. It only looks: no event, no click."""
                    t0, out = time.time(), {}
                    while time.time() - t0 < limit and len(out) < 3:
                        for name, g in opened.items():
                            if name not in out and good_(name, g):
                                out[name] = round(time.time() - t0, 1)
                        g.wait_for_timeout(100)
                    return out if len(out) == 3 else {**out, "missing": [x for x in opened if x not in out]}
                there = lambda name, g: STATE[name][1](g.evaluate(STATE[name][0]))
                gone = lambda name, g: g.evaluate(STATE[name][0]) == 0 and "No disponible" in g.inner_text("main")
                all_in = lambda x: "missing" not in x
                ok("three pages open, and the function not verified: 'No disponible' in the three", all_in(wait(gone, 30)))
                P.wait_for_selector("[data-last-close]")
                before = price()[1]

                # --- 1. installed, taken away, another SQL
                page.write_text(good())
                x = wait(there)
                ok(f"1. its page is written: the measures come to the three open pages by themselves, in {x} s", all_in(x))
                page.unlink()
                x = wait(gone)
                ok(f"1. its page is taken away: no value stays in any of the three, in {x} s", all_in(x))
                page.write_text(good())
                x = wait(there)
                first = price()[0]["by"]
                ok(f"1. and it is back, in {x} s", all_in(x))
                sql.write_text(sql.read_text() + "-- one letter\n")
                x = wait(gone)
                ok(f"1. the SQL of the repository is another one, and its page says the former one: no value stays, in {x} s", all_in(x))
                n = len(asked)
                page.write_text(good())
                x = wait(there)
                ok(f"1. verified again with its new fingerprint, in {x} s", all_in(x) and price()[0]["by"] != first)
                # from one verified function to another one, without a moment without: everything that is held is brought again
                n = len(asked)
                sql.write_text(sql.read_text() + "-- another letter\n")
                page.write_text(good())
                t0 = time.time()
                while time.time() - t0 < LIMIT and len({a for a, u in asked[n:] if "count" not in u}) < 2:
                    A.wait_for_timeout(200)
                x = wait(there, 15)
                ok("1. from one verified SQL to another one: the two pages with charts bring their candles again from the beginning", len({a for a, u in asked[n:] if "count" not in u}) == 2 and all_in(x))
                # the candles cannot be brought, and the authorization ends: the values go all the same
                for g in (A, P):
                    g.route("**/api/v1/candles*", lambda route: route.abort())
                page.unlink()
                x = wait(gone)
                closes = P.inner_text("[data-last-close]")
                ok(f"1. it ends while the candles cannot be brought: the values that were held go with the answer of the price, in {x} s, and the closed price stays", all_in(x) and closes == r.group(data["BTCUSDT", "4h"][1][-1][4]))
                for g in (A, P):
                    g.unroute("**/api/v1/candles*")
                page.write_text(good())
                x = wait(there)
                ok(f"1. and both come back by themselves, in {x} s", all_in(x))
                ok("1. in all that time nothing of the prices changed: neither a close, nor a download, nor a count", price()[1] == before)

                # --- 2. Build calculates a series again, from a correction of long ago
                rows = data["BTCUSDT", "4h"][1]
                back = quiet_correction([[float(x[i]) for i in range(1, 6)] for x in rows], "4h")
                i = len(rows) - back
                t_ = rows[i][0]
                mine = other(("BTCUSDT", "4h"))
                P.click("[aria-label='Ir a una fecha']")
                P.fill("[name=day]", (datetime.fromtimestamp(t_, UTC) + timedelta(days=1)).strftime("%Y-%m-%d"))
                P.keyboard.press("Enter")
                P.wait_for_function("(t) => { const x = document.querySelector('[data-ohlcv]')?.dataset.open; return x && Math.abs(x - t) < 3 * 86400; }", arg=t_, timeout=40000)
                P.wait_for_timeout(1500)
                P.focus(".chart")
                # which candles are in sight and what is said of each one, with the keyboard
                P.click("[data-choose] button")
                P.click("button:text-is('Exponenciales')")
                P.keyboard.press("Escape")
                P.focus(".chart")
                near, by = k.near, {x[0]: j for j, x in enumerate(rows)}

                def look(calc, n=30):
                    """The open page, candle by candle: the two means and the RSI, against a calculation. How many are right, and how many are not."""
                    a = z = 0
                    for _ in range(n):
                        P.keyboard.press("ArrowRight")
                        P.wait_for_timeout(50)
                        t = int(P.get_attribute("[data-ohlcv]", "data-open"))
                        v = calc[by[t]]
                        good_ = k.fits([P.inner_text("[data-mean=ema20] b"), P.inner_text("[data-mean=ema50] b"), P.inner_text("[data-pane=rsi] b")], [near(k.price, v[2]), near(k.price, v[3]), near(k.RSI, v[4])])
                        a, z = a + good_, z + (not good_)
                    for _ in range(n):
                        P.keyboard.press("ArrowLeft")
                    return a, z
                was = look(mine)
                place = P.get_attribute("[data-ohlcv]", "data-open")
                tail = lambda: {a: v for a, v in get("candles?pair=BTCUSDT&timeframe=4h&count=200")["data"].items() if a != "tech"}
                tech = lambda: get("candles?pair=BTCUSDT&timeframe=4h&count=200")["data"]["tech"]
                end, mark = (tail(), tech()["v"], tech()["mark"]["rev"]), price()
                n = len(asked)
                t0 = time.time()
                q.execute("UPDATE market.candles SET close = low, saved_at = clock_timestamp() WHERE pair = 'BTCUSDT' AND timeframe = '4h' AND open_time = %s RETURNING low", (iso(t_),))
                low = str(q.fetchone()[0])
                written = build()
                rows[i] = (*rows[i][:4], low, *rows[i][5:])
                new = other(("BTCUSDT", "4h"))
                P.wait_for_timeout(5500)                                    # what was seen of a series is good for five seconds, for all the pages
                now = price()
                ok(f"2. a close of {back:,} candles ago is corrected, and Build writes {written:,} rows. The last 200 are the same ones, to the last bit, and the price, its download and its counts too: only the revision is another one",
                   (tail(), tech()["v"], tech()["mark"]["rev"]) == end and now[1] == mark[1] and now[0]["by"] == mark[0]["by"] and now[0]["total"]["n"] == mark[0]["total"]["n"] and now[0]["total"]["sum"] != mark[0]["total"]["sum"])
                far = lambda: [u for a, u in asked[n:] if a == "precios" and "before=" in u]
                while time.time() - t0 < LIMIT and not far():
                    P.wait_for_timeout(200)
                took = time.time() - t0
                P.wait_for_timeout(6000)
                same_place = P.get_attribute("[data-ohlcv]", "data-open") == place
                P.focus(".chart")
                good_, stale = look(new), look(mine)
                ok(f"2. the open page sees it in {took:.0f} s, brings its history again, and the candles of that date say the new measures: {good_[0]} of {sum(good_)}. Before, {was[0]} of {sum(was)} with the former ones; {stale[1]} of them are other ones now", was[1] == 0 and good_[1] == 0 and stale[1] > 10)
                print("      ", was, good_, stale) if good_[1] or was[1] else None
                ok("2. and what was in sight does not move", same_place)
                ok("2. the asset page brought its own again too, and Market says the same as before", any(a == "asset" and "before=" not in u and "count" not in u for a, u in asked[n:]) and STATE["market"][1](M.evaluate(STATE["market"][0])))
                # calculated again with the same values: nothing is brought
                A.wait_for_timeout(62000)
                n = len(asked)
                q.execute("UPDATE market.calculations SET saved = saved - interval '1 second' WHERE result = 'indicators' AND pair = 'BTCUSDT'")
                build()
                A.wait_for_timeout(66000)
                ok(f"2. calculated again with the same values: no open page asks for its candles again, in 66 s ({len(asked) - n})", len(asked) == n)
                def work():
                    q.execute("SELECT calls, total_time FROM pg_stat_user_functions WHERE schemaname = 'web' AND funcname = 'price_indicators'")
                    return q.fetchone()
                a_ = work()
                A.wait_for_timeout(60000)
                z_ = work()
                ok(f"what it costs: with the three pages open, {z_[0] - a_[0]} short questions of measures in a minute, and {(z_[1] - a_[1]) / 1000:.1f} s of the database in all", z_[1] - a_[1] < 6000)
                # the case of Build, P7-1: the highest of a candle, that only enters the ATR and the 52 weeks
                n, j = len(asked), len(rows) - 700
                top = f"{float(rows[j][2]) * 1.02:.8f}"
                q.execute("UPDATE market.candles SET high = %s, saved_at = clock_timestamp() WHERE pair = 'BTCUSDT' AND timeframe = '4h' AND open_time = %s", (top, iso(rows[j][0])))
                build()
                rows[j] = (*rows[j][:2], top, *rows[j][3:])
                new, t0 = other(("BTCUSDT", "4h")), time.time()
                while time.time() - t0 < LIMIT and len({a for a, u in asked[n:]}) < 2:
                    P.wait_for_timeout(200)
                took = time.time() - t0
                got = get("candles?pair=BTCUSDT&timeframe=4h&count=1000")["data"]
                atr = got["tech"]["v"]["atr"][got["t"].index(rows[j][0])]
                ok(f"2. the highest of a candle of 700 ago is corrected: the two pages with charts see it in {took:.0f} s and ask again", len({a for a, u in asked[n:]}) == 2 and abs(atr - new[j][7]) < 1e-6 * atr)
                P.wait_for_timeout(6000)
                # while Build has not calculated, and afterwards
                q.execute("UPDATE market.candles SET saved_at = clock_timestamp() WHERE pair = 'BTCUSDT' AND timeframe = '4h' AND open_time = %s", (iso(rows[i - 50][0]),))
                t0, empty = time.time(), False
                while time.time() - t0 < LIMIT and not empty:
                    P.wait_for_timeout(300)
                    empty = set(P.locator("[data-mean] b, [data-pane] b").all_inner_texts()) <= {"faltan velas", "—", "No disponible"} and P.locator("[data-mean]").count() == 2
                ok(f"2. corrected, and not calculated yet: the former measures go from the open page, in {time.time() - t0:.0f} s, without a download", empty)
                build()
                t0 = time.time()
                while time.time() - t0 < LIMIT and P.get_attribute("[data-pane=rsi]", "data-value") in ("", None):
                    P.wait_for_timeout(300)
                P.wait_for_timeout(5000)
                P.focus(".chart")
                x = look(new)
                ok(f"2. and they are back when Build calculates, in {time.time() - t0:.0f} s: {x[0]} of {sum(x)}", x[1] == 0)
                # Market: the last measures of one change, without a download
                q.execute("UPDATE market.candles SET close = high, saved_at = clock_timestamp() WHERE pair = 'XRPUSDT' AND timeframe = '4h' AND open_time = (SELECT max(open_time) - interval '12 hours' FROM market.candles WHERE pair = 'XRPUSDT' AND timeframe = '4h') RETURNING high")
                high = str(q.fetchone()[0])
                data["XRPUSDT", "4h"][1][-4] = (*data["XRPUSDT", "4h"][1][-4][:4], high, *data["XRPUSDT", "4h"][1][-4][5:])
                build()
                want, t0, seen = other(("XRPUSDT", "4h"))[-1][4], time.time(), None
                while time.time() - t0 < 2 * LIMIT and not (seen and abs(float(seen) - want) < 1e-6):
                    M.wait_for_timeout(300)
                    seen = M.get_attribute("[data-row=XRPUSDT] [data-tech=rsi]", "data-value")
                ok(f"2. Market, open: the RSI of an asset that Build calculated again, in {time.time() - t0:.0f} s", bool(seen) and abs(float(seen) - want) < 1e-6)
                said = log.read_text()
                ok("no page had an error, and the log has neither the key nor the text of an error", not errors and secret not in said)
                print(errors[:3]) if errors else None
                b.close()
        finally:
            os.killpg(web.pid, signal.SIGTERM)
            web.wait()
    print("with problems" if c.bad else "all good")
    return int(c.bad)


if __name__ == "__main__":
    sys.exit(main())
