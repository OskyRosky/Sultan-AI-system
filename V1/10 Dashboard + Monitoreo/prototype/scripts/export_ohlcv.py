#!/usr/bin/env python3
"""Offline export of Stage 02 curated OHLCV for the Stage 10 prototype.

Reads   data/curated/ohlcv/{SYMBOL}/{TIMEFRAME}/ohlcv_{run_id}.parquet  (read-only)
Writes  V1/10 Dashboard + Monitoreo/prototype/public/data/ohlcv/{SYMBOL}_{TIMEFRAME}.json
        V1/10 Dashboard + Monitoreo/prototype/public/data/ohlcv/manifest.json

Rules (reused from 02 Data Platform):
- Unique key: exchange + symbol + timeframe + timestamp
  (02 Data Platform/schemas/ohlcv_contract.md, "Clave única").
- Overlapping run files are resolved like the PostgreSQL upsert
  `ON CONFLICT (exchange, symbol, timeframe, timestamp) DO UPDATE`
  (02 Data Platform/flows/ingest_ohlcv_flow.py): the row from the latest write
  wins. Latest write = greatest `ingested_at`, then `validated_at`. If two rows
  still tie with different values, the export stops and reports them.
- Contract validation rules are re-checked; failing rows are reported and excluded.
- Gaps are detected against the timeframe interval and reported. No candle is
  invented, interpolated or fetched.

Usage (from the repository root, with pandas + pyarrow available):
    python3 "10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py"
    python3 ".../export_ohlcv.py" --report-only    # print the report, write nothing
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

KEY = ["exchange", "symbol", "timeframe", "timestamp"]
OHLCV = ["open", "high", "low", "close", "volume"]
INTERVALS = {"1d": pd.Timedelta(days=1), "4h": pd.Timedelta(hours=4)}
SOURCE_DIR = Path("data/curated/ohlcv")
OUT_DIR = Path("V1/10 Dashboard + Monitoreo/prototype/public/data/ohlcv")


def iso(ts: pd.Timestamp | None) -> str | None:
    return None if ts is None or pd.isna(ts) else ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def load(symbol: str, timeframe: str) -> tuple[pd.DataFrame, list[Path]]:
    files = sorted((SOURCE_DIR / symbol / timeframe).glob("ohlcv_*.parquet"))
    frames = [pd.read_parquet(f).assign(_file=f.name) for f in files]
    if not frames:
        return pd.DataFrame(), files
    return pd.concat(frames, ignore_index=True), files


def contract_violations(df: pd.DataFrame) -> pd.Series:
    bad = df[["timestamp", "open", "high", "low", "close"]].isna().any(axis=1)
    bad |= df["high"] < df["low"]
    bad |= df["high"] < df["open"]
    bad |= df["high"] < df["close"]
    bad |= df["low"] > df["open"]
    bad |= df["low"] > df["close"]
    bad |= df["volume"] < 0
    return bad


def analyse(symbol: str, timeframe: str) -> tuple[dict, pd.DataFrame]:
    raw, files = load(symbol, timeframe)
    info: dict = {"symbol": symbol, "timeframe": timeframe, "source_files": len(files)}
    if raw.empty:
        info["status"] = "no_rows"
        return info, raw

    info["rows_read"] = int(len(raw))
    info["exchanges"] = sorted(raw["exchange"].unique().tolist())
    info["sources"] = sorted(raw["source"].unique().tolist())
    info["symbol_timeframe_mismatch_rows"] = int(((raw["symbol"] != symbol) | (raw["timeframe"] != timeframe)).sum())

    invalid = contract_violations(raw)
    info["contract_invalid_rows"] = int(invalid.sum())
    df = raw.loc[~invalid & (raw["symbol"] == symbol) & (raw["timeframe"] == timeframe)].copy()

    # Duplicate analysis across overlapping run files.
    grp = df.groupby(KEY, sort=False)
    sizes = grp.size()
    info["unique_candles"] = int(len(sizes))
    info["duplicate_rows"] = int(len(df) - len(sizes))
    nunique = grp[OHLCV].nunique()
    conflicting_keys = nunique[(nunique > 1).any(axis=1)].index
    info["conflicting_keys"] = int(len(conflicting_keys))

    # Resolution: latest write wins (ingested_at, then validated_at).
    df = df.sort_values(KEY + ["ingested_at", "validated_at"])
    last = df.groupby(KEY, sort=False).tail(1)
    tie_check = df.merge(last[KEY + ["ingested_at", "validated_at"]], on=KEY + ["ingested_at", "validated_at"])
    tie = tie_check.groupby(KEY)[OHLCV].nunique()
    unresolved = tie[(tie > 1).any(axis=1)]
    info["unresolved_conflicts"] = int(len(unresolved))

    conflicts_detail = []
    if len(conflicting_keys):
        ck = set(conflicting_keys)
        sub = df[df.set_index(KEY).index.isin(ck)]
        for key, g in sub.groupby(KEY):
            g = g.sort_values(["ingested_at", "validated_at"])
            first, final = g.iloc[0], g.iloc[-1]
            conflicts_detail.append(
                {
                    "timestamp": iso(key[3]),
                    "versions": int(len(g)),
                    "first_close": float(first["close"]),
                    "resolved_close": float(final["close"]),
                    "first_volume": float(first["volume"]),
                    "resolved_volume": float(final["volume"]),
                    "resolved_run_id": str(final["run_id"]),
                }
            )
    info["conflicts"] = conflicts_detail

    series = last.sort_values("timestamp").reset_index(drop=True)
    interval = INTERVALS[timeframe]
    diffs = series["timestamp"].diff()
    gaps = []
    for i in diffs.index[diffs > interval]:
        prev_ts, next_ts = series.at[i - 1, "timestamp"], series.at[i, "timestamp"]
        gaps.append(
            {
                "after": iso(prev_ts),
                "before": iso(next_ts),
                "missing_candles": int(diffs[i] / interval) - 1,
            }
        )
    misaligned = int((diffs.dropna() % interval != pd.Timedelta(0)).sum())
    info.update(
        {
            "valid_candles": int(len(series)),
            "first_candle_utc": iso(series["timestamp"].iloc[0]),
            "last_candle_utc": iso(series["timestamp"].iloc[-1]),
            "gaps": gaps,
            "missing_candles_total": int(sum(g["missing_candles"] for g in gaps)),
            "misaligned_steps": misaligned,
            "latest_ingested_at_utc": iso(series["ingested_at"].max()),
            "status": "usable" if len(series) > 1 and info["unresolved_conflicts"] == 0 else "not_usable",
        }
    )
    return info, series


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    if not SOURCE_DIR.is_dir():
        print(f"Run from the repository root; {SOURCE_DIR} not found.", file=sys.stderr)
        return 2

    combos = [(s.name, t.name) for s in sorted(SOURCE_DIR.iterdir()) if s.is_dir() for t in sorted(s.iterdir()) if t.is_dir()]
    report, outputs = [], {}
    for symbol, timeframe in combos:
        if timeframe not in INTERVALS:
            report.append({"symbol": symbol, "timeframe": timeframe, "status": "unknown_timeframe"})
            continue
        info, series = analyse(symbol, timeframe)
        report.append(info)
        if info.get("status") == "usable":
            outputs[(symbol, timeframe)] = series

    print(json.dumps(report, indent=2, default=str))
    if args.report_only:
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generator": "10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py",
        "source": "02 Data Platform curated OHLCV Parquet (data/curated/ohlcv/), read-only",
        "resolution_rule": "unique key exchange+symbol+timeframe+timestamp; latest ingested_at (then validated_at) wins, as the ohlcv_curated upsert",
        "gap_policy": "gaps reported, never filled",
        "datasets": [],
    }
    for (symbol, timeframe), s in outputs.items():
        info = next(r for r in report if r["symbol"] == symbol and r["timeframe"] == timeframe)
        rows = [
            [int(ts.value // 1_000_000), o, h, l, c, v]
            for ts, o, h, l, c, v in s[["timestamp", *OHLCV]].itertuples(index=False, name=None)
        ]
        payload = {
            "symbol": symbol,
            "timeframe": timeframe,
            "exchange": info["exchanges"][0] if len(info["exchanges"]) == 1 else info["exchanges"],
            "source": info["sources"],
            "columns": ["t_ms_utc", "open", "high", "low", "close", "volume"],
            "candles": rows,
        }
        body = json.dumps(payload, separators=(",", ":"))
        name = f"{symbol}_{timeframe}.json"
        (OUT_DIR / name).write_text(body, encoding="utf-8")
        manifest["datasets"].append(
            {
                "file": name,
                "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                **{k: info[k] for k in (
                    "symbol", "timeframe", "exchanges", "sources", "source_files", "rows_read",
                    "contract_invalid_rows", "duplicate_rows", "conflicting_keys", "unresolved_conflicts",
                    "valid_candles", "first_candle_utc", "last_candle_utc", "gaps",
                    "missing_candles_total", "latest_ingested_at_utc",
                )},
            }
        )
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {len(outputs)} datasets to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
