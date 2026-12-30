"""V2.4: the registered cases and issued signals, with their levels and their group. No outcome, and no price after a case.

The reactions and their spacing come from the frozen reference. The group of E-1 is written here, and is compared with the audited list.
"""
import csv
import io
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType

import pandas as pd

from gate import DOCS, PERIODS, Closed, sha
from outcomes import LENGTH, WINDOW
from snapshot import when

REFERENCE, REFERENCE_SHA = f"{DOCS}/diagnostic_d2_signal_rules.py", "8c864c691b066e9041e2a84878db9d32c8b68678b7456ccfb00801433193d4bb"
FLOOR, DAY = 50_000_000, timedelta(days=1)
SIDES = {"alcista": "bullish", "bajista": "bearish"}
GROUPS = ("primary", "less than 12 months", "little volume", "volume unverified", "perpetual contract")
FIELDS = ("asset", "market", "timeframe", "side", "opens", "published", "case", "issued", "volume", "distance", "close", "invalidation", "target", "week_usdt", "group", "period")
NUMBERS = ("distance", "close", "invalidation", "target")


def reference(root):
    path = Path(root) / REFERENCE
    data = path.read_bytes()                                           # read once: what is executed is what was looked at
    if sha(data) != REFERENCE_SHA:
        raise Closed("the reference is not the frozen one")
    module = ModuleType("frozen_reference")
    module.__file__ = str(path)
    exec(compile(data, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def twelve_months_after(t):
    """The same date and hour one year later; from 29 February, the 28th."""
    try:
        return t.replace(year=t.year + 1)
    except ValueError:
        return t.replace(year=t.year + 1, day=28)


def week(opens, amounts):
    """Mean amount in USDT of the seven UTC days before the one on which the candle opens, or None if one is missing."""
    day = opens.replace(hour=0, minute=0, second=0, microsecond=0)
    days = [amounts.get(day - n * DAY) for n in range(1, 8)]
    return None if None in days else math.fsum(days) / 7


def group(market, opens, published, first, amounts):
    """E-1: the first condition that fails gives the name."""
    if market != "spot":
        return "perpetual contract"
    mean = week(opens, amounts)
    if mean is None:
        return "volume unverified"
    if mean < FLOOR:
        return "little volume"
    return "primary" if published >= twelve_months_after(first) else "less than 12 months"


def period(published):
    end = published + WINDOW
    for name, (first, last) in PERIODS.items():
        if first <= published and end <= last:
            return name
    return "between periods"


def of_series(ref, pair, market, tf, rows, daily):
    """The cases and issued signals of one series. rows, daily: dicts of the CSV files, in order."""
    d = pd.DataFrame(dict(timestamp=[pd.Timestamp(when(r["open_time_utc"])) for r in rows], **{a: [float(r[b]) for r in rows] for a, b in (("open", "open"), ("high", "high"), ("low", "low"), ("close", "close"), ("volume", "volume_base"))}))
    amounts, first = {when(r["open_time_utc"]): float(r["volume_usdt"]) for r in daily}, when(daily[0]["open_time_utc"])
    found = ref.reactions(ref.Series(d), ref.CORRECTED)
    key = lambda e: (e["side"], e["t"])  # noqa: E731
    cases, issued = {key(e) for e in ref.research_cases(found)}, {key(e) for e in ref.screen_alerts(found)}
    out = []
    for e in found:
        if key(e) not in cases | issued:
            continue
        opens = e["time"].to_pydatetime()
        published = opens + LENGTH[tf]
        mean = week(opens, amounts) if market == "spot" else None
        out.append(dict(asset=pair, market=market, timeframe=tf, side=SIDES[e["side"]], opens=opens, published=published, case=key(e) in cases, issued=key(e) in issued, volume="high" if e["high"] else "ordinary",
                        distance=float(e["distance"]), close=float(d.close[e["t"]]), invalidation=float(e["stop"]), target=float(e["target"]), week_usdt=mean, group=group(market, opens, published, first, amounts), period=period(published)))
    return out


def build(root, folder, assets):
    """All of them, from the files of a snapshot. assets: [(pair, market)]."""
    ref, out = reference(root), []
    for pair, market in assets:
        rows = {}
        for tf in LENGTH:
            with open(Path(folder) / f"{pair}_{tf}.csv", encoding="utf-8", newline="") as f:
                rows[tf] = list(csv.DictReader(f))
        for tf in LENGTH:
            out += of_series(ref, pair, market, tf, rows[tf], rows["1d"])
    return sorted(out, key=lambda c: (c["asset"], c["timeframe"], c["side"], c["opens"]))


def write(rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(FIELDS)
    for c in rows:
        w.writerow([f"{c[f]:%Y-%m-%d %H:%M}" if f in ("opens", "published") else int(c[f]) if f in ("case", "issued") else "" if c[f] is None else repr(c[f]) if isinstance(c[f], float) else c[f] for f in FIELDS])
    return out.getvalue()


def read(text, mark):
    """The registered rows. mark: their registered fingerprint."""
    if sha(text) != mark:
        raise Closed("the list of cases is not the registered one")
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        c = {f: r[f] for f in FIELDS} | {f: float(r[f]) for f in NUMBERS} | dict(opens=when(r["opens"]), published=when(r["published"]), case=r["case"] == "1", issued=r["issued"] == "1", week_usdt=float(r["week_usdt"]) if r["week_usdt"] else None)
        if c["period"] != period(c["published"]) or c["group"] not in GROUPS or c["opens"] + LENGTH[c["timeframe"]] != c["published"]:
            raise Closed("a row of the list contradicts itself")
        out.append(c)
    if len({(c["asset"], c["timeframe"], c["side"], c["published"]) for c in out}) != len(out):
        raise Closed("a case is twice in the list")
    return out


def differences(rows, audited):
    """Against the list that ChatGPT audited. audited: dicts of v2_4_cases.csv. Bands and periods in its words."""
    band = lambda d: "near" if d < 0.7 else "middle" if d < 1 else "far"  # noqa: E731
    mine = {(c["asset"], c["timeframe"], c["side"], f"{c['opens']:%Y-%m-%d %H:%M}"): (c["volume"], band(c["distance"]), c["group"], c["period"]) for c in rows if c["case"]}
    names = {"crosses into 2026": "between periods", "after 2026": "between periods"}
    theirs = {(r["asset"], r["timeframe"], r["side"], r["opens_utc"]): (r["volume"], r["band"], r["group"], names.get(r["period"], r["period"])) for r in audited}
    return sorted(k for k in {*mine, *theirs} if mine.get(k) != theirs.get(k))
