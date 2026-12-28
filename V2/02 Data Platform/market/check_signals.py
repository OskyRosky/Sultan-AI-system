"""V2.3 evidence: signals.py on the owner's real candles, against the frozen reference. Criteria 1 to 4, 11, 13 and 14.

  python3 "V2/02 Data Platform/market/check_signals.py"      needs pandas; reads the CSV files only; about five minutes

It writes V2/99 History/V2_3_EVIDENCE.md. It looks at no price after a signal.
"""
import math
import pickle
import sys
import tempfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

import signals as G
import structure as S
from check_structure import CUTS, END, HERE, SPOT, WORDS, R, read, table
from condition_after import after_close
from load_market import CSV

SIDE = {"alcista": "bullish", "bajista": "bearish"}
LABEL = {"coinciden": "agree", "se contradicen": "disagree", "sin dirección diaria": "no daily direction"}
WINDOW, EVERY = "2026-01-01", 250
KEEP = Path(tempfile.gettempdir())
KINDS = [(tf, side) for tf in ("4h", "1d") for side in ("bullish", "bearish")]


def amounts(pair, last=None):
    d = pd.read_csv(CSV / f"{pair}_1d.csv")
    return {t.to_pydatetime(): float(a) for t, a in zip(pd.to_datetime(d.open_time_utc, utc=True), d.volume_usdt) if last is None or t <= last}


def rows(d, x):
    return [dict(open_time=t.to_pydatetime(), close=c, volume=v, **r) for t, c, v, r in zip(d.t, d.close, d.volume, x.to_dict("records"))
            if "high volume" in (r["support_reaction"], r["resistance_reaction"])]


def signals_of(pair, four, one, money):
    """(daily, 4h) signals with only these candles, by the code of the block."""
    xd, xf = S.calculate(one, "1d"), S.calculate(four, "4h")
    daily = G.calculate(SPOT[pair], "1d", rows(one, xd), money)
    issued = {}
    for (side, t), (state, _) in daily.items():
        if state == "issued":
            issued.setdefault(t, set()).add(side)
    days = {t.to_pydatetime(): (e, c, issued.get(t.to_pydatetime(), set())) for t, e, c in zip(one.t, xd.enough_history, xd.condition_after)}
    return daily, G.calculate(SPOT[pair], "4h", rows(four, xf), money, days, set(days))


def one_asset(pair):
    """Criteria 1 to 4, 11 and 14 for one asset."""
    four, one, money = read(pair, "4h"), read(pair, "1d"), amounts(pair)
    daily, fast = signals_of(pair, four, one, money)
    bad, n, special = Counter(), Counter(), Counter()
    mine = {"1d": daily, "4h": fast}
    for tf, d in (("4h", four), ("1d", one)):
        events = R.reactions(R.Series(d.assign(timestamp=d.t)), R.CORRECTED)
        high = {(SIDE[e["side"]], e["time"].to_pydatetime()): e for e in events if e["high"]}
        shown = {(SIDE[e["side"]], e["time"].to_pydatetime()) for e in R.screen_alerts(events)}
        bad["signals"] += len({k for k, (s, _) in mine[tf].items() if s == "issued"} ^ shown)
        bad["reactions neither issued nor silenced"] += len(set(mine[tf]) ^ set(high))
        candles = {t.to_pydatetime(): (i, r) for i, (t, r) in enumerate(zip(d.t, d[["close", "volume"]].itertuples(index=False)))}
        for (side, t), (state, v) in mine[tf].items():
            e, (i, c) = high[side, t], candles[t]
            zone, up = (e["lo"], e["hi"]), side == "bullish"
            bad["zone and distance"] += (v["zone_low"], v["zone_high"], v["distance"]) != (*zone, e["distance"])
            bad["volume ratio"] += v["volume_ratio"] != e["ratio"] or abs(v["volume_mean"] / d.volume[i - 20:i].mean() - 1) > 1e-9
            # levels again, from the candle and the zone, with another formula
            far = min(zone) if up else max(zone)
            bad["levels"] += v["invalidation"] != far or abs(v["target"] - (2 * c.close - far)) > 1e-9 * c.close or not (far < c.close < v["target"] if up else far > c.close > v["target"])
            by = v["silenced_by"]
            if state == "silenced":
                hours = (t - by).total_seconds() / 3600
                bad["silence"] += not (0 < hours < 120 and mine[tf][side, by][0] == "issued")
            n[tf, side, state, t.year] += 1
            n["note", v["volume_note"], tf, side, state] += 1
            n["cell", tf, side, t.year, v["volume_note"], state] += 1
            n["both", tf] += v["both_sides"] and up
            if state == "issued" and t < R.CUTOFF:
                n["before 2026", tf, side] += 1
    # daily context of every 4h reaction with high volume, against the frozen reference
    reference, seen = R.Series(one.assign(timestamp=one.t)), {}
    for (side, t), (_, v) in fast.items():
        if v["daily_context"] == "unavailable":
            special[v["daily_reason"]] += 1
        elif v["daily_reason"] == "signals on both sides":
            special[v["daily_reason"]] += 1
        else:
            if v["daily_open"] not in seen:
                seen[v["daily_open"]] = R.daily_context(reference, pd.Timestamp(t) + G.LENGTH["4h"])
            context = seen[v["daily_open"]]
            bad["daily context"] += LABEL[R.agreement({b: a for a, b in SIDE.items()}[side], context)] != v["daily_context"] or one.t[context["last"]] != v["daily_open"]
            n["labels"] += 1
            n["label", v["daily_context"]] += 1
    # nothing uses a later candle
    dates = 0
    for cut in CUTS:
        close = pd.Timestamp(cut, tz="UTC")
        f, o = four[four.t + G.LENGTH["4h"] <= close], one[one.t + G.LENGTH["1d"] <= close]
        if len(f) < 200 or len(o) < 60:
            continue
        dates += 1
        a = signals_of(pair, f, o, amounts(pair, o.t.iloc[-1]))
        for old, new, length in ((a[0], daily, G.LENGTH["1d"]), (a[1], fast, G.LENGTH["4h"])):
            bad["later candles"] += old != {k: v for k, v in new.items() if k[1] + length <= close}
    return pair, bad, n, special, dates


