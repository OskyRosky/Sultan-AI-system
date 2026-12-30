"""V2.1 Stage B and V2.2 evidence that needs the database: B1, B4 (states), B5 (age), B12, B13, B14 and
criterion 6 of V2.2.

  poetry run python "V2/02 Data Platform/market/database_evidence.py"

Read-only: the session cannot write in the database. It writes V2/99 History/V2_1_STAGE_B_DATABASE.md.
It opens no .env by itself: the connection is the one of the daily job. No network.
"""
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import load_market as market
from check_structure import table

REPO, source = market.REPO, market.source
CODE = [REPO / "V2/02 Data Platform" / d for d in ("market", "candles")]
V1_LOGS = REPO / "V1/02 Data Platform/logs/ohlcv_reconciliation"
WRITES = re.compile(r"\b(INSERT\s+INTO|DELETE\s+FROM|TRUNCATE(?:\s+TABLE)?|COPY|ALTER\s+TABLE|DROP\s+TABLE|CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?|UPDATE)\s+([a-zA-Z_{][\w.{}]*)")
SECRET = re.compile(r"(?i)(password|passwd|secret|api_?key|token)\w*\s*[=:]\s*[\"']?[A-Za-z0-9+/_\-]{12,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
ALLOWED = {"incoming", "new_values"}                    # temporary tables


def one(db, sql, *args):
    with db, db.cursor() as q:
        q.execute(sql, args)
        return q.fetchall()


def when(t):
    return f"{t.astimezone(timezone.utc):%Y-%m-%d %H:%M}" if t else "—"


def code_files():
    return sorted(p for d in CODE for p in [*d.glob("*.py"), *d.glob("*.sql")] if not p.name.startswith("test_") and p.name != Path(__file__).name)


def foreign_writes():
    """SQL of V2 that would write outside schema market."""
    out = []
    for path in code_files():
        for m in WRITES.finditer(path.read_text()):
            target = m[2]
            if target in ("SET", "SKIP") or target.startswith("market.") or target.lower() in ALLOWED:
                continue
            out.append(f"{path.name}: {m[0]}")
    return out


def secrets():
    """Tracked V2 files, and V2's own logs, with something that looks like a key. Names only, never the value."""
    names = subprocess.run(["git", "ls-files", "-z", "V2"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split("\0")
    files = [REPO / n for n in names if n] + list(source.RAW.glob("*.log")) + [REPO / "logs" / "market_update.log"]
    return sorted({p.name for p in files if p.is_file() and SECRET.search(p.read_text(errors="ignore"))}), len(files)


def v1_runs():
    """V1's job, by its own logs, since the day of the first V2 download."""
    rows = []
    for path in sorted(V1_LOGS.glob("run_202612*.log")):
        if path.name >= "run_20261227":
            text = path.read_text(errors="ignore")
            rows.append([path.stem[4:], "yes" if "Finished OHLCV reconciliation run" in text else "NO"])
    return rows


def main():
    db = market.connect()
    db.set_session(readonly=True)
    assets = one(db, "SELECT pair, market, added_at FROM market.assets WHERE active ORDER BY 1, 2")
    same_list = sorted((p, m) for p, m, _ in assets) == sorted(source.ASSETS) and len(assets) == 29
    states = one(db, "SELECT timeframe, state, count(*) FROM market.candle_states GROUP BY 1, 2 ORDER BY 1, 2")
    early = one(db, "SELECT count(*) FROM market.candles WHERE saved_at < open_time + CASE timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END")[0][0]
    ages = one(db, """SELECT c.pair, c.timeframe, count(*), count(*) FILTER (WHERE confirmed_at IS NULL), count(*) FILTER (WHERE volume_base = 0),
                             max(open_time) FILTER (WHERE confirmed_at IS NOT NULL),
                             extract(epoch FROM now() - max(open_time + CASE c.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END) FILTER (WHERE confirmed_at IS NOT NULL)) / 3600
                      FROM market.candles c JOIN market.assets a ON a.pair = c.pair AND a.market = c.market AND a.active GROUP BY 1, 2 ORDER BY 1, 2""")
    equal, wrong = market.verify(db)
    total, keys = one(db, "SELECT count(*), count(DISTINCT (pair, market, timeframe, open_time)) FROM market.candles")[0]
    runs = one(db, "SELECT run_id, job, status, started_at, finished_at, candles_new, candles_changed, message FROM market.runs ORDER BY run_id")
    changes = one(db, "SELECT count(*) FROM market.candle_changes")[0][0]
    outside, (keyed, looked), v1 = foreign_writes(), secrets(), v1_runs()
    late_or_none = [f"{p} {tf}" for p, tf, *_, age in ages if age is None]
    ok = dict(B1=same_list, B4=not early and not any(s == "disputed" for _, s, _ in states), B5=not late_or_none and len(ages) == 58,
              B12=not wrong and equal == total == keys, B13=not outside and bool(v1) and all(r[1] == "yes" for r in v1),
              B14=not keyed, C6=any(r[1] == "update" and r[2] == "ok" and r[5] > 0 for r in runs))
    # started_at has the time zone of the session; everything is written in UTC
    (REPO / "V2/99 History/V2_1_STAGE_B_DATABASE.md").write_text(f"""# V2.1 Stage B and V2.2 evidence, from the owner's database

Generated by `V2/02 Data Platform/market/database_evidence.py`, read-only, on {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC.
Database `{one(db, "SELECT current_database()")[0][0]}`, schema `market`. The 29 assets were chosen in 2026: survivorship bias, no mandate-level claim.

## B1: the list in the database

{len(assets)} active assets, {"the same as" if same_list else "DIFFERENT FROM"} the list in the code. Added on {when(min(a[2] for a in assets))} UTC.
Reasons and rules: [asset list](V2_1_ASSET_LIST.md).

## B4: state of every stored candle

Early: {early}. A candle is only asked for after its close.

{table(["Timeframe", "State", "Candles"], states)}

## B5: last final candle of each series

{table(["Pair", "Timeframe", "Candles", "Not final yet", "Zero volume", "Last final candle opened", "Hours since it closed"], [[p, tf, n, w, z, when(t), "none" if age is None else f"{age:.1f}"] for p, tf, n, w, z, t, age in ages])}

## B12: read back and compared with the files

{total:,} candles stored, {keys:,} different keys, {equal:,} equal to their file, all seven values compared.
Series with a difference: {"; ".join(wrong) or "none"}.

## B13 and criterion 6 of V2.2: runs

The job of {"`update`"} runs by itself. A run that finds nothing new writes nothing. Old values kept after a correction: {changes}.

{table(["Run", "Job", "Status", "Started, UTC", "Finished, UTC", "New", "Corrected", "Message"], [[a, b, c, when(s), when(f), n, x, (m or "")[:80]] for a, b, c, s, f, n, x, m in runs])}

V1's job, by its own logs:

{table(["Run, UTC", "Finished"], v1)}

SQL in V2's code that writes outside schema `market`: {"; ".join(outside) or "none"}.

## B14: keys

{looked} V2 files in Git and V2 logs searched for something that looks like a key or password: {", ".join(keyed) or "none"}.
""")
    print(f"{total} candles, {equal} equal to the files, {len(runs)} runs. {ok}")
    for w in [*wrong, *outside, *keyed, *late_or_none]:
        print("CHECK:", w)
    print("RESULT:", "OK" if all(ok.values()) else "FAILED")
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
