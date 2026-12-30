"""V2.3 evidence from the owner's database: criteria 3, 6, 8, 9, 10 and 11.

  poetry run python "V2/02 Data Platform/market/signals_evidence.py"
  poetry run python "V2/02 Data Platform/market/signals_evidence.py" --from RUN --window N     another start, in its own file

Read-only: the session cannot write in the database. It writes V2/99 History/V2_3_OPERATION_WINDOW_N.md and the counts. No network.
From the Mac it reads the log of the job, the schedule installed in launchd and the list of times that it was switched on.
What the 48 hours ask for is in validation.py.
"""
import fcntl
import hashlib
import os
import plistlib
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone

import pandas as pd

import install_job
import load_market as market
import signals as G
import validation
from check_signals import amounts, breakdown, signals_of
from check_structure import HERE, SPOT, table
from install_job import LOG, NAME, PLIST
from load_market import CSV


ORIGINS = ("live", "historical")
FORMER = {8: 1, 10: 2}                                                     # the runs that opened windows 1 and 2, that stay failed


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
    """The record against a calculation from the CSV files and nothing else, with each origin apart. Returns ({origin: decisions}, {origin: differences}).

    A difference is of the origin of its decision; one that should be there and is not, of the one that its publication would give it."""
    through = {(p, tf): t for p, tf, t in ask(db, "SELECT pair, timeframe, through FROM market.signal_inputs")}
    stored, origin, began = {}, {}, ask(db, "SELECT at FROM market.signal_start")[0][0]
    for *r, of in ask(db, f"SELECT pair, timeframe, side, open_time, state, {', '.join(G.VALUES)}, origin FROM market.signals_recorded('infinity') WHERE state <> 'withdrawn'"):
        stored[tuple(r[:4])] = (r[4], dict(zip(G.VALUES, r[5:])))
        origin[tuple(r[:4])] = of
    count, wrong = {o: sum(x == o for x in origin.values()) for o in ORIGINS}, {o: [] for o in ORIGINS}
    for pair in SPOT:
        two = signals_of(pair, candles(pair, "4h", through[pair, "4h"]), candles(pair, "1d", through[pair, "1d"]), amounts(pair, through[pair, "1d"]))
        for tf, valid in zip(("1d", "4h"), two):
            mine = {k[2:]: v for k, v in stored.items() if k[:2] == (pair, tf)}
            for side, t in sorted({*valid, *mine}):
                if valid.get((side, t)) != mine.get((side, t)):
                    wrong[origin.get((pair, tf, side, t), "live" if t + G.LENGTH[tf] > began else "historical")].append(f"{pair} {tf} {side} {when(t)}")
    return count, wrong


def doubts(db):
    """What is out of date at this moment: (pair, timeframe, sentence)."""
    out = [(p, tf, reason) for p, tf, reason in ask(db, "SELECT pair, timeframe, reason FROM market.signals_now WHERE state = 'no definitive reading' ORDER BY 1, 2")]
    out += [(p, tf, "its last candle is not the last one that closed") for p, tf in ask(db, "SELECT pair, timeframe FROM market.signals_now WHERE state <> 'no definitive reading' AND NOT up_to_date ORDER BY 1, 2")]
    out += [(p, tf, f"{n} {o} signals are not fully verified") for o, p, tf, n in ask(db, "SELECT origin, pair, timeframe, count(*) FROM market.signals_today WHERE verification <> 'verified' GROUP BY 1, 2, 3 ORDER BY 1, 2, 3")]
    return [(p, tf, f"{p} {tf}: {text}") for p, tf, text in out]


def installed():
    """What launchd has: the times of its file and since when that file is the same, and the times that it has loaded. None if it is not installed."""
    if not PLIST.is_file():
        return None
    file, mine = plistlib.loads(PLIST.read_bytes()), install_job.plist()
    entries = file.get("StartCalendarInterval", [])
    times = [hour_minute(x) for x in (entries if isinstance(entries, list) else [entries])]
    for x in (file, mine):                                                 # all the rest of it, the Python of the project included, that is the one running this
        x.pop("StartCalendarInterval", None)
    said = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{NAME}"], capture_output=True, text=True, timeout=20).stdout
    alike = file == mine and same_job(said, mine) and re.findall(r"^\tpath = (.+)$", said, re.M) == [str(PLIST)]      # loaded from this very file
    return dict(times=times, since=datetime.fromtimestamp(PLIST.stat().st_mtime, timezone.utc), loaded=loaded(said), alike=alike, runs=next((int(n) for n in re.findall(r"^\s*runs = (\d+)$", said, re.M)), None))


