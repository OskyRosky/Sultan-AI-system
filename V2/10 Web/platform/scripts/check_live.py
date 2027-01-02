"""The page left open while the data changes, on a DISPOSABLE server and with a FALSE Binance. Nobody reaches the real one, nor the owner's database.

  python3 -B check_live.py      needs the platform built and running on SULTAN_URL, for the invented candles. Exit code 1 if anything fails.

It makes a PostgreSQL in a temporary folder with the functions of prices of Build as they are, and opens another copy of the web on port 3097, operational. Then it does what the daily job does: one more candle,
one that is confirmed and one that is corrected. And it turns things off. The numbers are those of "When Web may say that it is ready", in MARKET_DATA/PRICE_CONTRACT.md.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT.parent / "database"), str(HERE)]
import check_prices as c  # noqa: E402
import disposable as d  # noqa: E402

UTC, B, FOUR = timezone.utc, "http://127.0.0.1:3097", 14400
ok, bad = c.ok, lambda: c.bad
iso = lambda t: datetime.fromtimestamp(t, UTC).isoformat()


def get(route, B=B):
    try:
        with urllib.request.urlopen(f"{B}/api/v1/{route}{'&' if '?' in route else '?'}view=operational") as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"status": e.code, **json.load(e)}


def main():
    A, pairs = c.A, ("BTCUSDT", "ETHUSDT", "XMRUSDT")
    data = {}
    for pair in pairs:
        for tf in ("4h", "1d"):
            p = c.get(A, f"candles?pair={pair}&timeframe={tf}", "demo")["data"]
            data[pair, tf] = (p["market"], [(t, *(str(p[k][i]) for k in c.KEYS)) for i, t in enumerate(p["t"])])
    last = max(r[-1][0] for (_, tf), (_, r) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + FOUR, UTC) + timedelta(minutes=20)
    with d.server() as connect, tempfile.TemporaryDirectory() as home:
        connect().cursor().execute("CREATE DATABASE prices")
        q = connect("prices").cursor()
        q.execute((d.ENGINE / "market/schema.sql").read_text(encoding="utf-8"))

        def run(end, status="ok"):
            q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', %s, %s, %s) RETURNING run_id", (status, end - timedelta(minutes=1), end))
            return q.fetchone()[0]
        first = run(at - timedelta(minutes=8))
        for pair in pairs:
            q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s)", (pair, data[pair, "4h"][0]))

        def put(pair, tf, row, by, confirmed):
            q.execute("INSERT INTO market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) VALUES (%s" + ", %s" * 12 + ")", (pair, data[pair, tf][0], tf, iso(row[0]), *row[1:8], by, confirmed))
        for (pair, tf), (_, rows) in data.items():
            for r in rows:
                put(pair, tf, r, first, at)
        for n in ("roles.sql", "prices.sql"):
            q.execute((d.HERE / n).read_text(encoding="utf-8"))
        clock = lambda x: d.set_clock(q, x)
        clock(at)
        secret = "only-for-this-test-" + os.urandom(8).hex()
        q.execute("ALTER ROLE sultan_web PASSWORD %s", (secret,))
        q.execute("SHOW unix_socket_directories")
        key, log, fake = Path(home) / "_local/web/database.env", Path(home) / "log", Path(home) / "binance.json"
        key.parent.mkdir(parents=True)

        def on(**x):
            key.write_text("".join(f"WEB_DB_{k}={v}\n" for k, v in ({"HOST": host, "PORT": d.PORT, "NAME": "prices", "USER": "sultan_web", "PASSWORD": secret} | x).items()))
            key.chmod(0o600)
        host = q.fetchone()[0]
        shift = lambda x: round(x.timestamp() * 1000 - time.time() * 1000)
        now = {"at": at}

        def binance(**x):
            """Its answer, and the hour of the server of the web, which is the one of the database."""
            if now.get("set") != now["at"]:                                    # the clock goes on by itself, and only jumps when the test says so
                now.update(set=now["at"], shift=shift(now["at"]))
            fake.write_text(json.dumps({"shift": now["shift"], **x}))
            time.sleep(.1)
        binance()
        asked = lambda: [json.loads(x) for x in Path(f"{fake}.log").read_text().splitlines()] if Path(f"{fake}.log").exists() else []
        def start(port=3097, fake=fake):
            w = subprocess.Popen(["node", "--require", str(HERE / "fake_binance.cjs"), str(ROOT / "node_modules/next/dist/bin/next"), "start", "-H", "127.0.0.1", "-p", str(port)], cwd=ROOT, env={**os.environ, "SULTAN_REPO": home, "FAKE_BINANCE": str(fake)}, stdout=log.open("a"), stderr=subprocess.STDOUT, start_new_session=True)
            for _ in range(80):
                try:
                    get("prices", f"http://127.0.0.1:{port}")
                    break
                except Exception:
                    time.sleep(.25)
            return w
        web = start()
        try:
            r = get("live?pair=BTCUSDT")
            ok("without the real prices connected, Binance is not asked either", r["available"] is False and not asked())
            on()
            r = get("live?pair=XMRUSDT&timeframe=1d")["data"]
            u = [x["url"] for x in asked()]
            ok("connected: Spot to one address and Perpetuo to the other, only reading and without following anybody", r["price"]["c"] == "61234.56000000" and r["market"] == "perpetual" and sorted(u) == [f"https://fapi.binance.com/fapi/v1/klines?symbol=XMRUSDT&interval={t}&limit=1" for t in ("1d", "4h")] and get("live?pair=BTCUSDT")["data"]["market"] == "spot" and asked()[-1]["url"].startswith("https://api.binance.com/api/v3/klines?symbol=BTCUSDT") and all(x["method"] == "GET" and x["redirect"] == "error" for x in asked()))
            with sync_playwright() as w:
                b = w.chromium.launch()
                ctx = b.new_context(viewport=dict(width=1512, height=950))
                ctx.add_cookies([dict(name="view", value="operational", url=B)])
                g, seen, errors = ctx.new_page(), [], []
                g.on("request", lambda r: seen.append(r.url))
                g.on("pageerror", lambda e: errors.append(str(e)))
                text = lambda s: g.inner_text(s).replace("\n", " ")
                back = lambda: (g.evaluate("dispatchEvent(new Event('focus'))"), g.wait_for_timeout(700))      # as on coming back to the page
                close = lambda: g.get_attribute("[data-last-close]", "title")
                state = lambda: g.get_attribute("[data-price-state]", "data-price-state")
                window = lambda: g.inner_text("[data-period]")
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("canvas")
                g.wait_for_selector("[data-live=on]")
                rows = data["BTCUSDT", "4h"][1]
                ok("two prices, apart: the last confirmed close and the provisional one", close() == rows[-1][4] and state() == "current" and g.get_attribute("[data-live-price]", "title") == "61234.56000000" and "Provisional · vela en formación" in text("[data-live]") and "Spot" in text("[data-live]") and re.search(r"Binance, \d\d:\d\d:\d\d", text("[data-live]")) and "Inventado" not in text("main"))

                # --- a download of Build, with the page open and nobody touching it
                k = g.locator(".chart").bounding_box()
                for _ in range(8):
                    g.mouse.move(k["x"] + 300, k["y"] + 120)
                    g.mouse.wheel(0, -120)
                g.mouse.wheel(-900, 0)
                g.wait_for_timeout(300)
                g.click("[aria-label='Medir entre dos velas']")
                g.mouse.click(k["x"] + 200, k["y"] + 120)
                g.mouse.click(k["x"] + 500, k["y"] + 120)
                g.mouse.move(5, 5)
                g.wait_for_timeout(300)
                w0, m0, seen[:] = window(), text("[data-measure]"), []
                extra, prev = [], rows[-1]
                new = (prev[0] + FOUR, "60000.10", "60500.20", "59900.30", "60400.40", "111.11110000", "6666666.66000000", "4321")
                now["at"] = datetime.fromtimestamp(new[0] + FOUR, UTC) + timedelta(minutes=11)
                binance()
                clock(now["at"])
                g.wait_for_timeout(1200)
                t0 = time.time()
                put("BTCUSDT", "4h", new, run(now["at"] - timedelta(minutes=1)), now["at"])
                while time.time() - t0 < 75 and close() != new[4]:
                    g.wait_for_timeout(500)
                took = time.time() - t0
                ok(f"a new candle arrives by itself, without reloading nor touching anything, in {took:.0f} s", close() == new[4] and took < 66 and state() == "current")
                g.wait_for_timeout(800)
                asks = [u for u in seen if "/candles?" in u]
                ok("only the last 200 candles are asked for, once; the page is not loaded again", len(asks) == 1 and "count=200" in asks[0] and not [u for u in seen if "/_next/" in u or "/precios" in u])
                print(asks) if len(asks) != 1 else None
                ok("what was being looked at, and the measure, stay as they were", window() == w0 and text("[data-measure]") == m0)
                g.click("[aria-label='Quitar la medida']")
                g.click("button:has-text('Restablecer')")
                g.wait_for_timeout(300)
                f = [e.get_attribute("title").split(": ")[1] for e in g.locator("[data-ohlcv] span[title]").all() if ": " in e.get_attribute("title")]
                ok("the new one is in the chart, digit by digit", f == [new[7], *new[1:7]])

                # --- one that is read once, then confirmed, then a correction of an earlier one
                n2 = (new[0] + FOUR, "60400.40", "60800.00", "60300.00", "60700.70", "5.5", "333333.3", "99")
                now["at"] += timedelta(hours=4)
                binance()
                clock(now["at"])
                back()
                ok("a candle that has closed and is not there: it says so, and the former one is not called current", state() == "waiting" and "Falta confirmar la vela que cerró" in text("[data-price-state]") and close() == new[4])
                put("BTCUSDT", "4h", n2, run(now["at"]), None)
                back()
                ok("read once: in the chart, 'Sin confirmar', and it is not the price", "Sin confirmar" in text("[data-ohlcv]") and close() == new[4] and state() == "waiting")
                now["at"] += timedelta(minutes=5)
                binance()
                clock(now["at"])
                r2 = run(now["at"])
                q.execute("UPDATE market.candles SET confirmed_at = %s WHERE pair = 'BTCUSDT' AND open_time = %s", (now["at"], iso(n2[0])))
                back()
                ok("confirmed: it is the price", close() == n2[4] and state() == "current" and "Sin confirmar" not in text("[data-ohlcv]"))
                old = rows[-120]
                q.execute("UPDATE market.candles SET close = close + 0.01, high = high + 0.01 WHERE pair = 'BTCUSDT' AND timeframe = '4h' AND open_time = %s", (iso(old[0]),))
                now["at"] += timedelta(minutes=5)
                clock(now["at"])
                run(now["at"])
                seen[:] = []
                back()
                g.click("[aria-label='Ir a una fecha']")
                day = datetime.fromtimestamp(old[0] - 21600, UTC).strftime("%Y-%m-%d")
                g.fill("[name=day]", day)
                g.click("[data-goto] button")
                g.wait_for_selector("[data-over=cursor]")
                g.focus(".chart")
                for _ in range(7):
                    if g.get_attribute("[data-ohlcv]", "data-open") == str(old[0]):
                        break
                    g.keyboard.press("ArrowRight")
                    g.wait_for_timeout(60)
                from decimal import Decimal
                shown = [e.get_attribute("title").split(": ")[1] for e in g.locator("[data-ohlcv] span[title]").all() if e.get_attribute("title").startswith("Cierre")]
                ok("a candle of 20 days ago that is corrected is corrected in the chart too", shown and Decimal(shown[0]) == Decimal(old[4]) + Decimal("0.01"))
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("[data-live=on]")
                g.click("button:text-is('Todo')")
                g.wait_for_timeout(700)

                # --- 4. old, clock
                now["at"] += timedelta(hours=9)
                binance()
                clock(now["at"])
                back()
                ok("4. two candles late: 'Atrasado', dimmed, and it is not the price of now", state() == "old" and "No es el precio de ahora" in text("[data-price-state]") and "text-mut" in g.get_attribute("[data-last-close]", "class"))
                clock(now["at"] - timedelta(days=2))
                back()
                ok("4. a clock that is behind: no price, neither the closed one nor the one of now", state() == "clock" and g.inner_text("[data-last-close]") == "—" and g.locator("[data-live=off]").count() == 1)
                clock(now["at"])
                back()

                # --- 5. Binance fails
                out = []
                for mode in (500, 429, 418, "html", "before", "down", "silence"):
                    binance()
                    g.wait_for_selector("[data-live=on]", timeout=75000)           # first a good one, and then the failure
                    firm = close()
                    binance(mode=mode, after=1)
                    had = len(asked())
                    t0 = time.time()
                    while g.locator("[data-live=off]").count() == 0 and time.time() - t0 < 30:
                        g.wait_for_timeout(100)
                    took = time.time() - t0
                    out.append((mode, len(asked()) > had and took < (26 if mode == "silence" else 23) and "Precio actual no disponible" in text("[data-live]") and close() == firm and g.locator("[data-forming]").count() == 0, round(took)))
                    if mode in (429, 418):                                       # nobody asks for 60 seconds, for any asset
                        n = len(asked())
                        g.goto(f"{B}/precios?activo=XMRUSDT&marco=1d" if mode == 418 else f"{B}/precios?activo=ETHUSDT&marco=4h")
                        g.wait_for_selector("canvas")
                        g.wait_for_timeout(12000)
                        out.append((f"{mode}, rest, and for the others", len(asked()) == n and g.locator("[data-live=off]").count() == 1, 12))
                binance()
                ok("5. after a good answer: 500, 429, 418, something that is not JSON, the candle before, without network and without answer. 'Precio actual no disponible' at the next question, and the closed price does not change", all(x[1] for x in out))
                print("      ", out)
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("[data-live=on]", timeout=70000)
                firm = close()
                g.route("**/api/v1/live?**", lambda r: r.abort())
                t0 = time.time()
                while g.locator("[data-live=off]").count() == 0 and time.time() - t0 < 30:
                    g.wait_for_timeout(100)
                ok(f"5. the page cannot reach its own server: the price of now goes in {time.time() - t0:.0f} s, and the closed one stays", time.time() - t0 < 13 and close() == firm)
                g.unroute("**/api/v1/live?**")
                g.wait_for_selector("[data-live=on]", timeout=15000)
                ok("and it comes back by itself", True)

                # --- a rest of Binance, and the web is closed and opened
                binance(mode=418, after=75)
                g.wait_for_selector("[data-live=off]", timeout=15000)
                t0, n = time.time(), len(asked())
                os.killpg(web.pid, 15)
                web.wait()
                binance()
                web = start()
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("canvas")
                g.wait_for_timeout(max(0, (t0 + 70 - time.time()) * 1000))
                still, rest = len(asked()) == n and g.locator("[data-live=off]").count() == 1 and close() == firm, Path(home) / "_local/web_live/binance_rest"
                g.wait_for_selector("[data-live=on]", timeout=30000)
                ok("closing and opening the web does not skip the rest that Binance asked for: nobody asks until it ends, and then it comes back", still and all(re.fullmatch(r"\d{13}-\d{13}", x.name) and x.stat().st_size == 0 and x.stat().st_mode & 0o777 == 0o600 for x in rest.iterdir()) and len(list(rest.iterdir())) >= 1)

                # --- two webs at once. Binance asks the first one for 130 seconds and, a second later, the other one for 60. Both are closed, and opened again
                g.goto("about:blank")
                old, other, P = {x.name for x in rest.iterdir()}, Path(home) / "second.json", "http://127.0.0.1:3098"
                many = lambda: len(asked()) + len(Path(f"{other}.log").read_text().splitlines())
                good = lambda f: f.write_text(json.dumps({"shift": now["shift"]}))
                good(other)
                second = start(3098, other)
                # only the first one is told to rest. The other one keeps an answer of a moment ago, and does not give it either
                get("live?pair=BTCUSDT")
                fake.write_text(json.dumps({"shift": now["shift"], "mode": 429, "after": 62}))
                time.sleep(10.5)
                second_ok, firm_ = get("live?pair=ETHUSDT", P)["data"]["price"] is not None, get("price?pair=ETHUSDT&timeframe=4h", P)["data"]["close"]
                get("live?pair=BTCUSDT")
                t0, n, kept = time.time(), many(), [get("live?pair=ETHUSDT", P)["data"]["price"], get("lives", P)["data"]["prices"]["ETHUSDT"]]
                ok("two webs, and only one is told to rest: the other one does not give the price that it keeps from a moment ago, for one asset nor for all of them, and its closed price stays", second_ok and kept == [None, None] and many() == n and get("price?pair=ETHUSDT&timeframe=4h", P)["data"]["close"] == firm_)
                good(fake)
                time.sleep(max(0, t0 + 63 - time.time()))
                ok("and when that rest ends, it comes back", get("live?pair=ETHUSDT", P)["data"]["price"] is not None and get("live?pair=BTCUSDT")["data"]["price"] is not None)
                old = {x.name for x in rest.iterdir()}
                time.sleep(11)
                fake.write_text(json.dumps({"shift": now["shift"], "mode": 429, "after": 130, "delay": 1000}))
                other.write_text(json.dumps({"shift": now["shift"], "mode": 429, "after": 60, "delay": 2000}))
                n = many()
                with ThreadPoolExecutor(2) as pool:
                    both = [x.result()["data"]["price"] for x in [pool.submit(get, "live?pair=BTCUSDT"), pool.submit(get, "live?pair=BTCUSDT", P)]]
                t0, two = time.time(), sorted((lambda a, z: z - a)(*map(int, x.name.split("-"))) for x in rest.iterdir() if x.name not in old)
                for x in (web, second):
                    os.killpg(x.pid, 15)
                    x.wait()
                good(fake)
                good(other)
                web, second, told = start(), start(3098, other), many()
                quiet = []
                while time.time() - t0 < 126:                                   # from the end of the short one, at 60 seconds, to the one of the long one
                    quiet += [get("live?pair=ETHUSDT")["data"]["price"], get("live?pair=XMRUSDT", P)["data"]["price"]]
                    time.sleep(4)
                silent = many() == told == n + 2
                time.sleep(max(0, t0 + 131 - time.time()))
                again = get("live?pair=ETHUSDT")["data"]["price"], get("live?pair=XMRUSDT", P)["data"]["price"]
                os.killpg(second.pid, 15)
                second.wait()
                ok(f"two webs, and rests of 130 and of 60 seconds: the short one does not take the place of the long one. Closed and opened, neither asks for 126 s, in {len(quiet)} tries, and then both come back", second_ok and both == [None, None] and two == [60000, 130000] and not any(quiet) and silent and all(again))

                # --- 7. the change of candle at 00:00 UTC
                mid = datetime.fromtimestamp((int(now["at"].timestamp()) // 86400 + 1) * 86400, UTC)
                g.goto("about:blank")
                time.sleep(11)
                now["at"] = mid - timedelta(seconds=9)
                binance(price="61000.00")
                clock(now["at"])
                start = time.time()
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=1d")
                g.wait_for_selector("[data-live=on]")
                before, held, sight = g.get_attribute("[data-live-at]", "datetime"), close(), []
                while time.time() - start < 26:
                    clock(now["at"] + timedelta(seconds=time.time() - start))
                    sight.append((time.time() - start, g.get_attribute("[data-live]", "data-live"), g.get_attribute("[data-live-at]", "datetime") if g.locator("[data-live-at]").count() else None, close()))
                    g.wait_for_timeout(200)
                wrong = [x for x in sight if x[0] > 9.4 and x[1] in ("on", "dim") and x[2] < mid.isoformat()[:19]]
                later = [x for x in sight if x[0] > 9.4 and x[1] == "on" and x[2] >= mid.isoformat()[:19]]
                ok("7. at 00:00 UTC the candle in progress goes at once, the new one comes afterwards, and the closed price only changes when PostgreSQL has it", before < mid.isoformat()[:19] and not wrong and later and [x for x in sight if x[1] == "off"] and {x[3] for x in sight} == {held})
                back()
                ok("7. and until the job brings it, it is said that it is missing", state() in ("waiting", "old"))

                # --- 3. without a database, and back
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("canvas")
                for _ in range(6):
                    g.mouse.move(k["x"] + 300, k["y"] + 120)
                    g.mouse.wheel(0, -120)
                g.wait_for_timeout(300)
                w1 = window()
                on(PORT=1)
                back()
                ok("3. the database stops answering: 'Sin conexión', no closed price, and nothing is called current", state() == "lost" and g.inner_text("[data-last-close]") == "—" and "Sin conexión" in text("[data-chart-lost]") and "Al día" not in text("main"))
                on()
                t0 = time.time()
                while state() == "lost" and time.time() - t0 < 30:
                    g.wait_for_timeout(300)
                ok(f"and it comes back by itself in {time.time() - t0:.0f} s, with the chart where it was", state() != "lost" and window() == w1 and g.locator("[data-chart-lost]").count() == 0)
                key.unlink()
                back()
                m = text("main")
                ok("3. the installation is taken away: 'Sin conexión con los precios reales', and no figure", "Sin conexión con los precios reales" in m and not re.search(r"\d,\d{3}", m) and g.locator("canvas").count() == 0)
                on()
                back()
                ok("and if it is put back, so are the prices", g.locator("canvas").count() > 0)

                # --- hidden, and after a long time
                g.evaluate("Object.defineProperty(document,'hidden',{get:()=>window.__h,configurable:true});window.__h=true;document.dispatchEvent(new Event('visibilitychange'))")
                g.wait_for_timeout(1500)
                seen[:] = []
                n = len(asked())
                g.wait_for_timeout(25000)
                ok("with the page hidden nothing is asked, neither to PostgreSQL nor to Binance", not seen and len(asked()) == n)
                wait = []
                g.route(re.compile(r"/api/v1/(price|live)\?"), lambda r: wait.append(r))
                g.evaluate("(()=>{const n=Date.now;Date.now=()=>n()+3600000})()")
                g.evaluate("window.__h=false;document.dispatchEvent(new Event('visibilitychange'))")
                g.wait_for_timeout(150)
                mid_ = (state(), g.get_attribute("[data-live]", "data-live"), text("[data-price-state]"))
                [x.continue_() for x in wait]
                g.unroute(re.compile(r"/api/v1/(price|live)\?"))
                g.wait_for_timeout(1500)
                ok("on coming back an hour later, until the answer arrives it is said that it is being checked, and not that it is current", mid_[0] == "checking" and "Al día" not in mid_[2] and mid_[1] != "on" and state() not in ("checking", "lost"))
                print(mid_, state()) if c.bad else None

                if "--short" in sys.argv:
                    sys.exit("short")
                # --- 6. ten pages
                time.sleep(11)
                n, many = len(asked()), []
                for i in range(10):
                    p = ctx.new_page()
                    p.goto(f"{B}/precios?activo=BTCUSDT&marco={'4h' if i % 2 else '1d'}")
                    p.wait_for_selector("[data-live=on]")
                    many.append(p)
                time.sleep(60)
                by = {}
                for x in asked()[n:]:
                    by.setdefault(x["url"], []).append(x["t"])
                ok(f"6. ten pages open for a minute: {', '.join(str(len(v)) for v in by.values())} questions, never two of the same in 10 s", len(by) == 2 and all(len(v) <= 8 and all(y - x >= 9950 for x, y in zip(v, v[1:])) for v in by.values()))
                for p in many:
                    p.close()

                # --- 8. nothing invented, and nothing mixed
                g = ctx.new_page()
                g.on("pageerror", lambda e: errors.append(str(e)))
                mixed = []
                for u in ("/senales?activo=BTCUSDT&marco=4h", "/salud", "/metodologia"):
                    g.goto(B + u)
                    g.wait_for_timeout(1200)
                    m = g.inner_text("main")
                    if re.search(r"\d,\d{3}\.\d|Alcista|Bajista|Soporte|Resistencia|Al alza|A la baja|×", m) or g.locator("canvas").count():
                        mixed.append((u, m[:200]))
                ok("8. with real prices connected, signals, health and methodology give no price, neither real nor invented. Market and the asset page: check_real.py", not mixed)
                print(mixed[:2]) if mixed else None
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("canvas")
                m = g.inner_text("main")
                ok("8. and Precios has neither condition, zones, signals nor the word of the demonstration", not re.search(r"Condición|Soporte|Resistencia|Alcista|Bajista|Indeterminada|nventad|SINTÉTIC", m))

                # --- 9. what reaches the browser, and the log
                heads = []
                g.on("response", lambda r: heads.append(r))
                g.reload()
                g.wait_for_selector("[data-live=on]")
                bodies = "".join(r.text() for r in heads if "/api/" in r.url or "/precios" in r.url)
                secrets = (secret, str(host), "sultan_web", "WEB_DB", "api.binance", "SECRET TEXT")
                written = log.read_text()
                ok("9. neither the key, the address, the user nor the text of an error reach the browser or the log", not [x for x in secrets if x in bodies] and not [x for x in secrets if x in written] and "Binance, price of now: it answered 429" in written)
                ok("no page had an error", not errors)
                print(errors[:3]) if errors else None
                b.close()
            # --- 10. nothing was written
            q.execute("SELECT count(*), count(*) FILTER (WHERE close = 61234.56 OR close = 61000) FROM market.candles")
            n, alien = q.fetchone()
            q.execute("SELECT count(*) FROM market.runs")
            ok("10. in the tables there is only what the test put as the job: no provisional price was written", n == sum(len(r) for _, r in data.values()) + 2 and alien == 0)
        finally:
            os.killpg(web.pid, 15)
            web.wait()
    print("with problems" if c.bad else "all good")
    return int(c.bad)


if __name__ == "__main__":
    sys.exit(main())
