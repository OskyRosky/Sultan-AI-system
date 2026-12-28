"""V2.3, criterion 9: did the signals work for 48 hours? No database here; signals_evidence.py reads the data.

It asks for proof and not for absence of errors. Passing needs all of this in a window of 48 hours:

  runs      each scheduled run (install_job.TIMES, the owner's schedule) started within 30 minutes of its time, or was
            already going because the Mac had just been switched on, ended well, and has its own run of signals, tied to it by `for_run`, that ended well too
  candles   every 4h and daily candle of the 29 assets that closed in the window up to the last scheduled run is final,
            and the run of signals that treated it is the one tied to the download that confirmed it
  series    each run of signals read the 58 series
  signals   each live signal was decided by the run that treated its candle
  now       no series is out of date, and nothing recorded is in doubt

A failed run in the window fails it, even if a later one repaired the data. Nothing counted is a failure as well.
The window starts with the first run of the version of signals.py in use, or with a later run named by hand.
"""
from datetime import datetime, timedelta, timezone

from install_job import TIMES
from punctuality import ASSETS, HERE, LENGTH

WINDOW, MARGIN = timedelta(hours=48), timedelta(minutes=30)
SERIES = tuple((pair, tf) for pair, _ in ASSETS for tf in LENGTH)


def slots(start, end):
    """Scheduled runs after `start` and up to `end`."""
    day, out = start.astimezone(HERE).date(), []
    while day <= end.astimezone(HERE).date():
        out += [t for t in (datetime(day.year, day.month, day.day, h, m, tzinfo=HERE) for h, m in TIMES) if start < t <= end]
        day += timedelta(days=1)
    return out


def closes(tf, start, end):
    """Closes of a timeframe after `start` and up to `end`, in UTC."""
    zero, length = datetime(2026, 1, 1, tzinfo=timezone.utc), LENGTH[tf]
    t = zero + ((start - zero) // length + 1) * length
    while t <= end:
        yield t
        t += length


def judge(start, now, runs, work, candles, live, doubts):
    """(verdict, problems, facts). Verdict: PASSED, FAILED or NOT COMPLETE.

    runs: dicts run_id, job, for_run, started, finished, status.   work: dicts run_id, pair, tf, read, after, through.
    candles: {(pair, tf, opening): moment of the first second read, or None}.
    live: (pair, tf, side, opening, run that decided).   doubts: sentences on what is out of date now."""
    end, problems = start + WINDOW, []
    done = slots(start, min(end, now - MARGIN))             # those whose 30 minutes are over
    inside = [r for r in runs if start < r["started"] <= end + MARGIN]
    updates = {r["run_id"]: r for r in runs if r["job"] == "update"}
    tied = {}
    for r in runs:
        if r["job"] == "signals" and r["for_run"] is not None:
            tied.setdefault(r["for_run"], []).append(r)
    for r in inside:
        if r["status"] == "failed" or r["status"] == "running" and now - r["started"] > MARGIN:
            problems.append(f"run {r['run_id']} ({r['job']}) {'failed' if r['status'] == 'failed' else 'did not end'}")
        if r["job"] == "update" and r["status"] == "ok" and not any(s["status"] == "ok" for s in tied.get(r["run_id"], [])) and now - r["started"] > MARGIN:
            problems.append(f"run {r['run_id']} (update) has no run of signals tied to it")
    good, used = [], set()
    for t in done:
        found = [r for r in updates.values() if r["started"] <= t + MARGIN and r["finished"] is not None and r["finished"] >= t and r["run_id"] not in used and r["status"] == "ok"
                 and any(s["status"] == "ok" for s in tied.get(r["run_id"], []))]
        if found:
            good.append((t, found[0]))
            used.add(found[0]["run_id"])
        else:
            problems.append(f"no good run for {t:%m-%d %H:%M} Costa Rica")
    by_run = {}
    for w in work:
        by_run.setdefault(w["run_id"], []).append(w)
    for r in inside:
        if r["job"] == "signals" and r["status"] == "ok":
            if r["for_run"] is None and any(w["read"] and w["through"] != w["after"] for w in by_run.get(r["run_id"], [])):
                problems.append(f"run {r['run_id']} (signals) treated candles and is not tied to a download")      # by hand, and it added something
            read = {(w["pair"], w["tf"]) for w in by_run.get(r["run_id"], []) if w["read"]}
            if read != set(SERIES):
                problems.append(f"run {r['run_id']} (signals) read {len(read & set(SERIES))} of {len(SERIES)} series")
    last = max((r["started"] for _, r in good), default=start)
    first_treated, treated = {}, 0
    signal_runs = {r["run_id"]: r for r in runs if r["job"] == "signals" and r["status"] == "ok"}
    ranges = {}
    for w in sorted(work, key=lambda w: w["run_id"]):
        if w["read"] and w["run_id"] in signal_runs:
            ranges.setdefault((w["pair"], w["tf"]), []).append(w)
    expected = [(pair, tf, t - LENGTH[tf]) for pair, tf in SERIES for t in closes(tf, start, last)]
    missing, wrong = [], []
    for pair, tf, t in expected:
        confirmed = candles.get((pair, tf, t))
        run = next((w["run_id"] for w in ranges.get((pair, tf), []) if w["after"] is not None and w["after"] < t <= w["through"]), None)
        name = f"{pair} {tf} {t:%m-%d %H:%M}"
        if confirmed is None:
            missing.append(f"{name} is not final")
        elif run is None:
            missing.append(f"{name} was not treated by any run of signals")
        else:
            first_treated[pair, tf, t] = run
            download = updates.get(signal_runs[run]["for_run"])
            if download is None or not (download["started"] <= confirmed <= (download["finished"] or now)):
                wrong.append(f"{name} was confirmed by another run than the one of its signals")
            else:
                treated += 1
    problems += missing[:5] + ([f"and {len(missing) - 5} candles more"] if len(missing) > 5 else [])
    problems += wrong[:5] + ([f"and {len(wrong) - 5} candles more, confirmed by another run"] if len(wrong) > 5 else [])
    for pair, tf, side, t, run in live:
        if (pair, tf, t) in first_treated and first_treated[pair, tf, t] != run:
            problems.append(f"{side} on {pair} {tf} {t:%m-%d %H:%M} was decided by run {run}, and its candle treated by {first_treated[pair, tf, t]}")
    problems += doubts
    if now >= end + MARGIN and not (good and treated):
        problems.append("nothing was treated: no activity is not a pass")
    facts = dict(start=start, end=end, scheduled=len(slots(start, end)), due=len(done), good=good, candles=len(expected), treated=treated,
                 live=sum((pair, tf, t) in first_treated for pair, tf, _, t, _ in live))
    return "FAILED" if problems else "NOT COMPLETE" if now < end + MARGIN else "PASSED", problems, facts
