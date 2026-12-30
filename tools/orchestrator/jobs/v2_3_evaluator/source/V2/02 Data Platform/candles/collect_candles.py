"""V2, Block 1: every 4h and daily candle of the owner's asset list, from Binance's public endpoints.

  python3 "V2/02 Data Platform/candles/collect_candles.py"

Runs on the owner's Mac. Needs python3 and curl; no key, no account, no order, no cost.
Raw answers go to data/raw/v2_candles/ and one CSV per asset and timeframe to
data/curated/v2_candles/. Git ignores both. It can be repeated: it asks only for what is new.
An asset that fails is reported and the others continue. Only closed candles are requested.
"""
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage_a"))
import collect as net  # noqa: E402  download, manifest and retry rules of Stage A, unchanged
import common as c  # noqa: E402

RAW = c.REPO / "data" / "raw" / "v2_candles"
CURATED = c.REPO / "data" / "curated" / "v2_candles"
REPORT = Path(__file__).resolve().parent / "COVERAGE.md"
PAGE = 1000

# Owner's TradingView list, 2026-12-27. SHIB uses its spot pair instead of the 1000SHIB perpetual.
# Monero left Binance spot in February 2024, so it is read from its perpetual contract.
SPOT = ("BTC ETH ADA SOL BNB TRX SHIB DOGE HBAR FET XLM TWT RUNE FIL NEAR DOT UNI XRP ETC AVAX LINK DASH "
        "LTC BCH WOO PEPE SUSHI TAO").split()
PERPETUAL = ["XMR"]
ASSETS = [(s + "USDT", "spot") for s in SPOT] + [(s + "USDT", "perpetual") for s in PERPETUAL]
URL = {"spot": "https://api.binance.com/api/v3/klines", "perpetual": "https://fapi.binance.com/fapi/v1/klines"}
COLUMNS = ("open_time_utc", "open", "high", "low", "close", "volume_base", "volume_usdt", "trades")


def last_closed(now_ms, step):
    """Opening time of the last candle that closed at least one minute ago."""
    return (now_ms - 60_000) // step * step - step


def klines(pair, market, tf, name, **params):
    q = "".join(f"&{k}={v}" for k, v in params.items())
    _, path = net.get(f"{URL[market]}?symbol={pair}&interval={tf}{q}", f"rest/{market}/{pair}/{tf}/{name}.json")
    return c.candle_state(path, net.LOG)


def drop_older_reads(market, pair, tf, start, stop, rows):
    """The last page grows with every run. An older copy goes only if the new one repeats it exactly."""
    new = dict(rows)
    for old in (c.RAW / "rest" / market / pair / tf).glob(f"{start}-*.json"):
        if int(old.stem.split("-")[1]) < stop:
            state, before = c.candle_state(old, net.LOG)
            if state == "ok" and all(new.get(t) == r for t, r in before):
                old.unlink()
                Path(f"{old}.headers").unlink(missing_ok=True)


def series(pair, market, tf, now_ms):
    """(rows by opening time, times where two answers disagree, problem or None)."""
    step = c.STEP[tf]
    last = last_closed(now_ms, step)
    state, found = klines(pair, market, tf, "first", startTime=0, limit=1)
    if state != "ok":
        return {}, set(), state
    batches, problem = [], None
    for start in range(found[0][0], last + 1, PAGE * step):
        stop = min(start + (PAGE - 1) * step, last)       # fixed bounds: a stored page never changes
        state, rows = klines(pair, market, tf, f"{start}-{stop}", startTime=start, endTime=stop, limit=PAGE)
        if state not in ("ok", "empty"):
            problem = f"{c.utc(start)[:10]}: {state}"
        batches.append([r for r in rows if start <= r[0] <= stop])
        if state == "ok":
            drop_older_reads(market, pair, tf, start, stop, rows)
    rows, conflicts = c.merge(batches)
    return rows, conflicts, problem


def check(rows, tf, now_ms):
    step, last = c.STEP[tf], last_closed(now_ms, c.STEP[tf])
    want = c.grid(min(rows), last + step, step)
    missing = [t for t in want if t not in rows]
    bad = [t for t, r in rows.items() if not r["low"] <= min(r["open"], r["close"]) <= max(r["open"], r["close"]) <= r["high"]]
    return dict(first=c.utc(min(rows)), last=c.utc(max(rows)), expected=len(want), present=len(rows), missing=missing,
                stretches=c.stretches(missing, step), zero=sum(r["base"] == 0 for r in rows.values()), bad=bad,
                stray=[t for t in rows if t % step])


