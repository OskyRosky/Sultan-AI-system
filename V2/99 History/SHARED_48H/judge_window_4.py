"""poetry run python -B "V2/99 History/SHARED_48H/judge_window_4.py"      from 2027-01-06 10:42 Costa Rica on, on the owner's Mac, with the Python of the daily job.

The 48 hours shared by S7 (V2.3) and the follow-up of new signals (V2.4, criterion 13). Two pages, of the same window:

  V2_3_OPERATION_WINDOW_4.md    the approved evaluator, as it is: judge_window_3.py loads it, by its fingerprints
  V2_4_FOLLOWUP_WINDOW_4.md     what that one does not look at, and is here: that each run had its follow-up, and that what it wrote follows E-5

It only reads the database, the log and launchd. It calculates no outcome, and says no price nor how many reached their target.
No new signal is not a failure: the page says what happened and what did not, and which situations only the tests have seen.
"""
import os
import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
sys.path.append(str(HERE.parents[1] / "06 Evaluation"))
import followup  # noqa: E402  only its query, its start and the window
import judge_window_3 as approved  # noqa: E402
from outcomes import WINDOW, issuance  # noqa: E402

VERSION = 3                                                             # of signals.py: S7
OPENS = datetime(2027, 1, 4, 16, 10, tzinfo=timezone.utc)                # the run of 10:10 of 4 January, fixed beforehand. If the installation is later, it is changed before the window begins
SECOND, HOUR = timedelta(seconds=1), timedelta(hours=1)
LINE = re.compile(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] follow-up: (?:(\d+) changes|(failed))\s*$", re.M)
KEY = ("pair", "timeframe", "side", "month")
SUMS = ("issued", "open", "running", "waiting", "excluded", "complete", "on_time", "delayed", "decided_before", "hit", "miss", "unresolved")
SAME = ("rule", "pair", "timeframe", "side", "published_at", "issued_at", "window_end", "close", "invalidation", "target")
# situation of E-5, how it is seen in the record, and the test of test_database.py that tries it with invented prices
SITUATIONS = (
    ("Issued on time", lambda r: r["issued_at"] - r["published_at"] <= HOUR / 2, "test_the_five_examples_of_e5"),
    ("Issued late", lambda r: r["issued_at"] - r["published_at"] > HOUR / 2, "test_the_five_examples_of_e5"),
    ("Decided before it was issued", lambda r: r["class"] == "decided before it was issued", "test_the_five_examples_of_e5"),
    ("Withdrawn", lambda r: "withdrawn " in r["marks"], "test_each_withdrawal_keeps_its_moment_and_the_table_without_them"),
    ("Reinstated", lambda r: "reinstated " in r["marks"], "test_the_five_examples_of_e5"),
    ("Revised", lambda r: "revised " in r["marks"], "test_revised_levels_keep_the_first_ones"),
    ("With a candle corrected by Binance", lambda r: "candle of " in r["marks"], "test_a_correction_of_binance_is_another_version_and_the_former_stays"),
    ("Its window ended and complete", lambda r: r["state"] == "complete", "test_the_states_and_the_regression_of_round_14"),
    ("Its window ended, waiting for a second read", lambda r: r["waiting"], "test_the_waiting_that_begins_when_the_window_ends"),
    ("Excluded for a missing candle", lambda r: r["state"] == "excluded", "test_the_last_candle_missing_alone_excludes"),
)


def executions(text, attempts, here):
    """One dict for each start of the job that its log tells, but those that found another one working: the start, `state` and `changes`.

    ok: it said its changes, and the job ended. failed: it said so. missing: the job ended without a word of it. incomplete: the job did not end."""
    said = [(datetime.fromisoformat(m[1]).replace(tzinfo=here), m[2]) for m in LINE.finditer(text)]
    real, out = [a for a in sorted(attempts, key=lambda a: a["started"]) if a["result"] != "busy"], []
    for a, after in zip(real, [*(b["started"] for b in real[1:]), None]):
        mine = [x for x in said if a["started"] - SECOND <= x[0] and (x[0] <= a["ended"] if a["ended"] else after is None or x[0] < after)]      # the lines have seconds only
        state = "incomplete" if a["result"] is None else "missing" if not mine else "said twice" if len(mine) > 1 else "failed" if mine[0][1] is None else "ok"
        out.append(dict(start=a, state=state, changes=int(mine[0][1]) if state == "ok" else None, at=mine[0][0] if mine else None))
    return out


