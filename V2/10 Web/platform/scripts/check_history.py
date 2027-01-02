"""Pages that are ALREADY OPEN, and candles of long ago that are corrected: prices, volume or trades, with or without the measures, and with or without a run of Build. Nobody touches the pages.
On a DISPOSABLE server, with the real files of candles of two assets and a FALSE Binance. Nobody reaches the real one, nor the owner's database.

  python3 -B check_history.py --files DIR      about ten minutes: what is waited for is the minute of the page, in real time. Exit code 1 if anything fails.
"""
import hashlib, io, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import check_technical as k  # noqa: E402  its words

c, d, r, m, indicators, ok, get, iso, UTC, B, ROOT, REPO, PAGE, SQL = k.c, k.d, k.r, k.m, k.indicators, k.ok, k.get, k.iso, k.UTC, k.B, k.ROOT, k.REPO, k.PAGE, k.SQL
TITLE, LIMIT = "# The technical measures in the owner's database: installed and verified", 75


def main():
    data = {x: (mk, [tuple(y) for y in rows]) for x, (mk, rows) in c.source(sys.argv[sys.argv.index("--files") + 1]).items() if x[0] in ("BTCUSDT", "ETHUSDT")}
    pairs, last = sorted({p for p, _ in data}), max(x[-1][0] for (_, tf), (_, x) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + 14400, UTC) + timedelta(minutes=15)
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

                def window(name, path):
                    ctx = b.new_context(viewport=dict(width=1512, height=1000))      # each one in its own window: none of them is hidden
                    ctx.add_cookies([dict(name="view", value="operational", url=B)])
                    g = opened[name] = ctx.new_page()
                    g.on("pageerror", lambda e: errors.append(str(e)))
                    g.on("request", lambda x: asked.append((name, x.url)) if "/api/v1/candles" in x.url else None)
                    g.goto(B + path)
                    g.wait_for_selector("[data-last-close]" if "precios" in path else "[data-place-year]", timeout=30000)
                    return g
                whole = lambda n, name: [u for a, u in asked[n:] if a == name and "/print" not in u]
                words = lambda n, name: [u for a, u in asked[n:] if a == name and "/print" in u]
                ended = [at - timedelta(minutes=7)]

                def run(status="failed"):
                    """A run of Build that ends. Failed, so that not even the hour of the last good download moves."""
                    ended[0] += timedelta(seconds=1)
                    q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', %s, %s, %s)", (status, ended[0], ended[0]))

                def until(g, good_, limit=LIMIT):
                    t0 = time.time()
                    while time.time() - t0 < limit:
                        if good_():
                            return time.time() - t0
                        g.wait_for_timeout(200)
                    return None

                def correct(pair, tf, back, **what):
                    """A candle of long ago, other figures, and Build calculates. How many of its rows are others."""
                    rows = data[pair, tf][1]
                    i = len(rows) - back
                    q.execute(f"UPDATE market.candles SET {', '.join(f'{k} = %s' for k in what)}, saved_at = clock_timestamp() WHERE pair = %s AND timeframe = %s AND open_time = %s", (*what.values(), pair, tf, iso(rows[i][0])))
                    return build()                                          # as Build does: after saving a candle, its measures. Here, those of volume alone: the mean that goes with each candle
                P = window("precios", "/precios?activo=BTCUSDT&marco=4h")
                rows = data["BTCUSDT", "4h"][1]
                BACK = 6000
                t_ = rows[len(rows) - BACK][0]
                P.click("button:text-is('Todo')")
                P.wait_for_selector("[data-held]:has-text('completa')", timeout=60000)
                P.click("button:text-is('1M')")
                P.wait_for_timeout(300)
                P.click("[aria-label='Ir a una fecha']")
                P.fill("[name=day]", datetime.fromtimestamp(t_, UTC).strftime("%Y-%m-%d"))
                P.keyboard.press("Enter")
                P.wait_for_function("(t) => { const x = document.querySelector('[data-ohlcv]')?.dataset.open; return x && Math.abs(x - t) < 2 * 86400; }", arg=t_, timeout=40000)
                P.wait_for_timeout(1200)
                P.focus(".chart")
                for _ in range(12):
                    now = int(P.get_attribute("[data-ohlcv]", "data-open"))
                    if now == t_:
                        break
                    P.keyboard.press("ArrowRight" if now < t_ else "ArrowLeft")
                    P.wait_for_timeout(80)
                SIGHT = "() => { const x = document.querySelector('[data-in-sight]'); return JSON.stringify([...x.attributes].filter((a) => a.name.startsWith('data-')).map((a) => [a.name, a.value]).concat([document.querySelector('[data-held]').innerText])) }"
                legend, sight = (lambda: P.inner_text("[data-ohlcv]")), P.evaluate(SIGHT)
                former = legend()
                ok("a page with the 20,000 candles of BTC in 4h, and in sight one of 6,000 candles ago", int(P.get_attribute("[data-ohlcv]", "data-open")) == t_)
                was = price()[1]

                # --- the measures are not installed: nothing of them can tell
                P.wait_for_timeout(62000)
                n = len(asked)
                P.wait_for_timeout(61000)
                ok(f"with nothing new, a minute costs {len(words(n, 'precios'))} question of one word, and no candle", len(words(n, "precios")) == 1 and not whole(n, "precios"))
                n = len(asked)
                run()
                took = until(P, lambda: len(words(n, "precios")) >= 21, 90)
                P.wait_for_timeout(1500)
                ok(f"a run of Build that changes nothing: everything that is held is compared, in {len(words(n, 'precios'))} questions of one word, and no candle is brought", took is not None and not whole(n, "precios"))
                low, n = rows[len(rows) - BACK][3], len(asked)
                correct("BTCUSDT", "4h", BACK, close=low, volume_usdt="123456789.25", trades=4242)
                run()
                took = until(P, lambda: "4,242" in legend())
                P.wait_for_timeout(3000)
                got = legend()
                after = price()[1]
                same = {a: v for a, v in after.items() if a != "brought"} == {a: v for a, v in was.items() if a != "brought"} and after["brought"]["lastSuccess"] == was["brought"]["lastSuccess"]
                ok(f"the close, the USDT and the trades of a candle of 6,000 ago are corrected, and nothing else of the price changes: the open page says them in {took or -1:.0f} s, without being touched", took is not None and same and "4,242" in got and "123,456,789.25" in got and got != former and k.price(float(low)) in got)
                ok(f"only the thousand where it is were brought again: {len(whole(n, 'precios'))} question of candles, of 21", len(whole(n, "precios")) == 1 and "before=" in whole(n, "precios")[0])
                ok("and the zoom, the place, the candle that was chosen and what is held do not move", P.evaluate(SIGHT) == sight and int(P.get_attribute("[data-ohlcv]", "data-open")) == t_)

                # --- without a run either: a thousand each minute
                E_ = window("other", "/precios?activo=ETHUSDT&marco=4h")
                E_.wait_for_timeout(3000)
                er = data["ETHUSDT", "4h"][1]
                x = er[len(er) - 700][0]
                E_.click("[aria-label='Ir a una fecha']")
                E_.fill("[name=day]", datetime.fromtimestamp(x, UTC).strftime("%Y-%m-%d"))
                E_.keyboard.press("Enter")
                E_.wait_for_timeout(1500)
                n = len(asked)
                each = lambda: next((v for v in [E_.inner_text("[data-ohlcv]")]), "")
                E_.focus(".chart")
                for _ in range(12):
                    now = int(E_.get_attribute("[data-ohlcv]", "data-open"))
                    if now == x:
                        break
                    E_.keyboard.press("ArrowRight" if now < x else "ArrowLeft")
                    E_.wait_for_timeout(80)
                correct("ETHUSDT", "4h", 700, trades=5151)
                took = until(E_, lambda: "5,151" in each(), 140)
                ok(f"only the trades of a candle of 700 ago, and no run at all: seen in {took or -1:.0f} s", took is not None and int(E_.get_attribute("[data-ohlcv]", "data-open")) == x)
                # the word does not come: nothing is lost, and it is asked for again
                E_.route("**/api/v1/candles/print*", lambda route: route.abort())
                correct("ETHUSDT", "4h", 700, trades=6161)
                run()
                E_.wait_for_timeout(64000)
                stays = "5,151" in each()
                E_.unroute("**/api/v1/candles/print*")
                took = until(E_, lambda: "6,161" in each(), 90)
                ok(f"the comparison fails: what there was stays, and it is done again by itself, in {took or -1:.0f} s", stays and took is not None)

                # --- with the measures installed: a correction that changes none of them
                page.write_text(good())
                until(P, lambda: P.locator("[data-mean]").count() == 2 and P.get_attribute("[data-pane=rsi]", "data-value") not in ("", None))
                build()                                                     # the close of before is calculated now
                P.wait_for_timeout(75000)
                means = lambda: P.locator("[data-mean] b, [data-pane] b").all_inner_texts()
                mine, sight = means(), P.evaluate(SIGHT)
                rev = price()[0]
                n = len(asked)
                written = correct("BTCUSDT", "4h", BACK, volume_usdt="987654321.5", trades=7171)
                run()
                took = until(P, lambda: "7,171" in legend())
                P.wait_for_timeout(7000)
                ok(f"installed, and a correction of the USDT and the trades, that are in no measure: Build writes {written} values other than before, the revision is the same, and the open page sees it in {took or -1:.0f} s", took is not None and "987,654,321.5" in legend() and price()[0] == rev)
                ok(f"{len(whole(n, 'precios'))} question of candles, the same measures, and the place does not move", len(whole(n, "precios")) == 1 and means() == mine and mine[0] not in ("—", "") and P.evaluate(SIGHT) == sight)
                n = len(asked)
                A = window("asset", "/activo?activo=BTCUSDT")
                A.wait_for_timeout(4000)
                dr = data["BTCUSDT", "1d"][1]
                correct("BTCUSDT", "1d", 500, trades=8181)
                n = len(asked)
                run()
                took = until(A, lambda: any("1d" in u and "before=" not in u or "1d" in u for u in whole(n, "asset")), 75)
                A.wait_for_timeout(2500)
                brought = whole(n, "asset")
                ok(f"the asset page, 1D, a candle of 500 ago: seen in {took or -1:.0f} s, and only its thousand is brought", took is not None and len(brought) == 1 and "timeframe=1d" in brought[0])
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
