"""The prices of Binance for the web, in the owner's database: two roles and four functions that only read. On his Mac, with the Python of the daily job.

  INSTALL_PRICES.command    a double click: compares the data, looks at the server, installs, verifies, and goes back by itself if anything is not as it has to be
  ROLLBACK_PRICES.command   takes all of it away

  install_prices.py install | verify | rollback

Authorized by Oscar on 2026-12-31 (M-3). It changes nothing of `market`, of V1, of the daily job nor of its schedule, and touches no signal. No key is printed nor
written in the evidence. The one of sultan_web is made here and kept only in _local/web/database.env, outside Git. Evidence: PRICES_INSTALLED.md.

Three guards, asked for by ChatGPT in M-5:
  receipt      _local/web/price_installation.json says which server, database, roles, schema and functions are of this installation, by their internal number, and the roles and the schema carry
               its mark. Only that is taken away. Without the receipt, or if something does not match, it stops and touches nothing
  one piece    everything goes in with one COMMIT, and the receipt is on the disk before it. After a cut, ROLLBACK_PRICES.command finds out what was left, and can be repeated
  the job      the lock of the daily job is held from the beginning to the end, 10 minutes at most, and it does not begin in the 15 before a run
"""
import contextlib
import csv
import fcntl
import getpass
import hashlib
import json
import os
import secrets
import signal
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2
from psycopg2 import errorcodes, errors
from psycopg2.extensions import encrypt_password

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE)]
import reconcile  # noqa: E402

market = reconcile.market
SQL = {"roles.sql": "434a35e7472f89065d4bffaaa7072d04e633aff93293726e2e19e9c5fd0982cd", "prices.sql": "ebaa35c50a78ec2cfca9b53a1ef77e323bd5630804a5d3b0e79db71fe99f624b"}               # what ChatGPT approved
ENV = ROOT / "_local/web/database.env"
RECEIPT = ROOT / "_local/web/price_installation.json"
AGAIN = "Nothing is known for sure until it is looked at. With PostgreSQL working, a double click on ROLLBACK_PRICES.command: it takes away only what is of this installation, and can be repeated"
LIMIT, GRACE = 480, 120                                                    # seconds with the lock: to stop in order, and to let go whatever happens
TRIES, PAUSE = 5, 2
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


def say(*words):
    with contextlib.suppress(OSError, ValueError):                      # the window may be closed already
        print(*words, flush=True)


