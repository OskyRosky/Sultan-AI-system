"""V2.2 evidence: structure.py on the owner's real candles. Criteria 1, 2, 3, 4 and 7.

  python3 "V2/02 Data Platform/market/check_structure.py"      needs pandas; reads the CSV files only

Compares every candle with the frozen reference of rule 1.0, recomputes past dates without the later
candles, and writes V2/99 History/V2_2_EVIDENCE.md. It looks at no price after a reaction.
"""
import hashlib
import sys
from collections import Counter
from multiprocessing import Pool

import pandas as pd

import structure as S
from load_market import CSV, REPO, source

HERE = REPO / "V2" / "99 History"
sys.path.insert(0, str(HERE))
import diagnostic_d2_signal_rules as R  # noqa: E402

WORDS = {"alza": "rising", "baja": "falling", "lateral": "ranging", "indeterminada": "indeterminate", None: None}
CONDITIONS = ("rising", "falling", "ranging", "indeterminate")
# First day of each quarter, fixed before the test: 20 dates, always with the full history before them
CUTS = [f"{y}-{m:02d}-01" for y in range(2022, 2027) for m in (1, 4, 7, 10)]
# And every single candle of the last 250 before 2026, each series started 150 candles earlier. A use of
# the next candle cannot hide between two dates, because every candle is once the last one known.
WINDOW, EVERY = "2026-01-01", 250
END, LAST_DAY = "2026-12-27 12:00", "2026-12-26"        # so that the evidence can be repeated later
FLOOR = 50e6
SPOT = dict(source.ASSETS)
SIDES = (("support", "alcista"), ("resistance", "bajista"))


def read(pair, tf):
    d = pd.read_csv(CSV / f"{pair}_{tf}.csv").rename(columns={"volume_base": "volume"})
    d = d[d.open_time_utc <= (END if tf == "4h" else LAST_DAY + " 00:00")].reset_index(drop=True)      # the last closed at END
    d["t"] = pd.to_datetime(d.open_time_utc, utc=True)
    return d


def differences(d, x):
    """Values that are not equal to the reference, by kind. x comes with the early states."""
    s, bad = R.Series(d.assign(timestamp=d.t)), Counter(condition=0, broken=0, zones=0, reactions=0)
    states = R.structure(s, R.CORRECTED)[:-1]
    for t, r in enumerate(states):
        p = r["pending"]
        bad["condition"] += WORDS[r["state"]] != x.condition[t]
        bad["broken"] += ((p["level"], d.t[p["at"]]) if p else (None, None)) != (x.broken_level[t], x.broken_since[t])
    known = {"support": [], "resistance": []}
    waiting = {"support": list(s.lows), "resistance": list(s.highs)}
    zones = {side: x[[f"{side}_{k}" for k in ("low", "high", "pivots", "touches")]].values.tolist() for side in S.SIDES}
    for t in range(len(d)):
        for side in S.SIDES:
            while waiting[side] and waiting[side][0] + R.CONFIRM < t:
                known[side].append(waiting[side].pop(0))
        ready = t >= S.HISTORY and min(map(len, known.values())) >= 2 and s.atr[t - 1] > 0
        for side, name in SIDES:
            z = R.zones(s, name, known[side][-S.MEMORY:], t, R.CORRECTED) if ready else []
            bad["zones"] += ([z[0]["lo"], z[0]["hi"], len(z[0]["group"]), len(z[0]["touches"])] if z else [None] * 4) != zones[side][t]
    expected = {(e["t"], e["side"]): (e["high"], e["distance"], float(e["ratio"])) for e in R.reactions(s, R.CORRECTED)}
    mine = {(t, name): (x[f"{side}_reaction"][t] == "high volume", x[f"{side}_distance"][t], x.volume_ratio[t])
            for side, name in SIDES for t in range(len(d)) if x[f"{side}_reaction"][t]}
    bad["reactions"] += sum(expected.get(k) != mine.get(k) for k in expected.keys() | mine.keys())
    before = sorted(({"t": t, "time": d.t[t], "side": side, "high": high} for (t, side), (high, *_) in mine.items() if d.t[t] < R.CUTOFF),
                    key=lambda e: (e["t"], e["side"]))
    return bad, Counter((e["side"], e["high"]) for e in R.research_cases(before))


def moved(calculate, d, first):
    """Candles whose row changes when they are the last one known. From candle `first` to the end."""
    whole = calculate(d)
    return sum(not calculate(d.iloc[:n]).iloc[-1:].equals(whole.iloc[n - 1:n]) for n in range(first + 1, len(d) + 1))


