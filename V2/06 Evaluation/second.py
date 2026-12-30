"""V2.4: the same outcomes, written again from the text of the rule and by another way, to be compared with outcomes.py.

It imports nothing of it. It does not walk the candles: it looks for the first place of each level, in whole numbers of hours.
"""
import numpy as np

HOURS = {"4h": 4, "1d": 24}


def judge(timeframe, side, published_hour, invalidation, target, opens_hour, closes, final, now_hour):
    """(state, result or None, hour of the decision or None). Hours are counted from any fixed moment."""
    if timeframe not in HOURS or side not in ("bullish", "bearish"):
        raise ValueError("unknown timeframe or side")
    if not np.isfinite([published_hour, now_hour]).all():
        raise ValueError("a moment that is not one")
    h, sign = HOURS[timeframe], 1 if side == "bullish" else -1
    n, opens, prices = 120 // h, np.asarray(opens_hour, dtype=float), np.asarray(closes, dtype=float)
    after = opens - published_hour
    k = (after / h).astype(int)                                       # place of each candle in the window, from 0
    if not len(opens) == len(prices) == len(final) or (k * h != after).any() or (after < 0).any() or (k >= n).any() or (np.diff(k) <= 0).any():
        raise ValueError("a candle out of its place, repeated, out of order or out of the window")
    if not np.isfinite([invalidation, target]).all() or not sign * invalidation < sign * target or not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("a price or a level that cannot be")
    line = np.full(n, np.nan)
    line[k] = prices * sign
    if now_hour < published_hour + 120 or not np.all(final):
        return "open", None, None
    if np.isnan(line).any():
        return "excluded", None, None
    up, down = np.flatnonzero(line >= sign * target), np.flatnonzero(line < sign * invalidation)
    a, b = (x[0] if len(x) else n for x in (up, down))
    if a == b:                                                        # only possible if neither happened
        return "complete", "unresolved", published_hour + 120
    return "complete", "hit" if a < b else "miss", published_hour + (min(a, b) + 1) * h
