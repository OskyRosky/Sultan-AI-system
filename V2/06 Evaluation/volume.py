"""V2.4: high against ordinary volume. Rule 1.0, sections 4 and 5; the estimand of E-6, and the shares of E-4.

Pure: numbers in, numbers out. It never reads a price. Checked against `compare()` of the frozen reference.
"""
import math

import numpy as np

EDGES, BANDS = (0.70, 1.00), ("near", "middle", "far")                # ATR
MIN_CELL, DRAWS, SEED, MAX_LOST = 10, 10_000, 20261226, 0.05
TAIL = 0.05 / 4 / 2
INTEREST = 10                                                         # points
ENOUGH, ENOUGH_MONTHS, Z95 = 30, 12, 1.959963984540054


def band(distance):
    """0 near, 1 middle, 2 far. A value on a limit goes to the farther one."""
    return np.searchsorted(EDGES, distance, side="right")


def merge(cells):
    """[[bands], ...] after joining the short ones, or None if only one is left. cells[band] = (high, ordinary)."""
    groups = [[b] for b in range(len(cells))]
    size = lambda g: [sum(cells[b][v] for b in g) for v in (0, 1)]  # noqa: E731
    while len(groups) > 1:
        short = next((i for i, g in enumerate(groups) if min(size(g)) < MIN_CELL), None)
        if short is None:
            return groups
        beside = [j for j in (short - 1, short + 1) if 0 <= j < len(groups)]
        other = min(beside, key=lambda j: (sum(size(groups[j])), j))   # the one with fewer cases; ties go to the nearer band
        i, j = sorted((short, other))
        groups[i:j + 1] = [groups[i] + groups[j]]
    return None


class Design:
    """What is known of the cases without any outcome: month, volume and distance."""

    def __init__(self, month, high, distance):
        self.month, self.high = np.asarray(month, int), np.asarray(high, bool)
        self.distance = np.asarray(distance, float)
        if not len(self.month) == len(self.high) == len(self.distance):
            raise ValueError("columns of different length")
        self.band = band(self.distance)
        self.cells = [(int((self.high & (self.band == b)).sum()), int((~self.high & (self.band == b)).sum())) for b in range(len(BANDS))]
        self.groups = merge(self.cells)
        self.months = int(self.month.max() - self.month.min() + 1) if len(self.month) else 0
        if self.groups:
            where = np.empty(len(BANDS), int)
            for g, bands in enumerate(self.groups):
                where[bands] = g
            self.group = where[self.band]
            high_in = np.array([sum(self.cells[b][0] for b in g) for g in self.groups])
            self.weights = high_in / high_in.sum()

    def gap(self, value):
        """The estimate of the rule on any value of each case, in points. With hits, the estimate; with expected shares, the estimand T."""
        value = np.asarray(value, float)
        out = 0.0
        for g, w in enumerate(self.weights):
            inside = self.group == g
            out = out + w * (value[inside & self.high].mean(0) - value[inside & ~self.high].mean(0))
        return 100 * out

    def draws(self):
        """(times that each month is taken in each draw)."""
        rng = np.random.default_rng(SEED)
        taken = rng.integers(0, self.months, size=(DRAWS, self.months))
        times = np.zeros((DRAWS, self.months))
        np.add.at(times, (np.arange(DRAWS)[:, None], taken), 1)
        return times

    def interval(self, hits):
        """(low, high, share of draws lost) for one column of hits, or for many at once."""
        hits = np.asarray(hits, float)
        one = hits.ndim == 1
        hits = hits.reshape(len(hits), -1)
        cell, cells, m = self.group * 2 + ~self.high, 2 * len(self.groups), self.month - self.month.min()
        n, y = np.zeros((self.months, cells)), np.zeros((self.months, cells, hits.shape[1]))
        np.add.at(n, (m, cell), 1)
        np.add.at(y, (m, cell), hits)
        times = self.draws()
        total = times @ n
        kept = (total > 0).all(1)
        lost = (~kept).mean()                                        # counted, not subtracted: 500 of 10,000 has to be 5% exactly
        if lost > MAX_LOST:
            return None, None, float(lost)
        good = (times[kept] @ y.reshape(self.months, -1)).reshape(kept.sum(), cells, -1) / total[kept][:, :, None]
        gaps = 100 * np.einsum("g,dgs->ds", self.weights, good[:, ::2] - good[:, 1::2])
        low, high = np.quantile(gaps, [TAIL, 1 - TAIL], axis=0)
        return (float(low[0]), float(high[0]), float(lost)) if one else (low, high, float(lost))


