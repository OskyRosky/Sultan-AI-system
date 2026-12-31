"""The synthetic market of the demonstration view: INVENTED prices, calculated by a copy of the engine of Build on a disposable PostgreSQL.

  python3 -B make_demo.py      writes ../src/server/demo/data/*.json

Nothing real is read. The rule and the engine are those of Build and are not changed: only the prices are invented. The answers are asked
as sultan_web, through the functions of ../../database/web.sql. The invented database has an invented opening, so that past signals can be drawn.
"""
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


def iso(x):
    return x.isoformat().replace("+00:00", "Z") if isinstance(x, datetime) else x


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


def main():
    with d.server() as connect, tempfile.TemporaryDirectory() as folder:
        t.prepare(connect, folder, False)
        admin = connect("ready_now").cursor()
        t.records(admin, **t.FEED)
        q = connect("ready_now", "sultan_web").cursor()

        def rows(sql):
            q.execute(f"SELECT * FROM {sql}")
            names = [c.name for c in q.description]
            return [{n: iso(x) for n, x in zip(names, r)} for r in q.fetchall()]
        market, status = rows("web.market()"), rows("web.status()")[0]
        d.set_clock(admin, datetime(2027, 1, 5, 12, tzinfo=d.UTC))       # the opening needs that 2026 has ended: only for the signals, and only here
        shutil.rmtree(OUT, ignore_errors=True)
        OUT.mkdir(parents=True)
        total = 0
        for pair in sorted({m["pair"] for m in market}):
            asset = dict(pair=pair, series={}, signals=rows(f"web.signals('{pair}', NULL, FALSE)"))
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
        (OUT / "market.json").write_text(json.dumps(dict(synthetic=True, status=status, market=market, runs=runs(random.Random(7))), indent=1), encoding="utf-8")
    print(len(market), "series,", total, "signals,", round(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