def read(db):
    """What there is of the follow-up, in one picture."""
    def ask(sql, *args):
        q.execute(sql, args or None)
        names = [c.name for c in q.description]
        return [{k: followup.utc(v) for k, v in zip(names, r)} for r in q.fetchall()]
    with db, db.cursor() as q:
        q.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        out = dict(rows=ask("SELECT * FROM evaluation.followup ORDER BY n"), history=ask(followup.HISTORY, followup.START),
                   sums=ask("SELECT * FROM evaluation.followup_sums"), without=ask("SELECT * FROM evaluation.followup_sums_without_withdrawn"),
                   guards=[r["tgname"] for r in ask("SELECT tgname FROM pg_trigger WHERE tgrelid = 'evaluation.followup'::regclass AND tgenabled = 'O' AND NOT tgisinternal")],
                   corrected=ask("SELECT x.pair, x.market, x.timeframe, x.open_time, COALESCE(l.visible_at, x.replaced_at) AS seen FROM market.candle_changes x "
                                 "LEFT JOIN market.candle_loads l ON (l.run_id, l.saved_at) = (x.replaced_by, x.replaced_at) WHERE x.open_time >= %s", followup.START))
    return out


def counted(rows):
    """The sums of E-5, counted here and not by the views. {(asset, timeframe, side, month): {name: how many}}."""
    out = {}
    for r in rows:
        c = out.setdefault((r["pair"], r["timeframe"], r["side"], f"{r['published_at']:%Y-%m}"), Counter())
        c.update(["issued", r["state"]] + (["waiting" if r["waiting"] else "running"] if r["state"] == "open" else []) + [x for x in (r["result"], {"on time": "on_time", "delayed": "delayed", "decided before it was issued": "decided_before"}.get(r["class"])) if x])
    return {k: {n: c[n] for n in SUMS} for k, c in out.items()}


def closes(c):
    """The four sums of E-5."""
    return (c["issued"] == c["open"] + c["excluded"] + c["complete"] and c["open"] == c["running"] + c["waiting"]
            and c["complete"] == c["on_time"] + c["delayed"] + c["decided_before"] == c["hit"] + c["miss"] + c["unresolved"])


def as_left_by(data, run):
    """What there was when the follow-up of that run ended: what it wrote and what was written before, and nothing of later. The views tell only what there is now."""
    return data | dict(rows=[r for r in data["rows"] if r["run"] <= run], sums=None, without=None)


