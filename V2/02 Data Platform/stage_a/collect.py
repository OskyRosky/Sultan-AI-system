"""V2.1 Stage A: download public Binance candles and, if a free key exists, one
CoinMarketCap ranking. Runs on the owner's Mac. Needs python3 and curl, nothing else.

  python3 "V2/02 Data Platform/stage_a/collect.py"

Writes only to data/raw/v2_stage_a/, which Git ignores. It can be repeated: finished
downloads are not requested again. No trading endpoint, no order, no paid request.
The CoinMarketCap key is read from V2/02 Data Platform/.env, handed to curl through
standard input, and never printed, logged or saved.
"""
import hashlib
import json
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import common as c

API = "https://api.binance.com"
ARCHIVE = "https://data.binance.vision/data/spot"
CMC = "https://pro-api.coinmarketcap.com"
ENV = c.REPO / "V2" / "02 Data Platform" / ".env"
LOCK = threading.Lock()
DONE, FAILED = {}, []


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def say(text):
    line = f"[{now()}] {text}"
    print(line, flush=True)
    with LOCK, open(c.RAW / "collect.log", "a") as f:
        f.write(line + "\n")


def load_done():
    path = c.RAW / "manifest.jsonl"
    for line in path.read_text().splitlines() if path.is_file() else []:
        e = json.loads(line)
        f = c.RAW / e["file"]
        if e["status"] in (200, 400, 404) and f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == e["sha256"]:
            DONE[e["file"]] = e


def get(url, name, key=None):
    """Download once. Returns (status, path). Every attempt is one line in the manifest."""
    path = c.RAW / name
    if name in DONE:
        return DONE[name]["status"], path
    path.parent.mkdir(parents=True, exist_ok=True)
    config = f'url = "{url}"\noutput = "{path}"\ndump-header = "{path}.headers"\n'
    if key:
        config += f'header = "X-CMC_PRO_API_KEY: {key}"\nheader = "Accept: application/json"\n'
    started = now()
    r = subprocess.run(["curl", "-sS", "--retry", "3", "-m", "90", "-w", "%{http_code}", "--config", "-"],
                       input=config, capture_output=True, text=True)
    status = int(r.stdout[-3:] or 0) if r.returncode == 0 else 0
    entry = dict(file=name, url=url, started=started, received=now(), status=status,
                 bytes=path.stat().st_size if path.is_file() else 0,
                 sha256=hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,
                 curl_exit=r.returncode)
    with LOCK, open(c.RAW / "manifest.jsonl", "a") as f:
        f.write(json.dumps(entry) + "\n")
    if status in (200, 400, 404):
        DONE[name] = entry
    else:
        FAILED.append((name, status, r.returncode))
    return status, path


def rest(pair, tf, name, **params):
    q = "".join(f"&{k}={v}" for k, v in params.items())
    return get(f"{API}/api/v3/klines?symbol={pair}&interval={tf}{q}", f"rest/{name}.json")


def archive(pair, tf, period, kind="monthly"):
    """One archive file and its published checksum. Returns the path or None."""
    base = f"{pair}-{tf}-{period}.zip"
    url = f"{ARCHIVE}/{kind}/klines/{pair}/{tf}/{base}"
    status, path = get(url, f"archive/{kind}/{pair}/{tf}/{base}")
    if status != 200:
        return None
    s, check = get(url + ".CHECKSUM", f"archive/{kind}/{pair}/{tf}/{base}.CHECKSUM")
    if s != 200 or check.read_text().split()[0] != hashlib.sha256(path.read_bytes()).hexdigest():
        FAILED.append((base, "checksum not confirmed", s))
    return path


def a4(pause=61):
    say("A4: BTCUSDT daily, 2025-05-26 to 2025-06-01, two reads and the archive files")
    first, last = (c.ms(d) for d in c.A4_DAYS)
    for read in (1, 2):
        if read == 2 and "rest/a4_read2.json" not in DONE:
            time.sleep(pause)
        status, _ = rest("BTCUSDT", "1d", f"a4_read{read}", startTime=first, endTime=last, limit=7)
        say(f"  read {read}: HTTP {status}")
    for m in ("2025-05", "2025-06"):
        archive("BTCUSDT", "1d", m)


