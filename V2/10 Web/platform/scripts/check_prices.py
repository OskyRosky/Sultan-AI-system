"""PostgreSQL = backend = page, for every candle, on a DISPOSABLE server with the functions of prices of Build, `../database/prices.sql`, as they are.

  python3 -B check_prices.py                 the invented history of the demonstration. Needs the platform built and running on SULTAN_URL
  python3 -B check_prices.py --files DIR     the files of candles of Binance, DIR/BTCUSDT_4h.csv..., public data, only read

It makes a PostgreSQL in a temporary folder, puts the candles in, and opens another copy of the web on port 3098 connected to it: the operational view, with its real code.
It never reaches the owner's database: there is no address to give. Exit code 1 if anything fails.
"""
import csv, io, json, os, random, re, subprocess, sys, tempfile, time, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT.parent / "database"))
import disposable as d  # noqa: E402

A, B, UTC = os.environ.get("SULTAN_URL", "http://127.0.0.1:3001"), "http://127.0.0.1:3098", timezone.utc
STEP, KEYS = {"4h": 14400, "1d": 86400}, ("o", "h", "l", "c", "base", "usdt", "trades")
bad = 0


def ok(name, good):
    global bad
    bad |= not good
    print("ok  " if good else "FAIL", name, flush=True)


def get(base, route, view):
    with urllib.request.urlopen(f"{base}/api/v1/{route}{'&' if '?' in route else '?'}view={view}") as r:
        return json.load(r)


def pages(base, view, pair, tf, count=1000):
    """The whole series, as the page brings it: from the last one back. It counts the pages and looks at each joint."""
    out, before, n = None, None, 0
    while True:
        p = get(base, f"candles?pair={pair}&timeframe={tf}&count={count}" + (f"&before={before}" if before else ""), view)["data"]
        n += 1
        if out is None:
            out = p
        else:
            assert (out["t"][0] - p["t"][-1]) // STEP[tf] - 1 == out["missing"][0], "the pages do not touch"
            out = {k: (p[k] + out[k] if isinstance(out[k], (list, str)) and k not in ("pair", "market", "timeframe") else out[k]) for k in out} | {"earlier": p["earlier"]}
        if not p["earlier"]:
            return out, n
        before = p["t"][0]


