"""Shared market data: put the collected candles into PostgreSQL, schema `market`.

  poetry run python "V2/02 Data Platform/market/load_market.py"

Reads data/curated/v2_candles/*.csv and writes only to schema `market` of the database that V1
already uses. The connection comes from V1's ignored .env; no password is printed or stored.
It can be repeated: equal candles are left alone, and a corrected one keeps its old values in
market.candle_changes. Either every candle of the run is saved, or none. At the end every row is read back
and compared with the files.
"""
import csv
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import psycopg2

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "candles"))
import collect_candles as source  # noqa: E402  the owner's asset list and the CSV columns

CSV = source.CURATED
ENV = REPO / "V1" / "02 Data Platform" / ".env"
LOCK = 20261227                                         # one writer at a time
VALUES = ("open", "high", "low", "close", "volume_base", "volume_usdt", "trades")
KEY = ("pair", "market", "timeframe", "open_time")


def connect():
    from dotenv import load_dotenv
    load_dotenv(ENV)
    return psycopg2.connect(host=os.getenv("POSTGRES_HOST", "localhost"), port=os.getenv("POSTGRES_PORT", "5432"),
                            dbname=os.getenv("POSTGRES_DB", "sultan_ai"), user=os.getenv("POSTGRES_USER", "sultan_user"),
                            password=os.getenv("POSTGRES_PASSWORD", ""), sslmode=os.getenv("POSTGRES_SSLMODE", "prefer"),
                            connect_timeout=5)


def create(db):
    """Create what is missing. A role that may not create schemas gets the exact command to fix it."""
    with db, db.cursor() as q:
        q.execute("SELECT to_regnamespace('market') IS NOT NULL OR has_database_privilege(current_database(), 'CREATE'), "
                  "current_database(), current_user")
        allowed, database, user = q.fetchone()
        if not allowed:
            sys.exit(f"STOP: {user} may not create a schema in {database}. Nothing was changed. Run this once and repeat:\n"
                     f'  psql -d {database} -c "GRANT CREATE ON DATABASE {database} TO {user}"')
        q.execute((HERE / "schema.sql").read_text())


def files():
    """(pair, market, timeframe, path) of the owner's list."""
    out = [(p, m, tf, CSV / f"{p}_{tf}.csv") for p, m in source.ASSETS for tf in ("4h", "1d")]
    missing = [path.name for *_, path in out if not path.is_file()]
    if missing:
        sys.exit(f"STOP: files not found: {', '.join(missing)}. Run collect_candles.py first.")
    return out


