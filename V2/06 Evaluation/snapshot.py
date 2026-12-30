"""V2.4: the registered candles, and the only door through which a real close leaves.

`window` gives the candles of the window of one registered case, with a permit, and never one more. Everything else that this file says
of the candles after a case is whether they exist. Before the first window, the whole snapshot has to be equal to market.candles.
"""
import csv
import io
import math
import re
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType

from gate import PERIODS, ROOT, Closed, Permit, dump, sha
from outcomes import LENGTH, WINDOW, Candle, expected

VALUES = ("open", "high", "low", "close", "volume_base", "volume_usdt", "trades")
FOLDER = {"development": "data/curated/v2_evaluation/snapshot", "2026": "data/curated/v2_evaluation/snapshot_2026"}


def when(text):
    """A moment as these files write it, to the minute. With anything else, seconds included, it is refused and not cut."""
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}", text):
        raise Closed("a moment is not written as YYYY-MM-DD HH:MM")
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    except ValueError:
        raise Closed("a moment does not exist") from None


def prints(folder):
    """{series: fingerprint} of the 58 files."""
    return {p.stem: sha(p.read_bytes()) for p in sorted(Path(folder).glob("*.csv"))}


class Snapshot:
    """What it holds and the fingerprints that it says of itself are fixed when it is made: nothing of it can be assigned afterwards."""

    __slots__ = ("snapshot_sha", "cases_sha", "cutoff", "_until", "_files", "_closes", "_cases", "_same_as_market")

    def __setattr__(self, *_):
        raise Closed("a snapshot cannot be changed")

    __delattr__ = __setattr__

    def __init__(self, folder, marks, text):
        """marks: fingerprints of the series. text: the list of cases. Their own fingerprints are taken here, and a permit has to have the same."""
        import cases                                                  # here and not above: cases.py needs `when`
        files = {p.stem: p.read_bytes() for p in sorted(Path(folder).glob("*.csv"))}       # read once: what is parsed is what has the fingerprint
        found = {k: sha(v) for k, v in files.items()}
        if not marks or found != marks:
            raise Closed(f"{sum(found.get(k) != marks.get(k) for k in {*found, *marks})} series are not the registered ones")
        closes = {}
        for name, data in files.items():
            rows = [(when(r["open_time_utc"]), r["close"]) for r in csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))]
            if not rows or [t for t, _ in rows] != sorted({t for t, _ in rows}):
                raise Closed(f"{name}: without candles, or repeated or out of order")
            closes[name] = MappingProxyType(dict(rows))              # as text: a close is only looked at if its window is asked for
        ends = [max(c) + LENGTH[name.rsplit("_", 1)[1]] for name, c in closes.items()]
        listed = cases.read(text, sha(text))
        for k, v in dict(snapshot_sha=fingerprint(found), cases_sha=sha(text), cutoff=max(ends), _until=min(ends), _files=MappingProxyType(files), _closes=MappingProxyType(closes), _same_as_market=False,
                         _cases=MappingProxyType({key(c): tuple(sorted(c.items())) for c in listed})).items():      # cutoff: until when it has seen. _until: until when it has seen every series
            object.__setattr__(self, k, v)

    @property
    def rows(self):
        """The registered rows. New ones each time."""
        return [dict(c) for c in self._cases.values()]

    def compare_with_market(self):
        """The scope: each candle has the same values in market.candles, all of them, and its second read there. One difference stops it,
        and what a former comparison said is forgotten."""
        object.__setattr__(self, "_same_as_market", False)
        with market() as read:
            wrong = {k: n for k, n in differences(self._files, read).items() if n}
        if wrong:
            raise Closed(f"{sum(wrong.values())} candles of {len(wrong)} series are not those of market.candles")
        object.__setattr__(self, "_same_as_market", True)

    def belongs(self, permit):
        """These candles and this list are the ones of the permit. Asked for before any row is chosen: a list without rows would never come to `window`."""
        if not isinstance(permit, Permit) or self.snapshot_sha != permit.snapshot_sha or self.cases_sha != permit.cases_sha:
            raise Closed("other candles or another list than those of the permit")

    def reaches(self, period):
        """2026 is not looked at with a snapshot that ends before the year does, whatever its list says."""
        if period == "2026" and self._until < PERIODS["2026"][1]:
            raise Closed("the second snapshot does not reach the end of 2026 in every series")

    def missing(self, case):
        """How many candles of its window do not exist. It says nothing else of them."""
        there = self._closes[f"{case['asset']}_{case['timeframe']}"]
        return sum(t not in there for t in expected(case["timeframe"], case["published"]))

    def window(self, case, permit):
        if not isinstance(permit, Permit):
            raise Closed("a real window needs a permit")
        permit.allows(self.snapshot_sha, self.cases_sha, case["period"], case["published"], case["published"] + WINDOW)
        if self._cases.get(key(case)) != tuple(sorted(case.items())):
            raise Closed("a case that is not in the registered list, or with other levels")
        if self._same_as_market is not True:
            raise Closed("this snapshot has not been compared with market.candles")
        self.reaches(permit.period)
        there = self._closes[f"{case['asset']}_{case['timeframe']}"]
        return [Candle(t, price(there[t])) for t in expected(case["timeframe"], case["published"]) if t in there]


def key(case):
    return case["asset"], case["timeframe"], case["side"], case["published"]


def price(text):
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value <= 0:
        raise Closed("a candle of the window has no price")
    return value


@contextmanager
def market():
    """Reads market.candles of the owner, read-only and in one picture, the same for the 58 series: read(pair, timeframe, last) gives {opening: (values, whether it has its second read)}."""
    sys.path.insert(0, str(ROOT / "V2/02 Data Platform/market"))
    from load_market import connect, source
    markets, db = dict(source.ASSETS), connect()
    db.set_session(isolation_level="REPEATABLE READ", readonly=True)

    def read(pair, tf, last):
        with db.cursor() as q:                                         # nothing ends the transaction until all are read
            q.execute(f"SELECT open_time, confirmed_at IS NOT NULL, {', '.join(VALUES)} FROM market.candles WHERE pair = %s AND market = %s AND timeframe = %s AND open_time <= %s", (pair, markets.get(pair), tf, last))
            return {r[0].astimezone(timezone.utc): (tuple(map(Decimal, r[2:])), r[1]) for r in q.fetchall()}
    try:
        yield read
    finally:
        db.close()


def differences(files, read):
    """{series: how many of its candles are not the same in the other source, or have no second read there}. files: {series: bytes}.
    The values are compared as they are written, digit by digit, and not rounded to a float. It says no value."""
    out = {}
    for name, data in files.items():
        pair, tf = name.rsplit("_", 1)
        mine = {when(r["open_time_utc"]): (tuple(Decimal(r[c]) for c in VALUES), True) for r in csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))}
        theirs = read(pair, tf, max(mine))
        out[name] = sum(mine.get(t) != theirs.get(t) for t in {*mine, *theirs})
    return out


def fingerprint(marks):
    return sha(dump(marks))
