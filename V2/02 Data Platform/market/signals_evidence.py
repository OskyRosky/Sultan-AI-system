"""V2.3 evidence from the owner's database: criteria 6, 8, 9 and 10, and what is stored for 3 and 7.

  poetry run python "V2/02 Data Platform/market/signals_evidence.py"

Read-only: the session cannot write in the database. It writes V2/99 History/V2_3_OPERATION.md. No network.
"""
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

import pandas as pd

import load_market as market
import signals as G
from check_signals import amounts, signals_of
from check_structure import HERE, SPOT, table
from load_market import CSV

HOURS = 48                                              # criterion 9


def one(db, sql, *args):
    with db, db.cursor() as q:
        q.execute(sql, args or None)
        return q.fetchall()


def when(t, seconds=False):
    return f"{t.astimezone(timezone.utc):%Y-%m-%d %H:%M{':%S' if seconds else ''}}" if t else "—"


def candles(pair, tf, through):
    d = pd.read_csv(CSV / f"{pair}_{tf}.csv").rename(columns={"volume_base": "volume"})
    d["t"] = pd.to_datetime(d.open_time_utc, utc=True)
    return d[d.t <= through].reset_index(drop=True)


def from_zero(db):
    """What is valid in the record against a calculation from the CSV files and nothing else. Returns (signals, differences)."""
    through = {(p, tf): t for p, tf, t in one(db, "SELECT pair, timeframe, through FROM market.calculations WHERE result = 'signals'")}
    stored = {}
    for r in one(db, f"SELECT pair, timeframe, side, open_time, state, {', '.join(G.VALUES)} FROM market.signals_today WHERE state <> 'withdrawn'"):
        stored[r[0], r[1], r[2], G.utc(r[3])] = (r[4], {k: G.utc(v) for k, v in zip(G.VALUES, r[5:])})
    wrong = []
    for pair in SPOT:
        two = signals_of(pair, candles(pair, "4h", through[pair, "4h"]), candles(pair, "1d", through[pair, "1d"]), amounts(pair, through[pair, "1d"]))
        for tf, valid in zip(("1d", "4h"), two):
            mine = {k[2:]: v for k, v in stored.items() if k[:2] == (pair, tf)}
            wrong += [f"{pair} {tf} {side} {when(t)}" for side, t in {*valid, *mine} if valid.get((side, t)) != mine.get((side, t))]
    return len(stored), wrong


