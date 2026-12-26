"""D2 signal rules: current versus proposed, checked on synthetic candles.

Diagnostic and illustration only, not product code. It reads candle data and
never computes what happened after a real trigger. Needs pandas, pyarrow, numpy.

  python3 diagnostic_d2_signal_rules.py            check the illustrated examples
  python3 diagnostic_d2_signal_rules.py --counts   also count BTC and ETH triggers
  python3 diagnostic_d2_signal_rules.py --visual   also write the HTML visual
"""
import sys
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CONFIRM, LOOKBACK, WINDOW, VOLUME = 3, 120, 30, 1.5   # candles, candles, candles, times
CUTOFF = pd.Timestamp("2026-01-01", tz="UTC")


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
    if rule == "current" or (abs(dh) <= atr and abs(dl) <= atr):
        return "lateral"
    return "indeterminada"


def zones(s, side, pivots, t, rule):
    """Zones known before candle t opens, most recent reference first."""
    up, atr = side == "alcista", s.atr[t - 1]
    price, width = (s.l if up else s.h), 0.5 * atr
    recent = [i for i in pivots[-60:] if i >= t - LOOKBACK]
    out = []
    for ref in reversed(recent):
        group = [i for i in recent if abs(price[i] - price[ref]) <= width / 2]
        if len(group) < 2:
            continue
        lo, hi = min(price[i] for i in group), max(price[i] for i in group)
        if hi - lo < width:
            mid = (hi + lo) / 2
            lo, hi = mid - width / 2, mid + width / 2
        episodes = [[group[0]]]
        for a, b in zip(group, group[1:]):
            between = s.c[a:b + 1]
            left = between.max() >= hi + atr if up else between.min() <= lo - atr
            episodes.append([b]) if left else episodes[-1].append(b)
        if rule == "proposed" and len(episodes) < 2:
            continue
        out.append({"ref": ref, "group": group, "episodes": episodes, "lo": lo, "hi": hi})
    if rule == "proposed" and out:      # one zone, fixed before the candle opens
        gap = lambda z: max(z["lo"] - s.c[t - 1], s.c[t - 1] - z["hi"], 0)
        out = [min(out, key=gap)]       # nearest; ties keep the most recent
    return out


def triggers(s, rule):
    found, last = [], {"alcista": -10**9, "bajista": -10**9}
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
            if state in ("indeterminada", "baja" if up else "alza") or t - last[side] < WINDOW:
                continue
            for z in zones(s, side, pivots, t, rule):
                hit = (s.l[t] <= z["hi"] < s.c[t] and s.c[t - 1] >= z["lo"]) if up else (
                    s.h[t] >= z["lo"] > s.c[t] and s.c[t - 1] <= z["hi"])
                if hit:
                    stop = z["lo"] if up else z["hi"]
                    found.append({"t": t, "side": side, "state": state, **z, "stop": stop,
                                  "target": 2 * s.c[t] - stop, "ratio": s.v[t] / s.mean20[t],
                                  "distance": abs(s.c[t] - stop) / s.atr[t - 1],
                                  "distance_pct": abs(s.c[t] - stop) / s.c[t] * 100})
                    last[side] = t
                    break
    return found


# ---------------------------------------------------------------- synthetic data
SIGNAL, FIRST = 195, 150


def synthetic(ratio, mirror=False, twin=False, after="hit"):
    """Synthetic 4h candles. `twin` replaces two separate lows by adjacent equal lows."""
    rng = np.random.default_rng(7)
    knots = [(0, 57200), (20, 56100), (45, 58300), (70, 56600), (95, 58800), (120, 56900),
             (140, 55200), (150, 50900), (156, 48620), (165, 51600), (175, 48480), (185, 51750),
             (194, 48800)]
    x, y = zip(*knots)
    c = np.interp(np.arange(SIGNAL), x, y) + rng.normal(0, 110, SIGNAL)
    c[[156, 165, 175, 185, 194]] = [48620, 51600, 48480, 51750, 48800]
    tail = {"hit": [48980, 49160, 49050, 49420, 49700, 50060, 50180, 50010, 50240, 50390],
            "miss": [48820, 48960, 48700, 48510, 48330, 48120, 47700, 47520, 47600, 47380]}[after]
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
    v = 1000 + rng.uniform(-150, 150, n)
    v[SIGNAL] = ratio * v[SIGNAL - 20:SIGNAL].mean()
    if mirror:
        o, c, h, l = 100000 - o, 100000 - c, 100000 - l, 100000 - h
    h, l = np.maximum.reduce([h, o, c]), np.minimum.reduce([l, o, c])
    d = pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=v)).round(2)
    d["timestamp"] = pd.date_range("2024-02-07 00:00", periods=n, freq="4h", tz="UTC")
    return Series(d)


def check(name, ok):
    print("PASS" if ok else "FAIL", "|", name)
    return ok


