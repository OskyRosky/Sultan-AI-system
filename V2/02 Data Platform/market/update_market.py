"""Shared market data: the automatic download. launchd runs it at 9:30 and 18:10, Costa Rica time.

  poetry run python "V2/02 Data Platform/market/update_market.py"

1. Asks Binance for every closed candle that is missing, however many runs were missed.
2. Saves them in PostgreSQL and compares the database with the files.
3. Calculates the indicators of the new candles.
4. Checks that all assets are up to date. If one is not, the run is `failed` in market.runs,
   the Mac shows a notice and the next run tries again.
"""
import fcntl
import subprocess
import sys
import time
from datetime import datetime

import indicators
import load_market as market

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


def update(db):
    """Returns the list of problems; empty means that everything is up to date and equal to the files."""
    problems = download()
    run_id, read, new, changed = market.load(db, job="update", with_id=True)
    say(f"{new} new candles, {changed} corrected")
    say(f"{indicators.update(db)} rows of indicators written")
    problems += market.verify(db)[1] + behind(db) + indicators.missing(db)
    if problems:
        with db, db.cursor() as q:
            q.execute("UPDATE market.runs SET status = 'failed', message = %s WHERE run_id = %s", ("; ".join(problems)[:500], run_id))
    return problems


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
            problems = update(db)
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
