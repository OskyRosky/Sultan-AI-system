"""The technical measures of Build for the web, in the owner's database: ONE function more, web.price_indicators, that only reads. On his Mac, with the Python of the daily job.

  INSTALL_INDICATORS.command    a double click: looks, installs, verifies, and goes back by itself if anything is not as it has to be
  ROLLBACK_INDICATORS.command   takes that function away, and nothing else. The prices stay

  install_indicators.py install | verify | rollback

**It does not install without INDICATORS_AUTHORIZATION.md,** the approval of Oscar (M-9) for this very file. The whole page is compared, and not looked for words in it: see approval().
`verify` changes nothing and has the same guards as the other two: the hours, the lock of the daily job, the receipt, and the server and database.

The prices of M-3 stay as they were approved: neither its installer, its receipt, its key, its roles nor its five functions change. This one has its own receipt, _local/web/indicator_installation.json,
and its own way back. Its guards are the ones of install_prices.py, used from there and not copied: the same server and database, the lock of the daily job, the hours, one COMMIT, and looking again after a cut.
**To take the prices away, this goes first:** ROLLBACK_PRICES.command sees a function that is not in its receipt, stops, and touches nothing.

The web looks at INDICATORS_INSTALLED.md: it is the last thing that is written, and the first one that is taken away.
"""
import contextlib
import hashlib
import importlib.util
import os
import re
import secrets
import signal
import sys
import time
from datetime import date
from pathlib import Path

import psycopg2
from psycopg2 import errorcodes, errors

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE)]
import install_prices as P  # noqa: E402

import derived  # noqa: E402  of the daily job: install_prices puts its folder in the path
import indicators  # noqa: E402

Stop, ask, say = P.Stop, P.ask, P.say
# The guards of M-3 with another receipt: the same code, a second time
spec = importlib.util.spec_from_file_location("install_prices_for_the_indicators", P.__file__)
mine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mine)
mine.Stop, mine.RECEIPT = Stop, ROOT / "_local/web/indicator_installation.json"

WEB = ROOT / "V2/10 Web/database"
APPROVED = {HERE / "install_prices.py": "fe043b940ac9496daf26b5f2d3ff462ca28229e9d3d28e749db0440b777d317e", WEB / "roles.sql": P.SQL["roles.sql"], WEB / "prices.sql": P.SQL["prices.sql"],
            WEB / "indicators.sql": "9c31e4ce813f1de540b05371a85d3a4be46e94350db0da50397cc091ed9d4730"}
