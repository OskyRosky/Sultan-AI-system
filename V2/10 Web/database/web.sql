-- V2.7: schema web. Contract: V2_7_CONTRACT.md. Governing scope: V2_7_WEB.md. Needs roles.sql, schema.sql and signals.sql. Safe to run again.
-- jit = off: compiling these queries took 3 to 4 seconds of the 5 that there are, and running them, a tenth.
-- What a page can know comes from here. The reserve of 2026 is applied in web._visible(), and nowhere else.
--
-- signals.sql drops signals_now, signals_today, signals_at and signals_shown and makes them again whenever its text changes. A permission
-- given on them would be lost that day, and an object that depended on them would stop the daily job. So nothing here is a view, no body
-- creates a dependency, and permissions are given only on what the engine replaces in its place. signals_shown is called and not granted:
-- it is a function open to PUBLIC that runs with the rights of who calls it. signals_today is exactly signals_shown('infinity', TRUE).
BEGIN;
CREATE SCHEMA IF NOT EXISTS web;
REVOKE ALL ON SCHEMA web FROM PUBLIC;

-- The registration of V2.4 and the opening of 2026, as V2.4 wrote them. No row: closed. Nobody of the web can write here.
-- There is no key on purpose: two rows are a fault that has to be seen, and that closes.
CREATE TABLE IF NOT EXISTS web.records (kind TEXT NOT NULL, body JSONB NOT NULL, saved_at TIMESTAMPTZ NOT NULL DEFAULT now());
REVOKE ALL ON web.records FROM PUBLIC;

GRANT USAGE ON SCHEMA web, market TO sultan_web_owner;
GRANT SELECT ON web.records TO sultan_web_owner;
GRANT SELECT ON market.assets, market.runs, market.candles, market.signals, market.signal_events, market.signal_inputs, market.signal_validity,
                market.signal_validity_now, market.valid_results, market.structure_final, market.indicators_final TO sultan_web_owner;

-- The only clock of the web. The tests replace it to move the time.
CREATE OR REPLACE FUNCTION web.clock() RETURNS TIMESTAMPTZ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS 'SELECT now()';

-- What is open. Whatever is missing, repeated or not as expected closes.
CREATE OR REPLACE FUNCTION web._gate() RETURNS TABLE (at TIMESTAMPTZ, clock_ok BOOLEAN, past_open BOOLEAN, reserve_open BOOLEAN)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH r AS (
        SELECT count(*) FILTER (WHERE kind = 'registration') AS registrations, count(*) FILTER (WHERE kind = 'opening') AS openings,
               (array_agg(body) FILTER (WHERE kind = 'registration'))[1] AS reg, (array_agg(body) FILTER (WHERE kind = 'opening'))[1] AS opn
        FROM web.records
    ), c AS (SELECT web.clock() AS at, (SELECT max(GREATEST(started_at, finished_at)) FROM market.runs) AS last_run),
    p AS (
        SELECT COALESCE(r.registrations = 1 AND r.reg ->> 'registration_sha' ~ '^[0-9a-f]{64}$' AND r.reg ->> 'audited_commit' ~ '^[0-9a-f]{40}$'
                        AND r.reg ->> 'auditor' = 'ChatGPT' AND r.reg ->> 'verdict' = 'Verified', FALSE) AS past_open, r.*
        FROM r
    )
    SELECT c.at, COALESCE(c.at >= c.last_run, FALSE), p.past_open,
           COALESCE(p.past_open AND p.openings = 1 AND c.at >= '2027-01-01 00:00+00' AND c.at >= c.last_run
                    AND p.opn ->> 'registration_sha' = p.reg ->> 'registration_sha'
                    AND (SELECT bool_and(COALESCE(p.opn ->> k ~ '^[0-9a-f]{64}$', FALSE)) FROM unnest(ARRAY['development_result_sha', 'development_audit_sha', 'second_snapshot_sha', 'snapshot_sha', 'cases_sha', 'code_sha']) k)
                    AND p.opn ->> 'date' ~ '^20[2-9][0-9]-[01][0-9]-[0-3][0-9]$' AND p.opn ->> 'date' >= '2027-01-01' AND length(btrim(p.opn ->> 'words')) >= 15, FALSE)
    FROM c CROSS JOIN p
$$;

