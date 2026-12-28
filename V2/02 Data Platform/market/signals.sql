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

-- Which data each calculation of signals was made of. Not the record: one row per series, replaced in each run.
CREATE TABLE IF NOT EXISTS market.signal_inputs (
    pair TEXT NOT NULL, market TEXT NOT NULL, timeframe TEXT NOT NULL,
    through        TIMESTAMPTZ NOT NULL,           -- last candle whose structure was used
    seen           TIMESTAMPTZ,                    -- the latest second read among those candles
    formulas       INTEGER NOT NULL,               -- version of structure.py
    daily_through  TIMESTAMPTZ, daily_seen TIMESTAMPTZ, daily_formulas INTEGER,      -- 4h only: the same of its daily series
    volume_seen    TIMESTAMPTZ,                    -- the latest second read among all its daily candles
    run_id         BIGINT NOT NULL REFERENCES market.runs,
    PRIMARY KEY (pair, market, timeframe)
);
CREATE INDEX IF NOT EXISTS candles_confirmed ON market.candles (pair, market, timeframe, confirmed_at);

-- The run of the download that a run of signals follows, and what each run of signals did with each series.
ALTER TABLE market.runs ADD COLUMN IF NOT EXISTS for_run BIGINT REFERENCES market.runs;
CREATE TABLE IF NOT EXISTS market.signal_work (
    run_id      BIGINT NOT NULL REFERENCES market.runs,
    pair TEXT NOT NULL, market TEXT NOT NULL, timeframe TEXT NOT NULL,
    read        BOOLEAN NOT NULL,                  -- FALSE: no definitive reading, nothing was calculated
    after_open  TIMESTAMPTZ,                       -- candles that open after this one...
    through     TIMESTAMPTZ,                       -- ...and up to this one were treated for the first time
    candles     INTEGER NOT NULL,
    PRIMARY KEY (run_id, pair, market, timeframe)
);

-- First run of each version of signals.py. The 48 hours of criterion 9 count from that of the version in use.
CREATE TABLE IF NOT EXISTS market.signal_versions (version INTEGER PRIMARY KEY, at TIMESTAMPTZ NOT NULL);

-- When something recorded stopped being verifiable, and when it was again. A row only when that changes.
CREATE TABLE IF NOT EXISTS market.signal_validity (
    validity_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    at          TIMESTAMPTZ NOT NULL,
    pair TEXT NOT NULL, market TEXT NOT NULL, timeframe TEXT NOT NULL,
    own_from    TIMESTAMPTZ,                       -- signals of candles from this one on are not verified. NULL: all are
    daily_from  TIMESTAMPTZ,                       -- nor daily contexts from this day on
    volume_days TIMESTAMPTZ[] NOT NULL,            -- nor volume warnings that need one of these days
    run_id      BIGINT NOT NULL REFERENCES market.runs
);

CREATE OR REPLACE FUNCTION market.only_add() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'market.% only grows: % is not allowed', TG_TABLE_NAME, TG_OP;
END $$;
DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['signal_start', 'signals', 'signal_events', 'signal_work', 'signal_versions', 'signal_validity'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'only_add' AND tgrelid = ('market.' || t)::regclass) THEN
            EXECUTE format('CREATE TRIGGER only_add BEFORE UPDATE OR DELETE OR TRUNCATE ON market.%I FOR EACH STATEMENT EXECUTE FUNCTION market.only_add()', t);
        END IF;
    END LOOP;
END $$;

-- Views and functions only, no data. CASCADE: in the first version the view rested on the function, and now it is the other way.
DROP VIEW IF EXISTS market.signals_now;
DROP FUNCTION IF EXISTS market.signals_at(TIMESTAMPTZ) CASCADE;
DROP VIEW IF EXISTS market.signals_today CASCADE;
DROP FUNCTION IF EXISTS market.signals_shown(TIMESTAMPTZ, BOOLEAN);

