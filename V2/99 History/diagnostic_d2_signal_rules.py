"""D2 rule 1.0-draft: signal rule, spacing and volume comparison. Diagnostic only.

It implements the specification in V2_D2_MULTIPLE_TESTING_OPTIONS.md, section
"Rule 1.0-draft", checks it on synthetic candles and counts real eligible cases.
It never computes a hit, a miss or a return on real data; `compare` runs here only
on invented results. Not product code. Needs pandas, pyarrow and numpy.

  python3 diagnostic_d2_signal_rules.py            synthetic checks
  python3 diagnostic_d2_signal_rules.py --counts   also count BTC and ETH cases, 4h and 1D
  python3 diagnostic_d2_signal_rules.py --visual   also write the HTML visual
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CONFIRM, LOOKBACK, VOLUME = 3, 120, 1.5              # candles, candles, times
CANDLE, DAY = pd.Timedelta(hours=4), pd.Timedelta(days=1)
FIVE_DAYS = pd.Timedelta(days=5)                      # elapsed time, the same for both timeframes
TIMEFRAMES = {"4h": CANDLE, "1d": DAY}
WINDOW = int(FIVE_DAYS / CANDLE)                      # 30 candles on 4h; 5 on daily
CUTOFF = pd.Timestamp("2026-01-01", tz="UTC")
BANDS = (0.70, 1.00)                                  # ATR; near < 0.70 <= middle < 1.00 <= far
MIN_CELL, RESAMPLES, SEED, MAX_LOST = 10, 10_000, 20261226, 0.05
COMPARISONS = 4                                       # 4h and 1D, bullish and bearish
TAIL = 0.05 / COMPARISONS / 2                         # 0.625% on each side, 98.75% intervals

# Each rule set lists the corrections it applies to the published diagnostic.
PUBLISHED = frozenset()
BASELINE = frozenset({"separate", "indeterminate", "nearest"})   # before finding P-09
CORRECTED = BASELINE | {"broken"}     # a trend whose level was broken by a close is indeterminate
DRAFT = BASELINE | {"inclusive"}      # first draft: touch candles could supply the separating close


class Series:
    def __init__(self, d):
        self.d = d.reset_index(drop=True)
        self.o, self.h, self.l, self.c, self.v = (
            self.d[x].astype(float).values for x in ("open", "high", "low", "close", "volume"))
        n, k = len(d), CONFIRM
        prev = np.r_[np.nan, self.c[:-1]]
        tr = np.nanmax([self.h - self.l, abs(self.h - prev), abs(self.l - prev)], axis=0)
        self.atr = pd.Series(tr).rolling(14).mean().values
        self.mean20 = pd.Series(self.v).shift(1).rolling(20).mean().values
        self.highs = [i for i in range(k, n - k) if self.h[i] == self.h[i - k:i + k + 1].max()]
        self.lows = [i for i in range(k, n - k) if self.l[i] == self.l[i - k:i + k + 1].min()]


def condition(s, highs, lows, atr, rule):
    dh, dl = s.h[highs[-1]] - s.h[highs[-2]], s.l[lows[-1]] - s.l[lows[-2]]
    if dh > 0 and dl > 0:
        return "alza"
    if dh < 0 and dl < 0:
        return "baja"
    if "indeterminate" not in rule or (abs(dh) <= atr and abs(dl) <= atr):
        return "lateral"
    return "indeterminada"


def structure(s, rule):
    """Market state for every candle t, and for the candle after the last one (index n).

    The state of t uses pivots confirmed before t opens and, for the break, the close of t.
    Processing runs forward from the first candle, because a break is remembered.
    Returns one dict per candle: state, and the pending break (or None).
    """
    n, out, pending = len(s.c), [], None
    a = b = 0
    for t in range(n + 1):
        while a < len(s.highs) and s.highs[a] + CONFIRM < t:
            a += 1
        while b < len(s.lows) and s.lows[b] + CONFIRM < t:
            b += 1
        if a < 2 or b < 2 or t < 1 or not s.atr[t - 1] > 0:
            out.append({"state": None, "pending": None})
            continue
        # Recovery: a new pivot high and a new pivot low, both confirmed after the breaking close.
        if pending and min(s.highs[a - 1], s.lows[b - 1]) + CONFIRM > pending["at"]:
            pending = None
        state = condition(s, s.highs[:a], s.lows[:b], s.atr[t - 1], rule)
        if "broken" in rule and not pending and state in ("alza", "baja"):
            up = state == "alza"
            pivot = s.lows[b - 1] if up else s.highs[a - 1]
            level = s.l[pivot] if up else s.h[pivot]
            closes = s.c[pivot + 1:t + 1]
            beyond = np.flatnonzero(closes < level if up else closes > level)
            if len(beyond):
                pending = {"at": pivot + 1 + int(beyond[0]), "pivot": pivot, "level": level, "was": state}
        out.append({"state": "indeterminada" if pending else state, "pending": pending})
    return out


def separated(s, up, a, b, lo, hi, atr, rule):
    """Did price leave the zone between touches a and b? Touch candles do not count."""
    between = s.c[a:b + 1] if "inclusive" in rule else s.c[a + 1:b]
    if not len(between):
        return False
    return between.max() >= hi + atr if up else between.min() <= lo - atr


def zones(s, side, pivots, t, rule):
    """Zones known before candle t opens, most recent reference first."""
    up, atr = side == "alcista", s.atr[t - 1]
    price, width = (s.l if up else s.h), 0.5 * atr
    recent = [i for i in pivots if i >= t - LOOKBACK]
    out = []
    for ref in reversed(recent):
        group = [i for i in recent if abs(price[i] - price[ref]) <= width / 2]
        if len(group) < 2:
            continue
        lo, hi = min(price[i] for i in group), max(price[i] for i in group)
        if hi - lo < width:
            mid = (hi + lo) / 2
            lo, hi = mid - width / 2, mid + width / 2
        touches = [[group[0]]]
        for a, b in zip(group, group[1:]):
            if separated(s, up, a, b, lo, hi, atr, rule):
                touches.append([b])
            else:
                touches[-1].append(b)
        if "separate" in rule and len(touches) < 2:
            continue
        out.append({"ref": ref, "group": group, "touches": touches, "lo": lo, "hi": hi})
    if "nearest" in rule and out:       # one zone, fixed before the candle opens
        gap = lambda z: max(z["lo"] - s.c[t - 1], s.c[t - 1] - z["hi"], 0)
        out = [min(out, key=gap)]       # ties keep the most recent reference
    return out


def reactions(s, rule):
    """Every price reaction at a zone, any volume, before any spacing."""
    found, states = [], structure(s, rule)
    a = b = 0
    for t in range(150, len(s.c)):
        while a < len(s.highs) and s.highs[a] + CONFIRM < t:
            a += 1
        while b < len(s.lows) and s.lows[b] + CONFIRM < t:
            b += 1
        highs, lows = s.highs[:a], s.lows[:b]
        if len(highs) < 2 or len(lows) < 2 or not s.atr[t - 1] > 0:
            continue
        state = states[t]["state"]
        for side, pivots in (("alcista", lows), ("bajista", highs)):
            up = side == "alcista"
            if state in ("indeterminada", "baja" if up else "alza"):
                continue
            for z in zones(s, side, pivots, t, rule):
                hit = (s.l[t] <= z["hi"] < s.c[t] and s.c[t - 1] >= z["lo"]) if up else (
                    s.h[t] >= z["lo"] > s.c[t] and s.c[t - 1] <= z["hi"])
                if hit:
                    stop = z["lo"] if up else z["hi"]
                    ratio = s.v[t] / s.mean20[t]
                    found.append({"t": t, "time": s.d.timestamp[t], "side": side, "state": state, **z,
                                  "stop": stop, "target": 2 * s.c[t] - stop, "ratio": ratio,
                                  "high": ratio >= VOLUME,
                                  "distance": abs(s.c[t] - stop) / s.atr[t - 1]})
                    break
    return found


def spaced(events):
    """Keep an event only if the last kept one on its side is at least five days older.

    Called with the events of one asset and one timeframe, so 4h and 1D never silence each other.
    """
    kept, last = [], {}
    for e in events:
        if e["side"] not in last or e["time"] - last[e["side"]] >= FIVE_DAYS:
            kept.append(e)
            last[e["side"]] = e["time"]
    return kept


def screen_alerts(events):
    """Only confirmed (high-volume) signals start and feel the silence on screen."""
    return spaced([e for e in events if e["high"]])


def research_cases(events):
    """The first reaction of either volume starts the five days; later ones are left out."""
    return spaced(events)


# --------------------------------------------------------- reading 4h with daily
def daily_context(daily, published):
    """Daily condition and signal known when a 4h signal is published.

    Only daily candles already closed count; one closing at that very moment does.
    """
    closed = int((daily.d.timestamp + DAY <= published).sum()) - 1
    known = Series(daily.d.iloc[:closed + 1])
    state = structure(known, CORRECTED)[-1]["state"]
    new = [e["side"] for e in screen_alerts(reactions(known, CORRECTED)) if e["t"] == closed]
    return {"last": closed, "state": state, "signal": new[0] if new else None}


def agreement(side, context):
    """Label for the screen only. It never creates, confirms or blocks a signal."""
    daily = context["signal"] or {"alza": "alcista", "baja": "bajista"}.get(context["state"])
    return "sin dirección diaria" if daily is None else "coinciden" if daily == side else "se contradicen"


# ------------------------------------------------------------- volume comparison
def band_of(distance):
    return int(np.digitize(distance, BANDS))          # 0 near, 1 middle, 2 far


def merge_bands(count):
    """Merge short bands using case counts only. `count[band] = [high, ordinary]`."""
    groups = [([b], list(count[b])) for b in range(len(BANDS) + 1)]
    while len(groups) > 1:
        short = [i for i, (_, n) in enumerate(groups) if min(n) < MIN_CELL]
        if not short:
            break
        i = short[0]
        near = [j for j in (i - 1, i + 1) if 0 <= j < len(groups)]
        j = min(near, key=lambda k: sum(groups[k][1]))   # fewer cases; ties go to the nearer band
        a, b = sorted((i, j))
        groups[a:b + 1] = [(groups[a][0] + groups[b][0],
                            [x + y for x, y in zip(groups[a][1], groups[b][1])])]
    return groups if len(groups) > 1 else None         # one band cannot separate volume from distance


def compare(cases, months):
    """Volume comparison for one timeframe and one direction.

    cases: (month index, high volume?, distance, hit?) per completed case.
    months: number of calendar months from the first to the last case, empty ones included.
    """
    count = [[sum(band_of(d) == b and h == want for _, h, d, _ in cases) for want in (True, False)]
             for b in range(len(BANDS) + 1)]
    groups = merge_bands(count)
    if groups is None:
        return {"result": "inconclusive", "reason": "too few cases to compare at similar distance"}
    where = {b: g for g, (bands, _) in enumerate(groups) for b in bands}
    n, hits = np.zeros((2, months, len(groups), 2))
    for m, h, d, y in cases:
        n[m, where[band_of(d)], 0 if h else 1] += 1
        hits[m, where[band_of(d)], 0 if h else 1] += y
    weight = n.sum(0)[:, 0] / n.sum(0)[:, 0].sum()

    def gap(take):
        total, good = n[take].sum(0), hits[take].sum(0)
        if (total == 0).any():
            return np.nan
        share = good / total
        return float((weight * (share[:, 0] - share[:, 1])).sum() * 100)

    estimate = gap(np.arange(months))
    draws = np.random.default_rng(SEED).integers(0, months, size=(RESAMPLES, months))
    sample = np.array([gap(d) for d in draws])
    lost = np.isnan(sample).mean()
    if lost > MAX_LOST:
        return {"result": "inconclusive", "reason": "too many empty resamples", "estimate": estimate}
    low, high = np.nanquantile(sample, [TAIL, 1 - TAIL])
    return {"estimate": estimate, "low": float(low), "high": float(high),
            "bands": [g[0] for g in groups], "weights": weight.tolist(), "result": verdict(estimate, low, high)}


def verdict(estimate, low, high):
    if estimate >= 10 and low > 0:
        return "favorable"
    return "unfavorable" if high < 10 else "inconclusive"


# ---------------------------------------------------------------- synthetic data
SIGNAL, FIRST = 195, 150


def synthetic(ratio, mirror=False, twin=None, after="hit", second=None):
    """Synthetic 4h candles.

    twin: "near" or "far" replaces the two separate lows by two adjacent equal lows
    whose own closes are near the zone, or more than 1 ATR away from it.
    second: volume ratio of another reaction at the same support, ten candles later.
    """
    rng = np.random.default_rng(7)
    knots = [(0, 43800), (8, 43000), (24, 46900), (36, 45200), (112, 52900), (150, 50900),
             (156, 48620), (165, 51600), (175, 48480), (185, 51750),
             (194, 48800)]
    x, y = zip(*knots)
    c = np.interp(np.arange(SIGNAL), x, y) + rng.normal(0, 110, SIGNAL)
    c[[156, 165, 175, 185, 194]] = [48620, 51600, 48480, 51750, 48800]
    tail = {"hit": [48980, 49160, 49050, 49420, 49700, 50060, 50180, 50010, 50240, 50390],
            "miss": [48820, 48960, 48700, 48510, 48330, 48120, 47700, 47520, 47600, 47380],
            "again": [48980, 49120, 49260, 49400, 49540, 49680, 49820, 49300, 48800, 48900]}[after]
    c = np.r_[c, 48900, tail]
    o = np.r_[c[0], c[:-1]]
    n = len(c)
    h, l = np.maximum(o, c) + 130 + rng.uniform(0, 130, n), np.minimum(o, c) - 130 - rng.uniform(0, 130, n)
    l[156], l[175], h[165], h[185] = 48150, 48000, 52000, 52150
    for p, arr, sign in ((156, l, 1), (175, l, 1), (165, h, -1), (185, h, -1)):
        for j in range(p - 3, p + 4):
            if j != p:
                arr[j] = max(arr[j], arr[p] + 90) if sign > 0 else min(arr[j], arr[p] - 90)
    l[194], l[SIGNAL] = 48560, 48190
    if twin:                               # same episode, two adjacent equal lows
        l[156], c[156], o[157] = 48900, 49150, 49150
        l[176] = l[175]
        if twin == "far":
            c[175] = c[176] = o[176] = o[177] = 49600
    if after == "again":                   # second visit to the same support
        l[SIGNAL], l[SIGNAL + 9], l[SIGNAL + 10] = 47980, 48560, 48200
    v = 1000 + rng.uniform(-150, 150, n)
    v[SIGNAL] = ratio * v[SIGNAL - 20:SIGNAL].mean()
    if second:
        v[SIGNAL + 10] = second * v[SIGNAL - 10:SIGNAL + 10].mean()
    if mirror:
        o, c, h, l = 100000 - o, 100000 - c, 100000 - l, 100000 - h
    h, l = np.maximum.reduce([h, o, c]), np.minimum.reduce([l, o, c])
    d = pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=v)).round(2)
    d["timestamp"] = pd.date_range("2024-02-07 00:00", periods=n, freq="4h", tz="UTC")
    return Series(d)


def synthetic_daily(four):
    """Daily candles that contain the days of a synthetic 4h series, after an earlier rise."""
    d = four.d.set_index("timestamp").resample("1D").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    days = d[four.d.set_index("timestamp").resample("1D").size() == 6]
    n = 170
    rng = np.random.default_rng(11)
    c = np.linspace(26000, 43800, n) + 1500 * np.sin(np.arange(n) / 4.5) + rng.normal(0, 150, n)
    o = np.r_[c[0], c[:-1]]
    past = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 300, low=np.minimum(o, c) - 300, close=c,
                             volume=6000 + rng.uniform(-600, 600, n)),
                        index=pd.date_range(end=days.index[0] - DAY, periods=n, freq="1D"))
    return Series(pd.concat([past, days]).rename_axis("timestamp").reset_index())


def check(name, ok):
    print("PASS" if ok else "FAIL", "|", name)
    return bool(ok)


def on_side(events, side, first=FIRST):
    return [e for e in events if e["side"] == side and e["t"] >= first]


def illustrated():
    data = {"bull": synthetic(1.8), "bear": synthetic(1.7, mirror=True, after="miss"), "plain": synthetic(1.1)}
    good, found = [], {}
    for key, s in data.items():
        side = "bajista" if key == "bear" else "alcista"
        old, before, new = (on_side(research_cases(reactions(s, r)), side) for r in (PUBLISHED, BASELINE, CORRECTED))
        for name, got in (("published", old), ("pre-P-09", before), ("corrected", new)):
            good.append(check(f"{key}: {name} rule finds one case, at the marked candle", [x["t"] for x in got] == [SIGNAL]))
        if not (old and new):
            return False, data, found
        x, y = old[0], new[0]
        found[key] = y
        good.append(check(f"{key}: same zone under both rules, two separate touches",
                          (x["lo"], x["hi"]) == (y["lo"], y["hi"]) and len(y["group"]) == len(y["touches"]) == 2))
        good.append(check(f"{key}: ranging under both rules", x["state"] == y["state"] == "lateral"))
        alerts = [e["t"] for e in on_side(screen_alerts(reactions(s, CORRECTED)), side)]
        shown = [] if key == "plain" else [SIGNAL]
        good.append(check(f"{key}: volume {y['ratio']:.2f}x, {'no confirmed signal' if key == 'plain' else 'alert'} on screen", alerts == shown))
        again = on_side(reactions(Series(s.d.iloc[:SIGNAL + 1]), CORRECTED), side)
        good.append(check(f"{key}: same result with every later candle removed",
                          [(e["t"], e["lo"], e["hi"]) for e in again] == [(SIGNAL, y["lo"], y["hi"])]))
        pivots = [i for i in (s.lows if side == "alcista" else s.highs) if i + CONFIRM < SIGNAL]
        good.append(check(f"{key}: only one zone qualifies before the candle opens",
                          len({(round(z["lo"], 6), round(z["hi"], 6)) for z in zones(s, side, pivots, SIGNAL, PUBLISHED)}) == 1))
    good.append(check("bull and plain differ only in signal-candle volume",
                      (data["bull"].d.drop(columns="volume") == data["plain"].d.drop(columns="volume")).all().all()
                      and list(np.flatnonzero(data["bull"].v != data["plain"].v)) == [SIGNAL]))
    return all(good), data, found


def touch_checks():
    """Two touches at 48,000, ATR 1,000: zone 47,750-48,250, so support needs a close at 49,250."""
    good = []

    def touches(closes, mirror, rule):
        """First and last candles are the touches."""
        c = np.array(closes, float)
        low = np.r_[48000.0, c[1:-1] - 300, 48000.0]
        ends = [0, len(c) - 1]
        s = SimpleNamespace(l=low, h=None, c=np.r_[c, c[-1]], atr=np.full(len(c) + 1, 1000.0))
        if mirror:
            s = SimpleNamespace(h=100000 - low, l=None, c=100000 - s.c, atr=s.atr)
        z = zones(s, "bajista" if mirror else "alcista", ends, len(c), rule)
        return len(z[0]["touches"]) if z else 0

    for mirror, name in ((False, "support"), (True, "resistance")):
        t = lambda *closes, rule=CORRECTED: touches(closes, mirror, rule)
        good += [
            check(f"{name}: adjacent touches fail with their own closes 2 ATR away", t(50250, 50250) == 0),
            check(f"{name}: the first draft wrongly accepted them", t(50250, 50250, rule=DRAFT) == 2),
            check(f"{name}: touches apart fail if only their own closes are far", t(50250, 48600, 48700, 50250) == 0),
            check(f"{name}: one intervening close exactly 1 ATR away passes", t(48400, 49250, 48400) == 2),
            check(f"{name}: an intervening close just short of 1 ATR fails", t(48400, 49249, 48400) == 0)]
    for kind in ("near", "far"):
        s = synthetic(1.8, twin=kind)
        at = lambda rule: SIGNAL in [e["t"] for e in on_side(reactions(s, rule), "alcista")]
        good.append(check(f"full series, adjacent equal lows, closes {kind}: published accepts, corrected rejects",
                          {175, 176} <= set(s.lows) and at(PUBLISHED) and not at(CORRECTED)))
        if kind == "far":
            good.append(check("full series, closes far: the first draft wrongly accepted it", at(DRAFT)))

    def zone_of(*prices):
        fake = SimpleNamespace(l=np.array(prices, float), h=None, c=np.full(len(prices), 60000.0),
                               atr=np.full(len(prices), 1000.0))
        return {(z["lo"], z["hi"]) for z in zones(fake, "alcista", list(range(len(prices))), len(prices), PUBLISHED)}
    good += [check("lows 48,000 and 48,200 give the zone 47,850-48,350", zone_of(48000, 48200) == {(47850, 48350)}),
             check("lows 48,000 and 48,400 give no zone", not zone_of(48000, 48400)),
             check("adding 48,200 between them gives 47,950-48,450", (47950, 48450) in zone_of(48000, 48200, 48400))]
    return all(good)


def zigzag(points, frame, mirror=False, volume=None, tweak=None):
    """Synthetic candles through the given (candle, price) turns; `tweak` sets exact values."""
    x, y = zip(*points)
    c = np.interp(np.arange(x[-1] + 1), x, y)
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + 60, np.minimum(o, c) - 60
    for k, v in points[1:-1]:                      # the turning candle alone carries the extreme
        if v > np.interp(k - 1, x, y):
            h[k] = v + 150
        else:
            l[k] = v - 150
    for k, values in (tweak or {}).items():
        for name, value in values.items():
            {"open": o, "high": h, "low": l, "close": c}[name][k] = value
    v = np.full(len(c), 1000.0)
    for k, ratio in (volume or {}).items():
        v[k] = 1000.0 * ratio
    if mirror:
        o, c, h, l = 100000 - o, 100000 - c, 100000 - l, 100000 - h
    d = pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=v))
    d["timestamp"] = pd.date_range("2023-01-01", periods=len(d), freq=TIMEFRAMES[frame], tz="UTC")
    return Series(d)


# Support at 48,000 touched twice, then a rise whose last confirmed low is 50,000. Candle 180
# reaches the support again: whether it closes below 50,000 decides the state.
BREAK = 180
RISE = [(0, 40000), (20, 44000), (32, 42500), (60, 47000), (72, 45500), (100, 51000), (112, 48150),
        (124, 51500), (136, 48150), (150, 52500), (160, 50150), (172, 54000), (179, 50400)]
AFTER = RISE + [(180, 48900), (187, 51500), (193, 49500), (200, 53000), (206, 51200), (214, 54500), (220, 53500)]


def break_series(frame, mirror, close=48900, points=AFTER):
    """Candle 180 dips to 48,050 and closes at `close`; later candles follow `points`."""
    return zigzag(points, frame, mirror, volume={BREAK: 1.8}, tweak={
        BREAK: {"open": 50400, "low": 48050, "high": max(50460, close + 60), "close": close},
        BREAK + 1: {"open": close}})


def broken_trend_checks():
    good = []
    word = {False: ("alza", "baja", "alcista"), True: ("baja", "alza", "bajista")}
    for frame in TIMEFRAMES:
        for mirror in (False, True):
            trend, opposite, side = word[mirror]
            tag = f"{frame}, {'falling' if mirror else 'rising'} trend"
            ok = lambda text, value: good.append(check(f"{tag}: {text}", value))
            alerts = lambda s, rule: [e["t"] for e in screen_alerts(reactions(s, rule)) if e["side"] == side and e["t"] >= BREAK - 2]
            s = break_series(frame, mirror)
            st = structure(s, CORRECTED)
            state = lambda t: st[t]["state"]
            pivots = s.highs if mirror else s.lows
            ok("the level is the last pivot confirmed before the candle opens",
               max(i for i in pivots if i + CONFIRM < BREAK) == 160 and st[BREAK]["pending"]["level"] == 50000)
            ok("trend intact one candle before", state(BREAK - 1) == trend)
            for text, close in (("a wick through the level", 50100), ("a close exactly on the level", 50000)):
                w = break_series(frame, mirror, close, RISE + [(180, close), (184, close + 900)])
                ok(f"{text} keeps the trend and its alert",
                   structure(w, CORRECTED)[BREAK]["state"] == trend and alerts(w, CORRECTED) == [BREAK])
            ok("a close beyond the level turns that same candle indeterminate", state(BREAK) == "indeterminada")
            ok("the pre-P-09 rule published there, the corrected one does not",
               alerts(s, BASELINE)[:1] == [BREAK] and BREAK not in alerts(s, CORRECTED))
            back = [t for t in range(BREAK + 1, 188) if (s.c[t] < 50000 if mirror else s.c[t] > 50000)]
            ok("closing back across the level does not restore it", bool(back) and all(state(t) == "indeterminada" for t in back))
            ok("one new pivot is not enough", {180} <= set(pivots) and state(184) == state(190) == "indeterminada")
            other = s.lows if mirror else s.highs
            ok("the second new pivot is the opposite extreme at candle 187", 187 in other)
            upto = lambda t: structure(Series(s.d.iloc[:t + 1]), CORRECTED)[-1]["state"]
            ok("still indeterminate until its confirmation candle closes", upto(189) == "indeterminada" and state(190) == "indeterminada")
            ok("classified again when candle 190 closes, as the opposite trend", upto(190) == opposite and state(191) == opposite)
            first = next(t for t in range(191, len(s.c)) if state(t) == trend)
            ok(f"original trend returns only after two new pairs of pivots (candle {first})",
               {180, 193} <= set(pivots) and {187, 200} <= set(other) and first == 200 + CONFIRM + 1)
            early = zigzag([(0, 40000), (20, 44000), (32, 42500), (60, 47000), (72, 45500), (100, 51000), (112, 48150),
                            (124, 53000), (136, 48150), (150, 52500), (160, 50150), (172, 54000), (175, 49500), (178, 51500)], frame, mirror)
            ok("a level broken while the trend was still being confirmed counts as broken",
               structure(early, BASELINE)[176]["state"] == trend and structure(early, CORRECTED)[176]["state"] == "indeterminada"
               and structure(early, CORRECTED)[176]["pending"]["at"] == 175)
            same = True
            for t in range(150, len(s.c)):
                cut = Series(s.d.iloc[:t + 1])
                same &= structure(cut, CORRECTED)[t] == st[t]
                same &= [(e["t"], e["side"], e["lo"]) for e in reactions(cut, CORRECTED)] == [
                    (e["t"], e["side"], e["lo"]) for e in reactions(s, CORRECTED) if e["t"] <= t]
            ok("every state and signal is identical with all later candles removed", same)
    return all(good)


def spacing_checks():
    good = []
    for mirror, side in ((False, "alcista"), (True, "bajista")):
        s = synthetic(1.1, mirror=mirror, after="again", second=1.8)
        events = on_side(reactions(s, CORRECTED), side)
        screen, research = ([e["t"] for e in on_side(f(reactions(s, CORRECTED)), side)] for f in (screen_alerts, research_cases))
        good += [check(f"{side}: ordinary reaction, then high volume 40 hours later",
                       [(e["t"], e["high"]) for e in events] == [(SIGNAL, False), (SIGNAL + 10, True)]),
                 check(f"{side}: the screen shows only the second", screen == [SIGNAL + 10]),
                 check(f"{side}: the comparison takes only the first", research == [SIGNAL])]
        for e in events:
            print(f"       {e['time'] + CANDLE:%Y-%m-%d %H:%M} UTC  {e['ratio']:.1f}x  "
                  f"screen: {'alert' if e['t'] in screen else 'no confirmed signal'}; "
                  f"comparison: {'included' if e['t'] in research else 'left out'}")
    start = pd.Timestamp("2024-01-01", tz="UTC")
    ev = lambda hours, high, side="alcista": {"time": start + pd.Timedelta(hours=hours), "side": side, "high": high}
    hours = lambda events: [int((e["time"] - start) / pd.Timedelta(hours=1)) for e in events]
    good += [check("116 hours after an alert is silenced, 120 hours is not", hours(screen_alerts([ev(0, True), ev(116, True), ev(120, True)])) == [0, 120]),
             check("the opposite side is never silenced", len(screen_alerts([ev(0, True), ev(4, True, "bajista")])) == 2),
             check("a left-out reaction does not restart the research five days", hours(research_cases([ev(0, False), ev(100, True), ev(120, False)])) == [0, 120])]
    return all(good)


def timeframe_checks(four):
    """The illustrated 4h bullish signal read together with daily candles."""
    published = four.d.timestamp[SIGNAL] + CANDLE
    daily = synthetic_daily(four)
    now = daily_context(daily, published)
    last = daily.d.timestamp[now["last"]]
    good = [check("daily context uses the last closed day, not the open one", last + DAY <= published < last + 2 * DAY),
            check("daily reads rising with no new signal, and agrees with the 4h bullish signal",
                  (now["state"], now["signal"], agreement("alcista", now)) == ("alza", None, "coinciden"))]
    known = Series(daily.d.iloc[:now["last"] + 1])
    good.append(check("the example is a clean rise: no daily close below its last confirmed low",
                      min(known.c[known.lows[-1]:]) > known.l[known.lows[-1]]))
    changed = daily.d.copy()
    changed.loc[changed.index > now["last"], ["open", "high", "low", "close"]] *= 0.5
    good.append(check("changing the open and later days does not change the context", daily_context(Series(changed), published) == now))
    edge = last + 2 * DAY
    good += [check("a day closing at the moment of publication counts", daily_context(daily, edge)["last"] == now["last"] + 1),
             check("one minute earlier it does not", daily_context(daily, edge - pd.Timedelta(minutes=1))["last"] == now["last"]),
             check("a falling day contradicts a bullish 4h signal, a ranging day gives no direction",
                   [agreement("alcista", {"signal": None, "state": x}) for x in ("baja", "lateral", "indeterminada")]
                   == ["se contradicen", "sin dirección diaria", "sin dirección diaria"]),
             check("a daily signal outranks the daily condition in the label", agreement("alcista", {"signal": "bajista", "state": "alza"}) == "se contradicen"),
             check("five days are 30 candles of 4h and 5 daily candles", [int(FIVE_DAYS / x) for x in TIMEFRAMES.values()] == [30, 5])]
    for mirror, side in ((False, "alcista"), (True, "bajista")):
        for ratio, shown in ((1.8, True), (1.1, False)):       # the same shape, read as daily candles
            s = synthetic(ratio, mirror=mirror)
            d = s.d.copy()
            d["timestamp"] = pd.date_range("2023-06-01", periods=len(d), freq="1D", tz="UTC")
            got = on_side(reactions(Series(d), CORRECTED), side)
            good.append(check(f"daily candles, {side}, volume {ratio}x: {'signal' if shown else 'no confirmed signal'}",
                              [e["t"] for e in got] == [SIGNAL] and got[0]["high"] == shown))
    return all(good)


def invented(table, months=24):
    """Cases with invented results. table[band] = (high n, high hits, ordinary n, ordinary hits)."""
    cases, k = [], 0
    for distance, (hn, hh, on, oh) in zip((0.6, 0.8, 1.2), table):
        for high, n, hits in ((True, hn, hh), (False, on, oh)):
            for i in range(n):
                cases.append((k % months, high, distance, i < hits))
                k += 1
    return cases, months


def comparison_checks():
    good = [check("0.70 falls in the middle band and 1.00 in the far band", [band_of(x) for x in (0.5, 0.699, 0.70, 0.999, 1.0, 4)] == [0, 0, 1, 1, 2, 2])]
    paper = compare(*invented([(20, 10, 100, 40), (30, 18, 80, 36), (50, 25, 60, 24)]))
    good += [check("invented example in the paper gives 11.5 points", abs(paper["estimate"] - 11.5) < 1e-9 and np.allclose(paper["weights"], [.2, .3, .5])),
             check("same input gives the same interval", paper == compare(*invented([(20, 10, 100, 40), (30, 18, 80, 36), (50, 25, 60, 24)])))]
    print(f"       invented example: {paper['estimate']:.1f} points, interval {paper['low']:.1f} to {paper['high']:.1f}, {paper['result']}")
    same = compare(*invented([(100, 40, 100, 40)] * 3))
    big = compare(*invented([(200, 140, 200, 70)] * 3))
    good += [check("invented equal shares give 0 points", abs(same["estimate"]) < 1e-9),
             check("invented large improvement is favorable", big["result"] == "favorable"),
             check("invented large deterioration is unfavorable", compare(*invented([(200, 70, 200, 140)] * 3))["result"] == "unfavorable"),
             check("short near band merges into the middle", [g[0] for g in merge_bands([[9, 50], [30, 50], [30, 50]])] == [[0, 1], [2]]),
             check("short middle band merges with the smaller neighbour", [g[0] for g in merge_bands([[30, 90], [9, 50], [30, 50]])] == [[0], [1, 2]]),
             check("an empty band merges too", [g[0] for g in merge_bands([[30, 50], [30, 50], [0, 0]])] == [[0], [1, 2]]),
             check("fewer than 10 cases in total is inconclusive", compare(*invented([(3, 1, 50, 20)] * 3))["result"] == "inconclusive"),
             check("only one band left is inconclusive, even with a large difference", compare(*invented([(4, 4, 50, 5), (5, 5, 50, 5), (6, 6, 50, 5)]))["result"] == "inconclusive"),
             check("four comparisons at 5% together give 98.75% intervals", abs(1 - 2 * TAIL - 0.9875) < 1e-12),
             check("verdict: 10 points with a low bound above 0 is favorable", verdict(10, 0.1, 25) == "favorable"),
             check("verdict: 10 points with a low bound at 0 is inconclusive", verdict(10, 0, 25) == "inconclusive"),
             check("verdict: 9.9 points with an interval above 0 is inconclusive", verdict(9.9, 1, 20) == "inconclusive"),
             check("verdict: an interval entirely below 10 is unfavorable", verdict(4, -2, 9.9) == "unfavorable")]
    return all(good)


# --------------------------------------------------------- real data, no outcomes
def candles(symbol, timeframe="4h"):
    root = HERE.parents[1] / "data/curated/ohlcv" / symbol / timeframe
    d = pd.concat([pd.read_parquet(f, columns=["timestamp", "open", "high", "low", "close", "volume"])
                   for f in sorted(root.glob("*.parquet"))])
    d = d.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
    return Series(d[d.timestamp < CUTOFF])


CELLS = [("alcista", True), ("alcista", False), ("bajista", True), ("bajista", False)]


def show(name, events, only_high=False):
    row = [sum((e["side"], e["high"]) == c for e in events) for c in CELLS]
    print(f"{name:62}" + "".join(f"{'-' if only_high and not c[1] else n:>10}" for c, n in zip(CELLS, row)))


def aligned(events):
    return [e for e in events if e["state"] == ("alza" if e["side"] == "alcista" else "baja")]


def level_broken(s, e, own_close):
    """Had price closed beyond the last confirmed level before the alert (or at its own close)?"""
    up, t = e["side"] == "alcista", e["t"]
    pivot = max(i for i in (s.lows if up else s.highs) if i + CONFIRM < t)
    closes = s.c[pivot + 1:t + (1 if own_close else 0)]
    return bool((closes < s.l[pivot]).any() if up else (closes > s.h[pivot]).any())


def counts():
    for frame, candle in TIMEFRAMES.items():
        window = int(FIVE_DAYS / candle)
        series = {x: candles(x, frame) for x in ("BTCUSDT", "ETHUSDT")}
        found = {rule: {x: reactions(s, rule) for x, s in series.items()} for rule in (BASELINE, CORRECTED)}
        ended = lambda e: e["time"] + candle + FIVE_DAYS <= CUTOFF
        complete = lambda x, e: (e["t"] + window < len(series[x].c)
                                 and series[x].d.timestamp[e["t"] + window] - e["time"] == FIVE_DAYS)
        key = lambda x, e: (x, e["t"], e["side"], e["high"])
        print(f"\n{'BTC and ETH, ' + frame + ' candles, 2017-08 to 2025-12':62}{'bull high':>10}{'bull ord':>10}{'bear high':>10}{'bear ord':>10}")

        old = [(x, e) for x in series for e in aligned(screen_alerts(found[BASELINE][x]))]
        every = sum(len(screen_alerts(found[BASELINE][x])) for x in series)
        print(f"P-09 baseline: of {every} alerts, {len(old)} went with the trend; level already broken by a close before the "
              f"signal candle {sum(level_broken(series[x], e, False) for x, e in old)}, counting its own close too "
              f"{sum(level_broken(series[x], e, True) for x, e in old)}")
        if not all({key(x, e) for e in found[CORRECTED][x]} <= {key(x, e) for e in found[BASELINE][x]} for x in series):
            sys.exit("the correction created a reaction that did not exist before")
        kept = {}
        for label, pick in (("research cases", research_cases), ("screen alerts", screen_alerts)):
            high = label == "screen alerts"
            stage = {}
            for name, rule in (("before P-09", BASELINE), ("after P-09", CORRECTED)):
                got = [(x, e) for x in series for e in pick(found[rule][x])]
                in_time = [(x, e) for x, e in got if ended(e)]
                final = [(x, e) for x, e in in_time if complete(x, e)]
                stage[name] = (got, final)
                show(f"{label}, {name}: all", [e for _, e in got], high)
                show(f"{label}, {name}: five days end by 2025-12-31", [e for _, e in in_time], high)
                show(f"{label}, {name}: and no candle missing", [e for _, e in final], high)
            for k, text in ((0, "all"), (1, "after exclusions")):
                a, b = ({key(x, e): e for x, e in stage[n][k]} for n in ("before P-09", "after P-09"))
                show(f"  removed, {text}", [e for q, e in a.items() if q not in b], high)
                show(f"  added, {text}", [e for q, e in b.items() if q not in a], high)
                if k == 0:
                    own = {q for x in series for e in found[CORRECTED][x] for q in [key(x, e)]}
                    lost = [q for q in a if q not in b]
                    print(f"  of those removed: no longer a reaction {sum(q not in own for q in lost)}, displaced by spacing "
                          f"{sum(q in own for q in lost)}; every addition was a reaction before, silenced by an earlier one")
            kept[label] = stage["after P-09"]
        research = {key(x, e) for x, e in kept["research cases"][0] if e["high"]}
        alerts = {key(x, e) for x, e in kept["screen alerts"][0]}
        print(f"After P-09: in both lists {len(research & alerts)}, alerts not in the comparison {len(alerts - research)}, "
              f"in the comparison but silenced on screen {len(research - alerts)}")
        final = [e for _, e in kept["research cases"][1]]
        d = [e["distance"] for e in final]
        print(f"Distance terciles of the {len(d)} development cases: {np.quantile(d, 1 / 3):.3f} and {np.quantile(d, 2 / 3):.3f} ATR; bands stay at {BANDS}")
        for side in ("alcista", "bajista"):
            table = [[sum(e["side"] == side and e["high"] == h and band_of(e["distance"]) == b for e in final)
                      for h in (True, False)] for b in range(3)]
            text = ", ".join(f"{a}/{b}" for a, b in table)
            groups = merge_bands(table)
            if groups is None:
                print(f"{side}: near, middle, far (high/ordinary) {text}; one band left, inconclusive by rule")
                continue
            n = np.array([g[1] for g in groups])
            w = n[:, 0] / n[:, 0].sum()
            se = np.sqrt((w ** 2 * 0.25 * (1 / n).sum(1)).sum())
            print(f"{side}: near, middle, far (high/ordinary) {text}; bands used {[g[0] for g in groups]}; detectable difference "
                  f"if cases were independent about {(2.4977 + 0.8416) * se * 100:.0f} points")
        share = {rule: [x["state"] for s in series.values() for x in structure(s, rule)[150:-1]] for rule in (BASELINE, CORRECTED)}
        for name, rule in (("before", BASELINE), ("after", CORRECTED)):
            print(f"State of all candles {name}: " + ", ".join(
                f"{k} {share[rule].count(k) / len(share[rule]):.0%}" for k in ("alza", "baja", "lateral", "indeterminada")))


if __name__ == "__main__":
    ok, data, found = illustrated()
    ok = all([ok, touch_checks(), broken_trend_checks(), spacing_checks(), timeframe_checks(data["bull"]), comparison_checks()])
    print("all checks passed" if ok else "SOME CHECKS FAILED")
    if "--counts" in sys.argv:
        counts()
    if "--visual" in sys.argv and ok:
        from diagnostic_d2_visual import write
        write(data, found)
    sys.exit(not ok)