def moments(d, first):
    """What the candle-by-candle test went through: pivots known, breaks and recoveries."""
    x, i = S.calculate(d, "4h"), S.indicators.calculate(d, "4h")
    since = x.broken_since.iloc[first:]
    new = since[since.notna() & (since != x.broken_since.shift(1).iloc[first:])]
    closed = (x.broken_since.shift(1).iloc[first:].notna() & since.isna()).sum()
    return Counter(pivots=int((i.pivot_high_known.iloc[first:].notna().sum() + i.pivot_low_known.iloc[first:].notna().sum())), breaks=len(new),
                   recoveries=int(closed), reactions=int(sum(x[f"{s}_reaction"].iloc[first:].notna().sum() for s in S.SIDES)))


def week(d):
    """Mean traded USDT of the seven complete days in a row up to LAST_DAY, or None if one is missing."""
    days = [str(x.date()) for x in pd.date_range(end=LAST_DAY, periods=7)]
    v = d.assign(day=d.open_time_utc.str[:10]).set_index("day").volume_usdt
    return float(v[days].mean()) if set(days) <= set(v.index) else None


def job(key):
    pair, tf = key
    d = read(pair, tf)
    early, x = S.calculate(d, tf, warm_up=True), S.calculate(d, tf)
    bad, cases = differences(d, early)
    # What is given: nothing before 150 candles, and the same as the compared table afterwards
    n = min(S.HISTORY, len(d))
    given = [k for k in S.NAMES if k != "enough_history"]
    bad["given too early"] = int(x[given].iloc[:n].notna().any(axis=1).sum() + (x.enough_history != (x.index >= S.HISTORY)).sum())
    bad["given later"] = int(not x.iloc[n:].equals(early.iloc[n:]))
    cuts = [int((d.open_time_utc < c).sum()) for c in CUTS]
    cuts = [n for n in cuts if n]
    dates = sum(not S.calculate(d.iloc[:n], tf).equals(x.iloc[:n]) for n in cuts)
    end = int((d.open_time_utc < WINDOW).sum())
    part = d.iloc[end - EVERY - S.HISTORY:end].reset_index(drop=True)
    assert len(part) == EVERY + S.HISTORY
    each = moved(lambda q: S.calculate(q, tf), part, S.HISTORY)
    usable = next((t for t in range(S.HISTORY, len(d)) if x.condition[t]), None)
    return dict(pair=pair, tf=tf, n=len(d), bad=bad, cases=cases, cuts=len(cuts), dates=dates, each=each, moments=moments(part, S.HISTORY),
                count=Counter(x.condition.dropna()), early=int((x.enough_history == False).sum()),  # noqa: E712
                unknown=int((x.condition.isna() & (x.index >= S.HISTORY)).sum()),
                reactions=Counter(v for side in S.SIDES for v in x[f"{side}_reaction"].dropna()),
                usable="none" if usable is None else d.open_time_utc[usable][:10], volume=week(d) if tf == "1d" else None)


def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows))


