"""poetry run python -B "V2/99 History/MARKET_DATA/reconcile.py"      on the owner's Mac. It only reads: the session cannot write in the database. No network.

PostgreSQL against the files of the download, candle by candle and digit by digit, and against what Binance answered on 2027-01-01 (BINANCE_LIVE.json).
It writes POSTGRES_RECONCILIATION.md. It looks at no signal. It says no key nor address. It also says what has to be known before the prices are opened to the web.
"""
import csv
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "V2/02 Data Platform/market"))
import load_market as market  # noqa: E402

UTC, CR = timezone.utc, timezone(timedelta(hours=-6))
STEP = {"4h": timedelta(hours=4), "1d": timedelta(days=1)}
FIELDS = ("open", "high", "low", "close", "volume_base", "volume_usdt", "trades")


def ask(q, sql, *args):
    q.execute(sql, args or None)
    return q.fetchall()


def main():
    live = json.loads((HERE / "BINANCE_LIVE.json").read_text())
    now, db = datetime.now(UTC), market.connect()
    db.set_session(isolation_level="REPEATABLE READ", readonly=True)
    table, total = [], dict(stored=0, equal=0, different=0, only_files=0, only_database=0, pending=0, disputed=0, missing=0, live=0)
    try:
        with db.cursor() as q:
            if ask(q, "SELECT count(*) FROM market.runs WHERE status = 'running'")[0][0]:
                print("STOP: a download is working. Repeat it in three minutes. Nothing was changed.")
                return 1
            unique = ask(q, "SELECT count(*) FROM pg_constraint WHERE conrelid = 'market.candles'::regclass AND contype = 'p' AND pg_get_constraintdef(oid) = 'PRIMARY KEY (pair, market, timeframe, open_time)'")[0][0] == 1
            for pair, mkt, tf, path in market.files():
                rows = ask(q, f"SELECT to_char(open_time AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI'), {', '.join(f'{f}::text' for f in FIELDS)}, confirmed_at IS NOT NULL, disputed_at IS NOT NULL FROM market.candles "
                              "WHERE (pair, market, timeframe) = (%s, %s, %s) ORDER BY open_time", pair, mkt, tf)
                stored = {r[0]: r[1:8] for r in rows}
                with open(path, newline="") as f:
                    files = {r[0]: tuple(r[1:]) for r in list(csv.reader(f))[1:]}
                both = stored.keys() & files.keys()
                equal, times = sum(stored[t] == files[t] for t in both), [datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=UTC) for t in stored]
                until = [",".join((t, *stored[t])) for t in stored if t <= live["until"][tf]]
                same_live = f"{len(until)}:{hashlib.sha256(chr(10).join(until).encode()).hexdigest()[:24]}" == live["series"][f"{pair}_{tf}"]
                missing = (max(times) - min(times)) // STEP[tf] + 1 - len(times) if times else 0
                pending, disputed = sum(not r[8] for r in rows), sum(r[9] and not r[8] for r in rows)
                behind = (now - max(times)) // STEP[tf] - 1 if times else None
                for k, v in dict(stored=len(rows), equal=equal, different=len(both) - equal, only_files=len(files.keys() - both), only_database=len(stored.keys() - both), pending=pending, disputed=disputed, missing=missing, live=same_live).items():
                    total[k] += v
                unique &= len(stored) == len(rows)
                table.append([pair, mkt, tf, len(rows), equal, len(both) - equal, len(files.keys() - both), len(stored.keys() - both), missing, pending, disputed, f"{max(times):%Y-%m-%d %H:%M}" if times else "—", behind, "yes" if same_live else "**NO**"])
            others = ask(q, "SELECT count(*) FROM market.candles c WHERE NOT EXISTS (SELECT 1 FROM market.assets a WHERE (a.pair, a.market) = (c.pair, c.market) AND a.active)")[0][0]
            runs = ask(q, "SELECT run_id, started_at, finished_at, status, candles_read, candles_new, candles_changed FROM market.runs WHERE job = 'update' ORDER BY run_id DESC LIMIT 12")
            facts = ask(q, """SELECT current_setting('server_version'), r.rolsuper, r.rolcreaterole, to_regnamespace('web') IS NOT NULL, to_regrole('sultan_web') IS NOT NULL, to_regrole('sultan_web_owner') IS NOT NULL,
                              (SELECT count(*) FROM pg_class c WHERE c.relnamespace = 'public'::regnamespace AND c.relkind IN ('r', 'v', 'm') AND EXISTS (SELECT 1 FROM aclexplode(c.relacl) x WHERE x.grantee = 0)),
                              has_schema_privilege('public', 'public', 'CREATE') FROM pg_roles r WHERE r.rolname = current_user""")[0]
    finally:
        db.rollback()
        db.close()
    good = (len(table), total["live"], total["different"], total["only_files"], total["only_database"], others) == (58, 58, 0, 0, 0, 0) and unique and total["equal"] == total["stored"]
    grid = lambda head, rows: "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows)])  # noqa: E731
    at = lambda t: f"{t.astimezone(CR):%Y-%m-%d %H:%M:%S}" if t else "—"  # noqa: E731
    yes = lambda x: "yes" if x else "no"  # noqa: E731
    (HERE / "POSTGRES_RECONCILIATION.md").write_text(f"""# PostgreSQL against the files and against Binance: {"OK" if good else "**DIFFERENT**"}

Generated by `reconcile.py`, read-only, on {at(now)} Costa Rica. Every figure compared as text, digit by digit. No signal was looked at.

{grid(["", ""], [["Series", len(table)], ["Candles in PostgreSQL", f"{total['stored']:,}"], ["Equal to the files, in the seven figures", f"{total['equal']:,}"], ["Different", total["different"]], ["Only in the files / only in PostgreSQL", f"{total['only_files']} / {total['only_database']}"],
    ["Repeated candles possible", "no: the key forbids them" if unique else "**YES**"], ["Candles of assets that are not in the list", others], ["Waiting for a second read / disputed", f"{total['pending']} / {total['disputed']}"], ["Missing between the first and the last", total["missing"]],
    ["Series equal to what Binance answered on 2027-01-01, whole", f"{total['live']} of 58"]])}

## Before the prices are opened to the web

{grid(["", ""], [["PostgreSQL", facts[0]], ["The user of the job is superuser / can make roles", f"{yes(facts[1])} / {yes(facts[2])}"], ["Schema `web`, `sultan_web`, `sultan_web_owner` are there already", f"{yes(facts[3])}, {yes(facts[4])}, {yes(facts[5])}"],
    ["Tables and views of `public` open to everybody", facts[6]], ["Everybody can create in `public`", yes(facts[7])]])}

## The last downloads

{grid(["Run", "Started", "Ended", "Result", "Read", "New", "Corrected"], [[r[0], at(r[1]), at(r[2]), r[3], f"{r[4]:,}", r[5], r[6]] for r in runs])}

## Each series

{grid(["Pair", "Market", "Timeframe", "Stored", "Equal", "Different", "Only files", "Only database", "Missing", "Pending", "Disputed", "Last, UTC", "Behind", "As Binance"], table)}
""", encoding="utf-8")
    print(f"{total['equal']:,} of {total['stored']:,} candles equal to the files. {total['live']} of 58 series equal to Binance. {total['different']} different.")
    print("RESULT:", "OK" if good else "DIFFERENT: see POSTGRES_RECONCILIATION.md")
    return int(not good)


if __name__ == "__main__":
    sys.exit(main())
