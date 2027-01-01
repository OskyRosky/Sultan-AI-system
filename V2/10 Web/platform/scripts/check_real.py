"""General, Market and the asset page with real prices, on a DISPOSABLE server and with a FALSE Binance. Nobody reaches the real one, nor the owner's database.

  python3 -B check_real.py --files DIR     the files of candles of Binance, DIR/BTCUSDT_4h.csv..., public data, only read. Exit code 1 if anything fails.

Every figure is worked out again here, from the files, with decimals: closes, changes of 24 hours, 7 and 30 days, and volume of 24 hours, of the 58 series. Then it is looked for in the backend and in the page.
"""
import io, json, os, re, signal, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT.parent / "database"), str(HERE)]
import check_prices as c  # noqa: E402
import disposable as d  # noqa: E402

UTC, B, STEP, DAY, MIN = timezone.utc, "http://127.0.0.1:3096", c.STEP, 86400, "−"
ok, iso = c.ok, lambda t: datetime.fromtimestamp(t, UTC).isoformat()
BAD = r"Alcista|Bajista|Al alza|A la baja|Lateral|Indeterminada|Soporte|Resistencia|Emitida|Verificada|×|nventad|SINTÉTIC|señal vigente"


def get(route):
    try:
        with urllib.request.urlopen(f"{B}/api/v1/{route}{'&' if '?' in route else '?'}view=operational") as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"status": e.code, **json.load(e)}


def quotes(tf):
    for _ in range(100):
        r = get(f"quotes?timeframe={tf}").get("data")
        if r and r["ready"] >= r["due"]:
            return r
        time.sleep(.2)
    raise SystemExit("the figures of Market did not come")


def group(x):
    """As the page writes a figure: the same digits, thousands apart, without the zeros of the end."""
    w, _, r = x.partition(".")
    return f"{int(w):,}" + (f".{r.rstrip('0').ljust(2, '0')}" if r else "")


percent = lambda v: f"{'' if f'{abs(v):.1f}' == '0.0' else '+' if v > 0 else MIN}{abs(v):.1f}%"