FORMULAS = {"indicators.py": "f0ce880c484866f9c1ad85ad294ab82a8d553b3cd1236fc37f8e03a21169184f", "derived.py": "d111ce889c426ccfa70de2bd18161f624a0016bf1d49f81a6ced90fe45f7582b"}      # the ones that were audited with this function
WORDS, PAGE, LAST = HERE / "INDICATORS_AUTHORIZATION.md", HERE / "INDICATORS_INSTALLED.md", HERE / "INDICATORS_LAST_RUN.md"
TITLE = "# The technical measures in the owner's database: installed and verified"      # to the letter: the web compares it
NAME = "price_indicators"
SIGN = f"web.{NAME}(text,text,timestamp with time zone,integer)"
EIGHT = ("role sultan_web", "role sultan_web_owner", "schema web", "function web.clock()", "function web.price_status()", "function web.prices(text)", "function web.price_coverage(text)", "function web.price_candles(text,text,timestamp with time zone,integer)")      # what M-3 installs: the first three carry its mark
NAMES = ("sma_20", "sma_50", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14", "close_vs_high_52w")
AGAIN = "Nothing is known for sure until it is looked at. With PostgreSQL working, a double click on ROLLBACK_INDICATORS.command: it takes away only this function, and can be repeated"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mark(number):
    return f"Measures for the web, installation {number}. Made by install_indicators.py"


def found(db):
    """[internal number, mark] of the function, or None."""
    r = ask(db, "SELECT oid::text, obj_description(oid, 'pg_proc') FROM pg_proc WHERE oid = to_regprocedure(%s)", SIGN)
    return list(r[0]) if r else None


def schema_web(db):
    """Everything of the schema web: the functions whole, with their owner, permissions and mark, and the schema itself."""
    return set(ask(db, """SELECT p.oid::regprocedure::text, p.oid::text, pg_get_functiondef(p.oid), p.proowner::regrole::text, p.proacl::text, obj_description(p.oid, 'pg_proc') FROM pg_proc p WHERE p.pronamespace = to_regnamespace('web')
                          UNION ALL SELECT 'schema', n.oid::text, '', n.nspowner::regrole::text, n.nspacl::text, obj_description(n.oid, 'pg_namespace') FROM pg_namespace n WHERE n.nspname = 'web'
                          UNION ALL SELECT 'other', c.oid::text, c.relname, '', '', '' FROM pg_class c WHERE c.relnamespace = to_regnamespace('web')
                          UNION ALL SELECT 'role', r.oid::text, r.rolname, r.rolconfig::text, concat(r.rolcanlogin, r.rolsuper, r.rolcreaterole, r.rolcreatedb, r.rolreplication, r.rolbypassrls, r.rolinherit, r.rolconnlimit), shobj_description(r.oid, 'pg_authid') FROM pg_roles r WHERE r.rolname LIKE 'sultan_web%%'"""))


def approval(day):
    """The only page that authorizes, to the letter. There is no place in it for a condition, a draft nor a pending state. It is written only after Oscar has said it."""
    return f"""# M-9: installation of web.price_indicators

Status: AUTHORIZED BY OSCAR
Date: {day}
Installer: install_indicators.py
SHA-256: {sha(__file__)}

Oscar authorizes this installation, once M-7 and M-8 are approved, with this installer and no other.
"""


def authorized():
    """Anything that is not that page, whole, is a no: another state, another fingerprint, one word more or less, or a date that is not one."""
    text = WORDS.read_text(encoding="utf-8") if WORDS.is_file() else ""
    day = re.search(r"^Date: (\d{4}-\d\d-\d\d)$", text, re.M)
    try:
        good = bool(day) and text == approval(day[1]) and date(2027, 1, 1) <= date.fromisoformat(day[1]) <= P.now().date()
    except ValueError:
        good = False
    if not good:
        raise Stop("it is not authorized: INDICATORS_AUTHORIZATION.md is not there, or is not the approval of Oscar for this very file. Nothing was looked at")


def before(db):
    """[(what, what was found)], or it stops."""
    for path, what in APPROVED.items():
        if sha(path) != what:
            raise Stop(f"{path.name} is not the one that was audited")
    for name, what in FORMULAS.items():
        if sha(Path(indicators.__file__).with_name(name)) != what:
            raise Stop(f"{name} is not the one that was audited with this function: its formulas have to be looked at again")
    if found(db):
        raise Stop("the function is there already, and no receipt says that it is of this installation. It was not touched")
    r = P.receipt()
    if not r or r["state"] != "installed and verified" or len(P.ours(db)) != 8:
        raise Stop("the prices of M-3 are not installed and verified: they go first")
    if not P.EXPECTED <= set(ask(db, P.GRANTS)):
        raise Stop("the permissions of M-3 are not all there")
    left = derived.pending(db, "indicators", indicators.FORMULAS)
    if left:
        raise Stop(f"Build has not calculated {len(left)} series yet: after the next download")
    return [("PostgreSQL", ask(db, "SHOW server_version")[0][0]), ("The prices of M-3, by their receipt", f"8 of 8 objects, installation {r['installation']}"), ("Series calculated by Build, up to date", f"{len(P.market.files())} of 58")]


def put(db):
    """The approved text, with the mark and the receipt inside of its one COMMIT."""
    text = (WEB / "indicators.sql").read_text(encoding="utf-8").rstrip()
    if text.count("\nBEGIN;\n") != 1 or not text.endswith("\nCOMMIT;") or text.count("COMMIT") != 1:
        raise Stop("indicators.sql does not begin and end as it should")
    number = mine.receipt()["installation"]
    ask(db, "BEGIN")
    if found(db):
        raise Stop("the function appeared meanwhile, and it is not of this installation")
    ask(db, text.replace("\nBEGIN;\n", "\n")[:-len("COMMIT;")])
    ask(db, f"COMMENT ON FUNCTION {SIGN} IS %s", mark(number))
    mine.receipt(state="committing", objects={f"function {SIGN}": found(db)})
    ask(db, "COMMIT")
    mine.receipt(state="in the database, not verified")


def prices():
    """What the functions of M-3 answer to sultan_web: the 58 last prices, the coverage whole and a page of three series. Without what depends on the hour."""
    db = P.as_web()
    try:
        return hashlib.sha256(repr([ask(db, q) for q in ("SELECT pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, pending, disputed FROM web.prices() ORDER BY 1, 3", "SELECT * FROM web.price_coverage() ORDER BY 1, 2, 3, 4, 5",
                                                         *(f"SELECT * FROM web.price_candles('{p}', '{tf}', NULL, 1000)" for p, tf in (("BTCUSDT", "4h"), ("XMRUSDT", "1d"), ("TAOUSDT", "4h"))))]).encode()).hexdigest()
    finally:
        db.close()


def same_for_the_web(admin):
    """The key of the web leads to the same running server and database as this connection."""
    q, db = "SELECT pg_postmaster_start_time(), (SELECT oid FROM pg_database WHERE datname = current_database()), current_user::text", P.as_web()
    try:
        a, b = ask(admin, q)[0], ask(db, q)[0]
    finally:
        db.close()
    if a[:2] != b[:2] or b[2] != "sultan_web":
        raise Stop("database.env leads to another server, database or user")


def whole(read, what, names, marked, sign):
    """A receipt that can be believed: of an installation that ended and was verified, with exactly these objects, each one with its number, and the mark of that installation on those that carry one."""
    try:
        r = read()
        good = (r["state"] == "installed and verified" and isinstance(r["installation"], str) and bool(r["installation"]) and len(r["server"]) == 3 and set(r["objects"]) == set(names)
                and all(len(v) == 2 and isinstance(v[0], str) and v[0].isdigit() and v[1] == (sign(r["installation"]) if k in marked else None) for k, v in r["objects"].items()))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):      # it is not there, or is not a receipt
        good = False
    if not good:
        raise Stop(f"the receipt of {what} is not there, or is not whole, or is of an installation that did not end verified. Nothing was verified")
    return r