-- 1. RECORDED: each decision with its last event up to a moment. It never says whether it can still be verified.
CREATE OR REPLACE FUNCTION market.signals_recorded(moment TIMESTAMPTZ) RETURNS TABLE (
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

-- 2. VERIFIABLE NOW, from the candles themselves and not from the last calculation. A candle puts in doubt what was
-- calculated with it if it has no second read, or if that read is later than the calculation: it was corrected since.
CREATE OR REPLACE VIEW market.signal_validity_now AS
SELECT a.pair, a.market, t.timeframe,
       CASE WHEN i.through IS NULL OR c.formulas IS DISTINCT FROM i.formulas THEN '-infinity'::timestamptz
            ELSE LEAST(i.through + CASE t.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END,
                       (SELECT min(k.open_time) FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, t.timeframe) AND k.confirmed_at IS NULL),
                       (SELECT min(k.open_time) FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, t.timeframe) AND k.confirmed_at > i.seen)) END AS own_from,
       CASE WHEN t.timeframe = '1d' THEN NULL
            WHEN i.daily_through IS NULL OR d.formulas IS DISTINCT FROM i.daily_formulas THEN '-infinity'::timestamptz
            ELSE LEAST(i.daily_through + interval '1 day',
                       (SELECT min(k.open_time) FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, '1d') AND k.confirmed_at IS NULL),
                       (SELECT min(k.open_time) FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, '1d') AND k.confirmed_at > i.daily_seen)) END AS daily_from,
       ARRAY(SELECT k.open_time FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, '1d') AND k.confirmed_at IS NULL
             UNION ALL SELECT k.open_time FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, '1d') AND k.confirmed_at > i.volume_seen ORDER BY 1) AS volume_days
FROM market.assets a
CROSS JOIN (VALUES ('4h'), ('1d')) AS t(timeframe)
LEFT JOIN market.signal_inputs i ON (i.pair, i.market, i.timeframe) = (a.pair, a.market, t.timeframe)
LEFT JOIN market.calculations c ON c.result = 'structure' AND (c.pair, c.market, c.timeframe) = (a.pair, a.market, t.timeframe)
LEFT JOIN market.calculations d ON d.result = 'structure' AND (d.pair, d.market, d.timeframe) = (a.pair, a.market, '1d');

-- 3. SHOWN: the record, with what cannot be verified said so. Nothing recorded is lost: it is in the columns recorded_*.
CREATE FUNCTION market.signals_shown(moment TIMESTAMPTZ, live BOOLEAN) RETURNS TABLE (
    signal_id BIGINT, pair TEXT, market TEXT, timeframe TEXT, side TEXT, open_time TIMESTAMPTZ, rule TEXT, published_at TIMESTAMPTZ, origin TEXT,
    state TEXT, verification TEXT, verification_reason TEXT, issued_at TIMESTAMPTZ, decided_at TIMESTAMPTZ, changes BIGINT, reason TEXT, condition TEXT,
    zone_low DOUBLE PRECISION, zone_high DOUBLE PRECISION, zone_pivots INTEGER, zone_touches INTEGER, close DOUBLE PRECISION, volume DOUBLE PRECISION,
    volume_mean DOUBLE PRECISION, volume_ratio DOUBLE PRECISION, distance DOUBLE PRECISION, invalidation DOUBLE PRECISION, target DOUBLE PRECISION,
    silenced_by TIMESTAMPTZ, both_sides BOOLEAN, daily_open TIMESTAMPTZ, daily_context TEXT, daily_reason TEXT, volume_note TEXT, warnings TEXT, explanation TEXT,
    probability TEXT, recorded_state TEXT, recorded_daily_context TEXT, recorded_daily_reason TEXT, recorded_volume_note TEXT, recorded_warnings TEXT)
