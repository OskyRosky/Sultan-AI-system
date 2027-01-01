"""The synthetic market of the demonstration view: INVENTED prices, calculated by a copy of the engine of Build on a disposable PostgreSQL.

  python3 -B make_demo.py      writes ../src/server/demo/data/*.json and ../src/server/demo/data/prices/*.json.gz

Nothing real is read. The rule and the engine are those of Build and are not changed: only the prices are invented. The answers are asked
as sultan_web, through the functions of ../../database/web.sql. The invented database has an invented opening, so that past signals can be drawn.
"""
import gzip
import json
import random
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "src/server/demo/data"
sys.path.insert(0, str(HERE.parents[1] / "database"))
import disposable as d  # noqa: E402
import test_web as t  # noqa: E402

KEEP = {"4h": 1100, "1d": 600}
CODE = {"confirmed": "c", "pending": "p", "disputed": "d"}


def prices(q, pair):
    """Every candle of one asset, as `web.price_candles` of Build gives it, page by page: the figures are text, digit by digit."""
    out = {}
    for tf in ("4h", "1d"):
        got, before = [], None
        while True:
            q.execute("SELECT extract(epoch FROM open_time)::bigint, open, high, low, close, volume_base, volume_usdt, trades, confirmation, volume_mean, earlier FROM web.price_candles(%s, %s, %s, 1000)", (pair, tf, before))
            page = q.fetchall()
            got = page + got
            if not page[0][10]:
                break
            before = datetime.fromtimestamp(page[0][0], d.UTC)
        c = list(zip(*got))
        out[tf] = dict(t=c[0], o=c[1], h=c[2], l=c[3], c=c[4], b=c[5], q=c[6], n=c[7], f="".join(CODE[x] for x in c[8]), m=[short(x) for x in c[9]])
    return out


def iso(x):
    return x.astimezone(d.UTC).isoformat().replace("+00:00", "Z") if isinstance(x, datetime) else x


def short(x):
    return None if x is None else float(f"{x:.6g}")


def runs(rng):
    """The invented history of the daily job, at the hours of the real schedule (Costa Rica). Two of its runs fail."""
    out, day = [], d.AT.replace(hour=0, minute=0)
    for back in range(13, -1, -1):
        for h, m in ((7, 10), (9, 30), (10, 10), (14, 10), (18, 10)):
            at = day - timedelta(days=back + 1) + timedelta(hours=h + 6, minutes=m)
            bad = (back, h) in ((9, 14), (4, 7))
            out.append(dict(at=iso(at), status="failed" if bad else "ok", seconds=rng.randint(4, 9) if bad else rng.randint(38, 96)))
    return [r for r in out if r["at"] <= iso(d.AT)]


def evidence(q):
    """What each producer of Build left written about each series. Nothing is concluded here: what a producer does not write is null."""
    q.execute("""
        SELECT a.pair, t.timeframe,
               c.last_saved, c.last_final, c.waiting, c.disputed,
               i.through AS indicators_through, vi.through IS NOT NULL AS indicators_valid,
               s.through AS structure_through, vs.through IS NOT NULL AS structure_valid,
               w.read AS signals_read, w.through AS signals_new_through, n.through AS signals_through
        FROM market.assets a CROSS JOIN (VALUES ('4h'), ('1d')) t(timeframe)
        LEFT JOIN LATERAL (SELECT max(open_time) AS last_saved, max(open_time) FILTER (WHERE confirmed_at IS NOT NULL) AS last_final, count(*) FILTER (WHERE confirmed_at IS NULL) AS waiting,
                                  count(*) FILTER (WHERE confirmed_at IS NULL AND disputed_at IS NOT NULL) AS disputed
                           FROM market.candles k WHERE (k.pair, k.market, k.timeframe) = (a.pair, a.market, t.timeframe)) c ON TRUE
        LEFT JOIN market.calculations i ON (i.pair, i.market, i.timeframe, i.result) = (a.pair, a.market, t.timeframe, 'indicators')
        LEFT JOIN market.calculations s ON (s.pair, s.market, s.timeframe, s.result) = (a.pair, a.market, t.timeframe, 'structure')
        LEFT JOIN market.valid_results vi ON (vi.pair, vi.market, vi.timeframe, vi.result) = (a.pair, a.market, t.timeframe, 'indicators')
        LEFT JOIN market.valid_results vs ON (vs.pair, vs.market, vs.timeframe, vs.result) = (a.pair, a.market, t.timeframe, 'structure')
        LEFT JOIN market.signal_inputs n ON (n.pair, n.market, n.timeframe) = (a.pair, a.market, t.timeframe)
        LEFT JOIN LATERAL (SELECT * FROM market.signal_work x WHERE (x.pair, x.market, x.timeframe) = (a.pair, a.market, t.timeframe) ORDER BY x.run_id DESC LIMIT 1) w ON TRUE
        WHERE a.active ORDER BY 1, 2""")
    names = [c.name for c in q.description]
    out = [{n: iso(x) for n, x in zip(names, r)} for r in q.fetchall()]
    jobs = {}
    for job in ("update", "signals"):
        q.execute("SELECT status, finished_at FROM market.runs WHERE job = %s ORDER BY run_id DESC LIMIT 1", (job,))
        r = q.fetchone()
        jobs[job] = None if r is None else dict(status=r[0], at=iso(r[1]))
    return out, jobs


