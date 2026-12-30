"""V2.4, decision E-6: is the method what it says? Every hit is invented; from the real cases it takes month, candle, volume and distance.

Four questions, each with its limit fixed before: the same calculation as the reference, the right figure to compare with, how often the
interval contains it, and how often the verdict is wrong. Nothing here reads a price.
"""
import ast
import hashlib
from pathlib import Path
from statistics import NormalDist

import numpy as np

import volume as V
from analysis import KINDS, month, name, of

HISTORIES, CHUNK, SEED = 10_000, 250, 20270202
SHARE = (0.50, 0.45, 0.40)                                           # invented share of hits of ordinary volume: near, middle, far
AIMS = (0, 5, 10, 15, 20, 30)                                        # estimand T, in points
LUCK = {"independent": (0.0, 0.0), "linked": (0.05, 0.30), "strongly linked": (0.15, 0.50)}      # part shared by a month, and by the assets of a candle
COVERAGE, ERROR, POWER = 0.975, 0.0125, 0.80
MIXED = {"1d bullish": -0.530118, "1d bearish": -0.304008, "4h bullish": 0.0, "4h bearish": 0.0}      # C on development, as ChatGPT calculated it


def method(folder=None):
    """What this test proves: the syntax of the calculation, without comments. If it does not change, the test does not have to be repeated."""
    folder, out = Path(folder or Path(__file__).parent), []
    wanted = {"volume.py": ("EDGES", "MIN_CELL", "TAIL", "INTEREST", "band", "merge", "Design", "verdict", "compare"), "analysis.py": ("KINDS", "name", "month", "of"),
              "synthetic.py": ("HISTORIES", "SHARE", "AIMS", "LUCK", "COVERAGE", "MIXED", "structure", "mixing", "expected_shares", "invent", "cell", "right_reference", "same_as", "judge")}
    for file, names in wanted.items():
        found = {}
        for node in ast.parse((folder / file).read_text(encoding="utf-8")).body:
            targets = [node.name] if hasattr(node, "name") else [x.id for t in getattr(node, "targets", []) for x in ([t] if isinstance(t, ast.Name) else getattr(t, "elts", []))]
            for n in targets:
                found[n] = ast.dump(node)
        out += [f"{file} {n} {found[n]}" for n in names]
    return hashlib.sha256("\n".join(out).encode()).hexdigest()


def structure(rows, tf, side):
    x = of(rows, tf, side)
    d = V.Design([month(c) for c in x], [c["volume"] == "high" for c in x], [c["distance"] for c in x])
    _, d.candle = np.unique([c["opens"].timestamp() for c in x], return_inverse=True)
    return d


def mixing(d):
    """C by its formula: points of the estimate that come from joining bands, with the invented shares."""
    total, out = 0.0, d.cells
    for g, w in zip(d.groups, d.weights):
        high, ordinary = (sum(out[b][v] for b in g) for v in (0, 1))
        total += w * sum((out[b][0] / high - out[b][1] / ordinary) * SHARE[b] for b in g)
    return 100 * total


def expected_shares(d, effect):
    return np.array(SHARE)[d.band] + d.high * effect / 100


def invent(d, aim, luck, rng, n):
    """(hits of n histories, one for each column). The effect is the one that gives that estimand: d = T - C."""
    share = expected_shares(d, aim - mixing(d))
    of_month, of_candle = LUCK[luck]
    m = d.month - d.month.min()
    x = (np.sqrt(of_month) * rng.standard_normal((d.months, n))[m] + np.sqrt(of_candle) * rng.standard_normal((d.candle.max() + 1, n))[d.candle] + np.sqrt(1 - of_month - of_candle) * rng.standard_normal((len(share), n)))
    normal = NormalDist()
    return x < np.array([normal.inv_cdf(p) for p in share])[:, None]


