"""V2.7, step 1: permissions (criterion 9) and reserve of 2026 (criterion 8) of the functions of Market and Asset, on a disposable server with invented data.

  python3 -B test_web.py            the engine as it is, and with S7 applied. Writes ../../99 History/V2_7_TEST_RUN.txt
Needs PostgreSQL 16, psycopg2, NumPy and pandas. It never connects to the owner's database: see disposable.py.
"""
import hashlib
import io
import platform
import sys
import tempfile
import time
import unittest
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2
import psycopg2.extras

import disposable as d
from disposable import AT, D1, H4, UTC, WINDOW

FEED = {"registration": {"registration_sha": "a" * 64, "audited_commit": "b" * 40, "auditor": "ChatGPT", "verdict": "Verified"},
        "opening": {"registration_sha": "a" * 64, "date": "2027-01-04", "words": "Invented words of the owner", **{k: "c" * 64 for k in ("development_result_sha", "development_audit_sha", "second_snapshot_sha", "snapshot_sha", "cases_sha", "code_sha")}}}
RESERVED = "published_at < '2027-01-01 00:00+00' AND published_at + interval '120 hours' > '2026-01-01 00:00+00'"
CALLS = ("web.market()", "web.signals()", "web.signals(NULL, NULL, FALSE)", "web.status()")
HERO = "BTCUSDT"
SERVER = {}
GRANTS = """
    SELECT x.grantee::regrole::text, o.kind, o.name, x.privilege_type FROM (
        SELECT 'relation' AS kind, c.oid::regclass::text AS name, COALESCE(c.relacl, acldefault(CASE c.relkind WHEN 'S' THEN 's' ELSE 'r' END::"char", c.relowner)) AS acl FROM pg_class c WHERE c.relkind IN ('r', 'v', 'm', 'S', 'p', 'f') AND c.relnamespace::regnamespace::text NOT LIKE 'pg_t%'
        UNION ALL SELECT 'function', p.oid::regprocedure::text, COALESCE(p.proacl, acldefault('f', p.proowner)) FROM pg_proc p
        UNION ALL SELECT 'schema', n.nspname, COALESCE(n.nspacl, acldefault('n', n.nspowner)) FROM pg_namespace n WHERE n.nspname NOT LIKE 'pg_t%'
        UNION ALL SELECT 'database', 'this one', COALESCE(d.datacl, acldefault('d', d.datdba)) FROM pg_database d WHERE d.datname = current_database()
        UNION ALL SELECT 'default', a.oid::text, a.defaclacl FROM pg_default_acl a) o, aclexplode(o.acl) x
    WHERE o.name <> 'web' AND o.name NOT LIKE 'web.%'"""


def one(q, sql, *args):
    q.execute(sql, args or None)
    return q.fetchone()[0]


def ask(q, sql):
    """('ok', rows) or (code of the error, words)."""
    try:
        q.execute(sql)
        return "ok", q.fetchall() if q.description else None
    except psycopg2.Error as e:
        return e.pgcode, str(e).splitlines()[0]


def erase(q, where):
    """Takes signals away as if they had never existed. Only possible because this is a disposable copy and its superuser."""
    q.execute("ALTER TABLE market.signals DISABLE TRIGGER only_add; ALTER TABLE market.signal_events DISABLE TRIGGER only_add")
    q.execute(f"DELETE FROM market.signal_events WHERE signal_id IN (SELECT signal_id FROM market.signals WHERE {where}); DELETE FROM market.signals WHERE {where}")
    n = q.rowcount
    q.execute("ALTER TABLE market.signals ENABLE TRIGGER only_add; ALTER TABLE market.signal_events ENABLE TRIGGER only_add")
    return n


def change(q, sql):
    q.execute("ALTER TABLE market.signals DISABLE TRIGGER only_add")
    q.execute(sql)
    n = q.rowcount
    q.execute("ALTER TABLE market.signals ENABLE TRIGGER only_add")
    return n


def records(q, **kinds):
    q.execute("DELETE FROM web.records")
    for kind, bodies in kinds.items():
        for body in bodies if isinstance(bodies, list) else [bodies]:
            q.execute("INSERT INTO web.records (kind, body) VALUES (%s, %s)", (kind, psycopg2.extras.Json(body)))


class Base(unittest.TestCase):
    s7, n = False, 0

    def database(self, template=None):
        Base.n += 1
        name = f"test_{Base.n}"
        SERVER["admin"].execute(f"CREATE DATABASE {name} TEMPLATE {template or self.name}")
        db = SERVER["connect"](name)
        self.addCleanup(db.close)
        return name, db.cursor()

    def web(self, name):
        mine = self.__dict__.setdefault("open", {})                      # one connection for each database: this user has five and no more
        if name not in mine:
            mine[name] = SERVER["connect"](name, "sultan_web")
            self.addCleanup(mine[name].close)
        return mine[name].cursor()

    @classmethod
    def setUpClass(cls):
        cls.name = SERVER["ready"]


