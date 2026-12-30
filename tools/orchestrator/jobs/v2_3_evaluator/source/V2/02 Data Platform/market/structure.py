"""Shared market data: signal rule 1.0 applied to every stored candle, table market.structure.

  poetry run python "V2/02 Data Platform/market/structure.py"

Written from the text of V2_D2_RULE_1_0.md, section 1. The frozen diagnostic is only the reference
that the tests compare with. It reads the chart: it publishes no alert, applies no spacing and never
looks at what happened after a reaction.
"""
import sys
from bisect import bisect_left

import numpy as np
import pandas as pd

import derived
import indicators
import load_market as market

RULE = 3                                                # version of this file; rule 1.0 itself is frozen
HISTORY, MEMORY, HIGH_VOLUME = 150, 120, 1.5            # candles, candles, times the mean of 20
CONFIRM = indicators.CONFIRM
SIDES = ("support", "resistance")
NAMES = ("enough_history", "condition", "broken_level", "broken_since", "volume_ratio",
         *(f"{side}_{x}" for side in SIDES for x in ("low", "high", "pivots", "touches", "reaction", "distance")), "condition_after")


def compare(high, low, atr):
    """Condition from the last two pivot highs and the last two pivot lows."""
    up, down = high[-1] - high[-2], low[-1] - low[-2]
    if up > 0 and down > 0:
        return "rising"
    if up < 0 and down < 0:
        return "falling"
    return "ranging" if abs(up) <= atr and abs(down) <= atr else "indeterminate"


def nearest_zone(sign, at, price, close, before, atr):
    """The qualifying zone nearest the previous close: (low, high, pivots, touches) or None.

    at, price: known pivots of one side in the last 120 candles, oldest first. sign: 1 support, -1 resistance."""
    best, least = None, None
    for reference in reversed(price):                   # most recent first, so a tie keeps it
        group = [i for i, p in enumerate(price) if abs(p - reference) <= atr / 4]
        if len(group) < 2:
            continue
        low, high = min(price[i] for i in group), max(price[i] for i in group)
        if high - low < atr / 2:
            middle = (high + low) / 2
            low, high = middle - atr / 4, middle + atr / 4
        far = high + atr if sign > 0 else low - atr     # a close out here separates two touches
        touches = 1 + sum(any(x >= far if sign > 0 else x <= far for x in close[at[a] + 1:at[b]]) for a, b in zip(group, group[1:]))
        if touches < 2:
            continue
        gap = max(low - before, before - high, 0)
        if least is None or gap < least:
            best, least = (low, high, len(group), touches), gap
    return best


def calculate(d, timeframe, warm_up=False):
    """One row per candle. Rule 1.0 needs 150 earlier candles: before that, `enough_history` is false and
    nothing else is given, although the trend is followed from the first candle because a break is
    remembered. warm_up=True also returns those early states, only to compare with the reference."""
    x = indicators.calculate(d, timeframe)
    high, low, close = d.high.tolist(), d.low.tolist(), d.close.tolist()
    atr, volume = x.atr_14.tolist(), x.volume_prev_ratio_20.tolist()
    # A pivot known at the close of candle i can be used from i + 1.
    peak, trough = x.pivot_high_known.tolist(), x.pivot_low_known.tolist()
    pivots = {1: ([], []), -1: ([], [])}                # side: positions, prices
    out, broken = [], None                              # broken: (candle of the break, level)
    for t in range(len(d)):
        row = dict.fromkeys(NAMES)
        row["enough_history"] = t >= HISTORY
        out.append(row)
        if t:
            for sign, known in ((1, trough[t - 1]), (-1, peak[t - 1])):
                if known == known:
                    pivots[sign][0].append(t - 1 - CONFIRM)
                    pivots[sign][1].append(known)
        (lows_at, lows), (highs_at, highs) = pivots[1], pivots[-1]
        if t < 1 or len(lows) < 2 or len(highs) < 2 or not atr[t - 1] > 0:
            continue
        before = atr[t - 1]

        if broken and min(lows_at[-1], highs_at[-1]) + CONFIRM > broken[0]:
            broken = None                               # a new low and a new high were confirmed after the break
        condition = compare(highs, lows, before)
        if not broken and condition in ("rising", "falling"):
            up = condition == "rising"
            start, level = (lows_at[-1], lows[-1]) if up else (highs_at[-1], highs[-1])
            crossed = next((i for i in range(start + 1, t + 1) if (close[i] < level if up else close[i] > level)), None)
            broken = None if crossed is None else (crossed, level)
        if broken:
            condition = "indeterminate"
        if t >= HISTORY or warm_up:
            row["condition"] = condition
            if broken:
                row["broken_since"], row["broken_level"] = d.t[broken[0]], broken[1]

        if t < HISTORY:
            continue
        for sign, side in zip((1, -1), SIDES):
            at, price = pivots[sign]
            first = bisect_left(at, t - MEMORY)
            zone = nearest_zone(sign, at[first:], price[first:], close, close[t - 1], before)
            if zone is None:
                continue
            bottom, top = zone[:2]
            row.update({f"{side}_low": bottom, f"{side}_high": top, f"{side}_pivots": zone[2], f"{side}_touches": zone[3]})
            if sign > 0:
                reaction = condition in ("rising", "ranging") and close[t - 1] >= bottom and low[t] <= top < close[t]
            else:
                reaction = condition in ("falling", "ranging") and close[t - 1] <= top and high[t] >= bottom > close[t]
            if reaction:
                row[f"{side}_reaction"] = "high volume" if volume[t] >= HIGH_VOLUME else "ordinary volume"
                row["volume_ratio"] = volume[t]
                row[f"{side}_distance"] = abs(close[t] - (bottom if sign > 0 else top)) / before
    from condition_after import after_close            # it needs this file
    for row, after in zip(out, after_close(d, timeframe, x=x)):
        row["condition_after"] = after
    return pd.DataFrame(out, columns=NAMES, index=d.index, dtype=object).replace({np.nan: None})


def update(db):
    return derived.update(db, "structure", NAMES, RULE, calculate)


def missing(db):
    return derived.missing(db, "structure", RULE)


def main():
    db = market.connect()
    market.create(db)
    with db, db.cursor() as q:
        q.execute("SELECT pg_try_advisory_lock(%s)", (market.LOCK,))
        if not q.fetchone()[0]:
            sys.exit("STOP: another load is running. Nothing was changed.")
    print("Reading every chart from its first candle, please wait...", flush=True)
    indicators.update(db)
    print(f"{update(db)} rows of structure written.")
    left = missing(db)
    with db, db.cursor() as q:
        q.execute("SELECT count(*), count(DISTINCT pair), count(condition), count(*) FILTER (WHERE NOT enough_history), count(support_reaction) + count(resistance_reaction), "
                  "(SELECT count(*) FROM market.structure_final) FROM market.structure")
        rows, assets, known, early, reactions, shown = q.fetchone()
    final, candles = derived.definitive(db)
    print(f"{assets} assets, {rows} of {final} definitive candles read, {candles - final} wait, {known} with a condition, {early} without enough history, {reactions} reactions at a zone.")
    ok = not left and rows == final == shown
    print("RESULT: OK" if ok else "RESULT: FAILED\n" + "\n".join(left))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
