"""V2.3, criterion 9: did the signals work for 48 hours? No database here; signals_evidence.py reads the data.

It asks for proof and not for absence of errors. Passing needs all of this in a window of 48 hours:

  eligible  only the downloads that started in the window count, with their signals, and the run that opens it. What starts
            after the window repairs nothing and spoils nothing
  schedule  the times really installed in launchd are one of the two approved lists, and have been the same since before the window
  hours     the owner's Mac is on from 9:00 to 20:30, Costa Rica (his decision of 2026-12-29). The installed runs outside those hours
            are exempt, and those inside are all asked for: it follows from the list, and nobody decides afterwards which one did not count
  night     every candle that closed while the Mac could be off is final, and treated by its signals, within 30 minutes of the start of
            the day, whatever the hour of that start: the first time that the Mac was switched on that day or, if it was on or asleep since another day, the first run after 6:00.
            Without evidence of when it was switched on, it fails
  runs      each run of the day started within 30 minutes of its time, or was already going because the Mac had just been switched on or
            had just woken up, but never before the candle that it has to bring closed;
            it ended well, and has its own run of signals, tied to it by `for_run`, that ended well too.
            It was started by launchd, which is what writes the log: the start that the log tells begins and ends with it, and well.
            The run that opens the window too.
            A download by hand repairs, and is not the run of any time, nor the one that opens the window
  attempts  every start of the job by launchd in the window ended well, exempt ones too, and also those that failed before the database
            knew of them: they are read in the log. One that ended well has its download, sound, in the database; one that found
            another working, had it there. At an exempt time, with the Mac on, there has to be a start: if not, nothing says what happened Since the Mac was last switched on, launchd counts as many starts as the log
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
import re
from datetime import datetime, timedelta, timezone

from install_job import TIMES
from punctuality import ASSETS, HERE, LENGTH

OPEN, CLOSE = (9, 0), (20, 30)                                            # hours in which the Mac is on
INSTALLED = (((7, 10), (9, 30), (10, 10), (14, 10), (18, 10)), ((9, 5), (9, 30), (10, 10), (14, 10), (18, 10)))      # today, and with H-1: what is installed has to be one of them


def demanded(times):
    """The runs that are asked for: all the installed ones inside the owner's hours. Today, all but 7:10; with H-1, the five."""
    return tuple(t for t in times if OPEN <= t <= CLOSE)


SCHEDULE = None                                                           # only the tests of the former rounds put another one here
NIGHTS = 2                                                                # whole ones. A window that starts in the run of 10:10, or later that day before 22:00, holds two
WINDOW, MARGIN, GAP = timedelta(hours=48), timedelta(minutes=30), timedelta(minutes=10)
RETRIES, PAUSE = 2, timedelta(seconds=60)                                  # those of update_market.py: test_validation.py compares them
SAME = timedelta(seconds=10)                                              # between the log and the database, about the same moment. In the real ones, 2 at most
NEVER = datetime(9999, 1, 1, tzinfo=timezone.utc)
SERIES = tuple((pair, tf) for pair, _ in ASSETS for tf in LENGTH)


def slots(start, end, times=TIMES, all_of_them=False):
    """Runs that are asked for after `start` and up to `end`. times: the installed ones. all_of_them: the exempt ones too."""
    schedule = times if all_of_them else SCHEDULE or demanded(times)
    day, out = start.astimezone(HERE).date(), []
    while day <= end.astimezone(HERE).date():
        out += [t for t in (datetime(day.year, day.month, day.day, h, m, tzinfo=HERE) for h, m in schedule) if start < t <= end]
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


def whole_nights(start, end):
    """Mornings of the nights whose three closes, 22:00, 2:00 and 6:00, are in the window."""
    return [m for m in mornings(start, end) if start < m - timedelta(hours=11)]


