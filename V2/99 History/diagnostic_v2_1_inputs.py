"""V2.1 scoping evidence from the existing V1 files. Diagnostic only, read-only.

Reports early and repeated candle versions, which version the D2 diagnostic reads, the
fingerprint of the D2 baseline inputs, and how the 12-month and USD 50M counts are derived.
It computes no signal outcome and writes nothing. Not product code. Needs pandas, pyarrow, numpy.

  python3 -B diagnostic_v2_1_inputs.py
"""
import hashlib
import sys

import pandas as pd

sys.dont_write_bytecode = True
import diagnostic_d2_signal_rules as d2

ROOT = d2.HERE.parents[1] / "data"
OHLCV = ["open", "high", "low", "close", "volume"]
SYMBOLS, DAY, FLOOR = ("BTCUSDT", "ETHUSDT"), d2.DAY, 50e6


def read(files, length):
    d = pd.concat([pd.read_parquet(f).assign(file=f.name) for f in sorted(files)], ignore_index=True)
    d["early"] = d.ingested_at < d.timestamp + length      # V1 stamps the start of the run
    return d


def versions(symbol, frame, length):
    curated = read((ROOT / "curated/ohlcv" / symbol / frame).glob("*.parquet"), length)
    raw = read((ROOT / "raw/binance" / symbol / frame).rglob("*.parquet"), length)
    read_by_d2 = curated.drop_duplicates("timestamp", keep="last").set_index("timestamp").sort_index()
    newest = curated.sort_values("ingested_at", kind="stable").drop_duplicates("timestamp", keep="last").set_index("timestamp")
    differs = (read_by_d2[OHLCV] != newest.loc[read_by_d2.index, OHLCV]).any(axis=1)
    late = raw[~raw.early]                                 # read after the close
    group = late.groupby("timestamp")
    agree = group[OHLCV].nunique().max(axis=1) == 1
    runs = group.run_id.nunique()
    bars = read_by_d2.index
    count = lambda mask: int(mask.reindex(bars, fill_value=False).sum())
    print(f"\n{symbol} {frame}: {len(bars)} candles, {len(curated)} curated rows, {int(curated.early.sum())} early rows "
          f"on {curated[curated.early].timestamp.nunique()} candles")
    print(f"  candles before 2026 with an early curated row: {curated[curated.early & (curated.timestamp < d2.CUTOFF)].timestamp.nunique()}; "
          f"with curated versions that differ: {int((curated[curated.timestamp < d2.CUTOFF].groupby('timestamp')[OHLCV].nunique().max(axis=1) > 1).sum())}")
    print(f"  raw reads after the close: two or more runs, all identical {count(agree & (runs >= 2))}; one run {count(runs == 1)}; "
          f"disagree {count(~agree)}; none {len(bars) - count(runs >= 1)}")
    for t in bars[read_by_d2.early | differs]:
        rows = curated[curated.timestamp == t]
        state = ("NOT FINAL, every version is early" if rows.early.all() else
                 "WRONG VERSION READ, a later one exists" if differs[t] else "early version equals the later one")
        print(f"  {t:%Y-%m-%d %H:%M} versions {len(rows)}, volume read {read_by_d2.volume[t]:.5f}, "
              f"newest {newest.volume[t]:.5f}: {state}")


def fingerprint(d):
    text = "\n".join(",".join([str(int(r.timestamp.timestamp()))] + [repr(float(getattr(r, x))) for x in OHLCV])
                     for r in d.itertuples())
    return hashlib.sha256(text.encode()).hexdigest()


def compare_daily(symbol):
    four, one = (d2.candles(symbol, f).d.set_index("timestamp") for f in ("4h", "1d"))
    days = four.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    days = days[four.resample("1D").size() == 6]
    both = days.index.intersection(one.index)
    a, b = days.loc[both], one.loc[both]
    bad = pd.DataFrame({x: (a[x] / b[x] - 1).abs() > 1e-9 for x in OHLCV})
    print(f"  {symbol}: {len(both)} complete days before 2026; differing: " +
          ("; ".join(f"{t:%Y-%m-%d} {'/'.join(x for x in OHLCV if bad.loc[t, x])}" for t in both[bad.any(axis=1)]) or "none"))


