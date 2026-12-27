"""Shared market data: indicators of every stored candle, table market.indicators.

  poetry run python "V2/02 Data Platform/market/indicators.py"

The first 27 are V1's `technical_v1` 1.0.0 with the same formulas. The other four are the inputs of
signal rule 1.0 that V1 did not have. They describe the market; none of them is a signal.
Only series with new, corrected or never calculated candles are calculated again.
"""
import sys

import numpy as np
import pandas as pd

import load_market as market

FORMULAS = 1                                            # raise it when a formula changes: everything is recalculated
YEAR = {"4h": 2190, "1d": 365}                          # candles in 52 weeks, as in V1
CONFIRM = 3                                             # candles after a pivot before it is known
YES_NO = ("price_above_sma20", "ema20_above_ema50")
KEY = ", ".join(market.KEY)


def ratio(a, b):
    return (a / b).where(b > 0)


def calculate(d, timeframe):
    """d: open, high, low, close, volume as floats, one asset and timeframe, in time order."""
    o, h, l, c, v = (d[k] for k in ("open", "high", "low", "close", "volume"))
    before, x = c.shift(1), pd.DataFrame(index=d.index)
    x["simple_return"] = ratio(c, before) - 1
    x["log_return"] = np.log(ratio(c, before))
    x["close_open_return"] = ratio(c, o) - 1

    x["sma_20"], x["sma_50"] = c.rolling(20).mean(), c.rolling(50).mean()
    x["ema_20"], x["ema_50"] = c.ewm(span=20, adjust=False).mean(), c.ewm(span=50, adjust=False).mean()
    x["price_above_sma20"] = (c > x.sma_20).astype(object).where(x.sma_20.notna(), None)
    x["sma20_slope"] = x.sma_20.diff()
    x["ema20_above_ema50"] = (x.ema_20 > x.ema_50).astype(object)

    x["rolling_std_20"] = x.simple_return.rolling(20).std()
    x["volatility_20"] = x.rolling_std_20                # V1 keeps both names for one value
    true_range = pd.concat([h - l, (h - before).abs(), (l - before).abs()], axis=1).max(axis=1)
    x["atr_14"] = true_range.rolling(14).mean()

    move = c.diff()
    gain = move.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = move.clip(upper=0).abs().ewm(alpha=1 / 14, adjust=False).mean()
    rsi = (100 - 100 / (1 + gain / loss)).where(loss != 0, 100.0).where(gain != 0, 0.0)
    order = pd.Series(np.arange(len(d)), index=d.index)
    x["rsi_14"] = rsi.where(order >= 14).clip(0, 100)
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    x["macd"] = macd.where(order >= 26)
    x["macd_signal"] = macd.ewm(span=9, adjust=False).mean().where(order >= 34)

    x["close_vs_high_52w"] = ratio(c, h.rolling(YEAR[timeframe]).max())
    x["rolling_max_20"], x["rolling_min_20"] = h.rolling(20).max(), l.rolling(20).min()

    x["volume_change"] = ratio(v, v.shift(1)) - 1
    x["volume_sma_20"] = v.rolling(20).mean()
    x["volume_ratio_20"] = ratio(v, x.volume_sma_20)

    top, bottom = np.maximum(o, c), np.minimum(o, c)
    x["high_low_range"], x["body_size"] = h - l, (c - o).abs()
    x["upper_wick"], x["lower_wick"] = h - top, bottom - l
    x["body_to_range_ratio"] = ratio(x.body_size, x.high_low_range)

    x["volume_prev_mean_20"] = v.shift(1).rolling(20).mean()
    x["volume_prev_ratio_20"] = ratio(v, x.volume_prev_mean_20)
    window, high, low = 2 * CONFIRM + 1, h.shift(CONFIRM), l.shift(CONFIRM)
    x["pivot_high_known"] = high.where(high == h.rolling(window).max())
    x["pivot_low_known"] = low.where(low == l.rolling(window).min())
    return x