def cell(rows, kind, aim, luck, histories=HISTORIES):
    """How many of the invented histories contain T, and which verdict they give."""
    d, k = structure(rows, *KINDS[kind]), dict(contains=0, favorable=0, unfavorable=0, histories=0)
    times = d.draws()
    d.draws = lambda: times                                          # the same draws for all, as the rule says
    for chunk in range(histories // CHUNK):
        hits = invent(d, aim, luck, np.random.default_rng([SEED, kind, aim, list(LUCK).index(luck), chunk]), CHUNK)
        low, high, _ = d.interval(hits)
        verdicts = [V.verdict(*x) for x in zip(d.gap(hits), low, high)]
        k["contains"] += int(((low <= aim) & (aim <= high)).sum())
        k["favorable"] += verdicts.count("favorable")
        k["unfavorable"] += verdicts.count("unfavorable")
        k["histories"] += CHUNK
    return dict(comparison=name(*KINDS[kind]), aim=aim, luck=luck) | k


def right_reference(rows):
    """{comparison: T by the formula, T case by case, C}. For an effect of 7 points."""
    out = {}
    for kind in KINDS:
        d = structure(rows, *kind)
        out[name(*kind)] = dict(by_formula=7 + mixing(d), case_by_case=float(d.gap(expected_shares(d, 7))), mixing=mixing(d))
    return out


def same_as(reference, rows, kind, seeds):
    """(histories in which the product and `compare()` of the reference differ, how many were compared). seeds: which histories."""
    different, done, d = [], 0, structure(rows, *KINDS[kind])
    x = of(rows, *KINDS[kind])
    m = [int(v) for v in d.month - d.month.min()]
    for s in seeds:
        rng = np.random.default_rng([SEED, 99, kind, s])
        keep = rng.random(len(x)) < (1.0, 0.5, 0.2, 0.08)[s % 4]       # smaller ones too, so that bands are joined, lost and left alone
        if keep.sum() < 2 or not (d.high & keep).any() or not (~d.high & keep).any():
            continue
        hits = rng.random(len(x)) < rng.uniform(0.2, 0.7) + 0.2 * d.high
        i = np.flatnonzero(keep)
        first, done = min(m[j] for j in i), done + 1
        a = V.compare([m[j] for j in i], d.high[i], d.distance[i], hits[i])
        b = reference.compare([(m[j] - first, bool(d.high[j]), float(d.distance[j]), bool(hits[j])) for j in i], max(m[j] for j in i) - first + 1)
        same = a["verdict"] == b["result"] and all((b.get(k) is None) == (a[k] is None) and (b.get(k) is None or abs(a[k] - b[k]) < 1e-9) for k in ("estimate", "low", "high"))
        if same and b.get("bands"):
            same = [[V.BANDS.index(n) for n in g] for g in a["bands"]] == [list(g) for g in b["bands"]] and np.allclose(a["weights"], b["weights"], atol=1e-9, rtol=0)
        if not same:
            different.append(s)
    return different, done


def judge(cells, reference, different, compared):
    """The limits of E-6. (accepted, labels, table). A wrong implementation is rejected; a rate out of its limit gives a label and no more."""
    wrong = [k for k, r in reference.items() if abs(r["by_formula"] - r["case_by_case"]) > 1e-9 or abs(r["mixing"] - MIXED[k]) > 5e-7]
    labels, table = {}, []
    for c in cells:
        n, out = c["histories"], []
        if c["contains"] / n < COVERAGE:
            out.append("coverage")
        if c["aim"] == 0 and c["favorable"] / n > ERROR:
            out.append("false favorable")
        if c["aim"] >= 10 and c["unfavorable"] / n > ERROR:
            out.append("false unfavorable")
        if c["aim"] == 15 and c["comparison"].startswith("4h") and c["favorable"] / n < POWER:
            out.append("power")
        if out:
            labels.setdefault(c["comparison"], set()).update(out)
        table.append(c | dict(out_of_limit=out))
    whole = {(c["comparison"], c["aim"], c["luck"]) for c in cells if c["histories"] == HISTORIES} == {(name(*k), a, x) for k in KINDS for a in AIMS for x in LUCK}
    accepted = not wrong and not different and compared >= 1000 and whole
    return accepted, {k: "its interval fails more than declared: " + ", ".join(sorted(v)) for k, v in labels.items()}, table