def one_condition(work):
    """Criterion 13: the condition after the close, against the reference that knows nothing later."""
    pair, tf, part, parts = work
    d = read(pair, tf)
    good, old = after_close(d, tf), after_close(d, tf, updated_atr=False)
    first = max(S.HISTORY, int((d.t < pd.Timestamp(WINDOW, tz="UTC")).sum()) - EVERY)
    moments = sorted(set(range(first, min(first + EVERY, len(d)))) | {t for t in range(S.HISTORY, len(d)) if good[t] != old[t]})[part::parts]
    timed = d.assign(timestamp=d.t)
    wrong = sum(WORDS[R.structure(R.Series(timed.iloc[:t + 1]), R.CORRECTED)[-1]["state"]] != good[t] for t in moments)
    return len(moments), sum(good[t] != old[t] for t in moments), wrong


FAULTS = ("none", "daily candle still open", "traded amount of a day not over", "silenced by a later signal")


def one_leak(fault, pair="BTCUSDT"):
    """At how many of 20 publications the test of later candles notices a deliberate fault. "none" must give 0."""
    four, one, money = read(pair, "4h"), read(pair, "1d"), amounts(pair)
    context, silence, note = G.daily_context, G.silence, G.volume_note

    def by_a_later_one(times):
        out, last = [], None
        for t in reversed(times):
            out.append(None if last is None or last - t >= G.SILENCE else len(times))
            last = t if out[-1] is None else last
        return [None if x is None else times.index(next(u for u in times if u > t)) for x, t in zip(reversed(out), times)]
    try:
        if fault == FAULTS[1]:
            G.daily_context = lambda side, published, *a: context(side, published + G.DAY, *a)
        elif fault == FAULTS[2]:
            G.volume_note = lambda mkt, t, a: str(math.fsum(a.get(t.replace(hour=0) + k * G.DAY, 0) for k in (0, 1)))
        elif fault == FAULTS[3]:
            G.silence = by_a_later_one
        whole = signals_of(pair, four, one, money)[1]
        times = sorted({k[1] + G.LENGTH["4h"] for k in whole if k[1] < R.CUTOFF and (k[1] + G.LENGTH["4h"]).hour})[-20:]
        n = 0
        for at in times:
            f, o = four[four.t + G.LENGTH["4h"] <= at], one[one.t + G.LENGTH["1d"] <= at]
            n += signals_of(pair, f, o, amounts(pair, o.t.iloc[-1]))[1] != {k: v for k, v in whole.items() if k[1] + G.LENGTH["4h"] <= at}
        return n
    finally:
        G.daily_context, G.silence, G.volume_note = context, silence, note


