"""Shared market data: does PostgreSQL hold exactly what rule 1.0 gives? Criterion 3 of V2.2.

  poetry run python "V2/02 Data Platform/market/verify_structure.py"

Read-only: the session cannot write. It takes every candle from the database, calculates its structure
again and compares all the stored columns, reactions included.
"""
import datetime
import sys
from collections import Counter

import derived
import load_market as market
import structure


def plain(value):
    if value is None or value != value:
        return None
    return value.astimezone(datetime.timezone.utc) if isinstance(value, datetime.datetime) else value


def verify(db):
    """(candles, rows, {column: different values}, reactions by side and volume, incomplete reactions)."""
    names, wrong, kinds = structure.NAMES, Counter(), Counter()
    candles = rows = incomplete = 0
    with db, db.cursor() as q:
        q.execute("SELECT DISTINCT pair, market, timeframe FROM market.candles ORDER BY 1, 2, 3")
        series = q.fetchall()
    for pair, mkt, tf in series:
        with db:
            d = derived.candles(db, pair, mkt, tf)
            with db.cursor() as q:
                q.execute(f"SELECT open_time, {', '.join(names)} FROM market.structure WHERE pair = %s AND market = %s AND timeframe = %s", (pair, mkt, tf))
                stored = {r[0]: r[1:] for r in q.fetchall()}
        x = structure.calculate(d, tf)
        candles, rows = candles + len(d), rows + len(stored)
        for t, *values in zip(d.t, *(x[n] for n in names)):
            got = stored.get(t)
            if got is None:
                wrong["row missing"] += 1
                continue
            for name, a, b in zip(names, values, got):
                wrong[name] += plain(a) != plain(b)
            row = dict(zip(names, got))
            for side in structure.SIDES:
                if row[f"{side}_reaction"]:
                    kinds[side, row[f"{side}_reaction"]] += 1
                    incomplete += any(row[k] is None for k in ("condition", "volume_ratio", f"{side}_low", f"{side}_high", f"{side}_distance"))
        wrong["row without candle"] += len(set(stored) - set(d.t))
    return candles, rows, {k: n for k, n in wrong.items() if n}, kinds, incomplete


def main():
    db = market.connect()
    db.set_session(readonly=True)
    candles, rows, wrong, kinds, incomplete = verify(db)
    print(f"{candles} candles, {rows} rows of structure. Different values: {wrong or 'none'}")
    print(f"{sum(kinds.values())} reactions: " + ", ".join(f"{side}, {word}: {n}" for (side, word), n in sorted(kinds.items())))
    print(f"Reactions without condition, zone, volume ratio or distance: {incomplete}")
    ok = candles and candles == rows and not wrong and not incomplete
    print(f"RESULT: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
