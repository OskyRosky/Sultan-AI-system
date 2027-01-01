-- V2.7: public prices and volume, apart from the signals. Contract: MARKET_DATA/PRICE_CONTRACT.md. Needs roles.sql and schema.sql, and NOT signals.sql nor web.sql. Safe to run again.
--
-- It reads candles, assets, the hours of the downloads and the mean of the volume. It does not read, name nor need any signal: whether the signal engine is
-- certified, late or stopped changes nothing here, and nothing here says anything of a signal. So it can be put in alone, before the rest of the web.
-- Every figure of Binance goes out as text, digit by digit as it is stored: never through a binary number.
BEGIN;
CREATE SCHEMA IF NOT EXISTS web;
REVOKE ALL ON SCHEMA web FROM PUBLIC;
GRANT USAGE ON SCHEMA web, market TO sultan_web_owner;
GRANT SELECT ON market.assets, market.candles, market.indicators_final TO sultan_web_owner;
GRANT SELECT (run_id, job, status, started_at, finished_at) ON market.runs TO sultan_web_owner;      -- not its message

DO $$
BEGIN                                                                  -- the same clock as web.sql, that makes it again with the same words
    IF to_regprocedure('web.clock()') IS NULL THEN
        CREATE FUNCTION web.clock() RETURNS TIMESTAMPTZ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS 'SELECT now()';
    END IF;
END $$;

-- When the data was brought. `last_success`: the end of the last download that ended well, with its second reads.
CREATE OR REPLACE FUNCTION web.price_status() RETURNS TABLE (
    at TIMESTAMPTZ, clock_ok BOOLEAN, last_success TIMESTAMPTZ, last_status TEXT, last_started TIMESTAMPTZ, last_finished TIMESTAMPTZ)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    SELECT c.at, COALESCE(c.at >= (SELECT max(GREATEST(r.started_at, r.finished_at)) FROM market.runs r WHERE r.job = 'update'), FALSE),
           (SELECT max(r.finished_at) FROM market.runs r WHERE r.job = 'update' AND r.status = 'ok'), l.status, l.started_at, l.finished_at
    FROM (SELECT web.clock() AS at) c
    LEFT JOIN LATERAL (SELECT r.* FROM (SELECT x.run_id, x.status, x.started_at, x.finished_at FROM market.runs x WHERE x.job = 'update') r ORDER BY r.run_id DESC LIMIT 1) l ON TRUE
$$;

-- The last confirmed candle of each asset and timeframe: 58 rows, or 2 with an asset. `price_state` comes from the clock and the candles, and from nothing else:
--   current  it is the last one that has closed      waiting  one more has closed and is not confirmed yet      old  two or more      no data  none is confirmed      clock  the clock is behind the last download
-- A candle that is not confirmed is never the price: `pending` says how many there are, and `disputed` how many of them gave other values in the second read.
CREATE OR REPLACE FUNCTION web.prices(p_pair TEXT DEFAULT NULL) RETURNS TABLE (
    pair TEXT, market TEXT, timeframe TEXT, price_state TEXT, behind INTEGER, last_closed_at TIMESTAMPTZ, open_time TIMESTAMPTZ, close_time TIMESTAMPTZ,
    open TEXT, high TEXT, low TEXT, close TEXT, volume_base TEXT, volume_usdt TEXT, trades BIGINT, confirmed_at TIMESTAMPTZ, pending INTEGER, disputed INTEGER)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH s AS (
        SELECT a.pair, a.market, t.timeframe, t.length, w.at, w.clock_ok,
               to_timestamp(floor(extract(epoch FROM w.at) / extract(epoch FROM t.length)) * extract(epoch FROM t.length)) AS last_closed
        FROM market.assets a CROSS JOIN (VALUES ('4h', interval '4 hours'), ('1d', interval '1 day')) t(timeframe, length) CROSS JOIN web.price_status() w
        WHERE a.active AND (p_pair IS NULL OR a.pair = p_pair)
    ), r AS (
        SELECT s.*, k.*, k.opened + s.length AS closed, round(extract(epoch FROM s.last_closed - (k.opened + s.length)) / extract(epoch FROM s.length))::int AS late, n.pending, n.disputed
        FROM s LEFT JOIN LATERAL (
            SELECT c.open_time AS opened, c.open, c.high, c.low, c.close, c.volume_base, c.volume_usdt, c.trades, c.confirmed_at FROM market.candles c
            WHERE (c.pair, c.market, c.timeframe) = (s.pair, s.market, s.timeframe) AND c.confirmed_at IS NOT NULL ORDER BY c.open_time DESC LIMIT 1) k ON TRUE
        CROSS JOIN LATERAL (SELECT count(*)::int AS pending, count(c.disputed_at)::int AS disputed FROM market.candles c WHERE (c.pair, c.market, c.timeframe) = (s.pair, s.market, s.timeframe) AND c.confirmed_at IS NULL) n
    )
    SELECT r.pair, r.market, r.timeframe, CASE WHEN r.opened IS NULL THEN 'no data' WHEN NOT r.clock_ok OR r.late < 0 THEN 'clock' WHEN r.late = 0 THEN 'current' WHEN r.late = 1 THEN 'waiting' ELSE 'old' END,
           r.late, r.last_closed, r.opened, r.closed, r.open::text, r.high::text, r.low::text, r.close::text, r.volume_base::text, r.volume_usdt::text, r.trades, r.confirmed_at, r.pending, r.disputed
    FROM r ORDER BY r.pair, r.timeframe DESC