-- THE FILTER. The five questions of "The reserve of 2026", in their order. What is not clearly allowed is not returned.
CREATE OR REPLACE FUNCTION web._visible() RETURNS TABLE (
    signal_id BIGINT, pair TEXT, timeframe TEXT, side TEXT, open_time TIMESTAMPTZ, published_at TIMESTAMPTZ, window_end TIMESTAMPTZ, current BOOLEAN, on_chart BOOLEAN,
    can_be_shown BOOLEAN, state TEXT, verification TEXT, doubt TEXT, origin TEXT, rule TEXT, issued_at TIMESTAMPTZ, decided_at TIMESTAMPTZ, silenced_by TIMESTAMPTZ,
    both_sides BOOLEAN, daily_open TIMESTAMPTZ, daily_context TEXT, daily_reason TEXT, volume_note TEXT, late BOOLEAN, corrected BOOLEAN)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH g AS MATERIALIZED (SELECT * FROM web._gate()),
    s AS MATERIALIZED (
        SELECT x.*, x.published_at + interval '120 hours' AS window_end,
               x.published_at = x.open_time + CASE x.timeframe WHEN '4h' THEN interval '4 hours' WHEN '1d' THEN interval '1 day' END AS dated
        FROM market.signals_shown('infinity', TRUE) x
    ), a AS MATERIALIZED (
        SELECT s.*, g.at, g.clock_ok, COALESCE(g.clock_ok AND s.published_at <= g.at AND g.at < s.window_end, FALSE) AS current,
               COALESCE(CASE WHEN s.published_at >= '2027-01-01 00:00+00' THEN s.published_at <= g.at                      -- 2: not reserved
                             WHEN s.window_end <= '2026-01-01 00:00+00' THEN g.past_open
                             ELSE g.reserve_open END, FALSE) AS open,                                                      -- 1: or 2026 is open
               COALESCE((s.state, s.verification) IN (('issued', 'verified'), ('issued', 'verified in part'), ('not verified now', 'not verified now'),
                         ('silenced', 'verified'), ('silenced', 'verified in part'), ('withdrawn', 'verified'), ('withdrawn', 'verified in part'), ('withdrawn', 'not verified now')), FALSE) AS known      -- 4
        FROM s CROSS JOIN g WHERE s.dated
    ), v AS MATERIALIZED (SELECT * FROM a WHERE a.open OR a.current),                                                      -- 3
    w AS (
        SELECT v.* FROM v WHERE v.silenced_by IS NULL OR EXISTS (                                                          -- 5: silenced by one that cannot be seen
            SELECT 1 FROM v b WHERE (b.pair, b.timeframe, b.side, b.open_time) = (v.pair, v.timeframe, v.side, v.silenced_by) AND b.known)
    )
    SELECT w.signal_id, w.pair, w.timeframe, w.side, w.open_time, w.published_at, w.window_end, w.current, w.open, w.known, w.state, w.verification,
           NULLIF(concat_ws(',', CASE WHEN w.verification_reason LIKE '%its candles were corrected%' THEN 'candles' END, CASE WHEN w.verification_reason LIKE '%its daily context rests%' THEN 'daily context' END,
                            CASE WHEN w.verification_reason LIKE '%its volume warning rests%' THEN 'volume' END), ''),
           w.origin, w.rule, w.issued_at, w.decided_at, w.silenced_by,
           w.both_sides AND EXISTS (SELECT 1 FROM w o WHERE (o.pair, o.timeframe, o.open_time) = (w.pair, w.timeframe, w.open_time) AND o.side <> w.side AND o.known),
           w.daily_open, w.daily_context,
           -- 5: the daily reason can name a signal. It is told while a signal of that day would be a current one, or when that day is open; never "it is hidden".
           CASE WHEN w.timeframe = '4h' AND w.daily_open IS NOT NULL
                 AND (w.clock_ok AND w.at < w.daily_open + interval '144 hours' OR w.open AND (w.daily_open + interval '1 day' >= '2027-01-01 00:00+00' OR w.daily_open + interval '144 hours' <= '2026-01-01 00:00+00' OR (SELECT reserve_open FROM g)))
                 AND (w.daily_reason LIKE '%no new signal' OR w.daily_reason NOT LIKE '%signal%' OR EXISTS (
                      SELECT 1 FROM w d WHERE (d.pair, d.timeframe, d.open_time) = (w.pair, '1d', w.daily_open) AND d.known))
                THEN w.daily_reason END,
           w.volume_note, w.warnings LIKE '%issued late%', w.warnings LIKE '%issued after a correction%'
    FROM w
$$;