CLASSES = ("enough volume", "little volume", "unverified", "perpetual contract")
STATES = ("issued", "silenced", "withdrawn")


def breakdown(cells):
    """cells: {(asset, timeframe, side, year, volume, state): n}. Two tables in Markdown, and every cell as CSV lines."""
    def add(**fixed):
        names = ("asset", "tf", "side", "year", "volume", "state")
        return sum(v for k, v in cells.items() if all(k[names.index(a)] == b for a, b in fixed.items()))

    def three(**fixed):
        return " / ".join(str(add(state=s, **fixed)) for s in STATES)
    used = [c for c in CLASSES if any(k[4] == c for k in cells)]
    years = sorted({k[3] for k in cells})
    head = ["4h bullish", "4h bearish", "1D bullish", "1D bearish"]
    by_year = table(["Volume", "Year", *head], [[c, y, *(three(tf=tf, side=side, year=y, volume=c) for tf, side in KINDS)]
                                                for c in used for y in years if any(k[3] == y and k[4] == c for k in cells)])
    by_asset = table(["Asset", "Volume", *head], [[a, c, *(three(asset=a, tf=tf, side=side, volume=c) for tf, side in KINDS)]
                                                  for a in SPOT for c in used if any(k[0] == a and k[4] == c for k in cells)])
    keys = sorted({k[:5] for k in cells})
    lines = ["asset,timeframe,side,year,volume,issued,silenced,withdrawn"] + [",".join(map(str, (*k, *(cells.get((*k, s), 0) for s in STATES)))) for k in keys]
    return by_year, by_asset, "\n".join(lines) + "\n"


STEPS = ("signals", "leaks", "condition 4h", "condition 1d")


def step(name):
    """Each step keeps its result, so that they can be run one by one."""
    with Pool() as pool:
        if name == "signals":
            out = pool.map(one_asset, SPOT, chunksize=1)
        elif name == "leaks":
            out = dict(zip(FAULTS, pool.map(one_leak, FAULTS, chunksize=1)))
        else:
            out = [sum(x) for x in zip(*pool.map(one_condition, [(p, name[-2:], k, 3) for p in SPOT for k in range(3)], chunksize=1))]
    (KEEP / f"sultan_v2_3_{name}.pickle").write_bytes(pickle.dumps(out))


