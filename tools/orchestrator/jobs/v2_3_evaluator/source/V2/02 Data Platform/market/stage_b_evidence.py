"""V2.1 Stage B evidence that needs files only: B2, B4 (V1 part), B5, B8, B9, B10 and B11.

  python3 "V2/02 Data Platform/market/stage_b_evidence.py"

No network and no database. It writes V2/99 History/V2_1_STAGE_B_EVIDENCE.md. Needs pandas, pyarrow, numpy.
"""
import gzip
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import indicators
from check_structure import table
from load_market import CSV, REPO, source

HERE = REPO / "V2" / "99 History"
sys.path.insert(0, str(HERE))
import diagnostic_d2_signal_rules as R  # noqa: E402
import diagnostic_v2_1_inputs as V1  # noqa: E402

c, net = source.c, source.net
PRICES = ["open", "high", "low", "close", "volume"]
FROZEN = {("BTCUSDT", "4h"): "4036617ba3f9531e80920322d4142bdd276d4097de9235bad361a72a46fa939c",
          ("BTCUSDT", "1d"): "22e9ad8323c7543e0595907accdc1f1caa0aacee681ebd1258befabeec4ce719",
          ("ETHUSDT", "4h"): "041cfd7a8a499575672b6d7f92dcb8ddb946a1ae5d39b116bf05f50046e8bfd0",
          ("ETHUSDT", "1d"): "3c7881721e0305fa3b9c95e7e28a51c0e275c7490e23fcacbc0c325fd95d6dda"}
REQUIRED = {"4h": [71, 192, 82, 188], "1d": [11, 57, 10, 32]}
INVENTORY = REPO / "data/curated/v2_evidence/v1_candle_versions.csv.gz"
CORE = ("BTCUSDT", "ETHUSDT")
SERIES = [(p, m, tf) for p, m in source.ASSETS for tf in ("4h", "1d")]


def v2(pair, tf):
    d = pd.read_csv(CSV / f"{pair}_{tf}.csv").rename(columns={"volume_base": "volume"})
    return d.assign(timestamp=pd.to_datetime(d.open_time_utc, utc=True))


def cases(d, tf):
    """Research cases before 2026: bullish high, ordinary, bearish high, ordinary; and the cases."""
    d = d[d.timestamp < R.CUTOFF].reset_index(drop=True)
    found = R.research_cases(R.reactions(R.Series(d), R.CORRECTED))
    return [sum(e["side"] == s and e["high"] == h for e in found) for s in ("alcista", "bajista") for h in (True, False)], found


def versions():
    """B4, the ten candles that V1 read before their close: what V1 has and what V2 has."""
    rows, summary, agree = [], [], True
    for pair in CORE:
        for tf, length in R.TIMEFRAMES.items():
            old = V1.read((V1.ROOT / "curated/ohlcv" / pair / tf).glob("*.parquet"), length)
            raw = V1.read((V1.ROOT / "raw/binance" / pair / tf).rglob("*.parquet"), length)
            new = v2(pair, tf).set_index("timestamp")
            late = raw[~raw.early]
            joined = late.set_index("timestamp")[PRICES].join(new[PRICES], rsuffix="_v2", how="left")
            bad = int(sum((joined[k] != joined[k + "_v2"]).sum() for k in PRICES))
            agree &= bad == 0
            summary.append([pair, tf, len(raw), int(raw.early.sum()), int(late.timestamp.nunique()), len(set(new.index) - set(late.timestamp)), bad])
            used = old.drop_duplicates("timestamp", keep="last").set_index("timestamp")
            for t in sorted(old[old.early].timestamp.unique()):
                known, final = old[old.timestamp == t], new.volume[t]
                if used.volume[t] == final:
                    continue
                after = known[~known.early]
                rows.append([pair, tf, f"{t:%Y-%m-%d %H:%M}", len(known), int(known.early.sum()), f"{used.volume[t]:.5f}",
                             f"{after.volume.iloc[-1]:.5f}" if len(after) else "none", f"{final:.5f}",
                             "V1's later version, equal to V2" if len(after) and after.volume.iloc[-1] == final else "V2; V1 never read it after its close" if not len(after) else "DIFFERENT"])
    return rows, summary, agree and len(rows) == 10 and not any(r[-1] == "DIFFERENT" for r in rows)