-- Market, and the head of Asset: one row for each asset and timeframe, always. p_pair NULL: the whole list.
CREATE OR REPLACE FUNCTION web.market(p_pair TEXT DEFAULT NULL) RETURNS TABLE (
    pair TEXT, contract TEXT, timeframe TEXT, data_state TEXT, unread_reason TEXT, waiting INTEGER, candle TIMESTAMPTZ, closed_at TIMESTAMPTZ, last_closed_at TIMESTAMPTZ, behind INTEGER,
    condition TEXT, enough_history BOOLEAN, candle_signal TEXT, close DOUBLE PRECISION, volume DOUBLE PRECISION, volume_mean DOUBLE PRECISION, volume_ratio DOUBLE PRECISION,
    support_low DOUBLE PRECISION, support_high DOUBLE PRECISION, resistance_low DOUBLE PRECISION, resistance_high DOUBLE PRECISION)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH series AS (
        SELECT a.pair, a.market, t.timeframe, t.length, g.at, g.clock_ok, i.through AS calculated,
               (SELECT r.through FROM market.valid_results r WHERE r.result = 'structure' AND (r.pair, r.market, r.timeframe) = (a.pair, a.market, t.timeframe)) AS through,
               (SELECT count(*) FROM market.candles w WHERE (w.pair, w.market, w.timeframe) = (a.pair, a.market, t.timeframe) AND w.confirmed_at IS NULL)::int AS waiting, v.own_from,
               to_timestamp(floor(extract(epoch FROM g.at) / extract(epoch FROM t.length)) * extract(epoch FROM t.length)) AS last_closed
        FROM market.assets a CROSS JOIN (VALUES ('4h', interval '4 hours'), ('1d', interval '1 day')) t(timeframe, length) CROSS JOIN web._gate() g
        LEFT JOIN market.signal_inputs i ON (i.pair, i.market, i.timeframe) = (a.pair, a.market, t.timeframe)
        LEFT JOIN market.signal_validity_now v ON (v.pair, v.market, v.timeframe) = (a.pair, a.market, t.timeframe)
        WHERE a.active AND (p_pair IS NULL OR a.pair = p_pair)
    ), read AS (                                           -- the same question as signals_now of the engine; a test compares both
        SELECT s.*, COALESCE(s.through IS NOT NULL AND s.waiting = 0 AND s.calculated = s.through AND s.own_from > s.through, FALSE) AS good,
               s.calculated + s.length AS closed, round(extract(epoch FROM s.last_closed - (s.calculated + s.length)) / extract(epoch FROM s.length))::int AS late
        FROM series s
    ), told AS (
        SELECT r.*, CASE WHEN r.calculated IS NOT NULL AND r.at - r.closed >= interval '120 hours' THEN 'old, only its date'
                         WHEN NOT r.good OR NOT r.clock_ok OR r.late < 0 THEN 'no definitive reading'
                         WHEN r.late = 0 THEN 'current' WHEN r.late = 1 THEN 'waiting' ELSE 'old' END AS data_state FROM read r
    ), seen AS MATERIALIZED (SELECT * FROM web._visible())
    SELECT t.pair, t.market, t.timeframe, t.data_state,
           CASE WHEN t.data_state <> 'no definitive reading' THEN NULL WHEN NOT t.clock_ok OR t.late < 0 THEN 'clock' WHEN t.waiting > 0 THEN 'second read' WHEN t.through IS NULL THEN 'structure' ELSE 'signals' END,
           CASE WHEN t.data_state = 'no definitive reading' THEN t.waiting END,
           t.calculated, t.closed, t.last_closed, t.late,
           s.condition_after, s.enough_history,
           CASE WHEN f.show THEN CASE WHEN n.up AND n.down THEN 'both' WHEN n.up THEN 'bullish' WHEN n.down THEN 'bearish' ELSE 'none' END END,
           c.close::float8, c.volume_base::float8, i.volume_prev_mean_20, i.volume_prev_ratio_20,
           s.support_low, s.support_high, s.resistance_low, s.resistance_high
    FROM told t CROSS JOIN LATERAL (SELECT t.data_state IN ('current', 'waiting', 'old') AS show) f
    LEFT JOIN LATERAL (SELECT x.condition_after, x.enough_history, x.support_low, x.support_high, x.resistance_low, x.resistance_high FROM market.structure_final x WHERE f.show AND x.pair = t.pair AND x.market = t.market AND x.timeframe = t.timeframe AND x.open_time = t.calculated LIMIT 1) s ON TRUE
    LEFT JOIN LATERAL (SELECT x.close, x.volume_base FROM market.candles x WHERE f.show AND x.pair = t.pair AND x.market = t.market AND x.timeframe = t.timeframe AND x.open_time = t.calculated LIMIT 1) c ON TRUE
    LEFT JOIN LATERAL (SELECT x.volume_prev_mean_20, x.volume_prev_ratio_20 FROM market.indicators_final x WHERE f.show AND x.pair = t.pair AND x.market = t.market AND x.timeframe = t.timeframe AND x.open_time = t.calculated LIMIT 1) i ON TRUE
    LEFT JOIN LATERAL (SELECT bool_or(x.side = 'bullish') AS up, bool_or(x.side = 'bearish') AS down FROM seen x
                       WHERE (x.pair, x.timeframe, x.open_time) = (t.pair, t.timeframe, t.calculated) AND x.state = 'issued' AND x.can_be_shown) n ON TRUE
    ORDER BY t.pair, t.timeframe DESC