def write():
    done, leak, four, one = (pickle.loads((KEEP / f"sultan_v2_3_{name}.pickle").read_bytes()) for name in STEPS)
    bad, n, special = (sum((x[i] for x in done), Counter()) for i in (1, 2, 3))
    by_asset = {x[0]: x[2] for x in done}
    core = by_asset["BTCUSDT"] + by_asset["ETHUSDT"]
    names = ("signals", "reactions neither issued nor silenced", "zone and distance", "volume ratio", "levels", "silence", "daily context", "later candles")
    required = [111, 115, 15, 11]
    got = [core["before 2026", *k] for k in KINDS]

    def total(c, k, state):
        return sum(v for q, v in c.items() if len(q) == 4 and q[:3] == (*k, state))

    def note(k, words, state="issued"):
        return sum(n["note", w, *k, state] for w in words)
    years = sorted({q[3] for q in n if len(q) == 4 and q[2] in ("issued", "silenced")})
    issued, silenced = (sum(total(n, k, state) for k in KINDS) for state in ("issued", "silenced"))
    ok = not bad and got == required and leak["none"] == 0 and all(v for f, v in leak.items() if f != "none") and four[2] == one[2] == 0 and four[1] and one[1]
    cells = {(pair, *q[1:]): v for pair, c in by_asset.items() for q, v in c.items() if q[0] == "cell"}
    year_table, asset_table, lines = breakdown(cells)
    (HERE / "V2_3_EVIDENCE_COUNTS.csv").write_text(lines)
    ok = ok and sum(cells.values()) == issued + silenced and all((k[4] == "perpetual contract") == (k[0] == "XMRUSDT") for k in cells)
    split = [["All 29", ["enough volume", "little volume", "unverified", "perpetual contract"]], ["Spot, USD 50M a day or more", ["enough volume"]], ["Spot, little volume", ["little volume"]],
             ["Spot, volume unverified", ["unverified"]], ["Monero, perpetual contract", ["perpetual contract"]]]
    head = ["4h bullish", "4h bearish", "1D bullish", "1D bearish"]
    (HERE / "V2_3_EVIDENCE.md").write_text(f"""# V2.3 evidence: signals

Generated by `V2/02 Data Platform/market/check_signals.py`. Candles that open up to {END} UTC. The 29 assets were chosen in 2026, so
past data on them carries survivorship bias: no result here supports a claim about the whole universe of D1 or the mandate. **No price
after a signal was looked at.** What needs the database is in `V2_3_OPERATION.md`.

## Criteria 1, 2, 3 and 14: against the frozen reference

{issued + silenced:,} reactions with high volume in 58 series: {issued:,} signals issued and {silenced} silenced. Values that differ from
`diagnostic_d2_signal_rules.py`, or from a second calculation:

{table(["What is compared", "Different"], [
    ["Signals issued: asset, timeframe, side and candle", bad[names[0]]], ["Reactions with high volume neither issued nor silenced", bad[names[1]]],
    ["Zone and distance", bad[names[2]]], ["Volume ratio, and mean of the 20 candles before", bad[names[3]]],
    ["Invalidation and target, with another formula, and on the right side of the close", bad[names[4]]],
    ["Silenced ones: by an issued signal of the same side, less than 120 hours before", bad[names[5]]],
    [f"Daily context, {n['labels']:,} reactions of 4h", bad[names[6]]]])}

Signals of BTC and ETH before 2026, as approved with rule 1.0:

{table(["", *head], [["Required", *required], ["Obtained", *got]])}

The daily context is not compared where the approved scope is different on purpose from the code of the reference:
{special["fewer than 150 earlier daily candles"]} reactions with fewer than 150 daily candles before, and {special["signals on both sides"]} whose daily candle gave both signals.
No daily candle was missing. Labels given: {", ".join(f"{k} {n['label', k]:,}" for k in ("agree", "disagree", "no daily direction"))}.

## Criterion 4: later candles

The signals were calculated again without the later candles at up to 20 dates per asset, the first day of each quarter since 2022:
{sum(x[4] for x in done)} recomputations of both timeframes, daily context and volume warning included. Different: {bad[names[7]]}.

The test notices deliberate faults. On BTC, at 20 publications, it fails this many times:

{table(["Fault put on purpose", "Fails"], [[f, f"{leak[f]} of 20"] for f in FAULTS])}

## Criterion 13: condition after the close

Each candle was compared with the reference given only the candles up to it: 250 in a row of every series, before 2026 or its
first ones, and every candle where the ATR without the closed candle gives another result.

{table(["Timeframe", "Candles compared", "Of those, decided by the ATR", "Different"], [["4h", *four], ["1D", *one]])}

## Criterion 11: how many

Issued, by volume. The warning is of the moment of each signal:

{table(["", *head], [[name, *(note(k, w) for k in KINDS)] for name, w in split])}

Silenced: {", ".join(f"{h} {total(n, k, 'silenced')}" for h, k in zip(head, KINDS))}. Withdrawn: none in this calculation; a withdrawal only exists in the record.
Candles with both signals: {n["both", "4h"]} on 4h and {n["both", "1d"]} on 1D.

By year of the candle, issued / silenced:

{table(["Year", *head], [[y, *(f"{n[(*k, 'issued', y)]} / {n[(*k, 'silenced', y)]}" for k in KINDS)] for y in years])}

By asset, issued / silenced. Assets that move together add less evidence than their number suggests:

{table(["Asset", *head], [[p, *(f"{total(c, k, 'issued')} / {total(c, k, 'silenced')}" for k in KINDS)] for p, c in by_asset.items()])}

### By volume, year and asset

Issued / silenced / withdrawn. The volume is that of the moment of each signal, so an asset can be in two classes. Monero is apart. The
withdrawn of the record are in `V2_3_OPERATION.md`: a calculation from the files has none. One line for every combination of asset,
timeframe, side, year and volume, {len(lines.splitlines()) - 1:,} in all, is in [V2_3_EVIDENCE_COUNTS.csv](V2_3_EVIDENCE_COUNTS.csv).

{year_table}

{asset_table}

2026 is counted here, and nothing was measured in it. Whether signals are any good is a question of V2.4.
""")
    print(f"{issued} issued, {silenced} silenced. Different: {dict(bad) or 'none'}. BTC and ETH {got}. Faults noticed {leak}. Condition 4h {four}, 1d {one}")
    print("RESULT:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    for name in ([" ".join(sys.argv[1:])] if len(sys.argv) > 1 else STEPS):
        if name != "write":
            step(name)
    sys.exit(write() if len(sys.argv) == 1 or sys.argv[1] == "write" else 0)
