"""V2.4: from the outcomes to every table of the result. Pure: it opens no file, and does not know whether the prices were invented."""
import numpy as np

import volume as V
from outcomes import LENGTH

KINDS = [(tf, side) for tf in LENGTH for side in ("bullish", "bearish")]
NEAR = 1.50                                                          # ATR, decision E-7
STATES, RESULTS = ("open", "excluded", "complete"), ("hit", "miss", "unresolved")


def name(tf, side):
    return f"{tf} {side}"


def month(c):
    return c["opens"].year * 12 + c["opens"].month - 1


def of(rows, tf, side):
    return [c for c in rows if c["timeframe"] == tf and c["side"] == side]


def compared(rows, tf, side):
    """The comparison of the rule on these rows, all of them complete."""
    x = of(rows, tf, side)
    if not any(c["volume"] == "high" for c in x) or not any(c["volume"] == "ordinary" for c in x):
        return dict(cases_high=sum(c["volume"] == "high" for c in x), cases_ordinary=sum(c["volume"] == "ordinary" for c in x), estimate=None, low=None, high=None, verdict="inconclusive",
                    reason="one of the two volumes has no case")
    return V.compare([month(c) for c in x], [c["volume"] == "high" for c in x], [c["distance"] for c in x], [c["result"] == "hit" for c in x])


def without_verdict(c):
    return {k: v for k, v in c.items() if k not in ("verdict", "conclusion")}


def one_per_candle(rows):
    """Of the cases of one candle and side among all the assets, the one with the most volume in the seven days before. Then, by name."""
    best = {}
    for c in rows:
        k = (c["timeframe"], c["side"], c["opens"])
        if k not in best or (-c["week_usdt"], c["asset"]) < (-best[k]["week_usdt"], best[k]["asset"]):
            best[k] = c
    return list(best.values())


def sensitivity(rows):
    """The four checks that were fixed, on the primary cases. Estimate and interval, without verdict."""
    checks = {"without BTC and ETH": [c for c in rows if c["asset"] not in ("BTCUSDT", "ETHUSDT")], "one case for each candle and side": one_per_candle(rows), "below 1.50 ATR": [c for c in rows if c["distance"] < NEAR]}
    checks |= {f"without {a}": [c for c in rows if c["asset"] != a] for a in sorted({c["asset"] for c in rows})}
    return {k: {name(*kind): without_verdict(compared(v, *kind)) for kind in KINDS} for k, v in checks.items()}


def cells(rows, *columns):
    """For each combination of columns that has some row: how many are open, excluded and complete, their dates, and the shares of the complete ones."""
    value = dict(year=lambda c: c["opens"].year, band=lambda c: V.BANDS[int(V.band(c["distance"]))])
    out = {}
    for c in rows:
        out.setdefault(tuple(str(value[k](c) if k in value else c[k]) for k in columns), []).append(c)
    def one(x):
        done = [c for c in x if c["state"] == "complete"]
        return dict(total=len(x), open=sum(c["state"] == "open" for c in x), excluded=sum(c["state"] == "excluded" for c in x), first=f"{min(c['opens'] for c in x):%Y-%m-%d}", last=f"{max(c['opens'] for c in x):%Y-%m-%d}"
                    ) | V.shares([month(c) for c in done], [c["result"] for c in done])
    return [dict(zip(columns, k)) | one(x) for k, x in sorted(out.items())]


def similar(rows):
    """E-4, and only here its minimum: below it no share exists, so that nobody can tell it."""
    return [c | ({} if c["enough"] else dict(hit=None, miss=None, unresolved=None)) for c in cells(rows, "group", "timeframe", "side", "band")]


def evaluate(rows, period, labels=None):
    """rows: registered rows of one period, each with `state` and `result`. labels: words of E-6 for a comparison whose rates are out of their limits."""
    if period not in ("development", "2026") or any(c["period"] != period for c in rows):
        raise ValueError("rows of another period")
    if any((c["state"] == "complete") != (c.get("result") in RESULTS) or c["state"] not in STATES for c in rows):
        raise ValueError("a state and a result that contradict each other")
    cases, issued = [c for c in rows if c["case"]], [c for c in rows if c["issued"]]
    if any(c["volume"] != "high" for c in issued):
        raise ValueError("an issued signal without high volume")
    count = lambda x: {s: sum(c["state"] == s for c in x) for s in STATES} | dict(total=len(x))  # noqa: E731
    primary = [c for c in cases if c["state"] == "complete" and c["group"] == "primary"]
    comparisons = {}
    for k in KINDS:
        c, label = compared(primary, *k), (labels or {}).get(name(*k), "")
        comparisons[name(*k)] = c | dict(label=label, conclusion=V.conclusion(c["verdict"], label))
    base = ("timeframe", "side", "volume")
    return dict(period=period, states=dict(cases=count(cases), issued=count(issued)), comparisons={k: without_verdict(v) for k, v in comparisons.items()} if period == "2026" else comparisons, sensitivity=sensitivity(primary),
                cases=dict(all=cells(cases, *base), group=cells(cases, "group", *base), year=cells(cases, "year", *base), band=cells(cases, "band", *base), asset=cells(cases, "asset", *base)), similar=similar(issued))


def readings(development, reserve):
    """E-3, for the four: development with 2026. With a label of E-6 on either side nothing is read: 2026 is only described."""
    other = reserve["comparisons"]
    return {k: "described" if c["label"] or other[k]["label"] else V.reading(c["conclusion"], other[k]["estimate"]) for k, c in development["comparisons"].items()}


def same_as_reference(reference, rows, comparisons):
    """The second calculation of the scope: the four comparisons again, with `compare()` of the frozen reference. Says which ones differ."""
    primary, wrong = [c for c in rows if c["case"] and c["state"] == "complete" and c["group"] == "primary"], []
    for kind in KINDS:
        x, a = of(primary, *kind), comparisons[name(*kind)]
        first = min((month(c) for c in x), default=0)
        b = reference.compare([(month(c) - first, c["volume"] == "high", c["distance"], c["result"] == "hit") for c in x], max((month(c) for c in x), default=0) - first + 1)
        same = a.get("verdict", b["result"]) == b["result"] and all((b.get(k) is None) == (a[k] is None) and (b.get(k) is None or abs(a[k] - b[k]) < 1e-9) for k in ("estimate", "low", "high"))
        if same and b.get("bands"):
            same = [[V.BANDS.index(n) for n in g] for g in a["bands"]] == [list(g) for g in b["bands"]] and np.allclose(a["weights"], b["weights"], atol=1e-9, rtol=0)
        if not same:
            wrong.append(name(*kind))
    return wrong