$$;

-- Signals that can be seen. p_current: only those whose window has not ended. Levels are those of the first issuance; the revised ones come beside them.
-- A row with can_be_shown false carries nothing but its asset and timeframe. on_chart false: it is told in words and never drawn.
CREATE OR REPLACE FUNCTION web.signals(p_pair TEXT DEFAULT NULL, p_timeframe TEXT DEFAULT NULL, p_current BOOLEAN DEFAULT TRUE) RETURNS TABLE (
    pair TEXT, timeframe TEXT, can_be_shown BOOLEAN, on_chart BOOLEAN, side TEXT, candle TIMESTAMPTZ, published_at TIMESTAMPTZ, window_end TIMESTAMPTZ, state TEXT, verification TEXT, doubt TEXT, origin TEXT, rule TEXT,
    issued_at TIMESTAMPTZ, changed_at TIMESTAMPTZ, silenced_by TIMESTAMPTZ, condition TEXT, zone_low DOUBLE PRECISION, zone_high DOUBLE PRECISION, zone_pivots INTEGER, zone_touches INTEGER, close DOUBLE PRECISION,
    volume DOUBLE PRECISION, volume_mean DOUBLE PRECISION, volume_ratio DOUBLE PRECISION, distance DOUBLE PRECISION, invalidation DOUBLE PRECISION, target DOUBLE PRECISION,
    revised_at TIMESTAMPTZ, revised_zone_low DOUBLE PRECISION, revised_zone_high DOUBLE PRECISION, revised_close DOUBLE PRECISION, revised_invalidation DOUBLE PRECISION, revised_target DOUBLE PRECISION,
    both_sides BOOLEAN, daily_candle TIMESTAMPTZ, daily_context TEXT, daily_reason TEXT, volume_note TEXT, late BOOLEAN, corrected BOOLEAN)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH v AS (SELECT * FROM web._visible() x WHERE (p_pair IS NULL OR x.pair = p_pair) AND (p_timeframe IS NULL OR x.timeframe = p_timeframe) AND (x.current OR p_current IS NOT TRUE)),
    h AS (                                                 -- the record of each one: 0 is its first decision
        SELECT s.signal_id, 0::bigint AS n, s.state, s.decided_at, s.condition, s.zone_low, s.zone_high, s.zone_pivots, s.zone_touches, s.close, s.volume, s.volume_mean, s.volume_ratio, s.distance, s.invalidation, s.target
        FROM market.signals s JOIN v USING (signal_id)
        UNION ALL
        SELECT e.signal_id, e.event_id, e.state, e.decided_at, e.condition, e.zone_low, e.zone_high, e.zone_pivots, e.zone_touches, e.close, e.volume, e.volume_mean, e.volume_ratio, e.distance, e.invalidation, e.target
        FROM market.signal_events e JOIN v USING (signal_id)
    ), first AS (SELECT DISTINCT ON (h.signal_id) h.* FROM h ORDER BY h.signal_id, h.state <> 'issued', h.n),              -- the first issuance; if there was none, the first decision
    last AS (SELECT DISTINCT ON (h.signal_id) h.* FROM h WHERE h.state = 'issued' ORDER BY h.signal_id, h.n DESC)           -- the last levels that were issued
    SELECT v.pair, v.timeframe, v.can_be_shown, v.can_be_shown AND v.on_chart, x.side, x.open_time, x.published_at, x.window_end, x.state, x.verification, x.doubt, x.origin, x.rule,
           x.issued_at, CASE WHEN x.state = 'withdrawn' THEN x.decided_at END, x.silenced_by, f.condition, f.zone_low, f.zone_high, f.zone_pivots, f.zone_touches, f.close,
           f.volume, f.volume_mean, f.volume_ratio, f.distance, f.invalidation, f.target,
           l.decided_at, l.zone_low, l.zone_high, l.close, l.invalidation, l.target,
           x.both_sides, x.daily_open, x.daily_context, x.daily_reason, x.volume_note, x.late, x.corrected
    FROM v LEFT JOIN v x ON x.signal_id = v.signal_id AND x.can_be_shown
    LEFT JOIN first f ON f.signal_id = x.signal_id
    LEFT JOIN last l ON l.signal_id = x.signal_id AND l.n <> f.n AND (l.zone_low, l.zone_high, l.close, l.invalidation, l.target) IS DISTINCT FROM (f.zone_low, f.zone_high, f.close, f.invalidation, f.target)
    ORDER BY v.can_be_shown DESC, x.published_at DESC, v.pair, v.timeframe, x.side
