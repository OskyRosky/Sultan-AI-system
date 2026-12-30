"""python -B signals_reconciliation.py      each decision of the owner's record, beside what it should say. V2.3, criteria 3 and 14.

Read-only. One row for each signal of market.signals_recorded: all its fields as recorded, its explanation, its candle from the CSV file,
and the same data calculated apart by the frozen reference: zone, distance, ratio, levels, and the daily candle, its condition, its signal and
the label. It writes the rows in data/curated/v2_evidence (Git ignores it: two megabytes), and the summary in V2_3_RECONCILIATION.md.

The candle of the signal and those before it, and nothing after: no price that came later is written nor looked at.
"""
import csv
import hashlib
import io
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "V2/02 Data Platform/market"))
import pandas as pd  # noqa: E402

import load_market as market  # noqa: E402
import signals as G  # noqa: E402
from check_signals import LABEL, SIDE  # noqa: E402
from check_structure import SPOT, WORDS, R, table  # noqa: E402
from signals_evidence import ask, candles  # noqa: E402

OUT = ROOT / "data/curated/v2_evidence/v2_3_reconciliation.csv"
RECORDED = ("signal_id", "pair", "market", "timeframe", "side", "open_time", "rule", "published_at", "origin", "state", "issued_at", "decided_at", "condition", "zone_low", "zone_high", "zone_pivots", "zone_touches", "close", "volume",
            "volume_mean", "volume_ratio", "distance", "invalidation", "target", "silenced_by", "both_sides", "daily_open", "daily_context", "daily_reason", "volume_note", "warnings", "probability", "explanation")
APART = ("candle_open", "candle_high", "candle_low", "candle_close", "candle_volume", "ref_condition", "ref_zone_low", "ref_zone_high", "ref_distance", "ref_ratio", "expected_invalidation", "expected_target", "ref_daily_open", "ref_daily_condition", "ref_daily_signal", "ref_label")
LENGTH = G.LENGTH


def one_asset(job):
    """What the reference says of each reaction with high volume of one asset."""
    pair, through = job
    data = {tf: candles(pair, tf, through[tf]) for tf in ("4h", "1d")}
    daily, seen, out = R.Series(data["1d"].assign(timestamp=data["1d"].t)), {}, {}
    both = Counter((e["time"], e["side"]) for e in R.screen_alerts(R.reactions(daily, R.CORRECTED)))
    for tf, d in data.items():
        s = R.Series(d.assign(timestamp=d.t))
        for e in R.reactions(s, R.CORRECTED):
            if not e["high"]:
                continue
            c, side, t = d.iloc[e["t"]], SIDE[e["side"]], e["time"].to_pydatetime()
            far = min(e["lo"], e["hi"]) if side == "bullish" else max(e["lo"], e["hi"])
            row = dict(candle_open=float(c.open), candle_high=float(c.high), candle_low=float(c.low), candle_close=float(c.close), candle_volume=float(c.volume), ref_condition=WORDS[e["state"]], ref_zone_low=float(e["lo"]), ref_zone_high=float(e["hi"]), ref_distance=float(e["distance"]), ref_ratio=float(e["ratio"]),
                       expected_invalidation=float(far), expected_target=float(2 * c.close - far))
            if tf == "4h":
                published = pd.Timestamp(t) + LENGTH[tf]
                day = published.normalize() - pd.Timedelta(days=1)
                if day not in seen:
                    seen[day] = R.daily_context(daily, published)
                x = seen[day]
                opens = data["1d"].t[x["last"]] if x["last"] >= 0 else None
                two = opens is not None and all(both[opens, a] for a in SIDE)
                row |= dict(ref_daily_open=opens.to_pydatetime() if opens is not None else None, ref_daily_condition=WORDS[x["state"]], ref_daily_signal="both" if two else SIDE.get(x["signal"], ""), ref_label="no daily direction" if two else LABEL[R.agreement(e["side"], x)])
            out[pair, tf, side, t] = row
    return out


def text(v):
    return "" if v is None else f"{v:%Y-%m-%d %H:%M:%S}" if isinstance(v, datetime) else repr(float(v)) if isinstance(v, float) else str(v)