def record(data, told, line):
    """What is wrong in what the follow-up wrote. told: until when it knew everything, the end of its run of signals. line: when it had ended."""
    out, versions, history = [], {}, {}
    for r in data["rows"]:
        versions.setdefault(r["signal_id"], []).append(r)
    for h in data["history"]:
        history.setdefault(h["signal_id"], []).append(h)
    if not {"only_add", "same_signal"} <= set(data["guards"]):
        out.append("the record of the follow-up is not protected: one of its two triggers is not there")
    now = [v[-1] for v in versions.values()]
    for name, rows, view in (("the sums", now, data["sums"]), ("the sums without the withdrawn ones", [r for r in now if not r["withdrawn"]], data["without"])):
        mine = counted(rows)
        if view is not None and mine != {tuple(r[k] for k in KEY): {n: r[n] for n in SUMS} for r in view}:
            out.append(f"{name} of the database are not those of its rows")
        out += [f"{name} do not close in {' '.join(k)}" for k, c in mine.items() if not closes(c)]
    issued = {}                                                          # the first time that each one was issued: P, I and its levels, from the record of the signals
    for s, all_ in history.items():
        first = next((i for i, h in enumerate(all_) if h["state"] == "issued" and h["decided_at"] <= told), None)
        if first is not None:
            issued[s] = all_[first], [h for h in all_[first + 1:] if h["decided_at"] <= told]
    out += [f"signal {s} was issued and is not followed" for s in issued if s not in versions]
    for s, all_ in versions.items():
        name, last = f"signal {s}", all_[-1]
        if s not in issued:
            if not any(h["state"] == "issued" for h in history.get(s, [])):
                out.append(f"{name} is followed and was never issued")
            continue
        first, later = issued[s]
        wanted = {k: first[k] for k in SAME if k not in ("issued_at", "window_end")} | dict(issued_at=first["decided_at"], window_end=first["published_at"] + WINDOW)
        if any(r[k] != wanted[k] for r in all_ for k in SAME):
            out.append(f"{name}: its publication, issuance, window or first levels are not those of the record, in some version")
        if all_[0]["change"] != "first version" or any(b["known_at"] < a["known_at"] for a, b in zip(all_, all_[1:])) or any(all(a[k] == b[k] for k in followup.KEPT) for a, b in zip(all_, all_[1:])):
            out.append(f"{name}: its versions are out of order, or one says nothing new")
        if any(r["class"] != (issuance(r["published_at"], r["issued_at"], r["decided_at"]) if r["result"] else None) for r in all_):
            out.append(f"{name}: its class is not the one of its moments")
        if line < last["window_end"] and (last["state"], last["waiting"]) != ("open", False) or told >= last["window_end"] and last["state"] == "open" and not last["waiting"]:
            out.append(f"{name}: its state is not the one of its window")
        for h in later:
            if h["kind"] in ("withdrawn", "revised", "reinstated") and f"{h['kind']} {h['decided_at']:%Y-%m-%d %H:%M:%S}" not in last["marks"]:
                out.append(f"{name}: it does not tell that it was {h['kind']} on {h['decided_at']:%Y-%m-%d %H:%M}")
            if h["kind"] == "revised" and h["state"] == "issued" and f"{h['decided_at']:%Y-%m-%d %H:%M:%S}: " not in last["revisions"]:
                out.append(f"{name}: it does not tell what its revision of {h['decided_at']:%Y-%m-%d %H:%M} gives")
        if last["withdrawn"] != ((later or [first])[-1]["state"] != "issued"):
            out.append(f"{name}: it says {'that it is' if last['withdrawn'] else 'nothing of being'} withdrawn, and the record of the signals says otherwise")
        for c in data["corrected"]:
            if (c["pair"], c["market"], c["timeframe"]) == (first["pair"], first["market"], first["timeframe"]) and first["published_at"] <= c["open_time"] < last["window_end"] and c["seen"] <= told and f"candle of {c['open_time']:%Y-%m-%d %H:%M} corrected" not in last["marks"]:
                out.append(f"{name}: it does not tell that its candle of {c['open_time']:%Y-%m-%d %H:%M} was corrected")
    return out


