-- V2.3: signals of rule 1.0. Information only: no order, size, capital, outcome or probability.
-- Apart from schema.sql, so that nothing here can stop the collection. Safe to run again.

-- The first time that this block ran. What closed before is historical; what closed after, live.
CREATE TABLE IF NOT EXISTS market.signal_start (
    only_one  BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (only_one),
    at        TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

-- The first decision on each reaction with high volume. Never edited.
CREATE TABLE IF NOT EXISTS market.signals (
    signal_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pair          TEXT NOT NULL,
    market        TEXT NOT NULL,
    timeframe     TEXT NOT NULL CHECK (timeframe IN ('4h', '1d')),
    side          TEXT NOT NULL CHECK (side IN ('bullish', 'bearish')),
    open_time     TIMESTAMPTZ NOT NULL,            -- the candle that gives it
    rule          TEXT NOT NULL,
    published_at  TIMESTAMPTZ NOT NULL,            -- its close, as the rule says
    origin        TEXT NOT NULL CHECK (origin IN ('live', 'historical')),
    state         TEXT NOT NULL CHECK (state IN ('issued', 'silenced')),
    decided_at    TIMESTAMPTZ NOT NULL,            -- when this row was written: issued_at, if it was issued
    condition     TEXT NOT NULL,                   -- the one that judges the candle
    zone_low      DOUBLE PRECISION NOT NULL, zone_high DOUBLE PRECISION NOT NULL, zone_pivots INTEGER NOT NULL, zone_touches INTEGER NOT NULL,
    close         DOUBLE PRECISION NOT NULL,
    volume        DOUBLE PRECISION NOT NULL,       -- in coins
    volume_mean   DOUBLE PRECISION NOT NULL,       -- of the 20 candles before
    volume_ratio  DOUBLE PRECISION NOT NULL,
    distance      DOUBLE PRECISION NOT NULL,       -- from the close to the invalidation, in ATR
    invalidation  DOUBLE PRECISION NOT NULL,
    target        DOUBLE PRECISION NOT NULL,
    silenced_by   TIMESTAMPTZ,                     -- opening of the candle of the signal that silences it: same series and side
    both_sides    BOOLEAN NOT NULL,
    daily_open    TIMESTAMPTZ,                     -- 4h only: the daily candle of the context
    daily_context TEXT CHECK (daily_context IN ('agree', 'disagree', 'no daily direction', 'unavailable')),
    daily_reason  TEXT,
    volume_note   TEXT NOT NULL CHECK (volume_note IN ('enough volume', 'little volume', 'unverified', 'perpetual contract')),
    warnings      TEXT NOT NULL,
    explanation   TEXT NOT NULL,
    run_id        BIGINT NOT NULL REFERENCES market.runs,
    UNIQUE (pair, market, timeframe, side, open_time, rule),
    FOREIGN KEY (pair, market) REFERENCES market.assets,
    CHECK ((state = 'silenced') = (silenced_by IS NOT NULL)),
    CHECK ((timeframe = '4h') = (daily_context IS NOT NULL))
);

-- What happened later to a decision, because its candles were corrected or its daily context arrived. Never edited.
CREATE TABLE IF NOT EXISTS market.signal_events (
    event_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    signal_id     BIGINT NOT NULL REFERENCES market.signals,
    kind          TEXT NOT NULL CHECK (kind IN ('issued', 'silenced', 'revised', 'withdrawn', 'reinstated')),
    state         TEXT NOT NULL CHECK (state IN ('issued', 'silenced', 'withdrawn')),      -- from now on
    decided_at    TIMESTAMPTZ NOT NULL,
    reason        TEXT NOT NULL,
    condition     TEXT NOT NULL,
    zone_low      DOUBLE PRECISION NOT NULL, zone_high DOUBLE PRECISION NOT NULL, zone_pivots INTEGER NOT NULL, zone_touches INTEGER NOT NULL,
    close         DOUBLE PRECISION NOT NULL, volume DOUBLE PRECISION NOT NULL, volume_mean DOUBLE PRECISION NOT NULL, volume_ratio DOUBLE PRECISION NOT NULL,
    distance      DOUBLE PRECISION NOT NULL, invalidation DOUBLE PRECISION NOT NULL, target DOUBLE PRECISION NOT NULL,
    silenced_by   TIMESTAMPTZ,
    both_sides    BOOLEAN NOT NULL,
    daily_open    TIMESTAMPTZ, daily_context TEXT, daily_reason TEXT, volume_note TEXT NOT NULL,
    warnings      TEXT NOT NULL,
    explanation   TEXT NOT NULL,
    run_id        BIGINT NOT NULL REFERENCES market.runs
);
CREATE INDEX IF NOT EXISTS signal_events_of ON market.signal_events (signal_id, event_id);

CREATE OR REPLACE FUNCTION market.only_add() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'market.% only grows: % is not allowed', TG_TABLE_NAME, TG_OP;
END $$;
DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['signal_start', 'signals', 'signal_events'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'only_add' AND tgrelid = ('market.' || t)::regclass) THEN
            EXECUTE format('CREATE TRIGGER only_add BEFORE UPDATE OR DELETE OR TRUNCATE ON market.%I FOR EACH STATEMENT EXECUTE FUNCTION market.only_add()', t);
        END IF;
    END LOOP;
END $$;

-- The signals as they were at a moment: what the owner could see then.
CREATE OR REPLACE FUNCTION market.signals_at(moment TIMESTAMPTZ) RETURNS TABLE (
    signal_id BIGINT, pair TEXT, market TEXT, timeframe TEXT, side TEXT, open_time TIMESTAMPTZ, rule TEXT, published_at TIMESTAMPTZ, origin TEXT,
    state TEXT, issued_at TIMESTAMPTZ, decided_at TIMESTAMPTZ, changes BIGINT, reason TEXT, condition TEXT, zone_low DOUBLE PRECISION, zone_high DOUBLE PRECISION,
    zone_pivots INTEGER, zone_touches INTEGER, close DOUBLE PRECISION, volume DOUBLE PRECISION, volume_mean DOUBLE PRECISION, volume_ratio DOUBLE PRECISION,
    distance DOUBLE PRECISION, invalidation DOUBLE PRECISION, target DOUBLE PRECISION, silenced_by TIMESTAMPTZ, both_sides BOOLEAN,
    daily_open TIMESTAMPTZ, daily_context TEXT, daily_reason TEXT, volume_note TEXT, warnings TEXT, explanation TEXT, probability TEXT)
LANGUAGE sql STABLE AS $$
    SELECT s.signal_id, s.pair, s.market, s.timeframe, s.side, s.open_time, s.rule, s.published_at, s.origin,
           v.state, i.issued_at, v.decided_at, (SELECT count(*) FROM market.signal_events n WHERE n.signal_id = s.signal_id AND n.decided_at <= moment),
           v.reason, v.condition, v.zone_low, v.zone_high, v.zone_pivots, v.zone_touches, v.close, v.volume, v.volume_mean, v.volume_ratio,
           v.distance, v.invalidation, v.target, v.silenced_by, v.both_sides, v.daily_open, v.daily_context, v.daily_reason, v.volume_note,
           v.warnings, v.explanation, 'not yet estimated'
    FROM market.signals s
    CROSS JOIN LATERAL (
        SELECT * FROM (
            SELECT 0 AS n, s.state, s.decided_at, NULL::text AS reason, s.condition, s.zone_low, s.zone_high, s.zone_pivots, s.zone_touches, s.close, s.volume,
                   s.volume_mean, s.volume_ratio, s.distance, s.invalidation, s.target, s.silenced_by, s.both_sides, s.daily_open, s.daily_context, s.daily_reason,
                   s.volume_note, s.warnings, s.explanation
            UNION ALL
            SELECT e.event_id, e.state, e.decided_at, e.reason, e.condition, e.zone_low, e.zone_high, e.zone_pivots, e.zone_touches, e.close, e.volume,
                   e.volume_mean, e.volume_ratio, e.distance, e.invalidation, e.target, e.silenced_by, e.both_sides, e.daily_open, e.daily_context, e.daily_reason,
                   e.volume_note, e.warnings, e.explanation
            FROM market.signal_events e WHERE e.signal_id = s.signal_id AND e.decided_at <= moment) x
        ORDER BY n DESC LIMIT 1) v
    LEFT JOIN LATERAL (                                    -- the first time that it was issued
        SELECT min(y.at) AS issued_at FROM (SELECT s.decided_at AS at WHERE s.state = 'issued'
            UNION ALL SELECT e.decided_at FROM market.signal_events e WHERE e.signal_id = s.signal_id AND e.state = 'issued' AND e.decided_at <= moment) y) i ON TRUE
    WHERE s.decided_at <= moment
$$;

-- What is valid today: the rule on the data as they are today. V2.4 measures these, with state = 'issued'.
CREATE OR REPLACE VIEW market.signals_today AS SELECT * FROM market.signals_at('infinity');

-- One row per asset and timeframe, always with a state.
CREATE OR REPLACE VIEW market.signals_now AS
SELECT a.pair, a.market, t.timeframe,
       CASE WHEN r.through IS NULL OR r.waiting > 0 OR g.through IS DISTINCT FROM r.through THEN 'no definitive reading'
            WHEN n.bullish AND n.bearish THEN 'bullish and bearish signals'
            WHEN n.bullish THEN 'bullish signal' WHEN n.bearish THEN 'bearish signal'
            ELSE 'no confirmed signal' END AS state,
       CASE WHEN r.through IS NULL THEN 'no candle of this series is definitive with a calculated result'
            WHEN r.waiting > 0 THEN r.waiting || ' candles wait for their second read'
            WHEN g.through IS DISTINCT FROM r.through THEN 'its signals are not calculated yet'
            WHEN n.bullish OR n.bearish THEN 'reaction with high volume'
            WHEN n.silenced THEN 'silenced: a signal of the same side was issued less than 120 hours before'
            WHEN NOT s.enough_history THEN 'fewer than 150 earlier candles'
            WHEN s.support_reaction IS NOT NULL OR s.resistance_reaction IS NOT NULL THEN 'reaction with ordinary volume, ' || trunc(s.volume_ratio::numeric, 2) || ' times the mean'
            WHEN p.close >= s.support_low AND c.low <= s.support_high AND c.close > s.support_high
              OR p.close <= s.resistance_high AND c.high >= s.resistance_low AND c.close < s.resistance_low THEN 'a price reaction that the condition does not allow'
            ELSE 'no reaction at a zone' END AS reason,
       s.condition_after AS condition_now, r.through AS candle, r.through + CASE t.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END AS closed_at,
       now() < r.through + 2 * CASE t.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END AS up_to_date,
       l.side AS last_signal, l.published_at AS last_signal_at, l.origin AS last_signal_origin, l.warnings AS last_signal_warnings
FROM market.assets a
CROSS JOIN (VALUES ('4h'), ('1d')) AS t(timeframe)
LEFT JOIN LATERAL (
    SELECT (SELECT v.through FROM market.valid_results v WHERE v.result = 'structure' AND (v.pair, v.market, v.timeframe) = (a.pair, a.market, t.timeframe)) AS through,
           (SELECT count(*) FROM market.candles w WHERE (w.pair, w.market, w.timeframe) = (a.pair, a.market, t.timeframe) AND w.confirmed_at IS NULL) AS waiting) r ON TRUE
LEFT JOIN market.calculations g ON g.result = 'signals' AND (g.pair, g.market, g.timeframe) = (a.pair, a.market, t.timeframe)
LEFT JOIN market.structure_final s ON (s.pair, s.market, s.timeframe, s.open_time) = (a.pair, a.market, t.timeframe, r.through)
LEFT JOIN market.candles c ON (c.pair, c.market, c.timeframe, c.open_time) = (a.pair, a.market, t.timeframe, r.through)
LEFT JOIN LATERAL (SELECT b.close FROM market.candles b WHERE (b.pair, b.market, b.timeframe) = (a.pair, a.market, t.timeframe) AND b.open_time < r.through
                   ORDER BY b.open_time DESC LIMIT 1) p ON TRUE
LEFT JOIN LATERAL (
    SELECT bool_or(x.state = 'issued' AND x.side = 'bullish') AS bullish, bool_or(x.state = 'issued' AND x.side = 'bearish') AS bearish, bool_or(x.state = 'silenced') AS silenced
    FROM market.signals_today x WHERE (x.pair, x.market, x.timeframe, x.open_time) = (a.pair, a.market, t.timeframe, r.through)) n ON TRUE
LEFT JOIN LATERAL (
    SELECT x.side, x.published_at, x.origin, x.warnings FROM market.signals_today x
    WHERE (x.pair, x.market, x.timeframe) = (a.pair, a.market, t.timeframe) AND x.state = 'issued' ORDER BY x.published_at DESC, x.side LIMIT 1) l ON TRUE
WHERE a.active
ORDER BY a.pair, a.market, t.timeframe;
