"""The prices of Binance for the web, in the owner's database: two roles and four functions that only read. On his Mac, with the Python of the daily job.

  INSTALL_PRICES.command    a double click: compares the data, looks at the server, installs, verifies, and goes back by itself if anything is not as it has to be
  ROLLBACK_PRICES.command   takes all of it away

  install_prices.py install | verify | rollback

Authorized by Oscar on 2026-12-31 (M-3). It changes nothing of `market`, of V1, of the daily job nor of its schedule, and touches no signal. No key is printed nor
written in the evidence. The one of sultan_web is made here and kept only in _local/web/database.env, outside Git. Evidence: PRICES_INSTALLED.md.
"""
import csv
import fcntl
import getpass
import hashlib
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2
from psycopg2 import errorcodes
from psycopg2.extensions import encrypt_password

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE)]
import reconcile  # noqa: E402

market = reconcile.market
SQL = {"roles.sql": "434a35e7472f89065d4bffaaa7072d04e633aff93293726e2e19e9c5fd0982cd", "prices.sql": "ebaa35c50a78ec2cfca9b53a1ef77e323bd5630804a5d3b0e79db71fe99f624b"}               # what ChatGPT approved
ENV = ROOT / "_local/web/database.env"
CR = timezone(timedelta(hours=-6))
ROLES = ("sultan_web", "sultan_web_owner")
CALLS = {"price_status", "prices", "price_candles", "price_coverage"}
MINE = CALLS | {"clock"}
TIMES = ((7, 10), (9, 5), (9, 30), (10, 10), (14, 10), (18, 10))          # the runs of now, and the one of 9:05
SOCKETS = ("/tmp", "/private/tmp", "localhost", "127.0.0.1")
# every permission of the server on this database, but those of the schema web
GRANTS = """
    SELECT x.grantee::regrole::text, o.kind, o.name, x.privilege_type, x.is_grantable FROM (
        SELECT 'relation' AS kind, c.oid::regclass::text AS name, COALESCE(c.relacl, acldefault(CASE c.relkind WHEN 'S' THEN 's' ELSE 'r' END::"char", c.relowner)) AS acl FROM pg_class c WHERE c.relkind IN ('r', 'v', 'm', 'S', 'p', 'f')
        UNION ALL SELECT 'column', a.attrelid::regclass::text || '.' || a.attname, a.attacl FROM pg_attribute a WHERE a.attacl IS NOT NULL
        UNION ALL SELECT 'function', p.oid::regprocedure::text, COALESCE(p.proacl, acldefault('f', p.proowner)) FROM pg_proc p
        UNION ALL SELECT 'schema', n.nspname, COALESCE(n.nspacl, acldefault('n', n.nspowner)) FROM pg_namespace n WHERE n.nspname NOT LIKE 'pg_t%'
        UNION ALL SELECT 'database', d.datname, COALESCE(d.datacl, acldefault('d', d.datdba)) FROM pg_database d
        UNION ALL SELECT 'default', a.oid::text, a.defaclacl FROM pg_default_acl a) o, aclexplode(o.acl) x
    WHERE o.name <> 'web' AND o.name NOT LIKE 'web.%'"""
EXPECTED = ({("sultan_web_owner", "relation", f"market.{t}", "SELECT", False) for t in ("assets", "candles", "indicators_final")} | {("sultan_web_owner", "schema", "market", "USAGE", False)}
            | {("sultan_web_owner", "column", f"market.runs.{c}", "SELECT", False) for c in ("run_id", "job", "status", "started_at", "finished_at")})


class Stop(Exception):
    """What is said. Nothing else is done."""


def now():
    return datetime.now(CR)


def ask(db, sql, *args):
    with db.cursor() as q:
        q.execute(sql, args or None)
        return q.fetchall() if q.description else None