def owned(db):
    """This is the place of the two receipts, the two are whole, and what is there is, one by one, what they say. Before looking at anything else."""
    r, m3 = whole(mine.receipt, "the function", [f"function {SIGN}"], [f"function {SIGN}"], mark), whole(P.receipt, "the prices, M-3", EIGHT, EIGHT[:3], P.mark)
    mine.same_place(db)
    P.same_place(db)
    if not found(db) or found(db) != r["objects"][f"function {SIGN}"]:
        raise Stop("the function is not there, or is not of this installation. Nothing was verified")
    there = P.objects(db)
    there.pop(f"function {SIGN}", None)
    if there != m3["objects"]:
        raise Stop("the prices that are there are not, all eight and only they, those of the receipt of M-3. Nothing was verified")


def check():
    """verify by itself. It only reads, and the server sees to it."""
    db = P.administrator()
    try:
        ask(db, "SET default_transaction_read_only = on")
        ask(db, "SET statement_timeout = '60s'")
        owned(db)
        P.quiet(db)
        for a, b in verify(db):
            say(f"OK  {a}: {b}")
    finally:
        db.close()


def verify(admin):
    """As sultan_web and with its key: the measures of the 58 series whole against the table of Build, and calculated again. And what it cannot do. [(what, what was found)], or it stops."""
    made = ask(admin, "SELECT p.proowner::regrole::text, p.prosecdef, p.provolatile::text, p.proconfig, p.prosrc, p.proretset, (SELECT array_agg(concat(x.grantee::regrole, ' ', x.privilege_type, ' ', x.is_grantable) ORDER BY x.grantee::regrole::text) FROM aclexplode(p.proacl) x) FROM pg_proc p WHERE p.oid = to_regprocedure(%s)", SIGN)
    if not made:
        raise Stop("the function is not there")
    owner, definer, volatile, config, source, _, allowed = made[0]
    if (owner, definer, volatile, config, allowed) != ("sultan_web_owner", True, "s", ["search_path=pg_catalog, pg_temp", "jit=off"], ["sultan_web EXECUTE f", "sultan_web_owner EXECUTE f"]) or source not in (WEB / "indicators.sql").read_text(encoding="utf-8"):
        raise Stop("the function is not the approved one, or somebody else can execute it")
    same_for_the_web(admin)
    db, candles, values, slow, far = P.as_web(), 0, 0, 0.0, 0.0
    try:
        for pair, mkt, tf, _ in P.market.files():
            got, edge, more = [], None, True
            while more:
                t = time.monotonic()
                page = ask(db, "SELECT * FROM web.price_indicators(%s, %s, %s, 1000)", pair, tf, edge)
                slow = max(slow, time.monotonic() - t)
                if not page:
                    raise Stop(f"{pair} {tf}: no candles")
                got, edge, more = page + got, page[0][3], page[0][4]
            table = ask(admin, f"SELECT c.open_time, c.open::float8, c.high::float8, c.low::float8, c.close::float8, c.volume_base::float8, i.formulas, {', '.join('i.' + n for n in NAMES)} FROM market.candles c "
                               "LEFT JOIN market.indicators_final i ON (i.pair, i.market, i.timeframe, i.open_time) = (c.pair, c.market, c.timeframe, c.open_time) AND c.confirmed_at IS NOT NULL AND i.pair = %s AND i.timeframe = %s WHERE (c.pair, c.market, c.timeframe) = (%s, %s, %s) ORDER BY 1", pair, tf, pair, mkt, tf)
            if {r[:3] for r in got} != {(pair, mkt, tf)} or [(r[3], *r[5:]) for r in got] != [(r[0], *r[6:]) for r in table]:
                raise Stop(f"{pair} {tf}: what the web receives is not the table of Build")
            with_ = [r for r in table if r[6] is not None]
            again = indicators.calculate(indicators.pd.DataFrame([r[1:6] for r in with_], columns=["open", "high", "low", "close", "volume"]), tf)[list(NAMES)].to_numpy(dtype=float)
            for r, mine_ in zip(with_, again):
                for n, a, b in zip(NAMES, r[7:], mine_):
                    if (a is None) != (b != b):
                        raise Stop(f"{pair} {tf} {n}: empty in one of the two calculations")
                    if a is not None:
                        size = 100 if n == "rsi_14" else 1 if n == "close_vs_high_52w" else r[4]
                        far, values = max(far, abs(a - b) / size), values + 1
            candles += len(got)
        if far > 1e-9:
            raise Stop("the measures, calculated again from the candles, are others")
        if slow > 1:
            raise Stop(f"a page takes {slow:.1f} seconds, and the web waits for 2")
        refused = ("SELECT 1 FROM market.indicators_final", "SELECT 1 FROM market.indicators", "SELECT 1 FROM market.calculations", "SELECT 1 FROM market.structure_final", "UPDATE market.indicators SET rsi_14 = 1", f"DROP FUNCTION {SIGN}", f"ALTER FUNCTION {SIGN} VOLATILE")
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
    finally:
        db.close()
    return [("Candles whose measures the web received", f"{candles:,}, of 58 series"), ("Values equal to the table of Build, to the last bit", f"{values:,}"), ("The same ones, calculated again from the candles: largest difference", f"{far:.0e}"), ("The slowest page of 1,000", f"{slow:.3f} s"),
            ("Forbidden things tried as sultan_web, all refused for want of permission", len(refused))]