def verdict(estimate, low, high):
    if estimate >= INTEREST and low > 0:
        return "favorable"
    return "unfavorable" if high < INTEREST else "inconclusive"


def compare(month, high, distance, hit):
    """One of the four comparisons, whole."""
    d = Design(month, high, distance)
    out = dict(cases_high=int(d.high.sum()), cases_ordinary=int((~d.high).sum()), cells={b: list(c) for b, c in zip(BANDS, d.cells)}, bands=None, weights=None, estimate=None, low=None, high=None, lost_draws=None,
               distance_left=None, mean_distance=None)
    if d.groups is None:
        return out | dict(verdict="inconclusive", reason="too few cases to compare at a similar distance")
    hit = np.asarray(hit, float)
    out |= dict(bands=[[BANDS[b] for b in g] for g in d.groups], weights=d.weights.tolist(), estimate=float(d.gap(hit)), distance_left=left(d, hit),
                mean_distance=[[float(d.distance[(d.group == g) & v].mean()) for v in (d.high, ~d.high)] for g in range(len(d.groups))])
    low, up, lost = d.interval(hit)
    out["lost_draws"] = lost
    if low is None:
        return out | dict(verdict="inconclusive", reason="too many draws without cases in some band")
    v = verdict(out["estimate"], low, up)
    return out | dict(low=low, high=up, verdict=v, reason="the interval is too wide to say more" if v == "inconclusive" else "")


def left(d, hit):
    """C of E-6 with the shares of ordinary volume in each original band: the part of the estimate that is distance and not volume.
    0 if no band was merged. None if some band has high volume and no ordinary case to know its share."""
    if all(len(g) == 1 for g in d.groups):
        return 0.0
    share = np.zeros(len(BANDS))
    for b, (h, o) in enumerate(d.cells):
        if o:
            share[b] = hit[(d.band == b) & ~d.high].mean()
        elif h:
            return None
    return float(d.gap(share[d.band]))


def wilson(n, k):
    p, z = k / n, Z95
    middle, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, middle - half), min(1.0, middle + half)


def shares(month, results):
    """How many hit, missed and did neither, with the wider side of two 95% intervals. `enough` is the minimum of E-4; whoever tells a person
    about similar signals has to look at it. A description gives its counts however few they are."""
    month, results = np.asarray(month, int), np.asarray(results)
    if set(results.tolist()) - {"hit", "miss", "unresolved"}:
        raise ValueError("only complete cases have a share")
    n, months = len(month), len(set(month.tolist()))
    out = dict(cases=n, months=months, enough=n >= ENOUGH and months >= ENOUGH_MONTHS)
    out |= {k: None for k in ("hit", "miss", "unresolved")}
    if not n:
        return out
    m = month - month.min()
    span = int(m.max()) + 1
    taken = np.random.default_rng(SEED).integers(0, span, size=(DRAWS, span))
    total = np.bincount(m, minlength=span)[taken].sum(1)
    for k in ("hit", "miss", "unresolved"):
        good = np.bincount(m[results == k], minlength=span)[taken].sum(1)
        a, b = np.quantile(good[total > 0] / total[total > 0], [0.025, 0.975])
        w = wilson(n, int((results == k).sum()))
        out[k] = dict(count=int((results == k).sum()), share=float((results == k).mean()), low=float(min(a, w[0])), high=float(max(b, w[1])))
    return out


def conclusion(verdict, label):
    """What can be concluded. With a label of E-6 the verdict of the rule stays written, and supports nothing."""
    return "none" if label else verdict


def reading(development, reserve):
    """E-3: what is said of 2026. `development`: its conclusion, and not only its verdict. It never changes it."""
    if development != "favorable":
        return "described"
    if reserve is None:
        return "not assessable"
    return "same direction" if reserve > 0 else "not consistent"