def administrator():
    """A connection that can make roles, to the same server and database of the job: its own user or, if it cannot, the one of this Mac. It asks for no key."""
    job = market.connect()
    job.autocommit = True
    same = "SELECT pg_postmaster_start_time(), (SELECT oid FROM pg_database WHERE datname = current_database())"
    if ask(job, "SELECT rolsuper FROM pg_roles WHERE rolname = current_user")[0][0]:
        return job
    here = ask(job, same)
    for host in SOCKETS:
        try:
            db = psycopg2.connect(host=host, port=job.info.port, dbname=job.info.dbname, user=getpass.getuser(), connect_timeout=5)
        except psycopg2.Error:
            continue
        db.autocommit = True
        if ask(db, same) == here and ask(db, "SELECT rolsuper FROM pg_roles WHERE rolname = current_user")[0][0]:
            job.close()
            return db
        db.close()
    job.close()
    raise Stop("no user of this Mac can make roles in PostgreSQL without a key: the one of the job is not an administrator, and the one of the Mac does not come in as one")


def picture(db):
    """Every table of `market`: how many rows, and a sum of all their values. And what the schema is made of."""
    tables = {t: [str(x) for x in ask(db, f'SELECT count(*), COALESCE(sum(hashtextextended(x::text, 0)::numeric), 0) FROM market."{t}" x')[0]] for (t,) in ask(db, "SELECT tablename FROM pg_tables WHERE schemaname = 'market' ORDER BY 1")}
    made = ask(db, """SELECT 'view', viewname, definition FROM pg_views WHERE schemaname = 'market' UNION ALL SELECT 'function', p.oid::regprocedure::text, pg_get_functiondef(p.oid) FROM pg_proc p WHERE p.pronamespace = 'market'::regnamespace
                      UNION ALL SELECT 'trigger', g.tgname || ' ' || g.tgrelid::regclass, pg_get_triggerdef(g.oid) || g.tgenabled::text FROM pg_trigger g JOIN pg_class c ON c.oid = g.tgrelid WHERE c.relnamespace = 'market'::regnamespace AND NOT g.tgisinternal ORDER BY 1, 2""")
    return tables, hashlib.sha256(repr(made).encode()).hexdigest()


def there(db):
    return [r for r in ROLES if ask(db, "SELECT to_regrole(%s) IS NOT NULL", r)[0][0]] + (["schema web"] if ask(db, "SELECT to_regnamespace('web') IS NOT NULL")[0][0] else [])


def quiet(db):
    """Not during a run nor just before one."""
    t = now()
    minute = t.hour * 60 + t.minute
    if any(-15 <= minute - (h * 60 + m) <= 5 for h, m in TIMES):
        raise Stop("a download is about to start: repeat it in twenty minutes")
    if ask(db, "SELECT count(*) FROM market.runs WHERE status = 'running'")[0][0]:
        raise Stop("a download is working: repeat it in three minutes")
    path = Path(market.source.RAW) / "update.lock"
    if path.is_file():
        with open(path) as lock:                                        # to read: the file does not change, and it is let go at once
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Stop("a download is working: repeat it in three minutes") from None


def before(db):
    """[(what, what was found)], or it stops."""
    for name, mark in SQL.items():
        if hashlib.sha256((ROOT / "V2/10 Web/database" / name).read_bytes()).hexdigest() != mark:
            raise Stop(f"{name} is not the approved one")
    version = db.info.server_version // 10000
    if version < 15:
        raise Stop(f"PostgreSQL {version}: these functions were tried on 16")
    if there(db):
        raise Stop(f"there is something of this already: {', '.join(there(db))}")
    own = "n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_t%'"
    open_ = [r[0] for r in ask(db, f"SELECT DISTINCT c.oid::regclass::text FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace, aclexplode(c.relacl) x WHERE x.grantee = 0 AND {own}")]
    if open_:
        raise Stop(f"{len(open_)} tables are open to everybody, and the web would reach them: {', '.join(open_[:5])}")
    if [1 for (s,) in ask(db, f"SELECT n.nspname FROM pg_namespace n WHERE {own} AND has_schema_privilege('public', n.oid, 'CREATE')")]:
        raise Stop("everybody can create objects in some schema of this database, and the web could too")
    strong = [r[0] for r in ask(db, f"SELECT p.oid::regprocedure::text FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE p.prosecdef AND {own} AND has_function_privilege('public', p.oid, 'EXECUTE')")]
    if strong:
        raise Stop(f"{len(strong)} functions run with the rights of their owner and are open to everybody")
    return [("PostgreSQL", ask(db, "SHOW server_version")[0][0]), ("Tables open to everybody", 0), ("Schemas where everybody can create", 0), ("Functions with the rights of another, open to everybody", 0), ("Roles and schema of the web, before", "none")]


