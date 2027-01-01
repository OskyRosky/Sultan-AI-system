"""Volume with real candles, on a DISPOSABLE server and with a FALSE Binance. Nobody reaches the real one, nor the owner's database.

  python3 -B check_volume.py --files DIR     the files of candles of Binance, as in check_real.py. Exit code 1 if anything fails.

The mean is worked out by the code of Build, indicators.py, as it is, over this disposable database. Everything that the page says is worked out again here, from the files, in another way.
"""
import io, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT, REPO = HERE.parent, HERE.parents[3]
sys.path[:0] = [str(ROOT.parent / "database"), str(HERE)]
import check_prices as c  # noqa: E402
import disposable as d  # noqa: E402
import check_real as r  # noqa: E402

sys.path.insert(0, str(d.ENGINE / "market"))
import indicators  # noqa: E402  of Build, only used

UTC, B, STEP, DAY, ok, get, iso, group = timezone.utc, r.B, c.STEP, 86400, c.ok, r.get, r.iso, r.group
RULE, LEAST = "V2/99 History/V2_D2_RULE_1_0.md", 1.5
T, BASE, USDT, N, STATE = 0, 5, 6, 7, 8                                         # of a row of a file
WORDS = r"Alcista|Bajista|Soporte|Resistencia|Emitida|Verificada|confirmada por|válid|compra|vende|nventad|SINTÉTIC|oportunidad|recom(?!ienda nada)"


def means(rows):
    """Of the 20 rows before, as the rule says. Another way than the one of Build: one by one."""
    v = [float(x[BASE]) for x in rows]
    return [None if i < 20 else sum(v[i - 20:i]) / 20 for i in range(len(rows))]


def place(rows, i, k):
    """One by one, with decimals: how many of the 365 days before are less, and how many the same."""
    mine, before = Decimal(rows[i][k]), [Decimal(x[k]) for x in rows[:i] if x[T] >= rows[i][T] - 365 * DAY and x[STATE] == "c"]
    return sum(x < mine for x in before), sum(x == mine for x in before), len(before)


def told(rows, i, k, tf):
    below, same, n = place(rows, i, k)
    if rows[0][T] > rows[i][T] - 365 * DAY:
        return "Sin un año de historia"
    if n < 365 * DAY // STEP[tf] * .95:
        return "Faltan velas de su año anterior"
    say = f"Más alto que las {n:,} velas" if below == n else f"Ninguna de las {n:,} velas" if below == 0 else f"Más alto que el {below * 100 // n}% de las {n:,} velas" if below * 100 // n else f"Más alto que menos del 1% de las {n:,} velas"
    return say + ("|" + f"Igual que {same}" if same else "")


