"""V2.7, before anything is built: can a web user that only reads be made, and what is left open? **Invented schemas, no real data.**

  SULTAN_TEST_DSN="host=127.0.0.1 port=... dbname=sultan_test user=postgres" python3 -B "V2/99 History/diagnostic_v2_7_permissions.py"

Planning evidence for V2_7_WEB.md, not product code. Only on a DISPOSABLE server, as its superuser: it creates and drops three roles and three schemas named zz_*.
It refuses any database whose name does not contain "test".
"""
import os
import sys

import psycopg2

DSN = os.environ.get("SULTAN_TEST_DSN", "")
OPTIONS = psycopg2.extensions.parse_dsn(DSN) if DSN else {}
if "test" not in OPTIONS.get("dbname", ""):
    sys.exit("SULTAN_TEST_DSN must name a disposable database with 'test' in its name")
admin = psycopg2.connect(DSN)
admin.autocommit = True
a = admin.cursor()
bad = []


def say(name, ok, note=""):
    print("PASS" if ok else "FAIL", "|", name, f"| {note}" if note else "")
    if not ok:
        bad.append(name)


def ask(cur, sql):
    """('ok', rows) or ('refused', reason)."""
    try:
        cur.execute(sql)
        return "ok", cur.fetchall() if cur.description else None
    except psycopg2.Error as e:
        return ("refused" if e.pgcode == "42501" else "read-only" if e.pgcode == "25006" else "error"), str(e).splitlines()[0]


def clean():
    a.execute("DROP SEQUENCE IF EXISTS public.zz_counter")
    for s in ("zz_web", "zz_market", "zz_v1"):
        a.execute(f"DROP SCHEMA IF EXISTS {s} CASCADE")
    for role in ("zz_reader", "zz_owner", "zz_old"):
        a.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
        if a.fetchone():
            a.execute(f"DROP OWNED BY {role}; DROP ROLE {role}")


def grants():
    """Who can do what on everything that is not of the web: role, object, privilege."""
    a.execute("""
        SELECT x.grantee::regrole::text, o.kind, o.name, x.privilege_type FROM (
            SELECT 'table' AS kind, c.oid::regclass::text AS name, COALESCE(c.relacl, acldefault(CASE c.relkind WHEN 'S' THEN 's' ELSE 'r' END::"char", c.relowner)) AS acl
              FROM pg_class c WHERE c.relkind IN ('r', 'v', 'm', 'S', 'p', 'f')
            UNION ALL SELECT 'function', p.oid::regprocedure::text, COALESCE(p.proacl, acldefault('f', p.proowner)) FROM pg_proc p
            UNION ALL SELECT 'schema', n.nspname, COALESCE(n.nspacl, acldefault('n', n.nspowner)) FROM pg_namespace n
            UNION ALL SELECT 'database', d.datname, COALESCE(d.datacl, acldefault('d', d.datdba)) FROM pg_database d) o, aclexplode(o.acl) x
        WHERE o.name NOT LIKE '%zz_web%' AND o.name NOT LIKE '%pg_t%'""")
    return {r for r in a.fetchall() if r[0] not in ("zz_reader", "zz_owner")}


clean()
# ---- what already exists: invented copies of V1 and of the engine
a.execute("""
CREATE ROLE zz_old LOGIN;
CREATE SCHEMA zz_v1; CREATE TABLE zz_v1.prices (x int); INSERT INTO zz_v1.prices VALUES (1);
GRANT USAGE ON SCHEMA zz_v1 TO zz_old; GRANT SELECT, INSERT ON zz_v1.prices TO zz_old;
CREATE SEQUENCE zz_v1.counter; GRANT USAGE, SELECT ON SEQUENCE zz_v1.counter TO zz_old;
CREATE SEQUENCE public.zz_counter;              -- in the schema that everybody can use
CREATE SCHEMA zz_market;
CREATE TABLE zz_market.numbered (id bigint GENERATED ALWAYS AS IDENTITY, x int);      -- with its own sequence, as the tables of the engine
CREATE TABLE zz_market.signals (name text, reserved boolean);
INSERT INTO zz_market.signals VALUES ('current', FALSE), ('SECRET', TRUE);
CREATE FUNCTION zz_market.shown() RETURNS SETOF zz_market.signals LANGUAGE sql STABLE AS 'SELECT * FROM zz_market.signals';
CREATE VIEW zz_market.today AS SELECT * FROM zz_market.shown();
""")
before = grants()
# ---- what the web would add
a.execute("""
CREATE ROLE zz_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE zz_reader LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5;
ALTER ROLE zz_reader SET default_transaction_read_only = on; ALTER ROLE zz_reader SET statement_timeout = '5s';
GRANT USAGE ON SCHEMA zz_market TO zz_owner; GRANT SELECT ON zz_market.signals, zz_market.today TO zz_owner;
CREATE SCHEMA zz_web;
CREATE FUNCTION zz_web.signals() RETURNS TABLE (name text) LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
    AS 'SELECT t.name FROM zz_market.today t WHERE NOT t.reserved';
ALTER FUNCTION zz_web.signals() OWNER TO zz_owner; REVOKE ALL ON FUNCTION zz_web.signals() FROM PUBLIC; GRANT EXECUTE ON FUNCTION zz_web.signals() TO zz_reader;
GRANT USAGE ON SCHEMA zz_web TO zz_reader;
-- wrong on purpose, to see that the tests catch it
CREATE VIEW zz_web.bad_view AS SELECT name FROM zz_market.signals WHERE name <> 'SECRET'; GRANT SELECT ON zz_web.bad_view TO zz_reader;
CREATE VIEW zz_web.bad_nested AS SELECT name FROM zz_market.today; GRANT SELECT ON zz_web.bad_nested TO zz_reader;
CREATE FUNCTION zz_web.bad_path() RETURNS TABLE (name text) LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = zz_market
    AS 'BEGIN RETURN QUERY SELECT s.name FROM signals s WHERE NOT s.reserved; END'; ALTER FUNCTION zz_web.bad_path() OWNER TO zz_owner; GRANT EXECUTE ON FUNCTION zz_web.bad_path() TO zz_reader;
""")
db = OPTIONS["dbname"]