def take_away(db):
    """Only the function of the receipt. First of all the page, so that the web stops asking."""
    mine.same_place(db)
    PAGE.unlink(missing_ok=True)
    r = mine.receipt()
    if r:
        mine.finished(db)
    ask(db, "BEGIN")
    try:
        here = found(db)
        if here and (not r or here != (r.get("objects") or {}).get(f"function {SIGN}")):
            raise Stop("the function that is there is not of this installation, or no receipt says so. It was not taken away")
        if here:
            ask(db, f"DROP FUNCTION {SIGN}")
        ask(db, "COMMIT")
    except errors.DependentObjectsStillExist:
        ask(db, "ROLLBACK")
        raise Stop("something of somebody else depends on the function. It was not taken away") from None
    except BaseException:
        if not db.closed:
            with contextlib.suppress(psycopg2.Error):
                ask(db, "ROLLBACK")
        raise
    if r:
        mine.receipt(state="taken away")
        os.replace(mine.RECEIPT, mine.RECEIPT.with_name(f"indicator_installation_{r['installation']}.json"))      # kept, as evidence
    return bool(here)


def write(path, title, rows):
    """Whole or not at all: the web can be reading it."""
    grid = "\n".join(["| What | Found |", "| --- | --- |", *(f"| {a} | {b} |" for a, b in rows)])
    half = path.with_suffix(".half")
    half.write_text(f"""{title}

Generated by `install_indicators.py` on {P.now():%Y-%m-%d %H:%M:%S} Costa Rica, on his Mac. `indicators.sql`, SHA-256: `{sha(WEB / 'indicators.sql')}`. No key is written here, and no signal was looked at.

{grid}
""", encoding="utf-8")
    os.replace(half, path)


