"""V2.4, before anything is built: how rule 1.0 behaves when the truth is known. **Every outcome here is invented.**

  python3 -B "V2/99 History/diagnostic_v2_4_method.py"        two to three minutes; run diagnostic_v2_4_cases.py first

Planning evidence for V2_4_EVALUATION.md, not product code. It takes from the real cases only their month, candle, band and volume, draws
invented hits, and counts how often the interval contains the figure that the estimate aims at, and which verdict comes out. Writes V2_4_METHOD.md.

Two figures that are not the same when bands are merged (finding R13-01 of ChatGPT):
  effect    what high volume adds to the share of hits of each case, at equal original band;
  estimand  what the calculation of the rule aims at: the expected value of its estimate, with its merged bands and its weights.
Everything is measured against the estimand. Their difference, the confounding left by merging, is reported apart.
"""
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import diagnostic_d2_signal_rules as R  # noqa: E402
from diagnostic_v2_4_cases import ASSETS, LIST, SIDES, TF, series, table  # noqa: E402

CHUNK, BASE = 100, 20270101
SHARE = {"near": 0.50, "middle": 0.45, "far": 0.40}      # invented share of hits with ordinary volume
EFFECTS = (0, 5, 10, 15, 20, 30)                         # invented estimand, in points
SETS = {e: 6000 if e in (0, 10) else 1000 for e in EFFECTS}      # more histories where the rates of error are judged
LINKS = {"independent": (0.0, 0.0), "linked": (0.05, 0.30), "strongly linked": (0.15, 0.50)}   # part of the luck shared by a month, and by the assets of one candle
KINDS = [(tf, s) for tf in ("4h", "1d") for s in ("bullish", "bearish")]
BAND = ("near", "middle", "far")
SPLIT = 1.50                                             # ATR: proposed limit of the check of decision E-7. A round figure, chosen on the distances and without outcomes
MIDDLE = (0.5, 0.8, 1.2)                                 # a distance inside each band


def design(period, tf, side):
    d = pd.read_csv(LIST).query("period == @period and timeframe == @tf and side == @side and group == 'primary' and window == 'closed' and candles == 'complete'")
    t = pd.to_datetime(d.opens_utc)
    month = (t.dt.year * 12 + t.dt.month).to_numpy()
    b = d.band.map(BAND.index).to_numpy()
    high = (d.volume == "high").to_numpy()
    groups = R.merge_bands([[int(((b == k) & (high == h)).sum()) for h in (True, False)] for k in range(3)])
    where = {k: g for g, (bands, _) in enumerate(groups) for k in bands} if groups else None
    return dict(month=month - month.min(), candle=pd.factorize(t)[0], band=b, high=high, months=int(month.max() - month.min() + 1), groups=groups, where=where)


def shares(x, effect):
    """Expected share of hits of each case, when high volume adds `effect` points at equal original band."""
    return np.array([SHARE[k] for k in BAND])[x["band"]] + x["high"] * effect / 100


def gap_of(x, value):
    """The estimate of the rule on any value of each case: hits give the estimate, and expected shares the estimand, exactly.

    estimand = sum over merged bands g of w_g x (mean of the shares of the high cases of g - mean of those of the ordinary ones)."""
    total, out = x["high"].sum(), 0
    for bands, _ in x["groups"]:
        inside = np.isin(x["band"], bands)
        a, b = inside & x["high"], inside & ~x["high"]
        out = out + a.sum() / total * (value[a].mean(0) - value[b].mean(0))
    return 100 * out


def mixing(x):
    """(confounding with the invented shares, the same for each 10 points by which `near` exceeds `middle`), in points. Exact, without simulation."""
    near = np.where(x["band"] == 0, 0.10, 0.0)
    return float(gap_of(x, shares(x, 0))), float(gap_of(x, near))


