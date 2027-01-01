"""The technical measures of the demonstration: INVENTED candles, measured by the code of Build on a disposable PostgreSQL, and read through indicators.sql.

  python3 -B make_technical.py --url http://127.0.0.1:3001      writes ../src/server/demo/data/technical/*.json.gz

The invented candles are those that the page already has, asked for to it, and are not touched. Only the measures of the last ones are kept: a year and a bit of 4h, and about three of 1D.
"""
import gzip
import json
import shutil
import sys
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "src/server/demo/data/technical"
sys.path.insert(0, str(HERE.parents[1] / "database"))
import disposable as d  # noqa: E402

NAMES = ["sma_20", "sma_50", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14", "close_vs_high_52w"]
KEEP = {"4h": 2400, "1d": 1000}


def main():
    url = sys.argv[sys.argv.index("--url") + 1]

    def get(what):
        with urllib.request.urlopen(f"{url}/api/v1/{what}&view=demo") as r:
            return json.load(r)["data"]
    with d.server() as connect, tempfile.TemporaryDirectory() as folder:
        engine = d.Engine(d.engine_copy(folder, False))
        connect().cursor().execute("CREATE DATABASE demo")
        db = connect("demo", autocommit=False)
        engine.market.create(db)
        q = db.cursor()
        q.execute("INSERT INTO market.runs (job, status, started_at, finished_at) VALUES ('update', 'ok', now(), now()) RETURNING run_id")
        run, states = q.fetchone()[0], {}
        for pair, market in engine.assets:
            q.execute("INSERT INTO market.assets (pair, market) VALUES (%s, %s) ON CONFLICT DO NOTHING", (pair, market))
            for tf in ("4h", "1d"):
                before, rows = "", []
                while True:
                    p = get(f"candles?pair={pair}&timeframe={tf}{before}")
                    rows = [(datetime.fromtimestamp(t, d.UTC), *map(str, x), s) for t, *x, s in zip(p["t"], p["o"], p["h"], p["l"], p["c"], p["base"], p["usdt"], p["trades"], p["state"])] + rows
                    if not p["earlier"]:
                        break
                    before = f"&before={p['t'][0]}"
                q.copy_expert("COPY market.candles (pair, market, timeframe, open_time, open, high, low, close, volume_base, volume_usdt, trades, run_id, saved_at, confirmed_at) FROM STDIN",
                              engine.market.Lines("\t".join((pair, market, tf, r[0].isoformat(), *r[1:8], str(run), "2027-01-01T00:00:00Z", "2027-01-01T00:00:00Z" if r[8] == "c" else "\\N")) + "\n" for r in rows))
        db.commit()
        db.autocommit = True
        q.execute("VACUUM ANALYZE")
        db.autocommit = False
        print(engine.indicators.update(db), "rows measured by the code of Build")
        db.commit()
        db.autocommit = True
        for n in ("roles.sql", "prices.sql", "indicators.sql"):
            q.execute((d.HERE / n).read_text(encoding="utf-8"))
        q.execute("VACUUM ANALYZE")
        w = connect("demo", "sultan_web").cursor()
        shutil.rmtree(OUT, ignore_errors=True)
        OUT.mkdir(parents=True)
        for pair, _ in engine.assets:
            out = {}
            for tf, keep in KEEP.items():
                got, before = [], None
                while len(got) < keep:
                    w.execute(f"SELECT open_time, earlier, {', '.join(NAMES)} FROM web.price_indicators(%s, %s, %s, 1000)", (pair, tf, before))
                    page = w.fetchall()
                    got = page + got
                    if not page[0][1]:
                        break
                    before = page[0][0]
                got = got[-keep:]
                out[tf] = {"from": int(got[0][0].timestamp()), "v": {n: [None if r[i + 2] is None else float(f"{r[i + 2]:.8g}") for r in got] for i, n in enumerate(NAMES)}}
            (OUT / f"{pair}.json.gz").write_bytes(gzip.compress(json.dumps(out, separators=(",", ":")).encode(), 9, mtime=0))
    print(round(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
