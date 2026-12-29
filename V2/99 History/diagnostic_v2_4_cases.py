"""V2.4, before anything is built: which cases there are, on which candles. **It computes no outcome.**

  python3 -B "V2/99 History/diagnostic_v2_4_cases.py"        about one minute; pandas and numpy; no network, no database

Planning evidence for V2_4_EVALUATION.md, not product code. It reads the CSV files of the candles up to a fixed moment and the
frozen reference of rule 1.0. For each case it looks at the times of the candles of its window, to know if one is missing, and never
at their prices. It writes V2_4_SNAPSHOT.csv (fingerprint of each series), V2_4_COUNTS.md, and the list of cases outside Git.
"""
import csv
import hashlib
import io
import math
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "V2/02 Data Platform/candles")]
import diagnostic_d2_signal_rules as R  # noqa: E402
from collect_candles import ASSETS, CURATED  # noqa: E402

T = lambda x: pd.Timestamp(x, tz="UTC")  # noqa: E731
START_2026, END_2026 = T("2026-01-01"), T("2027-01-01")
CUT = T("2026-12-27 16:00")                             # every candle of the snapshot had closed by this moment
FLOOR, MONTHS = 50_000_000, 12
Z = 2.4977054744 + 0.8416212336                         # normal quantiles 0.99375 and 0.80
TF = {"4h": R.CANDLE, "1d": R.DAY}
SIDES = {"alcista": "bullish", "bajista": "bearish"}
LIST = REPO / "data/curated/v2_evaluation/v2_4_cases.csv"
FIELDS = ("asset", "timeframe", "side", "opens_utc", "volume", "band", "period", "window", "candles", "group")


def raw(pair, tf, before):
    """Header and lines of the file whose candle had closed by `before`, byte by byte."""
    lines = (CURATED / f"{pair}_{tf}.csv").read_bytes().splitlines(keepends=True)
    last = f"{before - TF[tf]:%Y-%m-%d %H:%M}".encode()
    return lines[:1] + [x for x in lines[1:] if x[:16] <= last]


def series(pair, tf):
    d = pd.read_csv(io.BytesIO(b"".join(raw(pair, tf, CUT)))).rename(columns={"volume_base": "volume"})
    return d.assign(timestamp=pd.to_datetime(d.open_time_utc, utc=True))


def group(market, opened, published, first, amounts, usd=1.0):
    """The first reason that applies. "primary" only if none does."""
    if market != "spot":
        return "perpetual contract"
    day = opened.normalize()
    week = [amounts.get(day - n * R.DAY) for n in range(1, 8)]
    if None in week:
        return "volume unverified"
    if math.fsum(week) / 7 * usd < FLOOR:
        return "little volume"
    return "primary" if published >= first + pd.DateOffset(months=MONTHS) else "less than 12 months"


def one(asset):
    pair, market = asset
    daily = series(pair, "1d")
    amounts, first = dict(zip(daily.timestamp, daily.volume_usdt)), daily.timestamp.iloc[0]
    out, prints, moved, shown = [], [], Counter(), []
    for tf, step in TF.items():
        d = series(pair, tf)
        here = set(d.timestamp)
        for name, before in (("development", START_2026), ("whole", CUT)):
            lines = raw(pair, tf, before)
            prints.append([pair, market, tf, name, len(lines) - 1, lines[1][:16].decode() if len(lines) > 1 else "", lines[-1][:16].decode(), hashlib.sha256(b"".join(lines)).hexdigest()])
        found = R.reactions(R.Series(d), R.CORRECTED)
        for e in R.screen_alerts(found):              # the signals issued on screen: another spacing, for decision E-4
            published = e["time"] + step
            if published + R.FIVE_DAYS <= START_2026 and all(published + k * step in here for k in range(int(R.FIVE_DAYS / step))):
                shown.append((group(market, e["time"], published, first, amounts), tf, SIDES[e["side"]], ("near", "middle", "far")[R.band_of(e["distance"])], f"{e['time']:%Y-%m}"))
        for e in R.research_cases(found):
            opened, published = e["time"], e["time"] + step
            end = published + R.FIVE_DAYS
            period = ("development" if end <= START_2026 else "crosses into 2026" if published < START_2026 else "2026" if end <= END_2026 else "after 2026")
            wanted = [published + k * step for k in range(int(R.FIVE_DAYS / step))]
            due = [t for t in wanted if t + step <= CUT]
            g = group(market, opened, published, first, amounts)
            moved[tf, period] += len({group(market, opened, published, first, amounts, u) == "primary" for u in (0.95, 1.0, 1.05)}) > 1
            out.append((pair, tf, SIDES[e["side"]], f"{opened:%Y-%m-%d %H:%M}", "high" if e["high"] else "ordinary", ("near", "middle", "far")[R.band_of(e["distance"])],
                        period, "closed" if end <= CUT else "open", "complete" if all(t in here for t in due) else "missing", g))
    return out, prints, moved, shown


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def detect(n):
    """(bands after merging, minimum detectable difference in points). n[band] = [high, ordinary]."""
    merged = R.merge_bands(n)
    if not merged:
        return "one: inconclusive by rule", "—"
    high = sum(c[0] for _, c in merged)
    return len(merged), f"{100 * Z * math.sqrt(sum((c[0] / high) ** 2 * 0.25 * (1 / c[0] + 1 / c[1]) for _, c in merged)):.2f}"


