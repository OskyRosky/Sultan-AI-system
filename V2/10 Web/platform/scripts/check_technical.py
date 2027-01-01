"""The technical measures with real candles, on a DISPOSABLE server and with a FALSE Binance. Nobody reaches the real one, nor the owner's database.

  python3 -B check_technical.py --files DIR     the files of candles of Binance, as in check_real.py. Exit code 1 if anything fails.

They are calculated by the code of Build, indicators.py, as it is, and read through database/indicators.sql. Everything that the page says is worked out again here, from the files, in another way.
"""
import hashlib, io, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT, REPO = HERE.parent, HERE.parents[3]
sys.path[:0] = [str(ROOT.parent / "database"), str(HERE)]
import check_prices as c  # noqa: E402
import disposable as d  # noqa: E402
import check_real as r  # noqa: E402
import test_indicators as m  # noqa: E402  only its other way of calculating

sys.path.insert(0, str(d.ENGINE / "market"))
import indicators  # noqa: E402  of Build, only used

UTC, B, STEP, ok, get, iso = timezone.utc, r.B, c.STEP, c.ok, r.get, r.iso
IDS = ["sma20", "sma50", "ema20", "ema50", "rsi", "macd", "macdMean", "atr", "high52"]
PAGE, SQL = "V2/99 History/MARKET_DATA/INDICATORS_INSTALLED.md", "V2/10 Web/database/indicators.sql"
WORDS = r"Alcista|Bajista|Soporte|Resistencia|Emitida|Verificada|compra|vende|sobre(compr|vent|vend)|tendencia|oportunidad|cruce|SINTÉTIC|recom(?!ienda nada)"
MIN = "−"


def price(x):
    """As the page writes a price: two decimals from 1,000 on, and five figures below."""
    if x >= 1000:
        return f"{x:,.2f}"
    import math
    return f"{x:.{max(0, min(12, 4 - math.floor(math.log10(x))))}f}" if x else "0"


RSI = lambda x: f"{x:.1f}"
signed = lambda x: (MIN if x < 0 else "") + price(abs(x))
side = lambda a, b: "El cierre, igual" if f"{abs(a / b - 1) * 100:.1f}" == "0.0" else f"El cierre, {abs(a / b - 1) * 100:.1f}% por {'encima' if a > b else 'debajo'}"


def words(v, close):
    """What the card has to say of one candle, from another calculation. Each one, in the two ways of rounding when it is exactly in the middle."""
    def say(e):
        sma20, sma50, ema20, ema50, rsi, macd, mean, atr, high = (x * (1 + e) for x in v)
        of = lambda x: f"{price(x)} {side(close, x)}"
        far = f"{(1 - high) * 100:.1f}"
        return [x.replace(" ", "") for x in (of(sma20), of(sma50), of(ema20), of(ema50), f"{rsi:.1f} De 0 a 100", f"{signed(macd)} USDT", f"{signed(mean)} El MACD, por {'encima' if macd > mean else 'debajo'}", f"{price(atr)} {atr / close * 100:.1f}% del cierre, por vela", "En ese máximo" if far in ("0.0", "-0.0") else f"{far}% El cierre, por debajo")]
    return [set(x) for x in zip(say(-1e-12), say(0), say(1e-12))]


near = lambda f, x: {f(x * (1 - 1e-12)), f(x), f(x * (1 + 1e-12))}
fits = lambda got, want: len(got) == len(want) and all(a in b for a, b in zip(got, want))


