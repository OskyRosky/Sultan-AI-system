"""The drawing of the methodology, judged by the engine of Build (structure.py, only read). Both sides. Exit code 1 if it does not fulfil rule 1.0.

  python3 -B check_drawing.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "V2/02 Data Platform/market"))
import structure  # noqa: E402

text = (HERE.parent / "src/lib/drawing.ts").read_text(encoding="utf-8")
path = [[float(x) for x in r.split(",")] for r in re.findall(r"\[(\d[\d., ]+)\]", text.split("= [", 1)[1].split("];", 1)[0])]
said = {k: [float(x) for x in re.search(rf"{k}: \[([\d., ]+)\]", text)[1].split(",")] for k in ("lows", "highs", "zone")}


def judge(bull):
    f = (lambda p: p) if bull else (lambda p: 300 - p)
    # 160 earlier candles that only fall (or rise): the rule needs 150, and a path without turns gives no pivot
    before = [(f(66 + (160 - i)), f(66 + (159 - i))) for i in range(160)]
    rows = [(o, max(o, c) + 0.1, min(o, c) - 0.1, c, 4.0) for o, c in before] + [(f(o), max(f(lo), f(hi)), min(f(lo), f(hi)), f(c), v) for o, c, lo, hi, v in path]
    d = pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"])
    d.insert(0, "t", pd.date_range("2026-01-01", periods=len(d), freq="4h", tz="UTC"))
    r = structure.calculate(d, "4h").iloc[-1]
    side, want = ("support", "rising") if bull else ("resistance", "falling")
    zone = sorted(f(x) for x in (r[f"{side}_low"], r[f"{side}_high"]))
    lows, highs = (d.low, d.high) if bull else (-d.high, -d.low)
    n = len(d)
    piv = [[i - 160 for i in range(3, n - 3) if (s[i] <= s[i - 3:i + 4]).all()] for s in (lows.to_numpy(), -highs.to_numpy())]
    piv = [[i for i in p if i >= 0] for p in piv]
    good = r["condition"] == want and r[f"{side}_reaction"] == "high volume" and int(r[f"{side}_pivots"]) == 2 and np.allclose(zone, said["zone"], atol=0.06) and piv == [said["lows"], said["highs"]]
    print("bullish" if bull else "bearish", {"condition": r["condition"], "reaction": r[f"{side}_reaction"], "zone": [round(float(x), 2) for x in zone], "pivots": int(r[f"{side}_pivots"]), "touches": int(r[f"{side}_touches"]), "lows": piv[0], "highs": piv[1]}, "OK" if good else "FAILED")
    return good


sys.exit(0 if all([judge(True), judge(False)]) else 1)