def daily_differences(four, day):
    """Days whose six 4h candles are all present but do not add up to the daily base volume."""
    out = []
    for t, d in day.items():
        parts = [four.get(t + i * c.STEP["4h"]) for i in range(6)]
        if all(parts) and sum(p["base"] for p in parts) != d["base"]:
            out.append(t)
    return out


def save(pair, tf, rows):
    path = CURATED / f"{pair}_{tf}.csv"
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for t in sorted(rows):
            r = rows[t]
            w.writerow([c.utc(t), *(format(r[k], "f") for k in ("open", "high", "low", "close", "base", "quote")), r["trades"]])
    temporary.replace(path)


def run(pool, now_ms):
    jobs = {(p, m, tf): pool.submit(series, p, m, tf, now_ms) for p, m in ASSETS for tf in c.STEP}
    out = []
    for pair, market in ASSETS:
        got = {tf: jobs[pair, market, tf].result() for tf in c.STEP}
        differ = daily_differences(got["4h"][0], got["1d"][0])
        for tf, (rows, conflicts, problem) in got.items():
            r = dict(pair=pair, market=market, tf=tf, problem=problem, conflicts=len(conflicts), differ=len(differ))
            if rows:
                r.update(check(rows, tf, now_ms))
                if not problem or not (CURATED / f"{pair}_{tf}.csv").is_file():   # never replace a file with less
                    save(pair, tf, rows)
            out.append(r)
            net.say(f"{pair} {market} {tf}: " + (f"{r['present']} of {r['expected']} candles, {r['first']} to {r['last']}" if rows else "no candles")
                    + (f". PROBLEM: {problem}" if problem else ""))
    return out


def report(results, now_ms):
    lines = ["# Candle coverage", "",
             f"Generated by `collect_candles.py` at {c.utc(now_ms)} UTC. Closed candles only, each read once from Binance.", "",
             "The 29 assets were chosen by the owner in 2026: past data on them carries survivorship bias and supports no", "mandate-level claim.", "",
             "| Pair | Market | Timeframe | First | Last | Present | Expected | Missing | Longest gap | Zero volume | Problem |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in results:
        if "first" not in r:
            lines.append(f"| {r['pair']} | {r['market']} | {r['tf']} | — | — | 0 | — | — | — | — | {r['problem']} |")
            continue
        gap = max(r["stretches"], key=lambda s: s[2], default=None)
        notes = [r["problem"]] if r["problem"] else []
        notes += [f"{n} {what}" for n, what in ((r["conflicts"], "conflicting"), (len(r["bad"]), "with impossible prices"), (len(r["stray"]), "off the grid")) if n]
        if r["tf"] == "1d" and r["differ"]:
            notes.append(f"{r['differ']} days differ from their 4h candles")
        lines.append(f"| {r['pair']} | {r['market']} | {r['tf']} | {r['first']} | {r['last']} | {r['present']} | {r['expected']} | {len(r['missing'])} | "
                     f"{f'{gap[2]} from {c.utc(gap[0])}' if gap else '—'} | {r['zero']} | {'; '.join(notes) or '—'} |")
    REPORT.write_text("\n".join(lines) + "\n")


def collect():
    """Bring the files up to date. Returns (one result per asset and timeframe, clock used)."""
    c.RAW = RAW                                           # Stage A's helpers write where this points
    RAW.mkdir(parents=True, exist_ok=True)
    CURATED.mkdir(parents=True, exist_ok=True)
    net.load_done()
    now_ms = int(time.time() * 1000)
    net.say(f"start, {len(ASSETS)} assets, 4h and 1d")
    with ThreadPoolExecutor(6) as pool:
        results = run(pool, now_ms)
    ready = sum(all("first" in r and not r["problem"] for r in results if r["pair"] == p) for p, _ in ASSETS)
    net.say(f"finished: {ready} of {len(ASSETS)} assets complete, {sum(r.get('present', 0) for r in results)} candles, "
            f"{sum(len(r.get('missing', [])) for r in results)} missing at the source")
    return results, now_ms


def main():
    report(*collect())


if __name__ == "__main__":
    main()