$$;

-- Prices and volume, at any date: they are public. No signal, reaction, zone nor level. missing_before: candles that Binance does not have just before this one.
CREATE OR REPLACE FUNCTION web.candles(p_pair TEXT, p_timeframe TEXT, p_until TIMESTAMPTZ DEFAULT NULL, p_count INTEGER DEFAULT 180) RETURNS TABLE (
    candle TIMESTAMPTZ, open DOUBLE PRECISION, high DOUBLE PRECISION, low DOUBLE PRECISION, close DOUBLE PRECISION, volume DOUBLE PRECISION, volume_mean DOUBLE PRECISION, volume_ratio DOUBLE PRECISION,
    final BOOLEAN, missing_before INTEGER)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    WITH c AS (
        SELECT k.* FROM market.candles k JOIN market.assets a ON (a.pair, a.market) = (k.pair, k.market) AND a.active
        WHERE k.pair = p_pair AND k.timeframe = p_timeframe AND (p_until IS NULL OR k.open_time <= p_until) AND p_count BETWEEN 1 AND 500
        ORDER BY k.open_time DESC LIMIT CASE WHEN p_count BETWEEN 1 AND 500 THEN p_count + 1 ELSE 0 END
    ), d AS (
        SELECT c.*, row_number() OVER (ORDER BY c.open_time DESC) AS n,
               (extract(epoch FROM c.open_time - lag(c.open_time) OVER (ORDER BY c.open_time)) / CASE c.timeframe WHEN '4h' THEN 14400 ELSE 86400 END)::int - 1 AS missing FROM c
    )
    SELECT d.open_time, d.open::float8, d.high::float8, d.low::float8, d.close::float8, d.volume_base::float8, i.volume_prev_mean_20, i.volume_prev_ratio_20, d.confirmed_at IS NOT NULL, d.missing
    FROM d LEFT JOIN market.indicators_final i ON (i.pair, i.market, i.timeframe, i.open_time) = (d.pair, d.market, d.timeframe, d.open_time)
    WHERE d.n <= p_count ORDER BY d.open_time
$$;

-- For the notices of every page. It says nothing of how many signals a run gave, nor its message.
CREATE OR REPLACE FUNCTION web.status() RETURNS TABLE (
    at TIMESTAMPTZ, clock_ok BOOLEAN, past_reserved BOOLEAN, before_2026_hidden BOOLEAN, download_status TEXT, download_started TIMESTAMPTZ, download_finished TIMESTAMPTZ,
    signals_status TEXT, signals_started TIMESTAMPTZ, signals_finished TIMESTAMPTZ)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp SET jit = off AS $$
    SELECT g.at, g.clock_ok, NOT g.reserve_open, NOT g.past_open, d.status, d.started_at, d.finished_at, s.status, s.started_at, s.finished_at
    FROM web._gate() g
    LEFT JOIN LATERAL (SELECT * FROM market.runs r WHERE r.job IN ('update', 'load files') ORDER BY r.run_id DESC LIMIT 1) d ON TRUE
    LEFT JOIN LATERAL (SELECT * FROM market.runs r WHERE r.job = 'signals' ORDER BY r.run_id DESC LIMIT 1) s ON TRUE
$$;

-- Owner and permissions, function by function. Only the four of the pages are for sultan_web.
DO $$
DECLARE f REGPROCEDURE;
BEGIN
    FOR f IN SELECT p.oid::regprocedure FROM pg_proc p WHERE p.pronamespace = 'web'::regnamespace LOOP
        EXECUTE format('ALTER FUNCTION %s OWNER TO sultan_web_owner', f);
        EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC', f);
    END LOOP;
END $$;
GRANT USAGE ON SCHEMA web TO sultan_web;
GRANT EXECUTE ON FUNCTION web.market(TEXT), web.signals(TEXT, TEXT, BOOLEAN), web.candles(TEXT, TEXT, TIMESTAMPTZ, INTEGER), web.status() TO sultan_web;
COMMIT;