def hour_minute(x):
    """(hour, minute) of an entry of the schedule, or (-1, -1), that is in no approved list, if it says anything else: some days only, for instance."""
    good = set(x) == {"Hour", "Minute"} and all(type(v) is int for v in x.values())
    return (int(x["Hour"]), int(x["Minute"])) if good else (-1, -1)


def same_job(text, plist):
    """Whether what launchd has loaded, in the words of `launchctl print`, is the job of this plist: program, arguments, folder and log."""
    says = lambda k: re.findall(rf"^\t{k} = (.+)$", text, re.M)  # noqa: E731
    arguments = [[x.strip() for x in block.strip("\n").split("\n")] for block in re.findall(r"^\targuments = \{\n(.*?)^\t\}", text, re.M | re.S)]
    return only_by_the_calendar(text, plist) and (arguments, says("program"), says("working directory"), says("stdout path"), says("stderr path")) == \
        ([plist["ProgramArguments"]], [plist["ProgramArguments"][0]], [plist["WorkingDirectory"]], [plist["StandardOutPath"]], [plist["StandardErrorPath"]])


# All that `launchctl print` says of this job, at rest and while it works. Of what is not here nobody has looked at what it does, so the job is not accepted with it.
KEYS = set("""active count|path|type|state|program|arguments|working directory|stdout path|stderr path|inherited environment|default environment|environment|domain|asid|minimum runtime|exit timeout|runs|last exit code
last exit reason|last terminating signal|event triggers|event channels|resource coalition|jetsam coalition|spawn type|jetsam priority|jetsam memory limit (active)|jetsam memory limit (inactive)|jetsamproperties category
jetsam thread limit|cpumon|properties|pid|immediate reason|forks|execs|initialized|trampolined|started suspended|proxy started suspended|checked allocations|checked allocations reason|checked allocations flags|job state
exponential throttling grace limit|base minimum runtime""".replace("\n", "|").split("|"))
PROPERTIES = {"runatload", "inferred program", "system service", "managed LWCR", "has LWCR", "tle system", "exponential throttling", "partial import"}
VARIABLES = {"environment": {"OSLogRateLimit", "XPC_SERVICE_NAME"}, "default environment": {"PATH"}, "inherited environment": {"SSH_AUTH_SOCK"}}


def only_by_the_calendar(text, plist):
    """Whether what is loaded has nothing else: neither another thing that starts it, like an interval, a file, a port or an event, nor another way of running, like a variable."""
    streams, keys = re.findall(r"^\s*stream = (.+)$", text, re.M), re.findall(r"^\t([^\s=][^=\n]*?) = ", text, re.M)
    said = {x.strip() for x in " | ".join(re.findall(r"^\tproperties = (.+)$", text, re.M)).split("|")}
    around = {k: {x.split(" => ")[0].strip() for x in block.strip("\n").split("\n")} for k, block in re.findall(r"^\t((?:inherited |default )?environment) = \{\n(.*?)^\t\}", text, re.M | re.S)}
    return (set(keys) <= KEYS and len(keys) == len(set(keys)) and said <= PROPERTIES and ("runatload" in said) == bool(plist.get("RunAtLoad")) and "\tminimum runtime = 10\n" in text
            and set(streams) == {"com.apple.launchd.calendarinterval"} and len(streams) == len(re.findall(r"descriptor = \{", text)) and not re.search(r"keepalive = (?!0$)", text, re.M)
            and set(around) == set(VARIABLES) and all(around[k] <= VARIABLES[k] for k in around) and "PATH => /usr/bin:/bin:/usr/sbin:/sbin\n" in text)


def loaded(text):
    """The times in the words of `launchctl print`, where every number is text."""
    return [hour_minute({k: int(v) if v.isdigit() else v for k, v in re.findall(r'"([^"]+)" => (\S+)', block)}) for block in re.findall(r"descriptor = \{(.*?)\}", text, re.S)]


def boots(text, now, what="reboot"):
    """Every time that the Mac was switched on, or off with what="shutdown", in the words of `last reboot`: newest first, with minutes and without the year."""
    out, before = [], now
    for month, day, hour, minute in re.findall(rf"^{what} time\s+\w{{3}} (\w{{3}})\s+(\d+) (\d\d):(\d\d)", text, re.M):
        for year in (before.year, before.year - 1):
            try:
                t = datetime.strptime(f"{year} {month} {day} {hour}:{minute}", "%Y %b %d %H:%M").replace(tzinfo=validation.HERE)
            except ValueError:                             # 29 February of another year
                continue
            if t <= before:
                out.append(t)
                before = t
                break
    return out


