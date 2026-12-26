"""D2 rule 1.0-draft: signal rule, spacing and volume comparison. Diagnostic only.

It implements the specification in V2_D2_MULTIPLE_TESTING_OPTIONS.md, section
"Rule 1.0-draft", checks it on synthetic candles and counts real eligible cases.
It never computes a hit, a miss or a return on real data; `compare` runs here only
on invented results. Not product code. Needs pandas, pyarrow and numpy.

  python3 diagnostic_d2_signal_rules.py            synthetic checks
  python3 diagnostic_d2_signal_rules.py --counts   also count BTC and ETH cases
  python3 diagnostic_d2_signal_rules.py --visual   also write the HTML visual
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CONFIRM, LOOKBACK, WINDOW, VOLUME = 3, 120, 30, 1.5   # candles, candles, candles, times
CANDLE, FIVE_DAYS = pd.Timedelta(hours=4), pd.Timedelta(hours=120)
CUTOFF = pd.Timestamp("2026-01-01", tz="UTC")
BANDS = (0.70, 1.00)                                  # ATR; near < 0.70 <= middle < 1.00 <= far
MIN_CELL, RESAMPLES, SEED, MAX_LOST = 10, 10_000, 20261226, 0.05

# Each rule set lists the corrections it applies to the published diagnostic.
PUBLISHED = frozenset()
CORRECTED = frozenset({"separate", "indeterminate", "nearest"})
DRAFT = CORRECTED | {"inclusive"}     # first draft: touch candles could supply the separating close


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
    found = []
    a = b = 0
    for t in range(150, len(s.c)):
        while a < len(s.highs) and s.highs[a] + CONFIRM < t:
            a += 1
        while b < len(s.lows) and s.lows[b] + CONFIRM < t:
            b += 1
        highs, lows = s.highs[:a], s.lows[:b]
        if len(highs) < 2 or len(lows) < 2 or not s.atr[t - 1] > 0:
            continue
        state = condition(s, highs, lows, s.atr[t - 1], rule)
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
    """Keep an event only if the last kept one on its side is at least five days older."""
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
    return groups if min(groups[0][1]) >= MIN_CELL or len(groups) > 1 else None


def compare(cases, months):
    """Volume comparison for one direction.

    cases: (month index, high volume?, distance, hit?) per completed case.
    months: number of calendar months from the first to the last case, empty ones included.
    """
    count = [[sum(band_of(d) == b and h == want for _, h, d, _ in cases) for want in (True, False)]
             for b in range(len(BANDS) + 1)]
    groups = merge_bands(count)
    if groups is None:
        return {"result": "inconclusive", "reason": "too few cases"}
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
    low, high = np.nanquantile(sample, [0.0125, 0.9875])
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
    knots = [(0, 57200), (20, 56100), (45, 58300), (70, 56600), (95, 58800), (120, 56900),
             (140, 55200), (150, 50900), (156, 48620), (165, 51600), (175, 48480), (185, 51750),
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
        old, new = (on_side(research_cases(reactions(s, r)), side) for r in (PUBLISHED, CORRECTED))
        for name, got in (("published", old), ("corrected", new)):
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
             check("verdict: 10 points with a low bound above 0 is favorable", verdict(10, 0.1, 25) == "favorable"),
             check("verdict: 10 points with a low bound at 0 is inconclusive", verdict(10, 0, 25) == "inconclusive"),
             check("verdict: 9.9 points with an interval above 0 is inconclusive", verdict(9.9, 1, 20) == "inconclusive"),
             check("verdict: an interval entirely below 10 is unfavorable", verdict(4, -2, 9.9) == "unfavorable")]
    return all(good)


# --------------------------------------------------------- real data, no outcomes
def candles(symbol):
    root = HERE.parents[1] / "data/curated/ohlcv" / symbol / "4h"
    d = pd.concat([pd.read_parquet(f, columns=["timestamp", "open", "high", "low", "close", "volume"])
                   for f in sorted(root.glob("*.parquet"))])
    d = d.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
    return Series(d[d.timestamp < CUTOFF])


def counts():
    series = {x: candles(x) for x in ("BTCUSDT", "ETHUSDT")}
    cells = [("alcista", True), ("alcista", False), ("bajista", True), ("bajista", False)]
    ended = lambda e: e["time"] + CANDLE + FIVE_DAYS <= CUTOFF

    def complete(s, e):
        t = e["t"]
        return t + WINDOW < len(s.c) and s.d.timestamp[t + WINDOW] - e["time"] == FIVE_DAYS

    def show(name, events, only_high=False):
        row = [sum((e["side"], e["high"]) == c for e in events) for c in cells]
        print(f"{name:58}" + "".join(f"{'-' if only_high and not c[1] else n:>9}" for c, n in zip(cells, row)))

    print(f"\n{'BTC and ETH, 4h, 2017-08 to 2025-12':58}{'bull high':>9}{'bull ord':>9}{'bear high':>9}{'bear ord':>9}")
    steps = [("published diagnostic", PUBLISHED), ("+ separate touches", frozenset({"separate"})),
             ("+ indeterminate never signals", frozenset({"separate", "indeterminate"})),
             ("+ nearest zone fixed in advance = corrected rule", CORRECTED), ("first draft, touch candles counted (superseded)", DRAFT)]
    print("Research cases, before any exclusion")
    for name, rule in steps:
        show("  " + name, [e for s in series.values() for e in research_cases(reactions(s, rule))])
    print("Corrected rule")
    final, rows = [], {}
    for label, pick in (("research cases", research_cases), ("screen alerts", screen_alerts)):
        got = [(s, e) for s in series.values() for e in pick(reactions(s, CORRECTED))]
        rows[label] = {(id(s), e["t"], e["side"]) for s, e in got}
        high = label == "screen alerts"
        show(f"  {label}, all", [e for _, e in got], high)
        kept = [(s, e) for s, e in got if ended(e)]
        show(f"  {label}, five days end by 2025-12-31", [e for _, e in kept], high)
        kept = [(s, e) for s, e in kept if complete(s, e)]
        show(f"  {label}, and no candle missing in the five days", [e for _, e in kept], high)
        final = final or kept
    high = {(id(s), e["t"], e["side"]) for s in series.values() for e in research_cases(reactions(s, CORRECTED)) if e["high"]}
    print(f"High-volume cases in both lists {len(high & rows['screen alerts'])}, alerts not in the comparison "
          f"{len(rows['screen alerts'] - high)}, in the comparison but silenced on screen {len(high - rows['screen alerts'])}")
    d = [e["distance"] for _, e in final]
    print(f"Distance terciles of the {len(d)} development cases: {np.quantile(d, 1 / 3):.3f} and {np.quantile(d, 2 / 3):.3f} ATR; bands fixed at {BANDS}")
    for side in ("alcista", "bajista"):
        table = np.array([[sum(e["side"] == side and e["high"] == h and band_of(e["distance"]) == b for _, e in final)
                           for h in (True, False)] for b in range(3)])
        w = table[:, 0] / table[:, 0].sum()
        se = np.sqrt((w ** 2 * 0.25 * (1 / table).sum(1)).sum())
        print(f"{side}: near, middle, far (high/ordinary) " + ", ".join(f"{a}/{b}" for a, b in table)
              + f"; detectable difference if cases were independent about {(2.2414 + 0.8416) * se * 100:.0f} points")


if __name__ == "__main__":
    ok, data, found = illustrated()
    ok = all([ok, touch_checks(), spacing_checks(), comparison_checks()])
    print("all checks passed" if ok else "SOME CHECKS FAILED")
    if "--counts" in sys.argv:
        counts()
    if "--visual" in sys.argv and ok:
        from diagnostic_d2_visual import write
        write(data, found)
    sys.exit(not ok)