def judge(validation, window, facts, runs, attempts, text, data, now):
    """(verdict, problems, facts) of the follow-up in the window that the approved evaluator judged. window: its verdict."""
    start, end, problems, waits = facts["start"], facts["end"], [], []
    tied = {r["for_run"]: r for r in runs if r["job"] == "signals" and r["for_run"] is not None and r["finished"]}
    pairs = [(r, tied[r["run_id"]]) for r in runs if r["job"] == "update" and r["run_id"] in tied]
    done = executions(text, attempts, validation.HERE)
    for x in done:
        x["pair"] = next((p for p in pairs if validation.of_launchd(*p, [x["start"]])), None)
    opening = facts["initial"] and facts["initial"][0]["run_id"]
    inside = [x for x in done if start < x["start"]["started"] <= end or x["pair"] and x["pair"][0]["run_id"] == opening]
    if not any(x["pair"] and x["pair"][0]["run_id"] == opening for x in inside):
        problems.append("the follow-up of the run that opens the window cannot be found")
    wrote = Counter(r["run"] for r in data["rows"])
    for x in inside:
        name = f"the run of {x['start']['started'].astimezone(validation.HERE):%m-%d %H:%M} Costa Rica"
        if x["state"] == "incomplete" and now - x["start"]["started"] < validation.MARGIN:
            waits.append(name)
        elif x["state"] != "ok":
            problems.append(f"{name}: " + {"failed": "its follow-up failed", "missing": "it has no follow-up", "incomplete": "it did not end, and its follow-up is not proved", "said twice": "it has more than one follow-up"}[x["state"]])
        elif x["pair"] is None:
            problems.append(f"{name}: its follow-up cannot be tied to a download and its signals in the database")
        elif wrote[x["pair"][1]["run_id"]] != x["changes"]:
            problems.append(f"{name}: its follow-up said {x['changes']} changes, and there are {wrote[x['pair'][1]['run_id']]} of it in the database")
    launched = {x["pair"][0]["run_id"] for x in done if x["pair"]}
    by_hand = [u for u, _ in pairs if start < u["started"] <= end and u["run_id"] not in launched]      # what they printed is not in the log. They repair, and prove nothing
    good = [x for x in done if x["state"] == "ok" and x["pair"]]
    if good:
        said = set()
        for x in inside:                                                 # each run by itself: what a later one put right was missing in this one
            if x in good:
                for why in record(as_left_by(data, x["pair"][1]["run_id"]), x["pair"][1]["finished"], x["at"] + SECOND):
                    if why not in said:                                  # told once, in the first run that shows it
                        said.add(why)
                        problems.append(f"after the run of {x['start']['started'].astimezone(validation.HERE):%m-%d %H:%M} Costa Rica, {why}")
        problems += [why for why in record(data, good[-1]["pair"][1]["finished"], good[-1]["at"] + SECOND) if why not in said]
    else:
        problems.append("no follow-up ended well: nothing can be said of what it wrote")
    mine = {x["pair"][1]["run_id"] for x in inside if x["pair"]}
    latest = {r["signal_id"]: r for r in data["rows"]}
    facts = dict(start=start, end=end, inside=inside, by_hand=by_hand, versions=sum(wrote[n] for n in mine), first=sum(r["change"] == "first version" for r in data["rows"] if r["run"] in mine), latest=list(latest.values()),
                 seen={n: sum(map(test, latest.values())) for n, test, _ in SITUATIONS})
    if window == "FAILED":
        problems.append("the approved evaluator says FAILED for this same window: see its page")
    return "FAILED" if problems else "NOT COMPLETE" if waits or window != "PASSED" or now < end + validation.MARGIN else "PASSED", problems, facts


