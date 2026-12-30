"""V2.3, criterion 9: did the signals work for 48 hours? No database here; signals_evidence.py reads the data.

It asks for proof and not for absence of errors. Passing needs all of this in a window of 48 hours:

  eligible  only the downloads that started in the window count, with their signals, and the run that opens it. What starts
            after the window repairs nothing and spoils nothing
  hours     the owner's Mac is on from 9:00 to 20:30, Costa Rica (his decision of 2026-12-29). The runs of the job outside those hours
            are exempt, and that list is fixed here before the window: nobody decides afterwards which one did not count
  night     every candle that closed while the Mac could be off is final, and treated by its signals, within 30 minutes of the first
            start of the day: the moment it was switched on or, if it was on already, the start of the first run after 6:00
  runs      each run of the day (DEMANDED) started within 30 minutes of its time, or was
            already going because the Mac had just been switched on, but never before the candle that it has to bring closed;
            it ended well, and has its own run of signals, tied to it by `for_run`, that ended well too
  order     each download and its signals follow one another in time: the download starts and ends, the signals start within
            ten minutes and end, all of it recorded, not in the future, and before the window closes. A download that starts
            in the window has until 30 minutes after it to finish with its signals. No two of them overlap
  candles   every 4h and daily candle of the 29 assets that closed in the window up to the time of the last scheduled run,
            whatever run took place, is final,
            and the run of signals that treated it is the one tied to the download that confirmed it
  series    each run of signals read the 58 series, the one that opens the window included
  signals   each live signal was decided by the run that treated its candle
  now       no series is out of date, and nothing recorded is in doubt

Being recent excuses nothing that has ended. Only a download that started less than 30 minutes ago and has not ended, or whose
signals have not, may wait; and while something waits the verdict cannot be PASSED.

A failed run in the window fails it, even if a later one repaired the data. Nothing counted is a failure as well.
The window starts in the first run of the version of signals.py in use, or in a later run named by hand. That run has to be
sound too.
"""
from datetime import datetime, timedelta, timezone

from install_job import TIMES
from punctuality import ASSETS, HERE, LENGTH

OPEN, CLOSE = (9, 0), (20, 30)                                            # hours in which the Mac is on
INSTALLED = (((7, 10), (9, 30), (10, 10), (14, 10), (18, 10)), ((9, 5), (9, 30), (10, 10), (14, 10), (18, 10)))      # today, and with H-1: install_job.TIMES has to be one of them
DEMANDED = ((9, 30), (10, 10), (14, 10), (18, 10))                        # 7:10 is exempt, and 9:05 only brings the night forward: `night` asks for its result
SCHEDULE = DEMANDED
NIGHTS = 2                                                                # a window that starts in the run of 10:10, or later that day, holds two
WINDOW, MARGIN, GAP = timedelta(hours=48), timedelta(minutes=30), timedelta(minutes=10)
SERIES = tuple((pair, tf) for pair, _ in ASSETS for tf in LENGTH)


def slots(start, end):
    """Scheduled runs after `start` and up to `end`."""
    day, out = start.astimezone(HERE).date(), []
    while day <= end.astimezone(HERE).date():
        out += [t for t in (datetime(day.year, day.month, day.day, h, m, tzinfo=HERE) for h, m in SCHEDULE) if start < t <= end]
        day += timedelta(days=1)
    return out