def wrong(r, x):
    """The checks that a row does not pass, by name."""
    near = lambda a, b: a is not None and abs(a - b) <= 1e-9 * max(1e-12, abs(b))  # noqa: E731
    up, out = r["side"] == "bullish", []
    out += ["no reaction of the reference"] * (not x)
    if not x:
        return out
    out += ["candle"] * (r["close"] != x["candle_close"] or r["volume"] != x["candle_volume"])
    out += ["zone"] * ((r["zone_low"], r["zone_high"], r["distance"]) != (x["ref_zone_low"], x["ref_zone_high"], x["ref_distance"]))
    out += ["volume"] * (r["volume_ratio"] != x["ref_ratio"] or not near(r["volume_mean"], r["volume"] / x["ref_ratio"]))
    out += ["levels"] * (not near(r["invalidation"], x["expected_invalidation"]) or not near(r["target"], x["expected_target"]) or not (r["invalidation"] < r["close"] < r["target"] if up else r["target"] < r["close"] < r["invalidation"]))
    out += ["condition"] * (r["condition"] != x["ref_condition"])
    out += ["times"] * (r["published_at"] != r["open_time"] + LENGTH[r["timeframe"]] or r["decided_at"] < r["published_at"] or (r["issued_at"] is None) != (r["state"] == "silenced") or r["issued_at"] is not None and r["issued_at"] < r["published_at"])
    out += ["fields"] * any(r[k] in (None, "") for k in ("side", "pair", "market", "timeframe", "rule", "condition", "origin", "state", "volume_note", "explanation"))
    out += ["silence"] * ((r["state"] == "silenced") != (r["silenced_by"] is not None) or r["silenced_by"] is not None and not timedelta(0) < r["open_time"] - r["silenced_by"] < timedelta(hours=120))
    if r["timeframe"] == "4h" and r["daily_context"] != "unavailable":
        out += ["context"] * ((r["daily_open"], r["daily_context"]) != (x["ref_daily_open"], x["ref_label"]))
    out += [f"text: {k}" for k in says(r)]
    return out


def says(r):
    """What the explanation has to say, read in it with patterns and compared with the fields. It does not use the function that wrote it."""
    t, tf, up = r["explanation"], "1D" if r["timeframe"] == "1d" else r["timeframe"], r["side"] == "bullish"
    number = r"([\d,]+\.?\d*)"
    same = lambda said, v: said is not None and abs(float(said.replace(",", "")) - v) <= max(abs(v) * 1e-5, 0.0051 if abs(v) >= 1000 else 5.01e-11 if abs(v) < 0.001 else 0)  # noqa: E731
    head = re.match(r"(Bullish|Bearish) (signal|reaction) of (\w+) on (\w+)(?:, published on| at the close of) (\d{4}-\d\d-\d\d \d\d:\d\d) UTC", t)
    out = ["heading"] * (not head or head.groups() != (r["side"].capitalize(), "signal" if r["state"] == "issued" else "reaction", r["pair"], tf, f"{r['published_at']:%Y-%m-%d %H:%M}"))
    out += ["condition"] * (f"Condition: {r['condition']}." not in t)
    zone = re.search(rf"to the (support|resistance) zone, {number} to {number} \((\d+) pivots, (\d+) separate touches\), and closed (above|below) it at {number}\.", t)
    out += ["zone"] * (not zone or (zone[1], int(zone[4]), int(zone[5]), zone[6]) != (("support", r["zone_pivots"], r["zone_touches"], "above") if up else ("resistance", r["zone_pivots"], r["zone_touches"], "below"))
                       or not (same(zone[2], r["zone_low"]) and same(zone[3], r["zone_high"]) and same(zone[7], r["close"])))
    volume = re.search(r"Volume: ([\d.]+) times the mean of the 20 candles before", t)
    out += ["volume"] * (not volume or abs(float(volume[1]) - r["volume_ratio"]) > 0.00501)
    level = re.search(rf"Invalidation: {number}, ([\d.]+) ATR from the close\. Target of the rule: {number}, the same distance", t)
    out += ["levels"] * (not level or not (same(level[1], r["invalidation"]) and same(level[3], r["target"]) and abs(float(level[2]) - r["distance"]) <= 0.00501))
    out += ["silenced by"] * (r["silenced_by"] is not None and f"the signal of the candle of {r['silenced_by']:%Y-%m-%d %H:%M} UTC silences its side" not in t)
    if r["daily_context"]:
        label = {"agree": "They agree", "disagree": "They disagree", "no daily direction": "No daily direction", "unavailable": "Context unavailable"}[r["daily_context"]]
        out += ["context"] * (f"1D, candle of {r['daily_open']:%Y-%m-%d}: {r['daily_reason']}. {label}." not in t)
    else:
        out += ["context"] * ("1D, candle of" in t)
    out += ["warnings"] * (f"Warnings: {r['warnings']}." not in t if r["warnings"] else "Warnings:" in t)
    out += ["probability"] * ("Probability not yet estimated." not in t)
    return out