def a1(pool, last_month):
    pairs = {}
    for i in c.INTERVALS:
        end = c.utc(c.ms(i["last"]) - 1)[:7] if i["last"] else last_month
        pairs[i["pair"]] = max(end, pairs.get(i["pair"], ""))
    for pair, end in pairs.items():
        say(f"A1: {pair}, every month from 2017-08 to {end}, 4h and 1D")
        for tf, step in c.STEP.items():
            names = list(c.months("2017-08", end))
            files = [p for p in pool.map(lambda m: archive(pair, tf, m), names) if p]
            rows, _ = c.merge(c.read_zip(p) for p in files)
            pages, start = 0, 0
            while True:                               # second source: the live endpoint
                status, path = rest(pair, tf, f"{pair}_{tf}_{pages:03d}", startTime=start, limit=1000)
                page = json.loads(path.read_text()) if status == 200 else []
                pages += 1
                if len(page) < 1000 or page[-1][0] >= c.ms(end + "-28"):
                    break
                start = page[-1][0] + 1
            inside = set(range(min(rows), max(rows), step)) - set(rows) if rows else set()
            days = sorted({c.utc(t)[:10] for a, b, n in c.stretches(inside, step) if n * step <= 10 * c.STEP["1d"]
                           for t in range(a, b + 1, step)})
            found = [p for p in pool.map(lambda d: archive(pair, tf, d, "daily"), days) if p]
            say(f"  {tf}: {len(files)} monthly files, {len(rows)} candles, live pages {pages} (HTTP {status}), "
                f"{len(inside)} holes, {len(found)} of {len(days)} daily files found for short holes")


def read_key():
    if not ENV.is_file():
        return None
    for line in ENV.read_text().splitlines():
        m = re.fullmatch(r"\s*(?:export\s+)?CMC_PRO_API_KEY\s*=\s*[\"']?([A-Za-z0-9-]+)[\"']?\s*", line)
        if m:
            return m.group(1)
    return None


def a3(pool):
    key = read_key()
    if not key:
        say("A3: no CMC_PRO_API_KEY in V2/02 Data Platform/.env. Skipped; A3 stays open.")
        return
    day = c.REVIEW["ranking"]
    status, _ = get(f"{CMC}/v1/key/info", "coinmarketcap/key_info.json", key)
    say(f"A3: key info HTTP {status}")
    status, path = get(f"{CMC}/v1/cryptocurrency/listings/historical?date={day}&limit=100&convert=USD",
                       f"coinmarketcap/listings_{day}.json", key)
    body = json.loads(path.read_text()) if path.is_file() and path.stat().st_size else {}
    s = body.get("status", {})
    say(f"  ranking {day}: HTTP {status}, error_code {s.get('error_code')}, credits {s.get('credit_count')}, "
        f"assets {len(body.get('data') or [])}")
    get(f"{CMC}/v1/cryptocurrency/map?listing_status=inactive&limit=5000", "coinmarketcap/map_inactive.json", key)
    for f in (c.RAW / "coinmarketcap").rglob("*"):
        if f.is_file() and key.encode() in f.read_bytes():
            sys.exit("STOP: the key was found in a saved file. Delete data/raw/v2_stage_a/coinmarketcap.")
    if status != 200:
        return
    symbols = sorted({x["symbol"] for x in body["data"] if re.fullmatch(r"[A-Z0-9]+", x["symbol"])} - {"USDT"})
    first, last = c.ms(c.REVIEW["first"]), c.ms(c.REVIEW["last"])

    def pair(symbol):
        p = symbol + "USDT"
        rest(p, "1d", f"a3/{p}_first", startTime=0, limit=1)
        status, path = rest(p, "1d", f"a3/{p}_week", startTime=first, endTime=last, limit=7)
        if status != 200 or json.loads(path.read_text()) == []:      # withdrawn since: ask the archive
            for m in (c.REVIEW["first"][:7], c.REVIEW["last"][:7]):
                archive(p, "1d", m)
    list(pool.map(pair, symbols))
    say(f"  Binance checked for {len(symbols)} symbols")


def main():
    c.RAW.mkdir(parents=True, exist_ok=True)
    load_done()
    say(f"start, python {sys.version.split()[0]}, {len(DONE)} files already present")
    for name, url in (("api.binance.com", f"{API}/api/v3/time"),
                      ("data.binance.vision", f"{ARCHIVE}/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-2025-05.zip.CHECKSUM")):
        status, _ = get(url, f"access/{name}")
        if status != 200:
            say(f"STOP: {name} answered {status}. Nothing else was requested.")
            return 1
    with ThreadPoolExecutor(8) as pool:
        a4()
        a1(pool, c.previous_month(datetime.now(timezone.utc)))
        a3(pool)
    for name, status, code in FAILED[:20]:
        say(f"NOT OBTAINED: {name} ({status}, {code})")
    say(f"finished: {len(DONE)} files, {len(FAILED)} not obtained. " +
        ("Run the same command again to retry them." if FAILED else "Nothing pending."))
    return bool(FAILED)


if __name__ == "__main__":
    sys.exit(main())
