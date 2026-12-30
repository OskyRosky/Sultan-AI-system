"""V2.2 step 4: charts for the owner to compare with TradingView. Criterion 8.

  python3 "V2/02 Data Platform/market/visual_review.py"        needs pandas; reads the CSV files only

Fixed before drawing anything: the six assets, the last candle of the current charts, and the seed that
draws one past reaction per asset and timeframe. A chart ends at the candle being judged: nothing after
it is drawn or written to the file, and earlier reactions are not marked, so the page shows no outcome.
"""
import json
import random
from datetime import timedelta, timezone
from pathlib import Path

import pandas as pd

import indicators
import structure
from load_market import CSV, REPO

ASSETS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "LINKUSDT", "PEPEUSDT")
CURRENT = {"4h": "2026-12-27 12:00", "1d": "2026-12-26 00:00"}
SEED, BARS = 20261227, 130
STEP = {"4h": timedelta(hours=4), "1d": timedelta(days=1)}
OUT = REPO / "V2" / "99 History" / "V2_2_VISUAL_REVIEW.html"


def chart(pair, tf, d, x, i, end, kind):
    a = max(0, end - BARS + 1)
    r = x.iloc[end]
    known = {side: [[int(k - 3 - a), float(v)] for k, v in i[f"pivot_{side}_known"].iloc[:end].dropna().items() if k - 3 >= max(a, end - 120)]
             for side in ("low", "high")}                # known before the judged candle opens
    close = (d.t[end] + STEP[tf]).to_pydatetime().replace(tzinfo=timezone.utc)
    return dict(
        id=f"{pair}-{tf}-{kind}", pair=pair, tf=tf, kind=kind,
        utc=f"{close:%Y-%m-%d %H:%M}", local=f"{close.astimezone(timezone(timedelta(hours=-6))):%Y-%m-%d %H:%M}",
        t=[f"{v:%Y-%m-%d %H:%M}" for v in d.t[a:end + 1]],
        **{k: d[k][a:end + 1].tolist() for k in ("open", "high", "low", "close", "volume")},
        mean=[None if v != v else v for v in i.volume_prev_mean_20[a:end + 1]],
        state=[v or "" for v in x.condition[a:end + 1]],
        level=r.broken_level, since=None if r.broken_since is None else f"{r.broken_since:%Y-%m-%d %H:%M}",
        zones={s: None if r[f"{s}_low"] is None else [r[f"{s}_low"], r[f"{s}_high"], r[f"{s}_pivots"], r[f"{s}_touches"]] for s in structure.SIDES},
        reaction={s: r[f"{s}_reaction"] for s in structure.SIDES}, ratio=float(i.volume_prev_ratio_20[end]), pivots=known)


def main():
    draw, charts = random.Random(SEED), []
    for pair in ASSETS:
        for tf in ("1d", "4h"):
            d = pd.read_csv(CSV / f"{pair}_{tf}.csv").rename(columns={"volume_base": "volume"})
            d["t"] = pd.to_datetime(d.open_time_utc)
            d = d[d.open_time_utc <= CURRENT[tf]].reset_index(drop=True)
            x, i = structure.calculate(d, tf), indicators.calculate(d, tf)
            past = [t for t in d.index[d.open_time_utc < "2026"] if t >= BARS + 20 and (x.support_reaction[t] or x.resistance_reaction[t])]
            charts += [chart(pair, tf, d, x, i, len(d) - 1, "now"), chart(pair, tf, d, x, i, draw.choice(past), "reaction")]
    charts.sort(key=lambda c: c["kind"] != "now")
    template = Path(__file__).with_name("visual_review.html").read_text()
    OUT.write_text(template.replace("/*DATA*/[]", json.dumps(charts, separators=(",", ":"))))
    print(f"{len(charts)} charts, {OUT.stat().st_size // 1024} KB: {OUT}")


if __name__ == "__main__":
    main()