def as_it_was(rows):
    """({candle: second read}, {corrected candle: (second read of its new values, first correction, last one)}), as they were when the window ended.

    rows: (pair, timeframe, opening, second read of the values of now, the first one ever, first and last correction before the end, corrected later). A correction
    after the end changes nothing of the window, with its second read or still without it. One corrected before and again after is given without its
    second read, because the one of the values in between is not kept: it fails."""
    final, again = {}, {}
    for pair, tf, t, confirmed, first, before, last, later in rows:
        final[pair, tf, t] = None if before and later else first if later or confirmed is not None else None
        if before and not later and confirmed is not None:
            again[pair, tf, t] = confirmed, before, last
    return final, again


def gather(db, start):
    """What validation.judge() needs."""
    names = ("run_id", "job", "for_run", "started", "finished", "status", "boot")
    runs = [dict(zip(names, r)) for r in ask(db, "SELECT run_id, job, for_run, started_at, finished_at, status, boot_at FROM market.runs WHERE job IN ('update', 'signals') "
                                                 "AND started_at > %s - interval '1 day' ORDER BY 1", start)]
    work = [dict(zip(("run_id", "pair", "tf", "read", "after", "through"), r)) for r in ask(db, "SELECT run_id, pair, timeframe, read, after_open, through FROM market.signal_work")]
    # When a correction could be seen. The engine of now keeps only when its load began, some seconds before; with the correction proposed for it, candle_loads has it
    kept = ask(db, "SELECT to_regclass('market.candle_loads') IS NOT NULL")[0][0]
    seen, loads = ("COALESCE(l.visible_at, x.replaced_at)", "LEFT JOIN market.candle_loads l ON (l.run_id, l.saved_at) = (x.replaced_by, x.replaced_at)") if kept else ("x.replaced_at", "")
    corrected = f"FROM market.candle_changes x {loads} WHERE (x.pair, x.market, x.timeframe, x.open_time) = (c.pair, c.market, c.timeframe, c.open_time) AND {seen}"
    end = start + validation.WINDOW
    rows = ask(db, f"SELECT c.pair, c.timeframe, c.open_time, c.confirmed_at, c.first_confirmed_at, (SELECT min({seen}) {corrected} <= %s), (SELECT max({seen}) {corrected} <= %s), EXISTS (SELECT 1 {corrected} > %s) FROM market.candles c "
                   "WHERE c.open_time > %s - interval '3 days'", end, end, end, start)
    final, again = as_it_was(rows)
    touched = {(r[0], tf) for r in rows if r[7] for tf in ((r[1],) if r[1] == "4h" else ("4h", "1d"))}      # a daily candle is also of the context and of the volume of 4h
    said_now = doubts(db)
    live = ask(db, "SELECT pair, timeframe, side, open_time, run_id FROM market.signals WHERE origin = 'live' AND position('after a correction' IN warnings) = 0")
    text = LOG.read_text(encoding="utf-8", errors="replace") if LOG.is_file() else ""
    said = subprocess.run(["last", "reboot", "shutdown"], capture_output=True, text=True, timeout=20, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}).stdout
    return dict(start=start, runs=runs, work=work, candles=final, live=live, doubts=[x for p, tf, x in said_now if (p, tf) not in touched], held=[x for p, tf, x in said_now if (p, tf) in touched], attempts=validation.log_attempts(text), installed=installed(),
                boots=boots(said, datetime.now(validation.HERE)), offs=boots(said, datetime.now(validation.HERE), "shutdown"), again=again)


def target(args):
    """Where it is written. Windows 1 and 2 stay as they are, failed: another window has its own file, and never writes over one of them."""
    n = args[args.index("--window") + 1] if "--window" in args else ""
    if not n.isdigit() or int(n) < 3:
        sys.exit("Say which window it is, with --window N, from 3 on")
    page = HERE / f"V2_3_OPERATION_WINDOW_{int(n)}.md"
    if final(page):
        sys.exit(f"{page.name} has its verdict already and stays as it is")
    return page


FIELD = re.compile(r"^- Verdict: (PASSED|FAILED|NOT COMPLETE), (final|not final)$", re.M)