def source(files):
    """{(pair, tf): (market, rows)}: opening, seven figures as text, and whether it is confirmed."""
    out = {}
    if files:
        for f in sorted(Path(files).glob("*USDT_*.csv")):
            pair, tf = f.stem.split("_")
            with open(f, newline="") as x:
                rows = [(int(datetime.strptime(r[0], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp()), *r[1:8], "c") for r in list(csv.reader(x))[1:]]
            out[pair, tf] = ("perpetual" if pair == "XMRUSDT" else "spot", rows)
    else:
        for r in get(A, "prices", "demo")["data"]:
            p, _ = pages(A, "demo", r["pair"], r["timeframe"])
            out[r["pair"], r["timeframe"]] = (r["market"], [(t, *(str(p[k][i]) for k in KEYS), p["state"][i]) for i, t in enumerate(p["t"])])
    return out


def main():
    files = sys.argv[sys.argv.index("--files") + 1] if "--files" in sys.argv else None
    data = source(files)
    total = sum(len(r) for _, r in data.values())
    last = max(r[-1][0] for (_, tf), (_, r) in data.items() if tf == "4h")
    at = datetime.fromtimestamp(last + 14400, UTC) + timedelta(minutes=15 if files else 20)
    print(f"      {len(data)} series, {total:,} candles, {'of the files of Binance' if files else 'invented'}", flush=True)
    with d.server() as connect, tempfile.TemporaryDirectory() as home:
        connect().cursor().execute("CREATE DATABASE prices")
        db = connect("prices")
        q = db.cursor()
        q.execute((d.ENGINE / "market/schema.sql").read_text(encoding="utf-8"))
        q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', %s, %s) RETURNING run_id", (at - timedelta(minutes=9), at - timedelta(minutes=8)))
        run = q.fetchone()[0]
        for pair, market in sorted({(p, m) for (p, _), (m, _) in data.items()}):
            q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s) ON CONFLICT DO NOTHING", (pair, market))
        for (pair, tf), (market, rows) in data.items():
            text = io.StringIO("".join(f"{pair}\t{market}\t{tf}\t{datetime.fromtimestamp(r[0], UTC).isoformat()}\t" + "\t".join(r[1:8]) + f"\t{run}\t{at.isoformat() if r[8] == 'c' else chr(92) + 'N'}\n" for r in rows))
            q.copy_expert("COPY market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, confirmed_at) FROM STDIN", text)
        for n in ("roles.sql", "prices.sql"):
            q.execute((d.HERE / n).read_text(encoding="utf-8"))
        d.set_clock(q, at)
        q.execute("VACUUM ANALYZE")
        q.execute("SHOW unix_socket_directories")
        host = q.fetchone()[0]
        secret, log = "only-for-this-test=" + os.urandom(8).hex(), Path(home) / "log"
        q.execute("ALTER ROLE sultan_web PASSWORD %s", (secret,))
        key = Path(home) / "_local/web/database.env"                           # the file that the installation of Build writes, in a folder that is not the one of the owner
        key.parent.mkdir(parents=True)

        def write(mode=0o600, **change):
            k = {"HOST": host, "PORT": d.PORT, "NAME": "prices", "USER": "sultan_web", "PASSWORD": secret} | change
            key.write_text("".join(f"WEB_DB_{n}={v}\n" for n, v in k.items()))
            key.chmod(mode)

        def refused(route="price?pair=BTCUSDT&timeframe=4h"):
            try:
                return not get(B, route, "operational")["available"]
            except urllib.error.HTTPError as e:
                return e.code == 503 and json.load(e) == {"error": "Not available"}
        env = {**os.environ, "SULTAN_REPO": home, "PGHOST": "nowhere.invalid", "PGUSER": "tester", "PGPASSWORD": "another"}      # the three last ones have to be ignored
        web = subprocess.Popen([str(ROOT / "node_modules/.bin/next"), "start", "-H", "127.0.0.1", "-p", "3098"], cwd=ROOT, env=env, stdout=log.open("w"), stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(80):
                try:
                    get(B, "prices", "operational")
                    break
                except Exception:
                    time.sleep(0.25)
            r = get(B, "prices", "operational")
            ok("without the file of the key there is no connection, and it says so", r["available"] is False and "Sin conexión" in r["reason"] and "data" not in r)
            write()
            ok("with it, it connects, without being restarted", len(get(B, "prices", "operational")["data"]) == 58)
            differ, n, t0, slow = [], 0, time.time(), 0
            for (pair, tf), (market, rows) in data.items():
                t1 = time.time()
                p, k = pages(B, "operational", pair, tf)
                slow, n = max(slow, time.time() - t1), n + k
                mine = [(t, *(str(p[x][i]) for x in KEYS), p["state"][i]) for i, t in enumerate(p["t"])]
                if mine != rows or p["market"] != market or sum(p["missing"]) != (rows[-1][0] - rows[0][0]) // STEP[tf] + 1 - len(rows):
                    differ.append((pair, tf))
            ok(f"PostgreSQL = backend: {total:,} candles of {len(data)} series, the seven figures digit by digit, in {n} pages and {time.time() - t0:.1f} s; the longest series, {slow:.2f} s", not differ)
            print(differ[:5]) if differ else None
            rng, odd = random.Random(5), []
            for (pair, tf), (_, rows) in rng.sample(sorted(data.items()), 12):
                for count in (1, 7, rng.randint(2, 999)):                      # a page that begins or ends anywhere, gaps included
                    i = rng.randrange(1, len(rows))
                    p = get(B, f"candles?pair={pair}&timeframe={tf}&count={count}&before={rows[i][0]}", "operational")["data"]
                    want = rows[max(0, i - count):i]
                    if p["t"] != [r[0] for r in want] or p["earlier"] != (i - count > 0) or (i - count > 0 and p["missing"][0] != (want[0][0] - rows[i - count - 1][0]) // STEP[tf] - 1):
                        odd.append((pair, tf, i, count))
            holes = [(pair, tf, i) for (pair, tf), (_, rows) in data.items() for i in range(1, len(rows)) if rows[i][0] - rows[i - 1][0] > STEP[tf]]
            for pair, tf, i in holes:                                          # the joint of two pages exactly on each gap
                rows = data[pair, tf][1]
                a, b = (get(B, f"candles?pair={pair}&timeframe={tf}&count=3&before={x}", "operational")["data"] for x in (rows[i][0], rows[i][0] + 1))
                if a["t"][-1] != rows[i - 1][0] or b["t"][-1] != rows[i][0] or b["missing"][-1] != (rows[i][0] - rows[i - 1][0]) // STEP[tf] - 1:
                    odd.append((pair, tf, i, "gap"))
            ok(f"pages that begin and end anywhere, and one joint on each of the {len(holes)} gaps: none lost nor repeated", not odd and len(holes) > 20)
            wrong = []
            for (pair, tf), (market, rows) in data.items():
                p, firm = get(B, f"price?pair={pair}&timeframe={tf}", "operational")["data"], [r for r in rows if r[8] == "c"][-1]
                late = (int(at.timestamp()) // STEP[tf] * STEP[tf] - firm[0]) // STEP[tf] - 1
                gaps = [(g["from"], g["candles"]) for g in p["coverage"]["gaps"]]
                want = [(datetime.fromtimestamp(rows[i - 1][0] + STEP[tf], UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z"), (rows[i][0] - rows[i - 1][0]) // STEP[tf] - 1) for i in range(1, len(rows)) if rows[i][0] - rows[i - 1][0] > STEP[tf]]
                if (p["close"], p["behind"], p["state"], p["market"]) != (firm[4], late, ["current", "waiting"][late] if late < 2 else "old", market) or p["coverage"]["candles"] != len(rows) or gaps != want:
                    wrong.append((pair, tf, p["close"], firm[4], p["state"], late))
            ok("the last confirmed price, its state, what there is and each gap, of the 58", not wrong and len(data) == 58)
            print(wrong[:4]) if wrong else None
            r = get(B, "overview", "operational")
            ok("with the prices connected, signals and market are still not available", r["available"] is False and "signals" not in json.dumps(r))
            q.execute("SELECT count(*), count(*) FILTER (WHERE usename = 'sultan_web') FROM pg_stat_activity WHERE application_name = 'sultan_web'")
            a, mine = q.fetchone()
            ok(f"the web enters only as sultan_web, with {a} connections at most", a == mine and 0 < a <= 3)
            browser(data, files)
            faults = dict(user={"USER": "sultan"}, outside={"HOST": "10.0.0.1"}, closed={"PORT": 1}, other={"NAME": "nothing"}, mode={"mode": 0o644})
            seen = []
            for name, change in faults.items():
                write(**change)
                seen.append((name, refused(), refused("candles?pair=BTCUSDT&timeframe=4h")))
            q.execute("SHOW hba_file")
            hba = Path(q.fetchone()[0])
            rules = hba.read_text()
            hba.write_text("local all sultan_web scram-sha-256\n" + rules)      # the server asks for the key, and it is not the right one
            q.execute("SELECT pg_reload_conf()")
            time.sleep(.5)
            write(PASSWORD="not the key")
            seen.append(("wrong key", refused(), True))
            write()
            time.sleep(.3)
            good = not refused()
            key.unlink()
            seen.append(("taken away", refused(), True))
            write()
            ok("another user, an address of outside, a closed port, another database, a file that others can read, a wrong key, and the file taken away: no figure", all(x and y for _, x, y in seen))
            ok("and with the right key, asked for by the server, it answers again", good and not refused())
            print([x for x in seen if not (x[1] and x[2])] or "", end="")
            text = log.read_text()
            ok("the log says that it failed, and neither the key, the address nor the text of the error", "did not answer" in text and not [x for x in (secret, "not the key", host, "127.0.0.1:1", "10.0.0.1", "password authentication", "WEB_DB") if x in text])
            d.set_clock(q, at - timedelta(hours=3))                            # the clock of the computer goes back
            r = get(B, "price?pair=BTCUSDT&timeframe=4h", "operational")["data"]
            ok("with the clock behind, nothing is called current", r["state"] == "clock")
            d.set_clock(q, at)
            q.execute("ALTER TABLE market.candles DROP CONSTRAINT candles_check")      # a row that cannot be: it is not corrected, hidden nor drawn
            q.execute("UPDATE market.candles SET high = low / 2 WHERE pair = 'BTCUSDT' AND timeframe = '4h' AND open_time = (SELECT max(open_time) FROM market.candles WHERE pair = 'BTCUSDT' AND timeframe = '4h')")
            try:
                get(B, "candles?pair=BTCUSDT&timeframe=4h", "operational")
                ok("a row that does not meet the contract stops the answer", False)
            except urllib.error.HTTPError as e:
                ok("a row that does not meet the contract stops the answer, without its detail", e.code == 503 and json.load(e) == {"error": "Not available"})
            q.execute("REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA web FROM sultan_web")
            try:
                get(B, "prices", "operational")
                ok("without permission there is no answer", False)
            except urllib.error.HTTPError as e:
                ok("without permission there is no answer, and nothing takes its place", e.code == 503)
        finally:
            os.killpg(web.pid, 15)
            web.wait()
    print("with problems" if bad else "all good")
    return int(bad)


def browser(data, files):
    """The page, with the figures as they are stored: the title of each one in the line over the chart."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as w:
        b = w.chromium.launch()
        c = b.new_context(viewport=dict(width=1512, height=950))
        c.add_cookies([dict(name="view", value="operational", url=B)])
        g, odd, errors = c.new_page(), [], []
        g.on("pageerror", lambda e: errors.append(str(e)))
        rng, tried = random.Random(11), 0
        for (pair, tf) in [("BTCUSDT", "4h"), ("PEPEUSDT", "4h"), ("SHIBUSDT", "1d"), ("XMRUSDT", "4h"), ("SUSHIUSDT", "1d"), *rng.sample(sorted(data), 5)]:
            rows = data[pair, tf][1]
            g.goto(f"{B}/precios?activo={pair}&marco={tf}")
            g.wait_for_selector("canvas")
            g.click("[aria-label='Ir a una fecha']")
            for i in [0, len(rows) - 1, *rng.sample(range(len(rows)), 6)]:
                day = datetime.fromtimestamp(rows[i][0] - (0 if tf == "1d" else 21600), UTC).strftime("%Y-%m-%d")
                g.fill("[name=day]", day)
                g.click("[data-goto] button")
                g.wait_for_timeout(120)
                g.wait_for_selector("[data-over=cursor]", timeout=20000)
                g.wait_for_timeout(60)
                line = g.locator("[data-ohlcv]")
                t = line.get_attribute("data-open")
                if t is None:
                    continue                                                  # a gap: it is said, and tested apart
                r = next(x for x in rows if x[0] == int(t))
                titles = [e.get_attribute("title") for e in line.locator("span[title]").all()]
                coin = pair.replace("USDT", "")
                want = [f"Número de operaciones: {r[7]}", f"Apertura: {r[1]}", f"Máximo: {r[2]}", f"Mínimo: {r[3]}", f"Cierre: {r[4]}", f"En {coin}: {r[5]}", f"En USDT: {r[6]}"]
                seen = [re.sub(r"[,\s]", "", x) for x in line.locator("[data-value]").all_inner_texts()]
                tried += 1
                if [x for x in titles if not x.startswith("Desde")] != want or [float(x) for x in seen if re.fullmatch(r"[\d.]+", x)] != [float(x) for x in (r[7], *r[1:7])]:
                    odd.append((pair, tf, t, titles, seen))
        ok(f"backend = page: {tried} candles of 10 series, from the first to the last one, with the six figures as they are stored", not odd and tried > 60)
        print(odd[:2]) if odd else None
        g.goto(f"{B}/precios?activo=BTCUSDT&marco=4h")
        g.wait_for_selector("canvas")
        t0 = time.time()
        g.click("button:text-is('Todo')")
        g.wait_for_selector("[data-held]:has-text('completa')", timeout=40000)
        took = time.time() - t0
        g.wait_for_timeout(500)
        n = len(data["BTCUSDT", "4h"][1])
        ok(f"the whole history of BTC in 4h, {n:,} candles, in {took:.1f} s", f"{n:,} velas" in g.inner_text("[data-held]") and took < 10)
        if files and os.environ.get("PICTURE"):
            g.click("button:text-is('Log')")
            g.wait_for_timeout(500)
            g.screenshot(path=os.environ["PICTURE"], type="jpeg", quality=85)
        ok("the operational view does not say that it is synthetic, and no page has an error", "SINTÉTICOS" not in g.inner_text("body") and not errors)
        b.close()


if __name__ == "__main__":
    sys.exit(main())