NAMES = tuple(calculate(pd.DataFrame(1.0, index=range(2), columns=["open", "high", "low", "close", "volume"]), "1d"))


def pending(db):
    """Series with candles whose indicators are missing, older than the candle, or of other formulas."""
    with db, db.cursor() as q:
        q.execute(f"SELECT DISTINCT pair, market, timeframe FROM market.candles c LEFT JOIN market.indicators i USING ({KEY}) "
                  "WHERE i.pair IS NULL OR i.calculated_at < c.saved_at OR i.formulas <> %s ORDER BY 1, 2, 3", (FORMULAS,))
        return q.fetchall()


def text(value):
    if value is None or value != value or value in (np.inf, -np.inf):
        return "\\N"
    return str(value) if isinstance(value, (bool, np.bool_)) else repr(float(value))


def lines(db, series):
    for pair, mkt, tf in series:
        with db.cursor() as q:
            q.execute("SELECT open_time, open::float8, high::float8, low::float8, close::float8, volume_base::float8 "
                      "FROM market.candles WHERE pair = %s AND market = %s AND timeframe = %s ORDER BY open_time", (pair, mkt, tf))
            d = pd.DataFrame(q.fetchall(), columns=["t", "open", "high", "low", "close", "volume"])
        x = calculate(d, tf)
        for t, *values in zip(d.t, *(x[n] for n in NAMES)):
            yield "\t".join((pair, mkt, tf, t.isoformat(), *map(text, values))) + "\n"


def update(db):
    """Calculate what is pending, all or nothing. Returns the rows written."""
    series = pending(db)
    if not series:
        return 0
    names, same = ", ".join(NAMES), " AND ".join(f"i.{k} = n.{k}" for k in market.KEY)
    rows = list(lines(db, series))                       # read before COPY: one connection does one thing at a time
    with db, db.cursor() as q:
        q.execute(f"CREATE TEMP TABLE new_values ON COMMIT DROP AS SELECT {KEY}, {names} FROM market.indicators WITH NO DATA")
        q.copy_expert(f"COPY new_values ({KEY}, {names}) FROM STDIN", market.Lines(rows))
        q.execute("ANALYZE new_values")
        q.execute(f"UPDATE market.indicators i SET {', '.join(f'{x} = n.{x}' for x in NAMES)}, formulas = %s, calculated_at = now() "
                  f"FROM new_values n JOIN market.candles c USING ({KEY}) WHERE {same} AND (i.formulas <> %s OR i.calculated_at < c.saved_at "
                  f"OR ({', '.join('i.' + x for x in NAMES)}) IS DISTINCT FROM ({', '.join('n.' + x for x in NAMES)}))", (FORMULAS, FORMULAS))
        written = q.rowcount
        q.execute(f"INSERT INTO market.indicators ({KEY}, {names}, formulas) SELECT {KEY}, {names}, %s FROM new_values "
                  "ON CONFLICT DO NOTHING", (FORMULAS,))
        return written + q.rowcount


def missing(db):
    return [f"{p} {tf}: indicators not up to date" for p, _, tf in pending(db)]


def main():
    db = market.connect()
    market.create(db)
    with db, db.cursor() as q:
        q.execute("SELECT pg_try_advisory_lock(%s)", (market.LOCK,))
        if not q.fetchone()[0]:
            sys.exit("STOP: another load is running. Nothing was changed.")
    print(f"{update(db)} rows of indicators written.")
    left = missing(db)
    with db, db.cursor() as q:
        q.execute("SELECT count(DISTINCT pair), sum(candles), sum(with_indicators) FROM market.coverage")
        assets, candles, done = q.fetchone()
    print(f"{assets} assets, {len(NAMES)} indicators, {done} of {candles} candles calculated.")
    ok = not left and candles == done
    print("RESULT: OK" if ok else "RESULT: FAILED\n" + "\n".join(left))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
