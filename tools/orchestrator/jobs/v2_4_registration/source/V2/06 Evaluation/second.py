"""V2.4: the same outcomes, written again from the text of the rule and by another way, to be compared with outcomes.py.

It imports nothing of it. It does not walk the candles: it looks for the first place of each level, in whole numbers of hours.
"""
import numpy as np

HOURS = {"4h": 4, "1d": 24}


def judge(timeframe, side, published_hour, invalidation, target, opens_hour, closes, final, now_hour):
    """(state, result or None, hour of the decision or None). Hours are counted from any fixed moment."""
    h = HOURS[timeframe]
    n = 120 // h
    k = (np.asarray(opens_hour) - published_hour) // h                # place of each candle in the window, from 0
    line = np.full(n, np.nan)
    line[k] = np.asarray(closes, float) * {"bullish": 1, "bearish": -1}[side]
    if now_hour < published_hour + 120 or not np.all(final):
        return "open", None, None
    if np.isnan(line).any():
        return "excluded", None, None
    sign = 1 if side == "bullish" else -1
    up, down = np.flatnonzero(line >= sign * target), np.flatnonzero(line < sign * invalidation)
    a, b = (x[0] if len(x) else n for x in (up, down))
    if a == b:                                                        # only possible if neither happened
        return "complete", "unresolved", published_hour + 120
    return "complete", "hit" if a < b else "miss", published_hour + (min(a, b) + 1) * h