def switched_on(morning, runs, boots, attempts=()):
    """(when the Mac was switched on that day or None, what is missing to know it).

    The first boot of that day, of any hour, if it was before the first run after 6:00: `boots` are all of them, and each run says its own.
    An earlier start of the job in the log, after 6:00, counts too: the Mac was on, whatever boot came later. With none, it is counted from that run."""
    first = min((r for r in runs if r["job"] == "update" and morning - timedelta(hours=3) <= r["started"] < morning + timedelta(hours=11, minutes=30)), key=lambda r: r["started"], default=None)
    if first is None:
        return None, f"no run on the day of {morning:%m-%d}"
    own, midnight = first.get("boot"), morning.replace(hour=0, minute=0)
    if own is None or own > first["started"] or not boots or min(boots) > midnight:
        return None, f"nothing says when the Mac was switched on, the day of {morning:%m-%d}"
    others = list(boots)                                    # the list of the system has minutes, and the run seconds: one entry of its minute is the same boot, and any other counts
    if own.replace(second=0, microsecond=0) in others:
        others.remove(own.replace(second=0, microsecond=0))
    today = [b for b in (own, *others) if midnight <= b <= first["started"]]
    woke = [a["started"] for a in attempts if morning - timedelta(hours=3) <= a["started"] <= first["started"]]
    return min([first["started"], *today, *woke]), None


def without_a_word(start, end, times, boots, offs, attempts):
    """The exempt times when the Mac was on, or nothing says that it was off, and no start of the job is in the log within 30 minutes.
    A later one proves nothing of that time: it could have been made by hand, or by a session that began."""
    out, asked = [], slots(start, end, times)
    for t in slots(start, end, times, all_of_them=True):
        if t in asked:
            continue
        known = any(b < t for b in boots)                   # switched off, and not on again before that time. Of two things of the same minute nobody knows which came first
        off = known and any(x + timedelta(minutes=1) <= t and not any(x <= b < t for b in boots) for x in offs)      # it has minutes only: one of the very minute of the run can be from after it
        if not off and not any(t <= a["started"] <= t + MARGIN and not any(t <= b <= a["started"] for b in boots) for a in attempts):      # one of a later boot says nothing of what was there before it
            out.append(t)
    return out


def of_launchd(run, signals, attempts):
    """The start of the job, in its log, that made this download with its signals, or None if somebody made it by hand.

    The same work leaves the same times in the log and in the database: it begins and ends within seconds in both, and it ended well."""
    return next((a for a in attempts if a["result"] == "ok" and abs(a["started"] - run["started"]) <= SAME and abs(a["ended"] - signals["finished"]) <= SAME), None)


def log_attempts(text):
    """Each start of the job that its log tells: dicts started, ended, result ("ok", "failed", "busy" or None if it never ended).

    launchd writes there what the job prints. The lines of the download are in UTC, and the others in the clock of the Mac.
    A second beginning is the same start only if the job said that it would try again, waited its minute, and had tries left. An
    error without a time, of Python itself, is a start that died: of the one that was going or, with none, of another between the
    line before it, `started`, and the line after it, `until`."""
    out, now, waits, tries, last, lost = [], None, None, 0, None, None
    for line in text.splitlines():
        a, b = re.match(r"\[(\d{4}-\d\d-\d\dT[\d:.]+\+00:00)\] (.*)", line), re.match(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] (.*)", line)
        if not a and not b:
            if now is not None and line.startswith("Traceback"):
                now["result"], now, lost = "failed", None, out[-1]
            elif now is None and line.strip() and lost is None:
                lost = dict(started=last, until=NEVER, ended=None, result="failed")
                out.append(lost)
            continue
        t = datetime.fromisoformat(a[1]) if a else datetime.fromisoformat(b[1]).replace(tzinfo=HERE)
        if lost is not None and "until" in lost:
            lost |= dict(started=lost["started"] or t, until=t)
        last, lost = t, None
        said, begins = (a or b)[2], bool(a) and a[2].startswith("start,")
        if b and said.startswith("another update is running"):
            out.append(dict(started=t, ended=t, result="busy"))
            continue
        again = begins and waits is not None and tries < RETRIES and timedelta(seconds=-2) <= t - waits - PAUSE <= SAME
        if now is None or begins and not again:            # the former one died
            now, tries = dict(started=t, ended=None, result=None), 0
            out.append(now)
        tries += again
        waits = t if b and "trying again" in said else None if begins else waits
        if b and said.startswith("RESULT:"):
            now |= dict(ended=t, result="ok" if said.startswith("RESULT: OK") else "failed")
            now, waits = None, None
    for a in out:
        a["started"] = a["started"] or NEVER                # an error and nothing else in the whole log
    return out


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