def recover(why, kept):
    """After any fault: a new connection, and only what it sees is believed. `kept`: what there was before."""
    for n in (signal.SIGALRM, signal.SIGHUP, signal.SIGTERM, signal.SIGINT):
        signal.signal(n, signal.SIG_IGN)
    with contextlib.suppress(OSError):
        PAGE.unlink(missing_ok=True)
    db = None
    try:
        for i in range(P.TRIES):
            try:
                db = P.administrator()
                break
            except (psycopg2.Error, Stop):
                time.sleep(P.PAUSE if i < P.TRIES - 1 else 0)
        if db is None:
            raise psycopg2.OperationalError
        was = take_away(db)
        same = (schema_web(db), set(ask(db, P.GRANTS))) == kept
        write(LAST, "# The technical measures: **NOT INSTALLED**", [("Why", why), ("Looked at again, with a new connection", "the function was there, and was taken away" if was else "the function was not there"), ("The prices of M-3 and the permissions", "those of before" if same else "**LOOK AT IT: they are not those of before**")])
        return f"{why}. It was taken away again{'' if same else ', and SOMETHING IS NOT AS BEFORE'}"
    except Stop as e:
        write(LAST, "# The technical measures: **STOPPED HALFWAY**", [("Why", why), ("It was not taken away, because", str(e)), ("What to do", AGAIN)])
        return f"{why}. SOMETHING IS LEFT: {e}. {AGAIN}"
    except psycopg2.Error:
        write(LAST, "# The technical measures: **STOPPED HALFWAY, NOT KNOWN**", [("Why", why), ("PostgreSQL", "does not answer: it is not known whether something was left"), ("Receipt", f"kept, {mine.receipt()['state']}"), ("What to do", AGAIN)])
        return f"{why}. PostgreSQL does not answer, and something may be left. {AGAIN}"
    finally:
        if db is not None:
            db.close()
        signal.signal(signal.SIGINT, signal.default_int_handler)


def install():
    if mine.receipt():
        raise Stop(f"there is a receipt of another installation: {mine.receipt()['state']}. To begin again, first ROLLBACK_INDICATORS.command")
    db = P.administrator()
    try:
        say("1 de 3. Mirando el servidor, los precios y los indicadores...")
        P.quiet(db)
        rows = before(db)
        data, kept, told = P.picture(db), (schema_web(db), set(ask(db, P.GRANTS))), prices()
        number = secrets.token_hex(8)
        say("2 de 3. Instalando la funcion...")
        try:
            mine.receipt(installation=number, state="preparing", server=P.identity(db), objects={}, began=f"{P.now():%Y-%m-%d %H:%M:%S}")
            ask(db, f"SET application_name = 'sultan_prices_{number}'")      # the name that finished() looks for
            ask(db, "SET statement_timeout = '60s'")
            put(db)
            say("3 de 3. Verificando las 58 series como las vera la Web...")
            rows += verify(db)
            if P.picture(db) != data:
                raise Stop("something of market changed")
            if prices() != told:
                raise Stop("the functions of M-3 do not answer the same")
            web, grants = schema_web(db), set(ask(db, P.GRANTS))
            if grants != kept[1] or kept[0] - web or {x[0] for x in web - kept[0]} != {SIGN}:
                raise Stop("something else changed in the schema web, or in the permissions")
            rows += [("`market`, before and after", f"the same: {len(data[0])} tables"), ("The five functions, the schema, the two roles and the permissions of M-3, before and after", "the same"), ("What the functions of M-3 answer to the web, before and after", "the same: 58 last prices, the coverage, and 3 pages of candles"), ("Permissions added in `market`", 0), ("Receipt", f"installation {number}: 1 function")]
            mine.receipt(state="installed and verified")
            write(LAST, "# The technical measures: installed and verified", rows)
            write(PAGE, TITLE, rows)                                       # the last thing of all: the web begins to ask
        except BaseException as e:
            why = str(e) if isinstance(e, Stop) else f"{type(e).__name__} {getattr(e, 'pgcode', '') or ''}".strip()
            with contextlib.suppress(psycopg2.Error):
                db.close()
            raise Stop(recover(why, kept)) from None
    finally:
        db.close()
    for a, b in rows:
        say(f"OK  {a}: {b}")


def rollback():
    db = P.administrator()
    try:
        if not found(db) and not mine.receipt():
            PAGE.unlink(missing_ok=True)
            raise Stop("there is nothing to take away")
        mine.same_place(db)
        P.quiet(db)
        was = take_away(db)
        write(LAST, "# The technical measures: taken away", [("The function", "taken away now" if was else "was not there"), ("The prices of M-3", f"{len(P.ours(db))} of 8 objects, by their receipt")])
    finally:
        db.close()


def main(args):
    try:
        if args == ["install"]:
            authorized()
            with P.hold():
                install()
        elif args == ["verify"]:
            with P.hold():
                check()
        elif args == ["rollback"]:
            with P.hold():
                rollback()
        else:
            print(__doc__)
            return 2
    except Stop as e:
        say("STOP:", e)
        return 1
    except psycopg2.Error as e:
        say(f"STOP: PostgreSQL does not answer, or stopped answering ({type(e).__name__}). " + (AGAIN if mine.receipt() else "Nothing had been begun"))
        return 1
    say("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
