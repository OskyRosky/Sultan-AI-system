"""V2.1 Stage A: download public Binance candles and, if a free key exists, one
CoinMarketCap ranking. Runs on the owner's Mac. Needs python3 and curl, nothing else.

  python3 "V2/02 Data Platform/stage_a/collect.py"

Writes only to data/raw/v2_stage_a/, which Git ignores. It can be repeated: a file is not
requested again once it is good. A bad one is moved to `_rejected` and requested again.
CoinMarketCap receives exactly one request per run, for one ranking, without retries, and
none once that ranking is stored. No trading endpoint, no order, no paid request.
The key is read from V2/02 Data Platform/.env, handed to curl through standard input, and
never printed, logged or saved.
"""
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
RANKING = f"coinmarketcap/listings_{c.REVIEW['ranking']}.json"
LOCK = threading.Lock()
LOG, DONE, FAILED = {}, set(), []


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def say(text):
    line = f"[{now()}] {text}"
    print(line, flush=True)
    with LOCK, open(c.RAW / "collect.log", "a") as f:
        f.write(line + "\n")


def record(entry):
    with LOCK:
        with open(c.RAW / "manifest.jsonl", "a") as f:
            f.write(json.dumps(entry) + "\n")
        if entry.get("event"):
            LOG.pop(entry["file"], None)
        else:
            LOG[entry["file"]] = entry


def judge(name):
    """'final' is never requested again, 'retry' is, 'failed' is and is reported."""
    path, entry = c.RAW / name, LOG[name]
    if name.startswith("rest/"):
        state, _ = c.candle_state(path, LOG)
        if state == "empty" and name.startswith(("rest/a3/", "rest/a4")):
            return "retry", state
        return ("failed" if state.startswith("failed") else "final"), state
    if name.startswith("coinmarketcap/"):
        outcome, detail, _ = c.ranking_file(path, LOG)
        return ("final" if outcome == "ok" else "failed"), f"{outcome}: {detail}"
    if name.startswith("archive/"):                   # a ZIP and its checksum are judged together
        state = c.archive_state(c.RAW / name.replace(".CHECKSUM", ""), LOG)
        return ("final" if state in ("verified", "not published") else "failed"), state
    return ("final" if entry["status"] == 200 else "failed"), f"HTTP {entry['status']}"


def load_done():
    LOG.clear()
    DONE.clear()
    LOG.update(c.read_log())
    DONE.update(n for n in LOG if not n.startswith("access/") and judge(n)[0] == "final")


def set_aside(name, why):
    """Keep a file that is not evidence, out of the way of the analysis and of the next download."""
    path = c.RAW / name
    if not path.is_file():
        return
    top, rest_of_name = name.split("/", 1)
    to = c.RAW / top / "_rejected" / f"{rest_of_name}.{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}"
    to.parent.mkdir(parents=True, exist_ok=True)
    entry = dict(event="set aside", file=name, to=to.relative_to(c.RAW).as_posix(), at=now(), reason=why, sha256=c.sha256(path))
    path.rename(to)
    record(entry)


def fetch(url, path, key=None):
    """One curl call. Returns (HTTP status or 0, curl exit code)."""
    config = f'url = "{url}"\noutput = "{path}"\ndump-header = "{path}.headers"\n'
    if key:
        config += f'header = "X-CMC_PRO_API_KEY: {key}"\nheader = "Accept: application/json"\n'
    r = subprocess.run(["curl", "-sS", "--retry", "0" if key else "3", "-m", "90", "-w", "%{http_code}", "--config", "-"],
                       input=config, capture_output=True, text=True)
    return (int(r.stdout[-3:] or 0) if r.returncode == 0 else 0), r.returncode


def get(url, name, key=None):
    """Download unless a good copy exists. Every attempt is one line in the manifest."""
    path = c.RAW / name
    if name in DONE:
        return LOG[name]["status"], path
    if not name.startswith("access/"):                # access is tested on every run
        set_aside(name, judge(name)[1] if name in LOG else "present without a download record")
    path.parent.mkdir(parents=True, exist_ok=True)
    started = now()
    status, code = fetch(url, path, key)
    saved = path.is_file()
    record(dict(file=name, url=url, started=started, received=now(), status=status, curl_exit=code,
                bytes=path.stat().st_size if saved else 0, sha256=c.sha256(path) if saved else None))
    if not name.startswith("archive/"):
        state, why = judge(name)
        if state == "final" and not name.startswith("access/"):
            DONE.add(name)
        elif state == "failed":
            FAILED.append((name, why))
    return status, path


def rest(pair, tf, name, **params):
    q = "".join(f"&{k}={v}" for k, v in params.items())
    return get(f"{API}/api/v3/klines?symbol={pair}&interval={tf}{q}", f"rest/{name}.json")


def archive(pair, tf, period, kind="monthly"):
    """Path of one archive file that matches its published checksum, or None."""
    base = f"{pair}-{tf}-{period}.zip"
    name, url = f"archive/{kind}/{pair}/{tf}/{base}", f"{ARCHIVE}/{kind}/klines/{pair}/{tf}/{base}"
    if name not in DONE:
        status, path = get(url, name)
        if status == 200:
            DONE.discard(name + ".CHECKSUM")
            get(url + ".CHECKSUM", name + ".CHECKSUM")
        state, why = judge(name)
        if state == "failed":
            FAILED.append((name, why))
            return None
        DONE.update({name, name + ".CHECKSUM"})
    return c.RAW / name if judge(name)[1] == "verified" else None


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