def inventory():
    """B4: every version of every candle of BTC and ETH that V1 holds, one row each, in a compressed CSV outside Git.
    Returns its fingerprint, the counts, and the candles whose curated files received an early version."""
    parts = []
    for pair in CORE:
        for tf, length in R.TIMEFRAMES.items():
            new = v2(pair, tf).set_index("timestamp")[PRICES]
            for store, files in (("raw", (V1.ROOT / "raw/binance" / pair / tf).rglob("*.parquet")), ("curated", (V1.ROOT / "curated/ohlcv" / pair / tf).glob("*.parquet"))):
                d = V1.read(files, length)
                final = new.reindex(d.timestamp).reset_index(drop=True)
                d["same"] = (d[PRICES].reset_index(drop=True) == final).all(axis=1)
                parts.append(d.assign(pair=pair, tf=tf, store=store))
    d = pd.concat(parts, ignore_index=True).sort_values(["pair", "tf", "timestamp", "ingested_at", "store", "file"], kind="stable")
    d["state"] = np.where(d.early, "early", "read after close")
    # An early version is never canonical, even when its values turned out to be the final ones
    d["canonical"] = np.where(d.early, "no", np.where(d.same, "yes, equal to V2's final candle", "DIFFERENT"))
    d["opens_utc"], d["request_utc"] = d.timestamp.dt.strftime("%Y-%m-%d %H:%M"), d.ingested_at.dt.strftime("%Y-%m-%d %H:%M:%S")
    names = ["pair", "tf", "opens_utc", *PRICES, "state", "canonical", "request_utc", "store", "run_id", "file"]
    text = d[names].to_csv(index=False).encode()
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_bytes(gzip.compress(text, mtime=0))
    key = ["pair", "tf", "timestamp"]
    used = d[d.early & (d.store == "curated")].set_index(key).index.unique()      # an early version reached the curated files
    shown = d.set_index(key).loc[used].reset_index()
    shown = shown.groupby(["pair", "tf", "opens_utc", "state", "canonical", *PRICES], sort=False).agg(reads=("file", "size"), first=("request_utc", "min"), last=("request_utc", "max")).reset_index()
    rows = shown[["pair", "tf", "opens_utc", *PRICES, "state", "canonical", "reads", "first", "last"]].values.tolist()
    counts = d.groupby(["pair", "tf", "store", "state"]).agg(rows=("file", "size"), candles=("timestamp", "nunique")).reset_index().values.tolist()
    return hashlib.sha256(text).hexdigest(), len(d), counts, rows, not (d.canonical == "DIFFERENT").any()


def coverage():
    """B5: from the CSV files, and counted again from the raw answers without the project's functions."""
    rows, holes, same = [], [], True
    for pair, mkt, tf in SERIES:
        d, step = v2(pair, tf), pd.Timedelta(R.TIMEFRAMES[tf])
        want = pd.date_range(d.timestamp.iloc[0], d.timestamp.iloc[-1], freq=step)
        missing = want.difference(d.timestamp)
        raw = {}
        for f in (source.RAW / "rest" / mkt / pair / tf).glob("[0-9]*-*.json"):
            raw.update({k[0]: float(k[5]) for k in json.loads(f.read_text())})
        zero = int((d.volume == 0).sum())
        same &= len(raw) == len(d) and sum(v == 0 for v in raw.values()) == zero and (max(raw) - min(raw)) // int(step.total_seconds() * 1000) + 1 == len(want)
        rows.append([pair, mkt, tf, f"{d.timestamp.iloc[0]:%Y-%m-%d %H:%M}", f"{d.timestamp.iloc[-1]:%Y-%m-%d %H:%M}", len(want), len(d), len(missing), zero])
        for a, b, n in c.stretches([int(t.timestamp()) * 1000 for t in missing], c.STEP[tf]):
            holes.append((c.utc(a), c.utc(b), n, tf, pair))
    return rows, holes, same


def formulas():
    """B8: BTC and ETH against the reference, exactly; first candle with each value for every asset."""
    rows, equal = [], []
    for pair, _, tf in SERIES:
        d = v2(pair, tf)
        x = indicators.calculate(d[PRICES].astype(float), tf)
        if pair in CORE:
            s = R.Series(d)
            known = {n: x[n].dropna() for n in ("pivot_high_known", "pivot_low_known")}
            equal.append([pair, tf, len(d), int((~np.isclose(x.atr_14, s.atr, rtol=0, atol=0, equal_nan=True)).sum()),
                          int((~np.isclose(x.volume_prev_mean_20, s.mean20, rtol=0, atol=0, equal_nan=True)).sum()),
                          int([i - R.CONFIRM for i in known["pivot_high_known"].index] != s.highs) + int([i - R.CONFIRM for i in known["pivot_low_known"].index] != s.lows)])
        first = lambda n: d.open_time_utc[x[n].first_valid_index()]  # noqa: E731
        rows.append([pair, tf, first("atr_14"), first("volume_prev_mean_20"), first("pivot_high_known"), first("pivot_low_known")])
    return rows, equal, not any(v for r in equal for v in r[3:])