def main():
    db = market.connect()
    db.set_session(readonly=True)
    recorded = [dict(zip(RECORDED, r)) for r in ask(db, f"SELECT {', '.join(RECORDED)} FROM market.signals_recorded('infinity') ORDER BY pair, timeframe, side, open_time")]
    through = {}
    for p, tf, t in ask(db, "SELECT pair, timeframe, through FROM market.signal_inputs"):
        through.setdefault(p, {})[tf] = t
    db.close()
    apart = {}
    with Pool() as pool:
        for x in pool.imap_unordered(one_asset, [(p, through[p]) for p in SPOT], chunksize=1):
            apart |= x
    out, bad, seen = io.StringIO(), Counter(), set()
    w = csv.writer(out, lineterminator="\n")
    w.writerow((*RECORDED, *APART, "wrong"))
    for r in recorded:
        k = (r["pair"], r["timeframe"], r["side"], r["open_time"])
        x = apart.get(k, {})
        seen.add(k)
        problems = wrong(r, x)
        bad.update(problems)
        w.writerow([text(r[c]) for c in RECORDED] + [text(x.get(c)) for c in APART] + ["; ".join(problems)])
    OUT.write_text(out.getvalue(), encoding="utf-8")
    left = {k for k in apart if k not in seen}
    fast = [r for r in recorded if r["timeframe"] == "4h"]
    compared = sum(r["daily_context"] != "unavailable" for r in fast)
    names = ("no reaction of the reference", "candle", "zone", "volume", "levels", "condition", "times", "fields", "silence", "context", *(f"text: {n}" for n in ("heading", "condition", "zone", "volume", "levels", "silenced by", "context", "warnings", "probability")))
    page = f"""# V2.3 — Every recorded decision, one by one

Generated by `signals_reconciliation.py`, read-only, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. No price after the candle of a signal was written nor looked at.

- **{len(recorded):,} decisions, {sum(bad.values())} differences.** High-volume reactions of the reference that are not in the record: {len(left)}.
- The rows are in `data/curated/v2_evidence/{OUT.name}`, {OUT.stat().st_size:,} bytes, SHA-256 `{hashlib.sha256(OUT.read_bytes()).hexdigest()}`. They stay out of Git by their size and are handed to the auditor.
- Each row has the recorded fields and explanation, the candle from its CSV file, and zone, distance, ratio, levels and daily context calculated apart by the frozen reference.

{table(["What is compared, row by row", "Different"], [[n, bad[n]] for n in names])}

Levels: far edge of the zone, and twice the close less that edge. The text is read with patterns and compared with the fields, to the figures that it shows: two decimals from 1,000 on, six figures below, and ten decimals below 0.001. Context: {compared:,} of {len(fast):,} decisions on 4h have a daily candle to compare; the other {len(fast) - compared} have fewer than 150 earlier daily candles, and say "unavailable".

{table(["Origin", "Timeframe", "State", "Decisions"], [[*k, n] for k, n in sorted(Counter((r["origin"], r["timeframe"], r["state"]) for r in recorded).items())])}
"""
    (ROOT / "V2/99 History/V2_3_RECONCILIATION.md").write_text(page, encoding="utf-8")
    print(page)
    return 1 if bad or left else 0


if __name__ == "__main__":
    sys.exit(main())