def final(page):
    """Whether the page has its last verdict: by its own field, that has to be the first one of its kind, and nothing else of its text."""
    found = FIELD.search(page.read_text(encoding="utf-8")) if page.exists() else None
    return bool(page.exists() and (found is None or found[2] == "final"))      # a page that cannot be understood is not written over


RUN = re.compile(r"^- Opening run: (\d+)$", re.M)


def refused(page, run):
    """Why this window cannot be written there, or None."""
    if final(page):
        return f"{page.name} has its verdict already and stays as it is"
    if run in FORMER:
        return f"run {run} opened window {FORMER[run]}, that stays failed"
    for other in page.parent.glob("V2_3_OPERATION_WINDOW_*.md"):           # one window for each opening run
        found = RUN.search(other.read_text(encoding="utf-8"))
        if other != page and found and int(found[1]) == run:
            return f"run {run} opens another window already: {other.name}"
    found = RUN.search(page.read_text(encoding="utf-8")) if page.exists() else None
    if page.exists() and (found is None or int(found[1]) != run):
        return f"{page.name} is of another window: it opens with run {found[1] if found else 'unknown'}, and not with {run}"
    return None


def save(page, text, counts, last, run):
    """Page and counts, as one. The counts have their fingerprint in their name and are there before the page that names them; the page is
    put in one move, and only then the counts of the page before go away. Stopped at any point, the page that is there has its counts.

    One process at a time, and what is there is looked at again with the lock taken. `last`: this is the final one. run: the one that opens it."""
    mark = hashlib.sha256(counts.encode()).hexdigest()
    csv = page.with_name(f"{page.stem}_COUNTS-{mark[:12]}.csv")
    text = text.replace("{COUNTS_SHA}", mark).replace("{COUNTS}", csv.name)
    if not (FIELD.search(text) and RUN.search(text) and int(RUN.search(text)[1]) == run and csv.name in text):
        raise ValueError("the page does not say its verdict, its run or its counts")
    lock = os.open(page.parent, os.O_RDONLY)                               # the folder itself: no file is left behind
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if refused(page, run):
            sys.exit(refused(page, run))
        for path, content in ((csv, counts), (page, text)):
            part = path.with_name(path.name + ".part")
            part.write_text(content, encoding="utf-8")
            part.chmod(0o444 if last else 0o644)
            os.replace(part, path)
        for old in page.parent.glob(f"{page.stem}_COUNTS-*.csv"):
            if old != csv:
                old.unlink()
    finally:
        os.close(lock)


def apart(rows):
    """rows: (origin, what, n). A table with a line for each origin, so that no sum joins the live ones with the historical ones."""
    if {o for o, _, _ in rows} - {"live", "historical"}:
        raise ValueError("a signal of another origin")
    return table(["Origin", "Total", "Which"], [[o, f"{sum(n for x, _, n in rows if x == o):,}", ", ".join(f"{n:,} {w}" for x, w, n in rows if x == o) or "none"] for o in ("live", "historical")])


def by_origin(cells):
    """cells: {(asset, timeframe, side, year, volume, state, origin): n}. The tables of each origin apart, and the CSV with its column."""
    parts, lines = [], []
    for origin in ("live", "historical"):
        mine = {k[:6]: n for k, n in cells.items() if k[6] == origin}
        years, assets, text = breakdown(mine)
        head, *rows = text.splitlines()
        lines += ([f"origin,{head}"] if not lines else []) + [f"{origin},{r}" for r in rows]
        parts.append(f"### {origin.capitalize()}\n\n" + (f"{years}\n\n{assets}" if mine else "None."))
    if sum(cells.values()) != sum(n for k, n in cells.items() if k[6] in ("live", "historical")):
        raise ValueError("a signal of another origin")
    return "\n\n".join(parts), "\n".join(lines) + "\n"


def in_window(cells):
    """The lines of the counts of the live decisions published in the window, that go before those of the whole record, with their own word."""
    _, lines = by_origin(cells)
    return lines.splitlines()