def text_of(pair, tf):
    with open(market.CSV / f"{pair}_{tf}.csv", newline="") as f:
        return [tuple(r) for r in csv.reader(f)][1:]


def keys():
    return dict(line.split("=", 1) for line in ENV.read_text().splitlines() if "=" in line)


def as_web(**other):
    k = keys() | other
    db = psycopg2.connect(host=k["WEB_DB_HOST"], port=k["WEB_DB_PORT"], dbname=k["WEB_DB_NAME"], user=k["WEB_DB_USER"], password=k["WEB_DB_PASSWORD"], connect_timeout=5)
    db.autocommit = True
    return db


def verify(admin):
    """What the web receives, as sultan_web and with its key, against the files. And what it cannot do. [(what, what was found)], or it stops."""
    out, db = [], as_web()
    try:
        total = missing = 0
        shown = {(r[0], r[2]): r for r in ask(db, "SELECT pair, market, timeframe, price_state, to_char(open_time AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI'), open, high, low, close, volume_base, volume_usdt, trades::text, pending FROM web.prices()")}
        for pair, mkt, tf, _ in market.files():
            wanted, got, edge, more = text_of(pair, tf), [], None, True
            while more:
                page = ask(db, "SELECT open_time, to_char(open_time AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI'), open, high, low, close, volume_base, volume_usdt, trades::text, market, missing_before, earlier, confirmation FROM web.price_candles(%s, %s, %s, 1000)", pair, tf, edge)
                if not page:
                    raise Stop(f"{pair} {tf}: no candles")
                got, edge, more = page + got, page[0][0], page[0][11]
            if [r[1:9] for r in got] != wanted or {r[9] for r in got} != {mkt}:
                raise Stop(f"{pair} {tf}: what the web receives is not the file")
            last = next(r for r in reversed(got) if r[12] == "confirmed")
            if shown[pair, tf][4:12] != last[1:9] or shown[pair, tf][1] != mkt:
                raise Stop(f"{pair} {tf}: the last price is not its last confirmed candle")
            total, missing = total + len(got), missing + sum(r[10] for r in got)
        if len(shown) != 58:
            raise Stop(f"{len(shown)} series and not 58")
        told = {(r[0], r[1]): r[2] for r in ask(db, "SELECT DISTINCT pair, timeframe, missing FROM web.price_coverage()")}
        if (len(told), sum(told.values())) != (58, missing):
            raise Stop("the coverage does not add up to the candles")
        states = [r[3] for r in shown.values()]
        status = ask(db, "SELECT clock_ok, last_status, last_success FROM web.price_status()")[0]
        out += [("Assets / series", f"{len({p for p, _ in shown})} / {len(shown)}"), ("Candles received by the web, equal to the files digit by digit", f"{total:,}"), ("Missing at Binance", missing),
                ("State of the last prices", ", ".join(f"{states.count(s)} {s}" for s in sorted(set(states)))), ("Last download that ended well, Costa Rica", f"{status[2].astimezone(CR):%Y-%m-%d %H:%M:%S}"), ("Clock", "right" if status[0] else "BEHIND")]
        refused = ("SELECT 1 FROM market.candles", "SELECT 1 FROM market.signals", "SELECT 1 FROM market.signals_today", "SELECT 1 FROM market.runs", "INSERT INTO market.assets VALUES ('X', 'spot')", "UPDATE market.candles SET close = 1", "DELETE FROM market.candles", "TRUNCATE market.candles",
                   "SELECT web.clock()", "CREATE TABLE web.x (x int)", "CREATE TABLE public.x (x int)", "CREATE SCHEMA x", "SET ROLE sultan_web_owner", "SELECT nextval('market.runs_run_id_seq')", "CREATE ROLE x")
        for sql in refused:
            with db.cursor() as q:
                q.execute("SET default_transaction_read_only = off")
                q.execute("BEGIN")
                try:
                    q.execute(sql)
                    raise Stop(f"the web could do this: {sql}")
                except psycopg2.Error as e:
                    if e.pgcode != errorcodes.INSUFFICIENT_PRIVILEGE:
                        raise Stop(f"not refused for want of permission, {e.pgcode}: {sql}") from None
                finally:
                    q.execute("ROLLBACK")
        out.append(("Forbidden things tried as sultan_web, all refused for want of permission", len(refused)))
    finally:
        db.close()
    flags = ask(admin, "SELECT rolname, rolcanlogin, rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls, EXISTS (SELECT 1 FROM pg_auth_members m WHERE m.member = r.oid), rolconnlimit FROM pg_roles r WHERE rolname = ANY(%s) ORDER BY 1", list(ROLES))
    if flags != [("sultan_web", True, False, False, 5), ("sultan_web_owner", False, False, False, -1)]:
        raise Stop("the roles do not have the attributes approved")
    made = {(n, o, d, e) for n, o, d, e in ask(admin, "SELECT p.proname::text, p.proowner::regrole::text, p.prosecdef, has_function_privilege('sultan_web', p.oid, 'EXECUTE') FROM pg_proc p WHERE p.pronamespace = 'web'::regnamespace")}
    if made != {(n, "sultan_web_owner", True, n in CALLS) for n in MINE}:
        raise Stop("the functions of the schema web are not the five approved")
    if ask(admin, "SELECT count(*) FROM pg_class WHERE relnamespace = 'web'::regnamespace")[0][0]:
        raise Stop("there is a table or a view in the schema web")
    reach = "c.relkind IN ('r', 'v', 'm', 'p', 'f') AND n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_t%' AND has_table_privilege('sultan_web', c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER')"
    if ask(admin, f"SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE {reach}")[0][0]:
        raise Stop("sultan_web reaches some table")
    out.append(("Tables that sultan_web reaches / functions that it can execute", f"0 / {len(CALLS)}"))
    try:
        as_web(WEB_DB_PASSWORD="not the key").close()
        out.append(("Its key", "**not asked for by this server**: its rules let in from this Mac without one. What protects is the permission"))
    except psycopg2.OperationalError:
        out.append(("Its key", "asked for: another one is refused"))
    return out


