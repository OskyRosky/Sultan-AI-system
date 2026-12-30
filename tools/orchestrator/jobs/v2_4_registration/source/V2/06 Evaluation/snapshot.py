"""V2.4: the registered candles, and the only door through which a real close leaves.

`window` gives the candles of the window of one registered case, with a permit, and never one more. Everything else that this file says
of the candles after a case is whether they exist.
"""
import csv
import math
from datetime import datetime, timezone
from pathlib import Path

from gate import Closed, Permit, dump, sha
from outcomes import WINDOW, Candle, expected

FOLDER = {"development": "data/curated/v2_evaluation/snapshot", "2026": "data/curated/v2_evaluation/snapshot_2026"}


def when(text):
    return datetime.strptime(text[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


def prints(folder):
    """{series: fingerprint} of the 58 files."""
    return {p.stem: sha(p.read_bytes()) for p in sorted(Path(folder).glob("*.csv"))}


class Snapshot:
    def __init__(self, folder, marks, text):
        """marks: fingerprints of the series. text: the list of cases. Their own fingerprints are taken here, and a permit has to have the same."""
        import cases                                                  # here and not above: cases.py needs `when`
        found = prints(folder)
        if not marks or found != marks:
            raise Closed(f"{sum(found.get(k) != marks.get(k) for k in {*found, *marks})} series are not the registered ones")
        self.snapshot_sha, self.cases_sha = fingerprint(found), sha(text)
        self.rows = cases.read(text, self.cases_sha)
        self._closes = {}
        for name in found:
            with open(Path(folder) / f"{name}.csv", encoding="utf-8", newline="") as f:
                rows = [(when(r["open_time_utc"]), float(r["close"])) for r in csv.DictReader(f)]
            if [t for t, _ in rows] != sorted({t for t, _ in rows}) or not all(math.isfinite(c) and c > 0 for _, c in rows):
                raise Closed(f"{name}: candles repeated, out of order or without price")
            self._closes[name] = dict(rows)
        self._cases = {(c["asset"], c["timeframe"], c["side"], c["published"]): c for c in self.rows}

    def missing(self, case):
        """How many candles of its window do not exist. It says nothing else of them."""
        there = self._closes[f"{case['asset']}_{case['timeframe']}"]
        return sum(t not in there for t in expected(case["timeframe"], case["published"]))

    def window(self, case, permit):
        if not isinstance(permit, Permit):
            raise Closed("a real window needs a permit")
        permit.allows(self.snapshot_sha, self.cases_sha, case["period"], case["published"], case["published"] + WINDOW)
        if self._cases.get((case["asset"], case["timeframe"], case["side"], case["published"])) != case:
            raise Closed("a case that is not in the registered list, or with other levels")
        there = self._closes[f"{case['asset']}_{case['timeframe']}"]
        return [Candle(t, there[t]) for t in expected(case["timeframe"], case["published"]) if t in there]


def database_differences(db, folder):
    """How many candles of the snapshot are not the same in market.candles. Read-only; it says a number for each series, and no value."""
    out = {}
    for p in sorted(Path(folder).glob("*.csv")):
        pair, tf = p.stem.rsplit("_", 1)
        with open(p, encoding="utf-8", newline="") as f:
            mine = {when(r["open_time_utc"]): tuple(float(r[c]) for c in ("open", "high", "low", "close", "volume_base", "volume_usdt")) for r in csv.DictReader(f)}
        with db, db.cursor() as q:
            q.execute("SELECT open_time, open, high, low, close, volume_base, volume_usdt FROM market.candles WHERE pair = %s AND timeframe = %s AND open_time <= %s", (pair, tf, max(mine)))
            theirs = {r[0].astimezone(timezone.utc): tuple(map(float, r[1:])) for r in q.fetchall()}
        out[p.stem] = sum(mine.get(t) != theirs.get(t) for t in {*mine, *theirs})
    return out


def fingerprint(marks):
    return sha(dump(marks))
