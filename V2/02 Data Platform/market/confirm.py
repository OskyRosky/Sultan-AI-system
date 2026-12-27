"""Shared market data: the second read that makes a candle final."""
import time
from concurrent.futures import ThreadPoolExecutor

import load_market as market

source = market.source
c, net = source.c, source.net
WAIT = 60                                               # seconds between saving a candle and reading it again
FIELDS = ("open", "high", "low", "close", "base", "quote", "trades")


def pages(db):
    """Fixed ranges, at most one request each, that hold every candle read only once."""
    with db, db.cursor() as q:
        q.execute("SELECT pair, market, timeframe, extract(epoch FROM min(open_time))::bigint * 1000, extract(epoch FROM max(open_time))::bigint * 1000, "
                  "extract(epoch FROM max(saved_at) - clock_timestamp())::float8 "
                  "FROM market.candles WHERE confirmed_at IS NULL GROUP BY 1, 2, 3 ORDER BY 1, 2, 3")
        found = q.fetchall()
    out = []
    for pair, mkt, tf, first, last, _ in found:
        size = source.PAGE * c.STEP[tf]
        out += [(pair, mkt, tf, start, min(start + size - c.STEP[tf], last)) for start in range(first, last + 1, size)]
    return out, max((f[-1] for f in found), default=0) + WAIT


def read(page):
    pair, mkt, tf, start, stop = page
    name = f"confirm-{start}-{time.time_ns()}"
    state, rows = source.klines(pair, mkt, tf, name, startTime=start, endTime=stop, limit=source.PAGE)
    return page, c.RAW / "rest" / mkt / pair / tf / f"{name}.json", state, dict(rows)


def confirm(db):
    """Returns (candles made final, problems). A candle that differs stays unconfirmed, and its stored
    page is set aside so that the next run downloads it again and records the correction."""
    todo, wait = pages(db)
    if not todo:
        return 0, []
    time.sleep(max(0, wait))
    count, problems = 0, []
    with ThreadPoolExecutor(6) as pool:
        for (pair, mkt, tf, start, stop), path, state, second in pool.map(read, todo):
            if state not in ("ok", "empty"):
                problems.append(f"{pair} {tf}: second read {state}")
                continue
            where = "pair = %s AND market = %s AND timeframe = %s AND open_time BETWEEN to_timestamp(%s) AND to_timestamp(%s)"
            key = (pair, mkt, tf, start // 1000, stop // 1000)
            with db, db.cursor() as q:
                q.execute(f"SELECT extract(epoch FROM open_time)::bigint * 1000, {', '.join(market.VALUES)} FROM market.candles WHERE {where}", key)
                differ = [t for t, *v in q.fetchall() if t not in second or v != [second[t][k] for k in FIELDS]]
                q.execute(f"UPDATE market.candles SET confirmed_at = clock_timestamp(), disputed_at = NULL, first_confirmed_at = COALESCE(first_confirmed_at, clock_timestamp()) "
                          f"WHERE {where} AND confirmed_at IS NULL AND NOT extract(epoch FROM open_time)::bigint * 1000 = ANY(%s::bigint[])", (*key, differ))
                count += q.rowcount
                q.execute(f"UPDATE market.candles SET disputed_at = clock_timestamp() WHERE {where} AND confirmed_at IS NULL "
                          "AND extract(epoch FROM open_time)::bigint * 1000 = ANY(%s::bigint[])", (*key, differ))
            if differ:
                problems.append(f"{pair} {tf}: {len(differ)} candles changed between two reads, first {c.utc(min(differ))}")
                for stored in path.parent.glob("[0-9]*-*.json"):
                    a, b = map(int, stored.stem.split("-"))
                    if any(a <= t <= b for t in differ):
                        net.set_aside(stored.relative_to(c.RAW).as_posix(), "a second read gave other values")
            else:                                       # it repeats what is stored; the manifest keeps its fingerprint
                path.unlink(missing_ok=True)
                path.with_name(path.name + ".headers").unlink(missing_ok=True)
    return count, problems