def rows(path):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != source.COLUMNS:
            raise ValueError(f"{path.name}: unexpected columns")
        for r in reader:
            yield (datetime.strptime(r["open_time_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc),
                   *(Decimal(r[k]) for k in VALUES[:-1]), int(r["trades"]))


class Lines:
    """Rows as a text stream for COPY."""
    def __init__(self, lines):
        self.lines, self.rest = iter(lines), ""

    def read(self, size=-1):
        while size < 0 or len(self.rest) < size:
            line = next(self.lines, None)
            if line is None:
                break
            self.rest += line
        out, self.rest = (self.rest, "") if size < 0 else (self.rest[:size], self.rest[size:])
        return out


def save(db, run_id, batches):
    """Write candles in the caller's transaction. Returns (read, new, changed)."""
    columns = ", ".join(KEY + VALUES)
    same = " AND ".join(f"c.{k} = i.{k}" for k in KEY)
    differ = f"({', '.join('c.' + v for v in VALUES)}) IS DISTINCT FROM ({', '.join('i.' + v for v in VALUES)})"
    with db.cursor() as q:
        q.execute("CREATE TEMP TABLE incoming (LIKE market.candles) ON COMMIT DROP")
        q.execute("ALTER TABLE incoming ALTER run_id DROP NOT NULL, ALTER saved_at DROP NOT NULL")
        lines = ("\t".join((pair, market, tf, t.isoformat(), *map(str, v))) + "\n"
                 for pair, market, tf, batch in batches for t, *v in batch)
        q.copy_expert(f"COPY incoming ({columns}) FROM STDIN", Lines(lines))
        read = q.rowcount
        q.execute(f"INSERT INTO market.candle_changes ({columns}, run_id, saved_at, replaced_by) "
                  f"SELECT {', '.join('c.' + k for k in KEY + VALUES)}, c.run_id, c.saved_at, %s "
                  f"FROM market.candles c JOIN incoming i ON {same} WHERE {differ}", (run_id,))
        q.execute(f"UPDATE market.candles c SET {', '.join(f'{v} = i.{v}' for v in VALUES)}, run_id = %s, saved_at = now(), confirmed_at = NULL, disputed_at = NULL "
                  f"FROM incoming i WHERE {same} AND {differ}", (run_id,))
        changed = q.rowcount
        q.execute(f"INSERT INTO market.candles ({columns}, run_id) SELECT {columns}, %s FROM incoming "
                  "ON CONFLICT DO NOTHING", (run_id,))
        return read, q.rowcount, changed


def load(db, job="load files", with_id=False):
    with db, db.cursor() as q:
        q.execute("SELECT pg_try_advisory_lock(%s)", (LOCK,))
        if not q.fetchone()[0]:
            sys.exit("STOP: another load is running. Nothing was changed.")
        # The lock is ours, so a run still marked as running was cut short.
        q.execute("UPDATE market.runs SET status = 'failed', finished_at = now(), message = 'interrupted' WHERE status = 'running'")
        q.execute("INSERT INTO market.runs (job) VALUES (%s) RETURNING run_id", (job,))
        run_id = q.fetchone()[0]
    try:
        with db, db.cursor() as q:
            q.execute("UPDATE market.assets SET active = FALSE")
            q.executemany("INSERT INTO market.assets (pair, market) VALUES (%s, %s) "
                          "ON CONFLICT (pair, market) DO UPDATE SET active = TRUE", source.ASSETS)
            counts = save(db, run_id, ((p, m, tf, rows(path)) for p, m, tf, path in files()))
            q.execute("UPDATE market.runs SET status = 'ok', finished_at = now(), candles_read = %s, candles_new = %s, "
                      "candles_changed = %s WHERE run_id = %s", (*counts, run_id))
        return (run_id, *counts) if with_id else counts
    except BaseException as e:
        with db, db.cursor() as q:
            q.execute("UPDATE market.runs SET status = 'failed', finished_at = now(), message = %s WHERE run_id = %s",
                      (f"{type(e).__name__}: {e}"[:500], run_id))
        raise
    finally:
        with db, db.cursor() as q:
            q.execute("SELECT pg_advisory_unlock(%s)", (LOCK,))


def verify(db):
    """Read every candle back and compare it with its file. Returns (candles equal, differences)."""
    equal, wrong = 0, []
    for pair, market, tf, path in files():
        with db, db.cursor() as q:
            q.execute(f"SELECT open_time, {', '.join(VALUES)} FROM market.candles "
                      "WHERE pair = %s AND market = %s AND timeframe = %s", (pair, market, tf))
            stored = {r[0]: r[1:] for r in q.fetchall()}
        expected = {t: tuple(v) for t, *v in rows(path)}
        good = sum(stored.get(t) == v for t, v in expected.items())
        equal += good
        if good != len(expected) or len(stored) != len(expected):
            wrong.append(f"{pair} {tf}: {good} of {len(expected)} equal, {len(stored)} stored")
    return equal, wrong


def main():
    db = connect()
    create(db)
    read, new, changed = load(db)
    print(f"Saved. {read} candles read, {new} new, {changed} corrected.")
    equal, wrong = verify(db)
    for w in wrong:
        print("DIFFERENT:", w)
    with db, db.cursor() as q:
        q.execute("SELECT count(DISTINCT (pair, market)), sum(candles), bool_and(candles > 0) FROM market.coverage")
        assets, total, complete = q.fetchone()
        q.execute("SELECT current_database(), pg_size_pretty(pg_total_relation_size('market.candles'))")
        database, size = q.fetchone()
    print(f"Database {database}, schema market: {assets} assets, {total} candles, {size}. {equal} equal to the files.")
    ok = complete and not wrong and equal == total
    print("RESULT: OK" if ok else "RESULT: CHECK THE LINES ABOVE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