print("1. What the user can really do, whatever its settings")
a.execute("""SELECT c.oid::regclass::text, p FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, unnest(ARRAY['INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER']) p
             WHERE c.relkind IN ('r','v','m','p','f') AND n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_t%' AND has_table_privilege('zz_reader', c.oid, p)""")
say("no permission to write on any table or view", not (x := a.fetchall()), str(x) if x else "")
a.execute("""SELECT c.oid::regclass::text FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE c.relkind IN ('r','v','m','p','f') AND n.nspname NOT IN ('pg_catalog','information_schema')
             AND n.nspname NOT LIKE 'pg_t%' AND has_schema_privilege('zz_reader', n.oid, 'USAGE') AND has_table_privilege('zz_reader', c.oid, 'SELECT') AND n.nspname <> 'zz_web'""")
say("nothing can be read outside its schema", not (x := a.fetchall()), str(x) if x else "")
a.execute("""SELECT c.oid::regclass::text, p FROM pg_class c, unnest(ARRAY['SELECT','USAGE','UPDATE']) p WHERE c.relkind = 'S' AND NOT pg_is_other_temp_schema(c.relnamespace)
             AND has_sequence_privilege('zz_reader', c.oid, p)""")
x = a.fetchall()
a.execute("SELECT count(*) FROM pg_class WHERE relkind = 'S'")
say("no permission on any sequence: neither SELECT, USAGE nor UPDATE", not x, str(x) if x else f"{a.fetchone()[0]} looked at")
a.execute("SELECT nspname FROM pg_namespace WHERE nspname NOT LIKE 'pg_t%' AND has_schema_privilege('zz_reader', oid, 'CREATE')")
say("nothing can be created in any schema", not (x := a.fetchall()), str(x) if x else "")
a.execute("SELECT has_database_privilege('zz_reader', %s, 'CREATE')", (db,))
say("no schema can be created in the database", not a.fetchone()[0])
a.execute("""SELECT p.oid::regprocedure::text FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE p.prosecdef AND n.nspname <> 'zz_web'
             AND has_schema_privilege('zz_reader', n.oid, 'USAGE') AND has_function_privilege('zz_reader', p.oid, 'EXECUTE')""")
say("no other function lends it the rights of somebody else", not (x := a.fetchall()), str(x) if x else "")
a.execute("SELECT count(*) FROM pg_auth_members WHERE member IN ('zz_reader'::regrole, 'zz_owner'::regrole)")
say("neither role belongs to another", a.fetchone()[0] == 0)

print("2. With its read-only setting turned off by itself")
me = psycopg2.connect(**{**OPTIONS, "user": "zz_reader"})
me.autocommit = True
q = me.cursor()
say("turning it off is allowed: PostgreSQL never refuses it", ask(q, "SET default_transaction_read_only = off")[0] == "ok")
q.execute("SHOW transaction_read_only")
say("and it is really off", q.fetchone()[0] == "off")
for sql in ("INSERT INTO zz_market.signals VALUES ('x', FALSE)", "UPDATE zz_market.signals SET name = 'x'", "DELETE FROM zz_market.signals", "TRUNCATE zz_market.signals", "INSERT INTO zz_v1.prices VALUES (2)",
            "INSERT INTO zz_web.bad_view VALUES ('x')", "CREATE TABLE zz_web.t (x int)", "CREATE TABLE public.zz_t (x int)", "CREATE SCHEMA zz_mine", "DROP VIEW zz_web.bad_view",
            "SELECT nextval('zz_market.numbered_id_seq')", "SELECT nextval('zz_v1.counter')", "SELECT nextval('public.zz_counter')", "SELECT setval('public.zz_counter', 99)",
            "SELECT last_value FROM public.zz_counter", "ALTER SEQUENCE public.zz_counter RESTART", "CREATE SEQUENCE public.zz_mine",
            "SET ROLE zz_owner", "SET ROLE zz_old", "SELECT * FROM zz_market.signals", "SELECT * FROM zz_market.shown()", "SELECT * FROM zz_v1.prices"):
    got = ask(q, sql)
    say(f"refused by permission: {sql}", got[0] == "refused" or "must be owner" in str(got[1]), "" if got[0] == "refused" else str(got))
