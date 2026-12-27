"""Shared market data: tables calculated from the candles, one row per definitive candle.

A candle is definitive when a second read confirmed it and all the earlier ones of its series, because
the trend is remembered from the first candle. Nothing is calculated from the others, and the rows that
had been are removed. `market.calculations` says which candles each result was made of; the views
`*_final` show a result only while that is still true.
"""
import datetime

import numpy as np
import pandas as pd

import load_market as market

SERIES = ("pair", "market", "timeframe")
KEY = ", ".join(market.KEY)
# For each series: opening time of its last definitive candle, last time one of them was saved, and how many
DEFINITIVE = """
    SELECT c.pair, c.market, c.timeframe, max(c.open_time) AS through, max(c.saved_at) AS saved, count(*) AS candles
    FROM market.candles c
    LEFT JOIN (SELECT pair, market, timeframe, min(open_time) AS open_time FROM market.candles WHERE confirmed_at IS NULL GROUP BY 1, 2, 3) u
      USING (pair, market, timeframe)
    WHERE u.open_time IS NULL OR c.open_time < u.open_time
    GROUP BY 1, 2, 3"""


def pending(db, table, version):
    """Series whose result is not made of exactly their definitive candles, with those limits."""
    with db, db.cursor() as q:
        q.execute(f"""
            SELECT s.pair, s.market, s.timeframe, d.through, d.saved, COALESCE(d.candles, 0)
            FROM (SELECT DISTINCT pair, market, timeframe FROM market.candles) s
            LEFT JOIN ({DEFINITIVE}) d USING (pair, market, timeframe)
            LEFT JOIN market.calculations m ON (m.pair, m.market, m.timeframe, m.result) = (s.pair, s.market, s.timeframe, %s)
            LEFT JOIN (SELECT pair, market, timeframe, count(*) AS rows FROM market.{table} GROUP BY 1, 2, 3) r
              ON (r.pair, r.market, r.timeframe) = (s.pair, s.market, s.timeframe)
            WHERE m.result IS NULL OR m.formulas <> %s OR m.through IS DISTINCT FROM d.through OR m.saved IS DISTINCT FROM d.saved
               OR COALESCE(r.rows, 0) <> COALESCE(d.candles, 0)
            ORDER BY 1, 2, 3""", (table, version))
        return q.fetchall()


def text(value):
    if isinstance(value, str):
        return value
    if value is None or value is pd.NaT or value != value or value in (np.inf, -np.inf):
        return "\\N"
    if isinstance(value, (bool, np.bool_, int, np.integer)):
        return str(value)
    return value.isoformat() if isinstance(value, datetime.datetime) else repr(float(value))


def candles(db, pair, mkt, tf, through):
    """The candles up to `through`, which pending() found definitive."""
    with db.cursor() as q:
        q.execute("SELECT open_time, open::float8, high::float8, low::float8, close::float8, volume_base::float8 FROM market.candles "
                  "WHERE pair = %s AND market = %s AND timeframe = %s AND open_time <= %s ORDER BY open_time", (pair, mkt, tf, through))
        return pd.DataFrame(q.fetchall(), columns=["t", "open", "high", "low", "close", "volume"])


def update(db, table, names, version, calculate):
    """Calculate what is pending, all or nothing. Returns the rows written or removed."""
    todo, rows = pending(db, table, version), []
    for pair, mkt, tf, through, _, _ in todo:
        if through is not None:
            d = candles(db, pair, mkt, tf, through)
            x = calculate(d, tf)
            rows += ["\t".join((pair, mkt, tf, t.isoformat(), *map(text, values))) + "\n" for t, *values in zip(d.t, *(x[n] for n in names))]
    if not todo:
        return 0
    columns, same = ", ".join(names), " AND ".join(f"i.{k} = n.{k}" for k in market.KEY)
    with db, db.cursor() as q:
        q.execute(f"CREATE TEMP TABLE new_values ON COMMIT DROP AS SELECT {KEY}, {columns} FROM market.{table} WITH NO DATA")
        q.copy_expert(f"COPY new_values ({KEY}, {columns}) FROM STDIN", market.Lines(rows))
        q.execute("ANALYZE new_values")
        written = 0
        for pair, mkt, tf, through, saved, _ in todo:
            q.execute(f"DELETE FROM market.{table} WHERE pair = %s AND market = %s AND timeframe = %s AND (%s::timestamptz IS NULL OR open_time > %s)",
                      (pair, mkt, tf, through, through))
            written += q.rowcount
            q.execute("INSERT INTO market.calculations (pair, market, timeframe, result, through, saved, formulas) VALUES (%s, %s, %s, %s, %s, %s, %s) "
                      "ON CONFLICT (pair, market, timeframe, result) DO UPDATE SET through = EXCLUDED.through, saved = EXCLUDED.saved, "
                      "formulas = EXCLUDED.formulas, calculated_at = now()", (pair, mkt, tf, table, through, saved, version))
        q.execute(f"UPDATE market.{table} i SET {', '.join(f'{x} = n.{x}' for x in names)}, formulas = %s, calculated_at = now() "
                  f"FROM new_values n WHERE {same} AND (i.formulas <> %s "
                  f"OR ({', '.join('i.' + x for x in names)}) IS DISTINCT FROM ({', '.join('n.' + x for x in names)}))", (version, version))
        written += q.rowcount
        q.execute(f"INSERT INTO market.{table} ({KEY}, {columns}, formulas) SELECT {KEY}, {columns}, %s FROM new_values "
                  "ON CONFLICT DO NOTHING", (version,))
        return written + q.rowcount


def missing(db, table, version):
    """Problems: results that are not up to date, and candles that wait for their second read."""
    with db, db.cursor() as q:
        q.execute("SELECT pair, timeframe, count(*) FROM market.candles WHERE confirmed_at IS NULL GROUP BY 1, 2 ORDER BY 1, 2")
        waiting = [f"{p} {tf}: {n} candles not confirmed, not used for {table}" for p, tf, n in q.fetchall()]
    return [f"{p} {tf}: {table} not up to date" for p, _, tf, *_ in pending(db, table, version)] + waiting


def definitive(db):
    """(definitive candles, all candles) of the database."""
    with db, db.cursor() as q:
        q.execute(f"SELECT COALESCE(sum(candles), 0)::bigint, (SELECT count(*) FROM market.candles) FROM ({DEFINITIVE}) d")
        return q.fetchone()