def page(verdict, problems, f, window, run, here, now, final):
    when = lambda t: f"{t.astimezone(here):%Y-%m-%d %H:%M}"  # noqa: E731
    table = lambda head, rows: "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows)])  # noqa: E731
    states = Counter("open, its window running" if r["state"] == "open" and not r["waiting"] else "open, waiting for a second read" if r["state"] == "open" else r["state"] for r in f["latest"])
    return f"""# V2.4 — The follow-up of new signals in window 4 of 48 hours: {verdict}

- Verdict: {verdict}, {"final" if final else "not final"}
- Opening run: {run}

Generated by `judge_window_4.py`, read-only, on {when(now)} Costa Rica. The same window as S7: {when(f['start'])} to {when(f['end'])} Costa Rica. The approved evaluator says **{window}** of it: [its page](V2_3_OPERATION_WINDOW_4.md).
It is evidence for criterion 13 of V2.4, and not its verdict. No price nor share is told here.

## Each run and its follow-up

{table(["Run of, Costa Rica", "Download", "Signals", "Follow-up", "Versions written"], [[when(x['start']['started']), *([p['run_id'] for p in x['pair']] if x['pair'] else ['—', '—']), x['state'], '—' if x['changes'] is None else x['changes']] for x in f['inside']])}

{f"Made by hand, and so without a word in the log: {', '.join(str(u['run_id']) for u in f['by_hand'])}. They prove nothing." if f['by_hand'] else "None was made by hand."}

Problems: {"none" if not problems else ""}
{chr(10).join(f"- {p}" for p in problems)}

## What there was

{f"In the window {f['first']} signals began to be followed, and {f['versions']} versions were written." if f['versions'] else "**In the window there was nothing new to write.** The follow-up ran and found no change: that is not a failure, and it is not evidence of more than that."}
Followed since 2027-01-01: {len(f['latest'])}. {'; '.join(f"{n} {k}" for k, n in sorted(states.items())) or 'None'}.

{table(["Situation of E-5", "Seen with real signals, since 2027-01-01", "Tried with invented prices"], [[n, f['seen'][n] or '**Not seen yet**', f'`{t}`'] for n, _, t in SITUATIONS])}

## What it looked at

Each start of the job has its follow-up in the log, and as many versions in the database as it said. **What follows is looked at after each run, with what there was then:** what a later run put right does not hide that it was missing. Publication, issuance, window and first levels are those of the record of the signals, in every version. Each withdrawal, revision, reinstatement and
corrected candle is told. The four sums of E-5 close in each asset, timeframe, side and month, counted from the rows. The record only grows.

**What it does not look at:** whether an outcome is right. That is of the tests, with invented prices: this page would have to calculate it.
"""


def main():
    evidence = approved.load()
    validation, now = evidence.validation, datetime.now(timezone.utc)
    if now < OPENS + validation.WINDOW + validation.MARGIN + 2 * timedelta(minutes=1):
        sys.exit(f"Window 4 is judged from {OPENS + validation.WINDOW + timedelta(minutes=32):%Y-%m-%d %H:%M} UTC on")
    if evidence.G.VERSION != VERSION:
        sys.exit("S7 is not in the engine: this window is of version 3 of signals.py")
    target = evidence.HERE / "V2_4_FOLLOWUP_WINDOW_4.md"
    if evidence.final(target):
        sys.exit(f"{target.name} has its verdict already and stays as it is")
    db = evidence.market.connect()
    db.set_session(readonly=True)
    found = evidence.ask(db, "SELECT run_id, finished_at FROM market.runs WHERE job = 'signals' AND started_at >= %s AND started_at < %s", OPENS, OPENS + timedelta(minutes=10))
    if len(found) != 1 or found[0][1] is None:
        sys.exit(f"There are {len(found)} runs of signals of the hour that opens the window, and there has to be one, that ended")
    run, start = found[0]
    data = evidence.gather(db, start)
    window, _, facts = validation.judge(now=now, **data)
    verdict, problems, mine = judge(validation, window, facts, data["runs"], data["attempts"], evidence.LOG.read_text(encoding="utf-8", errors="replace"), read(db), now)
    db.close()
    sys.argv = [sys.argv[0], "--from", str(run), "--window", "4"]
    if not evidence.final(evidence.HERE / "V2_3_OPERATION_WINDOW_4.md"):
        evidence.main()
    final = verdict != "NOT COMPLETE"
    part = target.with_name(target.name + ".part")
    part.write_text(page(verdict, problems, mine, window, run, validation.HERE, now, final), encoding="utf-8")
    part.chmod(0o444 if final else 0o644)
    os.replace(part, target)
    print(f"Follow-up: {verdict}. {len(mine['inside'])} runs, {mine['versions']} versions written in the window, {len(mine['latest'])} signals followed.")
    for p in problems:
        print("PROBLEM:", p)
    return int(verdict != "PASSED")


if __name__ == "__main__":
    sys.exit(main())