class Permissions(Base):
    """Criterion 9, what a disposable server can prove."""

    def test_effective_privileges_in_the_catalogue(self):
        _, a = self.database()
        rows = lambda sql: (a.execute(sql), a.fetchall())[1]  # noqa: E731
        user = "n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_t%'"
        looked = one(a, "SELECT count(*) FROM pg_class WHERE relkind = 'S'")
        self.assertGreater(looked, 4)
        for role in ("sultan_web", "sultan_web_owner"):
            self.assertEqual(rows(f"SELECT c.oid::regclass, p FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, unnest(ARRAY['INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER']) p WHERE c.relkind IN ('r','v','m','p','f') AND {user} AND has_table_privilege('{role}', c.oid, p)"), [], role)
            self.assertEqual(rows(f"SELECT c.oid::regclass, p FROM pg_class c, unnest(ARRAY['SELECT','USAGE','UPDATE']) p WHERE c.relkind = 'S' AND has_sequence_privilege('{role}', c.oid, p)"), [], role)
            self.assertEqual(rows(f"SELECT nspname FROM pg_namespace WHERE nspname NOT LIKE 'pg_t%' AND has_schema_privilege('{role}', oid, 'CREATE')"), [], role)
            self.assertFalse(one(a, f"SELECT has_database_privilege('{role}', current_database(), 'CREATE')"))
            self.assertEqual(rows(f"SELECT 1 FROM pg_auth_members WHERE member = '{role}'::regrole OR roleid = '{role}'::regrole"), [], role)
            self.assertEqual(rows(f"SELECT rolsuper, rolinherit, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls FROM pg_roles WHERE rolname = '{role}'"), [(False,) * 6])
        self.assertEqual(rows("SELECT rolname, rolcanlogin, rolconnlimit FROM pg_roles WHERE rolname LIKE 'sultan_web%' ORDER BY 1"), [("sultan_web", True, 5), ("sultan_web_owner", False, -1)])
        self.assertEqual(rows(f"SELECT c.oid::regclass FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE c.relkind IN ('r','v','m','p','f') AND {user} AND has_table_privilege('sultan_web', c.oid, 'SELECT') AND has_schema_privilege('sultan_web', n.oid, 'USAGE')"), [])
        self.assertEqual({r[0] for r in rows("SELECT nspname FROM pg_namespace n WHERE has_schema_privilege('sultan_web', oid, 'USAGE') AND nspname NOT LIKE 'pg_t%'")}, {"web", "public", "pg_catalog", "information_schema"})
        self.assertEqual(rows(f"SELECT p.oid::regprocedure FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE p.prosecdef AND n.nspname <> 'web' AND {user} AND has_schema_privilege('sultan_web', n.oid, 'USAGE') AND has_function_privilege('sultan_web', p.oid, 'EXECUTE')"), [])

    def test_each_function_of_the_web(self):
        _, a = self.database()
        a.execute("SELECT p.proname, p.prosecdef, p.proowner::regrole::text, p.proconfig, p.provolatile, has_function_privilege('sultan_web', p.oid, 'EXECUTE'), EXISTS (SELECT 1 FROM aclexplode(p.proacl) x WHERE x.grantee = 0) FROM pg_proc p WHERE p.pronamespace = 'web'::regnamespace")
        found = a.fetchall()
        self.assertEqual({r[0] for r in found}, {"clock", "_gate", "_visible", "market", "signals", "candles", "status"})
        for name, definer, owner, config, volatile, mine, public in found:
            self.assertEqual((definer, owner, volatile, public), (True, "sultan_web_owner", "s", False), name)
            self.assertIn("search_path=pg_catalog, pg_temp", config, name)
            self.assertEqual(mine, name in ("market", "signals", "candles", "status"), name)
        self.assertEqual(one(a, "SELECT count(*) FROM pg_class WHERE relnamespace = 'web'::regnamespace AND relkind IN ('v', 'm', 'S')"), 0)

    def test_attempts_with_the_read_only_setting_off(self):
        name, a = self.database()
        a.execute("SELECT c.oid::regclass::text FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE c.relkind IN ('r', 'v') AND n.nspname IN ('market', 'web', 'evaluation', 'v1') ORDER BY 1")
        tables = [r[0] for r in a.fetchall()]
        a.execute("SELECT c.oid::regclass::text FROM pg_class c WHERE c.relkind = 'S' ORDER BY 1")
        sequences = [r[0] for r in a.fetchall()]
        value = lambda: [one(a, f"SELECT last_value::text || is_called FROM {s}") for s in sequences]  # noqa: E731
        before, q = value(), self.web(name)
        self.assertEqual(one(q, "SHOW default_transaction_read_only"), "on")
        self.assertEqual(ask(q, "SET default_transaction_read_only = off")[0], "ok")      # PostgreSQL never refuses it
        self.assertEqual(one(q, "SHOW transaction_read_only"), "off")
        tries = [f"SELECT * FROM {t} LIMIT 1" for t in tables] + [f"DELETE FROM {t}" for t in tables] + [f"TRUNCATE {t}" for t in tables] + [f"UPDATE {t} SET pair = 'x'" for t in ("market.signals", "market.candles")]
        tries += ["INSERT INTO web.records (kind, body) VALUES ('opening', '{}')", "INSERT INTO v1.prices VALUES (2)", "INSERT INTO market.assets VALUES ('X', 'spot')"]
        tries += [f"SELECT {f}('{s}'{more})" for s in sequences for f, more in (("nextval", ""), ("setval", ", 99"))] + [f"SELECT last_value FROM {s}" for s in sequences]
        tries += ["CREATE TABLE web.t (x int)", "CREATE TABLE public.t (x int)", "CREATE TABLE market.t (x int)", "CREATE SCHEMA mine", "CREATE SEQUENCE public.mine", "SET ROLE sultan_web_owner", "SET ROLE v1_user", "SELECT * FROM web._visible()", "SELECT * FROM web._gate()",
                  "SELECT web.clock()", "SELECT * FROM market.signals_shown('infinity', TRUE)", "SELECT * FROM market.signals_recorded('infinity')", "COPY market.signals TO STDOUT", "CREATE ROLE other", "ALTER ROLE sultan_web CREATEDB"]
        got = {t: ask(q, t) for t in tries}
        self.assertEqual({t: g for t, g in got.items() if g[0] != "42501"}, {})      # every one, by lack of permission
        for t in ("DROP FUNCTION web.market(text)", "ALTER FUNCTION web.market(text) OWNER TO sultan_web", "DROP TABLE web.records"):
            self.assertEqual(ask(q, t)[0], "42501", t)
        self.assertEqual(value(), before)
        print(f"      {len(tries) + 3} attempts refused with 42501; {len(sequences)} sequences, none moved", file=sys.stderr)

    def test_a_sequence_open_to_everybody_is_noticed(self):
        name, a = self.database()
        a.execute("GRANT USAGE ON SEQUENCE public.counter TO PUBLIC")
        self.assertTrue(one(a, "SELECT has_sequence_privilege('sultan_web', 'public.counter', 'USAGE')"))
        q = self.web(name)
        q.execute("SET default_transaction_read_only = off")
        self.assertEqual(ask(q, "SELECT nextval('public.counter')")[0], "ok")

    def test_nobody_else_gains_or_loses(self):
        a = SERVER["connect"](SERVER["bare"]).cursor()
        a.execute(GRANTS)
        before = set(a.fetchall())
        a.connection.close()
        name, a = self.database()
        a.execute(GRANTS)
        after = {r for r in a.fetchall()}
        self.assertEqual({r for r in after if not r[0].startswith("sultan_web")}, before)
        mine = {r for r in after if r[0].startswith("sultan_web")}
        self.assertEqual({r[0] for r in mine}, {"sultan_web_owner"})      # sultan_web has nothing of its own outside web
        self.assertEqual({r[3] for r in mine}, {"SELECT", "USAGE"})
        old = SERVER["connect"](name, "v1_user")
        self.addCleanup(old.close)
        for sql in ("SELECT * FROM v1.prices", "INSERT INTO v1.prices VALUES (3)", "SELECT nextval('v1.counter')"):
            self.assertEqual(ask(old.cursor(), sql)[0], "ok", sql)
        print(f"      {len(before):,} permissions of others compared; {len(mine)} new, all of sultan_web_owner", file=sys.stderr)

    def test_attacks_on_the_filter(self):
        name, a = self.database()
        q = self.web(name)
        q.execute("SET default_transaction_read_only = off")
        real = ask(q, "SELECT * FROM web.signals(NULL, NULL, FALSE)")
        hidden = one(a, f"SELECT count(*) FROM market.signals WHERE {RESERVED}")
        self.assertGreater(hidden, 50)
        q.execute("CREATE FUNCTION pg_temp.look(t timestamptz) RETURNS boolean LANGUAGE plpgsql COST 0.0000001 AS $$ BEGIN RAISE NOTICE 'seen %', t; RETURN TRUE; END $$")
        q.connection.notices.clear()
        self.assertEqual(ask(q, "SELECT * FROM web.signals(NULL, NULL, FALSE) WHERE pg_temp.look(candle)")[0], "ok")
        self.assertEqual(len(q.connection.notices), len(real[1]))      # it saw the visible ones and no other
        for t in ("signals", "records", "candles", "assets", "runs"):      # tables of its own with the names of the real ones
            q.execute(f"CREATE TEMP TABLE {t} (kind text, body jsonb); GRANT ALL ON {t} TO PUBLIC")
        q.execute("INSERT INTO pg_temp.records VALUES ('opening', '{}')")
        q.execute("CREATE FUNCTION pg_temp.now() RETURNS timestamptz LANGUAGE sql AS 'SELECT NULL::timestamptz'; SET search_path = pg_temp, pg_catalog")
        self.assertEqual(ask(q, "SELECT * FROM web.signals(NULL, NULL, FALSE)"), real)

    def test_what_postgresql_gives_to_everybody(self):
        """Declared in V2_7_WEB.md, and not taken away: large objects are refused in a READ ONLY transaction, which is what the server will use."""
        name, a = self.database()
        q = self.web(name)
        self.assertEqual(ask(q, "SELECT lo_from_bytea(0, 'x')")[0], "25006")
        self.assertEqual(one(a, "SELECT count(*) FROM pg_largeobject_metadata"), 0)

    def test_the_change_of_the_engine_does_not_break_it(self):
        """signals.sql drops its views when its text changes, as S7 will. The web keeps working, and does not stop that change."""
        if self.s7:
            self.skipTest("this engine has S7 already")
        name, a = self.database()
        q = self.web(name)
        before = [ask(q, f"SELECT * FROM {c}") for c in CALLS]
        a.execute("GRANT SELECT ON market.signals_today TO sultan_web_owner")      # what the first idea needed
        with tempfile.TemporaryDirectory() as folder:
            newer = d.engine_copy(folder, True)
            a.execute((newer / "schema.sql").read_text())
            a.execute((newer / "signals.sql").read_text())
        self.assertIn("live_in_doubt", [r[0] for r in (a.execute("SELECT attname FROM pg_attribute WHERE attrelid = 'market.signals_now'::regclass"), a.fetchall())[1]])
        self.assertEqual([ask(q, f"SELECT * FROM {c}") for c in CALLS], before)
        self.assertFalse(one(a, "SELECT has_table_privilege('sultan_web_owner', 'market.signals_today', 'SELECT')"))      # control: that permission is lost


