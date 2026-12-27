"""V2.2 evidence: structure.py on the owner's real candles. Criteria 1, 2, 3, 4 and 7.

  python3 "V2/02 Data Platform/market/check_structure.py"      needs pandas; reads the CSV files only

Compares every candle with the frozen reference of rule 1.0, recomputes 20 fixed dates without the later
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
# First day of each quarter, fixed before the test: 20 dates
CUTS = [f"{y}-{m:02d}-01" for y in range(2022, 2027) for m in (1, 4, 7, 10)]
END = "2026-12-27 12:00"                                # so that the evidence can be repeated later
SPOT = dict(source.ASSETS)


def read(pair, tf):
    d = pd.read_csv(CSV / f"{pair}_{tf}.csv").rename(columns={"volume_base": "volume"})
    d = d[d.open_time_utc <= END].reset_index(drop=True)
    d["t"] = pd.to_datetime(d.open_time_utc, utc=True)
    return d


def differences(d, x):
    """Values that are not equal to the reference, by kind."""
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
        for side, name in (("support", "alcista"), ("resistance", "bajista")):
            z = R.zones(s, name, known[side][-S.MEMORY:], t, R.CORRECTED) if ready else []
            bad["zones"] += ([z[0]["lo"], z[0]["hi"], len(z[0]["group"]), len(z[0]["touches"])] if z else [None] * 4) != zones[side][t]
    reference = R.reactions(s, R.CORRECTED)
    expected = {(e["t"], e["side"]): (e["high"], e["distance"]) for e in reference}
    mine = {(t, name): (x[f"{side}_reaction"][t] == "high volume", x[f"{side}_distance"][t])
            for side, name in (("support", "alcista"), ("resistance", "bajista")) for t in range(len(d)) if x[f"{side}_reaction"][t]}
    bad["reactions"] += sum(expected.get(k) != mine.get(k) for k in expected.keys() | mine.keys())
    before = sorted(({"t": t, "time": d.t[t], "side": side, "high": high} for (t, side), (high, _) in mine.items() if d.t[t] < R.CUTOFF),
                    key=lambda e: (e["t"], e["side"]))
    return bad, Counter((e["side"], e["high"]) for e in R.research_cases(before))


def job(key):
    pair, tf = key
    d = read(pair, tf)
    x = S.calculate(d, tf)
    bad, cases = differences(d, x)
    cuts = [int((d.open_time_utc < c).sum()) for c in CUTS]
    cuts = [n for n in cuts if n]
    moved = sum(not S.calculate(d.iloc[:n], tf).equals(x.iloc[:n]) for n in cuts)
    usable = next((t for t in range(S.HISTORY, len(d)) if x.condition[t]), None)
    share = x.condition.value_counts(normalize=True)
    reactions = Counter(v for side in S.SIDES for v in x[f"{side}_reaction"].dropna())
    return dict(pair=pair, tf=tf, n=len(d), bad=bad, cases=cases, cuts=len(cuts), moved=moved, share=share, reactions=reactions,
                usable="none" if usable is None else d.open_time_utc[usable][:10], volume=d.volume_usdt.tail(7).mean() if tf == "1d" else None)


def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows))


def main():
    keys = [(p, tf) for p, _ in source.ASSETS for tf in ("4h", "1d")]
    with Pool() as pool:
        done = pool.map(job, keys, chunksize=1)
    bad = sum((r["bad"] for r in done), Counter())
    kinds, total = ("condition", "broken", "zones", "reactions"), sum(r["n"] for r in done)
    cases = lambda tf, only: " | ".join(
        f"{sum(r['cases'][side, True] for r in done if r['tf'] == tf and (not only or r['pair'] in only))} / "
        f"{sum(r['cases'][side, False] for r in done if r['tf'] == tf and (not only or r['pair'] in only))}" for side in ("alcista", "bajista"))
    volume = {r["pair"]: r["volume"] for r in done if r["tf"] == "1d"}
    digest = hashlib.sha256((HERE / "diagnostic_d2_signal_rules.py").read_bytes()).hexdigest()
    cuts, moved = sum(r["cuts"] for r in done), sum(r["moved"] for r in done)
    ok = not any(bad.values()) and not moved
    rows = [[r["pair"], r["tf"], r["usable"], *(f"{100 * r['share'].get(k, 0):.0f}%" for k in ("rising", "falling", "ranging", "indeterminate")),
             r["reactions"]["high volume"], r["reactions"]["ordinary volume"],
             ", ".join([*(["little volume"] if volume[r["pair"]] < 50e6 else []), *(["perpetual contract"] if SPOT[r["pair"]] == "perpetual" else [])]) or "—"]
            for r in done]
    (HERE / "V2_2_EVIDENCE.md").write_text(f"""# V2.2 evidence: structure, zones and volume

Generated by `V2/02 Data Platform/market/check_structure.py`. Candles that open up to {END} UTC. The list
of assets was chosen in 2026, so past data on it carries survivorship bias. No price after a reaction was
looked at.

## Criteria 1, 2 and 3: against the frozen reference

Reference: `diagnostic_d2_signal_rules.py`, SHA-256 `{digest}`.
{len(done)} series, {total:,} candles. Values that are not exactly equal:

{table(["Condition", "Broken level and its date", "Zones, both sides", "Reactions"], [[bad[k] for k in kinds]])}

Research cases before 2026, high / ordinary volume:

| | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| BTC and ETH, required | 71 / 192 | 82 / 188 | 11 / 57 | 10 / 32 |
| BTC and ETH, obtained | {cases("4h", ("BTCUSDT", "ETHUSDT"))} | {cases("1d", ("BTCUSDT", "ETHUSDT"))} |
| 29 assets | {cases("4h", ())} | {cases("1d", ())} |

## Criterion 4: no later candle

Everything was recomputed with only the candles that open before each date: the first day of every quarter
from {CUTS[0]} to {CUTS[-1]}, {len(CUTS)} dates, fixed before the test. {cuts} recomputations, because some assets
were listed later. **Different from the full calculation: {moved}.**

## Criterion 7: report per asset

First usable date: 150 earlier candles and a known condition. Shares are of all candles. Little volume: mean
of the last seven days below USD 50M; a label that excludes nobody.

{table(["Pair", "Timeframe", "First usable", "Rising", "Falling", "Ranging", "Indeterminate", "Reactions, high volume", "Reactions, ordinary", "Labels today"], rows)}
""")
    print(f"{total} candles, different: {dict(bad)}; {cuts} cut-offs, different: {moved}. RESULT: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