def take_away(db, whole=False):
    """Only what this file put. With anything else in the schema web it does not touch it. whole: inside an installation that fails, where nothing of it was there a moment before."""
    if not whole and "schema web" in there(db):
        if {r[0] for r in ask(db, "SELECT proname::text FROM pg_proc WHERE pronamespace = 'web'::regnamespace")} - MINE or ask(db, "SELECT count(*) FROM pg_class WHERE relnamespace = 'web'::regnamespace")[0][0]:
            raise Stop("the schema web has something else: it is not taken away")
    roles = [r for r in there(db) if r in ROLES]
    ask(db, "BEGIN")
    try:
        ask(db, "DROP SCHEMA IF EXISTS web CASCADE")
        for r in roles:
            ask(db, "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE usename = %s", r)
            ask(db, f"DROP OWNED BY {r}")
            ask(db, f"DROP ROLE {r}")
        ask(db, "COMMIT")
    except BaseException:
        ask(db, "ROLLBACK")
        raise
    ENV.unlink(missing_ok=True)


def put(db):
    for name in SQL:
        ask(db, (ROOT / "V2/10 Web/database" / name).read_text(encoding="utf-8"))
    key = secrets.token_urlsafe(32)
    ask(db, "ALTER ROLE sultan_web PASSWORD %s", encrypt_password(key, "sultan_web", db, "scram-sha-256"))      # the server and its log never see the key
    job = market.connect()
    host, port, name = job.info.host, job.info.port, job.info.dbname
    job.close()
    ENV.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(ENV.parent, 0o700)
    ENV.unlink(missing_ok=True)
    with os.fdopen(os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(f"WEB_DB_HOST={host}\nWEB_DB_PORT={port}\nWEB_DB_NAME={name}\nWEB_DB_USER=sultan_web\nWEB_DB_PASSWORD={key}\n")


def page(result, rows):
    grid = "\n".join(["| What | Found |", "| --- | --- |", *(f"| {a} | {b} |" for a, b in rows)])
    (HERE / "PRICES_INSTALLED.md").write_text(f"""# The prices in the owner's database: {result}

Generated by `install_prices.py` on {now():%Y-%m-%d %H:%M:%S} Costa Rica, on his Mac. Authorized by Oscar, 2026-12-31, M-3. No key is written here, and no signal was looked at.

{grid}

The data against Binance, in that same moment: [POSTGRES_RECONCILIATION.md](POSTGRES_RECONCILIATION.md).
""", encoding="utf-8")


def install():
    print("1 de 4. Comparando la base con los archivos y con Binance...")
    if reconcile.main():
        raise Stop("the data does not match, or a download is working. Nothing was installed")
    db = administrator()
    try:
        print("2 de 4. Mirando los permisos del servidor...")
        quiet(db)
        rows = before(db)
        data, grants = picture(db), set(ask(db, GRANTS))
        print("3 de 4. Instalando...")
        try:
            put(db)
            print("4 de 4. Verificando las 58 series como las vera la Web...")
            rows += verify(db)
            if picture(db) != data:
                raise Stop("something of market changed")
            now_ = set(ask(db, GRANTS))
            if grants - now_ or now_ - grants != EXPECTED:
                raise Stop("the permissions of somebody else changed, or are not the approved ones")
            rows += [("Tables, views, functions and triggers of `market`, before and after", f"the same: {len(data[0])} tables"), ("Permissions of the others, before and after", f"the same: {len(grants):,}"), ("Permissions added in `market`, all to read", len(EXPECTED))]
        except BaseException as e:
            why = str(e) if isinstance(e, Stop) else f"{type(e).__name__} {getattr(e, 'pgcode', '') or ''}".strip()      # never its text: it could have the address
            take_away(db, whole=True)
            same = set(ask(db, GRANTS)) == grants and not there(db)
            page("**NOT INSTALLED**", [("Why", why), ("Taken away again", "yes, and the permissions are those of before" if same else "**LOOK AT IT: something is left**")])
            raise Stop(f"{why}. It was taken away again{'' if same else ', and SOMETHING IS LEFT'}") from None
    finally:
        db.close()
    page("installed and verified", rows)
    for a, b in rows:
        print(f"OK  {a}: {b}")


def main(args):
    try:
        if args == ["install"]:
            install()
        elif args == ["verify"]:
            db = administrator()
            try:
                for a, b in verify(db):
                    print(f"OK  {a}: {b}")
            finally:
                db.close()
        elif args == ["rollback"]:
            db = administrator()
            try:
                if not there(db):
                    raise Stop("there is nothing to take away")
                quiet(db)
                take_away(db)
                page("taken away", [("Roles and schema of the web", "none"), ("Permissions that were added", sum(x[0] in ROLES for x in ask(db, GRANTS)))])
            finally:
                db.close()
        else:
            print(__doc__)
            return 2
    except Stop as e:
        print("STOP:", e)
        return 1
    except psycopg2.OperationalError:
        print("STOP: PostgreSQL does not answer. Nothing was changed")
        return 1
    print("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