def judge(start, now, runs, work, candles, live, doubts, attempts, installed, boots, offs, again, held):
    """(verdict, problems, facts). Verdict: PASSED, FAILED or NOT COMPLETE.

    runs: dicts run_id, job, for_run, started, finished, status.   work: dicts run_id, pair, tf, read, after, through.
    candles: {(pair, tf, opening): moment of the first second read, or None}.
    live: (pair, tf, side, opening, run that decided).   doubts: sentences on what is out of date now.
    attempts: of log_attempts().   installed: dict times, since, loaded, alike, runs, what launchd has.   boots, offs: every time that the Mac was switched on and off.
    again: {(pair, tf, opening): (moment of the second read of the values of now, of its first correction, of its last one)}, only of the corrected ones.
    held: like doubts, of the series with a correction of after the window. They are neither a failure of it nor left out: there is no verdict until they are gone."""
    end, problems = start + WINDOW, []
    times = tuple(sorted(installed["times"])) if installed else ()
    if times not in INSTALLED:
        problems.append("the schedule installed in launchd is not an approved one")
        times = INSTALLED[0]
    elif tuple(sorted(installed["loaded"])) != times:
        problems.append("launchd has not loaded the installed schedule")
    elif installed["since"] > start:
        problems.append("the schedule was installed after the window began: nothing says which one there was before")
    if installed and not installed["alike"]:
        problems.append("the installed job is not the one of install_job.py")
    if installed and boots and max(boots) <= end:           # since then, launchd and the log have to agree. Of the days before, launchd forgets
        told = sum(a.get("until", a["started"]) >= max(boots) for a in attempts)
        if installed["runs"] != told:
            problems.append(f"since the Mac was last switched on launchd counts {installed['runs']} starts of the job and its log tells {told}: one left no word, or the job was installed again")
    if times != tuple(TIMES):
        problems.append("the schedule of install_job.py is not the approved one that is installed")
    done = slots(start, min(end, now - MARGIN), times)      # those whose 30 minutes are over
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
    problems += [f"run {n} (update) and its signals took more than 30 minutes" for n in order if pairs[n]["finished"] - updates[n]["started"] > MARGIN]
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
        else:
            a = of_launchd(*initial, attempts)
            if a is None:
                problems.append("the run that opens the window was not started by launchd, or its log does not say that it ended well")
            else:
                early, began = sorted((a["started"], initial[0]["started"]))      # both, of the log and of the database, have to be of that time
                boot = initial[0].get("boot")
                if not (boot is not None and timedelta(0) <= initial[0]["started"] - boot <= MARGIN
                        or any(began <= t + MARGIN for t in slots(began - timedelta(days=1), early, times, all_of_them=True))):
                    problems.append("the run that opens the window is late: it is of no scheduled time and of no start of the session")
    working = [(updates[n], s) for n, s in pairs.items()]
    for a in attempts:
        if start < a["started"] <= end:
            name = f"the start of the job of {a['started'].astimezone(HERE):%m-%d %H:%M} Costa Rica"
            if a["result"] == "ok" and not any(of_launchd(u, s, [a]) for u, s in working):
                problems.append(f"{name} ended well, says its log, and has no sound run in the database")
            if a["result"] == "busy" and not any(u["started"] <= a["started"] <= s["finished"] for u, s in working):
                problems.append(f"{name} found another one working, says its log, and there is no sound run of that moment")
    problems += [f"nothing says what happened at {t:%m-%d %H:%M} Costa Rica: the Mac was on, or nothing says that it was off, and its log has no start" for t in without_a_word(start, min(end, now - MARGIN), times, boots, offs, attempts)]
    known = {r["run_id"] for n in updates for r in tied.get(n, [])}
    for r in inside:
        if r["job"] == "signals" and r["run_id"] not in known and r["status"] != "ok":
            if r["status"] == "running" and now - r["started"] < MARGIN:
                waiting.append(r["run_id"])
                continue
            problems.append(f"run {r['run_id']} (signals) {'failed' if r['status'] == 'failed' else 'did not end'}")
    for a in attempts:
        if start < a.get("until", a["started"]) and a["started"] <= end and a["result"] not in ("ok", "busy") and (a["result"] == "failed" or now - a["started"] >= MARGIN):
            problems.append(f"the start of the job of {a['started'].astimezone(HERE):%m-%d %H:%M} Costa Rica {'failed' if a['result'] else 'did not end'}, says its log{' (or later: that error has no hour)' if 'until' in a else ''}")
    first_of = {}                                           # the first start of each day: the Mac has just been switched on or has woken up
    for a in sorted(attempts, key=lambda a: a["started"]):
        first_of.setdefault(a["started"].astimezone(HERE).date(), a)

    def serves(run, t):
        """Started by launchd, and at its time; or before it only if it was the one of switching on or waking up."""
        a = of_launchd(run, pairs[run["run_id"]], attempts)
        if a is None:
            return False
        boot = run.get("boot")
        if max(a["started"], run["started"]) > t + MARGIN:
            return False
        return min(a["started"], run["started"]) >= t or a is first_of[a["started"].astimezone(HERE).date()] or boot is not None and timedelta(0) <= run["started"] - boot <= MARGIN
    good, used = [], set()
    for t in done:
        closed = max(closes("4h", t - timedelta(hours=5), t))
        found = [updates[n] for n in order if n not in used and closed <= updates[n]["started"] <= t + MARGIN and updates[n]["finished"] >= t and serves(updates[n], t)]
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
    nights = [(m, *switched_on(m, runs, boots, attempts)) for m in mornings(start, last)]      # those whose candles are asked for
    on = {m: t for m, t, _ in nights}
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
            elif (pair, tf, t) in again and not any(u["started"] <= again[pair, tf, t][0] <= u["finished"] and any(w["read"] and w["run_id"] == s["run_id"] and w["through"] >= t for w in ranges.get((pair, tf), [])) for u, s in working):
                missing.append(f"{name} was corrected, and no sound run confirmed its new values and treated them")
            elif run not in sound:
                missing.append(f"{name} was treated by run {run}, which is no proof")
            else:
                treated += 1
                closed = t + LENGTH[tf]
                morning = next((m for m in on if m - timedelta(hours=12, minutes=30) < closed <= m), None)
                if morning is not None:
                    ready = max(confirmed, tied[download["run_id"]][0]["finished"])
                    if on[morning] is not None and (pair, tf, t) in again and again[pair, tf, t][1] <= on[morning] + MARGIN:      # corrected before its limit: what counts are the new values
                        second, _, changed = again[pair, tf, t]
                        ready = max(ready, next(s["finished"] for u, s in working if u["started"] <= second <= u["finished"])) if changed <= on[morning] + MARGIN else NEVER      # and corrected again later: nobody knows if those of then were ready
                    if on[morning] is None or ready > on[morning] + MARGIN:
                        slow.append(f"{name}, of the night, was not ready 30 minutes after the Mac was switched on")
    problems += missing[:5] + ([f"and {len(missing) - 5} candles more"] if len(missing) > 5 else [])
    whole = len(whole_nights(start, slots(start, end, times)[-1]))
    problems += [f"the window holds {whole} whole nights and {NIGHTS} are asked for: it has to start in the run of 10:10, or later and before 22:00"] if whole < NIGHTS else []
    problems += [why for _, _, why in nights if why]
    problems += slow[:5] + ([f"and {len(slow) - 5} candles more of the night"] if len(slow) > 5 else [])
    problems += wrong[:5] + ([f"and {len(wrong) - 5} candles more, confirmed by another run"] if len(wrong) > 5 else [])
    for pair, tf, side, t, run in live:
        if (pair, tf, t) in first_treated and first_treated[pair, tf, t] != run:
            problems.append(f"{side} on {pair} {tf} {t:%m-%d %H:%M} was decided by run {run}, and its candle treated by {first_treated[pair, tf, t]}")
    problems += doubts
    if now >= end + MARGIN and not (good and treated):
        problems.append("nothing was treated: no activity is not a pass")
    facts = dict(held=held, initial=initial, start=start, end=end, scheduled=len(slots(start, end, times)), due=len(done), good=good, candles=len(expected), treated=treated, nights=len(whole_nights(start, last)),
                 live=sum((pair, tf, t) in first_treated for pair, tf, _, t, _ in live))
    return "FAILED" if problems else "NOT COMPLETE" if now < end + MARGIN or waiting or held else "PASSED", problems, facts