a.execute("SELECT (SELECT is_called FROM zz_market.numbered_id_seq), (SELECT is_called FROM zz_v1.counter), (SELECT is_called FROM public.zz_counter)")
say("after those attempts no sequence has moved", a.fetchone() == (False, False, False))
a.execute("GRANT USAGE ON SEQUENCE public.zz_counter TO PUBLIC")
a.execute("SELECT has_sequence_privilege('zz_reader', 'public.zz_counter', 'USAGE')")
say("control: a sequence open to PUBLIC is found by the catalogue, and nextval works", a.fetchone()[0] and ask(q, "SELECT nextval('public.zz_counter')")[0] == "ok")
a.execute("REVOKE USAGE ON SEQUENCE public.zz_counter FROM PUBLIC")
say("what it does need works", ask(q, "SELECT * FROM zz_web.signals()") == ("ok", [("current",)]))
say("a view of the web over the views of the engine does NOT work", ask(q, "SELECT * FROM zz_web.bad_nested")[0] == "refused")

print("3. Attacks on the filter")
q.execute("CREATE FUNCTION pg_temp.look(t text) RETURNS boolean LANGUAGE plpgsql COST 0.0000001 AS $$ BEGIN RAISE NOTICE 'seen %', t; RETURN TRUE; END $$")
seen = lambda sql: (me.notices.clear(), ask(q, sql), any("SECRET" in n for n in me.notices))[2]  # noqa: E731
say("a function of the user inside the query sees nothing hidden in the function of the web", not seen("SELECT * FROM zz_web.signals() WHERE pg_temp.look(name)"))
say("control: with a simple view it DOES see it", seen("SELECT * FROM zz_web.bad_view WHERE pg_temp.look(name)"))
q.execute("CREATE TEMP TABLE signals (name text, reserved boolean); INSERT INTO signals VALUES ('FALSE ONE', FALSE); GRANT SELECT ON signals TO PUBLIC")
say("a temporary table with the same name does not deceive the function of the web", ask(q, "SELECT * FROM zz_web.signals()") == ("ok", [("current",)]))
say("control: with a search_path that does not end in pg_temp it DOES", ask(q, "SELECT * FROM zz_web.bad_path()") == ("ok", [("FALSE ONE",)]))
a.execute("SELECT has_function_privilege('zz_old', 'zz_web.bad_path()', 'EXECUTE'), has_function_privilege('zz_old', 'zz_web.signals()', 'EXECUTE')")
say("a new function is open to everybody until PUBLIC is taken away", a.fetchone() == (True, False))

print("4. What PostgreSQL gives to every user, and this design does not take away")
say("temporary tables: allowed, private, they vanish with the session", True, "seen above")
kept = ask(q, "SELECT lo_from_bytea(0, 'x')")
say("large objects: allowed with the setting off, and they STAY in the database", kept[0] == "ok", str(kept[0]))
if kept[0] == "ok":
    a.execute("SELECT lo_unlink(%s)", (kept[1][0][0],))
print("       the same inside a transaction opened as READ ONLY:", ask(q, "BEGIN READ ONLY; SELECT lo_from_bytea(0, 'x')")[0])
q.execute("ROLLBACK")
got = ask(q, "SELECT pg_try_advisory_lock(424242)")
say("advisory locks: allowed, also those that a daily job may use", got == ("ok", [(True,)]))
a.execute("SELECT datname FROM pg_database WHERE datallowconn AND has_database_privilege('zz_reader', oid, 'CONNECT')")
print("       databases of the server it can connect to:", ", ".join(sorted(x[0] for x in a.fetchall())))

print("5. What existed before")
say("nobody else gained or lost a permission", grants() == before, f"{len(before):,} compared")
old = psycopg2.connect(**{**OPTIONS, "user": "zz_old"})
old.autocommit = True
o = old.cursor()
say("the role of V1 still reads, writes and numbers as before", all(ask(o, sql)[0] == "ok" for sql in ("SELECT * FROM zz_v1.prices", "INSERT INTO zz_v1.prices VALUES (3)", "SELECT nextval('zz_v1.counter')")))
old.close()
me.close()
clean()
a.execute("SELECT version()")
print(a.fetchone()[0].split(" on ")[0])
print("RESULT:", "OK" if not bad else f"{len(bad)} FAILED: {bad}")
sys.exit(bool(bad))