def main():
    with Pool() as pool:
        done = pool.map(one, ASSETS, chunksize=1)
    cases = sorted(c for d in done for c in d[0])
    text = io.StringIO()
    w = csv.writer(text, lineterminator="\n")
    w.writerow(FIELDS)
    w.writerows(cases)
    LIST.parent.mkdir(parents=True, exist_ok=True)
    LIST.write_text(text.getvalue())
    digest = hashlib.sha256(text.getvalue().encode()).hexdigest()
    with open(HERE / "V2_4_SNAPSHOT.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["asset", "market", "timeframe", "part", "candles", "first_open_utc", "last_open_utc", "sha256"])
        w.writerows(p for d in done for p in d[1])
    snapshot = hashlib.sha256((HERE / "V2_4_SNAPSHOT.csv").read_bytes()).hexdigest()
    reference = hashlib.sha256((HERE / "diagnostic_d2_signal_rules.py").read_bytes()).hexdigest()
    moved = sum((d[2] for d in done), Counter())
    rows = [dict(zip(FIELDS, c)) for c in cases]
    n = lambda **k: sum(all(r[a] == b for a, b in k.items()) for r in rows)  # noqa: E731
    kinds = [(tf, s) for tf in TF for s in SIDES.values()]
    head = ["4h bullish", "4h bearish", "1D bullish", "1D bearish"]
    pair = lambda **k: [f"{n(timeframe=tf, side=s, volume='high', **k)} / {n(timeframe=tf, side=s, volume='ordinary', **k)}" for tf, s in kinds]  # noqa: E731
    good = dict(window="closed", candles="complete")
    groups = ("primary", "less than 12 months", "little volume", "volume unverified", "perpetual contract")
    powers = {}
    for period in ("development", "2026"):
        for g in ("primary", None):
            k = dict(period=period, **good) | ({"group": g} if g else {})
            powers[period, g] = [detect([[n(timeframe=tf, side=s, band=b, volume=v, **k) for v in ("high", "ordinary")] for b in ("near", "middle", "far")]) for tf, s in kinds]
    bands = lambda period, tf, s: ", ".join(f"{n(timeframe=tf, side=s, band=b, volume='high', period=period, group='primary', **good)}/{n(timeframe=tf, side=s, band=b, volume='ordinary', period=period, group='primary', **good)}" for b in ("near", "middle", "far"))  # noqa: E731
    shown = [x for d in done for x in d[3]]
    cell = lambda g, b, k: [x[4] for x in shown if x[:4] == (g, *k, b)]  # noqa: E731
    open_ = [r for r in rows if r["period"] == "2026" and r["window"] == "open"]
    (HERE / "V2_4_COUNTS.md").write_text(f"""# V2.4 — Cases and snapshot, before any outcome

Generated by `diagnostic_v2_4_cases.py`. **No outcome was calculated:** of the days after a case, only the presence of its candles was looked at.

## Snapshot

| | |
| --- | --- |
| Moment | {CUT:%Y-%m-%d %H:%M} UTC. A candle is in if it had closed by then: 4h candles that open up to {CUT - TF["4h"]:%Y-%m-%d %H:%M}, daily ones up to {(CUT - TF["1d"]).normalize():%Y-%m-%d} |
| Assets | {len(ASSETS)}: {sum(m == "spot" for _, m in ASSETS)} of Binance spot and XMRUSDT perpetual. Fixed list of the owner |
| Series | {len(ASSETS) * 2}, with one fingerprint for the part before 2026 and another for the whole: [V2_4_SNAPSHOT.csv](V2_4_SNAPSHOT.csv), SHA-256 `{snapshot}` |
| Fingerprint of a series | SHA-256 of the bytes of its file: the heading and the lines of its candles, unchanged |
| Reference | `diagnostic_d2_signal_rules.py`, SHA-256 `{reference}`, with `CORRECTED` |
| List of cases | `data/curated/v2_evaluation/v2_4_cases.csv`, outside Git, {len(rows):,} lines, SHA-256 `{digest}` |

## From all the cases to those of the verdicts

Each case is in one and only one line of each step.

| Step | Cases |
| --- | --- |
| All the cases of rule 1.0, section 2 | {len(rows):,} |
| Period: development / crosses into 2026 / 2026 / after | {" / ".join(f"{n(period=p):,}" for p in ("development", "crosses into 2026", "2026", "after 2026"))} |
| Development, with a missing candle in the window: left out | {n(period="development", candles="missing")} |
| **Development, complete** | **{n(period="development", **good):,}** |
| 2026, window still open at the moment of the snapshot | {len(open_)} |
| 2026, closed and with a missing candle | {n(period="2026", window="closed", candles="missing")} |
| **2026, closed and complete, so far** | **{n(period="2026", **good):,}** |

The first reason that applies puts a case in its group:

{table(["Group", "Development, complete", "2026, closed and complete", "2026, open"], [[g, f"{n(period='development', group=g, **good):,}", n(period="2026", group=g, **good), n(period="2026", group=g, window="open")] for g in groups])}

Cases that would enter or leave the verdicts with USDT at 0.95 or 1.05 dollars: {sum(v for (tf, p), v in moved.items() if p == "development")} in development and {sum(v for (tf, p), v in moved.items() if p == "2026")} in 2026.

## High / ordinary volume

{table(["Closed and complete", *head], [["**Development, primary**", *pair(period="development", group="primary", **good)], ["Development, all 29", *pair(period="development", **good)],
    *[[f"Development, {g}", *pair(period="development", group=g, **good)] for g in groups[1:]],
    ["**2026 so far, primary**", *pair(period="2026", group="primary", **good)], ["2026 so far, all 29", *pair(period="2026", **good)],
    ["2026, primary, window open", *pair(period="2026", group="primary", window="open")]])}

Primary cases by band, near, middle, far:

{table(["", *head], [[p, *(bands(p, tf, s) for tf, s in kinds)] for p in ("development", "2026")])}

## Signals issued on screen, for decision E-4

Development, window complete: {len(shown):,}. Not the cases above: here only high volume counts, with its own 120 hours. Each cell: signals, and in how many different months.

{table(["Group, band", *head], [[f"{g}, {b}", *(f"{len(cell(g, b, k))} in {len(set(cell(g, b, k)))}" for k in kinds)] for g in groups if g != "volume unverified" for b in ("near", "middle", "far")])}

## Minimum detectable difference

`MDD = 100 x (z1 + z2) x sqrt( sum over bands of w^2 x p(1 - p) x (1/high + 1/ordinary) )`, with `w` the share of the high-volume cases of the band, bands merged by the
rule, `p` = 0.5, `z1` = 2.4977 (quantile 0.99375, interval of 98.75%) and `z2` = 0.8416 (power of 80%).

{table(["Points; bands", *head], [[name, *(f"{m}; {b}" if m != "—" else str(b) for b, m in powers[key])] for name, key in (("**Development, primary**", ("development", "primary")), ("Development, all 29", ("development", None)), ("2026 so far, primary", ("2026", "primary")), ("2026 so far, all 29", ("2026", None)))])}

**It is an approximation and says nothing of how the signals did.** It supposes independent cases, equal variance of a share of one half, which is the
largest, and the condition of an interval above zero. The verdict "favorable" also asks for an estimate of 10 points. Cases of the same days
are not independent, so the real figure is larger.
""")
    print(len(rows), "cases,", digest[:16], snapshot[:16])
    print("primary dev", pair(period="development", group="primary", **good), "2026 closed", pair(period="2026", group="primary", **good), "open", pair(period="2026", group="primary", window="open"))


if __name__ == "__main__":
    main()
