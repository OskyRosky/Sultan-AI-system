-- V2.4, step 6: results for the web and follow-up of new signals. Contract: V2_4_WEB_CONTRACT.md. Safe to run again.
-- A schema of its own. It reads nothing of `market`, and nothing of `market` depends on it.
CREATE SCHEMA IF NOT EXISTS evaluation;

CREATE TABLE IF NOT EXISTS evaluation.versions (
    version       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    period        TEXT NOT NULL CHECK (period IN ('development', '2026')),
    rule          TEXT NOT NULL,
    first_moment  TIMESTAMPTZ NOT NULL, last_moment TIMESTAMPTZ NOT NULL,
    run           INTEGER NOT NULL, commit TEXT NOT NULL,
    registration_sha TEXT NOT NULL, code_sha TEXT NOT NULL, snapshot_sha TEXT NOT NULL, cases_sha TEXT NOT NULL,
    result_sha    TEXT NOT NULL UNIQUE,
    calculated_at TIMESTAMPTZ NOT NULL,
    replaces      INTEGER REFERENCES evaluation.versions, reason TEXT,
    left_out_cases INTEGER NOT NULL CHECK (left_out_cases >= 0), left_out_issued INTEGER NOT NULL CHECK (left_out_issued >= 0),      -- between periods: in no table, and said
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CHECK ((replaces IS NULL) = (reason IS NULL))
);
-- Who moved a version from one state to another, and with which words. The last row is its state.
CREATE TABLE IF NOT EXISTS evaluation.publication (
    n BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, version INTEGER NOT NULL REFERENCES evaluation.versions, at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    state TEXT NOT NULL CHECK (state IN ('calculated', 'audited', 'published', 'withdrawn')), by TEXT NOT NULL, words TEXT NOT NULL,
    CHECK (state = 'calculated' OR (by = 'Owner' AND length(btrim(words)) >= 10))
);
CREATE TABLE IF NOT EXISTS evaluation.comparisons (
    version INTEGER NOT NULL REFERENCES evaluation.versions, timeframe TEXT NOT NULL CHECK (timeframe IN ('4h', '1d')), side TEXT NOT NULL CHECK (side IN ('bullish', 'bearish')),
    cases_high INTEGER NOT NULL, cases_ordinary INTEGER NOT NULL, estimate DOUBLE PRECISION, low DOUBLE PRECISION, high DOUBLE PRECISION,
    verdict TEXT CHECK (verdict IN ('favorable', 'unfavorable', 'inconclusive')),            -- of the rule. NULL in 2026
    conclusion TEXT CHECK (conclusion IN ('favorable', 'unfavorable', 'inconclusive', 'none')),  -- what it supports: 'none' with a label of E-6
    label TEXT NOT NULL, reason TEXT NOT NULL, detail JSONB NOT NULL,
    PRIMARY KEY (version, timeframe, side),
    CHECK ((verdict IS NULL) = (conclusion IS NULL)), CHECK (label = '' OR conclusion IS NULL OR conclusion = 'none'), CHECK (label <> '' OR conclusion IS NOT DISTINCT FROM verdict),
    CHECK ((low IS NULL) = (high IS NULL) AND low <= high)
);
CREATE TABLE IF NOT EXISTS evaluation.readings (
    development_version INTEGER NOT NULL REFERENCES evaluation.versions, reserve_version INTEGER NOT NULL REFERENCES evaluation.versions, timeframe TEXT NOT NULL, side TEXT NOT NULL,
    reading TEXT NOT NULL CHECK (reading IN ('same direction', 'not consistent', 'not assessable', 'described')), PRIMARY KEY (development_version, reserve_version, timeframe, side)
);
CREATE TABLE IF NOT EXISTS evaluation.shares (
    version INTEGER NOT NULL REFERENCES evaluation.versions, kind TEXT NOT NULL CHECK (kind IN ('all', 'group', 'year', 'band', 'asset', 'similar')), value TEXT NOT NULL,
    timeframe TEXT NOT NULL, side TEXT NOT NULL, volume TEXT NOT NULL CHECK (volume IN ('high', 'ordinary')), band TEXT NOT NULL,
    total INTEGER NOT NULL, open INTEGER NOT NULL, excluded INTEGER NOT NULL, complete INTEGER NOT NULL, months INTEGER NOT NULL, first_day DATE NOT NULL, last_day DATE NOT NULL, enough BOOLEAN NOT NULL,
    hit INTEGER, miss INTEGER, unresolved INTEGER, detail JSONB NOT NULL,
    PRIMARY KEY (version, kind, value, timeframe, side, volume, band),
    CHECK (total = open + excluded + complete), CHECK (hit IS NULL OR hit + miss + unresolved = complete), CHECK ((hit IS NULL) = (miss IS NULL) AND (hit IS NULL) = (unresolved IS NULL)),
    CHECK (enough = (complete >= 30 AND months >= 12)),
    CHECK (kind <> 'similar' OR enough = (hit IS NOT NULL)), CHECK (kind <> 'similar' OR enough OR detail = '{}')      -- E-4: below its minimum there is nothing to tell
);
CREATE TABLE IF NOT EXISTS evaluation.sensitivity (
    version INTEGER NOT NULL REFERENCES evaluation.versions, "check" TEXT NOT NULL, timeframe TEXT NOT NULL, side TEXT NOT NULL, cases_high INTEGER NOT NULL, cases_ordinary INTEGER NOT NULL,
    estimate DOUBLE PRECISION, low DOUBLE PRECISION, high DOUBLE PRECISION, reason TEXT NOT NULL, PRIMARY KEY (version, "check", timeframe, side)
);
CREATE TABLE IF NOT EXISTS evaluation.limits (version INTEGER NOT NULL REFERENCES evaluation.versions, n INTEGER NOT NULL, text TEXT NOT NULL, PRIMARY KEY (version, n));