LANGUAGE sql STABLE AS $$
    WITH validity AS MATERIALIZED (
        SELECT n.pair, n.market, n.timeframe, n.own_from, n.daily_from, n.volume_days FROM market.signal_validity_now n WHERE live
        UNION ALL
        SELECT * FROM (SELECT DISTINCT ON (l.pair, l.market, l.timeframe) l.pair, l.market, l.timeframe, l.own_from, l.daily_from, l.volume_days
                       FROM market.signal_validity l WHERE NOT live AND l.at <= moment ORDER BY l.pair, l.market, l.timeframe, l.validity_id DESC) x
    ), checked AS (
        SELECT r.*, (v.own_from IS NULL OR r.open_time < v.own_from) AS own_ok,
               (r.timeframe = '1d' OR r.daily_context = 'unavailable' OR v.daily_from IS NULL OR r.daily_open < v.daily_from) AS context_ok,
               (r.volume_note IN ('unverified', 'perpetual contract') OR NOT EXISTS (
                    SELECT 1 FROM unnest(v.volume_days) AS b(day) WHERE b.day < date_trunc('day', r.open_time AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
                      AND b.day >= date_trunc('day', r.open_time AT TIME ZONE 'UTC') AT TIME ZONE 'UTC' - interval '7 days')) AS volume_ok
        FROM market.signals_recorded(moment) r LEFT JOIN validity v ON (v.pair, v.market, v.timeframe) = (r.pair, r.market, r.timeframe)
    ), now_known AS (
        SELECT c.*, CASE WHEN c.context_ok THEN c.daily_context ELSE 'unavailable' END AS context_now, CASE WHEN c.volume_ok THEN c.volume_note ELSE 'unverified' END AS note_now,
               concat_ws('; ', CASE WHEN NOT c.own_ok THEN 'its candles were corrected or lost their second read, and it has not been calculated again' END,
                               CASE WHEN NOT c.context_ok THEN 'its daily context rests on daily candles in that situation' END,
                               CASE WHEN NOT c.volume_ok THEN 'its volume warning rests on daily candles in that situation' END) AS doubt
        FROM checked c
    ), worded AS (
        SELECT k.*, concat_ws('; ', CASE WHEN NOT k.own_ok AND k.state <> 'withdrawn' THEN 'NOT VERIFIED NOW' END,
                   CASE k.note_now WHEN 'little volume' THEN 'little volume: below USD 50M a day' WHEN 'unverified' THEN 'volume unverified: seven final days are not available'
                                   WHEN 'perpetual contract' THEN 'perpetual contract: its volume is not spot volume' END,
                   CASE WHEN k.both_sides THEN 'both sides: this candle also gives the opposite signal' END,
                   CASE WHEN k.context_now = 'unavailable' THEN 'daily context unavailable' END,
                   CASE WHEN k.warnings LIKE '%issued late%' THEN 'issued late: more than 30 minutes after the close' END,
                   CASE WHEN k.warnings LIKE '%issued after a correction%' THEN 'issued after a correction of the candles' END) AS warnings_now
        FROM now_known k
    )
    SELECT w.signal_id, w.pair, w.market, w.timeframe, w.side, w.open_time, w.rule, w.published_at, w.origin,
           CASE WHEN w.own_ok OR w.state = 'withdrawn' THEN w.state ELSE 'not verified now' END,
           CASE WHEN NOT w.own_ok THEN 'not verified now' WHEN w.doubt <> '' THEN 'verified in part' ELSE 'verified' END, NULLIF(w.doubt, ''),
           w.issued_at, w.decided_at, w.changes, w.reason, w.condition, w.zone_low, w.zone_high, w.zone_pivots, w.zone_touches, w.close, w.volume, w.volume_mean,
           w.volume_ratio, w.distance, w.invalidation, w.target, w.silenced_by, w.both_sides, w.daily_open, w.context_now,
           CASE WHEN w.context_ok THEN w.daily_reason ELSE 'daily candles not verified now' END, w.note_now, w.warnings_now,
           CASE WHEN w.doubt = '' THEN w.explanation ELSE 'NOT VERIFIED NOW: ' || w.doubt || '. What was recorded: ' || w.explanation END,
           w.probability, w.state, w.daily_context, w.daily_reason, w.volume_note, w.warnings
    FROM worded w
$$;

-- THE SOURCE FOR THE WEB (V2.7) AND FOR V2.4. A signal is valid only with state = 'issued'.
CREATE VIEW market.signals_today AS SELECT * FROM market.signals_shown('infinity', TRUE);

-- What the owner could see at a moment. Between a correction and the next run, a few minutes, the live view knows more than this one.
CREATE FUNCTION market.signals_at(moment TIMESTAMPTZ) RETURNS SETOF market.signals_today LANGUAGE sql STABLE AS 'SELECT * FROM market.signals_shown(moment, FALSE)';

-- One row per asset and timeframe, always with a state, and never with something that is not verified.
CREATE VIEW market.signals_now AS
WITH shown AS MATERIALIZED (SELECT * FROM market.signals_today),
series AS (
    SELECT a.pair, a.market, t.timeframe, i.through AS calculated, v.own_from,
           (SELECT r.through FROM market.valid_results r WHERE r.result = 'structure' AND (r.pair, r.market, r.timeframe) = (a.pair, a.market, t.timeframe)) AS through,
           (SELECT count(*) FROM market.candles w WHERE (w.pair, w.market, w.timeframe) = (a.pair, a.market, t.timeframe) AND w.confirmed_at IS NULL) AS waiting,
           CASE t.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END AS length
    FROM market.assets a
    CROSS JOIN (VALUES ('4h'), ('1d')) AS t(timeframe)
    LEFT JOIN market.signal_inputs i ON (i.pair, i.market, i.timeframe) = (a.pair, a.market, t.timeframe)
    LEFT JOIN market.signal_validity_now v ON (v.pair, v.market, v.timeframe) = (a.pair, a.market, t.timeframe)
    WHERE a.active
), read AS (
    SELECT x.*, COALESCE(x.through IS NOT NULL AND x.waiting = 0 AND x.calculated = x.through AND x.own_from > x.through, FALSE) AS good FROM series x
)
SELECT r.pair, r.market, r.timeframe,
       CASE WHEN NOT r.good THEN 'no definitive reading' WHEN n.bullish AND n.bearish THEN 'bullish and bearish signals'
            WHEN n.bullish THEN 'bullish signal' WHEN n.bearish THEN 'bearish signal' ELSE 'no confirmed signal' END AS state,
       CASE WHEN r.waiting > 0 THEN r.waiting || ' candles wait for their second read'
            WHEN r.through IS NULL THEN 'its structure is not calculated on the candles as they are now'
            WHEN NOT r.good THEN 'its signals are not calculated on the candles as they are now'
            WHEN n.bullish OR n.bearish THEN 'reaction with high volume'
            WHEN n.silenced THEN 'silenced: a signal of the same side was issued less than 120 hours before'
            WHEN NOT s.enough_history THEN 'fewer than 150 earlier candles'
            WHEN s.support_reaction IS NOT NULL OR s.resistance_reaction IS NOT NULL THEN 'reaction with ordinary volume, ' || trunc(s.volume_ratio::numeric, 2) || ' times the mean'
            WHEN p.close >= s.support_low AND c.low <= s.support_high AND c.close > s.support_high
              OR p.close <= s.resistance_high AND c.high >= s.resistance_low AND c.close < s.resistance_low THEN 'a price reaction that the condition does not allow'
            ELSE 'no reaction at a zone' END AS reason,
       CASE WHEN r.good THEN s.condition_after END AS condition_now, r.calculated AS candle, r.calculated + r.length AS closed_at,
       r.good AND now() < r.calculated + 2 * r.length AS up_to_date,
       l.side AS last_signal, l.published_at AS last_signal_at, l.origin AS last_signal_origin, l.verification AS last_signal_verification,
       l.daily_context AS last_signal_daily_context, l.warnings AS last_signal_warnings,
       (SELECT count(*) FROM shown x WHERE (x.pair, x.market, x.timeframe) = (r.pair, r.market, r.timeframe) AND x.verification <> 'verified') AS signals_in_doubt
FROM read r
LEFT JOIN market.structure_final s ON r.good AND (s.pair, s.market, s.timeframe, s.open_time) = (r.pair, r.market, r.timeframe, r.through)
LEFT JOIN market.candles c ON (c.pair, c.market, c.timeframe, c.open_time) = (r.pair, r.market, r.timeframe, r.through)
LEFT JOIN LATERAL (SELECT b.close FROM market.candles b WHERE (b.pair, b.market, b.timeframe) = (r.pair, r.market, r.timeframe) AND b.open_time < r.through
                   ORDER BY b.open_time DESC LIMIT 1) p ON TRUE
LEFT JOIN LATERAL (
    SELECT bool_or(x.state = 'issued' AND x.side = 'bullish') AS bullish, bool_or(x.state = 'issued' AND x.side = 'bearish') AS bearish, bool_or(x.state = 'silenced') AS silenced
    FROM shown x WHERE (x.pair, x.market, x.timeframe, x.open_time) = (r.pair, r.market, r.timeframe, r.through)) n ON TRUE
LEFT JOIN LATERAL (
    SELECT x.* FROM shown x WHERE (x.pair, x.market, x.timeframe) = (r.pair, r.market, r.timeframe) AND x.state = 'issued' ORDER BY x.published_at DESC, x.side LIMIT 1) l ON TRUE
ORDER BY r.pair, r.market, r.timeframe;