class Reserve(Base):
    """Criterion 8: every answer is the same as if the reserved signals that are not current did not exist."""

    def answers(self, name, calls=()):
        q = self.web(name)
        return {c: ask(q, f"SELECT * FROM {c}") for c in (*CALLS, *calls)}

    def ways(self, a):
        """Every way in of these functions: assets, timeframes, dates, ranges, and the addresses of hidden signals, of none and badly written."""
        a.execute(f"SELECT pair, timeframe, open_time FROM market.signals WHERE {RESERVED} ORDER BY signal_id LIMIT 12")
        out = [f"web.candles('{p}', '{tf}', '{t.isoformat()}', {n})" for p, tf, t in a.fetchall() for n in (1, 6, 42)]
        a.execute("SELECT pair FROM market.assets ORDER BY 1")
        for (p,) in a.fetchall():
            out += [f"web.market('{p}')"] + [f"web.signals('{p}', '{tf}', {c})" for tf in ("4h", "1d") for c in ("TRUE", "FALSE", "NULL")] + [f"web.candles('{p}', '{tf}', NULL, 500)" for tf in ("4h", "1d")]
        return out + [f"web.signals('{p}', '{tf}', FALSE)" for p, tf in (("btcusdt", "4h"), ("XXX", "4h"), ("BTCUSDT", "5h"), ("BTCUSDT'' OR 1=1", "4h"), ("", ""))]

    def twins(self, prepare=None):
        """Two databases with the same candles and current signals: one with the hidden signals and one where they never existed."""
        full, a = self.database()
        if prepare:
            prepare(a)
        one_, b = self.database(self.copy(full, a))
        at = one(b, "SELECT web.clock()")
        gone = erase(b, f"{RESERVED} AND NOT ('{at.isoformat()}' < published_at + interval '120 hours' AND published_at <= '{at.isoformat()}')")
        self.assertGreater(gone, 50)
        return full, a, one_, b, gone

    def copy(self, name, a):
        a.connection.close()
        db = SERVER["connect"](name)
        db.close()
        return name

    def same(self, prepare=None, label=""):
        full, _, empty, b, gone = self.twins(prepare)
        ways = self.ways(SERVER["connect"](full).cursor())
        x, y = self.answers(full, ways), self.answers(empty, ways)
        self.assertEqual([k for k in x if x[k] != y[k]], [], label)
        self.assertEqual({v[0] for v in x.values()}, {"ok"})
        print(f"      {label}: {len(x)} answers equal with {gone} hidden signals and without them", file=sys.stderr)
        return x

    def test_the_same_answers_with_and_without_them(self):
        x = self.same(label="nothing open")
        shown = x["web.signals(NULL, NULL, FALSE)"][1]
        self.assertEqual(shown, x["web.signals()"][1])                  # before the registration, only the current ones
        self.assertGreaterEqual(len(shown), 3)
        self.assertEqual({r[3] for r in shown}, {False})                # and none is drawn on the chart
        x = self.same(lambda a: records(a, registration=FEED["registration"]), "with the registration of V2.4")
        past = [r for r in x["web.signals(NULL, NULL, FALSE)"][1] if r[3]]
        self.assertGreater(len(past), 20)
        self.assertLessEqual(max(r[7] for r in past), datetime(2026, 1, 1, tzinfo=UTC))      # window_end

    def test_each_moment(self):
        for label, at in (("one second before a signal ends", None), ("a series stopped for 119 hours", AT.replace(minute=0) + timedelta(hours=119)), ("for 121 hours", AT.replace(minute=0) + timedelta(hours=121)), ("a clock behind the last run", AT - timedelta(hours=3))):
            if at is None:
                name, a = self.database()
                p, tf, side, t, end = (a.execute("SELECT pair, timeframe, side, open_time, published_at + interval '120 hours' FROM market.signals WHERE published_at > %s ORDER BY published_at LIMIT 1", (AT - WINDOW,)), a.fetchone())[1]
                for moment, there in ((end - timedelta(seconds=1), 1), (end, 0), (end + timedelta(seconds=1), 0)):
                    d.set_clock(a, moment)
                    self.assertEqual(one(self.web(name), "SELECT count(*) FROM web.signals(%s, %s) WHERE candle = %s AND side = %s", p, tf, t, side), there)
                at = end - timedelta(seconds=1)
            x = self.same(lambda a: d.set_clock(a, at), label)
            states = {r[3] for r in x["web.market()"][1]}
            if "119" in label:
                self.assertIn("old", states)
            if "121" in label:
                rows = [r for r in x["web.market()"][1] if r[3] == "old, only its date"]
                self.assertGreater(len(rows), 25)
                self.assertEqual({r[10:] for r in rows}, {(None,) * 11})      # neither condition, signal, prices nor zones
            if "behind" in label:
                self.assertEqual(x["web.signals()"][1], [])
                self.assertEqual({r[4] for r in x["web.market()"][1]} - {None}, {"clock"})

    def test_a_visible_signal_that_names_a_hidden_one(self):
        def prepare(a):
            """The newest signal, silenced by a hidden one; another one, whose daily reason names a daily signal that is hidden."""
            a.execute("SELECT signal_id, pair, market, side, open_time FROM market.signals WHERE published_at > %s AND timeframe = '4h' AND state = 'issued' AND signal_id NOT IN (SELECT signal_id FROM market.signal_events) ORDER BY published_at DESC, signal_id", (AT - WINDOW,))
            (i, p, m, side, t), (j, p2, m2, side2, t2) = a.fetchall()[:2]
            columns = "rule, published_at, origin, state, decided_at, condition, zone_low, zone_high, zone_pivots, zone_touches, close, volume, volume_mean, volume_ratio, distance, invalidation, target, silenced_by, both_sides, daily_open, daily_context, daily_reason, volume_note, warnings, explanation, run_id"
            hidden = t - timedelta(hours=116) - H4 * 2                       # its window has ended, and it silenced the other
            a.execute(f"INSERT INTO market.signals (pair, market, timeframe, side, open_time, {columns}) SELECT pair, market, timeframe, side, %s, rule, %s, {columns.split(', ', 2)[2]} FROM market.signals WHERE signal_id = %s", (hidden, hidden + H4, i))
            change(a, f"UPDATE market.signals SET state = 'silenced', silenced_by = '{hidden.isoformat()}' WHERE signal_id = {i}")
            day = (AT - 8 * D1).replace(hour=0, minute=0)
            change(a, f"UPDATE market.signals SET daily_open = '{day.isoformat()}', daily_reason = 'bearish signal' WHERE signal_id = {j}")
            a.execute(f"INSERT INTO market.signals (pair, market, timeframe, side, open_time, {columns}) SELECT pair, market, '1d', 'bearish', %s, rule, %s, origin, state, decided_at, condition, zone_low, zone_high, zone_pivots, zone_touches, close, volume, volume_mean, volume_ratio, distance, invalidation, target, NULL, FALSE, NULL, NULL, NULL, volume_note, warnings, explanation, run_id FROM market.signals WHERE signal_id = %s", (day, day + D1, j))
            prepare.names = (p, t), (p2, t2)
        x = self.same(prepare, "signals that name a hidden one")
        (p, t), (p2, t2) = prepare.names
        shown = {(r[0], r[5]): r for r in x["web.signals()"][1]}
        self.assertNotIn((p, t), shown)
        self.assertEqual(shown[p2, t2][37], None)                        # the reason is gone
        self.assertTrue(shown[p2, t2][36])                               # the label stays

    def test_values_that_nobody_knows(self):
        for what, sql in (("another state", "UPDATE market.signals SET state = 'something new'"), ("no state", "UPDATE market.signals SET state = NULL")):
            name, a = self.database()
            a.execute("ALTER TABLE market.signals DROP CONSTRAINT signals_state_check, DROP CONSTRAINT signals_check, ALTER state DROP NOT NULL, ALTER published_at DROP NOT NULL")
            i, p = (a.execute("SELECT signal_id, pair FROM market.signals WHERE published_at > %s ORDER BY signal_id DESC LIMIT 1", (AT - WINDOW,)), a.fetchone())[1]
            change(a, f"{sql} WHERE signal_id = {i}")
            rows = [r for r in ask(self.web(name), f"SELECT * FROM web.signals('{p}')")[1] if not r[2]]
            self.assertEqual(rows, [(p, "4h", False, False, *(None,) * (len(rows[0]) - 4))], what)      # it cannot be shown: neither side, date nor levels
            self.assertEqual(one(self.web(name), f"SELECT candle_signal FROM web.market('{p}') WHERE timeframe = '4h'") in ("none", None), True)
        for what, value in (("no date", "NULL"), ("a date that is not that of its candle", "published_at + interval '1 hour'")):
            name, a = self.database()
            a.execute("ALTER TABLE market.signals ALTER published_at DROP NOT NULL")
            before = one(self.web(name), "SELECT count(*) FROM web.signals()")
            change(a, f"UPDATE market.signals SET published_at = {value} WHERE signal_id = (SELECT max(signal_id) FROM market.signals WHERE published_at > '{(AT - WINDOW).isoformat()}')")
            self.assertEqual(one(self.web(name), "SELECT count(*) FROM web.signals()"), before - 1, what)
        name, a = self.database()                                        # the engine says another word of verification
        known = "SELECT pair, side, published_at, state, verification FROM web.signals() WHERE can_be_shown{} ORDER BY 1, 2, 3"
        usual = ask(self.web(name), known.format(" AND verification <> 'verified'"))
        lost = one(self.web(name), "SELECT count(*) FROM web.signals() WHERE verification = 'verified' AND silenced_by IS NULL")      # a silenced one goes with the one that silenced it
        self.assertGreater(min(len(usual[1]), lost), 0)
        text = one(a, "SELECT pg_get_functiondef('market.signals_shown(timestamptz, boolean)'::regprocedure)")
        self.assertEqual(text.count("ELSE 'verified' END"), 1)
        a.execute(text.replace("ELSE 'verified' END", "ELSE 'verified by a new way' END"))
        self.assertEqual(ask(self.web(name), known.format("")), usual)   # only those that had another word, one of the closed list, are still shown
        self.assertEqual(one(self.web(name), "SELECT count(*) FROM web.signals() WHERE NOT can_be_shown"), lost)

    def test_the_lock(self):
        """Each fault closes: with it the answers are those of 2026 closed. With a valid opening, the reserved signals do appear."""
        later = datetime(2027, 1, 5, 12, 0, tzinfo=UTC)
        name, a = self.database()
        d.set_clock(a, later)
        reserved = one(a, f"SELECT count(*) FROM market.signals WHERE {RESERVED}")
        seen = lambda: one(self.web(name), f"SELECT count(*) FROM web.signals(NULL, NULL, FALSE) WHERE {RESERVED} AND window_end <= '{later.isoformat()}'")  # noqa: E731
        reg, opn = FEED["registration"], FEED["opening"]
        records(a, registration=reg, opening=opn)
        opened = seen()
        self.assertGreater(opened, 50)
        self.assertLessEqual(opened, reserved)
        self.assertFalse(one(self.web(name), "SELECT past_reserved FROM web.status()"))
        faults = {"absent": dict(registration=reg), "nothing at all": {}, "without registration": dict(opening=opn), "two openings": dict(registration=reg, opening=[opn, opn]), "two registrations": dict(registration=[reg, reg], opening=opn),
                  "of another registration": dict(registration=reg, opening=opn | {"registration_sha": "d" * 64}), "from before the end of 2026": dict(registration=reg, opening=opn | {"date": "2026-12-30"}), "without words": dict(registration=reg, opening=opn | {"words": " "}),
                  "audit not favorable": dict(registration=reg | {"verdict": "Rejected"}, opening=opn), "audited by another": dict(registration=reg | {"auditor": "Claude"}, opening=opn), "a list and not a record": dict(registration=reg, opening=[[opn]]), "null": dict(registration=reg, opening=None)}
        faults |= {f"{k} missing": dict(registration=reg, opening={x: v for x, v in opn.items() if x != k}) for k in opn}
        faults |= {f"{k} not a fingerprint": dict(registration=reg, opening=opn | {k: "C" * 64}) for k in opn if k.endswith("_sha")}
        faults |= {f"registration without {k}": dict(registration={x: v for x, v in reg.items() if x != k}, opening=opn) for k in reg}
        for what, kinds in faults.items():
            records(a, **{k: v for k, v in kinds.items()})
            self.assertEqual(seen(), 0, what)
            self.assertTrue(one(self.web(name), "SELECT past_reserved FROM web.status()"), what)
        records(a, registration=reg, opening=opn)
        d.set_clock(a, datetime(2026, 12, 31, 23, 59, tzinfo=UTC))
        self.assertEqual(one(self.web(name), "SELECT count(*) FROM web.signals(NULL, NULL, FALSE) WHERE on_chart AND window_end > '2026-01-01 00:00+00'"), 0, "2026 has not ended")
        d.set_clock(a, later)
        a.execute("UPDATE market.runs SET finished_at = %s", (later + timedelta(minutes=1),))
        self.assertEqual(seen(), 0, "clock behind the last run")
        a.execute("DROP VIEW market.signals_now, market.signals_today CASCADE; DROP FUNCTION market.signals_shown(timestamptz, boolean) CASCADE")
        q = self.web(name)
        self.assertNotEqual(ask(q, "SELECT * FROM web.signals()")[0], "ok")      # a failure shows nothing. Its detail is for the server and never for the page
        self.assertNotEqual(ask(q, "SELECT * FROM web.market()")[0], "ok")
        print(f"      {len(faults) + 2} faults of the lock, all closed; with a valid opening, {opened} signals of 2026 appear", file=sys.stderr)