def main():
    page = target(sys.argv)
    db = market.connect()
    db.set_session(readonly=True)
    now = datetime.now(timezone.utc)
    activated = ask(db, "SELECT at FROM market.signal_start")[0][0]
    versions = ask(db, "SELECT version, at FROM market.signal_versions ORDER BY 1")
    start, chosen = dict(versions)[G.VERSION], "the first run of the version in use"
    run = (ask(db, "SELECT run_id FROM market.runs WHERE job = 'signals' AND started_at <= %s ORDER BY started_at DESC LIMIT 1", start) or [(0,)])[0][0]
    if "--from" in sys.argv:
        run = int(sys.argv[sys.argv.index("--from") + 1])
        found = ask(db, "SELECT finished_at FROM market.runs WHERE run_id = %s AND job = 'signals' AND status = 'ok' AND finished_at > %s", run, start)
        if not found:
            sys.exit(f"Run {run} is not a good run of signals of the version in use")
        start, chosen = found[0][0], f"run {run}, chosen by hand"
    if refused(page, run):
        sys.exit(refused(page, run))
    data = gather(db, start)
    verdict, problems, facts = validation.judge(now=now, **data)
    counts = ask(db, "SELECT origin, timeframe, side, recorded_state, count(*) FROM market.signals_today GROUP BY 1, 2, 3, 4 ORDER BY 1 DESC, 2 DESC, 3 DESC, 4")
    events = ask(db, "SELECT s.origin, e.kind, count(*) FROM market.signal_events e JOIN market.signals s USING (signal_id) GROUP BY 1, 2 ORDER BY 1, 2")
    checks = ask(db, "SELECT origin, verification, count(*) FROM market.signals_today GROUP BY 1, 2 ORDER BY 1, 2")
    changed = ask(db, "SELECT at, pair, timeframe, own_from, daily_from, cardinality(volume_days) FROM market.signal_validity ORDER BY validity_id")
    live = ask(db, """SELECT t.pair, t.timeframe, t.side, t.state, t.verification, t.published_at, t.decided_at, s.run_id, t.daily_context, t.warnings
                      FROM market.signals_today t JOIN market.signals s USING (signal_id) WHERE t.origin = 'live' ORDER BY t.published_at, t.pair""")
    states = ask(db, "SELECT timeframe, state, regexp_replace(reason, ', [0-9.]+ times the mean', ''), count(*) FROM market.signals_now GROUP BY 1, 2, 3 ORDER BY 1 DESC, 4 DESC")
    blocked = ask(db, "SELECT count(*) FROM pg_trigger WHERE tgname = 'only_add' AND tgenabled = 'O'")[0][0]
    incomplete = ask(db, "SELECT count(*) FROM market.signals WHERE position('not yet estimated' IN explanation) = 0 OR (warnings <> '' AND position(warnings IN explanation) = 0)")[0][0]
    cells = {(p, tf, side, y, note, st, origin): n for p, tf, side, y, note, st, origin, n in ask(db, "SELECT pair, timeframe, side, extract(year FROM open_time AT TIME ZONE 'UTC')::int, recorded_volume_note, "
             "recorded_state, origin, count(*) FROM market.signals_today GROUP BY 1, 2, 3, 4, 5, 6, 7")}
    parts, lines = by_origin(cells)
    mine = {k: n for k, n in ((r[:7], r[7]) for r in ask(db, "SELECT pair, timeframe, side, extract(year FROM open_time AT TIME ZONE 'UTC')::int, recorded_volume_note, recorded_state, origin, count(*) "
            "FROM market.signals_today WHERE origin = 'live' AND published_at > %s AND published_at <= %s GROUP BY 1, 2, 3, 4, 5, 6, 7", facts["start"], facts["end"]))}
    window, record = in_window(mine), lines.splitlines()
    lines = "\n".join([f"scope,{record[0]}", *(f"window,{x}" for x in window[1:]), *(f"whole record,{x}" for x in record[1:])]) + "\n"
    stored, wrong = from_zero(db)
    different = sum(map(len, wrong.values()))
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
    ok = {"record as from zero": not different, "58 states": sum(s[3] for s in states) == 58, "only grows": blocked == 6, "explained": not incomplete}
    ended = verdict != "NOT COMPLETE" and now >= facts["end"] + validation.MARGIN
    save(page, f"""# V2.3 evidence: the record and the daily job

- Verdict: {verdict}, {"final" if ended else "not final"}
- Opening run: {run}
- Counts: [{{COUNTS}}]({{COUNTS}}), SHA-256 `{{COUNTS_SHA}}`

Generated by `V2/02 Data Platform/market/signals_evidence.py`, read-only, on {when(now)} UTC. The 29 assets were chosen in 2026:
survivorship bias, no claim about the mandate. No price after a signal was looked at.

## Criterion 9: 48 hours of operation: {verdict}

What it asks for is in `validation.py`. Time alone is never enough. The seven-day test of the data is another one, and is not touched.

{table(["", ""], [["Signals activated", f"{when(activated)} UTC. It does not change"], ["Versions of signals.py", "; ".join(f"{v} since {when(t)}" for v, t in versions)],
    ["Window", f"{when(facts['start'])} to {when(facts['end'])} UTC, from {chosen}"], ["Scheduled runs in it", facts["scheduled"]],
    ["Of those, due by now / good", f"{facts['due']} / {len(facts['good'])}"], ["Schedule installed in launchd, Costa Rica", ", ".join(f"{h}:{m:02d}" for h, m in sorted(data["installed"]["times"])) + f". The same since {when(data['installed']['since'])} UTC" if data["installed"] else "none"],
    ["Starts of the job since the Mac was last switched on, by launchd", f"{data['installed']['runs']}, since {when(max(data['boots'], default=None))} Costa Rica" if data["installed"] else "—"],
    ["Starts of the job by launchd in it, by its log", ", ".join(f"{n} {k or 'without end'}" for k, n in Counter(a["result"] for a in data["attempts"] if facts["start"] < a["started"] <= facts["end"]).items()) or "none"],
    ["Whole nights in it, each brought within 30 minutes of the start of the day", facts["nights"]], ["Candles that closed, up to the last scheduled run due by now", facts["candles"]],
    ["Final, and treated by the run tied to the download that confirmed them", facts["treated"]], ["Live decisions among them", facts["live"]]])}

First run, where the window starts:

{initial}

Problems: {"none" if not problems else ""}
{chr(10).join(f"- {p}" for p in problems)}

Waiting, in a series that Binance corrected after the window; there is no PASSED while there is any: {"none" if not facts["held"] else ""}
{chr(10).join(f"- {p}" for p in facts["held"])}

{table(["Run", "Started, UTC", "Scheduled for, Costa Rica", "Download", "Run of its signals", "Signals", "Candles treated"], listed)}

## Criteria 3 and 6: the record

The decisions in force in the record, against a calculation from zero with the CSV files, in all their fields:

{table(["Origin", "Decisions", "Different", "Which"], [[o, f"{stored[o]:,}", len(wrong[o]), "; ".join(wrong[o][:10]) or "—"] for o in ORIGINS])}

Tables where editing and deleting are refused by the database: {blocked} of 6. Their owner could remove that protection: it guards
against mistakes, not against him.

{table(["Origin", "Timeframe", "Side", "Recorded", "Signals"], counts)}

Later events:

{apart(events)}

Binance has corrected {corrected} candles so far.

## Criteria 7, 8 and 14: what can be verified now

{apart(checks)}

Times that this changed for a series: {len(changed)}.
{table(["At, UTC", "Series", "Signals from", "Daily context from", "Days of volume"], [[when(a), f"{p} {tf}", when(o), when(d), n] for a, p, tf, o, d, n in changed[-20:]]) if changed else ""}

State of the 58 series:

{table(["Timeframe", "State", "Reason", "Series"], states)}

## Live decisions

{table(["Asset", "Timeframe", "Side", "State", "Verification", "Published, UTC", "Decided, UTC", "Run", "1D", "Warnings"], [[p, tf, side, st, v, when(a), when(b, True), r, x or "—", w or "—"] for p, tf, side, st, v, a, b, r, x, w in live]) if live else "None yet. The complete path is shown in the tests on a disposable database."}

## Criterion 11: the record by volume, year and asset

Issued / silenced / withdrawn, and the live decisions apart from the historical ones. Monero apart. Every combination is in the counts: the lines `window` are
of the live decisions published in this window, {sum(mine.values())}, and the lines `whole record`, of everything until today.

{parts}
""", lines, ended, run)
    print("; ".join(f"{o}: {stored[o]} decisions, {len(wrong[o])} different from zero" for o in ORIGINS) + f". {ok}")
    print(f"48 hours: {verdict}. {facts['due']} runs due, {len(facts['good'])} good; {facts['candles']} candles, {facts['treated']} treated. Ends {facts['end'].astimezone(validation.HERE):%Y-%m-%d %H:%M} Costa Rica.")
    for p in problems:
        print("PROBLEM:", p)
    for p in facts["held"]:
        print("WAITING, corrected after the window:", p)
    print("RESULT:", "FAILED" if verdict == "FAILED" or not all(ok.values()) else "OK" if verdict == "PASSED" else "NOT COMPLETE, NOTHING WRONG SO FAR")
    return 0 if verdict == "PASSED" and all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