def distances(asset):
    """Distance in ATR of each case, known when its candle closes. Nothing after it is used."""
    pair, _ = asset
    return {(pair, tf, SIDES[e["side"]], f"{e['time']:%Y-%m-%d %H:%M}"): e["distance"] for tf in TF for e in R.research_cases(R.reactions(R.Series(series(pair, tf)), R.CORRECTED))}


def invent(x, estimand, link, rng, sets):
    """Hits of `sets` invented histories: one column each. `link` says how much luck they share. The effect is the one that gives that estimand."""
    from_month, from_candle = LINKS[link]
    share = shares(x, estimand - mixing(x)[0])
    assert np.isclose(gap_of(x, share), estimand) and 0 < share.min() and share.max() < 1
    n = len(share)
    luck = (np.sqrt(from_month) * rng.standard_normal((x["months"], sets))[x["month"]] + np.sqrt(from_candle) * rng.standard_normal((x["candle"].max() + 1, sets))[x["candle"]]
            + np.sqrt(1 - from_month - from_candle) * rng.standard_normal((n, sets)))
    normal = NormalDist()
    cut = np.array([normal.inv_cdf(p) for p in share])
    return luck < cut[:, None]


def judge(x, hits):
    """The calculation of `compare`, for many invented histories at once. Compared with it below."""
    cell = np.array([x["where"][b] for b in x["band"]]) * 2 + ~x["high"]
    cells = 2 * len(x["groups"])
    n = np.zeros((x["months"], cells))
    np.add.at(n, (x["month"], cell), 1)
    y = np.zeros((x["months"], cells, hits.shape[1]))
    np.add.at(y, (x["month"], cell), hits)
    weight = n.sum(0)[::2] / n.sum(0)[::2].sum()
    gap = lambda total, good: 100 * np.einsum("g,...gs->...s", weight, (good / total[..., None])[..., ::2, :] - (good / total[..., None])[..., 1::2, :])  # noqa: E731
    estimate = gap(n.sum(0), y.sum(0))
    draws = np.random.default_rng(R.SEED).integers(0, x["months"], size=(R.RESAMPLES, x["months"]))
    times = np.zeros((R.RESAMPLES, x["months"]))
    np.add.at(times, (np.arange(R.RESAMPLES)[:, None], draws), 1)
    total = times @ n
    full = (total > 0).all(1)
    if 1 - full.mean() > R.MAX_LOST:
        return estimate, None, None
    good = (times[full] @ y.reshape(x["months"], -1)).reshape(full.sum(), cells, -1)
    low, high = np.quantile(gap(total[full], good), [R.TAIL, 1 - R.TAIL], axis=0)
    return estimate, low, high


def work(job):
    period, k, effect, link, chunk = job
    x = design(period, *KINDS[k])
    if not x["groups"]:
        return job, None
    rng = np.random.default_rng([BASE, period == "2026", k, effect, list(LINKS).index(link), chunk])
    hits = invent(x, effect, link, rng, CHUNK)
    if period == "2026":
        return job, np.array([(gap_of(x, hits) > 0).sum()])
    e, low, high = judge(x, hits)
    same = 0
    if chunk == 0:                      # the first invented history of each job, with the frozen reference
        r = R.compare([(m, h, MIDDLE[b], y) for m, h, b, y in zip(x["month"], x["high"], x["band"], hits[:, 0])], x["months"])
        same = int((r.get("low") is None) == (low is None) and np.isclose(r["estimate"], e[0]) and (low is None or np.allclose([r["low"], r["high"]], [low[0], high[0]])))
    if low is None:
        return job, np.array([0, 0, 0, 0, CHUNK, same, e.sum()])
    favorable, unfavorable = (e >= 10) & (low > 0), high < 10
    return job, np.array([((low <= effect) & (effect <= high)).sum(), favorable.sum(), unfavorable.sum(), (low > 0).sum(), 0, same, e.sum()])


