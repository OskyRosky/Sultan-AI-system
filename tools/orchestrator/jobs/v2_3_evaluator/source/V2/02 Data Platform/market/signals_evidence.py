"""V2.3 evidence from the owner's database: criteria 3, 6, 8, 9, 10 and 11.

  poetry run python "V2/02 Data Platform/market/signals_evidence.py"
  poetry run python "V2/02 Data Platform/market/signals_evidence.py" --from RUN --window N     another start, in its own file

Read-only: the session cannot write in the database. It writes V2/99 History/V2_3_OPERATION_WINDOW_N.md and the counts. No network.
What the 48 hours ask for is in validation.py.
"""
import sys
from collections import Counter
from datetime import datetime, timezone

import pandas as pd

import load_market as market
import signals as G
import validation
from check_signals import amounts, breakdown, signals_of
from check_structure import HERE, SPOT, table
from load_market import CSV


def ask(db, sql, *args):
    with db, db.cursor() as q:
        q.execute(sql, args or None)
        return [tuple(G.utc(v) for v in r) for r in q.fetchall()]


def when(t, seconds=False):
    return f"{t:%Y-%m-%d %H:%M{':%S' if seconds else ''}}" if t else "—"


def candles(pair, tf, through):
    d = pd.read_csv(CSV / f"{pair}_{tf}.csv").rename(columns={"volume_base": "volume"})
    d["t"] = pd.to_datetime(d.open_time_utc, utc=True)
    return d[d.t <= through].reset_index(drop=True)


def from_zero(db):
    """The record against a calculation from the CSV files and nothing else. Returns (decisions, differences)."""
    through = {(p, tf): t for p, tf, t in ask(db, "SELECT pair, timeframe, through FROM market.signal_inputs")}
    stored = {}
    for r in ask(db, f"SELECT pair, timeframe, side, open_time, state, {', '.join(G.VALUES)} FROM market.signals_recorded('infinity') WHERE state <> 'withdrawn'"):
        stored[r[:4]] = (r[4], dict(zip(G.VALUES, r[5:])))
    wrong = []
    for pair in SPOT:
        two = signals_of(pair, candles(pair, "4h", through[pair, "4h"]), candles(pair, "1d", through[pair, "1d"]), amounts(pair, through[pair, "1d"]))
        for tf, valid in zip(("1d", "4h"), two):
            mine = {k[2:]: v for k, v in stored.items() if k[:2] == (pair, tf)}
            wrong += [f"{pair} {tf} {side} {when(t)}" for side, t in {*valid, *mine} if valid.get((side, t)) != mine.get((side, t))]
    return len(stored), wrong


def doubts(db):
    """What is out of date at this moment, in sentences."""
    out = [f"{p} {tf}: {reason}" for p, tf, reason in ask(db, "SELECT pair, timeframe, reason FROM market.signals_now WHERE state = 'no definitive reading' ORDER BY 1, 2")]
    out += [f"{p} {tf}: its last candle is not the last one that closed" for p, tf in ask(db, "SELECT pair, timeframe FROM market.signals_now WHERE state <> 'no definitive reading' AND NOT up_to_date ORDER BY 1, 2")]
    return out + [f"{n} signals of {p} {tf} are not fully verified" for p, tf, n in ask(db, "SELECT pair, timeframe, signals_in_doubt FROM market.signals_now WHERE signals_in_doubt > 0 ORDER BY 1, 2")]


def gather(db, start):
    """What validation.judge() needs."""
    names = ("run_id", "job", "for_run", "started", "finished", "status", "boot")
    runs = [dict(zip(names, r)) for r in ask(db, "SELECT run_id, job, for_run, started_at, finished_at, status, boot_at FROM market.runs WHERE job IN ('update', 'signals') "
                                                 "AND started_at > %s - interval '1 day' ORDER BY 1", start)]
    work = [dict(zip(("run_id", "pair", "tf", "read", "after", "through"), r)) for r in ask(db, "SELECT run_id, pair, timeframe, read, after_open, through FROM market.signal_work")]
    final = {(p, tf, t): c for p, tf, t, c in ask(db, "SELECT pair, timeframe, open_time, CASE WHEN confirmed_at IS NOT NULL THEN first_confirmed_at END FROM market.candles "
                                                      "WHERE open_time > %s - interval '3 days'", start)}
    live = ask(db, "SELECT pair, timeframe, side, open_time, run_id FROM market.signals WHERE origin = 'live' AND position('after a correction' IN warnings) = 0")
    return dict(start=start, runs=runs, work=work, candles=final, live=live, doubts=doubts(db))