-- E-5. One row each time that what is known of a signal changes. The last one is in force; the former ones stay.
CREATE TABLE IF NOT EXISTS evaluation.followup (
    n BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, signal_id BIGINT NOT NULL, at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    known_at TIMESTAMPTZ NOT NULL,                                                                                 -- the moment that this version tells: now, or just before a correction that came between two follow-ups
    run BIGINT NOT NULL,                                                                                           -- the last one of market.runs when it was written
    rule TEXT NOT NULL, pair TEXT NOT NULL, timeframe TEXT NOT NULL, side TEXT NOT NULL,
    published_at TIMESTAMPTZ NOT NULL, issued_at TIMESTAMPTZ NOT NULL, window_end TIMESTAMPTZ NOT NULL,
    close DOUBLE PRECISION NOT NULL, invalidation DOUBLE PRECISION NOT NULL, target DOUBLE PRECISION NOT NULL,       -- those of its first issuance
    state TEXT NOT NULL CHECK (state IN ('open', 'excluded', 'complete')), waiting BOOLEAN NOT NULL,                -- open with its window ended
    result TEXT CHECK (result IN ('hit', 'miss', 'unresolved')), decided_at TIMESTAMPTZ, class TEXT CHECK (class IN ('on time', 'delayed', 'decided before it was issued')),
    revised_result TEXT CHECK (revised_result IN ('hit', 'miss', 'unresolved')),
    revisions TEXT NOT NULL,                                                                                       -- each revision that was issued with other levels, with its moment and its own outcome
    withdrawn BOOLEAN NOT NULL,                                                                                    -- now. A reinstated one is not
    marks TEXT NOT NULL,                                                                                           -- each withdrawal, revision and reinstatement, with its moment
    reason TEXT NOT NULL,                                                                                          -- why it waits or is excluded
    change TEXT NOT NULL CHECK (change <> ''),                                                                     -- why this version was written
    CHECK (window_end = published_at + interval '120 hours'), CHECK (issued_at >= published_at), CHECK (published_at >= '2027-01-01 00:00+00'), CHECK (state = 'open' OR NOT waiting),
    CHECK ((state = 'complete') = (result IS NOT NULL) AND (result IS NULL) = (decided_at IS NULL) AND (result IS NULL) = (class IS NULL)), CHECK (decided_at > published_at AND decided_at <= window_end)
);
CREATE INDEX IF NOT EXISTS followup_of ON evaluation.followup (signal_id, n DESC);