def total(rows, tf, days, k):
    at, last = {x[T]: x for x in rows if x[STATE] == "c"}, [x for x in rows if x[STATE] == "c"][-1][T]
    some = [at.get(last - j * STEP[tf]) for j in range(days * DAY // STEP[tf])]
    return sum(Decimal(x[k]) for x in some) if all(some) else None


def main():
    data = c.source(sys.argv[sys.argv.index("--files") + 1])
    data = {k: (m, [tuple(x) for x in rows]) for k, (m, rows) in data.items()}
    pairs, last = sorted({p for p, _ in data}), max(x[-1][0] for (_, tf), (_, x) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + 14400, UTC) + timedelta(minutes=15)
    with d.server() as connect, tempfile.TemporaryDirectory() as home:
        connect().cursor().execute("CREATE DATABASE prices")
        db = connect("prices")
        q = db.cursor()
        q.execute((d.ENGINE / "market/schema.sql").read_text(encoding="utf-8"))

        def run(end):
            q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', %s, %s) RETURNING run_id", (end - timedelta(minutes=1), end))
            return q.fetchone()[0]
        one = run(at - timedelta(minutes=8))
        for p in pairs:
            q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s)", (p, data[p, "4h"][0]))
        for (pair, tf), (market, rows) in data.items():
            q.copy_expert("COPY market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) FROM STDIN", io.StringIO("".join(f"{pair}\t{market}\t{tf}\t{iso(x[0])}\t" + "\t".join(x[1:8]) + f"\t{one}\t{at.isoformat()}\n" for x in rows)))

        def build():
            """The indicators of Build, by its own code, on a connection of its own to this disposable server."""
            mine = connect("prices")
            mine.autocommit = False
            n = indicators.update(mine)
            mine.commit()
            left = indicators.missing(mine)
            mine.close()
            return n, left
        q.execute("VACUUM ANALYZE market.candles")
        t0 = time.time()
        wrote, left = build()
        ok(f"the code of Build works out the means of the 58 series, as it is: {wrote:,} rows in {time.time() - t0:.0f} s", not left and wrote == sum(len(x) for _, x in data.values()))
        for n in ("roles.sql", "prices.sql"):
            q.execute((d.HERE / n).read_text(encoding="utf-8"))
        q.execute("VACUUM ANALYZE")
        now = {"at": at, "shift": 0}

        def clock(x):
            now.update(at=x, shift=round(x.timestamp() * 1000 - time.time() * 1000))
            d.set_clock(q, x)
        fake, log, key, rule = Path(home) / "binance.json", Path(home) / "log", Path(home) / "_local/web/database.env", Path(home) / RULE
        rule.parent.mkdir(parents=True)
        shutil.copy(REPO / RULE, rule)
        shutil.copy(REPO / "V2/99 History/MASTER_STATUS.md", rule.parent)
        clock(at)
        huge = dict(base="999999999999.00000000", usdt="999999999999999.00000000")      # the candle in progress, with more volume than anything: it must not enter anywhere
        fake.write_text(json.dumps({"shift": now["shift"], **huge}))
        secret = "only-for-this-test-" + os.urandom(8).hex()
        q.execute("ALTER ROLE sultan_web PASSWORD %s", (secret,))
        q.execute("SHOW unix_socket_directories")
        host = q.fetchone()[0]
        key.parent.mkdir(parents=True)
        key.write_text("".join(f"WEB_DB_{k}={v}\n" for k, v in {"HOST": host, "PORT": d.PORT, "NAME": "prices", "USER": "sultan_web", "PASSWORD": secret}.items()))
        key.chmod(0o600)
        web = subprocess.Popen(["node", "--require", str(HERE / "fake_binance.cjs"), str(ROOT / "node_modules/next/dist/bin/next"), "start", "-H", "127.0.0.1", "-p", "3096"], cwd=ROOT, env={**os.environ, "SULTAN_REPO": home, "FAKE_BINANCE": str(fake)}, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(80):
                try:
                    get("prices")
                    break
                except Exception:
                    time.sleep(.25)
            # --- 1. the source, in the 58 series, from the first candle to the last one
            mean, odd, count = {}, [], 0
            for (pair, tf), (market, rows) in data.items():
                mean[pair, tf] = means(rows)
                got, before = [], None
                while True:
                    p = get(f"candles?pair={pair}&timeframe={tf}&count=1000" + (f"&before={before}" if before else ""))["data"]
                    got[:0] = list(zip(p["t"], p["base"], p["usdt"], p["trades"], p["mean"]))
                    if not p["earlier"]:
                        break
                    before = p["t"][0]
                count += len(got)
                if len(got) != len(rows) or any(a[0] != x[T] or Decimal(a[1]) != Decimal(x[BASE]) or Decimal(a[2]) != Decimal(x[USDT]) or a[3] != int(x[N]) or ((a[4] is None) != (m is None)) or (m is not None and abs(a[4] - m) > 1e-9 * max(1, m)) for a, x, m in zip(got, rows, mean[pair, tf])):
                    odd.append((pair, tf))
            ok(f"1. coins, USDT, trades and the mean of Build, of the 58 series, whole: {count:,} candles. The mean, worked out again one by one from the 20 before", not odd)
            print(odd[:5]) if odd else None
            near = [(pair, tf, x[T]) for (pair, tf), (_, rows) in data.items() for x, m in zip(rows, mean[pair, tf]) if m and abs(float(x[BASE]) / m - LEAST) < 1e-9]
            high = lambda pair, tf, a, z: sum(1 for x, m in zip(data[pair, tf][1], mean[pair, tf]) if a <= x[T] <= z and x[STATE] == "c" and m and float(x[BASE]) / m >= LEAST)
            ok(f"2. the number is read from the document of the rule: {LEAST}. None of the {count:,} is at a hair of it ({len(near)})", get("methodology/volume")["data"] == {"minimum": LEAST, "file": RULE} and not near)
            with sync_playwright() as w:
                b = w.chromium.launch()
                ctx = b.new_context(viewport=dict(width=1512, height=1000))
                ctx.add_cookies([dict(name="view", value="operational", url=B)])
                g, errors = ctx.new_page(), []
                g.on("pageerror", lambda e: errors.append(str(e)))
                S = lambda tf: f"[data-side='{tf}'] "
                tool = lambda s, k: g.get_attribute(f"{s}[data-volume-tools]", k)
                unit = lambda s, n: (g.click(f"{s}[aria-label='Unidad del volumen'] button >> nth={n}"), g.wait_for_timeout(120))
                listed = lambda s: [(int(x.get_attribute("data-candle")), x.get_attribute("data-volume")) for x in g.locator(f"{s}[data-top] button").all()]

                def best(pair, tf, a, z, k):
                    rows, m = data[pair, tf][1], mean[pair, tf]
                    some = [(float(x[BASE]) / m[i] if k == "times" else Decimal(x[k]), -x[T]) for i, x in enumerate(rows) if a <= x[T] <= z and x[STATE] == "c" and (k != "times" or m[i])]
                    return [(-t, v) for v, t in sorted(some, reverse=True)[:10]]

                def sight(s):
                    """Openings of the first and of the last candle that are in sight, as the page rounds them: worked out from how many it says that there are, and the last one."""
                    return int(tool(s, "data-from")), int(tool(s, "data-to"))
                # --- the asset page of the 29
                odd, wide_ = [], 0
                for pair in pairs if not os.environ.get("QUICK") else pairs[:2]:
                    g.goto(f"{B}/activo?activo={pair}")
                    for tf in ("4h", "1d"):
                        rows, s = data[pair, tf][1], S(tf)
                        g.wait_for_selector(s + "[data-place-year]", timeout=20000)
                        for _ in range(100):
                            if not re.search("Trayendo", g.inner_text(s)):
                                break
                            g.wait_for_timeout(100)
                        m = mean[pair, tf][-1]
                        a, z = sight(s)
                        text = g.inner_text(s + "[data-against]").replace("\n", " ")
                        want = told(rows, len(rows) - 1, BASE, tf)
                        good = all(x in text for x in want.split("|")) and abs(float(g.get_attribute(s + "[data-times]", "data-times")) - float(rows[-1][BASE]) / m) < 1e-9 and int(tool(s, "data-high")) == high(pair, tf, a, z) and g.locator(s + f"[data-ohlcv] [title='Número de operaciones: {int(rows[-1][N])}']").locator("b").inner_text() == f"{int(rows[-1][N]):,}"
                        wide_ += high(pair, tf, a, z)
                        odd += [] if good else [(pair, tf, text, want, tool(s, "data-high"), high(pair, tf, a, z))]
                    for n, k in ((1, USDT), (2, "times"), (0, BASE)):                # the selector is one for the two charts
                        unit(S("4h"), n)
                        for tf in ("4h", "1d"):
                            s = S(tf)
                            if g.get_attribute(s + "button:has-text('Las 10 mayores')", "aria-expanded") == "false":
                                g.click(s + "button:has-text('Las 10 mayores')")
                                g.wait_for_timeout(80)
                            a, z = sight(s)
                            want, got = best(pair, tf, a, z, k), listed(s)
                            same = [x[0] for x in want] == [x[0] for x in got] and all(abs(float(x[1]) - y[1]) < 1e-9 if k == "times" else Decimal(x[1]) == y[1] for x, y in zip(got, want))
                            odd += [] if same and len(got) == 10 and tool(s, "data-unit") == ("base", "usdt", "times")[n] else [(pair, tf, n, got[:3], want[:3])]
                            if k == USDT and not all(x in g.inner_text(s + "[data-against]").replace("\n", " ") for x in told(data[pair, tf][1], len(data[pair, tf][1]) - 1, USDT, tf).split("|")):
                                odd.append((pair, tf, "place in USDT"))
                ok(f"2, 3 and 4. {2 if os.environ.get('QUICK') else len(pairs)} asset pages, 4h and 1D: times its mean, {wide_:,} marked candles in sight, the place in its year, in coins and in USDT, the ten biggest in the three units, and the trades", not odd)
                print(odd[:3]) if odd else None
                # --- Precios: the three units, the whole history, and older candles
                odd = []
                for pair, tf, period in (("BTCUSDT", "4h", "Todo"), ("BTCUSDT", "1d", "Todo"), ("XMRUSDT", "4h", "6M"), ("PEPEUSDT", "4h", "3M"), ("SHIBUSDT", "1d", "Todo")):
                    g.goto(f"{B}/precios?activo={pair}&marco={tf}")
                    g.wait_for_selector("canvas")
                    g.click(f"[aria-label='Rango'] button:text-is('{period}')")
                    for _ in range(150):
                        g.wait_for_timeout(100)
                        if not g.locator("[data-said]").count() and (period != "Todo" or "completa" in g.inner_text("[data-held]")):
                            break
                    g.wait_for_timeout(300)
                    if not g.locator("[data-top]").count():
                        g.click("button:has-text('Las 10 mayores')")
                        g.wait_for_timeout(150)
                    a, z = sight("")
                    if period == "Todo" and a != data[pair, tf][1][0][T]:
                        odd.append((pair, tf, "not whole", a))
                    if int(tool("", "data-high")) != high(pair, tf, a, z) or int(tool("", "data-in-sight")) != sum(1 for x in data[pair, tf][1] if a <= x[T] <= z):
                        odd.append((pair, tf, tool("", "data-high"), high(pair, tf, a, z)))
                    for n, k in ((1, USDT), (2, "times"), (0, BASE)):
                        unit("", n)
                        want, got = best(pair, tf, a, z, k), listed("")
                        if [x[0] for x in want] != [x[0] for x in got]:
                            odd.append((pair, tf, n, got[:3], want[:3]))
                    if g.locator("[data-place-year]").count():
                        odd.append("a place in Precios, that is only for the asset page")
                ok("2 and 4. Precios, with the whole history too: marks and ten biggest", not odd)
                print(odd[:3]) if odd else None
                t0 = time.time()
                unit("", 2)
                ok(f"7. SHIB 1D whole: another unit in {time.time() - t0:.1f} s", time.time() - t0 < 2)
                unit("", 0)
                # one click goes to the candle
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("canvas")
                g.wait_for_timeout(500)
                g.click("button:has-text('Las 10 mayores')")
                third = listed("")[2]
                seen = g.inner_text("[data-period]")
                g.click("[data-top] button >> nth=2")
                g.wait_for_selector("[data-over=cursor]")
                row = next(x for x in data["BTCUSDT", "4h"][1] if x[T] == third[0])
                line = g.inner_text("[data-ohlcv]").replace("\n", " ")
                ok("4. one click in the list points at that candle, with its figures, and what is in sight does not move", g.get_attribute("[data-ohlcv]", "data-open") == str(third[0]) and group(row[BASE]) in line and group(row[USDT]) in line and g.inner_text("[data-period]") == seen and g.get_attribute("[data-over=cursor]", "data-at") == str(third[0]))
                g.keyboard.press("Tab")
                g.keyboard.press("Enter")
                g.wait_for_timeout(200)
                ok("7. and with the keyboard, the next one", g.get_attribute("[data-ohlcv]", "data-open") == str(listed("")[3][0]))
                # --- 3. an older candle against the year before it, and nothing later
                s, rows = S("4h"), data["BTCUSDT", "4h"][1]
                g.goto(f"{B}/activo?activo=BTCUSDT")
                g.wait_for_selector(s + "[data-place-year]")
                odd = []
                for day in ("2024-03-14", "2021-05-19", "2019-02-08", "2018-02-05", "2017-09-15"):
                    if not g.locator(s + "[data-goto]").count():
                        g.click(s + "[aria-label='Ir a una fecha']")
                    g.fill(s + "[name=day]", day)
                    g.click(s + "[data-goto] button")
                    g.wait_for_timeout(300)
                    g.wait_for_selector(s + "[data-over=cursor]", timeout=20000)
                    for _ in range(150):
                        g.wait_for_timeout(100)
                        if g.locator(s + "[data-place-year]").count() and not re.search("Trayendo", g.inner_text(s)):
                            break
                    i = next(i for i, x in enumerate(rows) if x[T] == int(g.get_attribute(s + "[data-ohlcv]", "data-open")))
                    text, want = g.inner_text(s + "[data-against]").replace("\n", " "), told(rows, i, BASE, "4h")
                    odd += [] if all(x in text for x in want.split("|")) else [(day, text, want)]
                ok("3. five older candles, each one against the year before it. With less than a year, it is said, and no place is given", not odd and "Sin un año de historia" in told(rows, i, BASE, "4h"))
                print(odd) if odd else None
                # --- 5. the candle in progress, that has more volume than any other one
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                g.wait_for_selector("[data-live=on]")
                g.click("button:has-text('Las 10 mayores')")
                was = tool("", "data-high"), listed("")
                g.focus(".chart")
                g.keyboard.press("End")
                g.wait_for_timeout(300)
                k = g.locator(".chart").bounding_box()
                prov = False
                for x in range(0, 300):
                    g.mouse.move(k["x"] + k["width"] - 76 - x, k["y"] + 120)
                    g.wait_for_timeout(20)
                    if g.locator("[data-ohlcv][data-forming]").count():
                        prov = "Esta vela no se compara" in g.inner_text("[data-against]") and "999,999,999,999" in g.inner_text("[data-ohlcv]") and not g.locator("[data-times]").count()
                        break
                g.mouse.move(5, 5)
                g.goto(f"{B}/?vista=tabla")
                g.wait_for_selector("[data-row]")
                g.wait_for_timeout(2500)
                sums = [(p, x.get_attribute("data-sum")) for p in pairs for x in g.locator(f"[data-row={p}] [data-traded]").all()]
                ok("5. the candle in progress has its volume, and it is neither marked, in the list, compared nor added up", prov and was[1][0][0] != 0 and all(float(x[1]) < 9e14 for x in sums) and all(t <= rows[-1][T] for t, _ in was[1]))
                
                # --- 4. Market
                odd = []
                for tf in ("4h", "1d"):
                    g.goto(f"{B}/?vista=tabla&marco={tf}")
                    g.wait_for_selector("[data-row]")
                    for _ in range(100):
                        if "Calculando" not in g.inner_text("main"):
                            break
                        g.wait_for_timeout(200)
                    for p in pairs:
                        for name, days in (("week", 7), ("month", 30)):
                            e = total(data[p, tf][1], tf, days, USDT)
                            got = g.get_attribute(f"[data-row={p}] [data-traded={name}]", "data-sum")
                            if Decimal(got or 0) != (e or 0) or r.percent is None:
                                odd.append((p, tf, name, got, e))
                            if f"{total(data[p, tf][1], tf, days, BASE).normalize():,f}" not in (g.get_attribute(f"[data-row={p}] [data-traded={name}]", "title") or "").replace(".00 ", " "):
                                odd.append((p, tf, name, "coins", g.get_attribute(f"[data-row={p}] [data-traded={name}]", "title")))
                    for column, days in (("Vol. 7 días", 7), ("Vol. 30 días", 30)):
                        g.click(f"th button:has-text('{column}')")
                        g.wait_for_timeout(200)
                        if [x.get_attribute("data-row") for x in g.locator("[data-row]").all()] != sorted(pairs, key=lambda p: -total(data[p, tf][1], tf, days, USDT)):
                            odd.append((tf, column, "order"))
                ok("4. Market: 7 and 30 days of the 29, in 4h and 1D, in USDT and in coins, digit by digit, and its order", not odd and "Volumen en USDT, hasta ese cierre" in g.inner_text("thead"))
                print(odd[:4]) if odd else None
                # --- 6. units and words
                text = ""
                for path in ("/?vista=tabla", "/activo?activo=ETHUSDT", "/precios?activo=ETHUSDT&marco=4h"):
                    g.goto(B + path)
                    g.wait_for_timeout(2500)
                    for x in g.locator("button:has-text('Las 10 mayores')").all():
                        x.click()
                    for n in (range(3) if path[1] != "?" else [0]):
                        if path[1] != "?":
                            g.locator("[aria-label='Unidad del volumen']").first.locator("button").nth(n).click()
                            g.wait_for_timeout(200)
                            part = g.locator("[data-volume-name]").first.inner_text()
                            if ("Volumen en ETH", "Volumen en USDT", "Veces su media")[n] not in part:
                                text += " WITHOUT UNIT "
                        text += g.inner_text("main")
                ok("6. the unit is always in sight; and neither a word of signals nor of advice. The mark says that it is not a signal", "WITHOUT UNIT" not in text and not re.search(WORDS, text, re.I) and "No es una señal" in text and "En USDT no hay línea ni marcas" in text)
                print(re.findall(".{30}(?:" + WORDS + ").{30}", text, re.I)[:5]) if re.search(WORDS, text, re.I) else None
                # --- pointing at one candle or another does not move the chart
                moved = []
                for path in ("/activo?activo=BTCUSDT", "/activo?activo=SHIBUSDT", "/activo?activo=PEPEUSDT", "/activo?activo=XMRUSDT", "/precios?activo=SHIBUSDT&marco=1d"):
                    g.goto(B + path)
                    g.wait_for_selector("canvas")
                    g.wait_for_timeout(900)
                    for k in range(g.locator(".chart").count()):
                        z = g.locator(".chart").nth(k).bounding_box()
                        tall = set()
                        for x in range(10, int(z["width"]) - 80, 9):
                            g.mouse.move(z["x"] + x, z["y"] + 90)
                            g.wait_for_timeout(12)
                            tall.add(round(g.locator(".chart").nth(k).bounding_box()["y"]))
                        moved += [] if len(tall) == 1 else [(path, k, sorted(tall))]
                ok("7. pointing at one candle or another does not move the chart", not moved)
                print(moved) if moved else None
                # --- while the page opens: nothing is said to have failed, and the chart does not move when its year comes
                def slow(r):
                    time.sleep(.7)
                    r.continue_()
                g.route(re.compile("methodology/volume|before="), slow)
                said, places = set(), set()
                g.goto(f"{B}/activo?activo=ETHUSDT")
                g.wait_for_selector(s + "canvas")
                for _ in range(120):
                    said.add(g.inner_text("main"))
                    places.add(round(g.locator(s + ".chart").bounding_box()["y"]))
                    if g.locator(s + "[data-place-year]").count() and "Más alto" in g.inner_text(s + "[data-place-year]") and "Llega a 1.50" in g.inner_text(s + "[data-legend]:visible"):
                        break
                    g.wait_for_timeout(50)
                g.unroute(re.compile("methodology/volume|before="))
                text = " ".join(said)
                ok("7. while it opens, nothing is said to have failed, and the chart does not move when the year comes", "no se pudo" not in text.lower() and "Trayendo su año anterior" in text and "Llega a 1.50" in text and len(places) == 1)
                print(places) if len(places) > 1 else None
                # --- 7. widths, themes and a finger
                wide = []
                for theme in ("dark", "light"):
                    ctx.add_cookies([dict(name="theme", value=theme, url=B)])
                    for size in (360, 768, 1024, 1512, 2560):
                        g.set_viewport_size(dict(width=size, height=950))
                        for path in ("/?vista=tabla", "/precios?activo=PEPEUSDT&marco=4h", "/activo?activo=PEPEUSDT"):
                            g.goto(B + path)
                            g.wait_for_selector("[data-row],canvas")
                            g.wait_for_timeout(500)
                            for x in g.locator("button:has-text('Las 10 mayores')").all():
                                x.click()
                            if g.evaluate("document.documentElement.scrollWidth") > size or any(x.bounding_box()["height"] < 250 for x in g.locator(".chart").all()):
                                wide.append((theme, size, path))
                ok("7. five widths, dark and light, with the list open: nothing is wider than the screen, and the chart keeps its place", not wide)
                print(wide) if wide else None
                t = b.new_context(viewport=dict(width=390, height=844), has_touch=True, is_mobile=True)
                t.add_cookies([dict(name="view", value="operational", url=B)])
                h = t.new_page()
                h.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                h.wait_for_selector("canvas")
                h.wait_for_timeout(600)
                h.tap("button:text-is('Veces su media')")
                h.tap("button:has-text('Las 10 mayores')")
                h.wait_for_timeout(200)
                h.locator("[data-top] button").nth(1).tap()
                h.wait_for_timeout(300)
                ok("7. with a finger, on a phone: the unit, the list and a candle", h.get_attribute("[data-volume-tools]", "data-unit") == "times" and h.get_attribute("[data-ohlcv]", "data-open") == h.locator("[data-top] button").nth(1).get_attribute("data-candle"))
                t.close()
                if "PICTURES" in os.environ:
                    g.set_viewport_size(dict(width=1512, height=1000))
                    for theme, name, path in (("dark", "v_asset", "/activo?activo=BTCUSDT"), ("light", "v_precios", "/precios?activo=ETHUSDT&marco=4h"), ("dark", "v_table", "/?vista=tabla&orden=volumen30&dir=desc")):
                        ctx.add_cookies([dict(name="theme", value=theme, url=B)])
                        g.goto(B + path)
                        g.wait_for_timeout(3000)
                        if name == "v_precios":
                            g.click("button:text-is('Veces su media')")
                            g.click("button:has-text('Las 10 mayores')")
                            g.click("[data-top] button >> nth=0")
                            g.mouse.move(5, 5)
                            g.wait_for_timeout(300)
                        g.screenshot(path=f"{os.environ['PICTURES']}/{name}.jpg", type="jpeg", quality=85, full_page=True)
                    g.click("body", position=dict(x=2, y=2))
                # --- a download: another candle, one more that is read once, and one that goes away
                g.set_viewport_size(dict(width=1512, height=1000))
                g.goto(f"{B}/activo?activo=ETHUSDT")
                g.wait_for_selector(s + "[data-place-year]")
                t_ = last + 14400
                clock(datetime.fromtimestamp(t_ + 2 * 14400, UTC) + timedelta(minutes=12))
                fake.write_text(json.dumps({"shift": now["shift"], **huge}))
                two = run(now["at"] - timedelta(minutes=1))
                for p in pairs:
                    o, v = data[p, "4h"][1][-1][4], f"{sum(float(x[BASE]) for x in data[p, '4h'][1][-20:]) / 20 * 1.7:.8f}"
                    for k, conf in ((0, now["at"]), (1, None)):
                        x = (t_ + k * 14400, o, o, o, o, v if k == 0 else "88888888888.5", "1000.25", "7", "c" if k == 0 else "p")
                        q.execute("INSERT INTO market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) VALUES (%s" + ", %s" * 12 + ")", (p, data[p, "4h"][0], "4h", iso(x[0]), *x[1:8], two, conf))
                        data[p, "4h"][1].append(x)
                q.execute("DELETE FROM market.indicators WHERE pair = 'LINKUSDT' AND timeframe = '4h' AND open_time = %s", (iso(last - 20 * 14400),))
                build()
                q.execute("DELETE FROM market.indicators WHERE pair = 'DOTUSDT' AND timeframe = '4h'")
                for p in pairs:
                    mean[p, "4h"] = means(data[p, "4h"][1])
                odd = []
                for p in ("ETHUSDT", "XMRUSDT", "SOLUSDT"):
                    g.goto(f"{B}/activo?activo={p}")
                    g.wait_for_selector(s + "[data-against]", timeout=20000)
                    g.wait_for_timeout(1800)
                    rows = data[p, "4h"][1]
                    g.focus(s + ".chart")
                    g.keyboard.press("ArrowLeft")                       # the last one, that was read once
                    g.wait_for_timeout(250)
                    a = g.inner_text(s + "[data-against]")
                    g.keyboard.press("ArrowLeft")
                    g.wait_for_timeout(250)
                    z, want = g.inner_text(s + "[data-against]").replace("\n", " "), told(rows, len(rows) - 2, BASE, "4h")
                    g.click(s + "button:has-text('Las 10 mayores')") if g.get_attribute(s + "button:has-text('Las 10 mayores')", "aria-expanded") == "false" else None
                    g.wait_for_timeout(150)
                    if "Sin confirmar: no se compara" not in a or "%" in a or not all(x in z for x in want.split("|")) or "1.70 veces su media" not in z or any(t == rows[-1][T] for t, _ in listed(s)):
                        odd.append((p, a, z, want))
                ok("3 and 5. a new candle is marked and placed against its year; one that was read once is not compared, nor in the list, although its volume is the biggest", not odd)
                print(odd[:2]) if odd else None
                g.goto(f"{B}/activo?activo=DOTUSDT")
                g.wait_for_selector(s + "canvas")
                g.wait_for_timeout(1500)
                x = g.inner_text(s + "[data-volume-tools]").replace("\n", " ")
                g.click(s + "button:text-is('Veces su media')")
                g.wait_for_timeout(200)
                g.click(s + "button:has-text('Las 10 mayores')") if g.get_attribute(s + "button:has-text('Las 10 mayores')", "aria-expanded") == "false" else None
                g.wait_for_timeout(200)
                ok("without the mean of Build: it is said, nothing is marked nor listed as times, and no other mean is worked out", tool(s, "data-high") == "0" and not listed(s) and ("no tiene media" in x or "Sin confirmar" in x) and "Ninguna vela a la vista se puede comparar" in g.inner_text(s + "[data-volume-tools]"))
                unit(s, 0)
                # --- 4. one candle is missing: no sum
                q.execute("DELETE FROM market.indicators WHERE pair = 'ADAUSDT' AND timeframe = '4h' AND open_time = %s", (iso(last - 10 * DAY),))
                q.execute("DELETE FROM market.candles WHERE pair = 'ADAUSDT' AND timeframe = '4h' AND open_time = %s", (iso(last - 10 * DAY),))
                run(now["at"])
                g.goto(f"{B}/?vista=tabla&orden=volumen30&dir=desc")
                g.wait_for_selector("[data-row]")
                for _ in range(60):
                    g.evaluate("dispatchEvent(new Event('focus'))")
                    g.wait_for_timeout(500)
                    if "Falta 1 vela" in g.inner_text("[data-row=ADAUSDT]") and "Calculando" not in g.inner_text("table"):
                        break
                x = g.locator("[data-row]").all()
                ok("4. with one candle missing there is no sum of 30 days, it is said, and it goes to the end; the one of 7 days, that is whole, stays", "Falta 1 vela" in g.inner_text("[data-row=ADAUSDT] [data-traded=month]") and g.get_attribute("[data-row=ADAUSDT] [data-traded=month]", "data-sum") == "" and Decimal(g.get_attribute("[data-row=ADAUSDT] [data-traded=week]", "data-sum")) == total(data["ADAUSDT", "4h"][1], "4h", 7, USDT) and x[-1].get_attribute("data-row") == "ADAUSDT")
                # --- 2. the document
                for what, change in (("changed by one letter", lambda: rule.write_bytes(rule.read_bytes().replace(b"at least 1.5 times", b"at least 1.4 times"))), ("taken away", rule.unlink)):
                    change()
                    g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                    g.wait_for_selector("canvas")
                    g.wait_for_timeout(900)
                    ok(f"2. the document of the rule, {what}: no number, and nothing is marked", get("methodology/volume")["data"]["minimum"] is None and tool("", "data-high") == "0" and "no se pudo leer" in g.inner_text("[data-legend]:visible"))
                ok("no page had an error", not errors)
                print(errors[:3]) if errors else None
                b.close()
        finally:
            os.killpg(web.pid, signal.SIGTERM)
            web.wait()
    print("with problems" if c.bad else "all good")
    return int(c.bad)


if __name__ == "__main__":
    sys.exit(main())
