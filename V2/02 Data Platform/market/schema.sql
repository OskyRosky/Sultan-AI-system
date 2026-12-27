-- Market data shared by every version of Sultan. Database: sultan_ai. Schema: market.
-- V1's tables stay in `public`; nothing here reads or changes them. Safe to run again.

CREATE SCHEMA IF NOT EXISTS market;

CREATE TABLE IF NOT EXISTS market.assets (
    pair      TEXT NOT NULL,                       -- as Binance writes it, BTCUSDT
    market    TEXT NOT NULL CHECK (market IN ('spot', 'perpetual')),
    active    BOOLEAN NOT NULL DEFAULT TRUE,       -- on the owner's list today
    added_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (pair, market)
);

CREATE TABLE IF NOT EXISTS market.runs (
    run_id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job              TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'ok', 'failed')),
    started_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at      TIMESTAMPTZ,
    candles_read     BIGINT NOT NULL DEFAULT 0,
    candles_new      BIGINT NOT NULL DEFAULT 0,
    candles_changed  BIGINT NOT NULL DEFAULT 0,
    message          TEXT
);

-- One row per closed candle. A candle that Binance does not have is not filled.
CREATE TABLE IF NOT EXISTS market.candles (
    pair         TEXT NOT NULL,
    market       TEXT NOT NULL,
    timeframe    TEXT NOT NULL CHECK (timeframe IN ('4h', '1d')),
    open_time    TIMESTAMPTZ NOT NULL,             -- candles open on UTC boundaries
    open         NUMERIC NOT NULL,
    high         NUMERIC NOT NULL,
    low          NUMERIC NOT NULL,
    close        NUMERIC NOT NULL,
    volume_base  NUMERIC NOT NULL CHECK (volume_base >= 0),   -- in coins
    volume_usdt  NUMERIC NOT NULL CHECK (volume_usdt >= 0),   -- traded amount in USDT
    trades       BIGINT NOT NULL CHECK (trades >= 0),
    run_id       BIGINT NOT NULL REFERENCES market.runs,      -- the run that wrote these values
    saved_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (pair, market, timeframe, open_time),
    FOREIGN KEY (pair, market) REFERENCES market.assets,
    CHECK (low <= LEAST(open, close) AND GREATEST(open, close) <= high)
);

-- A candle is final once a second read, at least 60 seconds later, gives the same values. A correction
-- clears confirmed_at; first_confirmed_at never changes, so the original delay is not lost.
ALTER TABLE market.candles ADD COLUMN IF NOT EXISTS confirmed_at TIMESTAMPTZ;
ALTER TABLE market.candles ADD COLUMN IF NOT EXISTS first_confirmed_at TIMESTAMPTZ;
ALTER TABLE market.runs ADD COLUMN IF NOT EXISTS boot_at TIMESTAMPTZ;      -- when the Mac was switched on