def main():
    keys = [(p, tf) for p, _ in source.ASSETS for tf in ("4h", "1d")]
    with Pool() as pool:
        done = pool.map(job, keys, chunksize=1)
    bad = {k: sum(r["bad"][k] for r in done) for k in done[0]["bad"]}
    total = sum(r["n"] for r in done)
    volume = {r["pair"]: r["volume"] for r in done if r["tf"] == "1d"}
    group = {p: "perpetual" if SPOT[p] == "perpetual" else "unverified" if v is None else "little" if v < FLOOR else "enough" for p, v in volume.items()}
    groups = (("All 29 assets", ("enough", "little", "perpetual", "unverified")), ("Spot, USD 50M or more", ("enough",)),
              ("Spot, little volume", ("little",)), ("Monero, perpetual contract", ("perpetual",)))

    def pairs(names):
        return [p for p, g in group.items() if g in names]

    def cases(tf, only):
        return [f"{sum(r['cases'][side, True] for r in done if r['tf'] == tf and r['pair'] in only)} / "
                f"{sum(r['cases'][side, False] for r in done if r['tf'] == tf and r['pair'] in only)}" for side in ("alcista", "bajista")]

    def reactions(tf, only):
        c = sum((r["reactions"] for r in done if r["tf"] == tf and r["pair"] in only), Counter())
        return f"{c['high volume']} / {c['ordinary volume']}"

    digest = hashlib.sha256((HERE / "diagnostic_d2_signal_rules.py").read_bytes()).hexdigest()
    cuts, dates, each = (sum(r[k] for r in done) for k in ("cuts", "dates", "each"))
    went = sum((r["moments"] for r in done), Counter())
    required = [["71 / 192", "82 / 188"], ["11 / 57", "10 / 32"]]
    both = [cases("4h", ("BTCUSDT", "ETHUSDT")), cases("1d", ("BTCUSDT", "ETHUSDT"))]
    ok = not any(bad.values()) and not dates and not each and both == required
    note = {"enough": "—", "little": "little volume", "perpetual": "perpetual contract, volume not comparable with spot", "unverified": "volume unverified"}
    rows = [[r["pair"], r["tf"], r["n"], r["early"], r["unknown"], *(f"{100 * r['count'][k] / r['n']:.1f}%" for k in CONDITIONS),
             f"{100 * (r['early'] + r['unknown']) / r['n']:.1f}%", r["usable"], r["reactions"]["high volume"], r["reactions"]["ordinary volume"],
             "—" if volume[r["pair"]] is None else f"{volume[r['pair']] / 1e6:.1f}", note[group[r["pair"]]]] for r in done]
    assert all(sum(r["count"].values()) + r["early"] + r["unknown"] == r["n"] for r in done)
    (HERE / "V2_2_EVIDENCE.md").write_text(f"""# V2.2 evidence: structure, zones and volume

Generated by `V2/02 Data Platform/market/check_structure.py`. Candles that open up to {END} UTC. The list
of assets was chosen in 2026, so past data on it carries survivorship bias: no result here supports a claim
about the whole universe of D1 or the mandate. No price after a reaction was looked at. Revised on 2026-12-27 after ChatGPT's first audit.

## Criteria 1, 2 and 3: against the frozen reference

Reference: `diagnostic_d2_signal_rules.py`, SHA-256 `{digest}`.
{len(done)} series, {total:,} candles. Values that are not exactly equal:

{table(["Condition", "Broken level and its date", "Zones, both sides", "Reactions, with side, volume, distance and volume ratio"], [[bad[k] for k in ("condition", "broken", "zones", "reactions")]])}

The comparison covers every candle, those before 150 included. What is stored and shown is less: with fewer
than 150 earlier candles the row says `enough_history = false` and gives nothing else.
{sum(r["early"] for r in done):,} candles are in that case. Rows that break this rule: {bad["given too early"]}. Later rows that differ
from the compared ones: {bad["given later"]}.

Research cases before 2026, high / ordinary volume:

{table(["", "4h bullish", "4h bearish", "1D bullish", "1D bearish"], [["BTC and ETH, required", *required[0], *required[1]], ["BTC and ETH, obtained", *both[0], *both[1]], *[[name, *cases("4h", pairs(g)), *cases("1d", pairs(g))] for name, g in groups]])}

That the values reach PostgreSQL is checked by `verify_structure.py`; its result is in the execution log of
the [record](V2_2_STRUCTURE_ZONES_VOLUME.md).

## Criterion 4: no later candle

| Test | Recomputations | Different |
| --- | --- | --- |
| With all the candles before the first day of each quarter, {CUTS[0]} to {CUTS[-1]}, {len(CUTS)} dates | {cuts:,} | {dates} |
| Candle by candle: each of the last {EVERY} candles before {WINDOW} of every series is once the last one known | {EVERY * len(done):,} | {each} |

The second one goes through {went["pivots"]:,} pivots becoming known, {went["breaks"]:,} breaks, {went["recoveries"]:,} recoveries and {went["reactions"]:,}
reactions. `test_structure.py` shows that it catches three deliberate leaks, one of them hidden from the
quarterly dates. Dates and window were fixed before the test.

## Criterion 7: report per asset

Shares are of **all** the candles of the series. "No reading" adds the candles without enough history and
those with 150 earlier candles but no condition yet. First usable: 150 earlier candles and a condition.
Volume: mean traded amount of the seven complete days in a row up to {LAST_DAY}, in millions of USDT; a
missing day would leave it unverified. The USD 50M floor is a label and excludes nobody. It is a floor for
spot: Monero's volume is of its perpetual contract, so it gets no label of little or enough.

Reactions, high / ordinary volume, whole period, with and without the assets of little volume:

{table(["Assets", "Number", "4h", "1D"], [[name, len(pairs(g)), reactions("4h", pairs(g)), reactions("1d", pairs(g))] for name, g in groups])}

{table(["Pair", "Timeframe", "Candles", "Without enough history", "Without condition later", "Rising", "Falling", "Ranging", "Indeterminate", "No reading", "First usable", "Reactions, high volume", "Reactions, ordinary", "Volume", "Label"], rows)}
""")
    print(f"{total} candles, different: {bad}; {cuts} dates, different: {dates}; {EVERY * len(done)} candle by candle, different: {each}. "
          f"RESULT: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