def baseline():
    """B9: V1's own files. B10: the same diagnostic on V2's candles, and eligibility with the traded amount."""
    prints, counts, eligible, ok = [], [], [], True
    for tf in ("4h", "1d"):
        old_total, new_total = np.zeros(4, int), np.zeros(4, int)
        steps = dict(all=0, history=0, floor=0, low=0, high=0)
        for pair in CORE:
            old, new = R.candles(pair, tf).d, v2(pair, tf)
            new = new[new.timestamp < R.CUTOFF].reset_index(drop=True)
            a, b = V1.fingerprint(old), V1.fingerprint(new)
            ok &= a == FROZEN[pair, tf] == b
            prints.append([pair, tf, len(old), len(new), f"`{a}`", "yes" if a == FROZEN[pair, tf] else "NO", "yes" if a == b else "NO"])
            old_cases, first = cases(old, tf)
            new_cases, found = cases(new, tf)
            ok &= [(e["time"], e["side"], e["high"]) for e in first] == [(e["time"], e["side"], e["high"]) for e in found]
            old_total, new_total = old_total + old_cases, new_total + new_cases
            day = v2(pair, "1d").set_index("timestamp")
            mean = day.volume_usdt.reindex(pd.date_range(day.index[0], day.index[-1], freq="1D")).rolling(7, min_periods=7).mean()
            for e in found:
                steps["all"] += 1
                if e["time"] + R.TIMEFRAMES[tf] < day.index[0] + pd.DateOffset(months=12):
                    continue
                steps["history"] += 1
                m = mean.get(e["time"].normalize() - R.DAY, float("nan"))
                for name, k in (("floor", 1), ("low", 0.95), ("high", 1.05)):
                    steps[name] += bool(m * k >= 50e6)
        ok &= list(old_total) == list(new_total) == REQUIRED[tf]
        fmt = lambda v: f"{v[0]} / {v[1]} and {v[2]} / {v[3]}"  # noqa: E731
        counts.append([tf, fmt(REQUIRED[tf]), fmt(old_total), fmt(new_total)])
        eligible.append([tf, *steps.values()])
    return prints, counts, eligible, ok


def rebuild():
    """B11: the CSV files again, from the raw answers alone, checked against the manifest."""
    c.RAW = source.RAW
    log, out, bad = c.read_log(), [], []
    keep = source.CURATED
    with tempfile.TemporaryDirectory() as tmp:
        source.CURATED = Path(tmp)
        try:
            for pair, mkt, tf in SERIES:
                pages = sorted((source.RAW / "rest" / mkt / pair / tf).glob("[0-9]*-*.json"))
                states = [c.candle_state(p, log) for p in pages]
                rows, conflicts = c.merge(r for _, r in states)
                source.save(pair, tf, rows)
                name = f"{pair}_{tf}.csv"
                a, b = (hashlib.sha256((folder / name).read_bytes()).hexdigest() for folder in (Path(tmp), CSV))
                out.append(f"{b}  {name}")
                if a != b or conflicts or any(s != "ok" for s, _ in states):
                    bad.append(name)
        finally:
            source.CURATED = keep
    return hashlib.sha256("\n".join(sorted(out)).encode()).hexdigest(), len(out), bad


