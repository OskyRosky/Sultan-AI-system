"""Shared market data: the automatic download. launchd runs it; the times are in install_job.py.

  poetry run python "V2/02 Data Platform/market/update_market.py"

1. Asks Binance for every closed candle that is missing, however many runs were missed.
2. Saves them in PostgreSQL and compares the database with the files.
3. Reads the new candles again, at least 60 seconds later. Equal: the candle is final.
4. Calculates indicators and structure, with final candles only.
5. Checks that all assets are up to date. If one is not, the run is `failed` in market.runs,
   the Mac shows a notice and the next run tries again.
6. With the data saved and checked, brings the signals up to date (signals.py). A failure there is
   noticed, and changes neither the candles nor the result of the steps before.
"""
import fcntl
import re
import subprocess
import sys
import time
from datetime import datetime

import confirm
import indicators
import load_market as market
import structure

source = market.source
TRIES, PAUSE = 3, 60


def say(text):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {text}", flush=True)


def notify(text):
    """Notice on the Mac's screen. Its absence never stops the run."""
    try:
        subprocess.run(["osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "Sultan: market data"',
                        "-e", "end run", text[:200]], capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        pass


def download():
    """Collect, and repeat while something failed: after waking up, the network may need a minute."""
    for left in range(TRIES - 1, -1, -1):
        results, _ = source.collect()
        problems = [f"{r['pair']} {r['tf']}: {r['problem']}" for r in results if r["problem"]]
        if not problems or not left:
            return problems
        say(f"{len(problems)} downloads failed, trying again in {PAUSE} s")
        time.sleep(PAUSE)


def behind(db):
    with db, db.cursor() as q:
        q.execute("SELECT pair || ' ' || timeframe || ': ' || COALESCE(candles_behind || ' behind', 'no candles') "
                  "FROM market.coverage WHERE NOT up_to_date")
        return [r[0] for r in q.fetchall()]


def boot_time():
    """When the Mac was switched on, in seconds, or None if the system does not say."""
    try:
        out = subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True, timeout=5).stdout
        return int(re.search(r"\bsec = (\d+)", out)[1])
    except (OSError, TypeError, subprocess.SubprocessError):
        return None


def update(db):
    """Returns its run and the list of problems; empty means that everything is up to date and equal to the files."""
    started = time.time()
    problems = download()
    run_id, read, new, changed = market.load(db, job="update", with_id=True)
    say(f"{new} new candles, {changed} corrected")
    with db, db.cursor() as q:                              # still working: only the end decides the status
        q.execute("UPDATE market.runs SET status = 'running', started_at = to_timestamp(%s), boot_at = to_timestamp(%s) WHERE run_id = %s",
                  (started, boot_time(), run_id))
    confirmed, different = confirm.confirm(db)              # first: only definitive candles are calculated with
    say(f"{confirmed} candles confirmed by a second read")
    say(f"{indicators.update(db)} rows of indicators written")
    say(f"{structure.update(db)} rows of structure written")
    problems += different + market.verify(db)[1] + behind(db) + indicators.missing(db) + structure.missing(db)
    with db, db.cursor() as q:
        q.execute("UPDATE market.runs SET status = %s, finished_at = now(), message = %s WHERE run_id = %s",
                  ("failed" if problems else "ok", "; ".join(problems)[:500] or None, run_id))
    return run_id, problems


def signals_step(run_id):
    """The signals, with their own connection and import, so that a fault of theirs stays theirs."""
    try:
        import signals
        text, problems = signals.run(market.connect(), run_id)
        say(f"signals: {text}")
        return problems
    except (Exception, SystemExit) as e:
        return [f"signals: {type(e).__name__}: {e}"]


def main():
    source.RAW.mkdir(parents=True, exist_ok=True)
    with open(source.RAW / "update.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            say("another update is running; nothing to do")
            return 0
        try:
            db = market.connect()
            market.create(db)
            run_id, problems = update(db)
            problems += signals_step(run_id)
        except (Exception, SystemExit) as e:                # PostgreSQL stopped, disk full...
            problems = [f"{type(e).__name__}: {e}"]
    for p in problems:
        say(f"PROBLEM: {p}")
    if problems:
        notify(f"{len(problems)} problems. First: {problems[0]}")
    say("RESULT: FAILED" if problems else f"RESULT: OK, {len(source.ASSETS)} assets up to date")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
