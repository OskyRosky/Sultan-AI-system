"""Rule 1.0: market condition after the close of each candle. Finding F-12 of V2.2, for block V2.3.

structure.py stores it in the column `condition_after`. A candle has two conditions:

  the one that judges it   pivots known before it opens, ATR of the 14 candles before it, and its close for a
                           broken trend. Column `condition` of market.structure. Reactions use this one.
  the one after its close  also the pivot that it confirms, and the ATR of the 14 candles that end with it.
                           It is what the next candle finds when it opens: "how the market is now".

The rule measures the ATR on the candles before the one that is judged. After the close of t the next one
to judge is t + 1, so t is already one of its 14.
"""
import indicators
import structure


def after_close(d, timeframe, updated_atr=True, x=None):
    """List with the condition after the close of each candle; None where the rule needs more history.

    updated_atr=False leaves the closed candle out of the ATR. It is wrong, and exists to show what that changes.
    x: the indicators of d, if they are already calculated."""
    x = indicators.calculate(d, timeframe) if x is None else x
    close, atr = d.close.tolist(), x.atr_14.tolist()
    peak, trough = x.pivot_high_known.tolist(), x.pivot_low_known.tolist()
    highs_at, highs, lows_at, lows = [], [], [], []
    out, broken = [], None                              # broken: position of the breaking close

    def read(before, last):
        """Condition with the pivots known so far and the closes up to `last`. It remembers a break."""
        nonlocal broken
        if len(lows) < 2 or len(highs) < 2 or not before > 0:
            return None
        if broken is not None and min(lows_at[-1], highs_at[-1]) + structure.CONFIRM > broken:
            broken = None
        condition = structure.compare(highs, lows, before)
        if broken is None and condition in ("rising", "falling"):
            up = condition == "rising"
            start, level = (lows_at[-1], lows[-1]) if up else (highs_at[-1], highs[-1])
            broken = next((i for i in range(start + 1, last + 1) if (close[i] < level if up else close[i] > level)), None)
        return "indeterminate" if broken is not None else condition

    for t in range(len(d)):
        if t:
            read(atr[t - 1], t)                         # the candle is judged; its close may break the trend
        for value, at, price in ((trough[t], lows_at, lows), (peak[t], highs_at, highs)):
            if value == value:
                at.append(t - structure.CONFIRM)
                price.append(value)
        kept = broken
        condition = read(atr[t] if updated_atr else (atr[t - 1] if t else float("nan")), t)
        if not updated_atr:
            broken = kept                               # the wrong value must not change what comes later
        out.append(condition if t >= structure.HISTORY else None)
    return out