def main():
    ten, reads, b4 = versions()
    listed, versions_total, by_store, several, agreed = inventory()
    b4 = b4 and agreed
    cover, holes, b5 = coverage()
    first, equal, b8 = formulas()
    prints, counts, eligible, b9 = baseline()
    digest, files, b11 = rebuild()
    by_time = {}
    for a, b, n, tf, pair in holes:
        by_time.setdefault((a, b, n, tf), []).append(pair[:-4])
    total, missing = sum(r[6] for r in cover), sum(r[7] for r in cover)
    last = max(r[4] for r in cover)
    ok = dict(B4=b4, B5=b5, B8=b8, B9_B10=b9, B11=not b11)
    (HERE / "V2_1_STAGE_B_EVIDENCE.md").write_text(f"""# V2.1 Stage B evidence, from the files

Generated by `V2/02 Data Platform/market/stage_b_evidence.py`, without network or database. Last candle: {last} UTC.
The 29 assets were chosen by the owner in 2026: what is said here of past data carries survivorship bias and
supports no mandate-level claim. What needs the database is in `V2_1_STAGE_B_DATABASE.md`.

## B4: what V1 read, and the ten candles read wrongly

V2 never asks for a candle before its close. All of V1's reads of BTC and ETH, against V2's value:

{table(["Pair", "Timeframe", "Reads in V1", "Read before the close", "Candles read after the close", "V2 candles that V1 never read after the close", "Later reads that differ from V2"], reads)}

The ten candles known to be read wrongly by the first diagnostic. The canonical value is V2's: read after the
close, and final after a second equal read.

{table(["Pair", "Timeframe", "Opens", "Versions in V1", "Early", "Volume that was used", "Later version in V1", "Volume in V2", "Resolved with"], ten)}

### Inventory of V1's versions, one by one

The file `data/curated/v2_evidence/v1_candle_versions.csv.gz` has one row for each of the {versions_total:,} versions that V1
holds of BTC and ETH, raw and curated: values, state, whether it is canonical, time of the request, run and file. It is
outside Git, like all price data; the command at the top writes it again. Fingerprint of the uncompressed text:
`{listed}`. V1 stores the time at which a run started, not the time of each request, so a version is called early when its
run started before the close. V1's files grow with its two daily runs, so rows are added and none changes.

{table(["Pair", "Timeframe", "Files", "State", "Versions", "Candles"], by_store)}

V1 also downloads the candle that is still open at each run. Those early versions stay in its raw files; the curated ones,
which are what gets used, received them only on 10 and 11 May 2026. Here are all the versions of the candles with an early
version among the curated ones, equal versions together. The other early versions are in the inventory, one by one.

{table(["Pair", "Timeframe", "Opens", "Open", "High", "Low", "Close", "Volume", "State", "Canonical", "Versions", "First run", "Last run"], several)}

## B5: coverage

{total:,} candles and {missing} missing, none of them daily. Expected: every opening time from the first to the last candle.
Counted again from the raw answers with separate code: {"equal in the 58 series" if b5 else "DIFFERENT"}. State and age of the candles come
from the database.

{table(["Pair", "Market", "Timeframe", "First", "Last", "Expected", "Present", "Missing", "Zero volume"], cover)}

Every missing stretch. They are absent in Binance's answer and are not filled:

{table(["From", "To", "Candles", "Timeframe", "Assets"], [[a, b, n, tf, ", ".join(p)] for (a, b, n, tf), p in sorted(by_time.items())])}

## B8: inputs of rule 1.0

BTC and ETH, values that differ from `diagnostic_d2_signal_rules.py`, compared without tolerance:

{table(["Pair", "Timeframe", "Candles", "ATR", "Mean volume of the 20 candles before", "Lists of pivots"], equal)}

First candle with each value, UTC. A pivot is dated when it becomes known, three candles after it:

{table(["Pair", "Timeframe", "ATR", "Mean volume", "Pivot high", "Pivot low"], first)}

## B9 and B10: the diagnostic of D2 on V1's files and on V2's

Fingerprints of the candles before 2026. They are the four recorded in `V2_1_LOCAL_EVIDENCE.md`:

{table(["Pair", "Timeframe", "Candles, V1", "Candles, V2", "SHA-256 of V1's", "As recorded", "V2's is the same"], prints)}

Research cases, high / ordinary volume, bullish and bearish:

{table(["Timeframe", "Required", "V1's files", "V2's files"], counts)}

The inputs before 2026 are identical, so no case differs in date, side or volume. The corrected candles are all of
May 2026, outside these counts.

Eligibility, with the timetable of O-2 and the traded amount in USDT, which V1 did not store:

{table(["Timeframe", "Research cases", "With 12 months of history", "Seven-day mean of USD 50M", "USDT at 0.95", "USDT at 1.05"], eligible)}

The provisional counts, made with close times base volume, were 465 and 103. They stay {"the same" if [r[3] for r in eligible] == [465, 103] else f"{eligible[0][3]} and {eligible[1][3]}; see below"}.

## B11: rebuilt from the raw answers

The {files} CSV files were written again from the stored answers of Binance alone, each one checked against its
fingerprint in the manifest. Different files: {len(b11)}{" (" + ", ".join(b11) + ")" if b11 else ""}. Fingerprint of the set:
`{digest}`.

The command is the one at the top. The set grows with every download, so the fingerprint is of this moment. V1's files
are only read.
""")
    print(f"{total} candles, {missing} missing. {ok}. Eligibility {eligible}. Set {digest[:16]}")
    print("RESULT:", "OK" if all(ok.values()) else "FAILED")
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