def main():
    jobs = [(p, k, e, link, c) for p in ("development", "2026") for k in range(4) for e in EFFECTS for link in LINKS for c in range(SETS[e] // CHUNK)]
    done, far = {}, {}
    with Pool() as pool:
        for part in pool.map(distances, ASSETS, chunksize=1):
            far.update(part)
        for (p, k, e, link, c), r in pool.imap(work, jobs, chunksize=4):          # in order, so that the sums give the same bytes
            if r is not None:
                done[p, k, e, link] = done.get((p, k, e, link), 0) + r
    pct = lambda v, e: f"{100 * v / SETS[e]:.1f}"  # noqa: E731
    names = ["4h bullish", "4h bearish", "1D bullish", "1D bearish"]
    dev = {key[1:]: v for key, v in done.items() if key[0] == "development"}
    assert not any(v[4] for v in dev.values())
    cells = [(e, link) for link in LINKS for e in EFFECTS]
    rows = lambda i: [[f"{e} points, {link}", *(pct(dev[k, e, link][i], e) for k in range(4))] for e, link in cells]  # noqa: E731
    span = lambda i, es: (lambda v: f"{min(v):.1f}% to {max(v):.1f}%")([100 * dev[k, e, link][i] / SETS[e] for k in range(4) for e, link in cells if e in es])  # noqa: E731
    same = int(sum(v[5] for v in dev.values()))
    off = max(abs(dev[k, e, link][6] / SETS[e] - e) for k in range(4) for e, link in cells)
    mixed, inside = [], []
    cases = pd.read_csv(LIST).query("period == 'development' and group == 'primary' and candles == 'complete'")
    cases = cases.assign(distance=[far[k] for k in zip(cases.asset, cases.timeframe, cases.side, cases.opens_utc)])
    split = []
    for k, (tf, side) in enumerate(KINDS):
        d = cases[(cases.timeframe == tf) & (cases.side == side)]
        for name, part in ((f"far, below {SPLIT:.2f}", d[(d.band == "far") & (d.distance < SPLIT)]), (f"far, {SPLIT:.2f} or more", d[d.distance >= SPLIT])):
            m, n = part.groupby("volume").distance.mean(), part.volume.value_counts()
            split.append([names[k], name, f"{n['high']} / {n['ordinary']}", f"{m['high']:.2f}", f"{m['ordinary']:.2f}", f"{m['high'] - m['ordinary']:+.2f}"])
        for bands, _ in design("development", tf, side)["groups"]:
            m = d[d.band.isin([BAND[b] for b in bands])].groupby("volume").distance.mean()
            inside.append([names[k], "+".join(BAND[b] for b in bands), f"{m['high']:.2f}", f"{m['ordinary']:.2f}", f"{m['high'] - m['ordinary']:+.2f}"])
    for period in ("development", "2026"):
        for k in range(4):
            x = design(period, *KINDS[k])
            if not x["groups"]:
                mixed.append([f"{period}, {names[k]}", "one band: no estimate", "—", "—"])
                continue
            here, each = mixing(x)
            mixed.append([f"{period}, {names[k]}", " / ".join("+".join(BAND[b] for b in g[0]) for g in x["groups"]), f"{round(here, 6) + 0:.6f}", f"{round(each, 2) + 0:.2f}"])
    (HERE / "V2_4_METHOD.md").write_text(f"""# V2.4 — How rule 1.0 behaves when the truth is known

Generated by `diagnostic_v2_4_method.py`. **Every hit here is invented. Nothing here is a result of the signals.** From the real primary cases it takes only month, candle,
band and volume; it never reads a price.

## 1. What is the true figure

Two figures, that are equal only when no band is merged:

| | Definition |
| --- | --- |
| **Effect**, `d` | Points that high volume adds to the share of hits of a case, at equal original band |
| **Estimand**, `T` | What the calculation of the rule aims at: the expected value of its estimate, with its merged bands and its weights |

`T = 100 x sum over merged bands g of w_g x ( mean of p_i over the high cases of g - mean of p_i over the ordinary cases of g )`

`p_i` is the expected share of hits of the case, and `w_g` the part of the high-volume cases that is in `g`. With `p_i = q_b + d` for high volume and `q_b` for ordinary, in the original band `b`:

`T = d + C`, with `C = 100 x sum over g of w_g x sum over b in g of (a_gb - o_gb) x q_b`

`a_gb` and `o_gb` are the parts of the high and of the ordinary cases of `g` that come from `b`. **`C` is the confounding left by merging:** if near and middle are put together, high volume has fewer
near cases, and near ones do not hit as often as middle ones, part of the difference is distance and not volume. `C` is exact, without simulation:

{table(["Comparison", "Bands", "C with the invented shares, points", "C for each 10 points of near above middle"], mixed)}

- The first column of figures is what ChatGPT found in round 13. The previous version compared with `d` and called it the truth.
- **More cases do not remove `C`.** It is not an error of the interval: the interval is about `T`.
- With real data `q_b` is not known until the evaluation. The last column gives its size for any difference: with 30 points between near and middle, three times that figure.
- **It is only a part.** Inside a band, high-volume cases may also be farther than ordinary ones. This can be seen without any outcome, in the mean distance to the invalidation, in ATR:

{table(["Development", "Band after merging", "High", "Ordinary", "Difference"], inside)}

Target and invalidation are at that same distance, so a farther case needs a larger move to reach either. How much that changes the share of hits is not known before the evaluation. **The rule limits the effect of distance; it does not remove it.**

The difference is in the cases of {SPLIT:.2f} ATR or more. Below it both volumes are alike, and that is the group of the check proposed in decision E-7:

{table(["Development", "Part", "Cases, high / ordinary", "High", "Ordinary", "Difference"], split)}

## 2. How it was simulated

- {SETS[0]:,} invented histories for each cell of 0 and 10 points, and {SETS[5]:,} for the others; seeds from {BASE}. Invented share of hits with ordinary volume: near 50%, middle 45%, far 40%.
- **Each row fixes the estimand `T`.** The effect given to the cases is `d = T - C`, so that "0 points" is a zero of what the interval estimates.
- *Independent*: each case has its own luck. *Linked*: 30% of the luck is shared by the assets that signal in the same candle, and 5% by the month. *Strongly linked*: 50% and 15%.
- Error of the simulation: with {SETS[0]:,} histories, a true 98.75% is seen between 98.5% and 99.0%, 19 times out of 20; with {SETS[5]:,}, between 98.1% and 99.4%.
- **Not tested:** an effect that changes from one year, asset or band to another. `T` would still exist, as an average with the weights of the rule, and `d` would not be one figure.
- Same estimate and interval as `compare()` of the frozen reference in {same} of {len(dev)} histories compared, one for each cell.
- The estimate has no bias about `T`, because it is a weighted sum of hits. In the simulation its mean is within {off:.2f} points of `T` in every cell, which is error of simulation.

## 3. Coverage: how often the interval contains `T`, % (declared: 98.75)

From {span(0, EFFECTS)}; in the cells with {SETS[0]:,} histories, from {span(0, (0, 10))}.

{table(["T", *names], rows(0))}

## 4. "Favorable", %

With `T` = 0 it is the rate of false favorables: {span(1, (0,))}. With 15 or more it is the power. **With 5 it is not a false sign, but it is below the 10 points of interest.**

{table(["T", *names], rows(1))}

## 5. "Unfavorable", %

With `T` of 10 points or more it is an error: {span(2, (10, 15, 20, 30))}.

{table(["T", *names], rows(2))}

What is missing to 100% between tables 4 and 5 is "inconclusive".

## 6. 2026: how often its estimate comes out above 0, %

With the cases closed at the snapshot. 1D has no estimate: its bands merge into one.

{table(["T", *names], [[f"{e} points, {link}", *(pct(done["2026", k, e, link][0], e) if ("2026", k, e, link) in done else "none" for k in range(4))] for e, link in cells])}

**With `T` = 0, half of the times it is above 0.** That is why "consistent" is not a confirmation.
""")
    print((HERE / "V2_4_METHOD.md").read_text())


if __name__ == "__main__":
    main()
