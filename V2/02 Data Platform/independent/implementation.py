"""Signal rule 1.0, written from RULE.md and BRIEF.md only.

The letters R1..R14 refer to the readings listed in READINGS.md.
Usage: python3 implementation.py [input_dir] [output_dir]
"""
import csv
import math
import os
import sys

PAIRS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "LINKUSDT", "PEPEUSDT"]
FILES = [f"{p}_{tf}.csv" for p in PAIRS for tf in ("4h", "1d")]

HEADER = ["open_time_utc", "condition", "support_low", "support_high",
          "resistance_low", "resistance_high", "support_reaction",
          "resistance_reaction", "volume_ratio", "support_distance",
          "resistance_distance"]

PIVOT_SIDE = 3
ATR_N = 14
VOL_N = 20
ZONE_N = 120
HISTORY = 150


def true_ranges(high, low, close):
    out = []
    for i in range(len(close)):
        if i == 0:
            out.append(high[0] - low[0])  # R9
        else:
            pc = close[i - 1]
            out.append(max(high[i] - low[i], abs(high[i] - pc), abs(low[i] - pc)))
    return out


def is_pivot(values, i, sign):
    """sign=+1: pivot low (not above the neighbours); sign=-1: pivot high."""
    if i < PIVOT_SIDE or i + PIVOT_SIDE >= len(values):  # needs 3 on each side
        return False
    v = sign * values[i]
    return all(v <= sign * values[j]
               for j in range(i - PIVOT_SIDE, i + PIVOT_SIDE + 1) if j != i)


def compare(highs, lows, high, low, atr):
    """Ordinary comparison of the last two pivot highs and lows (indices)."""
    if len(highs) < 2 or len(lows) < 2:
        return "indeterminate"
    h0, h1 = high[highs[-2]], high[highs[-1]]
    l0, l1 = low[lows[-2]], low[lows[-1]]
    if h1 > h0 and l1 > l0:
        return "rising"
    if h1 < h0 and l1 < l0:
        return "falling"
    if atr is not None and abs(h1 - h0) <= atr and abs(l1 - l0) <= atr:
        return "ranging"
    return "indeterminate"


def breaking_candle(structure, highs, lows, high, low, close, t):
    """First candle after the level's pivot, up to t, that closes beyond it."""
    if structure == "rising":
        p = lows[-1]
        for j in range(p + 1, t + 1):
            if close[j] < low[p]:
                return j
    elif structure == "falling":
        p = highs[-1]
        for j in range(p + 1, t + 1):
            if close[j] > high[p]:
                return j
    return None


def zone_used(pivots, values, close, t, atr, sign):
    """sign=+1: support from pivot lows; sign=-1: resistance from pivot highs.

    pivots: indices of pivots usable at t (confirmed before t opens).
    Returns (low_edge, high_edge) or None.
    """
    recent = [i for i in pivots if i >= t - ZONE_N]  # R6
    prev = close[t - 1]
    best = None
    for anchor in recent:
        group = [i for i in recent if abs(values[i] - values[anchor]) <= 0.25 * atr]
        if len(group) < 2:
            continue
        lo = min(values[i] for i in group)
        hi = max(values[i] for i in group)
        if hi - lo < 0.5 * atr:
            mid = (lo + hi) / 2
            lo, hi = mid - 0.25 * atr, mid + 0.25 * atr
        # Two touches (R7): one consecutive pair with a departing close between.
        if sign > 0:
            need = hi + atr
            ok = any(close[j] >= need
                     for a, b in zip(group, group[1:]) for j in range(a + 1, b))
        else:
            need = lo - atr
            ok = any(close[j] <= need
                     for a, b in zip(group, group[1:]) for j in range(a + 1, b))
        if not ok:
            continue
        dist = max(lo - prev, prev - hi, 0.0)
        key = (dist, -anchor)  # R8
        if best is None or key < best[0]:
            best = (key, lo, hi)
    return None if best is None else (best[1], best[2])