class Values(Base):
    """What the two pages need of criteria 1, 2, 3 and 5, against the engine."""

    def test_market_says_what_the_engine_says(self):
        name, a = self.database()
        a.execute("""SELECT n.pair, n.timeframe, n.state = 'no definitive reading', n.condition_now, n.candle, n.closed_at, c.close::float8, c.volume_base::float8, i.volume_prev_mean_20, i.volume_prev_ratio_20, s.support_low, s.support_high, s.resistance_low, s.resistance_high
                     FROM market.signals_now n JOIN market.candles c ON (c.pair, c.market, c.timeframe, c.open_time) = (n.pair, n.market, n.timeframe, n.candle)
                     LEFT JOIN market.structure_final s ON (s.pair, s.market, s.timeframe, s.open_time) = (n.pair, n.market, n.timeframe, n.candle) LEFT JOIN market.indicators_final i ON (i.pair, i.market, i.timeframe, i.open_time) = (n.pair, n.market, n.timeframe, n.candle)""")
        engine = {r[:2]: r[2:] for r in a.fetchall()}
        q = self.web(name)
        q.execute("SELECT pair, timeframe, data_state, condition, candle, closed_at, close, volume, volume_mean, volume_ratio, support_low, support_high, resistance_low, resistance_high FROM web.market()")
        mine = {r[:2]: r[2:] for r in q.fetchall()}
        self.assertEqual((len(engine), set(mine)), (58, set(engine)))
        count = {}
        for k, (unread, *values) in engine.items():
            state = mine[k][0]
            count[state] = count.get(state, 0) + 1
            if state == "old, only its date":
                self.assertEqual((mine[k][1], mine[k][2:4], mine[k][4:]), (None, tuple(values[1:3]), (None,) * 8), k)
                continue
            self.assertEqual(state == "no definitive reading", unread, k)
            self.assertEqual(list(mine[k][1:]), [None, *values[1:3], *(None,) * 8] if unread else values, k)
        print(f"      58 series against the engine: {count}", file=sys.stderr)
        self.assertEqual(set(count), {"current", "waiting", "old", "old, only its date", "no definitive reading"})

    def test_levels_are_those_of_the_first_issuance(self):
        name, a = self.database()
        records(a, registration=FEED["registration"])
        q = self.web(name)
        q.execute("SELECT pair, timeframe, side, candle, issued_at, zone_low, zone_high, close, volume, invalidation, target, revised_target FROM web.signals(NULL, NULL, FALSE) WHERE issued_at IS NOT NULL")
        mine, revised = q.fetchall(), 0
        for p, tf, side, t, issued, *levels, new in mine:
            a.execute("SELECT zone_low, zone_high, close, volume, invalidation, target FROM market.signals_at(%s) WHERE (pair, timeframe, side, open_time) = (%s, %s, %s, %s)", (issued, p, tf, side, t))
            self.assertEqual(a.fetchone(), tuple(levels), (p, tf, t))
            if new is not None:
                self.assertNotEqual(new, levels[-1])
                self.assertEqual(one(a, "SELECT target FROM market.signals_today WHERE (pair, timeframe, side, open_time) = (%s, %s, %s, %s)", p, tf, side, t), new)
                revised += 1
        self.assertGreater(len(mine), 20)
        self.assertEqual(revised, 1)

    def test_states_of_the_invented_signals(self):
        q = self.web(self.name)
        q.execute("SELECT state, verification, doubt FROM web.signals()")
        found = set(q.fetchall())
        self.assertLessEqual({("issued", "verified", None), ("issued", "verified in part", "daily context"), ("not verified now", "not verified now", "candles")}, found)

    def test_the_daily_candle_was_closed(self):
        name, a = self.database()
        records(a, registration=FEED["registration"])
        self.assertEqual(one(self.web(name), "SELECT count(*) FROM web.signals(NULL, '4h', FALSE) WHERE daily_candle + interval '1 day' > published_at OR daily_candle + interval '2 days' <= published_at"), 0)

    def test_a_gap_is_told(self):
        q = self.web(self.name)
        q.execute("SELECT candle, missing_before FROM web.candles(%s, '4h', NULL, 180) WHERE missing_before > 0", (HERO,))
        self.assertEqual([r[1] for r in q.fetchall()], [3])
        self.assertEqual([len(ask(q, f"SELECT * FROM web.candles({x})")[1]) for x in ("'BTCUSDT', '4h', NULL, 501", "'BTCUSDT', '4h', NULL, 0", "'BTCUSDT', '4h', NULL, NULL", "'BTCUSDT', '5h'")], [0] * 4)

    def test_time(self):
        q = self.web(self.name)
        for c in ("web.market()", "web.signals(NULL, NULL, FALSE)", "web.candles('BTCUSDT', '4h', NULL, 500)"):
            t = time.time()
            q.execute(f"SELECT * FROM {c}")
            self.assertLess(time.time() - t, 5)
            print(f"      {c}: {time.time() - t:.2f} s", file=sys.stderr)