$$;

-- The candles of one series, oldest first, at any date. To go back: p_before is the `open_time` of the first row of the page before, and is not in the answer. `earlier`: there are more.
-- confirmation: confirmed, pending (read once) or disputed. missing_before: candles that Binance does not have just before this one. They are never filled.
-- volume_mean: of the 20 candles before, in coins. It is a calculation and not a figure of Binance, and is empty until it is calculated.
CREATE OR REPLACE FUNCTION web.price_candles(p_pair TEXT, p_timeframe TEXT, p_before TIMESTAMPTZ DEFAULT NULL, p_count INTEGER DEFAULT 500) RETURNS TABLE (
    pair TEXT, market TEXT, timeframe TEXT, open_time TIMESTAMPTZ, close_time TIMESTAMPTZ, open TEXT, high TEXT, low TEXT, close TEXT, volume_base TEXT, volume_usdt TEXT, trades BIGINT,
    confirmation TEXT, confirmed_at TIMESTAMPTZ, missing_before INTEGER, earlier BOOLEAN, volume_mean DOUBLE PRECISION)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH c AS (
        SELECT k.*, CASE k.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END AS length FROM market.candles k JOIN market.assets a ON (a.pair, a.market) = (k.pair, k.market) AND a.active
        WHERE k.pair = p_pair AND k.timeframe = p_timeframe AND (p_before IS NULL OR k.open_time < p_before) AND p_count BETWEEN 1 AND 1000
        ORDER BY k.open_time DESC LIMIT CASE WHEN p_count BETWEEN 1 AND 1000 THEN p_count + 1 ELSE 0 END      -- one more: it says what is missing before the first, and that there are earlier ones
    ), d AS (
        SELECT c.*, row_number() OVER (ORDER BY c.open_time DESC) AS n, count(*) OVER () AS found, (extract(epoch FROM c.open_time - lag(c.open_time) OVER (ORDER BY c.open_time)) / extract(epoch FROM c.length))::int - 1 AS missing FROM c
    )
    SELECT d.pair, d.market, d.timeframe, d.open_time, d.open_time + d.length, d.open::text, d.high::text, d.low::text, d.close::text, d.volume_base::text, d.volume_usdt::text, d.trades,
           CASE WHEN d.confirmed_at IS NOT NULL THEN 'confirmed' WHEN d.disputed_at IS NOT NULL THEN 'disputed' ELSE 'pending' END, d.confirmed_at, COALESCE(d.missing, 0), d.found > p_count, i.volume_prev_mean_20
    FROM d LEFT JOIN market.indicators_final i ON (i.pair, i.market, i.timeframe, i.open_time) = (d.pair, d.market, d.timeframe, d.open_time)
    WHERE d.n <= p_count ORDER BY d.open_time
$$;

-- What there is of each series since its first candle, and each stretch that Binance does not have. Without gaps: one row with `gap_from` empty.
CREATE OR REPLACE FUNCTION web.price_coverage(p_pair TEXT DEFAULT NULL) RETURNS TABLE (
    pair TEXT, market TEXT, timeframe TEXT, candles INTEGER, missing INTEGER, first_open TIMESTAMPTZ, last_open TIMESTAMPTZ, gap_from TIMESTAMPTZ, gap_until TIMESTAMPTZ, gap_candles INTEGER)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH k AS (
        SELECT c.pair, c.market, c.timeframe, c.open_time, l.length, lag(c.open_time) OVER (PARTITION BY c.pair, c.market, c.timeframe ORDER BY c.open_time) + l.length AS wanted
        FROM market.candles c JOIN market.assets a ON (a.pair, a.market) = (c.pair, c.market) AND a.active JOIN (VALUES ('4h', interval '4 hours'), ('1d', interval '1 day')) l(timeframe, length) ON l.timeframe = c.timeframe
        WHERE p_pair IS NULL OR c.pair = p_pair
    ), s AS (SELECT k.pair, k.market, k.timeframe, count(*)::int AS candles, min(k.open_time) AS first, max(k.open_time) AS last FROM k GROUP BY 1, 2, 3),
    g AS (SELECT k.*, round(extract(epoch FROM k.open_time - k.wanted) / extract(epoch FROM k.length))::int AS n FROM k WHERE k.open_time > k.wanted)
    SELECT s.pair, s.market, s.timeframe, s.candles, COALESCE((SELECT sum(g.n) FROM g WHERE (g.pair, g.market, g.timeframe) = (s.pair, s.market, s.timeframe)), 0)::int, s.first, s.last, g.wanted, g.open_time, g.n
    FROM s LEFT JOIN g ON (g.pair, g.market, g.timeframe) = (s.pair, s.market, s.timeframe) ORDER BY s.pair, s.timeframe DESC, g.wanted
$$;

DO $$
DECLARE f TEXT;
BEGIN
    FOREACH f IN ARRAY ARRAY['web.clock()', 'web.price_status()', 'web.prices(text)', 'web.price_candles(text, text, timestamptz, integer)', 'web.price_coverage(text)'] LOOP
        EXECUTE format('ALTER FUNCTION %s OWNER TO sultan_web_owner', f);
        EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f);
    END LOOP;
END $$;
GRANT USAGE ON SCHEMA web TO sultan_web;
GRANT EXECUTE ON FUNCTION web.price_status(), web.prices(TEXT), web.price_candles(TEXT, TEXT, TIMESTAMPTZ, INTEGER), web.price_coverage(TEXT) TO sultan_web;
COMMIT;
