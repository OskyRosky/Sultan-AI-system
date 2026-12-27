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