@contextlib.contextmanager
def hold():
    """The lock of the daily job, the same one and in the same way. While it is held no download begins, and if one is working this does not begin.
    It never reaches a run: it begins more than 15 minutes before, and lets go in 10 at most, by the clock of the wall, also if the Mac slept in between."""
    t = now()
    minute = t.hour * 60 + t.minute
    if any(-15 <= minute - (h * 60 + m) <= 5 for h, m in TIMES):
        raise Stop("a download is about to start: repeat it in twenty minutes")
    folder = Path(market.source.RAW)
    if not folder.is_dir():
        raise Stop("the folder of the daily job is not there")
    with open(folder / "update.lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("a download is working: repeat it in three minutes") from None
        done, end = threading.Event(), time.time() + LIMIT

        def watch():
            asked = False
            while not done.wait(0.2):
                if time.time() > end + GRACE:
                    say(f"STOP: too long. It lets go of the daily job. {AGAIN}")
                    os._exit(3)
                if time.time() > end and not asked:
                    asked = True
                    os.kill(os.getpid(), signal.SIGALRM)

        def interrupted(number, _):
            raise Stop(f"interrupted, {signal.Signals(number).name}")
        old = {n: signal.signal(n, interrupted) for n in (signal.SIGALRM, signal.SIGHUP, signal.SIGTERM)}
        threading.Thread(target=watch, daemon=True).start()
        try:
            yield
        finally:
            done.set()
            for n, h in old.items():
                signal.signal(n, h)


def quiet(db):
    if ask(db, "SELECT count(*) FROM market.runs WHERE status = 'running'")[0][0]:
        raise Stop("a download is working: repeat it in three minutes")


def receipt(**new):
    """What is on the disk, or writes it: whole or not at all, and on the disk before going on."""
    if not new:
        return json.loads(RECEIPT.read_text()) if RECEIPT.exists() else None
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(RECEIPT.parent, 0o700)
    half = RECEIPT.with_suffix(".half")
    with open(half, "w") as f:
        json.dump((receipt() or {}) | new | {"written": f"{now():%Y-%m-%d %H:%M:%S}"}, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(half, RECEIPT)
    where = os.open(RECEIPT.parent, os.O_RDONLY)
    os.fsync(where)
    os.close(where)


def identity(db):
    return [str(x) for x in ask(db, "SELECT (SELECT system_identifier FROM pg_control_system()), d.oid, d.datname FROM pg_database d WHERE d.datname = current_database()")[0]]


def same_place(db):
    """Before anything of a way back: the server and the database of this connection are those of the receipt, whether or not something is found there."""
    r = receipt()
    if r and r.get("server") != identity(db):
        raise Stop("the receipt is of another server or database. Nothing was taken away, and the receipt and database.env are kept")


def mark(number):
    return f"Prices for the web, installation {number}. Made by install_prices.py"


def objects(db):
    """{what: [its internal number, its mark]} of whatever has our names."""
    return {k: [str(o), m] for k, o, m in ask(db, """
        SELECT 'role ' || rolname, oid, shobj_description(oid, 'pg_authid') FROM pg_roles WHERE rolname = ANY(%s) UNION ALL SELECT 'schema web', oid, obj_description(oid, 'pg_namespace') FROM pg_namespace WHERE nspname = 'web'
        UNION ALL SELECT 'function ' || oid::regprocedure, oid, NULL FROM pg_proc WHERE pronamespace = to_regnamespace('web')""", list(ROLES))}


def ours(db):
    """What is there of this installation. It stops if one thing with our names is not of it, or if somebody has put something of his on top."""
    same_place(db)
    found, r = objects(db), receipt()
    if not found:
        return found
    if not r or not r.get("objects"):
        raise Stop("there is something with these names and no receipt says that it is of this installation. Nothing was taken away")
    strange = [k for k, v in found.items() if r["objects"].get(k) != v]
    if strange:
        raise Stop(f"not of this installation: {', '.join(strange)}. Nothing was taken away")
    mine = [int(v[0]) for k, v in found.items() if k.startswith("function")]
    roles = [int(v[0]) for k, v in found.items() if k.startswith("role")]
    other = ask(db, """SELECT pg_describe_object(classid, objid, 0) FROM pg_depend WHERE refclassid = 'pg_namespace'::regclass AND refobjid = to_regnamespace('web') AND NOT (classid = 'pg_proc'::regclass AND objid = ANY(%s::oid[]))
        UNION SELECT 'something of the roles in the database ' || COALESCE((SELECT datname FROM pg_database WHERE oid = s.dbid), '-') FROM pg_shdepend s WHERE refclassid = 'pg_authid'::regclass AND refobjid = ANY(%s::oid[]) AND deptype NOT IN ('a', 'i')
              AND NOT (dbid = (SELECT oid FROM pg_database WHERE datname = current_database()) AND classid = 'pg_proc'::regclass AND objid = ANY(%s::oid[]))
        UNION SELECT 'a member of the roles' FROM pg_auth_members WHERE roleid = ANY(%s::oid[]) OR member = ANY(%s::oid[])""", mine, roles, mine, roles, roles)
    if other:
        raise Stop(f"somebody has put something on top of it: {', '.join(sorted(str(x[0]) for x in other))}. Nothing was taken away")
    return found


def before(db):
    """[(what, what was found)], or it stops."""
    if ENV.exists():
        raise Stop("there is a database.env already, and it is not touched")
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


def finished(db):
    """After a cut the server may still be working on what it was told: that connection is closed, and nobody looks until it is not there."""
    name = f"sultan_prices_{receipt()['installation']}"
    for _ in range(40):
        if not ask(db, "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = %s AND pid <> pg_backend_pid()", name):
            return
        time.sleep(0.25)
    raise Stop("the connection that was cut is still working in the server")


def take_away(db):
    """Only what the receipt says, all of it or nothing. It drops nothing in cascade. Without anything to take away it only tidies the receipt: that is why it can be repeated."""
    same_place(db)
    if receipt():
        finished(db)
    ask(db, "BEGIN")
    try:
        found = ours(db)
        for k in found:
            if k.startswith("function"):
                ask(db, f"DROP FUNCTION {k[9:]}")
        if "schema web" in found:
            ask(db, "DROP SCHEMA web")
        for role in (x for x in ROLES if f"role {x}" in found):
            ask(db, "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE usename = %s", role)
            ask(db, f"DROP OWNED BY {role}")                            # its permissions: it owns nothing else, that was looked at above
            ask(db, f"DROP ROLE {role}")
        ask(db, "COMMIT")
    except errors.DependentObjectsStillExist:
        ask(db, "ROLLBACK")
        raise Stop("something of somebody else depends on it. Nothing was taken away") from None
    except BaseException:
        if not db.closed:
            with contextlib.suppress(psycopg2.Error):
                ask(db, "ROLLBACK")
        raise
    r = receipt()
    if r:
        if ENV.exists() and keys().get("WEB_DB_INSTALLATION") == r["installation"]:
            ENV.unlink()
        receipt(state="taken away")
        os.replace(RECEIPT, RECEIPT.with_name(f"price_installation_{r['installation']}.json"))      # kept, as evidence
    return len(found)


def put(db):
    """Everything with one COMMIT. The receipt and the key are on the disk just before it."""
    job = market.connect()
    host, port, name = job.info.host, job.info.port, job.info.dbname
    job.close()
    number, key = receipt()["installation"], secrets.token_urlsafe(32)
    text = {n: (ROOT / "V2/10 Web/database" / n).read_text(encoding="utf-8") for n in SQL}
    body, end = text["prices.sql"].rstrip()[:-7], text["prices.sql"].rstrip()[-7:]
    if end != "COMMIT;" or "\nCOMMIT" in body or "COMMIT" in text["roles.sql"]:
        raise Stop("the approved files do not end as they should")
    ask(db, "BEGIN")
    ask(db, text["roles.sql"])
    ask(db, body.replace("\nBEGIN;\n", "\n", 1))                          # the same text, without its own beginning and end
    for what in (*(f"ROLE {r}" for r in ROLES), "SCHEMA web"):
        ask(db, f"COMMENT ON {what} IS %s", mark(number))
    ask(db, "ALTER ROLE sultan_web PASSWORD %s", encrypt_password(key, "sultan_web", db, "scram-sha-256"))      # the server and its log never see the key
    with os.fdopen(os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(f"WEB_DB_HOST={host}\nWEB_DB_PORT={port}\nWEB_DB_NAME={name}\nWEB_DB_USER=sultan_web\nWEB_DB_PASSWORD={key}\nWEB_DB_INSTALLATION={number}\n")
        f.flush()
        os.fsync(f.fileno())
    receipt(state="committing", objects=objects(db))
    ask(db, "COMMIT")
    receipt(state="in the database, not verified")


def recover(why, grants):
    """After any fault. It asks again with a new connection and believes only what it sees. It never says that nothing changed without having looked."""
    for n in (signal.SIGALRM, signal.SIGHUP, signal.SIGTERM, signal.SIGINT):
        signal.signal(n, signal.SIG_IGN)
    db = None
    try:
        for i in range(TRIES):
            try:
                db = administrator()
                break
            except (psycopg2.Error, Stop):
                time.sleep(PAUSE if i < TRIES - 1 else 0)
        if db is None:
            raise psycopg2.OperationalError
        n = take_away(db)
        same = set(ask(db, GRANTS)) == grants and not there(db)
        page("**NOT INSTALLED**", [("Why", why), ("Looked at again, with a new connection", f"{n} objects of this installation were there, and were taken away" if n else "nothing of it was there"), ("Permissions", "those of before" if same else "**LOOK AT IT: they are not those of before**")])
        return f"{why}. It was taken away again{'' if same else ', and SOMETHING IS LEFT'}"
    except Stop as e:
        page("**STOPPED HALFWAY**", [("Why", why), ("It was not taken away, because", str(e)), ("Receipt", f"kept, installation {receipt()['installation']}"), ("What to do", AGAIN)])
        return f"{why}. SOMETHING IS LEFT: {e}. {AGAIN}"
    except psycopg2.Error:
        page("**STOPPED HALFWAY: NOT KNOWN**", [("Why", why), ("PostgreSQL", "does not answer: it is not known whether something was left"), ("Receipt", f"kept, installation {receipt()['installation']}, {receipt()['state']}"), ("What to do", AGAIN)])
        return f"{why}. PostgreSQL does not answer, and something may be left. {AGAIN}"
    finally:
        if db is not None:
            db.close()
        signal.signal(signal.SIGINT, signal.default_int_handler)


def page(result, rows):
    grid = "\n".join(["| What | Found |", "| --- | --- |", *(f"| {a} | {b} |" for a, b in rows)])
    (HERE / "PRICES_INSTALLED.md").write_text(f"""# The prices in the owner's database: {result}

Generated by `install_prices.py` on {now():%Y-%m-%d %H:%M:%S} Costa Rica, on his Mac. Authorized by Oscar, 2026-12-31, M-3. No key is written here, and no signal was looked at.

{grid}

The data against Binance, in that same moment: [POSTGRES_RECONCILIATION.md](POSTGRES_RECONCILIATION.md).
""", encoding="utf-8")


def install():
    if receipt():
        raise Stop(f"there is a receipt of another installation: {receipt()['state']}. To begin again, first ROLLBACK_PRICES.command")
    say("1 de 4. Comparando la base con los archivos y con Binance...")
    if reconcile.main():
        raise Stop("the data does not match, or a download is working. Nothing was installed")
    db = administrator()
    try:
        say("2 de 4. Mirando los permisos del servidor...")
        quiet(db)
        rows = before(db)
        data, grants = picture(db), set(ask(db, GRANTS))
        number = secrets.token_hex(8)
        say("3 de 4. Instalando...")
        try:
            receipt(installation=number, state="preparing", server=identity(db), objects={}, began=f"{now():%Y-%m-%d %H:%M:%S}")
            ask(db, f"SET application_name = 'sultan_prices_{number}'")
            ask(db, "SET statement_timeout = '60s'")
            put(db)
            say("4 de 4. Verificando las 58 series como las vera la Web...")
            rows += verify(db)
            if picture(db) != data:
                raise Stop("something of market changed")
            now_ = set(ask(db, GRANTS))
            if grants - now_ or now_ - grants != EXPECTED:
                raise Stop("the permissions of somebody else changed, or are not the approved ones")
            if len(ours(db)) != 8:
                raise Stop("the receipt does not have the eight objects")
            rows += [("Tables, views, functions and triggers of `market`, before and after", f"the same: {len(data[0])} tables"), ("Permissions of the others, before and after", f"the same: {len(grants):,}"), ("Permissions added in `market`, all to read", len(EXPECTED)),
                     ("Receipt", f"installation {number}: 2 roles, 1 schema and 5 functions, by their internal number")]
            receipt(state="installed and verified")
        except BaseException as e:
            why = str(e) if isinstance(e, Stop) else f"{type(e).__name__} {getattr(e, 'pgcode', '') or ''}".strip()      # never its text: it could have the address
            with contextlib.suppress(psycopg2.Error):
                db.close()
            raise Stop(recover(why, grants)) from None
    finally:
        db.close()
    page("installed and verified", rows)
    for a, b in rows:
        say(f"OK  {a}: {b}")


def rollback():
    db = administrator()
    try:
        if not there(db) and not receipt():
            raise Stop("there is nothing to take away")
        same_place(db)
        quiet(db)
        n = take_away(db)
        page("taken away", [("Objects of this installation taken away now", n), ("Roles and schema of the web", "none"), ("Permissions that were added", sum(x[0] in ROLES for x in ask(db, GRANTS)))])
        say(f"{n} objects taken away")
    finally:
        db.close()


def main(args):
    try:
        if args == ["install"]:
            with hold():
                install()
        elif args == ["verify"]:
            db = administrator()
            try:
                for a, b in verify(db):
                    print(f"OK  {a}: {b}")
            finally:
                db.close()
        elif args == ["rollback"]:
            with hold():
                rollback()
        else:
            print(__doc__)
            return 2
    except Stop as e:
        say("STOP:", e)
        return 1
    except psycopg2.Error as e:
        what = f"PostgreSQL does not answer, or stopped answering ({type(e).__name__})"
        say(f"STOP: {what}. " + (AGAIN if receipt() else "Nothing had been begun"))
        return 1
    say("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