def missing_volume(symbol):
    """Daily volume minus the newest 4h volumes, on the two days with early candles."""
    newest = {}
    for frame, length in d2.TIMEFRAMES.items():
        d = read((ROOT / "curated/ohlcv" / symbol / frame).glob("*.parquet"), length)
        newest[frame] = d.sort_values("ingested_at", kind="stable").drop_duplicates("timestamp", keep="last").set_index("timestamp").volume
    for day in pd.to_datetime(["2026-05-10", "2026-05-11"], utc=True):
        four = newest["4h"][(newest["4h"].index >= day) & (newest["4h"].index < day + DAY)].sum()
        print(f"  {symbol} {day:%Y-%m-%d}: newest daily volume {newest['1d'][day]:.5f}, six newest 4h volumes {four:.5f}, "
              f"missing {newest['1d'][day] - four:.5f}")


def turnover(symbol, price):
    """Seven-day mean of price times base volume, on complete consecutive UTC days."""
    d = d2.candles(symbol, "1d").d.set_index("timestamp")
    q = (d[price] * d.volume).reindex(pd.date_range(d.index[0], d.index[-1], freq="1D"))
    return q.rolling(7, min_periods=7).mean()


def eligibility(frame):
    """History is judged at the signal close. Volume: seven complete UTC days, two conventions."""
    names = ("all research cases", "12 months of history")
    tests = {"close x base": ("close", 1), "low x base, certain": ("low", 1), "high x base, possible": ("high", 1),
             "close, USDT at 0.95": ("close", .95), "close, USDT at 1.05": ("close", 1.05)}
    total = dict.fromkeys(names, 0)
    kept = {rule: dict.fromkeys(tests, 0) for rule in ("as reported", "proposed O-2")}
    for symbol in SYMBOLS:
        start = d2.candles(symbol, "1d").d.timestamp[0] + pd.DateOffset(months=12)
        mean = {p: turnover(symbol, p) for p in ("close", "low", "high")}
        for e in d2.research_cases(d2.reactions(d2.candles(symbol, frame), d2.CORRECTED)):
            closes = e["time"] + d2.TIMEFRAMES[frame]
            total[names[0]] += 1
            if closes < start:
                continue
            total[names[1]] += 1
            # as reported: last day complete at the close; proposed: last day complete when the candle's day began
            last = {"as reported": closes.normalize() - DAY, "proposed O-2": e["time"].normalize() - DAY}
            for rule, day in last.items():
                for name, (p, k) in tests.items():
                    kept[rule][name] += bool(mean[p].get(day, float("nan")) * k >= FLOOR)
    print(f"  {frame}: " + ", ".join(f"{k} {v}" for k, v in total.items()))
    for rule, row in kept.items():
        print(f"    then USD 50M floor, {rule}: " + "; ".join(f"{k} {v}" for k, v in row.items()))


if __name__ == "__main__":
    print("1. CANDLE VERSIONS")
    for symbol in SYMBOLS:
        for frame, length in d2.TIMEFRAMES.items():
            versions(symbol, frame, length)
    print("\n2. D2 BASELINE INPUTS, candles that open before 2026-01-01")
    for symbol in SYMBOLS:
        for frame in d2.TIMEFRAMES:
            d = d2.candles(symbol, frame).d
            print(f"  {symbol} {frame}: {len(d)} candles, {d.timestamp.iloc[0]:%Y-%m-%d %H:%M} to "
                  f"{d.timestamp.iloc[-1]:%Y-%m-%d %H:%M}, sha256 {fingerprint(d)}")
    print("\n3. DAILY AGAINST SIX 4H CANDLES")
    for symbol in SYMBOLS:
        compare_daily(symbol)
    for symbol in SYMBOLS:
        missing_volume(symbol)
    print("\n4. ELIGIBILITY COUNTS, BTC and ETH, PROVISIONAL (price x base volume, not traded quote amount)")
    for symbol in SYMBOLS:
        m = turnover(symbol, "close")
        low = m[m < FLOOR]
        print(f"  {symbol}: first daily candle {d2.candles(symbol, '1d').d.timestamp[0]:%Y-%m-%d}; "
              f"{len(low)} seven-day windows below 50M, last ending {low.index.max():%Y-%m-%d}")
    for frame in d2.TIMEFRAMES:
        eligibility(frame)