def a1(pool):
    pairs = {}
    for i in c.INTERVALS:
        end = c.utc(c.ms(i["last"]) - 1)[:7]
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
                _, page = c.candle_state(path, LOG)
                pages += 1
                if len(page) < 1000 or page[-1][0] >= c.ms(end + "-28"):
                    break
                start = page[-1][0] + 1
            inside = set(range(min(rows), max(rows), step)) - set(rows) if rows else set()
            days = sorted({c.utc(t)[:10] for a, b, n in c.stretches(inside, step) if n * step <= 10 * c.STEP["1d"]
                           for t in range(a, b + 1, step)})
            found = [p for p in pool.map(lambda d: archive(pair, tf, d, "daily"), days) if p]
            say(f"  {tf}: {len(files)} verified monthly files, {len(rows)} candles, live pages {pages} (HTTP {status}), "
                f"{len(inside)} holes, {len(found)} of {len(days)} daily files verified for short holes")


def read_key():
    if not ENV.is_file():
        return None
    for line in ENV.read_text().splitlines():
        m = re.fullmatch(r"\s*(?:export\s+)?CMC_PRO_API_KEY\s*=\s*[\"']?([A-Za-z0-9-]+)[\"']?\s*", line)
        if m:
            return m.group(1)
    return None


def a3(pool):
    day = c.REVIEW["ranking"]
    if RANKING not in DONE:
        key = read_key()
        if not key:
            record(dict(file=RANKING, outcome="missing credentials", received=now(), status=0, curl_exit=0, sha256=None))
            say("A3: missing credentials, no CMC_PRO_API_KEY in V2/02 Data Platform/.env. Nothing requested; A3 stays open.")
            return
        get(f"{CMC}/v1/cryptocurrency/listings/historical?date={day}&limit=100&convert=USD", RANKING, key)
        for f in (c.RAW / "coinmarketcap").rglob("*"):
            if f.is_file() and key.encode() in f.read_bytes():
                sys.exit("STOP: the key was found in a saved file. Delete data/raw/v2_stage_a/coinmarketcap.")
    path = c.RAW / RANKING
    outcome, detail, data = c.ranking_file(path, LOG)
    say(f"A3: ranking {day}: {outcome}. {detail}")
    if outcome != "ok":
        say("  A3 stays open." + (" The provider states a plan limit; it counts only if the key is on the free plan."
                                  if outcome == "explicit plan restriction" else " This does not show a free-plan limit."))
        return
    pairs = {a["symbol"] + "USDT" for a in data if re.fullmatch(r"[A-Z0-9]+", a["symbol"])}
    notes = c.RAW / "derived" / "a3_evidence.json"
    pairs |= {x["pair"] for e in (json.loads(notes.read_text()) if notes.is_file() else {}).values()
              for x in c.listings(e.get("pair")) if re.fullmatch(r"[A-Z0-9]+", str(x.get("pair") or ""))}
    first, last = c.ms(c.REVIEW["first"]), c.ms(c.REVIEW["last"])

    def candles(p):
        rest(p, "1d", f"a3/{p}_first", startTime=0, limit=1)
        _, path = rest(p, "1d", f"a3/{p}_week", startTime=first, endTime=last, limit=7)
        if c.candle_state(path, LOG)[0] != "ok":      # withdrawn since, or a failure: ask the archive
            for m in (c.REVIEW["first"][:7], c.REVIEW["last"][:7]):
                archive(p, "1d", m)
    list(pool.map(candles, sorted(pairs - {"USDTUSDT"})))

    def history(e):                                   # daily series from the listing notice to the cut-off
        start, page = c.ms(e["valid_from"]), 0
        start -= start % c.STEP["1d"]
        while start <= last:
            _, path = rest(e["pair"], "1d", f"a3/{e['pair']}_days_{page:03d}", startTime=start, endTime=last, limit=1000)
            _, rows = c.candle_state(path, LOG)
            if len(rows) < 1000:
                break
            start, page = rows[-1][0] + c.STEP["1d"], page + 1
    open_listings = [x for e in (json.loads(notes.read_text()) if notes.is_file() else {}).values() for x in c.listings(e.get("pair"))
                     if x.get("pair") and x.get("valid_from") and not x.get("valid_to")]
    list(pool.map(history, open_listings))
    say(f"  daily series asked for {len(open_listings)} listings")
    say(f"  Binance asked for {len(pairs)} pairs")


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
        a1(pool)
        a3(pool)
    for name, why in FAILED[:20]:
        say(f"NOT OBTAINED: {name} ({why})")
    say(f"finished: {len(DONE)} files, {len(FAILED)} not obtained. " +
        ("Run the same command again to retry them." if FAILED else "Nothing pending."))
    return bool(FAILED)


if __name__ == "__main__":
    sys.exit(main())