def examples():
    data = {"bull": synthetic(1.8), "bear": synthetic(1.7, mirror=True, after="miss"),
            "plain": synthetic(1.1)}
    good, found = True, {}
    for key, s in data.items():
        side = "bajista" if key == "bear" else "alcista"
        both = []
        for rule in ("current", "proposed"):
            hits = [x for x in triggers(s, rule) if x["side"] == side and x["t"] >= FIRST]
            both.append(hits)
            good &= check(f"{key}: {rule} rule triggers once, at the marked candle",
                          [x["t"] for x in hits] == [SIGNAL])
        if not all(both):
            return False, data, found
        x, y = both[0][0], both[1][0]
        found[key] = y
        good &= check(f"{key}: both rules give the same zone, two separate touches",
                      (x["lo"], x["hi"]) == (y["lo"], y["hi"]) and len(y["group"]) == len(y["episodes"]) == 2)
        good &= check(f"{key}: condition is lateral under both", x["state"] == y["state"] == "lateral")
        good &= check(f"{key}: volume {'high' if key != 'plain' else 'ordinary'} ({y['ratio']:.2f}x)",
                      (y["ratio"] >= VOLUME) == (key != "plain"))
        known = Series(s.d.iloc[:SIGNAL + 1])
        again = [z for z in triggers(known, "proposed") if z["t"] == SIGNAL and z["side"] == side]
        good &= check(f"{key}: same result with every later candle removed",
                      bool(again) and (again[0]["lo"], again[0]["hi"]) == (y["lo"], y["hi"]))
        lows = s.lows if side == "alcista" else s.highs
        good &= check(f"{key}: only one zone qualifies before the candle opens",
                      len({(round(z['lo'], 6), round(z['hi'], 6)) for z in zones(
                          s, side, [i for i in lows if i + CONFIRM < SIGNAL], SIGNAL, "current")}) == 1)
    good &= check("bull and plain differ only in signal-candle volume",
                  (data["bull"].d.drop(columns="volume") == data["plain"].d.drop(columns="volume")).all().all()
                  and list(np.flatnonzero(data["bull"].v != data["plain"].v)) == [SIGNAL])
    twin = synthetic(1.8, twin=True)
    pair = [i for i in twin.lows if i in (175, 176)]
    now = [x for x in triggers(twin, "current") if x["t"] == SIGNAL and x["side"] == "alcista"]
    new = [x for x in triggers(twin, "proposed") if x["t"] == SIGNAL and x["side"] == "alcista"]
    good &= check("two adjacent equal lows: both are pivots and the current rule counts them", pair == [175, 176] and bool(now))
    good &= check("two adjacent equal lows: the proposed rule does not", not new)
    # Worked example in the D2 paper: ATR 1,000, zone 500 tall, radius 250.
    def zone_of(*prices):
        fake = SimpleNamespace(l=np.array(prices, float), h=None, c=np.full(len(prices), 60000.0),
                               atr=np.full(len(prices), 1000.0))
        return {(z["lo"], z["hi"]) for z in zones(fake, "alcista", list(range(len(prices))), len(prices), "current")}
    good &= check("lows 48,000 and 48,200 give the zone 47,850-48,350", zone_of(48000, 48200) == {(47850, 48350)})
    good &= check("lows 48,000 and 48,400 give no zone", not zone_of(48000, 48400))
    good &= check("adding 48,200 between them gives 47,950-48,450", (47950, 48450) in zone_of(48000, 48200, 48400))
    return good, data, found


def counts():
    root = HERE.parents[1] / "data/curated/ohlcv"
    total = {}
    for symbol in ("BTCUSDT", "ETHUSDT"):
        d = pd.concat([pd.read_parquet(f, columns=["timestamp", "open", "high", "low", "close", "volume"])
                       for f in (root / symbol / "4h").glob("*.parquet")])
        d = d.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
        s = Series(d[d.timestamp < CUTOFF])
        for rule in ("current", "proposed"):
            for x in triggers(s, rule):
                closes = s.d.timestamp[x["t"]] + timedelta(hours=4 * (WINDOW + 1))
                total.setdefault((rule, x["side"], x["ratio"] >= VOLUME), []).append(
                    (closes <= CUTOFF, x["distance"], x["distance_pct"]))
    print("\nrule      side     volume    triggers  window ends in 2025  median distance (ATR)  (%)")
    for (rule, side, high), rows in sorted(total.items()):
        a = np.array(rows, float)
        print(f"{rule:9} {side:8} {'high' if high else 'ordinary':9} {len(a):8} {int(a[:, 0].sum()):20}"
              f" {np.median(a[:, 1]):22.2f} {np.median(a[:, 2]):5.2f}")


if __name__ == "__main__":
    ok, data, found = examples()
    if "--counts" in sys.argv:
        counts()
    if "--visual" in sys.argv and ok:
        from diagnostic_d2_visual import write
        write(data, found)
    sys.exit(not ok)