CREATE OR REPLACE FUNCTION evaluation.only_add() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'evaluation.% only grows: % is not allowed', TG_TABLE_NAME, TG_OP;
END $$;
-- Rule, P, I and the levels of a signal are the same in all its versions.
CREATE OR REPLACE FUNCTION evaluation.same_signal() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM evaluation.followup f WHERE f.signal_id = NEW.signal_id AND (f.rule, f.pair, f.timeframe, f.side, f.published_at, f.issued_at, f.close, f.invalidation, f.target)
               IS DISTINCT FROM (NEW.rule, NEW.pair, NEW.timeframe, NEW.side, NEW.published_at, NEW.issued_at, NEW.close, NEW.invalidation, NEW.target)) THEN
        RAISE EXCEPTION 'signal % cannot change its publication, issuance nor first levels', NEW.signal_id;
    END IF;
    RETURN NEW;
END $$;
-- calculated -> audited -> published <-> withdrawn. Nothing is published without its audit.
CREATE OR REPLACE FUNCTION evaluation.next_state() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE before TEXT;
BEGIN
    PERFORM 1 FROM evaluation.versions WHERE version = NEW.version FOR UPDATE;
    SELECT p.state INTO before FROM evaluation.publication p WHERE p.version = NEW.version ORDER BY n DESC LIMIT 1;
    IF ((before IS NULL AND NEW.state = 'calculated') OR (before = 'calculated' AND NEW.state = 'audited') OR (before IN ('audited', 'withdrawn') AND NEW.state = 'published') OR (before = 'published' AND NEW.state = 'withdrawn')) IS NOT TRUE THEN      -- without a former state the comparison is unknown, and that is a no
        RAISE EXCEPTION 'version % cannot go from % to %', NEW.version, COALESCE(before, 'nothing'), NEW.state;
    END IF;
    RETURN NEW;
END $$;
DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['versions', 'publication', 'comparisons', 'readings', 'shares', 'sensitivity', 'limits', 'followup'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'only_add' AND tgrelid = ('evaluation.' || t)::regclass) THEN
            EXECUTE format('CREATE TRIGGER only_add BEFORE UPDATE OR DELETE OR TRUNCATE ON evaluation.%I FOR EACH STATEMENT EXECUTE FUNCTION evaluation.only_add()', t);
        END IF;
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'same_signal' AND tgrelid = 'evaluation.followup'::regclass) THEN
        CREATE TRIGGER same_signal BEFORE INSERT ON evaluation.followup FOR EACH ROW EXECUTE FUNCTION evaluation.same_signal();
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'next_state' AND tgrelid = 'evaluation.publication'::regclass) THEN
        CREATE TRIGGER next_state BEFORE INSERT ON evaluation.publication FOR EACH ROW EXECUTE FUNCTION evaluation.next_state();
    END IF;
END $$;
REVOKE ALL ON SCHEMA evaluation FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA evaluation FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA evaluation FROM PUBLIC;

-- What may be seen: for each period, the last version, and only if it is published. A withdrawn correction does not bring the old one back.
-- 2026 is never seen alone: only while the development version that it was read with is in force too.
CREATE OR REPLACE VIEW evaluation.in_force AS
WITH last AS (
    SELECT v.* FROM (SELECT DISTINCT ON (x.period) x.* FROM evaluation.versions x
                     WHERE EXISTS (SELECT 1 FROM evaluation.publication p WHERE p.version = x.version AND p.state = 'published') ORDER BY x.period, x.version DESC) v
    WHERE (SELECT p.state FROM evaluation.publication p WHERE p.version = v.version ORDER BY p.n DESC LIMIT 1) = 'published')
SELECT l.version, l.period, l.rule, l.first_moment, l.last_moment, l.run, l.commit, l.registration_sha, l.code_sha, l.snapshot_sha, l.cases_sha, l.result_sha, l.calculated_at,
       CASE WHEN w.seen THEN l.replaces END AS replaces, CASE WHEN w.seen THEN l.reason END AS reason, l.left_out_cases, l.left_out_issued, l.loaded_at      -- what it corrects is told only while that is published too
FROM last l CROSS JOIN LATERAL (SELECT (SELECT p.state FROM evaluation.publication p WHERE p.version = l.replaces ORDER BY p.n DESC LIMIT 1) IS NOT DISTINCT FROM 'published' AS seen) w
WHERE l.period = 'development' OR EXISTS (SELECT 1 FROM evaluation.readings r JOIN last d ON d.version = r.development_version AND d.period = 'development' WHERE r.reserve_version = l.version);