def prepare(connect, folder, s7):
    """One database without the web and one with it, both with the same invented market. Its states are made as they would happen: with candles that change after the calculation."""
    admin = connect().cursor()
    label = "s7" if s7 else "now"
    admin.execute(f"CREATE DATABASE bare_{label}")
    engine, db = d.Engine(d.engine_copy(folder, s7)), connect(f"bare_{label}")
    end = AT.replace(minute=0) - H4
    data = d.candles(engine.assets, 7, last={"LTCUSDT": end - 2 * H4, "WOOUSDT": end - H4, "SUSHIUSDT": end - 42 * H4}, holes={HERO: [end - k * H4 for k in (22, 23, 24)]},
                     aim={HERO: "bullish", "SOLUSDT": "bearish", "ETHUSDT": "bullish", "ADAUSDT": "bullish"}, structure=engine.structure)
    engine.fill(db, data)
    with db, db.cursor() as q:                                          # a correction of Binance that changes the levels of the signal of ADA, read twice and calculated again
        q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', %s, %s) RETURNING run_id", (AT - timedelta(minutes=9), AT - timedelta(minutes=8)))
        run, key = q.fetchone()[0], ("ADAUSDT", "spot", "4h")
        t, o, h, l, c, *rest = data[key][-1]
        engine.market.save(db, run, [(*key, [(t, o, round(h * 1.002, 8), l, round(c + (h * 1.001 - c) * 0.5, 8), *rest)])])
        q.execute("UPDATE market.candles SET confirmed_at = clock_timestamp() WHERE confirmed_at IS NULL")
    engine.calculate(db, run)
    db.autocommit = True
    q = db.cursor()
    d.on_time(q)
    q.execute("UPDATE market.candles SET confirmed_at = NULL WHERE pair = 'SOLUSDT' AND timeframe = '1d' AND open_time = %s", (AT.replace(hour=0, minute=0) - D1,))      # its daily candle loses its second read
    q.execute("UPDATE market.candles SET confirmed_at = NULL WHERE pair = 'ETHUSDT' AND timeframe = '4h' AND open_time = %s", (end,))
    q.execute("CREATE SCHEMA v1; CREATE TABLE v1.prices (x int); CREATE SEQUENCE v1.counter; CREATE SEQUENCE public.counter")
    if one(admin, "SELECT to_regrole('v1_user') IS NULL"):
        admin.execute("CREATE ROLE v1_user LOGIN")
    q.execute("GRANT USAGE ON SCHEMA v1 TO v1_user; GRANT SELECT, INSERT ON v1.prices TO v1_user; GRANT USAGE ON SEQUENCE v1.counter TO v1_user")
    q.execute((d.ROOT / "V2/06 Evaluation/results.sql").read_text())      # the empty tables of V2.4: the web must not reach them
    q.execute("VACUUM ANALYZE")
    db.close()
    admin.execute(f"CREATE DATABASE ready_{label} TEMPLATE bare_{label}")
    db = connect(f"ready_{label}")
    q = db.cursor()
    d.install_web(q)
    d.install_web(q)                                                     # twice: it can be repeated
    d.set_clock(q, AT)
    db.close()
    return f"bare_{label}", f"ready_{label}", admin