def expected(rows, tf):
    """From the confirmed ones only. None where the exact candle is not there."""
    at, last = {r[0]: r for r in rows if r[8] == "c"}, [r for r in rows if r[8] == "c"][-1]
    move = lambda n: (Decimal(last[4]) / Decimal(at[last[0] - n * DAY][4]) - 1) * 100 if last[0] - n * DAY in at else None
    day = [at.get(last[0] - k * STEP[tf]) for k in range(DAY // STEP[tf])]
    return dict(close=last[4], moves=[move(1), move(7), move(30)], usdt=sum(Decimal(x[6]) for x in day) if all(day) else None, base=sum(Decimal(x[5]) for x in day) if all(day) else None, t=last[0])


def differ(data, tf, q):
    out = []
    for x in q["quotes"]:
        market, rows = data[x["pair"], tf]
        e, f = expected(rows, tf), x["figures"]
        good = x["close"] == e["close"] and x["market"] == market and f and len(rows) > 181
        for k, v in zip(("d1", "d7", "d30"), e["moves"]):
            good = good and ((f[k]["value"] is None and f[k]["why"]) if v is None else f[k]["value"] is not None and abs(Decimal(f[k]["value"]) - v) < Decimal("1e-9"))
        good = good and ((f["day"] is None) if e["usdt"] is None else Decimal(f["day"]["usdt"]) == e["usdt"] and Decimal(f["day"]["base"]) == e["base"])
        out += [] if good else [(x["pair"], tf, x["close"], e, f)]
    return out


def main():
    data = c.source(sys.argv[sys.argv.index("--files") + 1])
    pairs, last = sorted({p for p, _ in data}), max(r[-1][0] for (_, tf), (_, r) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + 14400, UTC) + timedelta(minutes=15)
    with d.server() as connect, tempfile.TemporaryDirectory() as home:
        connect().cursor().execute("CREATE DATABASE prices")
        q = connect("prices").cursor()
        q.execute((d.ENGINE / "market/schema.sql").read_text(encoding="utf-8"))

        def run(end):
            q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', %s, %s) RETURNING run_id", (end - timedelta(minutes=1), end))
            return q.fetchone()[0]
        one = run(at - timedelta(minutes=8))
        for p in pairs:
            q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s)", (p, data[p, "4h"][0]))
        for (pair, tf), (market, rows) in data.items():
            q.copy_expert("COPY market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) FROM STDIN", io.StringIO("".join(f"{pair}\t{market}\t{tf}\t{iso(r[0])}\t" + "\t".join(r[1:8]) + f"\t{one}\t{at.isoformat()}\n" for r in rows)))
        for n in ("roles.sql", "prices.sql"):
            q.execute((d.HERE / n).read_text(encoding="utf-8"))
        q.execute("VACUUM ANALYZE")
        q.execute("ALTER SYSTEM SET track_functions = 'all'")
        q.execute("SELECT pg_reload_conf()")
        now = {"at": at, "shift": 0}

        def clock(x):
            now.update(at=x, shift=round(x.timestamp() * 1000 - time.time() * 1000))
            d.set_clock(q, x)
        fake, log, key = Path(home) / "binance.json", Path(home) / "log", Path(home) / "_local/web/database.env"
        prices = {p: f"{(Decimal(x) * Decimal('1.0123')).quantize(Decimal(x.rstrip('0'))):.8f}" for p in pairs for x in [data[p, "4h"][1][-1][4]]}      # with the decimals of each asset

        def binance(**x):
            fake.write_text(json.dumps({"shift": now["shift"], "prices": prices, **x}))
            time.sleep(.1)
        clock(at)
        binance()
        asked = lambda: [json.loads(x) for x in Path(f"{fake}.log").read_text().splitlines()] if Path(f"{fake}.log").exists() else []
        secret = "only-for-this-test-" + os.urandom(8).hex()
        q.execute("ALTER ROLE sultan_web PASSWORD %s", (secret,))
        q.execute("SHOW unix_socket_directories")
        host = q.fetchone()[0]
        key.parent.mkdir(parents=True)

        def on(**x):
            key.write_text("".join(f"WEB_DB_{k}={v}\n" for k, v in ({"HOST": host, "PORT": d.PORT, "NAME": "prices", "USER": "sultan_web", "PASSWORD": secret} | x).items()))
            key.chmod(0o600)
        web = subprocess.Popen(["node", "--require", str(HERE / "fake_binance.cjs"), str(ROOT / "node_modules/next/dist/bin/next"), "start", "-H", "127.0.0.1", "-p", "3096"], cwd=ROOT, env={**os.environ, "SULTAN_REPO": home, "FAKE_BINANCE": str(fake)}, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(80):
                try:
                    get("prices")
                    break
                except Exception:
                    time.sleep(.25)
            r = get("quotes"), get("lives")
            ok("without the real prices connected: no figure, and Binance is not asked", all(x["available"] is False for x in r) and not asked())
            on()
            t0 = time.time()
            r = get("quotes")["data"]
            first = time.time() - t0
            both = {tf: quotes(tf) for tf in ("4h", "1d")}
            took = time.time() - t0
            ok(f"the 29 closes arrive at once ({first:.2f} s), and say that the changes are on their way; all of both timeframes in {took:.1f} s", len(r["quotes"]) == 29 and r["ready"] < 29 and all(x["close"] for x in r["quotes"]))
            wrong = [x for tf in both for x in differ(data, tf, both[tf])]
            ok("58 closes, 174 changes and 116 volumes of 24 hours: the same as worked out again from the files", not wrong)
            print(wrong[:3]) if wrong else None
            live = get("lives")["data"]["prices"]
            u = [x["url"] for x in asked()]
            ok("price of now of the 29: each one its own, Perpetuo to its address and the others to Spot", {p: x["c"] for p, x in live.items()} == prices and len(u) == 29 and [x for x in u if x.startswith("https://fapi.binance.com/fapi/v1/klines?symbol=XMRUSDT&")] and sum(x.startswith("https://api.binance.com/api/v3/klines?symbol=") for x in u) == 28)
            with sync_playwright() as w:
                b = w.chromium.launch()
                ctx = b.new_context(viewport=dict(width=1512, height=950))
                ctx.add_cookies([dict(name="view", value="operational", url=B)])
                g, seen, errors = ctx.new_page(), [], []
                g.on("request", lambda r: seen.append(r.url))
                g.on("pageerror", lambda e: errors.append(str(e)))
                back = lambda: (g.evaluate("dispatchEvent(new Event('focus'))"), g.wait_for_timeout(700))

                def open_(path, wait):
                    g.goto(B + path)
                    g.wait_for_selector(wait)
                    for _ in range(60):
                        if "Calculando" not in g.inner_text("main"):
                            break
                        g.wait_for_timeout(200)
                    g.wait_for_timeout(300)
                # --- the map and the table, each figure
                odd = []
                for tf in ("4h", "1d"):
                    for i, (color, k) in enumerate((("cambio24", 0), ("cambio7", 1), ("cambio30", 2))):
                        open_(f"/?marco={tf}&color={color}", "[data-tile]")
                        for p in pairs:
                            e, t = expected(data[p, tf][1], tf), g.locator(f"[data-tile={p}]")
                            want = percent(float(e["moves"][k])) if e["moves"][k] is not None else None
                            text = t.inner_text()
                            if t.locator("[data-close]").get_attribute("data-close") != e["close"] or group(e["close"]) not in text or (want and want not in text) or t.locator("[data-now]").get_attribute("data-now") != prices[p] or group(prices[p]) not in text or ("Perpetuo" in text) != (p == "XMRUSDT"):
                                odd.append((p, tf, color, text, want))
                    open_(f"/?vista=tabla&marco={tf}", "[data-row]")
                    for p in pairs:
                        e, t = expected(data[p, tf][1], tf), g.locator(f"[data-row={p}]")
                        text = t.inner_text().replace("\n", " ")
                        if any(m is not None and percent(float(m)) not in text for m in e["moves"]) or t.locator("[data-close]").get_attribute("data-close") != e["close"] or Decimal(t.locator("[data-volume]").get_attribute("data-volume") or 0) != (e["usdt"] or 0) or group(prices[p]) not in text or ("Perpetuo" if p == "XMRUSDT" else "Spot") not in text:
                            odd.append((p, tf, "table", text))
                ok("the map, in its three colours, and the table, in 4h and 1D: every figure of the 29 is the one of the files", not odd)
                print(odd[:3]) if odd else None
                m = g.inner_text("main")
                ok("neither condition, zones, signals nor a word of the demonstration. What is not connected says so", not re.search(BAD, m) and m.count("Sin conectar") >= 2 and "No disponible" in m and not [u for u in seen if re.search(r"/api/v1/(overview|market|series|asset|health|status)\?.*view=demo", u)])
                ok("the price of now has the words of the contract, whose it is and its hour", "Provisional · vela en formación" in m and re.search(r"Spot, \d\d:\d\d:\d\d", m))
                open_("/", "[data-tile]")
                m = g.inner_text("main")
                ok("General: 58 series, the last download, and until when the closes go", "58 de 58" in g.inner_text("[data-kpi='Series al día']").replace("\n", " ") and "Terminó bien" in g.inner_text("[data-kpi='Última descarga']") and "Cierres confirmados de 4 horas hasta el" in m and "Provisional · vela en formación. Binance," in m.replace("precio provisional", "Provisional") or "precio provisional · vela en formación. Binance" in m)
                # --- order, filters, keyboard and address
                g.goto(f"{B}/?vista=tabla")
                g.wait_for_selector("[data-row]")
                g.wait_for_timeout(500)
                g.click("th button:text-is('30 días')")
                g.wait_for_timeout(200)
                names = lambda: [x.get_attribute("data-row") for x in g.locator("[data-row]").all()]
                byd = sorted(pairs, key=lambda p: (expected(data[p, "4h"][1], "4h")["moves"][2] is None, -(expected(data[p, "4h"][1], "4h")["moves"][2] or 0)))
                a = names() == byd
                g.click("th button:has-text('Vol. 24 h')")
                g.wait_for_timeout(200)
                v = names() == sorted(pairs, key=lambda p: -expected(data[p, "4h"][1], "4h")["usdt"])
                g.fill("[aria-label='Buscar activo por nombre o símbolo']", "monero")
                g.wait_for_timeout(300)
                ok("the table orders by change and by volume, as worked out again, and searches by name", a and v and names() == ["XMRUSDT"] and "orden=volumen" in g.url and "1 de 29" in g.inner_text("[data-count]"))
                # --- the asset page of the 29, against the files and against Precios
                odd, held = [], {}
                for p in pairs:
                    g.goto(f"{B}/activo?activo={p}")
                    g.wait_for_selector("[data-side='1d'] canvas")
                    g.wait_for_selector("[data-side='4h'] canvas")
                    g.wait_for_selector("[data-live=on]")
                    g.wait_for_selector("[data-data='1d'] dd")
                    for tf in ("4h", "1d"):
                        e, s = expected(data[p, tf][1], tf), f"[data-side='{tf}'] "
                        rows = data[p, tf][1]
                        text = g.inner_text(s).replace("\n", " ")
                        line = [x.get_attribute("title").split(": ")[1] for x in g.locator(s + "[data-ohlcv] span[title]").all() if ": " in x.get_attribute("title")]
                        lost = (rows[-1][0] - rows[0][0]) // STEP[tf] + 1 - len(rows)
                        got = re.sub(r"\s+", " ", g.inner_text(f"[data-data='{tf}']"))
                        good = g.get_attribute(s + "[data-close]", "title") == e["close"] and [percent(float(x)) if x is not None else "Sin" for x in e["moves"]] == [(x if "Sin" not in x else "Sin") for x in [g.inner_text(s + f"[data-move='{n}'] dd") for n in ("24 h", "7 días", "30 días")]] and line == [rows[-1][7], *rows[-1][1:7]] and group(str(e["usdt"])) in text and f"Velas presentes {len(rows):,}" in got and f"Faltantes {lost}" in got
                        odd += [] if good else [(p, tf, line, rows[-1], got, [g.inner_text(s + f"[data-move='{n}'] dd") for n in ("24 h", "7 días", "30 días")], e)]
                    if g.get_attribute("[data-live-price]", "title") != prices[p] or ("contrato perpetuo" in g.inner_text("header >> nth=-1") or "contrato perpetuo" in g.inner_text("main")) != (p == "XMRUSDT"):
                        odd.append((p, "now"))
                ok("the 29 asset pages, 4h and 1D: close, three changes, the seven figures of the last candle, volume, coverage and gaps, and the price of now", not odd)
                print(odd[:2]) if odd else None
                m = g.inner_text("main")
                ok("and there neither", not re.search(BAD, m) and "Sin conectar" in m and not g.locator("[data-group],[data-condition]").count())
                # --- old candles of an asset with gaps, and the two charts together
                g.goto(f"{B}/activo?activo=BTCUSDT")
                g.wait_for_selector("[data-side='4h'] canvas")
                g.wait_for_timeout(700)
                g.click("[data-side='4h'] [aria-label='Ir a una fecha']")
                g.fill("[data-side='4h'] [name=day]", "2018-02-08")
                g.click("[data-side='4h'] [data-goto] button")
                g.wait_for_selector("[data-side='4h'] [data-over=cursor]", timeout=20000)
                gap = "no hay vela en los datos" in g.inner_text("[data-side='4h']")
                g.fill("[data-side='4h'] [name=day]", "2024-03-14")
                g.click("[data-side='4h'] [data-goto] button")
                g.wait_for_timeout(900)
                x = g.get_attribute("[data-side='4h'] [data-ohlcv]", "data-open")
                row = next(r for r in data["BTCUSDT", "4h"][1] if str(r[0]) == x)
                f = [e.get_attribute("title").split(": ")[1] for e in g.locator("[data-side='4h'] [data-ohlcv] span[title]").all() if ": " in e.get_attribute("title")]
                ok("the whole history is there: a gap of 2018 is empty, and a candle of 2024 is the one of the file, with the day that had closed", gap and f == [row[7], *row[1:7]] and "Vela diaria cerrada en ese momento" in g.inner_text("[data-days]"))
                # --- it follows Market
                g.goto(f"{B}/?vista=tabla&orden=cambio30&dir=desc")
                g.wait_for_selector("[data-row]")
                g.wait_for_timeout(600)
                g.click(f"[data-row={byd[1]}] a")
                g.wait_for_selector("[data-place]")
                here = "2 de 29" in g.inner_text("[data-place]")
                g.click("nav[aria-label='Otros activos'] a >> nth=1")
                g.wait_for_timeout(600)
                nxt = byd[2] in g.url
                g.click("[data-back]")
                g.wait_for_selector("[data-row]")
                ok("from the table to an asset, to the next one in that order, and back to the same table", here and nxt and "orden=cambio30" in g.url and names() == byd)

                # --- the limits, with Market, an asset and Precios open at once
                binance()
                time.sleep(11)
                n, many = len(asked()), []
                for path, wait in (("/", "[data-tile]"), ("/?vista=tabla", "[data-row]"), ("/activo?activo=BTCUSDT", "[data-live=on]"), ("/precios?activo=ETHUSDT&marco=1d", "[data-live=on]")):
                    p = ctx.new_page()
                    p.goto(B + path)
                    p.wait_for_selector(wait)
                    many.append(p)
                g.goto("about:blank")
                time.sleep(60)
                by = {}
                for x in asked()[n:]:
                    by.setdefault(x["url"], []).append(x["t"])
                total = sum(len(v) for v in by.values())
                ok(f"two Markets, an asset and Precios open for a minute: {total} questions to Binance, of 300; never two of the same in 10 s", total <= 200 and len(by) >= 30 and all(y - x >= 9950 for v in by.values() for x, y in zip(v, v[1:])))
                for p in many:
                    p.close()

                # --- number 6 of the contract: ten pages, each one in its own browser window, with its own cookies and memory, and one backend. Binance takes 0.4 s to answer
                binance(delay=400)
                time.sleep(11)
                paths, alone = ["/", "/?vista=tabla", "/?marco=1d", "/activo?activo=BTCUSDT", "/activo?activo=BTCUSDT", "/activo?activo=XMRUSDT", "/activo?activo=PEPEUSDT", "/precios?activo=BTCUSDT&marco=4h", "/precios?activo=BTCUSDT&marco=1d", "/precios?activo=XMRUSDT&marco=4h"], []
                for path in paths:
                    x = b.new_context(viewport=dict(width=1200, height=800))
                    x.add_cookies([dict(name="view", value="operational", url=B)])
                    p = x.new_page()
                    p.asks = []
                    p.on("request", lambda r, p=p: p.asks.append(r.url) if "/api/v1/live" in r.url else None)
                    p.goto(B + path)
                    alone.append((x, p))
                for _, p in alone:
                    p.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now='']), [data-row=BTCUSDT] [data-now]:not([data-now='']), [data-live=on]", timeout=30000)
                n, before = len(asked()), [len(p.asks) for _, p in alone]
                time.sleep(1)
                for _ in range(75):
                    for _, p in alone:
                        p.wait_for_timeout(100)
                by, log_ = {}, asked()[n:]
                for x in log_:
                    by.setdefault(x["url"], []).append(x["t"])
                live_ = [len(p.asks) - k for (_, p), k in zip(alone, before)]
                near = min(z - y for v in by.values() for y, z in zip(v, v[1:]))
                span = (log_[-1]["t"] - log_[0]["t"]) / 1000
                shown = [p.locator("[data-now]:not([data-now='']), [data-live=on]").count() for _, p in alone]
                window_ = max(sum(1 for y in log_ if 0 <= y["t"] - x["t"] < 60000) for x in log_)
                ok(f"6. ten independent pages for {span:.0f} s: they ask the backend {sum(live_)} times, each one {min(live_)} at least, and the backend asks Binance {len(log_)} times, {window_} in the fullest minute, of 300. {len(by)} assets and timeframes, none twice in less than {near / 1000:.2f} s, and {max(x['going'] for x in log_)} at once at most", span > 55 and min(live_) >= 2 and all(shown) and len(by) >= 30 and near >= 9950 and window_ <= 300 and max(x["going"] for x in log_) <= 5)
                for x, _ in alone:
                    x.close()
                binance()

                # --- a download of Build, with Market and the asset page open and nobody touching them
                a_, m_ = ctx.new_page(), ctx.new_page()
                a_.goto(f"{B}/activo?activo=ADAUSDT")
                a_.wait_for_selector("[data-side='4h'] canvas")
                m_.goto(f"{B}/?color=cambio24")
                m_.wait_for_selector("[data-tile]")
                m_.wait_for_timeout(2500)
                t_ = last + 14400
                clock(datetime.fromtimestamp(t_ + 14400, UTC) + timedelta(minutes=12))
                binance()
                urls = []
                m_.on("request", lambda r: urls.append(r.url))
                two = run(now["at"] - timedelta(minutes=1))
                for p in pairs:
                    o = data[p, "4h"][1][-1][4]
                    row = (t_, o, f"{Decimal(o) * 2:.8f}", f"{Decimal(o) / 2:.8f}", f"{Decimal(o) * Decimal('1.1'):.8f}", "10.5", "1000.25", "7", "c")
                    data[p, "4h"][1].append(row)
                    q.execute("INSERT INTO market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) VALUES (%s" + ", %s" * 12 + ")", (p, data[p, "4h"][0], "4h", iso(t_), *row[1:8], two, now["at"]))
                e, t0 = expected(data["ADAUSDT", "4h"][1], "4h"), time.time()
                fits = lambda: m_.locator("[data-tile=ADAUSDT] [data-close]").get_attribute("data-close") == e["close"] and percent(float(e["moves"][0])) in m_.inner_text("[data-tile=ADAUSDT]")
                while time.time() - t0 < 80 and not (fits() and a_.get_attribute("[data-side='4h'] [data-close]", "title") == e["close"]):
                    m_.wait_for_timeout(500)
                took = time.time() - t0
                m_.wait_for_timeout(1500)
                ok(f"a download of Build reaches Market and the asset page by themselves, in {took:.0f} s, with its changes", took < 72 and fits() and percent(float(e["moves"][0])) in a_.inner_text("[data-side='4h'] [data-move='24 h']") and not [u for u in urls if "/_next/" in u])
                wrong = differ(data, "4h", quotes("4h"))
                ok("and everything is the same as worked out again from the new candles", not wrong)
                print(wrong[:2]) if wrong else None
                q.execute("SELECT calls FROM pg_stat_user_functions WHERE schemaname = 'web' AND funcname = 'price_candles'")
                reads, t0 = q.fetchone()[0], time.time()
                for _ in range(40):                                            # forty questions more, with nothing new
                    get("quotes?timeframe=4h")
                time.sleep(1.5)
                q.execute("SELECT calls FROM pg_stat_user_functions WHERE schemaname = 'web' AND funcname = 'price_candles'")
                more = q.fetchone()[0] - reads
                ok(f"each series is read again only when it changes: forty questions more, {more} readings of candles", reads > 0 and more == 0)

                # --- one behind, one not confirmed, and a reference that is not there
                q.execute("DELETE FROM market.candles WHERE pair = 'SUSHIUSDT' AND timeframe = '4h' AND open_time > %s", (iso(t_ - 3 * 14400),))
                q.execute("UPDATE market.candles SET confirmed_at = NULL WHERE pair = 'ETHUSDT' AND timeframe = '4h' AND open_time = %s", (iso(t_),))
                q.execute("DELETE FROM market.candles WHERE pair = 'LINKUSDT' AND timeframe = '4h' AND open_time = %s", (iso(t_ - 7 * DAY),))
                run(now["at"])
                g.goto(f"{B}/?vista=tabla&orden=cambio7&dir=desc")
                g.wait_for_selector("[data-row]")
                back()
                g.wait_for_timeout(2500)
                row = lambda p: g.inner_text(f"[data-row={p}]").replace("\n", " ")
                s, e, l, n_ = row("SUSHIUSDT"), row("ETHUSDT"), row("LINKUSDT"), names()
                eth = data["ETHUSDT", "4h"][1][-2][4]
                ok("one that is behind: dimmed, 'Atrasado' and how many, and at the end of the order", "Atrasado" in s and "Faltan 3 velas" in s and n_.index("SUSHIUSDT") > 26 and g.locator("[data-row=SUSHIUSDT] td.text-mut").count() >= 4)
                ok("one that is read once is not the price: the former close stays, and it says which one is missing", group(eth) in e and "Falta confirmar" in e and "Falta la del" in e)
                ok("without the candle of reference: 'Sin referencia', at the end, and no other one in its place", "Sin referencia" in l and n_.index("LINKUSDT") > 26)
                g.goto(f"{B}/?color=cambio7")
                g.wait_for_selector("[data-tile]")
                g.wait_for_timeout(900)
                ok("and in the map the same", "Atrasado: faltan 3" in g.inner_text("[data-tile=SUSHIUSDT]") and "Sin referencia" in g.inner_text("[data-tile=LINKUSDT]") and "1 atrasada" in g.inner_text("[data-kpi='Series al día']"))

                # --- the price of now of Market: hidden, its own server, a rest, and the change of candle at 00:00 UTC
                some = lambda: g.locator("[data-tile] [data-now]:not([data-now=''])").count()
                hide = lambda x: g.evaluate("(x)=>{Object.defineProperty(document,'hidden',{get:()=>x,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}", x)
                hide(True)
                g.wait_for_timeout(1500)
                a_.close()
                m_.close()
                n, h = len(seen), len(asked())
                g.wait_for_timeout(32000)
                ok("with Market hidden nothing is asked, neither to PostgreSQL nor to Binance", len(seen) == n and len(asked()) == h)
                hide(False)
                g.wait_for_timeout(1500)
                back_ = some()
                g.route("**/api/v1/lives?**", lambda r: r.abort())
                t0 = time.time()
                while some() and time.time() - t0 < 40:
                    g.wait_for_timeout(200)
                ok(f"the page cannot reach its own server: the 29 prices of now go in {time.time() - t0:.0f} s, and the closes stay", back_ == 29 and time.time() - t0 < 30 and group(eth) in g.inner_text("[data-tile=ETHUSDT]") and not some())
                g.unroute("**/api/v1/lives?**")
                g.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now=''])", timeout=40000)
                time.sleep(11)
                binance(mode=429, after=1)
                t0 = time.time()
                while some() and time.time() - t0 < 40:
                    g.wait_for_timeout(200)
                n = len(asked())
                g.wait_for_timeout(35000)
                ok("429: nobody asks again during its rest, and there is no price of now of any", len(asked()) == n and not some())
                binance()
                g.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now=''])", timeout=90000)
                keep = now["at"]
                g.goto("about:blank")
                time.sleep(11)
                mid = datetime.fromtimestamp((int(keep.timestamp()) // DAY + 1) * DAY, UTC)
                clock(mid - timedelta(seconds=12))
                binance()
                start = time.time()
                g.goto(f"{B}/?color=cambio7")
                g.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now=''])")
                was, sight = some() if "faltan 4" in g.inner_text("[data-tile=BTCUSDT]") else 0, []
                while time.time() - start < 14.5:
                    sight.append((time.time() - start, some()))
                    g.wait_for_timeout(100)
                ok("at 00:00 UTC the 29 prices of the candle that closes go at once", was == 29 and not [x for x in sight if 12.6 < x[0] and x[1]] and [x for x in sight if x[0] < 11.5 and x[1] == 29])
                print(sight[-25:]) if c.bad else None
                clock(mid + timedelta(seconds=16))
                binance()
                g.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now=''])", timeout=40000)
                t0 = time.time()
                while "faltan 5" not in g.inner_text("[data-tile=BTCUSDT]") and time.time() - t0 < 70:
                    g.wait_for_timeout(300)
                ok(f"and those of the new one come by themselves. In {time.time() - t0:.0f} s more the page counts one candle more that is missing, from 4 to 5, and the closes wait for the job of Build", time.time() - t0 < 66 and some() == 29 and g.locator("[data-tile=BTCUSDT] [data-close]").get_attribute("data-close") == data["BTCUSDT", "4h"][1][-1][4])
                clock(keep)
                binance()
                g.goto(f"{B}/?color=cambio7")
                g.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now=''])", timeout=40000)
                g.wait_for_timeout(900)

                # --- Binance fails; then the database
                closes = [x.get_attribute("data-close") for x in g.locator("[data-tile] [data-close]").all()]
                binance(mode=500)
                t0 = time.time()
                while g.locator("[data-tile] [data-now]:not([data-now=''])").count() and time.time() - t0 < 40:
                    g.wait_for_timeout(200)
                ok(f"Binance fails: no price of now in any, in {time.time() - t0:.0f} s, and the closes stay", time.time() - t0 < 38 and "precio actual no disponible" in g.inner_text("main") and closes == [x.get_attribute("data-close") for x in g.locator("[data-tile] [data-close]").all()])
                binance()
                g.wait_for_selector("[data-tile=BTCUSDT] [data-now]:not([data-now=''])", timeout=40000)
                on(PORT=1)
                back()
                m = g.inner_text("main")
                ok("the database stops answering: 'Sin conexión', no figure as if it were good", "Sin conexión desde las" in m and "Al día" not in m and not re.search(r"[+−]\d+\.\d%", m) and g.inner_text("[data-tile=BTCUSDT] [data-close]") == "—")
                g.goto(f"{B}/activo?activo=BTCUSDT")
                g.wait_for_timeout(1500)
                ok("the asset page opened without a database: 'Sin conexión', and no figure", "Sin conexión" in g.inner_text("main") and not re.search(r"\d,\d{3}\.\d", g.inner_text("main")))
                on()
                g.wait_for_selector("[data-side='4h'] canvas", timeout=30000)
                clock(now["at"] - timedelta(days=3))
                g.goto(f"{B}/")
                g.wait_for_selector("[data-tile]")
                g.wait_for_timeout(1200)
                ok("a clock that is behind: no price, neither the closed one nor the one of now", "Reloj atrasado" in g.inner_text("[data-tile=BTCUSDT]") and g.inner_text("[data-tile=BTCUSDT] [data-close]") == "—" and not g.locator("[data-tile] [data-now]:not([data-now=''])").count() and "El reloj va por detrás" in g.inner_text("[data-kpi='Última descarga']"))
                clock(now["at"] + timedelta(days=3))
                binance()

                # --- sizes, light and dark, keyboard
                wide = []
                for theme in ("dark", "light"):
                    ctx.add_cookies([dict(name="theme", value=theme, url=B)])
                    for size in (360, 768, 1024, 1512, 2560):
                        g.set_viewport_size(dict(width=size, height=950))
                        for path in ("/", "/?vista=tabla", "/activo?activo=PEPEUSDT"):
                            g.goto(B + path)
                            g.wait_for_selector("[data-tile],[data-row],[data-side='1d'] canvas")
                            g.wait_for_timeout(300)
                            if g.evaluate("document.documentElement.scrollWidth") > size:
                                wide.append((theme, size, path))
                cut = []
                for size in (360, 768, 1024, 1280, 1512, 1920):
                    g.set_viewport_size(dict(width=size, height=950))
                    g.goto(B + "/")
                    g.wait_for_selector("[data-tile=SHIBUSDT] [data-now]:not([data-now=''])", timeout=40000)
                    cut += [(size, x) for x in g.evaluate("[...document.querySelectorAll('[data-tile] span, [data-kpi] *')].filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display === 'block').map(e => e.textContent)")]
                ok("no price is cut in the map, in six widths", not cut)
                print(cut[:5]) if cut else None
                ok("five widths, dark and light, three pages: nothing is wider than the screen", not wide)
                print(wide) if wide else None
                g.set_viewport_size(dict(width=1512, height=950))
                g.goto(f"{B}/?vista=tabla")
                g.wait_for_selector("[data-row]")
                g.focus("th button:text-is('24 h')")
                g.keyboard.press("Enter")
                g.wait_for_timeout(200)
                ok("the keyboard orders the table", "orden=cambio24" in g.url)
                ok("no page had an error, and nothing was asked to another site", not errors and not [u for u in seen if u.startswith("http") and not u.startswith(B)])
                print(errors[:3]) if errors else None
                written = log.read_text()
                ok("neither the key, the address nor the user in the log", not [x for x in (secret, str(host), "sultan_web", "WEB_DB") if x in written])
                if "PICTURES" in os.environ:
                    for name, path in (("market", "/"), ("table", "/?vista=tabla"), ("asset", "/activo?activo=BTCUSDT")):
                        g.goto(B + path)
                        g.wait_for_timeout(2500)
                        g.screenshot(path=f"{os.environ['PICTURES']}/{name}.jpg", type="jpeg", quality=85, full_page=True)
                    g.set_viewport_size(dict(width=390, height=844))
                    for name, path in (("phone_market", "/"), ("phone_asset", "/activo?activo=BTCUSDT")):
                        g.goto(B + path)
                        g.wait_for_timeout(2500)
                        g.screenshot(path=f"{os.environ['PICTURES']}/{name}.jpg", type="jpeg", quality=85)
                b.close()
            q.execute("SELECT count(*) FILTER (WHERE close = ANY(%s::numeric[])) FROM market.candles WHERE open_time >= %s", ([prices[p] for p in pairs], iso(t_)))
            ok("no provisional price was written", q.fetchone()[0] == 0)
        finally:
            os.killpg(web.pid, signal.SIGTERM)
            web.wait()
    print("with problems" if c.bad else "all good")
    return int(c.bad)


if __name__ == "__main__":
    sys.exit(main())