def main():
    data = c.source(sys.argv[sys.argv.index("--files") + 1])
    data = {k: (x, [tuple(y) for y in rows]) for k, (x, rows) in data.items()}
    pairs, last = sorted({p for p, _ in data}), max(x[-1][0] for (_, tf), (_, x) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + 14400, UTC) + timedelta(minutes=15)
    other = lambda k: m.measures([(float(x[2]), float(x[3]), float(x[4])) for x in data[k][1]], m.YEAR[k[1]])
    mine = {k: other(k) for k in data}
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
            q.copy_expert("COPY market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) FROM STDIN", io.StringIO("".join(f"{pair}\t{market}\t{tf}\t{iso(x[0])}\t" + "\t".join(x[1:8]) + f"\t{one}\t{at.isoformat()}\n" for x in rows)))

        def build():
            db = connect("prices")
            db.autocommit = False
            n = indicators.update(db)
            db.commit()
            db.close()
            return n
        q.execute("VACUUM ANALYZE market.candles")
        n = build()
        ok(f"the code of Build calculates the 58 series, as it is: {n:,} candles", n == sum(len(x) for _, x in data.values()))
        for name in ("roles.sql", "prices.sql", "indicators.sql"):
            q.execute((d.HERE / name).read_text(encoding="utf-8"))
        q.execute("ALTER DATABASE prices SET track_functions = 'all'")
        q.execute("VACUUM ANALYZE")
        now = {"at": at, "shift": 0}

        def clock(x):
            now.update(at=x, shift=round(x.timestamp() * 1000 - time.time() * 1000))
            d.set_clock(q, x)
            fake.write_text(json.dumps({"shift": now["shift"]}))

        def calls():
            """How many times the function of Build has been asked for, by PostgreSQL's own count."""
            time.sleep(1.5)
            q.execute("SELECT COALESCE(sum(calls), 0) FROM pg_stat_user_functions WHERE schemaname = 'web' AND funcname = 'price_indicators'")
            return int(q.fetchone()[0])
        home = Path(home)
        fake, log, key, page = home / "binance.json", home / "log", home / "_local/web/database.env", home / PAGE
        for f in ("V2/99 History/V2_D2_RULE_1_0.md", "V2/99 History/MASTER_STATUS.md", "V2/02 Data Platform/market/indicators.py", SQL):
            (home / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / f, home / f)
        page.parent.mkdir(parents=True)
        clock(at)
        secret = "only-for-this-test-" + os.urandom(8).hex()
        q.execute("ALTER ROLE sultan_web PASSWORD %s", (secret,))
        q.execute("SHOW unix_socket_directories")
        host = q.fetchone()[0]
        key.parent.mkdir(parents=True)
        key.write_text("".join(f"WEB_DB_{k}={v}\n" for k, v in {"HOST": host, "PORT": d.PORT, "NAME": "prices", "USER": "sultan_web", "PASSWORD": secret}.items()))
        key.chmod(0o600)
        web = subprocess.Popen(["node", "--require", str(HERE / "fake_binance.cjs"), str(ROOT / "node_modules/next/dist/bin/next"), "start", "-H", "127.0.0.1", "-p", "3096"], cwd=ROOT, env={**os.environ, "SULTAN_REPO": str(home), "FAKE_BINANCE": str(fake)}, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
        tech = lambda pair="BTCUSDT", tf="4h", more="&count=5": get(f"candles?pair={pair}&timeframe={tf}{more}")["data"]["tech"]
        TITLE = "# The technical measures in the owner's database: installed and verified"
        good = f"{TITLE}\n\n- Fingerprint of indicators.sql: `{hashlib.sha256((REPO / SQL).read_bytes()).hexdigest()}`\n"
        try:
            for _ in range(80):
                try:
                    get("prices")
                    break
                except Exception:
                    time.sleep(.25)
            with sync_playwright() as w:
                b = w.chromium.launch()
                ctx = b.new_context(viewport=dict(width=1512, height=1000))
                ctx.add_cookies([dict(name="view", value="operational", url=B)])
                g, errors = ctx.new_page(), []
                g.on("pageerror", lambda e: errors.append(str(e)))
                S = lambda tf: f"[data-side='{tf}'] "
                cards = lambda tf: [re.sub(r"\s+", "", x) for x in g.locator(f"[data-measure] [data-side-of='{tf}']").all_inner_texts()]
                text = ""
                # --- not installed, or not verified
                states = {}
                for name, t in (("no page", None), ("prepared and not installed", good.replace("installed and verified", "installed, not verified")), ("of another SQL", re.sub("`[0-9a-f]{64}`", "`" + "0" * 64 + "`", good)), ("said further down", "# Notes\n" + good)):
                    page.unlink(missing_ok=True) if t is None else page.write_text(t)
                    states[name] = tech()
                ok("without the page of its installation, or with one that does not say it, or of another SQL: off, without a value", all(x == {"state": "off", "v": None} for x in states.values()))
                page.unlink()
                g.goto(f"{B}/activo?activo=BTCUSDT")
                g.wait_for_selector(S("4h") + "[data-place-year]", timeout=20000)
                g.wait_for_timeout(600)
                was = {tf: [g.get_attribute(S(tf) + ".chart", "data-panes"), g.locator(S(tf) + ".chart").bounding_box()["height"]] for tf in STEP}
                off = g.inner_text("main")
                g.click(S("4h") + "[data-choose] button")
                menu = g.inner_text("[data-choose] [role=dialog]")
                g.keyboard.press("Escape")
                ok("operational, not installed: 'No disponible' over both charts, in the reading and in the menu. No pane, and the prices and the volume as they were", off.count("Medias, RSI y MACD: No disponible") == 2 and g.get_attribute("[data-reading]", "data-reading") == "off" and "No disponible" in menu and g.locator("[data-measure], [data-pane]").count() == 0 and all(x[0].endswith(" 0") for x in was.values()) and g.locator("[data-place-year]").count() == 2)
                text += off
                g.goto(f"{B}/?vista=tecnica")
                g.wait_for_selector("[data-measures=off]", timeout=20000)
                text += g.inner_text("main")
                ok("and in Market, the technical view says it too, without a figure", g.locator("[data-tech]").count() == 0)
                ok("5. the function is there, and has not been asked for even once", calls() == 0)
                # --- installed: with a page that was open before
                g.goto(f"{B}/precios?activo=ETHUSDT&marco=4h")
                g.wait_for_selector("[data-means=off]")
                page.write_text(good)
                ok("with the page of its installation, they are there without opening the web again", tech()["state"] == "ok" and calls() > 0)

                # --- 1. the source, whole
                odd, total, values, slow = [], 0, 0, 0
                for (pair, tf), (market, rows) in data.items():
                    got, before = [], None
                    while True:
                        t0 = time.time()
                        p = get(f"candles?pair={pair}&timeframe={tf}&count=1000" + (f"&before={before}" if before else ""))["data"]
                        slow = max(slow, time.time() - t0)
                        got[:0] = list(zip(p["t"], *(p["tech"]["v"][k] for k in IDS)))
                        if not p["earlier"]:
                            break
                        before = p["t"][0]
                    total += len(got)
                    for x, y, z in zip(rows, got, mine[pair, tf]):
                        size = float(x[4])
                        if x[0] != y[0] or not all(m.near(a, e, size if i < 4 or i in (5, 6, 7) else 100 if i == 4 else 1) for i, (a, e) in enumerate(zip(y[1:], z))):
                            odd.append((pair, tf, x[0], y[1:], z))
                            break
                        values += sum(e is not None for e in z)
                    if len(got) != len(rows):
                        odd.append((pair, tf, len(got)))
                ok(f"1. the nine measures of the 58 series, whole, as the page receives them: {total:,} candles and {values:,} values, equal to another calculation. The slowest page of 1,000, {slow:.2f} s", not odd and slow < 2)
                print(odd[:2]) if odd else None

                # --- 1 and 5. the 29 asset pages
                odd = []
                for pair in pairs if not os.environ.get("QUICK") else pairs[:3]:
                    g.goto(f"{B}/activo?activo={pair}")
                    g.wait_for_selector("[data-measure=rsi] [data-side-of='1d'][data-value]:not([data-value=''])", timeout=20000)
                    g.wait_for_selector(S("1d") + "[data-pane=rsi]")
                    for tf in STEP:
                        v, close = mine[pair, tf][-1], float(data[pair, tf][1][-1][4])
                        card = cards(tf)
                        over = [g.inner_text(S(tf) + f"[data-mean={k}] b") for k in ("sma20", "sma50")] + [g.inner_text(S(tf) + "[data-pane=rsi] b")]
                        odd += [] if fits(card, words(v, close)) and fits(over, [near(price, v[0]), near(price, v[1]), near(RSI, v[4])]) else [(pair, tf, card, words(v, close), over)]
                ok(f"1. {len(pairs) if not os.environ.get('QUICK') else 3} asset pages, in 4h and 1D: the nine of the reading, in words, and those over the chart", not odd)
                print(odd[:2]) if odd else None
                g.goto(f"{B}/activo?activo=BTCUSDT")
                g.wait_for_selector(S("1d") + "[data-pane=rsi]")
                g.wait_for_selector(S("4h") + "[data-place-year]")
                g.wait_for_timeout(700)
                text += g.inner_text("main")
                new = {tf: [g.get_attribute(S(tf) + ".chart", "data-panes"), g.locator(S(tf) + ".chart").bounding_box()["height"]] for tf in STEP}
                parts = {tf: [int(x) for x in new[tf][0].split()] for tf in STEP}
                ok(f"7. it opens with the simple means and the RSI. The candles and the volume keep their size, {was['4h'][0]} and {new['4h'][0]} pixels, and the candles are more than half of the three", all(abs(new[tf][1] - was[tf][1] - 120) < 2 and abs(parts[tf][0] - int(was[tf][0].split()[0])) <= 1 and abs(parts[tf][1] - int(was[tf][0].split()[1])) <= 1 and parts[tf][0] > sum(parts[tf]) / 2 for tf in STEP))

                # --- what is pointed at, candle by candle
                g.goto(f"{B}/precios?activo=BTCUSDT&marco=1d")
                g.wait_for_selector("[data-pane=rsi]")
                g.wait_for_selector("[data-live=on]")
                g.wait_for_timeout(500)

                def pointed(means, pane):
                    k, bad, seen = g.locator(".chart").bounding_box(), [], set()
                    by = {x[0]: i for i, x in enumerate(data["BTCUSDT", "1d"][1])}
                    g.mouse.move(k["x"] + 200, k["y"] + 90)
                    g.wait_for_timeout(400)                                 # the first time, the box takes a moment to appear
                    for x in range(20, int(k["width"]) - 90, 37):
                        g.mouse.move(k["x"] + x, k["y"] + 90)
                        g.wait_for_timeout(40)
                        t = g.get_attribute("[data-ohlcv]", "data-open")
                        if t is None:
                            continue
                        v, tip = mine["BTCUSDT", "1d"][by[int(t)]], g.inner_text(".chart")
                        if by[int(t)] == len(by) - 1 and "ATR 14" not in tip:
                            continue                                        # the empty place after the last one: nothing is pointed at, and there is no box
                        want = [near(price, v[IDS.index(y)]) for y in means] + ([near(RSI, v[4])] if pane == "rsi" else [near(signed, v[5]), near(signed, v[6])])
                        got = [g.inner_text(f"[data-mean={y}] b") for y in means] + g.locator(f"[data-pane={pane}] b").all_inner_texts()
                        seen.add(t)
                        if not fits(got, want) or not all(y in tip for y in got) or not any(f"{z} · {v[7] / float(data['BTCUSDT', '1d'][1][by[int(t)]][4]) * 100:.1f}%" in tip for z in near(price, v[7])):
                            bad.append((t, got, want))
                    return bad, len(seen)
                a = pointed(("sma20", "sma50"), "rsi")
                g.mouse.move(5, 5)
                g.focus("[data-choose] button")
                g.keyboard.press("Enter")
                for _ in range(2):
                    g.keyboard.press("Tab")
                g.keyboard.press("Enter")                                   # Exponenciales
                for _ in range(3):
                    g.keyboard.press("Tab")
                g.keyboard.press("Space")                                   # MACD
                g.keyboard.press("Escape")
                e_ = g.evaluate("document.activeElement.getAttribute('aria-label')")
                z = pointed(("ema20", "ema50"), "macd")
                ok(f"2. under the pointer, {a[1]} and {z[1]} candles: the line, the pane and the box say the ones of that candle, with SMA and RSI, and with EMA and MACD, chosen with the keyboard", not a[0] and not z[0] and a[1] > 10 and z[1] > 10 and e_ == "Medidas técnicas")
                print((a[0] + z[0])[:2]) if a[0] or z[0] else None
                # --- 4. the candle in progress
                k, prov = g.locator(".chart").bounding_box(), None
                for x in range(0, 300):
                    g.mouse.move(k["x"] + k["width"] - 76 - x, k["y"] + 90)
                    g.wait_for_timeout(15)
                    if g.locator("[data-ohlcv][data-forming]").count():
                        prov = g.locator("[data-mean] b, [data-pane] b").all_inner_texts()
                        break
                ok("4. the candle in progress has none of them: neither a figure nor an invented one", prov == ["—"] * 4)
                g.mouse.move(5, 5)
                g.click("[data-choose] button")
                text += g.inner_text("[data-choose] [role=dialog]")
                for n_ in ("No", "Nada"):
                    g.click(f"[data-choose] button:text-is('{n_}')")
                g.wait_for_timeout(300)
                none = g.locator("[data-mean], [data-pane]").count() == 0 and g.get_attribute(".chart", "data-panes").endswith(" 0")
                g.click("[data-choose] button:text-is('Simples')")
                g.click("[data-choose] button:text-is('RSI')")
                g.click("button:text-is('Qué mide cada una')")
                g.wait_for_selector("dialog[open]")
                say = g.inner_text("dialog[open]")
                text += say
                g.keyboard.press("Escape")
                g.wait_for_timeout(150)
                ok("they can be taken away and put back, and each one is explained with its source, as it is", none and g.locator("[data-pane=rsi]").count() == 1 and "Comprobado con V2/02 Data Platform/market/indicators.py" in say and "La regla 1.0 no usa SMA" in say and all(x in say for x in ("2,190", "365", "14 velas", "÷ 14")) and g.locator("dialog[open]").count() == 0)

                # --- Market
                odd, MAP = [], {"rsi": 4, "sma20": 0, "sma50": 1, "atr": 7, "max52": 8}
                for tf in STEP:
                    def figure(p, by):
                        v, close = mine[p, tf][-1][MAP[by]], float(data[p, tf][1][-1][4])
                        return v if by == "rsi" else v / close * 100 if by == "atr" else (v - 1) * 100 if by == "max52" else (close / v - 1) * 100
                    say_ = lambda by, x: f"{x:.1f}" if by == "rsi" else f"{x:.1f}%" if by == "atr" else r.percent(x)
                    for by in MAP:
                        for way in ("asc", "desc"):
                            g.goto(f"{B}/?vista=tecnica&marco={tf}&orden={by}&dir={way}")
                            g.wait_for_selector("[data-tech]")
                            for _ in range(80):
                                if g.locator("[data-technical-table] [data-none]").count() == 0:
                                    break
                                g.wait_for_timeout(250)
                            got = [(x.get_attribute("data-row"), re.sub(r"\s+", "", x.locator(f"[data-tech={by}]").inner_text())) for x in g.locator("[data-row]").all()]
                            want = [(p, say_(by, figure(p, by))) for p in sorted(pairs, key=lambda p: (figure(p, by) * (1 if way == "asc" else -1), p))]
                            odd += [] if got == want else [(tf, by, way, [x for x in zip(got, want) if x[0] != x[1]][:3])]
                    text += g.inner_text("main")
                ok("6. Market: the 29 in 4h and 1D, five measures, and each order in both directions, against another calculation", not odd)
                print(odd[:2]) if odd else None
                ok("6. neither a word of advice, of a signal nor of the demonstration. The sentence about rule 1.0 is beside them", not re.search(WORDS, text, re.I) and text.count("La regla 1.0 no usa SMA") >= 3)
                print(re.findall(".{30}(?:" + WORDS.replace("(compr", "(?:compr") + ").{30}", text, re.I)[:5]) if re.search(WORDS, text, re.I) else None

                # --- 7. the whole history, widths and a finger
                took = {}
                for what, before in (("with them", False), ("without", True)):
                    page.unlink() if before else page.write_text(good)
                    g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                    g.wait_for_selector("[data-pane=rsi]" if not before else "[data-means=off]")
                    t0 = time.time()
                    g.click("button:text-is('Todo')")
                    g.wait_for_selector("[data-held]:has-text('completa')", timeout=40000)
                    took[what] = time.time() - t0
                    if not before:
                        t0 = time.time()
                        g.click("[data-choose] button")
                        g.click("button:text-is('MACD')")
                        g.wait_for_selector("[data-pane=macd]")
                        g.evaluate("new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)))")
                        took["another pane"] = time.time() - t0
                        g.click("button:text-is('RSI')")
                page.write_text(good)
                ok("7. the whole history of BTC in 4h, 20,000 candles: " + ", ".join(f"{k} {v:.1f} s" for k, v in took.items()), took["with them"] < 12 and took["another pane"] < 2)
                wide = []
                for theme in ("dark", "light"):
                    ctx.add_cookies([dict(name="theme", value=theme, url=B)])
                    for size in (360, 768, 1024, 1512, 2560):
                        g.set_viewport_size(dict(width=size, height=950))
                        for path in ("/?vista=tecnica", "/precios?activo=PEPEUSDT&marco=4h", "/activo?activo=PEPEUSDT"):
                            g.goto(B + path)
                            g.wait_for_selector("[data-tech]" if "tecnica" in path else "[data-pane=rsi]")
                            g.wait_for_timeout(400)
                            out = False
                            if g.locator("[data-choose]").count():
                                g.locator("[data-choose] button").first.click()
                                box = g.locator("[data-choose] [role=dialog]").bounding_box()
                                out = box["x"] < 0 or box["x"] + box["width"] > size
                                g.keyboard.press("Escape")
                            if out or g.evaluate("document.documentElement.scrollWidth") > size or any(x.bounding_box()["height"] < 350 for x in g.locator(".chart").all()):
                                wide.append((theme, size, path, out))
                ok("7. five widths, dark and light: nothing is wider than the screen, the menu neither, and the chart keeps its place", not wide)
                print(wide) if wide else None
                t = b.new_context(viewport=dict(width=390, height=844), has_touch=True, is_mobile=True)
                t.add_cookies([dict(name="view", value="operational", url=B)])
                h = t.new_page()
                h.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
                h.wait_for_selector("[data-pane=rsi]")
                h.tap("[data-choose] button")
                h.tap("button:text-is('MACD')")
                h.tap("button:text-is('Exponenciales')")
                h.wait_for_timeout(300)
                ok("7. with a finger, on a phone", h.locator("[data-pane=macd]").count() == 1 and h.locator("[data-mean=ema20]").count() == 1)
                t.close()
                g.set_viewport_size(dict(width=1512, height=1000))
                if "PICTURES" in os.environ:
                    for theme, name, path in (("dark", "x_asset", "/activo?activo=BTCUSDT"), ("light", "x_precios", "/precios?activo=BTCUSDT&marco=1d"), ("dark", "x_table", "/?vista=tecnica&orden=rsi&dir=desc")):
                        ctx.add_cookies([dict(name="theme", value=theme, url=B)])
                        g.goto(B + path)
                        g.wait_for_timeout(3500)
                        g.screenshot(path=f"{os.environ['PICTURES']}/{name}.jpg", type="jpeg", quality=85, full_page=True)
                    g.goto("about:blank")

                # --- a download, with a page open: one candle more, and one that is read once
                s = S("4h")
                g.goto(f"{B}/activo?activo=ETHUSDT")
                g.wait_for_selector(s + "[data-pane=rsi]")
                t_ = last + 14400
                clock(datetime.fromtimestamp(t_ + 2 * 14400, UTC) + timedelta(minutes=12))
                old = {p: mine[p, "4h"][-1] for p in pairs}
                two = run(now["at"] - timedelta(minutes=1))
                for p in pairs:
                    o = data[p, "4h"][1][-1][4]
                    up = f"{float(o) * 1.03:.10f}"
                    for i, conf in ((0, now["at"]), (1, None)):
                        x = (t_ + i * 14400, o, up, o, up, "5", "1000.25", "7", "c" if i == 0 else "p")
                        q.execute("INSERT INTO market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) VALUES (%s" + ", %s" * 12 + ")", (p, data[p, "4h"][0], "4h", iso(x[0]), *x[1:8], two, conf))
                        data[p, "4h"][1].append(x)
                side_ = ctx.new_page()
                side_.goto(f"{B}/?vista=tecnica")

                def until(page_, good_, tries=160):
                    for _ in range(tries):
                        page_.evaluate("dispatchEvent(new Event('focus'))")
                        page_.wait_for_timeout(500)
                        if good_():
                            return True
                    return False
                rsi = lambda: [x.get_attribute("data-value") for x in side_.locator("[data-tech=rsi]").all()]
                between = until(g, lambda: cards("4h") == ["Nodisponible"] * 9) and until(side_, lambda: len(rsi()) == 29 and side_.locator("[data-technical-table] [data-none]").count() == 0 and not any(rsi()))
                ok("the candles are saved and the measures not yet: 'No disponible' in the page and in Market, and not those of the candle before", between)
                build()
                for p in pairs:
                    k_ = (p, "4h")
                    full, cut = other(k_), m.measures([(float(x[2]), float(x[3]), float(x[4])) for x in data[k_][1][:-1]], 2190)
                    assert full[:-1] == cut and cut[:-1] == mine[k_]                 # the later ones change none of the former ones
                    mine[k_] = cut
                v, close, want = mine["ETHUSDT", "4h"][-1], float(data["ETHUSDT", "4h"][1][-2][4]), None
                want = words(v, close)
                until(g, lambda: fits(cards("4h"), want))
                card = cards("4h")
                ok("and when Build has saved them, they come by themselves to the two open pages, in a minute at most", fits(card, want) and until(side_, lambda: len(rsi()) == 29 and all(rsi()) and all(abs(float(x) - mine[p, "4h"][-1][4]) < 1e-6 for x, p in zip(rsi(), pairs))))
                side_.close()
                over = g.inner_text(s + "[data-mean=sma20] b")
                ok("4. after a download, with the page open and without touching it, the reading is of the new confirmed candle. The one that was read once has none", fits(card, want) and over == "—" and tech("ETHUSDT", "4h", "&count=2")["v"]["rsi"][1] is None and abs(tech("ETHUSDT", "4h", "&count=2")["v"]["rsi"][0] - v[4]) < 1e-6)
                print(card, want, over) if not fits(card, want) or over != "—" else None
                p_ = get("candles?pair=ETHUSDT&timeframe=4h&count=1000")["data"]
                ok("2. and none of the former candles changed: 998, with the two new ones after them", all(all(m.near(p_["tech"]["v"][k][i], x[j], float(row[4]) if k not in ("rsi", "high52") else 100) for j, k in enumerate(IDS)) for i, (x, row) in enumerate(zip(mine["ETHUSDT", "4h"][-999:-1], data["ETHUSDT", "4h"][1][-1000:-2]))))

                # --- an old candle is corrected and Build has not calculated yet; not enough history; and other formulas
                q.execute("UPDATE market.candles SET saved_at = clock_timestamp() WHERE pair = 'LTCUSDT' AND timeframe = '1d' AND open_time = '2024-03-01 00:00+00'")
                q.execute("DELETE FROM market.indicators WHERE pair = 'TWTUSDT' AND timeframe = '1d'")
                q.execute("DELETE FROM market.candles WHERE pair = 'TWTUSDT' AND timeframe = '1d' AND open_time < (SELECT max(open_time) - interval '299 days' FROM market.candles WHERE pair = 'TWTUSDT' AND timeframe = '1d')")
                g.goto(f"{B}/activo?activo=LTCUSDT")
                g.wait_for_selector("[data-measure=rsi]")
                g.wait_for_timeout(500)
                day = cards("1d")
                ok("an old candle corrected, and not calculated again: 'No disponible' in the whole series of 1D, the prices stay, and 4h goes on", day == ["Nodisponible"] * 9 and g.inner_text(S("1d") + "[data-close]") == r.group(data["LTCUSDT", "1d"][1][-1][4]) and "No disponible" not in " ".join(g.locator("[data-measure] [data-side-of='4h']").all_inner_texts()))
                # the whole series of another one is calculated again, with a page open that holds all of it: none of the former measures stays
                h = ctx.new_page()
                h.goto(f"{B}/precios?activo=XRPUSDT&marco=1d")
                h.wait_for_selector("[data-pane=rsi]")
                h.click("button:text-is('Todo')")
                h.wait_for_selector("[data-held]:has-text('completa')", timeout=40000)
                h.wait_for_timeout(500)
                q.execute("UPDATE market.candles SET close = low WHERE pair = 'XRPUSDT' AND timeframe = '1d' AND open_time = '2020-03-01 00:00+00' RETURNING low")
                low, k_ = str(q.fetchone()[0]), ("XRPUSDT", "1d")
                at_ = int(datetime(2020, 3, 1, tzinfo=UTC).timestamp())
                data[k_] = (data[k_][0], [(*x[:4], low, *x[5:]) if x[0] == at_ else x for x in data[k_][1]])
                build()
                run(now["at"])
                new_ = other(k_)
                first_ = {x[0]: v for x, v in zip(data[k_][1], new_)}
                changed = sum(a != b for a, b in zip(mine[k_], new_))
                h.click("[data-choose] button")
                h.click("button:text-is('Exponenciales')")
                h.keyboard.press("Escape")

                def seen_():
                    if h.locator("button:text-is('Todo')").get_attribute("aria-pressed") != "true" or "completa" not in h.inner_text("[data-held]"):
                        h.click("button:text-is('Todo')")
                        return False
                    box, good_ = h.locator(".chart").bounding_box(), 0
                    for x in range(300, 900, 60):
                        h.mouse.move(box["x"] + x, box["y"] + 90)
                        h.wait_for_timeout(40)
                        t = h.get_attribute("[data-ohlcv]", "data-open")
                        if t and int(t) > at_:
                            good_ += fits([h.inner_text("[data-mean=ema50] b"), h.inner_text("[data-pane=rsi] b")], [near(price, first_[int(t)][3]), near(RSI, first_[int(t)][4])])
                    return good_ >= 6 and h.evaluate("1") == 1
                ok(f"an old candle is corrected and {changed:,} candles get other measures: the page that held the whole history asks for it again", until(h, seen_, 60))
                h.close()
                g.goto(f"{B}/activo?activo=TWTUSDT")
                g.wait_for_selector("[data-measure=rsi] [data-side-of='1d'][data-value]:not([data-value=''])")
                few = g.inner_text("[data-measure=high52] [data-side-of='1d']").strip()
                ok(f"3. with 300 candles of 1D there is no highest of 52 weeks, and it is said: '{few}'. The others are there", few == "Faltan 65 velas" and tech("TWTUSDT", "1d", "&count=300")["v"]["high52"] == [None] * 300 and tech("TWTUSDT", "1d", "&count=300")["v"]["sma50"][48:50].count(None) == 1)
                q.execute("UPDATE market.indicators SET formulas = 2 WHERE pair = 'ADAUSDT'")
                ok("other formulas: nothing is shown with the explanations of these ones", set(tech("ADAUSDT")["v"]["rsi"]) == {None})

                # --- it fails, and it is back
                src = (d.HERE / "indicators.sql").read_text(encoding="utf-8")
                g.goto(f"{B}/precios?activo=SOLUSDT&marco=4h")
                g.wait_for_selector("[data-pane=rsi]")
                q.execute((d.HERE / "indicators_remove.sql").read_text(encoding="utf-8"))
                x, closes = tech("SOLUSDT"), get("candles?pair=SOLUSDT&timeframe=4h&count=5")["data"]["c"]
                g.goto(f"{B}/precios?activo=SOLUSDT&marco=4h")
                g.wait_for_selector("[data-means=failed]")
                shown = g.inner_text("[data-last-close]")
                q.execute(src)
                back = False
                for _ in range(150):
                    g.evaluate("dispatchEvent(new Event('focus'))")
                    g.wait_for_timeout(500)
                    if g.locator("[data-pane=rsi]").count():
                        back = True
                        break
                ok("the function does not answer: it is said, the prices stay, and when it is back they come back by themselves", x == {"state": "failed", "v": None} and closes == [y[4] for y in data["SOLUSDT", "4h"][1][-5:]] and shown == r.group(data["SOLUSDT", "4h"][1][-2][4]) and back)
                page.unlink()
                tech()
                n = calls()
                ok("and if its page is taken away, it is not asked any more", tech()["state"] == "off" and calls() == n)
                said = log.read_text()
                ok("no page had an error, and the log has neither the key nor the text of an error", not errors and secret not in said and "price_indicators" not in said)
                print(errors[:3]) if errors else None
                b.close()
        finally:
            os.killpg(web.pid, signal.SIGTERM)
            web.wait()
    print("with problems" if c.bad else "all good")
    return int(c.bad)


if __name__ == "__main__":
    sys.exit(main())
