"""The invented values of the designs: a disposable server, the invented market of the tests, and the answers of the functions of the web, asked as sultan_web.

  python3 -B make_data.py      writes data.json, beside this file. Never real data: see ../database/disposable.py
"""
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "database"))
import disposable as d  # noqa: E402
import test_web as t  # noqa: E402


def main():
    with d.server() as connect, tempfile.TemporaryDirectory() as folder:
        t.prepare(connect, folder, False)
        q = connect("ready_now", "sultan_web").cursor()

        def rows(sql):
            q.execute(f"SELECT * FROM {sql}")
            names = [c.name for c in q.description]
            return [dict(zip(names, (x.isoformat().replace("+00:00", "Z") if isinstance(x, datetime) else x for x in r))) for r in q.fetchall()]
        out = dict(invented=True, status=rows("web.status()")[0], market=rows("web.market()"), signals=rows("web.signals()"),
                   candles={tf: rows(f"web.candles('BTCUSDT', '{tf}', NULL, 90)") for tf in ("4h", "1d")})
    (HERE / "data.json").write_text(json.dumps(out, indent=0), encoding="utf-8")
    print(len(out["market"]), "series,", len(out["signals"]), "signals")


if __name__ == "__main__":
    main()