def main():
    db = market.connect()
    db.set_session(readonly=True)
    db.cursor().execute("SET timezone = 'UTC'")
    start = one(db, "SELECT at FROM market.signal_start")[0][0]
    now = datetime.now(timezone.utc)
    runs = one(db, "SELECT u.run_id, u.started_at, u.status, u.candles_new, s.status, s.finished_at, s.message FROM market.runs u "
                   "LEFT JOIN LATERAL (SELECT * FROM market.runs x WHERE x.job = 'signals' AND x.run_id > u.run_id ORDER BY x.run_id LIMIT 1) s ON TRUE "
                   "WHERE u.job = 'update' AND u.finished_at >= %s - interval '5 minutes' ORDER BY 1", start)
    counts = one(db, "SELECT origin, timeframe, side, state, count(*) FROM market.signals_today GROUP BY 1, 2, 3, 4 ORDER BY 1 DESC, 2 DESC, 3 DESC, 4")
    events = one(db, "SELECT kind, count(*) FROM market.signal_events GROUP BY 1 ORDER BY 1")
    live = one(db, """SELECT t.pair, t.timeframe, t.side, t.state, t.published_at, c.first_confirmed_at, t.decided_at, t.daily_context, t.warnings,
                             (SELECT count(*) FROM market.runs r WHERE r.job = 'signals' AND r.status = 'ok' AND r.started_at > c.first_confirmed_at AND r.run_id < s.run_id)
                      FROM market.signals_today t JOIN market.signals s USING (signal_id)
                      JOIN market.candles c ON (c.pair, c.market, c.timeframe, c.open_time) = (t.pair, t.market, t.timeframe, t.open_time)
                      WHERE t.origin = 'live' ORDER BY t.published_at, t.pair""")
    states = one(db, "SELECT timeframe, state, reason, count(*) FROM market.signals_now GROUP BY 1, 2, 3 ORDER BY 1 DESC, 4 DESC")
    behind = one(db, "SELECT count(*) FROM market.calculations g JOIN market.valid_results v USING (pair, market, timeframe) WHERE g.result = 'signals' AND v.result = 'structure' AND g.through = v.through")[0][0]
    treated = one(db, "SELECT count(*), count(DISTINCT pair) FROM market.candles c WHERE c.open_time + CASE c.timeframe WHEN '4h' THEN interval '4 hours' ELSE interval '1 day' END > %s AND confirmed_at IS NOT NULL", start)[0]
    blocked = one(db, "SELECT count(*) FROM pg_trigger WHERE tgname = 'only_add' AND tgenabled = 'O'")[0][0]
    incomplete = one(db, "SELECT count(*) FROM market.signals WHERE position('not yet estimated' IN explanation) = 0 OR (warnings <> '' AND position(warnings IN explanation) = 0)")[0][0]
    stored, wrong = from_zero(db)
    passed = now - start
    good = all(r[2] == "ok" and r[4] == "ok" for r in runs)
    ok = {"same as from zero": not wrong, "58 states": sum(s[3] for s in states) == 58, "every series treated": behind == 58, "only grows": blocked == 3,
          "explained": not incomplete, "runs": good, "issued in the run that confirmed": not any(r[9] for r in live)}
    long = passed >= timedelta(hours=HOURS)
    (HERE / "V2_3_OPERATION.md").write_text(f"""# V2.3 evidence: the record and the daily job

Generated by `V2/02 Data Platform/market/signals_evidence.py`, read-only, on {when(now)} UTC. The 29 assets were chosen in 2026:
survivorship bias, no claim about the mandate. No price after a signal was looked at.

**In operation since {when(start)} UTC: {passed.total_seconds() / 3600:.1f} of the {HOURS} hours of criterion 9{"" if long else ". NOT COMPLETE"}.**

## Criterion 6: the record

{stored:,} valid decisions, issued or silenced. Against a calculation from zero with the CSV files: {len(wrong)} different{": " + "; ".join(wrong[:10]) if wrong else ""}.
Tables where editing and deleting are refused by the database: {blocked} of 3. The owner of the tables could remove that protection;
it guards against mistakes, not against him.

{table(["Origin", "Timeframe", "Side", "State", "Signals"], counts)}

Later events: {", ".join(f"{n} {k}" for k, n in events) or "none"}. Binance has corrected {one(db, "SELECT count(*) FROM market.candle_changes")[0][0]} candles so far.

## Criterion 8: state of the 58 series

{table(["Timeframe", "State", "Reason", "Series"], states)}

## Criteria 9 and 10: runs since the start

{treated[0]} candles that closed after the start are final. Series whose signals are calculated up to their last final candle: {behind} of 58.

{table(["Run", "Started, UTC", "Data", "New candles", "Signals", "Finished, UTC", "What it added"], [[a, when(b), c, d, e or "—", when(f), g or "—"] for a, b, c, d, e, f, g in runs])}

Live decisions. "Skipped" counts the runs of signals between the second read of the candle and the decision; it must be 0:

{table(["Asset", "Timeframe", "Side", "State", "Published, UTC", "Candle final", "Decided", "1D", "Warnings", "Skipped"], [[p, tf, side, st, when(a), when(b, True), when(c, True), x or "—", w or "—", k] for p, tf, side, st, a, b, c, x, w, k in live]) if live else "None yet. The complete path is shown in the tests on a disposable database."}
""")
    print(f"{stored} decisions, {len(wrong)} different from zero. {len(live)} live. {passed.total_seconds() / 3600:.1f} hours. {ok}")
    print("RESULT:", "FAILED" if not all(ok.values()) else "OK" if long else f"OK SO FAR, {HOURS} HOURS NOT COMPLETE")
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
