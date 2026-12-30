"""V2.4: what happened to one signal. Rule 1.0, section 3, and the states of V2_4_EVALUATION.md.

Pure: no files, no clock, no database. It only sees the closes that it is given, and refuses one that is not of the window.
"""
import math
from datetime import datetime, timedelta, timezone
from typing import NamedTuple

LENGTH = {"4h": timedelta(hours=4), "1d": timedelta(days=1)}
WINDOW = timedelta(hours=120)


class Candle(NamedTuple):
    opens: datetime
    close: float
    final: bool = True                                   # it has had its second read


class Outcome(NamedTuple):
    state: str                                           # open, excluded or complete
    result: str | None = None                            # hit, miss or unresolved, only if complete
    decided: datetime | None = None                      # close of the candle that decides, or end of the window


def moment(t):
    if not isinstance(t, datetime) or t.utcoffset() != timedelta(0):
        raise ValueError(f"a moment has to be in UTC: {t!r}")
    return t.astimezone(timezone.utc)


def expected(timeframe, published):
    """Openings of the candles of the window: 30 on 4h and 5 on 1d."""
    if timeframe not in LENGTH:
        raise ValueError(f"unknown timeframe: {timeframe}")
    step = LENGTH[timeframe]
    return [moment(published) + k * step for k in range(WINDOW // step)]


def outcome(timeframe, side, published, close, invalidation, target, candles, now):
    """The state of the signal at `now`, and its outcome if its window is complete."""
    wanted, step = expected(timeframe, published), LENGTH[timeframe]
    if side not in ("bullish", "bearish"):
        raise ValueError(f"unknown side: {side}")
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (close, invalidation, target)) or close <= 0:
        raise ValueError("the levels are not numbers")
    if not (invalidation < close < target if side == "bullish" else target < close < invalidation):
        raise ValueError("the invalidation or the target is on the wrong side of the close")
    place = {t: i for i, t in enumerate(wanted)}
    before = -1
    for c in candles:
        i = place.get(moment(c.opens))
        if i is None:
            raise ValueError(f"a candle that is not of the window: {c.opens}")
        if i <= before:
            raise ValueError(f"candles repeated or out of order: {c.opens}")
        if not isinstance(c.close, (int, float)) or not math.isfinite(c.close) or c.close <= 0:
            raise ValueError(f"a close that is not a price: {c.opens}")
        before = i
    end = wanted[-1] + step
    if moment(now) < end or any(not c.final for c in candles):
        return Outcome("open")
    if len(candles) < len(wanted):
        return Outcome("excluded")
    for c in candles:
        reached, broken = (c.close >= target, c.close < invalidation) if side == "bullish" else (c.close <= target, c.close > invalidation)
        if reached or broken:
            return Outcome("complete", "hit" if reached else "miss", c.opens + step)
    return Outcome("complete", "unresolved", end)


def issuance(published, issued, decided):
    """The class of a complete signal, E-5. Only `published` moves the window; `issued` says whether it could be followed."""
    published, issued, decided = moment(published), moment(issued), moment(decided)
    if issued < published or not published < decided <= published + WINDOW:
        raise ValueError("issued before its candle closed, or decided outside its window")
    if issued >= decided:
        return "decided before it was issued"
    return "on time" if issued - published <= timedelta(minutes=30) else "delayed"