def main():
    with d.server() as connect, tempfile.TemporaryDirectory() as folder:
        t.prepare(connect, folder, False)
        admin = connect("ready_now").cursor()
        t.records(admin, **t.FEED)
        admin.execute((HERE.parents[1] / "database/prices.sql").read_text(encoding="utf-8"))      # of Build, as it is
        d.set_clock(admin, d.AT)
        q = connect("ready_now", "sultan_web").cursor()

        def rows(sql):
            q.execute(f"SELECT * FROM {sql}")
            names = [c.name for c in q.description]
            return [{n: iso(x) for n, x in zip(names, r)} for r in q.fetchall()]
        market, status = rows("web.market()"), rows("web.status()")[0]
        now = dict(status=rows("web.price_status()")[0], prices=rows("web.prices()"))
        # Two invented cases of the reserve, SOL and ADA: `on_chart` as the function answers it with 2026 closed. The page must not draw them.
        admin.execute("DELETE FROM web.records")
        closed = {(r["pair"], r["timeframe"], r["side"], r["candle"]) for r in rows("web.signals()") if not r["on_chart"] and r["pair"] in ("SOLUSDT", "ADAUSDT")}
        t.records(admin, **t.FEED)
        proof, jobs = evidence(admin)
        d.set_clock(admin, datetime(2027, 1, 5, 12, tzinfo=d.UTC))       # the opening needs that 2026 has ended: only for the signals, and only here
        shutil.rmtree(OUT, ignore_errors=True)
        (OUT / "prices").mkdir(parents=True)
        total = 0
        for pair in sorted({m["pair"] for m in market}):
            asset = dict(pair=pair, series={}, signals=rows(f"web.signals('{pair}', NULL, FALSE)"))
            for r in asset["signals"]:
                r["on_chart"] = r["on_chart"] and (r["pair"], r["timeframe"], r["side"], r["candle"]) not in closed
            for tf in ("4h", "1d"):
                admin.execute("""SELECT c.open_time, c.open::float8, c.high::float8, c.low::float8, c.close::float8, c.volume_base::float8, i.volume_prev_mean_20, s.condition_after, c.confirmed_at IS NOT NULL
                                 FROM market.candles c LEFT JOIN market.indicators_final i USING (pair, market, timeframe, open_time) LEFT JOIN market.structure_final s USING (pair, market, timeframe, open_time)
                                 WHERE c.pair = %s AND c.timeframe = %s ORDER BY c.open_time""", (pair, tf))
                a = admin.fetchall()
                b = a[-KEEP[tf]:]
                asset["series"][tf] = dict(first=iso(a[0][0]), total=len(a), t=[int(r[0].timestamp()) for r in b], o=[short(r[1]) for r in b], h=[short(r[2]) for r in b], l=[short(r[3]) for r in b],
                                           c=[short(r[4]) for r in b], v=[short(r[5]) for r in b], m=[short(r[6]) for r in b], k="".join({"rising": "u", "falling": "d", "ranging": "r", "indeterminate": "i"}.get(r[7], "-") for r in b))
            total += len(asset["signals"])
            (OUT / f"{pair}.json").write_text(json.dumps(asset, separators=(",", ":")), encoding="utf-8")
            (OUT / f"prices/{pair}.json.gz").write_bytes(gzip.compress(json.dumps(prices(q, pair), separators=(",", ":")).encode(), 9, mtime=0))
        (OUT / "prices/now.json").write_text(json.dumps(dict(synthetic=True, **now), indent=1), encoding="utf-8")
        (OUT / "market.json").write_text(json.dumps(dict(synthetic=True, status=status, market=market, runs=runs(random.Random(7)), jobs=jobs, evidence=proof), indent=1), encoding="utf-8")
    print(len(market), "series,", total, "signals,", round(sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