CREATE OR REPLACE VIEW evaluation.results_shown AS
SELECT f.version, f.period, f.calculated_at, f.replaces, f.reason AS correction, c.timeframe, c.side, c.cases_high, c.cases_ordinary, c.estimate, c.low, c.high, c.verdict, c.conclusion, c.label, c.reason, c.detail
FROM evaluation.in_force f JOIN evaluation.comparisons c USING (version);

-- Only with both versions in force: if one is withdrawn, the whole reading disappears.
CREATE OR REPLACE VIEW evaluation.readings_shown AS
SELECT r.development_version, r.reserve_version, r.timeframe, r.side, CASE WHEN a.label = '' AND b.label = '' THEN r.reading ELSE 'described' END AS reading      -- with a label of E-6 on either side, no direction
FROM evaluation.readings r JOIN evaluation.in_force d ON d.version = r.development_version AND d.period = 'development' JOIN evaluation.in_force t ON t.version = r.reserve_version AND t.period = '2026'
JOIN evaluation.comparisons a ON (a.version, a.timeframe, a.side) = (r.development_version, r.timeframe, r.side) JOIN evaluation.comparisons b ON (b.version, b.timeframe, b.side) = (r.reserve_version, r.timeframe, r.side);

CREATE OR REPLACE VIEW evaluation.shares_shown AS SELECT f.period, s.* FROM evaluation.in_force f JOIN evaluation.shares s USING (version);
CREATE OR REPLACE VIEW evaluation.sensitivity_shown AS SELECT f.period, s.* FROM evaluation.in_force f JOIN evaluation.sensitivity s USING (version);
CREATE OR REPLACE VIEW evaluation.limits_shown AS SELECT f.period, l.* FROM evaluation.in_force f JOIN evaluation.limits l USING (version);
CREATE OR REPLACE VIEW evaluation.left_out_shown AS SELECT version, period, left_out_cases, left_out_issued FROM evaluation.in_force;
CREATE OR REPLACE VIEW evaluation.followup_now AS SELECT DISTINCT ON (signal_id) * FROM evaluation.followup ORDER BY signal_id, n DESC;

-- The four sums of E-5. One row for each asset, timeframe, side and month, and all of them add up.
CREATE OR REPLACE VIEW evaluation.followup_sums AS
SELECT pair, timeframe, side, to_char(published_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month, count(*) AS issued,
       count(*) FILTER (WHERE state = 'open') AS open, count(*) FILTER (WHERE state = 'open' AND NOT waiting) AS running, count(*) FILTER (WHERE waiting) AS waiting,
       count(*) FILTER (WHERE state = 'excluded') AS excluded, count(*) FILTER (WHERE state = 'complete') AS complete,
       count(*) FILTER (WHERE class = 'on time') AS on_time, count(*) FILTER (WHERE class = 'delayed') AS delayed, count(*) FILTER (WHERE class = 'decided before it was issued') AS decided_before,
       count(*) FILTER (WHERE result = 'hit') AS hit, count(*) FILTER (WHERE result = 'miss') AS miss, count(*) FILTER (WHERE result = 'unresolved') AS unresolved, count(*) FILTER (WHERE withdrawn) AS withdrawn
FROM evaluation.followup_now GROUP BY 1, 2, 3, 4;

-- The same table without the ones that are withdrawn now.
CREATE OR REPLACE VIEW evaluation.followup_sums_without_withdrawn AS
SELECT pair, timeframe, side, to_char(published_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month, count(*) AS issued,
       count(*) FILTER (WHERE state = 'open') AS open, count(*) FILTER (WHERE state = 'open' AND NOT waiting) AS running, count(*) FILTER (WHERE waiting) AS waiting,
       count(*) FILTER (WHERE state = 'excluded') AS excluded, count(*) FILTER (WHERE state = 'complete') AS complete,
       count(*) FILTER (WHERE class = 'on time') AS on_time, count(*) FILTER (WHERE class = 'delayed') AS delayed, count(*) FILTER (WHERE class = 'decided before it was issued') AS decided_before,
       count(*) FILTER (WHERE result = 'hit') AS hit, count(*) FILTER (WHERE result = 'miss') AS miss, count(*) FILTER (WHERE result = 'unresolved') AS unresolved
FROM evaluation.followup_now WHERE NOT withdrawn GROUP BY 1, 2, 3, 4;
