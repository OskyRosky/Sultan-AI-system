"""Shared market data: tables calculated from the candles, one row per candle.

Only series with new, corrected or never calculated candles are calculated again, always from their
first candle, and only rows that change are written.
"""
import datetime

import numpy as np
import pandas as pd

import load_market as market

KEY = ", ".join(market.KEY)


def pending(db, table, version):
    """Series with candles whose row is missing, older than the candle, or of another version."""
    with db, db.cursor() as q:
        q.execute(f"SELECT DISTINCT pair, market, timeframe FROM market.candles c LEFT JOIN market.{table} i USING ({KEY}) "
                  "WHERE i.pair IS NULL OR i.calculated_at < c.saved_at OR i.formulas <> %s ORDER BY 1, 2, 3", (version,))
        return q.fetchall()


def text(value):
    if isinstance(value, str):
        return value
    if value is None or value is pd.NaT or value != value or value in (np.inf, -np.inf):
        return "\\N"
    if isinstance(value, (bool, np.bool_, int, np.integer)):
        return str(value)
    return value.isoformat() if isinstance(value, datetime.datetime) else repr(float(value))


def candles(db, pair, mkt, tf):
    with db.cursor() as q:
        q.execute("SELECT open_time, open::float8, high::float8, low::float8, close::float8, volume_base::float8 "
                  "FROM market.candles WHERE pair = %s AND market = %s AND timeframe = %s ORDER BY open_time", (pair, mkt, tf))
        return pd.DataFrame(q.fetchall(), columns=["t", "open", "high", "low", "close", "volume"])


def update(db, table, names, version, calculate):
    """Calculate what is pending, all or nothing. Returns the rows written."""
    rows = []
    for pair, mkt, tf in pending(db, table, version):
        d = candles(db, pair, mkt, tf)
        x = calculate(d, tf)
        rows += ["\t".join((pair, mkt, tf, t.isoformat(), *map(text, values))) + "\n" for t, *values in zip(d.t, *(x[n] for n in names))]
    if not rows:
        return 0
    columns, same = ", ".join(names), " AND ".join(f"i.{k} = n.{k}" for k in market.KEY)
    with db, db.cursor() as q:
        q.execute(f"CREATE TEMP TABLE new_values ON COMMIT DROP AS SELECT {KEY}, {columns} FROM market.{table} WITH NO DATA")
        q.copy_expert(f"COPY new_values ({KEY}, {columns}) FROM STDIN", market.Lines(rows))
        q.execute("ANALYZE new_values")
        q.execute(f"UPDATE market.{table} i SET {', '.join(f'{x} = n.{x}' for x in names)}, formulas = %s, calculated_at = now() "
                  f"FROM new_values n JOIN market.candles c USING ({KEY}) WHERE {same} AND (i.formulas <> %s OR i.calculated_at < c.saved_at "
                  f"OR ({', '.join('i.' + x for x in names)}) IS DISTINCT FROM ({', '.join('n.' + x for x in names)}))", (version, version))
        written = q.rowcount
        q.execute(f"INSERT INTO market.{table} ({KEY}, {columns}, formulas) SELECT {KEY}, {columns}, %s FROM new_values "
                  "ON CONFLICT DO NOTHING", (version,))
        return written + q.rowcount


def missing(db, table, version):
    return [f"{p} {tf}: {table} not up to date" for p, _, tf in pending(db, table, version)]