def run(rows, trace=None):
    """rows: list of (time, open, high, low, close, volume). Returns output rows.

    If trace is a list, it receives (condition used to judge t, condition at
    the close of t) for every candle.
    """
    n = len(rows)
    time = [r[0] for r in rows]
    high = [r[2] for r in rows]
    low = [r[3] for r in rows]
    close = [r[4] for r in rows]
    vol = [r[5] for r in rows]
    tr = true_ranges(high, low, close)

    lows, highs = [], []      # pivot indices confirmed so far
    broken_at = None          # index of the breaking candle
    new_high = new_low = False
    out = []

    for t in range(n):
        atr = math.fsum(tr[t - ATR_N:t]) / ATR_N if t >= ATR_N else None

        # ---- what is known before t opens, plus the close of t for a break
        if broken_at is None:
            structure = compare(highs, lows, high, low, atr)
            broken_at = breaking_candle(structure, highs, lows, high, low, close, t)
            if broken_at is not None:
                new_high = new_low = False
            judged = "indeterminate" if broken_at is not None else structure
        else:
            judged = "indeterminate"

        row = [time[t]] + [""] * (len(HEADER) - 1)

        if t >= HISTORY:
            sup = zone_used(lows, low, close, t, atr, +1)
            res = zone_used(highs, high, close, t, atr, -1)
            if sup:
                row[2], row[3] = sup
            if res:
                row[4], row[5] = res
            mean_vol = math.fsum(vol[t - VOL_N:t]) / VOL_N
            word = "high volume" if vol[t] >= 1.5 * mean_vol else "ordinary volume"
            reacted = False
            if sup and judged in ("rising", "ranging"):  # R3
                lo, hi = sup
                if close[t - 1] >= lo and low[t] <= hi and close[t] > hi:
                    row[6] = word
                    row[9] = (close[t] - lo) / atr
                    reacted = True
            if res and judged in ("falling", "ranging"):
                lo, hi = res
                if close[t - 1] <= hi and high[t] >= lo and close[t] < lo:
                    row[7] = word
                    row[10] = (hi - close[t]) / atr
                    reacted = True
            if reacted:
                row[8] = vol[t] / mean_vol if mean_vol else ""

        # ---- the close of t: the pivot at t-3 becomes known
        p = t - PIVOT_SIDE
        got_low = p >= PIVOT_SIDE and is_pivot(low, p, +1)
        got_high = p >= PIVOT_SIDE and is_pivot(high, p, -1)
        if got_low:
            lows.append(p)
        if got_high:
            highs.append(p)

        # Recovery: new pivots confirmed by candles closing after the break.
        if broken_at is not None and t > broken_at:
            new_low = new_low or got_low
            new_high = new_high or got_high
            if new_low and new_high:
                broken_at = None

        # Condition at the close of t (R1, R2)
        if broken_at is None:
            structure = compare(highs, lows, high, low, atr)
            broken_at = breaking_candle(structure, highs, lows, high, low, close, t)
            if broken_at is not None:
                # R4: the clock starts at the close that crossed the level;
                # pivots confirmed since then but before now already count.
                new_low = any(i + PIVOT_SIDE > broken_at for i in lows)
                new_high = any(i + PIVOT_SIDE > broken_at for i in highs)
                after = "indeterminate"
            else:
                after = structure
        else:
            after = "indeterminate"

        if t >= HISTORY:
            row[1] = after
        if trace is not None:
            trace.append((judged, after))
        out.append(row)
    return out


def load(path):
    with open(path, newline="") as fh:
        reader = csv.reader(fh)
        head = next(reader)
        assert head == ["open_time_utc", "open", "high", "low", "close", "volume"], head
        return [(r[0], *map(float, r[1:])) for r in reader]


def save(path, out):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(HEADER)
        for row in out:
            w.writerow([repr(v) if isinstance(v, float) else v for v in row])


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(base, "input")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(base, "output")
    os.makedirs(dst, exist_ok=True)
    for name in FILES:
        out = run(load(os.path.join(src, name)))
        save(os.path.join(dst, name), out)
        print(name, len(out), "rows,",
              sum(1 for r in out if r[6]), "support and",
              sum(1 for r in out if r[7]), "resistance reactions")


if __name__ == "__main__":
    main()