def target(args):
    """Where it is written. Windows 1 and 2 stay as they are, failed: another window has its own file, and never writes over one of them."""
    n = args[args.index("--window") + 1] if "--window" in args else ""
    if not n.isdigit() or int(n) < 3:
        sys.exit("Say which window it is, with --window N, from 3 on")
    page = HERE / f"V2_3_OPERATION_WINDOW_{int(n)}.md"
    if page.exists() and "NOT COMPLETE" not in page.read_text():
        sys.exit(f"{page.name} has its verdict already and stays as it is")
    return page


def main():
    page = target(sys.argv)
    db = market.connect()
    db.set_session(readonly=True)
    now = datetime.now(timezone.utc)
    activated = ask(db, "SELECT at FROM market.signal_start")[0][0]
    versions = ask(db, "SELECT version, at FROM market.signal_versions ORDER BY 1")
    start, chosen = dict(versions)[G.VERSION], "the first run of the version in use"
    if "--from" in sys.argv:
        run = int(sys.argv[sys.argv.index("--from") + 1])
        found = ask(db, "SELECT finished_at FROM market.runs WHERE run_id = %s AND job = 'signals' AND status = 'ok' AND finished_at > %s", run, start)
        if not found:
            sys.exit(f"Run {run} is not a good run of signals of the version in use")
        start, chosen = found[0][0], f"run {run}, chosen by hand"
    data = gather(db, start)
    verdict, problems, facts = validation.judge(now=now, **data)
    counts = ask(db, "SELECT origin, timeframe, side, recorded_state, count(*) FROM market.signals_today GROUP BY 1, 2, 3, 4 ORDER BY 1 DESC, 2 DESC, 3 DESC, 4")
    events = ask(db, "SELECT kind, count(*) FROM market.signal_events GROUP BY 1 ORDER BY 1")
    checks = ask(db, "SELECT verification, count(*) FROM market.signals_today GROUP BY 1 ORDER BY 1")
    changed = ask(db, "SELECT at, pair, timeframe, own_from, daily_from, cardinality(volume_days) FROM market.signal_validity ORDER BY validity_id")
    live = ask(db, """SELECT t.pair, t.timeframe, t.side, t.state, t.verification, t.published_at, t.decided_at, s.run_id, t.daily_context, t.warnings
                      FROM market.signals_today t JOIN market.signals s USING (signal_id) WHERE t.origin = 'live' ORDER BY t.published_at, t.pair""")
    states = ask(db, "SELECT timeframe, state, regexp_replace(reason, ', [0-9.]+ times the mean', ''), count(*) FROM market.signals_now GROUP BY 1, 2, 3 ORDER BY 1 DESC, 4 DESC")
    blocked = ask(db, "SELECT count(*) FROM pg_trigger WHERE tgname = 'only_add' AND tgenabled = 'O'")[0][0]
    incomplete = ask(db, "SELECT count(*) FROM market.signals WHERE position('not yet estimated' IN explanation) = 0 OR (warnings <> '' AND position(warnings IN explanation) = 0)")[0][0]
    cells = {(p, tf, side, y, note, st): n for p, tf, side, y, note, st, n in ask(db, "SELECT pair, timeframe, side, extract(year FROM open_time AT TIME ZONE 'UTC')::int, recorded_volume_note, "
             "recorded_state, count(*) FROM market.signals_today GROUP BY 1, 2, 3, 4, 5, 6")}
    year_table, asset_table, lines = breakdown(cells)
    page.with_name(page.stem + "_COUNTS.csv").write_text(lines)
    stored, wrong = from_zero(db)
    corrected = ask(db, "SELECT count(*) FROM market.candle_changes")[0][0]
    tied = {r["for_run"]: r for r in data["runs"] if r["job"] == "signals" and r["for_run"] is not None}
    treated = Counter()
    for w, n in ask(db, "SELECT run_id, sum(candles) FROM market.signal_work GROUP BY 1"):
        treated[w] = n
    slots = {r["run_id"]: t for t, r in facts["good"]}
    shown = [r for r in data["runs"] if r["job"] == "update" and (r["finished"] or r["started"]) >= start - validation.MARGIN]
    listed = []
    for r in shown:
        s = tied.get(r["run_id"])
        listed.append([r["run_id"], when(r["started"]), f"{slots[r['run_id']]:%m-%d %H:%M}" if r["run_id"] in slots else "not scheduled", r["status"],
                       s["run_id"] if s else "none", s["status"] if s else "—", f"{treated[s['run_id']]:,}" if s else 0])
    initial = "None found."
    if facts["initial"]:
        said = dict(ask(db, "SELECT run_id, message FROM market.runs WHERE run_id = ANY(%s)", [r["run_id"] for r in facts["initial"]]))
        size = ask(db, "SELECT count(*), sum(candles) FROM market.signal_work WHERE run_id = %s AND read", facts["initial"][1]["run_id"])[0]
        initial = table(["Run", "Job", "Tied to", "Started, UTC", "Ended, UTC", "Status", "What it said"],
                        [[r["run_id"], r["job"], r["for_run"] or "—", when(r["started"], True), when(r["finished"], True), r["status"], said[r["run_id"]] or "—"] for r in facts["initial"]])
        initial += f"\n\nSeries read: {size[0]}. Candles treated: {size[1] or 0:,}."
    ok = {"record as from zero": not wrong, "58 states": sum(s[3] for s in states) == 58, "only grows": blocked == 6, "explained": not incomplete}
    page.write_text(f"""# V2.3 evidence: the record and the daily job

Generated by `V2/02 Data Platform/market/signals_evidence.py`, read-only, on {when(now)} UTC. The 29 assets were chosen in 2026:
survivorship bias, no claim about the mandate. No price after a signal was looked at.

## Criterion 9: 48 hours of operation: {verdict}

What it asks for is in `validation.py`. Time alone is never enough. The seven-day test of the data is another one, and is not touched.

{table(["", ""], [["Signals activated", f"{when(activated)} UTC. It does not change"], ["Versions of signals.py", "; ".join(f"{v} since {when(t)}" for v, t in versions)],
    ["Window", f"{when(facts['start'])} to {when(facts['end'])} UTC, from {chosen}"], ["Scheduled runs in it", facts["scheduled"]],
    ["Of those, due by now / good", f"{facts['due']} / {len(facts['good'])}"], ["Nights in it, each brought within 30 minutes of the start of the day", facts["nights"]], ["Candles that closed, up to the last scheduled run due by now", facts["candles"]],
    ["Final, and treated by the run tied to the download that confirmed them", facts["treated"]], ["Live decisions among them", facts["live"]]])}

First run, where the window starts:

{initial}

Problems: {"none" if not problems else ""}
{chr(10).join(f"- {p}" for p in problems)}

{table(["Run", "Started, UTC", "Scheduled for, Costa Rica", "Download", "Run of its signals", "Signals", "Candles treated"], listed)}

## Criteria 3 and 6: the record

{stored:,} decisions in force in the record. Against a calculation from zero with the CSV files, in all their fields: {len(wrong)} different{": " + "; ".join(wrong[:10]) if wrong else ""}.
Tables where editing and deleting are refused by the database: {blocked} of 6. Their owner could remove that protection: it guards
against mistakes, not against him.

{table(["Origin", "Timeframe", "Side", "Recorded", "Signals"], counts)}

Later events: {", ".join(f"{n} {k}" for k, n in events) or "none"}. Binance has corrected {corrected} candles so far.

## Criteria 7, 8 and 14: what can be verified now

Signals: {", ".join(f"{n:,} {v}" for v, n in checks)}. Times that this changed for a series: {len(changed)}.
{table(["At, UTC", "Series", "Signals from", "Daily context from", "Days of volume"], [[when(a), f"{p} {tf}", when(o), when(d), n] for a, p, tf, o, d, n in changed[-20:]]) if changed else ""}

State of the 58 series:

{table(["Timeframe", "State", "Reason", "Series"], states)}

## Live decisions

{table(["Asset", "Timeframe", "Side", "State", "Verification", "Published, UTC", "Decided, UTC", "Run", "1D", "Warnings"], [[p, tf, side, st, v, when(a), when(b, True), r, x or "—", w or "—"] for p, tf, side, st, v, a, b, r, x, w in live]) if live else "None yet. The complete path is shown in the tests on a disposable database."}

## Criterion 11: the record by volume, year and asset

Issued / silenced / withdrawn. Monero apart. Every combination is in [{page.stem}_COUNTS.csv]({page.stem}_COUNTS.csv).

{year_table}

{asset_table}
""")
    print(f"{stored} decisions, {len(wrong)} different from zero. {ok}")
    print(f"48 hours: {verdict}. {facts['due']} runs due, {len(facts['good'])} good; {facts['candles']} candles, {facts['treated']} treated. Ends {facts['end'].astimezone(validation.HERE):%Y-%m-%d %H:%M} Costa Rica.")
    for p in problems:
        print("PROBLEM:", p)
    print("RESULT:", "FAILED" if verdict == "FAILED" or not all(ok.values()) else "OK" if verdict == "PASSED" else "NOT COMPLETE, NOTHING WRONG SO FAR")
    return 0 if verdict == "PASSED" and all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