-- The values a candle had before Binance corrected it.
CREATE TABLE IF NOT EXISTS market.candle_changes (
    pair         TEXT NOT NULL,
    market       TEXT NOT NULL,
    timeframe    TEXT NOT NULL,
    open_time    TIMESTAMPTZ NOT NULL,
    open         NUMERIC NOT NULL,
    high         NUMERIC NOT NULL,
    low          NUMERIC NOT NULL,
    close        NUMERIC NOT NULL,
    volume_base  NUMERIC NOT NULL,
    volume_usdt  NUMERIC NOT NULL,
    trades       BIGINT NOT NULL,
    run_id       BIGINT NOT NULL,                  -- the run that had written them
    saved_at     TIMESTAMPTZ NOT NULL,
    replaced_by  BIGINT NOT NULL REFERENCES market.runs,
    replaced_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per candle, calculated only with that candle and earlier ones. NULL: not enough history yet.
-- Lengths count available candles; a missing candle is not filled. Formulas: indicators.py.
CREATE TABLE IF NOT EXISTS market.indicators (
    pair       TEXT NOT NULL,
    market     TEXT NOT NULL,
    timeframe  TEXT NOT NULL,
    open_time  TIMESTAMPTZ NOT NULL,
    -- returns
    simple_return DOUBLE PRECISION, log_return DOUBLE PRECISION, close_open_return DOUBLE PRECISION,
    -- trend
    sma_20 DOUBLE PRECISION, sma_50 DOUBLE PRECISION, ema_20 DOUBLE PRECISION, ema_50 DOUBLE PRECISION,
    price_above_sma20 BOOLEAN, sma20_slope DOUBLE PRECISION, ema20_above_ema50 BOOLEAN,
    -- volatility
    rolling_std_20 DOUBLE PRECISION, volatility_20 DOUBLE PRECISION, atr_14 DOUBLE PRECISION,
    -- momentum
    rsi_14 DOUBLE PRECISION, macd DOUBLE PRECISION, macd_signal DOUBLE PRECISION,
    -- highs and lows
    close_vs_high_52w DOUBLE PRECISION, rolling_max_20 DOUBLE PRECISION, rolling_min_20 DOUBLE PRECISION,
    -- volume, in coins
    volume_change DOUBLE PRECISION, volume_sma_20 DOUBLE PRECISION, volume_ratio_20 DOUBLE PRECISION,
    -- shape of the candle
    high_low_range DOUBLE PRECISION, body_size DOUBLE PRECISION, upper_wick DOUBLE PRECISION,
    lower_wick DOUBLE PRECISION, body_to_range_ratio DOUBLE PRECISION,
    -- signal rule 1.0: volume against the 20 candles before this one, and the pivot that becomes known
    -- when this candle closes. That pivot is the high or low of three candles earlier.
    volume_prev_mean_20 DOUBLE PRECISION, volume_prev_ratio_20 DOUBLE PRECISION,
    pivot_high_known DOUBLE PRECISION, pivot_low_known DOUBLE PRECISION,
    formulas       INTEGER NOT NULL,               -- version of indicators.py
    calculated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (pair, market, timeframe, open_time),
    FOREIGN KEY (pair, market, timeframe, open_time) REFERENCES market.candles
);

-- Rule 1.0 applied to every candle: condition, zones and reactions. It publishes no signal and says
-- nothing about what price did later. Zones are known before the candle opens. Code: structure.py.
CREATE TABLE IF NOT EXISTS market.structure (
    pair       TEXT NOT NULL,
    market     TEXT NOT NULL,
    timeframe  TEXT NOT NULL,
    open_time  TIMESTAMPTZ NOT NULL,
    condition  TEXT CHECK (condition IN ('rising', 'falling', 'ranging', 'indeterminate')),   -- at the close; NULL: not enough history
    broken_level         DOUBLE PRECISION,         -- indeterminate because a close crossed this level...
    broken_since         TIMESTAMPTZ,              -- ...on the candle that opened here
    support_low          DOUBLE PRECISION, support_high    DOUBLE PRECISION, support_pivots    INTEGER, support_touches    INTEGER,
    resistance_low       DOUBLE PRECISION, resistance_high DOUBLE PRECISION, resistance_pivots INTEGER, resistance_touches INTEGER,
    support_reaction     TEXT CHECK (support_reaction IN ('high volume', 'ordinary volume')),      -- bounce, bullish side
    support_distance     DOUBLE PRECISION,         -- from the close to the far edge of the zone, in ATR
    resistance_reaction  TEXT CHECK (resistance_reaction IN ('high volume', 'ordinary volume')),   -- rejection, bearish side
    resistance_distance  DOUBLE PRECISION,
    formulas       INTEGER NOT NULL,
    calculated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (pair, market, timeframe, open_time),
    FOREIGN KEY (pair, market, timeframe, open_time) REFERENCES market.candles
);

-- Added on 2026-12-27 after ChatGPT's audit. Rule 1.0 needs 150 earlier candles; before that nothing is given.
ALTER TABLE market.structure ADD COLUMN IF NOT EXISTS enough_history BOOLEAN;
ALTER TABLE market.structure ADD COLUMN IF NOT EXISTS volume_ratio DOUBLE PRECISION;   -- of the reaction: times the mean of the 20 candles before

-- Open this one first: what there is of each asset, and whether it is up to date.
CREATE OR REPLACE VIEW market.coverage AS
SELECT a.pair, a.market, t.timeframe, s.candles, s.first_candle, s.last_candle,
       GREATEST(0, floor(extract(epoch FROM now() - s.last_candle) / t.seconds)::int - 1) AS candles_behind,
       COALESCE(floor(extract(epoch FROM now() - s.last_candle) / t.seconds)::int <= 1, FALSE) AS up_to_date,
       (SELECT count(*) FROM market.indicators i
         WHERE i.pair = a.pair AND i.market = a.market AND i.timeframe = t.timeframe) AS with_indicators,
       (SELECT count(*) FROM market.candles f
         WHERE f.pair = a.pair AND f.market = a.market AND f.timeframe = t.timeframe AND f.confirmed_at IS NOT NULL) AS final
FROM market.assets a
CROSS JOIN (VALUES ('4h', 14400), ('1d', 86400)) AS t(timeframe, seconds)
LEFT JOIN LATERAL (
    SELECT count(*) AS candles, min(open_time) AS first_candle, max(open_time) AS last_candle
    FROM market.candles c
    WHERE c.pair = a.pair AND c.market = a.market AND c.timeframe = t.timeframe
) s ON TRUE
WHERE a.active
ORDER BY a.pair, a.market, t.timeframe;

-- The last closed candle of each asset with its main indicators.
CREATE OR REPLACE VIEW market.latest AS
SELECT DISTINCT ON (c.pair, c.market, c.timeframe)
       c.pair, c.market, c.timeframe, c.open_time, c.close, c.volume_usdt, i.sma_20, i.sma_50, i.ema_20, i.ema_50,
       i.rsi_14, i.macd, i.macd_signal, i.atr_14, i.volume_prev_ratio_20, i.close_vs_high_52w
FROM market.candles c
JOIN market.assets a USING (pair, market)
LEFT JOIN market.indicators i USING (pair, market, timeframe, open_time)
WHERE a.active
ORDER BY c.pair, c.market, c.timeframe, c.open_time DESC;

-- How each chart reads at its last closed candle. Not a signal.
CREATE OR REPLACE VIEW market.reading AS
SELECT DISTINCT ON (c.pair, c.market, c.timeframe)
       c.pair, c.timeframe, s.condition, c.close, s.support_low, s.support_high, s.resistance_low, s.resistance_high,
       s.support_reaction, s.resistance_reaction, s.broken_level, c.open_time, c.market,
       CASE WHEN c.market = 'spot' AND w.whole THEN w.mean_7d < 50000000 END AS little_volume,   -- NULL: cannot be said, see volume_note
       round(w.mean_7d / 1000000, 1) AS million_usdt_per_day,
       c.close < s.support_low AS support_lost,            -- the rule names the nearest zone even if price
       c.close > s.resistance_high AS resistance_passed,   -- has already gone through it; it cannot react then
       s.enough_history, s.volume_ratio,
       CASE WHEN w.whole IS NOT TRUE THEN 'unverified: not seven final days in a row up to yesterday'
            WHEN c.market = 'spot' THEN 'spot'
            ELSE 'perpetual contract: not comparable with the spot floor' END AS volume_note
FROM market.candles c
JOIN market.assets a USING (pair, market)
LEFT JOIN market.structure s USING (pair, market, timeframe, open_time)
LEFT JOIN LATERAL (                                        -- seven complete UTC days, the last one being yesterday
    SELECT avg(volume_usdt) AS mean_7d,
           count(*) = 7 AND bool_and(confirmed_at IS NOT NULL) AS whole
    FROM market.candles d
    WHERE d.pair = c.pair AND d.market = c.market AND d.timeframe = '1d'
      AND d.open_time >= date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC' - interval '7 days'
      AND d.open_time < date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
) w ON TRUE
WHERE a.active
ORDER BY c.pair, c.market, c.timeframe, c.open_time DESC;