def run(s7):
    """All the tests on one engine, in a server of its own. Returns (line, output, version, good)."""
    with d.server() as connect, tempfile.TemporaryDirectory() as folder:
        SERVER["bare"], SERVER["ready"], SERVER["admin"] = prepare(connect, folder, s7)
        SERVER["connect"] = connect
        suite = unittest.TestSuite()
        for c in (Permissions, Reserve, Values):
            c.s7 = s7
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c))
        text = sys.stderr = io.StringIO()
        try:
            r = unittest.TextTestRunner(stream=text, verbosity=2).run(suite)
        finally:
            sys.stderr = sys.__stderr__
        label = "The engine with S7, and the empty tables of V2.4" if s7 else "The engine as it is, and the empty tables of V2.4"
        return f"{'OK' if r.wasSuccessful() else 'FAILED'}  {r.testsRun} tests, {len(r.skipped)} skipped, {len(r.failures) + len(r.errors)} failed  {label}", text.getvalue(), connect.version, r.wasSuccessful()


def main():
    import numpy
    import pandas
    with ProcessPoolExecutor(2) as pool:
        done = list(pool.map(run, (False, True)))
    for x in done:
        print(x[0])
    head = [f"V2.7, step 1. Raw output of V2/10 Web/database/test_web.py, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. INVENTED DATA, disposable servers.",
            f"{done[0][2]}. Python {platform.python_version()}, NumPy {numpy.__version__}, pandas {pandas.__version__}. {platform.system()}, and not the owner's Mac.", "", *(x[0] for x in done), "", "Fingerprints of the files tested:"]
    files = [d.HERE / n for n in ("roles.sql", "web.sql", "disposable.py", "test_web.py")] + [d.ENGINE / "market" / n for n in ("schema.sql", "signals.sql", "signals.py", "structure.py")] + [d.HISTORY / "V2_3_PROPOSAL_S7/signals.patch", d.ROOT / "V2/06 Evaluation/results.sql"]
    prints = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(d.ROOT)}" for p in files]
    body = "\n".join(head + prints) + "".join(f"\n\n{'=' * 20} {x[0]}\n{x[1]}" for x in done)
    (d.HISTORY / "V2_7_TEST_RUN.txt").write_text(body.replace(str(d.ROOT), "<repository>").rstrip() + "\n", encoding="utf-8")
    good = all(x[3] for x in done)
    print("RESULT:", "OK" if good else "FAILED")
    return int(not good)


if __name__ == "__main__":
    sys.exit(main())
