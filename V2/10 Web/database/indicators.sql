-- V2.7, phase 7: the technical measures of Build, only to be read. PREPARED BY WEB AND NOT INSTALLED: it needs the audit of Build and other words of the owner.
-- Needs schema.sql and prices.sql (its roles, its schema and its permissions). It adds ONE function, and no table, view, trigger, role nor permission on `market`. Safe to run again.
--
-- It calculates nothing. Every value is the one that indicators.py of Build left in `market.indicators_final`, as it is stored, and for the same asset, market, timeframe and opening.
-- The view holds only what still rests on candles that were confirmed, all the earlier ones of its series included: when one is corrected, it gives nothing until Build calculates again.
-- It neither reads, names nor gives the pivots, the volume of the rule, zones, conditions nor signals. What is in that view and is not given here, is not given on purpose.
BEGIN;

-- The measures of one series, with the pages of web.price_candles: the same arguments give the same candles, in the same order. Anything that is not right, no rows.
-- A candle is always there, and its measures are empty when it is not confirmed, when they are not calculated, when there is not enough history, or when its formulas are not version 1.
-- formulas: version of indicators.py that calculated it, and empty if nothing is given. **If Build changes a formula it raises that number, and this function gives nothing until it is reviewed.**
CREATE OR REPLACE FUNCTION web.price_indicators(p_pair TEXT, p_timeframe TEXT, p_before TIMESTAMPTZ DEFAULT NULL, p_count INTEGER DEFAULT 500) RETURNS TABLE (
    pair TEXT, market TEXT, timeframe TEXT, open_time TIMESTAMPTZ, earlier BOOLEAN, formulas INTEGER,
    sma_20 DOUBLE PRECISION, sma_50 DOUBLE PRECISION, ema_20 DOUBLE PRECISION, ema_50 DOUBLE PRECISION,
    rsi_14 DOUBLE PRECISION, macd DOUBLE PRECISION, macd_signal DOUBLE PRECISION, atr_14 DOUBLE PRECISION, close_vs_high_52w DOUBLE PRECISION)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH c AS (
        SELECT k.pair, k.market, k.timeframe, k.open_time, k.confirmed_at FROM market.candles k JOIN market.assets a ON (a.pair, a.market) = (k.pair, k.market) AND a.active
        WHERE k.pair = p_pair AND k.timeframe = p_timeframe AND (p_before IS NULL OR k.open_time < p_before) AND p_count BETWEEN 1 AND 1000
        ORDER BY k.open_time DESC LIMIT CASE WHEN p_count BETWEEN 1 AND 1000 THEN p_count + 1 ELSE 0 END      -- one more: it says whether there are earlier ones
    ), d AS (SELECT c.*, row_number() OVER (ORDER BY c.open_time DESC) AS n, count(*) OVER () AS found FROM c)
    SELECT d.pair, d.market, d.timeframe, d.open_time, d.found > p_count, i.formulas,
           i.sma_20, i.sma_50, i.ema_20, i.ema_50, i.rsi_14, i.macd, i.macd_signal, i.atr_14, i.close_vs_high_52w
    FROM d LEFT JOIN market.indicators_final i ON (i.pair, i.market, i.timeframe, i.open_time) = (d.pair, d.market, d.timeframe, d.open_time) AND d.confirmed_at IS NOT NULL AND i.formulas = 1
         AND i.pair = p_pair AND i.timeframe = p_timeframe      -- it says nothing new: it lets PostgreSQL look at this series only, and not at the 58
    WHERE d.n <= p_count ORDER BY d.open_time
$$;

ALTER FUNCTION web.price_indicators(TEXT, TEXT, TIMESTAMPTZ, INTEGER) OWNER TO sultan_web_owner;
REVOKE ALL ON FUNCTION web.price_indicators(TEXT, TEXT, TIMESTAMPTZ, INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION web.price_indicators(TEXT, TEXT, TIMESTAMPTZ, INTEGER) TO sultan_web;
COMMIT;