def closes(tf, start, end):
    """Closes of a timeframe after `start` and up to `end`, in UTC."""
    zero, length = datetime(2026, 1, 1, tzinfo=timezone.utc), LENGTH[tf]
    t = zero + ((start - zero) // length + 1) * length
    while t <= end:
        yield t
        t += length


def mornings(start, end):
    """9:00 of each day of the window whose night belongs to it."""
    day, out = start.astimezone(HERE).date(), []
    while day <= end.astimezone(HERE).date():
        t = datetime(day.year, day.month, day.day, *OPEN, tzinfo=HERE)
        out += [t] if start < t <= end else []
        day += timedelta(days=1)
    return out


def switched_on(morning, runs):
    """When the Mac was switched on that day, or None if there was no run. The day starts at 6:00, with the last close of the night.

    It is the boot, if it was of that day. If it was on or asleep, the start of the first run of the day: there is nothing else to count from."""
    first = min((r for r in runs if r["job"] == "update" and morning - timedelta(hours=3) <= r["started"] < morning + timedelta(hours=11, minutes=30)), key=lambda r: r["started"], default=None)
    if first is None:
        return None
    boot = first.get("boot")
    return boot if boot is not None and morning - timedelta(hours=3) <= boot <= first["started"] else first["started"]


def unsound(download, signals, close, now):
    """Why a download and the runs of signals tied to it are not a proof, in sentences. Empty: they are.

    close: by when both must have ended. It trusts no status alone: a good status with impossible times is no proof."""
    out = []
    if len(signals) != 1:
        out.append(f"run {download['run_id']} (update) has {'no' if not signals else 'more than one'} run of signals tied to it")
    for r in (download, *signals):
        name = f"run {r['run_id']} ({r['job']})"
        if r["status"] != "ok":
            out.append(f"{name} {'failed' if r['status'] == 'failed' else 'did not end'}")
        if r["finished"] is None:
            out.append(f"{name} has no time of ending")
        elif r["finished"] < r["started"]:
            out.append(f"{name} ends before it starts")
        elif r["finished"] > now:
            out.append(f"{name} is in the future")
        elif r["finished"] > close:
            out.append(f"{name} ended after the window closed")
    if len(signals) != 1:
        return out
    signals = signals[0]
    name = f"run {signals['run_id']} (signals)"
    if signals["run_id"] <= download["run_id"]:
        out.append(f"{name} was written down before the download that it is tied to")
    if download["finished"] is not None:
        if signals["started"] < download["finished"]:
            out.append(f"{name} started before its download ended")
        elif signals["started"] - download["finished"] > GAP:
            out.append(f"{name} started more than 10 minutes after its download ended")
    return out


def unfinished(download, signals):
    """Still working, and with nothing wrong so far: there is no proof to ask for yet."""
    runs = [download, *signals]
    if len(signals) > 1 or any(r["status"] not in ("ok", "running") for r in runs):
        return False
    return any(r["status"] == "running" for r in runs) or not signals


def judge(start, now, runs, work, candles, live, doubts):
    """(verdict, problems, facts). Verdict: PASSED, FAILED or NOT COMPLETE.

    runs: dicts run_id, job, for_run, started, finished, status.   work: dicts run_id, pair, tf, read, after, through.
    candles: {(pair, tf, opening): moment of the first second read, or None}.
    live: (pair, tf, side, opening, run that decided).   doubts: sentences on what is out of date now."""
    end, problems = start + WINDOW, []
    if tuple(TIMES) not in INSTALLED:
        problems.append("the schedule of install_job.py is not the approved one")
    done = slots(start, min(end, now - MARGIN))             # those whose 30 minutes are over
    inside = [r for r in runs if start < r["started"] <= end]
    updates = {r["run_id"]: r for r in runs if r["job"] == "update"}
    tied = {}
    for r in runs:
        if r["job"] == "signals" and r["for_run"] is not None:
            tied.setdefault(r["for_run"], []).append(r)
    waiting = []                                            # not ended yet, within its 30 minutes
    first = max((r for r in runs if r["job"] == "signals" and r["started"] <= start), key=lambda r: r["started"], default=None)
    # Only these can prove something: what started in the window, and the run that opens it
    eligible = {n: r for n, r in updates.items() if start < r["started"] <= end or first is not None and n == first["for_run"]}
    pairs = {}                                              # sound ones: {download: its signals}
    for n, r in eligible.items():
        why = unsound(r, tied.get(n, []), end + MARGIN, now)
        if not why:
            pairs[n] = tied[n][0]
        elif r in inside and unfinished(r, tied.get(n, [])) and now - r["started"] < MARGIN:
            waiting.append(n)
        elif r in inside:
            problems += why
    order = sorted(pairs, key=lambda n: updates[n]["started"])
    for a, b in zip(order, order[1:]):
        if updates[b]["started"] < pairs[a]["finished"]:
            problems.append(f"runs {a} and {b} (update) overlap")
    initial = None
    if first is None or first["for_run"] not in updates or first["finished"] is not None and first["finished"] < start:
        problems.append("the window does not start in a run of signals tied to its download")
    else:
        initial = (updates[first["for_run"]], first)
        if first["for_run"] not in pairs:
            problems += unsound(initial[0], tied[first["for_run"]], end + MARGIN, now)
    known = {r["run_id"] for n in updates for r in tied.get(n, [])}
    for r in inside:
        if r["job"] == "signals" and r["run_id"] not in known and r["status"] != "ok":
            if r["status"] == "running" and now - r["started"] < MARGIN:
                waiting.append(r["run_id"])
                continue
            problems.append(f"run {r['run_id']} (signals) {'failed' if r['status'] == 'failed' else 'did not end'}")
    good, used = [], set()
    for t in done:
        closed = max(closes("4h", t - timedelta(hours=5), t))
        found = [updates[n] for n in order if n not in used and closed <= updates[n]["started"] <= t + MARGIN and updates[n]["finished"] >= t]
        if found:
            good.append((t, found[0]))
            used.add(found[0]["run_id"])
        else:
            problems.append(f"no good run for {t:%m-%d %H:%M} Costa Rica")
    by_run = {}
    for w in work:
        by_run.setdefault(w["run_id"], []).append(w)
    behind = [s for r in inside if r["job"] == "update" for s in tied.get(r["run_id"], [])] + ([initial[1]] if initial else [])
    for r in {r["run_id"]: r for r in [*inside, *behind]}.values():
        if r["job"] == "signals" and r["status"] == "ok":              # without exception: it ended well, so it has its proof
            if r["for_run"] is None and any(w["read"] and w["through"] != w["after"] for w in by_run.get(r["run_id"], [])):
                problems.append(f"run {r['run_id']} (signals) treated candles and is not tied to a download")      # by hand, and it added something
            read = {(w["pair"], w["tf"]) for w in by_run.get(r["run_id"], []) if w["read"]}
            if read != set(SERIES):
                problems.append(f"run {r['run_id']} (signals) read {len(read & set(SERIES))} of {len(SERIES)} series")
    last = done[-1] if done else start                       # by the schedule: a late or missing run does not ask for less
    nights = [(m, switched_on(m, runs)) for m in mornings(start, last)]      # those whose candles are asked for
    first_treated, treated = {}, 0
    download_of = {s["run_id"]: updates[n] for n in eligible for s in tied.get(n, []) if s["status"] == "ok"}
    sound = {s["run_id"] for s in pairs.values()}
    ranges = {}
    for w in sorted(work, key=lambda w: w["run_id"]):
        if w["read"] and w["run_id"] in download_of:
            ranges.setdefault((w["pair"], w["tf"]), []).append(w)
    expected = [(pair, tf, t - LENGTH[tf]) for pair, tf in SERIES for t in closes(tf, start, last)]
    missing, wrong, slow = [], [], []
    for pair, tf, t in expected:
        confirmed = candles.get((pair, tf, t))
        run = next((w["run_id"] for w in ranges.get((pair, tf), []) if w["after"] is not None and w["after"] < t <= w["through"]), None)
        name = f"{pair} {tf} {t:%m-%d %H:%M}"
        if confirmed is None:
            missing.append(f"{name} is not final")
        elif confirmed < t + LENGTH[tf]:
            missing.append(f"{name} was final before it closed")
        elif run is None:
            missing.append(f"{name} was not treated by any run of signals")
        else:
            first_treated[pair, tf, t] = run
            download = download_of[run]
            if not download["started"] <= confirmed <= (download["finished"] or now):
                wrong.append(f"{name} was confirmed by another run than the one of its signals")
            elif run not in sound:
                missing.append(f"{name} was treated by run {run}, which is no proof")
            else:
                treated += 1
                closed = t + LENGTH[tf]
                morning = next((m for m, _ in nights if m - timedelta(hours=12, minutes=30) < closed <= m), None)
                if morning is not None:
                    on = dict(nights)[morning]
                    ready = max(confirmed, tied[download["run_id"]][0]["finished"])
                    if on is None or ready > on + MARGIN:
                        slow.append(f"{name}, of the night, was not ready 30 minutes after the Mac was switched on")
    problems += missing[:5] + ([f"and {len(missing) - 5} candles more"] if len(missing) > 5 else [])
    problems += [f"the window holds {len(mornings(start, slots(start, end)[-1]))} nights and {NIGHTS} are asked for: it has to start in the run of 10:10 or later"] if len(mornings(start, slots(start, end)[-1])) < NIGHTS else []
    problems += [f"no run on the day of {m:%m-%d}" for m, on in nights if on is None]
    problems += slow[:5] + ([f"and {len(slow) - 5} candles more of the night"] if len(slow) > 5 else [])
    problems += wrong[:5] + ([f"and {len(wrong) - 5} candles more, confirmed by another run"] if len(wrong) > 5 else [])
    for pair, tf, side, t, run in live:
        if (pair, tf, t) in first_treated and first_treated[pair, tf, t] != run:
            problems.append(f"{side} on {pair} {tf} {t:%m-%d %H:%M} was decided by run {run}, and its candle treated by {first_treated[pair, tf, t]}")
    problems += doubts
    if now >= end + MARGIN and not (good and treated):
        problems.append("nothing was treated: no activity is not a pass")
    facts = dict(initial=initial, start=start, end=end, scheduled=len(slots(start, end)), due=len(done), good=good, candles=len(expected), treated=treated, nights=len(nights),
                 live=sum((pair, tf, t) in first_treated for pair, tf, _, t, _ in live))
    return "FAILED" if problems else "NOT COMPLETE" if now < end + MARGIN or waiting else "PASSED", problems, facts
